"""Recompute 320 CPS forward metrics from the captured ST-LINK encoder stream."""
from pathlib import Path
import csv, json, re
D = Path(__file__).resolve().parent
def save(name,records):
    with (D/(name+'.csv')).open('w', newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        wr.writeheader()
        wr.writerows(records)

def read():
    rows={}
    t0=json.loads((D/'ready.jsonl').read_text().splitlines()[-1])[0]
    for line in (D/'forward_usb.txt').read_text().splitlines():
        m=re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)',line)
        if not m or m[1]<t0:continue
        n,t,l,r=map(int,m.groups()[1:])
        assert n not in rows
        rows[n]=(t,l,r,m[1])
    return rows

def summary(mode,points):
    # Use counts over 500..4500 ms after the first changed sample,
    # following gate 80. A 200 ms gap is never treated as 100 ms.
    mid=[p for p in points if 500<p['elapsed_ms']<=4500]
    dt=sum(p['dt_ms'] for p in mid)
    assert dt==4000 and mid[-1]['elapsed_ms']==4500
    l=sum(p['dl'] for p in mid)/4
    r=sum(p['dr'] for p in mid)/4
    weighted=lambda fn:sum(p['dt_ms']*fn(p['left_cps'],p['right_cps']) for p in mid)/dt
    a=weighted(lambda l,r:(abs(l-320)+abs(r-320))/2)
    g=weighted(lambda l,r:abs(l-r))
    return dict(mode=mode,left_mean=l,right_mean=r,mean_diff=abs(l-r),
                target_mae=a,mean_abs_gap=g,samples=len(mid),span_ms=dt)

def get_run(data,mode,start,last):
    numbers=sorted(n for n in data if start-1<=n<=last+2)
    assert numbers[0]==start-1 and numbers[-1]==last+2
    assert data[last][1:3]==data[last+1][1:3]==data[last+2][1:3]
    points=[]
    for a,b in zip(numbers,numbers[1:]):
        prev,L,R,_=data[a]
        t,l,r,pc=data[b]
        dt=t-prev
        assert dt>0 and b-a>=1
        dl,dr=L-l,r-R
        points.append(dict(mode=mode,seq=b,pc=pc,stm_ms=t,dt_ms=dt,elapsed_ms=t-data[start][0],
                           dl=dl,dr=dr,left_cps=dl*1000/dt,right_cps=dr*1000/dt))
    print(mode, 'gaps',[(p['seq'],p['dt_ms']) for p in points if p['dt_ms']!=100],
          'counts',sum(p['dl'] for p in points),sum(p['dr'] for p in points))
    return points

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    data=read()
    table=[]
    results=[]
    totals=[]
    for mode,start,end,left,right in [('OFF',2249,2299,1769,1371),('P',779,830,1652,1465),('PI',1670,1720,1620,1585)]:
        raw=get_run(data,mode,start,end)
        assert [x['seq'] for x in raw if x['dt_ms']!=100]==([2275] if mode=='OFF' else [])
        assert len(raw)==end-start+3-(mode=='OFF')
        assert data[start-1][1]-data[end][1]==left and data[end][2]-data[start-1][2]==right
        totals.append((left,right))
        # OFF has no record for seq 2274. Use the same 2.4-2.6 s
        # count delta for all modes, without inventing a 2.5 s sample.
        pts=get_run({i:v for i,v in data.items() if i!=start+25},mode,start,end)
        assert [p['elapsed_ms'] for p in pts if p['dt_ms']!=100]==[2600]
        stats=summary(mode,pts)
        assert stats['samples']==39
        assert stats['left_mean']==(data[start+5][1]-data[start+45][1])/4
        assert stats['right_mean']==(data[start+45][2]-data[start+5][2])/4
        assert abs(stats['target_mae']-summary(mode,raw)['target_mae'])<1e-9
        assert abs(stats['mean_abs_gap']-summary(mode,raw)['mean_abs_gap'])<1e-9
        stats.update(first_seq=start,last_change=end,first_pc=data[start][3],left_count=left,right_count=right)
        table.extend(pts)
        results.append(stats)
    for name in ('post_off','finish'):
        records=[json.loads(x)[2] for x in (D/(name+'.jsonl')).read_text().splitlines()]
        assert len(records)>=5
        for obs in records:
            assert obs['stm_connected'] and not obs['stm_stale'] and obs['encoder_valid']
            assert not any(obs[k] for k in ('left_pwm','right_pwm','left_cps','right_cps'))
            if name=='post_off':
                assert tuple(map(sum,zip(*totals)))==(int(obs['left_count']),int(obs['right_count']))
            else:
                assert obs['reason']=='ESTOP_ACTIVE'
    save('intervals',table)
    save('summary',results)
    for item in results:print(item)

