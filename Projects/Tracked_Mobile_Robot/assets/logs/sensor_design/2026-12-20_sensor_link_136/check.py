"""Replay the completed 400 CPS trials with the recorded feedback. No device I/O."""
import csv
import json
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from forward_pair import ForwardPI
from ground119 import recover, require


def replay(path):
    m, rows = recover(json.loads(path.read_text()))
    if m['terminal'] != 'PASS':
        return
    require((m['goal'], m['seconds'], m['limit'], m['ui'], len(rows)) ==
            (400, 5, 2100, 133, 47), path.name)
    pi = ForwardPI()
    for k, (ms, _, left, right, lp, rp) in enumerate(rows):
        require(not k or ms-rows[k-1][0] == 100, 'sample interval')
        prev = pi.integral
        pi.receive(ms, ms, (400, 400))
        require(pi.update(ms, (left, right)) == (lp, rp), 'PWM mismatch')
        for i, (cps, pwm) in enumerate(((left, lp), (right, rp))):
            # The internal I value is reconstructed, never read from a board.
            requested = prev[i] + 200 * (400-cps) * 100
            limited = requested > 10_000_000 and pi.integral[i] == 10_000_000
            yield dict(surface=m['surface'], session=m['session'], n=k+1, ms=ms,
                       side='LR'[i], cps=cps, pwm_pm=pwm, integral_pm=pi.integral[i]/1e6,
                       at_i_max=int(pi.integral[i] == 10_000_000), i_clipped=int(limited),
                       next_cps=rows[k+1][2+i] if k+1 < len(rows) else None)


def summarize(group):
    following = [x for x in group if x['next_cps'] is not None]
    return dict(side_updates=len(group), at_i_max=sum(x['at_i_max'] for x in group),
                i_clipped=sum(x['i_clipped'] for x in group),
                at_pwm_max=sum(x['pwm_pm'] == 100 for x in group),
                paired_n=len(following),
                mean_pwm_pm=round(mean(x['pwm_pm'] for x in following), 3),
                mean_next_cps=round(mean(x['next_cps'] for x in following), 3),
                at_or_above_goal=sum(x['next_cps'] >= 400 for x in following))


if __name__ == '__main__':
    records = []
    for run in (134, 135):
        folder = HERE.parent / f'2026-12-20_sensor_link_{run}'
        for path in sorted(folder.glob('ground119-*-400cps-5s-2100ct-*.json')):
            records.extend(replay(path))
    summary = {}
    for surface, n in [('air', 3), ('marble', 2), ('carpet', 3)]:
        group = [x for x in records if x['surface'] == surface]
        require(len(group) == n*47*2, 'incomplete group')
        summary[surface] = summarize(group)
    with (HERE/'feedback.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    (HERE/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
