from __future__ import annotations
import json
from collections import Counter
from build import STATE, compact, write_if_changed
from pcdn import Rules, load, prepare, render
from resolver import Source

NAMES = ('pcdn', 'Ads', 'Telemetry')
ATTRIBUTES = {'Ads': 'ads', 'Telemetry': 'telemetry'}
TYPE_MAP = {'full': 'DOMAIN', 'domain': 'DOMAIN-SUFFIX', 'keyword': 'DOMAIN-KEYWORD', 'regexp': 'DOMAIN-REGEX'}


def prepare_all(rows):
    source = Source(STATE / 'cache' / 'v2fly' / 'data')
    if source.errors:
        raise ValueError('Cannot extract blocking attributes from a source with parse errors')
    groups = {'pcdn': load()}
    metadata = {}
    for name, attribute in ATTRIBUTES.items():
        records = [r for r in source.rules.values() if attribute in r.attrs]
        groups[name] = Rules('\n'.join(TYPE_MAP[r.kind] + ',' + r.value for r in records))
        metadata[name] = {'attribute': '@' + attribute, 'raw_records': len(records),
                          'raw_types': dict(Counter(r.kind for r in records)),
                          'records': [{'source': r.source, 'line': r.line, 'kind': r.kind, 'value': r.value} for r in records]}
    reports = {}
    prior = []
    for name in NAMES:
        rules = groups[name]
        removed = []
        for owner in prior:
            higher = groups[owner]
            for kind in rules.values:
                values = rules.values[kind]
                hits = ({v for v in values if higher.declared_match(v, suffix=kind == 'DOMAIN-SUFFIX')}
                        if kind in {'DOMAIN', 'DOMAIN-SUFFIX'} else values & higher.values[kind])
                removed.extend({'type': kind, 'value': value, 'retained_in': owner} for value in sorted(hits))
                values.difference_update(hits)
        ex, su = compact(rules.values['DOMAIN'], rules.values['DOMAIN-SUFFIX'])
        rules.values['DOMAIN'], rules.values['DOMAIN-SUFFIX'] = set(ex), set(su)
        if name in ATTRIBUTES:
            clean = '\n'.join(kind + ',' + value for kind, values in rules.values.items() for value in sorted(values)) + '\n'
            write_if_changed(STATE / (name + '.txt'), clean.encode())
        report = prepare(rows, rules, name=name, protected=prior)
        report['removed_by_higher_priority'] = removed
        report['source_attribute'] = '@' + ATTRIBUTES[name] if name in ATTRIBUTES else None
        if name in metadata:
            report['upstream_raw_records'] = metadata[name]['raw_records']
            report['upstream_raw_types'] = metadata[name]['raw_types']
        reports[name] = report
        prior.append(name)
    empty = [r['output_name'] for r in rows if not r['exact'] and not r['suffix']]
    for report in reports.values():
        report['empty_rulesets'] = empty
    write_if_changed(STATE / 'blocking-tags.json', (json.dumps(metadata, ensure_ascii=False, indent=2) + '\n').encode())
    return groups, reports


def render_all(root, groups, reports):
    for name in NAMES:
        render(root, groups[name], reports[name], name=name)
