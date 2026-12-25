from __future__ import annotations

from collections import Counter
import datetime as dt
from email.utils import parsedate_to_datetime
import hashlib
import html
import ipaddress
import json
import math
import os
import re
import time
import urllib.error
import urllib.request

from build import CACHE, BuildError, valid_revision, valid_sha256, write_if_changed
from network_sources import parse_lan

API_URL = 'https://api.github.com/repos/Loyalsoldier/geoip/commits/release'
RAW_URL = 'https://raw.githubusercontent.com/Loyalsoldier/geoip/{commit}/text/cn.txt'
SNAPSHOT = CACHE / 'loyalsoldier-cn-cidrs.txt'
METADATA = CACHE / 'loyalsoldier-cn-cidrs.json'
MIN_NETWORKS = 4_000
HTTP_ATTEMPTS = 3
HTTP_RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})
HTTP_RETRY_AFTER_CAP = 60.0


def fetch(url: str, *, limit: int) -> bytes:
    headers = {
        'User-Agent': 'elianokk-ruleset/1.0',
        'Accept': ('application/vnd.github+json' if 'api.github.com' in url
                    else 'text/html,application/json,text/plain;q=0.9,*/*;q=0.8'),
        'Accept-Language': 'en-US,en;q=0.8',
        'Cache-Control': 'no-cache',
    }
    if 'api.github.com' in url and os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']

    for attempt in range(HTTP_ATTEMPTS):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=90) as response:
                data = response.read(limit + 1)
            if len(data) > limit:
                raise BuildError(f'IP source exceeds {limit} byte safety limit')
            return data
        except urllib.error.HTTPError as exc:
            with exc:
                if exc.code not in HTTP_RETRYABLE_STATUS or attempt + 1 >= HTTP_ATTEMPTS:
                    raise
                delay = _retry_delay(exc, attempt)
        except OSError as exc:
            if attempt + 1 >= HTTP_ATTEMPTS:
                raise
            delay = _retry_delay(exc, attempt)
        time.sleep(delay)
    raise BuildError(f'unable to fetch IP source: {url}')


def _retry_delay(error, attempt: int) -> float:
    retry_after = (getattr(error, 'headers', None) or {}).get('Retry-After')
    if retry_after:
        try:
            seconds = float(retry_after)
            if math.isfinite(seconds):
                return min(max(seconds, 0.0), HTTP_RETRY_AFTER_CAP)
        except (TypeError, ValueError):
            try:
                target = parsedate_to_datetime(retry_after)
                if target.tzinfo is None:
                    target = target.replace(tzinfo=dt.timezone.utc)
                now = dt.datetime.now(dt.timezone.utc)
                return min(max((target - now).total_seconds(), 0.0), HTTP_RETRY_AFTER_CAP)
            except (TypeError, ValueError, OverflowError):
                pass
    return min(float(2 ** attempt), HTTP_RETRY_AFTER_CAP)


# is_global alone accepts multicast and some IPv4-mapped addresses. Check
# intersections, including special ranges entirely inside a broad candidate.
NON_PUBLIC = tuple(map(ipaddress.ip_network, [*parse_lan()[2], '::ffff:0:0/96',
                                              '2001:2::/48', '2001:db8::/32', '3fff::/20']))


def public_destination(net):
    return (net.prefixlen > 0 and net.network_address.is_global and net.broadcast_address.is_global
            and not any(net.version == reserved.version and net.overlaps(reserved) for reserved in NON_PUBLIC))


def confirmed_mainland_range(net, row):
    sources = row.get('observed', {}).get('regional_sources', {})
    expected = {f'https://rdap.apnic.net/ip/{net}',
                f'https://stat.ripe.net/data/routing-status/data.json?resource={net}',
                f'https://api.routeviews.org/prefix/{net}'}
    if not expected.issubset(row.get('evidence', ())) or len(sources) < 2:
        return False
    for ranges in sources.values():
        cursor = int(net.network_address)
        for _, start, end, country in ranges:
            first, last = ipaddress.ip_address(start), ipaddress.ip_address(end)
            if (country != 'CN' or first.version != net.version or last.version != net.version
                    or first > last or int(first) > cursor):
                return False
            cursor = max(cursor, int(last) + 1)
        if cursor <= int(net.broadcast_address):
            return False
    return True


