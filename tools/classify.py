from pathlib import Path
import json, re, collections, shutil
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from resolver import Source
from build import snapshot_domains, valid_host
from review import load as load_review, apply_domains
from classification_guard import find_unexplained_shrink, read_canonical_snapshot
import brand_review
import service_map as sm
from additions import (EXTRA, GAME_TAGS, NATIVE_NAMES, MERGE_NATIVE, FOREIGN_CN,
                       DOMESTIC_INLINE_PLATFORMS, DOMESTIC_AI, GLOBAL_AI_ROOTS,
                       NATIVE_PARENT_ENTRIES, DOMESTIC_OVERSEAS_ROOTS, DOMESTIC_BRAND_MEMBERS,
                       SHARED_CLOUD_ROOTS, regional_name)

import os
REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / '.ruleset' / 'registry'
upstream = Path(os.environ['RULESET_DLC_DIR'])
s = Source(upstream / 'data')
requested = json.loads((ROOT / 'requested-services.json').read_text('utf-8'))
approved = json.loads((ROOT / 'primary-approved.json').read_text('utf-8'))
business_catalog = json.loads((ROOT / 'business-catalog.json').read_text('utf-8'))
FUNCTIONAL_CATEGORIES = {item['name']: item['sources'] for item in business_catalog['functional_categories']}
BRANDS = business_catalog['brands']
BRAND_PRODUCTS = business_catalog['products']
BRAND_PRODUCT_TAGS = {tag for item in BRAND_PRODUCTS for tag in item.get('tags', [])}
BRAND_NAMES_BY_TAG = {item['source_tag']: item['name'] for item in BRANDS}
if len(set(BRAND_NAMES_BY_TAG.values())) != len(BRANDS):
    raise RuntimeError('business catalog has duplicate brand names')
if len(BRAND_NAMES_BY_TAG) != len(BRANDS):
    raise RuntimeError('business catalog has duplicate brand source tags')
for tag in BRAND_NAMES_BY_TAG:
    if tag not in s.direct:
        raise RuntimeError(f'brand source tag is missing from the pinned snapshot: {tag}')
for product in BRAND_PRODUCTS:
    missing = sorted(set(product.get('tags', [])) - set(s.direct))
    if missing:
        raise RuntimeError(f'{product["name"]} references missing source tags: {missing}')

# Business expansions share one eligibility check. Keep manual direct decisions,
# regional endpoints and shared hosting outside the new international selectors.
review_decisions = load_review()
reviewed_direct = {r['value'] for r in review_decisions if r['kind'] == 'domain'
                   and r['action'] == 'approve' and r['category'] in {'China-Native', 'Foreign Direct'}}
# Do not turn an international source's shared suffix into a new route for
# a reviewed domestic host (e.g. a mainland Ookla node). Keep narrower nodes.
excluded_roots = {'miniso.com', 'ton.org', 'toncenter.com', 'sc.com', 'onedns.net', 'quantil.com'}
native_ids = s.resolve('geolocation-cn')
for brand in BRANDS:
    excluded_roots.update(brand.get('exclude_roots', []))

def eligible(r, *, global_scope=False):
    if set(r.attrs) & {'ads', 'telemetry'} or r.value == 'ooklaserver.net' or under_roots(r.value, excluded_roots):
        return False
    return global_scope or not (r.id in native_ids or 'cn' in r.attrs or r.value.endswith('.cn') or r.value in reviewed_direct)

managed_domains = snapshot_domains()


def source_ids(brand):
    ids = set(s.resolve(brand['source_tag']))
    for tag in brand.get('exclude_tags', []):
        ids.difference_update(s.resolve(tag))
    return ids


review_records = {b['name']: [s.rules[i] for i in sorted(source_ids(b))]
                  for b in BRANDS if 'reviewed_suffixes' in b}
review_index = brand_review.load()
pending_brand_rules, review_report = brand_review.reconcile(review_index, review_records, managed_domains)
review_hosts = brand_review.exact_facts(review_index, review_records)


def brand_ids(brand):
    ids = source_ids(brand)
    blocked = {s.rules[i].value for i in ids if set(s.rules[i].attrs) & {'ads', 'telemetry'}}
    if 'reviewed_suffixes' in brand:
        roots = set(brand['reviewed_suffixes'])
        if any('.' not in root or not valid_host(brand['name'], root) for root in roots):
            raise RuntimeError(f"Invalid reviewed suffix for {brand['name']}")
        if not brand.get('evidence') or any(not u.startswith('https://') for u in brand['evidence']):
            raise RuntimeError(f"Missing brand evidence: {brand['name']}")
        registered = {key[3] for key, (group, _) in review_index.items()
                      if key[0] == brand['name'] and group['decision'] == 'catalog'}
        if roots != registered:
            raise RuntimeError(f"Review registry differs from {brand['name']} catalog: {sorted(roots ^ registered)}")
        ids = {i for i in ids if s.rules[i].kind == 'domain' and s.rules[i].value in roots}
    # Region is a routing choice, not a reason to lose a known brand domain.
    # A second @cn declaration must not reintroduce the same tagged ad host.
    return {i for i in ids if eligible(s.rules[i], global_scope=True) and s.rules[i].value not in blocked}

def normalize(r):
    if r.kind == 'domain': return ('suffix', r.value)
    if r.kind == 'full': return ('exact', r.value)
    return None

def under_roots(domain, roots):
    return any(domain == root or domain.endswith('.' + root) for root in roots)


SCOPED_FACT_SOURCES = {
    'reviewed-service', 'external-approved', 'manual-review',
    'audited-official-host', 'audited-service-host',
}


def keep_domestic_fact(fact):
    """Keep a fact in a mainland route only when its scope is explicit."""
    kind, value, meta = fact
    source = meta.get('source', '')
    if source not in SCOPED_FACT_SOURCES:
        if kind == 'suffix' and value in SHARED_CLOUD_ROOTS:
            return False
        if under_roots(value, DOMESTIC_OVERSEAS_ROOTS.get(source, ())):
            return False
    return True

def compact(vals):
    suffixes = {x[1] for x in vals if x[0]=='suffix'}
    def covered(domain, include_self=True):
        labels=domain.split('.')
        return any('.'.join(labels[i:]) in suffixes for i in range(0 if include_self else 1,len(labels)))
    keep=sorted(d for d in suffixes if not covered(d,False))
    exact=sorted({x[1] for x in vals if x[0]=='exact' and not covered(x[1])})
    return exact, keep

def facts(ids, source_label=None):
    vals, unsupported = [], []
    for i in sorted(ids):
        r = s.rules[i]; z = normalize(r)
        if z: vals.append((z[0], z[1], {'source': r.source, 'line': r.line, 'raw': r.raw, 'label': source_label or r.source}))
        else: unsupported.append({'source': r.source, 'line': r.line, 'kind': r.kind, 'value': r.value, 'raw': r.raw})
    return vals, unsupported

def select(tags=(), roots=(), mode='all'):
    return s.select(tags=list(tags), domains=list(roots), mode=mode)

