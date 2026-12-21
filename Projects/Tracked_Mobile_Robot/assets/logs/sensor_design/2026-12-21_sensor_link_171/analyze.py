"""Read saved SENSOR-LINK 169 UI captures. No device access."""
import csv
import json
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/'05_ROS2_Integration/bench/nav2_first_goal'))
sys.path.insert(0, str(HERE.with_name('2026-12-21_sensor_link_158')))
from ground119 import recover, require, directions, metrics
from model import Proposal, update


def audit(path):
    data = json.loads(path.read_bytes())
    m, rows = recover(data)
    n, turn = m['session'], m['motion']
    ls, rs = directions(turn)
    require((m['ui'], m['boot'], m['selection'], m['surface'], turn, m['liftedTurn'], m['goal'],
             m['seconds'], m['limit'], m['startPm'], m['launch']) ==
            (169, 1864872215, 1, 'air', 'D' if n <= 5 else 'A', False, 400, 5, 2100,
             100, [100*ls, 100*rs]), 'wrong trial')
    end = data['states'][-1][1]
    reason = {3:'released', 7:'invalid_encoder'}.get(n)
    require(m['terminal'] == ('ABORTED' if reason else 'PASS') and m['reason'] == reason and
            m['final_zero_confirmed'] and data['result']['verified'], 'verdict')
    require(end['index'] == (0 if n==7 else 2) and end['updates'] == len(rows) ==
            (0 if n==7 else 47), 'transition or rows')
    by_id = {}
    for _, x in data['telemetry']:
        require(not x['stm_stale'] and x['stm_connected'] and x['drop']==x['err']==0, 'UART')
        sample = {k:x[k] for k in ('tel_count','stm_t_ms','encoder_t_ms','state','last_seq',
                  'encoder_valid','encoder_arm_valid','encoder_arm_seq','left_count','right_count',
                  'left_pwm','right_pwm','left_cps','right_cps')}
        require(by_id.setdefault(x['tel_count'], sample) == sample, 'duplicate')
    tel = list(by_id.values())
    raw = lambda x: (int(x['left_count']), int(x['right_count']))
    pwm = lambda x: (x['left_pwm'], x['right_pwm'])
    initial, final = raw(tel[0]), raw(tel[-1])
    arm = next(x for x in tel if x['state']=='ARMED')
    trace = []
    for x in tel:
        l,r = raw(x)
        l,r = ls*(l-initial[0]),rs*(r-initial[1])
        trace.append(dict(session=n, **x, travel_L=l, travel_R=r, gap=l-r))
    require(all(pwm(x)==(0,0) and x['left_cps']==x['right_cps']==0 and raw(x)==final
                for x in tel[-2:]), 'end state')
    gap = max(abs(x['gap']) for x in trace)
    stats = dict(session=n, turn=turn, result=m['terminal'], reason=reason or '',
                 first_arm_sample_age_ms=arm['stm_t_ms']-arm['encoder_t_ms'],
                 first_arm_valid=arm['encoder_valid'], reports=len(rows), max_abs_gap=gap,
                 final_L=trace[-1]['travel_L'], final_R=trace[-1]['travel_R'], final_gap=trace[-1]['gap'],
                 cap_L=end['capL'], cap_R=end['capR'], file=path.name)
    if n==7:
        require(len(tel)==4 and tel[1]==arm and not arm['encoder_valid'] and
                not arm['encoder_arm_valid'] and arm['encoder_arm_seq']==0, 'invalid ARM')
        require(tel[2]['encoder_valid'] and tel[2]['encoder_arm_valid'] and
                tel[2]['encoder_arm_seq']==arm['last_seq'] and
                tel[2]['stm_t_ms']-arm['stm_t_ms']==100, 'recovery')
        require(all(raw(x)==initial and pwm(x)==(0,0) and not x['left_cps'] and
                    not x['right_cps'] for x in tel), 'unexpected output')
        return stats,trace,initial,final
    samples = {x['encoder_t_ms']-m['first_ms']:x for x in trace}
    require(all(x['encoder_valid'] for x in trace), 'invalid encoder')
    require(all(raw(x)==initial and pwm(x)==(0,0) for t,x in samples.items() if t<0), 'baseline')
    active = [t for t,x in samples.items() if any(pwm(x))]
    off = min(t for t,x in samples.items() if t>min(active) and not any(pwm(x)))
    first = rows[0][0]
    require(0<=min(active)<first and 5000<=off<5200 and max(active)<off, 'output interval')
    require(all(pwm(samples[t])==(100*ls,100*rs) for t in active if t<first), 'launch')
    require(all(0 < ls*samples[t]['left_pwm'] <= 100 and 0 < rs*samples[t]['right_pwm'] <= 100 and
                samples[t]['encoder_arm_seq']==m['arm'] for t in active), 'direction')
    integrals = (0,0)
    caps = [0,0]
    for i,(t, applied, lc, rc, lp, rp) in enumerate(rows):
        x = samples[t]
        require(t==first+i*100 and (lc,rc)==(x['left_cps'],x['right_cps']), 'speed window')
        if i:
            l,r = raw(x)
            p,q = raw(samples[t-100])
            require((lc,rc)==(10*(l-p),10*(r-q)), 'CPS vs counts')
        command,integrals = update(turn, integrals, (x['travel_L'],x['travel_R']), (lc,rc),100,Proposal())
        require(command==(lp,rp), 'PI replay')
        for side in (0,1):
            caps[side] += abs(command[side]) == 100
    require(caps==[end['capL'],end['capR']], 'saturation counters')
    if n==3:
        release = next(t for t,x in data['states'] if x['reason']=='released')
        require(any(t<release and x['phase']=='RUNNING' and x['fresh'] and x['updates']==47 and
                    x['index']==2 and x['left']==x['right']==x['lc']==x['rc']==0
                    for t,x in data['states']), 'release order')
    speed = metrics(rows,400,turn)['mean_cps']
    stats.update(first_pi_ms=first, first_pi_gap=samples[first]['gap'], first_zero_pwm_ms=off,
                 speed_L=abs(speed[0]), speed_R=abs(speed[1]))
    return stats,trace,initial,final


