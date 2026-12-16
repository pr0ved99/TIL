"""SENSOR-LINK-54. Host compiler, two UART queues, a local Chrome pipe. No device I/O."""
import json
from pathlib import Path
import select
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
TESTS=HERE.parent
sys.path.insert(0,str(TESTS/'duty_sequence_candidate'))
from sequence import FLAGS, owner, web, native, change, ESP
from pc import span

CORE=TESTS.parent/'stm32_uart_mvp/Core'


def page(src):
    html=''.join(json.loads(line.strip().removesuffix(';')) for line in
        span(src,'static const char PAGE[] =','#else\nstatic const char PAGE[] =').splitlines()[1:])
    assert any('SENSOR-LINK '+v in html for v in ('54','55')) and 'BV,' in html and '모터 구동' in html
    # Keep the event handlers and validation; replace only the network transport.
    return html.split('<script>\n// The ESP serves')[0]+web.PORT+'</html>'


def make_stm(w):
    # Use the working firmware, never the earlier preview replacement.
    with patch.object(owner.pair,'stage',return_value=CORE):
        host=owner.native_stm(w)
    host=host.replace('DUTY_SELECT','DUTY_LIFTED')
    host=host.replace('"DUTY_PREVIEW,",13','"DUTY_RESULT,",12')
    host=change(host,'assert((v) == 0U)','(compare[(c)-1]=(v))')
    host=change(host,'static TIM_HandleTypeDef htim3, htim5;',
              'static TIM_HandleTypeDef htim3, htim5, htim4={.Instance=TIM4};\nstatic unsigned compare[2];')
    host=change(host,'assert(!running); ms += delay;', 'ms += delay;')
    host=change(host,'assert(level == GPIO_PIN_RESET);','assert(level==GPIO_PIN_RESET || level==GPIO_PIN_SET);')
    host=change(host,'{ assert(0); return HAL_ERROR; }','{ assert(t==&htim4); return HAL_OK; }')
    host=change(host,'__HAL_TIM_GET_AUTORELOAD(t) 999U','__HAL_TIM_GET_AUTORELOAD(t) 4420U')
    host=change(host,'assert(argc==11);','assert(argc==11 || argc==12); int track=argc==12?atoi(argv[11]):0;')
    host=host.replace('!strncmp(bytes,"DUTY_START,",11)',
        '(!strncmp(bytes,"DUTY_START,",11) || !strncmp(bytes,"DUTY_LEFT,",10) || !strncmp(bytes,"DUTY_RIGHT,",11))')
    host=change(host,'step<2200','step<(unsigned)atoi(argv[10])')
    host=change(host,'trace=atoi(argv[10])!=0;','trace=false;')
    host=change(host,'    unsigned done=0, finished=0;','    unsigned done=0, finished=0; int old=0;')
    host=change(host,'        progress();','''        usb[0]=0;
        progress();
        if (step==6020 && CASE("next_run")) {
            assert(stop_sent && finished && seen_result==1 && !old && s_state==ROBOT_DISARMED);
            stop_sent=finished=seen_result=app_tx=keep_count=start_sent=0;
        }
        if (step==2750U && CASE("estop_run")) estop=1;
        if (step==2750U && CASE("uart_run")) uart_mvp_on_uart_error(&huart1);
        if (old && step%5U==0) {
            int sign=old>0 ? 1 : -1;
            bool rotate=!(CASE("seek_none") || (CASE("seek_late") && old>-100) ||
                (CASE("seek_start") && old>(track==1?-56:-60)) ||
                (CASE("seek_retry") && (old==-41 || old==-72 || old==-100)) ||
                (CASE("seek_stall") && old<=-41) ||
                (CASE("seek_twitch") && step!=1700U));
            if (CASE("seek_reverse")) sign=-sign;
            if (rotate && track!=2 && !CASE("no_left") && !(CASE("retry_left") && bench_index>=3))
                htim3.counter-=sign;
            if (CASE("idle_move") && step==1700U) {
                if (track==1) ++htim5.counter;
                else ++htim3.counter;
            }
            if (rotate && track!=1 && !CASE("no_right") && !(CASE("stall_right") && bench_index>=2))
                htim5.counter+=sign;
        }''')
    host=change(host,'        assert(!motor_timer && !motor_left_duty_permille && !motor_right_duty_permille);',
            r'''        motor_output_applied_t motor=motor_output_get_applied();
        int left=motor.left_signed_permille, right=motor.right_signed_permille;
        int level=track==2 ? right : left;
        assert(motor_timer==&htim4 && level>=-100 && level<=100);
        assert(left==(track==2?0:level) && right==(track==1?0:level));
        assert(compare[0]==4421U*(unsigned)abs(left)/1000U);
        assert(compare[1]==4421U*(unsigned)abs(right)/1000U);
        assert(!level || (s_state==ROBOT_ARMED && !estop && preview.phase==PREVIEW_WAIT_KEEP));
        if (old!=level) {
            printf("OUTPUT %u %d\n",ms,level);
            old=level;
        }''')
    host=change(host,'    const char *outcome=pc_result','    assert(!old && !compare[0] && !compare[1]);\n    const char *outcome=pc_result')
    host=change(host,'keep_count==2 && app_tx==7','keep_count>2 && app_tx==keep_count+5')
    host=change(host,'        if (CASE("no_keep") && keep) return n;',r'''        if (CASE("no_keep") && keep) return n;
        if (CASE("lost_keep") && keep && step>=1600) return n;
        if (CASE("lost_echo") && keep && strstr(bytes,",quiet=")) return n;
        if (CASE("old_select") && select) {
            char bad[96]; strcpy(bad,bytes); memcpy(bad,"DUTY_SELECT",11);
            enqueue(&to_stm,bad,n,0); return n;
        }''')
    host=change(host,'    if (result) ++seen_result;', r'''    if (result) ++seen_result;
    if (ack && CASE("seek_ack") && strstr(uart,"type=SEEK_RIGHT,"))
        replace_once(uart,"SEEK_RIGHT","SSTEP_LEFT");
    if (!strncmp(uart,"DUTY_POINT,",11) && CASE("seek_field"))
        replace_once(uart,"m=0000","m=1000");
    if (result && CASE("seek_result"))
        replace_once(uart,"m=0000","m=1000");
    if (ack && CASE("wrong_side_ack") && strstr(uart,"type=DUTY_RIGHT,"))
        replace_once(uart,"DUTY_RIGHT","DUTY_START");
    if (!strncmp(uart,"DUTY_QUIET,",11) && CASE("lost_quiet")) uart[0]=0;
    if (!strncmp(uart,"DUTY_POINT,",11) && CASE("point_bad")) replace_once(uart,"arm=73","arm=74");''')
    return host


