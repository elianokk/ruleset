"""Check what a client will actually match after merges, filters and region updates."""
from collections import Counter, defaultdict
from datetime import date
from ipaddress import collapse_addresses, ip_network
import json
import re
import subprocess
from urllib.parse import unquote

import brand_review
from block_sources import GEMINI_REQUIRED_HOSTS, NAMES
from build import ROOT, STATE, BuildError, ancestors, snapshot_domains, write_if_changed
from business_allow import load as business_allow
from catalog_audit import read_scopes
from dns_policy import DOT
from ip_rules import KAKAO_API_HOSTS
from additions import SHARED_CLOUD_ROOTS
from service_policy import ENDPOINTS, RETIRED, TENANT_ROOTS
from review import valid_evidence_url
from routing_quality import (DIRECT, MAIN, PAIRS, VERIFIED, encode, overlaps, owner_rule,
                             policies, risk, verified_use)

REPORT = STATE / 'quality-report.json'
PAGE = ROOT / 'docs/QUALITY.md'
UPSTREAM_REVIEW = STATE / 'registry/upstream-group-review.json'
NORMAL = set('''account.apple.com appleid.apple.com login.live.com login.microsoftonline.com
    accounts.google.com www.recaptcha.net challenges.cloudflare.com apple-pay-gateway.apple.com
    cn-apple-pay-gateway.apple.com push.apple.com api.push.apple.com swcdn.apple.com
    iosapps.itunes.apple.com update.microsoft.com ipcdn.apple.com tripcdn.cn dmcdn.net
    api.cohere.com dashscope-intl.aliyuncs.com'''.split())
# Host, subscription order, expected matches in that order (including fallbacks).
CASES = [
    ('qq.com', ['Media Intl', 'Social Intl', 'QQ', 'Tencent', 'China-Native', 'China'],
     ['QQ', 'Tencent', 'China-Native', 'China']),
    ('weixin.qq.com', ['WeChat', 'QQ', 'Tencent', 'China-Native', 'China'],
     ['WeChat', 'QQ', 'Tencent', 'China-Native', 'China']),
    ('api.weixin.qq.com', ['WeChat', 'Tencent', 'China-Native', 'China'],
     ['WeChat', 'Tencent', 'China-Native', 'China']),
    ('pay.weixin.qq.com', ['WeChat', 'Tencent', 'China-Native', 'China'],
     ['WeChat', 'Tencent', 'China-Native', 'China']),
    ('wetv.qq.com', ['WeTV', 'Media Intl', 'QQ', 'Tencent', 'China-Native', 'China'],
     ['WeTV', 'Media Intl', 'QQ', 'Tencent', 'China-Native', 'China']),
    ('weibo.com', ['Social Intl', 'Weibo', 'Sina', 'China-Native', 'China'],
     ['Weibo', 'Sina', 'China-Native', 'China']),
    ('qq.com.example.org', ['QQ', 'Tencent', 'Weibo', 'China-Native'], []),
    ('dashscope-intl.aliyuncs.com', ['AI Intl'], ['AI Intl']),
    ('iosapps.itunes.apple.com', ['Apple CN', 'App Store', 'Apple'], ['Apple CN', 'App Store', 'Apple']),
    ('api.push.apple.com', ['APNs', 'Apple'], ['APNs', 'Apple']),
    ('cn-apple-pay-gateway.apple.com', ['Payments Intl', 'Apple CN', 'Apple Pay'], ['Apple CN', 'Apple Pay']),
    ('apple-pay-gateway.apple.com', ['Apple CN', 'Payments Intl', 'Apple Pay'], ['Payments Intl', 'Apple Pay']),
    ('music.youtube.com', ['YouTube Music', 'YouTube', 'Google'], ['YouTube Music', 'YouTube', 'Google']),
    ('gitlab-assets.oss-cn-hongkong.aliyuncs.com', ['Gitlab'], ['Gitlab']),
    ('api.cohere.com', ['Talkatone', 'VoIP', 'Cohere', 'AI Intl'], ['Cohere', 'AI Intl']),
    ('duolingo.cn', ['China-Native', 'Duolingo CN', 'Foreign Direct', 'China'],
     ['Duolingo CN', 'Foreign Direct', 'China']),
    ('aliexpress.com', ['AliExpress', 'E-commerce'], ['AliExpress', 'E-commerce']),
    ('lazada.com', ['Lazada', 'E-commerce'], ['Lazada', 'E-commerce']),
]
for host in ('client.wns.windows.com', 'gateway.notify.windows.com'):
    CASES.append((host, ['Foreign Direct', 'Windows Push Notifications', 'Microsoft', 'China'],
                  ['Foreign Direct', 'Windows Push Notifications', 'Microsoft', 'China']))

for territory in ('hk', 'my', 'overseas', 'sg', 'th', 'tw', 'us'):
    for prefix in ('', 'probe.'):
        CASES.append((prefix + territory + '.weibo.com',
                      ['Social Intl', 'Weibo', 'Sina', 'China-Native', 'China'],
                      ['Social Intl', 'Weibo', 'Sina', 'China-Native', 'China']))


# Test the mainland endpoint and its global counterpart independently. A CN
# service may also belong to its global brand, but never to China-Native.
for service, hosts, brand in [
    ('PayPal CN', 'www.paypal.cn objects.paypal.cn www.paypal.com.cn', None),
    ('Visa CN', 'www.visa.cn', None), ('Mastercard CN', 'www.mastercard.cn', None),
    ('HSBC CN', 'www.hsbc.com.cn', None), ('Nike CN', 'www.nike.com.cn', None),
    ('Apple CN', 'apzones.com probe.apzones.com icloud.com.cn probe.icloud.com.cn', 'Apple'),
    ('Logitech CN', 'www.logitech.com.cn www.logitechg.com.cn', 'Logitech'),
    ('Razer CN', 'cn.razerzone.com', 'Razer'), ('BMW CN', 'www.bmw.com.cn', 'BMW'),
    ('Pearson CN', 'www.pearson.com.cn www.pearsonpte.com.cn', 'Pearson'),
    ('Acer CN', 'www.acer.com.cn', 'Acer'),
    ('Volvo CN', 'www.volvotrucks.com.cn', 'Volvo'),
    ('Bridgestone CN', 'www.bridgestone.com.cn', 'Bridgestone'),
    ('Duolingo CN', 'englishtest.duolingo.cn det-api.duolingo.cn englishtest-static.duolingo.cn '
                    'localization-duostrings.duolingo.cn', 'Duolingo'),
]:
    expected = [service, 'Foreign Direct', 'China'] + ([brand] if brand else [])
    for host in hosts.split():
        CASES.append((host, ['China-Native', *expected, *MAIN, 'iCloud'], expected))

for hosts, expected in [
    ('englishtest.duolingo.com det-api.duolingo.com localization-duostrings.duolingo.com', ['Duolingo']),
    ('api-m.paypal.com api-m.sandbox.paypal.com www.paypal.com checkout.paypal.com', ['PayPal', 'Payments Intl']),
    ('payments.braintree-api.com payments.sandbox.braintree-api.com', ['Braintree', 'PayPal', 'Payments Intl']),
    ('www.visa.com', ['Visa', 'Payments Intl']), ('www.mastercard.com', ['Mastercard', 'Payments Intl']),
    ('www.hsbc.com.hk', ['HSBC HK', 'HSBC', 'Banks', 'Finance']), ('www.hsbc.com', ['HSBC', 'Finance']),
    ('www.facebook.com connect.facebook.net graph.facebook.com', ['Facebook', 'Meta', 'Social Intl']),
    ('www.instagram.com static.cdninstagram.com', ['Instagram', 'Meta', 'Social Intl']),
    ('www.google.com', ['Google Search', 'Google']), ('support.apple.com', ['Apple']),
    ('www.amazon.com', ['Amazon']), ('accountguard.microsoft.com', ['Microsoft']),
    ('www.nike.com', ['Nike', 'E-commerce']),
    ('www.pearson.com www.pearsonvue.com www.pearsonpte.com mypte.pearsonpte.com', ['Pearson']),
    ('www.acer.com www.acer-group.com', ['Acer']),
    ('www.logitech.com www.logitechg.com support.logi.com', ['Logitech']),
    ('www.razer.com assets2.razerzone.com', ['Razer']), ('api.zotero.org', ['Zotero', 'Academic']),
    ('www.khanacademy.org kastatic.org kasandbox.org ka-cs-scratchpad-audio.s3.amazonaws.com', ['Khan Academy']),
    ('www.udemy.com udemycdn.com', ['Udemy']),
    ('quickbooks.com', ['Intuit']),
    ('docs.blender.org', ['Blender']), ('admin.zscaler.net', ['Zscaler']),
    ('www.mini.com www.miniusa.com www.mini.de www.mini.co.uk', ['MINI', 'BMW']), ('www.bmw.com', ['BMW']),
    ('www.volvogroup.com www.volvotrucks.com', ['Volvo']), ('www.bridgestone.com', ['Bridgestone']),
    ('vercel.com nextjs.org', ['Vercel']), ('www.zendesk.com status.zendesk.com', ['Zendesk']),
    ('www.kakaopaysec.com', ['Kakao', 'Finance']), ('www.kakaomobility.com', ['Kakao']),
    ('www.proseries.com', ['Intuit']), ('www.pearsonclinical.ca www.connectionsacademy.com', ['Pearson']),
    ('me.com api.apple-cloudkit.com probe.apple-livephotoskit.com probe.apple-dns.net '
     'probe.gc.apple.com probe.iwork.apple.com', ['iCloud', 'Apple']),
    ('docs.fly.io fly.io', ['FlyIO', 'Developer']),
    ('dashboard.heroku.com id.heroku.com', ['Heroku', 'Developer']),
    ('www.freecodecamp.org www.codecademy.com codeforces.com www.w3schools.com', ['Developer']),
    ('en.wikipedia.org zh.wikipedia.org commons.wikimedia.org en.wikinews.org', ['Wikimedia', 'Organizations']),
    ('learning.oreilly.com cdn.oreillystatic.com', ['OReilly', 'Developer']),
    ('www.udacity.com', ['Udacity', 'Developer']), ('brilliant.org', ['Brilliant']),
    ('www.windy.com tiles.windy.com', ['Windy']), ('openweathermap.org', ['OpenWeather']),
    ('www.techpowerup.com www.cnet.com', ['Tech Media']),
    ('www.twilio.com', ['Twilio', 'Communication']),
    ('js.hcaptcha.com newassets.hcaptcha.com', ['hCaptcha']),
    ('quickbooks.api.intuit.com turbotax.intuit.com mailchimp.com creditkarma.com', ['Intuit']),
    ('icloud.apple.com probe.icloud.apple.com', ['iCloud', 'Apple']),
    ('account.apple.com appleid.apple.com appleid.cdn-apple.com idmsa.apple.com gsa.apple.com',
     ['Apple Account', 'Apple']),
]:
    for host in hosts.split():
        CASES.append((host, [*DIRECT, 'China', *expected], expected))