def main():
    trials = [audit(p) for p in sorted(HERE.glob('ground119*.json'),key=lambda p:int(p.stem.split('-')[-2]))]
    stats = [r[0] for r in trials]
    require([r['session'] for r in stats]==list(range(1,13)), 'session IDs')
    require(all(a[3]==b[2] for a,b in zip(trials,trials[1:])), 'between-file counts')
    with (HERE/'after.csv').open() as f:
        after = list(csv.DictReader(f))
    require(len({x['tel_count'] for x in after})==len(after)==5 and all(
        x['boot_id']=='1864872215' and x['reason']=='ESTOP_ACTIVE' and x['stm_stale']=='False' and
        all(int(x[k])==0 for k in ('left_pwm','right_pwm','left_cps','right_cps')) for x in after), 'lock')
    require(all((int(x['left_count']),int(x['right_count'])) == (-1563,1820) for x in after),
            'post-stop counts')
    require(trials[-1][3] == (-1562,1820), 'last trial counts')
    print('Last capture',trials[-1][3],'later lock',(after[0]['left_count'],after[0]['right_count']))
    for name,records in [('summary.csv',stats),('timeline.csv',[x for _,trace,_,_ in trials for x in trace])]:
        with (HERE/name).open('w',newline='') as f:
            w = csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(records)
    for turn in 'DA':
        selected = [x for x in stats if x['turn']==turn and x['result']=='PASS']
        print(turn, len(selected),'PASS only, mean magnitudes',
              *(round(mean(x[k] for x in selected),2) for k in ('speed_L','speed_R')),
              'peak absolute count gap', max(x['max_abs_gap'] for x in selected))
    print('PI pairs checked',sum(x['reports'] for x in stats))


if __name__=='__main__':
    main()
