from __future__ import annotations
import argparse, datetime as dt, hashlib, html, json, os, re, subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from build import ROOT, STATE, SOURCE_URL, CLIENTS, write_if_changed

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
          ('Foreign Direct', '外国企业在中国大陆运营的业务域名和已确认的服务地址')]
DIRECT_GUIDE = ('只需本土业务和大陆网段直连，选 **China-Native**。同时直连外国企业中国区业务，选 **China**。'
                '大陆网段也可能包含外企服务器。要为外企业务单独选线路，请将 **Foreign Direct** 或品牌 CN 细则放在 **China-Native** 前面。')
GOOGLE_GUIDE = ('**Google AI** 包含 Gemini、AI Studio、NotebookLM、DeepMind、Antigravity 和 AI Platform 等服务。原 Gemini 订阅已停用，请改用 Google AI。'
                '**YouTube Music** 匹配 `music.youtube.com` 和旧入口 `music.google.com`。独立分流时，将 YouTube Music 放在 YouTube、Google 和 Media Intl 前面。共用的音视频地址仍按 YouTube 或后续规则匹配。')
from block_sources import NAMES as BLOCKS
from network_sources import ROUTES
ROUTE_DESCRIPTIONS = {'PrivateTracker': '私有 BT 站点和已登记的 Tracker，不涵盖所有下载连接',
                      'STUN': '帮助语音、视频和联机应用检查连接，按域名匹配'}
BUSINESS_CATALOG = json.loads((STATE / 'registry' / 'business-catalog.json').read_text('utf-8'))
FUNCTIONAL_MAIN = [(item['name'], item['name'], item['description'])
                   for item in BUSINESS_CATALOG['functional_categories']]
BRAND_NAMES = [item['name'] for item in BUSINESS_CATALOG['brands']]
NETWORK = {'APNs': 'Apple 推送通知，建议排在 Apple 前面', **ROUTE_DESCRIPTIONS,
           'DNS CN': '国内公共解析器', 'DNS Intl': '国际公共解析器',
           'DoH': '已知 DNS over HTTPS 端点', 'DoT': '已知 DNS over TLS 端点'}
BRAND_MEMBERS = {}
for brand in BUSINESS_CATALOG['brands']:
    products = set(brand['members']) | {p['name'] for p in BUSINESS_CATALOG['products'] if p['brand'] == brand['name']}
    BRAND_MEMBERS[brand['name']] = products | set(brand.get('regional_members', []))
BRAND_MEMBERS['Apple'].add('APNs')


def brand_descriptions(build):
    rows = rows_by_name(build)
    return {name: '、'.join(sorted(products | ({name + ' CN'} & rows.keys()))) or '品牌服务'
            for name, products in BRAND_MEMBERS.items()}


BLOCKING_GUIDE = ('默认只需订阅 **Ads** 并设为拒绝。它包含 **Business Allow** 的全部域名和子域，可能影响部分登录、鉴权和应用内 DNS。'
                  '广告投放或需要这些服务时，将 **Business Allow** 放在 **Ads** 前，按业务选择直连或代理。'
                  'Privacy 包含 Trackers、Analytics、Telemetry 和 WinSpy，按需选择合集或细则。')
ROUTING_ORDER = ('如启用 Business Allow，请放在拦截规则之前。接着匹配 DNS 端点、APNs、HomeKit、中国区细则或 Foreign Direct，'
                 '然后匹配产品、品牌和用途分类，最后放 China。例如 Windows Update CN → Microsoft，Twitch → Amazon。'
                 'Gitlab 放在 China 前，可单独分流阿里云上的 GitLab 静态资源。')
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


def subscription(build, client, name, *, compact=False, client_page=False):
    _, raw = urls(build['repository'])
    base = f'{raw}/{client}/{quote(name, safe="")}'
    row = rows_by_name(build).get(name, {})
    artifacts = row.get('client_artifacts', {}).get(client, [])

    def link(url, text):
        visible = 'RAW Link' if client_page and client not in {'Mihomo', 'Stash', 'sing-box'} else text
        return f'[{visible}]({url})'

    if client in {'Mihomo', 'Stash'} and len(artifacts) == 2 and all(item.endswith('.mrs') for item in artifacts):
        ip_files = [item for item in artifacts if item.endswith('-IP.mrs')]
        domain_files = [item for item in artifacts if item not in ip_files]
        if len(ip_files) != 1 or len(domain_files) != 1:
            raise ValueError(f'{client}/{name}: expected one domain MRS and one IP MRS artifact')
        domain_base = f'{raw}/{client}/{quote(domain_files[0], safe="")}'
        ip_base = f'{raw}/{client}/{quote(ip_files[0], safe="")}'
        return f'{link(domain_base, "DOMAIN")} | {link(ip_base, "IP-CIDR")}'
    if client in {'Mihomo', 'Stash'} and name in BLOCKS and build['blocking'][name]['client_coverage'][client].get('additional_rules'):
        return f'{link(base + ".yaml", "YAML")} · {link(base + ".mrs", "MRS 域名")}'
    ext = CLIENTS[client]
    text = 'DOMAIN' if compact and client in {'Mihomo', 'Stash'} else (ext.removeprefix('.') if compact else '订阅')
    result = link(base + ext, text)
    if client == 'sing-box':
        result = f'{link(base + ".srs", ".srs")} · {link(base + ".json", ".json")}'
    return result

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
        cols = [name, f'{rows[name]["total"]:,}']
        if descriptions:
            cols.append(descriptions.get(name, ''))
        cols.extend(subscription(build, c, name, compact=True, client_page=client_page) for c in clients)
        cols.append(build.get('rule_update_dates', {}).get(name, '—'))
        # A raw pipe inside a cell is interpreted as a new Markdown column.
        result.append('| ' + ' | '.join(markdown_cell(value) for value in cols) + ' |')
    return '\n'.join(result)

def fine_rows(build, category=None):
    return sorted((r for r in build['rules'] if r['name'] not in AGGREGATES and
                   (category is None or category in r['categories'])), key=lambda r: r['name'].casefold())


def display_category(category):
    return category


def category_asset(name):
    return 'docs/assets/categories/' + name.lower().replace(' ', '-') + '.svg'


