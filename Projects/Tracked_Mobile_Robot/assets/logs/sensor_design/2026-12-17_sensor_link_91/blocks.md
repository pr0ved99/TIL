# SENSOR-LINK-91 · 수정 위치와 검증한 코드

PC 검증 후보이며 실제 보드 소스에는 미반영이다. [동작과 시험 결과](README.md)를 먼저 확인한다. 번호는 87회차까지 반영된 원본 기준이다. 파일별로 아래에서 위 순으로 배열해 앞쪽 줄 번호를 유지했다. 표시한 첫 줄과 끝 줄을 모두 포함해 해당 범위만 교체한다. 두 파일 모두 반영한 뒤 저장본 대조가 필요하다. 빌드와 실물 검증은 별도다.

## uart_mvp_protocol.c

[수정 대상 원본](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)

### 1568~1575행

preview_poll에서 유지 요청과 실제 두 출력을 확인한다. 정지 경로는 기존대로 우선 처리한다.

```c
        if (value!=old) {
            if (!value) motor_output_stop_all();
            else if ((preview.pair91 && (preview.seq <= preview.arm + 2U ||
                      value != 90 * left91(preview.pair91))) ||
                     value < -100 || value > 100 || !preview_live(HAL_GetTick()) ||
                     motor_output_set_signed(duty_output(next.plan.target,0,value),
                                             right91(duty_output(next.plan.target,1,value)))!=HAL_OK) {
                bench_fault(DUTY_OUTPUT,0U,now);
                return;
            }
```

### 1511~1521행

preview_intercept가 현재 회차와 다른 방향, 번호, 시험 종류를 거부한다.

```c
    duty_msg_t m;

    int goal = 0;
    unsigned pair = 0;
    char mode = 0;
    const char *body;
    if (len >= 2 && !memcmp(line, "B1", 2)) {
        pair = len > 5 && line[4] == ',' ? parse91(line + 2) : 0;
        body = pair ? line + 5 : NULL;
    } else {
        body = prefix69(line, &goal, &mode);
    }
    size_t skip = body ? (size_t)(body-line) : len;
    bool decoded = body && skip < len &&
        (duty_uart_parse(body, len-skip, &m) ||
         (pair == preview.pair91 && goal == tag69 && mode == mode70 &&
          bench_echo(body,len-skip,&m)));
    if (decoded && (m.type == DUTY_MSG_SELECT ||
        (pair == preview.pair91 && goal == tag69 && mode == mode70)) &&
        preview_message(&m, now, goal, mode, pair)) return true;
```

### 1416~1451행

preview_message에서 선택 시 방향을 저장하고 양쪽 90‰ 한 단계만 허용한다.

```c
static bool preview_message(const duty_msg_t *m, uint32_t now, int goal, char mode, unsigned pair)
{
    if (m->type == DUTY_MSG_SELECT) {
        /* 선택만으로 ARM을 실행하지 않는다. seq 순환은 허용하지 않는다. */
        /* A new run requires a fresh SELECT after an explicit stop. */
        if (preview.phase==PREVIEW_CLOSED && s_state==ROBOT_DISARMED &&
            s_reason==ROBOT_REASON_DISARM && m->seq>s_last_seq &&
            s_encoder_sample.valid && !s_left_cps && !s_right_cps && preview_ready())
            memset(&preview,0,sizeof preview);
        if (preview.phase != PREVIEW_IDLE || s_state != ROBOT_DISARMED ||
            !preview_ready() || m->seq > UINT32_MAX - 4U ||
            m->arm_seq != m->seq + 1U) return false;
        preview.pair91 = pair;
        tag69 = goal;
        mode70 = mode;
        reports69 = 0;
        speed = (speed68_t){.enabled=goal!=0, .ctl={.mode=mode}, .target=goal, .arm=m->arm_seq};
        bench_index=0;
        quiet_sent=quiet_echoed=false;
        preview.phase = PREVIEW_WAIT_ARM;
        preview.arm = m->arm_seq;
        preview.seq = m->seq;
        preview.selected_ms = now;
        preview.errors = s_error_count;
        preview.drops = ring_buffer_dropped(&s_rx_rb);
        ack69(m->seq, "DUTY_LIFTED");
        return true;
    }

    duty_input_t in = preview_input(now);
    if (!in.permitted || !in.valid || m->arm_seq != preview.arm ||
        preview.seq == UINT32_MAX || m->seq != preview.seq + 1U) return false;
    if (m->type == DUTY_MSG_START && preview.phase == PREVIEW_WAIT_START) {
        in.last_cmd_ms = now;
        if (pair && (speed.enabled || m->plan.target != DUTY_BOTH ||
            m->plan.mode != DUTY_DOWN || m->plan.direction != left91(pair) ||
            m->plan.low != 90U || m->plan.high != 90U || m->plan.step != 1U)) return false;
        if (!speed_plan_ok(m)) return false;
        if (!duty_trial_begin(&preview.trial, &m->plan, 100U, &in, now)) return false;
        preview.phase = PREVIEW_WAIT_KEEP;
```

