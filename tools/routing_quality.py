"""Review exact/suffix intersections before classification and after client rendering."""
import json
from collections import defaultdict
from itertools import combinations, product

from build import (BUSINESS_CATALOG, INTL_CATEGORIES, OUTPUT_NAME, STATE,
                   BuildError, ancestors, safe_name, valid_host, write_if_changed)
from classification_guard import _current_covers

MAIN = [OUTPUT_NAME.get(n, n) for n in sorted(INTL_CATEGORIES)]
DIRECT = ('China-Native', 'Foreign Direct')
PAIRS = [*product(MAIN, DIRECT), *combinations(MAIN, 2)]
BRANDS = {item['name'] for item in BUSINESS_CATALOG['brands']}
REGISTRY = STATE / 'registry'


def encode(pair):
    kind, value = pair
    return ('+.' if kind == 'suffix' else '') + value


def owner_rule(scope, host):
    if ('exact', host) in scope:
        return 'exact', host
    return next((('suffix', d) for d in (host, *ancestors(host)) if ('suffix', d) in scope), None)


def overlaps(scopes):
    # Use the narrower rule as the witness. A shared parent must be a suffix.
    owners = defaultdict(set)
    for name in (*MAIN, *DIRECT):
        for kind, host in scopes.get(name, ()):
            if kind in ('exact', 'suffix'):
                owners[host].add(name)
    for host, explicit_owners in sorted(owners.items()):
        names = set(explicit_owners)
        for parent in ancestors(host):
            names.update(name for name in owners.get(parent, ()) if ('suffix', parent) in scopes[name])
        if len(names) < 2:
            continue
        # An explicit exact anchor and a suffix at the same host need separate reviews.
        rules = {}
        for name in names:
            scope = scopes[name]
            explicit = [(kind, host) for kind in ('exact', 'suffix') if (kind, host) in scope]
            rules[name] = explicit or [owner_rule(scope, host)]
        for left, right in PAIRS:
            if left in names and right in names and (left in explicit_owners or right in explicit_owners):
                for left_rule, right_rule in product(rules[left], rules[right]):
                    yield left, right, left_rule, right_rule


def policies():
    result = {}
    for row in json.loads((REGISTRY / 'overlap-policy.json').read_bytes()):
        a, b = row['left'], row['right']
        if (b, a) in PAIRS:
            a, b = b, a
        if (a, b) not in PAIRS or row['first'] not in (a, b) or not row['reason'].strip():
            raise BuildError(f'Invalid overlap review for {a}, {b}')
        for x, y in row['rules']:
            if a != row['left']:
                x, y = y, x
            key = a, b, x, y
            if key in result or not all(valid_host(n, v.removeprefix('+.')) for n, v in ((a, x), (b, y))):
                raise BuildError(f'Invalid or repeated review: {key}')
            result[key] = row['first'], row['reason']
    return result


# Match one edit in a brand label, never treat similarity as proof of ownership.
PRODUCT_LABELS = {'Facebook', 'YouTube', 'Instagram', 'WhatsApp', 'Telegram', 'PayPal', 'Netflix',
                  'ChatGPT', 'TikTok', 'LinkedIn', 'Discord', 'GitHub', 'Dropbox', 'OpenAI', 'Twitter'}
LABELS = sorted({n.lower().replace(' ', '') for n in BRANDS | PRODUCT_LABELS if len(n) >= 5})
HISTORY = {'workplace.com', 'workplacechat.com', 'crowdtangle.com', 'googleplus.com', 'igoogle.com', 'facebookhome.com'}


# A review exempts only the recorded source, scope and destinations from repeat
# ownership alerts. The blocker checks still apply to every subscription.
VERIFIED = {
    # Century Securities, https://static.sse.com.cn/disclosure/bond/announcement/company/c/new/2024-10-10/241098_20241010_JVVS.pdf#page=5
    'csco.com.cn': ('category-securities-cn', {'China-Native', 'China'}),
    'adobelogin.com': ('adobe', {'Adobe'}),
    'telegra.ph': ('telegram', {'Telegram', 'Social Intl', 'Communication'}),
    'icloud.com': ('icloud', {'Apple', 'iCloud'}),
    'logitechg.com': ('logitech', {'Logitech'}),
    'logitechg.com.cn': ('logitech', {'Logitech', 'Logitech CN', 'Foreign Direct', 'China'}),
    'githubsupport.com': ('github', {'GitHub', 'Microsoft', 'Developer'}),
    'lazer.ppy.sh': ('osu', {'osu', 'Peppy', 'Games Intl', 'Organizations'}),
    'me.com': ('icloud', {'Apple', 'iCloud'}),  # https://support.apple.com/en-us/118230
    'icloud-content.com': ('icloud', {'Apple', 'iCloud'}),
    # Disney Account is a verified Disney service host. Keep it in both the
    # product detail and the brand bundle instead of quarantining the word
    # "account" as a possible impersonation lead.
    'disneyaccount.com': ('disney', {'Disney', 'Disney Plus', 'Media Intl'}),
    # SHEIN Open Platform publishes these exact production API hosts.
    # The generic name-risk check sees ``openapi`` as a one-edit variant of
    # ``openai``; official evidence makes that a false positive here.
    'openapi.sheincorp.com': ('external-approved', {'SHEIN', 'E-commerce'}),
    'openapi.sheincorp.cn': ('external-approved', {'SHEIN', 'E-commerce'}),
    'openapi.alipaydev.com': ('verified-service', {'Alipay', 'Alibaba'}),
    # The bank's domestic portal links to the commemorative coin reservation form.
    'apply.95559.com.cn': ('reviewed-service', {'Bank of Communications', 'China-Native', 'China'}),
}


