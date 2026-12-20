"""Compile both protocol implementations against the isolated 115200 baud fixture."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'ground_pi_133'))
import check133 as base

original = base.instrument


def instrument(w):
    original(w)
    path = w/'stm.c'
    code = path.read_text()
    i = code.index('        if (old) {\n            unsigned age = step-first_on;')
    j = code.index('        if (huart1.busy && step==done)',i)
    code = code[:i]+'''        (void)start3; (void)start5;
        if (old) {
            unsigned speed=CASE("fast")?1000U:CASE("far")?500U:CASE("slow")?300U:400U;
            int delta=(int)(step*speed/1000U-(step-1)*speed/1000U)*(old>0?1:-1);
            if (CASE("stuck") || (CASE("stall") && step>3000U)) delta=0;
            if (CASE("reverse")) delta=-delta;
            if (track!=2) htim3.counter=(htim3.counter-(uint32_t)delta)&65535U;
            if (track!=1 && !CASE("skew")) htim5.counter+=(uint32_t)delta;
            if (CASE("idle") && step==2500U) ++htim5.counter;
        }
        if (CASE("rest_move") && step==13400U) ++htim5.counter;
''' + code[j:]
    i = code.index('        assert(motor_timer==&htim4 && level>=')
    j = code.index('        assert(compare[0]',i)
    code = code[:i]+'''        assert(motor_timer==&htim4 && abs(left)<=120 && abs(right)<=120);
        if (track==2) assert(!left);
        else if (track==1) assert(!right);
        else assert((!left && !right) || left*right>0);
''' + code[j:]
    path.write_text(code.replace('assert(!first_on); first_on=step;', 'if (!first_on) first_on=step;'))
    path=w/'lanes69.inc'
    path.write_text(path.read_text().replace('    ++app_tx;', r"""
        if (CASE("bad_keep") && strstr(body,"DUTY_KEEP,") && step>2400) body[5]='1';
        if (CASE("wrong_start") && strstr(body,"DUTY_LEFT,")) mutate(body,"hi=90,","hi=91,");
        if (CASE("bare_start") && strstr(body,"DUTY_LEFT,")) memmove(body,body+15,strlen(body+15)+1);
        ++app_tx;""").replace('if (strstr(body,"DUTY_START,")) {',
        'if (strstr(body,"DUTY_START,") || strstr(body,"DUTY_LEFT,") || strstr(body,"DUTY_RIGHT,")) {'))


def build(w):
    with patch.object(base, 'instrument', instrument):
        return base.build(w)


def tag(spec):
    return spec+str(sum((i+1)*ord(c) for i,c in enumerate(spec))%97).zfill(2)


def trial(w, spec, name='normal', phase='PASS', reason=None, browser=None):
    side='BLR'.index(spec[3])
    run, rest, cycles=int(spec[8:10]), int(spec[10]), int(spec[11])
    total=2*(run+rest)*cycles if rest else run
    args=[w/'pair',name,1,1,90,90,1,860,64,phase,total*1000 if phase=='PASS' else 15000,side]
    outputs, states, events, lines=[], [], [], []
    sent=0
    rejected=False
    last=0
    with subprocess.Popen(list(map(str,args)),cwd=w,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT,text=True) as proc:
        for line in proc.stdout:
            kind,_,body=line.strip().partition(' ')
            if kind=='ACK':
                events.append(json.loads(body))
                rejected |= events[-1].get('accepted') is False
            elif kind=='OUTPUT':
                outputs.append(tuple(map(int,body.split())))
            elif kind!='STATE':
                lines.append(line)
            else:
                t,state=body.split(' ',1)
                t,x=int(t),json.loads(state)
                if x['sel']:
                    states.append((t,x))
                frames=[]
                if browser:
                    frames=browser(t,events+[x])
                elif t==860 or (t-last>=100 and sent and x['phase'] in ('RUNNING','STOPPING') and x['ticket']):
                    sent+=1
                    last=t
                    release=(name=='release' and x['index']==1) or (name=='release_rest' and x['index']==2)
                    op='RELEASE' if release else 'AIR' if sent==1 else 'HOLD'
                    fields='' if release else f",k={x['ticket']}"
                    code = tag(spec)
                    if name=='bad_check':
                        code=code[:-1]+str((int(code[-1])+1)%10)
                    fields+=',p='+code if sent==1 else ',sel=1'
                    frames=[f"BV,{op},b={x['boot']},s={x['session']},q={sent}"+fields]
                events.clear()
                proc.stdin.write(''.join(frame+'\n' for frame in frames)+'\n')
                proc.stdin.flush()
        assert proc.wait()==0, (spec,name,outputs[-4:], states[-1:],lines[-3:])
    if phase=='IDLE':
        assert not outputs and not states and rejected, (spec,outputs,states[-1:])
        print(name, spec, 'REJECTED',flush=True)
        return
    x=states[-1][1]
    assert x['phase']==phase and x['air']==tag(spec) and not any(x[k] for k in ('left','right','lc','rc')),x
    if reason:
        assert x['reason']==reason,x
    starts,stops=[],[]
    active=False
    for t,l,r in outputs:
        v=l or r
        if v:
            if not active:
                starts.append(t)
            sign=-1 if spec[4]=='R' or (rest and len(starts)%2==0) else 1
            for pm in (l,r):
                if pm:
                    assert 0<sign*pm<=100 if spec[2]=='P' else sign*pm==int(spec[5:8])
        elif active:
            stops.append(t)
        active=bool(v)
    assert len(starts)==len(stops)
    if name in ('wrong_start','bare_start'):
        assert not starts
    if phase=='PASS':
        ticks=[int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and 'DUTY_POINT,' in s]
        assert len(ticks)==len(starts)*2
        for j in range(1,len(ticks)):
            duration=(run if j%2 else rest)*1000
            assert duration<=(ticks[j]-ticks[j-1])%2**32<=duration+20
        if spec[2]=='P':
            if name=='far' and spec[5:8]=='500':
                assert all(abs(l or r) in (0,90) for _,l,r in outputs)
            else:
                assert any((l or r) and abs(l or r)!=90 for _,l,r in outputs)
            assert all(abs(l or r)==90 for t,l,r in outputs if t in starts)

        assert len(starts)==(cycles*2 if rest else 1)
        assert all(run*1000-4<=b-a<=run*1000+20 for a,b in zip(starts,stops))
        assert all(rest*1000-4<=a-b<=rest*1000+20 for a,b in zip(starts[1:],stops))
        assert x['index']==2*len(starts)
    else:
        assert len(starts)<=1
    print(name,spec,phase,x['reason'],starts,stops,flush=True)
    return states


if __name__=='__main__':
    with TemporaryDirectory() as temp:
        w=Path(temp)
        page=build(w)
        for spec in ['MXULF0903001','MXURR1206001','MXUBC0901052','MXPLC4001052','MXPBR4003001']:
            trial(w,spec)
        for name,why in [('stuck','no_start'), ('reverse','reverse'), ('stall','stopped'),
                         ('idle','idle_moved'), ('fast','ground_speed'), ('no_keep','ack_timeout'),
                         ('release','released'), ('release_rest','released')]:
            trial(w, 'MXULC0901052', name, 'ABORTED', why)
        trial(w,'MXUBF0903001','skew','ABORTED','ground_skew')
        trial(w,'MXUBC0901052','rest_move','ABORTED','not_still')
        trial(w,'MXPBF4000501','far','ABORTED','ground_distance')
        trial(w,'MXUBF0903001','estop_run','UNCONFIRMED')
        trial(w,'MXURC0500533','in_run_wrap')
        trial(w,'MXPBF3000501','slow')
        trial(w,'MXPRC5001052','far')
        trial(w,'MXPRC5001052','under_target')
        for spec in ['MXULF0493001','MXULF1213001','MXULF0906101','MXULF0903002',
                     'MXULC0901022','MXULC0901053','MXPLR4013001','MXULF0900401']:
            trial(w,spec,'invalid','IDLE')
        trial(w,'MXULF0903001','bad_check','IDLE')
        for bad in ('wrong_start','bad_keep','bare_start'):
            trial(w,'MXULF0903001',bad,'ABORTED','stm_rejected')
