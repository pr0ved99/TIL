"""Replay the ESP32 results from the archived target schedule and PI algorithm."""
import csv
import json
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from room02_profile import at, profile, ForwardPI

def load(path):
    rows=[]
    with path.open() as f:
        for row in csv.DictReader(f):
            rows.append({k: v if k=='phase' else int(v) for k,v in row.items()})
    assert 1<=len(rows)<=47
    plan = profile()
    pi = ForwardPI()
    for i,r in enumerate(rows):
        assert all(r[k]==rows[0][k] for k in ('boot','session','arm','sel','phase','first_ms'))
        assert r['phase'] in ('PASS','ABORTED') and r['count']==len(rows) and r['n']==i+1
        ms=r['ms']
        assert 300<=ms<=r['applied_ms']<5000 and r['applied_ms']-ms<=20
        assert not i or 100<=ms-rows[i-1]['ms']<=120
        q=at(plan,ms)
        assert (r['source'],r['goal_L'],r['goal_R'])==(q.number,*q.pair)
        pi.receive(ms,ms,q.pair)
        pm=pi.update(ms,(r['cps_L'],r['cps_R']))
        assert not pi.closed and pm==(r['pm_L'],r['pm_R']), (i+1,pm,r)
    return rows

def aligned(rows):
    """Each velocity sample covers the interval BEFORE its own output update."""
    for i,target in enumerate(rows):
        is_route=target['source']!=0
        r=dict(n=target['n'],phase='route' if is_route else 'prep',source=target['source'],
               start_ms=target['ms'],applied_ms=target['applied_ms'],
               goal_L=target['goal_L'],goal_R=target['goal_R'],
               pm_L=target['pm_L'],pm_R=target['pm_R'])
        if i+1==len(rows):
            yield dict(r,reason='no_following_report')
            continue
        new=rows[i+1]
        r.update(end_ms=new['ms'],duration_ms=new['ms']-target['ms'],
                 cps_L=new['cps_L'],cps_R=new['cps_R'])
        different=i==0 or any(rows[i-1]['goal_'+s]!=r['goal_'+s] for s in 'LR')
        if different and r['applied_ms']>r['start_ms']:
            yield dict(r,reason='mixed_targets')
            continue
        el,er=[r['cps_'+k]-r['goal_'+k] for k in 'LR']
        yield dict(r,reason='ok',err_L=el,err_R=er,err_L_minus_R=el-er)


def statistics(pairs,phase):
    selected=[r for r in pairs if r['phase']==phase]
    good=[r for r in selected if r['reason']=='ok']
    dt=sum(r['duration_ms'] for r in good)
    def mae(field):
        return round(sum(abs(r[field])*r['duration_ms'] for r in good)/dt,4)
    return dict(requests=len(selected),windows=len(good),ms=dt,
                mae_L=mae('err_L'),mae_R=mae('err_R'),mae_L_minus_R=mae('err_L_minus_R'),
                min_cps_LR=[min(r['cps_'+s] for r in good) for s in 'LR'],
                cap_LR=[sum(r['pm_'+s]==100 for r in selected) for s in 'LR'])


def telemetry(rows):
    result={}
    for stamp,reason in [('093524','BOOT'),('093654','DISARM'),('093710','DISARM'),
                         ('093734','ESTOP_ACTIVE')]:
        records=[json.loads(l)[1] for l in (HERE/f'telemetry_{stamp}.jsonl').read_text().splitlines()]
        assert len(records)==len({r['tel_count'] for r in records})==5
        for r in records:
            assert r['boot_id']==rows[0]['boot'] and r['reason']==reason
            assert r['encoder_valid'] and not r['stm_stale'] and r['stm_connected']
            assert not any(r[k] for k in ('left_pwm','right_pwm','left_cps','right_cps','drop','err'))
            if reason!='BOOT':
                assert r['encoder_arm_seq']==rows[0]['arm']
        counts={(int(r['left_count']),int(r['right_count'])) for r in records}
        assert len(counts)==1
        result[stamp]=counts.pop()
    return result


def usb(first):
    pattern=r' ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)'
    samples=[]
    for text in (HERE/'stm_usb.txt').read_text().splitlines():
        m=re.search(pattern,text)
        if not m: continue
        seq,t,l,r=map(int,m.groups())
        if seq==1: samples=[]
        samples.append((seq,t,32768-l,r-2147483648))
    series=[s for s in samples if -300<=s[1]-first<=5600]
    assert series[0][2:]==(0,0) and series[-1][1]-first>=5400
    assert all(b[0]==a[0]+1 and 99<=b[1]-a[1]<=103 for a,b in zip(series,series[1:]))
    moving=[b for a,b in zip(series,series[1:]) if a[2:]!=b[2:]]
    assert all(b[2]>a[2] and b[3]>a[3] for a,b in zip(moving,moving[1:-1]))
    return dict(first_change=moving[0],last_change=moving[-1],prior=moving[-2],
                later=samples[-1],stable_counts=series[-1][2:])


def main():
    if not __debug__: raise RuntimeError('Assertions required')
    rows=load(HERE/'room02_3519510854_1_1.csv')
    assert rows[0]['phase']=='PASS' and len(rows)==47
    pairs=list(aligned(rows))
    path=[r for r in pairs if r['phase']=='route']
    excluded={r['n']:r['reason'] for r in pairs if r['reason']!='ok'}
    transition=next(r for r in path if r['goal_L']>r['goal_R'])
    onset=transition['applied_ms']
    before=rows[transition['n']-1]
    assert before['cps_L']<before['cps_R']
    def faster(r):
        return r['reason']=='ok' and r['start_ms']>=onset and r['cps_L']>r['cps_R']
    a,b=next((a,b) for a,b in zip(path,path[1:]) if faster(a) and faster(b))
    low,=[r for r in path if r['source']==169]
    assert low['reason']=='ok'
    states=telemetry(rows)
    samples=usb(rows[0]['first_ms'])
    assert states['093654']==states['093710']==samples['stable_counts']
    assert states['093734']==samples['later'][2:]
    summary=dict(prep=statistics(pairs,'prep'),route=statistics(pairs,'route'),
                 skipped=sorted(set(range(143,173))-{r['source'] for r in path}),excluded=excluded,
                 transition=dict(applied_ms=onset,prior_LR=[before['cps_L'],before['cps_R']],
                                 first_ms=a['end_ms']-onset,confirmed_ms=b['end_ms']-onset),
                 low=low,telemetry_counts=states,usb=samples)
    with (HERE/'response.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(pairs[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(pairs)
    (HERE/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    main()
