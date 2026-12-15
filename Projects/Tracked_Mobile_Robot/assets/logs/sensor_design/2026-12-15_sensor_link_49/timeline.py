"""List reported changes. No board connections."""
from pathlib import Path
import gzip,json
from collections import Counter
from datetime import datetime

folder=Path(__file__).resolve().parent
log=folder/'trial.jsonl'
if log.exists():
    source=log.open()
else:
    source=gzip.open(folder/'trial.jsonl.gz','rt')
with source:
    received=[json.loads(line) for line in source if line.endswith('\n')]
last={}
statuses=[]
pv=[]
for at,t,x in received:
    if 'tel_count' in x:
        statuses.append(x)
        sig=(x['state'],x['reason'],x['last_seq'],x['stm_stale'])
        tag='TEL'
    else:
        pv.append(x)
        sig=(x['phase'],x['reason'],x['sel'],x['proposed'],x['fresh'])
        tag='PV'
    if sig!=last.get(tag):
        print(at[11:23],tag,*sig)
        last[tag]=sig
print('Observed interval (s)',round(received[-1][1]-received[0][1],3))
print('ESP boot IDs',len(set(s['boot_id'] for s in statuses)))
print('STM resets',sum(b['stm_t_ms']<a['stm_t_ms'] for a,b in zip(statuses,statuses[1:])))
print('Status',len(statuses),'unique TEL',len(set(s['tel_count'] for s in statuses)))
print('Skipped TEL numbers',sum(max(0,b['tel_count']-a['tel_count']-1) for a,b in zip(statuses,statuses[1:])))
print('Stale reports',sum(s['stm_stale'] for s in statuses))
print('Reported speed, PWM, CPS',dict(Counter(tuple(s[k] for k in
      ('vx_mmps','w_mradps','left_pwm','right_pwm','left_cps','right_cps')) for s in statuses)))
print('Counts',dict(Counter((s['left_count'],s['right_count']) for s in statuses)))
print('Drop / err',dict(Counter((s['drop'],s['err']) for s in statuses)))
print('Preview',len(pv),'phase / proposal',dict(Counter((p['phase'],p['proposed']) for p in pv)))
print('Preview PWM',dict(Counter((p['left'],p['right']) for p in pv)))
