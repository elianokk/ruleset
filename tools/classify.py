from pathlib import Path
import json, re, collections, shutil
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from resolver import Source
import service_map as sm
from additions import EXTRA, GAME_TAGS, NATIVE_NAMES, MERGE_NATIVE, FOREIGN_CN, DOMESTIC_INLINE_PLATFORMS, DOMESTIC_AI, GLOBAL_AI_ROOTS

import os
REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / '.ruleset' / 'registry'
upstream = Path(os.environ['RULESET_DLC_DIR'])
s = Source(upstream / 'data')
requested = json.loads((ROOT / 'requested-services.json').read_text('utf-8'))
approved = json.loads((ROOT / 'primary-approved.json').read_text('utf-8'))

def normalize(r):
    if r.kind == 'domain': return ('suffix', r.value)
    if r.kind == 'full': return ('exact', r.value)
    return None

def under_roots(domain, roots):
    return any(domain == root or domain.endswith('.' + root) for root in roots)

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
    for i in ids:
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
    output_name = spec['name']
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

# China baseline and named domestic fine rules.
cn_ids = s.resolve('geolocation-cn')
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
    for i in ids:
        r=s.rules[i]
        if not spec.get('all') and not spec.get('roots') and 'cn' not in r.attrs: continue
        if spec.get('cn_suffix_only'):
            z=normalize(r)
            if not z or not z[1].endswith('.cn'): continue
        picked.append(i)
    vals, uns = facts(picked, name)
    fd_services[name].extend(vals); fd_unsupported.extend(uns); fd_evidence.append({'name':name,'evidence':spec['evidence'],'portable_rules':len(vals)})
foreign_flat=[x for vals in fd_services.values() for x in vals]
foreign_keys={(x[0],x[1]) for x in foreign_flat}
cn_native=[x for x in cnvals if (x[0],x[1]) not in foreign_keys and not under_roots(x[1], GLOBAL_AI_ROOTS)]
# Do not silently turn the full category-cn-expat into domestic direct; it is an
# international-service source and is already used by explicit international selectors.

# Domestic fine rules: all named source tags with facts in geolocation-cn, plus selected inline groups.
cn_fine = collections.defaultdict(list)
closure = s.closure('geolocation-cn')
for tag in sorted(closure):
    if tag.startswith('category-') or tag.startswith('geolocation-') or tag not in s.direct: continue
    ids=set(s.resolve(tag)) & set(cn_ids)
    vals, uns = facts(ids, NATIVE_NAMES.get(tag, tag))
    vals=[v for v in vals if (v[0],v[1]) not in foreign_keys and not under_roots(v[1], GLOBAL_AI_ROOTS)]
    if vals:
        name = NATIVE_NAMES.get(MERGE_NATIVE.get(tag, tag), NATIVE_NAMES.get(tag, tag))
        cn_fine[name].extend(vals)
for name, roots in DOMESTIC_INLINE_PLATFORMS.items():
    ids=select([],roots,'all'); vals,_=facts(set(ids)&set(cn_ids),name)
    vals=[v for v in vals if (v[0],v[1]) not in foreign_keys and not under_roots(v[1], GLOBAL_AI_ROOTS)]
    if vals: cn_fine[name].extend(vals)

# Promote verified China-AI source domains into auditable provider-level rules.
# The category itself is not a fine rule; source-listed roots are grouped only by reviewed product names.
ai_cn_ids=set(s.resolve('category-ai-cn'))
for name, roots in DOMESTIC_AI.items():
    ids=set(select([], roots, 'all')) & ai_cn_ids
    vals, unsupported=facts(ids, name)
    vals=[v for v in vals if not under_roots(v[1], GLOBAL_AI_ROOTS)]
    if vals: cn_fine[name].extend(vals)
    added_status.append({'category':'China-Native','requested_name':name,'output_name':name,
                         'status':'generated' if vals else ('unsupported-only' if unsupported else 'no source/seed'),
                         'upstream_records':len(ids),'portable_rules':len(vals),
                         'unsupported_records':len(unsupported),'unsupported_preview':unsupported[:50]})

