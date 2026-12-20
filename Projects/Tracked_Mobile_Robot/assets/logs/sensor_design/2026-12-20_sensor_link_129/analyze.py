"""SENSOR-LINK 129. Reconstruct the final rounding and clamp for the recorded 500 CPS runs."""
import csv
import json
import sys
from math import floor
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from forward_pair import ForwardPI
from ground119 import recover, require

GOAL, CAP = 500, 100


def save_csv(name, rows):
    with (HERE/name).open('w', newline='') as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def trial(path):
    log = json.loads(path.read_text())
    meta, rows = recover(log)
    require(log['ui'] == 125 and meta['terminal'] == 'PASS' and len(rows) == 17, path.name)
    require(all(at == ms for ms, at, *_ in rows), 'delayed application')
    require(all(b[0]-a[0] == 100 for a, b in zip(rows, rows[1:])), 'irregular interval')
    # For these windows, integer hundredths of a permille represent every term exactly.
    # 90 + 0.1*error + I, I increment = 0.2*error*0.100. See finish_targets().
    integral = [0, 0]
    ref = ForwardPI()
    for n, (ms, _, left, right, lp, rp) in enumerate(rows):
        ref.receive(ms, ms, (GOAL, GOAL))
        require(ref.update(ms, (left, right)) == (lp, rp), 'reference PWM')
        for i, (v, pm) in enumerate(((left, lp), (right, rp))):
            error = GOAL-v
            p = 9000 + 10*error
            candidate = min(1000, max(-1000, integral[i] + 2*error))
            require(p >= 50 and p+candidate >= 50, 'unexpected low output')
            freeze = error > 0 and p + candidate >= CAP*100
            if not freeze:
                integral[i] = candidate
            raw = p + integral[i]
            rounded = (raw+50)//100
            require(integral[i]*10000 == ref.integral[i], 'integral')
            require(pm == min(CAP, rounded), 'applied PWM')
            # At t, v describes the preceding window. The new output first affects t+100.
            after = rows[n+1][2+i] if n+1 < len(rows) else None
            yield dict(surface=meta['surface'], session=meta['session'], track='LR'[i],
                       step=n+1, ms=ms, before_cps=v, error_cps=error, p_pm=(p-9000)/100,
                       i_frozen=int(freeze), i_pm=integral[i]/100, raw_pm=raw/100,
                       rounded_pm=rounded, applied_pm=pm, clipped=int(rounded > CAP),
                       next_cps=after)


def stats(items):
    def follow(rows):
        pairs = [r for r in rows if r['next_cps'] is not None]
        speeds = [r['next_cps'] for r in pairs]
        return dict(count=len(rows), with_next=len(pairs),
                    before_cps=round(mean(r['before_cps'] for r in pairs), 2) if pairs else None,
                    after_cps=round(mean(speeds), 2) if speeds else None,
                    below_goal=sum(v < GOAL for v in speeds))
    return dict(outputs=len(items), frozen=sum(r['i_frozen'] for r in items),
                peak_rounded_pm=max(r['rounded_pm'] for r in items),
                at_cap=follow([r for r in items if r['applied_pm'] == CAP]),
                clipped=follow([r for r in items if r['clipped']]),
                last_eight_clipped=sum(r['clipped'] for r in items if r['step'] > 9))


def path_check():
    """Scale both raw targets together. No new actuator or speed predictions."""
    with (HERE.parent/'2026-12-20_sensor_link_112/commands.csv').open() as f:
        cmds = list(csv.DictReader(f))
    require([int(c['number']) for c in cmds] == list(range(1, 173)), 'arrival inputs')
    for top in (500, 475, 450, 425, 400):
        slow, outside = [], []
        for c in cmds:
            pair = float(c['raw_L']), float(c['raw_R'])
            require(min(pair) > 0 and c['case'] == 'arrive', 'forward segment')
            scale = min(1, top/max(pair))
            goals = tuple(floor(v*scale+0.5) for v in pair)
            if top == 500:
                require(goals == (int(c['goal_L']), int(c['goal_R'])), 'recorded target')
            slow.append(min(goals))
            if min(goals) < 230:
                outside.append(c['number'])
        yield dict(peak_cps=top, min_goal_cps=min(slow), count_under_230=len(outside),
                   command_numbers=' '.join(outside))


def main():
    rows = []
    for num in (127, 128):
        for path in sorted((HERE.parent/f'2026-12-20_sensor_link_{num}').glob('ground119-*.json')):
            rows.extend(trial(path))
    rows.sort(key=lambda r: (r['surface'] != 'air', r['session'], r['step'], r['track']))
    result = {}
    for surface, sessions in [('air', [2, 3, 4]), ('marble', [1, 2, 3]), ('carpet', [4, 5, 6])]:
        items = [r for r in rows if r['surface'] == surface]
        require(len(items) == 102 and sorted({r['session'] for r in items}) == sessions, surface)
        result[surface] = stats(items)
        result[surface]['runs'] = {s: stats([r for r in items if r['session'] == s]) for s in sessions}
        print(surface, {k:v for k,v in result[surface].items() if k != 'runs'})
    save_csv('outputs.csv', rows)
    save_csv('room02.csv', list(path_check()))
    (HERE/'summary.json').write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
