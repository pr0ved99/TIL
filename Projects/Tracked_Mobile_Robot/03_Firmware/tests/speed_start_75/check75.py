"""Host-only check of the edits shown in the lesson. Never write firmware."""
import inspect
import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'speed_five_seconds'))
import check72 as test
from check72 import c, legacy, outputs
OUT = c.ROOT/'assets/logs/sensor_design/2026-12-17_sensor_link_75'
ESP = c.ESP
STM = c.CORE/'Src/uart_mvp_protocol.c'

# Anchor to the current definitions, not a generated replacement file.
EDITS = {
    STM: [
        ('p->high == 70U &&', 'p->high == (speed.target == 300 ? 90U : 70U) &&'),
    ],
    ESP: [
        ('SENSOR-LINK 72</span>', 'SENSOR-LINK 75</span>'),
        (r'''    "    return {ctl,goal:sign*Number(goal),d,lo:70,hi:70,step:1,m:'DOWN',\n"
    "            target:0,down:true,restart:false,seek:false,key:d==='F'?'W':'S',value:sign*70};\n"''',
         r'''    "    const start=d==='F' && goal==='300' ? 90 : 70;\n"
    "    return {ctl,goal:sign*Number(goal),d,lo:start,hi:start,step:1,m:'DOWN',\n"
    "            target:0,down:true,restart:false,seek:false,key:d==='F'?'W':'S',value:sign*start};\n"'''),
        ("+Math.abs(p.goal)+',ctl='+p.ctl", "+Math.abs(p.goal)+',start='+p.lo+',ctl='+p.ctl"),
        ('plan.low==70 && plan.high==70 && plan.step==1;',
         'plan.low==(plan.speed_cps==300 ? 90U : 70U) && plan.high==plan.low && plan.step==1;'),
        ('    if (speed) {\n        int dir;\n        uint32_t goal;',
         '    if (speed) {\n        int dir;\n        uint32_t goal, start;'),
        ('        msg.plan=(dp_plan_t){.mode=DP_DOWN, .direction=dir, .low=70, .high=70, .step=1,',
         '''        if (!pv_number(&p,",start=",&start) || start>100U) return false;
        msg.plan=(dp_plan_t){.mode=DP_DOWN, .direction=dir,
                             .low=(uint16_t)start, .high=(uint16_t)start, .step=1,'''),
    ],
}


def saved_block(code, reviewed):
    # Preserve the actual source bytes during the native build. Only the
    # comparison of the reviewed C initializer allows trailing whitespace.
    if 'start>100U' not in reviewed:
        return reviewed
    pattern = r'[ \t]*\n'.join(map(re.escape, reviewed.split('\n')))
    found, = re.findall(pattern, code)
    return found


def sources(installed=False):
    result = {}
    for path, edits in EDITS.items():
        code = path.read_text()
        for old, new in edits:
            if installed:
                new = saved_block(code, new)
                assert code.count(new)==1 and old not in code, (path, new)
            else:
                code = c.change(code,old,new)
        result[path] = code
    return result


def build(work, installed=False, previous=None):
    src = sources(installed)
    if previous is not None:
        for old,new in EDITS[previous]:
            src[previous] = c.change(src[previous],saved_block(src[previous],new),old)
    text,raw = Path.read_text, Path.read_bytes
    def read_text(p,*args,**kwargs):
        return src[p] if p in src else text(p,*args,**kwargs)
    def read_bytes(p):
        return src[p].encode() if p in src else raw(p)
    with patch.object(Path,'read_text',read_text), patch.object(Path,'read_bytes',read_bytes):
        return test.build(work)


class Client(test.Client):
    def message(self,t,x):
        msg=super().message(t,x)
        if not msg.startswith('BV,SPEED5,') or ',cps=' not in msg:
            return msg
        pm = 90 if self.case.goal==300 else 70
        a,sep,b=msg.partition(',ctl=')
        return a+f',start={pm}'+sep+b


def rejected_requests(work):
    cases = []
    for goal in (300,-300,280,320):
        expected = 90 if goal==300 else 70
        for field in ('',',start=0',',start=090',',start=101',',start=65626',
                      ',start=90,start=90',',start=70' if expected==90 else ',start=90'):
            class Wrong(Client):
                def message(self,t,x):
                    return super().message(t,x).replace(f',start={expected}',field)
            z = Wrong(legacy.Case('wrong_web',goal, phase='IDLE'),'PI')
            lines = z.run(work)
            assert not outputs(lines) and not any(l.startswith('TX ') for l in lines)
            assert any(l.startswith('ACK ') and not json.loads(l[4:])['accepted'] for l in lines)
            cases.append(dict(goal=goal,field=field,output_writes=0))
    test.table(OUT,'rejected',cases)
    print('rejected',len(cases))


def checks(work):
    # Reuse all assertions from 72 except the expected startup value.
    src = c.change(inspect.getsource(test.verify_motion),'case.sign*70,',
                   'case.sign*(90 if case.goal==300 else 70),')
    ns = vars(test).copy()
    exec(src,ns)
    with patch.object(test,'Client',Client),patch.object(test,'verify_motion',ns['verify_motion']):
        test.checks(work,OUT)
    rejected_requests(work)


def browser_checks(work,page):
    import browser72 as web
    # The existing offline browser drives only the in-memory UART pair.
    src = inspect.getsource(web.run)
    src = c.change(src,"'SENSOR-LINK 72'","'SENSOR-LINK 75'")
    src = c.change(src,'    normal = action', '''    start = 90 if goal==300 else 70
    assert js("[plan().lo,plan().hi,plan().value]")==[start,start,start if goal>0 else -start]
    assert ('+' if goal>0 else '−')+str(start)+'‰' in js("$('plan').textContent")
    normal = action''')
    src = c.change(src,',ctl={mode}',',start={start},ctl={mode}')
    src = c.change(src,'    if normal:\n        assert measures', '''    signed = start if goal>0 else -start
    assert writes[0][1:]==[signed,signed]
    if normal:
        assert measures''')
    ns = vars(web).copy()
    exec(src,ns)
    with TemporaryDirectory() as tmp, web.web.Chrome(Path(tmp)) as browser:
        browser.resize(980,900)
        results = [ns['run'](work,browser,page,m,g,'normal')
                   for m in test.TAGS for g in (300,-300,280,320,-280,-320)]
        for action in ('keyup','blur','space','stop_tel_lost','changed_mode','changed_goal',
                       'lost_count','extra_count','reverse_output'):
            results.append(ns['run'](work,browser,page,'PI',300,action))
        test.table(OUT,'browser',results)
        print('browser', len(results))


def mixed(installed):
    rows=[]
    for previous in [STM,ESP]:
        with TemporaryDirectory() as folder:
            work=Path(folder)
            build(work,installed,previous)
            for mode in test.TAGS:
                sender = test.Client if previous == ESP else Client
                client=sender(legacy.Case('steady',300,phase='ABORTED'),mode)
                lines=client.run(work)
                end=client.states[-1][1]
                assert end['phase']=='ABORTED' and end['reason']=='stm_rejected'
                assert not outputs(lines)
                rows.append(dict(older=previous.name,mode=mode,reason=end['reason'],output_writes=0))
    test.table(OUT,'mixed',rows)
    print('mixed',len(rows))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    installed = '--installed' in sys.argv
    if installed:
        OUT = OUT.parent/'2026-12-17_sensor_link_76'/'pc'
        OUT.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        page=build(work,installed)
        if '--browser' in sys.argv:
            browser_checks(work,page)
        else:
            checks(work)
    if '--browser' not in sys.argv:
        mixed(installed)
