/* Separate TMR window. Observe focus and the robot socket. No input injection. */
import {readFileSync,mkdtempSync,existsSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {isIPv4} from 'node:net';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
const offline=process.argv[2]==='--offline';
const host=offline?'127.0.0.1':readFileSync(process.argv[2],'utf8').trim();
if(!offline&&(!isIPv4(host)||!/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host)))throw Error('Expected local address');
const profile=mkdtempSync(join(tmpdir(),'tmr22-profile-'));
const chrome=spawn('google-chrome',['--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-sync','--disable-extensions','--disable-default-apps','--disable-translate','--remote-debugging-pipe',...(offline?['--headless=new']:[]),'--window-size=1040,860','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe']});
if(!offline)console.error('Dedicated browser',chrome.pid,profile);
const pending=new Map(), ids=new Set();
let next=1,buf='',phase=null;
// Local readiness flag is short lived. The user alone operates ARM.
const root = new URL('.',import.meta.url);
const boot = Number(readFileSync(new URL('expected',root),'utf8'));
const endSocket = readFileSync(new URL('condition.js',root),'utf8').trim();
let permitted=false,used=false,started=false,owner=null,zeroCount=0;
function note(item){
  if(item.type==='sent'){
    if(item.cmd==='ARM'){
       if(!permitted||started) used=true;
       started=true;
    }
    if(item.cmd==='DISARM'||(item.cmd==='CMD'&&(item.vx_mmps!==0||item.w_mradps!==0||item.distance_mm))) used=true;
  }
  if(item.type==='phase'&&item.phase==='ACTIVE'&&item.owner===item.session)owner=item.session;
  if(item.type==='closed'||(started&&item.type==='focus'&&['hidden','blur'].includes(item.kind)))used=true;
  if(!started||used||!permitted||item.type!=='report'||!owner)return;
  const zero=s=>s&&s.boot_id===boot&&s.stm_connected&&!s.stm_stale&&s.stm_age_ms<=200&&
      s.startup_state==='READY'&&['left_pwm','right_pwm','left_cps','right_cps','vx_mmps','w_mradps','drop','err'].every(k=>s[k]===0);
  if(!zero(item.status)||item.status.state!=='ARMED'){used=true;return;}
  if(++zeroCount<8)return;
  let recent;
  try {
    const age=Date.now()-Number(readFileSync(new URL('ALLOW',root),'utf8'));
    if(age<0||age>120000)throw Error();
    recent=JSON.parse(readFileSync(new URL('direct3.jsonl',root),'utf8').split('\n').at(-2));
    const dt=Date.now()-Date.parse(recent.pc_time);
    if(dt<0||dt>180||!zero(recent.status)||recent.status.state!=='ARMED'||
        recent.status.left_count!==item.status.left_count||recent.status.right_count!==item.status.right_count)throw Error();
  } catch{used=true;record({type:'skipped'});return;}
  used=true;
  record({type:'one_close_check',owner,zeroCount,observer_time:recent.pc_time});
  const expression='('+endSocket+')('+JSON.stringify('http://'+host)+','+boot+','+owner+')';
  rpc('Runtime.evaluate',{expression,returnByValue:true},sessionId)
    .then(x=>record({type:'close_checked',ok:x.result?.value===true}))
    .catch(()=>record({type:'close_failed'}));
}

