from __future__ import annotations
import datetime as dt
import gzip
import hashlib
import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path
from urllib.error import HTTPError

import maxminddb

from build import ROOT, STATE, valid_revision, write_if_changed
from geo_wire import fields

GEO = ROOT / 'Geo'


def fetch(url, limit=100_000_000):
    headers = {'User-Agent': 'ruleset-geo/1.0'}
    if url.startswith('https://api.github.com/') and os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=90) as resp:
            data = resp.read(limit + 1)
    except HTTPError as exc:
        exc.close()
        raise
    if len(data) > limit:
        raise ValueError('Geo download exceeds allowed size')
    return data


def _validate_cidr(data):
    ip = prefix = None
    for key, wire, value in fields(data):
        if key == 1 and wire == 2 and ip is None:
            ip = value
        elif key == 2 and wire == 0 and prefix is None:
            prefix = value
        elif key in (1, 2):
            raise ValueError('invalid GeoIP CIDR field')
    # An omitted proto3 prefix is zero. A malformed field is never a default.
    if ip is None or len(ip) not in (4, 16) or (prefix is not None and prefix > len(ip) * 8):
        raise ValueError('invalid GeoIP CIDR')


def inspect_geoip(data):
    codes = set()
    networks = 0
    for num, wire, entry in fields(data):
        if (num, wire) != (1, 2):
            continue
        code = None
        count = 0
        for key, typ, value in fields(entry):
            if (key, typ) == (1, 2):
                if code is not None:
                    raise ValueError('multiple GeoIP codes in one group')
                code = value.decode()
            elif (key, typ) == (2, 2):
                _validate_cidr(value)
                count += 1
        if not code or code in codes or not count:
            raise ValueError(f'empty or duplicate GeoIP group: {code!r}')
        codes.add(code)
        networks += count
    if len(codes) < 100 or networks < 10000 or 'CN' not in codes:
        raise ValueError('unexpectedly incomplete GeoIP source')
    return {'country_groups': len(codes), 'cidr_records': networks, 'china_group': True}


def inspect_mmdb(path, kind):
    with maxminddb.open_database(str(path)) as reader:
        meta = reader.metadata()
        if meta.node_count < 1000 or meta.ip_version not in (4, 6):
            raise ValueError('MMDB metadata incomplete')
        samples = {}
        addresses = ['1.1.1.1', '8.8.8.8', '114.114.114.114', '223.5.5.5']
        if meta.ip_version == 6:
            addresses.append('2001:4860:4860::8888')
        for ip in addresses:
            row = reader.get(ip)
            if not isinstance(row, dict) or not row:
                continue
            if kind == 'Country':
                country = row.get('country')
                code = country.get('iso_code') if isinstance(country, dict) else None
                if not isinstance(code, str) or not code:
                    raise ValueError('Country MMDB schema mismatch')
            elif type(row.get('autonomous_system_number')) is not int:
                raise ValueError('ASN MMDB schema mismatch')
            samples[ip] = row
        if len(samples) < 3:
            raise ValueError('MMDB sample coverage incomplete')
        return {'database_type': meta.database_type, 'ip_version': meta.ip_version,
                'node_count': meta.node_count, 'build_epoch': meta.build_epoch, 'samples': samples}


def _inspect_mmdb_bytes(data, kind):
    with tempfile.TemporaryDirectory(dir=GEO) as directory:
        path = Path(directory) / (kind + '.mmdb')
        path.write_bytes(data)
        return inspect_mmdb(path, kind)


