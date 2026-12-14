from __future__ import annotations
import datetime as dt,gzip,hashlib,json,os,sys,urllib.request
import maxminddb
from geo_wire import fields
from build import ROOT,STATE,write_if_changed

GEO=ROOT/'Geo'

def fetch(url,limit=100_000_000):
    headers={'User-Agent':'ruleset-geo/1.0'}
    if url.startswith('https://api.github.com/') and os.getenv('GH_TOKEN'):headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=90) as resp:data=resp.read(limit+1)
    if len(data)>limit:raise ValueError('Geo download exceeds allowed size')
    return data

def inspect_geoip(data):
    groups=0;networks=0;codes=set()
    for num,wire,entry in fields(data):
        if num!=1 or wire!=2:continue
        groups+=1
        for key,typ,value in fields(entry):
            if key==1 and typ==2:codes.add(value.decode())
            if key==2 and typ==2:
                ip=None;prefix=0
                for k,w,v in fields(value):
                    if k==1 and w==2:ip=v
                    if k==2 and w==0:prefix=v
                if ip is None or len(ip) not in (4,16) or not 0<=prefix<=len(ip)*8:raise ValueError('invalid GeoIP CIDR')
                networks+=1
    if groups<100 or networks<10000 or 'CN' not in codes:raise ValueError('unexpectedly incomplete GeoIP source')
    return {'country_groups':groups,'cidr_records':networks,'china_group':True}

def inspect_mmdb(path,kind):
    with maxminddb.open_database(str(path)) as reader:
        meta=reader.metadata()
        if meta.node_count<1000 or meta.ip_version not in (4,6):raise ValueError('MMDB metadata incomplete')
        samples={}
        for ip in ['1.1.1.1','8.8.8.8','114.114.114.114','223.5.5.5','2001:4860:4860::8888']:
            row=reader.get(ip)
            if not isinstance(row,dict) or not row:continue
            if kind=='Country':
                if not row.get('country',{}).get('iso_code'):raise ValueError('Country MMDB schema mismatch')
            elif not isinstance(row.get('autonomous_system_number'),int):raise ValueError('ASN MMDB schema mismatch')
            samples[ip]=row
        if len(samples)<3:raise ValueError('MMDB sample coverage incomplete')
        return {'database_type':meta.database_type,'ip_version':meta.ip_version,'node_count':meta.node_count,
                'build_epoch':meta.build_epoch,'samples':samples}

def main():
    GEO.mkdir(exist_ok=True)
    manifest_path=GEO/'manifest.json'
    old=json.loads(manifest_path.read_text('utf-8')) if manifest_path.exists() else {'resources':{}}
    resources=old.get('resources',{})
    build=json.loads((STATE/'build-manifest.json').read_text('utf-8'))

    # Keep Country.mmdb and GeoIP.dat on exactly the same immutable upstream commit
    # used by this run's China CIDR snapshot.
    release_api='https://api.github.com/repos/Loyalsoldier/geoip/commits/release'
    try:
        commit=build.get('china_ip_source',{}).get('commit','')
        if not __import__('re').fullmatch(r'[0-9a-f]{40}',commit):
            revision=json.loads(fetch(release_api,limit=2_000_000))
            commit=revision.get('sha','')
        if not __import__('re').fullmatch(r'[0-9a-f]{40}',commit):
            raise ValueError('invalid Loyalsoldier/geoip commit')
        raw_base=f'https://raw.githubusercontent.com/Loyalsoldier/geoip/{commit}'
        staged=[]
        for source_name,target_name,kind in (
            ('Country-without-asn.mmdb','Country.mmdb','Country'),
            ('geoip.dat','GeoIP.dat','GeoIP'),
        ):
            url=f'{raw_base}/{source_name}'
            data=fetch(url)
            checksum=fetch(url+'.sha256sum',limit=4096).decode('ascii','strict').split()[0].lower()
            actual=hashlib.sha256(data).hexdigest()
            if not __import__('re').fullmatch(r'[0-9a-f]{64}',checksum) or actual!=checksum:
                raise ValueError(f'Loyalsoldier checksum mismatch for {source_name}')
            if kind=='Country':
                temp=GEO/(target_name+'.validate')
                try:
                    temp.write_bytes(data);validation=inspect_mmdb(temp,'Country')
                finally:
                    if temp.exists():temp.unlink()
            else:
                validation=inspect_geoip(data)
            staged.append((target_name,url,data,actual,checksum,kind,validation))
        # No tracked file changes until both resources validate.
        for target_name,url,data,actual,checksum,kind,validation in staged:
            write_if_changed(GEO/target_name,data)
            resources[target_name]={
                'source':'Loyalsoldier/geoip', 'source_url':url, 'version':commit,
                'repository_commit':commit, 'sha256':actual, 'upstream_sha256':checksum,
                'size':len(data), 'validation':validation,
                'license':'Upstream data and component licenses apply; see NOTICE.md and Loyalsoldier/geoip',
                'attribution':'Country data based on GeoLite2 with Loyalsoldier modifications; GeoIP components retain upstream attribution',
                'content_note':('Global Country MMDB without ASN fields; not a China-only database.' if kind=='Country'
                                else 'Enhanced GeoIP collection from the pinned Loyalsoldier/geoip release.'),
            }
    except Exception as exc:
        if not all((GEO/name).is_file() and resources.get(name,{}).get('sha256')==hashlib.sha256((GEO/name).read_bytes()).hexdigest()
                   for name in ('Country.mmdb','GeoIP.dat')):
            raise
        for name in ('Country.mmdb','GeoIP.dat'):
            resources[name]=resources[name]|{'fetch_status':'cached','latest_attempt_error':str(exc)}

    # DB-IP ASN Lite remains the official first-party ASN source.
    month=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m')
    name='ASN.mmdb';url=f'https://download.db-ip.com/free/dbip-asn-lite-{month}.mmdb.gz'
    target=GEO/name;prior=resources.get(name,{})
    if prior.get('version')!=month or not target.exists() or prior.get('sha256')!=hashlib.sha256(target.read_bytes()).hexdigest():
        try:
            raw=fetch(url);data=gzip.decompress(raw)
            temp=GEO/(name+'.validate')
            try:
                temp.write_bytes(data);validation=inspect_mmdb(temp,'ASN')
            finally:
                if temp.exists():temp.unlink()
            write_if_changed(target,data)
            resources[name]={'source':'DB-IP Lite ASN','source_url':url,'version':month,'license':'CC BY 4.0',
                             'attribution':'IP Geolocation and ASN data by DB-IP (https://db-ip.com/)',
                             'sha256':hashlib.sha256(data).hexdigest(),'compressed_sha256':hashlib.sha256(raw).hexdigest(),
                             'size':len(data),'validation':validation,'content_note':'Unmodified official ASN Lite MMDB.'}
        except Exception as exc:
            if not target.exists() or not prior:raise
            resources[name]=prior|{'source':'DB-IP Lite ASN','fetch_status':'cached','latest_attempt_error':str(exc)}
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
