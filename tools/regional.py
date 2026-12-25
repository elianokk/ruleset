"""Narrow mainland exceptions. Do not promote entire global/CDN roots from @cn."""
import re

# These hosts need both a reviewed use and a current @cn record. An upstream
# suffix outside .cn is narrowed to an exact host unless explicitly regional.
HOSTS = {
    'Apple': {'captive.apple.com', 'ocsp.apple.com', 'ocsp2.apple.com', 'certs.apple.com',
              'crl.apple.com', 'valid.apple.com', 'discussionschinese.apple.com', 'maps.apple.com'},
    'Google': {'dl.google.com', 'dl.l.google.com', 'fonts.googleapis.com', 'fonts.gstatic.com',
               'ocsp.pki.goog', 'crl.pki.goog', 'crls.pki.goog', 'pki-goog.l.google.com',
               'gstatic-cn.com', 'googleapis-cn.com', 'googleapps-cn.com', 'gvt1-cn.com', 'gvt2-cn.com'},
    'Microsoft': {'cn.windowssearch.com', 'o365cn.com', 'officecdn.microsoft.com'},
    'Amazon': {'images-cn.ssl-images-amazon.com', 'images-cn-8.ssl-images-amazon.com'},
    'Qualcomm': {'qualcomm.cn.cdn.cloudflare.net'},
    'NVIDIA': {'cn.download.nvidia.com'},
    'Samsung': {'samsungcloudcn.com', 'samsunghealthcn.com'},
}
BING = {'cn.bing.com', 'cn.bing.net', 'cn.mm.bing.net', 'bj1.api.bing.com', 'ditu.live.com'}
UPDATES = {'download.windowsupdate.com', 'ctldl.windowsupdate.com', 'dl.delivery.mp.microsoft.com'}
APPLE_CDN = {'ipcdn.apple.com', 'appldnld.apple.com', 'mesu.apple.com', 'swcdn.apple.com', 'swscan.apple.com',
             'updates.cdn-apple.com', 'oscdn.apple.com', 'iosapps.itunes.apple.com',
             'osxapps.itunes.apple.com', 'download.developer.apple.com'}


def brand_source_ids(source, brand):
    ids = set(source.resolve(brand['source_tag']))
    for tag in brand.get('exclude_tags', []):
        ids.difference_update(source.resolve(tag))
    return ids


def add_mainland(source, brands, services, facts):
    held = set()
    for brand in brands:
        name = brand['name']
        for rid in sorted(brand_source_ids(source, brand)):
            record = source.rules[rid]
            value = record.value
            if 'reviewed_suffixes' in brand and (record.kind != 'domain' or value not in brand['reviewed_suffixes']):
                continue
            if record.kind not in {'domain', 'full'} or {'!cn', 'ads', 'telemetry'} & set(record.attrs):
                continue
            regional = value.endswith('.cn')
            if not regional and 'cn' not in record.attrs:
                continue
            detail = None
            if name == 'Microsoft':
                if record.source == 'azure' and (regional or value in {'21vbc.com', '21vbluecloud.com', '21vbluecloud.net'}):
                    detail = 'Azure CN'
                elif value in BING or value == 'bing.com.cn':
                    detail = 'Bing CN'
                elif value in UPDATES:
                    detail = 'Windows Update CN'
            if name == 'Apple' and (value in APPLE_CDN or value.endswith('.mzstatic.com')
                                    or re.fullmatch(r'cdn-cn[0-9]*[.]apple-mapkit[.]com', value)):
                detail = 'Apple CDN CN'
            apple_local = name == 'Apple' and value.endswith('.apple.com') and '-cn' in value.split('.')[0]
            if not (regional or detail or apple_local or value in HOSTS.get(name, set())):
                held.add((name, value))
                continue
            group = name + ' CN'
            (fact,), _ = facts([rid], group)
            if not regional:
                fact = ('exact', value, fact[2])
            services[group].append(fact)
            if detail:
                services[detail].append(fact)
    return {'policy': 'brand .cn or reviewed @cn host; apply before global brand',
            'review_other_hosts': sorted(held)}
