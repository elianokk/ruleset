from pathlib import Path
from dataclasses import dataclass
import json
import re


@dataclass(frozen=True)
class Rule:
    id: str
    source: str
    line: int
    kind: str
    value: str
    attrs: tuple
    comment: str
    raw: str


class Source:
    def __init__(self, root):
        self.root = Path(root)
        self.rules = {}
        self.direct = {}
        self.includes = {}
        self.errors = []
        for p in sorted(self.root.iterdir()):
            if not p.is_file():
                continue
            self.direct.setdefault(p.name, [])  # Earlier files can already reference this tag via &.
            self.includes[p.name] = []
            context = ''
            for lineno, text in enumerate(p.read_text('utf-8-sig').splitlines(), 1):
                body, _, inline = text.partition('#')
                body = body.strip()
                if not body:
                    if inline.strip():
                        context = inline.strip()
                    continue
                bits = body.split()
                head = bits[0]
                attrs = tuple(sorted(b[1:] for b in bits[1:] if b.startswith('@')))
                affiliations = [b[1:] for b in bits[1:] if b.startswith('&')]
                if head.startswith('include:'):
                    self.includes[p.name].append((head[8:], attrs, lineno))
                    continue
                kind, value = head.split(':', 1) if ':' in head else ('domain', head)
                if kind not in ('domain', 'full', 'regexp', 'keyword'):
                    self.errors.append({'source': p.name, 'line': lineno, 'error': 'unknown type', 'raw': text})
                    continue
                if kind in ('domain', 'full'):
                    try:
                        value = value.rstrip('.').lower().encode('idna').decode('ascii')
                    except Exception as e:
                        self.errors.append({'source': p.name, 'line': lineno, 'error': str(e), 'raw': text})
                        continue
                    if '/' in value or not value or any(
                        not re.fullmatch(r'[a-z0-9_](?:[a-z0-9_-]{0,62})', label)
                        for label in value.split('.')
                    ):
                        self.errors.append({'source': p.name, 'line': lineno, 'error': 'invalid domain', 'raw': text})
                        continue
                rid = p.name + ':' + str(lineno)
                self.rules[rid] = Rule(rid, p.name, lineno, kind, value, attrs, inline.strip() or context, text)
                self.direct[p.name].append(rid)
                for a in affiliations:
                    self.direct.setdefault(a, []).append(rid)
        self._cache = {}
        for n in self.direct:
            self.resolve(n)

    def resolve(self, name, stack=()):
        if name in self._cache:
            return self._cache[name]
        if name in stack:
            raise ValueError('include cycle ' + str(stack + (name,)))
        if name not in self.direct:
            raise ValueError('missing include ' + name)
        result = set(self.direct[name])
        for child, attrs, line in self.includes.get(name, []):
            rules = self.resolve(child, stack + (name,))
            for rid in rules:
                actual = self.rules[rid].attrs
                if all((a[1:] not in actual) if a.startswith('-') else (a in actual) for a in attrs):
                    result.add(rid)
        self._cache[name] = frozenset(result)
        return self._cache[name]

    def closure(self, name):
        out = set()

        def walk(n):
            if n in out:
                return
            out.add(n)
            for child, _, _ in self.includes.get(n, []):
                walk(child)

        walk(name)
        return out

    def select(self, tags=(), domains=(), mode='all'):
        if mode not in ('all', 'intl', 'expat', 'native'):
            raise ValueError(f'Unknown region selector: {mode!r}')
        out = set()
        for tag in tags:
            if tag in self.direct:
                out.update(self.resolve(tag))
        for domain in domains:
            for rid, r in self.rules.items():
                if r.kind in ('domain', 'full') and (r.value == domain or r.value.endswith('.' + domain)):
                    out.add(rid)
        if mode == 'intl':
            out = {i for i in out if 'cn' not in self.rules[i].attrs}
        if mode == 'expat':
            out = {i for i in out if '!cn' in self.rules[i].attrs}
        if mode == 'native':
            out = {i for i in out if '!cn' not in self.rules[i].attrs}
        return out


if __name__ == '__main__':
    import os

    default = Path(__file__).resolve().parents[1] / '.ruleset/cache/v2fly'
    root = Path(os.environ.get('RULESET_DLC_DIR', default))
    s = Source(root / 'data')
    print(json.dumps({
        'tags': len(s.direct),
        'raw_rules': len(s.rules),
        'parse_errors': s.errors,
        'cn_rules': len(s.resolve('geolocation-cn')),
        'intl_rules': len(s.resolve('geolocation-!cn')),
        'expat_rules': len(s.resolve('category-cn-expat')),
    }, ensure_ascii=False, indent=2))
