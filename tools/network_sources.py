"""Read passive host lists. No site code is executed or extracted to disk."""
import codecs
import hashlib
import io
import json
import re
import tarfile
from urllib.parse import urlsplit

from build import BuildError, CACHE, DOMAIN_RE, ROOT, compact, write_if_changed

ROUTES = ('PrivateTracker', 'STUN')
PT = 'pt-plugins/PT-depiler'
LOWE = 'https://pgl.yoyo.org/adservers/serverlist.php?hostformat=hosts&showintro=1&mimetype=plaintext'
FEEDS = {'peter-lowe.hosts': LOWE, 'peter-lowe-tracking.hosts': LOWE + '&onlytrackers=1'}
LICENSE = ROOT/'licenses/pt-depiler-MIT.txt'
LOCK = CACHE/'network-lock.json'
# A short link, business console or push SDK can also be marked as a tracker.
# Hold these exact additions for review. Do not grant blanket suffix exceptions.
HOLD = {'t.co', 'cs.co', 'cdn.onesignal.com', 'cdn.branch.io', 'ads.bing.com', 'ads.twitter.com',
        'ads.linkedin.com', 'advertising.amazon.de', 'marketo.com', 'ipstack.com',
        'mixpanel.com', 'c.apple.com', 'target.microsoft.com', 'gotraffic.net'}


def domain(value):
    if not DOMAIN_RE.fullmatch(value) or value.rsplit('.', 1)[-1].isdigit():
        raise BuildError('Invalid host in network source: ' + repr(value))
    return value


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
    if [k for k, _ in fields].count('urls') != 1 or len(fields) != len(re.findall(r'^\s*(?:urls|trackerUrls):', src, re.M)):
        raise BuildError('PT-depiler: unsupported URL field')
    result = set()
    for _, body in fields:
        body = re.sub(r'(?<=,)\s*//[^\n]*', '', body)
        for url in json.loads('[' + body.strip().removesuffix(',') + ']'):
            if url.startswith(('uggc:', 'uggcf:')):
                url = codecs.decode(url, 'rot13')
            parts = urlsplit(url)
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


def sync(fetch):
    previous = json.loads(LOCK.read_bytes()) if LOCK.exists() else {}
    files = {f: fetch(url).replace(b'\r\n', b'\n') for f, url in FEEDS.items()}
    ads, trackers = parse_feeds(files)
    commit = json.loads(fetch(f'https://api.github.com/repos/{PT}/commits/master'))['sha']
    if not re.fullmatch('[a-f0-9]{40}', commit):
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
    counts = {'ads': len(ads), 'trackers': len(trackers), 'sites': len(sites),
              'site_hosts': len(set().union(*sites.values()))}
    for key, count in counts.items():
        if count < previous.get('counts', {}).get(key, 0) * .90:
            raise BuildError('Network source shrank over 10%: ' + key)
    lock = {'feeds': FEEDS, 'pt': PT, 'commit': commit, 'counts': counts,
            'sha256': {f: hashlib.sha256(data).hexdigest() for f, data in files.items()}}
    for f, data in files.items():
        write_if_changed(CACHE/f, data)
    write_if_changed(LICENSE, license_text)
    write_if_changed(LOCK, encoded(lock))
    return lock


def snapshot():
    lock = json.loads(LOCK.read_bytes())
    files = {f: (CACHE/f).read_bytes() for f in [*FEEDS, 'pt-sites.json']}
    if lock['sha256'] != {f: hashlib.sha256(data).hexdigest() for f, data in files.items()}:
        raise BuildError('Network source snapshot mismatch')
    ads, trackers = parse_feeds(files)
    sites = json.loads(files['pt-sites.json'])
    hosts = {domain(h) for group in sites.values() for h in group}
    if lock['counts'] != {'ads': len(ads), 'trackers': len(trackers), 'sites': len(sites), 'site_hosts': len(hosts)}:
        raise BuildError('Network source count mismatch')
    return ads, trackers, hosts, lock


def route_values(source, hosts, dead):
    exact, suffix = set(), set()
    for rid in source.resolve('category-stun'):
        rule = source.rules[rid]
        if rule.kind not in ('full', 'domain'):
            raise BuildError('Review new STUN rule type: ' + rule.kind)
        (exact if rule.kind == 'full' else suffix).add(domain(rule.value))
    if len(exact | suffix) < 300:
        raise BuildError('STUN source unexpectedly small')
    return {'STUN': compact(exact - dead, suffix - dead),
            'PrivateTracker': compact(set(), hosts - dead)}


def add_routes(rows, source, hosts, dead):
    if {r['name'].casefold() for r in rows} & {n.casefold() for n in ROUTES}:
        raise BuildError('Duplicate optional route')
    for name, (exact, suffix) in route_values(source, hosts, dead).items():
        rows.append({'name': name, 'output_name': name, 'categories': ['Connectivity'],
                     'routing': 'direct', 'exact': set(exact), 'suffix': set(suffix)})
