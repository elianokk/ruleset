"""Check what a client will actually match after merges, filters and region updates."""
from collections import Counter, defaultdict
from ipaddress import collapse_addresses, ip_network
import json
import re
from urllib.parse import unquote

from block_sources import NAMES
from build import ROOT, STATE, BuildError, write_if_changed
from business_allow import load as business_allow
from catalog_audit import read_scopes
from dns_policy import DOT
from ip_rules import KAKAO_API_HOSTS
from routing_quality import (DIRECT, MAIN, PAIRS, VERIFIED, encode, overlaps, owner_rule,
                             policies, risk, verified_use)

REPORT = STATE / 'quality-report.json'
PAGE = ROOT / 'docs/QUALITY.md'
NORMAL = set('''account.apple.com appleid.apple.com login.live.com login.microsoftonline.com
    accounts.google.com www.recaptcha.net challenges.cloudflare.com apple-pay-gateway.apple.com
    cn-apple-pay-gateway.apple.com push.apple.com api.push.apple.com swcdn.apple.com
    iosapps.itunes.apple.com update.microsoft.com ipcdn.apple.com tripcdn.cn dmcdn.net
    api.cohere.com dashscope-intl.aliyuncs.com'''.split())
# Host, subscription order, expected matches in that order (including fallbacks).
CASES = [
    ('dashscope-intl.aliyuncs.com', ['AI Intl', 'China-Native'], ['AI Intl', 'China-Native']),
    ('iosapps.itunes.apple.com', ['Apple CN', 'App Store', 'Apple'], ['Apple CN', 'App Store', 'Apple']),
    ('api.push.apple.com', ['APNs', 'Apple'], ['APNs', 'Apple']),
    ('cn-apple-pay-gateway.apple.com', ['Payments Intl', 'Apple CN', 'Apple Pay'], ['Apple CN', 'Apple Pay']),
    ('apple-pay-gateway.apple.com', ['Apple CN', 'Payments Intl', 'Apple Pay'], ['Payments Intl', 'Apple Pay']),
    ('music.youtube.com', ['YouTube Music', 'YouTube', 'Google'], ['YouTube Music', 'YouTube', 'Google']),
    ('gitlab-assets.oss-cn-hongkong.aliyuncs.com', ['Gitlab', 'China'], ['Gitlab', 'China']),
    ('api.cohere.com', ['Talkatone', 'VoIP', 'Cohere', 'AI Intl'], ['Cohere', 'AI Intl']),
    ('duolingo.cn', ['China-Native', 'Duolingo CN', 'Foreign Direct', 'China'],
     ['Duolingo CN', 'Foreign Direct', 'China']),
]


# Test the mainland endpoint and its global counterpart independently. A CN
# service may also belong to its global brand, but never to China-Native.
for service, hosts, brand in [
    ('PayPal CN', 'www.paypal.cn objects.paypal.cn', None), ('Nike CN', 'www.nike.com.cn', None),
    ('Apple CN', 'apzones.com probe.apzones.com icloud.com.cn probe.icloud.com.cn', 'Apple'),
    ('Pearson CN', 'www.pearson.com.cn www.pearsonpte.com.cn', 'Pearson'),
    ('Acer CN', 'www.acer.com.cn', 'Acer'),
    ('Duolingo CN', 'englishtest.duolingo.cn det-api.duolingo.cn englishtest-static.duolingo.cn '
                    'localization-duostrings.duolingo.cn', 'Duolingo'),
]:
    expected = [service, 'Foreign Direct', 'China'] + ([brand] if brand else [])
    for host in hosts.split():
        CASES.append((host, ['China-Native', *expected, *MAIN, 'iCloud'], expected))

for hosts, expected in [
    ('englishtest.duolingo.com det-api.duolingo.com localization-duostrings.duolingo.com', ['Duolingo']),
    ('api-m.paypal.com', ['PayPal', 'Payments Intl']), ('www.nike.com', ['Nike', 'E-commerce']),
    ('www.pearson.com www.pearsonvue.com www.pearsonpte.com mypte.pearsonpte.com', ['Pearson']),
    ('www.acer.com www.acer-group.com', ['Acer']),
    ('quickbooks.api.intuit.com turbotax.intuit.com mailchimp.com creditkarma.com', ['Intuit']),
    ('icloud.apple.com probe.icloud.apple.com', ['iCloud', 'Apple']),
    ('account.apple.com appleid.apple.com appleid.cdn-apple.com idmsa.apple.com gsa.apple.com',
     ['Apple Account', 'Apple']),
]:
    for host in hosts.split():
        CASES.append((host, [*DIRECT, 'China', *expected], expected))

