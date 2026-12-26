import datetime as dt
import unittest
import json
import tempfile
from pathlib import Path
from collections import Counter
from ipaddress import ip_network
from unittest.mock import patch

from build import BuildError, retired_domains
from daily_refresh import BEIJING, check_published
from lifecycle import (candidates_for_review, fail_record, held_retirements, observation, probe_domain,
                       restore_delegations, spread_active)
from publication_changes import change, changed_names, pending_changes, registry_changes, upstream_changes
from quality_report import candidates, classify_upstream, ip_reviews
from routing_quality import verified_use
from service_policy import check_migrations, check_route_categories, retire_services


class PushArtifactTests(unittest.TestCase):
    def setUp(self):
        import apns
        import verify

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(verify, 'ROOT', root))
        self.enterContext(patch.object(verify, 'STATE', root / '.ruleset'))
        source = root / 'apns.txt'
        source.write_text('DOMAIN,push.example\nDOMAIN-KEYWORD,notify\nIP-CIDR,192.0.2.1/32,no-resolve\n')
        self.enterContext(patch.object(apns, 'SOURCE', source))
        self.manifest = {'rules': apns.render(root, None, None, skip_compile=True)}
        for client in ('Mihomo', 'Stash', 'sing-box'):
            for name in self.manifest['rules'][0]['client_artifacts'][client]:
                if name.endswith(('.srs', '.mrs')):
                    path = root / client / name
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(b'compiled')
        self.source = root / 'sing-box/APNs.json'
        self.report = root / '.ruleset/apns-report.json'

    def test_only_one_combined_push_rule_can_be_published(self):
        import verify

        verify.verify_apns(self.manifest)
        source = json.loads(self.source.read_bytes())
        rule, = source['rules']
        for rules in [[], [rule, {'domain': ['extra.example']}], [rule | {'port': [80]}],
                      [rule | {'domain': ['push.example'] * 2}], [rule | {'domain_keyword': []}]]:
            self.source.write_text(json.dumps(source | {'rules': rules}))
            with self.subTest(rules=rules), self.assertRaisesRegex(RuntimeError, 'APNs JSON'):
                verify.verify_apns(self.manifest)

    def test_push_report_cannot_hide_counts_or_mrs_limitations(self):
        import verify

        report = json.loads(self.report.read_bytes())
        self.report.write_text(json.dumps(report | {'source_rules': 0}))
        with self.assertRaisesRegex(RuntimeError, 'source count'):
            verify.verify_apns(self.manifest)
        report['formats']['Stash']['unrepresented'] = []
        self.report.write_text(json.dumps(report))
        with self.assertRaisesRegex(RuntimeError, 'Stash.*keyword'):
            verify.verify_apns(self.manifest)


