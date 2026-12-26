from __future__ import annotations
from collections import Counter
from contextlib import ExitStack
import concurrent.futures
import datetime as dt
import hashlib
import ipaddress
import json
import os
import socket
import sys
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import dns.exception
import dns.rcode
import dns.rdatatype
import dns.resolver
from build import (CACHE, DIRECT_CATEGORIES, LIFECYCLE_EXCEPTIONS, STATE, load_rows,
                   snapshot_domains, write_if_changed)
from service_policy import MAINLAND_OSS_SUFFIXES

TEMP = STATE / 'temporary.jsonl'
DEAD = STATE / 'dead.jsonl'
MAX_PROBES = int(os.getenv('RULESET_MAX_DNS_PROBES', '5000'))
WORKERS = int(os.getenv('RULESET_DNS_WORKERS', '48'))
RESOLVERS = ['1.1.1.1', '8.8.8.8']
FAKE_IP_RANGE = ipaddress.ip_network('198.18.0.0/15')
OBSERVATION_DAYS = (3, 6, 9)
FAILURE_DAYS = 10
ACTIVE_RECHECK_DAYS = 30
DEAD_RECHECK_DAYS = 90
REVIEW_DAYS = 7
RETRY_LIMIT = 128
RETRY_WORKERS = 12
RETRY_LIFETIME = 5.0


def today():
    try:
        zone = ZoneInfo('Asia/Singapore')
    except ZoneInfoNotFoundError:
        zone = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.now(zone).date()


def read_jsonl(path):
    rows = {}
    if not path.exists():
        return rows
    temporary = path.name == TEMP.name
    for number, line in enumerate(path.read_text('utf-8-sig').split('\n'), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f'{path}:{number}: {exc}') from exc
        if not isinstance(row, dict):
            raise ValueError(f'{path}:{number}: invalid lifecycle entry')
        kind = row.get('kind', 'domain')
        value = row.get('value', row.get('domain'))
        if kind not in ('domain', 'ip') or not isinstance(value, str) or not value.strip():
            raise ValueError(f'{path}:{number}: invalid lifecycle entry')
        key = f'{kind}:{value}'
        if key in rows:
            raise ValueError(f'{path}:{number}: duplicate lifecycle entry {key}')
        try:
            _validate_history(row, temporary=temporary)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f'{path}:{number}: invalid failure history for {key}: {exc}') from exc
        rows[key] = row | {'kind': kind, 'value': value}
    return rows


