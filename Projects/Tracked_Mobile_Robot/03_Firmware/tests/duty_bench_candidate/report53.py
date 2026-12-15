"""Recompute SENSOR-LINK-53 evidence from saved telemetry. No board access."""
import gzip
import json
from pathlib import Path
import subprocess
import sys

from levels import samples
from track_levels import summarize
from track_stop import stop_rows

HERE = Path(__file__).resolve().parent
LOG = HERE.parents[2] / 'assets/logs/sensor_design'
D = LOG / '2026-12-16_sensor_link_53'
P = LOG / '2026-12-16_sensor_link_52'


def generate(name, script, *args):
    result = subprocess.run([sys.executable, '-B', HERE / script, *args], check=True,
                            stdout=subprocess.PIPE)
    (D / name).write_bytes(result.stdout)


def raw(n):
    return D / f'run{n}.jsonl.gz'


def check(n, track, mode, start, end, fail, reason, terminal):
    path = raw(n)
    levels = list(summarize(path, mode))
    signed_step = -1 if start > 0 else 1
    values = [i['duty_pm'] for i in levels if i['valid_full_step']]
    assert values == list(range(start, end + signed_step, signed_step)), (n, values)
    assert all(i['track'] == track and i['continuous'] for i in levels)
    assert levels[-1]['duty_pm'] == fail and not levels[-1]['valid_full_step']
    if mode == 'RDOWN':
        assert all(i['from_rest'] for i in levels)
    frames = list(samples([path]))
    arm = levels[-1]['arm']
    stop = list(stop_rows(path))
    assert all(r[1:3] == (terminal, reason) for r in stop)
    moving = [x for t,x in frames if x['encoder_arm_seq']==arm and x['state']=='ARMED']
    assert moving and all(x['encoder_arm_valid'] and x['encoder_valid'] for x in moving)
    assert all(b['stm_t_ms'] - a['stm_t_ms']==100 for a,b in zip(moving,moving[1:]))
    if track != 'both':
        idle = 'left' if track == 'right' else 'right'
        assert all(x[idle+'_pwm']==0 and x[idle+'_cps']==0 for x in moving)
        assert len({x[idle+'_count'] for x in moving}) == 1
    disarmed = [r for r in stop if r[10]=='DISARMED' and r[7]>=0]
    assert disarmed and all(r[12:14]==(0,0) for r in disarmed)
    zero = next(r for r in disarmed if r[14:16]==(0,0))
    print(n, track, mode, start, end, len(values), fail, reason, terminal,
          'first_disarmed_zero_rx_ms',zero[7])


def main():
    generate('paired.csv','track_levels.py',*(f'{m}={P}/live{suffix}.jsonl.gz' for m,suffix in
             [('UP',''),('DOWN','2'),('RESTART','3'),('UP','8'),('RESTART','10')]),
             f'DOWN={raw("01")}')
    generate('stop.csv','track_stop.py',*(raw(n) for n in
             '01 02 03 04b 05 05b 06 07 08 09 11 13 14 15 16'.split()))
    specs = [
        ('01','both','DOWN',-80,-51,-50,'stopped','UNCONFIRMED'),
        ('02','left','DOWN',-65,-55,-54,'stopped','ABORTED'),
        ('03','right','DOWN',-65,-53,-52,'stopped','UNCONFIRMED'),
        ('04b','left','RDOWN',-65,-56,-55,'no_start','ABORTED'),
        ('05b','right','RDOWN',-65,-60,-59,'no_start','ABORTED'),
        ('06','left','RDOWN',65,59,58,'no_start','ABORTED'),
        ('08','right','RDOWN',65,60,59,'no_start','ABORTED'),
        ('13','left','DOWN',98,50,49,'motion_unknown','ABORTED'),
        ('14','right','DOWN',100,53,52,'stopped','UNCONFIRMED'),
        ('16','left','RDOWN',100,48,47,'no_start','ABORTED')]
    for spec in specs:
        check(*spec)
    generate('single.csv','track_levels.py',*(f'{s[2]}={raw(s[0])}' for s in specs[1:-1]))
    generate('left100.csv','track_levels.py',f'RDOWN={raw("16")}')
    generate('other.csv','track_levels.py',f'UNKNOWN={raw("07")}',f'DOWN={raw("09")}',
             f'UNKNOWN={raw("11")}')
    generate('equal_duty.csv','track_compare.py',D/'paired.csv',D/'single.csv')
    for n in ('05','15'):
        data = list(samples([raw(n)]))
        assert not any(x['left_pwm'] or x['right_pwm'] for _,x in data)
        i, = [i for i,(_,x) in enumerate(data) if x['state']=='ARMED' and not x['encoder_valid']]
        t,x = data[i]
        y = data[i+1][1]
        assert y['encoder_valid'] and y['encoder_arm_seq']==x['last_seq']
        print(n,t,'invalid_encoder, zero PWM, valid after',y['stm_t_ms']-x['stm_t_ms'],'ms')
    for n in ('07','09'):
        x, = list(summarize(raw(n),'UNKNOWN'))
        assert x['left_count_delta']==0 and x['samples']==5
    for n in ('10','17'):
        assert not any(x['left_pwm'] or x['right_pwm'] for _,x in samples([raw(n)]))
    last = list(samples([raw('16')]))[-1][1]
    after = list(samples([raw('17')]))
    keys = ('boot_id', 'last_seq', 'encoder_arm_seq', 'left_count', 'right_count')
    assert all(all(last[key] == row[key] for key in keys) for _, row in after)
    assert all(row['state'] != 'ARMED' and row['left_cps'] == row['right_cps'] == 0
               for _, row in after)
    with gzip.open(raw('17'), 'rt') as src:
        states = [r for _, _, r in map(json.loads, src) if r.get('kind') == 'pv_state']
    assert states and {r['phase'] for r in states} == {'READY', 'WAIT'}
    print('17', len(after), 'distinct reports, no new ARM or counts,',
          len(states), 'preview states, READY/WAIT only')
    for n in ('01', '03', '11', '14'):
        rows = list(stop_rows(raw(n)))
        assert rows[0][1] == 'UNCONFIRMED'
        zero = next(r for r in rows if r[7] >= 0 and r[10] == 'DISARMED'
                    and r[12:16] == (0, 0, 0, 0))
        assert zero[7] > rows[0][5]
        print(n, 'unconfirmed at', rows[0][5], 'ms, zero at', zero[7], 'ms PC')
    t,x = after[-1]
    assert x['reason']=='ESTOP_ACTIVE' and x['left_cps']==x['right_cps']==0
    print('final',t,x['reason'],'both PWM/CPS 0')


if __name__ == '__main__':
    main()
