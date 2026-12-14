"""Create a self-contained read-only viewer and flat tables. No browser driver needed."""
import csv
import gzip
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
plans=json.loads((HERE/'results.json').read_text())
with gzip.open(HERE/'synthetic.json.gz','rt') as f:
    mock=json.load(f)
with (HERE/'plan.csv').open('w',newline='') as f:
    out=csv.writer(f,lineterminator='\n')
    out.writerow(['source','mode','request_mm_s','left_permille','right_permille','release_to_zero_cmd_ms','measured_speed'])
    for p in plans:
        out.writerow([p['source'],p['mode'],p['request'],*p['pwm'],p['zero_ms'],'NOT_MEASURED'])
with (HERE/'feedback.csv').open('w',newline='') as f:
    out=csv.writer(f,lineterminator='\n')
    out.writerow(['source','mode','target_mm_s','scenario','elapsed_ms','stage_at_receive','boot_id','session_id',
                  'control_id','arm_seq','tel_count','stm_t_ms','encoder_t_ms','last_seq','vx_mmps',
                  'left_pwm','right_pwm','left_cps','right_cps','left_count','right_count','drop','err'])
    for p in [*mock['normal'],*mock['faults'].values()]:
        for r in p['samples']:
            out.writerow([p['source'],p['mode'],p['sign']*p['level'],p['fault'],
                          *[r[k] for k in ['ms','stage','boot','session','controlId','arm','tel','t','enc','seq','v']],
                          *r['pwm'],*r['cps'],*r['counts'],r['drop'],r['err']])
with (HERE/'stops.csv').open() as f:
    stops=list(csv.DictReader(f))
template=(HERE/'preview.html.in').read_text()
(HERE/'preview.html').write_text(template.replace('__CASES__',json.dumps(plans)).replace('__COUNT__',str(len(stops))))
