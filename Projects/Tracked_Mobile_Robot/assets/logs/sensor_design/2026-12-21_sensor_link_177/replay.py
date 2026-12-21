"""Reconstruct the recorded 176 pivot from the saved file only."""
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import recover


def main():
    data = (HERE / 'ground119-carpet-D-400cps-5s-2100ct-200pm-unknown-777296575-3-1.json').read_bytes()
    assert hashlib.sha256(data).hexdigest() == 'a4584bb0915c706271af9366467972eadf2e36881386a3b10b109d542f718662'
    log = json.loads(data)
    meta, rows = recover(log)
    assert (meta['terminal'], meta['reason'], meta['sides']) == ('UNCONFIRMED', 'stopped', 3)
    assert meta['powerAttempt'] == 'unknown' and meta['launch'] == [200, -200]
    assert not meta['final_zero_confirmed']
    assert rows == [[340, 340, 700, -410, 43, -78], [440, 440, 90, -50, 100, -100]]

    # Recompute the first two commands, in permille. Both measured speeds
    # are projected onto the intended track direction for speed control.
    integral = [0, 0]
    prev = 240
    for ms, _, left, right, lp, rp in rows:
        for k, sign in enumerate((1, -1)):
            error = 400 - sign * (left, right)[k]
            base_p = (79098 + 100 * error) * 1000
            candidate = max(-10_000_000, min(12_000_000, integral[k] + 200 * error * (ms - prev)))
            if not (error > 0 and base_p + candidate >= 100_000_000):
                integral[k] = candidate
            predicted = min(100, (base_p + integral[k] + 500_000) // 1_000_000)
            assert predicted * sign == (lp, rp)[k]
        prev = ms

    unique = {}
    for _, sample in log['telemetry']:
        assert sample['encoder_valid'] and not sample['stm_stale']
        unique.setdefault(sample['tel_count'], sample)
    assert list(unique) == list(range(765, 782))
    before = unique[771]
    with (HERE / 'timeline.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['tel', 'tel_ms', 'encoder_ms', 'pwm_L_pm', 'pwm_R_pm',
                         'cps_L', 'cps_R', 'delta_L', 'delta_R', 'state'])
        for seq, t in unique.items():
            writer.writerow([seq, t['stm_t_ms'] - meta['first_ms'], t['encoder_t_ms'] - meta['first_ms'],
                             t['left_pwm'], t['right_pwm'], t['left_cps'], t['right_cps'],
                             int(t['left_count']) - int(before['left_count']),
                             int(t['right_count']) - int(before['right_count']), t['state']])
    print('17 distinct reports, both PI commands match. Result:', meta['terminal'], meta['reason'])


if __name__ == '__main__':
    main()
