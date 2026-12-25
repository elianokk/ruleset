"""Add native attributes without broadening any of the eight clients' scopes."""
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from collections import Counter, defaultdict

from build import BUSINESS_CATALOG, CACHE, OUTPUT_MERGES, ROOT, STATE, BuildError, ancestors, write_if_changed
from geo_wire import attribute_key, decode, encode, fld
from loyalsoldier import BRANDS, snapshot
from resolver import Source

ALIASES = {'CN': 'CHINA', 'CATEGORY-ADS-ALL': 'ADS', 'CATEGORY-AI-!CN': 'AI-INTL'}
IMPORTS = ('GFW', 'GEOLOCATION-!CN')
REQUIRED_ATTRIBUTES = (('GOOGLE', 'cn'), ('APPLE', 'cn'), ('GOOGLE', '!cn'),
                       ('ADS', 'ads'), ('TELEMETRY', 'telemetry'))
FIELDS = ('domain_keyword', 'domain_regex', 'domain_suffix', 'domain')
KINDS = ('keyword', 'regexp', 'domain', 'full')
REPORT = STATE / 'geosite-audit.json'
DETAIL = STATE / 'geosite-differences.tsv.gz'
SUMMARY = ROOT / 'Geo/DIFFERENCES.md'


def code_for(name):
    return name.replace(' ', '-').upper()


def client_groups(build):
    groups = {}
    for row in build['rules']:
        code = code_for(row['name'])
        if code in groups or code in ALIASES or code in IMPORTS or code == 'GEMINI':
            raise BuildError('Reserved or duplicate GeoSite code: ' + code)
        obj = json.loads((ROOT / 'sing-box' / (row['name'] + '.json')).read_bytes())
        records = {}
        for rule in obj['rules']:
            for kind, key in enumerate(FIELDS):
                values = rule.get(key, [])
                if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
                    raise BuildError(f"Invalid sing-box list for {row['name']}: {key}")
                records.update(((kind, value), ()) for value in values)
        groups[code] = records
    return groups


def covered(pair, records):
    # A full host cannot cover a suffix. Patterns only match identical patterns
    # in this comparison: no guesses about regex language inclusion.
    kind, value = pair
    return (pair in records or (kind >= 2 and
            any((2, parent) in records for parent in [value, *ancestors(value)])))


def annotated(base, tagged):
    result = base.copy()
    for pair, attrs in tagged.items():
        if attrs and covered(pair, base):
            # The tagged child may have been compacted into its parent. Put
            # the child back, never promote its attributes to the parent.
            result[pair] = attrs
    return result


def attribute_sources(base, upstream):
    source = Source(CACHE / 'v2fly' / 'data')
    if source.errors:
        raise BuildError('Cannot recover GeoSite attributes from malformed V2Fly sources')
    mapping = {'CHINA': ['geolocation-cn'], 'CHINA-NATIVE': ['geolocation-cn'],
               'ADS': ['category-ads'], 'TELEMETRY': ['category-telemetry'],
               'FACEBOOK': ['facebook', 'messenger'],
               'AI-INTL': ['category-ai-!cn'], 'GOOGLE-AI': ['google-deepmind'],
               'GAMES-INTL': ['category-games-!cn'], 'SOCIAL-INTL': ['category-social-media-!cn'],
               'MEDIA-INTL': ['category-entertainment', 'category-entertainment-ru'],
               'NEWS-INTL': ['category-media'], 'CRYPTO': ['category-cryptocurrency']}
    mapping.update({code_for(i['name']): i['sources'] for i in BUSINESS_CATALOG['functional_categories']})
    mapping.update({code_for(i['name']): i['tags'] for i in BUSINESS_CATALOG['products'] if i.get('tags')})
    mapping.update({name: [tag.lower()] for name, tag in BRANDS.items()})
    for code in base:
        attrs = defaultdict(dict)
        for tag in mapping.get(code, [code.lower()]):
            if tag in source.direct:
                for rid in source.resolve(tag):
                    rule = source.rules[rid]
                    for key in rule.attrs:
                        attrs[KINDS.index(rule.kind), rule.value][key] = fld(1, key.encode()) + b'\x10\x01'
            # Preserve typed values from the same upstream group, including
            # false/zero. Different sources cannot assign a tag to a parent.
            for pair, raw_attrs in upstream.get(tag.upper(), {}).items():
                for raw in raw_attrs:
                    attrs[pair][attribute_key(raw)] = raw
        yield code, {pair: tuple(sorted(values.values())) for pair, values in attrs.items()}


