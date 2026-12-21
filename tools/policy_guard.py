"""Non-optional checks on the actual published scope, even on cache hits."""
import hashlib
import json
from block_sources import NAMES, PRIVACY
from blocking import filtered_path
from build import BuildError, ROOT, STATE, write_if_changed, ancestors, compact, retired_domains, snapshot_domains
from business_allow import NAME, load, exclude_from_blocking, check_retained, protected_domains
from pcdn import load as load_rules, route_overlaps, within_business_allow
from review import protected_dns


def payload(name):
    data = json.loads((ROOT/'sing-box'/(name+'.json')).read_text('utf-8'))
    if data.get('version') != 2 or len(data['rules']) != 1:
        raise BuildError('Invalid rule schema: ' + name)
    return data['rules'][0]


def verify_group(name, rules, output, protected, business=()):
    from copy import deepcopy
    checked = deepcopy(rules)
    if name == 'Ads':
        expected_suffixes = set(compact(set(), set(business))[1])
        missing = expected_suffixes - checked.values['DOMAIN-SUFFIX']
        if missing:
            raise BuildError(f'Ads lost Business Allow suffixes: {sorted(missing)[:5]}')
        # Only the exact approved suffixes are exempt from the overlap guard.
        checked.values['DOMAIN-SUFFIX'].difference_update(expected_suffixes)
        # Business Allow is intentionally rendered into Ads so clients that
        # load only the blocking subscription still retain the user's
        # approved service exceptions. A required service beneath one of
        # those approved suffixes is therefore an intentional overlap.
        business_hosts = set(business)
        for host in protected_domains(set()):
            if any(host == domain or host.endswith('.' + domain)
                   for domain in business_hosts):
                continue
            if rules.declared_match(host):
                raise BuildError(f'Ads overlaps required service: {host}')
    # PCDN keeps every source rule, including entries that overlap Business
    # Allow. Ordinary subscriptions are checked separately below and may not
    # overlap Ads or PCDN. Other blocker subscriptions retain the strict guard.
    conflicts = [] if name == 'pcdn' else exclude_from_blocking(checked, protected, strict=True)
    if conflicts:
        raise BuildError(f'{name} overlaps mandatory exception: {conflicts[0]}')
    expected = {k: sorted(rules.values[t]) for k, t in [('domain','DOMAIN'), ('domain_suffix','DOMAIN-SUFFIX')]
                if rules.values[t]}
    if output != expected | rules.singbox_extra():
        raise BuildError(f'{name} published contents differ from filtered rules')


def verify_ordinary_blocker_exclusions(build, blockers):
    """Reject blocker matches that survived in an ordinary subscription.

    Business Allow domains are deliberately exempt: they are the explicit
    per-domain exceptions that may coexist with the blocker subscriptions.
    """
    ordinary = {row['name'] for row in build['rules']} - set(NAMES) - {NAME}
    business_domains, _ = load()
    for name in sorted(ordinary):
        source = payload(name)
        for blocker_name in ('Ads', 'pcdn', 'Privacy'):
            rules = blockers[blocker_name]
            for kind, key in (('exact', 'domain'), ('suffix', 'domain_suffix')):
                for value in source.get(key, ()) or ():
                    if within_business_allow(kind, value, business_domains):
                        continue
                    if route_overlaps(rules, kind, value):
                        raise BuildError(
                            f'{name} still exposes {blocker_name} match: {kind},{value}; '
                            'only Business Allow domains may overlap Ads/pcdn/Privacy'
                        )


def inventory(build):
    from build import CLIENTS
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


def check_network(build, rows, groups, protected):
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
                   and not protected.intersection([h, *ancestors(h)])]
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
    groups = {}
    for name in NAMES:
        rules = load_rules(filtered_path(name))
        verify_group(name, rules, payload(name), protected, domains)
        before = (previous or {}).get('blocking', {}).get(name, {}).get('domain_rules', 0)
        # A new mandatory exception can intentionally remove a parent or a
        # previously blocked child. Don't count that as upstream data loss.
        old_report = (previous or {}).get('blocking', {}).get(name, {})
        prior_exempt = {(e['kind'], e['value']) for e in old_report.get('business_exemptions', [])}
        added_exempt = {(e['kind'], e['value']) for e in build['blocking'][name]['business_exemptions']
                        if e['kind'] in {'DOMAIN', 'DOMAIN-SUFFIX'}} - prior_exempt
        if rows[name]['domain_count'] < max(1, (before-len(added_exempt)) * .90):
            raise BuildError(f'{name}: unexpected loss of blocking domains from {before} to {rows[name]["domain_count"]}')
        groups[name] = rules
    verify_ordinary_blocker_exclusions(build, groups)
    check_network(build, rows, groups, protected)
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
    for name, hosts in {'DNS CN': protected_dns(), 'China': protected_dns(),
                        'Apple CN': {'captive.apple.com', 'ocsp.apple.com'},
                        'Google CN': {'google.cn', 'googleapis.cn'}, 'Amazon CN': {'amazon.cn'},
                        'Bing CN': {'cn.bing.com'}, 'Windows Update CN': {'download.windowsupdate.com'},
                        'Zoom CN': {'zoom.com.cn'}}.items():
        for route in {name,'China'}:
            obj = payload(route)
            suffixes = set(obj.get('domain_suffix', []))
            for host in hosts:
                if host not in obj.get('domain', []) and not suffixes.intersection([host, *ancestors(host)]):
                    raise BuildError(f'{route} lost regional exception {host}')
    from dns_policy import FILES
    if set(build['dns_policy']) != set(FILES):
        raise BuildError('DNS policies incomplete')
    for name, report in build['dns_policy'].items():
        for filename, sha in report.get('sha256', {}).items():
            if hashlib.sha256((ROOT/'DNS'/filename).read_bytes()).hexdigest() != sha:
                raise BuildError('DNS policy contents changed: ' + filename)
    result = {'status': 'passed', 'optional_allow_and_ads_suffixes': len(domains), 'protected_dns': len(protected_dns()),
              'checked': list(NAMES), 'source_sha256': metadata['source_sha256']}
    write_if_changed(STATE/'policy-check.json', (json.dumps(result, indent=2)+'\n').encode())
    return groups
