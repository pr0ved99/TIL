"""Run the saved PC traces through the offline scheduler and native host modules."""
import csv
import io
import json
import sys
from pathlib import Path

from bridge import Sample, Frame, Trial, mapped, track_targets, incompatible, SPACING_MM
from native import execute, receiver, ROOT, HERE

OLD=HERE.parent/'2026-12-14_sensor_link_30'
CASES=('first','phase28','phase16','phase04','phase30','phase22','arrival')
START=250
# These are invented identities for the isolated fixture. The mock issues a
# new ticket on demand. This program has no real session or transport.
PRELUDE=('110 ARM,boot_id=42,request_id=1,ticket=1\n'
         '150 CMD,boot_id=42,request_id=2,control_id=1,ticket=2,vx_mmps=0,w_mradps=0\n')


def encode(frames):
    lines=[]
    for i,f in enumerate(frames,3):
        assert f.kind in ('CMD','DISARM')
        line=f'{f.kind},boot_id=42,request_id={i}'
        if f.kind=='CMD':
            line+=f',control_id=1,ticket={i},vx_mmps={f.v},w_mradps={f.w}'
        assert len(line.encode('ascii'))<=128
        lines.append(f'{f.at+START} {line}\n')
    return PRELUDE+''.join(lines)


def run(target,inputs):
    text=execute(target,inputs)
    rows=list(csv.DictReader(io.StringIO(text)))
    assert rows[-1]['event']=='END'
    for r in rows:
        for k in r.keys()-{'event','state','reason'}:
            r[k]=int(r[k])
        assert mapped(r['vx_mmps'],r['w_mradps'])==(r['left_pwm'],r['right_pwm'])
        if r['state']=='DISARMED':
            assert not (r['left_pwm'] or r['right_pwm'])
    assert [r['event'] for r in rows[:2]]==['ARM','CMD']
    assert rows[1]['vx_mmps']==rows[1]['w_mradps']==0
    return rows,text


def read(name):
    return json.loads((OLD/name/'timeline.json').read_text())


def play(name,target,output):
    timeline=read(name)
    # ESP and STM timers count host elapsed time, not Gazebo /clock ticks.
    stream=[r for r in timeline if r['kind']=='final']
    base=stream[0]['mono_ns']
    def stamp(r):
        return (r['mono_ns']-base)//1_000_000
    cancel=name!='arrival'
    cutoff=next(r for r in timeline if r['kind']==('cancel' if cancel else 'result'))
    cut=stamp(cutoff)
    buckets={}
    for i,r in enumerate(stream):
        t=stamp(r)
        buckets.setdefault(t,[]).append(Sample(1,i+1,t,tuple(r['value'])))
    trial=Trial(1)
    for t in range(max(buckets)+1):
        trial.tick(t,buckets.get(t,()),cutoff['kind'] if t==cut else None)
    assert trial.closed==('cancel' if cancel else 'zero')
    sent=trial.frames[:-1]
    stop=trial.frames[-1]
    assert stop.kind=='DISARM' and stop.at==min(cut, next(stamp(r) for r in stream if not any(r['value'])))
    assert all(x.at<stop.at and x.kind=='CMD' and x.sample for x in sent)
    assert all(y.at-x.at>=80 and y.sample.number>x.sample.number for x,y in zip(sent,sent[1:]))
    source=[r for r in stream if stamp(r)<stop.at]
    for cmd in sent:
        assert cmd.sample.number==max(i+1 for i,r in enumerate(source) if stamp(r)<=cmd.at)
    rows,text=run(target,encode(trial.frames)+f'{START+stop.at+220} @REPLAY\n')
    received=rows[2:-3]
    assert len(sent)==len(received) and rows[-3]['event']=='DISARM'
    assert rows[-3]['ms']==START+stop.at and rows[-2]['event']=='REPLAY_REJECTED'
    assert rows[-1]['esp_phase']==0 and rows[-1]['state']=='DISARMED'
    path=output/name
    path.mkdir(exist_ok=True)
    (path/'native.csv').write_text(text)
    with (path/'conversion.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['elapsed_ms','source_index_1','age_ms','nav_v_m_s','nav_w_rad_s',
                         'vx_mmps','w_mradps','ideal_left_mm_s','ideal_right_mm_s',
                         'stm_left_permille','stm_right_permille'])
        for cmd,r in zip(sent,received):
            assert (r['ms'],r['vx_mmps'],r['w_mradps'])==(START+cmd.at,cmd.v,cmd.w)
            assert r['state']=='ARMED' and r['esp_phase']==3
            s=cmd.sample
            writer.writerow([cmd.at,s.number,cmd.at-s.stamp_ms,s.twist[0],s.twist[5],cmd.v,cmd.w,
                             *[round(x,5) for x in track_targets(cmd.v,cmd.w)],r['left_pwm'],r['right_pwm']])
    return dict(incoming=len(stream),moving=len(source),would_be_close=sum(
        stamp(y)-stamp(x)<50 for x,y in zip(source,source[1:])),sent=len(sent),
        max_age_ms=max(c.at-c.sample.stamp_ms for c in sent),last_motion_ms=sent[-1].at,
        terminal=trial.closed,stop_ms=stop.at,stop_gap_ms=stop.at-sent[-1].at,
        max_pwm=max(max(abs(r['left_pwm']),abs(r['right_pwm'])) for r in received),
        replay_rejected=True,stopped=True)


