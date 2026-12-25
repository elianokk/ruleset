import json
import tempfile
import unittest
from pathlib import Path
from ipaddress import ip_network
from unittest.mock import patch

import policy_guard
import quality_report
from build import CLIENTS, ROOT, BuildError
from dns_policy import DNS_IPS, RESOLVER_ONLY, YANDEX_TLS, DOT
from quality_report import (classify_upstream, check_protection, example_order,
                            ip_intersections, ip_report, reviewed_routes)
from routing_quality import MAIN, overlaps, quarantine, risk


def fact(value, kind='exact', source='upstream'):
    return kind, value, {'source': source}


def brand_disposition():
    return {'source_tag': 'brand', 'source_commit': 'a' * 40,
            'source_url': 'https://example.test/brand', 'direct_line_ranges': ['1'],
            'disposition': 'generated-brand-bundle'}


class RoutingQualityTests(unittest.TestCase):
    def test_lookalike_clearance_is_bound_to_exact_host_origin_and_business(self):
        from routing_quality import verified_use
        for host, origin, target in [('apply.95559.com.cn', 'reviewed-service', 'Bank of Communications'),
                                     ('openapi.alipaydev.com', 'verified-service', 'Alipay')]:
            self.assertTrue(verified_use(target, 'exact', host, origin))
            self.assertFalse(verified_use(target, 'suffix', host, origin))
            self.assertFalse(verified_use(target, 'exact', host, 'other'))
            self.assertFalse(verified_use('Other', 'exact', host, origin))

    def audit_detail(self, coverage=None, *, evidence=(), disposition='generated-brand-bundle', tag='testgroup'):
        from geosite import KINDS
        source = {'source_tag': tag, 'source_repository': 'v2fly/domain-list-community',
                  'source_commit': 'e' * 40, 'source_url': 'https://example.test/data/testgroup',
                  'direct_line_ranges': ['1'], 'included_sources': ['testgroup'],
                  'resolved_kind_counts': {'domain': 1}, 'resolved_attribute_counts': {},
                  'disposition': disposition}
        upstream = {tag.upper(): {(KINDS.index('domain'), 'uncovered.example')}}
        geo = {'source': {'tag': 'test'}, 'v2fly_commit': 'e' * 40, 'comparisons': {}}
        quality = {'groups': {tag.upper(): coverage}} if coverage else {}
        with tempfile.TemporaryDirectory() as folder, patch.object(quality_report, 'STATE', Path(folder)):
            registry = Path(folder) / 'registry'
            registry.mkdir()
            (Path(folder) / 'brand-coverage.json').write_text('{}', encoding='utf-8')
            (registry / 'business-catalog.json').write_text('{}', encoding='utf-8')
            (registry / 'upstream-evidence.json').write_text(json.dumps({tag: evidence}), encoding='utf-8')
            row, = quality_report.audit_upstream_groups(upstream, geo, quality, [source])['groups']
        return row

    def test_upstream_excluded_region_is_not_a_mainland_label(self):
        for tag, expected in [('category-browser-!cn', 'international-named'), ('tld-!cn', 'international-named'),
                              ('category-browser-cn', 'mainland-named'), ('cn', 'mainland-named')]:
            with self.subTest(tag=tag):
                self.assertEqual(self.audit_detail(tag=tag)['region_scope'], expected)

    def test_same_name_ledger_records_narrower_hosts_without_promoting_the_suffix(self):
        upstream = {'BRAND': {(2, 'example.org')}}
        quality = classify_upstream({'BRAND': {(3, 'api.example.org')}}, upstream, [])
        ledger = quality_report.audit_upstream_groups(
            upstream, {'v2fly_commit': 'a' * 40}, quality, [brand_disposition()],
            {'rules': [{'name': 'Brand'}]})
        row, = ledger['groups']
        self.assertEqual(row['coverage'], {'status': 'narrower', 'covered': 0, 'total': 1})
        self.assertTrue(row['review_checks']['matching_scope_compared'])
        self.assertEqual(row['publication_action'], 'keep-current')

    def test_alias_ledger_uses_the_mapped_group_comparison(self):
        upstream = {'BRAND': {(2, 'example.org'), (3, 'api.example.net')}}
        geo = {'v2fly_commit': 'a' * 40, 'comparisons': {
            'LOCAL': {'upstream': 'BRAND', 'upstream_records': 2, 'upstream_only': 1}}}
        ledger = quality_report.audit_upstream_groups(upstream, geo, {}, [brand_disposition()])
        row, = ledger['groups']
        self.assertEqual(row['local_group'], 'LOCAL')
        self.assertEqual(row['coverage'], {'status': 'partial', 'covered': 1, 'total': 2})
        self.assertEqual(row['review_status'], 'incomplete')

    def test_partial_upstream_detail_is_held_until_coverage_is_reconciled(self):
        row = self.audit_detail({'status': 'partial', 'covered': 0, 'total': 1, 'routed': 0, 'blocker_only': 0})
        self.assertEqual(row['candidate_disposition'], 'published-detail')
        self.assertEqual(row['decision'], 'deferred-coverage-gap')
        self.assertEqual(row['review_status'], 'incomplete')
        self.assertEqual(row['publication_action'], 'hold')

    def test_full_matching_does_not_prove_official_use(self):
        coverage = {'status': 'full', 'covered': 1, 'total': 1, 'routed': 1, 'blocker_only': 0}
        row = self.audit_detail(coverage)
        self.assertEqual(row['decision'], 'published-detail')
        self.assertEqual(row['review_status'], 'incomplete')
        self.assertEqual(row['publication_action'], 'keep-current')
        reviewed = self.audit_detail(coverage, evidence=['https://brand.example/product'])
        self.assertEqual(reviewed['review_status'], 'complete')

    def test_expected_detail_without_coverage_cannot_pass_review(self):
        row = self.audit_detail()
        self.assertEqual(row['decision'], 'deferred-coverage-gap')
        self.assertEqual(row['review_status'], 'incomplete')
        self.assertEqual(row['publication_action'], 'hold')

    def test_upstream_review_rejects_dispositions_from_another_revision(self):
        source = brand_disposition()
        geo = {'v2fly_commit': 'b' * 40}
        with self.assertRaisesRegex(BuildError, 'brand'):
            quality_report.audit_upstream_groups({'BRAND': {(2, 'brand.example')}}, geo, {}, [source])

    def test_duplicate_source_tag_must_not_replace_a_previous_disposition(self):
        source = brand_disposition()
        other = dict(source, disposition='outside-configured-category-and-direct-scope')
        with self.assertRaisesRegex(BuildError, 'Duplicate.*brand'):
            quality_report.audit_upstream_groups({'BRAND': {(2, 'brand.example')}},
                                                 {'v2fly_commit': source['source_commit']}, {}, [source, other])

    def test_evidenced_coverage_gap_is_a_reviewed_hold(self):
        row = self.audit_detail({'status': 'partial', 'covered': 0, 'total': 1, 'routed': 0, 'blocker_only': 0},
                                evidence=['https://official.example'])
        self.assertEqual(row['decision'], 'deferred-coverage-gap')
        self.assertEqual(row['audit_status'], 'audited-hold')
        self.assertEqual(row['review_status'], 'complete')
        self.assertEqual(row['publication_action'], 'hold')

    def test_empty_evidence_url_cannot_complete_an_upstream_review(self):
        with self.assertRaisesRegex(BuildError, 'evidence.*testgroup'):
            self.audit_detail({'status': 'none'}, evidence=['https://'],
                              disposition='outside-configured-category-and-direct-scope')

    def test_official_evidence_can_complete_a_conservative_hold(self):
        row = self.audit_detail({'status': 'none', 'covered': 0, 'total': 1, 'routed': 0, 'blocker_only': 0},
                                evidence=['https://brand.example/official'],
                                disposition='outside-configured-category-and-direct-scope')
        self.assertEqual(row['decision'], 'audited-hold')
        self.assertEqual(row['audit_status'], 'audited-hold')
        self.assertEqual(row['review_status'], 'complete')
        self.assertEqual(row['publication_action'], 'hold')

    def test_policy_includes_follow_nested_categories_once_and_stop_at_brands(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(quality_report, 'STATE', Path(folder)):
            data = Path(folder) / 'cache/v2fly/data'
            data.mkdir(parents=True)
            (data / 'category-pt').write_text('include:category-test\n', encoding='utf-8')
            (data / 'category-test').write_text('include:category-pt\ninclude:test-brand @ads\n', encoding='utf-8')
            (data / 'test-brand').write_text('include:test-product\n', encoding='utf-8')
            tags = quality_report.policy_source_tags()
        self.assertIn('test-brand', tags)
        self.assertNotIn('test-product', tags)

    def test_included_policy_group_does_not_require_brand_evidence(self):
        from geosite import KINDS
        source = {'source_tag': 'included-policy', 'source_repository': 'v2fly/domain-list-community',
                  'source_commit': 'b' * 40, 'source_url': 'https://example.test/policy',
                  'direct_line_ranges': ['1'], 'included_sources': ['included-policy'],
                  'resolved_kind_counts': {'domain': 1}, 'resolved_attribute_counts': {},
                  'disposition': 'outside-configured-category-and-direct-scope'}
        upstream = {'INCLUDED-POLICY': {(KINDS.index('domain'), 'policy.example')}}
        geo = {'source': {'tag': 'test'}, 'v2fly_commit': 'b' * 40, 'comparisons': {}}
        quality = {'groups': {'INCLUDED-POLICY': {'status': 'none', 'covered': 0, 'total': 1,
                                                  'routed': 0, 'blocker_only': 0}}}
        with patch.object(quality_report, 'policy_source_tags', return_value={'included-policy'}), \
             patch.object(quality_report, '_catalog_evidence', return_value=({}, {})):
            row, = quality_report.audit_upstream_groups(upstream, geo, quality, [source])['groups']
        self.assertEqual(row['decision'], 'policy-or-category-scope')
        self.assertEqual(row['review_status'], 'complete')
        self.assertEqual(row['evidence_status'], 'not-required-for-scope')

    def test_parent_exact_is_not_a_suffix_or_a_partial_label(self):
        scopes = {'AI Intl': {('exact', 'example.test'), ('suffix', 'chat.example.test')},
                  'China-Native': {('exact', 'api.example.test'), ('exact', 'notchat.example.test'),
                                   ('exact', 'api.chat.example.test')}}
        self.assertEqual(list(overlaps(scopes)), [('AI Intl', 'China-Native',
                         ('suffix', 'chat.example.test'), ('exact', 'api.chat.example.test'))])

    def test_exact_anchor_does_not_hide_an_unreviewed_suffix_overlap(self):
        host = 'service.example'
        scopes = {'AI Intl': {('exact', host), ('suffix', host)},
                  'China-Native': {('suffix', host)}}
        approved = {('AI Intl', 'China-Native', host, '+.' + host): ('AI Intl', 'exact only')}
        with self.assertRaisesRegex(BuildError, 'Unreviewed published overlap'):
            reviewed_routes(scopes, ['AI Intl', 'China-Native'], approved)
        scopes['China-Native'] = {('exact', 'api.service.example')}
        self.assertEqual(list(overlaps(scopes)), [
            ('AI Intl', 'China-Native', ('suffix', host), ('exact', 'api.service.example'))])

    def test_approval_is_scoped_to_name_category_kind_and_known_brand(self):
        host = 'faceboook.example'
        decision = {'action': 'approve', 'kind': 'domain', 'id': 'case', 'value': host,
                    'match': 'exact', 'category': 'Social Intl', 'name': 'Facebook'}
        facts = {n: [fact(host)] for n in ['Facebook', 'Social Intl', 'VoIP', 'Apple']}
        facts['Facebook'].append(fact(host, 'suffix'))
        facts['Meta'] = [('exact', host, {'source': 'manual-review', 'decision_id': 'case'})]
        facts['Apple'] = facts['Meta'][:]
        held = quarantine(facts, {}, [decision], [{'name': 'Meta', 'products': ['Facebook']}])
        self.assertEqual({(n, rule) for n, rule, *_ in held},
                         {('VoIP', host), ('Apple', host), ('Facebook', '+.' + host)})
        self.assertEqual(facts['Facebook'], [fact(host)])
        self.assertTrue(facts['Meta'])

    def test_new_broad_claim_cannot_erase_existing_domain_or_inherited_scope(self):
        host = 'faceboook.example'
        before = {'Meta.canonical.txt': {('suffix', host)}, 'Facebook.canonical.txt': {('exact', host)}}
        facts = {'Meta': [fact(host, 'suffix')], 'Facebook': [fact(host), fact(host, 'suffix')],
                 'Social Intl': [fact(host, 'suffix')]}
        held = quarantine(facts, before, [])
        self.assertEqual([h[0] for h in held], ['Facebook', 'Social Intl'])
        self.assertEqual(facts['Facebook'], [fact(host)])
        self.assertTrue(facts['Meta'])
        self.assertIsNone(risk('facebook.example'))
        self.assertTrue(risk('support-facebook.example'))
        self.assertTrue(risk('workplace.com'))

    def test_overlapping_subscriptions_retain_each_independently_qualified_match(self):
        host = 'api.example.test'
        facts = {'Baidu Wenxin': [fact(host)], 'Example Brand': [fact(host)],
                 'Other': [fact(host, source='independent')], 'China-Native': [fact('example.test', 'suffix')]}
        before = {'China-Native.canonical.txt': {('suffix', 'example.test')}}
        held = quarantine(facts, before, [])
        self.assertEqual(held, [])
        self.assertEqual(facts['Baidu Wenxin'], [fact(host)])
        self.assertEqual(facts['Example Brand'], [fact(host)])
        self.assertEqual(facts['China-Native'], [fact('example.test', 'suffix')])
        self.assertEqual(facts['Other'], [fact(host, source='independent')])

    def test_output_alias_and_compaction_keep_overlapping_subscription_matches(self):
        facts = {'Media Intl': [fact('example.test', 'suffix'), fact('api.example.test')],
                 'News Intl': [fact('example.test', 'suffix')]}
        self.assertFalse(quarantine(facts, {}, []))

    def test_wrong_example_order_or_new_match_stops_publication(self):
        scopes = {'AI Intl': {('exact', 'api.example.test')}, 'China-Native': {('suffix', 'example.test')}}
        scopes['China'] = scopes['China-Native']
        allowed = {('AI Intl', 'China-Native', 'api.example.test', '+.example.test'): ('AI Intl', 'review')}
        self.assertEqual(len(reviewed_routes(scopes, ['AI Intl', 'China'], allowed)), 1)
        with self.assertRaisesRegex(BuildError, 'expected AI Intl'):
            reviewed_routes(scopes, ['China', 'AI Intl'], allowed)
        with self.assertRaisesRegex(BuildError, 'Unreviewed published overlap'):
            reviewed_routes(scopes, ['AI Intl', 'China'], {})

    def test_commented_subscription_does_not_determine_precedence(self):
        text = (ROOT / 'Quantumult-X/订阅示例.conf').read_text('utf-8')
        order = example_order(text)
        self.assertNotIn('Business Allow', order)
        self.assertTrue(set(MAIN) <= set(order))
        self.assertLess(order.index('Media Intl'), order.index('News-Intl'))
        with self.assertRaisesRegex(BuildError, 'active subscriptions'):
            example_order('\n'.join(line for line in text.splitlines() if '/China.list,' not in line))

    def test_same_example_order_with_wrong_action_is_not_safe(self):
        text = (ROOT / 'Quantumult-X/订阅示例.conf').read_text('utf-8')
        for name, original, wrong in [('AI Intl', 'proxy', 'direct'), ('Ads', 'reject', 'direct'),
                                      ('Foreign Direct', 'direct', 'proxy')]:
            with self.subTest(name=name), self.assertRaisesRegex(BuildError, 'must use'):
                example_order(text.replace(f'tag={name}, force-policy={original}', f'tag={name}, force-policy={wrong}'))

    def test_normal_traffic_checks_regex_and_keyword_not_just_domains(self):
        for rule in [(1, r'^account\.apple\.com$'), (0, 'account.apple'), (2, 'apple.com')]:
            scopes = {'DNS CN': set(), 'Ads': {('suffix', rule[1])} if rule[0] == 2 else set()}
            with patch('quality_report.NAMES', ['Ads']), self.assertRaisesRegex(BuildError, 'normal traffic'):
                check_protection(scopes, {'ADS': {rule}}, [])

    def test_ipv4_and_ipv6_containment_and_internal_duplicates(self):
        raw = {'A': ['192.0.2.0/24', '192.0.2.0/25', '2001:db8::/32'],
               'B': ['192.0.2.8/32', '2001:db8:2::/48'], 'C': ['192.0.3.0/24']}
        pairs = ip_intersections({n: list(map(ip_network, ips)) for n, ips in raw.items()})
        self.assertEqual(list(pairs), [('A', 'B')])
        self.assertEqual(list(map(str, pairs['A', 'B'])), raw['B'])
        with self.assertRaisesRegex(BuildError, 'IP overlap'):
            ip_report({'AI Intl': {('ip', '2001:db8::/32')}, 'China-Native': {('ip', '2001:db8::1/128')}})

    def test_generated_brand_region_chain_allows_declared_multi_hit_only(self):
        build = {'rules': [
            {'name': 'WeChat', 'canonical_name': 'WeChat', 'categories': ['China-Native']},
            {'name': 'Tencent', 'canonical_name': 'Tencent', 'categories': ['China-Native']},
            {'name': 'China-Native', 'canonical_name': 'China-Native',
             'categories': ['China-Native', 'Domestic aggregate']},
            {'name': 'China', 'canonical_name': 'China',
             'categories': ['China', 'China-Native', 'Domestic aggregate', 'Foreign Direct']},
        ]}
        edges = quality_report.generated_ip_inheritance(build)
        self.assertTrue({('WeChat', 'Tencent'), ('WeChat', 'China-Native'),
                         ('WeChat', 'China'), ('Tencent', 'China-Native'),
                         ('Tencent', 'China')} <= set(edges))
        shared = ('ip', '203.0.113.7/32')
        report = ip_report({name: {shared} for name in ('WeChat', 'Tencent', 'China-Native', 'China')}, build)
        self.assertEqual(len(report['intersections']), 6)
        with self.assertRaisesRegex(BuildError, 'Unreviewed IP overlap'):
            ip_report({'WeChat': {shared}, 'Unrelated': {shared}}, build)

    def dns_build(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(policy_guard, 'ROOT', root))
        for client in CLIENTS:
            (root / client).mkdir()
        reports = json.loads((ROOT / '.ruleset/dns-policy-report.json').read_bytes())
        return {'rules': [], 'dns_policy': reports}

    def test_publication_inventory_requires_a_digest_for_every_dns_file(self):
        build = self.dns_build()
        policy_guard.inventory(build)
        del build['dns_policy']['Apple DNS CN']['sha256']['Apple DNS CN.txt']
        with self.assertRaisesRegex(BuildError, 'Apple DNS CN'):
            policy_guard.inventory(build)

    def test_publication_inventory_rejects_dns_file_and_digest_removed_together(self):
        build = self.dns_build()
        for name, report in build['dns_policy'].items():
            for filename in report['files']:
                files = report['files'].copy()
                hashes = report['sha256'].copy()
                files.remove(filename)
                del hashes[filename]
                with self.subTest(omitted=filename), patch.dict(report, files=files, sha256=hashes):
                    with self.assertRaisesRegex(BuildError, name):
                        policy_guard.inventory(build)

    def test_publication_inventory_rejects_a_missing_dns_policy(self):
        build = self.dns_build()
        del build['dns_policy']['DNS Hijacking']
        with self.assertRaisesRegex(BuildError, 'DNS Hijacking'):
            policy_guard.inventory(build)

    def test_publication_inventory_rejects_duplicate_dns_filenames(self):
        build = self.dns_build()
        build['dns_policy']['Google DNS CN']['files'].append('Google DNS CN.srs')
        with self.assertRaisesRegex(BuildError, 'Google DNS CN'):
            policy_guard.inventory(build)

    def test_dns_inventory_requires_a_file_list_and_a_digest_map(self):
        build = self.dns_build()
        report = build['dns_policy']['Apple DNS CN']
        for field, invalid in [('sha256', report['files']), ('files', report['sha256']), ('files', [None])]:
            with self.subTest(field=field, invalid_type=type(invalid).__name__), patch.dict(report, {field: invalid}):
                with self.assertRaisesRegex(BuildError, 'Apple DNS CN'):
                    policy_guard.inventory(build)

    def test_plain_resolver_address_is_not_an_encrypted_endpoint(self):
        self.assertTrue(YANDEX_TLS <= DOT)
        self.assertTrue(set(RESOLVER_ONLY) <= set(DNS_IPS['DNS Intl']))
        for protocol in ('DoH', 'DoT'):
            self.assertFalse(set(RESOLVER_ONLY).intersection(DNS_IPS[protocol]))
            self.assertTrue({'77.88.8.8/32', '77.88.8.7/32', '77.88.8.88/32'} <= set(DNS_IPS[protocol]))

    def test_missing_group_name_does_not_imply_missing_rules(self):
        base = {'LOCAL': {(2, 'domain.test'), (3, 'exact.test')}}
        upstream = {'A': {(3, 'api.domain.test')}, 'B': {(3, 'exact.test'), (2, 'exact.test')},
                    'C': {(0, 'domain.test')}, 'D': set()}
        result = classify_upstream(base, upstream, list(upstream))
        self.assertEqual(result['counts'], {'full': 1, 'partial': 1, 'none': 1, 'empty': 1})

    def test_gap_reasons_do_not_double_count_business_or_managed_hosts(self):
        business, managed = (2, 'pay.example'), (3, 'direct.example')
        base = {'A': set(), 'ADS': {business, managed}, 'BUSINESS-ALLOW': {business},
                'CHINA': {managed}, 'PRIVACY': {(2, 'metrics.example')}}
        remote = {'A': {business, managed, (3, 'api.metrics.example'), (1, 'pay.example')}}
        result = classify_upstream(base, remote, [], managed={'direct.example'})
        self.assertEqual(result['gap_counts'], {'business': 1, 'managed': 1, 'blocked': 1, 'pattern': 1})
        self.assertNotIn('direct.example', str(result['gaps']))
        self.assertEqual(result['same_name']['A']['covered'], 0)

    def test_gap_distinguishes_exact_other_coverage_and_shared_tenants(self):
        local = {'A': {(3, 'api.one.test')}, 'B': {(3, 'other.test'), (2, 'region.test')},
                 'CHINA': {(2, 'region.test')}}
        remote = {'A': {(2, 'one.test'), (2, 'other.test'), (3, 'other.test'), (2, 'sc.com'),
                        (2, 'workers.dev'), (3, 'main.region.test'), (2, 'notone.test')}}
        self.assertEqual(classify_upstream(local, remote, [])['gap_counts'], {
            'narrower': 1, 'limited_elsewhere': 1, 'other': 1, 'shared_region': 1,
            'tenant': 1, 'regional': 1, 'open': 1})
        for root in ('pages.dev', 'r2.dev', 'bitbucket.io', 'workers.dev', 'trycloudflare.com'):
            with self.assertRaisesRegex(BuildError, 'unreviewed'):
                quality_report.check_shared({'Other': {('suffix', root)}})

    def test_retirements_and_brand_decisions_stay_in_their_group_and_kind(self):
        remote = {n: {(2, 'workplace.com'), (2, 'mini.test'), (3, 'mini.test')}
                  for n in ('FACEBOOK', 'MINI', 'BMW', 'OTHER')}
        reviews = {('BMW', 'mini', 'domain', 'mini.test', ()): ({'decision': 'deferred'}, [])}
        result = classify_upstream(dict.fromkeys(remote, set()), remote, [], reviews=reviews)
        self.assertEqual(result['gap_counts'], {'retired': 1, 'deferred': 2, 'open': 9})
        self.assertEqual(result['gaps']['MINI']['deferred'], ['suffix:mini.test'])

    def test_new_lookalikes_held_without_reclassifying_existing_hosts(self):
        for value in ('lnstagram-help.test', 'wwwfacebook.test', 'paypal-security.test',
                      'instagramtakiphilesi.test', 'igoogle.com'):
            previous = {'Facebook.canonical.txt': {('suffix', value)}}
            facts = {'Facebook': [fact(value, 'suffix')], 'Meta': [fact(value, 'suffix')]}
            held = quarantine(facts, previous, [])
            self.assertEqual(len(held), 1)
            self.assertEqual(held[0][0], 'Meta')
            self.assertTrue(facts['Facebook'])
        for value in ('www.facebook.com', 'static.cdninstagram.com', 'api-m.paypal.com', 'security.example'):
            self.assertIsNone(risk(value))

    def test_payment_sandbox_and_production_cannot_be_widened(self):
        endpoints = {('exact', 'payments.' + env + 'braintree-api.com') for env in ('', 'sandbox.')}
        scopes = {name: set(endpoints) for name in ('Braintree', 'PayPal', 'Payments Intl')}
        scopes.update({'Banks': set(), 'PayPal CN': set(), 'Facebook': set(),
                       'Ads': {('suffix', 'facebookads.com')}})
        for name in ('Privacy', 'Telemetry'):
            scopes[name] = {('suffix', 'paypalbeacon.com')}
        for name in ('Business Allow', 'Instagram', 'Meta', 'Social Intl'):
            scopes[name] = {('suffix', 'graph.instagram.com')}
        quality_report.check_payment_and_social(scopes)
        for name, value in [('Banks', 'sc.com'), ('PayPal', 'braintree-api.com'),
                            ('Braintree', 'payments.sandbox.braintree-api.com'), ('Facebook', 'facebookads.com'),
                            ('Payments Intl', 'paypalbeacon.com')]:
            with self.subTest(name=name), self.assertRaises(BuildError):
                quality_report.check_payment_and_social({**scopes, name: scopes[name] | {('suffix', value)}})

    def test_verification_rejects_stale_report_without_repairing_it(self):
        audit_result = {'_upstream_review_registry': {'schema_version': 1, 'groups': []}}
        with tempfile.TemporaryDirectory() as folder, patch.object(quality_report, 'audit', side_effect=lambda *args, **kwargs: dict(audit_result)), \
                patch.object(quality_report, 'markdown', return_value=b'expected'), \
                patch.object(quality_report, 'PAGE', Path(folder) / 'page.md'), \
                patch.object(quality_report, 'REPORT', Path(folder) / 'report.json'), \
                patch.object(quality_report, 'UPSTREAM_REVIEW', Path(folder) / 'upstream-review.json'):
            quality_report.publish({}, {}, {}, {}, verify=False)
            quality_report.publish({}, {}, {}, {}, verify=True)
            for target in (quality_report.PAGE, quality_report.REPORT, quality_report.UPSTREAM_REVIEW):
                with self.subTest(path=target):
                    before = target.read_bytes()
                    target.write_bytes(b'stale')
                    with self.assertRaisesRegex(BuildError, 'out of date'):
                        quality_report.publish({}, {}, {}, {}, verify=True)
                    self.assertEqual(target.read_bytes(), b'stale')
                    target.write_bytes(before)

class OwnershipChecks(unittest.TestCase):
    def test_review_uses_origin_match_and_subscription_even_for_existing_rules(self):
        host = 'telegra.ph'
        facts = {'Telegram': [fact(host, 'suffix', 'telegram'), fact(host, 'suffix', 'unexpected')],
                 'Other': [fact(host, 'suffix', 'telegram')], 'Social Intl': [fact(host, 'exact', 'telegram')]}
        previous = {'Telegram.canonical.txt': {('suffix', host)}}
        held = quarantine(facts, previous, [])
        self.assertEqual({(n, src) for n, _, _, src in held},
                         {('Telegram', 'unexpected'), ('Other', 'telegram'), ('Social Intl', 'telegram')})
        self.assertEqual(facts['Telegram'], [fact(host, 'suffix', 'telegram')])
        scope = {'Telegram': {('suffix', host)}}
        self.assertEqual(quality_report.candidates(scope, facts), [])
        self.assertEqual(quality_report.candidates(scope, {})[0]['host'], host)

    def test_brand_name_hints_do_not_block_unrelated_cloud_services(self):
        for host in ('appleid-iclou.com', 'ids-apple.com', 'paypal-activate.info', 'paypal-signin.com',
                     'paypalservice.com', 'facebooksafety.com', 'accessfacebookfromschool.com',
                     'fbsupport-covid.net', 'icloudsecure.net', 'icloudo.com'):
            self.assertTrue(risk(host), host)
        for host in ('qcloud.com', 'ucloud.cn', 'dcloud.io', 'icloud.apple.com', 'appleid.apple.com'):
            self.assertIsNone(risk(host), host)

    def test_platform_wide_suffix_and_child_before_blocker_fail(self):
        for root in ('zendesk.com', 'vercel.app', 'intuit'):
            with self.assertRaisesRegex(BuildError, 'unreviewed'):
                quality_report.check_shared({'Other': {('suffix', root)}})
        host = 'metrics.icloud.com'
        scopes = {n: {('exact', host)} for n in ('Ads', 'Trackers', 'Privacy')}
        scopes['iCloud'] = {('suffix', 'icloud.com')}
        with patch.dict(quality_report.BLOCKED_CHILDREN, {host: ('iCloud', 'Ads', 'Trackers')}, clear=True):
            quality_report.check_blocked_children(scopes, ['Ads', 'Privacy', 'iCloud'])
            with self.assertRaisesRegex(BuildError, host):
                quality_report.check_blocked_children(scopes, ['iCloud', 'Ads', 'Privacy'])
            scopes['Trackers'].clear()
            with self.assertRaisesRegex(BuildError, host):
                quality_report.check_blocked_children(scopes, ['Ads', 'Privacy', 'iCloud'])

    def test_ip_parent_cannot_leak_shared_logins_through_broader_network(self):
        chat, shared = ('ip', '121.53.91.22/32'), ('ip', '121.53.91.15/32')
        scopes = {'KakaoTalk': {chat}, 'Kakao': {chat, shared}, 'Social Intl': {chat}}
        self.assertEqual(len(ip_report(scopes)['intersections']), 3)
        scopes['Social Intl'].add(('ip', '121.53.91.0/24'))
        with self.assertRaisesRegex(BuildError, 'Kakao IP overlap'):
            ip_report(scopes)

    def test_api_table_rejects_incomplete_changed_or_widened_destinations(self):
        from ip_rules import KAKAO_API_HOSTS, kakao_destinations
        rows = []
        for i, subdomain in enumerate(sorted(KAKAO_API_HOSTS), 1):
            purpose = 'Kakao Talk universal link service' if subdomain == 'talk-apps' else 'API'
            rows.append(f'<tr><td>{purpose}</td><td>https://{subdomain}.kakao.com</td>'
                        f'<td><code>121.53.90.{i}</code><br><code>211.183.211.{i}</code></td></tr>')
        page = ('<a id="outbound-ip"></a><table>' + ''.join(rows) + '</table>'
                '<a id="inbound-ip"></a><table><tr><td>211.231.103.0/24</td></tr></table>')
        result = kakao_destinations(page)
        self.assertEqual(len(result['Kakao']), 14)
        self.assertEqual(len(result['KakaoTalk']), 2)
        self.assertNotIn('211.231.103.0/24', result['Kakao'])
        for old, new in [(rows[0], ''), (rows[0], rows[0] * 2), ('121.53.90.1', '121.53.90.0/24'),
                         ('Kakao Talk universal link', 'Account login'), ('121.53.90.1', '127.0.0.1'),
                         ('121.53.90.7', '121.53.90.1'), ('outbound-ip', 'retired')]:
            with self.subTest(change=new), self.assertRaises(BuildError):
                kakao_destinations(page.replace(old, new))


class ProductScopeTests(unittest.TestCase):
    def setUp(self):
        self.scopes = {'Apple': {('suffix', 'alias.test')}, 'iCloud': set(), 'Apple Account': set()}
        self.moves = {'iCloud': {'moves': {'+.alias.test': 'Apple'}}, 'Apple Account': {'moves': {}}}

    def test_retained_root_needs_full_parent_scope_even_after_migration(self):
        result = quality_report.apple_product_review(self.scopes, self.moves, set())
        self.assertEqual(result['iCloud'], ['alias.test'])
        for scope in (set(), {('exact', 'alias.test')}, {('suffix', 'test')}):
            with self.subTest(scope=scope), self.assertRaisesRegex(BuildError, 'lost migrated'):
                quality_report.apple_product_review({**self.scopes, 'Apple': scope}, self.moves, set())

    def test_managed_alias_skips_review_but_product_drift_still_fails(self):
        managed = {'alias.test'}
        self.assertFalse(quality_report.apple_product_review(self.scopes, self.moves, managed)['iCloud'])
        for service in ('iCloud', 'Apple Account'):
            for rule in [('suffix', 'alias.test'), ('exact', 'api.alias.test'), ('suffix', 'test')]:
                with self.subTest(service=service, rule=rule), self.assertRaisesRegex(BuildError, 'returned'):
                    quality_report.apple_product_review({**self.scopes, service: {rule}}, self.moves, managed)

    def test_matching_group_name_compares_only_its_own_rules(self):
        remote = {'A': {(2, 'foo.test')}, 'B': {(2, 'foo.test')}, 'C': {(3, 'bar.foo.test')},
                  'D': {(2, 'foo.test')}, 'E': {(2, 'foo.test')}, 'F': set()}
        local = {'A': {(3, 'a.foo.test')}, 'B': {(3, 'nofoo.test')}, 'C': {(2, 'foo.test')},
                 'D': {(3, 'foo.test')}, 'E': {(0, 'foo.test')}, 'F': set()}
        result = classify_upstream(local, remote, [])
        self.assertEqual(result['same_name_counts'], {'narrower': 2, 'none': 2, 'full': 1, 'empty': 1})
        self.assertEqual(result['same_name']['A'], {'status': 'narrower', 'covered': 0, 'total': 1})
        self.assertEqual(result['same_name']['B']['status'], 'none')
        self.assertEqual(result['same_name']['C']['status'], 'full')

    def test_workplace_retirement_only_removes_original_suffix(self):
        from service_policy import retire_services
        original = fact('workplace.com', 'suffix', 'facebook')
        other = [fact('workplace.com', 'suffix', 'manual-review'), fact('workplace.com', 'exact', 'facebook'),
                 fact('workplaceusecases.com', 'suffix', 'facebook')]
        rules = {n: [original, *other] for n in ('Facebook', 'Meta', 'Social Intl', 'Other')}
        retire_services(rules)
        self.assertEqual(rules.pop('Other'), [original, *other])
        for name, rows in rules.items():
            self.assertEqual(rows, other, name)

    def test_securities_domain_is_bound_to_source_match_and_route(self):
        host = 'csco.com.cn'
        facts = {n: [fact(host, 'suffix', 'category-securities-cn')] for n in ('China', 'China-Native', 'Cisco')}
        facts['China'].append(fact(host, 'exact', 'category-securities-cn'))
        facts['China-Native'].append(fact(host, 'suffix', 'other'))
        held = quarantine(facts, {}, [])
        self.assertEqual(len(held), 3)
        self.assertFalse(facts['Cisco'])
        for name in ('China', 'China-Native'):
            self.assertEqual(facts[name], [fact(host, 'suffix', 'category-securities-cn')])


class RegistrationAndEndpointTests(unittest.TestCase):
    def test_registration_never_approves_a_new_alias_or_overrides_fastoo(self):
        host = 'facebok.com'
        records = {host: ('facebook', 'Meta Platforms, Inc.')}
        names = ('Facebook', 'Meta', 'Social Intl')
        facts = {n: [fact(host, 'suffix', 'facebook')] for n in names}
        scopes = {n: {('suffix', host)} for n in names}
        review, = quality_report.candidates(scopes, facts, registrations=records)
        self.assertEqual(review['registrant'], 'Meta Platforms, Inc.')
        self.assertTrue(review['reason'])
        self.assertFalse(quality_report.candidates(scopes, facts, managed={host}, registrations=records))
        self.assertEqual(len(quarantine(facts, {}, [])), len(names))

    def test_registration_cannot_follow_a_source_match_or_destination_change(self):
        host = 'instagrm.com'
        names = ('Instagram', 'Meta', 'Social Intl')
        records = {host: ('instagram', 'Instagram, LLC')}
        for kind, source, destination in [('exact', 'instagram', names), ('suffix', 'facebook', names),
                                          ('suffix', 'instagram', names[:2])]:
            scopes = {n: {(kind, host)} for n in destination}
            facts = {n: [fact(host, kind, source)] for n in names}
            review, = quality_report.candidates(scopes, facts, registrations=records)
            self.assertNotIn('registrant', review)
            self.assertTrue(review['registration_scope_changed'])

    def test_registrant_conflicts_are_not_silently_overwritten(self):
        group = dict(source='facebook', organization='Meta Platforms, Inc.', hosts=['facebok.com'])
        for groups in [[group, group], [dict(group, organization='Instagram, LLC')]]:
            with self.assertRaises(BuildError):
                quality_report.registration_snapshot(dict(date='2026-12-15', groups=groups))

    def test_an_exact_service_cannot_expand_to_itself_or_a_parent_suffix(self):
        from service_policy import check_endpoint_scope
        host = 'login.tailscale.com'
        for root in ('tailscale.com', host):
            with self.assertRaisesRegex(ValueError, 'widened'):
                check_endpoint_scope({('exact', host), ('suffix', root)}, 'Tailscale', 'exact', host,
                                     exact_only=True)
        check_endpoint_scope({('exact', host)}, 'Tailscale', 'exact', host, exact_only=True)
        for root in ('ts.net', 'cern', 'panasonic', 'softbank'):
            with self.assertRaisesRegex(BuildError, 'unreviewed'):
                quality_report.check_shared({'Other': {('suffix', root)}})

    def test_unmapped_narrow_evidence_is_not_full_or_unrelated_coverage(self):
        remote = {'ONE': {(2, 'test.site')}, 'TWO': {(2, 'nottest.site')}, 'THREE': {(3, 'test.site')}}
        result = classify_upstream({'OTHER': {(3, 'sub.test.site')}}, remote, remote)
        self.assertEqual(result['groups']['ONE']['status'], 'narrower')
        self.assertEqual(result['groups']['ONE']['covered'], 0)
        self.assertEqual(result['counts'], {'narrower': 1, 'none': 2})

    def test_a_blocked_pixel_does_not_imply_any_service_route(self):
        upstream = {'SITE': {(2, 'example.test')}}
        base = {'ADS': {(3, 'pixel.example.test')}}
        policy = classify_upstream(base, upstream, upstream)['groups']['SITE']
        self.assertEqual((policy['status'], policy['routed']), ('policy_only', 0))
        base['SITE-APP'] = {(3, 'login.example.test')}
        row = classify_upstream(base, upstream, upstream)['groups']['SITE']
        self.assertEqual((row['status'], row['routed']), ('narrower', 0))
