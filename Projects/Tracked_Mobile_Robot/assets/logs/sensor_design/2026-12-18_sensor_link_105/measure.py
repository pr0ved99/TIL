"""Offline reduction of the recorded #105 USB encoder counts and final ESP32 state."""
import csv
from itertools import pairwise
import json
from pathlib import Path
import re
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/'03_Firmware/tests/duty_bench_candidate'))
from trace62 import decode


def save(name, rows):
    with (HERE/name).open('w',newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def verdict():
    snapshots = [x for _,_,x in map(json.loads,(HERE/'end.jsonl').read_text().splitlines())
                 if x.get('kind')=='pv_state']
    state = snapshots[0]
    assert len(snapshots)>1 and all(x==state for x in snapshots)
    assert all(state[k]==v for k,v in dict(ctl='PI_PAIR', goal=500, goalR=320, proposed=90,
        updates=47, capL=0, capR=0, phase='PASS', index=2, lc=0, rc=0, left=0, right=0).items())
    info = decode(state['t62'])
    assert info['counts_equal'] and not info['invalid'] and not info['skipped']
    (HERE/'stop_time.json').write_text(json.dumps(info,indent=2)+'\n')
    samples = [x for _,x in map(json.loads,(HERE/'finish_013723.jsonl').read_text().splitlines())]
    assert len(samples)==5 and len({x['tel_count'] for x in samples})==5
    for x in samples:
        assert x['boot_id']==state['boot'] and x['encoder_arm_seq']==info['arm_seq']
        assert x['reason']=='ESTOP_ACTIVE' and x['encoder_valid'] and not x['stm_stale']
        assert not any(x[k] for k in ('left_cps','right_cps','left_pwm','right_pwm','err','drop'))
    print('final state snapshots',len(snapshots),'ESTOP samples',len(samples))
    return info


def intervals(info):
    pattern = re.compile(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)')
    rows = {}
    for line,s in enumerate((HERE/'stm_usb.txt').read_text().splitlines(),1):
        m=pattern.fullmatch(s)
        if m and 548<=int(m[2])<=615:
            key=int(m[2])
            assert key not in rows
            rows[key]=(line,m[1],*map(int,m.groups()[2:]))
    assert list(rows)==list(range(548,616))
    assert rows[549][2]==info['enc_stm']
    assert rows[611][2]==info['zero_stm'] and rows[612][2]==info['second_stm']
    assert rows[611][3:]==rows[612][3:]
    assert rows[553][3:]==(32768,2147483648)
    result=[]
    for prev,k in pairwise(rows):
        line,pc,t,l,r=rows[k]
        _,_,old,pl,pr=rows[prev]
        dt=t-old
        assert dt==100 and abs(l-pl)<32768 and abs(r-pr)<2**31
        L,R=pl-l,r-pr
        if k<=553 or k>=606:
            assert (L,R)==(0,0)
        if 554<=k<=604:
            assert L>0 and R>0
        result.append(dict(seq=k,line=line,pc=pc,t_ms=t,elapsed_ms=t-rows[554][2],
                           delta_L=L,delta_R=R,cps_L=L*10,cps_R=R*10,
                           analysis=int(574<k<=599)))
    assert sum(p['delta_L'] for p in result)==32768-rows[605][3]==2524
    assert sum(p['delta_R'] for p in result)==rows[605][4]-2147483648==1699
    save('intervals.csv',result)
    return result


def summarize(samples,lo,hi):
    subset=[s for s in samples if lo<s['elapsed_ms']<=hi]
    assert len(subset)*100==hi-lo
    out = dict(start_ms=lo,end_ms=hi,intervals=len(subset),start_seq=subset[0]['seq']-1,
               end_seq=subset[-1]['seq'])
    for side,goal in [('L',500),('R',320)]:
        speeds=[s['cps_'+side] for s in subset]
        out[side+'_counts']=sum(s['delta_'+side] for s in subset)
        out[side+'_mean']=mean(speeds)
        out[side+'_low'],out[side+'_high']=min(speeds),max(speeds)
        out[side+'_bias']=round(mean(speeds)-goal,3)
        out[side+'_mae']=mean(abs(v-goal) for v in speeds)
    differences=[s['cps_L']-s['cps_R'] for s in subset]
    out['mean_gap']=mean(differences)
    out['gap_mae']=mean(abs(d-180) for d in differences)
    out['left_faster']=sum(d>0 for d in differences)
    return out


if __name__=='__main__':
    data=intervals(verdict())
    # Ignore the start and ramp, and allow 0.5 s before the stop edge.
    rows=[summarize(data,2000,4500),summarize(data,2500,4500)]
    rows.extend(summarize(data,t,t+500) for t in range(2000,4500,500))
    save('speeds.csv',rows)
    print(rows[0])