def build(w):
    src=ESP.read_text()
    code=native(src,owner.host(src))
    code=change(code,'now%(IS("loop") || IS("cut") ? 20 : 50)==0','now%20==0')
    code=change(code,'if (!mock_ws_output[0] && (IS("loop") || IS("cut"))) return;',
                'if (!mock_ws_output[0]) return;')
    code=change(code,'printf("STATE %s\\n",state);','printf("STATE %llu %s\\n",(unsigned long long)mock_now_ms,state);')
    code=code.replace('char state[320], line[320]', 'char state[448], line[320]')
    code=code.replace('const uint8_t max[]="PV,','const uint8_t max[]="BV,')
    code=code.replace('hi=150,step=1','hi=100,step=1').replace('msg.plan.high==150','msg.plan.high==100')
    code=change(code,'    CHECK(!pv_parse(max,sizeof max,&msg));',r'''    CHECK(!pv_parse(max,sizeof max,&msg));
    uint8_t bad[sizeof max]; memcpy(bad,max,sizeof max);
    bad[0]='P'; CHECK(!pv_parse(bad,sizeof bad-1,&msg));
    bad[0]='B'; strstr((char *)bad,"hi=100")[5]='1'; CHECK(!pv_parse(bad,sizeof bad-1,&msg));''')
    # Only clear the host's "one stop per run" assertions. Both boards retain state.
    code=change(code,'            CHECK(client && client->id!=old);',
                '''            CHECK(client && client->id!=old);
            CHECK(dp.phase==DP_PASS && !preview_owner.live && preview_owner.retired);
            stop_at=0;''')
    code=change(code,'        web_input();','''        if (IS("next_run") && now==6080) {
            CHECK(dp.phase==DP_IDLE && !preview_owner.used);
            revoked_at=0;
        }
        web_input();''')
    (w/'esp.c').write_text(code)
    (w/'stm.c').write_text(make_stm(w))
    modules=sorted(ESP.parent.glob('wifi_control_*.c'))
    subprocess.run(FLAGS+['-I.','-I'+str(CORE/'Inc'),'-I'+str(ESP.parent),
                          'esp.c','stm.c',CORE/'Src/duty_trial.c',*modules,'-o','pair'],
                   cwd=w,check=True,timeout=25)
    return page(src)


MODES=('UP','DOWN','RESTART','RDOWN')
SEARCH=('SEEK','SSTEP')
REST_MODES=('RESTART','RDOWN','SSTEP')

