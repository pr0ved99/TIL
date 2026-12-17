"""Offline Chrome or scripted client -> ESP C -> in-memory UART -> STM C -> observer."""
import csv
import json
from pathlib import Path
from subprocess import Popen, PIPE, STDOUT
from tempfile import TemporaryDirectory
from threading import Timer

from candidate91 import base, c, sources, edit, OUT, STM, ESP

# Expected physical motor polarity, independent of the candidate's codec.
PAIRS = {'FF': (1,1,'KeyW'), 'RR': (-1,-1,'KeyS'),
         'RF': (-1,1,'KeyA'), 'FR': (1,-1,'KeyD')}


def instrument(w):
    # Derive encoder counts from a separate, fixed oracle on the test side.
    host=w/'stm.c'
    src=edit(host.read_text(), 'void HAL_GPIO_WritePin(int port, int pin, GPIO_PinState level) { assert(level==GPIO_PIN_RESET || level==GPIO_PIN_SET); }',
    '''static int pins91[2] = {-1,-1};
void HAL_GPIO_WritePin(int port, int pin, GPIO_PinState level) {
    assert(level==GPIO_PIN_RESET || level==GPIO_PIN_SET);
    if (port==MOTOR_LEFT_DIR_GPIO_Port && pin==MOTOR_LEFT_DIR_Pin) pins91[0]=level;
    if (port==MOTOR_RIGHT_DIR_GPIO_Port && pin==MOTOR_RIGHT_DIR_Pin) pins91[1]=level;
}''')
    src=edit(src, '    trace=false;', '''    const int right_dir = track==3 ? -dir : dir;
    trace=false;''')
    src=edit(src, '            htim5.counter=start5+(uint32_t)dir*r;', '''            htim5.counter=start5+(uint32_t)right_dir*r;
            if (CASE("no_left")) htim3.counter=start3;
            if (CASE("wrong_left")) htim3.counter=(start3+(uint32_t)dir*l)&65535U;
            if (CASE("wrong_right")) htim5.counter=start5-(uint32_t)right_dir*r;
            if (CASE("stall_left") && age>420U)
                htim3.counter=(start3-(uint32_t)dir*126U)&65535U;
            if (CASE("uart_fault") && age==450U) uart_mvp_on_uart_error(&huart1);''')
    src=edit(src, '        if (left) assert(left*dir>0 && right*dir>0);', '''        if (left) {
            assert(left==90*dir && right==90*right_dir);
            assert(pins91[0]==(dir<0) && pins91[1]==(right_dir>0));
        }''')
    host.write_text(src)
    lane=w/'lanes69.inc'
    s=edit(lane.read_text(), '        ++app_tx;', r'''        if (!strncmp(body,"B1",2)) {
            bool select=strstr(body,"DUTY_LIFTED,")!=NULL;
            bool start=strstr(body,"DUTY_START,")!=NULL;
            bool keep=strstr(body,"DUTY_KEEP,")!=NULL;
            bool active=first_on && step<first_on+900;
            if ((select && CASE("select_swap")) || (start && CASE("start_swap")) ||
                (keep && !first_on && CASE("keep_early")) || (keep && active && CASE("keep_swap")))
                body[3]=body[3]=='F'?'R':'F';
            if ((select && CASE("select_strip")) || (start && CASE("start_strip")) ||
                (keep && active && CASE("keep_strip"))) memmove(body,body+5,strlen(body+5)+1);
            if (select && CASE("bad_tag")) body[2]='X';
            if (start && CASE("wrong_dir")) {
                char *dir=strstr(body,",dir=")+5;
                *dir=*dir=='F'?'R':'F';
            }
            if (start && CASE("start_91")) {
                mutate(body,"lo=90","lo=91"); mutate(body,"hi=90","hi=91");
            }
            if (start && CASE("start_range")) mutate(body,"lo=90","lo=89");
            if (start && CASE("wrong_target")) mutate(body,"DUTY_START,","DUTY_LEFT,");
            if (start && CASE("wrong_mode")) mutate(body,"mode=DOWN","mode=UP");
            if (keep && CASE("lost_keep")) return n;
            if (keep && active && CASE("expired_arm")) mutate(body,"arm=73","arm=72");
            if (keep && active && CASE("bad_seq")) mutate(body,"seq=","seq=9");
            if (keep && active && CASE("cut_keep")) body[10]=0;
        }
        if (stop && CASE("cut_link")) return n;
        if (first_on && !stop && CASE("cut_link")) return n;
        ++app_tx;''')
    s=edit(s,'            if (keep && active && CASE("cut_keep")) body[10]=0;',
           r'''            if (keep && active && CASE("cut_keep")) {
                body[10]=0;
                printf("TRUNCATED %u %s\n",step,body);
                enqueue(&to_stm,body,strlen(body),0);
                return n;
            }''')
    s=edit(s,'        if (drive && !dropped) {',r'''        if (!strncmp(uart,"B1",2)) {
            bool select=strstr(uart,"type=DUTY_LIFTED,")!=NULL;
            bool start=strstr(uart,"type=DUTY_START,")!=NULL;
            if ((select && CASE("select_ack")) || (start && CASE("start_ack")) ||
                (CASE("point_ack") && strstr(uart,"DUTY_POINT,")) ||
                (CASE("quiet_ack") && strstr(uart,"DUTY_QUIET,")) ||
                (CASE("keep_ack") && first_on && strstr(uart,"type=DUTY_KEEP,")) ||
                (CASE("result_ack") && result))
                uart[3]=uart[3]=='F'?'R':'F';
            if (start && CASE("lost_ack")) uart[0]=0;
            if (start && CASE("plain_ack")) memmove(uart,uart+5,strlen(uart+5)+1);
        }
        if (!strncmp(uart,"TEL,",4) && first_on && !stop_sent &&
            step<first_on+900 && CASE("bad_pwm") && !dropped && strstr(uart,"right_pwm=")) {
            char *p=strstr(uart,"right_pwm=")+10;
            if (*p=='-') { mutate(uart,"right_pwm=-90","right_pwm=90"); dropped=true; }
            else if (*p=='9') { mutate(uart,"right_pwm=90","right_pwm=-90"); dropped=true; }
        }
        if (drive && !dropped) {''')
    lane.write_text(s)
    base.old.compile_pair(w)


