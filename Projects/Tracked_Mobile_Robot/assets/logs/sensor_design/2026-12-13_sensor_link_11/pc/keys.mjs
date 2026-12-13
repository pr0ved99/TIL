/* Headless Chrome for the local simulation only. No hardware or remote URL input. */
import {readFileSync,mkdtempSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {setTimeout as sleep} from 'node:timers/promises';
import assert from 'node:assert/strict';
const origin=readFileSync(new URL('./url',import.meta.url),'utf8');
assert(/^http:\/\/127\.0\.0\.1:\d{1,5}$/.test(origin));
const scenario=process.argv[2];
assert(['onlyD','both'].includes(scenario));
const profile=mkdtempSync('/tmp/tmr-pc-only-');
const chrome=spawn('google-chrome',['--user-data-dir='+profile,'--headless=new','--proxy-server=127.0.0.1:1','--proxy-bypass-list=127.0.0.1','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--remote-debugging-pipe','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe']});
const pending=new Map();
let next=1,buf='',sessionId;
function rpc(method,params={},session=sessionId){
  return new Promise((resolve,reject)=>{
    const id=next++;pending.set(id,{resolve,reject});
    chrome.stdio[3].write(JSON.stringify({id,sessionId:session??undefined,method,params})+'\0');
  });
}
chrome.stdio[4].setEncoding('utf8');
chrome.stdio[4].on('data',data=>{
  buf+=data;
  while(buf.includes('\0')){
    const i=buf.indexOf('\0');
    const e=JSON.parse(buf.slice(0,i));buf=buf.slice(i+1);
    const f=pending.get(e.id);
    if(!f)continue;
    pending.delete(e.id);
    if(e.error)f.reject(Error(e.error.message));
    else f.resolve(e.result);
  }
});
async function expr(js){
 const {result,exceptionDetails}=await rpc('Runtime.evaluate',{expression:js,returnByValue:true});
 if(exceptionDetails)throw Error(exceptionDetails.text+' '+js);
 return result.value;
}
async function waitFor(js){
 for(let i=0;i<70;i++){
  if(await expr(js))return;
  await sleep(25);
 }
 throw Error('Timed out '+js+' '+await expr('document.body.innerText.slice(0,680)'));
}
async function local(){
 assert.equal(await expr('location.origin'),origin);
}
async function key(code,down,autoRepeat=false){
 await local();
 const lower=code.toLowerCase();
 await rpc('Input.dispatchKeyEvent',{autoRepeat,type:down?'rawKeyDown':'keyUp',key:lower,code:'Key'+code,windowsVirtualKeyCode:code.charCodeAt(0)});
}
try{
 const {targetInfos}=await rpc('Target.getTargets');
 const initial=targetInfos.find(t=>t.type==='page'&&t.url==='about:blank');
 ({sessionId}=await rpc('Target.attachToTarget',{targetId:initial.targetId,flatten:true}));
 await rpc('Page.navigate',{url:origin+'/'});
 await rpc('Page.bringToFront'); await sleep(400); console.error(await expr('({focused:focused(),hidden:document.hidden,offer:offer?.phase,purpose:offer?.purpose,ready:armReady(),boot,age:performance.now()-offerAt})'));
 await waitFor("document.getElementById('arm')?.disabled===false");
 await local();
 await expr("document.getElementById('arm').click()");
 await waitFor("document.getElementById('forward').disabled===false");
 await expr("window.keysSeen=[]; for (const e of ['keydown','keyup','blur','visibilitychange']) window.addEventListener(e,x=>keysSeen.push([performance.now(),x.type,x.code,x.isTrusted,x.repeat]),true)");
 await key('W',true);
 await waitFor("latestTel && latestTel.left_pwm===144 && latestTel.right_pwm===150");
 await key('W',true,true);
 await key('D',true);
 await waitFor("latestTel && latestTel.left_pwm===150 && latestTel.right_pwm===50");
 for(let j=1;j<=16;++j){
   await sleep(90);
   await key(scenario==='both'&&j%2===0?'W':'D',true,true);
 }
 const snapshot=()=>expr("({now:performance.now(),phase:offer.phase,focus:focused(),state:latestTel.state,pwm:[latestTel.left_pwm,latestTel.right_pwm],timeout:DRIVE_KEY_TIMEOUT_MS})");
 const held=await snapshot();
 if(scenario==='onlyD'){
   await waitFor("latestTel.state==='DISARMED'&&latestTel.left_pwm===0&&latestTel.right_pwm===0");
   assert.equal(held.state,'DISARMED');
 }else{
   assert.equal(held.state,'ARMED');assert.deepEqual(held.pwm,[150,50]);
 }
 await key('D',false); await key('W',false);
 await waitFor("latestTel.left_pwm===0 && latestTel.right_pwm===0");
 const released=await snapshot();
 if(scenario==='both')await expr("document.getElementById('disarm').click()");
 await waitFor("latestTel.state==='DISARMED'");
 console.log(JSON.stringify({scenario,held,released,events:await expr('window.keysSeen')}));
}finally{
 await rpc('Browser.close',{},null);
}