def safe(n):
    return re.sub(r'[<>:"/\\|?*]', '-', n).strip().rstrip('.')

def line_text(exact, suffix, policy=None):
    a = [f'DOMAIN,{d}' + (f',{policy}' if policy else '') for d in exact]
    a += [f'DOMAIN-SUFFIX,{d}' + (f',{policy}' if policy else '') for d in suffix]
    return '\n'.join(a) + ('\n' if a else '')

def canonical_text(exact, suffix):
    a = list(exact) + ['+.' + d for d in suffix]
    return '\n'.join(a) + ('\n' if a else '')

def egern_text(exact, suffix):
    # The user requested .list extension; Egern consumes rule-set YAML regardless of filename.
    a = ['domain_set:'] + [f'  - {d}' for d in exact] if exact else []
    if suffix: a += ([''] if a else []) + ['domain_suffix_set:'] + [f'  - {d}' for d in suffix]
    return '\n'.join(a) + ('\n' if a else '')

out = REPO / '.ruleset'
out.mkdir(parents=True, exist_ok=True)
canon = out / 'canonical'; canon.mkdir(exist_ok=True)
previous_canonical = read_canonical_snapshot(canon)

# Fine service facts from the user's 407 requested candidates.
requested_status = []
services = collections.defaultdict(list)
for item in requested:
    original = item['name']; spec = sm.MAP[original]
    ids = select(spec['tags'], spec['domains'], spec['mode'])
    vals, unsupported = facts(ids)
    if not ids and original not in sm.EXCLUDE:
        for d in spec['domains']:
            if '/' not in d and d in approved:
                for host in approved[d]['hosts']:
                    vals.append(('exact', host, {'source':'audited-official-host','url':approved[d]['evidence_url']}))
    if original in sm.EXCLUDE: vals = []
    output_name = regional_name(spec['name'])
    services[(item['category'].replace('-', ' '), output_name)].extend(vals)
    if original in sm.EXCLUDE: disposition = 'excluded/held: ' + sm.EXCLUDE[original]
    elif vals: disposition = 'generated'
    elif unsupported: disposition = 'unsupported-only'
    else: disposition = 'no source/seed'
    requested_status.append({'category': item['category'].replace('-', ' '), 'requested_name': original, 'output_name': output_name, 'status': disposition, 'upstream_records': len(ids), 'portable_rules': len(vals), 'unsupported_records': len(unsupported), 'unsupported_preview': unsupported[:100]})

# Add explicit services identified from the upstream category files and follow-up requirements.
added_status = []
for cat, entries in EXTRA.items():
    for name, tags, roots, mode in entries:
        ids = select(tags, roots, mode); vals, unsupported = facts(ids)
        # source roots that have no matching record can still be accepted only if a prior
        # official-host observation passed; no guessed domains are inserted here.
        if not vals:
            for d in roots:
                if d in approved:
                    for host in approved[d]['hosts']:
                        vals.append(('exact', host, {'source':'audited-official-host','url':approved[d]['evidence_url']}))
        services[(cat, name)].extend(vals)
        added_status.append({'category':cat,'requested_name':name,'output_name':name,'status':'generated' if vals else ('unsupported-only' if unsupported else 'no source/seed'),'upstream_records':len(ids),'portable_rules':len(vals),'unsupported_records':len(unsupported),'unsupported_preview':unsupported[:50]})
for tag, name in GAME_TAGS.items():
    ids = select([tag], [], 'intl'); vals, unsupported = facts(ids)
    services[('Games Intl', name)].extend(vals)
    added_status.append({'category':'Games Intl','requested_name':name,'output_name':name,'status':'generated' if vals else ('unsupported-only' if unsupported else 'no source/seed'),'upstream_records':len(ids),'portable_rules':len(vals),'unsupported_records':len(unsupported),'unsupported_preview':unsupported[:20]})

# Explicitly approved supplementary facts are merged as additive records only.
# They never replace or subtract V2Fly facts, and their source/commit remains auditable.
external_approved_path = REPO / '.ruleset' / 'registry' / 'external-approved.json'
external_approved = json.loads(external_approved_path.read_text('utf-8')) if external_approved_path.exists() else []
external_status = []
for item in external_approved:
    if item.get('kind') not in {'exact', 'suffix'} or not item.get('value'):
        raise RuntimeError(f'invalid external-approved record: {item!r}')
    value = item['value'].lower().rstrip('.')
    evidence = {
        'source': 'external-approved',
        'repository': item.get('repository'),
        'commit': item.get('commit'),
        'source_file': item.get('source_file'),
        'url': item.get('evidence_url'),
        'decision': item.get('decision'),
    }
    services[(item['category'], item['name'])].append((item['kind'], value, evidence))
    external_status.append({**item, 'normalized_value': value, 'status': 'merged-additively'})

# Expand every supported upstream category into auditable service details and aggregates.
# Source categories signal membership, not independent proof of ownership.
CATEGORY_SOURCES = {
    'AI Intl': ['category-ai-!cn'],
    'Games Intl': ['category-games-!cn'],
    'News Intl': ['category-media'],
    'Media Intl': ['category-entertainment', 'category-entertainment-ru'],
    'Social Intl': ['category-social-media-!cn'],
    'Crypto': ['category-cryptocurrency'],
    'Banks': sorted(n for n in s.direct if n.startswith('category-bank-') and n != 'category-bank-cn'),
}
CATEGORY_SOURCES.update(FUNCTIONAL_CATEGORIES)
CATEGORY_NAMES = list(CATEGORY_SOURCES) + ['Payments Intl']
CATEGORY_RULES = {}
CATEGORY_MANUAL_MEMBERS = {'Games Intl': {'bahamut'}}
CATEGORY_INLINE = collections.defaultdict(list)
TAG_CATEGORIES = collections.defaultdict(set)
TAG_REGIONS = collections.defaultdict(set)
for category, source_names in CATEGORY_SOURCES.items():
    ids = set().union(*(s.resolve(n) for n in source_names))
    if category in FUNCTIONAL_CATEGORIES:
        ids = {rid for rid in ids if eligible(s.rules[rid])}
    else:
        ids = {rid for rid in ids if 'cn' not in s.rules[rid].attrs}
    CATEGORY_RULES[category] = ids
    for manual_tag in CATEGORY_MANUAL_MEMBERS.get(category, set()):
        if manual_tag in s.direct: CATEGORY_RULES[category].update(s.resolve(manual_tag))
    for rid in ids:
        rule = s.rules[rid]
        tag = rule.source
        if tag in source_names or tag.startswith(('category-', 'geolocation-')):
            continue
        TAG_CATEGORIES[tag].add(category)
        if category == 'Banks':
            for source_name in source_names:
                if rid in s.resolve(source_name):
                    region = source_name.removeprefix('category-bank-').upper()
                    if region != 'CN': TAG_REGIONS[tag].add(region)
    # Preserve inline category entries that have no named service file.
    inline_ids = {rid for rid in ids if s.rules[rid].source.startswith('category-')}
    inline_values, inline_unsupported = facts(inline_ids, 'upstream-category-inline')
    CATEGORY_INLINE[category].extend(inline_values)
    if inline_unsupported:
        added_status.append({'category': category, 'requested_name': 'unnamed category members',
                             'output_name': category, 'status': 'unsupported-only',
                             'upstream_records': len(inline_ids), 'portable_rules': len(inline_values),
                             'unsupported_records': len(inline_unsupported),
                             'unsupported_preview': inline_unsupported[:30]})

