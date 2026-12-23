"""Compare final client scopes against the last verified publication, including manual pushes."""
from collections import defaultdict
import json
import os
from pathlib import Path
import subprocess

from brand_review import load as load_reviews
from build import ROOT, STATE, write_if_changed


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
            for host in row['hosts']:
                records[host].add((row['source'], row['organization'], data['evidence'].replace('{HOST}', host)))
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
    supplement = resource.get('supplement', {})
    return (supplement.get('tag') == loyalsoldier.get('tag') and
            supplement.get('sha256') == loyalsoldier.get('sha256') and
            resource.get('build_inventory_sha256') == build.get('inventory_sha256') and
            resource.get('client_artifacts_sha256') == build.get('client_artifacts_sha256'))


def verify_current_batch(current):
    """Require every publication report to describe the same build run and inputs."""
    build = current('build-manifest')
    quality = current('quality-report')
    sync = current('sync-report')
    geo = json.loads((ROOT / 'Geo/manifest.json').read_bytes())
    loyalsoldier = current('loyalsoldier-sync')
    run_id = build.get('github_run_id')
    attempt = build.get('github_run_attempt')
    build_base = build.get('build_base_sha')
    expected_base = os.getenv('BUILD_BASE_SHA')
    expected_run = os.getenv('GITHUB_RUN_ID')
    expected_attempt = os.getenv('GITHUB_RUN_ATTEMPT')
    if not (isinstance(run_id, str) and run_id.isascii() and run_id.isdigit()
            and isinstance(attempt, str) and attempt.isascii() and attempt.isdigit()):
        raise ValueError('Build manifest is missing a valid GitHub run identity')
    if not (expected_run and expected_run.isascii() and expected_run.isdigit()
            and expected_attempt and expected_attempt.isascii() and expected_attempt.isdigit()):
        raise ValueError('Publication check requires the current GitHub run identity')
    if str(run_id) != expected_run:
        raise ValueError('Build manifest belongs to a different GitHub run')
    if str(attempt) != expected_attempt:
        raise ValueError('Build manifest belongs to a different GitHub attempt')
    if not (isinstance(build_base, str) and len(build_base) == 40 and all(c in '0123456789abcdef' for c in build_base)):
        raise ValueError('Build manifest is missing the actual main build baseline SHA')
    if expected_base and build_base != expected_base:
        raise ValueError('Build manifest baseline does not match the checked-out main SHA')
    for name, report in (('sync', sync), ('Geo', geo), ('Loyalsoldier', loyalsoldier)):
        if not (isinstance(report.get('run_id'), str) and report.get('run_id').isascii()
                and report.get('run_id').isdigit() and str(report.get('run_id')) == str(run_id)):
            raise ValueError(f'{name} report belongs to a different GitHub run')
        if not (isinstance(report.get('run_attempt'), str) and report.get('run_attempt').isascii()
                and report.get('run_attempt').isdigit() and str(report.get('run_attempt')) == str(attempt)):
            raise ValueError(f'{name} report belongs to a different GitHub attempt')
    provenance = quality.get('provenance', {})
    if (provenance.get('github_run_id') != run_id or
            provenance.get('github_run_attempt') != attempt or
            provenance.get('source_sha256') != build.get('source', {}).get('sha256') or
            provenance.get('v2fly_commit') != sync.get('v2fly', {}).get('commit') or
            provenance.get('loyalsoldier_tag') != loyalsoldier.get('tag') or
            provenance.get('geosite_sha256') != loyalsoldier.get('sha256') or
            provenance.get('build_inventory_sha256') != build.get('inventory_sha256') or
            provenance.get('client_artifacts_sha256') != build.get('client_artifacts_sha256') or
            provenance.get('build_base_sha') != build_base or
            provenance.get('compiler_sha256') != build.get('compiler_sha256')):
        raise ValueError('Quality report provenance does not match the current build')
    geosite = geo.get('resources', {}).get('GeoSite.dat', {})
    if not geosite_provenance_matches(geosite, loyalsoldier, build):
        raise ValueError('GeoSite manifest provenance does not match the current release')
    return {'status': 'passed', 'github_run_id': run_id, 'github_run_attempt': attempt,
            'v2fly_commit': sync.get('v2fly', {}).get('commit'),
            'loyalsoldier_tag': loyalsoldier.get('tag'),
            'source_sha256': build.get('source', {}).get('sha256'),
            'build_base_sha': build_base}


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
    build = json.loads((STATE / 'build-manifest.json').read_bytes())
    revision = build.get('build_base_sha')
    if (not isinstance(revision, str) or len(revision) != 40 or
            any(char not in '0123456789abcdef' for char in revision)):
        raise ValueError('Publication comparison requires the full build_base_sha')
    base = git('log', '-1', '--format=%H', revision, '--', '.ruleset/last-full-check.json').decode().strip()
    if not base:
        raise ValueError('Cannot compare publications without a committed full-check marker')
    def prior(path):
        return json.loads(git('show', f'{base}:{path}'))
    def current(name):
        return json.loads((STATE / (name + '.json')).read_bytes())
    old = prior('.ruleset/quality-report.json')
    new = current('quality-report')
    provenance = verify_current_batch(current)
    if new.get('risk_gate', {}).get('baseline_commit') != base:
        raise ValueError('Quality risk baseline does not match the publication baseline')
    old_files = {r['name'] for r in prior('.ruleset/build-manifest.json')['rules']}
    new_files = {r['name'] for r in current('build-manifest')['rules']}
    updates = {}
    for name in sorted(changed_names(base, old_files, new_files)):
        path = f'sing-box/{name}.json'
        before = entries(prior(path)) if name in old_files else set()
        after = entries(json.loads((ROOT / path).read_bytes())) if name in new_files else set()
        if before != after:
            updates[name] = change(before, after)
    changes = {'baseline': base, 'build_base_sha': provenance['build_base_sha'],
               'run_id': os.getenv('GITHUB_RUN_ID'),
               'run_attempt': os.getenv('GITHUB_RUN_ATTEMPT'),
               'provenance': provenance,
               'added': sorted(new_files - old_files), 'removed': sorted(old_files - new_files),
               'rules': updates, 'large_changes': [k for k,v in updates.items() if v['large_change']],
               'before': {}, 'after': {}}
    for key, data in [('before', old), ('after', new)]:
        changes[key] = {k: data[k] for k in ('brands','products','v2fly','loyalsoldier','national')}
        changes[key].update(unmapped=data['upstream']['counts'], pending=len(data['review_candidates']),
                            icloud_pending=len(data['icloud_usage_review']), held=len(data['held']),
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
    changes['new_service_suffixes'] = [
        {'host': host, 'name': name} for host, diff in changes['registries']['service-endpoints'].items()
        for name in sorted({r['name'] for r in diff['after'] if r['kind'] == 'suffix'} -
                           {r['name'] for r in diff['before'] if r['kind'] == 'suffix'})
    ]
    for host, diff in changes['registries']['mainland-storage'].items():
        old_providers = {r['provider'] for r in diff['before'] if r['kind'] == 'suffix'}
        added = {r['provider'] for r in diff['after'] if r['kind'] == 'suffix'} - old_providers
        changes['new_service_suffixes'].extend({'host': host, 'name': name} for name in sorted(added))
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
