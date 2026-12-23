from __future__ import annotations
import argparse, datetime as dt, hashlib, ipaddress, json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / '.ruleset'
CACHE = STATE / 'cache'
CANON = STATE / 'canonical'
MANIFEST = STATE / 'manifest.json'
SOURCE_URL = 'https://static-file-global.353355.xyz/rules/cn-additional-list.txt'
FORMAT_VERSION = 'ruleset-domain-build-v4'
CLIENTS = {
    'Mihomo': '.mrs', 'Stash': '.mrs', 'Surge': '.list', 'Loon': '.lsr',
    'Quantumult-X': '.list', 'Egern': '.yaml', 'Shadowrocket': '.list',
    'sing-box': '.srs',
}
INTL_CATEGORIES = {'AI Intl', 'Games Intl', 'News Intl', 'Media Intl', 'Social Intl', 'Payments Intl', 'Crypto', 'Banks'}
BUSINESS_CATALOG = json.loads((STATE / 'registry' / 'business-catalog.json').read_text('utf-8'))
FUNCTIONAL_CATEGORIES = {item['name'] for item in BUSINESS_CATALOG['functional_categories']}
BRAND_CATEGORIES = {'Brand Services', 'Brand Bundles'}
PROXY_CATEGORIES = INTL_CATEGORIES | FUNCTIONAL_CATEGORIES | BRAND_CATEGORIES | {'Standalone'}
DIRECT_CATEGORIES = {'China-Native', 'Foreign Direct', 'China', 'Domestic aggregate'}
OUTPUT_NAME = {'News Intl': 'News-Intl'}
# Each published AI bundle also belongs in AI Intl, including domestic and shared
# endpoints. Keep source regions separate until direct routes and filters are final.
AI_MERGES = {
    'Alibaba AI Intl': ('Qwen Intl', 'Alibaba Model Studio Intl'),
    'Tencent Hunyuan': ('Tencent Hunyuan', 'Tencent Hunyuan Intl', 'Tencent Hunyuan Shared'),
    'ByteDance AI': ('ByteDance AI Intl', 'ByteDance Seed', 'BytePlus ModelArk'),
    'Baidu AI': ('Baidu ERNIE', 'Baidu Qianfan Intl', 'Baidu Wenxin'),
    'Kling AI': ('Kling AI', 'Kling AI Intl', 'Kling AI Media'),
}
# Messenger remains a Communication source. Only the published Facebook file
# combines all of its social and messaging rules.
OUTPUT_MERGES = {**AI_MERGES, 'Facebook': ('Facebook', 'Facebook Messenger')}
MERGE_CATEGORIES = {**dict.fromkeys(AI_MERGES, 'AI Intl'), 'Facebook': 'Social Intl'}
AI_SOURCES = {source for sources in AI_MERGES.values() for source in sources}
MERGED_SOURCE_TO_OUTPUT = {
    source: target for target, sources in OUTPUT_MERGES.items() for source in sources
}
RULE_DOMAIN_RE = re.compile(r'(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*\Z')
DOMAIN_RE = re.compile(r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z')

class BuildError(RuntimeError): pass

def safe_name(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', '-', name).strip().rstrip('.')

def write_if_changed(path: Path, data: bytes) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == data:
        return False
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_bytes(data)
    # Windows scanners and sync clients can briefly deny replacement of a
    # generated file. Retry only those transient sharing/permission errors;
    # persistent failures still abort the build with the original exception.
    retry_delays = (0.1, 0.25, 0.5, 1.0, 2.0, 4.0)
    for delay in retry_delays:
        try:
            os.replace(tmp, path)
            break
        except PermissionError as exc:
            if os.name != 'nt' or getattr(exc, 'winerror', None) not in {5, 32}:
                raise
            time.sleep(delay)
    else:
        try:
            os.replace(tmp, path)
        except PermissionError as exc:
            if os.name != 'nt' or getattr(exc, 'winerror', None) not in {5, 32}:
                raise
            # Some Windows indexers or sync clients deny delete/replace while
            # still allowing a normal write to the existing destination. The
            # atomic path remains preferred; this is the bounded final fallback
            # after all transient replacement retries have been exhausted.
            with path.open('wb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            tmp.unlink(missing_ok=True)
    return True


def inventory_fingerprint(rows) -> str:
    """Hash the generated rule inventory, independent of JSON formatting."""
    payload = [{
        'name': row['name'],
        'canonical_name': row.get('canonical_name'),
        'merged_from': row.get('merged_from'),
        'categories': row.get('categories', []),
        'routing': row.get('routing'),
        'exact_count': row.get('exact_count', 0),
        'suffix_count': row.get('suffix_count', 0),
        'ip_cidr_count': row.get('ip_cidr_count', 0),
        'client_artifacts': row.get('client_artifacts', {}),
    } for row in sorted(rows, key=lambda item: item['name'])]
    encoded = json.dumps(payload, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()
    return hashlib.sha256(encoded).hexdigest()


def artifact_inventory_fingerprint(artifacts) -> str:
    """Hash every generated artifact path together with its content digest."""
    payload = []
    for relative in sorted(artifacts):
        path = (ROOT / relative).resolve()
        if ROOT not in path.parents or not path.is_file():
            raise BuildError(f'generated client artifact is missing: {relative}')
        payload.append({'path': relative, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    encoded = json.dumps(payload, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()
    return hashlib.sha256(encoded).hexdigest()


def binary_sha256(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()

def valid_host(name, domain):
    # HAP service discovery uses a DNS-SD service name, not an Internet hostname.
    return (name in {'HomeKit', 'Apple'} and domain == '_hap._tcp.local') or bool(RULE_DOMAIN_RE.fullmatch(domain))


def sort_cidrs_ipv4_first(values):
    """Return canonical CIDRs in stable IPv4-then-IPv6 order."""
    parsed = []
    for value in values:
        network = ipaddress.ip_network(value, strict=True)
        if network.with_prefixlen != value:
            raise BuildError(f'non-canonical CIDR: {value}')
        parsed.append((network, value))
    return [value for _, value in sorted(
        parsed,
        key=lambda item: (item[0].version, int(item[0].network_address), item[0].prefixlen),
    )]


def parse_canonical(path: Path) -> tuple[set[str], set[str]]:
    exact, suffix = set(), set()
    for n, raw in enumerate(path.read_text('utf-8-sig').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'): continue
        bits = line.split(',', 1)
        if len(bits) != 2 or bits[0] not in {'DOMAIN', 'DOMAIN-SUFFIX'}:
            raise BuildError(f'{path}:{n}: invalid canonical rule: {raw!r}')
        domain = bits[1].strip().lower().rstrip('.')
        if not valid_host(path.name.removesuffix('.canonical.txt'), domain):
            raise BuildError(f'{path}:{n}: invalid domain: {domain!r}')
        (exact if bits[0] == 'DOMAIN' else suffix).add(domain)
    return exact, suffix

def parse_source_text(text: str, *, min_domains: int = 10000) -> tuple[set[str], dict]:
    exact, invalid = set(), []
    declared = None
    updated = None
    for raw in text.lstrip('\ufeff').splitlines():
        line = raw.strip()
        if not line: continue
        if line.startswith('#'):
            m = re.search(r'Total Lines:\s*(\d+)', line, re.I)
            if m: declared = int(m.group(1))
            m = re.search(r'Updated:\s*([0-9-]+(?:\s+[0-9:]+)?)', line, re.I)
            if m: updated = m.group(1)
            continue
        if '#' in line: line = line.split('#', 1)[0].strip()
        domain = line.lower().rstrip('.')
        if not domain.isascii() or not DOMAIN_RE.fullmatch(domain):
            invalid.append(raw[:200]); continue
        try:
            ipaddress.ip_address(domain)
            invalid.append(raw[:200]); continue
        except ValueError:
            pass
        exact.add(domain)
    if len(exact) < min_domains:
        raise BuildError(f'source too small: {len(exact)} valid domains; minimum is {min_domains}')
    if invalid and len(invalid) / max(len(exact) + len(invalid), 1) > 0.01:
        raise BuildError(f'too many malformed source lines: {len(invalid)}')
    if declared and len(exact) < declared * 0.80:
        raise BuildError(f'source count {len(exact)} is far below declared total {declared}')
    return exact, {'declared_lines': declared, 'valid_unique_domains': len(exact), 'invalid_lines': len(invalid), 'updated': updated, 'invalid_preview': invalid[:20]}

def snapshot_domains():
    return parse_source_text((CACHE / 'cn-additional-list.txt').read_text('utf-8-sig'))[0]


def retired_domains(managed, protected):
    """Keep old observations for audit, but only apply retirements we own."""
    path = STATE / 'dead.jsonl'
    retired = set()
    if path.exists():
        for n, line in enumerate(path.read_text('utf-8-sig').splitlines(), 1):
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get('kind', 'domain') == 'ip':
                continue
            host = record.get('value') or record.get('domain')
            if not host:
                raise BuildError(f'{path}:{n}: missing retired domain')
            retired.add(host)
    return retired - managed - protected


def fetch_source(url: str) -> tuple[set[str], dict, str]:
    CACHE.mkdir(parents=True, exist_ok=True)
    snapshot = CACHE / 'cn-additional-list.txt'
    metadata_path = CACHE / 'cn-additional-source.json'
    failure = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'ruleset-actions/1.0', 'Accept': 'text/plain'})
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = resp.read(15_000_001)
                if len(raw) > 15_000_000: raise BuildError('source exceeds 15 MB safety limit')
            text = raw.decode('utf-8-sig')
            domains, stats = parse_source_text(text)
            if snapshot.exists():
                previous, _ = parse_source_text(snapshot.read_text('utf-8-sig'))
                if len(domains) < len(previous) * 0.90:
                    raise BuildError('source count dropped more than 10%; keep the last successful snapshot')
                retained_path = CACHE / 'cn-additional-retained.json'
                retained = json.loads(retained_path.read_text('utf-8')) if retained_path.exists() else {}
                for value in previous - domains:
                    retained.setdefault(value, {'first_removed_at': dt.datetime.now(dt.timezone.utc).date().isoformat(), 'reason': 'source_removed_not_dead'})
                for value in domains: retained.pop(value, None)
                write_if_changed(retained_path, (json.dumps(retained, ensure_ascii=False, indent=2)+'\n').encode())
            digest = hashlib.sha256(raw).hexdigest()
            stats.update({'url': url, 'sha256': digest, 'fetched_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'mode': 'fresh'})
            write_if_changed(snapshot, raw)
            write_if_changed(metadata_path, (json.dumps(stats, ensure_ascii=False, indent=2) + '\n').encode())
            return domains, stats, 'fresh'
        except Exception as exc:
            failure = str(exc)
            if attempt < 2: time.sleep(2 ** attempt)
    if snapshot.exists():
        raw = snapshot.read_bytes()
        try:
            domains, stats = parse_source_text(raw.decode('utf-8-sig'))
            old = json.loads(metadata_path.read_text('utf-8')) if metadata_path.exists() else {}
            old.update({'url': url, 'fallback_reason': failure, 'mode': 'cached'})
            return domains, old | stats, 'cached'
        except Exception as exc:
            raise BuildError(f'network fetch failed ({failure}) and saved snapshot is invalid ({exc})') from exc
    raise BuildError(f'cannot fetch source and no successful snapshot exists: {failure}')

def is_domain_overlap(candidate: str, kind: str, domain: str) -> bool:
    if candidate == domain: return True
    if kind == 'DOMAIN-SUFFIX' and candidate.endswith('.' + domain): return True
    return domain.endswith('.' + candidate)

def ancestors(domain: str):
    labels = domain.split('.')
    for i in range(1, len(labels)):
        yield '.'.join(labels[i:])

def under_domain_roots(domain: str, roots) -> bool:
    return any(domain == root or domain.endswith('.' + root) for root in roots)

def protected_parents(exact, suffix):
    from service_policy import SHARED_PARENTS, REGIONAL_HOSTS
    # A dedicated GitLab asset host takes precedence over the shared domestic
    # service. Other conflicting hosts/suffixes must still be checked normally.
    parents = {}
    for kind, values in (('DOMAIN', exact), ('DOMAIN-SUFFIX', suffix)):
        for root in sorted(values):
            for parent in ancestors(root):
                if (kind == 'DOMAIN' and root == 'gitlab-assets.oss-cn-hongkong.aliyuncs.com'
                        and parent == 'aliyuncs.com'):
                    continue
                if parent in SHARED_PARENTS and root in REGIONAL_HOSTS:
                    continue
                parents.setdefault(parent, (kind, root))
    return parents


def compact(exact: set[str], suffix: set[str]) -> tuple[list[str], list[str]]:
    suffix = set(suffix)
    # Check only label ancestors; avoids quadratic work on the 44k-domain source.
    keep_suffix = {d for d in suffix if not any(parent in suffix for parent in ancestors(d))}
    keep_exact = {d for d in exact if not any(parent in keep_suffix for parent in [d, *ancestors(d)])}
    return sorted(keep_exact), sorted(keep_suffix)

def digest_rules(exact: set[str], suffix: set[str], compiler: str, extra=None, ip_cidr=None) -> str:
    payload = {'format': FORMAT_VERSION, 'compiler': compiler, 'domain': sorted(exact), 'domain_suffix': sorted(suffix)}
    if extra: payload['extra'] = extra
    if ip_cidr: payload['ip_cidr'] = sorted(ip_cidr)
    return hashlib.sha256(json.dumps(payload, separators=(',', ':'), sort_keys=True).encode()).hexdigest()

def run(args: list[str]) -> str:
    proc = subprocess.run([str(x) for x in args], cwd=ROOT, text=True, capture_output=True)
    if proc.returncode:
        raise BuildError(f'command failed: {args[0]}\n{(proc.stderr or proc.stdout)[-3000:]}')
    return proc.stdout.strip()

def decompiled_values(obj: dict, key: str) -> set[str]:
    """Normalize sing-box decompiler fields, which may be a scalar or list."""
    values = set()
    for rule in obj.get('rules', []):
        raw = rule.get(key, []) or []
        if isinstance(raw, str): raw = [raw]
        values.update(raw)
    return values

def compile_mrs(mihomo: Path, name: str, exact: list[str], suffix: list[str], target: Path, roundtrip=True) -> None:
    with tempfile.TemporaryDirectory(prefix='ruleset-mrs-') as td:
        td = Path(td); src = td / 'input.txt'; decoded = td / 'roundtrip.txt'; out = td / 'result.mrs'
        src.write_text('\n'.join(exact + ['+.' + d for d in suffix]) + '\n', encoding='utf-8')
        run([mihomo, 'convert-ruleset', 'domain', 'text', src, out])
        if not roundtrip:
            write_if_changed(target, out.read_bytes())
            return
        run([mihomo, 'convert-ruleset', 'domain', 'mrs', out, decoded])
        got_exact, got_suffix = set(), set()
        for line in decoded.read_text('utf-8').splitlines():
            line = line.strip()
            if line.startswith('+.'): got_suffix.add(line[2:])
            elif line.startswith('.'): got_suffix.add(line[1:])
            elif line: got_exact.add(line)
        got_exact = {d for d in got_exact if not any(d == s or d.endswith('.' + s) for s in got_suffix)}
        # Mihomo stores a suffix match once. An exact host already covered by
        # that suffix is semantically redundant in MRS and is omitted by the
        # decompiler; compare the effective input set instead of requiring a
        # duplicate binary entry that the format will not preserve.
        expected_exact = {d for d in exact
                          if not any(d == s or d.endswith('.' + s) for s in suffix)}
        if (got_exact, got_suffix) != (expected_exact, set(suffix)):
            raise BuildError(f'Mihomo MRS round-trip mismatch for {name}')
        write_if_changed(target, out.read_bytes())

def canonical_cidr_set(values):
    networks = [ipaddress.ip_network(value, strict=True) for value in values]
    return {network.with_prefixlen for version in (4, 6)
            for network in ipaddress.collapse_addresses(n for n in networks if n.version == version)}


def compile_ip_mrs(mihomo: Path, name: str, cidrs: list[str], target: Path, roundtrip=True) -> None:
    with tempfile.TemporaryDirectory(prefix='ruleset-mrs-ip-') as td:
        td = Path(td); src = td / 'input.txt'; decoded = td / 'roundtrip.txt'; out = td / 'result.mrs'
        src.write_text('\n'.join(cidrs) + '\n', encoding='utf-8')
        run([mihomo, 'convert-ruleset', 'ipcidr', 'text', src, out])
        if roundtrip:
            run([mihomo, 'convert-ruleset', 'ipcidr', 'mrs', out, decoded])
            got = {ipaddress.ip_network(line.strip(), strict=True).with_prefixlen for line in decoded.read_text('utf-8').splitlines() if line.strip()}
            if canonical_cidr_set(got) != canonical_cidr_set(cidrs): raise BuildError(f'Mihomo IP MRS round-trip mismatch for {name}')
        write_if_changed(target, out.read_bytes())

def compile_srs(singbox: Path, name: str, exact: list[str], suffix: list[str], target: Path, extra=None, roundtrip=True) -> None:
    with tempfile.TemporaryDirectory(prefix='ruleset-srs-') as td:
        td = Path(td); src = td / 'source.json'; decoded = td / 'roundtrip.json'; out = td / 'result.srs'
        item = {}
        if exact: item['domain'] = exact
        if suffix: item['domain_suffix'] = suffix
        if extra: item.update(extra)
        src.write_text(json.dumps({'version': 2, 'rules': [item]}, separators=(',', ':')), encoding='utf-8')
        run([singbox, 'rule-set', 'compile', src, '-o', out])
        if not roundtrip:
            write_if_changed(target, out.read_bytes())
            return
        run([singbox, 'rule-set', 'decompile', out, '-o', decoded])
        obj = json.loads(decoded.read_text('utf-8'))
        for key, values in (extra or {}).items():
            found = decompiled_values(obj, key)
            matches = (canonical_cidr_set(found) == canonical_cidr_set(values)) if key == 'ip_cidr' else found == set(values)
            if not matches: raise BuildError(f'sing-box SRS {key} round-trip mismatch for {name}')
        got_exact, got_suffix = set(), set()
        for rule in obj.get('rules', []):
            ex = rule.get('domain', []) or []
            su = rule.get('domain_suffix', []) or []
            if isinstance(ex, str): ex = [ex]
            if isinstance(su, str): su = [su]
            got_exact.update(ex)
            got_suffix.update(str(x).lstrip('.') for x in su)
        # sing-box may compact a redundant exact host or child suffix that is
        # already covered by a broader suffix. Compare the effective compacted
        # domain set so a complete source list such as PCDN can retain every
        # declared text rule while its binary remains semantically equivalent.
        expected_effective = tuple(compact(set(exact), set(suffix)))
        actual_effective = tuple(compact(got_exact, got_suffix))
        if actual_effective != expected_effective:
            raise BuildError(f'sing-box SRS round-trip mismatch for {name}')
        write_if_changed(target, out.read_bytes())

def render_for_client(client: str, exact: list[str], suffix: list[str], policy: str,
                     ip_cidr: list[str] | None = None, *, ip_no_resolve: bool = False,
                     domain_policies: dict[str, str] | None = None,
                     ip_policies: dict[str, str] | None = None) -> bytes:
    ip_cidr = sort_cidrs_ipv4_first(ip_cidr or [])
    ipv4 = [value for value in ip_cidr if ipaddress.ip_network(value).version == 4]
    ipv6 = [value for value in ip_cidr if ipaddress.ip_network(value).version == 6]
    option = ',no-resolve' if ip_no_resolve else ''
    if client == 'Quantumult-X':
        if domain_policies is not None and (set(exact) | set(suffix)) - domain_policies.keys():
            raise BuildError('Quantumult X domain policy map is incomplete')
        policies = domain_policies or {}
        if any(value not in {'direct', 'proxy', 'reject'} for value in policies.values()):
            raise BuildError('Quantumult X domain policy map contains an invalid action')
        ordered_suffix = sorted(suffix, key=lambda d: (-d.count('.'), d)) if policy == 'mixed' else suffix
        lines = [f'host,{d},{policies.get(d, policy)}' for d in exact] + [f'host-suffix,{d},{policies.get(d, policy)}' for d in ordered_suffix]
        if ip_policies is not None and (set(ip_policies) != set(ip_cidr) or not set(ip_policies.values()) <= {'direct', 'proxy'}):
            raise BuildError('Quantumult X IP policy map is incomplete or invalid')
        routes = ip_policies or {}
        lines += [f'ip-cidr,{value},{routes.get(value, policy)}{option}' for value in ipv4]
        lines += [f'ip6-cidr,{value},{routes.get(value, policy)}{option}' for value in ipv6]
    elif client in {'Surge', 'Loon', 'Shadowrocket'}:
        lines = [f'DOMAIN,{d}' for d in exact] + [f'DOMAIN-SUFFIX,{d}' for d in suffix]
        lines += [f'IP-CIDR,{value}{option}' for value in ipv4]
        lines += [f'IP-CIDR6,{value}{option}' for value in ipv6]
    elif client == 'Egern':
        lines = (['domain_set:'] + [f'  - {d}' for d in exact] if exact else [])
        if suffix: lines += ([''] if lines else []) + ['domain_suffix_set:'] + [f'  - {d}' for d in suffix]
        if ipv4 or ipv6: lines += ([''] if lines else []) + ['ip_cidr_set:'] + [f'  - {value}' for value in ipv4 + ipv6]
    else:
        raise BuildError(f'unsupported text client {client}')
    return ('\n'.join(lines) + ('\n' if lines else '')).encode('utf-8')

def load_rows() -> list[dict]:
    rows = json.loads(MANIFEST.read_text('utf-8-sig'))
    out = []
    for row in rows:
        if row.get('status') != 'generated': continue
        if row.get('domain_rules', 0) <= 0: continue
        name = row['name']; path = CANON / (safe_name(name) + '.canonical.txt')
        if not path.is_file(): raise BuildError(f'missing canonical source for {name}: {path.name}')
        exact, suffix = parse_canonical(path)
        if len(exact) != row.get('exact') or len(suffix) != row.get('suffix'):
            raise BuildError(f'canonical inventory count mismatch for {name}')
        preserve_exact = set(row.get('preserve_exact', ()))
        preserve_suffix = set(row.get('preserve_suffix', ()))
        if not preserve_exact <= exact or not preserve_suffix <= suffix:
            raise BuildError(f'preserve anchors are absent from canonical source for {name}')
        out.append({'name': name, 'output_name': OUTPUT_NAME.get(name, name),
                    'categories': row.get('categories', []), 'exact': exact,
                    'suffix': suffix, 'preserve_exact': preserve_exact,
                    'preserve_suffix': preserve_suffix})
    return out

def default_policy(row: dict) -> str:
    return row.get('routing', 'proxy' if set(row['categories']) & PROXY_CATEGORIES else 'direct')


def published_members(names):
    return {MERGED_SOURCE_TO_OUTPUT.get(name, name) for name in names}


def merge_output_rows(rows: list[dict]) -> list[dict]:
    """Combine filtered inputs after the regional and functional routes are fixed."""
    by_name = {row['name']: row for row in rows}
    if len(by_name) != len(rows):
        raise BuildError('duplicate input rule before subscription merge')
    if 'AI Intl' not in by_name:
        raise BuildError('missing required aggregate: AI Intl')
    # Keep each detail's actions local. AI Intl uses its own routing policy.
    aggregate = dict(by_name['AI Intl'])
    for key in ('exact', 'suffix', 'ip_cidr'):
        aggregate[key] = set(aggregate.get(key, ()))
    result = [aggregate if row['name'] == 'AI Intl' else row
              for row in rows if row['name'] not in MERGED_SOURCE_TO_OUTPUT]
    occupied = {row['output_name'].casefold() for row in result}
    for target, sources in OUTPUT_MERGES.items():
        missing = sorted(set(sources) - by_name.keys())
        if missing:
            raise BuildError(f'{target}: missing merge inputs: {missing}')
        if target.casefold() in occupied:
            raise BuildError(f'{target}: merged output collides with an unrelated rule')
        row = {'name': target, 'output_name': target, 'categories': [MERGE_CATEGORIES[target]],
               'exact': set(), 'suffix': set(), 'ip_cidr': set(), 'merged_from': list(sources)}
        policies = {}
        for source in sources:
            item = by_name[source]
            action = default_policy(item)
            if action not in {'direct', 'proxy'} or item.get('qx_domain_policies'):
                raise BuildError(f'{target}: unsupported routing in {source}')
            for key in ('exact', 'suffix', 'ip_cidr'):
                for value in item.get(key, ()):
                    row[key].add(value)
                    if policies.setdefault(value, action) != action:
                        raise BuildError(f'{target}: conflicting routes for {value}')
        if not policies:
            raise BuildError(f'{target}: merged subscription would be empty')
        # Compaction may hide a more specific route. Never drop a policy change.
        for host in row['exact'] | row['suffix']:
            for parent in ancestors(host):
                if parent in row['suffix'] and policies[host] != policies[parent]:
                    raise BuildError(f'{target}: conflicting routes for {host} and {parent}')
        if set(policies.values()) != {'proxy'}:
            ex, su = compact(row['exact'], row['suffix'])
            row['qx_domain_policies'] = {d: policies[d] for d in ex + su}
            if row['ip_cidr']:
                row['qx_ip_policies'] = {ip: policies[ip] for ip in sorted(row['ip_cidr'])}
            row['routing'] = 'mixed'
        if target in AI_MERGES:
            for key in ('exact', 'suffix', 'ip_cidr'):
                aggregate[key].update(row[key])
        result.append(row)
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-url', default=SOURCE_URL)
    ap.add_argument('--mihomo', default=os.getenv('MIHOMO_BIN', ''))
    ap.add_argument('--sing-box', dest='singbox', default=os.getenv('SING_BOX_BIN', ''))
    ap.add_argument('--no-roundtrip', action='store_true', help='compile without optional binary decompile checks')
    ap.add_argument('--offline', action='store_true', help='reuse the last successful saved source snapshot')
    ap.add_argument('--fetch-only', action='store_true', help='refresh and validate the upstream snapshot, then exit')
    ap.add_argument('--skip-compile', action='store_true', help='tests only; never use in publishing workflow')
    args = ap.parse_args()
    try:
        if args.offline:
            snapshot = CACHE / 'cn-additional-list.txt'
            if not snapshot.exists(): raise BuildError('--offline requested but no source snapshot is saved')
            source_domains, source_stats = parse_source_text(snapshot.read_text('utf-8-sig'))
            metadata_path = CACHE / 'cn-additional-source.json'
            if metadata_path.exists():
                source_stats = json.loads(metadata_path.read_text('utf-8')) | source_stats
            mode = 'cached'
        else:
            source_domains, source_stats, mode = fetch_source(args.source_url)
        from ip_rules import load_china_cidrs
        china_cidrs, china_ip_source = load_china_cidrs(offline=args.offline)
        if args.fetch_only:
            from ip_rules import load_platform_cidrs
            _, sources = load_platform_cidrs(offline=args.offline)
            if not args.offline:
                stale = [r['platform'] for r in sources if r['mode'] not in {'fresh', 'cached'}]
                fallback = [r['platform'] for r in sources if r['mode'] == 'cached']
                if mode != 'fresh' or china_ip_source['mode'] not in {'fresh', 'cached'} or stale:
                    raise BuildError(f'Incomplete refresh: domains={mode}, China IP={china_ip_source["mode"]}, invalid platform source={stale}')
                if china_ip_source['mode'] == 'cached':
                    fallback.append('China IP')
                if fallback:
                    print(f'Accepted verified IP snapshot fallback: {fallback}')
            print(json.dumps({'source_mode': mode, 'source_domains': len(source_domains), 'source': source_stats,
                              'china_ip_source': china_ip_source}, ensure_ascii=False))
            return 0
        supplied_source_domain_count = len(source_domains)
        retained_path = CACHE / 'cn-additional-retained.json'
        retained = json.loads(retained_path.read_text('utf-8')) if retained_path.exists() else {}
        from review import protected_dns
        from business_allow import load as load_business_allow, add_normal_rules, save_report, check_retained
        business_domains, business_metadata = load_business_allow()
        dead_domains = retired_domains(source_domains, protected_dns() | business_domains)
        source_domains.update(retained)
        source_domains.difference_update(dead_domains)
        from catalog_audit import DIRECT, audit, read_scopes
        client_dir = ROOT / 'sing-box'
        previous_direct = read_scopes(client_dir, DIRECT) if (STATE / 'build-manifest.json').exists() else {}
        rows = load_rows()
        by_name = {r['name']: r for r in rows}
        by_name['China-Native']['ip_cidr'] = china_cidrs
        from ip_rules import load_platform_cidrs, attach_platform_cidrs
        platform_cidrs, platform_ip_sources = load_platform_cidrs(offline=args.offline)
        national_reviews = json.loads((STATE / 'registry/china-cidr-additions.json').read_bytes())
        category_ip_counts = attach_platform_cidrs(rows, platform_cidrs, national_reviews=national_reviews['records'])
        china_ip_source['reviewed_gaps'] = by_name['China-Native']['reviewed_gaps']
        from review import decisions_report
        review_report = decisions_report(rows)
        unpublished = [row['id'] for row in review_report['applied'] if row.get('publication_status') != 'published']
        review_report.update({'event':os.getenv('GITHUB_EVENT_NAME','local'), 'run_id':os.getenv('GITHUB_RUN_ID'),
                              'run_attempt':os.getenv('GITHUB_RUN_ATTEMPT'), 'category_ip_counts':category_ip_counts,
                              'unpublished_approvals':unpublished,
                              'publication_check':'failed' if unpublished else 'passed'})
        write_if_changed(STATE/'review-report.json',(json.dumps(review_report,ensure_ascii=False,indent=2)+'\n').encode())
        if unpublished:
            raise BuildError('approved human decisions missing from generated outputs: ' + ', '.join(unpublished))
        for required in ('China-Native', 'Foreign Direct', 'China'):
            if required not in by_name: raise BuildError(f'required aggregate absent from manifest: {required}')
        # Global brand bundles include mainland products. They cannot, by
        # themselves, veto a domestic decision made from a regional source.
        international = [r for r in rows if 'Brand Bundles' not in r['categories'] and set(r['categories']) & PROXY_CATEGORIES]
        intl_exact = {d for r in international for d in r['exact']}
        intl_suffix = {d for r in international for d in r['suffix']}
        protected_ancestors = protected_parents(intl_exact, intl_suffix)
        add_domains, conflicts = set(), []
        foreign_roots = set(by_name['Foreign Direct']['suffix'])
        foreign_exacts = set(by_name['Foreign Direct']['exact'])
        foreign_owned = set()
        from additions import DOMESTIC_OVERSEAS_ROOTS, SHARED_CLOUD_ROOTS
        from service_policy import (MAINLAND_OSS_SUFFIXES, REGIONAL_HOLDS, REVIEWED_DOMESTIC_CLOUD_HOSTS,
                                    STORAGE_ROOTS)
        shared_suffix_roots = SHARED_CLOUD_ROOTS | STORAGE_ROOTS
        domestic_overseas_roots = {root for roots in DOMESTIC_OVERSEAS_ROOTS.values() for root in roots}
        reviewed_domestic_cloud_hosts = REVIEWED_DOMESTIC_CLOUD_HOSTS
        from routing_quality import risk
        from classification_guard import _current_covers
        previous_native = previous_direct.get('China-Native', set())
        for domain in sorted(source_domains):
            # Hold only the reviewed root. Independent children are evaluated normally.
            if domain in REGIONAL_HOLDS:
                conflicts.append({'domain': domain, 'action': 'held_from_China-Native',
                                  'reason': REGIONAL_HOLDS[domain]})
                continue
            if under_domain_roots(domain, domestic_overseas_roots):
                conflicts.append({'domain': domain, 'action': 'held_outside_China-Native',
                                  'reason': 'known overseas service root'})
                continue
            # A reviewed tenant authorizes an exact match only. This feed adds suffixes.
            if under_domain_roots(domain, shared_suffix_roots):
                conflicts.append({'domain': domain, 'action': 'held_from_China-Native',
                                  'reason': 'shared cloud tenant namespace; require an independently reviewed service rule'})
                continue
            if domain in foreign_exacts or any(p in foreign_roots for p in [domain,*ancestors(domain)]):
                foreign_owned.add(domain)
                continue
            hit = None
            for parent in [domain, *ancestors(domain)]:
                if parent in intl_suffix:
                    hit = ('DOMAIN-SUFFIX', parent); break
            if hit is None and domain in intl_exact: hit = ('DOMAIN', domain)
            if hit is None and domain in protected_ancestors: hit = protected_ancestors[domain]
            if hit:
                conflicts.append({'domain': domain, 'protected_rule': hit[1], 'protected_kind': hit[0], 'action': 'held_from_China-Native'})
            elif not _current_covers('suffix', domain, previous_native) and (reason := risk(domain)):
                conflicts.append({'domain': domain, 'reason': reason, 'action': 'held_for_quality_review'})
            else:
                add_domains.add(domain)
        native = by_name['China-Native']
        native_exact, native_suffix = set(native['exact'])-dead_domains, (set(native['suffix']) | add_domains)-dead_domains
        native_exact = {d for d in native_exact if d not in foreign_exacts
                        and not any(p in foreign_roots for p in [d,*ancestors(d)])
                        and not under_domain_roots(d, domestic_overseas_roots)
                        and (not under_domain_roots(d, SHARED_CLOUD_ROOTS)
                             or d in reviewed_domestic_cloud_hosts)}
        native_suffix = {d for d in native_suffix if not any(p in foreign_roots for p in [d,*ancestors(d)])
                        and not under_domain_roots(d, domestic_overseas_roots)
                        and (d in MAINLAND_OSS_SUFFIXES or not under_domain_roots(d, shared_suffix_roots))}
        foreign = by_name['Foreign Direct']
        china_exact = native_exact | (set(foreign['exact'])-dead_domains)
        china_suffix = native_suffix | (set(foreign['suffix'])-dead_domains)
        for row in rows:
            row['exact'] = set(row['exact']) - dead_domains
            row['suffix'] = set(row['suffix']) - dead_domains
        by_name['China-Native'].update(exact=native_exact, suffix=native_suffix)
        by_name['China'].update(exact=china_exact, suffix=china_suffix)
        previous_manifest_path = STATE / 'build-manifest.json'
        previous_manifest = json.loads(previous_manifest_path.read_text('utf-8')) if previous_manifest_path.exists() else {}
        check_retained(business_domains, previous_manifest.get('business_allow', {}))
        business_decisions = add_normal_rules(rows, business_domains)
        from dns_policy import publish as publish_dns, endpoints
        endpoints(rows)
        from blocking import NAMES as BLOCKING_NAMES, prepare_all, render_all
        from network_sources import snapshot, add_routes
        from resolver import Source
        source = Source(CACHE/'v2fly/data')
        ads, trackers, sites, network = snapshot()
        lan_report = add_routes(rows, source, sites, dead_domains)
        network = dict(network, lan=lan_report)
        blocking_rules, blocking_reports = prepare_all(rows, {'Ads': ads, 'Trackers': trackers},
                                                       business_domains=business_domains, source=source)
        rows = merge_output_rows(rows)
        business_report = save_report(business_metadata, {name: info.get('business_exemptions', []) for name, info in blocking_reports.items()}, business_decisions)
        pcdn_report = blocking_reports['pcdn']
        results = []
        compiled_count = {'mrs': 0, 'srs': 0}
        hash_state_path = STATE / 'compiler-input-hashes.json'
        hash_state = json.loads(hash_state_path.read_text('utf-8')) if hash_state_path.exists() else {}
        mihomo = Path(args.mihomo).resolve() if args.mihomo else None
        singbox = Path(args.singbox).resolve() if args.singbox else None
        if not args.skip_compile and (mihomo is None or singbox is None or not mihomo.is_file() or not singbox.is_file()):
            raise BuildError('publishing build needs valid --mihomo and --sing-box compiler paths')
        compiler_sha256 = {'mihomo': binary_sha256(mihomo), 'sing-box': binary_sha256(singbox)}
        from service_policy import NORMAL_SERVICES
        international_hosts = {r['host'] for r in NORMAL_SERVICES if r.get('international')}
        for row in rows:
            name = row['name']; outname = row['output_name']
            # Lifecycle filtering already ran on ordinary rows. It cannot delete
            # required exceptions or turn a previously blocked host into an allow.
            exact, suffix = set(row['exact']), set(row['suffix'])
            if name in {'Business Allow', 'pcdn'}:
                # Business Allow needs each suffix for its per-domain action.
                # PCDN is a maintained blocker source and must retain every
                # declared exact/suffix rule instead of being compacted away.
                # Keep parent/child entries separate in both subscriptions.
                ex, su = sorted(exact), sorted(suffix)
            else:
                ex, su = compact(exact, suffix)
                ex = sorted(set(ex) | (set(row.get('preserve_exact', ())) & exact))
                su = sorted(set(su) | (set(row.get('preserve_suffix', ())) & suffix))
            ip_cidrs = sort_cidrs_ipv4_first(set(row.get('ip_cidr', [])))
            if not ex and not su and not ip_cidrs: continue
            policy = 'direct' if name == 'HomeKit' else 'reject' if name in BLOCKING_NAMES else default_policy(row)
            # A brand file can include overseas products. Only the reviewed
            # exact host gets an override. Regional rules keep their own policy.
            overseas = international_hosts.intersection(ex)
            if name == 'JD' and 'joybuy.com' in su:
                overseas.add('joybuy.com')
            if policy == 'direct' and name not in DIRECT and overseas:
                row['qx_domain_policies'] = {d: 'proxy' if d in overseas else 'direct' for d in ex + su}
            extra = blocking_rules[name].singbox_extra() if name in blocking_rules else None
            safe = safe_name(outname)
            for client, ext in CLIENTS.items():
                target = ROOT / client / (safe + ext)
                if client in {'Mihomo', 'Stash'}:
                    compiler_version = 'mihomo-v1.19.34'
                    digest = digest_rules(set(ex), set(su), compiler_version)
                    saved = hash_state.get(f'{outname}:{client}')
                    cached = (isinstance(saved, dict) and saved.get('input') == digest
                              and saved.get('compiler_sha256') == compiler_sha256['mihomo'] and target.exists()
                              and saved.get('output_sha256') == hashlib.sha256(target.read_bytes()).hexdigest())
                    if args.skip_compile:
                        continue
                    if client == 'Stash':
                        src_mrs = ROOT / 'Mihomo' / (safe + '.mrs')
                        if not src_mrs.exists(): raise BuildError(f'Mihomo compiler output missing for {outname}')
                        write_if_changed(target, src_mrs.read_bytes())
                    elif not cached or not target.exists():
                        compile_mrs(mihomo, outname, ex, su, target, roundtrip=not args.no_roundtrip)
                        compiled_count['mrs'] += 1
                    hash_state[f'{outname}:{client}'] = {'input': digest, 'compiler_sha256': compiler_sha256['mihomo'],
                                                        'output_sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
                    if ip_cidrs:
                        ip_name = safe + '-IP'
                        ip_target = ROOT / client / (ip_name + '.mrs')
                        ip_digest = hashlib.sha256(json.dumps({'format': FORMAT_VERSION, 'compiler': compiler_version, 'ip_cidr': ip_cidrs}, separators=(',', ':'), sort_keys=True).encode()).hexdigest()
                        ip_saved = hash_state.get(f'{outname}-IP:{client}')
                        ip_cached = (isinstance(ip_saved, dict) and ip_saved.get('input') == ip_digest
                                     and ip_saved.get('compiler_sha256') == compiler_sha256['mihomo'] and ip_target.exists()
                                     and ip_saved.get('output_sha256') == hashlib.sha256(ip_target.read_bytes()).hexdigest())
                        if args.skip_compile:
                            continue
                        if client == 'Stash':
                            source_ip = ROOT / 'Mihomo' / (ip_name + '.mrs')
                            if not source_ip.is_file(): raise BuildError(f'Mihomo compiler output missing for {outname} IP rules')
                            write_if_changed(ip_target, source_ip.read_bytes())
                        elif not ip_cached:
                            compile_ip_mrs(mihomo, outname + '-IP', ip_cidrs, ip_target, roundtrip=not args.no_roundtrip)
                            compiled_count['mrs'] += 1
                        hash_state[f'{outname}-IP:{client}'] = {'input': ip_digest, 'compiler_sha256': compiler_sha256['mihomo'],
                                                              'output_sha256': hashlib.sha256(ip_target.read_bytes()).hexdigest()}
                elif client == 'sing-box':
                    source_extra = dict(extra or {})
                    if ip_cidrs: source_extra['ip_cidr'] = ip_cidrs
                    source_json = {'version': 2, 'rules': [{**({'domain': ex} if ex else {}), **({'domain_suffix': su} if su else {}), **source_extra}]}
                    write_if_changed(ROOT / client / (safe + '.json'), (json.dumps(source_json, ensure_ascii=False, indent=2) + '\n').encode())
                    compiler_version = 'sing-box-v1.14.8'
                    digest = digest_rules(set(ex), set(su), compiler_version, source_extra)
                    saved = hash_state.get(f'{outname}:{client}')
                    cached = (isinstance(saved, dict) and saved.get('input') == digest
                              and saved.get('compiler_sha256') == compiler_sha256['sing-box'] and target.exists()
                              and saved.get('output_sha256') == hashlib.sha256(target.read_bytes()).hexdigest())
                    if args.skip_compile:
                        continue
                    if not cached or not target.exists():
                        compile_srs(singbox, outname, ex, su, target, source_extra, roundtrip=not args.no_roundtrip)
                        compiled_count['srs'] += 1
                    hash_state[f'{outname}:{client}'] = {'input': digest, 'compiler_sha256': compiler_sha256['sing-box'],
                                                        'output_sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
                else:
                    write_if_changed(target, render_for_client(client, ex, su, policy, ip_cidrs, ip_no_resolve=name not in {'China', 'China-Native'}, domain_policies=row.get('qx_domain_policies'), ip_policies=row.get('qx_ip_policies')))
            artifacts = {client: [safe + ext] for client, ext in CLIENTS.items()}
            artifacts['sing-box'].append(safe + '.json')
            if extra:
                for client in ('Mihomo', 'Stash'):
                    artifacts[client].append(safe + '.yaml')
            if ip_cidrs:
                for client in ('Mihomo', 'Stash'):
                    artifacts[client].append(safe + '-IP.mrs')
            results.append({'name': outname, 'canonical_name': None if row.get('merged_from') else name,
                            **({'merged_from': row['merged_from']} if 'merged_from' in row else {}),
                            'categories': row['categories'], 'routing': policy,
                            'exact_count': len(ex), 'suffix_count': len(su), 'domain_count': len(ex)+len(su),
                            'ip_cidr_count': len(ip_cidrs),
                            'ip_cidr4_count': sum(ipaddress.ip_network(value).version == 4 for value in ip_cidrs),
                            'ip_cidr6_count': sum(ipaddress.ip_network(value).version == 6 for value in ip_cidrs),
                            'total': len(ex)+len(su)+len(ip_cidrs), 'client_artifacts': artifacts,
                            **({'qx_ip_policies': row['qx_ip_policies']} if row.get('qx_ip_policies') else {}),
                            **({'qx_domain_policies': row['qx_domain_policies']} if row.get('qx_domain_policies') else {})})
        render_all(ROOT, blocking_rules, blocking_reports)
        dns_report = publish_dns(tuple(blocking_rules.values()), mihomo, singbox, args.skip_compile)
        from apns import render as render_apns
        results.extend(render_apns(ROOT, mihomo, singbox, roundtrip=not args.no_roundtrip, skip_compile=args.skip_compile))
        # Audit rendered scopes, after regional merging, lifecycle and block filters.
        coverage = json.loads((STATE / 'brand-coverage.json').read_text('utf-8'))
        scopes = read_scopes(client_dir, [r['name'] for r in results if r.get('canonical_name') or r.get('merged_from')])
        migrations = json.loads((STATE / 'registry/scope-migrations.json').read_bytes())
        preserve_exact = {row['name']: row.get('preserve_exact', ()) for row in rows}
        checks = audit(scopes, coverage['brands'], previous_direct, dead_domains,
                       blocking_rules.values(), migrations, preserve_exact=preserve_exact)
        from service_policy import verify_services
        checks['service_groups'] = verify_services(scopes, results, json.loads((STATE/'all-facts.json').read_bytes()), platform_cidrs['Apple CN'])
        write_if_changed(STATE / 'catalog-audit.json', (json.dumps(checks, ensure_ascii=False, indent=2) + '\n').encode())
        if checks['status'] != 'passed':
            raise BuildError('lost domestic coverage or missing product rules; see .ruleset/catalog-audit.json')
        current_names = {r['name'] for r in results}
        retained_artifacts = {f'{client}/{filename}' for row in results for client, files in row.get('client_artifacts', {}).items() for filename in files}
        for old in previous_manifest.get('rules', []):
            for client, filenames in old.get('client_artifacts', {}).items():
                for filename in filenames:
                    obsolete = ROOT / client / filename
                    if obsolete.is_file() and obsolete.relative_to(ROOT).as_posix() not in retained_artifacts:
                        obsolete.unlink()
            if old['name'] in current_names: continue
            safe = safe_name(old['name'])
            for client, ext in CLIENTS.items():
                for suffix in ([ext, '.json'] if client == 'sing-box' else [ext]):
                    obsolete = ROOT / client / (safe + suffix)
                    if obsolete.is_file() and obsolete.relative_to(ROOT).as_posix() not in retained_artifacts: obsolete.unlink()
                hash_state.pop(f'{old["name"]}:{client}', None)
                hash_state.pop(f'{old["name"]}-IP:{client}', None)
        write_if_changed(hash_state_path, (json.dumps(hash_state, ensure_ascii=False, indent=2) + '\n').encode())
        write_if_changed(ROOT / 'region-conflicts.json', (json.dumps({'source': args.source_url, 'held_count': len(conflicts), 'conflicts': conflicts}, ensure_ascii=False, indent=2) + '\n').encode())
        now = dt.datetime.now(dt.timezone.utc).date().isoformat()
        repo = os.getenv('GITHUB_REPOSITORY', 'elianokk/ruleset')
        build_manifest = {'built_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'repository': repo,
                          'source': source_stats | {'mode': mode}, 'source_valid_domain_count': supplied_source_domain_count,
                          'event': os.getenv('GITHUB_EVENT_NAME','local'), 'github_run_id': os.getenv('GITHUB_RUN_ID'),
                          'github_run_attempt': os.getenv('GITHUB_RUN_ATTEMPT'),
                          'build_base_sha': os.getenv('BUILD_BASE_SHA') or subprocess.check_output(
                              ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                          'compiler_sha256': compiler_sha256,
                          'added_to_China_Native': len(add_domains), 'foreign_direct_preserved_count': len(foreign_owned), 'held_conflict_count': len(conflicts), 'foreign_direct_preserved': sorted(foreign_owned),
                          'pcdn': pcdn_report, 'blocking': blocking_reports, 'network': network, 'dns_policy': dns_report, 'china_ip_source': china_ip_source, 'platform_ip_sources': platform_ip_sources,
                          'category_ip_counts': category_ip_counts, 'business_allow': business_report, 'generated_rule_sets': len(results), 'client_formats': CLIENTS, 'compiled_this_run': compiled_count, 'retained_source_removed_domains': len(set(retained)-dead_domains),
                          'inventory_sha256': inventory_fingerprint(results),
                          'life_cycle_policy': {'managed_by_fastoo': supplied_source_domain_count, 'failure_days': 10, 'additional_observations_days': [3,6,9], 'timezone': 'Asia/Singapore', 'probe': 'two healthy independent DNS resolvers agree on NXDOMAIN; no ICMP ping'},
                          'rules': results}
        from policy_guard import validate
        validate(build_manifest, previous_manifest)
        from docs import generate
        generate(build_manifest)
        # Documentation adds headers to text subscriptions. Hash the final bytes.
        build_manifest['client_artifacts_sha256'] = artifact_inventory_fingerprint(retained_artifacts)
        write_if_changed(STATE / 'build-manifest.json', (json.dumps(build_manifest, ensure_ascii=False, indent=2) + '\n').encode())
        print(json.dumps({'source_mode': mode, 'source_domains': len(source_domains), 'added_to_China_Native': len(add_domains), 'foreign_direct_preserved_count': len(foreign_owned),
                          'held_for_conflict': len(conflicts), 'rule_sets': len(results), 'repository': repo, 'compiled_this_run': compiled_count}, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(f'BUILD FAILED: {exc}', file=sys.stderr)
        return 1

if __name__ == '__main__':
    raise SystemExit(main())




