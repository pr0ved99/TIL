"""Compare saved runs against the 159 lifted start and the unchanged PI model."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
sys.path.insert(0, str(HERE.with_name('2026-12-21_sensor_link_158')))
from ground119 import recover, require
from model import Proposal, SCALE, update


def save(name, rows):
    with (HERE / name).open('w') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def audit(path):
    log = json.loads(path.read_bytes())
    m, reports = recover(log)
    session = m['session']
    require((m['ui'], m['boot'], m['selection'], m['surface'], m['motion'],
             m['goal'], m['seconds'], m['limit'], m['liftedTurn'], m['launch']) ==
            (159, 2736336864, 1, 'air', 'A', 400, 5, 2100, True, [-95,90]), 'profile')
    end = log['states'][-1][1]
    require(m['terminal'] == 'PASS' and log['result']['verified'] and m['final_zero_confirmed']
            and len(reports) == end['updates'] == 47 and end['index'] == 2, 'verdict')
    tel = {}
    for _, x in log['telemetry']:
        require(x['encoder_valid'] and x['stm_connected'] and not x['stm_stale']
                and x['boot_id'] == m['boot'] and x['drop'] == x['err'] == 0, 'telemetry')
        tel[x['encoder_t_ms']-m['first_ms']] = x
    (l0, r0), = {(int(x['left_count']), int(x['right_count'])) for t,x in tel.items() if t<0}
    first, last = reports[0][0], reports[-1][0]
    pos = {}
    zero = None
    for t,x in sorted(tel.items()):
        if t < 0:
            continue
        l,r = l0-int(x['left_count']), int(x['right_count'])-r0
        pos[t] = (l,r,r-l)
        lp,rp = x['left_pwm'], x['right_pwm']
        if t < first:
            require((lp,rp) == (-95,90), 'launch')
        if lp or rp:
            require(-100<=lp<0<rp<=100 and x['encoder_arm_seq']==m['arm']
                    and zero is None, 'sign or restart')
        elif zero is None:
            zero = t
    require(min(pos) < first and 5000<=zero<5200 and last-first==4600, 'duration')
    final = tel[max(pos)]
    require(final['left_cps']==final['right_cps']==0, 'final speed')
    integrals = (0,0)
    caps = [0,0]
    i_hits = [0,0]
    for i,(t,applied,lc,rc,lp,rp) in enumerate(reports):
        require(t == first+100*i and (lc,rc)==(tel[t]['left_cps'],tel[t]['right_cps']), 'PI timing')
        if i:
            require((lc,rc)==((pos[t-100][0]-pos[t][0])*10,
                              (pos[t][1]-pos[t-100][1])*10), 'CPS vs counts')
        pwm,integrals = update('A',integrals,pos[t][:2],(lc,rc),100,Proposal())
        require(pwm==(lp,rp), 'PI replay')
        for side in (0,1):
            caps[side] += abs(pwm[side]) == 100
            i_hits[side] += integrals[side] == 12*SCALE
    require(caps == [end['capL'],end['capR']], '10 percent counts')
    ls,rs,gap = pos[max(pos)]
    left,right = [(pos[last][j]-pos[first][j])*1000/(last-first) for j in (0,1)]
    summary = dict(session=session,arm=m['arm'],start_ms=m['first_ms'],result=m['terminal'],
                   reports=len(reports),first_pi_ms=first,first_L=pos[first][0],first_R=pos[first][1],
                   first_gap=pos[first][2],mean_cps_L=round(left,3),mean_cps_R=round(right,3),
                   pi_gap_change=pos[last][2]-pos[first][2],last_second_change=pos[last][2]-pos[last-1000][2],
                   post_pi_change=gap-pos[last][2],max_abs_gap=max(abs(v[2]) for v in pos.values()),
                   final_L=ls,final_R=rs,final_gap=gap,cap_L=caps[0],cap_R=caps[1],
                   model_I_limit_L=i_hits[0],model_I_limit_R=i_hits[1],file=path.name)
    timeline = [dict(session=session,ms=t,left=l,right=r,gap=d) for t,(l,r,d) in pos.items()]
    return summary,timeline,(l0,r0),(l0-ls,r0+rs)


def main():
    ref, = HERE.with_name('2026-12-21_sensor_link_160').glob('ground119-*.json')
    files = [ref]+sorted(HERE.glob('ground119-*.json'), key=lambda p:int(p.stem.split('-')[-2]))
    records = [audit(p) for p in files]
    rows = [r[0] for r in records]
    require([r['session'] for r in rows]==[1,*range(3,12)] and len({r['arm'] for r in rows})==10, 'IDs')
    # STM32 timing starts over between sessions 1 and 3. Only join the nine new runs.
    for a,b in zip(records[1:], records[2:]):
        require(a[3]==b[2] and b[0]['start_ms']>a[0]['start_ms']+5000, 'between-run counts')
    with (HERE / 'after.csv').open() as fp:
        status = list(csv.DictReader(fp))
    require(len({x['tel_count'] for x in status[-5:]}) == 5 and all(
        x['boot_id']=='2736336864' and x['reason']=='ESTOP_ACTIVE' and
        x['stm_stale']=='False' and x['encoder_valid']=='True' and
        all(int(x[k])==0 for k in ('left_pwm','right_pwm','left_cps','right_cps'))
        for x in status[-5:]), 'post-run lock')
    require(tuple(int(status[0][k]) for k in ('left_count','right_count')) == records[-1][3],
            'last saved counts vs first readback')
    save('summary.csv',rows)
    save('timeline.csv',[v for _,data,_,_ in records for v in data])
    for group in (rows[1:], rows):
        print('n', len(group), 'reports', sum(r['reports'] for r in group))
        for key in ('first_gap','mean_cps_L','mean_cps_R','pi_gap_change','last_second_change',
                    'post_pi_change','max_abs_gap','final_gap','model_I_limit_L','model_I_limit_R'):
            vals = [r[key] for r in group]
            print(key,'range',min(vals),max(vals),'mean',round(mean(vals),3),
                  'mean abs',round(mean(map(abs,vals)),3),'positive',sum(x>0 for x in vals))


if __name__ == '__main__':
    main()
