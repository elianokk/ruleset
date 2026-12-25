import gzip
import hashlib
import io
import json
import os
import runpy
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch
from urllib.error import HTTPError

import apns
import build
import geo
import geosite
import ip_rules
from build import BuildError
from geo_wire import decode, encode, fields, fld, vint


class WireTests(unittest.TestCase):
    def test_uint64_and_wire_boundaries(self):
        maximum = 2**64 - 1
        self.assertEqual(list(fields(b'\x08' + vint(maximum))), [(1, 0, maximum)])
        for value in (-1, maximum + 1):
            with self.assertRaisesRegex(ValueError, 'invalid protobuf integer'):
                vint(value)
        for raw, error in [(b'\x08' + b'\x80' * 9 + b'\x02', 'overflow'),
                           (b'\x08\x80', 'invalid protobuf varint'),
                           (b'\x08' + b'\x80' * 10 + b'\x00', 'invalid protobuf varint'),
                           (b'\x0f', 'unsupported protobuf wire type'), (b'\x0dabc', 'truncated')]:
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, error):
                list(fields(raw))

    def test_upstream_plain_duplicates_merge_only_compatible_attributes(self):
        cn = fld(1, b'cn') + b'\x10\x00'
        weight = fld(1, b'weight') + b'\x18\x00'
        plain = fld(2, b'example')  # Omitted kind and explicit Plain refer to the same keyword.
        first = fld(1, b'GFW') + fld(2, plain + fld(3, cn))
        both = fld(1, first + fld(2, b'\x08\x00' + plain + fld(3, cn) + fld(3, weight)))
        self.assertEqual(decode(both, upstream=True), {'GFW': {(0, 'example'): (cn, weight)}})
        with self.assertRaisesRegex(ValueError, 'duplicate GeoSite domain in GFW'):
            decode(both)
        conflict = fld(1, first + fld(2, plain + fld(3, fld(1, b'cn') + b'\x10\x01')))
        with self.assertRaisesRegex(ValueError, 'conflicting GeoSite attributes: GFW'):
            decode(conflict, upstream=True)

    def test_rejects_malformed_geosite_at_each_level(self):
        code, host, attr = fld(1, b'GFW'), fld(2, b'site.test'), fld(3, fld(1, b'cn'))
        for data, error in [
            (fld(2, code), 'invalid GeoSite list'), (fld(1, code + code), 'group field'),
            (fld(1, code), 'empty upstream group'), (fld(1, code + fld(2, host + host)), 'domain field'),
            (fld(1, code + fld(2, host + attr * 2)), 'duplicate GeoSite attribute'),
            (fld(1, code + fld(2, host + fld(3, fld(1, b'bad key')))), 'attribute key'),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                decode(data, upstream=True)


class TemporaryFiles(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))