def verified_use(name, kind, host, source):
    if host not in VERIFIED:
        return False
    origin, names = VERIFIED[host]
    exact = {'lazer.ppy.sh', 'openapi.sheincorp.com', 'openapi.sheincorp.cn',
             'openapi.alipaydev.com', 'apply.95559.com.cn'}
    expected = 'exact' if host in exact else 'suffix'
    return kind == expected and name in names and source == origin


def risk(host):
    if host in HISTORY:
        return '历史产品线索'
    if host in VERIFIED:
        return '已核实业务的来源、用途或匹配范围变化'
    label = host.split('.')[0]
    if ('appleid' in label or label == 'ids-apple') and host not in {'appleid.apple.com', 'appleid.cdn-apple.com'}:
        return 'Apple 账户名称需核对'
    # Embedded brand names are leads for review, never blocking decisions.
    social = 'facebook' in label or 'instagram' in label
    hints = ('hack', 'followers', 'hile', 'takipci', '-help', 'security')
    if label in {'wwwfacebok', 'wwwmfacebook', 'lnstagram-help'} or (
            social and (label.startswith(('http', 'www')) or any(token in label for token in hints))):
        return '社交品牌仿写或账号服务字样'
    if 'paypal' in label and any(w in label for w in ('security', 'notice', 'notify', 'database')):
        return 'PayPal 安全、通知或数据字样'
    if 'paypal' in label and any(w in label for w in ('activate', 'signin', 'service')):
        return 'PayPal 激活、登录或服务字样'
    if ('facebook' in label and ('access' in label or 'safety' in label)) or label.startswith('fbsupport'):
        return 'Facebook 访问、安全或支持字样'
    # A generic edit-distance check also flags unrelated cloud providers such as qcloud.
    if (label in {'mylcloud', 'wwwicloud', 'myicloud', 'applemx-icloud', 'ios-icloud'}
            or (label.startswith('icloud') and (len(label) == 7 or 'secure' in label or 'support' in label))):
        return 'iCloud 名称变体'
    if label in LABELS or len(label) < 4 or len(label) > 28:
        return None
    for brand in LABELS:
        if brand in label and any(w in label for w in ('login', 'secure', 'verify', 'support', 'account', 'password')):
            return '品牌与登录或支持字样'
        if abs(len(brand) - len(label)) > 1:
            continue
        if len(brand) == len(label):
            if sum(x != y for x, y in zip(brand, label)) == 1:
                return '近似拼写'
        else:
            short, long = sorted((brand, label), key=len)
            i = next((i for i, c in enumerate(short) if c != long[i]), len(short))
            if long[:i] + long[i + 1:] == short:
                return '近似拼写'
    return None


def quarantine(facts, previous, decisions, brands=()):
    """Hold unverified new scope; ordinary overlap never removes a subscription match."""
    old = {p.removesuffix('.canonical.txt'): values for p, values in previous.items()}
    approvals = set()
    inherited = set()
    for row in decisions:
        if row['action'] == 'approve' and row['kind'] == 'domain':
            targets = {row['name'], row['category']}
            inherited.update((brand['name'], row['id'], row['match'], row['value']) for brand in brands
                             if row['name'] in brand['products'])
            if row['category'] in DIRECT:
                targets.add('China')
            approvals.update((n, row['match'], row['value']) for n in targets)

    def new(name, pair):
        return not _current_covers(*pair, old.get(safe_name(name), ()))

    held = set()
    for name, values in facts.items():
        keep = []
        for kind, host, meta in values:
            pair = kind, host
            reason = None
            if host in VERIFIED and not verified_use(name, kind, host, meta['source']):
                reason = risk(host)
            elif new(name, pair):
                from_decision = (meta.get('source') == 'manual-review' and
                                 (name, meta.get('decision_id'), kind, host) in inherited)
                if (not from_decision and (name, kind, host) not in approvals
                        and not verified_use(name, kind, host, meta['source'])):
                    reason = risk(host)
            if reason:
                held.add((name, encode(pair), reason, meta['source']))
            else:
                keep.append((kind, host, meta))
        facts[name] = keep
    return sorted(held)


def screen(facts, previous, decisions, brands):
    held = quarantine(facts, previous, decisions, brands)
    write_if_changed(STATE / 'quality-held.json', (json.dumps(held, ensure_ascii=False, indent=2) + '\n').encode())