### 1075~1095행

reply69와 ack69가 승인한 방향을 되돌려 준다. 일반 ARM, 영점 확인, DISARM 형식은 유지한다.

```c
static void reply69(const char *fmt, ...)
{
    char text[160];
    va_list args;
    va_start(args, fmt);
    int n = vsnprintf(text, sizeof text, fmt, args);
    va_end(args);
    if (n <= 0 || (size_t)n >= sizeof text) {
        uart_tx_force_safe();
        return;
    }
    if (preview.pair91) uart_sendf("B1%s,%s", tracks91(preview.pair91), text);
    else if (tag69) uart_sendf("%c,5,%d,%u,%s", mode70, tag69, reports69, text);
    else uart_sendf("%s", text);
}

static void ack69(uint32_t seq, const char *type)
{
    if ((!tag69 && !preview.pair91) || !strcmp(type, "CMD")) send_ack(seq, type);
    else reply69("ACK,seq=%lu,type=%s,t_ms=%lu\n",
                (unsigned long)seq, type, (unsigned long)HAL_GetTick());
}
```

### 1002~1015행

preview_input에서 기존 회전 검사를 위해 오른쪽 비교값의 방향만 맞춘다. 원본 센서 보고는 보존한다.

```c
static duty_input_t preview_input(uint32_t now)
{
    const motor_output_applied_t out = motor_output_get_applied();
    duty_input_t sample = {
        .count = {s_encoder_sample.left_count, s_encoder_sample.right_count},
        .cps = {s_left_cps, s_right_cps},
        .applied = {out.left_signed_permille, out.right_signed_permille},
        .sample_ms = s_encoder_sample.sample_ms, .arm_seq = s_encoder_sample.arm_seq,
        .last_cmd_ms = s_last_cmd_ms,
        .valid = s_encoder_sample.valid && s_encoder_sample.arm_valid &&
                 s_encoder_sample.arm_seq == preview.arm,
        .permitted = preview_live(now)
    };
    /* Keep TEL physical. Only the private comparison sample uses the left axis. */
    if (opposite91(preview.pair91)) {
        if (sample.count[1] == INT64_MIN || sample.cps[1] == INT32_MIN ||
            sample.applied[1] < -90 || sample.applied[1] > 90) {
            sample.valid = false;
        } else {
            sample.count[1] = -sample.count[1];
            sample.cps[1] = -sample.cps[1];
            sample.applied[1] = right91(sample.applied[1]);
        }
    }
    return sample;
}
```

### 961~965행

expected68에서 실제 오른쪽 출력 부호까지 대조한다.

```c
static inline int16_t expected68(const duty_trial_t *t, const speed68_t *s, unsigned side)
{
    if (s->tracking) return s->loop.result.pm[side];
    int16_t level = duty_output(t->plan.target, side, t->request);
    return side == 1U ? right91(level) : level;
}
```

### 926~932행

preview에 좌우 방향을 함께 저장하고 네 가지 조합만 해석한다.

```c
static struct {
    preview_phase_t phase;
    uint32_t arm, seq, selected_ms, errors, drops;
    duty_trial_t trial;
    unsigned pair91;
} preview;

/* One fixed 90 permille, one-second lifted trial. First letter is left. */
static const char *tracks91(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR"};
    return id < 5U ? allowed[id] : "";
}

static unsigned parse91(const char *text)
{
    for (unsigned i = 1; i <= 4; ++i)
        if (!strncmp(text, tracks91(i), 2)) return i;
    return 0;
}

static bool opposite91(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left91(unsigned id)
{
    return id == 1U || id == 4U ? 1 : -1;
}

static int16_t right91(int16_t level)
{
    return opposite91(preview.pair91) ? (int16_t)-level : level;
}
/* 첫 적용값을 최종 결과 프레임과 대조한다. */
static volatile int16_t preview_first_permille;
```

## wifi_link_main.c

[수정 대상 원본](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c)

### 4638~4639행

pv_snapshot이 현재 방향을 화면에 알려 준다.

