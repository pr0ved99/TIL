/* SENSOR-LINK-10. Read-only second WebSocket. Never claim control or send commands. */
import {readFileSync,existsSync} from 'node:fs';
import {isIPv4} from 'node:net';
import {performance} from 'node:perf_hooks';
const [hostFile, finish, seconds] = process.argv.slice(2);
const host=readFileSync(hostFile,'utf8').trim();
if(!isIPv4(host)||!/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host))
  throw Error('Expected a local IPv4 address');
const max=Number(seconds);
if(!finish||existsSync(finish)||!(max>=1&&max<=1800))throw Error('Check stop file and duration');
const start=performance.now();
const ws=new WebSocket('ws://'+host+'/ws');
let last, state, phase, output, boot, complete=false;
function stop(reason,code){
  if(complete)return;
  complete=true;
  clearInterval(timer);
  console.error(new Date().toISOString(),reason);
  process.exitCode=code;
  ws.close();
  setTimeout(()=>process.exit(code),1000).unref();
}
const timer=setInterval(()=>{
  const now=performance.now();
  if(existsSync(finish)||now-start>=max*1000)return stop('End',last?0:1);
  if(now-(last??start)>(last===undefined?5000:2500))stop('Status timeout',1);
},100);
ws.addEventListener('error',()=>stop('Socket failure',1));
ws.addEventListener('close',()=>stop('Observer disconnected',1));
ws.addEventListener('message',({data})=>{
  if(complete)return;
  const now=performance.now(), pc_time=new Date().toISOString();
  const x=JSON.parse(data);
  const record={pc_time,elapsed_ms:Math.round((now-start)*1000)/1000};
  if(x.kind==='control_state'){
    const {phase:p,owner_session,control_id,zero_only,control_reason}=x;
    const next={phase:p,owner_session,control_id,zero_only,control_reason};
    if(JSON.stringify(next)===phase)return;
    phase=JSON.stringify(next);
    record.control=next;
    console.error(pc_time,phase);
  }else if(x.source==='STM_UART'||x.source==='ESP_ONLY'){
    record.status=x;
    const s=[x.boot_id,x.startup_state,x.stm_stale,x.state,x.reason,x.err,x.drop].join(' ');
    const o=[x.vx_mmps,x.w_mradps,x.left_pwm,x.right_pwm].join(' ');
    if(s!==state||o!==output||now-last>250)console.error(pc_time,s,o,'TEL',x.tel_count,'seq',x.last_seq,'gap',last===undefined?'first':Math.round(now-last));
    state=s;output=o;last=now;
    boot??=x.boot_id;
  }else return;
  console.log(JSON.stringify(record));
  if(record.status&&boot!==x.boot_id)stop('ESP rebooted',1);
});
