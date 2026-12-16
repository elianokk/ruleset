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
    elif name == 'brand-reviews':
        for (brand, source, kind, value, attrs), (row, hosts) in load_reviews(data).items():
            records[value].add((brand, source, kind, attrs, row['decision'], row.get('route', ''),
                                tuple(hosts), tuple(sorted(set(row['evidence'])))))
    elif name == 'registration-evidence':
        for row in data['groups']:
            for host in row['hosts']:
                records[host].add((row['source'], row['organization'], data['evidence'].replace('{HOST}', host)))
    else:
        raise ValueError(f'Unknown registry: {name}')
    return records


REGISTRY_FIELDS = {
    'service-endpoints': ('name', 'category', 'scope', 'kind', 'evidence'),
    'brand-reviews': ('brand', 'source', 'kind', 'attrs', 'decision', 'route', 'hosts', 'evidence'),
    'registration-evidence': ('source', 'organization', 'evidence'),
}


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
    base = git('log', '-1', '--format=%H', '--', '.ruleset/last-full-check.json').decode().strip()
    if not base:
        raise ValueError('Cannot compare publications without a committed full-check marker')
    def prior(path):
        return json.loads(git('show', f'{base}:{path}'))
    def current(name):
        return json.loads((STATE / (name + '.json')).read_bytes())
    old = prior('.ruleset/quality-report.json')
    new = current('quality-report')
    old_files = {r['name'] for r in prior('.ruleset/build-manifest.json')['rules']}
    new_files = {r['name'] for r in current('build-manifest')['rules']}
    updates = {}
    for name in sorted(changed_names(base, old_files, new_files)):
        path = f'sing-box/{name}.json'
        before = entries(prior(path)) if name in old_files else set()
        after = entries(json.loads((ROOT / path).read_bytes())) if name in new_files else set()
        if before != after:
            updates[name] = change(before, after)
    changes = {'baseline': base, 'run_id': os.getenv('GITHUB_RUN_ID'),
               'run_attempt': os.getenv('GITHUB_RUN_ATTEMPT'),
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
    changes['registries'] = {
        name: registry_changes(name, prior(f'.ruleset/registry/{name}.json'), current(f'registry/{name}'))
        for name in REGISTRY_FIELDS
    }
    changes['new_service_suffixes'] = [
        {'host': host, 'name': name} for host, diff in changes['registries']['service-endpoints'].items()
        for name in sorted({r['name'] for r in diff['after'] if r['kind'] == 'suffix'} -
                           {r['name'] for r in diff['before'] if r['kind'] == 'suffix'})
    ]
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
