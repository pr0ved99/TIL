from pathlib import Path
import re, csv, statistics, json

folder=Path(__file__).resolve().parent if __file__!='<stdin>' else Path.cwd()
ready = [json.loads(l) for l in (folder/'ready.jsonl').read_text().splitlines()]
start = ready[-1][0]
def recordings():
    data=[]
    for raw in (folder/'forward_usb.txt').read_text().splitlines():
        m=re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)',raw)
        if not m or m[1] < start:
            continue
        seq,t,l,r=map(int,m.groups()[1:])
        data.append((seq,t,l,r,m[1]))
    return data

def events(data):
    blocks=[]
    for i, row in enumerate(data):
        if i and row[2:4]!=data[i-1][2:4] and row[0]==data[i-1][0]+1:
            if not blocks or row[1]-data[blocks[-1][-1]][1]>400:
                blocks.append([])
            blocks[-1].append(i)
    return [(b[0],b[-1]) for b in blocks]

def metrics(rows):
    mid=[r for r in rows if 500<int(r['from_first_change_ms'])<=4100]
    assert len(mid)==36 and [int(r["from_first_change_ms"]) for r in mid]==list(range(600,4101,100))
    l=[int(r['left_cps']) for r in mid]
    r=[int(r['right_cps']) for r in mid]
    return dict(left_mean=statistics.mean(l),right_mean=statistics.mean(r),
                mean_gap=abs(statistics.mean(l)-statistics.mean(r)),
                mean_absolute_gap=statistics.mean(abs(a-b) for a,b in zip(l,r)),
                left_mae=statistics.mean(abs(a-320) for a in l),
                right_mae=statistics.mean(abs(a-320) for a in r))

def intervals(data,a,b):
    table=[]
    assert a>0 and b+2<len(data)
    for i in range(a,b+3):
        seq,t,l,r,pc=data[i]
        prev,last,L,R,_=data[i-1]
        assert seq==prev+1 and t-last==(109 if seq==1532 else 100)
        table.append(dict(seq=seq,pc=pc,stm_ms=t,dt_ms=t-last,from_first_change_ms=t-data[a][1],
                          left_delta=L-l,right_delta=r-R,left_cps=round(1000*(L-l)/(t-last),3),right_cps=round(1000*(r-R)/(t-last),3)))
    assert data[b][2:4]==data[b+1][2:4]==data[b+2][2:4]
    return table


def main():
    d=recordings()
    a,b=events(d)[0]
    rows=intervals(d,a,b)
    assert rows[0]['seq']==1490 and rows[-1]['seq']==1536
    assert (sum(r['left_delta'] for r in rows),sum(r['right_delta'] for r in rows))==(1441,1196)
    assert [r['dt_ms'] for r in rows if r['seq']==1532]==[109]
    assert len(ready)==6
    for name,state,reason,n in [('ready','DISARMED','BOOT',6),
                                ('after','DISARMED','DISARM',5),
                                ('finish','FAULT','ESTOP_ACTIVE',5)]:
        values=[json.loads(l)[2] for l in (folder/(name+'.jsonl')).read_text().splitlines()]
        assert len(values)==n
        for s in values:
            assert s['stm_connected'] and not s['stm_stale'] and s['encoder_valid']
            assert (s['state'],s['reason'])==(state,reason)
            assert not any(s[k] for k in ('left_pwm','right_pwm','left_cps','right_cps','drop'))
            if name!='ready':
                assert (s['left_count'],s['right_count'],s['encoder_arm_seq'])==('1441','1196',1615680111)
    with (folder/'../2026-12-17_sensor_link_80/intervals.csv').open() as f:
        off=[r for r in csv.DictReader(f) if r['mode']=='OFF']
    stats=[dict(run=run, **metrics(v)) for run,v in [('80_OFF',off),('86_P',rows)]]
    for name,table in [('intervals',rows),('comparison',stats)]:
        with (folder/(name+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(table)
    print(stats)


if __name__=='__main__':
    main()

