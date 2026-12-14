from __future__ import annotations
import concurrent.futures,datetime as dt,hashlib,ipaddress,json,os,socket,sys,urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import dns.exception,dns.resolver,dns.rcode
from build import ROOT,STATE,CACHE,parse_source_text,write_if_changed,load_rows,DIRECT_CATEGORIES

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
    observations=[]
    for server in RESOLVERS:
        state,detail=query(domain,server,'A');observations.append({'resolver':server,'type':'A','result':state,'detail':detail})
        if state=='active':return 'success',observations
        if state=='noanswer':
            for rdtype in ['AAAA','NS','CNAME']:
                status,info=query(domain,server,rdtype);observations.append({'resolver':server,'type':rdtype,'result':status,'detail':info})
                if status=='active':return 'success',observations
            # Delegation-only/CDN roots are not dead just because no web server is attached.
            return 'inconclusive',observations
    if len(observations)==2 and all(x['result']=='nxdomain' for x in observations):return 'fail',observations
    return 'inconclusive',observations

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

def fail_record(domain,rec,day,detail):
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
    source_domains,_=parse_source_text((CACHE/'cn-additional-list.txt').read_text('utf-8-sig'))
    domains=set(source_domains)
    retained_path=CACHE/'cn-additional-retained.json'
    if retained_path.exists():domains.update(json.loads(retained_path.read_text('utf-8')))
    for row in load_rows():
        if set(row['categories'])&DIRECT_CATEGORIES:domains.update(row['exact']);domains.update(row['suffix'])
    temp=read_jsonl(TEMP);dead=read_jsonl(DEAD);day=today()
    health={server:resolver_health(server) for server in RESOLVERS}
    registry=STATE/'registry'/'ip-endpoints.json'
    ips=json.loads(registry.read_text('utf-8')) if registry.exists() else {}
    candidates={f'domain:{d}' for d in domains}|{f'ip:{ip}' for ip in ips}|set(dead)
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
    counts={'success':0,'fail':0,'inconclusive':0};newly_dead=0;recovered=0
    # Independent public source inventories track CIDR changes, without probing
    # arbitrary ports or treating an entire subnet as a single live host.
    from ip_rules import load_platform_cidrs
    platform_ips, _ = load_platform_cidrs(offline=True)
    previous_ips = {row['name']:row['ip_cidr_count'] for row in json.loads((STATE/'build-manifest.json').read_bytes())['rules']}
    inventory = {name:{'ipv4':sum(':' not in x for x in ranges), 'ipv6':sum(':' in x for x in ranges),
                       'previous_published_count':previous_ips.get(name)} for name,ranges in sorted(platform_ips.items())}
    for key,(result,evidence) in outcomes.items():
        kind,value=key.split(':',1);counts[result]+=1
        rec=temp.get(key) or dead.get(key) or {'kind':kind,'value':value,'domain':value,'created_at':day.isoformat()}
        if result=='success':
            if key in dead:recovered+=1
            dead.pop(key,None)
            rec.update({'status':'active','last_result':'success','last_checked_at':day.isoformat(),'last_evidence':evidence,
                        'failure_streak':0,'first_failure_at':None,'observations':[],'observation_failures':0,
                        'next_check_at':(day+dt.timedelta(days=ACTIVE_RECHECK_DAYS)).isoformat()})
            rec.pop('marked_dead_at',None);temp[key]=rec
        elif result=='fail':
            was_dead=key in dead
            if was_dead:
                rec.update({'status':'dead','last_checked_at':day.isoformat(),'last_evidence':evidence,'next_check_at':(day+dt.timedelta(days=DEAD_RECHECK_DAYS)).isoformat()})
                dead[key]=rec
            else:
                rec,confirmed=fail_record(value,rec,day,evidence)
                if confirmed:temp.pop(key,None);dead[key]=rec;newly_dead+=1
                else:temp[key]=rec
        else:
            rec.update({'last_attempt_at':day.isoformat(),'last_inconclusive':evidence,'next_check_at':(day+dt.timedelta(days=1)).isoformat()})
            if key in dead:dead[key]=rec
            else:temp[key]=rec
    write_jsonl(TEMP,temp);write_jsonl(DEAD,dead)
    report={'date':day.isoformat(),'timezone':'Asia/Singapore','event':os.getenv('GITHUB_EVENT_NAME','local'),
            'run_id':os.getenv('GITHUB_RUN_ID'),'run_attempt':os.getenv('GITHUB_RUN_ATTEMPT'),
            'tracked_domains':len(domains),'tracked_ips':len(ips),
            'resolver_health':health,'probe_skipped_for_resolver_failure':not healthy,'due':len(due),'probed':len(outcomes),
            'backlog':len(due)-len(outcomes),'outcomes':counts,'temporary_records':len(temp),'dead_records':len(dead),
            'newly_dead':newly_dead,'recovered':recovered,'probe_policy':'Two recursive resolvers must agree on NXDOMAIN; NODATA, timeouts, SERVFAIL and fake-IP answers never count as domain failures. IPs require declared service endpoints. No ICMP ping.'}
    report['source_networks'] = inventory
    report['warnings'] = health_warnings(counts, healthy, report['backlog'])
    for warning in report['warnings']:
        print(f'::warning::{warning}')
    write_if_changed(STATE/'lifecycle-report.json',(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('LIFECYCLE FAILED: '+str(exc),file=sys.stderr);sys.exit(1)
