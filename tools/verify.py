from __future__ import annotations
import json, re, sys, hashlib
from pathlib import Path
from build import ROOT, STATE, CLIENTS, OUTPUT_NAME, RULE_DOMAIN_RE, safe_name, ancestors


def fail(message): raise RuntimeError(message)
def lines(path): return [x.strip() for x in path.read_text('utf-8-sig').splitlines() if x.strip()]
def main():
    rows=json.loads((STATE/'manifest.json').read_text('utf-8-sig'))
    generated=[r for r in rows if r.get('status')=='generated' and r.get('domain_rules',0)>0]
    build=json.loads((STATE/'build-manifest.json').read_text('utf-8'))
    expected={r['name']:r for r in build['rules']}
    if len(expected)!=len(generated): fail(f'manifest count mismatch: expected {len(generated)}, built {len(expected)}')
    binary_cache=json.loads((STATE/'compiler-input-hashes.json').read_text('utf-8'))
    for row in generated:
        name=row['name']; outname=OUTPUT_NAME.get(name,name); safe=safe_name(outname)
        built=expected.get(outname)
        if not built: fail(f'missing build manifest entry: {outname}')
        portable=json.loads((ROOT/'sing-box'/(safe+'.json')).read_text('utf-8'))['rules'][0]
        want_exact=set(portable.get('domain',[])); want_suffix=set(portable.get('domain_suffix',[]))
        for client,ext in CLIENTS.items():
            p=ROOT/client/(safe+ext)
            if not p.is_file() or p.stat().st_size==0: fail(f'missing or empty artifact: {p.relative_to(ROOT)}')
            if client in {'Mihomo','Stash','sing-box'}:
                proof=binary_cache.get(f'{outname}:{client}',{})
                if not isinstance(proof,dict) or proof.get('output_sha256')!=hashlib.sha256(p.read_bytes()).hexdigest():
                    fail(f'binary artifact integrity mismatch: {client}/{p.name}')
                if client=='Stash' and p.read_bytes()!=(ROOT/'Mihomo'/(safe+'.mrs')).read_bytes():
                    fail(f'Stash MRS mismatch: {p.name}')
                if client in {'Mihomo','Stash'}:continue
            if client=='sing-box':
                src=ROOT/client/(safe+'.json')
                obj=json.loads(src.read_text('utf-8'))
                if obj.get('version')!=2 or not isinstance(obj.get('rules'),list): fail(f'invalid sing-box JSON: {src.name}')
                rule=obj['rules'][0] if obj['rules'] else {}
                exact=set(rule.get('domain',[])); suffix=set(rule.get('domain_suffix',[]))
                if len(exact)!=built['exact_count'] or len(suffix)!=built['suffix_count']: fail(f'sing-box JSON count mismatch: {src.name}')
                if not (ROOT/client/(safe+'.srs')).is_file(): fail(f'missing sing-box SRS for {outname}')
                continue
            ls=lines(p)
            if client=='Egern':
                import yaml
                obj=yaml.safe_load(p.read_text('utf-8'))
                got_exact=set(obj.get('domain_set',[]));got_suffix=set(obj.get('domain_suffix_set',[]))
            else:
                got_exact={x.split(',')[1] for x in ls if x.startswith(('DOMAIN,','host,'))}
                got_suffix={x.split(',')[1] for x in ls if x.startswith(('DOMAIN-SUFFIX,','host-suffix,'))}
            if (got_exact,got_suffix)!=(want_exact,want_suffix):fail(f'{client}/{p.name}: semantic set mismatch')
            actual_count=sum(x.startswith('- ') for x in ls) if client=='Egern' else len(ls)
            if actual_count!=built['total']: fail(f'{client}/{p.name}: rule count {len(ls)} != {built["total"]}')
            if client in {'Surge','Shadowrocket','Loon'}:
                if any(not (x.startswith('DOMAIN,') or x.startswith('DOMAIN-SUFFIX,')) for x in ls): fail(f'{client}/{p.name}: unsupported rule syntax')
                if any(not RULE_DOMAIN_RE.fullmatch(x.split(',',1)[1]) for x in ls): fail(f'{client}/{p.name}: malformed domain')
            elif client=='Quantumult-X':
                if any(len(x.split(','))!=3 or x.split(',')[0] not in {'host','host-suffix'} or x.split(',')[2] not in {'direct','proxy'} for x in ls): fail(f'QX malformed policy rule: {p.name}')
                want='direct' if built['routing']=='direct' else 'proxy'
                if any(x.split(',')[2]!=want for x in ls): fail(f'QX routing policy mismatch: {p.name}')
                if any(not RULE_DOMAIN_RE.fullmatch(x.split(',')[1]) for x in ls): fail(f'QX malformed domain: {p.name}')
            elif client=='Egern':
                active=''
                for x in ls:
                    if x in {'domain_set:','domain_suffix_set:'}: active=x; continue
                    m=re.fullmatch(r'-\s+([a-z0-9.-]+)',x)
                    if not m or active not in {'domain_set:','domain_suffix_set:'} or not RULE_DOMAIN_RE.fullmatch(m.group(1)):
                        fail(f'Egern YAML malformed line in {p.name}: {x!r}')
    # Every non-conflicting supplied domain must appear in the domestic aggregate.
    source=(STATE/'cache'/'cn-additional-list.txt').read_text('utf-8-sig')
    domains,_=__import__('build').parse_source_text(source)
    conflicts=json.loads((ROOT/'region-conflicts.json').read_text('utf-8'))['conflicts']
    held={r['domain'] for r in conflicts}
    dead=set()
    dead_path=STATE/'dead.jsonl'
    if dead_path.exists():
        dead={json.loads(x)['domain'] for x in dead_path.read_text('utf-8').splitlines() if x.strip()}
    native=ROOT/'Quantumult-X'/'China-Native.list'
    rule_lines=lines(native)
    suffixes={x.split(',')[1] for x in rule_lines if x.startswith('host-suffix,')}
    exacts={x.split(',')[1] for x in rule_lines if x.startswith('host,')}
    foreign=set(build.get('foreign_direct_preserved', []))
    missing={d for d in domains-held-dead-foreign if d not in exacts and not any(a in suffixes for a in [d,*ancestors(d)])}
    if missing: fail(f'{len(missing)} source domains missing from China-Native; examples: {sorted(missing)[:10]}')
    icon=json.loads((ROOT/'icons'/'icons.json').read_text('utf-8'))
    required={'name','description','author','repository','update_date','icons'}
    if set(icon)!=required: fail(f'icon subscription fields differ: {set(icon)}')
    if 'updated_at' in json.dumps(icon): fail('per-icon updated_at must not be present')
    if icon['author']!=build['repository'].split('/')[0] or icon['repository']!=f"https://github.com/{build['repository']}": fail('icon subscription owner/repository is not dynamic/current')
    verify_geo(build)
    print(json.dumps({'generated_rulesets':len(generated),'client_directories':len(CLIENTS),'text_artifacts_verified':True,
                      'sing_box_json_verified':True,'China_Native_source_domains_present':len(domains-held-dead),
                      'icons_verified':len(icon['icons']),'date':build['built_at_utc']},ensure_ascii=False))
