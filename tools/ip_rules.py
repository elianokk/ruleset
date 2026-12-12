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
