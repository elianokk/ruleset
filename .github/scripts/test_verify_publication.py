"""Exercise both CLI modes against small, complete publication snapshots."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('verify_publication.py').resolve()
CLIENT_FILES = (
    'Egern/APNs.yaml', 'Loon/APNs.lsr', 'Mihomo/APNs.yaml', 'Quantumult-X/APNs.list',
    'Shadowrocket/APNs.list', 'Stash/APNs.yaml', 'Surge/APNs.list', 'sing-box/APNs.json',
)
LEGACY_CI = ('.github/scripts/verify_publication.py', '.github/workflows/verify-publication.yml')
CURRENT_CI = LEGACY_CI + ('.github/scripts/test_verify_publication.py',)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class PublicationFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.repo = self.home / 'repo'
        self.repo.mkdir()
        self.archive = self.home / 'archive'
        self.files = dict.fromkeys(CLIENT_FILES, b'example\n')
        self.files['Egern/APNs.yaml'] = b'# Rule Count: 2\nip_cidr_set: [192.0.2.4/32]\nip_cidr6_set: [2001:db8::/32]\n'
        self.files['sing-box/APNs.json'] = b'{"rules":[{"ip_cidr":["192.0.2.4/32","2001:db8::/32"]}]}'
        self.artifact_digest = 'f30b9c685fe5a82ad79e610ff6de92c1c5c0d45f595567ba92129764a9337ce0'
        self.files['.ruleset/rule-file-counts.json'] = json.dumps(dict(
            rule_sets=1, rule_files=8, clients={Path(name).parts[0]: dict(
                files=1, rule_sets=1, formats={Path(name).suffix: 1}) for name in CLIENT_FILES},
        )).encode()
        geo = {name: {'sha256': sha(name.encode())}
               for name in ('Country.mmdb', 'ASN.mmdb', 'GeoIP.dat', 'GeoSite.dat')}
        for name in geo:
            self.files[f'Geo/{name}'] = name.encode()
        geo['GeoSite.dat']['client_artifacts_sha256'] = self.artifact_digest
        self.files['Geo/manifest.json'] = json.dumps({'resources': geo}).encode()
        self.files['DNS/DNS Hijacking.conf'] = b'example'
        for group in ('Apple DNS CN', 'DNS Accelerate CN', 'Google DNS CN'):
            for ext in ('txt', 'json', 'mrs', 'srs'):
                self.files[f'DNS/{group}.{ext}'] = b'example'
        self.receipt = dict(
            repository='elianokk/ruleset', status='verified', started_at='2020-01-01T03:30:00+08:00',
            sources_ready_at='2020-01-01T03:31:00+08:00', verified_at='2020-01-01T03:32:00+08:00',
            client_artifacts_sha256=self.artifact_digest,
            egern_hotfix={'subscription_count': 1, 'ipv6_cidr_count': 1},
        )


class SharedCloudPolicy(unittest.TestCase):
    def test_only_lan_gets_tailnets_and_only_ip_check_gets_the_exact_project(self):
        from verify_publication import verify_cloud_boundaries
        actions = {f'productionresultssa{i}.blob.core.windows.net' for i in range(20)}
        controls = {'controlplane.tailscale.com', 'login.tailscale.com', 'status.tailscale.com', 'tailscale.com'}
        project = 'ipgeo.vercel.app'
        scopes = {
            'GitHub': (actions, set()), 'Developer': (actions, set()),
            'LAN': (set(), {'ts.net'}), 'Tailscale': (controls, set()),
            'IP Check': ({project}, {'ipnow.sh'}), 'Vercel': ({'vercel.com'}, set()),
            'Privacy': ({'plausibleio.workers.dev'}, {'cloudflareinsights-cn.com'}),
        }
        self.assertEqual(verify_cloud_boundaries(scopes), 20)
        for name, exact, suffix in (
            ('Tailscale', controls, {'ts.net'}), ('Tailscale', controls, {'tailscale.com'}),
            ('Tailscale', controls - {'status.tailscale.com'}, set()), ('LAN', {'ts.net'}, set()),
            ('Other', {'device.example.ts.net'}, set()), ('IP Check', set(), {project}),
            ('IP Check', {project, 'other.vercel.app'}, set()),
            ('IP Check', {project}, {'sub.' + project}), ('Vercel', {project}, set()),
            ('Cloudflare', set(), {'playcover.workers.dev'}), ('Other', set(), {'dev'}),
        ):
            with self.subTest(name=name, suffix=suffix), self.assertRaisesRegex(ValueError, name):
                verify_cloud_boundaries(scopes | {name: (exact, suffix)})

    def test_tenant_namespaces_are_not_brand_or_developer_rules(self):
        from verify_publication import verify_cloud_boundaries
        hosts = {f'productionresultssa{i}.blob.core.windows.net' for i in range(20)}
        scopes = {'GitHub': (hosts, set()), 'Developer': (hosts, set())}
        for name, roots in {
            'Cloudflare': ('pages.dev', 'workers.dev', 'r2.dev', 'trycloudflare.com'),
            'Cloudflare CN': ('workers.dev', 'cloudflareinsights-cn.com'),
            'Atlassian': ('bitbucket.io',), 'FlyIO': ('fly.dev',), 'Heroku': ('herokuapp.com',),
            'Wikimedia': ('toolforge.org', 'wmcloud.org', 'wmflabs.org'),
            'Developer': ('vercel.app', 'now.sh', 'bitbucket.io', 'ts.net'),
            'Vercel': ('vercel.app', 'now.sh'), 'Other': ('pages.dev',),
        }.items():
            for root in roots:
                with self.subTest(name=name, root=root), self.assertRaisesRegex(ValueError, name):
                    verify_cloud_boundaries(scopes | {name: (scopes.get(name, (set(),))[0], {root})})

    def test_only_existing_product_accounts_can_share_actions_blob_storage(self):
        from verify_publication import verify_cloud_boundaries
        actions = {f'productionresultssa{i}.blob.core.windows.net' for i in range(20)}
        github = actions | {'copilotprodattachments.blob.core.windows.net'}
        developer = github | {'vscode.blob.core.windows.net'}
        scopes = {'GitHub': (github, set()), 'Developer': (developer, set())}
        self.assertEqual(verify_cloud_boundaries(scopes), 20)
        for name, host, suffix in (
            ('GitHub', 'vscode.blob.core.windows.net', False),
            ('Developer', 'other.blob.core.windows.net', False),
            ('GitHub', 'sub.productionresultssa3.blob.core.windows.net', False),
            ('Developer', 'productionresultssa19.blob.core.windows.net', True),
            ('GitHub', 'blob.core.windows.net', True), ('Developer', 'core.windows.net', True),
            ('Developer', 'windows.net', True), ('GitHub', 'Blob.Core.Windows.Net.', True),
        ):
            exact = scopes[name][0]
            bad = (exact, {host}) if suffix else (exact | {host}, set())
            with self.subTest(host=host), self.assertRaisesRegex(ValueError, 'Blob'):
                verify_cloud_boundaries(scopes | {name: bad})

    def test_both_subscriptions_must_publish_the_same_complete_actions_snapshot(self):
        from verify_publication import verify_cloud_boundaries
        accounts = [f'productionresultssa{i}.blob.core.windows.net' for i in range(200)]
        legacy = set(accounts[:20])
        reviewed = legacy.union(accounts[30:50], accounts[100:])
        # SHA-256 of the 140 sorted GitHub Meta hostnames, one per line, including final LF.
        self.assertEqual(sha(''.join(h + '\n' for h in sorted(reviewed)).encode()),
                         '590ef99b9239103591677f4a809ace566e7995e7b0187957463217b2704721e3')
        for hosts in (legacy, reviewed):
            verify_cloud_boundaries({'GitHub': (hosts, set()), 'Developer': (hosts, set())})
        with self.assertRaisesRegex(ValueError, 'GitHub Actions'):
            verify_cloud_boundaries({'GitHub': (reviewed, set()), 'Developer': (legacy, set())})


class SharedCloudPublication(PublicationFixture):
    """Change real client files in isolation, including all receipt digests."""

    def setUp(self):
        super().setUp()
        del self.receipt['egern_hotfix']
        names = ('GitHub', 'Developer', 'Tailscale', 'LAN', 'IP Check', 'Cloudflare', 'Cloudflare CN',
                 'Vercel', 'Heroku', 'FlyIO', 'Wikimedia', 'Atlassian', 'Bitbucket', 'Gitlab',
                 'Microsoft', 'Azure', 'Cloudflare IPFS', 'Vercel v0', 'Cloudflare AI Gateway',
                 'DoH', 'Game Downloads', 'Games Intl')
        for client in (Path(name).parent for name in CLIENT_FILES):
            directory = SCRIPT.parents[2] / client
            for name in names:
                for path in directory.glob(name + '.*'):
                    self.files[(client / path.name).as_posix()] = path.read_bytes()

    def verify(self):
        from verify_publication import verify_publication
        clients = {}
        rows = []
        for client in sorted(Path(name).parts[0] for name in CLIENT_FILES):
            paths = sorted(n for n in self.files if n.startswith(client + '/'))
            clients[client] = dict(files=len(paths), rule_sets=len({Path(n).stem for n in paths}),
                                   formats=Counter(Path(n).suffix for n in paths))
            rows.extend(dict(path=n, sha256=sha(self.files[n])) for n in paths)
        self.files['.ruleset/rule-file-counts.json'] = json.dumps(dict(
            clients=clients, rule_sets=clients['Quantumult-X']['rule_sets'], rule_files=len(rows))).encode()
        digest = sha(json.dumps(rows, separators=(',', ':'), sort_keys=True).encode())
        self.receipt['client_artifacts_sha256'] = digest
        geo = json.loads(self.files['Geo/manifest.json'])
        geo['resources']['GeoSite.dat']['client_artifacts_sha256'] = digest
        self.files['Geo/manifest.json'] = json.dumps(geo).encode()
        self.receipt['files'] = {name: sha(data) for name, data in self.files.items()}
        for name, data in self.files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (self.repo / 'publication.json').write_bytes(json.dumps(self.receipt).encode())
        return verify_publication(self.repo, set(self.files) | set(CURRENT_CI) | {'publication.json'},
                                  now=datetime.now(timezone.utc))

    def test_recounted_client_cannot_substitute_an_unlisted_bucket(self):
        self.verify()
        path = 'Quantumult-X/GitHub.list'
        self.files[path] = self.files[path].replace(b'productionresultssa19.', b'productionresultssa20.')
        with self.assertRaisesRegex(ValueError, path):
            self.verify()

    def test_domain_and_suffix_drift_in_real_client_files(self):
        for path, old, new in (
            ('Surge/Tailscale.list', b'DOMAIN,status.tailscale.com', b'DOMAIN-SUFFIX,ts.net'),
            ('Loon/LAN.lsr', b'DOMAIN-SUFFIX,ts.net', b'DOMAIN,ts.net'),
            ('Shadowrocket/IP Check.list', b'DOMAIN,ipgeo.vercel.app', b'DOMAIN-SUFFIX,ipgeo.vercel.app'),
            ('Quantumult-X/Cloudflare.list', b'host-suffix,cloudflare.com,', b'host-suffix,workers.dev,'),
        ):
            original = self.files[path]
            self.assertIn(old, original)
            self.files[path] = original.replace(old, new)
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, path):
                self.verify()
            self.files[path] = original

    def test_agreement_does_not_authorize_a_gap_in_the_actions_inventory(self):
        for path, data in self.files.items():
            if Path(path).stem in ('GitHub', 'Developer') and not path.endswith(('.mrs', '.srs')):
                self.files[path] = data.replace(b'productionresultssa7.', b'productionresultssa29.')
        with self.assertRaisesRegex(ValueError, 'GitHub Actions'):
            self.verify()

    def test_identical_but_wrong_mrs_files_do_not_prove_agreement(self):
        for client in ('Mihomo', 'Stash'):
            self.files[f'{client}/GitHub.mrs'] = self.files[f'{client}/Developer.mrs']
        with self.assertRaisesRegex(ValueError, 'Mihomo/GitHub.mrs'):
            self.verify()

    def test_additional_patterns_cannot_reopen_the_actions_namespace(self):
        path = 'sing-box/GitHub.json'
        rules = json.loads(self.files[path])
        rules['rules'][0]['domain_regex'] = [r'^productionresultssa\d+\.blob\.core\.windows\.net$']
        self.files[path] = json.dumps(rules).encode()
        with self.assertRaisesRegex(ValueError, path):
            self.verify()

    def test_removing_a_whole_subscription_from_all_clients_is_not_a_bypass(self):
        self.files = {p: data for p, data in self.files.items() if Path(p).stem != 'LAN'}
        with self.assertRaisesRegex(ValueError, 'Missing.*LAN'):
            self.verify()

    def test_unrelated_brand_cannot_import_a_tenant_suffix(self):
        for path, data in list(self.files.items()):
            if Path(path).stem == 'Bitbucket':
                self.files[path.replace('Bitbucket', 'Another Brand')] = data.replace(b'bitbucket.org', b'pages.dev')
        with self.assertRaisesRegex(ValueError, 'Another Brand.*pages.dev'):
            self.verify()

    def test_sing_box_binary_must_carry_its_json_domains(self):
        self.files['sing-box/Developer.srs'] = self.files['sing-box/GitHub.srs']
        with self.assertRaisesRegex(ValueError, 'sing-box/Developer.srs'):
            self.verify()

    def test_an_extra_stash_yaml_cannot_add_a_parallel_route(self):
        self.files['Stash/GitHub.yaml'] = b'payload:\n  - DOMAIN-SUFFIX,blob.core.windows.net\n'
        with self.assertRaisesRegex(ValueError, 'Stash/GitHub.yaml'):
            self.verify()

    def test_platform_aggregates_cannot_diverge_from_the_reference(self):
        path = 'Stash/Microsoft.mrs'
        self.files[path] = self.files['Stash/Azure.mrs']
        with self.assertRaisesRegex(ValueError, path):
            self.verify()


class PublicationCLI(PublicationFixture):
    def setUp(self):
        super().setUp()
        self.git('init', '--quiet')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), '-c', 'core.autocrlf=false', *args])

    def snapshot(self, ci=LEGACY_CI):
        self.receipt['files'] = {name: sha(data) for name, data in self.files.items()}
        self.receipt['files']['icons/old.png'] = 'legacy ignored entry'
        self.receipt['files']['Profiles/example.conf'] = 'legacy ignored entry'
        for name, data in (self.files | dict.fromkeys(ci, b'CI placeholder') | {
            'publication.json': json.dumps(self.receipt).encode(),
            'icons/current.png': b'manually managed', 'Profiles/example.conf': b'manually managed',
        }).items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.git('add', '--all')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '--quiet', '--no-gpg-sign', '-m', 'Test snapshot')
        self.commit = self.git('rev-parse', 'HEAD').decode().strip()
        tar = self.git('archive', '--format=tar', self.commit, '--', '.',
                       ':(exclude)Profiles/', ':(exclude)Mihomo/profiles/',
                       ':(exclude)Loon/profiles/', ':(exclude)icons/')
        with tarfile.open(fileobj=io.BytesIO(tar), mode='r:') as archive:
            archive.extractall(self.archive, filter='data')

    def run_cli(self, *args, env=None):
        settings = {k: v for k, v in os.environ.items() if k not in {'GITHUB_SHA', 'GITHUB_EVENT_NAME'}}
        return subprocess.run([sys.executable, '-P', '-B', str(SCRIPT), *args], cwd=self.repo if not args else self.home,
                              env=settings | (env or {}), capture_output=True, text=True, encoding='utf-8')

    def candidate(self, *args, **kwargs):
        return self.run_cli('--candidate-tree', str(self.archive), '--git-repo', str(self.repo),
                            '--candidate', self.commit, *args, **kwargs)

    def test_candidate_reads_a_separate_archive_without_independent_paths(self):
        self.snapshot()
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '--quiet', '--no-gpg-sign', '--allow-empty', '-m', 'Advance HEAD')
        result = self.candidate(env={'GITHUB_SHA': 'a' * 40, 'GITHUB_EVENT_NAME': 'schedule'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f'Verified {self.commit}: 27 managed files, 8 subscription files', result.stdout)
        self.assertIn('1 IPv4 entries and 1 IPv6 entries in 1 subscriptions', result.stdout)

    def test_checkout_accepts_current_ci_inventory(self):
        self.snapshot(CURRENT_CI)
        result = self.run_cli(env={'GITHUB_SHA': self.commit})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('27 managed files, 8 subscription files', result.stdout)

    def test_checkout_rejects_wrong_trigger_commit(self):
        self.snapshot()
        result = self.run_cli(env={'GITHUB_SHA': 'a' * 40})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Checkout differs from the triggering commit', result.stderr)

    def test_scheduled_checkout_requires_a_daily_refresh(self):
        self.snapshot()
        result = self.run_cli(env={'GITHUB_EVENT_NAME': 'schedule'})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('No verified daily refresh since', result.stderr)

    def test_candidate_rejects_missing_or_extra_files(self):
        self.snapshot()
        extra = self.archive / 'extra.txt'
        extra.write_bytes(b'extra')
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Candidate archive inventory mismatch: ['extra.txt']", result.stderr)
        extra.unlink()
        (self.archive / 'Geo/GeoIP.dat').unlink()
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Candidate archive inventory mismatch: ['Geo/GeoIP.dat']", result.stderr)

    def test_candidate_rejects_ci_files_from_another_tree(self):
        self.snapshot()
        (self.archive / LEGACY_CI[0]).write_bytes(b'different verifier')
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'Archive CI file differs from the candidate commit: {LEGACY_CI[0]}', result.stderr)

    def test_candidate_rejects_receipt_from_another_tree(self):
        self.snapshot()
        with (self.archive / 'publication.json').open('ab') as stream:
            stream.write(b'\n')
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Archive receipt differs from the candidate commit', result.stderr)

    def test_candidate_detects_digest_mismatch(self):
        self.snapshot()
        (self.archive / 'Mihomo/APNs.yaml').write_bytes(b'changed')
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('SHA-256 mismatch: Mihomo/APNs.yaml', result.stderr)

    def test_local_receipt_requires_candidate_mode_and_explicit_opt_in(self):
        self.receipt['status'] = 'local'
        for key in ('started_at', 'sources_ready_at', 'verified_at'):
            del self.receipt[key]
        self.snapshot()
        for result in (self.run_cli(), self.candidate()):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Missing verified ruleset receipt', result.stderr)
        result = self.candidate('--allow-local')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(self.run_cli('--allow-local').returncode, 0)

    def test_egern_hotfix_counts_still_checked(self):
        self.receipt['egern_hotfix']['ipv6_cidr_count'] = 2
        self.snapshot()
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Egern IPv6 counts differ from the hotfix receipt', result.stderr)

    def test_domain_type_drift_and_duplicate_rules_fail_even_after_recount(self):
        from verify_publication import verify_egern
        reference = {'rules': [{'domain': ['cdn.example.org'], 'domain_suffix': ['service.test']}]}
        good = b'# Rule Count: 2\ndomain_set: [cdn.example.org]\ndomain_suffix_set: [service.test]\n'
        self.assertEqual(verify_egern('Example', good, reference), (0, 0))
        wrong = good.replace(b'domain_set:', b'domain_suffix_set:').replace(b'domain_suffix_set: [service', b'domain_set: [service')
        with self.assertRaisesRegex(ValueError, 'domain_set differs'):
            verify_egern('Example', wrong, reference)
        duplicate = good.replace(b'Count: 2', b'Count: 3').replace(b'[service.test]', b'[service.test, service.test]')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            verify_egern('Example', duplicate, reference)

    def test_egern_ipv6_in_ipv4_column_fails_even_with_valid_digests(self):
        replacement = b'# Rule Count: 2\nip_cidr_set: [192.0.2.4/32, 2001:db8::/32]\n'
        self.files['Egern/APNs.yaml'] = replacement
        rows = [{'path': name, 'sha256': sha(self.files[name])} for name in sorted(CLIENT_FILES)]
        adjusted = sha(json.dumps(rows, separators=(',', ':'), sort_keys=True).encode())
        self.receipt['client_artifacts_sha256'] = adjusted
        geo = json.loads(self.files['Geo/manifest.json'])
        geo['resources']['GeoSite.dat']['client_artifacts_sha256'] = adjusted
        self.files['Geo/manifest.json'] = json.dumps(geo).encode()
        self.snapshot()
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('wrong IP family in ip_cidr_set for 2001:db8::/32', result.stderr)

    def test_equal_file_counts_cannot_hide_a_renamed_subscription(self):
        self.files['Loon/Unexpected.lsr'] = self.files.pop('Loon/APNs.lsr')
        rows = [{'path': name, 'sha256': sha(data)} for name, data in sorted(self.files.items())
                if name.split('/')[0] in {Path(path).parts[0] for path in CLIENT_FILES}]
        adjusted = sha(json.dumps(rows, separators=(',', ':'), sort_keys=True).encode())
        self.receipt['client_artifacts_sha256'] = adjusted
        geo = json.loads(self.files['Geo/manifest.json'])
        geo['resources']['GeoSite.dat']['client_artifacts_sha256'] = adjusted
        self.files['Geo/manifest.json'] = json.dumps(geo).encode()
        self.snapshot()
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Loon: subscription names differ', result.stderr)

    def test_candidate_rejects_unexpected_public_ci_files(self):
        self.snapshot(CURRENT_CI + ('.github/scripts/unknown.py',))
        result = self.candidate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Unexpected public CI inventory', result.stderr)
