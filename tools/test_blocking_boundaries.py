import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import block_sources
import blocking
import build
import business_allow
import dns_policy
import network_sources
import policy_guard
import routing_quality
from build import BuildError
from pcdn import Rules, route_overlaps
from resolver import Source


class MatcherTests(unittest.TestCase):
    def test_only_enclosing_regex_groups_can_be_unwrapped_for_loon(self):
        adjacent = r'DOMAIN-REGEX,(^live\.)(edge\.test$)'
        rules = Rules(r'DOMAIN-REGEX,((^(vod|p2p)\.edge\.test$))' + '\n' + adjacent)
        lines, missing = rules.text_extra('Loon')
        self.assertEqual(lines, ['DOMAIN-WILDCARD,p2p.edge.test', 'DOMAIN-WILDCARD,vod.edge.test'])
        self.assertEqual(missing, [adjacent])
        self.assertTrue(rules.matches('live.edge.test'))
        self.assertFalse(rules.matches('live.edge.test.other'))

    def test_literal_hits_do_not_imply_whole_suffix_coverage(self):
        rules = Rules(r'''DOMAIN-WILDCARD,node.*
DOMAIN-REGEX,^node\.edge\.test$
DOMAIN-WILDCARD,*.edge.test
DOMAIN-REGEX,^.*\.edge\.test$''')
        host = 'node.edge.test'
        self.assertEqual(len(set(rules.matching_rules(host))), 4)
        self.assertEqual(set(rules.matching_rules(host, suffix=True)), {
            ('DOMAIN-WILDCARD', '*.edge.test'), ('DOMAIN-REGEX', r'^.*\.edge\.test$')})
        self.assertFalse(route_overlaps(rules, 'suffix', 'edge.test'))
        with self.assertRaisesRegex(ValueError, 'unsupported route kind: keyword'):
            route_overlaps(rules, 'keyword', host)

    def test_pcdn_rejects_empty_and_reports_physical_line_after_blanks(self):
        with self.assertRaisesRegex(ValueError, 'empty PCDN rules'):
            Rules('  \n\t')
        for bad in ('DOMAIN-REGEX,[', 'DOMAIN,bad host'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'invalid PCDN rule at line 3:'):
                Rules('DOMAIN,ok.test\n\n' + bad)

    def test_extra_ads_rejects_ambiguous_keywords_and_bad_wildcards(self):
        for bad, error in [('DOMAIN-KEYWORD,ad,word,REJECT', 'unsupported supplemental Ads rule'),
                           ('DOMAIN-KEYWORD,ad,word', 'Ads action must be REJECT'),
                           ('DOMAIN-KEYWORD,ad\rword', 'unsupported supplemental Ads rule'),
                           ('DOMAIN-WILDCARD,*.test/path', 'invalid wildcard')]:
            line = 3 if '\r' in bad else 2
            with self.subTest(bad=bad), self.assertRaisesRegex(BuildError, f'extra:{line}: {error}'):
                blocking.parse_ads_extra('# header\n' + bad, source_name='extra')

    def test_comments_do_not_count_and_duplicate_keywords_keep_one_rule(self):
        comments = '# header\r\n; disabled\n'
        empty, info = blocking.parse_ads_extra(comments)
        self.assertIsNone(empty)
        self.assertEqual((info['input_lines'], info['unique_rules']), (0, 0))
        rules, info = blocking.parse_ads_extra(comments + 'DOMAIN-KEYWORD,Promo,REJECT\r\nDOMAIN-KEYWORD,promo\n')
        self.assertEqual((info['input_lines'], info['unique_rules']), (2, 1))
        self.assertTrue(rules.matches('promo.example'))
        self.assertFalse(rules.matches('pro.example'))

    def test_filter_bounds_open_regex_and_requires_a_surviving_domain(self):
        pattern = r'^ad[0-9]+\.edge\.test'
        rules = Rules('DOMAIN,blocked.test\nDOMAIN-REGEX,' + pattern)
        removed = blocking.filter_group(rules, {'safe.test'})
        self.assertEqual([r['value'] for r in removed], [pattern])
        self.assertTrue(rules.matches('ad7.edge.test'))
        self.assertFalse(rules.matches('ad7.edge.test.safe.test'))
        with self.assertRaisesRegex(BuildError, 'empty domain block set'):
            blocking.filter_group(rules, {'blocked.test'})

    def test_business_action_ignores_ads_but_refuses_a_tied_route_or_duplicate(self):
        host = 'pay.shop.test'
        direct = dict(name='China', categories=['China-Native'], exact={host}, suffix=set())
        proxy = dict(direct, name='Shop', categories=['Standalone'])
        rows = [dict(direct, name='Ads', routing='reject'), direct]
        business_allow.add_normal_rules(rows, {host})
        self.assertEqual(rows[-1]['qx_domain_policies'], {host: 'direct'})
        with self.assertRaisesRegex(BuildError, 'already exists: Business Allow'):
            business_allow.add_normal_rules(rows, {host})
        with self.assertRaisesRegex(BuildError, 'Conflicting ordinary routing.*pay.shop.test'):
            business_allow.add_normal_rules([direct, proxy], {host})