def national_additions(existing, records):
    """Add only the remaining portions of independently reviewed CN prefixes."""
    prior = list(map(ipaddress.ip_network, existing))
    reviewed = []
    additions = []
    for row in records:
        net = ipaddress.ip_network(row['cidr'])
        parent = ipaddress.ip_network(row['source_cidr'])
        if (row['scope'] != 'mainland-geography-only' or not public_destination(net)
                or net.version != parent.version or not net.subnet_of(parent)
                or not row['reason'].strip() or not row['ids'] or not row['origin_asn']
                or not confirmed_mainland_range(net, row)
                or any(net.version == other.version and net.overlaps(other) for other in reviewed)):
            raise BuildError(f'Invalid or overlapping mainland CIDR review: {net}')
        reviewed.append(net)
        pending = [net]
        for old in prior:
            if old.version != net.version or not net.overlaps(old):
                continue
            remaining = []
            for part in pending:
                if not part.overlaps(old):
                    remaining.append(part)
                elif old.subnet_of(part):
                    remaining.extend(part.address_exclude(old))
            pending = remaining
            if not pending:
                break
        additions.extend(pending)
    return [str(net) for net in sorted(additions, key=lambda net: (net.version, net))]


def parse_cidrs(text: str, *, min_networks: int = MIN_NETWORKS) -> tuple[list[str], dict]:
    networks: set[ipaddress._BaseNetwork] = set()
    invalid: list[str] = []
    for number, raw in enumerate(text.lstrip('\ufeff').splitlines(), 1):
        line = raw.split('#', 1)[0].strip()
        if not line:
            continue
        try:
            network = ipaddress.ip_network(line, strict=True)
        except ValueError:
            invalid.append(f'{number}:{line[:100]}')
            continue
        if not public_destination(network):
            raise BuildError(f'China CIDR source includes a non-public destination at line {number}: {network}')
        networks.add(network)
    if invalid:
        raise BuildError(f'China CIDR source contains {len(invalid)} invalid/non-canonical lines; first: {invalid[:5]}')
    if len(networks) < min_networks:
        raise BuildError(f'China CIDR source too small: {len(networks)} networks; minimum is {min_networks}')
    if not any(n.version == 4 for n in networks) or not any(n.version == 6 for n in networks):
        raise BuildError('China CIDR source must contain both IPv4 and IPv6')
    ordered = sorted(networks, key=lambda n: (n.version, int(n.network_address), n.prefixlen))
    stats = {
        'network_count': len(ordered),
        'ipv4_count': sum(n.version == 4 for n in ordered),
        'ipv6_count': sum(n.version == 6 for n in ordered),
        'sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
    }
    return [n.with_prefixlen for n in ordered], stats


def _check_snapshot_age(info, label):
    try:
        fetched_at = dt.datetime.fromisoformat(info.get('fetched_at_utc'))
        age = dt.datetime.now(dt.timezone.utc) - fetched_at
    except (TypeError, ValueError) as exc:
        raise BuildError(f'{label} has an invalid fetch timestamp') from exc
    if age < dt.timedelta(0):
        raise BuildError(f'{label} has a future fetch timestamp')
    if age > dt.timedelta(days=14):
        raise BuildError(f'{label} too old for publishing: {age}')


def _verified_china_snapshot(prior):
    values, stats = parse_cidrs(SNAPSHOT.read_text('utf-8-sig'))
    commit = prior.get('commit')
    if (prior.get('sha256') != stats['sha256'] or not valid_revision(commit)
            or prior.get('source_url') != RAW_URL.format(commit=commit)):
        raise BuildError('China CIDR snapshot does not match its pinned metadata')
    return values, prior | stats | {'mode': 'cached'}


