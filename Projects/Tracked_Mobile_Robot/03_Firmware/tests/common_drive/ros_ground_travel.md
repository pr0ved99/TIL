# DV1 지면 주행에서 2,100카운트 제한을 적용하는 범위

**2027-01-02 · STM32에 반영한 코드**　원본은 `e31595ec`다. 각 파일의 기존 행 번호를 썼으며 같은 파일은 아래쪽부터 표시했다. 이미 반영된 코드를 다시 입력할 필요는 없다. ESP32 소스와 보드 빌드 설정은 유지했다.

## 왜 약 18 cm에서 멈췄나

기존 [거리 함수](../../shared/air48.h#L48-L61)는 좌우 중 어느 한 축이 기준점에서 2,100카운트 이상 떨어지면 실패했다. [기존 두 기록](../../../assets/logs/sensor_design/2027-01-02_nav2_session/README.md)에서는 왼쪽이 2,101에 도달하자 STM32가 `distance`로 출력을 껐다. 진행 방향과 무관하게 축별 변위의 절댓값으로 판정한다. 2,100은 엔코더 카운트 단위다. 실제 차체의 이동 거리는 노면과 회전에 따라 달라진다.

| 시작 요청 | 적용할 기준 |
|---|---|
| DV1 · ROS 2 · 지면 G | 기존 시험 거리 제한 해제. 저장과 부호 반전이 가능한 범위까지 변위 기록 |
| DV1 · 브라우저, 기존 TRK183 시험 | 기존과 같이 한 축이라도 2,100 이상이면 차단 |
| 공중 또는 그 밖의 기존 시험 | 각 프로필의 기존 판정 유지 |

제어권을 받은 ROS 2 수동 주행과 Nav2는 같은 DV1 경로를 사용한다. 따라서 지면에서 두 경로 모두 변경된다. 공용 상수 `G179_DISTANCE`를 바꾸면 기존 시험의 동작까지 달라진다. 세션 시작 때 한 번만 적용 범위를 정하고, 주행 중 거리 판정을 통과하기 위해 기준점을 이동시키지 않는다.

## 신호가 흐르는 순서

1. `drive_handle_frame`이 BEGIN을 해석한다. `dv_open`이 기동 번호·세션·순번·상태를 검사하고 허용한 세션에만 제어 주체와 지면 조건을 저장한다.
2. `drive_check_safety`에서 `drive_monitor_motion`으로 엔코더 표본을 전달한다. 좌우 방향을 정규화한 뒤 새 변위와 직전 속도 창의 변위를 비교한다. 속도 창이 100~120 ms를 벗어나거나 계산한 속도가 다르면 `window`로 중단한다.
3. 명령 갱신 기한 200 ms, 설정한 출력 시간, 절대 속도 1,000 CPS 이상, 비상정지, 전압과 통신 이상, 엔코더 표본 검사를 유지한다. 기동 출력과 PI 계산은 변하지 않는다.
4. 종료하면 출력을 끄고 STM32의 `OUTPUT_OFF`와 `STOPPED` 회신으로 정지를 확인한다. USB와 Wi-Fi의 종료 기록에는 ROS 2 지면 세션에만 `src=R`을 넣는다. [PC 판독기](../../../04_PC_Serial_Control/tools/monitor_c46.py#L55-L76)는 이 표시가 있는 기록에서만 큰 변위를 읽는다. 이 표시는 구동을 허가하는 입력으로 사용하지 않는다.

## 1. trk_log

### 기존 코드

```c
static int trk_log(char *dst, unsigned size)
{
    return snprintf(dst,size,
        "TRK183,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "changes=%u,l=%d,r=%d,dl=%ld,dr=%ld\r\n",
        (unsigned long)dry44.id.base,air48.end_phase,(unsigned long)air48.on,
        (unsigned long)air48.off,(unsigned long)air48.end_ms,air48.reason,
        g179.updates,g179.axis[0].applied,g179.axis[1].applied,
        (long)g179.axis[0].progress,-(long)g179.axis[1].progress);
}
```

### 변경 이유와 교체 코드

- **역할** 종료 시점의 세션 번호, 사유, 마지막 좌우 PWM과 엔코더 순변화를 한 줄로 만든다.
- **연결** `drive_abort`에서 무선 큐에 넣을 때와 `air48_log`에서 USB로 읽을 때 같은 함수를 사용한다. 출력이 이미 꺼진 뒤에도 세션 구분을 읽을 수 있어야 한다.
- **변경** 기존의 마지막 두 숫자는 2,100 미만으로 해석됐다. ROS 2 지면 기록이면 `dl` 앞에 `src=R,`을 붙여 긴 변위를 구분한다. 나머지는 빈 문자열이 들어가 기존 기록과 같은 형식이다.
- **교체 범위** [track_controller.inc · 원본 182~191행](../../stm32_uart_mvp/Core/Src/track_controller.inc#L182-L191)의 trk_log. 함수 전체를 교체하고 바로 위 함수는 유지한다. [반영 후 182~192행](../../stm32_uart_mvp/Core/Src/track_controller.inc#L182-L192)

```c
static int trk_log(char *dst, unsigned size)
{
    return snprintf(dst,size,
        "TRK183,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "changes=%u,l=%d,r=%d,%sdl=%ld,dr=%ld\r\n",
        (unsigned long)dry44.id.base,air48.end_phase,(unsigned long)air48.on,
        (unsigned long)air48.off,(unsigned long)air48.end_ms,air48.reason,
        g179.updates,g179.axis[0].applied,g179.axis[1].applied,
        trk.ros_ground ? "src=R," : "",
        (long)g179.axis[0].progress,-(long)g179.axis[1].progress);
}
```

## 2. trk 상태 구조체

### 기존 코드

```c
static struct {
    track_control_plan_t plan;
    bool configured, tracking;
    int integral[2];
} trk;
```

### 변경 이유와 교체 코드

- **역할** 한 세션의 시험 계획과 제어 상태, 좌우 적분값을 저장한다.
- **연결** `dv_configure`와 기존 시험 시작 경로가 구조체를 0으로 초기화한다. `dv_open`이 새 값을 쓰고 `track_position`과 `trk_log`가 읽는다.
- **변경** 기존에는 지면 브라우저와 지면 ROS 2가 같은 거리 함수를 거쳤다. `ros_ground`를 추가해 현재 세션에만 예외를 부여한다. 다음 세션에 직전 권한이 남지 않는다.
- **교체 범위** [track_controller.inc · 원본 2~6행](../../stm32_uart_mvp/Core/Src/track_controller.inc#L2-L6)의 trk 상태 구조체. 익명 구조체 선언 전체를 교체한다. 첫 주석과 아래 `trk_abs`는 유지한다. [반영 후 2~6행](../../stm32_uart_mvp/Core/Src/track_controller.inc#L2-L6)

```c
static struct {
    track_control_plan_t plan;
    bool configured, tracking, ros_ground;
    int integral[2];
} trk;
```

## 3. dv_open

### 기존 코드

```c
static void dv_open(const drive_rx_begin_t *rx, uint32_t now)
{
    const drive_begin_t *b = &rx->begin;
    const sensor41_t *m = &pair41.msg;
    if (dry44.active || dry44.pending || dv_feedback_pending() || dv.ending || pair41.pending ||
        air48.log_pending || !m->round || b->offer != m->round ||
        b->session.stm_boot != m->stm || b->session.esp_boot != m->esp ||
        b->base <= s_last_seq || b->offer <= dry44.last_offer ||
        b->session.session_id <= dv.begin.session.session_id ||
        (dry44.bound_esp && (dry44.bound_esp != m->esp || s_last_seq != dry44.last_seq)) ||
        drive_check_safety(&now, false) || now - m->ms >= SENSOR41_WAIT) return;

    memset(&dv, 0, sizeof dv);
    dv.active = true;
    dv.begin = *b;
    dv.reply.report.session = b->session;
    dv.mailbox.remaining_ms = DRIVE_TARGET_VALID_MS;
    dv_configure(&b->config, b->surface);
    dry44.id = (link44_id_t){.esp=m->esp, .stm=m->stm, .session=b->session.session_id,
                              .base=b->base, .offer=m->round};
    dry44.bound_esp = m->esp;
    dry44.last_seq = b->base + LINK44_SPAN - 1U;
    dry44.last_offer = b->offer;
    dry44.errors = s_error_count;
    dry44.drops = ring_buffer_dropped(&s_rx_rb);
    dry44.left = s_encoder_sample.left_count;
    dry44.right = s_encoder_sample.right_count;
    memset(&g179, 0, sizeof g179);
    motor_output_stop_all();
    s_cmd_timeout_ms = LINK44_LEASE;
    s_state = ROBOT_ARMED;
    s_reason = ROBOT_REASON_NONE;
    s_encoder_arm_valid = true;
    s_encoder_arm_seq = b->base + 1U;
    s_last_seq = b->base;
    s_has_accepted_cmd = true;
    s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    air48.on = air48.off = 0;
    air48.last_sample = s_encoder_sample.sample_ms;
    air48.phase = A48_ARM;
    air48.since = air48.poll = dry44.stamp = now;
    dry44.active = true;
    dv_ack(b->base, rx->crc);
}
```

### 변경 이유와 교체 코드

- **역할** BEGIN의 요청이 유효한지 확인하고 시작 기준점, 세션 정보, 초기 상태와 승인 회신을 준비한다.
- **연결** `drive_handle_frame`이 해석된 BEGIN을 넘긴다. 기존 안전 검사 통과 후에만 `dv_configure`를 호출하고 이후의 감시와 종료 기록에서 쓸 상태를 남긴다.
- **변경** `dv_configure`는 `trk`를 지운다. 그래서 호출 직후에 ROS 2 소유자와 지면 G가 모두 맞을 때만 `ros_ground`를 켠다. 브라우저가 G를 선택해도 이 조건은 성립하지 않는다.
- **교체 범위** [drive_runtime.inc · 원본 156~199행](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L156-L199)의 dv_open. 함수 전체를 교체한다. 위쪽 `dv_configure`와 다음 함수는 유지한다. [반영 후 156~200행](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L156-L200)

```c
static void dv_open(const drive_rx_begin_t *rx, uint32_t now)
{
    const drive_begin_t *b = &rx->begin;
    const sensor41_t *m = &pair41.msg;
    if (dry44.active || dry44.pending || dv_feedback_pending() || dv.ending || pair41.pending ||
        air48.log_pending || !m->round || b->offer != m->round ||
        b->session.stm_boot != m->stm || b->session.esp_boot != m->esp ||
        b->base <= s_last_seq || b->offer <= dry44.last_offer ||
        b->session.session_id <= dv.begin.session.session_id ||
        (dry44.bound_esp && (dry44.bound_esp != m->esp || s_last_seq != dry44.last_seq)) ||
        drive_check_safety(&now, false) || now - m->ms >= SENSOR41_WAIT) return;

    memset(&dv, 0, sizeof dv);
    dv.active = true;
    dv.begin = *b;
    dv.reply.report.session = b->session;
    dv.mailbox.remaining_ms = DRIVE_TARGET_VALID_MS;
    dv_configure(&b->config, b->surface);
    trk.ros_ground = b->session.owner == DRIVE_OWNER_ROS2 && b->surface == 'G';
    dry44.id = (link44_id_t){.esp=m->esp, .stm=m->stm, .session=b->session.session_id,
                              .base=b->base, .offer=m->round};
    dry44.bound_esp = m->esp;
    dry44.last_seq = b->base + LINK44_SPAN - 1U;
    dry44.last_offer = b->offer;
    dry44.errors = s_error_count;
    dry44.drops = ring_buffer_dropped(&s_rx_rb);
    dry44.left = s_encoder_sample.left_count;
    dry44.right = s_encoder_sample.right_count;
    memset(&g179, 0, sizeof g179);
    motor_output_stop_all();
    s_cmd_timeout_ms = LINK44_LEASE;
    s_state = ROBOT_ARMED;
    s_reason = ROBOT_REASON_NONE;
    s_encoder_arm_valid = true;
    s_encoder_arm_seq = b->base + 1U;
    s_last_seq = b->base;
    s_has_accepted_cmd = true;
    s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    air48.on = air48.off = 0;
    air48.last_sample = s_encoder_sample.sample_ms;
    air48.phase = A48_ARM;
    air48.since = air48.poll = dry44.stamp = now;
    dry44.active = true;
    dv_ack(b->base, rx->crc);
}
```

## 4. track_position과 drive_monitor_motion

### 기존 코드

```c
/* In manual mode a slow or stationary driven track is an observation.
 * Every profile still checks the encoder sample, travel and absolute speed. */
static const char *drive_monitor_motion(encoder_sample_t e, uint32_t now, bool pending_irq)
{
    const bool run = air48.phase == A48_RUN, coast = air48.phase >= A48_COAST;
    const bool moving = run || coast;
    const int64_t raw[2] = {e.left_count, e.right_count};
    const int64_t origin[2] = {dry44.left, dry44.right};
    const int64_t cps[2] = {s_left_cps, -(int64_t)s_right_cps};
    g179_pos_t pos[2];
    bool changed = false;
    const uint32_t tick = air48.left_ms, dt = tick - g179.window;
    const bool window = moving && dt;
    if (window && (e.sample_ms != tick || dt < 100U || dt > 120U)) return "window";
#if TMR_GROUND180_ENABLED
    if (run && now - air48.on >= G180_LIMIT_MS) return "ramp_timeout";
#elif TMR_GROUND179_ENABLED
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
#endif
#if TMR_TRACK183_ENABLED
    if (run && trk.plan.text[1]=='A') {
        for (unsigned i=0;i<2;++i)
            if (!trk.plan.sign[i] && (raw[i]!=origin[i] || cps[i])) return "idle_moved";
    }
#elif TMR_AIR182_ENABLED
    /* With the chassis lifted, the unpowered left track must stay still. */
    if (raw[0] != origin[0] || cps[0]) return "idle_moved";
#endif
    if (pending_irq) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
    }
    for (unsigned i = 0; i < 2; ++i) {
        g179_axis_t *a = &g179.axis[i];
#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
        if (!g180_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
#else
        if (i ? raw[i] > origin[i] : raw[i] < origin[i]) return "reverse";
        const uint64_t distance = i ? (uint64_t)origin[i] - (uint64_t)raw[i] :
                                      (uint64_t)raw[i] - (uint64_t)origin[i];
        if (distance >= G179_DISTANCE) return "distance";
        pos[i] = (uint32_t)distance;
#endif
        if (!moving && (pos[i] || cps[i])) return "not_still";
        if (cps[i] >= G179_MAX_CPS || cps[i] <= -G179_MAX_CPS) return "speed";
        if (air48.last_sample == e.sample_ms &&
            (pos[i] != a->progress || cps[i] != a->cps)) return "sample";
        if (pending_irq) continue;
#if TMR_GROUND179_ENABLED
        if (coast && !air48.offered) {
            if (!g179_settling(a, pos[i], e.sample_ms, now)) return "reverse";
        } else if (pos[i] < a->progress || cps[i] < 0) return "reverse";
#endif
        if (window) {
            int32_t delta = (int32_t)pos[i] - (int32_t)a->anchor;
            if (delta * 1000 / (int32_t)dt != cps[i]) return "window";
#if TMR_GROUND179_ENABLED
            if (run && g179.good >= 2U && (!delta || !cps[i])) return "stalled";
#endif
            a->anchor = pos[i];
        } else if (moving && cps[i] != a->cps) return "window";
        if (pos[i] != a->progress || cps[i]) changed = true;
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
#if !TMR_MANUAL_ENABLED
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
#endif
    if (pending_irq) return NULL;
#if TMR_TRACK183_ENABLED
    if (run) {
        const char *failure=track_update_output(now,window,dt);
        if (failure) return failure;
    }
#elif TMR_GROUND180_ENABLED
    if (run) {
        const char *fault = g180_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND179_ENABLED
    if (run && window) {
        /* The first window can include time before PWM. Do not count it. */
        if (g179.good >= 2U) {
            if (g179.pending) return "rx_timeout";
            for (unsigned i = 0; i < 2; ++i) {
                g179_axis_t *a = &g179.axis[i];
                a->next = g179_pi(a, dt, g179.updates);
                if (!a->next || a->next > G179_CAP) return "pi";
            }
            g179.pending = true;
            g179.pending_ms = tick;
        } else {
            g179.good = g179.seen && cps[0] && cps[1] ? g179.good + 1U : 0U;
            g179.seen = true;
        }
    }
#endif
    if (window) g179.window = tick;
    if (coast) {
        if (changed) {
            if (air48.offered) return "moved_after_rest";
            air48.still = now;
        }
        if (air48.still - air48.off >= 1600U) return "coast";
        if (!air48.confirmed && now - air48.still >= 400U) return "quiet_timeout";
    }
    air48.last_sample = e.sample_ms;
    air48.poll = now;
    return NULL;
}
```

### 변경 이유와 교체 코드

- **역할** 각 엔코더의 위치 변화와 속도 표본을 검증한다. 유효하면 기존 출력 계산으로 넘기고, 실패 시 중단 사유를 반환한다.
- **연결** `drive_check_safety`가 전달한 좌우 원시 누계와 `dry44`의 기준점을 비교한다. 오른쪽은 입력 순서를 뒤집어 정규화하고 종료 기록 때 부호를 되돌린다.
- **변경** 새 함수는 ROS 2 지면에서만 부호 없는 64비트 차를 구한다. 오른쪽 부호 반전을 위해 ±2,147,483,647을 벗어난 값은 거부한다. 기존 시험은 `g180_position`을 호출한다. 긴 변위에도 뺄셈과 1,000배 연산이 넘치지 않게 `delta`는 빼기 전부터 64비트로 계산한다.
- **교체 범위** [drive_motion_monitor.inc · 원본 107~219행](../../stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L107-L219)의 track_position과 drive_monitor_motion. 기존 함수 위 주석부터 마지막 닫는 괄호까지 교체한다. 바로 위의 `#endif`는 유지한다. 새 보조 함수도 이 범위에 포함한다. [반영 후 107~236행](../../stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L107-L236)

```c
#if TMR_TRACK183_ENABLED
/* Only a validated ground ROS session can travel beyond the bench range.
 * Subtract in unsigned space. Both signed results must be safe to negate. */
static bool track_position(int64_t from, int64_t to, int32_t *pos)
{
    if (!trk.ros_ground) return g180_position(from, to, pos);
    const uint64_t magnitude = to < from ? (uint64_t)from - (uint64_t)to :
                                           (uint64_t)to - (uint64_t)from;
    if (magnitude > INT32_MAX) return false;
    *pos = to < from ? -(int32_t)magnitude : (int32_t)magnitude;
    return true;
}
#endif

/* In manual mode a slow or stationary driven track is an observation.
 * Every profile checks the encoder sample, position range and absolute speed. */
static const char *drive_monitor_motion(encoder_sample_t e, uint32_t now, bool pending_irq)
{
    const bool run = air48.phase == A48_RUN, coast = air48.phase >= A48_COAST;
    const bool moving = run || coast;
    const int64_t raw[2] = {e.left_count, e.right_count};
    const int64_t origin[2] = {dry44.left, dry44.right};
    const int64_t cps[2] = {s_left_cps, -(int64_t)s_right_cps};
    g179_pos_t pos[2];
    bool changed = false;
    const uint32_t tick = air48.left_ms, dt = tick - g179.window;
    const bool window = moving && dt;
    if (window && (e.sample_ms != tick || dt < 100U || dt > 120U)) return "window";
#if TMR_GROUND180_ENABLED
    if (run && now - air48.on >= G180_LIMIT_MS) return "ramp_timeout";
#elif TMR_GROUND179_ENABLED
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
#endif
#if TMR_TRACK183_ENABLED
    if (run && trk.plan.text[1]=='A') {
        for (unsigned i=0;i<2;++i)
            if (!trk.plan.sign[i] && (raw[i]!=origin[i] || cps[i])) return "idle_moved";
    }
#elif TMR_AIR182_ENABLED
    /* With the chassis lifted, the unpowered left track must stay still. */
    if (raw[0] != origin[0] || cps[0]) return "idle_moved";
#endif
    if (pending_irq) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
    }
    for (unsigned i = 0; i < 2; ++i) {
        g179_axis_t *a = &g179.axis[i];
#if TMR_TRACK183_ENABLED
        if (!track_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
#elif TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
        if (!g180_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
#else
        if (i ? raw[i] > origin[i] : raw[i] < origin[i]) return "reverse";
        const uint64_t distance = i ? (uint64_t)origin[i] - (uint64_t)raw[i] :
                                      (uint64_t)raw[i] - (uint64_t)origin[i];
        if (distance >= G179_DISTANCE) return "distance";
        pos[i] = (uint32_t)distance;
#endif
        if (!moving && (pos[i] || cps[i])) return "not_still";
        if (cps[i] >= G179_MAX_CPS || cps[i] <= -G179_MAX_CPS) return "speed";
        if (air48.last_sample == e.sample_ms &&
            (pos[i] != a->progress || cps[i] != a->cps)) return "sample";
        if (pending_irq) continue;
#if TMR_GROUND179_ENABLED
        if (coast && !air48.offered) {
            if (!g179_settling(a, pos[i], e.sample_ms, now)) return "reverse";
        } else if (pos[i] < a->progress || cps[i] < 0) return "reverse";
#endif
        if (window) {
            const int64_t delta = (int64_t)pos[i] - (int64_t)a->anchor;
            if (delta * 1000 / (int32_t)dt != cps[i]) return "window";
#if TMR_GROUND179_ENABLED
            if (run && g179.good >= 2U && (!delta || !cps[i])) return "stalled";
#endif
            a->anchor = pos[i];
        } else if (moving && cps[i] != a->cps) return "window";
        if (pos[i] != a->progress || cps[i]) changed = true;
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
#if !TMR_MANUAL_ENABLED
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
#endif
    if (pending_irq) return NULL;
#if TMR_TRACK183_ENABLED
    if (run) {
        const char *failure=track_update_output(now,window,dt);
        if (failure) return failure;
    }
#elif TMR_GROUND180_ENABLED
    if (run) {
        const char *fault = g180_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND179_ENABLED
    if (run && window) {
        /* The first window can include time before PWM. Do not count it. */
        if (g179.good >= 2U) {
            if (g179.pending) return "rx_timeout";
            for (unsigned i = 0; i < 2; ++i) {
                g179_axis_t *a = &g179.axis[i];
                a->next = g179_pi(a, dt, g179.updates);
                if (!a->next || a->next > G179_CAP) return "pi";
            }
            g179.pending = true;
            g179.pending_ms = tick;
        } else {
            g179.good = g179.seen && cps[0] && cps[1] ? g179.good + 1U : 0U;
            g179.seen = true;
        }
    }
#endif
    if (window) g179.window = tick;
    if (coast) {
        if (changed) {
            if (air48.offered) return "moved_after_rest";
            air48.still = now;
        }
        if (air48.still - air48.off >= 1600U) return "coast";
        if (!air48.confirmed && now - air48.still >= 400U) return "quiet_timeout";
    }
    air48.last_sample = e.sample_ms;
    air48.poll = now;
    return NULL;
}
```

## PC에서 확인한 기준

- [모의 보드 검사](../track_183/test_drive_runtime.py)에서 지면 ROS 2의 전진·후진·좌회전·우회전이 기존 거리 경계를 넘어도 새 BEGIN 없이 유지되고 RELEASE로 끝나야 한다. 같은 조건의 브라우저는 `distance`로 멈춰야 한다.
- 경계를 넘은 뒤 명령 갱신이 끊기면 `TARGET_EXPIRED`, 설정 시간이 지나면 `TIME_LIMIT`으로 출력을 꺼야 한다. [기록기 검사](../../../04_PC_Serial_Control/tests/test_monitor_wifi183.py)에서 표시가 없거나 값이 범위를 벗어나면 긴 기록을 거부해야 한다.
- [60 cm 모의 주행 두 건](../../../assets/logs/sensor_design/2027-01-02_nav2_travel/README.md)에서 양축 모두 2,100을 넘고 Nav2 성공, 좌우 출력과 속도 0, 제어권 반납, 재출발 없음까지 확인했다. PC 모의 주행은 실제 로봇의 안전 거리나 제동 성능을 검증하지 않는다.
