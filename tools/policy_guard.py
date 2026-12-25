"""Non-optional checks on the actual published scope, even on cache hits."""
import hashlib
import json
from block_sources import NAMES, PRIVACY
from blocking import filtered_path
from build import BuildError, ROOT, STATE, write_if_changed, ancestors, retired_domains, snapshot_domains
from business_allow import NAME, load, exclude_from_blocking, check_retained, protected_domains, verified_service_hosts
from pcdn import load as load_rules, route_overlaps
from review import protected_dns


def payload(name):
    data = json.loads((ROOT/'sing-box'/(name+'.json')).read_text('utf-8'))
    if data.get('version') != 2 or len(data['rules']) != 1:
        raise BuildError('Invalid rule schema: ' + name)
    return data['rules'][0]


def verify_group(name, rules, output, protected, exact_hosts=()):
    from copy import deepcopy
    checked = deepcopy(rules)
    conflicts = exclude_from_blocking(checked, protected, strict=name != 'pcdn', exact_hosts=exact_hosts)
    if conflicts:
        raise BuildError(f'{name} overlaps mandatory exception: {conflicts[0]}')
    expected = {k: sorted(rules.values[t]) for k, t in [('domain','DOMAIN'), ('domain_suffix','DOMAIN-SUFFIX')]
                if rules.values[t]}
    if output != expected | rules.singbox_extra():
        raise BuildError(f'{name} published contents differ from filtered rules')


def verify_ordinary_blocker_exclusions(build, blockers):
    """Blockers are filtered first, so no direct overlap may survive."""
    ordinary = {row['name'] for row in build['rules']} - set(NAMES) - {NAME}
    for name in sorted(ordinary):
        source = payload(name)
        for blocker_name in ('Ads', 'pcdn', 'Privacy'):
            rules = blockers[blocker_name]
            for kind, key in (('exact', 'domain'), ('suffix', 'domain_suffix')):
                for value in source.get(key, ()) or ():
                    if route_overlaps(rules, kind, value):
                        raise BuildError(
                            f'{name} still exposes {blocker_name} match: {kind},{value}'
                        )


def _dns_reports(build):
    from dns_policy import FILES
    reports = build.get('dns_policy', {})
    differences = FILES.keys() ^ reports.keys()
    if differences:
        raise BuildError(f'DNS policies incomplete or unexpected: {sorted(differences)}')
    return reports.items()


def inventory(build):
    from build import CLIENTS
    # Publication verifies compiled outputs. Test-only builds may skip compilation.
    for name, report in _dns_reports(build):
        extensions = ('.conf',) if name == 'DNS Hijacking' else ('.txt', '.json', '.mrs', '.srs')
        expected = {name + extension for extension in extensions}
        files, hashes = report.get('files'), report.get('sha256')
        if (not isinstance(files, list) or not all(isinstance(filename, str) for filename in files)
                or not isinstance(hashes, dict)):
            raise BuildError(f'{name}: expected a DNS file list and a SHA-256 map')
        declared = set(files)
        if len(files) != len(declared):
            raise BuildError(f'{name}: duplicate DNS file in inventory')
        differences = (expected ^ declared) | (expected ^ hashes.keys())
        if differences:
            raise BuildError(f'{name}: DNS file inventory or hashes differ: {sorted(differences)}')
    for client, ext in CLIENTS.items():
        allowed = {ext}
        if client in {'Mihomo', 'Stash'}:
            allowed.add('.yaml')
        if client == 'sing-box':
            allowed.add('.json')
        expected = {f for row in build['rules'] for f in row['client_artifacts'][client]}
        actual = {p.name for p in (ROOT/client).iterdir() if p.suffix in allowed and p.is_file()}
        if actual != expected:
            raise BuildError(f'{client}: orphan or missing rule files: {sorted(expected ^ actual)[:8]}')


def check_network(build, rows, groups, protected, exact_hosts):
    from network_sources import HOLD, snapshot, route_values
    from resolver import Source
    ads, trackers, hosts, lock = snapshot()
    if lock != build['network']:
        raise BuildError('Network sources changed since build')
    excluded = retired_domains(snapshot_domains(), protected)
    source = Source(STATE/'cache/v2fly/data')
    for name, (ex, su, ip_cidr, _) in route_values(source, hosts, excluded).items():
        conflicts = [(n, d) for n, group in groups.items() for d in ex + su if group.matches(d)]
        if conflicts:
            raise BuildError(f'{name} includes a rejected destination: {conflicts[:5]}')
        expected = {k: v for k, v in [('domain', ex), ('domain_suffix', su),
                                      ('ip_cidr', ip_cidr)] if v}
        if not expected or rows[name]['routing'] != 'direct' or payload(name) != expected:
            raise BuildError(f'{name}: missing or changed optional routes, check for block conflicts')
    for name, values in [('Ads', ads), ('Trackers', trackers), ('Privacy', trackers)]:
        missing = [h for h in sorted(values - HOLD) if not groups[name].declared_match(h)
                   and h not in exact_hosts and not protected.intersection([h, *ancestors(h)])]
        if missing:
            raise BuildError(f'{name} missing Peter Lowe hosts: {missing[:5]}')


