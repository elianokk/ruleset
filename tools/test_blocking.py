from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blocking import parse_ads_extra
from build import BuildError


class SupplementalAdsTests(unittest.TestCase):
    def test_actions_are_removed_and_duplicates_normalized(self):
        rules, report = parse_ads_extra(
            'DOMAIN-SUFFIX, Example.COM , REJECT\nDOMAIN-SUFFIX,example.com\n'
            'DOMAIN,ads.example.com,REJECT\n'
        )
        self.assertEqual(rules.values['DOMAIN-SUFFIX'], {'example.com'})
        self.assertEqual(rules.values['DOMAIN'], {'ads.example.com'})
        self.assertEqual(report['input_lines'], 3)
        self.assertEqual(report['unique_rules'], 2)

    def test_shared_root_exclusions_follow_source_lines(self):
        from tempfile import TemporaryDirectory
        from block_sources import collect
        from blocking import TYPE_MAP
        from resolver import Source

        with TemporaryDirectory() as folder:
            for name in ('category-ads', 'category-telemetry', 'category-httpdns-cn'):
                Path(folder, name).write_text('onesignal.com\nleanplum.com\nkuyun.com\n', encoding='utf8')
            _, _, excluded = collect(Source(folder), TYPE_MAP)
        positions = [(row['source'], row['line']) for row in excluded]
        self.assertEqual(positions, [('category-ads', n) for n in (1, 2, 3)])

    def test_ad_category_is_a_discovery_source_and_does_not_widen_exact_hosts(self):
        from quality_report import audit_blocking_sources

        base = {'ADS': {(3, 'sample.test'), (2, 'tracker.test')}}
        upstream = {'CATEGORY-ADS-ALL': {(2, 'sample.test'), (3, 'child.tracker.test'), (3, 'sample.test')}}
        report = audit_blocking_sources(base, upstream)['ads_all']
        self.assertEqual(report['covered_by_ads'], 2)
        self.assertEqual(report['missing_preview'], [{'kind': 'domain', 'value': 'sample.test'}])
        self.assertEqual(base['ADS'], {(3, 'sample.test'), (2, 'tracker.test')})

    def test_non_reject_action_fails_closed(self):
        with self.assertRaises(BuildError):
            parse_ads_extra('DOMAIN-SUFFIX,example.com,DIRECT')

    def test_invalid_domain_fails_closed(self):
        with self.assertRaises(BuildError):
            parse_ads_extra('DOMAIN-SUFFIX,not a domain,REJECT')

    def test_invalid_regex_fails_closed(self):
        with self.assertRaises(BuildError):
            parse_ads_extra('DOMAIN-REGEX,[,REJECT')

    def test_comments_and_blank_lines_are_ignored(self):
        rules, report = parse_ads_extra('# note\n\nDOMAIN,ads.example.com\n')
        self.assertEqual(report['unique_rules'], 1)
        self.assertEqual(rules.values['DOMAIN'], {'ads.example.com'})


if __name__ == '__main__':
    unittest.main()
