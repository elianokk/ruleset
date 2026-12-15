from __future__ import annotations
from collections import Counter
import concurrent.futures,datetime as dt,hashlib,ipaddress,json,os,socket,sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import dns.exception,dns.resolver
from build import STATE, CACHE, snapshot_domains, write_if_changed, load_rows, DIRECT_CATEGORIES

TEMP=STATE/'temporary.jsonl';DEAD=STATE/'dead.jsonl'
MAX_PROBES=int(os.getenv('RULESET_MAX_DNS_PROBES','5000'))
WORKERS=int(os.getenv('RULESET_DNS_WORKERS','48'))
RESOLVERS=['1.1.1.1','8.8.8.8']
OBSERVATION_DAYS=(3,6,9)
FAILURE_DAYS=10
ACTIVE_RECHECK_DAYS=30
DEAD_RECHECK_DAYS=90


def today():
    try: zone = ZoneInfo('Asia/Singapore')
    except ZoneInfoNotFoundError: zone = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.now(zone).date()
def read_jsonl(path):
    rows={}
    if path.exists():
        for n,line in enumerate(path.read_text('utf-8-sig').splitlines(),1):
            if not line.strip():continue
            row=json.loads(line);kind=row.get('kind','domain');value=row.get('value',row.get('domain'))
            if kind not in {'domain','ip'} or not value:raise ValueError(f'invalid lifecycle entry {path}:{n}')
            rows[f'{kind}:{value}']=row|{'kind':kind,'value':value}
    return rows