def compose(base, upstream):
    groups = {code: annotated(base[code], tagged) for code, tagged in attribute_sources(base, upstream)}
    for code, target in ALIASES.items():
        groups[code] = groups[target]
    for code in IMPORTS:
        groups[code] = upstream[code]
    return groups


def stats(groups, base):
    attrs = {code: dict(sorted(Counter(attribute_key(a) for values in records.values() for a in values).items()))
             for code, records in groups.items()}
    totals = Counter()
    for counts in attrs.values():
        totals.update(counts)
    return {'service_and_category_groups': len(groups), 'client_groups': len(base),
            'domain_records': sum(map(len, groups.values())),
            'native_attributes': dict(sorted(totals.items())),
            'tagged_children_restored': sum(len(groups[c]) - len(base[c]) for c in base),
            'aliases': ALIASES, 'imports': {c: len(groups[c]) for c in IMPORTS}}, attrs


def require_native_attributes(attrs):
    for code, key in REQUIRED_ATTRIBUTES:
        if not attrs.get(code, {}).get(key):
            raise BuildError(f'Missing native GeoSite attributes: {code}@{key}')


def differences(base, upstream, lock, attrs):
    comparisons = {**{local: remote for remote, local in ALIASES.items()}, **BRANDS}
    output = bytearray(b'local\tupstream\tonly_in\tkind\tvalue\tdisposition\n')
    summary = {}
    for local, remote in comparisons.items():
        if remote not in upstream:
            summary[local] = {'upstream': remote, 'status': 'missing upstream group'}
            continue
        own, other = base[local], upstream[remote]
        row = {'upstream': remote, 'local_records': len(own), 'upstream_records': len(other)}
        for direction, left, right in [('upstream', other, own), ('local', own, other)]:
            counts = Counter()
            for pair in sorted(left):
                if covered(pair, right):
                    continue
                kind, value = pair
                if direction == 'local':
                    decision = 'retain_local'
                elif local != 'ADS' and covered(pair, base['ADS']):
                    decision = 'already_in_ads'
                elif local == 'ADS' and covered(pair, base['CHINA']):
                    decision = 'review_direct_conflict'
                elif local == 'CHINA' and covered(pair, upstream['GEOLOCATION-!CN']):
                    decision = 'review_region_conflict'
                else:
                    decision = 'review_only'
                counts[decision] += 1
                output.extend(f'{local}\t{remote}\t{direction}\t{KINDS[kind]}\t{value}\t{decision}\n'.encode())
            row[direction + '_only'] = sum(counts.values())
            row[direction + '_decisions'] = dict(sorted(counts.items()))
        summary[local] = row
    report = {'source': {k: lock[k] for k in ('repository','tag','url','sha256')},
              'v2fly_commit': json.loads((CACHE / 'v2fly/lock.json').read_bytes())['commit'],
              'scope': 'Coverage by exact/suffix. Keyword and regex compared literally. Review only, no auto-merge.',
              'release_changes': lock['changes'],
              'unmapped_upstream': sorted(upstream.keys() - base.keys() - ALIASES.keys() - set(IMPORTS) - set(BRANDS.values())),
              'brands_checked': len(BRANDS), 'comparisons': summary,
              'attributes': {code: a for code, a in sorted(attrs.items()) if a},
              'details': DETAIL.name, 'tsv_sha256': hashlib.sha256(output).hexdigest()}
    return report, output


