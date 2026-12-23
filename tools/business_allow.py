from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from build import BuildError, PROXY_CATEGORIES, RULE_DOMAIN_RE, STATE, write_if_changed, ancestors

from block_sources import NAMES, GEMINI_REQUIRED_HOSTS, REQUIRED_SUFFIXES

NAME = 'Business Allow'


def load(path: Path | None = None) -> tuple[set[str], dict]:
    path = path or STATE / 'cache' / 'agh-rules-cn' / 'user_rules.yaml'
    raw = path.read_bytes()
    domains = set()
    for number, line in enumerate(raw.decode('utf-8-sig').splitlines(), 1):
        value = line.strip()
        if value.startswith('- '):
            value = value[2:].strip().strip('"\'')
        if not value or value.startswith(('#', '!')):
            continue
        if not value.startswith('@@||') or '^' not in value:
            raise BuildError(f'{path.name}:{number}: unsupported business exception; refusing to silently skip it')
        domain, modifiers = value[4:].split('^', 1)
        domain = domain.lower().rstrip('.')
        if '.' not in domain or not RULE_DOMAIN_RE.fullmatch(domain) or modifiers not in ('', '$important'):
            raise BuildError(f'{path.name}:{number}: invalid business exception')
        domains.add(domain)
    if not domains:
        raise BuildError('Business exception source is empty; refusing to remove the protection layer')
    return domains, {'source': 'DMaiGit/agh-rules-cn/user_rules.yaml',
                     'source_sha256': hashlib.sha256(raw).hexdigest(),
                     'domains': sorted(domains), 'count': len(domains)}


def protected_domains(domains):
    return set(domains) | REQUIRED_SUFFIXES


def service_evidence(url):
    parsed = urlsplit(url)
    return (parsed.scheme == 'https' and parsed.username is None and parsed.password is None
            and '.' in (parsed.hostname or '') and RULE_DOMAIN_RE.fullmatch(parsed.hostname) is not None)


def normal_services():
    records = json.loads((STATE / 'registry/normal-services.json').read_bytes())
    seen = set()
    for row in records:
        host = row['host']
        key = (host, row.get('keyword'))
        targets = row.get('targets', [])
        if (not RULE_DOMAIN_RE.fullmatch(host) or '.' not in host or key in seen
                or not service_evidence(row['evidence']) or not row['reason'].strip()
                or bool(targets) == bool(row.get('keyword'))
                or (targets and (not row.get('ids') or len(set(targets)) != len(targets)
                                 or not all(re.fullmatch(r'[^/\\]+\.list:[1-9][0-9]*', ref) for ref in row['ids'])))
                or (not targets and (row['keyword'] not in host or row['source_line'] < 1
                                     or not re.fullmatch('[0-9a-f]{40}', row['source_commit'])))):
            raise BuildError(f'Invalid normal service evidence: {row}')
        seen.add(key)
    return records


def verified_service_hosts():
    """Protect only reviewed hostnames. A brand or geographic tag is insufficient."""
    from dns_policy import DOT
    from review import protected_dns
    approved = {'reviewed-service', 'audited-official-host', 'audited-service-host'}

    def verified(host, meta):
        source = meta['source']
        url = meta.get('url') or ''
        if source == 'manual-review':
            return any(service_evidence(u) and urlsplit(u).hostname not in {'github.com', 'raw.githubusercontent.com'}
                       for u in meta.get('evidence', []))
        if source == 'external-approved':
            # An external collection URL by itself proves only list membership.
            return (service_evidence(url) and bool(meta.get('decision')) and
                    (meta.get('repository') in {None, 'official-platform'} or urlsplit(url).hostname == host))
        return source in approved and service_evidence(url)

    facts = json.loads((STATE / 'all-facts.json').read_bytes())
    hosts = {host for rows in facts.values() for kind, host, meta in rows
             if kind == 'exact' and verified(host, meta)}
    hosts.update(row['host'] for row in normal_services())
    return hosts | DOT | protected_dns() | GEMINI_REQUIRED_HOSTS


def check_retained(domains, previous):
    missing = set(previous.get('domains', [])) - domains
    if missing:
        raise BuildError('Review removed user_rules.yaml exceptions before publishing: ' + ', '.join(sorted(missing)))


