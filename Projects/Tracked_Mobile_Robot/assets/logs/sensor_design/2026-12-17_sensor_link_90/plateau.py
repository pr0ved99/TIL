"""Offline description of short, separate runs. No device commands."""
from pathlib import Path
import json
import sys

from measure import read


def series(rows, side):
    previous = None
    part = []
    for row in rows:
        cps = row[6+side]
        active = abs(cps) >= 100
        if part and (not active or row[1] != previous[1]+1 or previous[6+side]*cps <= 0):
            yield part
            part = []
        if active:
            part.append(row)
        previous = row
    if part:
        yield part


def measure(part, side):
    rates = [abs(r[6+side]) for r in part]
    # Look at all full interior intervals together. No best-window selection.
    inside = part[1:-1]
    runs = dict(track=["left","right"][side], direction=("forward" if part[0][6+side]>0 else "reverse"),
                start_seq=part[0][1], end_seq=part[-1][1], first_change_kst=part[0][0],
                interval_cps=[round(x,1) for x in rates],
                counts=sum(r[4+side] for r in part), max_abs_cps=round(max(rates),1),
                other_total_abs_counts=sum(abs(r[5-side]) for r in part),
                interior_intervals=len(inside), plateau=False)
    if len(inside) >= 4:
        mean=abs(sum(r[4+side] for r in inside))*1000/sum(r[3] for r in inside)
        spread=(max(rates[1:-1])-min(rates[1:-1]))/mean
        runs.update(interior_mean_cps=round(mean,1), relative_span_pct=round(100*spread,2),
                    plateau=spread<=.05)
    return runs


def summarize(rows):
    return sorted([measure(part,side) for side in [0,1] for part in series(rows,side)],
                  key=lambda x:x["first_change_kst"])


if __name__=='__main__':
    source=Path(sys.argv[1])
    result=summarize(list(read(source)))
    if len(sys.argv)>2:
        Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
    else:
        for r in result:
            print(r)
