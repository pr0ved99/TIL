"""SENSOR-LINK 102. Use the recorded timer deltas for each joint USB interval."""
from pathlib import Path
from itertools import pairwise
import csv
import re

root = Path(__file__).resolve().parent
pattern = re.compile(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)')

def wrap(x,bits):
    half = 1 << (bits-1)
    return (x+half)%(2*half)-half

def write(filename,rows):
    with (root/filename).open('w', newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def intervals():
    rows = []
    for line_number,line in enumerate((root/'stm_usb.txt').read_text().splitlines(),1):
        m=pattern.fullmatch(line)
        if m and m[1] >= '2026-12-18T01:13:33':
            rows.append((line_number,m[1],*map(int,m.groups()[1:])))
    points=[]
    for a,b in pairwise(rows):
        line,pc,seq,t,tl,tr=b
        dt=t-a[3]
        # Only complete ENC rows. Never interpolate a lost USB line.
        if not seq>a[2] or abs(dt-100*(seq-a[2]))>5:
            raise ValueError((a,b))
        dl=wrap(a[4]-tl,16)
        dr=wrap(tr-a[5],32)
        points.append(dict(line=line,pc=pc,seq=seq,ms=t,dt=dt,dl=dl,dr=dr,
                           L=dl*1000/dt,R=dr*1000/dt))
    return points

def summary(block, name):
    dt=sum(p['dt'] for p in block)
    row=dict(window=name, from_seq=block[0]['seq']-1, to_seq=block[-1]['seq'],
             span_ms=dt, intervals=len(block))
    def avg(f):
        return sum(f(p)*p['dt'] for p in block)/dt
    for side in ['L','R']:
        n = sum(p['d'+side.lower()] for p in block)
        row[side+'_counts']=n
        row[side+'_mean']=1000*n/dt
        row[side+'_min']=min(p[side] for p in block)
        row[side+'_max']=max(p[side] for p in block)
        row[side+'_mae']=avg(lambda p:abs(p[side]-500))
    row['signed_gap']=row['L_mean']-row['R_mean']
    row['absolute_gap']=avg(lambda p:abs(p['L']-p['R']))
    return row

if __name__ == '__main__':
    # Sequence 2931 is the first simultaneous forward change since preflight.
    series=[p for p in intervals() if 2928<=p['seq']<=2988]
    assert len(series)==61 and all(p['dt']==100 for p in series)
    t0=next(p['ms'] for p in series if p['dl'] or p['dr'])
    assert t0==293532
    for p in series:
        p['elapsed_ms']=p['ms']-t0
        p['error_L']=p['L']-500
        p['error_R']=p['R']-500
    write('intervals.csv',series)
    windows=[]
    for name,lo,hi in [('middle',500,4500),*((f'second_{k+1}',500+k*1000,1500+k*1000) for k in range(4))]:
        block=[p for p in series if lo<p['elapsed_ms']<=hi]
        assert len(block)*100==hi-lo
        windows.append(summary(block,name))
    write('speeds.csv',windows)
    mid=windows[0]
    assert mid['L_counts']==32500-30470 and mid['R_counts']==2147485879-2147483878
    assert all(p['dl']>0 and p['dr']>0 for p in series if 0<=p['elapsed_ms']<=5000)
    print('Combined mean absolute error', (mid['L_mae']+mid['R_mae'])/2)
