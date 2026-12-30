"""Read-only checks over the public Git snapshot. No access to the builder is needed."""
import argparse
from collections import Counter, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import cache
from pathlib import Path
import hashlib
import ipaddress
import json
import os
import re
import struct
import subprocess
import zlib

CLIENTS = {
    'Egern': {'.yaml'}, 'Loon': {'.lsr'}, 'Mihomo': {'.mrs', '.yaml'}, 'Quantumult-X': {'.list'},
    'Shadowrocket': {'.list'}, 'Stash': {'.mrs', '.yaml'}, 'Surge': {'.list'}, 'sing-box': {'.json', '.srs'},
}
INDEPENDENT = ('Profiles/', 'Mihomo/profiles/', 'Loon/profiles/', 'icons/')
LEGACY_CHECK_FILES = frozenset({'.github/scripts/verify_publication.py', '.github/workflows/verify-publication.yml'})
CHECK_FILES = LEGACY_CHECK_FILES | {'.github/scripts/test_verify_publication.py'}
GEO = {'Country.mmdb', 'ASN.mmdb', 'GeoIP.dat', 'GeoSite.dat'}
BEIJING = timezone(timedelta(hours=8))
CONTRACT_VERSION = 1

# GitHub Meta, domains.actions and domains.actions_inbound.full_domains.
# These are two complete inventories. Do not fill gaps between account numbers.
BLOB_ROOT = 'blob.core.windows.net'
LEGACY_ACTIONS = {f'productionresultssa{i}.{BLOB_ROOT}' for i in range(20)}
REVIEWED_ACTIONS = LEGACY_ACTIONS | {
    f'productionresultssa{i}.{BLOB_ROOT}' for i in (*range(30, 50), *range(100, 200))
}
TENANT_ROOTS = {
    'bitbucket.io', 'fly.dev', 'herokuapp.com', 'now.sh', 'pages.dev', 'r2.dev', 'toolforge.org',
    'trycloudflare.com', 'ts.net', 'vercel.app', 'wmcloud.org', 'wmflabs.org', 'workers.dev',
}
TENANT_PARENTS = {root.partition('.')[2] for root in TENANT_ROOTS}
TENANT_CHILDREN = tuple('.' + root for root in TENANT_ROOTS)
TAILSCALE_CONTROLS = {'controlplane.tailscale.com', 'login.tailscale.com', 'status.tailscale.com', 'tailscale.com'}
IP_PROJECT = 'ipgeo.vercel.app'
CLOUD_SUBSCRIPTIONS = {
    'GitHub', 'Developer', 'Gitlab', 'Atlassian', 'Bitbucket', 'Tailscale', 'LAN', 'IP Check',
    'Cloudflare', 'Cloudflare CN', 'Vercel', 'Heroku', 'FlyIO', 'Wikimedia',
    'Microsoft', 'Azure', 'Cloudflare IPFS', 'Vercel v0', 'Cloudflare AI Gateway',
    'DoH', 'Game Downloads', 'Games Intl',
}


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


def verify_files(root, tracked, receipt):
    ci = {p for p in tracked if p.startswith('.github/')}
    require(ci in (CHECK_FILES, LEGACY_CHECK_FILES), 'Unexpected public CI inventory')
    actual = {p for p in tracked if p and not p.startswith(INDEPENDENT)} - ci - {'publication.json'}
    expected = {p: v for p, v in receipt['files'].items() if not p.startswith(INDEPENDENT)}
    require(actual == expected.keys(), f'Inventory mismatch: {sorted(actual ^ expected.keys())[:10]}')
    for name, digest in expected.items():
        path = root / name
        require(path.is_file() and not path.is_symlink(), f'Missing or linked file: {name}')
        with path.open('rb') as stream:
            require(hashlib.file_digest(stream, 'sha256').hexdigest() == digest, f'SHA-256 mismatch: {name}')
    return expected


def verify_clients(root, files, receipt):
    counts = read_json(root / '.ruleset/rule-file-counts.json')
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


def verify_resources(root, files, receipt):
    resources = read_json(root / 'Geo/manifest.json')['resources']
    for name in GEO:
        require(resources[name]['sha256'] == files['Geo/' + name], f'Geo digest mismatch: {name}')
    require(resources['GeoSite.dat']['client_artifacts_sha256'] == receipt['client_artifacts_sha256'],
            'GeoSite and client artifacts differ')
    dns = {'DNS/DNS Hijacking.conf'} | {
        f'DNS/{group}.{ext}' for group in ('Apple DNS CN', 'DNS Accelerate CN', 'Google DNS CN')
        for ext in ('txt', 'json', 'mrs', 'srs')
    }
    require(dns <= files.keys(), f'Missing DNS resources: {sorted(dns - files.keys())}')


