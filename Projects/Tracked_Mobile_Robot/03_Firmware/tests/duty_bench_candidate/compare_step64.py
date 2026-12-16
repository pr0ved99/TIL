"""Compare the first 100-permille left-only 1 s step in three saved trials."""
import csv
import gzip
import json
from pathlib import Path
import sys

DATA = Path(__file__).resolve().parents[3] / 'assets/logs/sensor_design'
INPUTS = ('54/board/bench06', '59/left_forward/observer', '64/observer')


def summarize(name):
    path = DATA / ('2026-12-16_sensor_link_' + name + '.jsonl.gz')
    with gzip.open(path, 'rt') as f:
        reports = {x['tel_count']: x for _,_,x in map(json.loads, f) if x.get('source') == 'STM_UART'}
    first = next(k for k,x in reports.items() if x['left_pwm'] == 100)
    seq = [reports[i] for i in range(first-1, first+14)]
    if ([r['stm_t_ms'] - seq[0]['stm_t_ms'] for r in seq] != list(range(0, 1500, 100)) or
            [r['left_pwm'] for r in seq] != [0] + [100]*10 + [0]*4 or
            any(r['right_pwm'] or r['right_cps'] or r['right_count'] != seq[0]['right_count'] or
                not r['encoder_valid'] or r['stm_stale'] or r['err'] != seq[0]['err'] or
                r['drop'] != seq[0]['drop'] for r in seq)):
        raise ValueError(f'{name}: incomparable samples')
    count = [int(r['left_count']) - int(seq[0]['left_count']) for r in seq]
    off = seq[11]
    zero = next(i for i in range(11,14) if seq[i]['left_cps'] == seq[i+1]['left_cps'] == 0
                and count[i] == count[i+1])
    # Entries 5 and 10 correspond to the fifth and tenth PWM-on reports.
    return [name, first, count[1], count[5], count[10], count[10]-count[5],
            count[11], count[zero]-count[11], count[zero], seq[zero]['stm_t_ms']-off['stm_t_ms']]


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['source', 'first_tel', 'on1', 'on5', 'on10', 'delta_500ms', 'first_off',
                  'delta_after_off', 'at_first_zero', 'off_to_zero_ms'])
    for name in INPUTS:
        out.writerow(summarize(name))
