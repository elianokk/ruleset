"""Regression tests for classification inputs and published routing boundaries."""
from collections import defaultdict
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import StringIO
from ipaddress import ip_network
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import additions
import brand_review
import build
import catalog_audit
import ip_rules
import review
import routing_quality
import service_map
import service_policy as policy


def write_json(path, data):
    path.write_text(json.dumps(data), encoding='utf-8')


class ClassifierTests(unittest.TestCase):
    def setUp(self):
        self.state = Path(self.enterContext(TemporaryDirectory())) / '.ruleset'
        self.registry = self.state / 'registry'
        self.canon = self.state / 'canonical'
        upstream = self.state / 'cache' / 'v2fly'
        self.data = upstream / 'data'
        for folder in (self.registry, self.canon, self.data):
            folder.mkdir(parents=True)
        write_json(upstream / 'lock.json', dict(repository='test/fixture', commit='a' * 40))
        write_json(self.registry / 'brand-reviews.json', {'groups': []})
        write_json(self.registry / 'requested-services.json', [dict(name='Search', category='News-Intl')])
        write_json(self.registry / 'primary-approved.json', {
            'seed.example': dict(scope='exact_host_only', hosts=['api.seed.example'],
                                 evidence_url='https://seed.example/docs')})
        write_json(self.registry / 'scope-migrations.json', {})
        for tag in ('category-ai-!cn', 'category-games-!cn', 'category-entertainment',
                    'category-entertainment-ru', 'category-social-media-!cn', 'category-cryptocurrency',
                    'category-ai-cn', 'category-companies', 'zoom', 'itunes'):
            (self.data / tag).touch()
        sources = {
            'geolocation-cn': 'include:tencent\nfull:shared.example @cn', 'tencent': 'qq.com',
            'category-cn-expat': 'full:shared.example @!cn', 'category-media': 'include:unportable',
            'unportable': 'keyword:stream', 'search': 'regexp:^search',
            'category-finance': 'include:paypal', 'paypal': 'pay.example\nkeyword:payment',
            'vendor': 'vendor.example', 'local': 'zhipuai.cn\nzhipucn.com\nz.ai',
        }
        for tag, body in sources.items():
            (self.data / tag).write_text(body, encoding='utf-8')
        self.enterContext(patch.dict(os.environ, RULESET_DLC_DIR=str(upstream)))
        self.enterContext(patch.object(routing_quality, 'STATE', self.state))
        self.enterContext(patch.object(review, 'STATE', self.state))
        self.enterContext(patch.object(brand_review, 'REGISTRY', self.registry / 'brand-reviews.json'))
        self.enterContext(patch.object(build, 'snapshot_domains', return_value=set()))
        self.enterContext(patch.object(build, 'LIFECYCLE_EXCEPTIONS', {}))
        self.enterContext(patch.object(build, 'PRESERVED_SERVICES', {}))
        self.enterContext(patch.multiple(policy, STATE=self.state, NORMAL_SERVICES=[], ENDPOINTS=[], STORAGE=[]))
        self.enterContext(patch.object(service_map, 'MAP', service_map.parse_selectors(['Search|Search|search||'])))
        self.enterContext(patch.multiple(
            additions, FOREIGN_CN={}, DOMESTIC_AI={}, DOMESTIC_BRAND_MEMBERS={},
            DOMESTIC_INLINE_PLATFORMS={'Messenger': ['im.qq.com', 'notqq.com']},
            GAME_TAGS={'missing-game': 'Missing Game'},
            EXTRA={'AI Intl': [('Seed', ['absent'], ['seed.example'], 'intl'),
                               ('Zhipu Intl', ['local'], [], 'all')]}))

    def classify(self, brands=(), products=()):
        write_json(self.registry / 'business-catalog.json', dict(
            brands=brands, products=products,
            functional_categories=[dict(name='Finance', sources=['category-finance'])]))
        # Only redirect the script's repository lookup, including its stale-file cleanup.
        script = Path(__file__).resolve().with_name('classify.py')
        resolve = Path.resolve

        def fixture_path(path, *args, **kwargs):
            if path == script:
                return self.state.parent / 'tools' / script.name
            return resolve(path, *args, **kwargs)

        with patch.object(Path, 'resolve', fixture_path), patch.object(sys, 'path', sys.path.copy()), \
                redirect_stdout(StringIO()):
            return runpy.run_path(str(script))

    def test_local_suffix_survives_an_upstream_removal_in_the_target_only(self):
        host = 'reserved.vendor.example'
        with patch.dict(build.LIFECYCLE_EXCEPTIONS, {host: dict(match='suffix', targets=['Vendor'], reason='manual')}):
            result = self.classify(brands=[dict(name='Vendor', source_tag='vendor')])
        self.assertIn(('suffix', host), result['current_canonical']['Vendor.canonical.txt'])
        self.assertFalse(any(('suffix', host) in rules for name, rules in result['current_canonical'].items()
                             if name != 'Vendor.canonical.txt'))

    def test_invalid_catalog_cannot_replace_previous_outputs(self):
        brand = dict(name='Vendor', source_tag='vendor')
        product = dict(name='App', brand='Vendor', tags=['vendor'])
        old = self.canon / 'Vendor.canonical.txt'
        old.write_bytes(b'DOMAIN,previous.example\n')
        for change, products, reason in [
            ({}, [dict(product, brand='Other')], 'App references an unknown brand: Other'),
            ({}, [dict(product, tags=['search'])], 'App has no portable source'),
            ({}, [dict(product, categories=['Unknown'])], 'App: unknown category Unknown'),
            ({'purposes': {'Finance': ['other.example']}}, [], 'missing Vendor service for Finance'),
            ({'members': ['Gone']}, [], 'missing product rules.*Gone'),
            ({'source_tag': 'search'}, [], 'Vendor brand bundle has no portable source'),
        ]:
            with self.subTest(reason=reason), self.assertRaisesRegex(RuntimeError, reason):
                self.classify([brand | change], products)
        with patch.object(additions, 'DOMESTIC_BRAND_MEMBERS', {'Zhipu': ['Missing API']}), \
                self.assertRaisesRegex(RuntimeError, 'Zhipu.*missing reviewed members.*Missing API'):
            self.classify()
        write_json(self.registry / 'external-approved.json', [dict(kind='keyword', value='vendor')])
        with self.assertRaisesRegex(RuntimeError, 'invalid external-approved record.*keyword'):
            self.classify()
        (self.data / 'vendor').write_text('vendor.example\ninvalid:other.example', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'vendor:2 unknown type'):
            self.classify()
        self.assertEqual(old.read_bytes(), b'DOMAIN,previous.example\n')
        self.assertFalse((self.state / 'manifest.json').exists())

    def test_only_reviewed_retirements_allow_stale_file_cleanup(self):
        stale = self.canon / 'Facebook.canonical.txt'
        stale.write_bytes(b'DOMAIN-SUFFIX,workplace.com\nDOMAIN,live.example\n')
        with redirect_stderr(StringIO()), self.assertRaisesRegex(RuntimeError, 'remove existing canonical'):
            self.classify()
        report = json.loads((self.state / 'classification-shrink-report.json').read_bytes())
        self.assertEqual(report['items'][0]['removed'], [dict(kind='exact', value='live.example')])
        self.assertIn(b'live.example', stale.read_bytes())
        stale.write_bytes(b'DOMAIN-SUFFIX,workplace.com\n')
        self.classify()
        self.assertFalse(stale.exists())
        self.assertTrue((self.canon / 'Seed.canonical.txt').is_file())

    def test_unsupported_records_and_approved_seeds_remain_distinguishable(self):
        self.classify()
        report = json.loads((self.state / 'classification-report.json').read_bytes())
        empty = {row['name']: row for row in report['empty_items']}
        self.assertEqual(empty['Search']['reason_code'], 'unsupported-only')
        self.assertEqual(empty['Search']['source_selectors'][0]['tags'], ['search'])
        self.assertEqual(empty['Missing Game']['reason_code'], 'no-source-seed')
        self.assertEqual(empty['Missing Game']['source_selectors'], [])
        statuses = {row['requested_name']: row for row in report['requested_status']}
        self.assertEqual(statuses['unportable']['status'], 'unsupported-only')
        self.assertEqual(statuses['paypal']['unsupported_preview'][0]['raw'], 'keyword:payment')
        self.assertEqual((self.canon / 'Finance.canonical.txt').read_bytes(), b'DOMAIN-SUFFIX,pay.example\n')
        self.assertEqual((self.canon / 'Seed.canonical.txt').read_bytes(), b'DOMAIN,api.seed.example\n')
        dispositions = json.loads((self.state / 'source-dispositions.json').read_bytes())
        row = next(r for r in dispositions if r['source_tag'] == 'unportable')
        self.assertEqual(row['disposition'], 'retained-in-category-aggregate')
        self.assertEqual(row['output_names'], [])

    def test_regional_split_preserves_exact_scope_and_holds_conflicting_hosts(self):
        result = self.classify()
        self.assertEqual((self.canon / 'Zhipu Intl.canonical.txt').read_bytes(), b'DOMAIN,z.ai\n')
        self.assertEqual((self.canon / 'Messenger.canonical.txt').read_bytes(), b'DOMAIN-SUFFIX,im.qq.com\n')
        native = (self.canon / 'China-Native.canonical.txt').read_bytes()
        self.assertIn(b'DOMAIN,zchat.z.ai\n', native)
        self.assertNotIn(b'shared.example', native)
        self.assertEqual([c['conflicting_international'] for c in result['region_conflicts']], ['shared.example'])
        keep = result['keep_domestic_fact']
        self.assertTrue(keep(('exact', 'api.example.cn', {'source': 'manual-review'})))
        self.assertFalse(keep(('suffix', 'aliyuncs.com', {'source': 'alibaba'})))


