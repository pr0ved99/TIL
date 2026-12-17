"""Offline USB replay, with the selected modes taken from the reported screen results."""
import csv
import json
import re
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]/'03_Firmware/tests/duty_bench_candidate'))
from trace62 import decode


def save(name,rows):
    with (HERE/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    seqs={}
    # Restrict to the two trial windows. Skip buffered data from the previous STM boot.
    for line in (HERE/'forward_usb.txt').read_text(errors='replace').splitlines():
        m=re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)',line)
        if m and '16:40:27' <= m[1][11:19] <= '16:41:09':
            i,t,l,r=map(int,m.groups()[1:])
            assert i not in seqs
            seqs[i]=(t,l,r,m[1][11:23])
    segments=[]
    summary=[]
    for name,start,stop,n in [('OFF',823,873,47),('P',1199,1207,4)]:
        prev=seqs[start-1]
        base=prev
        assert all(seqs[i][1:3]==base[1:3] for i in (start-2,start-3))
        for i in range(start,stop+5):
            t,l,r,stamp=seqs[i]
            dl,dr=prev[1]-l,r-prev[2]
            assert t-prev[0]==100
            if i<=stop:
                assert dl>0 and dr>0
            else:
                assert (dl,dr)==(0,0)
            segments.append(dict(mode=name,pc_time=stamp,seq=i,stm_ms=t,from_first_change_ms=t-seqs[start][0],
                                 left_delta=dl,right_delta=dr,left_cps=10*dl,right_cps=10*dr,
                                 used=name=='OFF' and start+5<i<=start+45))
            prev=seqs[i]
        active=[x for x in segments if x['mode']==name and x['used']]
        assert len(active)==(40 if name=='OFF' else 0)
        def avg(fn):
            return sum(fn(v['left_cps'],v['right_cps']) for v in active)/len(active) if active else None
        summary.append(dict(mode=name,phase='PASS' if name=='OFF' else 'ABORTED',updates=n,
                            first_changed=seqs[start][3],change_span_ms=seqs[stop][0]-seqs[start][0],
                            total_left=base[1]-prev[1],total_right=prev[2]-base[2],
                            mean_left=avg(lambda l,r:l),mean_right=avg(lambda l,r:r),
                            mae=avg(lambda l,r:(abs(l-300)+abs(r-300))/2),mean_gap=avg(lambda l,r:abs(l-r))))
    after=[json.loads(l)[2] for l in (HERE/'after.jsonl').read_text().splitlines()]
    states=[v for v in after if v.get('kind')=='pv_state']
    assert states and len({v['t62'] for v in states})==1
    v=states[0]
    assert (v['ctl'],v['goal'],v['level'],v['index'],v['phase'],v['reason'],v['updates'])==(
           'P',300,90,1,'ABORTED','model_guard',4)
    stop=decode(v['t62'])
    assert stop['counts_equal'] and stop['write_to_pair_ms']==325
    statuses={v['tel_count']:v for v in after if v.get('source')=='STM_UART'}
    assert len(statuses)>=30
    assert all(s['encoder_valid'] and not s['stm_stale'] and s['reason']=='ESTOP_ACTIVE' and
               not any(s[k] for k in ('left_pwm','right_pwm','left_cps','right_cps')) for s in statuses.values())
    (HERE/'stop.json').write_text(json.dumps(stop,indent=2)+'\n')
    save('intervals.csv',segments)
    save('summary.csv',summary)


if __name__=='__main__':
    main()
