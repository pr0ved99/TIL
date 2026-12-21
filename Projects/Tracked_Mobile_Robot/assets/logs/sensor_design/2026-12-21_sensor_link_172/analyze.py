"""Check the two carpet starts and compare the first three PWM reports with trial 171."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AIR = HERE.with_name('2026-12-21_sensor_link_171')
BOOT = 2951757546
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import recover, require


def read_rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def carpet(session):
    path = HERE / f'ground119-carpet-D-400cps-5s-2100ct-{BOOT}-{session}-1.json'
    data = json.loads(path.read_bytes())
    m, reports = recover(data)
    end = data['states'][-1][1]
    require((m['ui'], m['boot'], m['session'], m['selection'], m['surface'], m['motion'],
             m['liftedTurn'], m['goal_L'], m['goal_R'], m['seconds'], m['limit'], m['launch']) ==
            (169, BOOT, session, 1, 'carpet', 'D', False, 400, -400, 5, 2100, [100, -100]), 'profile')
    require(m['terminal'] == 'ABORTED' and m['final_zero_confirmed'] and data['result']['verified']
            and m['reason'] == 'no_start' and m['sides'] == {1: 1, 2: 3}[session]
            and end['index'] == 1 and end['updates'] == len(reports) == 0, 'stop or PI history')

    samples = {}
    for _, x in data['telemetry']:
        require(x['boot_id'] == BOOT and x['encoder_valid'] and x['stm_connected']
                and not x['stm_stale'] and x['err'] == x['drop'] == 0, 'telemetry')
        row = {k: int(x[k]) for k in ('tel_count', 'stm_t_ms', 'encoder_t_ms', 'left_count',
                                      'right_count', 'left_pwm', 'right_pwm', 'left_cps', 'right_cps')}
        require(samples.setdefault(x['tel_count'], row) == row, 'conflicting duplicate')
    rows = [samples[k] for k in sorted(samples)]
    first = next(i for i, x in enumerate(rows) if x['left_pwm'] or x['right_pwm'])
    require(first > 0 and len(rows) >= first + 7, 'missing baseline or stop')
    (l0, r0), = {(x['left_count'], x['right_count']) for x in rows[:first]}
    for i, x in enumerate(rows):
        require(x['tel_count'] == rows[0]['tel_count'] + i
                and x['stm_t_ms'] == rows[0]['stm_t_ms'] + i*100, 'missing report')
        require((x['left_pwm'], x['right_pwm']) == ((100, -100) if first <= i < first+5 else (0, 0)), 'PWM')
        left, right = x['left_count'] - l0, r0 - x['right_count']
        x.update(session=session, travel_L=left, travel_R=right, gap=left-right)
    require(all(x['left_cps'] == x['right_cps'] == x['left_pwm'] == x['right_pwm'] == 0
                for x in rows[-2:]), 'rest')
    active = rows[first:first+5]
    result = dict(session=session, reason=m['reason'], sides=m['sides'], reports=len(reports),
                  unique=len(rows), powered_samples=len(active), start_L=l0, start_R=r0,
                  peak_L=max(x['travel_L'] for x in active), peak_R=max(x['travel_R'] for x in active),
                  max_abs_gap=max(abs(x['gap']) for x in rows), final_L=rows[-1]['travel_L'],
                  final_R=rows[-1]['travel_R'], first_pwm_ms=active[0]['stm_t_ms'],
                  first_zero_pwm_ms=rows[first+5]['stm_t_ms'], file=path.name)
    return result, rows


def compare(surface, session, rows):
    run = [x for x in rows if int(x['session']) == session]
    first = next(i for i, x in enumerate(run) if int(x['left_pwm']) or int(x['right_pwm']))
    a, b, c = run[first:first+3]
    for i, x in enumerate((a, b, c)):
        require((int(x['left_pwm']), int(x['right_pwm'])) == (100, -100)
                and int(x['stm_t_ms']) - int(a['stm_t_ms']) == 100*i, 'launch comparison')
    return dict(surface=surface, session=session, report_ms=int(c['stm_t_ms'])-int(a['stm_t_ms']),
                encoder_ms=int(c['encoder_t_ms'])-int(a['encoder_t_ms']),
                first_L=a['travel_L'], first_R=a['travel_R'], third_L=c['travel_L'], third_R=c['travel_R'],
                delta_L=int(c['travel_L'])-int(a['travel_L']), delta_R=int(c['travel_R'])-int(a['travel_R']))


def main():
    summary, timeline = [], []
    for n in (1, 2):
        result, rows = carpet(n)
        summary.append(result)
        timeline.extend(rows)
    after = read_rows(HERE / 'after.csv')
    require(len({x['tel_count'] for x in after}) == len(after) == 5 and all(
        int(x['boot_id']) == BOOT and x['state'] == 'DISARMED' and x['stm_stale'] == 'False'
        and x['encoder_valid'] == 'True' and int(x['stm_t_ms']) > timeline[-1]['stm_t_ms']
        and all(int(x[k]) == 0 for k in ('left_pwm', 'right_pwm', 'left_cps', 'right_cps', 'err', 'drop'))
        and all(int(x[k]) == timeline[-1][k] for k in ('left_count', 'right_count')) for x in after), 'after')
    air = read_rows(AIR / 'timeline.csv')
    comparison = [compare('air', i, air) for i in range(1, 6)]
    comparison.extend(compare('carpet', i, timeline) for i in (1, 2))
    for name, rows in [('summary', summary), ('timeline', timeline), ('comparison', comparison)]:
        with (HERE / (name + '.csv')).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    main()
