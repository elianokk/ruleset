"""Read passive host lists. No site code is executed or extracted to disk."""
import codecs
import hashlib
import io
import ipaddress
import json
import re
import tarfile
from urllib.parse import urlsplit

from build import (BuildError, CACHE, DOMAIN_RE, ROOT, RULE_DOMAIN_RE,
                   compact, valid_revision, write_if_changed)

ROUTES = ('LAN', 'PrivateTracker', 'STUN')
PT = 'pt-plugins/PT-depiler'
# PT-depiler d2ad8e31, src/packages/site/definitions/vultu.ts:64 lists the root.
# Hold the new suffix pending review of the Vultr spelling match and subdomain scope.
PT_HOLD = {'vultu.org'}
LOWE = 'https://pgl.yoyo.org/adservers/serverlist.php?hostformat=hosts&showintro=1&mimetype=plaintext'
FEEDS = {'peter-lowe.hosts': LOWE, 'peter-lowe-tracking.hosts': LOWE + '&onlytrackers=1'}
LICENSE = ROOT/'licenses/pt-depiler-MIT.txt'
LOCK = CACHE/'network-lock.json'
LAN_SOURCE = ROOT/'.ruleset/lan.txt'
LAN_REPORT = ROOT/'.ruleset/lan-report.json'
# A short link, business console or push SDK can also be marked as a tracker.
# Hold these exact additions for review. Do not grant blanket suffix exceptions.
HOLD = {'t.co', 'cs.co', 'cdn.onesignal.com', 'cdn.branch.io', 'ads.bing.com', 'ads.twitter.com',
        'ads.linkedin.com', 'advertising.amazon.de', 'marketo.com', 'ipstack.com',
        'mixpanel.com', 'c.apple.com', 'target.microsoft.com', 'gotraffic.net'}


def domain(value):
    if not DOMAIN_RE.fullmatch(value) or value.rsplit('.', 1)[-1].isdigit():
        raise BuildError('Invalid host in network source: ' + repr(value))
    return value


def lan_domain(value):
    value = value.strip().lower().rstrip('.')
    if not RULE_DOMAIN_RE.fullmatch(value):
        raise BuildError('LAN: invalid host ' + repr(value))
    return value


