"""Exercise the proposed or manually saved 77 changes. PC only, no serial/device I/O."""
import argparse
import csv
import inspect
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'speed_start_75'))
import check75 as prior
from check75 import test,c,legacy,ESP,STM,outputs
OUT=c.ROOT/'assets/logs/sensor_design/2026-12-17_sensor_link_77'
HDR=c.CORE/'Inc/duty_trial.h'

BASE={
    STM:'a8f9f29ca7e90a648569259b4d31cba5f1000bd89ad3c9837cf190212eced82a',
    ESP:'c89fc7d6e17748b493bb37f5aaf39c6a2eeed3dc5a7d2cae76df5b049ead2ef5',
    HDR:'a9019db24ffabd160e5646ede1ff897848a9799f5dde69b0a45be3609c629f98',
}

# 75 source lines, in descending order within each file. No writes to the originals.
EDITS = [
(HDR,40,40,'중단 사유 번호', '''    DUTY_NO_START, DUTY_STOPPED, DUTY_UNCONFIRMED, DUTY_IDLE_MOVED,
    DUTY_RX_START = 13, DUTY_RX_ATTACH = 14, DUTY_RX_UPDATE = 15'''),
(STM,1283,1283,'apply68 · 중단 시점 구분', '''            duty_reason_t reason = DUTY_RX_START;
            if (proposed.tracking != speed.tracking) reason = DUTY_RX_ATTACH;
            else if (speed.tracking) reason = DUTY_RX_UPDATE;
            bench_fault(reason, 0U, now);'''),
(STM,1169,1169,'speed_plan_ok · 전진 300과 320의 출발값', '''        p->target == DUTY_BOTH && p->mode == DUTY_DOWN &&
        p->high == ((speed.target == 300 || speed.target == 320) ? 90U : 70U) &&'''),
(ESP,3859,3859,'accept_abort · 검증한 중단 사유 전달', '''    dp.sides=sides;
    if (code==DUTY_RX_START)  { dp_cancel("rx_start");  return; }
    if (code==DUTY_RX_ATTACH) { dp_cancel("rx_attach"); return; }
    if (code==DUTY_RX_UPDATE) { dp_cancel("rx_update"); return; }'''),
(ESP,3843,3843,'accept_abort · 속도 시험의 단계와 대상 확인', '''        !(((code==DUTY_PERMISSION || code==DUTY_NOT_STILL || code==DUTY_OUTPUT) && sides==0) ||
          (dp.plan.speed_cps && sides==0 &&
           ((code==DUTY_RX_START && dp.points==0U && !dp.corrections) ||
            (code==DUTY_RX_ATTACH && dp.points==1U && !dp.corrections) ||
            (code==DUTY_RX_UPDATE && dp.points==1U))) ||'''),
(ESP,3828,3828,'STM32와 같은 사유 번호', '''       DUTY_NO_START=9, DUTY_STOPPED=10, DUTY_UNCONFIRMED=11, DUTY_IDLE_MOVED=12,
       DUTY_RX_START=13, DUTY_RX_ATTACH=14, DUTY_RX_UPDATE=15 };'''),
(ESP,3759,3759,'dp_search_valid · 잘못된 출발값 거부', '''            plan.low==((plan.speed_cps==300 || plan.speed_cps==320) ? 90U : 70U) &&
            plan.high==plan.low && plan.step==1;'''),
(ESP,590,590,'정지 미확인일 때도 중단 사유는 별도 표시', r'''    "      const why=['stopped','no_start','reverse','motion_unknown','idle_moved',\n"
    "                 'model_guard','rx_start','rx_attach','rx_update'].includes(x.reason)\n"'''),
(ESP,390,390,'abortHint · 정지 판정과 중단 사유 구분', r'''    "  if(x.reason==='model_guard')return '구동 허가 조건 불충족';\n"
    "  if(x.reason==='rx_start')return '출발 직전에 처리 중인 수신 데이터가 있어 중단';\n"
    "  if(x.reason==='rx_attach')return '속도 제어로 전환할 때 처리 중인 수신 데이터가 있어 중단';\n"
    "  if(x.reason==='rx_update')return '출력을 바꾸기 직전에 처리 중인 수신 데이터가 있어 중단';\n"'''),
(ESP,340,340,'plan · 전진 300과 320의 출발 표시와 요청',r'''    "    const start=d==='F' && (goal==='300' || goal==='320') ? 90 : 70;\n"'''),
(ESP,290,290,'화면 회차 표시', r'''    "<header><span>TMR　/　SENSOR-LINK 77</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"'''),
]


def reviewed_text(path, text):
    # Only accept the observed C spacing variant. Keep C strings and the
    # source passed to the host compiler unchanged.
    if path == ESP:
        text = text.replace(
            '    if (code==DUTY_RX_START) { dp_cancel("rx_start"); return; }',
            '    if (code==DUTY_RX_START)  { dp_cancel("rx_start");  return; }')
    return '\n'.join(line.rstrip() for line in text.splitlines())


