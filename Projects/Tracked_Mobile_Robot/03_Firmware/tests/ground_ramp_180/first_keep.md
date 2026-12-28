# GND180 · 첫 출력을 허용할 때 UART 처리가 겹친 경우

**당시 STM32 수정본 `7a806dba`의 기록이다.** 현재 설치된 [Z50 변경](cut_on_hit.md)에 이 수정이 포함돼 있다. 다시 입력할 필요가 없다. 기존 93730f7d와 비교한 문서다. [시험 기록](../../../assets/logs/sensor_design/2026-12-28_sensor_link_180/carpet_D/README.md)에서 첫 PWM 이전에 멈췄고, 기동 듀티 표본은 없다. 마지막으로 확인한 KEEP은 중단 30 ms 전에 수락됐다. 기존 first_keep 하나로는 미완성 수신과 회신 대기를 분리할 수 없다.

출발 전 400 ms는 유지한다. ESP32에서 허용하는 출력 관측 구간은 START부터 920 ms 미만이다. 기존 출력 기한 500 ms를 그대로 두고 첫 쓰기 시점을 400 ms 이상 420 ms 미만으로 한정했다. 대기는 주 루프에 제어를 돌려주는 방식이며 그동안 PWM은 0이다. D 해제·통신 이상·비상정지와 기존 보호 조건이 우선한다. 이미 시험이 끝났다면 다시 시작하지 않는다.

## 1. ground180.inc · 기동 전 순번 보관

