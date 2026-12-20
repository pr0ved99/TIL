"""Offline comparison of the two 400 CPS A captures. No board I/O."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import recover, require

REV = '3f74b30056c79320953cbae3ccf33e5caab91d09'
NATIVE = r"""
#include "speed_controller.c"
#include <stdio.h>
int main(void) {
    speed_control_t ctl = {.mode = SPEED_MODE_PI};
    const ground_profile_t turn = {.turn='A', .seconds=5, .cps=400, .limit=2100};
    const int ls = ground_sign(turn,0), rs = ground_sign(turn,1);
    int l, r;
    while (scanf("%d%d", &l, &r) == 2) {
        speed_result_t out = apply_common_target(&ctl, 400, ls*l, rs*r, 100U, 100U,
            (speed_result_t){.status = SPEED_LOOP_COMPUTED});
        if (out.status != SPEED_LOOP_COMPUTED) return 1;
        printf("%d %d %d %d\n", ls*out.pm[0],rs*out.pm[1],(int)ctl.integral[0],(int)ctl.integral[1]);
    }
    return !feof(stdin);
}
"""

def host_pi(tmp):
    core = Path('stm32_uart_mvp/Core')
    for rel in ('shared/ground_pi.def', 'shared/ground_pi.h', 'shared/speed_modes.h',
                core/'Inc/duty_trial.h', core/'Inc/speed_controller.h', core/'Src/speed_controller.c'):
        data = subprocess.check_output(['git','show',f'{REV}:./{rel}'], cwd=ROOT/'03_Firmware')
        (tmp/rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp/rel).write_bytes(data)
    (tmp/'main.h').write_text('#define TMR_DUTY_BENCH_ENABLED 1U\n')
    (tmp/'audit.c').write_text(NATIVE)
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-I.', '-I'+str(core/'Inc'),
                    '-I'+str(core/'Src'), 'audit.c','-o','audit'],cwd=tmp,check=True)
    return tmp/'audit'

def read(path, pi):
    log = json.loads(path.read_bytes())
    m, rows = recover(log)
    require((m['ui'],m['motion'],m['surface'],m['goal'],m['seconds'],m['limit']) ==
            (145,'A','air',400,5,2100), 'wrong setting')
    require(m['terminal']=='ABORTED' and m['reason']=='ground_skew' and m['sides']==2
            and m['final_zero_confirmed'], 'unexpected result')
    require(rows and all(b[0]-a[0]==100 for a,b in zip(rows,rows[1:])), 'PI cadence')
    stream = ''.join(f'{l} {r}\n' for _,_,l,r,_,_ in rows)
    calculated = subprocess.check_output([pi],text=True,input=stream).splitlines()
    require(len(calculated)==len(rows),'incomplete replay')
    for row, line in zip(rows,calculated):
        require(list(map(int,line.split()[:2]))==list(row[4:]), 'PI output mismatch')
    tel = {a['tel_count']:a for _,a in log['telemetry']}
    by_ms = {}
    for a in tel.values():
        require(a['boot_id']==m['boot'] and a['encoder_valid'] and a['stm_connected']
                and not a['stm_stale'], 'invalid telemetry')
        by_ms[a['encoder_t_ms']-m['first_ms']] = a
    start = [a for dt,a in by_ms.items() if dt<0]
    def counts(a):
        return int(a['left_count']),int(a['right_count'])
    require(len({counts(a) for a in start})==1 and all(a['left_pwm']==a['right_pwm']==0
            for a in start), 'unstable origin')
    l0,r0 = counts(start[-1])
    timeline = {}
    for dt,a in by_ms.items():
        if dt<0: continue
        l,r = counts(a)
        pwm = (a['left_pwm'],a['right_pwm'])
        if any(pwm):
            require(a['encoder_arm_seq']==m['arm'] and -100<=pwm[0]<0<pwm[1]<=100, 'drive')
        timeline[dt] = (l0-l,r-r0,r-r0-(l0-l),*pwm,a['left_cps'],a['right_cps'],a['err'])
    first = rows[0][0]
    begin = first-300
    require(begin==min(timeline) and timeline[begin][3:5]==(-90,90), 'startup interval')
    speed = [(timeline[first][i]-timeline[begin][i])*1000//300 for i in (0,1)]
    zero = next(ms for ms, t in timeline.items() if t[3:5]==(0,0))
    print(path.name, 'first 300 ms after first active sample',speed,'CPS',
          'first PI',first,timeline[first][:3], 'first zero PWM',zero,timeline[zero][:3],
          'PI matches',len(rows),'of',len(rows))
    return timeline

if __name__ == '__main__':
    prefix = 'ground119-air-A-400cps-5s-2100ct-3809526009-'
    with TemporaryDirectory() as folder:
        pi = host_pi(Path(folder))
        old = read(HERE.with_name('2026-12-21_sensor_link_147')/(prefix+'2-1.json'),pi)
        new = read(HERE/(prefix+'6-1.json'),pi)
    with (HERE/'timeline.csv').open('w') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow('encoder_ms,travel_L,travel_R,right_lead,pwm_L,pwm_R,cps_L,cps_R,err'.split(','))
        w.writerows((ms,*v) for ms,v in new.items())