const record=x=>{ console.log(JSON.stringify({pc_time:new Date().toISOString(),...x})); if(!offline)note(x); };
function rpc(method,params={},sessionId){
  return new Promise((resolve,reject)=>{
    const id=next++;pending.set(id,{resolve,reject});
    chrome.stdio[3].write(JSON.stringify({id,sessionId,method,params})+'\0');
  });
}
function handle({method,params:p}){
  if(method==='Runtime.consoleAPICalled'&&p.args[0]?.value==='TMR22:focus'){
    const kind=p.args[1]?.value;
    if(['ready','blur','focus','visible','hidden','pagehide'].includes(kind))
      record({type:'focus',kind,at:p.args[2]?.value,seen:p.timestamp});
    return;
  }
  if(method==='Network.webSocketCreated'&&p.url==='ws://'+host+'/ws'){
    ids.add(p.requestId);record({type:'open'});return;
  }
  if(!p||!ids.has(p.requestId))return;
  const ts=p.timestamp;
  if(method==='Network.webSocketWillSendHandshakeRequest'){
    record({ts,type:'clock',wall:p.wallTime});return;
  }
  if(method==='Network.webSocketClosed'){
    ids.delete(p.requestId);record({ts,type:'closed'});return;
  }
  if(method==='Network.webSocketFrameSent'){
    const [cmd,...fields]=p.response.payloadData.split(',');
    if(!['HELLO','ARM','DISARM','CMD','PING'].includes(cmd))return;
    const item={ts,type:'sent',cmd};
    for(const field of fields){
      const [k,v]=field.split('=');
      if(['request_id','control_id','vx_mmps','w_mradps','distance_mm'].includes(k)&&/^-?[0-9]+$/.test(v))item[k]=Number(v);
    }
    record(item);
  }
  if(method==='Network.webSocketFrameReceived'){
    let value;
    try{value=JSON.parse(p.response.payloadData);}catch{return;}
    if(value.source==='STM_UART'||value.source==='ESP_ONLY'){
      record({ts,type:'report',status:value});
    }else if(value.kind==='command_result'||value.kind==='command_notice'){
      const {kind,session_id,request_id,cmd,seq,status,stage,reason}=value;
      record({ts,type:kind,session_id,request_id,cmd,seq,status,stage,reason});
    }else if(value.kind==='control_state'&&phase!==value.phase+'-'+value.control_reason){
      phase=value.phase+'-'+value.control_reason;
      record({ts,type:'phase',phase:value.phase,reason:value.control_reason,session:value.session_id,owner:value.owner_session});
    }
  }
}
chrome.stdio[4].setEncoding('utf8');
chrome.stdio[4].on('data',data=>{
  buf+=data;
  while(buf.includes('\0')){
    const i=buf.indexOf('\0');
    const event=JSON.parse(buf.slice(0,i));buf=buf.slice(i+1);
    if(pending.has(event.id)){
      const f=pending.get(event.id);pending.delete(event.id);
      if(event.error)f.reject(Error(event.error.message));
      else f.resolve(event.result);
    }else handle(event);
  }
});
chrome.on('exit',()=>{record({type:'exit'});});
const targets=await rpc('Target.getTargets');
const page=targets.targetInfos.find(x=>x.type==='page'&&x.url==='about:blank');
if(!page)throw Error('Missing blank page');
const {sessionId}=await rpc('Target.attachToTarget',{targetId:page.targetId,flatten:true});
await rpc('Network.enable',{},sessionId);
if(offline){
  handle({method:'Network.webSocketCreated',params:{url:'ws://127.0.0.1/ws',requestId:'test'}});
  handle({method:'Network.webSocketFrameSent',params:{requestId:'test',timestamp:1,response:{payloadData:'CMD,boot_id=88,request_id=8,ticket=1111,vx_mmps=0,w_mradps=0'}}});
  handle({method:'Network.webSocketFrameReceived',params:{requestId:'test',timestamp:2,response:{payloadData:'{"kind":"control_state","ticket":1111,"phase":"IDLE"}'}}});
  await rpc('Browser.close');
}else{
  // A passive listener on this page only. Never read text or capture other keys.
  await rpc('Runtime.enable',{},sessionId);
  await rpc('Page.enable',{},sessionId);
  function watch(origin){
    if(location.origin!==origin||location.pathname!=='/'||window!==window.top)return;
    const log=(name,e)=>console.log('TMR22:focus',name,performance.timeOrigin+e.timeStamp);
    window.addEventListener('DOMContentLoaded',e=>{
      if(!document.querySelector('#arm'))return;
      log('ready',e);
      for(const kind of ['blur','focus','pagehide'])
        window.addEventListener(kind,ev=>log(kind,ev),{passive:true});
      document.addEventListener('visibilitychange',ev=>log(document.hidden?'hidden':'visible',ev),{passive:true});
    },{once:true});
  }
  await rpc('Page.addScriptToEvaluateOnNewDocument',{
    source:'('+watch.toString()+')('+JSON.stringify('http://'+host)+')',worldName:'tmr22'
  },sessionId);
  await rpc('Page.navigate',{url:'http://'+host+'/'},sessionId);
  const check=setInterval(async()=>{
    try{
      const {result}=await rpc('Runtime.evaluate',{
        expression:"location.host==="+JSON.stringify(host)+"&&document.querySelector('#arm')?{armDisabled:document.querySelector('#arm').disabled,forwardDisabled:document.querySelector('#forward').disabled,feedback:document.querySelector('#robot_summary').textContent}:null",
        returnByValue:true},sessionId);
      if(result.value){
        const display=JSON.stringify(result.value);
        if(display!==lastDisplay){lastDisplay=display;record({type:'display',...result.value});}
      }
    }catch{clearInterval(check);}
  },500);
  let lastDisplay;
  check.unref();
  const flags=setInterval(()=>{
    if(existsSync(new URL('DONE',root))){clearInterval(flags);rpc('Browser.close').catch(()=>{});return;}
    if(!permitted&&existsSync(new URL('ALLOW',root))) {permitted=true;record({type:'ready_for_manual_arm'});}
  },50);
  flags.unref();
}
