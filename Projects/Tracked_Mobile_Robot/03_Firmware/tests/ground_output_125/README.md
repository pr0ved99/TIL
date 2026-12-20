# SENSOR-LINK 125 · 2초에 멈추는 처리와 PWM 오류 기록

**STM32 5곳과 ESP32 8곳은 이미 반영됐어.** 저장본이 아래 코드와 일치하니 다시 입력할 필요 없어. 아래 행 번호는 회차 번호를 뺀 뒤 기능을 변경하기 전의 파일 기준이야. 당시 교체 순서와 범위를 확인할 때 참고해 줘.

| 파일 | 교체 순서 | 맡은 일 |
|---|---|---|
| [STM32](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1640) | 1640 → 1460 → 1336 → 1252 → 1172행 | 정지 시각을 맞추고 실패한 위치와 PWM을 보냄 |
| [ESP32](../../esp32_wifi_link/main/wifi_link_main.c#L4744) | 4744 → 3901 → 3659 → 587 → 369 → 352 → 290 → 268행 | 보드의 오류를 확인하고 화면과 PC 저장 파일에 남김 |

코드 바로 위의 **역할**은 함수 전체가 맡은 일, **연결**은 누가 호출하고 결과를 어디에 넘기는지, **변경**은 그중 이번에 고칠 동작과 이유야. **교체 범위**에는 원래 파일에서 찾을 시작과 끝을 적었어. `dp`는 구조체이고 `PAGE`는 화면을 담은 문자열이라서, 두 곳은 값을 쓰고 읽는 함수로 연결을 설명했어.

## 함수 이름을 읽는 방법

함수명은 하는 일을 나타내고 시험 회차는 문서와 Git에 남겨. 예를 들어 `predict_trial_state`는 다음 상태를 계산하고 `apply_motor_output`은 실제 출력을 결정해. 이전 문서의 함수명을 찾을 때는 [이름 대조표](identifier_changes.tsv)에서 왼쪽 열의 이름을 검색하면 오른쪽 열에 새 이름이 나와.

`speed_controller.c`와 `speed_controller.h`의 이름 변경도 끝났으니 두 파일은 따로 수정할 필요 없어. STM32에 `enter_final_rest`와 `abort_on_output_fault`가 추가됐어. 화면 버전 125, 기록 형식 119, 출력 오류 번호 6처럼 코드 밖에서 사용하는 숫자는 유지해.

## 왜 바꾸나

STM32가 1,999 ms에 “계속 돌자”고 계산한 다음, PWM을 쓰기 직전에 시계를 다시 보니 2,000 ms가 됐어. 기존 코드는 이 순간에도 `DUTY_OUTPUT`을 보냈어. PC에서는 양쪽이 정확히 500 CPS여도 이 현상을 재현했어. 대리석에서 중단된 시도는 원본이 없어 원인을 확정할 수 없어.

| 상황 | 이번 처리 |
|---|---|
| 처음부터 2초에 도달했다고 판단 | 기존처럼 출력 0으로 전환 |
| 계산할 때 1,999 ms였고 적용 전에 정확히 2,000 ms가 됨 | 모든 검사를 통과한 주행에서만 출력 0으로 전환하고 정지 확인을 계속함 |
| 위 두 시각 사이에 예상보다 큰 지연, 잘못된 PWM, 쓰기 실패 | 즉시 출력을 끄고 원인과 중단 직전 PWM을 기록 |
| 과속, 거리 한도, 좌우 차이, 키 해제, 통신 이상 | 각 기존 보호 절차 유지 |

**출력 0과 완료 판정은 별개야.** `preview_poll`이 `predict_trial_state`에서 다음 상태를 계산하고 `apply_motor_output`이 실제 출력을 결정해. 이후 STM32가 정지 단계와 정지 유지 여부를 보고하고 ESP32가 종료 조건을 확인해야 완료야. 목표 500 CPS, 출발 90‰, 상한 100‰, 최대 2초와 PI 계수는 그대로 둬.

## 실행할 때의 순서

| 상황 | STM32와 ESP32, 브라우저가 하는 일 |
|---|---|
| 정상 구동 | STM32의 `preview_poll`이 `predict_trial_state`에서 다음 상태를 계산하고 `apply_motor_output`으로 확정해. |
| 2초 도달 | `predict_trial_state`가 계산할 때 또는 `apply_motor_output`이 출력하기 직전에 2초가 되면 `enter_final_rest`로 정지 상태를 만들어. `apply_motor_output`이 PWM을 끄고 `preview_poll`이 0 전환을 보고해. |
| 출력 오류 | STM32의 `abort_on_output_fault`가 출력을 끄고 오류 정보를 보내. ESP32의 `accept_abort`가 정보를 검사해 `dp.output`에 담아. |
| 표시와 저장 | ESP32의 `pv_snapshot`이 상태를 만들고 Chrome의 `collectTrialData`가 기록해. `receive`가 `abortHint`에서 설명을 받아 `end`로 넘겨. |

**아래는 원래 교체 순서야.** `enter_final_rest`와 `abort_on_output_fault`를 호출하는 부분이 먼저 나와. 두 함수의 정의까지 입력하기 전에는 편집기가 잠시 오류를 표시할 수 있어.

## 1. STM32에서 구동을 끝내는 시각 맞추기

`03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c`

### [1640~1662행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1640) 교체 · `preview_poll` · 구동 결과를 보고하는 부분

**역할**　STM32가 시험을 한 번 진행할 때마다 다음 상태를 계산하고, 실제로 확정된 시험 단계와 보정 결과를 ESP32에 알려 줘.

**연결**　`uart_mvp_process`가 `preview_poll`을 호출해. `predict_trial_state`가 계산한 상태를 `apply_motor_output`으로 확정한 뒤 `send_speed_report`로 보정 결과를 보내. 시험 단계가 바뀌면 같은 함수 아래쪽에서 `send_trial_reply`로 `DUTY_POINT`를 보내.

**변경**　`apply_motor_output`은 `next`를 복사해서 받아. 그래서 안에서 2초가 되어 정지해도 바깥의 `value`에는 출발 요청 90이 남을 수 있어. 성공 직후 `preview.trial`을 다시 읽어 `value`를 0으로 맞추고 정지 단계에 들어간 시각을 `now`에 넣어. 그래야 ESP32가 두 번째 단계인 0 출력을 제때 알 수 있어.

**교체 범위**　`static void preview_poll(bool *retry_rx)`부터 `send_speed_report(now);`까지 교체해. 바로 다음 `if (speed.keep_ready) {`부터는 남겨 둬.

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

    speed_trial_t proposed = speed;
    predict_trial_state(&next, &proposed, &in, now);
    int16_t value = next.request;
    if (next.phase==DUTY_ABORT) {
        bench_fault(next.reason,next.fault_sides,now);
        return;
    }
    if (speed.enabled) {
        if (!apply_motor_output(next, proposed, now, retry_rx)) return;
        next = preview.trial;
        value = next.request;
        if (old && next.final_rest) now = next.phase_ms;
        send_speed_report(now);
```

### [1460~1497행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1460) 교체 · `apply_motor_output` · PWM을 쓰기 직전의 검사

**역할**　계산한 좌우 PWM을 모터에 적용해도 되는지 최종 확인하고, 통과한 상태를 `preview.trial`과 `speed`에 저장해.

**연결**　`preview_poll → apply_motor_output`. `expected_track_pwm`이 좌우 요청을 구하고 `preview_input`, `check_ground_limits`, `preview_live`가 구동 조건을 확인해. 계속 구동할 때는 `motor_output_set_signed`, 정지할 때는 `motor_output_stop_all`을 호출해.

**변경**　계산 시각 `now`와 적용 직전 시각 `at`을 구분해. 현재 상태와 다음 상태가 모두 PI 제어 중이고 기존 검사를 통과한 상태에서 **1,999 → 2,000 ms**가 되면 즉시 PWM을 끄고 `enter_final_rest`로 넘겨. **1,999 → 2,001 ms**라면 `OUTPUT_FAULT_TIME`으로 중단해. 출력 범위, 직전 허가, PWM 쓰기 실패도 각각 다른 번호로 `abort_on_output_fault`에 알려 줘.

**교체 범위**　`const int16_t left = expected_track_pwm(&next, &proposed, 0);`부터 `preview.trial = next;` 바로 위 닫는 괄호까지야. 앞쪽의 수신 처리와 뒤쪽 `preview.trial = next;`, `speed = proposed;`는 남겨 둬.

```c
    const int16_t left = expected_track_pwm(&next, &proposed, 0);
    const int16_t right = expected_track_pwm(&next, &proposed, 1);
    const bool changed = left != expected_track_pwm(&preview.trial, &speed, 0) ||
                         right != expected_track_pwm(&preview.trial, &speed, 1);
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
        duty_reason_t why = check_ground_limits(&proposed, &check, &sides);
        if (why != DUTY_OK) {
            bench_fault(why, sides, tick);
            return false;
        }
        if (next.phase != DUTY_RUN || left <= 0 || right <= 0 ||
            left > 100 || right > 100) {
            abort_on_output_fault(OUTPUT_FAULT_RANGE, left, right, &check, tick);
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
            abort_on_output_fault(OUTPUT_FAULT_LIVE, left, right, &check, at);
            return false;
        }
        if (at - next.phase_ms >= GROUND_TRIAL_MS) {
            if (at - next.phase_ms != GROUND_TRIAL_MS || at - now != 1U ||
                !speed.tracking || !proposed.tracking) {
                abort_on_output_fault(OUTPUT_FAULT_TIME, left, right, &check, at);
                return false;
            }
            motor_output_stop_all();
            enter_final_rest(&next, &proposed, &check, at);
        } else if (changed && motor_output_set_signed(left, right) != HAL_OK) {
            abort_on_output_fault(OUTPUT_FAULT_WRITE, left, right, &check, at);
            return false;
        }
    }
```

### [1336~1349행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1336) 교체 · `predict_trial_state` · 계산할 때 이미 2초가 된 경우

**역할**　엔코더와 시험 상태를 읽어 다음 구동 상태를 계산해. 출발할 때는 양쪽 회전을 확인하고, 회전이 확인되면 PI로 좌우 출력을 따로 계산해.

**연결**　`preview_poll`과 유지 명령을 검사하는 `preview_message`가 각각 `predict_trial_state`를 호출해. PI 구간에서 `update_speed_control`과 `check_ground_limits`를 통과하면 이 마지막 시간 검사를 해.

**변경**　기존에 여기서 직접 지우던 PI 값과 정지 상태 설정을 `enter_final_rest` 한 곳으로 옮겨. 계산할 때 이미 2초인 경우와 `apply_motor_output`에서 2초를 맞은 경우가 같은 정지 절차를 쓰게 돼. 거리나 좌우 차이가 한도를 넘으면 이 줄에 오기 전에 중단돼.

**교체 범위**　`if (now - t->phase_ms >= GROUND_TRIAL_MS) {`부터 `t->prev = *in;` 다음의 닫는 괄호 한 개까지야. 그 아래 `predict_trial_state` 자체를 끝내는 괄호는 남겨 둬.

```c
    if (now - t->phase_ms >= GROUND_TRIAL_MS) {
        enter_final_rest(t, s, in, now);
    }
```

### [1252~1254행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1252) 교체 · `enter_final_rest` 추가 · `predict_trial_state` 위에 놓는 공통 정지 처리

**역할**　새 함수 `enter_final_rest`는 주행 중에 쌓은 PI 계산값과 보류 중인 갱신을 지우고 정지 확인을 시작할 상태를 만들어.

**연결**　`predict_trial_state`와 `apply_motor_output`이 각각 `enter_final_rest`를 호출해. 이후 `predict_trial_state`가 `final_rest`를 확인하면 `bench_update → duty_trial_update`로 정지 상태를 계속 검사해.

**변경**　`request = 0`으로 바꾸고 `DUTY_REST`와 `final_rest`를 설정해. `phase_ms`, `still_ms`, `poll_ms`를 같은 시각으로 맞춰. `preview_message`도 유지 명령 검사 중에 `predict_trial_state`를 호출하므로 이 함수는 전달받은 상태만 바꾸고 실제 PWM 제어는 `apply_motor_output`에 맡겨.

**교체 범위**　`/* Only modifies the proposed states.`로 시작하는 주석 두 줄과 `static void predict_trial_state(...)` 선언 한 줄을 함께 교체해. 기존 `predict_trial_state`의 여는 괄호와 본문은 남겨 둬.

```c
static void enter_final_rest(duty_trial_t *t, speed_trial_t *s,
                             const duty_input_t *in, uint32_t now)
{
    s->tracking = false;
    s->waiting_keep = 0U;
    s->held = s->keep_ready = false;
    s->loop = (speed_loop_t){0};
    s->ctl = (speed_control_t){0};
    t->request = 0;
    t->phase = DUTY_REST;
    t->final_rest = true;
    t->phase_ms = t->still_ms = t->poll_ms = now;
    t->prev = *in;
}

/* Only modifies the proposed states. A KEEP validates copies using the OLD
 * command time. No output, point count or window is committed by the parser. */
static void predict_trial_state(duty_trial_t *t, speed_trial_t *s, duty_input_t *in, uint32_t now)
```

### [1172~1178행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1172) 교체 · `abort_on_output_fault` 추가 · `bench_fault` 전체

**역할**　`bench_fault`는 시험을 중단하고 사유를 알리는 공통 함수야. 새 `abort_on_output_fault`는 출력 오류가 어느 검사에서 발생했는지와 그때의 좌우 PWM을 함께 보내.

**연결**　`preview_message`와 `preview_poll`은 계산 중 오류를 `bench_fault`로 보내. `apply_motor_output`은 출력 검사 위치를 알고 있어 `abort_on_output_fault`를 직접 호출해. 두 경로 모두 `preview_close`로 출력을 끈 뒤 `send_trial_reply`로 `DUTY_ABORT`를 보내고 ESP32의 `accept_abort`가 받아.

**변경**　기존 출력 오류 번호 6을 유지하면서 `site`에 검사 위치를 넣어. `ql/qr`은 좌우 요청값 또는 기대값이고 `al/ar`은 검사 시점에 STM32가 기억한 적용값이야. 단위는 ‰야. 중단 후 양쪽이 0으로 바뀌어도 직전 값을 알 수 있도록 호출 전에 읽어 둔 `before`를 써. 다른 중단 사유의 형식은 유지해.

**교체 범위**　`static void bench_fault(...)`부터 그 함수의 마지막 닫는 괄호까지 교체해. 새 열거형, `abort_on_output_fault`, `bench_fault` 세 부분을 함께 넣어. 아래 `bench_update` 주석은 남겨 둬.

```c
enum { OUTPUT_FAULT_CHECK = 1, OUTPUT_FAULT_RANGE, OUTPUT_FAULT_TIME, OUTPUT_FAULT_LIVE, OUTPUT_FAULT_WRITE };

static void abort_on_output_fault(unsigned site, int16_t left, int16_t right,
                            const duty_input_t *before, uint32_t now)
{
    preview_close();
    send_trial_reply("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=0,t_ms=%lu,"
            "site=%u,ql=%d,qr=%d,al=%d,ar=%d\n",
            (unsigned long)preview.arm, (unsigned long)preview.seq,
            (unsigned)DUTY_OUTPUT, (unsigned long)now, site,
            (int)left, (int)right, (int)before->applied[0], (int)before->applied[1]);
}

static void bench_fault(duty_reason_t reason, unsigned sides, uint32_t now)
{
    if (reason == DUTY_OUTPUT && speed.enabled) {
        const duty_input_t before = preview_input(now);
        abort_on_output_fault(OUTPUT_FAULT_CHECK, expected_track_pwm(&preview.trial, &speed, 0),
                        expected_track_pwm(&preview.trial, &speed, 1), &before, now);
        return;
    }
    preview_close();
    send_trial_reply("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=%u,t_ms=%lu\n",
               (unsigned long)preview.arm,(unsigned long)preview.seq,
               (unsigned)reason,sides,(unsigned long)now);
}
```

## 2. ESP32에서 중단 원인을 탭과 저장 파일에 남기기

`03_Firmware/esp32_wifi_link/main/wifi_link_main.c`

`dp_reply`가 보드 응답을 받으면 `accept_abort`가 이번 시험에서 온 중단 메시지인지 확인해. `pv_snapshot`이 해당 탭에 결과를 보내고 `collectTrialData`는 수신한 상태를 복사해 둬. 따라서 오류 원인을 새로 저장하려고 별도 요청을 보낼 필요가 없어.

### [4744~4749행](../../esp32_wifi_link/main/wifi_link_main.c#L4744) 교체 · `pv_snapshot` · 브라우저에 보낼 상태 만들기

**역할**　ESP32가 각 브라우저 탭에 보낼 시험 상태, 보정 횟수, 좌우 출력 등을 JSON 한 건으로 만들어.

**연결**　`ws_broadcast → wifi_control_snapshot → pv_snapshot` 순서로 호출해. `accept_abort`가 보관한 `dp.output`을 읽고, 전송된 JSON을 Chrome의 `collectTrialData`가 기록해.

**변경**　기존 `capL`과 `capR`은 그대로 두고 시험을 시작한 탭의 출력 오류에만 `out`을 붙여. 순서는 `[검사 번호, 출발 후 ms, 요청 좌, 요청 우, 직전 적용 좌, 직전 적용 우]`야. 공간이 모자라면 잘린 JSON을 보내지 않도록 실패로 처리해.

**교체 범위**　`if (preview_owner.plan.speed_cps == 500 && len>0 && (size_t)len<size) {`부터 그 조건문의 닫는 괄호까지야. 바로 아래 `/* Copy only a completed trial` 주석은 남겨 둬.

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

### [3901~3942행](../../esp32_wifi_link/main/wifi_link_main.c#L3901) 교체 · `accept_abort` 전체 · STM32의 중단 메시지 검사

**역할**　받은 `DUTY_ABORT`가 현재 시험의 응답인지 검사하고, 중단 사유를 ESP32가 사용할 이름으로 바꿔.

**연결**　`preview_reply → dp_reply → accept_abort`. `stm_parse_u32_field`와 `stm_parse_i32_field`로 숫자를 읽고 `dp_cancel`로 정지 절차를 시작해. 이후 `pv_snapshot`이 중단 사유와 저장된 값을 읽어.

**변경**　기존 시험 번호와 시각 검사를 유지해. 출력 오류 `code=6`에 상세값이 오면 검사 번호 1~5와 PWM 네 값을 확인하고 메시지를 다시 만들어 원문과 대조해. 일치하면 첫 출력부터 경과한 시간을 계산해 `dp.output`에 저장해. 누락·중복·다른 시험 번호는 `invalid_abort`로 중단해. 상세값이 없는 기존 형식도 받아.

**교체 범위**　`/* A malformed abort` 주석부터 `accept_abort`의 마지막 닫는 괄호까지야. 다음 함수 `count_points`는 남겨 둬.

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

### [3659행](../../esp32_wifi_link/main/wifi_link_main.c#L3659) 교체 · 시험 상태 구조체 `dp` · `failure` 옆에 `output` 추가

**역할**　`dp`는 ESP32가 진행 중인 시험 한 건의 단계, 시작 시각, 보정 내역과 중단 사유를 보관하는 구조체야.

**연결**　`dp_cancel`은 `dp.failure`를 설정하고 `accept_abort`는 `dp.output`에 상세값을 넣어. `pv_snapshot`이 읽은 뒤, 종료한 세션의 정리가 허용되면 `preview_step`이 `memset`으로 `dp`를 초기화해.

**변경**　기존 `failure`에는 “출력 오류”만 남았어. 바로 아래에 `site`, `elapsed`, `ql/qr`, `al/ar`을 함께 저장해서 PWM이 0으로 돌아간 뒤에도 이전 값을 표시할 수 있게 해.

**교체 범위**　`const char *failure;` 한 줄을 아래 전체로 바꿔. 첫 줄은 원래 선언이므로 한 번만 남겨. 다음 `bool off_seen, have_zero;`는 그대로 둬.

```c
    const char *failure;
    struct {
        uint32_t site, elapsed;
        int32_t ql, qr, al, ar;
    } output;
```

## 3. 같은 ESP32 파일 안의 화면 문구 바꾸기

여기부터는 C 문자열 안에 들어 있는 자바스크립트와 HTML이야. **줄 앞뒤의 큰따옴표와 `\n`도 포함**해서 입력해.

### [587~592행](../../esp32_wifi_link/main/wifi_link_main.c#L587) 교체 · `mount` 안의 `receive` · 정지 미확인 처리

**역할**　Chrome에서 수신한 응답의 순서와 상태를 확인하고, 완료·중단·정지 미확인 중 어느 결과를 보여 줄지 결정해.

**연결**　`collectTrialData → receive → abortHint → end`. `receive`가 중단 이유를 `abortHint`에서 설명으로 받아 `end`에 넘기면 화면과 저장 파일에 남아.

**변경**　`UNCONFIRMED` 상태에서 설명을 붙일 사유 목록에 `output`을 추가해. 원인을 알아도 정지를 확인할 자료가 부족하면 제목은 계속 “정지 미확인”이고 재시도 금지 문구도 유지돼.

**교체 범위**　`if(x.phase==='UNCONFIRMED'){`부터 그 조건문의 닫는 괄호까지 여섯 줄이야. 바로 아래 `const n=x.updates,g=x.g;`는 남겨 둬.

```c
    "    if(x.phase==='UNCONFIRMED'){\n"
    "      const why=['stopped','no_start','reverse','motion_unknown','idle_moved',\n"
    "                 'output','model_guard','rx_start','rx_attach','rx_update'].includes(x.reason)\n"
    "        ? abortHint(x)+' · ' : '';\n"
    "      return end('정지 미확인',why+'정지 근거 부족 · 재시도 금지');\n"
    "    }\n"
```

### [369행](../../esp32_wifi_link/main/wifi_link_main.c#L369) 교체 · `mount` 안의 `abortHint` · 출력 오류 문구

**역할**　보드가 보낸 중단 사유와 숫자를 사용자가 읽을 수 있는 한 줄로 바꿔.

**연결**　`pv_snapshot`에서 보낸 `out`을 `receive`가 `abortHint(x)`에 넘겨. 반환한 문구는 `end`가 결과 화면과 저장 파일의 `result.hint`에 넣어.

**변경**　기존에는 출력 오류를 모두 “출력 불일치”로 표시했어. 이제 `out[0]`으로 검사 위치를 찾고, 출발했다면 `out[1]`의 경과 시간과 좌우 PWM을 표시해. 출발 전에는 “첫 출력 전”, 상세값이 없거나 형식이 맞지 않으면 “세부 기록 없음”으로 보여 줘.

**교체 범위**　`if(x.reason==='output')return '출력 불일치';`가 들어 있는 C 문자열 한 줄을 아래 블록 전체로 교체해. 다음 `model_guard` 분기는 그대로 둬.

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

### [352행](../../esp32_wifi_link/main/wifi_link_main.c#L352) 교체 · `mount` · 시험 기록 `log` 초기화

**역할**　`mount`는 Chrome에서 시험 화면을 준비하고 수신 처리와 버튼 동작을 연결해. 여기서 만드는 `log`가 한 탭의 시험 기록을 담아.

**연결**　`connectPreview → mount`에서 기록을 만들고 `collectTrialData`가 상태와 센서값을 채워. `end`가 결과를 붙여 두면 “PC 기록 저장”을 누를 때 JSON 파일로 내려받아.

**변경**　`ui:125`를 추가해 파일에서 어느 화면을 사용했는지 알 수 있게 해. 기존 PC 판독기가 읽는 파일 형식 `version:119`와 `ground119-…json` 이름은 유지해.

**교체 범위**　`const rows=[], log=`로 시작하는 C 문자열 한 줄이야. 다음 `let pairId=null;`은 남겨 둬.

```c
    "  const rows=[], log={version:119,ui:125,states:[],telemetry:[],overflow:false};\n"
```

### [290행](../../esp32_wifi_link/main/wifi_link_main.c#L290) 교체 · `PAGE`의 HTML `<header>` · 화면 상단의 버전

**역할**　`PAGE`는 ESP32가 Chrome으로 보내는 화면 전체를 담은 C 문자열이야. 이 줄은 사용자가 시험 화면 안에서 보는 버전과 전진 전용 표시를 그려.

**연결**　`page_get → httpd_resp_send`로 `PAGE`를 보내면 Chrome이 `<header>`를 화면 상단에 표시해.

**변경**　화면에서 119와 125를 구분할 수 있게 `SENSOR-LINK 119`를 `SENSOR-LINK 125`로 바꿔. `id="source"`와 “전진 전용” 표시는 그대로 둬.

**교체 범위**　첫 번째 `PAGE` 안에서 `<header><span>TMR`이 들어 있는 C 문자열 한 줄만 교체해.

```c
    "<header><span>TMR　/　SENSOR-LINK 125</span><span id=\"source\">전진 전용</span></header>\n"
```

### [268행](../../esp32_wifi_link/main/wifi_link_main.c#L268) 교체 · `PAGE`의 HTML `<title>` · 브라우저 탭 제목

**역할**　`<title>`은 Chrome 탭에 표시되는 문서 이름이야. 화면 안의 상단 문구는 앞에서 교체한 `<header>`가 맡아.

**연결**　`page_get → httpd_resp_send`로 받은 `PAGE`의 `<title>`을 Chrome이 탭 이름으로 사용해.

**변경**　탭 이름을 `TMR 125 · 직진 PI 2초`로 바꿔 상단 버전과 맞춰. 이 번호로 확인할 수 있는 것은 ESP32가 보낸 페이지 버전까지야. STM32 설치 버전은 따로 확인해야 해.

**교체 범위**　첫 번째 `PAGE` 안에서 `<title>TMR 119 · 직진 PI 2초</title>`이 들어 있는 C 문자열 한 줄만 교체해.

```c
    "<title>TMR 125 · 직진 PI 2초</title>\n"
```

## 입력 후 확인할 것

저장본으로 PC 62건과 Chrome 14건을 확인했고, 좌우 PI 비교 10건도 통과했어. [두 프로젝트 빌드](../../../assets/logs/sensor_design/2026-12-20_sensor_link_125/build.json)도 확인했어. [126회차](../../../assets/logs/sensor_design/2026-12-20_sensor_link_126/README.md)에서 실제 125 화면과 준비 버튼 잠금까지 확인했어.

| PC에서 확인하는 경우 | 기대 결과 |
|---|---|
| 1,999 → 2,000 ms에 정확히 도달한 정상 표본 | 2,000 ms에 0 출력, 정지 확인 후 2/2, 이 시험 데이터에서 보고 17회 |
| 첫 PWM 설정을 거부한 경우 | 중단, ‘PWM 설정 실패 · 첫 출력 전 · 요청 90/90‰ · 직전 적용 0/0‰’ |
| 보정 중 PWM 설정을 거부한 경우 | 중단, 시각과 요청값·직전 적용값 구분 |
| 종료 시각에 거리 또는 좌우 차이 한도 도달 | 해당 사유로 중단 |
| 정지 근거가 부족한 경우 | 정지 미확인 유지 |

`out`의 예시 `[5,370,100,100,90,90]`은 출발 370 ms 뒤 양쪽 요청을 9%에서 10%로 바꾸려던 시점에 PWM 설정 함수가 실패했다는 뜻이야. PC에서 실패를 가정한 예시야. 통신이 먼저 끊어지거나 보드가 응답을 보내지 못하면 상세값은 남지 않을 수 있어.

[PC 검사 결과와 한계](../../../assets/logs/sensor_design/2026-12-20_sensor_link_125/README.md) · [대리석 중단 재현](../../../assets/logs/sensor_design/2026-12-20_sensor_link_123/output/README.md) · [카펫 세 건](../../../assets/logs/sensor_design/2026-12-20_sensor_link_124/README.md)
