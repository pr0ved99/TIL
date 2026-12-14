// TEL content (including duplicates) from earlier Wi-Fi captures. Mock all command replies.
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const vm=require('node:vm');
const {harness,stmStatus,state,cmdState,cmdResult}=require(path.resolve(__dirname,'../../../../03_Firmware/tests/test_wifi_control_main_page.js'));
const saved=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const results=[];
for(const {run,tel,frames} of saved){
 const h=harness(),ws=h.sockets[0],check=s=>vm.runInContext(s,h.context);
 const first=frames[0].status;
 const reply=r=>ws.receive({...r,boot_id:first.boot_id});
 ws.open();
 reply({...stmStatus(0),startup_state:'READY',state:'DISARMED',reason:'DISARM'});
 reply(state({zero_only:false}));
 for(const [name,v] of [['mode','reduce'],['dir','1'],['level','50']]){
   const el=h.elements['slow_'+name];el.value=v;el.onchange();
 }
 h.elements.arm.onclick();
 reply(cmdResult('ARM',1,{seq:first.encoder_arm_seq}));
 reply(cmdState(2,{zero_only:false}));
 h.advance(20);
 reply(cmdResult('CMD',2));
 let ack=2,start=0,idx=0;
 const ticket=()=>reply(cmdState(ack+1,{phase:'ACTIVE',zero_only:false}));
 ticket();
 for(let t=0;t<=1600;t+=5){
  if(t)h.advance(5);
  if(t%40===0)ticket();
  while(idx<frames.length&&frames[idx].elapsed_ms-frames[0].elapsed_ms<=t){
    ws.receive(frames[idx++].status);
  }
  if(!start&&check('slowRun.rest')>=4){
    h.listeners.keydown({code:'KeyW',isTrusted:true,preventDefault(){}});start=t;
  }
  if(start&&t-start===400)h.listeners.keydown({code:'KeyW',isTrusted:true,repeat:true,preventDefault(){}});
  const text=ws.sent.at(-1);
  if(text.startsWith('CMD,')){
    const id=Number(text.match(/request_id=(\d+)/)[1]);
    if(id>ack){ack=id;reply(cmdResult('CMD',ack));ticket();}
  }
  if(check("slowRun.stage==='END'||slowRun.stage==='LOW'"))break;
 }
 const a=check('slowRun');
 assert.equal(a.stage,'LOW',JSON.stringify([run,tel,a.events]));
 assert.equal(a.events.at(-1).why,'both_rotating');
 assert.ok(ws.sent.some(p=>p.includes('vx_mmps=100,')));
 const last=a.samples.at(-1);
 results.push({run,first_high_tel:tel,decision_tel:last.tel,frames:idx,unique:a.samples.length,
  baseline_ms:last.t-a.firstHigh,consecutive:a.rolling,decision:a.stage});
}
fs.writeFileSync(process.argv[4],JSON.stringify(results));
