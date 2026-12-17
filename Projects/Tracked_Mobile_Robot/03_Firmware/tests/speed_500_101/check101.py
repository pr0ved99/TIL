"""Isolated paired firmware and UI checks. No device, network or MCU tools."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'forward_duty_96'))
from candidate96 import base, installed, OUT as PREV

OUT = PREV.with_name('2026-12-18_sensor_link_101')
Case = base.legacy.Case


class Client(base.Client):
    start = 90

    def message(self, t, x):
        msg = super().message(t, x)
        if abs(self.case.goal) == 500:
            msg = msg.replace(',start=70,', f',start={self.start},')
        return msg


def run(work, name='steady', goal=500, mode='PI', phase='PASS', start=90, chunk=64):
    client = Client(Case(name, goal, chunk=chunk, phase=phase), mode)
    client.start = start
    lines = client.run(work)
    writes = base.test.outputs(lines)
    last = client.states[-1][1]
    assert all(abs(v) <= 100 for _, l, r in writes for v in (l, r))
    if phase == 'IDLE':
        ack = next(json.loads(s[4:]) for s in lines if s.startswith('ACK '))
        assert not ack['accepted'] and not writes
    else:
        assert last['phase'] == phase, (name, last)
        if writes:
            assert writes[-1][1:] == (0,0)
        if phase == 'PASS':
            assert last['fresh'] and last['index'] == 2 and last['updates'] == 47
            assert all(last[k] == 0 for k in ('left','right','lc','rc'))
            assert (last['goal'], last['ctl']) == (goal, mode)
            initial = (90 if goal in (300,320,500) else 70) * (1 if goal > 0 else -1)
            assert writes[0][1:] == (initial,initial)
            first, stop = [int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and 'DUTY_POINT,' in s]
            assert stop-first == 5000 and writes[-1][0]-writes[0][0] <= 5000
            observer, = [json.loads(s[9:]) for s in lines if s.startswith('OBSERVER ')]
            assert observer['phase'] == 'PASS' and 't62' in observer
            if goal == 500:
                verify_pi(lines, client.states, observer)
            else:
                assert 'capL' not in last and 'capR' not in last
    return dict(case=name, mode=mode, goal=goal, start=client.requests[0][1].split('start=')[1].split(',')[0],
                chunk=chunk, result=phase if phase!='IDLE' else 'REJECTED', reason=last['reason'],
                reports=last.get('updates',0), left100=last.get('capL',''), right100=last.get('capR',''),
                writes=len(writes))


def verify_pi(lines, states, observer):
    reports = [s.split(' ',2)[2].split(',') for s in lines if s.startswith('RX ') and ',DRIVE,' in s]
    assert len(reports) == 47
    expected = [(0,0)]
    accum = [0,0]
    for n, fields in enumerate(reports,1):
        assert fields[:5] == ['I','5','500',str(n),'DRIVE']
        nums = {k:int(v) for k,v in (s.split('=') for s in fields[5:])}
        counts = list(expected[-1])
        for i, side in enumerate('lr'):
            error = 500-nums[side+'c']
            # Independent calculation in hundredths of one permille, dt = 0.1s.
            prop = 9000+10*error
            candidate = max(-1000,min(1000,accum[i]+2*error))
            if not (error>0 and prop+candidate>=10000 or error<0 and prop+candidate<50):
                accum[i] = candidate
            duty = min(100,(prop+accum[i]+50)//100)
            assert nums[side+'p'] == duty
            counts[i] += duty == 100
        expected.append(tuple(counts))
    for _, x in [*states, (None,observer)]:
        if x.get('goal') == 500:
            assert (x['capL'],x['capR']) == expected[x['updates']]


def paired(w):
    rows = [run(w,goal=goal,mode=mode) for goal in (280,300,320,-280,-300,-320)
            for mode in ('OFF','P','PI')]
    for mode, goal, start in [('OFF',500,90), ('P',500,90), ('PI',-500,90), ('PI',-500,70),
                              ('PI',500,70), ('PI',500,100), ('PI',500,120),
                              ('PI',499,90), ('PI',501,90), ('PI',321,90)]:
        rows.append(run(w,'invalid500',goal,mode,'IDLE',start))
    for name in ('release','no_right','reverse','late_stall','no_keep','mode_start','mode_keep'):
        rows.append(run(w,name,phase='ABORTED'))
    for name in ('late_estop','stop_tel_lost'):
        rows.append(run(w,name,phase='UNCONFIRMED'))
    for name in ('steady','cap_left','cap_right','at_goal','mixed','recover'):
        for chunk in (64,9):
            rows.append(run(w,name,chunk=chunk))
    return rows


def sensors(w):
    # Override only the mock encoder counters, never the decision logic.
    path = w/'stm.c'
    needle = 'unsigned l=age*30U/100U, r=age*32U/100U;'
    path.write_text(base.c.change(path.read_text(),needle,needle+'''
            if (CASE("cap_left")) r=age*50U/100U;
            if (CASE("cap_right")) l=age*50U/100U;
            if (CASE("at_goal")) l=r=age*50U/100U;
            if (CASE("mixed")) { l=age*53U/100U; r=age*48U/100U; }
            if (CASE("recover") && age>2000) {
                l=600U+(age-2000U)*53U/100U;
                r=640U+(age-2000U)*50U/100U;
            }'''))
    base.old.compile_pair(w)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    OUT.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory() as temp:
        w=Path(temp)
        page=base.prev.build(w,installed())
        sensors(w)
        rows=paired(w)
        base.test.table(OUT,'cases',rows)
        print('Paired fixture checks', len(rows), flush=True)


if __name__ == '__main__':
    main()