def load_china_cidrs(*, offline: bool = False) -> tuple[list[str], dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    prior = json.loads(METADATA.read_text('utf-8')) if METADATA.exists() else {}
    if offline:
        if not SNAPSHOT.is_file():
            raise BuildError('--offline requested but no successful China CIDR snapshot exists')
        return _verified_china_snapshot(prior)

    failure = None
    for attempt in range(HTTP_ATTEMPTS):
        try:
            revision = json.loads(fetch(API_URL, limit=2_000_000))
            commit = revision.get('sha', '')
            if not valid_revision(commit):
                raise BuildError('Loyalsoldier geoip API returned an invalid commit SHA')
            url = RAW_URL.format(commit=commit)
            raw = fetch(url, limit=10_000_000)
            # Match Path.read_text's universal newlines without altering the saved bytes.
            text = raw.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
            values, stats = parse_cidrs(text)
            old_count = prior.get('network_count')
            if isinstance(old_count, int) and len(values) < old_count * 0.90:
                raise BuildError(f'China CIDR source shrank by more than 10% ({old_count} -> {len(values)}); previous snapshot retained')
            info = stats | {
                'source': 'Loyalsoldier/geoip clash-ipcidr cn set',
                'source_url': url,
                'repository': 'https://github.com/Loyalsoldier/geoip',
                'commit': commit,
                'fetched_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                'mode': 'fresh',
            }
            write_if_changed(SNAPSHOT, raw)
            write_if_changed(METADATA, (json.dumps(info, ensure_ascii=False, indent=2) + '\n').encode())
            return values, info
        except Exception as exc:
            failure = str(exc)
            if attempt + 1 < HTTP_ATTEMPTS:
                time.sleep(2 ** attempt)
    if SNAPSHOT.is_file():
        values, info = _verified_china_snapshot(prior)
        _check_snapshot_age(info, 'China CIDR snapshot')
        return values, info | {'latest_attempt_error': failure}
    raise BuildError(f'cannot fetch China CIDRs and no valid snapshot exists: {failure}')

# Only client -> service destination lists are accepted here. Egress/webhook
# allowlists, whole cloud ASNs and one-off DNS answers stay out of routing rules.
PLATFORM_SOURCES = (
    {'id': 'kakao-api', 'platform': 'Kakao', 'category': 'Brand Bundles',
     'url': 'https://developers.kakao.com/docs/en/reference/firewall', 'format': 'kakao-api', 'minimum': 16},
    {'id': 'apple-networks', 'platform': 'Apple', 'category': 'Brand Bundles',
     'url': 'https://support.apple.com/en-us/101555', 'format': 'apple-networks', 'minimum': 4},
    {'id': 'apple-push', 'platform': 'APNs', 'category': 'APNs',
     'url': 'https://support.apple.com/en-us/102266', 'format': 'apple-push', 'minimum': 9},
    {'id': 'apple-pay', 'platform': 'Apple Pay', 'category': 'Payments Intl',
     'url': 'https://developer.apple.com/documentation/applepayontheweb/setting-up-your-server.md',
     'format': 'apple-pay', 'minimum': 20},
    {'id': 'google-services', 'platform': 'Google', 'category': 'Brand Bundles',
     'url': 'https://www.gstatic.com/ipranges/goog.json', 'exclude_url': 'https://www.gstatic.com/ipranges/cloud.json',
     'format': 'google-services', 'minimum': 100},
    {'id': 'google-meet', 'platform': 'Google Meet', 'category': 'Communication',
     'url': 'https://support.google.com/a/answer/1279090?hl=en', 'format': 'google-meet', 'minimum': 6},
    {'id': 'aws-chime', 'platform': 'AWS', 'category': 'Brand Services',
     'url': 'https://ip-ranges.amazonaws.com/ip-ranges.json', 'format': 'aws-chime', 'minimum': 2},
    {'id': 'github', 'platform': 'GitHub', 'category': 'Developer',
     'url': 'https://api.github.com/meta', 'format': 'github', 'minimum': 30},
    {'id': 'office', 'platform': 'Microsoft', 'category': 'Brand Bundles',
     'url': 'https://endpoints.office.com/endpoints/worldwide?clientrequestid=8b2058b0-d2e6-4544-a586-3ad2c108284c',
     'format': 'office', 'minimum': 40},
    {'id': 'atlassian', 'platform': 'Atlassian', 'category': 'Brand Bundles',
     'url': 'https://ip-ranges.atlassian.com/', 'format': 'atlassian', 'minimum': 8},
    {'id': 'webex', 'platform': 'Webex', 'category': 'Communication',
     'url': 'https://help.webex.com/en-us/article/WBX000028782/Network-Requirements-for-Webex-Services',
     'format': 'webex', 'minimum': 30},
    {'id': 'zoom-v4', 'platform': 'Zoom', 'category': 'Brand Bundles',
     'url': 'https://assets.zoom.us/docs/ipranges/ZoomMeetings.txt', 'format': 'ipv4', 'minimum': 32},
    {'id': 'zoom-v6', 'platform': 'Zoom', 'category': 'Brand Bundles',
     'url': 'https://assets.zoom.us/docs/ipranges/ZoomMeetings-IPv6.txt', 'format': 'ipv6', 'minimum': 2},
    {'id': 'anthropic-inbound', 'platform': 'Anthropic', 'category': 'AI Intl',
     'url': 'https://platform.claude.com/docs/en/api/ip-addresses',
     'format': 'anthropic-inbound', 'minimum': 2},
    {'id': 'telegram', 'platform': 'Telegram', 'category': 'Social Intl',
     'url': 'https://core.telegram.org/resources/cidr.txt',
     'format': 'cidrs', 'minimum': 5},
    {'id': 'adyen', 'platform': 'Adyen', 'category': 'Payments Intl',
     'url': 'https://docs.adyen.com/ip-ranges.json', 'format': 'adyen', 'minimum': 8},
    {'id': 'stripe-api', 'platform': 'Stripe', 'category': 'Payments Intl',
     'url': 'https://stripe.com/files/ips/ips_api.json',
     'format': 'stripe-api', 'minimum': 20},
)


def google_services(data):
    # Google publishes customer allocations separately. A missing or mismatched
    # exclusion list must never expand this route to all of Google Cloud.
    if not isinstance(data, dict) or not all(isinstance(data.get(k), dict) for k in ('all', 'cloud')):
        raise BuildError('Missing Google service or Cloud snapshot')
    all_ips, cloud = data['all'], data['cloud']
    if not all_ips.get('syncToken') or all_ips['syncToken'] != cloud.get('syncToken'):
        raise BuildError('Google service and Cloud snapshots differ in revision')

    def prefixes(source):
        rows = source.get('prefixes')
        if not isinstance(rows, list) or any(not isinstance(item, dict) for item in rows):
            raise BuildError('Invalid Google IP prefixes')
        networks = []
        for item in rows:
            keys = item.keys() & {'ipv4Prefix', 'ipv6Prefix'}
            if len(keys) != 1:
                raise BuildError('Expected one address family per Google prefix')
            key, = keys
            network = _platform_network(item[key])
            if key != f'ipv{network.version}Prefix':
                raise BuildError(f'Wrong address family in Google {key}')
            networks.append(network)
        return networks

    public, tenants = prefixes(all_ips), prefixes(cloud)
    result = []
    for version in (4, 6):
        ranges = list(ipaddress.collapse_addresses(n for n in public if n.version == version))
        excluded = list(ipaddress.collapse_addresses(n for n in tenants if n.version == version))
        if not ranges or not excluded:
            raise BuildError('Missing IPv4 or IPv6 in Google service or Cloud ranges')
        for tenant in excluded:
            for parent in ranges:
                if tenant.subnet_of(parent):
                    ranges.remove(parent)
                    ranges.extend(parent.address_exclude(tenant))
                    break
            else:
                raise BuildError(f'Cloud allocation outside published Google ranges: {tenant}')
        result.extend(map(str, ranges))
    return result


MICROSOFT_ENDPOINT_SCHEMA = {
    1: {'service_areas': {'Exchange'}, 'categories': {'Optimize'}},
    2: {'service_areas': {'Exchange'}, 'categories': {'Allow'}},
    11: {'service_areas': {'Skype', 'MicrosoftTeams'}, 'categories': {'Optimize'}},
    12: {'service_areas': {'Skype', 'MicrosoftTeams'}, 'categories': {'Allow'}},
    31: {'service_areas': {'SharePoint'}, 'categories': {'Optimize'}},
    46: {'service_areas': {'Common'}, 'categories': {'Allow'}},
    56: {'service_areas': {'Common'}, 'categories': {'Allow'}},
    64: {'service_areas': {'Common'}, 'categories': {'Allow'}},
}


def parse_platform_cidrs(text: str, format: str) -> list[str]:
    try:
        values = _platform_values(text, format)
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise BuildError(f'Invalid {format} IP source: {exc}') from exc
    return validate_networks(values, format)


def _microsoft_addresses(payload, format):
    ids = {11, 12} if format == 'teams' else set(MICROSOFT_ENDPOINT_SCHEMA)
    if not isinstance(payload, list):
        raise BuildError('Microsoft endpoint response is not a list')
    services = {}
    for item in payload:
        if not isinstance(item, dict):
            continue
        endpoint_id = item.get('id')
        if type(endpoint_id) is int and endpoint_id in ids:
            if endpoint_id in services:
                raise BuildError(f'Duplicate Microsoft endpoint ID: {endpoint_id}')
            services[endpoint_id] = item
    if ids != set(services):
        raise BuildError('Microsoft endpoint mapping changed')
    for endpoint_id in sorted(ids):
        item = services[endpoint_id]
        schema = MICROSOFT_ENDPOINT_SCHEMA[endpoint_id]
        if item.get('serviceArea') not in schema['service_areas']:
            raise BuildError(f'Microsoft endpoint {endpoint_id} serviceArea changed')
        if item.get('category') not in schema['categories']:
            raise BuildError(f'Microsoft endpoint {endpoint_id} category changed')
        addresses = item.get('ips')
        if (not isinstance(addresses, list) or not addresses
                or any(not isinstance(value, str) or not value.strip() for value in addresses)
                or len(addresses) != len(set(addresses))):
            raise BuildError(f'Microsoft endpoint {endpoint_id} IP field changed')
    return [v for item in services.values() for v in item['ips']]


def _adyen_addresses(payload):
    prefixes = payload.get('ip_prefixes') if isinstance(payload, dict) else None
    if not isinstance(prefixes, dict):
        raise BuildError('Adyen ip_prefixes missing or invalid')
    values = []
    for version in (4, 6):
        key = f'public_cidr_ipv{version}'
        if version == 6 and key not in prefixes:
            continue
        ranges = prefixes.get(key)
        if not isinstance(ranges, list) or not ranges:
            raise BuildError(f'Adyen {key} missing or empty')
        values.extend(validate_networks(ranges, f'ipv{version}'))
    return values


def _document_addresses(text, format):
    plain = ' '.join(html.unescape(re.sub('<[^>]+>', ' ', text)).split())
    if format == 'webex':
        media = plain.partition('IPv4 Subnets for Media Services ')[2]
        v4, marker, rest = media.partition('IPv6 Address Ranges for Media Services ')
        v6, end, _ = rest.partition('* Azure data centers')
        if not marker or not end or not v4.strip() or not v6.strip():
            raise BuildError('Webex media subnet table changed')
        return [v.rstrip('*') for v in (v4 + ' ' + v6).split()]
    if format == 'apple-networks':
        section = plain.partition('For IPv4, you can allow outbound connections to ')[2].partition('HTTP proxy')[0]
    elif format == 'apple-push':
        marker = 'network ranges on IPv4 or IPv6:'
        section = plain.partition('following ' + marker)[2] or plain.partition('these ' + marker)[2]
        if 'Learn more' not in section:
            raise BuildError('Apple push network section changed')
        section = section.partition('Published Date')[0].partition('Learn more')[0]
    else:
        section, end, _ = plain.partition('Allow access to Meet')[2].partition('meet.turns.goog')
        if not end or 'workspace.turns.goog' not in section:
            raise BuildError('Google Meet media section changed')
    return re.findall(r'(?<![\w.:])[\da-fA-F:.]+/\d{1,3}\b', section)


def _platform_values(text, format):
    if format == 'anthropic-inbound':
        section = re.search(r'<h2\b[^>]*\bid=["\']inbound-ip-addresses["\'][^>]*>.*?(?=<h2\b)', text, re.S | re.I)
        if not section:
            raise BuildError('Anthropic inbound IP section is missing; refusing to use outbound or retired ranges')
        blocks = re.findall(r'<pre\b[^>]*>(.*?)</pre>', section.group(), re.S | re.I)
        if not blocks:
            raise BuildError('Anthropic inbound IP code blocks are missing')
        plain = html.unescape(re.sub(r'<[^>]+>', ' ', ' '.join(blocks)))
        values = re.findall(r'(?<![\w.:])(?:\d{1,3}(?:\.\d{1,3}){3}|[0-9A-Fa-f]*:[0-9A-Fa-f:]+)/\d{1,3}(?![\w/])', plain)
    elif format == 'adyen':
        values = _adyen_addresses(json.loads(text))
    elif format == 'stripe-api':
        obj = json.loads(text)
        values = obj.get('API') if isinstance(obj, dict) else None
        if not isinstance(values, list) or not values:
            raise BuildError('Stripe official API address list is missing or empty')
    elif format in {'apple-networks', 'apple-push', 'google-meet', 'webex'}:
        values = _document_addresses(text, format)
    elif format in {'apple-pay', 'apple-pay-cn'}:
        production = text.partition('Listing 1. Apple Pay IP addresses and domain names for production.')[2].split('```other')
        if len(production) < 2 or '```' not in production[1]:
            raise BuildError('Apple Pay production listing missing')
        global_part, marker, cn = production[1].split('```')[0].partition('cn-apple-pay-gateway.apple.com (China Region)')
        if not marker or 'apple-pay-gateway.apple.com (Global)' not in global_part:
            raise BuildError('Apple Pay gateway missing')
        values = re.findall(r'[\da-fA-F:.]+/\d+', cn if format == 'apple-pay-cn' else global_part + cn)
    elif format == 'google-services':
        values = google_services(json.loads(text))
    elif format == 'aws-chime':
        obj = json.loads(text)
        values = [r[field] for key, field in [('prefixes','ip_prefix'), ('ipv6_prefixes','ipv6_prefix')]
                  for r in obj[key] if r['service'] == 'CHIME_MEETINGS']
    elif format == 'github':
        obj = json.loads(text)
        shared = [_platform_network(v) for v in obj['shared_ingress'] + obj['pages']]
        if not obj['shared_ingress'] or not obj['pages']:
            raise BuildError('GitHub shared endpoint exclusions missing')
        candidates = set().union(*(obj[k] for k in ('web', 'api', 'git', 'packages')))
        values = [str(v) for v in map(_platform_network, candidates) if not any(v.overlaps(n) for n in shared)]
    elif format in {'office', 'teams'}:
        values = _microsoft_addresses(json.loads(text), format)
    elif format == 'atlassian':
        values = [r['cidr'] for r in json.loads(text)['items'] if 'ingress' in r['direction'] and r['perimeter'] == 'commercial']
    elif format in {'cidrs', 'ipv4', 'ipv6'}:
        values = [line.split('#', 1)[0].strip() for line in text.splitlines()]
        values = [value for value in values if value]
    else:
        raise BuildError(f'Unknown platform IP source format: {format}')
    return values


def _platform_network(value):
    if not isinstance(value, str):
        raise BuildError('Platform IP source contains a non-string entry')
    try:
        return ipaddress.ip_network(value, strict=True)
    except ValueError as exc:
        raise BuildError(f'Invalid platform CIDR {value!r}') from exc


def validate_networks(values, format):
    if format == 'apple-networks' and set(values) != {'17.0.0.0/8', '2403:300::/32', '2620:149::/32', '2a01:b740::/32'}:
        raise BuildError('Apple ownership ranges changed, review before widening')
    networks = set()
    for value in values:
        network = _platform_network(value)
        if format == 'apple-push' and network.prefixlen < (16 if network.version == 4 else 48):
            raise BuildError('Unexpected broad APNs ranges')
        if not public_destination(network):
            raise BuildError(f'Platform IP source includes a non-public network: {value}')
        if format in {'apple-pay', 'apple-pay-cn'} and network.prefixlen != network.max_prefixlen:
            raise BuildError('Review Apple Pay gateway range change')
        if format in {'ipv4', 'ipv6'} and network.version != int(format[-1]):
            raise BuildError(f'Wrong address family in {format} source')
        if format != 'apple-networks' and network.prefixlen < (12 if network.version == 4 else 24):
            raise BuildError(f'Unexpected broad service network: {network}')
        networks.add(network)
    if not networks:
        raise BuildError('Platform IP source has no destination addresses')
    return [n.with_prefixlen for n in sorted(networks, key=lambda n: (n.version, int(n.network_address), n.prefixlen))]


KAKAO_API_HOSTS = {'kauth', 'kapi', 'dapi', 'accounts', 'auth', 'apps', 'talk-apps'}


def kakao_destinations(text):
    # Only the outbound API table lists destinations. The inbound table is for callbacks.
    section = text.partition('id="outbound-ip"')[2].partition('id="inbound-ip"')
    if not section[1] or section[0].count('<table') != 1:
        raise BuildError('Kakao API destination table missing or ambiguous')
    rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', section[0], re.S)
    endpoints = {}
    for row in rows:
        cells = re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.S)
        if not cells and '<th' in row:
            continue
        plain = [' '.join(re.sub('<[^>]+>', ' ', cell).split()) for cell in cells]
        if len(plain) != 3:
            raise BuildError('Unexpected Kakao API destination row')
        purpose, url, addresses = plain
        match = re.fullmatch(r'https://([a-z-]+)\.kakao\.com', url)
        if not match or match[1] in endpoints or match[1] not in KAKAO_API_HOSTS:
            raise BuildError(f'Unexpected or duplicate Kakao API endpoint: {url}')
        if (match[1] == 'talk-apps') != ('kakao talk universal link' in purpose.lower()):
            raise BuildError(f'KakaoTalk endpoint purpose changed: {url}')
        values = addresses.split()
        if not values or any('/' in v for v in values):
            raise BuildError(f'Expected single Kakao API addresses: {url}')
        endpoints[match[1]] = validate_networks(values, 'ipv4')
        if len(endpoints[match[1]]) != len(values):
            raise BuildError(f'Duplicate Kakao API address: {url}')
    if endpoints.keys() != KAKAO_API_HOSTS:
        raise BuildError('Incomplete Kakao API destination table')
    talk = endpoints['talk-apps']
    shared = {v for k, vs in endpoints.items() if k != 'talk-apps' for v in vs}
    if shared.intersection(talk):
        raise BuildError('KakaoTalk universal link uses a shared API address')
    return {'Kakao': validate_networks(shared.union(talk), 'ipv4'), 'KakaoTalk': talk}


