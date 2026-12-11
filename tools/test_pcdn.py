import copy, itertools, json, re, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from pcdn import Rules, load, prepare, regex_globs, render, wildcard_regex
from build import compile_srs, decompiled_values


class PcdnTests(unittest.TestCase):
    def test_selected_dae_sections(self):
        rules=load()
        self.assertIn('xyydedge',rules.values['DOMAIN-KEYWORD'])
        self.assertIn('hcdn.video.qq.com',rules.values['DOMAIN-SUFFIX'])
        self.assertNotIn('stun',rules.values['DOMAIN-KEYWORD'])
        self.assertNotIn('kwaicdn',rules.values['DOMAIN-KEYWORD'])
        self.assertNotIn('volcvideo',rules.values['DOMAIN-KEYWORD'])

    def test_suffix_boundaries(self):
        r=Rules('DOMAIN-SUFFIX,pcdn.example.com\nDOMAIN,one.example.com\n')
        self.assertTrue(r.matches('a.pcdn.example.com'))
        self.assertTrue(r.matches('pcdn.example.com'))
        self.assertFalse(r.matches('notpcdn.example.com'))
        self.assertFalse(r.matches('a.one.example.com'))
        self.assertFalse(r.matches('one.example.com',suffix=True))

    def test_move_rules_without_removing_broad_parents(self):
        rules=Rules('DOMAIN-SUFFIX,pcdn.example.com\nDOMAIN-KEYWORD,-p2p-\nDOMAIN-WILDCARD,stun*.example.com\n')
        source=[{'name':'Example','output_name':'Example','categories':[],
                 'exact':{'a.pcdn.example.com','a-p2p-b.example.com','stun1.example.com','ok.example.com'},
                 'suffix':{'example.com','pcdn.example.com','stun2.example.com'}}]
        rows=copy.deepcopy(source);report=prepare(rows,rules)
        self.assertEqual(rows[0]['exact'],{'ok.example.com','a-p2p-b.example.com','stun1.example.com'})
        self.assertEqual(rows[0]['suffix'],{'example.com','stun2.example.com'})
        self.assertEqual(rows[-1]['name'],'pcdn')
        self.assertNotIn('stun1.example.com',rows[-1]['exact'])
        self.assertEqual(report['removed_from_other_rulesets'],2)
        again=copy.deepcopy(source);self.assertEqual(prepare(again,rules),report)
        self.assertEqual(rows,again)

    def test_keywords_do_not_reclassify_normal_cdn_domains(self):
        rules=load()
        for domain in ['ipcdn.apple.com','tripcdn.cn','dmcdn.net','keepcdn.com']:
            self.assertTrue(rules.matches(domain))
            self.assertFalse(rules.declared_match(domain))
            self.assertFalse(rules.declared_match(domain,suffix=True))

    def test_regex_globs_preserve_matching(self):
        hostparts=['a','x','p2p','pcdn','p2p-gslb','p2p1','stun1','prefix','p2p-1','a-p2p-b',
                   'a-p2p-pull','a-p2p','a-p2p-x','pcdn-a']
        endings=['qq.com','qq.com.evil','biliapi.net','youku.com','douyucdn.cn',
                 'pull.yximgs.com','video-voip.com','live-voip.com','example.com']
        hosts=['.'.join((a,b)) for a,b in itertools.product(hostparts,endings)]
        hosts += ['a-p2p-gslb.example.com','p2p.gslb','a.trk-12.douyucdn.cn',
                  'a.pcdn.x.biliapi.net','evilp2p-qq.com.evil','pcdn.biliapi.net']
        for regex in load().values['DOMAIN-REGEX']:
            globs=regex_globs(regex)
            if globs is None: continue
            translated=[re.compile(wildcard_regex(g)) for g in globs]
            for host in hosts:
                self.assertEqual(bool(re.search(regex,host)),any(g.search(host) for g in translated),(regex,host,globs))

    def test_numeric_regex_is_not_widened(self):
        regex=r'trk-([0-9\-]+)\.douyucdn\.cn'
        self.assertIsNone(regex_globs(regex))
        rules=Rules('DOMAIN-REGEX,'+regex)
        self.assertTrue(rules.matches('trk-12-34.douyucdn.cn'))
        self.assertFalse(rules.matches('trk-api.douyucdn.cn'))
        self.assertIn('DOMAIN-REGEX,'+regex,load().text_extra('Quantumult-X')[1])

    def test_payloads_have_no_policy_except_qx(self):
        rules=load()
        for client in ['Mihomo','Stash','Surge','Loon','Shadowrocket']:
            lines,_=rules.text_extra(client)
            self.assertTrue(all(len(v.split(','))==2 for v in lines))
        self.assertTrue(all(v.endswith(',reject') for v in rules.text_extra('Quantumult-X')[0]))

    def test_all_advanced_matchers_retained_in_singbox(self):
        rules=load();extra=rules.singbox_extra()
        self.assertEqual(set(extra['domain_keyword']),rules.values['DOMAIN-KEYWORD'])
        self.assertTrue(rules.values['DOMAIN-REGEX']<=set(extra['domain_regex']))
        self.assertTrue({wildcard_regex(v) for v in rules.values['DOMAIN-WILDCARD']}<=set(extra['domain_regex']))


    def test_singbox_scalar_decompiler_fields_round_trip(self):
        regex=r'^speed\.(coe|open)\.ad\.[a-z]{2,6}\.prod\.hosts\.example$'
        extra={'domain_keyword':['single-keyword'],'domain_regex':[regex]}
        decoded={'rules':[{'domain':['ads.example'],'domain_suffix':['example'],'domain_keyword':'single-keyword','domain_regex':regex}]}
        self.assertEqual(decompiled_values(decoded,'domain_keyword'),{'single-keyword'})
        self.assertEqual(decompiled_values(decoded,'domain_regex'),{regex})

        def fake_run(args):
            if args[2]=='compile':
                Path(args[-1]).write_bytes(b'compiled-srs')
            else:
                Path(args[-1]).write_text(json.dumps(decoded),encoding='utf-8')
            return ''

        with tempfile.TemporaryDirectory() as td:
            target=Path(td)/'Ads.srs'
            with patch('build.run',side_effect=fake_run):
                compile_srs(Path('sing-box'), 'Ads', ['ads.example'], ['example'], target, extra)
            self.assertEqual(target.read_bytes(),b'compiled-srs')


    def test_classical_subscription_is_complete_on_its_own(self):
        import yaml
        rules=Rules('DOMAIN,one.example.com\nDOMAIN-SUFFIX,pcdn.example.com\n'
                    'DOMAIN-KEYWORD,-p2p-\nDOMAIN-WILDCARD,stun*.example.com\n'
                    r'DOMAIN-REGEX,trk-([0-9\-]+)\.example\.com'+'\n')
        rows=[];report=prepare(rows,rules);row=rows[0]
        source={'domain':sorted(row['exact']),'domain_suffix':sorted(row['suffix']),**rules.singbox_extra()}
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'sing-box').mkdir()
            (root/'sing-box'/'pcdn.json').write_text(json.dumps({'version':2,'rules':[source]}),'utf-8')
            with patch('build.CLIENTS',{'Mihomo':'.mrs','Stash':'.mrs'}):
                render(root,rules,report)
            for client in ('Mihomo','Stash'):
                primary=root/client/'pcdn.yaml'
                payload=yaml.safe_load(primary.read_text('utf-8'))['payload']
                standalone=Rules('\n'.join(payload))
                for host in ('one.example.com','a.pcdn.example.com','x-p2p-y.example.com',
                             'stun1.example.com','trk-12-34.example.com','ok.example.com'):
                    self.assertEqual(standalone.matches(host),rules.matches(host),(client,host))
                self.assertIn('DOMAIN,one.example.com',payload)
                self.assertIn('DOMAIN-SUFFIX,pcdn.example.com',payload)
                self.assertEqual(report['client_coverage'][client]['total'],5)

if __name__=='__main__':unittest.main()