def validate(build, previous=None):
    domains, metadata = load()
    if previous is not None:
        check_retained(domains, previous.get('business_allow', {}))
    if metadata['source_sha256'] != build['business_allow']['source_sha256']:
        raise BuildError('user_rules.yaml changed since build')
    if payload(NAME) != {'domain_suffix': sorted(domains)}:
        raise BuildError('Business Allow must contain exactly the user_rules.yaml suffixes')
    rows = {r['name']: r for r in build['rules']}
    if set(rows[NAME]['qx_domain_policies']) != domains or not set(rows[NAME]['qx_domain_policies'].values()) <= {'direct','proxy'}:
        raise BuildError('Missing or invalid Business Allow route')
    reject = {n for n, row in rows.items() if row['routing']=='reject'}
    if reject != set(NAMES) or set(build['blocking']) != reject:
        raise BuildError('Unverified or missing reject set: ' + repr(reject ^ set(NAMES)))
    protected = protected_domains(domains)
    exact_hosts = verified_service_hosts()
    groups = {}
    for name in NAMES:
        rules = load_rules(filtered_path(name))
        verify_group(name, rules, payload(name), protected, exact_hosts)
        # A new mandatory exception can intentionally remove a parent or a
        # previously blocked child. Don't count that as upstream data loss.
        old_report = (previous or {}).get('blocking', {}).get(name, {})
        before = old_report.get('domain_rules', 0)
        prior_exempt = {(e['kind'], e['value']) for e in old_report.get('business_exemptions', [])}
        added_exempt = {(e['kind'], e['value']) for e in build['blocking'][name]['business_exemptions']
                        if e['kind'] in {'DOMAIN', 'DOMAIN-SUFFIX'}} - prior_exempt
        if rows[name]['domain_count'] < max(1, (before-len(added_exempt)) * .90):
            raise BuildError(f'{name}: unexpected loss of blocking domains from {before} to {rows[name]["domain_count"]}')
        groups[name] = rules
    verify_ordinary_blocker_exclusions(build, groups)
    check_network(build, rows, groups, protected, exact_hosts)
    for name in ('LAN', 'PrivateTracker', 'STUN'):
        before = next((r['total'] for r in (previous or {}).get('rules', []) if r['name'] == name), 0)
        if rows[name]['total'] < .90 * before:
            raise BuildError(f'{name}: route count shrank by more than 10%')
    privacy = groups['Privacy']
    for name in PRIVACY:
        for kind, values in groups[name].values.items():
            for value in values:
                if value in privacy.values[kind]:
                    continue
                if kind not in {'DOMAIN','DOMAIN-SUFFIX'} or not privacy.declared_match(value, kind=='DOMAIN-SUFFIX'):
                    raise BuildError(f'Privacy lost {name}: {value}')
    dns_hosts = protected_dns()
    regional = {
        'DNS CN': dns_hosts,
        'Apple CN': {'captive.apple.com', 'ocsp.apple.com'},
        'Google CN': {'google.cn', 'googleapis.cn'},
        'Amazon CN': {'amazon.cn'},
        'Bing CN': {'cn.bing.com'},
        'Windows Update CN': {'download.windowsupdate.com'},
        'Zoom CN': {'zoom.com.cn'},
    }
    regional['China'] = set().union(*regional.values())
    for route, hosts in regional.items():
        obj = payload(route)
        exact = set(obj.get('domain', ()))
        suffixes = set(obj.get('domain_suffix', ()))
        for host in sorted(hosts):
            if host not in exact and suffixes.isdisjoint((host, *ancestors(host))):
                raise BuildError(f'{route} lost regional exception {host}')
    for name, report in _dns_reports(build):
        for filename, sha in report.get('sha256', {}).items():
            if hashlib.sha256((ROOT/'DNS'/filename).read_bytes()).hexdigest() != sha:
                raise BuildError('DNS policy contents changed: ' + filename)
    result = {'status': 'passed', 'protected_business_suffixes': len(domains), 'verified_exact_hosts': len(exact_hosts), 'protected_dns': len(dns_hosts),
              'checked': list(NAMES), 'source_sha256': metadata['source_sha256']}
    write_if_changed(STATE/'policy-check.json', (json.dumps(result, indent=2)+'\n').encode())
    return groups
