"""Rebuild SENSOR-LINK 123 from desktop JSON files and read-only status snapshots."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from forward_pair import ForwardPI
from ground119 import FIELDS, metrics, recover, require

BOOT = 1374446214


def counts(t):
    return int(t['left_count']), int(t['right_count'])


def delta(end, start):
    return [y-x for x, y in zip(start, end)]


def valid(t):
    return (t['boot_id'] == BOOT and t['startup_state'] == 'READY' and
            t['stm_connected'] and not t['stm_stale'] and t['encoder_valid'])


def snapshot(label):
    path = HERE / f'telemetry_{label}.jsonl'
    packets = [json.loads(s)[1] for s in path.read_text().splitlines()]
    require(len(packets) == len({x['tel_count'] for x in packets}) == 5, 'snapshot count')
    expected = ('DISARMED', 'BOOT') if label == '172407' else ('FAULT', 'ESTOP_ACTIVE')
    require(all(valid(x) and (x['state'], x['reason']) == expected and
                x['left_pwm'] == x['right_pwm'] == x['left_cps'] == x['right_cps'] == 0
                for x in packets), path.name)
    return dict(file=path.name, reason=expected[1], packets=len(packets),
                first=counts(packets[0]), last=counts(packets[-1]),
                err_drop=sorted({(x['err'], x['drop']) for x in packets}))


def run(session, dest):
    name = f'ground119-marble-{BOOT}-{session}-1.json'
    log = json.loads((HERE/name).read_text())
    meta, rows = recover(log)
    start = meta['first_ms']
    require((meta['boot'], meta['session'], meta['selection']) == (BOOT, session, 1), 'identity')
    require(meta['terminal'] == 'PASS' and meta['surface'] == 'marble' and len(rows) == 17, 'completion')
    require(all(b[0]-a[0] == 100 for a, b in zip(rows, rows[1:])), 'interval')
    pi = ForwardPI()
    for i, (ms, at, left, right, lp, rp) in enumerate(rows, 1):
        pi.receive(ms, ms, (500, 500))
        require(pi.update(ms, (left, right)) == (lp, rp), f'PI mismatch at {session}/{i}')
        dest.writerow([session, start, i, ms, at, left, right, lp, rp])
    tel = [x for _, x in log['telemetry']]
    require(all(valid(x) for x in tel), 'telemetry')
    require(len({(x['err'],x['drop']) for x in tel}) == 1, 'UART counter changed')
    active = [x for x in tel if x['left_pwm'] or x['right_pwm']]
    require(active and all(t['encoder_arm_seq'] == meta['arm'] and t['encoder_arm_valid'] and
                           0 < min(t['left_pwm'], t['right_pwm']) and max(t['left_pwm'], t['right_pwm']) <= 100
                           for t in active), 'active PWM')
    require((active[0]['left_pwm'], active[0]['right_pwm']) == (90, 90), 'start PWM')
    tail = [t for t in tel if t['stm_t_ms'] > active[-1]['stm_t_ms']]
    zeros = [t for t in tail if t['left_cps'] == t['right_cps'] == 0]
    require(zeros and tail[-1]['state'] == 'DISARMED', 'stop evidence')
    base, final = counts(tel[0]), counts(tel[-1])
    changes = [delta(counts(t), base) for t in tel]
    # The first speed sample precedes the first correction. Use the remaining 16 windows.
    halves = [[mean(row[i] for row in rows[j:j+8]) for i in (2,3)] for j in (1,9)]
    return dict(**meta, file=name, base=base, final=final, delta=delta(final, base),
                max_abs_count_gap_sampled=max(abs(l-r) for l,r in changes),
                completed_metrics=metrics(rows), halves_cps=halves, pi_pairs_checked=len(rows),
                first_sample_ms=rows[0][0], last_sample_ms=rows[-1][0],
                max_apply_delay_ms=max(r[1]-r[0] for r in rows),
                first_zero_pwm_report_ms=tail[0]['stm_t_ms']-start,
                first_zero_cps_after_pwm_ms=zeros[0]['stm_t_ms']-start,
                unique_tel=len({t['tel_count'] for t in tel}),
                err_drop=[tel[0]['err'],tel[0]['drop']])


def aggregate(runs):
    entries = [r['completed_metrics'] for r in runs]
    require(all(r['window_ms'] == 1600 for r in entries), 'comparison window')
    require(all(r['received_rows'] == 17 and r['terminal'] == 'PASS' for r in runs), 'comparison sample')
    def averages(key):
        return [round(mean(x[key][i] for x in entries), 4) for i in (0,1)]
    caps = [sum(x['cap_reports'][i] for x in entries) for i in (0,1)]
    n = sum(r['received_rows'] for r in runs)
    return dict(files=len(entries), pairs=n, mean_cps=averages('mean_cps'), mae_cps=averages('mae_cps'),
                mean_abs_gap_cps=round(mean(x['mean_abs_gap_cps'] for x in entries), 4),
                cap_reports=caps, cap_percent_both=round(100*sum(caps)/(2*n), 4))


def main():
    page = json.loads((HERE/'page_172311.json').read_text())
    require(page['matches_119_build'] and page['version']==['119'] and page['page_bytes']==25968, '119')
    snapshots = [snapshot(s) for s in ['172311', '172347', '172407', '172642']]
    with (HERE/'corrections.csv').open('w', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['session','first_ms','n',*FIELDS])
        runs = [run(session, out) for session in (4,9,11)]
    prev = snapshots[2]['last']
    for run_data in runs:
        run_data['unobserved_delta_before_file'] = delta(run_data['base'], prev)
        prev = run_data['final']
    air = json.loads((HERE.parent/'2026-12-20_sensor_link_121/summary.json').read_text())
    result = dict(boot=BOOT, snapshots=snapshots, marble=runs,
                  unsaved_attempts=dict(operator_report='failed', times='varied',
                                         exact_reason=None, count=None),
                  saved_only=dict(air121=aggregate([r for r in air if r['terminal']=='PASS']),
                                  marble123=aggregate(runs)))
    print(json.dumps(result['saved_only'], indent=2))
    (HERE/'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
