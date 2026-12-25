"""Resolver connections and DNS policies are distinct. Never route by a DNS hint."""
import hashlib
import ipaddress
import json
import re
from build import (BuildError, CACHE, ROOT, STATE, RULE_DOMAIN_RE, compact, compile_mrs,
                   compile_srs, valid_revision, write_if_changed)

FILES = {'DNS Accelerate CN': ('dnsmasq-china.conf', 90000),
         'Apple DNS CN': ('apple.china.conf', 100), 'Google DNS CN': ('google.china.conf', 70),
         'DNS Hijacking': ('bogus-nxdomain.china.conf', 80)}
SOURCE = 'felixonmars/dnsmasq-china-list'
# Public resolver IPs identify a destination, not the encryption protocol.
PUBLIC_RESOLVERS = {
    'Google': ['8.8.8.8/32', '8.8.4.4/32', '2001:4860:4860::8888/128', '2001:4860:4860::8844/128'],
    'Cloudflare': ['1.1.1.1/32', '1.0.0.1/32', '2606:4700:4700::1111/128', '2606:4700:4700::1001/128'],
}
INTERNATIONAL = [ip for values in PUBLIC_RESOLVERS.values() for ip in values] + [
    '9.9.9.9/32', '149.112.112.112/32', '2620:fe::fe/128', '2620:fe::9/128']
# https://dns.yandex.com/ explicitly pairs the same three hosts with 443 and 853.
YANDEX_TLS = {f'{mode}.dot.dns.yandex.net' for mode in ('common', 'family', 'safe')}
INTERNATIONAL += ['77.88.8.8/32', '77.88.8.88/32', '77.88.8.7/32']
# The alternate DNS addresses are not assumed to support either encrypted protocol.
RESOLVER_ONLY = ['77.88.8.1/32', '77.88.8.2/32', '77.88.8.3/32',
                 '2a02:6b8::feed:ff/128', '2a02:6b8::feed:a11/128', '2a02:6b8::feed:bad/128',
                 '2a02:6b8:0:1::feed:ff/128', '2a02:6b8:0:1::feed:a11/128', '2a02:6b8:0:1::feed:bad/128']
DNS_IPS = {'DNS CN': ['119.29.29.29/32', '180.184.1.1/32', '180.184.2.2/32', '223.5.5.5/32', '223.6.6.6/32',
                      '2400:3200::1/128', '2400:3200:baba::1/128', '2402:4e00::/128', '2402:4e00:1::/128'],
           'DNS Intl': INTERNATIONAL + RESOLVER_ONLY, 'DoT': INTERNATIONAL, 'DoH': INTERNATIONAL}
DOT = {'dns.google', 'one.one.one.one', 'dns.quad9.net'} | YANDEX_TLS


def endpoints(rows):
    index = {r['name']: r for r in rows}
    doh = index['DoH']
    cn = index['DNS CN']
    if not DOT <= doh['exact'] or cn['exact'] & doh['exact']:
        raise BuildError('Review regional DNS CN / DoH endpoint changes')
    for row in (cn, doh):
        row.setdefault('ip_cidr', set()).update(DNS_IPS[row['name']])
    for name, hosts, suffix in [('DNS Intl', doh['exact'], doh['suffix']), ('DoT', DOT, set())]:
        if name in index:
            raise BuildError('duplicate DNS route: ' + name)
        rows.append({'name': name, 'output_name': name, 'categories': ['DNS services'],
                     'routing': 'proxy', 'exact': set(hosts), 'suffix': set(suffix),
                     'ip_cidr': set(DNS_IPS.get(name, []))})


def parse(name, raw):
    filename, minimum = FILES[name]
    result = set()
    for number, line in enumerate(raw.decode('utf-8-sig').splitlines(), 1):
        line = line.partition('#')[0].strip()
        if not line:
            continue
        domain = None
        if name == 'DNS Hijacking':
            if not line.startswith('bogus-nxdomain='):
                raise BuildError(f'{filename}:{number} invalid DNS policy')
            address = line.partition('=')[2]
        else:
            match = re.fullmatch(r'server=/([^/]+)/([^/]+)', line)
            if not match or not RULE_DOMAIN_RE.fullmatch(match[1].lower()):
                raise BuildError(f'{filename}:{number} invalid DNS policy')
            domain, address = match[1].lower(), match[2]
        try:
            ip = ipaddress.ip_address(address)
        except ValueError as exc:
            raise BuildError(f'{filename}:{number} invalid DNS address: {address!r}') from exc
        result.add(domain or str(ip))
    if len(result) < minimum:
        raise BuildError(f'{filename} has only {len(result)} entries')
    return result


