"""Check the saved D run after restoring the 100-count stop. No device access."""
import csv
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
shared = HERE.with_name('2026-12-21_sensor_link_164') / 'analyze.py'
spec = importlib.util.spec_from_file_location('pivot_audit', shared)
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)


def main():
    source, = HERE.glob('ground119-*.json')
    summary, timeline, origin, final = previous.audit(source)
    previous.require(summary['session'] == 12 and origin == (0, 0), 'run identity')
    previous.require(summary['max_abs_gap'] < 100 and summary['first_100_ms'] is None, 'skew')
    peak = max(timeline, key=lambda x: abs(x['gap']))
    for row in timeline:
        row['speed_gap_cps'] = abs(abs(row['cps_L']) - abs(row['cps_R']))
    peak_speed = max(timeline, key=lambda x: x['speed_gap_cps'])
    stopped = next(r for r in timeline if not any(r[k] for k in ('pwm_L','pwm_R','cps_L','cps_R')))
    log = json.loads(source.read_bytes())
    gyro = [x['gyro'] for _,x in log['telemetry'] if x.get('gyro')]
    summary.update(max_abs_gap_ms=peak['ms'],max_speed_gap_cps=peak_speed['speed_gap_cps'],
                   first_max_speed_gap_ms=peak_speed['ms'],stopped_ms=stopped['ms'],
                   gyro_times=len({g['rx_ms'] for g in gyro}))
    with (HERE/'after.csv').open() as f:
        status = list(csv.DictReader(f))
    previous.require(len({x['tel_count'] for x in status}) == len(status) == 5 and all(
        int(x['boot_id']) == log['boot'] and x['reason']=='ESTOP_ACTIVE' and
        x['stm_stale']=='False' and x['encoder_valid']=='True' and
        all(int(x[k])==0 for k in ('left_pwm','right_pwm','left_cps','right_cps','err','drop'))
        for x in status), 'post-run lock and zero')
    previous.require(tuple(int(status[0][k]) for k in ('left_count','right_count')) == final,
                     'last counts vs first post-run status')
    for name, rows in [('summary.csv',[summary]), ('timeline.csv',timeline)]:
        with (HERE/name).open('w') as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    print(summary)


if __name__ == '__main__':
    main()
