"""Recheck forward trials from stored USB timer values. No board connection."""
import csv
import re
import sys
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENC = re.compile(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)')
OLD = ROOT.parent / '2026-12-17_sensor_link_74'
RUNS = [
    (74, 90, OLD / 'start_usb.txt', 420, '16:22:48'),
    (93, 90, OLD.with_name('2026-12-17_sensor_link_93') / 'stm_usb.txt', 420, '22:30:56'),
    (98, 120, ROOT / 'stm_usb.txt', 329, '00:36:23'),
]


def analyze(run, duty, source, first, time):
    rows = []
    for lineno, line in enumerate(source.read_text().splitlines(), 1):
        m = ENC.fullmatch(line)
        if m:
            rows.append((lineno, m[1], *map(int, m.groups()[1:])))
    at, = [i for i, r in enumerate(rows) if r[2] == first and r[1][11:19] == time]
    # The first changed sample is the end of USB interval 1. Take intervals 6..10.
    t = {i: rows[at+i-1] for i in range(-1, 16)}
    intervals = []
    for i in range(16):
        prev, row = t[i-1], t[i]
        assert row[2] == prev[2]+1 and row[3] - prev[3] == 100
        # No wraps near either counter's midpoint during these trials.
        left, right = prev[4]-row[4], row[5]-prev[5]
        if 1 <= i <= 11:
            assert left > 0 and right > 0
        if i == 0 or i >= 13:
            assert left == right == 0
        if i == 12:
            assert abs(left) <= 2 and abs(right) <= 2
        intervals.append(dict(run=run, usb_line=row[0], end_kst=row[1], seq=row[2],
                              t_ms=row[3], interval=i, used=int(6<=i<=10),
                              dL=left, dR=right, left_cps=10*left, right_cps=10*right))
    a,b = t[5],t[10]
    assert b[3] - a[3] == 500
    l,r = a[4]-b[4], b[5]-a[5]
    assert (l,r) == tuple(sum(x[key] for x in intervals if x['used']) for key in ('dL','dR'))
    net = (t[0][4]-t[15][4], t[15][5]-t[0][5])
    assert net == tuple(sum(x[key] for x in intervals) for key in ('dL','dR'))
    return dict(run=run, requested_permille=duty, seq_start=a[2], seq_end=b[2],
                start_ms=a[3],end_ms=b[3],delta_left=l,delta_right=r,left_cps=2*l,
                right_cps=2*r,gap_cps=2*(l-r),net_left=net[0],net_right=net[1]), intervals


def save(name, rows):
    with (ROOT / name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def route_limits():
    """Rescale existing target pairs only, without simulating feedback or motion."""
    sys.path.insert(0,str(ROOT.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
    import pair_pi
    assert (pair_pi.MIN_CPS,pair_pi.MAX_CPS)==(280,320)
    source=OLD.with_name('2026-12-17_sensor_link_95') / 'targets.csv'
    with source.open() as f:
        inputs=[(float(row['raw_L']),float(row['raw_R'])) for row in csv.DictReader(f)
                if row['route']=='arrive' and (float(row['raw_L']) or float(row['raw_R']))]
    assert len(inputs)==172 and all(l>0 and r>0 for l,r in inputs)
    limits=[]
    for top in (320,400,500,562,600):
        with patch.object(pair_pi, 'MAX_CPS', top):
            pairs=[pair_pi.limit_pair(*x) for x in inputs]
            below=sum(not pair_pi.supported(y) for y in pairs)
            assert below==sum(min(y)<280 for y in pairs)
            limits.append(dict(assumed_cap_cps=top,commands=len(inputs),below_280=below,
                               lowest_cps=round(min(map(min,pairs)),2)))
    assert limits[0]['below_280']==71
    assert sum(min(y)<280 for y in inputs)==2
    return limits


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    table, trace = [], []
    for inputs in RUNS:
        result, rows = analyze(*inputs)
        table.append(result)
        trace.extend(rows)
        print(result)
    save('speeds.csv',table)
    save('intervals.csv',trace)
    save('route_limits.csv',route_limits())
