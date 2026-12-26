"""Route products by purpose, independently of the parent company's scope."""
import hashlib
import json
from ipaddress import ip_network
from urllib.parse import urlparse

from build import BUSINESS_CATALOG, DIRECT_CATEGORIES, FUNCTIONAL_CATEGORIES, INTL_CATEGORIES, STATE, valid_host, safe_name, under_domain_roots
from classification_guard import _current_covers
from review import valid_evidence_url
from additions import SHARED_CLOUD_ROOTS
from business_allow import normal_services

ALLOWED_CATEGORIES = INTL_CATEGORIES | FUNCTIONAL_CATEGORIES | {'China-Native', 'Standalone'}
ALLOWED_SCOPES = {'service', 'shared', 'international', 'mainland'}

REGISTRY = STATE / 'registry'
ENDPOINTS = json.loads((REGISTRY / 'service-endpoints.json').read_text('utf-8'))
NORMAL_SERVICES = normal_services()


# Preserve the reviewed Google list in its original order. Verify the exact
# dotted, LF-terminated source before using it for either build or verification.
GOOGLE_SOURCE = next(b['regional_suffixes'] for b in BUSINESS_CATALOG['brands'] if b['name'] == 'Google')
GOOGLE_REGIONS = tuple(GOOGLE_SOURCE['values'])


def google_region_facts():
    raw = ''.join(f'.{host}\n' for host in GOOGLE_REGIONS).encode('ascii')
    if (GOOGLE_SOURCE['evidence_url'] != 'https://www.google.com/supported_domains'
            or hashlib.sha256(raw).hexdigest() != GOOGLE_SOURCE['sha256']
            or not GOOGLE_REGIONS or len(set(GOOGLE_REGIONS)) != len(GOOGLE_REGIONS)):
        raise ValueError('Google: invalid reviewed supported_domains snapshot')
    for line, host in enumerate(GOOGLE_REGIONS, 1):
        if not host.startswith('google.') or not valid_host('Google', host):
            raise ValueError(f'Google: invalid regional domain {host}')
        yield 'suffix', host, {'source': 'audited-official-host', 'url': GOOGLE_SOURCE['evidence_url'],
                               'line': line, 'raw': '.' + host, 'reviewed_at': GOOGLE_SOURCE['reviewed_at'],
                               'preserve_in_brand': True}


def verify_google_regions(scope):
    for kind, host, _ in google_region_facts():
        if (kind, host) not in scope:
            raise ValueError(f'Google: missing brand suffix {host}')
        parent = host.partition('.')[2]
        if _current_covers('suffix', parent, scope):
            raise ValueError(f'Google: regional suffix widened to {parent} or its parent')
    for host in ('google.com.jp', 'www.google.com.jp', 'notgoogle.co.jp', 'google.co.jp.invalid'):
        if _current_covers('exact', host, scope):
            raise ValueError(f'Google: unreviewed regional match {host}')


def add_verified_hosts(facts):
    # Evidence is specific to a host and to the named subscriptions. Neither a
    # regional category nor an entire parent suffix is inferred from a brand.
    destinations = {item['name'] for item in ENDPOINTS} | {k for k, v in facts.items() if v}
    # Storage providers get their regional suffixes later in route_storage.
    destinations.update(name for provider in STORAGE for name in provider['targets'])
    for row in NORMAL_SERVICES:
        host = row['host']
        for name in row.get('targets', ()):
            if name not in destinations or not valid_host(name, host):
                raise ValueError(f'Unknown service or invalid exact host: {name} / {host}')
            facts.setdefault(name, []).append(('exact', host, {'source': 'verified-service',
                                                               'url': row['evidence'], 'refs': row['ids'],
                                                               'decision': row['reason']}))


# Shared infrastructure needs a specific service host. Never adopt all tenants.
SHARED_PARENTS = {'klingai.com', 'baidu.com', 'bytedance.com', 'deepseek.com'} | SHARED_CLOUD_ROOTS
TENANT_ROOTS = {
    'herokuapp.com', 'fly.dev', 'toolforge.org', 'wmcloud.org', 'wmflabs.org', 'vercel.app', 'now.sh',
    'pages.dev', 'workers.dev', 'r2.dev', 'trycloudflare.com', 'bitbucket.io',
    'ts.net',  # https://tailscale.com/docs/concepts/tailnet-name
}
REGIONAL_HOSTS = {host.removeprefix('+.') for item in ENDPOINTS for host in item['hosts']
                  if item['scope'] in ('shared', 'international')}
