"""One published full refresh per Beijing service day. Called under workflow concurrency."""
import datetime as dt
import json
import os
from pathlib import Path
import sys
import subprocess

BEIJING = dt.timezone(dt.timedelta(hours=8))
ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / '.ruleset'
MARKER = STATE / 'last-full-check.json'


def should_skip(event, now, record, *, cutoff=None):
    if event != 'schedule' or not isinstance(record, dict) or record.get('status') != 'verified':
        return False
    run_id, attempt = str(record.get('run_id', '')), str(record.get('attempt', ''))
    if not (run_id.isascii() and run_id.isdigit() and attempt.isascii() and attempt.isdigit()):
        return False
    published_sha = str(record.get('published_sha', ''))
    if len(published_sha) != 40 or any(c not in '0123456789abcdef' for c in published_sha):
        return False
    if record.get('event') not in {'schedule', 'push', 'workflow_dispatch'}:
        return False
    try:
        started = dt.datetime.fromisoformat(record['started_at'])
        completed = dt.datetime.fromisoformat(record['verified_at'])
        if any(value.utcoffset() is None for value in (now, started, completed)):
            return False
        now = now.astimezone(BEIJING)
        started = started.astimezone(BEIJING)
        completed = completed.astimezone(BEIJING)
        cutoff = cutoff or now.replace(hour=3, minute=30, second=0, microsecond=0)
        return cutoff <= started <= completed <= now
    except (KeyError, ValueError, TypeError, OverflowError):
        return False


def check_published(now, marker, run, *, head=None, parent=None):
    # A delayed check before 03:30 belongs to the previous service day.
    local = now.astimezone(BEIJING)
    cutoff = local.replace(hour=3, minute=30, second=0, microsecond=0)
    if local < cutoff:
        cutoff -= dt.timedelta(days=1)
    if not should_skip('schedule', local, marker, cutoff=cutoff):
        raise ValueError(f'No verified refresh on main since {cutoff.isoformat()}')
    if (run.get('head_branch') != 'main' or run.get('path') != '.github/workflows/build-and-publish.yml'
            or str(run.get('id')) != str(marker['run_id']) or run.get('event') != marker['event']
            or str(run.get('run_attempt')) != str(marker['attempt'])
            or run.get('conclusion') != 'success'):
        raise ValueError('Publication does not match a successful main build')
    if head is None:
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    if parent is None:
        parent = subprocess.check_output(['git', 'rev-parse', 'HEAD^'], cwd=ROOT, text=True).strip()
    if (len(head) != 40 or any(c not in '0123456789abcdef' for c in head) or
            len(parent) != 40 or any(c not in '0123456789abcdef' for c in parent)):
        raise ValueError('Current main commit identity is invalid')
    if marker.get('published_sha') != parent:
        raise ValueError('Publication marker is not bound to the current main publication commit')


def check(now):
    marker = json.loads(MARKER.read_bytes())
    run_id, attempt = str(marker['run_id']), str(marker['attempt'])
    if not all(v.isascii() and v.isdigit() for v in (run_id, attempt)):
        raise ValueError('Invalid publication marker')
    run = json.loads(subprocess.check_output([
        'gh', 'api', f'repos/{{owner}}/{{repo}}/actions/runs/{run_id}/attempts/{attempt}']))
    check_published(now, marker, run)
    message = (f"Verified {marker['verified_at']} via {marker['event']} in run {run_id}. "
               f"GitHub reported completion at {run['updated_at']}.")
    print(message)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf8') as output:
        print(message, file=output)


def gate(now):
    try:
        record = json.loads(MARKER.read_bytes())
    except (FileNotFoundError, ValueError):
        record = None
    skip = should_skip(os.environ['GITHUB_EVENT_NAME'], now, record)
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf8') as output:
        print(f'skip={str(skip).lower()}', file=output)
        print(f'started_at={now.isoformat()}', file=output)
    if skip:
        print('Already verified after 03:30 Beijing time. No second refresh.')


def verify_inputs(sync, lifecycle, build, geo, upstream, run_id, attempt):
    for name, report in [('sync', sync), ('lifecycle', lifecycle), ('build', build),
                         ('Geo', geo), ('Loyalsoldier', upstream)]:
        prefix = 'github_' if name == 'build' else ''
        if (str(report.get(prefix + 'run_id')) != run_id or
                str(report.get(prefix + 'run_attempt')) != attempt):
            raise ValueError(f'Missing current-run report for {name} ({run_id}/{attempt})')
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


def record_success(now):
    def read(name):
        return json.loads((STATE / name).read_bytes())
    run_id, attempt = os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_RUN_ATTEMPT']
    event = os.environ['GITHUB_EVENT_NAME']
    if not (run_id.isascii() and run_id.isdigit() and attempt.isascii() and attempt.isdigit()):
        raise ValueError('Missing or invalid GitHub run identity; refusing to mark refresh verified')
    if event not in {'schedule', 'push', 'workflow_dispatch'}:
        raise ValueError(f'Unexpected event for full refresh: {event}')
    verify_inputs(read('sync-report.json'), read('lifecycle-report.json'), read('build-manifest.json'),
                  read('../Geo/manifest.json'), read('loyalsoldier-sync.json'), run_id, attempt)
    publication = read('publication-changes.json')
    if (publication.get('run_id') != run_id or publication.get('run_attempt') != attempt or
            publication.get('provenance', {}).get('status') != 'passed'):
        raise ValueError('Publication changes are not verified for the current run')
    data = {'status':'verified', 'started_at':os.environ['STARTED_AT'],
            'sources_ready_at':os.environ['SOURCES_READY_AT'], 'verified_at':now.isoformat(),
            'event':event, 'run_id':run_id, 'attempt':attempt, 'published_sha': None}
    # This file becomes visible to the next run only if the same git push succeeds.
    MARKER.write_text(json.dumps(data, indent=2)+'\n', encoding='utf8', newline='\n')


if __name__ == '__main__':
    {'gate':gate, 'record':record_success, 'check':check}[sys.argv[1]](dt.datetime.now(BEIJING))
