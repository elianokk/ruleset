from __future__ import annotations
import hashlib, io, json, os, subprocess, sys, tarfile, tempfile, urllib.request, urllib.error
from http.client import HTTPException
from pathlib import Path
from resolver import Source
from build import (ROOT, STATE, CACHE, ancestors, check_content_length, snapshot_domains,
                   valid_revision, write_if_changed)
from catalog_audit import DIRECT
from external_sources import fetch_commit, matches_text, sync_agh, sync_ai


def fetch(url, limit=25_000_000):
    api = url.startswith('https://api.github.com/')
    headers = {'User-Agent': 'ruleset-source-sync/1.0', 'Accept': 'application/vnd.github+json' if api else '*/*'}
    if api and os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    retries = 2
    while True:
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
            if not retries:
                raise
            retries -= 1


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


def _read_json(path, default):
    try:
        return json.loads(path.read_text('utf-8'))
    except FileNotFoundError:
        return default


def _write_report(name, report):
    write_if_changed(STATE / name, (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())


def _write_candidates(path, candidates):
    lines = (json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n' for row in candidates)
    write_if_changed(path, ''.join(lines).encode())


def sync_metacube(source):
    cache=CACHE/'metacube'; geosite=cache/'geosite'; cache.mkdir(parents=True,exist_ok=True)
    lock_path=STATE/'registry'/'metacube-lock.json'
    before = _read_json(lock_path, {})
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
    _write_candidates(STATE / 'metacube-candidates.jsonl', metacube_candidates)
    report={'repository':'MetaCubeX/meta-rules-dat','branch':'meta','commit':commit,'mode':record['mode'],
            'role':record['role'],'lineage_group':record['lineage_group'],'independent_confirmation':False,
            'v2fly_named_files':len(v2fly_files),'metacube_named_files':len(meta_service_files),
            'v2fly_category_files':len(v2fly_categories),'metacube_category_files':len(meta_categories),
            'only_in_v2fly_categories':only_v2fly_categories,'only_in_metacube_categories':only_meta_categories,
            'common_named_files':len(common),'common_category_files':len(common_categories),'only_in_v2fly_count':len(only_v2fly),'only_in_metacube_count':len(only_meta),
            'only_in_v2fly':only_v2fly,'only_in_metacube':only_meta,'content_mismatch_count':len(mismatches),
            'content_mismatches':mismatches,'candidate_count':len(metacube_candidates),'candidate_file':'.ruleset/metacube-candidates.jsonl'}
    _write_report('metacube-diff.json', report)
    record.update({'common_named_files':len(common),'only_in_v2fly_count':len(only_v2fly),
                   'only_in_metacube_count':len(only_meta),'content_mismatch_count':len(mismatches),
                   'candidate_count':len(metacube_candidates),
                   'report':'.ruleset/metacube-diff.json'})
    return record


def _validated_source(directory):
    source = Source(directory)
    if source.errors:
        raise ValueError('upstream parse errors: ' + repr(source.errors[:3]))
    return source


def _cached_ai_commit():
    try:
        cached = json.loads((STATE / 'ai-providers-diff.json').read_text('utf-8'))
    except (FileNotFoundError, ValueError):
        return None
    return cached.get('commit') if isinstance(cached, dict) else None


def _sync_v2fly():
    repository = 'v2fly/domain-list-community'
    cache = CACHE / 'v2fly'
    data_dir = cache / 'data'
    lock_path = cache / 'lock.json'
    lock = _read_json(lock_path, {})

    def cached(error):
        if not _cache_matches(data_dir, lock, repository):
            raise error
        status = {'mode': 'cached', 'commit': lock['commit'], 'fetch_error': str(error)}
        return _validated_source(data_dir), lock, status

    try:
        commit = fetch_commit(fetch, repository, 'master')
        changed = commit != lock.get('commit') or not _cache_matches(data_dir, lock, repository)
        if changed:
            archive = fetch(f'https://codeload.github.com/{repository}/tar.gz/{commit}')
            entries = _rule_files(archive, 'data')
    except Exception as exc:
        return cached(exc)

    if changed:
        # Reject bad upstream rules, but propagate local staging and write failures.
        with tempfile.TemporaryDirectory() as td:
            for name, data in entries.items():
                (Path(td) / name).write_bytes(data)
            try:
                _validated_source(td)
            except ValueError as exc:
                return cached(exc)
        lock = {'repository': repository, 'commit': commit, 'archive_sha256': hashlib.sha256(archive).hexdigest(),
                'role': 'classification-and-discovery', 'lineage_group': 'v2fly_family', 'traceable': True}
        _save_rule_files(data_dir, entries, archive, lock_path, lock)
    return _validated_source(data_dir), lock, {'mode': 'fresh', 'commit': commit, 'changed': changed}


def _sync_supplementary(report):
    from network_sources import sync as sync_network

    previous = _read_json(STATE / 'source-lock.json', {})
    locks = previous.get('supplementary_sources', {})
    try:
        report['agh'], locks['agh'] = sync_agh(fetch)
    except Exception as exc:
        raise RuntimeError('Cannot verify current user_rules.yaml and AGH snapshot; publishing stopped') from exc
    try:
        report['ai_providers'], locks['ai_providers'] = sync_ai(fetch)
    except Exception as exc:
        audit = {'mode': 'unavailable', 'error': str(exc),
                 'role': 'supplementary audit only; existing rules are retained',
                 'cached_commit': _cached_ai_commit()}
        if 'ai_providers' in locks:
            audit['retained_lock'] = locks['ai_providers']
        report['ai_providers'] = audit
    report['network'] = locks['network'] = sync_network(fetch)
    return locks


def _classification_fingerprint(commit):
    inputs = hashlib.sha256(commit.encode())
    paths = list((ROOT / 'tools').glob('*.py'))
    paths.extend(p for p in (STATE / 'registry').iterdir() if p.is_file())
    paths.extend(p for p in [
        CACHE / 'cn-additional-list.txt', STATE / 'metacube-diff.json', STATE / 'metacube-candidates.jsonl',
        STATE / 'agh-diff.json', STATE / 'ai-providers-diff.json', STATE / 'ai-ip-candidates.json',
        CACHE / 'agh-rules-cn/user_rules.yaml', CACHE / 'agh-rules-cn/rules.txt', STATE / 'pcdn.txt',
        STATE / 'registry' / 'external-approved.json', STATE / 'apns.txt',
    ] if p.is_file())
    for path in sorted(paths):
        if path.name not in {'known-tags.json', 'sukka-lock.json'}:
            inputs.update(path.name.encode())
            inputs.update(path.read_bytes())
    return inputs.hexdigest()


def _classification_json(name):
    try:
        return _read_json(STATE / name, None)
    except (ValueError, IsADirectoryError):
        return None


def _classification_error(coverage):
    manifest = _classification_json('manifest.json')
    if not isinstance(manifest, list) or not manifest:
        return 'missing or invalid manifest.json'
    missing = set(DIRECT)
    for index, row in enumerate(manifest, 1):
        if not isinstance(row, dict) or not isinstance(row.get('name'), str) or not row['name'].strip():
            return f'manifest.json: invalid record {index}'
        if row.get('status') == 'generated':
            missing.discard(row['name'])
    if missing:
        return 'manifest.json: missing generated aggregates: ' + ', '.join(sorted(missing))
    if not isinstance(coverage, dict):
        return 'missing or invalid brand-coverage.json'
    fields = {'company_tags': list, 'brand_review': dict, 'brand_candidates': list, 'brands': list}
    for name, expected in fields.items():
        if not isinstance(coverage.get(name), expected):
            return f'brand-coverage.json: missing or invalid {name}'
    return None


def _classify(commit):
    fingerprint = _classification_fingerprint(commit)
    stamp = STATE / 'classification-input-hash.txt'
    prior = _classification_json('brand-coverage.json')
    reuse = (stamp.is_file() and stamp.read_text().strip() == fingerprint
             and _classification_error(prior) is None)
    coverage = prior
    if not reuse:
        env = dict(os.environ, RULESET_DLC_DIR=str(CACHE / 'v2fly'))
        run = subprocess.run([sys.executable, str(ROOT / 'tools' / 'classify.py')], cwd=ROOT, env=env)
        if run.returncode:
            raise RuntimeError('classification failed; generated output will not be published')
        coverage = _classification_json('brand-coverage.json')
        if error := _classification_error(coverage):
            raise RuntimeError(f'incomplete classification output: {error}')
    tags = prior.get('company_tags') if isinstance(prior, dict) else None
    result = {
        'new_brand_candidates': sorted(set(coverage['brand_candidates']) - set(tags if isinstance(tags, list) else [])),
        'product_candidates': {b['name']: b['product_candidates'] for b in coverage['brands'] if b['product_candidates']},
        'classification': 'reused-unchanged' if reuse else 'rebuilt',
    }
    if not reuse:
        write_if_changed(stamp, (fingerprint + '\n').encode())
    return result


def _new_candidates(source, commit):
    baseline = _read_json(STATE / 'registry' / 'known-tags.json', [])
    new_tags = sorted(set(source.direct) - set(baseline))
    categories = [tag for tag in new_tags if tag.startswith('category-')]
    candidates = []
    for tag in new_tags:
        if tag.startswith(('category-', 'geolocation-')):
            continue
        rules = (source.rules[i] for i in sorted(source.direct[tag]))
        values = [{'type': rule.kind, 'value': rule.value, 'attrs': rule.attrs} for rule in rules]
        candidates.append({'service_tag': tag, 'status': 'candidate', 'origin_commit': commit,
                           'lineage_group': 'v2fly_family', 'traceable': True, 'records': values})
    _write_candidates(STATE / 'candidates.jsonl', candidates)
    return categories, len(candidates)


def _sync_dns():
    # DNS acceleration contributes a difference report only, never route ownership.
    try:
        from dns_policy import sync as sync_dns
        lock = sync_dns(fetch)
        raw = (CACHE / 'dnsmasq-china.conf').read_bytes()
        names = {line.split('/')[1].lower() for line in raw.decode('utf-8').splitlines() if line.startswith('server=/')}
        covered = snapshot_domains()
        for path in (STATE / 'canonical').glob('*.canonical.txt'):
            for line in path.read_text('utf-8').splitlines():
                if line.startswith('DOMAIN-SUFFIX,'):
                    covered.add(line.split(',', 1)[1])
        missing = sorted(d for d in names if d not in covered and not any(a in covered for a in ancestors(d)))
        _write_report('dnsmasq-coverage-missing.json', {
            'role': 'discovery-only', 'missing_count': len(missing), 'domains': missing})
        return {'mode': 'fresh', 'coverage_missing': len(missing), 'domains': len(names),
                'sha256': hashlib.sha256(raw).hexdigest(), 'role': 'DNS-only policies and difference report',
                'lineage_group': 'dnsmasq_china', 'commit': lock['commit']}
    except Exception as exc:
        raise RuntimeError('DNS snapshot validation failed, publishing stopped') from exc


def _sync_sukka():
    role = 'discovery-and-conflict-signal'
    repository = 'SukkaW/Surge'
    try:
        commit = fetch_commit(fetch, repository, 'master')
        path = STATE / 'registry' / 'sukka-lock.json'
        before = _read_json(path, {}).get('commit')
        record = {'repository': repository, 'commit': commit, 'previous_commit': before,
                  'changed': commit != before, 'role': role, 'traceable': True, 'lineage_group': 'sukka_editorial'}
        if before and before != commit:
            comparison = json.loads(fetch(f'https://api.github.com/repos/{repository}/compare/{before}...{commit}'))
            record['changed_files'] = [{'path': item['filename'], 'status': item['status'], 'changes': item['changes']}
                                       for item in comparison.get('files', [])]
            record['compare_url'] = comparison.get('html_url')
        _write_report('registry/sukka-lock.json', {'commit': commit})
        return record
    except Exception as exc:
        return {'mode': 'unavailable', 'error': str(exc), 'role': role}


def main():
    from review import load as load_review, decisions_report

    review_decisions = load_review()
    source, primary, status = _sync_v2fly()
    commit = primary['commit']
    report = {'v2fly': status}
    metacube = sync_metacube(source)
    supplementary = _sync_supplementary(report)
    report.update(_classify(commit))
    report['manual_review_decisions'] = len(review_decisions)
    event = {'event': os.getenv('GITHUB_EVENT_NAME', 'local'), 'run_id': os.getenv('GITHUB_RUN_ID'),
             'run_attempt': os.getenv('GITHUB_RUN_ATTEMPT')}
    report.update(event)
    license_path = ROOT / 'licenses' / 'v2fly-domain-list-community-MIT.txt'
    if not license_path.exists():
        write_if_changed(license_path, fetch(f'https://raw.githubusercontent.com/{primary["repository"]}/{commit}/LICENSE'))
    report['new_category_tags'], count = _new_candidates(source, commit)
    _write_report('review-report.json', {**decisions_report(), **event, 'source_commit': commit})
    report['dnsmasq'] = _sync_dns()
    report['sukka'] = _sync_sukka()
    report['metacube'] = metacube
    report['new_service_candidates'] = count
    _write_report('sync-report.json', report)
    # Keep first-build review history separate from the current pinned upstream.
    _write_report('source-lock.json', {'primary': primary, 'discovery_sources': report,
                                       'supplementary_sources': supplementary, 'excluded': ['blackmatrix7/ios_rule_script']})
    print(json.dumps({'source_sync': status, 'new_candidates': count}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('SOURCE SYNC FAILED: ' + str(exc), file=sys.stderr)
        sys.exit(1)