# Record which upstream tags each explicit service mapping truly covers. Empty or
# unsupported selectors remain uncovered and are filled by the category expansion below.
covered_tag_categories = collections.defaultdict(set)
tag_display_names = {}
auto_generated_tags = set()
for item in requested:
    spec = sm.MAP[item['name']]
    category = item['category'].replace('-', ' ')
    status = next((x for x in requested_status if x['requested_name'] == item['name']), {})
    if status.get('portable_rules', 0):
        for tag in spec.get('tags', []):
            covered_tag_categories[tag].add(category)
            tag_display_names.setdefault(tag, regional_name(spec['name']))
for category, entries in EXTRA.items():
    for name, tags, roots, mode in entries:
        ids = select(tags, roots, mode)
        vals, _ = facts(ids)
        if vals:
            for tag in tags:
                covered_tag_categories[tag].add(category)
                tag_display_names.setdefault(tag, regional_name(name))
for tag, name in GAME_TAGS.items():
    ids = select([tag], [], 'intl')
    vals, _ = facts(ids)
    if vals:
        covered_tag_categories[tag].add('Games Intl')
        tag_display_names.setdefault(tag, regional_name(name))

def official_hosts(product, name):
    for host in product.get('hosts', []):
        kind, value = host.get('kind'), host.get('value', '').lower().rstrip('.')
        if kind not in {'exact', 'suffix'} or not valid_host(name, value):
            raise RuntimeError(f'{name} has an invalid official host selector: {host}')
        evidence_url = host.get('evidence_url', product.get('evidence_url', ''))
        if not evidence_url.startswith('https://'):
            raise RuntimeError(f'{name} has a host selector without HTTPS evidence')
        source = 'audited-service-host' if name == 'iMessage' else 'audited-official-host'
        yield kind, value, {'source': source, 'url': evidence_url, 'note': product.get('evidence_note', ''),
                            'required_allowlist': bool(host.get('allow_when_blocking')),
                            'preserve_in_brand': bool(host.get('preserve_in_brand'))}


# Brand-specific rules use pinned upstream service tags where available. A small
# number of Google product entry hosts come from the documented official network
# requirements; they remain exact, auditable facts rather than inferred roots.
brand_product_names = collections.defaultdict(set)
product_status = []
for product in BRAND_PRODUCTS:
    name = regional_name(product['name'])
    brand = product['brand']
    if brand not in BRAND_NAMES_BY_TAG.values():
        raise RuntimeError(f'{name} references an unknown brand: {brand}')
    ids = select(product.get('tags', []), mode='intl')
    if product.get('domains'):
        brand_tag = next(b['source_tag'] for b in BRANDS if b['name'] == brand)
        ids.update(i for i in s.resolve(brand_tag) if under_roots(s.rules[i].value, product['domains']))
    ids = {i for i in ids if eligible(s.rules[i], global_scope=product.get('include_regional_domains', False))}
    vals, unsupported = facts(ids)
    vals.extend(official_hosts(product, name))
    vals.extend(review_hosts.get(name, []))
    if not vals:
        raise RuntimeError(f'{name} has no portable source records')
    services[('Brand Services', name)].extend(vals)
    for category in product.get('categories', []):
        if category not in CATEGORY_NAMES:
            raise RuntimeError(f'{name}: unknown category {category}')
        services[(category, name)].extend(vals)
    brand_product_names[brand].add(name)
    for tag in product.get('tags', []):
        tag_display_names.setdefault(tag, name)
    product_status.append({'brand': brand, 'name': name, 'source_tags': product.get('tags', []),
                           'upstream_records': len(ids), 'portable_rules': len(vals),
                           'unsupported_records': len(unsupported),
                           'official_hosts': product.get('hosts', []),
                           'evidence_url': product.get('evidence_url')})

# A multi-service brand is not itself a single routing purpose. Select services
# before building aggregates, using the very same facts as the brand bundle.
brand_inputs = {}
for brand in BRANDS:
    name = brand['name']
    ids = brand_ids(brand)
    vals, unsupported = facts(ids)
    vals.extend(official_hosts(brand, name))
    if name == 'Google':
        from service_policy import google_region_facts
        vals.extend(google_region_facts())
    vals.extend(review_hosts.get(name, []))
    brand_inputs[name] = ids, vals, unsupported
    for category, hosts in brand.get('purposes', {}).items():
        selected = [v for v in vals if v[1] in hosts]
        if category not in CATEGORY_NAMES or {v[1] for v in selected} != set(hosts):
            raise RuntimeError(f'Unknown or missing {name} service for {category}: {hosts}')
        CATEGORY_INLINE[category].extend(selected)

# Zoom Meetings endpoints belong to Communication. Keep the regional route
# separately selectable, just as for other international service categories.
zoom_meetings, _ = facts(i for i in s.resolve('zoom') if eligible(s.rules[i]))
CATEGORY_INLINE['Communication'].extend(zoom_meetings)

# Keep curated primary memberships while reusing only records actually included
# by each functional category. Never infer ownership from a category alone.
CATEGORY_OVERRIDES = {
    'bahamut': {'Games Intl', 'Media Intl'},
    'tiktok': {'Media Intl'},
}
# Some upstream category files include a broad service tag whose fine bundle
# contains extra products, blocker endpoints or review candidates. Keep the
# category's own source records in the aggregate without treating the broad
# bundle as a full category member. PayPal is the current audited example: its
# Finance category is narrower than the complete PayPal/Payments subscription.
CATEGORY_INLINE_ONLY = {
    'Finance': {'paypal'},
}
TAG_NAMES = {'bytedance-ai-!cn':'ByteDance AI Intl','comfy-ui-launcher':'ComfyUI Launcher',
             '2kgames':'2K Games','activision-blizzard':'Activision Blizzard','artstation':'ArtStation',
             'misskey-universe':'Misskey Universe','ok':'OK','bitflyer':'bitFlyer','zb':'ZB',
             'bahamut':'Bahamut','bbc':'BBC','ap':'Associated Press','afp':'AFP','c-span':'C-SPAN',
             'npr':'NPR','nhk':'NHK','wsj':'The Wall Street Journal','ft':'Financial Times','kucoin':'KuCoin','dmm':'DMM'}
