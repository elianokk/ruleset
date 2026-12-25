import gzip
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from maxminddb import InvalidDatabaseError

from build import BuildError
from geo_wire import decode, encode, fields, fld, vint
import geo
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

    def test_protobuf_field_numbers_use_the_same_29_bit_range_in_both_directions(self):
        largest = (1 << 29) - 1
        self.assertEqual(list(fields(fld(largest, b'x'))), [(largest, 2, b'x')])
        for number in (0, largest + 1):
            with self.subTest(number=number, operation='encode'), self.assertRaises(ValueError):
                fld(number, b'')
            with self.subTest(number=number, operation='decode'), self.assertRaises(ValueError):
                list(fields(vint((number << 3) | 2) + b'\x00'))

    def test_rejects_truncation_duplicate_codes_and_corrupt_attributes(self):
        data = encode({'GFW': {(2, 'test.example'): ()}})
        for broken in (data[:-1], data + data, b'', encode({'GFW': {(4, 'test.example'): ()}}),
                       encode({'GFW': {(2, 'test.example'): (fld(1, b'cn') + b'\x10\x02',)}})):
            with self.assertRaises(ValueError):
                decode(broken)

    def test_client_groups_never_split_a_malformed_domain_list_into_characters(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / 'sing-box').mkdir()
        source = root / 'sing-box' / 'Example.json'
        source.write_bytes(b'{"version":2,"rules":[{"domain_suffix":"example.test"}]}')
        with patch.object(geosite, 'ROOT', root):
            with self.assertRaisesRegex(BuildError, 'Example.*domain_suffix'):
                geosite.client_groups({'rules': [{'name': 'Example'}]})

    def test_differences_preserve_direction_type_and_label_boundary(self):
        self.assertFalse(geosite.covered((2, 'example.net'), {(3, 'example.net')}))
        self.assertFalse(geosite.covered((3, 'notexample.net'), {(2, 'example.net')}))
        self.assertTrue(geosite.covered((3, 'login.example.net'), {(2, 'example.net')}))
        self.assertFalse(geosite.covered((1, 'example.net'), {(2, 'example.net')}))
        self.assertTrue(geosite.covered((1, 'example.net'), {(1, 'example.net')}))

    def test_build_stops_before_publication_if_required_attributes_are_missing(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / 'v2fly' / 'data').mkdir(parents=True)
        (root / 'v2fly' / 'lock.json').write_bytes(b'{"commit":"sample"}')
        (root / 'sing-box').mkdir()
        build = {'rules': [{'name': name} for name in ('China', 'Ads', 'AI Intl', 'Google')]}
        for row in build['rules']:
            path = root / 'sing-box' / (row['name'] + '.json')
            path.write_bytes(b'{"version":2,"rules":[{"domain":["example.test"]}]}')
        upstream = {code: {} for code in (*geosite.IMPORTS, *geosite.ALIASES)}
        lock = dict(repository=loyal.REPO, tag='202612122204', url='sample', sha256='a' * 64, changes={})
        quality = Mock()
        quality.publish.side_effect = AssertionError('published without attributes')
        with (patch.multiple(geosite, ROOT=root, CACHE=root, BRANDS={}),
              patch.object(geosite, 'snapshot', return_value=(upstream, lock)),
              patch.dict('sys.modules', quality_report=quality)):
            with self.assertRaisesRegex(BuildError, 'GOOGLE@cn'):
                geosite.build_site(build)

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


def sample_reader(case, version=6):
    database = case.enterContext(patch('maxminddb.open_database'))
    reader = database.return_value.__enter__.return_value
    reader.metadata.return_value = SimpleNamespace(ip_version=version, node_count=1000,
                                                  database_type='sample', build_epoch=0)
    return reader