CASES.append(('www.nab.com.au', ['Mastercard', 'Payments Intl', 'NAB AU', 'Banks'], ['NAB AU', 'Banks']))
for host, service in [('api.deepl.com', 'DeepL'), ('api-free.deepl.com', 'DeepL'),
                      ('www.linguee.com', 'Linguee'), ('www.ted.com', 'TED'), ('kodi.tv', 'Kodi'),
                      ('dl.iina.io', 'IINA'), ('watch.plex.tv', 'Plex')]:
    CASES.append((host, [*DIRECT, *MAIN, service], [service]))

CASES.append(('updates.cdn-apple.com', ['iCloud', 'Apple Account', 'Apple CDN CN', 'Apple CN', 'Apple'],
              ['Apple CDN CN', 'Apple CN', 'Apple']))
for host in ('appleid.cdn-apple.com', 'cdn-apple.com'):
    CASES.append((host, ['iCloud', 'Apple'], ['Apple']))
for subdomain in sorted(KAKAO_API_HOSTS):
    expected = ['KakaoTalk', 'Social Intl', 'Kakao'] if subdomain == 'talk-apps' else ['Kakao']
    CASES.append((subdomain + '.kakao.com', ['KakaoTalk', *MAIN, 'Kakao', 'China'], expected))
for host, category in [('auth.kakaobank.com', 'Banks'), ('www.kakaopay.com', 'Payments Intl'),
                       ('fe.kakaopaycdn.com', 'Payments Intl'), ('www.melon.com', 'Media Intl'),
                       ('webofficial.kakaogames.com', 'Games Intl'), ('www.kakaogamescorp.com', 'Games Intl')]:
    CASES.append((host, ['KakaoTalk', *MAIN, 'Kakao', 'China'], [category, 'Kakao']))

# Check both directions. A mainland rule is not a fallback for a global site.
for local, overseas, domestic_host in [
    ('airchina', 'Air China Intl', 'www.airchina.com.cn'), ('anker', 'Anker Intl', 'www.anker.com.cn'),
    ('espressif', 'Espressif Global', 'www.espressif.com.cn'), ('Ctrip', 'Trip.com', 'www.ctrip.com'),
    ('Tmall', 'Tmall HK', 'www.tmall.com'),
]:
    CASES.append((domestic_host, [overseas, local, *DIRECT, 'China'], [local, 'China-Native', 'China']))
    for item in ENDPOINTS:
        if item['name'] == overseas:
            CASES.extend((host, [local, *DIRECT, 'China', *MAIN, overseas], [overseas]) for host in item['hosts'])

for host, product in [('feedly.com', 'Feedly'), ('www.inoreader.com', 'Inoreader'), ('rsshub.app', 'RSSHub'),
                      ('www.musixmatch.com', 'Musixmatch'), ('easylist.to', 'EasyList'),
                      ('api.accuweather.com', 'AccuWeather'), ('login.tailscale.com', 'Tailscale'),
                      ('controlplane.tailscale.com', 'Tailscale'), ('home.cern', 'CERN')]:
    CASES.append((host, [*DIRECT, *MAIN, product], [product]))
CASES.append(('community.ebay.cn', [*DIRECT, 'China', 'Ebay', 'E-commerce'], ['Ebay', 'E-commerce']))

for host, expected in [
    ('www.msi.com', ['MSI']), ('www.newegg.com', ['Newegg', 'E-commerce']),
    ('opendata.cern.ch', ['CERN', 'Academic']), ('www.motorola.co.jp', ['Motorola']),
    ('www.ctrip.sg', ['Trip.com']), ('www.alibabacloud.com.sg', ['Alibaba Cloud Intl']),
    ('www.alibabacloud.com', ['Alibaba Cloud Intl']), ('docs.alipay.hk', ['Alipay HK']),
    ('app.tuta.com', ['Tuta']), ('group.softbank', ['SoftBank']), ('holdings.panasonic', ['Panasonic']),
]:
    CASES.append((host, [*DIRECT, 'China', *MAIN, *expected], expected))

for host in ('www.alibabacloud.com.sg', 'www.alibabacloud.com'):
    CASES.append((host, ['Alibaba', 'Alibaba Cloud', 'Alibaba Cloud Intl'], ['Alibaba Cloud Intl']))
CASES.append(('cn.alibabacloud.com', ['Alibaba Cloud Intl', 'Alibaba Cloud'], ['Alibaba Cloud']))

TENANTS = {
    **{'probe.' + root: [] for root in sorted(TENANT_ROOTS)},
    # ts.net is intentionally covered by the repository's LAN subscription;
    # it is a Tailscale tailnet namespace rather than an ordinary shared host.
    'probe.ts.net': ['LAN'],
    'ipgeo.vercel.app': ['IP Check'], 'dropbox.zendesk.com': ['Dropbox', 'Cloud Storage'],
    'hammerandchisel.ssl.zendesk.com': ['Discord', 'Communication', 'Social Intl'],
    'himalaya-exchange.zendesk.com': ['Guo', 'News-Intl'], 'onekey.zendesk.com': ['OneKey', 'Crypto'],
    'pod-15-sunco-ws.zendesk.com': ['RedotPay', 'Payments Intl'],
    'redotpay.zendesk.com': ['RedotPay', 'Payments Intl'], 'supercell.zendesk.com': ['Supercell', 'Games Intl'],
    'yonder-insurance.zendesk.com': ['Yonder', 'Payments Intl'],
}
BLOCKED_CHILDREN = {
    'metrics.icloud.com': ('iCloud', 'Ads', 'Trackers'),
    'analytics.facebook.com': ('Facebook', 'Ads', 'Analytics'),
    'pixel.facebook.com': ('Facebook', 'Ads', 'Trackers'),
    'pixel.facebook.net': ('Facebook', 'Privacy', 'Trackers'),
    'mcs-va.tiktokv.com': ('TikTok', 'Ads', 'Trackers'),
    'ad-instantpage-sg.tiktokv.com.edgekey.net': ('TikTok', 'Privacy', 'Trackers'),
    'mon-boot.tiktokv.com.edgekey.net': ('TikTok', 'Privacy', 'Trackers'),
    'ad.tiktokv.us': ('TikTok', 'Privacy', 'Trackers'),
    'analytics-ipv6.tiktokw.us': ('TikTok', 'Privacy', 'Analytics'),
}
NORMAL.update(host for host, _, _ in CASES if not host.startswith('probe.'))
NORMAL.update(VERIFIED)
NORMAL.update(TENANTS)
NORMAL.update(host.split('.', 1)[1] for host in BLOCKED_CHILDREN)


def check_payment_and_social(scopes):
    if owner_rule(scopes['Banks'], 'www.sc.com'):
        raise BuildError('Banks captured shared mainland and global host www.sc.com')
    for name in ('Braintree', 'PayPal', 'Payments Intl'):
        actual = {(kind, value) for kind, value in scopes[name]
                  if value == 'braintree-api.com' or value.endswith('.braintree-api.com')}
        if actual != {('exact', 'payments.braintree-api.com'), ('exact', 'payments.sandbox.braintree-api.com')}:
            raise BuildError(f'{name}: review Braintree API scope: {sorted(actual)}')
        for host in ('other.braintree-api.com', 'probe.payments.braintree-api.com'):
            if owner_rule(scopes[name], host):
                raise BuildError(f'{name} unexpectedly matches {host}')
    for host, expected, excluded in [
        ('paypalbeacon.com', ['Privacy', 'Telemetry'], ['PayPal', 'Payments Intl', 'PayPal CN']),
        ('facebookads.com', ['Ads'], ['Facebook', 'Meta', 'Social Intl']),
        ('graph.instagram.com', ['Business Allow', 'Instagram', 'Meta', 'Social Intl'], ['Ads']),
    ]:
        hits = matches(scopes, expected + excluded, host)
        if hits != expected:
            raise BuildError(f'{host} expected {expected}, matched {hits}')


def check_scope_boundaries(scopes):
    """Reject overseas products and shared cloud parents in China-Native.

    China is intentionally the union of China-Native and Foreign Direct, so
    overseas roots that are explicitly present in Foreign Direct are valid in
    that aggregate.
    """
    shared_cloud = tuple(sorted(SHARED_CLOUD_ROOTS))
    forbidden = {
        'China-Native': ('aliexpress.com', 'aliexpress-media.com', 'lazada.com', 'iq.com', 'in.th',
                         'tiktok.com', 'tiktokv.com', 'byteoversea.com', 'didiglobal.com',
                         'qcloud.com', 'myqcloud.com', 'my-qcloud.com', 'tencentcloudapi.com',
                         'bcebos.com', 'baidubce.com', 'aliyuncs.com', *shared_cloud),
        # China deliberately includes Foreign Direct. Do not reject an
        # overseas root merely because it is absent from China-Native.
        # Shared cloud parents remain forbidden when they are broad enough to
        # represent unrelated tenants. Reviewed child hosts are allowed.
        'China': (*shared_cloud, 'in.th'),
        'Tencent': ('qcloud.com', 'myqcloud.com', 'my-qcloud.com', 'tencentcloudapi.com'),
        'Tencent Cloud': ('qcloud.com', 'myqcloud.com', 'my-qcloud.com', 'tencentcloudapi.com'),
        'Baidu': ('bcebos.com', 'baidubce.com'),
        'Alibaba Cloud': ('aliyuncs.com',),
        'JD': shared_cloud,
        'AI Intl': ('qcloud.com', 'myqcloud.com', 'my-qcloud.com', 'tencentcloudapi.com',
                    'bcebos.com', 'baidubce.com', 'aliyuncs.com'),
    }
    for name, hosts in forbidden.items():
        for host in hosts:
            if owner_rule(scopes[name], host):
                raise BuildError(f'{name} unexpectedly matches excluded scope {host}')


def check_shared(scopes):
    # .softbank is an upstream brand TLD. Allow it only in the explicitly
    # named SoftBank Finance output; every other subscription still rejects
    # unreviewed top-level or shared suffixes.
    reviewed_top_level = {('SoftBank Finance', 'softbank'), ('Finance', 'softbank')}
    for name, scope in scopes.items():
        if name == 'LAN':
            continue
        for root in (*TENANT_ROOTS, 'zendesk.com', 'intuit', 'vercel.com', 'zscaler.net',
                     'cern', 'panasonic', 'softbank'):
            if ('suffix', root) in scope and (name, root) not in reviewed_top_level:
                raise BuildError(f'{name}: unreviewed shared or top-level suffix {root}')
    for name, hosts in {'PayPal CN': ['www.paypal.cn', 'objects.paypal.cn'], 'Nike CN': ['www.nike.com.cn'],
                        'Pearson CN': ['www.pearsonpte.com.cn'], 'KakaoTalk': ['talk-apps.kakao.com'],
                        'Apple Account': ['appleid.apple.com', 'appleid.cdn-apple.com', 'account.apple.com',
                                          'idmsa.apple.com', 'gsa.apple.com']}.items():
        for host in hosts:
            if ('exact', host) not in scopes[name] or owner_rule(scopes[name], 'probe.' + host):
                raise BuildError(f'{name} must match only this exact host: {host}')
    for host, expected in TENANTS.items():
        hits = matches(scopes, scopes, host)
        if set(hits) != set(expected):
            raise BuildError(f'{host} expected {expected}, matched {hits}')