REVIEWED_DOMESTIC_CLOUD_HOSTS = {
    host for item in ENDPOINTS
    if item.get('scope') == 'mainland' or 'China-Native' in item.get('also_categories', [])
    for host in item['hosts']
    if not host.startswith('+.') and under_domain_roots(host, SHARED_CLOUD_ROOTS)
}
# Regional storage evidence is independent of tenant ownership and blocker exceptions.
STORAGE = json.loads((REGISTRY / 'mainland-storage.json').read_text('utf-8'))
STORAGE_ROOTS = {root for row in STORAGE for root in row['roots']}
STORAGE_EXCLUDED = {host for row in STORAGE for host in row['exclude']}
STORAGE_TARGETS = ('China-Native', 'China')


def storage_facts(rows):
    for row in rows:
        source = urlparse(row['source'])
        if (source.scheme != 'https' or not source.hostname or (not row['regions'] and not row['exclude'])
                or bool(row['targets']) != bool(row['regions']) or not row['note'].strip()
                or row['match'] != 'suffix'):
            raise ValueError(f'Incomplete storage evidence: {row["provider"]}')
        for region, hosts in row['regions'].items():
            if not region.strip() or not hosts:
                raise ValueError(f'Empty storage region: {row["provider"]}')
            for host in hosts:
                if (not valid_host('China', host) or host in STORAGE_ROOTS
                        or not any(host.endswith('.' + root) for root in row['roots'])
                        or any(host == x or host.endswith('.' + x) or x.endswith('.' + host)
                               for x in STORAGE_EXCLUDED)):
                    raise ValueError(f'Invalid mainland storage suffix: {host}')
                yield row, region, host


MAINLAND_OSS_SUFFIXES = {host for _, _, host in storage_facts(STORAGE)}


def covers_storage_tenant(target, host):
    return any(target in row['targets'] and host.endswith('.' + endpoint)
               for row, _, endpoint in storage_facts(STORAGE))


def route_storage(facts, categories):
    # Filter before compaction so a shared parent cannot absorb a reviewed child.
    for target in STORAGE_TARGETS:
        facts[target] = [fact for fact in facts[target]
                         if not (fact[0] == 'suffix' and fact[1] in STORAGE_ROOTS)]
    for row, region, host in storage_facts(STORAGE):
        fact = ('suffix', host, {'source': 'reviewed-storage', 'url': row['source'],
                                 'provider': row['provider'], 'region': region, 'scope': 'mainland'})
        for target in (*STORAGE_TARGETS, *row['targets']):
            facts[target].append(fact)
            if target not in STORAGE_TARGETS:
                categories[target].add('China-Native')


CN_PAY = 'cn-apple-pay-gateway.apple.com'
NON_VIDEO = {'Archiveofourown', 'Copymanga', 'Deviantart', 'Fanfiction', 'Ficbook',
             'Goodreads', 'Manhuagui', 'Pixiv', 'Volmoe', 'Wallhaven', 'Webnovel'}
GAME_PORTALS = set('''4gamer.net 4gamers.com.tw appget.com appmedia.jp automaton-media.com denfaminicogamer.jp
    dengekionline.com esports.gg famitsu.com gameapps.hk gamebase.com.tw gamebusiness.jp gamespark.jp
    inside-games.jp gamefocus.co.kr gamemeca.com gameover.com.hk gamer.ne.jp onlinegamer.jp greatgame.asia
    hobbigame.com igcc.jp ign.com ignimg.com madewithunity.jp qoo-app.com saiganak.com sqool.net
    tgdaily.co.kr thisisgame.com wanuxi.com bestdori.com colorfulstage.com'''.split())