@cache
def yaml_parser():
    import yaml

    class RuleLoader(yaml.CSafeLoader):
        def construct_mapping(self, node, deep=False):
            return unique_mapping(self.construct_pairs(node, deep=deep))

    return yaml, RuleLoader


def verify_egern(path, data, reference):
    yaml, loader = yaml_parser()
    rules = yaml.load(data, Loader=loader)
    require(isinstance(rules, dict) and all(isinstance(v, list) for v in rules.values()),
            f'{path}: expected a map of rule lists')
    if Path(path).stem in CLOUD_SUBSCRIPTIONS:
        require(rules.keys() <= {'domain_set', 'domain_suffix_set', 'ip_cidr_set', 'ip_cidr6_set'},
                f'{path}: unexpected cloud rule type')
    header = re.findall(rb'^# Rule Count: (\d+)\r?$', data, re.MULTILINE)
    require(len(header) == 1 and int(header[0]) == sum(map(len, rules.values())), f'{path}: wrong Rule Count')
    for key, field in (('domain_set', 'domain'), ('domain_suffix_set', 'domain_suffix')):
        values = rules.get(key, [])
        expected = [v for group in reference['rules'] for v in group.get(field, [])]
        require(all(isinstance(v, str) and v for v in values + expected), f'{path}: invalid {key}')
        require(len(set(values)) == len(values), f'{path}: duplicate {key}')
        require(Counter(values) == Counter(expected), f'{path}: {key} differs from sing-box')
    actual = []
    for key, version in (('ip_cidr_set', 4), ('ip_cidr6_set', 6)):
        for value in rules.get(key, []):
            require(isinstance(value, str) and ipaddress.ip_network(value).version == version,
                    f'{path}: wrong IP family in {key} for {value}')
            actual.append(value)
    expected = [v for group in reference['rules'] for v in group.get('ip_cidr', [])]
    require(len(set(actual)) == len(actual), f'{path}: duplicate CIDRs')
    require(Counter(actual) == Counter(expected), f'{path}: CIDRs differ from sing-box')
    return len(rules.get('ip_cidr_set', [])), len(rules.get('ip_cidr6_set', []))


def within(host, root):
    return host == root or host.endswith('.' + root)


def verify_tenant_scope(name, exact, suffix):
    if name == 'LAN':
        require('ts.net' in suffix, 'LAN: missing ts.net suffix')
    if name == 'Tailscale':
        require(exact == TAILSCALE_CONTROLS and not suffix, 'Tailscale: expected exact control hosts only')
    if name == 'IP Check':
        require(IP_PROJECT in exact, 'IP Check: missing exact ipgeo.vercel.app')
    if name in ('Cloudflare', 'Cloudflare CN'):
        require('cloudflareinsights-cn.com' not in exact | suffix, f'{name}: unexpected Insights route')
    for rule in suffix:
        if name == 'LAN' and rule == 'ts.net':
            continue
        host = rule.lower().strip('.')
        require(host not in TENANT_ROOTS and host not in TENANT_PARENTS and not host.endswith(TENANT_CHILDREN),
                f'{name}: forbidden shared suffix {host}')
    for rule in exact:
        host = rule.lower().rstrip('.')
        if host in TENANT_ROOTS or host.endswith(TENANT_CHILDREN):
            # A named tracking endpoint in a blocker is independent of brand routing.
            require((name == 'IP Check' and rule == IP_PROJECT) or
                    (name in ('Ads', 'Privacy', 'Trackers', 'Telemetry', 'Analytics', 'pcdn')
                     and host not in TENANT_ROOTS and host != IP_PROJECT),
                    f'{name}: unexpected exact tenant host {host}')


def verify_cloud_boundaries(subscriptions):
    """Check shared hosting policy on the published (exact, suffix) domain sets."""
    for name, (exact, suffix) in subscriptions.items():
        verify_tenant_scope(name, exact, suffix)
    snapshots = {}
    for name in ('GitHub', 'Developer'):
        require(name in subscriptions, f'Missing GitHub Actions subscription: {name}')
        exact, suffix = subscriptions[name]
        actions = {host for host in exact if host.startswith('productionresultssa')}
        require(actions in (LEGACY_ACTIONS, REVIEWED_ACTIONS),
                f'{name}: incomplete or unexpected GitHub Actions account list')
        # Independent Copilot and VS Code endpoints share this service.
        allowed = actions | {'copilotprodattachments.blob.core.windows.net'}
        if name == 'Developer':
            allowed.add('vscode.blob.core.windows.net')
        require(all(host in allowed for host in exact if within(host.lower().rstrip('.'), BLOB_ROOT)),
                f'{name}: unreviewed Blob account')
        for value in suffix:
            host = value.lower().strip('.')
            require(not (within(host, BLOB_ROOT) or within(BLOB_ROOT, host)), f'{name}: broad Blob suffix')
        snapshots[name] = actions
    require(snapshots['GitHub'] == snapshots['Developer'], 'GitHub Actions differ between GitHub and Developer')
    return len(snapshots['GitHub'])


