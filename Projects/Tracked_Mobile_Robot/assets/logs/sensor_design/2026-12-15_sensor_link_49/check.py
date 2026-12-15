"""Review saved USB, HTTP and WebSocket observations without contacting the boards."""
from pathlib import Path
import json
import gzip
from collections import Counter
from itertools import groupby

root=Path(__file__).resolve().parent


def records(name):
    return [json.loads(x) for x in (root/name).read_text().splitlines()]


def stopped(s):
    return all(s[k]==0 for k in ('vx_mmps','w_mradps','left_pwm','right_pwm','left_cps','right_cps'))


def usb():
    lines=[row for _,row in records('stm_flash.jsonl')]
    after=lines[next(i for i,r in enumerate(lines) if r.startswith('ENC,seq=1,')):]
    def rows(kind):
        return [dict(f.split('=',1) for f in r.split(',')[1:]) for r in after if r.startswith(kind+',')]
    enc=rows('ENC')
    diag=rows('SENSOR_LINK')
    gyro=rows('IMU_GYRO')
    assert [int(x['seq']) for x in enc]==list(range(1,len(enc)+1))
    assert len(set((x['tim3'],x['tim5']) for x in enc))==1
    assert int(enc[-1]['t_ms'])-int(enc[0]['t_ms'])>=12000
    assert len(enc)==len(diag) and all(x['imu']=='OK' and x['usb_err']=='0' for x in diag)
    assert all(int(x['rx_ms'])<int(y['rx_ms']) for x,y in zip(gyro,gyro[1:]))
    print('USB after STM reset: enc',len(enc),'imu OK',len(diag),'gyro',len(gyro),
          't_ms',enc[0]['t_ms'],enc[-1]['t_ms'])


def http():
    files=[json.loads((root/(f+'.json')).read_bytes()) for f in ('before_flash','stm_after','esp_after')]
    before,stm,esp=[f['samples'] for f in files]
    for group in (before,stm,esp):
        assert all(r['reason']=='ESTOP_ACTIVE' and r['startup_state']=='READY'
                   and not r['stm_stale'] and r['stm_connected'] and stopped(r) for r in group)
        assert len({r['boot_id'] for r in group})==1
        assert all(x['stm_t_ms']<y['stm_t_ms'] for x,y in zip(group,group[1:]))
        print('HTTP stopped',len(group),'STM ms',group[0]['stm_t_ms'],group[-1]['stm_t_ms'])
    assert before[-1]['boot_id']==stm[0]['boot_id']!=esp[0]['boot_id']
    assert before[-1]['stm_t_ms']>stm[0]['stm_t_ms']
    assert stm[-1]['stm_t_ms']<esp[0]['stm_t_ms']
    assert files[0]['page_bytes']==57119 and files[2]['page_bytes']==11889
    assert files[2]['page_sha256']=='6fe658c913b5fbd39153e3dd9475baffd4487e8c168ccc5b347714c5c48fa2f6'
    print('ESP boot changed. HTTP PAGE matches reviewed firmware.')
    return esp[-1]['boot_id']


def ws(name,boot):
    rows=records(name+'.jsonl')
    s=[x for _,_,x in rows if x.get('source')=='STM_UART']
    p=[x for _,_,x in rows if x.get('kind')=='pv_state']
    assert s and p and len(p)+len(s)==len(rows)
    assert all(x['boot_id']==boot and stopped(x) for x in s)
    assert all(x['boot']==boot and x['left']==x['right']==0 for x in p)
    print(name,'WS status',len(s),'unique TEL',len({x['tel_count'] for x in s}),
          'pv_state',len(p),'phases',dict(Counter(x['phase'] for x in p)))
    if name=='locked':
        assert all(x['reason']=='ESTOP_ACTIVE' and not x['stm_stale'] for x in s)
        assert all(x['phase']=='WAIT' and x['fresh'] and not x['offered'] and
                   x['proposed']==x['sel']==x['owner']==0 for x in p)
    return s,p


def first_value(boot):
    with gzip.open(root/'trial.jsonl.gz','rt') as f:
        rows=[json.loads(line) for line in f]
    s=[x for _,_,x in rows if 'tel_count' in x]
    states=[(tm,x) for _,tm,x in rows if x.get('kind')=='pv_state']
    assert all(x['boot_id']==boot and not any(x[k] for k in
               ('left_pwm','right_pwm','vx_mmps','w_mradps','drop','err')) for x in s)
    assert all(b['tel_count']-a['tel_count'] in (0,1) for a,b in zip(s,s[1:]))
    assert all(p['boot']==boot and p['left']==p['right']==0 for _,p in states)
    assert [k for k,_ in groupby(p['phase'] for _,p in states)]==[
        'WAIT','READY','RUNNING','STOPPING','PASS']
    assert all(p['proposed']==(1 if p['phase']=='PASS' else 0) for _,p in states)
    assert [k for k,_ in groupby(x['state'] for x in s)]==[
        'FAULT','DISARMED','ARMED','DISARMED','FAULT']
    assert all(x['reason']=='ESTOP_ACTIVE' for x in s[-5:])
    start=next(t for t,p in states if p['phase']=='RUNNING')
    end=next(t for t,p in states if p['phase']=='PASS')
    active=[(t,x) for _,t,x in rows if x.get('state')=='ARMED']
    assert start<=active[0][0]<=active[-1][0]<end
    segment=[x for _,t,x in rows if start<=t<=end and 'tel_count' in x]
    assert all(stopped(x) and not x['stm_stale'] and x['encoder_valid'] and
               int(x['left_count'])==int(x['right_count'])==0 for x in segment)
    last=segment[-1]
    assert last['state']=='DISARMED' and last['reason']=='DISARM'
    arm=active[0][1]['last_seq']
    assert all(x['encoder_arm_seq']==arm for _,x in active)
    assert last['last_seq']==arm+5
    print('Trial: RUNNING through PASS',round((end-start)*1000,1),'ms,',
          len({x['tel_count'] for _,x in active}),'unique ARMED TEL; DISARM',last['last_seq'])
    print('PASS +1 permille. Reported PWM zero throughout; CPS zero during trial.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    usb()
    boot=http()
    ws('locked',boot)
    first_value(boot)