class GeoDatabaseTests(TemporaryFiles):
    @patch.dict(os.environ, GH_TOKEN='test-only')
    def test_download_limits_and_api_headers(self):
        for fetch, error in [(geo.fetch, ValueError), (ip_rules.fetch, BuildError)]:
            with (self.subTest(fetch=fetch), patch('urllib.request.urlopen', side_effect=[
                    io.BytesIO(b'1234'), io.BytesIO(b'12345')]) as request):
                self.assertEqual(fetch(ip_rules.API_URL, limit=4), b'1234')
                self.assertEqual(request.call_args.args[0].get_header('Authorization'), 'Bearer test-only')
                with self.assertRaisesRegex(error, 'exceeds'):
                    fetch('https://raw.githubusercontent.com/data', limit=4)
                self.assertFalse(request.call_args.args[0].has_header('Authorization'))
                self.assertEqual(request.call_count, 2)

    @staticmethod
    def geoip():
        return b''.join(fld(1, fld(1, f'G{i}'.encode()) + b''.join(
            fld(2, fld(1, bytes([10, i, j, 0])) + b'\x10\x18') for j in range(100))) for i in range(100))

    def test_geoip_skips_extensions_without_counting_them_as_groups_or_ranges(self):
        others = self.geoip()
        extension = b'\x19abcdefgh\x25abcd'  # Unknown fixed64 and fixed32 fields.
        cn = fld(1, b'CN') + extension + fld(2, extension + fld(1, bytes(16)))
        with self.assertRaisesRegex(ValueError, 'incomplete GeoIP'):
            geo.inspect_geoip(others + extension)
        with self.assertRaisesRegex(ValueError, 'multiple GeoIP codes'):
            geo.inspect_geoip(fld(1, cn + fld(1, b'US')))
        self.assertEqual(geo.inspect_geoip(extension + fld(1, cn) + others),
                         dict(country_groups=101, cidr_records=10001, china_group=True))

    @patch('maxminddb.open_database')
    def test_mmdb_requires_minimum_nodes_and_three_nonempty_samples(self, database):
        reader = database.return_value.__enter__.return_value
        meta = reader.metadata.return_value
        meta.ip_version, meta.node_count = 4, 999
        with self.assertRaisesRegex(ValueError, 'metadata incomplete'):
            geo.inspect_mmdb('country.mmdb', 'Country')
        reader.get.assert_not_called()
        meta.node_count = 1000
        row = {'country': {'iso_code': 'CN'}}
        reader.get.side_effect = [None, {}, row, row, None, row, row, row]
        with self.assertRaisesRegex(ValueError, 'sample coverage incomplete'):
            geo.inspect_mmdb('country.mmdb', 'Country')
        self.assertEqual(len(geo.inspect_mmdb('country.mmdb', 'Country')['samples']), 3)

    def test_cli_rejects_unpinned_geoip_before_network_or_manifest_write(self):
        (self.root / 'build-manifest.json').write_bytes(b'{"china_ip_source":{"commit":"main"}}')
        with (patch.multiple(build, ROOT=self.root, STATE=self.root), patch('urllib.request.urlopen') as request,
              redirect_stderr(io.StringIO()) as errors, self.assertRaises(SystemExit) as failure):
            runpy.run_path(geo.__file__, run_name='__main__')
        self.assertEqual(failure.exception.code, 1)
        self.assertIn('GEO BUILD FAILED: invalid locked GeoIP source commit', errors.getvalue())
        request.assert_not_called()
        self.assertFalse((self.root / 'Geo/manifest.json').exists())

    def test_asn_refresh_normalizes_legacy_cache_and_preserves_old_version_on_failure(self):
        site = dict(size=1, validation={'service_and_category_groups': 1})
        build.write_json(self.root / 'build-manifest.json', dict(repository='test', china_ip_source={'commit': 'a' * 40}))
        manifest = self.root / 'manifest.json'
        country, asn = b'country', gzip.compress(b'asn')
        ip = self.geoip() + fld(1, fld(1, b'CN') + fld(2, fld(1, bytes(4))))
        downloads = [v for data in (country, ip) for v in (data, hashlib.sha256(data).hexdigest().encode())]
        self.enterContext(patch.multiple(geo, GEO=self.root, STATE=self.root))
        self.enterContext(patch('geo.inspect_mmdb', return_value={'samples': 3}))
        self.enterContext(patch('geosite.build_site', return_value=site))
        self.enterContext(patch('docs.geo_readme'))
        self.enterContext(redirect_stdout(io.StringIO()))
        with patch('geo.fetch', side_effect=downloads + [asn]):
            geo.main()
        saved = json.loads(manifest.read_bytes())
        info = saved['resources']['ASN.mmdb']
        self.assertEqual(info['compressed_sha256'], hashlib.sha256(asn).hexdigest())
        self.assertEqual(info['sha256'], hashlib.sha256(b'asn').hexdigest())
        info['source'] = 'legacy'
        build.write_json(manifest, saved)
        with patch('geo.fetch', side_effect=TimeoutError('offline')) as fetch:
            geo.main()
            self.assertEqual(fetch.call_count, 1)  # Pinned pair failed. Current ASN needs no request.
            self.assertEqual(json.loads(manifest.read_bytes())['resources']['ASN.mmdb']['source'], 'DB-IP Lite ASN')
            info['version'] = '2000-01'
            build.write_json(manifest, saved)
            geo.main()
        cached = json.loads(manifest.read_bytes())['resources']['ASN.mmdb']
        self.assertEqual((cached['version'], cached['fetch_status'], cached['latest_attempt_error']),
                         ('2000-01', 'cached', 'offline'))
        self.assertEqual((self.root / 'ASN.mmdb').read_bytes(), b'asn')


