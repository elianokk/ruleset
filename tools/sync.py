from __future__ import annotations
import hashlib, io, json, os, subprocess, sys, tarfile, tempfile, urllib.request, urllib.error
from http.client import HTTPException
from pathlib import Path
from resolver import Source
from build import (ROOT, STATE, CACHE, ancestors, check_content_length, snapshot_domains,
                   valid_revision, write_if_changed)
from external_sources import fetch_commit, matches_text, sync_agh, sync_ai


def fetch(url, limit=25_000_000):
    api = url.startswith('https://api.github.com/')
    headers = {'User-Agent': 'ruleset-source-sync/1.0', 'Accept': 'application/vnd.github+json' if api else '*/*'}
    if api and os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=40) as response:
                data = response.read(limit + 1)
                length = getattr(response, 'headers', {}).get('Content-Length')
            if len(data) > limit:
                raise ValueError('oversized response: ' + url)
            check_content_length(data, length)
            return data
        except (OSError, HTTPException) as exc:
            if isinstance(exc, urllib.error.HTTPError):
                exc.close()
            if attempt == 2:
                raise


def parse_metacube_list(text):
    values, unsupported = set(), []
    for line_no, raw in enumerate(text.lstrip('\ufeff').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('include:'):
            unsupported.append({'line': line_no, 'value': line, 'reason': 'include'})
            continue
        if line.startswith('+.'):
            kind, value = 'domain', line[2:]
        elif line.startswith(('full:', 'domain:', 'regexp:', 'keyword:')):
            kind, value = line.split(':', 1)
        else:
            kind, value = 'full', line
        if kind in {'domain', 'full'}:
            value = value.lower().rstrip('.')
        values.add((kind, value))
    return values, unsupported


def resolve_metacube_file(name, geosite, stack=()):
    if name in stack:
        return set(), [{'value': name, 'reason': 'cyclic include', 'chain': list(stack) + [name]}]
    if Path(name).name != name or name in {'.', '..'}:
        return set(), [{'value': name, 'reason': 'unsafe include name'}]
    path = geosite / (name + '.list')
    if not path.is_file():
        return set(), [{'value': name, 'reason': 'included file missing'}]
    values, includes = parse_metacube_list(path.read_text('utf-8-sig'))
    unsupported = []
    for include in includes:
        child = include['value'].partition(':')[2].strip()
        child_values, errors = resolve_metacube_file(child, geosite, stack + (name,))
        values.update(child_values)
        unsupported.extend({'line': include['line'], 'include': child, **item} for item in errors)
    return values, unsupported


def source_values(source, name):
    if name not in source.direct:
        return set()
    return {(source.rules[rid].kind, source.rules[rid].value)
            for rid in source.resolve(name)
            if source.rules[rid].kind in {'domain', 'full', 'keyword', 'regexp'}}


MIN_GEOSITE_FILES = 300
MIN_V2FLY_FILES = 500


def _rule_files(archive, directory):
    entries = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as tar:
        for member in tar:
            parts = Path(member.name).parts
            if not member.isfile() or len(parts) < 3 or parts[-2] != directory:
                continue
            name = parts[-1]
            if directory == 'data' and len(parts) != 3:
                continue
            if directory == 'geosite':
                # Some tags occur in both geo and geo-lite, in either archive order.
                if not name.endswith('.list') or (parts[-3] == 'geo-lite' and name in entries):
                    continue
            if '/' in name or '\\' in name or name in {'.', '..'}:
                raise ValueError(f'unsafe {directory} rule filename')
            entries[name] = tar.extractfile(member).read()
    minimum = MIN_GEOSITE_FILES if directory == 'geosite' else MIN_V2FLY_FILES
    if len(entries) < minimum:
        raise ValueError(f'{directory} snapshot unexpectedly small: {len(entries)} files')
    if directory == 'geosite':
        for name, data in entries.items():
            try:
                data.decode('utf-8-sig')
            except UnicodeDecodeError as exc:
                raise ValueError(f'MetaCubeX: invalid UTF-8 in {name}') from exc
    return entries


def _cache_matches(directory, lock, repository):
    if lock.get('repository') != repository or not valid_revision(lock.get('commit')):
        return False
    try:
        archive = (directory.parent / 'source.tar.gz').read_bytes()
        if hashlib.sha256(archive).hexdigest() != lock.get('archive_sha256'):
            return False
        entries = _rule_files(archive, directory.name)
        pattern = '*.list' if directory.name == 'geosite' else '*'
        if {p.name for p in directory.glob(pattern) if p.is_file()} != entries.keys():
            return False
        return all(matches_text(directory / name, data) for name, data in entries.items())
    except (OSError, EOFError, ValueError, tarfile.TarError):
        return False


def _save_rule_files(directory, entries, archive, lock_path, lock):
    # Once writes begin, any failure must stop sync, never fall back to a mixed snapshot.
    for name, data in entries.items():
        write_if_changed(directory / name, data)
    pattern = '*.list' if directory.name == 'geosite' else '*'
    for path in directory.glob(pattern):
        if path.is_file() and path.name not in entries:
            path.unlink()
    write_if_changed(directory.parent / 'source.tar.gz', archive)
    write_if_changed(lock_path, (json.dumps(lock, indent=2) + '\n').encode())


def sync_metacube(source):
    cache=CACHE/'metacube'; geosite=cache/'geosite'; cache.mkdir(parents=True,exist_ok=True)
    lock_path=STATE/'registry'/'metacube-lock.json'
    before=json.loads(lock_path.read_text('utf-8')) if lock_path.exists() else {}
    record={'repository':'MetaCubeX/meta-rules-dat','branch':'meta','role':'geosite-cross-check-and-omission-probe',
            'lineage_group':'metacubex_aggregate','independent_confirmation':False,'traceable':True}
    try:
        commit = fetch_commit(fetch, record['repository'], record['branch'])
        changed = (commit != before.get('commit') or before.get('branch') != record['branch']
                   or not _cache_matches(geosite, before, record['repository']))
        if changed:
            archive = fetch('https://codeload.github.com/MetaCubeX/meta-rules-dat/tar.gz/' + commit, limit=120_000_000)
            entries = _rule_files(archive, 'geosite')
    except Exception as exc:
        if before.get('branch') != record['branch'] or not _cache_matches(geosite, before, record['repository']):
            return {**record, 'mode': 'unavailable', 'error': str(exc)}
        commit = before['commit']
        record.update(commit=commit, changed=False, mode='cached', fetch_error=str(exc))
    else:
        if changed:
            lock = {'repository': record['repository'], 'branch': record['branch'], 'commit': commit,
                    'archive_sha256': hashlib.sha256(archive).hexdigest(),
                    'lineage_group': record['lineage_group'], 'traceable': True}
            _save_rule_files(geosite, entries, archive, lock_path, lock)
        record.update(commit=commit, previous_commit=before.get('commit'), changed=changed, mode='fresh')
    mismatches, metacube_candidates = [], []
    meta_all_files = {p.stem for p in geosite.glob('*.list') if p.is_file()}
    meta_service_files={name for name in meta_all_files if not name.startswith(('category-','geolocation-')) and name!='cn'}
    v2fly_files={name for name in source.direct if not name.startswith(('category-','geolocation-')) and name!='cn' and (source.root/name).is_file()}
    v2fly_categories={name for name in source.direct if name.startswith('category-')}
    meta_categories={name for name in meta_all_files if name.startswith('category-')}
    only_meta_categories=sorted(meta_categories-v2fly_categories)
    only_v2fly_categories=sorted(v2fly_categories-meta_categories)
    common = sorted(v2fly_files & meta_service_files)
    common_categories = sorted(v2fly_categories & meta_categories)
    comparisons = [('service', name) for name in common] + [('category', name) for name in common_categories]
    for kind,name in comparisons:
        upstream_values=source_values(source,name)
        meta_values,unsupported=resolve_metacube_file(name,geosite)
        missing=sorted(upstream_values-meta_values); added=sorted(meta_values-upstream_values)
        if added:
            metacube_candidates.append({'service_tag':name,'candidate_type':kind,'status':'candidate',
                'reason':'MetaCubeX-only rules relative to pinned V2Fly source','lineage_group':'metacubex_aggregate',
                'independent_confirmation':False,'rules':[list(v) for v in added]})
        if missing or added or unsupported:
            mismatches.append({'kind':kind,'name':name,'v2fly_rules':len(upstream_values),'metacube_rules':len(meta_values),
                               'missing_in_metacube':len(missing),'only_in_metacube':len(added),
                               'missing_preview':missing[:8],'metacube_only_preview':added[:8],
                               'unsupported_records':unsupported[:8]})
    only_v2fly=sorted(v2fly_files-meta_service_files); only_meta=sorted(meta_service_files-v2fly_files)
    for kind, names, reason in (
        ('category', only_meta_categories, 'MetaCubeX-only category; map its members before publication'),
        ('service', only_meta, 'MetaCubeX-only file; classify and verify before publication'),
    ):
        for name in names:
            values, unsupported = resolve_metacube_file(name, geosite)
            metacube_candidates.append({'service_tag': name, 'status': 'candidate', 'candidate_type': kind,
                                        'reason': reason, 'lineage_group': record['lineage_group'],
                                        'independent_confirmation': False, 'rules': [list(v) for v in sorted(values)],
                                        'unsupported': unsupported[:100]})
    candidate_path=STATE/'metacube-candidates.jsonl'
    write_if_changed(candidate_path,(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in metacube_candidates)).encode())
    report={'repository':'MetaCubeX/meta-rules-dat','branch':'meta','commit':commit,'mode':record['mode'],
            'role':record['role'],'lineage_group':record['lineage_group'],'independent_confirmation':False,
            'v2fly_named_files':len(v2fly_files),'metacube_named_files':len(meta_service_files),
            'v2fly_category_files':len(v2fly_categories),'metacube_category_files':len(meta_categories),
            'only_in_v2fly_categories':only_v2fly_categories,'only_in_metacube_categories':only_meta_categories,
            'common_named_files':len(common),'common_category_files':len(common_categories),'only_in_v2fly_count':len(only_v2fly),'only_in_metacube_count':len(only_meta),
            'only_in_v2fly':only_v2fly,'only_in_metacube':only_meta,'content_mismatch_count':len(mismatches),
            'content_mismatches':mismatches,'candidate_count':len(metacube_candidates),'candidate_file':'.ruleset/metacube-candidates.jsonl'}
    write_if_changed(STATE/'metacube-diff.json',(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    record.update({'common_named_files':len(common),'only_in_v2fly_count':len(only_v2fly),
                   'only_in_metacube_count':len(only_meta),'content_mismatch_count':len(mismatches),
                   'candidate_count':len(metacube_candidates),
                   'report':'.ruleset/metacube-diff.json'})
    return record

def main():
    from review import load as load_review, decisions_report
    review_decisions = load_review()
    cache=CACHE/'v2fly'; cache.mkdir(parents=True,exist_ok=True)
    lock_path=cache/'lock.json'
    old=json.loads(lock_path.read_text('utf-8')) if lock_path.exists() else {}
    data_dir = cache / 'data'
    repository = 'v2fly/domain-list-community'
    report = {}
    try:
        commit = fetch_commit(fetch, repository, 'master')
        changed = commit != old.get('commit') or not _cache_matches(data_dir, old, repository)
        if changed:
            archive = fetch(f'https://codeload.github.com/{repository}/tar.gz/{commit}')
            entries = _rule_files(archive, 'data')
            # Parse the complete candidate snapshot before promoting it.
            with tempfile.TemporaryDirectory() as td:
                for name, data in entries.items():
                    (Path(td) / name).write_bytes(data)
                parsed = Source(td)
                if parsed.errors:
                    raise ValueError('upstream parse errors: ' + repr(parsed.errors[:3]))
    except Exception as exc:
        if not _cache_matches(data_dir, old, repository):
            raise
        report['v2fly'] = {'mode': 'cached', 'commit': old['commit'], 'fetch_error': str(exc)}
    else:
        if changed:
            old = {'repository': repository, 'commit': commit, 'archive_sha256': hashlib.sha256(archive).hexdigest(),
                   'role': 'classification-and-discovery', 'lineage_group': 'v2fly_family', 'traceable': True}
            _save_rule_files(data_dir, entries, archive, lock_path, old)
        report['v2fly'] = {'mode': 'fresh', 'commit': commit, 'changed': changed}
    source = Source(data_dir)
    metacube_record=sync_metacube(source)
    source_lock_path = STATE / 'source-lock.json'
    previous_source_lock = json.loads(source_lock_path.read_text('utf-8')) if source_lock_path.exists() else {}
    supplementary_locks = dict(previous_source_lock.get('supplementary_sources', {}))
    for key, fn, report_name in (
        ('agh', sync_agh, 'agh-diff.json'),
        ('ai_providers', sync_ai, 'ai-providers-diff.json'),
    ):
        try:
            supplementary_report, supplementary_lock = fn(fetch)
            report[key] = supplementary_report
            supplementary_locks[key] = supplementary_lock
        except Exception as exc:
            if key == 'agh':
                raise RuntimeError('Cannot verify current user_rules.yaml and AGH snapshot; publishing stopped') from exc
            cached_path = STATE / report_name
            cached = json.loads(cached_path.read_text('utf-8')) if cached_path.exists() else {}
            report[key] = {
                'mode': 'unavailable',
                'error': str(exc),
                'role': 'supplementary audit only; existing rules are retained',
                'cached_commit': cached.get('commit'),
            }
            if key in supplementary_locks:
                report[key]['retained_lock'] = supplementary_locks[key]
    from network_sources import sync as sync_network
    report['network'] = supplementary_locks['network'] = sync_network(fetch)
    inputs = hashlib.sha256()
    inputs.update(old['commit'].encode())
    fingerprint_paths=list((ROOT/'tools').glob('*.py')) + [p for p in (STATE/'registry').iterdir() if p.is_file()]
    fingerprint_paths.extend(p for p in [
        CACHE/'cn-additional-list.txt', STATE/'metacube-diff.json', STATE/'metacube-candidates.jsonl',
        STATE/'agh-diff.json', STATE/'ai-providers-diff.json', STATE/'ai-ip-candidates.json',
        CACHE/'agh-rules-cn/user_rules.yaml', CACHE/'agh-rules-cn/rules.txt', STATE/'pcdn.txt',
        STATE/'registry'/'external-approved.json', STATE/'apns.txt',
    ] if p.is_file())
    for path in sorted(fingerprint_paths):
        if path.name in {'known-tags.json','sukka-lock.json'}: continue
        inputs.update(path.name.encode()); inputs.update(path.read_bytes())
    fingerprint = inputs.hexdigest()
    stamp = STATE/'classification-input-hash.txt'
    coverage_path = STATE/'brand-coverage.json'
    prior = json.loads(coverage_path.read_text('utf-8')) if coverage_path.exists() else {}
    should_classify = not stamp.exists() or stamp.read_text().strip()!=fingerprint or not (STATE/'manifest.json').exists()
    if 'company_tags' not in prior or 'brand_review' not in prior:
        should_classify = True
    if should_classify:
        env=os.environ.copy();env['RULESET_DLC_DIR']=str(cache)
        run=subprocess.run([sys.executable,str(ROOT/'tools'/'classify.py')],cwd=ROOT,env=env)
        if run.returncode: raise RuntimeError('classification failed; generated output will not be published')
        write_if_changed(stamp, (fingerprint+'\n').encode())
    coverage = json.loads(coverage_path.read_text('utf-8'))
    report['new_brand_candidates'] = sorted(set(coverage['brand_candidates']) - set(prior.get('company_tags', [])))
    report['product_candidates'] = {b['name']: b['product_candidates'] for b in coverage['brands'] if b['product_candidates']}
    report['classification'] = 'rebuilt' if should_classify else 'reused-unchanged'
    report['manual_review_decisions'] = len(review_decisions)
    report['event'] = os.getenv('GITHUB_EVENT_NAME','local')
    report['run_id'] = os.getenv('GITHUB_RUN_ID')
    report['run_attempt'] = os.getenv('GITHUB_RUN_ATTEMPT')
    license_path = ROOT/'licenses'/'v2fly-domain-list-community-MIT.txt'
    if not license_path.exists():
        write_if_changed(license_path, fetch('https://raw.githubusercontent.com/v2fly/domain-list-community/'+old['commit']+'/LICENSE'))
    baseline_path=STATE/'registry'/'known-tags.json'
    baseline=json.loads(baseline_path.read_text('utf-8')) if baseline_path.exists() else []
    candidates=[]
    new_tags = set(source.direct) - set(baseline)
    report['new_category_tags'] = sorted(tag for tag in new_tags if tag.startswith('category-'))
    for tag in sorted(new_tags):
        if tag.startswith('category-') or tag.startswith('geolocation-'): continue
        values=[{'type':source.rules[i].kind,'value':source.rules[i].value,'attrs':source.rules[i].attrs} for i in sorted(source.direct[tag])]
        candidates.append({'service_tag':tag,'status':'candidate','origin_commit':old['commit'],'lineage_group':'v2fly_family','traceable':True,'records':values})
    write_if_changed(STATE/'candidates.jsonl',(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in candidates)).encode())
    review_report = decisions_report()
    review_report.update({'event':os.getenv('GITHUB_EVENT_NAME','local'), 'run_id':os.getenv('GITHUB_RUN_ID'),
                          'run_attempt':os.getenv('GITHUB_RUN_ATTEMPT'), 'source_commit':old['commit']})
    write_if_changed(STATE/'review-report.json',(json.dumps(review_report,ensure_ascii=False,indent=2)+'\n').encode())
    # This coverage source contributes a difference report; DNS acceleration is not route ownership.
    try:
        from dns_policy import sync as sync_dns
        lock_dns = sync_dns(fetch)
        raw=(CACHE/'dnsmasq-china.conf').read_bytes()
        names=set()
        for line in raw.decode('utf-8').splitlines():
            if line.startswith('server=/'): names.add(line.split('/')[1].lower())
        covered = snapshot_domains()
        for path in (STATE/'canonical').glob('*.canonical.txt'):
            for line in path.read_text('utf-8').splitlines():
                if line.startswith('DOMAIN-SUFFIX,'): covered.add(line.split(',',1)[1])
        missing = sorted(d for d in names if not any(a in covered for a in [d,*ancestors(d)]))
        write_if_changed(STATE/'dnsmasq-coverage-missing.json', (json.dumps({'role':'discovery-only','missing_count':len(missing),'domains':missing},ensure_ascii=False,indent=2)+'\n').encode())
        report['dnsmasq']={'mode':'fresh','coverage_missing':len(missing),'domains':len(names),'sha256':hashlib.sha256(raw).hexdigest(),'role':'DNS-only policies and difference report','lineage_group':'dnsmasq_china','commit':lock_dns['commit']}
    except Exception as exc:
        raise RuntimeError('DNS snapshot validation failed, publishing stopped') from exc
    try:
        commit = fetch_commit(fetch, 'SukkaW/Surge', 'master')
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
    report['metacube']=metacube_record
    report['new_service_candidates']=len(candidates)
    write_if_changed(STATE/'sync-report.json',(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    # Keep first-build review history separate from the current pinned upstream.
    lock={'primary':old,'discovery_sources':report,'supplementary_sources':supplementary_locks,
          'excluded':['blackmatrix7/ios_rule_script']}
    write_if_changed(STATE/'source-lock.json',(json.dumps(lock,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'source_sync':report['v2fly'],'new_candidates':len(candidates)},ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('SOURCE SYNC FAILED: '+str(exc),file=sys.stderr);sys.exit(1)