CASES.append(('updates.cdn-apple.com', ['iCloud', 'Apple Account', 'Apple CDN CN', 'Apple CN', 'Apple'],
              ['Apple CDN CN', 'Apple CN', 'Apple']))
for host in ('appleid.cdn-apple.com', 'cdn-apple.com'):
    CASES.append((host, ['iCloud', 'Apple'], ['Apple']))
for subdomain in sorted(KAKAO_API_HOSTS):
    expected = ['KakaoTalk', 'Social Intl', 'Kakao'] if subdomain == 'talk-apps' else ['Kakao']
    CASES.append((subdomain + '.kakao.com', ['KakaoTalk', *MAIN, 'Kakao', 'China'], expected))
for host, category in [('auth.kakaobank.com', 'Banks'), ('www.kakaopay.com', 'Payments Intl'),
                       ('fe.kakaopaycdn.com', 'Payments Intl'), ('www.melon.com', 'Media Intl'),
                       ('webofficial.kakaogames.com', 'Games Intl'), ('www.kakaogamescorp.com', 'Games Intl')]:
    CASES.append((host, ['KakaoTalk', *MAIN, 'Kakao', 'China'], [category, 'Kakao']))

TENANTS = {
    'ipgeo.vercel.app': ['IP Check'], 'dropbox.zendesk.com': ['Dropbox', 'Cloud Storage'],
    'hammerandchisel.ssl.zendesk.com': ['Discord', 'Communication', 'Social Intl'],
    'himalaya-exchange.zendesk.com': ['Guo', 'News-Intl'], 'onekey.zendesk.com': ['OneKey', 'Crypto'],
    'pod-15-sunco-ws.zendesk.com': ['RedotPay', 'Payments Intl'],
    'redotpay.zendesk.com': ['RedotPay', 'Payments Intl'], 'supercell.zendesk.com': ['Supercell', 'Games Intl'],
    'yonder-insurance.zendesk.com': ['Yonder', 'Payments Intl'],
}
BLOCKED_CHILDREN = {
    'metrics.icloud.com': ('iCloud', 'Ads', 'Trackers'),
    'mcs-va.tiktokv.com': ('TikTok', 'Ads', 'Trackers'),
    'ad-instantpage-sg.tiktokv.com.edgekey.net': ('TikTok', 'Privacy', 'Trackers'),
    'mon-boot.tiktokv.com.edgekey.net': ('TikTok', 'Privacy', 'Trackers'),
    'ad.tiktokv.us': ('TikTok', 'Privacy', 'Trackers'),
    'analytics-ipv6.tiktokw.us': ('TikTok', 'Privacy', 'Analytics'),
}
NORMAL.update(host for host, _, _ in CASES if not host.startswith('probe.'))
NORMAL.update(VERIFIED)
NORMAL.update(TENANTS)
NORMAL.update(host.split('.', 1)[1] for host in BLOCKED_CHILDREN)


def check_shared(scopes):
    for name, scope in scopes.items():
        for root in ('vercel.app', 'zendesk.com', 'intuit'):
            if ('suffix', root) in scope:
                raise BuildError(f'{name}: unreviewed shared or top-level suffix {root}')
    for name, hosts in {'PayPal CN': ['www.paypal.cn', 'objects.paypal.cn'], 'Nike CN': ['www.nike.com.cn'],
                        'Pearson CN': ['www.pearsonpte.com.cn'], 'KakaoTalk': ['talk-apps.kakao.com'],
                        'Apple Account': ['appleid.apple.com', 'appleid.cdn-apple.com', 'account.apple.com',
                                          'idmsa.apple.com', 'gsa.apple.com']}.items():
        for host in hosts:
            if ('exact', host) not in scopes[name] or owner_rule(scopes[name], 'probe.' + host):
                raise BuildError(f'{name} must match only this exact host: {host}')
    for host, expected in TENANTS.items():
        hits = matches(scopes, scopes, host)
        if set(hits) != set(expected):
            raise BuildError(f'{host} expected {expected}, matched {hits}')