def run(w,pair,name,expect,chunk=64,at=860,browser=None,page=None,save=False):
    left,right,key=PAIRS[pair]
    frames,events,lines,writes=[],[],[],[]
    released,changed=False,False
    final=None
    if browser:
        browser.page(page)
        js=browser.evaluate
        js("""window.pick91=(v)=>{$('test').value='pair';$('tracks').value=v;
              $('form').dispatchEvent(new Event('input'))};pick91('')""")
        assert js("!plan() && $('arm').disabled && $('dir').parentElement.hidden")
        js("pick91('"+pair+"')")
        assert js("plan().key")==key[-1] and js("plan().other")==90*right
        assert js("plan().value")==90*left and js("$('plan').textContent.endsWith('1초')")
    args=[w/'pair',name,1,left,90,90,1,at,chunk,expect,4600,3 if left!=right else 0]
    with Popen(list(map(str,args)),cwd=w,stdin=PIPE,stdout=PIPE,stderr=STDOUT,text=True) as p:
        timer=Timer(22,p.kill)
        timer.start()
        try:
            for line in p.stdout:
                lines.append(line.rstrip())
                kind,_,body=line.strip().partition(' ')
                if kind=='OUTPUT':
                    writes.append(tuple(map(int,body.split())))
                if kind=='OBSERVER':
                    final=json.loads(body)
                if kind=='ACK':
                    events.append(json.loads(body))
                if kind!='STATE':
                    continue
                tm,state=body.split(' ',1)
                t,x=int(tm),json.loads(state)
                batch=[]
                if browser:
                    if not changed and x.get('left') and name in ('changed_view','changed_sign'):
                        changed=True
                        if name=='changed_view': x['tracks']='FF' if pair!='FF' else 'FR'
                        else: x['right']*=-1
                    events.append(x)
                    js(f'sim.at={t};{json.dumps(events)}.forEach(sim.receive);sim.tick()')
                    events=[]
                    if t==at:
                        assert js("!$('arm').disabled && !sim.out.length")
                        js("$('arm').click()")
                        assert js("$('phase').textContent==='키 입력 대기' && !sim.out.length")
                        browser.key(key)
                    elif t>at and (t-at)%360==0 and not released:
                        browser.key(key,repeat=True)
                    if not released and x.get('left') and name in ('keyup','blur','space'):
                        if name=='keyup': browser.key(key,False)
                        if name=='blur': js("window.dispatchEvent(new Event('blur'))")
                        if name=='space': browser.key('Space')
                        released=True
                    if not released and x['phase'] in ('PASS','ABORTED','UNCONFIRMED'):
                        browser.key(key,False)
                        released=True
                    batch=js('sim.out.splice(0)')
                else:
                    session=f'b={x["boot"]},s={x["session"]},q={len(frames)+1}'
                    ticket=f'{session},k={x["ticket"]}'
                    if t==at:
                        assert x['phase']=='READY' and x['ticket']
                        arg={'bad_web':'FX','extra_web':pair+',level=100','missing_web':'',
                             'repeat_web':pair+',tracks='+pair}.get(name,pair)
                        batch=[f'BV,PAIR1,{ticket},tracks={arg}']
                    elif frames and not released and x['phase'] in ('RUNNING','STOPPING'):
                        if x['sel']:
                            assert x['tracks']==pair
                        if (name=='release' and x.get('left')) or (name=='early_release' and t>=at+220):
                            released=True
                            batch=[f'BV,RELEASE,{session},sel={x["sel"]}']
                        elif t-frames[-1][0]>=120 and x['ticket'] and not (name=='hold_lost' and writes):
                            suffix=',tracks='+pair
                            if writes and name=='hold_swap': suffix=',tracks='+('RF' if pair!='RF' else 'RR')
                            if name=='hold_plain': suffix=''
                            batch=[f'BV,HOLD,{ticket},sel={x["sel"]}{suffix}']
                for msg in batch:
                    frames.append((t,msg))
                    lines.append(f'WEB {t} {msg}')
                p.stdin.write(''.join(msg+'\n' for msg in batch)+'\n')
                p.stdin.flush()
            status=p.wait()
        finally:
            timer.cancel()
            if p.poll() is None: p.kill()
    if status or not final:
        print(*(l[:200] for l in lines if not l.startswith(('STATE','RX ','ACK ')) and 'TEL,' not in l),sep='\n')
        raise AssertionError((status,pair,name,expect,final,lines[-1:]))
    assert final['phase']==('READY' if expect=='IDLE' else expect) and not any(final[k] for k in ('left','right','lc','rc') if expect!='UNCONFIRMED')
    assert sum('DISARM,seq=' in l for l in lines if l.startswith('TX ')) == (0 if expect=='IDLE' or name=='cut_link' else 1)
    if expect!='IDLE':
        assert final['tracks']==pair and final['owner']==1 and final['sel']==1
    assert not writes or (len(writes)==2 and writes[0][1:]==(90*left,90*right) and writes[1][1:]==(0,0))
    if expect=='PASS':
        assert final['index']==2 and final['proposed']==left*90 and writes
        ticks=[int(l.split('t_ms=')[1]) for l in lines if l.startswith('RX ') and 'DUTY_POINT,' in l]
        assert len(ticks)==2 and ticks[1]-ticks[0]==1000, ticks
        tx=[l.split(' ',2)[2] for l in lines if l.startswith('TX ') and 'DUTY_' in l]
        rx=[l.split(' ',2)[2] for l in lines if l.startswith('RX ') and 'DUTY_' in l]
        assert tx and rx and all(l.startswith('B1'+pair+',') for l in tx+rx)
    if name in ('changed_view','changed_sign'): assert changed
    if name in ('release','early_release','keyup','space','blur','changed_view','changed_sign'):
        assert sum(msg.startswith('BV,RELEASE,') for _,msg in frames)==1
    label=''
    if browser:
        label=js("$('phase').textContent")
        assert frames[0][1].startswith('BV,PAIR1,') and frames[0][1].endswith('tracks='+pair)
        assert label==('시험 완료 · 정지 확인' if expect=='PASS' else
            '결과 미확인' if name=='changed_view' else '정지 미확인' if expect=='UNCONFIRMED'
            else '중단 · 정지 확인'),(label,final,name)
    if save:
        (OUT/f'{pair}_{name}.log').write_text('\n'.join(l for l in lines if not l.startswith('STATE '))+'\n')
    return dict(tracks=pair,case=name,chunk=chunk,select_ms=at,phase=expect,reason=final['reason'],
                window=label,left=writes[0][1] if writes else 0,right=writes[0][2] if writes else 0,
                on_step=writes[0][0] if writes else '',off_step=writes[-1][0] if writes else '',
                final_pwm='0/0',index=final['index'])


