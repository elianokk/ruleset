import json
import unittest
from pathlib import Path
from unittest.mock import patch

from run_summary import render_summary


ENV = dict(GITHUB_RUN_ID='42', GITHUB_RUN_ATTEMPT='2', GITHUB_EVENT_NAME='push',
           BUILD_BASE_SHA='a' * 40, RUN_RESULT='success', RUN_MODE='full')


class RunSummaryTests(unittest.TestCase):
    def setUp(self):
        run = dict(run_id='42', run_attempt='2')
        build = dict(github_run_id='42', github_run_attempt='2')
        base = ENV['BUILD_BASE_SHA']
        source = dict(tag='v1', sha256='upstream')
        inputs = dict(build, build_base_sha=base, source_sha256='source', v2fly_commit='v2', loyalsoldier_tag='v1')
        compilers = {'mihomo': 'one', 'sing-box': 'two'}
        quality = dict(inputs, build_inventory_sha256='inv', client_artifacts_sha256='out',
                       compiler_sha256=compilers.copy(), geosite_sha256='upstream')
        site = dict(build, supplement=source, v2fly_commit='v2',
                    build_inventory_sha256='inv', client_artifacts_sha256='out')
        comparisons = {key: dict(upstream_only=2, local_only=1) for key in ('CHINA', 'ADS', 'AI-INTL')}
        counts = dict(approve=3, defer=2, reject=1)
        self.files = {
            'sync-report': dict(run, v2fly=dict(mode='fresh', commit='v2'), classification='rebuilt',
                                new_service_candidates=1, new_category_tags=[], metacube=dict(candidate_count=3),
                                agh=dict(mode='cached', new_block_domains=[], new_watch_domains=['a']),
                                ai_providers=dict(mode='fresh', ip_candidate_status_counts={'candidate': 2},
                                                  ip_candidate_count=9), dnsmasq=dict(coverage_missing=5)),
            'review-report': dict(run, counts=dict(domain=counts, ip=counts),
                                  publication_check='passed', notifications='paused'),
            'build-manifest': dict(build, build_base_sha=base, inventory_sha256='inv', client_artifacts_sha256='out',
                                   source={'sha256': 'source'}, compiler_sha256=compilers, generated_rule_sets=2,
                                   compiled_this_run={'mrs': 1}, blocking={'Privacy': {}}, business_allow={'count': 3},
                                   rules=[dict(name='Privacy', total=1234), dict(name='Other', total=5)],
                                   pcdn=dict(domain_rules=2, input_rules=5, removed_from_other_rulesets=1)),
            'quality-report': dict(provenance=quality,
                                   risk_gate=dict(status='passed', new=[], baseline_commit='base'),
                                   overlaps=[], held=[], regional_quality_holds=[],
                                   review_candidates=[], icloud_usage_review=[], apple_brand_only={},
                                   ip=dict(intersections=[]),
                                   protection=dict(normal_hosts=[], cases=[], shared_tenants={}, blocked_children={}),
                                   brand_review=dict(new=1, changed=2, removed=3, approved=4, exact_hosts=5, limited=6,
                                                     covered=7, excluded=8, deferred=9),
                                   upstream=dict(counts={}, same_name_counts={}, blocker_only=1234)),
            'publication-changes': dict(run, build_base_sha=base,
                                        provenance=dict(inputs, status='passed'),
                                        baseline='base', rules={}, added=[], removed=[], large_changes=[]),
            'loyalsoldier-sync': dict(run, **source, mode='verified'),
            'manifest': dict(run, resources={'GeoSite.dat': site}),
            'geosite-audit': dict(source=source.copy(), v2fly_commit='v2', brands_checked=4, unmapped_upstream=[],
                                  release_changes=dict(added=[], removed=[]), comparisons=comparisons),
            'lifecycle-report': dict(run, warnings=['DNS slow'], tracked_domains=8, managed_by_fastoo=3, probed=1,
                                     outcomes=dict(success=1, fail=0, inconclusive=0, delegated=0), due=1, backlog=0,
                                     temporary_records=1, dead_records=0, recovered=0, tracked_ips=0),
        }

    def render(self, **env):
        def read(path):
            if path.stem not in self.files:
                raise FileNotFoundError(path)
            data = self.files[path.stem]
            return data if isinstance(data, bytes) else json.dumps(data).encode()

        with patch.object(Path, 'read_bytes', autospec=True, side_effect=read), patch('builtins.print'):
            return render_summary(ENV | env)

    def test_full_run_includes_current_reports_and_only_selected_rules(self):
        text = self.render()
        for line in ('run 42 (attempt 2)', '**success**', 'AI IP candidates: 2', 'Domain: approve=3',
                     'Privacy: 1,234 rules', '4 narrowed to 5', 'Baseline: `base`', 'AI-INTL: upstream only 2',
                     '**Warning** DNS slow', 'DNS review: 8 domains'):
            self.assertIn(line, text)
        self.assertNotIn('Other:', text)
        self.assertIn('PCDN: 5 total rules (2 domain rules)', text)

    def test_short_runs_never_read_reports(self):
        with patch.object(Path, 'read_bytes', side_effect=AssertionError):
            self.assertIn('No duplicate publication', render_summary(dict(ENV, RUN_MODE='skip')))
            self.assertIn('Icon-only update', render_summary(dict(ENV, RUN_MODE='icons')))
            failed = render_summary(dict(ENV, RUN_MODE='skip', RUN_RESULT='failure'))
            self.assertNotIn('already verified', failed)

    def test_wrong_run_or_retry_cannot_supply_results(self):
        files = self.files
        for report, key, title in (
            (files['sync-report'], 'run_id', 'Sources'),
            (files['build-manifest'], 'github_run_attempt', 'Build'),
            (files['quality-report']['provenance'], 'github_run_attempt', 'Routing quality'),
            (files['publication-changes'], 'run_attempt', 'Changes'),
            (files['publication-changes']['provenance'], 'github_run_id', 'Changes'),
            (files['loyalsoldier-sync'], 'run_id', 'GeoSite'),
            (files['manifest']['resources']['GeoSite.dat'], 'github_run_attempt', 'GeoSite'),
            (files['geosite-audit']['source'], 'sha256', 'GeoSite'),
        ):
            with self.subTest(title=title, key=key), patch.dict(report, {key: '1'}):
                text = self.render()
                self.assertNotIn('### ' + title, text)
                self.assertNotIn('**success**', text)
                self.assertIn('### Lifecycle', text)

    def test_same_attempt_cannot_report_a_different_or_missing_build_base(self):
        delta = self.files['publication-changes']
        for report, section in ((self.files['build-manifest'], 'Build'),
                                (self.files['quality-report']['provenance'], 'Routing quality'),
                                (delta, 'Changes'), (delta['provenance'], 'Changes')):
            for other in ('b' * 40, None):
                with self.subTest(section=section, other=other), patch.dict(report, build_base_sha=other):
                    text = self.render()
                    self.assertIn('**unverified**', text)
                    self.assertNotIn('### ' + section, text)
                    self.assertIn('### Lifecycle', text)
        for base in ('', '0' * 40, 'not-a-commit', 'b' * 40):
            with self.subTest(base=base):
                text = self.render(BUILD_BASE_SHA=base)
                self.assertIn('**unverified**', text)
                self.assertNotIn('### Build', text)

    def test_success_requires_a_passed_publication_for_the_quality_baseline(self):
        delta = self.files['publication-changes']
        risk = self.files['quality-report']['risk_gate']
        for report, change, section in ((delta['provenance'], {'status': 'failed'}, 'Changes'),
                                        (delta, {'baseline': 'another-release'}, 'Changes'),
                                        (risk, {'status': 'blocked'}, 'Routing quality'),
                                        (risk, {'new': ['new.example']}, 'Routing quality')):
            with self.subTest(change=change), patch.dict(report, change):
                text = self.render()
                self.assertIn('**unverified**', text)
                self.assertNotIn('### ' + section, text)
                self.assertIn('### Build', text)

    def test_reports_from_different_inputs_or_artifacts_do_not_describe_this_build(self):
        common = ('source_sha256', 'v2fly_commit', 'loyalsoldier_tag')
        quality_only = ('build_inventory_sha256', 'client_artifacts_sha256', 'compiler_sha256', 'geosite_sha256')
        for report, section, fields in (('quality-report', 'Routing quality', common + quality_only),
                                        ('publication-changes', 'Changes', common)):
            proof = self.files[report]['provenance']
            for key in fields:
                with self.subTest(report=report, field=key), patch.dict(proof, {key: 'stale'}):
                    text = self.render()
                    self.assertIn('**unverified**', text)
                    self.assertNotIn('### ' + section, text)
                    self.assertIn('### Build', text)

    def test_matching_geosite_files_from_another_source_cannot_supply_a_current_section(self):
        self.files['manifest']['resources']['GeoSite.dat']['v2fly_commit'] = 'old'
        self.files['geosite-audit']['v2fly_commit'] = 'old'
        text = self.render()
        self.assertIn('**unverified**', text)
        self.assertNotIn('### GeoSite', text)
        self.assertIn('### Routing quality', text)
        self.assertIn('### Changes', text)

    def test_failure_keeps_valid_sections_without_success_only_details(self):
        self.files['sync-report'] = b'{'
        self.files['review-report']['counts'] = None
        for result in ('failure', 'cancelled'):
            text = self.render(RUN_RESULT=result)
            self.assertIn(f'**{result}**', text)
            self.assertIn('### Lifecycle', text)
            self.assertIn('### Build', text)
            self.assertNotIn('### Routing quality', text)
            self.assertNotIn('### GeoSite', text)
            self.assertNotIn('Baseline:', text)

    def test_missing_identity_or_reports_never_claim_success(self):
        self.assertNotIn('**success**', self.render(GITHUB_RUN_ATTEMPT=''))
        self.assertIn('**unverified**', self.render(RUN_MODE=''))
        self.files.clear()
        self.assertIn('**unverified**', self.render())
        self.assertIn('**failure**', self.render(RUN_RESULT='failure'))


if __name__ == '__main__':
    unittest.main()
