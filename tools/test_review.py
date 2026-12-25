from __future__ import annotations
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import review
from review import apply_domains, load, status_for


def domain(**changes):
    return {'id':'d1','kind':'domain','match':'suffix','value':'service.example.com','action':'approve',
            'name':'New Service','category':'AI Intl','reviewed_at':'2026-12-13',
            'evidence':['https://example.com/official-domain-list'],'reason':'Reviewed destination scope',**changes}


class ReviewDecisionTests(unittest.TestCase):
    def read(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'decisions.json'
            path.write_text(json.dumps({'version':1,'decisions':rows}),'utf-8')
            return load(path)

    def test_domain_approval_adds_platform_and_category_without_removing_upstream(self):
        facts={'OpenAI':[('suffix','openai.com',{'source':'upstream'})], 'AI Intl':[('suffix','openai.com',{})]}
        prior=copy.deepcopy(facts)
        cats={}
        apply_domains(facts,cats,self.read([domain()]))
        self.assertEqual(facts['OpenAI'],prior['OpenAI'])
        self.assertIn(('suffix','openai.com',{}),facts['AI Intl'])
        self.assertEqual(facts['New Service'][0][:2],('suffix','service.example.com'))
        self.assertEqual(cats['New Service'],{'AI Intl'})
        self.assertEqual(facts['New Service'][0][2]['decision_id'],'d1')

    def test_foreign_mainland_and_native_decisions_enter_separate_direct_sets(self):
        for category in ['China-Native','Foreign Direct']:
            facts,cats={},{}
            apply_domains(facts,cats,self.read([domain(category=category)]))
            self.assertEqual(facts['China'],facts[category])
            self.assertNotIn('AI Intl',facts)

    def test_defer_and_reject_stay_saved_and_never_enter_production(self):
        rows=self.read([domain(action='defer'),domain(id='d2',value='other.example.com',action='reject')])
        facts,cats={},{}
        apply_domains(facts,cats,rows)
        self.assertEqual(facts,{})
        with patch.object(review,'load',return_value=rows):
            report=review.decisions_report()
        self.assertEqual(report['counts']['domain'],{'approve':0,'defer':1,'reject':1})
        self.assertEqual([row['id'] for row in report['deferred']],['d1'])
        self.assertEqual([row['id'] for row in report['rejected']],['d2'])
        self.assertEqual(report['publication_check'],'not-run')
        self.assertEqual(report['notifications'],'paused')

    def test_invalid_or_duplicate_decisions_fail_before_generation(self):
        cases=[[domain(),domain(id='d2')], [domain(category='typo')], [domain(name='../bad')],
               [domain(evidence=[])], [domain(match='suffix',value='UPPER.example.com')]]
        for rows in cases:
            with self.subTest(rows=rows),self.assertRaises(ValueError): self.read(rows)

    def test_approval_needs_a_host_in_every_evidence_url(self):
        for url in ('https://', 'http:///source', 'https://bad host/path'):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, 'evidence'):
                self.read([domain(evidence=['https://example.com', url])])

    def test_opposite_region_cannot_silently_reclassify_existing_source(self):
        facts={'AI Intl':[('suffix','service.example.com',{'source':'upstream'})]}
        before=copy.deepcopy(facts)
        with self.assertRaises(ValueError):
            apply_domains(facts,{},self.read([domain(category='China-Native')]))
        self.assertEqual(facts,before)

    def test_ip_approval_reaches_platform_and_category_and_preserves_official_ips(self):
        from ip_rules import attach_platform_cidrs
        decision=domain(kind='ip',match='cidr',value='8.8.8.0/24',purpose='service-destination')
        rows=[{'name':cat,'categories':[cat],'exact':set(),'suffix':set()} for cat in sorted(review.INTL)]
        with patch.object(review,'load',return_value=self.read([decision])):
            counts=attach_platform_cidrs(rows,{'New Service':{'1.1.1.0/24'}})
        by_name={row['name']:row for row in rows}
        self.assertEqual(by_name['New Service']['ip_cidr'],{'8.8.8.0/24','1.1.1.0/24'})
        self.assertEqual(by_name['AI Intl']['ip_cidr'],{'8.8.8.0/24','1.1.1.0/24'})
        self.assertEqual(counts['AI Intl'],2)
        with patch.object(review,'load',return_value=self.read([decision])):
            report=review.decisions_report(rows)
        self.assertEqual(report['applied'][0]['publication_status'],'published')


    def test_approved_decision_must_be_present_in_each_target_output(self):
        rows = self.read([domain()])
        output_rows = [
            {'name':'New Service','exact':set(),'suffix':{'service.example.com'}},
            {'name':'AI Intl','exact':set(),'suffix':{'service.example.com'}},
        ]
        with patch.object(review,'load',return_value=rows):
            report=review.decisions_report(output_rows)
        self.assertEqual(report['publication_check'],'passed')
        self.assertEqual(report['applied'][0]['publication_status'],'published')
        output_rows.pop()
        with patch.object(review,'load',return_value=rows):
            report=review.decisions_report(output_rows)
        self.assertEqual(report['publication_check'], 'failed')
        self.assertEqual(report['applied'][0]['publication_status'],'missing')
        self.assertEqual(report['applied'][0]['target_outputs'][-1],{'name':'AI Intl','present':False})

    def test_deferred_ads_tagged_httpdns_is_not_protected_from_blocking(self):
        public_dns=domain(id='dns-pub',match='exact',value='dns.pub',name='DNS CN',
                          category='China-Native',purpose='dns')
        app_httpdns=domain(id='dns-iqiyi',match='exact',value='dns.iqiyi.com',name='DNS CN',
                           category='China-Native',purpose='dns',action='defer')
        rows=self.read([public_dns,app_httpdns])
        with patch.object(review,'load',return_value=rows):
            self.assertEqual(review.protected_dns(),{'dns.pub'})
            self.assertEqual(status_for('domain','exact','DNS CN','dns.iqiyi.com'), 'defer')

    def test_egress_entire_asn_private_and_noncanonical_networks_cannot_be_approved(self):
        base=domain(kind='ip',match='cidr',value='8.8.8.0/24',purpose='service-destination')
        for changes in [{'value':'8.8.8.1/24'},{'value':'10.0.0.0/8'},{'value':'0.0.0.0/0'},
                        {'purpose':'egress'},{'match':'asn','value':'13335'}]:
            with self.subTest(changes=changes),self.assertRaises(ValueError): self.read([base|changes])


if __name__=='__main__': unittest.main()
