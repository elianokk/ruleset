import codecs
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from build import BuildError, ROOT
import network_sources as net
from resolver import Source


class NetworkTests(unittest.TestCase):
    def test_hosts_requires_exact_feed_valid_hosts_and_declared_count(self):
        prefix = f'# entries: 1\n# this URL: {net.LOWE}\n'
        valid = (prefix + '127.0.0.1 pixel.example').encode()
        self.assertEqual(net.parse_hosts(valid, net.LOWE), {'pixel.example'})
        for data in (b'', valid.replace(b'1\n', b'2\n'), valid.replace(b'127.0.0.1', b'0.0.0.0'),
                     valid.replace(b'pixel.example', b'*.example'), valid.replace(b'pixel.example', b'1.2.3.4'),
                     valid.replace(b'pixel.example', b'one.example two.example'), valid + b'\n127.0.0.1 pixel.example'):
            with self.subTest(data=data), self.assertRaises(BuildError):
                net.parse_hosts(data, net.LOWE)
        with self.assertRaises(BuildError):
            net.parse_hosts(valid, net.LOWE + '&onlytrackers=1')

    def test_pt_excludes_public_retired_and_legacy_hosts_and_keeps_tracker(self):
        encoded = codecs.encode('https://site.example/', 'rot13')
        source = ('  type: "private",\n  urls: ["' + encoded + '", // mirror\n  ],\n'
                  '  legacyUrls: ["https://old.example/"],\n  trackerUrls: ["https://tracker.example/"],')
        self.assertEqual(net.private_hosts(source), ['site.example', 'tracker.example'])
        self.assertIsNone(net.private_hosts(source.replace('private', 'public')))
        self.assertIsNone(net.private_hosts(source + '\n  isDead: true,'))
        for broken in (source.replace('private', 'other'), source.replace('urls:', 'other:'),
                       source.replace('trackerUrls: [', 'trackerUrls: call(')):
            with self.assertRaises(BuildError):
                net.private_hosts(broken)

    def test_stun_exact_domains_are_not_widened_or_confused_with_public_trackers(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            (root/'category-stun').write_text('include:stun-list\nrelay.example\n')
            (root/'stun-list').write_text(''.join(f'full:stun{i}.example\n' for i in range(301)))
            (root/'category-public-tracker').write_text('public.example\n')
            rows = []
            net.add_routes(rows, Source(root), {'private.example', 'tracker.private.example'}, {'stun2.example'})
            routes = {r['name']:r for r in rows}
            self.assertEqual(routes['STUN']['suffix'], {'relay.example'})
            self.assertEqual(len(routes['STUN']['exact']), 300)
            self.assertNotIn('stun2.example', routes['STUN']['exact'])
            self.assertEqual(routes['PrivateTracker']['suffix'], {'private.example'})
            self.assertTrue(all(r['routing'] == 'direct' for r in rows))
            (root/'category-stun').write_text('include:stun-list\nkeyword:stun\n')
            with self.assertRaises(BuildError):
                net.route_values(Source(root), set(), set())

    def test_swapped_or_incomplete_snapshot_cannot_replace_good_inputs(self):
        files = {url: (net.CACHE/f).read_bytes() for f, url in net.FEEDS.items()}
        with TemporaryDirectory() as td, patch.object(net, 'CACHE', Path(td)), patch.object(net, 'LOCK', Path(td)/'lock'):
            sentinel = Path(td)/'peter-lowe.hosts'
            sentinel.write_bytes(b'prior snapshot')
            for changed in (b'incomplete', files[net.LOWE], files[net.LOWE+'&onlytrackers=1'].replace(
                    next(line for line in files[net.LOWE+'&onlytrackers=1'].splitlines() if line.startswith(b'127.')),
                    b'127.0.0.1 unrelated.invalid')):
                with self.assertRaises(BuildError):
                    net.sync(lambda url: files[url] if url == net.LOWE else changed)
                self.assertEqual(sentinel.read_bytes(), b'prior snapshot')

    def test_snapshot_matches_source_lock_and_keeps_feeds_distinct(self):
        ads, trackers, sites, lock = net.snapshot()
        self.assertTrue(trackers < ads)
        self.assertTrue(sites.isdisjoint(ads))
        self.assertEqual(lock['feeds'], net.FEEDS)
        self.assertEqual(lock['pt'], net.PT)
        with patch.object(net, 'LOCK') as changed:
            changed.read_bytes.return_value = json.dumps(lock | {'sha256': {}}).encode()
            with self.assertRaises(BuildError):
                net.snapshot()
