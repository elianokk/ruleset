from __future__ import annotations
import hashlib, io, json, os, subprocess, sys, tarfile, urllib.request, urllib.error
from pathlib import Path
from build import ROOT, STATE, CACHE, write_if_changed, parse_source_text, ancestors


def fetch(url, limit=25_000_000):
    headers={'User-Agent':'ruleset-source-sync/1.0','Accept':'application/vnd.github+json' if url.startswith('https://api.github.com/') else '*/*'}
    if url.startswith('https://api.github.com/') and os.getenv('GH_TOKEN'):
        headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=40) as response:
                data=response.read(limit+1)
            if len(data)>limit: raise ValueError('oversized response: '+url)
            return data
        except Exception:
            if attempt==2: raise
    raise AssertionError('unreachable')


def main():
    cache=CACHE/'v2fly'; cache.mkdir(parents=True,exist_ok=True)
    lock_path=cache/'lock.json'
    old=json.loads(lock_path.read_text('utf-8')) if lock_path.exists() else {}
    report={}; changed=False
    try:
        obj=json.loads(fetch('https://api.github.com/repos/v2fly/domain-list-community/commits/master'))
        commit=obj['sha']
        if commit!=old.get('commit') or not (cache/'data').is_dir():
            archive=fetch('https://codeload.github.com/v2fly/domain-list-community/tar.gz/'+commit)
            entries={}
            with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as tar:
                for member in tar.getmembers():
                    parts=Path(member.name).parts
                    if len(parts)==3 and parts[1]=='data' and member.isfile():
                        name=parts[2]
                        if '/' in name or '\\' in name or name in {'.','..'}: raise ValueError('unsafe upstream name')
                        entries[name]=tar.extractfile(member).read()
            if len(entries)<500: raise ValueError(f'upstream data unexpectedly small: {len(entries)} files')
            # Parse the complete candidate snapshot before promoting it.
            import tempfile
            from resolver import Source
            with tempfile.TemporaryDirectory() as td:
                for name,data in entries.items(): (Path(td)/name).write_bytes(data)
                parsed=Source(td)
                if parsed.errors: raise ValueError('upstream parse errors: '+repr(parsed.errors[:3]))
            for name,data in entries.items(): write_if_changed(cache/'data'/name,data)
            for p in (cache/'data').iterdir():
                if p.is_file() and p.name not in entries: p.unlink()
            write_if_changed(cache/'source.tar.gz',archive)
            old={'repository':'v2fly/domain-list-community','commit':commit,'archive_sha256':hashlib.sha256(archive).hexdigest(),
                 'role':'classification-and-discovery','lineage_group':'v2fly_family','traceable':True}
            write_if_changed(lock_path,(json.dumps(old,indent=2)+'\n').encode())
            changed=True
        report['v2fly']={'mode':'fresh','commit':commit,'changed':changed}
    except Exception as exc:
        if not old or not (cache/'data').is_dir(): raise
        report['v2fly']={'mode':'cached','commit':old['commit'],'fetch_error':str(exc)}
    inputs = hashlib.sha256()
    inputs.update(old['commit'].encode())
    for path in sorted(list((ROOT/'tools').glob('*.py')) + list((STATE/'registry').glob('*.json'))):
        if path.name in {'known-tags.json','sukka-lock.json'}: continue
        inputs.update(path.name.encode()); inputs.update(path.read_bytes())
    fingerprint = inputs.hexdigest()
    stamp = STATE/'classification-input-hash.txt'
    should_classify = not stamp.exists() or stamp.read_text().strip()!=fingerprint or not (STATE/'manifest.json').exists()
    if should_classify:
        env=os.environ.copy();env['RULESET_DLC_DIR']=str(cache)
        run=subprocess.run([sys.executable,str(ROOT/'tools'/'classify.py')],cwd=ROOT,env=env)
        if run.returncode: raise RuntimeError('classification failed; generated output will not be published')
        write_if_changed(stamp, (fingerprint+'\n').encode())
    report['classification'] = 'rebuilt' if should_classify else 'reused-unchanged'
    license_path = ROOT/'licenses'/'v2fly-domain-list-community-MIT.txt'
    if not license_path.exists():
        write_if_changed(license_path, fetch('https://raw.githubusercontent.com/v2fly/domain-list-community/'+old['commit']+'/LICENSE'))
    from resolver import Source
    source=Source(cache/'data')
    baseline_path=STATE/'registry'/'known-tags.json'
    baseline=json.loads(baseline_path.read_text('utf-8')) if baseline_path.exists() else []
    candidates=[]
    report['new_category_tags'] = sorted(tag for tag in set(source.direct)-set(baseline) if tag.startswith('category-'))
    for tag in sorted(set(source.direct)-set(baseline)):
        if tag.startswith('category-') or tag.startswith('geolocation-'): continue
        values=[{'type':source.rules[i].kind,'value':source.rules[i].value,'attrs':source.rules[i].attrs} for i in sorted(source.direct[tag])]
        candidates.append({'service_tag':tag,'status':'candidate','origin_commit':old['commit'],'lineage_group':'v2fly_family','traceable':True,'records':values})
    write_if_changed(STATE/'candidates.jsonl',(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in candidates)).encode())
    # This coverage source contributes a difference report; DNS acceleration is not route ownership.
    try:
        raw=fetch('https://raw.githubusercontent.com/felixonmars/dnsmasq-china-list/master/accelerated-domains.china.conf')
        write_if_changed(CACHE/'dnsmasq-china.conf',raw)
        names=set()
        for line in raw.decode('utf-8').splitlines():
            if line.startswith('server=/'): names.add(line.split('/')[1].lower())
        covered, _ = parse_source_text((CACHE/'cn-additional-list.txt').read_text('utf-8-sig'))
        for path in (STATE/'canonical').glob('*.canonical.txt'):
            for line in path.read_text('utf-8').splitlines():
                if line.startswith('DOMAIN-SUFFIX,'): covered.add(line.split(',',1)[1])
        missing = sorted(d for d in names if not any(a in covered for a in [d,*ancestors(d)]))
        write_if_changed(STATE/'dnsmasq-coverage-missing.json', (json.dumps({'role':'discovery-only','missing_count':len(missing),'domains':missing},ensure_ascii=False,indent=2)+'\n').encode())
        report['dnsmasq']={'mode':'fresh','coverage_missing':len(missing),'domains':len(names),'sha256':hashlib.sha256(raw).hexdigest(),'role':'coverage-difference-only','lineage_group':'dnsmasq_china'}
    except Exception as exc:report['dnsmasq']={'mode':'unavailable','error':str(exc),'role':'coverage-difference-only'}
    try:
        commit=json.loads(fetch('https://api.github.com/repos/SukkaW/Surge/commits/master'))['sha']
        previous=STATE/'registry'/'sukka-lock.json'
        before=json.loads(previous.read_text('utf-8')) if previous.exists() else {}
        record={'repository':'SukkaW/Surge','commit':commit,'previous_commit':before.get('commit'),
                'changed':commit!=before.get('commit'),'role':'discovery-and-conflict-signal','traceable':True,'lineage_group':'sukka_editorial'}
        if before.get('commit') and before['commit'] != commit:
            comparison=json.loads(fetch('https://api.github.com/repos/SukkaW/Surge/compare/'+before['commit']+'...'+commit))
            record['changed_files']=[{'path':x['filename'],'status':x['status'],'changes':x['changes']} for x in comparison.get('files',[])]
            record['compare_url']=comparison.get('html_url')
        write_if_changed(previous,(json.dumps({'commit':commit},indent=2)+'\n').encode())
        report['sukka']=record
    except Exception as exc:report['sukka']={'mode':'unavailable','error':str(exc),'role':'discovery-and-conflict-signal'}
    report['new_service_candidates']=len(candidates)
    write_if_changed(STATE/'sync-report.json',(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    # Keep first-build review history separate from the current pinned upstream.
    lock={'primary':old,'discovery_sources':report,'excluded':['blackmatrix7/ios_rule_script']}
    write_if_changed(STATE/'source-lock.json',(json.dumps(lock,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'source_sync':report['v2fly'],'new_candidates':len(candidates)},ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('SOURCE SYNC FAILED: '+str(exc),file=sys.stderr);sys.exit(1)
