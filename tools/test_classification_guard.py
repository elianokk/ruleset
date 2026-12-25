import json
import os
import subprocess
import sys
from pathlib import Path
import unittest
from classification_guard import (find_unexplained_shrink, parse_canonical_lines, pending_brand_entries,
                                  read_canonical_snapshot)
from resolver import Source
from tempfile import TemporaryDirectory


class ClassificationGuardTests(unittest.TestCase):
    def test_resolver_cli_uses_the_selected_snapshot_from_any_directory(self):
        with TemporaryDirectory() as folder:
            data = Path(folder, 'data')
            data.mkdir()
            for tag in ('geolocation-cn', 'geolocation-!cn', 'category-cn-expat'):
                (data / tag).write_text('example.test')
            output = subprocess.check_output(
                [sys.executable, str(Path(__file__).resolve().with_name('resolver.py'))],
                cwd=folder, env={**os.environ, 'RULESET_DLC_DIR': folder}, timeout=20)
        self.assertEqual(json.loads(output), {'tags': 3, 'raw_rules': 3, 'parse_errors': [],
                                             'cn_rules': 1, 'intl_rules': 1, 'expat_rules': 1})

    def test_duplicate_service_cannot_replace_an_existing_selector(self):
        from service_map import parse_selectors
        entries = ['Search|Search|search||intl', 'Search|Search||other.example|all']
        with self.assertRaisesRegex(ValueError, 'Duplicate service.*Search'):
            parse_selectors(entries)

    def test_misspelled_region_cannot_silently_select_every_market(self):
        with TemporaryDirectory() as folder:
            Path(folder, 'service').write_text('local.example @cn\nworld.example @!cn\n')
            source = Source(folder)
        self.assertEqual(source.select(['service'], mode='intl'), {'service:2'})
        with self.assertRaisesRegex(ValueError, 'int1'):
            source.select(['service'], mode='int1')

    def test_brand_review_skips_managed_hosts_even_with_tags_or_comments(self):
        entries = ['Example.cn @cn', 'full:example.cn # secondary source',
                   'api.example.cn', 'keyword:example.cn']
        with TemporaryDirectory() as folder:
            (Path(folder) / 'service').write_text('\n'.join(entries), encoding='utf8')
            records = Source(folder).rules.values()
        self.assertEqual(pending_brand_entries(records, {'example.cn'}), entries[2:])
        self.assertEqual(pending_brand_entries(records, set()), sorted(entries))

    def test_classifier_stops_on_bad_source_before_loading_unrelated_categories(self):
        with TemporaryDirectory() as folder:
            data = Path(folder) / 'data'
            data.mkdir()
            (data / 'google-deepmind').write_text('valid.example\nunknown:broken.example\n')
            result = subprocess.run(
                [sys.executable, str(Path(__file__).with_name('classify.py'))],
                env={**os.environ, 'RULESET_DLC_DIR': folder},
                capture_output=True, text=True, encoding='utf-8', timeout=20,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('google-deepmind:2', result.stderr)
        self.assertIn('unknown type', result.stderr)

    def test_invalid_baseline_cannot_disappear_before_shrink_checks(self):
        from build import BuildError
        with TemporaryDirectory() as folder:
            path = Path(folder, 'Google AI.canonical.txt')
            for bad in ('DOMAIN-SUFIX,api.example', 'DOMAIN-SUFFIX,', 'DOMAIN,bad host'):
                path.write_text('DOMAIN,valid.example\n' + bad, encoding='utf8')
                with self.subTest(bad=bad), self.assertRaisesRegex(BuildError, 'Google AI.canonical.txt:2'):
                    read_canonical_snapshot(path.parent)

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
        for field, value in [('evidence', ['http://cloud.tencent.com/']), ('evidence', []),
                             ('evidence', ['https://cloud.tencent.com:bad/']),
                             ('evidence', ['https://cloud.tencent.com/not a link']),
                             ('evidence', ['https://[invalid']), ('impact', '')]:
            policy = {**base['withdrawals']['+.qcloud.com'], field: value}
            with self.subTest(field=field, value=value):
                self.assertTrue(check_migrations(changes, {'Tencent.canonical.txt': {('suffix', 'api.tencent.com')}},
                                                 {'Tencent': {'withdrawals': {'+.qcloud.com': policy}}}))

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
