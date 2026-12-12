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


if __name__ == '__main__':
    unittest.main()
