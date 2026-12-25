import hashlib
import io
import json
import os
import runpy
import shutil
import tarfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import build
import external_sources as external
import loyalsoldier as loyal
import network_sources as net
import review
import sync
from build import BuildError
from resolver import Source


def tarball(files):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:gz') as archive:
        root = tarfile.TarInfo('repo/')
        root.type = tarfile.DIRTYPE
        archive.addfile(root)
        for name, data in files.items():
            entry = tarfile.TarInfo('repo/' + name)
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    return buffer.getvalue()


def upstream(files, commit='a' * 40):
    return Mock(side_effect=[json.dumps({'sha': commit}).encode(), tarball(files)])


class ExternalSourceTests(unittest.TestCase):
    def setUp(self):
        self.state = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.multiple(external, STATE=self.state, CACHE=self.state / 'cache',
                                         CANON=self.state / 'canonical'))
        self.enterContext(patch.object(review, 'STATE', self.state))

    def test_required_files_cannot_come_from_unrelated_or_unsafe_paths(self):
        for name, error in [('docs/rules.txt', 'missing expected files.*rules.txt'),
                            ('../rules.txt', 'unsafe archive member')]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, error):
                external.extract_named_files(tarball({name: b'rules'}), ['rules.txt'])

    def test_agh_rejects_lost_manifest_exceptions_and_empty_watchlist_before_writing(self):
        files = {'rules.txt': b'- "||Ads.Example^"', 'watchlist.txt': b'||watch.example^',
                 'user_rules.yaml': b'@@||keep.example^', 'gen-own-ruleset.py': b'',
                 'business_allow.yaml': b'- DOMAIN,a.example,DIRECT\n- IP-ASN,123,DIRECT'}
        report, _ = external.sync_agh(upstream(files))
        self.assertEqual(report['block_domains'], ['ads.example'])
        self.assertEqual(report['allow_domains'], ['keep.example'])
        self.assertEqual([r['domain'] for r in report['business_allow_rules']], ['a.example'])
        manifest = {'business_allow': {'domains': ['keep.example', 'login.example']}}
        (self.state / 'build-manifest.json').write_text(json.dumps(manifest))
        before = {p: p.read_bytes() for p in self.state.rglob('*') if p.is_file()}
        with self.assertRaisesRegex(BuildError, 'removed.*login.example'):
            external.sync_agh(upstream(files, 'b' * 40))
        files.update({'user_rules.yaml': b'@@||keep.example^\n@@||login.example^', 'watchlist.txt': b'! empty'})
        with self.assertRaisesRegex(ValueError, 'unexpectedly empty'):
            external.sync_agh(upstream(files, 'c' * 40))
        self.assertEqual({p: p.read_bytes() for p in self.state.rglob('*') if p.is_file()}, before)

    def test_ai_rejects_bad_payload_items_with_their_position(self):
        with patch.object(external, 'yaml', None), self.assertRaisesRegex(RuntimeError, 'PyYAML'):
            external.parse_ai_provider_files({'OpenAI.yaml': b'payload: []'})
        for rule, error in [(None, 'rule 2 is not a string'), ('DOMAIN', 'rule 2 has no value'),
                            ('IP-ASN,AS123', 'invalid IP-ASN.*item 2'),
                            ('IP-CIDR6,10.0.0.0/8', 'family mismatch.*item 2'),
                            ('DOMAIN,*.example', 'invalid domain rule.*item 2'),
                            ('DOMAIN-KEYWORD,a b', 'invalid domain-keyword.*item 2'),
                            ('DOMAIN-REGEX, ', 'empty domain-regex.*item 2')]:
            data = json.dumps({'payload': ['DOMAIN,ok.example', rule]}).encode()
            with self.subTest(rule=rule), self.assertRaisesRegex(ValueError, error):
                external.parse_ai_provider_files({'OpenAI.yaml': data})

    def test_ai_exact_match_does_not_approve_a_suffix_or_a_neighbor(self):
        external.CANON.mkdir()
        (external.CANON / 'OpenAI.canonical.txt').write_bytes(
            b'# pinned\n\nDOMAIN,API.Example.\nDOMAIN-SUFFIX,cdn.example\nDOMAIN-KEYWORD,cdn\n')
        files = dict.fromkeys(external.AI_FILES, b'payload: []')
        files['OpenAI.yaml'] = json.dumps({'payload': [
            'DOMAIN,api.example', 'DOMAIN-SUFFIX,api.example',
            'DOMAIN,img.cdn.example', 'DOMAIN,othercdn.example']}).encode()
        report, _ = external.sync_ai(upstream(files))
        missing = report['providers']['OpenAI']['missing_domains']
        self.assertEqual([(r['kind'], r['value'], r['status']) for r in missing], [
            ('DOMAIN-SUFFIX', 'api.example', 'candidate'), ('DOMAIN', 'othercdn.example', 'candidate')])

        archive = external.CACHE / 'ai-providers/source.tar.gz'
        archive.write_bytes(archive.read_bytes() + b'changed')
        with self.assertRaisesRegex(ValueError, 'archive does not match the source lock'):
            external.sync_ai(upstream(files))
        self.assertEqual(json.loads((self.state / 'ai-providers-diff.json').read_bytes()), report)


class NetworkSourceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.multiple(net, CACHE=self.root, LOCK=self.root / 'network-lock.json',
                                         LICENSE=self.root / 'LICENSE', LAN_SOURCE=self.root / 'lan.txt',
                                         LAN_REPORT=self.root / 'lan-report.json'))

    def test_invalid_lan_cannot_replace_the_last_good_report(self):
        with self.assertRaisesRegex(BuildError, 'source is missing'):
            net.parse_lan()
        net.LAN_SOURCE.write_bytes(b'# local\nDOMAIN,Router.\nIP-CIDR6,fd00::/8,no-resolve')
        exact, suffix, cidrs, report = net.parse_lan()
        self.assertEqual((exact, suffix, cidrs), ({'router'}, set(), ['fd00::/8']))
        self.assertFalse(report['upstream_private_used'])
        for rule, error in [('', 'source is empty'), ('DOMAIN', 'line 2: missing value'),
                            ('DOMAIN,*.lan', 'invalid host'), ('DOMAIN,a,DIRECT', 'line 2: domain options'),
                            ('DOMAIN,Router.\nDOMAIN,router', 'line 3: duplicate DOMAIN router'),
                            ('IP-CIDR,10.0.0.0/8,DIRECT', 'line 2: invalid IP options'),
                            ('IP-CIDR,10.0.0.1/8', 'line 2: invalid CIDR'),
                            ('IP-CIDR6,10.0.0.0/8', 'line 2: IP family'),
                            ('IP-CIDR6,fd00::/8\nIP-CIDR6,fd00::/8,no-resolve', 'line 3: duplicate CIDR'),
                            ('DOMAIN-KEYWORD,lan', 'line 2: unsupported rule type')]:
            with self.subTest(rule=rule):
                net.LAN_SOURCE.write_bytes(b'# local\n' + rule.encode())
                with self.assertRaisesRegex(BuildError, error):
                    net.parse_lan()
                self.assertEqual(json.loads(net.LAN_REPORT.read_bytes()), report)

    def test_route_conflicts_and_too_few_distinct_stun_hosts_leave_rows_intact(self):
        net.LAN_SOURCE.write_bytes(b'DOMAIN,router')
        data = self.root / 'data'
        data.mkdir()
        hosts = [f'full:s{i}.example' for i in range(299)]
        (data / 'category-stun').write_text('\n'.join(hosts + ['domain:s0.example']))
        source = Source(data)
        for rows, error in [([{'name': 'Lan'}], 'Duplicate optional route'), ([], 'STUN source unexpectedly small')]:
            with self.subTest(rows=rows):
                before = rows.copy()
                with self.assertRaisesRegex(BuildError, error):
                    net.add_routes(rows, source, set(), set())
                self.assertEqual(rows, before)

    def test_pt_definition_failures_identify_the_file(self):
        name = 'src/packages/site/definitions/bad.ts'
        for field, error in [('isDead: false', 'unsupported site status'), ('isDead: null,', 'invalid status'),
                             ('urls: ["https://user@pt.example"],', 'invalid URL'), ('urls: [],', 'empty site')]:
            data = f'  type: "private",\n  {field}'.encode()
            with self.subTest(field=field), self.assertRaisesRegex(BuildError, f'{name}: PT-depiler: {error}'):
                net.parse_archive(tarball({name: data}))

    @staticmethod
    def pt_files():
        prefix = 'src/packages/site/definitions/'
        sites = {f'{prefix}{i}.ts': f'  type: "private",\n  urls: ["https://pt{i}.example"],'.encode()
                 for i in range(220)}
        return {**sites, prefix + 'public.ts': b'  type: "public",', 'README': b'ignored', 'LICENSE': b'MIT License'}

    def test_pt_public_site_cannot_meet_the_minimum_or_bypass_license_review(self):
        files = self.pt_files()
        net.LICENSE.write_bytes(b'MIT License - previous text')
        with self.assertRaisesRegex(BuildError, 'Review updated.*license'):
            net.parse_archive(tarball(files))
        del files['src/packages/site/definitions/0.ts']
        with self.assertRaisesRegex(BuildError, 'check definitions or license'):
            net.parse_archive(tarball(files))

    def test_network_sync_enforces_pin_counts_and_ten_percent_shrink_boundary(self):
        def feed(url, count):
            hosts = ''.join(f'127.0.0.1 ad{i}.example\n' for i in range(count))
            return f'# entries: {count}\n# this URL: {url}\n{hosts}'.encode()

        api = f'https://api.github.com/repos/{net.PT}/commits/master'
        replies = {url: feed(url, count) for url, count in zip(net.FEEDS.values(), [3500, 1000])}
        replies[api] = b'{"sha":"master"}'
        fetch = replies.__getitem__
        with self.assertRaisesRegex(BuildError, 'Invalid PT-depiler revision'):
            net.sync(fetch)
        self.assertFalse(net.LOCK.exists())
        commit = 'a' * 40
        replies[api] = json.dumps({'sha': commit}).encode()
        replies[f'https://codeload.github.com/{net.PT}/tar.gz/{commit}'] = tarball(self.pt_files())
        lock = net.sync(fetch)
        self.assertEqual(lock['counts']['sites'], 220)
        before = (net.CACHE / 'peter-lowe.hosts').read_bytes()
        replies[net.LOWE] = feed(net.LOWE, 3149)
        with self.assertRaisesRegex(BuildError, 'shrank over 10%: ads'):
            net.sync(fetch)
        self.assertEqual((net.CACHE / 'peter-lowe.hosts').read_bytes(), before)
        self.assertEqual(json.loads(net.LOCK.read_bytes()), lock)
        replies[net.LOWE] = feed(net.LOWE, 3150)
        lock = net.sync(fetch)
        self.assertEqual(lock['counts']['ads'], 3150)

        lock['counts']['ads'] += 1
        net.LOCK.write_bytes(net.encoded(lock))
        with self.assertRaisesRegex(BuildError, 'count mismatch'):
            net.snapshot()
        (net.CACHE / 'pt-sites.json').write_bytes(b'{}')
        with self.assertRaisesRegex(BuildError, 'cached sites differ'):
            net.sync(fetch)


class SyncBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.multiple(sync, STATE=self.root, CACHE=self.root / 'cache'))

    def test_cli_stops_after_three_api_failures_and_token_stays_on_api(self):
        errors = io.StringIO()
        self.enterContext(patch.dict(os.environ, GH_TOKEN='test-token'))
        with (patch.multiple(build, ROOT=self.root, STATE=self.root, CACHE=sync.CACHE),
              patch.object(review, 'STATE', self.root), redirect_stderr(errors),
              patch('urllib.request.urlopen', side_effect=[TimeoutError(s) for s in ('a', 'b', 'offline')]) as send,
              self.assertRaises(SystemExit) as exit_status):
            runpy.run_path(sync.__file__, run_name='__main__')
        self.assertEqual(exit_status.exception.code, 1)
        self.assertIn('SOURCE SYNC FAILED: offline', errors.getvalue())
        self.assertEqual([c.args[0].get_header('Authorization') for c in send.call_args_list],
                         ['Bearer test-token'] * 3)
        self.assertFalse((self.root / 'source-lock.json').exists())
        with patch('urllib.request.urlopen', return_value=io.BytesIO(b'archive')) as send:
            self.assertEqual(sync.fetch('https://codeload.github.com/repo'), b'archive')
        self.assertFalse(send.call_args.args[0].has_header('Authorization'))

    def test_v2fly_parent_entry_is_rejected_before_staging(self):
        with self.assertRaisesRegex(ValueError, 'unsafe data rule filename'):
            sync._rule_files(tarball({'data/..': b'example.org'}), 'data')

    def test_identical_metacube_services_produce_no_candidates_or_mismatches(self):
        data = self.root / 'data'
        data.mkdir()
        files = {}
        for i in range(sync.MIN_GEOSITE_FILES):
            (data / f'service{i}').write_bytes(b'full:Api.Example.\ncdn.example')
            files[f'geo/geosite/service{i}.list'] = b'+.cdn.example\napi.example'
        source = Source(data)
        self.assertEqual(sync.source_values(source, 'absent'), set())
        with patch.object(sync, 'fetch', upstream(files)):
            result = sync.sync_metacube(source)
        self.assertEqual(result['common_named_files'], len(files))
        self.assertEqual((result['candidate_count'], result['content_mismatch_count']), (0, 0))
        self.assertEqual((self.root / 'metacube-candidates.jsonl').read_bytes(), b'')

        lock = self.root / 'registry/metacube-lock.json'
        lock.write_text(json.dumps(json.loads(lock.read_bytes()) | {'repository': 'other/repo'}))
        with patch.object(sync, 'fetch', side_effect=TimeoutError('offline')):
            self.assertEqual(sync.sync_metacube(source)['mode'], 'unavailable')

    def test_first_ai_outage_keeps_audit_commit_separate_from_verified_locks(self):
        commit = 'b' * 40
        (self.root / 'ai-providers-diff.json').write_text(json.dumps({'commit': commit}))
        report = {}
        with (patch.object(sync, 'sync_agh', return_value=({}, {'commit': 'agh'})),
              patch.object(sync, 'sync_ai', side_effect=TimeoutError('offline')),
              patch.object(net, 'sync', return_value={'commit': 'network'})):
            locks = sync._sync_supplementary(report)
        self.assertEqual(locks, {'agh': {'commit': 'agh'}, 'network': {'commit': 'network'}})
        audit = report['ai_providers']
        self.assertEqual((audit['mode'], audit['cached_commit']), ('unavailable', commit))
        self.assertNotIn('retained_lock', audit)


class ReleaseBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.state = Path(self.enterContext(TemporaryDirectory()))
        self.directory = self.state / 'cache' / loyal.DIRECTORY.name
        shutil.copytree(loyal.DIRECTORY, self.directory)
        self.path = self.directory / 'lock.json'
        self.lock = json.loads(self.path.read_bytes())

    def test_untrusted_release_never_falls_back_to_a_good_cache(self):
        url, digest = self.lock['url'], self.lock['sha256']
        data = {'name': 'geosite.dat', 'size': self.lock['size'], 'browser_download_url': url}
        check = {'name': 'geosite.dat.sha256sum', 'browser_download_url': url + '.sha256sum'}
        release = {'tag_name': self.lock['tag'], 'assets': [data, check]}
        checksum = (digest + '  geosite.dat').encode()
        bad_url = {'browser_download_url': 'https://other.example/download'}
        bad_digest = {'digest': 'sha256:' + '0' * 64}
        for change, body, error in [
            ({'tag_name': 'latest'}, None, 'release tag'),
            ({'tag_name': '200001010000'}, None, 'rolled-back'),
            ({'draft': True}, None, 'rolled-back'), ({'prerelease': True}, None, 'rolled-back'),
            ({'assets': [data | bad_url, check]}, None, 'asset URL'),
            ({'assets': [data, check | bad_url]}, None, 'asset URL'),
            ({}, checksum.replace(b'geosite', b'geoip'), 'checksum file'),
            ({'assets': [data | bad_digest, check]}, checksum, 'digest differs'),
            ({}, b'0' * 64 + b'  geosite.dat', 'modified a pinned release'),
        ]:
            with self.subTest(change=change, error=error):
                fetch = Mock(side_effect=[json.dumps(release | change).encode(), body])
                with self.assertRaisesRegex(BuildError, error):
                    loyal.sync(fetch, self.directory)
                self.assertEqual(fetch.call_count, 1 if body is None else 2)
                self.assertEqual(json.loads(self.path.read_bytes()), self.lock)
        self.assertEqual(hashlib.sha256((self.directory / 'geosite.dat').read_bytes()).hexdigest(), digest)

    def test_outage_cannot_hide_mismatched_cache_origin_or_inventory(self):
        for change, error in [({'url': self.lock['url'] + '.other'}, 'origin'),
                              ({'inventory': self.lock['inventory'] | {'CN': 1}}, 'counts differ')]:
            self.path.write_text(json.dumps(self.lock | change))
            with self.subTest(error=error), self.assertRaisesRegex(BuildError, error):
                loyal.sync(Mock(side_effect=TimeoutError('offline')), self.directory)

    def test_cli_reports_verified_offline_pin_and_run_identity(self):
        registry = self.state / 'registry'
        registry.mkdir()
        (registry / 'geosite-release-migrations.json').write_text('{}')
        output = io.StringIO()
        with (patch.multiple(build, STATE=self.state, CACHE=self.directory.parent),
              patch.object(sync, 'fetch', side_effect=TimeoutError('offline')),
              patch.dict(os.environ, GITHUB_RUN_ID='123', GITHUB_RUN_ATTEMPT='2'), redirect_stdout(output)):
            runpy.run_path(loyal.__file__, run_name='__main__')
        expected = {'mode': 'verified-cache', 'tag': self.lock['tag'], 'error': 'TimeoutError',
                    'run_id': '123', 'run_attempt': '2'}
        self.assertEqual(json.loads(output.getvalue()), expected)
        self.assertEqual(json.loads((self.state / 'loyalsoldier-sync.json').read_bytes()), expected)
