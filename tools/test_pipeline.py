import datetime as dt
import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from build import BuildError, compact, is_domain_overlap, parse_source_text, under_domain_roots
from lifecycle import fail_record, held_retirements, probe_domain, read_jsonl, resolver_health


class PipelineTests(unittest.TestCase):
    def test_source_parser(self):
        text = ('# Total Lines: 10002 | Updated: 2026-12-10 13:48:53\n'
                + '\n'.join(f'd{i}.example.com' for i in range(10001)) + '\nd1.example.com\n')
        domains, meta = parse_source_text(text, min_domains=10000)
        self.assertEqual(len(domains), 10001)
        self.assertEqual(meta['declared_lines'], 10002)
        with self.assertRaises(BuildError):
            parse_source_text('# Total Lines: 3\na.example.com\n', min_domains=1)

    def test_cross_category_overlap(self):
        self.assertTrue(is_domain_overlap('chat.openai.com', 'DOMAIN-SUFFIX', 'openai.com'))
        self.assertTrue(is_domain_overlap('openai.com', 'DOMAIN-SUFFIX', 'chat.openai.com'))
        self.assertFalse(is_domain_overlap('example.cn', 'DOMAIN-SUFFIX', 'openai.com'))
        self.assertTrue(under_domain_roots('api.didiglobal.com', {'didiglobal.com'}))
        self.assertTrue(under_domain_roots('lazada.com', {'lazada.com'}))
        self.assertTrue(under_domain_roots('tenant.qcloud.com', {'qcloud.com'}))
        self.assertTrue(under_domain_roots('cosbj.myqcloud.com', {'myqcloud.com'}))
        self.assertFalse(under_domain_roots('notdidiglobal.com', {'didiglobal.com'}))
        self.assertEqual(compact({'api.example.com'}, {'example.com', 'sub.example.com'}), ([], ['example.com']))

    def test_nxdomain_for_alias_target_cannot_retire_the_alias(self):
        import dns.message
        import dns.rcode
        import dns.resolver
        import dns.rrset

        query = dns.message.make_query('alias.invalid.', 'A')
        name = query.question[0].name
        reply = dns.message.make_response(query)
        reply.set_rcode(dns.rcode.NXDOMAIN)
        missing = dns.resolver.NXDOMAIN(qnames=[name], responses={name: reply})
        with patch('dns.resolver.Resolver.resolve', side_effect=missing):
            self.assertEqual(probe_domain('alias.invalid')[0], 'fail')
            reply.answer.append(dns.rrset.from_text(name, 60, 'IN', 'CNAME', 'missing.invalid.'))
            self.assertEqual(probe_domain('alias.invalid')[0], 'inconclusive')

    def test_failure_requires_two_distinct_resolvers(self):
        with patch('lifecycle.query', return_value=('nxdomain', 'NXDOMAIN')):
            for servers in ([], ['1.1.1.1'], ['1.1.1.1', '1.1.1.1']):
                with self.subTest(servers=servers), patch('lifecycle.RESOLVERS', servers):
                    self.assertEqual(probe_domain('test.invalid')[0], 'inconclusive')
            self.assertEqual(probe_domain('test.invalid')[0], 'fail')

    def failed_days(self, days):
        rec = {}
        for day in days:
            rec, dead = fail_record('test.invalid', rec, dt.date(2026, 12, day), 'NXDOMAIN')
            self.assertFalse(dead)
        return rec

    def test_early_or_repeated_checks_do_not_advance_failure_evidence(self):
        rec = self.failed_days(range(19, 29))
        for day in (27, 28, 29, 30):
            with self.subTest(day=day):
                before = deepcopy(rec)
                rec, dead = fail_record('test.invalid', rec, dt.date(2026, 12, day), 'NXDOMAIN')
                self.assertFalse(dead)
                self.assertEqual(rec, before)
        rec, dead = fail_record('test.invalid', rec, dt.date(2026, 12, 31), 'NXDOMAIN')
        self.assertFalse(dead)
        self.assertEqual(rec['observation_failures'], 1)
        self.assertEqual(rec['next_check_at'], '2027-01-03')

    def test_late_observation_keeps_day_six_and_nine_anchored_to_qualification(self):
        rec = self.failed_days(range(1, 11))
        # No conclusive result on Dec 13. Only the Dec 14 retry provides evidence.
        rec, dead = fail_record('test.invalid', rec, dt.date(2026, 12, 14), 'NXDOMAIN')
        self.assertFalse(dead)
        self.assertEqual(rec['next_check_at'], '2026-12-16')
        rec, dead = fail_record('test.invalid', rec, dt.date(2026, 12, 16), 'NXDOMAIN')
        self.assertFalse(dead)
        self.assertEqual(rec['next_check_at'], '2026-12-19')
        rec, dead = fail_record('test.invalid', rec, dt.date(2026, 12, 19), 'NXDOMAIN')
        self.assertTrue(dead)
        self.assertEqual([x['date'] for x in rec['observations']], ['2026-12-14', '2026-12-16', '2026-12-19'])

    def test_stale_schedule_cannot_turn_day_seven_into_final_observation(self):
        rec = self.failed_days((*range(1, 11), 13, 16))
        for invalid in ('2026-12-17', 'invalid', None):
            with self.subTest(next_check_at=invalid):
                record = dict(rec, observations=rec['observations'].copy(), next_check_at=invalid)
                record, dead = fail_record('test.invalid', record, dt.date(2026, 12, 17), 'NXDOMAIN')
                self.assertFalse(dead)
                self.assertEqual(len(record['observations']), 2)

    def test_duplicate_lifecycle_rows_cannot_overwrite_history(self):
        lines = ('{"domain":"test.invalid","last_result":"success"}\n'
                 '{"kind":"domain","value":"test.invalid","last_result":"fail"}\n')
        with patch.object(Path, 'exists', return_value=True), patch.object(Path, 'read_text', return_value=lines):
            with self.assertRaisesRegex(ValueError, 'temporary.jsonl:2.*domain:test.invalid'):
                read_jsonl(Path('temporary.jsonl'))

    def test_dns_error_marks_resolver_unhealthy_instead_of_aborting_the_check(self):
        import dns.resolver

        with patch('dns.resolver.Resolver.resolve', side_effect=dns.resolver.YXDOMAIN()):
            self.assertEqual(resolver_health('1.1.1.1'), {
                'healthy': False, 'positive': 'inconclusive', 'negative': 'inconclusive',
            })

    def test_conflicting_active_and_dead_records_stop_before_probing(self):
        import lifecycle

        row = {'kind': 'domain', 'value': 'test.invalid'}
        active = {'domain:test.invalid': dict(row, status='active')}
        dead = {'domain:test.invalid': dict(row, status='dead')}
        with (patch('lifecycle.snapshot_domains', return_value=set()),
              patch('lifecycle.read_jsonl', side_effect=[active, dead]),
              patch('lifecycle.load_rows', return_value=[]),
              patch('lifecycle.resolver_health', side_effect=AssertionError('unexpected health check')),
              patch('lifecycle.write_if_changed') as write):
            with self.assertRaisesRegex(ValueError, 'domain:test.invalid'):
                lifecycle.main()
            write.assert_not_called()

    def test_duplicate_observation_dates_cannot_supply_two_failures(self):
        record = dict(domain='test.invalid', first_failure_at='2026-12-01', failure_streak=10,
                      qualified_at='2026-12-10',
                      last_checked_at='2026-12-16', observation_failures=2,
                      observations=[{'date': '2026-12-13'}, {'date': '2026-12-13'}])
        with (patch.object(Path, 'exists', return_value=True),
              patch.object(Path, 'read_text', return_value=json.dumps(record))):
            with self.assertRaisesRegex(ValueError, 'temporary.jsonl:1.*observation'):
                read_jsonl(Path('temporary.jsonl'))

    def test_dead_rechecks_are_neither_new_failures_nor_pending_retirements(self):
        rows = {str(i): dict(status='dead', last_result='fail', observations=[{}, {}, {}])
                for i in range(100)}
        rows['pending'] = dict(status='temporary', last_result='fail', observations=[{}, {}])
        outcomes = {key: ('fail', []) for key in rows}
        self.assertEqual(held_retirements(outcomes, rows), (set(), None))

    def test_invalid_failure_dates_cannot_qualify_for_retirement(self):
        row = dict(domain='test.invalid', first_failure_at='2026-12-01', last_result='fail',
                   last_checked_at='2026-12-09', failure_streak=9, observations=[])
        for change in (dict(first_failure_at='2026-12-05'), dict(failure_streak=11),
                       dict(failure_streak=10, qualified_at='2026-12-09')):
            with (self.subTest(change=change), patch.object(Path, 'exists', return_value=True),
                  patch.object(Path, 'read_text', return_value=json.dumps(row | change)),
                  self.assertRaisesRegex(ValueError, 'temporary.jsonl:1.*failure')):
                read_jsonl(Path('temporary.jsonl'))

    def test_lifecycle_10_plus_3_6_9(self):
        rec = self.failed_days(range(1, 11))
        self.assertEqual(rec['failure_streak'], 10)
        self.assertEqual(rec['next_check_at'], '2026-12-13')
        for day in (13, 16, 19):
            rec, dead = fail_record('test.invalid', rec, dt.date(2026, 12, day), 'NXDOMAIN')
            self.assertEqual(dead, day == 19)
        self.assertEqual(rec['observation_failures'], 3)

    def test_classification_accountability(self):
        state = Path(__file__).resolve().parents[1] / '.ruleset'
        classification_path = state / 'classification-report.json'
        manifest_path = state / 'manifest.json'
        dispositions_path = state / 'source-dispositions.json'
        if not all(path.exists() for path in (classification_path, manifest_path, dispositions_path)):
            self.skipTest('Classification reports unavailable')

        def canonical(name):
            return set((state / 'canonical' / (name + '.canonical.txt')).read_text('utf-8').splitlines())

        report = json.loads(classification_path.read_bytes())
        manifest = json.loads(manifest_path.read_bytes())
        dispositions = json.loads(dispositions_path.read_bytes())
        shrink_path = state / 'classification-shrink-report.json'
        if shrink_path.exists():
            shrink = json.loads(shrink_path.read_bytes())
            self.assertEqual(shrink.get('status'), 'passed', 'classification attempted an unreviewed shrink')
            self.assertEqual(shrink.get('removed_facts', 0), 0, 'canonical facts were removed by classification')
        by_name = {row['name']: row for row in manifest}

        def require_domains(name, minimum=1):
            self.assertGreaterEqual(by_name.get(name, {}).get('domain_rules', 0), minimum, name)

        self.assertEqual(len(dispositions), report['source_tags'], 'some upstream files lack a disposition')
        self.assertFalse(report.get('category_member_build_failures'), 'a named category member failed classification')
        empty = report.get('empty_items', [])
        self.assertFalse([row for row in empty if row.get('reason_code') in {
            'unexplained-empty', 'source-present-unresolved'}], 'unaccounted source-backed empty ruleset')
        require_domains('BBC')
        self.assertEqual(by_name['Apple Intelligence']['categories'], ['AI Intl'])
        require_domains('Alibaba Cloud')
        self.assertNotIn('Alibaba Cloud', {row['name'] for row in empty})
        require_domains('Character AI', 2)
        self.assertLessEqual({'DOMAIN,character.ai', 'DOMAIN,support.character.ai'}, canonical('Character AI'))
        status = next((x for x in report.get('requested_status', []) if x.get('output_name') == 'Character AI'), {})
        self.assertEqual(status.get('status'), 'generated')
        self.assertGreaterEqual(status.get('portable_rules', 0), 2)
        self.assertNotIn('DOMAIN-SUFFIX,alibabacloud.com', canonical('China-Native'))
        region_exceptions = report.get('source_region_exceptions', [])
        self.assertEqual(sum(r.get('value') not in {'qq.com', 'weibo.com'} for r in region_exceptions), 4)
        self.assertLessEqual({'qq.com', 'weibo.com'}, {r['value'] for r in region_exceptions})
        for name, host in [('QQ', 'qq.com'), ('Tencent', 'qq.com'), ('Weibo', 'weibo.com'), ('Sina', 'weibo.com')]:
            self.assertIn('DOMAIN-SUFFIX,' + host, canonical(name), name)
        wechat = canonical('WeChat')
        self.assertLessEqual({
            'DOMAIN-SUFFIX,wechat.com', 'DOMAIN-SUFFIX,weixin.com', 'DOMAIN,weixin.qq.com',
            'DOMAIN,api.weixin.qq.com', 'DOMAIN,mp.weixin.qq.com', 'DOMAIN,open.weixin.qq.com',
            'DOMAIN,api.mch.weixin.qq.com', 'DOMAIN,api2.mch.weixin.qq.com', 'DOMAIN,pay.weixin.qq.com',
            'DOMAIN-SUFFIX,wechatpay.cn',
        }, wechat)
        self.assertNotIn('DOMAIN-SUFFIX,weixinbridge.com', wechat)
        self.assertNotIn('DOMAIN-SUFFIX,weixin110.qq.com', wechat)
        for name in ('Qwen Intl', 'Alibaba Model Studio Intl', 'Kimi Intl', 'Z.ai', 'MiniMax Intl',
                     'Tencent Hunyuan Intl', 'BytePlus ModelArk', 'Baidu Qianfan Intl', 'StepFun Intl', 'Kling AI Intl'):
            require_domains(name)
            self.assertIn('AI Intl', by_name[name]['categories'], name)
        for name in ('Tencent Hunyuan', 'Baidu Qianfan', 'StepFun'):
            self.assertIn('China-Native', by_name[name]['categories'], name)
        for name in ('DeepSeek Global', 'ByteDance Seed', 'Baidu ERNIE', 'Kling AI Media', 'Tencent Hunyuan Shared'):
            self.assertEqual(by_name[name]['categories'], ['Standalone'], name)
        alibaba_cloud = canonical('Alibaba Cloud')
        for host in ('account-cn.alibabacloud.com', 'api.alibabacloud.com', 'cn.alibabacloud.com', 'status.alibabacloud.com'):
            self.assertIn('DOMAIN,' + host, alibaba_cloud)
        self.assertEqual(by_name['Bahamut']['categories'], ['Games Intl', 'Media Intl'])
        for category in ('AI Intl', 'Games Intl', 'News Intl', 'Media Intl', 'Social Intl', 'Payments Intl', 'Crypto', 'Banks'):
            require_domains(category)
        catalog = json.loads((state / 'registry' / 'business-catalog.json').read_bytes())
        for item in catalog['functional_categories']:
            require_domains(item['name'])
        brands = {item['name']: item for item in catalog['brands']}
        self.assertLessEqual({'Google', 'Apple', 'Amazon', 'Microsoft', 'Meta', 'NVIDIA', 'Cloudflare'}, brands.keys())
        folded_names = {name.casefold() for name in by_name}
        for name, brand in brands.items():
            require_domains(name)
            self.assertIn('Brand Bundles', by_name[name]['categories'], name)
            self.assertNotIn((name + ' all').casefold(), folded_names)
            for member in brand['members']:
                require_domains(member)
        for product in catalog['products']:
            require_domains(product['name'])
        self.assertIn('YouTube Music', brands['Google']['members'])
        self.assertIn('Media Intl', by_name['YouTube Music']['categories'])
        self.assertNotIn('Google Music', by_name)
        self.assertIn('DOMAIN-SUFFIX,accounts.google.com', canonical('Google Account'))
        self.assertIn('DOMAIN-SUFFIX,drive.google.com', canonical('Google Drive'))
        self.assertIn('DOMAIN,www.google.com', canonical('Google Search'))
        coverage = json.loads((state / 'brand-coverage.json').read_bytes())
        products = {}
        for item in coverage['brands']:
            products.setdefault(item['name'], set(item['products']))
        self.assertEqual(set(products), set(brands))
        apple_detail = {'App Store', 'Siri', 'TestFlight', 'Apple Pay', 'Apple Maps', 'Apple Account',
                        'FaceTime', 'iMessage', 'HomeKit', 'Shazam', 'Apple Podcasts', 'APNs'}
        self.assertLessEqual(apple_detail, products['Apple'])
        self.assertFalse({'Gemini', 'Google Gemini', 'Messenger'} & by_name.keys())
        self.assertIn('AI Intl', by_name['Google AI']['categories'])
        self.assertIn('Google AI', products['Google'])
        for service in ('Telegram', 'WhatsApp', 'Slack', 'Discord', 'LINE', 'Facebook Messenger'):
            self.assertLessEqual({'Communication', 'Social Intl'}, set(by_name[service]['categories']), service)
        self.assertEqual(by_name['TikTok']['categories'], ['Media Intl'])
        self.assertEqual(by_name['JPMorgan Chase US']['categories'], ['Banks'])
        require_domains('Airwallex')
        self.assertEqual(by_name['Airwallex']['categories'], ['Payments Intl'])
        self.assertIn('DOMAIN-SUFFIX,airwallex.com', canonical('Airwallex'))
        require_domains('AppleUpdate')
        apple_update = canonical('AppleUpdate')
        for host in ('appldnld.apple.com', 'gdmf.apple.com', 'mesu.apple.com', 'xp.apple.com'):
            self.assertIn('DOMAIN-SUFFIX,' + host, apple_update)
            self.assertNotIn('DOMAIN,' + host, apple_update)
        self.assertIn('DOMAIN,ns.itunes.apple.com', apple_update)
        self.assertIn('Alipay MO', by_name)
        self.assertNotIn('Alipay Macau', by_name)
        self.assertIn('Princess Connect JP', by_name)
        self.assertNotIn('Princess Connect Japan', by_name)
        self.assertNotIn('ClawHub China', by_name)
        from review import load as load_reviews
        global_direct = {r['name'] for r in load_reviews() if r.get('action') == 'approve'
                         and r.get('category') == 'Foreign Direct' and r.get('scope') == 'global'}
        for item in manifest:
            name = item['name']
            if 'Foreign Direct' in item.get('categories', []) and name not in ('Foreign Direct', 'China'):
                self.assertTrue(name.endswith(' CN') or name in global_direct, name)


if __name__ == '__main__':
    unittest.main()
