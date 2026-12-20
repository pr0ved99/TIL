"""Verify six ground records offline, retaining the interrupted run separately. No board connection."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from forward_pair import ForwardPI
from ground119 import FIELDS, metrics, recover, require

GOAL, BOOT = 400, 1684723744


def read_run(surface, session):
    goal = GOAL
    name = f'ground119-{surface}-400cps-5s-2100ct-{BOOT}-{session}-1.json'
    log = json.loads((HERE/name).read_text())
    meta, rows = recover(log)
    require((meta['boot'],meta['ui'],meta['session'],meta['surface'],meta['goal'],
             meta['seconds'],meta['limit'],meta['selection']) ==
            (BOOT,133,session,surface,goal,5,2100,1), name)
    require(meta['final_zero_confirmed'] and len(rows) == 47 and
            log['states'][-1][1]['index'] == 2 and
            all(b[0]-a[0] == 100 for a,b in zip(rows,rows[1:])), f'coverage {name}')
    require((meta['terminal'],meta['reason']) ==
            (('ABORTED','released') if session==3 else ('PASS',None)), f'classification {name}')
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
                result=meta['terminal'], reason=meta['reason'], title=log['result']['title'],
                first_ms=meta['first_ms'], last_correction_ms=rows[-1][1],
                delta_counts=[int(tel[-1][k])-int(tel[0][k]) for k in ('left_count','right_count')],
                pairs_checked=len(rows), telemetry_packets=len(tel),
                initial_counts=[int(tel[0][key]) for key in ('left_count', 'right_count')],
                final_counts=[int(tel[-1][key]) for key in ('left_count', 'right_count')],
                zero_pwm_ms=tail[0]['stm_t_ms']-meta['first_ms'],
                zero_cps_ms=zero['stm_t_ms']-meta['first_ms'],
                peak_permille=[max(r[i] for r in rows) for i in (4, 5)], **metrics(rows, goal))
    if session == 3:
        # Relative times here refer to Chrome receipt, not the STM32 clock.
        states = log['states']
        pwm = next(t for t,x in states if x['index']==2 and x['left']==x['right']==0)
        stopped = next(t for t,x in states if t>=pwm and x['lc']==x['rc']==0)
        stopping = next(t for t,x in states if x['phase']=='STOPPING')
        released = next(t for t,x in states if x['reason']=='released')
        require(pwm <= stopped < stopping < released <= states[-1][0], 'stop ordering')
        info['browser_ms'] = dict(zero_pwm=pwm, zero_cps=stopped, stopping=stopping,
                                  released=released, aborted=states[-1][0])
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
    for surface, start in [('marble',1), ('carpet',4)]:
        group = [read_run(surface, n) for n in range(start,start+3)]
        passed = [r for r in group if r[0]['result']=='PASS']
        summary[surface] = dict(pass_count=len(passed), pass_only=aggregate(passed,GOAL),
                                all_recorded=aggregate(group,GOAL))
        for info, rows in group:
            runs.append(info)
            corrections.extend((surface, info['session'], info['result'], i, *r)
                               for i,r in enumerate(rows,1))
    (HERE/'summary.json').write_text(json.dumps(dict(summary=summary,runs=runs),
                                               ensure_ascii=False,indent=2)+'\n')
    with (HERE/'corrections.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('surface','session','result','n',*FIELDS))
        writer.writerows(corrections)


if __name__ == '__main__':
    main()