def write_jsonl(path,rows):
    data=''.join(json.dumps(rows[key],ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for key in sorted(rows))
    write_if_changed(path,data.encode())
def due_date(record,day):
    raw=record.get('next_check_at')
    try:return dt.date.fromisoformat(raw) if raw else day
    except (ValueError,TypeError):return day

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
    failures = [k for k, (state, _) in outcomes.items() if state == 'fail']
    fresh = sum(rows.get(k, {}).get('last_result') != 'fail' for k in failures)
    final = [k for k in failures if len(rows.get(k, {}).get('observations', [])) >= 2]
    if fresh >= 30 and fresh * 3 >= len(outcomes):
        return set(final), 'new_failures'
    if len(final) < 100:
        return set(), None
    # Every large batch gets an extra day. Only previously held names may then retire.
    ready = sorted((rows[k]['retirement_held_at'], k) for k in final if rows[k].get('retirement_held_at'))
    return set(final) - {k for _, k in ready[:99]}, 'large_batch'


def query(domain,server,rdtype):
    resolver=dns.resolver.Resolver(configure=False);resolver.nameservers=[server];resolver.timeout=1.8;resolver.lifetime=2.5
    try:
        answer=resolver.resolve(domain,rdtype,search=False)
        ips=[a.address for a in answer if hasattr(a,'address')]
        if any(ipaddress.ip_address(v) in ipaddress.ip_network('198.18.0.0/15') for v in ips):return 'inconclusive','fake_ip_range'
        return 'active',','.join(str(a) for a in answer)[:160]
    except dns.resolver.NXDOMAIN:return 'nxdomain','NXDOMAIN'
    except dns.resolver.NoAnswer:return 'noanswer','NOERROR_NODATA'
    except (dns.resolver.NoNameservers,dns.exception.Timeout,OSError) as exc:return 'inconclusive',type(exc).__name__

def resolver_health(server):
    positive=query('example.com',server,'A')[0]
    negative=query('ruleset-canary-never-exists.invalid',server,'A')[0]
    return {'healthy':positive=='active' and negative=='nxdomain','positive':positive,'negative':negative}

def probe_domain(domain):
    observations = []
    delegated = False
    for server in RESOLVERS:
        for rdtype in ('A', 'AAAA', 'CNAME', 'NS'):
            state, detail = query(domain, server, rdtype)
            observations.append({'resolver': server, 'type': rdtype, 'result': state, 'detail': detail})
            if state == 'active':
                if rdtype != 'NS':
                    return 'success', observations
                delegated = True
                break
            if rdtype == 'A' and state != 'noanswer':
                break
    if delegated:
        return 'delegated', observations
    if len(observations) == len(RESOLVERS) and all(x['result'] == 'nxdomain' for x in observations):
        return 'fail', observations
    return 'inconclusive', observations


def probe_ip(value):
    # A bare IP has no universal liveness protocol. Only an explicitly configured
    # service endpoint may accumulate failures; a closed arbitrary 80/443 port is not proof.
    config=STATE/'registry'/'ip-endpoints.json'
    endpoints=json.loads(config.read_text('utf-8')).get(value,[]) if config.exists() else []
    if not endpoints:return 'inconclusive',[{'reason':'no_declared_service_endpoint'}]
    observations=[]
    for port in endpoints:
        try:
            with socket.create_connection((value,int(port)),timeout=3):pass
            return 'success',[{'port':port,'result':'tcp_connected'}]
        except OSError as exc:observations.append({'port':port,'result':'failed','error':str(exc)[:100]})
    return 'fail',observations

def fail_record(domain,rec,day,detail,hold=False):
    # Failure evidence is recorded at most once per Asia/Singapore natural day.
    last=rec.get('last_checked_at')
    if last==day.isoformat():return rec,False
    previously_qualified=int(rec.get('failure_streak',0))>=FAILURE_DAYS
    if previously_qualified:
        pass
    elif rec.get('last_result')=='fail' and last==(day-dt.timedelta(days=1)).isoformat():
        rec['failure_streak']=int(rec.get('failure_streak',0))+1
    else:
        rec.update({'failure_streak':1,'first_failure_at':day.isoformat(),'observation_failures':0,'observations':[]})
    rec.update({'domain':domain,'kind':rec.get('kind','domain'),'value':domain,'last_result':'fail','last_error':detail,
                'last_checked_at':day.isoformat(),'status':'temporary'})
    if rec['failure_streak']<FAILURE_DAYS:
        rec['next_check_at']=(day+dt.timedelta(days=1)).isoformat();return rec,False
    if not previously_qualified:
        rec['qualified_at']=day.isoformat();rec['next_check_at']=(day+dt.timedelta(days=3)).isoformat();return rec,False
    observations=rec.setdefault('observations',[])
    if len(observations) >= 2 and hold:
        rec.setdefault('retirement_held_at', day.isoformat())
        rec['next_check_at'] = (day + dt.timedelta(days=1)).isoformat()
        return rec, False
    rec.pop('retirement_held_at', None)
    observations.append({'date':day.isoformat(),'evidence':detail})
    rec['observation_failures']=len(observations)
    if len(observations)==3:
        rec.update({'status':'dead','marked_dead_at':day.isoformat(),'next_check_at':(day+dt.timedelta(days=DEAD_RECHECK_DAYS)).isoformat()})
        return rec,True
    rec['next_check_at']=(day+dt.timedelta(days=3)).isoformat();return rec,False

def health_warnings(counts, healthy, backlog):
    warnings = []
    if not healthy:
        warnings.append('Resolver health check failed. No domain was retired.')
    checked = sum(counts.values())
    for key in ('fail', 'inconclusive'):
        if checked >= 100 and counts[key] * 3 >= checked:
            warnings.append(f'{key}: {counts[key]}/{checked} in the due sample. Review before retirement.')
    if backlog:
        warnings.append(f'{backlog} pending observations.')
    return warnings


def main():
    managed = snapshot_domains()
    retained_path = CACHE / 'cn-additional-retained.json'
    retained = json.loads(retained_path.read_bytes()) if retained_path.exists() else {}
    temp, dead, day = read_jsonl(TEMP), read_jsonl(DEAD), today()
    registry = STATE / 'registry' / 'ip-endpoints.json'
    ips = json.loads(registry.read_bytes()) if registry.exists() else {}
    candidates = candidates_for_review(managed, retained, load_rows(), ips, dead)
    tracked = {key: temp[key] for key in candidates if key in temp}
    moved = spread_active(tracked, day)
    restored = restore_delegations(tracked)
    health = {server: resolver_health(server) for server in RESOLVERS}
    due=[key for key in candidates if due_date(temp.get(key) or dead.get(key,{}),day)<=day]
    # Existing failures have priority so the 10-day sequence is not broken by new entries.
    due.sort(key=lambda key:(0 if (temp.get(key) or {}).get('last_result')=='fail' else 1,due_date(temp.get(key) or dead.get(key,{}),day),hashlib.sha256(key.encode()).digest()))
    healthy=all(v['healthy'] for v in health.values())
    selected=due[:MAX_PROBES] if healthy else []
    outcomes={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        fs={pool.submit(probe_ip if key.startswith('ip:') else probe_domain,key.split(':',1)[1]):key for key in selected}
        for f in concurrent.futures.as_completed(fs):
            key=fs[f]
            try:outcomes[key]=f.result()
            except Exception as exc:outcomes[key]=('inconclusive',[{'error':str(exc)[:120]}])
    counts = Counter(success=0, fail=0, inconclusive=0, delegated=0)
    details = Counter()
    held, hold_reason = held_retirements(outcomes, temp)
    newly_dead = recovered = 0
    # Independent public source inventories track CIDR changes, without probing
    # arbitrary ports or treating an entire subnet as a single live host.
    from ip_rules import load_platform_cidrs
    platform_ips, _ = load_platform_cidrs(offline=True)
    previous_ips = {row['name']:row['ip_cidr_count'] for row in json.loads((STATE/'build-manifest.json').read_bytes())['rules']}
    inventory = {name:{'ipv4':sum(':' not in x for x in ranges), 'ipv6':sum(':' in x for x in ranges),
                       'previous_published_count':previous_ips.get(name)} for name,ranges in sorted(platform_ips.items())}
    for key,(result,evidence) in sorted(outcomes.items()):
        details[observation(result, evidence)] += 1
        kind,value=key.split(':',1);counts[result]+=1
        rec=temp.get(key) or dead.get(key) or {'kind':kind,'value':value,'domain':value,'created_at':day.isoformat()}
        rec['dns_observation'] = observation(result, evidence)
        if result in ('success', 'delegated'):
            rec.pop('last_error', None)
            rec.pop('qualified_at', None)
            rec.pop('retirement_held_at', None)
            rec.pop('last_inconclusive', None)
            if key in dead:recovered+=1
            dead.pop(key,None)
            rec.update({'status':'delegated' if result == 'delegated' else 'active','last_result':result,'last_checked_at':day.isoformat(),'last_evidence':evidence,
                        'failure_streak':0,'first_failure_at':None,'observations':[],'observation_failures':0,
                        'next_check_at':(day+dt.timedelta(days=ACTIVE_RECHECK_DAYS)).isoformat()})
            rec.pop('marked_dead_at',None);temp[key]=rec
        elif result=='fail':
            was_dead=key in dead
            if was_dead:
                rec.update({'status':'dead','last_checked_at':day.isoformat(),'last_evidence':evidence,'next_check_at':(day+dt.timedelta(days=DEAD_RECHECK_DAYS)).isoformat()})
                dead[key]=rec
            else:
                rec,confirmed=fail_record(value,rec,day,evidence,hold=key in held)
                if confirmed:temp.pop(key,None);dead[key]=rec;newly_dead+=1
                else:temp[key]=rec
        else:
            rec.update({'last_attempt_at':day.isoformat(),'last_inconclusive':evidence,'next_check_at':(day+dt.timedelta(days=1)).isoformat()})
            if key in dead:dead[key]=rec
            else:temp[key]=rec
    write_jsonl(TEMP,temp);write_jsonl(DEAD,dead)
    report={'date':day.isoformat(),'timezone':'Asia/Singapore','event':os.getenv('GITHUB_EVENT_NAME','local'),
            'run_id':os.getenv('GITHUB_RUN_ID'),'run_attempt':os.getenv('GITHUB_RUN_ATTEMPT'),
            'tracked_domains':sum(k.startswith('domain:') for k in candidates), 'managed_by_fastoo':len(managed),
            'tracked_ips':sum(k.startswith('ip:') for k in candidates),
            'resolver_health':health,'probe_skipped_for_resolver_failure':not healthy,'due':len(due),'probed':len(outcomes),
            'backlog':len(due)-len(outcomes),'outcomes':counts,'temporary_records':len(temp),'dead_records':len(dead),
            'newly_dead':newly_dead,'recovered':recovered,'probe_policy':'Two recursive resolvers must agree on NXDOMAIN; NODATA, timeouts, SERVFAIL and fake-IP answers never count as domain failures. IPs require declared service endpoints. No ICMP ping.'}
    report.update(observations=dict(details), rescheduled=moved, retirement_hold=bool(held), reclassified=restored,
                  held_retirements=len(held), hold_reason=hold_reason)
    report['source_networks'] = inventory
    report['warnings'] = health_warnings(counts, healthy, report['backlog'])
    if hold_reason:
        report['warnings'].append(f'{hold_reason}: {len(held)} final decisions deferred for another check.')
    for warning in report['warnings']:
        print(f'::warning::{warning}')
    write_if_changed(STATE/'lifecycle-report.json',(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('LIFECYCLE FAILED: '+str(exc),file=sys.stderr);sys.exit(1)
