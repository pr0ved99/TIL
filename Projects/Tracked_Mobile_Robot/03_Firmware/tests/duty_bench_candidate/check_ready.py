"""Inject an in-flight idle snapshot into the local, network-free Chrome fixture."""
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import ESP, page, web


def check(c, html, name):
    c.page(html)
    js = c.evaluate
    js("""$('target').value='0'; $('lo').value=90; $('hi').value=92; $('form').dispatchEvent(new Event('input'));
        window.ready={kind:'pv_state',target:0,boot:33,session:1,owner:0,sel:0,phase:'READY',
          proposed:0,index:0,level:0,sides:0,reason:'',fresh:true,left:0,right:0,lc:0,rc:0,ticket:20};
        window.ack={kind:'pv_ack',boot:33,session:1,q:1,accepted:true};
        sim.at=50; sim.receive(ready); $('arm').click(); sim.at=105""")
    c.key("KeyW")
    if name == "keyup":
        c.key("KeyW", False)
    if name == "after_ack":
        js("sim.receive(ack)")
    with_change = {"wrong_owner": "owner:2", "nonzero": "left:1,right:1", "stale": "fresh:false",
                   "old_ticket": "ticket:19", "motion": "lc:1", "wrong_session": "session:2"}
    if name != "normal":
        js("sim.at=109;sim.receive({...ready,ticket:21," + with_change.get(name, "") + "})")
    if name == "timeout":
        js("sim.at=200;sim.tick()")
    if name in ("normal", "in_flight"):
        assert js("sim.out.length") == 1
        js("""sim.at=120;sim.receive(ack);
            sim.at=165;sim.receive({...ready,phase:'RUNNING',owner:1,sel:1,ticket:22});
            sim.at=225;sim.receive({...ready,phase:'RUNNING',owner:1,sel:1,ticket:23});""")
    ops, phase = js("[sim.out.map(x=>x.split(',')[1]),$('phase').textContent]")
    c.key("KeyW", False)
    expected = ["SELECT", "HOLD"] if name in ("normal", "in_flight") else ["SELECT", "RELEASE"]
    if name == "wrong_session":
        expected = ["SELECT"]
        assert phase == '연결 종료'
    print(name, ops, phase)
    assert ops == expected


if __name__ == "__main__":
    html = page(ESP.read_text())
    with TemporaryDirectory() as d, web.Chrome(Path(d)) as c:
        for case in ("normal", "in_flight", "after_ack", "keyup", "timeout", "wrong_owner",
                     "nonzero", "stale", "old_ticket", "motion", "wrong_session"):
            check(c, html, case)
