"""Offline only. Use the recorded states and owner excerpt; synthesize missing tickets,
earlier ACKs and playback timing. Compare the two pages at the final HOLD.
"""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
from subprocess import check_output
from tempfile import TemporaryDirectory
from unittest.mock import patch

import report54
from review55 import BASE, PROPOSED
from verify import ESP, page, web

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'assets/logs/sensor_design/2026-12-16_sensor_link_55/left_forward'
RAW = RUN / 'left.jsonl.gz'
REV = '834f87152ec2052c1841a6a98d6a755afe5c9323'


def trial():
    with patch.object(report54, 'raw', return_value=RAW):
        print('54 criteria:', report54.validate(1,'left','DOWN',52,'stopped'))
    rows = []
    with gzip.open(RAW, 'rt') as f:
        for _, _, x in map(json.loads, f):
            if x.get('phase') not in ('RUNNING','STOPPING','ABORTED'):
                continue
            assert x['target']==1 and x['sel']==1 and x['session']!=x['owner']
            rows.append(dict(x,session=x['owner'],ticket=0))
            if x['phase']=='ABORTED':
                break
    assert len(rows)==840 and rows[-2]['phase']=='STOPPING'
    excerpt=(RUN/'operator.txt').read_text().splitlines()
    sent,acks={},{}
    for line in excerpt:
        tx=re.fullmatch(r'(\d+) ms  TX HOLD q=(\d+) sel=1', line)
        ack=re.fullmatch(r'(\d+) ms  ACK q=(\d+) accepted=true pass=0 abort=0 boot=(\d+) session=(\d+)', line)
        if tx:
            sent[int(tx[2])]=int(tx[1])
        elif ack:
            assert int(ack[3])==rows[-1]['boot'] and int(ack[4])==rows[-1]['owner']
            acks[int(ack[2])]=int(ack[1])
    assert list(sent)==list(range(416,424)) and list(acks)==list(range(415,424))
    stop=int(excerpt[-5].split()[0])
    end=int(excerpt[-2].split()[0])
    assert stop<=sent[423]<=acks[423]==end
    print('Tab HOLD to ACK (ms):', [acks[n]-sent[n] for n in sent])
    print('Tab STOPPING to ABORTED (ms):',end-stop)
    return rows,excerpt,sent,acks,end


def replay(browser,html,version,case,data):
    rows,excerpt,sent,acks,end=data
    browser.page(html)
    js=browser.evaluate
    init=dict(boot=rows[-1]['boot'], session=rows[-1]['owner'])
    js('window.ids='+json.dumps(init))
    js("""$('target').value='1';$('mode').value='DOWN';$('dir').value='F';
        $('lo').value=40;$('hi').value=100;$('step').value=1;
        $('form').dispatchEvent(new Event('input'));
        sim.at=136369;sim.receive({...ids,kind:'pv_state',owner:0,sel:0,target:0,phase:'READY',
          proposed:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:1});
        $('arm').click();""")
    browser.key('KeyW')
    js("""window.ack={...ids,kind:'pv_ack',accepted:true,finished_sel:0};
        if(document.querySelector('header').textContent.includes('LINK 55'))ack.aborted_sel=0;
        sim.receive({...ack,q:1});""")
    # Spread the 838 RUNNING states across the previous 421 mock HOLDs, in order.
    # The observer never receives owner tickets. Only q=415..423 ACK times are measured.
    chunks=[]
    for q in range(2,423):
        t=sent.get(q,136369+120*(q-1))
        lo,hi=(q-2)*(len(rows)-2)//421,(q-1)*(len(rows)-2)//421
        chunks.append([q,t,acks.get(q,t+5),rows[lo:hi]])
    for i in range(0,len(chunks),40):
        js('for(const [q,t,a,s] of '+json.dumps(chunks[i:i+40])+"""){
          if(s.length===2){sim.at=t-35;sim.receive(s[0])}
          sim.at=t;
          if(q%4===0)dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW',repeat:true}));
          sim.receive({...s.at(-1),ticket:q});
          sim.at=a;sim.receive({...ack,q});
        }""")
    # One mock timestamp covers STOPPING and the HOLD it triggers (1 ms apart in the excerpt).
    js(f"sim.at={sent[423]};sim.receive({json.dumps(dict(rows[-2],ticket=423))})")
    assert js("sim.out.length===423 && sim.out.at(-1).startsWith('BV,HOLD,') && sim.out.at(-1).includes(',q=423,')")
    last=dict(init,kind='pv_ack',q=423,accepted=case=='observed',finished_sel=0)
    if version==55:
        last['aborted_sel']=int(case not in ('observed','generic'))
    js(f"sim.at={acks[423]};sim.receive({json.dumps(last)})")
    if case=='timeout':
        js("sim.at+=150;sim.tick()")
    else:
        status=dict(rows[-1],lc=10) if case=='nonzero' else rows[-1]
        js(f"sim.at={end};sim.receive({json.dumps(status)})")
    browser.key('KeyW',False)
    title,hint,again,count=js("""[$('phase').textContent,$('hint').textContent,
        !$('again').hidden,$('counter').textContent]""")
    ok=case=='observed' or (case=='late' and version==55)
    assert count=='50 / 62' and again==ok and js("$('arm').disabled")
    assert title==('중단 · 정지 확인' if ok else '결과 미확인'),(case,title)
    assert js("sim.out.slice(423).every(s=>s.startsWith('BV,RELEASE,'))")
    if version==55 and case=='observed':
        log=js("document.querySelector('details pre').textContent").splitlines()
        assert len(log)==len(excerpt)==20
        for got,actual in zip(log,excerpt):
            ms,text=got.split(' ms  ',1)
            at,expected=actual.split(' ms  ',1)
            assert text==expected and abs(int(ms)-int(at))<=1,(got,actual)
        print('Observed tab excerpt matches all 20 messages; mock STOPPING clock rounded by 1 ms.')
    print(version,case,title,hint)


if __name__=='__main__':
    captured=trial()
    repo=Path(check_output(['git','rev-parse','--show-toplevel'],cwd=ROOT,text=True).strip())
    before=check_output(['git','show',REV+':'+str(ESP.relative_to(repo))],cwd=repo)
    after=ESP.read_bytes()
    assert sha256(before).hexdigest()==BASE and sha256(after).hexdigest()==PROPOSED
    with TemporaryDirectory() as d, web.Chrome(Path(d)) as chrome:
        for ver,source in [(54,before),(55,after)]:
            html=page(source.decode())
            for scenario in ('observed','late','generic','timeout','nonzero'):
                replay(chrome,html,ver,scenario,captured)
