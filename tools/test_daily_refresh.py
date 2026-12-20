import datetime as dt
import unittest

from daily_refresh import BEIJING, should_skip, verify_inputs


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
