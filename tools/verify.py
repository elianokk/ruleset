from __future__ import annotations
import ipaddress
import json, re, sys, hashlib
from pathlib import Path
from pcdn import excluded_route
from build import ROOT, STATE, CLIENTS, OUTPUT_MERGES, MERGE_CATEGORIES, MERGED_SOURCE_TO_OUTPUT, compact, safe_name, ancestors, digest_rules, FORMAT_VERSION, valid_host, retired_domains, snapshot_domains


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
        exact, suffix, actions = set(), set(), {}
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
                actions[cidr] = action
        rule = payload(name)
        if set(rule.get('ip_cidr', ())) - set(payload(category).get('ip_cidr', ())):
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
    from build import artifact_inventory_fingerprint, inventory_fingerprint
    if inventory_fingerprint(build['rules']) != build.get('inventory_sha256'):
        fail('inventory_sha256 mismatch: rule metadata differs from the build manifest')
    artifacts = set()
    allowed = {client: {'README.md'} for client in CLIENTS}
    allowed['Quantumult-X'].add('订阅示例.conf')
    for row in build['rules']:
        for client, files in row.get('client_artifacts', {}).items():
            allowed.setdefault(client, set()).update(files)
            artifacts.update(f'{client}/{filename}' for filename in files)
    for client in CLIENTS:
        folder = ROOT / client
        actual = {path.name for path in folder.iterdir() if path.is_file()}
        orphan = sorted(actual - allowed[client])
        if orphan:
            fail(f'{client}: orphan artifacts are not in build manifest: {orphan[:10]}')
    if artifact_inventory_fingerprint(artifacts) != build.get('client_artifacts_sha256'):
        fail('client_artifacts_sha256 mismatch: client files differ from the build manifest')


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
    expected_ips.update({name: set(cidrs) for name, cidrs in DNS_IPS.items() if name not in expected_ips})
    expected_ips['APNs'] = platform_networks['APNs']
    for name, row in expected.items():
        cidrs = expected_ips.get(name, set())
        ipv6 = sum(':' in v for v in cidrs)
        counts = tuple(row.get(k, 0) for k in ('ip_cidr_count', 'ip_cidr4_count', 'ip_cidr6_count'))
        if counts != (len(cidrs), len(cidrs) - ipv6, ipv6):
            fail('Unexpected IP counts: ' + name)
        if cidrs and set(payload(name).get('ip_cidr', [])) != cidrs:
            fail('Platform/category IP source mismatch: ' + name)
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
    domains = snapshot_domains()
    verify_output_merges(platform_rows, expected, payload, blockers, business_domains, domains)
    verify_client_inventory(build)
    for outname in sorted(wanted_names | {BUSINESS_ALLOW, 'DNS Intl', 'DoT', *ROUTES}):
        safe=safe_name(outname)
        built=expected.get(outname)
        if not built: fail(f'missing build manifest entry: {outname}')
        source_obj=json.loads((ROOT/'sing-box'/(safe+'.json')).read_text('utf-8'))
        if source_obj.get('version')!=2 or not source_obj.get('rules'): fail(f'invalid sing-box JSON: {safe}.json')
        portable=source_obj['rules'][0]
        want_exact=set(portable.get('domain',[]));want_suffix=set(portable.get('domain_suffix',[]))
        want_ip=set(portable.get('ip_cidr',[]))
        if outname in {'China-Native', 'China', 'Tencent'} and {'in.th', 'th'} & want_suffix:
            fail(f'{outname} captures independent .in.th registrants')
        for kind, values in (('exact', want_exact), ('suffix', want_suffix)):
            for domain in values:
                if excluded_route(blockers.values(), kind, domain):
                    fail(f'Blocked {kind} reappeared in {outname}: {domain}')
        for client,ext in CLIENTS.items():
            path=ROOT/client/(safe+ext)
            if not path.is_file() or path.stat().st_size==0: fail(f'missing or empty artifact: {path.relative_to(ROOT)}')
            if client in {'Mihomo','Stash'}:
                proof=binary_cache.get(f'{outname}:{client}',{})
                if not isinstance(proof,dict) or proof.get('output_sha256')!=hashlib.sha256(path.read_bytes()).hexdigest():
                    fail(f'binary artifact integrity mismatch: {client}/{path.name}')
                expected_input=digest_rules(want_exact,want_suffix,'mihomo-v1.19.34')
                if proof.get('input')!=expected_input: fail(f'MRS input cache mismatch: {client}/{path.name}')
                if client=='Stash' and path.read_bytes()!=(ROOT/'Mihomo'/(safe+'.mrs')).read_bytes():
                    fail(f'Stash MRS mismatch: {path.name}')
                ip_path=ROOT/client/(safe+'-IP.mrs')
                ip_proof=binary_cache.get(f'{outname}-IP:{client}',{})
                if want_ip:
                    if not ip_path.is_file() or not ip_path.stat().st_size: fail(f'missing IP MRS: {client}/{ip_path.name}')
                    if ip_proof.get('output_sha256')!=hashlib.sha256(ip_path.read_bytes()).hexdigest(): fail(f'IP MRS integrity mismatch: {client}/{ip_path.name}')
                    import ipaddress
                    ordered_ip=sorted(want_ip,key=lambda value:(ipaddress.ip_network(value).version,int(ipaddress.ip_network(value).network_address),ipaddress.ip_network(value).prefixlen))
                    expected_ip_input=hashlib.sha256(json.dumps({'format':FORMAT_VERSION,'compiler':'mihomo-v1.19.34','ip_cidr':ordered_ip},separators=(',',':'),sort_keys=True).encode()).hexdigest()
                    if ip_proof.get('input')!=expected_ip_input: fail(f'IP MRS input cache mismatch: {client}/{ip_path.name}')
                    if client=='Stash' and ip_path.read_bytes()!=(ROOT/'Mihomo'/(safe+'-IP.mrs')).read_bytes(): fail(f'Stash IP MRS mismatch: {ip_path.name}')
                elif ip_path.exists(): fail(f'unexpected orphan IP MRS: {client}/{ip_path.name}')
                continue
            if client=='sing-box':
                rule=portable
                verify_ip_family_order(list(rule.get('ip_cidr', []) or []), f'sing-box JSON {safe}.json')
                for key in ('domain', 'domain_suffix', 'ip_cidr'):
                    values = rule.get(key, []) or []
                    if len(values) != len(set(values)):
                        fail(f'sing-box JSON duplicate {key} entry: {safe}.json')
                if len(set(rule.get('domain',[])))!=built['exact_count'] or len(set(rule.get('domain_suffix',[])))!=built['suffix_count']:
                    fail(f'sing-box JSON domain count mismatch: {safe}.json')
                if len(set(rule.get('ip_cidr',[])))!=built.get('ip_cidr_count',0): fail(f'sing-box JSON IP count mismatch: {safe}.json')
                srs=ROOT/client/(safe+'.srs')
                if not srs.is_file() or not srs.stat().st_size: fail(f'missing sing-box SRS for {outname}')
                proof=binary_cache.get(f'{outname}:sing-box',{})
                if proof.get('input')!=digest_rules(want_exact,want_suffix,'sing-box-v1.14.8', {'ip_cidr':portable['ip_cidr']} if want_ip else {}): fail(f'sing-box SRS input mismatch: {safe}')
                if proof.get('output_sha256')!=hashlib.sha256(srs.read_bytes()).hexdigest(): fail(f'sing-box SRS integrity mismatch: {safe}.srs')
                continue
            raw_lines=lines(path)
            if client=='Egern':
                import yaml
                obj=yaml.safe_load(path.read_text('utf-8')) or {}
                got_exact=set(obj.get('domain_set',[]));got_suffix=set(obj.get('domain_suffix_set',[]));got_ip=set(obj.get('ip_cidr_set',[]))
                actual_count=len(got_exact)+len(got_suffix)+len(obj.get('domain_keyword_set',[]))+len(obj.get('domain_regex_set',[]))+len(got_ip)
            else:
                got_exact={x.split(',')[1] for x in raw_lines if x.startswith(('DOMAIN,','host,'))}
                got_suffix={x.split(',')[1] for x in raw_lines if x.startswith(('DOMAIN-SUFFIX,','host-suffix,'))}
                got_ip={x.split(',')[1] for x in raw_lines if x.startswith(('IP-CIDR,','IP-CIDR6,','ip-cidr,','ip6-cidr,'))}
                actual_count=len(raw_lines)
            if (got_exact,got_suffix,got_ip)!=(want_exact,want_suffix,want_ip): fail(f'{client}/{path.name}: domain/IP semantic set mismatch')
            if actual_count!=built['total']: fail(f'{client}/{path.name}: rule count {actual_count} != {built["total"]}')
            domain_kinds=('DOMAIN,','DOMAIN-SUFFIX,','host,','host-suffix,')
            ip_kinds=('IP-CIDR,','IP-CIDR6,','ip-cidr,','ip6-cidr,')
            verify_ip_family_order([
                line.split(',', 2)[1] for line in raw_lines if line.startswith(ip_kinds)
            ], f'{client} {path.name}')
            positions=[i for i,line in enumerate(raw_lines) if line.startswith(ip_kinds)]
            if outname in {'China', 'China-Native'} and any('no-resolve' in raw_lines[i] for i in positions):
                fail(f'{client}/{path.name}: national IP rules must allow resolution')
            domain_positions=[i for i,line in enumerate(raw_lines) if line.startswith(domain_kinds)]
            if positions and domain_positions and min(positions)<max(domain_positions): fail(f'{client}/{path.name}: IP rules must follow domain rules')
            if client in {'Surge','Shadowrocket','Loon'}:
                for line in raw_lines:
                    kind,value,*options=line.split(',')
                    if kind in {'DOMAIN','DOMAIN-SUFFIX'}:
                        if not valid_host(outname, value): fail(f'{client}/{path.name}: malformed domain')
                    elif kind in {'IP-CIDR','IP-CIDR6'}:
                        import ipaddress
                        network=ipaddress.ip_network(value,strict=True)
                        if (kind=='IP-CIDR') != (network.version==4): fail(f'{client}/{path.name}: IP family mismatch')
                    else: fail(f'{client}/{path.name}: unsupported rule syntax: {line}')
            elif client=='Quantumult-X':
                for line in raw_lines:
                    parts=line.split(',')
                    if parts[0] in {'host','host-suffix'}:
                        if len(parts)!=3 or parts[2] not in {'direct','proxy'} or not valid_host(outname, parts[1]): fail(f'QX malformed domain rule: {line}')
                    elif parts[0] in {'ip-cidr','ip6-cidr'}:
                        import ipaddress
                        if len(parts)<3 or parts[2] not in {'direct','proxy'}: fail(f'QX malformed IP rule: {line}')
                        network=ipaddress.ip_network(parts[1],strict=True)
                        if (parts[0]=='ip-cidr') != (network.version==4): fail(f'QX IP family mismatch: {line}')
                    else: fail(f'QX unsupported rule syntax: {line}')
                want_policy='direct' if built['routing']=='direct' else 'proxy'
                policies=built.get('qx_domain_policies',{}) | built.get('qx_ip_policies',{})
                if any(line.split(',')[2]!=policies.get(line.split(',')[1],want_policy) for line in raw_lines): fail(f'QX routing policy mismatch: {path.name}')
            elif client=='Egern':
                for value in got_ip:
                    if ipaddress.ip_network(value,strict=True).with_prefixlen!=value: fail(f'Egern noncanonical IP: {value}')
                verify_ip_family_order(list(obj.get('ip_cidr_set', []) or []), f'Egern {safe}.yaml')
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
    import yaml
    from apns import load as load_apns
    source=load_apns()
    exact=set(source['DOMAIN']);suffix=set(source['DOMAIN-SUFFIX']);keywords=set(source['DOMAIN-KEYWORD'])
    cidr4=sorted(source['IP-CIDR'],key=lambda item:(int(__import__('ipaddress').ip_network(item.split(',',1)[0]).network_address),__import__('ipaddress').ip_network(item.split(',',1)[0]).prefixlen))
    cidr6=sorted(source['IP-CIDR6'],key=lambda item:(int(__import__('ipaddress').ip_network(item.split(',',1)[0]).network_address),__import__('ipaddress').ip_network(item.split(',',1)[0]).prefixlen))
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
            rule=obj.get('rules',[{}])[0]
            if obj.get('version')!=2 or (set(rule.get('domain',[])),set(rule.get('domain_suffix',[])),set(rule.get('domain_keyword',[])),set(rule.get('ip_cidr',[])))!=(exact,suffix,keywords,set(cidrs)):
                fail('sing-box APNs JSON does not preserve the combined set')
            verify_ip_family_order(list(rule.get('ip_cidr', []) or []), 'sing-box APNs.json')
            if not (folder/'APNs.srs').is_file() or not (folder/'APNs.srs').stat().st_size: fail('sing-box APNs SRS missing')
            continue
        if client=='Egern':
            obj=yaml.safe_load(path.read_text('utf-8')) or {}
            wanted_obj={key:sorted(values) for key,values in (
                ('domain_set',exact),('domain_suffix_set',suffix),('domain_keyword_set',keywords)) if values}
            if cidrs:
                wanted_obj['ip_cidr_set'] = sorted(cidrs)
            if obj!=wanted_obj: fail('Egern APNs combined YAML mismatch')
            verify_ip_family_order(list(obj.get('ip_cidr_set', []) or []), 'Egern APNs.yaml')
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


