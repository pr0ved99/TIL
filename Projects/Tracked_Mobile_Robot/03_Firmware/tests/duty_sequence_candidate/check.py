"""SENSOR-LINK-50. Native C, simulated clock, Chrome pipes. No robot connection."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import select
import subprocess
from tempfile import TemporaryDirectory
from sequence import HERE, ESP, TARGET, build, change, page, web

MODES=('UP','DOWN','RESTART')
MOTION_FAULTS={
    # number of accepted points, duty_reason_t, side mask, elapsed since last point, UI
    'no_right': (1,9,2,500,'오른쪽 출발 실패'),
    'no_both': (1,9,3,500,'양쪽 출발 실패'),
    'no_restart': (3,9,1,500,'왼쪽 출발 실패'),
    'stall_right': (2,10,2,300,'오른쪽 회전 멈춤'),
    'reverse_left': (2,8,1,5,'왼쪽 역방향'),
    'tail_loss': (1,11,2,1000,'오른쪽 회전 미확인'),
}


def ui(proof=False):
    # Use the reviewed page before its network adapter. The replacement port
    # passes only strings between the renderer and the two native test units.
    h=page().split('<script>\n// The ESP serves')[0]
    h=change(h,'SENSOR-LINK 47','SENSOR-LINK 50')
    h=change(h,'첫 값만 계산해. PWM이 0인지 확인하고 키를 눌러 줘.',
             'PC 모의 시험 · 계산값과 PWM 보고를 따로 표시해.')
    h=change(h,'<small>확인된 첫 듀티</small>',
             '<small>진행 순번</small><div id="counter">0</div>'
             '<small>현재 계산값</small><div id="next">—</div><small>종료 후 확인한 첫 값</small>')
    h=change(h,"  function controls(){",(HERE/'progress.js').read_text()+'\n  function controls(){')
    h=change(h,"    if(x.phase==='PASS'){","    if(!progress(x))return invalid();\n    if(x.phase==='PASS'){")
    h=change(h,'첫 값 계산 중','계획 계산 중')
    h=change(h,"'승인과 새 정지 표본을 확인했어.'","abortHint(x)")
    assert h.count('now()-start>=1100')==2
    h=h.replace('now()-start>=1100','now()-start>=deadline()')
    h=change(h,'now()-start>=1550','now()-start>=deadline()+450')
    if proof:
        h=change(h,'SENSOR-LINK 50','SENSOR-LINK 51')
        # Include the maximum number of zero intervals. Freshness of each
        # reply, each KEEP and each stop is still checked independently.
        h=change(h,"2000+1000*n+(picked.m==='RESTART'?400*(n-1):0)",
                 "2000+1020*n+2000*(picked.m==='RESTART'?n:1)")
    assert 'new WebSocket' not in h
    return h+web.PORT+'</html>\n'


def expected(mode,sign,lo,hi,inc):
    levels=list(range(lo,hi+1,inc))
    if mode=='DOWN': levels.reverse()
    seq=[]
    for level in levels:
        seq.append(level*sign)
        if mode=='RESTART': seq.append(0)
    if mode!='RESTART': seq.append(0)
    return seq


def trial(w,c,case,want='PASS',mode='UP',sign=1,lo=1,hi=4,inc=1,chunk=64,
          *, proof=False, coast_ms=0, audit=None):
    seq=expected(mode,sign,lo,hi,inc)
    key='KeyW' if sign==1 else 'KeyS'
    c.page(ui(proof))
    config=dict(mode=mode,dir='F' if sign==1 else 'R',lo=lo,hi=hi,step=inc)
    js=c.evaluate
    js("Object.entries("+json.dumps(config)+").forEach(([k,v])=>$(k).value=v);"
       "$('form').dispatchEvent(new Event('input'))")
    assert 0<=coast_ms<=2000 and coast_ms%5==0
    duration=3200+sum(1000 if v else 400+coast_ms for v in seq)
    args=[w/'pair',case,MODES.index(mode),sign,lo,hi,inc,860,chunk,want,duration]
    points=[]
    local=[]
    quiet=[]
    shown=[]
    shown_at=[]
    begin=done=None
    frames=[]
    phases=[]
    acks=[]
    faults=[]
    mismatches=0
    released=False
    summary=None
    with subprocess.Popen(list(map(str,args)),cwd=w,stdin=subprocess.PIPE,
                          env=dict(os.environ,TMR_PC_COAST_MS=str(coast_ms)),
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0) as p:
        try:
            while True:
                if not select.select([p.stdout],[],[],6)[0]: raise TimeoutError(case)
                line=p.stdout.readline().decode().strip()
                if not line:break
                kind,_,data=line.partition(' ')
                if kind=='LOCAL':
                    local.append(tuple(map(int,data.split())))
                    continue
                if kind=='QUIET':
                    quiet.append(tuple(map(int,data.split())))
                    continue
                if kind=='BEGIN':
                    assert begin is None
                    begin=int(data)
                    continue
                if kind=='DONE':
                    assert done is None
                    done=int(data)
                    continue
                if kind=='POINT':
                    points.append(tuple(map(int,data.split())))
                    continue
                if kind=='FAULT':
                    faults.append(tuple(map(int,data.split())))
                    continue
                if kind=='ACK':
                    acks.append(json.loads(data))
                    continue
                if kind==case:
                    summary=line
                    continue
                assert kind=='STATE',line
                ts,msg=data.split(' ',1)
                t=int(ts)
                x=json.loads(msg)
                if x['left'] or x['right']:
                    assert case=='false_pwm' and (x['left'],x['right'])==(1,0)
                    mismatches+=1
                if not phases or x['phase']!=phases[-1]: phases.append(x['phase'])
                if case=='ui_corrupt' and x['index']==2:x['level']=100
                events=[] if case=='frozen' and t>=2720 else acks+[x]
                acks=[]
                setup=''
                if t==860:
                    setup="$('arm').click();"
                if t==2720:
                    if case=='blur': setup="window.dispatchEvent(new Event('blur'));"
                    if case=='lost': setup="sim.lost();"
                calls='sim.at='+ts+';'+json.dumps(events)+'.forEach(sim.receive);sim.tick();'+setup
                if t==860 or (t==2720 and case in ('keyup','space')) or (t==2480 and case=='rest_release'):
                    js(calls)
                    calls=''
                    if t==860: c.key(key)
                    elif case in ('keyup','rest_release'): c.key(key,False)
                    else: c.key('Space')
                messages,title,value,idx,level=js(calls+
                    "[sim.out.splice(0),$('phase').textContent,$('value').textContent,"
                    "$('counter').textContent,$('next').textContent]")
                if t==2720 and case=='lost': messages.append('@lost')
                if not released and x['phase'] in ('PASS','ABORTED','UNCONFIRMED'):
                    c.key(key,False)
                    released=True
                if x['phase']!='PASS': assert value=='—'
                if idx!='0' and (not shown or idx!=shown[-1][0]):
                    shown.append((idx,level))
                    shown_at.append(t)
                frames.extend((t,s) for s in messages)
                for s in messages:
                    assert s.startswith(('PV,','@lost')) and len(s)<=128 and '\n' not in s
                p.stdin.write((''.join(s+'\n' for s in messages)+'\n').encode())
            assert p.wait(timeout=3)==0,(case,phases,points[-3:],summary,p.stderr.read())
        finally:
            if p.poll() is None:p.kill()
    assert summary and 'PWM=0/0' in summary and summary.split()[1]==want,(summary,want)
    actions=[s.split(',')[1] for t,s in frames if s.startswith('PV,')]
    assert actions.count('SELECT')==1 and actions.count('RELEASE')<=1
    assert 'RELEASE' not in actions or actions[-1]=='RELEASE'
    elapsed=None
    if want=='PASS':
        assert phases==['READY','RUNNING','STOPPING','PASS'],(case,phases)
        assert not faults and 'RELEASE' not in actions and 'HOLD' in actions
        assert [q for q,t,v in points]==list(range(1,len(seq)+1))
        assert [v for q,t,v in points]==seq
        assert begin is not None and done is not None
        assert 400<=(points[0][1]-begin)%2**32<=420
        assert 400+coast_ms<=(done-points[-1][1])%2**32<=420+coast_ms
        assert not quiet or proof
        if proof:
            assert local==points,(case,local[-2:],points[-2:])
            rests=[(idx,tick) for idx,tick,v in points if not v]
            assert len(quiet)==len(rests)
            for (idx,tick),(i,since,report) in zip(rests,quiet):
                assert idx==i and (since-tick)%2**32==coast_ms
                assert 200<=(report-since)%2**32<=220
                after=points[i][1] if i<len(points) else done
                assert 400<=(after-since)%2**32<=420 and (after-tick)%2**32<2000
        elapsed=(done-begin)%2**32
        for (_,t,v),(_,later,_) in zip(points,points[1:]):
            nominal=1000 if v else 400+coast_ms
            assert nominal<=((later-t)%2**32)<=nominal+20
        label=lambda v: ('+' if v>0 else '−' if v<0 else '')+str(abs(v))+'‰'
        assert shown==[(f'{i} / {len(seq)}',label(v)) for i,v in enumerate(seq,1)], (case,shown[-3:])
        assert title=='계산 완료 · 정지 확인' and value==label(seq[0]),(title,value)
    else:
        assert bool(mismatches)==(case=='false_pwm')
        assert value=='—' and 'PASS' not in phases and phases[-1]==want
        if case in ('keyup','space','blur','lost','frozen','ui_corrupt'):
            assert len(points)<=2 and actions.count('RELEASE')==int(case!='lost')
        if case=='rest_release':
            assert [v for _,_,v in points]==[-1,0] and actions[-1]=='RELEASE'
        if case in MOTION_FAULTS:
            n,code,sides,after,expected_hint=MOTION_FAULTS[case]
            assert len(points)==n and [v for _,_,v in points]==seq[:n]
            assert faults==[((points[-1][1]+after)%2**32,code,sides)],(points,faults)
            hint=js("$('hint').textContent")
            assert hint.startswith(expected_hint),(case,hint,x)
        if case=='late_encoder':
            assert x['reason']=='model_guard' and x['sides']==0
        if case=='bad_abort':
            assert x['reason']=='invalid_abort' and x['sides']==0
        if case.startswith('stop_'): assert title=='정지 미확인'
    print(case,mode,sign,want,'points',len(points),'HOLD',actions.count('HOLD'),
          'plan_ms',elapsed,title,summary.split('reason=')[1].split()[0],faults)
    if audit is not None:
        audit.update(points=points,local=local,quiet=quiet,begin=begin,done=done,elapsed=elapsed,
                     faults=faults,reason=summary.split('reason=')[1].split()[0])
    if case=='normal':
        return [(mode,config['dir'],i,(tick-begin)%2**32,value,at-shown_at[0])
                for (i,tick,value),at in zip(points,shown_at)]


def save(out, rows):
    out.mkdir(parents=True,exist_ok=True)
    path=out/'sequence.csv'
    with path.open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['mode','direction','index','stm_from_start_ms','signed_permille',
                         'screen_from_first_ms'])
        writer.writerows(rows)
    print(sha256(path.read_bytes()).hexdigest(),path.name)


def main():
    if not __debug__:raise SystemExit('Enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--short',action='store_true')
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    if args.short and args.out:parser.error('Only export full runs')
    rows=[]
    counts=Counter()
    with TemporaryDirectory(prefix='tmr50-') as d:
        w=Path(d)
        build(w)
        with web.Chrome(w) as chrome:
            def run(case,want='PASS',**kw):
                result=trial(w,chrome,case,want,**kw)
                counts[want]+=1
                if result:rows.extend(result)
            for mode in MODES:
                for sign in [1,-1]:
                    run('normal',mode=mode,sign=sign,hi=4 if args.short else 100)
            if args.short:return
            run('tick_wrap',mode='DOWN',sign=-1)
            run('poll20',mode='RESTART')
            run('fragment',mode='DOWN',lo=70,hi=90,inc=10,chunk=7)
            run('limit',mode='RESTART',lo=150,hi=150,sign=-1)
            run('rest_release','ABORTED',mode='RESTART',sign=-1)
            run('no_both','ABORTED',sign=-1)
            run('no_restart','ABORTED',mode='RESTART',sign=-1)
            for case in ('keyup','blur','space','frozen','lost','ui_corrupt','skip','number','value',
                         'duplicate','point_arm','point_time','no_right','stall_right','reverse_left',
                         'late_encoder','late_rx','late_ack_loss','tel_lost','false_pwm','result_lost','bad_abort'):
                run(case,'ABORTED')
            for case in ('stop_ack_lost','stop_tel_lost','late_estop'):
                run(case,'UNCONFIRMED')
    assert ESP.read_bytes()==TARGET.read_bytes()
    zeros=sum(row[4]==0 for row in rows)
    assert len(rows)==804 and zeros==204
    print('Verified',sum(counts.values()),dict(counts),'PWM=0/0 in mock HAL')
    print('Six full plans:',len(rows),'points,',len(rows)-zeros,'levels,',zeros,'zeros')
    if args.out:save(args.out, rows)


if __name__=='__main__':
    main()