class PublicationTests(unittest.TestCase):
    def test_inventory_verifies_final_text_headers_and_rule_metadata(self):
        import build
        import docs
        import verify

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for client in build.CLIENTS:
                (root / client).mkdir()
            path = root / 'Surge' / 'Sample.list'
            path.write_bytes(b'DOMAIN,sample.example\n')
            rows = [{'name': 'Sample', 'total': 1, 'exact_count': 1,
                     'client_artifacts': {'Surge': [path.name]}}]
            manifest = {'rules': rows, 'repository': 'owner/ruleset',
                        'inventory_sha256': build.inventory_fingerprint(rows)}
            with patch.object(build, 'ROOT', root), patch.object(docs, 'ROOT', root), patch.object(verify, 'ROOT', root):
                files = {'Surge/Sample.list'}
                manifest['client_artifacts_sha256'] = build.artifact_inventory_fingerprint(files)
                docs.write_text_rule_headers(manifest)
                with self.assertRaisesRegex(RuntimeError, 'client_artifacts_sha256'):
                    verify.verify_client_inventory(manifest)
                manifest['client_artifacts_sha256'] = build.artifact_inventory_fingerprint(files)
                docs.write_text_rule_headers(manifest)
                verify.verify_client_inventory(manifest)
                rows[0]['exact_count'] = 2
                with self.assertRaisesRegex(RuntimeError, 'inventory_sha256'):
                    verify.verify_client_inventory(manifest)

    def test_inventory_rejects_duplicate_or_unrelated_files_even_with_matching_hashes(self):
        import build
        import verify

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for client in build.CLIENTS:
                (root / client).mkdir()
            (root / 'Surge' / 'Sample.list').write_bytes(b'DOMAIN,sample.example\n')
            with patch.object(build, 'ROOT', root), patch.object(verify, 'ROOT', root):
                digest = build.artifact_inventory_fingerprint({'Surge/Sample.list'})
                for name, files in [('Sample', ['Sample.list'] * 2), ('Other', ['Sample.list'])]:
                    rows = [{'name': name, 'client_artifacts': {'Surge': files}}]
                    manifest = dict(rules=rows, inventory_sha256=build.inventory_fingerprint(rows),
                                    client_artifacts_sha256=digest)
                    with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, 'Surge/Sample.list'):
                        verify.verify_client_inventory(manifest)

    def test_inventory_does_not_accept_orphans_or_missing_artifacts(self):
        import build
        import verify

        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for client in build.CLIENTS:
            (root / client).mkdir()
        rows = [{'name': 'Sample', 'client_artifacts': {'Surge': ['Sample.list']}}]
        manifest = dict(rules=rows, inventory_sha256=build.inventory_fingerprint(rows))
        with patch.object(build, 'ROOT', root), patch.object(verify, 'ROOT', root):
            with self.assertRaisesRegex(BuildError, 'missing.*Surge/Sample.list'):
                verify.verify_client_inventory(manifest)
            (root / 'Surge/Old.list').write_bytes(b'DOMAIN,old.example\n')
            with self.assertRaisesRegex(RuntimeError, 'orphan.*Old.list'):
                verify.verify_client_inventory(manifest)

    def test_compiler_proofs_cannot_hide_missing_conflicting_or_obsolete_files(self):
        import build
        import hashlib
        import verify

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(verify, 'ROOT', root))
        built = dict(name='Sample', exact_count=1, total=1, routing='direct')
        portable = {'domain': ['api.example']}
        proofs = {}
        compiler = {'mihomo': 'a' * 64}
        digest = build.digest_rules(['api.example'], [], build.MIHOMO_VERSION)

        def expect_failure(reason):
            with self.assertRaisesRegex(RuntimeError, reason):
                verify.verify_subscription(built, portable, {}, proofs, compiler)

        expect_failure('missing or empty.*Mihomo')
        for client in ('Mihomo', 'Stash'):
            path = root / client / 'Sample.mrs'
            path.parent.mkdir()
            path.write_bytes(client.encode())
            expect_failure('binary mismatch: ' + client)
            proofs['Sample:' + client] = dict(input=digest, compiler_sha256=compiler['mihomo'],
                                               output_sha256=hashlib.sha256(client.encode()).hexdigest())
        expect_failure('Stash MRS mismatch')
        (root / 'Mihomo/Sample-IP.mrs').write_bytes(b'obsolete ranges')
        expect_failure('orphan IP MRS')

    def test_regional_and_blocker_boundaries_precede_binary_checks(self):
        import verify
        from pcdn import Rules

        blocked = {'Ads': Rules('DOMAIN-SUFFIX,ads.example')}
        for suffix, reason in [('in.th', 'independent'), ('ads.example', 'Blocked suffix')]:
            built = dict(name='China', suffix_count=1, total=1)
            with self.subTest(suffix=suffix), self.assertRaisesRegex(RuntimeError, reason):
                verify.verify_subscription(built, {'domain_suffix': [suffix]}, blocked, {}, {})

    def test_geo_uses_the_locked_release_and_checks_the_actual_bytes(self):
        import verify
        import hashlib

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(verify, 'ROOT', root))
        geo = root / 'Geo'
        geo.mkdir()
        resources = {}
        commit = 'a' * 40
        for name in ('Country.mmdb', 'GeoIP.dat', 'GeoSite.dat', 'ASN.mmdb'):
            (geo / name).write_bytes(name.encode())
            resources[name] = {'sha256': hashlib.sha256(name.encode()).hexdigest()}
        for name, file in [('Country.mmdb', 'Country-without-asn.mmdb'), ('GeoIP.dat', 'geoip.dat')]:
            resources[name].update(source='Loyalsoldier/geoip', repository_commit=commit,
                                   upstream_sha256=resources[name]['sha256'],
                                   source_url=f'https://raw.githubusercontent.com/Loyalsoldier/geoip/{commit}/{file}')
        resources['ASN.mmdb']['source'] = 'DB-IP Lite ASN'
        for name, change, revision, message in [
            ('GeoSite.dat', {'sha256': '0' * 64}, commit, 'checksum mismatch'),
            ('GeoIP.dat', {}, 'main', 'invalid locked'),
            ('GeoIP.dat', {'repository_commit': 'b' * 40}, commit, 'locked Loyalsoldier'),
            ('Country.mmdb', {'source_url': 'https://other.example'}, commit, 'source URL'),
            ('GeoIP.dat', {'upstream_sha256': '0' * 64}, commit, 'upstream checksum'),
            ('ASN.mmdb', {'source': 'unknown'}, commit, 'ASN.mmdb source'),
        ]:
            with self.subTest(change=change, name=name), patch.dict(resources[name], change):
                (geo / 'manifest.json').write_text(json.dumps({'resources': resources}))
                with self.assertRaisesRegex(RuntimeError, message):
                    verify.verify_geo({'china_ip_source': {'commit': revision}})

    def test_ip_inventory_checks_family_counts_and_actual_ranges_including_empty_sets(self):
        from verify import verify_ip_inventory

        cidrs = ['192.0.2.0/24', '2001:db8::/48']
        counts = dict(ip_cidr_count=2, ip_cidr4_count=1, ip_cidr6_count=1)
        rows = {'Platform': counts, 'Empty': {}}
        expected = {'Platform': set(cidrs)}
        rules = {'Platform': {'ip_cidr': cidrs}, 'Empty': {}}
        verify_ip_inventory(rows, expected, rules.__getitem__)
        for change in [{'ip_cidr_count': 1}, {'ip_cidr4_count': True}, {'ip_cidr6_count': 0}]:
            with (self.subTest(change=change), patch.dict(counts, change),
                  self.assertRaisesRegex(RuntimeError, 'Unexpected IP counts: Platform')):
                verify_ip_inventory(rows, expected, rules.__getitem__)
        for name, addresses in [('Platform', [cidrs[0], '2001:db8:1::/48']), ('Empty', cidrs),
                                ('Platform', cidrs + cidrs)]:
            with (self.subTest(name=name), patch.dict(rules[name], ip_cidr=addresses),
                  self.assertRaisesRegex(RuntimeError, 'source mismatch: ' + name)):
                verify_ip_inventory(rows, expected, rules.__getitem__)

    def test_ordinary_sing_box_rule_cannot_hide_an_extra_match_or_a_wrong_total(self):
        import verify

        built = dict(name='Sample', exact_count=1, suffix_count=0, ip_cidr_count=0, total=1)
        source = {'domain': ['api.example']}
        for change in [{'domain_keyword': ['example']}, {'domain': 'x'}, {'domain': ['a', 'a']},
                       {'domain_suffix': [False]}, {'ip_cidr': None}]:
            with self.subTest(change=change), self.assertRaisesRegex(RuntimeError, 'Sample'):
                verify.verify_portable_rule(built, source | change)
        with self.assertRaisesRegex(RuntimeError, 'Sample'):
            verify.verify_portable_rule(dict(built, total=2), source)
        verify.verify_portable_rule(built, source)

    def test_text_artifact_rejects_duplicate_yaml_domains(self):
        import verify

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'Sample.yaml'
            built = dict(name='Sample', routing='direct', total=1)
            source = {'domain': ['example.test']}
            path.write_text('domain_set: [example.test, example.test]\n')
            with self.assertRaisesRegex(RuntimeError, 'Egern/Sample.yaml'):
                verify.verify_text_artifact('Egern', path, built, source)
            path.write_text('domain_set: [example.test]\n')
            verify.verify_text_artifact('Egern', path, built, source)

    def test_egern_requires_unique_domain_sections_before_ips(self):
        import verify

        source = {'domain': ['sample.test'], 'ip_cidr': ['192.0.2.1/32']}
        built = dict(name='Sample', routing='direct', total=2)
        domains = 'domain_set: [sample.test]\n'
        ips = 'ip_cidr_set: [192.0.2.1/32]\n'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'Sample.yaml'
            for invalid in (ips + domains, 'domain_set: [other.test]\n' + domains + ips):
                path.write_text(invalid)
                with self.subTest(yaml=invalid), self.assertRaisesRegex(RuntimeError, 'Egern/Sample.yaml'):
                    verify.verify_text_artifact('Egern', path, built, source)
            path.write_text(domains + ips)
            verify.verify_text_artifact('Egern', path, built, source)

    def test_text_artifact_rejects_unexpected_options_and_wrong_actions(self):
        import verify

        source = {'domain': ['sample.test'], 'ip_cidr': ['192.0.2.1/32']}
        built = dict(name='Sample', routing='direct', total=2)
        with tempfile.TemporaryDirectory() as folder:
            for client, domain, ip in [
                ('Surge', 'DOMAIN,sample.test', 'IP-CIDR,192.0.2.1/32,no-resolve'),
                ('Quantumult-X', 'host,sample.test,direct', 'ip-cidr,192.0.2.1/32,direct,no-resolve'),
            ]:
                path = Path(folder) / 'Sample.list'
                path.write_text(f'{domain}\n{ip}\n')
                verify.verify_text_artifact(client, path, built, source)
                invalid = [('DOMAIN', ip), (domain, domain), (domain + ',extra', ip), (domain, ip + ',extra'), (ip, domain),
                           (domain, ip.removesuffix(',no-resolve')), (domain, ip.replace('cidr', 'cidr6').replace('CIDR', 'CIDR6'))]
                if client == 'Quantumult-X':
                    invalid.append((domain.replace('direct', 'proxy'), ip))
                for first, second in invalid:
                    path.write_text(f'{first}\n{second}\n')
                    with self.subTest(client=client, lines=(first, second)), self.assertRaises(RuntimeError):
                        verify.verify_text_artifact(client, path, built, source)

    def test_service_and_network_changes_include_evidence_and_scope(self):
        host = dict(host='a.example', keyword='example', reason='website', evidence='https://a.example/')
        added = registry_changes('normal-services', [], [host])
        self.assertEqual(added['a.example']['after'][0]['keyword'], 'example')
        self.assertIn('a.example', registry_changes('normal-services', [host], [dict(host, international=True)]))
        net = dict(cidr='1.1.1.0/24', source_cidr='1.1.0.0/16', scope='mainland-geography-only',
                   origin_asn=1, evidence=['https://a.example/'], reason='test')
        diff = registry_changes('china-cidr-additions', {'records': [net]}, {'records': []})
        self.assertEqual(diff['1.1.1.0/24']['before'][0]['source_cidr'], '1.1.0.0/16')

    def test_risk_gate_baseline_stays_stable_after_marker_commit(self):
        import os
        import subprocess
        import quality_report

        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ):
            # A caller's GIT_DIR or GIT_WORK_TREE overrides cwd, even for git init.
            for key in subprocess.check_output(['git', 'rev-parse', '--local-env-vars'], text=True).splitlines():
                os.environ.pop(key, None)
            root = Path(folder)
            state = root / '.ruleset'
            state.mkdir()

            def git(*args):
                return subprocess.check_output(['git', *args], cwd=root, text=True).strip()

            git('init', '-q')
            self.assertEqual(Path(git('rev-parse', '--show-toplevel')).resolve(), root.resolve())
            git('config', 'user.name', 'Ruleset test')
            git('config', 'user.email', 'ruleset-test@example.invalid')
            marker = state / 'last-full-check.json'
            report = state / 'quality-report.json'
            marker.write_text(json.dumps({'published_sha': '0' * 40}), encoding='utf-8')
            report.write_text(json.dumps({'review_candidates': [{'host': 'old.example'}]}), encoding='utf-8')
            git('add', '.')
            git('commit', '-qm', 'previous full check')
            previous = git('rev-parse', 'HEAD')

            report.write_text(json.dumps({'review_candidates': [{'host': 'current.example'}]}), encoding='utf-8')
            git('add', '.')
            git('commit', '-qm', 'published build')
            published = git('rev-parse', 'HEAD')

            with patch.object(quality_report, 'ROOT', root), patch.object(quality_report, 'STATE', state):
                before_marker = quality_report.previous_risk_candidates(previous)
                marker.write_text(json.dumps({'published_sha': published}), encoding='utf-8')
                git('add', '.')
                git('commit', '-qm', 'bind marker to published build')
                after_marker = quality_report.previous_risk_candidates(previous)
                marker_commit = git('rev-parse', 'HEAD')
                (root / 'pending-build-input').write_text('changed', encoding='utf-8')
                during_build = quality_report.previous_risk_candidates(previous)
                git('add', '.')
                git('commit', '-qm', 'unrelated change after publication')
                after_unrelated = quality_report.previous_risk_candidates(previous)
                next_build = quality_report.previous_risk_candidates(marker_commit)
                known = quality_report.risk_gate([{'host': 'current.example'}], marker_commit)
                new = quality_report.risk_gate([{'host': 'new.example'}], marker_commit)

            self.assertEqual(before_marker, (previous, {('old.example', None, (), None, False)}))
            self.assertEqual(after_marker, before_marker)
            self.assertEqual(during_build, before_marker)
            self.assertEqual(after_unrelated, before_marker)
            self.assertEqual(next_build, (marker_commit, {('current.example', None, (), None, False)}))
            self.assertEqual(known['status'], 'passed')
            self.assertEqual(new['status'], 'blocked')

    def test_risk_baseline_rejects_missing_or_symbolic_build_revision(self):
        from quality_report import previous_risk_candidates
        for revision in (None, '', 'HEAD', '--all', 'a' * 39, 'g' * 40):
            with self.subTest(revision=revision), self.assertRaisesRegex(BuildError, 'build_base_sha'):
                previous_risk_candidates(revision)

    def test_risk_baseline_cannot_ignore_missing_history_or_corrupt_report(self):
        import subprocess
        from quality_report import previous_risk_candidates
        with patch('quality_report.subprocess.check_output', side_effect=subprocess.CalledProcessError(128, 'git')):
            with self.assertRaisesRegex(BuildError, 'complete Git history'):
                previous_risk_candidates('a' * 40)
        with patch('quality_report.subprocess.check_output', side_effect=['b' * 40, b'{']):
            with self.assertRaisesRegex(BuildError, 'valid quality report'):
                previous_risk_candidates('a' * 40)

    def test_geosite_provenance_reads_build_digests_from_resource(self):
        from publication_changes import geosite_provenance_matches
        resource = {
            'supplement': {'tag': '202612192203', 'sha256': 'upstream-sha'},
            'build_inventory_sha256': 'inventory-sha',
            'client_artifacts_sha256': 'artifacts-sha',
        }
        self.assertTrue(geosite_provenance_matches(
            resource,
            {'tag': '202612192203', 'sha256': 'upstream-sha'},
            {'inventory_sha256': 'inventory-sha', 'client_artifacts_sha256': 'artifacts-sha'},
        ))

    def test_missing_geosite_provenance_on_both_sides_is_not_a_match(self):
        from publication_changes import geosite_provenance_matches
        for key in ('tag', 'sha256', 'inventory_sha256', 'client_artifacts_sha256'):
            with self.subTest(key=key):
                upstream = {'tag': 'v1', 'sha256': 'upstream'}
                build = {'inventory_sha256': 'inventory', 'client_artifacts_sha256': 'files'}
                del (upstream if key in upstream else build)[key]
                resource = {'supplement': upstream, 'build_inventory_sha256': build.get('inventory_sha256'),
                            'client_artifacts_sha256': build.get('client_artifacts_sha256')}
                self.assertFalse(geosite_provenance_matches(resource, upstream, build))

    def test_blocked_current_quality_is_reported_before_reading_git_history(self):
        from publication_changes import report

        build = dict(build_base_sha='a' * 40, github_run_id='42', github_run_attempt='1')
        risk = dict(status='blocked', new=[{'host': 'pending.example'}])
        reports = {'build-manifest.json': build, 'quality-report.json': {'risk_gate': risk}}

        def read(path):
            return json.dumps(reports.get(path.name, {})).encode()

        env = dict(GITHUB_RUN_ID='42', GITHUB_RUN_ATTEMPT='1', BUILD_BASE_SHA='a' * 40)
        with patch('os.environ', env), patch.object(Path, 'read_bytes', read), \
                patch('publication_changes.git', return_value=b''), self.assertRaisesRegex(ValueError, 'risk gate'):
            report()

    def test_current_batch_rejects_incomplete_or_stale_provenance(self):
        from publication_changes import verify_current_batch

        run = dict(run_id='42', run_attempt='2')
        identity = dict(github_run_id='42', github_run_attempt='2')
        base = 'a' * 40
        upstream = dict(run, tag='v1', sha256='upstream')
        compilers = {'mihomo': 'one', 'sing-box': 'two'}
        build = dict(identity, build_base_sha=base, source={'sha256': 'source'}, compiler_sha256=compilers,
                     inventory_sha256='inventory', client_artifacts_sha256='artifacts')
        site = dict(identity, supplement={'tag': 'v1', 'sha256': 'upstream'}, v2fly_commit='commit',
                    build_inventory_sha256='inventory', client_artifacts_sha256='artifacts')
        provenance = dict(identity, build_base_sha=base, source_sha256='source', compiler_sha256=compilers,
                          v2fly_commit='commit', loyalsoldier_tag='v1', geosite_sha256='upstream',
                          build_inventory_sha256='inventory', client_artifacts_sha256='artifacts')
        reports = {'build-manifest': build, 'quality-report': {'provenance': provenance, 'risk_gate': {'status': 'passed', 'new': []}},
                   'sync-report': dict(run, v2fly={'commit': 'commit'}), 'loyalsoldier-sync': upstream}
        geo = dict(run, resources={'GeoSite.dat': site})
        env = dict(GITHUB_RUN_ID='42', GITHUB_RUN_ATTEMPT='2', BUILD_BASE_SHA=base)
        with patch('os.environ', env), patch.object(Path, 'read_bytes', side_effect=lambda: json.dumps(geo).encode()):
            self.assertEqual(verify_current_batch(reports.__getitem__)['status'], 'passed')
            for fields, update in ((site, {'github_run_attempt': '1'}), (site, {'v2fly_commit': 'old'}),
                                   (compilers, {'sing-box': None}), (upstream, {'run_attempt': '1'})):
                with self.subTest(update=update), patch.dict(fields, update), self.assertRaises(ValueError):
                    verify_current_batch(reports.__getitem__)
            with patch.dict(env, BUILD_BASE_SHA=''), self.assertRaisesRegex(ValueError, 'baseline'):
                verify_current_batch(reports.__getitem__)
            with patch.dict(build['source'], sha256=None), patch.dict(provenance, source_sha256=None):
                with self.assertRaises(ValueError):
                    verify_current_batch(reports.__getitem__)

    def test_verify_published_attempt_even_after_midnight(self):
        now = dt.datetime(2026, 12, 16, 1, tzinfo=BEIJING)
        marker = dict(status='verified', event='push', run_id='8', attempt='2',
                      started_at='2026-12-15T03:30:00+08:00', verified_at='2026-12-15T04:02:00+08:00')
        marker['published_sha'] = 'a' * 40
        run = dict(event='push', id=8, run_attempt=2, conclusion='success', head_branch='main',
                   path='.github/workflows/build-and-publish.yml')
        check_published(now, marker, run, head='b' * 40, parent='a' * 40)
        with self.assertRaises(ValueError):
            check_published(now.replace(tzinfo=None), marker, run, head='b' * 40, parent='a' * 40)
        for update in ({'id': 9}, {'run_attempt': 1}, {'conclusion': 'failure'},
                       {'path': 'other'}, {'event': 'schedule'}, {'head_branch': 'dev'}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                check_published(now, marker, run | update, head='b' * 40, parent='a' * 40)
        with self.assertRaises(ValueError):
            check_published(now.replace(hour=6), marker, run)

    def test_split_international_endpoints_before_writing_canonical_files(self):
        check_route_categories({'Alibaba': {'China-Native', 'E-commerce'}, 'Alibaba Cloud Intl': {'Standalone'}})
        for label in ('China-Native', 'Foreign Direct', 'China', 'Domestic aggregate'):
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, 'Alibaba.*Standalone.*' + label):
                check_route_categories({'Alibaba': {'Standalone', label}})

    def test_endpoint_registry_cannot_add_standalone_to_a_domestic_subscription(self):
        from collections import defaultdict
        from service_policy import route
        endpoint = dict(name='Example Brand', category='Standalone', scope='shared',
                        hosts=['api.example.test'], evidence='https://example.test')
        categories = defaultdict(set, {'Example Brand': {'China-Native'}})
        with patch('service_policy.ENDPOINTS', [endpoint]), self.assertRaisesRegex(
                ValueError, 'Example Brand.*Standalone.*China-Native'):
            route(defaultdict(list), categories, [])

    def test_shared_evidence_is_order_independent_and_preserves_each_assignment(self):
        first = dict(name='One', category='AI Intl', hosts=['api.test', 'docs.test'],
                     scope='international', evidence='https://one.test')
        other = dict(first, name='Two', hosts=['api.test'])
        reordered = [other, dict(first, hosts=['docs.test', 'api.test']), other]
        self.assertEqual(registry_changes('service-endpoints', [first, other], reordered), {})
        for update in [dict(evidence='https://two.test'), dict(name='Three'), dict(category='Standalone'),
                       dict(scope='shared'), dict(hosts=['+.api.test'])]:
            with self.subTest(update=update):
                result = registry_changes('service-endpoints', reordered, [first, dict(other, **update)])
                self.assertEqual(list(result), ['api.test'])
                self.assertEqual(len(result['api.test']['after']), 2)
                self.assertNotEqual(result['api.test']['before'], result['api.test']['after'])

    def test_storage_registry_distinguishes_operators_and_held_roots(self):
        item = dict(provider='one', regions={'北京': ['bj.example.com']}, match='suffix',
                    roots=['example.com'], exclude=['hk.example.com'], targets=['One'],
                    source='https://example.com/', note='Official region table')
        other = dict(item, provider='two', targets=['Two'])
        diff = registry_changes('mainland-storage', [], [item, other])
        self.assertEqual(len(diff['bj.example.com']['after']), 2)
        self.assertEqual(diff['hk.example.com']['after'][0]['kind'], 'exclude')
        self.assertFalse(registry_changes('mainland-storage', [item, other], [other, item]))

    def test_brand_review_decision_and_approved_host_are_diffed(self):
        from publication_changes import registry_changes
        row = dict(brand='Brand', source='brand', kind='domain', attrs=[], decision='deferred',
                   reason='Pending evidence', date='2026-12-15', commit='a' * 40,
                   evidence=['https://www.example.org/'], values=['example.org'])
        old = {'groups': [row]}
        approved = dict(row, decision='approved', hosts=['www.example.org'])
        diff = registry_changes('brand-reviews', old, {'groups': [approved]})
        change = diff['example.org']
        self.assertEqual(change['before'][0]['decision'], 'deferred')
        self.assertEqual(change['after'][0]['hosts'], ('www.example.org',))
        self.assertEqual(change['after'][0]['decision'], 'approved')

    def test_registrant_and_source_changes_without_routing_changes(self):
        row = dict(source='instagram', organization='Instagram, LLC', hosts=['example.org'])
        old = dict(evidence='https://one.test/{HOST}', groups=[row])
        for new in [dict(old, evidence='https://two.test/{HOST}'), dict(old, groups=[]),
                    dict(old, groups=[dict(row, organization='Meta Platforms, Inc.')])]:
            diff = registry_changes('registration-evidence', old, new)
            self.assertEqual(diff['example.org']['before'][0]['evidence'], 'https://one.test/example.org')

    def test_registration_evidence_per_provider(self):
        row = dict(source='apple', organization='Apple Inc.', hosts=['appleid.hk'])
        old = dict(evidence='https://one.test/{HOST}', groups=[row])
        new = dict(old, groups=[dict(row, evidence='whois://whois.hkirc.hk/{HOST}')])
        diff = registry_changes('registration-evidence', old, new)
        self.assertEqual(diff['appleid.hk']['after'][0]['evidence'], 'whois://whois.hkirc.hk/appleid.hk')

    def test_same_name_pending_counts_separate_group_transfers(self):
        key = 'suffix:one.test'
        old = {'A': {'open': [key]}, 'B': {'blocked': [key]}}
        new = {'A': {'narrower': [key]}, 'B': {'open': [key]}, 'C': {'regional': [key]}}
        self.assertEqual(pending_changes(old, new), {'added': [('B', key)], 'left_review': [('A', key)]})

    def test_equal_counts_can_hide_a_changed_address(self):
        result = change({('ip_cidr', '192.0.2.1/32')}, {('ip_cidr', '192.0.2.2/32')})
        self.assertEqual(result['added']['ip'], 1)
        self.assertEqual(result['removed']['ip'], 1)
        self.assertNotEqual(result['added']['examples'], result['removed']['examples'])

    def test_untracked_additions_renames_and_spaces_are_compared(self):
        before, after = {'Old', 'Khan Academy'}, {'New Brand', 'Khan Academy'}
        with patch('publication_changes.git', return_value=b'sing-box/Khan Academy.json\0sing-box/Old.json\0'):
            self.assertEqual(changed_names('base', before, after), before | after)

    def test_upstream_diff_is_relative_to_publication_and_not_previous_release(self):
        old = {'tag': 'v1', 'inventory': {'A': {}, 'B': {}}}
        new = {'tag': 'v3', 'inventory': {'B': {}, 'C': {}}, 'changes': {'added': ['B']}}
        self.assertEqual(upstream_changes(old, new),
                         {'baseline': 'v1', 'current': 'v3', 'added': ['C'], 'removed': ['A']})
        self.assertEqual(upstream_changes(new, new)['added'], [])

    def test_manual_review_skips_only_current_snapshot_entries(self):
        scope = {'Apple': {('suffix', 'a0pple.net')}}
        self.assertEqual(candidates(scope, {}, managed={'a0pple.net'}), [])
        self.assertEqual(candidates(scope, {}, managed=set())[0]['host'], 'a0pple.net')

    def test_blocker_only_is_not_routed(self):
        base = {'ADS': {(2, 'example.org')}, 'OTHER': {(3, 'live.example.org')}}
        upstream = {'A': {(3, 'live.example.org'), (3, 'ads.example.org')}}
        row = classify_upstream(base, upstream, ['A'])['groups']['A']
        self.assertEqual((row['covered'], row['routed'], row['blocker_only']), (2, 1, 1))

    def test_cross_service_leak_stops_publication_including_ipv6(self):
        rules = [dict(scope='product', reason='shared product', within=['C'], pairs=[['A', 'B']])]
        nets = {'C': [ip_network('2001:db8::/48')]}
        ip_reviews(nets, {('A','B'): [ip_network('2001:db8::1/128')]}, rules)
        for pair, value in [(('A','B'), '2001:db8::/32'), (('B','C'), '2001:db8::/48')]:
            with self.assertRaises(BuildError):
                ip_reviews(nets, {pair: [ip_network(value)]}, rules)

    def test_retirement_is_limited_to_original_source_and_subscriptions(self):
        host = 'crowdtangle.com'
        original = ('suffix', host, {'source': 'facebook'})
        exact = ('exact', host, {'source': 'manual-review'})
        facts = {'Facebook': [original, exact], 'Other': [original]}
        retire_services(facts)
        self.assertEqual(facts, {'Facebook': [exact], 'Other': [original]})
        lost = [{'file': 'Other.canonical.txt', 'removed': [{'kind': 'suffix', 'value': host}]}]
        self.assertTrue(check_migrations(lost, {}, {}))
        self.assertFalse(verified_use('Razer', 'suffix', 'lazer.ppy.sh', 'osu'))
        self.assertTrue(verified_use('osu', 'exact', 'lazer.ppy.sh', 'osu'))


