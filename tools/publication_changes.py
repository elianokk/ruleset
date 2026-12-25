"""Compare final client scopes against the last verified publication, including manual pushes."""
from collections import defaultdict
import json
import os
from pathlib import Path
import subprocess

from brand_review import load as load_reviews
from build import ROOT, STATE, write_if_changed
from daily_refresh import publication_inputs, verify_run_reports


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def entries(doc):
    return {(key, value) for rule in doc['rules'] for key, values in rule.items() for value in values}


def change(before, after):
    removed, added = before - after, after - before
    def details(values):
        return {'count': len(values), 'ip': sum(k == 'ip_cidr' for k, _ in values),
                'domains': sum(k in {'domain', 'domain_suffix'} for k, _ in values),
                'examples': sorted(values)[:12]}
    return {'added': details(added), 'removed': details(removed),
            'large_change': len(before) >= 20 and max(len(removed), len(added)) * 4 >= len(before)}


def changed_names(base, old_files, new_files):
    # Git diff omits new untracked files. The manifests also identify removals and renames.
    paths = git('diff', '--no-renames', '--name-only', '-z', base, '--', 'sing-box/*.json')
    names = {Path(p.decode('utf8')).stem for p in paths.split(b'\0') if p}
    return names & (old_files | new_files) | (old_files ^ new_files)


def upstream_changes(before, after):
    old, new = set(before['inventory']), set(after['inventory'])
    return {'baseline': before['tag'], 'current': after['tag'],
            'added': sorted(new - old), 'removed': sorted(old - new)}


def registry_records(name, data):
    """Keep all assignments for a host, independent of row order and grouping."""
    records = defaultdict(set)
    if name == 'service-endpoints':
        for row in data:
            for raw in row['hosts']:
                kind = 'suffix' if raw.startswith('+.') else 'exact'
                records[raw.removeprefix('+.')].add((row['name'], row['category'], row['scope'],
                                                    kind, row['evidence']))
    elif name == 'mainland-storage':
        for row in data:
            for region, hosts in row['regions'].items():
                for host in hosts:
                    records[host].add((row['provider'], region, row['match'], tuple(sorted(row['targets'])),
                                       row['source'], row['note']))
            for key in ('roots', 'exclude'):
                for host in row[key]:
                    records[host].add((row['provider'], '', key, (), row['source'], row['note']))
    elif name == 'brand-reviews':
        for (brand, source, kind, value, attrs), (row, hosts) in load_reviews(data).items():
            records[value].add((brand, source, kind, attrs, row['decision'], row.get('route', ''),
                                tuple(hosts), tuple(sorted(set(row['evidence'])))))
    elif name == 'registration-evidence':
        for row in data['groups']:
            template = row.get('evidence') or data['evidence']
            for host in row['hosts']:
                records[host].add((row['source'], row['organization'], template.replace('{HOST}', host)))
    elif name == 'normal-services':
        for row in data:
            records[row['host']].add((tuple(sorted(row.get('targets', ()))), row.get('keyword', ''),
                                      row.get('international', False), row['evidence'], row['reason']))
    elif name == 'china-cidr-additions':
        for row in data['records']:
            records[row['cidr']].add((row['source_cidr'], row['scope'], row['origin_asn'],
                                      tuple(sorted(row['evidence'])), row['reason']))
    else:
        raise ValueError(f'Unknown registry: {name}')
    return records


REGISTRY_FIELDS = {
    'service-endpoints': ('name', 'category', 'scope', 'kind', 'evidence'),
    'mainland-storage': ('provider', 'region', 'kind', 'targets', 'source', 'note'),
    'brand-reviews': ('brand', 'source', 'kind', 'attrs', 'decision', 'route', 'hosts', 'evidence'),
    'registration-evidence': ('source', 'organization', 'evidence'),
    'normal-services': ('targets', 'keyword', 'international', 'evidence', 'reason'),
    'china-cidr-additions': ('source_cidr', 'scope', 'origin_asn', 'evidence', 'reason'),
}


def geosite_provenance_matches(resource, loyalsoldier, build):
    """Check upstream provenance and same-build digests at their manifest levels."""
    supplement = resource.get('supplement') or {}
    return all(isinstance(expected, str) and expected and actual == expected for actual, expected in (
        (supplement.get('tag'), loyalsoldier.get('tag')),
        (supplement.get('sha256'), loyalsoldier.get('sha256')),
        (resource.get('build_inventory_sha256'), build.get('inventory_sha256')),
        (resource.get('client_artifacts_sha256'), build.get('client_artifacts_sha256')),
    ))


def verify_current_batch(current):
    """Require every publication report to describe the same build run and inputs."""
    build = current('build-manifest')
    quality = current('quality-report')
    risk = quality.get('risk_gate') or {}
    if risk.get('status') != 'passed' or risk.get('new') != []:
        raise ValueError('Quality risk gate has not passed for the current build')
    sync = current('sync-report')
    geo = json.loads((ROOT / 'Geo/manifest.json').read_bytes())
    loyalsoldier = current('loyalsoldier-sync')
    verify_run_reports(os.getenv('GITHUB_RUN_ID'), os.getenv('GITHUB_RUN_ATTEMPT'),
                       build=build, sync=sync, geo=geo, loyalsoldier=loyalsoldier)
    inputs = publication_inputs(build, sync, loyalsoldier)
    compilers = build.get('compiler_sha256')
    if not isinstance(compilers, dict) or not all(compilers.get(name) for name in ('mihomo', 'sing-box')):
        raise ValueError('Build manifest is missing compiler digests')
    expected = dict(inputs, geosite_sha256=loyalsoldier.get('sha256'), compiler_sha256=compilers,
                    build_inventory_sha256=build.get('inventory_sha256'),
                    client_artifacts_sha256=build.get('client_artifacts_sha256'))
    provenance = quality.get('provenance') or {}
    for key, value in expected.items():
        if provenance.get(key) != value:
            raise ValueError(f'Quality report provenance does not match the current build: {key}')
    geosite = geo.get('resources', {}).get('GeoSite.dat') or {}
    if (any(geosite.get(key) != inputs[key] for key in ('github_run_id', 'github_run_attempt', 'v2fly_commit')) or
            not geosite_provenance_matches(geosite, loyalsoldier, build)):
        raise ValueError('GeoSite manifest provenance does not match the current release')
    return {'status': 'passed', **inputs}


