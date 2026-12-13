"""Match live Wi-Fi gyro observations with the associated STM32 USB stream."""
import gzip, json, sys
from pathlib import Path
d=Path(__file__).resolve().parent
sys.path.insert(0, str(d.parent.parent/'2026-12-13_sensor_link_03'))
from compare import GYRO, KEYS
def load(path):
    with gzip.open(path) as f:
        return [r['status'] for r in map(json.loads,f) if 'status' in r]
def replay():
    both=load(d/'before_and_b2.ndjson.gz')
    resets=[i for i in range(1,len(both)) if both[i]['stm_t_ms']<both[i-1]['stm_t_ms']]
    assert len(resets)==1
    b2=resets[0]
    assert all(s['gyro'] is None and not s['left_pwm'] and not s['right_pwm'] for s in both)
    usb=gzip.decompress((d/'b2_usb.log.gz').read_bytes())
    assert b'IMU_GYRO,ERROR,reset_tx_fail' in usb and not GYRO.search(usb)
    assert all(s['state']=='FAULT' and s['reason']=='ESTOP_ACTIVE' for s in both[b2:])
    path=d/'hub'
    lines=gzip.decompress((path/'usb.log.gz').read_bytes()).splitlines()
    samples=load(path/'status.ndjson.gz')
    assert all(s['boot_id']!=both[-1]['boot_id'] and s['source']=='STM_UART' and
        s['stm_connected'] and not s['stm_stale'] and s['state']=='FAULT' and s['reason']=='ESTOP_ACTIVE'
        and not any(s[k] for k in ['left_pwm','right_pwm','vx_mmps','w_mradps','left_cps','right_cps']) for s in samples)
    markers=[s.decode('ascii','replace') for s in lines if s.startswith((b'IMU_PKT,',b'IMU_SKIP,',
        b'IMU_GYRO,TX',b'IMU_GYRO,ERROR',b'IMU_RECOVERY',b'ENC_SELF_TEST'))]
    src=[tuple(map(int,m.groups())) for line in lines if (m:=GYRO.fullmatch(line))]
    seen=[tuple(s['gyro'][k] for k in KEYS) for s in samples if s['gyro']]
    uniq=list(dict.fromkeys(seen))
    out=dict(before_b2=len(both[:b2]),after_b2=len(both[b2:]),b2_after_first_stm_ms=both[b2]['stm_t_ms'],
        hub_markers=markers,first_usb_gyro_ms=src[0][0] if src else None,hub_state_count=len(samples),
        hub_gyro_missing=len(samples)-len(seen),hub_gyro_unique=len(uniq),err=sorted(set(s['err'] for s in samples)),
        drop=sorted(set(s['drop'] for s in samples)))
    if len(uniq)>1:
        window=[v for v in src if uniq[0][0]<=v[0]<=uniq[-1][0]]
        out['usb_gyro_in_window']=len(window)
        out['all_identical']=uniq==window
        out['rate_hz']=round(1000*(len(uniq)-1)/(uniq[-1][0]-uniq[0][0]),3)
        out['seq_gaps']=sum((b[1]-a[1])%256!=1 for a,b in zip(uniq,uniq[1:]))
    return out
if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
