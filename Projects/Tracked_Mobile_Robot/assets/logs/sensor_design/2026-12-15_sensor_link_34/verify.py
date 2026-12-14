"""Verify virtual PAGE traces against existing native host modules, with no device I/O."""
import csv
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/'2026-12-14_sensor_link_31'
sys.path.insert(0,str(PREVIOUS))
from bridge import mapped
from native import receiver
from replay import run as native_run,PRELUDE

OFFSET=130  # Mock first zero at 150 ms corresponds to page time 20 ms.
EXPECTED={
    'no_right':'not_rotating', 'frozen_counts':'not_rotating','drift':'not_stationary',
    'gap':'feedback_gap','invalid':'invalid_feedback','wrong_pwm':'pwm_mismatch',
    'wrong_arm':'invalid_feedback','duplicate':'feedback_timeout','stale_tel':'feedback_timeout',
    'stale_offer':'page_stop','lost_key':'page_stop','opposite':'wrong_key',
    'blur':'page_stop','hidden':'page_stop','space':'page_stop','owner':'page_stop',
    'socket':'connection_reset','second':'wrong_key','early':'zero_ack','pending':'zero_ack',
    'ack_lost':'page_stop','changed_gain':'pwm_mismatch','conflict':'conflict',
    'button':'non_linear','low_reverse':'opposite_counts','limit':'trial_limit','esc':'page_stop'
}


def native_input(records):
    # Reissue synthetic identities in the C fixture's session. No transport.
    assert [(r['kind'],r['id'],r['v']) for r in records[:2]]==[('ARM',1,0),('CMD',2,0)]
    text=PRELUDE
    for i,r in enumerate(records[2:],3):
        assert r['id']==i
        op=r['kind']
        line=f"{OFFSET+r['ms']} {op},boot_id=42,request_id={i}"
        if op=='CMD':
            assert r['ticket']==i
            line+=f",control_id=1,ticket={i},vx_mmps={r['v']},w_mradps=0"
        else:
            assert op=='DISARM'
        text+=line+'\n'
    return text


def native_check(target,case,kind):
    records=case['records']
    last=records[-1]
    end=case['events'][-1]['ms']
    if kind=='socket':
        text=native_input(records)+f'{end+OFFSET} @CLOSE\n{end+OFFSET+220} @REPLAY\n'
    elif kind=='ack_lost':
        # The receiver expires before the browser's 400 ms ACK wait completes.
        assert last['ms']-records[-2]['ms']>=200
        text=native_input(records[:-1])+f'{end+OFFSET} @REPLAY\n'
    elif kind in ('pc_silent','uart_lost'):
        records=records[:next(i for i,r in enumerate(records) if r['v'] and abs(r['v'])<100)+1]
        t=records[-1]['ms']+OFFSET
        text=native_input(records)+(f'{t+1} @UART_LOST\n{t+299} @CHECK\n{t+450} @CHECK\n'
                                   if kind=='uart_lost' else f'{t+199} @CHECK\n{t+420} @REPLAY\n')
    else:
        text=native_input(records)+f"{end+OFFSET+220} @CHECK\n"
    rows,_=native_run(target,text)
    commands=[r for r in rows if r['event']=='CMD']
    assert [(r['ms']-OFFSET,r['vx_mmps']) for r in commands]==[
        (r['ms'],r['v']) for r in records if r['kind']=='CMD']
    assert all(abs(r['left_pwm'])<=150 and abs(r['right_pwm'])<=150 for r in commands)
    stop=next(r for r in rows[2:] if r['state']=='DISARMED')
    since=stop['ms']-commands[-1]['ms']
    if kind in ('pc_silent','ack_lost'):
        assert stop['event']=='ESP_TIMEOUT' and since==200
    elif kind=='uart_lost':
        assert stop['event']=='STM_TIMEOUT' and since==300
    elif kind=='socket':
        assert stop['event']=='OWNER_CLOSED'
    else:
        assert stop['event']=='DISARM'
    if '@REPLAY' in text:
        assert rows[-2]['event']=='REPLAY_REJECTED'
    assert all(r['left_pwm']==r['right_pwm']==0 for r in rows if r['ms']>=stop['ms'])
    return rows,dict(native_stop=stop['event'],since_last_cmd_ms=since,
                     replay_rejected='@REPLAY' in text,zero_end=True)


