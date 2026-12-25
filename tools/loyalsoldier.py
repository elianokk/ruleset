"""Pin a complete Loyalsoldier release before reading any routing data."""
import hashlib
import json
import os
import re
from collections import Counter
from http.client import IncompleteRead
from urllib.error import HTTPError
from urllib.parse import urlparse

from build import CACHE, BUSINESS_CATALOG, BuildError, STATE, write_if_changed
from geo_wire import attribute_key, decode

REPO = 'Loyalsoldier/v2ray-rules-dat'
LATEST = f'https://api.github.com/repos/{REPO}/releases/latest'
DIRECTORY = CACHE / 'loyalsoldier-geosite'
RELEASE_MIGRATIONS = json.loads((STATE / 'registry' / 'geosite-release-migrations.json').read_text('utf-8'))
MINIMUM = {'CN': 80000, 'CATEGORY-ADS-ALL': 150000, 'GFW': 3000,
           'GEOLOCATION-!CN': 20000, 'CATEGORY-AI-!CN': 150}
BRANDS = {item['name'].replace(' ', '-').upper(): item['source_tag'].upper() for item in BUSINESS_CATALOG['brands']}
MAX_BYTES = 32_000_000
FLOORS = {'groups': 1200, 'unique_records_by_group': 400000, **MINIMUM}


def release_url(tag):
    if not re.fullmatch('[0-9]{12}', tag):
        raise BuildError('Invalid Loyalsoldier release tag')
    return f'https://github.com/{REPO}/releases/download/{tag}/geosite.dat'


def release_transition(previous, release_tag):
    if not previous or not previous.get('tag') or not release_tag:
        return None
    item = next((item for item in RELEASE_MIGRATIONS.get('transitions', [])
                 if item.get('from_tag') == previous['tag'] and item.get('to_tag') == release_tag), None)
    if item is None:
        return None
    evidence = item.get('evidence')
    if (not re.fullmatch(r'[0-9a-f]{40}', item.get('source_commit', ''))
            or not item.get('reason', '').strip() or not item.get('impact', '').strip()
            or not isinstance(evidence, list) or not evidence
            or any(urlparse(url).scheme != 'https' or not urlparse(url).hostname for url in evidence)
            or not isinstance(item.get('brands'), dict)):
        raise BuildError(f'Invalid Loyalsoldier release transition: {item.get("id", "unknown")}')
    return item


def validate(groups, previous=None, release_tag=None):
    counts = {code: len(records) for code, records in groups.items()}
    attrs = Counter(attribute_key(raw) for group in groups.values() for values in group.values() for raw in values)
    metrics = {'groups': len(groups), 'unique_records_by_group': sum(counts.values()),
               **{k: counts.get(k, 0) for k in MINIMUM},
               **{'@' + k: attrs[k] for k in ('cn', '!cn', 'ads', 'telemetry')}}
    old = (previous or {}).get('metrics', {})
    for key, count in metrics.items():
        if count < max(FLOORS.get(key, 1), old.get(key, 0) * .9):
            raise BuildError(f'Loyalsoldier {key} incomplete or shrank unexpectedly: {old.get(key)} -> {count}')
    transition = release_transition(previous, release_tag)
    for brand, tag in BRANDS.items():
        before = (previous or {}).get('inventory', {}).get(tag, 0)
        after = counts.get(tag, 0)
        allowed = (transition or {}).get('brands', {}).get(tag)
        if (before and after < before * .9
                and not (allowed and allowed.get('from') == before and allowed.get('to') == after)):
            raise BuildError(f'Loyalsoldier {brand} shrank unexpectedly: {before} -> {after}')
    return metrics, dict(sorted(counts.items()))


def _check_size(size):
    if type(size) is not int or not 0 < size <= MAX_BYTES:
        raise BuildError('Invalid Loyalsoldier GeoSite size')


def checked(data, size, digest):
    _check_size(size)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise BuildError('Loyalsoldier GeoSite size or SHA-256 mismatch')
    return decode(data, upstream=True)