class DecisionTests(unittest.TestCase):
    domain = dict(id='site', kind='domain', match='exact', value='api.example.org', name='Example',
                  action='approve', category='AI Intl', reviewed_at='2026-12-01',
                  reason='Service API', evidence=['https://example.org/api'])
    asn = dict(domain, id='network', kind='ip', match='asn', value='13335', action='defer')

    def setUp(self):
        state = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(review, 'STATE', state))
        self.path = state / 'registry' / 'review-decisions.json'
        self.path.parent.mkdir()

    def test_reject_corrupt_or_ambiguous_approvals(self):
        write_json(self.path, dict(version=2, decisions=[]))
        with self.assertRaisesRegex(ValueError, 'version=1'):
            review.load()
        for rows, error in [
            ([None], 'must be an object'),
            ([self.domain, dict(self.asn, id='site')], 'duplicate review id.*site'),
            ([dict(self.domain, action='accept')], 'site: kind must be'),
            ([dict(self.domain, value='')], 'site: missing value'),
            ([dict(self.asn, value='0')], 'network: IP decisions'),
            ([dict(self.domain, reason='  ')], 'site: reason is required'),
            ([dict(self.domain, reviewed_at='2026-02-29')], 'site: reviewed_at'),
            ([dict(self.domain, scope='global')], 'site: global direct scope'),
        ]:
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, error):
                write_json(self.path, dict(version=1, decisions=rows))
                review.load()

    def test_unchecked_approval_and_deferred_asn_do_not_imply_publication(self):
        write_json(self.path, dict(version=1, decisions=[self.domain, self.asn]))
        report = review.decisions_report()
        self.assertEqual(report['publication_check'], 'not-run')
        self.assertEqual(report['applied'], [self.domain])
        self.assertEqual(report['deferred'], [self.asn])
        rows = []
        review.apply_ips(rows)
        self.assertEqual(rows, [])

    def test_exact_approval_is_not_inherited_by_a_sibling_or_another_subscription(self):
        write_json(self.path, dict(version=1, decisions=[self.domain, self.asn]))
        self.assertEqual(review.approved_domain_keys(), {('Example', 'exact', 'api.example.org')})
        for name, host in [('Example', 'cdn.example.org'), ('Other', 'api.example.org')]:
            self.assertEqual(review.status_for('domain', 'exact', name, host), 'candidate')
        outputs = [dict(name=name, exact={'api.example.org'}) for name in ('Example', 'AI Intl')]
        self.assertEqual(review.decisions_report(outputs)['publication_check'], 'passed')
        outputs[1]['exact'] = {'cdn.example.org'}
        self.assertEqual(review.decisions_report(outputs)['applied'][0]['target_outputs'], [
            dict(name='Example', present=True), dict(name='AI Intl', present=False)])

    def test_opposite_region_conflicts_respect_dns_label_boundaries(self):
        for match, existing, host in [('exact', 'exact', 'api.example.org'),
                                      ('exact', 'suffix', 'example.org'),
                                      ('suffix', 'exact', 'img.api.example.org'),
                                      ('suffix', 'suffix', 'img.api.example.org')]:
            with self.subTest(match=match, existing=existing):
                write_json(self.path, dict(version=1, decisions=[dict(self.domain, match=match)]))
                prior = (existing, host, {'source': 'upstream'})
                facts, categories = {'China-Native': [prior]}, {}
                with self.assertRaisesRegex(ValueError, 'site: existing opposite-region rule overlaps'):
                    review.apply_domains(facts, categories)
                self.assertEqual(facts, {'China-Native': [prior]})
                self.assertEqual(categories, {})
                neighbor = (existing, 'notapi.example.org', prior[2])
                facts['China-Native'] = [neighbor]
                review.apply_domains(facts, categories)
                self.assertEqual(facts['China-Native'], [neighbor])
                for target in ('Example', 'AI Intl'):
                    self.assertEqual(facts[target][0][:2], (match, 'api.example.org'))

    def test_domain_and_ip_approvals_cannot_reclassify_an_existing_platform(self):
        network = dict(self.domain, id='net', kind='ip', match='cidr', value='8.8.8.0/24',
                       purpose='service-destination')
        write_json(self.path, dict(version=1, decisions=[self.domain, network]))
        facts, categories = {}, {'Example': {'China-Native'}}
        rows = [dict(name='Example', categories=['China-Native'])]
        with self.assertRaisesRegex(ValueError, 'site: platform Example already has a different route'):
            review.apply_domains(facts, categories)
        with self.assertRaisesRegex(ValueError, 'net: IP category conflicts.*Example'):
            review.apply_ips(rows)
        self.assertEqual(facts, {})
        self.assertEqual(rows, [dict(name='Example', categories=['China-Native'])])


