from pathlib import Path
from typing import Iterable


def pending_brand_entries(records, managed):
    """Only skip matching hostnames. A keyword or regex has a different scope."""
    return sorted({r.raw for r in records if r.kind not in {'domain', 'full'} or r.value not in managed})


def parse_canonical_lines(lines: Iterable[str]) -> set[tuple[str, str]]:
    """Return canonical facts with their exact/suffix match type preserved."""
    facts: set[tuple[str, str]] = set()
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('+.'):
            kind, value = 'suffix', line[2:].strip()
        elif ',' in line:
            rule_kind, value = (part.strip() for part in line.split(',', 1))
            kind = {'DOMAIN': 'exact', 'DOMAIN-SUFFIX': 'suffix'}.get(rule_kind)
            if kind is None:
                continue
        else:
            kind, value = 'exact', line
        value = value.lower().rstrip('.')
        if value:
            facts.add((kind, value))
    return facts


def read_canonical_snapshot(directory: Path) -> dict[str, set[tuple[str, str]]]:
    """Read all existing canonical files before a classification run."""
    if not directory.is_dir():
        return {}
    return {
        path.name: parse_canonical_lines(path.read_text('utf-8-sig').splitlines())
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
