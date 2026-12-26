from __future__ import annotations
import argparse, datetime as dt, hashlib, html, json, os, re, subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from block_sources import NAMES as BLOCKS, PRIVACY
from build import (BUSINESS_CATALOG, CLIENTS, ROOT, SOURCE_URL, STATE, published_members,
                   safe_name, write_if_changed)
from network_sources import ROUTES

MAIN = [('AI Intl', 'AI Intl', '国际 AI 平台与开发者服务'),
        ('Games Intl', 'Games Intl', '国际游戏平台、游戏服务与社区'),
        ('News-Intl', 'News Intl', '国际新闻机构、通讯社与新闻服务，含新闻直播和新闻音频'),
        ('Media Intl', 'Media Intl', '国际影视、音乐、播客与非新闻直播'),
        ('Social Intl', 'Social Intl', '国际社交、即时通信与社区'),
        ('Payments Intl', 'Payments Intl', '国际支付、收单、电子钱包与汇款服务'),
        ('Crypto', 'Crypto', '加密资产平台、钱包与相关网络服务'),
        ('Banks', 'Banks', '各国和地区的知名银行服务，排除中国大陆')]
DIRECT = [('China', 'China-Native 与 Foreign Direct 的并集'),
          ('China-Native', '大陆本土业务域名、全国 IPv4 和 IPv6 网段及本土服务地址'),
          ('Foreign Direct', '外国企业在中国大陆运营的业务域名，以及国外厂商明确要求直连的服务地址')]
DIRECT_GUIDE = ('只直连大陆本土业务和全国 IPv4、IPv6 网段时，选 **China-Native**。'
                '还要直连外企中国区业务和国外厂商要求直连的服务时，选 **China**。**Foreign Direct** 可单独订阅。')
GOOGLE_GUIDE = ('**Google AI** 包含 Gemini、AI Studio、NotebookLM、DeepMind、Antigravity 和 AI Platform 等服务。\n\n'
                '**YouTube Music** 匹配 `music.youtube.com` 和旧入口 `music.google.com`。如需单独分流，请将它放在 '
                'YouTube、Google 和 Media Intl 前。共用的音视频地址仍由 YouTube 或后续规则匹配。')
ROUTE_DESCRIPTIONS = {'LAN': '局域网、私网和保留地址，按域名及 IP/CIDR 匹配',
                      'PrivateTracker': '私有 BT 站点和已登记的 Tracker，不涵盖所有下载连接',
                      'STUN': '帮助语音、视频和联机应用检查连接，按域名匹配'}
FUNCTIONAL_MAIN = [(item['name'], item['name'], item['description'])
                   for item in BUSINESS_CATALOG['functional_categories']]
BRAND_NAMES = [item['name'] for item in BUSINESS_CATALOG['brands']]
NETWORK = {'APNs': 'Apple 推送通知，建议排在 Apple 前面', **ROUTE_DESCRIPTIONS,
           'DNS CN': '国内公共解析器', 'DNS Intl': '国际公共解析器',
           'DoH': '已知 DNS over HTTPS 端点', 'DoT': '已知 DNS over TLS 端点'}
BRAND_MEMBERS = {}
for brand in BUSINESS_CATALOG['brands']:
    products = set(brand['members']) | {p['name'] for p in BUSINESS_CATALOG['products'] if p['brand'] == brand['name']}
    BRAND_MEMBERS[brand['name']] = published_members(products | set(brand.get('regional_members', [])))
BRAND_MEMBERS['Apple'].add('APNs')


def brand_descriptions(build):
    rows = rows_by_name(build)
    return {name: '、'.join(sorted(products | ({name + ' CN'} & rows.keys()))) or '品牌服务'
            for name, products in BRAND_MEMBERS.items()}


ALLOW_GUIDE = ('**Business Allow** 收录用户指定的业务必需域名，涵盖广告主后台、支付、登录等服务。'
               '即使不启用 **Business Allow**，**Ads** 也不会拦截名单覆盖的域名及其子域。'
               '如需单独分流，可启用这份名单，按业务需要选择直连或代理。')
ALLOW_SOURCE = ('Business Allow 的全部域名后缀均来自用户业务必需清单 `user_rules.yaml`。'
                '构建时完整保留这份名单，不将其中的后缀写入 Ads。')
BLOCKING_REVIEW = ('有证据表明主机用于正常业务时，保留该主机的普通分流规则。仅凭地域或品牌名单不能撤销拦截。'
                   '在 Ads、pcdn、Privacy 等订阅中，凡是命中该主机的拦截规则都整条移除，包括精确域名、域名后缀、关键词、通配符和正则表达式。'
                   '未命中受保护主机的独立子域拦截规则仍然保留。')
BILIBILI_GUIDE = ('B 站的普通视频节点（如 `cn-gddg-cm-01-02.bilivideo.com`）已移出 **pcdn**。'
                  '`mcdn.bilivideo.com` 及其子域仍由 **pcdn** 拦截。'
                  '自行搭配订阅时，请同时启用本仓库的 **Ads**，继续拦截 `data.bilibili.com` 和 `dataflow.biliapi.com` 两个上报地址。')
BLOCKING_GUIDE = (ALLOW_GUIDE + '\n\n**Ads** 只能过滤部分广告。**Privacy** 包含 Trackers、Analytics、Telemetry 和 WinSpy。'
                  '只需要其中一类时，单独订阅对应的细则即可。\n\n' + BILIBILI_GUIDE)
ROUTING_ORDER = ('需要单独分流的产品放在品牌前，例如 Windows Update CN → Microsoft、Twitch → Amazon。'
                 '如需单独处理阿里云上的 GitLab 静态资源，请将 Gitlab 放在 China 前。\n\n'
                 '订阅多组规则时，建议从上往下排列。\n\n'
                 'Business Allow（可选） → 拦截规则 → DNS 端点、APNs、HomeKit → 中国区细则或 Foreign Direct → 产品 → 品牌 → 业务用途 → China。')
CLIENT_ROUTING_ORDER = ('需要单独分流的产品规则放在品牌和分类前；AI Intl 放在 Foreign Direct 前，Foreign Direct 放在 Media Intl 前；China 作为兜底。'
                        '同时使用 Foreign Direct 与 China-Native 时，按 Foreign Direct → China-Native 排列。')
AGGREGATES = ({n for n, _, _ in MAIN} | {n for n, _, _ in FUNCTIONAL_MAIN}
              | set(BRAND_NAMES) | {n for n, _ in DIRECT} | set(BLOCKS) | set(ROUTES) | {'Business Allow'})
LABELS = {'Quantumult-X': 'Quantumult X'}
CLIENT_ICONS = {
    'Mihomo': 'Mihomo.png', 'Stash': 'Stash.png', 'Surge': 'Surge 5.png',
    'Loon': 'Loon.png', 'Quantumult-X': 'Quantumult X.png', 'Egern': 'Egern.png',
    'Shadowrocket': 'Shadowrocket.png', 'sing-box': 'sing-box MT.png',
}
CATEGORY_EMOJI = {'AI Intl': '🤖', 'Games Intl': '🎮', 'News Intl': '📰', 'Media Intl': '🎬',
                  'Social Intl': '💬', 'Payments Intl': '💳', 'Crypto': '🪙', 'Banks': '🏦'}
CATEGORY_COLORS = [('#eef6f1', '#5d9e83'), ('#f4f0f8', '#aa8dbc'),
                   ('#f8f3e7', '#c3a667'), ('#eef5fa', '#75a5ba'),
                   ('#fbf0ee', '#cc9483'), ('#edf6f4', '#72a89e'),
                   ('#f9f4e7', '#c7aa5e'), ('#f0f3f5', '#8c9daa')]


def label(client):
    return LABELS.get(client, client)


def center_tables(text):
    lines = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith(('```', '~~~')):
            fenced = not fenced
        if not fenced and re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|)+\s*', line):
            line = '| ' + ' | '.join(':---:' for _ in line.strip().strip('|').split('|')) + ' |'
        lines.append(line)
    return '\n'.join(lines)


def save(path, text):
    if str(path).endswith('.md'):
        text = center_tables(text)
    write_if_changed(ROOT / path, (text.rstrip() + '\n').encode('utf-8'))

BEIJING = dt.timezone(dt.timedelta(hours=8), 'Asia/Shanghai')


def timestamp(value):
    moment = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    return moment.replace(tzinfo=dt.timezone.utc) if moment.tzinfo is None else moment


def beijing_date(value):
    return timestamp(value).astimezone(BEIJING).strftime('%Y/%m/%d')


def rule_update_dates(build):
    path = STATE / 'rule-updates.json'
    previous = json.loads(path.read_text('utf-8')).get('rules', {}) if path.exists() else {}
    pending = {r['name'] for r in build['rules']} - set(previous)
    history = {}
    if pending:
        proc = subprocess.run(['git', '-c', 'core.quotepath=false', 'log', '--format=%cI', '--name-only', '--', 'sing-box/'],
                              cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        changed_at = None
        for line in proc.stdout.splitlines() if proc.returncode == 0 else []:
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}T.+', line):
                changed_at = line
            elif changed_at and line.startswith('sing-box/') and line.endswith('.json'):
                history.setdefault(Path(line).stem, changed_at)
    current, dates = {}, {}
    for row in build['rules']:
        name = row['name']
        digest = hashlib.sha256((ROOT / 'sing-box' / (name + '.json')).read_bytes()).hexdigest()
        prior = previous.get(name, {})
        if prior.get('sha256') == digest:
            changed_at = prior['updated_at_utc']
        else:
            changed_at = build['built_at_utc'] if prior else history.get(name, build['built_at_utc'])
        current[name] = {'sha256': digest, 'updated_at_utc': timestamp(changed_at).astimezone(dt.timezone.utc).isoformat()}
        dates[name] = beijing_date(changed_at)
    save('.ruleset/rule-updates.json', json.dumps({'timezone': 'Asia/Shanghai', 'rules': current}, ensure_ascii=False, indent=2))
    return dates


