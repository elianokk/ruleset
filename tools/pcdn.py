from __future__ import annotations
import functools, json, re
from pathlib import Path

KINDS = ('DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'DOMAIN-WILDCARD', 'DOMAIN-REGEX')


def wildcard_regex(value):
    return '^' + ''.join('.*' if c == '*' else '.' if c == '?' else re.escape(c) for c in value) + '$'


def regex_globs(value):
    values = [value.replace('(video|live)', part) for part in ('video', 'live')] if '(video|live)' in value else [value]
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
            if not sep or kind not in self.values or not value or ',' in value:
                raise ValueError(f'invalid PCDN rule at line {n}')
            if kind in {'DOMAIN', 'DOMAIN-SUFFIX'}:
                from build import RULE_DOMAIN_RE
                if not RULE_DOMAIN_RE.fullmatch(value): raise ValueError(f'invalid PCDN domain at line {n}')
            if kind == 'DOMAIN-REGEX': re.compile(value)
            self.values[kind].add(value)
        if not any(self.values.values()): raise ValueError('empty PCDN rules')
        self.patterns = [(k, v, re.compile(wildcard_regex(v) if k == 'DOMAIN-WILDCARD' else v))
                         for k in ('DOMAIN-WILDCARD', 'DOMAIN-REGEX') for v in sorted(self.values[k])]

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
        return {'domain_keyword': sorted(self.values['DOMAIN-KEYWORD']), 'domain_regex': sorted(regex)}

    def text_extra(self, client):
        if client in {'Mihomo', 'Stash'}:
            return ([f'DOMAIN-KEYWORD,{v}' for v in sorted(self.values['DOMAIN-KEYWORD'])] +
                    [f'DOMAIN-REGEX,{v}' for v in self.singbox_extra()['domain_regex']], [])
        if client == 'Egern': return self.singbox_extra(), []
        keywords = sorted(self.values['DOMAIN-KEYWORD'])
        wildcards = set(self.values['DOMAIN-WILDCARD']); missing = []
        for regex in sorted(self.values['DOMAIN-REGEX']):
            globs = regex_globs(regex)
            if globs is None: missing.append('DOMAIN-REGEX,' + regex)
            else: wildcards.update(globs)
        if client == 'Shadowrocket':
            # Use the documented common subset; advanced syntax is reported separately.
            missing += ['DOMAIN-WILDCARD,' + v for v in sorted(wildcards)]
            wildcards = set()
        if client == 'Quantumult-X':
            return ([f'host-keyword,{v},reject' for v in keywords] +
                    [f'host-wildcard,{v},reject' for v in sorted(wildcards)], missing)
        return ([f'DOMAIN-KEYWORD,{v}' for v in keywords] +
                [f'DOMAIN-WILDCARD,{v}' for v in sorted(wildcards)], missing)


def load(path=None):
    from build import STATE
    return Rules((path or STATE / 'pcdn.txt').read_text('utf-8-sig'))


def prepare(rows, rules):
    from build import compact
    exact, suffix = set(rules.values['DOMAIN']), set(rules.values['DOMAIN-SUFFIX'])
    removed = {}
    for row in rows:
        ex = {d for d in row['exact'] if rules.declared_match(d)}
        su = {d for d in row['suffix'] if rules.declared_match(d, suffix=True)}
        row['exact'].difference_update(ex); row['suffix'].difference_update(su)
        exact.update(ex); suffix.update(su)
        if ex or su: removed[row['output_name']] = {'exact': len(ex), 'suffix': len(su), 'total': len(ex) + len(su)}
    ex, su = compact(exact, suffix)
    rows.append({'name': 'pcdn', 'output_name': 'pcdn', 'categories': ['PCDN'], 'exact': set(ex), 'suffix': set(su)})
    return {'input_rules': sum(map(len, rules.values.values())),
            'input_types': {k: len(v) for k, v in rules.values.items()},
            'removed_from_other_rulesets': sum(v['total'] for v in removed.values()),
            'affected_rulesets': len(removed), 'removed_by_ruleset': removed,
            'domain_rules': len(ex) + len(su),
            'empty_rulesets': [r['output_name'] for r in rows if not r['exact'] and not r['suffix']],
            'precedence': 'pcdn before broad direct or platform rules',
            'deduplication': 'explicit exact/suffix rules only; keyword or regex matches do not infer ownership',
            'broad_match_examples': [d for d in ['ipcdn.apple.com','tripcdn.cn','dmcdn.net','keepcdn.com'] if rules.matches(d)]}


def render(root, rules, report):
    from build import CLIENTS, write_if_changed
    report['client_coverage'] = {}
    for client in CLIENTS:
        extra, missing = rules.text_extra(client) if client != 'sing-box' else (rules.singbox_extra(), [])
        info = {'unrepresented': missing}
        if client in {'Mihomo', 'Stash'}:
            source = json.loads((root / 'sing-box' / 'pcdn.json').read_text('utf-8'))['rules'][0]
            domains = ([f'DOMAIN,{v}' for v in source.get('domain', [])] +
                       [f'DOMAIN-SUFFIX,{v}' for v in source.get('domain_suffix', [])])
            payload = domains + extra
            content = 'payload:\n' + ''.join('  - ' + json.dumps(v, ensure_ascii=False) + '\n' for v in payload)
            for filename in ('pcdn.yaml', 'pcdn-extra.yaml'):
                write_if_changed(root / client / filename, content.encode())
            info.update({'primary': 'pcdn.yaml', 'aliases': ['pcdn-extra.yaml'],
                         'domain_only': 'pcdn.mrs', 'mrs_domain_rules': report['domain_rules'],
                         'additional_rules': len(extra), 'total': len(payload)})
        elif client == 'Egern':
            path = root / client / 'pcdn.yaml'
            content = path.read_text('utf-8')
            for key, values in extra.items():
                content += key + '_set:\n' + ''.join('  - ' + json.dumps(v) + '\n' for v in values)
            write_if_changed(path, content.encode())
            info.update({'total': report['domain_rules'] + sum(map(len, extra.values()))})
        elif client == 'sing-box':
            info.update({'total': report['domain_rules'] + sum(map(len, extra.values()))})
        else:
            ext = CLIENTS[client]; path = root / client / ('pcdn' + ext)
            content = path.read_text('utf-8') + ''.join(v + '\n' for v in extra)
            write_if_changed(path, content.encode())
            info.update({'total': report['domain_rules'] + len(extra)})
        report['client_coverage'][client] = info
    write_if_changed(root / '.ruleset' / 'pcdn-report.json', (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
