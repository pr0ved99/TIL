// Run the saved browser script in its own existing fake DOM, WebSocket and clock.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const root=path.resolve(__dirname,'../../../..');
const out=process.argv[2];
process.argv[2]=path.join(root,'03_Firmware/esp32_wifi_link/main/wifi_link_main.c');
const {harness,stmStatus,state,cmdResult,cmdState}=require(path.join(root,'03_Firmware/tests/test_wifi_control_main_page.js'));
const source=fs.readFileSync(path.join(__dirname,'profile.js'),'utf8');
const levels=new Map(fs.readFileSync(path.join(__dirname,'../2026-12-14_sensor_link_33/levels.csv'),'utf8')
  .trim().split('\n').slice(1).map(line=>{const [v,l,r,a,b]=line.split(',').map(Number);return [v,[[l,r],[a,b]]];}));
function pwm(v){return v?levels.get(Math.abs(v))[v<0?1:0]:[0,0];}

function trial(cfg,fault='normal'){
  const h=harness(),ws=h.sockets[0],run=s=>vm.runInContext(s,h.context);
  const records=[];
  const send=ws.send.bind(ws);
  ws.send=value=>{
    send(value);
    if(value==='HELLO')return;
    const [kind,...pairs]=value.split(',');
    const fields=Object.fromEntries(pairs.map(s=>s.split('=').map((x,i)=>i?Number(x):x)));
    assert.ok(!('distance_mm' in fields));
    const {vx_mmps:v=0,w_mradps:w=0,request_id:id}=fields;
    assert.equal(w,0);
    records.push({ms:h.context.performance.now(),kind,id,v,ticket:fields.ticket});
  };
  ws.open();
  ws.receive({...stmStatus(0),startup_state:'READY',state:'DISARMED',reason:'DISARM'});
  ws.receive(state({zero_only:false}));
  const adapter=run(source+'\nattachTrial('+JSON.stringify(cfg)+')');
  const key=(code,up=false,repeat=false)=>h.listeners[up?'keyup':'keydown']({
    code,isTrusted:true,repeat,preventDefault(){}});
  const direction=cfg.sign===1?'KeyW':'KeyS';
  h.elements.arm.onclick();
  assert.equal(records[0].kind,'ARM');
  ws.receive(cmdResult('ARM',1));
  ws.receive(cmdState(2,{zero_only:false}));
  h.advance(20);
  assert.equal(records.at(-1).v,0);
  ws.receive(cmdResult('CMD',2));
  let v=0,ack=2,tel=100,counts=[0,0],lastRow;
  const ticket=()=>ws.receive(cmdState(ack+1,{phase:'ACTIVE',zero_only:false}));
  function feedback(t){
    // Synthetic pulses show the state-machine branches only, never measured speed.
    const [l,r]=pwm(v);
    const cps=[0,1].map(i=>v?Math.sign(v)*[600,500][i]:0);
    if(fault==='no_right' && Math.abs(v)===100)cps[1]=0;
    if(fault==='low_reverse' && Math.abs(v)===cfg.level)cps[1]*=-1;
    if(fault==='drift' && t===300)counts[1]+=1;
    if(fault!=='frozen_counts')counts=counts.map((x,i)=>x+cps[i]/10);
    if(fault==='gap' && t===700)++tel;
    lastRow={...stmStatus(0),startup_state:'READY',state:'ARMED',reason:'NONE',err:0,
        tel_count:++tel,stm_t_ms:10000+t,encoder_t_ms:10000+t,command_age_ms:0,
        encoder_arm_valid:true,encoder_arm_seq:101,last_seq:100+ack,
        vx_mmps:v,w_mradps:0,left_pwm:l,right_pwm:r,left_cps:cps[0],right_cps:cps[1],
        left_count:String(counts[0]),right_count:String(counts[1])};
    if(fault==='wrong_arm'&&t===700)lastRow.encoder_arm_seq=77;
    if(fault==='invalid'&&t===700)lastRow.encoder_valid=false;
    if(fault==='changed_gain' && t===700)lastRow.left_pwm-=1;
    if(fault==='wrong_pwm'&&t===700)lastRow.right_pwm*=-1;
    ws.receive(lastRow);
  }

  ticket();
  let releaseAt=null;
  for(let t=0;t<3600;t+=20){
    if(t)h.advance(20);
    if(t%100===0&&!(fault==='stale_tel'&&t>=700)){
      if(fault==='duplicate'&&t>=700)ws.receive(lastRow);
      else feedback(t);
    }
    if(t%40===0 && !(fault==='stale_offer' && t>=700) && !ws.closeCount)ticket();
    if(t===400 && fault==='button'){
      h.elements.forward.onpointerdown({button:0,isTrusted:true,pointerId:4,preventDefault(){}});
    } else if(t===400)key(fault==='opposite'?(cfg.sign===1?'KeyS':'KeyW'):direction);
    if(t>=600&&t%200===0&&fault!=='lost_key'&&releaseAt===null)key(direction,false,true);
    if(t===700){
      if(fault==='blur')h.listeners.blur();
      if(fault==='hidden'){h.context.document.hidden=true;h.listeners.visibilitychange();}
      if(fault==='space')key('Space');
      if(fault==='owner')ws.receive(state({phase:'ACTIVE',owner_session:91,control_id:8,
                     purpose:'NONE',ticket:0,ttl_ms:0,zero_only:false}));
      if(fault==='socket')ws.close();
      if(fault==='second')key('KeyD');
      if(fault==='esc')key('Escape');
      if(fault==='conflict')ws.receive({...lastRow,right_count:'-400'});

    }
    if((fault==='normal' && t===(cfg.mode==='start'?1660:2260)) ||
       (fault==='early' && t===620) || (fault==='pending'&&t===680)){
      releaseAt=h.context.performance.now();key(direction,true);
    }
    const req=records.at(-1);
    if(req.kind==='CMD' && req.id>ack && !(fault==='pending'&&t>=620&&t<720) &&
       !(fault==='ack_lost' && t>=620)){
      v=req.v;ack=req.id;
      ws.receive(cmdResult('CMD',ack));if(fault!=='stale_offer'||t<700)ticket();
    }
    if(adapter.stage()==='END')break;
  }
  assert.equal(adapter.stage(),'END',fault);
  const end=adapter.events.at(-1);
  const n=records.length;
  key(direction,false,true);key(direction,true);
  // Reconnection may observe new offers, but cannot revive this run.
  if(ws.closeCount){
    for(let i=0;i<12;i++)h.advance(100);
    const next=h.sockets.at(-1);assert.notEqual(next,ws);
    next.open();next.receive({...stmStatus(0),startup_state:'READY',state:'DISARMED',reason:'DISARM'});
    next.receive(state({zero_only:false}));key(direction,false,true);
    assert.deepEqual(next.sent,['HELLO']);
  }
  assert.equal(records.length,n);
  const sent=records.filter(r=>r.kind==='CMD');
  assert.ok(sent.every((r,i)=>!i||r.ms-sent[i-1].ms>=80));
  const movement=sent.filter(r=>r.v!==0);
  if(releaseAt!==null)assert.ok(!movement.some(r=>r.ms>=releaseAt));
  if(fault==='normal'){
    assert.equal(end.why,'zero_ack');
    assert.equal(records.at(-2).v,0);
    assert.equal(records.at(-2).kind,'CMD');
    const distinct=[...new Set(movement.map(r=>r.v))];
    assert.deepEqual(distinct,(cfg.mode==='start'?[cfg.level]:[100,cfg.level]).map(n=>n*cfg.sign));
    assert.ok(movement.length>10 && movement.every((r,i)=>!i||Math.abs(r.v)<=Math.abs(movement[i-1].v)));
  }
  if(!ws.closeCount)assert.equal(records.at(-1).kind,'DISARM',fault);
  return {source:'SYNTHETIC',...cfg,fault,releaseAt,events:adapter.events,samples:adapter.samples,records};
}
for(const invalid of [{level:100},{level:0},{level:50.1},{mode:'restart'},{sign:0}]){
  assert.throws(()=>trial({mode:'start',sign:1,level:50,...invalid}),/invalid trial/);
}
const normal=[];
for(const mode of ['start','reduce'])for(const sign of [1,-1])for(const level of [34,40,50,60,67,80])
  normal.push(trial({mode,sign,level}));
const faults={};
for(const k of ['no_right','frozen_counts','drift','gap','invalid','wrong_pwm','wrong_arm','duplicate','stale_tel',
                 'stale_offer','lost_key','opposite','blur','hidden','space','owner','socket','second','early','pending','ack_lost','changed_gain','conflict','button','low_reverse','limit','esc']){
  const data=trial({mode:'reduce',sign:1,level:50},k);
  faults[k]=data;
}
fs.writeFileSync(out,JSON.stringify({normal,faults})+'\n');
