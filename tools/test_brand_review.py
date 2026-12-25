import unittest
from dataclasses import replace

from brand_review import exact_facts, load, reconcile, verify_scopes
from resolver import Rule


class BrandReviewTests(unittest.TestCase):
    def setUp(self):
        self.row = Rule('brand:1', 'brand', 1, 'domain', 'example.org', (), '', 'example.org')
        self.group = dict(brand='Brand', source='brand', kind='domain', values=['example.org'],
                          attrs=[], decision='approved', date='2026-12-15', commit='a' * 40,
                          reason='Official site', evidence=['https://www.example.org/'], hosts=['www.example.org'])
        self.index = load({'groups': [self.group]})

    def test_unchanged_decisions_survive_line_and_comment_changes(self):
        for action in ('excluded', 'deferred', 'limited', 'covered'):
            index = load({'groups': [dict(self.group, decision=action, hosts=[])]})
            record = replace(self.row, line=7, raw='example.org # updated')
            pending, report = reconcile(index, {'Brand': [record]}, set())
            self.assertFalse(pending['Brand'] or report['changes'])
            self.assertEqual(report['counts'][action], 1)

    def test_changes_reopen_once_and_show_previous_owner(self):
        for name, changes in [('Other', {}), ('Brand', {'source': 'other'}), ('Brand', {'kind': 'full'}),
                              ('Brand', {'attrs': ('cn',)})]:
            with self.subTest(name=name, changes=changes):
                pending, report = reconcile(self.index, {name: [replace(self.row, **changes)]}, set())
                self.assertEqual([r['status'] for r in report['changes']], ['changed'])
                self.assertEqual(report['changes'][0]['previous'][0]['brand'], 'Brand')
                self.assertEqual(pending[name], ['example.org'])

    def test_fastoo_skips_shared_and_removed_hosts_but_not_children_or_keywords(self):
        records = [replace(self.row, kind='full'), replace(self.row, kind='keyword', raw='keyword:example.org'),
                   replace(self.row, value='x.example.org', raw='x.example.org')]
        pending, report = reconcile(self.index, {'Brand': records}, {'example.org'})
        self.assertEqual(pending['Brand'], ['keyword:example.org', 'x.example.org'])
        self.assertEqual(report['counts']['new'], 2)
        self.assertEqual(report['counts']['removed'], 0)
        self.assertFalse(reconcile(self.index, {'Brand': []}, {'example.org'})[1]['changes'])

    def test_removed_rule_is_reported_but_retains_only_reviewed_host(self):
        records = {'Brand': []}
        self.assertEqual(reconcile(self.index, records, set())[1]['counts']['removed'], 1)
        facts = exact_facts(self.index, records)
        self.assertEqual([x[:2] for x in facts['Brand']], [('exact', 'www.example.org')])
        for attr in ('ads', 'telemetry'):
            with self.assertRaisesRegex(ValueError, 'flagged'):
                exact_facts(self.index, {'Brand': [replace(self.row, attrs=(attr,))]})

    def test_flagged_rules_respect_match_type_for_reviewed_hosts(self):
        for kind, value in [('full', 'www.example.org'), ('keyword', 'www.example'),
                            ('regexp', r'^www[.]example[.]org$')]:
            record = replace(self.row, kind=kind, value=value, attrs=('ads',))
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, 'flagged'):
                exact_facts(self.index, {'Brand': [record]})
        root_only = replace(self.row, kind='full', attrs=('telemetry',))
        facts = exact_facts(self.index, {'Brand': [root_only]})
        self.assertEqual(facts['Brand'][0][:2], ('exact', 'www.example.org'))

    def test_invalid_scope_or_evidence_is_rejected(self):
        for change in [{'hosts': ['www.notexample.org']}, {'hosts': []}, {'decision': 'excluded'},
                       {'route': 'mainland'}, {'evidence': ['http://example.org']},
                       {'evidence': ['https://bad host/']}, {'attrs': ['ads']}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                load({'groups': [dict(self.group, **change)]})
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            load({'groups': [self.group, self.group]})

    def test_missing_widened_or_misdirected_host_blocks_publication(self):
        scopes = {name: set() for name in ('China-Native', 'Foreign Direct', 'China')}
        scopes['Brand'] = {('exact', 'www.example.org')}
        self.assertEqual(verify_scopes(self.index, scopes), {'www.example.org'})
        for name, scope in [('Brand', set()), ('Brand', {('suffix', 'example.org')}),
                            ('Brand', {('suffix', 'www.example.org')}), ('China', {('suffix', 'example.org')})]:
            with self.subTest(name=name, scope=scope), self.assertRaises(ValueError):
                verify_scopes(self.index, {**scopes, name: scope})

    def test_mainland_requires_direct_and_global_brand_but_not_native(self):
        index = load({'groups': [dict(self.group, route='mainland', values=['example.cn'], hosts=['www.example.cn'])]})
        scopes = {name: {('exact', 'www.example.cn')} for name in ('Brand', 'Brand CN', 'Foreign Direct', 'China')}
        scopes['China-Native'] = set()
        self.assertEqual(verify_scopes(index, scopes), {'www.example.cn'})
        for name in scopes:
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify_scopes(index, {**scopes, name: scopes[name] ^ {('exact', 'www.example.cn')}})

    def test_shared_platform_rejects_new_exact_tenant_under_limited_root(self):
        index = load({'groups': [dict(self.group, brand='Vercel', values=['vercel.com'], hosts=[], decision='limited')]})
        scope = {('exact', name) for name in ('vercel.com', 'assets.vercel.com', 'community.vercel.com', 'security.vercel.com')}
        verify_scopes(index, {'Vercel': scope})
        for pair in [('exact', 'customer.vercel.com'), ('suffix', 'customer.vercel.com'), ('exact', 'assets.vercel.com')]:
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, 'Unexpected scope'):
                verify_scopes(index, {'Vercel': scope ^ {pair}})

    def test_pearson_reassigned_domains_stay_out_of_brand(self):
        reviews = load()
        for root in ('pearson.cl', 'pearsonclinical.com.br', 'pearson.co.jp'):
            selected = {k: v for k, v in reviews.items() if k[0] == 'Pearson' and k[3] == root}
            self.assertEqual([r['decision'] for r, _ in selected.values()], ['excluded'])
            for host in (root, 'www.' + root):
                with self.subTest(host=host), self.assertRaisesRegex(ValueError, 'Unexpected scope'):
                    verify_scopes(selected, {'Pearson': {('exact', host)}})

    def test_excluded_root_rejects_child_without_blocking_another_brand(self):
        index = load({'groups': [dict(self.group, decision='excluded', hosts=[])]})
        scope = {('exact', 'customer.example.org')}
        verify_scopes(index, {'Brand': set(), 'Customer': scope})
        with self.assertRaisesRegex(ValueError, 'Unexpected scope'):
            verify_scopes(index, {'Brand': scope})
