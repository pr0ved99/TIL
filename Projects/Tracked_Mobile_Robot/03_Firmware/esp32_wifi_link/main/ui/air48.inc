static const char PAGE[] =
    "<!doctype html>\n"
    "<html lang=\"ko\"><meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none';connect-src 'self';style-src 'unsafe-inline';script-src 'unsafe-inline'\">\n"
#if TMR_AIR182_ENABLED
    "<title>AIR182 · 공중 오른쪽 후진</title>\n"
#elif TMR_GROUND181_ENABLED
    "<title>수동 우회전 · MAN181</title>\n"
#elif TMR_GROUND180_ENABLED
    "<title>지면 180 · M50 · 좌우 기동 듀티 측정</title>\n"
#elif TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
    "<style>\n"
    "*{box-sizing:border-box}body{background:#eff3f6;color:#163349;font:16px/1.5 system-ui,sans-serif;word-break:keep-all}\n"
    "main{width:min(96%,800px);margin:4vh auto}header{font-size:13px;font-weight:bold;color:#8c3e0b}\n"
    "h1{font-size:clamp(24px,4vw,32px);letter-spacing:-.04em;margin:8px 0 20px}\n"
    "article{background:white;border:1px solid #cfdee5;border-radius:14px;padding:20px;margin-bottom:14px}\n"
    "aside{background:#14334a;color:white;border-radius:14px;padding:20px}\n"
    ".row{display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:space-between}\n"
    "button,select{font:inherit;font-weight:650;padding:12px;border:1px solid #bacbd4;border-radius:10px;background:white;color:#15364d}\n"
    "button:disabled{opacity:.43}button:not(:disabled){cursor:pointer}#arm{background:#00695e;color:white;flex-grow:1}#stop{background:#b92e24;color:white;border:0}\n"
    "label{display:block;padding:12px 0}input{width:18px;height:18px;vertical-align:middle}output{font-size:20px;font-weight:bold;color:#97efe3}\n"
    "p{margin:12px 0}#meters{font-variant-numeric:tabular-nums}small{color:#4e6373}footer{padding-top:16px}\n"
    "</style>\n"
    "<main>\n"
#if TMR_AIR182_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 AIR182　 /　 AR1</header>\n"
#elif TMR_GROUND181_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 MAN181　 /　 GD4</header>\n"
#elif TMR_GROUND180_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 180　 /　 GD2 · M50</header>\n"
#elif TMR_GROUND179_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 179　 /　 GD1</header>\n"
#else
    "<header>TRACKED MOBILE ROBOT　 /　 C-48　 /　 AS1</header>\n"
#endif
#if TMR_AIR182_ENABLED
    "<h1>공중 시험 · 오른쪽만 후진</h1>\n"
#elif TMR_GROUND181_ENABLED
    "<h1>카펫 우회전 · 수동 듀티</h1>\n"
#elif TMR_GROUND180_ENABLED
    "<h1>우회전 방향 · 좌우 개별 기동 측정</h1>\n"
#elif TMR_GROUND179_ENABLED
    "<h1>제자리 우회전</h1>\n"
#else
    "<h1>공중 단측 전진</h1>\n"
#endif
#include "k1_panel.inc"
    "<article>\n"
#if TMR_AIR182_ENABLED
    "<div class=\"row\"><strong>왼쪽 0% 고정 · 오른쪽 후진</strong><small>12~20% · 속도 PI 꺼짐</small></div>\n"
#elif TMR_GROUND181_ENABLED
    "<div class=\"row\"><strong>왼쪽 전진 · 오른쪽 후진</strong><small>12~20% · 속도 PI 꺼짐</small></div>\n"
#elif TMR_GROUND180_ENABLED
    "<div class=\"row\"><strong>12 → 20% · 단계당 약 50 ms</strong><small>먼저 기동한 축은 0% 유지 · 1회</small></div>\n"
    "<p><strong>최대 500 ms · 역회전 자동 중단 없음</strong><br>새 KEEP을 기다리는 동안 기존 출력이 유지될 수 있습니다. 역방향 이동은 기동에 포함하지 않습니다.</p>\n"
