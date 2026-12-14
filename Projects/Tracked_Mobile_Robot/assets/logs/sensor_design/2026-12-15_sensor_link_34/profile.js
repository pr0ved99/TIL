// Host-only adapter executed in the existing PAGE test VM with its fake socket.
// Parameters and timer values are trial choices. There is no hardware transport.
function attachTrial(config){
  if(!socket || !Array.isArray(socket.sent) || socket.constructor.name!=='FakeWebSocket')
    throw Error('requires the PC fixture');
  const {mode,level,sign}=config;
  if(!['start','reduce'].includes(mode) || ![34,40,50,60,67,80].includes(level) ||
     ![1,-1].includes(sign))throw Error('invalid trial');
  const events=[], samples=[];
  // Match straight trim in the host model, in signed permille. Invalid levels
  // never fall back to the full W/S request.
  function expectedPwm(v){
    const right=Math.trunc(Math.abs(v)*150/100);
    const left=Math.floor((right*(v>0?960:930)+500)/1000);
    return [Math.sign(v)*left,Math.sign(v)*right];
  }
  const time=()=>performance.now();
  let stage='REST',last=null,rest=0,rolling=0,at=0,firstHigh=null,changedAt=0,seenTarget=false;
  const original={sendCommand,applyDriveKeys,stopLocal,resetControl,distanceObserve,handleResult,controlTick};
  function change(to,why){
    stage=to;
    events.push({ms:time(),stage,why});
  }
  function end(why){
    if(stage!=='END')change('END',why);
  }
  function abort(why){
    end(why);
    original.stopLocal(true);
  }
  stopLocal=send=>{end('page_stop');original.stopLocal(send);};
  resetControl=()=>{end('connection_reset');original.resetControl();};

  // Observe the same TEL already parsed and validated by PAGE. Preserve the raw
  // count strings (the MCU counters can exceed JavaScript Number precision).
  distanceObserve=r=>{
    original.distanceObserve(r);
    if(!intent || !controlId || stage==='END')return;
    if(!r || !r.encoder_valid || !r.encoder_arm_valid || r.encoder_arm_seq!==distanceArmSeq ||
       r.state!=='ARMED' || r.stm_age_ms>=250 || !r.stm_connected || r.stm_stale ||
       r.w_mradps!==0 || !/^-?\d+$/.test(r.left_count) || !/^-?\d+$/.test(r.right_count))
      return abort('invalid_feedback');
    const row={ms:time(),stage,boot:r.boot_id,session,controlId,arm:r.encoder_arm_seq,
      tel:r.tel_count,t:r.stm_t_ms,enc:r.encoder_t_ms,seq:r.last_seq,
      v:r.vx_mmps,pwm:[r.left_pwm,r.right_pwm],cps:[r.left_cps,r.right_cps],
      counts:[r.left_count,r.right_count],drop:r.drop,err:r.err};
    if(last && row.tel===last.tel){
      for(const k of ['t','enc','v','pwm','cps','counts','drop','err','seq'])
        if(JSON.stringify(row[k])!==JSON.stringify(last[k]))return abort('conflict');
      return;
    }
    const prev=last;
    samples.push(row);
    if(prev && (row.tel!==prev.tel+1 || row.t-prev.t<85 || row.t-prev.t>115 ||
       row.enc-prev.enc<80 || row.enc-prev.enc>120 || row.drop!==prev.drop ||
       row.err!==prev.err || row.ms-prev.ms>=250))return abort('feedback_gap');
    last=row;
    if(row.pwm.some((p,i)=>p!==expectedPwm(row.v)[i]))return abort('pwm_mismatch');
    if(stage==='REST'){
      const still=!row.v && row.pwm.every(x=>x===0) && row.cps.every(x=>x===0);
      rest=!still?0:prev && row.counts.every((x,i)=>x===prev.counts[i])?rest+1:1;
      return;
    }
    if(stage==='RELEASE')return;
    const expected=sign*(stage==='HIGH'?100:level);
    // Allow one in-flight value until the changed request reaches telemetry.
    const before=stage==='LOW' && mode==='reduce'?100*sign:0;
    if(row.v!==expected){
      if(row.v===before && time()-changedAt<250 && !seenTarget)return;
      return abort('command_mismatch');
    }
    seenTarget=true;
    if(stage==='LOW' && row.cps.some(c=>c*sign<0))return abort('opposite_counts');
    if(stage==='HIGH'){
      if(firstHigh===null)firstHigh=row.t;
      const both=prev && prev.v===row.v && row.cps.every((x,i)=>
        sign*x>0 && BigInt(sign)*(BigInt(row.counts[i])-BigInt(prev.counts[i]))>0n);
      rolling=both?rolling+1:0;
      if(row.t-firstHigh>=500 && rolling>=3){
        changedAt=time();seenTarget=false;
        change('LOW','both_rotating');
      }
    }
  };
  applyDriveKeys=keys=>{
    if(keys.size===0){
      if(stage==='HIGH'||stage==='LOW'){
        change('RELEASE','keyup');
        return original.applyDriveKeys(keys);
      }
      return abort('unexpected_release');
    }
    if(stage!=='REST'||keys.size!==1||!keys.has(sign===1?'KeyW':'KeyS'))
      return abort('wrong_key');
    if(rest<4 || !last || time()-last.ms>=250 || !motionReady())return abort('not_stationary');
    at=changedAt=time();
    change(mode==='start'?'LOW':'HIGH','keydown');
    original.applyDriveKeys(keys);
  };
  sendCommand=cmd=>{
    if(stage==='END' && (cmd==='CMD'||cmd==='ARM'))return;
    if(cmd==='CMD' && motion){
      if(!last || time()-last.ms>=250)return abort('feedback_timeout');
      if(!['LOW','HIGH'].includes(stage)||!motion.keys || motion.keys.size!==1 ||
         motion.w || motion.distance_mm || Math.sign(motion.vx)!==sign)return abort('non_linear');
      motion.vx=sign*(stage==='HIGH'?100:level);
    }
    if(cmd==='DISARM')end('disarm');
    original.sendCommand(cmd);
  };
  // Releasing W/S follows the existing zero-ACK path, then ends this one run.
  handleResult=r=>{
    const zero=stage==='RELEASE' && pending?.releaseZero;
    original.handleResult(r);
    if(zero && !releaseZero && intent && r.status==='OK')abort('zero_ack');
  };
  controlTick=()=>{
    if(stage==='HIGH'||stage==='LOW'){
      if(!last||time()-last.ms>=250)return abort('feedback_timeout');
      if(stage==='HIGH' && time()-at>=1200)return abort('not_rotating');
      if(time()-changedAt>=2000)return abort('trial_limit');
    }
    original.controlTick();
  };
  return {events,samples,stage:()=>stage};
}
