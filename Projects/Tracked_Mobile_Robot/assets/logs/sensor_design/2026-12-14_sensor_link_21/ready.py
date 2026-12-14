import json,sys,time
from pathlib import Path
p=Path(__file__).parent
data=[json.loads(s) for s in (p/'ui.jsonl').read_bytes().split(b'\n')[:-1]]
assert len(data)>=30
items=[r['status'] for r in data]
for s in items:
 assert (s["source"],s["state"],s["reason"],s["startup_state"])==("STM_UART","FAULT","ESTOP_ACTIVE","READY")
 assert not any(s[k] for k in ('left_pwm','right_pwm','left_cps','right_cps','vx_mmps','w_mradps','drop','err'))
 assert s['stm_connected'] and not s['stm_stale'] and s['encoder_valid'] and s['gyro']
assert len({(s['boot_id'],s['left_count'],s['right_count']) for s in items})==1
assert len({s['gyro']['rx_ms'] for s in items[-30:]})>7
assert len({s['encoder_t_ms'] for s in items[-30:]})>7
assert 0<=(time.monotonic_ns()-data[-1]['monotonic_ns'])/1e6<250
record=dict(rows=len(items),boot=items[-1]['boot_id'],start=data[0]['pc_time'],end=data[-1]['pc_time'],estop='ACTIVE',pwm_cps_zero=True,counts=[s['left_count'],s['right_count']],gyro=len({s['gyro']['rx_ms'] for s in items}),tel=len({s['tel_count'] for s in items}),max_gap_ms=round(max(b['monotonic_ns']-a['monotonic_ns'] for a,b in zip(data,data[1:]))/1e6,3))
print(record,flush=True)
(p/'preflight.json').write_text(json.dumps(record,indent=2)+'\n')
(p/'boot').write_text(str(items[-1]['boot_id']))
