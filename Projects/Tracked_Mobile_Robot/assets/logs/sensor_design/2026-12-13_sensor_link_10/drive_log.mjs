/* A new isolated Chrome profile. Log only the robot page's WS command names,
   requests, results and changes of control phase. No keyboard capture or control input. */
import {readFileSync,mkdtempSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {isIPv4} from 'node:net';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
const offline=process.argv[2]==='--offline';
const host=offline?'127.0.0.1':readFileSync(process.argv[2],'utf8').trim();
if(!offline&&(!isIPv4(host)||!/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host)))throw Error('Expected local address');
const profile=mkdtempSync(join(tmpdir(),'tmr10-profile-'));
const chrome=spawn('google-chrome',['--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-sync','--disable-extensions','--disable-default-apps','--disable-translate','--remote-debugging-pipe',...(offline?['--headless=new']:[]),'--window-size=1040,860','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe']});
const pending=new Map(), ids=new Set();
let next=1,buf='',phase=null;
const record=x=>console.log(JSON.stringify({pc_time:new Date().toISOString(),...x}));
function rpc(method,params={},sessionId){
  return new Promise((resolve,reject)=>{
    const id=next++;pending.set(id,{resolve,reject});
    chrome.stdio[3].write(JSON.stringify({id,sessionId,method,params})+'\0');
  });
}
function handle({method,params:p}){
  if(method==='Network.webSocketCreated'&&p.url==='ws://'+host+'/ws'){
    ids.add(p.requestId);record({type:'open'});return;
  }
  if(!p||!ids.has(p.requestId))return;
  const ts=p.timestamp;
  if(method==='Network.webSocketClosed'){
    ids.delete(p.requestId);record({ts,type:'closed'});return;
  }
  if(method==='Network.webSocketFrameSent'){
    const [cmd,...fields]=p.response.payloadData.split(',');
    if(!['ARM','DISARM','CMD','PING'].includes(cmd))return;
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
    if(value.kind==='command_result'||value.kind==='command_notice'){
      const {kind,session_id,request_id,cmd,seq,status,stage,reason}=value;
      record({ts,type:kind,session_id,request_id,cmd,seq,status,stage,reason});
    }else if(value.kind==='control_state'&&phase!==value.phase){
      phase=value.phase;record({ts,type:'phase',phase,session:value.session_id,owner:value.owner_session});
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
  },1000);
  let lastDisplay;
  check.unref();
}
