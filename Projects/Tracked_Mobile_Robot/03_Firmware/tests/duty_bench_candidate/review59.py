"""Build temporary host pairs from the exact SENSOR-LINK 59 paste blocks. No board I/O."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check_trace58 as replay
import review55
import verify
from verify import change

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2]/'assets/logs/sensor_design/2026-12-16_sensor_link_59'
BASE = review55.PROPOSED
REVIEWED = '9f75b3efe165ead196d33c32485c07ee5570cb977394b7215cacb29f85705d7b'
ESP = verify.ESP
SOURCE54 = '834f87152ec2052c1841a6a98d6a755afe5c9323'


def proposal(original):
    blocks = re.findall(r'^```c\n(.*?)^```$', (HERE/'SENSOR_LINK_59.md').read_text(), re.M | re.S)
    assert len(blocks)==2 and sha256(original).hexdigest()==BASE
    lines=original.decode().splitlines(keepends=True)
    for (start,end),block in zip(((4320,4385),(4246,4286)),blocks):
        lines[start-1:end]=[block]
    body=''.join(lines).encode()
    assert sha256(body).hexdigest()==REVIEWED, 'Unexpected change to paste blocks'
    assert verify.page(original.decode())==verify.page(body.decode())
    assert original.split(b'/* A queued selection')[0].rstrip() == body.split(b'/* SENSOR-LINK 59.')[0].rstrip()
    return body


def sources(tmp):
    baseline=tmp/'baseline'
    baseline.write_bytes(subprocess.check_output(['git','show',
        SOURCE54+':Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c'],cwd=HERE))
    original=review55.proposal(baseline)
    candidate=proposal(original)
    paths={}
    for name,data in [('base',original),('candidate',candidate)]:
        src=tmp/(name+'-src')
        src.mkdir()
        for item in ESP.parent.glob('wifi_control_*.[ch]'):
            (src/item.name).symlink_to(item)
        paths[name]=src/ESP.name
        paths[name].write_bytes(data)
    return paths


def fixture59():
    # 58 tested hooks inside the decision code. 59 only reads the finished transitions.
    src=replay.fixtures().replace('dp.trace','pv_trace')
    src=src.replace('memset(&dp,0,sizeof dp);','memset(&dp,0,sizeof dp); memset(&pv_trace,0,sizeof pv_trace);')
    src=change(src,'    dp_reply(text,at);','''    dp_phase_t before=dp.phase;
    dp_reply(text,at);
    trace58_after_locked(before,NULL,at);''')
    src=change(src,'    dp_tel(&t,1020);','''    dp_phase_t before=dp.phase;
    dp_tel(&t,1020);
    trace58_after_locked(before,&t,1020);''')
    src=change(src,'    pv_trace.flags|=TR_WRITE; pv_trace.write_esp=1021;', '    trace58_after_locked(DP_STOP,NULL,1021);')
    src=change(src,'    dp_expire(1321);','    dp_expire(1321); trace58_after_locked(DP_STOP,NULL,1321);')
    src=change(src,'dp.sent_at=written; pv_trace.write_esp=(uint32_t)written;\n    pv_trace.flags=TR_WRITE;',
               'dp.sent_at=written; trace58_after_locked(DP_STOP,NULL,written);')
    src=change(src,'        if (delay+rx[i]>=300) dp_expire(written+300);','''        if (delay+rx[i]>=300) {
            dp_phase_t before=dp.phase;
            dp_expire(written+300);
            trace58_after_locked(before,NULL,written+300);
        }
        dp_phase_t before=dp.phase;''')
    src=change(src,'        dp_tel(t+i,written+delay+rx[i]);','''        dp_tel(t+i,written+delay+rx[i]);
        trace58_after_locked(before,t+i,written+delay+rx[i]);''')
    extra=(HERE/'trace59_limits.c.in').read_text()
    return change(src,'    exit(0);',extra+'\n    exit(0);')


def loss_tests(rows):
    """Remove actual snapshots, leaving only later observations of the same trial."""
    first = next(i for i, row in enumerate(rows) if row[2]['phase'] in replay.trace58.TERMINAL)
    expected = replay.trace58.summarize(rows)
    terminal = rows[first:]
    replay.reject(lambda: replay.trace58.summarize(rows[:first]))
    if len(terminal) > 1:
        assert replay.trace58.summarize(rows[:first] + terminal[1:]) == expected
    without = [(s,t,{k:v for k,v in x.items() if k!='t58'}) for s,t,x in rows]
    assert replay.trace58.summarize(without)==dict(expected,timing=None)
    return len(terminal)


def regress(src,names):
    """Rerun the browser ACK order checks on the literal pasted version."""
    import runpy
    import sys
    import sequence
    with patch.object(verify,'ESP',src['candidate']), patch.object(sequence,'ESP',src['candidate']):
        for name in names:
            argv=[str(HERE/(name+'.py'))]
            if name=='check_stop_replay':
                argv.append(str(OUT.parent/'2026-12-16_sensor_link_53'))
            with patch.object(sys,'argv',argv):
                runpy.run_path(argv[0],run_name='__main__')
            print('OK',name,flush=True)


def check_models(tmp,src):
    original_build=verify.build
    def build(w):
        with patch.object(verify,'ESP',src[w.name]):
            return original_build(w)
    fixtures=fixture59()
    counts=[]
    actual_run=verify.run
    def run(w, *args, **kwargs):
        outputs = actual_run(w,*args,**kwargs)
        if w.name == 'candidate':
            trials={}
            for line in (w/'observer.txt').read_text().splitlines():
                clock, raw=line.split(' ',1)
                x=json.loads(raw)
                if x['owner']:
                    trials.setdefault(x['owner'],[]).append([None,int(clock)/1000,x])
            counts.extend(loss_tests(rows) for rows in trials.values())
        return outputs
    with patch.object(verify,'build',build), patch.object(verify,'run',run), patch.object(replay,'instrument',lambda code:code), \
            patch.object(replay,'fixtures',lambda:fixtures):
        result=replay.compare_cases(tmp)
    print('Wide observer frame 442 B. All 449 capacities 0..448 checked. Host trace struct 60 B.')
    print('Terminal frames per trial:',counts)
    print('First terminal missing and later one present:',sum(n>1 for n in counts),'recovered.')
    print('All terminal frames missing: rejected. No t58: original result with timing absent.')
    assert len(counts)==10 and any(n>1 for n in counts)
    return result


def main():
    if not __debug__:
        raise SystemExit('Run without -O.')
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--saved',action='store_true')
    group.add_argument('--display',action='store_true')
    group.add_argument('--regression',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as d:
        tmp=Path(d)
        src=sources(tmp)
        print('Reviewed candidate',REVIEWED,flush=True)
        if sha256(ESP.read_bytes()).hexdigest() not in (BASE,REVIEWED):
            raise SystemExit('대상 파일이 55회차 원본 또는 검증한 59회차와 다름. 덮어쓰기 전 변경 확인 필요.')
        if args.saved:
            if ESP.read_bytes()!=src['candidate'].read_bytes():
                raise SystemExit('저장본이 59회차 교체안과 일치하지 않음')
            print('저장본 일치 · ESP32 소스만 대조')
            return
        if args.display:
            regress(src,('check_abort_order','check_abort_pair'))
            return
        if args.regression:
            tests=tuple(t for t in review55.REGRESSION if t!='verify')
            regress(src, tests+('check_observe_trial',))
            return
        replay.legacy()
        report,_=check_models(tmp,src)
        reference=json.loads((OUT.parent/'2026-12-16_sensor_link_58/simulation.json').read_text())
        assert report==reference
        print('Decoded results equal the 58 prototype. Existing UI and controller functions unchanged.')


if __name__=='__main__':
    main()
