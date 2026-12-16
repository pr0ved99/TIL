"""Run isolated, deterministic WebSocket → ESP → STM → ESP trials on Linux."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Timer

from stage69 import HERE, build
from trace62 import decode

OUT = HERE.parents[2] / 'assets/logs/sensor_design/2026-12-17_sensor_link_69'
BASE = {280: 66323, 300: 68349, 320: 70376, -280: 68228, -300: 70531, -320: 72833}
ZERO = (0, 0)
DENY = {
    'zero': ('cps=320', 'cps=0'), 'unsupported': ('cps=320', 'cps=301'),
    'too_high': ('cps=320', 'cps=321'), 'negative': ('cps=320', 'cps=-320'),
    'overflow': ('cps=320', 'cps=4294967616'), 'sign': (',d=F', ',d=L'),
    'extra_gain': ('cps=320', 'cps=320,kp=500'), 'one_side': ('BV,SPEED', 'BV,LEFT'),
    'wrong_boot': ('b=123', 'b=124'), 'wrong_session': ('s=1', 's=2'),
    'zero_request': ('q=1', 'q=0'), 'wrong_ticket': ('k=2', 'k=98')
}
BEFORE_OUTPUT = set('select_goal strip_select different_start plain_start direction left level '
                    'start_arm start_ack_plain start_ack_goal'.split())


@dataclass(frozen=True)
class Case:
    name: str
    goal: int = 320
    at: int = 860
    chunk: int = 64
    phase: str = 'PASS'
    reason: str = ''

    @property
    def fixed(self):
        return self.name in ('control', 'fixed')

    @property
    def sign(self):
        return 1 if self.goal > 0 else -1


def cases():
    for goal in BASE:
        for at in range(860, 1101, 60):
            for chunk in (64, 8):
                yield Case('steady', goal, at, chunk)
    for sign in (1, -1):
        yield Case('change', sign*320)
        for name in ('fixed', 'control'):
            yield Case(name, sign*70)
    for name in DENY:
        yield Case(name, phase='IDLE')
    faults = {
        'speed_tag': 'select_goal strip_select drop_last repeat_report report_goal '
                     'report_sequence result_goal start_ack_plain start_ack_goal',
        'stm_rejected': 'different_start plain_start direction left level start_arm plain_keep keep_goal',
        'ack_timeout': 'no_keep',
        'bad_tel': 'drop_report report_mismatch report_cps tel_mismatch',
        'speed_report': 'report_arm report_sign report_cap report_duplicate report_tick missing_tel',
        'no_speed_report': 'missing_last_tel', 'no_result': 'result_lost',
        'result_mismatch': 'result_arm', 'no_start': 'no_right',
        'stopped': 'stall', 'reverse': 'reverse', 'released': 'release',
        'hold_timeout': 'stop_hold_lost', 'owner_closed': 'repeat_q stale_selection reselect',
    }
    for reason, names in faults.items():
        for name in names.split():
            yield Case(name, phase='ABORTED', reason=reason)
    for name in ('stop_ack_lost', 'stop_tel_lost', 'estop_p'):
        yield Case(name, phase='UNCONFIRMED',
                   reason='stm_rejected' if name == 'estop_p' else 'stop_timeout')


class Client:
    """Act only on the previous snapshot from the native WebSocket handler."""
    def __init__(self, case):
        self.case = case
        self.requests = []
        self.states = []
        self.released = False

    def message(self, t, x):
        self.states.append((t, x))
        case = self.case
        seq = len(self.requests)+1
        session = f'b={x["boot"]},s={x["session"]},q={seq}'
        ticket = f'{session},k={x["ticket"]}'
        if t == case.at:
            assert x['phase'] == 'READY' and x['ticket'] and seq == 1
            d = 'F' if case.sign > 0 else 'R'
            if case.fixed:
                return f'BV,SELECT,{ticket},m=DOWN,d={d},lo=70,hi=70,step=1'
            msg = f'BV,SPEED,{ticket},d={d},cps={abs(case.goal)}'
            if case.name in DENY:
                old, new = DENY[case.name]
                assert old in msg
                return msg.replace(old, new)
            return msg
        if not self.requests or self.released or x['phase'] not in ('RUNNING', 'STOPPING'):
            return ''
        if case.name == 'release' and x.get('updates'):
            self.released = True
            return f'BV,RELEASE,{session},sel={x["sel"]}'
        if case.name == 'stop_hold_lost' and x['phase'] == 'STOPPING':
            return ''
        if t-self.requests[-1][0] >= 120 and x['ticket']:
            msg = f'BV,HOLD,{ticket},sel={x["sel"]}'
            if x.get('updates'):
                if case.name == 'repeat_q':
                    return self.requests[-1][1]
                if case.name == 'stale_selection':
                    return msg.replace('sel=1', 'sel=2')
                if case.name == 'reselect':
                    return f'BV,SPEED,{ticket},d=F,cps=300'
            return msg
        return ''

    def run(self, w, again=None):
        c = self.case
        exe = 'control' if c.name == 'control' else 'pair'
        args = [w/exe, 'next_run' if again else c.name, 1, c.sign, 70, 70, 1, c.at,
                c.chunk, c.phase, 10000 if again else 4600, 0]
        active = self
        lines = []
        with subprocess.Popen(list(map(str, args)), cwd=w, text=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
            timer = Timer(10, proc.kill)
            timer.start()
            try:
                for line in proc.stdout:
                    lines.append(line.rstrip())
                    if line.startswith('STATE '):
                        _, t, state = line.split(' ', 2)
                        if again and int(t) == 6020:
                            active = again
                            lines.append('REOPEN')
                            proc.stdin.write('@reopen\n\n')
                            proc.stdin.flush()
                            continue
                        msg = active.message(int(t), json.loads(state))
                        if msg:
                            active.requests.append((int(t), msg))
                            lines.append('WEB ' + t + ' ' + msg)
                        proc.stdin.write((msg + '\n' if msg else '') + '\n')
                        proc.stdin.flush()
                assert proc.wait() == 0, lines[-3:]
            finally:
                timer.cancel()
                if proc.poll() is None:
                    proc.kill()
        return lines


def expected(goal, cps):
    # Independent arithmetic in milli-permille, integer rounding after correction.
    sign = 1 if goal > 0 else -1
    return sign * min(100, (BASE[goal] + 100*(abs(goal)-sign*cps) + 500)//1000)


def replay(c, client, lines, events):
    """Cross-check committed registers, DRIVE, TEL and the two WebSocket snapshots."""
    owner = client.states[-1][1]
    acks = [json.loads(l[4:]) for l in lines if l.startswith('ACK ')]
    assert len(acks) == len(client.requests) > 0
    assert acks[0]['accepted'] == (c.phase != 'IDLE')
    assert owner['phase'] == ('READY' if c.phase == 'IDLE' else c.phase)
    assert owner['reason'] == c.reason, (owner['reason'], c.reason)
    assert lines[-1].split()[1] == c.phase
    assert all(x['boot'] == 123 and x['session'] == 1 for t, x in client.states)
    if c.name in ('repeat_q', 'stale_selection', 'reselect'):
        assert not acks[-1]['accepted']
    if c.name == 'release':
        assert client.released and acks[-1]['accepted']
    if c.phase == 'PASS':
        assert all(a['accepted'] and a['q'] == i and a['session'] == 1 and
                   a['boot'] == 123 for i, a in enumerate(acks, 1))
        assert owner['index'] == 2 and owner['proposed'] == c.sign*70
    else:
        assert not owner['proposed']
    if c.name in ('stall', 'no_right', 'reverse'):
        assert owner['sides'] == 2
    raw = [l.split() for l in lines if l.startswith('OUTPUT ')]
    outputs = [(int(row[1]), (int(row[2]), int(row[-1]))) for row in raw]
    tx = [l.split(' ', 2)[2] for l in lines if l.startswith('TX ')]
    rx = [l.split(' ', 2)[2] for l in lines if l.startswith('RX ')]
    proof = {}
    if c.name != 'control':
        observer, = [json.loads(l[9:]) for l in lines if l.startswith('OBSERVER ')]
        assert observer['session'] != owner['session'] and not observer['ticket']
        for key in ('phase', 'boot', 'owner', 'sel', 'reason', 'sides', 'goal', 'updates'):
            assert owner.get(key) == observer.get(key), key
        assert 't62' not in owner
        if c.phase == 'IDLE':
            assert not tx and 't62' not in observer and 'goal' not in observer
        else:
            assert owner['sel'] == 1 and owner['owner'] == 1 and owner['target'] == 0
            assert tx[-1].startswith('DISARM,') and sum(t.startswith('DISARM,') for t in tx) == 1
            proof = decode(observer['t62'])
            assert proof['arm_seq'] == 73 and not proof['invalid'] and not proof['skipped']
            if c.phase == 'UNCONFIRMED':
                assert proof['write_to_pair_ms'] is None
            else:
                assert proof['counts_equal'] and proof['write_to_pair_ms'] < 500
                assert proof['write_to_ack_ms'] <= proof['write_to_off_ms'] < 300
            if not c.fixed:
                assert owner['goal'] == c.goal
                assert all(x['goal'] == c.goal and x['owner'] == x['sel'] == 1
                           for t, x in client.states if x['owner'])
    if c.phase != 'UNCONFIRMED':
        assert owner['fresh'] and all(owner[k] == 0 for k in ('left','right','lc','rc'))
    if c.name in BEFORE_OUTPUT or c.phase == 'IDLE':
        assert not outputs
    else:
        assert outputs[0][1] == (70*c.sign,)*2 and outputs[-1][1] == ZERO
        assert all(l*c.sign > 0 and r*c.sign > 0 for _, (l,r) in outputs[:-1])
    if c.fixed:
        assert len(outputs) == 2 and 'goal' not in owner and 'updates' not in owner
        assert not any(line.startswith('P,') for line in tx+rx)
    elif c.phase == 'PASS':
        assert tx[0] == f'P,{c.goal},DUTY_LIFTED,seq=72,arm=73'
        assert tx[1] == 'ARM,seq=73' and tx[2].startswith('CMD,seq=74,vx_mmps=0,w_mradps=0,')
        assert tx[3].startswith(f'P,{c.goal},DUTY_START,seq=75,arm=73,')
        assert all(t.startswith(f'P,{c.goal},DUTY_KEEP,') for t in tx[4:-1])
        assert all(len(t)+1 < 96 for t in tx)
        stm = [r for r in rx if r.startswith('P,')]
        assert all(r.startswith(f'P,{c.goal},') for r in stm)
        assert sum('DUTY_RESULT,' in r for r in stm) == 1
        assert stm[-1].startswith(f'P,{c.goal},7,DUTY_RESULT,arm=73,')
        first, stop = [int(r.split('t_ms=')[1]) for r in stm if 'DUTY_POINT,' in r]
        assert stop-first == 1000
        tel = [dict(kv.split('=', 1) for kv in r.split(',')[1:]) for r in rx if r.startswith('TEL,')]
        drives = [l.split(' ', 2) for l in lines if l.startswith('RX ') and 'DRIVE,' in l]
        assert len(drives) == owner['updates'] == 7
        assert any(x['phase'] == 'RUNNING' and x.get('updates') and
                   x['left'] != x['right'] for _, x in client.states)
        ticks = []
        for i, (_, t, report) in enumerate(drives, 1):
            m = re.fullmatch(fr'P,{c.goal},{i},DRIVE,arm=73,lc=(-?\d+),rc=(-?\d+),'
                             r'lp=(-?\d+),rp=(-?\d+),t_ms=(\d+)', report)
            assert m, report
            lc, rc, lp, rp, tick = map(int, m.groups())
            assert (lp, rp) == (expected(c.goal, lc), expected(c.goal, rc))
            assert (lp, rp) == [v for when, v in outputs if when <= int(t)][-1]
            sample, = [r for r in tel if int(r['encoder_t_ms']) == tick]
            assert sample['encoder_arm_seq'] == '73' and sample['encoder_valid'] == '1'
            assert tuple(int(sample[k]) for k in ('left_cps','right_cps','left_pwm','right_pwm')) == (lc,rc,lp,rp)
            assert 300 <= tick-first < 1000 and (not ticks or tick-ticks[-1] == 100)
            ticks.append(tick)
            if c.name == 'change':
                events.append(dict(goal_cps=c.goal, update=i, stm_ms=tick, since_start_ms=tick-first,
                                   lc=lc, rc=rc, left_pm=lp, right_pm=rp))
        if c.name == 'change':
            assert (lc,rc) == (360*c.sign,260*c.sign) and lp*c.sign < rp*c.sign
    return dict(case=c.name, requested_cps='' if c.fixed or c.phase=='IDLE' else c.goal,
                direction=c.sign, select_ms=c.at, chunk_bytes=c.chunk, verdict=c.phase,
                reason=c.reason, sides=owner['sides'], updates=owner.get('updates',''),
                output_started=int(bool(outputs)), stop_ack_ms=proof.get('write_to_ack_ms'),
                off_ms=proof.get('write_to_off_ms'), pair_ms=proof.get('write_to_pair_ms'))


def reopen(w):
    """Keep both native devices alive while closing the finished socket."""
    rows = []
    for a, b in [(320, 280), (320, 70), (70, 320)]:
        for sign in (1, -1):
            first = Client(Case('fixed' if a == 70 else 'steady', a*sign))
            second = Client(Case('fixed' if b == 70 else 'steady', b*sign, 6260))
            lines = first.run(w, second)
            cut = lines.index('REOPEN')
            initial = second.states[0][1]
            assert initial['phase'] == 'READY' and not initial['owner'] and not initial['sel']
            assert 'goal' not in initial and 'updates' not in initial
            for client, part, session, arm in [(first, lines[:cut], 1, 73), (second, lines[cut:], 2, 4169)]:
                c = client.case
                end = client.states[-1][1]
                assert end['phase'] == 'PASS' and end['owner'] == end['session'] == session
                assert end['boot'] == 123 and end['sel'] == 1 and end['index'] == 2
                assert end['fresh'] and all(end[k] == 0 for k in ('left','right','lc','rc'))
                assert end['proposed'] == 70*sign
                assert sum(l.startswith('TX ') and 'DISARM,' in l for l in part) == 1
                assert sum(l.startswith('TX ') and l.endswith(f' ARM,seq={arm}') for l in part) == 1
                reports = [l.split(' ', 2)[2] for l in part if l.startswith('RX ') and 'DRIVE,' in l]
                assert sum('DUTY_RESULT,' in l for l in part) == 1
                if c.fixed:
                    assert not reports and 'goal' not in end and 'updates' not in end
                    assert not any(l.split(' ',2)[2].startswith('P,') for l in part if l.startswith(('RX ', 'TX ')))
                else:
                    assert end['goal'] == c.goal and end['updates'] == len(reports) == 7
                    for i, report in enumerate(reports, 1):
                        assert report.startswith(f'P,{c.goal},{i},DRIVE,arm={arm},')
                actual = [tuple(map(int, l.split()[2:])) for l in part if l.startswith('OUTPUT ')]
                plan = [(sign*70, sign*70)]
                if not c.fixed:
                    plan.append((expected(c.goal,sign*300), expected(c.goal,sign*320)))
                assert actual == plan+[ZERO], (actual, plan)
            observer, = [json.loads(l[9:]) for l in lines if l.startswith('OBSERVER ')]
            trace = decode(observer['t62'])
            assert observer['owner'] == 2 and trace['arm_seq'] == 4169 and trace['counts_equal']
            rows.append(dict(direction=sign, first='70pm' if a==70 else f'{a}cps',
                             second='70pm' if b==70 else f'{b}cps', first_arm=73, second_arm=4169,
                             new_owner=observer['owner'], new_goal=observer.get('goal'),
                             new_updates=observer.get('updates'), left_pm=plan[-1][0],
                             right_pm=plan[-1][1], verdict=observer['phase']))
    return rows


def checks(w, out):
    rows, events, sample = [], [], []
    for c in cases():
        client = Client(c)
        try:
            lines = client.run(w)
            rows.append(replay(c, client, lines, events))
        except Exception as error:
            raise RuntimeError(c) from error
        if c.name == 'change' and c.goal > 0:
            sample = lines
    follow = reopen(w)
    out.mkdir(exist_ok=True, parents=True)
    for name, data in [('cases', rows), ('updates', events), ('reopen', follow)]:
        with (out / f'{name}.csv').open('w', newline='', encoding='utf8') as f:
            writer = csv.DictWriter(f, fieldnames=data[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
    (out / 'example.log').write_text('\n'.join(sample)+'\n')
    totals = Counter(r['verdict'] for r in rows)
    good = [r for r in rows if r['requested_cps'] and r['verdict'] == 'PASS']
    text = (f'Host pair only, GCC C11 + UBSan. Expected outcomes matched: {len(rows)}/{len(rows)}\n'
            f'P trials completed: {len(good)}, matched DRIVE/TEL pairs: {sum(r["updates"] for r in good)}\n'
            f'Fixed duty controls completed: {totals["PASS"]-len(good)}\n'
            f'Refused before UART: {totals["IDLE"]}, stopped after cancellation: {totals["ABORTED"]}, '
            f'stop unconfirmed: {totals["UNCONFIRMED"]}\n'
            f'Additional two-run sequences, no reboot: {len(follow)}/{len(follow)}\n'
            'Synthetic counters and time. No sockets, devices, MCU builds or firmware writes.\n')
    (out / 'checks.txt').write_text(text)
    print(text, end='')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without Python optimization to enable assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    out = parser.parse_args().out
    with TemporaryDirectory(prefix='tmr69-') as temp:
        work = Path(temp)
        build(work)
        checks(work, out)
