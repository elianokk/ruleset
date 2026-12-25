from __future__ import annotations

import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from ip_rules import parse_cidrs
from build import BuildError


class ChinaCIDRParserTests(unittest.TestCase):
    def test_accepts_and_deduplicates_ipv4_ipv6(self):
        values, stats = parse_cidrs('1.1.1.0/24\n2400::/32\n1.1.1.0/24\n', min_networks=2)
        self.assertEqual(values, ['1.1.1.0/24', '2400::/32'])
        self.assertEqual(stats['network_count'], 2)
        self.assertEqual(stats['ipv4_count'], 1)
        self.assertEqual(stats['ipv6_count'], 1)

    def test_rejects_host_bits_in_cidr(self):
        with self.assertRaises(BuildError):
            parse_cidrs('1.1.1.1/24\n2400::/32\n', min_networks=1)

    def test_normalizes_single_ip_addresses_to_host_prefixes(self):
        values, _ = parse_cidrs('1.1.1.1\n2400::1\n', min_networks=1)
        self.assertEqual(values, ['1.1.1.1/32', '2400::1/128'])

    def test_requires_ipv4_and_ipv6(self):
        with self.assertRaises(BuildError):
            parse_cidrs('1.1.1.0/24\n8.8.8.0/24\n', min_networks=1)

    def test_minimum_count_protects_against_empty_or_truncated_source(self):
        with self.assertRaises(BuildError):
            parse_cidrs('1.1.1.0/24\n2400::/32\n', min_networks=3)

    def test_reject_non_public_and_mapped_addresses_in_both_loaders(self):
        from ip_rules import validate_networks
        for cidr in ('::ffff:198.18.5.138/128', '::ffff:8.8.8.8/128', '224.0.0.1/32',
                     '192.88.99.1/32', '198.16.0.0/13', '198.18.6.83/32', 'ff02::1/128'):
            with self.subTest(cidr=cidr):
                with self.assertRaisesRegex(BuildError, 'non-public'):
                    parse_cidrs(cidr, min_networks=1)
                with self.assertRaisesRegex(BuildError, 'non-public'):
                    validate_networks([cidr], 'cidrs')

    def test_failed_refresh_rejects_china_snapshot_with_mismatched_revision(self):
        import datetime as dt
        import ip_rules

        metadata = json.loads(ip_rules.METADATA.read_text('utf-8'))
        metadata['fetched_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        metadata['source_url'] = ip_rules.RAW_URL.format(commit='0' * 40)
        with (patch('ip_rules.METADATA') as saved, patch('ip_rules.CACHE'),
              patch('ip_rules.fetch', side_effect=TimeoutError('timed out')),
              patch('ip_rules.time.sleep'), patch('ip_rules.write_if_changed') as write):
            saved.read_text.return_value = json.dumps(metadata)
            with self.assertRaisesRegex(BuildError, 'pinned metadata'):
                ip_rules.load_china_cidrs()
            write.assert_not_called()

    def test_crlf_china_snapshot_survives_offline_reload(self):
        import ip_rules

        text = ip_rules.SNAPSHOT.read_text('utf-8-sig')
        raw = text.replace('\n', '\r\n').encode()
        revision = json.dumps({'sha': '1' * 40}).encode()
        with (patch('ip_rules.SNAPSHOT') as snapshot, patch('ip_rules.METADATA') as saved,
              patch('ip_rules.CACHE'), patch('ip_rules.write_if_changed') as write,
              patch('ip_rules.fetch', side_effect=[revision, raw]), patch('ip_rules.time.sleep')):
            saved.exists.return_value = False
            fresh, info = ip_rules.load_china_cidrs()
            write.assert_any_call(snapshot, raw)
            saved.exists.return_value = True
            saved.read_text.return_value = json.dumps(info)
            snapshot.read_text.return_value = text
            cached, metadata = ip_rules.load_china_cidrs(offline=True)
            self.assertEqual(cached, fresh)
            self.assertEqual(metadata['sha256'], info['sha256'])

    def test_reviewed_additions_only_fill_uncovered_addresses(self):
        from ip_rules import national_additions
        ranges = [[1, '1.1.1.0', '1.1.1.255', 'CN']]
        record = dict(cidr='1.1.1.0/24', source_cidr='1.1.1.0/24', scope='mainland-geography-only',
                      ids=['example:1'], reason='test', origin_asn=1,
                      observed={'regional_sources': {'first': ranges, 'second': ranges}},
                      evidence=['https://rdap.apnic.net/ip/1.1.1.0/24',
                                'https://stat.ripe.net/data/routing-status/data.json?resource=1.1.1.0/24',
                                'https://api.routeviews.org/prefix/1.1.1.0/24'])
        self.assertEqual(national_additions(['1.1.1.0/25'], [record]), ['1.1.1.128/25'])
        self.assertFalse(national_additions(['1.1.0.0/16'], [record]))
        self.assertFalse(national_additions(['1.1.1.0/25', '1.1.1.128/25'], [record]))
        for invalid in (dict(scope='brand'), dict(cidr='1.1.0.0/16'), dict(evidence=[]),
                        dict(evidence=['https://a.test/', 'https://b.test/']),
                        dict(observed={'regional_sources': {'first': ranges, 'second': []}}),
                        dict(observed={'regional_sources': {'first': ranges,
                             'second': [[1, '1.1.1.1', '1.1.1.255', 'CN']]}})):
            with self.assertRaises(BuildError):
                national_additions([], [record | invalid])
        with self.assertRaises(BuildError):
            national_additions([], [record, record])


class PlatformIPTests(unittest.TestCase):
    def test_microsoft_endpoint_schema_accepts_teams_rename_but_rejects_unknown_purpose(self):
        from ip_rules import parse_platform_cidrs
        rows = [
            {'id': 11, 'serviceArea': 'MicrosoftTeams', 'category': 'Optimize',
             'ips': ['52.112.0.0/14']},
            {'id': 12, 'serviceArea': 'MicrosoftTeams', 'category': 'Allow',
             'ips': ['52.122.0.0/15']},
        ]
        self.assertEqual(
            parse_platform_cidrs(json.dumps(rows), 'teams'),
            ['52.112.0.0/14', '52.122.0.0/15'],
        )
        for mutation in (
            lambda item: item.update(serviceArea='UnknownTeams'),
            lambda item: item.update(category='Optimize'),
            lambda item: item.update(ips=[]),
            lambda item: item.pop('ips'),
        ):
            changed = json.loads(json.dumps(rows))
            mutation(changed[1])
            with self.subTest(changed=changed), self.assertRaises(BuildError):
                parse_platform_cidrs(json.dumps(changed), 'teams')

    def test_invalid_retry_after_uses_backoff_and_closes_terminal_errors(self):
        from urllib.error import HTTPError
        from ip_rules import fetch

        failures = [HTTPError('https://example.test', code, 'failure', {'Retry-After': 'NaN'}, None)
                    for code in (429, 503, 404)]
        with (patch('ip_rules.urllib.request.urlopen', side_effect=failures),
              patch('ip_rules.time.sleep') as sleep):
            with self.assertRaises(HTTPError) as raised:
                fetch('https://example.test', limit=100)
        self.assertIs(raised.exception, failures[-1])
        self.assertTrue(all(error.closed for error in failures))
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1.0, 2.0])

    def test_dns_policy_rejects_invalid_ip_with_source_line(self):
        import dns_policy

        for name, raw in (('Google DNS CN', b'server=/example.com/999.8.8.8'),
                          ('DNS Hijacking', b'bogus-nxdomain=invalid')):
            filename, _ = dns_policy.FILES[name]
            with self.subTest(name=name), self.assertRaisesRegex(BuildError, filename + ':2'):
                dns_policy.parse(name, b'# comment\n' + raw)

    def test_dns_snapshot_requires_pinned_repository_and_revision(self):
        import dns_policy

        lock = json.loads((dns_policy.CACHE / 'dns-policy-lock.json').read_text('utf-8'))
        for changed in ({'repository': 'other/source'}, {'commit': 'unknown'}):
            with (self.subTest(changed=changed),
                  patch.object(Path, 'read_text', return_value=json.dumps(lock | changed)),
                  self.assertRaisesRegex(BuildError, 'DNS policy')):
                dns_policy.policy_values('DNS Hijacking', [])

    def test_publication_fallback_rejects_future_or_naive_snapshot_time(self):
        import ip_rules

        spec = next(item for item in ip_rules.PLATFORM_SOURCES if item['id'] == 'zoom-v4')
        saved = json.loads((ip_rules.CACHE / 'platform-ips' / 'zoom-v4.json').read_text('utf-8'))
        for stamp in ('2999-12-31T00:00:00+00:00', '2026-12-16T00:00:00', 'not-a-date'):
            with (self.subTest(stamp=stamp), patch.object(Path, 'mkdir'),
                  patch.object(Path, 'read_text', return_value=json.dumps(dict(saved, fetched_at_utc=stamp))),
                  patch('os.environ', {'GITHUB_ACTIONS': 'true'}),
                  self.assertRaisesRegex(BuildError, 'zoom-v4.*timestamp')):
                ip_rules.load_platform_cidrs(sources=[spec], offline=True)

    def test_apns_rejects_conflicting_options_for_the_same_cidr(self):
        import apns

        data = ('DOMAIN,example.com\nIP-CIDR,17.1.2.3,no-resolve\n'
                'IP-CIDR,17.1.2.3/32\n')
        with patch('apns.SOURCE') as source:
            source.read_text.return_value = data
            with self.assertRaisesRegex(ValueError, ':3:.*17.1.2.3/32'):
                apns.load()
            source.read_text.return_value = data.replace('/32\n', '/32,no-resolve\n')
            self.assertEqual(apns.load()['IP-CIDR'], {'17.1.2.3/32,no-resolve'})

    def test_apns_rejects_unexpected_fields_and_identifies_the_bad_line(self):
        import apns

        with patch('apns.SOURCE') as source:
            for line in ('DOMAIN-KEYWORD,push,direct', 'IP-CIDR,17.1.2.3/32,', 'IP-CIDR,17.1.2.3/24'):
                source.read_text.return_value = 'DOMAIN,example.com\nIP-CIDR,17.0.0.0/8\n' + line
                with self.subTest(line=line), self.assertRaisesRegex(ValueError, ':3:'):
                    apns.load()

    def test_http_fetch_retries_429_and_honors_retry_after(self):
        from email.message import Message
        from urllib.error import HTTPError
        from ip_rules import fetch

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self, _limit):
                return b'8.8.8.8/32\n'

        headers = Message()
        headers['Retry-After'] = '0'
        failure = HTTPError('https://example.test', 429, 'rate limited', headers, None)
        with patch('ip_rules.urllib.request.urlopen', side_effect=[failure, Response()]) as opener, \
             patch('ip_rules.time.sleep') as sleep:
            self.assertEqual(fetch('https://example.test', limit=100), b'8.8.8.8/32\n')
        self.assertTrue(failure.closed)
        self.assertEqual(opener.call_count, 2)
        sleep.assert_called_once_with(0.0)

    def test_http_fetch_retries_timeouts_then_raises(self):
        from ip_rules import fetch
        with patch('ip_rules.urllib.request.urlopen', side_effect=TimeoutError('timed out')) as opener, \
             patch('ip_rules.time.sleep') as sleep:
            with self.assertRaises(TimeoutError):
                fetch('https://example.test', limit=100)
        self.assertEqual(opener.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_anthropic_inbound_does_not_import_outbound_explanations_or_retired_ranges(self):
        from ip_rules import parse_platform_cidrs
        html = ('<h2 id="outbound-ip-addresses">Outbound</h2><pre>160.79.104.0/21</pre>'
                '<h2 id="inbound-ip-addresses">Inbound</h2><pre><code>160.79.104.0/23\n153.61.224.0/22</code></pre>'
                '<p>The inbound /23 is part of outbound 160.79.104.0/21.</p><pre><code>2607:6bc0::/48</code></pre>'
                '<h2 id="retired">Retired</h2><pre>34.162.46.92/32</pre>')
        self.assertEqual(set(parse_platform_cidrs(html,'anthropic-inbound')), {'160.79.104.0/23','153.61.224.0/22','2607:6bc0::/48'})
        with self.assertRaises(BuildError): parse_platform_cidrs('<h2>changed layout</h2>','anthropic-inbound')

    def test_stripe_only_imports_api_not_webhook_or_egress_lists(self):
        from ip_rules import parse_platform_cidrs
        self.assertEqual(parse_platform_cidrs('{"API":["13.112.224.240"],"WEBHOOKS":["1.1.1.1"]}','stripe-api'),['13.112.224.240/32'])
        with self.assertRaises(BuildError): parse_platform_cidrs('{"WEBHOOKS":["1.1.1.1"]}','stripe-api')

    def test_rejects_invalid_noncanonical_and_private_platform_ips(self):
        from ip_rules import parse_platform_cidrs
        for value in ('10.0.0.0/8','160.79.104.1/23','0.0.0.0/0','not-a-cidr'):
            with self.subTest(value=value), self.assertRaises(BuildError): parse_platform_cidrs(value,'cidrs')

    def test_platform_ips_reach_every_category_membership_but_not_unrelated_categories(self):
        from ip_rules import attach_platform_cidrs
        from build import INTL_CATEGORIES
        rows = [{'name':cat,'categories':[cat],'ip_cidr':set()} for cat in INTL_CATEGORIES]
        rows += [{'name':'Shared service','categories':['Games Intl','Media Intl']},
                 {'name':'Finance-only detail','categories':['Finance Intl'],'ip_cidr':{'9.9.9.9/32'}},
                 {'name':'China','categories':['China'],'ip_cidr':['1.0.1.0/24']}]
        with patch('review.apply_ips'):
            counts=attach_platform_cidrs(rows,{'Shared service':{'8.8.8.8/32'}})
        self.assertEqual(counts['Games Intl'],1)
        self.assertEqual(counts['Media Intl'],1)
        self.assertEqual(counts['Banks'],0)
        self.assertEqual(set(rows[-1]['ip_cidr']),{'1.0.1.0/24'})
        self.assertEqual(rows[-2]['ip_cidr'],{'9.9.9.9/32'})
        with self.assertRaises(BuildError): attach_platform_cidrs(rows,{'Unclassified service':{'8.8.8.8/32'}})

    def test_text_formats_put_platform_ips_after_domains_and_keep_no_resolve(self):
        from build import render_for_client
        for client in ('Quantumult-X','Surge','Loon','Shadowrocket','Egern'):
            text=render_for_client(client,['api.example.com'],['example.net'],'proxy',['2607:6bc0::/48','8.8.8.8/32','1.1.1.0/24'],ip_no_resolve=True).decode()
            self.assertLess(text.index('example.net'),text.index('8.8.8.8/32'))
            self.assertLess(text.index('1.1.1.0/24'),text.index('8.8.8.8/32'))
            self.assertLess(text.index('8.8.8.8/32'),text.index('2607:6bc0::/48'))
            if client!='Egern': self.assertIn('no-resolve',text)
            if client=='Egern': self.assertEqual(text.count('ip_cidr_set:'),1)
        china=render_for_client('Surge',[],[], 'direct',['1.0.1.0/24']).decode()
        self.assertNotIn('no-resolve',china)

    def test_quality_gate_rejects_ipv4_after_ipv6(self):
        from verify import verify_ip_family_order
        with self.assertRaisesRegex(RuntimeError, 'position 2.*position 1'):
            verify_ip_family_order(['2607:6bc0::/48', '8.8.8.8/32'], 'fixture')

    def test_quality_gate_rejects_noncanonical_cidr(self):
        from verify import verify_ip_family_order
        with self.assertRaisesRegex(RuntimeError, 'non-canonical CIDR'):
            verify_ip_family_order(['8.8.8.8'], 'fixture')

    def test_compiler_cidr_merging_must_preserve_exact_address_coverage(self):
        from build import canonical_cidr_set
        self.assertEqual(canonical_cidr_set(['8.8.8.0/32','8.8.8.1/32','2607:6bc0::/48']), canonical_cidr_set(['8.8.8.0/31','2607:6bc0::/48']))
        self.assertNotEqual(canonical_cidr_set(['8.8.8.0/32']),canonical_cidr_set(['8.8.8.0/31']))
        self.assertNotEqual(canonical_cidr_set(['8.8.8.0/31']),canonical_cidr_set(['8.8.8.1/32']))


class DirectPublicationTests(unittest.TestCase):
    def setUp(self):
        self.national = ['1.0.1.0/24', '2400:3200::/32']
        self.rules = {
            'China-Native': {'domain_suffix': ['example.cn'], 'ip_cidr': self.national.copy()},
            'Foreign Direct': {'domain': ['cn.example.com', 'cn.example.cn'], 'ip_cidr': ['1.2.3.4/32']},
            'China': {'domain': ['cn.example.com'], 'domain_suffix': ['example.cn'],
                      'ip_cidr': self.national + ['1.2.3.4/32']},
        }

    def test_union_accepts_compacted_domains(self):
        from verify import verify_direct
        verify_direct(self.rules.__getitem__, self.national)

    def test_union_preserves_only_documented_regional_children(self):
        from verify import verify_direct
        for name in ('China-Native', 'China'):
            self.rules[name]['domain_suffix'].extend(['bj.bcebos.com', 's3.bj.bcebos.com'])
        verify_direct(self.rules.__getitem__, self.national)
        self.rules['China']['domain_suffix'].remove('s3.bj.bcebos.com')
        with self.assertRaisesRegex(RuntimeError, 'China domains differ'):
            verify_direct(self.rules.__getitem__, self.national)

    def test_publication_rejects_misplaced_networks_and_incomplete_union(self):
        from verify import verify_direct
        for name, field, wrong, error in [
            ('China-Native', 'ip_cidr', ['223.5.5.5/32'], 'China-Native missing'),
            ('China', 'ip_cidr', ['1.0.1.0/24', '1.2.3.4/32'], 'China missing'),
            ('China', 'ip_cidr', self.national, 'China IPs differ'),
            ('Foreign Direct', 'ip_cidr', self.national, 'Foreign Direct inherited'),
            ('China', 'domain', ['other.example.com'], 'China domains differ'),
        ]:
            with self.subTest(name=name, error=error), patch.dict(self.rules[name], {field: wrong}):
                with self.assertRaisesRegex(RuntimeError, error):
                    verify_direct(self.rules.__getitem__, self.national)


class ServiceCoverageTests(unittest.TestCase):
    def test_brand_keeps_own_product_and_regional_networks_without_backflow(self):
        from build import INTL_CATEGORIES
        from ip_rules import attach_platform_cidrs
        catalog = {'brands': [{'name': 'Brand', 'members': ['Product']}], 'products': []}
        rows = [{'name': c, 'categories': [c]} for c in INTL_CATEGORIES]
        rows += [{'name': 'Brand', 'categories': ['Brand Bundles', 'CDN']},
                 {'name': 'CDN', 'categories': ['CDN']},
                 {'name': 'Product', 'categories': ['Brand Services', 'Communication']},
                 {'name': 'Communication', 'categories': ['Communication']},
                 {'name': 'Brand CN', 'categories': ['Foreign Direct']},
                 {'name': 'China', 'categories': ['China', 'China-Native', 'Domestic aggregate']},
                 {'name': 'China-Native', 'categories': ['China-Native', 'Domestic aggregate'], 'ip_cidr': ['1.0.1.0/24', '2400:3200::/32']},
                 {'name': 'Foreign Direct', 'categories': ['Foreign Direct', 'Domestic aggregate']},
                 {'name': 'DNS CN', 'categories': ['China-Native']}]
        with patch('review.apply_ips'), patch('build.BUSINESS_CATALOG', catalog):
            attach_platform_cidrs(rows, {'Brand': {'8.8.8.8/32'}, 'Product': {'9.9.9.9/32'}, 'Brand CN': {'1.2.3.4/32'}})
        ips = {r['name']: set(r.get('ip_cidr', [])) for r in rows}
        self.assertEqual(ips['Brand'], {'8.8.8.8/32', '9.9.9.9/32', '1.2.3.4/32'})
        self.assertEqual(ips['Communication'], {'9.9.9.9/32'})
        self.assertFalse(ips['CDN'])
        self.assertEqual(ips['China-Native'], ips['DNS CN'] | {'1.0.1.0/24', '2400:3200::/32'})
        self.assertEqual(ips['Foreign Direct'], ips['Brand CN'])
        self.assertEqual(ips['China'], ips['China-Native'] | ips['Foreign Direct'])

    def test_apple_pay_uses_only_production_and_keeps_chinese_gateway_separate(self):
        from ip_rules import parse_platform_cidrs
        data = ('Listing 1. Apple Pay IP addresses and domain names for production.\n```other\n'
                'apple-pay-gateway.apple.com (Global) 17.1.2.3/32\n'
                'cn-apple-pay-gateway.apple.com (China Region) 60.29.205.104/32\n```\n'
                'Listing 2. Sandbox\n```other\n17.5.6.7/32\n```')
        self.assertEqual(parse_platform_cidrs(data, 'apple-pay'), ['17.1.2.3/32', '60.29.205.104/32'])
        self.assertEqual(parse_platform_cidrs(data, 'apple-pay-cn'), ['60.29.205.104/32'])
        with self.assertRaises(BuildError):
            parse_platform_cidrs(data.replace('China Region', 'other'), 'apple-pay')

    def test_google_excludes_cloud_tenants_from_both_address_families(self):
        from ip_rules import google_services
        def source(ip4, ip6):
            return {'syncToken': 'version', 'prefixes': [{'ipv4Prefix': ip4}, {'ipv6Prefix': ip6}]}
        data = {'all': source('8.8.8.0/24', '2001:4860::/32'), 'cloud': source('8.8.8.0/25', '2001:4860::/33')}
        self.assertEqual(set(google_services(data)), {'8.8.8.128/25', '2001:4860:8000::/33'})
        data['cloud']['syncToken'] = 'older'
        with self.assertRaises(BuildError):
            google_services(data)

    def test_github_pages_subnet_and_other_shared_infrastructure_are_excluded(self):
        from ip_rules import parse_platform_cidrs
        github = {'web': ['185.199.108.0/22'], 'api': ['8.8.8.8/32'], 'git': ['1.1.1.1/32'],
                  'packages': [], 'shared_ingress': ['1.1.1.0/24'], 'pages': ['185.199.108.153/32'], 'actions': ['9.9.9.9']}
        self.assertEqual(parse_platform_cidrs(json.dumps(github), 'github'), ['8.8.8.8/32'])
        aws = {'prefixes': [{'service': 'EC2', 'ip_prefix': '8.8.8.0/24'},
                            {'service': 'CHIME_MEETINGS', 'ip_prefix': '99.77.128.0/18'}], 'ipv6_prefixes': []}
        self.assertEqual(parse_platform_cidrs(json.dumps(aws), 'aws-chime'), ['99.77.128.0/18'])
        atlassian = {'items': [{'direction': [direction], 'perimeter': 'commercial', 'cidr': addr}
                               for direction, addr in [('ingress', '8.8.8.8/32'), ('egress', '9.9.9.9/32')]]}
        self.assertEqual(parse_platform_cidrs(json.dumps(atlassian), 'atlassian'), ['8.8.8.8/32'])

    def test_meeting_tables_have_boundaries_and_do_not_accept_unrelated_ranges(self):
        from ip_rules import parse_platform_cidrs
        header = 'IPv4 Subnets for Media Services 4.152.214.0/24* IPv6 Address Ranges for Media Services '
        body = '2402:2500::/34 * Azure data centers 8.8.8.0/24'
        self.assertEqual(parse_platform_cidrs(header + body, 'webex'), ['4.152.214.0/24', '2402:2500::/34'])
        with self.assertRaises(BuildError):
            parse_platform_cidrs(header + '2402:2500::/34', 'webex')
        with self.assertRaises(BuildError):
            parse_platform_cidrs('Allow access to Meet 8.8.8.0/24', 'google-meet')

    def test_failed_refresh_cannot_replace_snapshot_or_lose_ipv6(self):
        from ip_rules import load_platform_cidrs
        spec = {'id': 'test', 'category': 'AI Intl', 'platform': 'Service', 'url': 'https://example.org', 'format': 'cidrs', 'minimum': 1}
        with tempfile.TemporaryDirectory() as tmp, patch('ip_rules.CACHE', Path(tmp)), patch('ip_rules.fetch') as fetch:
            fetch.return_value = b'8.8.8.8/32\n2001:4860::/32\n'
            before, _ = load_platform_cidrs(sources=[spec])
            fetch.return_value = b'8.8.8.8/32\n9.9.9.9/32\n'
            after, report = load_platform_cidrs(sources=[spec])
            self.assertEqual(before, after)
            self.assertEqual(report[0]['mode'], 'cached')
            self.assertIn('IPv6', report[0]['latest_attempt_error'])
            snapshot = Path(tmp) / 'platform-ips/test.txt'
            snapshot.write_bytes(snapshot.read_bytes() + b' ')
            with self.assertRaisesRegex(BuildError, 'Corrupted'):
                load_platform_cidrs(sources=[spec], offline=True)


if __name__ == '__main__':
    unittest.main()
