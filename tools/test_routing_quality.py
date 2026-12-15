import unittest
import tempfile
from pathlib import Path
from ipaddress import ip_network
from unittest.mock import patch

import quality_report
from build import ROOT, BuildError
from dns_policy import DNS_IPS, RESOLVER_ONLY, YANDEX_TLS, DOT
from quality_report import (classify_upstream, check_protection, example_order,
                            ip_intersections, ip_report, reviewed_routes)
from routing_quality import MAIN, overlaps, quarantine, risk


def fact(value, kind='exact', source='upstream'):
    return kind, value, {'source': source}


class RoutingQualityTests(unittest.TestCase):
    def test_parent_exact_is_not_a_suffix_or_a_partial_label(self):
        scopes = {'AI Intl': {('exact', 'example.test'), ('suffix', 'chat.example.test')},
                  'China-Native': {('exact', 'api.example.test'), ('exact', 'notchat.example.test'),
                                   ('exact', 'api.chat.example.test')}}
        self.assertEqual(list(overlaps(scopes)), [('AI Intl', 'China-Native',
                         ('suffix', 'chat.example.test'), ('exact', 'api.chat.example.test'))])

    def test_approval_is_scoped_to_name_category_kind_and_known_brand(self):
        host = 'faceboook.example'
        decision = {'action': 'approve', 'kind': 'domain', 'id': 'case', 'value': host,
                    'match': 'exact', 'category': 'Social Intl', 'name': 'Facebook'}
        facts = {n: [fact(host)] for n in ['Facebook', 'Social Intl', 'VoIP', 'Apple']}
        facts['Facebook'].append(fact(host, 'suffix'))
        facts['Meta'] = [('exact', host, {'source': 'manual-review', 'decision_id': 'case'})]
        facts['Apple'] = facts['Meta'][:]
        held = quarantine(facts, {}, {}, [decision], [{'name': 'Meta', 'products': ['Facebook']}])
        self.assertEqual({(n, rule) for n, rule, *_ in held},
                         {('VoIP', host), ('Apple', host), ('Facebook', '+.' + host)})
        self.assertEqual(facts['Facebook'], [fact(host)])
        self.assertTrue(facts['Meta'])

    def test_new_broad_claim_cannot_erase_existing_domain_or_inherited_scope(self):
        host = 'faceboook.example'
        before = {'Meta.canonical.txt': {('suffix', host)}, 'Facebook.canonical.txt': {('exact', host)}}
        facts = {'Meta': [fact(host, 'suffix')], 'Facebook': [fact(host), fact(host, 'suffix')],
                 'Social Intl': [fact(host, 'suffix')]}
        held = quarantine(facts, before, {}, [])
        self.assertEqual([h[0] for h in held], ['Facebook', 'Social Intl'])
        self.assertEqual(facts['Facebook'], [fact(host)])
        self.assertTrue(facts['Meta'])
        self.assertIsNone(risk('facebook.example'))
        self.assertTrue(risk('support-facebook.example'))
        self.assertTrue(risk('workplace.com'))

    def test_merged_ai_overlap_holds_new_origin_and_not_an_independent_source(self):
        host = 'api.example.test'
        facts = {'Baidu Wenxin': [fact(host)], 'Example Brand': [fact(host)],
                 'Other': [fact(host, source='independent')], 'China-Native': [fact('example.test', 'suffix')]}
        before = {'China-Native.canonical.txt': {('suffix', 'example.test')}}
        held = quarantine(facts, before, {}, [])
        self.assertEqual([h[0] for h in held], ['Baidu Wenxin', 'Example Brand'])
        self.assertTrue(facts['China-Native'])
        self.assertTrue(facts['Other'])

    def test_output_alias_and_compaction_do_not_trigger_false_hold(self):
        facts = {'Media Intl': [fact('example.test', 'suffix'), fact('api.example.test')],
                 'News Intl': [fact('example.test', 'suffix')]}
        allowed = {('Media Intl', 'News-Intl', '+.example.test', '+.example.test'): ('Media Intl', 'review')}
        self.assertFalse(quarantine(facts, {}, allowed, []))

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

    def test_verification_rejects_stale_report_without_repairing_it(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(quality_report, 'audit', return_value={}), \
                patch.object(quality_report, 'markdown', return_value=b'expected'), \
                patch.object(quality_report, 'PAGE', Path(folder) / 'page.md'), \
                patch.object(quality_report, 'REPORT', Path(folder) / 'report.json'):
            quality_report.publish({}, {}, {}, {}, verify=False)
            quality_report.publish({}, {}, {}, {}, verify=True)
            for target in (quality_report.PAGE, quality_report.REPORT):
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
        held = quarantine(facts, previous, {}, [])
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
