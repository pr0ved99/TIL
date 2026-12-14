"""Verify the pasted PAGE inside a temporary source. No device build, socket, or serial I/O."""
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from historical import windows
from candidate import HERE,ROOT,FW,candidate,html,split_page,digest
sys.path.insert(0,str(HERE.parent/'2026-12-15_sensor_link_34'))
from verify import native_run, native_input, OFFSET
from verify import EXPECTED,receiver,native_check,review,write_csv

FAULTS={**EXPECTED,
    'wrong_t':'feedback_gap','wrong_enc':'feedback_gap','drop':'feedback_gap','err':'feedback_gap',
    'neg_delta':'opposite_counts','bad_echo':'command_mismatch','old_age':'invalid_feedback',
    'await_arm_tel':'feedback_timeout','old_echo':'command_mismatch','echo_back':'command_mismatch',
    'low_gap':'feedback_gap','late_curve':'wrong_key','zero_lost':'page_stop',
    'config':'selection_changed','distance':'non_linear','curve':'wrong_key'}
NODE=os.environ.get('NODE') or shutil.which('node') or str(sorted(
    Path.home().glob('.local/share/stm32cube/bundles/node/*/node/bin/node'))[-1])

def run(*args):
    p=subprocess.run([str(s) for s in args],capture_output=True,text=True,timeout=40)
    if p.returncode:
        raise RuntimeError(p.stderr[:1500])
    return p.stdout

def check_page(temp):
    f=temp/'wifi_link_main.c'
    f.write_text(candidate())
    page=split_page(f.read_text())[1]
    # Prove the C literal bytes and what the browser fixtures parse are identical.
    c=temp/'literal.c'
    c.write_text('#include <stdio.h>\n#define WIFI_UART_PARTIAL_TEST_BANNER ""\n'+page+
        '\nint main(void){return fputs(PAGE,stdout)<0;}\n')
    run('/usr/bin/cc','-std=c11','-Wall','-Wextra','-Werror',c,'-o',temp/'literal')
    assert run(temp/'literal')==html(page)
    print('Candidate',digest(f.read_text()),'host C and browser agree on',len(html(page).encode()),'bytes')
    for suite in ('control_main','wasd','nonzero','dashboard','distance'):
        log=run(NODE,ROOT/'03_Firmware/tests'/f'test_wifi_{suite}_page.js',f)
        print(log.splitlines()[-1])
    out=temp/'cases.json'
    print(run(NODE,HERE/'simulate.js',out,f).splitlines()[-1])
    saved=temp/'clips.json'
    saved.write_text(json.dumps(list(windows())))
    result=temp/'decision.json'
    run(NODE,HERE/'replay.js',f,saved,result)
    decisions=json.loads(result.read_text())
    assert len(decisions)==8 and all(r['baseline_ms']>=500 and r['consecutive']>=3 for r in decisions)
    write_csv(HERE/'decisions.csv',decisions)
    print('Past +100 TEL clips:',len(decisions),'eligible for reduction, no real low-speed samples')
    return json.loads(out.read_text())

def zero_ack_lost(target,case):
    # The old @REPLAY helper is specifically for a nonzero last command.
    # Here a zero arrives, but its response never makes it back to the browser.
    records=case['records']
    zero,end=records[-2:]
    assert zero['v']==0 and zero['kind']=='CMD' and end['kind']=='DISARM'
    assert end['ms']-zero['ms']==400
    rows,_=native_run(target,native_input(records[:-1])+f"{end['ms']+OFFSET} @CHECK\n")
    stop=next(r for r in rows if r['event']=='ESP_TIMEOUT')
    assert stop['ms']==zero['ms']+OFFSET+200 and rows[-1]['state']=='DISARMED'
    assert all(r['left_pwm']==r['right_pwm']==0 for r in rows if r['ms']>=zero['ms']+OFFSET)
    return rows,dict(native_stop='ESP_TIMEOUT',since_last_cmd_ms=200,replay_rejected=False,zero_end=True)

def main():
    assert __debug__
    original=FW.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        data=check_page(Path(tmp))
    verified,stops,raw=[],[],[]
    with receiver() as target:
        for case in data['normal']:
            item=review(case)
            name=f"{item['mode']}_{item['request']}"
            rows,summary=native_check(target,case,'normal')
            verified.append(dict(**item,**summary))
            raw.extend(dict(source='SYNTHETIC',case=name,**r) for r in rows)
        assert len({(r['mode'],r['request']) for r in verified})==24
        assert set(data['faults'])==set(FAULTS)
        for k,reason in FAULTS.items():
            case=data['faults'][k]
            event=case['events'][-1]
            assert event['why']==reason and event['stage']=='END', (k,event)
            if k in ('no_right','frozen_counts','pending','early','drift','opposite'):
                assert not any(r['v']==case['level'] for r in case['records'])
            if k in ('opposite','drift','button','await_arm_tel'):
                assert not any(r['v'] for r in case['records'])
            rows,summary=zero_ack_lost(target,case) if k=='zero_lost' else native_check(target,case,k)
            raw.extend(dict(source='SYNTHETIC',case=k,**r) for r in rows)
            stops.append(dict(case=k,page_end=reason,**summary))
        for k in ('pc_silent','uart_lost'):
            rows,summary=native_check(target,data['normal'][0],k)
            raw.extend(dict(source='SYNTHETIC',case=k,**r) for r in rows)
            stops.append(dict(case=k,page_end='injected',**summary))
    assert all(r['zero_end'] for r in verified+stops) and FW.read_bytes()==original
    write_csv(HERE/'stops.csv',stops)
    with (HERE/'synthetic.json.gz').open('wb') as f:
        with gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as gz:
            gz.write((json.dumps(dict(cases=data,receiver=raw),separators=(',',':'))+'\n').encode())
    print(len(verified),'normal,',len(stops),'interruptions and faults,',len(raw),'host events,',
          sum(r['event']=='CMD' for r in raw),'commands. Final PWMs zero.')
    print('Release to zero CMD (mock milliseconds):',sorted(set(r['zero_ms'] for r in verified)))

if __name__=='__main__':
    main()
