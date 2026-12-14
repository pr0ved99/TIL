"""Exercise the saved page and both native PC fixtures. No firmware build, sockets or hardware."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

tests = Path("03_Firmware/tests").resolve()
sys.path.insert(0, str(tests))
import test_wasd_sensor_link as fixture
from test_wasd_sensor_link import ESP, build

# Extend the PC clock and its USB log buffer only. All timeouts stay intact.
def long_fixture():
    fixture_c = fixture.once(original(), "step < 4500U", "step < 87000U")
    return fixture.once(fixture_c, "usb[16384]", "usb[524288]")


src = (tests / "wasd_sensor_browser.js").read_text()
src = src.replace("'./test_wifi_control_main_page.js'", json.dumps(str(tests / "test_wifi_control_main_page.js")))
src = src.replace("if (!muted) actions.push(...out);", """
        if (!muted) actions.push(...out.filter(line=>event!=='drop_request'||!line.startsWith('DISARM,')));""")
src = src.replace("messages.push(m);", """
                if (event==='drop_result' && m.cmd==='DISARM' && m.kind==='command_result') continue;
                messages.push(m);""")
i = src.index("        const keyAt = now;")
j = src.index("    } finally {", i)
src = src[:i]+"""
        if(event!=='zero_space'){
            key('KeyW');
            await until(()=>moving(last()),240,'move'); await advance(200);
            key('KeyW',true);
            await until(()=>!moving(last()),240,'stop');
        }
        await advance(300+delay);
        assert.equal(last().state,'ARMED');
        assert.ok(!moving(last())&&!last().v&&!last().w);
        const at=now, n=ws.sent.length, prior=messages.length;
        const pending=ws.sent.filter(x=>x.startsWith('CMD,')).length >
            messages.filter(x=>x.kind==='command_result'&&x.cmd==='CMD').length;
        switch(event) {
            case 'long_hold':
                await advance(83200);
                assert.equal(last().state,'ARMED');
                assert.ok(observations.filter(o=>o.t>=at).every(o=>!moving(o)&&o.state==='ARMED'&&!o.v&&!o.w));
                assert.ok(!ws.sent.slice(n).some(line=>line.startsWith('DISARM,')));
                key('Space'); key('Space',true);
                break;
            case 'cut':
                key('Space'); key('Space',true);
                await tick('!cut');
                break;
            case 'release': break;
            case 'up_only': key('Space',true); break;
            case 'untrusted': h.listeners.keydown({code:'Space',isTrusted:false}); break;
            case 'blur': h.listeners.blur(); break;
            case 'escape': key('Escape'); break;
            case 'repeat': key('Space'); key('Space',false,true); key('Space',true); break;
            case 'delayed':
                delayed=true; await advance(60); key('Space'); delayed=false;
                for(const m of backlog)ws.receive(m);
                break;
            default: key('Space'); key('Space',true);
        }
        await advance(1100);
        const sent=ws.sent.slice(n);
        const off=observations.find(o=>o.t>=at&&o.state==='DISARMED');
        const stops=sent.filter(x=>x.startsWith('DISARM,')).length;
        const renewals=sent.filter(x=>x.startsWith('CMD,')).length;
        const confirmed=messages.slice(prior).some(m=>m.cmd==='DISARM'&&m.status==='OK');
        assert.ok(observations.filter(o=>o.t>=at).every(o=>!moving(o)&&!o.v&&!o.w));
        if(['release','up_only','untrusted'].includes(event)){
            assert.equal(stops,0); assert.ok(renewals>=9 && !off);
            assert.equal(last().state,'ARMED');
        }else{
            assert.equal(stops,1);
            assert.ok(!sent.slice(sent.findIndex(x=>x.startsWith('DISARM,'))+1).some(x=>x.startsWith('CMD,')));
            assert.ok(off && off.t-at<=(event==='long_hold'?83600:400),JSON.stringify({event,delay,off,last:last()}));
            assert.ok(observations.filter(o=>o.t>=off.t).every(o=>o.state==='DISARMED'));
            assert.equal(off.reason,event==='cut'?'CMD_TIMEOUT':'DISARM');
            assert.equal(confirmed,!['drop_request','drop_result','cut'].includes(event));
        }
        return {event,delay,pending,stops,renewals,confirmed,
                hold_ms:event==='long_hold'?83200:0,off_ms:off?off.t-at-(event==='long_hold'?83200:0):null,state:last().state,reason:last().reason};
""" + src[j:]
src = src[:src.index("(async () => {")] + """
(async () => {
    const runs=[];
    for (const event of ['release','up_only','untrusted','space','zero_space','repeat',
                         'delayed','drop_request','drop_result','escape','blur','cut']) {
        for(const delay of [0,20,40,60]) runs.push(await run(event,'',event,delay));
    }
    runs.push(await run('long_hold','','long_hold'));
    console.log(JSON.stringify(runs));
})().catch(e=>{console.error(e); process.exitCode=1;});
"""
with tempfile.TemporaryDirectory(prefix="space-pc-") as temp:
    work = Path(temp)
    original = fixture.stm_fixture
    fixture.stm_fixture = long_fixture
    try:
        build(work, 0)
    finally:
        fixture.stm_fixture = original
    script = work / "space.js"
    script.write_text(src)
    rows = json.loads(subprocess.check_output(
        ["node", script, ESP / "wifi_link_main.c", work / "drive", work / "locked"], timeout=60))
    assert len(rows) == 49
    assert {r['pending'] for r in rows if r['event'] == 'space'} == {True,False}
    print(json.dumps(rows, indent=2))