def sources(installed=False):
    src={path:path.read_text() for path in (ESP,STM,HDR)}
    if not installed:
        prior.sources(True)
        for p in (STM,ESP,HDR):
            assert hashlib.sha256(p.read_bytes()).hexdigest()==BASE[p], (p,'75 baseline changed')
    for path,a,b,_,replacement in EDITS:
        if installed:
            normalized=reviewed_text(path,src[path])
            assert normalized.count(replacement)==1, (path,a,replacement)
        else:
            lines=src[path].splitlines(True)
            old=''.join(lines[a-1:b])
            assert old and old.strip() and replacement not in src[path]
            lines[a-1:b]=[replacement+'\n']
            src[path]=''.join(lines)
    return src


def build(w,src):
    stage=test.inject_faults
    def finish_staging(lanes):
        stage(lanes)
        lanes.write_text(c.change(lanes.read_text(),'"hi=70,","hi=71,"','"hi=90,","hi=91,"'))
        # The older host fixture copies the installed headers before this hook.
        (w/'duty_trial.h').write_text(src[HDR])
    read,raw=Path.read_text,Path.read_bytes
    def text(p,*args,**kwargs):
        return src[p] if p in src else read(p,*args,**kwargs)
    def data(p):
        return src[p].encode() if p in src else raw(p)
    with patch.object(Path,'read_text',text), patch.object(Path,'read_bytes',data), \
         patch.object(test,'inject_faults',finish_staging):
        return test.build(w)


class Client(prior.Client):
    def message(self,t,x):
        msg=super().message(t,x)
        if self.case.goal==320:
            msg=msg.replace(',start=70,',',start=90,')
        return msg


def regression(w,page,out):
    # Keep 75 unchanged and adapt only which positive targets start at 90.
    scope=vars(prior).copy()
    scope.update(Client=Client,OUT=out)
    for fn in (prior.rejected_requests,prior.checks,prior.browser_checks):
        text=inspect.getsource(fn).replace('goal==300','goal in (300,320)').replace(
            'SENSOR-LINK 75','SENSOR-LINK 77')
        exec(text,scope)
    scope['checks'](w)
    scope['browser_checks'](w,page)


def clock_test(w):
    # Delay one simulated KEEP; no clock/sensor/protection code in either MCU is modified.
    host=w/'stm.c'
    src=c.change(host.read_text(),'            if (CASE("change") && age>500) {',
                    '''            if (age>700) {
                l=210U+(age-700U)*36U/100U;
                r=224U+(age-700U)*26U/100U;
            }
            if (CASE("change") && age>500) {''')
    src=c.change(src,'    q->length=n; q->offset=0; q->since=step; q->delay=delay;', '''
    q->length=n; q->offset=0; q->since=step; q->delay=delay;
    if (q==&to_stm && strstr(bytes,"DUTY_KEEP,")) {
        if (CASE("rx_start") && step==1289) q->delay=45;
        if (CASE("rx_attach") && step==1529) q->delay=68;
        if ((CASE("rx_update") || CASE("rx_legacy") || !strncmp(scenario,"rx_bad_",7)) && step==2009) q->delay=88;
    }
    ''')
    src=c.change(src,'        if (old!=level || last_right!=right) {','''
        if (s_line_len && preview.phase==PREVIEW_CLOSED)
            printf("PENDING step=%u bytes=%u\\n",step,(unsigned)s_line_len);
        if (old!=level || last_right!=right) {''')
    host.write_text(src)
    lane=w/'lanes69.inc'
    lane.write_text(c.change(lane.read_text(),'    bool result=strstr(uart,"DUTY_RESULT,")!=NULL;','''
    if (strstr(uart,"DUTY_ABORT,")) {
        if (CASE("rx_legacy")) mutate(uart,"code=15,","code=2,");
        if (CASE("rx_bad_stage")) mutate(uart,"code=15,","code=14,");
        if (CASE("rx_bad_index")) mutate(uart,"code=15,","code=13,");
        if (CASE("rx_bad_side")) mutate(uart,"sides=0,","sides=1,");
        if (CASE("rx_bad_arm")) mutate(uart,"arm=73,","arm=74,");
        if (CASE("rx_bad_code")) mutate(uart,"code=15,","code=16,");
    }
    bool result=strstr(uart,"DUTY_RESULT,")!=NULL;'''))
    modules=sorted(c.ESP.parent.glob('wifi_control_*.c'))
    subprocess.run([*c.FLAGS,'-I.', '-I',c.CORE/'Inc','-I',c.ESP.parent,
                    'esp.c','stm.c',c.CORE/'Src/duty_trial.c',c.CORE/'Src/speed_controller.c',
                    *modules,'-o','pair'],cwd=w,check=True,timeout=40)