def check_blocked_children(scopes, order):
    for host, (product, first, detail) in BLOCKED_CHILDREN.items():
        parent = host.split('.', 1)[1]
        hits = matches(scopes, order, host)
        if (not hits or hits[0] != first or not owner_rule(scopes[product], parent)
                or not owner_rule(scopes[product], host)
                or any(not owner_rule(scopes[name], host) for name in {first, detail, 'Privacy'})):
            raise BuildError(f'{host} must match {first} before {product}, keep {detail} and {parent}: {hits}')


def qx_subscriptions(lines):
    """Read the generated example, including opt-in subscriptions and explicit switches."""
    for line in lines:
        url, *options = (part.strip() for part in line.split(','))
        optional = url.startswith('# ')
        url = url.removeprefix('# ').strip()
        if not url.startswith('https://'):
            continue
        filename = unquote(url.rsplit('/', 1)[-1])
        if not filename.endswith('.list'):
            raise BuildError(f'Invalid Quantumult X subscription: {filename}')
        fields = [tuple(part.strip() for part in opt.split('=', 1)) for opt in options if '=' in opt]
        switches = [value.lower() for key, value in fields if key.lower() == 'enabled']
        enabled = not optional and switches in ([], ['true'])
        actions = [value for key, value in fields if key.lower() == 'force-policy']
        yield filename.removesuffix('.list'), optional, enabled, actions


def example_order(text):
    result = []
    for name, _, enabled, actions in qx_subscriptions(text.splitlines()):
        if not enabled:
            continue
        if name in result:
            raise BuildError(f'Invalid Quantumult X subscription: {name}.list')
        expected = 'proxy' if name in MAIN else 'reject' if name in NAMES else 'direct'
        if actions != [expected]:
            raise BuildError(f'Quantumult X example: {name} must use {expected}, found {actions}')
        result.append(name)
    required = {*MAIN, 'Foreign Direct', 'China', 'DNS CN', 'APNs', 'Ads', 'pcdn', 'Privacy', 'HTTPDNS', 'Hijacking'}
    if set(result) != required:
        raise BuildError(f'Quantumult X example changed active subscriptions: {sorted(required ^ set(result))}')
    return result


def matches(scopes, order, host):
    return [name for name in order if owner_rule(scopes[name], host)]


def check_blocker_overlap(scopes):
    """Ordinary subscriptions cannot bypass Ads, PCDN or Privacy."""
    from blocking import filtered_path
    from pcdn import load, route_overlaps

    for blocker_name in ('Ads', 'pcdn', 'Privacy'):
        rules = load(filtered_path(blocker_name))
        for name, scope in scopes.items():
            if name in {*NAMES, 'Business Allow'}:
                continue
            for kind, value in scope:
                if (kind in {'exact', 'suffix'} and
                        route_overlaps(rules, kind, value)):
                    raise BuildError(
                        f'{name} exposes {blocker_name} match: {kind},{value}'
                    )


def reviewed_routes(scopes, order, approved):
    checked = []
    for a, b, x, y in overlaps(scopes):
        key = a, b, encode(x), encode(y)
        if key not in approved:
            raise BuildError(f'Unreviewed published overlap: {key}. Check overlap-policy.json')
        first, _ = approved[key]
        host = max(x[1], y[1], key=len)
        probes = [host]
        if x[0] == y[0] == 'suffix':
            probes.append('probe.' + host)
        for probe in probes:
            hits = matches(scopes, order, probe)
            expected = 'China' if first == 'China-Native' else first
            if not hits or hits[0] != expected:
                raise BuildError(f'Quantumult X example: {probe} expected {expected}, matched {hits}')
        checked.append({'left': a, 'right': b, 'rules': list(key[2:]), 'first': first})
    return checked


def check_protection(scopes, base, order, reviewed=frozenset()):
    from geosite import code_for
    check_blocker_overlap(scopes)
    from business_allow import verified_service_hosts
    protected = NORMAL | DOT | reviewed | GEMINI_REQUIRED_HOSTS | verified_service_hosts()
    protected.update(v for k, v in scopes['DNS CN'] if k == 'exact')
    for name in NAMES:
        patterns = [re.compile(v) for k, v in base[code_for(name)] if k == 1]
        keywords = [v for k, v in base[code_for(name)] if k == 0]
        for host in sorted(protected):
            if (owner_rule(scopes[name], host) or any(key in host for key in keywords)
                    or any(p.search(host) for p in patterns)):
                raise BuildError(f'{name} would block normal traffic: {host}')
    for host in sorted(GEMINI_REQUIRED_HOSTS):
        for name in ('Google AI', 'Google', 'AI Intl'):
            if not owner_rule(scopes[name], host):
                raise BuildError(f'{name} is missing Gemini firewall host: {host}')
    business, _ = business_allow()
    for domain in sorted(business):
        for host in (domain, 'probe.' + domain, 'deep.probe.' + domain):
            if matches(scopes, NAMES, host) or not owner_rule(scopes['Business Allow'], host):
                raise BuildError(f'Business host must work without optional routing: {host}')
    for host, sequence, expected in CASES:
        hits = matches(scopes, sequence, host)
        if hits != expected:
            raise BuildError(f'{host} expected {expected}, matched {hits}')
    check_shared(scopes)
    check_scope_boundaries(scopes)
    check_payment_and_social(scopes)
    for host, (_, names) in RETIRED.items():
        for name in names:
            if owner_rule(scopes[name], host):
                raise BuildError(f'Retired service returned to {name}: {host}')
    check_blocked_children(scopes, order)
    return {'business_suffixes': len(business), 'normal_hosts': sorted(protected),
            'gemini_required_hosts': sorted(GEMINI_REQUIRED_HOSTS),
            'blocked_children': BLOCKED_CHILDREN, 'shared_tenants': TENANTS,
            'blockers': list(NAMES), 'cases': CASES}


def ip_intersections(networks):
    # Collapse within a subscription only. The intersection of two CIDRs is the smaller one.
    events = []
    for name, values in networks.items():
        for version in (4, 6):
            for net in collapse_addresses(n for n in values if n.version == version):
                events.append((version, int(net.network_address), name, net))
    active = {}
    found = defaultdict(list)
    for version, start, name, net in sorted(events):
        active = {key: other for key, other in active.items()
                  if other.version == version and int(other.broadcast_address) >= start}
        for key, other in active.items():
            found[tuple(sorted((key, name)))].append(max(net, other, key=lambda n: n.prefixlen))
        active[name] = net
    return found


def generated_ip_inheritance(build):
    """Return IP overlaps created by the build's own aggregation graph.

    The build intentionally copies service destinations into product, brand,
    functional, and regional aggregate subscriptions. Those edges are
    structural provenance, so they must not require a new hand-written overlap
    row every time a reviewed brand gains an official address.
    """
    from additions import DOMESTIC_BRAND_MEMBERS
    from build import (AI_SOURCES, BUSINESS_CATALOG, FUNCTIONAL_CATEGORIES,
                       INTL_CATEGORIES, OUTPUT_NAME)

    rows = {row['name']: row for row in build.get('rules', [])}
    names = set(rows)
    output = lambda name: OUTPUT_NAME.get(name, name)
    groups = {output(name) for name in INTL_CATEGORIES} | {
        output(name) for name in FUNCTIONAL_CATEGORIES if output(name) in names}
    direct = {'China-Native', 'Foreign Direct'} & names
    parents = {}

    def add(child, parent):
        child, parent = output(child), output(parent)
        if child in names and parent in names and child != parent:
            parents.setdefault(child, set()).add(parent)

    if 'China' in names:
        for child in direct:
            add(child, 'China')

    # Keep this in step with attach_platform_cidrs(): service rows inherit to
    # their declared category, except brand bundles, which are handled by the
    # explicit brand membership graph below.
    for row in rows.values():
        child = row['name']
        raw_name = row.get('canonical_name') or child
        categories = set(row.get('categories', ()))
        if child in groups | direct | {'China'} or 'Brand Bundles' in categories:
            continue
        if raw_name in AI_SOURCES:
            categories.add('AI Intl')
        for category in categories & (groups | direct):
            add(child, category)

    for brand in BUSINESS_CATALOG['brands']:
        parent = brand['name']
        members = set(brand.get('members', ()))
        members.update(product['name'] for product in BUSINESS_CATALOG['products']
                       if product.get('brand') == parent)
        members.update(brand.get('regional_members', ()))
        if output(parent + ' CN') in names:
            members.add(parent + ' CN')
        for member in members:
            add(member, parent)

    for parent, members in DOMESTIC_BRAND_MEMBERS.items():
        for member in members:
            add(member, parent)

    # Add transitive edges so a service copied into a brand and then into a
    # regional aggregate remains recognized as the same inherited destination.
    changed = True
    while changed:
        changed = False
        for child, direct_parents in list(parents.items()):
            expanded = set(direct_parents)
            for parent in direct_parents:
                expanded.update(parents.get(parent, ()))
            if not expanded <= direct_parents:
                parents[child].update(expanded)
                changed = True

    return {(child, parent): child for child, direct_parents in parents.items()
            for parent in direct_parents}


def ip_reviews(networks, pairs, rules, inherited=None):
    # Compare the actual intersection with its service inventory. Adjacent /32s
    # may already have been merged by the client. Collapse the source too.
    approved = {}

    def register(rule):
        if (not isinstance(rule, dict) or not isinstance(rule.get('reason'), str) or not rule['reason'].strip()
                or rule.get('scope') not in ('region', 'shared', 'product', 'inherited')):
            raise BuildError('Invalid IP review')
        bounds = [net for owner in rule['within'] for net in networks.get(owner, [])]
        allowed = {v: set(collapse_addresses(n for n in bounds if n.version == v)) for v in (4, 6)}
        for a, b in rule['pairs']:
            key = tuple(sorted((a, b)))
            if key in approved or a == b:
                raise BuildError(f'Duplicate IP review: {key}')
            approved[key] = rule
            for net in pairs.get(key, []):
                allowed_set = allowed[net.version]
                if net not in allowed_set and not any(net.subnet_of(limit) for limit in allowed_set):
                    raise BuildError(f'IP overlap beyond reviewed service: {a} / {b} at {net}')

    for rule in rules:
        register(rule)
    for (child, parent), narrower in sorted((inherited or {}).items()):
        key = tuple(sorted((child, parent)))
        if key in approved:
            continue
        register({
            'scope': 'inherited',
            'reason': (f'构建器将 {child} 的已审核服务地址继承到 {parent}；'
                       '品牌、产品、地区和总规则的同时命中属于生成关系。'),
            'within': [narrower],
            'pairs': [list(key)],
        })

    missing = pairs.keys() - approved.keys()
    if missing:
        raise BuildError(f'Unreviewed IP overlap: {sorted(missing)}')
    return approved


