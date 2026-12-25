"""Validated human decisions shared by domain and IP builds."""
from __future__ import annotations
import datetime as dt
import ipaddress
import json
from pathlib import Path
from urllib.parse import urlsplit

from block_sources import NAMES as BLOCKING_NAMES

STATE = Path(__file__).resolve().parents[1] / '.ruleset'
INTL = {'AI Intl', 'Games Intl', 'News Intl', 'Media Intl', 'Social Intl', 'Payments Intl', 'Crypto', 'Banks'}
CATEGORIES = INTL | {'China-Native', 'Foreign Direct'}
BLOCKED_NAMES = CATEGORIES | {'China', 'Business Allow', *BLOCKING_NAMES}
WINDOWS_RESERVED = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}


def valid_evidence_url(url, *, https_only=False):
    if not isinstance(url, str) or any(c.isspace() for c in url):
        return False
    try:
        parsed = urlsplit(url)
        # Reading the port also validates its syntax and range.
        if parsed.port == 0 or parsed.username is not None or not parsed.hostname:
            return False
    except ValueError:
        return False
    return parsed.scheme == 'https' or (not https_only and parsed.scheme == 'http')


def load(path=None):
    path = Path(path) if path else STATE / 'registry' / 'review-decisions.json'
    if not path.exists():
        return []
    obj = json.loads(path.read_text('utf-8-sig'))
    if not isinstance(obj, dict) or obj.get('version') != 1 or not isinstance(obj.get('decisions'), list):
        raise ValueError('review-decisions.json must have version=1 and a decisions array')
    ids, keys, result = set(), set(), []
    for raw in obj['decisions']:
        if not isinstance(raw, dict):
            raise ValueError('Each review decision must be an object')
        row = dict(raw)
        ident, kind, action = row.get('id'), row.get('kind'), row.get('action')
        if not isinstance(ident, str) or not ident or ident in ids:
            raise ValueError(f'Missing or duplicate review id: {ident!r}')
        if kind not in {'domain', 'ip'} or action not in {'approve', 'defer', 'reject'}:
            raise ValueError(f'{ident}: kind must be domain/ip; action must be approve/defer/reject')
        value, match = row.get('value'), row.get('match')
        if not isinstance(value, str) or not value:
            raise ValueError(f'{ident}: missing value')
        if kind == 'domain':
            from build import RULE_DOMAIN_RE
            if match not in {'exact', 'suffix'} or not RULE_DOMAIN_RE.fullmatch(value) or value != value.lower().rstrip('.'):
                raise ValueError(f'{ident}: use a lowercase domain and explicit exact/suffix match')
        elif match == 'cidr':
            try:
                network = ipaddress.ip_network(value, strict=True)
            except ValueError as exc:
                raise ValueError(f'{ident}: CIDR must be canonical') from exc
            from ip_rules import public_destination
            if action == 'approve' and not public_destination(network):
                raise ValueError(f'{ident}: only public, bounded destination CIDRs may be approved')
            row['value'] = network.with_prefixlen
        elif match == 'asn' and value.isdecimal() and int(value) > 0:
            if action == 'approve':
                raise ValueError(f'{ident}: an ASN is not a platform destination list; approve traceable CIDRs instead')
        else:
            raise ValueError(f'{ident}: IP decisions need a canonical CIDR or a deferred/rejected ASN number')
        key = (kind, match, row['value'])
        if key in keys:
            raise ValueError(f'{ident}: conflicting duplicate decision for {key}')
        if not isinstance(row.get('reason'), str) or not row['reason'].strip():
            raise ValueError(f'{ident}: reason is required')
        try:
            dt.date.fromisoformat(row.get('reviewed_at', ''))
        except (TypeError, ValueError) as exc:
            raise ValueError(f'{ident}: reviewed_at must be YYYY-MM-DD') from exc
        if action == 'approve':
            name = row.get('name', '')
            if (not isinstance(name, str) or not name or name != name.strip() or len(name) > 100
                    or any(c in name for c in '/\\<>:\"|?*\r\n') or name in {'.', '..'}
                    or name.rstrip('. ') != name or name.split('.')[0].upper() in WINDOWS_RESERVED):
                raise ValueError(f'{ident}: unsafe platform ruleset name')
            if row.get('category') not in CATEGORIES or name in BLOCKED_NAMES:
                raise ValueError(f'{ident}: choose a platform name and a supported category')
            if row.get('scope') not in (None, 'mainland', 'global') or (
                    row.get('scope') == 'global' and row.get('category') != 'Foreign Direct'):
                raise ValueError(f'{ident}: global direct scope is only valid in Foreign Direct')
            evidence = row.get('evidence')
            if not isinstance(evidence, list) or not evidence or not all(map(valid_evidence_url, evidence)):
                raise ValueError(f'{ident}: approval requires traceable evidence URLs')
            if kind == 'ip' and row.get('purpose') != 'service-destination':
                raise ValueError(f'{ident}: IP approval requires purpose=service-destination')
        ids.add(ident)
        keys.add(key)
        result.append(row)
    return result


