"""SENSOR-LINK-117. Offline sizing and stop-decision examples, no device I/O."""
import csv
import gzip
import json
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE.parent
MODEL = LOG.parent / "wifi_link/2026-10-20_track_geometry_14t_revision/geometry_model.json"
AIR = LOG / "2026-12-18_sensor_link_102/intervals.csv"
GROUND = LOG / "2026-12-14_sensor_link_25/run01/direct.ndjson.gz"
MAP = LOG / "2026-12-14_room_02/run02/direct.ndjson.gz"
GOAL, DURATION_MS = 500, 2000
COUNT_LIMIT, SKEW_LIMIT, CPS_LIMIT = 1100, 100, 1000


@dataclass(frozen=True)
class Sample:
    # Time since first nonzero output, forward-positive counts since that same origin.
    ms: int
    left: int
    right: int
    cps_l: float
    cps_r: float


def stop_reason(x, previous, *, fault=None):
    """Additional limits only. The caller supplies existing faults and exits on first stop."""
    if fault:
        return fault
    if x.ms <= previous.ms:
        return "invalid_time"
    if x.left < previous.left or x.right < previous.right or min(x.cps_l, x.cps_r) < 0:
        return "reverse"
    if max(x.cps_l, x.cps_r) >= CPS_LIMIT:
        return "speed_limit"
    if abs(x.left - x.right) >= SKEW_LIMIT:
        return "skew_limit"
    if max(x.left, x.right) >= COUNT_LIMIT:
        return "count_limit"
    if x.ms >= DURATION_MS:
        return "time_limit"
    return None


def replay(samples):
    previous = Sample(0, 0, 0, 0, 0)
    for x in samples:
        reason = stop_reason(x, previous)
        if reason:
            return dict(reason=reason, ms=x.ms, left=x.left, right=x.right)
        previous = x
    return dict(reason="end_of_data")


def telemetry(path):
    unique = {}
    with gzip.open(path, 'rt') as f:
        for line in f:
            r = json.loads(line)['status']
            key = r['boot_id'], r['stm_t_ms']
            row = tuple(r[k] for k in ('tel_count', 'left_count', 'right_count', 'left_pwm',
                                        'right_pwm', 'left_cps', 'right_cps', 'vx_mmps', 'w_mradps'))
            if key in unique:
                assert unique[key][0] == row, 'inconsistent duplicated telemetry'
            else:
                unique[key] = (row, r)
    assert len({boot for boot, ms in unique}) == 1
    return [v[1] for v in unique.values()]


def forward(r):
    return (r['left_pwm'], r['right_pwm']) == (144, 150)


def floor_summary(path):
    rows = telemetry(path)
    starts = [i for i, r in enumerate(rows) if forward(r) and (not i or not forward(rows[i-1]))]
    selected = [r for r in rows if forward(r)]
    assert all(r['encoder_valid'] and r['stm_connected'] and not r['stm_stale'] and
               r['err'] == r['drop'] == 0 and r['vx_mmps'] == 100 and r['w_mradps'] == 0
               for r in selected)
    result = dict(segments=len(starts), forward_samples=len(selected),
                  peak_cps_LR=[max(r[k] for r in selected) for k in ('left_cps', 'right_cps')])
    if path == GROUND:
        start, = starts
        end = start + len(selected)
        span = rows[start-1:end+6]
        assert all(b['stm_t_ms'] - a['stm_t_ms'] == 100 for a, b in zip(span, span[1:]))
        assert all(r['left_pwm'] == r['right_pwm'] == 0 for r in rows[end:end+6])
        assert len({(r['left_count'], r['right_count']) for r in rows[end+2:end+6]}) == 1
        def counts(i):
            return [int(rows[i][k]) - int(rows[start-1][k]) for k in ('left_count', 'right_count')]
        result.update(first_on_ms=rows[start]['stm_t_ms'], first_off_ms=rows[end]['stm_t_ms'],
                      first_off_counts=counts(end), stable_counts=counts(end+5))
    return result


def trace(offset):
    # The USB record has no exact PWM edge. Shift the window by one sample to assess sensitivity.
    with AIR.open() as f:
        rows = [r for r in csv.DictReader(f) if offset <= int(r['elapsed_ms']) < offset+5000]
    assert len(rows) == 50
    x = Sample(0, 0, 0, 0, 0)
    for n, r in enumerate(rows):
        assert int(r['elapsed_ms']) == offset + n*100 and int(r['dt']) == 100
        assert int(r['seq']) == 2931 + n + offset//100
        dl, dr = int(r['dl']), int(r['dr'])
        assert (dl*10, dr*10) == (float(r['L']), float(r['R']))
        x = Sample(x.ms+100, x.left+dl, x.right+dr, dl*10, dr*10)
        yield x


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    model = json.loads(MODEL.read_text())['arithmetic']
    k = model['nominal_mm_per_count']
    assert abs(k - 1687/19500) < 1e-12
    rows, decisions = [], {}
    for offset in (0, 100):
        points = list(trace(offset))
        decisions[offset] = replay(points)
        for seconds in (1, 2, 5):
            p = points[seconds*10-1]
            rows.append(dict(first_elapsed_ms=offset, seconds=seconds,
                             nominal_mm=round(seconds*GOAL*k, 3),
                             counts_L=p.left, counts_R=p.right,
                             track_L_mm=round(p.left*k, 3), track_R_mm=round(p.right*k, 3),
                             max_abs_skew_counts=max(abs(x.left-x.right) for x in points[:seconds*10])))
    summary = dict(mm_per_count=k, candidate_cps=GOAL, nominal_mm_s=GOAL*k,
                   time_limit_ms=DURATION_MS, count_limit=COUNT_LIMIT, skew_limit=SKEW_LIMIT,
                   cps_limit=CPS_LIMIT, count_threshold_track_mm=k*COUNT_LIMIT,
                   air102_replay=decisions, floor25=floor_summary(GROUND), map02=floor_summary(MAP))
    with (HERE/'windows.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (HERE/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
