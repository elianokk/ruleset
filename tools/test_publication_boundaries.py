"""Publication failures and CLI output, with all artifacts confined to temporary workspaces."""
import datetime as dt
import io
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from contextlib import chdir, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import blocking
import build
import daily_refresh
import docs
import lifecycle
import network_sources
import publication_changes as changes
import quality_report as quality
import run_summary
import verify


class Workspace(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.state = self.root / '.ruleset'
        self.state.mkdir()

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value), 'utf-8')
        return path

    def cli(self, module, *args):
        with (patch.multiple(build, ROOT=self.root, STATE=self.state, CACHE=self.state / 'cache'),
              patch.object(sys, 'argv', [module, *args]), redirect_stdout(io.StringIO()) as output):
            runpy.run_module(module, run_name='__main__')
        return output.getvalue()


class PublicationTests(Workspace):
    def setUp(self):
        super().setUp()
        self.base, self.revision = 'a' * 40, 'b' * 40
        self.enterContext(patch.dict(os.environ, GITHUB_RUN_ID='42', GITHUB_RUN_ATTEMPT='2',
                                     BUILD_BASE_SHA=self.revision))
        run = dict(run_id='42', run_attempt='2')
        identity = dict(github_run_id='42', github_run_attempt='2')
        supplement = dict(tag='v2', sha256='geo')
        compilers = {'mihomo': 'mrs', 'sing-box': 'srs'}
        site = dict(identity, supplement=supplement, v2fly_commit='v', build_inventory_sha256='inv',
                    client_artifacts_sha256='out')
        self.manifest = dict(identity, build_base_sha=self.revision, inventory_sha256='inv',
                             client_artifacts_sha256='out', compiler_sha256=compilers, source={'sha256': 'src'},
                             rules=[{'name': n} for n in ('Stable', 'Changed', 'New')])
        proof = dict(site, source_sha256='src', compiler_sha256=compilers, build_base_sha=self.revision,
                     geosite_sha256='geo', loyalsoldier_tag='v2')
        self.report = dict(provenance=proof, risk_gate=dict(status='passed', new=[], baseline_commit=self.base),
                           brands=2, products=3, v2fly='v', loyalsoldier='v2', national='cn', review_candidates=[],
                           icloud_usage_review=[], held=[], ip={'intersections': []}, upstream=dict(counts={}, gaps={}))
        self.write('Geo/manifest.json', dict(run, resources={'GeoSite.dat': site}))
        self.write('.ruleset/build-manifest.json', self.manifest)
        self.write('.ruleset/sync-report.json', dict(run, v2fly={'commit': 'v'}))
        self.write('.ruleset/loyalsoldier-sync.json', dict(run, **supplement))
        self.write('.ruleset/quality-report.json', self.report)

    def test_untrusted_baselines_stop_comparison(self):
        with self.assertRaisesRegex(ValueError, 'Unknown registry: obsolete'):
            changes.registry_records('obsolete', [])
        with patch('subprocess.check_output', return_value='\n'), self.assertRaisesRegex(
                build.BuildError, 'No committed full-check marker'):
            quality.previous_risk_candidates(self.revision)
        for marker, digest, reason in [('', 'out', 'committed full-check marker'),
                                       ('c' * 40, 'out', 'risk baseline'),
                                       (self.base, 'stale', 'current build: client_artifacts_sha256')]:
            self.report['provenance']['client_artifacts_sha256'] = digest
            self.write('.ruleset/quality-report.json', self.report)
            with (self.subTest(reason=reason), patch('subprocess.check_output', return_value=marker.encode()),
                  self.assertRaisesRegex(ValueError, reason)):
                self.cli('publication_changes')
            self.assertFalse((self.state / 'publication-changes.json').exists())

    def test_comparison_ignores_reordering_and_warns_only_on_expansion_or_large_delta(self):
        hosts = [f'{i}.example.org' for i in range(20)]
        registry = '.ruleset/registry/'
        lock = '.ruleset/cache/loyalsoldier-geosite/lock.json'
        endpoint = dict(name='API', hosts=['api.example.org'], category='Tools', scope='intl', evidence='docs')
        prior = {
            '.ruleset/quality-report.json': dict(self.report, upstream=dict(counts={}, gaps={'API': {'open': ['old']}})),
            '.ruleset/build-manifest.json': {'rules': [{'name': n} for n in ('Stable', 'Changed', 'Old')]},
            'sing-box/Stable.json': {'rules': [{'domain': hosts}]},
            'sing-box/Changed.json': {'rules': [{'domain': hosts}]},
            'sing-box/Old.json': {'rules': [{'ip_cidr': ['192.0.2.0/24']}]},
            lock: dict(tag='v1', inventory=['A']),
            registry + 'service-endpoints.json': [endpoint],
            registry + 'registration-evidence.json': {'groups': []},
            registry + 'brand-reviews.json': {'groups': []},
        }

        def history(command, *, cwd):
            self.assertEqual(cwd, self.root)
            if command[1] == 'log':
                self.assertEqual(command[4], self.revision)
                return self.base.encode()
            if command[1] == 'diff':
                return b'sing-box/Stable.json\0sing-box/Changed.json\0'
            if command[1] == 'ls-tree':
                return '\n'.join(p for p in prior if p.startswith(registry)).encode()
            self.assertEqual(command[:2], ['git', 'show'])
            revision, path = command[2].split(':')
            self.assertEqual(revision, self.base)
            return json.dumps(prior[path]).encode()

        for path, value in prior.items():
            if path.startswith(registry):
                self.write(path, value)
        self.write(registry + 'mainland-storage.json', [])
        self.write(registry + 'normal-services.json', [])
        self.write(registry + 'china-cidr-additions.json', {'records': []})
        self.write(lock, dict(tag='v2', inventory=['B']))
        self.write('sing-box/Stable.json', {'rules': [{'domain': hosts[::-1]}]})
        self.write('sing-box/New.json', {'rules': [{'domain': ['new.example.org']}]})
        for removed in (4, 5):
            self.write('sing-box/Changed.json', {'rules': [{'domain': hosts[removed:]}]})
            if removed == 5:
                self.write(registry + 'service-endpoints.json', [dict(endpoint, hosts=['+.api.example.org'])])
            with self.subTest(removed=removed), patch('subprocess.check_output', side_effect=history):
                output = self.cli('publication_changes')
                delta = json.loads((self.state / 'publication-changes.json').read_bytes())
                self.assertEqual((delta['added'], delta['removed']), (['New'], ['Old']))
                self.assertEqual(set(delta['rules']), {'New', 'Old', 'Changed'})
                self.assertEqual(delta['rules']['Old']['removed']['ip'], 1)
                self.assertEqual(delta['rules']['Changed']['removed']['domains'], removed)
                self.assertEqual(delta['pending_changes']['left_review'], [['API', 'old']])
                self.assertEqual(delta['upstream_groups']['added'], ['B'])
                self.assertEqual(delta['large_changes'], ['Changed'] if removed == 5 else [])
                suffixes = [{'name': 'API', 'host': 'api.example.org'}] if removed == 5 else []
                self.assertEqual(delta['new_service_suffixes'], suffixes)
                self.assertEqual(output.count('::warning::'), 2 if removed == 5 else 0)

    def test_summary_rejects_stale_geosite_even_with_current_run_id(self):
        with chdir(self.root), self.assertRaisesRegex(ValueError, 'GeoSite manifest does not match'):
            run_summary.geosite({'tag': 'v2', 'sha256': 'stale'}, ('42', '2'), self.manifest, {})