def ip_report(scopes, build=None):
    # Unit callers may pass a small scope fixture without a build manifest.
    # The publication gate always supplies the current manifest so generated
    # aggregation edges are checked there.
    build = build or {'rules': []}
    networks = {name: [ip_network(v) for k, v in scope if k == 'ip'] for name, scope in scopes.items()}
    counts = {n: [sum(net.version == v for net in nets) for v in (4, 6)]
              for n, nets in sorted(networks.items()) if nets}
    if 'Kakao' in networks:
        parent = set(networks['Kakao'])
        talk = set(networks['KakaoTalk'])
        if (not talk or not talk < parent or any(n.version != 4 or n.prefixlen != 32 for n in parent)
                or not talk <= set(networks['Social Intl'])):
            raise BuildError('Invalid KakaoTalk destination coverage')
    inherited = generated_ip_inheritance(build)
    pairs = []
    shared_ranges = ip_intersections(networks)
    for (left, right), shared in sorted(shared_ranges.items()):
        if 'Kakao' in (left, right):
            other = right if left == 'Kakao' else left
            if other not in {'KakaoTalk', 'Social Intl'} or any(
                    any(ip.overlaps(net) for net in shared) for ip in parent - talk):
                raise BuildError(f'Unreviewed Kakao IP overlap with {other}: {shared[0]}')
        key = tuple(sorted((left, right)))
        if ((left, right) in PAIRS or (right, left) in PAIRS or
                (left == 'DNS CN' and right in {'DNS Intl', 'DoH', 'DoT'})) and key not in inherited:
            raise BuildError(f'Review IP overlap before publishing {left} / {right}: {shared[0]}')
        pairs.append({'left': left, 'right': right, 'ipv4': sum(n.version == 4 for n in shared),
                      'ipv6': sum(n.version == 6 for n in shared), 'example': str(shared[0])})
    rules = json.loads((STATE / 'registry/ip-overlap-policy.json').read_bytes())
    approved = ip_reviews(networks, shared_ranges, rules, inherited)
    for pair in pairs:
        row = approved[pair['left'], pair['right']]
        pair.update(scope=row['scope'], reason=row['reason'], within=row['within'])
    return {'sets_checked': len(networks), 'counts': counts, 'intersections': pairs,
            'generated_inheritance': [
                {'child': child, 'parent': parent}
                for child, parent in sorted(inherited)
            ],
            'unused_reviews': sorted(approved.keys() - shared_ranges.keys())}


def coverage_status(covered, total):
    if not total:
        return 'empty'
    return 'full' if covered == total else 'partial' if covered else 'none'


GAP_LABELS = {
    'pattern': '关键词或正则，需单独比较', 'managed': 'fastoo 快照，跳过归属复核', 'retired': '已停用',
    'business': '业务放行名单', 'blocked': '拦截规则已覆盖', 'regional': '直连规则已覆盖',
    'other': '其他业务订阅已覆盖', 'narrower': '同名订阅只收录部分主机',
    'tenant': '共享托管平台', 'shared_region': '不同地区共用入口', 'excluded': '品牌审核已排除',
    'deferred': '品牌审核暂缓收录', 'limited_elsewhere': '其他订阅只收录部分主机',
    'open': '其余待核实记录',
}


def gap_reason(name, pair, *, managed, base, routes, blockers, narrower, reviews, limited):
    from geosite import code_for, covered
    kind, host = pair
    if kind < 2:
        return 'pattern'
    if host in managed:
        return 'managed'
    if kind == 2 and host in RETIRED and any(code_for(n) == name for n in RETIRED[host][1]):
        return 'retired'
    if covered(pair, base.get('BUSINESS-ALLOW', ())):
        return 'business'
    if covered(pair, blockers):
        return 'blocked'
    if any(covered(pair, base.get(code, ())) for code in ('CHINA-NATIVE', 'FOREIGN-DIRECT', 'CHINA')):
        return 'regional'
    if covered(pair, routes):
        return 'other'
    if kind == 2 and host in narrower:
        return 'narrower'
    if kind == 2 and host in TENANT_ROOTS:
        return 'tenant'
    if kind == 2 and host in {'sc.com', 'ooklaserver.net'}:
        return 'shared_region'
    if (name, kind, host) in reviews:
        return reviews[name, kind, host]
    if kind == 2 and host in limited:
        return 'limited_elsewhere'
    return 'open'


def classify_upstream(base, upstream, unmapped, *, managed=frozenset(), reviews=None):
    from geosite import covered, code_for
    excluded = {code_for(n) for n in (*NAMES, 'Business Allow')}
    routes = set().union(*(rows for group, rows in base.items() if group not in excluded))
    blockers = set().union(*(base.get(code_for(n), {}) for n in NAMES))
    union = routes | blockers | set(base.get('BUSINESS-ALLOW', {}))

    # A blocked pixel alone must not count as coverage of the service.
    def roots(records):
        return {root for kind, host in records if kind in (2, 3) for root in (host, *ancestors(host))}

    limited_routes = roots(routes)
    limited = limited_routes | roots(blockers) | roots(base.get('BUSINESS-ALLOW', ()))
    groups = {}
    for name in unmapped:
        total = len(upstream[name])
        count = sum(covered(pair, union) for pair in upstream[name])
        status = coverage_status(count, total)
        if status == 'none':
            suffixes = {h for k, h in upstream[name] if k == 2}
            if suffixes & limited_routes:
                status = 'narrower'
            elif suffixes & limited:
                status = 'policy_only'
        routed = sum(covered(pair, routes) for pair in upstream[name])
        blocked_only = sum(covered(pair, blockers) and not covered(pair, routes) for pair in upstream[name])
        groups[name] = {'status': status, 'covered': count, 'total': total,
                        'routed': routed, 'blocker_only': blocked_only}
    # The name alone can hide a new subscription containing only selected hosts.
    same_name, gaps = {}, {}
    counts = Counter()
    decisions = {(code_for(group), 2 if kind == 'domain' else 3, host): row['decision']
                 for (brand, source, kind, host, _), (row, _) in (reviews or {}).items()
                 if row['decision'] in ('deferred', 'excluded') and kind in ('domain', 'full')
                 for group in (brand, source)}
    for name in sorted(base.keys() & upstream.keys()):
        total = len(upstream[name])
        missing = sorted(pair for pair in upstream[name] if not covered(pair, base[name]))
        count = total - len(missing)
        status = coverage_status(count, total)
        if missing:
            suffixes = {host for kind, host in missing if kind == 2}
            narrower = {root for kind, host in base[name] if kind in (2, 3)
                        for root in (host, *ancestors(host)) if root in suffixes}
            if status == 'none' and narrower:
                status = 'narrower'
            detail = defaultdict(list)
            for pair in missing:
                reason = gap_reason(name, pair, managed=managed, base=base, routes=routes,
                                    blockers=blockers, narrower=narrower, reviews=decisions, limited=limited)
                counts[reason] += 1
                if reason != 'managed':
                    kind, value = pair
                    detail[reason].append(('keyword', 'regexp', 'suffix', 'exact')[kind] + ':' + value)
            gaps[name] = dict(detail)
        same_name[name] = {'status': status, 'covered': count, 'total': total}
    # Rank the still-open records only. A partially matched suffix is not a missing service.
    pending = sorted(((name, len(detail['open'])) for name, detail in gaps.items() if detail.get('open')),
                     key=lambda item: (-item[1], item[0]))
    return {'priority_groups': dict(pending),
            'counts': dict(Counter(row['status'] for row in groups.values())), 'groups': groups,
            'gap_counts': dict(counts), 'gaps': gaps,
            'same_name': same_name, 'same_name_counts': dict(Counter(r['status'] for r in same_name.values())),
            'blocker_only': sum(row['blocker_only'] for row in groups.values())}


POLICY_GROUP_PREFIXES = (
    'CATEGORY-ADS', 'CATEGORY-TELEMETRY', 'CATEGORY-PORN', 'CATEGORY-PT',
    'CATEGORY-PUBLIC-TRACKER', 'CATEGORY-CONSENT-MANAGEMENT',
    'CATEGORY-PROXY', 'CATEGORY-VPNSERVICES', 'CATEGORY-ANTICENSORSHIP',
)
POLICY_SOURCE_FILES = (
    'category-consent-management', 'category-ip-geo-detect',
    'category-porn', 'category-proxy-tunnels', 'category-pt',
    'category-public-tracker', 'category-urlshortner',
    'category-vpnservices',
)
POLICY_SOURCE_TAG_OVERRIDES = {
    # Public torrent/archive sites are content or tracker policy sources, not
    # ordinary brand routes.
    '1337x', 'annas-archive', 'avaxhome', 'btdig', 'decryptipastore',
    'demonoid', 'flibusta', 'libgen', 'nyaa', 'piratebay', 'rarbg',
    'trackernetwork',
    # Special-use DNS, connectivity probes, TLD containers and proxy tools do
    # not establish a standalone ordinary brand subscription.
    'connectivity-check', 'dsn-host', 'lantern',
    'private', 'remnawave', 'softether', 'test', 'tld-!cn', 'tld-cn',
    'tld-opennic', 'tor', 'v2ray', 'vpngate',
    # Frozen or clearly adult-content labels stay outside ordinary brand
    # routing even when the upstream source is not included by category-porn.
    'adobe-activation', 'digitalplayground', 'illusion',
    'jiyukobo', 'lavteam', 'mydirtyhobby', 'nutaku', 'pornhub', 'pubmatic',
    'redtube', 'sharethis', 'tube8', 'youporn', 'xdty',
    # Betting, unofficial streaming/content mirrors and public utility
    # instances remain policy or source-scope items until a dedicated route is
    # explicitly approved.
    'betboom', 'fonbet', 'fzdm', 'hdrezka', 'kinopub', 'kodik',
    'ligastavok', 'pingpe', 'pingsx', 'reurl', 'rsshub-3rd', 'sb',
    'scenesource', 'vokino',
}
SHARED_SOURCE_TAGS = {
    'alibabacloud', 'aliyun', 'aws', 'azure', 'cloudflare', 'cloudflare-ipfs',
    'digitalocean', 'fastly', 'hetzner', 'huawei-cloud', 'huaweicloud',
    'qcloud', 'vercel', 'vultr',
}


def policy_source_tags():
    """Return source tags explicitly included by policy/category groups.

    The upstream data files use include: edges. A child group inherited from
    an Ads, Porn, PT, proxy or telemetry category is a policy-scope audit item;
    it is not evidence that a new ordinary brand subscription is needed.
    """
    root = STATE / 'cache/v2fly/data'
    seen, queued = set(POLICY_SOURCE_FILES), list(POLICY_SOURCE_FILES)
    while queued:
        path = root / queued.pop()
        if not path.is_file():
            continue
        for line in path.read_text('utf-8-sig').splitlines():
            line = line.strip()
            if not line.startswith('include:'):
                continue
            fields = line.removeprefix('include:').partition('#')[0].split()
            if not fields or fields[0].startswith('@'):
                continue
            child = fields[0]
            if child in seen:
                continue
            seen.add(child)
            # A brand included for @ads or @telemetry does not make all its
            # children policy-only. Follow nested categories only.
            if child.startswith('category-'):
                queued.append(child)
    return seen | POLICY_SOURCE_TAG_OVERRIDES


