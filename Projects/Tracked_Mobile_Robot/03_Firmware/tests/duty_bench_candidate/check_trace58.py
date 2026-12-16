"""SENSOR-LINK 58. Instrument only a temporary PC fixture. No MCU build or robot I/O."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch
from ipaddress import IPv4Address
import sys

import observe

import timing57
import trace58
import verify
from verify import change

HERE = Path(__file__).resolve().parent
OUT = timing57.LOGS/'2026-12-16_sensor_link_58'
NATIVE = verify.native


def instrument(src):
    # Only instrument the generated esp.c in the PC model. Fail on an ambiguous hook.
    header = (HERE/'trace58.h.in').read_text()
    anchor = 'static struct {\n    dp_phase_t phase;\n    dp_plan_t plan;'
    src = change(src, anchor, 'static bool dp_zero(const stm_telemetry_t *t);\n' +
                 header + '\n' + anchor + '\n    trace58_t trace;')
    src = change(src, '    dp.base = base;', '    dp.base = base;\n    dp.trace.seq=base+1U;')
    src = change(src, '    if (dp.phase == DP_ARM) dp.arm_tick = tick;', '''
    if (dp.phase == DP_ARM) {
        dp.arm_tick=tick;
        dp.trace.flags|=TR_ARM; dp.trace.arm_stm=tick; dp.trace.arm_esp=(uint32_t)now;
    }''')
    def before(anchor, extra):
        nonlocal src
        src = change(src, anchor, extra+'\n'+anchor)
    before('    dp.sent_at = now;', '''    if (dp.phase==DP_STOP) {
        dp.trace.flags|=TR_WRITE; dp.trace.write_esp=(uint32_t)now;
    }''')
    before('        dp.phase = DP_STOP_TEL;', '''        dp.trace.flags|=TR_ACK;
        dp.trace.ack_stm=tick; dp.trace.ack_esp=(uint32_t)now;''')
    before('            dp.phase = DP_UNCONFIRMED;', '            trace58_end(&dp.trace,now);')
    before('        if (stop_failed) dp.phase = DP_UNCONFIRMED;',
           '        if (stop_failed) trace58_end(&dp.trace,now);')
    before('        dp.phase = dp.calculated && !dp.failure ? DP_PASS : DP_ABORTED;',
           '        trace58_end(&dp.trace,now);')
    anchor = 'static void dp_tel(const stm_telemetry_t *t, uint64_t now)\n{'
    src = change(src, anchor, anchor+'\n    trace58_off(&dp.trace,t,now);')
    before('    /* ARM invalidates the preceding sample.',
           '    trace58_start(&dp.trace,t,dp.phase,now);')
    src = change(src, 't->drop == dp.drop && t->err == dp.err) return;', '''t->drop == dp.drop && t->err == dp.err) {
            dp.trace.flags|=TR_SKIPPED;
            return;
        }''')
    before('} pv_public;', '    trace58_t trace;')
    before('    pv_public.phase = dp.phase;', '    pv_public.trace=dp.trace;')
    before('    xSemaphoreGive(s_stm_lock);\n    return len>0 && (size_t)len<size ? len : -1;',
           '''    if (preview_owner.finished && s->id!=preview_owner.session)
        len=trace58_append(&pv_public.trace,dst,size,len);''')
    return src


def fixtures():
    calls = []
    for name in timing57.INVALID + timing57.MISSED + timing57.CONTROLS:
        with redirect_stdout(StringIO()):
            samples, _, _ = timing57.capture(name)
        if name in timing57.INVALID:
            t = timing57.tel_literal(samples[1][1])
            for phase in ('ZERO','START'):
                for age in range(6):
                    calls.append(f'arm58("{name}-{phase}-{age}",(stm_telemetry_t){t},'
                                 f'{age},{int(phase=="START")});')
            continue
        after = [x for _, x in samples[2:6]]
        tel = ','.join(map(timing57.tel_literal, after))
        times = ','.join(str(timing57.esp_rx(x)-timing57.esp_rx(after[0])) for x in after)
        def stop(label,delay,missed,ack=True):
            calls.append(f'stop58("{label}",(stm_telemetry_t[]){{{tel}}},(unsigned[]){{{times}}},'
                         f'{delay},{int(missed)},{int(ack)});')
        stop(name,10,name in timing57.MISSED)
        if name=='54-05':
            stop('ack-lost',10,True,False)
            stop('boundary-299',299,False)
            stop('boundary-300',300,True)
    return (HERE/'trace58_fixture.c.in').read_text().replace('/* TRIALS */','\n'.join(calls))


def staged(*args, **kwargs):
    code = instrument(NATIVE(*args, **kwargs))
    anchor = 'void pc_launch(unsigned offset)\n{'
    code = change(code, anchor, fixtures()+'\n'+anchor)
    code = change(code, anchor+'\n    reset_fixture();', anchor+'''
    reset_fixture();
    if (getenv("TMR_TEST_TRACE58")) fixture58();''')
    return sample_observer(code)


def sample_observer(code):
    return change(code,'        web_input();',r'''        if (preview_owner.used) {
            wifi_ws_session_t observer={.id=80001};
            char data[448];
            CHECK(pv_snapshot(&observer,data,sizeof data)>0);
            FILE *f=fopen("observer.txt","a");
            CHECK(f);
            fprintf(f,"%llu %s\n",(unsigned long long)mock_now_ms,data);
            fclose(f);
        }
        web_input();''')


def run_fixtures(w):
    args = [str(w/'pair'), 'ok', '0','1','91','93','1','860','64','PASS','1','1']
    text = subprocess.check_output(args, cwd=w, env={'TMR_TEST_TRACE58':'1'}, text=True)
    lines = {k:v for k,v in (line.split(' ',1) for line in text.splitlines())}
    length = lines.pop('length')
    assert len(length)<448 and json.loads(length)['phase']=='UNCONFIRMED'
    print('Large observer frame', len(length), '/ 448 bytes with room for NUL. No extension on operator tab.')
    data = {k:trace58.decode(json.loads(v)['t58']) for k,v in lines.items()}
    for name in timing57.INVALID:
        for phase in ('ZERO','START'):
            for age in range(6):
                d=data[f'{name}-{phase}-{age}']
                assert (d['report_phase'],d['arm_to_report_ms'],d['sample_age_ms'],d['invalid'],
                        d['skipped']) == (phase,age,5,True,phase=='ZERO' and age<5)
    print('53/05 and 15: 24 simulated ACK/phase combinations. Encoder age stays 5 ms.')
    for name in timing57.MISSED + timing57.CONTROLS:
        d=data[name]
        missed=name in timing57.MISSED
        assert d['write_to_ack_ms']==1 and d['write_to_off_ms']==10
        assert d['write_to_zero_ms']==(310 if missed else 10)
        assert d['write_to_end_ms']==(300 if missed else 10)
        assert d['off_to_zero_stm_ms']==d['off_to_zero_esp_ms']==(300 if missed else 0)
    assert data['ack-lost']['write_to_ack_ms'] is None and data['ack-lost']['write_to_zero_ms']==10
    for ms in (299,300):
        assert data[f'boundary-{ms}']['write_to_zero_ms']==ms
    print('8 stop replays with simulated ACK +1 ms, DISARMED +10 ms. 299/300 boundary, ACK loss and ESP wrap OK.')
    return data


CASES = [
    ('ok', 'UP', 'PASS', 1),
    ('ok', 'RDOWN', 'PASS', 2),
    ('next_run', 'UP', 'PASS', 0),
    ('no_left', 'UP', 'ABORTED', 1),
    ('stall_right', 'DOWN', 'ABORTED', 2),
    ('keyup', 'UP', 'ABORTED', 2),
    ('stop_ack_lost', 'RESTART', 'UNCONFIRMED', 0),
    ('stop_tel_lost', 'RESTART', 'UNCONFIRMED', 0),
    ('estop_run', 'RDOWN', 'UNCONFIRMED', 1),
]


def reject(bad_call):
    try:
        bad_call()
    except ValueError:
        return
    raise AssertionError('invalid input accepted')


def negative(rows):
    from copy import deepcopy
    last = rows[-1][2]
    raw = last['t58']
    for invalid in (None, '', raw[:-1], raw+'0', 'X'+raw[1:], '0000'+raw[4:],
                    raw[:4]+'00000000'+raw[12:]):
        reject(lambda: trace58.decode(invalid))
    for field in trace58.KEY + ('level','index','reason','phase','t58'):
        broken = deepcopy(rows)
        broken[-1][2][field] = {'t58': raw[:-1]+('a' if raw[-1]!='a' else 'b'),
                                'phase': 'ABORTED', 'reason':'unexpected'}.get(field, 999)
        reject(lambda: trace58.summarize(broken))
    reject(lambda: trace58.summarize(rows[-1:]))
    reject(lambda: trace58.summarize(rows+[(None, 0, {'source':'STM_UART','boot_id':999})]))
    reject(lambda: trace58.summarize([r for r in rows if r[2]['phase'] not in trace58.TERMINAL]))
    # Same board deltas even if one clock wraps and the other starts at zero.
    tick = bytearray.fromhex(raw)
    tick[6:10] = (0xfffffffe).to_bytes(4,'big')
    tick[14:18] = b'\0'*4
    tick[18:22] = (0xfffffffb).to_bytes(4,'big')
    d = trace58.decode(tick.hex())
    assert (d['arm_to_report_ms'], d['sample_age_ms'])==(2,5)
    tick[14:18] = (0xfffffffa).to_bytes(4,'big')
    reject(lambda: trace58.decode(tick.hex()))
    print('Malformed, mixed, changed, incomplete records rejected. Independent 32-bit clocks and zero tick OK.')



def recorder_example(folder, rows, summary):
    """Feed terminal observer frames through the existing passive recorder with a fake socket."""
    first = next(row for row in rows if row[2]['phase']=='RUNNING')
    stopping = next(row for row in rows if row[2]['phase']=='STOPPING')
    frames = [first,stopping,rows[-1]]
    client = MagicMock()
    ws = client.connect.return_value.__enter__.return_value
    ws.recv.side_effect = [json.dumps(dict(x,ticket=0)) for _,_,x in frames]
    path = folder/'wire.jsonl'
    with patch.dict(sys.modules, {'websockets.sync.client':client}), patch('observe.time') as clock:
        clock.monotonic.side_effect = [0]+[t for _,t,_ in frames for _ in range(2)]
        with redirect_stdout(StringIO()):
            assert observe.record(IPv4Address('192.0.2.1'),path,20,until=lambda t,x:'t58' in x)
    client.connect.assert_called_once()
    ws.send.assert_called_once_with('HELLO')
    assert trace58.read(path)==summary
    saved = list(map(json.loads,path.read_text().splitlines()))
    assert all('ticket' not in x for _,_,x in saved)
    for row in saved:
        row[0] = 'simulation'
    print('Mock observer: timing field preserved, HELLO only, ticket removed.')
    return saved


def compare_cases(temp):
    def plain(*args, **kwargs):
        return sample_observer(NATIVE(*args, **kwargs))

    models = []
    for name, hook in [('base',plain),('candidate',staged)]:
        folder = temp/name
        folder.mkdir()
        with patch.object(verify, 'native', hook):
            html = verify.build(folder)
        models.append((folder,html))
    assert models[0][1]==models[1][1]
    unit = run_fixtures(models[1][0])
    report = {}
    with verify.web.Chrome(temp) as chrome:
        for case,mode,want,side in CASES:
            label=case+'-'+mode
            def run_model(folder,html):
                log = folder/'observer.txt'
                log.unlink(missing_ok=True)
                with redirect_stdout(StringIO()):
                    outputs=verify.run(folder,chrome,html,case,mode,want=want,target=side)
                rows=[]
                for line in log.read_text().splitlines():
                    clock, raw=line.split(' ',1)
                    assert len(raw)<448
                    x=json.loads(raw)
                    assert x.pop('ticket')==0
                    x['offered']=False
                    rows.append([None,int(clock)/1000,x])
                return outputs,rows
            before, reference=run_model(*models[0])
            after, rows=run_model(*models[1])
            assert before==after
            assert reference==[[s,t,{k:v for k,v in x.items() if k!='t58'}] for s,t,x in rows]
            if case=='next_run':
                keys = sorted(set(r[2]['owner'] for r in rows if r[2]['owner']))
                assert len(keys)==2
                both=[trace58.summarize([r for r in rows if r[2]['owner']==k]) for k in keys]
                assert both[0]['timing']['arm_seq'] != both[1]['timing']['arm_seq']
                reject(lambda:trace58.summarize(rows))
                rows=[r for r in rows if r[2]['owner']==keys[-1]]
            summary=trace58.summarize(rows)
            report[label]=summary
            t=summary['timing']
            assert summary['phase']==want and t and t['arm_stm'] is not None
            if want=='UNCONFIRMED':
                assert t['write_to_end_ms']>=300
                if case=='stop_ack_lost':
                    assert t['write_to_ack_ms'] is None
                if case=='stop_tel_lost':
                    assert t['write_to_ack_ms'] is not None
            if case=='stop_ack_lost':
                example = recorder_example(temp,rows,summary)
            if label=='ok-UP':
                negative(rows)
            print(label,want,'frames',len(reference),'write -> ACK/zero/end (ESP ms)',
                  t['write_to_ack_ms'],t['write_to_zero_ms'],t['write_to_end_ms'])
    return {'simulated_pairs': report,'synthetic_timing_with_saved_reports': unit},example


def legacy():
    for n in timing57.INVALID + timing57.MISSED + timing57.CONTROLS:
        path = (timing57.RAW/f'run{n}.jsonl.gz' if '-' not in n else
                timing57.LOGS/'2026-12-16_sensor_link_54/board'/f'bench{n[3:]}.jsonl.gz')
        assert trace58.read(path)['timing'] is None
    print('10 original observer logs: timing absent. No synthetic times inserted.')


def main():
    if not __debug__:
        raise SystemExit('Run with Python assertions enabled.')
    legacy()
    with TemporaryDirectory() as tmp:
        report,example = compare_cases(Path(tmp))
    OUT.mkdir(exist_ok=True)
    (OUT/'example_simulated.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in example))
    assert trace58.read(OUT/'example_simulated.jsonl')==report['simulated_pairs']['stop_ack_lost-RESTART']
    (OUT/'simulation.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PC only. 9 paired comparisons: all mock output events and original observer fields unchanged.')


if __name__=='__main__':
    main()