```c
        t->left_pwm,t->right_pwm,t->left_cps,t->right_cps);
    if (preview_owner.plan.pair91 && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"tracks\":\"%s\"}",tracks91(preview_owner.plan.pair91));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (preview_owner.plan.speed_cps && len>0 && (size_t)len<size) {
```

### 4524~4527행

pv_admit_locked에서 다른 방향으로 보낸 유지 요청을 거부한다.

```c
    if (m->op==PV_SELECT)
        return preview_select_locked(s,m->boot,m->session,m->request,m->plan);
    if (m->plan.pair91 != preview_owner.plan.pair91) return false;
    return preview_hold_locked(s,m->boot,m->session,m->selection,m->request);
}
```

### 4475~4479행

유지 요청에 포함된 방향을 해석하고 불필요한 꼬리 문자는 거부한다.

```c
        if (!dp_search_valid(msg.plan)) return false;
    } else if (!pv_number(&p,",sel=",&msg.selection) || !msg.selection) return false;
    if (msg.op == PV_HOLD && pv_take(&p,",tracks=")) {
        msg.plan.pair91 = parse91(p);
        if (!msg.plan.pair91) return false;
        p += 2;
    }
    if (*p) return false;
    *out=msg;
    return true;
```

### 4431~4443행

pv_parse에서 양쪽 방향 시험을 구분한다. 사용자가 보낸 크기나 시간은 받지 않는다.

```c
    bool speed = pv_take(&p,"BV,SPEED5");
    bool pair = !speed && pv_take(&p,"BV,PAIR1");
    if (pair || speed || pv_take(&p,"BV,SELECT")) msg.op=PV_SELECT;
    else if (pv_take(&p,"BV,LEFT")) {msg.op=PV_SELECT; msg.plan.target=DP_LEFT;}
    else if (pv_take(&p,"BV,RIGHT")) {msg.op=PV_SELECT; msg.plan.target=DP_RIGHT;}
    else if (pv_take(&p,"BV,HOLD")) msg.op=PV_HOLD;
    else if (pv_take(&p,"BV,RELEASE")) msg.op=PV_RELEASE;
    else return false;
    if (!pv_number(&p,",b=",&msg.boot) || !pv_number(&p,",s=",&msg.session) ||
        !pv_number(&p,",q=",&msg.request) || !msg.request || !msg.session) return false;
    if (msg.op != PV_RELEASE && (!pv_number(&p,",k=",&msg.ticket) || !msg.ticket)) return false;
    if (pair) {
        if (!pv_take(&p,",tracks=")) return false;
        unsigned id = parse91(p);
        if (!id) return false;
        p += 2;
        msg.plan = (dp_plan_t){.mode=DP_DOWN, .direction=left91(id), .pair91=id,
                              .target=DP_BOTH, .low=90U, .high=90U, .step=1U};
    } else if (speed) {
        int dir;
        uint32_t goal, start;
```

### 4268~4276행

dp_output_matches에서 오른쪽의 실제 출력 방향을 확인한다.

```c
static bool dp_output_matches(const stm_telemetry_t *t, int level)
{
    switch (dp.plan.target) {
    case DP_LEFT: return t->left_pwm==level && !t->right_pwm && !t->right_cps;
    case DP_RIGHT: return t->right_pwm==level && !t->left_pwm && !t->left_cps;
    case DP_BOTH: return t->left_pwm == level &&
                         t->right_pwm == (opposite91(dp.plan.pair91) ? -level : level);
    default: return false;
    }
}
```

### 4198~4203행

dp_reply에서 거절과 방향 불일치를 구분하고 일치할 때만 다음 단계로 넘어간다.

```c
    if ((dp.plan.speed_cps || dp.plan.pair91) && !strncmp(line,"ERR,",4)) {
        dp_cancel("stm_rejected");
        return;
    }
    if (dp.plan.pair91 && dp.phase != DP_ARM && dp.phase != DP_ZERO &&
        dp.phase < DP_STOP) {
        if (strncmp(line, "B1", 2) || parse91(line + 2) != dp.plan.pair91 || line[4] != ',') {
            dp_cancel("pair_mismatch");
            return;
        }
        line += 5;
    }
    line = unwrap69(line);
    if (!line) {
```

### 4104~4106행

dp_step에서 선택, 시작, 유지 요청에 같은 방향을 붙인다. 정지 요청은 기존 형식을 쓴다.