def verify_geo(build):
    from geo import fields, inspect_geoip, inspect_mmdb
    folder=ROOT/'Geo'
    manifest=json.loads((folder/'manifest.json').read_text('utf-8'))
    for name in ['Country.mmdb','ASN.mmdb','GeoIP.dat','GeoSite.dat']:
        data=(folder/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=manifest['resources'][name]['sha256']:
            fail('Geo resource checksum mismatch: '+name)
    inspect_mmdb(folder/'Country.mmdb','Country')
    inspect_mmdb(folder/'ASN.mmdb','ASN')
    inspect_geoip((folder/'GeoIP.dat').read_bytes())
    groups={}
    for key,wire,entry in fields((folder/'GeoSite.dat').read_bytes()):
        if key!=1 or wire!=2:fail('GeoSite invalid list entry')
        code=None;ex=set();su=set()
        for k,w,v in fields(entry):
            if k==1 and w==2:code=v.decode()
            elif k==2 and w==2:
                domain_type=0;value=None
                for a,b,c in fields(v):
                    if a==1 and b==0:domain_type=c
                    elif a==2 and b==2:value=c.decode()
                if domain_type not in (2,3) or value is None:fail('invalid GeoSite domain schema')
                (ex if domain_type==3 else su).add(value)
        if not code or code in groups:fail('missing or duplicate GeoSite code')
        groups[code]=(ex,su)
    if len(groups)!=len(build['rules']):fail('GeoSite group count mismatch')
    for row in build['rules']:
        source=json.loads((ROOT/'sing-box'/(row['name']+'.json')).read_text('utf-8'))['rules'][0]
        code=row['name'].replace(' ','-').upper()
        want=(set(source.get('domain',[])),set(source.get('domain_suffix',[])))
        if groups.get(code)!=want:fail('GeoSite/client contents differ: '+code)


if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'VERIFICATION FAILED: {exc}',file=sys.stderr); sys.exit(1)



