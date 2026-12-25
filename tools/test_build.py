import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build
from build import BuildError, write_if_changed


class SourceSnapshotTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(build, 'CACHE', folder))
        self.enterContext(patch('build.time.sleep'))
        self.raw = b''.join(f'host{n}.example\n'.encode() for n in range(10000))
        self.snapshot = folder / 'cn-additional-list.txt'
        self.snapshot.write_bytes(self.raw.replace(b'\n', b'\r\n'))
        self.meta = folder / 'cn-additional-source.json'
        self.meta.write_text(json.dumps({'url': build.SOURCE_URL, 'sha256': hashlib.sha256(self.raw).hexdigest()}))

    def test_declared_length_must_match_the_full_response(self):
        def response(*args, **kwargs):
            stream = io.BytesIO(self.raw.replace(b'host0.', b'other.'))
            stream.headers = {'Content-Length': str(len(self.raw) - 1)}
            return stream

        with patch('urllib.request.urlopen', side_effect=response):
            domains, metadata, mode = build.fetch_source(build.SOURCE_URL)
        self.assertEqual(mode, 'cached')
        self.assertIn('Content-Length', metadata['fallback_reason'])
        self.assertIn('host0.example', domains)
        self.assertEqual(self.snapshot.read_bytes(), self.raw.replace(b'\n', b'\r\n'))

    def test_http_length_cannot_turn_a_previous_domain_into_a_partial_hostname(self):
        from http.client import HTTPResponse
        from unittest.mock import Mock

        def response(*args, **kwargs):
            header = f'HTTP/1.1 200 OK\r\nContent-Length: {len(self.raw) - 2}\r\n\r\n'
            socket = Mock()
            socket.makefile.return_value = io.BytesIO(header.encode() + self.raw)
            message = HTTPResponse(socket)
            message.begin()
            return message

        with patch('urllib.request.urlopen', side_effect=response):
            domains, metadata, mode = build.fetch_source(build.SOURCE_URL)
        self.assertEqual(mode, 'cached')
        self.assertIn('incomplete final domain', metadata['fallback_reason'])
        self.assertIn('host9999.example', domains)
        self.assertNotIn('host9999.exampl', domains)

    def test_complete_final_domain_without_newline_is_valid(self):
        response = io.BytesIO(self.raw[:-1])
        response.headers = {'Content-Length': f' {len(self.raw) - 1}\t'}
        with patch('urllib.request.urlopen', return_value=response):
            domains, _, mode = build.fetch_source(build.SOURCE_URL)
        self.assertEqual(mode, 'fresh')
        self.assertIn('host9999.example', domains)

    def test_distinct_source_with_a_shorter_hostname_is_not_a_truncated_snapshot(self):
        previous = self.raw.replace(b'host9999.example', b'host9999.com.cn')
        self.snapshot.write_bytes(previous)
        self.meta.write_text(json.dumps({'url': build.SOURCE_URL, 'sha256': hashlib.sha256(previous).hexdigest()}))
        replacement = previous.replace(b'host0.', b'new0.').removesuffix(b'.cn\n')
        with patch('urllib.request.urlopen', return_value=io.BytesIO(replacement)):
            domains, _, mode = build.fetch_source(build.SOURCE_URL)
        self.assertEqual(mode, 'fresh')
        self.assertIn('host9999.com', domains)

    def test_invalid_compiler_stops_before_refreshing_the_snapshot(self):
        from contextlib import redirect_stderr

        errors = io.StringIO()
        argv = ['build.py', '--mihomo', str(build.CACHE / 'missing'), '--sing-box', '']
        with (patch('sys.argv', argv), redirect_stderr(errors),
              patch('urllib.request.urlopen', side_effect=AssertionError('unexpected download'))):
            self.assertEqual(build.main(), 1)
        self.assertIn('compiler paths', errors.getvalue())

    def test_same_size_edit_cannot_reuse_the_snapshot_digest(self):
        self.assertEqual(len(build.snapshot_domains()), 10000)
        self.snapshot.write_bytes(self.raw.replace(b'host0.', b'other.'))
        with self.assertRaisesRegex(BuildError, 'sha256'):
            build.snapshot_domains()

    def test_local_write_error_must_not_return_cached_success(self):
        with (patch('urllib.request.urlopen', return_value=io.BytesIO(self.raw)),
              patch('build.write_if_changed', side_effect=OSError('disk full')),
              self.assertRaisesRegex(OSError, 'disk full')):
            build.fetch_source(build.SOURCE_URL)

    def test_offline_retry_cannot_substitute_another_sources_snapshot(self):
        with patch('urllib.request.urlopen', side_effect=TimeoutError('offline')):
            with self.assertRaisesRegex(BuildError, 'no matching snapshot'):
                build.fetch_source('https://other.example/domains.txt')
        self.assertEqual(build.snapshot_domains(), {f'host{n}.example' for n in range(10000)})

    def test_removals_are_retained_for_review_until_the_source_restores_them(self):
        replacement = self.raw.replace(b'host0.', b'other.')
        retained = build.CACHE / 'cn-additional-retained.json'
        with patch('urllib.request.urlopen', side_effect=[io.BytesIO(replacement), io.BytesIO(self.raw)]):
            _, _, mode = build.fetch_source(build.SOURCE_URL)
            self.assertEqual(mode, 'fresh')
            self.assertEqual(set(json.loads(retained.read_bytes())), {'host0.example'})
            build.fetch_source(build.SOURCE_URL)
            self.assertEqual(set(json.loads(retained.read_bytes())), {'other.example'})

    def test_fetch_only_requires_fresh_domains_even_with_verified_ip_fallbacks(self):
        from contextlib import redirect_stderr, redirect_stdout

        responses = [TimeoutError('offline'), io.BytesIO(b'partial'), TimeoutError('offline'), io.BytesIO(self.raw)]
        output, errors = io.StringIO(), io.StringIO()
        with (patch('sys.argv', ['build.py', '--fetch-only']), redirect_stdout(output), redirect_stderr(errors),
              patch('urllib.request.urlopen', side_effect=responses),
              patch('ip_rules.load_china_cidrs', return_value=([], {'mode': 'cached'})),
              patch('ip_rules.load_platform_cidrs', return_value=({}, [{'mode': 'cached', 'platform': 'Test'}]))):
            self.assertEqual(build.main(), 1)
            self.assertIn('Incomplete refresh: domains=cached', errors.getvalue())
            self.assertEqual(build.main(), 0)
            self.assertIn('Accepted verified IP snapshot fallback', output.getvalue())

    def test_bootstrap_retries_http_failure_and_keeps_correct_provenance(self):
        from urllib.error import HTTPError

        self.snapshot.unlink()
        self.meta.unlink()
        failed = io.BytesIO(b'unavailable')
        error = HTTPError(build.SOURCE_URL, 503, 'unavailable', {}, failed)
        response = io.BytesIO(b'\n' + self.raw)
        response.headers = {'Content-Length': str(len(self.raw) + 1)}
        with patch('urllib.request.urlopen', side_effect=[error, response]):
            domains, _, mode = build.fetch_source(build.SOURCE_URL)
        self.assertTrue(failed.closed)
        self.assertEqual(mode, 'fresh')
        self.assertEqual(build.read_source_snapshot(build.SOURCE_URL)[0], domains)
        with self.assertRaisesRegex(BuildError, 'URL mismatch'):
            build.read_source_snapshot('https://other.example/domains')

    def test_suspicious_responses_cannot_replace_a_good_snapshot(self):
        larger = self.raw + b''.join(f'new{n}.example\n'.encode() for n in range(1200))
        self.snapshot.write_bytes(larger)
        self.meta.write_text(json.dumps({'url': build.SOURCE_URL, 'sha256': hashlib.sha256(larger).hexdigest()}))
        for body, reason in [(self.raw, 'dropped'), (b'!' * 15_000_001, '15 MB'),
                             (larger + b'invalid host\n' * 150, 'malformed')]:
            with (self.subTest(reason=reason),
                  patch('urllib.request.urlopen', side_effect=lambda *a, **kw: io.BytesIO(body))):
                _, metadata, mode = build.fetch_source(build.SOURCE_URL)
                self.assertEqual(mode, 'cached')
                self.assertIn(reason, metadata['fallback_reason'])
                self.assertEqual(self.snapshot.read_bytes(), larger)

    def test_source_rejects_ip_literals_without_silently_converting_them_to_domains(self):
        text = self.raw.decode() + '192.0.2.12\n'
        domains, stats = build.parse_source_text(text)
        self.assertNotIn('192.0.2.12', domains)
        self.assertEqual(stats['invalid_preview'], ['192.0.2.12'])

    def test_content_length_rejects_non_decimal_values(self):
        from http.client import HTTPException

        for length in ('-1', '1_0', '10,10', 'unknown'):
            with self.subTest(length=length), self.assertRaisesRegex(HTTPException, 'Content-Length'):
                build.check_content_length(b'0123456789', length)

    def test_fresh_address_feeds_need_no_fallback_warning(self):
        from contextlib import redirect_stdout

        output = io.StringIO()
        sources = [{'mode': 'fresh', 'platform': 'Test'}]
        with patch('ip_rules.load_platform_cidrs', return_value=({}, sources)), redirect_stdout(output):
            build.verify_refresh(False, 'fresh', {'mode': 'fresh'})
            self.assertEqual(output.getvalue(), '')
            sources[0]['mode'] = 'invalid'
            with self.assertRaisesRegex(BuildError, 'invalid platform source=.*Test'):
                build.verify_refresh(False, 'fresh', {'mode': 'fresh'})

    def test_incomplete_download_preserves_the_verified_snapshot(self):
        def truncated(*args, **kwargs):
            stream = io.BytesIO(self.raw)
            stream.headers = {'Content-Length': str(len(self.raw) + 1)}
            return stream

        with patch('urllib.request.urlopen', side_effect=truncated):
            _, metadata, mode = build.fetch_source(build.SOURCE_URL)
        self.assertEqual(mode, 'cached')
        self.assertIn('fallback_reason', metadata)
        self.assertEqual(self.snapshot.read_bytes(), self.raw.replace(b'\n', b'\r\n'))


