from __future__ import annotations
import argparse, datetime as dt, html, json, os
from collections import Counter
from urllib.parse import quote
from build import ROOT, STATE, SOURCE_URL, CLIENTS, write_if_changed

MAIN = [('AI Intl', 'AI Intl', '国际 AI 平台与开发者服务'),
        ('Games Intl', 'Games Intl', '国际游戏平台、游戏服务与社区'),
        ('News-Intl', 'News Intl', '国际新闻、通讯社、新闻直播与新闻音频'),
        ('Media Intl', 'Media Intl', '国际影视、音乐、播客与非新闻直播'),
        ('Social Intl', 'Social Intl', '国际社交、即时通信与社区'),
        ('Payments Intl', 'Payments Intl', '国际支付、收单、钱包与汇款'),
        ('Crypto', 'Crypto', '加密资产平台、钱包与相关网络服务'),
        ('Banks', 'Banks', '中国大陆以外的银行服务')]
DIRECT = [('China', '本土与外国企业大陆业务的直连合集'),
          ('China-Native', '中国大陆本土业务，包含国内补充清单'),
          ('Foreign Direct', '外国企业在中国大陆运营的业务')]
BLOCKS = ('pcdn', 'Ads', 'Telemetry')
AGGREGATES = {n for n, _, _ in MAIN} | {n for n, _ in DIRECT} | set(BLOCKS)
LABELS = {'Quantumult-X': 'Quantumult X'}


def label(client):
    return LABELS.get(client, client)


def save(path, text):
    write_if_changed(ROOT / path, (text.rstrip() + '\n').encode('utf-8'))


def urls(repo):
    server = os.getenv('GITHUB_SERVER_URL', 'https://github.com').rstrip('/')
    return server, f'https://raw.githubusercontent.com/{repo}/main'


def subscription(build, client, name, *, compact=False):
    _, raw = urls(build['repository'])
    base = f'{raw}/{client}/{quote(name, safe="")}'
    if client in {'Mihomo', 'Stash'} and name in BLOCKS and build['blocking'][name]['client_coverage'][client].get('additional_rules'):
        return f'[YAML]({base}.yaml) · [MRS 域名]({base}.mrs)'
    ext = CLIENTS[client]
    text = ext.removeprefix('.') if compact else '订阅'
    result = f'[{text}]({base}{ext})'
    if client == 'sing-box':
        result = f'[SRS]({base}.srs) · [JSON]({base}.json)'
    return result


def rows_by_name(build):
    return {r['name']: r for r in build['rules']}


def table(build, names, *, descriptions=None, client=None):
    rows = rows_by_name(build)
    clients = [client] if client else list(CLIENTS)
    headings = ['规则', '域名条数'] + (['说明'] if descriptions else []) + [label(c) for c in clients]
    result = ['| ' + ' | '.join(headings) + ' |',
              '| ' + ' | '.join(['---', '---:'] + (['---'] if descriptions else []) + ['---'] * len(clients)) + ' |']
    for name in names:
        if name not in rows:
            continue
        cols = [name, f'{rows[name]["total"]:,}']
        if descriptions:
            cols.append(descriptions.get(name, ''))
        cols.extend(subscription(build, c, name, compact=True) for c in clients)
        result.append('| ' + ' | '.join(cols) + ' |')
    return '\n'.join(result)


def fine_rows(build, category=None):
    return sorted((r for r in build['rules'] if r['name'] not in AGGREGATES and
                   (category is None or category in r['categories'])), key=lambda r: r['name'].casefold())