class GeoDatabaseTests(unittest.TestCase):
    def test_ipv4_mmdb_checks_all_ipv4_samples_without_an_ipv6_lookup(self):
        def lookup(ip):
            if ':' in ip:
                raise ValueError('IPv6 address in an IPv4-only database')
            return {'autonomous_system_number': 13335}

        sample_reader(self, version=4).get.side_effect = lookup
        result = geo.inspect_mmdb('sample.mmdb', 'ASN')
        self.assertEqual(set(result['samples']), {'1.1.1.1', '8.8.8.8', '114.114.114.114', '223.5.5.5'})

    def test_mmdb_sample_values_must_match_the_declared_schema(self):
        reader = sample_reader(self)
        for kind, row in [('ASN', {'autonomous_system_number': True}),
                          ('Country', {'country': {'iso_code': 123}}), ('Country', {'country': None})]:
            reader.get.return_value = row
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, f'{kind} MMDB schema'):
                geo.inspect_mmdb('sample.mmdb', kind)

    @staticmethod
    def populated_groups():
        return b''.join(fld(1, fld(1, f'G{i}'.encode()) + b''.join(
            fld(2, fld(1, bytes((10, i, j, 0))) + b'\x10\x18') for j in range(100)))
            for i in range(100))

    def test_geoip_counts_only_distinct_named_groups_with_networks(self):
        others = self.populated_groups()
        cidr = fld(2, fld(1, bytes((192, 0, 2, 0))) + b'\x10\x18')
        china = fld(1, b'CN')
        valid = others + fld(1, china + cidr)
        self.assertEqual(geo.inspect_geoip(valid)['country_groups'], 101)
        for broken in (others + fld(1, china), valid + fld(1, cidr), valid + fld(1, china + cidr)):
            with self.assertRaises(ValueError):
                geo.inspect_geoip(broken)

    def test_geoip_distinguishes_an_omitted_zero_prefix_from_a_malformed_prefix(self):
        others = self.populated_groups()

        def with_prefix(prefix):
            cidr = fld(1, bytes(4)) + prefix
            return others + fld(1, fld(1, b'CN') + fld(2, cidr))

        self.assertEqual(geo.inspect_geoip(with_prefix(b''))['cidr_records'], 10001)
        for invalid in (fld(2, b'24'), b'\x10\x18\x10\x00', b'\x10\x21'):
            with self.assertRaisesRegex(ValueError, 'CIDR'):
                geo.inspect_geoip(with_prefix(invalid))


class GeoDownloadTests(unittest.TestCase):
    def test_http_error_closes_response_and_propagates(self):
        body = io.BytesIO(b'busy')
        failure = HTTPError('https://example.test', 503, 'unavailable', {}, body)
        with patch('urllib.request.urlopen', side_effect=failure):
            with self.assertRaises(HTTPError) as raised:
                geo.fetch(failure.url)
        self.assertIs(raised.exception, failure)
        self.assertTrue(body.closed)


class GeoRefreshTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.multiple(geo, GEO=self.root, STATE=self.root))
        self.urlopen = self.enterContext(patch('urllib.request.urlopen', side_effect=TimeoutError('offline')))
        self.enterContext(patch.object(geosite, 'build_site', side_effect=AssertionError('invalid Geo inputs accepted')))
        commit = 'a' * 40
        build = {'china_ip_source': {'commit': commit}}
        (self.root / 'build-manifest.json').write_text(json.dumps(build), encoding='utf-8')
        resources = {}
        for name in ('Country.mmdb', 'GeoIP.dat', 'ASN.mmdb'):
            data = name.encode()
            (self.root / name).write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            if name == 'ASN.mmdb':
                resources[name] = {'sha256': digest, 'source': 'DB-IP Lite ASN'}
                continue
            source = 'Country-without-asn.mmdb' if name == 'Country.mmdb' else 'geoip.dat'
            resources[name] = {'sha256': digest, 'repository_commit': commit, 'upstream_sha256': digest,
                               'source': 'Loyalsoldier/geoip',
                               'source_url': f'https://raw.githubusercontent.com/Loyalsoldier/geoip/{commit}/{source}'}
        (self.root / 'manifest.json').write_text(json.dumps({'resources': resources}), encoding='utf-8')

    def test_missing_china_commit_fails_before_downloading_unpinned_data(self):
        (self.root / 'build-manifest.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'commit'):
            geo.main()

    def test_outage_rejects_geoip_cache_from_another_china_snapshot(self):
        build = {'china_ip_source': {'commit': 'b' * 40}}
        (self.root / 'build-manifest.json').write_text(json.dumps(build), encoding='utf-8')
        with self.assertRaisesRegex(TimeoutError, 'offline'):
            geo.main()

    def test_outage_rejects_cache_with_mismatched_upstream_proof(self):
        path = self.root / 'manifest.json'
        manifest = json.loads(path.read_bytes())
        proof = manifest['resources']['GeoIP.dat']
        for key in ('source', 'source_url', 'upstream_sha256'):
            with self.subTest(key=key), patch.dict(proof, {key: 'different'}):
                path.write_text(json.dumps(manifest), encoding='utf-8')
                with self.assertRaisesRegex(TimeoutError, 'offline'):
                    geo.main()

    def test_empty_checksum_identifies_the_failed_download(self):
        (self.root / 'manifest.json').unlink()
        self.urlopen.side_effect = [io.BytesIO(b'invalid data'), io.BytesIO(b'  ')]
        with self.assertRaisesRegex(ValueError, 'checksum.*Country-without-asn.mmdb'):
            geo.main()

    def test_failed_mmdb_validation_preserves_other_downloads(self):
        (self.root / 'manifest.json').unlink()
        other = self.root / 'Country.mmdb.validate'
        other.write_bytes(b'other download')
        before = set(self.root.iterdir())
        data = b'invalid database'
        self.urlopen.side_effect = [io.BytesIO(data), io.BytesIO(hashlib.sha256(data).hexdigest().encode())]
        with self.assertRaises(InvalidDatabaseError):
            geo.main()
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertEqual(other.read_bytes(), b'other download')

    def test_local_write_failure_is_not_a_download_outage(self):
        self.urlopen.side_effect = [TimeoutError('country offline'), io.BytesIO(gzip.compress(b'updated'))]
        sample_reader(self).get.return_value = {'autonomous_system_number': 13335}
        with patch('os.replace', side_effect=OSError('disk full')):
            with self.assertRaisesRegex(OSError, 'disk full'):
                geo.main()
        self.assertEqual((self.root / 'ASN.mmdb').read_bytes(), b'ASN.mmdb')

    def test_outage_does_not_reuse_damaged_asn(self):
        (self.root / 'ASN.mmdb').write_bytes(b'truncated')
        self.urlopen.side_effect = [TimeoutError('country offline'), TimeoutError('asn offline')]
        with self.assertRaisesRegex(TimeoutError, 'asn offline'):
            geo.main()


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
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

    def test_invalid_release_size_is_not_hidden_by_a_later_outage(self):
        def invalid_release(url, limit):
            if url != loyal.LATEST:
                raise TimeoutError('offline')
            release = json.loads(self.fetch(url, limit))
            release['assets'][0]['size'] = loyal.MAX_BYTES + 1
            return json.dumps(release).encode()

        with patch.object(loyal, 'validate', return_value=({}, {'CN': 1})):
            loyal.sync(self.fetch, self.root)
            with self.assertRaisesRegex(BuildError, 'size'):
                loyal.sync(invalid_release, self.root)

    def test_http_errors_release_body_on_cache_fallback_and_failure(self):
        with patch.object(loyal, 'validate', return_value=({}, {'CN': 1})):
            loyal.sync(self.fetch, self.root)
            for status in (429, 404):
                with self.subTest(status=status):
                    body = io.BytesIO(b'error')
                    failed = Mock(side_effect=HTTPError(loyal.LATEST, status, 'unavailable', {}, body))
                    if status == 429:
                        self.assertEqual(loyal.sync(failed, self.root)['mode'], 'verified-cache')
                    else:
                        with self.assertRaises(HTTPError):
                            loyal.sync(failed, self.root)
                    self.assertTrue(body.closed)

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

    def test_transition_is_reported_only_for_its_release_including_retries(self):
        with patch.object(loyal, 'validate', return_value=({}, {'CN': 1})):
            self.tag = '202612152204'
            loyal.sync(self.fetch, self.root)
            self.tag = '202612182203'
            for _ in range(2):
                result = loyal.sync(self.fetch, self.root)
                self.assertEqual(result['release_transition'], '202612152204-to-202612182203-official-dlc-builder')
            self.tag = '202612192203'
            self.assertNotIn('release_transition', loyal.sync(self.fetch, self.root))
            self.assertNotIn('release_transition', json.loads((self.root / 'lock.json').read_bytes()))

    def test_changes_use_prior_release_not_prior_attempt(self):
        with patch.object(loyal, 'validate', side_effect=lambda groups, old, **_: ({}, {c: len(r) for c, r in groups.items()})):
            loyal.sync(self.fetch, self.root)
            self.tag = '202612132204'
            self.data = encode({'NEW': {(2, 'new.example'): ()}})
            for _ in range(2):
                loyal.sync(self.fetch, self.root)
                diff = json.loads((self.root / 'lock.json').read_bytes())['changes']
                self.assertEqual(diff, {'baseline': '202612122204', 'added': ['NEW'], 'removed': ['CN']})
