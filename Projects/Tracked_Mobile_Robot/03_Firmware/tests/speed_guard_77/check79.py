"""Host-only tests of the ESP speed KEEP schedule. No board, serial or network I/O."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory

from check77 import (Client, ESP, OUT as PREV, build, c, clock_test, digests, legacy, outputs,
                     regression, sources, test)

OUT = PREV.with_name('2026-12-17_sensor_link_79')
ANCHOR = '        if (dp.phase==DP_RESULT || (dp.phase==DP_KEEP1 && now-dp.sent_at<120U)) return;'
EXTRA = '''
        if (dp.phase==DP_KEEP1 && dp.plan.speed_cps && dp.points==1U &&
            now-dp.last_tel_at>40U) return;'''


def source(installed):
    src = sources(True)
    text = src[ESP]
    if installed or 'now-dp.last_tel_at>40U' in text:
        # Permit only spacing between the three reviewed lines. Run the
        # host pair on the exact saved file, including that whitespace.
        pattern = r'[ \t]*\n(?:[ \t]*\n)*'.join(map(re.escape,(ANCHOR+EXTRA).splitlines()))
        saved, = re.findall(pattern, text)
        text = c.change(text, saved, ANCHOR)
    assert digests({**src, ESP:text}) == json.loads((PREV/'expected.json').read_text())
    if not installed:
        src[ESP] = c.change(text, ANCHOR, ANCHOR + EXTRA)
    return src


def compile_pair(w):
    modules = sorted(ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*c.FLAGS, '-I.', '-I', c.CORE/'Inc', '-I', ESP.parent,
                    'esp.c', 'stm.c', c.CORE/'Src/duty_trial.c', c.CORE/'Src/speed_controller.c',
                    *modules, '-o', 'pair'], cwd=w, check=True, timeout=40)


def order_case(w, goal, mode, late):
    client = Client(legacy.Case('edge_47', goal), mode)
    lines = client.run(w)
    last = next(i for i,l in enumerate(lines) if 'DUTY_POINT,' in l and ',i=2,' in l)
    tel = next(i for i,l in enumerate(lines) if 'TEL,t_ms=7301,' in l)
    end = client.states[-1][1]
    assert (end['phase'],end['updates']) == ('PASS',47)
    assert (last < tel) == late and outputs(lines)[-1] == (6328,0,0)
    return dict(goal=goal,mode=mode,point_before_tel=late,
                tel_tx_ms=lines[tel].split()[1],zero_point_tx_ms=lines[last].split()[1],
                pwm_off_ms=6328,phase=end['phase'],reports=end['updates'])


def regress(w, page, out):
    # With the new schedule, at step 6327 the UART can start the queued TEL
    # just *before* the zero point. Check that path, then force the opposite
    # order for the historical edge_47 oracle and all five corruption cases.
    orders = [order_case(w, g, m, False) for g in (300,-300) for m in test.TAGS]
    host = w/'stm.c'
    anchor = '            done=step+length_ms(strlen(uart));'
    host.write_text(c.change(host.read_text(), anchor, anchor + '''
            if (!strncmp(scenario, "edge_47", 7) && strstr(uart, ",47,DRIVE,")) done+=2U;'''))
    compile_pair(w)
    orders += [order_case(w, g, m, True) for g in (300,-300) for m in test.TAGS]
    test.table(out,'last_order',orders)
    # When TEL #2 is lost the original 220 ms KEEP deadline now fires
    # before the third DRIVE. Verify its exact stop time independently.
    cases = list(test.faults())
    def expected_faults():
        for case, mode in cases:
            if case.name == 'missing_tel':
                case = replace(case, reason='keep_late')
            yield case,mode
    with patch.object(test,'faults',expected_faults):
        regression(w,page,out)
    missing = Client(legacy.Case('missing_tel',320,phase='ABORTED'),'P')
    lines = missing.run(w)
    assert missing.states[-1][1]['reason'] == 'keep_late'
    assert times(lines,'DISARM,') == [1882] and times(lines,'DUTY_KEEP,')[-1] == 1662
    assert outputs(lines)[-1] == (1883,0,0)


def times(lines, token):
    return [int(l.split()[1]) for l in lines if l.startswith('TX ') and token in l]


def schedule(w):
    # Apply the 78 polling model solely in the host. Place the same wire
    # delays on the sixth KEEP rather than assuming the old 1649 ms timestamp.
    host = w/'stm.c'
    poll = '            bool sleep = polling && step%20U && count<64U && !select;'
    code = c.change(host.read_text(), poll, poll + '''
            if (!strncmp(scenario,"period_",7)) {
                unsigned params = (unsigned)atoi(scenario+7);
                sleep = ((step + params%100U) % (params/100U)) && count<64U;
            }''')
    anchor = '    q->length=n; q->offset=0; q->since=step; q->delay=delay;'
    code = c.change(code, anchor, anchor + '''
    if (q==&to_stm && keep_count==6U && strstr(bytes,"DUTY_KEEP,") &&
        !strncmp(scenario,"wire_",5)) q->delay=(unsigned)atoi(scenario+5);''')
    host.write_text(code)
    clock_test(w)


def confirmed(cli,lines,reason=''):
    end = cli.states[-1][1]
    assert (end['ctl'],end['goal']) == (cli.mode,cli.case.goal)
    assert (end['phase'],end['reason']) == (cli.case.phase,reason)
    assert end['fresh'] and not any(end[k] for k in ('left','right','lc','rc'))
    writes = outputs(lines)
    assert writes[0][1:] == (90,90) and writes[-1][1:] == (0,0)
    assert len(times(lines,'DISARM,')) == 1
    assert all(0 < min(l,r) <= max(l,r) <= 100 for _,l,r in writes[:-1])
    if not reason:
        assert end['updates']==47 and end['index']==2
        p = [int(l.split('t_ms=')[1]) for l in lines if l.startswith('RX ') and 'DUTY_POINT,' in l]
        assert len(p)==2 and p[1]-p[0]==5000
    return writes


def align(w, goal, mode, period, offset, previous):
    cli = Client(legacy.Case(f'period_{100*period+offset}',goal,chunk=64),mode)
    lines = cli.run(w)
    writes = confirmed(cli,lines)
    keeps = times(lines,'DUTY_KEEP,')
    gaps = [b-a for a,b in zip(keeps,keeps[1:])]
    assert min(gaps)>=120 and max(gaps)<220
    drives = [l for l in lines if l.startswith('RX ') and ',DRIVE,' in l]
    assert len(drives) == 47
    old = previous[goal,period,offset] if mode=='OFF' else {}
    if old:
        assert old['start_ms'] == str(writes[0][0])
        assert old['first_update_ms'] == str(writes[1][0])
    return dict(goal=goal,mode=mode,poll_ms=period,offset_ms=offset,
                previous=old.get('phase',''),start_ms=writes[0][0],
                last_keep_ms=max(t for t in keeps if t<=writes[1][0]),
                first_change_ms=writes[1][0],max_gap_ms=max(gaps),
                reports=len(drives),phase='PASS')


def delay(w, goal, delay_ms):
    # Sixth KEEP leaves at 1668. First update at 1698.
    pending = delay_ms in (28,29)
    phase = 'ABORTED' if pending else 'PASS'
    cli = Client(legacy.Case(f'wire_{delay_ms}',goal,chunk=9,phase=phase),'OFF')
    lines = cli.run(w)
    end = cli.states[-1][1]
    writes = confirmed(cli,lines,'rx_update' if pending else '')
    sent = times(lines,'DUTY_KEEP,')[5]
    assert sent == 1668 and writes[1][0]==1698
    if pending:
        assert writes[1:]==[(1698,0,0)] and end['updates']==0
        assert f'PENDING step=1698 bytes={23 if delay_ms==28 else 11}' in lines
        assert any('DUTY_ABORT,' in l and 'code=15,sides=0,' in l for l in lines)
    return dict(goal=goal,delay_ms=delay_ms,keep_ms=sent,phase=phase,
                reason=end['reason'],updates=end['updates'],final_zero=True)


def sweep(w,out):
    with (PREV.with_name('2026-12-17_sensor_link_78')/'alignment.csv').open() as f:
        previous = {(int(v['goal_cps']),int(v['poll_ms']),int(v['offset_ms'])):v
                    for v in csv.DictReader(f)}
    rows = [align(w,g,m,p,k,previous) for m in test.TAGS for g in (300,320)
            for p in range(9,21) for k in range(p)]
    assert sum(r['previous']=='ABORTED' for r in rows)==14
    test.table(out,'alignment',rows)
    print('alignment',len(rows),'max gap',max(r['max_gap_ms'] for r in rows))
    wires = [delay(w,g,d) for g in (300,320) for d in (0,27,28,29,30,45,46,47,48,49,50)]
    test.table(out,'wire',wires)
    print('wire',len(wires))


def release_probe(w,out):
    class Release(Client):
        def message(self, t, x):
            msg = super().message(t, x)
            if t == 1820:
                assert x['phase']=='RUNNING' and x['updates']>=1
                self.released=True
                return (f'BV,RELEASE,b={x["boot"]},s={x["session"]},'
                        f'q={len(self.requests)+1},sel={x["sel"]}')
            return msg
    rows=[]
    for mode in test.TAGS:
        for goal in (300,320):
            cli=Release(legacy.Case('keyup_wait',goal,phase='ABORTED'),mode)
            lines=cli.run(w)
            writes=confirmed(cli,lines,'released')
            keeps=times(lines,'DUTY_KEEP,')
            disarm,=times(lines,'DISARM,')
            print(mode,goal,keeps[-1],disarm,writes[-1])
            assert keeps[-1]==1662 and disarm==1820 and writes[-1]==(1821,0,0)
            rows.append(dict(mode=mode,goal=goal,previous_keep_ms=keeps[-1],
                             release_ms=1820,disarm_ms=disarm,output_zero_ms=writes[-1][0]))
    test.table(out,'release',rows)


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser()
    parser.add_argument('--installed',action='store_true')
    installed = parser.parse_args().installed
    out = OUT/'installed' if installed else OUT
    out.mkdir(exist_ok=True,parents=True)
    src = source(installed)
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        page = build(w,src)
        release_probe(w,out)
        regress(w,page,out)
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        build(w,src)
        schedule(w)
        sweep(w,out)
    (out/'esp.sha256').write_text(hashlib.sha256(src[ESP].encode()).hexdigest()+'  '+ESP.name+'\n')
    print('PC only', out)


if __name__ == '__main__':
    main()
