"""Replay the end of a 67..75 restart in isolated Chrome. No network or robot I/O."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from verify import ESP, page, web


def check(c, html, case):
    c.page(html)
    js = c.evaluate
    js("""$('target').value='0'; $('mode').value='RESTART'; $('lo').value=67; $('hi').value=75;
        $('form').dispatchEvent(new Event('input'));
        window.ready={kind:'pv_state',target:0,boot:33,session:1,owner:0,sel:0,phase:'READY',
          proposed:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20};
        window.ack={kind:'pv_ack',boot:33,session:1,q:1,accepted:true};
        sim.at=50; sim.receive(ready); $('arm').click(); sim.at=60""")
    c.key("KeyW")
    js("""sim.at=70;sim.receive(ack);
        window.row={...ready,phase:'RUNNING',owner:1,sel:1,ticket:0};
        // Compress time between valid transitions. No hold tickets until STOPPING.
        for(let i=1;i<=18;i++) {
          sim.at+=30;
          let value=i%2?67+Math.floor(i/2):0;
          sim.receive({...row,index:i,level:value,left:value,right:value});
        }
        sim.at+=30;
        window.finish={...row,phase:'PASS',proposed:67,index:18};
        window.late={...ack,q:2,accepted:false,finished_sel:1};
        """)
    if case in ('release','release_accepted'):
        c.key('KeyW', False)
    else:
        js("sim.receive({...row,phase:'STOPPING',index:18,ticket:21})")
    assert js("$('counter').textContent") == '18 / 18'
    js('sim.at+=10')
    if case == 'hold_then_release':
        c.key('KeyW', False)
    if case in ('before_ack','missing','before_reject','boundary_ok','boundary_expired'):
        js('sim.receive(finish)')
    if case == 'missing':
        js('sim.at+=400;sim.tick()')
    elif case in ('boundary_ok','boundary_expired'):
        delay = 149 if case == 'boundary_ok' else 150
        js(f"sim.at+={delay-10};sim.receive({{...ack,q:2}})")
    elif case == 'hold_then_release':
        js('sim.receive(late);sim.receive({...ack,q:3})')
    elif case in ('before_ack','normal','release_accepted'):
        js('sim.receive({...ack,q:2})')
    elif case == 'reject':
        js('sim.receive({...ack,q:2,accepted:false})')
    elif case == 'wrong_ack':
        js('sim.receive({...late,q:3})')
    elif case == 'wrong_sel':
        js('sim.receive({...late,finished_sel:2})')
    else:
        js('sim.receive(late)')
    invalid = {'wrong_value':'proposed:68','wrong_owner':'owner:2','wrong_count':'index:17',
               'wrong_boot':'boot:44','wrong_session':'session:2',
               'ticket':'ticket:24','sides':'sides:2','wrong_state_sel':'sel:2','bad_status':'fresh:false','nonzero':'left:67,right:67',
               'coast':'rc:10','wrong_direction':'proposed:-67','fault':'reason:"fault"',
               'unconfirmed':'phase:"UNCONFIRMED"','aborted':'phase:"ABORTED",proposed:0'}
    js("sim.at+=10;sim.receive({...finish," + invalid.get(case, '') + "})")
    title, hint, ops = js("[$('phase').textContent,$('hint').textContent,sim.out.map(s=>s.split(',')[1])]")
    print(case, title, hint, ops)
    if '--baseline' not in sys.argv:
        ok = case in ('before_ack','normal','late','before_reject','release','boundary_ok')
        if ok:
            assert '완료' in title and '정지 확인' in title
            assert ops == ['SELECT', 'RELEASE' if case=='release' else 'HOLD']
        else:
            assert title in ('결과 미확인','정지 미확인','중단 · 정지 확인','연결 종료') and js("$('arm').disabled")
        assert ops.count('SELECT') == 1 and ops.count('HOLD') <= 1
    c.key("KeyW", False)


if __name__ == '__main__':
    html = page(ESP.read_text())
    with TemporaryDirectory() as d, web.Chrome(Path(d)) as c:
        for case in ('normal','before_ack','late','before_reject','release','missing','reject',
                     'wrong_ack','wrong_sel','wrong_value','wrong_owner','wrong_count','wrong_boot',
                     'bad_status','nonzero','coast','wrong_direction','fault','unconfirmed','aborted',
                     'release_accepted','hold_then_release','boundary_ok','boundary_expired',
                     'wrong_session','ticket','sides','wrong_state_sel'):
            check(c, html, case)
