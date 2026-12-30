"""TRK183 PC-only. Real control code, simulated registers and transport."""
import binascii
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'manual_181'))
from test_manual import gate, driver, bridge, boards, old, c25, Profile, syntax, Monitor


@pytest.fixture(scope="module")
def profile():
    return Profile("TRK183", "TX1", "T", "", "", "-DTMR_TRACK183_ENABLED=1")


def value(mode='U', dirs='FR', goals=(120,140), launch=(0,0), ms=0, cap=(900,900),
          kp=0, ki=0, seconds=0, surface='G'):
    def pair(values):
        return ''.join(f'{n if d!="X" else 0:03d}' for d,n in zip(dirs,values))
    body=f'T{surface}{mode}{dirs}{pair(launch)}{ms:03d}{pair(cap)}{kp:03d}{ki:03d}{seconds:02d}{pair(goals)}'
    assert len(body)==34
    return body+f'{binascii.crc_hqx(body.encode(),65535):04X}'


def run(boards, v, *, stop=1900, changes=None, motion=(0,0), fault='', browser=None,
        coast_ms=0):
    stm, esp = boards
    pending, feedback, q = None, [], 1
    writes, pwm = [], []
    disarm_at = None
    for t in range(320, stop + 2000, 5):
        now, outputs = t+550, []
        if t == 320:
            outputs += esp(now, browser[1] if browser else f"BV,TX1_RUN,b=99,s=1,q=1,k=1,v={v}")
            if browser:
                browser[0](t, dict(kind="pv_ack", boot=99, session=1, q=1, accepted=True))
        if not t % 50:
            sample = old.snapshot(esp, now)
            if browser:
                cmd=browser[0](t,sample)
                while cmd:
                    outputs += esp(now, cmd)
                    q+=1
                    cmd=browser[0](t,dict(kind="pv_ack",boot=99,session=1,q=q,accepted=True))
            if sample['phase'] in ('LINK_OK','LINK_ABORTED','LINK_UNCONFIRMED'):
                assert stm.status[2:4] == ['0','0']
                row,=stm(t+5,'?')
                assert row.startswith('TRK183,')
                stm.ended=t
                reader=Monitor()
                reader.usb("test",(row+"\r\n").encode())
                assert not reader.issues and reader.ground_end["gd_outcome"]=="track183",row
                return sample, pwm, writes, row
            if not browser and sample['phase']=='LINK' and sample.get('k44') and not t%100:
                q+=1
                if changes and t in changes:
                    assert sample['edit'],sample
                    v=changes[t]
                if t>=stop:
                    outputs+=esp(now, f'BV,RELEASE,b=99,s=1,q={q},sel=1')
                elif not (fault=='expire' and t>=900):
                    outputs+=esp(now, f"BV,TX1_HOLD,b=99,s=1,q={q},k={sample['k44']},sel=1,v={v}")
        for line in feedback:
            if fault=='drop' and t>=900 and line.startswith('ECHO,'):
                continue
            if disarm_at is not None:
                if fault=='stop_ack' and line.startswith('ACK,'):
                    continue
                if line.startswith('TEL,') and t-disarm_at < coast_ms:
                    # The drive is off but the speed window still reports motion.
                    line=line.replace('right_cps=0,','right_cps=-20,')
                elif fault=='count_change' and line.startswith('TEL,') and t-disarm_at>=1000:
                    assert 'left_count=0,' in line
                    line=line.replace('left_count=0,','left_count=1,')
            outputs+=esp(now,line)
        outputs+=esp(now)
        step = motion if stm.status[:2]==['5','1'] else (0,0)
        feedback=stm(t, ('#' if t%100==0 else '.')+'%d,%d'%step)
        if t==900 and len(fault)==1:
            feedback+=stm(t+1,fault)
        if pending and not pending.startswith('E41,'):
            feedback+=stm(t, '$' if pending==old.STOP else pending)
        assert 'WS 0' not in outputs,(t,outputs,stm.status,esp.status)
        wire=[x for x in outputs if x!='\x18' and not x.startswith('WS ')]
        if len(wire)==2:
            # A G release can follow a fresh SET within this 5 ms host tick.
            assert wire[1]==old.STOP or (wire[0].startswith("SET,DV1,") and
                                         wire[1].startswith("END,DV1,")), wire
            feedback+=stm(t,wire.pop(0))
        assert len(wire)<=1
        pending=wire[0] if wire else None
        if pending: writes.append(pending)
        if pending==old.STOP: disarm_at=t
        l,r=map(int,stm.status[2:4])
        if l or r: pwm.append((t,l,r))
    pytest.fail(str((sample,stm.status,writes[-3:])))


