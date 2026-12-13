"""Replay the two overlapping read-only status captures without opening a socket."""
from datetime import datetime
import gzip
from itertools import groupby
import json
from pathlib import Path

root = Path(__file__).parent
rows = []
late = []
for name in ('locked', 'changes'):
    with gzip.open(root / (name+'.ndjson.gz'), 'rt') as stream:
        series = [json.loads(line) for line in stream]
    assert all(a['response']['tel_count']<=b['response']['tel_count'] for a,b in zip(series,series[1:]))
    pc = [datetime.fromisoformat(r['pc_time']) for r in series]
    delta = [(t-pc[0]).total_seconds()*1000-r['response']['uptime_ms'] for r,t in zip(series,pc)]
    best = min(delta)
    for idx, delay in enumerate(delta):
        if delay-best >= 500:
            r=series[idx]
            late.append(dict(stream=name,pc_time=r['pc_time'],tel=r['response']['tel_count'],
                             stm_age_ms=r['response']['stm_age_ms'],excess_ms=round(delay-best,3)))
    rows.extend(series)
rows.sort(key=lambda r: r['pc_time'])
assert all(r['request']=='GET /api/status' for r in rows)
unique = {}
for r in rows:
    s=r['response']
    assert s['source']=='STM_UART' and s['startup_state']=='READY' and s['mode']=='STA'
    assert s['stm_connected'] and not s['stm_stale'] and s['stm_age_ms'] < 250
    assert s['gyro']['age_ms'] < 250 and s['encoder_valid'] and not s['encoder_arm_valid']
    assert s['state']=='FAULT'
    assert not any(s[k] for k in ('vx_mmps','w_mradps','left_pwm','right_pwm'))
    assert (s['err'],s['drop'])==(1,0)
    assert s['boot_id']==1148501013
    k=s['tel_count']
    prev=unique.setdefault(k,r)['response']
    assert all(prev[j]==s[j] for j in ('stm_t_ms','reason','left_count','right_count','left_cps','right_cps'))
# Two HTTP clients overlapped. A delayed response can arrive after a newer TEL.
inversions=sum(a['response']['tel_count']>b['response']['tel_count'] for a,b in zip(rows,rows[1:]))
unique=dict(sorted(unique.items()))
ticks=[r['response']['stm_t_ms'] for r in unique.values()]
assert all(b>a for a,b in zip(ticks,ticks[1:]))
def segments(fields):
    def signature(r):
        return tuple(r['response'][k] for k in fields)
    for sig, group in groupby(unique.values(),signature):
        seg=list(group)
        yield dict(zip(fields,sig),pc_first=seg[0]['pc_time'],first=seg[0]['response']['tel_count'],
                   last=seg[-1]['response']['tel_count'],observed=len(seg))
states=list(segments(['reason']))
assert [r['reason'] for r in states]==['ESTOP_ACTIVE','ESTOP_LATCHED','ESTOP_ACTIVE']
counts=list(segments(['left_count','right_count']))
assert len(counts)==3
assert counts[1]['first']<states[1]['first']<states[-1]['first']<counts[1]['last']
changes=[r['response']['tel_count'] for r in unique.values() if r['response']['left_cps'] or r['response']['right_cps']]
times=[datetime.fromisoformat(r['pc_time']) for r in rows]
gap=max((b-a).total_seconds() for a,b in zip(times,times[1:]))
print(json.dumps(dict(samples=len(rows),distinct_tel_observed=len(unique),max_receive_gap_ms=round(gap*1000,3),
                      reasons=states,counts=counts,nonzero_cps_tel=changes,
                      cross_stream_inversions=inversions,excess_over_500_ms=late),indent=2))