def check_blocked_children(scopes, order):
    for host, (product, first, detail) in BLOCKED_CHILDREN.items():
        parent = host.split('.', 1)[1]
        hits = matches(scopes, order, host)
        if (not hits or hits[0] != first or not owner_rule(scopes[product], parent)
                or not owner_rule(scopes[product], host)
                or any(not owner_rule(scopes[name], host) for name in {first, detail, 'Privacy'})):
            raise BuildError(f'{host} must match {first} before {product}, keep {detail} and {parent}: {hits}')


def example_order(text):
    result = []
    for line in text.splitlines():
        if not line.strip().startswith('https://'):
            continue
        url, *options = (part.strip() for part in line.split(','))
        filename = unquote(url.rsplit('/', 1)[-1])
        name = filename.removesuffix('.list')
        if name in result or not filename.endswith('.list'):
            raise BuildError(f'Invalid Quantumult X subscription: {filename}')
        expected = 'proxy' if name in MAIN else 'reject' if name in NAMES else 'direct'
        actions = [opt for opt in options if opt.startswith('force-policy=')]
        if actions != ['force-policy=' + expected]:
            raise BuildError(f'Quantumult X example: {name} must use {expected}, found {actions}')
        result.append(name)
    required = {*MAIN, 'Foreign Direct', 'China', 'DNS CN', 'APNs', 'Ads', 'pcdn', 'Privacy', 'HTTPDNS', 'Hijacking'}
    if set(result) != required:
        raise BuildError(f'Quantumult X example changed active subscriptions: {sorted(required ^ set(result))}')
    return result


def matches(scopes, order, host):
    return [name for name in order if owner_rule(scopes[name], host)]


def reviewed_routes(scopes, order, approved):
    checked = []
    for a, b, x, y in overlaps(scopes):
        key = a, b, encode(x), encode(y)
        if key not in approved:
            raise BuildError(f'Unreviewed published overlap: {key}. Check overlap-policy.json')
        first, _ = approved[key]
        host = max(x[1], y[1], key=len)
        probes = [host]
        if x[0] == y[0] == 'suffix':
            probes.append('probe.' + host)
        for probe in probes:
            hits = matches(scopes, order, probe)
            expected = 'China' if first == 'China-Native' else first
            if not hits or hits[0] != expected:
                raise BuildError(f'Quantumult X example: {probe} expected {expected}, matched {hits}')
        checked.append({'left': a, 'right': b, 'rules': list(key[2:]), 'first': first})
    return checked


def check_protection(scopes, base, order):
    from geosite import code_for
    protected = NORMAL | DOT | {v for k, v in scopes['DNS CN'] if k == 'exact'}
    for name in NAMES:
        patterns = [re.compile(v) for k, v in base[code_for(name)] if k == 1]
        keywords = [v for k, v in base[code_for(name)] if k == 0]
        for host in sorted(protected):
            if (owner_rule(scopes[name], host) or any(key in host for key in keywords)
                    or any(p.search(host) for p in patterns)):
                raise BuildError(f'{name} would block normal traffic: {host}')
    business, _ = business_allow()
    for domain in sorted(business):
        for host in (domain, 'probe.' + domain, 'deep.probe.' + domain):
            for enabled, expected in ((order, 'Ads'), (['Business Allow', *order], 'Business Allow')):
                hits = matches(scopes, enabled, host)
                if not hits or hits[0] != expected:
                    raise BuildError(f'{host} expected {expected}, matched {hits}')
    for host, sequence, expected in CASES:
        hits = matches(scopes, sequence, host)
        if hits != expected:
            raise BuildError(f'{host} expected {expected}, matched {hits}')
    check_shared(scopes)
    check_blocked_children(scopes, order)
    return {'business_suffixes': len(business), 'normal_hosts': sorted(protected),
            'blocked_children': BLOCKED_CHILDREN, 'shared_tenants': TENANTS,
            'blockers': list(NAMES), 'cases': CASES}


