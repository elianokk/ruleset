import unittest

from build import protected_parents
from catalog_audit import audit
from ip_rules import attach_platform_cidrs
from pcdn import Rules


class CatalogTests(unittest.TestCase):
    def test_exact_exception_never_allows_another_service_or_suffix(self):
        host = 'gitlab-assets.oss-cn-hongkong.aliyuncs.com'
        self.assertNotIn('aliyuncs.com', protected_parents({host}, set()))
        self.assertIn('aliyuncs.com', protected_parents({host, 'other.aliyuncs.com'}, set()))
        self.assertIn('aliyuncs.com', protected_parents(set(), {host}))

    def test_direct_suffix_cannot_shrink_to_one_host(self):
        before = {'China': {('suffix', 'example.com'), ('exact', 'retired.test')}}
        after = {'China': {('exact', 'example.com')}}
        result = audit(after, [], before, {'retired.test'})
        self.assertEqual(result['status'], 'blocked')
        self.assertEqual(result['direct_losses'][0]['removed'], [{'kind': 'suffix', 'value': 'example.com'}])

    def test_full_ads_suffix_overlap_is_recorded_as_blocker_policy(self):
        before = {'Example': {('suffix', 'example.com')}}
        after = {'Example': set()}
        result = audit(after, [], before, set(), [Rules('DOMAIN-SUFFIX,example.com')])
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(result['direct_losses'], [])
        self.assertEqual(result['moved_to_blocking'], [{
            'file': 'Example', 'reason': 'blocker_overlap',
            'kind': 'suffix', 'value': 'example.com'
        }])

    def test_brand_must_cover_each_product_network_and_domain(self):
        brands = [{'name': 'Example', 'products': ['Service']}]
        current = {'Example': {('suffix', 'example.com')},
                   'Service': {('exact', 'api.example.com'), ('ip', '8.8.8.8/32')}}
        missing = audit(current, brands, {}, set())['missing_products'][0]
        self.assertEqual(missing['domains'], [])
        self.assertEqual(missing['ip_cidr'], ['8.8.8.8/32'])
        current['Example'].add(('ip', '8.8.8.8/32'))
        self.assertEqual(audit(current, brands, {}, set())['status'], 'passed')
        del current['Service']
        self.assertEqual(audit(current, brands, {}, set())['status'], 'blocked')

    def test_brand_exact_duplicate_of_same_suffix_requires_an_explicit_anchor(self):
        host = 'example.com'
        scopes = {'Example': {('exact', host), ('suffix', host)}}
        brands = [{'name': 'Example'}]
        result = audit(scopes, brands, {}, set())
        self.assertEqual(result['status'], 'blocked')
        self.assertEqual(result['redundant_aggregate_rules'][0]['covered_by'], '+.example.com')
        preserved = audit(scopes, brands, {}, set(), preserve_exact={'Example': {host}})
        self.assertEqual(preserved['status'], 'passed')

    def test_identical_subscription_report_distinguishes_exact_and_suffix(self):
        scopes = {'One': {('suffix', 'example.com')}, 'Two': {('suffix', 'example.com')},
                  'Three': {('exact', 'example.com')}}
        self.assertEqual(audit(scopes, [], {}, set())['identical_subscriptions'], [['One', 'Two']])

    def test_functional_membership_inherits_platform_ips(self):
        from build import INTL_CATEGORIES
        rows = [{'name': c, 'categories': [c]} for c in INTL_CATEGORIES | {'Communication'}]
        rows.append({'name': 'Telegram', 'categories': ['Social Intl', 'Communication']})
        counts = attach_platform_cidrs(rows, {'Telegram': {'8.8.8.8/32'}})
        self.assertEqual(counts['Communication'], 1)
        self.assertEqual(counts['Social Intl'], 1)
        self.assertEqual(counts['Games Intl'], 0)