def summary(report):
    changes = report['release_changes']
    version = report['source']['tag']
    rows = report['comparisons']
    lines = ['# GeoSite 差异核对', '',
             '[使用说明](README.md) · [完整报告](../.ruleset/geosite-audit.json) · [下载明细](../.ruleset/geosite-differences.tsv.gz)', '',
             f'下表比较本仓库与 Loyalsoldier `{version}` 在国内、广告、国际 AI 和 {len(BRANDS)} 个品牌上的覆盖范围。', '']
    if changes['baseline']:
        lines.append(f"与上个版本 `{changes['baseline']}` 相比，新增 {len(changes['added'])} 个分组，移除 {len(changes['removed'])} 个。")
        for label, key in [('新增', 'added'), ('移除', 'removed')]:
            if changes[key]:
                lines.append(label + '分组包括 ' + '、'.join(f'`{c}`' for c in changes[key]) + '。')
    else:
        lines.append('首次同步已记录分类清单，从下个上游版本开始列出新增和移除的分组。')
    lines.extend(['', '## 需要复核的交叉匹配', '',
                  f"- 在仅上游 Ads 收录的规则中，有 {rows['ADS']['upstream_decisions'].get('review_direct_conflict', 0):,} 条也匹配本仓库的 China。",
                  f"- 在仅上游国内分组收录的规则中，有 {rows['CHINA']['upstream_decisions'].get('review_region_conflict', 0):,} 条也匹配上游国际分组。",
                  '- 这些差异仅供复核，不会自动写入直连、广告或品牌规则。', '',
                  '## 双向差异', '',
                  '“本仓库”一列按客户端规则统计。域名后缀覆盖子域，精确域名只匹配自身。关键词和正则表达式按原文比较。两边合并子域的方式不同，两列总数之差不能代表漏收的条数。', '',
                  '| 分组 | 本仓库 | 上游去重后 | 仅本仓库覆盖 | 仅上游覆盖 |', '| --- | ---: | ---: | ---: | ---: |'])
    names = {'CHINA': 'China', 'ADS': 'Ads', 'AI-INTL': 'AI Intl'}
    names.update({code_for(b['name']): b['name'] for b in BUSINESS_CATALOG['brands']})
    for code, name in names.items():
        item = rows[code]
        if 'status' in item:
            lines.append(f'| {name} | — | 上游无对应分组 | — | — |')
            continue
        values = [f'{item[key]:,}' for key in ('local_records', 'upstream_records', 'local_only', 'upstream_only')]
        lines.append(f'| {name} | ' + ' | '.join(values) + ' |')
    lines.extend(['', '下载并解压明细后，按第一列筛选分组。第三列的 `upstream` 表示仅上游覆盖，`local` 表示仅本仓库覆盖。最后一列列出保留或复核的原因。'])
    return ('\n'.join(lines) + '\n').encode()


def _build_provenance(build):
    return {'github_run_id': build.get('github_run_id'),
            'github_run_attempt': build.get('github_run_attempt'),
            'build_inventory_sha256': build.get('inventory_sha256'),
            'client_artifacts_sha256': build.get('client_artifacts_sha256')}


