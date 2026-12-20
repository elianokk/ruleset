"""Only the upstream purpose-specific lists and reviewed hosts may become blocks."""
from __future__ import annotations
import json
import re
from build import BuildError, RULE_DOMAIN_RE, STATE
from external_sources import parse_agh_rules

PRIVACY = ('Trackers', 'Analytics', 'Telemetry', 'WinSpy')
NAMES = ('pcdn', 'Ads', *PRIVACY, 'HTTPDNS', 'Hijacking', 'Privacy')
CATEGORY_ADS_ALL_REVIEW = STATE / 'registry' / 'category-ads-all-review.json'
CATEGORY_ADS_ALL_ACTIONS = {
    'covered', 'include_ads', 'exclude_shared_root',
    'exclude_protected_service', 'defer_official_evidence',
}
# The advertising industry list includes companies' public websites. Even the
# narrower ad-serving list has shared push, application and association roots.
SHARED = {'onesignal.com', 'china-caa.org', 'cnaa123.com', 'chinaciaf.org', 'iabchina.cn',
          'static.javhd.com', 'leanplum.com', 'hubcloud.com.cn', 'kuyun.com', '51y5.net'}
# Explicit business hosts, redirects, general APIs and shared vendor roots do
# not qualify by section title alone. Unknown host types remain in the report.
AGH_PREFIX = re.compile(r'^(?:log(?:bk|[0-9]+)?|rtlog[0-9]+|analytics|pixel|mon-boot|ads?|trc)(?:[.-])')
ANALYTICS = {'api.amplitude.com', 'api2.amplitude.com', 'api.mixpanel.com', 'api.segment.io',
             'api.heap.io', 'sb.scorecardresearch.com', 'stats.g.doubleclick.net',
             'static.cognitivetracking.com', 'cdn.cognitivetracking.com', 'analytics.google.com',
             'ssl.google-analytics.com', 'www.google-analytics.com', 'app-measurement.com'}
WIN = {'events.data.microsoft.com', 'js.monitor.azure.com'}
# Firewall-listed application hosts are offered in Business Allow. Ads may
# still block an advertising or measurement endpoint when Business Allow is off.
# Keep the reviewed host set beside its first-party evidence in the catalog.
def required_service_hosts():
    catalog = json.loads((STATE / 'registry/business-catalog.json').read_text('utf-8'))
    result = set()
    for product in catalog['products']:
        for host in product.get('hosts', []):
            if not host.get('allow_when_blocking'):
                continue
            if (host.get('kind') != 'exact' or not RULE_DOMAIN_RE.fullmatch(host.get('value', ''))
                    or not host.get('evidence_url', '').startswith('https://')):
                raise BuildError(f'Invalid required service host: {product["name"]} {host}')
            result.add(host['value'])
    return result

GEMINI_REQUIRED_HOSTS = required_service_hosts()
# Microsoft 365 endpoint 156 requires activity.windows.com and its children.
# Source: https://learn.microsoft.com/microsoft-365/enterprise/urls-and-ip-address-ranges
REQUIRED_SERVICES = {'activity.windows.com'} | GEMINI_REQUIRED_HOSTS
# Local exact hosts supplement the two tagged sources. Never use an ad path
# on a shared web host as permission to block the entire site.
EXACT = {
    'Trackers': {'bat.bing.com', 'px.ads.linkedin.com', 'pixel.facebook.net', 'pixel.facebook.com',
                 'ad.doubleclick.net', 'stats.g.doubleclick.net', 'px4.ads.linkedin.com', 'dc.ads.linkedin.com',
                 'beacons.gvt2.com', 'beacons.gcp.gvt2.com', 'beacons2.gvt2.com', 'beacons3.gvt2.com',
                 'pagead-googlehosted.l.google.com', 'clickserve.dartsearch.net', 'clickserve.cc-dt.com'},
    'Ads': {'doubleclick.net', 'gstaticadssl.l.google.com', 'dartsearch-cn.net'},
    'Analytics': ANALYTICS | {'ssl-google-analytics.l.google.com', 'www-google-analytics.l.google.com',
                              'collector.github.com', 'analytics.facebook.com'},
    'WinSpy': {'telemetry.microsoft.com', 'events.data.microsoft.com'},
}
# Reviewed intersection of the local ads corpus and the Hijacking list. No
# shared IP ranges or operating-system detection endpoints are imported.
HIJACK = {'tuia.cn', 'tjqonline.cn'}


