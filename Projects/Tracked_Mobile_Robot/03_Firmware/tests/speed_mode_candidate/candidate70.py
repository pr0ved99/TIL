"""Render a review diff against local sources. Never apply it or invoke an MCU toolchain."""
from argparse import ArgumentParser
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import stage70 as stage
from stage70 import CORE, ESP, FLAGS, HERE, LINK, PREV, OUT, change, prior
import verify
import browser70
import check70
import phase70
from page70 import page70

ROOT = HERE.parents[2]
STM_DIR = CORE.relative_to(ROOT)
ESP_FILE = ESP.relative_to(ROOT)
CLOCK = 'uart_mvp_speed_snapshot'


def embedded(source):
    marker = 'static const char PAGE[] =\n'
    start = source.index(marker)+len(marker)
    end = source.index('#else\nstatic const char PAGE[] =', start)
    html = ''.join(json.loads(s.strip().removesuffix(';')) for s in source[start:end].splitlines())
    return html, start, end


def screen(source):
    html, start, end = embedded(source)
    # Do not alter the actual WebSocket adapter. The offline version substitutes
    # the test pipe here, and the draft embeds the original transport again.
    key = '<script>\n// The ESP serves'
    client = html[html.index(key):]
    test = page70(verify.page(source))
    body = test.split(verify.web.PORT)[0]
    assert test==body+verify.web.PORT+'</html>'
    body = change(body, "connect-src 'none'", "connect-src 'self'")
    candidate = body+client
    assert candidate.count('new WebSocket(')==1 and 'window.sim=' not in candidate
    literals = '\n'.join('    '+json.dumps(line,ensure_ascii=False)
                         for line in candidate.splitlines(keepends=True))
    modified = source[:start]+literals+';\n'+source[end:]
    assert embedded(modified)[0]==candidate
    return modified


def offline(source):
    html=embedded(source)[0]
    body=html[:html.index('<script>\n// The ESP serves')]
    body=change(body,"connect-src 'self'", "connect-src 'none'")
    result=body+verify.web.PORT+'</html>'
    assert 'new WebSocket(' not in result
    return result


def stm_sources(work):
    # Keep the timestamp tap in the main foreground, with its own prototype.
    src = (CORE/'Src/main.c').read_text()
    row = '    uart_mvp_set_encoder_sample(\n'
    src = change(src, row, f'''#if TMR_DUTY_BENCH_ENABLED
    {CLOCK}(now_ms, s_encoder_tim3.last_sample_ms, s_encoder_tim5.last_sample_ms);
#endif
''' + row)
    header = (CORE/'Inc/uart_mvp_protocol.h').read_text()
    name = 'void uart_mvp_set_encoder_sample('
    header = change(header,name,f'''#if TMR_DUTY_BENCH_ENABLED
void {CLOCK}(uint32_t sample, uint32_t tim3, uint32_t tim5);
#endif
''' + name)
    tags = (HERE/'tags70.h').read_text()
    p67 = (PREV/'speed_p67.h').read_text().replace('PC calculation only.', 'Calculation only.')
    ctl = change((HERE/'speed70.h').read_text(), '#include "speed_p67.h"', p67)
    ctl = change(ctl, '#include "tags70.h"', tags)
    ctl = ctl[:ctl.index('/* PC arithmetic fixture')] + ctl[ctl.index('/* Called after'):]
    body = (HERE/'speed70.c').read_text()
    calc = (PREV/'speed_p67.c').read_text()
    calc = change(calc, '#include "speed_p67.h"', '#include "speed_controller.h"')
    calc += '\n' + body[body.index('enum { KI_MILLI'):body.index('p67_result_t calculate70(')]
    calc += body[body.index('p67_result_t update70('):]
    calc = '#include "main.h"\n#if TMR_DUTY_BENCH_ENABLED\n'+calc+'\n#endif\n'

    state = (work/'state68.inc').read_text()
    state = state[state.index('#include "speed70.h"'):]
    state = change(state,'#include "speed70.h"','#include "speed_controller.h"')
    state = change(state,'static void stamp68(',f'void {CLOCK}(')
    handoff = (work/'handoff68.inc').read_text()
    handoff = handoff[handoff.index('static bool speed_plan_ok('):]
    stm = (work/'stm69.inc').read_text()
    stm = change(stm,'#include "wire69.h"',wire(work))
    protocol = (work/'uart_mvp_protocol.c').read_text()
    for inc, text in [('state68.inc',state), ('handoff68.inc',handoff), ('stm69.inc',stm)]:
        protocol=change(protocol, f'#include "{inc}"', text.rstrip())
    return {STM_DIR/'Src/main.c':src,STM_DIR/'Inc/uart_mvp_protocol.h':header,
            STM_DIR/'Src/uart_mvp_protocol.c':protocol,
            STM_DIR/'Inc/speed_controller.h':ctl,STM_DIR/'Src/speed_controller.c':calc}