def _catalog_evidence(source_tags):
    catalog = json.loads((STATE / 'registry/business-catalog.json').read_bytes())
    evidence = defaultdict(set)
    names = defaultdict(set)

    def add_urls(tag, urls):
        if tag not in source_tags:
            return
        if not isinstance(urls, list) or not all(map(valid_evidence_url, urls)):
            raise BuildError(f'Invalid upstream evidence for {tag}')
        evidence[tag].update(urls)

    for brand in catalog.get('brands', []):
        tag = brand.get('source_tag')
        if not tag:
            continue
        names[tag].add(brand.get('name', tag))
        add_urls(tag, brand.get('evidence', []))
        add_urls(tag, [host['evidence_url'] for host in brand.get('hosts', []) if host.get('evidence_url')])
    for product in catalog.get('products', []):
        for tag in product.get('tags', []):
            names[tag].add(product.get('name', tag))
            add_urls(tag, product.get('evidence', []))
            if product.get('evidence_url'):
                add_urls(tag, [product['evidence_url']])
    # Keep upstream-label evidence separate from the business catalog. A source
    # group can be officially identifiable even when it is intentionally held
    # out of ordinary subscriptions because its scope is shared or unresolved.
    upstream_path = STATE / 'registry/upstream-evidence.json'
    if upstream_path.exists():
        upstream = json.loads(upstream_path.read_bytes())
        for tag, record in upstream.items():
            add_urls(tag, record.get('urls', []) if isinstance(record, dict) else record)
    return {tag: sorted(urls) for tag, urls in evidence.items()}, {tag: sorted(values) for tag, values in names.items()}


def _index_dispositions(source_dispositions, commit):
    dispositions = {}
    for index, row in enumerate(source_dispositions, 1):
        if not isinstance(row, dict) or any(
                not isinstance(row.get(key), str) or not row[key].strip() for key in ('source_tag', 'disposition')):
            raise BuildError(f'Invalid upstream disposition at row {index}: expected source_tag and disposition')
        tag = row['source_tag']
        if not row.get('source_commit') or row['source_commit'] != commit:
            raise BuildError(f'Upstream review for {tag} does not match the pinned V2Fly commit')
        if tag in dispositions:
            raise BuildError(f'Duplicate upstream disposition for {tag}')
        dispositions[tag] = row
    return dispositions


def _checked_coverage(name, row, total, *, same_name):
    if not isinstance(row, dict):
        raise BuildError(f'Invalid upstream coverage for {name}')
    covered, reported = row.get('covered'), row.get('total')
    if (type(reported) is not int or reported != total
            or type(covered) is not int or not 0 <= covered <= total):
        raise BuildError(f'Invalid upstream coverage for {name}')
    expected = coverage_status(covered, total)
    label = row.get('status')
    # A narrower child or blocker-only match never covers the entire suffix.
    if expected == 'none' and (label == 'narrower' or (not same_name and label == 'policy_only')):
        return row
    if label != expected:
        raise BuildError(f'Invalid upstream coverage for {name}')
    return row


def _alias_coverage(name, local_name, comparison, total, direct):
    missing = comparison.get('upstream_only')
    reported = comparison.get('upstream_records')
    if (type(reported) is not int or reported != total
            or type(missing) is not int or not 0 <= missing <= total
            or (direct is not None and direct['covered'] != total - missing)):
        raise BuildError(f'Invalid GeoSite comparison for {local_name} and {name}')
    if direct is not None:
        return direct
    count = total - missing
    return {'status': coverage_status(count, total), 'covered': count, 'total': total}


def _coverage_index(upstream, quality, comparisons):
    coverage, local_names = {}, {}
    for section in ('groups', 'same_name'):
        for name, row in quality.get(section, {}).items():
            if name not in upstream:
                continue
            status = _checked_coverage(name, row, len(upstream[name]), same_name=section == 'same_name')
            if name in coverage and any(coverage[name][key] != status[key] for key in ('status', 'covered')):
                raise BuildError(f'Conflicting upstream coverage for {name}')
            coverage[name] = status
    for local, comparison in comparisons.items():
        name = comparison.get('upstream')
        if name in upstream:
            coverage[name] = _alias_coverage(name, local, comparison, len(upstream[name]), coverage.get(name))
            local_names[name] = local
    return coverage, local_names


def _region_scope(name, attrs):
    if attrs.get('cn'):
        return 'mixed' if attrs.get('!cn') else 'mainland-marked'
    if attrs.get('!cn'):
        return 'international-marked'
    if '-!CN' in name:
        return 'international-named'
    if '-CN' in name or name.endswith('CN'):
        return 'mainland-named'
    return 'unknown'


def _shared_cloud_screen(name, source_records):
    from geosite import KINDS

    domain_kinds = {KINDS.index('domain'), KINDS.index('full')}
    shared_matches = []
    for kind, value in source_records:
        if kind not in domain_kinds:
            continue
        roots = sorted(root for root in SHARED_CLOUD_ROOTS
                       if value == root or value.endswith('.' + root))
        if roots:
            shared_matches.append({'kind': KINDS[kind], 'value': value, 'shared_roots': roots})
    if shared_matches:
        boundary = 'namespace-present-review-required'
    elif name.lower() in SHARED_SOURCE_TAGS or any(token in name for token in ('CLOUD', 'CDN', 'IPFS', 'VERCEL')):
        boundary = 'provider-label-review-required'
    else:
        boundary = 'no-known-shared-namespace-match'
    return {'shared_cloud_boundary': boundary, 'shared_cloud_evidence': shared_matches,
            'shared_cloud_screen': 'known-shared-root-scan-plus-provider-label-screen'}


_UPSTREAM_OUTCOMES = {
    'covered-by-local-group': ('keep-current',
        '本仓库已有对应的基础分组、品牌分组或别名；保留当前覆盖，继续用差异报告跟踪上游新增。'),
    'published-detail': ('keep-current',
        '上游标签已绑定到现有品牌或细分规则；不因同名分组差异扩大父域。'),
    'published-region-selector': ('keep-current',
        '上游标签已进入明确的地区选择器；地区路由与品牌总包分开保留。'),
    'published-optional-route': ('keep-current',
        '上游标签已进入可选用途规则；不把用途集合当成单一品牌。'),
    'policy-or-category-scope': ('keep-policy-scope',
        '该分组属于上游政策分类的 include 链、导入组或拦截/用途容器；按原用途保留在分类/拦截范围，不自动生成宽泛普通品牌订阅。'),
    'audited-hold': ('hold',
        '官方公司或产品证据已登记；当前分组未获得完整本地覆盖或普通订阅授权，逐条范围、地区、共享云和拦截边界继续保守保留，暂不扩大发布范围。'),
    'deferred-official-evidence': ('hold',
        '上游有独立标签，但当前目录缺少足以证明现行官方用途、地区或共享云边界的证据；暂不纳入普通订阅。'),
    'reviewed-out-of-scope': ('no-change',
        '已核对固定上游标签，当前未进入配置的品牌、用途或地区范围；保持不生成普通规则。'),
    'source-trace-required': ('hold',
        'Loyalsoldier 有该分组，但本地没有同名 V2Fly 文件或明确目录映射；先保留为审计项，不自动导入。'),
    'deferred-coverage-gap': ('hold',
        '该分组已有预期映射，但当前订阅未覆盖固定上游的全部可匹配记录；先逐条核验缺失记录的品牌、地区、共享云和拦截边界，再决定扩充。'),
}


def _candidate_disposition(name, disposition, local_name, status, official, policy_tags, brand_candidates):
    if local_name:
        return 'covered-by-local-group'
    if disposition in {'generated-brand-bundle', 'generated-fine-detail'}:
        return 'published-detail'
    if disposition in {'china-native-detail', 'foreign-direct-selector'}:
        return 'published-region-selector'
    if disposition == 'generated-optional-route':
        return 'published-optional-route'
    if (name.startswith('CATEGORY-') or name.lower() in policy_tags or name.startswith(POLICY_GROUP_PREFIXES)
            or name in {'CHINA-LIST', 'GFW', 'GEOLOCATION-CN', 'GEOLOCATION-!CN', 'WIN-EXTRA', 'WIN-SPY', 'WIN-UPDATE'}
            or disposition in {'category-container-expanded', 'geolocation-container-expanded', 'container-or-out-of-scope'}):
        return 'policy-or-category-scope'
    if disposition != 'outside-configured-category-and-direct-scope':
        return 'source-trace-required'
    # Official identity alone does not authorize a wider ordinary route.
    if official:
        return 'audited-hold'
    if name.lower() in brand_candidates or status in {'none', 'partial'}:
        return 'deferred-official-evidence'
    return 'reviewed-out-of-scope'


def _review_fields(info, source_lines, status, official, candidate):
    decision = candidate
    if (candidate in {'published-detail', 'published-region-selector', 'published-optional-route'}
            and (not status or status.get('status') != 'full')):
        decision = 'deferred-coverage-gap'
    action, reason = _UPSTREAM_OUTCOMES[decision]
    if official:
        evidence_status = 'present-in-reviewed-evidence'
    elif decision in {'policy-or-category-scope', 'reviewed-out-of-scope'}:
        evidence_status = 'not-required-for-scope'
    else:
        evidence_status = 'not-yet-recorded'
    repository = info.get('source_repository')
    kinds = info.get('resolved_kind_counts')
    attributes_recorded = isinstance(info.get('resolved_attribute_counts'), dict)
    review_checks = {
        'upstream_version_pinned': bool(isinstance(repository, str) and repository.strip()
                                        and info.get('source_commit') and info.get('source_url')),
        'source_lines_recorded': bool(source_lines),
        'matching_scope_compared': bool(status),
        'original_attributes_recorded': attributes_recorded and isinstance(kinds, dict) and bool(kinds),
        'region_markers_extracted': attributes_recorded,
        'shared_cloud_screen_completed': True,
        'official_use_evidence_recorded': bool(official),
        'publication_disposition_recorded': bool(action),
    }
    required = review_checks.copy()
    if evidence_status == 'not-required-for-scope':
        del required['official_use_evidence_recorded']
    if all(required.values()):
        review_status = 'complete'
        audit_status = 'audited-hold' if action == 'hold' else 'audited'
        next_action = 'monitor-next-pinned-release'
    else:
        review_status = 'incomplete'
        audit_status, next_action = {
            'deferred-official-evidence': ('official-evidence-pending', 'verify-official-use-region-and-shared-cloud-boundary'),
            'audited-hold': ('hold-check-pending', 'complete-missing-review-fields'),
            'deferred-coverage-gap': ('coverage-gap-pending', 'trace-uncovered-records-and-confirm-scope'),
            'source-trace-required': ('source-trace-pending', 'trace-source-and-reconcile-mapping'),
        }.get(decision, ('review-check-pending', 'complete-missing-review-fields'))
    return {
        'audit_status': audit_status,
        'review_status': review_status,
        'evidence_status': evidence_status,
        'next_action': next_action,
        'review_checks': review_checks,
        'decision': decision,
        'candidate_disposition': candidate,
        'reason': reason,
        'publication_action': action,
    }