def status_for(kind, match, name, value, decisions=None):
    for row in (load() if decisions is None else decisions):
        if (row['kind'], row['match'], row['value']) == (kind, match, value) and row.get('name') == name:
            return row['action']
    return 'candidate'


def approved_domain_keys(decisions=None):
    return {(row['name'], row['match'], row['value']) for row in (load() if decisions is None else decisions)
            if row['kind'] == 'domain' and row['action'] == 'approve'}


def apply_domains(facts, categories, decisions=None):
    decisions = load() if decisions is None else decisions
    for row in decisions:
        if row['action'] != 'approve' or row['kind'] != 'domain':
            continue
        name, category = row['name'], row['category']
        value = (row['match'], row['value'], {'source':'manual-review', 'decision_id':row['id'],
                 'reviewed_at':row['reviewed_at'], 'evidence':row['evidence'], 'decision':row['reason'],
                 'scope':row.get('scope', 'mainland')})
        if category == 'China-Native':
            opposite = INTL | {'Foreign Direct'}
        elif category == 'Foreign Direct':
            opposite = INTL | {'China-Native'}
        else:
            opposite = {'China-Native', 'Foreign Direct'}
        def overlaps(existing):
            ek, ev = existing[:2]
            if ek == 'exact' and value[0] == 'exact': return ev == value[1]
            if ek == 'suffix' and value[0] == 'exact': return value[1] == ev or value[1].endswith('.' + ev)
            if ek == 'exact' and value[0] == 'suffix': return ev == value[1] or ev.endswith('.' + value[1])
            return ev == value[1] or ev.endswith('.' + value[1]) or value[1].endswith('.' + ev)
        for other in opposite:
            if any(overlaps(existing) for existing in facts.get(other, [])):
                raise ValueError(f"{row['id']}: existing opposite-region rule overlaps {row['value']}; review a narrower endpoint instead")
        existing_routes = categories.get(name, set()) & CATEGORIES
        if existing_routes and category not in existing_routes:
            raise ValueError(f"{row['id']}: platform {name} already has a different route category")
        for target in _decision_targets(row):
            facts.setdefault(target, []).append(value)
            categories.setdefault(target, set()).add(category)


def apply_ips(rows, decisions=None):
    decisions = load() if decisions is None else decisions
    by_name = {row['name']: row for row in rows}
    for item in decisions:
        if item['action'] != 'approve' or item['kind'] != 'ip':
            continue
        name, category = item['name'], item['category']
        for target in _decision_targets(item):
            row = by_name.get(target)
            if row is None:
                row = {'name':target, 'output_name':target, 'categories':[category], 'exact':set(), 'suffix':set()}
                rows.append(row)
                by_name[target] = row
            existing = set(row['categories']) & CATEGORIES
            if existing and category not in existing and target == name:
                raise ValueError(f"{item['id']}: IP category conflicts with existing platform {name}")
            row['ip_cidr'] = set(row.get('ip_cidr', [])) | {item['value']}


def protected_dns():
    return {row['value'] for row in load() if row['kind'] == 'domain' and row['action'] == 'approve'
            and row.get('purpose') == 'dns'}


def _decision_targets(decision):
    targets = [decision['name'], decision['category']]
    if decision['category'] in {'China-Native', 'Foreign Direct'}:
        targets.append('China')
    return targets


def _domain_is_covered(target, decision):
    value = decision['value']
    if decision['match'] == 'exact' and value in target.get('exact', set()):
        return True
    suffixes = target.get('suffix', set())
    return value in suffixes or any(value.endswith('.' + suffix) for suffix in suffixes)


def decisions_report(rows=None):
    decisions = load()
    approved, deferred, rejected = [], [], []
    publication_check = 'not-run' if rows is None else 'passed'
    by_name = {row['name']: row for row in rows} if rows is not None else {}
    for decision in decisions:
        if decision['action'] == 'approve':
            item = dict(decision)
            if rows is not None:
                targets = _decision_targets(decision)
                outputs = []
                for name in targets:
                    target = by_name.get(name)
                    if target is None:
                        present = False
                    elif decision['kind'] == 'domain':
                        present = _domain_is_covered(target, decision)
                    else:
                        present = decision['value'] in set(target.get('ip_cidr', []))
                    outputs.append({'name': name, 'present': present})
                item['target_outputs'] = outputs
                item['publication_status'] = 'published' if all(x['present'] for x in outputs) else 'missing'
                if item['publication_status'] == 'missing':
                    publication_check = 'failed'
            approved.append(item)
        elif decision['action'] == 'defer':
            deferred.append(dict(decision))
        else:
            rejected.append(dict(decision))
    return {'notifications': 'paused', 'decisions': len(decisions),
            'counts': {kind: {action: sum(r['kind'] == kind and r['action'] == action for r in decisions)
                              for action in ('approve', 'defer', 'reject')}
                       for kind in ('domain', 'ip')},
            'publication_check': publication_check,
            'applied': approved, 'deferred': deferred, 'rejected': rejected}
