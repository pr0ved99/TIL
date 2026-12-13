"""Offline evidence only. Commands express direction, not which physical key was pressed."""
from pathlib import Path
import gzip, json
from itertools import groupby
root = Path(__file__).resolve().parent

def series(name):
    with gzip.open(root/name) as f:
        return [r for r in map(json.loads,f) if "status" in r]

def summarize(rows):
    tel={}
    for row in rows:
        s=row['status']
        assert s['startup_state']=='READY' and not s['stm_stale'] and s['stm_connected']
        tel.setdefault(s['tel_count'],s)
    assert len(set(x['boot_id'] for x in tel.values()))==1
    assert sorted(tel)==list(tel)
    ticks=list(tel.values())
    assert all(b['stm_t_ms']>a['stm_t_ms'] for a,b in zip(ticks,ticks[1:]))
    changes=[]
    def key(x):
        return [x[name] for name in ['state','reason','vx_mmps','w_mradps','left_pwm','right_pwm']]
    for mode, group in groupby(ticks,key):
        seq=list(group)
        changes.append(dict(mode=mode,first=seq[0]['tel_count'],last=seq[-1]['tel_count'],
            observed=len(seq),start_ms=seq[0]['stm_t_ms'],
            end_ms=seq[-1]['stm_t_ms'],last_counts=[seq[-1]['left_count'],seq[-1]['right_count']]))
    return dict(first_pc=rows[0]['pc_time'],last_pc=rows[-1]['pc_time'],frames=len(rows),
        max_gap_ms=round(max(y['elapsed_ms']-x['elapsed_ms'] for x,y in zip(rows,rows[1:])),3),
        unique_tel=len(tel),missing_tel=max(tel)-min(tel)+1-len(tel),
        curve_reports=sum((s['vx_mmps'],s['w_mradps'])==(100,-250) for s in ticks),
        gyro_present=sum(r['status']['gyro'] is not None for r in rows),segments=changes)

if __name__=='__main__':
    data=summarize(series('observed.ndjson.gz'))
    assert data['curve_reports']==0
    assert [s['mode'][:2] for s in data['segments'][-2:]]==[['DISARMED','DISARM'],['FAULT','ESTOP_ACTIVE']]
    with gzip.open(root/'no_gyro.log.gz') as f:
        diag=[s for s in f.read().splitlines() if s.startswith(b'SENSOR_LINK,')]
    assert len(diag)==80 and all(b'gyro_n=0,imu=reset_tx_fail,' in s for s in diag)
    data['later_usb_reset_fail_reports']=len(diag)
    print(json.dumps(data,indent=2))