def test_pwm(boards):
    s,p,w,row=run(boards,value())
    assert p and p[0][1:]==(120,-140) and s['reason']=='released',(s,w[-3:],row)


@pytest.mark.parametrize('dirs', ('FR','RF','FF','RR','FX','RX','XF','XR'))
@pytest.mark.parametrize('surface',('A','G'))
def test_tracks(boards,dirs,surface):
    s,p,w,row=run(boards,value(dirs=dirs,surface=surface,goals=(900,900)))
    assert p and s['reason']=='released',(s,row)
    assert {(l,r) for _,l,r in p}=={tuple(dict(F=900,R=-900,X=0)[d] for d in dirs)}


@pytest.mark.parametrize('mode',('P','I'))
def test_regulate(boards,mode):
    def plan(n):
        return value(mode=mode, goals=(n,400), launch=(130,125),ms=220,cap=(240,100),
                      kp=100,ki=200 if mode=='I' else 0)
    s,p,w,row=run(boards,plan(400),motion=(1,2),changes={1300:plan(500)})
    assert s['reason']=='released' and p[0][1:]==(130,-125),(s,row,p[-1:])
    assert p[-1][1]>p[100][1] and abs(p[-1][2])<=100,(p[-1],p[100])


@pytest.mark.parametrize('fault',('!', 'b','x','p','e','u','drop','expire','v'))
def test_fail_closed(boards,fault):
    s,p,w,row=run(boards,value(),fault=fault)
    assert p and p[-1][0]<1260,(s,row,p[-1:])


def test_live(boards):
    steps=[(10,10),(5,0),(6,1),(56,51)]
    changes={1100+i*200:value(goals=v) for i,v in enumerate(steps[1:])}
    s,p,w,row=run(boards,value(goals=steps[0]),changes=changes)
    assert s['reason']=='released' and {(l,-r) for _,l,r in p}==set(steps),(s,row)


def test_timer(boards):
    s,p,w,row=run(boards,value(seconds=1),stop=2400)
    assert 'reason=time,' in row and 990<=p[-1][0]-p[0][0]<=1000,(s,row)


@pytest.mark.parametrize('coast_ms,confirmed', [(400,True),(900,True),(1000,False),(1500,False)])
def test_zero_window(boards,coast_ms,confirmed):
    stm,_=boards
    s,p,w,_=run(boards,value(),coast_ms=coast_ms)
    assert w.count(old.STOP)==1 and p[-1][0]<=1905
    proof=s['proof47']
    if confirmed:
        assert s['phase']=='LINK_ABORTED' and proof['stage']==3
        assert 300<proof['first']-proof['ack']<1000
        assert proof['second']-proof['first']==100
    else:
        assert s['phase']=='LINK_UNCONFIRMED' and proof['stage']==2
        assert 1000<=stm.ended-1900<=1050


def test_missing_disarm_ack_still_expires_at_300_ms(boards):
    stm,_=boards
    s,p,w,_=run(boards,value(),fault='stop_ack')
    assert w.count(old.STOP)==1 and p[-1][0]<=1905
    assert s['phase']=='LINK_UNCONFIRMED' and s['proof47']['stage']==1
    assert 300<=stm.ended-1900<=350


