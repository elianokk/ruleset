import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import parse_source_text, compact, is_domain_overlap, BuildError
from lifecycle import fail_record

# Input is a domain-only set; comments and duplicates are handled without needing company labels.
text='# Total Lines: 10002 | Updated: 2026-12-10 13:48:53\n'+'\n'.join(f'd{i}.example.com' for i in range(10001))+'\nd1.example.com\n'
domains,meta=parse_source_text(text,min_domains=10000)
assert len(domains)==10001 and meta['declared_lines']==10002
try: parse_source_text('# Total Lines: 3\na.example.com\n',min_domains=1)
except BuildError: pass
else: raise AssertionError('declared count collapse should fail')
assert is_domain_overlap('chat.openai.com','DOMAIN-SUFFIX','openai.com')
assert is_domain_overlap('openai.com','DOMAIN-SUFFIX','chat.openai.com')
assert not is_domain_overlap('example.cn','DOMAIN-SUFFIX','openai.com')
assert compact({'api.example.com'},{'example.com','sub.example.com'})==([],['example.com'])
start=dt.date(2026,12,1); rec={}
for offset in range(10):
    day=start+dt.timedelta(days=offset)
    rec,dead=fail_record('no-such-domain.invalid',rec,day,'NXDOMAIN')
    assert not dead
assert rec['failure_streak']==10 and rec['next_check_at']==(start+dt.timedelta(days=12)).isoformat()
for offset in (12,15):
    rec,dead=fail_record('no-such-domain.invalid',rec,start+dt.timedelta(days=offset),'NXDOMAIN')
    assert not dead
rec,dead=fail_record('no-such-domain.invalid',rec,start+dt.timedelta(days=18),'NXDOMAIN')
assert dead and rec['observation_failures']==3
print(json.dumps({'source_parser':'passed','cross_category_overlap':'passed','lifecycle_10_plus_3_6_9':'passed'}))
