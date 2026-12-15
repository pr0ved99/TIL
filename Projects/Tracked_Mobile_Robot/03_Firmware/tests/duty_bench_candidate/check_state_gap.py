"""Exercise the ESP32 bench page locally without a socket, robot, or wall clock."""
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import ESP, page, web


def check(c, html, gap):
    c.page(html)
    js = c.evaluate
    js("""$('target').value='0'; $('mode').value='RESTART'; $('lo').value=60; $('hi').value=75;
        $('form').dispatchEvent(new Event('input'));
        window.ready={kind:'pv_state',target:0,boot:33,session:1,owner:0,sel:0,phase:'READY',
          proposed:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20};
        sim.at=50; sim.receive(ready); $('arm').click(); sim.at=105""")
    c.key("KeyW")
    js("""sim.at=110;sim.receive({kind:'pv_ack',boot:33,session:1,q:1,accepted:true});
        window.run={...ready,phase:'RUNNING',owner:1,sel:1,ticket:21};
        sim.at=125;sim.receive(run)""")
    # No onclose event. Delay only the next state update, then deliver a burst.
    js(f"sim.at=125+{gap};sim.tick()")
    before = js("$('phase').textContent")
    js("""sim.receive({...run,ticket:22});
          sim.at+=20;sim.tick()""")
    ops, after, detail = js("[sim.out.map(x=>x.split(',')[1]),$('phase').textContent,$('hint').textContent]")
    print(gap, ops, before, after, detail)
    assert ops == ['SELECT', 'HOLD' if gap < 150 else 'RELEASE']
    if gap >= 350:
        assert before == after == f'상태 수신 지연 {gap} ms' and js("$('again').hidden && $('arm').disabled")
    c.key("KeyW", False)


if __name__ == '__main__':
    html = page(ESP.read_text())
    with TemporaryDirectory() as d, web.Chrome(Path(d)) as chrome:
        for gap in (149, 150, 349, 350, 500):
            check(chrome, html, gap)