def run(w,c,h,case='ok',mode='UP',sign=1,lo=91,hi=93,want='PASS',target=0):
    if target: print(('both','left','right')[target],end=' ')
    print(case,mode,sign,lo,hi,end=' ',flush=True)
    key='KeyW' if sign==1 else 'KeyS'
    c.page(h)
    js=c.evaluate
    d='F' if sign==1 else 'R'
    js(f"$('target').value='{target}';$('mode').value='{mode}';$('dir').value='{d}';$('lo').value={lo};$('hi').value={hi};"
       "$('form').dispatchEvent(new Event('input'))")
    deadline=3600+(hi-lo+1)*(1800 if mode in REST_MODES else 1050)
    if want!='PASS' and mode not in SEARCH:deadline=7500
    if case=='next_run':deadline=13400
    args=[w/'pair',case,(MODES+SEARCH).index(mode),sign,lo,hi,1,860,64,want,deadline,target]
    outputs,events,phases=[],[],[]
    status=None
    released=False
    summary=''
    history={}
    if mode in SEARCH:
        assert js("plan().seek && ['lo','hi','step','dir'].every(id=>$(id).disabled)")
    with subprocess.Popen(list(map(str,args)),cwd=w,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,bufsize=0) as p:
        try:
            while True:
                if not select.select([p.stdout],[],[],6)[0]:raise TimeoutError(case)
                line=p.stdout.readline().decode().strip()
                if not line:break
                kind,_,data=line.partition(' ')
                if kind=='OUTPUT':
                    outputs.append(tuple(map(int,data.split())))
                    continue
                if kind=='ACK':
                    events.append(json.loads(data))
                    continue
                if kind==case:
                    summary=line
                    continue
                assert kind=='STATE',line
                ts,msg=data.split(' ',1)
                t=int(ts)
                status=json.loads(msg)
                if not phases or phases[-1]!=status['phase']:phases.append(status['phase'])
                if status['owner']:
                    assert status['target']==target, status
                    if mode in SEARCH and case!='seek_field':
                        mask=int(status['miss'],16)
                        i=status['index']
                        done=i//2 if mode=='SSTEP' else max(0,i-1)
                        assert mask < 1<<done
                        assert history.setdefault(done,mask)==mask
                events.append(status)
                call='sim.at='+ts+';'+json.dumps(events)+'.forEach(sim.receive);sim.tick();'
                events=[]
                if case=='next_run' and t==6080:
                    assert status['phase']=='READY' and status['session']!=first_session, status
                    c.page(h)
                    js(f"$('target').value='{target}';$('mode').value='RESTART';$('dir').value='R';$('lo').value={lo};$('hi').value={hi};"
                       "$('form').dispatchEvent(new Event('input'))")
                    key='KeyS'
                    released=False
                if t==860 or (case=='next_run' and t==6260):
                    if t==860:first_session=status['session']
                    js(call+"$('arm').click();")
                    call=''
                    c.key(key)
                elif t==1700 and case in ('keyup','blur','space'):
                    js(call)
                    call=''
                    if case=='keyup':c.key(key,False)
                    elif case=='space':c.key('Space')
                    else:js("window.dispatchEvent(new Event('blur'))")
                    released=True
                elif (t-860)%360==0 and t>860 and case!='repeat_loss' and not released:
                    js(call)
                    call=''
                    c.key(key,True,True)
                if status['phase'] in ('PASS','ABORTED','UNCONFIRMED') and not released:
                    js(call); call=""
                    c.key(key,False)
                    released=True
                sent,title,hint=js(call+"[sim.out.splice(0),$('phase').textContent,$('hint').textContent]")
                if t==1700 and case=='lost':sent.append('@lost')
                if t==6020 and case=='next_run':
                    assert title=='시험 완료 · 정지 확인' and not js("$('again').hidden")
                    sent.append('@reopen')
                assert all(s.startswith(('BV,','@lost','@reopen')) for s in sent)
                p.stdin.write((''.join(s+'\n' for s in sent)+'\n').encode())
            rc=p.wait(timeout=3)
            assert rc==0 and summary and phases[-1]==want,(rc,summary,phases,outputs[-4:],status,p.stderr.read()[-350:])
        finally:
            if p.poll() is None:p.kill()
    vals=[x for tick,x in outputs]
    assert not vals or vals[-1]==0
    if mode in SEARCH:
        if case in ('seek_start','seek_retry','seek_late','seek_none'):
            first=56 if target==1 else 60
            skipped={'seek_none':set(range(40,101)), 'seek_retry':{41,72,100},
                     'seek_late':set(range(40,100)), 'seek_start':set(range(40,first))}[case]
            assert set(history)==set(range(62)),history
            for done,mask in history.items():
                assert mask==sum(1<<(v-40) for v in skipped if v<40+done),(done,mask)
            value,count,ranges=js("[$('value').textContent,$('seekCount').textContent,$('missList').textContent]")
            start=min(set(range(40,101))-skipped,default=None)
            assert value==('−'+str(start)+'‰' if start else '—'),(title,value)
            assert count==f'판정 61 / 61 · 회전 {61-len(skipped)} · 미출발 {len(skipped)}',count
            if case=='seek_retry':assert ranges=='미출발 −41‰, −72‰, −100‰',ranges
            if case=='seek_none':
                assert title=='전 구간 미출발 · 정지 확인' and status['reason']=='no_start',(title,status)
                assert [x for x in vals if x]==list(range(-40,-101,-1))
                assert len(vals)==(122 if mode=='SSTEP' else 62)
                for (a,v),(b,_) in zip(outputs,outputs[1:]):
                    assert 980<=b-a<=1025 if v else 400<=b-a<2000
            print('first',value,count,end=' ')
        if case=='seek_stall':assert vals==[-40,-41,0] and status['reason']=='stopped'
        if case=='seek_reverse':assert vals==[-40,0] and status['reason']=='reverse'
        if case=='seek_twitch':assert vals==[-40,0] and status['reason']=='motion_unknown',status
        if case=='seek_ack':assert not vals and status['reason']=='ack_mismatch',status
        if case=='seek_field':assert vals==[-40,0] and status['reason']=='point_mismatch',status
        if case=='seek_result':assert vals[-1]==0 and status['reason']=='result_mismatch',status
    if want=='PASS':
        expected=[]
        for i in (range(hi,lo-1,-1) if mode in ('DOWN','RDOWN') else range(lo,hi+1)):
            expected.append(sign*i)
            if mode in REST_MODES:expected.append(0)
        if mode not in REST_MODES:expected.append(0)
        if case=='next_run':
            assert phases.count('PASS')==2
            for i in range(lo,hi+1):expected.extend([-i,0])
        assert vals==expected and title=='시험 완료 · 정지 확인',(vals[-5:],title,hint)
        for (t,v),(later,_) in zip(outputs,outputs[1:]):
            assert (980<=later-t<=1025 if v else 400<=later-t<(4000 if case=='next_run' else 2000)),(t,v,later)
    else:
        assert 'PASS' not in phases
        if case in ('no_right','lost_quiet','lost_echo','keyup','blur','space','lost','repeat_loss'):
            assert vals==[sign*lo,0],vals
        if case in ('old_select','wrong_side_ack'):assert not vals
        if case in ('idle_move','no_left'):
            assert vals==[sign*lo,0] and status['sides']==(3-target if case=='idle_move' else 1),status
            assert status['reason']==('idle_moved' if case=='idle_move' else 'no_start'),status
        if case=='retry_left':
            initial=hi if mode=='RDOWN' else lo
            after=hi-1 if mode=='RDOWN' else lo+1
            assert vals==[-initial,0,-after,0],vals
        if case=='stall_right':assert vals==[hi,hi-1,0],vals
    print(want,summary.split('reason=')[1].split()[0],len(vals),'transitions',title,hint[:26])
    return outputs