class VerificationTests(Workspace):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.multiple(verify, ROOT=self.root, STATE=self.state))
        self.enterContext(patch.object(blocking, 'STATE', self.state))
        self.enterContext(patch('business_allow.load', return_value=({'pay.example.org'}, {'source_sha256': 'allow'})))

    def test_inconsistent_snapshots_and_audits_fail_at_the_affected_stage(self):
        names = ['China-Native', 'APNs', 'DNS Intl', 'DoT', *network_sources.ROUTES, *blocking.NAMES]
        rules = [{'name': n} for n in names] + [dict(name='Business Allow', qx_domain_policies={'pay.example.org': 'direct'})]
        business = dict(source_sha256='allow', requires_allow_for_ads=False,
                        routing_decisions={'pay.example.org': {'policy': 'direct'}})
        platform = [{'platform': 'APNs', 'sha256': 'current'}]
        national = dict(sha256='cn', reviewed_gaps=[])
        source = dict(url='https://example.org/list', sha256='source')
        manifest = dict(rules=rules, china_ip_source=national, category_ip_counts={}, platform_ip_sources=platform,
                        business_allow=business, source=source, compiler_sha256={}, repository='test/rules')
        self.write('.ruleset/compiler-input-hashes.json', {})
        self.write('.ruleset/registry/china-cidr-additions.json', {'records': []})
        self.write('Quantumult-X/Ads.list', 'host,ads.example.org,reject')
        self.write('Quantumult-X/Business Allow.list', 'host-suffix,pay.example.org,direct')
        self.write('Quantumult-X/China-Native.list', 'host,cn.example.org,direct')
        self.write('region-conflicts.json', {'conflicts': []})
        self.write('icons/icons.json', dict(name='Test', description='', author='test', update_date='2026-01-01',
                                           repository='https://github.com/test/rules', icons=[]))
        self.write('.ruleset/all-facts.json', {})
        self.write('.ruleset/catalog-audit.json', {'service_groups': {'count': 1}})

        # Isolate the manifest comparisons from the separate full-catalog and per-client checks.
        cidrs = ['192.0.2.0/24']
        native = dict(name='China-Native', output_name='China-Native', reviewed_gaps=[])
        payload = {'China-Native': {'ip_cidr': cidrs}, 'China': {'ip_cidr': cidrs}}
        for target, result in {
            'policy_guard.inventory': None, 'policy_guard.validate': {},
            'ip_rules.load_china_cidrs': (cidrs, national),
            'ip_rules.load_platform_cidrs': ({'Apple CN': [], 'APNs': []}, platform),
            'build.load_rows': [native], 'ip_rules.attach_platform_cidrs': {}, 'build.merge_output_rows': [native],
            'network_sources.parse_lan': ([], [], []), 'verify.verify_ip_inventory': None,
            'verify.read_source_snapshot': ({'cn.example.org'}, source), 'verify.verify_output_merges': None,
            'verify.verify_client_inventory': None, 'verify.verify_subscription': None,
            'catalog_audit.check_routing': None, 'service_policy.verify_services': {'count': 2},
        }.items():
            self.enterContext(patch(target, return_value=result))
        self.enterContext(patch('policy_guard.payload', side_effect=lambda name: payload.get(name, {})))
        for update, reason in [
            (dict(platform_ip_sources=[dict(platform[0], sha256='old')]), 'Platform IP sources'),
            (dict(china_ip_source=dict(national, reviewed_gaps=cidrs)), 'Reviewed mainland address'),
            (dict(rules=rules + [rules[0]]), 'build/canonical inventory mismatch'),
            (dict(business_allow=dict(business, requires_allow_for_ads=True)), 'Ads must work independently'),
            (dict(source=dict(source, sha256='old')), 'Domain snapshot'),
            ({}, 'Published business routing audit is out of date'),
        ]:
            self.write('.ruleset/build-manifest.json', manifest | update)
            with self.subTest(reason=reason), self.assertRaisesRegex(RuntimeError, reason):
                verify.main()

    def test_blocking_rejects_unexplained_pcdn_loss_and_tampered_client_files(self):
        self.write('.ruleset/pcdn.txt', 'DOMAIN,one.example.org\nDOMAIN,two.example.org')
        self.write('.ruleset/pcdn-filtered.txt', 'DOMAIN,one.example.org')
        with patch('business_allow.verified_service_hosts', return_value=set()), self.assertRaisesRegex(
                RuntimeError, 'PCDN differs from source'):
            verify.verify_blocking({'blocking': {'pcdn': {'business_exemptions': []}}}, {}, 'pcdn')

        self.write('.ruleset/Ads.txt', 'DOMAIN,ads.example.org')
        self.write('sing-box/Ads.json', {'version': 2, 'rules': [{'domain': ['ads.example.org']}]})
        coverage = dict(total=1, unrepresented=[], coverage_status='complete')
        report = {'client_coverage': {'Quantumult-X': coverage, 'Mihomo': dict(
            coverage, primary='Ads.mrs', domain_only='Ads.mrs', mrs_domain_rules=1, additional_rules=0)}}
        self.write('.ruleset/ads-report.json', report)
        manifest = dict(rules=[dict(name='Ads', exact_count=1, suffix_count=0)], blocking={'Ads': report},
                        compiler_sha256={'mihomo': 'a' * 64})
        self.write('Quantumult-X/Ads.list', 'host,ads.example.org,direct')
        self.write('Mihomo/Ads.mrs', 'damaged')
        proof = dict(input=build.digest_rules({'ads.example.org'}, set(), build.MIHOMO_VERSION),
                     compiler_sha256='a' * 64, output_sha256='b' * 64)
        for client, reason in [('Quantumult-X', 'text semantic mismatch'), ('Mihomo', 'compiled binary mismatch')]:
            with (self.subTest(client=client), patch.object(verify, 'CLIENTS', {client: build.CLIENTS[client]}),
                  self.assertRaisesRegex(RuntimeError, f'Ads {reason}: {client}')):
                verify.verify_blocking(manifest, {'Ads:Mihomo': proof}, 'Ads')

    def test_invalid_cidr_identifies_position_and_missing_manifest_fails_cli(self):
        with self.assertRaisesRegex(RuntimeError, 'China: invalid CIDR at position 2: 192.0.2.7/24'):
            verify.verify_ip_family_order(['192.0.2.0/24', '192.0.2.7/24'], 'China')
        with redirect_stderr(io.StringIO()) as error, self.assertRaises(SystemExit) as failure:
            self.cli('verify')
        self.assertEqual(failure.exception.code, 1)
        self.assertRegex(error.getvalue(), 'VERIFICATION FAILED: .*build-manifest.json')