PRE = """select_swap start_swap keep_early select_strip start_strip bad_tag wrong_dir start_91
         start_range wrong_target wrong_mode lost_keep select_ack start_ack lost_ack plain_ack
         hold_plain early_release""".split()
MID = """keep_swap keep_strip expired_arm bad_seq cut_keep point_ack quiet_ack keep_ack
         result_ack bad_pwm no_left no_right wrong_left wrong_right stall_left stall
         hold_swap hold_lost release result_lost uart_fault""".split()
UNCONFIRMED = 'stop_ack_lost stop_tel_lost estop_p cut_link'.split()
INVALID = 'bad_web extra_web missing_web repeat_web'.split()


def regress(src):
    import inspect
    from unittest.mock import patch
    # Only the expected heading changes in the inherited Chrome test.
    import check77
    scope=vars(check77).copy()
    exec(edit(inspect.getsource(check77.regression),'SENSOR-LINK 77','SENSOR-LINK 91'),scope)
    with TemporaryDirectory() as tmp, patch.object(base.old,'regression',scope['regression']):
        base.regression(src,Path(tmp))
        files=[]
        for path in sorted(Path(tmp).glob('*.csv')):
            assert path.read_bytes()==(base.OUT/'installed'/path.name).read_bytes(),path
            files.append(dict(table=path.name,rows=len(path.read_text().splitlines())-1,identical=True))
        assert len(files)>=6
        base.test.table(OUT,'regression',files)
        print('Previous results unchanged:',sum(row['rows'] for row in files))


