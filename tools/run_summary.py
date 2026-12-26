"""Render the GitHub Actions job summary using only this run's reports."""
import json
import os
from pathlib import Path

from daily_refresh import valid_commit, valid_run

STATE = Path('.ruleset')
HIGHLIGHTS = {
    'Business Allow', 'PrivateTracker', 'STUN', 'DNS Intl', 'China', 'China-Native',
    'Foreign Direct', 'DNS CN', 'AI Intl', 'AppleUpdate', 'Airwallex',
}


def sources(sync):
    v2fly, agh, ai = sync['v2fly'], sync['agh'], sync['ai_providers']
    domains = sum(row['candidate_domain_records'] for row in ai.get('providers', {}).values())
    ips = ai.get('ip_candidate_status_counts', {}).get('candidate', ai.get('ip_candidate_count', 0))
    return [
        '### Sources and classification',
        f"- V2Fly: `{v2fly['mode']}` at `{v2fly['commit']}`",
        f"- AGH: `{agh['mode']}`; AI list: `{ai['mode']}`",
        f"- Classification: `{sync['classification']}`; new V2Fly service-tag groups: {sync['new_service_candidates']}; "
        f"new category tags: {len(sync['new_category_tags'])}",
        f"- MetaCubeX difference groups: {sync['metacube']['candidate_count']}; "
        f"AI missing-domain candidates: {domains}; AI IP candidates: {ips}",
        f"- DNS acceleration coverage hints: {sync['dnsmasq']['coverage_missing']}; separate DNS policies; "
        f"AGH additions: {len(agh['new_block_domains'])} block and {len(agh['new_watch_domains'])} watch signals",
    ]


def review(report):
    def decisions(kind):
        counts = report['counts'][kind]
        return ', '.join(f'{action}={counts[action]}' for action in ('approve', 'defer', 'reject'))

    return [
        '### Review decisions',
        f"- Domain: {decisions('domain')}; IP: {decisions('ip')}",
        f"- Approved decisions in outputs: {report['publication_check']}",
        f"- Notifications: `{report['notifications']}`",
    ]


def build_summary(build):
    blocking, pcdn = build['blocking'], build['pcdn']
    return [
        '### Build',
        f"- Rule files generated: {build['generated_rule_sets']}",
        f"- Compiled this run: `{json.dumps(build['compiled_this_run'], sort_keys=True)}`",
        *(f"- {row['name']}: {row['total']:,} rules" for row in build['rules']
          if row['name'] != 'pcdn' and (row['name'] in blocking or row['name'] in HIGHLIGHTS)),
        f"- Ads and optional Business Allow suffixes: {build['business_allow']['count']}; "
        f"checked blocker sets (Ads/PCDN/Privacy included): {len(blocking)}",
        f"- PCDN: {pcdn['input_rules']} total rules ({pcdn['domain_rules']} domain rules). "
        f"{pcdn['removed_from_other_rulesets']} overlaps removed from ordinary subscriptions.",
    ]


def require_inputs(proof, build, sync, upstream, **extra):
    expected = dict(source_sha256=build['source']['sha256'], v2fly_commit=sync['v2fly']['commit'],
                    loyalsoldier_tag=upstream['tag'], **extra)
    for key, value in expected.items():
        if not value or proof.get(key) != value:
            raise ValueError(f'missing or different {key}')


def routing_quality(report, build, sync, upstream):
    require_inputs(report['provenance'], build, sync, upstream,
                   build_inventory_sha256=build['inventory_sha256'],
                   client_artifacts_sha256=build['client_artifacts_sha256'],
                   compiler_sha256=build['compiler_sha256'], geosite_sha256=upstream['sha256'])
    risk = report['risk_gate']
    if risk['status'] != 'passed' or risk['new'] != []:
        raise ValueError('quality risk gate did not pass')
    protection, brand, upstream = report['protection'], report['brand_review'], report['upstream']
    return [
        '### Routing quality',
        f"- Reviewed overlaps: {len(report['overlaps'])}. Normal hosts checked: {len(protection['normal_hosts'])}.",
        f"- Route checks: {len(protection['cases'])}. Shared tenants: {len(protection['shared_tenants'])}. "
        f"Blocked child hosts: {len(protection['blocked_children'])}.",
        f"- Brand review vs registry: {brand['new']} new, {brand['changed']} changed, {brand['removed']} removed.",
        f"- Brand decisions: {brand['approved']} narrowed to {brand['exact_hosts']} exact hosts, "
        f"{brand['limited']} kept narrow, {brand['covered']} covered, {brand['excluded']} excluded, "
        f"{brand['deferred']} awaiting evidence.",
        f"- Held source records: {len(report['held'])}. "
        f"Additional domestic names held for review: {len(report['regional_quality_holds'])}.",
        f"- Upstream coverage by group: unmapped {upstream['counts']}, same name {upstream['same_name_counts']}.",
        f"- Apple aliases retained outside product subscriptions: {sum(map(len, report['apple_brand_only'].values()))}. "
        f"Additional iCloud reviews: {len(report['icloud_usage_review'])}.",
        f"- Existing services confirmed by registrant: {len(report.get('registered_services', []))}. "
        f"Existing names to review: {len(report['review_candidates'])}. "
        f"Subscription pairs sharing IP ranges: {len(report['ip']['intersections'])}.",
    ]


