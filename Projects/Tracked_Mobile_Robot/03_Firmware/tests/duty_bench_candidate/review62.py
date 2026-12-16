"""SENSOR-LINK 62. Compile host models only. No serial port, robot or board build."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check_trace58
import review59
import stop61
import trace58
import trace62
import verify
from verify import change

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REVIEWED = 'e1f3b0efaa90ec4013cd468b9fbcf074cd100a0ad9bf2f95423e76bbabff1e80'
RANGES = [(4529,4535),(4398,4415),(4246,4282),(4018,4076),(3868,3884),(3579,3592),(603,616)]
NATIVE = verify.native


def proposal(original):
    assert sha256(original).hexdigest() == review59.REVIEWED
    doc = (HERE/'SENSOR_LINK_62.md').read_text()
    fence = chr(96)*3
    blocks = re.findall('^'+fence+'c\n(.*?)^'+fence+'$', doc, re.M | re.S)
    assert len(blocks) == len(RANGES)
    lines = original.decode().splitlines(keepends=True)
    for (start, end), block in zip(RANGES, blocks):
        assert f'원본 {start}~{end}행' in doc
        lines[start-1:end] = [block]
    body = ''.join(lines).encode()
    assert sha256(body).hexdigest() == REVIEWED
    return body


def staging(work):
    current = verify.ESP.read_bytes()
    if sha256(current).hexdigest() == review59.REVIEWED:
        baseline = current
    else:
        baseline = review59.sources(work)['candidate'].read_bytes()
    candidate = proposal(baseline)
    if current not in (baseline, candidate):
        raise ValueError('ESP32 source differs from both reviewed versions')
    print('ESP32 on disk:', '62 exact' if current == candidate else '59 unchanged')
    print('PC candidate SHA256:', REVIEWED)
    staged = work/'src'
    staged.mkdir()
    for item in verify.ESP.parent.glob('wifi_control_*.[ch]'):
        (staged/item.name).symlink_to(item)
    return baseline, candidate, staged/verify.ESP.name


def captures():
    runs = []
    for n, glob in stop61.GLOBS.items():
        for path in sorted((stop61.LOGS/f'2026-12-16_sensor_link_{n}').glob(glob)):
            r = stop61.capture(path, n)
            if r:
                runs.append(r)
                if r['stamp']:
                    assert trace62.read(path) == trace58.read(path)
    assert len(runs) == 28 and sum(bool(r['stamp']) for r in runs) == 2
    return runs


def host_source(src, runs):
    # The ESP functions are extracted unmodified. Only the PC replay calls the
    # observer hook explicitly, just as production does under the UART lock.
    f = stop61.SOURCE.split('/* HOST TESTS */')[1].split('static void experiment61')[0]
    f = change(f, '/* CAPTURES */', ',\n'.join(map(stop61.initializer, runs)))
    f = change(f, '    dp.plan.target=r->target;', '''    dp.plan.target=r->target;
    pv_trace=(trace58_t){.seq=dp.base+1U,.flags=TR_WRITE,.write_esp=1000};''')
    f = change(f, '    dp_reply(ack,1000U+at);', '''    dp_phase_t before=dp.phase;
    dp_reply(ack,1000U+at);
    trace58_after_locked(before,NULL,1000U+at);''')
    f = change(f, '    dp_tel(&t,1000U+at);', '''    dp_phase_t before=dp.phase;
    dp_tel(&t,1000U+at);
    trace58_after_locked(before,&t,1000U+at);''')
    f = change(f, 'limit61=500;\n    need61=2;', '')
    f = change(f, 'at<limit61', 'at<500')
    limits = (HERE/'trace58_fixture.c.in').read_text().split('    /* TRIALS */')[1].split('    exit(0);')[0]
    limits = limits.replace('dp.trace', 'pv_trace') + (HERE/'trace59_limits.c.in').read_text()
    f += change((HERE/'stop62.c.in').read_text(), '    /* LIMITS */', limits.replace('t58','t62'))
    start = 'void pc_launch(unsigned offset)\n{'
    return change(src, start, f+'\n'+start+'''
    if (getenv("REPLAY62")) { experiment62(); exit(0); }''')


def build(work, staged, data, runs=None):
    work.mkdir()
    staged.write_bytes(data)

    def native(*a, **kw):
        src = NATIVE(*a, **kw)
        if runs is None:
            return check_trace58.sample_observer(src)
        return stop61.mock_observer(host_source(src, runs))

    with patch.object(verify, 'ESP', staged), patch.object(verify, 'native', native):
        return verify.build(work)


def reject_bad_samples(pair, boot, report):
    a, b = pair
    trace62.check_pair([a,a,b,b], boot, report)
    for bad in ([a], [b,b], [a,dict(b, right_count=int(b['right_count'])+1)],
                [a,dict(b, last_seq=b['last_seq']-1)], [a,dict(b, left_cps=10)],
                [a,dict(b, boot_id=boot+1)], [a,dict(b, err=b['err']+1)],
                [a,dict(b, tel_count=a['tel_count'])]):
        try:
            trace62.check_pair(bad, boot, report)
        except ValueError:
            continue
        raise AssertionError('incorrect original report accepted')


def replay(work, runs, output):
    cmd = [str(work/'pair'),'ok','0','1','91','93','1','860','64','PASS','1','1']
    text = subprocess.check_output(cmd, cwd=work, env={'REPLAY62':'1'}, text=True, timeout=20)
    results = {}
    assert text.count('FAULTS ') == text.count('length ') == 1
    for line in text.splitlines():
        if not line.startswith('TRACE '):
            continue
        _, name, delay, at, raw = line.split(' ',4)
        data = trace62.decode(json.loads(raw)['t62'])
        assert (data['write_to_pair_ms'] if data['counts_equal'] else -1) == int(at)
        results[name, int(delay)] = data
    print('Faults and boundaries passed. Observer 442/448 bytes, capacities 0..448, owner excluded.')
    by_name = {r['id']: r for r in runs}
    rows = []
    for (name, delay), report in results.items():
        if name not in by_name:
            continue
        r = by_name[name]
        # Independently compare the model with the original encoder stream.
        clean = []
        prev = r['before']
        for t in r['group']:
            clean.append((prev['err'],prev['drop']) == (t['err'],t['drop']))
            prev = t
        off = clean.index(True)
        last = next(i for i in range(1,8) if all(clean[i-1:i+1]) and
                    all(not t[k] for t in r['group'][i-1:i+1] for k in ('left_cps','right_cps')) and
                    all(r['group'][i-1][k] == r['group'][i][k] for k in ('left_count','right_count')))
        ok = delay + r['rx'][off] < 300 and delay + r['rx'][last] < 500
        assert ok == bool(report['counts_equal']), (name, delay, report)
        if ok:
            assert report['write_to_zero_ms'] == delay + r['rx'][last-1]
            assert report['write_to_pair_ms'] == delay + r['rx'][last]
            assert report['zero_stm'] == r['group'][last-1]['stm_t_ms']
            assert report['second_stm'] == r['group'][last]['stm_t_ms']
            boot = r['group'][0]['boot_id']
            trace62.check_pair(r['group'], boot, report)
            if r['stamp']:
                reject_bad_samples(r['group'][last-1:last+1], boot, report)
        rows.append([name,r['final'],'recorded' if r['stamp'] else 'assumed',delay,
                     int(r['counter_change']),report['write_to_off_ms'],report['write_to_zero_ms'],
                     report['write_to_pair_ms'], 'confirmed' if ok else 'unconfirmed'])
    assert len(rows) == 184 and [r[7] for r in rows if r[2] == 'recorded'] == [191,361]
    print('Raw STM reports cross-checked. 16 invalid raw report controls rejected.')
    print('59/60 legacy logs unchanged. Replayed t62 confirmation at 191/361 ms.')
    for delay in (60,99,100,120,150,200,299):
        counts = [r for r in rows if r[2]=='assumed' and r[3]==delay and r[-1]=='confirmed']
        print('Assumed first report delay',delay,'ms:',len(counts),'/ 26 confirmed')
    if output:
        with (output/'replay.csv').open('w', newline='') as stream:
            writer = csv.writer(stream,lineterminator='\n')
            writer.writerow('trial original_verdict delay_origin first_report_ms uart_change off_ms zero_ms pair_ms candidate_stop'.split())
            writer.writerows(rows)
    return results


def boundary_ui(chrome, html, offset, late=False):
    """Keep incoming states fresh while the trial reaches its overall UI deadline."""
    chrome.page(html)
    js = chrome.evaluate
    js("""$('target').value='1';$('mode').value='DOWN';$('dir').value='F';
          $('lo').value=100;$('hi').value=100;$('step').value=1;
          $('form').dispatchEvent(new Event('input'));
          window.ready={kind:'pv_state',boot:33,session:1,owner:0,sel:0,phase:'READY',
          proposed:0,target:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20};
          sim.at=50;sim.receive(ready);$('arm').click();sim.at=60""")
    chrome.key('KeyW')
    js("""window.ack={kind:'pv_ack',boot:33,session:1,q:1,accepted:true,finished_sel:0,aborted_sel:0};
          window.run={...ready,owner:1,sel:1,ticket:0,target:1,phase:'RUNNING',index:1,level:100};
          window.until=60+5020;
          window.step=(t,x)=>{sim.at=t;sim.receive(x);sim.tick()};
          sim.at=70;sim.receive(ack)""")
    for n in range(5):
        js(f'for(let i=1;i<=10;i++)step({60+1000*n}+i*100,run)')
        chrome.key('KeyW',True,True)
    assert js('sim.out.length') == 1
    ops = js("""step(until,run);
        window.stop={...run,phase:'STOPPING',reason:'released'};
        sim.out.map(v=>v.split(',')[1])""")
    assert ops == ['LEFT','RELEASE'], ops
    chrome.key('KeyW', False)
    if not late:
        js('sim.at+=10;sim.receive({...ack,q:2})')
    js(f'for(let i=50;i<{offset};i+=50)step(until+i,stop)')
    if late:
        js('sim.at=until+480;sim.receive({...ack,q:2,accepted:false,aborted_sel:1})')
    result = js(f"""sim.at=until+{offset};sim.tick();
        sim.receive({{...stop,phase:'ABORTED'}});
        [$('phase').textContent,!$('again').hidden,sim.out.length]""")
    assert result[2] == 2
    return result[:2]


def browser(work, old, new, output):
    cases = [('ok','PASS'),('keyup','ABORTED'),('blur','ABORTED'),('space','ABORTED'),
             ('stop_ack_lost','UNCONFIRMED'),('stop_tel_lost','UNCONFIRMED'),
             ('estop_run','UNCONFIRMED')]
    baseline = {}
    for name, html in [('old',old),('new',new)]:
        folder = work/name
        with verify.web.Chrome(folder) as chrome:
            for case, want in cases:
                log, proof = folder/'observer.txt', folder/'proof61.txt'
                for f in (log, proof):
                    f.unlink(missing_ok=True)
                outputs = verify.run(folder,chrome,html,case,'DOWN',sign=1,lo=100,hi=100,
                                     want=want,target=1)
                title = chrome.evaluate("$('phase').textContent")
                assert title == {'ABORTED':'중단 · 정지 확인','PASS':'시험 완료 · 정지 확인',
                                 'UNCONFIRMED':'정지 미확인'}[want], (case, title)
                rows = []
                for line in log.read_text().splitlines():
                    t, raw = line.split(' ',1)
                    assert len(raw.encode()) < 448
                    x = json.loads(raw)
                    assert x.pop('ticket') == 0
                    rows.append([None,int(t)/1000,x])
                data = trace62.summarize(rows, require_t62=(name=='new'))
                trace = data['timing']
                assert data['phase'] == want
                if name == 'old':
                    baseline[case] = (outputs, trace['write_esp'], trace['write_to_end_ms'])
                    continue
                prior = baseline[case]
                assert prior[:2] == (outputs, trace['write_esp']), (case, prior, trace)
                if want == 'UNCONFIRMED':
                    assert prior[2] == trace['write_to_end_ms'] == 300
                    assert trace['counts_equal'] is None
                else:
                    tel = [list(map(int,line.split())) for line in proof.read_text().splitlines()]
                    tel = [r for r in tel if r[0] <= trace['end_esp']]
                    assert stop61.proof61(trace, tel)
                    assert (trace['zero_esp'],trace['zero_stm']) == tuple(tel[-2][:2])
                    assert (trace['second_esp'],trace['second_stm']) == tuple(tel[-1][:2])
                    assert trace['write_to_pair_ms'] == prior[2]+100
                print('Same dispatch and output events:',case, prior[2], '->', trace['write_to_end_ms'])
                if case == 'keyup':
                    assert trace['write_to_pair_ms'] == 322
                    mutations(rows)
                    if output:
                        example = output/'simulated_keyup.jsonl'
                        sample = [next(row for row in rows if row[2]['phase']==phase)
                                  for phase in ('RUNNING','STOPPING','ABORTED')]
                        example.write_text(''.join(json.dumps(row)+'\n' for row in sample))
                        assert trace62.read(example,require_t62=True) == data
            blocked = ['시험 시간 초과',False]
            confirmed = ['중단 · 정지 확인',True]
            assert boundary_ui(chrome,html,499) == (blocked if name=='old' else confirmed)
            if name=='new':
                assert boundary_ui(chrome,html,499,True) == confirmed
                assert boundary_ui(chrome,html,649) == confirmed
                assert boundary_ui(chrome,html,650) == blocked
                print('UI deadline: one RELEASE at original deadline, +499/+649 display, +650 locked.')
                regression(chrome, html)


def regression(chrome, html):
    import check_state_gap
    import check_abort_order as order
    from contextlib import redirect_stdout
    from io import StringIO
    with redirect_stdout(StringIO()):
        for delay in (149,150,349,350,500):
            check_state_gap.check(chrome,html,delay)
        for n,side,i,duty in ((4,1,55,46),(10,2,48,-53)):
            rows = order.history(n,side,i,duty)
            for case in order.CASES:
                order.replay(chrome,html,n,rows,case)
    print('Chrome response order:', 2*len(order.CASES), 'cases. Stale state: 5 cases.')


def mutations(rows):
    first = next(row for row in rows if row[2]['phase']=='RUNNING')
    end = rows[-1][2]
    raw = end['t62']
    frame = trace62.FRAME
    fields = list(frame.unpack(bytes.fromhex(raw)))
    def changed(i, value):
        values = fields[:]
        values[i] = value & trace58.MASK
        return frame.pack(*values).hex()
    def check(msg, more=()):
        return trace62.summarize([first,[None,1,msg],*more],require_t62=True)
    def reject(fn):
        try:
            fn()
        except ValueError:
            return
        raise AssertionError('invalid proof accepted')
    new_end = lambda item: dict(end,t62=item)
    bad = [raw[:-1], raw+'0',raw[:-1]+'g',None,
           changed(0,fields[0]^512),changed(0,fields[0]^1024),
           changed(0,fields[0]|2048),changed(0,fields[0]^32),
           changed(0,fields[0]^64),changed(0,fields[0]^128),
           changed(9,fields[7]+300),changed(11,fields[7]+300),
           changed(11,fields[9]-1),changed(10,fields[8]-1),
           changed(12,fields[12]+1),changed(12,0),changed(12,400*65536+500),
           changed(13,fields[14]),changed(13,fields[11]-1),
           changed(14,fields[7]+500),changed(14,fields[7]-1)]
    for value in bad:
        reject(lambda: check(new_end(value)))
    invalid = [dict(end,boot=end['boot']+1),dict(end,owner=end['session']),
               dict(end,target=None),dict(end,phase='UNCONFIRMED'),dict(end,t58=raw),
               {k:v for k,v in end.items() if k!='t62'}]
    for obj in invalid:
        reject(lambda: check(obj))
    reject(lambda: check(end, [[None,2,new_end(changed(1,fields[1]+1))]]))
    reject(lambda: check(end, [[None,2,invalid[-1]]]))
    assert check(end, [[None,2,end]]) == check(end)
    # Shift ESP timestamps only, independently of the STM counter.
    shifted = fields[:]
    for i in (3,6,7,9,11,13,14):
        shifted[i] = (fields[i]-fields[7]-100) & trace58.MASK
    assert check(new_end(frame.pack(*shifted).hex()))['timing']['write_to_pair_ms'] == 322
    # A t58 without pair flags must still fail at 322 ms.
    old = fields[:]
    old[0] &= ~trace62.BOTH
    old[12] = (fields[8] + (fields[12]>>16)) & trace58.MASK
    legacy = dict(invalid[-1],t58=frame.pack(*old).hex())
    reject(lambda: trace62.summarize([first,[None,1,legacy]]))
    print('Reader rejected',len(bad)+len(invalid)+3,'corrupt, mixed, missing or late proofs. Rollover OK.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--single', action='store_true', help='include verify.py single-track suite')
    parser.add_argument('--check-saved', action='store_true')
    options = parser.parse_args()
    if not __debug__:
        parser.error('assertions must be enabled')
    if options.output:
        options.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        work = Path(directory)
        baseline, candidate, staged = staging(work)
        if options.check_saved and verify.ESP.read_bytes() != candidate:
            parser.error('actual ESP32 source does not yet match the 62 blocks')
        runs = captures()
        html = build(work/'new', staged, candidate, runs)
        replay(work/'new', runs, options.output)
        if options.browser:
            old = build(work/'old', staged, baseline)
            browser(work, old, html, options.output)
        if options.single:
            # Use the plain host harness this time, with no instrumentation.
            staged.write_bytes(candidate)
            folder = work/'plain'
            folder.mkdir()
            with patch.object(verify, 'ESP', staged):
                verify.test(folder, verify.build(folder))


if __name__ == '__main__':
    main()