NEWS_CORP = set('''adelaidenow.com.au api.news cairnspost.com.au couriermail.com.au dailytelegraph.com.au
    fnlondon.com geelongadvertiser.com.au goldcoastbulletin.com.au heraldsun.com.au marketwatch.com
    newcastlenewslocal.com.au news.co.uk news.com.au news.net.au newsapi.com.au newscdn.com.au
    newssyndication.com ntnews.com.au storyful.com theaustralian.com.au thechronicle.com.au
    themercury.com.au themessengeradelaide.com.au townsvillebulletin.com.au weeklytimesnow.com.au'''.split())


def news_entry(fact):
    _, host, meta = fact
    tag = meta['source']
    if tag == 'fox':
        return ('news' in host or host in {'foxbusiness.com', 'fxn.ws', 'ktvu.com', 'kicu.tv', 'foxweather.com'}
                or host.startswith('myfox') or (host.startswith('fox') and host[3:4].isdigit()))
    if tag == 'newscorp':
        return host in NEWS_CORP
    if tag in {'cbs', 'nbcuniversal', 'tvb'}:
        return host in {'cbsnews.com', 'nbcnews.com', 's-nbcnews.com', 'news.tvb.com'}
    return tag not in {'harpercollins', 'reagroup', 'tubi', 'ycombinator', 'mytvsuper'}


def check_route_categories(categories):
    # Standalone makes the entire subscription a proxy target in build.py.
    for name, groups in categories.items():
        direct = DIRECT_CATEGORIES.intersection(groups)
        if direct and 'Standalone' in groups:
            raise ValueError(f'{name}: Standalone conflicts with {sorted(direct)}. '
                             'Split international endpoints into a separate subscription.')


