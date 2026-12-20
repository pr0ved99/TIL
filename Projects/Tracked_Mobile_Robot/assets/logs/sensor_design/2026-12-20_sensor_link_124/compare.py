"""Read 119 operator exports only after downloads. No serial or network access."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from forward_pair import ForwardPI
from ground119 import FIELDS, metrics, recover, require


def detail(path, surface):
    log = json.loads(path.read_text())
    m, rows = recover(log)
    require(m['surface']==surface, 'surface')
    pi = ForwardPI()
    for i, (ms, at, left, right, lp, rp) in enumerate(rows, 1):
        pi.receive(ms, ms, (500,500))
        require(pi.update(ms, (left,right)) == (lp,rp), f'{path.name} PI {i}')
    result = dict(**m, file=path.name, hint=log['result']['hint'],
                  index=log['states'][-1][1]['index'] if log['states'] else None)
    tel = [x for _,x in log['telemetry']]
    if tel:
        result['before_after'] = [[int(t['left_count']),int(t['right_count'])] for t in (tel[0],tel[-1])]
        result['delta'] = [y-x for x,y in zip(*result['before_after'])]
        result['err_drop'] = sorted({(t['err'],t['drop']) for t in tel})
        result['all_fresh'] = all(t['encoder_valid'] and t['stm_connected'] and not t['stm_stale'] for t in tel)
        active = [t for t in tel if t['left_pwm'] or t['right_pwm']]
        if active:
            result['start_pwm'] = [active[0]['left_pwm'],active[0]['right_pwm']]
            result['last_active'] = {k:active[-1][k] for k in ('stm_t_ms','left_pwm','right_pwm','left_cps','right_cps')}
            tail = [t for t in tel if t['stm_t_ms']>active[-1]['stm_t_ms']]
            stopped = [t for t in tail if t['left_cps']==t['right_cps']==0]
            if tail and m['first_ms'] is not None:
                result['zero_pwm_report_ms'] = tail[0]['stm_t_ms'] - m['first_ms']
                if stopped:
                    result['zero_cps_report_ms'] = stopped[0]['stm_t_ms'] - m['first_ms']
    if rows:
        result['last_ms'] = rows[-1][0]
        result['last_apply_ms'] = rows[-1][1]
    if m['terminal']=='PASS':
        result['completed_metrics'] = metrics(rows)
    return result, rows


def aggregate(runs):
    good = [m for m in runs if m['terminal']=='PASS' and m['received_rows']==17
            and m['completed_metrics']['window_ms']==1600]
    if not good:
        return dict(files=len(runs), comparable=0)
    vals = [m['completed_metrics'] for m in good]
    caps = [sum(x['cap_reports'][i] for x in vals) for i in (0,1)]
    n = sum(m['received_rows'] for m in good)
    def averages(key):
        return [round(mean(x[key][i] for x in vals),4) for i in (0,1)]
    return dict(files=len(runs), comparable=len(good), mean_cps=averages('mean_cps'),
                mae_cps=averages('mae_cps'), cap_reports=caps, reports=n,
                cap_percent_both=round(100*sum(caps)/(n*2),4),
                mean_abs_gap_cps=round(mean(x['mean_abs_gap_cps'] for x in vals),4))


def main():
    groups = {}
    with (HERE/'corrections.csv').open('w', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['surface','boot','session','n',*FIELDS])
        for surface, folder in [('marble',HERE.parent/'2026-12-20_sensor_link_123'), ('carpet',HERE)]:
            group = []
            for path in sorted(folder.glob('ground119-'+surface+'-*.json'),key=lambda x:int(x.stem.split('-')[-2])):
                m, rows = detail(path,surface)
                group.append(m)
                for n,row in enumerate(rows,1):
                    out.writerow([surface,m['boot'],m['session'],n,*row])
            require(len({(m['boot'],m['session'],m['selection']) for m in group})==3==len(group), 'samples')
            groups[surface] = group
    summary = {key:aggregate(group) for key,group in groups.items()}
    print(json.dumps(summary,indent=2))
    require(all(x['comparable']==3 for x in summary.values()),'unexpected comparison population')
    page = json.loads((HERE/'page_174221.json').read_text())
    require(page['matches_119_build'] and page['page_bytes']==25968 and page['version']==['119'],'page')
    before = [0,0]
    for run in groups['carpet']:
        require(run['boot']==2300367215 and run['all_fresh'] and run['start_pwm']==[90,90],'carpet')
        first, last = run['before_after']
        run['unobserved_delta_before_file'] = [x-y for x,y in zip(first,before)]
        before = last
    for stamp, reason in [('174221','ESTOP_ACTIVE'),('174253','BOOT'),('174440','DISARM')]:
        samples = [json.loads(line)[1] for line in (HERE/f'telemetry_{stamp}.jsonl').read_text().splitlines()]
        require(len(samples)==len({s['tel_count'] for s in samples})==5, 'status count')
        require(all(s['reason']==reason and s['startup_state']=='READY' and s['boot_id']==2300367215
                    and s['stm_connected'] and not s['stm_stale'] and s['encoder_valid'] and
                    s['left_pwm']==s['right_pwm']==s['left_cps']==s['right_cps']==0 for s in samples),stamp)
    (HERE/'summary.json').write_text(json.dumps(dict(saved_only=summary, runs=groups),
                                               ensure_ascii=False, indent=2)+'\n')


if __name__=='__main__':
    main()