class BrandBoundaryTests(unittest.TestCase):
    group = dict(brand='Vercel', source='vercel', kind='domain', attrs=[], values=['example.org'],
                 decision='approved', date='2026-12-01', commit='a' * 40, reason='Official API',
                 evidence=['https://example.org/docs'], hosts=['api.example.org'])

    def test_approval_bound_to_one_brand_and_reviewed_roots(self):
        for change, error in [
            (dict(commit='a' * 39), 'Invalid brand decision'),
            (dict(route='MINI'), 'Invalid product or region: Vercel'),
            (dict(hosts=['api.example.org'] * 2), 'Duplicate host in Vercel'),
            (dict(hosts=['api.example.org', 'notexample.org']), 'outside reviewed roots.*notexample.org'),
        ]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, error):
                brand_review.load({'groups': [self.group | change]})
        index = brand_review.load({'groups': [self.group]})
        with self.assertRaisesRegex(ValueError, 'Invalid reviewed brand: Vercel'):
            brand_review.exact_facts(index, {'Other': []})

    def test_exact_host_cannot_replace_a_suffix_or_create_a_limited_catalog_entry(self):
        for decision, error in [('covered', 'Missing reviewed suffix'), ('limited', 'No catalog hosts')]:
            group = dict(self.group, decision=decision, hosts=[])
            index = brand_review.load({'groups': [group]})
            with self.subTest(decision=decision), self.assertRaisesRegex(ValueError, error + '.*example.org'):
                brand_review.verify_scopes(index, {'Vercel': {('exact', 'example.org')}})

    def test_truncated_selector_cannot_shift_a_region_into_the_domain_column(self):
        with self.assertRaisesRegex(ValueError, 'Invalid service selector: Search'):
            service_map.parse_selectors(['Search|Search|search|intl'])