def registry_changes(name, before, after):
    old, new = registry_records(name, before), registry_records(name, after)

    def describe(rows):
        return [dict(zip(REGISTRY_FIELDS[name], row, strict=True)) for row in sorted(rows)]

    return {key: {'before': describe(old[key]), 'after': describe(new[key])}
            for key in sorted(old.keys() | new.keys()) if old[key] != new[key]}


def pending_changes(before, after):
    def pending(gaps):
        return {(name, rule) for name, rows in gaps.items() for rule in rows.get('open', [])}
    old, new = pending(before), pending(after)
    return {'added': sorted(new - old), 'left_review': sorted(old - new)}


def report():
    def current(name):
        return json.loads((STATE / (name + '.json')).read_bytes())

    reports = {name: current(name) for name in ('build-manifest', 'quality-report', 'sync-report', 'loyalsoldier-sync')}
    provenance = verify_current_batch(reports.__getitem__)
    new = reports['quality-report']
    revision = provenance['build_base_sha']
    base = git('log', '-1', '--format=%H', revision, '--', '.ruleset/last-full-check.json').decode().strip()
    if not base:
        raise ValueError('Cannot compare publications without a committed full-check marker')
    if new['risk_gate'].get('baseline_commit') != base:
        raise ValueError('Quality risk baseline does not match the publication baseline')

    def prior(path):
        return json.loads(git('show', f'{base}:{path}'))

    old = prior('.ruleset/quality-report.json')
    old_files = {r['name'] for r in prior('.ruleset/build-manifest.json')['rules']}
    new_files = {r['name'] for r in reports['build-manifest']['rules']}
    updates = {}
    for name in sorted(changed_names(base, old_files, new_files)):
        path = f'sing-box/{name}.json'
        before = entries(prior(path)) if name in old_files else set()
        after = entries(json.loads((ROOT / path).read_bytes())) if name in new_files else set()
        if before != after:
            updates[name] = change(before, after)
    changes = {'baseline': base, 'build_base_sha': provenance['build_base_sha'],
               'run_id': provenance['github_run_id'], 'run_attempt': provenance['github_run_attempt'],
               'provenance': provenance,
               'added': sorted(new_files - old_files), 'removed': sorted(old_files - new_files),
               'rules': updates, 'large_changes': [k for k, v in updates.items() if v['large_change']],
               'before': {}, 'after': {}}
    for key, data in [('before', old), ('after', new)]:
        changes[key] = {k: data[k] for k in ('brands', 'products', 'v2fly', 'loyalsoldier', 'national')}
        changes[key].update(unmapped=data['upstream']['counts'], pending=len(data['review_candidates']),
                            icloud_pending=len(data['icloud_usage_review']), held=len(data['held']),
                            registered_services=len(data.get('registered_services', [])),
                            shared_ips=len(data['ip']['intersections']))
    # Keep added and removed groups distinct from a local subscription rename.
    lock = '.ruleset/cache/loyalsoldier-geosite/lock.json'
    changes['upstream_groups'] = upstream_changes(prior(lock), json.loads((ROOT / lock).read_bytes()))
    changes['pending_changes'] = pending_changes(old['upstream']['gaps'], new['upstream']['gaps'])
    # New registries may have no predecessor on the last verified release.
    previous_paths = set(git('ls-tree', '-r', '--name-only', base, '--', '.ruleset/registry').decode().splitlines())
    initial = {'mainland-storage': [], 'normal-services': [], 'china-cidr-additions': {'records': []}}
    changes['registries'] = {}
    for name in REGISTRY_FIELDS:
        path = f'.ruleset/registry/{name}.json'
        before = initial[name] if name in initial and path not in previous_paths else prior(path)
        changes['registries'][name] = registry_changes(name, before, current(f'registry/{name}'))
    changes['new_service_suffixes'] = []
    for registry, field in (('service-endpoints', 'name'), ('mainland-storage', 'provider')):
        for host, diff in changes['registries'][registry].items():
            previous = {row[field] for row in diff['before'] if row['kind'] == 'suffix'}
            current_names = {row[field] for row in diff['after'] if row['kind'] == 'suffix'}
            changes['new_service_suffixes'].extend(
                {'host': host, 'name': name} for name in sorted(current_names - previous))
    return changes


if __name__ == '__main__':
    data = report()
    write_if_changed(STATE / 'publication-changes.json',
                     (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode())
    print(f"Compared with {data['baseline']}: {len(data['rules'])} changed subscriptions")
    if data['new_service_suffixes']:
        print('::warning::New service suffixes include subdomains. See .ruleset/publication-changes.json')
    if data['large_changes']:
        print('::warning::Large subscription changes. See .ruleset/publication-changes.json')