class TemporaryTree(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.state = self.root / '.ruleset'
        self.registry = self.state / 'registry'
        self.registry.mkdir(parents=True)
        for module in (block_sources, blocking, business_allow, dns_policy, policy_guard):
            self.enterContext(patch.object(module, 'STATE', self.state))


class SourceTests(TemporaryTree):
    def test_bad_sources_report_both_lines_and_stop_blocker_preparation(self):
        (self.root / 'feed').write_text('url:bad.test\nfull:bad..test\nvalid.test @ads\n')
        source = Source(self.root)
        self.assertEqual([(e['line'], e['raw']) for e in source.errors],
                         [(1, 'url:bad.test'), (2, 'full:bad..test')])
        self.assertEqual(set(source.rules), {'feed:3'})
        for domains, error in [(set(), 'missing business exceptions'), ({'safe.test'}, 'parse errors')]:
            with self.subTest(domains=domains), self.assertRaisesRegex(BuildError, error):
                blocking.prepare_all([], {}, business_domains=domains, source=source, exact_hosts=set())

    def test_include_failures_and_native_selection(self):
        (self.root / 'a').write_text('include:b\n')
        with self.assertRaisesRegex(ValueError, 'missing include b'):
            Source(self.root)
        child = self.root / 'b'
        child.write_text('include:a\n')
        with self.assertRaisesRegex(ValueError, "include cycle .*'a', 'b', 'a'"):
            Source(self.root)
        child.write_text('local.test @cn\nshared.test\noverseas.test @!cn\n')
        self.assertEqual(Source(self.root).select(['a'], mode='native'), {'b:1', 'b:2'})

    def test_agh_refuses_unsupported_lines_and_allow_rules_in_block_feed(self):
        for rule, error in [('unsupported', 'unsupported rules'), ('@@||safe.test^', ':2 expected a force-block')]:
            groups = {'Trackers': set()}
            with self.subTest(rule=rule), self.assertRaisesRegex(BuildError, error):
                block_sources.add_agh(groups, '! source\n' + rule)
            self.assertFalse(groups['Trackers'])

    def test_invalid_evidence_cannot_broaden_exemptions(self):
        host = dict(kind='suffix', value='service.test', allow_when_blocking=True,
                    evidence_url='https://service.test/help')
        catalog = {'products': [{'name': 'Service', 'hosts': [host]}]}
        (self.registry / 'business-catalog.json').write_text(json.dumps(catalog))
        with self.assertRaisesRegex(BuildError, 'Invalid required service host: Service'):
            block_sources.required_service_hosts()
        row = dict(host='api.service.test', evidence=host['evidence_url'], reason='API',
                   targets=['Service'], ids=['Service.list:0'])
        (self.registry / 'normal-services.json').write_text(json.dumps([row]))
        with self.assertRaisesRegex(BuildError, 'Invalid normal service evidence'):
            business_allow.normal_services()

    def test_overlap_review_rejects_third_party_priority_and_reversed_duplicate(self):
        row = dict(left='AI Intl', right='China-Native', first='AI Intl', reason='regional API',
                   rules=[['api.service.test', '+.service.test']])
        reverse = dict(row, left=row['right'], right=row['left'], rules=[row['rules'][0][::-1]])
        with patch.object(routing_quality, 'REGISTRY', self.registry):
            for rows, error in [([dict(row, first='Ads')], 'Invalid overlap review'),
                                ([row, reverse], 'Invalid or repeated review')]:
                (self.registry / 'overlap-policy.json').write_text(json.dumps(rows))
                with self.subTest(error=error), self.assertRaisesRegex(BuildError, error):
                    routing_quality.policies()


class DnsTests(TemporaryTree):
    def test_encrypted_resolvers_require_distinct_regional_and_unique_routes(self):
        doh = dict(name='DoH', exact=set(dns_policy.DOT), suffix=set())
        cn = dict(name='DNS CN', exact={'resolver.test'})
        cases = [([cn, dict(doh, exact=doh['exact'] - {'dns.google'})], 'Review regional'),
                 ([dict(cn, exact={'dns.google'}), doh], 'Review regional'),
                 ([cn, doh, {'name': 'DoT'}], 'duplicate DNS route: DoT')]
        for rows, error in cases:
            with self.subTest(rows=rows), self.assertRaisesRegex(BuildError, error):
                dns_policy.endpoints(rows)

    def test_sync_rejects_partial_updates_before_replacing_any_snapshot(self):
        files = {'Apple DNS CN': ('apple.conf', 1), 'Google DNS CN': ('google.conf', 2)}
        self.enterContext(patch.multiple(dns_policy, CACHE=self.state, FILES=files))
        old = b''.join(f'server=/g{i}.test/192.0.2.1\n'.encode() for i in range(10))
        (self.state / 'google.conf').write_bytes(old)
        with self.assertRaisesRegex(BuildError, 'invalid dnsmasq revision'):
            dns_policy.sync(lambda url: b'{"sha":"main"}')
        incoming = [json.dumps({'sha': 'a' * 40}).encode(), b'server=/apple.test/192.0.2.1']
        for data, error in [(old.splitlines()[0] + b'\n' + old.splitlines()[0], 'only 1 entries'),
                            (b'\n'.join(old.splitlines()[:8]), 'shrank over 10%: google.conf')]:
            responses = iter([*incoming, data])
            with self.subTest(error=error), self.assertRaisesRegex(BuildError, error):
                dns_policy.sync(lambda url: next(responses))
            self.assertEqual((self.state / 'google.conf').read_bytes(), old)
            self.assertFalse((self.state / 'apple.conf').exists())
            self.assertFalse((self.state / 'dns-policy-lock.json').exists())

    def test_uncompiled_dns_preview_filters_business_parents_and_blocked_hosts(self):
        files = {'Apple DNS CN': ('apple.conf', 3)}
        self.enterContext(patch.multiple(dns_policy, ROOT=self.root, CACHE=self.state, FILES=files))
        responses = iter([json.dumps({'sha': 'a' * 40}).encode(),
                          b'server=/shop.test/192.0.2.1\nserver=/ads.test/192.0.2.1\nserver=/ok.test/192.0.2.1'])
        dns_policy.sync(lambda url: next(responses))
        with patch.object(business_allow, 'load', return_value=({'pay.shop.test'}, {})):
            report = dns_policy.publish([Rules('DOMAIN,ads.test')], None, None, skip_compile=True)
        directory = self.root / 'DNS'
        self.assertEqual({p.suffix for p in directory.iterdir()}, {'.txt', '.json'})
        self.assertEqual((directory / 'Apple DNS CN.txt').read_text(), '+.ok.test\n')
        self.assertEqual(report['Apple DNS CN']['suffixes'], 1)
        self.assertNotIn('sha256', report['Apple DNS CN'])


class PublicationTests(TemporaryTree):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(policy_guard, 'ROOT', self.root))
        self.enterContext(patch.object(build, 'STATE', self.state))
        self.data = self.state / 'cache/v2fly/data'
        self.data.mkdir(parents=True)
        for tag, host in [('ads', 'ad.test'), ('telemetry', 'metrics.test'), ('httpdns-cn', 'httpdns.test')]:
            (self.data / ('category-' + tag)).write_text(host)
        agh = self.state / 'cache/agh-rules-cn'
        agh.mkdir()
        (agh / 'rules.txt').write_text('||log.shop.test^$important')
        (agh / 'user_rules.yaml').write_text('- "@@||pay.shop.test^"')
        (self.registry / 'ads-extra.txt').write_text('# no supplemental ads')
        (self.state / 'pcdn.txt').write_text('DOMAIN,peer.test')

    def test_reserved_name_collision_stops_before_writing_filtered_rules(self):
        with self.assertRaisesRegex(BuildError, 'reserved blocking subscription'):
            blocking.prepare_all([{'name': 'aDs'}], {}, exact_hosts=set())
        self.assertFalse((self.state / 'pcdn-filtered.txt').exists())

    def test_invalid_schema_and_orphaned_compiled_file(self):
        for client in build.CLIENTS:
            (self.root / client).mkdir()
        build.write_json(self.root / 'sing-box/Ads.json', {'version': 2, 'rules': [{}, {}]})
        with self.assertRaisesRegex(BuildError, 'Invalid rule schema: Ads'):
            policy_guard.payload('Ads')
        (self.root / 'Mihomo/retired.mrs').touch()
        reports = {}
        for name in dns_policy.FILES:
            extensions = ['.conf'] if name == 'DNS Hijacking' else ['.txt', '.json', '.mrs', '.srs']
            files = [name + ext for ext in extensions]
            reports[name] = {'files': files, 'sha256': dict.fromkeys(files, 'a' * 64)}
        with self.assertRaisesRegex(BuildError, 'Mihomo: orphan or missing rule files.*retired.mrs'):
            policy_guard.inventory({'rules': [], 'dns_policy': reports})

    def payload(self, name, **rules):
        build.write_json(self.root / 'sing-box' / (name + '.json'), {'version': 2, 'rules': [rules]})

    def publication(self):
        domains, metadata = business_allow.load()
        rows = []
        business_allow.add_normal_rules(rows, domains)
        groups, reports = blocking.prepare_all(rows, {}, exact_hosts=set())
        self.payload(business_allow.NAME, domain_suffix=sorted(domains))
        for row in rows[1:]:
            exact, suffix = build.subscription_domains(row)
            row.update(routing='reject', domain_count=len(exact) + len(suffix))
            self.payload(row['name'], **{k: v for k, v in [('domain', exact), ('domain_suffix', suffix)] if v})

        regional = {'DNS CN': ['dns.test'], 'Apple CN': ['captive.apple.com', 'ocsp.apple.com'],
                    'Google CN': ['google.cn', 'googleapis.cn'], 'Amazon CN': ['amazon.cn'],
                    'Bing CN': ['cn.bing.com'], 'Windows Update CN': ['download.windowsupdate.com'],
                    'Zoom CN': ['zoom.com.cn']}
        self.payload('China', domain=sorted(h for hosts in regional.values() for h in hosts))
        for name, hosts in regional.items():
            self.payload(name, domain=hosts)
        self.enterContext(patch.object(policy_guard, 'protected_dns', return_value={'dns.test'}))
        self.enterContext(patch.object(policy_guard, 'verified_service_hosts', return_value={'api.test'}))
        self.enterContext(patch.object(policy_guard, 'snapshot_domains', return_value=set()))
        routes = {name: ([name.lower() + '.test'], [], [], None) for name in network_sources.ROUTES}
        for name, (hosts, *_) in routes.items():
            rows.append(dict(name=name, routing='direct', total=len(hosts)))
            self.payload(name, domain=hosts)
        self.enterContext(patch.object(network_sources, 'route_values', return_value=routes))
        ads = {'ad.test', 'api.test', 'child.pay.shop.test', 't.co'}
        self.enterContext(patch.object(network_sources, 'snapshot', return_value=(ads, set(), set(), {'v': 1})))
        file = self.root / 'DNS/DNS Hijacking.conf'
        file.parent.mkdir()
        file.write_bytes(b'bogus-nxdomain=192.0.2.1\n')
        dns = {name: {} for name in dns_policy.FILES}
        dns['DNS Hijacking']['sha256'] = {file.name: hashlib.sha256(file.read_bytes()).hexdigest()}
        manifest = dict(rules=rows, business_allow=metadata, blocking=reports, network={'v': 1}, dns_policy=dns)
        return manifest, groups, routes, ads

    def test_network_drift_conflicts_and_uncovered_lowe_hosts(self):
        manifest, groups, routes, ads = self.publication()
        rows = {row['name']: row for row in manifest['rules']}

        def check():
            policy_guard.check_network(manifest, rows, groups, {'pay.shop.test'}, {'api.test'})

        check()
        with patch.dict(manifest, network={'v': 0}), self.assertRaisesRegex(BuildError, 'Network sources changed'):
            check()
        with patch.dict(routes, STUN=(['peer.test'], [], [], None)), self.assertRaisesRegex(
                BuildError, 'STUN includes a rejected destination.*peer.test'):
            check()
        self.payload('STUN', domain_suffix=['stun.test'])
        with self.assertRaisesRegex(BuildError, 'STUN: missing or changed optional routes'):
            check()
        self.payload('STUN', domain=['stun.test'])
        ads.add('child.api.test')
        with self.assertRaisesRegex(BuildError, 'Ads missing Peter Lowe hosts.*child.api.test'):
            check()

    def test_business_protection_and_reject_inventory_drift(self):
        manifest, _, _, _ = self.publication()
        allow = manifest['rules'][0]
        cases = [(manifest['business_allow'], {'source_sha256': '0' * 64}, 'user_rules.yaml changed'),
                 (allow, {'qx_domain_policies': {'pay.shop.test': 'reject'}}, 'invalid Business Allow route'),
                 (manifest, {'blocking': {}}, 'missing reject set')]
        for target, change, error in cases:
            with self.subTest(error=error), patch.dict(target, change), self.assertRaisesRegex(BuildError, error):
                policy_guard.validate(manifest)
        self.payload(business_allow.NAME, domain=['pay.shop.test'])
        with self.assertRaisesRegex(BuildError, 'must contain exactly the user_rules.yaml suffixes'):
            policy_guard.validate(manifest)
        self.assertFalse((self.state / 'policy-check.json').exists())

    def test_count_guards_and_loss_of_privacy_member(self):
        manifest, _, _, _ = self.publication()
        with self.assertRaisesRegex(BuildError, 'pcdn: unexpected loss.*from 2 to 1'):
            policy_guard.validate(manifest, {'blocking': {'pcdn': {'domain_rules': 2}}})
        with self.assertRaisesRegex(BuildError, 'LAN: route count shrank'):
            policy_guard.validate(manifest, {'rules': [{'name': 'LAN', 'total': 2}]})
        # Both representations agree, but Privacy has silently lost a standalone tracker.
        (self.state / 'Privacy.txt').write_text('DOMAIN,other.test')
        self.payload('Privacy', domain=['other.test'])
        with self.assertRaisesRegex(BuildError, 'Privacy lost Trackers:'):
            policy_guard.validate(manifest)

    def test_regional_host_loss_and_dns_tampering_block_publication(self):
        manifest, _, _, _ = self.publication()
        self.payload('Apple CN', domain=['captive.apple.com'])
        with self.assertRaisesRegex(BuildError, 'Apple CN lost regional exception ocsp.apple.com'):
            policy_guard.validate(manifest)
        self.payload('Apple CN', domain=['captive.apple.com', 'ocsp.apple.com'])
        self.assertTrue(policy_guard.validate(manifest)['Ads'].matches('ad.test'))
        (self.root / 'DNS/DNS Hijacking.conf').write_bytes(b'')
        with self.assertRaisesRegex(BuildError, 'DNS policy contents changed: DNS Hijacking.conf'):
            policy_guard.validate(manifest)
