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