def snapshot(directory=DIRECTORY):
    lock = json.loads((directory / 'lock.json').read_bytes())
    if lock['repository'] != REPO or lock['url'] != release_url(lock['tag']):
        raise BuildError('Unexpected Loyalsoldier GeoSite origin')
    groups = checked((directory / 'geosite.dat').read_bytes(), lock['size'], lock['sha256'])
    if validate(groups) != (lock['metrics'], lock['inventory']):
        raise BuildError('Loyalsoldier GeoSite counts differ from lock')
    return groups, lock


def sync(fetch, directory=DIRECTORY):
    lock_path = directory / 'lock.json'
    old = json.loads(lock_path.read_bytes()) if lock_path.exists() else {}
    try:
        release = json.loads(fetch(LATEST, limit=2_000_000))
        tag = release['tag_name']
        url = release_url(tag)
        if release.get('prerelease') or release.get('draft') or tag < old.get('tag', ''):
            raise BuildError('Invalid or rolled-back Loyalsoldier GeoSite release')
        assets = {a['name']: a for a in release['assets']}
        asset = assets['geosite.dat']
        _check_size(asset.get('size'))
        if (asset['browser_download_url'] != url or
                assets['geosite.dat.sha256sum']['browser_download_url'] != url + '.sha256sum'):
            raise BuildError('Unexpected release asset URL')
        check = fetch(url + '.sha256sum', limit=4096).decode('ascii').strip()
        match = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?geosite\.dat', check)
        if not match:
            raise BuildError('Invalid Loyalsoldier GeoSite checksum file')
        sha = match[1].lower()
        if asset.get('digest') and asset['digest'] != 'sha256:' + sha:
            raise BuildError('Release digest differs from GeoSite checksum file')
        if tag == old.get('tag') and old['sha256'] != sha:
            raise BuildError('Loyalsoldier modified a pinned release')
        cached = directory / 'geosite.dat'
        data = cached.read_bytes() if cached.is_file() else b''
        if hashlib.sha256(data).hexdigest() != sha:
            data = fetch(url, limit=MAX_BYTES)
    except (OSError, IncompleteRead) as exc:
        # Never mask a bad checksum, malformed release or semantic regression.
        if isinstance(exc, HTTPError):
            exc.close()
            if exc.code not in (403, 429) and exc.code < 500:
                raise
        if not old:
            raise
        _, lock = snapshot(directory)
        return {'mode': 'verified-cache', 'tag': lock['tag'], 'error': type(exc).__name__}
    groups = checked(data, asset['size'], sha)
    metrics, inventory = validate(groups, old, release_tag=tag)
    if tag == old.get('tag'):
        changes = old['changes']
    else:
        prior = old.get('inventory', inventory)
        changes = {'baseline': old.get('tag'), 'added': sorted(inventory.keys() - prior.keys()),
                   'removed': sorted(prior.keys() - inventory.keys())}
    # A retry compares against the previous release, never the previous attempt.
    transition = release_transition({'tag': changes['baseline']}, tag)
    transition_id = (transition or {}).get('id')
    lock = {'repository': REPO, 'tag': tag, 'published_at': release['published_at'], 'url': url,
            'sha256': sha, 'size': len(data), 'metrics': metrics, 'changes': changes, 'inventory': inventory}
    if transition_id:
        lock['release_transition'] = transition_id
    write_if_changed(cached, data)
    write_if_changed(lock_path, (json.dumps(lock, indent=2) + '\n').encode())
    return {'mode': 'verified', 'tag': tag, 'sha256': sha, 'added_groups': len(changes['added']),
            **({'release_transition': transition_id} if transition_id else {})}


if __name__ == '__main__':
    from sync import fetch
    report = sync(fetch)
    report.update(run_id=os.getenv('GITHUB_RUN_ID'), run_attempt=os.getenv('GITHUB_RUN_ATTEMPT'))
    write_if_changed(STATE / 'loyalsoldier-sync.json', (json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(report))
