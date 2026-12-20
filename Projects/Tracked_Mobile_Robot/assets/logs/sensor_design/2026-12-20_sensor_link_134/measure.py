"""Reproduce the three air runs using only the saved PC and ST-LINK records."""
import csv
import json
from pathlib import Path
import re
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import FIELDS, metrics, recover, require
from forward_pair import ForwardPI


def counts(t):
    return int(t['left_count']), int(t['right_count'])


def compare_usb(meta, tel):
    first = meta['first_ms']
    # Use the original line exactly as logged. A truncated label needs
    # independent confirmation at the same encoder tick in the saved web file.
    samples, partial = [], []
    for line in (HERE / 'stm_usb.txt').read_text().splitlines():
        match = re.fullmatch(r'(\S+) (ENC|NC),seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)', line)
        if not match:
            continue
        seq, ms, a, b = map(int, match.groups()[2:])
        if not -350 <= ms-first <= 6000:
            continue
        pair = (32768-a, b-2147483648)
        if match[2] != 'ENC':
            require(any(s['encoder_t_ms'] == ms and counts(s) == pair for s in tel),
                    f'unconfirmed partial label at {seq}')
            partial.append(seq)
        samples.append((seq, ms, pair, match[1]))
    require(samples and samples[0][1] < first and samples[-1][1] >= first+5700, 'USB coverage')
    require(all(b[0]-a[0] == 1 and b[1]-a[1] == 100 for a, b in zip(samples, samples[1:])),
            'USB sequence or period')
    require(samples[0][2] == counts(tel[0]) and samples[-1][2] == counts(tel[-1]), 'USB endpoints')
    compared, differences = 0, []
    for _, ms, pair, _ in samples:
        same_tick = [counts(s) for s in tel if s['encoder_t_ms'] == ms]
        if same_tick:
            # main.c reads the counter registers separately for USB and the control loop.
            compared += 1
            if any(p != pair for p in same_tick):
                differences.append(dict(ms=ms, usb=pair, telemetry=sorted(set(same_tick))))
    changes = [b for a, b in zip(samples, samples[1:]) if b[2] != a[2]]
    return dict(first_change=changes[0][3], last_change=changes[-1][3],
                number_of_samples=len(samples), compared_ticks=compared, differences=differences,
                partial_labels=partial,
                delta_counts=[y-x for x, y in zip(samples[0][2], samples[-1][2])])


def read_run(session):
    name = f'ground119-air-400cps-5s-2100ct-2081199482-{session}-1.json'
    log = json.loads((HERE / name).read_text())
    meta, rows = recover(log)
    require((meta['boot'], meta['session'], meta['ui'], meta['surface'], meta['goal'],
             meta['seconds'], meta['limit']) == (2081199482, session, 133, 'air', 400, 5, 2100), name)
    require(meta['terminal'] == 'PASS' and meta['final_zero_confirmed'] and len(rows) == 47, name)
    require(all(b[0]-a[0] == 100 for a, b in zip(rows, rows[1:])), 'report interval')
    pi = ForwardPI()
    for ms, _, left, right, lp, rp in rows:
        pi.receive(ms, ms, (400, 400))
        require(pi.update(ms, (left, right)) == (lp, rp), f'PI mismatch at {ms}')
    tel = [s for _, s in log['telemetry']]
    require(all(s['stm_connected'] and not s['stm_stale'] and
                s['err'] == s['drop'] == 0 and s['startup_state'] == 'READY' for s in tel), name)
    # An ARM boundary can invalidate the previous sample before the first PWM.
    invalid = [s for s in tel if not s['encoder_valid']]
    require(all(s['stm_t_ms'] < meta['first_ms'] and not s['encoder_arm_valid'] and
                s['state'] == 'ARMED' and s['left_pwm'] == s['right_pwm'] == 0 for s in invalid),
            'invalid encoder outside zero-output pre-start interval')
    active = [s for s in tel if s['left_pwm'] or s['right_pwm']]
    require(active and active[0]['left_pwm'] == active[0]['right_pwm'] == 90, 'launch')
    require(all(s['encoder_arm_valid'] and s['encoder_arm_seq'] == meta['arm'] and
                0 < s['left_pwm'] <= 100 and 0 < s['right_pwm'] <= 100 for s in active), 'output')
    tail = [s for s in tel if s['stm_t_ms'] > active[-1]['stm_t_ms']]
    require(tail and tail[-1]['state'] == 'DISARMED' and
            tail[-1]['left_cps'] == tail[-1]['right_cps'] == 0, 'stop')
    zero = next(s for s in tail if s['left_cps'] == s['right_cps'] == 0)
    offset = meta['first_ms']
    return dict(file=name, session=session, pairs=len(rows), terminal=meta['terminal'],
                usb=compare_usb(meta, tel), start_ms=offset,
                invalid_before_start_ms=[s['stm_t_ms']-offset for s in invalid], first_report_ms=rows[0][0],
                last_report_ms=rows[-1][0], first_pwm_zero_report_ms=tail[0]['stm_t_ms']-offset,
                first_cps_zero_report_ms=zero['stm_t_ms']-offset,
                peak_correction_pm=[max(r[i] for r in rows) for i in (4, 5)],
                full=metrics(rows, 400), early=metrics(rows[:17], 400), late=metrics(rows[16:], 400)), rows


def aggregate(pairs):
    return dict(n=len(pairs), mean_cps=[round(mean(side), 3) for side in zip(*pairs)],
                mae_cps=round(mean(abs(v-400) for pair in pairs for v in pair), 3),
                mean_abs_gap_cps=round(mean(abs(l-r) for l, r in pairs), 3))


if __name__ == '__main__':
    runs = [read_run(i) for i in (1, 2, 3)]
    # Each sample represents the preceding 100 ms. Use the first as a boundary only.
    windows = {key: aggregate([r[2:4] for _, rows in runs for r in rows[start:end]])
               for key, start, end in [('early', 1, 17), ('late', 17, 47), ('full', 1, 47)]}
    summary = dict(runs=[r for r, _ in runs], windows=windows)
    (HERE / 'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    with (HERE / 'corrections.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['session', 'n', *FIELDS])
        for result, rows in runs:
            for n, row in enumerate(rows, 1):
                writer.writerow([result['session'], n, *row])
    print(windows)
    for result, _ in runs:
        print(result['session'], result['usb'], result['peak_correction_pm'])
