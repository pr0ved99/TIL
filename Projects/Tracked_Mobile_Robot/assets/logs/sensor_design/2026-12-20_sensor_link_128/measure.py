"""Rebuild SENSOR-LINK 128 from desktop JSON files and read-only status snapshots."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from forward_pair import ForwardPI
from ground119 import FIELDS, metrics, recover, require

BOOT = 2795636824


def counts(t):
    return int(t['left_count']), int(t['right_count'])


def delta(end, start):
    return [y-x for x, y in zip(start, end)]


def valid(t):
    return (t['boot_id'] == BOOT and t['startup_state'] == 'READY' and
            t['stm_connected'] and not t['stm_stale'] and t['encoder_valid'])


def run(session, surface, dest):
    name = f'ground119-{surface}-{BOOT}-{session}-1.json'
    log = json.loads((HERE/name).read_text())
    meta, rows = recover(log)
    require(log['ui'] == 125 and log['version'] == 119, 'screen and file format')
    last = log['states'][-1][1]
    require(last['phase'] == 'PASS' and last['index'] == 2 and last['goal'] == 500 and
            last['ctl'] == 'PI_GROUND' and last['updates'] == 17 and
            last['left'] == last['right'] == last['lc'] == last['rc'] == 0, 'last state')
    require([last['capL'], last['capR']] == list(metrics(rows)['cap_reports']), 'cap counts')
    start = meta['first_ms']
    require((meta['boot'], meta['session'], meta['selection']) == (BOOT, session, 1), 'identity')
    require(meta['terminal'] == 'PASS' and meta['surface'] == surface and len(rows) == 17, 'completion')
    require(all(b[0]-a[0] == 100 for a, b in zip(rows, rows[1:])), 'interval')
    pi = ForwardPI()
    for i, (ms, at, left, right, lp, rp) in enumerate(rows, 1):
        pi.receive(ms, ms, (500, 500))
        require(pi.update(ms, (left, right)) == (lp, rp), f'PI mismatch at {session}/{i}')
        dest.writerow([surface, session, start, i, ms, at, left, right, lp, rp])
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
    require(zeros and tail[-1]['state'] == 'DISARMED' and
            tail[-1]['left_cps'] == tail[-1]['right_cps'] == 0, 'stop evidence')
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


def records(name):
    return [json.loads(s) for s in (HERE/name).read_text().splitlines()]


def monitor():
    page = json.loads((HERE/'page_191232.json').read_text())
    build = json.loads((HERE.parent/'2026-12-20_sensor_link_125/build.json').read_text())
    require(page['version'] == ['125'] and page['page_bytes'] == build['page_bytes'] and
            page['page_sha256'] == build['page_sha256'], 'installed page')
    usb = records('usb.jsonl')
    require(usb and all(not t['stm32'] and not t['esp32'] for t in usb), 'USB observation')
    before = [r for path in sorted(HERE.glob('telemetry_*.jsonl')) for r in records(path.name)]
    samples = before + records('transition.jsonl') + records('switch.jsonl')
    require(all(valid(t) and t['err'] == t['drop'] == 0 for _, t in samples), 'status')
    require(all(a[0] < b[0] and a[1]['stm_t_ms'] < b[1]['stm_t_ms']
                for a, b in zip(samples, samples[1:])), 'clock continuity')

    def stopped(t):
        return t['left_pwm'] == t['right_pwm'] == t['left_cps'] == t['right_cps'] == 0

    require(len(before) == 40 and all(stopped(t) and t['state'] == 'DISARMED' and
            t['reason'] == 'BOOT' for _, t in before), 'initial state')
    arms = [(at, t) for (_, prev), (at, t) in zip(samples, samples[1:])
            if prev['state'] != 'ARMED' and t['state'] == 'ARMED']
    lock = [sample for sample in samples if sample[1]['reason'] == 'ESTOP_ACTIVE']
    require(len(arms) == 6 and len(lock) == 10 and lock == samples[-10:] and
            all(stopped(t) for _, t in lock), 'arm and final lock')
    return dict(page=page, usb=usb, status_samples=len(samples), initial_samples=len(before),
                pre_drive_estop_observed=False, first_armed_kst=[at for at, _ in arms],
                final_estop_samples=len(lock), first_estop_kst=lock[0][0],
                last_status_kst=lock[-1][0], final_counts=counts(lock[-1][1]),
                s1_off_confirmed=None), samples


def main():
    status, samples = monitor()
    with (HERE/'corrections.csv').open('w', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['surface','session','first_ms','n',*FIELDS])
        runs = [run(i, 'marble' if i <= 3 else 'carpet', out) for i in range(1, 7)]
    previous = counts(samples[0][1])
    for r in runs:
        require(delta(r['base'], previous) == [0, 0], 'counts between files')
        active = [t for _, t in samples if t['encoder_arm_seq'] == r['arm'] and
                  t['left_pwm'] > 0 and t['right_pwm'] > 0]
        require(active and all(r['first_ms'] <= t['stm_t_ms'] <= r['first_ms']+2100
                               for t in active), 'status and file alignment')
        r['active_status_samples'] = len(active)
        previous = r['final']
    require(tuple(previous) == status['final_counts'], 'last counts')
    groups = {s: aggregate([r for r in runs if r['surface'] == s]) for s in ('marble','carpet')}
    result = dict(boot=BOOT, monitor=status, runs=runs, saved_only=groups)
    print(json.dumps(groups))
    (HERE/'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
