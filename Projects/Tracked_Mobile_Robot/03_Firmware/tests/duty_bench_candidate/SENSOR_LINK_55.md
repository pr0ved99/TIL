# SENSOR-LINK 55 · ESP32에서 중단 결과를 확인하는 코드

[수정 대상 wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c) 한 파일에서 아래 세 곳만 바꾼다. **① → ② → ③** 순으로 바꾸면 54회차 원본의 줄 번호가 그대로 맞는다. 각 코드 블록 안의 내용만 옮긴다. 블록 앞뒤의 백틱 세 개는 제외한다. 두 번째 블록의 큰따옴표와 `\n`도 C 소스의 일부다. 세 곳을 다 바꾼 뒤 한 번 저장한다. 이 단계에서 빌드하거나 보드를 조작할 필요는 없다.

시험 종료 뒤에 도착한 유지·해제 요청을 ESP32가 거절할 수 있다. 기존 화면은 이 거절을 정지 보고보다 먼저 받으면 판정을 끝내고 뒤늦은 정지 보고를 무시했다. 아래 코드는 거절을 그대로 남기고 이번 시험에 관한 별도 정지 보고를 대조한다. 일반 거절을 성공으로 처리하면 잘못된 번호나 상태 이상을 숨길 수 있다.

## ① ESP32 응답 · 4159–4186행

`static esp_err_t pv_receive(httpd_req_t *req, ...)` **함수 전체**를 다음 블록으로 바꾼다. 마지막 줄은 `/* A queued selection can be revoked` 주석 직전의 닫는 중괄호다. 함수 선언만 있는 부분은 유지한다.

같은 기동·연결·시험 번호, 바로 다음 요청 번호를 확인한다. 유지 요청에는 ESP32가 이 탭에 발급한 유효한 티켓도 필요하다. 이미 끝난 시험이면 거절 응답에 완료 번호 또는 중단 번호를 붙인다. 그 값은 잠금을 풀기 전에 확정한다. 승인·재시작·제어 시간 연장은 없다.


```c
static esp_err_t pv_receive(httpd_req_t *req, wifi_ws_session_t *s, const uint8_t *data, size_t n)
{
    pv_message_t m={0};
    const bool parsed=pv_parse(data,n,&m);
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    /* An in-flight HOLD or RELEASE may reach a finished trial.
     * Report that ordering separately. Never grant it or refresh the lease. */
    const bool late=parsed && preview_owner.finished && !preview_owner.live &&
        (pv_public.phase==DP_PASS || pv_public.phase==DP_ABORTED) &&
        (m.op==PV_HOLD || m.op==PV_RELEASE) &&
        m.session==preview_owner.session && m.selection==preview_owner.selection &&
        m.boot==preview_owner.boot && preview_session_locked(s,m.boot,m.session,m.request) &&
        m.request==s->last_request_id+1U && (m.op==PV_RELEASE || pv_take_ticket_locked(s,&m));
    const uint32_t passed=late && pv_public.phase==DP_PASS ? m.selection : 0U;
    const uint32_t aborted=late && pv_public.phase==DP_ABORTED ? m.selection : 0U;
    const bool accepted=parsed && !late && pv_admit_locked(s,&m);
    if (!accepted) preview_closed_locked(s->id);
    xSemaphoreGive(s_stm_lock);
    char buf[192];
    const int len=snprintf(buf,sizeof buf,
        "{\"kind\":\"pv_ack\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"q\":%" PRIu32 ",\"accepted\":%s,\"finished_sel\":%" PRIu32
        ",\"aborted_sel\":%" PRIu32 "}",
        s_boot_id,s->id,m.request,accepted?"true":"false",passed,aborted);
    esp_err_t status=ESP_FAIL;
    if (len>0 && (size_t)len<sizeof buf) {
        httpd_ws_frame_t frame={.type=HTTPD_WS_TYPE_TEXT,.payload=(uint8_t *)buf,.len=(size_t)len};
        status=httpd_ws_send_frame(req,&frame);
    }
    if (status!=ESP_OK) wifi_control_closed(s->id);
    return status;
}
```

## ② 조종 화면 · 430–548행

`"  function end(title,hint){\n"` 줄부터 `"  function tick(){\n"` **바로 전 줄까지** 바꾼다. 기존 `tick()`은 남긴다.