def publication_changes(delta, quality, build, sync, upstream):
    require_inputs(delta['provenance'], build, sync, upstream)
    if delta['provenance']['status'] != 'passed':
        raise ValueError('publication was not verified')
    if quality and delta['baseline'] != quality['risk_gate']['baseline_commit']:
        raise ValueError('different publication and risk baselines')
    lines = [
        '### Changes since the previous full publication',
        f"- Baseline: `{delta['baseline']}`. Changed subscriptions: {len(delta['rules'])}.",
        f"- New: {len(delta['added'])}. Removed: {len(delta['removed'])}. Large changes: {len(delta['large_changes'])}.",
    ]
    if quality:
        lines.append(f"- Blocker-only entries across unmapped groups: {quality['upstream']['blocker_only']:,}.")
    return [*lines, '- Details: `.ruleset/publication-changes.json`']


def require_current(data, run, prefix=''):
    if (str(data[prefix + 'run_id']), str(data[prefix + 'run_attempt'])) != run:
        raise ValueError('different run or attempt')


def require_build_base(data, base):
    if not valid_commit(base) or data.get('build_base_sha') != base:
        raise ValueError('missing or different build_base_sha')


def geosite(geo, run, build, sync):
    # The audit has no run ID. verify_site checks its contents against this build's GeoSite resource.
    manifest = json.loads(Path('Geo/manifest.json').read_bytes())
    require_current(manifest, run)
    site = manifest['resources']['GeoSite.dat']
    require_current(site, run, 'github_')
    if (not build['inventory_sha256'] or not build['client_artifacts_sha256'] or
            site['build_inventory_sha256'] != build['inventory_sha256'] or
            site['client_artifacts_sha256'] != build['client_artifacts_sha256'] or
            any(not geo[key] or site['supplement'][key] != geo[key] for key in ('tag', 'sha256'))):
        raise ValueError('GeoSite manifest does not match this build')
    audit = json.loads((STATE / 'geosite-audit.json').read_bytes())
    if (not site['v2fly_commit'] or site['v2fly_commit'] != sync['v2fly']['commit'] or
            audit['v2fly_commit'] != site['v2fly_commit'] or
            audit['source'] != site['supplement']):
        raise ValueError('GeoSite audit does not match this manifest')
    changes = audit['release_changes']
    lines = [
        '### GeoSite',
        f"- Loyalsoldier: `{geo['tag']}` ({geo['mode']}). Brands compared: {audit['brands_checked']}.",
        f"- Release changes: +{len(changes['added'])} / -{len(changes['removed'])}. "
        f"Unmapped codes: {len(audit['unmapped_upstream'])}.",
    ]
    for key in ('CHINA', 'ADS', 'AI-INTL'):
        counts = audit['comparisons'][key]
        lines.append(f"- {key}: upstream only {counts['upstream_only']:,}, local only {counts['local_only']:,}. Review only.")
    return lines


