"""Read-only ground119 inputs. Compare refactored firmware with completed 134/135 records."""
import csv
import json
from pathlib import Path
import runpy
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT/'05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import FIELDS, metrics, recover, require

PRIOR = HERE.with_name('2026-12-20_sensor_link_136')
# Run the same integer controller and counting rules as the original analysis.
check = runpy.run_path(str(PRIOR/'check.py'))
SAVED = {'air': (1430625582, (2, 4, 5)), 'marble': (2410002501, (1, 2, 3)),
         'carpet': (2410002501, (4, 5, 6))}


def aggregate(records):
    stats = check['summarize'](records)
    per_side = [check['summarize']([row for row in records if row['side'] == side])
                for side in 'LR']
    values = [row['next_cps'] for row in records if row['next_cps'] is not None]
    stats.update(runs=len(records)//94, mean_cps=[v['mean_next_cps'] for v in per_side],
                 mean_abs_gap_cps=round(mean(abs(l-r) for l, r in zip(values[::2], values[1::2])), 3),
                 mae_cps=round(mean(abs(speed-400) for speed in values), 3),
                 i_max_lr=[v['at_i_max'] for v in per_side],
                 pwm_max_lr=[v['at_pwm_max'] for v in per_side])
    return stats


def read(path, surface, boot, session):
    data = json.loads(path.read_text())
    meta, rows = recover(data)
    require((meta['surface'], meta['boot'], meta['session'], meta['selection'],
             meta['ui'], meta['goal'], meta['seconds'], meta['limit']) ==
            (surface, boot, session, 1, 133, 400, 5, 2100), path.name)
    require(meta['terminal'] == 'PASS' and meta['final_zero_confirmed'] and
            data['states'][-1][1]['index'] == 2 and len(rows) == 47, path.name)
    points = list(check['replay'](path))
    require(len(points) == 94, 'incomplete replay')
    tel = [t for _, t in data['telemetry']]
    require(all(t['startup_state'] == 'READY' and t['stm_connected'] and not t['stm_stale']
                and t['encoder_valid'] and t['err'] == t['drop'] == 0 for t in tel), path.name)
    active = [i for i, t in enumerate(tel) if t['left_pwm'] or t['right_pwm']]
    require(active and active == list(range(active[0], active[-1]+1)), 'PWM discontinuity')
    first = tel[active[0]]
    require(first['left_pwm'] == first['right_pwm'] == 90, 'start PWM')
    require(all(t['state'] == 'ARMED' and t['encoder_arm_valid'] and
                t['encoder_arm_seq'] == meta['arm'] and 0 < t['left_pwm'] <= 100 and
                0 < t['right_pwm'] <= 100 for t in tel[active[0]:active[-1]+1]), 'drive')
    tail = tel[active[-1]+1:]
    require(tail and tail[-1]['state'] == 'DISARMED' and tail[-1]['reason'] == 'DISARM'
            and tail[-1]['left_cps'] == tail[-1]['right_cps'] == 0, 'end state')
    zero = next(t for t in tail if t['left_cps'] == t['right_cps'] == 0)
    counts = [[int(t[k]) for k in ('left_count','right_count')] for t in (tel[0], tel[-1])]
    delta = [b-a for a, b in zip(*counts)]
    info = dict(file=path.name, surface=surface, boot=boot, session=session, arm=meta['arm'],
                result=meta['terminal'], reports=len(rows), telemetry_packets=len(tel),
                initial_counts=counts[0], final_counts=counts[1], delta_counts=delta,
                first_pwm_zero_report_ms=tail[0]['stm_t_ms']-meta['first_ms'],
                first_cps_zero_report_ms=zero['stm_t_ms']-meta['first_ms'],
                i_max=sum(p['at_i_max'] for p in points), **metrics(rows, 400))
    return info, rows, points


def main():
    before = json.loads((PRIOR/'summary.json').read_text())
    runs, summary, output = [], {}, []
    for surface, (boot, sessions) in SAVED.items():
        folder = HERE.with_name('2026-12-20_sensor_link_' + ('134' if surface=='air' else '135'))
        # replay() excludes the older released marble attempt, including its 47 rows.
        old = [x for p in sorted(folder.glob(f'ground119-{surface}-*.json')) for x in check['replay'](p)]
        require(check['summarize'](old) == before[surface], 'old summary drift')
        current = []
        for session in sessions:
            name = f'ground119-{surface}-400cps-5s-2100ct-{boot}-{session}-1.json'
            info, rows, points = read(HERE/name, surface, boot, session)
            current.extend(points)
            runs.append(info)
            for i, row in enumerate(rows):
                output.append((surface, session, i+1, *row,
                               points[2*i]['integral_pm'], points[2*i+1]['integral_pm']))
        summary[surface] = dict(before=aggregate(old), after=aggregate(current))
    require({p.name for p in HERE.glob('ground119-*.json')} == {x['file'] for x in runs},
            'unexpected recordings')
    require(len(set((r['boot'],r['session'],r['arm']) for r in runs)) == 9 and
            len(output) == 423, 'duplicate or missing run')
    with (HERE/'corrections.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('surface','session','n',*FIELDS,'derived_I_L_pm','derived_I_R_pm'))
        writer.writerows(output)
    (HERE/'summary.json').write_text(json.dumps(dict(summary=summary, runs=runs), indent=2)+'\n')
    print('9 saved PASS, 423 PWM pairs match, final PWM and CPS zero in all files')


if __name__ == '__main__':
    main()
