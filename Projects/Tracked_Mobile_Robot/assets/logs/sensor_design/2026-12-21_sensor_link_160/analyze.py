"""Offline audit of 159 lifted pivot and reference turns. All times use STM32 ms."""
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
sys.path.insert(0, str(HERE.with_name('2026-12-21_sensor_link_158')))
from ground119 import metrics, recover, require
from model import Proposal, SCALE, update


def save(file, header, rows):
    with (HERE / file).open('w') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


def turn(n):
    folder = HERE.with_name('2026-12-21_sensor_link_' + str(n))
    path, = folder.glob('ground119-air-A-*.json')
    log = json.loads(path.read_bytes())
    meta, rows = recover(log)
    require(meta['motion'] == 'A' and meta['goal'] == 400 and meta['seconds'] == 5
            and meta['limit'] == 2100 and meta['final_zero_confirmed'], 'profile')
    if n == 160:
        require(meta['launch'] == [-95, 90] and meta['liftedTurn'] and meta['terminal'] == 'PASS'
                and len(rows) == 47 and log['states'][-1][1]['index'] == 2, 'lifted trial')
    else:
        require(meta['reason'] == 'ground_skew', 'reference')
    tel = {}
    for _, x in log['telemetry']:
        require(x['boot_id'] == meta['boot'] and x['encoder_valid'] and x['stm_connected']
                and not x['stm_stale'], 'invalid telemetry')
        tel[x['encoder_t_ms'] - meta['first_ms']] = x
    (l0, r0), = {(int(x['left_count']), int(x['right_count'])) for t,x in tel.items() if t < 0}
    track = {}
    for t,x in sorted(tel.items()):
        if t < 0:
            continue
        l, r = l0 - int(x['left_count']), int(x['right_count']) - r0
        if x['left_pwm'] or x['right_pwm']:
            require(x['encoder_arm_seq'] == meta['arm'] and -100 <= x['left_pwm'] < 0
                    and 0 < x['right_pwm'] <= 100, 'direction')
        track[t] = (l, r, r-l, x['left_pwm'], x['right_pwm'])
    require(next(iter(track.values()))[3:] == (-95 if n == 160 else -90, 90), 'launch')
    zero = next(t for t,p in track.items() if p[3:] == (0, 0))
    first = rows[0][0]
    print(n, first, track[first][:3], 'first zero', zero, track[zero][:3], meta['terminal'])
    return meta, rows, tel, track, zero


def audit():
    compare = []
    for n in (147, 148, 160):
        meta, rows, tel, track, zero = turn(n)
        compare.extend((n, t, *p) for t,p in track.items() if t <= zero)
    save('comparison.csv','run ms travel_L travel_R lead_R pwm_L pwm_R',compare)
    usb = {}
    for line in (HERE / 'usb.txt').read_text().splitlines():
        m = re.search(r' ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)',line)
        if m:
            seq,t,a,b = map(int,m.groups())
            usb[t-meta['first_ms']] = (seq, a, b)
    base = usb[-50]
    # USB packet 608 lacks the ENC prefix. Do not synthesize a sample.
    require(set(range(-50, 5351, 100)).difference(usb) == {1050}, 'USB gaps')
    for t,(seq,_,_) in usb.items():
        if -50 <= t <= 5350:
            require(t == (seq-base[0])*100 - 50, 'USB sequence')
    counts = {t:(a-base[1], b-base[2]) for t,(_,a,b) in usb.items()}
    differences = {}
    for t,p in track.items():
        if t in counts:
            diff = tuple(a-b for a,b in zip(counts[t],p[:2]))
            if any(diff):
                differences[t] = diff
    print('USB vs telemetry',len(track.keys() & counts.keys()),differences)
    require(counts[rows[0][0]] == track[rows[0][0]][:2] and counts[zero] == track[zero][:2]
            and all(max(map(abs,d)) <= 1 for d in differences.values()), 'USB agreement')
    state = (0,0)
    data = []
    previous = counts[rows[0][0]-100]
    for i,(t,applied,lc,rc,lp,rp) in enumerate(rows):
        l,r,gap = track[t][:3]
        require(t == rows[0][0] + i*100 and (lc,rc) == (tel[t]['left_cps'],tel[t]['right_cps'])
                and (lc,rc) == ((previous[0]-l)*10,(r-previous[1])*10), 'encoder window')
        previous = (l,r)
        pwm,state = update('A',state,(l,r),(lc,rc),100,Proposal())
        require(pwm == (lp,rp), 'PI replay')
        data.append((t,applied,l,r,gap,lc,rc,lp,rp,state[0]/SCALE,state[1]/SCALE))
    save('pi.csv','ms applied_ms travel_L travel_R lead_R cps_L cps_R pm_L pm_R model_i_L_pm model_i_R_pm',data)
    print('last 1 s between PI reports', [a-b for a,b in zip(data[-1][2:5],data[-11][2:5])])
    print('I at +12', [r[0] for r in data if r[-2] == 12])
    print('extremes', min((p[2],t) for t,p in track.items()),max((p[2],t) for t,p in track.items() if t<=zero))
    print(metrics(rows,goal=400,motion='A'))


if __name__ == '__main__':
    audit()