class GeoSiteTests(TemporaryFiles):
    def setUp(self):
        super().setUp()
        root = self.root
        self.enterContext(patch.multiple(geosite, ROOT=root, CACHE=root, REPORT=root / 'audit.json',
                                         DETAIL=root / 'details.tsv.gz', SUMMARY=root / 'summary.md'))
        self.sources = root / 'v2fly/data'
        self.sources.mkdir(parents=True)
        build.write_json(root / 'v2fly/lock.json', {'commit': 'b' * 40})
        names = ['China', 'Ads', 'AI Intl', 'Google', 'Apple', 'Telemetry', 'Business Allow',
                 'Google AI', *geosite.OUTPUT_MERGES]
        self.manifest = dict(repository='test', rules=[{'name': name} for name in names], inventory_sha256='c' * 64)
        for name in names:
            host = geosite.code_for(name).lower() + '.test'
            build.write_json(root / 'sing-box' / (name + '.json'), {'rules': [{'domain_suffix': [host]}]})
        for tag, rule in [('google', 'full:cn.google.test @cn\nfull:us.google.test @!cn'),
                          ('apple', 'apple.test @cn'), ('category-ads', 'ads.test @ads'),
                          ('category-telemetry', 'telemetry.test @telemetry')]:
            (self.sources / tag).write_text(rule, encoding='utf-8')
        upstream = {code: {(2, 'upstream.test'): ()} for code in (*geosite.ALIASES, *geosite.IMPORTS)}
        lock = dict(repository='test', tag='v1', url='test', sha256='a' * 64, changes={'baseline': None})
        self.enterContext(patch('geosite.snapshot', return_value=(upstream, lock)))
        self.publish = self.enterContext(patch('quality_report.publish'))
        self.data = root / 'Geo/GeoSite.dat'

    def test_invalid_inputs_and_lossy_serialization_never_replace_database(self):
        build.write_if_changed(self.data, b'previous')
        with self.assertRaisesRegex(BuildError, 'Reserved or duplicate GeoSite code: CN'):
            geosite.client_groups({'rules': [{'name': 'CN'}]})
        broken = self.sources / 'broken'
        broken.write_bytes(b'full:bad/host')
        with self.assertRaisesRegex(BuildError, 'malformed V2Fly'):
            geosite.build_site(self.manifest)
        broken.unlink()
        with (patch('geosite.encode', return_value=encode({'GFW': {}})),
              self.assertRaisesRegex(BuildError, 'protobuf round trip failed')):
            geosite.build_site(self.manifest)
        self.publish.assert_not_called()
        self.assertEqual(self.data.read_bytes(), b'previous')

    @patch.dict(os.environ, MIHOMO_BIN='')
    def test_verify_site_detects_scope_drift_and_corrupt_audit_without_mihomo(self):
        resource = geosite.build_site(self.manifest)
        data = self.data.read_bytes()
        groups = decode(data)
        summary = geosite.SUMMARY.read_text('utf-8')
        self.assertIn('首次同步', summary)
        self.assertIn('| Google | — | 上游无对应分组', summary)
        self.assertEqual(groups['GOOGLE'][2, 'google.test'], ())
        self.assertEqual(groups['GOOGLE'][3, 'cn.google.test'], (fld(1, b'cn') + b'\x10\x01',))
        geosite.verify_site(self.manifest, resource, data)
        self.assertTrue(self.publish.call_args.kwargs['verify'])
        self.publish.reset_mock()
        for error, changes in [
            ('inventory mismatch', {'UNKNOWN': {}}),
            ('scope differs: GOOGLE', {'GOOGLE': groups['GOOGLE'] | {(3, 'notgoogle.test'): ()}}),
            ('scope differs: GOOGLE', {'GOOGLE': {}}),
            ('attribute mismatch: GOOGLE', {'GOOGLE': dict.fromkeys(groups['GOOGLE'], ())}),
            ('alias mismatch: CN', {'CN': {}}), ('imported records differ: GFW', {'GFW': {}}),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(BuildError, error):
                geosite.verify_site(self.manifest, resource, encode(groups | changes))
        for error, changes in [('manifest totals', {'size': len(data) - 1}),
                               ('manifest provenance', {'v2fly_commit': 'f' * 40}),
                               ('inventory provenance', {'build_inventory_sha256': '0' * 64})]:
            with self.subTest(error=error), self.assertRaisesRegex(BuildError, error):
                geosite.verify_site(self.manifest, resource | changes, data)
        geosite.DETAIL.write_bytes(gzip.compress(b'edited'))
        with self.assertRaisesRegex(BuildError, 'difference audit mismatch'):
            geosite.verify_site(self.manifest, resource, data)
        self.publish.assert_not_called()

    def test_mihomo_must_confirm_record_counts_even_after_successful_exit(self):
        geosite.build_site(self.manifest)
        groups = decode(self.data.read_bytes())
        attrs = json.loads(geosite.REPORT.read_bytes())['attributes']
        for code, output, error in [(1, 'bad config', 'configuration failed: bad config'),
                                    (0, 'GeoSite rule business-allow => DIRECT, records: 0',
                                     'did not confirm business-allow')]:
            with (self.subTest(code=code), patch('geosite.subprocess.run', return_value=SimpleNamespace(
                    returncode=code, stdout=output)), self.assertRaisesRegex(BuildError, error)):
                geosite.check_mihomo('mihomo', groups, attrs)


class RoutingTests(TemporaryFiles):
    def test_apns_rejects_partial_sources_and_keeps_suffix_only_scope(self):
        source = self.root / 'apns.txt'
        self.enterContext(patch.object(apns, 'SOURCE', source))
        suffix, network = 'DOMAIN-SUFFIX,Push.Example.', 'IP-CIDR6,2001:db8::/32,no-resolve'
        for line, error in [('', 'source is empty'), (suffix, 'both domain and IP'), (network, 'both domain and IP'),
                            ('DOMAIN-REGEX,.*', ':3: unsupported rule'), ('DOMAIN,*.example', ':3: invalid domain:'),
                            ('IP-CIDR,2001:db8::/32', ':3: address family mismatch')]:
            source.write_text('# APNs\n\n' + line, encoding='utf-8-sig')
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, error):
                apns.load()
        source.write_text(network + '\n' + suffix, encoding='utf-8')
        row, = apns.render(self.root, None, None, skip_compile=True)
        self.assertEqual((row['routing'], row['total']), ('direct', 2))
        rule, = json.loads((self.root / 'sing-box/APNs.json').read_bytes())['rules']
        self.assertEqual(rule, dict(domain_suffix=['push.example'], ip_cidr=['2001:db8::/32'], domain_keyword=[]))
        self.assertEqual((self.root / 'Surge/APNs.list').read_bytes(),
                         b'DOMAIN-SUFFIX,push.example\nIP-CIDR6,2001:db8::/32,no-resolve\n')

    @patch('ip_rules.time.sleep')
    def test_retry_dates_are_bounded_and_terminal_error_is_preserved(self, sleep):
        def busy(date):
            return HTTPError(ip_rules.API_URL, 503, 'busy', {'Retry-After': date}, io.BytesIO())

        errors = [busy('Sat, 01 Jan 2000 00:00:00'), busy('Thu, 01 Jan 2099 00:00:00 GMT'), busy('later')]
        with patch('urllib.request.urlopen', side_effect=errors), self.assertRaises(HTTPError) as failure:
            ip_rules.fetch(ip_rules.API_URL, limit=10)
        self.assertIs(failure.exception, errors[-1])
        self.assertEqual(sleep.call_args_list, [call(0), call(60)])
        self.assertTrue(all(error.closed for error in errors))
        self.assertEqual(ip_rules._retry_delay(errors[-1], 1), 2)

    @patch('ip_rules.time.sleep')
    def test_china_shrink_falls_back_to_verified_snapshot_only(self, sleep):
        snapshot, meta = self.root / 'cn.txt', self.root / 'cn.json'
        self.enterContext(patch.multiple(ip_rules, CACHE=self.root, SNAPSHOT=snapshot, METADATA=meta))
        with self.assertRaisesRegex(BuildError, 'offline.*no successful China CIDR snapshot'):
            ip_rules.load_china_cidrs(offline=True)
        with (patch('ip_rules.fetch', return_value=b'{"sha":"main"}'),
              self.assertRaisesRegex(BuildError, 'no valid snapshot.*invalid commit SHA')):
            ip_rules.load_china_cidrs()
        self.assertEqual(sleep.call_args_list, [call(1), call(2)])
        self.assertFalse(snapshot.exists())
        revision = json.dumps({'sha': 'a' * 40}).encode()
        raw = b'# CN\n\n2400:3200::/32\n' + b''.join(f'1.0.{i // 256}.{i % 256}\n'.encode() for i in range(4499))
        with patch('ip_rules.fetch', side_effect=[revision, raw]):
            values, fresh = ip_rules.load_china_cidrs()
        self.assertEqual(len(values), 4500)
        smaller = b''.join(raw.splitlines(keepends=True)[:-500])
        with patch('ip_rules.fetch', side_effect=[revision, smaller] * 3):
            cached, info = ip_rules.load_china_cidrs()
        self.assertEqual(cached, values)
        self.assertEqual(info['mode'], 'cached')
        self.assertIn('shrank by more than 10% (4500 -> 4000)', info['latest_attempt_error'])
        self.assertEqual((snapshot.read_bytes(), json.loads(meta.read_bytes())), (raw, fresh))

    def test_reviewed_prefix_keeps_disjoint_gaps_after_multiple_exclusions(self):
        ranges = [[1, '1.1.1.0', '1.1.1.255', 'CN']]
        review = dict(cidr='1.1.1.0/24', source_cidr='1.1.1.0/24', scope='mainland-geography-only',
                      ids=['example:1'], reason='test', origin_asn=1,
                      observed={'regional_sources': {'a': ranges, 'b': ranges}},
                      evidence=['https://rdap.apnic.net/ip/1.1.1.0/24',
                                'https://stat.ripe.net/data/routing-status/data.json?resource=1.1.1.0/24',
                                'https://api.routeviews.org/prefix/1.1.1.0/24'])
        for existing in (['1.1.1.0/26', '1.1.1.192/26'], ['1.1.1.192/26', '1.1.1.0/26']):
            self.assertEqual(ip_rules.national_additions(existing, [review]), ['1.1.1.64/26', '1.1.1.128/26'])

    @patch('review.load', return_value=[])
    def test_payments_exclude_mainland_gateways_and_require_complete_membership(self, _):
        categories = [{'name': name, 'categories': [name]} for name in build.INTL_CATEGORIES]
        for rows, error in [([], 'Missing categories'), ([{'name': 'Apple', 'categories': ['Brand Bundles']}],
                                                         'Apple: missing brand product'),
                            ([{'name': 'Weibo', 'categories': []}], 'Weibo: missing reviewed IP member Weibo CDN')]:
            with self.subTest(error=error), self.assertRaisesRegex(BuildError, error):
                ip_rules.attach_platform_cidrs(categories + rows if rows else [], {})
        pay = {'name': 'Apple Pay', 'categories': ['Payments Intl']}
        cn = {'name': 'Apple CN', 'categories': ['Foreign Direct']}
        mainland, global_ip = '60.29.205.104/32', '17.1.2.3/32'
        ip_rules.attach_platform_cidrs(categories + [pay, cn],
                                      {'Apple Pay': {mainland, global_ip}, 'Apple CN': {mainland}})
        self.assertEqual(pay['ip_cidr'], {mainland, global_ip})
        payments = next(row for row in categories if row['name'] == 'Payments Intl')
        self.assertEqual(payments['ip_cidr'], {global_ip})


