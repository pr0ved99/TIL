"""Reconstruct lifted forward CPS from paired raw timer counts, offline only."""
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/'03_Firmware/tests/duty_bench_candidate'))
from trace62 import decode

# First observed changed count, from the STM boot at 16:01:07.
# Only runs with a reported 47 updates and 2/2 are used for comparison.
RUNS = {'OFF':2068, 'P':2389, 'PI 1':2816, 'PI 2':3976}
GOAL = 300
PAT = re.compile(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)')


def write(name,rows):
    with (HERE/name).open('w',newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in row.items()})


def read():
    data = {}
    for line in (HERE/'forward_usb.txt').read_text(errors='replace').splitlines():
        m = PAT.fullmatch(line)
        if not m or m[1][11:23] < '16:01:07.500':
            continue
        seq,t,l,r = map(int,m.groups()[1:])
        assert seq not in data
        data[seq]=(t,l,r,m[1][11:23])
    return data


def delta(a,b):
    # TIM3 counts down and TIM5 counts up in forward motion.
    dt=b[0]-a[0]
    l=(a[1]-b[1]+32768)%65536-32768
    r=(b[2]-a[2]+2**31)%2**32-2**31
    return dt,l,r


def wifi():
    summaries = {}
    for source,phase,reason in [('post_retry','ABORTED','point_mismatch'),('later','PASS','')]:
        rows=[(ts,e) for ts,_,e in map(json.loads,(HERE/(source+'.jsonl')).read_text().splitlines())]
        states=[e for _,e in rows if e.get('phase')==phase]
        assert states and len({x['t62'] for x in states})==1
        x=states[0]
        assert (x['goal'],x['reason'])==(GOAL,reason)
        timing=decode(x['t62'])
        assert timing['counts_equal']
        status = {e['tel_count']:(s,e) for s,e in rows if e.get('source')=='STM_UART'}
        assert all(e['encoder_arm_seq']==timing['arm_seq'] for s,e in status.values())
        if source=='later':
            assert (x['ctl'],x['index'],x['updates'],x['proposed'])==('PI',2,47,70)
            locked = [(s,e) for s,e in status.values() if e['reason']=='ESTOP_ACTIVE']
            assert len(locked)>=5
            for s,e in locked[-5:]:
                assert e['encoder_valid'] and not e['stm_stale']
                assert all(e[key]==0 for key in ('left_pwm','right_pwm','left_cps','right_cps'))
            summaries['estop']={'first_seen':locked[0][0],'last_seen':locked[-1][0],
                                'distinct_reports':len(locked)}
        summaries[source]={k:x[k] for k in ('phase','reason','ctl','index','updates','proposed')}
        summaries[source]['timing']=timing
    (HERE/'timing.json').write_text(json.dumps(summaries,indent=2)+'\n')


def compute(data):
    # Use identical time bins for all four traces. A missing interior sample
    # joins two intervals for every trace, never fill it with a synthetic value.
    common=[i for i in range(51) if all(s+i in data for s in RUNS.values())]
    assert set(range(51))-set(common)=={15,24}
    summaries,series=[],[]
    for mode,start in RUNS.items():
        prev = max(i for i in data if i<start)
        assert start-prev<=2
        assert all(v>0 for v in delta(data[prev],data[start])[1:])
        assert all(delta(data[prev-j],data[prev])[1:]==(0,0) for j in (1,2))
        assert all(delta(data[start+51],data[start+j])[1:]==(0,0) for j in (52,53,54))
        for a,b in zip(common,common[1:]):
            dt,l,r=delta(data[start+a],data[start+b])
            assert dt==(b-a)*100 and dt in (100,200)
            if a>=5 and b<=45:
                assert l>0 and r>0
            series.append(dict(mode=mode,from_seq=start+a,to_seq=start+b,
                               end_stm_ms=data[start+b][0],from_s=a/10,to_s=b/10,
                               dt_ms=dt,left_counts=l,right_counts=r,left_cps=l*1000/dt,
                               right_cps=r*1000/dt,used=(a>=5 and b<=45)))
        sub=[k for k in series if k['mode']==mode and k['used']]
        total=sum(k['dt_ms'] for k in sub)
        assert total==4000 and len(sub)==38
        def mean(fn):
            return sum(fn(k['left_cps'],k['right_cps'])*k['dt_ms'] for k in sub)/total
        left,right=mean(lambda l,r:l),mean(lambda l,r:r)
        assert delta(data[start+5],data[start+45])==(4000,left*4,right*4)
        error=mean(lambda l,r:(abs(l-GOAL)+abs(r-GOAL))/2)
        gap=mean(lambda l,r:abs(l-r))
        summaries.append(dict(mode=mode,first_changed_pc=data[start][3],start_seq=start,
                    goal_cps=GOAL,window_ms=total,mean_left_cps=left,mean_right_cps=right,
                    mae_cps=error,mean_abs_gap_cps=gap,abs_mean_difference_cps=abs(left-right)))
    write('summary.csv',summaries)
    write('intervals.csv',series)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O.')
    compute(read())
    wifi()
