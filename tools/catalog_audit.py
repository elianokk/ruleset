"""Compare published match scopes, including domains added after classification."""
import collections
import json
from ipaddress import ip_network

from classification_guard import find_unexplained_shrink

DIRECT = ('China', 'China-Native', 'Foreign Direct')


def _ancestors(domain):
    labels = domain.split('.')
    for index in range(1, len(labels)):
        yield '.'.join(labels[index:])


def _ip_is_covered(value, scope):
    candidate = ip_network(value, strict=False)
    for kind, parent in scope:
        if kind != 'ip':
            continue
        container = ip_network(parent, strict=False)
        if candidate.version == container.version and candidate.subnet_of(container):
            return True
    return False


def _redundant_brand_rules(scopes, brands, preserve_exact=None):
    """Find explicit exact hosts hidden by a parent suffix in a brand total.

    A brand total inherits its product and regional members semantically. An
    exact child rule is therefore redundant when the same total already has a
    matching parent suffix. Reviewed anchors are the only intentional
    exceptions; they are carried in the canonical manifest.
    """
    preserve_exact = preserve_exact or {}
    result = []
    for brand in brands:
        name = brand['name']
        scope = scopes.get(name, set())
        allowed = set(preserve_exact.get(name, ()))
        suffixes = {value for kind, value in scope if kind == 'suffix'}
        for kind, value in sorted(scope):
            if kind != 'exact' or value in allowed:
                continue
            parent = next((candidate for candidate in _ancestors(value)
                           if candidate in suffixes), None)
            if parent:
                result.append({
                    'brand': name,
                    'kind': kind,
                    'value': value,
                    'covered_by': '+.' + parent,
                })
    return result


def read_scopes(directory, names):
    from build import safe_name
    result = {}
    for name in names:
        obj = json.loads((directory / (safe_name(name) + '.json')).read_text('utf-8'))
        result[name] = {(kind, value) for rule in obj['rules']
                        for kind, key in (('exact', 'domain'), ('suffix', 'domain_suffix'), ('ip', 'ip_cidr'))
                        for value in rule.get(key, [])}
    return result


def audit(scopes, brands, previous, dead, blockers=(), migrations=None, *,
          preserve_exact=None):
    # IP membership uses canonical networks. Only domains use suffix matching.
    from pcdn import route_overlaps
    domains = {n: {pair for pair in scope if pair[0] != 'ip'} for n, scope in scopes.items()}
    before = {n: {(k, v) for k, v in scope if k != 'ip' and v not in dead}
              for n, scope in previous.items()}
    losses = find_unexplained_shrink(before, domains)
    moved = []
    for entry in losses:
        for fact in list(entry['removed']):
            if any((b.declared_match(fact['value'], suffix=fact['kind']=='suffix')
                    or (fact['kind'] in {'exact', 'suffix'} and
                        route_overlaps(b, fact['kind'], fact['value'])))
                   for b in blockers):
                moved.append({'file':entry['file'], 'reason': 'blocker_overlap', **fact})
                entry['removed'].remove(fact)
        entry['removed_count'] = len(entry['removed'])
    losses = [e for e in losses if e['removed_count']]
    if migrations and losses:
        from service_policy import check_migrations, previous_publication
        losses = check_migrations(losses, domains, migrations, suffix='', previous_v2fly=previous_publication())
    missing = []
    from build import published_members
    for brand in brands:
        name = brand['name']
        members = set(brand.get('products', ()))
        members.update(brand.get('regional_members', ()))
        for product in sorted(published_members(members)):
            if not scopes.get(product) or not scopes.get(name):
                missing.append({'brand': name, 'product': product, 'reason': 'empty or missing'})
                continue
            lost = find_unexplained_shrink({product: domains[product]}, {product: domains[name]})
            ips = sorted(v for k, v in scopes[product]
                         if k == 'ip' and not _ip_is_covered(v, scopes[name]))
            if lost or ips:
                missing.append({'brand': name, 'product': product, 'domains': lost, 'ip_cidr': ips})
    redundant = _redundant_brand_rules(scopes, brands, preserve_exact)
    groups = collections.defaultdict(list)
    for name, scope in sorted(scopes.items()):
        if scope:
            groups[frozenset(scope)].append(name)
    return {'direct_losses': losses, 'moved_to_blocking': moved, 'missing_products': missing,
            'redundant_aggregate_rules': redundant,
            'brands_checked': len(brands),
            'products_checked': sum(len(published_members(set(b.get('products', ())) |
                                                           set(b.get('regional_members', ()))))
                                    for b in brands),
            'identical_subscriptions': [names for names in groups.values() if len(names) > 1],
            'status': 'blocked' if losses or missing or redundant else 'passed'}


