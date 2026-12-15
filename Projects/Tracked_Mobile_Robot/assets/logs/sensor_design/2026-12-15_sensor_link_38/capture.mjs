/* Separate TMR window. Observe focus and the robot socket. No input injection. */
import {readFileSync,mkdtempSync,existsSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {isIPv4} from 'node:net';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
const offline=process.argv[2]==='--offline';
const host=offline?'127.0.0.1':readFileSync(process.argv[2],'utf8').trim();
if(!offline&&(!isIPv4(host)||!/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host)))throw Error('Expected local address');
const profile=mkdtempSync(join(tmpdir(),'tmr38-profile-'));
const chrome=spawn('google-chrome',['--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-sync','--disable-extensions','--disable-default-apps','--disable-translate','--remote-debugging-pipe',...(offline?['--headless=new']:[]),'--window-size=1040,860','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe']});
if(!offline)console.error('Dedicated browser',chrome.pid,profile);
const pending=new Map(), ids=new Set();
chrome.stdio[4].setEncoding('utf8');
let next=1,buf='',phase=null;
const record=x=>console.log(JSON.stringify({pc_time:new Date().toISOString(),...x}));
function rpc(method,params={},sessionId){
  return new Promise((resolve,reject)=>{
    const id=next++;pending.set(id,{resolve,reject});
    chrome.stdio[3].write(JSON.stringify({id,sessionId,method,params})+'\0');
  });
}
function handle({method,params:p}){
  if(method==='Runtime.consoleAPICalled'&&p.args[0]?.value==='TMR38:focus'){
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
    const log=(name,e)=>console.log('TMR38:focus',name,performance.timeOrigin+e.timeStamp);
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
  // Read this TMR page only. Never manipulate its controls or copy command tickets.
  function snapshot(origin){
    if(location.origin!==origin||location.pathname!=='/'||window.top!==window||
       !document.querySelector('#slow_mode')||typeof slowRun==='undefined')return null;
    const selected=id=>document.getElementById(id).value;
    const screen={mode:selected('slow_mode'),dir:selected('slow_dir'),level:selected('slow_level'),
      armedButtonDisabled:document.getElementById('arm').disabled,
      modeDisabled:document.getElementById('slow_mode').disabled,stage:slowRun?.stage || null,
      feedback:document.getElementById('robot_summary').textContent,
      plan:document.getElementById('slow_panel').hidden?'':document.getElementById('slow_plan').textContent};
    let trial=null;
    if(slowRun?.stage==='END'){
      const {sent,...rest}=slowRun;
      trial={...rest,sent:sent.map(({ms,text})=>({ms,text:text.split(',').filter(s=>!s.startsWith('ticket=')).join(',')}))};
    }
    return {screen,trial};
  }
  let lastDisplay,lastTrial,busy=false;
  const check=setInterval(async()=>{
    if(busy)return;
    busy=true;
    try{
      if(process.argv[3]&&existsSync(process.argv[3])){
        clearInterval(check);
        await rpc('Browser.close');
        return;
      }
      const {result,exceptionDetails}=await rpc('Runtime.evaluate',{
        expression:'('+snapshot.toString()+')('+JSON.stringify('http://'+host)+')',
        returnByValue:true},sessionId);
      if(exceptionDetails){
        if(lastDisplay!=='read-error')record({type:'read-error'});
        lastDisplay='read-error';
      }else if(result.value){
        const {screen,trial}=result.value;
        const display=JSON.stringify(screen);
        if(display!==lastDisplay){lastDisplay=display;record({type:'display',...screen});}
        if(trial&&JSON.stringify(trial)!==lastTrial){
          lastTrial=JSON.stringify(trial);record({type:'trial',trial});
        }
      }
    }catch{clearInterval(check);}
    finally{busy=false;}
  },400);
  check.unref();
}
