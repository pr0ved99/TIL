"""Exercise mode choice through the host pair and check the actual PWM writes."""
from argparse import ArgumentParser
import csv
from itertools import product
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from stage70 import OUT, build
import check_p69 as legacy
from trace62 import decode

TAGS = {'OFF': 'O', 'P': 'P', 'PI': 'I'}


class Client(legacy.Client):
    def __init__(self, case, mode='P'):
        super().__init__(case)
        self.mode = mode

    def message(self, t, x):
        message = super().message(t, x)
        if message.startswith('BV,SPEED,') and self.mode is not None:
            message += ',ctl=' + self.mode
        return message


def table(out, name, rows):
    with (out / f'{name}.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def regression(work):
    # Rerun the original checks against the new pair, adding only ctl=P to
    # their speed selection. Ordinary duty still has no mode or target CPS.
    with TemporaryDirectory() as folder, patch.object(legacy, 'Client', Client):
        legacy.checks(work, Path(folder))
        for name in ('cases.csv', 'checks.txt', 'updates.csv', 'reopen.csv'):
            assert (Path(folder) / name).read_bytes() == (legacy.OUT / name).read_bytes(), name


def drive_rows(lines):
    for line in lines:
        if line.startswith('RX ') and ',DRIVE,' in line:
            _, t, frame = line.split(' ', 2)
            tag, goal, n, kind, *pairs = frame.split(',')
            fields = dict(kv.split('=') for kv in pairs)
            yield int(t), tag, int(goal), int(n), {k: int(v) for k, v in fields.items()}


def verify_run(client, lines, session, arm):
    case, mode = client.case, client.mode
    goal = case.goal
    end = client.states[-1][1]
    assert end['phase'] == 'PASS' and end['index'] == 2
    assert end['ctl'] == mode and end['goal'] == goal and end['updates'] == 7
    assert end['session'] == end['owner'] == session and end['sel'] == 1
    assert end['fresh'] and all(end[k] == 0 for k in ('left', 'right', 'lc', 'rc'))
    assert all(x.get('ctl') == mode and x.get('goal') == goal
               for t, x in client.states if x['owner'])
    assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines) == 1
    assert sum(l.startswith('TX ') and l.endswith(f' ARM,seq={arm}') for l in lines) == 1
    actual = [(int(t), int(l), int(r)) for _, t, l, r in
              (s.split() for s in lines if s.startswith('OUTPUT '))]
    assert actual[0][1:] == (70 * case.sign,) * 2 and actual[-1][1:] == (0, 0)
    # OUTPUT uses the host step. HAL_Delay advances the simulated MCU clock
    # separately. DUTY_POINT carries that clock, including the launch delay.
    first, rest = [int(line.split('t_ms=')[1]) for line in lines
                   if line.startswith('RX ') and 'DUTY_POINT,' in line]
    assert rest - first == 1000 and 0 < actual[-1][0] - actual[0][0] <= 1000
    assert all(l*case.sign > 0 and r*case.sign > 0 for _, l, r in actual[:-1])
    events = []
    total = [0, 0]
    tel = [dict(field.split('=') for field in row.split(',')[1:])
           for row in lines if row.startswith('RX ') and ' TEL,' in row]
    for t, tag, target, n, values in drive_rows(lines):
        assert tag == TAGS[mode] and goal == target and n == len(events)+1
        assert values['arm'] == arm
        tick = values['t_ms']
        if events:
            assert tick - events[-1]['stm_ms'] == 100
        sample, = [v for v in tel if int(v['encoder_t_ms']) == tick]
        assert int(sample['encoder_arm_seq']) == arm and sample['encoder_valid'] == '1'
        lc, rc, lp, rp = [values[k] for k in ('lc', 'rc', 'lp', 'rp')]
        assert tuple(int(sample[k]) for k in ('left_cps','right_cps','left_pwm','right_pwm')) == (lc,rc,lp,rp)
        assert [a[1:] for a in actual if a[0] <= t][-1] == (lp, rp)
        # Independent decimal calculation for the non-saturating test vectors.
        for i, (cps, pm) in enumerate(((lc, lp), (rc, rp))):
            error = abs(goal) - case.sign*cps
            if mode == 'PI':
                total[i] += error
            base = Decimal(legacy.BASE[goal]) / 1000
            p = Decimal('0.1') * error if mode != 'OFF' else 0
            integral = Decimal('0.02') * total[i]
            expected = int((base + p + integral).to_integral_value(rounding=ROUND_HALF_UP))
            assert 0 < expected <= 100 and pm == case.sign*expected, (mode, n, expected, pm)
        events.append(dict(mode=mode, goal_cps=goal, update=n, stm_ms=tick,
                           left_cps=lc, right_cps=rc, left_pm=lp, right_pm=rp))
    assert len(events) == 7
    return events


