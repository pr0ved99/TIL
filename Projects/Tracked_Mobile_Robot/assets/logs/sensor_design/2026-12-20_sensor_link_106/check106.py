"""ROOM-02 target windows and the existing split PI loss-of-motion guard. PC only."""
import csv
import itertools
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / '03_Firmware/tests/speed_500_101'))
from check101 import base, installed, Client, Case


def route():
    with (HERE.parent / '2026-12-18_sensor_link_103/targets.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['case'] == 'arrive']
    assert len(rows) == 172
    # Zero-order hold at the original command times. Exclude the stop period.
    right = []
    for r in rows:
        assert len(right) == int(r['ms'])
        right.extend([float(r['scaled_R'])] * int(r['duration']))
        assert len(right) == int(r['until'])
    groups = []
    for low, block in itertools.groupby(rows, key=lambda r: float(r['scaled_R']) < 280):
        if not low:
            continue
        group = list(block)
        assert all(float(r['scaled_L']) == 500 for r in group)
        groups.append((group[0]['number'], group[-1]['number'],
                       sum(int(r['duration']) for r in group)))
    assert groups == [('163','165',240), ('167','170',323), ('172','172',67)]
    print('right < 280 CPS (first, last, duration_ms)', groups)
    slowest = min(rows, key=lambda r: float(r['scaled_R']))
    print('minimum CPS, command, duration_ms', slowest['scaled_R'],
          slowest['number'], slowest['duration'])
    counts, t = min((sum(right[i:i+100]) / 1000, i) for i in range(len(right)-99))
    assert t == 13521 and round(counts, 2) == 23.22
    print(f'minimum ideal counts in a complete 100 ms window: {counts:.4f} [{t}, {t+100}) ms')


def bench():
    with TemporaryDirectory() as temp:
        work = Path(temp)
        base.prev.build(work, installed())
        for name, phase, reason, updates in [
            ('steady', 'PASS', '', 47),
            ('no_right', 'ABORTED', 'no_start', 0),
            ('late_stall', 'ABORTED', 'stopped', 40),
        ]:
            client = Client(Case(name, 500, phase=phase), 'PI_PAIR')
            lines = client.run(work)
            end = client.states[-1][1]
            assert (end['phase'], end['reason'], end['updates']) == (phase, reason, updates)
            assert (end['left'], end['right']) == (0, 0)
            if reason:
                assert end['sides'] == 2
            writes = [tuple(map(int, l.split()[1:])) for l in lines if l.startswith('OUTPUT ')]
            assert writes[-1][1:] == (0, 0)
            print(name, phase, reason, updates, 'last PWM', *writes[-1][1:])
            if name == 'late_stall':
                drive = [l for l in lines if ',DRIVE,' in l and l.startswith('RX ')]
                assert 'rc=320,lp=100,rp=80,rg=320' in drive[-2]
                assert 'rc=110,lp=100,rp=100,rg=320' in drive[-1]
                assert writes[-1][0] - writes[-2][0] == 100
                fault = next(l for l in lines if ',DUTY_ABORT,' in l)
                assert writes[-1][0] == int(fault.split()[1])
                tel = next(l for l in lines if 'TEL,t_ms=' + fault.split('t_ms=')[-1] + ',' in l)
                assert 'left_pwm=0,right_pwm=0,left_cps=300,right_cps=0,' in tel
                print(*drive[-2:], fault, tel, sep='\n')


if __name__ == '__main__':
    route()
    bench()
