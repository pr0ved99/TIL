# SENSOR-LINK 119 · 양쪽 500 CPS 직진 PI 교체 안내

**이 시험에서 알아볼 건 두 궤도가 바닥의 저항을 받으면서 각각 500 CPS를 얼마나 잘 유지하는가다.** 같은 제어 조건으로 대리석과 카펫을 따로 기록한다. 이 문서의 35개 교체 범위는 114회차 원본 기준이다. 119회차 저장본과 두 보드 빌드를 확인했다. 이미 입력한 파일에 이 범위를 다시 적용하지 않는다.

[먼저 읽을 흐름](#flow) · [① STM32 사유](#header) · [② 명령 파서](#parser) · [③ 출력 결정](#stm) · [④ ESP32 통신](#esp) · [같은 파일의 화면](#tab) · [검사와 한계](#checks)

<a id="flow"></a>

## 먼저 읽을 흐름

기존 114회차에서는 ROOM-02의 목표값을 5초 동안 바꿨다. 이번에는 **양쪽 전진 500 CPS, 첫 출력 90‰(9%), 각 궤도 상한 100‰(10%), 첫 출력부터 최대 2초**로 고정한다. 모드를 구분하려고 전용 화면과 전용 명령을 함께 바꾼다. 이전 공중 메뉴와 일반 조종, 실물 Nav2 전송은 이 빌드에서 사용할 수 없다.

| 순서 | 어디에서 무엇을 하나 | 읽을 함수 |
|---|---|---|
| 1 | Chrome이 장소를 고정하고 W를 처음 누를 때 한 번만 시작을 요청한다. | `plan → keydown → send` |
| 2 | ESP32가 요청 형식과 탭의 권한을 확인하고 STM32에 지면 시험 선택을 보낸다. | `pv_parse → pv_admit_locked → preview_step → dp_begin → dp_step` |
| 3 | STM32가 선택, ARM, 영점 명령, 시작, 유지 순서를 확인한다. 선택만으로 궤도는 돌지 않는다. | `preview_intercept → duty_uart_parse → preview_message` |
| 4 | STM32가 정지 상태를 확인한 뒤 출발한다. 각 엔코더의 출발값을 따로 저장해 둔다. | `preview_poll → predict68 → bench_update → duty_trial_update` |
| 5 | 양쪽 회전이 확인되면 각자의 오차로 출력을 계산한다. 적용 전에 한계와 시간, 권한을 재확인한다. | `p67_attach → update70 → ground_limit119 → apply68` |
| 6 | STM32가 보정 결과를 보고하고 ESP32가 형식과 시각을 검사해 소유 탭으로 전달한다. | `report69 → reply69` 다음에 `drive69 → pv_publish_locked → pv_snapshot` |
| 7 | Chrome이 같은 행을 중복 없이 모은다. 완료·중단·미확인을 구분하고 저장 링크를 남긴다. | `collect119 → receive → end` |

**PI 계산은 그대로 쓴다.** [speed_controller.c의 update70](../../stm32_uart_mvp/Core/Src/speed_controller.c#L242)이 표본을 검사하고 `finish70`에 좌우 속도를 넘긴다. 예를 들어 왼쪽 520, 오른쪽 460 CPS라면 목표에서 측정값을 뺀 오차는 각각 −20, +40이다. 각 궤도의 누적 오차도 따로 적용한다. 두 목표가 같아도 PWM은 달라질 수 있다.

**측정하는 동안 두 기준을 구분한다.** PI는 최근 구간의 속도를 사용한다. 정지 한계는 출발 이후의 누적 카운트를 사용한다. 예를 들어 출발값에서 왼쪽이 620, 오른쪽이 520카운트 늘었다면 차이가 100이므로 왼쪽 선행을 기록하고 양쪽을 중단한다. 엔코더 수치로 차체의 실제 이동 거리나 미끄러짐까지 알 수는 없다.

| 사건 | STM32가 하는 일 |
|---|---|
| 회전이 확인되지 않거나 돌다가 멎음 | 기존 500 ms 출발 감시와 구동 중 정지 조건을 유지한다. 자동으로 출력을 올려 재출발하지 않는다. |
| 어느 한쪽이라도 1,100카운트 이상 또는 1,000 CPS 이상, 좌우 증가량 차이 100카운트 이상 | 해당 한계를 기록하고 양쪽을 정지시킨다. 2초 만료와 겹치면 중단 사유가 우선한다. |
| 정상 2초 만료 | 보류하던 출력도 버리고 영점과 정지 확인으로 넘어간다. 유지 요청이 와도 2초를 다시 세지 않는다. |
| 키 해제·수신 지연·비상정지 | 기존 해제·허가 상실·정지 처리를 유지한다. 종료 근거가 모자라면 미확인으로 남긴다. |

## 입력 방법

기준 커밋은 `4aa589675cd1`이다. **파일은 4개이고 각 파일 안에서는 아래쪽부터 위로** 배치했다. 표의 실행 순서와 달리 아래 코드 순서로 입력해야 원본 행 번호가 밀리지 않는다. 안내에서 양 끝 행을 모두 포함해 교체한다. 각 조각은 표시된 범위의 교체 후 전체 내용이다. 나머지 줄과 함수는 그대로 둔다.

- 먼저 ①과 ②의 한 줄씩, 이어서 ③의 `preview_intercept`부터 입력한다. 새 함수 `ground_limit119`는 `predict68`과 한 블록으로 들어간다.
- ④는 같은 `wifi_link_main.c`에서 통신 부분을 끝낸 뒤 상단의 HTML과 JavaScript로 올라간다. 이 부분은 C 문자열이다.
- 각 블록의 **역할**은 함수 전체가 맡은 일, **연결**은 앞뒤 호출 또는 데이터 전달 순서, **변경**은 이번에 그 범위에서 바꿀 일이다. 끝까지 입력하기 전에는 앞쪽 정의가 빠져 일시적으로 오류가 보일 수 있다.


<a id="header"></a>

## duty_trial.h

`03_Firmware/stm32_uart_mvp/Core/Inc/duty_trial.h`

### 41행 · duty_reason_t

[41행](../../stm32_uart_mvp/Core/Inc/duty_trial.h#L41) 교체

**역할**　두 보드가 중단 이유를 숫자로 주고받는 공통 사전이다.

**연결**　ground_limit119 → bench_fault → ESP32 accept_abort

**변경**　기존 0~15 뒤에 이동량, 좌우 차이, 과속을 추가한다. 아래 ESP32 쪽에도 같은 번호를 넣는다.

```c
    DUTY_RX_START = 13, DUTY_RX_ATTACH = 14, DUTY_RX_UPDATE = 15,
    DUTY_GROUND_DISTANCE = 16, DUTY_GROUND_SKEW = 17, DUTY_GROUND_SPEED = 18
```

<a id="parser"></a>

## uart_frame_parser.c

`03_Firmware/stm32_uart_mvp/Core/Src/uart_frame_parser.c`

### 346행 · duty_uart_parse

[346행](../../stm32_uart_mvp/Core/Src/uart_frame_parser.c#L346) 교체

**역할**　UART 문자열에서 선택 명령과 그 뒤의 순번을 분리한다.

**연결**　preview_intercept → duty_uart_parse → preview_message

**변경**　기존 공중 시험 선택어가 들어오면 여기서 선택을 거부한다.

```c
    else if (consume_literal(&c, "DUTY_GROUND")) msg.type = DUTY_MSG_SELECT;
```

<a id="stm"></a>

## uart_mvp_protocol.c

`03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c`

### 1591~1601행 · preview_intercept

[1591~1601행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1591) 교체

**역할**　일반 명령과 시험용 명령을 구분하는 입구다.

**연결**　prefix69 → duty_uart_parse · bench_echo → preview_message

**변경**　선택·시작·유지와 정지 확인 응답 모두 전용 표기를 요구한다. 불일치 시 기존 preview_close로 종료한다.

```c
    bool decoded = !pair && mode == MODE70_PI && goal == 500 && body && skip < len &&
        (duty_uart_parse(body, len-skip, &m) ||
         (pair == preview.pair91 && goal == tag69 && mode == mode70 &&
          bench_echo(body,len-skip,&m)));
    if (decoded && (m.type == DUTY_MSG_SELECT ||
        (pair == preview.pair91 && goal == tag69 && mode == mode70)) &&
        preview_message(&m, now, goal, mode, pair)) return true;
    preview_close();
    const char *type = uart_frame_type_name(f->type);
    if (decoded) {
        if (m.type == DUTY_MSG_SELECT) type = "DUTY_GROUND";
```

### 1501행 · preview_message

[1501행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1501) 교체

**역할**　선택을 기록하고 다음 ARM을 기다린다.

**연결**　duty_uart_parse → preview_message → ack69

**변경**　새 선택어를 그대로 돌려줘야 ESP32가 상대 버전을 확인하고 다음 단계로 넘어간다.

```c
        ack69(m->seq, "DUTY_GROUND");
```

### 1448~1449행 · apply68

[1448~1449행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1448) 교체

**역할**　보류된 KEEP까지 처리한 다음 실제로 적용할 좌우 출력을 확정한다.

**연결**　predict68 → apply68 → motor_output_set_signed 또는 bench_fault

**변경**　출력 직전에 현재 표본과 허가, 양쪽 한계를 다시 검사한다. 계산 도중 기한이 지나면 새 출력을 쓰지 않고 양쪽을 중단한다. 0으로 내리는 경로는 막지 않는다.

```c
    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    if (left || right) {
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
        if (tick - next.phase_ms >= GROUND119_MS || next.phase != DUTY_RUN ||
            left <= 0 || right <= 0 || left > 100 || right > 100) {
            bench_fault(DUTY_OUTPUT, 0U, tick);
            return false;
        }
    }
```

### 1388~1390행 · keep_prefix87

[1388~1390행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1388) 교체

**역할**　UART 유지 명령이 절반만 도착했을 때 다음에 올 수 있는 바이트를 검사한다.

**연결**　apply68 → keep_prefix87 → rx_abort83

**변경**　예전 5초 문자열과 비교하면 정상 유지도 rx_update로 중단된다. 여기서도 같은 표기를 사용하고 기존 대기 기한과 순번 검사는 유지한다.

```c
    int n = snprintf(expected, sizeof expected, GROUND119_TAG "DUTY_KEEP,seq=%lu,arm=%lu\n",
                     (unsigned long)preview.seq + 1UL, (unsigned long)preview.arm);
```

### 1252~1337행 · ground_limit119 · predict68 전체

[1252~1337행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1252) 교체

**역할**　새 함수 ground_limit119는 한 표본에서 이동량·좌우 차이·과속과 해당 궤도를 판정한다. predict68은 아직 출력하지 않은 다음 상태를 계산한다. KEEP 수신 시에는 복사본으로만 확인한다.

**연결**　preview_message · preview_poll → predict68 → bench_update 또는 update70 → ground_limit119 → apply68

**변경**　출발할 때 origin을 한 번 저장한다. 기존 출발 판정 뒤에도, PI 500 보정 뒤에도 한계를 본다. 왼쪽은 1, 오른쪽은 2, 양쪽은 3이다. 좌우 차이에서는 앞선 쪽을 표시한다. 먼저 발견한 기존 오류를 유지하고, 한계와 2초가 겹치면 중단한다. 정상 만료 시 보류 출력도 지우고 마지막 정지 확인 단계로 간다.

```c
static duty_reason_t ground_limit119(const speed68_t *s, const duty_input_t *in,
                                     unsigned *sides)
{
    unsigned reverse = 0, fast = 0, far = 0;
    uint64_t delta[2];
    for (unsigned i = 0; i < 2; ++i) {
        if (in->count[i] < s->origin[i] || in->cps[i] < 0) reverse |= 1U << i;
        if (in->cps[i] >= 1000) fast |= 1U << i;
        delta[i] = (uint64_t)in->count[i] - (uint64_t)s->origin[i];
        if (delta[i] >= 1100U) far |= 1U << i;
    }
    if ((*sides = reverse)) return DUTY_REVERSE;
    if ((*sides = fast)) return DUTY_GROUND_SPEED;
    if ((*sides = far)) return DUTY_GROUND_DISTANCE;
    unsigned lead = delta[0] > delta[1] ? 0U : 1U;
    if (delta[lead] - delta[1U - lead] >= 100U) {
        *sides = 1U << lead;
        return DUTY_GROUND_SKEW;
    }
    return DUTY_OK;
}

/* Only modifies the proposed states. A KEEP validates copies using the OLD
 * command time. No output, point count or window is committed by the parser. */
static void predict68(duty_trial_t *t, speed68_t *s, duty_input_t *in, uint32_t now)
{
    if (!s->enabled || t->final_rest) {
        (void)bench_update(t, in, now);
        return;
    }
    if (s->arm != in->arm_seq || !target69(s->target, s->ctl.mode) || s->target != tag69 ||
        s->ctl.mode != mode70 || (s->target > 0 ? 1 : -1) != t->plan.direction) {
        reject_speed(t, DUTY_PERMISSION);
        return;
    }
    if (snapshot68 != in->sample_ms || clocks68.tim3_ms != clocks68.tim5_ms ||
        in->sample_ms - clocks68.tim3_ms >= 100U) {
        reject_speed(t, DUTY_SAMPLE);
        return;
    }

    if (!s->tracking) {
        const bool starting = t->phase == DUTY_REST;
        (void)bench_update(t, in, now);
        if (t->phase == DUTY_ABORT) return;
        if (t->phase == DUTY_RUN) {
            if (starting) {
                s->origin[0] = in->count[0];
                s->origin[1] = in->count[1];
            }
            unsigned sides;
            duty_reason_t why = ground_limit119(s, in, &sides);
            if (why != DUTY_OK) {
                reject_speed(t, why);
                t->fault_sides = sides;
                return;
            }
        }
        if (t->final_rest) {
            reject_speed(t, DUTY_UNCONFIRMED);
            return;
        }
        if (t->phase != DUTY_RUN) return;
        /* Preserve the original handoff limit even in the longer trial. */
        if (now - t->phase_ms >= 1000U) {
            reject_speed(t, DUTY_UNCONFIRMED);
            return;
        }
        if (!t->side[0].rolling || !t->side[1].rolling ||
            t->side[0].good < 2U || t->side[1].good < 2U ||
            in->sample_ms != clocks68.tim3_ms) return;

        const p67_config_t cfg = {.arm_seq=s->arm, .kp_milli=gain70(s->ctl.mode), .cap_pm=t->limit};
        p67_result_t first = p67_attach(&s->loop, cfg, s->target, true, in, clocks68, now);
        if (first.status != P67_HOLD) {
            reject_speed(t, speed_failure(first.status));
            return;
        }
        s->tracking = true;
        return;
    }

    /* Independent outputs replace the equal-output startup check. Keep
     * phase_ms anchored to the first PWM write across the handoff. */
    p67_result_t out = update70(&s->loop, &s->ctl, s->target, in, clocks68, now);
    if (out.status != P67_HOLD && out.status != P67_COMPUTED) {

        reject_speed(t, speed_failure(out.status));
        for (unsigned i=0; i<2; ++i) {
            if (out.status == P67_LOST_MOTION &&
                (!in->cps[i] || in->count[i] == s->loop.baseline[i]))
                t->fault_sides |= 1U<<i;
            if (out.status == P67_DIRECTION && (t->plan.direction>0 ?
                in->cps[i]<0 || in->count[i]<s->loop.last.count[i] :
                in->cps[i]>0 || in->count[i]>s->loop.last.count[i]))
                t->fault_sides |= 1U<<i;
        }
        return;
    }
    unsigned sides;
    duty_reason_t why = ground_limit119(s, in, &sides);
    if (why != DUTY_OK) {
        reject_speed(t, why);
        t->fault_sides = sides;
        return;
    }
    if (now - t->phase_ms >= GROUND119_MS) {
        /* Close the only drive step even on a duplicate snapshot. Let the
         * existing final REST, quiet echo and DONE checks own the rest. */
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
}
```

### 1145~1163행 · report69

[1145~1163행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1145) 교체

**역할**　양쪽에 실제로 적용한 PWM과 직전 측정 속도를 보정마다 한 번 보고한다.

**연결**　apply68 → report69 → reply69 → ESP32 drive69

**변경**　표본 시각 t_ms와 반영 후 읽은 시각 at을 따로 보낸다. 속도와 그 뒤에 적용한 출력을 시간 순서대로 구별할 수 있다.

```c
    reply69("DRIVE,arm=%lu,lc=%ld,rc=%ld,lp=%d,rp=%d,at=%lu,t_ms=%lu\n",
            (unsigned long)preview.arm, (long)s_left_cps, (long)s_right_cps,
            a.left_signed_permille, a.right_signed_permille,
            (unsigned long)HAL_GetTick(), (unsigned long)speed.loop.window_ms);
```

### 1122행 · reply69

[1122행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1122) 교체

**역할**　ACK, 보정 보고, 중단 사유를 공통 형식으로 송신한다.

**연결**　ack69 · report69 · bench_fault → reply69 → uart_sendf

**변경**　전용 시험 응답에도 같은 G,2,500 표기와 누적 보고 횟수를 붙인다.

```c
    else if (tag69) uart_sendf(GROUND119_TAG "%u,%s", reports69, text);
```

### 1075~1101행 · prefix69 · target69

[1075~1101행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1075) 교체

**역할**　수신 문자열의 시험 종류와 목표를 해석한다.

**연결**　preview_intercept → prefix69 → duty_uart_parse / speed_plan_ok → target69

**변경**　전용 표기가 정확할 때만 기존 PI 500 계산으로 연결한다. ARM·영점·DISARM은 기존 처리 순서를 지킨다.

```c
#define GROUND119_TAG "G,2,500,"

static bool target69(int cps, char mode)
{
    return mode == MODE70_PI && cps == 500;
}

static const char *prefix69(const char *line, int *cps, char *mode)
{
    *mode = 0;
    *cps = 0;
    const size_t n = sizeof GROUND119_TAG - 1U;
    if (strncmp(line, GROUND119_TAG, n)) return line;
    *mode = MODE70_PI;
    *cps = 500;
    return line + n;
}

enum { GROUND119_MS = 2000U };
```

### 984행 · speed68_t

[984행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L984) 교체

**역할**　한 번의 시험에서 PI 계산과 보류 중인 출력을 보관하는 구조체다.

**연결**　preview_input → predict68 → apply68

**변경**　매 100 ms 바뀌는 PI 기준과 별도로 첫 구동 표본을 저장한다. KEEP을 받아도 유지한다.

```c
    encoder_sample_t window_sample;
    int64_t origin[2];
```

<a id="esp"></a>

## wifi_link_main.c

`03_Firmware/esp32_wifi_link/main/wifi_link_main.c`

### 4950~4967행 · pv_snapshot

[4950~4967행](../../esp32_wifi_link/main/wifi_link_main.c#L4950) 교체

**역할**　소유 탭이 받을 상태를 공용 잠금 아래에서 직렬화한다.

**연결**　drive69 → pv_publish_locked → pv_snapshot → 브라우저 receive

**변경**　최근 두 행만 싣고 누적 횟수로 순서를 복원한다. ARM과 첫 출력 시각은 첫 보정부터 유효하다. 버퍼가 모자라면 잘린 데이터를 쓰지 않는다.

```c
    if (preview_owner.plan.ctl == MODE70_PI && s->id == preview_owner.session &&
        len > 0 && (size_t)len < size) {
        const unsigned count = pv_public.corrections;
        if (count > SPEED_MAX_REPORTS) len = -1;
        else {
            size_t room = size - (size_t)len + 1U;
            int more = snprintf(dst + len - 1, room, ",\"g\":[%" PRIu32 ",%" PRIu32 "]}",
                                count ? dp.base + 1U : 0U, count ? dp.first_pwm : 0U);
            if (more <= 0 || (size_t)more >= room) len = -1;
            else len += more - 1;
            for (unsigned i = count > 2U ? count - 2U : 0U; i < count && len > 1; ++i) {
                room_row_t r = dp.rows[i];
                room = size - (size_t)len + 2U;
                more = snprintf(dst + len - 2, room,
                    ",[%u,%u,%" PRIi32 ",%" PRIi32 ",%u,%u]]}",
                    (unsigned)r.ms, (unsigned)r.applied, r.lc, r.rc,
                    (unsigned)r.lp, (unsigned)r.rp);
                if (more <= 0 || (size_t)more >= room) len = -1;
                else len += more - 2;
            }
        }
    }
```

### 4709~4774행 · pv_parse · 요청 종류와 값

[4709~4774행](../../esp32_wifi_link/main/wifi_link_main.c#L4709) 교체

**역할**　조종 탭이 보낸 문자열을 실행 계획으로 바꾼다. 세션·요청 순번과 티켓의 유효성은 다음 승인 단계에서도 확인한다.

**연결**　pv_receive → pv_parse → pv_admit_locked → preview_select_locked → preview_step → dp_begin

**변경**　시작은 GROUND2와 고정된 전진 500 CPS 요청만 받는다. 이전 화면의 시작, 다른 목표, 뒤에 덧붙인 필드를 거부한다. 유지와 해제에는 해당 선택 번호가 필요하다.

```c
    if (pv_take(&p,"BV,GROUND2")) msg.op=PV_SELECT;
    else if (pv_take(&p,"BV,HOLD")) msg.op=PV_HOLD;
    else if (pv_take(&p,"BV,RELEASE")) msg.op=PV_RELEASE;
    else return false;
    if (!pv_number(&p,",b=",&msg.boot) || !pv_number(&p,",s=",&msg.session) ||
        !pv_number(&p,",q=",&msg.request) || !msg.request || !msg.session) return false;
    if (msg.op != PV_RELEASE && (!pv_number(&p,",k=",&msg.ticket) || !msg.ticket)) return false;
    if (msg.op == PV_SELECT) {
        if (!pv_take(&p,",d=F,cps=500,start=90,ctl=PI_GROUND")) return false;
        msg.plan = (dp_plan_t){.mode=DP_DOWN, .target=DP_BOTH, .direction=1,
            .low=90, .high=90, .step=1, .ctl=MODE70_PI, .speed_cps=500};
        if (!dp_search_valid(msg.plan)) return false;
    } else if (!pv_number(&p,",sel=",&msg.selection) || !msg.selection) return false;
    if (*p) return false;
```

### 4382~4412행 · drive69

[4382~4412행](../../esp32_wifi_link/main/wifi_link_main.c#L4382) 교체

**역할**　보정 보고를 한 줄씩 검사하고 유효한 행만 저장한다.

**연결**　dp_reply → unwrap69 → drive69 → pv_publish_locked

**변경**　기존 좌우 양수·100‰ 상한 검사를 유지한다. 표본 이후 20 ms 안에 반영됐는지, 2초가 지나지 않았는지, 행 수와 문자열 전체가 맞는지 확인한다.

```c
    const uint32_t ms = tick - dp.first_pwm;
    uint32_t applied;
    if (!target69(dp.plan.speed_cps, dp.plan.ctl) || lc >= 1000 || rc >= 1000 ||
        ms >= SPEED_RUN_MS || dp.corrections >= SPEED_MAX_REPORTS ||
        dp.corrections >= sizeof dp.rows / sizeof dp.rows[0] ||
        !stm_parse_u32_field(line, "at=", &applied) ||
        applied - tick > 20U || applied - dp.first_pwm >= SPEED_RUN_MS) return false;
    n = snprintf(canonical, sizeof canonical,
        "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
        ",rp=%" PRIi32 ",at=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U, lc, rc, lp, rp, applied, tick);
    if (n <= 0 || (size_t)n >= sizeof canonical || strcmp(line, canonical)) return false;
    dp.rows[dp.corrections] = (room_row_t){lc, rc, (uint16_t)ms,
        (uint16_t)(applied-dp.first_pwm), 500, 500, 0, (uint8_t)lp, (uint8_t)rp};
```

### 4331행 · dp_step

[4331행](../../esp32_wifi_link/main/wifi_link_main.c#L4331) 교체

**역할**　선택·시작·유지 명령을 UART에 맞게 조립한다.

**연결**　dp_step → dp_type → UART → STM32 prefix69

**변경**　기존 명령 본문 앞에 STM32가 검사할 전용 표기를 붙인다.

```c
        n = snprintf(line, sizeof line, GROUND119_TAG "%s", original);
```

### 4220~4222행 · accept_point

[4220~4222행](../../esp32_wifi_link/main/wifi_link_main.c#L4220) 교체

**역할**　첫 출력과 최종 영점 전환이 맞는지 판단한다.

**연결**　dp_reply → accept_point → dp_cancel

**변경**　마지막 보정이 1,880 ms보다 이르면 2초 완료를 인정하지 않는다. 기존 출력 대조 조건도 유지한다.

```c
        dp.corrected_at - dp.first_pwm < SPEED_RUN_MS - 120U ||
```

### 4118~4119행 · SPEED_RUN_MS · SPEED_MAX_REPORTS

[4118~4119행](../../esp32_wifi_link/main/wifi_link_main.c#L4118) 교체

**역할**　시작 시각부터의 구동 시간과 보정 보고의 상한을 정한다.

**연결**　point_interval · drive69 · unwrap69 → accept_point

**변경**　300 ms부터 100 ms마다 가장 빠르게 보고하면 17회다. 횟수를 채우려고 시간을 늘리지 않는다.

```c
enum { SPEED_RUN_MS = 2000, SPEED_MAX_REPORTS = (SPEED_RUN_MS - 300 + 99) / 100 };
```

### 4064~4098행 · accept_abort 전체

[4064~4098행](../../esp32_wifi_link/main/wifi_link_main.c#L4064) 교체

**역할**　ARM·순번·시각과 사유 번호를 확인하고 화면에 전달할 이름을 정한다.

**연결**　dp_reply → accept_abort → dp_cancel → pv_publish_locked → abortHint

**변경**　새 세 사유는 첫 출력이 보고된 뒤에만 유효하다. 좌우 차이의 선두는 한쪽만 가능하다. 형식이 틀려도 양쪽을 중단하고 invalid_abort를 남긴다.

```c
static void accept_abort(const char *line, uint32_t tick)
{
    uint32_t code, sides;
    char expected[112];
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
    if (n<=0 || (size_t)n>=sizeof expected || strcmp(line,expected)) {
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

### 4056행 · 중단 사유 enum

[4056행](../../esp32_wifi_link/main/wifi_link_main.c#L4056) 교체

**역할**　STM32가 전송할 숫자의 뜻을 정의한다.

**연결**　STM32 bench_fault → accept_abort

**변경**　duty_trial.h와 순서를 맞춘다.

```c
       DUTY_RX_START=13, DUTY_RX_ATTACH=14, DUTY_RX_UPDATE=15,
    DUTY_GROUND_DISTANCE = 16, DUTY_GROUND_SKEW = 17, DUTY_GROUND_SPEED = 18 };
```

### 4023행 · dp_type

[4023행](../../esp32_wifi_link/main/wifi_link_main.c#L4023) 교체

**역할**　현재 단계에 맞는 명령과 기대 ACK의 이름을 돌려준다.

**연결**　dp_step · dp_ack_type → dp_type

**변경**　선택 단계에서 전용 명령을 보내고 같은 이름으로 확인한다.

```c
    case DP_SELECT: return "DUTY_GROUND";
```

### 3962~3989행 · dp_search_valid

[3962~3989행](../../esp32_wifi_link/main/wifi_link_main.c#L3962) 교체

**역할**　화면 요청과 실제 시작 직전에 같은 조건을 두 번 확인한다.

**연결**　pv_parse → dp_search_valid ← dp_begin

**변경**　기존 방향별 듀티 선택 도우미까지 이 범위에서 지운다. 양쪽 전진 한 단계와 PI 500만 승인한다.

```c
static bool dp_search_valid(dp_plan_t plan)
{
    return !plan.pair91 && target69(plan.speed_cps, plan.ctl) &&
           plan.mode == DP_DOWN && plan.target == DP_BOTH && plan.direction == 1 &&
           plan.low == 90U && plan.high == 90U && plan.step == 1U;
}
```

### 3913~3939행 · prefix69 · target69

[3913~3939행](../../esp32_wifi_link/main/wifi_link_main.c#L3913) 교체

**역할**　UART 응답이 지금 선택한 시험의 것인지 구별한다.

**연결**　dp_reply → unwrap69 → prefix69 / dp_begin → dp_search_valid → target69

**변경**　STM32와 표기를 맞춘다. 응답 순번 검사와 ARM·영점·정지 ACK 예외는 unwrap69에 남겨 둔다.

```c
#define GROUND119_TAG "G,2,500,"

static bool target69(int cps, char mode)
{
    return mode == MODE70_PI && cps == 500;
}

static const char *prefix69(const char *line, int *cps, char *mode)
{
    *mode = 0;
    *cps = 0;
    const size_t n = sizeof GROUND119_TAG - 1U;
    if (strncmp(line, GROUND119_TAG, n)) return line;
    *mode = MODE70_PI;
    *cps = 500;
    return line + n;
}
```

### 3851행 · name70

[3851행](../../esp32_wifi_link/main/wifi_link_main.c#L3851) 교체

**역할**　보드 내부 제어 종류를 표시용 문자열로 바꾼다.

**연결**　pv_snapshot → name70 → 브라우저 receive

**변경**　지면 전용 선택과 응답이 같은 이름을 쓰게 한다.

```c
        case MODE70_PI: return "PI_GROUND";
```

<a id="tab"></a>

## 같은 ESP32 파일 상단 · 브라우저 화면

여기부터는 C 문자열이다. 줄 양끝의 큰따옴표와 역슬래시까지 보이는 그대로 입력한다. 코드는 Chrome에서 실행된다.

### 869행 · connectPreview 안의 ws.onmessage

[869행](../../esp32_wifi_link/main/wifi_link_main.c#L869) 교체

**역할**　기존 조종 소켓에서 JSON을 읽고 종류별로 넘긴다.

**연결**　WebSocket → ws.onmessage → collect119

**변경**　일반 상태도 같은 탭에 전달한다. 연결 상태 갱신은 pv_state만 담당해 일반 상태가 지연을 가리지 않게 한다.

```c
    "        else if(x.kind!=='pv_ack' && x.source!=='STM_UART')return;\n"
```

### 835행 · mount · port.bind

[835행](../../esp32_wifi_link/main/wifi_link_main.c#L835) 교체

**역할**　수신 처리기와 시간 검사, 연결 끊김 처리를 등록한다.

**연결**　connectPreview → port.bind → collect119 → receive

**변경**　수신 직후 먼저 기록한다. tick과 lost는 기존 경로를 유지한다.

```c
    "  port.bind(collect119,tick,lost);\n"
```

### 819~828행 · keydown 처리기

[819~828행](../../esp32_wifi_link/main/wifi_link_main.c#L819) 교체

**역할**　W를 처음 눌렀을 때만 시작 요청을 보내고 이후 키 반복은 유지 여부만 알려 준다.

**연결**　arm.onclick → keydown → send → ESP32 pv_parse

**변경**　현재 탭 식별자와 장소를 기록한다. 바닥은 UART에 전달하지 않는다. 보드 요청은 새 고정 형식 한 가지다.

```c
    "    Object.assign(log,{surface:picked.surface,boot:state.boot,session:state.session,sel:selection});\n"
    "    send('GROUND2',',k='+state.ticket+',d=F,cps=500,start=90,ctl=PI_GROUND');\n"
```

### 751~802행 · configure

[751~802행](../../esp32_wifi_link/main/wifi_link_main.c#L751) 교체

**역할**　장소 선택에 따라 준비 버튼을 다시 계산한다.

**연결**　form.oninput → configure → controls

**변경**　기존 공중 시험별 항목 처리를 지우고 준비 후에는 변경을 차단한다.

```c
    "  function configure(){if(stage==='idle')controls()}\n"
```

### 658~690행 · receive

[658~690행](../../esp32_wifi_link/main/wifi_link_main.c#L658) 교체

**역할**　현재 회차의 상태가 목표와 일치하는지 확인하고 보정 기록을 복원한다.

**연결**　collect119 → receive → progress · invalid · end

**변경**　최근 두 행을 누적 순번에 대입한다. 같은 행은 한 번만 세고 빈 순번·다른 내용·시각·상한 횟수 불일치는 거부한다. 17회는 상한이며 완료에는 마지막 표본과 별도 정지 확인이 필요하다.

```c
    "    const n=x.updates,g=x.g;\n"
    "    if(x.ctl!==picked.ctl || x.goal!==500 || 'path' in x || 'goalR' in x ||\n"
    "       !uint(n) || n<lastUpdate || n>17 || !Array.isArray(g) ||\n"
    "       g.length!==2+Math.min(n,2) || !uint(g[0]) || !uint(g[1]) ||\n"
    "       (!n && (g[0] || g[1])) || (n && !g[0]))return invalid('시험 정보 불일치');\n"
    "    if(n){\n"
    "      const id=g[0]+'/'+g[1];\n"
    "      if(pairId && pairId!==id)return invalid('출발 정보 변경');\n"
    "      pairId=id;\n"
    "    }\n"
    "    for(let k=2;k<g.length;k++){\n"
    "      const i=n-g.length+k,r=g[k];\n"
    "      if(i>rows.length || !Array.isArray(r) || r.length!==6 || !r.every(uint))\n"
    "        return invalid('보정 기록 누락');\n"
    "      const [ms,at,l,rgt,lp,rp]=r;\n"
    "      if(ms<300 || at<ms || at-ms>20 || at>=2000 || !l || !rgt || l>=1000 || rgt>=1000 ||\n"
    "         !lp || !rp || lp>100 || rp>100 ||\n"
    "         (i && (ms-rows[i-1][0]<100 || ms-rows[i-1][0]>120)) ||\n"
    "         (rows[i] && r.some((v,j)=>v!==rows[i][j])))return invalid('보정 기록 불일치');\n"
    "      rows[i]=r;\n"
    "    }\n"
    "    if(x.capL!==rows.filter(r=>r[4]===100).length ||\n"
    "       x.capR!==rows.filter(r=>r[5]===100).length ||\n"
    "       (x.phase==='PASS' && (!n || rows[n-1][0]<1880)))return invalid('종료 기록 불일치');\n"
    "    lastUpdate=n;\n"
    "    $('compare').textContent='PI · 양쪽 500 CPS · 보고 '+n+'회 · 10% 출력 좌 '+x.capL+'회 / 우 '+x.capR+'회';\n"
```

### 549~557행 · end

[549~557행](../../esp32_wifi_link/main/wifi_link_main.c#L549) 교체

**역할**　완료·중단·통신 단절의 마지막 상태를 고정한다.

**연결**　receive · lost · invalid → end → 브라우저 Blob

**변경**　다음 시험 버튼을 계속 숨긴다. 종료 근거가 없거나 보정이 0건이어도 받은 기록을 남긴다. 저장 시 보드에 다시 접속하지 않는다.

```c
    "    if(selection){\n"
    "      log.result={title,hint,verified,phase:verified?state.phase:'UNCONFIRMED'};\n"
    "      const link=document.createElement('a');\n"
    "      link.id='save119';\n"
    "      link.download='ground119-'+log.surface+'-'+log.boot+'-'+log.session+'-'+selection+'.json';\n"
    "      link.href='#';\n"
    "      link.onclick=()=>{\n"
    "        if(link.href.startsWith('blob:'))URL.revokeObjectURL(link.href);\n"
    "        link.href=URL.createObjectURL(new Blob([JSON.stringify(log)],{type:'application/json'}));\n"
    "      };\n"
    "      link.textContent='PC 기록 저장 · '+rows.length+'회'+(verified?'':' · 결과 미확인')+\n"
    "        (log.overflow?' · 기록 초과':'');\n"
    "      $('again').before(link);\n"
    "    }\n"
```

### 502~512행 · controls

[502~512행](../../esp32_wifi_link/main/wifi_link_main.c#L502) 교체

**역할**　준비 전 사용자가 확인할 요청을 보여 준다.

**연결**　plan → controls → arm.onclick

**변경**　표시용 값을 전진 500/500, 출발 90/90, 2초로 통일하고 기존 장치 상태·티켓 잠금은 유지한다.

```c
    "    $('plan').textContent=p?'W · 양쪽 500 CPS · 출발 +90/+90‰ · 2초':'장소를 선택해 줘.';\n"
```

### 429~450행 · abortHint · total · deadline

[429~450행](../../esp32_wifi_link/main/wifi_link_main.c#L429) 교체

**역할**　중단 원인을 한글로 표시하고 화면에서 기다릴 단계 수와 시간을 계산한다.

**연결**　receive → abortHint → end / progress → total / receive · tick → deadline → release

**변경**　차이 초과는 앞선 궤도를 표시한다. total은 구동과 영점의 두 단계를 센다. deadline의 구동 구간은 2초와 기존 여유 20 ms다. 전후 대기 시간은 실제 구동 시간에 더해지지 않는다.

```c
    "function abortHint(x){\n"
    "  if(x.reason==='released' && releaseCause)return releaseCause+' · 출력 0 확인';\n"
    "  if(x.reason==='not_still')return '정지 대기 시간 초과';\n"
    "  if(x.reason==='output')return '출력 불일치';\n"
    "  if(x.reason==='model_guard')return '구동 허가 조건 불충족';\n"
    "  if(x.reason==='pair_mismatch')return '좌우 방향 응답 불일치';\n"
    "  if(x.reason==='rx_start')return '출발 직전에 처리 중인 수신 데이터가 있어 중단';\n"
    "  if(x.reason==='rx_attach')return '속도 제어로 전환할 때 처리 중인 수신 데이터가 있어 중단';\n"
    "  if(x.reason==='rx_update')return '출력을 바꾸기 직전에 처리 중인 수신 데이터가 있어 중단';\n"
    "  const side=['','왼쪽','오른쪽','양쪽'][x.sides];\n"
    "  if(x.reason==='ground_distance')return side+' 1,100카운트 도달';\n"
    "  if(x.reason==='ground_skew')return side+' 선행 · 좌우 차이 100카운트 도달';\n"
    "  if(x.reason==='ground_speed')return side+' 1,000 CPS 도달';\n"
    "  const issue={idle_moved:'비구동 궤도 움직임',no_start:'출발 실패',stopped:'회전 멈춤',reverse:'역방향',motion_unknown:'회전 미확인'}[x.reason];\n"
    "  return side && issue ? side+' '+issue+' · 엔코더' : (x.reason||'해제')+' · 출력 0 확인';\n"
    "}\n"
    "function total(p){\n"
    "  const n=1+(p.hi-p.lo)/p.step;\n"
    "  return p.restart?2*n:n+1;\n"
    "}\n"
    "function deadline(){\n"
    "  const n=1+(picked.hi-picked.lo)/picked.step;\n"
    "  const stepMs=2020;\n"
    "  return 2000+stepMs*n+2000*(picked.restart?n:1);\n"
    "}\n"
```

### 426~428행 · mount · 기록 버퍼와 collect119

[426~428행](../../esp32_wifi_link/main/wifi_link_main.c#L426) 교체

**역할**　PC에서 현재 탭이 받은 상태를 보관한다.

**연결**　port.bind → collect119 → receive → end

**변경**　시작 요청부터 한 회차만 담는다. 일반 상태와 조종 상태를 나누고 티켓을 제외한다. 상한을 넘으면 기록 오류로 표시한다. 파일 변환은 종료 후 사용자가 저장할 때만 한다.

```c
    "  let lateReply='',finalAt=null,releasePending=false;\n"
    "  const rows=[], log={version:119,states:[],telemetry:[],overflow:false};\n"
    "  let pairId=null;\n"
    "  function collect119(x){\n"
    "    const tel=x && x.source==='STM_UART';\n"
    "    if(selection && stage!=='done' && (tel || (x && x.kind==='pv_state'))){\n"
    "      const stream=tel?log.telemetry:log.states;\n"
    "      if(stream.length<512){\n"
    "        const copy={...x};\n"
    "        delete copy.ticket;\n"
    "        stream.push([Math.floor(now()),copy]);\n"
    "      }else log.overflow=true;\n"
    "    }\n"
    "    if(!tel)receive(x);\n"
    "  }\n"
```

### 345~405행 · plan · mount의 fresh

[345~405행](../../esp32_wifi_link/main/wifi_link_main.c#L345) 교체

**역할**　plan은 목표와 출발값을 한 곳에 고정한다. fresh는 상태가 최근이고 현재 단계에 맞는 출력인지 확인한다.

**연결**　surface → plan → controls · arm.onclick / receive → fresh → outputMatches

**변경**　장소를 고르기 전에는 준비할 수 없다. 전진 W 한 번으로 고정하고 이전 12% 예외를 제거한다. 150 ms 수신 기한은 유지한다.

```c
    "function plan(){\n"
    "  const surface=$('surface').value;\n"
    "  if(!['air','marble','carpet'].includes(surface))return null;\n"
    "  return {surface,ctl:'PI_GROUND',goal:500,key:'W',d:'F',value:90,\n"
    "    lo:90,hi:90,step:1,target:0,down:true,restart:false,seek:false};\n"
    "}\n"
    "function signed(n){return (n>0?'+':'−')+Math.abs(n)+'‰'}\n"
    "function mount(port) {\n"
    "  const now=port.now;\n"
    "  let state=null, stage='idle', picked=null, last=-Infinity, start=0, lastHold=0;\n"
    "  let request=0, selection=0, lastTicket=0, pending=0, confirmed=false, released=false;\n"
    "  const uint=n=>Number.isInteger(n)&&n>=0&&n<=4294967295;\n"
    "  const fresh=()=>state && now()-last>=0 && now()-last<150 && state.fresh &&\n"
    "    Math.abs(state.left)<=100 && Math.abs(state.right)<=100 &&\n"
    "    (selection && (state.phase==='RUNNING' || state.phase==='STOPPING')\n"
    "      ? outputMatches(state) : !state.left && !state.right && !state.lc && !state.rc);\n"
```

### 290~340행 · PAGE · 입력과 결과 영역

[290~340행](../../esp32_wifi_link/main/wifi_link_main.c#L290) 교체

**역할**　ESP32가 보내는 HTML에서 장소 선택, 준비와 해제 버튼, 속도와 결과를 표시한다.

**연결**　PAGE → plan → controls / receive → compare / end → 저장 링크

**변경**　공중·대리석·카펫 중 한 곳만 고른다. 장소에 따라 출력은 달라지지 않는다. 보정 횟수를 항상 보이게 하고, 결과를 저장할 때까지 탭을 유지해야 한다는 문구를 넣는다.

```c
    "<header><span>TMR　/　SENSOR-LINK 119</span><span id=\"source\">전진 전용</span></header>\n"
    "<h1>양쪽 직진 PI · 2초</h1>\n"
    "<p>준비한 장소를 선택해. W를 놓으면 중단해. 구동이 끝나면 먼저 안전하게 종료하고 이 탭에서 기록을 저장해.</p>\n"
    "<section><div><fieldset id=\"form\">\n"
    "<legend>측정 장소</legend>\n"
    "<label>장소<select id=\"surface\" autocomplete=\"off\">\n"
    "<option value=\"\">선택해 줘</option><option value=\"air\">공중 확인</option>\n"
    "<option value=\"marble\">대리석</option><option value=\"carpet\">카펫</option>\n"
    "</select></label><div id=\"plan\"></div>\n"
    "</fieldset>\n"
    "<div class=\"row\" style=\"margin-top:12px\"><button id=\"arm\" disabled>구동 시험 준비</button><button id=\"stop\" disabled>해제 · Space</button></div>\n"
    "</div>\n"
    "<article aria-live=\"polite\">\n"
    "<div id=\"phase\">상태 대기</div><div id=\"hint\">새 상태를 기다리고 있어.</div>\n"
    "<div id=\"comparison\"><small>보정 / 목표 속도 / 수신 기록</small>\n"
    "<div id=\"compare\">보고 대기</div></div><small>전환 순번</small><div id=\"counter\">0</div><small id=\"stepTitle\">요청 듀티</small><div id=\"next\">—</div><small id=\"valueTitle\">완료한 첫 단계</small><output id=\"value\">—</output>\n"
    "<div id=\"seekLog\" hidden><small id=\"seekCount\"></small><div id=\"missList\"></div></div>\n"
    "<div class=\"row\"><small>좌 / 우 CPS</small><span id=\"speed\">— / —</span></div><div class=\"row\"><small>좌 / 우 PWM</small><span id=\"pwm\">— / —</span></div>\n"
    "<button id=\"again\" type=\"button\" hidden>다음 시험 준비 화면</button></article>\n"
    "</section>\n"
    "<footer>기록은 이 탭의 메모리에만 남아. 저장 전 새로고침이나 탭 닫기를 피해야 해.</footer>\n"
```

### 268행 · PAGE · 탭 제목

[268행](../../esp32_wifi_link/main/wifi_link_main.c#L268) 교체

**역할**　브라우저에서 현재 열린 조종판을 식별한다.

**연결**　ESP32의 PAGE → Chrome 탭

**변경**　공중 시험 탭과 구분할 수 있도록 회차와 시간을 표시한다.

```c
    "<title>TMR 119 · 직진 PI 2초</title>\n"
```

<a id="checks"></a>

## 입력을 마친 뒤

네 파일을 대조하고 [두 보드 빌드](../../../assets/logs/sensor_design/2026-12-20_sensor_link_119/build.json)를 확인했다. 114회차 공중 시험 화면으로 지면 시험을 진행하지 않는다.

**PC에서 확인한 통과 기준**　[검사 기록](../../../assets/logs/sensor_design/2026-12-20_sensor_link_119/README.md)에서 실제 사례를 볼 수 있다. 정상은 2초 후 영점 전환과 두 차례 정지 보고 등 기존 절차를 통과한 2/2다. 첫 보정은 300 ms 이후, 다음 간격은 100~120 ms, 마지막은 1,880~1,999 ms다. 17회는 최대치다. 중단도 출력 0과 정지 확인이 별도로 필요하다. 보정이 17건이어도 종료 보고가 없으면 완료로 인정하지 않는다.

**나중에 실측할 때 기록하는 방식**　기존 조종 탭이 일반 상태와 보정 상태를 받아 별도로 보관한다. 장소는 기록용이다. ESP32가 최근 두 행을 함께 보내므로 한 건이 빠져도 다음 보고에서 복구할 수 있다. 같은 순번의 내용이 바뀌거나 순번이 비면 오류로 남긴다.

구동 종료와 전원 정리를 저장 때문에 늦추지 않는다. PC에서 결과 탭을 유지한 채 **PC 기록 저장**을 누르면 JSON이 저장된다. 연결이 끊겨도 열린 탭에서 저장 가능하다. 저장 전에 새로고침하거나 창을 닫으면 탭의 메모리 기록은 사라진다. 탭 자체가 종료되는 상황에 대한 자동 복구는 없다. [PC 판독기](../../../05_ROS2_Integration/bench/nav2_first_goal/ground119.py)는 이 파일만 읽고 네트워크를 열지 않는다.

**빌드 이후 검증**　다운로드, 모터 전원 분리 상태에서 준비 잠금, 공중 동작, 단독 전원 무구동 통신, 시험 공간과 이탈 방호를 순서대로 확인해야 한다. 지면에서의 실제 정지와 속도 추종은 미검증이다. [118회차 기준](../../../assets/logs/sensor_design/2026-12-20_sensor_link_118/README.md)대로 영상 분석과 실제 정지 거리·시간 측정은 이번 범위에서 제외한다.
