from __future__ import annotations
import ipaddress
import json, re, sys, hashlib
from pcdn import excluded_route
from build import (ROOT, STATE, CLIENTS, OUTPUT_MERGES, MERGE_CATEGORIES, MERGED_SOURCE_TO_OUTPUT,
                   MIHOMO_VERSION, SING_BOX_VERSION, compact, safe_name, ancestors, digest_rules,
                   binary_matches, digest_ip_mrs, sort_cidrs_ipv4_first, valid_host, retired_domains,
                   read_source_snapshot)


def fail(message): raise RuntimeError(message)
def lines(path):
    return [x.strip() for x in path.read_text('utf-8-sig').splitlines() if x.strip() and not x.lstrip().startswith('#')]


def verify_ip_family_order(values, label):
    """Require canonical IP rules to appear as one IPv4 block, then IPv6."""
    first_ipv6 = None
    for position, value in enumerate(values, 1):
        try:
            network = ipaddress.ip_network(value, strict=True)
        except ValueError as exc:
            fail(f'{label}: invalid CIDR at position {position}: {value} ({exc})')
        if network.with_prefixlen != value:
            fail(f'{label}: non-canonical CIDR at position {position}: {value}')
        if network.version == 6:
            first_ipv6 = first_ipv6 or position
        elif first_ipv6 is not None:
            fail(f'{label}: IPv4 rule at position {position} follows IPv6 at position {first_ipv6}; IPv4 rules must precede IPv6 rules')


def verify_business_order(policies):
    from business_allow import exclude_from_blocking
    from pcdn import Rules

    folder = ROOT / 'Quantumult-X'
    kinds = {'host': 'DOMAIN', 'host-suffix': 'DOMAIN-SUFFIX',
             'host-keyword': 'DOMAIN-KEYWORD', 'host-wildcard': 'DOMAIN-WILDCARD'}
    ads = []
    for line in lines(folder / 'Ads.list'):
        kind, value, action = line.split(',')
        if kind not in kinds or action != 'reject':
            fail(f'Unexpected Quantumult X Ads rule: {line}')
        ads.append(f'{kinds[kind]},{value}')
    # Check the full subtree, including children not covered by the three probes.
    conflicts = exclude_from_blocking(Rules('\n'.join(ads)), set(policies), strict=True)
    if conflicts:
        fail(f'Quantumult X Ads blocks business traffic: {conflicts[0]}')

    enabled = []
    for line in lines(folder / 'Business Allow.list'):
        kind, value, action = line.split(',')
        if kind != 'host-suffix' or policies.get(value) != action:
            fail(f'Unexpected Quantumult X business route: {line}')
        enabled.append((value, action))
    if len(enabled) != len(policies) or dict(enabled) != policies:
        fail('Missing or duplicate Quantumult X business route')
    for domain in policies:
        for host in (domain, 'probe.' + domain, 'deep.probe.' + domain):
            expected = next(policies[d] for d in [host, *ancestors(host)] if d in policies)
            actual = next(action for suffix, action in enabled if host == suffix or host.endswith('.' + suffix))
            if actual != expected:
                fail(f'Quantumult X business precedence failed for {host}')


def verify_ip_inventory(expected, expected_ips, payload):
    for name, row in expected.items():
        cidrs = expected_ips.get(name, set())
        ipv6 = sum(':' in v for v in cidrs)
        counts = tuple(row.get(k, 0) for k in ('ip_cidr_count', 'ip_cidr4_count', 'ip_cidr6_count'))
        if any(type(count) is not int for count in counts) or counts != (len(cidrs), len(cidrs) - ipv6, ipv6):
            fail('Unexpected IP counts: ' + name)
        actual = payload(name).get('ip_cidr', [])
        if not isinstance(actual, list) or len(actual) != len(cidrs) or set(actual) != cidrs:
            fail('Platform/category IP source mismatch: ' + name)