def exercise(work, out):
    regression(work)
    runs, changes, restarts = [], [], []
    for mode, goal, chunk in product(TAGS, legacy.BASE, (8, 64)):
        case = legacy.Case('change', goal, chunk=chunk)
        client = Client(case, mode)
        lines = client.run(work)
        events = verify_run(client, lines, 1, 73)
        obs, = [json.loads(l[9:]) for l in lines if l.startswith('OBSERVER ')]
        assert obs['ctl'] == mode and obs['goal'] == goal and not obs['ticket']
        trace = decode(obs['t62'])
        assert trace['counts_equal'] and trace['write_to_pair_ms'] < 500
        assert trace['write_to_ack_ms'] <= trace['write_to_off_ms'] < 300
        runs.append(dict(mode=mode, goal=goal, chunk=chunk, verdict=obs['phase'],
                         updates=len(events), quiet_ms=trace['write_to_pair_ms']))
        if chunk == 64:
            changes.extend(events)
    # Compare like with like. The mock encoders are imposed signals in this test.
    for goal in legacy.BASE:
        traces = [[(r['stm_ms'], r['left_cps'], r['right_cps']) for r in changes
                   if r['goal_cps'] == goal and r['mode'] == m] for m in TAGS]
        assert traces[0] == traces[1] == traces[2]
    for a, b, sign in product(TAGS, TAGS, (1, -1)):
        first = Client(legacy.Case('steady', sign*320), a)
        last = Client(legacy.Case('steady', sign*320, at=6260), b)
        lines = first.run(work, last)
        cut = lines.index('REOPEN')
        initial = last.states[0][1]
        assert initial['phase'] == 'READY' and not initial['owner']
        assert not any(k in initial for k in ('ctl', 'goal', 'updates'))
        verify_run(first, lines[:cut], 1, 73)
        verify_run(last, lines[cut:], 2, 4169)
        restarts.append(dict(first=a, second=b, direction=sign, verdict='PASS'))
    faults = []
    for bad in (None, '', '0', 'PID', 'PI,ctl=OFF', 'P,kp=500', 'p'):
        c = Client(legacy.Case('invalid_mode', phase='IDLE'), bad)
        lines = c.run(work)
        assert not any(l.startswith(('TX ', 'OUTPUT ')) for l in lines)
        assert c.states[-1][1]['phase'] == 'READY'
        assert any(l.startswith('ACK ') and not json.loads(l[4:])['accepted'] for l in lines)
        faults.append(dict(mode=repr(bad), test='invalid', verdict='refused', reason='no_uart'))
    for mode in TAGS:
        names = ['release','reselect','no_right','stall','reverse','stop_tel_lost','estop_p','no_keep']
        for case in legacy.cases():
            if case.name not in names:
                continue
            client = Client(case, mode)
            result = legacy.replay(case, client, client.run(work), [])
            faults.append(dict(mode=mode, test=case.name, verdict=case.phase, reason=result['reason']))
    for layer in ('select','start','keep','drive','result'):
        case = legacy.Case('mode_'+layer, phase='ABORTED')
        client = Client(case, 'PI')
        lines = client.run(work)
        end = client.states[-1][1]
        assert end['phase']=='ABORTED' and end['ctl']=='PI'
        assert end['reason']==('stm_rejected' if layer in ('start','keep') else 'speed_tag'), end
        assert end['fresh'] and all(end[k]==0 for k in ('lc','rc','left','right'))
        outputs = [l for l in lines if l.startswith('OUTPUT ')]
        if layer in ('select', 'start'):
            assert not outputs
        if outputs:
            assert outputs[-1].endswith(' 0 0')
        assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines) == 1
        faults.append(dict(mode='PI', test=case.name, verdict=end['phase'], reason=end['reason']))
    out.mkdir(exist_ok=True, parents=True)
    for name, rows in [('modes', runs), ('changes', changes), ('restart', restarts), ('faults', faults)]:
        table(out, name, rows)
    print('70 host pair:', len(runs), 'normal,', len(restarts), 'restart,', len(faults), 'fault cases OK')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='tmr70-') as tmp:
        w = Path(tmp)
        build(w)
        exercise(w, args.out)
