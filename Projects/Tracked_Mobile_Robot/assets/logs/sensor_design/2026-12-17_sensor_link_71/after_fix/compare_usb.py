"""Estimate track speeds from local USB counts only. No device access."""
from pathlib import Path
import csv
import sys
import json
import re

HERE = Path(__file__).resolve().parent
PAT = re.compile(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)')
MODES = ('OFF', 'P', 'PI')


def load(name):
    records = {}
    for line in (HERE/name).read_text().splitlines():
        m = PAT.fullmatch(line)
        if not m:
            continue
        seq,t,l,r = map(int,m.groups()[1:])
        assert seq not in records
        records[seq] = (t, -l, r, m[1])
    return records


def deltas(a,b):
    return tuple(y-x for x,y in zip(a[:3],b[:3]))


def groups(records):
    starts = []
    last = None
    for i,x in records.items():
        if i-1 not in records:
            continue
        _,dl,dr = deltas(records[i-1],x)
        if dl or dr:
            if last is None or i-last > 6:
                starts.append(i)
            last = i
    return starts


def compute(data,first,sgn,mode,start=4):
    # The first sample showing motion anchors the comparison. Skip four
    # more intervals, then use five full intervals and exclude coast.
    name = 'forward' if sgn==1 else 'reverse'
    goal = sgn*300
    samples = []
    for j in range(-2,15):
        a,b = data[first+j-1],data[first+j]
        dt,l,r = deltas(a,b)
        assert 100 <= dt <= 102, (first,j,dt)
        if j<0 or j>=13:
            assert not l and not r,(first,j,l,r)
        if start<j<=start+5:
            assert l*sgn>0 and r*sgn>0
            samples.append(dict(direction=name,mode=mode,anchor=first,seq=first+j,
                stm_end_ms=b[0],dt_ms=dt,left_counts=l,right_counts=r,
                left_cps=1000*l/dt,right_cps=1000*r/dt))
    t,l,r=deltas(data[first+start],data[first+start+5])
    _,full_l,full_r=deltas(data[first-1],data[first+14])
    assert len(samples)==5
    mae=sum(abs(x[k+'_counts']*1000-goal*x['dt_ms']) for x in samples for k in ('left','right'))/(2*t)
    gap=sum(abs(x['left_counts']-x['right_counts'])*1000 for x in samples)/t
    return dict(direction=name,mode=mode,pc_first=data[first][3],duration_ms=t,
                left_cps=1000*l/t,right_cps=1000*r/t,mae_cps=mae,abs_gap_cps=gap,
                net_left=full_l,net_right=full_r),samples


def write(name,rows):
    with (HERE/name).open('w',newline='') as file:
        output=csv.DictWriter(file,fieldnames=rows[0],lineterminator='\n')
        output.writeheader()
        for row in rows:
            output.writerow({k:round(v,3) if isinstance(v,float) else v for k,v in row.items()})



def check_wifi():
    sys.path.insert(0, str(HERE.parents[4]/'03_Firmware/tests/duty_bench_candidate'))
    from trace62 import read, decode
    off = read(HERE/'off.jsonl', require_t62=True, check_tel=True)
    assert off['phase']=='PASS' and off['index']==2
    report = {'off':off}
    for name in ('off','rev_off_end','relocked'):
        with (HERE/(name+'.jsonl')).open() as stream:
            log = [x for _,_,x in map(json.loads,stream)]
        states = [x for x in log if x.get('phase')=='PASS']
        target = 300 if name=='off' else -300
        assert states and all((x['ctl'],x['goal'],x['updates'],x['index'],x['proposed'])==
                              ('OFF',target,7,2,70 if target>0 else -70) for x in states)
        assert len({x['t62'] for x in states})==1
        status = {x['stm_t_ms']:x for x in log if x.get('source')=='STM_UART'}
        if name=='off':
            a,b=status[103136],status[103137]
            assert b['tel_count']==a['tel_count']+1
            assert (a['encoder_t_ms'],b['encoder_t_ms'])==(103131,103136)
            assert (a['left_pwm'],a['right_pwm'],b['left_pwm'],b['right_pwm'])==(68,)*4
            continue
        timing=decode(states[0]['t62'])
        assert timing['counts_equal'] and timing['write_to_pair_ms']==216
        expected = 'DISARM' if name=='rev_off_end' else 'ESTOP_ACTIVE'
        assert status and all(x['reason']==expected and not x['stm_stale'] and x['encoder_valid']
                              and x['encoder_arm_seq']==timing['arm_seq']
                              and not any(x[k] for k in ('left_cps','right_cps','left_pwm','right_pwm'))
                              for x in status.values())
        report[name] = dict(reason=expected,distinct_tel=len(status),saved_result=timing)
    (HERE/'timing.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    check_wifi()
    fw=load('off_usb.txt')
    rv=load('reverse_usb.txt')
    assert groups(fw)==[1024,1890,2653]
    assert groups(rv)==[3819,4202,4301,4321,4429,4739,5654]
    report,detail,early=[],[],[]
    # Match reported settings by time. Exclude other runs and manual rotation.
    for data,first,sgn,mode in [(fw,1024,1,'OFF'),(fw,1890,1,'P'),
                                (fw,2653,1,'PI'),(rv,4739,-1,'OFF')]:
        summary,rows=compute(data,first,sgn,mode)
        report.append(summary)
        detail.extend(rows)
        early.append(compute(data,first,sgn,mode,3)[0])
        print(mode, first, *(round(v,2) for v in list(summary.values())[3:]))
    events=[]
    for first,label in zip(groups(rv),['OFF stopped','unassigned','unassigned',
                                        'manual','unassigned','OFF completed','shutdown']):
        stop=first
        while True:
            changes=[i for i in range(stop+1,stop+7) if i in rv and i-1 in rv and rv[i][1:3]!=rv[i-1][1:3]]
            if not changes:
                break
            stop=changes[-1]
        _,dl,dr=deltas(rv[first-1],rv[stop])
        events.append(dict(first=first,last=stop,pc_first=rv[first][3],label=label,left_net=dl,right_net=dr))
    write('reverse_events.csv',events)
    write('summary.csv',report)
    write('intervals.csv',detail)
    write('one_interval_earlier.csv',early)