def parse_lan():
    if not LAN_SOURCE.is_file():
        raise BuildError(f'LAN source is missing: {LAN_SOURCE}')
    exact, suffix, cidrs = set(), set(), set()
    data = LAN_SOURCE.read_bytes()
    for number, raw in enumerate(data.decode('utf-8-sig').splitlines(), 1):
        line = raw.split('#', 1)[0].strip()
        if not line:
            continue
        parts = [part.strip() for part in line.split(',')]
        if len(parts) < 2:
            raise BuildError(f'LAN source line {number}: missing value')
        kind, value = parts[0].upper(), parts[1]
        if kind in {'DOMAIN', 'DOMAIN-SUFFIX'}:
            if len(parts) != 2:
                raise BuildError(f'LAN source line {number}: domain options are not supported')
            host = lan_domain(value)
            target = exact if kind == 'DOMAIN' else suffix
            if host in target:
                raise BuildError(f'LAN source line {number}: duplicate {kind} {host}')
            target.add(host)
            continue
        if kind in {'IP-CIDR', 'IP-CIDR6'}:
            if len(parts) not in {2, 3} or (len(parts) == 3 and parts[2].lower() != 'no-resolve'):
                raise BuildError(f'LAN source line {number}: invalid IP options')
            try:
                network = ipaddress.ip_network(value, strict=True)
            except ValueError as exc:
                raise BuildError(f'LAN source line {number}: invalid CIDR {value!r}') from exc
            if (kind == 'IP-CIDR') != (network.version == 4):
                raise BuildError(f'LAN source line {number}: IP family does not match {kind}')
            if network in cidrs:
                raise BuildError(f'LAN source line {number}: duplicate CIDR {network.with_prefixlen}')
            cidrs.add(network)
            continue
        raise BuildError(f'LAN source line {number}: unsupported rule type {parts[0]!r}')
    if not exact and not suffix and not cidrs:
        raise BuildError('LAN source is empty')
    ordered_cidrs = [net.with_prefixlen for net in sorted(cidrs, key=ipaddress.get_mixed_type_key)]
    report = {
        'source': '.ruleset/lan.txt',
        'sha256': hashlib.sha256(data).hexdigest(),
        'upstream_private_used': False,
        'exact': len(exact),
        'suffix': len(suffix),
        'ip_cidr': len(ordered_cidrs),
        'ip_cidr4': sum(net.version == 4 for net in cidrs),
        'ip_cidr6': sum(net.version == 6 for net in cidrs),
    }
    write_if_changed(LAN_REPORT, (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    return exact, suffix, ordered_cidrs, report


def parse_hosts(data, url):
    text = data.decode('utf-8-sig')
    hosts = set()
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        parts = line.split()
        if len(parts) != 2 or parts[0] != '127.0.0.1':
            raise BuildError(f'Peter Lowe: invalid hosts line {n}')
        host = domain(parts[1].lower())
        if host in hosts:
            raise BuildError('Peter Lowe: duplicate host ' + host)
        hosts.add(host)
    if (not hosts or re.findall(r'^# entries:[ \t]+(\d+)$', text, re.M) != [str(len(hosts))]
            or re.findall(r'^# this URL:[ \t]+(\S+)$', text, re.M) != [url]):
        raise BuildError('Peter Lowe: wrong feed or incomplete download')
    return hosts


def parse_feeds(files):
    ads, trackers = (parse_hosts(files[f], url) for f, url in FEEDS.items())
    if len(ads) < 3000 or len(trackers) < 1000 or not trackers < ads:
        raise BuildError('Peter Lowe: check sizes and tracker subset before publishing')
    return ads, trackers


def private_hosts(src):
    # PT-depiler stores current mirrors in either plain text or ROT13.
    kinds = re.findall(r'^  type: "(\w+)",', src, re.M)
    if kinds == ['public']:
        return None
    if kinds != ['private']:
        raise BuildError('PT-depiler: unsupported site type')
    dead = re.findall(r'^\s*isDead:\s*(.*?),', src, re.M)
    if 'isDead:' in src and not dead:
        raise BuildError('PT-depiler: unsupported site status')
    if dead == ['true']:
        return None
    if dead not in ([], ['false']):
        raise BuildError('PT-depiler: invalid status')
    fields = re.findall(r'^  (urls|trackerUrls): \[(.*?)\],', src, re.M | re.S)
    names = [name for name, _ in fields]
    if (names.count('urls') != 1 or names.count('trackerUrls') > 1
            or len(fields) != len(re.findall(r'^\s*(?:urls|trackerUrls):', src, re.M))):
        raise BuildError('PT-depiler: unsupported URL field')
    result = set()
    for _, body in fields:
        body = re.sub(r'(?<=,)\s*//[^\n]*', '', body)
        for url in json.loads('[' + body.strip().removesuffix(',') + ']'):
            if not isinstance(url, str):
                raise BuildError('PT-depiler: expected a URL string')
            if url.startswith(('uggc:', 'uggcf:')):
                url = codecs.decode(url, 'rot13')
            try:
                parts = urlsplit(url)
                _ = parts.port  # urlsplit defers port validation until access.
            except ValueError as exc:
                raise BuildError('PT-depiler: invalid URL') from exc
            if parts.scheme not in ('http', 'https') or not parts.hostname or parts.username is not None:
                raise BuildError('PT-depiler: invalid URL')
            result.add(domain(parts.hostname))
    if not result:
        raise BuildError('PT-depiler: empty site')
    return sorted(result)


def parse_archive(raw):
    sites, license_text = {}, None
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            path = entry.name.partition('/')[2]
            if path == 'LICENSE':
                license_text = archive.extractfile(entry).read().replace(b'\r\n', b'\n')
            elif re.fullmatch(r'src/packages/site/definitions/[^/]+\.ts', path):
                try:
                    hosts = private_hosts(archive.extractfile(entry).read().decode())
                except (ValueError, BuildError) as exc:
                    raise BuildError(f'{path}: {exc}') from exc
                if hosts:
                    sites[path.split('/')[-1]] = hosts
    if len(sites) < 220 or not license_text or not license_text.startswith(b'MIT License'):
        raise BuildError('PT-depiler: check definitions or license')
    if LICENSE.exists() and license_text != LICENSE.read_bytes():
        raise BuildError('Review updated PT-depiler license')
    return sites, license_text


def encoded(data):
    return (json.dumps(data, indent=2, sort_keys=True) + '\n').encode()


def _read_lock():
    lock = json.loads(LOCK.read_bytes())
    if (not isinstance(lock, dict) or lock.get('feeds') != FEEDS or lock.get('pt') != PT
            or not valid_revision(lock.get('commit'))):
        raise BuildError('Network source identity or revision mismatch')
    counts = lock.get('counts')
    if (not isinstance(counts, dict) or counts.keys() != {'ads', 'trackers', 'sites', 'site_hosts'}
            or any(type(count) is not int or count <= 0 for count in counts.values())):
        raise BuildError('Invalid network source counts')
    return lock


def _network_counts(ads, trackers, sites):
    hosts = {domain(host) for group in sites.values() for host in group}
    return hosts, {'ads': len(ads), 'trackers': len(trackers), 'sites': len(sites), 'site_hosts': len(hosts)}


def _digests(files):
    return {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}


def _network_report(lock, hosts):
    # Holds are derived from the current hosts and policy, never from a cached report.
    report = lock.copy()
    report.pop('private_tracker_held', None)
    if held := sorted(hosts & PT_HOLD):
        report['private_tracker_held'] = held
    return report


def sync(fetch):
    previous = _read_lock() if LOCK.exists() else {}
    files = {f: fetch(url).replace(b'\r\n', b'\n') for f, url in FEEDS.items()}
    ads, trackers = parse_feeds(files)
    commit = json.loads(fetch(f'https://api.github.com/repos/{PT}/commits/master'))['sha']
    if not valid_revision(commit):
        raise BuildError('Invalid PT-depiler revision')
    if commit == previous.get('commit') and LICENSE.is_file() and (CACHE/'pt-sites.json').is_file():
        # The commit is immutable. Read the pinned extraction only after validating its digest.
        saved = (CACHE/'pt-sites.json').read_bytes()
        if hashlib.sha256(saved).hexdigest() != previous['sha256']['pt-sites.json']:
            raise BuildError('PT-depiler: cached sites differ from pinned revision')
        sites, license_text = json.loads(saved), LICENSE.read_bytes()
    else:
        sites, license_text = parse_archive(fetch(f'https://codeload.github.com/{PT}/tar.gz/{commit}'))
    files['pt-sites.json'] = encoded(sites)
    hosts, counts = _network_counts(ads, trackers, sites)
    for key, count in counts.items():
        if previous and count < previous['counts'][key] * .90:
            raise BuildError('Network source shrank over 10%: ' + key)
    lock = {'feeds': FEEDS, 'pt': PT, 'commit': commit, 'counts': counts,
            'sha256': _digests(files)}
    for f, data in files.items():
        write_if_changed(CACHE/f, data)
    write_if_changed(LICENSE, license_text)
    write_if_changed(LOCK, encoded(lock))
    return _network_report(lock, hosts)


def snapshot():
    lock = _read_lock()
    files = {f: (CACHE/f).read_bytes() for f in [*FEEDS, 'pt-sites.json']}
    if lock.get('sha256') != _digests(files):
        raise BuildError('Network source snapshot mismatch')
    ads, trackers = parse_feeds(files)
    sites = json.loads(files['pt-sites.json'])
    hosts, counts = _network_counts(ads, trackers, sites)
    if lock['counts'] != counts:
        raise BuildError('Network source count mismatch')
    # LAN is a repository-owned source. Keep its digest in the build snapshot
    # so a published manifest cannot silently drift from Lan.list. It is not
    # derived from the upstream `private` PT category.
    lan_report = parse_lan()[3]
    return ads, trackers, hosts, dict(_network_report(lock, hosts), lan=lan_report)


def route_values(source, hosts, dead):
    lan_exact, lan_suffix, lan_cidrs, lan_report = parse_lan()
    exact, suffix = set(), set()
    for rid in source.resolve('category-stun'):
        rule = source.rules[rid]
        if rule.kind not in ('full', 'domain'):
            raise BuildError('Review new STUN rule type: ' + rule.kind)
        (exact if rule.kind == 'full' else suffix).add(domain(rule.value))
    if len(exact | suffix) < 300:
        raise BuildError('STUN source unexpectedly small')
    return {
        'LAN': (sorted(lan_exact), sorted(lan_suffix), lan_cidrs, lan_report),
        'STUN': (*compact(exact - dead, suffix - dead), set(), None),
        'PrivateTracker': (*compact(set(), hosts - dead - PT_HOLD), set(), None),
    }


def add_routes(rows, source, hosts, dead):
    if {r['name'].casefold() for r in rows} & {n.casefold() for n in ROUTES}:
        raise BuildError('Duplicate optional route')
    reports = route_values(source, hosts, dead)
    for name, (exact, suffix, ip_cidr, _) in reports.items():
        rows.append({'name': name, 'output_name': name, 'categories': ['Connectivity'],
                     'routing': 'direct', 'exact': set(exact), 'suffix': set(suffix),
                     'ip_cidr': set(ip_cidr)})
    return reports['LAN'][3]