def ip_intersections(networks):
    # Collapse within a subscription only. The intersection of two CIDRs is the smaller one.
    events = []
    for name, values in networks.items():
        for version in (4, 6):
            for net in collapse_addresses(n for n in values if n.version == version):
                events.append((version, int(net.network_address), name, net))
    active = {}
    found = defaultdict(list)
    for version, start, name, net in sorted(events):
        active = {key: other for key, other in active.items()
                  if other.version == version and int(other.broadcast_address) >= start}
        for key, other in active.items():
            found[tuple(sorted((key, name)))].append(max(net, other, key=lambda n: n.prefixlen))
        active[name] = net
    return found


def ip_report(scopes):
    networks = {name: [ip_network(v) for k, v in scope if k == 'ip'] for name, scope in scopes.items()}
    counts = {n: [sum(net.version == v for net in nets) for v in (4, 6)]
              for n, nets in sorted(networks.items()) if nets}
    if 'Kakao' in networks:
        parent = set(networks['Kakao'])
        talk = set(networks['KakaoTalk'])
        if (not talk or not talk < parent or any(n.version != 4 or n.prefixlen != 32 for n in parent)
                or not talk <= set(networks['Social Intl'])):
            raise BuildError('Invalid KakaoTalk destination coverage')
    pairs = []
    for (left, right), shared in sorted(ip_intersections(networks).items()):
        if 'Kakao' in (left, right):
            other = right if left == 'Kakao' else left
            if other not in {'KakaoTalk', 'Social Intl'} or any(
                    any(ip.overlaps(net) for net in shared) for ip in parent - talk):
                raise BuildError(f'Unreviewed Kakao IP overlap with {other}: {shared[0]}')
        if ((left, right) in PAIRS or (right, left) in PAIRS or
                (left == 'DNS CN' and right in {'DNS Intl', 'DoH', 'DoT'})):
            raise BuildError(f'Review IP overlap before publishing {left} / {right}: {shared[0]}')
        pairs.append({'left': left, 'right': right, 'ipv4': sum(n.version == 4 for n in shared),
                      'ipv6': sum(n.version == 6 for n in shared), 'example': str(shared[0])})
    return {'sets_checked': len(networks), 'counts': counts, 'intersections': pairs}


def classify_upstream(base, upstream, unmapped):
    from geosite import covered
    union = set().union(*base.values())
    groups = {}
    for name in unmapped:
        total = len(upstream[name])
        count = sum(covered(pair, union) for pair in upstream[name])
        status = 'empty' if not total else 'full' if total == count else 'partial' if count else 'none'
        groups[name] = {'status': status, 'covered': count, 'total': total}
    return {'counts': dict(Counter(row['status'] for row in groups.values())), 'groups': groups}


def candidates(scopes, facts):
    origins = defaultdict(set)
    for name, rows in facts.items():
        for kind, host, meta in rows:
            if host in VERIFIED:
                origins[name, kind, host].add(meta['source'])
    names = defaultdict(list)
    for name, scope in scopes.items():
        if name in NAMES or name == 'Business Allow':
            continue
        for kind, value in scope:
            if kind == 'ip':
                continue
            if value in VERIFIED:
                sources = origins[name, kind, value]
                if sources and all(verified_use(name, kind, value, source) for source in sources):
                    continue
            names[value].append(name)
    return [{'host': host, 'reason': reason, 'subscriptions': sorted(set(names[host]))}
            for host in sorted(names) if (reason := risk(host))]