조종 탭은 이번 시험의 중단 번호가 붙은 거절을 받으면 추가 유지 요청을 멈춘다. 별도의 `ABORTED` 상태에서 대상 궤도와 단계, 요청 듀티, 양쪽 출력·속도 0을 대조한다. 직전 상태와 최종 응답 대기 시간은 각각 150 ms 미만이어야 한다. 이미 보낸 유지 요청 바로 뒤에 해제 요청까지 거절돼도 처음 시작한 대기 시간을 연장하지 않는다. 근거가 부족하면 다음 시험 버튼을 숨긴다. 종료 후 ‘마지막 통신 기록 보기’에는 이 탭의 시각과 요청·응답·상태 변화가 최대 20줄 남는다. 새로고침하면 사라진다.

```c
    "  // Keep only the last 20 events in this tab. Never record tickets or key events.\n"
    "  const events=[];\n"
    "  let lastPhase='',logView=null;\n"
    "  function record(text){\n"
    "    events.push(Math.floor(now())+' ms  '+text);\n"
    "    if(events.length>20)events.shift();\n"
    "    if(logView)logView.textContent=events.join('\\n');\n"
    "  }\n"
    "  function observe(x){\n"
    "    if(!x || !selection)return;\n"
    "    const link=' boot='+x.boot+' session='+x.session;\n"
    "    if(x.kind==='pv_ack'){\n"
    "      record('ACK q='+x.q+' accepted='+x.accepted+' pass='+x.finished_sel+' abort='+x.aborted_sel+link);\n"
    "    }else if(x.kind==='pv_state' && x.phase!==lastPhase){\n"
    "      lastPhase=x.phase;\n"
    "      record(x.phase+' sel='+x.sel+' target='+x.target+' index='+x.index+' level='+x.level+\n"
    "        ' fresh='+x.fresh+' PWM='+x.left+'/'+x.right+' CPS='+x.lc+'/'+x.rc+' '+x.reason+' owner='+x.owner+link);\n"
    "    }\n"
    "  }\n"
    "  function end(title,hint,verified=false){\n"
    "    stage='done'; show(title,hint); controls();\n"
    "    record(title+' · '+hint);\n"
    "    const box=document.createElement('details');\n"
    "    const label=document.createElement('summary');\n"
    "    label.textContent='마지막 통신 기록 보기';\n"
    "    logView=document.createElement('pre');\n"
    "    logView.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px';\n"
    "    logView.textContent=events.join('\\n');\n"
    "    box.style.cssText='margin-top:16px;padding:12px;background:white;border-radius:12px';\n"
    "    label.style.cssText='cursor:pointer;color:#006e62;font-weight:700';\n"
    "    box.append(label,logView);\n"
    "    document.querySelector('main').append(box);\n"
    "    $('again').hidden=!(verified && state && ['ABORTED','PASS'].includes(state.phase) &&\n"
    "                         state.fresh && !state.left && !state.right && !state.lc && !state.rc);\n"
    "  }\n"
    "  function send(op,fields){\n"
    "    const q=++request;\n"
    "    if(op!=='RELEASE') pending=q;\n"
    "    try {\n"
    "      record('TX '+op+' q='+q+' sel='+selection);\n"
    "      port.send('BV,'+op+',b='+state.boot+',s='+state.session+',q='+q+fields);\n"
    "    } catch(e){lost()}\n"
    "  }\n"
    "  function release(cause){\n"
    "    if(stage==='primed'){stage='idle';show('준비 해제','새로 준비하면 다시 선택할 수 있어.');controls();return}\n"
    "    if(stage!=='running')return;\n"
    "    stage='stopping'; released=true; releasePending=true;\n"
    "    releaseCause=typeof cause==='string'?cause:'해제 요청';\n"
    "    show('해제 요청','정지 승인과 새 상태를 기다리고 있어.');controls();\n"
    "    send('RELEASE',',sel='+selection);\n"
    "  }\n"
    "  function lost(title='연결 종료'){\n"
    "    $('speed').textContent=$('pwm').textContent='— / —';\n"
    "    if(stage!=='done') end(title,(releaseCause?releaseCause+' · ':'')+'정지 미확인 · 자동 재개 없음');\n"
    "  }\n"
    "  function invalid(why='응답이 이번 회차와 일치하지 않아.'){\n"
    "    release();\n"
    "    if(stage!=='done')end('결과 미확인',why);\n"
    "  }\n"
    "  function receive(x){\n"
    "    try{observe(x)}catch{return invalid('응답 형식 오류')}\n"
    "    if(stage==='done') return;\n"
    "    if(!x || !uint(x.boot) || !uint(x.session) || !x.session) return invalid();\n"
    "    if(state && (x.boot!==state.boot || x.session!==state.session)) return lost();\n"
    "    if(x.kind==='pv_ack'){\n"
    "      const regular=pending!==0 && x.q===pending;\n"
    "      const stop=releasePending && x.q===request;\n"
    "      if(!state || !uint(x.q) || (!regular && !stop))return invalid('응답 번호 불일치');\n"
    "      if(lateReply==='ABORT'){\n"
    "        // A RELEASE sent behind a late HOLD is refused by the closed session.\n"
    "        // Consume only that matching refusal. Never extend the original deadline.\n"
    "        if(!stop || x.accepted!==false || x.finished_sel!==0 || x.aborted_sel!==0 ||\n"
    "           now()-finalAt>=150 || now()-last>=150)return invalid();\n"
    "        releasePending=false;\n"
    "        return;\n"
    "      }\n"
    "      if(x.aborted_sel!==undefined && x.aborted_sel!==0){\n"
    "        // A late refusal never confirms a stop. Await the owner's separate status.\n"
    "        if(x.accepted!==false || x.finished_sel!==0 || x.aborted_sel!==selection ||\n"
    "           !confirmed || !seen || finalAt!==null || !fresh() ||\n"
    "           !['RUNNING','STOPPING'].includes(state.phase) || state.sel!==selection ||\n"
    "           state.owner!==state.session || state.target!==picked.target)return invalid();\n"
    "        lateReply='ABORT'; finalAt=now(); stage='finishing'; controls();\n"
    "        show('중단 결과 확인 중','이번 회차의 정지 상태를 기다리고 있어.');\n"
    "      }else if(x.accepted===false && x.finished_sel===selection && confirmed &&\n"
    "         seen===total(picked) && state.level===0 && state.sel===selection &&\n"
    "         state.owner===state.session){\n"
    "        // A refusal after completion is not an ACK. Require a separate fresh PASS.\n"
    "        lateReply=stop?'RELEASE':'HOLD';\n"
    "        stage='finishing'; controls();\n"
    "        if(finalAt===null)finalAt=now();\n"
    "      }else if(x.accepted!==true || (x.finished_sel!==undefined && x.finished_sel!==0)){\n"
    "        return invalid('요청 거절 또는 응답 형식 오류');\n"
    "      }\n"
    "      if(regular){pending=0;if(x.q===selection)confirmed=true}\n"
    "      if(stop)releasePending=false;\n"
    "      return;\n"
    "    }\n"
    "    if(x.kind!=='pv_state' || !uint(x.ticket) || !uint(x.sel) || !uint(x.owner) ||\n"
    "       !Number.isInteger(x.proposed) || typeof x.fresh!=='boolean' ||\n"
    "       !Number.isInteger(x.lc) || !Number.isInteger(x.rc) || !Number.isInteger(x.left) || !Number.isInteger(x.right))return invalid();\n"
    "    // A suspended tab can resume with stale events already in its queue.\n"
    "    // Check the previous deadline before a new packet can refresh it.\n"
    "    if(state && (lateReply==='ABORT' || x.phase==='ABORTED') && now()-last>=150)\n"
    "      return invalid('중단 상태 수신 지연');\n"
    "    if(state && now()-last>=150){\n"
    "      tick();\n"
    "      if(stage==='done')return;\n"
    "    }\n"
    "    // A pre-SELECT READY may be in flight. It grants no lease and cannot refresh last.\n"
    "    if(stage==='running' && !confirmed && selection && pending===selection &&\n"
    "       state.phase==='READY' && x.phase==='READY' && x.fresh && x.ticket>lastTicket &&\n"
    "       x.owner===0 && x.sel===0 && x.index===0 && x.level===0 && x.proposed===0 &&\n"
    "       x.reason==='' && x.sides===0 && !x.left && !x.right && !x.lc && !x.rc)return;\n"
    "    state=x; last=now();\n"
    "    $('speed').textContent=x.fresh?x.lc+' / '+x.rc:'— / —';\n"
    "    $('pwm').textContent=x.fresh?x.left+'‰ / '+x.right+'‰':'— / —';\n"
    "    if(!selection){\n"
    "      if(!['WAIT','READY'].includes(x.phase)) return end('회차 잠김','이미 시작된 회차야. 이 창에서는 이어서 실행하지 않아.');\n"
    "      if(x.phase!=='READY' || !fresh() || !x.ticket){\n"
    "        if(stage==='primed')release();\n"
    "        show('상태 대기','새 정지 표본을 기다리고 있어.');\n"
    "      }else if(stage==='idle')show('준비 가능','조건을 고르고 시험 준비를 눌러 줘.');\n"
    "      controls();return;\n"
    "    }\n"
    "    if(x.owner!==state.session || x.sel!==selection) return invalid();\n"
    "    if(x.target!==picked.target)return invalid('구동할 궤도가 선택과 달라.');\n"
    "    if(x.phase==='UNCONFIRMED'){\n"
    "      const why=['stopped','no_start','reverse','motion_unknown','idle_moved'].includes(x.reason)\n"
    "        ? abortHint(x)+' · ' : '';\n"
    "      return end('정지 미확인',why+'정지 근거 부족 · 재시도 금지');\n"
    "    }\n"
    "    if(finalAt!==null && (now()-finalAt>=150 || x.phase!==(lateReply==='ABORT'?'ABORTED':'PASS')))\n"
    "      return invalid('완료 응답 지연 또는 상태 변경');\n"
    "    if(x.phase==='CANCELLED')return end('시작 취소','시험 명령이 나가기 전에 취소됐어.');\n"
    "    if(x.phase==='ABORTED' && (!fresh() || x.ticket!==0 || x.proposed!==0 ||\n"
    "       !uint(x.sides) || x.sides>3 || typeof x.reason!=='string' || !x.reason || !progress(x)))\n"
    "      return invalid('중단 시점의 진행 또는 정지 상태 미확인');\n"
    "    if(x.phase==='PASS' && !fresh())return invalid('완료 시점의 출력 또는 정지 상태 미확인');\n"
    "    if(!fresh()){release('상태 또는 출력 확인 실패');return}\n"
    "    if(x.phase==='ABORTED'){\n"
    "      if(picked.seek && x.reason==='no_start' && x.index===total(picked) &&\n"
    "         x.miss==='1fffffffffffffff')\n"
    "        return end('전 구간 미출발 · 정지 확인','61개 단계를 모두 기록했어. 회전이 확인된 단계는 없어.',true);\n"
    "      return end('중단 · 정지 확인',abortHint(x),true);\n"
    "    }\n"
    "    if(!progress(x))return invalid();\n"
    "    if(x.phase==='PASS'){\n"
    "      if(!confirmed || x.proposed!==picked.value || x.reason!=='' || x.sides!==0 ||\n"
    "         x.ticket!==0 || (released && !releasePending && lateReply!=='RELEASE'))return invalid('완료 조건 불일치');\n"
    "      if(pending || releasePending){\n"
    "        // PASS arrived first. No more HOLDs. A missing response cannot yield success.\n"
    "        if(finalAt===null)finalAt=now();\n"
    "        stage='finishing'; controls();\n"
    "        return show('마지막 응답 확인 중','출력 0 · 이번 회차의 응답을 대조하고 있어.');\n"
    "      }\n"
    "      if(!picked.seek)$('value').textContent=signed(x.proposed);\n"
    "      if(lateReply)return end('보드 완료 · 정지 확인',\n"
    "          (lateReply==='RELEASE'?'해제':'마지막 유지')+' 요청은 시험 종료 후 도착했어. 재실행하지 마.',true);\n"
    "      return end('시험 완료 · 정지 확인','이제 키를 놓아도 돼. 이번 회차는 끝났어.',true);\n"
    "    }\n"
    "    if(!['RUNNING','STOPPING'].includes(x.phase) || x.proposed!==0)return invalid();\n"
    "    if(stage==='running'){\n"
    "      if(x.phase==='STOPPING')show('정지 확인 중','결과가 나올 때까지 '+picked.key+' 키를 유지해 줘.');\n"
    "      if(now()-start>=deadline())return release('시험 시간 초과');\n"
    "      if(now()-lastKey>=1200)return release('키 반복 끊김');\n"
    "      if(!document.hasFocus() || document.hidden)return release('창 전환');\n"
    "      if(confirmed && !pending && x.ticket>lastTicket && now()-lastHold>=80){\n"
    "        lastTicket=x.ticket;lastHold=now();\n"
    "        send('HOLD',',k='+x.ticket+',sel='+selection);\n"
    "      }\n"
    "    }\n"
    "  }\n"
```

## ③ 버전 표시 · 288행

`SENSOR-LINK 54`가 있는 `<header>` 한 줄만 바꾼다.

```c
    "<header><span>TMR　/　SENSOR-LINK 55</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
```

## 저장 후 확인 기준

저장한 파일을 다시 읽어 세 곳만 교체됐는지 대조한다. PC 재생에서 정상 완료와 중단은 서로 구분돼야 한다. 유효한 중단 상태가 오면 ‘중단 · 정지 확인’, 정지 근거가 부족하면 ‘정지 미확인’이나 ‘결과 미확인’으로 남아야 한다. 일반 거절, 번호 불일치, 시간 초과에서는 시험이 다시 시작되면 안 된다.

PC 검사는 보드에 올라간 화면이나 전기적인 정지를 확인하지 않는다. 기존 STM32, 출력 상한 100‰, 정지 조건은 유지한다.
