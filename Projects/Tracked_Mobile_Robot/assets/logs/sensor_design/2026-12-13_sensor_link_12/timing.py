"""Read-only timing analysis. Distinguish STM32 command acceptance, ESP snapshots and PC arrivals."""
from pathlib import Path
import gzip, json, statistics, itertools
here=Path(__file__).resolve().parent
source=here.parent/'2026-12-13_sensor_link_11'/'status.ndjson.gz'

def gaps(v):
    return [b-a for a,b in zip(v,v[1:])]

def stat(xs):
    return {k:round(f(xs),3) for k,f in (('min',min),('median',statistics.median),('max',max))} if xs else {}

def analyse():
    with gzip.open(source,'rt') as f:
        raw=[json.loads(s) for s in f]
    rows=[dict(s['status'],pc=s['elapsed_ms']) for s in raw]
    assert len({r['boot_id'] for r in rows})==1
    assert all(r['stm_connected'] and not r['stm_stale'] and r['startup_state']=='READY' for r in rows)
    assert all(x>=0 for x in gaps([r['uptime_ms'] for r in rows]))
    indexed={}
    for i,r in enumerate(rows):
        indexed.setdefault(r['tel_count'],i)
    unique=[rows[i] for i in indexed.values()]
    assert set(gaps(list(indexed)))=={1}
    assert min(gaps([r['stm_t_ms'] for r in unique]))>0
    baseline=min(r['pc']-r['uptime_ms'] for r in rows)
    def net(data):
        return dict(pc_gap_ms=stat(gaps([r['pc'] for r in data])),
                    esp_gap_ms=stat(gaps([r['uptime_ms'] for r in data])),
                    pc_minus_esp_excess_ms=stat([r['pc']-r['uptime_ms']-baseline for r in data]),
                    esp_stm_age_ms=stat([r['stm_age_ms'] for r in data]))
    result=dict(all_reports=len(rows),all_tel=len(unique),all=net(rows),events=[])
    def wd(x):return (x['vx_mmps'],x['w_mradps'])==(100,-250)
    def cmd(x):return x['stm_t_ms']-x['command_age_ms']
    for i,s in enumerate(unique):
        if not wd(s) or (i and wd(unique[i-1])):continue
        j=next(k for k in range(i+1,len(unique)) if unique[k]['state']=='DISARMED')
        e=unique[j]
        window=unique[i:j+1]
        selected=rows[indexed[s['tel_count']]-1:indexed[e['tel_count']]+1]
        dt=gaps([cmd(x) for x in window])
        steps=gaps([x['last_seq'] for x in window])
        assert all(0<=x<200 for x in dt)
        assert all(x['err']==x['drop']==0 for x in selected)
        assert e['reason']=='DISARM'
        result['events'].append(dict(first_tel=s['tel_count'],disarm_tel=e['tel_count'],
            from_first_WD_report_ms=e['stm_t_ms']-s['stm_t_ms'],
            last_move=[window[-2][k] for k in ('vx_mmps','w_mradps')],
            max_armed_cmd_age_ms=max(r['command_age_ms'] for r in window[:-1]),
            last_cmd_age_at_disarm_report_ms=e['command_age_ms'],
            latest_cmd_tick_gaps_ms=dt,latest_cmd_tick_step_ms=stat([x for x in dt if x]),
            adjacent_seq_armed_gaps_ms=stat([x for x,ds in zip(dt[:-1],steps[:-1]) if ds==1 and x>0]),
            seq_steps=steps,**net(selected)))
    assert len(result['events'])==3
    return result
if __name__=='__main__':
    print(json.dumps(analyse(),indent=2))
