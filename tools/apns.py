from __future__ import annotations

import ipaddress
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / '.ruleset' / 'apns.txt'
DOMAIN_KINDS = ('DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD')
IP_KINDS = ('IP-CIDR', 'IP-CIDR6')
KINDS = DOMAIN_KINDS + IP_KINDS


def load() -> dict[str, set[str]]:
    rules = {kind: set() for kind in KINDS}
    for number, raw in enumerate(SOURCE.read_text('utf-8-sig').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        kind, sep, value = line.partition(',')
        if not sep or kind not in KINDS:
            raise ValueError(f'{SOURCE}:{number}: unsupported rule: {raw}')
        if kind in DOMAIN_KINDS:
            value = value.lower().rstrip('.')
            if not value or ',' in value or any(ch.isspace() for ch in value):
                raise ValueError(f'{SOURCE}:{number}: invalid domain rule')
            if kind != 'DOMAIN-KEYWORD':
                from build import RULE_DOMAIN_RE
                if not RULE_DOMAIN_RE.fullmatch(value):
                    raise ValueError(f'{SOURCE}:{number}: invalid domain: {value}')
            rules[kind].add(value)
            continue
        cidr, sep, option = value.partition(',')
        try:
            network = ipaddress.ip_network(cidr, strict=True)
        except ValueError as exc:
            raise ValueError(f'{SOURCE}:{number}: invalid CIDR: {cidr}') from exc
        expected_version = 4 if kind == 'IP-CIDR' else 6
        if network.version != expected_version:
            raise ValueError(f'{SOURCE}:{number}: address family mismatch')
        if sep and option != 'no-resolve':
            raise ValueError(f'{SOURCE}:{number}: unsupported IP option: {option}')
        prefix = network.with_prefixlen
        alternate = prefix if option else prefix + ',no-resolve'
        if alternate in rules[kind]:
            raise ValueError(f'{SOURCE}:{number}: conflicting IP options for {prefix}')
        rules[kind].add(prefix + sep + option)
    if not any(rules.values()):
        raise ValueError('APNs source is empty')
    if not any(rules[kind] for kind in DOMAIN_KINDS) or not any(rules[kind] for kind in IP_KINDS):
        raise ValueError('APNs must contain both domain and IP rules')
    return rules


def _sorted_cidrs(values: set[str]) -> list[str]:
    def sort_key(item):
        network = ipaddress.ip_network(item.partition(',')[0])
        return network.version, network

    return sorted(values, key=sort_key)


def _domain_lines(exact: set[str], suffix: set[str], keywords: set[str]) -> list[str]:
    return ([f'DOMAIN,{value}' for value in sorted(exact)]
            + [f'DOMAIN-SUFFIX,{value}' for value in sorted(suffix)]
            + [f'DOMAIN-KEYWORD,{value}' for value in sorted(keywords)])


def render(root: Path, mihomo: Path | None, singbox: Path | None, roundtrip=True, skip_compile=False):
    from build import CLIENTS, write_if_changed, compile_mrs, compile_ip_mrs, compile_srs, safe_name

    rules = load()
    exact = set(rules['DOMAIN'])
    suffix = set(rules['DOMAIN-SUFFIX'])
    keywords = set(rules['DOMAIN-KEYWORD'])
    ipv4 = _sorted_cidrs(rules['IP-CIDR'])
    ipv6 = _sorted_cidrs(rules['IP-CIDR6'])
    cidrs = [value.split(',', 1)[0] for value in ipv4 + ipv6]
    domain_lines = _domain_lines(exact, suffix, keywords)
    ip_lines = [f'IP-CIDR,{value}' for value in ipv4] + [f'IP-CIDR6,{value}' for value in ipv6]
    report = {
        'source_rules': sum(map(len, rules.values())),
        'counts': {kind: len(values) for kind, values in rules.items()},
        'policy': 'direct',
        'logical_rule_sets': 1,
        'domain_before_ip': True,
        'formats': {},
    }
    artifacts = {}

    for client, extension in CLIENTS.items():
        folder = root / client
        base = folder / (safe_name('APNs') + extension)
        if client in {'Mihomo', 'Stash'}:
            domain_path = folder / 'APNs.mrs'
            ip_path = folder / 'APNs-IP.mrs'
            # MRS stores one match behavior per file, so retain the requested two-file form.
            if not skip_compile:
                if client == 'Mihomo':
                    compile_mrs(mihomo, 'APNs', sorted(exact), sorted(suffix), domain_path, roundtrip=roundtrip)
                    compile_ip_mrs(mihomo, 'APNs-IP', cidrs, ip_path, roundtrip=roundtrip, exact_cidrs=True)
                else:
                    write_if_changed(domain_path, (root / 'Mihomo' / 'APNs.mrs').read_bytes())
                    write_if_changed(ip_path, (root / 'Mihomo' / 'APNs-IP.mrs').read_bytes())
            # Do not emit an additional YAML companion for the unrepresentable keyword rule.
            (folder / 'APNs.yaml').unlink(missing_ok=True)
            artifacts[client] = ['APNs.mrs', 'APNs-IP.mrs']
            report['formats'][client] = {
                'domain_file': 'APNs.mrs', 'ip_file': 'APNs-IP.mrs',
                'unrepresented': [f'DOMAIN-KEYWORD,{value}' for value in sorted(keywords)],
            }
            continue

        if client == 'sing-box':
            extra = {'domain_keyword': sorted(keywords), 'ip_cidr': cidrs}
            item = {}
            if exact:
                item['domain'] = sorted(exact)
            if suffix:
                item['domain_suffix'] = sorted(suffix)
            item.update(extra)
            json_path = folder / 'APNs.json'
            srs_path = folder / 'APNs.srs'
            write_if_changed(json_path, (json.dumps({'version': 2, 'rules': [item]}, ensure_ascii=False, indent=2) + '\n').encode())
            if not skip_compile:
                compile_srs(singbox, 'APNs', sorted(exact), sorted(suffix), srs_path, extra, roundtrip=roundtrip)
            artifacts[client] = ['APNs.srs', 'APNs.json']
            report['formats'][client] = {'combined_file': 'APNs.srs', 'source_file': 'APNs.json'}
            continue

        if client == 'Egern':
            groups = [('domain_set', exact), ('domain_suffix_set', suffix),
                      ('domain_keyword_set', keywords), ('ip_cidr_set', set(cidrs))]
            output = []
            for key, values in groups:
                if values:
                    output.append(key + ':')
                    output.extend('  - ' + json.dumps(value, ensure_ascii=False) for value in sorted(values))
            write_if_changed(base, ('\n'.join(output) + '\n').encode())
            artifacts[client] = ['APNs.yaml']
            report['formats'][client] = {'combined_file': 'APNs.yaml'}
            continue

        if client == 'Quantumult-X':
            output = ([f'host,{value},direct' for value in sorted(exact)]
                      + [f'host-suffix,{value},direct' for value in sorted(suffix)]
                      + [f'host-keyword,{value},direct' for value in sorted(keywords)]
                      + [f'ip-cidr,{value.split(",", 1)[0]},direct,no-resolve' for value in ipv4]
                      + [f'ip6-cidr,{value.split(",", 1)[0]},direct,no-resolve' for value in ipv6])
        else:
            output = domain_lines + ip_lines
        write_if_changed(base, ('\n'.join(output) + '\n').encode())
        artifacts[client] = [base.name]
        report['formats'][client] = {'combined_file': base.name, 'domain_lines': len(domain_lines), 'ip_lines': len(ip_lines)}

    report_path = root / '.ruleset' / 'apns-report.json'
    write_if_changed(report_path, (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    return [{
        'name': 'APNs', 'canonical_name': 'APNs', 'categories': ['APNs'], 'routing': 'direct',
        'exact_count': len(exact), 'suffix_count': len(suffix), 'domain_keyword_count': len(keywords),
        'ip_cidr4_count': len(ipv4), 'ip_cidr6_count': len(ipv6), 'ip_cidr_count': len(cidrs),
        'domain_count': len(exact) + len(suffix) + len(keywords),
        'total': len(exact) + len(suffix) + len(keywords) + len(cidrs),
        'client_artifacts': artifacts,
    }]
