import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from sync import resolve_metacube_file
from external_sources import parse_agh_rules, parse_business_allow, _parse_yaml_rules, _covered_domain, _partition_ai_rows, sync_ai
import external_sources, review


class MetaCubeResolverTests(unittest.TestCase):
    def test_recursive_includes_expand_category_members(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'category-ai.list').write_text('include:service-a\n+.example.com\n', encoding='utf-8')
            (root / 'service-a.list').write_text('full:api.example.net\ninclude:service-b\n', encoding='utf-8')
            (root / 'service-b.list').write_text('keyword:token\n', encoding='utf-8')
            values, unsupported = resolve_metacube_file('category-ai', root)
            self.assertEqual(values, {('full', 'api.example.net'), ('keyword', 'token'), ('domain', 'example.com')})
            self.assertEqual(unsupported, [])

    def test_cycles_and_missing_includes_are_reported(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'a.list').write_text('include:b\n', encoding='utf-8')
            (root / 'b.list').write_text('include:a\ninclude:missing\n', encoding='utf-8')
            values, unsupported = resolve_metacube_file('a', root)
            self.assertEqual(values, set())
            self.assertEqual({row['reason'] for row in unsupported}, {'cyclic include', 'included file missing'})

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            values, unsupported = resolve_metacube_file('../outside', Path(td))
            self.assertEqual(values, set())
            self.assertEqual(unsupported[0]['reason'], 'unsafe include name')