```c
    }
    if (dp.plan.pair91 && (dp.phase==DP_SELECT || dp.phase==DP_START ||
        dp.phase==DP_KEEP1 || dp.phase==DP_KEEP2) && n>0 && (size_t)n<sizeof line) {
        char body[sizeof line];
        memcpy(body, line, (size_t)n + 1U);
        n = snprintf(line, sizeof line, "B1%s,%s", tracks91(dp.plan.pair91), body);
    }
    dp.sent_at = now;
    dp.waiting = true;
```

### 3757~3769행

dp_search_valid와 방향 해석 함수가 허용한 네 방향과 고정 조건을 검사한다.

```c
#endif
/* One fixed 90 permille, one-second lifted trial. First letter is left. */
static const char *tracks91(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR"};
    return id < 5U ? allowed[id] : "";
}

static unsigned parse91(const char *text)
{
    for (unsigned i = 1; i <= 4; ++i)
        if (!strncmp(text, tracks91(i), 2)) return i;
    return 0;
}

static bool opposite91(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left91(unsigned id)
{
    return id == 1U || id == 4U ? 1 : -1;
}

static bool dp_search_valid(dp_plan_t plan)
{
    if (plan.pair91)
        return plan.pair91 <= 4U && !plan.speed_cps && !plan.ctl && plan.mode == DP_DOWN &&
               plan.target == DP_BOTH && plan.direction == left91(plan.pair91) &&
               plan.low == 90U && plan.high == 90U && plan.step == 1U;
    if (plan.speed_cps)
        return name70(plan.ctl) && target69(plan.speed_cps) && plan.mode==DP_DOWN && plan.target==DP_BOTH &&
            plan.direction==(plan.speed_cps>0 ? 1 : -1) &&
            plan.low==((plan.speed_cps==300 || plan.speed_cps==320) ? 90U : 70U) &&
            plan.high==plan.low && plan.step==1;
    return !dp_seeking(plan.mode) ||
           ((plan.target==DP_LEFT || plan.target==DP_RIGHT) && plan.direction==-1 &&
            plan.low==40U && plan.high==100U && plan.step==1U);
}

```

### 1835~1842행

dp_plan_t에 방향 조합을 담는다. 0은 기존 시험이다.

```c
typedef struct {
    dp_mode_t mode;
    dp_target_t target;
    int direction;
    uint16_t low, high, step; /* 1 = 0.1 percentage point */
    int speed_cps;
    char ctl;
    unsigned pair91;
} dp_plan_t;
```

### 717~718행

일치하는 키를 누른 경우 전용 요청을 한 번 보낸다.

```c
    "    const p=picked;\n"
    "    if(p.tracks){\n"
    "      send('PAIR1',',k='+state.ticket+',tracks='+p.tracks);\n"
    "      return;\n"
    "    }\n"
    "    if(p.ctl){\n"
```

### 670~675행

양쪽 방향 시험에서는 다른 모드의 설정을 숨긴다.

```c
    "    const speed=$('test').value==='speed';\n"
    "    $('speedFields').hidden=$('comparison').hidden=!speed;\n"
    "    $('ctl').disabled=$('goal').disabled=!speed;\n"
    "    const pair=$('test').value==='pair';\n"
    "    $('pairFields').hidden=$('tracks').disabled=!pair;\n"
    "    if(!pair)$('tracks').value='';\n"
    "    $('dir').parentElement.hidden=pair;\n"
    "    $('target').parentElement.hidden=$('mode').parentElement.hidden=speed || pair;\n"
    "    $('lo').closest('.row').hidden=speed || pair;\n"
    "    if(pair){\n"
    "      $('seekNote').hidden=$('seekLog').hidden=true;\n"
    "      $('stepTitle').textContent='왼쪽 / 오른쪽 요청';\n"
    "      $('valueTitle').textContent='완료한 좌우 듀티';\n"
    "      controls();\n"
    "      return;\n"
    "    }\n"
    "    if(speed){\n"
```

### 631~645행

완료한 좌우 듀티를 표시하고 유지 요청에 방향을 포함한다.

```c
    "      if(!picked.seek)$('value').textContent=signed(x.proposed)+(picked.tracks?' / '+signed(picked.other):'');\n"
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
    "        send('HOLD',',k='+x.ticket+',sel='+selection+(picked.tracks?',tracks='+picked.tracks:''));\n"
    "      }\n"
```

### 590~591행

소유자와 회차에 이어 좌우 방향까지 대조한다.

```c
    "    if(x.owner!==state.session || x.sel!==selection) return invalid();\n"
    "    if(x.tracks!==picked.tracks)return invalid('좌우 방향 응답 불일치');\n"
    "    if(x.target!==picked.target)return invalid('구동할 궤도가 선택과 달라.');\n"
```

