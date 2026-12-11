from __future__ import annotations
import argparse, datetime as dt, json, os
from urllib.parse import quote
from build import ROOT, STATE, SOURCE_URL, FORMAT_VERSION, CLIENTS, write_if_changed


def icons(repo, date):
    owner = repo.split('/', 1)[0]
    server = os.getenv('GITHUB_SERVER_URL', 'https://github.com').rstrip('/')
    raw = f'https://raw.githubusercontent.com/{repo}/main'
    folder = ROOT / 'icons'
    folder.mkdir(exist_ok=True)
    entries = []
    for path in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
        if path.is_file() and path.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'}:
            entries.append({'name': path.stem, 'file': path.name, 'url': f'{raw}/icons/{quote(path.name, safe="")}'})
    payload = {'name': 'Ruleset Icons', 'description': '高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。',
               'author': owner, 'repository': f'{server}/{repo}', 'update_date': date, 'icons': entries}
    write_if_changed(folder / 'icons.json', (json.dumps(payload, ensure_ascii=False, indent=2)+'\n').encode())
    return len(entries)


def generate(repo, date, source_stats, generated_count, conflicts):
    repo = repo or 'elianokk/ruleset'
    raw = f'https://raw.githubusercontent.com/{repo}/main'
    server = os.getenv('GITHUB_SERVER_URL', 'https://github.com').rstrip('/')
    icons(repo, date)
    categories = ['AI Intl', 'Games Intl', 'News-Intl', 'Media Intl', 'Social Intl', 'Payments Intl', 'Crypto', 'Banks', 'China-Native', 'Foreign Direct', 'China', 'pcdn']
    text = f"""# ruleset

[![Build and publish rules]({server}/{repo}/actions/workflows/build-and-publish.yml/badge.svg)]({server}/{repo}/actions/workflows/build-and-publish.yml)

八个客户端共用同一份域名来源和业务边界，规则、Geo 数据、图标索引和缓存均保存在唯一的 `main` 分支。

- 仓库：[{repo}]({server}/{repo}) · 构建日期：{date} UTC
- 当前生成 **{generated_count} 份聚合/平台规则**，各客户端一一对应；完整列表见 [规则目录](CATALOG.md)。
- 国内补充源：[cn-additional-list.txt]({SOURCE_URL})，当前成功快照 **{source_stats.get('valid_unique_domains', 0):,}** 个唯一域名。
- **{len(conflicts)}** 个补充源域名受到国际业务边界保护，详见 [冲突清单](region-conflicts.json)。

## 规则订阅

各客户端目录直接放订阅文件，点击文件下载 Raw 地址即可。账户名、仓库名与全部订阅地址均由 Actions 的当前仓库上下文生成；改名后的下一次构建会自动更新。

| 客户端 | 格式 | 目录 |
| --- | --- | --- |
| Mihomo | `.mrs` | [Mihomo](Mihomo/) |
| Stash | `.mrs` | [Stash](Stash/) |
| Surge | `.list` | [Surge](Surge/) |
| Loon | `.lsr` | [Loon](Loon/) |
| Quantumult X | `.list` | [Quantumult-X](Quantumult-X/) |
| Egern | `.yaml` | [Egern](Egern/) |
| Shadowrocket | `.list` | [Shadowrocket](Shadowrocket/) |
| sing-box | `.json` 和 `.srs` | [sing-box](sing-box/) |

聚合规则：""" + '、'.join(f'`{c}`' for c in categories) + f"""。

`China = China-Native ∪ Foreign Direct`。通常订阅 China 即可；需要拆分时改用后两份，避免重复订阅。平台细则与总类按需选择。只输出规则，不创建策略组；Quantumult X 按要求附带 `direct` / `proxy` / `reject` 字段和 [订阅示例](Quantumult-X/订阅示例.conf)。国内本土及外国企业大陆业务为 `direct`，国际业务及未拆分的混合业务为 `proxy`。规则匹配有顺序，PCDN 拦截与国际例外应置于宽泛直连之前。

平台与聚合规则使用精确域名和域名后缀；IP 数据独立放在 Geo 资源中。`pcdn` 额外包含关键词、通配符和正则，并在每次构建时优先从其他订阅中移除重复条目。宽泛父域保留正常业务，使用时把 PCDN 放在这些父域规则之前。

Mihomo / Stash 使用 `pcdn.yaml`（classical / yaml）即可单独加载完整 PCDN；`pcdn-extra.yaml` 保留为内容相同的完整兼容地址，两者任选一份。`pcdn.mrs` 仅保留域名部分，适合只需要域名匹配的场景。sing-box 与 Egern 完整承载高级匹配；Surge、Loon 和 Quantumult X 只在语义等价时把正则转为通配符，无法表达的原式写入 [兼容性报告](.ruleset/pcdn-report.json)。Shadowrocket 采用可确认的通用语法，尚未确认的高级匹配同样列在报告中。关键词按指定输入保留，但 `pcdn`、`mcdn`、`hcdn` 等关键词覆盖范围较宽，例如 `ipcdn.apple.com`、`tripcdn.cn`、`dmcdn.net` 也会命中。去重只针对明确域名，不以关键词命中结果推断平台归属。

## Geo 数据

[Country.mmdb](Geo/Country.mmdb)、[ASN.mmdb](Geo/ASN.mmdb)、[GeoIP.dat](Geo/GeoIP.dat)、[GeoSite.dat](Geo/GeoSite.dat)，附 [版本与来源](Geo/manifest.json)、[SHA256SUMS](Geo/SHA256SUMS)。Country/ASN 使用 DB-IP 月度 Lite；GeoIP 保留 V2Fly 官方发布文件；GeoSite 从本站客户端相同的域名集合生成。文件解析、哈希和抽样校验通过才发布，IP 地理位置不能代替业务归属判断。

## 图标

把图片直接平铺上传到 [icons/](icons/)，文件名即图标名。图片变化自动触发轻量更新，只重建 [icons.json]({raw}/icons/icons.json)，不下载规则源、不运行生命周期、不重新编译规则。

索引固定字段为 `name`、`description`、`author`、`repository`、`update_date`、`icons`；仓库字段是实际 GitHub 链接。描述为「高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。」没有 `updated_at`。这是统一资源索引，图标本身的 URL 可共用；客户端是否支持直接导入此索引，取决于其图标导入格式。

## 自动化与缓存

每天 **03:30（Asia/Singapore / 北京时间）** 定时运行，也可在 Actions 手动运行。GitHub 的定时任务可能延迟。流程为来源更新 → 分类及冲突检查 → 到期生命周期探测 → 八客户端编译 → Geo 更新 → 全量产物验收 → 同分支提交。构建失败时不提交新产物。

`.ruleset/cache/` 保存最后成功的来源快照、来源哈希、增量指纹。上游不变时跳过分类刷新，规则输入哈希与二进制内容哈希均匹配时复用 MRS/SRS；编译器通过独立 Actions 缓存复用。下载失败或数量异常下降时回退到最后成功快照，并在报告中标明原因。来源移除不等于死链，补充源已移除的域名继续保留并进入生命周期观察。

生命周期只有两个持久账本：[temporary.jsonl](.ruleset/temporary.jsonl) 保存当前观察/存活状态，[dead.jsonl](.ruleset/dead.jsonl) 保存确认失效条目，域名和 IP 按类型共存。每天只探测到期条目（每轮最多 5,000 条，失败序列优先）；正常条目 30 天复查，确认死链 90 天复查以恢复。首次有约数万条待检查，会分批处理，不能把排队状态解释为已经查活。

判死按新加坡自然日：两个健康递归解析器一致 NXDOMAIN 才记失败；连续 **10 天** 后，第 **+3、+6、+9 天** 再观察，三次仍失败才确认。超时、SERVFAIL、仅无 A 记录、HTTP 403/404、解析器异常均不直接判死。不使用 ping。指定了服务端口的 IP 才能做 TCP 端点观察。该流程检查存活，不证明中国大陆网络一定可直连。

## 来源与分类边界

你提供的域名清单直接补全 China-Native，不以企业主体种子池或人工逐条审批为前提。外国企业大陆业务保留 Foreign Direct。国内公司海外业务按业务划分进入国际分类；例如 `z.ai` 精确代理，`zchat.z.ai` 精确直连，`zhipuai.cn` / `bigmodel.cn` / `chatglm.cn` 后缀直连。

V2Fly 用于变动发现和社区分类；全部 `category-*` 都解析。新服务和分类变化写入可追溯候选报告。业务分类中 SukkaW 只做发现/冲突信号；单独的 PCDN 拦截规则按指定清单合并。dnsmasq-china-list 只做国内覆盖差集提示。来源血缘记录在 `.ruleset/source-lock.json`，同一来源的转抄不算独立证据。未接入 blackmatrix7，也不读取或迁移 Shunt_Rules。见 [来源与授权](NOTICE.md)。

此目录描述当前实际构建范围；并不宣称收录互联网上的全部服务或逐域名已获得官方确权。
"""
    write_if_changed(ROOT / 'README.md', text.encode())
    example = ['# Quantumult X 远程规则订阅示例', '# 将 proxy 替换成本机已有代理策略标签。', '', '[filter_remote]']
    example.append(f'{raw}/Quantumult-X/pcdn.list, tag=pcdn, force-policy=reject, update-interval=86400')
    for name in categories[:8] + ['China']:
        policy = 'direct' if name == 'China' else 'proxy'
        example.append(f'{raw}/Quantumult-X/{quote(name, safe="")}.list, tag={name}, force-policy={policy}, update-interval=86400')
    example += ['', '# 需要国内拆分时，用以下两条替换 China，去掉行首 #：']
    for name in ['China-Native', 'Foreign Direct']:
        example.append(f'# {raw}/Quantumult-X/{quote(name, safe="")}.list, tag={name}, force-policy=direct, update-interval=86400')
    write_if_changed(ROOT/'Quantumult-X'/'订阅示例.conf', ('\n'.join(example)+'\n').encode())


