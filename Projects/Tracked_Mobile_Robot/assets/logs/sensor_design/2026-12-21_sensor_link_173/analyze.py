"""Check the two marble D logs and compare initial motion over 200 ms of STM reports."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import recover, require


def samples(data, boot):
    unique = {}
    for ms, x in data['telemetry']:
        require(x['boot_id'] == boot, 'boot changed')
        row = {k: int(x[k]) for k in ('tel_count', 'stm_t_ms', 'encoder_t_ms', 'left_count',
                                     'right_count', 'left_pwm', 'right_pwm', 'left_cps', 'right_cps',
                                     'err', 'drop')}
        row['valid'] = x['encoder_valid'] and x['stm_connected'] and not x['stm_stale']
        seen, previous = unique.setdefault(x['tel_count'], (ms, row))
        require(row == previous and seen <= ms, 'duplicate conflict')
    return [dict(row, browser_ms=ms) for _, (ms, row) in sorted(unique.items())]


def marble(data, m, rows, start):
    session = m['session']
    reason = {1: 'ground_skew', 2: 'no_start'}[session]
    end = data['states'][-1][1]
    require(m['boot'] == 3969458758 and m['selection'] == 1 and m['surface'] == 'marble'
            and m['terminal'] == 'ABORTED' and m['reason'] == reason and m['sides'] == 1
            and end['index'] == 1 and end['updates'] == m['received_rows'] == 0
            and data['result']['verified'], 'marble result')
    stop = next(ms for ms, x in data['states'] if x['phase'] == 'STOPPING' and x['reason'] == reason)
    off = next(i for i in range(start, len(rows)) if not rows[i]['left_pwm'])
    (l0, r0), = {(x['left_count'], x['right_count']) for x in rows[:start]}
    for i, x in enumerate(rows):
        require(x['valid'] and x['drop'] == 0 and x['tel_count'] == rows[0]['tel_count'] + i
                and x['stm_t_ms'] == rows[0]['stm_t_ms'] + i * 100, 'marble report gap')
        require((x['left_pwm'], x['right_pwm']) == ((100, -100) if start <= i < off else (0, 0)),
                'unexpected PWM')
        left, right = x['left_count'] - l0, r0 - x['right_count']
        x.update(session=session, travel_L=left, travel_R=right, gap=left-right)
    require(len(rows) >= off+2 and all(x['left_cps'] == x['right_cps'] == 0 for x in rows[-2:]),
            'missing final rest')
    err_at = next((x['browser_ms'] for x in rows if x['err']), None)
    require(all(x['err'] == int(session == 2 and i >= off) for i, x in enumerate(rows))
            and (err_at is None or err_at > stop), 'error timing')
    last = rows[-1]
    return dict(session=session, reason=reason, sides=m['sides'], pi_rows=m['received_rows'],
                powered_reports=off-start, first_pwm_ms=rows[start]['stm_t_ms'],
                first_zero_pwm_ms=rows[off]['stm_t_ms'], last_on_L=rows[off-1]['travel_L'],
                last_on_R=rows[off-1]['travel_R'], first_off_L=rows[off]['travel_L'],
                first_off_R=rows[off]['travel_R'], max_abs_gap=max(abs(x['gap']) for x in rows),
                final_L=last['travel_L'], final_R=last['travel_R'],
                stopping_browser_ms=stop, first_err_browser_ms=err_at)


def main():
    comparison, timeline, results = [], [], []
    for trial, pattern, count in [(137, 'ground119-*-400cps-*.json', 6), (171, 'ground119-air-D-*.json', 5),
                                  (172, 'ground119-carpet-D-*.json', 2), (173, 'ground119-marble-D-*.json', 2)]:
        folder = HERE.with_name(f'2026-12-{20 if trial == 137 else 21}_sensor_link_{trial}')
        files = sorted(p for p in folder.glob(pattern) if '-air-' not in p.name or trial == 171)
        require(len(files) == count, 'source count')
        for path in files:
            data = json.loads(path.read_bytes())
            m, reports = recover(data)
            require((m['goal'], m['seconds'], m['limit']) == (400, 5, 2100) and m['final_zero_confirmed'],
                    'condition or final stop')
            if trial == 137:
                require(m['ui'] == 133 and m['terminal'] == 'PASS' and m['surface'] in ('marble', 'carpet'),
                        'historical straight run')
                pwm = (90, 90)
            else:
                require(m['ui'] == 169 and m['motion'] == 'D' and not m['liftedTurn']
                        and m['launch'] == [100, -100] and (m['goal_L'], m['goal_R']) == (400, -400), 'turn')
                pwm = (100, -100)
            rows = samples(data, m['boot'])
            start = next(i for i, x in enumerate(rows) if x['left_pwm'] or x['right_pwm'])
            a, b, c = rows[start:start+3]
            for i, x in enumerate((a, b, c)):
                require(x['valid'] and (x['left_pwm'], x['right_pwm']) == pwm
                        and x['stm_t_ms'] - a['stm_t_ms'] == i*100, 'unequal launch window')
            comparison.append(dict(trial=trial, session=m['session'], surface=m['surface'],
                                   motion=m.get('motion', 'W'), left_pwm=pwm[0], right_pwm=pwm[1],
                                   report_ms=c['stm_t_ms']-a['stm_t_ms'], encoder_ms=c['encoder_t_ms']-a['encoder_t_ms'],
                                   delta_L=c['left_count']-a['left_count'],
                                   delta_R=(c['right_count']-a['right_count'])*(1 if pwm[1] > 0 else -1),
                                   pi_rows=len(reports), result=m['reason'] or m['terminal'], file=path.name))
            if trial == 173:
                results.append(marble(data, m, rows, start))
                timeline.extend(rows)
    for name, rows in [('summary', results), ('timeline', timeline), ('comparison', comparison)]:
        with (HERE / (name+'.csv')).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    main()
