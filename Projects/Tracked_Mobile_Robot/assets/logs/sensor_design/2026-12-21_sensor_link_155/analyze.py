"""Replay lifted single-track trials. Keep the selected track, UI result and board verdict separate."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean, pstdev

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from motor_bench import recover, require


def trial(path):
    log = json.loads(path.read_text())
    meta, indexed = recover(log)
    session = log['session']
    track = meta['side'] - 1
    require(track in (0, 1) and not meta['pi'] and len(meta['signs']) == 1, path.name)
    sign, pm = meta['signs'][0], meta['value']
    code = 'LR'[track] + ('F' if sign > 0 else 'R')
    states = [s for _, s in log['states'] if s['sel'] == log['sel']]
    start, end = (next(s['edge'] for s in states if s['index'] == i) for i in (1, 2))
    require(states[0]['index'] == 0 and end-start == 1000*meta['run'], 'duration')
    last = states[-1]
    require(last['fresh'] and last['index'] == 2 and last['tick'] >= end
            and not any(last[k] for k in ('left', 'right', 'lc', 'rc')), 'final stop')
    require((last['phase'], last['reason']) in [('PASS', ''), ('ABORTED', 'released')],
            'inspect other termination')
    require(last['phase'] != 'PASS' or last['proposed'] == pm*sign, 'completed duty')
    base, final = (list(map(int, s['counts'])) for s in (states[0], last))
    inactive = 1-track
    require(all(int(s['counts'][inactive]) == base[inactive] for s in states), 'idle encoder')
    zero_ms, points = None, {}
    # The display may change to the stop index before the final drive report.
    for _, x in log['telemetry']:
        if x is None or x['stm_t_ms'] < start:
            continue
        t, enc = x['stm_t_ms']-start, x['encoder_t_ms']-start
        require(x['boot_id'] == log['boot'] and x['stm_connected'] and not x['stm_stale']
                and x['encoder_valid'] and 0 <= t-enc <= 20, 'fresh report')
        pwm = (x['left_pwm'], x['right_pwm'])
        if t >= end-start:
            if zero_ms is None and pwm == (0, 0):
                zero_ms = t
            continue
        if t >= 5000:
            continue
        cps = (x['left_cps'], x['right_cps'])
        counts = (int(x['left_count']), int(x['right_count']))
        require(x['state'] == 'ARMED' and pwm[track] == sign*pm and 0 <= sign*cps[track] < 1000,
                'drive sign or duty')
        require(pwm[inactive] == cps[inactive] == 0 and counts[inactive] == base[inactive],
                'inactive track')
        row = (enc, *counts, *cps, *pwm)
        require(points.setdefault(t, row) == row, 'conflicting report')
    require(zero_ms is not None, 'missing zero output')
    release = next((s['tick']-start for s in states if s['reason'] == 'released'), None)
    if last['phase'] == 'ABORTED':
        require(release is not None and release >= zero_ms, 'early release report')
    ticks = sorted(points)
    require(len(ticks) == 50 and all(b-a == 100 for a, b in zip(ticks,ticks[1:])), 'report grid')
    seen = set()
    for r in indexed:
        if r[2] < 5000:
            require(points[r[2]] == (r[4]-start, *r[5:]), 'state and telemetry differ')
            seen.add(r[2])
    require(set(ticks)-seen <= {ticks[-1]}, 'interior gap')
    a, b = (points[ticks[i]] for i in (0, 3))
    dt = b[0]-a[0]
    require(295 <= dt <= 305, 'initial timing')
    steady = [sign*points[t][3+track] for t in ticks if t >= 1000]
    require(len(steady) == 40 and min(steady)>0, 'steady samples')
    group = 'extra' if session == 24 else ('reference' if meta['run'] != 5 else 'main')
    info = dict(session=session, group=group, code=code, pm=pm, start_ms=start, run_ms=end-start,
                initial_from_ms=a[0], initial_to_ms=b[0],
                initial_cps=round(sign*(b[1+track]-a[1+track])*1000/dt, 2),
                mean_after_1s=mean(steady), sd_after_1s=round(pstdev(steady),2),
                left_start=base[0], right_start=base[1], left_rest=final[0], right_rest=final[1],
                zero_output_ms=zero_ms, released_report_ms=release,
                ui=meta['terminal'], board=last['phase'], reason=last['reason'],
                reports=len(ticks), indexed=len(seen), source=str(Path('..')/path.parent.name/path.name))
    return info, [(session, t, *points[t]) for t in ticks]


def main():
    files = list(HERE.glob('motorbench-*.json'))
    files.extend(HERE.with_name('2026-12-21_sensor_link_154').glob('motorbench-*.json'))
    files.extend(HERE.with_name('2026-12-21_sensor_link_152').glob('motorbench-MXULF09030*.json'))
    runs = sorted(map(trial, files), key=lambda pair: pair[0]['session'])
    data = {r['session']: r for r, _ in runs}
    require(len(data) == len(runs) and set(data) == {3, *range(14,27), 31,32,33}, 'sessions')
    require([data[s]['code'] for s in (24,25,32)] == ['LF','RF','LF']
            and all(data[s]['pm'] == 110 for s in (24,25,32)), '110 per mille')
    main_keys = Counter((x['code'],x['pm']) for x in data.values() if x['group']=='main')
    require(main_keys == Counter((c,p) for c in ('LF','LR','RF','RR') for p in (90,100,110,120)
                                if (c,p) != ('LF',90)), 'coverage')
    with (HERE/'summary.csv').open('w') as stream:
        out = csv.DictWriter(stream, fieldnames=next(iter(data.values())).keys(), lineterminator='\n')
        out.writeheader()
        out.writerows(data.values())
    with (HERE/'samples.csv').open('w') as stream:
        out = csv.writer(stream, lineterminator='\n')
        out.writerow('session ms encoder_ms count_L count_R cps_L cps_R pwm_L pwm_R'.split())
        for _, rows in runs:
            out.writerows(rows)


if __name__ == '__main__':
    main()