#elif TMR_GROUND179_ENABLED
    "<div class=\"row\"><strong>출발 12% · PI 상한 10% · 최대 5초</strong><small>좌 +400 / 우 −400 CPS · 1회</small></div>\n"
#else
    "<div class=\"row\"><strong>고정 듀티 9% · 전진 5초</strong><small>한 번 기동할 때 한쪽만 시험</small></div>\n"
#endif
#if TMR_PIVOT_ENABLED
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 카펫 시험 구역을 비웠고 궤도 밖에서 즉시 차단할 수 있습니다.</label>\n"
#else
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 차체를 고정했고 두 궤도 주변이 비어 있습니다.</label>\n"
#endif
    "<div class=\"row\">\n"
#if TMR_AIR182_ENABLED
    "<select id=\"side\" aria-label=\"시험할 궤도\" autocomplete=\"off\"><option value=\"\">방향 확인</option><option value=\"R\">오른쪽만 후진</option></select>\n"
#elif TMR_PIVOT_ENABLED
    "<select id=\"side\" aria-label=\"방향 확인\" autocomplete=\"off\"><option value=\"\">방향 확인</option><option value=\"D\">왼쪽 전진 · 오른쪽 후진</option></select>\n"
#else
    "<select id=\"side\" aria-label=\"시험할 궤도\" autocomplete=\"off\"><option value=\"\">궤도 선택</option><option value=\"L\">왼쪽만</option><option value=\"R\">오른쪽만</option></select>\n"
#endif
    "<button id=\"arm\" disabled>준비</button>\n"
    "</div>\n"
#if TMR_AIR182_ENABLED
    "<p>S를 누르는 동안 오른쪽만 후진합니다. ↑·↓ 또는 버튼으로 1%p씩 바꿉니다. 무반응이어도 자동으로 멈추지 않습니다.</p>\n"
    "<div class=\"row\"><button id=\"less\" disabled>− 1%p ↓</button><strong id=\"request\" aria-live=\"polite\">요청 12%</strong><button id=\"more\" disabled>+ 1%p ↑</button></div>\n"
    "<p>S 놓기 · Space · 종료 버튼으로 중단합니다. 걸림·왼쪽 움직임·이상 발열 시 즉시 차단하세요.</p>\n"
#elif TMR_GROUND181_ENABLED
    "<p>D를 누르는 동안만 출력합니다. 적용값을 확인한 뒤 ↑·↓ 또는 버튼으로 양쪽을 1%p씩 조절하세요. 움직이지 않아도 현재 출력이 유지됩니다.</p>\n"
    "<div class=\"row\"><button id=\"less\" disabled>− 1%p ↓</button><strong id=\"request\" aria-live=\"polite\">요청 12%</strong><button id=\"more\" disabled>+ 1%p ↑</button></div>\n"
    "<p>종료는 D 놓기 · Space · 종료 버튼입니다. 걸림이나 이상 발열 시 즉시 차단하세요.</p>\n"
#elif TMR_GROUND180_ENABLED
    "<p>D를 유지하는 동안 먼저 기동한 쪽의 출력을 끄고 다른 쪽만 올립니다. 한쪽만 구동할 때 차체가 이동할 수 있습니다. 두 값 확인 또는 상한에서 종료합니다. 보호 조건이 걸리면 더 일찍 끝납니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#elif TMR_GROUND179_ENABLED
    "<p>준비 후 D를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#else
    "<p>준비 후 W를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#endif
    "<small>전류와 온도는 기록합니다. 과전류·과열 자동 차단 기능은 없습니다.</small>\n"
    "</article>\n"
    "<aside>\n"
#if TMR_MANUAL_ENABLED
    "<div class=\"row\"><output id=\"result\">상태 수신 대기</output><button id=\"stop\" disabled>종료 · Space</button></div>\n"
#else
    "<div class=\"row\"><output id=\"result\">상태 수신 대기</output><button id=\"stop\" disabled>중단 · Space</button></div>\n"
