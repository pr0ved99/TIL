"""Assemble PAGE in memory only, with a paste-ready block and an offline check of the saved version."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FW = ROOT/'03_Firmware/esp32_wifi_link/main/wifi_link_main.c'
BLOCK = HERE/'PAGE.c.txt'
BASE = '8e0ac89791136380dafc8c34ee7199e948f38ab6f5f9d07664d7528eb4b036a9'
START = 'static const char PAGE[] =\n'
END = '\n\nstatic int status_json('

def digest(s):
    return sha256(s.encode()).hexdigest()

def split_page(s):
    assert s.count(START)==s.count(END)==1
    # A pasted final newline may leave extra blank lines outside the C string.
    i=s.index(START)
    j=len(s[:s.index(END)].rstrip('\n'))
    return s[:i],s[i:j],s[j:]

def lit(s):
    return '    '+json.dumps(s+'\n',ensure_ascii=False)+'\n'

def lines(file):
    return ''.join(lit(s) for s in (HERE/file).read_text().splitlines())

def build():
    src=FW.read_text()
    if digest(src)!=BASE:
        assert BLOCK.exists() and split_page(src)[1]+'\n'==BLOCK.read_text(), 'Unexpected source. Review the saved PAGE first.'
        return src
    before,page,after=split_page(src)
    code=page.splitlines(keepends=True)
    def at(n):
        return n-253
    def add(n,anchor,extra):
        i=at(n)
        assert anchor in code[i], (n,anchor)
        code[i]+=extra
    def change(n,old,new):
        i=at(n)
        assert code[i].count(old)==1
        code[i]=code[i].replace(old,new)
    add(267,'prefers-reduced-motion',lines('controls.css'))
    add(276,"id='ping'",lines('controls.html.in'))
    change(277,"<p class=","<p id='manual_help' class=")
    change(279,"<div class=", "<div id='manual_grid' class=")
    change(284,"<p class=","<p id='manual_limits' class=")
    change(492,"else if(motionReady())", "else if(slowRun&&slowRun.stage==='REST'&&slowRun.rest<4){label='ARMED · 정지 표본 대기';}else if(motionReady())")
    add(518,'\\n',lines('low_speed.js'))
    add(546,'!motionReady()',lit(' if(slowSelected())return slowKeys(keys);'))
    add(594,'function beginMotion',lit(" if(slowSelected()){if(intent&&event.isTrusted)slowAbort('non_linear');return;}"))
    add(645,'!armReady()',lit(' if(!slowCanArm())return;'))
    add(675,'WASD',lit(' slowRender();'))
    add(683,'function resetControl',lit(" slowFinish('connection_reset');"))
    add(688,'function stopLocal',lit(" slowFinish('page_stop');"))
    add(699,'arm.disabled',lit(" if(cmd==='ARM'&&slowSelected())slowStart();"))
    add(703,'nextId>',lit(" if(cmd==='CMD'&&!slowGuard())return;"))
    add(704,"cmd==='DISARM'",lit("  slowFinish('disarm');"))
    add(735,'ws.send(text)',lit(" if(slowRun&&(slowRun.stage!=='END'||(cmd==='DISARM'&&!slowRun.closed))){slowRun.sent.push({ms:performance.now(),text});if(cmd==='DISARM')slowRun.closed=true;}"))
    add(743,'!intent',lit(' if(!slowGuard())return;'))
    change(821,'releaseZero)releaseZero=false;', "releaseZero){releaseZero=false;if(slowRun){slowRun.zeroAck={ms:performance.now(),seq:r.seq,id:r.request_id};slowAbort('zero_ack');}}")
    add(899,'distanceObserve(r)',lit('   slowObserve(r);'))
    return before+''.join(code)+after

def html(page):
    return ''.join(json.loads(m[0]) for m in re.finditer(r'"(?:\\.|[^"\\])*"',page))

def candidate():
    src=build()
    before,page,after=split_page(src)
    assert page.endswith('";') and page.count('WIFI_UART_PARTIAL_TEST_BANNER')==1
    assert before+BLOCK.read_text().removesuffix('\n')+after==src
    # Compare all code, normalizing only the blank lines before status_json.
    reference=before+page+'\n\n'+after.lstrip('\n')
    assert digest(reference)==(HERE/'candidate.sha256').read_text().split()[0]
    return src

if __name__=='__main__':
    if sys.argv[1:]==['--export']:
        assert digest(FW.read_text())==BASE
        text=build()
        BLOCK.write_text(split_page(text)[1]+'\n')
        (HERE/'candidate.sha256').write_text(digest(text)+'  wifi_link_main.c\n')
    text=candidate()
    if sys.argv[1:]==['--saved']:
        assert FW.read_text()==text,'Saved file does not yet match the candidate'
    print('saved' if FW.read_text()==text else 'PC candidate only',digest(text))