def wire(work):
    s=(work/'wire69.h').read_text()
    s=s[s.index('#ifndef SPEED_WIRE_69_H'):]
    return change(s, '#include "tags70.h"', (HERE/'tags70.h').read_text().rstrip()).rstrip()


def esp_source(work):
    # stage69 also instruments a mock observer at a fixture-only anchor. Keep
    # this section outside the source file and discard it after extraction.
    separator='\n/* begin host observer fixture */\n'
    original=ESP.read_text()
    (work/'esp.c').write_text(original+separator+'    else CHECK(!pv_public.proposed);\n')
    prior.esp(work)
    stage.esp(work)
    body, stub=(work/'esp.c').read_text().split(separator)
    assert 'OBSERVER %s' in stub and 'OBSERVER %s' not in body
    body=change(body,'#include "wire69.h"',wire(work))
    body=change(body,'#include "esp69.inc"',(work/'esp69.inc').read_text().rstrip())
    # Allow for new mode/goal fields alongside the maximum t62 snapshot.
    body=change(body,'char control[448];','char control[512];')
    return screen(body)


def render(work):
    work.mkdir()
    (work/'uart_mvp_protocol.c').write_bytes((CORE/'Src/uart_mvp_protocol.c').read_bytes())
    (work/'functions.inc').write_text((CORE/'Src/main.c').read_text())
    prior.stm(work)
    stage.common(work)
    stage.stm(work)
    files=stm_sources(work)
    files[ESP_FILE]=esp_source(work)
    for path,text in files.items():
        assert not any(x in text for x in ('#include "speed70.h"','HOST_SPEED69','TMR_HOST_68','window.sim='))
        if not (ROOT/path).exists():
            assert path.name in ('speed_controller.h','speed_controller.c')
    return files


def encoded(path,text):
    raw=(ROOT/path).read_bytes() if (ROOT/path).exists() else b''
    if b'\r\n' in raw:
        assert raw.count(b'\r\n')==raw.count(b'\n')
        return text.replace('\n','\r\n').encode()
    return text.encode()


def diff(files):
    output=[]
    for path,text in files.items():
        current=ROOT/path
        new=path.name in ('speed_controller.c','speed_controller.h')
        if new and current.exists():
            raise ValueError(f'Review existing {current} before proceeding')
        before='' if new else current.read_bytes().decode()
        after=encoded(path,text).decode()
        assert before!=after
        output.append(f'diff --git a/{path} b/{path}\n')
        if new:
            output.append('new file mode 100644\n')
        lines=unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),
                           '/dev/null' if new else 'a/'+str(path), 'b/'+str(path))
        for line in lines:
            output.append(line)
            if not line.endswith('\n'):
                output.append('\n\\ No newline at end of file\n')
    return ''.join(output).encode()


