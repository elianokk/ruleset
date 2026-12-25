import sys
from pathlib import Path

from build import parse_canonical_lines, valid_host, write_json
from review import valid_evidence_url


def catalog_brand_names(brands, products, tags):
    names = {brand['source_tag']: brand['name'] for brand in brands}
    if len(names) != len(brands):
        raise RuntimeError('business catalog has duplicate brand source tags')
    if len(set(names.values())) != len(brands):
        raise RuntimeError('business catalog has duplicate brand names')
    for tag in names:
        if tag not in tags:
            raise RuntimeError(f'brand source tag is missing from the pinned snapshot: {tag}')
    for product in products:
        missing = sorted(set(product.get('tags', [])) - tags)
        if missing:
            raise RuntimeError(f'{product["name"]} references missing source tags: {missing}')
    return names


def reviewed_suffixes(brand, review_index):
    name = brand['name']
    roots = set(brand['reviewed_suffixes'])
    if any('.' not in root or not valid_host(name, root) for root in roots):
        raise RuntimeError(f'Invalid reviewed suffix for {name}')
    links = brand.get('evidence')
    if not links or any(not valid_evidence_url(url, https_only=True) for url in links):
        raise RuntimeError(f'Missing brand evidence: {name}')
    registered = {key[3] for key, (group, _) in review_index.items()
                  if key[0] == name and key[2] == 'domain' and group['decision'] == 'catalog'}
    if roots != registered:
        raise RuntimeError(f'Review registry differs from {name} catalog: {sorted(roots ^ registered)}')
    return roots


def official_hosts(product, name):
    for host in product.get('hosts', []):
        kind, value = host.get('kind'), host.get('value')
        value = value.lower().rstrip('.') if isinstance(value, str) else ''
        if kind not in {'exact', 'suffix'} or not valid_host(name, value):
            raise RuntimeError(f'{name} has an invalid official host selector: {host}')
        evidence_url = host.get('evidence_url', product.get('evidence_url', ''))
        if not valid_evidence_url(evidence_url, https_only=True):
            raise RuntimeError(f'{name} has a host selector without HTTPS evidence')
        for field in ('allow_when_blocking', 'preserve_in_brand'):
            if not isinstance(host.get(field, False), bool):
                raise RuntimeError(f'{name}: {field} must be a boolean for {value}')
        source = 'audited-service-host' if name == 'iMessage' else 'audited-official-host'
        yield kind, value, {'source': source, 'url': evidence_url, 'note': product.get('evidence_note', ''),
                            'required_allowlist': host.get('allow_when_blocking', False),
                            'preserve_in_brand': host.get('preserve_in_brand', False)}


def approved_host_facts(roots, approved):
    for root in roots:
        if '/' in root or root not in approved:
            continue
        entry = approved[root]
        hosts, url = entry.get('hosts'), entry.get('evidence_url')
        if (entry.get('scope') != 'exact_host_only' or not isinstance(hosts, list) or not hosts
                or not valid_evidence_url(url, https_only=True)
                or not all(isinstance(host, str) and valid_host('', host) for host in hosts)):
            raise RuntimeError(f'Invalid exact-host approval for {root}')
        for host in hosts:
            yield 'exact', host, {'source': 'audited-official-host', 'url': url}


def empty_reason(statuses, candidate_count):
    if any(status.startswith('excluded/held:') for status in statuses):
        return 'held-with-candidates' if candidate_count else 'held-no-source-seed'
    if 'unsupported-only' in statuses:
        return 'unsupported-only'
    if candidate_count:
        return 'source-present-unresolved'
    return 'no-source-seed' if 'no source/seed' in statuses else 'unexplained-empty'


def verify_classification_scope(previous, current, migrations, previous_v2fly, report):
    from service_policy import check_migrations

    changes = find_unexplained_shrink(previous, current)
    blocked = check_migrations(changes, current, migrations, previous_v2fly=previous_v2fly)
    write_json(report, {
        'status': 'blocked' if blocked else 'passed',
        'removed_files': len(blocked),
        'removed_facts': sum(item['removed_count'] for item in blocked),
        'items': blocked,
    })
    if blocked:
        for entry in blocked[:12]:
            sample = ', '.join(f"{r['kind']}:{r['value']}" for r in entry['removed'][:5])
            print(f"Blocked {entry['file']} ({entry['removed_count']} removals): {sample}", file=sys.stderr)
        raise RuntimeError(f'classification would remove existing canonical facts; see {report}')


def pending_brand_entries(records, managed):
    """Only skip matching hostnames. A keyword or regex has a different scope."""
    return sorted({r.raw for r in records if r.kind not in {'domain', 'full'} or r.value not in managed})


def read_canonical_snapshot(directory: Path) -> dict[str, set[tuple[str, str]]]:
    """Read all existing canonical files before a classification run."""
    if not directory.is_dir():
        return {}
    return {
        path.name: parse_canonical_lines(path.read_text('utf-8-sig').splitlines(), source=path)
        for path in directory.glob('*.canonical.txt')
        if path.is_file()
    }


def _current_covers(kind: str, value: str, current: set[tuple[str, str]]) -> bool:
    """Return whether the new rules preserve the old match scope."""
    if (kind, value) in current:
        return True
    labels = value.split('.')
    return any(('suffix', '.'.join(labels[i:])) in current for i in range(len(labels)))


def find_unexplained_shrink(
    previous: dict[str, set[tuple[str, str]]],
    current: dict[str, set[tuple[str, str]]],
) -> list[dict]:
    """Find facts removed by classification without an explicit retirement record.

    Classification is intentionally additive by default.  An upstream removal may be
    legitimate, but it must be reviewed and explicitly retired before publication;
    silently rewriting a named service to a smaller or empty ruleset is unsafe.
    """
    report = []
    for filename, old_facts in sorted(previous.items()):
        new_facts = current.get(filename, set())
        removed = sorted(
            (kind, value) for kind, value in old_facts
            if not _current_covers(kind, value, new_facts)
        )
        if removed:
            report.append({
                'file': filename,
                'removed_count': len(removed),
                'removed': [
                    {'kind': kind, 'value': value}
                    for kind, value in removed
                ],
                'status': 'blocked-unreviewed-shrink',
            })
    return report