#endif
    "<p id=\"meters\">출력과 속도 대기</p>\n"
    "<div id=\"detail\">정지 회신 대기</div>\n"
    "</aside>\n"
    "<footer class=\"row\"><small id=\"hint\">종료 후 시험 기록을 저장할 수 있습니다.</small><button id=\"save\" disabled>JSON 저장</button></footer>\n"
    "</main>\n"
    "<script>\n"
    "'use strict';\n"
    "const get=id=>document.getElementById(id), arm=get('arm'), side=get('side'), air=get('air');\n"
    "const stop=get('stop'), result=get('result'), save=get('save'), now=()=>performance.now();\n"
    "const ws=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws');\n"
    "const positive=v=>Number.isInteger(v)&&v>0&&v<=0xffffffff;\n"
#if TMR_AIR182_ENABLED
    "const tags={R:'" TMR_AXIS_TAG "'};\n"
#elif TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
    "const tags={D:'" TMR_AXIS_TAG "'};\n"
#elif TMR_GROUND179_ENABLED
    "const tags={D:'G179D12040005S'};\n"
#else
    "const tags={L:'MXULF090050143',R:'MXURF090050167'};\n"
#endif
    "let view,epoch,at=0,prepared=0,held=false,live=false,ending=false,done=false;\n"
    "let q=0,awaiting=0,sentAt=0,begin=0,record=null,pressed=false,stopAt=0;\n"
    "air.checked=false;side.value='';\n"
    "function note(event,fields={}){\n"
    "  if(record)record.events.push({ms:Math.round(now()-begin),event,...fields});\n"
    "}\n"
#if TMR_MANUAL_ENABLED
    "let pct=12;\n"
    "function adjustable(){\n"
    "  return held&&live&&!done&&!ending&&view?.phase==='LINK'&&view.fresh===true&&\n"
#if TMR_AIR182_ENABLED
    "    now()-at<150&&view.left===0&&view.right===-10*pct;\n"
#else
    "    now()-at<150&&view.left===10*pct&&view.right===-10*pct;\n"
#endif
    "}\n"
    "function manual(){\n"
    "  const ok=adjustable();\n"
    "  get('less').disabled=!ok||pct===12;\n"
    "  get('more').disabled=!ok||pct===20;\n"
    "  get('request').textContent='요청 '+pct+'%';\n"
    "}\n"
    "function adjust(delta){\n"
    "  if(!adjustable()||pct+delta<12||pct+delta>20)return;\n"
    "  pct+=delta;note('set',{pct});manual();\n"
    "}\n"
    "get('more').onclick=e=>{if(e.isTrusted)adjust(1)};\n"
    "get('less').onclick=e=>{if(e.isTrusted)adjust(-1)};\n"
#endif
    "function ready(){\n"
    "  return view&&view.phase==='WAIT'&&view.drive===true&&view.fresh===true&&\n"
    "    view.owner===0&&view.ticket===0&&positive(view.boot)&&positive(view.session)&&\n"
    "    view.left===0&&view.right===0&&view.lc===0&&view.rc===0&&\n"
    "    (positive(view.k44)||view.wait44===true)&&now()-at<150;\n"
    "}\n"
    "function draw(){\n"
    "  arm.disabled=!!(done||prepared||live||pressed||!air.checked||!tags[side.value]||!ready());\n"
    "  if(!done&&!live&&!prepared)result.textContent=ready()?'전압과 통신 확인됨':'준비 잠금 · 전압과 통신 확인 중';\n"
    "}\n"
    "function finish(text){\n"
    "  if(done)return;\n"
    "  done=true;held=false;stop.disabled=true;arm.disabled=true;\n"
#if TMR_MANUAL_ENABLED
    "  manual();\n"
#endif
    "  result.textContent=text;\n"
    "  if(record){\n"
    "    note('end',{text});record.result=text;save.disabled=false;\n"
    "  }\n"
    "}\n"
    "function lost(){\n"
    "  finish(live?'연결 종료 · 정지 미확인':'연결 종료');\n"
    "  ws.close();\n"
    "}\n"
    "function send(op,suffix){\n"
    "  if(ws.readyState!==1||ws.bufferedAmount)return lost();\n"
    "  awaiting=++q;sentAt=now();\n"
    "  try{ws.send('BV,'+op+',b='+epoch.boot+',s='+epoch.session+',q='+q+suffix)}\n"
    "  catch{return lost()}\n"
    "  note('request',{op,q});\n"
    "}\n"
    "function cancel(why){\n"
    "  held=false;\n"
    "  if(done||ending)return;\n"
    "  if(!live){\n"
    "    prepared=0;air.disabled=side.disabled=false;stop.disabled=true;draw();return;\n"
    "  }\n"
    "  ending=true;stopAt=now();note('stop',{why});\n"
