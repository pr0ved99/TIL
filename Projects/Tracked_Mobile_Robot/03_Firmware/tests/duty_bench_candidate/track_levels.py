"""Analyze passive TMR telemetry after a lifted low-duty run. Never connects to a board."""
from itertools import groupby
import csv
from pathlib import Path
from statistics import median
import sys

from levels import samples

SIDES = ('left', 'right')
HEADER = ('run', 'arm', 'start', 'mode', 'duty_pm', 'track', 'samples', 'continuous', 'from_rest',
          'left_count_delta', 'right_count_delta', 'left_median_cps', 'right_median_cps',
          'left_end_cps', 'right_end_cps', 'left_tail_cps', 'right_tail_cps',
          'right_minus_left_tail', 'valid_full_step')


def signed(speeds, direction):
    return [direction * v for v in speeds]


def summarize(filename, mode):
    previous = []
    def group(row):
        x = row[1]
        return tuple(x[k] for k in ('boot_id','encoder_arm_seq','state','left_pwm','right_pwm'))
    for (boot, arm, state, left, right), rows in groupby(samples([filename]), group):
        rows = list(rows)
        data = [x for _,x in rows]
        if not left and not right:
            previous = data[-5:]
            continue
        level = left or right
        direction = 1 if level > 0 else -1
        track = 'both' if left and right else ('left' if left else 'right')
        ticks = [x['stm_t_ms'] for x in data]
        gaps = [b-a for a,b in zip(ticks,ticks[1:])]
        continuous = all(g==100 for g in gaps)
        from_rest = (len(previous) >= 2 and
                     previous[-1]['boot_id'] == boot and previous[-1]['encoder_arm_seq'] == arm
                     and ticks[0]-previous[-1]['stm_t_ms'] == 100 and
                     all(not r['left_cps'] and not r['right_cps'] for r in previous[-2:]))
        previous = []
        valid = state == 'ARMED' and (left == right or not (left and right)) and continuous and len(data)==10
        valid = valid and all(r['encoder_valid'] and r['encoder_arm_valid'] for r in data)
        delta = [direction*(int(data[-1][s+'_count'])-int(data[0][s+'_count'])) for s in SIDES]
        cps = [signed([x[s+'_cps'] for x in data],direction) for s in SIDES]
        end = [v[-1] for v in cps]
        tail = [median(v[-5:]) for v in cps] if len(data)>=5 else [None,None]
        for i, name in enumerate(SIDES):
            counts=[int(x[name+'_count']) for x in data]
            if track in ('both', name):
                valid = valid and delta[i]>0 and end[i]>0 and min(cps[i])>=0
                valid = valid and all((b-a)*direction>=0 for a,b in zip(counts,counts[1:]))
            else:
                valid = valid and len(set(counts))==1 and not any(cps[i])
        yield dict(zip(HEADER, (filename.name,arm,rows[0][0],mode,level,track,len(data),continuous,from_rest,
            *delta,*(median(v) for v in cps), *end, *tail,
            tail[1]-tail[0] if valid and track=='both' else None, valid), strict=True))


if __name__ == '__main__':
    writer=csv.DictWriter(sys.stdout,fieldnames=HEADER,lineterminator='\n')
    writer.writeheader()
    for item in sys.argv[1:]:
        mode,filename=item.split('=',1)
        writer.writerows(summarize(Path(filename),mode))
