import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml
import blocking
import block_sources
import dns_policy
import policy_guard
from build import BuildError, ROOT
from business_allow import load, check_retained
from pcdn import Rules, prepare


class PublicationPolicyTests(unittest.TestCase):
    def test_prior_block_and_future_sources_must_yield_to_new_allow(self):
        text = ('DOMAIN-SUFFIX,doubleclick.net\nDOMAIN,ad.doubleclick.net\n'
                'DOMAIN,old.allow.doubleclick.net\nDOMAIN-SUFFIX,child.allow.doubleclick.net\n'
                'DOMAIN-WILDCARD,ads?.allow.doubleclick.net\nDOMAIN-KEYWORD,tracker\n'
                r'DOMAIN-REGEX,^foo|tracker\.allow\.doubleclick\.net$' + '\n'
                r'DOMAIN-REGEX,^p[0-9]+\.unrelated\.example$')
        before = Rules(text)
        self.assertTrue(before.matches('old.allow.doubleclick.net'))
        blocking.filter_group(before, {'allow.doubleclick.net'})
        self.assertTrue(before.matches('ad.doubleclick.net'))
        self.assertTrue(before.matches('p42.unrelated.example'))
        for host in ('allow.doubleclick.net', 'old.allow.doubleclick.net', 'ads3.allow.doubleclick.net',
                     'foo.tracker.allow.doubleclick.net', 'new.child.allow.doubleclick.net'):
            self.assertFalse(before.matches(host), host)

    def test_new_tagged_rules_and_agh_go_through_every_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            data = state/'cache/v2fly/data'
            data.mkdir(parents=True)
            agh = state/'cache/agh-rules-cn'
            agh.mkdir()
            (state/'registry').mkdir()
            (state/'registry/ads-extra.txt').write_text('DOMAIN,old.protected.test\n')
            (agh/'user_rules.yaml').write_text("- '@@||protected.test^$important'\n")
            (agh/'rules.txt').write_text('||log.protected.test^$important\n||analytics.good.test^$important\n')
            (data/'category-ads').write_text('adserver.test\n')
            (data/'category-telemetry').write_text('logserver.test\n')
            (data/'category-httpdns-cn').write_text('dns.test\ndns.protected.test\n')
            (data/'microsoft').write_text('new.test @ads @telemetry\nprotected.test @ads @telemetry\n')
            fake = Rules('DOMAIN,pcdn.test\nDOMAIN-SUFFIX,protected.test\n')
            rows = [{'name':'existing', 'output_name':'existing', 'exact':{'new.test','protected.test'}, 'suffix':set()}]
            with patch.object(blocking, 'STATE', state), patch.object(block_sources, 'STATE', state), \
                 patch('business_allow.STATE', state), patch.object(blocking, 'load', return_value=fake):
                groups, reports = blocking.prepare_all(rows, {'Ads': {'ads.protected.test', 'ad.test'},
                                                        'Trackers': {'foo.protected.test', 'pixel.test'}})
            self.assertEqual(rows[0]['exact'], {'protected.test'})
            self.assertEqual(reports['Ads']['peter_lowe']['net_new'], 1)
            self.assertTrue(groups['Ads'].matches('ad.test'))
            self.assertFalse(groups['Ads'].matches('cdn.ad.test'))
            self.assertTrue(groups['Privacy'].matches('pixel.test'))
            self.assertFalse(groups['Privacy'].matches('ad.test'))
            for name in ('Ads','Telemetry','WinSpy','Privacy'):
                self.assertTrue(groups[name].matches('new.test'), name)
            for name in ('Analytics','Privacy'):
                self.assertTrue(groups[name].matches('analytics.good.test'), name)
            for name, rules in groups.items():
                for prefix in ('', 'log.', 'dns.', 'old.', 'foo.', 'ads.'):
                    self.assertEqual(rules.matches(prefix+'protected.test'), name in {'Ads', 'pcdn'}, name)

    def test_ads_requires_every_business_suffix_without_parent_expansion(self):
        allowed = {'ads.example.com', 'nested.ads.example.com'}
        for bad in ('DOMAIN,ads.example.com', 'DOMAIN-SUFFIX,example.com',
                    'DOMAIN-SUFFIX,ads.example.com\nDOMAIN-SUFFIX,example.com'):
            rules = Rules(bad)
            output = {k: sorted(rules.values[t]) for k, t in [('domain','DOMAIN'), ('domain_suffix','DOMAIN-SUFFIX')] if rules.values[t]}
            with self.assertRaises(BuildError):
                policy_guard.verify_group('Ads', rules, output, allowed, allowed)
        rules = Rules('DOMAIN-SUFFIX,ads.example.com')
        policy_guard.verify_group('Ads', rules, {'domain_suffix':['ads.example.com']}, allowed, allowed)
        self.assertTrue(rules.matches('app.nested.ads.example.com'))
        self.assertFalse(rules.matches('login.example.com'))

    def test_ads_allows_required_host_under_business_suffix(self):
        rules = Rules('DOMAIN-SUFFIX,googletagmanager.com')
        output = {'domain_suffix': ['googletagmanager.com']}
        policy_guard.verify_group(
            'Ads', rules, output, {'googletagmanager.com'}, {'googletagmanager.com'}
        )

    def test_nested_business_route_must_win_before_its_parent(self):
        import verify
        policies = {'example.com': 'direct', 'login.example.com': 'proxy'}
        parent, child = 'host-suffix,example.com,direct', 'host-suffix,login.example.com,proxy'
        ads = ['host-suffix,example.com,reject']
        with patch.object(verify, 'lines', side_effect=[ads, [child, parent]]):
            verify.verify_business_order(policies)
        with patch.object(verify, 'lines', side_effect=[ads, [parent, child]]):
            with self.assertRaisesRegex(RuntimeError, 'precedence'):
                verify.verify_business_order(policies)

    def test_prior_rendered_block_is_rejected_even_if_count_is_equal(self):
        with self.assertRaises(BuildError):
            policy_guard.verify_group('pcdn', Rules('DOMAIN,other.test'),
                                      {'domain':['required.test']}, {'required.test'})
        with self.assertRaises(BuildError):
            policy_guard.verify_group('Privacy', Rules('DOMAIN-SUFFIX,example.com'),
                                      {'domain_suffix':['example.com']}, {'safe.example.com'})

    def test_ordinary_routes_cannot_overlap_privacy(self):
        build = {'rules': [{'name': 'Example'}]}
        blockers = {
            'Ads': Rules('DOMAIN,unrelated.example'),
            'pcdn': Rules('DOMAIN,unrelated.example'),
            'Privacy': Rules('DOMAIN-SUFFIX,tracker.example'),
        }
        with patch.object(policy_guard, 'payload', return_value={'domain_suffix': ['tracker.example']}), \
             patch.object(policy_guard, 'load', return_value=(set(), {})):
            with self.assertRaisesRegex(BuildError, r'Example still exposes Privacy match'):
                policy_guard.verify_ordinary_blocker_exclusions(build, blockers)

    def test_dropped_or_unrecognized_exception_fails_closed(self):
        with self.assertRaises(BuildError):
            check_retained({'keep.test'}, {'domains':['keep.test', 'prior.test']})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'user_rules.yaml'
            for bad in ('- @@||com^', "- '@@||lost.test^$bad'", "- '@@||*.example.com^'", '- ||wrong.test^'):
                path.write_text("- '@@||keep.test^'\n" + bad)
                with self.assertRaises(BuildError):
                    load(path)

    def test_dns_hints_and_bogus_answers_are_never_routing_inputs(self):
        with patch.object(dns_policy,'FILES', {'Google DNS CN':('x',1),'DNS Hijacking':('y',1)}):
            self.assertEqual(dns_policy.parse('Google DNS CN', b'#server=/disabled.test/1.1.1.1\nserver=/ok.test/1.1.1.1'), {'ok.test'})
            self.assertEqual(dns_policy.parse('DNS Hijacking', b'bogus-nxdomain=192.0.2.1'), {'192.0.2.1'})
            with self.assertRaises(BuildError):
                dns_policy.parse('Google DNS CN', b'bogus-nxdomain=192.0.2.1')
            with self.assertRaises(BuildError):
                dns_policy.parse('DNS Hijacking', b'server=/ok.test/1.1.1.1')

    def test_manual_workflow_cannot_skip_verification_or_rebase_unchecked_rules(self):
        workflow = yaml.safe_load((ROOT/'.github/workflows/build-and-publish.yml').read_text('utf-8'))
        triggers = workflow.get('on', workflow.get(True))
        self.assertEqual(triggers['schedule'], [{'cron': '30 19 * * *'}])
        self.assertFalse(workflow['concurrency'].get('cancel-in-progress'))
        steps = workflow['jobs']['build']['steps']
        gate = next(i for i, s in enumerate(steps) if 'daily_refresh.py gate' in s.get('run',''))
        self.assertLess(gate, next(i for i, s in enumerate(steps) if 'python tools/sync.py' in s.get('run','')))
        index = next(i for i, s in enumerate(steps) if 'python tools/verify.py' in s.get('run',''))
        record = next(i for i, s in enumerate(steps) if 'daily_refresh.py record' in s.get('run',''))
        self.assertLess(index, record)
        self.assertLess(record, next(i for i, s in enumerate(steps) if 'git push' in s.get('run','')))
        pin = next(i for i, s in enumerate(steps) if 'python tools/loyalsoldier.py' in s.get('run',''))
        geo = next(i for i, s in enumerate(steps) if 'python tools/geo.py' in s.get('run',''))
        self.assertLess(pin, geo)
        self.assertLess(geo, index)
        self.assertNotIn('run_checks', steps[pin].get('if', ''))
        step = steps[index]
        self.assertNotIn('run_checks', step.get('if',''))
        self.assertFalse(step.get('continue-on-error'))
        publish = next(i for i, s in enumerate(steps) if 'git push' in s.get('run',''))
        self.assertLess(index, publish)
        self.assertNotIn('git pull', steps[publish]['run'])

    def test_shared_services_and_normal_cdn_names_remain_available(self):
        shielded = {'activity.windows.com', 'ads.google.com'}
        rules = Rules('DOMAIN,real.test\nDOMAIN-SUFFIX,windows.com\nDOMAIN-KEYWORD,pcdn\nDOMAIN-KEYWORD,mcdn\nDOMAIN-KEYWORD,hcdn')
        blocking.filter_group(rules, shielded)
        for host in ('ipcdn.apple.com','tripcdn.cn','steamcdn-a.akamaihd.net','twitchcdn.net','assets.activity.windows.com'):
            self.assertFalse(rules.matches(host))
        self.assertTrue(rules.matches('real.test'))

    def test_domestic_cloud_endpoint_allowlist_is_exact_and_source_backed(self):
        from service_policy import REVIEWED_DOMESTIC_CLOUD_HOSTS
        self.assertIn('hunyuan.ap-beijing.tencentcloudapi.com', REVIEWED_DOMESTIC_CLOUD_HOSTS)
        self.assertIn('hunyuan.tencentcloudapi.com', REVIEWED_DOMESTIC_CLOUD_HOSTS)
        self.assertNotIn('tencentcloudapi.com', REVIEWED_DOMESTIC_CLOUD_HOSTS)

    def test_brand_service_can_also_have_a_foreign_direct_route(self):
        from review import apply_domains
        row = {
            'id': 'test-wns', 'kind': 'domain', 'match': 'suffix',
            'value': 'wns.windows.com', 'action': 'approve',
            'name': 'Windows Push Notifications', 'category': 'Foreign Direct',
            'scope': 'global', 'reviewed_at': '2026-12-19',
            'evidence': ['https://learn.microsoft.com/en-us/windows/apps/develop/notifications/push-notifications/firewall-allowlist-config'],
            'reason': 'WNS endpoint requires direct connectivity.',
        }
        facts = {}
        categories = {'Windows Push Notifications': {'Brand Services'}}
        apply_domains(facts, categories, [row])
        self.assertIn(('suffix', 'wns.windows.com'), {tuple(item[:2]) for item in facts['Windows Push Notifications']})
        self.assertIn(('suffix', 'wns.windows.com'), {tuple(item[:2]) for item in facts['Foreign Direct']})
        self.assertIn(('suffix', 'wns.windows.com'), {tuple(item[:2]) for item in facts['China']})
        facts = {'China-Native': [('suffix', 'wns.windows.com', {})]}
        with self.assertRaisesRegex(ValueError, 'opposite-region rule overlaps'):
            apply_domains(facts, categories, [row])
