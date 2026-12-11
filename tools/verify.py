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
    empty = set(build.get('pcdn', {}).get('empty_rulesets', []))
    wanted_names = {OUTPUT_NAME.get(r['name'], r['name']) for r in generated} - empty
    special_names = {'pcdn', 'Ads', 'Telemetry', 'APNs', 'APNs-IP'}
    if set(expected) != wanted_names | special_names: fail('build/canonical inventory mismatch')
    generated = [r for r in generated if OUTPUT_NAME.get(r['name'], r['name']) not in empty]
    from pcdn import load as load_pcdn
    pcdn = load_pcdn()
    blockers = [pcdn, load_pcdn(STATE/'Ads.txt'), load_pcdn(STATE/'Telemetry.txt')]
    binary_cache=json.loads((STATE/'compiler-input-hashes.json').read_text('utf-8'))
    for row in generated:
        name=row['name']; outname=OUTPUT_NAME.get(name,name); safe=safe_name(outname)
        built=expected.get(outname)
        if not built: fail(f'missing build manifest entry: {outname}')
        portable=json.loads((ROOT/'sing-box'/(safe+'.json')).read_text('utf-8'))['rules'][0]
        want_exact=set(portable.get('domain',[])); want_suffix=set(portable.get('domain_suffix',[]))
        if any(b.declared_match(d) for b in blockers for d in want_exact) or any(b.declared_match(d, suffix=True) for b in blockers for d in want_suffix):
            fail('Blocking domain reappeared in routing rules: ' + outname)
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
    blocked_sets=[json.loads((ROOT/'sing-box'/(name+'.json')).read_text('utf-8'))['rules'][0] for name in ('pcdn','Ads','Telemetry')]
    blocked_exact={d for b in blocked_sets for d in b.get('domain', [])}; blocked_suffix={d for b in blocked_sets for d in b.get('domain_suffix', [])}
    blocked={d for d in domains if d in blocked_exact or any(a in blocked_suffix for a in [d,*ancestors(d)])}
    missing={d for d in domains-held-dead-foreign-blocked if d not in exacts and not any(a in suffixes for a in [d,*ancestors(d)])}
    if missing: fail(f'{len(missing)} source domains missing from China-Native; examples: {sorted(missing)[:10]}')
    icon=json.loads((ROOT/'icons'/'icons.json').read_text('utf-8'))
    required={'name','description','author','repository','update_date','icons'}
    if set(icon)!=required: fail(f'icon subscription fields differ: {set(icon)}')
    if 'updated_at' in json.dumps(icon): fail('per-icon updated_at must not be present')
    if icon['author']!=build['repository'].split('/')[0] or icon['repository']!=f"https://github.com/{build['repository']}": fail('icon subscription owner/repository is not dynamic/current')
    verify_apns(build)
    for name in ('pcdn', 'Ads', 'Telemetry'):
        verify_blocking(build, binary_cache, name)
    verify_geo(build)
    print(json.dumps({'generated_rulesets':len(build['rules']),'client_directories':len(CLIENTS),'text_artifacts_verified':True,
                      'sing_box_json_verified':True,'China_Native_source_domains_present':len(domains-held-dead-foreign-blocked), 'PCDN_source_domains_excluded':len(blocked),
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
        code=None;items={0:set(),1:set(),2:set(),3:set()}
        for k,w,v in fields(entry):
            if k==1 and w==2:code=v.decode()
            elif k==2 and w==2:
                domain_type=0;value=None
                for a,b,c in fields(v):
                    if a==1 and b==0:domain_type=c
                    elif a==2 and b==2:value=c.decode()
                if domain_type not in items or value is None:fail('invalid GeoSite domain schema')
                items[domain_type].add(value)
        if not code or code in groups:fail('missing or duplicate GeoSite code')
        groups[code]=items
    if len(groups)!=len(build['rules']):fail('GeoSite group count mismatch')
    for row in build['rules']:
        source=json.loads((ROOT/'sing-box'/(row['name']+'.json')).read_text('utf-8'))['rules'][0]
        code=row['name'].replace(' ','-').upper()
        want={0:set(source.get('domain_keyword',[])),1:set(source.get('domain_regex',[])),2:set(source.get('domain_suffix',[])),3:set(source.get('domain',[]))}
        if groups.get(code)!=want:fail('GeoSite/client contents differ: '+code)



def verify_apns(build):
    import yaml
    from apns import load as load_apns

    source = load_apns()
    groups = {
        'APNs': {kind: set(source[kind]) for kind in ('DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD')},
        'APNs-IP': {kind: set(source[kind]) for kind in ('IP-CIDR', 'IP-CIDR6')},
    }
    expected_report = {
        'source_rules': sum(len(values) for values in source.values()),
        'counts': {kind: len(values) for kind, values in source.items()},
        'policy': 'direct',
        'groups': {name: {kind: len(values) for kind, values in group.items()} for name, group in groups.items()},
    }
    actual_report = json.loads((STATE / 'apns-report.json').read_text('utf-8'))
    if actual_report != expected_report: fail('APNs source/report mismatch')

    by_name = {row['name']: row for row in build['rules']}
    for name, group in groups.items():
        exact = set(group.get('DOMAIN', set()))
        suffix = set(group.get('DOMAIN-SUFFIX', set()))
        keywords = set(group.get('DOMAIN-KEYWORD', set()))
        cidrs = {value.split(',', 1)[0] for kind in ('IP-CIDR', 'IP-CIDR6') for value in group.get(kind, set())}
        built = by_name.get(name)
        if not built: fail(f'missing APNs build manifest entry: {name}')
        counts = (len(exact), len(suffix), len(keywords), len(cidrs))
        got = (built.get('exact_count', 0), built.get('suffix_count', 0),
               built.get('domain_keyword_count', 0), built.get('ip_cidr_count', 0))
        if got != counts or built.get('total') != sum(counts): fail(f'APNs build count mismatch: {name}')

        for client, ext in CLIENTS.items():
            path = ROOT / client / (safe_name(name) + ext)
            if not path.is_file() or not path.stat().st_size: fail(f'missing or empty APNs artifact: {client}/{path.name}')
            if client in {'Mihomo', 'Stash'}:
                # Binary rule sets carry exact/suffix rules; keyword rules use the YAML companion.
                companion = ROOT / client / 'APNs.yaml'
                if name == 'APNs' and keywords:
                    if not companion.is_file(): fail(f'missing APNs keyword companion: {client}')
                    if yaml.safe_load(companion.read_text('utf-8')) != {
                        'payload': [f'DOMAIN-KEYWORD,{value}' for value in sorted(keywords)]
                    }: fail(f'APNs keyword companion mismatch: {client}')
                continue
            if client == 'sing-box':
                obj = json.loads(path.with_suffix('.json').read_text('utf-8'))
                if obj.get('version') != 2 or len(obj.get('rules', [])) != 1: fail(f'APNs sing-box JSON schema mismatch: {name}')
                rule = obj['rules'][0]
                if (set(rule.get('domain', [])), set(rule.get('domain_suffix', [])),
                    set(rule.get('domain_keyword', [])), set(rule.get('ip_cidr', []))) != (exact, suffix, keywords, cidrs):
                    fail(f'APNs sing-box JSON mismatch: {name}')
                srs = ROOT / client / (safe_name(name) + '.srs')
                if not srs.is_file() or not srs.stat().st_size: fail(f'missing or empty APNs SRS: {name}')
                continue
            if client == 'Egern':
                obj = yaml.safe_load(path.read_text('utf-8')) or {}
                want = {}
                for key, values in (('domain_set', exact), ('domain_suffix_set', suffix),
                                    ('domain_keyword_set', keywords), ('ip_cidr_set', cidrs)):
                    if values: want[key] = sorted(values)
                if obj != want: fail(f'Egern APNs YAML mismatch: {name}')
                continue
            actual = set(lines(path))
            if client == 'Quantumult-X':
                want = {f'host,{value},direct' for value in exact}
                want |= {f'host-suffix,{value},direct' for value in suffix}
                want |= {f'host-keyword,{value},direct' for value in keywords}
                want |= {f'ip-cidr,{value.split(",", 1)[0]},direct,no-resolve' for value in group.get('IP-CIDR', set())}
                want |= {f'ip6-cidr,{value.split(",", 1)[0]},direct,no-resolve' for value in group.get('IP-CIDR6', set())}
            else:
                want = {f'DOMAIN,{value}' for value in exact}
                want |= {f'DOMAIN-SUFFIX,{value}' for value in suffix}
                want |= {f'DOMAIN-KEYWORD,{value}' for value in keywords}
                want |= {f'IP-CIDR,{value}' for value in group.get('IP-CIDR', set())}
                want |= {f'IP-CIDR6,{value}' for value in group.get('IP-CIDR6', set())}
            if actual != want: fail(f'{client} APNs rules mismatch: {name}')


def verify_blocking(build, binary_cache, name):
    import yaml
    from pcdn import load
    from build import digest_rules, render_for_client
    rules=load(STATE/('pcdn.txt' if name=='pcdn' else name+'.txt')); report=build['blocking'][name]
    if report != json.loads((STATE/(name.lower()+'-report.json')).read_text('utf-8')): fail('PCDN report mismatch')
    row=next(r for r in build['rules'] if r['name']==name)
    obj=json.loads((ROOT/'sing-box'/(name+'.json')).read_text('utf-8'))
    if obj.get('version') != 2 or len(obj.get('rules', [])) != 1: fail('PCDN sing-box schema mismatch')
    source=obj['rules'][0]; ex=source.get('domain',[]); su=source.get('domain_suffix',[])
    if len(ex)!=row['exact_count'] or len(su)!=row['suffix_count']: fail('PCDN domain count mismatch')
    for key, values in rules.singbox_extra().items():
        if source.get(key)!=values: fail('PCDN sing-box advanced rule lost: '+key)
    for client,ext in CLIENTS.items():
        path=ROOT/client/(name+ext)
        if not path.is_file() or not path.stat().st_size: fail('PCDN output missing: '+client)
        if client in {'Mihomo','Stash','sing-box'}:
            proof=binary_cache.get(name+':'+client,{})
            compiler='sing-box-v1.14.8' if client=='sing-box' else 'mihomo-v1.19.34'
            digest=digest_rules(set(ex),set(su),compiler,rules.singbox_extra() if client=='sing-box' else None)
            if proof.get('input')!=digest or proof.get('output_sha256')!=hashlib.sha256(path.read_bytes()).hexdigest():
                fail('PCDN compiled binary mismatch: '+client)
            if client=='Stash' and path.read_bytes()!=(ROOT/'Mihomo'/(name+'.mrs')).read_bytes(): fail('PCDN MRS mismatch')
            if client=='sing-box': continue
            extra,missing=rules.text_extra(client)
            domains=[f'DOMAIN,{v}' for v in ex]+[f'DOMAIN-SUFFIX,{v}' for v in su]
            coverage=report['client_coverage'][client]
            if not extra:
                if coverage.get('primary')!=name+'.mrs':fail('MRS-only blocking coverage mismatch: '+client)
                continue
            primary=ROOT/client/(name+'.yaml')
            got=yaml.safe_load(primary.read_text('utf-8'))
            if got!={'payload':domains+extra}:fail('PCDN complete classical rules mismatch: '+client)
            coverage=report['client_coverage'][client]
            if coverage.get('primary')!=name+'.yaml' or coverage.get('total')!=len(domains)+len(extra):
                fail('PCDN complete coverage report mismatch: '+client)
            for line in extra:
                kind,value=line.split(',',1)
                if kind=='DOMAIN-REGEX':re.compile(value)
            continue
        extra,missing=rules.text_extra(client)
        if missing!=report['client_coverage'][client]['unrepresented']:fail('PCDN capability report mismatch: '+client)
        baseline=render_for_client(client,ex,su,'reject').decode()
        if client=='Egern':
            baseline_obj=yaml.safe_load(baseline)
            baseline_obj.update({k+'_set':v for k,v in extra.items()})
            if yaml.safe_load(path.read_text('utf-8'))!=baseline_obj:fail('PCDN Egern semantic mismatch')
        elif path.read_text('utf-8')!=baseline+''.join(v+'\n' for v in extra):
            fail('PCDN text semantic mismatch: '+client)
    example=(ROOT/'Quantumult-X'/'订阅示例.conf').read_text('utf-8')
    if example.index('/'+name+'.list')>example.index('/China.list'):fail('QX blocking rules must precede China')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'VERIFICATION FAILED: {exc}',file=sys.stderr); sys.exit(1)



