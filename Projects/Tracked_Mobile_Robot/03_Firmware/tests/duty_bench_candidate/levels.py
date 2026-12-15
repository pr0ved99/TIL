"""Group real, fresh STM32 reports by arm and contiguous PWM plateau. No device I/O."""
import csv
import gzip
from itertools import groupby
import json
from pathlib import Path
from statistics import median
import sys


def samples(paths):
    for path in paths:
        with (gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()) as src:
            yield from read_file(src)


def read_file(src):
    prev = None
    for line in src:
        if not line.endswith('\n'):
            continue
        stamp, _, x = json.loads(line)
        if x.get("source") != "STM_UART" or x.get("stm_stale"):
            continue
        key = x['boot_id'], x['tel_count'], x['stm_t_ms']
        if key == prev:
            continue  # ESP broadcasts a snapshot more frequently than STM updates.
        prev = key
        yield stamp, x


def plateaus(rows):
    def group(row):
        x = row[1]
        return (x['boot_id'], x['state'], x['encoder_arm_seq'], x['left_pwm'], x['right_pwm'])

    for (_, state, arm, left, right), items in groupby(rows, group):
        chunk = list(items)
        if state != "ARMED" and not (left or right):
            continue
        data = [x for _, x in chunk]
        t = [x['stm_t_ms'] for x in data]
        gaps = [b-a for a, b in zip(t, t[1:])]
        valid = all(x['encoder_valid'] and x['encoder_arm_valid'] for x in data)
        values = []
        for side in ('left', 'right'):
            count = [int(x[side + '_count']) for x in data]
            speed = [x[side + '_cps'] for x in data]
            values.extend([count[-1]-count[0], median(speed), speed[-1]])
        yield [chunk[0][0], arm, state, left, right, len(data), t[0], t[-1],
               max(gaps, default=''), valid, *values]


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow("time,arm,state,left_permille,right_permille,n,first_ms,last_ms,max_gap_ms,valid,"
                 "left_delta,left_median_cps,left_last_cps,right_delta,right_median_cps,right_last_cps".split(','))
    out.writerows(plateaus(samples(map(Path, sys.argv[1:]))))
