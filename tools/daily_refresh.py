"""One published full refresh per Beijing service day. Called under workflow concurrency."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys

BEIJING = dt.timezone(dt.timedelta(hours=8))
ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / '.ruleset'
MARKER = STATE / 'last-full-check.json'
PUBLICATION_PATHS = ('.', ':(top,exclude)Profiles/')
EVENTS = ('schedule', 'push', 'workflow_dispatch')


def valid_run(run_id, attempt):
    return all(isinstance(value, str) and re.fullmatch('[1-9][0-9]*', value) for value in (run_id, attempt))


def valid_commit(value):
    return isinstance(value, str) and value != '0' * 40 and re.fullmatch('[0-9a-f]{40}', value) is not None


def refresh_started(record, now):
    started = dt.datetime.fromisoformat(record['started_at'])
    completed = dt.datetime.fromisoformat(record['verified_at'])
    ready = dt.datetime.fromisoformat(record['sources_ready_at']) if 'sources_ready_at' in record else started
    if any(value.utcoffset() is None for value in (now, started, ready, completed)):
        raise ValueError('Refresh timestamps require a time zone')
    if not started <= ready <= completed <= now:
        raise ValueError('Refresh timestamps are out of order')
    return started


def should_skip(event, now, record, *, cutoff=None):
    if event != 'schedule' or not isinstance(record, dict) or record.get('status') != 'verified':
        return False
    run_id, attempt = str(record.get('run_id', '')), str(record.get('attempt', ''))
    if not valid_run(run_id, attempt) or not valid_commit(record.get('published_sha')):
        return False
    if record.get('event') not in EVENTS:
        return False
    try:
        started = refresh_started(record, now)
        cutoff = cutoff or now.astimezone(BEIJING).replace(hour=3, minute=30, second=0, microsecond=0)
        return cutoff <= started
    except (KeyError, ValueError, TypeError, OverflowError):
        return False


def publication_parent():
    # Skip temporary uploads on main. A mixed commit still invalidates the marker.
    return subprocess.check_output([
        'git', 'log', '-1', '--first-parent', '--format=%P', 'HEAD', '--', *PUBLICATION_PATHS,
    ], cwd=ROOT, text=True).strip()


def check_published(now, marker, run=None, *, head=None, parent=None):
    # A delayed check before 03:30 belongs to the previous service day.
    local = now.astimezone(BEIJING)
    cutoff = local.replace(hour=3, minute=30, second=0, microsecond=0)
    if local < cutoff:
        cutoff -= dt.timedelta(days=1)
    if not should_skip('schedule', now, marker, cutoff=cutoff):
        raise ValueError(f'No verified refresh on main since {cutoff.isoformat()}')
    if head is None:
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    if parent is None:
        parent = publication_parent()
    if not valid_commit(head) or not valid_commit(parent):
        raise ValueError('Current main commit identity is invalid')
    if marker.get('published_sha') != parent:
        raise ValueError('Publication marker is not bound to the current main publication commit')
    if run is None:
        run_id, attempt = marker['run_id'], marker['attempt']
        run = json.loads(subprocess.check_output([
            'gh', 'api', f'repos/{{owner}}/{{repo}}/actions/runs/{run_id}/attempts/{attempt}'], timeout=30))
    if not isinstance(run, dict):
        raise ValueError('Expected a GitHub workflow run object')
    if (run.get('head_branch') != 'main' or run.get('path') != '.github/workflows/build-and-publish.yml'
            or str(run.get('id')) != str(marker['run_id']) or run.get('event') != marker['event']
            or str(run.get('run_attempt')) != str(marker['attempt'])
            or run.get('conclusion') != 'success'):
        raise ValueError('Publication does not match a successful main build')
    return run


def check(now):
    marker = json.loads(MARKER.read_bytes())
    run = check_published(now, marker)
    run_id = marker['run_id']
    message = (f"Verified {marker['verified_at']} via {marker['event']} in run {run_id}. "
               f"GitHub reported completion at {run['updated_at']}.")
    print(message)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf8') as output:
        print(message, file=output)


def icons_only(event, before):
    if event != 'push' or not valid_commit(before):
        return False
    # Keep both sides of moves and raw paths, including non-ASCII icon names.
    paths = subprocess.check_output([
        'git', 'diff', '--no-renames', '--name-only', '-z', before, 'HEAD', '--', *PUBLICATION_PATHS,
    ], cwd=ROOT)
    return bool(paths) and all(path.startswith(b'icons/') for path in paths.split(b'\0') if path)


def gate(now):
    try:
        record = json.loads(MARKER.read_bytes())
    except (FileNotFoundError, ValueError):
        record = None
    event = os.environ['GITHUB_EVENT_NAME']
    mode = 'full'
    # A scheduled skip must be for today. The delayed daily check alone may look back before 03:30.
    if should_skip(event, now, record):
        try:
            check_published(now, record)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f'Cannot confirm previous publication, running full refresh: {exc}')
        else:
            mode = 'skip'
    elif icons_only(event, os.getenv('BEFORE_SHA')):
        mode = 'icons'
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf8') as output:
        print(f'mode={mode}', file=output)
        print(f'started_at={now.isoformat()}', file=output)
    print(f'Refresh mode: {mode}')


def verify_run_reports(run_id, attempt, **reports):
    if not valid_run(run_id, attempt):
        raise ValueError('Missing or invalid GitHub run identity')
    for name, report in reports.items():
        prefix = 'github_' if name == 'build' else ''
        if report.get(prefix + 'run_id') != run_id or report.get(prefix + 'run_attempt') != attempt:
            raise ValueError(f'Missing current-run report for {name} ({run_id}/{attempt})')


def verify_inputs(sync, lifecycle, build, geo, upstream, run_id, attempt):
    verify_run_reports(run_id, attempt, sync=sync, lifecycle=lifecycle, build=build, geo=geo, loyalsoldier=upstream)
    failed = []
    for name in ('v2fly', 'metacube', 'dnsmasq', 'agh', 'ai_providers', 'network', 'sukka'):
        entry = sync.get(name) or {}
        # AGH and AI providers reuse a snapshot after confirming the commit online.
        allowed = {'fresh', 'cached'} if name in {'agh', 'ai_providers'} else {'fresh'}
        if (not entry.get('commit') or entry.get('fetch_error') or entry.get('error') or
                entry.get('mode', 'fresh' if name in {'network', 'sukka'} else None) not in allowed):
            failed.append(name)
    resources = geo.get('resources', {})
    for name in ('Country.mmdb', 'ASN.mmdb', 'GeoIP.dat', 'GeoSite.dat'):
        entry = resources.get(name) or {}
        if not entry.get('sha256') or entry.get('latest_attempt_error') or entry.get('fetch_status') == 'cached':
            failed.append(name)
    supplement = (resources.get('GeoSite.dat') or {}).get('supplement', {})
    if (upstream.get('mode') != 'verified' or upstream.get('error') or
            any(not upstream.get(key) or upstream[key] != supplement.get(key) for key in ('tag', 'sha256'))):
        failed.append('upstream GeoSite')
    if lifecycle.get('probe_skipped_for_resolver_failure') is not False:
        failed.append('DNS resolver health')
    if failed:
        raise ValueError('Full refresh incomplete: ' + ', '.join(failed))


def publication_inputs(build, sync, upstream):
    """Identify the same build when comparing publications and recording the marker."""
    fields = {'github_run_id': build.get('github_run_id'), 'github_run_attempt': build.get('github_run_attempt'),
              'v2fly_commit': sync.get('v2fly', {}).get('commit'), 'loyalsoldier_tag': upstream.get('tag'),
              'source_sha256': build.get('source', {}).get('sha256'), 'build_base_sha': build.get('build_base_sha')}
    if not valid_commit(fields['build_base_sha']) or fields['build_base_sha'] != os.getenv('BUILD_BASE_SHA'):
        raise ValueError('Build manifest baseline does not match the checked-out main SHA')
    if not all(isinstance(value, str) and value for value in fields.values()):
        raise ValueError('Publication inputs are incomplete')
    return fields


def record_success(now):
    def read(name):
        return json.loads((STATE / name).read_bytes())

    run_id, attempt = os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_RUN_ATTEMPT']
    event = os.environ['GITHUB_EVENT_NAME']
    if event not in EVENTS:
        raise ValueError(f'Unexpected event for full refresh: {event}')
    sync = read('sync-report.json')
    build = read('build-manifest.json')
    upstream = read('loyalsoldier-sync.json')
    verify_inputs(sync, read('lifecycle-report.json'), build, read('../Geo/manifest.json'), upstream, run_id, attempt)
    publication = read('publication-changes.json')
    proof = publication.get('provenance') or {}
    expected = publication_inputs(build, sync, upstream)
    if (publication.get('run_id') != run_id or publication.get('run_attempt') != attempt or
            publication.get('build_base_sha') != expected['build_base_sha'] or
            proof.get('status') != 'passed' or
            any(proof.get(key) != value for key, value in expected.items())):
        raise ValueError('Publication changes are not verified for the current run')
    data = {'status': 'verified', 'started_at': os.environ['STARTED_AT'],
            'sources_ready_at': os.environ['SOURCES_READY_AT'], 'verified_at': now.isoformat(),
            'event': event, 'run_id': run_id, 'attempt': attempt, 'published_sha': None}
    refresh_started(data, now)
    # The next run can skip only after the workflow binds published_sha in the follow-up commit.
    write_marker(data)


def write_marker(data):
    MARKER.write_text(json.dumps(data, indent=2) + '\n', encoding='utf8', newline='\n')


def bind(now):
    data = json.loads(MARKER.read_bytes())
    run_id, attempt = os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_RUN_ATTEMPT']
    if (not valid_run(run_id, attempt) or data.get('status') != 'verified'
            or data.get('run_id') != run_id or data.get('attempt') != attempt
            or data.get('event') != os.environ['GITHUB_EVENT_NAME'] or data.get('published_sha', '') is not None):
        raise ValueError('Expected an unbound verified refresh from this run and attempt')
    refresh_started(data, now)
    published = os.environ['PUBLISHED_SHA']
    if not valid_commit(published) or published != subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip():
        raise ValueError('Confirmed remote publication does not match the local commit')
    write_marker(dict(data, published_sha=published))


if __name__ == '__main__':
    {'gate': gate, 'record': record_success, 'bind': bind, 'check': check}[sys.argv[1]](dt.datetime.now(BEIJING))