def review(case):
    mode,sign,v=case['mode'],case['sign'],case['level']
    assert case['source']=='SYNTHETIC'
    low=sign*v
    facts=case['samples']
    assert len(facts)>=4 and all(r['v']==0 and not any(r['cps']) for r in facts[:4])
    assert all(b['tel']==a['tel']+1 for a,b in zip(facts,facts[1:]))
    assert all(tuple(r['pwm'])==mapped(r['v'],0) for r in facts)
    held=[r for r in facts if r['v']==low]
    assert len(held)>=10 and held[-1]['t']-held[0]['t']>=900
    if mode=='reduce':
        high=[r for r in facts if r['v']==sign*100]
        assert high[-1]['t']-high[0]['t']>=500
        for prev,r in zip(high[-4:-1],high[-3:]):
            assert all(r['cps'][i]*sign>0 and sign*(int(r['counts'][i])-int(prev['counts'][i]))>0 for i in (0,1))
    release=case['releaseAt']
    zero=case['records'][-2]
    assert zero['kind']=='CMD' and zero['v']==0 and 0<=zero['ms']-release<=80
    return dict(source='SYNTHETIC',mode=mode,request=low,level=v,sign=sign,
                pwm=list(mapped(low,0)),target_tel=len(held),zero_ms=zero['ms']-release,
                release=release,events=case['events'],
                trace=[[r['ms'],r['v'],*mapped(r['v'],0)] for r in case['records'] if r['kind']=='CMD'])


def write_csv(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    assert __debug__
    node=os.environ.get('NODE') or shutil.which('node')
    if not node:
        node=str(sorted(Path.home().glob('.local/share/stm32cube/bundles/node/*/node/bin/node'))[-1])
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/'cases.json'
        log=subprocess.run([node,str(HERE/'simulate.js'),str(out)],
                           text=True,capture_output=True,timeout=30)
        if log.returncode:
            raise RuntimeError(log.stderr[:1200])
        print(next(t for t in log.stdout.splitlines() if 'browser cases PASS' in t))
        data=json.loads(out.read_text())
    verified,stops,raw=[],[],[]
    with receiver() as target:
        for case in data['normal']:
            item=review(case)
            name=f"{item['mode']}_{item['request']}"
            rows,summary=native_check(target,case,'normal')
            verified.append(dict(**item,**summary))
            raw.extend(dict(source='SYNTHETIC',case=name,**r) for r in rows)
        assert len({(r['mode'],r['request']) for r in verified})==24
        assert set(data['faults'])==set(EXPECTED)
        for k,reason in EXPECTED.items():
            case=data['faults'][k]
            event=case['events'][-1]
            assert event['why']==reason and event['stage']=='END', k
            if k in ('no_right','frozen_counts','pending','early','drift','opposite'):
                assert not any(r['v']==case['level'] for r in case['records'])
            if k in ('opposite','drift','button'):
                assert not any(r['v'] for r in case['records'])
            rows,summary=native_check(target,case,k)
            raw.extend(dict(source='SYNTHETIC',case=k,**r) for r in rows)
            stops.append(dict(case=k,page_end=reason,**summary))
        for k in ('pc_silent','uart_lost'):
            rows,summary=native_check(target,data['normal'][0],k)
            raw.extend(dict(source='SYNTHETIC',case=k,**r) for r in rows)
            stops.append(dict(case=k,page_end='injected',**summary))
    write_csv(HERE/'receiver.csv',raw)
    write_csv(HERE/'stops.csv',stops)
    with (HERE/'synthetic.json.gz').open('wb') as f:
        with gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as gz:
            gz.write((json.dumps(data,separators=(',',':'))+'\n').encode())
    (HERE/'results.json').write_text(json.dumps(verified,indent=1)+'\n')
    print(len(verified),'normal,',len(stops),'interruptions and faults,',len(raw),'host events,',
          sum(r['event']=='CMD' for r in raw),'commands')
    print('Release to zero CMD (mock milliseconds):',sorted(set(r['zero_ms'] for r in verified)))


if __name__=='__main__':
    main()