def check():
    src=sources()
    OUT.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        page=base.prev.build(w,src)
        instrument(w)
        rows=[]
        for pair in PAIRS:
            for at in (860,920,980,1040,1100):
                for chunk in (64,9):
                    rows.append(run(w,pair,'normal','PASS',chunk,at))
            for group,expect in ((INVALID,'IDLE'),(PRE+MID,'ABORTED'),(UNCONFIRMED,'UNCONFIRMED')):
                for name in group:
                    row=run(w,pair,name,expect,save=(pair=='RF' and name in ('start_ack','keep_swap','release','cut_link')))
                    assert bool(row['left'])==(name in MID+UNCONFIRMED),row
                    if name.startswith('wrong_') and name in MID: assert row['reason']=='reverse'
                    if name in ('no_left','no_right'): assert row['reason']=='no_start'
                    if name in ('stall_left','stall'): assert row['reason']=='stopped'
                    if name=='cut_link': assert row['off_step']-row['on_step']<=300
                    rows.append(row)
            print(pair,'done',len(rows),flush=True)
        base.test.table(OUT,'cases',rows)
        with TemporaryDirectory() as profile, c.verify.web.Chrome(Path(profile)) as browser:
            browser.resize(980,900)
            rows=[]
            for pair in PAIRS:
                for name in ('normal','keyup','space','blur','changed_view','changed_sign','stop_tel_lost'):
                    expect='PASS' if name=='normal' else 'UNCONFIRMED' if name=='stop_tel_lost' else 'ABORTED'
                    rows.append(run(w,pair,name,expect,browser=browser,page=page,save=name=='normal'))
            base.test.table(OUT,'browser',rows)
            print('Chrome',len(rows),flush=True)
    for old_peer in (STM,ESP):
        with TemporaryDirectory() as tmp:
            w=Path(tmp)
            base.prev.build(w,{**src,old_peer:old_peer.read_text()})
            result=[]
            for pair in PAIRS:
                row=run(w,pair,'mixed','ABORTED' if old_peer==STM else 'IDLE')
                assert not row['left']
                result.append(row)
            base.test.table(OUT,'old_stm' if old_peer==STM else 'old_esp',result)
            print('Mixed version blocked',old_peer.name,flush=True)
    regress(src)
    (OUT/'candidate_hashes.json').write_text(json.dumps(base.prev.digests(src),indent=2)+'\n')
    assert sources()==src


if __name__=='__main__':
    check()
