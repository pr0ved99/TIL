"""DV1, PC only. Use both UART tasks and artificial CCR/encoder/ADC data."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'05_ROS2_Integration'/'bench'/'nav2_first_goal'))
from ros2_drive import Drive
from ros2_turn import Motion, turn_plan
from test_track183 import boards, bridge, driver, gate, old, profile
from test_pi_panel import wire


def exercise(pair, who=1, command=lambda t: (500,-497), release=1650,
             fault='', seconds=0, start=320, ticket=1, ros_adapter=False, period=100,
             queued_wait=False, motion=Motion.RIGHT, expire_at=1150):
    stm,esp = pair
    q = 1
    if who == 2:
        esp(start+549,'^')
    plan = wire(dirs=motion.directions, seconds=seconds,cap=(180,180))
    if who==2 and ticket==1:
        ticket=old.snapshot(esp,start+549,2)['k44']
    if ros_adapter:
        adapter=Drive(plan)
        ready=old.snapshot(esp,start+549,who)
        assert ready['k44'] and ready['dv1']
        msg=adapter.update(ready,(1000000,(0.,)*6),1000000)
        if queued_wait:
            # Second carpet attempt: an idle view reached the PC 9 ms after RUN
            # but before its acknowledgement.
            idle = dict(ready, k44=0, wait44=True)
            assert adapter.update(idle, None, 10_000_000) is None
            assert (adapter.q, adapter.last_ack, adapter.identity) == (1, 0, None)
    else:
        msg=f"BV,DV1_RUN,b=99,s={who},q=1,k={ticket},v={plan}"
    pending,back,trace,requests,states,replies = [],[],[],[],[],[]
    for t in range(start, start+max(4500, seconds*1000+2000), 5):
        now = t+550
        outgoing=[]
        if t == start:
            outgoing += esp(now,msg)
        if t%50 == 0:
            x=old.snapshot(esp,now,who)
            states.append(x)
            assert x.get('dv1'), (t,x,stm.status)
            if x['phase'] in ('LINK_OK','LINK_ABORTED','LINK_UNCONFIRMED'):
                if x['phase']!='LINK_UNCONFIRMED':
                    assert x['state']=='STOPPED' and x['reason']!='NONE'
                    assert x['still'][1]-x['still'][0]==100
                    assert stm.status[2:4]==['0','0']
                if ros_adapter:
                    assert adapter.update(x,None,t*10**6) is None and adapter.finished
                return trace,requests,states,replies,t
            if x['phase']=='LINK' and x['k44'] and (t-50)%period==0:
                # q=1 is RUN. Leave exactly three SETs on the simulated UART.
                if not ((fault=='expire' and t>=expire_at) or
                        (fault=='prestart_expire' and q>=4)):
                    q+=1
                    if t>=release:
                        msg=f'BV,RELEASE,b=99,s={who},q={q},sel=1'
                    else:
                        l,r=command(t)
                        msg=(f"BV,DV1_SET,b=99,s={who},q={q},k={x['k44']},sel=1,l={l},r={r}")
                        if who==2:
                            msg+=',age=0'
                    if ros_adapter:
                        assert adapter.q==q-1
                        adapter.update(dict(kind='pv_ack',boot=99,session=who,q=q-1,accepted=True),None,0)
                        msg=adapter.release() if t>=release else adapter.update(
                            x,(t*10**6,motion.twist),t*10**6)
                        assert msg
                    outgoing+=esp(now,msg)
        for line in back:
            if line.startswith('FEEDBACK,'):
                replies.append(line)
                if fault=='drop' and t>=1150:
                    continue
                if fault=='drop_stopped' and ',STOPPED,' in line:
                    continue
            outgoing+=esp(now,line)
        outgoing+=esp(now)
        assert 'WS 0' not in outgoing,(t,outgoing,x,stm.status)
        l,r=map(int,stm.status[2:4])
        # The GND179 simulator subtracts the right step from its counter.
        step=((l>0)-(l<0),2*((r<0)-(r>0)))
        if fault=='wrong_direction' and t>=1150:
            step=(abs(step[0]),abs(step[1]))
        back=stm(t, ('#' if t%100==0 else '.')+'%d,%d'%step)
        if t==1120 and len(fault)==1:
            back+=stm(t+1,fault)
        for line in pending:
            back+=stm(t,'$' if line==old.STOP else line)
        pending=[m for m in outgoing if m!='\x18' and not m.startswith('WS ')]
        requests.extend(pending)
        trace.append((t,*map(int,stm.status[2:4])))
    pytest.fail(str((states[-1],stm.status,requests[-2:],replies[-2:])))


@pytest.mark.parametrize("seconds", [2, 5])
def test_ros_turn_with_wait_before_run_ack(boards, seconds):
    assert turn_plan(seconds) == wire(seconds=seconds, cap=(180, 180))
    trace, requests, states, replies, _ = exercise(
        boards, who=2, ros_adapter=True, queued_wait=True, period=50,
        release=7000, seconds=seconds, command=lambda _: (500, -500))
    assert sum(r.startswith('BEGIN,DV1,R,') for r in requests) == 1
    assert any(r.startswith('SET,DV1,R,') and ',+0500,-0500,' in r for r in requests)
    assert any(',APPLIED,NONE,' in r for r in replies)
    motion = [t for t, l, r in trace if l or r]
    assert motion and motion == list(range(motion[0], motion[0] + seconds * 1000, 5))
    assert all(0 < l <= 180 and -180 <= r < 0 for _, l, r in trace if l or r)
    assert (states[-1]['phase'], states[-1]['reason']) == ('LINK_OK', 'TIME_LIMIT')


def test_ros_five_second_turn_released_early(boards):
    trace, requests, states, replies, _ = exercise(
        boards, who=2, ros_adapter=True, period=50, release=3400,
        seconds=5, command=lambda _: (500, -500))
    assert [t for t, l, r in trace if l or r] == list(range(900, 3405, 5))
    end, = [s for s in requests if s.startswith('END,DV1,')]
    assert ',RELEASE,' in end
    assert not any(s.startswith(('BEGIN,', 'SET,')) for s in requests[requests.index(end)+1:])
    for state, line in zip(('OUTPUT_OFF', 'STOPPED'), replies[-2:], strict=True):
        assert line.split(',')[6] == end.split(',')[6]
        assert f',{state},RELEASE,' in line
    assert (states[-1]['phase'], states[-1]['reason']) == ('LINK_OK', 'RELEASE')


def test_dv1_same_pi(boards,driver,bridge,profile):
    browser=exercise(boards,command=lambda t:(500,-500))
    with old.process(driver) as stm, old.process(bridge) as esp:
        # Give the ROS socket its own live ticket from the same offer.
        esp(500);esp(600)
        esp(610,stm(50,'DISARM,seq=70')[0])
        esp(630,stm(70,'PING,seq=71')[0])
        for t in (100,200,300):
            for line in stm(t,'#'):
                for echo in esp(t+550,line):
                    stm(t+10,echo)
        ticket=old.snapshot(esp,860,2)['k44']
        ros=exercise((stm,esp),2,ticket=ticket,ros_adapter=True)
    assert browser[0]==ros[0]
    for (trace,req,states,replies,_),source in zip((browser,ros),'BR'):
        assert req[0].startswith('BEGIN,DV1,'+source+',')
        assert any(',+0500,-0500,' in s for s in req)
        assert any('APPLIED,NONE' in s for s in replies)
        assert any('OUTPUT_OFF,RELEASE' in s for s in replies)
        assert any(l>150 and r<-150 for _,l,r in trace)
        assert states[-1]['reason']=='RELEASE' and states[-1]['phase']=='LINK_OK'
        assert states[-1]['accepted']>=states[-1]['applied']>0


@pytest.mark.parametrize('fault',['expire','drop','!','v','x','u','p','e'])
def test_dv1_loss(boards,fault):
    trace,req,states,replies,_=exercise(boards,fault=fault)
    assert any(l and r for t,l,r in trace)
    assert boards[0].status[2:4]==['0','0']
    assert states[-1]['reason']!='RELEASE'
    if fault=='expire':
        assert max(t for t,l,r in trace if l or r) < 1250
        assert any('TARGET_EXPIRED' in r for r in replies)


@pytest.mark.parametrize('period',[100,50])
def test_dv1_prestart_expiry(boards,period):
    """Carpet trial 4155587498. Reproduce the missing update, not its network cause."""
    trace,req,states,replies,_=exercise(
        boards,command=lambda t:(500,-500),seconds=2,fault='prestart_expire',period=period)
    assert wire(seconds=2,cap=(180,180))=='WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774'
    assert sum(line.startswith('SET,DV1,') for line in req)==3
    assert trace and all(l==r==0 for _,l,r in trace)
    assert any(',OUTPUT_OFF,TARGET_EXPIRED,' in line for line in replies)
    last=states[-1]
    assert (last['accepted'],last['applied'])==(3,0)
    assert any(',STOPPED,TARGET_EXPIRED,' in line for line in replies)
    assert (last['phase'],last['reason'])==('LINK_ABORTED','TARGET_EXPIRED')


@pytest.mark.parametrize('period',[100,50])
def test_dv1_continuous_targets_before_start(boards,period):
    trace,requests,states,replies,_=exercise(
        boards,command=lambda t:(500,-500),seconds=2,release=3250,period=period)
    active=[(t,l,r) for t,l,r in trace if l or r]
    assert active[0][1:]==(150,-150) and active[-1][0]-active[0][0]==1995
    assert states[-1]['applied']>=2400//period
    assert any(',STOPPED,TIME_LIMIT,' in r for r in replies)
    if period==50:
        # The SET sent at exactly the shutdown tick is never acknowledged.
        sent=sum(r.startswith('SET,DV1,') for r in requests)
        assert states[-1]['accepted']==sent-1
        assert states[-1]['applied']<=states[-1]['accepted']
    assert (states[-1]['phase'],states[-1]['reason'])==('LINK_OK','TIME_LIMIT')


def test_dv1_crossed_set_does_not_replace_stop_proof(boards):
    trace,_,states,replies,_=exercise(
        boards,command=lambda t:(500,-500),seconds=2,release=3250,
        period=50,fault='drop_stopped')
    assert any(l and r for _,l,r in trace) and trace[-1][1:]==(0,0)
    assert any(',STOPPED,TIME_LIMIT,' in r for r in replies)
    assert states[-1]['state']=='OUTPUT_OFF'
    assert (states[-1]['phase'],states[-1]['reason'])==('LINK_UNCONFIRMED','stop_timeout')


def test_dv1_pause(boards):
    trace,req,states,replies,_=exercise(boards,command=lambda t:
        (0,0) if 1150<=t<1550 else (500,-497),release=2650)
    assert all(not l and not r for t,l,r in trace if 1160<=t<=1550)
    assert any(l and r for t,l,r in trace if t>2150)
    assert any('STOPPED,NONE' in r for r in replies)
    assert states[-1]['reason']=='RELEASE'


def test_dv1_one_zero(boards):
    trace,_,states,_,_=exercise(boards,command=lambda t:(500 if t<1150 else 0,-497))
    assert any(l and r for t,l,r in trace if t<1150)
    assert all(not l and r for t,l,r in trace if 1160<=t<=1600)
    assert states[-1]['reason']=='RELEASE'


def test_dv1_limit(boards):
    trace,_,states,_,_=exercise(boards,seconds=1,release=3000)
    on=[t for t,l,r in trace if l or r]
    assert on[-1]-on[0]==995
    assert states[-1]['reason']=='TIME_LIMIT'


def test_dv1_wireless(boards,tmp_path):
    from wifi183 import History, drive_event
    import json
    *_,end=exercise(boards)
    history=History(tmp_path)
    for _ in range(12):
        rows=boards[1](end+550,'@'+history.url.split('?')[1])
        if not history.accept('\n'.join(rows)+'\n','mock'):
            break
    assert not history.errors and not history.missing, history.problem
    path,=tmp_path.glob('trial-*.json')
    log=json.loads(path.read_text())
    assert log['dv1_begin']['owner']=='browser'
    inputs=[e for e in log['events'] if e.get('dv1')=='WS_SET']
    sent=[e for e in log['events'] if e.get('dv1')=='SET']
    assert len(inputs)==len(sent)>0
    for seq,(rx,tx) in enumerate(zip(inputs,sent),1):
        assert rx['decision']=='accepted' and rx['q']==seq+1
        assert rx['target_seq']==tx['target_seq']==seq
        assert rx['ws_rx_ms']<=rx['esp_rx_ms']<=tx['esp_rx_ms']
        assert rx['ws_session']==rx['control']==1 and 'ticket' not in rx
    assert log['dv1_set']['targets']==[500,-497]
    assert log['dv1_feedback']['state']=='STOPPED'
    assert log['dv1_feedback']['end_reason']=='RELEASE'
    damaged=['72',*log['dv1_set']['wire'].split(',')]
    damaged[-1]='BAD'
    with pytest.raises(ValueError):
        drive_event(damaged,99)


@pytest.mark.parametrize("change,now,decision",[
    ("",901,"accepted"), ("q=3",901,"sequence"), ("b=42",901,"session"),
    ("sel=42",901,"owner"), ("r=1",901,"direction"), ("r=-1,age=0",901,"age_field"),
    ("l=00",901,"format"), ("",1050,"ticket"), ("",1070,"source_timeout")])
def test_dv1_web_observation(boards, change, now, decision):
    """Use the real pv_receive handler. The read-only log cannot authorize a target."""
    import json
    from wifi183 import History
    stm,esp=boards
    _,begin=esp(870,f'BV,DV1_RUN,b=99,s=1,q=1,k=1,v={wire()}')
    for line in stm(325,begin):
        esp(880,line)
    view=old.snapshot(esp,900)
    fields=dict(b=99,s=1,q=2,k=view['k44'],sel=1,l=500,r=-500)
    if change:
        name,value=change.split('=',1)
        fields[name]=value
    request='BV,DV1_SET,'+','.join(f'{key}={v}' for key,v in fields.items())
    ack,=esp(now,'~'+request)
    ok=decision=='accepted'
    assert json.loads(ack)['accepted'] is ok
    h=History()
    while True:
        rows=esp(now,'@'+h.url.split('?')[1])
        if not h.accept('\n'.join(rows)+'\n','mock'):
            break
    assert not h.errors and not h.missing
    trial,=h.trials.values()
    event=trial['dv1_ws_set']
    assert event['decision']==decision and event['ws_rx_ms']==now
    assert event['target_seq']==int(ok) and event['decision_ms']==0
    assert event['q']==(0 if decision=='format' else int(fields['q']))
    outgoing=esp(now)
    assert any(x.startswith('SET,DV1,') for x in outgoing) is ok
    assert stm.status[2:4]==['0','0']


def test_dv1_handoff(boards):
    stm,esp=boards
    _,_,states,_,end=exercise(boards)
    assert states[-1]['phase']=='LINK_OK'
    # Consume the USB summary, then obtain a fresh S41 and WS ticket for ROS.
    assert stm(end+1,'?')[0].startswith("TRK183,")
    for t in range(end+5,end+900,5):
        for row in stm(t,'#' if t%100==0 else '.'):
            for reply in esp(t+550,row):
                if reply.startswith('E41,'):
                    stm(t+1,reply)
        if t%50==0:
            x=old.snapshot(esp,t+550,2)
            if x.get('k44'):
                break
    else:
        pytest.fail(str(x))
    trace,requests,states,_,_=exercise(boards,2,release=t+1500,start=t+5,ticket=x['k44'])
    assert states[-1]['phase']=='LINK_OK' and states[-1]['control']==2
    assert any(l and r for _,l,r in trace)
    assert requests[0].startswith("BEGIN,DV1,R,")


@pytest.mark.parametrize("suffix",["l=8001,r=0","l=-0,r=1","l=0,r=-9000","l=1,r=-1,age=200",
                                    "l=1,r=-1,age=1,age=1","l=0,r=+20","l=0,r=1","l=00,r=0"])
def test_dv1_bad_inputs(boards,suffix):
    stm,esp=boards
    _,first=esp(870,f'BV,DV1_RUN,b=99,s=1,q=1,k=1,v={wire()}')
    for line in stm(325,first):
        esp(880,line)
    x=old.snapshot(esp,900)
    assert x['k44']
    assert esp(901,f"BV,DV1_SET,b=99,s=1,q=2,k={x['k44']},sel=1,{suffix}")==['WS 0']
    assert stm.status[2:4]==['0','0']


def test_dv1_exclusion_and_bad_crc(boards):
    stm,esp=boards
    other=old.snapshot(esp,864,2)
    _,first=esp(870,f'BV,DV1_RUN,b=99,s=1,q=1,k=1,v={wire()}')
    assert esp(871,f"BV,DV1_RUN,b=99,s=2,q=1,k={other['k44']},v={wire()}")==['WS 0']
    ack,=stm(325,first)
    assert ack.startswith("FEEDBACK,")
    esp(880,ack[:-4]+"XXXX")
    assert old.snapshot(esp,885)['k44']==0
    esp(890,ack)
    x=old.snapshot(esp,895)
    assert x['k44']
    assert esp(896,f"BV,DV1_SET,b=99,s=2,q=1,k={x['k44']},sel=1,l=500,r=-497")==['WS 0']
    assert stm.status[2:4]==['0','0']


def test_dv1_reverse_requires_still(boards):
    trace,_,states,_,_=exercise(boards,who=2,release=2550,
        command=lambda t:(500,-497) if t<1150 else (-450,460))
    assert any(l>0 and r<0 for t,l,r in trace if t<1150)
    assert all(not l and not r for t,l,r in trace if 1160<=t<1650)
    assert any(l<0 and r>0 for t,l,r in trace if t>1650)
    assert states[-1]['phase']=='LINK_OK' and states[-1]['reason']=='RELEASE'


def test_dv1_reverse_bad_encoder_direction(boards):
    _,_,states,_,_=exercise(boards,who=2,release=2550,fault='wrong_direction',
        command=lambda t:(500,-497) if t<1150 else (-450,460))
    assert states[-1]['phase']=='LINK_ABORTED' and states[-1]['reason']=='FAULT'
    assert 'reason=feedback,' in boards[0](3200,'?')[0]


@pytest.mark.parametrize("suffix", ["l=1,r=1","l=501,r=0,age=0","l=0,r=-501,age=1"])
def test_dv1_ros_contract(boards,suffix):
    stm,esp=boards
    esp(864,'^')
    ticket=old.snapshot(esp,865,2)['k44']
    _,first=esp(870,f'BV,DV1_RUN,b=99,s=2,q=1,k={ticket},v={wire()}')
    for line in stm(325,first):
        esp(880,line)
    x=old.snapshot(esp,900,2)
    assert x['k44']
    assert esp(901,f"BV,DV1_SET,b=99,s=2,q=2,k={x['k44']},sel=1,{suffix}")==['WS 0']
    assert stm.status[2:4]==['0','0']


def test_dv1_stamped_source():
    geometry=pytest.importorskip('geometry_msgs.msg')
    from ros2_drive import stamped
    msg=geometry.TwistStamped()
    msg.header.stamp.sec=1
    adapter=Drive(wire())
    ready=dict(kind='pv_state',boot=99,session=2,stm=11,owner=0,phase='WAIT',
               left=0,right=0,lc=0,rc=0,k44=3,drive=True,dv1=True,fresh=True)
    assert adapter.update(ready,None,10**9) is None
    assert adapter.update(ready,stamped(msg),10**9).startswith('BV,DV1_RUN,')
    ack=dict(kind='pv_ack',boot=99,session=2,accepted=True,q=1)
    adapter.update(ack,None,0)
    x=dict(ready,phase='LINK',owner=2,source='ros2',sel=1,control=1)
    msg.header.stamp.nanosec=10_000_000
    msg.twist.angular.z=-.39
    assert adapter.update(x,stamped(msg),1_023_000_000).endswith('l=500,r=-500,age=13')
    adapter.update(dict(ack,q=2),None,0)
    assert adapter.update(x,None,1_040_000_000) is None
    assert adapter.update(x,stamped(msg),1_060_000_000).startswith('BV,RELEASE,')
    assert adapter.release() is None

@pytest.mark.parametrize("motion", list(Motion))
@pytest.mark.parametrize("release,reason", [(1650, "RELEASE"), (5000, "TIME_LIMIT")])
def test_manual_direction_on_both_boards(boards, motion, release, reason):
    # Independent wire encoder and simulated registers of both firmware images.
    assert turn_plan(2, motion) == wire(dirs=motion.directions, seconds=2, cap=(180, 180))
    trace, requests, states, replies, _ = exercise(
        boards, who=2, ros_adapter=True, motion=motion, period=50, seconds=2, release=release)
    left, right = motion.goals
    sets = [cmd for cmd in requests if cmd.startswith("SET,DV1,R,")]
    assert sets and all(f",{left:+05d},{right:+05d}," in cmd for cmd in sets)
    active = [(t, l, r) for t, l, r in trace if l or r]
    assert active and all(0 < l * left <= 180 * 500 and 0 < r * right <= 180 * 500
                          for _, l, r in active)
    assert [row[0] for row in active] == list(range(900, min(release + 5, 2900), 5))
    assert sum(f",STOPPED,{reason}," in row for row in replies) == 1
    assert (states[-1]["phase"], states[-1]["reason"]) == ("LINK_OK", reason)
    assert trace[-1][1:] == (0, 0)


@pytest.mark.parametrize("motion", list(Motion))
def test_dv1_ros_ground_passes_bench_distance(boards, motion):
    from monitor_c46 import track183
    trace, requests, states, _, end = exercise(
        boards, who=2, motion=motion, command=lambda _: motion.goals,
        period=50, seconds=12, release=7100)
    assert sum(cmd.startswith("BEGIN,DV1,R,") for cmd in requests) == 1
    assert any(t >= 7000 and l and r for t, l, r in trace)
    assert (states[-1]["phase"], states[-1]["reason"]) == ("LINK_OK", "RELEASE")
    line, = boards[0](end + 1, "?")
    parsed = track183((line + "\r\n").encode())
    left, right = motion.goals
    assert ",src=R," in line and parsed["gd_last_l_count"] * left > 0
    assert parsed["gd_last_r_count"] * right > 0 and abs(parsed["gd_last_r_count"]) > 2100


def test_dv1_browser_still_trips_bench_distance(boards):
    trace, _, states, _, end = exercise(boards, who=1, period=50, seconds=12, release=7100)
    assert (states[-1]["phase"], states[-1]["reason"]) == ("LINK_ABORTED", "FAULT")
    assert all(not l and not r for _, l, r in trace[-10:])
    line, = boards[0](end + 1, "?")
    assert "reason=distance," in line and ",src=" not in line


@pytest.mark.parametrize("fault,reason", [("", "TIME_LIMIT"), ("expire", "TARGET_EXPIRED")])
def test_dv1_ros_still_stops_after_crossing_bench_distance(boards, fault, reason):
    trace, _, states, replies, end = exercise(
        boards, who=2, period=50, seconds=7, release=9000, fault=fault, expire_at=7100)
    assert any(t >= 7000 and l and r for t, l, r in trace)
    assert any(f",OUTPUT_OFF,{reason}," in line for line in replies)
    assert states[-1]["reason"] == reason and not any(trace[-1][1:])
    line, = boards[0](end + 1, "?")
    assert ",src=R," in line and abs(int(line.rsplit("dr=", 1)[1])) > 2100
