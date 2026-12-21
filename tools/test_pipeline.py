import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import parse_source_text, compact, is_domain_overlap, under_domain_roots, BuildError
from lifecycle import fail_record

# Input is a domain-only set; comments and duplicates are handled without needing company labels.
text='# Total Lines: 10002 | Updated: 2026-12-10 13:48:53\n'+'\n'.join(f'd{i}.example.com' for i in range(10001))+'\nd1.example.com\n'
domains,meta=parse_source_text(text,min_domains=10000)
assert len(domains)==10001 and meta['declared_lines']==10002
try: parse_source_text('# Total Lines: 3\na.example.com\n',min_domains=1)
except BuildError: pass
else: raise AssertionError('declared count collapse should fail')
assert is_domain_overlap('chat.openai.com','DOMAIN-SUFFIX','openai.com')
assert is_domain_overlap('openai.com','DOMAIN-SUFFIX','chat.openai.com')
assert not is_domain_overlap('example.cn','DOMAIN-SUFFIX','openai.com')
assert under_domain_roots('api.didiglobal.com', {'didiglobal.com'})
assert under_domain_roots('lazada.com', {'lazada.com'})
assert under_domain_roots('tenant.qcloud.com', {'qcloud.com'})
assert under_domain_roots('cosbj.myqcloud.com', {'myqcloud.com'})
assert not under_domain_roots('notdidiglobal.com', {'didiglobal.com'})
assert compact({'api.example.com'},{'example.com','sub.example.com'})==([],['example.com'])
start=dt.date(2026,12,1); rec={}
for offset in range(10):
    day=start+dt.timedelta(days=offset)
    rec,dead=fail_record('no-such-domain.invalid',rec,day,'NXDOMAIN')
    assert not dead
assert rec['failure_streak']==10 and rec['next_check_at']==(start+dt.timedelta(days=12)).isoformat()
for offset in (12,15):
    rec,dead=fail_record('no-such-domain.invalid',rec,start+dt.timedelta(days=offset),'NXDOMAIN')
    assert not dead