def route(facts, categories, statuses):
    def leave(name, group):
        categories[name].discard(group)
        if not categories[name] and facts.get(name):
            categories[name].add('Standalone')

    def join(name, group):
        if facts.get(name):
            categories[name].discard('Standalone')
            categories[name].add(group)
            facts[group].extend(facts[name])

    # A service may be named by two source selectors, one of which is empty.
    # The upstream Kling product includes mainland and overseas services.
    # Retain the original subscription, but do not direct the Singapore API to China.
    leave('Kling AI', 'China-Native')
    for name in ('China-Native', 'China'):
        facts[name] = [v for v in facts[name] if v[:2] != ('suffix', 'klingai.com')]
    # A vendor dependency does not make its entire namespace a VoIP service.
    for name in ('Talkatone', 'VoIP'):
        facts[name] = [v for v in facts[name] if v[2]['source'] != 'talkatone'
                       or v[1] in {'talkatone.com', 'tktn.at', 'tktn.be'}]
    leave('Chime', 'Banks')
    leave('DMM', 'Media Intl')
    for name, groups in list(categories.items()):
        if 'Finance Intl' in groups:
            leave(name, 'Finance Intl')
            if name != 'Finance Shared Endpoints':
                join(name, 'Finance')
    for name in ('Fox', 'Newscorp', 'Cbs', 'Nbcuniversal', 'Tvb', 'Reagroup', 'Harpercollins', 'Tubi', 'Ycombinator'):
        leave(name, 'News Intl')
    facts['News Intl'] = [v for v in facts['News Intl'] if news_entry(v)]
    join('Tubi', 'Media Intl')
    join('Hacker News', 'News Intl')
    leave('Envato', 'AI Intl')
    facts['AI Intl'] = [v for v in facts['AI Intl'] if v[2]['source'] != 'envato']
    for name in ('Wynd', 'Wisekey'):
        leave(name, 'Crypto')
    facts['Crypto'] = [v for v in facts['Crypto'] if v[2]['source'] not in {'wisekey', 'wynd'}
                       or v[1] in {'wisecoin.com', 'wynd.network'}]
    leave('Chesscom', 'Media Intl')
    join('Chesscom', 'Games Intl')
    for name in NON_VIDEO | {'Abc'}:
        leave(name, 'Media Intl')
    excluded = {v[1] for name in NON_VIDEO | {'Chesscom'} for v in facts.get(name, ())}
    excluded.update({'abcnews.com', 'syosetu.com', 'unsplash.com', 'yande.re', 'openbook.org.tw'})
    keep = []
    for v in facts['Media Intl']:
        tag, host = v[2]['source'], v[1]
        if tag in {'category-games-!cn', 'category-enhance-gaming'} or host in GAME_PORTALS:
            facts['Games Intl'].append(v)
        elif tag in {'category-novel', 'category-acg'} or host in excluded:
            # Preserve upstream inline scope outside the streaming subscription.
            if tag.startswith('category-'):
                name = 'Reading' if tag == 'category-novel' or host in {'syosetu.com','openbook.org.tw'} else 'Creative Media'
                categories[name].add('Standalone')
                facts[name].append(v)
        else:
            keep.append(v)
    facts['Media Intl'] = keep
    for name in ('Mastercard', 'Payments Intl', 'Finance'):
        facts[name] = [v for v in facts[name] if not (v[1] == 'nab.com.au' and v[2]['source'] == 'mastercard')]
    facts['Payments Intl'] = [v for v in facts['Payments Intl'] if v[1] != CN_PAY]
    # Retain the full Apple Pay product while giving the international aggregate
    # a separate, machine-checkable non-China scope.
    facts['Apple Pay Intl'] = [v for v in facts.get('Apple Pay', ()) if v[1] != CN_PAY]
    categories['Apple Pay'].discard('Payments Intl')
    if facts['Apple Pay Intl']:
        categories['Apple Pay Intl'].add('Payments Intl')
        facts['Payments Intl'].extend(facts['Apple Pay Intl'])
    for item in ENDPOINTS:
        also_categories = item.get('also_categories', [])
        name, group = item['name'], item['category']
        if (group not in ALLOWED_CATEGORIES or group == name or item.get('scope') not in ALLOWED_SCOPES
                or not valid_host(name, urlparse(item['evidence']).hostname or '')
                or not item['evidence'].startswith('https://')):
            raise ValueError(f'Invalid service or evidence: {item}')
        if (not isinstance(also_categories, list) or any(category != 'China-Native' for category in also_categories)
                or (also_categories and (item['scope'] != 'shared'
                                         or any(host.startswith('+.') for host in item['hosts'])))):
            raise ValueError(f'Invalid additional endpoint route for {name}: {also_categories}')
        if (not item.get('hosts') or safe_name(name) != name
                or (group == 'China-Native') != (item['scope'] == 'mainland')
                or (group == 'Standalone') != (item['scope'] == 'shared')
                or (item['scope'] == 'international' and group != 'AI Intl')):
            raise ValueError(f'Invalid endpoint scope for {name}: {group}/{item["scope"]}')
        categories[name].add(group)
        for host in item['hosts']:
            kind, value = ('suffix', host[2:]) if host.startswith('+.') else ('exact', host)
            if not valid_host(name, value) or '.' not in value or value in SHARED_PARENTS or value in TENANT_ROOTS:
                raise ValueError(f'Invalid endpoint: {host}')
            fact = (kind, value, {'source':'reviewed-service', 'url':item['evidence'], 'scope':item['scope']})
            facts[name].append(fact)
            for target in ([group] if group != 'Standalone' else []) + also_categories:
                facts[target].append(fact)
                if target == 'China-Native':
                    facts['China'].append(fact)
    route_storage(facts, categories)
    check_route_categories(categories)
    # Seed's bilingual site is separate from the international ModelArk API.
    facts['ByteDance AI Intl'].extend(facts['BytePlus ModelArk'])
    for row in statuses:
        name = row['output_name']
        if facts.get(name) and row['category'] in categories[name] and any(v[2]['source']=='reviewed-service' for v in facts[name]):
            row.update(status='generated', portable_rules=len({(k,v) for k,v,_ in facts[name]}))


# Meta retired CrowdTangle on 2024-08-14. Only remove the original service's
# suffix, never unrelated third-party records or a manually approved host.
# https://about.fb.com/news/2023/11/new-tools-to-support-independent-research/
# Meta shut down Workplace on 2026-05-31.
# https://about.fb.com/news/2021/10/workplace-fifth-birthday/
RETIRED = {domain: ('facebook', {'Facebook', 'Meta', 'Social Intl'})
           for domain in ('crowdtangle.com', 'workplace.com')}