def round_trip(tmp,files,proposal):
    dst=tmp/'diff-check'
    for path in files:
        if (ROOT/path).is_file():
            (dst/path).parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/path,dst/path)
    for args in ([],['--reverse']):
        subprocess.run(['git','apply','-p1',*args,'-'],input=proposal,cwd=dst,check=True)
        for path,text in files.items():
            if not args:
                assert (dst/path).read_bytes()==encoded(path,text)
            elif (ROOT/path).is_file():
                assert (dst/path).read_bytes()==(ROOT/path).read_bytes()
            else:
                assert not (dst/path).exists()


def rebuild(tmp,files):
    """Re-extract the production-shaped draft into the original mock HAL."""
    original=tmp/'baseline'
    original.mkdir()
    html=prior.baseline(original)
    w=tmp/'candidate'
    w.mkdir()
    shutil.copy2(original/'pair', w/'control')
    core=tmp/STM_DIR
    for directory in ('Inc','Src'):
        shutil.copytree(CORE/directory,core/directory)
    for path,text in files.items():
        dest=tmp/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(encoded(path,text))
    with patch.object(verify,'CORE',core):
        host=verify.make_stm(w)
    (w/'stm.c').write_text(host)
    assert CLOCK in (w/'functions.inc').read_text()
    src=(tmp/ESP_FILE).read_text()
    page=offline(src)
    assert page==page70(html)
    with patch.object(verify,'ESP',tmp/ESP_FILE), patch.object(verify,'CORE',core), \
         patch.object(verify,'page',offline), patch.object(verify.subprocess,'run') as compile_call:
        verify.build(w)
        assert compile_call.call_count==1
    # Only mock-transport instrumentation is added from here on.
    path=w/'esp.c'
    code=change(path.read_text(),'    else CHECK(!pv_public.proposed);',r'''    else CHECK(!pv_public.proposed);
    wifi_ws_session_t observer={.id=client->id+1U};
    char view[512];
    CHECK(pv_snapshot(&observer,view,sizeof view)>0);
    printf("OBSERVER %s\n",view);''')
    path.write_text(code)
    prior.fixture(w)
    stage.corruptions(w)
    modules=sorted(ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*FLAGS,'-I.', '-I',core/'Inc','-I',ESP.parent,
                    'esp.c','stm.c',core/'Src/duty_trial.c',core/'Src/speed_controller.c',
                    *modules,'-o','pair'],cwd=w,check=True,timeout=40)
    return w,html


def check(out):
    with TemporaryDirectory(prefix='tmr70-review-') as folder:
        tmp=Path(folder)
        subprocess.run([*FLAGS, '-I',PREV,'-I',CORE/'Inc',HERE/'unit70.c',HERE/'speed70.c',
                        '-o',tmp/'unit'],check=True,timeout=30)
        subprocess.run([tmp/'unit'],check=True,timeout=10)
        files=render(tmp/'modules')
        proposal=diff(files)
        round_trip(tmp,files,proposal)
        before={path:(ROOT/path).read_bytes() if (ROOT/path).exists() else None for path in files}
        w,html=rebuild(tmp,files)
        check70.exercise(w,out)
        browser70.check(w,html,out)
        rows = phase70.phase_test(w,tmp/STM_DIR,out/'phase.csv')
        assert len(rows)==42 and all(r['verdict']=='PASS' and r['updates']==7 for r in rows), rows[-3:]
        print('Telemetry offsets:',len(rows),'passed')
        for path,saved in before.items():
            assert (ROOT/path).read_bytes()==saved if saved is not None else not (ROOT/path).exists()
        (out/'review.diff').write_bytes(proposal)
        (out/'inputs.sha256').write_text(''.join(
            f'{sha256(raw).hexdigest()}  {path}\n' for path,raw in before.items() if raw is not None))
        print('Reviewed in temporary directories only:',len(files),'files,',
              len(embedded(files[ESP_FILE])[0].encode()),'bytes embedded page')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser=ArgumentParser()
    parser.add_argument('--out',type=Path,default=OUT)
    check(parser.parse_args().out)