_PLATFORM_SUBSETS = {
    'office': ('Microsoft Teams', 'teams'),
    'apple-pay': ('Apple CN', 'apple-pay-cn'),
}


def extract_destinations(raw, spec):
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise BuildError(f"Invalid UTF-8 in platform IP source: {spec['id']}") from exc
    if spec['format'] == 'kakao-api':
        return validate_destinations(kakao_destinations(text), spec)
    values = parse_platform_cidrs(text, spec['format'])
    result = {spec['platform']: values}
    if spec['format'] in _PLATFORM_SUBSETS:
        child, child_format = _PLATFORM_SUBSETS[spec['format']]
        result[child] = parse_platform_cidrs(text, child_format)
    if spec['format'] == 'google-services':
        data = json.loads(text)
        if len(data['cloud']['prefixes']) < 800 or len(data['all']['prefixes']) < 100:
            raise BuildError('Incomplete Google IP snapshots')
    return validate_destinations(result, spec)


def validate_destinations(result, spec):
    names = {spec['platform']}
    if spec['format'] == 'kakao-api':
        names.add('KakaoTalk')
    if spec['format'] in _PLATFORM_SUBSETS:
        names.add(_PLATFORM_SUBSETS[spec['format']][0])
    if not isinstance(result, dict) or set(result) != names:
        raise BuildError(f"Unexpected platform IP destinations: {spec['id']}")
    for name, addresses in result.items():
        if not isinstance(addresses, list) or validate_networks(addresses, spec['format']) != addresses:
            raise BuildError(f'Invalid or duplicate destination addresses: {name}')
    values = result[spec['platform']]
    if spec['format'] == 'kakao-api' and (any(':' in v or not v.endswith('/32') for v in values)
            or not 2 <= len(result['KakaoTalk']) < len(values)):
        raise BuildError('Invalid Kakao destination scope or incomplete KakaoTalk subset')
    if len(values) < spec['minimum']:
        raise BuildError(f"Insufficient destination addresses: {spec['id']}")
    for child in names - {spec['platform']}:
        if not set(result[child]) <= set(values):
            raise BuildError(f'IP subset outside parent scope: {child}')
    if spec['format'] == 'apple-push':
        from apns import load
        source = load()
        pinned = {v.partition(',')[0] for k in ('IP-CIDR', 'IP-CIDR6') for v in source[k]}
        if pinned != set(values):
            raise BuildError('Apple APNs ranges differ from .ruleset/apns.txt, review required')
    return result


