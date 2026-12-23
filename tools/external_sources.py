from __future__ import annotations

"""Adapters for supplementary upstreams that must not silently replace V2Fly facts."""

import hashlib
import ipaddress
import io
import json
import re
import tarfile
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable

try:
    import yaml
except ImportError:  # pragma: no cover - CI installs PyYAML from requirements.txt
    yaml = None

from build import CANON, CACHE, ROOT, STATE, RULE_DOMAIN_RE, write_if_changed

AGH_REPOSITORY = 'DMaiGit/agh-rules-cn'
AI_REPOSITORY = 'zfdang/clash-ruleset-ai-providers'
AGH_FILES = ('rules.txt', 'user_rules.yaml', 'watchlist.txt', 'business_allow.yaml', 'gen-own-ruleset.py')
AI_FILES = ('AIProviders.yaml', 'OpenAI.yaml', 'Anthropic.yaml', 'Antigravity.yaml', 'scripts/build.py', 'README.md')
AI_OUTPUT_NAMES = {'OpenAI': 'OpenAI', 'Anthropic': 'Anthropic', 'Antigravity': 'Google AI'}
AI_RULE_KINDS = {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'DOMAIN-REGEX', 'IP-CIDR', 'IP-CIDR6', 'IP-ASN'}
AI_IP_RULE_KINDS = {'IP-CIDR', 'IP-CIDR6', 'IP-ASN'}


