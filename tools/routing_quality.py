"""Review exact/suffix intersections before classification and after client rendering."""
import json
from collections import defaultdict
from itertools import combinations, product

from build import (AI_SOURCES, BUSINESS_CATALOG, INTL_CATEGORIES, OUTPUT_NAME, STATE, compact,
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
    owners = defaultdict(dict)
    for name in (*MAIN, *DIRECT):
        for kind, host in scopes.get(name, ()):
            if kind in ('exact', 'suffix'):
                owners[host][name] = kind
    for host, matches in sorted(owners.items()):
        names = set(matches)
        for parent in ancestors(host):
            names.update(n for n, k in owners.get(parent, {}).items() if k == 'suffix')
        if len(names) < 2:
            continue
        for left, right in PAIRS:
            if left in names and right in names and (left in matches or right in matches):
                yield left, right, owner_rule(scopes[left], host), owner_rule(scopes[right], host)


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
}


def verified_use(name, kind, host, source):
    if host not in VERIFIED:
        return False
    origin, names = VERIFIED[host]
    expected = 'exact' if host == 'lazer.ppy.sh' else 'suffix'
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


def quarantine(facts, previous, approved, decisions, brands=()):
    """Hold only new scope. An approval for a product never clears a different category."""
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

    # Use the same names, merged AI inputs and suffix compaction as the publisher.
    origins = defaultdict(lambda: defaultdict(set))
    for name, values in facts.items():
        targets = []
        if name in INTL_CATEGORIES or name in DIRECT:
            targets.append(OUTPUT_NAME.get(name, name))
        if name in AI_SOURCES:
            targets.append('AI Intl')
        for target in targets:
            for kind, host, meta in values:
                origins[target][kind, host].add((name, meta['source']))
    scopes = {}
    for name, pairs in origins.items():
        exact, suffix = compact(*({v for k, v in pairs if k == t} for t in ('exact', 'suffix')))
        scopes[name] = {('exact', v) for v in exact} | {('suffix', v) for v in suffix}

    pending = {}
    for a, b, x, y in overlaps(scopes):
        if (a, b, encode(x), encode(y)) in approved:
            continue
        for target, pair in ((a, x), (b, y)):
            sources = origins[target][pair]
            if all(new(name, pair) for name, _ in sources):
                for _, source in sources:
                    pending[pair, source] = f'新增交叉匹配 {a} / {b}'

    held = set()
    for name, values in facts.items():
        keep = []
        for kind, host, meta in values:
            pair = kind, host
            reason = None
            if host in VERIFIED and not verified_use(name, kind, host, meta['source']):
                reason = risk(host)
            elif new(name, pair):
                reason = pending.get((pair, meta['source']))
                from_decision = (meta.get('source') == 'manual-review' and
                                 (name, meta.get('decision_id'), kind, host) in inherited)
                if (not reason and not from_decision and (name, kind, host) not in approvals
                        and not verified_use(name, kind, host, meta['source'])):
                    reason = risk(host)
            if reason:
                held.add((name, encode(pair), reason, meta['source']))
            else:
                keep.append((kind, host, meta))
        facts[name] = keep
    return sorted(held)


def screen(facts, previous, decisions, brands):
    held = quarantine(facts, previous, policies(), decisions, brands)
    write_if_changed(STATE / 'quality-held.json', (json.dumps(held, ensure_ascii=False, indent=2) + '\n').encode())
