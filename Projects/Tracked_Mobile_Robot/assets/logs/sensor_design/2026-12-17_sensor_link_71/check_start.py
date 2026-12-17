"""Replay only the recorded STM reports. Times are aligned to the first PWM report."""
import csv
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '03_Firmware/tests/duty_bench_candidate'))
from trace62 import read

def extract(path, pm, label, n, arm=None):
    rows = {}
    with gzip.open(path,'rt') as f:
        for line in f:
            stamp, _, x = json.loads(line)
            if x.get('source') != 'STM_UART' or (arm is not None and x['stm_t_ms'] < arm):
                continue
            values = tuple(x[key] for key in (
                'tel_count','left_pwm','right_pwm','left_count','right_count',
                'left_cps','right_cps','state','encoder_valid','drop','err'))
            k = x['stm_t_ms']
            assert rows.setdefault(k, values) == values, (path, k)
    starts = [t for t,v in rows.items() if v[1:3]==(pm,pm)]
    assert len(starts) == n, starts
    first = starts[0]
    assert starts == [first+i*100 for i in range(n)]
    base = rows[first-100]
    assert base[1:3]==(0,0) and base[5:7]==(0,0)
    result = []
    for i in range(-1,n+4):
        stamp = first+100*i
        tel,l,r,a,b,c,d,state,valid,drop,err = rows[stamp]
        assert tel == base[0]+i+1 and valid and (drop,err)==base[-2:]
        result.append([label,100*i,stamp,tel,l,r,int(a)-int(base[3]),int(b)-int(base[4]),c,d,state])
    assert result[n+1][4:6]==[0,0]
    print(label, 'change at fifth powered report',result[5][6:8], 'final powered CPS',result[n][8:10])
    return result

def main():
    path = HERE/'forward_off.jsonl.gz'
    trace = read(path,check_tel=True)
    assert trace == json.loads((HERE/'forward_off_trace.json').read_text())
    assert (trace['phase'],trace['reason'],trace['level'],trace['target'])==('ABORTED','no_start',70,0)
    with gzip.open(path,'rt') as f:
        status=[v for _,_,v in map(json.loads, f) if v.get('phase')=='ABORTED']
    assert status and all((x['sides'],x['ctl'],x['goal'],x['updates'])==(3,'OFF',300,0) for x in status)
    history=HERE.parent/'2026-12-16_sensor_link_52'
    data=extract(history/'live10.jsonl.gz',70,'52_restart',10)
    data+=extract(path,70,'71_forward_off',5,trace['timing']['arm_stm'])
    with (HERE/'start_samples.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('run,relative_ms,stm_ms,tel,left_pm,right_pm,left_delta,right_delta,left_cps,right_cps,state'.split(','))
        w.writerows(data)

if __name__=='__main__':
    main()