def _safe_member_path(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError(f'unsafe archive member: {name}')
    return path


def extract_named_files(archive: bytes, names: Iterable[str]) -> dict[str, bytes]:
    """Extract only named regular files from a GitHub tarball safely."""
    wanted = set(names)
    found: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as tar:
        for member in tar.getmembers():
            path = _safe_member_path(member.name)
            if not member.isfile() or not path.parts:
                continue
            short = path.parts[-1] if len(path.parts) == 1 else '/'.join(path.parts[1:])
            if short not in wanted:
                continue
            stream = tar.extractfile(member)
            if stream is not None:
                found[short] = stream.read()
    missing = sorted(wanted - set(found))
    if missing:
        raise ValueError(f'upstream archive is missing expected files: {missing}')
    return found


def _commit(fetch: Callable[[str, int], bytes], repository: str, branch: str) -> str:
    data = json.loads(fetch(f'https://api.github.com/repos/{repository}/commits/{branch}', 2_000_000))
    sha = data.get('sha')
    if not isinstance(sha, str) or not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError(f'invalid commit response for {repository}@{branch}')
    return sha


def _snapshot(fetch: Callable[[str, int], bytes], repository: str, branch: str,
              cache_dir: Path, files: Iterable[str]) -> tuple[dict, dict[str, bytes]]:
    lock_path = STATE / 'registry' / (('agh-lock.json' if repository == AGH_REPOSITORY else 'ai-providers-lock.json'))
    previous = json.loads(lock_path.read_text('utf-8')) if lock_path.exists() else {}
    commit = _commit(fetch, repository, branch)
    present = {name: (cache_dir / name).read_bytes() for name in files if (cache_dir / name).is_file()}
    changed = commit != previous.get('commit') or set(present) != set(files)
    archive_sha = previous.get('archive_sha256')
    extracted = present
    if changed:
        archive = fetch(f'https://codeload.github.com/{repository}/tar.gz/{commit}', 80_000_000)
        extracted = extract_named_files(archive, files)
        cache_dir.mkdir(parents=True, exist_ok=True)
        for name, content in extracted.items():
            write_if_changed(cache_dir / name, content)
        write_if_changed(cache_dir / 'source.tar.gz', archive)
        archive_sha = hashlib.sha256(archive).hexdigest()
    lock = {
        'repository': repository,
        'branch': branch,
        'commit': commit,
        'archive_sha256': archive_sha,
        'role': 'discovery-and-difference-audit',
        'lineage_group': 'agh_rules_cn_editorial' if repository == AGH_REPOSITORY else 'zfdang_ai_providers_editorial',
        'traceable': True,
        'independent_confirmation': False,
    }
    write_if_changed(lock_path, (json.dumps(lock, ensure_ascii=False, indent=2) + '\n').encode())
    return {'mode': 'fresh' if changed else 'cached', 'changed': changed, **lock}, extracted


def _agh_domain(rule: str) -> str | None:
    line = rule.strip()
    if line.startswith('- '):
        line = line[2:].strip()
    line = line.strip('\"\'')
    match = re.match(r'^(?:@@)?\|\|([^\^$]+)\^', line)
    return match.group(1).lower().rstrip('.') if match else None


def parse_agh_rules(text: str) -> list[dict]:
    """Parse generated AGH rules while preserving the generator's section labels."""
    rows = []
    section = None
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if line.startswith('! ---') and line.endswith('---'):
            section = line[6:-4].strip()
            continue
        domain = _agh_domain(line)
        if domain:
            normalized = line[2:].strip() if line.startswith('- ') else line
            normalized = normalized.strip('"\'')
            rows.append({'line': line_no, 'rule': normalized, 'domain': domain, 'section': section})
    return rows


def parse_business_allow(text: str) -> list[dict]:
    """Parse the source's policy-bearing business exceptions for audit only."""
    rows = []
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip().strip('"\'')
        if line.startswith('- '):
            line = line[2:].strip().strip('"\'')
        if not line or line.startswith('#') or line.startswith('version:') or line.startswith('rules:'):
            continue
        bits = [part.strip() for part in line.split(',')]
        if len(bits) >= 3 and bits[0] in {'DOMAIN', 'DOMAIN-SUFFIX'}:
            rows.append({'line': line_no, 'kind': bits[0], 'domain': bits[1].lower().rstrip('.'),
                         'policy': ','.join(bits[2:]), 'raw': line})
    return rows



def _parse_yaml_rules(text: str) -> list[dict]:
    if yaml is None:
        raise RuntimeError('PyYAML is required to parse AI provider snapshots')
    document = yaml.safe_load(text) or {}
    payload = document.get('payload') or []
    if not isinstance(payload, list):
        raise ValueError('AI provider payload must be a list')
    rows = []
    for index, raw in enumerate(payload, 1):
        if not isinstance(raw, str):
            raise ValueError(f'AI provider rule {index} is not a string')
        kind, separator, remainder = raw.partition(',')
        if not separator:
            raise ValueError(f'AI provider rule {index} has no value: {raw}')
        if kind in {'IP-CIDR', 'IP-CIDR6', 'IP-ASN'}:
            bits = [part.strip() for part in remainder.split(',')]
            value, options = bits[0], bits[1:]
            if kind == 'IP-ASN':
                if not value.isdigit():
                    raise ValueError(f'invalid IP-ASN rule at payload item {index}: {raw}')
            else:
                network = ipaddress.ip_network(value, strict=False)
                expected = 4 if kind == 'IP-CIDR' else 6
                if network.version != expected:
                    raise ValueError(f'address family mismatch at payload item {index}: {raw}')
                value = network.with_prefixlen
        else:
            value, options = remainder.strip(), []
            if kind in {'DOMAIN', 'DOMAIN-SUFFIX'}:
                value = value.lower().rstrip('.')
                if not RULE_DOMAIN_RE.fullmatch(value):
                    raise ValueError(f'invalid domain rule at payload item {index}: {raw}')
            elif kind == 'DOMAIN-KEYWORD':
                value = value.lower()
                if not value or any(char.isspace() for char in value):
                    raise ValueError(f'invalid domain-keyword rule at payload item {index}: {raw}')
            elif kind == 'DOMAIN-REGEX':
                if not value:
                    raise ValueError(f'empty domain-regex rule at payload item {index}: {raw}')
            else:
                # Retain new upstream match types for audit instead of silently
                # classifying them as IPs or failing the whole rule build.
                value = value.strip()
        rows.append({'payload_index': index, 'raw': raw, 'kind': kind, 'value': value,
                     'options': options, 'supported': kind in AI_RULE_KINDS})
    return rows


def parse_ai_provider_files(files: dict[str, bytes]) -> dict[str, list[dict]]:
    return {name[:-5]: _parse_yaml_rules(data.decode('utf-8'))
            for name, data in files.items() if name.endswith('.yaml') and name != 'AIProviders.yaml'}


def _canonical_values(path: Path) -> tuple[set[str], set[str]]:
    exact, suffix = set(), set()
    if not path.is_file():
        return exact, suffix
    for raw in path.read_text('utf-8-sig').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        kind, value = line.split(',', 1)
        if kind == 'DOMAIN':
            exact.add(value.lower().rstrip('.'))
        elif kind == 'DOMAIN-SUFFIX':
            suffix.add(value.lower().rstrip('.'))
    return exact, suffix


def _covered_domain(kind: str, value: str, exact: set[str], suffix: set[str]) -> bool:
    if kind == 'DOMAIN':
        return value in exact or any(value == s or value.endswith('.' + s) for s in suffix)
    if kind == 'DOMAIN-SUFFIX':
        return any(value == s or value.endswith('.' + s) for s in suffix)
    return False


def _partition_ai_rows(rows: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    domains = [row for row in rows if row['kind'] in {'DOMAIN', 'DOMAIN-SUFFIX'}]
    ips = [row for row in rows if row['kind'] in AI_IP_RULE_KINDS]
    other = [row for row in rows if row['kind'] not in {'DOMAIN', 'DOMAIN-SUFFIX'} | AI_IP_RULE_KINDS]
    return domains, ips, other


def _approved_keys() -> set[tuple[str, str, str]]:
    path = STATE / 'registry' / 'external-approved.json'
    data = json.loads(path.read_text('utf-8')) if path.is_file() else []
    keys = {(row['name'], row['kind'], row['value'].lower().rstrip('.')) for row in data}
    from review import approved_domain_keys
    keys.update(approved_domain_keys())
    return keys


def sync_agh(fetch: Callable[[str, int], bytes]) -> tuple[dict, dict]:
    cache_dir = CACHE / 'agh-rules-cn'
    from business_allow import load as load_allow, check_retained
    allow_path = cache_dir / 'user_rules.yaml'
    previous_allow = load_allow(allow_path)[1] if allow_path.is_file() else {}
    lock, files = _snapshot(fetch, AGH_REPOSITORY, 'main', cache_dir, AGH_FILES)
    required, _ = load_allow(cache_dir / 'user_rules.yaml')
    check_retained(required, previous_allow)
    previous_build = STATE / 'build-manifest.json'
    if previous_build.exists():
        check_retained(required, json.loads(previous_build.read_text('utf-8')).get('business_allow', {}))
    rows = parse_agh_rules(files['rules.txt'].decode('utf-8'))
    watch = parse_agh_rules(files['watchlist.txt'].decode('utf-8'))
    allow = parse_agh_rules(files['user_rules.yaml'].decode('utf-8'))
    business_allow = parse_business_allow(files['business_allow.yaml'].decode('utf-8'))
    block_domains = {row['domain'] for row in rows}
    watch_domains = {row['domain'] for row in watch}
    allow_domains = {row['domain'] for row in allow}
    if not block_domains or not watch_domains or not allow_domains:
        raise ValueError('AGH snapshot is unexpectedly empty; refusing to publish a misleading diff')
    previous_path = STATE / 'agh-diff.json'
    previous = json.loads(previous_path.read_text('utf-8')) if previous_path.exists() else {}
    old_block = set(previous.get('block_domains', []))
    old_watch = set(previous.get('watch_domains', []))
    report = {
        **lock,
        'role': 'user_rules protect services from blockers and supply optional Business Allow; reviewed force-block hosts; business_allow is audit only',
        'block_count': len(block_domains),
        'watch_count': len(watch_domains),
        'allow_count': len(allow_domains),
        'business_allow_count': len(business_allow),
        'business_allow_rules': business_allow,
        'block_domains': sorted(block_domains),
        'watch_domains': sorted(watch_domains),
        'allow_domains': sorted(allow_domains),
        'new_block_domains': sorted(block_domains - old_block),
        'removed_block_domains': sorted(old_block - block_domains),
        'new_watch_domains': sorted(watch_domains - old_watch),
        'sections': sorted({row['section'] for row in rows if row['section']}),
        'classification': 'purpose-filtered force-block endpoints; watchlist excluded',
    }
    write_if_changed(previous_path, (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    return report, lock


def sync_ai(fetch: Callable[[str, int], bytes]) -> tuple[dict, dict]:
    from review import status_for
    cache_dir = CACHE / 'ai-providers'
    lock, files = _snapshot(fetch, AI_REPOSITORY, 'main', cache_dir, AI_FILES)
    providers = parse_ai_provider_files(files)
    approved = _approved_keys()
    report = {**lock, 'providers': {}}
    ip_candidates = []
    for provider, rows in providers.items():
        output_name = AI_OUTPUT_NAMES.get(provider)
        if output_name is None:
            report['providers'][provider] = {
                'output_name': None,
                'upstream_records': len(rows),
                'domain_records': sum(row['kind'] in {'DOMAIN', 'DOMAIN-SUFFIX'} for row in rows),
                'ip_records': sum(row['kind'] in AI_IP_RULE_KINDS for row in rows),
                'other_records': sum(row['kind'] not in {'DOMAIN', 'DOMAIN-SUFFIX'} and not row['kind'] in AI_IP_RULE_KINDS for row in rows),
                'missing_domain_records': sum(row['kind'] in {'DOMAIN', 'DOMAIN-SUFFIX'} for row in rows),
                'approved_domain_records': 0,
                'candidate_domain_records': sum(row['kind'] in {'DOMAIN', 'DOMAIN-SUFFIX'} for row in rows),
                'missing_domains': [{**row, 'status': 'candidate; unknown provider file'} for row in rows
                                    if row['kind'] in {'DOMAIN', 'DOMAIN-SUFFIX'}],
                'other_rules': [row for row in rows if row['kind'] not in {'DOMAIN', 'DOMAIN-SUFFIX'} | AI_IP_RULE_KINDS],
                'status': 'candidate-only; provider file requires mapping before publication',
            }
            for row in rows:
                if row['kind'] in AI_IP_RULE_KINDS:
                    ip_candidates.append({'provider': provider, 'output_name': None, **row,
                                          'status': 'candidate-only; unknown provider file'})
            continue
        canonical = CANON / (output_name + '.canonical.txt')
        exact, suffix = _canonical_values(canonical)
        domain_rows, ip_rows, other_rows = _partition_ai_rows(rows)
        missing = []
        for row in domain_rows:
            if not _covered_domain(row['kind'], row['value'], exact, suffix):
                match = 'suffix' if row['kind'] == 'DOMAIN-SUFFIX' else 'exact'
                key = (output_name, match, row['value'])
                decision = status_for('domain', match, output_name, row['value'])
                status = 'approved' if key in approved or decision == 'approve' else (
                    decision if decision in {'defer', 'reject'} else 'candidate')
                missing.append({**row, 'status': status, 'output_name': output_name})
        for row in ip_rows:
            ip_match = 'asn' if 'ASN' in row['kind'] else 'cidr'
            ip_candidates.append({'provider': provider, 'output_name': output_name, **row,
                                  'status': status_for('ip', ip_match, output_name, row['value'])})
        report['providers'][provider] = {
            'output_name': output_name,
            'upstream_records': len(rows),
            'domain_records': len(domain_rows),
            'ip_records': len(ip_rows),
            'other_records': len(other_rows),
            'other_rules': other_rows,
            'missing_domain_records': len(missing),
            'approved_domain_records': sum(x['status'] == 'approved' for x in missing),
            'candidate_domain_records': sum(x['status'] == 'candidate' for x in missing),
            'deferred_domain_records': sum(x['status'] == 'defer' for x in missing),
            'rejected_domain_records': sum(x['status'] == 'reject' for x in missing),
            'missing_domains': missing,
        }
    report['ip_candidate_count'] = len(ip_candidates)
    report['ip_candidate_status_counts'] = {
        'candidate': sum(row['status'] == 'candidate' or row['status'].startswith('candidate-only') for row in ip_candidates),
        'approved': sum(row['status'] == 'approve' for row in ip_candidates),
        'deferred': sum(row['status'] == 'defer' for row in ip_candidates),
        'rejected': sum(row['status'] == 'reject' for row in ip_candidates),
    }
    report['ip_candidate_file'] = '.ruleset/ai-ip-candidates.json'
    write_if_changed(STATE / 'ai-providers-diff.json', (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    write_if_changed(STATE / 'ai-ip-candidates.json', (json.dumps({
        'repository': AI_REPOSITORY, 'commit': lock['commit'], 'role': 'audit-only',
        'note': 'IP-CIDR, IP-CIDR6 and IP-ASN are retained for review and are not merged into domain rules.',
        'rules': ip_candidates,
    }, ensure_ascii=False, indent=2) + '\n').encode())
    return report, lock
