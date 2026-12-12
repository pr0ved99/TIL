import {readFileSync} from 'node:fs';
import {isIPv4} from 'node:net';
import {performance} from 'node:perf_hooks';

const host=readFileSync(process.argv[2], 'utf8').trim();
if (!isIPv4(host) || !/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host))
  throw Error('Local IPv4 address required');
const ws=new WebSocket('ws://'+host+'/ws');
let first, last, previous;
let done=false;
const finish=reason=>{
  if(done)return;
  done=true;
  clearTimeout(timeout);
  clearInterval(watch);
  process.exitCode=reason?1:0;
  console.error(reason||'35 seconds received');
  ws.close();
  setTimeout(()=>process.exit(process.exitCode),1200).unref();
};
const timeout=setTimeout(()=>finish('No initial status'),5000);
const watch=setInterval(()=>{
  if(last!==undefined && performance.now()-last>1200)finish('Status interrupted');
},100);
ws.addEventListener('error',()=>finish('WebSocket error'));
ws.addEventListener('close',()=>finish('Unexpected WebSocket close'));
ws.addEventListener('message',({data})=>{
  if(done)return;
  last=performance.now();
  const j=JSON.parse(data);
  if(!['STM_UART','ESP_ONLY'].includes(j.source))return finish('Unexpected status format');
  if(first===undefined){first=last; clearTimeout(timeout);}
  console.log(JSON.stringify({pc_time:new Date().toISOString(),elapsed_ms:last-first,status:j}));
  if(j.source!=='STM_UART'||j.startup_state!=='READY'||j.mode!=='STA'||j.stm_connected!==true||j.stm_stale!==false)
    return finish('No fresh STM link');
  if(j.encoder_valid!==true || j.encoder_arm_valid!==false || !['FAULT','DISARMED'].includes(j.state)
      || (j.state==='FAULT'&&!['ESTOP_ACTIVE','ESTOP_LATCHED'].includes(j.reason))
      || [j.left_pwm,j.right_pwm,j.vx_mmps,j.w_mradps].some(x=>x!==0))
    return finish('Unexpected state or output');
  if(previous && (j.boot_id!==previous.boot_id || j.left_count!==previous.left_count || j.right_count!==previous.right_count))
    return finish('Reboot or count change');
  previous=j;
  if(last-first>=35000)finish();
});