# Each withdrawal names the originating upstream tag and affected subscriptions.
# Keep these distinct from RETIRED so migration evidence remains mandatory.
REGIONAL_HOLDS = {
    'in.th': 'THNIC public registration suffix',
    'ms': 'Montserrat country-code top-level domain (IANA)',
    'staticfile.org': 'Staticfile directs users to staticfile.net',
    'joybuy.com': 'JD European retail service',
    'voovmeeting.com': 'International VooV Meeting product',
    'wesingapp.com': 'International WeSing product',
}
WITHDRAWN_SUFFIXES = {
    'jchat.io': ('jiguang', {'jiguang', 'China-Native', 'China'}),
    'staticfile.org': ('staticfile', {'staticfile', 'qiniu', 'China-Native', 'China'}),
    'xuexi365.net': ('chaoxing', {'chaoxing'}),
    'joybuy.com': ('jd', {'China-Native', 'China'}),
    'paypal-support.com': ('paypal', {'PayPal', 'Payments Intl'}),
    'googleplus.com': ('google', {'Google'}),
}


def retire_services(facts):
    for host, (origin, names) in (RETIRED | WITHDRAWN_SUFFIXES).items():
        for name in names & facts.keys():
            facts[name] = [(k, v, meta) for k, v, meta in facts[name]
                           if (k, v, meta['source']) != ('suffix', host, origin)]


def previous_publication():
    # sync.py replaces the source lock before rendering. The quality report
    # still identifies the previous verified client snapshot at both gates.
    published = STATE / 'quality-report.json'
    return json.loads(published.read_bytes()).get('v2fly') if published.exists() else None


def check_migrations(changes, current, records, *, suffix='.canonical.txt', previous_v2fly=None):
    """Limit withdrawals to one published baseline and require coverage for each migration."""
    def valid_retirement_evidence(value):
        return isinstance(value, list) and bool(value) and all(
            valid_evidence_url(url, https_only=True) for url in value)

    unresolved = []
    for change in changes:
        source = change['file'].removesuffix(suffix)
        missing = []
        for entry in change['removed']:
            key = ('+.' if entry['kind']=='suffix' else '') + entry['value']
            policy = records.get(source, {})
            if entry['kind'] == 'suffix' and entry['value'] in RETIRED and source in RETIRED[entry['value']][1]:
                continue
            if (source in {'Talkatone', 'VoIP'} and entry['kind'] == 'suffix'
                    and policy.get('reason', '').strip() and entry['value'] in policy.get('retire_suffixes', [])):
                continue
            withdrawal = policy.get('withdrawals', {}).get(key)
            if (withdrawal and previous_v2fly and previous_v2fly == withdrawal.get('previous_v2fly')
                    and withdrawal.get('reason', '').strip() and source in {'China-Native', 'China'}
                    and current.get(change['file']) and entry['kind'] == 'suffix'):
                continue
            # A broad shared-cloud parent can be retired from a named brand or
            # regional aggregate when the audit records the reason, official
            # evidence and impact. Specific child hosts remain eligible through
            # their own reviewed service rules.
            if (withdrawal and withdrawal.get('action') == 'retire'
                    and withdrawal.get('reason', '').strip()
                    and valid_retirement_evidence(withdrawal.get('evidence'))
                    and withdrawal.get('impact', '').strip()
                    and current.get(change['file']) and entry['kind'] == 'suffix'):
                continue
            # A renamed subscription has no current file under its old name.
            # Allow an explicit, evidence-backed retirement for a removed old
            # fact only when the migration names a live replacement file.
            replacement = withdrawal.get('replacement') if withdrawal else None
            if (withdrawal and withdrawal.get('action') == 'retire'
                    and withdrawal.get('source_removed') is True
                    and replacement and current.get(replacement + suffix)
                    and withdrawal.get('reason', '').strip()
                    and valid_retirement_evidence(withdrawal.get('evidence'))
                    and withdrawal.get('impact', '').strip()):
                continue
            destination = policy.get('moves', {}).get(key)
            if not policy.get('reason', '').strip() or not destination or destination == source or not _current_covers(entry['kind'], entry['value'], current.get(destination + suffix, set())):
                missing.append(entry)
        if missing:
            unresolved.append({**change, 'removed': missing, 'removed_count': len(missing)})
    return unresolved

