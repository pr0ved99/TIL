"""SENSOR-LINK-100. Reduce the recorded encoder counters, using the STM clock."""
from pathlib import Path
from itertools import pairwise
import csv
import re
import statistics as stats

here = Path(__file__).resolve().parent
pattern = re.compile(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)')
samples = []
for line_no, line in enumerate((here / 'stm_usb.txt').read_text().splitlines(), 1):
    m = pattern.fullmatch(line)
    if m and line_no >= 3001:  # final reboot, three intervals before the first change
        samples.append((line_no, m[1], *map(int, m.groups()[1:])))

def delta(value, width):
    half = 1 << (width - 1)
    return (value + half) % (2 * half) - half

def save(name, rows):
    with (here / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

t0 = next(r[3] for r in samples if r[2] == 858)
intervals = []
for a, b in pairwise(samples):
    line, pc, seq, ms, tim3, tim5 = b
    dt = ms - a[3]
    if dt != 100 or seq != a[2]+1:
        raise ValueError(f'Discontinuous USB record at {line}')
    dl, dr = delta(a[4]-tim3, 16), delta(tim5-a[5], 32)
    intervals.append(dict(line=line, pc=pc, seq=seq, stm_ms=ms, dt_ms=dt, elapsed_ms=ms-t0,
                          dl=dl, dr=dr, left_cps=dl*1000/dt, right_cps=dr*1000/dt))
save('intervals.csv', intervals)
windows = []
# Each interval is labelled by its end. Sample 858 is the first changed reading.
for name, start, end in [('like_98',400,900), ('middle',500,4500),
                         *((f'second_{k+1}',500+1000*k,1500+1000*k) for k in range(4))]:
    block = [r for r in intervals if start < r['elapsed_ms'] <= end]
    w = dict(window=name, from_ms=start, to_ms=end, start_seq=block[0]['seq']-1,
             end_seq=block[-1]['seq'], intervals=len(block))
    for side, d in [('left','dl'), ('right','dr')]:
        speeds = [r[side+'_cps'] for r in block]
        w[side+'_counts'] = sum(r[d] for r in block)
        w[side+'_mean'] = stats.mean(speeds)
        w[side+'_min'] = min(speeds)
        w[side+'_max'] = max(speeds)
        w[side+'_sd'] = round(stats.pstdev(speeds), 2)
    w['mean_gap_cps'] = w['left_mean'] - w['right_mean']
    windows.append(w)
save('speeds.csv', windows)
