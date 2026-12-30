"""Exercise both CLI modes against small, complete publication snapshots."""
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


class PublicationCLI(unittest.TestCase):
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