# Check the output rules, including inheritance via a broader suffix. These examples
# intentionally do not come from the input selectors they are meant to test.
REQUIRED = {
    'Google': 'accounts.google.com www.google.com.hk',
    'Google Search': 'www.google.com www.google.com.hk',
    '115': 'uplb.115.com up-file.115.com fhnfile.oss-cn-shenzhen.aliyuncs.com',
    'AliExpress': 'aliexpress.com aliexpress-media.com',
    'Lazada': 'lazada.com',
    'Talkatone': 'talkatone.com tktn.at tktn.be', 'VoIP': 'talkatone.com tktn.at tktn.be',
    'Cohere': 'api.cohere.com', 'IP Check': 'ip-api.com',
    'Alibaba AI Intl': 'qwen.ai dashscope-intl.aliyuncs.com',
    'Tencent Hunyuan': 'hunyuan.ap-beijing.tencentcloudapi.com hunyuan.ap-singapore.tencentcloudapi.com hunyuan.tencentcloudapi.com',
    'ByteDance AI': 'seed.bytedance.com ai.byteplus.com',
    'Baidu AI': 'ernie.baidu.com api.baiduqianfan.ai wenxin.baidu.com',
    'Kling AI': 'kling.ai p2-kling.klingai.com kechuangai.com',
    'AI Intl': ('api.z.ai chat.qwen.ai api.moonshot.ai api.minimax.io api.stepfun.ai api.baiduqianfan.ai '
                'api-singapore.klingai.com ark.ap-southeast.bytepluses.com hunyuan.ap-singapore.tencentcloudapi.com '
                'hunyuan.intl.tencentcloudapi.com hunyuan.ai.intl.tencentcloudapi.com character.ai '
                'hunyuan.tencent.com hunyuan.tencentcloudapi.com hunyuan.ap-guangzhou.tencentcloudapi.com '
                'seed.bytedance.com wenxin.baidu.com ernie.baidu.com ernie-blog.cdn.bcebos.com kechuangai.com kling-ai.com '
                'p2-kling.klingai.com api-beijing.klingai.com'),
    'Media Intl': 'tubi.tv music.youtube.com crunchyroll.com paramountplus.com peacocktv.com',
    'News-Intl': 'foxnews.com cbsnews.com nbcnews.com abcnews.com news.tvb.com news.ycombinator.com',
    'Games Intl': 'steamdb.info chess.com minecraftforge.net optifine.net',
    'Social Intl': 'web.threema.com web.threema.ch stun.threema.ch',
    'Crypto': 'coinbase.com etherscan.io', 'Finance': 'chime.com webull.com etoro.com robinhood.com',
    'Payments Intl': 'pay.google.com checkoutshopper-live.cdn.adyen.com apple-pay-gateway.apple.com',
    'Banks': 'nab.com.au www.bankofamerica.com www.bmo.com',
    'China-Native': 'wenxin.baidu.com zchat.z.ai hunyuan.tencent.com chat.deepseek.com bigmodel.cn kimi.com qianfan.baidubce.com api.stepfun.com hunyuan.ap-guangzhou.tencentcloudapi.com hunyuan.tencentcloudapi.com',
    'Foreign Direct': CN_PAY, 'Apple Pay': CN_PAY, 'Apple': CN_PAY,
}
FORBIDDEN = {
    'Tencent': 'qcloud.com myqcloud.com my-qcloud.com tencentcloudapi.com',
    'Tencent Cloud': 'qcloud.com myqcloud.com my-qcloud.com tencentcloudapi.com',
    'Baidu': 'bcebos.com baidubce.com',
    'Alibaba Cloud': 'aliyuncs.com',
    'Tailscale': 'log.tailscale.com machine.example.ts.net',
    'AccuWeather': 'advertising.accuweather.com',
    'Setapp': 'mtga.setapp.com',
    'Collabora': 'mautic.collaboraoffice.com',
    'Ebay': 'www.ebay.cn ebayadvertising.cn',
    'CERN': 'probe.cern',
    'Air China Intl': 'www.airchina.com.cn',
    'Trip.com': 'www.ctrip.com',
    'Anker Intl': 'www.anker.com.cn',
    'Espressif Global': 'www.espressif.com.cn',
    'Tmall HK': 'www.tmall.com',
    **dict.fromkeys(('Talkatone', 'VoIP'), 'cohere.com api.cohere.com ip-api.com agkn.com inmobi.com kochava.com mobilefuse.com'),
    'AI Intl': ('themeforest.net envato.com zchat.z.ai bigmodel.cn yuanbao.tencent.com www.kimi.com '
                'dashscope.aliyuncs.com minimaxi.com api.moonshot.cn qianfan.baidubce.com api.stepfun.com '
                'www.baidu.com www.tencent.com www.bytedance.com api.deepseek.com cvm.tencentcloudapi.com '
                'other.cdn.bcebos.com qcloud.com myqcloud.com my-qcloud.com tencentcloudapi.com '
                'bcebos.com baidubce.com aliyuncs.com'),
    'News-Intl': 'tubi.tv realestate.com.au housing.com harpercollins.com paramountplus.com peacocktv.com mytvsuper.com startupschool.org',
    'Media Intl': 'chess.com steamdb.info minecraftforge.net optifine.net abcnews.com dmm.com goodreads.com pixiv.net',
    'Payments Intl': CN_PAY + ' www.nab.com.au', 'Apple Pay Intl': CN_PAY, 'Mastercard': 'www.nab.com.au',
    'Crypto': 'wiseid.com wyndlabs.ai', 'Banks': 'chime.com',
    'Finance': 'api3.branch.io cdn.branch.io graphql.datocms.com sdk.fra-01.braze.eu',
    'China-Native': ('api.baiduqianfan.ai api.stepfun.ai kling.ai app.klingai.com api-singapore.klingai.com '
                    'aliexpress.com aliexpress-media.com lazada.com iq.com tiktok.com tiktokv.com '
                    'byteoversea.com didiglobal.com qcloud.com myqcloud.com my-qcloud.com '
                    'tencentcloudapi.com bcebos.com baidubce.com aliyuncs.com dashscope-intl.aliyuncs.com '
                    'dashscope-us.aliyuncs.com cn-hongkong.dashscope.aliyuncs.com '
                    'coding-intl.dashscope.aliyuncs.com'),
}