def urls(repo):
    server = os.getenv('GITHUB_SERVER_URL', 'https://github.com').rstrip('/')
    return server, f'https://raw.githubusercontent.com/{repo}/main'


def subscription(build, client, name, *, compact=False, client_page=False, rows=None):
    _, raw = urls(build['repository'])

    def link(filename, text):
        visible = 'RAW Link' if client_page and client not in {'Mihomo', 'Stash', 'sing-box'} else text
        return f'[{visible}]({raw}/{client}/{quote(filename, safe="")})'

    if client == 'sing-box':
        return f'{link(name + ".srs", ".srs")} · {link(name + ".json", ".json")}'
    ext = CLIENTS[client]
    if client in {'Mihomo', 'Stash'}:
        if rows is None:
            rows = rows_by_name(build)
        artifacts = rows.get(name, {}).get('client_artifacts', {}).get(client, [])
        if len(artifacts) == 2 and all(item.endswith('.mrs') for item in artifacts):
            stem = safe_name(name)
            domain, ip = stem + '.mrs', stem + '-IP.mrs'
            if set(artifacts) != {domain, ip}:
                raise ValueError(f'{client}/{name}: expected {domain} and {ip}, got {artifacts}')
            return f'{link(domain, "DOMAIN")} | {link(ip, "IP-CIDR")}'
        if name in BLOCKS and build['blocking'][name]['client_coverage'][client].get('additional_rules'):
            return f'{link(name + ".yaml", "YAML")} · {link(name + ".mrs", "MRS 域名")}'
        return link(name + ext, 'DOMAIN' if compact else '订阅')
    return link(name + ext, ext.removeprefix('.') if compact else '订阅')


def rows_by_name(build):
    return {r['name']: r for r in build['rules']}


def markdown_cell(value):
    return str(value).replace('|', r'\|')


def table(build, names, *, descriptions=None, client=None, client_page=False):
    rows = rows_by_name(build)
    clients = [client] if client else list(CLIENTS)
    headings = ['规则', '规则条数'] + (['说明'] if descriptions else []) + (['订阅'] if client else [label(c) for c in clients]) + ['更新时间']
    result = ['| ' + ' | '.join(headings) + ' |',
              '| ' + ' | '.join(['---', '---:'] + (['---'] if descriptions else []) + ['---'] * (len(clients) + 1)) + ' |']
    for name in names:
        if name not in rows:
            continue
        count = text_rule_count(build, rows[name], client) if client else rows[name]['total']
        cols = [name, f'{count:,}']
        if descriptions:
            cols.append(descriptions.get(name, ''))
        cols.extend(subscription(build, c, name, compact=True, client_page=client_page, rows=rows) for c in clients)
        cols.append(build.get('rule_update_dates', {}).get(name, '—'))
        # A raw pipe inside a cell is interpreted as a new Markdown column.
        result.append('| ' + ' | '.join(markdown_cell(value) for value in cols) + ' |')
    return '\n'.join(result)


def fine_rows(build, category=None):
    return sorted((r for r in build['rules'] if r['name'] not in AGGREGATES and
                   (category is None or category in r['categories'])), key=lambda r: r['name'].casefold())


def category_asset(name):
    return 'docs/assets/categories/' + name.lower().replace(' ', '-') + '.svg'


def category_banners():
    for (name, category, description), (background, accent) in zip(MAIN, CATEGORY_COLORS):
        heading = html.escape(CATEGORY_EMOJI[category] + ' ' + category)
        description = html.escape(description)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="56" viewBox="0 0 900 56" role="img">\n'
               f'<title>{heading}：{description}</title>\n'
               f'<rect width="900" height="56" rx="9" fill="{background}"/>\n'
               f'<path d="M4 8 V48" stroke="{accent}" stroke-width="6" stroke-linecap="round"/>\n'
               '<text x="20" y="34" fill="#244951" font-family="Segoe UI, Microsoft YaHei, Noto Sans CJK SC, sans-serif" font-size="17">'
               f'<tspan font-weight="600">{heading}</tspan><tspan>　{description}</tspan></text>\n</svg>')
        save(category_asset(name), svg)


def fine_summary(build, name, category, description):
    rows = fine_rows(build, category)
    names = ' · '.join(html.escape(r['name']) for r in rows) or '暂未生成'
    asset = category_asset(name)
    # A picture keeps GitHub from wrapping the SVG in an original-image link.
    # Both the SVG and the native details marker therefore toggle the summary.
    return (f'<details>\n'
            f'<summary><picture><img src="{asset}" alt="{html.escape(category, quote=True)}" width="94%" align="middle"></picture></summary>\n\n'
            f'<sub>{names}</sub>\n\n</details>')


def rule_file_counts(build):
    by_client = {}
    for client, ext in CLIENTS.items():
        extensions = {ext}
        if client in {'Mihomo', 'Stash'}:
            extensions.add('.yaml')
        if client == 'sing-box':
            extensions.add('.json')
        files = [p for p in (ROOT / client).iterdir() if p.is_file() and p.suffix in extensions]
        by_client[client] = {
            'files': len(files),
            'formats': dict(sorted(Counter(p.suffix for p in files).items())),
            'rule_sets': len({p.stem for p in files}),
        }
    result = {'rule_sets': by_client.get('Quantumult-X', {}).get('rule_sets', 0), 'rule_files': sum(r['files'] for r in by_client.values()),
              'count_source': 'Quantumult-X actual subscription files', 'clients': by_client, 'scope': 'rule subscription files in eight client directories; excludes README, examples, icons and Geo data'}
    save('.ruleset/rule-file-counts.json', json.dumps(result, ensure_ascii=False, indent=2))
    return result


def client_grid():
    rows = ['<div align="center">', '<table>']
    # Keep the two longest names in the same column on small screens.
    for group in [('Mihomo', 'Stash', 'Surge', 'Quantumult-X'), ('sing-box', 'Egern', 'Loon', 'Shadowrocket')]:
        rows.append('  <tr>')
        for client in group:
            icon = quote(CLIENT_ICONS[client])
            formats = '.srs / .json' if client == 'sing-box' else CLIENTS[client]
            rows.append(f'    <td width="218" align="center"><a href="{client}/README.md">'
                        f'<img src="icons/{icon}" width="42" height="42" alt=""><br><sub><strong>{label(client)}</strong></sub></a>'
                        f'<br><sub>{formats}</sub></td>')
        rows.append('  </tr>')
    return '\n'.join([*rows, '</table>', '</div>'])


def home_link(build, client, name, *, rows=None):
    links = subscription(build, client, name, compact=True, rows=rows)
    if '[YAML](' in links:
        links = links.replace(' · ', '<br>')
    return (links.replace('[DOMAIN](', '[DOM](').replace('[IP-CIDR](', '[IP](')
            .replace('[MRS 域名](', '[DOM](').replace('[.srs](', '[SRS](').replace('[.json](', '[JSON](')
            .replace(' | ', ' · ').replace(' · ', ' · '))


def descriptions(title, heading, items):
    return '\n'.join([f'| {title} | {heading} |', '| :--- | :--- |',
                      *(f'| **{name}** | {markdown_cell(text)} |' for name, text in items.items())])


