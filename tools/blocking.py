from __future__ import annotations
import hashlib
import json
import re
from collections import Counter
from build import BuildError, STATE, compact, write_if_changed
from pcdn import Rules, load, prepare, render
from resolver import Source

from block_sources import NAMES, collect, PRIVACY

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
        value = parts[1] if kind == 'DOMAIN-REGEX' else parts[1].lower().rstrip('.')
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

def filtered_path(name):
    # pcdn.txt is a maintained input. Do not overwrite it with the filtered output.
    return STATE / ('pcdn-filtered.txt' if name == 'pcdn' else name + '.txt')


def as_text(rules):
    return ''.join(f'{kind},{v}\n' for kind, values in rules.values.items() for v in sorted(values))


def filter_group(rules, protected):
    from business_allow import exclude_from_blocking
    # Filter the *uncompacted* source. Removing a conflicting parent after
    # compaction would silently lose the independently blocked siblings.
    # A bare substring is unbounded. Retain scoped host patterns from it
    # when the source supplied a sufficiently specific domain tail.
    from business_allow import fixed_suffix
    additions = set()
    for value in rules.values['DOMAIN-KEYWORD']:
        if value.count('.') >= 2 and re.fullmatch(r'[a-z0-9.-]+', value):
            additions.add(('DOMAIN-WILDCARD', '*' + value))
    for value in rules.values['DOMAIN-REGEX']:
        if not value.endswith('$') and fixed_suffix('DOMAIN-REGEX', value + '$'):
            additions.add(('DOMAIN-REGEX', value + '$'))
    if additions:
        bounded = Rules(as_text(rules) + ''.join(f'{k},{v}\n' for k, v in sorted(additions)))
        rules.values, rules.patterns = bounded.values, bounded.patterns
    removed = exclude_from_blocking(rules, protected, strict=True)
    ex, su = compact(rules.values['DOMAIN'], rules.values['DOMAIN-SUFFIX'])
    rules.values['DOMAIN'], rules.values['DOMAIN-SUFFIX'] = set(ex), set(su)
    if not ex and not su:
        raise BuildError('empty domain block set after mandatory exemptions')
    return removed


def prepare_all(rows, feeds, *, business_domains=None, source=None):
    from business_allow import load as load_allow, NAME, protected_domains
    if business_domains is None:
        business_domains, _ = load_allow()
    if not business_domains:
        raise BuildError('missing business exceptions')
    protected = protected_domains(business_domains)
    source = source or Source(STATE / 'cache' / 'v2fly' / 'data')
    if source.errors:
        raise BuildError('Cannot extract blocking attributes from a source with parse errors')
    records, agh, shared_exclusions = collect(source, TYPE_MAP)
    groups = {name: Rules('\n'.join(f'{k},{v}' for k, v in sorted(items)))
              for name, items in records.items() if name not in {'pcdn', 'Privacy'}}
    groups['pcdn'] = load()
    metadata = {'agh': agh, 'privacy_members': PRIVACY,
                'Ads': {'shared_root_exclusions': shared_exclusions}}
    for name, attribute in ATTRIBUTES.items():
        tagged = [r for r in source.rules.values() if attribute in r.attrs]
        metadata.setdefault(name, {}).update({'attribute': '@' + attribute, 'raw_records': len(tagged),
                          'raw_types': dict(Counter(r.kind for r in tagged)),
                          'records': [{'source': r.source, 'line': r.line, 'kind': r.kind, 'value': r.value} for r in tagged]})
    extra_path = STATE / 'registry' / 'ads-extra.txt'
    extra, info = parse_ads_extra(extra_path.read_text('utf-8-sig'), source_name='registry/ads-extra.txt')
    if extra:
        groups['Ads'] = Rules(as_text(groups['Ads']) + as_text(extra))
    metadata['Ads']['supplemental'] = info
    from network_sources import HOLD
    lowe = {}
    for name, hosts in feeds.items():
        # Hosts files only assert exact matches. Never extend these to a suffix.
        eligible = hosts - HOLD
        lowe[name] = {'received': len(hosts), 'held': sorted(hosts & HOLD)}
        rules = groups[name]
        baseline = Rules(as_text(rules))
        filter_group(baseline, protected)
        if name == 'Ads':
            # A host already provided by Business Allow is not a Peter Lowe addition.
            baseline.values['DOMAIN-SUFFIX'].update(business_domains)
        lowe[name]['already_covered'] = sum(baseline.declared_match(h) for h in eligible)
        rules.values['DOMAIN'].update(eligible)
    groups['Privacy'] = Rules(''.join(as_text(groups[n]) for n in PRIVACY))
    metadata['peter_lowe'] = lowe
    reports = {}
    if {row['name'].casefold() for row in rows} & {name.casefold() for name in NAMES}:
        raise BuildError('routing name conflicts with a reserved blocking subscription')
    # Keep independent standalone sets: cross-set dedup would empty HTTPDNS
    # and silently remove members from Privacy and Telemetry.
    for name in NAMES:
        rules = groups[name]
        # PCDN is a purpose-specific blocker whose source must remain intact.
        # prepare() removes its overlap from ordinary routes; the explicitly
        # protected Business Allow row is the only ordinary exception.
        # Other blocker sets still remove protected business hosts as before.
        exemptions = [] if name == 'pcdn' else filter_group(rules, protected)
        overlap = business_domains if name == 'Ads' else ()
        report = prepare(rows, rules, name=name, protected=(*NAMES, NAME),
                         overlap_suffixes=overlap, allow_domains=business_domains)
        write_if_changed(filtered_path(name), as_text(rules).encode())
        if overlap:
            report['business_suffixes'] = sorted(overlap)
            for item in exemptions:
                item['reason'] = 'filtered before adding Business Allow suffixes to Ads; no wider parent inferred'
        report['business_exemptions'] = exemptions
        if name in feeds:
            lowe[name]['protected'] = sorted(h for h in feeds[name] - HOLD if not rules.declared_match(h))
            lowe[name]['covered'] = len(feeds[name] - HOLD) - len(lowe[name]['protected'])
            lowe[name]['net_new'] = lowe[name]['covered'] - lowe[name]['already_covered']
            report['peter_lowe'] = lowe[name]
        if name in ATTRIBUTES:
            report['source_attribute'] = '@' + ATTRIBUTES[name]
            report['upstream_raw_records'] = metadata[name]['raw_records']
            report['upstream_raw_types'] = metadata[name]['raw_types']
        reports[name] = report
    empty = [r['output_name'] for r in rows if not r['exact'] and not r['suffix'] and not r.get('ip_cidr')]
    for report in reports.values():
        report['empty_rulesets'] = empty
    write_if_changed(STATE / 'blocking-tags.json', (json.dumps(metadata, ensure_ascii=False, indent=2) + '\n').encode())
    return groups, reports


def render_all(root, groups, reports):
    for name in NAMES:
        render(root, groups[name], reports[name], name=name)
