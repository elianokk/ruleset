import hashlib
import io
import json
import os
import subprocess
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from build import BuildError
from resolver import Source
from sync import fetch, resolve_metacube_file
from external_sources import parse_agh_rules, parse_business_allow, _parse_yaml_rules, _covered_domain, _partition_ai_rows, sync_ai
import build
import dns_policy
import external_sources
import network_sources
import review
import sync


class FetchTests(unittest.TestCase):
    def test_oversized_download_is_rejected_and_closed_at_the_size_boundary(self):
        limit = 4
        with patch('urllib.request.urlopen', return_value=io.BytesIO(b'abcd')):
            self.assertEqual(fetch('https://example.test/source', limit), b'abcd')
        response = io.BytesIO(b'abcde')
        with patch('urllib.request.urlopen', return_value=response), self.assertRaisesRegex(ValueError, 'oversized'):
            fetch('https://example.test/source', limit)
        self.assertTrue(response.closed)

    def test_fetch_retries_a_truncated_response_before_returning_bytes(self):
        short = io.BytesIO(b'part')
        short.headers = {'Content-Length': '8'}
        with patch('urllib.request.urlopen', side_effect=[short, io.BytesIO(b'complete')]):
            self.assertEqual(fetch('https://example.test/source'), b'complete')
        self.assertTrue(short.closed)

    def test_retry_closes_the_rate_limited_response(self):
        url = 'https://example.test/source'
        failure = HTTPError(url, 429, 'rate limited', {}, io.BytesIO(b'busy'))
        with patch('urllib.request.urlopen', side_effect=[failure, io.BytesIO(b'complete')]):
            self.assertEqual(fetch(url), b'complete')
        self.assertTrue(failure.closed)

    def test_exhausted_retries_close_all_responses_and_keep_the_last_status(self):
        url = 'https://example.test/source'
        errors = [HTTPError(url, code, 'busy', {}, io.BytesIO()) for code in (503, 502, 429)]
        with patch('urllib.request.urlopen', side_effect=errors), self.assertRaises(HTTPError) as raised:
            fetch(url)
        self.assertEqual(raised.exception.code, 429)
        self.assertTrue(all(error.closed for error in errors))


class SourceTests(unittest.TestCase):
    def test_affiliations_survive_loading_their_own_tag_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'a').write_text('full:api.example &platform @cn\n')
            (root / 'platform').write_text('platform.example\n')
            (root / 'z').write_text('full:cdn.example &platform @cn\n')
            (root / 'category').write_text('include:platform @cn\n')
            source = Source(root)
            self.assertEqual(source.resolve('platform'), {'a:1', 'platform:1', 'z:1'})
            self.assertEqual(source.resolve('category'), {'a:1', 'z:1'})


class MetaCubeSyncTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = Source(self.root)
        self.files = {f'geo/geosite/service{i}.list': b'+.service.example' for i in range(300)}
        self.candidates = self.root / 'metacube-candidates.jsonl'
        self.enterContext(patch.object(sync, 'STATE', self.root))
        self.enterContext(patch.object(sync, 'CACHE', self.root / 'cache'))

    def download(self, commit='a' * 40):
        with patch.object(sync, 'fetch', upstream_fetch(self.files, commit)):
            return sync.sync_metacube(self.source)

    def test_full_geosite_wins_when_the_lite_tree_is_last_in_the_archive(self):
        self.files['geo-lite/geosite/service0.list'] = b'+.lite.example'
        self.files['geo-lite/geosite/other.list'] = b'+.other.example'
        self.assertEqual(self.download()['mode'], 'fresh')
        rows = self.candidates.read_text().splitlines()
        rules = {row['service_tag']: row['rules'] for row in map(json.loads, rows)}
        self.assertEqual(rules['service0'], [['domain', 'service.example']])
        self.assertEqual(rules['other'], [['domain', 'other.example']])

    def test_offline_fallback_requires_the_pinned_geosite_content(self):
        self.assertEqual(self.download()['mode'], 'fresh')
        with patch.object(sync, 'fetch', side_effect=TimeoutError('offline')):
            self.assertEqual(sync.sync_metacube(self.source)['mode'], 'cached')
            path = self.root / 'cache/metacube/geosite/service0.list'
            path.write_bytes(b'+.different.example')
            self.assertEqual(sync.sync_metacube(self.source)['mode'], 'unavailable')
        self.assertNotIn('different.example', self.candidates.read_text())

    def test_local_write_failure_cannot_be_reported_as_a_cached_download(self):
        self.assertEqual(self.download()['mode'], 'fresh')
        self.files['geo/geosite/service0.list'] = b'+.new.example'
        self.files['geo/geosite/service1.list'] = b'+.new.example'
        replace = os.replace

        def fail_second_file(src, dest):
            if Path(dest).name == 'service1.list':
                raise OSError('disk full')
            return replace(src, dest)

        with patch('os.replace', fail_second_file), self.assertRaisesRegex(OSError, 'disk full'):
            self.download('b' * 40)
        self.assertNotIn('new.example', self.candidates.read_text())
        with patch.object(sync, 'fetch', side_effect=TimeoutError('offline')):
            self.assertEqual(sync.sync_metacube(self.source)['mode'], 'unavailable')

    def test_unreadable_geosite_never_replaces_a_valid_snapshot(self):
        self.assertEqual(self.download()['mode'], 'fresh')
        self.files['geo/geosite/service0.list'] = bytes([255])
        report = self.download('b' * 40)
        self.assertEqual(report['mode'], 'cached')
        self.assertEqual(report['commit'], 'a' * 40)
        self.assertEqual((self.root / 'cache/metacube/geosite/service0.list').read_bytes(), b'+.service.example')

    def test_invalid_revision_cannot_label_existing_data_as_fresh(self):
        report = self.download('meta')
        self.assertEqual(report['mode'], 'unavailable')
        self.assertIn('commit', report['error'])

    def test_partial_cache_after_a_failed_download_is_unavailable(self):
        cache = self.root / 'cache/metacube/geosite'
        cache.mkdir(parents=True)
        (cache / 'test.list').write_bytes(b'+.example.com')
        (self.root / 'registry').mkdir()
        lock = {'commit': 'a' * 40, 'repository': 'MetaCubeX/meta-rules-dat', 'branch': 'meta'}
        (self.root / 'registry/metacube-lock.json').write_text(json.dumps(lock))
        with patch.object(sync, 'fetch', side_effect=TimeoutError('offline')):
            report = sync.sync_metacube(self.source)
        self.assertEqual(report['mode'], 'unavailable')
        self.assertFalse((self.root / 'metacube-diff.json').exists())


class MetaCubeResolverTests(unittest.TestCase):
    def test_patterns_keep_case_and_trailing_metacharacters_on_both_sides(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = 'regexp:^API\\S+.\nkeyword:Search.\nfull:WEB.EXAMPLE.\n'
            (root / 'service').write_text(data)
            source = Source(root)
            (root / 'service.list').write_text(data)
            expected = {('regexp', r'^API\S+.'), ('keyword', 'Search.'), ('full', 'web.example')}
            self.assertEqual(resolve_metacube_file('service', root), (expected, []))
            self.assertEqual(sync.source_values(source, 'service'), expected)

    def test_recursive_includes_expand_category_members(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'category-ai.list').write_text('include:service-a\n+.example.com\n', encoding='utf-8')
            (root / 'service-a.list').write_text('full:api.example.net\ninclude:service-b\n', encoding='utf-8')
            (root / 'service-b.list').write_text('keyword:token\n', encoding='utf-8')
            values, unsupported = resolve_metacube_file('category-ai', root)
            self.assertEqual(values, {('full', 'api.example.net'), ('keyword', 'token'), ('domain', 'example.com')})
            self.assertEqual(unsupported, [])

    def test_cycles_and_missing_includes_are_reported(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'a.list').write_text('include:b\n', encoding='utf-8')
            (root / 'b.list').write_text('include:a\ninclude:missing\n', encoding='utf-8')
            values, unsupported = resolve_metacube_file('a', root)
            self.assertEqual(values, set())
            self.assertEqual({row['reason'] for row in unsupported}, {'cyclic include', 'included file missing'})

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            values, unsupported = resolve_metacube_file('../outside', Path(td))
            self.assertEqual(values, set())
            self.assertEqual(unsupported[0]['reason'], 'unsafe include name')


def upstream_fetch(files, commit='a' * 40):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:gz') as archive:
        for name, data in files.items():
            member = tarfile.TarInfo('repo/' + name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))

    def fetch_source(url, limit=None):
        if '/commits/' in url:
            return json.dumps({'sha': commit}).encode()
        return buffer.getvalue()

    return fetch_source


class SyncTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.state = root / '.ruleset'
        self.cache = self.state / 'cache'
        self.primary = self.cache / 'v2fly'
        self.enterContext(patch.multiple(sync, ROOT=root, STATE=self.state, CACHE=self.cache,
                                         MIN_V2FLY_FILES=2, MIN_GEOSITE_FILES=1))
        self.enterContext(patch.object(review, 'STATE', self.state))
        self.enterContext(patch.multiple(external_sources, STATE=self.state, CACHE=self.cache,
                                         CANON=self.state / 'canonical'))
        self.sources = {}
        self.enterContext(patch.object(sync, 'fetch', self.download))
        self.enterContext(patch.object(build, 'CACHE', self.cache))
        self.enterContext(patch.multiple(network_sources, CACHE=self.cache, LOCK=self.cache / 'network-lock.json',
                                         LICENSE=root / 'licenses/pt-depiler-MIT.txt'))
        self.enterContext(patch.multiple(dns_policy, CACHE=self.cache,
                                         FILES={'DNS Accelerate CN': ('dnsmasq-china.conf', 1)}))
        self.classifier = self.enterContext(patch('subprocess.run', return_value=subprocess.CompletedProcess([], 0)))
        self.enterContext(redirect_stdout(io.StringIO()))

    def download(self, url, limit=None):
        if url in self.sources:
            return self.sources[url]
        for key, response in self.sources.items():
            if key in url:
                return response(url) if callable(response) else response
        raise TimeoutError('offline: ' + url)

    @staticmethod
    def manifest_rows():
        return [{'name': name, 'status': 'generated', 'exact': count, 'suffix': 0, 'domain_rules': count}
                for name, count in (('China-Native', 1), ('Foreign Direct', 1), ('China', 2))]

    def prepare_sync(self):
        self.cache.mkdir(parents=True)
        domains = b''.join(f'd{i}.example\n'.encode() for i in range(10000))
        (self.cache / 'cn-additional-list.txt').write_bytes(domains)
        (self.cache / 'cn-additional-source.json').write_text(json.dumps({
            'url': 'https://example.test', 'sha256': hashlib.sha256(domains).hexdigest()}))
        (self.state / 'manifest.json').write_text(json.dumps(self.manifest_rows()))
        (self.state / 'brand-coverage.json').write_text(json.dumps({
            'company_tags': [], 'brand_review': {}, 'brand_candidates': ['service'], 'brands': []}))
        sites = {f'src/packages/site/definitions/{i}.ts': b'  type: "private",\n  urls: ["https://pt.example"],'
                 for i in range(220)}
        for url, count in zip(network_sources.FEEDS.values(), (3000, 1000)):
            hosts = ''.join(f'127.0.0.1 ad{i}.example\n' for i in range(count))
            self.sources[url] = f'# entries: {count}\n# this URL: {url}\n{hosts}'.encode()
        self.sources.update({
            '/LICENSE': b'MIT License',
            'v2fly/domain-list-community': upstream_fetch({
                'data/service': b'full:old.example @cn', 'data/category-one': b'include:service',
                'docs/data/ignored': b'not:a-rule', 'README.md': b''}),
            'MetaCubeX/meta-rules-dat': upstream_fetch({'geo/geosite/service.list': b'# service\nnew.example'}),
            external_sources.AGH_REPOSITORY: upstream_fetch({
                'rules.txt': b'||ad.example^', 'watchlist.txt': b'||watch.example^',
                'user_rules.yaml': b'@@||keep.example^', 'business_allow.yaml': b'rules: []',
                'gen-own-ruleset.py': b''}),
            external_sources.AI_REPOSITORY: upstream_fetch({key: b'payload: []' for key in external_sources.AI_FILES}),
            network_sources.PT: upstream_fetch({**sites, 'LICENSE': b'MIT License'}),
            'accelerated-domains.china.conf': b'server=/only.example/192.0.2.1\n',
            dns_policy.SOURCE: b'{"sha":"' + b'c' * 40 + b'"}',
        })

    def test_broken_optional_audit_does_not_mask_outage_or_discard_pinned_lock(self):
        self.prepare_sync()
        sync.main()
        path = self.state / 'source-lock.json'
        pinned = json.loads(path.read_bytes())['supplementary_sources']['ai_providers']
        del self.sources[external_sources.AI_REPOSITORY]
        (self.state / 'ai-providers-diff.json').write_bytes(b'{')
        sync.main()
        lock = json.loads(path.read_bytes())
        report = lock['discovery_sources']['ai_providers']
        self.assertEqual(report['mode'], 'unavailable')
        self.assertIn('offline', report['error'])
        self.assertIsNone(report['cached_commit'])
        self.assertEqual(report['retained_lock'], pinned)
        self.assertEqual(lock['supplementary_sources']['ai_providers'], pinned)

    def assert_rejected_output(self, filename, output, reason):
        self.prepare_sync()
        path = self.state / filename

        def classify(args, **kwargs):
            if output is None:
                path.unlink()
            else:
                path.write_bytes(output)
            return subprocess.CompletedProcess(args, 0)

        self.classifier.side_effect = classify
        with self.assertRaisesRegex(RuntimeError, reason):
            sync.main()
        self.assertFalse((self.state / 'classification-input-hash.txt').exists())
        self.assertFalse((self.state / 'source-lock.json').exists())

    def test_successful_classifier_must_leave_a_manifest(self):
        self.assert_rejected_output('manifest.json', None, 'manifest.json')

    def test_successful_classifier_cannot_leave_an_empty_manifest(self):
        self.assert_rejected_output('manifest.json', b'[]', 'manifest.json')

    def test_manifest_rejects_non_records_even_with_all_required_aggregates(self):
        rows = self.manifest_rows() + [None]
        self.assert_rejected_output('manifest.json', json.dumps(rows).encode(), 'manifest.json.*4')

    def test_manifest_requires_all_three_generated_aggregates(self):
        rows = self.manifest_rows()
        rows[1].update(status='empty-no-facts', exact=0, domain_rules=0)
        self.assert_rejected_output('manifest.json', json.dumps(rows).encode(), 'manifest.json.*Foreign Direct')

    def test_successful_classifier_must_report_company_tags_and_review(self):
        self.assert_rejected_output('brand-coverage.json', b'{"brands": [], "brand_candidates": []}', 'company_tags')

    def test_successful_classifier_must_report_candidates_and_brands(self):
        self.assert_rejected_output('brand-coverage.json', b'{"company_tags": [], "brand_review": {}}', 'brand_candidates')

    def test_successful_classifier_cannot_leave_a_truncated_manifest(self):
        self.assert_rejected_output('manifest.json', b'[', 'manifest.json')

    def test_matching_fingerprint_requires_readable_outputs_before_reuse(self):
        self.prepare_sync()
        sync.main()
        sync.main()  # Stabilize the cached source reports before damaging only the outputs.
        coverage = self.state / 'brand-coverage.json'
        original = coverage.read_bytes()
        manifest = self.state / 'manifest.json'
        original_manifest = manifest.read_bytes()
        missing_review = json.loads(original)
        del missing_review['brand_review']

        def repair(args, **kwargs):
            coverage.write_bytes(original)
            manifest.write_bytes(original_manifest)
            return subprocess.CompletedProcess(args, 0)

        self.classifier.side_effect = repair
        for path, content in ((coverage, b'{'), (coverage, json.dumps(missing_review).encode()),
                              (manifest, b'{}'), (manifest, b'[]'),
                              (manifest, json.dumps(self.manifest_rows()[:-1]).encode()),
                              (manifest, json.dumps(self.manifest_rows() + [None]).encode())):
            with self.subTest(file=path.name, content=content):
                path.write_bytes(content)
                sync.main()
                report = json.loads((self.state / 'sync-report.json').read_bytes())
                self.assertEqual(report['classification'], 'rebuilt')
                self.assertEqual(coverage.read_bytes(), original)
                self.assertEqual(manifest.read_bytes(), original_manifest)

    def test_rejected_update_keeps_the_pinned_files_and_candidate_origin(self):
        self.prepare_sync()
        sync.main()
        previous = {p: p.read_bytes() for p in self.primary.rglob('*') if p.is_file()}
        self.sources['v2fly/domain-list-community'] = upstream_fetch({
            'data/service': b'full:bad/name', 'data/replacement': b'new.example'}, 'b' * 40)
        sync.main()
        report = json.loads((self.state / 'sync-report.json').read_bytes())
        self.assertEqual(report['v2fly']['mode'], 'cached')
        self.assertIn('invalid domain', report['v2fly']['fetch_error'])
        self.assertEqual(report['new_category_tags'], ['category-one'])
        self.assertEqual(json.loads((self.state / 'candidates.jsonl').read_bytes()), {
            'service_tag': 'service', 'status': 'candidate', 'origin_commit': 'a' * 40,
            'lineage_group': 'v2fly_family', 'traceable': True,
            'records': [{'type': 'full', 'value': 'old.example', 'attrs': ['cn']}]})
        self.assertEqual({p: p.read_bytes() for p in self.primary.rglob('*') if p.is_file()}, previous)

    def test_offline_requires_both_the_pinned_archive_and_exact_file_set(self):
        self.prepare_sync()
        sync.main()
        del self.sources['v2fly/domain-list-community']
        archive = self.primary / 'source.tar.gz'
        original = archive.read_bytes()
        archive.write_bytes(b'truncated')
        with self.assertRaisesRegex(TimeoutError, 'v2fly'):
            sync.main()
        archive.write_bytes(original)
        extra = self.primary / 'data/unpinned'
        extra.write_bytes(b'extra.example')
        with self.assertRaisesRegex(TimeoutError, 'v2fly'):
            sync.main()
        self.assertTrue(extra.exists())

    def test_required_sources_and_classifier_fail_without_advancing_sync_reports(self):
        self.prepare_sync()
        sync.main()
        outputs = [self.state / name for name in ('sync-report.json', 'source-lock.json',
                                                   'classification-input-hash.txt')]
        previous = [path.read_bytes() for path in outputs]
        (self.state / 'pcdn.txt').write_bytes(b'changed.example')
        agh = self.sources.pop(external_sources.AGH_REPOSITORY)
        with self.assertRaisesRegex(RuntimeError, 'user_rules.yaml') as error:
            sync.main()
        self.assertIsInstance(error.exception.__cause__, TimeoutError)
        self.sources[external_sources.AGH_REPOSITORY] = agh
        self.classifier.return_value.returncode = 1
        with self.assertRaisesRegex(RuntimeError, 'classification failed'):
            sync.main()
        self.assertEqual([path.read_bytes() for path in outputs], previous)
        self.classifier.return_value.returncode = 0
        self.sources['accelerated-domains.china.conf'] = b'server=/bad.example/not-an-ip'
        with self.assertRaisesRegex(RuntimeError, 'DNS snapshot validation') as error:
            sync.main()
        self.assertIsInstance(error.exception.__cause__, BuildError)
        self.assertEqual([path.read_bytes() for path in outputs[:2]], previous[:2])

    def test_unchanged_inputs_reuse_classification_and_refresh_discovery_only(self):
        self.prepare_sync()
        self.sources['SukkaW/Surge/commits'] = json.dumps({'sha': 'a' * 40}).encode()
        canonical = self.state / 'canonical'
        canonical.mkdir()
        (canonical / 'service.canonical.txt').write_bytes(b'DOMAIN-SUFFIX,owned.example\nDOMAIN,exact.example\n')
        self.sources['accelerated-domains.china.conf'] += b'server=/api.owned.example/192.0.2.1\n'
        sync.main()
        sync.main()  # AGH and AI reports change once from fresh to cached.
        self.sources['SukkaW/Surge/commits'] = json.dumps({'sha': 'b' * 40}).encode()
        self.sources['SukkaW/Surge/compare'] = b'{"files":[{"filename":"a","status":"added","changes":3}]}'
        self.classifier.return_value.returncode = 1
        sync.main()
        report = json.loads((self.state / 'sync-report.json').read_bytes())
        self.assertEqual(report['classification'], 'reused-unchanged')
        self.assertFalse(report['v2fly']['changed'])
        self.assertEqual(report['metacube']['content_mismatch_count'], 1)
        self.assertEqual(report['sukka']['changed_files'], [{'path': 'a', 'status': 'added', 'changes': 3}])
        missing = json.loads((self.state / 'dnsmasq-coverage-missing.json').read_bytes())
        self.assertEqual(missing, {'role': 'discovery-only', 'missing_count': 1, 'domains': ['only.example']})

    def test_staging_disk_failure_is_not_an_upstream_outage(self):
        self.prepare_sync()
        sync.main()
        pinned = (self.state / 'source-lock.json').read_bytes()
        self.sources['v2fly/domain-list-community'] = upstream_fetch({
            'data/service': b'new.example', 'data/other': b'other.example'}, 'b' * 40)
        write = Path.write_bytes

        def fail_staging(path, data):
            if path.name == 'service':
                raise OSError('disk full')
            return write(path, data)

        with patch.object(Path, 'write_bytes', fail_staging), self.assertRaisesRegex(OSError, 'disk full'):
            sync.main()
        self.assertEqual((self.state / 'source-lock.json').read_bytes(), pinned)
        self.assertEqual((self.primary / 'data/service').read_bytes(), b'full:old.example @cn')

    def test_only_a_complete_refresh_can_remove_a_previous_service(self):
        self.prepare_sync()
        sync.main()
        old = self.primary / 'data/service'
        updated = {'data/replacement': b'new.example'}
        self.sources['v2fly/domain-list-community'] = upstream_fetch(updated, 'b' * 40)
        sync.main()
        self.assertEqual(old.read_bytes(), b'full:old.example @cn')
        self.assertFalse((self.primary / 'data/replacement').exists())
        updated['data/category-one'] = b'include:replacement'
        self.sources['v2fly/domain-list-community'] = upstream_fetch(updated, 'c' * 40)
        sync.main()
        self.assertFalse(old.exists())
        self.assertEqual((self.primary / 'data/replacement').read_bytes(), b'new.example')
        self.assertEqual(json.loads((self.primary / 'lock.json').read_bytes())['commit'], 'c' * 40)

    def test_offline_cache_with_matching_digest_still_requires_parseable_rules(self):
        files = {'data/service': b'full:invalid/domain', 'data/category-one': b'include:service'}
        archive = upstream_fetch(files)('archive')
        lock = {'repository': 'v2fly/domain-list-community', 'commit': 'a' * 40,
                'archive_sha256': hashlib.sha256(archive).hexdigest()}
        (self.primary / 'data').mkdir(parents=True)
        for path, data in files.items():
            (self.primary / path).write_bytes(data)
        (self.primary / 'source.tar.gz').write_bytes(archive)
        (self.primary / 'lock.json').write_text(json.dumps(lock))
        with self.assertRaisesRegex(ValueError, 'upstream parse errors.*service'):
            sync.main()
        self.assertFalse((self.state / 'source-lock.json').exists())


class SupplementarySourceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(review, 'STATE', self.root))
        self.enterContext(patch.object(external_sources, 'STATE', self.root))
        self.enterContext(patch.object(external_sources, 'CACHE', self.root / 'cache'))
        self.enterContext(patch.object(external_sources, 'CANON', self.root / 'canonical'))

    def test_removed_business_exception_cannot_replace_the_previous_snapshot(self):
        files = {'rules.txt': b'||ad.example^', 'watchlist.txt': b'||watch.example^',
                 'user_rules.yaml': b'@@||keep.example^', 'business_allow.yaml': b'rules: []',
                 'gen-own-ruleset.py': b''}
        external_sources.sync_agh(upstream_fetch(files))
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        files['user_rules.yaml'] = b'@@||replacement.example^'
        with self.assertRaisesRegex(BuildError, 'keep.example'):
            external_sources.sync_agh(upstream_fetch(files, 'b' * 40))
        for path, original in before.items():
            self.assertEqual(path.read_bytes(), original, path.name)

    def test_agh_parser_preserves_sections_and_domains(self):
        rows = parse_agh_rules(
            "! --- 字节系广告 ---\n||ads.example.com^$important\n"
            "! --- 微软系遥测 ---\n||events.example.net^$important\n"
        )
        self.assertEqual([row['domain'] for row in rows], ['ads.example.com', 'events.example.net'])
        self.assertEqual(rows[0]['section'], '字节系广告')
        self.assertEqual(rows[1]['section'], '微软系遥测')

    def test_agh_business_allow_preserves_policy_rules_for_audit(self):
        rows = parse_business_allow(
            "version: 1\nrules:\n  - 'DOMAIN-SUFFIX,sc-static.net,\U0001f4b3 Stripe'\n"
        )
        self.assertEqual(rows, [{'line': 3, 'kind': 'DOMAIN-SUFFIX', 'domain': 'sc-static.net',
                                 'policy': '\U0001f4b3 Stripe',
                                 'raw': 'DOMAIN-SUFFIX,sc-static.net,\U0001f4b3 Stripe'}])

    def test_unknown_ai_provider_is_not_a_classification_crash(self):
        files = {'Unknown.yaml': b'payload: ["DOMAIN,provider.example.com", "IP-ASN,64512", "DOMAIN-KEYWORD,tag"]'}
        with patch.object(external_sources, 'AI_FILES', tuple(files)):
            report, _ = sync_ai(upstream_fetch(files))
        provider = report['providers']['Unknown']
        self.assertIsNone(provider['output_name'])
        self.assertEqual(provider['candidate_domain_records'], 1)
        self.assertEqual(provider['other_rules'][0]['kind'], 'DOMAIN-KEYWORD')
        self.assertEqual(report['ip_candidate_status_counts']['candidate'], 1)

    def test_ai_cache_with_same_commit_must_match_the_pinned_archive(self):
        files = {name: b'payload: []' for name in external_sources.AI_FILES}
        files['OpenAI.yaml'] = b'payload: ["DOMAIN,original.example"]'
        fetcher = upstream_fetch(files)
        sync_ai(fetcher)
        report = self.root / 'ai-providers-diff.json'
        (self.root / 'cache/ai-providers/OpenAI.yaml').write_bytes(b'payload: ["DOMAIN,different.example"]')
        with self.assertRaisesRegex(ValueError, 'OpenAI.yaml'):
            sync_ai(fetcher)
        self.assertNotIn('different.example', report.read_text())

    def test_ai_invalid_payload_is_not_an_empty_successful_snapshot(self):
        files = {name: b'payload: []' for name in external_sources.AI_FILES}
        for payload in (b'', b'other: []', b'payload: false', b'payload: {}', b'payload: null'):
            files['OpenAI.yaml'] = payload
            with self.subTest(payload=payload), self.assertRaisesRegex(ValueError, 'payload'):
                sync_ai(upstream_fetch(files))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_ai_parser_keeps_ip_and_domain_types_separate(self):
        rows = _parse_yaml_rules(
            'payload:\n'
            '  - DOMAIN,api.example.com\n'
            '  - DOMAIN-SUFFIX,example.org\n'
            '  - IP-CIDR,192.0.2.0/24,no-resolve\n'
        )
        self.assertEqual([row['kind'] for row in rows], ['DOMAIN', 'DOMAIN-SUFFIX', 'IP-CIDR'])
        self.assertEqual(rows[2]['value'], '192.0.2.0/24')

    def test_domain_coverage_does_not_treat_shared_root_as_provider_specific(self):
        self.assertTrue(_covered_domain('DOMAIN', 'api.openai.com', set(), {'openai.com'}))
        self.assertFalse(_covered_domain('DOMAIN', 'static.cloudflareinsights.com', set(), {'openai.com'}))

    def test_narrower_suffix_does_not_claim_to_cover_a_broader_provider_rule(self):
        self.assertFalse(_covered_domain('DOMAIN-SUFFIX', 'google.com', set(), {'api.google.com'}))
        self.assertTrue(_covered_domain('DOMAIN-SUFFIX', 'api.google.com', set(), {'google.com'}))


    def test_ai_candidates_use_the_shared_domain_and_ip_decisions(self):
        decisions = [
            {'id':'d-defer','kind':'domain','match':'suffix','value':'missing.example','action':'defer',
             'name':'OpenAI','category':'AI Intl','reviewed_at':'2026-12-13','evidence':['https://example.com'], 'reason':'Needs review'},
            {'id':'d-approve','kind':'domain','match':'suffix','value':'approved.example.com','action':'approve',
             'name':'OpenAI','category':'AI Intl','reviewed_at':'2026-12-13','evidence':['https://example.com'], 'reason':'Verified'},
            {'id':'ip-reject','kind':'ip','match':'cidr','value':'203.0.113.0/24','action':'reject',
             'name':'OpenAI','category':'AI Intl','purpose':'service-destination','reviewed_at':'2026-12-13',
             'evidence':['https://example.com'], 'reason':'Not an owned endpoint'},
            {'id':'asn-defer','kind':'ip','match':'asn','value':'64512','action':'defer',
             'name':'OpenAI','category':'AI Intl','purpose':'service-destination','reviewed_at':'2026-12-13',
             'evidence':['https://example.com'], 'reason':'ASN scope is too broad'},
        ]
        files = {
            'AIProviders.yaml': b'providers: [OpenAI]\n',
            'Anthropic.yaml': b'payload: []', 'Antigravity.yaml': b'payload: []',
            'scripts/build.py': b'', 'README.md': b'',
            'OpenAI.yaml': (
                'payload:\n'
                '  - DOMAIN-SUFFIX,missing.example\n'
                '  - DOMAIN-SUFFIX,approved.example.com\n'
                '  - IP-CIDR,203.0.113.0/24,no-resolve\n'
                '  - IP-ASN,64512,no-resolve\n'
            ).encode(),
        }
        with patch.object(review, 'load', return_value=decisions):
            report, _ = sync_ai(upstream_fetch(files))
        provider=report['providers']['OpenAI']
        self.assertEqual(provider['approved_domain_records'],1)
        self.assertEqual(provider['deferred_domain_records'],1)
        self.assertEqual(provider['candidate_domain_records'],0)
        self.assertEqual({row['status'] for row in report['providers']['OpenAI']['missing_domains']}, {'approved','defer'})
        ip_report=json.loads((self.root / 'ai-ip-candidates.json').read_text(encoding='utf-8'))
        self.assertEqual({row['status'] for row in ip_report['rules']}, {'reject','defer'})
        self.assertEqual(report['ip_candidate_status_counts'],
                         {'candidate':0,'approved':0,'deferred':1,'rejected':1})

    def test_keyword_regex_and_ip_records_are_counted_separately(self):
        rows = _parse_yaml_rules(
            'payload:\n'
            '  - DOMAIN,api.example.com\n'
            '  - DOMAIN-KEYWORD,chatgpt\n'
            '  - DOMAIN-REGEX,"^(api|web),openai\\.com$"\n'
            '  - IP-CIDR,192.0.2.0/24,no-resolve\n'
            '  - IP-ASN,399358,no-resolve\n'
            '  - DOMAIN-NEW,host.example\n'
        )
        domains, ips, other = _partition_ai_rows(rows)
        self.assertEqual(len(domains), 1)
        self.assertEqual([row['kind'] for row in ips], ['IP-CIDR', 'IP-ASN'])
        self.assertEqual([row['kind'] for row in other], ['DOMAIN-KEYWORD', 'DOMAIN-REGEX', 'DOMAIN-NEW'])
        self.assertEqual(other[1]['value'], '"^(api|web),openai\\.com$"')


if __name__ == '__main__':
    unittest.main()
