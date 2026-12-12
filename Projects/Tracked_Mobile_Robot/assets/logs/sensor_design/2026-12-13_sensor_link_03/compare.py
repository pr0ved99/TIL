"""Read-only offline comparison of paired BNO085 packets in a SENSOR-LINK-03 capture."""
import gzip
import json
import re
import sys
from pathlib import Path
from statistics import median
import runpy

TEL = runpy.run_path(str(Path(__file__).resolve().parent.parent/'2026-12-13_sensor_link_02/analyze.py'))

GYRO = re.compile(rb'IMU_GYRO,rx_ms=(\d+),seq=(\d+),x_mrad_s=(-?\d+),y_mrad_s=(-?\d+),z_mrad_s=(-?\d+)')
ENC = re.compile(rb'ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)')
LINK = re.compile(rb'SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+),gyro_n=(\d+),imu=(\w+),usb_err=(\d+)')
KEYS = ('rx_ms','seq','x_mrad_s','y_mrad_s','z_mrad_s')
def read(root, name):
    path=root/name
    return path.read_bytes() if path.exists() else gzip.decompress((root/(name+'.gz')).read_bytes())

def bounds(a):
    a=list(a)
    return [min(a),max(a)] if a else None

def analyze(root):
    events=[json.loads(line) for line in read(root,'status.ndjson').splitlines()]
    info=TEL['measure'](events)
    status=[e['status'] for e in events]
    raw=read(root,'usb.log')
    data=raw.splitlines()
    boots=[i+1 for i,row in enumerate(data) if row.startswith(b'ENC_SELF_TEST,')]
    base=boots[-1]
    frames=[]
    diag=[]
    enc=[]
    bad=[]
    for i,row in enumerate(data[base:],base+1):
        g=GYRO.fullmatch(row)
        e=ENC.fullmatch(row)
        s=LINK.fullmatch(row)
        if g:
            frames.append((tuple(map(int,g.groups())),i))
        elif e:
            enc.append((tuple(map(int,e.groups())),i))
        elif s:
            diag.append((s.groups(),i))
        elif row and i<len(data):
            bad.append(i)
    fresh=[]
    repeated=0
    inconsistent=[]
    ages=[]
    for i,j in enumerate(status,1):
        g=j['gyro']
        if g is None:
            continue
        v=tuple(g[k] for k in KEYS)
        ages.append(g['age_ms'])
        if fresh and fresh[-1][0][:2]==v[:2]:
            repeated+=1
            if v!=fresh[-1][0]:
                inconsistent.append(i)
        else:
            fresh.append((v,i))
    if len(fresh)<2:
        raise ValueError('Fewer than two usable Wi-Fi gyro samples')
    lo,hi=fresh[0][0][0],fresh[-1][0][0]
    window=[(v,i) for v,i in frames if lo<=v[0]<=hi]
    usb={v[:2]:(v,i) for v,i in window}
    wifi={v[:2]:(v,i) for v,i in fresh}
    common=usb.keys() & wifi.keys()
    diffs=[k for k in sorted(common) if usb[k][0]!=wifi[k][0]]
    ts=[v[0] for v,i in fresh]
    seq=[v[1] for v,i in fresh]
    dt=[b-a for a,b in zip(ts,ts[1:])]
    gaps=[(j,a,b) for j,(a,b) in enumerate(zip(seq,seq[1:]),1) if (b-a)%256!=1]
    enc_data=[v for v,i in enc if lo<=v[1]<=hi]
    diag_data=[v for v,i in diag if window and window[0][1]<=i<=window[-1][1]]
    boot_burst=[v[1] for v,i in frames if v[0]==frames[0][0][0]]
    ms0=frames[0][0][0]
    report=dict(boot_selftest_lines=boots,first_rx_ms=ms0,first_burst_size=len(boot_burst),
                first_seq=boot_burst[0],first_burst_end_seq=boot_burst[-1],
                next_seq=next((v[1] for v,i in frames if v[0]!=ms0),None),
                wifi_gyro_count=len(fresh),repeated_snapshots=repeated,null_snapshots=len(events)-len(ages),
                first_last_rx_ms=[lo,hi],seq_first_last=[seq[0],seq[-1]],wraps=sum(s==0 for s in seq[1:]),
                stm_step_ms=bounds(dt),hz_stm=round(1000*len(dt)/(hi-lo),5),seq_discontinuities=gaps,
                duplicate_values_disagree=inconsistent,age_ms=bounds(ages),age_ms_median=median(ages),
                usb_gyro_count=len(window),matched=len(common)-len(diffs),usb_only=sorted(usb.keys()-wifi.keys()),
                wifi_only=sorted(wifi.keys()-usb.keys()),axes_differ=diffs,
                usb_gyro_lines=[window[0][1],window[-1][1]] if window else None,
                malformed_usb_lines=[i for i in bad if window and window[0][1]<=i<=window[-1][1]],
                axes_mrad_s={k:bounds(v[n] for v,i in fresh) for n,k in enumerate(KEYS) if n>=2},
                usb_encoder_count=len(enc_data),usb_timer_counts=sorted({v[2:] for v in enc_data}),
                usb_status_count=len(diag_data),imu_states=sorted({v[3].decode() for v in diag_data}),
                usb_error_range=bounds(int(v[4]) for v in diag_data),poll_max_ms=max((int(v[0]) for v in diag_data),default=None),
                enc_max_ms=max((int(v[1]) for v in diag_data),default=None))
    checks=dict(boot_change=status[0]['boot_id']!=json.loads((root/'first_status.json').read_text())['response']['boot_id'],
                tel=all(info['checks'].values()),same_length=len(window)==len(usb)==len(fresh)==len(wifi),
                all_matched=len(common)==len(fresh) and not diffs and not inconsistent,
                fresh_gyro=len(ages)==len(events) and min(ages)>=0 and max(ages)<=250,
                continuous=not gaps and min(dt)>0 and not report['malformed_usb_lines'],
                stationary=report['usb_timer_counts']==[(32768,2147483648)] and
                    all(j['state']=='FAULT' and j['reason']=='ESTOP_ACTIVE' and j['drop']==j['err']==0 for j in status),
                usb_healthy=report['imu_states']==['OK'] and report['usb_error_range']==[0,0] and
                    max(report['poll_max_ms'],report['enc_max_ms'])<=20)
    return dict(gyro=report,tel=info,checks=checks)

if __name__=='__main__':
    print(json.dumps(analyze(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent),indent=2))