def audit(build, base, upstream, geo):
    scopes = read_scopes(ROOT / 'sing-box', [r['name'] for r in build['rules']])
    order = example_order((ROOT / 'Quantumult-X/订阅示例.conf').read_text('utf-8'))
    approved = policies()
    checked = reviewed_routes(scopes, order, approved)
    catalog = json.loads((STATE / 'catalog-audit.json').read_bytes())
    if catalog['status'] != 'passed' or catalog['missing_products'] or catalog['direct_losses']:
        raise BuildError('Catalog audit must pass before publishing a quality report')
    held = json.loads((STATE / 'quality-held.json').read_bytes())
    regional = json.loads((ROOT / 'region-conflicts.json').read_bytes())['conflicts']
    life = json.loads((STATE / 'lifecycle-report.json').read_bytes())
    reviews = candidates(scopes, json.loads((STATE / 'all-facts.json').read_bytes()))
    # Keep the remaining iCloud inventory visible without treating product names as typos.
    pending_icloud = sorted(host for kind, host in scopes['iCloud'] if kind == 'suffix'
                            and host != 'icloud.apple.com' and not risk(host))
    return {'rules': len(scopes), 'clients': len(build['client_formats']),
            'brands': catalog['brands_checked'], 'products': catalog['products_checked'],
            'v2fly': geo['v2fly_commit'], 'loyalsoldier': geo['source']['tag'],
            'lifecycle': {k: life[k] for k in ('date', 'temporary_records', 'dead_records', 'backlog')},
            'overlaps': checked, 'unused_reviews': len(approved) - len(checked), 'example_order': order,
            'held': held, 'regional_holds': len(regional),
            'regional_quality_holds': [x for x in regional if x['action'] == 'held_for_quality_review'],
            'review_candidates': reviews, 'icloud_usage_review': pending_icloud,
            'brand_pending': {name: len(rows) for name, rows in
                              json.loads((STATE / 'brand-coverage.json').read_bytes())['unreviewed_brand_rules'].items()},
            'protection': check_protection(scopes, base, order),
            'national': {k: build['china_ip_source'][k] for k in ('ipv4_count', 'ipv6_count', 'commit')},
            'ip': ip_report(scopes), 'upstream': classify_upstream(base, upstream, geo['unmapped_upstream'])}


