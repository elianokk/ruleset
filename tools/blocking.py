from __future__ import annotations
import hashlib
import json
import re
from collections import Counter
from build import STATE, compact, write_if_changed
from pcdn import Rules, load, prepare, render
from resolver import Source

NAMES = ('pcdn', 'Ads', 'Telemetry')
ATTRIBUTES = {'Ads': 'ads', 'Telemetry': 'telemetry'}
TYPE_MAP = {'full': 'DOMAIN', 'domain': 'DOMAIN-SUFFIX', 'keyword': 'DOMAIN-KEYWORD', 'regexp': 'DOMAIN-REGEX'}



def parse_ads_extra(text: str, *, source_name: str = 'ads-extra.txt'):
    """Parse the caller-maintained supplemental Ads list with strict action checks."""
    from build import BuildError, RULE_DOMAIN_RE

    allowed = {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'DOMAIN-WILDCARD', 'DOMAIN-REGEX'}
    normalized = set()
    input_lines = 0
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(('#', ';')):
            continue
        parts = [part.strip() for part in line.split(',')]
        kind = parts[0].upper()
        if kind not in allowed or len(parts) not in (2, 3) or not parts[1]:
            raise BuildError(f'{source_name}:{number}: unsupported supplemental Ads rule')
        if len(parts) == 3 and parts[2].upper() != 'REJECT':
            raise BuildError(f'{source_name}:{number}: Ads action must be REJECT')
        value = parts[1].lower().rstrip('.')
        if kind in {'DOMAIN', 'DOMAIN-SUFFIX'} and not RULE_DOMAIN_RE.fullmatch(value):
            raise BuildError(f'{source_name}:{number}: invalid domain {value!r}')
        if kind == 'DOMAIN-KEYWORD' and any(char in value for char in ',\r\n'):
            raise BuildError(f'{source_name}:{number}: invalid keyword')
        if kind == 'DOMAIN-REGEX':
            try:
                re.compile(value)
            except re.error as exc:
                raise BuildError(f'{source_name}:{number}: invalid regex: {exc}') from exc
        if kind == 'DOMAIN-WILDCARD' and not re.fullmatch(r'[a-z0-9*?._-]+', value):
            raise BuildError(f'{source_name}:{number}: invalid wildcard')
        normalized.add((kind, value))
        input_lines += 1
    if input_lines and not normalized:
        raise BuildError(f'{source_name}: no valid rules')
    rules = Rules('\n'.join(f'{kind},{value}' for kind, value in sorted(normalized))) if normalized else None
    metadata = {'source': source_name, 'input_lines': input_lines, 'unique_rules': len(normalized),
                'sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
                'rules': [{'kind': kind, 'value': value} for kind, value in sorted(normalized)]}
    return rules, metadata

def prepare_all(rows, *, business_domains=None):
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
    extra_path = STATE / 'registry' / 'ads-extra.txt'
    if extra_path.is_file():
        extra, extra_metadata = parse_ads_extra(extra_path.read_text('utf-8-sig'), source_name='registry/ads-extra.txt')
        if extra is not None:
            merged_text = [f'{kind},{value}' for kind, values in groups['Ads'].values.items() for value in values]
            merged_text.extend(f'{kind},{value}' for kind, values in extra.values.items() for value in values)
            groups['Ads'] = Rules('\n'.join(merged_text))
        metadata['Ads']['supplemental'] = extra_metadata
    from business_allow import exclude_from_blocking
    from review import protected_dns
    protected_domains = set(business_domains or set()) | protected_dns()
    exemptions = {name: exclude_from_blocking(groups[name], protected_domains) for name in ATTRIBUTES}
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
        report['business_exemptions'] = exemptions.get(name, [])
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
