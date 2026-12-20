from __future__ import annotations
import functools, json, re
from pathlib import Path

KINDS = ('DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'DOMAIN-WILDCARD', 'DOMAIN-REGEX')


def wildcard_regex(value):
    return '^' + ''.join('.*' if c == '*' else '.' if c == '?' else re.escape(c) for c in value) + '$'


def regex_globs(value):
    values = [value]
    while True:
        expanded = []
        changed = False
        for pattern in values:
            group = re.search(r"\((?:\?:)?([a-zA-Z0-9_-]+(?:\|[a-zA-Z0-9_-]+)+)\)", pattern)
            if group:
                changed = True
                expanded.extend(pattern[:group.start()] + part + pattern[group.end():]
                                for part in group.group(1).split('|'))
            else:
                expanded.append(pattern)
        values = expanded
        if not changed:
            break
    unwrapped = []
    for pattern in values:
        while pattern.startswith('(') and pattern.endswith(')'):
            depth, escaped, enclosed = 0, False, True
            for i, char in enumerate(pattern):
                if escaped:
                    escaped = False
                    continue
                if char == chr(92):
                    escaped = True
                    continue
                if char == '(':
                    depth += 1
                elif char == ')':
                    depth -= 1
                if depth == 0 and i != len(pattern) - 1:
                    enclosed = False
                    break
            if not enclosed:
                break
            pattern = pattern[1:-1]
        unwrapped.append(pattern)
    values = unwrapped
    result = []
    for pattern in values:
        anchored_start, anchored_end = pattern.startswith('^'), pattern.endswith('$')
        pattern = pattern.removeprefix('^').removesuffix('$')
        pattern = pattern.replace('(.+)', '.+')
        out = '' if anchored_start else '*'
        i = 0
        while i < len(pattern):
            if pattern.startswith('.*', i): out += '*'; i += 2
            elif pattern.startswith('.+', i): out += '?*'; i += 2
            elif pattern[i] == '\\' and i + 1 < len(pattern) and pattern[i + 1] in '.-':
                out += pattern[i + 1]; i += 2
            elif pattern[i] == '.': out += '?'; i += 1
            elif pattern[i].isalnum() or pattern[i] in '-_': out += pattern[i]; i += 1
            else: return None
        if not anchored_end: out += '*'
        result.append(re.sub(r'\*+', '*', out))
    return sorted(set(result))


class Rules:
    def __init__(self, text):
        self.values = {k: set() for k in KINDS}
        for n, raw in enumerate(text.splitlines(), 1):
            if not raw.strip(): continue
            kind, sep, value = raw.strip().partition(',')
            if not sep or kind not in self.values or not value or (',' in value and kind != 'DOMAIN-REGEX'):
                raise ValueError(f'invalid PCDN rule at line {n}')
            if kind != 'DOMAIN-REGEX':
                value = value.lower()
            if kind in {'DOMAIN', 'DOMAIN-SUFFIX'}:
                from build import RULE_DOMAIN_RE
                if not RULE_DOMAIN_RE.fullmatch(value): raise ValueError(f'invalid PCDN domain at line {n}')
            if kind == 'DOMAIN-REGEX': re.compile(value)
            self.values[kind].add(value)
        if not any(self.values.values()): raise ValueError('empty PCDN rules')
        self.patterns = [(k, v, re.compile(wildcard_regex(v) if k == 'DOMAIN-WILDCARD' else v))
                         for k in ('DOMAIN-WILDCARD', 'DOMAIN-REGEX') for v in sorted(self.values[k])]
        self.bounded_keywords = tuple(v for v in self.values['DOMAIN-KEYWORD']
                                      if v.count('.') >= 2 and re.fullmatch(r'[a-z0-9.-]+', v))
        bounded_patterns = [re.escape(v) for v in sorted(self.bounded_keywords, key=len, reverse=True)]
        self.bounded_keyword_pattern = re.compile('|'.join(bounded_patterns)) if bounded_patterns else None
        all_patterns = [f'(?:{compiled.pattern})' for _, _, compiled in self.patterns]
        self.pattern = re.compile('|'.join(all_patterns)) if all_patterns else None

    @functools.lru_cache(maxsize=None)
    def matches(self, domain, suffix=False):
        from build import ancestors
        if not suffix and domain in self.values['DOMAIN']: return True
        if any(p in self.values['DOMAIN-SUFFIX'] for p in [domain, *ancestors(domain)]): return True
        if any(k in domain for k in self.values['DOMAIN-KEYWORD']): return True
        for kind, value, compiled in self.patterns:
            closed = value.startswith('*') if kind == 'DOMAIN-WILDCARD' else (
                not value.startswith('^') or value.startswith(('^.*', '^(.+)')))
            if (not suffix or closed) and compiled.search(domain): return True
        return False

    def declared_match(self, domain, suffix=False):
        from build import ancestors
        if not suffix and domain in self.values['DOMAIN']: return True
        return any(p in self.values['DOMAIN-SUFFIX'] for p in [domain, *ancestors(domain)])


    def singbox_extra(self):
        regex = self.values['DOMAIN-REGEX'] | {wildcard_regex(v) for v in self.values['DOMAIN-WILDCARD']}
        return {k: v for k, v in {'domain_keyword': sorted(self.values['DOMAIN-KEYWORD']), 'domain_regex': sorted(regex)}.items() if v}

    def text_extra(self, client):
        if client in {'Mihomo', 'Stash'}:
            # The classical YAML form supports all three advanced domain
            # matchers. Keep wildcards in their source form; only sing-box
            # needs the wildcard-to-regex conversion.
            return ([f'DOMAIN-KEYWORD,{v}' for v in sorted(self.values['DOMAIN-KEYWORD'])] +
                    [f'DOMAIN-WILDCARD,{v}' for v in sorted(self.values['DOMAIN-WILDCARD'])] +
                    [f'DOMAIN-REGEX,{v}' for v in sorted(self.values['DOMAIN-REGEX'])], [])
        if client == 'Egern':
            return {k: v for k, v in {
                'domain_keyword': sorted(self.values['DOMAIN-KEYWORD']),
                'domain_wildcard': sorted(self.values['DOMAIN-WILDCARD']),
                'domain_regex': sorted(self.values['DOMAIN-REGEX']),
            }.items() if v}, []
        keywords = sorted(self.values['DOMAIN-KEYWORD'])
        wildcards = set(self.values['DOMAIN-WILDCARD']); missing = []
        for regex in sorted(self.values['DOMAIN-REGEX']):
            globs = regex_globs(regex)
            if globs is None: missing.append('DOMAIN-REGEX,' + regex)
            else: wildcards.update(globs)
        if client == 'Shadowrocket':
            # Shadowrocket added DOMAIN-WILDCARD in version 2.2.65. Retain
            # exact wildcard translations; report regexes that cannot be
            # represented without widening their match scope.
            return ([f'DOMAIN-KEYWORD,{v}' for v in keywords] +
                    [f'DOMAIN-WILDCARD,{v}' for v in sorted(wildcards)], missing)
        if client == 'Quantumult-X':
            return ([f'host-keyword,{v},reject' for v in keywords] +
                    [f'host-wildcard,{v},reject' for v in sorted(wildcards)], missing)
        return ([f'DOMAIN-KEYWORD,{v}' for v in keywords] +
                [f'DOMAIN-WILDCARD,{v}' for v in sorted(wildcards)], missing)


def within_business_allow(kind, value, domains):
    if kind not in {'exact', 'suffix'}:
        raise ValueError(f'unsupported route kind: {kind}')
    return any(value == domain or value.endswith('.' + domain) for domain in domains)


def route_overlaps(rules, kind, value):
    """Return whether a normal exact/suffix route would admit a blocker hit.

    Exact routes are checked against every matcher. A suffix route is removed
    when its own root is blocked. A narrower exact, suffix, wildcard, or regex
    blocker does not erase a broader ordinary suffix: the blocker subscription
    is ordered first and handles that child before the ordinary parent can
    match. Open ended keywords and patterns are never widened into unrelated
    parent suffixes.
    """
    if kind not in {'exact', 'suffix'}:
        raise ValueError(f'unsupported route kind: {kind}')
    # A bare keyword removes an exact route that actually contains the
    # keyword. It must not erase every parent suffix that could contain a
    # future matching child; only a scoped keyword that directly matches the
    # suffix root can do that safely.
    explicit_match = (rules.declared_match(value) if kind == 'exact'
                      else rules.declared_match(value, suffix=True)
                      or value in rules.values['DOMAIN'])
    keyword_match = (kind == 'exact' and
                     any(keyword in value for keyword in rules.values['DOMAIN-KEYWORD']))
    if kind == 'suffix' and rules.bounded_keyword_pattern:
        keyword_match = bool(rules.bounded_keyword_pattern.search(value))
    pattern_match = bool(rules.bounded_keyword_pattern and
                         rules.bounded_keyword_pattern.search(value))
    pattern_match = pattern_match or bool(rules.pattern and rules.pattern.search(value))
    if explicit_match or keyword_match or pattern_match:
        return True
    if kind == 'exact':
        return False

    # Do not infer that a pattern terminal suffix is itself a blocked
    # namespace. A pattern such as p2p*.qq.com blocks matching hosts under
    # qq.com but does not make the entire qq.com brand route invalid. The
    # pattern was already tested against the candidate suffix root above;
    # broader parent routes remain so the blocker subscription can take
    # precedence for its narrower children.
    return False


def load(path=None):
    from build import STATE
    return Rules((path or STATE / 'pcdn.txt').read_text('utf-8-sig'))


def prepare(rows, rules, name='pcdn', protected=(), overlap_suffixes=(), allow_domains=()):
    from build import compact
    exact, suffix = set(rules.values['DOMAIN']), set(rules.values['DOMAIN-SUFFIX'])
    removed = {}
    # A blocker must not be bypassed by an ordinary route. Remove every
    # provable exact/suffix overlap from ordinary rows, while leaving the
    # explicitly protected Business Allow row and the blocker rows intact.
    # The blocker source itself is still published in full below.
    for row in rows:
        if row['name'] in protected:
            continue
        ex = {d for d in row['exact']
              if route_overlaps(rules, 'exact', d) and not within_business_allow('exact', d, allow_domains)}
        su = {d for d in row['suffix']
              if route_overlaps(rules, 'suffix', d) and not within_business_allow('suffix', d, allow_domains)}
        row['exact'].difference_update(ex); row['suffix'].difference_update(su)
        if ex or su:
            removed[row['output_name']] = {'exact': len(ex), 'suffix': len(su), 'total': len(ex) + len(su)}
    # Append intentional overlaps only after removing ordinary block matches.
    # A Business Allow suffix must remain available when Ads is enabled.
    if overlap_suffixes:
        additions = compact(set(), set(overlap_suffixes))[1]
        suffix.update(additions)
        rules.values['DOMAIN-SUFFIX'].update(additions)
        rules.matches.cache_clear()
    # PCDN is a maintained source list. Preserve every declared exact and
    # suffix rule; ordinary route compaction would hide source entries and
    # make the published blocker incomplete.
    ex, su = (sorted(exact), sorted(suffix)) if name == 'pcdn' else compact(exact, suffix)
    rows.append({'name': name, 'output_name': name, 'categories': ['PCDN' if name == 'pcdn' else name], 'exact': set(ex), 'suffix': set(su)})
    return {'input_rules': sum(map(len, rules.values.values())),
            'input_types': {k: len(v) for k, v in rules.values.items()},
            'removed_from_other_rulesets': sum(v['total'] for v in removed.values()),
            'affected_rulesets': len(removed), 'removed_by_ruleset': removed,
            'domain_rules': len(ex) + len(su),
            'empty_rulesets': [r['output_name'] for r in rows if not r['exact'] and not r['suffix']],
            'precedence': 'Business Allow > blocking > regional exceptions > product > brand > general routes',
            'deduplication': 'explicit exact/suffix rules only; keyword or regex matches do not infer ownership',
            'broad_match_examples': [d for d in ['ipcdn.apple.com','tripcdn.cn','dmcdn.net','keepcdn.com'] if rules.matches(d)]}


def render(root, rules, report, name='pcdn'):
    from build import CLIENTS, write_if_changed
    report['client_coverage'] = {}
    for client in CLIENTS:
        extra, missing = rules.text_extra(client) if client != 'sing-box' else (rules.singbox_extra(), [])
        info = {'unrepresented': missing}
        info['coverage_status'] = 'complete' if not missing else 'client-limited'
        if client in {'Mihomo', 'Stash'}:
            source = json.loads((root / 'sing-box' / (name + '.json')).read_text('utf-8'))['rules'][0]
            domains = ([f'DOMAIN,{v}' for v in source.get('domain', [])] +
                       [f'DOMAIN-SUFFIX,{v}' for v in source.get('domain_suffix', [])])
            payload = domains + extra
            content = 'payload:\n' + ''.join('  - ' + json.dumps(v, ensure_ascii=False) + '\n' for v in payload)
            if extra:
                write_if_changed(root / client / (name + '.yaml'), content.encode())
            else:
                (root / client / (name + '.yaml')).unlink(missing_ok=True)
            info.update({'primary': name + ('.yaml' if extra else '.mrs'), 'domain_only': name + '.mrs', 'mrs_domain_rules': report['domain_rules'],
                         'additional_rules': len(extra), 'total': len(payload)})
        elif client == 'Egern':
            path = root / client / (name + '.yaml')
            content = path.read_text('utf-8')
            for key, values in extra.items():
                content += key + '_set:\n' + ''.join('  - ' + json.dumps(v) + '\n' for v in values)
            write_if_changed(path, content.encode())
            info.update({'total': report['domain_rules'] + sum(map(len, extra.values()))})
        elif client == 'sing-box':
            info.update({'total': report['domain_rules'] + sum(map(len, extra.values()))})
        else:
            ext = CLIENTS[client]; path = root / client / (name + ext)
            content = path.read_text('utf-8') + ''.join(v + '\n' for v in extra)
            write_if_changed(path, content.encode())
            info.update({'total': report['domain_rules'] + len(extra)})
        report['client_coverage'][client] = info
    write_if_changed(root / '.ruleset' / (name.lower() + '-report.json'), (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
