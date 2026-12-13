"""SENSOR-LINK-11. Analyze recorded data only, without sockets or device access."""
from collections import Counter
from pathlib import Path
from itertools import groupby
import gzip,json

root=Path(__file__).resolve().parent
def read(path):
    return json.loads((root/path).read_text())
def telemetry():
    with gzip.open(root/'status.ndjson.gz','rt') as src:
        reports=[json.loads(x) for x in src]
    packets=[r['status'] for r in reports]
    assert len(set(x['boot_id'] for x in packets))==1
    assert all(x['source']=='STM_UART' and x['startup_state']=='READY' and x['stm_connected'] and not x['stm_stale'] for x in packets)
    times=[r['elapsed_ms'] for r in reports]
    numbers=[x['tel_count'] for x in packets]
    unique=[next(g) for _,g in groupby(packets,lambda x:x['tel_count'])]
    assert len(unique)==len(set(numbers))
    expected={(100,0):(144,150),(-100,0):(-140,-150),(0,500):(-200,200),(0,-500):(200,-200),(100,-250):(150,50),(0,0):(0,0)}
    def key(x):return (x['vx_mmps'],x['w_mradps'])
    by_command=Counter(key(x) for x in unique)
    assert all((x['left_pwm'],x['right_pwm'])==expected[key(x)] for x in packets)
    assert set(by_command)==set(expected)
    assert all(x['encoder_valid'] for x in packets)
    assert all(key(x)==(0,0) for x in unique if x['state']!='ARMED')
    disarms=[]
    for i,x in enumerate(unique):
        if i==0 or unique[i-1]['state']!='ARMED' or x['state']!='DISARMED':continue
        end=next((j for j in range(i+1,len(unique)) if unique[j]['state']!='DISARMED'),len(unique))
        block=unique[i:end]
        stopped=next((j for j in range(0,len(block)-1) if all(
           y['left_cps']==y['right_cps']==0 and
           (y['left_count'],y['right_count'])==(block[-1]['left_count'],block[-1]['right_count'])
           for y in block[j:])),None)
        turn=next((j for j in range(i-1,max(-1,i-4),-1) if key(unique[j])==(100,-250)),None)
        if turn is not None:
            while turn and key(unique[turn-1])==(100,-250):turn-=1
        disarms.append(dict(tel=x['tel_count'],reason=x['reason'],first_WD_to_disarm_ms=x['stm_t_ms']-unique[turn]['stm_t_ms'] if turn is not None else None,
            first_stable_cps_zero_after_ms=block[stopped]['stm_t_ms']-x['stm_t_ms'] if stopped is not None else None,
            zero_until_last_disarmed_report_ms=block[-1]['stm_t_ms']-block[stopped]['stm_t_ms'] if stopped is not None else None,
            last_tel=block[-1]['tel_count']))
    return dict(seconds=round((times[-1]-times[0])*.001,3),reports=len(packets),max_arrival_gap_ms=round(max(y-x for x,y in zip(times,times[1:])),3),
        first_last_tel=[numbers[0],numbers[-1]],unique_tel=len(unique),missed=numbers[-1]-numbers[0]+1-len(unique),
        errors=sorted(set(x['err'] for x in packets)),drops=sorted(set(x['drop'] for x in packets)),
        pwm_checks=[dict(vx_mmps=k[0],w_mradps=k[1],left_right_permille=expected[k],frames=by_command[k]) for k in expected],
        disarms=disarms,last_state=unique[-1]['state'],final_counts=[int(unique[-1][side+'_count']) for side in ('left','right')])
def pc(name):
    log=read(f'pc/{name}.browser')
    events=log['events']
    assert all(e[3] for e in events)
    assert log['held']['focus'] and not any(e[1]=='keyup' and e[0]<log['held']['now'] for e in events)
    repeats=Counter(e[2] for e in events if e[4])
    lastW=max(e[0] for e in events if e[1]=='keydown' and e[2]=='KeyW')
    assert log['held']['state']==('DISARMED' if name=='onlyD' else 'ARMED')
    assert log['held']['pwm']==([0,0] if name=='onlyD' else [150,50])
    assert log['released']['pwm']==[0,0]
    return dict(held=log['held'],released=log['released'],repeat_count=repeats,last_W_age_at_snapshot_ms=round(log['held']['now']-lastW,2))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    print(json.dumps(dict(physical=telemetry(),simulated={k:pc(k) for k in ['onlyD','both']}),indent=2))
