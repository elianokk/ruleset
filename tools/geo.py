from __future__ import annotations
import datetime as dt,gzip,hashlib,json,os,sys,urllib.request
from pathlib import Path
import maxminddb
from build import ROOT,STATE,CACHE,write_if_changed

GEO=ROOT/'Geo'

def fetch(url,limit=100_000_000):
    headers={'User-Agent':'ruleset-geo/1.0'}
    if url.startswith('https://api.github.com/') and os.getenv('GH_TOKEN'):headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=90) as resp:data=resp.read(limit+1)
    if len(data)>limit:raise ValueError('Geo download exceeds allowed size')
    return data

def vint(n):
    b=bytearray()
    while n>127:b.append((n&127)|128);n>>=7
    b.append(n);return bytes(b)
def fld(n,value):return vint((n<<3)|2)+vint(len(value))+value

def fields(data):
    def read_varint(offset):
        n=0;shift=0
        while offset<len(data) and shift<70:
            b=data[offset];offset+=1;n|=(b&127)<<shift
            if b<128:return n,offset
            shift+=7
        raise ValueError('invalid protobuf varint')
    offset=0
    while offset<len(data):
        key,offset=read_varint(offset);wire=key&7
        if wire==2:
            size,offset=read_varint(offset);end=offset+size
            if end>len(data):raise ValueError('truncated protobuf field')
            value=data[offset:end];offset=end
        elif wire==0:value,offset=read_varint(offset)
        elif wire in (1,5):
            size=8 if wire==1 else 4;value=data[offset:offset+size];offset+=size
        else:raise ValueError('unsupported protobuf wire type')
        yield key>>3,wire,value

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
    resources=old.get('resources',{});month=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m')
    for kind in ['Country','ASN']:
        name=f'{kind}.mmdb';url=f'https://download.db-ip.com/free/dbip-{kind.lower()}-lite-{month}.mmdb.gz'
        target=GEO/name;prior=resources.get(name,{})
        if prior.get('version')==month and target.exists() and prior.get('sha256')==hashlib.sha256(target.read_bytes()).hexdigest():continue
        try:
            raw=fetch(url);data=gzip.decompress(raw)
            temp=GEO/(name+'.validate')
            try:
                temp.write_bytes(data);validation=inspect_mmdb(temp,kind)
            finally:
                if temp.exists():temp.unlink()
            write_if_changed(target,data)
            resources[name]={'source':'DB-IP Lite','source_url':url,'version':month,'license':'CC BY 4.0',
                             'attribution':'IP Geolocation and ASN data by DB-IP (https://db-ip.com/)',
                             'sha256':hashlib.sha256(data).hexdigest(),'compressed_sha256':hashlib.sha256(raw).hexdigest(),
                             'size':len(data),'validation':validation,'content_note':'Unmodified first-party DB-IP MMDB; country/ASN data are estimates, not business-region decisions.'}
        except Exception as exc:
            if not target.exists() or not prior:raise
            resources[name]=prior|{'fetch_status':'cached','latest_attempt_error':str(exc)}
    target=GEO/'GeoIP.dat';prior=resources.get('GeoIP.dat',{})
    try:
        release=json.loads(fetch('https://api.github.com/repos/v2fly/geoip/releases/latest'))
        asset=next(x for x in release['assets'] if x['name']=='geoip.dat')
        if prior.get('version')!=release['tag_name'] or not target.exists():
            data=fetch(asset['browser_download_url']);sha=hashlib.sha256(data).hexdigest()
            expected=asset.get('digest','').removeprefix('sha256:')
            if not expected:
                checksum=next(x for x in release['assets'] if x['name']=='geoip.dat.sha256sum')
                expected=fetch(checksum['browser_download_url']).decode().split()[0]
            if sha!=expected:raise ValueError('first-party GeoIP checksum mismatch')
            validation=inspect_geoip(data);write_if_changed(target,data)
            resources['GeoIP.dat']={'source':'v2fly/geoip','source_url':asset['browser_download_url'],'version':release['tag_name'],
                                   'license':'CC BY-SA 4.0; component attributions retained by upstream','sha256':sha,
                                   'size':len(data),'validation':validation,'content_note':'Unmodified first-party release'}
    except Exception as exc:
        if not target.exists() or not prior:raise
        resources['GeoIP.dat']=prior|{'fetch_status':'cached','latest_attempt_error':str(exc)}
    # Construct repository-specific GeoSite categories and service rules directly from
    # the same canonical sets used for every client. No stale upstream dat is relabelled.
    build=json.loads((STATE/'build-manifest.json').read_text('utf-8'))
    entries=[];domain_count=0
    for row in sorted(build['rules'],key=lambda r:r['name'].lower()):
        path=ROOT/'sing-box'/(row['name']+'.json')
        source=json.loads(path.read_text('utf-8'))['rules'][0]
        code=row['name'].replace(' ','-').upper()
        entry=fld(1,code.encode())
        for typ,key in [(3,'domain'),(2,'domain_suffix'),(0,'domain_keyword'),(1,'domain_regex')]:
            for value in source.get(key,[]):
                domain=vint(8)+vint(typ)+fld(2,value.encode());entry+=fld(2,domain);domain_count+=1
        entries.append(fld(1,entry))
    data=b''.join(entries);write_if_changed(GEO/'GeoSite.dat',data)
    resources['GeoSite.dat']={'source':'repository canonical rules','version':hashlib.sha256(data).hexdigest()[:16],
                             'source_url':f"https://github.com/{build['repository']}",'license':'Component permissions in NOTICE.md and licenses/pcdn/; no global relicense',
                             'sha256':hashlib.sha256(data).hexdigest(),'size':len(data),
                             'validation':{'service_and_category_groups':len(entries),'domain_records':domain_count,'source_canonical':'same as all eight client directories'},
                             'content_note':'GeoSite protobuf per v2fly/v2ray-core app/router/routercommon/common.proto; group labels uppercase with spaces changed to hyphens'}
    output={'repository':build['repository'],'resources':resources,'quality_scope':'Checksums, container parsing, structural schema, sample lookups, size/change gates. No claim of perfect IP-to-country accuracy.'}
    write_if_changed(manifest_path,(json.dumps(output,ensure_ascii=False,indent=2)+'\n').encode())
    write_if_changed(GEO/'SHA256SUMS',(''.join(resources[n]['sha256']+'  '+n+'\n' for n in sorted(resources))).encode())
    write_if_changed(GEO/'README.md',b'# Geo resources\n\nCountry.mmdb and ASN.mmdb are unmodified DB-IP Lite databases (CC BY 4.0), attributed to DB-IP: https://db-ip.com/ . GeoIP.dat is the official v2fly/geoip release with its upstream CC BY-SA attribution. GeoSite.dat is generated from the same canonical rules as the client directories. See manifest.json for versions, hashes and validation.\n\nIP location does not prove where a business operates, nor whether mainland access requires a proxy.\n')
    print(json.dumps({'geo_resources':list(resources),'geo_total_bytes':sum(x['size'] for x in resources.values()),'geosite_groups':len(entries)}))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('GEO BUILD FAILED: '+str(exc),file=sys.stderr);sys.exit(1)
