import copy, itertools, json, re, tempfile, unittest
from fnmatch import fnmatchcase
from unittest.mock import patch
from pathlib import Path
from pcdn import Rules, load, prepare, regex_globs, render, route_overlaps, wildcard_regex
from build import compile_srs, decompiled_values


class PcdnTests(unittest.TestCase):
    def test_selected_dae_sections(self):
        rules=load()
        self.assertIn('xyydedge',rules.values['DOMAIN-KEYWORD'])
        self.assertIn('hcdn.video.qq.com',rules.values['DOMAIN-SUFFIX'])
        self.assertNotIn('stun',rules.values['DOMAIN-KEYWORD'])
        self.assertNotIn('kwaicdn',rules.values['DOMAIN-KEYWORD'])
        self.assertNotIn('volcvideo',rules.values['DOMAIN-KEYWORD'])

    def test_finished_snapshots_are_not_kept_alive_by_matches(self):
        import gc
        import weakref

        rules = Rules('DOMAIN,one.example')
        self.assertTrue(rules.matches('one.example'))
        previous = weakref.ref(rules)
        del rules
        gc.collect()
        self.assertIsNone(previous())

    def test_generated_rules_validate_like_source_rules_and_refresh_matches(self):
        rules = Rules('DOMAIN,one.example')
        host = 'two.example'
        self.assertFalse(rules.matches(host))
        for kind, value in [('DOMAIN-KEYWORD', ''), ('DOMAIN-REGEX', ''), ('DOMAIN', 'not a host'),
                            ('DOMAIN-SUFFIX', 'two.example,REJECT'), ('UNKNOWN', 'two')]:
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                rules.add(kind, value)
        rules.add('DOMAIN', 'TWO.EXAMPLE')
        self.assertTrue(rules.matches(host))
        rules.remove([('DOMAIN', host)])
        self.assertFalse(rules.matches(host))

    def test_suffix_boundaries(self):
        r=Rules('DOMAIN-SUFFIX,pcdn.example.com\nDOMAIN,one.example.com\n')
        self.assertTrue(r.matches('a.pcdn.example.com'))
        self.assertTrue(r.matches('pcdn.example.com'))
        self.assertFalse(r.matches('notpcdn.example.com'))
        self.assertFalse(r.matches('a.one.example.com'))
        self.assertFalse(r.matches('one.example.com',suffix=True))

    def test_blocker_matches_are_removed_from_ordinary_routes(self):
        rules=Rules('DOMAIN-SUFFIX,pcdn.example.com\nDOMAIN-KEYWORD,chunk.p2p.example.com\nDOMAIN-WILDCARD,stun*.example.com\n')
        source=[{'name':'Example','output_name':'Example','categories':[],
                 'exact':{'a.pcdn.example.com','a-chunk.p2p.example.com','stun1.example.com','ok.example.com'},
                 'suffix':{'example.com','pcdn.example.com','p2p.example.com','stun2.example.com'}}]
        rows=copy.deepcopy(source);report=prepare(rows,rules)
        self.assertEqual(rows[0]['exact'],{'ok.example.com'})
        self.assertEqual(rows[0]['suffix'],{'example.com','p2p.example.com'})
        self.assertEqual(rows[-1]['name'],'pcdn')
        self.assertEqual(rows[-1]['exact'],set())
        self.assertEqual(rows[-1]['suffix'],{'pcdn.example.com'})
        self.assertEqual(report['removed_from_other_rulesets'],5)
        again=copy.deepcopy(source);self.assertEqual(prepare(again,rules),report)
        self.assertEqual(rows,again)

    def test_verified_service_removes_blocker_without_losing_child_or_sibling(self):
        from business_allow import exclude_from_blocking
        rules = Rules('DOMAIN-SUFFIX,example.com\nDOMAIN,ads.example.com\n'
                      'DOMAIN-SUFFIX,pcdn.example.com\nDOMAIN,unrelated.test')
        removed = exclude_from_blocking(rules, set(), exact_hosts={'www.example.com'})
        self.assertEqual([r['value'] for r in removed], ['example.com'])
        self.assertFalse(rules.matches('www.example.com'))
        for host in ('ads.example.com', 'p2p.pcdn.example.com', 'unrelated.test'):
            self.assertTrue(rules.matches(host))

    def test_route_overlap_checks_exact_and_direct_pattern_matches(self):
        rules=Rules('DOMAIN-SUFFIX,blocked.example.com\nDOMAIN-WILDCARD,stun*.example.net\n'
                    r'DOMAIN-REGEX,.*pcdn.*youku\.com$'+'\n')
        self.assertTrue(route_overlaps(rules,'exact','x.blocked.example.com'))
        self.assertTrue(route_overlaps(rules,'suffix','blocked.example.com'))
        self.assertTrue(route_overlaps(rules,'suffix','stun.example.net'))
        self.assertFalse(route_overlaps(rules,'suffix','example.net'))
        self.assertTrue(route_overlaps(rules,'suffix','pcdn.youku.com'))
        self.assertFalse(route_overlaps(rules,'suffix','youku.com'))
        self.assertFalse(route_overlaps(rules,'suffix','115.com'))
        self.assertFalse(route_overlaps(rules,'suffix','unrelated.test'))
        keyword_rules = Rules('DOMAIN-KEYWORD,pcdn\n')
        self.assertTrue(route_overlaps(keyword_rules,'exact','ipcdn.apple.com'))
        self.assertFalse(route_overlaps(keyword_rules,'suffix','example.com'))

    def test_unrelated_cdn_hosts_do_not_match_pcdn(self):
        rules=load()
        for child in ('pcdn.xmcdn.com', 'hcdn.video.qq.com'):
            self.assertTrue(rules.matches(child), child)
        for domain in ['ipcdn.apple.com','tripcdn.cn','dmcdn.net','keepcdn.com']:
            self.assertFalse(rules.matches(domain))
            self.assertFalse(rules.declared_match(domain))
            self.assertFalse(rules.declared_match(domain,suffix=True))

    def test_bilivideo_cn_prefix_alone_is_not_pcdn(self):
        rules = load()
        for host in ('cn-edge.bilivideo.com', 'cn-edge.bilivideo.cn',
                     'cn-edge.bilivideo.com.example.org'):
            self.assertFalse(rules.matches(host), host)
        self.assertTrue(rules.matches('cn-edge.mcdn.bilivideo.com'))

    def test_bilibili_playback_and_pcdn_boundaries(self):
        rules = load()
        for host in ('cn-hbwh-cm-01-01.bilivideo.com', 'upos-sz-mirrorhw.bilivideo.com',
                     'bvc.bilivideo.com', 'video.bvc.bilivideo.com', 'cm.bilibili.com',
                     'upos-sz-302edge.bilivideo.com', 'pcdn.biliapi.net.example.org',
                     'pcdn.notbiliapi.net', 'pcdn.biliapixnet', 'api.biliapi.net'):
            with self.subTest(normal=host):
                self.assertFalse(rules.matches(host))
        for host in ('xy120x241x225x16xy.mcdn.bilivideo.cn', 'upos-sz-302ppio.bilivideo.com',
                     'upos-sz-302kodo.bilivideo.com', 'pcdn.biliapi.net', 'x-pcdn-1.biliapi.net',
                     'cdn.pcdn.biliapi.net', 'a.pcdn.x.biliapi.net'):
            with self.subTest(pcdn=host):
                self.assertTrue(rules.matches(host))
        for name in ('kodo', 'ppio'):
            self.assertTrue(rules.declared_match(f'upos-sz-302{name}.bilivideo.com'))

    def test_bilibili_reporting_stays_blocked_by_ads_only_at_the_original_hosts(self):
        from blocking import parse_ads_extra
        from build import STATE

        pcdn = load()
        ads, _ = parse_ads_extra((STATE / 'registry/ads-extra.txt').read_text('utf-8-sig'))
        for host in ('data.bilibili.com', 'dataflow.biliapi.com'):
            with self.subTest(host=host):
                self.assertFalse(pcdn.matches(host))
                self.assertTrue(ads.declared_match(host))
                self.assertFalse(ads.matches('child.' + host))

    def test_coverage_counts_converted_rules_and_mrs_only_subscriptions(self):
        from verify import verify_blocking_coverage

        domain = Rules('DOMAIN,one.example.com')
        patterns = Rules(r'DOMAIN-REGEX,edge\.(com|cn)')
        complete = {'coverage_status': 'complete', 'unrepresented': []}
        for client, rules, fields in [
            ('Mihomo', domain, dict(primary='sample.mrs', domain_only='sample.mrs',
                                    mrs_domain_rules=1, additional_rules=0, total=1)),
            ('sing-box', patterns, dict(total=1)),
            ('Loon', patterns, dict(total=2)),
        ]:
            with self.subTest(client=client):
                report = complete | fields
                verify_blocking_coverage('sample', client, rules, report)
                with self.assertRaisesRegex(RuntimeError, f'sample {client}.*total'):
                    verify_blocking_coverage('sample', client, rules, report | {'total': 0})

    def test_exact_blocker_child_does_not_remove_brand_parent_suffix(self):
        rules = Rules('DOMAIN,click.aliexpress.com\n')
        self.assertTrue(route_overlaps(rules, 'exact', 'click.aliexpress.com'))
        self.assertTrue(route_overlaps(rules, 'suffix', 'click.aliexpress.com'))
        self.assertFalse(route_overlaps(rules, 'suffix', 'aliexpress.com'))

    def test_narrower_suffix_blocker_does_not_remove_brand_parent_suffix(self):
        rules = Rules('DOMAIN-SUFFIX,ads.youtube.com\n')
        self.assertTrue(route_overlaps(rules, 'suffix', 'ads.youtube.com'))
        self.assertFalse(route_overlaps(rules, 'suffix', 'youtube.com'))

    def test_bare_keyword_removes_matching_roots_but_not_unrelated_parents(self):
        rules = Rules('DOMAIN-KEYWORD,mcdn\n')
        self.assertTrue(route_overlaps(rules, 'exact', 'daumcdn.net'))
        self.assertTrue(route_overlaps(rules, 'suffix', 'daumcdn.net'))
        self.assertFalse(route_overlaps(rules, 'suffix', 'daum.net'))

    def test_keyword_removal_requires_evidence_not_membership(self):
        from business_allow import exclude_from_blocking
        rules = Rules('DOMAIN-KEYWORD,pcdn\nDOMAIN-KEYWORD,hcdn\nDOMAIN,edge.tripcdn.com')
        rows = [{'name': 'Brand', 'output_name': 'Brand', 'exact': {'ipcdn.apple.com'},
                 'suffix': {'apple.com', 'tripcdn.com', 'qhcdn.com'}}]
        exclude_from_blocking(rules, set(), exact_hosts={'images.tripcdn.com'})
        prepare(rows, rules)
        self.assertEqual(rows[0]['suffix'], {'apple.com', 'tripcdn.com'})
        self.assertEqual(rows[0]['exact'], {'ipcdn.apple.com'})
        self.assertEqual(rules.values['DOMAIN-KEYWORD'], {'hcdn'})
        self.assertTrue(rules.matches('edge.tripcdn.com'))

    def test_exempted_patterns_are_not_used_after_filtering(self):
        from business_allow import exclude_from_blocking
        rules = Rules('DOMAIN-WILDCARD,*promo.example.org\nDOMAIN-KEYWORD,ads.example.org')
        self.assertTrue(route_overlaps(rules, 'suffix', 'promo.example.org'))
        exclude_from_blocking(rules, {'example.org'}, strict=True)
        for value in ('promo.example.org', 'ads.example.org'):
            self.assertFalse(route_overlaps(rules, 'suffix', value))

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

    def test_unescaped_regex_dots_translate_to_single_character_wildcards(self):
        cases = {
            r'.*p2p.*qq.com': '*p2p*qq?com*',
            r'.*pcdn.*biliapi.net': '*pcdn*biliapi?net*',
            r'.*pcdn.*youku.com': '*pcdn*youku?com*',
        }
        for regex, expected in cases.items():
            with self.subTest(regex=regex):
                self.assertEqual(regex_globs(regex), [expected])

    def test_numeric_regex_is_not_widened(self):
        regex=r'trk-([0-9\-]+)\.douyucdn\.cn'
        self.assertIsNone(regex_globs(regex))
        rules=Rules('DOMAIN-REGEX,'+regex)
        self.assertTrue(rules.matches('trk-12-34.douyucdn.cn'))
        self.assertFalse(rules.matches('trk-api.douyucdn.cn'))
        self.assertIn('DOMAIN-REGEX,'+regex,load().text_extra('Quantumult-X')[1])

    def test_tracker_globs_match_only_the_original_dns_label_range(self):
        regex = r'trk-([0-9\-]+)\.douyucdn\.cn'
        rule = 'DOMAIN-REGEX,' + regex
        rules = Rules(rule)
        for client in ('Surge', 'Loon'):
            lines, missing = rules.text_extra(client)
            self.assertEqual(missing, [], client)
            self.assertEqual(len(set(lines)), 59)
            self.assertTrue(all(line.startswith('DOMAIN-WILDCARD,') for line in lines))
            globs = [line.split(',', 1)[1] for line in lines]
            hosts = ['trk-' + '1' * n + '.douyucdn.cn' for n in range(1, 60)]
            hosts += ['a.pretrk-09-87.douyucdn.cn.example', 'trk--0.douyucdn.cn',
                      'trk-.douyucdn.cn', 'trk-api.douyucdn.cn', 'trk-1a2.douyucdn.cn',
                      'trk-1.2.douyucdn.cn', 'trk-1xdouyucdn.cn', 'trk-1.douyucdnxcn']
            for host in hosts:
                self.assertEqual(any(fnmatchcase(host, g) for g in globs),
                                 bool(re.search(regex, host)), (client, host))
        for client in ('Quantumult-X', 'Shadowrocket'):
            self.assertEqual(rules.text_extra(client), ([], [rule]))

    def test_shadowrocket_exports_supported_wildcards_without_widening_regex(self):
        rules=load()
        lines,missing=rules.text_extra('Shadowrocket')
        output={line.partition(',')[2] for line in lines if line.startswith('DOMAIN-WILDCARD,')}
        expected=set(rules.values['DOMAIN-WILDCARD'])
        for regex in rules.values['DOMAIN-REGEX']:
            expected.update(regex_globs(regex) or [])
        self.assertEqual(output,expected)
        self.assertEqual(len(missing),1)
        self.assertTrue(missing[0].startswith('DOMAIN-REGEX,trk-'))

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