class BuildTests(TemporaryFiles):
    def test_domain_overlap_respects_exact_and_label_boundaries(self):
        self.assertTrue(build.is_domain_overlap('push.example', 'DOMAIN', 'push.example'))
        self.assertFalse(build.is_domain_overlap('api.push.example', 'DOMAIN', 'push.example'))
        self.assertFalse(build.is_domain_overlap('notpush.example', 'DOMAIN-SUFFIX', 'push.example'))

    def test_replacement_copies_posix_permissions_to_staged_file(self):
        target = self.root / 'GeoSite.dat'
        target.write_bytes(b'old')
        target.chmod(0o640)
        mode = target.stat().st_mode & 0o777
        with (patch.object(build, 'os', SimpleNamespace(name='posix', replace=os.replace)),
              patch.object(type(target), 'chmod', autospec=True, side_effect=type(target).chmod) as chmod):
            build.write_if_changed(target, b'new')
        staged, permissions = chmod.call_args.args
        self.assertNotEqual(staged, target)
        self.assertEqual((permissions, target.stat().st_mode & 0o777), (mode, mode))
        self.assertEqual(target.read_bytes(), b'new')

    @patch('build.time.sleep')
    def test_last_download_attempt_can_succeed_or_preserve_the_original_error(self, sleep):
        self.enterContext(patch.object(build, 'CACHE', self.root))
        body = b''.join(f'host{i}.example\n'.encode() for i in range(10000))
        for last in (TimeoutError('lost connection'), io.BytesIO(body)):
            sleep.reset_mock()
            with patch('urllib.request.urlopen', side_effect=[TimeoutError(), TimeoutError(), last]):
                if isinstance(last, TimeoutError):
                    with self.assertRaisesRegex(BuildError, 'no matching snapshot.*lost connection') as failure:
                        build.fetch_source(build.SOURCE_URL)
                    self.assertIs(failure.exception.__cause__, last)
                    self.assertFalse((self.root / 'cn-additional-list.txt').exists())
                else:
                    domains, stats, mode = build.fetch_source(build.SOURCE_URL)
                    self.assertEqual((len(domains), mode), (10000, 'fresh'))
                    self.assertEqual(stats['sha256'], hashlib.sha256(body).hexdigest())
            self.assertEqual(sleep.call_args_list, [call(1), call(2)])

    def test_mrs_accepts_dot_suffix_but_stash_requires_verified_source(self):
        def convert(args):
            if args[3] == 'text':
                self.assertEqual(args[4].read_text('utf-8'), '+.push.example\n')
                args[-1].write_bytes(b'compiled')
            else:
                args[-1].write_bytes(b'.push.example\n')

        target = self.root / 'Stash/Push.mrs'
        with patch('build.run', side_effect=convert):
            build.compile_mrs(Path('mihomo'), 'Push', [], ['push.example'], target)
        self.assertEqual(target.read_bytes(), b'compiled')
        row = dict(name='Push', output_name='Push', categories=[], exact=set(), suffix={'push.example'})
        proofs = {}
        with (patch.multiple(build, ROOT=self.root, CLIENTS={'Stash': '.mrs'}),
              self.assertRaisesRegex(BuildError, 'Mihomo compiler output missing for Push')):
            build.render_subscriptions([row], {}, None, None, proofs, {'mihomo': 'a' * 64},
                                       SimpleNamespace(skip_compile=False))
        self.assertEqual(proofs, {})
        self.assertEqual(target.read_bytes(), b'compiled')

    def test_srs_rejects_widened_network_after_decompilation(self):
        def convert(args):
            args[-1].write_bytes(b'new' if args[2] == 'compile' else b'{"rules":[{"ip_cidr":"192.0.2.0/24"}]}')

        target = self.root / 'Push.srs'
        target.write_bytes(b'previous')
        with patch('build.run', side_effect=convert), self.assertRaisesRegex(
                BuildError, r'ip_cidr round-trip mismatch for Push: missing .*192[.]0[.]2[.]1/32.*unexpected .*192[.]0[.]2[.]0/24'):
            build.compile_srs(Path('sing-box'), 'Push', [], [], target, extra={'ip_cidr': ['192.0.2.1/32']})
        self.assertEqual(target.read_bytes(), b'previous')

    def test_build_rejects_missing_inputs_and_records_direct_losses_before_cleanup(self):
        root = self.root
        (root / 'v2fly/data').mkdir(parents=True)
        (root / 'apns.txt').write_bytes(b'DOMAIN,push.example\nIP-CIDR,192.0.2.0/24\n')
        for path, contents in [('registry/china-cidr-additions.json', {'records': []}),
                               ('registry/scope-migrations.json', {}), ('all-facts.json', []),
                               ('brand-coverage.json', {'brands': []}), ('build-manifest.json', {'rules': []})]:
            build.write_json(root / path, contents)
        for name in ('China-Native', 'Foreign Direct', 'China'):
            build.write_json(root / 'sing-box' / (name + '.json'), {'rules': [{'domain': ['old.example']}]})
        previous = (root / 'build-manifest.json').read_bytes()
        self.enterContext(patch('sys.argv', ['build.py', '--offline', '--skip-compile', '--mihomo=', '--sing-box=']))
        self.enterContext(patch('review.load', return_value=[]))
        self.enterContext(patch('business_allow.load', return_value=(set(), {})))
        self.enterContext(patch('service_policy.verify_services', return_value={}))
        self.enterContext(patch('business_allow.STATE', root))
        self.enterContext(patch('build.read_source_snapshot', return_value=(set(), {})))
        self.enterContext(patch('ip_rules.load_china_cidrs', return_value=([], {})))
        self.enterContext(patch('ip_rules.load_platform_cidrs', return_value=({'Apple CN': set()}, [])))
        self.enterContext(patch('network_sources.snapshot', return_value=([], [], [], {})))
        self.enterContext(patch('network_sources.add_routes', return_value={}))
        self.enterContext(patch('blocking.prepare_all', return_value=({}, {'pcdn': {}})))
        self.enterContext(patch('blocking.render_all'))
        self.enterContext(patch('dns_policy.endpoints'))
        self.enterContext(patch('dns_policy.publish'))
        self.enterContext(patch.object(apns, 'SOURCE', root / 'apns.txt'))
        self.enterContext(patch.multiple(build, ROOT=root, STATE=root, CACHE=root, CANON=root,
                                         MANIFEST=root / 'manifest.json', OUTPUT_MERGES={}))
        cleanup = self.enterContext(patch('build.remove_obsolete_files'))

        def rejected(message):
            with redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(build.main(), 1)
            self.assertIn(message, errors.getvalue())
            self.assertEqual((root / 'build-manifest.json').read_bytes(), previous)
            cleanup.assert_not_called()

        build.write_json(build.MANIFEST, [])
        rejected('required aggregate absent from manifest: China-Native')
        names = ['China-Native', 'Foreign Direct', 'China', 'Apple CN', *sorted(build.INTL_CATEGORIES)]
        build.write_json(build.MANIFEST, [dict(name=n, status='generated', exact=1, suffix=0, domain_rules=1,
                                              categories=['Foreign Direct'] if n == 'Apple CN' else [])
                                         for n in names])
        rejected('missing canonical source for China-Native')
        for i, name in enumerate(names):
            (root / (name + '.canonical.txt')).write_bytes(f'DOMAIN,host{i}.example\n'.encode())
        rejected('lost domestic coverage')
        report = json.loads((root / 'catalog-audit.json').read_bytes())
        self.assertEqual(report['status'], 'blocked')
        self.assertEqual({row['file'] for row in report['direct_losses']}, {'China', 'China-Native', 'Foreign Direct'})
