"""Offline analysis for repeated D runs, including travel differences over 100 counts."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
sys.path.insert(0, str(HERE.with_name('2026-12-21_sensor_link_158')))
from ground119 import recover, require
from model import BASE, GAIN_P, GAIN_I, SCALE


def save(name, rows):
    with (HERE / name).open('w') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def pi400(previous, speed):
    # Integer arithmetic from apply_pi_targets. Directions are normalized by the caller.
    # The older model.update raises on skew even when its trim is disabled.
    error = 400-speed
    ff_p = (BASE + GAIN_P * error) * 1000
    candidate = min(12*SCALE, max(-10*SCALE, previous + GAIN_I*error*100))
    blocked = ((error > 0 and ff_p + candidate >= 100*SCALE) or
               (error < 0 and ff_p + candidate < SCALE//2))
    integral = previous if blocked else candidate
    require(ff_p >= SCALE//2 and ff_p + integral >= SCALE//2, 'positive drive')
    return min(100, (ff_p + integral + SCALE//2)//SCALE), integral


def audit(path):
    log = json.loads(path.read_bytes())
    m, reports = recover(log)
    session = m['session']
    require((m['ui'], m['boot'], m['selection'], m['surface'], m['motion'],
             m['goal'], m['seconds'], m['limit'], m['liftedTurn'], m['launch']) ==
            (159, 2109258755, 1, 'air', 'D', 400, 5, 2100, False, [90,-90]), 'profile')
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
        l,r = int(x['left_count'])-l0, r0-int(x['right_count'])
        pos[t] = (l,r,l-r)
        lp,rp = x['left_pwm'], x['right_pwm']
        if t < first:
            require((lp,rp) == (90,-90), 'launch')
        if lp or rp:
            require(-100<=rp<0<lp<=100 and x['encoder_arm_seq']==m['arm']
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
            require((lc,rc)==((pos[t][0]-pos[t-100][0])*10,
                              (pos[t-100][1]-pos[t][1])*10), 'CPS vs counts')
        left_pm, il = pi400(integrals[0],lc)
        right_pm, ir = pi400(integrals[1],-rc)
        pwm,integrals = (left_pm,-right_pm),(il,ir)
        require(pwm==(lp,rp), 'PI replay')
        for side in (0,1):
            caps[side] += abs(pwm[side]) == 100
            i_hits[side] += integrals[side] == 12*SCALE
    require(caps == [end['capL'],end['capR']], '10 percent counts')
    ls,rs,gap = pos[max(pos)]
    left,right = [(pos[last][j]-pos[first][j])*1000/(last-first) for j in (0,1)]
    require(all(0<=v[0]<2100 and 0<=v[1]<2100 for v in pos.values()), 'distance')
    hit = next((t for t,v in pos.items() if abs(v[2])>=100), None)
    peak = max(pos, key=lambda t: pos[t][2])
    summary = dict(session=session,arm=m['arm'],start_ms=m['first_ms'],result=m['terminal'],
                   reports=len(reports),first_pi_ms=first,first_L=pos[first][0],first_R=pos[first][1],
                   first_gap=pos[first][2],mean_cps_L=round(left,3),mean_cps_R=round(right,3),
                   start_of_pi_to_last_ms=last-first,
                   early_cps_L=pos[first+1000][0]-pos[first][0],
                   early_cps_R=pos[first+1000][1]-pos[first][1],
                   late_cps_L=pos[last][0]-pos[last-1000][0],
                   late_cps_R=pos[last][1]-pos[last-1000][1],
                   first_100_ms=hit, peak_L_lead_ms=peak,last_pi_gap=pos[last][2],zero_pwm_ms=zero,
                   pi_gap_change=pos[last][2]-pos[first][2],last_second_change=pos[last][2]-pos[last-1000][2],
                   post_pi_change=gap-pos[last][2],max_abs_gap=max(abs(v[2]) for v in pos.values()),
                   final_L=ls,final_R=rs,final_gap=gap,cap_L=caps[0],cap_R=caps[1],
                   model_I_limit_L=i_hits[0],model_I_limit_R=i_hits[1],file=path.name)
    ticks = {r[0] for r in reports}
    timeline = [dict(session=session,ms=t,left=l,right=r,gap=d,
                     cps_L=tel[t]['left_cps'],cps_R=tel[t]['right_cps'],
                     pwm_L=tel[t]['left_pwm'],pwm_R=tel[t]['right_pwm'],
                     pi=int(t in ticks)) for t,(l,r,d) in pos.items()]
    return summary,timeline,(l0,r0),(l0+ls,r0-rs)


def main():
    files = sorted(HERE.glob('ground119-*.json'), key=lambda p:int(p.stem.split('-')[-2]))
    records = [audit(p) for p in files]
    rows = [r[0] for r in records]
    require([r['session'] for r in rows]==list(range(7,12)) and len({r['arm'] for r in rows})==5, 'IDs')
    for a,b in zip(records, records[1:]):
        require(a[3]==b[2] and b[0]['start_ms']>a[0]['start_ms']+5000, 'between-run counts')
    with (HERE / 'after.csv').open() as fp:
        status = list(csv.DictReader(fp))
    require(len(status)>=5 and len({x['tel_count'] for x in status}) == len(status) and all(
        x['boot_id']=='2109258755' and x['stm_stale']=='False' and x['encoder_valid']=='True' and
        all(int(x[k])==0 for k in ('left_pwm','right_pwm','left_cps','right_cps'))
        for x in status), 'post-run zero')
    require(len(status)==10 and all(r['state']=='DISARMED' for r in status[:5])
            and all(r['reason']=='ESTOP_ACTIVE' for r in status[5:]), 'lock readback')
    require(tuple(int(status[0][k]) for k in ('left_count','right_count')) == records[-1][3],
            'last saved counts vs first readback')
    save('summary.csv',rows)
    save('timeline.csv',[v for _,data,_,_ in records for v in data])
    print('n',len(rows),'verified PI pairs',sum(r['reports'] for r in rows))
    for key in ('first_gap','mean_cps_L','mean_cps_R','pi_gap_change','last_second_change',
                'post_pi_change','max_abs_gap','final_gap','model_I_limit_L','model_I_limit_R'):
        vals = [r[key] for r in rows]
        print(key, vals, 'mean', round(mean(vals),3))


if __name__ == '__main__':
    main()