def category_banners():
    for (name, category, description), (background, accent) in zip(MAIN, CATEGORY_COLORS):
        heading = html.escape(CATEGORY_EMOJI[category] + ' ' + display_category(category))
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
            f'<summary><picture><img src="{asset}" alt="{html.escape(display_category(category), quote=True)}" width="94%" align="middle"></picture></summary>\n\n'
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
        by_client[client] = {'files': len(files), 'formats': dict(sorted(Counter(p.suffix for p in files).items()))}
    for client, detail in by_client.items():
        folder = ROOT / client
        rule_files = [p for p in folder.iterdir() if p.is_file() and p.suffix in ({CLIENTS[client], '.yaml'} if client in {'Mihomo','Stash'} else ({CLIENTS[client], '.json'} if client == 'sing-box' else {CLIENTS[client]}))]
        detail['rule_sets'] = len({p.stem for p in rule_files})
    result = {'rule_sets': by_client.get('Quantumult-X', {}).get('rule_sets', 0), 'rule_files': sum(r['files'] for r in by_client.values()),
              'count_source': 'Quantumult-X actual subscription files', 'clients': by_client, 'scope': 'rule subscription files in eight client directories; excludes README, examples, icons and Geo data'}
    save('.ruleset/rule-file-counts.json', json.dumps(result, ensure_ascii=False, indent=2))
    return result


def homepage_subscriptions(build):
    _, raw = urls(build['repository'])
    short_category = lambda category: 'Pay' if category == 'Payments Intl' else category.removesuffix(' Intl')
    headers = ['客户端', '规则<br>格式'] + [html.escape(short_category(category)).replace(' ', '<br>') for _, category, _ in MAIN] + ['文档']
    column_labels = ['客户端', '规则格式'] + [short_category(category) for _, category, _ in MAIN] + ['文档']
    rows = [
        '<div align="center">',
        '<table width="100%">',
        '<thead><tr>' + ''.join(
            f'<th align="center" title="{html.escape(full_label, quote=True)}">{heading}</th>'
            for heading, full_label in zip(headers, column_labels)
        ) + '</tr></thead>',
        '<tbody>',
    ]
    for client, ext in CLIENTS.items():
        client_label = html.escape(label(client))
        formats = [ext]
        if client == 'sing-box':
            formats.append('.json')
        cells = [f'<strong>{client_label}</strong>', '<br>'.join(formats)]
        for name, _, _ in MAIN:
            base = f'{raw}/{client}/{quote(name, safe="")}'
            if client == 'sing-box':
                value = f'<a href="{base}.srs">SRS</a> · <a href="{base}.json">JSON</a>'
            elif client in {'Mihomo', 'Stash'}:
                value = f'<a href="{base}.mrs">DOM</a>'
                artifacts = rows_by_name(build).get(name, {}).get('client_artifacts', {}).get(client, [])
                if any(path.endswith('-IP.mrs') for path in artifacts):
                    value += f'<br><a href="{base}-IP.mrs">IP</a>'
            else:
                value = f'<a href="{base}{ext}">订阅</a>'
            cells.append(value)
        cells.append(f'<a href="{client}/README.md">README</a>')
        rows.append(
            '<tr>' + ''.join(
                f'<td align="center" data-label="{html.escape(full_label, quote=True)}">{cell}</td>'
                for full_label, cell in zip(column_labels, cells)
            ) + '</tr>'
        )
    rows += ['</tbody>', '</table>', '</div>']
    return '\n'.join(rows)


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


def source_table():
    return '''| 来源 | 当前用途 | 标签或内容 |
| --- | --- | --- |
| [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community) | 社区分类、变化发现、品牌细则及拦截标签 | `category-*`、服务文件、`@cn`、`@!cn`、`@ads`、`@telemetry` |
| [Loyalsoldier/v2ray-rules-dat](https://github.com/Loyalsoldier/v2ray-rules-dat) | GeoSite 原生属性、GFW 与 GEOLOCATION-!CN | 国内、广告、国际 AI 与品牌差异只供复核，见[差异报告](../Geo/DIFFERENCES.md) |
| [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) | GeoSite 分类与平台细则交叉验证、新类别和平台候选发现 | 与 V2Fly 存在聚合血缘；差异先进入候选，不重复作为独立归属证据 |
| [fastoo](https://www.nodeseek.com/space/6028) | 交叉验证补全 | 纯域名，无品牌或属性标签 |
| [SukkaW/Surge](https://github.com/SukkaW/Surge) | 提交与变更文件的发现、冲突信号 | 读取提交与变更文件记录 |
| [Peter Lowe](https://pgl.yoyo.org/adservers/) | Ads 与隐私追踪补充 | 完整 hosts 清单按主机匹配，`onlytrackers=1` 子集补入 Trackers 和 Privacy。去重、放行与暂缓新增的记录见 `.ruleset/blocking-tags.json` |
| [PT-depiler](https://github.com/pt-plugins/PT-depiler) | PrivateTracker | 仅使用有效标记的私有站点及 Tracker 地址，排除公开站点和旧址 |
| [DMaiGit/agh-rules-cn](https://github.com/DMaiGit/agh-rules-cn) | Ads / Telemetry 变化发现与业务放行审计 | `rules.txt` 按用途筛选，`watchlist.txt` 仅观察。`user_rules.yaml` 同时生成可选 Business Allow 和 Ads 中的对应后缀；`business_allow.yaml` 保留作审计，不继承其策略名 |
| [zfdang/clash-ruleset-ai-providers](https://github.com/zfdang/clash-ruleset-ai-providers) | AI 平台域名差异与 IP 候选发现 | OpenAI、Anthropic、Antigravity；明确的厂商专属域名可增量纳入，IP 单独留在候选审计 |
| [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 独立 DNS 策略 | 通用、Apple、Google 加速及异常应答过滤 |
| [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) | Country.mmdb、GeoIP.dat、China CIDR | 同一锁定提交；Country-without-asn、增强 GeoIP.dat、text/cn.txt |
| [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) | ASN.mmdb | 官方月度 ASN Lite 文件，保留原文件与校验摘要 |
| [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) / [SagerNet/sing-box](https://github.com/SagerNet/sing-box) | 二进制格式编译器 | MRS / SRS，参与格式转换 |'''


