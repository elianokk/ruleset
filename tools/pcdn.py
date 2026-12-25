from __future__ import annotations
import json
import re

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
        self._matches = {}
        self.values = {k: set() for k in KINDS}
        self._patterns = {}
        for n, raw in enumerate(text.splitlines(), 1):
            if not raw.strip(): continue
            kind, _, value = raw.strip().partition(',')
            try:
                self.add(kind, value)
            except (ValueError, re.error) as exc:
                raise ValueError(f'invalid PCDN rule at line {n}: {exc}') from exc
        if not any(self.values.values()):
            raise ValueError('empty PCDN rules')

    def add(self, kind, value):
        if (kind not in self.values or not isinstance(value, str) or not value.strip()
                or (',' in value and kind != 'DOMAIN-REGEX')):
            raise ValueError(f'invalid {kind} value {value!r}')
        if kind != 'DOMAIN-REGEX':
            value = value.lower()
        if kind in {'DOMAIN', 'DOMAIN-SUFFIX'}:
            from build import RULE_DOMAIN_RE
            if not RULE_DOMAIN_RE.fullmatch(value):
                raise ValueError(f'invalid domain {value!r}')
        if kind in {'DOMAIN-WILDCARD', 'DOMAIN-REGEX'}:
            pattern = wildcard_regex(value) if kind == 'DOMAIN-WILDCARD' else value
            self._patterns[kind, value] = re.compile(pattern)
        self.values[kind].add(value)
        self._matches.clear()

    def remove(self, entries):
        for key in entries:
            kind, value = key
            self.values[kind].discard(value)
            self._patterns.pop(key, None)
        self._matches.clear()

    def _declared(self, domain, suffix):
        from build import ancestors
        if not suffix and domain in self.values['DOMAIN']:
            yield 'DOMAIN', domain
        for candidate in (domain, *ancestors(domain)):
            if candidate in self.values['DOMAIN-SUFFIX']:
                yield 'DOMAIN-SUFFIX', candidate

    def declared_match(self, domain, suffix=False):
        return any(self._declared(domain, suffix))

    def matching_rules(self, domain, suffix=False):
        """Return all hits for exemptions. Ordinary routing stops at the first hit."""
        yield from self._declared(domain, suffix)
        for keyword in self.values['DOMAIN-KEYWORD']:
            if keyword in domain:
                yield 'DOMAIN-KEYWORD', keyword
        for (kind, value), pattern in self._patterns.items():
            if suffix:
                closed = value.startswith('*') if kind == 'DOMAIN-WILDCARD' else (
                    not value.startswith('^') or value.startswith(('^.*', '^(.+)')))
                if not closed:
                    continue
            if pattern.search(domain):
                yield kind, value

    def matches(self, domain, suffix=False):
        if suffix:
            return any(self.matching_rules(domain, suffix=True))
        if domain not in self._matches:
            self._matches[domain] = any(self.matching_rules(domain))
        return self._matches[domain]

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
            if client in {'Surge', 'Loon'} and regex == r'trk-([0-9\-]+)\.douyucdn\.cn':
                # Loon documents character classes from build 1008+; Surge's
                # current domain-rule grammar documents the same [..] form.
                # One DNS label has at most 63 octets, including the literal trk-.
                # Keep both ends open like the source search, never the digit run.
                wildcards.update('*trk-' + '[0-9-]' * n + '.douyucdn.cn*'
                                 for n in range(1, 63 - len('trk-') + 1))
                continue
            globs = regex_globs(regex)
            if globs is None: missing.append('DOMAIN-REGEX,' + regex)
            else: wildcards.update(globs)
        if client == 'Quantumult-X':
            return ([f'host-keyword,{v},reject' for v in keywords] +
                    [f'host-wildcard,{v},reject' for v in sorted(wildcards)], missing)
        return ([f'DOMAIN-KEYWORD,{v}' for v in keywords] +
                [f'DOMAIN-WILDCARD,{v}' for v in sorted(wildcards)], missing)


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
    # Both route types admit the literal host. Test that host against the
    # live matchers after exemptions, without inventing matching children.
    return rules.matches(value)


def excluded_route(blockers, kind, value):
    return any(route_overlaps(group, kind, value) for group in blockers)


def load(path=None):
    from build import STATE
    return Rules((path or STATE / 'pcdn.txt').read_text('utf-8-sig'))


def prepare(rows, rules, name='pcdn', protected=()):
    from build import compact
    exact, suffix = set(rules.values['DOMAIN']), set(rules.values['DOMAIN-SUFFIX'])
    removed = {}
    # Proven service conflicts have already been removed from the blockers.
    # Remaining direct matches lack that evidence and cannot be ordinary routes.
    for row in rows:
        if row['name'] in protected:
            continue
        ex = {d for d in row['exact']
              if route_overlaps(rules, 'exact', d)}
        su = {d for d in row['suffix']
              if route_overlaps(rules, 'suffix', d)}
        row['exact'].difference_update(ex); row['suffix'].difference_update(su)
        if ex or su:
            removed[row['output_name']] = {'exact': len(ex), 'suffix': len(su), 'total': len(ex) + len(su)}
    # Preserve every remaining PCDN rule, including explicit child rules.
    ex, su = (sorted(exact), sorted(suffix)) if name == 'pcdn' else compact(exact, suffix)
    rows.append({'name': name, 'output_name': name, 'categories': ['PCDN' if name == 'pcdn' else name], 'exact': set(ex), 'suffix': set(su)})
    return {'input_rules': sum(map(len, rules.values.values())),
            'input_types': {k: len(v) for k, v in rules.values.items()},
            'removed_from_other_rulesets': sum(v['total'] for v in removed.values()),
            'affected_rulesets': len(removed), 'removed_by_ruleset': removed,
            'domain_rules': len(ex) + len(su),
            'empty_rulesets': [r['output_name'] for r in rows if not r['exact'] and not r['suffix']],
            'precedence': 'Business Allow > blocking > regional exceptions > product > brand > general routes',
            'deduplication': 'protect verified hosts, then exclude remaining direct matches using every matcher',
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