TAG_NAMES.update({
    'google-trust-services': 'Google Trust Services', 'amazontrust': 'Amazon Trust',
    # The reviewed group.softbank endpoint is a standalone corporate site.
    # The upstream softbank tag is a Finance category and must keep a separate
    # output name so route categories cannot collide on case-insensitive filesystems.
    'softbank': 'SoftBank Finance',
    'microsoft-pki': 'Microsoft PKI', 'cloudflare-ipfs': 'Cloudflare IPFS',
    'ookla-speedtest': 'Ookla Speedtest', 'openspeedtest': 'OpenSpeedTest',
    'ipip': 'IPIP Intl', 'teamviewer': 'TeamViewer', 'apkmirror': 'APKMirror', 'apkpure': 'APKPure',
    'apkcombo': 'APKCombo', 'librewolf': 'LibreWolf', 'test-ipv6': 'Test IPv6',
    'archivetoday': 'Archive.today', 'nodeseek': 'NodeSeek', 'linuxdo': 'Linux DO',
    'ibkr': 'IBKR', 'eset': 'ESET', 'noip': 'No-IP', 'letsencrypt': "Let's Encrypt",
    'jsdelivr': 'jsDelivr', 'openstreetmap': 'OpenStreetMap', 'f-droid': 'F-Droid',
    'ieee': 'IEEE', 'nist': 'NIST', 'xda': 'XDA', 'hsbc': 'HSBC', 'torproject': 'Tor Project',
    **BRAND_NAMES_BY_TAG,
})
for tag, inferred in sorted(TAG_CATEGORIES.items()):
    for category, inline_tags in CATEGORY_INLINE_ONLY.items():
        if tag not in inline_tags or category not in inferred:
            continue
        picked = set(s.resolve(tag)) & CATEGORY_RULES[category]
        vals, unsupported = facts(picked)
        CATEGORY_INLINE[category].extend(vals)
        covered_tag_categories[tag].add(category)
        if unsupported:
            added_status.append({'category': category, 'requested_name': tag,
                                 'output_name': category, 'status': 'generated-with-unsupported-records',
                                 'upstream_records': len(picked), 'portable_rules': len(vals),
                                 'unsupported_records': len(unsupported),
                                 'unsupported_preview': unsupported[:20],
                                 'discovery': 'source-category inline member'})
    explicit = covered_tag_categories.get(tag, set())
    if BRAND_NAMES_BY_TAG.get(tag) in pending_brand_rules:
        continue  # Reviewed multi-service tags use only the selected purposes above.
    if tag in CATEGORY_OVERRIDES:
        assigned = CATEGORY_OVERRIDES[tag]
    elif explicit:
        assigned = explicit
    else:
        strong = inferred & {'AI Intl', 'Games Intl', 'Social Intl', 'Crypto', 'Banks'}
        assigned = strong or inferred
    assigned = assigned | (inferred & FUNCTIONAL_CATEGORIES.keys())
    ids = set(s.resolve(tag))
    for category in sorted(assigned):
        if category not in CATEGORY_RULES:
            continue
        if category in covered_tag_categories.get(tag, set()):
            continue
        picked = ids & CATEGORY_RULES[category]
        vals, unsupported = facts(picked)
        if not vals:
            added_status.append({'category': category, 'requested_name': tag,
                                 'output_name': tag_display_names.get(tag, TAG_NAMES.get(tag, tag.replace('-', ' ').title())),
                                 'status': 'unsupported-only' if unsupported else 'no-source-facts',
                                 'upstream_records': len(picked), 'portable_rules': 0,
                                 'unsupported_records': len(unsupported), 'unsupported_preview': unsupported[:20]})
            continue
        name = tag_display_names.get(tag, TAG_NAMES.get(tag, tag.replace('-', ' ').title()))
        regions = TAG_REGIONS.get(tag, set()) if 'Banks' in assigned else set()
        if len(regions) == 1 and not name.endswith(' ' + next(iter(regions))):
            name = name + ' ' + next(iter(regions))
        name = regional_name(name)
        if category in FUNCTIONAL_CATEGORIES and (explicit or tag in BRAND_NAMES_BY_TAG):
            # A partial include must not widen a curated detail or leak its other
            # records into this purpose. The membership still drives IP aggregation.
            CATEGORY_INLINE[category].extend(vals)
            services.setdefault((category, name), [])
        else:
            services[(category, name)].extend(vals)
        tag_display_names.setdefault(tag, name)
        auto_generated_tags.add(tag)
        added_status.append({'category': category, 'requested_name': tag, 'output_name': name,
                             'status': 'generated', 'upstream_records': len(picked),
                             'portable_rules': len(vals), 'unsupported_records': len(unsupported),
                             'unsupported_preview': unsupported[:20], 'discovery': 'source-category member'})

# China baseline and named domestic fine rules.
cn_ids = native_ids
cnvals, cnunsupported = facts(cn_ids)
# Foreign Direct is explicitly scoped to verified foreign brands' mainland records.
fd_services = collections.defaultdict(list); fd_evidence=[]; fd_unsupported=[]
for name, spec in FOREIGN_CN.items():
    if spec.get('roots'):
        ids = select([], spec['roots'], 'all')
        # root selectors may pick child records but all are intentionally named roots.
    else:
        ids = set()
        for tag in spec.get('tags', []): ids.update(s.resolve(tag) if tag in s.direct else set())
    picked=[]
    for i in sorted(ids):
        r=s.rules[i]
        if not spec.get('all') and not spec.get('roots') and 'cn' not in r.attrs: continue
        if spec.get('cn_suffix_only'):
            z=normalize(r)
            if not z or not z[1].endswith('.cn'): continue
        picked.append(i)
    vals, uns = facts(picked, name)
    fd_services[name].extend(vals); fd_unsupported.extend(uns); fd_evidence.append({'name':name,'evidence':spec['evidence'],'portable_rules':len(vals)})
# Keep the upstream record for each exception. A broad international suffix
# still needs the CN subscription ahead of it in a first-match client.
from regional import add_mainland
mainland_report = add_mainland(s, BRANDS, fd_services, facts)
for service, hosts in review_hosts.items():
    if service.endswith(' CN'):
        fd_services[service].extend(hosts)
# These App Store hosts are exact upstream `itunes` records marked `@cn`.
# Keep the regional route narrow: do not promote the entire `itunes.apple.com`
# suffix or the whole App Store product into Apple CN.
APPLE_STORE_CN_HOSTS = {
    'sandbox.itunes.apple.com', 'bag.itunes.apple.com',
    'play.itunes.apple.com', 'fpinit.itunes.apple.com',
}
apple_store_cn_ids = {rid for rid in s.resolve('itunes')
                      if s.rules[rid].value in APPLE_STORE_CN_HOSTS
                      and 'cn' in s.rules[rid].attrs}
for rid in sorted(apple_store_cn_ids):
    (fact,), _ = facts([rid], 'Apple CN')
    if not s.rules[rid].value.endswith('.cn'):
        fact = ('exact', s.rules[rid].value, fact[2])
    fd_services['Apple CN'].append(fact)
# The China production gateway is explicitly listed by Apple alongside the global gateway.
for product in BRAND_PRODUCTS:
    if product['name'] == 'Apple Pay':
        fd_services['Apple CN'].extend(v for v in services[('Brand Services', 'Apple Pay')]
                                       if v[1] == 'cn-apple-pay-gateway.apple.com')