#if TMR_MANUAL_ENABLED
    "  record.stopInput=why;manual();\n"
#endif
    "  result.textContent='중단 요청 · 정지 확인 중';\n"
    "  send('RELEASE',',sel=1');\n"
    "}\n"
    "function start(){\n"
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44))return;\n"
    "  if(now()-at>=20)return;\n"
    "  begin=now();live=true;\n"
#if TMR_AIR182_ENABLED
    "  record={schema:182,profile:tags.R,liftedCheck:air.checked,mode:'AIR182',direction:'reverse',startPct:12,maxPct:20,pi:false,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND181_ENABLED
    "  record={schema:181,profile:tags.D,surfaceCheck:air.checked,mode:'MAN181',startPct:12,maxPct:20,pi:false,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND180_ENABLED
    "  record={schema:180,profile:tags.D,cutOnHit:true,surface:'carpet',levelsPm:[120,130,140,150,160,170,180,190,200],halfMs:25,minCount:5,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND179_ENABLED
    "  record={schema:179,profile:tags.D,surface:'carpet',goal:[400,-400],start:[120,-120],utc:new Date().toISOString(),...epoch,events:[]};\n"
#else
    "  record={schema:48,utc:new Date().toISOString(),...epoch,events:[]};\n"
#endif
    "  result.textContent='시험 요청 전송';\n"
#if TMR_AIR182_ENABLED
    "  send('AR1_S',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND181_ENABLED
    "  send('GD4_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND180_ENABLED
    "  send('GD2_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND179_ENABLED
    "  send('GD1_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#else
    "  send('AS1_W',',k='+view.k44+',p='+tags[epoch.side]);\n"
#endif
    "}\n"
    "arm.onclick=()=>{\n"
    "  if(arm.disabled||!air.checked||!tags[side.value]||pressed||!ready())return;\n"
    "  epoch={boot:view.boot,session:view.session,side:side.value};\n"
    "  air.disabled=side.disabled=arm.disabled=true;stop.disabled=false;prepared=now()+5000;\n"
#if TMR_AIR182_ENABLED
    "  result.textContent='오른쪽 후진 · S 입력 대기';\n"
#elif TMR_PIVOT_ENABLED
    "  result.textContent='우회전 선택 · D 입력 대기';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 선택 · W 입력 대기';\n"
#endif
    "};\n"
    "stop.onclick=()=>cancel('button');air.onchange=side.onchange=draw;\n"
    "window.addEventListener('keydown',e=>{\n"
    "  if(e.code==='Space'){e.preventDefault();cancel('space');return}\n"
#if TMR_MANUAL_ENABLED
    "  if(e.code==='ArrowUp'||e.code==='ArrowDown'){\n"
    "    if(!live||!held)return;\n"
    "    e.preventDefault();\n"
    "    if(e.isTrusted&&!e.repeat&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.shiftKey)\n"
    "      adjust(e.code==='ArrowUp'?1:-1);\n"
    "    return;\n"
    "  }\n"
#endif
#if TMR_AIR182_ENABLED
    "  if(!e.isTrusted||e.code!=='KeyS'||e.repeat||pressed)return;\n"
#elif TMR_PIVOT_ENABLED
    "  if(!e.isTrusted||e.code!=='KeyD'||e.repeat||pressed)return;\n"
#else
    "  if(!e.isTrusted||e.code!=='KeyW'||e.repeat||pressed)return;\n"
#endif
    "  pressed=true;\n"
    "  if(e.ctrlKey||e.altKey||e.shiftKey||e.metaKey||document.hidden||\n"
    "     !document.hasFocus()||!prepared||now()>=prepared||!ready()||live||done)return draw();\n"
    "  held=true;start();\n"
    "});\n"
    "window.addEventListener('keyup',e=>{\n"
#if TMR_AIR182_ENABLED
    "  if(e.code==='KeyS'){pressed=false;cancel('keyup');draw()}\n"
