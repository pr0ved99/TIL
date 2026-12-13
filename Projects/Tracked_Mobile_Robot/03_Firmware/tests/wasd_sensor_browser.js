// Native PC only. The browser clock advances after both mocks have processed a tick.
// Keep the baseline tests when importing the DOM harness, but reserve stdout for JSON.
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const readline = require('node:readline');
const log = console.log;
console.log = () => {};
const {harness} = require('./test_wifi_control_main_page.js');
console.log = log;

const vectors = {
    W: [100,0,144,150], S: [-100,0,-140,-150],
    A: [0,500,-200,200], D: [0,-500,200,-200],
    WA: [100,250,50,150], WD: [100,-250,150,50],
    SA: [-100,250,-150,-50], SD: [-100,-250,-50,-150],
};
const curves = {Q:'WA', E:'WD', Z:'SA', C:'SD'};
const moving = o => o.l !== 0 || o.r !== 0;
const trace = (...args) => { if (process.env.TRACE_WASD) console.error(...args); };

async function run(name, keys, event, delay = 0) {
    const locked = event === 'locked' || event === 'active-locked';
    const bootFault = event.startsWith('active-');
    const child = spawn(process.argv[locked ? 4 : 3], [bootFault ? 'active' : 'normal'],
                        {stdio:['pipe','pipe','inherit']});
    const exited = new Promise(resolve => child.on('exit', (code, signal) => resolve({code, signal})));
    const lines = readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
    const h = harness(), ws = h.sockets[0];
    const backlog = [], replies = [], observations = [], messages = [], sensors = [], tx = [];
    let now = 0, sent = 0, delayed = false, muted = false, paused = false, phase, metrics;
    const last = () => observations.at(-1);
    const key = (code, up = false, repeat = false) =>
        h.listeners[up ? 'keyup' : 'keydown']({code, isTrusted:true, repeat, preventDefault(){}});
    async function tick(...actions) {
        const out = ws.sent.slice(sent);
        sent = ws.sent.length;
        if (out.length) trace('page',now,out);
        if (!muted) actions.push(...out);
        child.stdin.write([...actions, '!tick'].join('\n') + '\n');
        for (;;) {
            const {value:line, done} = await lines.next();
            assert.ok(!done, name+' child stopped at '+now);
            const [type, ...args] = line.split(' ');
            if (type === 'TICK') {
                const [end,gyro,poll,enc] = args.map(Number);
                assert.equal(end,now+20);
                metrics = {gyro,poll,enc};
                break;
            }
            if (type === 'OBS') {
                const [t,state,reason,v,w,l,r,cmd] = args;
                const o = {t:+t,state,reason,v:+v,w:+w,l:+l,r:+r,cmd:+cmd};
                observations.push(o);
                trace(line);
            } else if (type === 'MSG') {
                const m = JSON.parse(line.slice(4));
                if (m.source === 'STM_UART') {
                    if (m.gyro && m.encoder_valid) sensors.push({now,m});
                } else if (m.kind === 'control_state') {
                    if (m.phase !== phase) trace(now,line);
                    phase = m.phase;
                } else {
                    messages.push(m);
                    trace(now,line);
                }
                if (delayed) backlog.push(m);
                else if (!paused && ws.readyState === 1) ws.receive(m);
            } else if (type === 'ERR') {
                replies.push(line);
            } else if (type === 'TX') {
                tx.push(line);
                trace(line);
            } else assert.fail(line);
        }
        if (!paused) h.advance(20);
        now += 20;
    }
    async function advance(ms) {
        assert.equal(ms % 20,0);
        for (let n=0; n<ms; n+=20) await tick();
    }
    async function until(condition, limit, stage) {
        const by = now + limit;
        while (!condition() && now < by) await tick();
        assert.ok(condition(), JSON.stringify({name,stage,now,phase,state:last(),recent:messages.slice(-2)}));
    }

    try {
        ws.open();
        await advance(400);
        assert.ok(sensors.length && sensors.at(-1).m.gyro.z_mrad_s === 500);
        if (bootFault) {
            assert.equal(last().reason,'ESTOP_ACTIVE');
            assert.equal(h.elements.arm.disabled,true);
            key('KeyW');
            await tick('!release');
            await advance(400);
            assert.equal(last().reason,'ESTOP_LATCHED');
            assert.equal(h.elements.arm.disabled,true);
            key('KeyW');
            await advance(300);
            assert.ok(observations.every(o => !moving(o) && o.state === 'FAULT'));
            assert.ok(!tx.some(line => / (ARM|CMD),/.test(line)));
            return {name, tx, observations};
        }
        assert.equal(last().state,'DISARMED');
        assert.equal(h.elements.arm.disabled,false);
        h.elements.arm.onclick();
        await advance(240);
        if (locked) {
            key('KeyW');
            await advance(480);
            assert.ok(observations.every(o => !moving(o) && o.state === 'DISARMED'));
            assert.ok(messages.some(m => m.cmd === "ARM" && m.status === "STM_ERROR"));
            assert.ok(replies.some(line => line.includes("SENSOR_LINK_ONLY")));
            assert.ok(!tx.some(line => line.includes("CMD,")));
            return {name, replies, tx, observations};
        }
        assert.equal(phase,'ACTIVE');
        assert.ok(last().cmd > 0 && last().state === 'ARMED');
        assert.ok(observations.every(o => !moving(o)));
        const keyAt = now;
        for (const k of keys) key('Key'+k);
        await until(() => moving(last()), 240, 'move');
        const start = last();
        const expectedVector = vectors[curves[keys] || keys];
        assert.deepEqual([start.v,start.w,start.l,start.r], expectedVector, name);
        // Hold until a fresh TEL reflecting these outputs has returned through ESP.
        await advance(180 + delay);
        const seen = sensors.find(({m}) => m.state === 'ARMED' && m.encoder_arm_valid &&
            m.left_pwm === start.l && m.right_pwm === start.r && m.gyro.z_mrad_s === 500);
        assert.ok(seen, name+' missing simultaneous feedback');
        if (curves[keys] && event === 'keyup') {
            // First repeat at 660 ms then every 40 ms, with exactly one key.
            await advance(keyAt + 660 - now);
            for (let i = 0; i < 34; ++i) {
                key('Key'+keys, false, true);
                await advance(40);
            }
            assert.ok(observations.filter(o => o.t >= start.t).every(o =>
                o.state === 'ARMED' && [o.v,o.w,o.l,o.r].every((x,i) => x === expectedVector[i])));
        }
        if (event === 'partial') {
            key('Key'+keys[1], true);
            await until(() => last().w === 0, 160, 'single key remains');
            assert.deepEqual([last().l,last().r],vectors[keys[0]].slice(2));
        }
        const at = now;
        const previous = last();
        assert.ok(moving(previous));
        switch (event) {
            case 'keyup':
                for (const k of keys) key('Key'+k, true);
                break;
            case 'partial': key('Key'+keys[0], true); break;
            case 'opposite': key('KeyS'); break;
            case 'Space': case 'Escape': key(event); break;
            case 'blur': h.listeners.blur(); break;
            case 'hidden': h.context.document.hidden=true; h.listeners.visibilitychange(); break;
            case 'close': case 'lost':
                muted = true; ws.close(); await tick('!'+event); break;
            case 'pause':
                paused = muted = true;
                await tick('!freeze');
                break;
            case 'gap':
                // Delay downlink only. Deliver every buffered message in order at recovery.
                delayed = true;
                await advance(620);
                assert.ok(backlog.length > 0);
                delayed = false;
                for (const m of backlog) if (ws.readyState === 1) ws.receive(m);
                key('KeyW',false,true);
                break;
            case 'cut': case 'rx': await tick('!'+event); break;
            case 'estop': await tick('!estop'); await tick('!release'); break;
            case 'missing': break;
            default: assert.fail(event);
        }
        await until(() => !moving(last()), event === 'missing' ? 1500 : 360, 'stop');
        const stop = observations.find(o => o.t >= at && !moving(o));
        assert.ok(stop);
        await advance(480);
        assert.ok(observations.filter(o => o.t >= stop.t).every(o => !moving(o) && !o.v && !o.w));
        const zeroOnly = ['keyup','opposite','partial'].includes(event);
        const expected = zeroOnly ? 'ARMED' : event === 'estop' ? 'FAULT' : 'DISARMED';
        assert.equal(stop.state, expected, name);
        assert.equal(last().state, expected, name);
        if (event === 'estop') {
            assert.equal(stop.reason,'ESTOP_ACTIVE');
            assert.equal(last().reason,'ESTOP_LATCHED');
        } else if (event === 'cut') {
            assert.equal(stop.reason,'CMD_TIMEOUT');
            assert.equal(stop.t-stop.cmd,300);
        } else if (zeroOnly) {
            assert.equal(phase,'ACTIVE');
            assert.equal(stop.reason,'NONE');
            assert.ok(stop.t-at <= 100);
        } else {
            assert.equal(stop.reason,'DISARM');
            if (event === 'missing') {
                assert.ok(stop.t-keyAt >= 1200 && stop.t-keyAt <= 1240);
            } else {
                assert.ok(stop.t-at < 300);
            }
        }
        const feedback = {t:seen.now, tel:seen.m.tel_count, gyro:seen.m.gyro.rx_ms,
                          left:seen.m.left_pwm, right:seen.m.right_pwm};
        return {name, keyAt, at, toZero:stop.t-at, stop, finalReason:last().reason,
                feedback, metrics, tx, observations};
    } finally {
        child.stdin.end();
        assert.deepEqual(await exited, {code:0,signal:null});
    }
}

(async () => {
    const results = [];
    for (const startup of ['active-locked','active-drive','locked']) {
        results.push(await run(startup,'W',startup));
    }
    for (const keys of Object.keys(vectors)) {
        for (const delay of [0,20,40,60]) results.push(await run(keys+'-'+delay, keys, 'keyup', delay));
    }
    results.push(await run('WA to W','WA','partial'));
    for (const event of ['opposite','Space','Escape','blur','hidden','close','lost','pause',
                         'gap','rx','cut','estop','missing']) {
        for (const delay of [0,20,40,60]) results.push(await run(event+'-'+delay,'W',event,delay));
    }
    assert.equal(results.length,88);
    if (process.argv.includes('--curves')) {
        for (const k of Object.keys(curves)) {
            for (const event of ['keyup','opposite','Space','Escape','blur','hidden','close',
                                 'lost','pause','gap','rx','cut','estop','missing']) {
                results.push(await run(k+'-'+event, k, event));
            }
        }
        assert.equal(results.length,144);
    }
    console.log(JSON.stringify({node:process.version, passed:results.length, results},null,2));
})().catch(e => {console.error(e); process.exitCode = 1;});
