from __future__ import annotations

import unittest

from ip_rules import parse_cidrs
from build import BuildError


class ChinaCIDRParserTests(unittest.TestCase):
    def test_accepts_and_deduplicates_ipv4_ipv6(self):
        values, stats = parse_cidrs('192.0.2.0/24\n2001:db8::/32\n192.0.2.0/24\n', min_networks=2)
        self.assertEqual(values, ['192.0.2.0/24', '2001:db8::/32'])
        self.assertEqual(stats['network_count'], 2)
        self.assertEqual(stats['ipv4_count'], 1)
        self.assertEqual(stats['ipv6_count'], 1)

    def test_rejects_host_bits_in_cidr(self):
        with self.assertRaises(BuildError):
            parse_cidrs('192.0.2.1/24\n2001:db8::/32\n', min_networks=1)

    def test_normalizes_single_ip_addresses_to_host_prefixes(self):
        values, _ = parse_cidrs('192.0.2.1\n2001:db8::1\n', min_networks=1)
        self.assertEqual(values, ['192.0.2.1/32', '2001:db8::1/128'])

    def test_requires_ipv4_and_ipv6(self):
        with self.assertRaises(BuildError):
            parse_cidrs('192.0.2.0/24\n198.51.100.0/24\n', min_networks=1)

    def test_minimum_count_protects_against_empty_or_truncated_source(self):
        with self.assertRaises(BuildError):
            parse_cidrs('192.0.2.0/24\n2001:db8::/32\n', min_networks=3)




class PlatformIPTests(unittest.TestCase):
    def test_anthropic_inbound_does_not_import_outbound_explanations_or_retired_ranges(self):
        from ip_rules import parse_platform_cidrs
        html = ('<h2 id="outbound-ip-addresses">Outbound</h2><pre>160.79.104.0/21</pre>'
                '<h2 id="inbound-ip-addresses">Inbound</h2><pre><code>160.79.104.0/23\n153.61.224.0/22</code></pre>'
                '<p>The inbound /23 is part of outbound 160.79.104.0/21.</p><pre><code>2607:6bc0::/48</code></pre>'
                '<h2 id="retired">Retired</h2><pre>34.162.46.92/32</pre>')
        self.assertEqual(set(parse_platform_cidrs(html,'anthropic-inbound')), {'160.79.104.0/23','153.61.224.0/22','2607:6bc0::/48'})
        with self.assertRaises(BuildError): parse_platform_cidrs('<h2>changed layout</h2>','anthropic-inbound')

    def test_stripe_only_imports_api_not_webhook_or_egress_lists(self):
        from ip_rules import parse_platform_cidrs
        self.assertEqual(parse_platform_cidrs('{"API":["13.112.224.240"],"WEBHOOKS":["1.1.1.1"]}','stripe-api'),['13.112.224.240/32'])
        with self.assertRaises(BuildError): parse_platform_cidrs('{"WEBHOOKS":["1.1.1.1"]}','stripe-api')

    def test_rejects_invalid_noncanonical_and_private_platform_ips(self):
        from ip_rules import parse_platform_cidrs
        for value in ('10.0.0.0/8','160.79.104.1/23','0.0.0.0/0','not-a-cidr'):
            with self.subTest(value=value), self.assertRaises(BuildError): parse_platform_cidrs(value,'cidrs')

    def test_platform_ips_reach_every_category_membership_but_not_unrelated_categories(self):
        from ip_rules import attach_platform_cidrs
        from build import INTL_CATEGORIES
        rows = [{'name':cat,'categories':[cat],'ip_cidr':set()} for cat in INTL_CATEGORIES]
        rows += [{'name':'Shared service','categories':['Games Intl','Media Intl']},
                 {'name':'Finance-only detail','categories':['Finance Intl'],'ip_cidr':{'9.9.9.9/32'}},
                 {'name':'China','categories':['China'],'ip_cidr':['1.0.1.0/24']}]
        counts=attach_platform_cidrs(rows,{'Shared service':{'8.8.8.8/32'}})
        self.assertEqual(counts['Games Intl'],1)
        self.assertEqual(counts['Media Intl'],1)
        self.assertEqual(counts['Banks'],0)
        self.assertEqual(rows[-1]['ip_cidr'],['1.0.1.0/24'])
        self.assertEqual(rows[-2]['ip_cidr'],{'9.9.9.9/32'})
        with self.assertRaises(BuildError): attach_platform_cidrs(rows,{'Unclassified service':{'8.8.8.8/32'}})

    def test_text_formats_put_platform_ips_after_domains_and_keep_no_resolve(self):
        from build import render_for_client
        for client in ('Quantumult-X','Surge','Loon','Shadowrocket','Egern'):
            text=render_for_client(client,['api.example.com'],['example.net'],'proxy',['8.8.8.8/32','2607:6bc0::/48'],ip_no_resolve=True).decode()
            self.assertLess(text.index('example.net'),text.index('8.8.8.8/32'))
            if client!='Egern': self.assertIn('no-resolve',text)
            if client=='Egern': self.assertEqual(text.count('ip_cidr_set:'),1)
        china=render_for_client('Surge',[],[], 'direct',['1.0.1.0/24']).decode()
        self.assertNotIn('no-resolve',china)

    def test_compiler_cidr_merging_must_preserve_exact_address_coverage(self):
        from build import canonical_cidr_set
        self.assertEqual(canonical_cidr_set(['8.8.8.0/32','8.8.8.1/32','2607:6bc0::/48']), canonical_cidr_set(['8.8.8.0/31','2607:6bc0::/48']))
        self.assertNotEqual(canonical_cidr_set(['8.8.8.0/32']),canonical_cidr_set(['8.8.8.0/31']))
        self.assertNotEqual(canonical_cidr_set(['8.8.8.0/31']),canonical_cidr_set(['8.8.8.1/32']))


if __name__ == '__main__':
    unittest.main()
