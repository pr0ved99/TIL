"""Rebuild the 127 air trial summary from the browser and USB files, offline."""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from forward_pair import ForwardPI
from ground119 import FIELDS, metrics, recover, require


def encoders():
    points = []
    for line in (HERE / 'stm_usb.txt').read_text().splitlines():
        m = re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)', line)
        if m:
            n, ms, tim3, tim5 = map(int, m.groups()[1:])
            points.append((n, ms, 32768 - tim3, tim5 - 2147483648, m[1]))
    return points


def segment(points, start, end):
    series = [row for row in points if start <= row[1] <= end]
    require(series and series[0][1] <= start+102 and series[-1][1] >= end-102, 'USB endpoints')
    change = []
    for a, b in zip(series, series[1:]):
        require(b[0] == a[0]+1 and 99 <= b[1]-a[1] <= 103, 'gap in USB segment')
        if b[2:4] != a[2:4]:
            change.append(b)
    base, final = series[0][2:4], series[-1][2:4]
    require(change and series[1][2:4] == base and series[-2][2:4] == final, 'check segment limits')
    return dict(first_change=change[0][-1], last_change=change[-1][-1],
                first_seq=series[0][0], last_seq=series[-1][0], base=base, final=final,
                delta=[y-x for x, y in zip(base, final)],
                max_abs_count_gap=max(abs((x[2]-base[0])-(x[3]-base[1])) for x in series))


def counts(t):
    return int(t['left_count']), int(t['right_count'])


def run(session, usb, dest):
    name = f'ground119-air-554300389-{session}-1.json'
    log = json.loads((HERE / name).read_text())
    require(log['ui'] == 125 and log['result']['verified'], 'operator screen')
    meta, rows = recover(log)
    start = meta['first_ms']
    require((meta['boot'], meta['session'], meta['selection']) == (554300389, session, 1), 'identity')
    require(meta['terminal'] == 'PASS' and meta['surface'] == 'air' and len(rows) == 17, 'completion')
    require(all(r[0] == r[1] for r in rows), 'sample/apply timestamps')
    require(all(b[0] - a[0] == 100 for a, b in zip(rows, rows[1:])), 'unexpected measurement interval')
    pi = ForwardPI()
    for i, (ms, at, left, right, lp, rp) in enumerate(rows, 1):
        pi.receive(ms, ms, (500, 500))
        require(pi.update(ms, (left, right)) == (lp, rp), f'PI mismatch at row {i}')
        dest.writerow([session, start, i, ms, at, left, right, lp, rp])

    tel = [x for _, x in log['telemetry']]
    require(all(t['drop'] == t['err'] == 0 and t['startup_state'] == 'READY' for t in tel), 'UART')
    require(all(t['encoder_valid'] and not t['stm_stale'] and t['stm_connected'] for t in tel), 'telemetry')
    require((counts(tel[0]), counts(tel[-1])) == (usb['base'], usb['final']), 'USB cross-check')
    active = [t for t in tel if t['left_pwm'] or t['right_pwm']]
    require(active and all(t['encoder_arm_seq'] == meta['arm'] and t['encoder_arm_valid'] and
                           0 < min(t['left_pwm'], t['right_pwm']) and max(t['left_pwm'], t['right_pwm']) <= 100
                           for t in active), 'active PWM')
    require((active[0]['left_pwm'], active[0]['right_pwm']) == (90, 90), 'start PWM')
    tail = [t for t in tel if t['stm_t_ms'] > active[-1]['stm_t_ms']]
    stopped = [t for t in tail if t['left_cps'] == t['right_cps'] == 0]
    require(stopped and tail[-1]['state'] == 'DISARMED', 'stop evidence')
    require(all(t['left_cps'] == t['right_cps'] == 0 for t in tail
                if t['stm_t_ms'] >= stopped[0]['stm_t_ms']), 'nonzero after stop')
    require(0 <= active[-1]['stm_t_ms'] - start < 2000 <= tail[0]['stm_t_ms'] - start, 'PWM reports')
    first_disarmed = next(t for t in tail if t['state'] == 'DISARMED')
    return dict(**meta, ui=log['ui'], usb=usb,
                last_nonzero_pwm_report_ms=active[-1]['stm_t_ms']-start,
                first_disarmed_report_ms=first_disarmed['stm_t_ms']-start, completed_metrics=metrics(rows), pi_pairs_checked=len(rows),
                first_sample_ms=rows[0][0], last_sample_ms=rows[-1][0],
                max_apply_delay_ms=max(r[1]-r[0] for r in rows),
                first_zero_pwm_report_ms=tail[0]['stm_t_ms']-start,
                first_zero_cps_after_pwm_ms=stopped[0]['stm_t_ms']-start,
                unique_tel=len({t['tel_count'] for t in tel}),
                uart_drop_err=sorted({(t['drop'], t['err']) for t in tel}))


def main():
    points = [r for r in encoders() if '19:01:52' <= r[-1][11:19] <= '19:02:39']
    require(len(points) == 480 and all(b[0] == a[0]+1 and 99 <= b[1]-a[1] <= 103
            for a, b in zip(points, points[1:])), 'USB sequence')
    # Separate windows on the STM32 clock. The first has no operator-tab file.
    ranges = [(165500, 169300), (177800, 181200), (191400, 194800), (205300, 208700)]
    usb = [segment(points, *pair) for pair in ranges]
    require(all(a['final'] == b['base'] for a, b in zip(usb, usb[1:])), 'inter-run counts')
    require(all(any(lo <= b[1] <= hi for lo, hi in ranges)
                for a, b in zip(points, points[1:]) if a[2:4] != b[2:4]), 'outside windows')
    result = [dict(terminal=None, operator_report='completed', reason=None, usb=usb[0])]
    with (HERE / 'corrections.csv').open('w', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['session', 'first_ms', 'n', *FIELDS])
        for session in (2, 3, 4):
            result.append(run(session, usb[session-1], out))
    states = {
        '190021': ['DISARMED']*5,
        '190205': ['DISARMED']*4 + ['ARMED'],
        '190300': ['DISARMED']*5,
        '190311': ['FAULT']*5,
    }
    for tag, expected in states.items():
        path = HERE / f'telemetry_{tag}.jsonl'
        reports = [json.loads(line)[1] for line in path.read_text().splitlines()]
        require(len(reports) == len({t['tel_count'] for t in reports}) == 5, 'status count')
        require(all(t['boot_id'] == 554300389 and t['startup_state'] == 'READY'
                    and t['stm_connected'] and not t['stm_stale'] and t['encoder_valid']
                    and t['left_pwm'] == t['right_pwm'] == t['left_cps'] == t['right_cps'] == 0
                    for t in reports), 'status')
        require([t['state'] for t in reports] == expected, 'status states')
        require(all(t['drop'] == t['err'] == 0 for t in reports), 'drop/err')
        if tag == '190205':
            require(reports[-1]['encoder_arm_seq'] == result[1]['arm'], 'second ARM')
        if tag == '190311':
            require(all(t['reason'] == 'ESTOP_ACTIVE' for t in reports), 'ESTOP')
    (HERE / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
