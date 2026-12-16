"""Rebuild the lifted deceleration evidence from recorded packets only."""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

from levels import samples
from track_levels import summarize
from track_stop import stop_rows

HERE = Path(__file__).resolve().parent
BOARD = HERE.parents[2] / 'assets/logs/sensor_design/2026-12-16_sensor_link_54/board'


def raw(n):
    return BOARD / f'bench{n:02}.jsonl.gz'


def validate(n, side, mode, last, reason):
    path = raw(n)
    with gzip.open(path, 'rt') as f:
        pv = [x for _, _, x in map(json.loads, f) if x.get('kind') == 'pv_state']
    key = ('boot', 'owner', 'sel')
    trials = {tuple(x[k] for k in key) for x in pv if x['phase'] == 'RUNNING'}
    session, = trials
    states = [x for x in pv if tuple(x[k] for k in key) == session]
    final = next(x for x in states if x['phase'] in ('ABORTED', 'PASS', 'UNCONFIRMED'))
    levels = list(summarize(path, mode))
    sign = 1 if last > 0 else -1
    assert [r['duty_pm'] for r in levels] == list(range(100*sign, last-2*sign, -sign))
    assert all(r['valid_full_step'] for r in levels[:-1]) and not levels[-1]['valid_full_step']
    assert all(r['track'] == side and r['continuous'] for r in levels)
    assert mode in ('DOWN', 'RDOWN')
    repeated = mode == 'RDOWN'
    assert sum(r['from_rest'] for r in levels) == (len(levels) if repeated else 1)
    target = 1 if side == 'left' else 2
    assert final['target'] == final['sides'] == target
    assert final['phase'] == 'ABORTED' and final['reason'] == reason and final['fresh']
    assert final['level'] == last - sign
    assert final['index'] == (len(levels)-1) * (1 + repeated) + 1
    assert not any(final[k] for k in ('left', 'right', 'lc', 'rc'))
    frames = [x for _, x in samples([path]) if x['state'] == 'ARMED']
    assert frames and all(x['boot_id'] == session[0] and x['encoder_arm_seq'] == levels[0]['arm']
                          and x['encoder_arm_valid'] and x['encoder_valid'] for x in frames)
    assert all(b['stm_t_ms'] - a['stm_t_ms'] == 100 for a, b in zip(frames, frames[1:]))
    idle = 'right' if side == 'left' else 'left'
    assert all(x[idle + '_pwm'] == x[idle + '_cps'] == 0 for x in frames)
    assert len({x[idle + '_count'] for x in frames}) == 1
    stop = [r for r in stop_rows(path) if r[7] >= 0 and r[10] == 'DISARMED']
    assert stop and all(r[12:14] == (0, 0) for r in stop)
    assert all(r[14:16] == (0, 0) for r in stop[-3:])
    assert len({r[16:18] for r in stop[-3:]}) == 1
    assert not any(x['drop'] for x in frames)
    assert len({x['err'] for x in frames}) == 1
    return (path.name, mode, side, levels[0]['start'], last, len(levels)-1, final['level'],
            final['index'], reason, len(frames), frames[0]['err'], stop[0][18],
            stop[0][7], int(stop[-1][15+target]) - int(frames[-1][side + '_count']))


def generate(script, *args):
    return subprocess.run([sys.executable, '-B', HERE / script, *args],
                          stdout=subprocess.PIPE, check=True).stdout


def main():
    forward = [(4, 'left', 'DOWN', 47, 'stopped'),
               (5, 'right', 'DOWN', 53, 'stopped'),
               (6, 'left', 'RDOWN', 56, 'no_start'),
               (7, 'right', 'RDOWN', 61, 'motion_unknown')]
    reverse = [(8, 'left', 'DOWN', -48, 'stopped'),
               (9, 'left', 'RDOWN', -49, 'no_start'),
               (10, 'right', 'DOWN', -54, 'stopped'),
               (11, 'right', 'RDOWN', -61, 'no_start')]
    all_runs = forward + reverse
    checks = [validate(*spec) for spec in all_runs]
    with (BOARD / 'summary.csv').open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow('run mode side first_rx last_full_pm full_steps last_request_pm '
                        'transition reason armed_samples err_armed err_disarmed '
                        'disarmed_rx_ms post_count_delta'.split())
        writer.writerows(checks)
    for name, runs in [('forward', forward), ('reverse', reverse)]:
        data = BOARD / f'{name}.csv'
        data.write_bytes(generate('track_levels.py', *(f'{mode}={raw(n)}' for n, _, mode, _, _ in runs)))
        (BOARD / f'{name}_pairs.csv').write_bytes(generate('track_compare.py', data))
    (BOARD / 'stop.csv').write_bytes(generate('track_stop.py', raw(2), raw(3),
                                              *(raw(spec[0]) for spec in all_runs)))


if __name__ == '__main__':
    main()