def icons(repo, date):
    owner = repo.split('/', 1)[0]
    server, raw = urls(repo)
    folder = ROOT / 'icons'
    folder.mkdir(exist_ok=True)
    entries = [{'name': p.stem, 'file': p.name, 'url': f'{raw}/icons/{quote(p.name, safe="")}'}
               for p in sorted(folder.iterdir(), key=lambda p: p.name.casefold())
               if p.is_file() and p.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'}]
    payload = {'name': 'Ruleset Icons', 'description': '高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。',
               'author': owner, 'repository': f'{server}/{repo}', 'update_date': date, 'icons': entries}
    save('icons/icons.json', json.dumps(payload, ensure_ascii=False, indent=2))
    return len(entries)


def update_icon_count(count):
    # An icons-only run must leave hand edits and rule tables untouched.
    page = ROOT / 'README.md'
    text = page.read_bytes().decode('utf-8')
    matches = list(re.finditer(r'(?<=<sub>)[0-9,]+(?= 枚图标)', text))
    if len(matches) != 1:
        raise ValueError(f'README.md: expected one icon count, found {len(matches)}')
    match = matches[0]
    if not re.fullmatch(r'[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+', match[0]):
        raise ValueError(f'README.md: expected one icon count, found invalid number {match[0]!r}')
    updated = text[:match.start()] + f'{count:,}' + text[match.end():]
    write_if_changed(page, updated.encode('utf-8'))


def source_table():
    return f'''| 来源 | 当前用途 | 标签或内容 |
| --- | --- | --- |
| [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community) | 社区分类、变化发现、品牌细则及拦截标签 | `category-*`、服务文件、`@cn`、`@!cn`、`@ads`、`@telemetry` |
| [Loyalsoldier/v2ray-rules-dat](https://github.com/Loyalsoldier/v2ray-rules-dat) | GeoSite 原生属性、GFW 与 GEOLOCATION-!CN | 国内、广告、国际 AI 与品牌差异只供复核，见[差异报告](../Geo/DIFFERENCES.md) |
| [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) | GeoSite 分类与平台细则交叉验证、新类别和平台候选发现 | 部分数据来自 V2Fly，差异列为候选，同源记录只计一次 |
| [fastoo](https://www.nodeseek.com/space/6028) | 交叉验证补全 | 纯域名，无品牌或属性标签 |
| [SukkaW/Surge](https://github.com/SukkaW/Surge) | 提交与变更文件的发现、冲突信号 | 读取提交与变更文件记录 |
| [Peter Lowe](https://pgl.yoyo.org/adservers/) | Ads 与隐私追踪补充 | 完整 hosts 清单按主机匹配，`onlytrackers=1` 子集补入 Trackers 和 Privacy。去重、放行与暂缓新增的记录见 `.ruleset/blocking-tags.json` |
| [PT-depiler](https://github.com/pt-plugins/PT-depiler) | PrivateTracker | 仅使用有效标记的私有站点及 Tracker 地址，排除公开站点和旧址 |
| [DMaiGit/agh-rules-cn](https://github.com/DMaiGit/agh-rules-cn) | Ads / Telemetry 变化发现与业务放行审计 | `rules.txt` 按用途筛选，`watchlist.txt` 仅观察。{ALLOW_SOURCE}`business_allow.yaml` 仅供复核，不沿用其中的策略名 |
| [zfdang/clash-ruleset-ai-providers](https://github.com/zfdang/clash-ruleset-ai-providers) | AI 平台域名差异与 IP 候选发现 | 收录已确认属于 OpenAI、Anthropic、Antigravity 的专属域名，IP 另列为候选 |
| [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 独立 DNS 策略 | 通用、Apple、Google 加速及异常应答过滤 |
| [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) | Country.mmdb、GeoIP.dat、China CIDR | Country-without-asn.mmdb、增强版 geoip.dat 和 text/cn.txt 取自同一提交 |
| [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) | ASN.mmdb | 官方月度 ASN Lite 文件，保留原文件与校验摘要 |
| [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) / [SagerNet/sing-box](https://github.com/SagerNet/sing-box) | 二进制格式编译器 | MRS / SRS，参与格式转换 |'''


def homepage(build, icon_count):
    repo = build['repository']
    server, raw = urls(repo)
    badge_data = quote(raw + '/.ruleset/rule-file-counts.json', safe='')
    query = quote('$["clients"]["Quantumult-X"]["rule_sets"]', safe='')
    badge = f'https://img.shields.io/badge/dynamic/json?url={badge_data}&query={query}&label=%E8%A7%84%E5%88%99%E9%9B%86%E5%90%88&color=238636&style=flat-square'
    rows = rows_by_name(build)
    headings = [f'<img src="icons/{quote(CLIENT_ICONS[c])}" width="22" height="22" alt=""><br><sub>{label(c)}</sub>'
                for c in CLIENTS]

    def subscriptions(names):
        lines = ['| 规则 | 条数 | ' + ' | '.join(headings) + ' |',
                 '| :--- | ---: | ' + ' | '.join([':---:'] * len(CLIENTS)) + ' |']
        for name in names:
            row = rows[name]
            links = ' | '.join(home_link(build, client, name, rows=rows) for client in CLIENTS)
            lines.append(f'| **{name}** | {row["total"]:,} | {links} |')
        return '\n'.join(lines)

    categories = {}
    for name, _, description in FUNCTIONAL_MAIN:
        if name in categories:
            raise ValueError(f'Homepage business categories: duplicate {name}')
        categories[name] = description
    groups = [
        ('开发与学习', '代码托管、学术研究、容器、网页存档、科技资讯、开放组织',
         ['Developer', 'Academic', 'Containers', 'Web Archive', 'Tech Media', 'Organizations']),
        ('通信与协作', '云存储、即时通信、网络电话、远程控制、密码管理、论坛',
         ['Cloud Storage', 'Communication', 'VoIP', 'Remote Control', 'Password Managers', 'Forums']),
        ('购物与内容', '电商、金融、浏览器、游戏与安卓下载、Emby',
         ['E-commerce', 'Finance', 'Browsers', 'Game Downloads', 'Android Downloads', 'Emby']),
        ('网络与安全', '测速、IP 查询、防病毒、证书、动态域名、CDN、DoH、校时',
         ['Speedtest', 'IP Check', 'Antivirus', 'Certificates', 'DDNS', 'CDN', 'DoH', 'NTP']),
    ]
    listed = Counter(n for _, _, group in groups for n in group)
    expected = Counter(categories.keys())
    if listed != expected:
        raise ValueError(f'Homepage business categories: missing {expected - listed}, extra {listed - expected}')
    business_sections = '\n\n'.join(
        f'<details>\n<summary><strong>{title} · {len(names)}</strong>　<sub>{hint}</sub></summary>\n\n'
        f'{subscriptions(names)}\n\n</details>' for title, hint, names in groups)
    banners = '\n\n'.join(fine_summary(build, *category) for category in MAIN)
    main_blocks = ['Business Allow', 'Ads', 'Privacy', 'pcdn']
    more_blocks = [name for name in BLOCKS if name not in main_blocks]
    samples = '　'.join(f'<img src="icons/{quote(name)}.png" width="38" height="38" alt="{name}">'
                       for name in ['Google', 'Apple', 'Microsoft', 'Amazon', 'YouTube', 'ChatGPT', 'Telegram', 'Netflix'])
    text = f"""<a name="top"></a>

<h1 align="center">ruleset</h1>

<p align="center"><strong>分流规则 · Geo 数据 · 共享图标</strong><br><sub>{len(CLIENTS)} 款客户端 · {len(BRAND_NAMES)} 个品牌 · {len(FUNCTIONAL_MAIN)} 类业务 · 北京时间每天 03:30 检查更新</sub></p>

<p align="center">
  <a href="{server}/{repo}/actions/workflows/build-and-publish.yml"><img src="{server}/{repo}/actions/workflows/build-and-publish.yml/badge.svg" alt="构建状态"></a>
  <a href="#clients"><img src="{badge}" alt="规则集合"></a>
</p>

<p align="center"><a href="#intl">八类汇总</a>　&ensp;<a href="#brands">品牌</a>　&ensp;<a href="#business">业务用途</a>　&ensp;<a href="#blocking">放行与拦截</a>　　　　<a href="#direct">直连</a>　&ensp;<a href="#network">网络与 DNS</a>　&ensp;<a href="#geo">Geo</a>　&ensp;<a href="#icons">图标</a></p>

> [!NOTE]
> 广告过滤（Ads）规则不完整，建议用其他过滤规则。

<a name="clients"></a>

## 📱 选择客户端

点击图标查看对应客户端的全部规则。订阅链接均是原始链接，右键复制即可。

{client_grid()}

<p align="center"><sub><b>DOM</b> 域名 · <b>IP</b> 网段 · <a href="docs/COMPATIBILITY.md">格式说明</a> · <a href="docs/IP-COVERAGE.md">IP 覆盖</a></sub></p>

<a name="intl"></a>

## 🌐 八类汇总

要给某个产品单独选线路，把它的细则放在汇总规则前。例如先匹配 **Google AI**，再匹配 **AI Intl**。

{subscriptions(name for name, _, _ in MAIN)}

<details>
<summary><strong>查看各分类收录的平台</strong>　<sub>AI、游戏、新闻、媒体、社交、支付、加密资产、银行</sub></summary>

{banners}

</details>

<p align="right"><sub><a href="#top">↑ 回到顶部</a></sub></p>

<a name="brands"></a>

## 🏷️ 品牌订阅

品牌订阅包含已收录的产品、中国区业务和已确认的网段。把 **App Store** 放在 **Apple** 前，就能单独指定商店的线路，其余服务仍走 Apple 的线路。

{subscriptions(BRAND_NAMES[:5])}

<details>
<summary><strong>其余 {len(BRAND_NAMES[5:])} 个品牌的订阅链接</strong>　<sub>Sony、Adobe、NVIDIA、Cloudflare、Notion 等</sub></summary>

{subscriptions(BRAND_NAMES[5:])}

</details>

<details>
<summary><strong>查看 {len(BRAND_NAMES)} 个品牌收录的产品与中国区细则</strong></summary>

{descriptions('品牌', '已收录的产品与服务', brand_descriptions(build))}

</details>

<details>
<summary><strong>如何让产品单独走一条线路？</strong>　<sub>Google AI、YouTube Music、Apple 等</sub></summary>

客户端从上往下匹配规则。

| 先匹配 → 后匹配 | 适用场景 |
| :--- | :--- |
| **Google AI** → Google | Google AI 包含 Gemini、AI Studio、NotebookLM、DeepMind、Antigravity 和 AI Platform 等。 |
| **YouTube Music** → YouTube → Google → Media Intl | 音乐规则匹配 `music.youtube.com` 和旧入口 `music.google.com`。共用的音视频地址仍由 YouTube 或后续规则处理。 |
| **APNs、App Store、Siri** → Apple | 为推送、应用商店或语音助手单独指定线路。FaceTime 和 iMessage 共享部分服务，HomeKit 仅匹配客户端可见的局域网配件发现名称。 |
| **Windows Update CN** → Microsoft | 为中国区更新服务选择线路，其他服务沿用 Microsoft 的配置。 |
| **Twitch** → Amazon | 为直播单独指定线路，其他业务继续匹配 Amazon。 |
| **Gitlab** → China | 单独处理托管在阿里云上的 GitLab 静态资源。 |

</details>

<p align="right"><sub><a href="#top">↑ 回到顶部</a></sub></p>

<a name="business"></a>

## 🧭 业务用途汇总

{len(categories)} 类业务按使用场景分为四组。同一服务可能出现在多个分类中，优先匹配排在前面的规则。

{business_sections}

<details>
<summary><strong>查看 {len(categories)} 类业务的匹配范围</strong></summary>

{descriptions('规则', '匹配范围', categories)}

</details>

<p align="right"><sub><a href="#top">↑ 回到顶部</a></sub></p>

<a name="blocking"></a>

## 🛡️ 放行与拦截汇总

{ALLOW_GUIDE}

{subscriptions(main_blocks)}

{BILIBILI_GUIDE}

**Privacy** 包含 Trackers、Analytics、Telemetry 和 WinSpy。只拦截其中一类时，单独订阅对应细则即可。

<details>
<summary><strong>更多拦截规则</strong>　<sub>追踪、统计、遥测、WinSpy、HTTPDNS、Hijacking</sub></summary>

{subscriptions(more_blocks)}

</details>

<sub>Mihomo 和 Stash 订阅 Ads、pcdn 时，优先选完整的 <b>YAML</b>，类型为 <code>classical</code>。这两行的条数仅统计域名，<b>DOM</b> 只含域名规则。<a href="docs/COMPATIBILITY.md">查看各格式的覆盖差异</a></sub>

<a name="direct"></a>

## 🏠 直连汇总

**China = China-Native + Foreign Direct**，相同规则只保留一次。

- **China**　大陆本土业务和外企中国区业务都直连。
- **China-Native**　直连大陆本土业务域名、全国 IPv4 / IPv6 网段和本土服务地址。
- **Foreign Direct**　单独匹配外企在中国大陆运营的业务域名与已确认的服务地址。

{subscriptions(name for name, _ in DIRECT)}

<p align="right"><sub><a href="#top">↑ 回到顶部</a></sub></p>

<a name="network"></a>

## 🌐 网络服务与 DNS

**LAN** 匹配局域网、私网和保留地址，适合按需直连。**APNs** 匹配 Apple 推送，建议排在 Apple 前。**PrivateTracker** 匹配已收录的私有 BT 站点和 Tracker，不覆盖所有下载连接。**STUN** 匹配语音、视频和联机应用用于检查连接的域名。上述规则均独立于 Privacy。

{subscriptions(NETWORK)}

### DNS 解析清单

在[客户端 DNS 设置](DNS/README.md)中指定**由谁解析域名**。下表的前三份清单可用于选择交给国内解析器的域名。

{dns_table(build, raw + '/DNS/')}

连接解析器时，使用网络服务表中的 DNS CN、DNS Intl、DoH 或 DoT 规则选择线路。DNS Intl 包含 DoH 和 DoT 的端点。仅凭 IP 无法区分协议，导入规则不会自动开启加密 DNS。

> **DNS Hijacking** 仅用于过滤异常 DNS 应答。不要把它用作全局 IP 拦截表。

<p align="right"><sub><a href="#top">↑ 回到顶部</a></sub></p>

<a name="geo"></a>

## 🌍 Geo 数据

| 数据文件 | 用途 | 订阅与下载 |
| :--- | :--- | :---: |
| **Country.mmdb** | 按 IP 查询国家和地区 | [下载 Country.mmdb]({raw}/Geo/Country.mmdb) |
| **ASN.mmdb** | 查询 IP 所属的自治系统与网络组织 | [下载 ASN.mmdb]({raw}/Geo/ASN.mmdb) |
| **GeoIP.dat** | 按国家、地区和 IP 集合分流 | [下载 GeoIP.dat]({raw}/Geo/GeoIP.dat) |
| **GeoSite.dat** | 按本仓库的域名分类、属性和兼容分组匹配 | [下载 GeoSite.dat]({raw}/Geo/GeoSite.dat) |

[GeoSite 分组与属性](Geo/README.md)　·　[品牌与分类差异](Geo/DIFFERENCES.md)　·　[IP 数据来源与覆盖边界](docs/IP-SOURCES.md)

<a name="icons"></a>

## 🎨 图标

<p align="center">{samples}</p>

<p align="center"><strong><a href="{raw}/icons/icons.json">订阅图标库 ↗</a></strong>　·　<a href="docs/ICONS.md">使用说明</a><br><sub>{icon_count:,} 枚图标　·　多数为 1024 × 1024　·　仅供学习交流，请勿用于商业用途</sub></p>

## 🧰 维护与构建

GitHub Actions 计划在北京时间每天 **03:30** 检查更新。完整构建通过校验后才会发布。

<details>
<summary><strong>查看来源复核与失效判定方法</strong></summary>

- **来源和地区**　记录每条规则的来源，区分大陆本土、外企中国区和国际业务。同源转载只算一份证据，归属存疑时保留待核记录。
- **IP 归属**　按来源核对 IPv4 和 IPv6 地址，再归入对应的产品、品牌、用途和地区。仅凭 `ping` 成功无法确认归属。
- **直连域名**　使用健康 DNS 解析器返回的 `NXDOMAIN` 判断。连续失败 10 个自然日后，再于观察期第 3、6、9 天复查。仅普通精确主机可自动退役。后缀须人工复核，已审服务和存储端点保留观察，指定例外跳过探测。[复审与探测策略](docs/PIPELINE.md#如何判定直连域名失效)
- **构建缓存**　保存来源快照、输入摘要与观察记录，减少重复构建。

</details>

[构建记录]({server}/{repo}/actions/workflows/build-and-publish.yml)　·　[自动更新与缓存](docs/PIPELINE.md)　·　[规则来源](docs/SOURCES.md)　·　[授权与署名](NOTICE.md)

## 🤝 特别鸣谢

- **域名与分类**　[V2Fly domain-list-community](https://github.com/v2fly/domain-list-community) · [Loyalsoldier/v2ray-rules-dat](https://github.com/Loyalsoldier/v2ray-rules-dat) · [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) · [fastoo](https://www.nodeseek.com/space/6028) · [SukkaW/Surge](https://github.com/SukkaW/Surge) · [zfdang/clash-ruleset-ai-providers](https://github.com/zfdang/clash-ruleset-ai-providers)
- **广告、下载与 DNS**　[Peter Lowe](https://pgl.yoyo.org/adservers/) · [PT-depiler](https://github.com/pt-plugins/PT-depiler) · [DMaiGit/agh-rules-cn](https://github.com/DMaiGit/agh-rules-cn) · [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list)
- **IP 数据与服务地址**　[Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) · [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) · [Claude](https://platform.claude.com/docs/en/api/ip-addresses) · [Telegram](https://core.telegram.org/resources/cidr.txt) · [Stripe](https://docs.stripe.com/ips)

<a name="bottom"></a>

<p align="center"><a href="#top">↑ 回到顶部</a>　·　<a href="#clients">选择客户端</a></p>

<p align="center"><a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-7c3aed?style=flat-square" alt="GPL-3.0"></a></p>
"""
    write_if_changed(ROOT / 'README.md', text.encode('utf-8'))


def _paragraph_blocks(items):
    pending = []
    for item in items:
        if item.startswith('| '):
            pending.append(item)
        else:
            if pending:
                yield '\n'.join(pending)
                pending = []
            yield item
    if pending:
        yield '\n'.join(pending)


def text_rule_count(build, row, client):
    name = row['name']
    if name in BLOCKS:
        coverage = build.get('blocking', {}).get(name, {}).get('client_coverage', {}).get(client, {})
        return coverage.get('total', row['total'])
    return row['total']


def write_text_rule_headers(build):
    repository = build['repository'].strip('/')
    owner, separator, repo_name = repository.partition('/')
    if not separator or not owner or not repo_name:
        raise ValueError(f'Invalid GITHUB_REPOSITORY value: {repository!r}')
    server, _ = urls(repository)
    repository_url = f'{server}/{repository}'
    for row in build['rules']:
        name = row['name']
        for client, artifacts in row.get('client_artifacts', {}).items():
            for filename in artifacts:
                # Keep compiled MRS/SRS binaries and strict JSON valid; only text formats can carry comments.
                if Path(filename).suffix not in {'.list', '.lsr', '.yaml'}:
                    continue
                target = ROOT / client / filename
                if not target.is_file():
                    continue
                updated = build.get('rule_update_dates', {}).get(name, '—')
                count = text_rule_count(build, row, client)
                header = (f'# Author: {owner}\n'
                          f'# Repository: {repository_url}\n'
                          f'# Updated: {updated}\n'
                          f'# Rule Count: {count}\n\n')
                content = target.read_text('utf-8-sig')
                content = re.sub(r'\A(?:# (?:Author|Repository|Updated|Rule Count):[^\n]*\n){4}\n?', '', content, count=1)
                write_if_changed(target, (header + content.lstrip('\n')).encode('utf-8'))


def client_title(client):
    icon = quote(CLIENT_ICONS[client], safe='')
    return (f'<h1><img src="../icons/{icon}" width="32" height="32" '
            f'alt="{html.escape(label(client), quote=True)} icon"> {label(client)} 规则订阅</h1>')


def client_readme(build, client):
    lines = ['<a name="top"></a>', client_title(client),
             '[返回首页](../README.md) · [格式差异](../docs/COMPATIBILITY.md) · [↓ 底部](#bottom)',
             '按 `Ctrl+F`（Mac 用 `⌘F`）搜索规则名，按 `Enter` 跳到下一处匹配。']
    if client == 'Quantumult-X':
        lines.append('[Quantumult X 订阅示例](订阅示例.conf)')
        lines.append('AI Intl 默认使用 `proxy`。如需直连混元国内入口或文心一言，请将 Tencent Hunyuan 或 Baidu AI 放在 AI Intl 前，保留订阅内的策略，不设置 `force-policy`。')
    lines += ['## 🌐 八类汇总',
              table(build, [n for n, _, _ in MAIN], descriptions={n: d for n, _, d in MAIN}, client=client, client_page=True),
              'AI Intl 也匹配混元国内接口和文心一言。与 China 或 China-Native 重叠时，排在前面的规则生效。',
              '## 🏷️ 品牌订阅',
              table(build, BRAND_NAMES,
                    descriptions=brand_descriptions(build),
                    client=client, client_page=True),
              CLIENT_ROUTING_ORDER + '\n\n域名规则无法区分同一主机上的不同网页路径。', GOOGLE_GUIDE,
              '## 🧭 按业务用途',
              table(build, [name for name, _, _ in FUNCTIONAL_MAIN],
                    descriptions={name: description for name, _, description in FUNCTIONAL_MAIN},
                    client=client, client_page=True),
              '## 🏠 直连集合', DIRECT_GUIDE, table(build, [n for n, _ in DIRECT], client=client, client_page=True),
              '## 可选网络分流',
              'LAN、PrivateTracker 和 STUN 可分别指定线路，均不在 Privacy 中。' + ('这三份文件使用直连策略，示例默认关闭。' if client == 'Quantumult-X' else ''),
              table(build, ROUTES, descriptions=ROUTE_DESCRIPTIONS, client=client, client_page=True),
              '## 🛡️ 放行与拦截', BLOCKING_GUIDE,
              '下表按主订阅统计条数。' + ('同时提供 YAML 和 MRS 时，YAML 使用 `classical`，MRS 只含域名规则。'
                                      if client in {'Mihomo', 'Stash'} else ''),
              table(build, ['Business Allow', *BLOCKS], client=client, client_page=True),
              '[DNS 加速清单与异常应答过滤](../DNS/README.md) 仅用于解析设置。',
              '## 📋 平台细则',
              '| 细则 | 规则条数 | 订阅 | 更新时间 |', '| :---: | :---: | :---: | :---: |']
    rows = rows_by_name(build)
    for row in fine_rows(build):
        link = markdown_cell(subscription(build, client, row['name'], compact=True, client_page=True, rows=rows))
        lines.append(f'| {row["name"]} | {row["total"]:,} | {link} | {build["rule_update_dates"][row["name"]]} |')
    lines += ['<a name="bottom"></a>', '[↑ 顶部](#top) · [返回首页](../README.md)']
    save(f'{client}/README.md', '\n\n'.join(_paragraph_blocks(lines)))


def source_docs(build):
    from resolver import Source
    source = Source(STATE / 'cache' / 'v2fly' / 'data')
    attrs = Counter(a for r in source.rules.values() for a in r.attrs)
    lock = json.loads((STATE / 'source-lock.json').read_text('utf-8'))
    commit = lock['primary']['commit']
    categories = [name for name in source.direct if name.startswith('category-')]
    lines = ['# 特别鸣谢', '[返回首页](../README.md) · [全部标签索引](UPSTREAM-TAGS.md) · [IP 数据来源](IP-SOURCES.md)', source_table(),
             '## V2Fly 的文件标签与属性',
             f'当前固定提交 [`{commit[:12]}`](https://github.com/v2fly/domain-list-community/tree/{commit}/data) 解析出 {len(source.direct):,} 个文件或关联标签、{len(categories)} 个 category-* 分类，以及 {len(source.rules):,} 条原始记录。构建工具把已接入的分类展开为平台细则和汇总。各文件的处理结果见[上游去向清单](../.ruleset/source-dispositions.json)。',
             '| 标记 | 含义与本仓库用法 | 原始记录数 |', '| --- | --- | ---: |',
             f'| `@ads` | 广告属性，生成 Ads | {attrs["ads"]} |',
             f'| `@telemetry` | 遥测属性，独立生成 Telemetry，同时纳入 Privacy | {attrs["telemetry"]} |',
             f'| `@cn` | 条目的大陆区域属性，配合业务边界分类 | {attrs["cn"]} |',
             f'| `@!cn` | 标记海外区域的属性 | {attrs["!cn"]} |',
             '| `@-!cn` | 展开 `include` 时排除带 `!cn` 属性的记录 | — |',
             '`category-*` 文件列出分类成员，服务文件提供平台规则，`@...` 标记单条记录的属性。已命名的服务生成独立细则，未命名的域名保留在汇总中。无法归类的记录会注明处理状态。\n\nAds 收录带 `@ads` 的条目、筛选后的 `category-ads` 记录和补充规则。公司主站即使列在 `category-ads-all` 中，也不会仅凭所属行业被拦截。',
             'B 站的两条上报规则从 [pcdn](../.ruleset/pcdn.txt) 移入 [Ads 补充清单](../.ruleset/registry/ads-extra.txt)。[查看匹配示例与订阅迁移](COMPATIBILITY.md#订阅迁移)。',
             '## 国内补充与业务边界',
             f'[fastoo](https://www.nodeseek.com/space/6028) 维护的[域名清单]({SOURCE_URL}) 用于核对 China-Native。本次快照包含 {build["source_valid_domain_count"]:,} 个不同的域名。构建工具会将清单与已有规则、国际业务例外比对，暂缓收录[存在冲突的域名](../region-conflicts.json)，保留外企直连归属，其余域名经过拦截规则过滤后补入 China-Native。当前快照中的域名[暂停 DNS 复查和失效剔除](PIPELINE.md#如何判定直连域名失效)。平台细则沿用原有分类。',
             '例如 `z.ai` 的国际业务与 `zchat.z.ai` 的大陆业务分别处理。域名注册主体、备案、IP 所在地和实际业务区域分别记录，不能用其中一项替代全部判断。',
             '## 如何核对上游差异',
             '同步时读取 [SukkaW/Surge](https://github.com/SukkaW/Surge) 的提交和文件变更记录。构建工具根据 [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 单独生成解析策略，并记录覆盖范围的差异。',
             '上游提交、校验值和来源关系见 [.ruleset/source-lock.json](../.ruleset/source-lock.json)。复核域名归属时，还要看官方说明、技术关联和实测结果。社区分类本身无法证明域名归属。',
             '构建工具展开 [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的 `include` 后，与 V2Fly 逐文件比对。独有文件和域名差异只进入候选清单。同源转载只算一份证据。',
             BLOCKING_REVIEW,
             'AI 服务商的出口 IP 单独存入 `ai-ip-candidates.json`，供后续复核。',
             '[授权与署名](../NOTICE.md) · [PCDN 组件授权](../licenses/pcdn/NOTICE.md)']
    save('docs/SOURCES.md', '\n\n'.join(_paragraph_blocks(lines)))
    index = {'repository': 'v2fly/domain-list-community', 'commit': commit, 'attribute_records': dict(attrs), 'tags': []}
    lines = ['# 全部上游标签', '[来源分工](SOURCES.md) · [返回首页](../README.md)',
             '点击标签可查看对应上游版本的原文件。表中条数按展开 `include` 后的记录去重统计，实际收录范围见[来源说明](SOURCES.md)。',
             '| 标签或文件 | 类型 | 展开记录数 |', '| --- | --- | ---: |']
    for name in sorted(source.direct):
        count = len(source.resolve(name))
        kind = '分类' if name.startswith('category-') else '服务或关联标签'
        url = f'https://github.com/v2fly/domain-list-community/blob/{commit}/data/{quote(name, safe="")}'
        real_file = (source.root / name).is_file()
        text = f'[{name}]({url})' if real_file else f'`{name}`（关联标签）'
        lines.append(f'| {text} | {kind} | {count:,} |')
        index['tags'].append({'name': name, 'kind': kind, 'resolved_records': count, 'url': url if real_file else None})
    save('docs/UPSTREAM-TAGS.md', '\n\n'.join(_paragraph_blocks(lines)))
    save('.ruleset/upstream-tags.json', json.dumps(index, ensure_ascii=False, indent=2))


def compatibility(build):
    _, raw = urls(build['repository'])
    lines = ['# 规则格式与匹配范围', '[返回首页](../README.md)',
             '域名规则可按完整域名或后缀匹配。例如，Google AI 和 AI Intl 都保留了 `generativelanguage.googleapis.com` 等 8 个接口的后缀规则。假设请求发往 `test.generativelanguage.googleapis.com`，后缀规则能匹配它，精确规则只匹配 `generativelanguage.googleapis.com` 本身。',
             '| 客户端 | 规则格式 | 拦截集合主订阅 |', '| --- | --- | --- |']
    for c, ext in CLIENTS.items():
        primary = '提供 YAML 时使用完整 YAML，其余使用 MRS' if c in {'Mihomo', 'Stash'} else ('SRS / JSON' if c == 'sing-box' else ext)
        lines.append(f'| {label(c)} | {ext}' + (' / .json' if c == 'sing-box' else '') + f' | {primary} |')
    lines += ['Mihomo 和 Stash 的 Ads、pcdn 提供两种格式。完整 YAML 使用 `classical`，保留关键词、通配符和正则表达式。MRS 只收录精确域名和域名后缀。',
              'Egern 分别保存关键词、通配符和正则表达式。生成 sing-box 订阅时，工具把通配符转成正则。生成 Surge、Loon、Quantumult X 和 Shadowrocket 订阅时，工具尝试把正则转成通配符。同一条正则可能展开为多条规则，因此各客户端的条数会有差异。',
              f'使用本仓库的广告拦截规则时，Mihomo 请选用 [Ads.yaml]({raw}/Mihomo/Ads.yaml) 并设置 `behavior: classical`，Loon 请选用 [Ads.lsr]({raw}/Loon/Ads.lsr)。',
              '## 订阅迁移', BILIBILI_GUIDE,
              '这两条 Ads 规则只匹配上报地址本身。`upos-sz-302kodo.bilivideo.com` 和 `upos-sz-302ppio.bilivideo.com` 仍在 pcdn 中。',
              '如果你用的是下表中的原订阅，请到对应的客户端页面复制新链接。使用 GeoSite 时，请改用表中的新分组名。',
              '| 原订阅 | 新订阅 | 新 GeoSite 分组 | 覆盖范围 |', '| --- | --- | --- | --- |',
              '| Facebook Messenger | Facebook | `FACEBOOK` | Facebook 主站和 Messenger。Communication 仍只收录其中的 Messenger 域名 |',
              '| Baidu Wenxin | Baidu AI | `BAIDU-AI` | 文心一言、ERNIE 和千帆国际接口 |',
              '| Qwen Intl | Alibaba AI Intl | `ALIBABA-AI-INTL` | 通义千问与阿里云 Model Studio 的国际入口 |',
              '| ByteDance AI Intl | ByteDance AI | `BYTEDANCE-AI` | 原国际服务、BytePlus ModelArk 和 Seed 共享入口 |',
              'Tencent Hunyuan 和 Kling AI 沿用原链接，匹配范围有所扩大。混元新增国际和共享接口，可灵新增 `kling.ai`。Baidu AI 收录文心和千帆国际服务的入口。',
              'AI Intl 完整收录 Alibaba AI Intl、Tencent Hunyuan、ByteDance AI、Baidu AI 和 Kling AI。如果这五个平台和其他 AI 服务使用同一条线路，订阅 AI Intl 即可。它也会匹配混元国内接口、Seed、文心和可灵的共享入口。',
              '在 Quantumult X 中，AI Intl 默认使用 `proxy`。要让混元国内接口或文心一言直连，请将 Tencent Hunyuan 或 Baidu AI 放在 AI Intl 前，不设置 `force-policy`。Baidu AI 仅对 `wenxin.baidu.com` 及其子域使用 `direct`。',
              '## 各客户端收录了多少条规则', '| 集合 | 客户端 | 域名条数 | 主订阅总条数 | 未收录原式 |', '| --- | --- | ---: | ---: | ---: |']
    for name in BLOCKS:
        report = build['blocking'][name]
        for client, info in report['client_coverage'].items():
            lines.append(f'| {name} | {label(client)} | {report["domain_rules"]:,} | {info["total"]:,} | {len(info["unrepresented"])} |')
    lines += ['## 各客户端订阅中略过的原式', '下列原式来自 [pcdn](../.ruleset/pcdn.txt) 和 [Ads](../.ruleset/Ads.txt)。本仓库在对应客户端的订阅中略过这些规则，避免用更宽的关键词误拦其他域名。']
    for name in BLOCKS:
        report = build['blocking'][name]
        for client, info in report['client_coverage'].items():
            if info['unrepresented']:
                lines += [f'<details>\n<summary>{name} · {label(client)}：{len(info["unrepresented"])} 条</summary>\n\n```text\n' + '\n'.join(info['unrepresented']) + '\n```\n\n</details>']
    lines += ['## 去重与规则顺序',
              ALLOW_GUIDE,
              BLOCKING_REVIEW,
              '例如，若已确认 `login.example.com` 用于登录，就移除会拦截它的整条 `DOMAIN-SUFFIX,example.com` 规则。单独拦截 `ads.example.com` 的规则仍然生效。',
              '每个拦截集合单独去重。将拦截规则放在平台、品牌和直连规则前，让独立的子域拦截先于普通父域规则生效。',
              '客户端按配置中的先后顺序匹配。需要单独分流的产品或地区细则应排在品牌前，例如先匹配 Apple CN 和 APNs，再匹配 Apple。域名规则无法区分同一主机上的不同网页路径。',
              'DNS CN 和 DNS Intl 分别匹配国内和国际解析器。DoH 和 DoT 匹配已知的加密解析服务，HTTPDNS 用于拦截应用内置的解析服务。详见 [DNS 设置](../DNS/README.md)。',
              '[PCDN 报告](../.ruleset/pcdn-report.json) · [Ads 报告](../.ruleset/ads-report.json) · [Telemetry 报告](../.ruleset/telemetry-report.json)']
    save('docs/COMPATIBILITY.md', '\n\n'.join(_paragraph_blocks(lines)))


def dns_table(build, prefix=''):
    rows = ['| 解析清单 | 条数 | 文件 |', '| --- | --- | --- |']
    for name, item in build.get('dns_policy', {}).items():
        links = ' · '.join(f'[{Path(f).suffix[1:].upper()}]({prefix}{quote(f)})' for f in item['files'])
        count = item.get('suffixes', item.get('answers'))
        rows.append(f'| {name} | {count:,} | {links} |')
    return '\n'.join(rows)


def dns_guide(build):
    save('DNS/README.md', """# DNS 与品牌中国区分流

[返回首页](../README.md) · [来源与授权](../NOTICE.md)

从 `dl.google.com` 下载文件时，即使让国内 DNS 查询地址，下载也可能走代理。`Google DNS CN` 用来指定哪些域名交给国内解析器。下载走哪条线路，取决于客户端匹配到的分流规则和相应策略。

| 想控制什么 | 使用的规则 | 实际作用 |
| --- | --- | --- |
| 谁来解析域名 | DNS Accelerate CN、Apple DNS CN、Google DNS CN | 在客户端的 DNS 设置中，将匹配的域名交给指定解析器。仅导入文件不会自动选服务器。 |
| 怎样连接解析器 | DNS CN、DNS Intl、DoH、DoT | 识别已知解析服务的域名或 IP，按客户端设置分配线路。DoH、DoT 分别通过 HTTPS、TLS 传输查询，导入端点清单不会自动开启加密。 |
| 网站走哪条线路 | Apple CN、Google CN、Microsoft CN 等 | 把中国区细则放在对应品牌前，单独指定访问线路。 |

要让上述下载直连，请将 `Google CN` 放在 `Google` 前，策略选 `DIRECT`。如需代理，给 `Google CN` 指定节点。其他 Google 服务仍按各自的规则分流。

DNS Intl 包含 DoH 和 DoT 的端点，也收录普通解析地址。[Yandex DNS](https://dns.yandex.com/) 的三个主机名同时支持 HTTPS 和 TLS。要区分协议，请在客户端指定协议和端口。

## 下载与使用

""" + dns_table(build) + """

- 用 DNS Accelerate CN 指定需要国内解析的域名。Apple 和 Google 两份清单可以分开启用。如果某项服务变慢或无法访问，先停用对应的解析策略。
- TXT 使用 `+.` 域名后缀。MRS 为域名集合，JSON 和 SRS 为 sing-box 规则集。请在解析设置中引用，并选择 DNS 服务器。将整份清单指向 DIRECT 会改变业务线路。
- `DNS Hijacking.conf` 仅供 dnsmasq 处理已知异常应答。不要把里面的地址当作全局拒绝 IP。`Hijacking` 是另外的域名拦截订阅。
- `HTTPDNS` 拦截应用内置的解析服务。拦截后，应用未必会改用系统 DNS，也可能无法正常工作。请优先放行业务必需的解析域名。

## Mihomo 设置对应关系

| 设置 | 作用 |
| --- | --- |
| `nameserver-policy` | 按域名选择 DNS 服务器 |
| `proxy-server-nameserver` | 解析代理节点的域名 |
| `direct-nameserver` | 指定直连出口使用的解析器 |
| `direct-nameserver-follow-policy` | 决定直连解析器是否遵循域名策略，默认关闭 |
| `respect-rules` | 决定 DNS 连接是否遵循分流规则。开启时需配置 `proxy-server-nameserver` |

[Mihomo DNS 配置](https://wiki.metacubex.one/config/dns/) · [dnsmasq-china-list 适用范围](https://github.com/felixonmars/dnsmasq-china-list)
""")


def supporting_docs(build):
    repo = build['repository']
    _, raw = urls(repo)
    save('docs/PIPELINE.md', f'''# 自动更新、缓存与生命周期

[返回首页](../README.md)

[构建任务](../.github/workflows/build-and-publish.yml) 计划在北京时间每天 03:30 运行。如果当天 03:30 起已启动过完整更新，定时任务会核对发布标记和 GitHub 运行记录。核对时会跳过仅改动 `Profiles/` 的提交。如果最近一次发布后只写入了对应的发布标记，且 GitHub 确认该构建成功，任务就会跳过本轮。查询失败时会重新构建。

`Profiles/` 仅临时存放个人配置。构建和日检不读取或执行这些文件。`Mihomo/` 和 `Loon/` 中的规则订阅仍参与发布和验证。

从 `main` 手动运行会执行完整构建。推送改动命中工作流列出的路径时也会触发构建。排除临时配置后，若改动只涉及 `icons/`，任务只更新图标清单和首页数量，不写入完整更新记录。

北京时间每天 06:17，[只读日检](../.github/workflows/check-publication.yml) 核对[发布标记](../.ruleset/last-full-check.json)和对应的 GitHub 运行记录。它检查更新时间、发布提交、分支、工作流、触发方式、运行编号、重试次数和成功状态。实际启动时间取决于 GitHub 调度。构建失败后，可从 `main` 手动重跑构建，成功后再运行日检。

## 一次构建会做什么

[规则质量报告](QUALITY.md) 列出跨分类匹配、待复核域名、网段交叉与上游分组覆盖。

构建工具先更新平台 IP 和全国网段，校验缓存后生成 [IP 覆盖表](IP-COVERAGE.md)。处理上游指定版本和 [fastoo](https://www.nodeseek.com/space/6028) 的清单快照时，工具会展开 `include`，按分类、属性和业务区域整理规则。

每次完整构建都会重算全部拦截集合，并核对公共 DNS 端点。{ALLOW_SOURCE}即使不启用 Business Allow，Ads 也不会拦截名单覆盖的域名及其子域。

{BLOCKING_REVIEW}

工具先生成八款客户端的规则文件、订阅示例、README 和 GeoSite，再核对放行规则、订阅内容、DNS、编译结果和二进制文件摘要。

发布前，工具将本次产物与上次通过验证的版本对比。发布后，工作流另提交一次标记，把 `published_sha` 设为刚发布的提交编号。若必需的来源更新失败、DNS 复查因解析器异常而跳过，或报告来自其他运行，完整构建会报错。

### GeoSite 来源与差异复核

`python tools/loyalsoldier.py` 读取官方发布版本，校验文件大小、SHA-256、分组和属性数量。网络暂时不可用时只使用通过复验的缓存。校验失败、版本回退，或关键指标较上个版本下降超过 10% 时停止发布。`python tools/geo.py` 根据同一份缓存生成 GeoSite 和差异报告，`python tools/verify.py` 复核全部客户端范围、属性、兼容分组和差异明细。

首次同步建立分类基线。以后每个版本记录新增、移除和本仓库未映射的分组。国内、广告、国际 AI 和品牌差异只供复核。相同主机的精确匹配不能代表后缀，正则和关键词仅按相同类型和原式比较。

质量报告分开列出两类缺口。`upstream.groups` 比较未映射分组与全部订阅，`upstream.same_name` 只比较同名订阅。精确匹配几个主机仍可能无法覆盖上游后缀。`apple_brand_only` 列出移出产品细则、仍由 Apple 总订阅覆盖的后缀。每次构建都会检查这些后缀是否误回产品细则。

## 持久保存的文件

| 文件或目录 | 用途 |
| --- | --- |
| `.ruleset/cache/` | 最近成功的来源快照及下载元数据 |
| `.ruleset/source-lock.json` | 来源提交、文件摘要与引用关系 |
| `.ruleset/registry/brand-reviews.json` | 记录品牌归属、来源、核对日期、证据及允许匹配的主机 |
| `.ruleset/brand-coverage.json` | `brand_review` 列出新增、变更和移除的记录。已排除或暂缓收录的域名保留在审核表中 |
| `.ruleset/quality-report.json` | 订阅顺序、正常业务样本、网段交叉和上游分组的逐项结果 |
| `.ruleset/publication-changes.json` | 以上次更新完整发布记录的提交为基准，列出订阅增删、域名和 IP 变化及大幅变动的订阅 |
| `.ruleset/quality-held.json` | 分类时暂缓收录的规则、原因和来源 |
| `.ruleset/catalog-audit.json` | 最终订阅的品牌漏项、相同内容及直连覆盖变化 |
| `.ruleset/compiler-input-hashes.json` | 各规则的编译输入及输出 SHA-256 |
| `.ruleset/rule-updates.json` | 规则内容摘要与上次变化时间，细则表格按北京时间显示 |
| `.ruleset/registry/lifecycle-exceptions.json` | 指定保留的域名、匹配方式和必须保留它的订阅 |
| `.ruleset/registry/lifecycle-review.json` | 域名复审记录、处理策略、服务范围及代表性子域 |
| `.ruleset/lifecycle-report.json` | 最近一次检查的范围、跳过数、解析结果和待复查数 |
| `.ruleset/temporary.jsonl` | 历史检查记录、失败日和复查时间，含已暂停复查的域名 |
| `.ruleset/dead.jsonl` | 确定失效记录 |
| `.ruleset/build-manifest.json` | 本次生成的全部规则、分类、动作和条数 |
| `.ruleset/last-full-check.json` | 最近一次通过完整核验的任务编号、重试次数和起止时间 |
| `.ruleset/blocking-tags.json` | Ads / Telemetry 属性的原始文件与行号及 Peter Lowe 去重、放行和暂缓记录 |
| `.ruleset/cache/loyalsoldier-geosite/` | 上游原件、来源、版本、SHA-256、分类基线和数量 |
| `.ruleset/loyalsoldier-sync.json` | 当前同步结果或缓存回退原因 |
| `.ruleset/geosite-audit.json` | 分类变化、双向差异统计、各组属性数量与处理结果 |
| `.ruleset/geosite-differences.tsv.gz` | 解压后按分组、方向、类型、域名或模式、处理结果查看明细 |
| `.ruleset/cache/network-lock.json` | Peter Lowe 两份清单的地址、PT-depiler 提交与快照摘要 |
| `.ruleset/*-report.json` | 拦截集合去重及各格式覆盖情况 |

编译输入的哈希值未变时，构建工具复用已有的 MRS 和 SRS。下载失败时保留最近一次成功的快照。缓存随 `main` 分支一起提交。

## 如何判定直连域名失效

**fastoo 当前快照中的域名暂停复查。** 即使其他直连清单也收录了同名域名，构建工具仍保留原检查记录，跳过 DNS 复查、失效剔除和域名归属复核。快照照常同步，区域冲突和拦截规则照常检查。域名移出快照后，工具会把它放入历史保留清单，重新纳入复查。

其他直连域名和登记的 IP 端点每次默认最多检查 5,000 条。优先复查失败记录。正常记录通常在 30 天后复查。若同一天到期的记录过多，工具会把部分复查提前到有空余的日期。

未受保护的精确主机连续失败 10 个自然日后，分别在观察期的第 3、6、9 天复查。三次复查仍失败才自动退役。期间恢复一次就重新计数。若同名规则在任何订阅中用作后缀，最后一次复查仍失败时转入 manual_review，保留全部订阅，每 7 天复查。恢复后自动退出队列。人工复核时应检查服务子域、官方用途和各订阅范围。

指定保留项按完整规则值匹配，跳过探测，保留历史。构建和发布校验会逐项检查约定的订阅及匹配方式。已审存储端点只作观察，内网或存储桶后缀的公共 DNS 异常不再累计失败。存储端点异常或连续两轮无数据时，7 天后复查。

[2026 年 12 月 26 日复审](../.ruleset/registry/lifecycle-review.json) 覆盖 122 项。原始来源和订阅行号对应登记时的版本，不能据此扩大分流。11 项优先复核和 4 条待查精确主机列入 review_queue，等待人工核实用途。名单内的域名须由两台主解析器均返回地址才计为解析恢复，恢复后仍须核实业务归属。保留 8 项服务原来的订阅和匹配方式，另有 10 个存储端点沿用观察策略。4 项仅拦截的规则退出直连探测，85 个普通后缀继续观察。杭州指定例外独立管理。

服务保护仍会查看 DNS。只对登记过的 4 个官网后缀补查代表性子域。子域成功时，30 天后复查父域，父域原始结论不变。不会从共享平台、存储桶或网银主机推测其他子域。复核名单的用途或范围有变化时，须更新登记并验证原订阅，不根据解析结果调整归属。

两台主解析器分别查询。A 查询超时、解析异常或否定有歧义时补查 AAAA。DNSSEC 验证错误单列，出现验证错误的轮次不算成功或失败。连续两轮拒答或连续无数据，改为 7 天后复查。无法获得明确的扩展错误码时保留不确定结论。

主解析器检查完成后，阿里公共 DNS（223.5.5.5）通过正反例才可作辅助复核。每轮最多补查 128 个域名，并发上限 6，优先处理复核名单。结果只供对照，不增加失败日、不确认恢复，也不能替代主解析器的健康检查。辅助服务不可用时跳过此步。

首次检查、常规到期和异常复查分开统计，报告单列观察类别变化。只有前两类参与失败率和不确定率告警，解析器健康、积压和批量退役保护独立生效。首轮单次查询时限为 2.5 秒。首轮结束后，针对超时、解析器异常和单侧否定，最多再查 128 个域名，并发不超过 12，每次查询总时限为 5 秒。重试可确认恢复，不能新增失败日。按解析器和记录类型保存耗时、可用返回码、扩展错误码及别名信息。

如果本次新增失败至少 30 条，且占全部检查的三分之一或以上，工具会暂停本次剔除，次日复查。若同时有至少 100 条记录在最后一次复查时失败，首次遇到这批记录时也会暂缓。此后若仍达到 100 条，每次最多处理 99 条已暂缓且再次失败的记录，其余留到次日。

解析器健康检查未通过时，本轮暂停复查，保留已有记录。落在 `198.18.0.0/15` 的 Fake-IP 应答无法证明域名失效。只有多个独立且工作正常的 DNS 解析器都返回 `NXDOMAIN`，才算域名解析失败。超时、`SERVFAIL`、缺少 A 记录、HTTP 403 或 404、`ping` 失败都不足以判定域名失效。仅对明确标注端口的 IP 端点检查 TCP 连接。

只查到 NS 记录时，工具会标记为 `delegated`。这表示域名有 DNS 托管信息，网页能否打开还要看具体服务。例如，多邻国英语考试中国站使用 `englishtest.duolingo.cn`，不能从另一个根域名的 NS 记录推断考试入口是否可用。

GitHub Actions 能访问某个域名，无法说明大陆网络也能直连。构建工具分别记录域名解析状态、业务区域和 IP 所在地。

## 如何收录新平台

候选报告记录 V2Fly 文件和 `category-*` 分类的变化，也参考 SukkaW 的变更和国内清单的覆盖差异。按分类和业务范围生成新服务的细则，遇到冲突时保留来源供复核。转载同一来源的记录只算一份证据。
''')
    save('docs/ICONS.md', f'''# 🎨 图标上传与订阅

[返回首页](../README.md)

复制下方链接即可订阅图标库。多数图标为 1024 × 1024 像素。

> [{raw}/icons/icons.json]({raw}/icons/icons.json)

将 PNG、JPG、JPEG、WebP、GIF 或 SVG 图片直接放在 `icons/` 下。GitHub Actions 按文件名生成订阅条目，并用条目总数更新首页。子目录中的图片不计入。

[图标索引]({raw}/icons/icons.json) 的字段含义见下表。

| 字段 | 内容 |
| --- | --- |
| `name` | Ruleset Icons |
| `description` | 高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。 |
| `author` | 当前 GitHub 账户名 |
| `repository` | 当前仓库的完整 HTTPS 链接 |
| `update_date` | 索引生成日期，UTC |
| `icons` | 图标名称、文件名与图片 URL |

例如，上传 `icons/YouTube.png` 后，清单会增加名为 YouTube 的条目。构建工具从 `GITHUB_REPOSITORY` 读取账户名和仓库名，生成作者字段、仓库地址和图片链接。

支持图标订阅的客户端可导入 JSON 清单。只需要一张图标时，复制该条目的 `url`。
''')
    example = ['# Quantumult X 远程规则订阅示例', '# proxy 对应本机已有代理策略；直连使用 direct，拦截使用 reject。', '', '[filter_remote]']
    example.append('# 不启用 Business Allow 时，Ads 也不会拦截名单覆盖的域名及其子域。如需单独分流，可取消下一行的注释，沿用各域名的直连或代理策略。')
    example.append(f'# {raw}/Quantumult-X/Business%20Allow.list, tag=Business Allow, update-interval=86400')
    for name in BLOCKS:
        prefix = '# ' if name in PRIVACY else ''
        example.append(f'{prefix}{raw}/Quantumult-X/{name}.list, tag={name}, force-policy=reject, update-interval=86400')
    example.append('# 如需逐项选择隐私细则，先移除 Privacy，再启用上面相应的注释行。')
    example.append('# 以下三项可选。启用后，匹配的局域网、私有 BT 站点或 STUN 服务器将使用直连。')
    for name in ROUTES:
        example.append(f'# {raw}/Quantumult-X/{name}.list, tag={name}, force-policy=direct, update-interval=86400')
    for name in ('DNS CN', 'APNs'):
        example.append(f'{raw}/Quantumult-X/{quote(name, safe="")}.list, tag={name}, force-policy=direct, update-interval=86400')
    example.append('# 如需直连混元国内接口或文心一言，取消对应行的注释，保留订阅内的分流策略。')
    for name in ('Tencent Hunyuan', 'Baidu AI'):
        example.append(f'# {raw}/Quantumult-X/{quote(name, safe="")}.list, tag={name}, update-interval=86400')
    # Keep the homepage order independent from first-match routing in this example.
    order = [name for name, _, _ in MAIN]
    order.remove('Media Intl')
    order.insert(order.index('News-Intl'), 'Media Intl')
    for name in order:
        if name == 'Media Intl':
            example.append(f'{raw}/Quantumult-X/Foreign%20Direct.list, tag=Foreign Direct, force-policy=direct, update-interval=86400')
        example.append(f'{raw}/Quantumult-X/{quote(name, safe="")}.list, tag={name}, force-policy=proxy, update-interval=86400')
    example.append(f'{raw}/Quantumult-X/China.list, tag=China, force-policy=direct, update-interval=86400')
    example += ['', '# 只直连本土业务和全国网段时，停用 Foreign Direct 和 China，启用下方 China-Native。',
                '# 若需单独指定外企中国区线路，将 Foreign Direct 放在 China-Native 之前。']
    example.append(f'# {raw}/Quantumult-X/China-Native.list, tag=China-Native, force-policy=direct, update-interval=86400')
    save('Quantumult-X/订阅示例.conf', '\n'.join(example))


def geo_readme():
    save('Geo/README.md', '''# 🌍 Geo 数据资源

[返回首页](../README.md) · [版本与来源](manifest.json)

| 资源 | 内容 | 来源 |
| --- | --- | --- |
| [Country.mmdb](Country.mmdb) | 查询全球 IP 所在的国家或地区，含 Loyalsoldier 对中国网段和私有地址的处理 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的 Country-without-asn.mmdb，锁定提交并校验上游 SHA-256 |
| [ASN.mmdb](ASN.mmdb) | IP 对应 ASN | [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 官方月度原文件 |
| [GeoIP.dat](GeoIP.dat) | 国家、地区与上游 IP 集合 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的增强版 geoip.dat，和 China CIDR 共用锁定提交 |
| [GeoSite.dat](GeoSite.dat) | 本仓库分类、原生属性与兼容分组 | 八客户端共用的规则范围，另附 [Loyalsoldier](https://github.com/Loyalsoldier/v2ray-rules-dat) 的两个独立分组 |

Country.mmdb 和 GeoIP.dat 沿用 Loyalsoldier、GeoLite2 及其组件的许可和署名。ASN.mmdb 采用 DB-IP Lite 的 CC BY 4.0。详见[授权与署名](../NOTICE.md)。

## GeoSite 使用方法

GeoSite 分组名使用大写字母，空格换成连字符。例如，Google AI 对应 `GOOGLE-AI`，AI Intl 对应 `AI-INTL`。每次构建都会同步域名、后缀、关键词和正则表达式。

原 `FACEBOOK-MESSENGER` 已并入 `FACEBOOK`，原 `BAIDU-WENXIN` 已并入 `BAIDU-AI`。请在配置中替换旧分组名。

| 常用写法 | 匹配范围 |
| --- | --- |
| `geosite:cn` | 与 `CHINA` 一致，含本土和外企中国区直连域名 |
| `geosite:category-ads-all` | 与 `ADS` 一致，排除业务必需清单覆盖的域名及其子域 |
| `geosite:category-ai-!cn` | 与本仓库 `AI-INTL` 一致，包含混元等平台的国内和共享入口 |
| `geosite:gfw`、`geosite:geolocation-!cn` | 两个独立的上游分组，按需启用。品牌中国区和直连例外应放在它们之前 |
| `geosite:google@cn`、`geosite:apple@cn` | 在对应品牌范围内只选带 `cn` 属性的记录。需要本仓库中国区细则时使用 `GOOGLE-CN`、`APPLE-CN` |

选用 `ADS` 时，将它设为拒绝，放在品牌和直连汇总之前。即使不启用 `BUSINESS-ALLOW`，`ADS` 也不会拦截名单覆盖的域名及其子域。如需单独分流，可启用 `BUSINESS-ALLOW`，按业务选择直连或代理。同一组的两个名称选一个即可。

`@cn`、`@!cn`、`@ads`、`@telemetry` 来自 V2Fly 和对应的上游分组。只有已收录且有来源依据的记录才保留标签。部分子域会单独列出，便于按标签筛选。按品牌属性筛选的结果可能与本仓库的地区细则不同。

[品牌与分类差异表](DIFFERENCES.md) · [完整报告](../.ruleset/geosite-audit.json) · [下载差异明细](../.ruleset/geosite-differences.tsv.gz) · [版本与校验值](../.ruleset/cache/loyalsoldier-geosite/lock.json)

`CHINA` 和 `CHINA-NATIVE` 在 GeoSite 中只匹配域名。要同时匹配大陆 IPv4 和 IPv6 网段，请配合 `GeoIP.dat` 的 `CN` 分组。使用其他来源的配置时，请先核对分组名。

文件校验值、结构检查和样本结果见 [manifest.json](manifest.json)。仅凭 IP 所在地，无法判断业务区域或大陆网络能否直连。
''')


def ip_coverage(build):
    from build import canonical_cidr_set
    groups = [('品牌', BRAND_NAMES), ('八类汇总', [n for n, _, _ in MAIN]),
              ('业务用途', [n for n, _, _ in FUNCTIONAL_MAIN]), ('放行与拦截', ['Business Allow', *BLOCKS]),
              ('直连', [n for n, _ in DIRECT]), ('网络服务与 DNS', list(NETWORK))]
    rows = rows_by_name(build)
    names = {n for _, group in groups for n in group}
    groups.append(('其他含 IP 的服务细则', sorted(n for n, r in rows.items() if n not in names and r.get('ip_cidr_count'))))
    lines = ['# IP 覆盖表', '', '[返回首页](../README.md) · [来源和筛选依据](IP-SOURCES.md)', '',
             '每次发布时重新统计 IPv4 和 IPv6 地址及网段。“合并后”一列剔除了已被覆盖的子网，并合并了能用同一段 CIDR 表示的相邻网段，匹配范围不变。', '',
             'IP 合计为 0 时，订阅仍可按域名等条件匹配。统计排除共享 CDN、租户网段和单次解析结果。各集合可能重叠，直接相加会重复计数。', '',
             '放行和拦截按域名等条件生效。给共享 IP 设置整段放行或拒绝会影响无关业务。解析清单单列在末尾。', '']
    for title, members in groups:
        with_ip = sum(bool(rows[n].get('ip_cidr_count')) for n in members)
        lines += [f'## {title}（{with_ip}/{len(members)} 含 IP）', '',
                  '| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |', '| --- | --- | --- | --- | --- | --- |']
        for name in members:
            row = rows[name]
            data = json.loads((ROOT / 'sing-box' / (name + '.json')).read_text('utf-8'))['rules'][0]
            cidrs = data.get('ip_cidr', [])
            ipv6 = sum(':' in v for v in cidrs)
            counts = [row['domain_count'], len(cidrs) - ipv6, ipv6, len(cidrs), len(canonical_cidr_set(cidrs))]
            lines.append(f'| [{name}](../sing-box/{quote(name)}.json) | ' + ' | '.join(f'{v:,}' for v in counts) + ' |')
        lines.append('')
    lines += ['## DNS 解析策略', '', '前三份清单按域名选择解析器。DNS Hijacking 中的 IP 只用于识别异常应答。', '', dns_table(build, '../DNS/'), '',
              '## 覆盖范围', '',
              '- ' + DIRECT_GUIDE,
              '- Apple 的品牌网段覆盖部分 APNs 和支付网关地址。单独分流时先放 APNs、Apple CN、Apple Pay，再放 Apple。Apple Pay 地址用于网站服务端访问生产网关。',
              '- Payments Intl 排除 Apple Pay 中国区网关及其专用 IP。Apple Pay 保留全球和中国区网关。Adyen 网段来自官方服务清单。',
              '- AI Intl 完整收录 Alibaba AI Intl、Tencent Hunyuan、ByteDance AI、Baidu AI 和 Kling AI，包括这些订阅中的国内和共享入口。',
              '- 如果 AI Intl 和 China 或 China-Native 都能匹配同一域名，排在前面的规则生效。要给某个平台单独选线路，请把该平台的细则放在汇总前。模型共用同一接口时，域名规则无法区分具体模型。',
              '- HomeKit 仅覆盖可见的 `_hap._tcp.local` 发现名称。FaceTime 和 iMessage 的共享推送、身份服务和媒体流无法仅凭域名完全拆开。',
              '- Google 的 IP 清单排除 Google Cloud 客户网段。Amazon 目前仅收录 AWS Chime 会议地址，Cloudflare 仅收录公共解析器地址。',
              '- Kakao 使用[官方服务地址表](https://developers.kakao.com/docs/en/reference/firewall)中的单个 IPv4 地址。KakaoTalk 和 Social Intl 只收录其中用于聊天通用链接的地址。回调来源网段不参与分流。',
              '- 上游正则单独记录在 [品牌审计](../.ruleset/brand-coverage.json)。两条 Google Play 规则已有品牌后缀覆盖。AWS DNS 的三条模式无法在所有客户端无损表达，未扩大为推测的根域名。',
              '- [品牌与产品核对](../.ruleset/catalog-audit.json) 检查每份已登记的细则是否包含在对应品牌内。未公开地址、动态分配和第三方托管服务可能无法按 IP 识别。']
    save('docs/IP-COVERAGE.md', '\n'.join(lines))


def generate(build):
    build = dict(build, repository=os.getenv('GITHUB_REPOSITORY', build['repository']))
    icon_count = icons(build['repository'], build['built_at_utc'][:10])
    build['rule_update_dates'] = rule_update_dates(build)
    build['rule_file_counts'] = rule_file_counts(build)
    write_text_rule_headers(build)
    category_banners()
    homepage(build, icon_count)
    ip_coverage(build)
    for client in CLIENTS:
        client_readme(build, client)
    source_docs(build)
    compatibility(build)
    supporting_docs(build)
    dns_guide(build)
    geo_readme()
    notice = ROOT / 'NOTICE.md'
    if notice.exists():
        save('NOTICE.md', notice.read_text('utf-8-sig'))

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--icons-only', action='store_true')
    args = parser.parse_args()
    build = json.loads((STATE / 'build-manifest.json').read_text('utf-8'))
    if args.icons_only:
        repo = os.getenv('GITHUB_REPOSITORY', build['repository'])
        count = icons(repo, dt.datetime.now(dt.timezone.utc).date().isoformat())
        update_icon_count(count)
        print(json.dumps({'icons': count, 'repository': repo}))
    else:
        generate(build)