# Region conflict cleaning. Existing positive-only suffix formats cannot express exclusions.
intl_values=[v for (cat,n), vs in services.items() for v in vs]
# TON blockchain endpoints are not Telegram messenger routing facts.
services[('Social Intl','Telegram')]=[v for v in services[('Social Intl','Telegram')] if v[1] not in {'ton.org','toncenter.com'}]
# Disney's upstream label includes theme parks, news and retail. Select the streaming provider.
disney_roots={'disneyplus.com','disney-plus.net','disneyaccount.com','disneystreaming.com','disneysubscription.com','dssott.com','streamingdisney.net','disneyplus.bn5x.net'}
services[('Media Intl','Disney Plus')]=[v for v in services[('Media Intl','Disney Plus')] if v[1] in disney_roots or any(v[1].endswith('.'+d) for d in disney_roots)]
# Broad group and mixed-news platforms require dedicated endpoints before category assignment.
services[('News Intl','BBC')]=[]
for row in requested_status:
    if row['output_name']=='BBC':
        row['status']='excluded/held: BBC news and entertainment share the same roots; dedicated news-only endpoints were not established'
services[('Media Intl','DMM')]=[v for v in services[('Media Intl','DMM')] if v[1] not in {'dmm.com','dmm.co.jp'}]
services[('Media Intl','TuneIn')]=[]
for row in requested_status:
    if row['output_name'] in {'DMM','TuneIn'}:
        row['status']='excluded/held: broad platform includes other categories; dedicated media-only endpoint evidence required'
# Keep only the bank host, not its parent insurance group.
services[('Banks','ZA Bank')]=[v for v in services[('Banks','ZA Bank')] if v[1] != 'za.group']
services[('Banks','JPMorgan Chase')]=[v for v in services[('Banks','JPMorgan Chase')] if v[1] != 'jpmorganchase.com']
# Cross-border payment/group and global bank roots may include mainland businesses.
for cat,name in [('Payments Intl','Airwallex'),('Banks','Deutsche Bank'),('Banks','Scotiabank')]:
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
        for x in intl_suffixes | intl_exacts:
            if x.endswith('.'+domain): return x
    return None
native_safe=[]
held_native=set()
for fact in cn_native:
    hit=overlap_with_foreign(fact[0],fact[1])
    if hit:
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
for cat in ['AI Intl','Games Intl','News Intl','Media Intl','Social Intl','Payments Intl','Crypto','Banks']:
    all_facts[cat] = [v for (c,n), vals in services.items() if c == cat for v in vals]
for name, vals in cn_fine.items(): all_facts[name].extend(vals)
for name, vals in fd_services.items(): all_facts[name].extend(vals)
all_facts['China-Native'] = cn_native
all_facts['Foreign Direct'] = foreign_flat
all_facts['China'] = cn_native + foreign_flat

# Accountable manifest: fine services, aggregates, domestic fine services.
manifest=[]
category_by_name=collections.defaultdict(set)
for (cat,name) in services: category_by_name[name].add(cat)
for cat in ['AI Intl','Games Intl','News Intl','Media Intl','Social Intl','Payments Intl','Crypto','Banks']: category_by_name[cat].add(cat)
for name in cn_fine: category_by_name[name].add('China-Native')
for name in fd_services: category_by_name[name].add('Foreign Direct')
for name in ['China-Native','Foreign Direct','China']:
    category_by_name[name].add('Domestic aggregate')
    category_by_name[name].add(name)
for name, vals in sorted(all_facts.items()):
    exact,suffix=compact(vals); p=canon/(safe(name)+'.canonical.txt'); p.write_text(line_text(exact,suffix),encoding='utf-8')
    manifest.append({'name':name,'categories':sorted(category_by_name[name]),'exact':len(exact),'suffix':len(suffix),'domain_rules':len(exact)+len(suffix),'path':p.relative_to(out).as_posix() if p else None,'status':'generated' if exact or suffix else 'empty-no-facts'})


(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(out/'all-facts.json').write_text(json.dumps(all_facts,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
(out/'classification-report.json').write_text(json.dumps({
    'raw_records':len(s.rules),'parse_errors':s.errors,
    'category_files_scanned':sorted(n for n in s.direct if n.startswith('category-')),
    'source_tags':len(s.direct),'generated':sum(r['status']=='generated' for r in manifest),
    'empty_no_facts':sum(r['status']!='generated' for r in manifest),
    'source_region_conflicts':region_conflicts,
    'requested_status':requested_status+added_status,
    'source_lineage':'v2fly_family','source_evidence':'pinned-commit-and-line',
    'note':'All category-* files are parsed and resolved; category names are containers, not fabricated platform names.'
},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'generated':sum(r['status']=='generated' for r in manifest),'canonical_entries':len(manifest),'parse_errors':len(s.errors),'categories_scanned':sum(n.startswith('category-') for n in s.direct)},ensure_ascii=False))
if s.errors: raise RuntimeError('upstream contains unsupported/invalid syntax; refusing publication')
