import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from build import BuildError
from geo_wire import decode, encode, fld, vint
import geosite
import loyalsoldier as loyal


class GeoSiteTests(unittest.TestCase):
    def test_native_attributes_preserve_types_and_do_not_leak_to_parent(self):
        attrs = tuple(sorted([fld(1, b'cn') + b'\x10\x01', fld(1, b'flag') + b'\x10\x00',
                              fld(1, b'weight') + b'\x18' + vint(2**64 - 1)]))
        base = {(2, 'example.com'): (), (3, 'shared.test'): ()}
        tagged = {(3, 'cn.example.com'): attrs, (2, 'shared.test'): attrs, (2, 'unrelated.test'): attrs}
        want = {'SERVICE': {**base, (3, 'cn.example.com'): attrs}}
        self.assertEqual(geosite.annotated(base, tagged), want['SERVICE'])
        self.assertEqual(decode(encode(want)), want)
        self.assertNotIn((3, 'cn.example.com'), base)

    def test_rejects_truncation_duplicate_codes_and_corrupt_attributes(self):
        data = encode({'GFW': {(2, 'test.example'): ()}})
        for broken in (data[:-1], data + data, b'', encode({'GFW': {(4, 'test.example'): ()}}),
                       encode({'GFW': {(2, 'test.example'): (fld(1, b'cn') + b'\x10\x02',)}})):
            with self.assertRaises(ValueError):
                decode(broken)

    def test_differences_preserve_direction_type_and_label_boundary(self):
        self.assertFalse(geosite.covered((2, 'example.net'), {(3, 'example.net')}))
        self.assertFalse(geosite.covered((3, 'notexample.net'), {(2, 'example.net')}))
        self.assertTrue(geosite.covered((3, 'login.example.net'), {(2, 'example.net')}))
        self.assertFalse(geosite.covered((1, 'example.net'), {(2, 'example.net')}))
        self.assertTrue(geosite.covered((1, 'example.net'), {(1, 'example.net')}))

    def test_compatibility_names_cannot_import_unreviewed_ads_or_cn(self):
        base = {'CHINA': {(2, 'local.test'): ()}, 'ADS': {(2, 'ads.test'): ()}, 'AI-INTL': {}}
        upstream = {code: {(2, 'unreviewed.test'): ()} for code in [*geosite.ALIASES, *geosite.IMPORTS]}
        with patch.object(geosite, 'attribute_sources', return_value=[(code, {}) for code in base]):
            groups = geosite.compose(base, upstream)
        for code, target in geosite.ALIASES.items():
            self.assertEqual(groups[code], base[target])
        for code in geosite.IMPORTS:
            self.assertEqual(groups[code], upstream[code])
        self.assertNotIn('GEMINI', groups)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tag = '202612122204'
        self.data = encode({'CN': {(2, 'local.example'): ()}})

    def fetch(self, url, limit):
        base = loyal.release_url(self.tag)
        sha = hashlib.sha256(self.data).hexdigest()
        if url == loyal.LATEST:
            return json.dumps({'tag_name': self.tag, 'published_at': '2026-12-12T22:05:20Z',
                               'assets': [{'name': 'geosite.dat', 'size': len(self.data), 'browser_download_url': base},
                                          {'name': 'geosite.dat.sha256sum', 'browser_download_url': base + '.sha256sum'}]}).encode()
        if url == base + '.sha256sum':
            return (sha + '  geosite.dat\n').encode()
        self.assertEqual(url, base)
        return self.data

    @staticmethod
    def offline(url, limit):
        raise TimeoutError('offline')

    def test_only_verified_cache_survives_network_outage(self):
        with self.assertRaises(TimeoutError):
            loyal.sync(self.offline, self.root)
        with patch.object(loyal, 'validate', return_value=({}, {'CN': 1})):
            loyal.sync(self.fetch, self.root)
            self.assertEqual(loyal.sync(self.offline, self.root)['mode'], 'verified-cache')
            (self.root / 'geosite.dat').write_bytes(self.data[:-1])
            with self.assertRaises(BuildError):
                loyal.sync(self.offline, self.root)

    def test_shrink_and_failed_checksum_cannot_replace_cache(self):
        with patch.object(loyal, 'validate', return_value=({}, {'CN': 1})):
            loyal.sync(self.fetch, self.root)
        before = (self.root / 'lock.json').read_bytes()
        self.tag = '202612132204'
        self.data = encode({'GFW': {(2, 'partial.example'): ()}})
        with self.assertRaisesRegex(BuildError, 'incomplete'):
            loyal.sync(self.fetch, self.root)
        def corrupted(url, limit):
            return b'bad' if url.endswith('.dat') else self.fetch(url, limit)
        with self.assertRaisesRegex(BuildError, 'SHA-256'):
            loyal.sync(corrupted, self.root)
        self.assertEqual(before, (self.root / 'lock.json').read_bytes())
        self.assertIn('CN', decode((self.root / 'geosite.dat').read_bytes()))

    def test_known_official_generator_transition_allows_only_exact_brand_counts(self):
        previous = {'tag': '202612152204', 'metrics': {},
                    'inventory': {'ADOBE': 260, 'GOOGLE': 1090}}
        groups = {
            'ADOBE': {(2, f'adobe-{n}.example'): () for n in range(129)},
            'GOOGLE': {(2, f'google-{n}.example'): () for n in range(970)},
        }
        floors = {'groups': 0, 'unique_records_by_group': 0,
                  '@cn': 0, '@!cn': 0, '@ads': 0, '@telemetry': 0}
        with patch.object(loyal, 'BRANDS', {'ADOBE': 'ADOBE', 'GOOGLE': 'GOOGLE'}), \
             patch.object(loyal, 'MINIMUM', {}), \
             patch.object(loyal, 'FLOORS', floors):
            metrics, inventory = loyal.validate(groups, previous, release_tag='202612182203')
        self.assertEqual(inventory, {'ADOBE': 129, 'GOOGLE': 970})
        groups['GOOGLE'].pop((2, 'google-969.example'))
        with patch.object(loyal, 'BRANDS', {'ADOBE': 'ADOBE', 'GOOGLE': 'GOOGLE'}), \
             patch.object(loyal, 'MINIMUM', {}), \
             patch.object(loyal, 'FLOORS', floors):
            with self.assertRaisesRegex(BuildError, 'GOOGLE shrank unexpectedly'):
                loyal.validate(groups, previous, release_tag='202612182203')

    def test_release_transition_requires_official_evidence_and_impact(self):
        previous = {'tag': 'old', 'metrics': {}, 'inventory': {}}
        bad = {'id': 'bad', 'from_tag': 'old', 'to_tag': 'new',
               'source_commit': 'not-a-commit', 'reason': 'reason', 'impact': '',
               'evidence': ['http://example.test'], 'brands': {}}
        with patch.object(loyal, 'RELEASE_MIGRATIONS', {'transitions': [bad]}):
            with self.assertRaisesRegex(BuildError, 'Invalid Loyalsoldier release transition'):
                loyal.release_transition(previous, 'new')

    def test_changes_use_prior_release_not_prior_attempt(self):
        with patch.object(loyal, 'validate', side_effect=lambda groups, old, **_: ({}, {c: len(r) for c, r in groups.items()})):
            loyal.sync(self.fetch, self.root)
            self.tag = '202612132204'
            self.data = encode({'NEW': {(2, 'new.example'): ()}})
            for _ in range(2):
                loyal.sync(self.fetch, self.root)
                diff = json.loads((self.root / 'lock.json').read_bytes())['changes']
                self.assertEqual(diff, {'baseline': '202612122204', 'added': ['NEW'], 'removed': ['CN']})
