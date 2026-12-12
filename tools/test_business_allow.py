from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from business_allow import NAME, add_normal_rules, exclude_from_blocking, load
from build import BuildError
from pcdn import Rules


class BusinessAllowTests(unittest.TestCase):
    def test_yaml_exceptions_are_suffix_routing_rules_not_advertising(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'user_rules.yaml'
            p.write_text("# generated\n - '! section'\n - '@@||Ads.Example.com^$important'\n - '@@||ads.example.com^$important'\n", encoding='utf-8')
            domains, info = load(p)
        self.assertEqual(domains, {'ads.example.com'})
        self.assertEqual(info['count'], 1)
        rows = []
        add_normal_rules(rows, domains)
        self.assertEqual(rows[0]['name'], NAME)
        self.assertEqual(rows[0]['routing'], 'mixed')
        self.assertEqual(rows[0]['qx_domain_policies'], {'ads.example.com': 'proxy'})
        self.assertEqual(rows[0]['suffix'], domains)
        self.assertEqual(info['source'], 'DMaiGit/agh-rules-cn/user_rules.yaml')

    def test_ordinary_business_rules_keep_their_existing_actions(self):
        rows = [
            {'name': 'China', 'categories': ['China-Native'], 'exact': set(), 'suffix': {'qq.com'}},
            {'name': 'TikTok', 'categories': ['Media Intl'], 'exact': set(), 'suffix': {'tiktok.com'}},
        ]
        decisions = add_normal_rules(rows, {'gdt.qq.com', 'ads.tiktok.com', 'unassigned.example.net'})
        self.assertEqual(decisions['gdt.qq.com']['policy'], 'direct')
        self.assertEqual(decisions['ads.tiktok.com']['policy'], 'proxy')
        self.assertEqual(decisions['unassigned.example.net']['basis'], 'mixed_collection_fallback')
        from build import render_for_client
        output = render_for_client('Quantumult-X', [], sorted(rows[-1]['suffix']), 'mixed',
                                   domain_policies=rows[-1]['qx_domain_policies']).decode()
        self.assertIn('host-suffix,gdt.qq.com,direct', output)
        self.assertNotIn(',mixed', output)
        nested = render_for_client('Quantumult-X', [], ['example.com', 'child.example.com'], 'mixed',
                                   domain_policies={'example.com': 'direct', 'child.example.com': 'proxy'}).decode()
        self.assertLess(nested.index('child.example.com'), nested.index('example.com'))
        self.assertIn('host-suffix,child.example.com,proxy', nested)
        with self.assertRaises(BuildError):
            render_for_client('Quantumult-X', [], ['missing.example.com'], 'mixed', domain_policies={})

    def test_unknown_exception_syntax_fails_instead_of_silently_losing_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'user_rules.yaml'
            p.write_text(" - '@@|https://example.com|$important'\n", encoding='utf-8')
            with self.assertRaises(BuildError): load(p)
            p.write_text('# unavailable source\n', encoding='utf-8')
            with self.assertRaises(BuildError): load(p)

    def test_broad_parent_and_child_blocks_cannot_swallow_an_allowed_subtree(self):
        rules = Rules('DOMAIN-SUFFIX,doubleclick.net\nDOMAIN,other.example.com\nDOMAIN,child.googleads.g.doubleclick.net\nDOMAIN-SUFFIX,other.doubleclick.net\n')
        removed = exclude_from_blocking(rules, {'googleads.g.doubleclick.net'})
        self.assertEqual({row['value'] for row in removed}, {'doubleclick.net','child.googleads.g.doubleclick.net'})
        self.assertFalse(rules.matches('googleads.g.doubleclick.net'))
        self.assertTrue(rules.matches('other.doubleclick.net'))
        self.assertTrue(rules.matches('other.example.com'))

    def test_provably_disjoint_regex_is_kept_but_uncertain_wide_match_is_removed(self):
        fixed = r'^speed\.(coe|open)\.ad\.[a-z]{2,6}\.prod\.hosts\.ooklaserver\.net$'
        rules = Rules('DOMAIN-REGEX,' + fixed + '\nDOMAIN-KEYWORD,ads\nDOMAIN-REGEX,^foo|bar\\.example\\.net$\n')
        exclude_from_blocking(rules, {'ads.google.com'})
        self.assertEqual(rules.values['DOMAIN-REGEX'], {fixed})
        self.assertFalse(rules.matches('ads.google.com'))
        self.assertTrue(rules.matches('speed.coe.ad.us.prod.hosts.ooklaserver.net'))

    def test_exact_block_ancestors_do_not_cover_subdomains_or_get_over_removed(self):
        rules = Rules('DOMAIN,example.com\nDOMAIN,ads.example.com\nDOMAIN-SUFFIX,safe.example.net\n')
        exclude_from_blocking(rules, {'ads.example.com'})
        self.assertEqual(rules.values['DOMAIN'], {'example.com'})
        self.assertEqual(rules.values['DOMAIN-SUFFIX'], {'safe.example.net'})


if __name__ == '__main__':
    unittest.main()
