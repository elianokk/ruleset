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