def catalog(build):
    repo = build['repository']
    raw = f'https://raw.githubusercontent.com/{repo}/main'
    lines = ['# 全部规则产物', '', f'共 {len(build["rules"])} 份规则；条数列为精确域名和后缀条数，不等于实际可匹配的域名总数；pcdn 的高级匹配与格式差异见文末。', '',
             '| 规则 | 分类 | Quantumult X | 条数 | ' + ' | '.join(CLIENTS) + ' |',
             '| --- | --- | --- | ---: | ' + ' | '.join('---' for _ in CLIENTS) + ' |']
    priority = {'pcdn': -1, 'China': 0, 'China-Native': 1, 'Foreign Direct': 2, 'AI Intl': 3, 'Games Intl': 4, 'News-Intl': 5, 'Media Intl': 6, 'Social Intl': 7, 'Payments Intl': 8, 'Crypto': 9, 'Banks': 10}
    for row in sorted(build['rules'], key=lambda r: (priority.get(r['name'], 20), r['name'].casefold())):
        name = row['name']; url = quote(name, safe='')
        links = []
        for client, ext in CLIENTS.items():
            link = f'[{ext}]({raw}/{client}/{url}{ext})'
            if client == 'sing-box': link += f' / [.json]({raw}/{client}/{url}.json)'
            if name == 'pcdn' and client in {'Mihomo', 'Stash'}:
                link = f'[.yaml 完整]({raw}/{client}/pcdn.yaml) / ' + link + ' 域名'
            links.append(link)
        lines.append(f'| {name} | {", ".join(row["categories"])} | {row["routing"]} | {row["total"]:,} | ' + ' | '.join(links) + ' |')
    lines += ['', '## PCDN 格式覆盖', '', '| 客户端 | 域名规则 | 高级匹配 | 未表达原式 |', '| --- | ---: | ---: | ---: |']
    for client, info in build['pcdn']['client_coverage'].items():
        extra = info.get('additional_rules', info.get('total', 0) - build['pcdn']['domain_rules'])
        lines.append(f"| {client} | {build['pcdn']['domain_rules']} | {extra} | {len(info['unrepresented'])} |")
    lines += ['', 'Mihomo / Stash 单独订阅 `pcdn.yaml` 即为完整版；`pcdn-extra.yaml` 是同内容的兼容地址，任选一份。`pcdn.mrs` 仅含域名。其他客户端使用表格中的主订阅。未表达原式保存在 `.ruleset/pcdn.txt`，具体差异见 `.ruleset/pcdn-report.json`。', '', '指定清单含宽泛关键词，仍可能匹配部分正常 CDN 域名；这是输入规则的匹配范围，并非已证明这些正常域名是 PCDN。']
    write_if_changed(ROOT/'CATALOG.md', ('\n'.join(lines)+'\n').encode())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--icons-only', action='store_true')
    args = parser.parse_args()
    build = json.loads((STATE/'build-manifest.json').read_text('utf-8'))
    repo = os.getenv('GITHUB_REPOSITORY', build['repository'])
    if args.icons_only:
        print(json.dumps({'icons': icons(repo, dt.datetime.now(dt.timezone.utc).date().isoformat()), 'repository': repo}))
    else:
        catalog(build)