def lifecycle(report):
    outcomes = report['outcomes']
    return [
        '### Lifecycle',
        *(f'- **Warning** {warning}' for warning in report.get('warnings', [])),
        f"- DNS review: {report['tracked_domains']} domains. Skipped {report['managed_by_fastoo']} current fastoo entries.",
        f"- Probed: {report['probed']}; success: {outcomes['success']}; failure: {outcomes['fail']}; "
        f"inconclusive: {outcomes['inconclusive']}; NS only: {outcomes['delegated']}",
        f"- Due: {report['due']}; backlog: {report['backlog']}; temporary: {report['temporary_records']}; "
        f"confirmed dead: {report['dead_records']}; recovered: {report['recovered']}",
        *(f"- {name}: {sum(group.values())} checked, {group.get('fail', 0)} failed, "
          f"{group.get('inconclusive', 0)} inconclusive"
          for name, group in report.get('sample_groups', {}).items()),
        f"- DNS retries: {report.get('retry_count', 0)}. Observation changes: "
        f"{sum(report.get('observation_changes', {}).values())}. Manual reviews: {len(report.get('manual_review', {}))}.",
        f"- Exempt domains: {len(report.get('exempt_domains', []))}. "
        f"Monitored storage endpoints: {len(report.get('storage_monitored', []))}.",
        f"- Pending human review: {sum(r['policy'] == 'priority' for r in report.get('review_queue', {}).values())} "
        f"priority, {sum(r['policy'] == 'manual' for r in report.get('review_queue', {}).values())} exact. "
        f"Protected services: {len(report.get('preserved_services', []))}. "
        f"Block-only exclusions: {len(report.get('block_only', []))}.",
        f"- DNSSEC issues: {report.get('dns_issues', {}).get('dnssec', 0)}. "
        f"Refused: {report.get('dns_issues', {}).get('refused', 0)}. "
        f"IPv6 answers: {len(report.get('ipv6_fallbacks', []))}. "
        f"Representative hosts checked: {len(report.get('representatives', {}))}.",
        f"- AliDNS secondary checks: {report.get('auxiliary_queries', 0)} domains, "
        f"{len(report.get('auxiliary_addresses', []))} with addresses (diagnostic only).",
        f"- IP tracked: {report['tracked_ips']}; IPs are probed only when an explicit service endpoint is registered; "
        'ICMP ping is not used.',
    ]


def render_summary(env):
    run = env.get('GITHUB_RUN_ID') or 'unknown', env.get('GITHUB_RUN_ATTEMPT') or 'unknown'
    result = env.get('RUN_RESULT') or 'unknown'
    base = env.get('BUILD_BASE_SHA')
    lines = []
    missing = []

    def add(name, format_section, *args, output=lines):
        current = None
        try:
            data = json.loads((STATE / f'{name}.json').read_bytes())
            if name != 'quality-report':
                require_current(data, run, 'github_' if name == 'build-manifest' else '')
            if name in ('build-manifest', 'publication-changes'):
                require_build_base(data, base)
            if name in ('quality-report', 'publication-changes'):
                require_current(data['provenance'], run, 'github_')
                require_build_base(data['provenance'], base)
            if name == 'loyalsoldier-sync':
                # A bad GeoSite audit does not invalidate the current source report.
                current = data
            section = format_section(data, *args)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f'Skipping {name}: {error}')
            missing.append('GeoSite' if name == 'loyalsoldier-sync' else name)
            return current
        output.extend(['', *section])
        return data

    mode = env.get('RUN_MODE')
    if mode == 'skip':
        lines.append('Daily refresh already verified. No duplicate publication.' if result == 'success'
                     else 'Daily refresh skipped.')
    elif mode == 'icons':
        lines.append('Icon-only update. No full refresh recorded.')
    elif mode != 'full':
        missing.append('build mode')
    elif not valid_run(*run):
        missing.append('run ID or attempt')
    else:
        sync = add('sync-report', sources)
        add('review-report', review)
        build = add('build-manifest', build_summary)
        if build and result == 'success':
            # Validate the source first, but keep the GeoSite section after the publication comparison.
            geo_lines = []
            upstream = add('loyalsoldier-sync', geosite, run, build, sync, output=geo_lines)
            quality = add('quality-report', routing_quality, build, sync, upstream)
            add('publication-changes', publication_changes, quality, build, sync, upstream)
            lines.extend(geo_lines)
        add('lifecycle-report', lifecycle)

    if missing:
        if result == 'success':
            result = 'unverified'
        lines.insert(0, '- Unavailable for this run and attempt: ' + ', '.join(missing))
    header = [
        f'## Ruleset run {run[0]} (attempt {run[1]})', '',
        f'- Result: **{result}**', f"- Trigger: `{env.get('GITHUB_EVENT_NAME', 'unknown')}`",
        f"- Build base: `{env.get('BUILD_BASE_SHA', 'local')}`",
    ]
    return '\n'.join(header + lines) + '\n'


if __name__ == '__main__':
    summary = render_summary(os.environ)
    if path := os.getenv('GITHUB_STEP_SUMMARY'):
        with open(path, 'a', encoding='utf-8') as output:
            output.write(summary)
        print('Run summary written:', os.getenv('GITHUB_RUN_ID'), os.getenv('GITHUB_EVENT_NAME'))
    else:
        print(summary, end='')
