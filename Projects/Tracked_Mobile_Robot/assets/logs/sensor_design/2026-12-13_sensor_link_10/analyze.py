"""Read SENSOR-LINK-10 state captures. Transitions here are reported states, not pin or motion timing."""
import json, gzip, sys
from pathlib import Path
from itertools import groupby

def rows(path):
    op = gzip.open if path.name.endswith('.gz') else open
    with op(path,'rt') as file:
        yield from (json.loads(line) for line in file if line.strip())

def analyze(log):
    reports=[(r['pc_time'],r['status']) for r in log if 'status' in r]
    if not reports:
        raise ValueError('No status reports')
    fields='state reason vx_mmps w_mradps left_pwm right_pwm'.split()
    def group(x):
        return tuple(x[1].get(k) for k in fields)
    transitions=[]
    for value,items in groupby(reports,key=group):
        items=list(items)
        first,last=items[0][1],items[-1][1]
        transitions.append(dict(first_pc_time=items[0][0],last_pc_time=items[-1][0],**dict(zip(fields,value)),
            first_last_tel=[first.get('tel_count'),last.get('tel_count')],first_last_stm_ms=[first.get('stm_t_ms'),last.get('stm_t_ms')],
            first_last_seq=[first.get('last_seq'),last.get('last_seq')]))
    s=[x for _,x in reports]
    signals=['err','drop','left_cps','right_cps','left_count','right_count']
    limits={k:[min(seq),max(seq)] for k in signals
            if (seq:=[int(x[k]) for x in s if x.get(k) is not None])}
    gyro=set((x['boot_id'],x['gyro']['rx_ms']) for x in s if x.get('gyro'))
    summary=dict(status_reports=len(s),unique_gyro_by_esp_and_stm_time=len(gyro),ranges=limits,
        stale_or_missing=sum(not (x.get('source')=='STM_UART' and x.get('stm_connected') and
                  not x.get('stm_stale') and x.get('startup_state')=='READY') for x in s),
        esp_boots=sorted({x['boot_id'] for x in s}),
        stm_clock_reversals=sum(b.get('stm_t_ms',0)<a.get('stm_t_ms',0) for a,b in zip(s,s[1:]) if a.get('stm_t_ms') and b.get('stm_t_ms')),
        control=[dict(pc_time=r['pc_time'],**r['control']) for r in log if 'control' in r],
        transitions=transitions)
    return summary

if __name__=='__main__':
    print(json.dumps(analyze(list(rows(Path(sys.argv[1])))),indent=2))
