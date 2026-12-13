// PC-only: in-process browser fixture and simulated ESP32/STM32 over pipes.
// A 20 ms simulation step. Extra delays start only after the motion is accepted.
// Preserve FIFO on both links. No OS socket, USB device or robot command.
const {spawn}=require('node:child_process');
const assert=require('node:assert/strict');
const readline=require('node:readline');
const path=require('node:path');
const log=console.log;console.log=()=>{};
const {harness}=require(path.resolve(__dirname,'../../../../03_Firmware/tests/test_wifi_control_main_page.js'));
console.log=log;
async function run(pattern,up,down,offset,stall=null){
 const child=spawn(process.argv[3],['normal'],{stdio:['pipe','pipe','inherit']});
 const end=new Promise(resolve=>child.on('exit',resolve));
 const lines=readline.createInterface({input:child.stdout})[Symbol.asyncIterator]();
 const h=harness(),ws=h.sockets[0];
 let now=0, sent=0, delayFrom=Infinity, prev, at=-1;
 let heldAt;
 const cmdArrivals=[],telemetry=[],outgoing=[],incoming=[],obs=[],session=[],events=[],wire=[],reject=[];
 const key=(k,repeated=false)=>h.listeners.keydown({code:'Key'+k,repeat:repeated,isTrusted:true,preventDefault(){}});
 function release(queue,fn){while(queue.length&&queue[0].due<=now)fn(queue.shift().data);}
 async function tick(){
   for(const data of ws.sent.slice(sent)){
     events.push({now,name:data.split(',')[0]});
     // Inject one additional delay on the first CMD after 900 ms.
     // The FIFO keeps subsequent frames behind that frame, including DISARM.
     const hold=stall!==null && heldAt===undefined && at>=0 && now>=at+900 && data.startsWith('CMD,');
     if(hold) heldAt=now-at;
     outgoing.push({data,due:now+(now>=delayFrom?up:0)+(hold?stall:0)});
   }
   sent=ws.sent.length;
   const send=[];
   release(outgoing,data=>{
     if(data.startsWith('CMD,')) cmdArrivals.push(now);
     send.push(data);
   });
   child.stdin.write([...send,'!tick'].join('\n')+'\n');
   for(;;){
     const {done,value}=await lines.next();assert(!done);
     const [tag,...fields]=value.split(' ');
     if(tag==='TICK'){assert.equal(+fields[0],now+20);break;}
     if(tag==='MSG'){
       const m=JSON.parse(value.slice(4));
       if(m.source==='STM_UART'&&m.stm_connected&&m.tel_count!==telemetry.at(-1)?.tel_count)telemetry.push(m);
       if(m.kind==='control_state'&&m.phase!==prev){
         session.push({now,phase:m.phase,reason:m.control_reason});prev=m.phase;
       }
       if(m.stage==='REJECTED'||(m.kind==='command_result'&&m.status!=='OK')) {
         reject.push({ms:now-at,reason:m.reason||m.status,
           cmdArrivalGapMs:m.cmd==='CMD'?cmdArrivals.at(-1)-cmdArrivals.at(-2):null});
       }
       incoming.push({data:m,due:now+(now>=delayFrom?down:0)});
     }else if(tag==='OBS'){
       const [t,state,reason,v,w,l,r,cmd]=fields;
       obs.push({t:+t,state,reason,l:+l,r:+r,cmd:+cmd});
     }else if(tag==='TX'){
       wire.push({t:now,frame:value.includes('DISARM,')?'DISARM':value.includes('CMD,')?'CMD':'other'});
     }else if(tag!=='ERR') throw Error(value);
   }
   release(incoming,data=>{if(ws.readyState===1)ws.receive(data)});
   h.advance(20);now+=20;
 }
 async function advance(ms){for(let i=0;i<ms;i+=20)await tick();}
 try{
   ws.open();await advance(400);h.elements.arm.onclick();await advance(240+offset);
   assert.equal(prev,'ACTIVE');key('W');await advance(240);
   assert.equal(obs.at(-1).l,144);
   at=now;key('W',true);if(pattern!=='W')key('D');
   await advance(200);
   assert.equal(obs.at(-1).r,pattern==='W'?150:50);
   delayFrom=now;
   while(now<at+2000){
     if((now-at)%80===0){
       if(pattern!=='D-only')key('W',true);
       if(pattern!=='W')key('D',true);
     }
     await tick();
   }
   const stop=obs.find(r=>r.t>=at&&r.state==='DISARMED');
   const disarm=events.find(x=>x.name==='DISARM');
   const tx=wire.find(x=>x.frame==='DISARM');
   const phase=session.find(x=>x.now>=at&&['STOPPING','BLOCKED'].includes(x.phase));
   const elapsed=v=>v===undefined?null:v-at;
   if(stop)assert(obs.filter(r=>r.t>=stop.t).every(r=>!r.l&&!r.r));
   const first=telemetry.find(m=>m.stm_t_ms>=1000+at&&m.state==='ARMED'&&m.vx_mmps===100&&m.w_mradps===(pattern==='W'?0:-250));
   assert(first);
   const report=telemetry.find(m=>m.stm_t_ms>first.stm_t_ms&&m.state==='DISARMED');
   if(stop)assert(report);
   if(stall!==null)assert(heldAt>=900);
   const result={pattern,up,down,offset,delayStartsMs:200,
        ...(stall===null?{}:{stall,heldAt}),
        telElapsedMs:report?report.stm_t_ms-first.stm_t_ms:null,telCommandAgeMs:report?.command_age_ms??null,
        pageDisarmMs:elapsed(disarm?.now),espStopMs:elapsed(phase?.now),controlReason:phase?.reason??null,
        uartDisarmMs:elapsed(tx?.t),stmDisarmMs:elapsed(stop?.t),reason:stop?.reason??null,
        ageAtTransitionMs:stop?stop.t-stop.cmd:null,final:obs.at(-1).state,reject};
   if(reject.some(pkt=>pkt.reason==='RATE_LIMIT')){
     const refused=reject.find(pkt=>pkt.reason==='RATE_LIMIT');
     assert(refused.cmdArrivalGapMs<50 && result.pageDisarmMs>=refused.ms);
   }
   if(stall===null&&!up&&!down){
     if(pattern==='D-only')assert.equal(result.pageDisarmMs,1200);
     else assert.equal(result.final,'ARMED');
   }
   return result;
 }finally{child.stdin.end();assert.equal(await end,0);}
}
(async()=>{
 const results=[];
 for(const [up,down] of [[0,0],[20,0],[0,20],[20,20],[40,40],[60,60],[80,80],[220,0],[0,220]]){
   for(const pattern of ['W','D-only','both']){
     for(const offset of [0,20,40,60])results.push(await run(pattern,up,down,offset));
   }
 }
 // Repeat with BOTH keys refreshed, varying a single command delay separately.
 for(const delay of [0,20,40,60]){
   for(const stall of [0,40,80,120]){
     for(const offset of [0,20,40,60])results.push(await run('both',delay,delay,offset,stall));
   }
 }
 assert.equal(results.length,172);
 const stable=results.slice(0,72);
 assert.equal(stable.filter(v=>v.pattern==='D-only'&&v.pageDisarmMs===1200).length,24);
 assert.equal(stable.filter(v=>v.pattern!=='D-only'&&v.final==='ARMED').length,48);
 assert(results.slice(72,108).every(v=>v.final==='DISARMED'));
 assert(results.slice(108).some(v=>v.controlReason===13 && v.telElapsedMs===1100));
 assert(results.slice(108).some(v=>v.reject.some(r=>r.reason==='RATE_LIMIT')));

 console.log(JSON.stringify(results,null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
