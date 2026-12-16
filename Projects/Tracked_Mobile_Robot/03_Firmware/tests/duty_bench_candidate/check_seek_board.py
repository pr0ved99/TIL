"""Check the first 40 permille step against captured TEL and the host-built state machine.

The observer gives 100 ms telemetry, not every MCU sample. Use sample-and-hold
at 5 ms, varying the first observation's phase. Commands/permission and timing
between observations are synthetic. No serial, network or target build.
"""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from levels import samples

HERE = Path(__file__).resolve().parent
CORE = HERE.parents[1] / 'stm32_uart_mvp/Core'
BOARD = HERE.parents[2] / 'assets/logs/sensor_design/2026-12-16_sensor_link_54/board'
FIELDS = 'left_pwm right_pwm left_count right_count left_cps right_cps'.split()

HARNESS = r"""
#include "duty_trial.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    int side, n, count[10], cps[10];
    while (scanf("%d%d", &side, &n) == 2) {
        assert((side == 1 || side == 2) && (n == 6 || n == 10));
        for (int i=0; i<n; ++i) assert(scanf("%d%d", count+i, cps+i)==2);
        for (int mode=DUTY_SEEK; mode<=DUTY_SEEK_STEP; ++mode) {
            for (int offset=5; offset<=100; offset+=5) {
                duty_trial_t t={0};
                duty_input_t in={.valid=true,.permitted=true,.arm_seq=1};
                duty_plan_t plan={.mode=mode,.direction=-1,.low=40,.high=100,
                                  .step=1,.target=side};
                assert(duty_trial_begin(&t,&plan,100,&in,0));
                for (int ms=5; ms<=400+n*100; ms+=5) {
                    in.last_cmd_ms=in.sample_ms=ms;
                    if (ms>=400+offset) {
                        int i=(ms-400-offset)/100;
                        assert(i<n);
                        in.count[side-1]=count[i];
                        in.cps[side-1]=cps[i];
                    }
                    int request=duty_trial_update(&t,&in,ms);
                    assert(request==((ms<400 || ms==400+n*100)?0:-40));
                    in.applied[side-1]=request;
                }
                assert(t.phase==DUTY_ABORT && t.fault_sides==(unsigned)side);
                assert(t.reason==(side==1?DUTY_STOPPED:DUTY_UNCONFIRMED));
                assert(!(t.misses[0] || t.misses[1]));
            }
            printf("side=%d mode=%s offsets=20 abort_ms=%d reason=%s misses=0\n",
                   side, mode==DUTY_SEEK?"SEEK":"SSTEP",100*n,
                   side==1?"stopped":"motion_unknown");
        }
    }
}
"""


def extract(folder, number, side, reason):
    path = folder / f'bench{number:02}.jsonl.gz'
    with gzip.open(path, 'rt') as stream:
        pv = [x for _, _, x in map(json.loads, stream)
              if x.get('kind') == 'pv_state' and x['phase'] not in ('WAIT', 'READY')]
    assert len({(x['boot'], x['owner'], x['sel']) for x in pv}) == 1
    assert {x['phase'] for x in pv} == {'RUNNING', 'STOPPING', 'ABORTED'}
    assert {x['index'] for x in pv} == {0, 1}
    assert all(x['target'] == side and x['level'] == (-40 if x['index'] else 0) and int(x['miss'], 16) == 0
               for x in pv)
    assert pv[-1]['reason'] == reason and pv[-1]['sides'] == side
    assert pv[-1]['fresh'] and not any(pv[-1][k] for k in ('left','right','lc','rc'))
    tel = list(samples([path]))
    idx = [i for i, (_, x) in enumerate(tel) if x['left_pwm'] or x['right_pwm']]
    assert idx == list(range(idx[0], idx[-1]+1)) and idx[0] > 0
    assert len(idx) == (6 if side == 1 else 10)
    rows = tel[idx[0]-1:idx[-1]+4]
    active = 'left' if side == 1 else 'right'
    other = 'right' if side == 1 else 'left'
    base = rows[0][1]
    assert len(rows) == len(idx)+4 and base['state'] == 'ARMED'
    for i, (_, x) in enumerate(rows):
        assert x['boot_id'] == pv[-1]['boot'] and x['stm_t_ms'] == base['stm_t_ms'] + 100*i
        assert x['encoder_valid'] and not x['err'] and not x['drop']
        assert x[other+'_pwm'] == x[other+'_cps'] == 0 and x[other+'_count'] == base[other+'_count']
        if 1 <= i <= len(idx):
            assert x['state'] == 'ARMED' and x[active+'_pwm'] == -40
            assert x['encoder_arm_valid'] and x['encoder_arm_seq'] == base['encoder_arm_seq']
        if i > len(idx):
            assert x['state'] == 'DISARMED' and x[active+'_pwm'] == x[active+'_cps'] == 0
    seq = [(int(x[active+'_count']) - int(base[active+'_count']), x[active+'_cps'])
           for _, x in rows[1:len(idx)+1]]
    assert seq[-1] == ((-15, 0) if side == 1 else (-1, 0))
    return active, rows, f'{side} {len(idx)} ' + ' '.join(f'{c} {s}' for c, s in seq)


def main(folder):
    cases = [extract(folder, 2, 1, 'stopped'), extract(folder, 3, 2, 'motion_unknown')]
    with TemporaryDirectory() as tmp:
        binary = Path(tmp) / 'board_replay'
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-I',CORE/'Inc',
                        CORE/'Src/duty_trial.c','-x','c','-','-o',binary],
                       input=HARNESS, text=True, check=True)
        result = subprocess.run([binary], input='\n'.join(c[2] for c in cases)+'\n',
                                capture_output=True, text=True, check=True)
        assert len(result.stdout.splitlines()) == 4
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['track','received','stm_t_ms','state',*FIELDS])
    for name, rows, _ in cases:
        for ts, x in rows:
            writer.writerow([name,ts,x['stm_t_ms'],x['state'],*(x[k] for k in FIELDS)])
    print(result.stdout, file=sys.stderr, end='')


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else BOARD)