def verify_direct(payload, national):
    native, foreign, china = map(payload, ('China-Native', 'Foreign Direct', 'China'))
    for name, rule in [('China-Native', native), ('China', china)]:
        missing = set(national) - set(rule.get('ip_cidr', []))
        if missing:
            fail(f'{name} missing {len(missing)} national CIDRs: {sorted(missing)[:3]}')
    def combined(key):
        return set(native.get(key, [])) | set(foreign.get(key, []))
    if set(national) <= set(foreign.get('ip_cidr', [])):
        fail('Foreign Direct inherited the national IP list')
    if set(china.get('ip_cidr', [])) != combined('ip_cidr'):
        fail('China IPs differ from China-Native + Foreign Direct')
    from service_policy import MAINLAND_OSS_SUFFIXES
    exact, suffix = compact(combined('domain'), combined('domain_suffix'))
    # Both aggregates keep reviewed child endpoints (e.g. a regional S3 endpoint).
    anchors = MAINLAND_OSS_SUFFIXES.intersection(native.get('domain_suffix', []))
    domains = exact, sorted(set(suffix) | anchors)
    if domains != (sorted(china.get('domain', [])), sorted(china.get('domain_suffix', []))):
        fail('China domains differ from China-Native + Foreign Direct')


def verify_output_merges(rows, expected, payload, blockers, business_domains, managed):
    from review import protected_dns
    dead = retired_domains(managed, protected_dns() | business_domains)
    inputs = {r['name']: r for r in rows if r['name'] in MERGED_SOURCE_TO_OUTPUT}
    from classification_guard import _current_covers
    def scope(name):
        rule = payload(name)
        return {(kind, v) for kind, key in (('exact', 'domain'), ('suffix', 'domain_suffix'))
                for v in rule.get(key, ())}

    communication = scope('Communication')
    for name, sources in OUTPUT_MERGES.items():
        category = MERGE_CATEGORIES[name]
        group = scope(category)
        built = expected[name]
        if built.get('merged_from') != list(sources) or built['categories'] != [category]:
            fail(f'{name}: incorrect sources or category')
        exact, suffix, addresses, actions = set(), set(), set(), {}
        for source in sources:
            item = inputs[source]
            action = 'direct' if source in {'Tencent Hunyuan', 'Baidu Wenxin'} else 'proxy'
            for key, values in [('exact', exact), ('suffix', suffix)]:
                for host in item[key] - dead:
                    if excluded_route(blockers.values(), key, host):
                        continue
                    if not _current_covers(key, host, group):
                        fail(f'{source}: {category} scope mismatch for {host}')
                    if source == 'Facebook Messenger' and not _current_covers(key, host, communication):
                        fail(f'Communication no longer covers Messenger: {host}')
                    values.add(host)
                    actions[host] = action
            for cidr in item.get('ip_cidr', ()):
                addresses.add(cidr)
                actions[cidr] = action
        rule = payload(name)
        if set(rule.get('ip_cidr', ())) != addresses:
            fail(f'{name}: output differs from the IP source union')
        if addresses - set(payload(category).get('ip_cidr', ())):
            fail(f'{name}: {category} is missing IP ranges')
        ex, su = compact(exact, suffix)
        if (ex, su) != (sorted(rule.get('domain', [])), sorted(rule.get('domain_suffix', []))):
            fail(f'{name}: output differs from the filtered source union')
        qx = lines(ROOT / 'Quantumult-X' / (name + '.list'))
        for line in qx:
            _, value, action, *_ = line.split(',')
            if actions.get(value) != action:
                fail(f'{name}: Quantumult X policy changed for {value}')


def verify_client_inventory(build):
    """Check the inventory and the actual final bytes, including text headers."""
    from build import artifact_inventory_fingerprint, artifact_paths, inventory_fingerprint
    if inventory_fingerprint(build['rules']) != build.get('inventory_sha256'):
        fail('inventory_sha256 mismatch: rule metadata differs from the build manifest')
    artifacts = artifact_paths(build['rules'])
    allowed = {client: {'README.md'} for client in CLIENTS}
    allowed['Quantumult-X'].add('订阅示例.conf')
    for path in artifacts:
        client, filename = path.split('/')
        allowed[client].add(filename)
    for client in CLIENTS:
        folder = ROOT / client
        actual = {path.name for path in folder.iterdir() if path.is_file()}
        orphan = sorted(actual - allowed[client])
        if orphan:
            fail(f'{client}: orphan artifacts are not in build manifest: {orphan[:10]}')
    if artifact_inventory_fingerprint(artifacts) != build.get('client_artifacts_sha256'):
        fail('client_artifacts_sha256 mismatch: client files differ from the build manifest')


