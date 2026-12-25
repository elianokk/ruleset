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