def all_fine_links(build, category, title):
    rows = fine_rows(build, category)
    _, raw = urls(build['repository'])
    links = [f'<a href="{raw}/Quantumult-X/{quote(r["name"], safe="")}.list">{html.escape(r["name"])}</a>' for r in rows]
    return (f'<details>\n<summary>{html.escape(title)}：全部 {len(rows)} 份细则</summary>\n\n'
            '<sub>' + ' · '.join(links) + '</sub>\n\n</details>')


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
| [国内补充清单](https://static-file-global.353355.xyz/rules/cn-additional-list.txt) | 直接补全 China-Native | 纯域名，无品牌或属性标签 |
| [SukkaW/Surge](https://github.com/SukkaW/Surge) | 提交与变更文件的发现、冲突信号 | 当前常规同步读取变更元数据 |
| [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 国内 DNS 加速覆盖差集提示 | `accelerated-domains.china.conf` |
| [DB-IP Lite](https://db-ip.com/db/download/ip-to-country-lite) | Country / ASN MMDB | 国家和 ASN 字段 |
| [V2Fly GeoIP](https://github.com/v2fly/geoip) | 官方 GeoIP.dat 原包 | 国家、地区与上游集合 |
| [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) / [SagerNet/sing-box](https://github.com/SagerNet/sing-box) | 二进制格式编译器 | MRS / SRS，参与格式转换 |'''


def homepage(build, icon_count):
    repo = build['repository']
    server, raw = urls(repo)
    by_name = rows_by_name(build)
    date = build['built_at_utc'][:10]
    fine_count = len(fine_rows(build))
    lines = [f'# ruleset\n\n[![Build and publish rules]({server}/{repo}/actions/workflows/build-and-publish.yml/badge.svg)]({server}/{repo}/actions/workflows/build-and-publish.yml)',
             '面向八个客户端的分流规则、Geo 数据与图标库。按实际业务区域分流：本土业务和外国企业的大陆业务直连，国际业务使用代理。',
             f'**{len(build["rules"])} 份规则 · {fine_count} 份平台细则 · {icon_count} 枚图标 · 构建日期 {date}（UTC）**',
             '## 全部规则',
             '选择客户端，进入对应 README 查看汇总、完整细则和订阅地址。',
             '| 客户端 | 规则格式 | 全部规则与使用说明 |', '| --- | --- | --- |']
    for client, ext in CLIENTS.items():
        fmt = '`.srs` / `.json`' if client == 'sing-box' else f'`{ext}`'
        if client in {'Mihomo', 'Stash'}:
            fmt += '；PCDN、Ads 另有完整 `.yaml`'
        lines.append(f'| {label(client)} | {fmt} | [{label(client)} README]({client}/README.md) |')
    lines += ['[跨客户端完整索引](CATALOG.md) · [格式差异](docs/COMPATIBILITY.md) · [更新与缓存](docs/PIPELINE.md) · [来源与标签](docs/SOURCES.md)',
              '## 总类与细则',
              '总类收录下列平台细则。总类和相应细则按需选用；同一总类已覆盖的细则无需重复订阅。下表提供八种客户端的订阅链接。',
              table(build, [n for n, _, _ in MAIN], descriptions={n: d for n, _, d in MAIN}),
              '下方列出当前构建中的全部细则，点击名称查看 Quantumult X 规则；其他格式见上方客户端 README。细则以平台或服务商为单位。']
    lines += [all_fine_links(build, category, name) for name, category, _ in MAIN]
    lines += ['## 直连集合',
              '`China = China-Native ∪ Foreign Direct`。需要整个直连合集时选 China；需要拆分管理时选另外两份。',
              table(build, [n for n, _ in DIRECT], descriptions=dict(DIRECT)),
              all_fine_links(build, 'China-Native', '国内本土业务'),
              all_fine_links(build, 'Foreign Direct', '外国企业大陆业务'),
              '国内品牌细则直接使用品牌名；外国企业大陆业务可使用 `China` 后缀。国内企业的海外业务进入对应国际总类。混合业务尚未拆开时，Quantumult X 使用 `proxy`。',
              '## PCDN、广告与遥测',
              table(build, BLOCKS, descriptions={'pcdn': 'PCDN 拦截', 'Ads': 'V2Fly 的 @ads 属性', 'Telemetry': 'V2Fly 的 @telemetry 属性，已移除与 Ads 重复的条目'}),
              '重复条目依次保留在 `pcdn → Ads → Telemetry`。明确的拦截域名从分流规则中移除；正常业务的父域继续保留。广告与遥测依上游属性提取，收录范围见[标签索引](docs/UPSTREAM-TAGS.md)。',
              'Mihomo、Stash 的 PCDN、Ads 使用完整 YAML；对应 MRS 只含域名部分。Telemetry 仅含域名，直接使用 MRS。sing-box 的 JSON 与 SRS 均保留域名、关键词和正则。各格式未表达的原式及条数见[兼容性说明](docs/COMPATIBILITY.md)。',
              '建议顺序：**PCDN → Ads → Telemetry → 国际业务与例外 → 直连集合 → 本机兜底规则**。宽泛关键词可能命中正常 CDN，订阅前可查看[匹配范围说明](docs/COMPATIBILITY.md)。',
              '## Geo 数据',
              f'[Country.mmdb]({raw}/Geo/Country.mmdb) · [ASN.mmdb]({raw}/Geo/ASN.mmdb) · [GeoIP.dat]({raw}/Geo/GeoIP.dat) · [GeoSite.dat]({raw}/Geo/GeoSite.dat)',
              '[资源说明](Geo/README.md) · [版本与来源](Geo/manifest.json) · [SHA256SUMS](Geo/SHA256SUMS)。GeoSite 与本次客户端规则同步生成；域名分流规则本身不混入 IP 段。',
              '## 图标',
              f'将图片直接上传到 `icons/`，Actions 自动更新[图标索引]({raw}/icons/icons.json)。所有图片平铺存放。',
              '索引保留图标库名称、说明、作者、仓库链接、更新日期和图标列表。作者与完整仓库链接取自当前仓库；改名后的下一次构建自动更新。见[图标说明](docs/ICONS.md)。',
              '## 自动更新',
              '每天 03:30（UTC+8）更新；修改构建输入或上传图标也会触发。首次构建保存成功快照、来源版本、编译哈希和生命周期记录，后续复用未变化的输入。',
              '国内域名连续 10 个自然日失败后进入观察期，在第 3、6、9 天追加观察；仍失败才进入确定失效文件。临时记录与确定失效记录分开保存。DNS 超时、HTTP 错误或 ping 不通均不单独判死。',
              'GitHub 托管运行器的连通结果只能反映该运行器所在网络。国内直连归属由业务边界和来源决定，存活探测用于维护生命周期。详见[自动化流程](docs/PIPELINE.md)。',
              '## 来源与标签', source_table(),
              '[全部上游标签](docs/UPSTREAM-TAGS.md) · [来源分工与属性解释](docs/SOURCES.md) · [授权与署名](NOTICE.md)',
              '规则问题请附客户端、规则名和出现问题的域名，在 [Issues](' + server + '/' + repo + '/issues) 提交。']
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


def client_readme(build, client):
    heading = label(client)
    blocking = build['blocking']
    lines = [f'# {heading} 规则订阅',
             f'[返回首页](../README.md) · [跨客户端索引](../CATALOG.md) · [格式差异](../docs/COMPATIBILITY.md)',
             f'当前生成 {len(build["rules"])} 份规则，其中平台细则 {len(fine_rows(build))} 份。订阅列均为可复制的 Raw 地址。',
             '## 规则格式']
    if client in {'Mihomo', 'Stash'}:
        lines += ['平台和总类使用 `.mrs`。PCDN、Ads 的完整订阅为 `.yaml`，加载时使用 `behavior: classical`、`format: yaml`；对应 MRS 仅保留精确域名与域名后缀。完整 YAML 已包含域名部分，选择 YAML 时无需叠加同名 MRS。Telemetry 仅含域名，直接订阅 `.mrs`。']
    elif client == 'sing-box':
        lines += ['每份规则同时提供 `.srs` 二进制和 `.json` 源文件，两者表达同一组条件。SRS 适合订阅，JSON 方便查看。拦截集合保留关键词和正则。']
    elif client == 'Egern':
        lines += ['使用原生 `.yaml` 规则集，域名放入 `domain_set`、`domain_suffix_set`；拦截集合同时使用 `domain_keyword_set`、`domain_regex_set`。']
    elif client == 'Quantumult-X':
        lines += ['使用 `.list`。规则附带策略字段：直连业务为 `direct`，国际及混合业务为 `proxy`，PCDN、Ads、Telemetry 为 `reject`。将 `proxy` 对应到本机已有代理策略。',
                  '[远程规则订阅示例](订阅示例.conf) 可查看订阅顺序；示例没有创建代理节点或策略组。']
    else:
        lines += [f'使用 `{CLIENTS[client]}`，每行只包含规则条件。将订阅绑定到本机的代理、直连或拦截动作；本目录不生成策略组。']
    lines += ['建议顺序：PCDN → Ads → Telemetry → 国际业务与例外 → China（或拆分直连集合）→ 本机兜底。',
              '## 总类汇总', table(build, [n for n, _, _ in MAIN], descriptions={n: d for n, _, d in MAIN}, client=client),
              '## 直连集合', table(build, [n for n, _ in DIRECT], descriptions=dict(DIRECT), client=client),
              'China 已包含 China-Native 和 Foreign Direct，按需选择合并或拆分订阅。',
              '## 拦截集合', table(build, BLOCKS, client=client),
              '| 集合 | 当前格式表达条数 | 未表达原式 |', '| --- | ---: | ---: |']
    for name in BLOCKS:
        info = blocking[name]['client_coverage'][client]
        lines.append(f'| {name} | {info["total"]:,} | {len(info["unrepresented"])} |')
    lines += ['上表按当前主订阅计数；Mihomo、Stash 的 PCDN、Ads 以完整 YAML 为准，Telemetry 以 MRS 为准。域名条数与高级匹配分开统计。未表达原式保存在[格式差异](../docs/COMPATIBILITY.md)和 `.ruleset/*-report.json`。',
              '## 全部平台细则',
              '条数为精确域名与域名后缀的条目数。总类订阅已包含对应细则；下面完整列出当前产物。',
              '| 细则 | 所属集合 | 域名条数 | 订阅 |', '| --- | --- | ---: | --- |']
    for row in fine_rows(build):
        lines.append(f'| {row["name"]} | {", ".join(row["categories"])} | {row["total"]:,} | {subscription(build, client, row["name"], compact=True)} |')
    lines += ['[来源与标签](../docs/SOURCES.md) · [缓存与生命周期](../docs/PIPELINE.md) · [授权](../NOTICE.md)']
    save(f'{client}/README.md', '\n\n'.join(_paragraph_blocks(lines)))


def catalog(build):
    lines = ['# 全部规则产物', f'当前共 {len(build["rules"])} 份规则，包含 {len(fine_rows(build))} 份平台细则。条数为精确域名与后缀条目数，拦截集合的高级表达见[格式差异](docs/COMPATIBILITY.md)。',
             '[返回首页](README.md)', '| 规则 | 所属集合 | Quantumult X 动作 | 域名条数 | ' + ' | '.join(label(c) for c in CLIENTS) + ' |',
             '| --- | --- | --- | ---: | ' + ' | '.join('---' for _ in CLIENTS) + ' |']
    priority = {n: i for i, n in enumerate(list(BLOCKS) + [n for n, _ in DIRECT] + [n for n, _, _ in MAIN])}
    for row in sorted(build['rules'], key=lambda r: (priority.get(r['name'], 99), r['name'].casefold())):
        lines.append('| ' + ' | '.join([row['name'], ', '.join(row['categories']), row['routing'], f'{row["total"]:,}'] +
                                      [subscription(build, c, row['name'], compact=True) for c in CLIENTS]) + ' |')
    save('CATALOG.md', '\n\n'.join(_paragraph_blocks(lines)))


def source_docs(build):
    from resolver import Source
    source = Source(STATE / 'cache' / 'v2fly' / 'data')
    attrs = Counter(a for r in source.rules.values() for a in r.attrs)
    lock = json.loads((STATE / 'source-lock.json').read_text('utf-8'))
    commit = lock['primary']['commit']
    categories = [name for name in source.direct if name.startswith('category-')]
    lines = ['# 来源与标签', '[返回首页](../README.md) · [全部标签索引](UPSTREAM-TAGS.md)', source_table(),
             '## V2Fly 的文件标签与属性',
             f'当前固定提交 [`{commit[:12]}`](https://github.com/v2fly/domain-list-community/tree/{commit}/data) 解析出 {len(source.direct):,} 个文件或关联标签、{len(categories)} 个 category-* 分类，以及 {len(source.rules):,} 条原始记录。全部 category-* 都参与解析。实际生成哪些业务规则，取决于分类注册表和边界映射。',
             '| 标记 | 含义与本仓库用法 | 原始记录数 |', '| --- | --- | ---: |',
             f'| `@ads` | 广告属性，生成 Ads | {attrs["ads"]} |',
             f'| `@telemetry` | 遥测属性，生成 Telemetry；与 Ads 重复时保留在 Ads | {attrs["telemetry"]} |',
             f'| `@cn` | 条目的大陆区域属性，配合业务边界分类 | {attrs["cn"]} |',
             f'| `@!cn` | 名为 !cn 的海外区域属性 | {attrs["!cn"]} |',
             '| `@-!cn` | include 过滤时排除带 !cn 属性的记录 | — |',
             '`category-*` 是包含其他文件的分类清单；服务文件是平台规则；`@...` 是条目属性，三者用途不同。Ads 只取实际带 @ads 的记录，不把整个广告行业总类当成广告拦截表。',
             '## 国内补充与业务边界',
             f'[国内补充清单]({SOURCE_URL}) 以纯域名直接补齐 China-Native，当前成功快照 {build["source_valid_domain_count"]:,} 个唯一域名。源中没有企业和品牌字段，聚合补漏不依赖这些字段。已有国际业务例外单独保留，冲突见[清单](../region-conflicts.json)。',
             '例如 `z.ai` 的国际业务与 `zchat.z.ai` 的大陆业务分别处理。域名注册主体、备案、IP 所在地和实际业务区域分别记录，不能用其中一项替代全部判断。',
             '## 变化发现与证据',
             '[SukkaW/Surge](https://github.com/SukkaW/Surge) 的常规同步当前读取提交与变更文件元数据；[dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 用于加速覆盖差集。两者产生发现和复核信号，不自动覆盖既有业务边界。',
             '上游提交、哈希和血缘保存在 [.ruleset/source-lock.json](../.ruleset/source-lock.json)。同源转抄按同一 lineage_group 统计。官方声明、技术关联与受控实测按证据强度复核；社区分类本身不等于逐域名官方确权。',
             '编译器仓库只负责格式转换；MetaCubeX 聚合数据没有作为独立确权票接入。',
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
        primary = 'PCDN / Ads 用完整 YAML；Telemetry 用 MRS' if c in {'Mihomo', 'Stash'} else ('SRS / JSON' if c == 'sing-box' else ext)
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
              '相同明确域名及被明确拦截后缀覆盖的子域，依次保留在 PCDN、Ads、Telemetry；分流文件移除这些明确条目。宽泛父域保留正常平台业务，因此拦截订阅要先于总类、平台和直连订阅。总类与细则之间的包含关系保留，便于单独订阅。',
              '关键词和正则可以覆盖很大范围。指定输入中的 `pcdn`、`mcdn`、`hcdn` 关键词会命中 `ipcdn.apple.com`、`tripcdn.cn`、`dmcdn.net` 等普通域名。构建保留输入范围，跨文件清理只使用明确域名与后缀。',
              '本轮新增的 `*.mountaintoys.cn`、`*.szbdyd.com`、`mcdn.bilivideo.net` 和 `(cn-.*\\.bilivideo\\.(com|cn))` 已加入 PCDN。正则的外层 `/.../` 是输入分隔符，输出保存其内部表达式。',
              '[PCDN 报告](../.ruleset/pcdn-report.json) · [Ads 报告](../.ruleset/ads-report.json) · [Telemetry 报告](../.ruleset/telemetry-report.json)']
    save('docs/COMPATIBILITY.md', '\n\n'.join(_paragraph_blocks(lines)))


def supporting_docs(build):
    repo = build['repository']
    _, raw = urls(repo)
    save('docs/PIPELINE.md', '''# 自动更新、缓存与生命周期

[返回首页](../README.md)

每天 03:30（Asia/Singapore，UTC+8）运行。构建输入变化触发完整流程，单独上传 icons 图片时只更新图标索引。

## 一次构建会做什么

同步上游固定提交与国内补充快照，解析分类、属性和 include，按业务边界整理规则。之后提取 Ads、Telemetry，与 PCDN 按顺序去重，再输出八种客户端格式、GeoSite、订阅示例和 README。

常规定时流程包含构建检查；手动运行可关闭检查。关闭时只执行生成与编译，测试套件、二进制往返检查和发布产物验证会跳过。

## 持久保存的文件

| 文件或目录 | 用途 |
| --- | --- |
| `.ruleset/cache/` | 最近成功的来源快照及下载元数据 |
| `.ruleset/source-lock.json` | 来源提交、摘要和血缘 |
| `.ruleset/compiler-input-hashes.json` | 各规则的编译输入及输出 SHA-256 |
| `.ruleset/temporary.jsonl` | 临时生命周期状态、失败日及下次观察时间 |
| `.ruleset/dead.jsonl` | 确定失效记录 |
| `.ruleset/build-manifest.json` | 本次生成的全部规则、分类、动作和条数 |
| `.ruleset/blocking-tags.json` | Ads / Telemetry 属性的原始文件与行号 |
| `.ruleset/*-report.json` | 拦截集合去重及各格式覆盖情况 |

未变化且哈希一致的编译输入复用已有 MRS / SRS。来源拉取失败时保留最近成功快照；来源移除的国内域名进入保留与生命周期流程。缓存随 main 分支提交，后续运行可继续使用。

## 国内直连生命周期

每天只观察到期记录，保存每次结果。连续 10 个自然日失败后进入观察期，第 3、6、9 天再观察；仍持续失败才移入确定失效文件。恢复成功会重置失败过程。

域名失效要求健康的独立 DNS 解析器共同返回 NXDOMAIN。超时、SERVFAIL、仅缺少 A 记录、HTTP 403/404 或 ping 失败都不足以判死。IP 端点只有带明确端口时才做 TCP 观察。

GitHub 托管运行器无法证明大陆网络可直连。存活、业务区域和 GeoIP 是不同字段；归类不能只靠运行器访问成功或 IP 所在国家决定。

## 新平台如何进入

V2Fly 全文件和 category-* 的变化进入候选报告；SukkaW 变更信号及国内覆盖差集补充发现。新服务依分类映射和业务边界生成细则，冲突进入复核记录。发现记录保留来源，同源复制按同一血缘统计。
''')
    save('docs/ICONS.md', f'''# 图标上传与订阅

[返回首页](../README.md)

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

例如 `icons/OpenAI.png` 自动生成名为 OpenAI 的条目。账户或仓库改名后，下一次构建使用当前 `GITHUB_REPOSITORY` 更新作者、仓库及订阅地址。

图标 URL 可供客户端使用；JSON 索引是本仓库统一清单，具体导入入口按客户端要求选择。
''')
    example = ['# Quantumult X 远程规则订阅示例', '# proxy 对应本机已有代理策略；直连使用 direct，拦截使用 reject。', '', '[filter_remote]']
    for name in BLOCKS:
        example.append(f'{raw}/Quantumult-X/{name}.list, tag={name}, force-policy=reject, update-interval=86400')
    for name, _, _ in MAIN:
        example.append(f'{raw}/Quantumult-X/{quote(name, safe="")}.list, tag={name}, force-policy=proxy, update-interval=86400')
    example.append(f'{raw}/Quantumult-X/China.list, tag=China, force-policy=direct, update-interval=86400')
    example += ['', '# 拆分直连时用下列两条替换 China，去掉行首 #：']
    for name in ('China-Native', 'Foreign Direct'):
        example.append(f'# {raw}/Quantumult-X/{quote(name, safe="")}.list, tag={name}, force-policy=direct, update-interval=86400')
    save('Quantumult-X/订阅示例.conf', '\n'.join(example))


def geo_readme():
    save('Geo/README.md', '''# Geo 数据资源

[返回首页](../README.md) · [版本与来源](manifest.json) · [SHA256SUMS](SHA256SUMS)

| 资源 | 内容 | 来源 |
| --- | --- | --- |
| [Country.mmdb](Country.mmdb) | IP 国家数据库 | [DB-IP Lite](https://db-ip.com/db/download/ip-to-country-lite) 官方月度原文件 |
| [ASN.mmdb](ASN.mmdb) | IP 对应 ASN | [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 官方月度原文件 |
| [GeoIP.dat](GeoIP.dat) | 国家、地区及上游 IP 集合 | [V2Fly GeoIP](https://github.com/v2fly/geoip) 官方发布原包 |
| [GeoSite.dat](GeoSite.dat) | 本仓库总类、平台与拦截集合 | 与八个客户端使用相同规则生成 |

DB-IP Lite 采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，数据署名归 DB-IP。GeoIP 保留上游 CC BY-SA 4.0 和组件署名；本仓库没有将这些数据统一改授 MIT。

GeoSite 的集合名转为大写，空格替换为连字符，例如 `AI-INTL`、`CHINA-NATIVE`、`ADS`。域名、后缀、关键词和正则按本次规则同步编码。

资源摘要、结构解析和样本结果在 manifest 中保存。IP 地理位置不能单独证明业务区域或大陆网络可直连。
''')


def generate(build):
    build = dict(build, repository=os.getenv('GITHUB_REPOSITORY', build['repository']))
    count = icons(build['repository'], build['built_at_utc'][:10])
    homepage(build, count)
    for client in CLIENTS:
        client_readme(build, client)
    catalog(build)
    source_docs(build)
    compatibility(build)
    supporting_docs(build)
    geo_readme()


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