def test_late_second_sample_must_keep_encoder_counts(boards):
    s,_,_,_=run(boards,value(),coast_ms=900,fault='count_change')
    assert s['phase']=='LINK_UNCONFIRMED' and s['proof47']['stage']==2


def test_no_feedback(boards):
    s,p,w,row=run(boards,value(mode='I',goals=(400,400),launch=(120,120),ms=150,kp=100,ki=200))
    assert 'reason=feedback,' in row,(s,row)


def test_exclusive(profile):
    for other in ('GROUND179','GROUND180','GROUND181','AIR48','AIR182','ADC_QUALITY'):
        assert syntax(profile,[f'-DTMR_{other}_ENABLED=1']).returncode


@pytest.mark.parametrize('event', ('keyup','blur','stale','space','proof','coast','late'))
def test_page(bridge,boards,tmp_path,event):
    page=c25.invoke(bridge,"","page")
    mock="""<script>
    window.clock=320;Object.defineProperty(performance,'now',{value:()=>clock});
    window.sent=[];window.WebSocket=class{
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){this.readyState=3}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    </script>"""
    with c25.Chrome(tmp_path) as c:
        c.page(page.replace("<script>",mock+"<script>",1))
        js=c.evaluate
        def key(code,down=True):
            c.call("Input.dispatchKeyEvent",type="keyDown" if down else "keyUp",code=code,key=code[-1].lower())
        assert js("peer.onopen();sent.pop()")=="HELLO"
        c.resize(360,820)
        assert js("document.documentElement.scrollWidth<=innerWidth")
        c.resize(1200,950)
        snap=old.snapshot(boards[1],861)
        js(f"feed({json.dumps(snap)})")
        assert js("arm.disabled && !sent.length")
        js("el('surface').value='G';el('dirs').children[3].click();check.click()")
        assert js("!arm.disabled && !sent.length")
        js("arm.click();window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyG'}))")
        assert not js("sent.length")
        key('KeyG')
        cmd=js('sent.pop()')
        plan=value(goals=(120,120))
        assert cmd==f"BV,TX1_RUN,b=99,s=1,q=1,k={snap['k44']},v={plan}"
        if event in ('blur','stale'):
            js("clock+=201;tick()" if event=='stale' else "window.dispatchEvent(new Event('blur'))")
            assert js("sent.splice(0)")==["BV,RELEASE,b=99,s=1,q=2,sel=1"]
            return
        def browser(t,x):
            if event=='proof' and x.get('phase')=='LINK_ABORTED':
                x['proof47']['second']+=1
            if event=='late' and x.get('phase')=='LINK_ABORTED':
                proof=x['proof47']
                proof.update(first=proof['ack']+1000,second=proof['ack']+1100)
            js(f"clock={t};feed({json.dumps(x)})")
            if x.get('kind')=='pv_state':
                if t==1150:
                    key('ArrowUp')
                    key('ArrowUp')
                    assert js('plan.goal')==[130,130]
                if t==1600:
                    if event=='space': key('Space')
                    else: key('KeyG',False)
            return js('sent.shift()||null')
        s,p,w,row=run(boards,plan,browser=(browser,cmd),coast_ms=900 if event=='coast' else 0)
        assert (130,-130) in {(l,r) for _,l,r in p}
        assert js("record.stopConfirmed")== (event not in ('proof','late')),(s,js("record.result"))
        assert js("!el('save').disabled && arm.disabled")