def _upstream_summary(records):
    def counts(field):
        return dict(sorted(Counter(row[field] for row in records).items()))

    return {
        'groups_total': len(records),
        'groups_enumerated': len(records),
        'groups_reviewed': sum(row['review_status'] == 'complete' for row in records),
        'groups_with_disposition': len(records),
        'decisions': counts('decision'),
        'official_evidence_not_recorded_for_holds': sum(
            row['evidence_status'] == 'not-yet-recorded' and
            row['decision'] in {'deferred-official-evidence', 'deferred-coverage-gap'} for row in records),
        'review_status_counts': counts('review_status'),
        'evidence_status_counts': counts('evidence_status'),
        'audit_status_counts': counts('audit_status'),
        'review_checks_required': ['upstream_version_pinned', 'source_lines_recorded',
                                   'matching_scope_compared', 'original_attributes_recorded',
                                   'region_markers_extracted', 'shared_cloud_screen_completed',
                                   'official_use_evidence_recorded', 'publication_disposition_recorded'],
        'publication_holds': sum(row['publication_action'] == 'hold' for row in records),
    }


def audit_upstream_groups(upstream, geo, quality, source_dispositions, build=None):
    """Close the review loop for every pinned Loyalsoldier group.

    This is an audit ledger, not an auto-import list. A group can be reviewed and
    deliberately held when the source tag lacks current official host evidence.
    """
    from geosite import code_for

    dispositions = _index_dispositions(source_dispositions, geo.get('v2fly_commit'))
    evidence, catalog_names = _catalog_evidence({name.lower() for name in upstream})
    coverage, remote_to_local = _coverage_index(upstream, quality, geo.get('comparisons', {}))
    manifest_names = {row.get('name') for row in (build or {}).get('rules', [])}
    manifest_codes = {code_for(name): name for name in manifest_names if name}
    brand_candidates = set(json.loads((STATE / 'brand-coverage.json').read_bytes()).get('brand_candidates', []))
    records = []
    policy_tags = policy_source_tags()
    for name in sorted(upstream):
        source_tag = name.lower()
        info = dispositions.get(source_tag, {})
        source_lines = info.get('direct_line_ranges', [])
        if source_tag == 'mailru' and not source_lines:
            # The compatibility file contains only include:mailru-group on
            # line 2. Keep that explicit provenance visible without rewriting
            # the large source-dispositions registry.
            source_lines = ['2']
        local_name = remote_to_local.get(name) or manifest_codes.get(name)
        status = coverage.get(name)
        attrs = info.get('resolved_attribute_counts') or geo.get('attributes', {}).get(name, {})
        official = evidence.get(source_tag, [])
        candidate = _candidate_disposition(name, info.get('disposition'), local_name, (status or {}).get('status'),
                                           official, policy_tags, brand_candidates)
        records.append({
            'group': name,
            'source_tag': source_tag if info else None,
            'source_repository': info.get('source_repository', 'Loyalsoldier/v2ray-rules-dat'),
            'source_commit': info.get('source_commit'),
            'source_url': info.get('source_url', geo.get('source', {}).get('url')),
            'source_line_ranges': source_lines,
            'included_sources': info.get('included_sources', []),
            'original_match_types': info.get('resolved_kind_counts', {}),
            'original_attributes': attrs,
            'local_group': local_name,
            'coverage': status,
            'official_evidence': official,
            'catalog_names': catalog_names.get(source_tag, []),
            'region_scope': _region_scope(name, attrs),
            **_shared_cloud_screen(name, upstream[name]),
            **_review_fields(info, source_lines, status, official, candidate),
        })
    return {
        'schema_version': 1,
        'source': geo.get('source'),
        'v2fly_commit': geo.get('v2fly_commit'),
        'scope': 'Every pinned Loyalsoldier GeoSite group receives an explicit audit disposition. This ledger never auto-imports a group.',
        'summary': _upstream_summary(records),
        'groups': records,
    }


def audit_blocking_sources(base, upstream):
    """Record why advertising-category records are or are not blockers."""
    from geosite import KINDS, covered
    ads = base.get('ADS', {})
    category = upstream.get('CATEGORY-ADS-ALL', {})
    missing = sorted(({'kind': KINDS[kind], 'value': value}
                      for kind, value in category
                      if not covered((kind, value), ads)),
                     key=lambda row: (row['kind'], row['value']))
    tags = json.loads((STATE / 'blocking-tags.json').read_bytes())
    shared = tags.get('Ads', {}).get('shared_root_exclusions', [])
    return {
        'policy': 'category-ads-all is a discovery/category source; company roots are not blocked without an @ads fact or reviewed exact host',
        'ads_all': {
            'upstream_records': len(category),
            'covered_by_ads': len(category) - len(missing),
            'not_in_ads': len(missing),
            'missing_preview': missing[:100],
        },
        'shared_root_exclusions': shared,
        'shared_root_exclusion_count': len(shared),
        'ordinary_overlap_policy': 'Remove blockers matching verified services first, then exclude unresolved blocker hits from ordinary subscriptions',
    }


# These registrations resolve ownership of existing suffixes only. They never
# create a route, prove login or payment use, or change blocking precedence.
REGISTRATION_SCOPES = {
    'facebook': ({'Meta Platforms, Inc.'}, {'Facebook', 'Meta', 'Social Intl'}),
    'instagram': ({'Meta Platforms, Inc.', 'Instagram, LLC'}, {'Instagram', 'Meta', 'Social Intl'}),
    'apple': ({'Apple Inc.'}, {'Apple'}),
    'icloud': ({'Apple Inc.', 'Apple France', 'Apple Distribution International',
                'Apple Distribution International Limited'}, {'Apple'}),
    'amazon': ({'Amazon Technologies, Inc.'}, {'Amazon'}),
    'autodesk': ({'Autodesk, Inc.'}, {'Autodesk'}),
    'intel': ({'Intel Corporation'}, {'Intel'}),
    'microsoft': ({'Microsoft Corporation'}, {'Microsoft'}),
    'cisco': ({'Cisco Technology Inc.'}, {'Cisco'}),
    'tiktok': ({'TikTok Pte. Ltd.', 'TIKTOK LTD', 'Tiktok Inc.'}, {'TikTok', 'Media Intl'}),
}


def registration_snapshot(data):
    date.fromisoformat(data['date'])
    result = {}
    for group in data['groups']:
        source = group['source']
        if source not in REGISTRATION_SCOPES or group['organization'] not in REGISTRATION_SCOPES[source][0]:
            raise BuildError(f'Unexpected registrant for {source}')
        date.fromisoformat(group.get('date', data['date']))
        evidence = group.get('evidence', data.get('evidence'))
        if (not isinstance(evidence, str) or evidence.count('{HOST}') != 1 or
                not re.fullmatch(r'(?:https|whois)://[^/?#]+/[^#]*\{HOST\}', evidence) or
                not evidence.endswith(('/{HOST}', '={HOST}')) or
                not valid_evidence_url(evidence.replace('whois://', 'https://', 1), https_only=True)):
            raise BuildError(f'Missing domain registration evidence for {source}')
        for host in group['hosts']:
            if host in result or not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?[.][a-z]{2,63}', host):
                raise BuildError(f'Invalid or duplicate registration record: {host}')
            result[host] = (source, group['organization'])
    return result


def candidates(scopes, facts, *, managed=frozenset(), registrations=None):
    registrations = registrations or {}
    origins = defaultdict(set)
    registered_origins = defaultdict(set)
    for name, rows in facts.items():
        for kind, host, meta in rows:
            if host in VERIFIED:
                origins[name, kind, host].add(meta['source'])
            if host in registrations:
                registered_origins[name, kind, host].add((meta['source'], meta.get('raw')))
    names = defaultdict(list)
    for name, scope in scopes.items():
        if name in NAMES or name == 'Business Allow':
            continue
        for kind, value in scope:
            if kind == 'ip' or value in managed:
                continue
            if value in VERIFIED:
                sources = origins[name, kind, value]
                if sources and all(verified_use(name, kind, value, source) for source in sources):
                    continue
            names[value].append((name, kind))
    result = []
    for host, entries in sorted(names.items()):
        reason = risk(host)
        if not reason and host not in registrations:
            continue
        row = {'host': host, 'reason': reason, 'subscriptions': sorted({n for n, _ in entries})}
        if host in registrations:
            source, organization = registrations[host]
            expected = REGISTRATION_SCOPES[source][1]
            raw = host + (' @!cn' if source == 'tiktok' else '')
            if (set(row['subscriptions']) == expected and
                    all(k == 'suffix' and registered_origins[n, k, host] == {(source, raw)}
                        for n, k in entries)):
                row['registrant'] = organization
                row['reason'] = reason or '仅确认现有品牌归属，具体用途未核实'
            else:
                row['registration_scope_changed'] = True
                row['reason'] = reason or '登记时的来源、属性或范围已变化'
        result.append(row)
    return result


def ownership_review(scopes, facts, managed, snapshot):
    rows = candidates(scopes, facts, managed=managed, registrations=registration_snapshot(snapshot))
    confirmed, pending = [], []
    for row in rows:
        if 'registrant' in row:
            confirmed.append(row)
        else:
            pending.append(row)
    return confirmed, pending


def apple_product_review(scopes, moves, managed):
    # A migration is permanent until reviewed again. Validate both ends even
    # when the previous build already had the narrower product scope.
    result = {}
    for name in ('iCloud', 'Apple Account'):
        retained = []
        for key, target in moves[name]['moves'].items():
            if target != 'Apple' or not key.startswith('+.'):
                raise BuildError(f'Unexpected product migration: {name} {key} -> {target}')
            host = key[2:]
            if ('suffix', host) not in scopes[target]:
                raise BuildError(f'Apple lost migrated suffix: {host}')
            for product in ('iCloud', 'Apple Account'):
                if owner_rule(scopes[product], host) or any(
                        value.endswith('.' + host) for _, value in scopes[product]):
                    raise BuildError(f'Unconfirmed Apple alias returned to {product}: {host}')
            if host not in managed:
                retained.append(host)
        result[name] = sorted(retained)
    return result


def candidate_key(row):
    return (row.get('host'), row.get('reason'), tuple(row.get('subscriptions', ())),
            row.get('registrant'), bool(row.get('registration_scope_changed')))


def previous_risk_candidates(build_base_sha):
    """Read the last full check visible at this build's immutable Git baseline."""
    if (not isinstance(build_base_sha, str) or len(build_base_sha) != 40 or
            any(char not in '0123456789abcdef' for char in build_base_sha)):
        raise BuildError('Risk baseline requires a full build_base_sha from the build manifest')
    try:
        marker_path = '.ruleset/last-full-check.json'
        base = subprocess.check_output(
            ['git', 'log', '-1', '--format=%H', build_base_sha, '--', marker_path],
            cwd=ROOT, stderr=subprocess.DEVNULL, text=True).strip()
        if not base:
            raise BuildError('No committed full-check marker at build baseline ' + build_base_sha)
        raw = subprocess.check_output(
            ['git', 'show', f'{base}:.ruleset/quality-report.json'],
            cwd=ROOT, stderr=subprocess.DEVNULL)
        data = json.loads(raw)
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        raise BuildError('Cannot read risk baseline at ' + build_base_sha +
                         '; require complete Git history and a valid quality report') from exc
    return base, {candidate_key(row) for row in data.get('review_candidates', [])}