def verify_egern(path, expected):
    import yaml
    # A normal dictionary comparison hides duplicate keys and ignores section order.
    loader = yaml.SafeLoader(path.read_bytes())
    try:
        node = loader.get_single_node()
        if (not isinstance(node, yaml.MappingNode) or [key.value for key, _ in node.value] != list(expected)
                or loader.construct_document(node) != expected):
            fail(f'Egern/{path.name}: unexpected fields, values or rule order')
    finally:
        loader.dispose()


def verify_text_artifact(client, path, built, portable):
    outname = built['name']
    if client == 'Egern':
        expected = {key + '_set': portable[key] for key in ('domain', 'domain_suffix', 'ip_cidr')
                    if portable.get(key)}
        verify_egern(path, expected)
        verify_ip_family_order(portable.get('ip_cidr', ()), f'Egern/{path.name}')
        return
    label = f'{client}/{path.name}'
    qx = client == 'Quantumult-X'
    exact, suffix, ipv4, ipv6 = (('host', 'host-suffix', 'ip-cidr', 'ip6-cidr') if qx else
                                 ('DOMAIN', 'DOMAIN-SUFFIX', 'IP-CIDR', 'IP-CIDR6'))
    policies = built.get('qx_domain_policies', {}) | built.get('qx_ip_policies', {})
    ip_options = [] if outname in {'China', 'China-Native'} else ['no-resolve']
    actual = {'domain': [], 'domain_suffix': [], 'ip_cidr': []}
    for line in lines(path):
        kind, separator, rest = line.partition(',')
        value, *options = rest.split(',')
        if not separator or not value:
            fail(f'{label}: malformed rule: {line}')
        if qx:
            action = policies.get(value, built['routing'])
            if action not in {'direct', 'proxy'} or options[:1] != [action]:
                fail(f'{label}: routing policy mismatch: {line}')
            options = options[1:]
        if kind in (exact, suffix):
            if options or not valid_host(outname, value):
                fail(f'{label}: malformed domain: {line}')
            if actual['ip_cidr']:
                fail(f'{label}: IP rules must follow domain rules')
            actual['domain' if kind == exact else 'domain_suffix'].append(value)
        elif kind in (ipv4, ipv6):
            if options != ip_options or (kind == ipv6) != (':' in value):
                fail(f'{label}: IP family or resolution option mismatch: {line}')
            actual['ip_cidr'].append(value)
        else:
            fail(f'{label}: unsupported rule syntax: {line}')
    verify_ip_family_order(actual['ip_cidr'], label)
    for key, values in actual.items():
        expected = portable.get(key, ())
        if len(values) != len(expected) or set(values) != set(expected):
            fail(f'{label}: {key} count or values differ from sing-box')


def verify_portable_rule(built, rule):
    name = built['name']
    counts = {'domain': 'exact_count', 'domain_suffix': 'suffix_count', 'ip_cidr': 'ip_cidr_count'}
    if not isinstance(rule, dict) or rule.keys() - counts.keys():
        fail(f'{name}: unexpected sing-box fields for ordinary routing')
    total = 0
    for key, count_field in counts.items():
        values = rule.get(key, [])
        if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
            fail(f'{name}: invalid sing-box {key} list')
        if len(values) != len(set(values)) or len(values) != built.get(count_field, 0):
            fail(f'{name}: duplicate or miscounted sing-box {key} entries')
        total += len(values)
    if total != built['total']:
        fail(f'{name}: sing-box total differs from the build manifest')
    verify_ip_family_order(rule.get('ip_cidr', ()), f'sing-box JSON {name}.json')