class QualityTests(Workspace):
    def test_coverage_ignores_removed_groups_but_rejects_malformed_live_records(self):
        upstream = {'LIVE': [(2, 'example.org')]}
        groups = {'REMOVED': None, 'LIVE': {'total': 1, 'covered': 1, 'status': 'full'}}
        comparisons = {'Retired': {'upstream': 'REMOVED'}, 'Example': dict(
            upstream='LIVE', upstream_records=1, upstream_only=0)}
        coverage, aliases = quality._coverage_index(upstream, {'groups': groups}, comparisons)
        self.assertEqual(coverage, {'LIVE': groups['LIVE']})
        self.assertEqual(aliases, {'LIVE': 'Example'})
        groups['LIVE'] = None
        with self.assertRaisesRegex(build.BuildError, 'Invalid upstream coverage for LIVE'):
            quality._coverage_index(upstream, {'groups': groups}, comparisons)

    def test_catalog_losses_and_new_risks_stop_report_writes(self):
        self.write('Quantumult-X/订阅示例.conf', '')
        self.write('.ruleset/catalog-audit.json', dict(status='passed', missing_products=[], direct_losses=['lost']))
        with (patch.multiple(quality, ROOT=self.root, STATE=self.state), patch.object(quality, 'policies', return_value={}),
              patch.object(quality, 'example_order', return_value=[]),
              self.assertRaisesRegex(build.BuildError, 'Catalog audit must pass')):
            quality.audit({'rules': []}, {}, {}, {})
        risk = {'new': [{'host': 'unreviewed.example.org'}]}
        with (patch.object(quality, 'audit', return_value={'risk_gate': risk}),
              patch.object(quality, 'write_if_changed') as write,
              self.assertRaisesRegex(build.BuildError, 'require review: unreviewed.example.org')):
            quality.publish({}, {}, {}, {}, verify=False)
        write.assert_not_called()

    def test_payment_endpoints_and_shared_tenants_must_stay_narrow(self):
        scopes = defaultdict(set)
        scopes['Braintree'] = {('exact', 'payments.braintree-api.com'),
                               ('exact', 'payments.sandbox.braintree-api.com'), ('suffix', 'com')}
        with self.assertRaisesRegex(build.BuildError, 'Braintree unexpectedly matches other.braintree-api.com'):
            quality.check_payment_and_social(scopes)
        scopes['China-Native'].add(('suffix', 'aliyuncs.com'))
        with self.assertRaisesRegex(build.BuildError, 'China-Native unexpectedly matches excluded scope aliyuncs.com'):
            quality.check_scope_boundaries(scopes)
        scopes = defaultdict(set)
        for name, hosts in {
            'PayPal CN': 'www.paypal.cn objects.paypal.cn', 'Nike CN': 'www.nike.com.cn',
            'Pearson CN': 'www.pearsonpte.com.cn', 'KakaoTalk': 'talk-apps.kakao.com',
            'Apple Account': 'appleid.apple.com appleid.cdn-apple.com account.apple.com idmsa.apple.com gsa.apple.com',
        }.items():
            scopes[name] = {('exact', host) for host in hosts.split()}
        scopes['PayPal CN'].add(('suffix', 'paypal.cn'))
        with self.assertRaisesRegex(build.BuildError, 'PayPal CN must match only this exact host: www.paypal.cn'):
            quality.check_shared(scopes)
        scopes['PayPal CN'].remove(('suffix', 'paypal.cn'))
        scopes['LAN'].add(('suffix', 'ts.net'))
        scopes['Tailscale'].add(('exact', 'probe.ts.net'))
        with self.assertRaisesRegex(build.BuildError, 'probe.ts.net expected .*LAN.*matched .*Tailscale'):
            quality.check_shared(scopes)

    def test_missing_protection_incorrect_routing_and_retired_services(self):
        scopes = defaultdict(set)
        hosts = {('exact', host) for host in quality.GEMINI_REQUIRED_HOSTS}
        scopes['Google AI'] = scopes['Google'] = hosts
        self.enterContext(patch.multiple(quality, CASES=[('weixin.qq.com', ['WeChat', 'QQ'], ['WeChat'])],
                                         business_allow=lambda: ({'pay.example.org'}, {})))
        self.enterContext(patch('business_allow.verified_service_hosts', return_value=set()))
        self.enterContext(patch.object(blocking, 'STATE', self.state))
        for name in ('Ads', 'pcdn', 'Privacy'):
            self.write(blocking.filtered_path(name), 'DOMAIN,blocked.example.org')
        base = defaultdict(list)
        with self.assertRaisesRegex(build.BuildError, 'AI Intl is missing Gemini firewall host'):
            quality.check_protection(scopes, base, [])
        scopes['AI Intl'] = hosts
        scopes['Business Allow'] = {('exact', 'pay.example.org')}
        with self.assertRaisesRegex(build.BuildError, 'optional routing: probe.pay.example.org'):
            quality.check_protection(scopes, base, [])
        scopes['Business Allow'] = {('suffix', 'pay.example.org')}
        scopes['QQ'].add(('suffix', 'qq.com'))
        with self.assertRaisesRegex(build.BuildError, 'weixin.qq.com expected .*WeChat.*matched .*QQ'):
            quality.check_protection(scopes, base, [])
        scopes['QQ'].clear()
        scopes['WeChat'].add(('exact', 'weixin.qq.com'))
        scopes['Meta'].add(('suffix', 'workplace.com'))
        with (patch.object(quality, 'check_shared'), patch.object(quality, 'check_payment_and_social'),
              self.assertRaisesRegex(build.BuildError, 'Retired service returned to Meta: workplace.com')):
            quality.check_protection(scopes, base, [])