foreign_flat=[x for vals in fd_services.values() for x in vals]
foreign_keys={(x[0],x[1]) for x in foreign_flat}
cn_native=[x for x in cnvals if (x[0],x[1]) not in foreign_keys
           and not under_roots(x[1], GLOBAL_AI_ROOTS) and keep_domestic_fact(x)]
# Do not silently turn the full category-cn-expat into domestic direct; it is an
# international-service source and is already used by explicit international selectors.

# Domestic fine rules: all named source tags with facts in geolocation-cn, plus selected inline groups.
cn_fine = collections.defaultdict(list)
foreign_source_tags = {tag for spec in FOREIGN_CN.values() for tag in spec.get('tags', [])}
closure = s.closure('geolocation-cn')
for tag in sorted(closure):
    if tag.startswith('category-') or tag.startswith('geolocation-') or tag not in s.direct or tag in foreign_source_tags: continue
    ids=set(s.resolve(tag)) & set(cn_ids)
    vals, uns = facts(ids, NATIVE_NAMES.get(tag, tag))
    vals=[v for v in vals if (v[0],v[1]) not in foreign_keys
          and not under_roots(v[1], GLOBAL_AI_ROOTS) and keep_domestic_fact(v)]
    if vals:
        name = NATIVE_NAMES.get(MERGE_NATIVE.get(tag, tag), NATIVE_NAMES.get(tag, tag))
        cn_fine[name].extend(vals)
for name, roots in DOMESTIC_INLINE_PLATFORMS.items():
    ids=select([],roots,'all'); vals,_=facts(set(ids)&set(cn_ids),name)
    # A verified parent establishes these explicitly named narrower product roots.
    # Do not invent siblings or expand a public-cloud tenant namespace.
    for root in roots:
        for parent, review in NATIVE_PARENT_ENTRIES.items():
            if not root.endswith('.'+parent): continue
            origins=[v for v in cnvals if v[:2]==('suffix',parent)
                     and v[2].get('source')==review['source']]
            vals.extend(('suffix',root,{**v[2],'label':name,'selected_root':root,
                                        'evidence':review['evidence']}) for v in origins)
    vals=[v for v in vals if (v[0],v[1]) not in foreign_keys
          and not under_roots(v[1], GLOBAL_AI_ROOTS) and keep_domestic_fact(v)]
    if vals: cn_fine[name].extend(vals)

# Promote verified China-AI source domains into auditable provider-level rules.
# The category itself is not a fine rule; source-listed roots are grouped only by reviewed product names.
ai_cn_ids=set(s.resolve('category-ai-cn'))
for name, roots in DOMESTIC_AI.items():
    ids=set(select([], roots, 'all')) & ai_cn_ids
    vals, unsupported=facts(ids, name)
    vals=[v for v in vals if not under_roots(v[1], GLOBAL_AI_ROOTS) and keep_domestic_fact(v)]
    if vals: cn_fine[name].extend(vals)
    added_status.append({'category':'China-Native','requested_name':name,'output_name':name,
                         'status':'generated' if vals else ('unsupported-only' if unsupported else 'no source/seed'),
                         'upstream_records':len(ids),'portable_rules':len(vals),
                         'unsupported_records':len(unsupported),'unsupported_preview':unsupported[:50]})

# Region conflict cleaning. Existing positive-only suffix formats cannot express exclusions.
# TON blockchain endpoints are not Telegram messenger routing facts.
services[('Social Intl','Telegram')]=[v for v in services[('Social Intl','Telegram')] if v[1] not in {'ton.org','toncenter.com'}]
# Disney's upstream label includes theme parks, news and retail. Select the streaming provider.
disney_roots={'disneyplus.com','disney-plus.net','disneyaccount.com','disneystreaming.com','disneysubscription.com','dssott.com','streamingdisney.net','disneyplus.bn5x.net'}
services[('Media Intl','Disney Plus')]=[v for v in services[('Media Intl','Disney Plus')] if v[1] in disney_roots or any(v[1].endswith('.'+d) for d in disney_roots)]
# Keep named category members traceable instead of silently dropping them when an
# upstream service uses a shared brand root. A category file may intentionally
# contain mixed-purpose endpoints; the safe behavior is to publish the matched
# records and preserve the overlap in the audit report, not to turn the named
# service into an empty artifact. Category-specific refinements can be added later
# without losing the upstream seed.
services[('Media Intl','DMM')]=[v for v in services[('Media Intl','DMM')] if v[1] not in {'dmm.com','dmm.co.jp'}]
services[('Media Intl','TuneIn')]=[]
for row in requested_status:
    if row['output_name'] in {'DMM','TuneIn'}:
        row['status']='excluded/held: broad platform includes other categories; dedicated media-only endpoint evidence required'
# Keep only the bank host, not its parent insurance group.
services[('Banks','ZA Bank')]=[v for v in services[('Banks','ZA Bank')] if v[1] != 'za.group']
services[('Banks','JPMorgan Chase')]=[v for v in services[('Banks','JPMorgan Chase')] if v[1] != 'jpmorganchase.com']
# Cross-border payment/group and global bank roots may include mainland businesses.
for cat,name in [('Banks','Deutsche Bank'),('Banks','Scotiabank')]:
    services[(cat,name)]=[]
    for row in requested_status:
        if row['output_name']==name: row['status']='excluded/held: shared global root may include mainland operations; needs regional endpoints'
# Apply the explicitly reviewed regional split before overlap checks.
for key in list(services):
    cleaned=[]
    for value in services[key]:
        kind,domain,evidence=value
        if domain in {'zhipuai.cn','zhipucn.com'}: continue
        if domain=='z.ai': kind='exact'
        cleaned.append((kind,domain,evidence))
    services[key]=cleaned
user_evidence={'source':'user-reviewed-business-split','reviewed_at':'2026-12-11',
               'note':'Z.ai international landing host; Zchat, ZhipuAI, BigModel and ChatGLM mainland business'}
for domain in ['zhipuai.cn','bigmodel.cn','chatglm.cn']:
    fact=('suffix',domain,user_evidence)
    cn_fine['Zhipu'].append(fact)
    cn_native.append(fact)
zchat=('exact','zchat.z.ai',user_evidence)
cn_fine['Zhipu'].append(zchat)
cn_native.append(zchat)
expat_values,_=facts(s.resolve('category-cn-expat'))
intl_values=[v for (cat,n), vs in services.items() for v in vs] + expat_values
intl_suffixes={v[1] for v in intl_values if v[0]=='suffix'}
intl_exacts={v[1] for v in intl_values if v[0]=='exact'}
region_conflicts=[]
def overlap_with_foreign(kind,domain):
    labels=domain.split('.')
    for i in range(len(labels)):
        parent='.'.join(labels[i:])
        if parent in intl_suffixes: return parent
    if domain in intl_exacts: return domain
    if kind=='suffix':
        for x in sorted(intl_suffixes | intl_exacts):
            if x.endswith('.'+domain): return x
    return None
def raw_attrs(fact):
    return {part[1:] for part in fact[2].get('raw', '').split() if part.startswith('@')}