def verify_subscription(built, portable, blockers, binary_cache, compilers):
    name = built['name']
    safe = safe_name(name)
    verify_portable_rule(built, portable)
    exact = set(portable.get('domain', ()))
    suffix = set(portable.get('domain_suffix', ()))
    cidrs = portable.get('ip_cidr', [])
    if name in {'China-Native', 'China', 'Tencent'} and {'in.th', 'th'} & suffix:
        fail(f'{name} captures independent .in.th registrants')
    for kind, values in (('exact', exact), ('suffix', suffix)):
        for domain in values:
            if excluded_route(blockers.values(), kind, domain):
                fail(f'Blocked {kind} reappeared in {name}: {domain}')

    def verify_binary(client, path, key, digest):
        compiler = 'sing-box' if client == 'sing-box' else 'mihomo'
        proof = binary_cache.get(f'{key}:{client}')
        if not path.is_file() or not path.stat().st_size:
            fail(f'missing or empty artifact: {client}/{path.name}')
        if not binary_matches(path, proof, digest, compilers[compiler]):
            fail(f'input, compiler or binary mismatch: {client}/{path.name}')
        if client == 'Stash' and path.read_bytes() != (ROOT / 'Mihomo' / path.name).read_bytes():
            fail(f'Stash MRS mismatch: {path.name}')

    mrs = digest_rules(exact, suffix, MIHOMO_VERSION)
    ip_mrs = digest_ip_mrs(sort_cidrs_ipv4_first(cidrs)) if cidrs else None
    for client, ext in CLIENTS.items():
        path = ROOT / client / (safe + ext)
        if client in {'Mihomo', 'Stash'}:
            verify_binary(client, path, name, mrs)
            ip_path = path.with_name(safe + '-IP.mrs')
            if ip_mrs:
                verify_binary(client, ip_path, name + '-IP', ip_mrs)
            elif ip_path.exists():
                fail(f'unexpected orphan IP MRS: {client}/{ip_path.name}')
        elif client == 'sing-box':
            extra = {'ip_cidr': cidrs} if cidrs else {}
            verify_binary(client, path, name, digest_rules(exact, suffix, SING_BOX_VERSION, extra))
        else:
            verify_text_artifact(client, path, built, portable)


