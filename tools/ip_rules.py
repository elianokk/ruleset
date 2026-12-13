from __future__ import annotations

import datetime as dt
import hashlib
import ipaddress
import json
import os
import re
import time
import urllib.request
from pathlib import Path

from build import CACHE, BuildError, write_if_changed

API_URL = 'https://api.github.com/repos/Loyalsoldier/geoip/commits/release'
RAW_URL = 'https://raw.githubusercontent.com/Loyalsoldier/geoip/{commit}/text/cn.txt'
SNAPSHOT = CACHE / 'loyalsoldier-cn-cidrs.txt'
METADATA = CACHE / 'loyalsoldier-cn-cidrs.json'
MIN_NETWORKS = 4_000


def fetch(url: str, *, limit: int) -> bytes:
    headers = {'User-Agent': 'elianokk-ruleset/1.0', 'Accept': 'application/vnd.github+json' if 'api.github.com' in url else 'text/plain'}
    if 'api.github.com' in url and os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=90) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise BuildError(f'IP source exceeds {limit} byte safety limit')
    return data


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


def load_china_cidrs(*, offline: bool = False) -> tuple[list[str], dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    prior = json.loads(METADATA.read_text('utf-8')) if METADATA.exists() else {}
    if offline:
        if not SNAPSHOT.is_file():
            raise BuildError('--offline requested but no successful China CIDR snapshot exists')
        values, stats = parse_cidrs(SNAPSHOT.read_text('utf-8-sig'))
        return values, prior | stats | {'mode': 'cached'}

    failure = None
    for attempt in range(3):
        try:
            revision = json.loads(fetch(API_URL, limit=2_000_000))
            commit = revision.get('sha', '')
            if not re.fullmatch(r'[0-9a-f]{40}', commit):
                raise BuildError('Loyalsoldier geoip API returned an invalid commit SHA')
            url = RAW_URL.format(commit=commit)
            raw = fetch(url, limit=10_000_000)
            text = raw.decode('utf-8-sig')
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
            if attempt < 2:
                time.sleep(2 ** attempt)
    if SNAPSHOT.is_file():
        values, stats = parse_cidrs(SNAPSHOT.read_text('utf-8-sig'))
        return values, prior | stats | {'mode': 'cached', 'latest_attempt_error': failure}
    raise BuildError(f'cannot fetch China CIDRs and no valid snapshot exists: {failure}')

# Only client -> service destination lists are accepted here. Egress/webhook
# allowlists, whole cloud ASNs and one-off DNS answers stay out of routing rules.
PLATFORM_SOURCES = (
    {'id': 'anthropic-inbound', 'platform': 'Anthropic', 'category': 'AI Intl',
     'url': 'https://platform.claude.com/docs/en/api/ip-addresses',
     'format': 'anthropic-inbound', 'minimum': 2},
    {'id': 'telegram', 'platform': 'Telegram', 'category': 'Social Intl',
     'url': 'https://core.telegram.org/resources/cidr.txt',
     'format': 'cidrs', 'minimum': 5},
    {'id': 'stripe-api', 'platform': 'Stripe', 'category': 'Payments Intl',
     'url': 'https://stripe.com/files/ips/ips_api.json',
     'format': 'stripe-api', 'minimum': 20},
)


def parse_platform_cidrs(text: str, format: str) -> list[str]:
    if format == 'anthropic-inbound':
        import html
        section = re.search(r'<h2\b[^>]*\bid=["\']inbound-ip-addresses["\'][^>]*>.*?(?=<h2\b)', text, re.S | re.I)
        if not section:
            raise BuildError('Anthropic inbound IP section is missing; refusing to use outbound or retired ranges')
        blocks = re.findall(r'<pre\b[^>]*>(.*?)</pre>', section.group(), re.S | re.I)
        if not blocks:
            raise BuildError('Anthropic inbound IP code blocks are missing')
        plain = html.unescape(re.sub(r'<[^>]+>', ' ', ' '.join(blocks)))
        values = re.findall(r'(?<![\w.:])(?:\d{1,3}(?:\.\d{1,3}){3}|[0-9A-Fa-f]*:[0-9A-Fa-f:]+)/\d{1,3}(?![\w/])', plain)
    elif format == 'stripe-api':
        obj = json.loads(text)
        values = obj.get('API') if isinstance(obj, dict) else None
        if not isinstance(values, list) or not values:
            raise BuildError('Stripe official API address list is missing or empty')
    elif format == 'cidrs':
        values = [line.split('#', 1)[0].strip() for line in text.splitlines()]
        values = [value for value in values if value]
    else:
        raise BuildError(f'Unknown platform IP source format: {format}')
    networks = set()
    for value in values:
        if not isinstance(value, str):
            raise BuildError('Platform IP source contains a non-string entry')
        try:
            network = ipaddress.ip_network(value, strict=True)
        except ValueError as exc:
            raise BuildError(f'Invalid platform CIDR {value!r}') from exc
        if network.prefixlen == 0 or not network.is_global or not network.network_address.is_global or not network.broadcast_address.is_global:
            raise BuildError(f'Platform IP source includes a non-public network: {value}')
        networks.add(network)
    if not networks:
        raise BuildError('Platform IP source has no destination addresses')
    return [n.with_prefixlen for n in sorted(networks, key=lambda n: (n.version, int(n.network_address), n.prefixlen))]


def load_platform_cidrs(*, offline=False, sources=PLATFORM_SOURCES):
    folder = CACHE / 'platform-ips'
    folder.mkdir(parents=True, exist_ok=True)
    by_platform, report = {}, []
    for spec in sources:
        snapshot = folder / (spec['id'] + '.txt')
        metadata = folder / (spec['id'] + '.json')
        prior = json.loads(metadata.read_text('utf-8')) if metadata.is_file() else {}
        def cached():
            if not snapshot.is_file() or prior.get('source_url') != spec['url']:
                raise BuildError(f"No matching platform IP snapshot: {spec['id']}")
            raw = snapshot.read_bytes()
            if hashlib.sha256(raw).hexdigest() != prior.get('sha256'):
                raise BuildError(f"Corrupted platform IP snapshot: {spec['id']}")
            cidrs = parse_platform_cidrs(raw.decode('utf-8-sig'), spec['format'])
            if len(cidrs) < spec['minimum']:
                raise BuildError(f"Cached platform IP source is too small: {spec['id']}")
            return cidrs, prior | {'mode': 'cached', 'count': len(cidrs)}
        if offline:
            values, info = cached()
        else:
            try:
                raw = fetch(spec['url'], limit=4_000_000)
                values = parse_platform_cidrs(raw.decode('utf-8-sig'), spec['format'])
                old_count = len(cached()[0]) if snapshot.is_file() else 0
                if len(values) < spec['minimum'] or len(values) < old_count * 0.8:
                    raise BuildError(f"Platform IP source unexpectedly shrank: {spec['id']}")
                info = {'source_url': spec['url'], 'platform': spec['platform'], 'category': spec['category'],
                        'purpose': 'client-to-service destination', 'count': len(values),
                        'sha256': hashlib.sha256(raw).hexdigest(),
                        'fetched_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'mode': 'fresh'}
                write_if_changed(snapshot, raw)
                write_if_changed(metadata, (json.dumps(info, ensure_ascii=False, indent=2) + '\n').encode())
            except Exception as exc:
                values, info = cached()
                age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(info['fetched_at_utc'])
                if age.days > 14:
                    raise BuildError(f"Platform IP snapshot too old after fetch failure: {spec['id']}: {exc}") from exc
                info['latest_attempt_error'] = str(exc)
        by_platform.setdefault(spec['platform'], set()).update(values)
        report.append(info)
    return by_platform, report


def attach_platform_cidrs(rows, by_platform):
    from review import apply_ips
    apply_ips(rows)
    from build import INTL_CATEGORIES, FUNCTIONAL_CATEGORIES, PROXY_CATEGORIES, BUSINESS_CATALOG
    by_name = {row['name']: row for row in rows}
    for name, networks in by_platform.items():
        row = by_name.get(name)
        if row is None or not set(row['categories']) & PROXY_CATEGORIES:
            raise BuildError(f'Platform IP source has no classified platform: {name}')
        row['ip_cidr'] = set(row.get('ip_cidr', [])) | set(networks)
    groups = INTL_CATEGORIES | (FUNCTIONAL_CATEGORIES & by_name.keys())
    for category in sorted(groups):
        members = [row for row in rows if row['name'] != category and category in row['categories']]
        networks = {cidr for member in members for cidr in member.get('ip_cidr', [])}
        if category not in by_name:
            raise BuildError(f'Category missing while aggregating IP addresses: {category}')
        by_name[category]['ip_cidr'] = networks
    for brand in BUSINESS_CATALOG['brands']:
        if brand['name'] not in by_name:
            continue
        products = set(brand['members']) | {r['name'] for r in BUSINESS_CATALOG['products']
                                            if r['brand'] == brand['name']}
        by_name[brand['name']]['ip_cidr'] = {ip for name in products for ip in by_name[name].get('ip_cidr', [])}
    return {category: len(by_name[category]['ip_cidr']) for category in sorted(groups)}