class ServiceInputTests(unittest.TestCase):
    def test_google_snapshot_requires_both_original_order_and_google_domains(self):
        with patch.object(policy, 'GOOGLE_REGIONS', tuple(reversed(policy.GOOGLE_REGIONS))), \
                self.assertRaisesRegex(ValueError, 'invalid reviewed supported_domains snapshot'):
            list(policy.google_region_facts())
        # A malformed entry must fail even when its checksum is correct.
        regions = ('notgoogle.co.jp',)
        digest = hashlib.sha256(b'.notgoogle.co.jp\n').hexdigest()
        source = dict(policy.GOOGLE_SOURCE, values=list(regions), sha256=digest)
        with patch.multiple(policy, GOOGLE_SOURCE=source, GOOGLE_REGIONS=regions), \
                self.assertRaisesRegex(ValueError, 'invalid regional domain notgoogle.co.jp'):
            list(policy.google_region_facts())

    def test_verified_host_requires_an_existing_service(self):
        row = next(r for r in policy.NORMAL_SERVICES if r.get('targets') == ['Xiaomi'])
        facts = {'Xiaomi': []}
        with patch.object(policy, 'NORMAL_SERVICES', [row]):
            with self.assertRaisesRegex(ValueError, 'Unknown service or invalid exact host: Xiaomi'):
                policy.add_verified_hosts(facts)
            self.assertEqual(facts, {'Xiaomi': []})
            facts['Xiaomi'].append(('suffix', 'mi.com', {'source': 'xiaomi'}))
            policy.add_verified_hosts(facts)
        self.assertEqual(facts['Xiaomi'][-1], ('exact', row['host'], dict(
            source='verified-service', url=row['evidence'], refs=row['ids'], decision=row['reason'])))

    def test_storage_needs_a_documented_region_and_nonempty_host_list(self):
        oss = next(row for row in policy.STORAGE if 'aliyuncs.com' in row['roots'])
        for change, message in [({'source': oss['source'].replace('https:', 'http:')}, 'Incomplete storage evidence'),
                                ({'targets': []}, 'Incomplete storage evidence'),
                                ({'regions': {'深圳': []}}, 'Empty storage region')]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message + ': ' + oss['provider']):
                list(policy.storage_facts([oss | change]))

    def test_shared_endpoint_cannot_grant_direct_access_to_a_whole_cloud(self):
        endpoint = next(e for e in policy.ENDPOINTS if e['name'] == 'Tencent Hunyuan Shared')
        name = endpoint['name']
        for change, message in [
            (dict(evidence=endpoint['evidence'].replace('https:', 'http:')), 'Invalid service or evidence'),
            (dict(hosts=['+.hunyuan.tencentcloudapi.com']), 'Invalid additional endpoint route'),
            (dict(category='China-Native'), 'Invalid endpoint scope'),
            (dict(hosts=['tencentcloudapi.com']), 'Invalid endpoint: tencentcloudapi.com'),
            (dict(hosts=['workers.dev']), 'Invalid endpoint: workers.dev'),
        ]:
            facts = defaultdict(list)
            with self.subTest(change=change), patch.object(policy, 'ENDPOINTS', [endpoint | change]):
                with self.assertRaisesRegex(ValueError, message):
                    policy.route(facts, defaultdict(set), [])
                for target in (name, 'China-Native', 'China'):
                    self.assertFalse(facts.get(target))
        facts, categories = defaultdict(list), defaultdict(set)
        with patch.object(policy, 'ENDPOINTS', [endpoint]):
            # A direct exception for one host cannot mark the entire service as direct.
            mixed = defaultdict(set, {name: {'China-Native'}})
            with self.assertRaisesRegex(ValueError, 'Tencent Hunyuan Shared: Standalone conflicts.*China-Native'):
                policy.route(defaultdict(list), mixed, [])
            policy.route(facts, categories, [])
        self.assertEqual(categories[name], {'Standalone'})
        for target in (name, 'China-Native', 'China'):
            self.assertEqual([f[:2] for f in facts[target] if f[1].endswith('tencentcloudapi.com')],
                             [('exact', 'hunyuan.tencentcloudapi.com')])


class ServiceScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # CI refreshes classification before it rebuilds clients. Keep facts, members and
        # Apple Pay networks from the same batch. Test services without supplemental feeds.
        rows = build.load_rows()
        by_name = {r['name']: r for r in rows}
        apple = [spec for spec in ip_rules.PLATFORM_SOURCES if spec['id'] == 'apple-pay']
        networks, _ = ip_rules.load_platform_cidrs(offline=True, sources=apple)
        cls.apple_cn = networks['Apple CN']
        ip_rules.attach_platform_cidrs(rows, networks)
        build.apply_domestic_routes(rows, by_name, set(), set(), set())
        cls.rows, cls.scopes = [], {}
        for row in build.merge_output_rows(rows):
            name = row['output_name']
            cls.rows.append(dict(name=name, categories=row['categories']))
            exact, suffix = build.subscription_domains(row)
            cls.scopes[name] = ({('exact', h) for h in exact} | {('suffix', h) for h in suffix}
                                | {('ip', net) for net in row.get('ip_cidr', ())})
        cls.facts = json.loads((build.STATE / 'all-facts.json').read_bytes())
        cls.migrations = json.loads((build.STATE / 'registry/scope-migrations.json').read_bytes())
        cls.apple_anchors = by_name['Apple']['preserve_exact']

    def test_ordinary_overlaps_preserve_product_brand_and_category(self):
        for name in ('Google', 'Google AI', 'AI Intl'):
            self.assertIn(('exact', 'www.google.com'), self.scopes[name], name)
        index = brand_review.load()
        self.assertIn('www.mini.ca', brand_review.verify_scopes(index, self.scopes))
        for name in ('BMW', 'MINI'):
            without_host = self.scopes[name] - {('exact', 'www.mini.ca')}
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name + ' must preserve exact host'):
                brand_review.verify_scopes(index, self.scopes | {name: without_host})

    def test_catalog_detects_lost_product_missing_suffix_and_unrelated_tenants(self):
        directory = build.ROOT / 'sing-box'
        catalog_audit.check_routing(directory)
        read_scopes = catalog_audit.read_scopes
        for name, remove, add, error in [
            ('AI Intl', {('exact', 'www.google.com')}, set(), 'AI Intl is missing Google AI'),
            ('Zoom CN', {('suffix', 'zoom.com.cn')}, {('exact', 'zoom.com.cn')},
             'Missing required routing: .*Zoom CN.*suffix.*zoom.com.cn'),
            ('Cloudflare', set(), {('suffix', 'workers.dev')}, 'Cloudflare unexpectedly matches workers.dev'),
        ]:
            def changed_scopes(path, names):
                scopes = read_scopes(path, names)
                scopes[name] = (scopes[name] - remove) | add
                return scopes

            with self.subTest(name=name), patch.object(catalog_audit, 'read_scopes', changed_scopes):
                with self.assertRaisesRegex(ValueError, error):
                    catalog_audit.check_routing(directory)

    def test_renamed_subscription_needs_live_replacement_and_retirement_evidence(self):
        old = {'Weixin': {('suffix', 'weixin.qq.com'), ('suffix', 'weixin.com')}}
        live = {'WeChat': self.scopes['WeChat']}
        report = catalog_audit.audit(live, [], old, set(), migrations=self.migrations)
        self.assertEqual(report['status'], 'passed')
        self.assertEqual(report['moved_to_blocking'], [])
        report = catalog_audit.audit({'WeChat': set()}, [], old, set(), migrations=self.migrations)
        self.assertEqual(report['direct_losses'][0]['removed_count'], 2)
        record = self.migrations['Weixin']
        retirement = record['withdrawals']['+.weixin.qq.com']
        for change in [dict(evidence=[]), dict(impact=''), dict(source_removed=False)]:
            with self.subTest(change=change):
                rules = {'Weixin': dict(record, withdrawals={'+.weixin.qq.com': retirement | change})}
                report = catalog_audit.audit(live, [], old, set(), migrations=rules)
                self.assertEqual(report['status'], 'blocked')
                self.assertEqual(report['direct_losses'][0]['removed'], [dict(kind='suffix', value='weixin.qq.com')])

    def test_voip_retirement_does_not_excuse_an_uncovered_move_or_other_product(self):
        old = {'VoIP': {('suffix', 'agkn.com'), ('suffix', 'cohere.com')},
               'Cohere': {('suffix', 'agkn.com')}}
        current = {'VoIP': self.scopes['VoIP'], 'Cohere': {('exact', 'cohere.com')}}
        report = catalog_audit.audit(current, [], old, set(), migrations=self.migrations)
        self.assertEqual({r['file']: r['removed'] for r in report['direct_losses']}, {
            'VoIP': [dict(kind='suffix', value='cohere.com')],
            'Cohere': [dict(kind='suffix', value='agkn.com')]})
        current['Cohere'] = self.scopes['Cohere']
        report = catalog_audit.audit(current, [], {'VoIP': old['VoIP']}, set(), migrations=self.migrations)
        self.assertEqual(report['status'], 'passed')

    def test_brand_cannot_lose_a_payment_server_shared_by_product_and_region(self):
        apple = dict(name='Apple', products=['Apple Pay'], regional_members=['Apple CN'])
        scopes = {name: self.scopes[name] for name in ('Apple', 'Apple Pay', 'Apple CN')}
        anchors = {'Apple': self.apple_anchors}
        good = catalog_audit.audit(scopes, [apple], {}, set(), preserve_exact=anchors)
        self.assertEqual(good['status'], 'passed')
        missing = min(self.apple_cn)
        scopes['Apple'] = scopes['Apple'] - {('ip', missing)}
        report = catalog_audit.audit(scopes, [apple], {}, set(), preserve_exact=anchors)
        self.assertEqual(report['status'], 'blocked')
        self.assertEqual(report['missing_products'], [
            dict(brand='Apple', product=product, domains=[], ip_cidr=[missing])
            for product in ('Apple CN', 'Apple Pay')])

    def test_payment_networks_must_be_complete_and_disjoint_even_with_broader_prefixes(self):
        policy.verify_apple_pay(self.scopes, self.apple_cn)
        missing = self.scopes['Apple Pay'] - {('ip', min(self.apple_cn))}
        with self.assertRaisesRegex(ValueError, 'destinations are incomplete'):
            policy.verify_apple_pay(self.scopes | {'Apple Pay': missing}, self.apple_cn)
        parent = ip_network(min(self.apple_cn)).supernet()
        wider = self.scopes['Payments Intl'] | {('ip', str(parent))}
        with self.assertRaisesRegex(ValueError, 'Mainland Apple Pay IP leaked'):
            policy.verify_apple_pay(self.scopes | {'Payments Intl': wider}, self.apple_cn)

    def test_service_groups_preserve_member_and_aggregate_only_evidence(self):
        report = policy.verify_services(self.scopes, self.rows, self.facts, self.apple_cn)
        self.assertIn('Netflix', report['Media Intl']['members'])
        self.assertIn(dict(kind='exact', value='fe.kakaopaycdn.com', evidence=['https://www.kakaopay.com/']),
                      report['Payments Intl']['aggregate_only'])

    def test_storage_provider_and_tenant_have_distinct_scope(self):
        regional = ('suffix', 'oss-cn-shenzhen.aliyuncs.com')
        upload = ('exact', 'fhnfile.oss-cn-shenzhen.aliyuncs.com')
        for name, changed, error in [
            ('Aliyun', self.scopes['Aliyun'] - {regional}, 'Aliyun: missing mainland storage suffix oss-cn-shenzhen'),
            ('115', self.scopes['115'] | {regional}, '115 widened to shared storage: oss-cn-shenzhen'),
            ('115', self.scopes['115'] - {upload}, '115: missing reviewed exact fhnfile.oss-cn-shenzhen'),
            ('China-Native', self.scopes['China-Native'] | {('suffix', 'oss-cn-hongkong.aliyuncs.com')},
             'China-Native: unexpected shared or non-mainland storage oss-cn-hongkong'),
            ('China', self.scopes['China'] | {('suffix', 'oss-cn-nanjing.aliyuncs.com')},
             'China: unexpected shared or non-mainland storage oss-cn-nanjing'),
            ('China', self.scopes['China'] | {('suffix', upload[1])},
             'China: unreviewed storage suffix fhnfile.oss-cn-shenzhen'),
        ]:
            with self.subTest(name=name, error=error), self.assertRaisesRegex(ValueError, error):
                policy.verify_services(self.scopes | {name: changed}, self.rows, self.facts, self.apple_cn)

    def test_withdrawn_regional_and_shared_hosts_stay_out_of_unrelated_subscriptions(self):
        for name, kind, host, error in [
            ('PayPal', 'suffix', 'paypal-support.com', 'PayPal: withdrawn suffix returned'),
            ('China', 'suffix', 'in.th', 'China: unexpected regional suffix'),
            ('Talkatone', 'suffix', 'cohere.com', 'Talkatone: unexpected match for cohere.com, expected False'),
            ('AI Intl', 'exact', 'uplb.115.com', 'AI Intl includes a mainland endpoint'),
            ('AI Intl', 'exact', 'www.deepl.com', 'AI Intl includes a shared endpoint'),
        ]:
            changed = self.scopes[name] | {(kind, host)}
            with self.subTest(name=name, host=host), self.assertRaisesRegex(ValueError, error):
                policy.verify_services(self.scopes | {name: changed}, self.rows, self.facts, self.apple_cn)

    def test_media_requires_playback_without_netflix_production_support(self):
        media = self.scopes['Media Intl']
        for changed, error in [(media | {('suffix', 'netflixstudios.com')}, 'Netflix production support leaked'),
                               (media - {('suffix', 'netflix.com')}, 'Media Intl does not cover Netflix: .*netflix.com')]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                policy.verify_services(self.scopes | {'Media Intl': changed}, self.rows, self.facts, self.apple_cn)

    def test_aggregate_only_host_cannot_survive_loss_of_its_evidence(self):
        category = 'Payments Intl'
        other = [f for f in self.facts[category] if f[1] != 'fe.kakaopaycdn.com']
        with self.assertRaisesRegex(ValueError, 'Payments Intl: unexplained aggregate-only exact fe.kakaopaycdn.com'):
            policy.verify_services(self.scopes, self.rows, self.facts | {category: other}, self.apple_cn)