def sync(fetch):
    commit = json.loads(fetch(f'https://api.github.com/repos/{SOURCE}/commits/master')).get('sha')
    if not valid_revision(commit):
        raise BuildError('invalid dnsmasq revision')
    pending = {}
    for name, (filename, _) in FILES.items():
        remote = 'accelerated-domains.china.conf' if name == 'DNS Accelerate CN' else filename
        raw = fetch(f'https://raw.githubusercontent.com/{SOURCE}/{commit}/{remote}')
        values = parse(name, raw)
        path = CACHE / filename
        if path.exists() and len(values) < .90 * len(parse(name, path.read_bytes())):
            raise BuildError('DNS source shrank over 10%: ' + filename)
        pending[path] = raw
    for path, data in pending.items():
        write_if_changed(path, data)
    lock = {'commit': commit, 'repository': SOURCE,
            'sha256': {p.name: hashlib.sha256(raw).hexdigest() for p, raw in pending.items()}}
    write_if_changed(CACHE/'dns-policy-lock.json', (json.dumps(lock, indent=2)+'\n').encode())
    return lock


def policy_values(name, blockers):
    filename, _ = FILES[name]
    raw = (CACHE/filename).read_bytes()
    lock = json.loads((CACHE/'dns-policy-lock.json').read_text('utf-8'))
    if (not isinstance(lock, dict) or lock.get('repository') != SOURCE
            or not valid_revision(lock.get('commit')) or not isinstance(lock.get('sha256'), dict)
            or hashlib.sha256(raw).hexdigest() != lock['sha256'].get(filename)):
        raise BuildError('DNS policy snapshot mismatch: ' + filename)
    values = parse(name, raw)
    if name == 'DNS Hijacking':
        return sorted(values)
    # Drop explicit advertising/telemetry hosts, including those present in
    # Apple's and Google's source. DNS resolution never overrides a REJECT.
    from business_allow import load
    from build import ancestors
    business, _ = load()
    # Do not force the resolver for mandatory exceptions or their direct
    # parents (e.g. doubleclick.net) via the optional vendor overrides.
    if name in {'Apple DNS CN', 'Google DNS CN'}:
        values.difference_update(p for d in business for p in [d, *ancestors(d)])
    filtered = {d for d in values if not any(b.declared_match(d) for b in blockers)}
    return compact(set(), filtered)[1]


def publish(blockers, mihomo, singbox, skip_compile=False):
    directory = ROOT / 'DNS'
    directory.mkdir(exist_ok=True)
    report = {}
    for name in FILES:
        values = policy_values(name, blockers)
        if name == 'DNS Hijacking':
            data = ''.join('bogus-nxdomain=' + x + '\n' for x in values)
            write_if_changed(directory/(name+'.conf'), data.encode())
            report[name] = {'answers': len(values), 'files': [name+'.conf']}
            continue
        data = (json.dumps({'version': 2, 'rules': [{'domain_suffix': values}]}, indent=2)+'\n').encode()
        write_if_changed(directory/(name+'.json'), data)
        write_if_changed(directory/(name+'.txt'), ''.join('+.'+v+'\n' for v in values).encode())
        if not skip_compile:
            for ext, compiler, binary in [('.mrs', compile_mrs, mihomo), ('.srs', compile_srs, singbox)]:
                path = directory/(name+ext)
                compiler(binary, name, [], values, path)
        report[name] = {'suffixes': len(values), 'files': [name+ext for ext in ('.txt','.json','.mrs','.srs')]}
    if not skip_compile:
        for record in report.values():
            record['sha256'] = {f: hashlib.sha256((directory/f).read_bytes()).hexdigest() for f in record['files']}
    write_if_changed(STATE/'dns-policy-report.json', (json.dumps(report, indent=2)+'\n').encode())
    return report