def build_site(build):
    upstream, lock = snapshot()
    base = client_groups(build)
    groups = compose(base, upstream)
    validation, attrs = stats(groups, base)
    require_native_attributes(attrs)
    report, details = differences(base, upstream, lock, attrs)
    data = encode(groups)
    if decode(data) != groups:
        raise BuildError('GeoSite protobuf round trip failed')
    from quality_report import publish
    publish(build, base, upstream, report, verify=False)
    write_if_changed(SUMMARY, summary(report))
    write_if_changed(DETAIL, gzip.compress(bytes(details), compresslevel=6, mtime=0))
    write_if_changed(REPORT, (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    write_if_changed(ROOT / 'Geo/GeoSite.dat', data)
    sha = hashlib.sha256(data).hexdigest()
    return {'source': 'repository rules with native attributes and selected Loyalsoldier groups',
            'source_url': f"https://github.com/{build['repository']}", 'version': sha[:16],
            'supplement': report['source'], 'v2fly_commit': report['v2fly_commit'],
            'license': 'See NOTICE.md for upstream sources, licenses and attribution',
            'sha256': sha, 'size': len(data), 'validation': validation, **_build_provenance(build)}


def verify_site(build, resource, data):
    upstream, lock = snapshot()
    base = client_groups(build)
    groups = decode(data)
    if set(groups) != set(base) | set(ALIASES) | set(IMPORTS):
        raise BuildError('GeoSite group inventory mismatch')
    for code, tagged in attribute_sources(base, upstream):
        actual, original = groups[code], base[code]
        if not original.keys() <= actual.keys() or any(not covered(pair, original) for pair in actual.keys() - original.keys()):
            raise BuildError('GeoSite/client scope differs: ' + code)
        if actual != annotated(original, tagged):
            raise BuildError('GeoSite attribute mismatch: ' + code)
    for code, target in ALIASES.items():
        if groups[code] != groups[target]:
            raise BuildError('GeoSite alias mismatch: ' + code)
    for code in IMPORTS:
        if groups[code] != upstream[code]:
            raise BuildError('GeoSite imported records differ: ' + code)
    validation, attrs = stats(groups, base)
    if resource['validation'] != validation or resource['size'] != len(data):
        raise BuildError('GeoSite manifest totals differ')
    require_native_attributes(attrs)
    report, details = differences(base, upstream, lock, attrs)
    if resource['supplement'] != report['source'] or resource['v2fly_commit'] != report['v2fly_commit']:
        raise BuildError('GeoSite manifest provenance mismatch')
    if any(resource.get(key) != value for key, value in _build_provenance(build).items()):
        raise BuildError('GeoSite build inventory provenance mismatch')
    if (json.loads(REPORT.read_bytes()) != report or SUMMARY.read_text('utf-8') != summary(report).decode()
            or gzip.decompress(DETAIL.read_bytes()) != details):
        raise BuildError('GeoSite difference audit mismatch')
    from quality_report import publish
    publish(build, base, upstream, report, verify=True)
    binary = os.environ.get('MIHOMO_BIN')
    if binary:
        check_mihomo(binary, groups, attrs)


def check_mihomo(binary, groups, attrs):
    # Use the same pinned client as the MRS build. A syntactically valid
    # protobuf still might not be usable by the client's actual matcher.
    selectors = ['BUSINESS-ALLOW', 'ADS', 'GOOGLE-AI', *map(code_for, OUTPUT_MERGES), *ALIASES, *IMPORTS]
    counts = {code.lower(): len(groups[code]) for code in selectors}
    for code, key in REQUIRED_ATTRIBUTES:
        counts[code.lower() + '@' + key] = attrs[code][key]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        shutil.copyfile(ROOT / 'Geo/GeoSite.dat', path / 'GeoSite.dat')
        lines = ['geodata-mode: true', 'geo-auto-update: false', 'rules:']
        lines.extend(f'  - GEOSITE,{name},DIRECT' for name in counts)
        (path / 'config.yaml').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        proc = subprocess.run([binary, '-d', directory, '-t'], timeout=60, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
        if proc.returncode:
            raise BuildError('Mihomo GeoSite configuration failed: ' + proc.stdout[-1500:])
        loaded = dict(re.findall(r'GeoSite rule ([^ ]+) => DIRECT, records: (\d+)', proc.stdout))
        for name, count in counts.items():
            if loaded.get(name) != str(count):
                raise BuildError(f'Mihomo did not confirm {name} ({count} records): {proc.stdout[-1500:]}')