def faults(target,output):
    folder=output/'faults'
    folder.mkdir(exist_ok=True)
    start=encode([Frame(0,'CMD',100,0)])
    silence=Trial(1)
    silence.tick(0,[Sample(1,1,0,(.1,0,0,0,0,0))])
    for ms in range(1,201):
        silence.tick(ms)
    assert silence.closed=='expired' and silence.frames[-1].at==150
    cases={'nav_silence':(encode(silence.frames)+'620 @REPLAY\n','DISARM',150),
           'owner_closed':(start+'255 @CLOSE\n500 @REPLAY\n','OWNER_CLOSED',5),
           'pc_silent':(start+'449 @CHECK\n620 @REPLAY\n','ESP_TIMEOUT',200),
           'uart_lost':(start+'251 @UART_LOST\n549 @CHECK\n700 @CHECK\n','STM_TIMEOUT',300)}
    results={}
    for name,(inputs,event,delay) in cases.items():
        rows,text=run(target,inputs)
        (folder/(name+'.csv')).write_text(text)
        stopped=next(r for r in rows[3:] if r['state']=='DISARMED')
        assert stopped['ms']==START+delay and stopped['event']==event
        assert not any(y['left_pwm'] or y['right_pwm'] for y in rows[rows.index(stopped):])
        if name in ('pc_silent','uart_lost'):
            assert any(y['ms']==stopped['ms']-1 and y['right_pwm']==150 for y in rows)
        if name=='uart_lost':
            assert rows[3]['event']=='ESP_TEL_STALE' and rows[3]['ms']==START+200
            assert rows[4]['event']=='DISARM_LOST' and stopped['reason']=='CMD_TIMEOUT'
            assert rows[-1]['esp_phase']==5
        else:
            assert rows[-2]['event']=='REPLAY_REJECTED' and rows[-1]['esp_phase']==0
        results[name]=dict(ms_since_motion=delay,final_state=stopped['state'],event=event)
    return results


def vectors(target,output):
    pairs=[(100,0),(-100,0),(0,390),(0,-390),(100,250),(-100,250),(60,390),
           (0,500),(0,-500),(1,0),(0,1),(0,0)]
    # Bypass the PC policy only in this isolated diagnostic to expose a sign conflict.
    frames=[Frame(i*80,'CMD',v,w) for i,(v,w) in enumerate(pairs)]
    rows,text=run(target,encode(frames+[Frame(len(pairs)*80,'DISARM')])+ '1400 @CHECK\n')
    (output/'vectors.csv').write_text(text)
    assert [(r['vx_mmps'],r['w_mradps']) for r in rows[2:-3]]==pairs
    assert [p for p in pairs if incompatible(*p)]==[(60,390)]


def evaluate(output):
    sys.path.insert(0,str(ROOT/'05_ROS2_Integration/bench/encoder_odom'))
    from wheel_odom import WheelOdometry
    assert abs(WheelOdometry().spacing*1000-SPACING_MM)<1e-9
    output.mkdir(parents=True,exist_ok=True)
    with receiver() as target:
        data={n:play(n,target,output) for n in CASES}
        tests=faults(target,output)
        vectors(target,output)
    totals={k:sum(d[k] for d in data.values()) for k in ('incoming','moving','would_be_close','sent')}
    summary={'traces':data,'total':totals,'faults':tests}
    (output/'metrics.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(totals)
    print('maximum sample age (ms)',max(d['max_age_ms'] for d in data.values()))
    print('PASS: 7 saved streams, 4 interruption scenarios, 12 command pairs')


if __name__=='__main__':
    assert __debug__
    evaluate(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'results')