def explicit_cn_exception(fact, parent):
    # Permit only an exact host explicitly tagged @cn when the same upstream
    # source marks its covering suffix @!cn. Keep the overlap auditable: clients
    # must apply the exact direct rule before the broader international suffix.
    if fact[0] != 'exact' or 'cn' not in raw_attrs(fact): return False
    source = fact[2].get('source')
    return any(other[0] == 'suffix' and other[1] == parent
               and other[2].get('source') == source and '!cn' in raw_attrs(other)
               for other in intl_values)

native_safe=[]
held_native=set()
region_exceptions=[]
for fact in cn_native:
    hit=overlap_with_foreign(fact[0],fact[1])
    reviewed_parent = NATIVE_PARENT_ENTRIES.get(fact[1], {})
    if (hit and fact[0]=='suffix' and fact[2].get('source')==reviewed_parent.get('source')
            and hit.endswith('.'+fact[1])):
        region_exceptions.append({'side':'China-Native','kind':fact[0],'value':fact[1],
                                  'upstream_non_cn_scope':hit,
                                  'action':'retain reviewed mainland parent; overseas children must take precedence and pass overlap-policy checks',
                                  'evidence':reviewed_parent['evidence'],'source':fact[2]})
        native_safe.append(fact)
    elif hit and explicit_cn_exception(fact, hit):
        region_exceptions.append({'side':'China-Native','kind':fact[0],'value':fact[1],
                                  'upstream_non_cn_scope':hit,
                                  'action':'allow only this explicit @cn exact host; do not broaden it to a suffix or infer other mainland hosts',
                                  'source':fact[2]})
        native_safe.append(fact)
    elif hit:
        held_native.add((fact[0],fact[1]))
        region_conflicts.append({'side':'China-Native','kind':fact[0],'value':fact[1],'conflicting_international':hit,'action':'held; no broadened or invented replacement','source':fact[2]})
    else: native_safe.append(fact)
cn_native=native_safe
for name in list(cn_fine):
    cn_fine[name]=[v for v in cn_fine[name] if (v[0],v[1]) not in held_native]
# The mainland source contains foreign access points too; those without an explicit business
# rule stay visible as source candidates rather than being equated with company nationality.

# Consolidate every actual output name. International aggregates are unions of their fine facts.
all_facts = collections.defaultdict(list)
for key, vals in services.items(): all_facts[key[1]].extend(vals)
for cat in CATEGORY_NAMES:
    all_facts[cat] = ([v for (c,n), vals in services.items() if c == cat for v in vals] + CATEGORY_INLINE.get(cat, []))
for name, vals in cn_fine.items(): all_facts[name].extend(vals)
for name, vals in fd_services.items(): all_facts[name].extend(vals)
all_facts['China-Native'] = cn_native
all_facts['Foreign Direct'] = foreign_flat
all_facts['China'] = cn_native + foreign_flat

# Apply regional ISO suffix aliases after all source routes have been merged, so
# requested services, inferred source tags and supplemental entries use one name.
regional_facts = collections.defaultdict(list)
for name, vals in all_facts.items():
    regional_facts[regional_name(name)].extend(vals)
all_facts = regional_facts

# Accountable manifest: fine services, aggregates, domestic fine services.
manifest=[]
current_canonical = {}
category_by_name=collections.defaultdict(set)
for (cat, name), vals in services.items():
    if vals or not all_facts.get(name) or cat in FUNCTIONAL_CATEGORIES:
        category_by_name[name].add(cat)
for cat in CATEGORY_NAMES: category_by_name[cat].add(cat)
for brand in BRANDS: category_by_name[brand['name']].add('Brand Bundles')
for product in BRAND_PRODUCTS: category_by_name[regional_name(product['name'])].add('Brand Services')
for name in cn_fine: category_by_name[name].add('China-Native')
for name in fd_services: category_by_name[name].add('Foreign Direct')
for name in ['China-Native','Foreign Direct','China']:
    category_by_name[name].add('Domestic aggregate')
    category_by_name[name].add(name)
regional_categories = collections.defaultdict(set)
for name, cats in category_by_name.items():
    regional_categories[regional_name(name)].update(cats)
category_by_name = regional_categories

# Explicit human decisions enter the same canonical source as upstream facts.
apply_domains(all_facts, category_by_name, review_decisions)
from service_policy import add_verified_hosts
add_verified_hosts(all_facts)
for brand, members in DOMESTIC_BRAND_MEMBERS.items():
    missing = [member for member in members if not all_facts.get(member)]
    if not all_facts.get(brand) or missing:
        raise RuntimeError(f'{brand} brand bundle has missing reviewed members: {missing}')
    for member in members:
        all_facts[brand].extend(all_facts[member])
from service_policy import route, check_migrations, retire_services, previous_publication, REVIEWED_DOMESTIC_CLOUD_HOSTS
route(all_facts, category_by_name, requested_status)
brand_reports = []
brand_anchors = {}
for brand in BRANDS:
    name, root_tag = brand['name'], brand['source_tag']
    ids, vals, unsupported = brand_inputs[name]
    members = set(brand.get('members', [])) | brand_product_names[name]
    # Region rules stay independently routable, even when covered by a global subscription.
    regions = set(brand.get('regional_members', []))
    if name + ' CN' in fd_services:
        regions.add(name + ' CN')
    members.update(regions)
    missing_members = sorted(member for member in members if not all_facts.get(member))
    if missing_members:
        raise RuntimeError(f'{name} brand bundle references missing product rules: {missing_members}')
    for member in sorted(members):
        vals.extend(all_facts[member])
    if name == 'Apple':
        from apns import load as load_apns
        push = load_apns()
        for source_kind, kind in [('DOMAIN', 'exact'), ('DOMAIN-SUFFIX', 'suffix')]:
            vals.extend((kind, host, {'source': 'apns.txt', 'preserve_in_brand': True})
                        for host in sorted(push[source_kind]))
        members.add('APNs')
    brand_anchors[name] = {
        'exact': {value for kind, value, metadata in vals
                  if kind == 'exact' and metadata.get('preserve_in_brand')},
        'suffix': {value for kind, value, metadata in vals
                   if kind == 'suffix' and metadata.get('preserve_in_brand')},
    }
    if not vals:
        raise RuntimeError(f'{name} brand bundle has no portable source records')
    all_facts[name] = vals
    represented = {v[2]['source'] for member in members for v in all_facts.get(member, [])}
    candidates = sorted(child for child, _, _ in s.includes[root_tag]
                        if child not in represented and ids.intersection(s.resolve(child)))
    brand_reports.append({'name': name, 'source_tag': root_tag, 'source_records': len(ids),
                          'product_candidates': candidates, 'regional_members': sorted(regions),
                          'unsupported_records': len(unsupported), 'unsupported': unsupported, 'products': sorted(members)})
