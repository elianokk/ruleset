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
            'source_repository': 'v2fly/domain-list-community',
            'source_url': 'https://example.test/brand', 'direct_line_ranges': ['1'],
            'resolved_kind_counts': {'domain': 1}, 'resolved_attribute_counts': {},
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

    def audit_state(self, *, catalog=None, evidence=None, candidates=()):
        state = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(quality_report, 'STATE', state))
        registry = state / 'registry'
        registry.mkdir()
        (state / 'brand-coverage.json').write_text(json.dumps({'brand_candidates': candidates}), encoding='utf-8')
        (registry / 'business-catalog.json').write_text(json.dumps(catalog or {}), encoding='utf-8')
        if evidence is not None:
            (registry / 'upstream-evidence.json').write_text(json.dumps(evidence), encoding='utf-8')
        return state

    def audit_detail(self, coverage=None, *, evidence=(), disposition='generated-brand-bundle', tag='testgroup',
                     hosts=('uncovered.example',)):
        from geosite import KINDS
        source = {'source_tag': tag, 'source_repository': 'v2fly/domain-list-community',
                  'source_commit': 'e' * 40, 'source_url': 'https://example.test/data/testgroup',
                  'direct_line_ranges': ['1'], 'included_sources': ['testgroup'],
                  'resolved_kind_counts': {'domain': len(hosts)}, 'resolved_attribute_counts': {},
                  'disposition': disposition}
        upstream = {tag.upper(): {(KINDS.index('domain'), host) for host in hosts}}
        geo = {'source': {'tag': 'test'}, 'v2fly_commit': 'e' * 40, 'comparisons': {}}
        quality = {'groups': {tag.upper(): coverage}} if coverage else {}
        self.audit_state(evidence={tag: evidence})
        row, = quality_report.audit_upstream_groups(upstream, geo, quality, [source])['groups']
        return row

    def test_upstream_excluded_region_is_not_a_mainland_label(self):
        for tag, expected in [('category-browser-!cn', 'international-named'), ('tld-!cn', 'international-named'),
                              ('category-browser-cn', 'mainland-named'), ('cn', 'mainland-named')]:
            with self.subTest(tag=tag):
                self.assertEqual(self.audit_detail(tag=tag)['region_scope'], expected)

    def test_review_requires_source_metadata_but_accepts_explicitly_empty_attributes(self):
        self.audit_state(evidence={'brand': ['https://brand.example/official']})
        upstream = {'BRAND': {(2, 'brand.example')}}
        geo = {'v2fly_commit': 'a' * 40}
        quality = classify_upstream(upstream, upstream, [])
        source = brand_disposition()
        row, = quality_report.audit_upstream_groups(upstream, geo, quality, [source])['groups']
        self.assertEqual(row['review_status'], 'complete')
        self.assertEqual(row['original_attributes'], {})
        for field in ('source_repository', 'resolved_kind_counts', 'resolved_attribute_counts'):
            with self.subTest(field=field):
                incomplete = source.copy()
                del incomplete[field]
                ledger = quality_report.audit_upstream_groups(upstream, geo, quality, [incomplete])
                self.assertEqual(ledger['groups'][0]['review_status'], 'incomplete')
                self.assertEqual(ledger['summary']['groups_reviewed'], 0)

    def test_same_name_ledger_records_narrower_hosts_without_promoting_the_suffix(self):
        self.audit_state()
        upstream = {'BRAND': {(2, 'example.org')}}
        quality = classify_upstream({'BRAND': {(3, 'api.example.org')}}, upstream, [])
        ledger = quality_report.audit_upstream_groups(
            upstream, {'v2fly_commit': 'a' * 40}, quality, [brand_disposition()],
            {'rules': [{'name': 'Brand'}]})
        row, = ledger['groups']
        self.assertEqual(row['coverage'], {'status': 'narrower', 'covered': 0, 'total': 1})
        self.assertTrue(row['review_checks']['matching_scope_compared'])
        self.assertEqual(row['publication_action'], 'keep-current')

    def test_audit_rejects_inconsistent_coverage_before_accepting_full_review(self):
        self.audit_state(evidence={'brand': ['https://brand.example/official']})
        upstream = {'BRAND': {(2, 'brand.example')}}
        geo = {'v2fly_commit': 'a' * 40}
        for section in ('groups', 'same_name'):
            for label, covered, total in [('full', 0, 1), ('partial', 0, 1), ('none', 1, 1),
                                          ('full', 2, 2), ('full', True, 1), ('none', 0, 1.0),
                                          ('narrower', 1, 1), ('empty', 0, 1), ('partial', -1, 1)]:
                status = {'status': label, 'covered': covered, 'total': total}
                with self.subTest(section=section, status=status), self.assertRaisesRegex(BuildError, 'BRAND'):
                    quality_report.audit_upstream_groups(upstream, geo, {section: {'BRAND': status}},
                                                         [brand_disposition()])

    def test_alias_ledger_rejects_non_integer_or_impossible_counts(self):
        self.audit_state()
        upstream = {'BRAND': {(2, 'example.org')}}
        for total, missing in [(True, 0), (1.0, 0), (2, 0), (1, False), (1, -1), (1, 2), (1, None)]:
            comparison = {'upstream': 'BRAND', 'upstream_records': total, 'upstream_only': missing}
            geo = {'v2fly_commit': 'a' * 40, 'comparisons': {'LOCAL': comparison}}
            with self.subTest(total=total, missing=missing), self.assertRaisesRegex(
                    BuildError, 'Invalid GeoSite comparison for LOCAL and BRAND'):
                quality_report.audit_upstream_groups(upstream, geo, {}, [brand_disposition()])

    def test_conflicting_coverage_sources_cannot_overwrite_each_other(self):
        self.audit_state()
        upstream = {'BRAND': {(2, 'example.org')}}
        quality = classify_upstream(upstream, upstream, [])
        quality['groups']['BRAND'] = {'status': 'none', 'covered': 0, 'total': 1}
        geo = {'v2fly_commit': 'a' * 40}
        with self.assertRaisesRegex(BuildError, 'BRAND'):
            quality_report.audit_upstream_groups(upstream, geo, quality, [brand_disposition()])
        geo['comparisons'] = {
            'FIRST': {'upstream': 'BRAND', 'upstream_records': 1, 'upstream_only': 1},
            'SECOND': {'upstream': 'BRAND', 'upstream_records': 1, 'upstream_only': 0},
        }
        with self.assertRaisesRegex(BuildError, 'BRAND'):
            quality_report.audit_upstream_groups(upstream, geo, {}, [brand_disposition()])

    def test_direct_coverage_cannot_mask_conflicting_geosite_counts(self):
        self.audit_state()
        upstream = {'BRAND': {(2, 'example.org')}}
        quality = classify_upstream(upstream, upstream, [])
        for local in ('BRAND', 'LOCAL'):
            comparison = {'upstream': 'BRAND', 'upstream_records': 1, 'upstream_only': 0}
            geo = {'v2fly_commit': 'a' * 40, 'comparisons': {local: comparison}}
            row, = quality_report.audit_upstream_groups(upstream, geo, quality, [brand_disposition()])['groups']
            self.assertEqual(row['coverage'], {'status': 'full', 'covered': 1, 'total': 1})
            for missing in (1, False):
                comparison['upstream_only'] = missing
                with self.subTest(local=local, missing=missing), self.assertRaisesRegex(BuildError, 'GeoSite.*BRAND'):
                    quality_report.audit_upstream_groups(upstream, geo, quality, [brand_disposition()])

    def test_alias_ledger_uses_the_mapped_group_comparison(self):
        self.audit_state()
        upstream = {'BRAND': {(2, 'example.org'), (3, 'api.example.net')}}
        geo = {'v2fly_commit': 'a' * 40, 'comparisons': {
            'LOCAL': {'upstream': 'BRAND', 'upstream_records': 2, 'upstream_only': 1}}}
        ledger = quality_report.audit_upstream_groups(upstream, geo, {}, [brand_disposition()])
        row, = ledger['groups']
        self.assertEqual(row['local_group'], 'LOCAL')
        self.assertEqual(row['coverage'], {'status': 'partial', 'covered': 1, 'total': 2})
        self.assertEqual(row['review_status'], 'incomplete')

    def test_missing_source_and_missing_official_evidence_require_different_follow_up(self):
        self.audit_state(candidates=['candidate'])
        upstream = {name: {(2, 'example.org')} for name in ('UNKNOWN', 'CANDIDATE', 'OUTSIDE')}
        upstream['GAP'] = {(2, 'uncovered.example')}
        sources = [dict(brand_disposition(), source_tag=tag, disposition='outside-configured-category-and-direct-scope')
                   for tag in ('candidate', 'gap', 'outside')]
        quality = classify_upstream({'OTHER': {(2, 'example.org')}}, upstream, upstream)
        ledger = quality_report.audit_upstream_groups(upstream, {'v2fly_commit': 'a' * 40}, quality, sources)
        candidate, gap, outside, unknown = ledger['groups']
        for row in (candidate, gap):
            self.assertEqual(row['decision'], 'deferred-official-evidence')
            self.assertEqual(row['audit_status'], 'official-evidence-pending')
        self.assertEqual(outside['decision'], 'reviewed-out-of-scope')
        self.assertEqual(outside['publication_action'], 'no-change')
        self.assertIsNone(unknown['source_tag'])
        self.assertEqual(unknown['decision'], 'source-trace-required')
        self.assertEqual(unknown['next_action'], 'trace-source-and-reconcile-mapping')
        self.assertEqual(ledger['summary']['publication_holds'], 3)
        self.assertEqual(ledger['summary']['official_evidence_not_recorded_for_holds'], 2)
        self.assertEqual(ledger['summary']['groups_reviewed'], 1)

    def test_catalog_and_source_evidence_merge_only_for_the_matching_tag(self):
        host, product, source = ('https://brand.example/' + path for path in ('host', 'product', 'source'))
        catalog = {
            'brands': [{'name': 'No tag'}, {'source_tag': 'brand', 'name': 'Brand',
                                            'hosts': [{}, {'evidence_url': host}]}],
            'products': [{'tags': ['brand'], 'name': 'App', 'evidence_url': product},
                         {'tags': ['other'], 'name': 'Other', 'evidence_url': 'https://other.example/'}],
        }
        self.audit_state(catalog=catalog, evidence={'brand': {'urls': [source, host]}})
        upstream = {'BRAND': {(3, 'tenant.qcloud.com'), (2, 'notqcloud.com'), (0, 'qcloud.com')}}
        geo = {'v2fly_commit': 'a' * 40, 'attributes': {'BRAND': {'!cn': 1, 'cn': 2}}}
        row, = quality_report.audit_upstream_groups(upstream, geo, {}, [brand_disposition()])['groups']
        self.assertEqual(row['official_evidence'], [host, product, source])
        self.assertEqual(row['catalog_names'], ['App', 'Brand'])
        self.assertEqual(row['region_scope'], 'mixed')
        self.assertEqual(row['shared_cloud_evidence'], [
            {'kind': 'full', 'value': 'tenant.qcloud.com', 'shared_roots': ['qcloud.com']}])

    def test_partial_upstream_detail_is_held_until_coverage_is_reconciled(self):
        row = self.audit_detail({'status': 'partial', 'covered': 1, 'total': 2, 'routed': 1, 'blocker_only': 0},
                                hosts=('covered.example', 'uncovered.example'))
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

    def test_malformed_disposition_cannot_silently_lose_its_source(self):
        self.audit_state()
        source = brand_disposition()
        for row in (None, {}, dict(source, source_tag=' '), dict(source, source_tag=['brand']),
                    dict(source, disposition=None), dict(source, disposition='  ')):
            with self.subTest(row=row), self.assertRaisesRegex(BuildError, 'Invalid upstream disposition'):
                quality_report.audit_upstream_groups({'BRAND': {(2, 'brand.example')}},
                                                     {'v2fly_commit': source['source_commit']}, {}, [row])

    def test_duplicate_source_tag_must_not_replace_a_previous_disposition(self):
        source = brand_disposition()
        other = dict(source, disposition='outside-configured-category-and-direct-scope')
        with self.assertRaisesRegex(BuildError, 'Duplicate.*brand'):
            quality_report.audit_upstream_groups({'BRAND': {(2, 'brand.example')}},
                                                 {'v2fly_commit': source['source_commit']}, {}, [source, other])

    def test_evidenced_coverage_gap_is_a_reviewed_hold(self):
        row = self.audit_detail({'status': 'partial', 'covered': 1, 'total': 2, 'routed': 1, 'blocker_only': 0},
                                hosts=('covered.example', 'uncovered.example'), evidence=['https://official.example'])
        self.assertEqual(row['decision'], 'deferred-coverage-gap')
        self.assertEqual(row['audit_status'], 'audited-hold')
        self.assertEqual(row['review_status'], 'complete')
        self.assertEqual(row['publication_action'], 'hold')

    def test_malformed_evidence_cannot_be_ignored_or_count_as_official_use(self):
        url = 'https://brand.example/official'
        for record in (url, None, {'urls': {url: True}}, {'urls': None}, [url, None], [[url]]):
            with self.subTest(record=record), self.assertRaisesRegex(BuildError, 'Invalid upstream evidence for testgroup'):
                self.audit_detail({'status': 'none'}, evidence=record,
                                  disposition='outside-configured-category-and-direct-scope')

    def test_catalog_evidence_must_be_urls_not_object_keys(self):
        url = 'https://brand.example/official'
        for catalog in ({'brands': [{'source_tag': 'brand', 'evidence': {url: False}}]},
                        {'products': [{'tags': ['brand'], 'evidence': {url: False}}]},
                        {'brands': [{'source_tag': 'brand', 'hosts': [{'evidence_url': [url]}]}]}):
            with self.subTest(catalog=catalog), self.assertRaisesRegex(BuildError, 'Invalid upstream evidence for brand'):
                self.audit_state(catalog=catalog)
                quality_report.audit_upstream_groups({'BRAND': {(2, 'brand.example')}},
                                                     {'v2fly_commit': 'a' * 40}, {}, [brand_disposition()])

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

    def test_empty_policy_includes_do_not_hide_the_next_valid_group(self):
        data = self.audit_state() / 'cache/v2fly/data'
        data.mkdir(parents=True)
        (data / 'category-pt').write_text(
            'include:   \ninclude: # missing group\ninclude: @ads\ninclude:valid-brand @ads\n', encoding='utf-8')
        tags = quality_report.policy_source_tags()
        self.assertIn('valid-brand', tags)
        self.assertTrue(tags.isdisjoint({'', '#', '@ads'}))

    def test_policy_includes_follow_nested_categories_once_and_stop_at_brands(self):
        data = self.audit_state() / 'cache/v2fly/data'
        data.mkdir(parents=True)
        (data / 'category-pt').write_text('include:category-test\n', encoding='utf-8')
        (data / 'category-test').write_text('include:category-pt\ninclude:test-brand @ads\n', encoding='utf-8')
        (data / 'test-brand').write_text('include:test-product\n', encoding='utf-8')
        tags = quality_report.policy_source_tags()
        self.assertIn('test-brand', tags)
        self.assertNotIn('test-product', tags)

    def test_included_policy_group_does_not_require_brand_evidence(self):
        data = self.audit_state() / 'cache/v2fly/data'
        data.mkdir(parents=True)
        (data / 'category-pt').write_text('include:included-policy\n', encoding='utf-8')
        source = dict(brand_disposition(), source_tag='included-policy',
                      disposition='outside-configured-category-and-direct-scope')
        upstream = {'INCLUDED-POLICY': {(2, 'policy.example')}}
        quality = classify_upstream({}, upstream, upstream)
        row, = quality_report.audit_upstream_groups(upstream, {'v2fly_commit': 'a' * 40}, quality, [source])['groups']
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

    def test_duplicate_subscription_cannot_change_priority_through_url_encoding(self):
        first = 'https://example.test/Ads.list, force-policy=reject'
        with self.assertRaisesRegex(BuildError, 'Invalid Quantumult X subscription: Ads.list'):
            example_order(first + '\n' + first.replace('Ads', '%41ds'))

    def test_ordinary_route_cannot_expose_a_filtered_blocker_match(self):
        import blocking
        state = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(blocking, 'STATE', state))
        for name, rule in [('Ads', 'DOMAIN,ads.example'), ('pcdn', 'DOMAIN-SUFFIX,peer.example'),
                           ('Privacy', 'DOMAIN-WILDCARD,*.track.example')]:
            blocking.filtered_path(name).write_text(rule + '\n', encoding='utf-8')
        safe = {'Business Allow': {('exact', 'ads.example')}, 'Brand': {('exact', 'notpeer.example')}}
        quality_report.check_blocker_overlap(safe)
        for name, host in [('Ads', 'ads.example'), ('pcdn', 'cdn.peer.example'), ('Privacy', 'app.track.example')]:
            with self.subTest(host=host), self.assertRaisesRegex(BuildError, f'Brand exposes {name} match'):
                quality_report.check_blocker_overlap({**safe, 'Brand': {('exact', host)}})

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

    def test_ip_review_needs_a_reason_and_one_approval_per_distinct_pair(self):
        net = ip_network('192.0.2.7/32')
        networks = {'A': [net], 'B': [net]}
        pairs = ip_intersections(networks)
        rule = {'scope': 'product', 'reason': 'Shared login', 'within': ['A'], 'pairs': [['A', 'B']]}
        for change in ({'reason': '  '}, {'reason': None}, {'scope': 'unknown'}):
            with self.subTest(change=change), self.assertRaisesRegex(BuildError, 'Invalid IP review'):
                quality_report.ip_reviews(networks, pairs, [rule | change])
        for invalid in ([['A', 'A']], [['A', 'B'], ['B', 'A']]):
            with self.subTest(pairs=invalid), self.assertRaisesRegex(BuildError, 'Duplicate IP review'):
                quality_report.ip_reviews(networks, pairs, [dict(rule, pairs=invalid)])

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
        for group, invalid in [('KakaoTalk', {chat, shared}), ('Social Intl', {shared})]:
            with self.subTest(group=group), self.assertRaisesRegex(BuildError, 'Invalid KakaoTalk destination coverage'):
                ip_report({**scopes, group: invalid})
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

    def test_managed_alias_still_requires_a_suffix_move_to_apple(self):
        for key, target in [('alias.test', 'Apple'), ('+.alias.test', 'Other')]:
            self.moves['iCloud']['moves'] = {key: target}
            with self.subTest(key=key, target=target), self.assertRaisesRegex(BuildError, 'Unexpected product migration'):
                quality_report.apple_product_review(self.scopes, self.moves, {'alias.test'})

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
        facts = {n: [('suffix', host, {'source': 'facebook', 'raw': host})] for n in names}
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
            facts = {n: [(kind, host, {'source': source, 'raw': host})] for n in names}
            review, = quality_report.candidates(scopes, facts, registrations=records)
            self.assertNotIn('registrant', review)
            self.assertTrue(review['registration_scope_changed'])

    def test_registrant_conflicts_are_not_silently_overwritten(self):
        group = dict(source='facebook', organization='Meta Platforms, Inc.', hosts=['facebok.com'])
        for groups in [[group, group], [dict(group, organization='Instagram, LLC')]]:
            with self.assertRaises(BuildError):
                quality_report.registration_snapshot(dict(
                    date='2026-12-15', evidence='https://example.org/{HOST}', groups=groups))

    def test_ownership_only_resolves_the_registered_service(self):
        host = 'facebok.com'
        other = 'faceboook.com'
        names = ('Facebook', 'Meta', 'Social Intl')
        scopes = {n: {('suffix', host), ('suffix', other)} for n in names}
        facts = {n: [('suffix', host, {'source': 'facebook', 'raw': host})] for n in names}
        snapshot = dict(date='2026-12-25', evidence='https://example.org/{HOST}', groups=[
            dict(source='facebook', organization='Meta Platforms, Inc.', hosts=[host])])
        approved, pending = quality_report.ownership_review(scopes, facts, set(), snapshot)
        self.assertEqual([r['host'] for r in approved], [host])
        self.assertEqual([r['host'] for r in pending], [other])
        self.assertEqual(approved[0]['subscriptions'], list(names))
        self.assertFalse(quality_report.verified_use('Facebook', 'suffix', host, 'facebook'))
        self.assertEqual(len(quarantine(facts, {}, [])), len(names))

    def test_company_registration_does_not_approve_product_scope(self):
        host = 'icloud.fi'
        snapshot = dict(date='2026-12-25', groups=[dict(source='icloud', organization='Apple Inc.',
                        hosts=[host], evidence='https://rdap.fi/rdap/rdap/domain/{HOST}')])
        scopes = {'Apple': {('suffix', host)}}
        facts = {'Apple': [('suffix', host, {'source': 'icloud', 'raw': host})]}
        approved, pending = quality_report.ownership_review(scopes, facts, set(), snapshot)
        self.assertEqual([r['host'] for r in approved], [host])
        self.assertFalse(pending)
        scopes['iCloud'] = scopes['Apple']
        facts['iCloud'] = facts['Apple']
        approved, pending = quality_report.ownership_review(scopes, facts, set(), snapshot)
        self.assertFalse(approved)
        self.assertTrue(pending[0]['registration_scope_changed'])
        self.assertTrue(pending[0]['reason'])
        with patch.object(quality_report, 'previous_risk_candidates', return_value=('base', set())):
            self.assertEqual(quality_report.risk_gate(pending, 'base')['status'], 'blocked')

    def test_region_change_or_mixed_sources_reopen_registration(self):
        host = 'tiktokv.com'
        snapshot = dict(date='2026-12-25', evidence='https://example.org/{HOST}', groups=[
            dict(source='tiktok', organization='TIKTOK LTD', hosts=[host])])
        scopes = {n: {('suffix', host)} for n in ('TikTok', 'Media Intl')}
        facts = {n: [('suffix', host, {'source': 'tiktok', 'raw': host + ' @!cn'})] for n in scopes}
        approved, pending = quality_report.ownership_review(scopes, facts, set(), snapshot)
        self.assertEqual([r['host'] for r in approved], [host])
        self.assertFalse(pending)
        for modified in ({'source': 'tiktok', 'raw': host + ' @cn'}, {'source': 'tiktok'},
                         {'source': 'other', 'raw': host + ' @!cn'}):
            with self.subTest(modified=modified):
                mixed = {'TikTok': facts['TikTok'] + [('suffix', host, modified)]}
                approved, pending = quality_report.ownership_review(scopes, facts | mixed, set(), snapshot)
                self.assertFalse(approved)
                self.assertTrue(pending[0]['registration_scope_changed'])

    def test_registration_requires_domain_evidence_without_shared_subdomains(self):
        group = dict(source='apple', organization='Apple Inc.', hosts=['appleid.com'])
        snapshot = dict(date='2026-12-25', groups=[group])
        denic = 'https://webwhois.denic.de/?lang=en&query={HOST}'
        domain = dict(group, hosts=['icloudo.de'], source='icloud', evidence=denic)
        self.assertEqual(quality_report.registration_snapshot(dict(snapshot, groups=[domain])),
                         {'icloudo.de': ('icloud', 'Apple Inc.')})
        for bad in (None, '', 'https://{HOST}', 'https://bad:0/{HOST}', 'https://example.org/abc{HOST}',
                    'https://example.org/#/{HOST}', 'http://example.org/{HOST}', 'https://example.org/no-host',
                    'https://example.org/{HOST}/{HOST}'):
            with self.assertRaises(BuildError):
                quality_report.registration_snapshot(dict(snapshot, evidence=bad))
        for host in ('tenant.akadns.net', 'AppleID.com', 'com', '-test.com', 'test-.net', 'appleid.com/path'):
            with self.assertRaises(BuildError):
                quality_report.registration_snapshot(dict(snapshot, evidence='whois://whois.example.org/{HOST}',
                                                           groups=[dict(group, hosts=[host])]))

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