def main():
    build=json.loads((STATE/'build-manifest.json').read_text('utf-8'))
    expected={r['name']:r for r in build['rules']}
    empty=set(build.get('pcdn',{}).get('empty_rulesets',[]))
    from business_allow import NAME as BUSINESS_ALLOW, load as load_business_allow
    from blocking import NAMES
    from policy_guard import validate, inventory, payload
    inventory(build)
    blockers=validate(build)
    from network_sources import ROUTES
    special_names={*NAMES,'APNs',BUSINESS_ALLOW,'DNS Intl','DoT',*ROUTES}
    binary_cache=json.loads((STATE/'compiler-input-hashes.json').read_text('utf-8'))
    from ip_rules import load_china_cidrs
    china_cidrs,china_ip_source=load_china_cidrs(offline=True)
    if build.get('china_ip_source',{}).get('sha256')!=china_ip_source.get('sha256'): fail('China IP source snapshot metadata mismatch')
    from ip_rules import load_platform_cidrs, attach_platform_cidrs
    from dns_policy import DNS_IPS
    from build import load_rows, merge_output_rows
    platform_networks, sources = load_platform_cidrs(offline=True)
    keys = ('source_url', 'platform', 'sha256', 'upstream_sha256', 'count')
    def fingerprints(items):
        return [tuple(item.get(k) for k in keys) for item in items]
    if fingerprints(sources) != fingerprints(build.get('platform_ip_sources', [])):
        fail('Platform IP sources differ from locked snapshots')
    platform_rows = load_rows()
    verify_direct(payload, china_cidrs)
    next(r for r in platform_rows if r['name'] == 'China-Native')['ip_cidr'] = china_cidrs
    reviews = json.loads((STATE / 'registry/china-cidr-additions.json').read_bytes())
    category_counts = attach_platform_cidrs(platform_rows, platform_networks, national_reviews=reviews['records'])
    native = next(r for r in platform_rows if r['name'] == 'China-Native')
    if native['reviewed_gaps'] != build['china_ip_source'].get('reviewed_gaps'):
        fail('Reviewed mainland address additions differ from the audited gaps')
    if category_counts != build.get('category_ip_counts'): fail('Category IP aggregation report mismatch')
    published = merge_output_rows(platform_rows)
    wanted_names = {r['output_name'] for r in published if r['output_name'] not in empty or r.get('merged_from')}
    if set(expected) != wanted_names | special_names or len(expected) != len(build['rules']):
        fail(f'build/canonical inventory mismatch: {sorted(set(expected) ^ (wanted_names | special_names))}')
    expected_ips = {r['output_name']: set(r.get('ip_cidr', [])) for r in published}
    # Optional network routes (LAN, PrivateTracker and STUN) are appended by
    # build.py after the canonical platform rows are loaded. Their source and
    # rendered contents are checked by policy_guard; include their published
    # CIDRs here so the inventory count covers the same final rule set.
    expected_ips.update({r['name']: set(r.get('ip_cidr', []))
                         for r in build['rules'] if r['name'] not in expected_ips})
    from network_sources import parse_lan
    expected_ips['LAN'] = set(parse_lan()[2])
    expected_ips.update({name: set(cidrs) for name, cidrs in DNS_IPS.items()})
    expected_ips['APNs'] = set(platform_networks['APNs'])
    verify_ip_inventory(expected, expected_ips, payload)
    business_domains, business_metadata = load_business_allow()
    business_report=build.get('business_allow',{})
    if business_report.get('source_sha256') != business_metadata['source_sha256']: fail('Business exception snapshot mismatch')
    if business_report.get('requires_allow_for_ads') is not False:
        fail('Ads must work independently of Business Allow')
    business_built=expected.get(BUSINESS_ALLOW,{})
    qx_policies=business_built.get('qx_domain_policies',{})
    report_policies={domain:entry.get('policy') for domain,entry in business_report.get('routing_decisions',{}).items()}
    if set(qx_policies)!=business_domains or qx_policies!=report_policies: fail('Business routing decisions disagree with source/audit report')
    verify_business_order(qx_policies)
    domains, source = read_source_snapshot()
    if any(build['source'].get(key) != source[key] for key in ('url', 'sha256')):
        fail('Domain snapshot does not match the build manifest')
    verify_output_merges(platform_rows, expected, payload, blockers, business_domains, domains)
    verify_client_inventory(build)
    for name in sorted(wanted_names | {BUSINESS_ALLOW, 'DNS Intl', 'DoT', *ROUTES}):
        verify_subscription(expected[name], payload(name), blockers, binary_cache, build['compiler_sha256'])
    # Every non-conflicting supplied domain must appear in the domestic aggregate.
    conflicts=json.loads((ROOT/'region-conflicts.json').read_text('utf-8'))['conflicts']
    held={r['domain'] for r in conflicts}
    native=ROOT/'Quantumult-X'/'China-Native.list'
    rule_lines=lines(native)
    suffixes={x.split(',')[1] for x in rule_lines if x.startswith('host-suffix,')}
    exacts={x.split(',')[1] for x in rule_lines if x.startswith('host,')}
    foreign=set(build.get('foreign_direct_preserved', []))
    blocked = {d for d in domains if excluded_route(blockers.values(), 'suffix', d)}
    missing={d for d in domains-held-foreign-blocked if d not in exacts and not any(a in suffixes for a in [d,*ancestors(d)])}
    if missing: fail(f'{len(missing)} source domains missing from China-Native; examples: {sorted(missing)[:10]}')
    icon=json.loads((ROOT/'icons'/'icons.json').read_text('utf-8'))
    required={'name','description','author','repository','update_date','icons'}
    if set(icon)!=required: fail(f'icon subscription fields differ: {set(icon)}')
    if 'updated_at' in json.dumps(icon): fail('per-icon updated_at must not be present')
    if icon['author']!=build['repository'].split('/')[0] or icon['repository']!=f"https://github.com/{build['repository']}": fail('icon subscription owner/repository is not dynamic/current')
    from catalog_audit import check_routing
    check_routing(ROOT/'sing-box')
    from catalog_audit import read_scopes
    from service_policy import verify_services
    scopes = read_scopes(ROOT/'sing-box', [r['name'] for r in build['rules'] if r.get('canonical_name') or r.get('merged_from')])
    audit = verify_services(scopes, build['rules'], json.loads((STATE/'all-facts.json').read_bytes()), platform_networks['Apple CN'])
    if audit != json.loads((STATE/'catalog-audit.json').read_bytes()).get('service_groups'):
        fail('Published business routing audit is out of date')
    verify_apns(build)
    for name in NAMES:
        verify_blocking(build, binary_cache, name)
    verify_geo(build)
    print(json.dumps({'generated_rulesets':len(build['rules']),'client_directories':len(CLIENTS),'text_artifacts_verified':True,
                      'sing_box_json_verified':True,'China_Native_source_domains_present':len(domains-held-foreign-blocked), 'blocked_source_domains_excluded':len(blocked),
                      'icons_verified':len(icon['icons']),'date':build['built_at_utc']},ensure_ascii=False))


