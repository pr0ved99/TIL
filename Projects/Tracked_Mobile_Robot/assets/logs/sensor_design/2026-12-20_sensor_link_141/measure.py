"""Compare saved forward ground runs with independent floor marks, offline."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import recover, require, uint

MODEL = HERE.parents[1] / 'wifi_link/2026-10-20_track_geometry_14t_revision/geometry_model.json'
MM_PER_COUNT = json.loads(MODEL.read_text())['arithmetic']['nominal_mm_per_count']


def counts(t):
    return int(t['left_count']), int(t['right_count'])


def idle(t):
    return all(t[k] == 0 for k in ('left_pwm', 'right_pwm', 'left_cps', 'right_cps'))


def read_reports(log):
    # Browser arrivals can repeat the same STM report. Use only STM time here.
    reports = []
    fields = ('state', 'encoder_t_ms', 'encoder_arm_valid', 'encoder_arm_seq', 'left_count', 'right_count',
              'left_pwm', 'right_pwm', 'left_cps', 'right_cps')
    for _, t in log['telemetry']:
        require(t['startup_state'] == 'READY' and t['stm_connected'] is True and
                t['stm_stale'] is False and t['encoder_valid'] is True and
                t['drop'] == t['err'] == 0, 'unusable telemetry')
        require(uint(t['stm_t_ms']) and uint(t['encoder_t_ms']) and
                t['encoder_t_ms'] <= t['stm_t_ms'], 'invalid clock')
        if reports:
            prev = reports[-1]
            dt = t['stm_t_ms'] - prev['stm_t_ms']
            if dt == 0:
                require(all(prev[k] == t[k] for k in fields), 'conflicting duplicate')
                continue
            require(dt > 0 and t['encoder_t_ms'] > prev['encoder_t_ms'], 'clock reset')
        reports.append(t)
    return reports


def measure(log, marks=None):
    meta, _ = recover(log)
    require(meta.get('ui') == 133 and meta['surface'] in ('marble', 'carpet'), 'ground only')
    require(meta['terminal'] in ('PASS', 'ABORTED') and meta['arm'] is not None,
            'need a verified trial with PI reports')
    first = meta['first_ms']
    tel = read_reports(log)
    active = [i for i, t in enumerate(tel) if t['left_pwm'] or t['right_pwm']]
    require(active and active[0] > 0, 'missing starting reference')
    before, drive, after = tel[:active[0]], tel[active[0]:active[-1]+1], tel[active[-1]+1:]
    require(all(idle(t) and counts(t) == counts(before[-1]) for t in before)
            and before[-1]['stm_t_ms'] <= first <= drive[0]['stm_t_ms'], 'unstable starting reference')
    # A previous arm ID may persist while disarmed before the new run.
    require(all(t['encoder_arm_valid'] is True and t['encoder_arm_seq'] == meta['arm']
                for t in tel if t['state'] == 'ARMED' or t['stm_t_ms'] >= first), 'different drive')
    require(all(t['state'] == 'ARMED' and
                0 < t['left_pwm'] <= 100 and 0 < t['right_pwm'] <= 100
                for t in drive), 'unexpected PWM or arm')
    require(len(after) >= 2 and after[-1]['state'] == 'DISARMED' and
            all(idle(t) and counts(t) == counts(after[-1]) for t in after[-2:]), 'missing stable end')
    dc = [b-a for a,b in zip(counts(before[-1]), counts(after[-1]))]
    nominal = MM_PER_COUNT * sum(dc) / 2
    end = first + 1000*meta['seconds']
    result = dict(surface=meta['surface'], boot=meta['boot'], session=meta['session'],
                  selection=meta['selection'], arm=meta['arm'], goal_cps=meta['goal'],
                  seconds=meta['seconds'], limit_ct=meta['limit'], result=meta['terminal'],
                  reason=meta['reason'], left_ct=dc[0], right_ct=dc[1],
                  track_mean_mm=round(nominal, 3),
                  max_report_gap_ms=max(b['stm_t_ms']-a['stm_t_ms'] for a,b in zip(tel,tel[1:])),
                  last_on_report_rel_end_ms=drive[-1]['stm_t_ms']-end,
                  first_off_report_rel_end_ms=after[0]['stm_t_ms']-end,
                  first_idle_report_rel_end_ms=next(t['stm_t_ms'] for t in after if idle(t))-end,
                  forward_mm=None, lateral_mm=None, front_minus_rear_lateral_mm=None,
                  forward_minus_track_mm=None, stop_distance_mm=None)
    if marks is not None:
        require(len(marks) == 4 and all(math.isfinite(v) for v in marks), 'need four finite marks')
        fx, fy, rx, ry = marks
        forward = (fx+rx)/2
        result.update(front_x_mm=fx, front_y_mm=fy, rear_x_mm=rx, rear_y_mm=ry,
                      forward_mm=forward, lateral_mm=(fy+ry)/2,
                      front_minus_rear_lateral_mm=fy-ry, forward_minus_track_mm=round(forward-nominal, 3))
    return result


def fixed_view(log, span_mm, start, end):
    """Same two points, same fixed near-vertical view. Pixels right/down, robot forward/left."""
    require(span_mm > 0 and all(math.isfinite(v) for v in (span_mm, *start, *end)),
            'invalid reference or coordinates')
    fx, fy, rx, ry = start
    ex, ey, bx, by = end
    dx, dy = fx-rx, fy-ry
    u, v = ex-bx, ey-by
    px, final_px = math.hypot(dx, dy), math.hypot(u, v)
    require(px > 0 and final_px > 0, 'coincident marks')
    scale = span_mm / px

    def project(x, y):
        return (x*dx + y*dy)*scale/px, (x*dy - y*dx)*scale/px

    marks = (*project(ex-fx, ey-fy), *project(bx-rx, by-ry))
    result = measure(log, marks)
    # Retain scale drift as a quality check. Rescaling the endpoint could hide perspective error.
    result.update(span_mm=span_mm, start_px=start, end_px=end, mm_per_pixel=scale,
                  span_change_pct=100*(final_px/px-1),
                  heading_change_deg=math.degrees(math.atan2(u*dy-v*dx, u*dx+v*dy)))
    return result


def archive():
    """Read the three historical sets separately. Keep the interrupted run labelled."""
    for batch in (135, 137, 140):
        folder = HERE.parent / f'2026-12-20_sensor_link_{batch}'
        for path in sorted(folder.glob('ground119-*.json')):
            log = json.loads(path.read_text())
            if log['surface'] != 'air':
                row = measure(log)
                require((row['goal_cps'], row['seconds'], row['limit_ct']) == (400, 5, 2100),
                        'archive settings changed')
                yield dict(batch=batch, source=path.name, **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', nargs='?', type=Path, help='one saved ground file (default: archive CSV)')
    parser.add_argument('--marks', type=float, nargs=4, metavar=('FX', 'FY', 'RX', 'RY'),
                        help='front and rear shifts in mm from their own starts, forward and left positive')
    parser.add_argument('--span-mm', type=float, help='measured front-to-rear mark spacing')
    for name in ('--start-px', '--end-px'):
        parser.add_argument(name, nargs=4, type=float, metavar=('FX', 'FY', 'RX', 'RY'),
                            help='front and rear pixel coordinates, x right and y down')
    args = parser.parse_args()
    try:
        camera = (args.span_mm, args.start_px, args.end_px)
        use_view = any(v is not None for v in camera)
        if args.capture:
            log = json.loads(args.capture.read_text())
            if use_view:
                require(args.marks is None and all(v is not None for v in camera),
                        'use span, start and end together, without --marks')
                row = fixed_view(log, *camera)
            else:
                row = measure(log, args.marks)
            print(json.dumps(row, indent=2, allow_nan=False))
        else:
            require(args.marks is None and not use_view, 'marks must belong to one capture')
            rows = list(archive())
            require(len(rows) == len({(r['boot'],r['session'],r['selection']) for r in rows}) == 15,
                    'missing or duplicate archived trial')
            writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    except (ValueError, TypeError, KeyError, OSError) as err:
        parser.error(str(err))


if __name__ == '__main__':
    main()
