import datetime as dt
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import dns.exception
import dns.message
import dns.rcode
import dns.resolver
import dns.rrset

import build
import lifecycle


def missing_domain(domain):
    question = dns.message.make_query(domain + '.', 'A')
    name = question.question[0].name
    reply = dns.message.make_response(question)
    reply.set_rcode(dns.rcode.NXDOMAIN)
    return dns.resolver.NXDOMAIN(qnames=[name], responses={name: reply})


def resolve(domain, rdtype, *, search):
    if domain == 'example.com':
        return dns.rrset.from_text('example.com.', 60, 'IN', 'A', '192.0.2.1')
    raise missing_domain(domain)


class LifecyclePolicyTests(unittest.TestCase):
    def test_exempt_suffix_does_not_protect_siblings_or_children(self):
        pin = 'cn-hangzhou.aliyuncs.com'
        others = {'cn-beijing.aliyuncs.com', 'ecs.' + pin, 'aliyuncs.com'}
        hosts = others | {pin}
        keys = lifecycle.candidates_for_review(set(), hosts, [], {}, {'domain:' + pin: {}})
        self.assertEqual(keys, {'domain:' + name for name in others})
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, 'STATE', Path(tmp)):
            lifecycle.write_jsonl(Path(tmp) / 'dead.jsonl', {s: {'domain': s} for s in hosts})
            self.assertEqual(build.retired_domains(set(), set()), others)
        key = 'domain:' + pin
        temp = {key: {'observations': [{}, {}]}}
        lifecycle._apply_outcomes({key: ('fail', [])}, temp, {}, set(), dt.date(2026, 12, 26), suffixes={pin})
        self.assertEqual(temp, {key: {'observations': [{}, {}]}})
        scopes = {n: {('suffix', pin)} for n in ('Alibaba', 'Aliyun')}
        build.verify_lifecycle_exceptions(scopes)
        for target in scopes:
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, target):
                build.verify_lifecycle_exceptions(scopes | {target: {('exact', pin), ('suffix', 'aliyuncs.com')}})

    def test_upstream_removal_cannot_drop_or_widen_hangzhou(self):
        host = 'cn-hangzhou.aliyuncs.com'
        facts = {'Alibaba': [('suffix', host, {'source': 'aliyun'})], 'Aliyun': [], 'China': []}
        anchors = {}
        build.preserve_lifecycle_exceptions(facts, anchors)
        build.preserve_lifecycle_exceptions(facts, anchors)
        self.assertFalse(facts['China'])
        self.assertEqual(facts['Alibaba'], [('suffix', host, {'source': 'aliyun'})])
        self.assertEqual([row[:2] for row in facts['Aliyun']], [('suffix', host)])
        for name in ('Alibaba', 'Aliyun'):
            self.assertEqual(anchors[name]['suffix'], {host})
            row = dict(name=name, exact=set(), suffix={'aliyuncs.com', host}, preserve_suffix=anchors[name]['suffix'])
            self.assertIn(host, build.subscription_domains(row)[1])

    def test_review_is_not_a_one_day_hold_and_recovery_clears_it(self):
        suffix, exact = 'domain:zone.invalid', 'domain:api.zone.invalid'
        temp, dead, day = {}, {}, dt.date(2026, 12, 26)
        failures = {key: ('fail', [{'detail': 'NXDOMAIN'}]) for key in (suffix, exact)}
        for offset in [*range(10), 12, 15, 18]:
            lifecycle._apply_outcomes(failures, temp, dead, set(), day + dt.timedelta(days=offset),
                                      suffixes={'zone.invalid'})
        self.assertEqual(set(dead), {exact})
        self.assertEqual(len(temp[suffix]['observations']), 2)
        self.assertIn('review_since', temp[suffix])
        later = day + dt.timedelta(days=25)
        lifecycle._apply_outcomes({suffix: failures[suffix]}, temp, dead, set(), later, suffixes={'zone.invalid'})
        self.assertEqual(set(dead), {exact})
        self.assertEqual(temp[suffix]['next_check_at'], (later + dt.timedelta(days=7)).isoformat())
        lifecycle._apply_outcomes({suffix: ('success', [])}, temp, dead, set(), later + dt.timedelta(days=7))
        self.assertNotIn('review_since', temp[suffix])
        self.assertEqual(temp[suffix]['failure_streak'], 0)

    def test_storage_and_repeated_nodata_use_weekly_checks(self):
        storage = 'domain:ks3-cn-beijing-internal.ksyuncs.com'
        empty, first = 'domain:a.invalid', 'domain:b.invalid'
        temp = {empty: {'dns_observation': 'no_address'}}
        nodata = ('inconclusive', [{'result': 'noanswer'}])
        outcomes = {storage: ('fail', []), empty: nodata, first: nodata}
        lifecycle._apply_outcomes(outcomes, temp, {}, set(), dt.date(2026, 12, 26))
        self.assertNotIn('failure_streak', temp[storage])
        self.assertEqual(temp[storage]['next_check_at'], '2027-01-02')
        self.assertEqual(temp[empty]['next_check_at'], '2027-01-02')
        self.assertEqual(temp[first]['next_check_at'], '2026-12-27')

    def test_retry_is_selective_and_cannot_add_a_failure(self):
        keys = ['domain:' + x + '.invalid' for x in ['slow', 'recovered', 'empty', 'alias', 'fake']]
        results = {k: ('inconclusive', [{'detail': d}]) for k, d in zip(keys, [
            'LifetimeTimeout', 'NoNameservers', 'NOERROR_NODATA', 'ambiguous_nxdomain', 'fake_ip_range'])}

        def again(domain, *, lifetime):
            self.assertEqual(lifetime, 5.0)
            return ('success' if domain == 'recovered.invalid' else 'fail'), [{'detail': 'second'}]

        with patch.object(lifecycle, 'probe_domain', side_effect=again) as probe:
            retries = lifecycle.retry_transient(results)
        self.assertEqual(probe.call_count, 2)
        self.assertEqual(set(retries), set(keys[:2]))
        self.assertEqual(results[keys[0]][0], 'inconclusive')
        self.assertEqual(results[keys[1]][0], 'success')
        self.assertEqual(retries[keys[1]]['first'][0]['detail'], 'NoNameservers')
        self.assertEqual(retries[keys[0]]['retry_result'], 'fail')

    def test_rechecks_are_not_new_failures(self):
        outcomes = {str(i): ('fail', []) for i in range(147)}
        records = {k: {'dns_observation': 'absent'} for k in outcomes}
        groups, changes = lifecycle.sample_groups(outcomes, records)
        self.assertEqual(groups['recheck']['fail'], 147)
        self.assertFalse(changes)
        self.assertFalse(lifecycle.health_warnings(groups['first'] + groups['routine'], True, 0))

    def test_cname_target_and_resolver_error_code_are_retained(self):
        exc = missing_domain('alias.invalid')
        name, reply = next(iter(exc.responses().items()))
        reply.answer.append(dns.rrset.from_text(name, 60, 'IN', 'CNAME', 'target.invalid.'))
        # Parse wire data to rebuild the DNS message index after appending the RRset.
        exc = dns.resolver.NXDOMAIN(qnames=[name], responses={name: dns.message.from_wire(reply.to_wire())})
        other = dns.message.make_response(dns.message.make_query('alias.invalid.', 'A'))
        other.set_rcode(dns.rcode.SERVFAIL)
        error = dns.resolver.NoNameservers(request=dns.message.make_query('alias.invalid.', 'A'),
                                           errors=[('8.8.8.8', False, 53, 'SERVFAIL', other)])
        with patch('dns.resolver.Resolver.resolve', side_effect=[exc, exc, error, error]):
            result, evidence = lifecycle.probe_domain('alias.invalid')
        self.assertEqual(result, 'inconclusive')
        self.assertEqual(evidence[0]['negative_name'], 'target.invalid.')
        self.assertEqual(evidence[0]['aliases'], ['target.invalid.'])
        self.assertEqual(evidence[0]['rcode'], 'NXDOMAIN')
        self.assertEqual([item['type'] for item in evidence], ['A', 'AAAA', 'A', 'AAAA'])
        self.assertEqual(evidence[2]['rcode'], 'SERVFAIL')
        self.assertGreaterEqual(evidence[1]['elapsed_ms'], 0)


class LifecycleRunTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.temp = self.root / 'temporary.jsonl'
        self.dead = self.root / 'dead.jsonl'
        self.report = self.root / 'lifecycle-report.json'
        self.retained = self.root / 'cn-additional-retained.json'
        (self.root / 'build-manifest.json').write_bytes(b'{"rules":[]}')
        self.enterContext(patch.multiple(lifecycle, STATE=self.root, CACHE=self.root, TEMP=self.temp,
                                         DEAD=self.dead, MAX_PROBES=100, WORKERS=4))
        self.enterContext(patch('lifecycle.snapshot_domains', return_value=set()))
        self.enterContext(patch('lifecycle.load_rows', return_value=[]))
        self.enterContext(patch('ip_rules.load_platform_cidrs', return_value=({}, {})))
        self.enterContext(patch('lifecycle.today', return_value=dt.date(2026, 12, 19)))
        self.dns = self.enterContext(patch('dns.resolver.Resolver.resolve', side_effect=resolve))
        self.connect = self.enterContext(patch('socket.create_connection',
                                               side_effect=AssertionError('unexpected TCP')))
        self.enterContext(redirect_stdout(io.StringIO()))

    def pending_retirement(self):
        # Retained source entries become suffix rules. Exercise automatic retirement with an exact host.
        lifecycle.load_rows.return_value = [dict(categories=['China'], exact={'old.invalid'}, suffix=set())]
        row = dict(domain='old.invalid', status='temporary', first_failure_at='2026-12-01',
                   failure_streak=10, qualified_at='2026-12-10', last_checked_at='2026-12-16',
                   last_result='fail', observations=[{'date': '2026-12-13'}, {'date': '2026-12-16'}])
        self.temp.write_text(json.dumps(row) + '\n', encoding='utf-8-sig')

    def reject_write(self, path):
        replace = os.replace

        def replace_unless_full(source, target):
            if target == path:
                raise OSError('disk full')
            replace(source, target)

        return patch('os.replace', side_effect=replace_unless_full)

    def test_failed_retirement_write_preserves_the_only_copy_of_failure_history(self):
        self.pending_retirement()
        before = self.temp.read_bytes()
        with self.reject_write(self.dead), self.assertRaisesRegex(OSError, 'disk full'):
            lifecycle.main()
        self.assertEqual(self.temp.read_bytes(), before)
        self.assertFalse(self.dead.exists())
        self.assertFalse(self.report.exists())

    def test_report_write_error_rolls_back_recovery_without_leaving_a_duplicate(self):
        self.dead.write_bytes(b'{"domain":"example.com","status":"dead"}\n')
        before = self.dead.read_bytes()
        with self.reject_write(self.report), self.assertRaisesRegex(OSError, 'disk full'):
            lifecycle.main()
        self.assertEqual(self.dead.read_bytes(), before)
        self.assertFalse(self.temp.exists())

    def test_invalid_observations_cannot_qualify_a_record_for_retirement(self):
        row = dict(domain='old.invalid', failure_streak=10, first_failure_at='2026-12-01',
                   qualified_at='2026-12-10', last_checked_at='2026-12-13', observations=[{'date': '2026-12-13'}])
        for change in (dict(observation_failures=True), dict(observation_failures=1.0),
                       dict(observation_failures=2), dict(observations=None), dict(last_checked_at='2026-12-12'),
                       dict(failure_streak=9, qualified_at=None)):
            with self.subTest(change=change):
                self.temp.write_text('\n' + json.dumps(row | change), encoding='utf-8-sig')
                with self.assertRaisesRegex(ValueError, 'temporary.jsonl:2: .*failure history for domain:old.invalid'):
                    lifecycle.read_jsonl(self.temp)

    def test_error_detail_with_a_unicode_line_separator_round_trips_as_one_record(self):
        rows = {'domain:a.invalid': {'kind': 'domain', 'value': 'a.invalid',
                                     'last_error': 'failed\u2028retry tomorrow'}}
        lifecycle.write_jsonl(self.temp, rows)
        self.assertEqual(lifecycle.read_jsonl(self.temp), rows)

    def test_fake_ip_health_check_skips_all_due_probes(self):
        self.pending_retirement()
        before = lifecycle.read_jsonl(self.temp)

        def fake_positive(domain, rdtype, **kwargs):
            if domain == 'example.com':
                return dns.rrset.from_text(domain, 60, 'IN', 'A', '198.19.255.255')
            return resolve(domain, rdtype, **kwargs)

        self.dns.side_effect = fake_positive
        lifecycle.main()
        report = json.loads(self.report.read_bytes())
        self.assertTrue(report['probe_skipped_for_resolver_failure'])
        self.assertEqual((report['due'], report['probed'], report['backlog']), (1, 0, 1))
        self.assertIn('Resolver health check failed. No domain was retired.', report['warnings'])
        self.assertEqual(lifecycle.read_jsonl(self.temp), before)
        self.assertFalse(lifecycle.read_jsonl(self.dead))

    def test_timeout_fake_ip_and_no_answer_do_not_advance_failure_history(self):
        self.pending_retirement()
        self.dead.write_bytes(b'{"domain":"fake.invalid","status":"dead"}\n')
        self.retained.write_bytes(b'["old.invalid","empty.invalid"]')

        def answers(domain, rdtype, **kwargs):
            if domain == 'old.invalid':
                raise dns.exception.Timeout()
            if domain == 'fake.invalid':
                return dns.rrset.from_text(domain, 60, 'IN', 'A', '192.0.2.1', '198.18.0.0')
            if domain == 'empty.invalid':
                raise dns.resolver.NoAnswer()
            return resolve(domain, rdtype, **kwargs)

        self.dns.side_effect = answers
        lifecycle.main()
        report = json.loads(self.report.read_bytes())
        self.assertEqual(report['outcomes'], {'success': 0, 'fail': 0, 'inconclusive': 3, 'delegated': 0})
        self.assertEqual(report['observations'], {'uncertain': 2, 'no_address': 1})
        pending = lifecycle.read_jsonl(self.temp)['domain:old.invalid']
        self.assertEqual((pending['last_checked_at'], pending['next_check_at']), ('2026-12-16', '2026-12-20'))
        self.assertEqual(len(pending['observations']), 2)
        self.assertEqual(pending['last_inconclusive'][0]['detail'], 'Timeout')
        dead = lifecycle.read_jsonl(self.dead)['domain:fake.invalid']
        self.assertEqual(dead['status'], 'dead')
        self.assertEqual(dead['last_inconclusive'][0]['detail'], 'fake_ip_range')

    def test_retirement_recovery_and_dead_recheck_are_counted_separately(self):
        self.pending_retirement()
        self.dead.write_bytes(b'{"domain":"example.com","status":"dead","marked_dead_at":"2026-09-01"}\n'
                              b'{"domain":"still.invalid","status":"dead"}\n')
        lifecycle.main()
        report = json.loads(self.report.read_bytes())
        self.assertEqual((report['newly_dead'], report['recovered'], report['outcomes']['fail']), (1, 1, 2))
        temp = lifecycle.read_jsonl(self.temp)
        dead = lifecycle.read_jsonl(self.dead)
        self.assertEqual(set(temp), {'domain:example.com'})
        recovered = temp['domain:example.com']
        self.assertEqual((recovered['status'], recovered['failure_streak']), ('active', 0))
        self.assertNotIn('marked_dead_at', recovered)
        self.assertEqual(dead['domain:old.invalid']['observation_failures'], 3)
        self.assertEqual(dead['domain:still.invalid']['next_check_at'], '2027-03-19')

    def register_endpoints(self, hosts):
        registry = self.root / 'registry'
        registry.mkdir()
        (registry / 'ip-endpoints.json').write_text(json.dumps(hosts), encoding='utf8')

    def test_only_declared_endpoints_can_supply_ip_failures(self):
        ip = '192.0.2.42'
        self.assertEqual(lifecycle.probe_ip(ip), ('inconclusive', [{'reason': 'no_declared_service_endpoint'}]))
        self.connect.assert_not_called()
        self.register_endpoints({ip: [1, 65535]})
        self.connect.side_effect = [TimeoutError('timeout'), ConnectionRefusedError('refused')]
        lifecycle.main()
        row = lifecycle.read_jsonl(self.temp)['ip:' + ip]
        self.assertEqual((row['kind'], row['failure_streak']), ('ip', 1))
        self.assertEqual(row['last_error'], [{'port': 1, 'result': 'failed', 'error': 'timeout'},
                                            {'port': 65535, 'result': 'failed', 'error': 'refused'}])
        self.connect.side_effect = [TimeoutError(), self.connect.return_value]
        with patch('lifecycle.today', return_value=dt.date(2026, 12, 20)):
            lifecycle.main()
        recovered = lifecycle.read_jsonl(self.temp)['ip:' + ip]
        self.assertEqual(recovered['failure_streak'], 0)
        self.assertEqual(recovered['last_evidence'], [{'port': 65535, 'result': 'tcp_connected'}])

    def test_failure_wave_defers_final_retirement_and_reports_the_retry(self):
        self.pending_retirement()
        self.enterContext(patch.object(lifecycle, 'MAX_PROBES', 101))
        hosts = [f'new{i}.invalid' for i in range(100)]
        self.retained.write_text(json.dumps(hosts), encoding='utf8')
        lifecycle.main()
        report = json.loads(self.report.read_bytes())
        self.assertEqual((report['hold_reason'], report['held_retirements']), ('new_failures', 1))
        self.assertIn('fail: 100/100 among first and routine checks. Review before retirement.', report['warnings'])
        self.assertIn('new_failures: 1 final decisions deferred for another check.', report['warnings'])
        pending = lifecycle.read_jsonl(self.temp)['domain:old.invalid']
        self.assertEqual((len(pending['observations']), pending['next_check_at']), (2, '2026-12-20'))
        self.assertFalse(lifecycle.read_jsonl(self.dead))

    def test_bad_input_stops_before_dns_or_writes_and_identifies_the_line(self):
        for line in ('{', '[]', '{"domain":" "}', '{"kind":"service","value":"a"}'):
            with self.subTest(line=line):
                original = ('\n' + line).encode()
                self.temp.write_bytes(original)
                with self.assertRaisesRegex(ValueError, 'temporary.jsonl:2:'):
                    lifecycle.main()
                self.dns.assert_not_called()
                self.assertEqual(self.temp.read_bytes(), original)
                self.assertFalse(self.dead.exists())
                self.assertFalse(self.report.exists())

    def test_nxdomain_without_a_response_is_not_independent_failure_evidence(self):
        self.dns.side_effect = [missing_domain('old.invalid'), dns.resolver.NXDOMAIN(),
                                dns.resolver.NXDOMAIN()]
        state, evidence = lifecycle.probe_domain('old.invalid')
        self.assertEqual(state, 'inconclusive')
        self.assertEqual(evidence[-1]['detail'], 'ambiguous_nxdomain')

    def test_timeout_between_failures_breaks_the_streak_and_same_day_retry_is_skipped(self):
        self.retained.write_bytes(b'["old.invalid"]')
        self.temp.write_bytes(b'{"domain":"old.invalid","last_checked_at":"2026-12-18","failure_streak":9,'
                              b'"last_result":"fail","first_failure_at":"2026-12-10"}\n')

        def timeout(domain, rdtype, **kwargs):
            if domain == 'old.invalid':
                raise TimeoutError()
            return resolve(domain, rdtype, **kwargs)

        self.dns.side_effect = timeout
        lifecycle.main()
        self.assertEqual(lifecycle.read_jsonl(self.temp)['domain:old.invalid']['failure_streak'], 9)
        self.dns.side_effect = resolve
        lifecycle.main()
        self.assertEqual(json.loads(self.report.read_bytes())['probed'], 0)
        with patch('lifecycle.today', return_value=dt.date(2026, 12, 20)):
            lifecycle.main()
        row = lifecycle.read_jsonl(self.temp)['domain:old.invalid']
        self.assertEqual((row['first_failure_at'], row['failure_streak']), ('2026-12-20', 1))
        self.assertNotIn('qualified_at', row)

    def test_invalid_port_lists_never_connect_or_count_a_failure(self):
        invalid = ('443', 443, True, None, {'443': True}, ['443'], [True], [443.0], [0], [-1], [65536], [443, False])
        hosts = {f'192.0.2.{i}': ports for i, ports in enumerate(invalid, 1)}
        self.register_endpoints(hosts)
        self.retained.write_bytes(b'["example.com"]')
        self.connect.side_effect = ConnectionRefusedError('refused')
        lifecycle.main()
        self.connect.assert_not_called()
        report = json.loads(self.report.read_bytes())
        self.assertEqual(report['outcomes']['inconclusive'], len(hosts))
        self.assertEqual(report['outcomes']['fail'], 0)
        rows = lifecycle.read_jsonl(self.temp)
        self.assertEqual(rows['domain:example.com']['status'], 'active')
        for ip, ports in hosts.items():
            with self.subTest(ports=ports):
                row = rows['ip:' + ip]
                self.assertNotIn('failure_streak', row)
                self.assertEqual(row['next_check_at'], '2026-12-20')
                self.assertIn('invalid', row['last_inconclusive'][0]['error'])

    def test_completed_history_in_temporary_file_is_rejected_before_any_probe(self):
        self.retained.write_bytes(b'["old.invalid"]')
        row = dict(domain='old.invalid', failure_streak=10, last_result='fail',
                   first_failure_at='2026-11-30', qualified_at='2026-12-09', last_checked_at='2026-12-18',
                   observation_failures=3, observations=[{'date': f'2026-12-{day}'} for day in (12, 15, 18)])
        for extra in ({'status': 'temporary'}, {'status': 'dead'}, {}):
            with self.subTest(extra=extra):
                original = json.dumps(row | extra).encode()
                self.temp.write_bytes(original)
                with self.assertRaisesRegex(ValueError, 'temporary.jsonl:1: .*failure history for domain:old.invalid'):
                    lifecycle.main()
                self.dns.assert_not_called()
                self.connect.assert_not_called()
                self.assertEqual(self.temp.read_bytes(), original)
                self.assertFalse(self.dead.exists())
                self.assertFalse(self.report.exists())

    def test_temporary_status_cannot_hide_completed_observations_in_the_dead_list(self):
        self.pending_retirement()
        lifecycle.main()
        row = json.loads(self.dead.read_bytes())
        self.assertEqual(row['status'], 'dead')
        self.assertEqual(len(row['observations']), 3)
        original = json.dumps(dict(row, status='temporary')).encode()
        self.dead.write_bytes(original)
        self.dns.reset_mock()
        with self.assertRaisesRegex(ValueError, 'dead.jsonl:1: invalid failure history'):
            lifecycle.main()
        self.dns.assert_not_called()
        self.assertEqual(self.dead.read_bytes(), original)

    def test_held_final_check_can_retire_then_recover_on_dead_recheck(self):
        self.pending_retirement()
        pending = json.loads(self.temp.read_bytes())
        pending.update(retirement_held_at='2026-12-19', last_checked_at='2026-12-19', next_check_at='2026-12-20')
        self.temp.write_text(json.dumps(pending), encoding='utf8')
        with patch('lifecycle.today', return_value=dt.date(2026, 12, 20)):
            lifecycle.main()
        retired = lifecycle.read_jsonl(self.dead)['domain:old.invalid']
        self.assertEqual(retired['observation_failures'], 3)
        self.assertNotIn('retirement_held_at', retired)

        def recovered(domain, rdtype, **kwargs):
            if domain == 'old.invalid':
                return dns.rrset.from_text(domain, 60, 'IN', 'A', '192.0.2.1')
            return resolve(domain, rdtype, **kwargs)

        self.dns.side_effect = recovered
        with patch('lifecycle.today', return_value=dt.date(2027, 3, 20)):
            lifecycle.main()
        active = lifecycle.read_jsonl(self.temp)['domain:old.invalid']
        self.assertEqual((active['status'], active['failure_streak'], active['observations']), ('active', 0, []))
        self.assertEqual(json.loads(self.report.read_bytes())['recovered'], 1)
        self.assertFalse(lifecycle.read_jsonl(self.dead))