def verify_geo(build):
    from geo import inspect_geoip, inspect_mmdb
    folder=ROOT/'Geo'
    manifest=json.loads((folder/'manifest.json').read_text('utf-8'))
    for name in ['Country.mmdb','ASN.mmdb','GeoIP.dat','GeoSite.dat']:
        data=(folder/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=manifest['resources'][name]['sha256']:
            fail('Geo resource checksum mismatch: '+name)
    commit=build.get('china_ip_source',{}).get('commit')
    if not re.fullmatch(r'[0-9a-f]{40}',str(commit)):
        fail('invalid locked GeoIP source commit')
    for name,source_file in (('Country.mmdb','Country-without-asn.mmdb'),('GeoIP.dat','geoip.dat')):
        resource=manifest['resources'][name]
        if resource.get('source')!='Loyalsoldier/geoip' or resource.get('repository_commit')!=commit:
            fail(f'{name} source does not match the locked Loyalsoldier commit')
        expected_url=f'https://raw.githubusercontent.com/Loyalsoldier/geoip/{commit}/{source_file}'
        if resource.get('source_url')!=expected_url or resource.get('sha256')!=resource.get('upstream_sha256'):
            fail(f'{name} source URL/upstream checksum metadata mismatch')
    if manifest['resources']['ASN.mmdb'].get('source')!='DB-IP Lite ASN':
        fail('ASN.mmdb source mismatch')
    inspect_mmdb(folder/'Country.mmdb','Country')
    inspect_mmdb(folder/'ASN.mmdb','ASN')
    inspect_geoip((folder/'GeoIP.dat').read_bytes())
    from geosite import verify_site
    verify_site(build, manifest['resources']['GeoSite.dat'], (folder/'GeoSite.dat').read_bytes())


def verify_apns(build):
    from apns import load as load_apns
    source=load_apns()
    exact=set(source['DOMAIN']);suffix=set(source['DOMAIN-SUFFIX']);keywords=set(source['DOMAIN-KEYWORD'])
    def network(item):
        return ipaddress.ip_network(item.partition(',')[0])

    cidr4 = sorted(source['IP-CIDR'], key=network)
    cidr6 = sorted(source['IP-CIDR6'], key=network)
    cidrs=[item.split(',',1)[0] for item in cidr4+cidr6]
    verify_ip_family_order(cidrs, 'APNs source')
    domain_lines=([f'DOMAIN,{value}' for value in sorted(exact)]
                  +[f'DOMAIN-SUFFIX,{value}' for value in sorted(suffix)]
                  +[f'DOMAIN-KEYWORD,{value}' for value in sorted(keywords)])
    ip_lines=([f'IP-CIDR,{value}' for value in cidr4]
              +[f'IP-CIDR6,{value}' for value in cidr6])
    report=json.loads((STATE/'apns-report.json').read_text('utf-8'))
    if report.get('source_rules')!=sum(map(len,source.values())) or report.get('counts')!={k:len(v) for k,v in source.items()}:
        fail('APNs source count report mismatch')
    if report.get('logical_rule_sets')!=1 or report.get('domain_before_ip') is not True: fail('APNs must be one logical collection with domain rules first')
    built=next((row for row in build['rules'] if row['name']=='APNs'),None)
    if not built: fail('missing APNs build manifest entry')
    wanted=(len(exact),len(suffix),len(keywords),len(cidrs))
    got=(built.get('exact_count',0),built.get('suffix_count',0),built.get('domain_keyword_count',0),built.get('ip_cidr_count',0))
    if got!=wanted or built.get('total')!=sum(wanted): fail('APNs combined rule counts mismatch')
    for client,ext in CLIENTS.items():
        folder=ROOT/client
        if client in {'Mihomo','Stash'}:
            domain=folder/'APNs.mrs';ip=folder/'APNs-IP.mrs'
            if not domain.is_file() or not domain.stat().st_size or not ip.is_file() or not ip.stat().st_size: fail(f'{client} APNs MRS split artifacts missing')
            if (folder/'APNs.yaml').exists(): fail(f'{client} must not emit an extra APNs YAML format')
            if client=='Stash':
                if domain.read_bytes()!=(ROOT/'Mihomo'/'APNs.mrs').read_bytes() or ip.read_bytes()!=(ROOT/'Mihomo'/'APNs-IP.mrs').read_bytes(): fail('Stash APNs MRS differs from Mihomo')
            if report.get('formats',{}).get(client,{}).get('unrepresented')!=[f'DOMAIN-KEYWORD,{v}' for v in sorted(keywords)]:
                fail(f'{client} APNs MRS keyword limitation is not reported')
            continue
        path=folder/('APNs'+ext)
        if not path.is_file() or not path.stat().st_size: fail(f'missing APNs artifact: {client}/{path.name}')
        if client=='sing-box':
            obj=json.loads((folder/'APNs.json').read_text('utf-8'))
            expected_rule = {key: sorted(values) for key, values in (
                ('domain', exact), ('domain_suffix', suffix)) if values}
            expected_rule.update(domain_keyword=sorted(keywords), ip_cidr=cidrs)
            if obj != {'version': 2, 'rules': [expected_rule]}:
                fail('sing-box APNs JSON does not preserve the combined set')
            if not (folder/'APNs.srs').is_file() or not (folder/'APNs.srs').stat().st_size: fail('sing-box APNs SRS missing')
            continue
        if client=='Egern':
            wanted_obj={key:sorted(values) for key,values in (
                ('domain_set',exact),('domain_suffix_set',suffix),('domain_keyword_set',keywords)) if values}
            wanted_obj['ip_cidr_set'] = sorted(cidrs)
            verify_egern(path, wanted_obj)
            verify_ip_family_order(wanted_obj.get('ip_cidr_set', ()), 'Egern APNs.yaml')
            continue
        actual=lines(path)
        if client=='Quantumult-X':
            expected_lines=([f'host,{v},direct' for v in sorted(exact)]
                            +[f'host-suffix,{v},direct' for v in sorted(suffix)]
                            +[f'host-keyword,{v},direct' for v in sorted(keywords)]
                            +[f'ip-cidr,{v.split(",",1)[0]},direct,no-resolve' for v in cidr4]
                            +[f'ip6-cidr,{v.split(",",1)[0]},direct,no-resolve' for v in cidr6])
        else:
            expected_lines=domain_lines+ip_lines
        if actual!=expected_lines: fail(f'{client} APNs file order/content mismatch')
        verify_ip_family_order([
            line.split(',', 2)[1] for line in actual
            if line.startswith(('IP-CIDR,', 'IP-CIDR6,', 'ip-cidr,', 'ip6-cidr,'))
        ], f'{client} APNs')
        if any('APNs-IP' in p.name for p in folder.glob('APNs-IP'+ext)): fail(f'{client} must use one combined APNs file')


def verify_blocking_coverage(name, client, rules, coverage):
    """Validate the report against the rules as represented by this client."""
    extra, missing = (rules.singbox_extra(), []) if client == 'sing-box' else rules.text_extra(client)
    domain_count = len(rules.values['DOMAIN']) + len(rules.values['DOMAIN-SUFFIX'])
    additional = sum(map(len, extra.values())) if isinstance(extra, dict) else len(extra)
    expected = {
        'unrepresented': missing,
        'coverage_status': 'client-limited' if missing else 'complete',
        'total': domain_count + additional,
    }
    if client in {'Mihomo', 'Stash'}:
        expected.update(primary=name + ('.yaml' if extra else '.mrs'), domain_only=name + '.mrs',
                        mrs_domain_rules=domain_count, additional_rules=additional)
    for field, value in expected.items():
        if coverage.get(field) != value:
            fail(f'{name} {client} coverage mismatch for {field}: expected {value}, got {coverage.get(field)}')
    return extra


def verify_blocking(build, binary_cache, name):
    import yaml
    from pcdn import load
    from build import render_for_client
    from blocking import filtered_path
    rules=load(filtered_path(name)); report=build['blocking'][name]
    if name == 'pcdn':
        from business_allow import exclude_from_blocking, load as load_allow, protected_domains, verified_service_hosts
        source_rules = load(STATE / 'pcdn.txt')
        exemptions = exclude_from_blocking(source_rules, protected_domains(load_allow()[0]),
                                           exact_hosts=verified_service_hosts())
        if rules.values != source_rules.values or report['business_exemptions'] != exemptions:
            fail('PCDN differs from source after verified service exclusions')
    if report != json.loads((STATE/(name.lower()+'-report.json')).read_text('utf-8')): fail(name+' report mismatch')
    row=next(r for r in build['rules'] if r['name']==name)
    obj=json.loads((ROOT/'sing-box'/(name+'.json')).read_text('utf-8'))
    if obj.get('version') != 2 or len(obj.get('rules', [])) != 1: fail(name+' sing-box schema mismatch')
    source=obj['rules'][0]; ex=source.get('domain',[]); su=source.get('domain_suffix',[])
    if len(ex)!=row['exact_count'] or len(su)!=row['suffix_count']: fail(name+' domain count mismatch')
    for key, values in rules.singbox_extra().items():
        if source.get(key)!=values: fail(name+' sing-box advanced rule lost: '+key)
    for client,ext in CLIENTS.items():
        path=ROOT/client/(name+ext)
        if not path.is_file() or not path.stat().st_size: fail(name+' output missing: '+client)
        extra = verify_blocking_coverage(name, client, rules, report['client_coverage'].get(client, {}))
        if client in {'Mihomo','Stash','sing-box'}:
            proof=binary_cache.get(name+':'+client,{})
            compiler = SING_BOX_VERSION if client == 'sing-box' else MIHOMO_VERSION
            digest=digest_rules(set(ex),set(su),compiler,extra if client=='sing-box' else None)
            compiler_key = 'sing-box' if client == 'sing-box' else 'mihomo'
            expected_compiler_sha = build.get('compiler_sha256', {}).get(compiler_key)
            if not binary_matches(path, proof, digest, expected_compiler_sha):
                fail(name+' compiled binary mismatch: '+client)
            if client=='Stash' and path.read_bytes()!=(ROOT/'Mihomo'/(name+'.mrs')).read_bytes(): fail(name+' MRS mismatch')
            if client=='sing-box': continue
            if not extra:
                continue
            domains = [f'DOMAIN,{v}' for v in ex] + [f'DOMAIN-SUFFIX,{v}' for v in su]
            primary=ROOT/client/(name+'.yaml')
            got=yaml.safe_load(primary.read_text('utf-8'))
            if got!={'payload':domains+extra}:fail(name+' complete classical rules mismatch: '+client)
            continue
        baseline=render_for_client(client,ex,su,'reject').decode()
        if client=='Egern':
            baseline_obj=yaml.safe_load(baseline)
            baseline_obj.update({k+'_set':v for k,v in extra.items()})
            verify_egern(path, baseline_obj)
        elif lines(path)!=[line.strip() for line in (baseline+''.join(v+'\n' for v in extra)).splitlines() if line.strip()]:
            fail(name+' text semantic mismatch: '+client)
    example = ROOT / 'Quantumult-X' / '订阅示例.conf'
    verify_qx_example(example.read_text('utf-8').splitlines(), name)


def verify_qx_example(example, name):
    from quality_report import qx_subscriptions

    entries = list(qx_subscriptions(example))
    previous = -1
    for route in ('Business Allow', name, 'Foreign Direct', 'China'):
        matches = [(i, row) for i, row in enumerate(entries) if row[0] == route]
        if len(matches) != 1:
            fail(f'QX requires exactly one {route} subscription in the example')
        position, (_, optional, enabled, actions) = matches[0]
        if route == 'Business Allow' and (not optional or actions):
            fail('QX Business Allow must be optional and preserve per-domain routing')
        if route == 'Ads' and (not enabled or actions != ['reject']):
            fail('QX Ads must be enabled with reject in the example')
        if position <= previous:
            fail('QX must place optional Business Allow before blocking and CN exceptions before broad routes')
        previous = position


if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'VERIFICATION FAILED: {exc}',file=sys.stderr); sys.exit(1)