def homepage(build):
    repo = build['repository']
    server, raw = urls(repo)
    badge_data = quote(raw + '/.ruleset/rule-file-counts.json', safe='')
    query = quote('$["clients"]["Quantumult-X"]["rule_sets"]', safe='')
    badge = f'https://img.shields.io/badge/dynamic/json?url={badge_data}&query={query}&label=%E8%A7%84%E5%88%99%E9%9B%86%E5%90%88&color=238636&style=flat-square'
    badges = (
        '<p align="center">\n'
        f'  <a href="{server}/{repo}/actions/workflows/build-and-publish.yml"><img src="{server}/{repo}/actions/workflows/build-and-publish.yml/badge.svg" alt="Build and publish rules"></a>\n'
        f'  <a href="CATALOG.md"><img src="{badge}" alt="规则集合（Quantumult X 实际文件数）"></a>\n'
        '  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-7c3aed?style=flat-square" alt="GPL-3.0 license"></a>\n'
        '</p>'
    )
    quick_links = (
        '<p align="center"><a href="#-全部规则">📚 订阅入口</a> · '
        '<a href="CATALOG.md">🗂️ 完整索引</a> · <a href="#-八类汇总">🌐 八类汇总</a> · '
        '<a href="#brands">🏷️ 品牌订阅</a> · <a href="#business">🧭 业务用途汇总</a><br>'
        '<a href="#blocking">🛡️ 放行与拦截汇总</a> · <a href="#direct">🏠 直连汇总</a> · '
        '<a href="#network">🌐 网络服务与 DNS</a> · <a href="docs/IP-COVERAGE.md">IP 覆盖</a> · '
        '<a href="#-geo-数据">Geo 数据</a> · <a href="#-图标">🎨 图标</a></p>'
    )
    principles = '''<table width="100%">
<tr>
<td align="center" width="50%"><strong>🧭 按区域分流</strong><br><sub>区分中国大陆本土业务、外国企业大陆业务与国际业务；同一品牌按业务区域分别整理。</sub></td>
<td align="center" width="50%"><strong>🔬 多源发现，交叉复核</strong><br><sub>跟踪上游变化，按证据确认归属；同源转载不重复计为独立证据。</sub></td>
</tr>
<tr>
<td align="center"><strong>🫀 直连生命周期</strong><br><sub>连续 10 个自然日失败后，在第 3、6、9 天继续观察；仍失败才进入确定失效记录，恢复则重置。</sub></td>
<td align="center"><strong>🧹 规则分层与去重</strong><br><sub>Ads 默认拦截投放域名，如需放行，请将 Business Allow 排在 Ads 前。</sub></td>
</tr>
<tr>
<td align="center"><strong>🧱 IP 归属</strong><br><sub>按来源核对 IPv4 和 IPv6 地址，分别汇入细则、品牌、用途与地区。</sub></td>
<td align="center"><strong>⚡ 增量构建</strong><br><sub>保存来源快照、输入摘要和生命周期状态；规则未变时复用已有文件。</sub></td>
</tr>
</table>'''
    geo_table = f'''<table width="100%">
<thead><tr><th align="center">资源</th><th align="center">用途</th><th align="center">订阅 / 下载</th></tr></thead>
<tbody>
<tr><td align="center"><strong>Country.mmdb</strong></td><td align="center">国家与地区 IP 判断</td><td align="center"><a href="{raw}/Geo/Country.mmdb">下载</a></td></tr>
<tr><td align="center"><strong>ASN.mmdb</strong></td><td align="center">ASN 与网络组织查询</td><td align="center"><a href="{raw}/Geo/ASN.mmdb">下载</a></td></tr>
<tr><td align="center"><strong>GeoIP.dat</strong></td><td align="center">DAT 格式 GeoIP 数据</td><td align="center"><a href="{raw}/Geo/GeoIP.dat">下载</a></td></tr>
<tr><td align="center"><strong>GeoSite.dat</strong></td><td align="center">本仓库分类、原生属性与兼容分组</td><td align="center"><a href="{raw}/Geo/GeoSite.dat">下载</a></td></tr>
</tbody>
</table>'''
    sources = re.findall(r'^\|\s*(\[[^\]]+\]\([^\)]+\))\s*\|', source_table(), re.M)
    sources += ['[Claude](https://platform.claude.com/docs/en/api/ip-addresses)',
                '[Telegram](https://core.telegram.org/resources/cidr.txt)',
                '[Stripe](https://docs.stripe.com/ips)']
    lines = [
        '<h1 align="center">🧭 ruleset</h1>',
        '<p align="center"><strong>分流规则 · Geo 数据 · 共享图标</strong><br><sub>Mihomo（Clash Meta）、Stash、Surge、Loon、Quantumult X、Egern、Shadowrocket、sing-box</sub></p>',
        badges,
        '提供按品牌、按用途与按地区选择的分流订阅，覆盖 Google、Apple、Amazon、Microsoft 等品牌及开发、电商、学术、网盘、通信、密码管理等业务；并维护 Geo 数据与共享图标。',
        quick_links,
        '---',
        '## 📚 全部规则',
        '国际汇总按业务用途分类。中国区细则可放在产品和品牌之前。点击链接打开原始规则，右键复制地址。完整规则见[索引](CATALOG.md)。',
        homepage_subscriptions(build),
        '---',
        '## 🌐 八类汇总',
    ]
    lines += [fine_summary(build, name, category, description) for name, category, description in MAIN]
    lines += [
        '<a name="brands"></a>',
        '## 🏷️ 品牌订阅',
        '品牌合集覆盖已登记的产品、中国区细则和可确认的目标网段。' + ROUTING_ORDER,
        '例如将 App Store、Siri 放在 Apple 前面，其他 Apple 服务继续使用 Apple 的线路。FaceTime 和 iMessage 共享部分通信服务，HomeKit 仅匹配客户端可见的局域网配件发现名称。',
        GOOGLE_GUIDE,
        table(build, BRAND_NAMES, descriptions=brand_descriptions(build)),
        '<a name="business"></a>',
        f'## 🧭 业务用途汇总（{len(FUNCTIONAL_MAIN)}）',
        '同一项服务可能属于多个用途。需要单独指定线路时，先匹配产品细则。各项 IPv4、IPv6 条数见 [IP 覆盖表](docs/IP-COVERAGE.md)。',
        table(build, [name for name, _, _ in FUNCTIONAL_MAIN],
              descriptions={name: description for name, _, description in FUNCTIONAL_MAIN}),
        '<a name="blocking"></a>',
        '## 🛡️ 放行与拦截汇总',
        BLOCKING_GUIDE,
        table(build, ['Business Allow', *BLOCKS]),
        '<a name="direct"></a>',
        '## 🏠 直连汇总',
        DIRECT_GUIDE,
        table(build, [name for name, _ in DIRECT], descriptions=dict(DIRECT)),
        '<a name="network"></a>',
        '## 🌐 网络服务与 DNS',
        'PrivateTracker 和 STUN 可选直连，均独立于 Privacy。DNS Intl 与 DoH 当前共用端点，DoT 也有重叠。仅凭 IP 无法区分协议，导入规则不会开启加密 DNS。',
        table(build, NETWORK, descriptions=NETWORK),
        '### DNS 解析清单',
        '在 [DNS 设置](DNS/README.md) 中指定解析器。DNS Hijacking 仅用于过滤异常应答，不能当作全局 IP 拦截表。',
        dns_table(build, 'DNS/'),
        '## 🌍 Geo 数据',
        geo_table,
        '[GeoSite 分组与属性用法](Geo/README.md) · [品牌与分类差异表](Geo/DIFFERENCES.md) · [IP 数据来源、规则边界与构建方法](docs/IP-SOURCES.md)',
        '## 🎨 图标',
        '<table width="100%"><tr><td align="center" width="28%"><strong>🖼️ 1024 × 1024</strong></td><td align="center"><strong>🔗 图标订阅</strong><br><small><a href="' + raw + '/icons/icons.json">' + raw + '/icons/icons.json</a></small></td></tr></table>',
        '<sub>图标资源库主要用于分享与学习交流，切勿用于商业用途。</sub>',
        '## 🧰 维护与构建',
        '<table width="100%"><tr><td align="center" width="33%"><strong>🔎 发现</strong><br><sub>从上游跟踪新域名、新平台和分类变化。</sub></td><td align="center" width="33%"><strong>🧪 复核</strong><br><sub>记录来源、血缘、归属与冲突；待定项保留状态和依据。</sub></td><td align="center" width="33%"><strong>🚀 发布</strong><br><sub>分类与格式验证通过后，由 GitHub Actions 构建规则。</sub></td></tr></table>',
        principles,
        '<sub>死链判定使用健康 DNS 解析器的 NXDOMAIN 证据、连续失败天数与观察期，不用一次 ping 的结果判断。IP 也不因能 ping 通就归入某个平台。</sub>',
        '## 🤝 特别鸣谢',
        ' · '.join(sources),
    ]
    save('README.md', '\n\n'.join(_paragraph_blocks(lines)))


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
             '[返回首页](../README.md) · [完整索引](../CATALOG.md) · [格式差异](../docs/COMPATIBILITY.md) · [↓ 底部](#bottom)',
             '查找规则：按 `Ctrl+F`（Mac：`⌘F`）输入关键词，再按 `Enter`。']
    if client == 'Quantumult-X':
        lines.append('[Quantumult X 订阅示例](订阅示例.conf)')
    lines += ['## 🌐 八类汇总',
              table(build, [n for n, _, _ in MAIN], descriptions={n: d for n, _, d in MAIN}, client=client, client_page=True),
              '## 🏷️ 品牌订阅',
              table(build, BRAND_NAMES,
                    descriptions=brand_descriptions(build),
                    client=client, client_page=True),
              ROUTING_ORDER + '同一主机下不同网页路径无法按域名分开。', GOOGLE_GUIDE,
              '## 🧭 按业务用途',
              table(build, [name for name, _, _ in FUNCTIONAL_MAIN],
                    descriptions={name: description for name, _, description in FUNCTIONAL_MAIN},
                    client=client, client_page=True),
              '## 🏠 直连集合', DIRECT_GUIDE, table(build, [n for n, _ in DIRECT], client=client, client_page=True),
              '## 可选网络分流',
              '按需指定线路。两组都不属于隐私拦截。' + ('文件内为直连，示例默认关闭。' if client == 'Quantumult-X' else ''),
              table(build, ROUTES, descriptions=ROUTE_DESCRIPTIONS, client=client, client_page=True),
              '## 🛡️ 拦截集合', BLOCKING_GUIDE,
              table(build, ['Business Allow', *BLOCKS], client=client, client_page=True),
              '[DNS 加速清单与异常应答过滤](../DNS/README.md) 仅用于解析设置。',
              '## 📋 平台细则',
              '| 细则 | 规则条数 | 订阅 | 更新时间 |', '| :---: | :---: | :---: | :---: |']
    for row in fine_rows(build):
        link = markdown_cell(subscription(build, client, row['name'], compact=True, client_page=True))
        lines.append(f'| {row["name"]} | {row["total"]:,} | {link} | {build["rule_update_dates"][row["name"]]} |')
    lines += ['<a name="bottom"></a>', '[↑ 顶部](#top) · [返回首页](../README.md) · [完整索引](../CATALOG.md)']
    save(f'{client}/README.md', '\n\n'.join(_paragraph_blocks(lines)))

