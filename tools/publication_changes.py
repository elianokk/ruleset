"""Compare final client scopes against the last verified publication, including manual pushes."""
import json
import os
from pathlib import Path
import subprocess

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
    return changes


if __name__ == '__main__':
    data = report()
    write_if_changed(STATE / 'publication-changes.json',
                     (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode())
    print(f"Compared with {data['baseline']}: {len(data['rules'])} changed subscriptions")
    if data['large_changes']:
        print('::warning::Large subscription changes. See .ruleset/publication-changes.json')