def risk_gate(rows, build_base_sha):
    baseline_commit, prior = previous_risk_candidates(build_base_sha)
    current = {candidate_key(row) for row in rows}
    new = current - prior
    return {
        'baseline_commit': baseline_commit,
        'previous': len(prior),
        'current': len(current),
        'new': [row for row in rows if candidate_key(row) in new],
        'status': 'blocked' if new else 'passed',
    }


def audit(build, base, upstream, geo):
    scopes = read_scopes(ROOT / 'sing-box', [r['name'] for r in build['rules']])
    order = example_order((ROOT / 'Quantumult-X/订阅示例.conf').read_text('utf-8'))
    approved = policies()
    checked = reviewed_routes(scopes, order, approved)
    catalog = json.loads((STATE / 'catalog-audit.json').read_bytes())
    if catalog['status'] != 'passed' or catalog['missing_products'] or catalog['direct_losses']:
        raise BuildError('Catalog audit must pass before publishing a quality report')
    held = json.loads((STATE / 'quality-held.json').read_bytes())
    regional = json.loads((ROOT / 'region-conflicts.json').read_bytes())['conflicts']
    life = json.loads((STATE / 'lifecycle-report.json').read_bytes())
    managed = snapshot_domains()
    snapshot = json.loads((STATE / 'registry/registration-evidence.json').read_bytes())
    confirmed, reviews = ownership_review(
        scopes, json.loads((STATE / 'all-facts.json').read_bytes()), managed, snapshot)
    migrations = json.loads((STATE / 'registry/scope-migrations.json').read_bytes())
    retained = apple_product_review(scopes, migrations, managed)
    pending_icloud = sorted(set(retained['iCloud']) - {item['host'] for item in reviews + confirmed})
    coverage = json.loads((STATE / 'brand-coverage.json').read_bytes())
    index = brand_review.load()
    reviewed = brand_review.verify_scopes(index, scopes)
    changed = {row['value'] for row in coverage['brand_review']['changes']}
    current_reviews = {key: value for key, value in index.items() if key[3] not in changed}
    risk = risk_gate(reviews, build.get('build_base_sha'))
    provenance = {
        'github_run_id': build.get('github_run_id'),
        'github_run_attempt': build.get('github_run_attempt'),
        'source_sha256': build.get('source', {}).get('sha256'),
        'v2fly_commit': geo['v2fly_commit'],
        'loyalsoldier_tag': geo['source']['tag'],
        'geosite_sha256': geo['source']['sha256'],
        'build_inventory_sha256': build.get('inventory_sha256'),
        'client_artifacts_sha256': build.get('client_artifacts_sha256'),
        'build_base_sha': build.get('build_base_sha'),
        'compiler_sha256': build.get('compiler_sha256'),
    }
    upstream_quality = classify_upstream(
        base, upstream, geo['unmapped_upstream'], managed=managed, reviews=current_reviews)
    upstream_review = audit_upstream_groups(
        upstream, geo, upstream_quality,
        json.loads((STATE / 'source-dispositions.json').read_bytes()), build)
    upstream_quality['review'] = upstream_review['summary']
    upstream_quality['review_registry'] = str(UPSTREAM_REVIEW.relative_to(ROOT)).replace('\\', '/')
    blocking_review = audit_blocking_sources(base, upstream)
    return {'rules': len(scopes), 'clients': len(build['client_formats']),
            'brands': catalog['brands_checked'], 'products': catalog['products_checked'],
            'v2fly': geo['v2fly_commit'], 'loyalsoldier': geo['source']['tag'],
            'provenance': provenance, 'risk_gate': risk,
            'lifecycle': {k: life[k] for k in ('date', 'temporary_records', 'dead_records', 'backlog')},
            'overlaps': checked, 'unused_reviews': len(approved) - len(checked), 'example_order': order,
            'held': held, 'regional_holds': len(regional),
            'regional_quality_holds': [x for x in regional if x['action'] == 'held_for_quality_review'],
            'registration_date': snapshot['date'], 'registered_services': confirmed,
            'review_candidates': reviews, 'icloud_usage_review': pending_icloud, 'apple_brand_only': retained,
            'brand_pending': {name: len(rows) for name, rows in
                              coverage['unreviewed_brand_rules'].items()},
            'brand_review': {**coverage['brand_review']['counts'], 'exact_hosts': len(reviewed)},
            'protection': check_protection(scopes, base, order, reviewed),
            'national': {k: build['china_ip_source'][k] for k in ('ipv4_count', 'ipv6_count', 'commit', 'reviewed_gaps')},
            'ip': ip_report(scopes, build), 'upstream': upstream_quality,
            'blocking_review': blocking_review,
            '_upstream_review_registry': upstream_review}