#elif TMR_PIVOT_ENABLED
    "  if(e.code==='KeyD'){pressed=false;cancel('keyup');draw()}\n"
#else
    "  if(e.code==='KeyW'){pressed=false;cancel('keyup');draw()}\n"
#endif
    "});\n"
    "window.addEventListener('blur',()=>cancel('blur'));\n"
    "document.addEventListener('visibilitychange',()=>{if(document.hidden)cancel('hidden')});\n"
    "window.addEventListener('pagehide',()=>{cancel('pagehide');ws.close()});\n"
    "ws.onopen=()=>ws.send('HELLO');ws.onclose=ws.onerror=lost;\n"
    "function tick(){\n"
    "  if(done)return;\n"
    "  if(ending){if(now()-stopAt>=1200)finish('정지 미확인');return}\n"
    "  if(live){\n"
    "    if(!held||!air.checked||side.value!==epoch.side||document.hidden||!document.hasFocus()||\n"
#if TMR_MANUAL_ENABLED
    "       now()-at>=200||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
#else
    "       now()-at>=200||now()-begin>=8500||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
#endif
    "  }else if(prepared&&(!ready()||now()>=prepared))cancel('expired');\n"
    "  else if(!prepared)draw();\n"
    "}\n"
    "setInterval(tick,25);\n"
    "ws.onmessage=e=>{\n"
    "  let x;\n"
    "  try{x=JSON.parse(e.data)}catch{return lost()}\n"
    "  if(!x||typeof x!=='object')return lost();\n"
    "  if(x.source==='STM_UART'||x.source==='ESP_ONLY'){k1Panel.update(x);return}\n"
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
#if TMR_AIR182_ENABLED
    "  if(x.kind==='pv_state'&&(x.ar1!==true||x.gd4||x.gd3||x.gd2m||x.gd2z||x.gd2||x.gd1))return lost();\n"
#elif TMR_GROUND181_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd4!==true||x.gd3||x.gd2m||x.gd2z||x.gd2||x.gd1))return lost();\n"
#elif TMR_GROUND180_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd2m!==true||x.gd2z===true||x.gd2===true||x.gd1===true))return lost();\n"
#elif TMR_GROUND179_ENABLED
    "  if(x.kind==='pv_state'&&x.gd1!==true)return lost();\n"
#endif
    "  tick();\n"
    "  if((prepared||live)&&(x.boot!==epoch.boot||x.session!==epoch.session))return lost();\n"
    "  if(x.kind==='pv_ack'){\n"
    "    if(!live)return;\n"
    "    note('ack',{q:x.q,accepted:x.accepted});\n"
    "    if(ending)return;\n"
    "    if(!awaiting||x.q!==awaiting||x.accepted!==true)return cancel('rejected');\n"
    "    awaiting=0;return;\n"
    "  }\n"
    "  at=now();view=x;\n"
#if TMR_MANUAL_ENABLED
    "  manual();\n"
    "  get('meters').textContent='STM32 적용　좌 '+x.left/10+'% / 우 '+x.right/10+'% · '+x.lc+' / '+x.rc+' CPS';\n"
#else
    "  get('meters').textContent='좌 / 우　'+x.left+' / '+x.right+' ‰　 ·　 '+x.lc+' / '+x.rc+' CPS';\n"
#endif
    "  if(!live){\n"
    "    if(prepared&&!ready())return cancel('inputs');\n"
    "    draw();start();return;\n"
    "  }\n"
    "  if(x.phase==='WAIT'&&awaiting===1)return;\n"
    "  if(x.drive!==true||x.owner!==epoch.session||x.sel!==1||x.ticket!==0||\n"
#if TMR_AIR182_ENABLED
    "      x.target!==2||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>4095)return lost();\n"
#elif TMR_GROUND181_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>4095)return lost();\n"
#elif TMR_PIVOT_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#else
    "      x.target!==(epoch.side==='L'?1:2)||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#endif
    "  note('state',x);\n"
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인');\n"
    "  if(x.phase==='LINK_STOP'){\n"
#if TMR_MANUAL_ENABLED
    "    held=false;manual();\n"
#endif
    "    if(!ending)stopAt=now();\n"
    "    ending=true;result.textContent='출력 종료 · 정지 확인 중';return;\n"
    "  }\n"
