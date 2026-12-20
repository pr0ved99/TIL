"""Replay the 153 right-reverse series. Read the archived files only."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean, pstdev

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from motor_bench import recover, summarize


def require(ok, message):
    if not ok:
        raise ValueError(message)


def usb_counts():
    with (HERE / 'usb.csv').open() as stream:
        rows = [(int(x['stm_ms']), 32768 - int(x['tim3']), int(x['tim5']) - 2**31)
                for x in csv.DictReader(stream)]
    require(rows[0][1:] == (0, 0), 'initial counter')
    require(all(y[0] > x[0] for x, y in zip(rows, rows[1:])), 'USB reset')
    return rows


def telemetry(log, start, end, pm):
    """An index change can arrive before the last in-window STM32 report."""
    points = {}
    for _, x in log['telemetry']:
        if x is None or not start <= x['stm_t_ms'] < end:
            continue
        require(x['boot_id'] == log['boot'] and x['stm_connected']
                and not x['stm_stale'] and x['encoder_valid'], 'stale report')
        require(x['state'] == 'ARMED' and x['right_pwm'] == -pm
                and -1000 < x['right_cps'] <= 0, 'unexpected output')
        require(x['left_pwm'] == x['left_cps'] == int(x['left_count']) == 0,
                'inactive track')
        t = x['stm_t_ms'] - start
        enc = x['encoder_t_ms'] - start
        require(0 <= t - enc <= 20 and enc >= 0, 'encoder age')
        row = dict(pm=pm, ms=t, enc_ms=enc, pwm_R=x['right_pwm'],
                   cps_R=x['right_cps'], count_R=int(x['right_count']))
        require(points.setdefault(t, row) == row, 'conflicting samples')
    rows = list(points.values())
    require(len(rows) == 50 and all(y['ms'] - x['ms'] == 100 for x, y in zip(rows, rows[1:])),
            'incomplete five-second report')
    return rows


def analyze(path, usb):
    log = json.loads(path.read_text())
    meta, indexed = recover(log)
    require(meta['terminal'] == 'PASS' and not meta['pi'] and meta['side'] == 2
            and meta['signs'] == [-1] and meta['run'] == 5, 'profile or verdict')
    pm = meta['value']
    states = [x for _, x in log['states'] if x['sel'] == log['sel']]
    start, end = (next(x['edge'] for x in states if x['index'] == i) for i in (1, 2))
    require(states[0]['index'] == 0 and end - start == 5000, 'timing')
    base, final = [tuple(map(int, x['counts'])) for x in (states[0], states[-1])]
    pre = max(r for r in usb if r[0] <= start)
    post = min(r for r in usb if r[0] >= states[-1]['tick'])
    require(start - pre[0] <= 250 and post[0] - states[-1]['tick'] <= 250, 'endpoints')
    require(pre[1:] == base and post[1:] == final, 'USB totals differ')
    span = [r for r in usb if pre[0] <= r[0] <= post[0]]
    require(all(r[1] == 0 for r in span), 'inactive track moved')
    points = telemetry(log, start, end, pm)
    by_ms = {r['ms']: r for r in points}
    for r in indexed:
        point = by_ms[r[2]]
        require((r[6], r[8], r[10]) == (point['count_R'], point['cps_R'], point['pwm_R']),
                'state and telemetry mismatch')
    omitted = set(by_ms) - {r[2] for r in indexed}
    require(omitted <= {points[-1]['ms']}, 'missing interior state')
    first, last = points[0], points[3]
    require(last['enc_ms'] - first['enc_ms'] == 300, 'initial window')
    steady = [-x['cps_R'] for x in points if x['ms'] >= 1000]
    require(len(steady) == 40, 'steady window')
    details = dict(session=log['session'], pm=pm, phase=meta['terminal'],
                   start_ms=start, duration_ms=end-start, count_to_rest=final[1]-base[1],
                   initial_from_ms=first['enc_ms'], initial_to_ms=last['enc_ms'],
                   initial_cps=round((first['count_R']-last['count_R']) / .3, 2),
                   counts_at_initial_end=base[1]-last['count_R'],
                   mean_after_1s=mean(steady), sd_after_1s=round(pstdev(steady), 2),
                   peak_cps=max(-x['cps_R'] for x in points), tel_reports=len(points),
                   indexed_reports=len(indexed),
                   indexed_mean_after_1s=summarize(meta, indexed)[0]['mean_after_1s'],
                   max_usb_gap_ms=max(y[0]-x[0] for x, y in zip(span, span[1:])),
                   source=path.name)
    return details, points


def write(name, rows):
    with (HERE / name).open('w') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    usb = usb_counts()
    runs = [analyze(p, usb) for p in HERE.glob('motorbench-*.json')]
    runs.sort(key=lambda pair: pair[0]['start_ms'])
    require([d['pm'] for d, _ in runs] == [100, 110, 120, 90], 'test sequence')
    write('summary.csv', [d for d, _ in runs])
    write('samples.csv', [r for _, rows in runs for r in rows])