def markdown(data):
    overlap = Counter((r['left'], r['right'], r['first']) for r in data['overlaps'])
    direct = sum(r['right'] in DIRECT for r in data['overlaps'])
    review = data['brand_review']
    p, ip, cn = data['protection'], data['ip'], data['national']
    inherited_pairs = sum(pair['scope'] == 'inherited' for pair in ip['intersections'])
    groups, totals = data['upstream']['groups'], data['upstream']['counts']
    same = data['upstream']['same_name_counts']
    gaps = data['upstream']['gap_counts']
    retained = data['apple_brand_only']
    suspects = data['review_candidates']
    facebook = sum('Facebook' in r['subscriptions'] for r in suspects)
    registered = len(data['registered_services'])
    changed = sum('registration_scope_changed' in r for r in suspects)
    priority = list(data['upstream']['priority_groups'].items())[:5]
    unconfirmed = Counter(name for row in suspects
                          for name in ('Facebook', 'Instagram', 'PayPal') if name in row['subscriptions'])
    lines = [
        '# 规则质量报告', '',
        '[返回首页](../README.md) · [构建流程](PIPELINE.md) · [逐项结果](../.ruleset/quality-report.json)', '',
        f"本次核对 {data['clients']} 款客户端的 {data['rules']:,} 份订阅。{data['brands']} 个品牌涵盖登记的 "
        f"{data['products']} 项关联产品和区域细则。检查范围包括域名、IPv4 和 IPv6 网段。", '',
        '## 哪条规则先匹配', '',
        f"八类汇总之间有 {len(data['overlaps']) - direct} 处域名重叠，与两份直连规则另有 {direct} 处重叠。"
        '下表按[订阅示例](../Quantumult-X/订阅示例.conf)中启用的顺序核对。示例用 `China` 覆盖 `China-Native`。', '',
        '| 订阅 | 同时匹配 | 优先匹配 | 重叠数 |', '| :--- | :--- | :--- | ---: |',
        *(f'| {a} | {b} | {first} | {count} |' for (a, b, first), count in sorted(overlap.items())), '',
        '例如，`iosapps.itunes.apple.com` 同时匹配外企中国区和媒体规则。示例先匹配 `Foreign Direct`，下载走直连。'
        '把 `Media Intl` 放在前面，下载就会走媒体线路。', '',
        '普通分流订阅之间的重叠命中会保留在每一份适用订阅中；此表只决定首匹配优先级。'
        '先移除命中已核实正常服务的拦截规则。仅有品牌或地域收录的域名仍须避开拦截规则。',
        '每处重叠都须有[审核记录](../.ruleset/registry/overlap-policy.json)。精确域名和后缀分别核对。'
        '发现未登记的重叠或示例顺序不符时，发布会停止。', '',
        '## 放行与误拦', '',
        f"- 已从 Ads 排除 Business Allow 的 {p['business_suffixes']} 个业务后缀，分别检查原域名、一级和二级子域名。"
        '无需启用可选的业务分流名单即可避开 Ads 拦截。',
        f"- Google 官方 Gemini 防火墙清单的 {len(p['gemini_required_hosts'])} 个主机都在 Google AI、Google 和 AI Intl 中。",
        f"- 使用 {len(p['normal_hosts'])} 个正常业务样本检查 {len(p['blockers'])} 份拦截规则，均未命中。"
        '测试包含关键词和正则表达式，未实际登录或交易。',
        f"- {len(p['cases'])} 组分流测试核对产品、品牌、业务汇总和直连的匹配顺序。"
        '例如，多邻国考试中国站 `englishtest.duolingo.cn` 走外企直连，国际站 `englishtest.duolingo.com` 保留在 Duolingo。',
        f"- 示例中的拦截规则先匹配 {len(p['blocked_children'])} 个统计和追踪主机。"
        '例如，`metrics.icloud.com` 命中 Ads，`icloud.com` 仍可正常匹配 iCloud。',
        f"- 单独核对共享托管平台上的 {len(p['shared_tenants'])} 个业务主机。"
        '把整个平台的后缀加入订阅会中止发布。', '',
        '## 本次发布的变化', '',
        '[订阅变更明细](../.ruleset/publication-changes.json)与上一次完整发布对比。'
        '域名和 IP 分别计数，条数相同但内容不同的替换也会列出。', '',
        '## 新品牌收录范围', '',
        'Kakao 的共享登录和 API 归品牌总订阅。KakaoTalk 通用链接归社交，银行、支付、游戏和音乐分别归入对应汇总。'
        'Intuit 收录 QuickBooks 接口、TurboTax 和 Mailchimp 等服务。Pearson 和 Acer 各有一份中国区细则。', '',
        f"[品牌审核记录](../.ruleset/registry/brand-reviews.json)涵盖 {len(data['brand_pending'])} 个品牌。"
        f"原有目录收录 {review['catalog']} 个后缀。另从 {review['approved']} 条上游记录中核实了 {review['exact_hosts']} 个具体主机。"
        f"{review['limited']} 条沿用原有主机范围，{review['covered']} 条已有后缀覆盖，{review['excluded']} 条排除。", '',
        f"另有 **{review['deferred']:,} 条**缺少依据，暂缓收录。"
        f"[对照审核记录](../.ruleset/brand-coverage.json)，上游新增 {review['new']} 条，"
        f"变更 {review['changed']} 条，移除 {review['removed']} 条。"
        '只有来源、归属、匹配范围或属性变化时，已登记的记录才会重新进入复核清单。', '',
        '`Volvo CN` 和 `Bridgestone CN` 分别匹配 `www.volvotrucks.com.cn` 和 `www.bridgestone.com.cn`。'
        '两站均归入对应的品牌总订阅、`Foreign Direct` 和 `China`。', '',
        '罗技和 BMW 的中国站分别归入 `Logitech CN`、`BMW CN`。`Razer CN` 只匹配 `cn.razerzone.com`。'
        '全球站也在使用 `assets2.razerzone.com`，这个主机仍按品牌分流。`MINI` 可在 `BMW` 前单独指定线路。', '',
        '`Zotero` 同时收录在 `Academic`。`Khan Academy` 对托管在 Amazon S3 的课程音频只匹配具体主机。`Udemy` 收录 `udemy.com` 和 `udemycdn.com`，`udemylabs.com` 的用途待核实。', '',
        '## 待复核域名', '',
        f"按[逐组登记资料](../.ruleset/registry/registration-evidence.json)核对至 {data['registration_date']}，"
        f'已有 {registered} 个域名按注册主体确认现有服务归属，列在 `registered_services`。'
        '这项确认只适用于登记的来源、属性、后缀和订阅组合。单凭注册信息不会新增产品、直连或业务放行。'
        f'当前有 {changed} 个域名因来源、属性或匹配范围改变需要重审。', '',
        *(['下列订阅仍有名称候选待审，按订阅统计。补查到持有人后，登录或支付等用途仍需单独核对。' +
           '、'.join(f'{name} {count} 个' for name, count in sorted(unconfirmed.items())) + '。', '']
          if unconfirmed else []),
        '[Meta 已停用 CrowdTangle](https://about.fb.com/news/2023/11/new-tools-to-support-independent-research/)。'
        '[Workplace 已于 2026 年 5 月 31 日关闭](https://about.fb.com/news/2021/10/workplace-fifth-birthday/)。'
        '`Facebook`、`Meta` 和 `Social Intl` 已移除这两项服务的后缀。'
        '[Google 宣布停用 iGoogle](https://blog.google/company-news/inside-google/company-announcements/spring-cleaning-in-summer/)'
        '和[消费者版 Google+](https://blog.google/technology/safety-security/expediting-changes-google-plus/)。'
        '`igoogle.com` 保持原有范围，继续复核。Google+ 只保留跳转到 Google Workspace 公告的 '
        '`googleplus.com` 和 `www.googleplus.com` 两个精确入口，其他子域不再随父域归入 `Google`。', '',
        '[GitHub 支持邮件](https://docs.github.com/en/support/learning-about-github-support/about-github-support)使用 `githubsupport.com`，'
        '[iCloud 邮件](https://support.apple.com/en-us/118230)仍支持 `me.com`。', '',
        f"[分类时暂缓](../.ruleset/quality-held.json) {len(data['held'])} 条来源记录。"
        f"[大陆补充清单](../region-conflicts.json)另有 {data['regional_holds']} 个域名暂缓加入本土直连，"
        f"其中 {len(data['regional_quality_holds'])} 个因名称需要核实。", '',
        '人工复核清单暂时跳过 fastoo 当前快照中的同名域名。区域冲突和拦截规则仍照常核对。'
        f'目前有 {len(suspects)} 个域名因近似拼写、账户或服务名称、历史产品等原因待核对。'
        f'其中 {facebook} 个见于 Facebook。名称相似只能作为复核线索。', '',
         f"本次风险门禁识别 {data['risk_gate']['current']:,} 条候选，较上次发布新增 {len(data['risk_gate']['new']):,} 条。"
         '新增或范围变化的候选不会自动进入发布结果，须先完成来源、用途和匹配范围复核。', '',
        "[Apple 网络说明](https://support.apple.com/en-us/101555)列出了账户认证、iCloud 和中国区服务的地址。"
        f"`iCloud` 移出 {len(retained['iCloud'])} 个用途未明的后缀，`Apple Account` 移出 {len(retained['Apple Account'])} 个。"
        '这些后缀保留在 `Apple`，详见 `apple_brand_only`。'
        f"其中 {len(data['icloud_usage_review'])} 个仍缺主体或用途证据，且未计入前面的名称复核数，另列在 `icloud_usage_review`。", '',
        '`iCloud` 覆盖 CloudKit、Live Photos、iWork 和相关 DNS。CloudKit 也用于 macOS 应用公证。`Apple Account` 只匹配五个登录主机。'
        '中国区 iCloud 仍归 `Apple CN`，共用下载域名 `cdn-apple.com` 继续单独分流。', '',
        '## IP 网段交叉', '',
        f"`China-Native` 和 `China` 都保留了来源清单的 {cn['ipv4_count']:,} 段 IPv4 和 {cn['ipv6_count']:,} 段 IPv6。"
        f"本次另外补入 {len(cn['reviewed_gaps'])} 段经地域核验且尚未覆盖的地址，详见[补充依据](../.ruleset/registry/china-cidr-additions.json)。"
        '`China` 等于 `China-Native` 与 `Foreign Direct` 的并集。', '',
        f"{len(ip['counts'])} 份订阅含有 IP，共有 {len(ip['intersections'])} 对订阅的地址范围相交。"
        f"其中 {inherited_pairs} 对按继承关系核准，其余按[登记的用途和服务范围](../.ruleset/registry/ip-overlap-policy.json)核对。", '',
        '下表列出与 China-Native 网段相交的其他订阅，汇总规则 China 除外。', '',
        '| 另一份订阅 | IPv4 交集 | IPv6 交集 | 示例 |', '| :--- | ---: | ---: | :--- |',
    ]
    for pair in ip['intersections']:
        names = {pair['left'], pair['right']}
        if 'China-Native' in names and 'China' not in names:
            other = (names - {'China-Native'}).pop()
            lines.append(f"| {other} | {pair['ipv4']} | {pair['ipv6']} | `{pair['example']}` |")
    lines.extend([
        '', '交集按合并相邻网段后的 CIDR 数量统计。相同地址可能出现在多行。'
        '如需把某项服务分到其他线路，请把它放在全国网段之前。[查看各订阅的 IP 覆盖](IP-COVERAGE.md)', '',
        '## 上游分组还有哪些缺口', '',
        f"Loyalsoldier `{data['loyalsoldier']}` 中有 {len(groups)} 个分组在本仓库没有同名订阅或兼容映射。"
        '将每组规则与所有客户端订阅的并集比较，得到下表。', '',
        f"本次核对了 {data['upstream']['review']['groups_enumerated']:,} 个上游分组，每组都记录了处理决定。"
        f"其中 {data['upstream']['review']['groups_reviewed']:,} 个分组的复核资料齐全，"
        f"{data['upstream']['review']['review_status_counts'].get('incomplete', 0):,} 个仍需补充来源、匹配范围或官方用途等证据。"
        '现有订阅即使覆盖了全部上游规则，也不能据此确认这些地址的官方用途。', '',
        f"另按发布决定统计，{data['upstream']['review']['publication_holds']:,} 个分组暂缓发布，"
        f"其中 {data['upstream']['review']['official_evidence_not_recorded_for_holds']:,} 个尚未登记官方用途证据。"
        '[查看上游分组逐项台账](../.ruleset/registry/upstream-group-review.json)。', '',
        '| 覆盖情况 | 分组数 |', '| :--- | ---: |',
        *(f'| {label} | {totals.get(key, 0)} |' for key, label in
          [('full', '全部覆盖'), ('partial', '部分覆盖'), ('narrower', '仅覆盖更小范围'),
           ('policy_only', '仅放行或拦截规则匹配部分主机'), ('none', '未覆盖'), ('empty', '空分组')]), '',
        f"其中 {data['upstream']['blocker_only']:,} 条记录只在拦截规则中匹配，按上游分组分别计数。"
        '表中“仅覆盖更小范围”表示业务或直连规则只匹配部分主机。仅放行或拦截的主机另计。'
        '逐项结果中的 `routed` 只统计被业务和直连订阅完整匹配的上游记录。'
        '关键词和正则只比较同类型的原文。[查看 GeoSite 差异](../Geo/DIFFERENCES.md)', '',
        f"另有 {sum(same.values())} 个同名分组。逐组对照对应订阅，完整覆盖 {same.get('full', 0)} 组，"
        f"部分覆盖 {same.get('partial', 0)} 组，仅覆盖更小范围 {same.get('narrower', 0)} 组，未覆盖 {same.get('none', 0)} 组，空分组 {same.get('empty', 0)} 个。"
        '详见 `upstream.same_name`。例如 `Heroku` 只收录选定的官网、控制台和资源主机，未收录整个 `herokuapp.com`。', '',
        f"同名分组共有 {sum(gaps.values()):,} 条差异。每条只计一次，按下表从上到下归类。"
        '同一域名在不同分组分别计数。`upstream.gaps` 列出分组和匹配方式，fastoo 只计数量。', '',
        '| 差异原因 | 条数 |', '| :--- | ---: |',
        *(f'| {label} | {gaps.get(key, 0):,} |' for key, label in GAP_LABELS.items()), '',
        *(['按待核实记录数排序，优先检查' + '、'.join(f'`{name}`（{n} 条）' for name, n in priority) + '。', '']
          if priority else []),
        '同名分组的待查记录、正常业务主机、服务入口和补充网段的变动见[发布对比](../.ruleset/publication-changes.json)。'
        '对比范围包括订阅归属、匹配方式和资料链接。网站内容是否仍然有效，需要另行核实。', '',
        '[PayPal Developer](https://developer.paypal.com/community/videos/watch/?videoId=GWqy2R-0sbY) '
        '列出的收款技术支持入口为 `www.paypal-support.com`。`PayPal` 和 `Payments Intl` 只匹配该主机，'
        '不包含 `paypal-support.com` 裸域及其他子域。', '',
        '`PayPal CN` 收录中国区入口，`paypalbeacon.com` 归入 `Telemetry` 和 `Privacy`。'
        '[Braintree 两个支付接口](https://developer.paypal.com/braintree/graphql/guides/making_api_calls/)'
        '按完整主机名收录在 `Braintree`、`PayPal` 和 `Payments Intl`。', '',
        '`Air China Intl` 和 `Trip.com` 分别收录国航海外站和携程国际站。国内站沿用原有直连规则。'
        '`Ebay` 只补入[香港卖家中心](https://pages.ebay.com.hk/sellercenter/)列出的 `community.ebay.cn`。', '',
        '`Tailscale` 保留官网、登录、控制和状态页。'
        '[不同网络共用 `ts.net`](https://tailscale.com/docs/concepts/tailnet-name)，订阅不匹配整个后缀。'
        '`EasyList` 只匹配网站和论坛，不会导入广告过滤列表。', '',
        '渣打银行的[中国大陆站](https://www.sc.com/cn/)和[香港站](https://www.sc.com/hk/)都用 `www.sc.com`。'
        '域名规则无法区分这两个路径，因此 `Banks` 不收录整个 `sc.com`。'
        '`doubleclick.net` 下的不同主机分别用于广告和业务放行，不能用整段后缀替代。', '',
        f"V2Fly `{data['v2fly'][:12]}` · 全国网段 `{cn['commit'][:12]}` · 最近一次[生命周期检查](../.ruleset/lifecycle-report.json) {data['lifecycle']['date']}",
    ])
    return ('\n'.join(lines) + '\n').encode()


def publish(build, base, upstream, geo, *, verify):
    data = audit(build, base, upstream, geo)
    if data.get('risk_gate', {}).get('new', []):
        raise BuildError('New or changed routing risk candidates require review: ' +
                         ', '.join(row['host'] for row in data['risk_gate']['new'][:12]))
    registry = data.pop('_upstream_review_registry')
    report_content = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()
    registry_content = (json.dumps(registry, ensure_ascii=False, indent=2) + '\n').encode()
    for path, content in ((REPORT, report_content),
                          (UPSTREAM_REVIEW, registry_content),
                          (PAGE, markdown(data))):
        if verify:
            if not path.is_file() or path.read_text('utf-8') != content.decode():
                raise BuildError(f'Quality report out of date: {path.name}')
        else:
            write_if_changed(path, content)