def check_routing(directory):
    # These are end-to-end routing contracts, independent of catalog membership.
    required = {
        'Zoom': {'zoom.com.cn'}, 'Zoom CN': {'zoom.com.cn'}, 'Apple': {'apple.com.cn', 'push.apple.com', 'beatsbydre.com', 'apps.apple.com', 'shazam.com'},
        'Amazon': {'twitch.tv'}, 'Microsoft': {'linkedin.com'}, 'Meta': {'messenger.com', 'm.me'},
        'Facebook': {'facebook.com', 'fbcdn.net', 'messenger.com', 'm.me'},
        'Communication': {'messenger.com', 'm.me', 'telegram.org', 'whatsapp.com', 'discord.com', 'slack.com', 'line.me', 'zoom.us', 'webex.com'},
        'Gitlab': {'gitlab-assets.oss-cn-hongkong.aliyuncs.com'},
        'China': {'airbnb.cn', 'miniso.com'},
        'China-Native': {'airbnb.cn', 'miniso.com'},
    }
    for product, category in [('Google AI', 'AI Intl'), ('YouTube Music', 'Media Intl')]:
        scopes = read_scopes(directory, [product, category])
        if find_unexplained_shrink({product: scopes[product]}, {product: scopes[category]}):
            raise ValueError(f'{category} is missing {product} domains')
    required['Google AI'] = {'gemini.google.com', 'aistudio.google.com', 'notebooklm.google.com',
                             'deepmind.google', 'antigravity.google', 'generativelanguage.googleapis.com',
                             'aiplatform.googleapis.com', 'asia-southeast1-aiplatform.googleapis.com'}
    required['YouTube Music'] = {'music.youtube.com', 'music.google.com'}
    excluded = {
        # www.google.com is required by the official Gemini firewall list and
        # is intentionally retained in Google, Google AI and AI Intl.
        # Overlap policy decides first match; it does not remove membership.
        'Google AI': {'oauth2.googleapis.com', 'storage.googleapis.com', 'gemini.com'},
        'YouTube Music': {'www.youtube.com', 'youtubei.googleapis.com', 'play.google.com', 'r1.googlevideo.com'},
        'NVIDIA': {'huggingface.co'}, 'Cloudflare': {'workers.dev', 'pages.dev', 'r2.dev'},
        'Communication': {'ton.org', 'toncenter.com', 'facebook.com', 'fbcdn.net'}, 'Apple': {'unrelated.akadns.net'},
        'E-commerce': {'airbnb.cn', 'miniso.com'}, 'ByteDance': {'tiktok.com'},
    }
    scopes = read_scopes(directory, required.keys() | excluded.keys())
    for name, values in required.items():
        expected = {('exact' if name in {'Gitlab', 'Google AI', 'YouTube Music'} else 'suffix', v) for v in values}
        lost = find_unexplained_shrink({name: expected}, scopes)
        if lost:
            raise ValueError(f'Missing required routing: {lost}')
    for name, values in excluded.items():
        for value in values:
            if not find_unexplained_shrink({name: {('exact', value)}}, scopes):
                raise ValueError(f'{name} unexpectedly matches {value}')
