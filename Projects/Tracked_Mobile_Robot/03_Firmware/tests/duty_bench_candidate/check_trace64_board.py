"""Check the recorded 64th single-step trial and passive connection history offline."""
import csv
from datetime import datetime
import gzip
from itertools import groupby
import json
from pathlib import Path
import sys

from observe_trial import TrialEnd, current_telemetry
from trace62 import read

LOG = Path(__file__).resolve().parents[3] / 'assets/logs/sensor_design/2026-12-16_sensor_link_64'


def load(name):
    with gzip.open(LOG / (name + '.jsonl.gz'), 'rt', encoding='utf8') as f:
        return list(map(json.loads, f))


def check_trial(rows):
    result = read(LOG / 'observer.jsonl.gz', check_tel=True)
    assert result == json.loads((LOG / 'decoded.json').read_text(encoding='utf8'))
    assert (result['phase'], result['target'], result['index'], result['level']) == ('PASS', 1, 2, 0)
    assert (result['owner'], result['session']) == (7, 8)
    states = [x for _, _, x in rows if x.get('kind') == 'pv_state']
    assert [phase for phase, _ in groupby(x['phase'] for x in states)] == [
        'READY', 'RUNNING', 'STOPPING', 'PASS']
    terminal = [x for x in states if x['phase'] == 'PASS']
    assert len(terminal) == 18 and all(x['fresh'] and x['proposed'] == 100 and
        not any(x[k] for k in ('left', 'right', 'lc', 'rc')) for x in terminal)
    end = TrialEnd()
    assert next(i for i, (_, t, x) in enumerate(rows) if end(t, x)) == len(rows) - 1
    first = next(t for _, t, x in rows if x.get('phase') == 'PASS')
    elapsed = rows[-1][1] - first
    assert 1.0 <= elapsed < 1.2
    assert (LOG / 'step.txt').read_text(encoding='utf8').endswith('exit=0\n')
    print(f'PASS 2/2, {len(terminal)} matching terminal states, {elapsed:.3f} s saved after PASS')
    return result


def timeline(rows, result):
    p = result['timing']
    assert p['format'] == 't62' and p['counts_equal'] and not p['invalid'] and not p['skipped']
    start = next(t for _, t, x in rows if x.get('phase') == 'RUNNING')
    reports = {}
    keys = ('tel_count', 'stm_t_ms', 'encoder_t_ms', 'state', 'reason', 'last_seq',
            'left_pwm', 'right_pwm', 'left_count', 'right_count', 'left_cps', 'right_cps')
    for _, t, x in rows:
        if x.get('source') != 'STM_UART':
            continue
        assert x['boot_id'] == result['boot'] and current_telemetry(x) and x['err'] == x['drop'] == 0
        assert x['right_pwm'] == x['right_cps'] == int(x['right_count']) == 0
        if t < start:
            assert not x['left_pwm'] and not x['left_cps']
            continue
        dt = x['uptime_ms'] - x['stm_age_ms'] - p['write_esp']
        row = dict(esp_from_disarm_ms=dt, **{k: x[k] for k in keys})
        assert reports.setdefault(x['stm_t_ms'], row) == row
    assert list(reports) == list(range(277000, 280301, 100))
    assert [x['tel_count'] for x in reports.values()] == list(range(15634, 15668))
    assert reports[p['tel_stm']]['encoder_t_ms'] == p['enc_stm'] > p['arm_stm']
    for event in ('tel', 'off', 'zero', 'second'):
        assert reports[p[event+'_stm']]['esp_from_disarm_ms'] == p[event+'_esp'] - p['write_esp']
    on = [t for t,x in reports.items() if x['left_pwm']]
    assert on == list(range(277600, 278600, 100))
    assert all(reports[t]['left_pwm'] == 100 and reports[t]['state'] == 'ARMED' for t in on)
    off = next(t for t in reports if t > on[-1])
    zero = next(t for t,x in reports.items() if t >= off and not x['left_cps'])
    assert (off, zero) == (278600, 278800)
    assert reports[off]['left_count'] == '541' and reports[off+100]['left_count'] == '539'
    assert all(x['left_count'] == '539' and not x['left_cps'] for t,x in reports.items() if t >= zero)
    assert all(x['state'] == 'ARMED' for t,x in reports.items() if off <= t < p['off_stm'])
    assert all(x['state'] == 'DISARMED' and x['last_seq'] == p['arm_seq'] + 4094
               for t,x in reports.items() if t >= p['off_stm'])
    times = [p['write_to_'+k+'_ms'] for k in ('ack','off','zero','pair','end')]
    assert times == [20, 91, 91, 191, 191]
    print(f'{len(reports)} distinct STM reports from RUNNING. Left 100 permille x {len(on)}, right zero.')
    print('STM ms at first PWM zero, first CPS zero, DISARMED pair:', off, zero, p['zero_stm'], p['second_stm'])
    print('ESP ms from DISARM attempt to ACK, first DISARMED zero, pair:', times[0], times[1], times[3])
    return list(reports.values())


def connections(rows):
    pre = load('preflight')
    assert not any(r.get('left_pwm') or r.get('right_pwm') or r.get('phase') == 'RUNNING'
                   for _, _, r in pre)
    assert pre[-1][2]['phase'] == 'READY'
    assert 'ConnectionClosedError' in (LOG / 'preflight.txt').read_text(encoding='utf8')
    with gzip.open(LOG / 'sockets.csv.gz', 'rt', encoding='utf8') as stream:
        tcp = list(csv.DictReader(stream))
    ports = {r['local_port'] for r in tcp if rows[0][0] <= r['time'] <= rows[-1][0]}
    assert ports == {'39516', '53998'}
    chrome = [r for r in tcp if r['app'] == 'chrome' and r['local_port'] == '39516']
    obs = [r for r in tcp if r['app'].startswith('python') and r['local_port'] == '53998']
    assert chrome[0]['time'] < obs[0]['time'] < obs[-1]['time'] < rows[-1][0] < chrome[-1]['time']
    assert max(float(b['elapsed_s']) - float(a['elapsed_s']) for a,b in zip(chrome,chrome[1:])) < 0.25
    tail = [r for r in chrome if r['time'] > rows[-1][0]]
    duration = datetime.fromisoformat(tail[-1]['time']) - datetime.fromisoformat(tail[0]['time'])
    received = int(tail[-1]['bytes_received']) - int(tail[0]['bytes_received'])
    assert duration.total_seconds() >= 54 and received > 0
    print(f'Chrome port 39516 continued for {duration.total_seconds():.3f} s, +{received} bytes observed')
    print('Preflight EOF before RUNNING excluded. Two TCP connections observed in the actual trial.')


def check():
    rows = load('observer')
    result = check_trial(rows)
    data = timeline(rows, result)
    connections(rows)
    for name in ('before', 'after'):
        samples = [json.loads(line)[1] for line in (LOG / (name + '.jsonl')).read_text().splitlines()]
        assert len(samples) == len({s['tel_count'] for s in samples}) == 5
        assert all(x['boot_id'] == result['boot'] and current_telemetry(x) and x['reason'] == 'ESTOP_ACTIVE'
                   and not any(x[k] for k in ('left_pwm','right_pwm','left_cps','right_cps','drop','err'))
                   for x in samples)
        print(name, '5/5 ESTOP_ACTIVE, both PWM and CPS zero')
    return data


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O to enable checks.')
    data = check()
    if len(sys.argv) == 2:
        with Path(sys.argv[1]).open('x', newline='', encoding='utf8') as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