def add_normal_rules(rows, domains):
    if any(row['name'] == NAME for row in rows):
        raise BuildError(f'Reserved generated rule name already exists: {NAME}')
    decisions = {}
    for domain in sorted(domains):
        matches = []
        for row in rows:
            if row['name'] in NAMES:
                continue
            policy = row.get('routing', 'proxy' if set(row['categories']) & PROXY_CATEGORIES else 'direct')
            roots = row['suffix'].intersection([domain, *ancestors(domain)])
            if domain in row['exact']:
                roots.add(domain)
            for root in roots:
                matches.append((len(root.split('.')), policy, row['name']))
        if matches:
            specificity = max(item[0] for item in matches)
            best = [item for item in matches if item[0] == specificity]
            policies = {item[1] for item in best}
            if len(policies) != 1:
                raise BuildError(f'Conflicting ordinary routing for business domain: {domain}')
            decisions[domain] = {'policy': policies.pop(), 'basis': 'ordinary_rule',
                                 'matched_rulesets': sorted({item[2] for item in best})}
        else:
            # A mixed collection uses the previously agreed proxy fallback. It
            # is not evidence of platform ownership or business territory.
            decisions[domain] = {'policy': 'proxy', 'basis': 'mixed_collection_fallback',
                                 'matched_rulesets': []}
    rows.append({'name': NAME, 'output_name': NAME, 'categories': ['Business services'],
                 'routing': 'mixed', 'exact': set(), 'suffix': set(domains),
                 'qx_domain_policies': {domain: item['policy'] for domain, item in decisions.items()}})
    return decisions


def fixed_suffix(kind, value):
    if kind == 'DOMAIN-WILDCARD':
        tail = re.split(r'[*?]', value)[-1].partition('.')[2]
        return tail if tail and '.' in tail else None
    if kind != 'DOMAIN-REGEX' or not value.endswith('$'):
        return None
    # Only an anchored expression with no top-level alternative has one common
    # terminal suffix. Unknown forms are deliberately not treated as disjoint.
    depth, escaped, in_class = 0, False, False
    for char in value:
        if escaped:
            escaped = False
            continue
        if char == '\\':
            escaped = True
        elif char == '[':
            in_class = True
        elif char == ']':
            in_class = False
        elif not in_class:
            if char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
            elif char == '|' and depth == 0:
                return None
    match = re.search(r'([a-z0-9-]+(?:\\\.[a-z0-9-]+)+)\$$', value, re.I)
    return match.group(1).replace('\\.', '.').lstrip('.').lower() if match else None


def exclude_from_blocking(rules, domains, *, strict=False, exact_hosts=()):
    from pcdn import wildcard_regex
    removed = []
    # Exact service evidence protects only that destination. In particular,
    # a valid portal must not exempt independent tracking or P2P children.
    exact_hits = {}
    for host in exact_hosts:
        for candidate in [host, *ancestors(host)]:
            if candidate in rules.values['DOMAIN-SUFFIX']:
                exact_hits.setdefault(('DOMAIN-SUFFIX', candidate), set()).add(host)
        if host in rules.values['DOMAIN']:
            exact_hits.setdefault(('DOMAIN', host), set()).add(host)
        for key in rules.values['DOMAIN-KEYWORD']:
            if key in host:
                exact_hits.setdefault(('DOMAIN-KEYWORD', key), set()).add(host)
        for kind, value, pattern in rules.patterns:
            if pattern.search(host):
                exact_hits.setdefault((kind, value), set()).add(host)
    for kind, values in rules.values.items():
        for value in sorted(values):
            if kind == 'DOMAIN':
                conflicts = [d for d in domains if value == d or value.endswith('.' + d)]
            elif kind == 'DOMAIN-SUFFIX':
                conflicts = [d for d in domains if value == d or value.endswith('.' + d) or d.endswith('.' + value)]
            elif kind == 'DOMAIN-KEYWORD':
                # A keyword cannot conflict merely because an allowed domain exists.
                conflicts = [d for d in domains if value in d]
            else:
                pattern = re.compile(wildcard_regex(value) if kind == 'DOMAIN-WILDCARD' else value)
                tail = fixed_suffix(kind, value)
                conflicts = [d for d in domains if pattern.search(d) or (tail and
                             (tail == d or tail.endswith('.' + d) or (strict and d.endswith('.' + tail))))]
            # Any keyword or open-ended regex may match an arbitrary child of
            # an allowed suffix. Such expressions are not portable exceptions.
            if strict and (kind == 'DOMAIN-KEYWORD' or (kind in {'DOMAIN-WILDCARD', 'DOMAIN-REGEX'} and not tail)):
                conflicts = sorted(domains)
            conflicts.extend(exact_hits.get((kind, value), ()))
            if conflicts:
                removed.append({'kind': kind, 'value': value,
                                'protected_domains': sorted(set(conflicts)),
                                'reason': 'service protection takes precedence over this blocker'})
        values.difference_update(r['value'] for r in removed if r['kind'] == kind)
    removed_keys = {(row['kind'], row['value']) for row in removed}
    rules.patterns = [item for item in rules.patterns if (item[0], item[1]) not in removed_keys]
    rules.matches.cache_clear()
    return removed


def save_report(metadata, exclusions, decisions):
    report = metadata | {'routing_ruleset': NAME, 'quantumult_x_action': 'per-domain',
                         'routing_decisions': decisions, 'unclassified_fallback': 'proxy (mixed collection; not ownership evidence)',
                         'not_a_direct_override': True, 'requires_allow_for_ads': False,
                         'excluded_from_blocking': exclusions}
    write_if_changed(STATE / 'business-allow-report.json',
                     (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    return report
