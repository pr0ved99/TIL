"""Check saved traces only. No network or USB access."""
from pathlib import Path
import json
from itertools import groupby
from analyze import analyze,rows

root=Path(__file__).resolve().parent
def read(p):
    return json.loads((root/p).read_text())

def check_locked():
    logs=list(rows(root/'keys.ndjson.gz'))
    s=analyze(logs)
    assert s==read('summary.json')
    base=read('locked.json')['checks'][0]['response']
    reports=[i['status'] for i in logs]
    for x in reports:
        assert x['boot_id']==base['boot_id'] and x['last_seq']==base['last_seq']
        assert x['state']=='FAULT' and x['reason']=='ESTOP_ACTIVE'
        assert x['startup_state']=='READY' and x['stm_connected'] and not x['stm_stale']
        assert x['err']==base['err']==1 and not x['drop']
        assert x['encoder_valid'] and not x['encoder_arm_valid']
        assert not any(int(x[k]) for k in ['left_pwm','right_pwm','vx_mmps','w_mradps','left_cps','right_cps','left_count','right_count'])
    times=[x['tel_count'] for x in reports]
    assert times==sorted(times)
    browser=list(rows(root/'browser.ndjson'))
    assert not any(x['type']=='sent' for x in browser)
    assert [(x['phase'],x['owner']) for x in browser if x['type']=='phase']==[('IDLE',0)]
    assert sum(x['type']=='open' for x in browser)==1
    display=[x for x in browser if x['type']=='display']
    assert display and all(x['armDisabled'] and x['forwardDisabled'] for x in display)
    assert display[0]['pc_time']<logs[0]['pc_time']<logs[-1]['pc_time']<browser[-1]['pc_time']
    def steps(a):return [j-i for i,j in zip(a,a[1:])]
    gap=max(steps([x['elapsed_ms'] for x in logs]))
    return dict(duration_s=(logs[-1]['elapsed_ms']-logs[0]['elapsed_ms'])/1000,
                status=len(logs),unique_tel=len(set(times)),not_observed=times[-1]-times[0]+1-len(set(times)),
                max_pc_gap_ms=round(gap,3),cmd_frames=0,err_range=s['ranges']['err'],err_zero=False)

def check_native(case):
    samples=list(rows(root/('pc/'+case+'.trace')))
    events=read('pc/'+case+'.browser')['events']
    assert all(e[3] for e in events)
    assert samples[-1]['kind']=='end' and samples[-1]['rc']==0
    observations=[x['line'].split() for x in samples if x['kind']=='OBS']
    sequence=[key for key,_ in groupby((x[1],*map(int,x[3:7])) for x in observations)]
    d=('DISARMED',0,0,0,0)
    z=('ARMED',0,0,0,0)
    w=('ARMED',100,0,144,150)
    a=('ARMED',0,500,-200,200)
    s=('ARMED',-100,0,-140,-150)
    r=('ARMED',0,-500,200,-200)
    assert sequence==([d,z,w,z,a,z,s,z,r,z,d] if case=='release' else [d,z,w,d])
    assert observations[-1][2]=='DISARM'
    close=next(x for x in samples if x['kind']=='close')
    sent=[x['line'].split(',')[0] for x in samples if x['kind']=='input']
    assert sent.count('ARM')==1
    if case=='release':
        assert [e[2] for e in events if e[1]=='keyup']==['KeyW','KeyA','KeyS','KeyD']
    if case=='blur':
        assert 'blur' in [e[1] for e in events] and 'keyup' not in [e[1] for e in events]
    if case=='close':
        assert 'DISARM' not in sent and [e[1] for e in events]==['keydown']
        assert any('DISARM,' in x['line'] for x in samples if x['kind']=='TX' and x['t']>=close['t'])
    else:
        assert sent.count('DISARM')==1
    assert not any(('ARM,seq' in x['line'].replace('DISARM','stop') or 'CMD,seq' in x['line']) for x in samples if x['kind']=='TX' and x['t']>int(observations[-1][0]))
    return dict(case=case,states=len(sequence),last=sequence[-1],browser_disarm=sent.count('DISARM'))

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    print(json.dumps(dict(board=check_locked(),pc=[check_native(k) for k in ('release','blur','close')]),indent=2))
