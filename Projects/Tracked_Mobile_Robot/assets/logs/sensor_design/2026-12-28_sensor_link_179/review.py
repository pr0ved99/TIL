"""Re-read the seven original D trials. Never fill a missing first PWM timestamp."""
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.with_name('2026-12-21_sensor_link_178')
sys.path.insert(0, str(OLD))
from baseline import compare


def extract():
    runs = compare()
    assert len(runs) == 7
    for run in runs:
        path = OLD / run['source']
        raw = json.loads(path.read_bytes())
        unique = {}
        for _, sample in raw['telemetry']:
            assert sample['encoder_valid'] and not sample['stm_stale']
            key = sample['tel_count']
            fields = ('stm_t_ms', 'left_pwm', 'right_pwm', 'left_count', 'right_count',
                      'left_cps', 'right_cps')
            row = tuple(int(sample[k]) for k in fields)
            assert unique.setdefault(key, row) == row
        assert len(unique) == max(unique) - min(unique) + 1
        tel = list(unique.values())
        start = next(i for i, x in enumerate(tel) if x[1] or x[2])
        stop = next(i for i in range(start, len(tel)) if tel[i][1:3] == (0, 0))
        assert start and all(x[1:3] == (0, 0) for x in tel[stop:])
        assert tel[start][1:3] == (run['pm_L'], run['pm_R'])
        origin = tel[start-1]
        delta = [(x[3] - origin[3], origin[4] - x[4]) for x in tel[start:stop]]
        assert all(l >= 0 and r >= 0 for l, r in delta)
        yield dict(trial=run['trial'], floor=run['floor'], start_pm=run['pm_L'],
                   tel=len(tel), nonzero_reports=len(delta), first_L=delta[0][0], first_R=delta[0][1],
                   last_L=delta[-1][0], last_R=delta[-1][1],
                   first_off_L=tel[stop][3]-origin[3], first_off_R=origin[4]-tel[stop][4],
                   pi_reports=run['pi_reports'], reason=run['reason'], sides=run['sides'],
                   source=run['source'])


def main():
    rows = list(extract())
    assert sum(r['tel'] for r in rows) == 111
    assert sum(r['reason'] == 'no_start' for r in rows) == 4
    assert sum(r['pi_reports'] > 0 for r in rows) == 1
    assert all(r['first_L'] > 0 and r['first_R'] > 0 for r in rows)
    assert (rows[4]['first_off_L'], rows[4]['first_off_R']) == (107, 1)
    assert (rows[6]['last_L'], rows[6]['last_R']) == (219, 135)
    with (HERE / 'counts.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('Seven trials, 111 distinct TEL reports within runs. Both tracks registered counts in all seven.')


if __name__ == '__main__':
    main()