class LifecycleTests(unittest.TestCase):
    def test_spread_only_advances_future_successes_and_is_idempotent(self):
        day = dt.date(2026, 12, 15)
        rows = {str(i): dict(status='active', last_result='success', next_check_at='2027-01-10')
                for i in range(30377)}
        rows['overdue'] = dict(rows['0'], next_check_at='2026-12-01')
        rows['failure'] = dict(rows['0'], last_result='fail')
        self.assertGreater(spread_active(rows, day), 0)
        self.assertEqual(rows['overdue']['next_check_at'], '2026-12-01')
        self.assertEqual(rows['failure']['next_check_at'], '2027-01-10')
        self.assertEqual(spread_active(rows, day), 0)
        counts = Counter(r['next_check_at'] for r in rows.values())
        self.assertLess(max(counts.values()), 1200)
        self.assertEqual(max(counts), '2027-01-10')

    def test_ns_only_legacy_record_is_not_a_web_success(self):
        row = dict(status='active', last_result='success', last_evidence=[
            {'result':'noanswer','type':'A'}, {'result':'active','type':'NS'}])
        self.assertEqual(restore_delegations({'a': row}), 1)
        self.assertEqual(restore_delegations({'a': row}), 0)
        self.assertEqual(row['last_result'], 'delegated')

    def test_dns_types_and_resolver_disagreement(self):
        for answers, expected in [(['noanswer']*3+['active', 'nxdomain'], 'delegation_only'),
                                  (['noanswer']*3+['active', 'active'], 'address'),
                                  (['noanswer']*4+['active'], 'address'),
                                  (['noanswer']*8, 'no_address'),
                                  (['noanswer']*2+['active', 'nxdomain'], 'alias'),
                                  (['noanswer', 'active', 'nxdomain'], 'address'),
                                  (['nxdomain', 'inconclusive', 'inconclusive'], 'uncertain'),
                                  (['nxdomain']*2, 'absent')]:
            with patch('lifecycle.query', side_effect=[(x, '') for x in answers]):
                self.assertEqual(observation(*probe_domain('test.invalid')), expected)

    def test_failure_wave_leaves_final_observation_pending(self):
        row = dict(failure_streak=10, last_result='fail', observations=[{}, {}])
        due = {k: ('fail', []) for k in range(100)}
        self.assertEqual(held_retirements(due, {}), (set(), 'new_failures'))
        self.assertEqual(held_retirements(due, dict.fromkeys(due, row)), (set(due), 'large_batch'))
        self.assertEqual(held_retirements(due, dict.fromkeys(due, {'last_result': 'fail'})), (set(), None))
        state, dead = fail_record('test.invalid', row, dt.date(2026, 12, 15), [], hold=True)
        self.assertFalse(dead)
        self.assertEqual(len(state['observations']), 2)
        self.assertEqual(state['next_check_at'], '2026-12-16')
        held, reason = held_retirements(due, dict.fromkeys(due, state))
        self.assertEqual((len(held), reason), (1, 'large_batch'))
        _, dead = fail_record('test.invalid', state, dt.date(2026, 12, 16), [], hold=False)
        self.assertTrue(dead)

    def test_fastoo_exclusion_wins_over_direct_retained_and_dead_until_removed(self):
        rows = [dict(categories=['China-Native'], exact={'shared.cn', 'api.shared.cn'}, suffix={'other.cn'}),
                dict(categories=['AI Intl'], exact={'ai.example'}, suffix=set())]
        dead = {'domain:shared.cn', 'domain:old.cn'}
        retained = {'retained.cn', 'shared.cn'}
        wanted = {'domain:api.shared.cn', 'domain:other.cn', 'domain:old.cn', 'domain:retained.cn', 'ip:192.0.2.1'}
        for managed, expected in [({'shared.cn'}, wanted), (set(), wanted | {'domain:shared.cn'})]:
            self.assertEqual(candidates_for_review(managed, retained, rows, ['192.0.2.1'], dead), expected)

    def test_cached_retirements_cannot_override_snapshot_or_protected_business(self):
        with tempfile.TemporaryDirectory() as folder, patch('build.STATE', Path(folder)):
            records = [{'domain': 'managed.cn'}, {'value': 'old.cn'}, {'domain': 'protected.cn'},
                       {'kind': 'ip', 'value': '192.0.2.1'}]
            (Path(folder) / 'dead.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in records), 'utf8')
            self.assertEqual(retired_domains({'managed.cn'}, {'protected.cn'}), {'old.cn'})
            self.assertEqual(retired_domains(set(), {'protected.cn'}), {'old.cn', 'managed.cn'})

    def test_spread_accounts_for_overlapping_batches_and_failed_checks(self):
        day = dt.date(2026, 12, 15)
        rows = {str(i): dict(status='active', last_result='success', next_check_at='2026-12-18' if i < 7 else '2026-12-19')
                for i in range(14)}
        rows['14'] = dict(last_result='fail', next_check_at='2026-12-16')
        rows['15'] = dict(last_result='fail', next_check_at='2026-12-16')
        spread_active(rows, day, limit=4)
        self.assertEqual(Counter(r['next_check_at'] for r in rows.values()),
                         {f'2026-12-{date}': 4 for date in range(16, 20)})
        self.assertEqual(rows['14']['next_check_at'], '2026-12-16')
        self.assertEqual(spread_active(rows, day, limit=4), 0)