class RefreshTests(Workspace):
    def test_check_requires_real_commit_ids_and_reports_the_verified_attempt(self):
        now = dt.datetime(2026, 12, 25, 8, tzinfo=daily_refresh.BEIJING)
        sha = 'b' * 40
        marker = dict(status='verified', run_id='42', attempt='2', published_sha=sha, event='push',
                      started_at=now.isoformat(), verified_at=now.isoformat())
        for head, parent in [('main', sha), ('a' * 40, '0' * 40)]:
            with self.subTest(head=head), self.assertRaisesRegex(ValueError, 'commit identity is invalid'):
                daily_refresh.check_published(now, marker, head=head, parent=parent)
        path = self.write('.ruleset/last-full-check.json', marker)
        summary = self.write('summary.md', 'first step\n')
        run = dict(id=42, run_attempt=2, updated_at=now.isoformat(), conclusion='success', event='push',
                   head_branch='main', path='.github/workflows/build-and-publish.yml')
        with (patch.object(daily_refresh, 'MARKER', path), patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(summary)),
              patch('subprocess.check_output', side_effect=['a' * 40, sha, json.dumps(run)]) as read,
              redirect_stdout(io.StringIO()) as output):
            daily_refresh.check(now)
        self.assertIn('/runs/42/attempts/2', read.call_args.args[0][-1])
        self.assertIn('via push in run 42', output.getvalue())
        self.assertEqual(summary.read_text('utf-8'), 'first step\n' + output.getvalue())

    def test_invalid_marker_forces_refresh_and_unapproved_event_cannot_replace_it(self):
        marker = self.write('.ruleset/last-full-check.json', '{')
        output = self.root / 'outputs'
        now = dt.datetime.now(daily_refresh.BEIJING)
        with (patch.object(daily_refresh, 'MARKER', marker), redirect_stdout(io.StringIO()),
              patch.dict(os.environ, GITHUB_OUTPUT=str(output), GITHUB_EVENT_NAME='schedule')):
            daily_refresh.gate(now)
            self.assertIn('mode=full', output.read_text('utf-8').splitlines())
            with (patch.dict(os.environ, GITHUB_EVENT_NAME='pull_request', GITHUB_RUN_ID='42', GITHUB_RUN_ATTEMPT='1'),
                  self.assertRaisesRegex(ValueError, 'Unexpected event.*pull_request')):
                daily_refresh.record_success(now)
        self.assertEqual(marker.read_bytes(), b'{')

    def test_manual_gate_and_icon_summary_are_distinct_from_a_verified_refresh(self):
        output, summary = self.root / 'output', self.root / 'summary.md'
        with patch.dict(os.environ, GITHUB_OUTPUT=str(output), GITHUB_EVENT_NAME='workflow_dispatch',
                        GITHUB_RUN_ID='43', GITHUB_RUN_ATTEMPT='1', RUN_RESULT='success', RUN_MODE='icons'):
            self.cli('daily_refresh', 'gate')
            self.assertIn('mode=full', output.read_text('utf-8').splitlines())
            os.environ.pop('GITHUB_STEP_SUMMARY', None)
            console = self.cli('run_summary')
            self.assertIn('Icon-only update. No full refresh recorded.', console)
            os.environ['GITHUB_STEP_SUMMARY'] = str(summary)
            self.assertIn('Run summary written: 43', self.cli('run_summary'))
        self.assertEqual(summary.read_text('utf-8'), console)

    def test_full_probe_queue_never_delays_an_active_domain(self):
        day = dt.date(2026, 12, 25)
        rows = {f'domain:{i}.example': dict(status='active', last_result='success', next_check_at='2026-12-27')
                for i in range(3)}
        self.assertEqual(lifecycle.spread_active(rows, day, limit=1), 1)
        self.assertEqual(Counter(r['next_check_at'] for r in rows.values()), {'2026-12-26': 1, '2026-12-27': 2})

    def test_worker_exception_is_inconclusive_and_other_results_survive(self):
        ok = ('success', [{'answer': '192.0.2.1'}])
        with (patch.object(lifecycle, 'probe_ip', return_value=ok),
              patch.object(lifecycle, 'probe_domain', side_effect=TimeoutError('resolver stalled'))):
            results = lifecycle._probe_due(['domain:slow.example', 'ip:192.0.2.1'], {})
        self.assertEqual(results['domain:slow.example'], ('inconclusive', [{'error': 'resolver stalled'}]))
        self.assertEqual(results['ip:192.0.2.1'], ok)

    def test_corrupt_lifecycle_log_stops_cli_before_probes_or_retirements(self):
        log = self.write('.ruleset/temporary.jsonl', '{bad row')
        with (patch.object(build, 'snapshot_domains', return_value=set()), redirect_stderr(io.StringIO()) as errors,
              self.assertRaises(SystemExit) as stop):
            self.cli('lifecycle')
        self.assertEqual(stop.exception.code, 1)
        self.assertIn('LIFECYCLE FAILED:', errors.getvalue())
        self.assertIn('temporary.jsonl:1:', errors.getvalue())
        self.assertEqual(log.read_bytes(), b'{bad row')
        self.assertFalse((self.state / 'dead.jsonl').exists())