def test_next_session(boards):
    stm,esp=boards
    s,p,w,first=run(boards,value())
    assert s['proof47']['stage']==3
    t=stm.ended
    assert not old.snapshot(esp,t+556,2).get('k44')
    esp(t+557,'!')
    v=value(dirs='XR',goals=(0,180))
    issued=False
    pending=None
    feedback=[]
    for tick in range(t+10,t+2000,5):
        now=tick+550
        output=[]
        if not tick%50:
            snap=old.snapshot(esp,now,2)
            if snap.get('k44'):
                if not issued:
                    assert snap['phase']=='WAIT'
                    q=1
                    output+=esp(now,f"BV,TX1_RUN,b=99,s=2,q=1,k={snap['k44']},v={v}")
                    issued=True
                elif not tick%100:
                    q+=1
                    output+=esp(now,f"BV,TX1_HOLD,b=99,s=2,q={q},k={snap['k44']},sel=1,v={v}")
        for x in feedback: output+=esp(now,x)
        output+=esp(now)
        feedback=stm(tick,'#' if not tick%100 else '.')
        if pending: feedback+=stm(tick,pending)
        wire=[x for x in output if not x.startswith('WS ') and x!='\x18']
        assert len(wire)<=1 and 'WS 0' not in output,(snap,output,stm.status)
        pending=wire[0] if wire else None
        if stm.status[2:4]==['0','-180']:
            stm(tick+1,'!')
            assert stm.status[2:4]==['0','0']
            return
    pytest.fail(str((snap,issued,stm.status,esp.status)))


@pytest.mark.parametrize('invalid', [
    value(goals=(901,100)),value(cap=(901,100)),value(launch=(901,150),ms=200),
    value(goals=(0,120),launch=(800,150),ms=100), value(dirs='XX'), value(dirs='FY'),
    value(surface='X'),value(seconds=61),value(kp=301),value(ki=50),value(ms=501),
    value(mode='I',goals=(200,400),ms=100,launch=(150,150)),value()[:-1]+'X',value()+'0'])
def test_reject(boards,invalid):
    stm,esp=boards
    assert esp(870,'BV,TX1_RUN,b=99,s=1,q=1,k=1,v='+invalid)==['WS 0']
    assert stm.status[2:4]==['0','0']


@pytest.mark.parametrize('mode',('P','I'))
def test_cap_at_end_of_launch(boards,mode):
    v=value(mode=mode,goals=(400,400),launch=(300,320),ms=215,cap=(90,100),
            kp=110,ki=200 if mode=='I' else 0)
    s,p,w,row=run(boards,v,motion=(1,2))
    assert s['reason']=='released',(s,row)
    assert p[0][1:]==(300,-320)
    assert all(0<l<=90 and -100<=r<0 for t,l,r in p if t-p[0][0]>=215)


@pytest.mark.parametrize('v',(
    value(dirs='RF'),value(seconds=20),value(goals=(120,191)),
    value(goals=(120,139),cap=(899,900)),value(surface='A')))
def test_inflight_change_rejected(boards,v):
    with pytest.raises(AssertionError,match="WS 0"):
        run(boards,value(),changes={1200:v})


def test_reader_multiple():
    m=Monitor()
    def record(base,l):
        m.usb("test",f"TRK183,base={base},phase=5,on=755,off=1600,end=1600,reason=cancel,changes=3,l={l},r=100,dl=-130,dr=170\r\n".encode())
    record(72,-900)
    record(4168,0)
    assert not m.issues and m.ground_end['gd_last_l_pm']==0
    record(4168,1)
    record(8264,901)
    assert m.issues==2 and m.ground_end['gd_base']==4168


def test_k1_status_keeps_two_lines(bridge, tmp_path):
    page = c25.invoke(bridge, "", "page")
    with c25.Chrome(tmp_path) as c:
        c.page(page.replace("<script>", "<script>window.WebSocket=class{};</script><script>", 1))
        for width in (1163, 820, 360):
            c.resize(width, 820)
            heights, top, line = c.evaluate("""(() => {
              const link = el('k-link'), heights = [], top = [];
              for (const text of ['기동 상태 대기',
                '기동 READY · err 0 · TRK183 · 양쪽 확인 · STM 1540720444 / ESP 1645723157',
                '기동 READY · 최근 사유 ' + '연결 확인 중 '.repeat(14), '상태 갱신 대기']) {
                link.textContent = text;
                heights.push(link.getBoundingClientRect().height);
                top.push(el('setup').getBoundingClientRect().top);
              }
              return [heights, top, parseFloat(getComputedStyle(link).lineHeight)];
            })()""")
            assert len(set(top)) == 1, (width, top)
            assert heights == pytest.approx([2 * line] * 4, abs=0.1)