company_tags = {child for child, _, _ in s.includes['category-companies']}
coverage = {'brands': brand_reports, 'brand_review': review_report, 'unreviewed_brand_rules': pending_brand_rules, 'company_tags': sorted(company_tags),
            'brand_candidates': sorted(company_tags - BRAND_NAMES_BY_TAG.keys()),
            'category_candidates': sorted(t for t in s.direct if t.startswith('category-')
                                          and t != 'category-stun' and not any(t in names for names in CATEGORY_SOURCES.values()))}
(out / 'brand-coverage.json').write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

from routing_quality import screen
retire_services(all_facts)
screen(all_facts, previous_canonical, review_decisions, brand_reports)

pending_canonical = {}
for name, vals in sorted(all_facts.items()):
    exact,suffix=compact(vals)
    if name in ('China-Native', 'China'):
        # Build drops shared cloud suffixes. They cannot stand in for a reviewed tenant.
        tenants = {host for kind, host, _ in vals if kind == 'exact' and host in REVIEWED_DOMESTIC_CLOUD_HOSTS}
        exact = sorted(set(exact) | tenants)
    # Preserve explicitly documented regional endpoints even inside broader brand scopes.
    storage = {host for kind, host, meta in vals if meta['source'] == 'reviewed-storage'}
    if storage:
        brand_anchors.setdefault(name, {'exact': set(), 'suffix': set()})['suffix'].update(storage)
    if name in brand_anchors:
        # Keep small, evidence-backed exact and suffix anchors visible in the
        # aggregate brand file even when a broader parent also covers them.
        exact = sorted(set(exact) | brand_anchors[name]['exact'])
        suffix = sorted(set(suffix) | brand_anchors[name]['suffix'])
    p=canon/(safe(name)+'.canonical.txt')
    pending_canonical[p.name] = line_text(exact, suffix).encode('utf-8')
    current_canonical[p.name] = {('exact', value) for value in exact} | {('suffix', value) for value in suffix}
    manifest_row = {'name':name,'categories':sorted(category_by_name[name]),
                    'exact':len(exact),'suffix':len(suffix),
                    'domain_rules':len(exact)+len(suffix),
                    'path':p.relative_to(out).as_posix() if p else None,
                    'status':'generated' if exact or suffix else 'empty-no-facts'}
    anchors = brand_anchors.get(name, {})
    if anchors.get('exact'):
        manifest_row['preserve_exact'] = sorted(anchors['exact'])
    if anchors.get('suffix'):
        manifest_row['preserve_suffix'] = sorted(anchors['suffix'])
    manifest.append(manifest_row)

# Validate client-safe output names before writing any canonical file so a
# naming collision cannot leave a partially updated classification snapshot.
folded_names={}
for row in manifest:
    folded=safe(row['name']).casefold()
    previous=folded_names.get(folded)
    if previous and previous != row['name']:
        raise RuntimeError(f'case-insensitive output-name collision: {previous!r} vs {row["name"]!r}')
    folded_names[folded]=row['name']

# Never publish a silent shrink.  A source deletion or an overly broad classifier
# change must be explicitly reviewed before a named ruleset can lose facts.
changes = find_unexplained_shrink(previous_canonical, current_canonical)
migrations = json.loads((ROOT/'scope-migrations.json').read_text('utf-8'))
shrink_report = check_migrations(changes, current_canonical, migrations, previous_v2fly=previous_publication())
(out / 'classification-shrink-report.json').write_text(
    json.dumps({'status': 'blocked' if shrink_report else 'passed',
                'removed_files': len(shrink_report),
                'removed_facts': sum(item['removed_count'] for item in shrink_report),
                'items': shrink_report}, ensure_ascii=False, indent=2) + '\n',
    encoding='utf-8', newline='\n',
)
if shrink_report:
    for entry in shrink_report[:12]:
        sample = ', '.join(f"{r['kind']}:{r['value']}" for r in entry['removed'][:5])
        print(f"Blocked {entry['file']} ({entry['removed_count']} removals): {sample}", file=sys.stderr)
    raise RuntimeError('classification would remove existing canonical facts; see .ruleset/classification-shrink-report.json')
for filename, content in pending_canonical.items():
    (canon / filename).write_bytes(content)


