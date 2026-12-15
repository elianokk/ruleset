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
from publication_changes import change, changed_names, upstream_changes
from quality_report import candidates, classify_upstream, ip_reviews
from routing_quality import verified_use
from service_policy import check_migrations, retire_services


class PublicationTests(unittest.TestCase):
    def test_verify_published_attempt_even_after_midnight(self):
        now = dt.datetime(2026, 12, 16, 1, tzinfo=BEIJING)
        marker = dict(status='verified', event='push', run_id='8', attempt='2',
                      started_at='2026-12-15T03:30:00+08:00', verified_at='2026-12-15T04:02:00+08:00')
        run = dict(event='push', id=8, run_attempt=2, conclusion='success', head_branch='main',
                   path='.github/workflows/build-and-publish.yml')
        check_published(now, marker, run)
        for update in ({'id': 9}, {'run_attempt': 1}, {'conclusion': 'failure'},
                       {'path': 'other'}, {'event': 'schedule'}, {'head_branch': 'dev'}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                check_published(now, marker, run | update)
        with self.assertRaises(ValueError):
            check_published(now.replace(hour=6), marker, run)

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
                                  (['noanswer']*2+['active'], 'alias'),
                                  (['noanswer','active'], 'address'),
                                  (['nxdomain','inconclusive'], 'uncertain'),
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
