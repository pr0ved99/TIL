"""Summarize one passive SENSOR-LINK-02 status stream, without hardware access."""
import gzip
import json
from pathlib import Path
import sys

def delta(a,b):
    return (b-a) % (2**32)

def steps(a):
    return [delta(p,q) for p,q in zip(a,a[1:])]

def bounds(a):
    return [round(min(a),3),round(max(a),3)] if a else None

def measure(records):
    status=[r['status'] for r in records]
    first,last=status[0],status[-1]
    pc=[r['elapsed_ms'] for r in records]
    tel=[s['tel_count'] for s in status]
    unique=[first]+[s for prev,s in zip(status,status[1:]) if s['tel_count']!=prev['tel_count']]
    stm=[s['stm_t_ms'] for s in unique]
    enc=[s['encoder_t_ms'] for s in unique]
    age=[s['stm_age_ms'] for s in status]
    lag=[delta(s['encoder_t_ms'],s['stm_t_ms']) for s in status]
    dt=delta(stm[0],stm[-1])
    uptime=last['uptime_ms']-first['uptime_ms']
    rx_span=uptime-age[-1]+age[0]
    n=delta(tel[0],tel[-1])
    checks={
        'duration_at_least_35_s':pc[-1]-pc[0]>=35000,
        'one_boot':len({s['boot_id'] for s in status})==1,
        'ready_and_fresh':all(s['mode']=='STA' and s['source']=='STM_UART' and
            s['startup_state']=='READY' and s['stm_connected'] and not s['stm_stale'] and
            0<=s['stm_age_ms']<=s['stm_age_limit_ms']==500 for s in status),
        'encoder_valid_and_lag_within_20ms':all(s['encoder_valid'] for s in status) and max(lag)<=20,
        'no_motion_reported':all(not s['encoder_arm_valid'] and
            (s['state']=='DISARMED' or (s['state']=='FAULT' and s['reason'] in ['ESTOP_ACTIVE','ESTOP_LATCHED'])) and
            all(s[k]==0 for k in ['vx_mmps','w_mradps','left_pwm','right_pwm','left_cps','right_cps']) for s in status),
        'counts_steady':all(len({s[k] for s in status})==1 for k in ('left_count','right_count')),
        'error_counters_steady':all(len({s[k] for s in status})==1 for k in ('drop','err')),
        'advancing':n>0 and dt>0 and rx_span>0 and max(steps(tel),default=0)<2**31 and
            all(0<t<2**31 for t in steps(stm)+steps(enc)) and
            all(b['uptime_ms']>=a['uptime_ms'] for a,b in zip(status,status[1:])),
    }
    return {
        'start':records[0]['pc_time'],'end':records[-1]['pc_time'],'pc_elapsed_ms':round(pc[-1]-pc[0],3),
        'esp_boot_id':first['boot_id'],'esp_elapsed_ms':uptime,'esp_rx_span_ms':rx_span,
        'websocket_snapshots':len(records),'pc_status_gap_ms':bounds([b-a for a,b in zip(pc,pc[1:])]),
        'tel_first_last':[tel[0],tel[-1]],'tel_delta':n,'unique_tel_seen_by_pc':len(unique),
        'repeated_snapshots':len(records)-len(unique),'intermediate_tel_not_in_snapshots':n+1-len(unique),
        'stm_t_ms_first_last':[stm[0],stm[-1]],'stm_t_ms_step':bounds(steps(stm)),
        'encoder_t_ms_step':bounds(steps(enc)), 'encoder_to_stm_tel_ms':bounds(lag),'stm_age_ms_at_esp_snapshot':bounds(age),
        'tel_hz_esp_clock':round(1000*n/rx_span,5) if rx_span else None,
        'tel_hz_stm_clock':round(1000*n/dt,5) if dt else None,
        'fields':{k:sorted({s[k] for s in status}) for k in ('startup_state','source','state','reason','left_count','right_count',
            'left_cps','right_cps','vx_mmps','w_mradps','left_pwm','right_pwm','drop','err')},
        'checks':checks,
    }

if __name__=='__main__':
    path=Path(sys.argv[1])
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as source:
        records=[json.loads(line) for line in source]
    print(json.dumps(measure(records),indent=2))
