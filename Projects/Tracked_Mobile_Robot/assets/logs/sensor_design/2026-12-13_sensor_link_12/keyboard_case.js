// Replay a pattern consistent with the screenshot, not an original event trace.
// Simulated DOM, fresh telemetry, immediate successful CMD replies. No sockets.
const assert = require('node:assert/strict');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '../../../..');
process.argv[2] ??= path.join(root, '03_Firmware/esp32_wifi_link/main/wifi_link_main.c');
const print = console.log;
console.log = () => {};
const {harness, stmStatus, state, cmdState, cmdResult} =
    require(path.join(root, '03_Firmware/tests/test_wifi_control_main_page.js'));
console.log = print;

function simulate(repeatW) {
    const h = harness(), ws = h.sockets[0];
    const key = (code, repeat=false) => h.listeners.keydown({
        code:'Key'+code, isTrusted:true, repeat, preventDefault() {}
    });
    function refresh(ticket) {
        ws.receive({...stmStatus(0), startup_state:'READY', state:'ARMED', reason:'NONE', command_age_ms:0});
        ws.receive(cmdState(ticket, {phase:'ACTIVE', zero_only:false}));
    }
    ws.open();
    ws.receive({...stmStatus(0),startup_state:'READY',state:'DISARMED',reason:'DISARM'});
    ws.receive(state({zero_only:false}));
    h.elements.arm.onclick();
    ws.receive(cmdResult('ARM', 1));
    ws.receive(cmdState(2, {zero_only:false}));
    h.advance(20);
    ws.receive(cmdResult('CMD', 2));
    refresh(3);
    let index = ws.sent.length, disarmAt = null, countD = 0, countW = 0, curves = 0;
    for (let t=-1000; t<=2005; t++) {
        if (t===-1000) key('W');
        if (t>=-320 && t<=0 && t%40===0) key('W',true);
        if (t===0) key('D');
        // 34 events ending at 2,005 - 16 ms. Individual times are synthetic.
        if (t>=669 && t<=1989 && (t-669)%40===0) {
            key('D',true); countD++;
            if (repeatW) { key('W',true); countW++; }
        }
        while (index<ws.sent.length) {
            const line = ws.sent[index++];
            if (line.startsWith('DISARM,')) {
                assert.equal(disarmAt,null);
                disarmAt = t;
                continue;
            }
            assert.match(line,/^CMD,/);
            assert.equal(disarmAt,null);
            if (t>=0) {
                assert.match(line,/vx_mmps=100,w_mradps=-250$/);
                curves++;
            }
            const id = Number(line.match(/request_id=(\d+)/)[1]);
            ws.receive(cmdResult('CMD',id));
            refresh(id+1);
        }
        if (t<2005) h.advance(1);
    }
    assert(curves>0);
    assert.equal(countD,34);
    assert.equal(disarmAt,repeatW ? null : 1200);
    assert.equal(vm.runInContext('motion!==null',h.context), repeatW);
    return {countW, countD, curves, disarmAtMs:disarmAt};
}
console.log(JSON.stringify({mode:'synthetic', durationMs:2005, dOnly:simulate(false), both:simulate(true)},null,2));
