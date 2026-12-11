from __future__ import annotations
import ipaddress, json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / '.ruleset' / 'apns.txt'
KINDS = {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'IP-CIDR', 'IP-CIDR6'}

def load():
    rules = {k: set() for k in KINDS}
    for n, raw in enumerate(SOURCE.read_text('utf-8-sig').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'): continue
        kind, sep, value = line.partition(',')
        if not sep or kind not in KINDS: raise ValueError(f'{SOURCE}:{n}: unsupported rule: {raw}')
        if kind in {'DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD'}:
            if not value or any(c.isspace() for c in value): raise ValueError(f'{SOURCE}:{n}: invalid domain rule')
            if kind != 'DOMAIN-KEYWORD':
                from build import RULE_DOMAIN_RE
                if not RULE_DOMAIN_RE.fullmatch(value.lower().rstrip('.')): raise ValueError(f'{SOURCE}:{n}: invalid domain')
        else:
            cidr, _, option = value.partition(',')
            network = ipaddress.ip_network(cidr, strict=False)
            want = 4 if kind == 'IP-CIDR' else 6
            if network.version != want: raise ValueError(f'{SOURCE}:{n}: address family mismatch')
            rules[kind].add(f'{network.with_prefixlen}' + (',' + option if option else ''))
            continue
        rules[kind].add(value.lower().rstrip('.') if kind != 'DOMAIN-KEYWORD' else value.lower())
    if not any(rules.values()): raise ValueError('APNs source is empty')
    return rules

def compile_ip_mrs(mihomo, values, target):
    import tempfile, subprocess
    from build import run, write_if_changed
    with tempfile.TemporaryDirectory(prefix='ruleset-apns-ip-') as td:
        td = Path(td); src = td / 'input.txt'; out = td / 'result.mrs'
        src.write_text('\n'.join(v.split(',',1)[0] for v in sorted(values))+'\n', encoding='utf-8')
        run([mihomo, 'convert-ruleset', 'ipcidr', 'text', src, out])
        write_if_changed(target, out.read_bytes())

def render(root: Path, mihomo: Path | None, singbox: Path | None, roundtrip=True, skip_compile=False):
    from build import CLIENTS, write_if_changed, compile_mrs, compile_srs, safe_name
    rules = load(); report = {'source_rules': sum(map(len, rules.values())), 'counts': {k:len(v) for k,v in rules.items()},
                              'policy': 'direct', 'groups': {}}
    groups = {
      'APNs': {k: set(rules[k]) for k in ('DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD')},
      'APNs-IP': {k: set(rules[k]) for k in ('IP-CIDR','IP-CIDR6')},
    }
    outputs=[]
    for name, group in groups.items():
        exact = set(group.get('DOMAIN', set())); suffix = set(group.get('DOMAIN-SUFFIX', set()))
        keywords = set(group.get('DOMAIN-KEYWORD', set()))
        cidrs = {v.split(',',1)[0] for kind in ('IP-CIDR','IP-CIDR6') for v in group.get(kind,set())}
        # Binary domain sets cannot preserve keyword matching. Keep that condition in a
        # small classical YAML companion rather than changing it into a different match.
        mihomo_suffix = suffix
        mihomo_exact = exact
        for client, ext in CLIENTS.items():
            base = root / client / (safe_name(name) + ext)
            if client in {'Mihomo','Stash'}:
                if name == 'APNs':
                    if not skip_compile:
                        if client == 'Mihomo': compile_mrs(mihomo, name, sorted(mihomo_exact), sorted(mihomo_suffix), base, roundtrip=roundtrip)
                        else:
                            src_mrs=root/'Mihomo'/(safe_name(name)+'.mrs')
                            write_if_changed(base,src_mrs.read_bytes())
                    companion=root/client/(safe_name(name)+'.yaml')
                    if keywords:
                        content='payload:\n' + ''.join('  - '+json.dumps('DOMAIN-KEYWORD,'+v,ensure_ascii=False)+'\n' for v in sorted(keywords))
                        write_if_changed(companion,content.encode())
                    else:
                        companion.unlink(missing_ok=True)
                else:
                    if not skip_compile:
                        if client == 'Mihomo': compile_ip_mrs(mihomo, sorted(group.get('IP-CIDR',set()) | group.get('IP-CIDR6',set())), base)
                        else: write_if_changed(base,(root/'Mihomo'/(safe_name(name)+'.mrs')).read_bytes())
            elif client == 'sing-box':
                extra={}
                if keywords: extra['domain_keyword']=sorted(keywords)
                if cidrs: extra['ip_cidr']=sorted(cidrs)
                item={}
                if exact: item['domain']=sorted(exact)
                if suffix: item['domain_suffix']=sorted(suffix)
                item.update(extra)
                payload={'version':2,'rules':[item]}
                write_if_changed(root/client/(safe_name(name)+'.json'),(json.dumps(payload,ensure_ascii=False,indent=2)+'\n').encode())
                if not skip_compile: compile_srs(singbox,name,sorted(exact),sorted(suffix),root/client/(safe_name(name)+'.srs'),extra,roundtrip=roundtrip)
            elif client == 'Egern':
                lines=[]
                for key, vals in [('domain_set',exact),('domain_suffix_set',suffix),('domain_keyword_set',keywords),('ip_cidr_set',cidrs)]:
                    if vals: lines += [key+':'] + ['  - '+json.dumps(v,ensure_ascii=False) for v in sorted(vals)]
                write_if_changed(base,('\n'.join(lines)+'\n').encode())
            else:
                lines=[]
                if client == 'Quantumult-X':
                    lines += [f'host,{v},direct' for v in sorted(exact)]
                    lines += [f'host-suffix,{v},direct' for v in sorted(suffix)]
                    lines += [f'host-keyword,{v},direct' for v in sorted(keywords)]
                    for v in sorted(group.get('IP-CIDR',set())): lines.append('ip-cidr,'+v.replace(',no-resolve','')+',direct,no-resolve')
                    for v in sorted(group.get('IP-CIDR6',set())): lines.append('ip6-cidr,'+v.replace(',no-resolve','')+',direct,no-resolve')
                else:
                    lines += [f'DOMAIN,{v}' for v in sorted(exact)]
                    lines += [f'DOMAIN-SUFFIX,{v}' for v in sorted(suffix)]
                    lines += [f'DOMAIN-KEYWORD,{v}' for v in sorted(keywords)]
                    lines += [f'IP-CIDR,{v}' for v in sorted(group.get('IP-CIDR',set()))]
                    lines += [f'IP-CIDR6,{v}' for v in sorted(group.get('IP-CIDR6',set()))]
                write_if_changed(base,('\n'.join(lines)+'\n').encode())
        counts={k:len(v) for k,v in group.items()}
        report['groups'][name]=counts
        outputs.append({'name':name,'canonical_name':name,'categories':['APNs'],'routing':'direct',
                        'exact_count':len(exact),'suffix_count':len(suffix),'domain_keyword_count':len(keywords),
                        'ip_cidr_count':len(cidrs),'total':len(exact)+len(suffix)+len(keywords)+len(cidrs)})
    write_if_changed(root/'.ruleset'/'apns-report.json',(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    return outputs
