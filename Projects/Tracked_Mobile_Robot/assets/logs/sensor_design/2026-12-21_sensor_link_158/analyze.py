"""Use archived measurements to screen settings, never to predict a new trajectory."""
import csv
import json
import sys
from itertools import combinations, product
from pathlib import Path
from statistics import mean, median

from model import Proposal, trim, update, LEFT_REVERSE_OFFSET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import recover, require


def folder(n):
    return HERE.with_name('2026-12-21_sensor_link_'+str(n))


def rows(n, name='summary'):
    with (folder(n)/(name+'.csv')).open() as stream:
        return list(csv.DictReader(stream))


def write(name, data):
    with (HERE/(name+'.csv')).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=data[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


def history():
    # Compare the full stepped sweep and a subset around the present base.
    data = rows(149, 'direction')
    fitted = []
    for lo, hi in [(61, 99), (70, 90)]:
        for code in ('LF', 'LR', 'RF', 'RR'):
            pts = []
            for row in data:
                pm = int(row['signed_duty_pm'])
                if (row['side'][0].upper() == code[0] and (pm > 0) == (code[1] == 'F')
                        and lo <= abs(pm) <= hi):
                    pts.append((abs(pm), float(row['last_500_cps'])))
            require(sorted(x for x, y in pts) == list(range(lo, hi + 1)), 'sweep')
            slope = median((b[1] - a[1]) / (b[0] - a[0]) for a, b in combinations(pts, 2))
            intercept = median(y - slope * x for x, y in pts)
            estimate = (400 - intercept) / slope
            require(lo <= estimate <= hi and slope > 0, 'outside sweep')
            fitted.append(dict(code=code, low=lo, high=hi, n=len(pts), slope=round(slope, 4),
                               intercept=round(intercept, 4), pm_at_400=round(estimate, 3)))
    require(round(fitted[1]['pm_at_400'] - fitted[0]['pm_at_400']) * 1000 == LEFT_REVERSE_OFFSET,
            'offset no longer agrees with archived estimate')
    write('history', fitted)


def startup():
    # Avoid counting #3 again in 155 or counting 154 twice. RR 90 also has a stall.
    samples = {}

    def add(code, pm, speed):
        samples.setdefault((code, pm), []).append(float(speed))

    for r in rows(152):
        code = r['track'] + r['direction']
        if r['result'] == 'PASS':
            add(code, 90, r['initial_cps'])
        else:
            require(code == 'RR' and r['reason'] == 'stopped', 'unexpected failure')
    for r in rows(153):
        if int(r['pm']) <= 100:
            add('RR', int(r['pm']), r['initial_cps'])
    for r in rows(155):
        if int(r['pm']) <= 100 and r['group'] == 'main':
            add(r['code'], int(r['pm']), r['initial_cps'])
    old = {(r['side'][0].upper(), int(r['signed_duty_pm'])): int(r['first_300_counts'])
           for r in rows(149, 'direction')}
    candidates = []
    for turn, back, front in [('A', 'LR', 'RF'), ('D', 'RR', 'LF')]:
        for pm in range(90, 101):
            # Cross all observed single-track values for a sensitivity check.
            combos = product(samples[back, 90], samples[back, 100], samples[front, 90])
            gaps = [0.3 * (f - (a + (b - a) * (pm - 90) / 10)) for a, b, f in combos]
            candidates.append(dict(
                turn=turn, forward_pm=90, reverse_pm=pm, recent_reverse_measured=int(pm in (90, 100)),
                reverse_90_stall=int(turn == 'D'),
                old_front_lead=old[front[0], 90] - old[back[0], -pm] if pm < 100 else '',
                min_front_lead=round(min(gaps), 2), max_front_lead=round(max(gaps), 2),
                worst_abs=round(max(map(abs, gaps)), 2)))
    write('startup', candidates)


def sustained():
    data = []
    for n in (152,153,155,156,157):
        if n == 152:
            pts = rows(n,'samples')
            for r in rows(n):
                code = r['track']+r['direction']
                leg = [abs(int(x['cps_'+code[0]])) for x in pts if x['run']==code and 1000<=int(x['ms'])<5000]
                require(len(leg)==(40 if r['result']=='PASS' else 0), '152 samples')
                data.append(dict(source=n,session=r['source'].split('-')[-2],code=code,pm=90,
                    cps_1_5=mean(leg) if leg else '', note=r['reason'] or 'single',
                    result=r['result']))
        elif n in (153,155):
            for r in rows(n):
                if r.get('group')=='reference':
                    continue
                # 155 includes 154's four RR runs. The end status remains in the source.
                data.append(dict(source=154 if n==155 and r['code']=='RR' else n,
                     session=r['session'],code=r.get('code','RR'),pm=int(r['pm']),
                     cps_1_5=float(r['mean_after_1s']), note=r.get('group', 'single'),
                     result=r['phase'] if n == 153 else r['ui']))
        else:
            if n == 156:
                pwm = {abs(int(r['pwm_'+r['code'][0]])) for r in rows(n, 'samples')}
                require(pwm == {110}, '156 active PWM')
            for r in rows(n):
                code = r['code'] if n==156 else r['side']+r['direction']
                data.append(dict(source=n,session=r['session'],code=code,pm=110 if n==156 else abs(int(r['pm'])),
                    cps_1_5=float(r['cps_1_5']), note='cycle' + r['cycle'] if n == 157 else 'single',
                    result='' if n == 157 else r['ui']))
    require(len(data)==36 and len({(r['session'],r['code'],r['note']) for r in data})==36, 'duplicates')
    write('observations',sorted(data,key=lambda r:(r['code'],r['pm'],int(r['session']))))


def replay():
    modes = {'baseline': Proposal(), 'base_only': Proposal(True),
             'sync_only': Proposal(False, 'bounded'), 'combined': Proposal(True, 'bounded'),
             'integrated': Proposal(True, 'integrated')}
    simulated = []
    for n in (147,148):
        path, = folder(n).glob('ground119-air-A-*.json')
        log = json.loads(path.read_text())
        meta, reports = recover(log)
        require(meta['motion']=='A' and meta['goal']==400 and meta['limit']==2100
                and meta['reason']=='ground_skew' and meta['final_zero_confirmed'], 'turn input')
        origin = meta['first_ms']
        tel = {x['encoder_t_ms']-origin:x for _,x in log['telemetry'] if x and x['encoder_valid']}
        zero = {(int(x['left_count']),int(x['right_count'])) for t,x in tel.items() if t<0}
        require(len(zero)==1,'origin')
        (l0,r0), = zero
        state = {key:(0,0) for key in modes}
        require(len(reports) == (1 if n == 147 else 20), 'report count')
        prev = reports[0][0]-100
        for ms,applied,left,right,lp,rp in reports:
            x = tel[ms]
            travel = (l0-int(x['left_count']),int(x['right_count'])-r0)
            require((left,right)==(x['left_cps'],x['right_cps']) and ms-prev==100,'alignment')
            require(all((int(x[side+'_count']) - int(tel[prev][side+'_count'])) * 10 == cps
                        for side, cps in [('left', left), ('right', right)]), 'count delta')
            gap = travel[1]-travel[0]
            trim_l, trim_r = trim(gap)
            row = dict(source=n,ms=ms,travel_L=travel[0],travel_R=travel[1],lead_R=gap,
                       cps_L=left,cps_R=right,trim_pm_L=trim_l / 10,trim_pm_R=trim_r / 10,recorded_L=lp,recorded_R=rp)
            for key,mode in modes.items():
                out,state[key] = update('A',state[key],travel,(left,right),ms-prev,mode)
                row[key+'_L'],row[key+'_R'] = out
                if key=='baseline':
                    require(out==(lp,rp), 'existing controller differs')
            require(state['base_only'] == state['combined'] and state['baseline'] == state['sync_only'],
                    'extra integration of lead')
            require(abs(row['combined_R']-row['base_only_R']) <= 4 and row['combined_L']==row['base_only_L'],
                    'unexpected trim on archived right-leading samples')
            simulated.append(row)
            prev=ms
    require(len(simulated)==21, 'replay coverage')
    write('replay',simulated)


if __name__=='__main__':
    history()
    startup()
    sustained()
    replay()
