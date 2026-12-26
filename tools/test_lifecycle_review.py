import datetime as dt
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import dns.edns
import dns.message
import dns.rcode
import dns.resolver
import dns.rrset

import build
import lifecycle as lc


DAY = dt.date(2026, 12, 26)


class ReviewRegistryTests(unittest.TestCase):
    def test_audit_is_not_a_domain_allowlist(self):
        self.assertEqual(Counter(row['policy'] for row in build.LIFECYCLE_REVIEW.values()), {
            'observe': 85, 'priority': 11, 'preserve': 8, 'manual': 4, 'storage': 10, 'blocker': 4})
        self.assertEqual(lc.PRIORITY, {'eeyy.com', 'gucheng.com', 'kkzj.com', 'win8.net', 'zhaodanji.com',
                                      '91yunxiao.com', 'dgjy.net', 'ozonabc.com', 'skyworthbox.com',
                                      'aldwx.com', 'bigfunapp.cn'})
        self.assertEqual(lc.BLOCK_ONLY, {'qtmojo.com', 'adash.man.aliyuncs.com', 'ad.intl.xiaomi.com',
                                        'tjqonline.cn'})
        self.assertEqual(lc.MANUAL, {'cn.bing.net', 'cn.mm.bing.net', 'ditu.live.com', 'javadoc.applinzi.com'})
        self.assertEqual(set(build.PRESERVED_SERVICES), {'ebank.95559.com.cn', 'fes.qyerstatic.com',
                         'wsdownload.hdslb.net', 'notify.windows.com', 'iachina.cn', 'gcable.com.cn',
                         'homekoo.com', 'qizuang.com'})
        storage = {h for h, row in build.LIFECYCLE_REVIEW.items() if row['policy'] == 'storage'}
        self.assertLessEqual(storage, lc.MAINLAND_OSS_SUFFIXES)
        domains = set(build.LIFECYCLE_REVIEW) | {'cn-hangzhou.aliyuncs.com'}
        candidates = lc.candidates_for_review(set(), domains, [], {}, {'domain:qtmojo.com': {}})
        self.assertEqual(candidates, {'domain:' + h for h in build.LIFECYCLE_REVIEW if h not in lc.BLOCK_ONLY})
        self.assertIn(lc._due_checks(candidates, {}, {}, DAY)[0][7:], lc.PRIORITY)
        self.assertNotIn('domain:aldwx.com', lc.candidates_for_review({'aldwx.com'}, domains, [], {}, {}))

    def test_only_registered_children_and_matching_scopes(self):
        self.assertEqual(lc.REPRESENTATIVES, {h: 'www.' + h for h in (
            'gcable.com.cn', 'homekoo.com', 'qizuang.com', 'iachina.cn')})
        registry = json.loads((build.STATE / 'registry/lifecycle-review.json').read_bytes())
        for child in ('iachina.cn', 'www.eviliachina.cn', 'iachina.cn.example', 'www.iachina.cn.'):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'registry.json'
                item = build.PRESERVED_SERVICES['iachina.cn'] | {'representative': child}
                path.write_text(json.dumps(registry | {'entries': [item]}), encoding='utf8')
                with self.assertRaises(build.BuildError):
                    build.load_lifecycle_review(path)

    def test_upstream_loss_and_stale_dead_record_cannot_change_scope(self):
        facts = {t: [] for row in build.PRESERVED_SERVICES.values() for t in row['targets']}
        facts['Unrelated'] = []
        anchors = {}
        for _ in range(2):
            build.preserve_lifecycle_exceptions(facts, anchors, services=True)
        scopes = {n: {(kind, h) for kind, h, _ in entries} for n, entries in facts.items()}
        build.verify_lifecycle_exceptions(scopes, services=True)
        self.assertEqual(scopes['Unrelated'], set())
        self.assertEqual(scopes['Qyer'], {('exact', 'fes.qyerstatic.com')})
        self.assertIn(('suffix', 'notify.windows.com'), scopes['Windows Push Notifications'])
        for bad in ({('suffix', 'qyerstatic.com')}, scopes['Qyer'] | {('suffix', 'qyerstatic.com')}):
            with self.assertRaisesRegex(ValueError, 'Qyer'):
                build.verify_lifecycle_exceptions(scopes | {'Qyer': bad}, services=True)
        with tempfile.TemporaryDirectory() as folder, patch.object(build, 'STATE', Path(folder)):
            hosts = build.REVIEW_HOLDS | {'near.qyerstatic.com'}
            lc.write_jsonl(build.STATE / 'dead.jsonl', {s: {'domain': s} for s in hosts})
            self.assertEqual(build.retired_domains(set(), set()), {'near.qyerstatic.com'})

    def test_priority_and_reviewed_hosts_are_monitored_without_retiring(self):
        temp, dead = {}, {}
        failures = {'domain:' + h: ('fail', []) for h in build.REVIEW_HOLDS}
        for offset in [*range(10), 12, 15, 18]:
            lc._apply_outcomes(failures, temp, dead, set(), DAY + dt.timedelta(days=offset))
        self.assertFalse(dead)
        self.assertFalse(any(r.get('failure_streak') for r in temp.values()))
        report = lc.review_status({}, temp, {})
        self.assertEqual(set(report['review_queue']), lc.PRIORITY | lc.MANUAL)
        self.assertIsNone(report['review_queue']['dgjy.net']['result'])


