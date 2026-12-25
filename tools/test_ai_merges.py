import unittest

from build import AI_MERGES, BuildError, MERGE_CATEGORIES, OUTPUT_MERGES, merge_output_rows, render_for_client


class AiMergeTests(unittest.TestCase):
    def setUp(self):
        self.rows = {'AI Intl': {'name': 'AI Intl', 'output_name': 'AI Intl', 'categories': ['AI Intl'],
                                 'exact': {'intl.example'}, 'suffix': set(), 'ip_cidr': {'192.0.2.99/32'}}}
        for sources in OUTPUT_MERGES.values():
            for name in sources:
                i = len(self.rows) + 1
                category = 'China-Native' if name in {'Tencent Hunyuan', 'Baidu Wenxin'} else 'AI Intl'
                if name.startswith('Facebook'):
                    category = 'Social Intl'
                if name in {'Kling AI', 'Kling AI Media', 'Tencent Hunyuan Shared', 'Baidu ERNIE', 'ByteDance Seed'}:
                    category = 'Standalone'
                self.rows[name] = {'name': name, 'output_name': name, 'categories': [category],
                                   'exact': {f'host{i}.example'}, 'suffix': {f'zone{i}.example'},
                                   'ip_cidr': [f'192.0.2.{i}/32', f'2001:db8::{i}/128']}

    def merge(self):
        return {row['name']: row for row in merge_output_rows(list(self.rows.values()))}

    def test_ai_intl_covers_the_full_union_and_preserves_other_members(self):
        inputs = ['AI Intl', *(s for sources in AI_MERGES.values() for s in sources)]
        expected = {key: {value for n in inputs for value in self.rows[n][key]}
                    for key in ('exact', 'suffix', 'ip_cidr')}
        merged = self.merge()
        self.assertEqual(set(merged), {*OUTPUT_MERGES, 'AI Intl'})
        for key, values in expected.items():
            self.assertEqual(merged['AI Intl'][key], values)
        self.assertNotIn('qx_domain_policies', merged['AI Intl'])
        self.assertEqual(self.rows['AI Intl']['exact'], {'intl.example'})
        for name, sources in OUTPUT_MERGES.items():
            row = merged[name]
            self.assertEqual(row['merged_from'], list(sources))
            self.assertEqual(row['categories'], [MERGE_CATEGORIES[name]])
            for key in ('exact', 'suffix', 'ip_cidr'):
                self.assertEqual(row[key], {value for src in sources for value in self.rows[src][key]})

    def test_facebook_publishes_messenger_without_broadening_communication(self):
        self.rows['Communication'] = dict(self.rows['Facebook Messenger'], name='Communication',
                                          output_name='Communication', categories=['Communication'])
        merged = self.merge()
        self.assertNotIn('Facebook Messenger', merged)
        self.assertEqual(merged['Facebook']['categories'], ['Social Intl'])
        for key in ('exact', 'suffix', 'ip_cidr'):
            self.assertEqual(merged['Communication'][key], self.rows['Facebook Messenger'][key])
            self.assertFalse(merged['Facebook'][key] & merged['AI Intl'][key])

    def test_wenxin_keeps_direct_policy_in_baidu_ai_only(self):
        merged = self.merge()
        self.assertNotIn('Baidu Wenxin', merged)
        for domain in self.rows['Baidu Wenxin']['suffix']:
            self.assertIn(domain, merged['AI Intl']['suffix'])
            self.assertEqual(merged['Baidu AI']['qx_domain_policies'][domain], 'direct')
        for domain in self.rows['Baidu ERNIE']['exact']:
            self.assertEqual(merged['Baidu AI']['qx_domain_policies'][domain], 'proxy')

    def test_unrelated_shared_or_direct_rules_stay_out(self):
        for name in ('DeepSeek Global', 'China-Native'):
            self.rows[name] = {'name': name, 'output_name': name, 'exact': {'unrelated.example'},
                               'suffix': {'other.example'}, 'ip_cidr': {'203.0.113.1/32'}}
        merged = self.merge()
        for key in ('exact', 'suffix', 'ip_cidr'):
            self.assertFalse(merged['AI Intl'][key] & merged['China-Native'][key])
        self.assertEqual(merged['China-Native']['exact'], {'unrelated.example'})

    def test_missing_aggregate_stops_the_build(self):
        del self.rows['AI Intl']
        with self.assertRaisesRegex(BuildError, 'AI Intl'):
            self.merge()

    def test_ips_count_both_hunyuan_regions_without_inheriting_national_ranges(self):
        from build import INTL_CATEGORIES
        from ip_rules import attach_platform_cidrs
        from unittest.mock import patch
        groups = {name: {'name': name, 'categories': [name]} for name in INTL_CATEGORIES}
        groups['China-Native'] = {'name': 'China-Native', 'categories': ['China-Native'], 'ip_cidr': {'203.0.113.0/24'}}
        members = [self.rows[n] for n in OUTPUT_MERGES['Tencent Hunyuan']]
        platform_ips = {'Tencent Hunyuan': {'198.51.100.0/26', '2001:db8:1::/48'}}
        with patch('review.apply_ips'):
            counts = attach_platform_cidrs([*groups.values(), *members], platform_ips)
            with self.assertRaisesRegex(BuildError, 'China-Native'):
                attach_platform_cidrs([*groups.values(), *members], {'China-Native': {'198.51.100.0/24'}})
        self.assertEqual(groups['AI Intl']['ip_cidr'], {v for row in members for v in row['ip_cidr']})
        self.assertEqual(counts['AI Intl'], 8)
        self.assertEqual(groups['China-Native']['ip_cidr'], {'203.0.113.0/24', *members[0]['ip_cidr']})

    def test_hunyuan_preserves_regional_actions(self):
        row = self.merge()['Tencent Hunyuan']
        text = render_for_client('Quantumult-X', sorted(row['exact']), sorted(row['suffix']), row['routing'],
                                 sorted(row['ip_cidr']), domain_policies=row['qx_domain_policies'],
                                 ip_policies=row['qx_ip_policies']).decode()
        for source in row['merged_from']:
            policy = 'direct' if source == 'Tencent Hunyuan' else 'proxy'
            for key in ('exact', 'suffix', 'ip_cidr'):
                for value in self.rows[source][key]:
                    self.assertIn(f',{value},{policy}\n', text)

    def test_quantumult_mixed_rules_need_explicit_actions(self):
        for exact, cidrs in [(['api.example'], []), ([], ['192.0.2.1/32'])]:
            with self.subTest(exact=exact), self.assertRaisesRegex(BuildError, 'policy map'):
                render_for_client('Quantumult-X', exact, [], 'mixed', cidrs)

    def test_merge_cannot_silently_override_input_routes(self):
        for field, value in [('routing', 'reject'), ('qx_domain_policies', {'host.example': 'direct'}),
                             ('qx_ip_policies', {'192.0.2.2/32': 'direct'})]:
            with self.subTest(field=field), self.assertRaisesRegex(BuildError, 'unsupported routing'):
                inputs = [row | {field: value} if name == 'Qwen Intl' else row
                          for name, row in self.rows.items()]
                merge_output_rows(inputs)

    def test_ambiguous_and_empty_merge_inputs_stop_the_build(self):
        with self.assertRaisesRegex(BuildError, 'duplicate input'):
            merge_output_rows([*self.rows.values(), self.rows['AI Intl']])
        for source in AI_MERGES['Kling AI']:
            self.rows[source].update(exact=set(), suffix=set(), ip_cidr=[])
        with self.assertRaisesRegex(BuildError, 'Kling AI.*empty'):
            self.merge()

    def test_same_address_cannot_be_both_direct_and_proxied(self):
        self.rows['Tencent Hunyuan Shared']['ip_cidr'] = self.rows['Tencent Hunyuan']['ip_cidr']
        with self.assertRaisesRegex(BuildError, 'conflicting routes'):
            self.merge()

    def test_published_bundle_must_preserve_source_ips_and_policies(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import verify

        merged = self.merge()
        payloads = {name: {'domain': sorted(row['exact']), 'domain_suffix': sorted(row['suffix']),
                           'ip_cidr': sorted(row['ip_cidr'])} for name, row in merged.items()}
        payloads['Social Intl'] = payloads['Facebook'].copy()
        payloads['Communication'] = payloads['Facebook'].copy()
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(verify, 'ROOT', root))
        folder = root / 'Quantumult-X'
        folder.mkdir()
        for name in OUTPUT_MERGES:
            row, rule = merged[name], payloads[name]
            text = render_for_client('Quantumult-X', rule['domain'], rule['domain_suffix'],
                                     row.get('routing', 'proxy'), rule['ip_cidr'],
                                     domain_policies=row.get('qx_domain_policies'),
                                     ip_policies=row.get('qx_ip_policies'))
            (folder / (name + '.list')).write_bytes(text)

        def check():
            verify.verify_output_merges(list(self.rows.values()), merged, payloads.__getitem__, {}, set(), set())

        check()
        for target, field, reason in [('Baidu AI', 'ip_cidr', 'IP source union'),
                                      ('AI Intl', 'ip_cidr', 'missing IP ranges'),
                                      ('Social Intl', 'domain', 'scope mismatch'),
                                      ('Communication', 'domain', 'no longer covers Messenger'),
                                      ('Facebook', 'domain_suffix', 'filtered source union')]:
            with (self.subTest(target=target, field=field), patch.dict(payloads[target], {field: []}),
                  self.assertRaisesRegex(RuntimeError, reason)):
                check()
        with patch.dict(merged['Facebook'], merged_from=[]), self.assertRaisesRegex(RuntimeError, 'incorrect sources'):
            check()
        path = folder / 'Baidu AI.list'
        path.write_bytes(path.read_bytes().replace(b',direct', b',proxy'))
        with self.assertRaisesRegex(RuntimeError, 'policy changed'):
            check()

    def test_missing_source_is_not_silently_ignored(self):
        del self.rows['Kling AI Media']
        with self.assertRaisesRegex(BuildError, 'Kling AI Media'):
            self.merge()

    def test_distinct_names_cannot_overwrite_the_same_client_file(self):
        for name in ('Foo/Bar', 'foo-bar'):
            self.rows[name] = dict(self.rows['AI Intl'], name=name, output_name=name)
        with self.assertRaisesRegex(BuildError, 'collides'):
            self.merge()

    def test_ip_companion_file_cannot_replace_a_named_rule(self):
        self.rows['Baidu AI-IP'] = dict(self.rows['AI Intl'], name='Baidu AI-IP', output_name='Baidu AI-IP')
        with self.assertRaisesRegex(BuildError, 'collides'):
            self.merge()

    def test_separately_rendered_apns_files_are_reserved(self):
        for name in ('apns', 'APNs-IP'):
            self.rows[name] = dict(self.rows['AI Intl'], name=name, output_name=name)
            with self.subTest(name=name), self.assertRaisesRegex(BuildError, 'collides'):
                self.merge()
            del self.rows[name]

    def test_output_collision(self):
        self.rows['Baidu AI'] = {'name': 'Baidu AI', 'output_name': 'Baidu AI'}
        with self.assertRaisesRegex(BuildError, 'collides'):
            self.merge()

    def test_compaction_cannot_discard_policy_exceptions(self):
        self.rows['Tencent Hunyuan']['suffix'].add('hunyuan.example')
        self.rows['Tencent Hunyuan Shared']['exact'].add('api.hunyuan.example')
        with self.assertRaisesRegex(BuildError, 'conflicting routes'):
            self.merge()
