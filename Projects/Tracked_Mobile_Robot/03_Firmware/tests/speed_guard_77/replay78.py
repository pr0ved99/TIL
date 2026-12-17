"""Reproduce the first OFF update on a PC. No port, network or MCU access."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check77 import OUT, Client, build, c, clock_test, digests, legacy, outputs, sources

HERE = OUT.with_name('2026-12-17_sensor_link_78')


def prepare(work):
    src = sources(installed=True)
    assert digests(src) == json.loads((OUT / 'expected.json').read_text())
    build(work, src)
    # Change only arrival of one complete KEEP on the *simulated* ESP->STM wire.
    # Keep the MCU sources, periodic sampling, byte rate and all safety checks intact.
    host = work / 'stm.c'
    anchor = '    q->length=n; q->offset=0; q->since=step; q->delay=delay;'
    host.write_text(c.change(host.read_text(), anchor, anchor + r'''
    if (q==&to_stm && step==1649 && strstr(bytes,"DUTY_KEEP,") &&
        !strncmp(scenario,"first_",6)) {
        q->delay = (unsigned)atoi(scenario+6);
        printf("SCHEDULE %u %u %u\n",step,n,q->delay);
    }'''))
    poll = '            bool sleep = polling && step%20U && count<64U && !select;'
    host.write_text(c.change(host.read_text(), poll, poll + r'''
            if (!strncmp(scenario,"period_",7)) {
                unsigned params = (unsigned)atoi(scenario+7);
                sleep = ((step + params%100U) % (params/100U)) && count<64U;
            }'''))
    clock_test(work)


def run(work, goal, extra_ms):
    # At 115200 bit/s, 8N1, the simulated line starts at t=1649+delay.
    # The controller's first change after startup occurs at t=1698.
    pending = extra_ms in (47, 48)
    phase = 'ABORTED' if pending else 'PASS'
    trial = legacy.Case(f'first_{extra_ms}', goal, chunk=9, phase=phase)
    client = Client(trial, 'OFF')
    lines = client.run(work)
    end = client.states[-1][1]
    writes = outputs(lines)
    schedule, = [line for line in lines if line.startswith('SCHEDULE ')]
    sent, size, delay = map(int, schedule.split()[1:])
    assert sent == 1649 and delay == extra_ms
    assert any(line.startswith(f'TX {sent} O,5,{goal},DUTY_KEEP,') for line in lines)
    arrived = min(size, max(0, (1698 - sent - delay) * 115200 // 10000))
    assert pending == (0 < arrived < size)
    assert (end['ctl'], end['goal'], end['phase']) == ('OFF', goal, phase)
    assert end['fresh'] and all(end[k] == 0 for k in ('lc','rc','left','right'))
    assert writes[0] == (1335,90,90) and writes[-1][1:] == (0,0)
    assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines) == 1
    reports = [l for l in lines if l.startswith('RX ') and 'DRIVE,' in l]
    assert len(reports) == end['updates']
    if pending:
        assert (end['index'], end['reason'], end['updates']) == (1,'rx_update',0)
        assert any('DUTY_ABORT,' in l and 'code=15,sides=0,' in l for l in lines)
        assert f'PENDING step=1698 bytes={arrived}' in lines
        assert writes[1:] == [(1698,0,0)]
    else:
        assert (end['index'], end['reason'], end['updates']) == (2,'',47)
        pm = {300:68,320:70}[goal]
        assert writes[1] == (1698,pm,pm) and len(writes) == 3
    return dict(goal_cps=goal, mode='OFF', delay_ms=delay, keep_bytes=size,
                received_at_first_update=arrived, phase=phase, reason=end['reason'],
                reports=end['updates'], first_update_pwm_pm=writes[1][1],
                final_zero=True)



def check_alignment(work, goal, period, offset):
    # These cases have no added wire delay. The ESP task runs when its read
    # buffer fills or on the chosen periodic tick. This is a schedule model.
    expected = {(13,6), (13,7), (16,11), (16,12), (18,4), (19,8), (19,9)}
    pending = (period,offset) in expected
    phase = 'ABORTED' if pending else 'PASS'
    trial = legacy.Case(f'period_{100*period+offset}', goal, chunk=64, phase=phase)
    client = Client(trial, 'OFF')
    lines = client.run(work)
    end = client.states[-1][1]
    writes = outputs(lines)
    assert end['fresh'] and all(end[k] == 0 for k in ('lc','rc','left','right'))
    assert (end['ctl'],end['goal'],end['phase']) == ('OFF',goal,phase)
    assert writes[0][1:] == (90,90) and writes[-1][1:] == (0,0)
    assert not any(l.startswith('SCHEDULE ') for l in lines)
    assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines) == 1
    update = writes[1][0]
    last = [l for l in lines if l.startswith('TX ') and 'DUTY_KEEP,' in l
            and int(l.split()[1]) <= update][-1]
    keep = int(last.split()[1])
    sent = len(last.split()[2]) + 1
    arrived = min(sent, (update - keep) * 115200 // 10000)
    assert pending == (0 < arrived < sent)
    if pending:
        assert (end['index'],end['reason'],end['updates']) == (1,'rx_update',0)
        assert len(writes) == 2 and f'PENDING step={update} bytes={arrived}' in lines
        assert any('DUTY_ABORT,' in l and 'code=15,sides=0,' in l for l in lines)
        assert not any(l.startswith('RX ') and 'DRIVE,' in l for l in lines)
    else:
        assert (end['index'],end['reason'],end['updates']) == (2,'',47)
        pm = {300:68,320:70}[goal]
        assert writes[1][1:] == (pm,pm) and len(writes) == 3
    return dict(goal_cps=goal, mode='OFF', poll_ms=period, offset_ms=offset,
                start_ms=writes[0][0], last_keep_ms=keep, first_update_ms=update,
                received_at_first_update=arrived, keep_bytes=sent,
                phase=phase, reason=end['reason'], reports=end['updates'],
                first_update_pwm_pm=writes[1][1], final_zero=True)

def write(name, rows):
    with (HERE / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('Verified', len(rows), 'host cases', name)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        prepare(work)
        rows = [run(work, goal, delay) for goal in (300,320)
                for delay in (0,45,46,47,48,49,50)]
        write('offline.csv', rows)
        write('alignment.csv', [check_alignment(work, goal, period, offset)
                                for goal in (300,320) for period in range(9,21)
                                for offset in range(period)])