**기존 코드**　[설치판 stm32_uart_mvp/Core/Src/ground180.inc 3~8행](https://github.com/pr0ved99/TIL/blob/93730f7d8a37205eab49a2913fb4a3ce90d3e315/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground180.inc#L3-L8)

```c
_Static_assert(G180_CAP <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G180_LIMIT_MS <= GROUND_BOOST_MS, "GD2 output bounds");
static struct {
    uint32_t start, anchor_ms, anchor[2];
    unsigned hit[2], halves, keep;
    unsigned char dt[2 * G180_LEVELS], counts[2 * G180_LEVELS][2];
```

**변경 판단**　수신 중이던 바이트가 단순히 사라진 것만으로는 정상 KEEP을 받았는지 알 수 없다.

### 교체 코드 · 반영본

**역할**　단계별 관측과 첫 출력 전 수신 상태를 보관한다.

**연결**　link44_request가 새 SEL에서 구조체 전체를 0으로 초기화한다. g180_start_ready가 시작 전 순번을 읽고 쓴다.

**변경**　start_rx_index를 추가해 수신 도중에 관측한 순번과 이후 수락한 순번을 비교한다.

**교체 범위**　[반영 후 stm32_uart_mvp/Core/Src/ground180.inc 3~8행](https://github.com/pr0ved99/TIL/blob/7a806dba2eec6c486cc61bc07a23f18fc44df572/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground180.inc#L3-L8)　기존 3~8행만 교체한다. 앞뒤 코드는 유지한다.

```c
_Static_assert(G180_CAP <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G180_LIMIT_MS <= GROUND_BOOST_MS, "GD2 output bounds");
static struct {
    uint32_t start, anchor_ms, anchor[2];
    unsigned hit[2], halves, keep, start_rx_index;
    unsigned char dt[2 * G180_LEVELS], counts[2 * G180_LEVELS][2];
```

## 2. air48.inc · g180_start_ready와 air48_start

**기존 코드**　[설치판 stm32_uart_mvp/Core/Src/air48.inc 292~375행](https://github.com/pr0ved99/TIL/blob/93730f7d8a37205eab49a2913fb4a3ce90d3e315/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L292-L375)

```c
/* Only after the RX queue has been serviced. A partial frame vetoes
 * the first write. ZERO has already settled both direction pins at PWM 0. */
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
#if TMR_PIVOT_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = air48_guard(&now, false);
        if (why) { air48_trip(why); return; }
        if (!g179.pending || air48.phase != A48_RUN) return;
        if (now - air48.on >= G179_SECONDS * 1000U) { link44_poll(now); return; }
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_GROUND180_ENABLED
        /* Never increase on the same KEEP that authorized the last write. */
        if (dry44.index == g180.keep && at - g179.pending_ms <= 5U) return;
        if (!g180_can_write(at, l, r)) {
            air48_trip("ramp_deadline");
            return;
        }
#else
        if (at - g179.pending_ms > 5U || at - air48.on >= G179_SECONDS * 1000U ||
            (!g179.updates && at - air48.on >= GROUND_BOOST_MS) ||
            l <= 0 || r <= 0 || l > G179_CAP || r > G179_CAP) {
            air48_trip("pi_deadline");
            return;
        }
#endif
        if (motor_output_set_signed(l, -r) != HAL_OK || ring_buffer_available(&s_rx_rb)) {
            air48_trip("write");
            return;
        }
        g179.axis[0].applied = l;
        g179.axis[1].applied = r;
#if TMR_GROUND180_ENABLED
        g180_begin(at);
#else
        if (g179.updates == 0U) {
            g179.first_ms = at - air48.on;
            g179.first[0] = (unsigned)l;
            g179.first[1] = (unsigned)r;
        }
#endif
        ++g179.updates;
        g179.pending = false;
        link44_poll(HAL_GetTick());
        return;
    }
#endif
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
    const char *why = air48_guard(&now, false);
    if (why) { air48_trip(why); return; }
    if (now - dry44.stamp >= 220U || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#if TMR_PIVOT_ENABLED
    g179.window = air48.left_ms;
    g179.axis[0].applied = g179.axis[1].applied = G179_START;
    const int l = G179_START, r = -G179_START;
#else
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    const int l = left ? pm : 0, r = left ? 0 : pm;
#endif
#if TMR_GROUND180_ENABLED
    g180_begin(now);
#endif
    air48.on = now;
    air48.phase = A48_RUN;
    air48.baseline = air48.prev;
    if (motor_output_set_signed(l, r) != HAL_OK ||
        ring_buffer_available(&s_rx_rb)) {
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
}
```

**변경 판단**　기존 코드는 400 ms 경계에서 송수신 처리가 겹치면 유효한 KEEP을 앞서 받았어도 즉시 종료했다. 새 코드는 수신을 마칠 때까지 첫 쓰기를 보류한다.

### 교체 코드 · 반영본

**역할**　g180_start_ready가 첫 출력에 필요한 통신 조건을 판정한다. air48_start가 첫 쓰기와 이후 단계 변경을 담당한다.

**연결**　uart_mvp_process가 수신을 처리한 뒤 호출한다. 첫 쓰기 직전 air48_guard 앞뒤로 확인하며, 대기 중에는 기존 UART·비상정지·출력 감시 루프가 계속 돈다.

**변경**　수신 중이었으면 다음 유효한 KEEP이 수락돼야 하고, 회신이 송신 큐에서 빠져야 한다. 누락·만료는 즉시 중단한다. START 후 420 ms에 도달하면 출력 없이 중단한다. 이후 듀티 단계와 ESP32 코드는 유지한다.

**교체 범위**　[반영 후 stm32_uart_mvp/Core/Src/air48.inc 292~408행](https://github.com/pr0ved99/TIL/blob/7a806dba2eec6c486cc61bc07a23f18fc44df572/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L292-L408)　기존 292~375행만 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND180_ENABLED
/* KEEP may straddle the end of the 400 ms zero-output interval. Return
 * to the UART loop at PWM 0. Fit inside the ESP's 420 + 500 ms envelope.
 * Never renew the deadline or accept a partial line as a fresh KEEP. */
static bool g180_start_ready(uint32_t now)
{
    if (dry44.index <= 4U || now - dry44.stamp >= 220U) {
        air48_trip(dry44.index <= 4U ? "start_missing" : "start_stale");
        return false;
    }
    if (s_line_len || ring_buffer_available(&s_rx_rb))
        g180.start_rx_index = dry44.index;
    /* After observing incoming bytes, require a validated next request.
     * Cancellation or a malformed request terminates the active session. */
    const bool receiving = dry44.index <= g180.start_rx_index;
    if (now - air48.since >= 420U) {
        air48_trip(receiving ? "start_rx" :
                   dry44.pending ? "start_reply" : "start_late");
        return false;
    }
    return !receiving && !dry44.pending;
}
#endif

/* Only after the RX queue has been serviced. A partial frame vetoes
 * the first write. ZERO has already settled both direction pins at PWM 0. */
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
#if TMR_PIVOT_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = air48_guard(&now, false);
        if (why) { air48_trip(why); return; }
        if (!g179.pending || air48.phase != A48_RUN) return;
        if (now - air48.on >= G179_SECONDS * 1000U) { link44_poll(now); return; }
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_GROUND180_ENABLED
        /* Never increase on the same KEEP that authorized the last write. */
        if (dry44.index == g180.keep && at - g179.pending_ms <= 5U) return;
        if (!g180_can_write(at, l, r)) {
            air48_trip("ramp_deadline");
            return;
        }
#else
        if (at - g179.pending_ms > 5U || at - air48.on >= G179_SECONDS * 1000U ||
            (!g179.updates && at - air48.on >= GROUND_BOOST_MS) ||
            l <= 0 || r <= 0 || l > G179_CAP || r > G179_CAP) {
            air48_trip("pi_deadline");
            return;
        }
#endif
        if (motor_output_set_signed(l, -r) != HAL_OK || ring_buffer_available(&s_rx_rb)) {
            air48_trip("write");
            return;
        }
        g179.axis[0].applied = l;
        g179.axis[1].applied = r;
#if TMR_GROUND180_ENABLED
        g180_begin(at);
#else
        if (g179.updates == 0U) {
            g179.first_ms = at - air48.on;
            g179.first[0] = (unsigned)l;
            g179.first[1] = (unsigned)r;
        }
#endif
        ++g179.updates;
        g179.pending = false;
        link44_poll(HAL_GetTick());
        return;
    }
#endif
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
#if TMR_GROUND180_ENABLED
    if (!g180_start_ready(now)) return;
#else
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#endif
    const char *why = air48_guard(&now, false);
    if (why) { air48_trip(why); return; }
#if TMR_GROUND180_ENABLED
    now = HAL_GetTick();
    if (!g180_start_ready(now)) return;
#else
    if (now - dry44.stamp >= 220U || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#endif
#if TMR_PIVOT_ENABLED
    g179.window = air48.left_ms;
    g179.axis[0].applied = g179.axis[1].applied = G179_START;
    const int l = G179_START, r = -G179_START;
#else
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    const int l = left ? pm : 0, r = left ? 0 : pm;
#endif
#if TMR_GROUND180_ENABLED
    g180_begin(now);
#endif
    air48.on = now;
    air48.phase = A48_RUN;
    air48.baseline = air48.prev;
    if (motor_output_set_signed(l, r) != HAL_OK ||
        ring_buffer_available(&s_rx_rb)) {
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
}
```

## 판정과 남은 확인

| STM32 중단 사유 | 의미 |
|---|---|
| `start_missing` | 첫 KEEP을 수락하지 못함 |
| `start_stale` | 직전 수락 후 220 ms 이상 경과 |
| `start_rx` | 수신 중이던 요청을 기한 안에 수락하지 못함 |
| `start_reply` | 기한까지 회신이 송신 대기 상태 |
| `start_late` | 수신·회신 대기는 없으나 출발 기한 도달 |

PC 검사는 사용자 요청으로 생략했다. 사용자가 `7a806dba`를 빌드하고 Run했다. [두 번째 시험](../../../assets/logs/sensor_design/2026-12-28_sensor_link_180/carpet_D_02/README.md)에서 START 400 ms 뒤 첫 PWM을 확인했다. 이번에는 추가 대기 시간을 쓰지 않았고, 출력 345 ms 뒤 좌우 진행량 차이로 중단했다. 시작 여부와 기동 성공은 구분한다. 기동 성공은 두 축 모두 연속 두 구간을 통과한 단계와 정지 증거가 있을 때만 인정한다. 수신이 미완성인 채 기한이 지나면 출력이 0이어야 한다. 과전류·과열 자동 차단은 없다.
