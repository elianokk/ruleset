import json
from pathlib import Path
import shutil
import subprocess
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
from classification_guard import _current_covers, parse_canonical_lines
from pcdn import Rules


def canonical(name):
    source = ROOT / f'.ruleset/canonical/{name}.canonical.txt'
    return parse_canonical_lines(source.read_text('utf-8-sig').splitlines(), source=source, shorthand=False)


def mihomo_profile():
    return yaml.safe_load((ROOT / 'Profiles/mihomo config.yaml').read_bytes())


class PublicationPolicyTests(unittest.TestCase):
    def test_region_brand_and_external_list_cannot_exempt_a_block(self):
        from business_allow import verified_service_hosts
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'registry').mkdir()
            (root / 'registry/normal-services.json').write_text('[]')
            facts = {'China-Native': [['exact', 'region.example', {'source': 'geolocation-cn'}]],
                     'Product': [['exact', 'list.example', {'source': 'external-approved',
                                  'repository': 'example/collection', 'url': 'https://github.com/example/collection',
                                  'decision': 'list membership'}],
                                 ['exact', 'brand.example', {'source': 'brand', 'url': 'https://brand.example'}],
                                 ['exact', 'service.example', {'source': 'reviewed-service',
                                                               'url': 'https://product.example/help'}]]}
            (root / 'all-facts.json').write_text(json.dumps(facts))
            with patch('business_allow.STATE', root):
                protected = verified_service_hosts()
            self.assertEqual({h for h in protected if h.endswith('.example')}, {'service.example'})

    def test_every_matching_rule_is_removed_before_compaction_and_cache_reuse(self):
        from business_allow import exclude_from_blocking
        rules = Rules('DOMAIN,api.example.org\nDOMAIN-SUFFIX,example.org\nDOMAIN-KEYWORD,api.\n'
                      'DOMAIN-WILDCARD,a?i.example.org\nDOMAIN-REGEX,^api[.]example[.]org$\n'
                      'DOMAIN,track.api.example.org\nDOMAIN-WILDCARD,p2p*.example.org')
        self.assertTrue(rules.matches('api.example.org'))
        removed = exclude_from_blocking(rules, set(), exact_hosts={'api.example.org'})
        self.assertEqual({r['kind'] for r in removed}, set(rules.values))
        self.assertFalse(rules.matches('api.example.org'))
        self.assertTrue(rules.matches('track.api.example.org'))
        self.assertTrue(rules.matches('p2p42.example.org'))
        self.assertFalse(exclude_from_blocking(rules, set(), exact_hosts={'api.example.org'}))

    def test_removed_matcher_is_not_rewritten_into_a_new_sibling_block(self):
        for source in ('DOMAIN-KEYWORD,cdn.example.com', r'DOMAIN-REGEX,cdn\.example\.com'):
            with self.subTest(source=source):
                rules = Rules(source + '\nDOMAIN,ad.cdn.example.com\nDOMAIN-SUFFIX,p2p.cdn.example.com')
                removed = blocking.filter_group(rules, {'other.test'}, {'cdn.example.com.service.test'})
                self.assertEqual(len(removed), 1)
                self.assertEqual(removed[0]['protected_domains'], ['cdn.example.com.service.test'])
                self.assertFalse(rules.matches('media.cdn.example.com'))
                self.assertTrue(rules.matches('ad.cdn.example.com'))
                self.assertTrue(rules.matches('stream.p2p.cdn.example.com'))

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
                                                        'Trackers': {'foo.protected.test', 'pixel.test'}}, exact_hosts=set())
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
                    self.assertFalse(rules.matches(prefix+'protected.test'), name)

    def test_ads_rejects_business_overlaps_including_parent_expansion(self):
        allowed = {'ads.example.com', 'nested.ads.example.com'}
        for bad in ('DOMAIN,ads.example.com', 'DOMAIN-SUFFIX,example.com',
                    'DOMAIN-SUFFIX,ads.example.com\nDOMAIN-SUFFIX,example.com'):
            rules = Rules(bad)
            output = {k: sorted(rules.values[t]) for k, t in [('domain','DOMAIN'), ('domain_suffix','DOMAIN-SUFFIX')] if rules.values[t]}
            with self.assertRaises(BuildError):
                policy_guard.verify_group('Ads', rules, output, allowed, allowed)
        rules = Rules('DOMAIN,other.example.com')
        policy_guard.verify_group('Ads', rules, {'domain': ['other.example.com']}, allowed)

    def test_mandatory_host_never_requires_optional_allow(self):
        for name in ('Ads', 'pcdn', 'Privacy'):
            with self.subTest(name=name), self.assertRaises(BuildError):
                policy_guard.verify_group(name, Rules('DOMAIN-SUFFIX,googletagmanager.com'),
                                          {'domain_suffix': ['googletagmanager.com']}, {'googletagmanager.com'})

    def test_business_subtree_is_checked_against_all_quantumult_x_ads_rules(self):
        import verify
        allow = ['host-suffix,business.test,direct']
        for rule in ('host,custom.business.test,reject', 'host-suffix,ads.business.test,reject',
                     'host-wildcard,ad?.business.test,reject', 'host-keyword,business,reject'):
            with self.subTest(rule=rule), patch.object(verify, 'lines', side_effect=[[rule], allow]):
                with self.assertRaisesRegex(RuntimeError, 'Ads blocks'):
                    verify.verify_business_order({'business.test': 'direct'})
        with patch.object(verify, 'lines', side_effect=[['host,ads.unrelated.test,reject'], allow * 2]):
            with self.assertRaisesRegex(RuntimeError, 'duplicate'):
                verify.verify_business_order({'business.test': 'direct'})

    def test_quantumult_rejects_wrong_business_and_ad_actions(self):
        import verify

        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(verify, 'ROOT', folder))
        qx = folder / 'Quantumult-X'
        qx.mkdir()
        for action, allow, reason in [('direct', 'direct', 'Ads rule'), ('reject', 'proxy', 'business route')]:
            (qx / 'Ads.list').write_text('host,ads.example,' + action)
            (qx / 'Business Allow.list').write_text('host-suffix,shop.example,' + allow)
            with self.subTest(action=action), self.assertRaisesRegex(RuntimeError, reason):
                verify.verify_business_order({'shop.example': 'direct'})

    def test_subscription_example_requires_an_active_ads_rule_and_the_reviewed_order(self):
        from verify import verify_qx_example

        allow = '# https://example/Business%20Allow.list, tag=Business Allow'
        ads = 'https://example/Ads.list, tag=Ads, force-policy=reject'
        foreign = 'https://example/Foreign%20Direct.list, tag=Foreign Direct'
        china = 'https://example/China.list, tag=China'
        verify_qx_example([allow, ads, foreign, china], 'Ads')
        for lines, reason in [
            ([allow[2:], ads, foreign, china], 'optional'),
            ([allow + ', force-policy=direct', ads, foreign, china], 'optional'),
            ([allow, '  # ' + ads, foreign, china], 'enabled'),
            ([allow, '; ' + ads, foreign, china], 'exactly one Ads'),
            ([allow, '// ' + ads, foreign, china], 'exactly one Ads'),
            ([allow, ads + ', enabled=false', foreign, china], 'enabled'),
            ([allow, ads.replace('Ads.list', 'Ads.txt'), foreign, china], 'Invalid Quantumult X subscription'),
            ([ads, allow, foreign, china], 'before'),
            ([allow, ads + '-drop', foreign, china], 'enabled'),
            ([allow, ads, ads.replace('Ads.list', '%41ds.list'), foreign, china], 'exactly one Ads'),
            ([allow, ads, ads, foreign, china], 'exactly one Ads'),
            ([allow, ads, china, foreign], 'before'),
            ([allow, ads, china], 'exactly one Foreign'),
        ]:
            with self.subTest(lines=lines), self.assertRaisesRegex(RuntimeError, reason):
                verify_qx_example(lines, 'Ads')

    def test_enabling_optional_business_rules_selects_the_reviewed_route_before_ads(self):
        from quality_report import qx_subscriptions, matches

        example = (ROOT / 'Quantumult-X/订阅示例.conf').read_text('utf-8')
        enabled = [line.removeprefix('# ') if '/Business%20Allow.list,' in line else line
                   for line in example.splitlines()]
        order = [name for name, _, active, _ in qx_subscriptions(enabled) if active]
        self.assertLess(order.index('Business Allow'), order.index('Ads'))
        scopes = {name: set() for name in order}
        scopes['Business Allow'] = {('suffix', 'shop.example')}
        scopes['Ads'] = {('suffix', 'ads.example')}
        scopes['China'] = {('suffix', 'example')}
        self.assertEqual(matches(scopes, order, 'api.shop.example')[0], 'Business Allow')
        self.assertEqual(matches(scopes, order, 'api.ads.example')[0], 'Ads')

    def test_nested_business_route_must_win_before_its_parent(self):
        import verify
        policies = {'example.com': 'direct', 'login.example.com': 'proxy'}
        parent, child = 'host-suffix,example.com,direct', 'host-suffix,login.example.com,proxy'
        ads = ['host-suffix,other.com,reject']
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

    def test_publication_modes_cannot_bind_a_skipped_or_icon_only_run(self):
        workflow = yaml.safe_load((ROOT / '.github/workflows/build-and-publish.yml').read_bytes())
        steps = workflow['jobs']['build']['steps']
        named = {s['id']: s for s in steps if 'id' in s}
        self.assertEqual(named['daily']['env']['BEFORE_SHA'], '${{ github.event.before }}')
        for step in steps:
            if any(tool in step.get('run', '') for tool in ('tools/verify.py', 'daily_refresh.py record',
                                                           'tools/build.py', 'tools/geo.py', 'tools/sync.py')):
                self.assertEqual(step['if'], "steps.daily.outputs.mode == 'full'")
        self.assertEqual(named['icons']['if'], "steps.daily.outputs.mode == 'icons'")
        self.assertEqual(named['publish']['if'],
                         "steps.record.outcome == 'success' || steps.icons.outcome == 'success'")
        bind = next(s for s in steps if 'daily_refresh.py bind' in s.get('run', ''))
        self.assertIn("steps.record.outcome == 'success'", bind['if'])
        self.assertIn("steps.publish.outputs.published_sha != ''", bind['if'])
        self.assertEqual(bind['env']['PUBLISHED_SHA'], '${{ steps.publish.outputs.published_sha }}')

    def test_publication_check_reads_main_and_its_parent_without_write_access(self):
        workflow = yaml.safe_load((ROOT / '.github/workflows/check-publication.yml').read_bytes())
        self.assertEqual(workflow['permissions'], {'contents': 'read', 'actions': 'read'})
        checkout, check = workflow['jobs']['check']['steps']
        self.assertEqual(checkout['with']['ref'], 'main')
        self.assertGreaterEqual(checkout['with']['fetch-depth'], 2)
        self.assertFalse(checkout['with']['persist-credentials'])
        self.assertIn('tools/daily_refresh.py check', check['run'])
        self.assertFalse(check.get('continue-on-error'))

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

    def test_115_upload_uses_only_its_reviewed_storage_host(self):
        from service_policy import ENDPOINTS, REVIEWED_DOMESTIC_CLOUD_HOSTS
        host = 'fhnfile.oss-cn-shenzhen.aliyuncs.com'
        self.assertIn(host, REVIEWED_DOMESTIC_CLOUD_HOSTS)
        sources = [row for row in ENDPOINTS if row['name'] == '115' and host in row['hosts']]
        self.assertEqual([row['category'] for row in sources], ['China-Native'])
        self.assertNotIn('oss-cn-shenzhen.aliyuncs.com', REVIEWED_DOMESTIC_CLOUD_HOSTS)
        self.assertNotIn('aliyuncs.com', REVIEWED_DOMESTIC_CLOUD_HOSTS)

    def test_oss_direct_scope_is_pinned_to_mainland_endpoints(self):
        from service_policy import MAINLAND_OSS_SUFFIXES
        self.assertEqual(sum(h.endswith('.aliyuncs.com') for h in MAINLAND_OSS_SUFFIXES), 57)
        for label in ('oss-cn-shenzhen', 'oss-cn-beijing', 'oss-cn-shanghai', 'oss-cn-guangzhou',
                      'oss-cn-hangzhou', 'oss-cn-wuhan-lr', 'cn-shenzhen.oss', 'oss-rg-china-mainland'):
            self.assertIn(label + '.aliyuncs.com', MAINLAND_OSS_SUFFIXES)
        for label in ('oss-cn-hongkong', 'cn-hongkong.oss', 'oss-cn-hongkong-internal', 'oss-cn-nanjing',
                      'oss-us-west-1', 'oss-accelerate', 'oss-accelerate-overseas', 'oss', 'oss-enet'):
            self.assertNotIn(label + '.aliyuncs.com', MAINLAND_OSS_SUFFIXES)
        self.assertNotIn('aliyuncs.com', MAINLAND_OSS_SUFFIXES)

    def test_storage_regions_are_scoped_to_the_named_providers(self):
        from service_policy import MAINLAND_OSS_SUFFIXES, STORAGE_EXCLUDED, STORAGE_ROOTS, covers_storage_tenant
        tenant = 'prodpublic-1253428821.cos.ap-guangzhou.myqcloud.com'
        self.assertTrue(covers_storage_tenant('Tencent', tenant))
        self.assertFalse(covers_storage_tenant('Tencent Music', tenant))
        self.assertFalse(covers_storage_tenant('115', 'other.oss-cn-shenzhen.aliyuncs.com'))
        self.assertFalse(covers_storage_tenant('Tencent', 'fakecos.ap-guangzhou.myqcloud.com'))
        self.assertLessEqual({'tos-cn-beijing.volces.com', 'nos-eastchina1.126.net',
                              'obs.cn-north-4.myhuaweicloud.com', 'cos.ap-shanghai.myqcloud.com',
                              'gz.bcebos.com', 'cn-bj.ufileos.com'}, MAINLAND_OSS_SUFFIXES)
        self.assertFalse(MAINLAND_OSS_SUFFIXES & (STORAGE_ROOTS | STORAGE_EXCLUDED))

    def test_storage_rejects_shared_and_overseas_input(self):
        from service_policy import STORAGE, storage_facts
        sample = STORAGE[0]
        for host in ('aliyuncs.com', 'oss-cn-hongkong.aliyuncs.com', 'oss-accelerate.aliyuncs.com',
                     'oss-cn-shenzhen.aliyuncs.com.evil.invalid', 'other.oss-us-west-1.aliyuncs.com'):
            with self.subTest(host=host), self.assertRaises(ValueError):
                list(storage_facts([{**sample, 'regions': {'深圳': [host]}}]))

    def test_google_ai_keeps_local_api_suffixes_in_both_subscriptions(self):
        endpoints = ('aicode', 'aida', 'aisandbox-pa', 'geller-pa', 'generativelanguage',
                     'labstailwind.pa', 'proactivebackend-pa', 'robinfrontend-pa')
        # An older upstream snapshot already contains the suffixes. Check the
        # local decision independently so stale output cannot hide its loss.
        expected = {('suffix', endpoint + '.googleapis.com') for endpoint in endpoints}
        approved = json.loads((ROOT / '.ruleset/registry/external-approved.json').read_bytes())
        retained = {(row['kind'], row['value']) for row in approved
                    if row['name'] == 'Google AI' and row['category'] == 'AI Intl'
                    and row.get('source_file') == 'data/google-deepmind' and row.get('commit')}
        self.assertEqual(retained, expected)
        for name in ('Google AI', 'AI Intl'):
            actual = {(kind, host) for kind, host in canonical(name) if kind == 'suffix'
                      and (host == 'googleapis.com' or host.endswith('.googleapis.com'))}
            self.assertEqual(actual, expected, name)

    def test_google_brand_requires_every_reviewed_regional_suffix(self):
        from build import BUSINESS_CATALOG
        from service_policy import GOOGLE_REGIONS, verify_google_regions
        google = next(b for b in BUSINESS_CATALOG['brands'] if b['name'] == 'Google')
        anchors = {(r['kind'], r['value']) for r in google['hosts'] if r.get('preserve_in_brand')}
        self.assertLessEqual({('exact', 'accounts.google.com'), ('exact', 'www.google.com.hk')}, anchors)
        self.assertEqual(len(GOOGLE_REGIONS), 187)
        self.assertLessEqual({'google.com', 'google.com.hk', 'google.co.jp', 'google.co.uk', 'google.cn'},
                             set(GOOGLE_REGIONS))
        scope = {('suffix', d) for d in GOOGLE_REGIONS}
        verify_google_regions(scope)
        with self.assertRaisesRegex(ValueError, 'google.co.jp'):
            verify_google_regions(scope - {('suffix', 'google.co.jp')} | {('exact', 'google.co.jp')})
        for extra in ('co.jp', 'com.jp', 'google.com.jp', 'google.co.jp.invalid', 'notgoogle.co.jp'):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                verify_google_regions(scope | {('suffix', extra)})

    def test_google_region_boundaries(self):
        from service_policy import GOOGLE_REGIONS
        scope = {('suffix', d) for d in GOOGLE_REGIONS}
        for root in GOOGLE_REGIONS:
            for host in (root, 'www.' + root, 'nested.test.' + root):
                self.assertTrue(_current_covers('exact', host, scope), host)
            for host in ('not' + root, root + '.invalid', 'www.' + root + '.invalid'):
                self.assertFalse(_current_covers('exact', host, scope), host)

    def test_profiles_keep_bilibili_reporting_blocked_when_external_ads_lacks_both_hosts(self):
        rules = mihomo_profile()['rules']
        loon = (ROOT / 'Profiles/Loon Profile.lcf').read_text('utf-8').splitlines()
        local = loon[loon.index('[Rule]') + 1:loon.index('FINAL,兜底策略')]
        for host in ('data.bilibili.com', 'dataflow.biliapi.com'):
            self.assertIn(f'DOMAIN,{host},Ads', rules[:rules.index('RULE-SET,China,DIRECT')])
            self.assertIn(f'DOMAIN,{host},REJECT', local)
            self.assertFalse(any(rule.startswith(f'DOMAIN-SUFFIX,{host},') for rule in rules + local))

    def test_profiles_route_joybuy_root_between_blockers_and_china(self):
        rules = mihomo_profile()['rules']
        entry = rules.index('DOMAIN,joybuy.es,国际电商')
        for name in ('pcdn', 'Privacy', 'Ads'):
            self.assertLess(rules.index(f'RULE-SET,{name},{name}'), entry)
        self.assertEqual(rules[entry + 1], 'DOMAIN,joybuy.es,REJECT')
        self.assertLess(entry + 1, rules.index('RULE-SET,China,DIRECT'))
        self.assertFalse(any(r.startswith('DOMAIN-SUFFIX,joybuy.es,') for r in rules))
        self.assertEqual(canonical('JoyBuy'), {('exact', 'joybuy.es')})
        self.assertIn(('exact', 'joybuy.es'), canonical('E-commerce'))
        for name in ('JD', 'China', 'China-Native'):
            self.assertIn(('suffix', 'joybuy.es'), canonical(name))

        loon = (ROOT / 'Profiles/Loon Profile.lcf').read_text('utf-8').splitlines()
        remote = loon[loon.index('[Remote Rule]') + 1:]
        base = 'https://raw.githubusercontent.com/elianokk/ruleset/main/Loon/'
        entry = remote.index(base + 'JoyBuy.lsr,policy=国际电商,tag=JoyBuy,enabled=true')
        for name in ('pcdn', 'Privacy', 'Ads'):
            self.assertTrue(any(f',tag={name},enabled=true' in line for line in remote[:entry]))
        self.assertLess(entry, remote.index(base + 'China.lsr,policy=DIRECT,tag=China,enabled=true'))

    def test_mihomo_uses_china_and_google_subscriptions_before_fallback(self):
        from service_policy import verify_google_regions
        config = mihomo_profile()
        rules, providers = config['rules'], config['rule-providers']
        for name in ('China', 'Google'):
            self.assertEqual(providers[name]['behavior'], 'domain')
            self.assertTrue(providers[name]['url'].endswith(f'/Mihomo/{name}.mrs'))
        china = rules.index('RULE-SET,China,DIRECT')
        google = rules.index('RULE-SET,Google,Google')
        self.assertLess(china, google)
        self.assertLess(rules.index('RULE-SET,AI Intl,国际AI'), google)
        self.assertEqual(rules[google + 1], 'RULE-SET,Google,REJECT')
        self.assertLess(google, rules.index('NETWORK,TCP,兜底策略'))
        china_scope = canonical('China')
        for host in ('uplb.115.com', 'up-file.115.com', 'fhnfile.oss-cn-shenzhen.aliyuncs.com'):
            self.assertTrue(_current_covers('exact', host, china_scope), host)
            self.assertNotIn(f'DOMAIN,{host},DIRECT', rules)
        self.assertFalse(_current_covers('suffix', 'aliyuncs.com', china_scope))
        self.assertFalse(any(r.startswith('DOMAIN-SUFFIX,') and 'aliyuncs.com' in r for r in rules))
        verify_google_regions(canonical('Google'))
        self.assertNotIn('Google Regions', providers)
        self.assertFalse(any('Google Regions' in rule for rule in rules))

    def test_reviewed_entries_do_not_expand_to_unverified_subdomains(self):
        for name, host in [('PayPal', 'paypal-support.com'), ('Payments Intl', 'paypal-support.com'),
                           ('Google', 'googleplus.com')]:
            scope = canonical(name)
            self.assertIn(('exact', 'www.' + host), scope)
            self.assertEqual(_current_covers('exact', host, scope), name == 'Google')
            self.assertFalse(_current_covers('exact', 'other.' + host, scope))
        for name in ('Vercel', 'Developer'):
            scope = canonical(name)
            for host in ('turborepo.dev', 'v0.app'):
                self.assertIn(('exact', host), scope, name)
                self.assertFalse(_current_covers('exact', 'other.' + host, scope), name)
        for name in ('AI Intl', 'Vercel v0'):
            self.assertIn(('suffix', 'v0.app'), canonical(name))

    def test_service_membership_does_not_assign_an_entire_brand_to_china(self):
        native, china = canonical('China-Native'), canonical('China')
        for host in ('aiot-coap.aqara.cn', 'open-cn.aqara.com'):
            self.assertIn(('exact', host), native & china)
        volvo = 'www.volvocars.com.cn'
        self.assertIn(('exact', volvo), canonical('Foreign Direct') & china)
        self.assertFalse(_current_covers('exact', volvo, native))
        for name, host in [('JD Cloud', 'vm.jdcloud-api.com'), ('Kuaishou', 'ppg.kwai-pro.com')]:
            self.assertIn(('exact', host), canonical(name))
            self.assertFalse(_current_covers('exact', host, native | china | canonical('JD')))

    def run_mihomo_override(self, config):
        if not shutil.which('node'):
            self.skipTest('Node.js required to execute the Mihomo override')
        profile = ROOT / 'Profiles/mihomo config.js'
        script = """
            const fs = require('fs');
            const code = fs.readFileSync(process.argv[1], 'utf8');
            const main = new Function('console', code + ';return main')({log() {}});
            const config = JSON.parse(fs.readFileSync(0, 'utf8'));
            process.stdout.write(JSON.stringify(main(config)));
        """
        return json.loads(subprocess.check_output(['node', '-e', script, str(profile)],
                                                 input=json.dumps(config).encode(), timeout=10))

    def test_mihomo_only_keeps_groups_needed_by_surviving_nodes(self):
        generated = self.run_mihomo_override({
            'proxies': [None, {'name': '剩余流量', 'dialer-proxy': 'unused'},
                        {'name': 'HK01', 'dialer-proxy': 'relay'}, {'name': 'JP02'}],
            'proxy-groups': [{'name': 'unused', 'type': 'select', 'proxies': ['剩余流量']},
                             {'name': 'relay', 'type': 'select', 'proxies': ['JP02']}],
        })
        groups = {group['name']: group for group in generated['proxy-groups']}
        self.assertNotIn('unused', list(groups))
        self.assertEqual(groups['relay']['proxies'], ['JP02'])
        self.assertEqual([node['name'] for node in generated['proxies']], ['HK01', 'JP02'])

    def test_mihomo_override_and_yaml_have_same_domain_order(self):
        generated = self.run_mihomo_override([{'name': 'HK01'}])
        expected = mihomo_profile()
        self.assertEqual(generated['rule-providers'], expected['rule-providers'])

        def domain_rules(rules):
            return [rule for rule in rules if not rule.endswith(',no-resolve')]
        self.assertEqual(domain_rules(generated['rules']), domain_rules(expected['rules']))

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
