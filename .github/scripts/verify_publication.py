"""Read-only checks over the public Git snapshot. No access to the builder is needed."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import hashlib
import ipaddress
import json
import os
import re
import subprocess

import yaml


CLIENTS = {
    'Egern': {'.yaml'}, 'Loon': {'.lsr'}, 'Mihomo': {'.mrs', '.yaml'}, 'Quantumult-X': {'.list'},
    'Shadowrocket': {'.list'}, 'Stash': {'.mrs', '.yaml'}, 'Surge': {'.list'}, 'sing-box': {'.json', '.srs'},
}
INDEPENDENT = ('Profiles/', 'Mihomo/profiles/', 'Loon/profiles/', 'icons/')
CHECK_FILES = {'.github/scripts/verify_publication.py', '.github/workflows/verify-publication.yml'}
GEO = {'Country.mmdb', 'ASN.mmdb', 'GeoIP.dat', 'GeoSite.dat'}
BEIJING = timezone(timedelta(hours=8))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_mapping(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'Duplicate key {key!r}')
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique_mapping)


def verify_freshness(receipt, now, daily):
    start, ready, end = (datetime.fromisoformat(receipt[k]) for k in
                         ('started_at', 'sources_ready_at', 'verified_at'))
    require(start <= ready <= end <= now, 'Inconsistent publication timestamps')
    if daily:
        cutoff = now.astimezone(BEIJING).replace(hour=3, minute=30, second=0, microsecond=0)
        if now < cutoff:
            cutoff -= timedelta(days=1)
        require(start >= cutoff, f'No verified daily refresh since {cutoff.isoformat()}')


def verify_files(receipt):
    tracked = subprocess.check_output(['git', 'ls-files', '-z']).decode('utf-8').split('\0')
    require({p for p in tracked if p.startswith('.github/')} == CHECK_FILES, 'Unexpected public CI inventory')
    actual = {p for p in tracked if p and not p.startswith(INDEPENDENT)} - CHECK_FILES - {'publication.json'}
    expected = {p: v for p, v in receipt['files'].items() if not p.startswith(INDEPENDENT)}
    require(actual == expected.keys(), f'Inventory mismatch: {sorted(actual ^ expected.keys())[:10]}')
    for name, digest in expected.items():
        path = Path(name)
        require(path.is_file() and not path.is_symlink(), f'Missing or linked file: {name}')
        with path.open('rb') as stream:
            require(hashlib.file_digest(stream, 'sha256').hexdigest() == digest, f'SHA-256 mismatch: {name}')
    return expected


def verify_clients(files, receipt):
    counts = read_json('.ruleset/rule-file-counts.json')
    require(counts['clients'].keys() == CLIENTS.keys(), 'Expected all eight clients')
    artifacts = []
    for client in sorted(CLIENTS):
        report = counts['clients'][client]
        names = [n for n in files if n.startswith(client + '/') and Path(n).suffix in CLIENTS[client]]
        require(names and len(names) == report['files'], f'File count mismatch: {client}')
        require(len({Path(n).stem for n in names}) == report['rule_sets'], f'Rule set count mismatch: {client}')
        require(Counter(Path(n).suffix for n in names) == report['formats'], f'Format count mismatch: {client}')
        artifacts.extend(names)
    require(counts['rule_sets'] == counts['clients']['Quantumult-X']['rule_sets'], 'Rule set count mismatch')
    require(len(artifacts) == counts['rule_files'], 'Combined file count mismatch')
    rows = [{'path': n, 'sha256': files[n]} for n in sorted(artifacts)]
    payload = json.dumps(rows, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()
    require(hashlib.sha256(payload).hexdigest() == receipt['client_artifacts_sha256'],
            'Client file digest differs from the publication receipt')
    return artifacts


def verify_resources(files, receipt):
    resources = read_json('Geo/manifest.json')['resources']
    for name in GEO:
        require(resources[name]['sha256'] == files['Geo/' + name], f'Geo digest mismatch: {name}')
    require(resources['GeoSite.dat']['client_artifacts_sha256'] == receipt['client_artifacts_sha256'],
            'GeoSite and client artifacts differ')
    dns = {'DNS/DNS Hijacking.conf'} | {
        f'DNS/{group}.{ext}' for group in ('Apple DNS CN', 'DNS Accelerate CN', 'Google DNS CN')
        for ext in ('txt', 'json', 'mrs', 'srs')
    }
    require(dns <= files.keys(), f'Missing DNS resources: {sorted(dns - files.keys())}')


class RuleLoader(yaml.CSafeLoader):
    def construct_mapping(self, node, deep=False):
        return unique_mapping(self.construct_pairs(node, deep=deep))


def verify_egern(path, data, reference):
    rules = yaml.load(data, Loader=RuleLoader)
    require(isinstance(rules, dict) and all(isinstance(v, list) for v in rules.values()),
            f'{path}: expected a map of rule lists')
    header = re.findall(rb'^# Rule Count: (\d+)\r?$', data, re.MULTILINE)
    require(len(header) == 1 and int(header[0]) == sum(map(len, rules.values())), f'{path}: wrong Rule Count')
    actual = []
    for key, version in (('ip_cidr_set', 4), ('ip_cidr6_set', 6)):
        for value in rules.get(key, []):
            require(isinstance(value, str) and ipaddress.ip_network(value).version == version,
                    f'{path}: wrong IP family in {key} for {value}')
            actual.append(value)
    expected = [v for group in reference['rules'] for v in group.get('ip_cidr', [])]
    require(Counter(actual) == Counter(expected), f'{path}: CIDRs differ from sing-box')
    return len(rules.get('ip_cidr_set', [])), len(rules.get('ip_cidr6_set', []))


def main():
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    require(sha == os.getenv('GITHUB_SHA', sha), 'Checkout differs from the triggering commit')
    receipt = read_json('publication.json')
    require(receipt['repository'] == 'elianokk/ruleset' and receipt['status'] == 'verified',
            'Missing verified ruleset receipt')
    verify_freshness(receipt, datetime.now(BEIJING), os.getenv('GITHUB_EVENT_NAME') == 'schedule')
    files = verify_files(receipt)
    artifacts = verify_clients(files, receipt)
    verify_resources(files, receipt)
    subscriptions = sorted(n for n in artifacts if n.startswith('Egern/') and n.endswith('.yaml'))
    require('Egern/APNs.yaml' in subscriptions, 'Missing APNs subscription')
    require({Path(n).stem for n in subscriptions} ==
            {Path(n).stem for n in artifacts if n.startswith('sing-box/') and n.endswith('.json')},
            'Different Egern and sing-box subscription names')
    v4 = v6 = with_v6 = 0
    for name in subscriptions:
        path = Path(name)
        reference = read_json(Path('sing-box') / (path.stem + '.json'))
        a, b = verify_egern(name, path.read_bytes(), reference)
        v4 += a
        v6 += b
        with_v6 += bool(b)
    if patch := receipt.get('egern_hotfix'):
        require((with_v6, v6) == (patch['subscription_count'], patch['ipv6_cidr_count']),
                'Egern IPv6 counts differ from the hotfix receipt')
    print(f'Verified {sha}: {len(files)} managed files, {len(artifacts)} subscription files across 8 clients, DNS and Geo.')
    print(f'Egern: {len(subscriptions)} subscriptions, {v4} IPv4 entries and {v6} IPv6 entries in {with_v6} subscriptions.')


if __name__ == '__main__':
    main()
