# SENSOR-LINK 125 · 2초에 멈추는 처리와 PWM 오류 기록

**직접 입력할 파일은 STM32 한 개와 ESP32 한 개야.** 기준은 119 펌웨어가 들어 있는 `79b41256`이야. 각 파일 안에서 **보이는 순서대로 큰 행 번호부터** 바꿔 줘. 제목의 시작 행과 끝 행을 모두 포함해 바로 아래 코드로 교체하면 돼. 줄 번호를 유지하려면 입력 중에는 파일 전체 자동 정렬을 잠시 보류해 줘.

| 파일 | 교체 순서 | 맡은 일 |
|---|---|---|
| [STM32](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1640) | 1640 → 1460 → 1336 → 1252 → 1172행 | 정지 시각을 맞추고 실패한 위치와 PWM을 보냄 |
| [ESP32](../../esp32_wifi_link/main/wifi_link_main.c#L4744) | 4744 → 3901 → 3659 → 587 → 369 → 352 → 290 → 268행 | 보드의 오류를 확인하고 화면과 PC 저장 파일에 남김 |

## 왜 바꾸나

STM32가 1,999 ms에 “계속 돌자”고 계산한 다음, PWM을 쓰기 직전에 시계를 다시 보니 2,000 ms가 됐어. 기존 코드는 이 순간에도 `DUTY_OUTPUT`을 보냈어. PC에서는 양쪽이 정확히 500 CPS여도 이 현상을 재현했어. 대리석에서 중단된 시도는 원본이 없어 원인을 확정할 수 없어.

| 상황 | 이번 처리 |
|---|---|
| 처음부터 2초에 도달했다고 판단 | 기존처럼 출력 0으로 전환 |
| 계산할 때 1,999 ms였고 적용 전에 정확히 2,000 ms가 됨 | 모든 검사를 통과한 주행에서만 출력 0으로 전환하고 정지 확인을 계속함 |
| 위 두 시각 사이에 예상보다 큰 지연, 잘못된 PWM, 쓰기 실패 | 즉시 출력을 끄고 원인과 중단 직전 PWM을 기록 |
| 과속, 거리 한도, 좌우 차이, 키 해제, 통신 이상 | 각 기존 보호 절차 유지 |

**출력 0과 완료 판정은 별개야.** `preview_poll`이 `predict68`으로 다음 상태를 계산하고 `apply68`이 실제 출력을 결정해. 이후 STM32가 정지 단계와 정지 유지 여부를 보고하고 ESP32가 종료 조건을 확인해야 완료야. 목표 500 CPS, 출발 90‰, 상한 100‰, 최대 2초와 PI 계수는 그대로 둬.

## 1. STM32에서 구동을 끝내는 시각 맞추기

`03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c`

### [1640~1662행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1640) 교체 · `preview_poll`

주기적으로 시험을 진행하고 출력이 바뀌면 `DUTY_POINT`를 보내는 함수야. `apply68`은 상태 복사본을 받기 때문에 안에서 정지해도 바깥의 `next`는 여전히 구동 중일 수 있어. 따라서 확정된 상태를 다시 읽고, 마지막 0 전환에는 실제로 정지 단계에 들어간 시각을 써. `report69`는 추적을 마친 뒤에는 추가 보정 보고를 보내지 않아. 아래 범위는 함수 시작부터 `report69(now);`까지야.

```c
static void preview_poll(bool *retry_rx)
{
    if (preview.phase==PREVIEW_IDLE || preview.phase==PREVIEW_CLOSED) return;
    uint32_t now=HAL_GetTick();
    if (!preview_live(now)) {
        preview_close();
        return;
    }
    if (preview.phase!=PREVIEW_WAIT_KEEP) return;
    duty_input_t in=preview_input(now);
    duty_trial_t next=preview.trial;
    const int16_t old=next.request;

    speed68_t proposed = speed;
    predict68(&next, &proposed, &in, now);
    int16_t value = next.request;
    if (next.phase==DUTY_ABORT) {
        bench_fault(next.reason,next.fault_sides,now);
        return;
    }
    if (speed.enabled) {
        if (!apply68(next, proposed, now, retry_rx)) return;
        next = preview.trial;
        value = next.request;
        if (old && next.final_rest) now = next.phase_ms;
        report69(now);
```

### [1460~1497행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1460) 교체 · `apply68`

`expected68`이 계산한 좌우 요청을 검사하고 `motor_output_set_signed`로 적용하는 곳이야. 기존 0 출력 경로는 그대로 두고, 0이 아닌 요청에는 허가·표본·거리·속도·좌우 차이·출력 범위와 기존 수신 검사를 먼저 적용해. 마지막 시각을 한 번 더 읽어 1,999 → 2,000 ms의 한 틱만 정상 정지로 넘겨. 여기서 `motor_output_stop_all`을 바로 호출하므로 한 주기 더 돌지 않아. 다른 시간 초과나 쓰기 실패는 아래 `output_fault125`에서 중단해. **바로 다음 줄 `preview.trial = next;`는 남겨 둬.**

```c
    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    const bool changed = left != expected68(&preview.trial, &speed, 0) ||
                         right != expected68(&preview.trial, &speed, 1);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
        if (next.phase == DUTY_DONE && (s_line_len || ring_buffer_available(&s_rx_rb)))
            return false;
    } else {
        const uint32_t tick = HAL_GetTick();
        const duty_input_t check = preview_input(tick);
        unsigned sides;
        if (!check.permitted || !check.valid || tick - check.sample_ms > 20U) {
            bench_fault(check.permitted ? DUTY_SAMPLE : DUTY_PERMISSION, 0U, tick);
            return false;
        }
        duty_reason_t why = ground_limit119(&proposed, &check, &sides);
        if (why != DUTY_OK) {
            bench_fault(why, sides, tick);
            return false;
        }
        if (next.phase != DUTY_RUN || left <= 0 || right <= 0 ||
            left > 100 || right > 100) {
            output_fault125(OUT_RANGE125, left, right, &check, tick);
            return false;
        }
        if ((changed || proposed.tracking != speed.tracking) && !speed.tracking &&
            (s_line_len || ring_buffer_available(&s_rx_rb))) {
            bench_fault(proposed.tracking ? DUTY_RX_ATTACH : DUTY_RX_START, 0U, tick);
            return false;
        }
        const uint32_t at = HAL_GetTick();
        if (at - check.sample_ms > 20U) {
            bench_fault(DUTY_SAMPLE, 0U, at);
            return false;
        }
        if (!preview_live(at)) {
            output_fault125(OUT_LIVE125, left, right, &check, at);
            return false;
        }
        if (at - next.phase_ms >= GROUND119_MS) {
            if (at - next.phase_ms != GROUND119_MS || at - now != 1U ||
                !speed.tracking || !proposed.tracking) {
                output_fault125(OUT_TIME125, left, right, &check, at);
                return false;
            }
            motor_output_stop_all();
            finish_ground125(&next, &proposed, &check, at);
        } else if (changed && motor_output_set_signed(left, right) != HAL_OK) {
            output_fault125(OUT_WRITE125, left, right, &check, at);
            return false;
        }
    }
```

### [1336~1349행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1336) 교체 · `predict68` 끝부분

`update70`과 `ground_limit119` 검사를 끝낸 뒤 계산 시각이 이미 2초에 도달한 경우야. 기존 정지 상태 설정을 아래 함수로 옮겨 두 경로가 똑같이 처리하게 해. 마지막 함수 닫는 괄호는 그대로 남겨 둬.

```c
    if (now - t->phase_ms >= GROUND119_MS) {
        finish_ground125(t, s, in, now);
    }
```

### [1252~1254행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1252) 교체 · `finish_ground125` 추가와 `predict68` 선언

`predict68` 위의 주석 두 줄과 함수 선언 한 줄을 함께 교체해. 바로 다음 여는 괄호는 유지해. 새 함수는 PI 누적값과 대기 중인 갱신을 지우고 마지막 정지 대기를 시작해. `predict68`은 유지 명령을 검사할 때도 복사본으로 호출되므로 여기서는 하드웨어를 조작하지 않아.

```c
static void finish_ground125(duty_trial_t *t, speed68_t *s,
                             const duty_input_t *in, uint32_t now)
{
    s->tracking = false;
    s->waiting_keep = 0U;
    s->held = s->keep_ready = false;
    s->loop = (p67_loop_t){0};
    s->ctl = (control70_t){0};
    t->request = 0;
    t->phase = DUTY_REST;
    t->final_rest = true;
    t->phase_ms = t->still_ms = t->poll_ms = now;
    t->prev = *in;
}

/* Only modifies the proposed states. A KEEP validates copies using the OLD
 * command time. No output, point count or window is committed by the parser. */
static void predict68(duty_trial_t *t, speed68_t *s, duty_input_t *in, uint32_t now)
```

### [1172~1178행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1172) 교체 · `output_fault125` 추가와 `bench_fault` 전체

`bench_fault`는 여러 검사에서 공통으로 쓰는 중단 함수야. 속도 제어의 출력 오류에는 검사 위치와 좌우 값을 붙여. `ql/qr`은 요청 또는 기대한 값이고 `al/ar`은 검사 때 STM32가 기억하던 적용값이야. 단위는 ‰이고 전압이나 모터 전류를 측정한 값은 아니야. `preview_close`가 모터를 먼저 끈 후 `reply69`가 오류를 보내. 나머지 중단 사유는 기존 형식을 유지해.

```c
enum { OUT_CHECK125 = 1, OUT_RANGE125, OUT_TIME125, OUT_LIVE125, OUT_WRITE125 };

static void output_fault125(unsigned site, int16_t left, int16_t right,
                            const duty_input_t *before, uint32_t now)
{
    preview_close();
    reply69("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=0,t_ms=%lu,"
            "site=%u,ql=%d,qr=%d,al=%d,ar=%d\n",
            (unsigned long)preview.arm, (unsigned long)preview.seq,
            (unsigned)DUTY_OUTPUT, (unsigned long)now, site,
            (int)left, (int)right, (int)before->applied[0], (int)before->applied[1]);
}

static void bench_fault(duty_reason_t reason, unsigned sides, uint32_t now)
{
    if (reason == DUTY_OUTPUT && speed.enabled) {
        const duty_input_t before = preview_input(now);
        output_fault125(OUT_CHECK125, expected68(&preview.trial, &speed, 0),
                        expected68(&preview.trial, &speed, 1), &before, now);
        return;
    }
    preview_close();
    reply69("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=%u,t_ms=%lu\n",
               (unsigned long)preview.arm,(unsigned long)preview.seq,
               (unsigned)reason,sides,(unsigned long)now);
}
```

## 2. ESP32에서 중단 원인을 탭과 저장 파일에 남기기

`03_Firmware/esp32_wifi_link/main/wifi_link_main.c`

`dp_reply`가 보드 응답을 받으면 `accept_abort`가 이번 시험에서 온 중단 메시지인지 확인해. `pv_snapshot`이 해당 탭에 결과를 보내고 `collect119`는 수신한 상태를 복사해 둬. 따라서 오류 원인을 새로 저장하려고 별도 요청을 보낼 필요가 없어.

### [4744~4749행](../../esp32_wifi_link/main/wifi_link_main.c#L4744) 교체 · `pv_snapshot`

`capL`과 `capR`을 붙이는 구간 전체를 교체해. 같은 시험을 시작한 탭의 출력 오류에만 `out`을 붙여. 순서는 [검사 번호, 출발 후 ms, 요청 좌, 요청 우, 직전 적용 좌, 직전 적용 우]야. 공간이 부족할 때 잘린 JSON을 전송하지 않도록 기존 실패 처리를 유지해.

```c
    if (preview_owner.plan.speed_cps == 500 && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"capL\":%u,\"capR\":%u}",pv_public.cap_left,pv_public.cap_right);
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (s->id == preview_owner.session && dp.output.site &&
        !strcmp(reason, "output") && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"out\":[%" PRIu32 ",%" PRIu32 ",%" PRIi32 ",%" PRIi32
            ",%" PRIi32 ",%" PRIi32 "]}",
            dp.output.site, dp.output.elapsed, dp.output.ql, dp.output.qr,
            dp.output.al, dp.output.ar);
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
```

### [3901~3942행](../../esp32_wifi_link/main/wifi_link_main.c#L3901) 교체 · `accept_abort` 전체

기존 시험 번호·순번·시각·중단 사유 검사를 그대로 해. `code=6`에 상세값이 있으면 범위를 검사한 뒤 원문과 동일하게 다시 만들어 대조해. 항목 누락이나 중복, 다른 시험 번호가 있으면 `invalid_abort`로 중단해. 이전 형식의 짧은 오류 메시지도 받아. 최초 PWM이 나가기 전이면 경과 시간은 0으로 두고 화면에서 구분해.

```c
/* A malformed abort still stops the run, but cannot assign a motor fault. */
static void accept_abort(const char *line, uint32_t tick)
{
    uint32_t code, sides;
    char expected[160];
    if (dp.phase!=DP_KEEP1 || tick-dp.last_ack_tick>INT32_MAX ||
        !stm_parse_u32_field(line,"code=",&code) ||
        !stm_parse_u32_field(line,"sides=",&sides) ||
        !(((code==DUTY_PERMISSION || code==DUTY_NOT_STILL || code==DUTY_OUTPUT) && sides==0) ||
          (dp.plan.speed_cps && sides==0 &&
           ((code==DUTY_RX_START && dp.points==0U && !dp.corrections) ||
            (code==DUTY_RX_ATTACH && dp.points==1U && !dp.corrections) ||
            (code==DUTY_RX_UPDATE && dp.points==1U))) ||
          ((code==DUTY_GROUND_SPEED || code==DUTY_GROUND_DISTANCE) &&
           dp.points==1U && sides>=1 && sides<=3) ||
          (code==DUTY_GROUND_SKEW && dp.points==1U && (sides==1 || sides==2)) ||
          ((code==DUTY_REVERSE || code==DUTY_NO_START || code==DUTY_STOPPED ||
            code==DUTY_UNCONFIRMED) && sides>=1 && sides<=3) ||
          (code==DUTY_IDLE_MOVED && ((dp.plan.target==DP_LEFT && sides==2U) ||
                                     (dp.plan.target==DP_RIGHT && sides==1U))))) {
        dp_cancel("invalid_abort");
        return;
    }
    int n=snprintf(expected,sizeof expected,
        "DUTY_ABORT,arm=%" PRIu32 ",seq=%" PRIu32 ",code=%" PRIu32
        ",sides=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U,dp.base+3U+dp.keeps,code,sides,tick);
    if (code == DUTY_OUTPUT && n > 0 && (size_t)n < sizeof expected &&
        strcmp(line, expected)) {
        uint32_t site;
        int32_t ql, qr, al, ar;
        if (!dp.plan.speed_cps ||
            !stm_parse_u32_field(line, "site=", &site) || site < 1U || site > 5U ||
            !stm_parse_i32_field(line, "ql=", &ql) || ql < INT16_MIN || ql > INT16_MAX ||
            !stm_parse_i32_field(line, "qr=", &qr) || qr < INT16_MIN || qr > INT16_MAX ||
            !stm_parse_i32_field(line, "al=", &al) || al < INT16_MIN || al > INT16_MAX ||
            !stm_parse_i32_field(line, "ar=", &ar) || ar < INT16_MIN || ar > INT16_MAX) {
            dp_cancel("invalid_abort");
            return;
        }
        size_t room = sizeof expected - (size_t)n;
        int more = snprintf(expected + n, room,
            ",site=%" PRIu32 ",ql=%" PRIi32 ",qr=%" PRIi32 ",al=%" PRIi32 ",ar=%" PRIi32,
            site, ql, qr, al, ar);
        if (more <= 0 || (size_t)more >= room || strcmp(line, expected)) {
            dp_cancel("invalid_abort");
            return;
        }
        dp.output.site = site;
        dp.output.elapsed = dp.points ? tick - dp.first_pwm : 0U;
        dp.output.ql = ql;
        dp.output.qr = qr;
        dp.output.al = al;
        dp.output.ar = ar;
    } else if (n<=0 || (size_t)n>=sizeof expected || strcmp(line,expected)) {
        dp_cancel("invalid_abort");
        return;
    }
    dp.sides=sides;
    if (code==DUTY_RX_START) { dp_cancel("rx_start"); return; }
    if (code==DUTY_RX_ATTACH) { dp_cancel("rx_attach"); return; }
    if (code==DUTY_RX_UPDATE) { dp_cancel("rx_update"); return; }
    if (code==DUTY_GROUND_DISTANCE) { dp_cancel("ground_distance"); return; }
    if (code==DUTY_GROUND_SKEW) { dp_cancel("ground_skew"); return; }
    if (code==DUTY_GROUND_SPEED) { dp_cancel("ground_speed"); return; }
    dp_cancel(code==DUTY_OUTPUT ? "output" : code==DUTY_NOT_STILL ? "not_still" : code==DUTY_PERMISSION ? "model_guard" :
              code==DUTY_NO_START ? "no_start" : code==DUTY_STOPPED ? "stopped" :
              code==DUTY_REVERSE ? "reverse" : code==DUTY_IDLE_MOVED ? "idle_moved" : "motion_unknown");
}
```

### [3659행](../../esp32_wifi_link/main/wifi_link_main.c#L3659) 교체 · 시험 상태 `dp` 안의 `failure`

중단 사유 옆에 상세값을 묶어 둬. `accept_abort`가 쓰고 `pv_snapshot`이 읽는 공간이야. 기존 `memset(&dp,0,sizeof dp)`가 다음 시험에 앞서 이 값까지 지워.

```c
    const char *failure;
    struct {
        uint32_t site, elapsed;
        int32_t ql, qr, al, ar;
    } output;
```

## 3. 같은 ESP32 파일 안의 화면 문구 바꾸기

여기부터는 C 문자열 안에 들어 있는 자바스크립트와 HTML이야. **줄 앞뒤의 큰따옴표와 `\n`도 포함**해서 입력해.

### [587~592행](../../esp32_wifi_link/main/wifi_link_main.c#L587) 교체 · `receive` 안의 `UNCONFIRMED` 처리

정지 확인이 끝나지 않은 경우에도 `abortHint`로 확인된 출력 오류를 함께 보여 줘. 정지 미확인 표시와 재시도 금지 처리는 그대로 유지해.

```c
    "    if(x.phase==='UNCONFIRMED'){\n"
    "      const why=['stopped','no_start','reverse','motion_unknown','idle_moved',\n"
    "                 'output','model_guard','rx_start','rx_attach','rx_update'].includes(x.reason)\n"
    "        ? abortHint(x)+' · ' : '';\n"
    "      return end('정지 미확인',why+'정지 근거 부족 · 재시도 금지');\n"
    "    }\n"
```

### [369행](../../esp32_wifi_link/main/wifi_link_main.c#L369) 교체 · `abortHint` 안의 출력 오류 분기

기존의 한 줄짜리 ‘출력 불일치’ 문구를 교체해. `receive`가 이 설명을 `end`로 넘기면 마지막 화면과 저장 파일의 `result.hint`에 같은 내용이 남아. 출발 전 오류와 주행 도중 오류를 구분하고, 실제 확인이 안 된 숫자는 표시하지 않아.

```c
    "  if(x.reason==='output'){\n"
    "    const d=x.out, sites=['','제어 상태 검사','구동 단계 또는 PWM 범위',\n"
    "      '출력 적용 시각 초과','출력 직전 허가 상실','PWM 설정 실패'];\n"
    "    if(!Array.isArray(d) || d.length!==6 || !d.every(Number.isInteger) ||\n"
    "       d[0]<1 || d[0]>5)return '출력 오류 · 세부 기록 없음';\n"
    "    return sites[d[0]]+' · '+(x.index?d[1]+' ms':'첫 출력 전')+\n"
    "      ' · 요청 '+d[2]+'/'+d[3]+'‰ · 직전 적용 '+d[4]+'/'+d[5]+'‰';\n"
    "  }\n"
```

### [352행](../../esp32_wifi_link/main/wifi_link_main.c#L352) 교체 · 시험 기록 `log` 초기화

`collect119`가 채울 JSON에 화면 버전 `ui`를 덧붙여. 기존 PC 판독기와 연결되는 형식 번호 `version:119`와 파일 이름 `ground119-…json`은 그대로야.

```c
    "  const rows=[], log={version:119,ui:125,states:[],telemetry:[],overflow:false};\n"
```

### [290행](../../esp32_wifi_link/main/wifi_link_main.c#L290) 교체 · HTML 화면 상단

시험 탭의 화면 번호야. 새로 받은 페이지를 구별할 때 사용해.

```c
    "<header><span>TMR　/　SENSOR-LINK 125</span><span id=\"source\">전진 전용</span></header>\n"
```

### [268행](../../esp32_wifi_link/main/wifi_link_main.c#L268) 교체 · HTML 문서 제목

브라우저 탭 이름도 화면 번호와 맞춰. 이 번호만으로 STM32 다운로드 여부까지 확인할 수는 없어.

```c
    "<title>TMR 125 · 직진 PI 2초</title>\n"
```

## 입력 후 확인할 것

두 파일을 저장한 뒤 **“확인해봐”**라고 알려 줘. 저장본의 위치와 내용, 두 보드 사이의 메시지, 정상 종료와 오류 동작을 먼저 확인할게. 이번 단계에서는 전원·배선·보드 상태를 그대로 둬.

| PC에서 확인하는 경우 | 기대 결과 |
|---|---|
| 1,999 → 2,000 ms에 정확히 도달한 정상 표본 | 2,000 ms에 0 출력, 정지 확인 후 2/2, 이 시험 데이터에서 보고 17회 |
| 첫 PWM 설정을 거부한 경우 | 중단, ‘PWM 설정 실패 · 첫 출력 전 · 요청 90/90‰ · 직전 적용 0/0‰’ |
| 보정 중 PWM 설정을 거부한 경우 | 중단, 시각과 요청값·직전 적용값 구분 |
| 종료 시각에 거리 또는 좌우 차이 한도 도달 | 해당 사유로 중단 |
| 정지 근거가 부족한 경우 | 정지 미확인 유지 |

`out`의 예시 `[5,370,100,100,90,90]`은 출발 370 ms 뒤 양쪽 요청을 9%에서 10%로 바꾸려던 시점에 PWM 설정 함수가 실패했다는 뜻이야. PC에서 실패를 가정한 예시야. 통신이 먼저 끊어지거나 보드가 응답을 보내지 못하면 상세값은 남지 않을 수 있어.

[PC 검사 결과와 한계](../../../assets/logs/sensor_design/2026-12-20_sensor_link_125/README.md) · [대리석 중단 재현](../../../assets/logs/sensor_design/2026-12-20_sensor_link_123/output/README.md) · [카펫 세 건](../../../assets/logs/sensor_design/2026-12-20_sensor_link_124/README.md)