def verify_cloud_clients(root, name, exact, suffix):
    expected = Counter(('domain', host) for host in exact)
    expected.update(('domain_suffix', host) for host in suffix)
    for client, ext in (('Loon', 'lsr'), ('Quantumult-X', 'list'), ('Shadowrocket', 'list'), ('Surge', 'list')):
        path = f'{client}/{name}.{ext}'
        quantumult = client == 'Quantumult-X'
        prefix = 'host' if quantumult else 'DOMAIN'
        kinds = {prefix: 'domain', prefix + ('-suffix' if quantumult else '-SUFFIX'): 'domain_suffix'}
        actual = Counter()
        for line in (root / path).read_text(encoding='utf-8').splitlines():
            if not line or line.startswith('#'):
                continue
            fields = line.split(',')
            kind = fields[0]
            if kind in ('IP-CIDR', 'IP-CIDR6', 'ip-cidr', 'ip6-cidr'):
                continue
            require(kind in kinds and len(fields) == (3 if quantumult else 2),
                    f'{path}: unexpected shared cloud rule')
            actual[kinds[kind], fields[1]] += 1
        require(actual == expected, f'{path}: domains differ from sing-box')


def domain_index(keys, length):
    """Expected breadth-first index of reversed domain names, without compression."""
    tree = {}
    for key in keys:
        node = tree
        for label in reversed(key.encode('ascii')):
            node = node.setdefault(label, {})
        node[None] = True

    def mark(words, offset):
        while len(words) <= offset // 64:
            words.append(0)
        words[offset // 64] |= 1 << (offset % 64)

    terminals, edges, labels = [], [], bytearray()
    queue = deque([tree])
    index = 0
    while queue:
        node = queue.popleft()
        if node.pop(None, False):
            mark(terminals, index)
        for label in sorted(node):
            labels.append(label)
            queue.append(node[label])
        # One zero bit per child edge and a one bit at the end of each node.
        mark(edges, len(labels) + index)
        index += 1
    data = bytearray()
    for words in (terminals, edges):
        data.extend(length(len(words)))
        data.extend(struct.pack(f'>{len(words)}Q', *words))
    return data + length(len(labels)) + labels


def verify_mrs(root, name, exact, suffix):
    try:
        from compression import zstd
    except ImportError:  # Python 3.12 CI
        from backports import zstd

    # Mihomo MRS v1 stores a suffix as the bare host and its +. wildcard.
    keys = exact | suffix | {'+.' + host for host in suffix}
    expected = b'MRS\x01\x00' + struct.pack('>QQB', len(exact) + len(suffix), 0, 1)
    expected += domain_index(keys, lambda n: n.to_bytes(8, 'big'))
    for client in ('Mihomo', 'Stash'):
        path = f'{client}/{name}.mrs'
        decoder = zstd.ZstdDecompressor()
        try:
            data = decoder.decompress((root / path).read_bytes(), len(expected) + 1)
        except zstd.ZstdError as error:
            raise ValueError(f'{path}: invalid MRS compression') from error
        require(decoder.eof and not decoder.unused_data and data == expected,
                f'{path}: MRS domains differ from sing-box')


def uvarint(n):
    encoded = bytearray()
    while n >= 128:
        encoded.append((n & 127) | 128)
        n >>= 7
    encoded.append(n)
    return encoded


def verify_srs(root, name, exact, suffix, cidrs):
    # SRS v2: one default rule, domain matcher, optional IP ranges, end and invert flag.
    path = f'sing-box/{name}.srs'
    keys = exact | {'\n' + host for host in suffix}
    expected = b'\x01\x00\x02\x00' + domain_index(keys, uvarint)
    if cidrs:
        ranges = []
        for net in sorted(map(ipaddress.ip_network, cidrs), key=lambda n: (n.version, n.network_address)):
            start, end = net.network_address, net.broadcast_address
            if ranges and ranges[-1][1].version == start.version and int(ranges[-1][1]) + 1 >= int(start):
                ranges[-1][1] = max(end, ranges[-1][1])
            else:
                ranges.append([start, end])
        expected += b'\x06\x01' + len(ranges).to_bytes(8, 'big')
        expected += b''.join(bytes([len(ip.packed)]) + ip.packed for pair in ranges for ip in pair)
    expected += b'\xff\x00'
    data = (root / path).read_bytes()
    require(data.startswith(b'SRS\x02'), f'{path}: expected SRS v2')
    decoder = zlib.decompressobj()
    try:
        actual = decoder.decompress(data[4:], len(expected) + 1)
    except zlib.error as error:
        raise ValueError(f'{path}: invalid SRS compression') from error
    require(decoder.eof and not decoder.unused_data and actual == expected, f'{path}: SRS differs from JSON')


@dataclass(frozen=True)
class Verification:
    managed_files: int
    subscription_files: int
    egern_subscriptions: int
    egern_ipv4: int
    egern_ipv6: int
    egern_with_ipv6: int
    github_actions_hosts: int = 0


def verify_publication(root, tracked, *, now, daily=False, allow_local=False):
    """Verify published artifacts using root-relative paths from Git, without changing cwd."""
    root = Path(root)
    receipt = read_json(root / 'publication.json')
    contract = receipt.get('schema_version', CONTRACT_VERSION)
    require(type(contract) is int and contract == CONTRACT_VERSION, 'Unsupported publication schema version')
    require(receipt['repository'] == 'elianokk/ruleset', 'Missing verified ruleset receipt')
    if receipt['status'] == 'verified':
        verify_freshness(receipt, now, daily)
    else:
        require(allow_local and not daily and receipt['status'] == 'local', 'Missing verified ruleset receipt')
    files = verify_files(root, set(tracked), receipt)
    artifacts = verify_clients(root, files, receipt)
    verify_resources(root, files, receipt)
    subscriptions = sorted(n for n in artifacts if n.startswith('Egern/') and n.endswith('.yaml'))
    require('Egern/APNs.yaml' in subscriptions, 'Missing APNs subscription')
    require({Path(n).stem for n in subscriptions} ==
            {Path(n).stem for n in artifacts if n.startswith('sing-box/') and n.endswith('.json')},
            'Different Egern and sing-box subscription names')
    # IP sets for Mihomo and Stash have a separate -IP stem. All clients
    # must expose the same logical subscriptions, even if file counts agree.
    expected_names = {Path(n).stem for n in subscriptions}
    separate_ip = set()
    cloud, cloud_ips = {}, {}
    v4 = v6 = with_v6 = 0
    for name in subscriptions:
        path = root / name
        reference = read_json(root / 'sing-box' / (path.stem + '.json'))
        a, b = verify_egern(name, path.read_bytes(), reference)
        if path.stem in CLOUD_SUBSCRIPTIONS:
            for client in ('Mihomo', 'Stash'):
                alternate = f'{client}/{path.stem}.yaml'
                require(alternate not in files, f'{alternate}: unexpected parallel cloud rules')
            groups = reference['rules']
            require(len(groups) == 1 and groups[0].keys() <= {'domain', 'domain_suffix', 'ip_cidr'},
                    f'sing-box/{path.stem}.json: unexpected cloud rule type')
            cloud[path.stem] = set(groups[0].get('domain', [])), set(groups[0].get('domain_suffix', []))
            cloud_ips[path.stem] = groups[0].get('ip_cidr', [])
            verify_cloud_clients(root, path.stem, *cloud[path.stem])
        else:
            # Egern has already proved equality of both fields with the JSON.
            for group in reference['rules']:
                verify_tenant_scope(path.stem, group.get('domain', []), group.get('domain_suffix', []))
        if a or b:
            separate_ip.add(path.stem + '-IP')
        v4 += a
        v6 += b
        with_v6 += bool(b)
    actions = 0
    if len(expected_names) > 1:
        missing = CLOUD_SUBSCRIPTIONS - cloud.keys()
        require(not missing, f'Missing shared cloud subscriptions: {sorted(missing)}')
        actions = verify_cloud_boundaries(cloud)
        for name, (exact, suffix) in cloud.items():
            verify_mrs(root, name, exact, suffix)
            verify_srs(root, name, exact, suffix, cloud_ips[name])
    for client in CLIENTS:
        stems = {Path(n).stem for n in artifacts if n.startswith(client + '/')}
        if client in ('Mihomo', 'Stash'):
            stems -= separate_ip - expected_names
        require(stems == expected_names, f'{client}: subscription names differ from Egern')
    if patch := receipt.get('egern_hotfix'):
        require((with_v6, v6) == (patch['subscription_count'], patch['ipv6_cidr_count']),
                'Egern IPv6 counts differ from the hotfix receipt')
    return Verification(len(files), len(artifacts), len(subscriptions), v4, v6, with_v6, actions)


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def candidate_paths(repo, commit, root):
    require(root.is_dir() and not root.is_symlink() and not root.is_junction(),
            'Expected a regular candidate archive directory')
    require(re.fullmatch(r'[0-9a-f]{40}', commit), 'Expected a full candidate commit ID')
    require(git(repo, 'rev-parse', '--verify', f'{commit}^{{commit}}').decode().strip() == commit,
            'Candidate must identify a commit')
    tracked = set()
    for entry in git(repo, 'ls-tree', '-r', '-z', '--full-tree', commit).split(b'\0'):
        if not entry:
            continue
        info, path = entry.split(b'\t', 1)
        name = path.decode('utf-8')
        tracked.add(name)
        if not name.startswith(INDEPENDENT):
            mode, kind, _ = info.split()
            require(mode in {b'100644', b'100755'} and kind == b'blob', f'Expected a regular file in Git: {name}')

    # The candidate receipt must come from the Git object. Its hashes bind the managed archive files.
    require('publication.json' in tracked, 'Missing candidate receipt in Git')
    expected = {p for p in tracked if not p.startswith(INDEPENDENT)}
    actual = set()
    for directory, dirs, names in root.walk():
        for path in (directory / name for name in dirs + names):
            name = path.relative_to(root).as_posix()
            require(not path.is_symlink() and not path.is_junction(), f'Unexpected link in candidate archive: {name}')
            if name + '/' in INDEPENDENT and path.is_dir():
                dirs.remove(path.name)
            elif path.is_file() and not name.startswith(INDEPENDENT):
                actual.add(name)
            else:
                require(path.is_dir(), f'Expected a regular file in candidate archive: {name}')
    require(actual == expected, f'Candidate archive inventory mismatch: {sorted(actual ^ expected)[:10]}')
    require((root / 'publication.json').read_bytes() == git(repo, 'show', f'{commit}:publication.json'),
            'Archive receipt differs from the candidate commit')
    for name in sorted(expected & CHECK_FILES):
        require((root / name).read_bytes() == git(repo, 'show', f'{commit}:{name}'),
                f'Archive CI file differs from the candidate commit: {name}')
    return tracked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-tree', type=Path, help='root of an unpacked candidate git archive')
    parser.add_argument('--git-repo', type=Path, help='local Git repository containing the candidate commit')
    parser.add_argument('--candidate', help='full commit ID of the candidate')
    parser.add_argument('--allow-local', action='store_true', help='allow a local receipt in candidate mode only')
    args = parser.parse_args()
    options = (args.candidate_tree, args.git_repo, args.candidate)
    if any(value is not None for value in options) and not all(options):
        parser.error('--candidate-tree, --git-repo and --candidate must be used together')
    if args.allow_local and not args.candidate_tree:
        parser.error('--allow-local is only available in candidate mode')

    if args.candidate_tree:
        root = args.candidate_tree
        sha = args.candidate
        tracked = candidate_paths(args.git_repo, sha, root)
        daily = False
    else:
        root = Path.cwd()
        sha = git(root, 'rev-parse', 'HEAD').decode().strip()
        require(sha == os.getenv('GITHUB_SHA', sha), 'Checkout differs from the triggering commit')
        tracked = set(git(root, 'ls-files', '-z').decode('utf-8').split('\0')) - {''}
        daily = os.getenv('GITHUB_EVENT_NAME') == 'schedule'

    result = verify_publication(root, tracked, now=datetime.now(BEIJING), daily=daily, allow_local=args.allow_local)
    print(f'Verified {sha}: {result.managed_files} managed files, {result.subscription_files} subscription files '
          'across 8 clients, DNS and Geo.')
    print(f'Egern: {result.egern_subscriptions} subscriptions, {result.egern_ipv4} IPv4 entries and '
          f'{result.egern_ipv6} IPv6 entries in {result.egern_with_ipv6} subscriptions.')
    if result.github_actions_hosts:
        print(f'Shared cloud: {len(CLOUD_SUBSCRIPTIONS)} subscriptions across 8 clients, '
              f'{result.github_actions_hosts} exact GitHub Actions accounts in both GitHub and Developer.')


if __name__ == '__main__':
    main()