#if TMR_GROUND180_ENABLED
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_LIMIT'||x.phase==='LINK_ABORTED'){\n"
#else
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
#endif
    "    const p=x.proof47,u=v=>Number.isInteger(v)&&v>=0&&v<=0xffffffff;\n"
    "    if(!p||p.stage!==3||!positive(p.stm)||!positive(p.stop)||![p.ack,p.first,p.second].every(u)||\n"
    "       ((p.first-p.ack)>>>0)>=400||((p.second-p.first)>>>0)!==100||\n"
    "       x.left!==0||x.right!==0||x.lc!==0||x.rc!==0)return finish('정지 미확인');\n"
    "    get('detail').textContent='DISARM #'+p.stop+' · 회신과 정지 표본 2건 확인';\n"
#if TMR_MANUAL_ENABLED
    "    if(x.phase==='LINK_OK')return finish('예상 밖 종료 · 정지 확인');\n"
    "    if(x.reason==='released'&&record.stopInput){\n"
    "      const manualStop=['keyup','button','space'].includes(record.stopInput);\n"
    "      return finish((manualStop?'수동 종료':'중단 · '+record.stopInput)+' · 정지 확인');\n"
    "    }\n"
#elif TMR_GROUND180_ENABLED
    "    if(x.phase!=='LINK_ABORTED'){\n"
    "      if(!Array.isArray(x.hit)||x.hit.length!==2||!x.hit.every(i=>u(i)&&i<=record.levelsPm.length)||\n"
    "         (x.phase==='LINK_OK')!==x.hit.every(Boolean))return finish('측정값 오류 · 정지 확인');\n"
    "      const duty=x.hit.map(i=>i?record.levelsPm[i-1]/10:null);\n"
    "      record.hitPct=duty;\n"
    "      const fmt=v=>v===null?'미확인':v+'%';\n"
    "      return finish((x.phase==='LINK_OK'?'개별 기동 확인':'상한 도달')+' · 좌 '+fmt(duty[0])+' / 우 '+fmt(duty[1])+' · 정지 확인');\n"
    "    }\n"
#endif
    "    return finish(x.phase==='LINK_OK'?'완료 · 정지 확인':'중단 · 정지 확인 · '+x.reason);\n"
    "  }\n"
    "  if(x.phase!=='LINK'||!x.fresh)return cancel('state');\n"
    "  if(ending)return;\n"
#if TMR_AIR182_ENABLED
    "  result.textContent='오른쪽 후진 시험 · S 유지';\n"
#elif TMR_PIVOT_ENABLED
    "  result.textContent='우회전 시험 · D 유지';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 전진 시험 · W 유지';\n"
#endif
#if TMR_MANUAL_ENABLED
    "  get('detail').textContent=(adjustable()?'입력 가능':'적용 대기')+' · 엔코더 '+(x.counts?x.counts.join(' / '):'대기');\n"
#else
    "  get('detail').textContent='STM32 회신 '+x.echoes+'건';\n"
#endif
#if TMR_MANUAL_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75){\n"
#if TMR_AIR182_ENABLED
    "    note('hold',{pct});send('AR1_HOLD',',k='+x.k44+',sel=1,pct='+pct);\n"
#else
    "    note('hold',{pct});send('GD4_HOLD',',k='+x.k44+',sel=1,pct='+pct);\n"
#endif
    "  }\n"
#elif TMR_GROUND180_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD2_HOLD',',k='+x.k44+',sel=1');\n"
#elif TMR_GROUND179_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD1_HOLD',',k='+x.k44+',sel=1');\n"
#else
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('AS1_HOLD',',k='+x.k44+',sel=1');\n"
#endif
    "};\n"
    "save.onclick=()=>{\n"
    "  if(!done||!record)return;\n"
    "  const a=document.createElement('a');\n"
    "  a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));\n"
#if TMR_AIR182_ENABLED
    "  a.download='TMR_AIR182_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND181_ENABLED
    "  a.download='TMR_MAN181_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND180_ENABLED
    "  a.download='TMR_G180_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND179_ENABLED
    "  a.download='TMR_G179_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#else
    "  a.download='TMR_C48_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#endif
    "};\n"
    "</script></html>\n";
