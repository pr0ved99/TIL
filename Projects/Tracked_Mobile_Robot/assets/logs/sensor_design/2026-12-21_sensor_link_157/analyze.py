"""Offline replay of the two 11% forward / rest / reverse / rest trials."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from motor_bench import recover, require


def trial(path):
    log = json.loads(path.read_text())
    meta, indexed = recover(log)
    active = meta['side'] - 1
    require(active in (0, 1) and not meta['pi'] and meta['value'] == 110
            and meta['signs'] == [1, -1, 1, -1] and meta['run'] == 10 and meta['rest'] == 5,
            'unexpected cycle')
    require(meta['terminal'] == 'PASS', 'inspect incomplete test separately')
    session, side, idle = log['session'], 'LR'[active], 1-active
    states = [x for _, x in log['states'] if x['sel'] == log['sel']]
    edges = {x['index']: x['edge'] for x in states if x['index']}
    start = edges[1]
    require([edges[i]-start for i in range(1,9)] == [0,10000,15000,25000,30000,40000,45000,55000],
            'unexpected timing')
    base, final = (tuple(map(int,x['counts'])) for x in (states[0],states[-1]))
    require(states[0]['index'] == 0 and states[-1]['index'] == 8, 'stage range')
    # Collect by report timestamp. The last report of a drive can arrive with the stop index.
    points = {}
    for _, x in log['telemetry']:
        if not x:
            continue
        t = x['stm_t_ms']-start
        if t < -100:
            continue
        enc = x['encoder_t_ms']-start
        require(x['boot_id'] == log['boot'] and x['stm_connected'] and not x['stm_stale']
                and x['encoder_valid'] and 0 <= t-enc <= 20 and not x['drop'] and not x['err'],
                'report health')
        counts = (int(x['left_count']), int(x['right_count']))
        pwm, cps = (x['left_pwm'],x['right_pwm']), (x['left_cps'],x['right_cps'])
        require(pwm[idle] == cps[idle] == 0 and counts[idle] == base[idle], 'inactive track')
        if 0 <= t < 60000:
            require(x['state'] == 'ARMED', 'controller state')
        else:
            require(pwm == cps == (0,0) and counts == (base if t < 0 else final), 'endpoints')
            if t >= 60000:
                require(x['state'] == 'DISARMED', 'disarm')
        item = (enc, *counts, *cps, *pwm)
        require(points.setdefault(t,item) == item, 'conflicting sample')
    ts = sorted(t for t in points if 0 <= t < 60000)
    require(len(ts) == 600 and all(b-a == 100 for a,b in zip(ts,ts[1:])), 'report intervals')
    require(ts[0]-100 in points and ts[-1]+100 in points, 'endpoint coverage')
    seen = set()
    for row in indexed:
        t = row[3]-start
        require(points[t] == (row[4]-start,*row[5:]), 'state / telemetry mismatch')
        seen.add(t)

    segments, raw, seconds = [], [], []
    count, cps, pwm = 1+active, 3+active, 5+active
    for i, sign in enumerate(meta['signs']):
        ticks = ts[150*i:150*(i+1)]
        drive, rest = ticks[:100], ticks[100:]
        begin = edges[2*i+1]-start
        stop = edges[2*i+2]-start
        require(set(drive)-seen <= {drive[-1]}, 'missing interior stage report')
        require(all(points[t][pwm] == sign*110 for t in drive), 'drive PWM')
        require(all(points[t][pwm] == 0 for t in rest), 'rest PWM')
        speed = [sign*points[t][cps] for t in drive]
        require(min(speed) >= 0 and max(speed) < 1000 and min(speed[10:]) > 0, 'direction or stall')
        before, after = points[ticks[0]-100][count], points[ticks[-1]][count]
        # Only count zeros followed by zero speed and a stationary counter through the pause.
        unstable = [t for t in rest if points[t][cps] or points[t][count] != after]
        stable = max(unstable)+100 if unstable else rest[0]
        require(stable in rest and rest[-1]-stable >= 4000, 'rest coverage')
        early, late = mean(speed[10:50]), mean(speed[60:100])

        def count_rate(j):
            a,b = points[drive[j]],points[drive[j+39]]
            return round(sign*1000*(b[count]-a[count])/(b[0]-a[0]),2)

        segments.append(dict(session=session,side=side,cycle=i//2+1,direction='F' if sign>0 else 'R',
                             start_ms=begin,stop_ms=stop,pm=sign*110,first_s=mean(speed[:10]),
                             cps_1_5=early,cps_6_10=late,delta=late-early,
                             pct=round(100*(late-early)/early,2),cps_1_10=round(mean(speed[10:]),2),
                             count_cps_early=count_rate(10),count_cps_late=count_rate(60),
                             start_count=before,rest_count=after,change=after-before,
                             pwm_zero_ms=rest[0]-stop,settled_report_ms=stable-stop,
                             stable_span_ms=rest[-1]-stable,indexed=len(seen.intersection(drive))))
        raw.extend((session,side,t,*points[t]) for t in ticks)
        for j in range(15):
            sec = ticks[10*j:10*j+10]
            seconds.append((session,side,15*i+j,mean(points[t][cps] for t in sec),points[sec[0]][pwm]))
    require(sum(s['change'] for s in segments) == final[active]-base[active], 'net count')
    return segments,raw,seconds


def save(name, header, rows):
    with (HERE/name).open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def main():
    runs = [trial(p) for p in sorted(HERE.glob('motorbench-*.json'))]
    summary = [s for segments,_,_ in runs for s in segments]
    require([(a[0]['session'],a[0]['side']) for a,_,_ in runs] == [(40,'L'),(41,'R')], 'input set')
    save('summary.csv',summary[0].keys(),(s.values() for s in summary))
    save('samples.csv','session side ms enc_ms count_L count_R cps_L cps_R pwm_L pwm_R'.split(),
         (r for _,rows,_ in runs for r in rows))
    save('seconds.csv','session side from_s signed_cps pm'.split(),
         (r for _,_,seconds in runs for r in seconds))


if __name__ == '__main__':
    main()