def catalog(build):
    headings = ['规则', '规则条数', *map(label, CLIENTS)]
    lines = ['<a name="top"></a>', '# 完整规则索引', '右键复制链接即可',
             '[返回首页](README.md) · [↓ 底部](#bottom)',
             '| ' + ' | '.join(headings) + ' |', '| ' + ' | '.join(['---'] * len(headings)) + ' |']
    priority = {n: i for i, n in enumerate(
        ['Business Allow', *BLOCKS, *ROUTES] + [n for n, _ in DIRECT] + [n for n, _, _ in MAIN]
        + [n for n, _, _ in FUNCTIONAL_MAIN] + BRAND_NAMES)}
    for row in sorted(build['rules'], key=lambda r: (priority.get(r['name'], 99), r['name'].casefold())):
        cells = [row['name'], f'{row["total"]:,}']
        for client in CLIENTS:
            links = subscription(build, client, row['name'], compact=True)
            links = links.replace('[DOMAIN](', '[DOM](').replace('[IP-CIDR](', '[IP](')
            links = links.replace('[MRS 域名](', '[DOM](').replace(' | ', ' · ')
            cells.append(links)
        lines.append('| ' + ' | '.join(markdown_cell(value) for value in cells) + ' |')
    lines += ['<a name="bottom"></a>', '[↑ 顶部](#top) · [返回首页](README.md)']
    save('CATALOG.md', '\n\n'.join(_paragraph_blocks(lines)))


