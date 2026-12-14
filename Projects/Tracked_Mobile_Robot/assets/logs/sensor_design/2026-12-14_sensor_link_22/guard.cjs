const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const code=fs.readFileSync(__dirname+'/condition.js','utf8');
let checks=0;
for(const scenario of ['normal','wrong-origin','blur','moving','last-key','nonzero','expired','old-frame','stm-stale','stm-boot','disarmed','wrong-owner','closed','missing','motion','wrong-session','err']){
    let count=0;
    const c={location:{origin:'http://127.0.0.1',host:'127.0.0.1',pathname:'/'},
        connected:()=>true, focused:()=>true,intent:true,motion:null,releaseZero:false,
        window:{}, socket:{url:'ws://127.0.0.1/ws',close(){count++;}},
        session:3,boot:5,offer:{phase:'ACTIVE',owner_session:3},performance:{now:()=>200},
        latestTelAt:180, latestTel:{state:'ARMED',boot_id:5,startup_state:'READY',
            stm_connected:true, stm_stale:false,stm_age_ms:5,
            vx_mmps:0,w_mradps:0,left_pwm:0,right_pwm:0,left_cps:0,right_cps:0,err:0,drop:0}};
    c.window.top=c.window;
    switch(scenario){
      case 'wrong-origin':c.location.origin='http://localhost';break;
      case 'blur':c.focused=()=>false;break;
      case 'moving':c.latestTel.left_cps=20;break;
      case 'last-key':c.releaseZero=true;break;
      case 'nonzero':c.latestTel.left_pwm=1;break;
      case 'expired':c.latestTel.stm_age_ms=201;break;
      case 'old-frame':c.latestTelAt=0;break;
      case 'stm-stale':c.latestTel.stm_stale=true;break;
      case 'stm-boot':c.latestTel.boot_id=7;break;
      case 'disarmed':c.latestTel.state='DISARMED';break;
      case 'wrong-owner':c.offer.owner_session=8;break;
      case 'closed':c.connected=()=>false;break;
      case 'missing':c.latestTel=null;break;
      case 'motion':c.motion={};break;
      case 'wrong-session':c.session=2;break;
      case 'err':c.latestTel.err=1;break;
    }
    const ok=vm.runInNewContext(code+"\nendOneSocket('http://127.0.0.1',5,3)",c);
    assert.equal(ok,scenario==='normal',scenario);
    assert.equal(count,ok?1:0);
    checks++;
}
console.log(checks,'offline cases passed');