class ResolverEvidenceTests(unittest.TestCase):
    def test_ipv6_follows_transient_a_error_without_counting_a_failure(self):
        results = [('inconclusive', 'LifetimeTimeout'), ('active', '2001:db8::1'), ('nxdomain', 'NXDOMAIN')]
        with patch.object(lc, 'query', side_effect=results):
            state, evidence = lc.probe_domain('dual.example')
        self.assertEqual(state, 'success')
        self.assertEqual([r['type'] for r in evidence], ['A', 'AAAA', 'A'])
        self.assertEqual(lc.review_status({'domain:dual.example': (state, evidence)}, {}, {})['ipv6_fallbacks'],
                         ['dual.example'])

    def test_dnssec_ede_blocks_success_in_either_resolver_order(self):
        request = dns.message.make_query('signed.example.', 'A')
        response = dns.message.make_response(request)
        response.set_rcode(dns.rcode.SERVFAIL)
        response.use_edns(options=[dns.edns.EDEOption(9, 'key missing')])
        error = dns.resolver.NoNameservers(request=request, errors=[('8.8.8.8', False, 53, 'SERVFAIL', response)])
        ok = dns.rrset.from_text('signed.example.', 60, 'IN', 'A', '192.0.2.1')
        for replies in ([ok, error, error], [error, error, ok]):
            with patch('dns.resolver.Resolver.resolve', side_effect=replies):
                state, evidence = lc.probe_domain('signed.example')
            self.assertEqual((state, lc.dns_issue(evidence)), ('inconclusive', 'dnssec'))
            outcomes = {'domain:signed.example': (state, evidence)}
            self.assertFalse(lc.retry_transient(outcomes))
            temp = {}
            lc._apply_outcomes(outcomes, temp, {}, set(), DAY)
            row = temp['domain:signed.example']
            self.assertEqual((row['dns_issue'], row['next_check_at']), ('dnssec', '2027-01-02'))
            self.assertNotIn('failure_streak', row)

    def test_repeat_refusal_is_weekly_and_positive_clears_backoff(self):
        reply = dns.message.make_response(dns.message.make_query('refused.example.', 'A'))
        reply.use_edns(options=[dns.edns.EDEOption(23, 'rcode=REFUSED for refused.example/a')])
        detail = lc._response_details(reply)
        self.assertTrue(detail['upstream_refused'])
        key = 'domain:refused.example'
        outcome = {key: ('inconclusive', [{'errors': [detail]}])}
        temp = {}
        lc._apply_outcomes(outcome, temp, {}, set(), DAY)
        self.assertEqual(temp[key]['next_check_at'], '2026-12-27')
        lc._apply_outcomes(outcome, temp, {}, set(), DAY + dt.timedelta(days=1))
        self.assertEqual(temp[key]['next_check_at'], '2027-01-03')
        lc._apply_outcomes({key: ('success', [])}, temp, {}, set(), DAY + dt.timedelta(days=8))
        self.assertNotIn('dns_issue', temp[key])
        self.assertEqual(temp[key]['next_check_at'], '2027-02-02')

    def test_secondary_answers_never_vote_and_primary_health_is_independent(self):
        key = 'domain:bigfunapp.cn'
        outcomes = {key: ('fail', []), 'domain:normal.example': ('fail', []),
                    'domain:ks3-cn-beijing-internal.ksyuncs.com': ('inconclusive', [])}
        for state in ('active', 'nxdomain'):
            with patch.object(lc, 'resolver_health', return_value={'healthy': True}), \
                     patch.object(lc, 'query', return_value=(state, 'answer')) as query:
                checks, _ = lc.supplemental_checks(outcomes)
            self.assertEqual(set(checks), {key})
            query.assert_called_once()
            self.assertEqual(query.call_args.args[:2], ('bigfunapp.cn', '223.5.5.5'))
            self.assertEqual(outcomes[key], ('fail', []))
            temp = {}
            lc._apply_outcomes(outcomes, temp, {}, set(), DAY, checks=checks)
            self.assertNotIn('failure_streak', temp[key])
            self.assertIn('auxiliary', temp[key]['supplemental'])
        with patch.object(lc, 'resolver_health', return_value={'healthy': False}), \
                 patch.object(lc, 'query', side_effect=AssertionError('unhealthy resolver')) as query:
            checks, health = lc.supplemental_checks(outcomes)
        self.assertFalse(health['healthy'])
        self.assertFalse(checks)
        query.assert_not_called()

    def test_representative_does_not_replace_parent_or_leak_to_siblings(self):
        key = 'domain:iachina.cn'
        outcomes = {key: ('fail', []), 'domain:other.iachina.cn': ('fail', [])}
        with patch.object(lc, 'resolver_health', return_value={'healthy': False}), \
                 patch.object(lc, 'probe_domain', return_value=('success', [])) as probe:
            checks, _ = lc.supplemental_checks(outcomes)
        probe.assert_called_once_with('www.iachina.cn', lifetime=2.5)
        self.assertEqual(set(checks), {key})
        temp = {}
        lc._apply_outcomes(outcomes, temp, {}, set(), DAY, checks=checks)
        self.assertEqual(temp[key]['dns_observation'], 'absent')
        self.assertEqual(temp[key]['next_check_at'], '2027-01-25')
        self.assertEqual(temp['domain:other.iachina.cn']['failure_streak'], 1)

    def test_auxiliary_health_exception_does_not_abort_or_change_outcomes(self):
        key = 'domain:bigfunapp.cn'
        outcomes = {key: ('inconclusive', [])}
        with patch.object(lc, 'resolver_health', side_effect=ValueError('malformed reply')):
            checks, health = lc.supplemental_checks(outcomes)
        self.assertFalse(checks)
        self.assertEqual(health, {'healthy': False, 'error': 'ValueError'})
        self.assertEqual(outcomes, {key: ('inconclusive', [])})

    def test_refusal_recognizes_punctuation_without_matching_hostnames(self):
        reply = dns.message.make_response(dns.message.make_query('refused.example.', 'A'))
        for text, expected in [('rcode=REFUSED, source=authority', True), ('(Refused)', True),
                               ('for refused.example/a', False), ('NOTREFUSED', False)]:
            reply.use_edns(options=[dns.edns.EDEOption(23, text)])
            self.assertEqual(lc._response_details(reply).get('upstream_refused', False), expected, text)

    def test_review_queue_does_not_accept_one_sided_recovery(self):
        ok = ('active', '192.0.2.1')
        error = ('inconclusive', 'NoNameservers')
        for answers in ([ok, error, error], [error, error, ok], [ok, ('nxdomain', 'NXDOMAIN')]):
            with patch.object(lc, 'query', side_effect=answers):
                self.assertEqual(lc.probe_domain('dgjy.net')[0], 'inconclusive')
        with patch.object(lc, 'query', side_effect=[ok, ok]):
            self.assertEqual(lc.probe_domain('dgjy.net')[0], 'success')

    def test_unresolved_aaaa_error_cannot_be_cleared_by_a_cname_lookup(self):
        def query(domain, server, rdtype, **kwargs):
            return {'A': ('noanswer', 'NOERROR_NODATA'), 'AAAA': ('inconclusive', 'NoNameservers'),
                    'CNAME': ('active', 'target.example.')}[rdtype]
        with patch.object(lc, 'query', side_effect=query):
            self.assertEqual(lc.probe_domain('alias.example')[0], 'inconclusive')

    def test_auxiliary_limit_preserves_review_order_and_skips_when_idle(self):
        hosts = lc.PRIORITY | lc.MANUAL | {f'{i:03}.example' for i in range(150)}
        outcomes = {'domain:' + h: ('inconclusive', []) for h in hosts}
        with (patch.object(lc, 'resolver_health', return_value={'healthy': True}) as health,
              patch.object(lc, '_server_checks', return_value=[]) as query):
            self.assertEqual(lc.supplemental_checks({}), ({}, None))
            health.assert_not_called()
            checks, _ = lc.supplemental_checks(outcomes)
        self.assertEqual(query.call_count, 128)
        self.assertEqual(len(checks), 128)
        self.assertLessEqual(lc.PRIORITY | lc.MANUAL, {key[7:] for key in checks})
        self.assertEqual({key[7:] for key in lc._due_checks(outcomes, {}, {}, DAY)[:15]},
                         lc.PRIORITY | lc.MANUAL)