def source_docs(build):
    from resolver import Source
    source = Source(STATE / 'cache' / 'v2fly' / 'data')
    attrs = Counter(a for r in source.rules.values() for a in r.attrs)
    lock = json.loads((STATE / 'source-lock.json').read_text('utf-8'))
    commit = lock['primary']['commit']
    categories = [name for name in source.direct if name.startswith('category-')]
    lines = ['# 特别鸣谢', '[返回首页](../README.md) · [全部标签索引](UPSTREAM-TAGS.md) · [IP 体系方法](IP-SOURCES.md)', source_table(),
             '## V2Fly 的文件标签与属性',
             f'当前固定提交 [`{commit[:12]}`](https://github.com/v2fly/domain-list-community/tree/{commit}/data) 解析出 {len(source.direct):,} 个文件或关联标签、{len(categories)} 个 category-* 分类，以及 {len(source.rules):,} 条原始记录。已接入的上游分类会展开为平台细则与汇总；每个文件的生成、合并、汇总或范围外状态见[上游去向清单](../.ruleset/source-dispositions.json)。',
             '| 标记 | 含义与本仓库用法 | 原始记录数 |', '| --- | --- | ---: |',
             f'| `@ads` | 广告属性，生成 Ads | {attrs["ads"]} |',
             f'| `@telemetry` | 遥测属性，独立生成 Telemetry，同时纳入 Privacy | {attrs["telemetry"]} |',
             f'| `@cn` | 条目的大陆区域属性，配合业务边界分类 | {attrs["cn"]} |',
             f'| `@!cn` | 名为 !cn 的海外区域属性 | {attrs["!cn"]} |',
             '| `@-!cn` | include 过滤时排除带 !cn 属性的记录 | — |',
             '`category-*` 是可展开的分类清单；服务文件是平台规则；`@...` 是条目属性，三者用途不同。目标分类中的已命名服务会生成细则，分类文件直接列出的未命名域名仍进入汇总；无法映射的条目保留明确状态，不静默丢弃。Ads 采用 @ads、筛选后的 category-ads 和增补规则。category-ads-all 内的公司主站不按行业整表拦截。',
             '## 国内补充与业务边界',
             f'[fastoo](https://www.nodeseek.com/space/6028) 维护的[域名清单]({SOURCE_URL}) 用于交叉验证补全 China-Native，当前成功快照含 {build["source_valid_domain_count"]:,} 个唯一域名。清单仅含域名；构建时与已有规则和国际业务例外对照，冲突条目暂缓并入，其余补齐 China-Native。平台细则沿用服务分类，冲突见[清单](../region-conflicts.json)。',
             '例如 `z.ai` 的国际业务与 `zchat.z.ai` 的大陆业务分别处理。域名注册主体、备案、IP 所在地和实际业务区域分别记录，不能用其中一项替代全部判断。',
             '## 变化发现与证据',
             '[SukkaW/Surge](https://github.com/SukkaW/Surge) 同步时读取提交与变更文件记录；[dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 独立生成解析策略，保留覆盖差集。',
             '上游提交、哈希和血缘保存在 [.ruleset/source-lock.json](../.ruleset/source-lock.json)。每个 V2Fly 文件的生成、汇总、合并、排除或范围外状态见[上游去向清单](../.ruleset/source-dispositions.json)。MetaCubeX 独有文件与域名差异保存在候选清单，供后续分类复核，不直接覆盖正式规则。官方声明、技术关联与受控实测按证据强度复核；社区分类本身不等于逐域名官方确权。',
             '[MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的 GeoSite `.list` 会展开 include 后与 V2Fly 的细则和分类逐文件、逐条目对比；仅记录差异与遗漏候选，不自动采纳，也不重复计为独立归属证据。agh-rules-cn 的 `rules.txt` 按主机用途筛选，`user_rules.yaml` 中的域名及子域同时进入 Ads 和 Business Allow，其他拦截集合继续排除这些域名。更宽的父域冲突会移除并记录。`business_allow.yaml` 仅作审计；AI provider 仓库的官方出口 IP 保存在 `ai-ip-candidates.json`，不混入域名 canonical。',
             '[授权与署名](../NOTICE.md) · [PCDN 组件授权](../licenses/pcdn/NOTICE.md)']
    save('docs/SOURCES.md', '\n\n'.join(_paragraph_blocks(lines)))
    index = {'repository': 'v2fly/domain-list-community', 'commit': commit, 'attribute_records': dict(attrs), 'tags': []}
    lines = ['# 全部上游标签', '[来源分工](SOURCES.md) · [返回首页](../README.md)',
             '以下是当前快照的完整标签索引。点击标签打开固定提交的原文件；条数包含 include 展开后的去重记录，不表示本仓库全部采纳。',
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
    lines = ['# 规则格式与匹配范围', '[返回首页](../README.md)',
             '平台细则与分流总类使用精确域名、域名后缀。PCDN、Ads、Telemetry 还可能包含关键词、通配符或正则；按客户端能力转换。',
             '| 客户端 | 规则格式 | 拦截集合主订阅 |', '| --- | --- | --- |']
    for c, ext in CLIENTS.items():
        primary = '提供 YAML 时使用完整 YAML，其余使用 MRS' if c in {'Mihomo', 'Stash'} else ('SRS / JSON' if c == 'sing-box' else ext)
        lines.append(f'| {label(c)} | {ext}' + (' / .json' if c == 'sing-box' else '') + f' | {primary} |')
    lines += ['Mihomo / Stash 的完整 YAML 使用 classical 类型。通配符在支持正则的目标中转成锚定正则。Surge、Loon、Quantumult X 仅接收可等价转换的通配符；无法等价表达的正则保存在报告里。Shadowrocket 当前按可确认的通用语法输出。',
              '## 当前构建覆盖', '| 集合 | 客户端 | 域名条数 | 主订阅总条数 | 未表达原式 |', '| --- | --- | ---: | ---: | ---: |']
    for name in BLOCKS:
        report = build['blocking'][name]
        for client, info in report['client_coverage'].items():
            lines.append(f'| {name} | {label(client)} | {report["domain_rules"]:,} | {info["total"]:,} | {len(info["unrepresented"])} |')
    lines += ['## 未表达的原式', '下列条目保持原始匹配范围，没有用更宽的关键词替代。']
    for name in BLOCKS:
        report = build['blocking'][name]
        for client, info in report['client_coverage'].items():
            if info['unrepresented']:
                lines += [f'<details>\n<summary>{name} · {label(client)}：{len(info["unrepresented"])} 条</summary>\n\n```text\n' + '\n'.join(info['unrepresented']) + '\n```\n\n</details>']
    lines += ['## 去重与规则顺序',
              '拦截集合各自去重，分流文件移除明确的拦截条目，保留 Business Allow 对应的业务线路。单独订阅 Ads 即可拦截广告。需要额外保护投放等业务时，可将 Business Allow 放在拦截规则之前，并按业务选择直连或代理。宽泛父域保留正常平台业务，因此拦截订阅要先于总类、平台和直连订阅。总类与细则之间的包含关系保留，便于单独订阅。',
              '品牌集合包含品牌根标签和登记的产品细则。同一客户端配置中，独立产品规则应排在品牌规则前；索引行顺序不会改变客户端的匹配优先级。规则按主机匹配，共用主机或同一主机下的网页路径无法精确分开。Apple CN 与 APNs 继续单独维护，使用品牌集合时应先放置相应地区或直连细则。',
              '关键词和正则可以覆盖很大范围。指定输入中的 `pcdn`、`mcdn`、`hcdn` 关键词会命中 `ipcdn.apple.com`、`tripcdn.cn`、`dmcdn.net` 等普通域名。构建排除不能安全避开放行子域的关键词和模式，原式及原因见各组报告。',
              'DNS CN 用于国内解析端点，DNS Intl 和 DoT 用于国际解析端点。HTTPDNS 是应用内置解析拦截。独立 DNS 配置见 [DNS](../DNS/README.md)。',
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

[返回首页](../README.md) · [完整规则索引](../CATALOG.md) · [来源与授权](../NOTICE.md)

DNS 把域名查成 IP 地址。选择哪台服务器来查、怎样连接这台服务器、查到地址后怎样访问网站，分别由三处配置决定。

| 想控制什么 | 使用的规则 | 实际作用 |
| --- | --- | --- |
| 网站交给谁解析 | DNS Accelerate CN、Apple DNS CN、Google DNS CN | 在客户端的 DNS 设置中，将匹配的域名交给指定解析器。仅导入文件不会自动选服务器。 |
| 怎样连接解析器 | DNS CN、DNS Intl、DoH、DoT | 识别已知解析服务的域名或 IP，按客户端设置分配线路。DoH、DoT 分别通过 HTTPS、TLS 传输查询，导入端点清单不会自动开启加密。 |
| 网站走哪条线路 | Apple CN、Google CN、Microsoft CN 等 | 在普通分流中放在对应品牌之前，优先选择中国区业务线路。 |

DNS Intl 与 DoH 当前提供相同的域名和 IP。DoT 也会使用其中部分域名和相同的公共解析地址。按线路匹配时任选所需端点清单。要区分协议，请在客户端配置解析协议和端口。

例如下载 `dl.google.com` 上的文件，`Google DNS CN` 可以让国内解析器查询地址。`Google CN` 放在 `Google` 前面并选直连时，下载走直连。给 `Google CN` 换一个节点，下载线路也随之改变。其余 Google 服务继续按各自匹配的规则走。

## 下载与使用

""" + dns_table(build) + """

- 通用清单适合按域名指定国内解析。Apple 和 Google 两份可以单独启用，部分网络下可能更慢或无法访问，可单独撤掉对应的解析策略。
- TXT 使用 `+.` 域名后缀。MRS 为域名集合，JSON 和 SRS 为 sing-box 规则集。请在解析设置中引用，并选择 DNS 服务器。将整份清单指向 DIRECT 会改变业务线路。
- `DNS Hijacking.conf` 仅供 dnsmasq 处理已知异常应答。不要把里面的地址当作全局拒绝 IP。`Hijacking` 是另外的域名拦截订阅。
- `HTTPDNS` 是应用自带解析服务的拦截订阅。它可能影响依赖该服务的应用，且无法保证应用改用系统 DNS。业务必需的解析域名优先放行。

## Mihomo 设置对应关系

`nameserver-policy` 决定哪些域名由哪个服务器解析。`proxy-server-nameserver` 专门解析代理节点的域名。`direct-nameserver` 用于直连出口。如果已配置它，需检查 `direct-nameserver-follow-policy` 是否开启，默认不跟随域名策略。`respect-rules` 决定 DNS 连接是否遵循分流规则，启用时需配置 `proxy-server-nameserver`。

[Mihomo DNS 配置](https://wiki.metacubex.one/config/dns/) · [dnsmasq-china-list 适用范围](https://github.com/felixonmars/dnsmasq-china-list)
""")


def supporting_docs(build):
    repo = build['repository']
    _, raw = urls(repo)
    save('docs/PIPELINE.md', '''# 自动更新、缓存与生命周期

[返回首页](../README.md)

每天北京时间 03:30（UTC+8）定时运行一次。构建输入变化触发完整流程，单独上传 icons 图片时只更新图标索引。

## 一次构建会做什么

刷新平台 IP 来源和全国网段，验证缓存后再生成 [IP 覆盖表](IP-COVERAGE.md)。同步上游固定提交与 [fastoo](https://www.nodeseek.com/space/6028) 清单快照，解析分类、属性和 include，按业务边界整理规则。每次都重新计算全部拦截集合，核对公共解析端点，并确保 `user_rules.yaml` 全部进入 Ads 与 Business Allow，其他拦截集合继续排除这些域名，再输出八种客户端格式、GeoSite、订阅示例和 README。

手动运行只可跳过单元测试和新编译文件的可选往返检查。放行、订阅内容、DNS、二进制摘要和 GeoSite 发布核验始终执行。

### GeoSite 来源与差异复核

`python tools/loyalsoldier.py` 读取官方发布版本，校验文件大小、SHA-256、分组和属性数量。网络暂时不可用时只使用通过复验的缓存。校验失败、版本回退，或关键指标较上个版本下降超过 10% 时停止发布。`python tools/geo.py` 根据同一份缓存生成 GeoSite 和差异报告，`python tools/verify.py` 复核全部客户端范围、属性、兼容分组和差异明细。

首次同步建立分类基线。以后每个版本记录新增、移除和本仓库未映射的分组。国内、广告、国际 AI 和品牌差异只供复核。相同主机的精确匹配不能代表后缀，正则和关键词仅按相同类型和原式比较。

## 持久保存的文件

| 文件或目录 | 用途 |
| --- | --- |
| `.ruleset/cache/` | 最近成功的来源快照及下载元数据 |
| `.ruleset/source-lock.json` | 来源提交、摘要和血缘 |
| `.ruleset/brand-coverage.json` | 品牌、关联产品与待核对的上游分类及服务 |
| `.ruleset/catalog-audit.json` | 最终订阅的品牌漏项、相同内容及直连覆盖变化 |
| `.ruleset/compiler-input-hashes.json` | 各规则的编译输入及输出 SHA-256 |
| `.ruleset/rule-updates.json` | 规则内容摘要与上次变化时间，细则表格按北京时间显示 |
| `.ruleset/temporary.jsonl` | 临时生命周期状态、失败日及下次观察时间 |
| `.ruleset/dead.jsonl` | 确定失效记录 |
| `.ruleset/build-manifest.json` | 本次生成的全部规则、分类、动作和条数 |
| `.ruleset/blocking-tags.json` | Ads / Telemetry 属性的原始文件与行号及 Peter Lowe 去重、放行和暂缓记录 |
| `.ruleset/cache/loyalsoldier-geosite/` | 上游原件、来源、版本、SHA-256、分类基线和数量 |
| `.ruleset/loyalsoldier-sync.json` | 当前同步结果或缓存回退原因 |
| `.ruleset/geosite-audit.json` | 分类变化、双向差异统计、各组属性数量与处理结果 |
| `.ruleset/geosite-differences.tsv.gz` | 解压后按分组、方向、类型、域名或模式、处理结果查看明细 |
| `.ruleset/cache/network-lock.json` | Peter Lowe 两份清单的地址、PT-depiler 提交与快照摘要 |
| `.ruleset/*-report.json` | 拦截集合去重及各格式覆盖情况 |

未变化且哈希一致的编译输入复用已有 MRS / SRS。来源拉取失败时保留最近成功快照；来源移除的国内域名进入保留与生命周期流程。缓存随 main 分支提交，后续运行可继续使用。

## 国内直连生命周期

每天只观察到期记录，保存每次结果。连续 10 个自然日失败后进入观察期，第 3、6、9 天再观察；仍持续失败才移入确定失效文件。恢复成功会重置失败过程。

域名失效要求健康的独立 DNS 解析器共同返回 NXDOMAIN。超时、SERVFAIL、仅缺少 A 记录、HTTP 403/404 或 ping 失败都不足以判死。IP 端点只有带明确端口时才做 TCP 观察。

GitHub 托管运行器无法证明大陆网络可直连。存活、业务区域和 GeoIP 是不同字段；归类不能只靠运行器访问成功或 IP 所在国家决定。

## 新平台如何进入

V2Fly 全文件和 category-* 的变化进入候选报告；SukkaW 变更信号及国内覆盖差集补充发现。新服务依分类映射和业务边界生成细则，冲突进入复核记录。发现记录保留来源，同源复制按同一血缘统计。
''')
    save('docs/ICONS.md', f'''# 🎨 图标上传与订阅

[返回首页](../README.md)

图标均为1024px × 1024px的高清图标，订阅链接为：

> [{raw}/icons/icons.json]({raw}/icons/icons.json)

图片直接上传到 `icons/`。Actions 扫描 PNG、JPG、JPEG、WebP、GIF、SVG，按文件名生成图标条目；无需品牌目录或登记表。

[图标索引]({raw}/icons/icons.json) 中保留以下字段：

| 字段 | 内容 |
| --- | --- |
| `name` | Ruleset Icons |
| `description` | 高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。 |
| `author` | 当前 GitHub 账户名 |
| `repository` | 当前仓库的完整 HTTPS 链接 |
| `update_date` | 索引生成日期，UTC |
| `icons` | 图标名称、文件名与图片 URL |

例如 `icons/OpenAI.png` 自动生成名为 OpenAI 的条目。构建从 `GITHUB_REPOSITORY` 读取当前账户名和仓库名，拼成订阅链接、每张图标的图片链接及仓库链接；作者取账户名。改名后，下次构建自动更新。

图标 URL 可供客户端使用；JSON 索引是本仓库统一清单，具体导入入口按客户端要求选择。
''')
    example = ['# Quantumult X 远程规则订阅示例', '# proxy 对应本机已有代理策略；直连使用 direct，拦截使用 reject。', '', '[filter_remote]']
    example.append('# 仅拦广告时无需启用 Business Allow。广告投放或需要优先放行业务域名时，可取消下一行的注释，保留各域名原有的直连或代理策略。')
    example.append(f'# {raw}/Quantumult-X/Business%20Allow.list, tag=Business Allow, update-interval=86400')
    from block_sources import PRIVACY
    for name in BLOCKS:
        prefix = '# ' if name in PRIVACY else ''
        example.append(f'{prefix}{raw}/Quantumult-X/{name}.list, tag={name}, force-policy=reject, update-interval=86400')
    example.append('# 如需逐项选择隐私细则，先移除 Privacy，再启用上面相应的注释行。')
    example.append('# 以下两项可选。启用后，匹配的站点或 STUN 服务器将看到直连出口地址。')
    for name in ROUTES:
        example.append(f'# {raw}/Quantumult-X/{name}.list, tag={name}, force-policy=direct, update-interval=86400')
    for name in ('DNS CN', 'APNs', 'Foreign Direct'):
        example.append(f'{raw}/Quantumult-X/{quote(name, safe="")}.list, tag={name}, force-policy=direct, update-interval=86400')
    for name, _, _ in MAIN:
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
| [Country.mmdb](Country.mmdb) | 全球国家/地区查询；以 Loyalsoldier 的中国与私网覆盖生成 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的 Country-without-asn.mmdb，锁定提交并校验上游 SHA-256 |
| [ASN.mmdb](ASN.mmdb) | IP 对应 ASN | [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 官方月度原文件 |
| [GeoIP.dat](GeoIP.dat) | 国家、地区与上游 IP 集合 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的增强版 geoip.dat，和 China CIDR 共用锁定提交 |
| [GeoSite.dat](GeoSite.dat) | 本仓库分类、原生属性与兼容分组 | 八客户端共用的规则范围，另附 [Loyalsoldier](https://github.com/Loyalsoldier/v2ray-rules-dat) 的两个独立分组 |

Country.mmdb 和 GeoIP.dat 沿用 Loyalsoldier、GeoLite2 及其组件的许可和署名；ASN.mmdb 采用 DB-IP Lite 的 CC BY 4.0。各数据集继续遵循其上游授权，详见[授权与署名](../NOTICE.md)。

## GeoSite 使用方法

GeoSite 的集合名转为大写，空格替换为连字符，例如 `AI-INTL`、`CHINA-NATIVE`、`ADS`。域名、后缀、关键词和正则按本次规则同步编码。原 `GEMINI` 分组已停用，请改用 `GOOGLE-AI`。

| 常用写法 | 匹配范围 |
| --- | --- |
| `geosite:cn` | 与 `CHINA` 一致，含本土和外企中国区直连域名 |
| `geosite:category-ads-all` | 与 `ADS` 一致，默认包含 Business Allow 的所有域名和子域 |
| `geosite:category-ai-!cn` | 与本仓库 `AI-INTL` 一致 |
| `geosite:gfw`、`geosite:geolocation-!cn` | 两个独立的上游分组，按需启用。品牌中国区和直连例外应放在它们之前 |
| `geosite:google@cn`、`geosite:apple@cn` | 在对应品牌范围内只选带 `cn` 属性的记录。需要本仓库中国区细则时使用 `GOOGLE-CN`、`APPLE-CN` |

普通使用时将 `ADS` 设为拒绝并排在品牌和直连汇总之前。需要投放或相关登录服务时，先匹配 `BUSINESS-ALLOW` 并指定正常业务线路，再匹配 `ADS`。同一行的兼容名称和本仓库名称选一个即可。

原生属性取自 V2Fly 及对应的上游分组。只恢复现有匹配范围内有来源的标签，保留 `@cn`、`@!cn`、`@ads`、`@telemetry` 的原始记录范围。部分子域会单独出现，便于按标签筛选。品牌的属性子集和本仓库维护的地区细则可能不同。

[品牌与分类差异表](DIFFERENCES.md) · [完整报告](../.ruleset/geosite-audit.json) · [下载差异明细](../.ruleset/geosite-differences.tsv.gz) · [版本与校验值](../.ruleset/cache/loyalsoldier-geosite/lock.json)

`CHINA` 和 `CHINA-NATIVE` 在 GeoSite 中只匹配域名。要同时匹配大陆 IPv4 和 IPv6 网段，请配合 `GeoIP.dat` 的 `CN` 分组。使用其他来源的配置时，请先核对分组名。

资源摘要、结构解析和样本结果在 manifest 中保存。IP 地理位置不能单独证明业务区域或大陆网络可直连。
''')


def ip_coverage(build):
    from build import canonical_cidr_set
    groups = [('品牌', BRAND_NAMES), ('八类汇总', [n for n, _, _ in MAIN]),
              ('业务用途', [n for n, _, _ in FUNCTIONAL_MAIN]), ('放行与拦截', ['Business Allow', *BLOCKS]),
              ('直连', [n for n, _ in DIRECT]), ('网络服务与 DNS', list(NETWORK))]
    rows = rows_by_name(build)
    names = {n for _, group in groups for n in group}
    groups.append(('其他含 IP 的服务细则', sorted(n for n, r in rows.items() if n not in names and r.get('ip_cidr_count'))))
    lines = ['# IP 覆盖表', '', '[返回首页](../README.md) · [规则索引](../CATALOG.md) · [来源和筛选依据](IP-SOURCES.md)', '',
             '每次发布按实际规则重新统计。IPv4 和 IPv6 包含单个地址和网段。「合并后」去掉已包含的子网，并合并可相邻归并的网段，匹配范围保持不变。', '',
             '数量为 0 的订阅使用域名等条件匹配。共享 CDN、租户网段和一次解析结果不用于补齐地址。不同合集可能重叠，条数不能相加推算覆盖率。', '',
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
              '- HomeKit 仅覆盖可见的 `_hap._tcp.local` 发现名称。FaceTime 和 iMessage 的共享推送、身份服务和媒体流无法仅凭域名完全拆开。',
              '- Google 扣除 Google Cloud 客户网段。Amazon 当前只收录 AWS Chime 会议地址。Cloudflare 当前只收录公共解析器地址。',
              '- 上游正则单独记录在 [品牌审计](../.ruleset/brand-coverage.json)。两条 Google Play 规则已有品牌后缀覆盖。AWS DNS 的三条模式无法在所有客户端无损表达，未扩大为推测的根域名。',
              '- [品牌与产品核对](../.ruleset/catalog-audit.json) 检查每份已登记的细则是否包含在对应品牌内。未公开地址、动态分配和第三方托管服务可能无法按 IP 识别。']
    save('docs/IP-COVERAGE.md', '\n'.join(lines))


def generate(build):
    build = dict(build, repository=os.getenv('GITHUB_REPOSITORY', build['repository']))
    icons(build['repository'], build['built_at_utc'][:10])
    build['rule_update_dates'] = rule_update_dates(build)
    build['rule_file_counts'] = rule_file_counts(build)
    write_text_rule_headers(build)
    category_banners()
    homepage(build)
    ip_coverage(build)
    for client in CLIENTS:
        client_readme(build, client)
    catalog(build)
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
        print(json.dumps({'icons': icons(repo, dt.datetime.now(dt.timezone.utc).date().isoformat()), 'repository': repo}))
    else:
        generate(build)