(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8', newline='\n')
expected_canonical={row['path'].split('/',1)[1] for row in manifest}
for stale in canon.glob('*.canonical.txt'):
    if stale.name not in expected_canonical: stale.unlink()
(out/'all-facts.json').write_text(json.dumps(all_facts,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8', newline='\n')
cn_source_tags={s.rules[rid].source for rid in cn_ids if not s.rules[rid].source.startswith(('category-', 'geolocation-'))}
source_dispositions=[]
v2fly_lock = json.loads((REPO / '.ruleset' / 'cache' / 'v2fly' / 'lock.json').read_text('utf-8'))
def line_ranges(values):
    values = sorted(set(values))
    if not values:
        return []
    ranges = []
    start = previous = values[0]
    for value in values[1:]:
        if value == previous + 1:
            previous = value
            continue
        ranges.append(str(start) if start == previous else f'{start}-{previous}')
        start = previous = value
    ranges.append(str(start) if start == previous else f'{start}-{previous}')
    return ranges
for tag in sorted(s.direct):
    categories = set(TAG_CATEGORIES.get(tag, set()))
    categories.update(covered_tag_categories.get(tag, set()))
    if tag in BRAND_PRODUCT_TAGS:
        categories.add('Brand Services')
    output_names = set()
    if tag in tag_display_names:
        output_names.add(regional_name(tag_display_names[tag]))
    if tag in TAG_NAMES:
        output_names.add(regional_name(TAG_NAMES[tag]))
    if tag in foreign_source_tags:
        for name, spec in FOREIGN_CN.items():
            if tag in spec.get('tags', []): output_names.add(regional_name(name))
    if tag in cn_source_tags and not tag.startswith(('category-', 'geolocation-')):
        output_names.add(regional_name(NATIVE_NAMES.get(MERGE_NATIVE.get(tag, tag), NATIVE_NAMES.get(tag, tag))))
    if tag == 'category-stun':
        categories.add('Connectivity')
        output_names.add('STUN')
        disposition='generated-optional-route'
    elif tag.startswith('category-') or tag.startswith('geolocation-'):
        disposition='category-container-expanded' if tag in {n for names in CATEGORY_SOURCES.values() for n in names} else ('geolocation-container-expanded' if tag == 'geolocation-cn' else 'container-or-out-of-scope')
    elif tag in BRAND_NAMES_BY_TAG:
        categories.add('Brand Bundles')
        output_names.add(BRAND_NAMES_BY_TAG[tag])
        disposition='generated-brand-bundle'
    elif tag in covered_tag_categories or tag in auto_generated_tags or tag in BRAND_PRODUCT_TAGS:
        disposition='generated-fine-detail'
    elif tag in TAG_CATEGORIES:
        disposition='retained-in-category-aggregate'
    elif tag in foreign_source_tags:
        disposition='foreign-direct-selector'
    elif tag in cn_source_tags:
        disposition='china-native-detail'
    else:
        disposition='outside-configured-category-and-direct-scope'
    direct_rules = [s.rules[rid] for rid in s.direct[tag]
                    if s.rules[rid].source == tag]
    resolved_rules = [s.rules[rid] for rid in s.resolve(tag)]
    source_dispositions.append({
        'source_tag': tag,
        'upstream_records': len(s.direct[tag]),
        'resolved_records': len(resolved_rules),
        'source_repository': v2fly_lock['repository'],
        'source_commit': v2fly_lock['commit'],
        'source_url': f"https://github.com/{v2fly_lock['repository']}/blob/{v2fly_lock['commit']}/data/{tag}",
        'direct_line_ranges': line_ranges([rule.line for rule in direct_rules]),
        'included_sources': sorted({rule.source for rule in resolved_rules}),
        'resolved_kind_counts': dict(collections.Counter(rule.kind for rule in resolved_rules)),
        'resolved_attribute_counts': dict(collections.Counter(attr for rule in resolved_rules for attr in rule.attrs)),
        'categories': sorted(categories),
        'output_names': sorted(output_names),
        'disposition': disposition,
    })
(out/'source-dispositions.json').write_text(json.dumps(source_dispositions,ensure_ascii=False,indent=2)+'\n',encoding='utf-8', newline='\n')
# Explain every empty output; absence in configured sources is not proof of absence in reality.
status_by_name = collections.defaultdict(list)
for item in requested_status + added_status:
    name = regional_name(item.get('output_name') or item.get('requested_name', ''))
    if name: status_by_name[name].append(item)
source_rows_by_name = collections.defaultdict(list)
for row in source_dispositions:
    for name in row.get('output_names', []):
        source_rows_by_name[name].append(row)
empty_items = []
for manifest_row in manifest:
    if manifest_row['status'] == 'generated':
        continue
    name = manifest_row['name']
    source_rows = source_rows_by_name.get(name, [])
    source_tags = sorted({row['source_tag'] for row in source_rows})
    source_records = sum(row.get('upstream_records', 0) for row in source_rows)
    matching_status = status_by_name.get(name, [])
    statuses = [row.get('status', '') for row in matching_status]
    conflicts = [c for c in region_conflicts
                 if c.get('source', {}).get('source') in source_tags
                 or c.get('source', {}).get('label') in source_tags]
    selector_record_hits = sum(row.get('upstream_records', 0) for row in matching_status)
    has_hold = any(s.startswith('excluded/held:') for s in statuses)
    has_candidate_records = source_records > 0 or selector_record_hits > 0
    if has_hold and has_candidate_records:
        reason_code = 'held-with-candidates'
    elif has_hold:
        reason_code = 'held-no-source-seed'
    elif any(s == 'unsupported-only' for s in statuses):
        reason_code = 'unsupported-only'
    elif has_candidate_records:
        reason_code = 'source-present-unresolved'
    elif any(s == 'no source/seed' for s in statuses):
        reason_code = 'no-source-seed'
    else:
        reason_code = 'unexplained-empty'
    source_selectors = []
    for row in matching_status:
        spec = sm.MAP.get(row.get('requested_name', ''))
        if not spec:
            continue
        source_selectors.append({
            'requested_name': row.get('requested_name'),
            'tags': spec.get('tags', []),
            'domain_roots': spec.get('domains', []),
            'mode': spec.get('mode', 'all'),
            'role': 'discovery-selector-only-not-verified-evidence'
        })
    empty_items.append({
        'name': name, 'categories': manifest_row['categories'],
        'reason_code': reason_code, 'source_tags': source_tags,
        'source_records': source_records, 'selector_record_hits': selector_record_hits,
        'source_selectors': source_selectors,
        'requested_status': [{
            'category': row.get('category'), 'requested_name': row.get('requested_name'),
            'status': row.get('status'), 'upstream_records': row.get('upstream_records', 0),
            'portable_rules': row.get('portable_rules', 0),
            'held_portable_rules': row.get('held_portable_rules', 0)
        } for row in matching_status],
        'region_conflicts': [{
            'value': c.get('value'), 'conflicting_international': c.get('conflicting_international'),
            'source': c.get('source')
        } for c in conflicts]
    })
empty_status_legend = {
    'no-source-seed': '当前已配置来源快照和人工种子中没有匹配记录；不代表现实中不存在该服务或域名。',
    'held-with-candidates': '已配置来源命中候选记录，但由于明确的区域、业务边界或分类保护规则暂缓输出；不表示服务不存在。',
    'held-no-source-seed': '规则因业务边界或分类保护规则被暂缓，但当前配置的来源/种子没有匹配记录；这是来源覆盖与规则安全的双重缺口，不表示服务不存在。',
    'unsupported-only': '来源命中存在，但当前规则格式无法表达这些记录。',
    'source-present-unresolved': '有上游记录，但没有可安全输出的规则；需要审查对应来源与冲突。',
    'unexplained-empty': '当前数据无法解释空产物；必须进入审查清单，不能视为已核实无域名。'
}
(out/'classification-report.json').write_text(json.dumps({
    'mainland_brands':mainland_report,
    'raw_records':len(s.rules),'parse_errors':s.errors,
    'category_files_scanned':sorted(n for n in s.direct if n.startswith('category-')),
    'source_tags':len(s.direct),'generated':sum(r['status']=='generated' for r in manifest),
    'empty_no_facts':sum(r['status']!='generated' for r in manifest),
    'source_region_conflicts':region_conflicts,
    'source_region_exceptions':region_exceptions,
    'empty_status_legend':empty_status_legend,
    'empty_items':empty_items,
    'requested_status':requested_status+added_status,
    'brand_products':product_status,
    'category_sources':{cat:{'source_files':names,'source_records':len(CATEGORY_RULES[cat]),'inline_rules':len(CATEGORY_INLINE.get(cat,[])),'named_service_files':len({s.rules[rid].source for rid in CATEGORY_RULES[cat] if not s.rules[rid].source.startswith(('category-','geolocation-'))})} for cat,names in CATEGORY_SOURCES.items()},
    'manual_category_members':{cat:sorted(tags) for cat,tags in CATEGORY_MANUAL_MEMBERS.items()},
    'external_approved': external_status,
    'source_disposition_count':len(source_dispositions),
    'brand_bundles': [{'name': b['name'], 'source_tag': b['source_tag'], 'source_records': b['source_records'],
                       'product_rules': b['products']} for b in brand_reports],
    'category_member_build_failures':[x for x in added_status if x.get('discovery') == 'source-category member' and x.get('status') != 'generated'],
    'source_lineage':'v2fly_family','source_evidence':'pinned-commit-and-line',
    'note':'Category files provide candidates. Reviewed product and regional boundaries apply to both inline and named records, and every named source file receives an explicit disposition. selector_record_hits can overlap across selectors and is not a unique-domain count.'
},ensure_ascii=False,indent=2)+'\n',encoding='utf-8', newline='\n')
print(json.dumps({'generated':sum(r['status']=='generated' for r in manifest),'canonical_entries':len(manifest),'parse_errors':len(s.errors),'categories_scanned':sum(n.startswith('category-') for n in s.direct)},ensure_ascii=False))
if s.errors: raise RuntimeError('upstream contains unsupported/invalid syntax; refusing publication')
