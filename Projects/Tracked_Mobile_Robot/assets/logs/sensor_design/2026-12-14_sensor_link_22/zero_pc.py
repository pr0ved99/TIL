"""Reuse the saved native host fixtures with zero speed throughout. No device or network I/O."""
from pathlib import Path
import json
import sys
import subprocess
import tempfile

tests = Path('03_Firmware/tests').resolve()
sys.path.insert(0,str(tests))
from test_wasd_sensor_link import ESP, build

source=(tests/'wasd_sensor_browser.js').read_text()
start=source.index('        const keyAt = now;')
end=source.index("            case 'blur':",start)
source=source[:start]+"""
        await advance(480 + delay);
        assert.equal(last().state,'ARMED');
        const at = now;
        switch(event) {
"""+source[end:]
start=source.index('        await until(() => !moving(last())')
end=source.index('    } finally {',start)
source=source[:start]+"""
        await until(()=>last().state === 'DISARMED',360,'disarmed');
        const stop=last();
        await advance(620);
        assert.ok(observations.every(o => !moving(o) && !o.v && !o.w));
        assert.ok(observations.filter(o=>o.t>=stop.t).every(o=>o.state==='DISARMED'));
        assert.equal(stop.reason,event==='cut'?'CMD_TIMEOUT':'DISARM');
        return {event,delay,at,disarmed_ms:stop.t-at,reason:stop.reason,
                observed_ms:last().t-stop.t,tx,observations};
"""+source[end:]
source=source[:source.index('(async () => {')]+"""
(async () => {
    const rows=[];
    for (const event of ['blur','hidden','close','lost','pause','gap','rx','cut']) {
        for(const delay of [0,20,40,60]) rows.push(await run(event,'',event,delay));
    }
    console.log(JSON.stringify(rows));
})().catch(e=>{console.error(e); process.exitCode=1;});
"""
with tempfile.TemporaryDirectory(prefix="tmr22-host-") as tmp:
    work=Path(tmp)
    build(work,0)
    script=work/'zero.js'
    script.write_text(source.replace("'./test_wifi_control_main_page.js'",json.dumps(str(tests/'test_wifi_control_main_page.js'))))
    runs=json.loads(subprocess.check_output(['node',script,ESP/'wifi_link_main.c',work/'drive',work/'locked'],timeout=45))
    assert len(runs)==32
    print(json.dumps(runs,indent=2))
