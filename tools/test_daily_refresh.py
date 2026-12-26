import datetime as dt
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import mock_open, patch

from daily_refresh import BEIJING, check, gate, icons_only, record_success, should_skip, verify_inputs


class DailyRefreshTests(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 14, 4, 47, tzinfo=BEIJING)
        self.marker = {
            'status': 'verified',
            'started_at': '2026-12-14T03:30:00+08:00',
            'verified_at': '2026-12-14T04:10:00+08:00',
            'event': 'schedule',
            'run_id': '49150274373',
            'attempt': '1',
            'published_sha': 'a' * 40,
        }

    def test_only_verified_run_after_daily_cutoff_skips_retry(self):
        self.assertTrue(should_skip('schedule', self.now, self.marker))
        for event in ('push', 'workflow_dispatch'):
            self.assertFalse(should_skip(event, self.now, self.marker))

    def test_retry_is_not_skipped_by_pre_cutoff_or_previous_day_run(self):
        marker = dict(self.marker, started_at='2026-12-14T03:29:59+08:00')
        self.assertFalse(should_skip('schedule', self.now, marker))
        marker = dict(self.marker, started_at='2026-12-13T04:00:00+08:00', verified_at='2026-12-13T04:20:00+08:00')
        self.assertFalse(should_skip('schedule', self.now, marker))

    def test_partial_or_malformed_marker_never_suppresses_retry(self):
        for marker in (
            {},
            dict(self.marker, status='failed'),
            dict(self.marker, run_id=''),
            dict(self.marker, attempt='not-a-number'),
            dict(self.marker, verified_at='not-a-time'),
            dict(self.marker, event='unknown'),
        ):
            self.assertFalse(should_skip('schedule', self.now, marker))
        self.assertFalse(should_skip('schedule', dt.datetime(2026, 12, 14, 4, 47), self.marker))

    def test_malformed_marker_fields_allow_the_scheduled_retry(self):
        for update in ({'event': ['push']}, {'published_sha': 1 << 130}, {'published_sha': '0' * 40},
                       {'attempt': '0'}, {'run_id': '0'}, {'published_sha': None}):
            with self.subTest(update=update):
                self.assertFalse(should_skip('schedule', self.now, self.marker | update))

    def test_sources_must_be_ready_between_start_and_verification(self):
        for ready, expected in (('2026-12-13T19:45:00Z', True), ('2026-12-13T19:29:59Z', False),
                                ('2026-12-13T20:10:01Z', False), ('2026-12-14T03:40:00', False)):
            with self.subTest(ready=ready):
                marker = dict(self.marker, sources_ready_at=ready)
                self.assertEqual(should_skip('schedule', self.now, marker), expected)

    def test_check_rejects_local_marker_before_requesting_the_workflow_result(self):
        def local_only(command, **kwargs):
            if command == ['git', 'rev-parse', 'HEAD']:
                return 'b' * 40
            if command[:2] == ['git', 'log']:
                return 'c' * 40
            self.fail(f'Unexpected command for invalid marker: {command}')

        for marker in (dict(self.marker, published_sha=None), self.marker):
            with self.subTest(marker=marker), patch.object(Path, 'read_bytes', return_value=json.dumps(marker).encode()), \
                    patch('daily_refresh.subprocess.check_output', side_effect=local_only), self.assertRaises(ValueError):
                check(self.now)

    def assert_scheduled_mode(self, expected, response, *, parent='a' * 40):
        def command(args, **kwargs):
            if args == ['git', 'rev-parse', 'HEAD']:
                return 'b' * 40
            if args[:2] == ['git', 'log']:
                return parent
            self.assertEqual(args, ['gh', 'api', 'repos/{owner}/{repo}/actions/runs/49150274373/attempts/1'])
            if isinstance(response, Exception):
                raise response
            return response

        env = dict(GITHUB_EVENT_NAME='schedule', GITHUB_OUTPUT='output')
        with (patch('os.environ', env), patch.object(Path, 'read_bytes', return_value=json.dumps(self.marker).encode()),
              patch('builtins.open', mock_open()) as output, patch('subprocess.check_output', side_effect=command)):
            gate(self.now)
            output().write.assert_any_call('mode=' + expected)

    def test_gate_skips_only_a_successful_attempt_bound_to_the_current_publication(self):
        run = dict(id=49150274373, run_attempt=1, event='schedule', head_branch='main',
                   path='.github/workflows/build-and-publish.yml', conclusion='success')
        self.assert_scheduled_mode('skip', json.dumps(run).encode())
        self.assert_scheduled_mode('full', AssertionError('Unbound marker queried GitHub'), parent='c' * 40)
        for update in ({'conclusion': 'failure'}, {'conclusion': 'cancelled'}, {'conclusion': None},
                       {'run_attempt': 2}, {'id': 7}, {'head_branch': 'other'}, {'event': 'push'}):
            with self.subTest(update=update):
                self.assert_scheduled_mode('full', json.dumps(run | update).encode())

    def test_gate_runs_full_when_github_is_unavailable_or_returns_unusable_data(self):
        for response in (subprocess.CalledProcessError(1, 'gh'), subprocess.TimeoutExpired('gh', 30),
                         FileNotFoundError('gh'), b'not JSON', b'null', b'[]', b'{}'):
            with self.subTest(response=response):
                self.assert_scheduled_mode('full', response)

    def test_publish_workflow_can_read_attempts_and_publish_contents(self):
        import yaml

        path = Path(__file__).resolve().parents[1] / '.github/workflows/build-and-publish.yml'
        workflow = yaml.safe_load(path.read_bytes())
        job = workflow['jobs']['build']
        permissions = job.get('permissions', workflow.get('permissions', {}))
        self.assertEqual(permissions.get('actions'), 'read')
        self.assertEqual(permissions.get('contents'), 'write')
        self.assertEqual(job['env']['GH_TOKEN'], '${{ github.token }}')

    def test_gate_selects_one_mode_for_icon_mixed_and_manual_runs(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            output = Path(tmp) / 'output'
            for event, diff, mode in [('push', b'icons/x.png\0', 'icons'),
                                      ('push', b'icons/x.png\0tools/build.py\0', 'full'),
                                      ('workflow_dispatch', b'icons/x.png\0', 'full')]:
                env = dict(GITHUB_EVENT_NAME=event, BEFORE_SHA='a' * 40, GITHUB_OUTPUT=str(output))
                output.write_bytes(b'')
                with self.subTest(event=event, diff=diff), patch('os.environ', env), \
                        patch('daily_refresh.subprocess.check_output', return_value=diff):
                    gate(self.now)
                    self.assertEqual(output.read_text().splitlines(),
                                     ['mode=' + mode, 'started_at=' + self.now.isoformat()])

    def test_bind_requires_current_unbound_verified_marker_and_confirmed_commit(self):
        from daily_refresh import bind
        from tempfile import TemporaryDirectory

        env = dict(GITHUB_EVENT_NAME='schedule', GITHUB_RUN_ID=self.marker['run_id'],
                   GITHUB_RUN_ATTEMPT='1', PUBLISHED_SHA='b' * 40)
        original = dict(self.marker, published_sha=None)
        with TemporaryDirectory() as tmp, patch('os.environ', env), \
                patch('daily_refresh.MARKER', Path(tmp) / 'marker.json') as marker, \
                patch('daily_refresh.subprocess.check_output', return_value='b' * 40):
            for change in (dict(status='failed'), dict(attempt='2'), dict(run_id='4'),
                           dict(event='push'), dict(published_sha='c' * 40)):
                before = json.dumps(original | change).encode()
                marker.write_bytes(before)
                with self.subTest(change=change), self.assertRaises(ValueError):
                    bind(self.now)
                self.assertEqual(marker.read_bytes(), before)
            marker.write_text(json.dumps(original))
            with patch.dict(env, PUBLISHED_SHA='e' * 40), self.assertRaises(ValueError):
                bind(self.now)
            bind(self.now)
            self.assertEqual(json.loads(marker.read_bytes()), dict(original, published_sha='b' * 40))

    def test_temporary_config_commits_do_not_invalidate_a_verified_publication(self):
        import os
        from tempfile import TemporaryDirectory
        import daily_refresh

        with TemporaryDirectory() as tmp, patch.dict(os.environ):
            for key in subprocess.check_output(['git', 'rev-parse', '--local-env-vars'], text=True).splitlines():
                os.environ.pop(key, None)
            root = Path(tmp)

            def git(*args):
                return subprocess.check_output(['git', *args], cwd=root, text=True).strip()

            def commit(*paths):
                for path in paths:
                    target = root / path
                    target.parent.mkdir(exist_ok=True, parents=True)
                    target.write_text(path, encoding='utf8')
                git('add', '-A')
                git('commit', '-qm', 'test changes')
                return git('rev-parse', 'HEAD')

            git('init', '-q')
            git('config', 'user.name', 'Ruleset test')
            git('config', 'user.email', 'ruleset-test@example.invalid')
            git('config', 'commit.gpgsign', 'false')
            published = commit('Mihomo/China.mrs')
            bound = commit('.ruleset/last-full-check.json')
            marker = dict(self.marker, published_sha=published)
            run = dict(id=49150274373, run_attempt=1, event='schedule', head_branch='main',
                       path='.github/workflows/build-and-publish.yml', conclusion='success')
            with patch.object(daily_refresh, 'ROOT', root):
                daily_refresh.check_published(self.now, marker, run)
                commit('Profiles/scratch.js')
                commit('Profiles/nested/scratch.lcf')
                (root / 'Profiles/scratch.js').unlink()
                commit()
                daily_refresh.check_published(self.now, marker, run)
                self.assertFalse(icons_only('push', bound))
                mixed = commit('Profiles/example', 'Loon/Ads.lsr')
                commit('Profiles/another')
                self.assertFalse(icons_only('push', bound))
                with self.assertRaisesRegex(ValueError, 'not bound'):
                    daily_refresh.check_published(self.now, marker, run)
                commit('Profiles/temp.yaml', 'icons/example.png')
                self.assertTrue(icons_only('push', mixed))

    def test_icon_only_push_preserves_raw_paths_and_both_sides_of_moves(self):
        before = 'a' * 40

        def diff(command, **kwargs):
            paths = ['icons/银行.png' if '-z' in command else r'"icons/\351\223\266\350\241\214.png"']
            if moved and '--no-renames' in command:
                paths.append('tools/old.png')
            separator = '\0' if '-z' in command else '\n'
            return (separator.join(paths) + separator).encode()

        with patch('daily_refresh.subprocess.check_output', side_effect=diff):
            moved = False
            self.assertTrue(icons_only('push', before))
            self.assertFalse(icons_only('workflow_dispatch', before))
            self.assertFalse(icons_only('push', '0' * 40))
            moved = True
            self.assertFalse(icons_only('push', before))

    def reports(self):
        run = {'run_id': '42', 'run_attempt': '2'}
        sync = {**run, **{name: {'mode': 'fresh', 'commit': 'abc'} for name in
                          ('v2fly', 'metacube', 'dnsmasq', 'agh', 'ai_providers')}}
        sync.update(network={'commit': 'xyz'}, sukka={'commit': 'xyz'})
        sync['agh']['mode'] = 'cached'
        lifecycle = dict(run, probe_skipped_for_resolver_failure=False)
        build = {'github_run_id': '42', 'github_run_attempt': '2'}
        lock = {'tag': 'v1', 'sha256': 'pinned'}
        geo = dict(run, resources={name: {'sha256': 'digest'} for name in
                                  ('Country.mmdb', 'ASN.mmdb', 'GeoIP.dat', 'GeoSite.dat')})
        geo['resources']['GeoSite.dat']['supplement'] = lock
        return sync, lifecycle, build, geo, dict(run, mode='verified', **lock)

    def test_verified_record_must_follow_run_scoped_reports(self):
        verify_inputs(*self.reports(), '42', '2')
        for i in range(5):
            for field in ('run_id', 'run_attempt'):
                reports = self.reports()
                reports[i][('github_' if i == 2 else '') + field] = '1'
                with self.subTest(report=i, field=field), self.assertRaisesRegex(ValueError, 'Missing current-run report'):
                    verify_inputs(*reports, '42', '2')

    def test_invalid_run_identity_cannot_verify_even_if_all_reports_agree(self):
        for invalid in (None, '0', 'unknown'):
            reports = self.reports()
            for index, report in enumerate(reports):
                report['github_run_id' if index == 2 else 'run_id'] = invalid
            with self.subTest(run_id=invalid), self.assertRaises(ValueError):
                verify_inputs(*reports, str(invalid), '2')

    def test_record_requires_publication_proof_from_the_same_attempt_and_inputs(self):
        sync, lifecycle, build, geo, upstream = self.reports()
        base = 'a' * 40
        build.update(build_base_sha=base, source={'sha256': 'source'})
        proof = dict(status='passed', github_run_id='42', github_run_attempt='2', build_base_sha=base,
                     source_sha256='source', v2fly_commit='abc', loyalsoldier_tag='v1')
        publication = dict(run_id='42', run_attempt='2', build_base_sha=base, provenance=proof)
        reports = {'sync-report.json': sync, 'lifecycle-report.json': lifecycle, 'build-manifest.json': build,
                   'manifest.json': geo, 'loyalsoldier-sync.json': upstream, 'publication-changes.json': publication}
        env = dict(GITHUB_RUN_ID='42', GITHUB_RUN_ATTEMPT='2', GITHUB_EVENT_NAME='schedule', BUILD_BASE_SHA=base,
                   STARTED_AT=self.marker['started_at'], SOURCES_READY_AT='2026-12-13T19:50:00Z')

        def read(path):
            return json.dumps(reports[path.name]).encode()

        with patch('os.environ', env), patch.object(Path, 'read_bytes', read), patch.object(Path, 'write_text') as write:
            record_success(self.now)
            self.assertIsNone(json.loads(write.call_args.args[0])['published_sha'])
            write.reset_mock()
            for fields, update in ((proof, {'github_run_attempt': '1'}), (proof, {'source_sha256': 'old'}),
                                   (proof, {'v2fly_commit': 'old'}), (proof, {'loyalsoldier_tag': 'old'}),
                                   (proof, {'build_base_sha': 'b' * 40}), (publication, {'build_base_sha': 'b' * 40}),
                                   (build, {'build_base_sha': 'b' * 40}), (publication, {'run_id': '41'})):
                with self.subTest(update=update), patch.dict(fields, update), self.assertRaises(ValueError):
                    record_success(self.now)
            with patch.dict(env, SOURCES_READY_AT='2026-12-13T19:29:00Z'), self.assertRaises(ValueError):
                record_success(self.now)
            write.assert_not_called()

    def test_fallback_or_missing_sources_do_not_suppress_retry(self):
        for update in ({'mode': 'cached'}, {'fetch_error': 'timeout'}, {}):
            sync, *others = self.reports()
            if update:
                sync['v2fly'].update(update)
            else:
                del sync['v2fly']
            with self.assertRaisesRegex(ValueError, 'v2fly'):
                verify_inputs(sync, *others, '42', '2')

    def test_incomplete_geo_cannot_be_marked_verified(self):
        for key in ('latest_attempt_error', 'fetch_status', 'missing'):
            reports = self.reports()
            resources = reports[3]['resources']
            if key == 'missing':
                del resources['GeoIP.dat']
            else:
                resources['GeoIP.dat'][key] = 'cached'
            with self.assertRaisesRegex(ValueError, 'GeoIP.dat'):
                verify_inputs(*reports, '42', '2')

    def test_stale_or_mismatched_geosite_release_retries(self):
        for update in ({'mode': 'verified-cache'}, {'tag': 'old'}, {'sha256': 'different'}):
            reports = self.reports()
            reports[4].update(update)
            with self.assertRaisesRegex(ValueError, 'upstream GeoSite'):
                verify_inputs(*reports, '42', '2')

    def test_missing_or_failed_resolver_check_retries(self):
        for skipped in (None, True):
            reports = self.reports()
            reports[1]['probe_skipped_for_resolver_failure'] = skipped
            with self.assertRaisesRegex(ValueError, 'DNS resolver health'):
                verify_inputs(*reports, '42', '2')


if __name__ == '__main__':
    unittest.main()