def snapshot_data(result):
    return (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()


def fetch_destinations(spec):
    raw = fetch(spec['url'], limit=8_000_000)
    hashes = {spec['url']: hashlib.sha256(raw).hexdigest()}
    if spec.get('exclude_url'):
        cloud = fetch(spec['exclude_url'], limit=2_000_000)
        hashes[spec['exclude_url']] = hashlib.sha256(cloud).hexdigest()
        raw = json.dumps({'all': json.loads(raw), 'cloud': json.loads(cloud)}).encode()
    return extract_destinations(raw, spec), hashes


def snapshot_info(spec, result, hashes, fetched_at):
    return {'source_url': spec['url'], 'platform': spec['platform'], 'category': spec['category'],
            'purpose': 'client-to-service destination', 'count': len(result[spec['platform']]),
            'sha256': hashlib.sha256(snapshot_data(result)).hexdigest(), 'upstream_sha256': hashes,
            'fetched_at_utc': fetched_at, 'mode': 'fresh'}


def check_shrinkage(before, result):
    for name, previous in before.items():
        prior = Counter(ipaddress.ip_network(v).version for v in previous)
        current = Counter(ipaddress.ip_network(v).version for v in result.get(name, []))
        for version in (4, 6):
            old, new = prior[version], current[version]
            if new < old * .8:
                raise BuildError(f'Platform IPv{version} source unexpectedly shrank: {name} ({old} -> {new})')


def _read_platform_snapshot(spec, snapshot, metadata):
    if not snapshot.is_file() or not metadata.is_file():
        raise BuildError(f"Missing platform IP snapshot: {spec['id']}")
    raw = snapshot.read_bytes()
    invalid = f"Invalid platform IP metadata: {spec['id']}"
    try:
        prior = json.loads(metadata.read_text('utf-8'))
    except ValueError as exc:
        raise BuildError(invalid) from exc
    if not isinstance(prior, dict):
        raise BuildError(invalid)
    if hashlib.sha256(raw).hexdigest() != prior.get('sha256'):
        raise BuildError(f"Corrupted platform IP snapshot: {spec['id']}")
    before = validate_destinations(json.loads(raw), spec)
    hashes = prior.get('upstream_sha256', {})
    urls = {spec['url'], spec.get('exclude_url', spec['url'])}
    if (not isinstance(hashes, dict) or set(hashes) != urls
            or not isinstance(prior.get('fetched_at_utc'), str)
            or any(not valid_sha256(v) for v in hashes.values())
            or prior != snapshot_info(spec, before, hashes, prior['fetched_at_utc'])):
        raise BuildError(invalid)
    return before, prior


def load_platform_cidrs(*, offline=False, sources=PLATFORM_SOURCES):
    folder = CACHE / 'platform-ips'
    folder.mkdir(parents=True, exist_ok=True)
    by_platform, report = {}, []
    for spec in sources:
        snapshot = folder / (spec['id'] + '.txt')
        metadata = folder / (spec['id'] + '.json')
        before, prior = {}, {}
        if offline or snapshot.exists() or metadata.exists():
            before, prior = _read_platform_snapshot(spec, snapshot, metadata)
        result, info = before, prior | {'mode': 'cached'}
        if not offline:
            try:
                fresh, hashes = fetch_destinations(spec)
                check_shrinkage(before, fresh)
            except Exception as exc:
                if not before:
                    raise BuildError(f"Platform IP fetch failed without a snapshot: {spec['id']}: {exc}") from exc
                info['latest_attempt_error'] = str(exc)
                print(f"Using verified fallback for {spec['id']}: {exc}")
            else:
                result = fresh
                info = snapshot_info(spec, result, hashes, dt.datetime.now(dt.timezone.utc).isoformat())
                write_if_changed(snapshot, snapshot_data(result))
                write_if_changed(metadata, (json.dumps(info, indent=2) + '\n').encode())
        if info['mode'] == 'cached' and (not offline or os.getenv('GITHUB_ACTIONS') == 'true'):
            _check_snapshot_age(info, f"Platform IP snapshot {spec['id']}")
        for name, values in result.items():
            by_platform.setdefault(name, set()).update(values)
        report.append(info)
    return by_platform, report


def attach_platform_cidrs(rows, by_platform, *, national_reviews=()):
    from review import apply_ips
    from build import INTL_CATEGORIES, FUNCTIONAL_CATEGORIES, PROXY_CATEGORIES, BUSINESS_CATALOG, AI_SOURCES
    from dns_policy import DNS_IPS, PUBLIC_RESOLVERS
    apply_ips(rows)
    by_name = {row['name']: row for row in rows}
    def merge(name, values):
        if not values:
            return
        row = by_name[name]
        if not isinstance(row.get('ip_cidr'), set):
            row['ip_cidr'] = set(row.get('ip_cidr', []))
        row['ip_cidr'].update(values)
    for name, networks in by_platform.items():
        if name == 'APNs':
            merge('Apple', networks)
            continue
        row = by_name.get(name)
        allowed = PROXY_CATEGORIES | {'Foreign Direct'}
        if name in AI_SOURCES:
            allowed.add('China-Native')
        if row is None or not allowed.intersection(row['categories']):
            raise BuildError(f'Platform IP source has no classified platform: {name}')
        merge(name, networks)
    if 'Apple Pay Intl' in by_name:
        mainland = set(by_platform['Apple CN'])
        merge('Apple Pay Intl', set(by_name['Apple Pay']['ip_cidr']) - mainland)
    for name, addresses in DNS_IPS.items():
        if name in by_name:
            merge(name, addresses)
    # Only service addresses flow upwards. Never treat China or a brand bundle
    # as a product of a narrower category (e.g. China -> China-Native).
    groups = INTL_CATEGORIES | (FUNCTIONAL_CATEGORIES & by_name.keys())
    if groups - by_name.keys():
        raise BuildError(f'Missing categories: {sorted(groups - by_name.keys())}')
    direct = {'China-Native', 'Foreign Direct'} & by_name.keys()
    for member in rows:
        categories = set(member['categories'])
        if member['name'] in groups | direct | {'China'} or 'Brand Bundles' in categories:
            continue
        if member['name'] in AI_SOURCES:
            categories.add('AI Intl')
        for category in categories & (groups | direct):
            cidrs = member.get('ip_cidr', [])
            if (category, member['name']) == ('Payments Intl', 'Apple Pay'):
                cidrs = set(cidrs) - set(by_platform.get('Apple CN', ()))
            merge(category, cidrs)
    if 'China-Native' in by_name:
        native = by_name['China-Native']
        native['reviewed_gaps'] = national_additions(native.get('ip_cidr', ()), national_reviews)
        merge('China-Native', native['reviewed_gaps'])
    if 'China' in by_name:
        for name in direct:
            merge('China', by_name[name].get('ip_cidr', []))
    for name, addresses in PUBLIC_RESOLVERS.items():
        if name in by_name:
            merge(name, addresses)
    # Only the Meetings source is registered for Zoom, not all Zoom ranges.
    if 'Zoom' in by_platform:
        merge('Communication', by_platform['Zoom'])
    for brand in BUSINESS_CATALOG['brands']:
        name = brand['name']
        if name not in by_name:
            continue
        members = set(brand['members']) | {r['name'] for r in BUSINESS_CATALOG['products'] if r['brand'] == name}
        members.update(brand.get('regional_members', []))
        if name + ' CN' in by_name:
            members.add(name + ' CN')
        for member in sorted(members):
            if member not in by_name:
                raise BuildError(f'{name}: missing brand product {member}')
            merge(name, by_name[member].get('ip_cidr', []))
    # Mirror the domain-level mainland brand memberships. These are reviewed
    # product bundles (for example WeChat inside Tencent), not broad ASN joins.
    from additions import DOMESTIC_BRAND_MEMBERS
    for parent, members in DOMESTIC_BRAND_MEMBERS.items():
        if parent not in by_name:
            continue
        for member in members:
            if member not in by_name:
                raise BuildError(f'{parent}: missing reviewed IP member {member}')
            merge(parent, by_name[member].get('ip_cidr', []))
    return {n: len(by_name[n].get('ip_cidr', [])) for n in sorted(groups)}
