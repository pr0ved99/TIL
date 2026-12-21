"""Reconcile saved carpet D starts. No device or video access."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import recover, require


def audit(path, session, reason, sides):
    log = json.loads(path.read_bytes())
    m, reports = recover(log)
    end = log['states'][-1][1]
    require((m['ui'], m['boot'], m['session'], m['selection'], m['surface'], m['motion'],
             m['goal_L'], m['goal_R'], m['seconds'], m['limit'], m['launch']) ==
            (159, 2535932130, session, 1, 'carpet', 'D', 400, -400, 5, 2100, [90, -90]), 'profile')
    require(m['terminal'] == 'ABORTED' and m['final_zero_confirmed'] and log['result']['verified']
            and (m['reason'], m['sides']) == (reason, sides) and end['index'] == 1
            and len(reports) == end['updates'] == 0, 'stop or PI history')

    samples = {}
    for _, x in log['telemetry']:
        require(x['encoder_valid'] and x['stm_connected'] and not x['stm_stale']
                and x['boot_id'] == m['boot'] and x['drop'] == 0, 'telemetry')
        t = x['encoder_t_ms']
        row = (int(x['left_count']), int(x['right_count']), x['left_pwm'], x['right_pwm'],
               x['left_cps'], x['right_cps'], x['err'])
        require(samples.setdefault(t, row) == row, 'conflicting duplicate')
    powered = [t for t, x in sorted(samples.items()) if any(x[2:4])]
    require(powered, 'no powered samples')
    on = powered[0]
    off = min(t for t, x in samples.items() if t > on and not any(x[2:4]))
    (l0, r0), = {x[:2] for t, x in samples.items() if t < on}
    rows = []
    for t, (l, r, lp, rp, lc, rc, err) in sorted(samples.items()):
        require((lp, rp) == ((90, -90) if on <= t < off else (0, 0)), 'PWM or restart')
        # D moves right backwards. Show travel in the intended direction as positive.
        left, right = l - l0, r0 - r
        rows.append(dict(session=session, encoder_ms=t, raw_L=l, raw_R=r, left=left,
                         right=right, gap=left-right, pwm_L=lp, pwm_R=rp, cps_L=lc, cps_R=rc, err=err))
    # A zero speed report can precede a later nonzero speed as the counts settle.
    last = rows[-1]
    settled = [x for x in rows if x['encoder_ms'] >= off and
               (x['cps_L'] or x['cps_R'] or (x['left'], x['right']) != (last['left'], last['right']))]
    stable_after = settled[-1]['encoder_ms'] if settled else off - 1
    tail = [x for x in rows if x['encoder_ms'] > stable_after]
    require(len(tail) >= 2, 'insufficient final rest evidence')
    active = [x for x in rows if x['pwm_L']]
    summary = dict(session=session, reason=reason, sides=sides, reports=len(reports),
                   packets=len(log['telemetry']), unique=len(rows), powered_samples=len(active),
                   peak_L=max(x['left'] for x in active), peak_R=max(x['right'] for x in active),
                   max_abs_gap=max(abs(x['gap']) for x in rows), final_L=last['left'],
                   final_R=last['right'], first_pwm_zero_ms=off, stable_zero_ms=tail[0]['encoder_ms'],
                   file=path.name)
    return summary, rows


def main():
    summaries, timeline = [], []
    for session, reason, sides in [(1, 'invalid_abort', 0), (2, 'no_start', 3)]:
        path, = HERE.glob(f'ground119-*-2535932130-{session}-1.json')
        summary, rows = audit(path, session, reason, sides)
        summaries.append(summary)
        timeline.extend(rows)
    for name, rows in [('summary.csv', summaries), ('timeline.csv', timeline)]:
        with (HERE / name).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    main()