def _jsonl_bytes(rows):
    return ''.join(
        json.dumps(rows[key], ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n'
        for key in sorted(rows)
    ).encode()


def write_jsonl(path, rows):
    write_if_changed(path, _jsonl_bytes(rows))


def _save_run(temp, dead, report):
    # Moving an entry changes both histories. Undo completed writes if a later one fails.
    with ExitStack() as rollback:
        for path, rows in ((TEMP, temp), (DEAD, dead)):
            previous = path.read_bytes() if path.exists() else None
            if write_if_changed(path, _jsonl_bytes(rows)):
                if previous is None:
                    rollback.callback(path.unlink, missing_ok=True)
                else:
                    rollback.callback(write_if_changed, path, previous)
        data = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
        write_if_changed(STATE / 'lifecycle-report.json', data.encode())
        rollback.pop_all()


def _validate_history(record, *, temporary):
    streak = record.get('failure_streak', 0)
    if type(streak) is not int or not 0 <= streak <= FAILURE_DAYS:
        raise ValueError('invalid failure streak')
    observations = record.get('observations', [])
    if not isinstance(observations, list):
        raise ValueError('inconsistent observation count')
    count = record.get('observation_failures', len(observations))
    if type(count) is not int or count != len(observations) or count > len(OBSERVATION_DAYS):
        raise ValueError('inconsistent observation count')
    # Legacy dead entries may omit status. A temporary file can never hold the final check.
    if count == len(OBSERVATION_DAYS) and (temporary or record.get('status', 'dead') != 'dead'):
        raise ValueError('completed observations belong in the dead list')
    if streak < FAILURE_DAYS and (observations or record.get('qualified_at')):
        raise ValueError('observation before qualification')
    if not streak:
        return
    first = dt.date.fromisoformat(record['first_failure_at'])
    last = dt.date.fromisoformat(record['last_checked_at'])
    previous = dt.date.fromisoformat(record['qualified_at']) if streak == FAILURE_DAYS else last
    if (previous - first).days + 1 != streak:
        raise ValueError('failure dates do not match the streak')
    for index, item in enumerate(observations):
        date = dt.date.fromisoformat(item['date'])
        if date <= previous or date < observation_date(record, index):
            raise ValueError(f'out-of-order or premature observation on {date}')
        previous = date
    if previous > last:
        raise ValueError('check after last_checked_at')


def observation_date(record, index):
    return dt.date.fromisoformat(record['qualified_at']) + dt.timedelta(days=OBSERVATION_DAYS[index])


def due_date(record, day):
    try:
        due = dt.date.fromisoformat(record.get('next_check_at'))
    except (ValueError, TypeError):
        due = day
    index = len(record.get('observations', []))
    if record.get('qualified_at') and index < len(OBSERVATION_DAYS):
        due = max(due, observation_date(record, index))
    return due


def restore_delegations(rows):
    # Reclassify the recorded evidence without claiming a new DNS observation.
    changed = 0
    for row in rows.values():
        evidence = row.get('last_evidence') or []
        if (row.get('status') == 'active' and row.get('last_result') == 'success'
                and evidence and evidence[-1].get('type') == 'NS' and evidence[-1].get('result') == 'active'
                and not any(e.get('type') in ('A', 'AAAA') and e.get('result') == 'active' for e in evidence)):
            row.update(status='delegated', last_result='delegated', dns_observation='delegation_only')
            changed += 1
    return changed


def candidates_for_review(managed, retained, direct_rows, ips, dead):
    # Exclude exact snapshot entries last, even if a second source or the dead list cites them.
    domains = set(retained)
    for row in direct_rows:
        if DIRECT_CATEGORIES.intersection(row['categories']):
            domains.update(row['exact'], row['suffix'])
    candidates = set(dead) | {f'ip:{ip}' for ip in ips} | {f'domain:{host}' for host in domains}
    candidates.difference_update(f'domain:{host}' for host in managed)
    candidates.difference_update(f'domain:{host}' for host in LIFECYCLE_EXCEPTIONS)
    return candidates


def spread_active(rows, day, limit=MAX_PROBES):
    """Advance only future positive checks, accounting for all work already due each day."""
    groups = {}
    totals = Counter()
    for key, row in rows.items():
        due = due_date(row, day)
        totals[due] += 1
        if due > day and (row.get('status'), row.get('last_result')) in {
                ('active', 'success'), ('delegated', 'delegated')}:
            groups.setdefault(due, []).append(key)
    moved = 0
    for due, keys in sorted(groups.items()):
        span = min(ACTIVE_RECHECK_DAYS, (due - day).days)
        if totals[due] <= limit or span <= 1:
            continue
        dates = [due - dt.timedelta(days=i) for i in range(span)]
        totals[due] -= len(keys)
        for key in sorted(keys, key=lambda k: hashlib.sha256(k.encode()).digest()):
            target = min(dates, key=totals.__getitem__)
            if totals[target] >= limit:
                target = due  # No earlier capacity. Never postpone overdue work.
            totals[target] += 1
            if target != due:
                rows[key]['next_check_at'] = target.isoformat()
                moved += 1
    return moved


def observation(result, evidence):
    if result == 'fail':
        return 'absent'
    if result == 'delegated':
        return 'delegation_only'
    if result == 'inconclusive':
        return 'no_address' if evidence and all(x.get('result') == 'noanswer' for x in evidence) else 'uncertain'
    if any(x.get('type') == 'CNAME' and x.get('result') == 'active' for x in evidence):
        return 'alias'
    return 'address' if any(x.get('type') in ('A', 'AAAA') for x in evidence) else 'endpoint'


def held_retirements(outcomes, rows):
    failures = [k for k, (state, _) in outcomes.items()
                if state == 'fail' and rows.get(k, {}).get('status') != 'dead']
    fresh = sum(rows.get(k, {}).get('last_result') != 'fail' for k in failures)
    final = [k for k in failures if len(rows.get(k, {}).get('observations', [])) == len(OBSERVATION_DAYS) - 1]
    if fresh >= 30 and fresh * 3 >= len(outcomes):
        return set(final), 'new_failures'
    if len(final) < 100:
        return set(), None
    # Every large batch gets an extra day. Only previously held names may then retire.
    ready = sorted((rows[k]['retirement_held_at'], k) for k in final if rows[k].get('retirement_held_at'))
    return set(final) - {k for _, k in ready[:99]}, 'large_batch'


def _response_details(reply):
    if reply is None:
        return {}
    data = {'rcode': dns.rcode.to_text(reply.rcode())}
    if reply.answer:
        data['answer_types'] = [dns.rdatatype.to_text(rr.rdtype) for rr in reply.answer]
        aliases = [str(item.target) for rr in reply.answer
                   if rr.rdtype in (dns.rdatatype.CNAME, dns.rdatatype.DNAME) for item in rr]
        if aliases:
            data['aliases'] = aliases
    if reply.rcode() == dns.rcode.NXDOMAIN:
        data['negative_name'] = str(reply.canonical_name())
    errors = reply.extended_errors()
    if errors:
        data['ede_codes'] = [int(err.code) for err in errors]
    return data


def query(domain, server, rdtype, *, lifetime=2.5, metadata=None):
    resolver = dns.resolver.Resolver(configure=False)
    resolver.nameservers = [server]
    resolver.timeout = 1.8
    resolver.lifetime = lifetime
    info = metadata if metadata is not None else {}
    started = time.monotonic()
    try:
        answer = resolver.resolve(domain, rdtype, search=False)
        info.update(_response_details(getattr(answer, 'response', None)))
        if any(ipaddress.ip_address(a.address) in FAKE_IP_RANGE for a in answer if hasattr(a, 'address')):
            return 'inconclusive', 'fake_ip_range'
        return 'active', ','.join(map(str, answer))[:160]
    except dns.resolver.NXDOMAIN as exc:
        try:
            responses = exc.responses()
        except KeyError:
            responses = {}
        if not responses:
            info['ambiguity'] = 'missing_response'
            return 'inconclusive', 'ambiguous_nxdomain'
        info.update(_response_details(next(iter(responses.values()))))
        if any(reply.answer or reply.rcode() != dns.rcode.NXDOMAIN for reply in responses.values()):
            info['ambiguity'] = 'answer_present' if any(r.answer for r in responses.values()) else 'rcode_mismatch'
            return 'inconclusive', 'ambiguous_nxdomain'
        return 'nxdomain', 'NXDOMAIN'
    except dns.resolver.NoAnswer as exc:
        info.update(_response_details(exc.kwargs.get('response')))
        return 'noanswer', 'NOERROR_NODATA'
    except (dns.exception.DNSException, OSError) as exc:
        # Keep protocol diagnostics, never the full exception text or raw DNS packets.
        errors = []
        for _, tcp, _, error, reply in getattr(exc, 'kwargs', {}).get('errors', ()):
            detail = _response_details(reply)
            if isinstance(error, BaseException):
                detail['error'] = type(error).__name__
            elif not detail and error in ('SERVFAIL', 'REFUSED', 'FORMERR', 'NOTIMP'):
                detail['rcode'] = error
            errors.append({'transport': 'tcp' if tcp else 'udp', **detail})
        if errors:
            info['errors'] = errors
            if 'rcode' in errors[-1]:
                info['rcode'] = errors[-1]['rcode']
        return 'inconclusive', type(exc).__name__
    finally:
        info['elapsed_ms'] = round((time.monotonic() - started) * 1000)


def resolver_health(server):
    positive = query('example.com', server, 'A')[0]
    negative = query('ruleset-canary-never-exists.invalid', server, 'A')[0]
    return {'healthy': positive == 'active' and negative == 'nxdomain',
            'positive': positive, 'negative': negative}


def probe_domain(domain, *, lifetime=2.5):
    observations = []
    delegated = False
    servers = dict.fromkeys(RESOLVERS)
    for server in servers:
        for rdtype in ('A', 'AAAA', 'CNAME', 'NS'):
            info = {'resolver': server, 'type': rdtype}
            state, detail = query(domain, server, rdtype, lifetime=lifetime, metadata=info)
            observations.append(dict(info, result=state, detail=detail))
            if state == 'active':
                if rdtype != 'NS':
                    return 'success', observations
                delegated = True
                break
            if rdtype == 'A' and state != 'noanswer':
                break
    if delegated:
        return 'delegated', observations
    if len(servers) >= 2 and all(x['result'] == 'nxdomain' for x in observations):
        return 'fail', observations
    return 'inconclusive', observations


def _ip_endpoints():
    path = STATE / 'registry' / 'ip-endpoints.json'
    return json.loads(path.read_bytes()) if path.exists() else {}


def probe_ip(value, *, registry=None):
    if registry is None:
        registry = _ip_endpoints()
    endpoints = registry.get(value, [])
    # Validate the whole list before trying even the first declared port.
    if not isinstance(endpoints, list) or any(type(port) is not int or not 1 <= port <= 65535 for port in endpoints):
        return 'inconclusive', [{'error': 'invalid service endpoints: expected a list of integer ports 1-65535'}]
    if not endpoints:
        return 'inconclusive', [{'reason': 'no_declared_service_endpoint'}]
    observations = []
    for port in endpoints:
        try:
            with socket.create_connection((value, port), timeout=3):
                return 'success', [{'port': port, 'result': 'tcp_connected'}]
        except OSError as exc:
            observations.append({'port': port, 'result': 'failed', 'error': str(exc)[:100]})
    return 'fail', observations


def fail_record(domain, rec, day, detail, hold=False):
    if rec.get('kind', 'domain') == 'domain' and domain in LIFECYCLE_EXCEPTIONS:
        return rec, False
    # Count at most one due check per Asia/Singapore natural day.
    last = rec.get('last_checked_at')
    if (last and dt.date.fromisoformat(last) >= day) or due_date(rec, day) > day:
        return rec, False
    stamp = day.isoformat()
    tomorrow = day + dt.timedelta(days=1)
    streak = int(rec.get('failure_streak', 0))
    previous_result = rec.get('last_result')
    rec.update(domain=domain, value=domain, kind=rec.get('kind', 'domain'), status='temporary',
               last_result='fail', last_error=detail, last_checked_at=stamp, next_check_at=tomorrow.isoformat())
    if streak < FAILURE_DAYS:
        if previous_result == 'fail' and last == (day - dt.timedelta(days=1)).isoformat():
            streak += 1
        else:
            streak = 1
            rec.update(first_failure_at=stamp, observation_failures=0, observations=[])
        rec['failure_streak'] = streak
        if streak == FAILURE_DAYS:
            rec['qualified_at'] = stamp
            rec['next_check_at'] = observation_date(rec, 0).isoformat()
        return rec, False

    observations = rec.setdefault('observations', [])
    if hold and len(observations) == len(OBSERVATION_DAYS) - 1:
        rec.setdefault('retirement_held_at', stamp)
        return rec, False
    rec.pop('retirement_held_at', None)
    observations.append({'date': stamp, 'evidence': detail})
    rec['observation_failures'] = len(observations)
    if len(observations) == len(OBSERVATION_DAYS):
        rec.update(status='dead', marked_dead_at=stamp,
                   next_check_at=(day + dt.timedelta(days=DEAD_RECHECK_DAYS)).isoformat())
        return rec, True
    # A late retry supplies just one observation. Keep later dates anchored to day ten.
    rec['next_check_at'] = max(tomorrow, observation_date(rec, len(observations))).isoformat()
    return rec, False


def health_warnings(counts, healthy, backlog):
    warnings = []
    if not healthy:
        warnings.append('Resolver health check failed. No domain was retired.')
    checked = sum(counts.values())
    for key in ('fail', 'inconclusive'):
        if checked >= 100 and counts[key] * 3 >= checked:
            warnings.append(f'{key}: {counts[key]}/{checked} among first and routine checks. Review before retirement.')
    if backlog:
        warnings.append(f'{backlog} pending observations.')
    return warnings


def _due_checks(candidates, records, tracked, day):
    schedule = {key: due_date(records.get(key, {}), day) for key in candidates}
    # Existing failures have priority so new entries do not break a 10-day sequence.
    return sorted((key for key, date in schedule.items() if date <= day), key=lambda key: (
        tracked.get(key, {}).get('last_result') != 'fail', schedule[key], hashlib.sha256(key.encode()).digest()
    ))


def _probe_due(selected, ips, *, retry=False):
    outcomes = {}
    workers = min(WORKERS, RETRY_WORKERS) if retry else WORKERS
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {}
        for key in selected:
            kind, value = key.split(':', 1)
            if kind == 'ip':
                future = pool.submit(probe_ip, value, registry=ips)
            else:
                future = pool.submit(probe_domain, value, lifetime=RETRY_LIFETIME if retry else 2.5)
            pending[future] = key
        for future in concurrent.futures.as_completed(pending):
            key = pending[future]
            try:
                outcomes[key] = future.result()
            except Exception as exc:
                outcomes[key] = 'inconclusive', [{'error': str(exc)[:120]}]
    return outcomes


def _transient(evidence):
    details = {e.get('detail') for e in evidence}
    if details.intersection({'fake_ip_range', 'ambiguous_nxdomain'}):
        return False
    return bool(details.intersection({'Timeout', 'TimeoutError', 'LifetimeTimeout', 'NoNameservers',
                                      'ConnectionError', 'OSError', 'NXDOMAIN'}))


def retry_transient(outcomes):
    # A second, smaller worker pool runs only after all initial queries finish.
    keys = sorted(k for k, (state, evidence) in outcomes.items()
                  if k.startswith('domain:') and state == 'inconclusive' and _transient(evidence)
                  and k[7:] not in MAINLAND_OSS_SUFFIXES)
    trials = _probe_due(keys[:RETRY_LIMIT], {}, retry=True) if keys else {}
    retries = {}
    for key, (state, evidence) in trials.items():
        retries[key] = {'first': outcomes[key][1], 'retry_result': state, 'retry': evidence}
        # A retry can resolve uncertainty but cannot turn it into a day of failure.
        if state in ('success', 'delegated'):
            outcomes[key] = state, evidence
    return retries


def sample_groups(outcomes, records):
    groups = {name: Counter() for name in ('first', 'routine', 'recheck')}
    changed = Counter()
    for key, (state, evidence) in outcomes.items():
        row = records.get(key, {})
        previous = row.get('dns_observation')
        if previous in ('absent', 'uncertain', 'no_address') or row.get('last_result') == 'fail':
            group = 'recheck'
        elif previous or row.get('last_checked_at'):
            group = 'routine'
        else:
            group = 'first'
        groups[group][state] += 1
        current = observation(state, evidence)
        if previous and previous != current:
            changed[f'{previous}->{current}'] += 1
    return groups, changed


def _network_inventory():
    # Track CIDR changes independently, without probing arbitrary addresses.
    from ip_rules import load_platform_cidrs
    platform_ips, _ = load_platform_cidrs(offline=True)
    manifest = json.loads((STATE / 'build-manifest.json').read_bytes())
    previous = {row['name']: row['ip_cidr_count'] for row in manifest['rules']}
    return {name: {'ipv4': sum(':' not in x for x in ranges),
                   'ipv6': sum(':' in x for x in ranges),
                   'previous_published_count': previous.get(name)}
            for name, ranges in sorted(platform_ips.items())}


def _record_success(rec, day, result, evidence):
    for field in ('last_error', 'qualified_at', 'retirement_held_at', 'last_inconclusive', 'marked_dead_at',
                  'review_since', 'monitor_evidence'):
        rec.pop(field, None)
    rec.update(status='delegated' if result == 'delegated' else 'active', last_result=result,
               last_checked_at=day.isoformat(), last_evidence=evidence, failure_streak=0,
               first_failure_at=None, observations=[], observation_failures=0,
               next_check_at=(day + dt.timedelta(days=ACTIVE_RECHECK_DAYS)).isoformat())


def _apply_outcomes(outcomes, temp, dead, held, day, *, suffixes=(), retries=None):
    counts = Counter(success=0, fail=0, inconclusive=0, delegated=0)
    details = Counter()
    newly_dead = recovered = 0
    for key, (result, evidence) in sorted(outcomes.items()):
        kind, value = key.split(':', 1)
        if kind == 'domain' and value in LIFECYCLE_EXCEPTIONS:
            continue
        counts[result] += 1
        was_dead = key in dead
        current = dead if was_dead else temp
        rec = current.setdefault(key, {'kind': kind, 'value': value, 'domain': value, 'created_at': day.isoformat()})
        previous = rec.get('dns_observation')
        if retries and key in retries:
            rec['last_retry'] = dict(retries[key], date=day.isoformat())
        else:
            rec.pop('last_retry', None)
        rec['dns_observation'] = observation(result, evidence)
        details[rec['dns_observation']] += 1
        if result in ('success', 'delegated'):
            _record_success(rec, day, result, evidence)
            if was_dead:
                temp[key] = dead.pop(key)
                recovered += 1
        elif kind == 'domain' and value in MAINLAND_OSS_SUFFIXES:
            # Public answers cannot establish retirement of an internal or bucket endpoint.
            rec.update(last_attempt_at=day.isoformat(), monitor_evidence=evidence,
                       next_check_at=(day + dt.timedelta(days=REVIEW_DAYS)).isoformat())
        elif result == 'fail' and was_dead:
            rec.update(status='dead', last_checked_at=day.isoformat(), last_evidence=evidence,
                       next_check_at=(day + dt.timedelta(days=DEAD_RECHECK_DAYS)).isoformat())
        elif result == 'fail':
            final_check = len(rec.get('observations', [])) == len(OBSERVATION_DAYS) - 1
            review = 'review_since' in rec or (kind == 'domain' and value in suffixes and final_check)
            _, confirmed = fail_record(value, rec, day, evidence, hold=review or key in held)
            if review:
                rec.pop('retirement_held_at', None)
                rec.setdefault('review_since', day.isoformat())
                rec['next_check_at'] = (day + dt.timedelta(days=REVIEW_DAYS)).isoformat()
            if confirmed:
                dead[key] = temp.pop(key)
                newly_dead += 1
        else:
            repeat_empty = previous == rec['dns_observation'] == 'no_address'
            days = REVIEW_DAYS if repeat_empty or 'review_since' in rec else 1
            rec.update(last_attempt_at=day.isoformat(), last_inconclusive=evidence,
                       next_check_at=(day + dt.timedelta(days=days)).isoformat())
    return counts, details, newly_dead, recovered


def main():
    managed = snapshot_domains()
    retained_path = CACHE / 'cn-additional-retained.json'
    retained = json.loads(retained_path.read_bytes()) if retained_path.exists() else {}
    temp, dead, day = read_jsonl(TEMP), read_jsonl(DEAD), today()
    conflicts = temp.keys() & dead.keys()
    if conflicts:
        raise ValueError(f'Duplicate lifecycle entry in {TEMP} and {DEAD}: {min(conflicts)}')
    ips = _ip_endpoints()
    routes = load_rows()
    candidates = candidates_for_review(managed, retained, routes, ips, dead)
    # A retirement removes a value from every subscription, even if it is exact elsewhere.
    suffixes = set(retained) | {host for row in routes for host in row['suffix']}
    tracked = {key: temp[key] for key in candidates if key in temp}
    moved = spread_active(tracked, day)
    restored = restore_delegations(tracked)
    health = {server: resolver_health(server) for server in dict.fromkeys(RESOLVERS)}
    healthy = len(health) >= 2 and all(v['healthy'] for v in health.values())
    records = tracked | dead
    due = _due_checks(candidates, records, tracked, day)
    outcomes = _probe_due(due[:MAX_PROBES], ips) if healthy else {}
    retries = retry_transient(outcomes)
    groups, changes = sample_groups(outcomes, records)
    # Monitoring alone must not create a wave of new failures.
    eligible = {k: v for k, v in outcomes.items()
                if not (k.startswith('domain:') and k[7:] in MAINLAND_OSS_SUFFIXES)}
    held, hold_reason = held_retirements(eligible, records)
    inventory = _network_inventory()
    counts, details, newly_dead, recovered = _apply_outcomes(
        outcomes, temp, dead, held, day, suffixes=suffixes, retries=retries)
    reviews = {key: row['review_since'] for key, row in sorted(tracked.items()) if 'review_since' in row}
    held.difference_update(reviews)
    if hold_reason == 'large_batch' and not held:
        hold_reason = None
    backlog = len(due) - len(outcomes)
    report = {
        'date': day.isoformat(), 'timezone': 'Asia/Singapore', 'event': os.getenv('GITHUB_EVENT_NAME', 'local'),
        'run_id': os.getenv('GITHUB_RUN_ID'), 'run_attempt': os.getenv('GITHUB_RUN_ATTEMPT'),
        'tracked_domains': sum(k.startswith('domain:') for k in candidates), 'managed_by_fastoo': len(managed),
        'tracked_ips': sum(k.startswith('ip:') for k in candidates),
        'resolver_health': health, 'probe_skipped_for_resolver_failure': not healthy,
        'due': len(due), 'probed': len(outcomes), 'backlog': backlog, 'outcomes': counts,
        'temporary_records': len(temp), 'dead_records': len(dead), 'newly_dead': newly_dead, 'recovered': recovered,
        'probe_policy': ('Two recursive resolvers must agree on NXDOMAIN; NODATA, timeouts, SERVFAIL and fake-IP '
                         'answers never count as domain failures. IPs require declared service endpoints. '
                         'Suffix retirement requires review. Registered storage is monitored only. No ICMP ping.'),
        'observations': dict(details), 'rescheduled': moved, 'retirement_hold': bool(held), 'reclassified': restored,
        'held_retirements': len(held), 'hold_reason': hold_reason, 'source_networks': inventory,
        'exempt_domains': sorted(LIFECYCLE_EXCEPTIONS),
        'sample_groups': groups, 'observation_changes': changes,
        'retry_count': len(retries),
        'retry_outcomes': Counter(item['retry_result'] for item in retries.values()),
        'storage_monitored': sorted(k[7:] for k in outcomes if k.startswith('domain:')
                                    and k[7:] in MAINLAND_OSS_SUFFIXES),
        'manual_review': reviews,
        'warnings': health_warnings(groups['first'] + groups['routine'], healthy, backlog),
    }
    if reviews:
        report['warnings'].append(f'{len(reviews)} suffixes require manual review. No automatic retirement.')
    if hold_reason:
        report['warnings'].append(f'{hold_reason}: {len(held)} final decisions deferred for another check.')
    for warning in report['warnings']:
        print(f'::warning::{warning}')
    _save_run(temp, dead, report)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('LIFECYCLE FAILED: ' + str(exc), file=sys.stderr)
        sys.exit(1)