def load_category_ads_all_review(source):
    """Load the fixed category-ads-all ledger and verify every source record."""
    try:
        data = json.loads(CATEGORY_ADS_ALL_REVIEW.read_text('utf-8'))
        lock = json.loads((STATE / 'cache' / 'v2fly' / 'lock.json').read_text('utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        raise BuildError(f'Cannot read category-ads-all review ledger: {exc}') from exc

    source_info = data.get('source', {})
    if (source_info.get('repository') != 'v2fly/domain-list-community' or
            source_info.get('file') != 'category-ads-all' or
            source_info.get('commit') != lock.get('commit')):
        raise BuildError('category-ads-all review ledger is not pinned to the current V2Fly snapshot')
    if data.get('schema_version') != 1:
        raise BuildError('Unsupported category-ads-all review ledger schema')

    resolved = source.resolve('category-ads-all')
    rows = data.get('records')
    if not isinstance(rows, list):
        raise BuildError('category-ads-all review ledger has no records list')
    by_id = {}
    for row in rows:
        rid = row.get('id')
        if not isinstance(rid, str) or rid in by_id or rid not in source.rules:
            raise BuildError(f'Invalid category-ads-all review record id: {rid!r}')
        rule = source.rules[rid]
        if (row.get('source') != rule.source or row.get('line') != rule.line or
                row.get('kind') != rule.kind or row.get('value') != rule.value or
                tuple(row.get('attributes', ())) != rule.attrs):
            raise BuildError(f'category-ads-all review record does not match source: {rid}')
        if row.get('action') not in CATEGORY_ADS_ALL_ACTIONS or not row.get('reason'):
            raise BuildError(f'Invalid category-ads-all review action: {rid}')
        by_id[rid] = row
    extra = sorted(set(by_id) - set(resolved))
    if extra:
        raise BuildError('category-ads-all review coverage mismatch: ' +
                         f'missing=[] extra={extra[:5]}')
    return data, by_id


def _category_record_covered(rule, represented):
    if hasattr(represented, 'declared_match'):
        if rule.kind == 'domain':
            return represented.declared_match(rule.value, suffix=True)
        if rule.kind == 'full':
            return represented.declared_match(rule.value)
        mapped = {'keyword': 'DOMAIN-KEYWORD', 'regexp': 'DOMAIN-REGEX'}[rule.kind]
        return rule.value in represented.values[mapped]
    from geosite import KINDS, covered
    return covered((KINDS.index(rule.kind), rule.value), represented)


def audit_category_ads_all(source, represented, review=None):
    """Require an explicit disposition for every unrepresented category member."""
    review = review or load_category_ads_all_review(source)
    _, decisions = review
    missing = []
    actions = {}
    for rid in sorted(source.resolve('category-ads-all')):
        rule = source.rules[rid]
        if _category_record_covered(rule, represented):
            if rid in decisions and decisions[rid].get('action') != 'covered':
                raise BuildError(f'category-ads-all record became covered but is still marked excluded: {rid}')
            action = 'covered'
        else:
            decision = decisions.get(rid)
            if not decision:
                raise BuildError(f'category-ads-all record has no disposition: {rid}')
            action = decision['action']
            if action == 'covered':
                raise BuildError(f'category-ads-all record is marked covered but absent from Ads: {rid}')
            if action == 'include_ads':
                raise BuildError(f'category-ads-all record requested for Ads but is absent: {rid}')
            if action == 'exclude_shared_root' and (rule.value not in SHARED or 'ads' in rule.attrs):
                raise BuildError(f'Invalid shared-root exclusion: {rid}')
            missing.append({
                'id': rid, 'source': rule.source, 'line': rule.line,
                'kind': rule.kind, 'value': rule.value, 'attributes': list(rule.attrs),
                'action': action, 'reason': decision['reason'],
            })
        actions[action] = actions.get(action, 0) + 1
    return {
        'source': review[0]['source'],
        'resolved_records': len(source.resolve('category-ads-all')),
        'covered_by_ads': len(source.resolve('category-ads-all')) - len(missing),
        'not_in_ads': len(missing),
        'actions': dict(sorted(actions.items())),
        'missing': missing,
    }


def add_agh(groups, text):
    records = parse_agh_rules(text)
    active = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith(('!', '#'))]
    if not records or len(active) != len(records):
        raise BuildError('AGH rules.txt empty or contains unsupported rules')
    deferred = []
    for row in records:
        host = row['domain']
        if not RULE_DOMAIN_RE.fullmatch(host) or row['rule'] != f'||{host}^$important':
            raise BuildError(f"AGH rules.txt:{row['line']} expected a force-block domain")
        if host in {'ads.facebook.com', 'ads.tiktok.com'}:
            deferred.append(host)
            continue
        if host in WIN or host.endswith('.events.data.microsoft.com'):
            name = 'WinSpy'
        elif host in ANALYTICS or host.startswith(('analytics.', 'analytics-')):
            name = 'Analytics'
        elif host == 'bat.bing.com' or (host.count('.') >= 2 and AGH_PREFIX.match(host)):
            name = 'Trackers'
        else:
            deferred.append(host)
            continue
        groups[name].add(('DOMAIN', host))
    return {'review': sorted(deferred), 'records': len(records), 'selected': len(records)-len(deferred)}


def collect(source, mapping):
    groups = {n: set() for n in NAMES}
    shared_exclusions = []
    for name, hosts in EXACT.items():
        groups[name].update(('DOMAIN', h) for h in hosts)
    groups['Hijacking'].update(('DOMAIN-SUFFIX', h) for h in HIJACK)
    for tag, group in [('category-ads', 'Ads'), ('category-telemetry', 'Telemetry'),
                       ('category-httpdns-cn', 'HTTPDNS')]:
        for rid in source.resolve(tag):
            r = source.rules[rid]
            if group == 'Ads' and r.value in SHARED and 'ads' not in r.attrs:
                shared_exclusions.append({
                    'source': r.source, 'line': r.line, 'kind': r.kind, 'value': r.value,
                    'reason': 'shared root is not blocked from category membership alone; requires an @ads fact or a reviewed exact host'
                })
                continue
            groups[group].add((mapping[r.kind], r.value))
    for r in source.rules.values():
        if not {'ads', 'telemetry'} & set(r.attrs):
            continue
        item = (mapping[r.kind], r.value)
        if 'ads' in r.attrs:
            groups['Ads'].add(item)
        if 'telemetry' in r.attrs:
            groups['Telemetry'].add(item)
            if r.source == 'microsoft':
                groups['WinSpy'].add(item)
        if r.kind in {'full', 'domain'}:
            if r.value.startswith(('analytics.', 'analytics-', 'metrics.', 'stats.', 'collector.')) or r.value in {
                'google-analytics.com', 'app-measurement.com', 'adobestats.io', 'cloudflareinsights.com', 'clarity.ms'}:
                groups['Analytics'].add(item)
            if r.value.startswith(('pixel.', 'track.', 'tracking.', 'tracker.', 'beacon.', 'beacons.')):
                groups['Trackers'].add(item)
    stats = add_agh(groups, (STATE/'cache/agh-rules-cn/rules.txt').read_text('utf-8-sig'))
    return groups, stats, shared_exclusions
