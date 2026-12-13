"""WebSocket status only. No command round trip is inferred."""
from pathlib import Path
from statistics import median
import gzip, json

with gzip.open(Path(__file__).with_name('ws.ndjson.gz'),'rt') as f:
    rows=[row for row in map(json.loads,f) if 'status' in row]
assert len(rows)>1
s=[r['status'] for r in rows]
assert all(r['boot_id']==1148501013 and r['state']=='FAULT' and r['reason']=='ESTOP_ACTIVE'
           and r['startup_state']=='READY' and r['stm_connected'] and not r['stm_stale'] for r in s)
assert not any(r[k] for r in s for k in ['vx_mmps','w_mradps','left_pwm','right_pwm','left_cps','right_cps'])
assert len({(r['left_count'],r['right_count'],r['err'],r['drop']) for r in s})==1
pc=[r['elapsed_ms'] for r in rows]
gap=[b-a for a,b in zip(pc,pc[1:])]
lag=[r['elapsed_ms']-r['status']['uptime_ms'] for r in rows]
tel=[r['tel_count'] for r in s]
assert tel==sorted(tel)
print(json.dumps(dict(samples=len(rows),observed_ms=round(pc[-1]-pc[0],3),first=tel[0],last=tel[-1],
                      missing_tel=tel[-1]-tel[0]+1-len(set(tel)),median_gap_ms=round(median(gap),3),
                      max_gap_ms=round(max(gap),3),max_excess_ms=round(max(lag)-min(lag),3),
                      over_200_ms=sum(x>=200 for x in gap),err=s[-1]['err'],drop=s[-1]['drop']),indent=2))
