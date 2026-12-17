"""Reduce prior paired measurements and the saved ROOM-02 requests. No I/O to robots."""
import csv
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGS = HERE.parent

def save(name, rows):
    with (HERE/name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def ceiling_sample():
    # The logger could repeat a status. Each STM telemetry counter counts once.
    records = {}
    with gzip.open(LOGS/'2026-12-16_sensor_link_52/live2.jsonl.gz','rt') as stream:
        for line in stream:
            frame = json.loads(line)[-1]
            if isinstance(frame,dict) and frame.get('boot_id') == 2394699954:
                records.setdefault(frame.get('tel_count'), frame)
    rows = []
    for n in range(2987,2992):
        a,b = records[n-1], records[n]
        for x in (a,b):
            assert x['left_pwm']==x['right_pwm']==100 and x['state']=='ARMED'
            assert x['encoder_valid'] and x['encoder_arm_valid'] and not x['stm_stale']
        assert a['encoder_arm_seq']==b['encoder_arm_seq']
        dt = b['encoder_t_ms']-a['encoder_t_ms']
        assert dt==100
        speeds = [(int(b[k])-int(a[k]))*1000/dt for k in ('left_count','right_count')]
        rows.append(dict(first_tel=n-1,last_tel=n,dt_ms=dt,left_cps=speeds[0],right_cps=speeds[1]))
    save('paired_100pm.csv', rows)
    print('52', [sum(r[key] for r in rows)/5 for key in ('left_cps','right_cps')])

def low_requests():
    rows = []
    with (LOGS/'2026-12-17_sensor_link_89/arrive/cps.csv').open() as f:
        for k,r in enumerate(csv.DictReader(f),1):
            left,right = float(r['ideal_left']),float(r['ideal_right'])
            assert left>0 and right>0
            factor = min(1,500/max(left,right))
            L,R = left*factor,right*factor
            if min(L,R)<280:
                rows.append(dict(command=k,ms=r['host_ms'],sample=r['sample'],left_raw=left,
                                 right_raw=right,scaled_left=round(L,4),scaled_right=round(R,4)))
    save('below_280.csv', rows)
    print('arrival',k,'below 280',len(rows),'min',min(min(r['scaled_left'],r['scaled_right']) for r in rows))

if __name__=='__main__':
    ceiling_sample()
    low_requests()