def test(w,h):
    with web.Chrome(w) as c:
        run(w,c,h,'next_run')
        for m in MODES:
            for s in (1,-1):
                run(w,c,h,mode=m,sign=s)
        for case in ('keyup','blur','space','lost','repeat_loss','old_select','no_right',
                     'lost_quiet','lost_echo','point_bad','lost_keep','uart_run',
                     'stop_ack_lost','stop_tel_lost','estop_run','retry_left','stall_right'):
            want='UNCONFIRMED' if case.startswith('stop_') or case=='estop_run' else 'ABORTED'
            mode='DOWN' if case=='stall_right' else 'RESTART'
            run(w,c,h,case,mode,-1 if case=='retry_left' else 1,want=want)

        if '--single' in sys.argv:
            for target in (1,2):
                for m in MODES:
                    for sign in (1,-1):
                        run(w,c,h,mode=m,sign=sign,lo=50,hi=52,target=target)
                for case in ('idle_move','no_left' if target==1 else 'no_right','keyup',
                             'lost','stop_tel_lost','estop_run'):
                    want='UNCONFIRMED' if case in ('stop_tel_lost','estop_run') else 'ABORTED'
                    run(w,c,h,case,'RDOWN' if case in ('stop_tel_lost','estop_run') else 'UP',
                        target=target,want=want)
            run(w,c,h,'wrong_side_ack',target=2,want='ABORTED')
            run(w,c,h,'retry_left','RDOWN',-1,target=1,want='ABORTED')
            run(w,c,h,'stall_right','DOWN',target=2,want='ABORTED')
        if '--full' in sys.argv:
            for m in MODES:
                for s in (1,-1):
                    run(w,c,h,mode=m,sign=s,lo=1,hi=100)
if __name__=='__main__':
    with TemporaryDirectory() as d:
        w=Path(d)
        test(w,build(w))