def test_browser_plan(bridge,tmp_path):
    page=c25.invoke(bridge,"","page")
    with c25.Chrome(tmp_path) as c:
        c.page(page.replace("<script>", "<script>window.WebSocket=class{};</script><script>",1))
        js=c.evaluate
        c.resize(1280,720)
        assert js("el('stop').getBoundingClientRect().bottom<=innerHeight")
        assert js("el('dirR').value==='X' && arm.disabled")
        js("el('dirR').value='R';el('capR').value=90;el('dutyR').value=90;sync()")
        assert js("encode(plan)")==value(surface='A',dirs='XR',goals=(0,900))
        js("el('dutyR').value=90.1;sync()")
        assert js("plan===null && arm.disabled")
        js("el('mode').value='I';el('boost').value=250;sync()")
        assert js("encode(plan)")==speed_plan("I",(0,400),surface="A",dirs="XR")
        js("el('speedR').value=8000;sync()")
        assert js("encode(plan)")==speed_plan("I",(0,8000),surface="A",dirs="XR")
        for n in ("", "90", "105", "8001", "8010"):
            js(f"el('speedR').value='{n}';sync()")
            assert js("plan===null && arm.disabled")


def speed_plan(mode, goals, *, surface="G", dirs="FR", kp=100, ki=200):
    # Generate a V plan independently of the page. Include invalid boundary cases.
    assert all(g % 10 == 0 for g in goals)
    old_frame = value(mode=mode, surface=surface, dirs=dirs, ms=250,
                      goals=tuple(g//10 for g in goals), launch=(120,120),
                      kp=kp, ki=ki if mode=="I" else 0)
    body = "V" + old_frame[1:34]
    return body + f"{binascii.crc_hqx(body.encode(),65535):04X}"


@pytest.mark.parametrize("mode", ["P","I"])
def test_speed_wire_and_limits(boards,mode):
    from wifi183 import settings
    v = speed_plan(mode,(8000,3000),kp=300,ki=500)
    assert settings(v)["targets"] == [8000,3000]
    final = speed_plan(mode,(7900,3010),kp=300,ki=500)
    s,p,w,_ = run(boards,v,motion=(1,2),changes={1300:final})
    assert s["reason"] == "released" and any("V2" in x for x in w)
    assert p[0][1:] == (120,-120)
    assert p[-1][1] == 900 and -900 <= p[-1][2] < 0


@pytest.mark.parametrize("n", [0,90,8010,9990])
def test_speed_reject(boards,n):
    v = speed_plan("I",(n,400))
    assert boards[1](870,"BV,TX1_RUN,b=99,s=1,q=1,k=1,v="+v) == ["WS 0"]


@pytest.mark.parametrize("step,why", [(5,"speed"),(4,"distance"),(0,"feedback")])
def test_speed_guard(boards,step,why):
    v = speed_plan("I",(8000,8000))
    s,p,w,row = run(boards,v,motion=(step,step),stop=3800)
    assert p and "reason="+why+"," in row, (s,row)


@pytest.mark.parametrize("next_plan", [
    value(mode="P", goals=(300, 500), launch=(120, 120), ms=250, kp=100),
    speed_plan("P", (8000, 500)),
])
def test_live_speed_rejects_format_change_or_large_step(boards, next_plan):
    with pytest.raises(AssertionError, match="WS 0"):
        run(boards, speed_plan("P", (300, 500)), motion=(1, 2), changes={1300: next_plan})


def test_start_and_wake_zero_track(boards):
    v=value(goals=(120,0))
    s,p,w,row=run(boards,v,changes={1200:value(goals=(120,5))})
    assert s['reason']=='released' and p[0][1:]==(120,0) and p[-1][1:]==(120,-5),(s,row)


def test_pwm_launch_then_live(boards):
    v=value(launch=(135,140),ms=200,goals=(100,110))
    s,p,w,row=run(boards,v,changes={1400:value(launch=(135,140),ms=200,goals=(100,111))})
    assert s['reason']=='released' and p[0][1:]==(135,-140),(s,row)
    assert p[40][1:]==(100,-110) and p[-1][1:]==(100,-111)


@pytest.mark.parametrize("plan,motion,targets", [
    (value(), (0, 0), [120, 140]),
    (speed_plan("I", (8000, 100)), (1, 2), [8000, 100]),
])
def test_wireless_history(boards, tmp_path, plan, motion, targets):
    from wifi183 import History
    stm, esp = boards
    _, pwm, _, end = run(boards, plan, motion=motion)
    now = stm.ended + 550
    history = History(tmp_path)
    for page in range(6):
        lines = esp(now, '@' + history.url.split('?')[1])
        if not history.accept('\n'.join(lines)+'\n', 'mock'):
            break
    assert 0 < page < 5 and not history.errors, history.problem
    assert not history.missing and history.rows[1]['stm_boot'] == 11
    row = next(r for r in history.rows if r['ms'] == 1000)
    assert (row['left_pwm_permille'], row['right_pwm_permille']) == pwm[0][1:]
    assert row['j7_v'] == row['j8_v'] and row['j3_v'] > row['j4_v']
    assert row['j5_counts'] == 2090 and row['j6_counts'] == 2100
    assert row['adc_ms'] == row['ms'] and row['channels_ok'] == 1
    file, = tmp_path.glob("trial-*.json")
    saved = json.loads(file.read_text())
    assert saved['esp_result']['requested']['wire'] == plan
    assert saved['esp_result']['requested']['targets'] == targets
    assert saved['esp_result']['proof_stage'] == 3
    import monitor_c46
    assert saved['stm_result'] == monitor_c46.track183((end+'\r\n').encode())
    assert history.rows[-1]['proof_stage'] == 3
    assert len(esp(now, '@' + history.url.split('?')[1])) == 1
    for query in ('x', 'boot=1&after=', 'boot=-1&after=2', 'boot=99&after=18446744073709551616',
                  'boot=99&after=12345', 'boot=0&after=1&send=anything'):
        assert esp(now, '@' + query) == ['BAD_QUERY']


def test_wireless_overrun_and_independent_cursors(boards):
    from wifi183 import History
    _, esp = boards
    observer = History()
    def get(url):
        return '\n'.join(esp(1350, '@'+url.split('?')[1]))+'\n'
    initial = '\n'.join(esp(865, '@'))+'\n'
    observer.accept(initial, 'mock')
    for n in range(170):
        esp(870+n, f'IMU_GYRO,rx_ms={400+n},seq={n},x_mrad_s=1,y_mrad_s=2,z_mrad_s=-3')
    url = observer.url
    page = get(url)
    assert page == get(url) == get('/api/track183?boot=10&after=9999')
    assert observer.accept(page, 'mock')
    while observer.accept(get(observer.url), 'mock'):
        pass
    assert observer.missing == 10 and len(observer.gyros) == 160
    assert not observer.errors and not observer.tel
    esp(1355, 'D183,invalid,0000')
    bad = esp(1360, '@'+observer.url.split('?')[1])
    assert bad[-1].endswith(',X,crc')


def test_monitor_poll_does_not_change_drive(boards):
    # The event handler never creates a ticket or feeds the hold timer.
    stm, esp = boards
    def polled(t, op='.'):
        assert esp(t, '@boot=99&after=0')[0].startswith('W183,1,99,')
        return esp(t, op)
    sample, pwm, _, end = run((stm, polled), value(), fault='expire')
    assert pwm and pwm[-1][0] < 1300
    assert sample['phase'] in ('LINK_ABORTED','LINK_UNCONFIRMED')
    assert 'reason=' in end
