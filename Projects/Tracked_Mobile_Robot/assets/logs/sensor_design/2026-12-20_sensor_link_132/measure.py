"""Compare the two sets of saved ground runs offline. No board connection."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from forward_pair import ForwardPI
from ground119 import FIELDS, metrics, recover, require

SETS = {
    400: (HERE, 130, 2718299692, '400cps-'),
    500: (HERE.parent / '2026-12-20_sensor_link_128', 125, 2795636824, ''),
}


def read_run(goal, surface, session):
    folder, ui, boot, tag = SETS[goal]
    name = f'ground119-{surface}-{tag}{boot}-{session}-1.json'
    log = json.loads((folder / name).read_text())
    meta, rows = recover(log)
    require((log['ui'], meta['boot'], meta['session'], meta['surface'], meta.get('goal', 500))
            == (ui, boot, session, surface, goal), f'identity {name}')
    require(meta['terminal'] == 'PASS' and len(rows) == 17 and
            all(b[0]-a[0] == 100 for a, b in zip(rows, rows[1:])), f'completion {name}')
    pi = ForwardPI()
    for ms, _, left, right, lp, rp in rows:
        pi.receive(ms, ms, (goal, goal))
        require(pi.update(ms, (left, right)) == (lp, rp), f'PI mismatch {name} at {ms}')
    tel = [t for _, t in log['telemetry']]
    require(all(t['startup_state'] == 'READY' and t['stm_connected'] and not t['stm_stale']
                and t['encoder_valid'] and t['err'] == t['drop'] == 0 for t in tel), name)
    active = [t for t in tel if t['left_pwm'] or t['right_pwm']]
    require(active and active[0]['left_pwm'] == active[0]['right_pwm'] == 90 and
            all(t['encoder_arm_valid'] and t['encoder_arm_seq'] == meta['arm'] and
                0 < t['left_pwm'] <= 100 and 0 < t['right_pwm'] <= 100 for t in active), name)
    tail = [t for t in tel if t['stm_t_ms'] > active[-1]['stm_t_ms']]
    require(tail and tail[-1]['state'] == 'DISARMED' and
            tail[-1]['left_cps'] == tail[-1]['right_cps'] == 0, f'stop {name}')
    zero = next(t for t in tail if t['left_cps'] == t['right_cps'] == 0)
    info = dict(file=name, surface=surface, goal=goal, session=session, arm=meta['arm'],
                result=meta['terminal'], pairs_checked=len(rows), telemetry_packets=len(tel),
                initial_counts=[int(tel[0][key]) for key in ('left_count', 'right_count')],
                final_counts=[int(tel[-1][key]) for key in ('left_count', 'right_count')],
                zero_pwm_ms=tail[0]['stm_t_ms']-meta['first_ms'],
                zero_cps_ms=zero['stm_t_ms']-meta['first_ms'],
                peak_permille=[max(r[i] for r in rows) for i in (4, 5)], **metrics(rows, goal))
    return info, rows


def aggregate(group, goal):
    # Each retained observation covers the same 100 ms. Discard the pre-correction speed.
    speeds = [r[2:4] for _, rows in group for r in rows[1:]]
    outputs = [p for _, rows in group for r in rows for p in r[4:6]]
    mae = mean(abs(v-goal) for pair in speeds for v in pair)
    return dict(mean_cps=[round(mean(side), 4) for side in zip(*speeds)],
                mae_cps=round(mae, 4), mae_pct=round(100*mae/goal, 4),
                mean_abs_gap_cps=round(mean(abs(l-r) for l, r in speeds), 4),
                cap_hits=outputs.count(100), outputs=len(outputs), peak_permille=max(outputs))


def main():
    runs, corrections, summary = [], [], {}
    for goal in SETS:
        summary[goal] = {}
        for surface, start in [('marble', 1), ('carpet', 4)]:
            group = [read_run(goal, surface, n) for n in range(start, start+3)]
            summary[goal][surface] = aggregate(group, goal)
            for info, rows in group:
                runs.append(info)
                corrections.extend((goal, surface, info['session'], i, *r)
                                   for i, r in enumerate(rows, 1))
    (HERE/'summary.json').write_text(json.dumps(dict(summary=summary, runs=runs), indent=2)+'\n')
    with (HERE/'corrections.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('goal', 'surface', 'session', 'n', *FIELDS))
        writer.writerows(corrections)


if __name__ == '__main__':
    main()