class ArtifactTests(unittest.TestCase):
    def test_retirement_history_allows_unicode_separators_in_error_details(self):
        import lifecycle
        with tempfile.TemporaryDirectory() as folder, patch.object(build, 'STATE', Path(folder)):
            row = {'kind': 'domain', 'value': 'old.example', 'last_error': 'failed\u2028retry tomorrow'}
            lifecycle.write_jsonl(Path(folder) / 'dead.jsonl', {'domain:old.example': row})
            self.assertEqual(build.retired_domains(set(), set()), {'old.example'})

    def test_generated_row_cannot_hide_a_missing_or_miscounted_domain(self):
        with tempfile.TemporaryDirectory() as folder:
            manifest = Path(folder) / 'manifest.json'
            (Path(folder) / 'Example.canonical.txt').write_text('DOMAIN,one.example\n')
            row = dict(name='Example', status='generated', exact=1, suffix=0)
            with patch.object(build, 'MANIFEST', manifest), patch.object(build, 'CANON', Path(folder)):
                for count in (0, 2, True):
                    manifest.write_text(json.dumps([dict(row, domain_rules=count)]))
                    with self.subTest(count=count), self.assertRaisesRegex(BuildError, 'count.*Example'):
                        build.load_rows()
                manifest.write_text(json.dumps([dict(row, domain_rules=1)]))
                self.assertEqual(build.load_rows()[0]['exact'], {'one.example'})

    def test_missing_canonical_source_and_lost_preserve_anchor_are_fatal(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        manifest = root / 'manifest.json'
        row = dict(name='Sample', status='generated', exact=1, suffix=0, domain_rules=1,
                   preserve_exact=['missing.example'])
        manifest.write_text(json.dumps([row]))
        with patch.object(build, 'MANIFEST', manifest), patch.object(build, 'CANON', root):
            with self.assertRaisesRegex(BuildError, 'missing canonical source.*Sample'):
                build.load_rows()
            (root / 'Sample.canonical.txt').write_text('DOMAIN,other.example\n')
            with self.assertRaisesRegex(BuildError, 'preserve anchors.*Sample'):
                build.load_rows()

    def test_missing_history_is_distinct_from_a_corrupt_retirement(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(build, 'STATE', Path(folder)):
            self.assertEqual(build.retired_domains(set(), set()), set())
            (build.STATE / 'dead.jsonl').write_text('\n{"kind":"domain"}\n')
            with self.assertRaisesRegex(BuildError, 'dead.jsonl:2: missing retired domain'):
                build.retired_domains(set(), set())

    def test_missing_approval_stops_build_and_identifies_affected_subscriptions(self):
        decision = dict(id='case-1', action='approve', kind='domain', name='Example',
                        category='China-Native', match='exact', value='api.example')
        rows = [dict(name='Example', exact={'api.example'})]
        with (tempfile.TemporaryDirectory() as folder, patch('review.load', return_value=[decision]),
              patch.object(build, 'STATE', Path(folder))):
            with self.assertRaisesRegex(BuildError, 'case-1'):
                build.check_approvals(rows, {})
            report = json.loads((build.STATE / 'review-report.json').read_bytes())
        self.assertEqual(report['publication_check'], 'failed')
        missing = [r['name'] for r in report['applied'][0]['target_outputs'] if not r['present']]
        self.assertEqual(missing, ['China-Native', 'China'])

    def test_new_risky_domain_is_held_without_removing_existing_coverage(self):
        index = {name: dict(name=name, categories=[name], exact=set(), suffix=set())
                 for name in ('China-Native', 'China', 'Foreign Direct')}
        added, _, conflicts = build.apply_domestic_routes(
            list(index.values()), index, {'appleid-new.example', 'appleid-old.example', 'shop.example'},
            set(), {('suffix', 'appleid-old.example')})
        self.assertEqual(added, {'appleid-old.example', 'shop.example'})
        self.assertEqual(index['China']['suffix'], added)
        self.assertEqual([(c['domain'], c['action']) for c in conflicts],
                         [('appleid-new.example', 'held_for_quality_review')])

    def test_invalid_render_options_cannot_become_client_rules(self):
        for client, options, reason in [
            ('Quantumult-X', {'domain_policies': {'api.example': 'unknown'}}, 'invalid action'),
            ('Surge', {'ip_cidr': ['2001:0db8::/32']}, 'non-canonical CIDR'),
            ('Unknown', {}, 'unsupported text client'),
        ]:
            with self.subTest(client=client), self.assertRaisesRegex(BuildError, reason):
                build.render_for_client(client, ['api.example'], [], 'direct', **options)

    def test_retired_ip_files_and_proofs_leave_the_domain_subscription_intact(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(build, 'ROOT', Path(folder)):
            client = Path(folder) / 'Mihomo'
            client.mkdir()
            (client / 'Sample.mrs').write_bytes(b'current domains')
            (client / 'Sample-IP.mrs').write_bytes(b'old addresses')
            before = [{'name': 'Sample', 'client_artifacts': {'Mihomo': ['Sample.mrs', 'Sample-IP.mrs']}}]
            after = [{'name': 'Sample', 'client_artifacts': {'Mihomo': ['Sample.mrs']}}]
            proofs = {'Sample:Mihomo': {}, 'Sample-IP:Mihomo': {}}
            build.remove_obsolete_files(before, after, proofs)
            self.assertEqual((client / 'Sample.mrs').read_bytes(), b'current domains')
            self.assertFalse((client / 'Sample-IP.mrs').exists())
            self.assertEqual(proofs, {'Sample:Mihomo': {}})

    def test_failed_compile_or_changed_round_trip_never_replaces_a_subscription(self):
        from subprocess import CompletedProcess

        def wrong_output(args, **kwargs):
            target = Path(args[-1])
            if target.suffix == '.json':
                target.write_bytes(b'{"rules":[{"domain":"wrong.example"}]}')
            elif target.suffix == '.txt':
                target.write_bytes(b'192.0.2.2/32\n' if 'ipcidr' in args else b'wrong.example\n')
            else:
                target.write_bytes(b'compiled')
            return CompletedProcess(args, 0, stdout='')

        cases = [(build.compile_mrs, (['api.example'], [])), (build.compile_srs, (['api.example'], [])),
                 (build.compile_ip_mrs, (['192.0.2.1/32'],))]
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'Sample.bin'
            target.write_bytes(b'previous')
            for compiler, args in cases:
                with self.subTest(compiler=compiler.__name__), patch('subprocess.run', side_effect=wrong_output):
                    with self.assertRaisesRegex(BuildError, 'round-trip mismatch for Sample'):
                        compiler(Path('compiler'), 'Sample', *args, target)
                    self.assertEqual(target.read_bytes(), b'previous')
            with (patch('subprocess.run', return_value=CompletedProcess([], 1, stderr='disk full')),
                  self.assertRaisesRegex(BuildError, 'disk full')):
                build.compile_srs(Path('compiler'), 'Sample', ['api.example'], [], target)
            self.assertEqual(target.read_bytes(), b'previous')

    def test_missing_keyword_in_a_compiled_rule_prevents_replacement(self):
        from subprocess import CompletedProcess

        def compile_without_keyword(args, **kwargs):
            output = Path(args[-1])
            output.write_bytes(b'{"rules":[{"domain":"api.example"}]}' if output.suffix == '.json' else b'new')
            return CompletedProcess(args, 0, stdout='')

        with tempfile.TemporaryDirectory() as folder, patch('subprocess.run', side_effect=compile_without_keyword):
            target = Path(folder) / 'Sample.srs'
            target.write_bytes(b'working')
            with self.assertRaisesRegex(BuildError, 'domain_keyword round-trip mismatch'):
                build.compile_srs(Path('compiler'), 'Sample', ['api.example'], [], target,
                                  extra={'domain_keyword': ['notify']})
            self.assertEqual(target.read_bytes(), b'working')

    def test_text_only_render_skips_empty_rows_and_does_not_certify_binaries(self):
        from argparse import Namespace

        empty = dict(name='Empty', output_name='Empty', categories=[], suffix=set(), exact=set())
        sample = dict(empty, name='Sample', output_name='Sample', exact={'api.example'})
        cache = {}
        with tempfile.TemporaryDirectory() as folder, patch.object(build, 'ROOT', Path(folder)):
            results, counts = build.render_subscriptions([empty, sample], {}, None, None, cache, {},
                                                         Namespace(skip_compile=True))
            self.assertEqual([r['name'] for r in results], ['Sample'])
            self.assertEqual((build.ROOT / 'Surge/Sample.list').read_bytes(), b'DOMAIN,api.example\n')
            self.assertEqual(counts, {'mrs': 0, 'srs': 0})
            self.assertEqual(cache, {})
            self.assertIsNone(build.binary_sha256(build.ROOT / 'Mihomo/Sample.mrs'))

    def test_rebuild_recovers_corrupt_mrs_and_preserves_verified_srs(self):
        from argparse import Namespace
        import os

        compilers = [Path(os.environ.get(key, '')) for key in ('MIHOMO_BIN', 'SING_BOX_BIN')]
        if not all(path.is_file() for path in compilers):
            self.skipTest('needs both pinned rule compilers')
        hashes = dict(zip(('mihomo', 'sing-box'), map(build.binary_sha256, compilers)))
        row = dict(name='Sample', output_name='Sample', categories=[], suffix={'sample.example'},
                   exact={'api.example'}, ip_cidr=['192.0.2.0/24'])
        cache = {}
        with tempfile.TemporaryDirectory() as folder, patch.object(build, 'ROOT', Path(folder)):
            def render(no_roundtrip):
                args = Namespace(skip_compile=False, no_roundtrip=no_roundtrip)
                return build.render_subscriptions([row], {}, *compilers, cache, hashes, args)[1]

            self.assertEqual(render(True), {'mrs': 2, 'srs': 1})
            domain = build.ROOT / 'Mihomo/Sample.mrs'
            stash = build.ROOT / 'Stash/Sample.mrs'
            srs = build.ROOT / 'sing-box/Sample.srs'
            original = srs.read_bytes()
            domain.write_bytes(b'truncated')
            stash.write_bytes(b'stale')
            self.assertEqual(render(False), {'mrs': 1, 'srs': 0})
            self.assertNotEqual(domain.read_bytes(), b'truncated')
            self.assertEqual(stash.read_bytes(), domain.read_bytes())
            self.assertEqual(srs.read_bytes(), original)

    def test_non_lock_permission_error_is_not_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'Sample.list'
            target.write_bytes(b'working')
            error = PermissionError('read-only volume')
            error.winerror = 19
            with (patch('build.os.replace', side_effect=error) as replace,
                  self.assertRaisesRegex(PermissionError, 'read-only')):
                write_if_changed(target, b'new')
            replace.assert_called_once()
            self.assertEqual(target.read_bytes(), b'working')

    def test_cache_requires_matching_input_compiler_and_file(self):
        from build import binary_matches

        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'Google AI.mrs'
            target.write_bytes(b'compiled bytes')
            digest, compiler = 'a' * 64, 'b' * 64
            proof = {'input': digest, 'compiler_sha256': compiler,
                     'output_sha256': hashlib.sha256(b'compiled bytes').hexdigest()}
            self.assertTrue(binary_matches(target, proof, digest, compiler))
            for field in proof:
                with self.subTest(field=field):
                    self.assertFalse(binary_matches(target, proof | {field: '0' * 64}, digest, compiler))
            self.assertFalse(binary_matches(target, proof | {'compiler_sha256': None}, digest, None))
            target.write_bytes(b'different')
            self.assertFalse(binary_matches(target, proof, digest, compiler))

    def test_transient_windows_read_lock_preserves_unchanged_file(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'pcdn.yaml'
            target.write_bytes(b'previous')
            with (patch('build.os.name', 'nt'), patch('build.time.sleep'),
                  patch.object(Path, 'read_bytes', side_effect=[PermissionError('busy'), b'previous'])):
                self.assertFalse(write_if_changed(target, b'previous'))
            self.assertEqual(target.read_bytes(), b'previous')

    def test_failed_replace_preserves_existing_subscription(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'pcdn.yaml'
            target.write_bytes(b'previous')
            error = PermissionError('locked target')
            error.winerror = 32
            with patch('build.os.replace', side_effect=error), patch('build.time.sleep'):
                with self.assertRaises(PermissionError):
                    write_if_changed(target, b'partial')
            self.assertEqual(target.read_bytes(), b'previous')
            self.assertEqual(list(target.parent.iterdir()), [target])

    def test_independent_writers_do_not_clobber_a_pending_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'pcdn.yaml'
            pending = Path(folder) / 'pcdn.yaml.tmp'
            pending.write_bytes(b'another writer')
            self.assertTrue(write_if_changed(target, b'new'))
            self.assertEqual(target.read_bytes(), b'new')
            self.assertEqual(pending.read_bytes(), b'another writer')
            self.assertFalse(write_if_changed(target, b'new'))