class PublicationDocsTests(Workspace):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.multiple(docs, ROOT=self.root, STATE=self.state))
        self.enterContext(patch.dict(os.environ, GITHUB_REPOSITORY='test/rules', GITHUB_SERVER_URL='https://github.com'))

    def test_history_keeps_latest_commit_date_until_content_changes(self):
        manifest = dict(rules=[{'name': 'Pay'}, {'name': 'New'}], built_at_utc='2026-12-24T00:00:00Z')
        pay = self.write('sing-box/Pay.json', {'rules': []})
        self.write('sing-box/New.json', {'rules': []})
        log = ('2026-12-20T17:00:00Z\n\nsing-box/Pay.srs\nsing-box/Pay.json\n'
               '2026-12-10T00:00:00Z\nsing-box/Pay.json\n')
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess(['git'], 0, log)) as history:
            dates = docs.rule_update_dates(manifest)
            self.assertEqual(dates, {'Pay': '2026/12/21', 'New': '2026/12/24'})
            manifest['built_at_utc'] = '2026-12-25T00:00:00Z'
            self.assertEqual(docs.rule_update_dates(manifest), dates)
            pay.write_bytes(b'{"rules":[{"domain":["pay.example"]}]}')
            self.assertEqual(docs.rule_update_dates(manifest), {'Pay': '2026/12/25', 'New': '2026/12/24'})
        history.assert_called_once()

    def test_icon_only_refresh_replaces_count_without_rewriting_rule_table(self):
        self.write('.ruleset/build-manifest.json', dict(repository='old/repo'))
        readme = self.write('README.md', '<sub>2 枚图标</sub>\n| Pay | 3 |\n')
        self.write('icons/Yuchu.svg', '<svg/>')
        self.assertEqual(json.loads(self.cli('docs', '--icons-only')), {'icons': 1, 'repository': 'test/rules'})
        self.assertEqual(readme.read_text('utf-8'), '<sub>1 枚图标</sub>\n| Pay | 3 |\n')
        icon = json.loads((self.root / 'icons/icons.json').read_bytes())['icons'][0]
        self.assertEqual(icon['url'], 'https://raw.githubusercontent.com/test/rules/main/icons/Yuchu.svg')

    def test_full_cli_rejects_invalid_repository_before_writing_headers(self):
        self.write('.ruleset/build-manifest.json', dict(repository='old/repo', built_at_utc='2026-12-25', rules=[]))
        for client in build.CLIENTS:
            (self.root / client).mkdir()
        with (patch.dict(os.environ, GITHUB_REPOSITORY='owner-only'),
              self.assertRaisesRegex(ValueError, 'Invalid GITHUB_REPOSITORY.*owner-only')):
            self.cli('docs')
        self.assertFalse((self.root / 'README.md').exists())

    def test_partial_export_updates_existing_lists_without_creating_missing_rules_or_notice(self):
        manifest = json.loads((build.STATE / 'build-manifest.json').read_bytes())
        dates = {row['name']: '2026/12/25' for row in manifest['rules']}
        for client in build.CLIENTS:
            (self.root / client).mkdir()
        body = 'DOMAIN,pay.example\n'
        sample = self.write('Surge/Apple.list', body)
        # Use the publication's source metadata but render only into an empty export.
        with (patch.object(docs, 'STATE', build.STATE), patch.object(docs, 'rule_update_dates', return_value=dates),
              patch.object(docs, 'ip_coverage')):
            docs.generate(manifest)
        content = sample.read_text('utf-8')
        self.assertIn('# Repository: https://github.com/test/rules', content)
        self.assertIn('# Updated: 2026/12/25', content)
        self.assertTrue(content.endswith(body))
        self.assertEqual(list(sample.parent.glob('*.list')), [sample])
        self.assertTrue((sample.parent / 'README.md').is_file())
        self.assertFalse((self.root / 'NOTICE.md').exists())
