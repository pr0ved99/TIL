"""Read the two timer counters using the STM time base. No device I/O."""
import csv
import re
from pathlib import Path
import sys

ENC = re.compile(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)')


def read(file):
    prev = None
    for line in file.read_text(errors="replace").splitlines():
        match = ENC.fullmatch(line)
        if not match:
            continue
        stamp = match[1][11:23]
        n,t,l,r = map(int, match.groups()[1:])
        if prev is not None:
            old,ms,a,b = prev
            dt = t-ms
            if n != old+1 or not 95 <= dt <= 105:
                print("discontinuity", stamp, old, n, dt)
            else:
                dl = (a-l+32768) % 65536-32768
                dr = (r-b+2**31) % 2**32-2**31
                yield stamp,n,t,dt,dl,dr,dl*1000/dt,dr*1000/dt
        prev = n,t,l,r


def report(rows):
    for stamp,n,t,dt,dl,dr,cl,cr in rows:
        if dl or dr:
            print(stamp,n,t,dt,dl,dr,round(cl),round(cr))
    if rows:
        print("last",rows[-1],"intervals",len(rows))


if __name__ == '__main__':
    base=Path(__file__).resolve().parent
    rows=list(read(base/"stm_usb.txt"))
    report(rows)
    if '--save' in sys.argv:
        with (base/'intervals.csv').open('w') as f:
            out=csv.writer(f,lineterminator='\n')
            out.writerow(["kst_end","seq","t_ms","dt_ms","left_counts","right_counts","left_cps","right_cps"])
            out.writerows(rows)
