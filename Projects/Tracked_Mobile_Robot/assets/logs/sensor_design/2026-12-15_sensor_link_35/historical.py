"""Find stationary entries into the old +100 straight request. Stop replay at the decision."""
import csv
import gzip
import json
from candidate import HERE

def windows():
    runs=HERE.parent/'2026-12-14_sensor_link_33/runs.csv'
    for record in csv.DictReader(runs.read_text().splitlines()):
        if record['surface']!='floor' or not record['path'].endswith('status.ndjson.gz'):
            continue
        with gzip.open(HERE.parents[1]/record['path']) as f:
            frames=[json.loads(line) for line in f]
        s=list({x['status']['tel_count']:x['status'] for x in frames}.values())
        for i in range(4,len(s)-5):
            high,rest=s[i:i+6],s[i-4:i]
            if not all(x['state']=='ARMED' and x['encoder_valid'] and x['encoder_arm_valid'] and
                       x['encoder_arm_seq']==s[i]['encoder_arm_seq'] for x in rest+high):
                continue
            if any(x[k] for x in rest for k in ('vx_mmps','w_mradps','left_pwm','right_pwm','left_cps','right_cps')):
                continue
            if len({(x['left_count'],x['right_count']) for x in rest})!=1:
                continue
            if any(x['vx_mmps']!=100 or x['w_mradps']!=0 for x in high):
                continue
            clip=[dict(elapsed_ms=x['elapsed_ms'],status=x['status']) for x in frames
                  if rest[0]['tel_count']<=x['status']['tel_count']<=high[-1]['tel_count']]
            yield dict(run=record['run'],tel=s[i]['tel_count'],frames=clip)