def _matches_cache(path, resource):
    return path.is_file() and resource.get('sha256') == hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    GEO.mkdir(exist_ok=True)
    manifest_path = GEO / 'manifest.json'
    old = json.loads(manifest_path.read_text('utf-8')) if manifest_path.exists() else {}
    resources = old.get('resources', {})
    build = json.loads((STATE / 'build-manifest.json').read_text('utf-8'))

    # Keep Country.mmdb and GeoIP.dat on exactly the same immutable upstream commit
    # used by this run's China CIDR snapshot.
    commit = (build.get('china_ip_source') or {}).get('commit')
    if not valid_revision(commit):
        raise ValueError('invalid locked GeoIP source commit')
    raw_base = f'https://raw.githubusercontent.com/Loyalsoldier/geoip/{commit}'
    sources = {'Country.mmdb': 'Country-without-asn.mmdb', 'GeoIP.dat': 'geoip.dat'}
    try:
        staged = {}
        for name, source_name in sources.items():
            country = name == 'Country.mmdb'
            url = f'{raw_base}/{source_name}'
            data = fetch(url)
            parts = fetch(url + '.sha256sum', limit=4096).decode('ascii').split()
            checksum = parts[0].lower() if parts else ''
            actual = hashlib.sha256(data).hexdigest()
            if actual != checksum:
                raise ValueError(f'Loyalsoldier checksum mismatch for {source_name}')
            validation = _inspect_mmdb_bytes(data, 'Country') if country else inspect_geoip(data)
            staged[name] = data, {
                'source':'Loyalsoldier/geoip', 'source_url':url, 'version':commit,
                'repository_commit':commit, 'sha256':actual, 'upstream_sha256':checksum,
                'size':len(data), 'validation':validation,
                'license':'Upstream data and component licenses apply; see NOTICE.md and Loyalsoldier/geoip',
                'attribution':'Country data based on GeoLite2 with Loyalsoldier modifications; GeoIP components retain upstream attribution',
                'content_note':('Global Country MMDB without ASN fields; not a China-only database.' if country
                                else 'Enhanced GeoIP collection from the pinned Loyalsoldier/geoip release.'),
            }
    except Exception as exc:
        for name, source_name in sources.items():
            prior = resources.get(name, {})
            if (prior.get('source') != 'Loyalsoldier/geoip' or prior.get('repository_commit') != commit
                    or prior.get('source_url') != f'{raw_base}/{source_name}'
                    or prior.get('sha256') != prior.get('upstream_sha256') or not _matches_cache(GEO / name, prior)):
                raise
            resources[name] = prior | {'fetch_status': 'cached', 'latest_attempt_error': str(exc)}
    else:
        # Only write after both files validate. Local write errors must propagate.
        for name, (data, metadata) in staged.items():
            write_if_changed(GEO / name, data)
            resources[name] = metadata

    # DB-IP ASN Lite remains the official first-party ASN source.
    month = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m')
    name = 'ASN.mmdb'
    url = f'https://download.db-ip.com/free/dbip-asn-lite-{month}.mmdb.gz'
    target = GEO / name
    prior = resources.get(name, {})
    if prior.get('version') != month or not _matches_cache(target, prior):
        try:
            raw = fetch(url)
            data = gzip.decompress(raw)
            validation = _inspect_mmdb_bytes(data, 'ASN')
        except Exception as exc:
            if not _matches_cache(target, prior):
                raise
            resources[name] = prior | {'source': 'DB-IP Lite ASN', 'fetch_status': 'cached',
                                       'latest_attempt_error': str(exc)}
        else:
            write_if_changed(target, data)
            resources[name]={'source':'DB-IP Lite ASN','source_url':url,'version':month,'license':'CC BY 4.0',
                             'attribution':'IP Geolocation and ASN data by DB-IP (https://db-ip.com/)',
                             'sha256':hashlib.sha256(data).hexdigest(),'compressed_sha256':hashlib.sha256(raw).hexdigest(),
                             'size':len(data),'validation':validation,'content_note':'Unmodified official ASN Lite MMDB.'}
    elif prior.get('source') != 'DB-IP Lite ASN':
        # Normalize legacy metadata without redownloading an unchanged validated file.
        resources[name]=prior|{'source':'DB-IP Lite ASN','content_note':'Unmodified official ASN Lite MMDB.'}
    from geosite import build_site
    resources['GeoSite.dat'] = build_site(build)
    output={'repository':build['repository'],'resources':resources,'quality_scope':'Checksums, container parsing, structural schema, sample lookups, size/change gates. No claim of perfect IP-to-country accuracy.'}
    output.update(run_id=os.getenv('GITHUB_RUN_ID'), run_attempt=os.getenv('GITHUB_RUN_ATTEMPT'))
    write_if_changed(manifest_path,(json.dumps(output,ensure_ascii=False,indent=2)+'\n').encode())
    from docs import geo_readme
    geo_readme()
    print(json.dumps({'geo_resources':list(resources),'geo_total_bytes':sum(x['size'] for x in resources.values()),'geosite_groups':resources['GeoSite.dat']['validation']['service_and_category_groups']}))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('GEO BUILD FAILED: '+str(exc),file=sys.stderr);sys.exit(1)
