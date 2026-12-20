"""Offline replay of the four 30 s fixed-duty recordings. Never infer a PASS from zero PWM."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean, pstdev

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from motor_bench import recover, require

DURATION = 30000


def trial(path):
    log = json.loads(path.read_text())
    meta, indexed = recover(log)
    track, sign = meta['side'] - 1, meta['signs'][0]
    require(track in (0, 1) and len(meta['signs']) == 1 and not meta['pi']
            and meta['value'] == 110 and meta['run'] == 30, path.name)
    code = 'LR'[track] + ('F' if sign == 1 else 'R')
    selected = [x for _, x in log['states'] if x['sel'] == log['sel']]
    start, end = (next(x['edge'] for x in selected if x['index'] == i) for i in (1, 2))
    last = selected[-1]
    require(selected[0]['index'] == 0 and end-start == DURATION, 'duration')
    require(last['fresh'] and last['index'] == 2 and last['tick'] >= end
            and not any(last[k] for k in ('left', 'right', 'lc', 'rc')), 'last report')
    base, final = (tuple(map(int, x['counts'])) for x in (selected[0], last))
    idle = 1-track
    require(all(int(x['counts'][idle]) == base[idle] for x in selected), 'idle encoder')
    # A stage change may already be visible when the final active TEL arrives.
    samples, stop = {}, {}
    for _, x in log['telemetry']:
        if not x or x['stm_t_ms'] < start:
            continue
        t, enc = x['stm_t_ms']-start, x['encoder_t_ms']-start
        require(x['boot_id'] == log['boot'] and x['stm_connected'] and not x['stm_stale']
                and x['encoder_valid'] and 0 <= t-enc <= 20 and not x['drop'] and not x['err'],
                'report health')
        pwm, cps = (x['left_pwm'], x['right_pwm']), (x['left_cps'], x['right_cps'])
        counts = (int(x['left_count']), int(x['right_count']))
        require(pwm[idle] == cps[idle] == 0 and counts[idle] == base[idle], 'inactive track')
        if t >= DURATION:
            require(pwm == (0, 0), 'output after end')
            row = (x['state'], cps, counts)
            require(stop.setdefault(t, row) == row, 'conflicting stop report')
            continue
        require(x['state'] == 'ARMED' and pwm[track] == sign*110 and 0 <= sign*cps[track] < 1000,
                'direction or output')
        row = (enc, *counts, *cps, *pwm)
        require(samples.setdefault(t, row) == row, 'conflicting sample')
    ts = sorted(samples)
    require(len(ts) == 300 and all(b-a == 100 for a,b in zip(ts,ts[1:])), '100 ms grid')
    for r in indexed:
        require(samples[r[2]] == (r[4]-start, *r[5:]), 'state and telemetry differ')
    require(set(ts) - {r[2] for r in indexed} <= {ts[-1]}, 'missing interior state')
    require(len(stop) >= 2 and all(stop[t] == ('DISARMED', (0, 0), final)
                                  for t in sorted(stop)[-2:]), 'stop confirmation')
    speeds = [sign*samples[t][3+track] for t in ts]
    require(min(speeds[10:]) > 0, 'zero speed after start')
    # Exclude the first second. Compare equal four-second windows.
    early, late = mean(speeds[10:50]), mean(speeds[260:300])
    # Cross-check with the count change inside each window, excluding the stop interval.
    def count_rate(i):
        a, b = samples[ts[i]], samples[ts[i+39]]
        return round(sign*(b[1+track]-a[1+track])*1000/(b[0]-a[0]), 2)

    session = log['session']
    info = dict(session=session, code=code, ui=meta['terminal'], last_phase=last['phase'],
                start_ms=start, run_ms=end-start, reports=len(ts), indexed=len(indexed),
                cps_1_5=early, cps_26_30=late, delta=late-early,
                pct=round(100*(late-early)/early, 2), cps_1_30=round(mean(speeds[10:]), 2),
                sd_1_30=round(pstdev(speeds[10:]), 2), counts_to_rest=final[track]-base[track],
                count_cps_early=count_rate(10), count_cps_late=count_rate(260),
                first_pwm_zero_ms=min(stop), first_both_zero_ms=min(t for t in stop if stop[t][1]==(0,0)),
                last_state_ms=last['tick']-start, source=path.name)
    raw = [(session,code,t,*samples[t]) for t in ts]
    seconds = [(session,code,i,i+1,mean(speeds[10*i:10*(i+1)])) for i in range(30)]
    return info, raw, seconds


def save(name, header, rows):
    with (HERE/name).open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def main():
    runs = sorted((trial(p) for p in HERE.glob('motorbench-*.json')), key=lambda r:r[0]['session'])
    require([(s['session'],s['code']) for s,_,_ in runs] ==
            [(34,'LF'), (35,'LR'), (36,'RF'), (37,'RR')], 'unexpected set of recordings')
    save('summary.csv', runs[0][0].keys(), (s.values() for s,_,_ in runs))
    save('samples.csv', 'session code ms enc_ms count_L count_R cps_L cps_R pwm_L pwm_R'.split(),
         (r for _,raw,_ in runs for r in raw))
    save('seconds.csv', 'session code from_s to_s speed_cps'.split(),
         (r for _,_,seconds in runs for r in seconds))
    with (HERE.with_name('2026-12-21_sensor_link_155')/'summary.csv').open() as f:
        previous = [r for r in csv.DictReader(f) if r['pm']=='110' and r['run_ms']=='5000']
    current = {s['code']:s for s,_,_ in runs}
    save('comparison.csv', 'code earlier_session group earlier_1_5 session now_1_5 delta'.split(),
         ((r['code'],r['session'],r['group'],r['mean_after_1s'],s['session'],s['cps_1_5'],
           s['cps_1_5']-float(r['mean_after_1s'])) for r in previous for s in [current[r['code']]]))


if __name__ == '__main__':
    main()