def delayed_runs(w,page,out):
    expected={'rx_start':(13,0,0,1335),'rx_attach':(14,1,0,1598),'rx_update':(15,1,4,2098)}
    rows=[]
    for goal in (300,320):
        for name in ('baseline',*expected,'rx_legacy','rx_bad_stage','rx_bad_index',
                     'rx_bad_side','rx_bad_arm','rx_bad_code'):
            normal=name=='baseline'
            client=Client(legacy.Case(name,goal,chunk=9,phase='PASS' if normal else 'ABORTED'),'P')
            lines=client.run(w)
            end=client.states[-1][1]
            writes=outputs(lines)
            reason={'baseline':'','rx_legacy':'model_guard'}.get(name,
                    'invalid_abort' if name.startswith('rx_bad') else name)
            assert end['reason']==reason and end['phase']==client.case.phase, (name,end)
            assert end['fresh'] and all(end[k]==0 for k in ('left','right','lc','rc'))
            assert sum(l.startswith('TX ') and 'DISARM,' in l for l in lines)==1
            if normal:
                assert end['updates']==47 and writes[0][1:]==(90,90) and writes[-1][1:]==(0,0)
            else:
                code,idx,updates,step=expected.get(name,expected['rx_update'])
                assert (end['index'],end['updates'])==(idx,updates)
                assert f'PENDING step={step} bytes=11' in lines
                if name in expected:
                    assert any(f'code={code},sides=0,' in l and 'DUTY_ABORT,' in l for l in lines)
                if name=='rx_start':
                    assert not writes
                else:
                    assert writes[0][1:]==(90,90) and writes[-1]==(step,0,0)
            rows.append(dict(goal=goal,case=name,phase=end['phase'],index=end['index'],
                             updates=end['updates'],reason=reason,last_write=writes[-1] if writes else 'none'))
    test.table(out,'pending',rows)
    print('pending',len(rows))
    import browser72 as web
    src=inspect.getsource(web.run)
    src=c.change(src,'SENSOR-LINK 72','SENSOR-LINK 77')
    src=c.change(src,"('TX','RX',name)","('TX','RX','PENDING',name)")
    src=c.change(src,"name = 'change' if normal else ('stop_tel_lost' if action=='stop_tel_lost' else 'steady')",
                 "name = action")
    src=c.change(src,"860,64,phase","860,9,phase")
    src=c.change(src,",ctl={mode}",",start=90,ctl={mode}")
    src=c.change(src,"    assert writes and writes[-1][1:]==[0,0]", """    if name=='rx_start':
        assert not writes
    else:
        assert writes and writes[-1][1:]==[0,0]""")
    scope=vars(web).copy()
    exec(src,scope)
    rows=[]
    with TemporaryDirectory() as tmp, web.web.Chrome(Path(tmp)) as browser:
        browser.resize(980,900)
        for name,hint in [('rx_start','출발 직전'),('rx_attach','속도 제어로 전환'),
                          ('rx_update','출력을 바꾸기 직전'),('rx_legacy','구동 허가 조건 불충족')]:
            r=scope['run'](w,browser,page,'P',320,name)
            assert hint in r['reason'] and r['window']=='중단 · 정지 확인', r
            rows.append(r)
    test.table(out,'messages',rows)
    print('messages',len(rows))


def versions(src):
    results=[]
    for old in [(STM,HDR),(ESP,)]:
        one=src.copy()
        for p in old:
            one[p]=p.read_text()
        with TemporaryDirectory() as tmp:
            w=Path(tmp)
            build(w,one)
            for mode in test.TAGS:
                cls=prior.Client if ESP in old else Client
                z=cls(legacy.Case('steady',320,phase='ABORTED'),mode)
                lines=z.run(w)
                end=z.states[-1][1]
                assert not outputs(lines) and end['reason']=='stm_rejected' and end['phase']=='ABORTED'
                results.append(dict(older=old[0].name,mode=mode,goal=320,reason=end['reason'],writes=0))
    test.table(OUT,'mixed',results)
    print('mixed',len(results))


def digests(src):
    return {p.name:hashlib.sha256(reviewed_text(p,s).encode()).hexdigest()
            for p,s in src.items()}


def main():
    if not __debug__:
        raise SystemExit('Assertions required')
    ap=argparse.ArgumentParser()
    ap.add_argument('--installed',action='store_true',help='Test the three saved files after manual edits')
    opts=ap.parse_args()
    src=sources(opts.installed)
    folder=OUT/'installed' if opts.installed else OUT
    expected=OUT/'expected.json'
    if opts.installed:
        assert digests(src)==json.loads(expected.read_text()), 'Review saved code and differences'
    folder.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        page=build(work,src)
        regression(work,page,folder)
        clock_test(work)
        delayed_runs(work,page,folder)
    if not opts.installed:
        versions(src)
        expected.write_text(json.dumps(digests(src),indent=2)+'\n')
    print('PC only ·',folder)


if __name__=='__main__':
    main()