def markdown(data):
    overlap = Counter((r['left'], r['right'], r['first']) for r in data['overlaps'])
    direct = sum(r['right'] in DIRECT for r in data['overlaps'])
    p, ip, cn = data['protection'], data['ip'], data['national']
    groups, totals = data['upstream']['groups'], data['upstream']['counts']
    suspects = data['review_candidates']
    facebook = sum('Facebook' in r['subscriptions'] for r in suspects)
    lines = [
        '# 规则质量报告', '',
        '[返回首页](../README.md) · [构建流程](PIPELINE.md) · [逐项结果](../.ruleset/quality-report.json)', '',
        f"本次核对 {data['clients']} 款客户端的 {data['rules']:,} 份订阅。{data['brands']} 个品牌涵盖登记的 "
        f"{data['products']} 项关联产品和区域细则。检查范围包括域名、IPv4 和 IPv6 网段。", '',
        '## 哪条规则先匹配', '',
        f"八类汇总之间有 {len(data['overlaps']) - direct} 处域名重叠，与两份直连规则另有 {direct} 处重叠。"
        '下表按[订阅示例](../Quantumult-X/订阅示例.conf)中启用的顺序核对。示例用 `China` 覆盖 `China-Native`。', '',
        '| 订阅 | 同时匹配 | 优先匹配 | 重叠数 |', '| :--- | :--- | :--- | ---: |',
        *(f'| {a} | {b} | {first} | {count} |' for (a, b, first), count in sorted(overlap.items())), '',
        '例如，`iosapps.itunes.apple.com` 同时匹配外企中国区和媒体规则。示例先匹配 `Foreign Direct`，下载走直连。'
        '把 `Media Intl` 放在前面，下载就会走媒体线路。', '',
        '每处重叠都须有[审核记录](../.ruleset/registry/overlap-policy.json)。精确域名和后缀分别核对。'
        '发现未登记的重叠或示例顺序不符时，发布会停止。', '',
        '## 放行与误拦', '',
        f"- `Business Allow` 的 {p['business_suffixes']} 个后缀都在 `Ads` 中。每个后缀分别测试原域名、一级和二级子域名。"
        '只启用 `Ads` 时拦截，先启用 `Business Allow` 时按业务线路放行。',
        f"- {len(p['blockers'])} 份拦截规则均未命中 {len(p['normal_hosts'])} 个登录、支付、验证码、推送、下载和 DNS 等样本。"
        '测试包含关键词和正则表达式，未实际登录或交易。',
        f"- {len(p['cases'])} 组分流测试核对产品、品牌、业务汇总和直连的匹配顺序。"
        '例如，多邻国考试中国站 `englishtest.duolingo.cn` 走外企直连，国际站 `englishtest.duolingo.com` 保留在 Duolingo。',
        f"- 示例中的拦截规则先匹配 {len(p['blocked_children'])} 个统计和追踪主机。"
        '例如，`metrics.icloud.com` 命中 Ads，`icloud.com` 仍可正常匹配 iCloud。',
        f"- 单独核对 Vercel 和 Zendesk 上的 {len(p['shared_tenants'])} 个业务主机。"
        '把整个平台的后缀加入订阅会中止发布。', '',
        '## 新品牌收录范围', '',
        'Kakao 的共享登录和 API 归品牌总订阅。KakaoTalk 通用链接归社交，银行、支付、游戏和音乐分别归入对应汇总。'
        'Intuit 收录 QuickBooks 接口、TurboTax 和 Mailchimp 等服务。Pearson 和 Acer 各有一份中国区细则。', '',
        f"四个品牌还有 {sum(data['brand_pending'].values())} 条上游记录待核对。"
        '可在[品牌审核清单](../.ruleset/brand-coverage.json)的 `unreviewed_brand_rules` 中查看。', '',
        '## 待复核域名', '',
        f"[分类时暂缓](../.ruleset/quality-held.json) {len(data['held'])} 条来源记录。"
        f"[大陆补充清单](../region-conflicts.json)另有 {data['regional_holds']} 个域名暂缓加入本土直连，"
        f"其中 {len(data['regional_quality_holds'])} 个因名称需要核实。", '',
        f'现有订阅中有 {len(suspects)} 个域名因近似拼写、账户或服务名称、历史产品等原因待核对。'
        f'其中 {facebook} 个见于 Facebook。仅凭名称无法判断归属，原有匹配范围保持不变。', '',
        f"另有 {len(data['icloud_usage_review'])} 个 iCloud 后缀需要核对具体用途。"
        '这些后缀单独列在逐项结果的 `icloud_usage_review` 中。', '',
        '## IP 网段交叉', '',
        f"`China-Native` 和 `China` 都保留了来源清单的 {cn['ipv4_count']:,} 段 IPv4 和 {cn['ipv6_count']:,} 段 IPv6。"
        '`China` 等于 `China-Native` 与 `Foreign Direct` 的并集。', '',
        f"{len(ip['counts'])} 份订阅含有 IP，共有 {len(ip['intersections'])} 对订阅的地址范围相交。"
        '品牌包含产品、业务汇总包含平台时，同一地址会出现在多份订阅中。下表只列出与本土直连相交的订阅。', '',
        '| 另一份订阅 | IPv4 交集 | IPv6 交集 | 示例 |', '| :--- | ---: | ---: | :--- |',
    ]
    for pair in ip['intersections']:
        names = {pair['left'], pair['right']}
        if 'China-Native' in names and 'China' not in names:
            other = (names - {'China-Native'}).pop()
            lines.append(f"| {other} | {pair['ipv4']} | {pair['ipv6']} | `{pair['example']}` |")
    lines.extend([
        '', '交集按合并相邻网段后的 CIDR 数量统计。相同地址可能出现在多行。'
        '如需把某项服务分到其他线路，请把它放在全国网段之前。[查看各订阅的 IP 覆盖](IP-COVERAGE.md)', '',
        '## 上游分组还有哪些缺口', '',
        f"Loyalsoldier `{data['loyalsoldier']}` 中有 {len(groups)} 个分组在本仓库没有同名订阅或兼容映射。"
        '将每组规则与所有客户端订阅的并集比较，得到下表。', '',
        '| 覆盖情况 | 分组数 |', '| :--- | ---: |',
        *(f'| {label} | {totals.get(key, 0)} |' for key, label in
          [('full', '全部覆盖'), ('partial', '部分覆盖'), ('none', '未覆盖'), ('empty', '空分组')]), '',
        '同一域名可能出现在其他业务或拦截规则里。覆盖数只说明能否匹配，无法证明业务分类正确。'
        '关键词和正则只比较同类型的原文。[查看 GeoSite 差异](../Geo/DIFFERENCES.md)', '',
        f"V2Fly `{data['v2fly'][:12]}` · 全国网段 `{cn['commit'][:12]}` · 最近一次[生命周期检查](../.ruleset/lifecycle-report.json) {data['lifecycle']['date']}",
    ])
    return ('\n'.join(lines) + '\n').encode()


def publish(build, base, upstream, geo, *, verify):
    data = audit(build, base, upstream, geo)
    for path, content in ((REPORT, (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()),
                          (PAGE, markdown(data))):
        if verify:
            if not path.is_file() or path.read_text('utf-8') != content.decode():
                raise BuildError(f'Quality report out of date: {path.name}')
        else:
            write_if_changed(path, content)