class SupplementarySourceTests(unittest.TestCase):
    def test_agh_parser_preserves_sections_and_domains(self):
        rows = parse_agh_rules(
            "! --- 字节系广告 ---\n||ads.example.com^$important\n"
            "! --- 微软系遥测 ---\n||events.example.net^$important\n"
        )
        self.assertEqual([row['domain'] for row in rows], ['ads.example.com', 'events.example.net'])
        self.assertEqual(rows[0]['section'], '字节系广告')
        self.assertEqual(rows[1]['section'], '微软系遥测')

    def test_agh_business_allow_preserves_policy_rules_for_audit(self):
        rows = parse_business_allow(
            "version: 1\nrules:\n  - 'DOMAIN-SUFFIX,sc-static.net,\U0001f4b3 Stripe'\n"
        )
        self.assertEqual(rows, [{'line': 3, 'kind': 'DOMAIN-SUFFIX', 'domain': 'sc-static.net',
                                 'policy': '\U0001f4b3 Stripe',
                                 'raw': 'DOMAIN-SUFFIX,sc-static.net,\U0001f4b3 Stripe'}])

    def test_unknown_ai_provider_is_not_a_classification_crash(self):
        # The parser remains format-agnostic; sync_ai reports an unmapped file as a candidate.
        rows = _parse_yaml_rules('payload:\n  - DOMAIN,provider.example.com\n')
        self.assertEqual(rows[0]['kind'], 'DOMAIN')

    def test_ai_parser_keeps_ip_and_domain_types_separate(self):
        rows = _parse_yaml_rules(
            'payload:\n'
            '  - DOMAIN,api.example.com\n'
            '  - DOMAIN-SUFFIX,example.org\n'
            '  - IP-CIDR,192.0.2.0/24,no-resolve\n'
        )
        self.assertEqual([row['kind'] for row in rows], ['DOMAIN', 'DOMAIN-SUFFIX', 'IP-CIDR'])
        self.assertEqual(rows[2]['value'], '192.0.2.0/24')

    def test_domain_coverage_does_not_treat_shared_root_as_provider_specific(self):
        self.assertTrue(_covered_domain('DOMAIN', 'api.openai.com', set(), {'openai.com'}))
        self.assertFalse(_covered_domain('DOMAIN', 'static.cloudflareinsights.com', set(), {'openai.com'}))

    def test_narrower_suffix_does_not_claim_to_cover_a_broader_provider_rule(self):
        self.assertFalse(_covered_domain('DOMAIN-SUFFIX', 'google.com', set(), {'api.google.com'}))
        self.assertTrue(_covered_domain('DOMAIN-SUFFIX', 'api.google.com', set(), {'google.com'}))


    def test_ai_candidates_use_the_shared_domain_and_ip_decisions(self):
        decisions = [
            {'id':'d-defer','kind':'domain','match':'suffix','value':'missing.example','action':'defer',
             'name':'OpenAI','category':'AI Intl','reviewed_at':'2026-12-13','evidence':['https://example.com'], 'reason':'Needs review'},
            {'id':'d-approve','kind':'domain','match':'suffix','value':'approved.example.com','action':'approve',
             'name':'OpenAI','category':'AI Intl','reviewed_at':'2026-12-13','evidence':['https://example.com'], 'reason':'Verified'},
            {'id':'ip-reject','kind':'ip','match':'cidr','value':'203.0.113.0/24','action':'reject',
             'name':'OpenAI','category':'AI Intl','purpose':'service-destination','reviewed_at':'2026-12-13',
             'evidence':['https://example.com'], 'reason':'Not an owned endpoint'},
            {'id':'asn-defer','kind':'ip','match':'asn','value':'64512','action':'defer',
             'name':'OpenAI','category':'AI Intl','purpose':'service-destination','reviewed_at':'2026-12-13',
             'evidence':['https://example.com'], 'reason':'ASN scope is too broad'},
        ]
        files = {
            'AIProviders.yaml': b'providers: [OpenAI]\n',
            'OpenAI.yaml': (
                'payload:\n'
                '  - DOMAIN-SUFFIX,missing.example\n'
                '  - DOMAIN-SUFFIX,approved.example.com\n'
                '  - IP-CIDR,203.0.113.0/24,no-resolve\n'
                '  - IP-ASN,64512,no-resolve\n'
            ).encode(),
        }
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            state=root/'.ruleset'
            cache=root/'cache'
            canon=state/'canonical'
            canon.mkdir(parents=True)
            lock={'mode':'fresh','repository':'zfdang/clash-ruleset-ai-providers','commit':'a'*40}
            with patch.object(external_sources,'STATE',state), \
                 patch.object(external_sources,'CACHE',cache), \
                 patch.object(external_sources,'CANON',canon), \
                 patch.object(external_sources,'_snapshot',return_value=(lock,files)), \
                 patch.object(review,'load',return_value=decisions):
                report,_=sync_ai(lambda *_: b'')
            provider=report['providers']['OpenAI']
            self.assertEqual(provider['approved_domain_records'],1)
            self.assertEqual(provider['deferred_domain_records'],1)
            self.assertEqual(provider['candidate_domain_records'],0)
            self.assertEqual({row['status'] for row in report['providers']['OpenAI']['missing_domains']}, {'approved','defer'})
            ip_report=json.loads((state/'ai-ip-candidates.json').read_text(encoding='utf-8'))
            self.assertEqual({row['status'] for row in ip_report['rules']}, {'reject','defer'})
            self.assertEqual(report['ip_candidate_status_counts'],
                             {'candidate':0,'approved':0,'deferred':1,'rejected':1})

    def test_keyword_regex_and_ip_records_are_counted_separately(self):
        rows = _parse_yaml_rules(
            'payload:\n'
            '  - DOMAIN,api.example.com\n'
            '  - DOMAIN-KEYWORD,chatgpt\n'
            '  - DOMAIN-REGEX,"^(api|web),openai\\.com$"\n'
            '  - IP-CIDR,192.0.2.0/24,no-resolve\n'
            '  - IP-ASN,399358,no-resolve\n'
            '  - DOMAIN-NEW,host.example\n'
        )
        domains, ips, other = _partition_ai_rows(rows)
        self.assertEqual(len(domains), 1)
        self.assertEqual([row['kind'] for row in ips], ['IP-CIDR', 'IP-ASN'])
        self.assertEqual([row['kind'] for row in other], ['DOMAIN-KEYWORD', 'DOMAIN-REGEX', 'DOMAIN-NEW'])
        self.assertEqual(other[1]['value'], '"^(api|web),openai\\.com$"')


if __name__ == '__main__':
    unittest.main()