def verify_apple_pay(scopes, apple_cn):
    def networks(name):
        return {ip_network(value) for kind, value in scopes[name] if kind == 'ip'}
    china = {ip_network(value) for value in apple_cn}
    full = networks('Apple Pay')
    intl = networks('Apple Pay Intl')
    payments = networks('Payments Intl')
    if not china or not china <= full or not intl or intl != full - china or not intl <= payments:
        raise ValueError('Apple Pay international or mainland destinations are incomplete')
    if any(a.overlaps(b) for a in payments for b in china if a.version == b.version):
        raise ValueError('Mainland Apple Pay IP leaked into international payments')


def check_endpoint_scope(scope, target, kind, host, *, exact_only):
    if not _current_covers(kind, host, scope):
        raise ValueError(f'{target}: missing reviewed {kind} {host}')
    if exact_only and kind == 'exact' and _current_covers('suffix', host, scope):
        raise ValueError(f'{target}: reviewed host widened to a suffix: {host}')


def verify_services(scopes, rows, facts, apple_cn):
    from build import AI_SOURCES, MERGED_SOURCE_TO_OUTPUT, OUTPUT_NAME, verify_lifecycle_exceptions
    verify_lifecycle_exceptions(scopes)
    verify_lifecycle_exceptions(scopes, services=True)
    for row, _, endpoint in storage_facts(STORAGE):
        for target in (*STORAGE_TARGETS, *row['targets']):
            if ('suffix', endpoint) not in scopes[target]:
                raise ValueError(f'{target}: missing mainland storage suffix {endpoint}')
        if _current_covers('exact', endpoint, scopes['115']):
            raise ValueError(f'115 widened to shared storage: {endpoint}')
    for target in STORAGE_TARGETS:
        for host in STORAGE_ROOTS | STORAGE_EXCLUDED:
            if _current_covers('exact', host, scopes[target]):
                raise ValueError(f'{target}: unexpected shared or non-mainland storage {host}')
        for kind, host in scopes[target]:
            if kind == 'suffix' and under_domain_roots(host, STORAGE_ROOTS) and host not in MAINLAND_OSS_SUFFIXES:
                raise ValueError(f'{target}: unreviewed storage suffix {host}')
    for host in REVIEWED_DOMESTIC_CLOUD_HOSTS:
        for target in ('China-Native', 'China'):
            check_endpoint_scope(scopes[target], target, 'exact', host,
                                 exact_only=not under_domain_roots(host, MAINLAND_OSS_SUFFIXES))
    check_endpoint_scope(scopes['115'], '115', 'exact', 'fhnfile.oss-cn-shenzhen.aliyuncs.com', exact_only=True)
    verify_google_regions(scopes['Google'])
    for host, (_, names) in WITHDRAWN_SUFFIXES.items():
        for name in names:
            if ('suffix', host) in scopes[name]:
                raise ValueError(f'{name}: withdrawn suffix returned: {host}')
    for name in ('China-Native', 'China'):
        for host in REGIONAL_HOLDS:
            if _current_covers('suffix', host, scopes[name]):
                raise ValueError(f'{name}: unexpected regional suffix {host}')
    for group, required in ((REQUIRED, True), (FORBIDDEN, False)):
        for name, hosts in group.items():
            for host in hosts.split():
                if _current_covers('exact', host, scopes[name]) != required:
                    raise ValueError(f'{name}: unexpected match for {host}, expected {required}')
    for row in NORMAL_SERVICES:
        for name in row.get('targets', ()):
            # A product's exact tenant and its cloud provider's regional rule
            # have separate evidence. Only the named provider may inherit it.
            tenant = row['host']
            exact_only = not under_domain_roots(tenant, MAINLAND_OSS_SUFFIXES) or not covers_storage_tenant(name, tenant)
            check_endpoint_scope(scopes[name], name, 'exact', tenant, exact_only=exact_only)
    for item in ENDPOINTS:
        for raw in item['hosts']:
            host = raw.removeprefix('+.')
            kind = 'suffix' if host != raw else 'exact'
            if (item['scope'] in {'mainland', 'shared'} and item['name'] not in AI_SOURCES
                    and _current_covers('exact', host, scopes['AI Intl'])):
                raise ValueError(f'AI Intl includes a {item["scope"]} endpoint: {host}')
            for target in (item['name'], item['category'], *item.get('also_categories', [])):
                output = MERGED_SOURCE_TO_OUTPUT.get(target, target)
                if target != 'Standalone':
                    # Merged AI products and mainland sets can intentionally inherit a parent.
                    exact_only = item['scope'] in {'shared', 'service'} and item['name'] not in AI_SOURCES
                    check_endpoint_scope(scopes[OUTPUT_NAME.get(output, output)], target, kind, host,
                                         exact_only=exact_only)
    verify_apple_pay(scopes, apple_cn)
    report = {}
    for category in sorted(INTL_CATEGORIES | {'Finance'}):
        name = OUTPUT_NAME.get(category, category)
        group = scopes[name]
        members = sorted(r['name'] for r in rows if category in r['categories'] and r['name'] != name)
        details = set()
        for member in members:
            expected = scopes[member]
            # The partner help site is not a playback endpoint.
            if (member, category) == ('Netflix', 'Media Intl'):
                support = 'partnerhelp.netflixstudios.com'
                if _current_covers('exact', support, group):
                    raise ValueError('Netflix production support leaked into Media Intl')
                expected = expected - {('exact', support)}
            missing = [(k, v) for k, v in expected if not _current_covers(k, v, group)]
            if not expected or missing:
                raise ValueError(f'{name} does not cover {member}: {missing[:4]}')
            details.update(expected)
        origins = {}
        for kind, host, meta in facts[category]:
            origins.setdefault((kind, host), set()).add(meta.get('url') or meta['source'] + (f":{meta['line']}" if 'line' in meta else ''))
        extra = []
        for kind, host in sorted(group):
            if _current_covers(kind, host, details):
                continue
            source = origins.get((kind, host))
            if not source:
                raise ValueError(f'{name}: unexplained aggregate-only {kind} {host}')
            extra.append({'kind':kind, 'value':host, 'evidence':sorted(source)})
        report[name] = {'members':members, 'aggregate_only':extra}
    return report
