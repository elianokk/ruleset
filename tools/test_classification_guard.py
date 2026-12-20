from pathlib import Path
import unittest
from classification_guard import find_unexplained_shrink, parse_canonical_lines, pending_brand_entries
from resolver import Source
from tempfile import TemporaryDirectory


class ClassificationGuardTests(unittest.TestCase):
    def test_brand_review_skips_managed_hosts_even_with_tags_or_comments(self):
        entries = ['Example.cn @cn', 'full:example.cn # secondary source',
                   'api.example.cn', 'keyword:example.cn']
        with TemporaryDirectory() as folder:
            (Path(folder) / 'service').write_text('\n'.join(entries), encoding='utf8')
            records = Source(folder).rules.values()
        self.assertEqual(pending_brand_entries(records, {'example.cn'}), entries[2:])
        self.assertEqual(pending_brand_entries(records, set()), sorted(entries))

    def test_preserves_match_type_when_comparing(self):
        self.assertEqual(
            parse_canonical_lines(['example.com', '+.example.org', '# comment']),
            {('exact', 'example.com'), ('suffix', 'example.org')},
        )

    def test_blocks_removed_named_facts_and_empty_file(self):
        previous = {
            'Service.canonical.txt': {('suffix', 'service.example'), ('exact', 'api.service.example')},
            'Gone.canonical.txt': {('suffix', 'gone.example')},
        }
        current = {
            'Service.canonical.txt': {('suffix', 'other.example')},
        }
        report = find_unexplained_shrink(previous, current)
        self.assertEqual([row['file'] for row in report], ['Gone.canonical.txt', 'Service.canonical.txt'])
        self.assertEqual(report[0]['status'], 'blocked-unreviewed-shrink')

    def test_parent_suffix_replacement_is_not_a_shrink(self):
        previous = {'Service.canonical.txt': {('exact', 'api.service.example'), ('suffix', 'cdn.service.example')}}
        current = {'Service.canonical.txt': {('suffix', 'service.example')}}
        self.assertEqual(find_unexplained_shrink(previous, current), [])

    def test_direct_withdrawal_expires_after_the_reviewed_publication(self):
        from service_policy import check_migrations
        policy = {'withdrawals': {'+.old.test': {'previous_v2fly': 'before', 'reason': 'upstream removal'}}}
        for ending in ('', '.canonical.txt'):
            for name in ('China', 'China-Native', 'Foreign Direct'):
                filename = name + ending
                current = {filename: {('suffix', 'keep.test')}}
                def blocked(kind='suffix', host='old.test', commit='before', scope=current):
                    changes = find_unexplained_shrink({filename: {(kind, host)}}, scope)
                    return check_migrations(changes, scope, {name: policy}, suffix=ending, previous_v2fly=commit)
                self.assertEqual(bool(blocked()), name == 'Foreign Direct')
                self.assertTrue(blocked(commit='later'))
                self.assertTrue(blocked(host='other.test'))
                self.assertTrue(blocked(kind='exact'))
                self.assertTrue(blocked(scope={}))

    def test_moved_cloud_suffix_must_remain_fully_covered(self):
        from service_policy import check_migrations
        rules = {'Drive': {'reason': 'upstream split', 'moves': {'+.api.test': 'Cloud'}}}
        changes = find_unexplained_shrink({'Drive': {('suffix', 'api.test')}}, {})
        for kind in ('exact', 'suffix'):
            result = check_migrations(changes, {'Cloud': {(kind, 'api.test')}}, rules, suffix='')
            self.assertEqual(bool(result), kind == 'exact')

    def test_retired_shared_parent_requires_https_evidence_and_impact(self):
        from service_policy import check_migrations
        changes = find_unexplained_shrink(
            {'Tencent.canonical.txt': {('suffix', 'qcloud.com')}},
            {'Tencent.canonical.txt': {('suffix', 'api.tencent.com')}},
        )
        base = {
            'withdrawals': {
                '+.qcloud.com': {
                    'action': 'retire',
                    'reason': 'Shared cloud parent may contain unrelated tenants.',
                    'evidence': ['https://cloud.tencent.com/'],
                    'impact': 'Specific reviewed Tencent hosts remain.',
                }
            }
        }
        self.assertEqual(check_migrations(changes, {'Tencent.canonical.txt': {('suffix', 'api.tencent.com')}},
                                         {'Tencent': base}), [])
        for bad in (
            {**base, 'withdrawals': { '+.qcloud.com': {**base['withdrawals']['+.qcloud.com'], 'evidence': ['http://cloud.tencent.com/']} }},
            {**base, 'withdrawals': { '+.qcloud.com': {**base['withdrawals']['+.qcloud.com'], 'evidence': []} }},
            {**base, 'withdrawals': { '+.qcloud.com': {**base['withdrawals']['+.qcloud.com'], 'impact': ''} }},
        ):
            self.assertTrue(check_migrations(changes, {'Tencent.canonical.txt': {('suffix', 'api.tencent.com')}},
                                             {'Tencent': bad}))

    def test_retirement_never_exempts_exact_rules_or_empty_outputs(self):
        from service_policy import check_migrations
        withdrawal = {
            'action': 'retire',
            'reason': 'Shared cloud parent may contain unrelated tenants.',
            'evidence': ['https://cloud.tencent.com/'],
            'impact': 'Specific reviewed Tencent hosts remain.',
        }
        rules = {'Tencent': {'withdrawals': {'+.qcloud.com': withdrawal, 'qcloud.com': withdrawal}}}
        exact = find_unexplained_shrink(
            {'Tencent.canonical.txt': {('exact', 'qcloud.com')}},
            {'Tencent.canonical.txt': {('suffix', 'api.tencent.com')}},
        )
        self.assertTrue(check_migrations(exact, {'Tencent.canonical.txt': {('suffix', 'api.tencent.com')}}, rules))
        empty = find_unexplained_shrink(
            {'Tencent.canonical.txt': {('suffix', 'qcloud.com')}},
            {},
        )
        self.assertTrue(check_migrations(empty, {}, rules))

    def test_additions_are_allowed(self):
        previous = {'Service.canonical.txt': {('suffix', 'service.example')}}
        current = {'Service.canonical.txt': {('suffix', 'service.example'), ('exact', 'api.service.example')}}
        self.assertEqual(find_unexplained_shrink(previous, current), [])


if __name__ == '__main__':
    unittest.main()
