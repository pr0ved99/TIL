// A single straight run per explicit ARM. The ordinary controls keep their own path.
const [slowMode,slowDir,slowLevel]=['slow_mode','slow_dir','slow_level'].map(byId);
slowMode.value='manual';
slowDir.value=slowLevel.value='';
let slowRun=null;
function slowConfig(){
 const mode=slowMode.value;
 if(!['start','reduce'].includes(mode)||!['1','-1'].includes(slowDir.value)||
    !['34','40','50','60','67','80'].includes(slowLevel.value))return null;
 return {mode,sign:Number(slowDir.value),level:Number(slowLevel.value)};
}
function slowSelected(){return slowRun!==null||slowMode.value!=='manual';}
function slowEditable(){
 return connected()&&!intent&&!pending&&!armWait&&offer&&offer.phase==='IDLE'&&!offer.zero_only&&
  performance.now()-offerAt<200&&latestTel&&latestTel.state==='DISARMED'&&distanceZero(latestTel)&&
  latestTel.startup_state==='READY'&&latestTel.stm_connected&&latestTel.stm_age_ms+performance.now()-latestTelAt<250;
}
function slowCanArm(){
 return !slowSelected()||(!slowRun&&!!slowConfig()&&!!slowEditable()&&latestTel.encoder_valid);
}
function slowPwm(v){
 const right=Math.trunc(Math.abs(v)*150/100);
 const left=Math.floor((right*(v>0?960:930)+500)/1000);
 return [Math.sign(v)*left,Math.sign(v)*right];
}
function slowRender(){
 const a=slowRun, selected=slowSelected(), done=!!a&&a.stage==='END';
 const edit=!!slowEditable(), cfg=a||slowConfig();
 slowMode.disabled=!edit||!!a;
 slowDir.disabled=slowLevel.disabled=slowMode.disabled||!selected;
 byId('slow_panel').hidden=!selected;
 byId('slow_done').hidden=!done;
 byId('slow_reset').disabled=!done||!edit;
 byId('slow_report').disabled=!done||intent;
 byId('manual_grid').hidden=byId('manual_help').hidden=byId('manual_limits').hidden=selected;
 if(!selected)return;
 if(!slowCanArm())arm.disabled=true;
 for(const b of [...pointerButtons,...distanceButtons])b.disabled=true;
 distanceHint.textContent='저속 시험 중에는 거리 시험을 사용할 수 없습니다.';
 const down=slowMode.value==='reduce';
 const key=cfg&&cfg.sign===1?'W':'S';
 const v=cfg&&cfg.sign*cfg.level;
 const plan=cfg?(cfg.mode==='reduce'?'먼저 '+(100*cfg.sign)+' → ':'바로 ')+v+' mm/s 요청\n예상 PWM 좌 / 우  '+
  slowPwm(v).map(x=>(x/10).toFixed(1)+'%').join(' / '):
  (down?'먼저 ±100 mm/s로 출발합니다. ':'')+'방향과 요청 크기를 선택하세요.';
 byId('slow_plan').textContent=plan;
 motionHint.textContent=!a?(!cfg?'선택 전 ARM 잠금':'ARM 후 정지 표본 4개를 기다리세요.'):
  done?(a.zeroAck?'0 요청 응답 수신':'시험 중단 · '+a.events[a.events.length-1].why)+' · 정지와 DISARMED 확인':
  a.stage==='REST'?(a.rest>=4&&motionReady()?key+' 한 키만 누르는 동안 시험 · Space로 해제':'정지 확인 '+Math.min(4,a.rest)+'/4'):
  a.stage==='RELEASE'?'키 해제 · 0 요청 응답 대기':
  a.stage==='HIGH'?'기준 출력 · 양쪽 회전 확인 중':'목표 출력 · 최대 2초';
}
for(const el of [slowMode,slowDir,slowLevel])el.onchange=()=>{
 if(armWait)cancelArmWait('선택 변경 · 수동 ARM 필요');
 if(intent){stopLocal(true);return;}
 if(el===slowMode)slowDir.value=slowLevel.value='';
 updateButtons();
};
byId('slow_report').onclick=()=>{
 if(!slowRun||slowRun.stage!=='END'||intent)return;
 const box=byId('slow_data');
 box.value=JSON.stringify(slowRun,null,2);box.hidden=false;box.select();
};
byId('slow_reset').onclick=()=>{
 if(!slowRun||slowRun.stage!=='END'||!slowEditable())return;
 slowRun=null;slowMode.value='manual';slowDir.value=slowLevel.value='';
 byId('slow_data').hidden=true;byId('slow_data').value='';updateButtons();
};
function slowStage(stage,why){
 slowRun.stage=stage;
 slowRun.changed=performance.now();
 slowRun.seen=false;
 slowRun.events.push({ms:slowRun.changed,stage,why});
}
function slowFinish(why){
 if(slowRun&&slowRun.stage!=='END')slowStage('END',why);
}
function slowAbort(why){slowFinish(why);stopLocal(true);return false;}
function slowStart(){
 slowRun={...slowConfig(),boot,session,started:performance.now(),events:[],samples:[],sent:[],
  rest:0,rolling:0,firstHigh:null};
 slowStage('REST','arm');
}
function slowLast(a){return a.samples[a.samples.length-1];}
function slowValue(a){return a.sign*(a.stage==='HIGH'?100:a.level);}
// Check on the 20 ms control tick, on new TEL and before each send.
// A duplicate TEL never extends the original receive deadline.
function slowGuard(){
 const a=slowRun;
 if(!a)return slowMode.value==='manual'||slowAbort('unselected');
 const c=slowConfig(),now=performance.now(),last=slowLast(a);
 if(!c||c.mode!==a.mode||c.level!==a.level||c.sign!==a.sign||boot!==a.boot||session!==a.session)
  return slowAbort('selection_changed');
 if(a.stage==='END')return false;
 if((last&&now-last.ms+last.age>=250)||(!last&&now-a.started>=1000))return slowAbort('feedback_timeout');
 if(a.stage==='REST'&&now-a.started>=10000)return slowAbort('rest_timeout');
 if(a.stage==='HIGH'&&now-a.changed>=1200)return slowAbort('not_rotating');
 if(a.stage==='LOW'&&now-a.changed>=2000)return slowAbort('trial_limit');
 if(motion&&(!['LOW','HIGH'].includes(a.stage)||!motion.keys||motion.keys.size!==1||
    !motion.keys.has(a.sign===1?'KeyW':'KeyS')||motion.w!==0||motion.distance_mm!==0||
    motion.vx!==slowValue(a)))return slowAbort('non_linear');
 return true;
}
function slowKeys(keys){
 const a=slowRun;
 if(!a)return slowAbort('unselected');
 if(!keys.size&&(a.stage==='HIGH'||a.stage==='LOW')){
  slowStage('RELEASE','keyup');clearMotion();releaseZero=true;
 }else{
  if(a.stage!=='REST'||keys.size!==1||!keys.has(a.sign===1?'KeyW':'KeyS'))return slowAbort('wrong_key');
  if(!slowGuard())return;
  if(a.rest<4||!motionReady())return slowAbort('not_stationary');
  slowStage(a.mode==='start'?'LOW':'HIGH','keydown');
  motion={keys,button:null,pointer:null,vx:slowValue(a),w:0,distance_mm:0};
 }
 sendCommand('CMD');updateButtons();
}
function slowObserve(r){
 const a=slowRun;
 if(!a||!intent||!controlId||!slowGuard())return;
 const prev=slowLast(a);
 // ARM ACK can arrive ahead of the first new STM frame. Only zero commands while waiting.
 if(!prev&&a.stage==='REST'&&r.state==='DISARMED'&&distanceZero(r))return;
 if(!distanceSample(r)||r.state!=='ARMED'||r.w_mradps!==0||r.reason!=='NONE')
  return slowAbort('invalid_feedback');
 const row={ms:performance.now(),age:r.stm_age_ms,stage:a.stage,boot:r.boot_id,session,controlId,
  arm:r.encoder_arm_seq,tel:r.tel_count,t:r.stm_t_ms,enc:r.encoder_t_ms,seq:r.last_seq,
  v:r.vx_mmps,pwm:[r.left_pwm,r.right_pwm],cps:[r.left_cps,r.right_cps],
  counts:[r.left_count,r.right_count],drop:r.drop,err:r.err};
 if(prev&&prev.tel===row.tel){
  for(const k of ['t','enc','seq','v','pwm','cps','counts','drop','err'])
   if(JSON.stringify(prev[k])!==JSON.stringify(row[k]))return slowAbort('conflict');
  return;
 }
 a.samples.push(row);
 if(prev&&(row.tel!==prev.tel+1||row.t-prev.t<85||row.t-prev.t>115||
    row.enc-prev.enc<80||row.enc-prev.enc>120||row.drop!==prev.drop||row.err!==prev.err))
  return slowAbort('feedback_gap');
 if(row.pwm.some((x,i)=>x!==slowPwm(row.v)[i]))return slowAbort('pwm_mismatch');
 if(a.stage==='REST'){
  if(row.v!==0)return slowAbort('command_mismatch');
  a.rest=!distanceZero(r)?0:prev&&row.counts.every((x,i)=>x===prev.counts[i])?a.rest+1:1;
  return;
 }
 if(a.stage==='RELEASE')return;
 const before=a.stage==='LOW'&&a.mode==='reduce'?100*a.sign:0;
 // Only tolerate a delayed echo of the previous step before the first matching TEL.
 if(row.v!==slowValue(a)){
  if(row.v===before&&!a.seen&&row.ms-a.changed<250){
   if(!before&&!distanceZero(r))return slowAbort('not_stationary');
   return;
  }
  return slowAbort('command_mismatch');
 }
 a.seen=true;
 const delta=i=>BigInt(a.sign)*(BigInt(row.counts[i])-BigInt(prev.counts[i]));
 if(row.cps.some((x,i)=>x*a.sign<0||delta(i)<0n))return slowAbort('opposite_counts');
 if(a.stage==='HIGH'){
  if(a.firstHigh===null)a.firstHigh=row.t;
  const both=prev.v===row.v&&row.cps.every((x,i)=>x*a.sign>0&&delta(i)>0n);
  a.rolling=both?a.rolling+1:0;
  if(row.t-a.firstHigh>=500&&a.rolling>=3){
   slowStage('LOW','both_rotating');motion.vx=slowValue(a);
  }
 }
}
