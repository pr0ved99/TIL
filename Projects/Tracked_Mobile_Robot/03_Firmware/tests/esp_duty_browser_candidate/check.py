"""SENSOR-LINK-47 browser -> saved ESP WS adapter -> preview UART -> saved STM32."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import select
import subprocess
from tempfile import TemporaryDirectory
from native import build, HERE, TESTS, ESP, owner
from browser import Chrome

PORT = """<script>
$('source').textContent='PC 검증 · STM32 모형';
window.sim={at:0,out:[],closed:false};
mount({now:()=>sim.at,send(s){sim.out.push(s)},
       bind(receive,tick,lost){Object.assign(sim,{receive,tick,lost})}});
</script>"""
UI = (HERE/'preview.html').read_text().replace('<!-- PC_TRANSPORT -->',PORT)
PHASE = {'PASS':'계산 완료 · 정지 확인','ABORTED':'중단 · 정지 확인',
         'UNCONFIRMED':'정지 미확인','IDLE':'준비 가능'}
SELECT = 'PV,SELECT,b=123,s=1,q=1,k=2,m=UP,d=F,lo=1,hi=100,step=1'


def bridge(work, name, expected, exchange):
    args=[work/'pair',name,'0','1','1','100','1','850','64',expected,'0']
    with subprocess.Popen(args, cwd=work, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,bufsize=0) as p:
        try:
            ack=[]
            for t in range(800,2200,50):
                while True:
                    if not select.select([p.stdout],[],[],4)[0]:
                        raise TimeoutError(name)
                    line=p.stdout.readline().decode().strip()
                    if not line:
                        raise RuntimeError((name,t,p.stderr.read().decode()))
                    kind,_,value=line.partition(' ')
                    if kind=='STATE':
                        break
                    assert kind in ('ACK','CLOSED'),line
                    ack.append(json.loads(value) if kind=='ACK' else None)
                state=json.loads(value)
                frames=exchange(t,state,ack)
                ack=[]
                for s in frames:
                    assert '\n' not in s
                    p.stdin.write((s+'\n').encode())
                p.stdin.write(b'\n')
            out,err=p.communicate(timeout=5)
            assert p.returncode==0, (name,out,err)
            summary=out.decode().split()
            assert summary[1]==expected and 'PWM=0/0' in summary, summary
            return summary
        finally:
            if p.poll() is None:
                p.kill()


def trial(work,chrome,name,expected,mode='UP',direction='F',lo=1,hi=100,inc=1,
          title=None,capture=None):
    chrome.page(UI)
    js=chrome.evaluate
    key='KeyW' if direction=='F' else 'KeyS'
    config=dict(mode=mode,dir=direction,lo=lo,hi=hi,step=inc)
    js("Object.entries("+json.dumps(config)+").forEach(([id,val])=>$(id).value=val);"
       "$('form').dispatchEvent(new Event('input'))")
    sent=[]
    transcript=[]

    def exchange(t,state,acks):
        if name=='pwm_mismatch' and t==1000:
            state['right']=5
        if name=='bad_result' and state['phase']=='PASS':
            state['proposed']=-state['proposed']
        if name=='stale_boot' and t==1000:
            state['boot']+=1
        if name=='wrong_round' and t==1000:
            state['sel']+=1
        if name=='wrong_ack' and t==900:
            acks[0]['q']+=1
        if name=='drop_ack' and t==900:
            acks=[]
        if name=='suspend' and 1000<=t<1150:
            return []
        events='' if name=='no_updates' and t>=1000 else 'sim.receive('+json.dumps(state)+');'
        js(f'sim.at={t};'+''.join('sim.lost();' if x is None else
           'sim.receive('+json.dumps(x)+');' for x in acks)+events+'sim.tick();')
        if t==800:
            assert js("!$('arm').disabled") and not js("sim.out.length")
        if t==850:
            js("$('arm').click()")
            assert js("!sim.out.length && $('form').disabled")
            if name=='wrong_key':
                chrome.key('KeyS')
            elif name=='repeat_only':
                chrome.key(key,repeat=True)
            elif name!='not_pressed':
                chrome.key(key)
                if name=='quick_tap': chrome.key(key,False)
        if t==1000:
            if name=='keyup': chrome.key(key,False)
            if name=='space': chrome.key('Space')
            if name=='overlap': chrome.key('KeyA')
            if name=='repeat': chrome.key(key,repeat=True)
            if name in ('blur','pagehide'): js("window.dispatchEvent(new Event('"+name+"'))")
            if name=='freeze': js("document.dispatchEvent(new Event('freeze'))")
            if name=='hidden':
                js("Object.defineProperty(document,'hidden',{value:true});"
                   "document.dispatchEvent(new Event('visibilitychange'))")
        if t==1400 and name=='after_result': chrome.key(key,False)
        if t==1800:
            chrome.key(key,False)
            if expected!='IDLE':
                js("$('arm').click()")
                chrome.key(key)
                chrome.key(key,False)
        fields=js("[sim.out.splice(0),$('phase').textContent,$('value').textContent]")
        frames=fields[0]
        if t==1000 and name in ('reopen','lost'):
            frames.append('@reopen' if name=='reopen' else '@lost')
            js("sim.lost()")
        if name=='send_fail' and t==850:
            frames.insert(0,'@fail')
        if name=='reject' and t==850:
            frames[0]=frames[0].replace('k=2,','k=0,')
        transcript.append([t,state,acks,list(frames),*fields[1:]])
        sent.extend(frames)
        return frames

    summary=bridge(work,name,expected,exchange)
    try:
        calls=[x.split(',')[1] for x in sent if x.startswith('PV,')]
        assert all(x.startswith(('PV,','@')) and len(x)<=128 for x in sent)
        assert calls.count('SELECT')==int(expected!='IDLE' or name in ('send_fail','reject','quick_tap'))
        assert calls.count('RELEASE')<=1
        assert 'RELEASE' not in calls or calls[-1]=='RELEASE'
        assert all(not row[3] for row in transcript if row[0]>=1800)
        assert all(row[5]=='—' for row in transcript if row[1]['phase']!='PASS')
        if name in ('keyup','blur','space','pagehide','freeze','hidden','overlap','pwm_mismatch','after_result'):
            assert calls.count('RELEASE')==1
            assert next(row[0] for row in transcript if any('RELEASE' in s for s in row[3])) == (
                1400 if name=='after_result' else 1000)
        assert not any(s.startswith('PV,HOLD') for row in transcript for s in row[3]
                       if row[0]>=1150 and name=='suspend')
        title=title or PHASE[expected]
        assert transcript[-1][4]==title, (transcript[-1][4],title)
        if title==PHASE['PASS']:
            signed=('+' if direction=='F' else '−')+str(hi if mode=='DOWN' else lo)+'‰'
            assert transcript[-1][5]==signed
            assert js("$('pwm').textContent")=='0‰ / 0‰'
            assert calls.count('HOLD')>0 and calls.count('RELEASE')==0
        else:
            assert transcript[-1][5]=='—'
        if capture:
            chrome.screenshot(capture)
    except AssertionError:
        print(name,summary,sent,[(r[0],r[1]['phase'],r[4],r[5]) for r in transcript[::2]])
        raise
    print(f'{name:<18} {expected:<11} select/hold/release='+
          '/'.join(str(calls.count(k)) for k in ('SELECT','HOLD','RELEASE')),
          title,transcript[-1][5],'native_PWM=0/0')
    return transcript


def raw_trials(w):
    """Exercise the actual ws_receive byte limit and strict grammar, without JS."""
    malformed=[
        SELECT.replace(a,b) for a,b in (
            ('b=123','b=122'),('s=1','s=2'),('q=1','q=0'),('b=123','b=4294967296'),
            ('k=2','k=3'),('k=2','k=0'),('k=2','k=02'),('m=UP','m=up'),('d=F','d=X'),
            ('lo=1','lo=0'),('lo=1','lo=101'),('lo=1','lo=-1'),('lo=1','lo=1,lo=1'),
            ('hi=100','hi=151'),('hi=100','hi=65537'),('step=1','step=0'),
            ('step=1','step=1001'),('step=1','step=2'),('step=1','step=1 '),
            ('step=1','step=한'),(',step=1',''),('q=1,k=2','k=2,q=1'))]
    malformed.extend([SELECT+',',SELECT+'x'*(128-len(SELECT)),SELECT+'x'*(129-len(SELECT))])
    hold='PV,HOLD,b=123,s=1,q=2,k=4,sel=1'
    attacks=[SELECT, hold.replace('q=2','q=1'), hold.replace('s=1','s=2'),
             hold.replace('b=123','b=124'), hold.replace('k=4','k=2'),
             hold.replace('sel=1','sel=2'), hold.replace('sel=1','sel=0'),
             'PV,RELEASE,b=123,s=1,q=2,sel=2',hold+',extra=1']

    def run(events,expected,decisions):
        seen=[]
        def exchange(t,state,acks):
            seen.extend(a['accepted'] if a else None for a in acks)
            return events.get(t,[])
        bridge(w,'protocol',expected,exchange)
        assert seen==decisions,(events,seen)
    for msg in malformed:
        run({850:[msg]},'IDLE',[None if len(msg.encode())>128 else False])
    for msg in attacks:
        run({850:[SELECT],950:[msg]},'ABORTED',[True,False])
    run({850:[SELECT],950:[hold],1000:[hold.replace('q=2','q=3')]},'ABORTED',[True,True,False])
    run({850:[SELECT],950:[hold],1100:['PV,RELEASE,b=123,s=1,q=3,sel=1']},'ABORTED',[True]*3)
    run({850:['@reopen',SELECT]},'IDLE',[False])
    run({950:[SELECT.replace('k=2','k=1')]},'IDLE',[False])
    run({850:[SELECT],1000:['@lost','@reopen',hold]},'ABORTED',[True,False])
    print(f'Wire checks: {len(malformed)} malformed or stale selections, {len(attacks)+5} control cases PASS')


def browser_trials(w,c,artifacts):
    totals=Counter()
    def run(name,result,**options):
        rows=trial(w,c,name,result,**options)
        totals[result]+=1
        if artifacts and name in ('DOWN_R','blur','stop_ack_lost','reopen'):
            text='\n'.join(json.dumps(dict(zip(('ms','snapshot','acks','sent','screen','value'),r)),
                                     ensure_ascii=False) for r in rows)
            (artifacts/(name+'.jsonl')).write_text(text+'\n')

    # A valid status must never override local plan validation.
    c.page(UI)
    c.evaluate("""sim.receive({kind:'pv_state',boot:1,session:1,owner:0,sel:0,
                  ticket:1,phase:'READY',proposed:0,fresh:true,left:0,right:0})""")
    for values in [(0,100,1),(1,151,1),(100,1,1),(1,100,2),(1,100,0),
                   ('1.5',100,1),('',100,1),(1,1,1001)]:
        assert c.evaluate("""(()=>{['lo','hi','step'].forEach((id,i)=>$(id).value="""+
                          json.dumps(values)+"""[i]);$('form').dispatchEvent(new Event('input'));
                          $('arm').click();return $('arm').disabled && !sim.out.length})()""")
    print('8 invalid browser plan checks PASS')
    for mode in ('UP','DOWN','RESTART'):
        for direction in ('F','R'):
            label=mode+'_'+direction
            picture=artifacts/'result.png' if artifacts and label=='DOWN_R' else None
            run(label,'PASS',mode=mode,direction=direction,capture=picture)
    run('upper_bound','PASS',lo=150,hi=150,inc=1)
    run('repeat','PASS')
    run('bad_result','PASS',title='결과 미확인')
    for name in ('keyup','space','overlap','blur','pagehide','freeze','hidden',
                 'after_result','drop_ack','suspend','pwm_mismatch'):
        run(name,'ABORTED')
    for name in ('wrong_round','wrong_ack'):
        run(name,'ABORTED',title='결과 미확인')
    for name in ('reopen','lost','stale_boot','no_updates'):
        run(name,'ABORTED',title='연결 종료')
    for name in ('stop_ack_lost','stop_tel_lost'):
        run(name,'UNCONFIRMED')
    run('wrong_key','IDLE')
    run('not_pressed','IDLE',title='키 입력 대기')
    run('repeat_only','IDLE',title='키 입력 대기')
    run('quick_tap','IDLE',title='시작 취소')
    run('reject','IDLE',title='결과 미확인')
    run('send_fail','IDLE',title='연결 종료')
    print('Browser cases:',sum(totals.values()),'native outcomes:',dict(totals))
    # The local file must work without any hardware or native bridge.
    c.page((HERE/'preview.html').read_text())
    assert c.evaluate("""new Promise(resolve=>setTimeout(()=>resolve(!$('arm').disabled),180))""")
    c.evaluate("$('arm').click()")
    c.key('KeyW')
    assert c.evaluate("""new Promise(resolve=>setTimeout(()=>resolve(
        $('value').textContent==='+1‰' && !$('again').hidden),900))""")
    c.key('KeyW',False)
    c.resize(375,900)
    assert c.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('Standalone demo PASS, no horizontal overflow at 375 px')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts',type=Path)
    args=parser.parse_args()
    if not __debug__:
        raise SystemExit('Enable assertions')
    if args.artifacts:
        args.artifacts.mkdir(parents=True,exist_ok=True)
    inputs=[ESP,*ESP.parent.glob('wifi_control_*.[ch]'),*owner.pair.CORE.rglob('*.[ch]')]
    for folder in (HERE,owner.HERE,owner.pair.HERE):
        inputs.extend(p for p in folder.iterdir() if p.suffix in ('.py','.inc','.c','.html'))
    inputs.extend(TESTS/p for p in ('test_wifi_control_main.py','sensor_link_host_fixture.c',
        'wifi_control_main_host_fixture.c','wifi_w5_host_fixture.c','uart_partial_http_host_fixture.c'))
    hashes={p:sha256(p.read_bytes()).hexdigest() for p in inputs}
    with TemporaryDirectory(prefix='tmr47-') as folder:
        w=Path(folder)
        build(w)
        raw_trials(w)
        with Chrome(w) as c:
            print(c.version,'headless / pipes / simulated 50 ms broadcasts')
            browser_trials(w,c,args.artifacts)
    assert all(sha256(p.read_bytes()).hexdigest()==h for p,h in hashes.items())
    print('PC only. Inputs unchanged.')
    for p,h in sorted(hashes.items()):
        if p.parent in (HERE,owner.HERE,owner.pair.HERE) or p==ESP:
            print(h,p.relative_to(TESTS.parent.parent))


if __name__=='__main__':
    main()
