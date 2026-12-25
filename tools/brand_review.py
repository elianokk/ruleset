"""Bind reviewed upstream records to explicit host scopes, independent of line order."""
from collections import Counter, defaultdict
from datetime import date
import json
import re

from blocking import TYPE_MAP
from build import BUSINESS_CATALOG, STATE, valid_host
from classification_guard import _current_covers, pending_brand_entries
from pcdn import Rules
from review import valid_evidence_url

REGISTRY = STATE / 'registry' / 'brand-reviews.json'
ACTIONS = ('catalog', 'approved', 'limited', 'covered', 'excluded', 'deferred')


def load(data=None):
    if data is None:
        data = json.loads(REGISTRY.read_bytes())
    index = {}
    for group in data['groups']:
        brand, action = group['brand'], group['decision']
        date.fromisoformat(group['date'])
        if (action not in ACTIONS or not group['reason'].strip() or not group['values']
                or not re.fullmatch('[0-9a-f]{40}', group['commit'])):
            raise ValueError(f'Invalid brand decision: {group}')
        links = group['evidence']
        if (not links and action != 'deferred') or any(
                not valid_evidence_url(u, https_only=True) for u in links):
            raise ValueError(f'Invalid evidence for {brand}: {links}')
        hosts = group.get('hosts', [])
        if bool(hosts) != (action == 'approved') or (group.get('route') and not hosts):
            raise ValueError(f'Only approved records can add exact hosts: {brand}')
        if group.get('route') not in (None, 'mainland', 'MINI') or (group.get('route') == 'MINI' and brand != 'BMW'):
            raise ValueError(f'Invalid product or region: {brand}')
        if hosts and (group['kind'] != 'domain' or {'ads', 'telemetry'} & set(group['attrs'])):
            raise ValueError(f'Unsafe source for {brand}: {hosts}')
        remaining = set(hosts)
        if len(remaining) != len(hosts):
            raise ValueError(f'Duplicate host in {brand}: {hosts}')
        for value in group['values']:
            key = brand, group['source'], group['kind'], value, tuple(sorted(group['attrs']))
            if key in index:
                raise ValueError(f'Duplicate brand decision: {key}')
            selected = sorted(h for h in hosts if h == value or h.endswith('.' + value))
            if hosts and (not selected or '.' not in value or any(
                    not valid_host(brand, h) or h != h.lower() or (group.get('route') == 'mainland') != h.endswith('.cn')
                    for h in selected)):
                raise ValueError(f'Invalid exact host or region for {key}')
            remaining.difference_update(selected)
            index[key] = group, selected
        if remaining:
            raise ValueError(f'Hosts outside reviewed roots: {sorted(remaining)}')
    return index


def reconcile(index, records, managed):
    """Compare signatures against the review baseline, ignoring source order and comments."""
    current = {}
    for brand, rows in records.items():
        for r in rows:
            if r.kind in {'domain', 'full'} and r.value in managed:
                continue
            key = brand, r.source, r.kind, r.value, tuple(sorted(r.attrs))
            current[key] = r
    prior_values = {key[3] for key in index if key[2] not in {'domain', 'full'} or key[3] not in managed}
    replacements = {key[3] for key in current.keys() - index.keys()}
    previous = defaultdict(list)
    for brand, source, kind, value, attrs in sorted(index.keys() - current.keys()):
        if kind not in {'domain', 'full'} or value not in managed:
            previous[value].append(dict(brand=brand, source=source, kind=kind, attrs=list(attrs)))
    queue = defaultdict(list)
    changes = []
    counts = Counter(dict.fromkeys((*ACTIONS, 'new', 'changed', 'removed'), 0))
    for key in sorted(current.keys() | index.keys()):
        brand, source, kind, value, attrs = key
        if kind in {'domain', 'full'} and value in managed:
            continue
        if key in index and key in current:
            counts[index[key][0]['decision']] += 1
            continue
        if key not in current:
            status = 'removed'
            if value in replacements:
                continue  # A replacement already carries the change in the live queue.
        else:
            status = 'changed' if value in prior_values else 'new'
            queue[brand].append(current[key])
        counts[status] += 1
        changes.append(dict(status=status, brand=brand, source=source, kind=kind, value=value,
                            attrs=list(attrs), line=current[key].line if key in current else None,
                            previous=previous[value] if status == 'changed' else []))
    pending = {name: pending_brand_entries(queue[name], managed) for name in records}
    return pending, {'counts': dict(counts), 'changes': changes}


def exact_facts(index, records):
    facts = defaultdict(list)
    flagged = {f'{TYPE_MAP[r.kind]},{r.value}' for rows in records.values() for r in rows
               if set(r.attrs) & {'ads', 'telemetry'}}
    blocked = Rules('\n'.join(sorted(flagged))) if flagged else None
    for (brand, source, _, value, _), (group, hosts) in index.items():
        if brand not in records:
            raise ValueError(f'Invalid reviewed brand: {brand}')
        for host in hosts:
            if blocked and blocked.matches(host):
                raise ValueError(f'Upstream flagged an approved host: {brand} {host}')
            target = {'mainland': brand + ' CN', 'MINI': 'MINI'}.get(group.get('route'), brand)
            facts[target].append(('exact', host, {'source': 'audited-official-host', 'url': group['evidence'][0],
                                                'label': source, 'reviewed_root': value}))
    return facts


def verify_scopes(index, scopes):
    protected = set()
    catalog_hosts = {b['name']: {h['value'] for h in b.get('hosts', []) if h['kind'] == 'exact'}
                     for b in BUSINESS_CATALOG['brands']}
    for (brand, _, _, value, _), (group, hosts) in index.items():
        scope = scopes[brand]
        if group['decision'] in {'covered', 'catalog'}:
            if not _current_covers('suffix', value, scope):
                raise ValueError(f'Missing reviewed suffix in {brand}: {value}')
            continue
        if group['decision'] in {'limited', 'excluded'}:
            expected = set()
            if group['decision'] == 'limited':
                expected = {('exact', h) for h in catalog_hosts[brand] if h == value or h.endswith('.' + value)}
                if not expected:
                    raise ValueError(f'No catalog hosts for {brand}: {value}')
            actual = {(k, h) for k, h in scope if k != 'ip' and (h == value or h.endswith('.' + value))}
            if actual != expected:
                raise ValueError(f'Unexpected scope in {brand} for {value}: {sorted(actual ^ expected)}')
        if _current_covers('suffix', value, scope):
            raise ValueError(f'Unapproved brand suffix in {brand}: {value}')
        for host in hosts:
            expected = [brand]
            if group.get('route') == 'mainland':
                expected.extend([brand + ' CN', 'Foreign Direct', 'China'])
            elif group.get('route') == 'MINI':
                expected.append('MINI')
            for name in expected:
                if ('exact', host) not in scopes[name] or _current_covers('suffix', host, scopes[name]):
                    raise ValueError(f'{name} must preserve exact host: {host}')
            for name in ('China-Native', 'Foreign Direct', 'China'):
                if name not in expected and _current_covers('exact', host, scopes[name]):
                    raise ValueError(f'Unexpected direct route in {name}: {host}')
            protected.add(host)
    return protected