rec,dead=fail_record('no-such-domain.invalid',rec,start+dt.timedelta(days=18),'NXDOMAIN')
assert dead and rec['observation_failures']==3
# Classification output is a build gate: a named category member cannot vanish silently.
repo=Path(__file__).resolve().parents[1]
classification_path=repo/'.ruleset'/'classification-report.json'
manifest_path=repo/'.ruleset'/'manifest.json'
dispositions_path=repo/'.ruleset'/'source-dispositions.json'
if classification_path.exists() and manifest_path.exists() and dispositions_path.exists():
    report=json.loads(classification_path.read_text(encoding='utf-8'))
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    dispositions=json.loads(dispositions_path.read_text(encoding='utf-8'))
    shrink_path=repo/'.ruleset'/'classification-shrink-report.json'
    if shrink_path.exists():
        shrink=json.loads(shrink_path.read_text(encoding='utf-8'))
        assert shrink.get('status') == 'passed', 'classification attempted an unreviewed shrink'
        assert shrink.get('removed_facts', 0) == 0, 'canonical facts were removed by classification'
    by_name={x['name']:x for x in manifest}
    assert len(dispositions)==report['source_tags'], 'some upstream files lack a disposition'
    assert not report.get('category_member_build_failures'), 'a named category member failed classification'
    assert not any(x.get('reason_code') in {'unexplained-empty', 'source-present-unresolved'} for x in report.get('empty_items', [])), 'a source-backed empty ruleset was not accounted for'
    assert by_name.get('BBC',{}).get('domain_rules',0)>0, 'BBC upstream category members were cleared'
    assert by_name.get('Apple Intelligence',{}).get('categories')==['AI Intl']
    empty_by_name={x['name']:x for x in report.get('empty_items',[])}
    assert by_name.get('Alibaba Cloud',{}).get('domain_rules',0)>0
    assert 'Alibaba Cloud' not in empty_by_name
    character_ai=by_name.get('Character AI',{})
    assert character_ai.get('domain_rules',0)>=2, 'Character AI endpoint seed was not generated'
    character_rules=set((repo/'.ruleset'/'canonical'/'Character AI.canonical.txt').read_text(encoding='utf-8').splitlines())
    assert {'DOMAIN,character.ai','DOMAIN,support.character.ai'} <= character_rules
    character_status=next((x for x in report.get('requested_status',[]) if x.get('output_name')=='Character AI'),{})
    assert character_status.get('status')=='generated' and character_status.get('portable_rules',0)>=2
    assert not any(line=='DOMAIN-SUFFIX,alibabacloud.com' for line in (repo/'.ruleset'/'canonical'/'China-Native.canonical.txt').read_text(encoding='utf-8').splitlines())
    region_exceptions=report.get('source_region_exceptions',[])
    assert len([r for r in region_exceptions if r.get('value') not in {'qq.com','weibo.com'}])==4
    assert {'qq.com','weibo.com'} <= {r['value'] for r in region_exceptions}
    for name,host in [('QQ','qq.com'),('Tencent','qq.com'),
                      ('Weibo','weibo.com'),('Sina','weibo.com')]:
        rules=(repo/'.ruleset'/'canonical'/(name+'.canonical.txt')).read_text(encoding='utf-8').splitlines()
        assert 'DOMAIN-SUFFIX,'+host in rules, (name,host)
    wechat = (repo/'.ruleset'/'canonical'/'WeChat.canonical.txt').read_text(encoding='utf-8').splitlines()
    assert {
        'DOMAIN-SUFFIX,wechat.com',
        'DOMAIN-SUFFIX,weixin.com',
        'DOMAIN,weixin.qq.com',
        'DOMAIN,api.weixin.qq.com',
        'DOMAIN,mp.weixin.qq.com',
        'DOMAIN,open.weixin.qq.com',
        'DOMAIN,api.mch.weixin.qq.com',
        'DOMAIN,api2.mch.weixin.qq.com',
        'DOMAIN,pay.weixin.qq.com',
        'DOMAIN-SUFFIX,wechatpay.cn',
    } <= set(wechat)
    assert 'DOMAIN-SUFFIX,weixinbridge.com' not in wechat
    assert 'DOMAIN-SUFFIX,weixin110.qq.com' not in wechat
    for name in ('Qwen Intl','Alibaba Model Studio Intl','Kimi Intl','Z.ai','MiniMax Intl',
                 'Tencent Hunyuan Intl','BytePlus ModelArk','Baidu Qianfan Intl','StepFun Intl','Kling AI Intl'):
        assert by_name[name]['domain_rules'] and 'AI Intl' in by_name[name]['categories'], name
    for name in ('Tencent Hunyuan','Baidu Qianfan','StepFun'):
        assert 'China-Native' in by_name[name]['categories'], name
    for name in ('DeepSeek Global','ByteDance Seed','Baidu ERNIE','Kling AI Media','Tencent Hunyuan Shared'):
        assert by_name[name]['categories']==['Standalone'], name
    alibaba_cloud=(repo/'.ruleset'/'canonical'/'Alibaba Cloud.canonical.txt').read_text(encoding='utf-8')
    assert all(f'DOMAIN,{d}' in alibaba_cloud for d in ('account-cn.alibabacloud.com','api.alibabacloud.com','cn.alibabacloud.com','status.alibabacloud.com'))
    assert by_name.get('Bahamut',{}).get('categories')==['Games Intl','Media Intl']
    for category in ('AI Intl','Games Intl','News Intl','Media Intl','Social Intl','Payments Intl','Crypto','Banks'):
        assert by_name.get(category,{}).get('domain_rules',0)>0, f'empty category aggregate: {category}'
    business_catalog=json.loads((repo/'.ruleset'/'registry'/'business-catalog.json').read_text(encoding='utf-8'))
    functional_names=[item['name'] for item in business_catalog['functional_categories']]
    for category in functional_names:
        assert by_name.get(category,{}).get('domain_rules',0)>0, f'empty functional category: {category}'
    brand_rows={item['name']:item for item in business_catalog['brands']}
    assert {'Google','Apple','Amazon','Microsoft','Meta','NVIDIA','Cloudflare'} <= brand_rows.keys()
    for brand in brand_rows:
        row=by_name.get(brand,{})
        assert row.get('domain_rules',0)>0, f'empty brand bundle: {brand}'
        assert 'Brand Bundles' in row.get('categories', []), f'incorrect brand category: {brand}'
        assert not any(name.casefold()==(brand+' all').casefold() for name in by_name), f'unwanted All suffix for {brand}'
        for member in brand_rows[brand]['members']:
            assert by_name.get(member,{}).get('domain_rules',0)>0, f'missing brand product detail: {brand} / {member}'
    for product in business_catalog['products']:
        assert by_name.get(product['name'],{}).get('domain_rules',0)>0, f'empty brand product rule: {product["name"]}'
    assert 'YouTube Music' in brand_rows['Google']['members']
    assert 'Media Intl' in by_name['YouTube Music']['categories']
    assert 'Google Music' not in by_name
    google_account=(repo/'.ruleset'/'canonical'/'Google Account.canonical.txt').read_text(encoding='utf-8').splitlines()
    google_drive=(repo/'.ruleset'/'canonical'/'Google Drive.canonical.txt').read_text(encoding='utf-8').splitlines()
    google_search=(repo/'.ruleset'/'canonical'/'Google Search.canonical.txt').read_text(encoding='utf-8').splitlines()
    assert 'DOMAIN-SUFFIX,accounts.google.com' in google_account
    assert 'DOMAIN-SUFFIX,drive.google.com' in google_drive
    assert 'DOMAIN,www.google.com' in google_search
    brand_coverage=json.loads((repo/'.ruleset'/'brand-coverage.json').read_text(encoding='utf-8'))
    assert {item['name'] for item in brand_coverage['brands']}==set(brand_rows)
    apple_detail = {'App Store', 'Siri', 'TestFlight', 'Apple Pay', 'Apple Maps', 'Apple Account',
                    'FaceTime', 'iMessage', 'HomeKit', 'Shazam', 'Apple Podcasts', 'APNs'}
    assert apple_detail <= set(next(b['products'] for b in brand_coverage['brands'] if b['name'] == 'Apple'))
    assert not {'Gemini', 'Google Gemini', 'Messenger'} & by_name.keys()
    assert 'AI Intl' in by_name['Google AI']['categories']
    assert 'Google AI' in next(b['products'] for b in brand_coverage['brands'] if b['name'] == 'Google')
    for service in ('Telegram', 'WhatsApp', 'Slack', 'Discord', 'LINE', 'Facebook Messenger'):
        assert {'Communication', 'Social Intl'} <= set(by_name[service]['categories']), service
    assert by_name.get('TikTok',{}).get('categories')==['Media Intl']
    assert by_name.get('JPMorgan Chase US',{}).get('categories')==['Banks']
    airwallex=by_name.get('Airwallex',{})
    assert airwallex.get('categories')==['Payments Intl'] and airwallex.get('domain_rules',0)>0, 'Airwallex classification was dropped'
    airwallex_canonical=(repo/'.ruleset'/'canonical'/'Airwallex.canonical.txt').read_text(encoding='utf-8')
    assert 'DOMAIN-SUFFIX,airwallex.com' in airwallex_canonical, 'Airwallex root was not generated'
    apple=by_name.get('AppleUpdate',{})
    assert apple.get('domain_rules',0)>0, 'Apple Update ruleset was not generated'
    apple_canonical=(repo/'.ruleset'/'canonical'/'AppleUpdate.canonical.txt').read_text(encoding='utf-8')
    apple_update_suffixes=('appldnld.apple.com','gdmf.apple.com','mesu.apple.com','xp.apple.com')
    assert all(f'DOMAIN-SUFFIX,{host}' in apple_canonical for host in apple_update_suffixes), 'Apple Update upstream suffix hosts are missing'
    assert 'DOMAIN,ns.itunes.apple.com' in apple_canonical, 'Apple Update caller-provided exact host is missing'
    assert all(f'DOMAIN,{host}' not in apple_canonical for host in apple_update_suffixes), 'Apple Update upstream suffix scope was narrowed to exact'
    assert 'Alipay MO' in by_name and 'Alipay Macau' not in by_name
    assert 'Princess Connect JP' in by_name and 'Princess Connect Japan' not in by_name
    assert not any(x['name']=='ClawHub China' for x in manifest)
    from review import load as load_reviews
    global_direct = {r['name'] for r in load_reviews() if r.get('action') == 'approve'
                     and r.get('category') == 'Foreign Direct' and r.get('scope') == 'global'}
    assert all(x['name'].endswith(' CN') or x['name'] in global_direct
               for x in manifest if 'Foreign Direct' in x.get('categories',[])
               and x['name'] not in ('Foreign Direct','China'))
print(json.dumps({'source_parser':'passed','cross_category_overlap':'passed','lifecycle_10_plus_3_6_9':'passed','classification_accountability':'passed'}))
