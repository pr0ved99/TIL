// Usage: node tests/test_wifi_wasd_page.js esp32_wifi_link/main/wifi_link_main.c [--candidate]
// Native Node only. No serial or network access.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

if(process.argv.includes('--candidate')){
    const os=require('node:os');
    const crypto=require('node:crypto');
    const guide=fs.readFileSync(path.join(__dirname,'wifi_wasd_ko.md'),'utf8').replaceAll('\r\n','\n');
    const src=fs.readFileSync(process.argv[2],'utf8').replaceAll('\r\n','\n');
    const hash=crypto.createHash('sha256').update(src).digest('hex');
    const monitor=hash==='ed13fec53d62be80bcc62c6b61a33e5911038ffa261e6fc1b974c2a7530f9d67';
    const firstWASD=hash==='9f9b46fa1c92b26aedf2666f038fe57e8be72932320c944f10ac1b4dcfd9c9da';
    assert.ok(monitor||firstWASD,'Omit --candidate to check the saved code after editing.');
    const lines=src.split('\n');
    const edits=[...guide.matchAll(/^### \[(\d+)~(\d+)행 교체\][^\n]*\n\n[^\n]*\n\n\x60{3}c\n([\s\S]*?)\n\x60{3}$/gm)];
    assert.equal(edits.length,4);
    let previous=lines.length;
    const originalRanges=[[597,599],[506,520],[336,336],[264,271]];
    for(const [i,[,a,b,block]] of edits.entries()){
        if(firstWASD&&i>=2)break;
        const [start,end]=monitor?originalRanges[i]:[Number(a),Number(b)];
        assert.ok(start>0&&start<=end&&end<previous);
        lines.splice(start-1,end-start+1,...block.split('\n'));
        previous=start;
    }
    const dir=fs.mkdtempSync(path.join(os.tmpdir(),'tmr-wasd-'));
    process.on('exit',()=>fs.rmSync(dir,{recursive:true,force:true}));
    process.argv[2]=path.join(dir,'wifi_link_main.c');
    fs.writeFileSync(process.argv[2],lines.join('\n'));
}

const {harness,stmStatus,state,cmdState,cmdResult}=require('./test_wifi_control_main_page.js');
let passed=0;
function test(name,fn){fn();++passed;console.log('PASS WASD '+name);}
const last=h=>h.sockets[0].sent.at(-1);
const count=h=>h.sockets[0].sent.length;
const local=h=>vm.runInContext('motion===null?null:[motion.vx,motion.w]',h.context);
function key(h,code,up=false,extra={}){
    let consumed=false;
    h.listeners[up?'keyup':'keydown']({isTrusted:true,code,repeat:false,
        preventDefault(){consumed=true;},...extra});
    return consumed;
}
function boot(zero_only=false,stage='READY'){
    const h=harness(),ws=h.sockets[0];ws.open();
    ws.receive({...stmStatus(0),startup_state:stage,state:'DISARMED',reason:'DISARM'});
    ws.receive(state({zero_only}));return h;
}
function fresh(h,ticket,zero_only=false){
    const ws=h.sockets[0];
    ws.receive({...stmStatus(0),startup_state:'READY',state:'ARMED',reason:'NONE',command_age_ms:0});
    ws.receive(cmdState(ticket,{phase:'ACTIVE',zero_only}));
}
function active(zero_only=false){
    const h=boot(zero_only),ws=h.sockets[0];h.elements.arm.onclick();
    ws.receive(cmdResult('ARM',1));ws.receive(cmdState(2,{zero_only}));
    h.advance(20);ws.receive(cmdResult('CMD',2));fresh(h,3,zero_only);return h;
}
function ack(h){
    const id=Number(last(h).match(/request_id=(\d+)/)[1]);
    h.sockets[0].receive(cmdResult('CMD',id));fresh(h,id+1);
}
function tick(h,v,w){
    h.advance(80);
    assert.ok(last(h).endsWith('vx_mmps='+v+',w_mradps='+w),last(h));
}
const pointer={pointerId:4,button:0,isPrimary:true,isTrusted:true,preventDefault(){}};
test('MONITOR, no ARM, zero only and initial zero all reject keys',()=>{
    for(const h of [boot(false,'MONITOR'),boot(),active(true)]){
        const n=count(h);key(h,'KeyW');assert.equal(local(h),null);assert.equal(count(h),n);
    }
    const h=boot(),ws=h.sockets[0];h.elements.arm.onclick();ws.receive(cmdResult('ARM',1));
    ws.receive(cmdState(2,{zero_only:false}));key(h,'KeyW');h.advance(20);assert.equal(local(h),null);
    assert.ok(last(h).endsWith('vx_mmps=0,w_mradps=0'));
});
test('all eight signed requests, without a distance goal',()=>{
    for(const [codes,v,w] of [['W',100,0],['S',-100,0],['A',0,500],['D',0,-500],
        ['WA',100,250],['DW',100,-250],['AS',-100,250],['SD',-100,-250]]){
        const h=active();for(const code of codes)key(h,'Key'+code);
        tick(h,v,w);assert.equal(count(h),4);assert.equal(h.elements.distance_move.disabled,true);
    }
});
test('release either key, then the last, including a changed keyup target',()=>{
    for(const [up,other,v,w] of [['A','W',100,0],['W','A',0,500]]){
        const h=active();key(h,'KeyW');key(h,'KeyA');tick(h,100,250);ack(h);
        key(h,'Key'+up,true,{target:{tagName:'INPUT'}});tick(h,v,w);ack(h);
        key(h,'Key'+other,true);tick(h,0,0);
    }
});
test('opposite directions and an old pending CMD require zero before moving again',()=>{
    for(const [first,opposite] of [['W','S'],['D','A']]){
        const h=active();key(h,'Key'+first);h.advance(80);
        key(h,'Key'+opposite);key(h,'KeyA');assert.equal(local(h),null);
        ack(h);tick(h,0,0);key(h,'KeyD');assert.equal(local(h),null);
        ack(h);key(h,'Key'+first,false,{repeat:true});assert.equal(local(h),null);
        key(h,'KeyD');tick(h,0,-500);
    }
});
test('keyup before ACK cannot be overwritten by the next key',()=>{
    const h=active();key(h,'KeyW');tick(h,100,0);key(h,'KeyW',true);key(h,'KeyS');
    ack(h);tick(h,0,0);assert.equal(local(h),null);
});
test('ignore untrusted, IME, editing, shortcuts and repeats that did not start here',()=>{
    for(const opts of [{isTrusted:false},{isComposing:true},{target:{tagName:'INPUT'}},
        {target:{isContentEditable:true}},{metaKey:true},{ctrlKey:true},{altKey:true},{shiftKey:true},{repeat:true}]){
        const h=active();key(h,'KeyW',false,opts);assert.equal(local(h),null);tick(h,0,0);
    }
});
test('pointer and keyboard never take over one another',()=>{
    let h=active();h.elements.forward.onpointerdown(pointer);key(h,'KeyA');tick(h,100,0);
    h=active();key(h,'KeyD');h.elements.forward.onpointerdown(pointer);
    h.elements.distance_move.onpointerdown(pointer);h.listeners.pointerup(pointer);tick(h,0,-500);
});
test('stop keys, window blur, hidden tab and modifier cancel pending motion',()=>{
    for(const code of ['Space','Escape','blur','hidden','Tab','ControlLeft']){
        const h=active();key(h,'KeyW');tick(h,100,0);
        if(code==='blur')h.listeners.blur();
        else if(code==='hidden'){h.context.document.hidden=true;h.listeners.visibilitychange();}
        else key(h,code,false,{ctrlKey:code==='ControlLeft'});
        assert.match(last(h),/^DISARM,/);const n=count(h);assert.equal(local(h),null);
        h.sockets[0].receive(cmdResult('CMD',3));h.advance(100);assert.equal(count(h),n);
    }
});
test('no restart after loss of ownership, disconnect or stale input',()=>{
    for(const code of ['owner','disconnect','stale']){
        const h=active(),ws=h.sockets[0];key(h,'KeyW');
        if(code==='owner')ws.receive(cmdState(0,{zero_only:false,phase:'ACTIVE',purpose:'NONE',
            ttl_ms:0,owner_session:2,control_id:2}));
        if(code==='disconnect')ws.onclose();
        if(code==='stale')h.advance(220);
        assert.equal(local(h),null);const n=count(h);
        key(h,'KeyW',false,{repeat:true});h.advance(60);assert.equal(count(h),n);
    }
});
test('fresh tickets do not sustain a lost keyboard, repeats never send by themselves',()=>{
    for(const repeat of [false,true]){
        const h=active();key(h,'KeyW');
        for(let i=0;i<14;i++){
            tick(h,100,0);ack(h);
            if(repeat){const n=count(h);key(h,'KeyW',false,{repeat:true});assert.equal(count(h),n);}
        }
        h.advance(80);
        if(repeat)assert.match(last(h),/vx_mmps=100,w_mradps=0$/);
        else {assert.match(last(h),/^DISARM,/);assert.equal(local(h),null);}
    }
});
test('a repeating key cannot keep a second lost key alive',()=>{
    for(const repeat of ['KeyW','KeyA']){
        const h=active();key(h,'KeyW');key(h,'KeyA');
        assert.match(h.elements.motion_hint.textContent,/W\+A/);
        for(let i=0;i<14;i++){
            tick(h,100,250);ack(h);key(h,repeat,false,{repeat:true});
        }
        h.advance(79);assert.ok(local(h));
        h.advance(1);assert.match(last(h),/^DISARM,/);assert.equal(local(h),null);
        key(h,repeat,false,{repeat:true});assert.equal(local(h),null);
    }
});
test('releasing the second key does not renew the first',()=>{
    const h=active();key(h,'KeyW');key(h,'KeyD');
    for(let i=0;i<14;i++){tick(h,100,-250);ack(h);key(h,'KeyD',false,{repeat:true});}
    key(h,'KeyD',true);assert.match(h.elements.motion_hint.textContent,/입력 W ·/);
    h.advance(80);assert.match(last(h),/^DISARM,/);assert.equal(local(h),null);
});
test('independent repeats keep both keys alive without bypassing the command interval',()=>{
    const h=active();key(h,'KeyS');key(h,'KeyA');
    for(let i=0;i<18;i++){
        tick(h,-100,250);ack(h);const n=count(h);
        key(h,i%2?'KeyS':'KeyA',false,{repeat:true});assert.equal(count(h),n);
    }
    key(h,'KeyA',true);tick(h,-100,0);ack(h);key(h,'KeyS',true);tick(h,0,0);
});
console.log(passed+' WASD cases PASS; mocked browser only');

if (process.argv.includes('--curves')) {
    const base=passed;
    const curves={Q:[100,250],E:[100,-250],Z:[-100,250],C:[-100,-250]};
    for (const [letter,[v,w]] of Object.entries(curves)) {
        const code='Key'+letter;
        test(letter+' holds one real key for >2 s, then releases to zero',()=>{
            const h=active();
            key(h,code);
            assert.ok(h.elements.motion_hint.textContent.includes('입력 '+letter+' ·'));
            for(let i=0;i<28;i++){
                tick(h,v,w);ack(h);
                const n=count(h);
                key(h,code,false,{repeat:true});
                assert.equal(count(h),n);
                assert.equal(vm.runInContext('motion.keys.size',h.context),1);
            }
            key(h,code,true);tick(h,0,0);ack(h);
            key(h,code,false,{repeat:true});tick(h,0,0);
        });
        test(letter+' is gated before ARM, in zero-only mode and while editing',()=>{
            for(const h of [boot(),boot(false,'MONITOR'),active(true)]){
                const n=count(h);key(h,code);assert.equal(local(h),null);assert.equal(count(h),n);
            }
            for(const extra of [{ctrlKey:true},{isTrusted:false},{isComposing:true},
                                {target:{tagName:'INPUT'}},{repeat:true}]){
                const h=active();key(h,code,false,extra);tick(h,0,0);
            }
        });
        test(letter+' expires on loss of its own repeat at 1200 ms',()=>{
            const h=active();key(h,code);
            for(let i=0;i<14;i++){tick(h,v,w);ack(h);}
            h.advance(79);assert.ok(local(h));h.advance(1);
            assert.match(last(h),/^DISARM,/);
            key(h,code,false,{repeat:true});assert.equal(local(h),null);
        });
    }
    for(const first of 'WASDQEZC') for(const second of 'WASDQEZC'){
        if(first===second || !(first in curves || second in curves)) continue;
        test(first+' plus '+second+' prioritises zero even with a pending CMD',()=>{
            const h=active();
            key(h,'Key'+first);h.advance(80);
            assert.match(last(h),/^CMD,/);assert.ok(local(h));
            key(h,'Key'+second);assert.equal(local(h),null);
            assert.equal(vm.runInContext('releaseZero',h.context),true);
            key(h,'Key'+first,true);
            ack(h);tick(h,0,0);ack(h);
            key(h,'Key'+second,false,{repeat:true});tick(h,0,0);ack(h);
            key(h,'Key'+second,true);key(h,'KeyE');tick(h,100,-250);
        });
    }
    assert.equal(passed-base,56);
    console.log((passed-base)+' curve cases PASS; mocked browser only');
}
