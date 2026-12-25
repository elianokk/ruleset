import io
import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from build import BuildError
from resolver import Source
from sync import fetch, resolve_metacube_file
from external_sources import parse_agh_rules, parse_business_allow, _parse_yaml_rules, _covered_domain, _partition_ai_rows, sync_ai
import external_sources
import review
import sync


class FetchTests(unittest.TestCase):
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


class SupplementarySourceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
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
