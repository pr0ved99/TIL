"""Evidence from prior observations. Recompute CPS from counter differences."""
import csv
import gzip
import json
from pathlib import Path
from pair_window import HERE, summarize

LOGS = HERE.parents[1]
RUNS = [
    ('2026-10-20_encoder_count_reverse_air_run01', [-140, -150], 'S'),
    ('2026-10-23_home_air_forward_run01', [144, 150], 'W'),
    ('2026-10-24_handler_timing_air_forward_run01', [144, 150], 'W'),
]


def history(name, pwm, key):
    source, = (LOGS/'wifi_link'/name).glob('browser_report.json*')
    blob = gzip.open(source, 'rb') if source.suffix == '.gz' else source.open('rb')
    with blob:
        tel = json.load(blob)['telemetry']
    active = [i for i,t in enumerate(tel) if t['pwm'] == pwm]
    assert active == list(range(active[0], active[-1]+1))
    samples = {}
    sessions = set()
    for i in active:
        t = tel[i]
        assert t['state'] == 'ARMED' and t['reason'] == 'NONE'
        assert t['encoder_valid'] and t['encoder_arm_valid']
        sessions.add((t['boot_id'], t['encoder_arm_seq']))
        ms = t['encoder_t_ms']
        counts = int(t['left_count']), int(t['right_count'])
        if samples and ms < next(reversed(samples)):
            raise ValueError('clock moved backwards')
        if samples.setdefault(ms, counts) != counts:
            raise ValueError('conflicting counts for one sample')
    assert len(sessions) == 1
    points = list(samples.items())
    rows = [(name, i, tb, tb-ta, b[0]-a[0], b[1]-a[1])
            for i, ((ta, a), (tb, b)) in enumerate(zip(points, points[1:]))]
    return dict(log=name, left_pwm=pwm[0], right_pwm=pwm[1],
                samples=len(points), **summarize(rows, key))


def origins():
    path = LOGS/'mvp_measurements/2026-11-05_external_current_temperature_air_run01/observations.csv'
    with path.open(encoding='utf-8-sig') as f:
        data = list(csv.DictReader(f))
    for motor in ('A', 'B'):
        values = [abs(float(r['current_display_A'])) for r in data if r['motor']==motor]
        assert len(values) == 2
        print('Highest absolute display (A), motor', motor, max(values))
    with (HERE.with_name('2026-12-17_sensor_link_89')/'arrive/cps.csv').open() as f:
        targets = list(csv.DictReader(f))
    for side in ('ideal_left', 'ideal_right'):
        r = max(targets, key=lambda x: abs(float(x[side])))
        print(side, 'max target, sample', r['sample'], r['ideal_left'], r['ideal_right'])


if __name__ == '__main__':
    origins()
    data = [history(*args) for args in RUNS]
    with (HERE/'historical.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
