from pathlib import Path
import re,csv,statistics
root=Path(__file__).resolve().parent if __file__!='<stdin>' else Path.cwd()
def enc():
    runs=[[]]
    for raw in (root/'forward_usb.txt').read_text(errors='replace').splitlines():
        m=re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)',raw)
        if not m or m[1][11:23]<'18:55:59.000':continue
        i,t,l,r=map(int,m.groups()[1:])
        if runs[-1] and t<runs[-1][-1][1]:runs.append([])
        runs[-1].append((i,t,l,r,m[1][11:23]))
    return runs

def events(rows):
    groups=[]
    for j in range(1,len(rows)):
        if rows[j][2:4]==rows[j-1][2:4]:continue
        if not groups or rows[j][1]-rows[groups[-1][-1]][1]>400:groups.append([])
        groups[-1].append(j)
    return [(g[0],g[-1]) for g in groups]

def intervals():
    boots=enc()
    table=[]
    for run,boot,first,last in [(1,1,273,321),(2,3,100,117)]:
        rows=boots[boot]
        a,z=next((a,z) for a,z in events(rows) if rows[a][0]==first)
        assert rows[z][0]==last
        for j in range(a,z+3):
            seq,t,l,r,ts=rows[j]
            prev,m,L,R,_=rows[j-1]
            assert seq==prev+1 and t-m==100
            table.append(dict(run=run,seq=seq,stm_ms=t,pc=ts,from_first_change_ms=t-rows[a][1],
                              left_delta=L-l,right_delta=r-R,left_cps=10*(L-l),right_cps=10*(r-R)))
        assert rows[z][2:4]==rows[z+1][2:4]==rows[z+2][2:4]
        subset=[e for e in table if e['run']==run]
        print(run,first,last,rows[a][4],rows[z][4],rows[z][1]-rows[a][1],
              sum(e['left_delta'] for e in subset),sum(e['right_delta'] for e in subset))
        if run==1:
            mid=[e for e in subset if 500<e['from_first_change_ms']<=4500]
            assert len(mid)==40
            print('4s', *(statistics.mean(e[side] for e in mid) for side in ('left_cps','right_cps')))
            print('gap abs',statistics.mean(abs(e['left_cps']-e['right_cps']) for e in mid))
    with (root/'intervals.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(table)


if __name__=='__main__':
    intervals()

