"""Compare a saved 145 pivot with optional fixed-camera coordinates, offline only."""
import argparse
import json
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import directions, metrics, recover, require

# Reuse the same clock, geometry and coordinate conventions as the earlier measurements.
prior = runpy.run_path(str(HERE.parent / '2026-12-20_sensor_link_141/measure.py'))
turn = runpy.run_path(str(HERE.parent / '2026-12-21_sensor_link_144/turn.py'))


def counts(t):
    pair = [t['left_count'], t['right_count']]
    require(all(type(v) in (int, str) and re.fullmatch(r'-?[0-9]+', str(v)) and
                -(2**63) <= int(v) < 2**63 for v in pair), 'invalid encoder count')
    return tuple(map(int, pair))


def measure(log, start=None, stop=None):
    meta, rows = recover(log)
    require(meta.get('ui') == 145 and meta['motion'] in ('A', 'D'), 'need a pivot capture')
    require(meta['terminal'] == 'PASS' and rows, 'need completed pivot with verified stop')
    ls, rs = directions(meta['motion'])
    tel = prior['read_reports'](log)
    idle = prior['idle']
    active = [i for i, t in enumerate(tel) if t['left_pwm'] or t['right_pwm']]
    require(active and active[0] > 0, 'missing starting reference')
    before, drive, after = tel[:active[0]], tel[active[0]:active[-1]+1], tel[active[-1]+1:]
    first = meta['first_ms']
    require(all(idle(t) and counts(t) == counts(before[-1]) for t in before) and
            before[-1]['stm_t_ms'] <= first <= drive[0]['stm_t_ms'], 'unstable start')
    require(all(t['encoder_arm_valid'] is True and t['encoder_arm_seq'] == meta['arm']
                for t in tel if t['state'] == 'ARMED' or t['stm_t_ms'] >= first), 'different arm')
    require(all(t['state'] == 'ARMED' and 0 < ls*t['left_pwm'] <= 100 and
                0 < rs*t['right_pwm'] <= 100 for t in drive), 'unexpected PWM or arm')
    require(len(after) >= 2 and after[-1]['state'] == 'DISARMED' and
            after[0]['stm_t_ms'] >= first + 1000*meta['seconds'] and
            all(idle(t) and counts(t) == counts(after[-1]) for t in after[-2:]), 'unstable end')
    left, right = [b-a for a,b in zip(counts(before[-1]), counts(after[-1]))]
    require(ls*left > 0 and rs*right > 0, 'wrong net rotation')
    gyro = {(t['gyro']['seq'], t['gyro']['rx_ms']) for t in drive if t.get('gyro')}
    answer = dict(meta, left_ct=left, right_ct=right, encoder_deg=turn['encoder_deg'](left, right),
                  max_report_gap_ms=max(b['stm_t_ms']-a['stm_t_ms'] for a,b in zip(tel, tel[1:])),
                  gyro_reports=len(gyro), speed=metrics(rows, meta['goal'], meta['motion']),
                  video_deg=None, encoder_minus_video_deg=None, midpoint_shift_mm=None)
    require((start is None) == (stop is None), 'need both endpoints')
    if start is not None:
        require(meta['surface'] != 'air', 'floor video only')
        answer.update(turn['compare'](left, right, start, stop))
    return answer


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('capture', type=Path)
    for arg in ('--start', '--stop'):
        cli.add_argument(arg, nargs=4, type=float, metavar=('FX','FY','RX','RY'))
    args = cli.parse_args()
    try:
        report = measure(json.loads(args.capture.read_text()), args.start, args.stop)
    except (KeyError, ValueError, TypeError, OSError) as exc:
        cli.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