def verify_blocking(build, binary_cache, name):
    import yaml
    from pcdn import load
    from build import digest_rules, render_for_client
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
        if client in {'Mihomo','Stash','sing-box'}:
            proof=binary_cache.get(name+':'+client,{})
            compiler='sing-box-v1.14.8' if client=='sing-box' else 'mihomo-v1.19.34'
            digest=digest_rules(set(ex),set(su),compiler,rules.singbox_extra() if client=='sing-box' else None)
            compiler_key = 'sing-box' if client == 'sing-box' else 'mihomo'
            expected_compiler_sha = build.get('compiler_sha256', {}).get(compiler_key)
            if (proof.get('input') != digest or proof.get('compiler_sha256') != expected_compiler_sha or
                    proof.get('output_sha256') != hashlib.sha256(path.read_bytes()).hexdigest()):
                fail(name+' compiled binary mismatch: '+client)
            if client=='Stash' and path.read_bytes()!=(ROOT/'Mihomo'/(name+'.mrs')).read_bytes(): fail(name+' MRS mismatch')
            if client=='sing-box': continue
            extra,missing=rules.text_extra(client)
            coverage=report['client_coverage'][client]
            expected_status = 'complete' if not missing else 'client-limited'
            if coverage.get('coverage_status') != expected_status:
                fail(name+' capability status mismatch: '+client)
            domains=[f'DOMAIN,{v}' for v in ex]+[f'DOMAIN-SUFFIX,{v}' for v in su]
            if not extra:
                if coverage.get('primary')!=name+'.mrs':fail('MRS-only blocking coverage mismatch: '+client)
                continue
            primary=ROOT/client/(name+'.yaml')
            got=yaml.safe_load(primary.read_text('utf-8'))
            if got!={'payload':domains+extra}:fail(name+' complete classical rules mismatch: '+client)
            coverage=report['client_coverage'][client]
            if coverage.get('primary')!=name+'.yaml' or coverage.get('total')!=len(domains)+len(extra):
                fail(name+' complete coverage report mismatch: '+client)
            for line in extra:
                kind,value=line.split(',',1)
                if kind=='DOMAIN-REGEX':re.compile(value)
            continue
        extra,missing=rules.text_extra(client)
        if missing!=report['client_coverage'][client]['unrepresented']:fail(name+' capability report mismatch: '+client)
        expected_status = 'complete' if not missing else 'client-limited'
        if report['client_coverage'][client].get('coverage_status') != expected_status:
            fail(name+' capability status mismatch: '+client)
        baseline=render_for_client(client,ex,su,'reject').decode()
        if client=='Egern':
            baseline_obj=yaml.safe_load(baseline)
            baseline_obj.update({k+'_set':v for k,v in extra.items()})
            if yaml.safe_load(path.read_text('utf-8'))!=baseline_obj:fail(name+' Egern semantic mismatch')
        elif lines(path)!=[line.strip() for line in (baseline+''.join(v+'\n' for v in extra)).splitlines() if line.strip()]:
            fail(name+' text semantic mismatch: '+client)
    example=(ROOT/'Quantumult-X'/'订阅示例.conf').read_text('utf-8')
    if name == 'Ads':
        optional = [line for line in example.splitlines() if '/Business%20Allow.list' in line]
        if len(optional) != 1 or not optional[0].startswith('# ') or 'force-policy=' in optional[0]:
            fail('QX Business Allow must be optional and preserve per-domain routing')
        if not any('/Ads.list,' in line and 'force-policy=reject' in line and not line.startswith('#')
                   for line in example.splitlines()):
            fail('QX Ads must be enabled with reject in the example')
    if not example.index('/Business%20Allow.list') < example.index('/'+name+'.list') < example.index('/Foreign%20Direct.list') < example.index('/China.list'):
        fail('QX must place optional Business Allow before blocking and CN exceptions before broad routes')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'VERIFICATION FAILED: {exc}',file=sys.stderr); sys.exit(1)