### 446~460행

준비 및 진행 중 좌우 요청을 함께 표시한다.

```c
    "  if(x.index>seen){\n"
    "    seen=x.index;\n"
    "    $('next').textContent=picked.tracks?\n"
    "      (value?signed(value)+' / '+signed(picked.other):'0‰ / 0‰'):(value?signed(value):'0‰');\n"
    "    $('counter').textContent=seen+' / '+count;\n"
    "  }\n"
    "  return true;\n"
    "}\n"
    "\n"
    "  function controls(){\n"
    "    const p=plan();\n"
    "    $('plan').textContent=$('test').value==='pair'?\n"
    "      (p?p.key+' · 왼쪽 '+signed(p.value)+' / 오른쪽 '+signed(p.other)+' · 1초':'양쪽 방향을 선택해 줘.'):\n"
    "      $('test').value==='speed'?\n"
    "      (p?p.ctl+' · 양쪽 '+p.goal+' CPS · 출발 '+signed(p.value)+' · 5초':'보정 방식과 목표 속도를 선택해 줘.'):\n"
    "      !$('target').value?'구동할 궤도를 먼저 선택해 줘.':\n"
    "      p?['양쪽','왼쪽만','오른쪽만'][p.target]+' · 첫 요청 '+signed(p.value)+'　·　'+(Math.abs(p.value)/10).toFixed(1)+'%':\n"
    "      '1~100‰ 사이에서 양 끝을 간격에 맞춰 줘.';\n"
```

### 390~391행

방향 응답이 다를 때 원인을 표시한다.

```c
    "  if(x.reason==='model_guard')return '구동 허가 조건 불충족';\n"
    "  if(x.reason==='pair_mismatch')return '좌우 방향 응답 불일치';\n"
    "  if(x.reason==='rx_start')return '출발 직전에 처리 중인 수신 데이터가 있어 중단';\n"
```

### 366~367행

outputMatches는 두 출력의 크기와 부호를 각각 확인한다.

```c
    "  function outputMatches(x){\n"
    "    if(picked.tracks)return (x.left===0 && x.right===0) ||\n"
    "      (x.left===picked.value && x.right===picked.other);\n"
    "    if(picked.ctl){\n"
```

### 334~335행

plan에서 방향과 키를 한 쌍으로 정하고 듀티와 시간은 고정한다.

```c
    "function plan(){\n"
    "  if($('test').value==='pair'){\n"
    "    const tracks=$('tracks').value;\n"
    "    if(!['FF','RR','RF','FR'].includes(tracks))return null;\n"
    "    const duty=ch=>ch==='F'?90:-90;\n"
    "    return {tracks,key:({FF:'W',RR:'S',RF:'A',FR:'D'})[tracks],d:tracks[0],\n"
    "            value:duty(tracks[0]),other:duty(tracks[1]),lo:90,hi:90,step:1,\n"
    "            m:'DOWN',target:0,down:true,restart:false,seek:false};\n"
    "  }\n"
    "  if($('test').value==='speed'){\n"
```

### 290~299행

새 시험 종류와 방향 선택 메뉴를 넣는다.

```c
    "<header><span>TMR　/　SENSOR-LINK 91</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
    "<h1>저속 출력과 속도 보정</h1>\n"
    "<p>궤도를 띄우고 S0에 손이 닿을 때만 사용해. 속도 비교는 출발 포함 5초, 듀티 시험은 단계당 1초야. 키를 놓으면 시험이 끝나.</p>\n"
    "<section>\n"
    "<div>\n"
    "<fieldset id=\"form\">\n"
    "<label>시험 종류<select id=\"test\" autocomplete=\"off\">\n"
    "<option value=\"duty\">기존 듀티 시험</option>\n"
    "<option value=\"pair\">양쪽 방향 시험 · 9% · 1초</option>\n"
    "<option value=\"speed\">속도 제어 비교 · 양쪽</option></select></label>\n"
    "<label id=\"pairFields\" hidden>양쪽 방향<select id=\"tracks\" autocomplete=\"off\">\n"
    "<option value=\"\">선택</option><option value=\"FF\">전진 · W</option>\n"
    "<option value=\"RR\">후진 · S</option><option value=\"RF\">제자리 좌회전 · A</option>\n"
    "<option value=\"FR\">제자리 우회전 · D</option></select></label>\n"
    "<div id=\"speedFields\" hidden>\n"
```
