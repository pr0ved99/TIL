# DV1 주행 중 회신 대기 분리 · 함수별 변경 코드

[동작 원리와 PC 재현 결과](drive_mailbox.md) · [새 검사](../track_183/test_drive_mailbox.py)

기존 범위는 수정 전 `79e13967`의 소스로, 교체 후 범위는 `cf2df20f`의 소스로 연결된다. 네 파일에 이미 반영했으므로 다시 입력할 필요는 없다. 공백 줄을 포함하여 다음 블록을 모두 교체하면 변경 후 파일과 일치한다.

## drive_runtime.inc

### 1. dv · dv_deadline

**기존 코드**　7~24행

~~~c
static struct {
    bool active, ending, started, changing, event, queued_ack;
    drive_begin_t begin;
    drive_feedback_frame_t ack, reply;
    drive_speed_target_t target;
    uint32_t budget, ack_ms, first_on, selected, sampled, idle_since;
    int64_t left, right;
    unsigned quiet;
} dv;

static const char *dv_deadline(uint32_t now)
{
    if (!dv.active) return NULL;
    if (now - dry44.stamp >= dv.budget) return "target_expired";
    unsigned limit = dv.begin.config.time_limit_s;
    if (dv.started && limit && now - dv.first_on >= 1000U * limit) return "time";
    return NULL;
}
~~~

**교체 코드**

- **역할**　DV1 한 세션의 시작 설정, 마지막 회신, 속도 목표와 기한을 보관한다.
- **연결**　dv_open과 dv_set이 넣은 값을 air48_input_fault가 검사한다.
- **변경**　세션·순번·좌우 CPS와 남은 수명을 한 묶음으로 관리한다. pi_dt는 계산할 속도 구간의 길이다. 기한의 기준 시각은 계속 dry44.stamp를 쓴다.
- **교체 범위**　[drive_runtime.inc 기존 7~24행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L7-L24)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 7~26행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L7-L26)이다.

~~~c
/* Main loop is the only reader and writer. The ISR only queues bytes.
 * SET replaces one validated target. The control window consumes it once. */
static struct {
    bool active, ending, started, changing;
    drive_begin_t begin;
    drive_feedback_frame_t ack, reply;
    drive_timed_target_t mailbox;
    uint32_t ack_ms, first_on, pi_dt, sampled, idle_since;
    int64_t left, right;
    unsigned quiet;
} dv;

static const char *dv_deadline(uint32_t now)
{
    if (!dv.active) return NULL;
    if (now - dry44.stamp >= dv.mailbox.remaining_ms) return "target_expired";
    unsigned limit = dv.begin.config.time_limit_s;
    if (dv.started && limit && now - dv.first_on >= 1000U * limit) return "time";
    return NULL;
}
~~~

### 2. dv_publish → dv_feedback_pending · dv_take_feedback · dv_ack · dv_event

**기존 코드**　26~60행

~~~c
/* Prioritize A over E. An event can be coalesced into a later ACK. */
static void dv_publish(void)
{
    if (!dv.event || dry44.pending) return;
    drive_feedback_frame_t *f = &dv.reply;
    ++f->reply_seq;
    int n = drive_format_feedback(dry44.reply, sizeof dry44.reply, &dv.begin, f);
    dv.event = false;
    if (!n) {
        if (dv.active) air48_trip("dv_format");
        return;
    }
    if (f->kind == 'A') {
        dv.ack = *f;
        dv.ack_ms = HAL_GetTick();
    }
    dv.queued_ack = f->kind == 'A';
    dry44.pending = (uint16_t)n;
}

static void dv_ack(uint32_t tx, uint16_t crc)
{
    dv.reply.kind = 'A';
    dv.reply.request_tx = tx;
    dv.reply.request_crc = crc;
    dv.event = true;
    dv_publish();
}

static void dv_event(drive_reply_state_t state)
{
    dv.reply.kind = 'E';
    dv.reply.report.state = state;
    dv.event = true;
}
~~~

**교체 코드**

- **역할**　요청에 대한 직접 회신 A와 후속 상태 통지 E를 관리한다.
- **연결**　dv_ack가 요청 번호와 CRC를 잡아 두고 uart_tx_poll이 빈 송신 버퍼를 넘긴다.
- **변경**　미리 만든 회신이 dry44.pending을 차지하면 출력도 기다렸다. 이제 A가 대기 중이면 최신 상태만 갱신하고 송신할 때 순번을 매긴다. 다음 SET의 시간 계산에는 A가 대기한 시간도 포함한다.
- **교체 범위**　[drive_runtime.inc 기존 26~60행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L26-L60)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 28~63행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L28-L63)이다.

~~~c
/* DV1 allows one outstanding request. Keep its reference while folding
 * newer state into an unsent A. Once dequeued, the UART owns a byte copy. */
static bool dv_feedback_pending(void)
{
    return dv.reply.kind != 0;
}

static uint16_t dv_take_feedback(char *out, size_t size)
{
    drive_feedback_frame_t *f = &dv.reply;
    ++f->reply_seq;
    int n = drive_format_feedback(out, size, &dv.begin, f);
    if (!n) {
        f->kind = 0;
        if (dv.active) air48_trip("dv_format");
        return 0;
    }
    if (f->kind == 'A') dv.ack = *f;
    f->kind = 0;
    return (uint16_t)n;
}

static void dv_ack(uint32_t tx, uint16_t crc)
{
    dv.reply.kind = 'A';
    dv.reply.request_tx = tx;
    dv.reply.request_crc = crc;
    /* Include the TX wait in the next SET's transit bound. */
    dv.ack_ms = HAL_GetTick();
}

static void dv_event(drive_reply_state_t state)
{
    if (!dv_feedback_pending()) dv.reply.kind = 'E';
    dv.reply.report.state = state;
}
~~~

### 3. dv_off

**기존 코드**　76~81행

~~~c
    dv.active = false;
    dv.ending = true;
    g179.pending = false;
    trk.integral[0] = trk.integral[1] = 0;
    dv.target = (drive_speed_target_t){0};
    drive_feedback_t *r = &dv.reply.report;
~~~

**교체 코드**

- **역할**　종료된 세션의 출력을 다시 적용할 수 없게 하고 종료 사유를 남긴다.
- **연결**　air48_trip이 양쪽 PWM을 내린 뒤 호출한다.
- **변경**　목표와 미처리 속도 구간을 함께 버린다. 이미 접수한 번호와 실제 적용 번호, 보내지 못한 회신의 요청 정보는 남긴다.
- **교체 범위**　[drive_runtime.inc 기존 76~81행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L76-L81)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 79~85행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L79-L85)이다.

~~~c
    dv.active = false;
    dv.ending = true;
    g179.pending = false;
    trk.integral[0] = trk.integral[1] = 0;
    dv.mailbox = (drive_timed_target_t){0};
    dv.pi_dt = 0;
    drive_feedback_t *r = &dv.reply.report;
~~~

### 4. dv_observe_stop

**기존 코드**　112~122행

~~~c
    dv.sampled = air48.left_ms;
    if (dv.quiet < 2U) ++dv.quiet;
    if (dv.quiet < 2U || now - dv.idle_since < 100U || dv.event) return;
    if (dv.ending) {
        dv.ending = false;
        dv_event(DRIVE_REPLY_STOPPED);
    } else if (!dv.target.left_cps && !dv.target.right_cps &&
               dv.reply.report.state != DRIVE_REPLY_STOPPED) {
        dv_event(DRIVE_REPLY_STOPPED);
    }
}
~~~

**교체 코드**

- **역할**　서로 다른 두 속도 구간에서 정지를 확인한다.
- **연결**　link44_poll이 표본을 확인하고 dv_event로 STOPPED를 예약한다.
- **변경**　OUTPUT_OFF가 아직 송신 대기 중이면 STOPPED로 덮지 않는다. 일시 정지 조건도 최신 목표에서 읽는다.
- **교체 범위**　[drive_runtime.inc 기존 112~122행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L112-L122)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 116~126행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L116-L126)이다.

~~~c
    dv.sampled = air48.left_ms;
    if (dv.quiet < 2U) ++dv.quiet;
    if (dv.quiet < 2U || now - dv.idle_since < 100U || dv_feedback_pending()) return;
    if (dv.ending) {
        dv.ending = false;
        dv_event(DRIVE_REPLY_STOPPED);
    } else if (!dv.mailbox.update.target.left_cps && !dv.mailbox.update.target.right_cps &&
               dv.reply.report.state != DRIVE_REPLY_STOPPED) {
        dv_event(DRIVE_REPLY_STOPPED);
    }
}
~~~

### 5. dv_open

**기존 코드**　145~162행

~~~c
static void dv_open(const drive_rx_begin_t *rx, uint32_t now)
{
    const drive_begin_t *b = &rx->begin;
    const sensor41_t *m = &pair41.msg;
    if (dry44.active || dry44.pending || dv.ending || pair41.pending ||
        air48.log_pending || !m->round || b->offer != m->round ||
        b->session.stm_boot != m->stm || b->session.esp_boot != m->esp ||
        b->base <= s_last_seq || b->offer <= dry44.last_offer ||
        b->session.session_id <= dv.begin.session.session_id ||
        (dry44.bound_esp && (dry44.bound_esp != m->esp || s_last_seq != dry44.last_seq)) ||
        air48_guard(&now, false) || now - m->ms >= SENSOR41_WAIT) return;

    memset(&dv, 0, sizeof dv);
    dv.active = true;
    dv.begin = *b;
    dv.reply.report.session = b->session;
    dv.budget = DRIVE_TARGET_VALID_MS;
    dv_configure(&b->config, b->surface);
~~~

**교체 코드**

- **역할**　새 BEGIN의 기동 번호·세션·제안 번호와 준비 상태를 확인한다.
- **연결**　dv_line이 유효한 BEGIN을 넘기고 승인 후 첫 SET을 기다린다.
- **변경**　이전 회신이 송신 대기 중이면 새 세션을 열지 않는다. 최초 목표 수명을 새 저장 위치에 설정한다.
- **교체 범위**　[drive_runtime.inc 기존 145~162행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L145-L162)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 149~166행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L149-L166)이다.

~~~c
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
        air48_guard(&now, false) || now - m->ms >= SENSOR41_WAIT) return;

    memset(&dv, 0, sizeof dv);
    dv.active = true;
    dv.begin = *b;
    dv.reply.report.session = b->session;
    dv.mailbox.remaining_ms = DRIVE_TARGET_VALID_MS;
    dv_configure(&b->config, b->surface);
~~~

### 6. dv_sign · dv_queue_pi · dv_compute_pi

**기존 코드**　190~190행

~~~c
static int dv_sign(int v) { return (v > 0) - (v < 0); }
~~~

**교체 코드**

- **역할**　완전한 속도 구간을 예약하고 수신 처리 뒤 최신 목표로 한 번만 적분한다.
- **연결**　trk_update가 구간을 예약한다. air48_start가 dv_compute_pi를 불러 적용할 출력과 순번을 얻는다.
- **변경**　계산을 예약할 때 20 ms 기한을 시작한다. 계산 도중 수신이 시작되면 적분을 되돌리고 같은 기한 안에서 수신부터 처리한다. 기존 dv_sign 아래에 두 함수를 추가한다.
- **교체 범위**　[drive_runtime.inc 기존 190~190행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L190-L190)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 194~233행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L194-L233)이다.

~~~c
static int dv_sign(int v) { return (v > 0) - (v < 0); }

/* Reserve the validated speed window even if a SET is crossing its edge.
 * RX can update the target, but cannot restart this 20 ms deadline. */
static bool dv_queue_pi(uint32_t now, uint32_t dt)
{
    if (!dv.active) return false;
    dv.pi_dt = dt;
    g179.pending_ms = now;
    g179.pending = true;
    return true;
}

/* After draining RX, use the sequence and both goals from one snapshot.
 * A byte arriving during PI defers this window without integrating twice. */
static const char *dv_compute_pi(uint32_t *selected)
{
    const drive_target_update_t input = dv.mailbox.update;
    const drive_speed_target_t v = input.target;
    if (!input.target_seq || !drive_session_matches(&dv.begin.session, &input.session) ||
        dv_sign(v.left_cps) != trk.plan.sign[0] || dv_sign(v.right_cps) != trk.plan.sign[1])
        return "track_write";
    trk.plan.goal[0] = trk_abs(v.left_cps);
    trk.plan.goal[1] = trk_abs(v.right_cps);
    const int previous[2] = {trk.integral[0], trk.integral[1]};
    int next[2];
    const char *why = trk_speed_pair(next, dv.pi_dt);
    if (why) return why;
    if (ring_buffer_available(&s_rx_rb)) {
        trk.integral[0] = previous[0];
        trk.integral[1] = previous[1];
        return NULL; /* Leave selected zero and the original deadline intact. */
    }
    dv.pi_dt = 0;
    trk.tracking = true;
    g179.axis[0].next = next[0];
    g179.axis[1].next = next[1];
    *selected = input.target_seq;
    return NULL;
}
~~~

### 7. dv_set

**기존 코드**　192~250행

~~~c
/* Reversals and starting a previously idle axis require a zero-output
 * interval. A single-axis zero can drop just that channel immediately. */
static void dv_set(const drive_rx_set_t *s, uint32_t now)
{
    const char *fault = air48_guard(&now, false);
    if (fault) { air48_trip(fault); return; }
    uint32_t left = drive_remaining_ms(dv.budget, now - dry44.stamp);
    drive_set_check_t check = drive_check_received_set(&dv.begin, &dv.ack, left, s,
        (uint64_t)(now - dv.ack_ms) + 2U);
    if (check.action == DRIVE_SET_EXPIRED) { air48_trip("target_expired"); return; }
    if (check.action != DRIVE_SET_ACCEPT || (dry44.pending && dv.queued_ack)) return;
    /* An unsent E may yield to A. Its applied number survives in the new A. */
    dry44.pending = 0;
    dv.budget = check.remaining_ms;
    dry44.stamp = s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    s_last_seq = s->tx;
    dv.target = s->command.update.target;
    drive_feedback_t *r = &dv.reply.report;
    r->accepted_seq = s->command.update.target_seq;
    r->state = DRIVE_REPLY_ACCEPTED;
    int v[] = {dv.target.left_cps, dv.target.right_cps};
    bool zero = !v[0] && !v[1];
    bool change = zero;
    for (unsigned i=0; i<2; ++i)
        if (v[i] && dv_sign(v[i]) != trk.plan.sign[i]) change = true;
    if (change && !dv.changing) {
        motor_output_stop_all();
        air48.on = air48.off = 0;
        dv.changing = true;
        dv_reset_still(now);
        memset(&g179, 0, sizeof g179);
        trk.tracking = false;
        trk.integral[0] = trk.integral[1] = 0;
        if (air48.phase != A48_ARM) air48.phase = A48_ZERO;
    }
    if (zero) {
        r->applied_seq = r->accepted_seq;
        r->state = dv.quiet >= 2U ? DRIVE_REPLY_STOPPED : DRIVE_REPLY_OUTPUT_OFF;
    } else if (!dv.changing) {
        for (unsigned i=0; i<2; ++i) {
            trk.plan.goal[i] = trk_abs(v[i]);
            if (v[i] || !trk.plan.sign[i]) continue;
            trk.plan.sign[i] = 0;
            trk.integral[i] = 0;
            if (air48.phase == A48_RUN) {
                /* Discard an uncommitted pair. Drop this channel at the next
                 * guarded write without changing the other channel's DIR. */
                if (!g179.pending) {
                    g179.pending = true;
                    g179.pending_ms = now;
                }
                g179.axis[i].next = 0;
                g179.axis[1U-i].next = g179.axis[1U-i].applied;
                dv.selected = 0;
            }
        }
    }
    dv_ack(s->tx, s->crc);
}
~~~

**교체 코드**

- **역할**　SET이 현재 세션의 유효한 새 명령인지 검사하고 방향 전환과 정지 요구를 처리한다.
- **연결**　dv_line에서 검증한 SET을 받고 다음 계산과 송신에 각각 독립적으로 전달한다.
- **변경**　유효한 값만 좌우 한 쌍으로 저장한다. 응답이 밀려도 0 목표와 방향 전환을 먼저 처리한다. 한 축을 끌 때 이전 계산을 취소해 두 축이 옛 값으로 돌아가지 않게 한다.
- **교체 범위**　[drive_runtime.inc 기존 192~250행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L192-L250)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 235~293행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L235-L293)이다.

~~~c
/* Reversals and starting a previously idle axis require a zero-output
 * interval. A single-axis zero can drop just that channel immediately. */
static void dv_set(const drive_rx_set_t *s, uint32_t now)
{
    const char *fault = air48_guard(&now, false);
    if (fault) { air48_trip(fault); return; }
    uint32_t left = drive_remaining_ms(dv.mailbox.remaining_ms, now - dry44.stamp);
    drive_set_check_t check = drive_check_received_set(&dv.begin, &dv.ack, left, s,
        (uint64_t)(now - dv.ack_ms) + 2U);
    if (check.action == DRIVE_SET_EXPIRED) { air48_trip("target_expired"); return; }
    if (check.action != DRIVE_SET_ACCEPT || dv.reply.kind == 'A') return;
    dv.mailbox = s->command;
    dv.mailbox.remaining_ms = check.remaining_ms;
    dry44.stamp = s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    s_last_seq = s->tx;
    drive_feedback_t *r = &dv.reply.report;
    r->accepted_seq = dv.mailbox.update.target_seq;
    r->state = DRIVE_REPLY_ACCEPTED;
    dv_ack(s->tx, s->crc);
    const drive_speed_target_t target = dv.mailbox.update.target;
    int v[] = {target.left_cps, target.right_cps};
    bool zero = !v[0] && !v[1];
    bool change = zero;
    for (unsigned i=0; i<2; ++i)
        if (v[i] && dv_sign(v[i]) != trk.plan.sign[i]) change = true;
    if (change && !dv.changing) {
        motor_output_stop_all();
        air48.on = air48.off = 0;
        dv.changing = true;
        dv.pi_dt = 0;
        dv_reset_still(now);
        memset(&g179, 0, sizeof g179);
        trk.tracking = false;
        trk.integral[0] = trk.integral[1] = 0;
        if (air48.phase != A48_ARM) air48.phase = A48_ZERO;
    }
    if (zero) {
        if (!trk_output_matches(0,0)) { air48_trip("output"); return; }
        r->applied_seq = r->accepted_seq;
        r->state = dv.quiet >= 2U ? DRIVE_REPLY_STOPPED : DRIVE_REPLY_OUTPUT_OFF;
    } else if (!dv.changing) {
        for (unsigned i=0; i<2; ++i) {
            if (v[i] || !trk.plan.sign[i]) continue;
            trk.plan.sign[i] = 0;
            trk.integral[i] = 0;
            if (air48.phase == A48_RUN) {
                /* Discard an uncommitted pair. Drop this channel at the next
                 * guarded write without changing the other channel's DIR. */
                if (!g179.pending) {
                    g179.pending = true;
                    g179.pending_ms = now;
                }
                g179.axis[i].next = 0;
                g179.axis[1U-i].next = g179.axis[1U-i].applied;
                dv.pi_dt = 0;
            }
        }
    }
}
~~~

### 8. dv_ready

**기존 코드**　254~259행

~~~c
static void dv_ready(uint32_t now)
{
    if (!dv.active || !dv.changing || dv.quiet < 2U ||
        (!dv.target.left_cps && !dv.target.right_cps) ||
        !s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) return;
    int v[] = {dv.target.left_cps, dv.target.right_cps};
~~~

**교체 코드**

- **역할**　정지 확인 뒤 방향 핀을 설정하기 전에 사용할 목표를 고른다.
- **연결**　air48_start가 정지 표본을 확인한 뒤 호출한다.
- **변경**　두 축의 부호와 목표를 같은 저장값에서 읽는다. 기존 방향 핀 설정과 정지 대기는 유지한다.
- **교체 범위**　[drive_runtime.inc 기존 254~259행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L254-L259)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 297~303행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L297-L303)이다.

~~~c
static void dv_ready(uint32_t now)
{
    const drive_speed_target_t target = dv.mailbox.update.target;
    if (!dv.active || !dv.changing || dv.quiet < 2U ||
        (!target.left_cps && !target.right_cps) ||
        !s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) return;
    int v[] = {target.left_cps, target.right_cps};
~~~

### 9. dv_applied

**기존 코드**　274~279행

~~~c
static void dv_applied(uint32_t seq)
{
    if (!dv.active || !seq || seq <= dv.reply.report.applied_seq) return;
    dv.reply.report.applied_seq = seq;
    dv_event(seq == dv.reply.report.accepted_seq ? DRIVE_REPLY_APPLIED : DRIVE_REPLY_ACCEPTED);
}
~~~

**교체 코드**

- **역할**　어느 순번까지 출력에 반영됐는지 기록한다.
- **연결**　air48_start가 선택한 순번을 넘기고 성공하면 dv_event가 상태를 갱신한다.
- **변경**　모터 모듈의 부호 포함 출력과 TIM4 비교값을 함께 확인한다. 불일치하면 이전 적용 순번을 유지하고 output으로 차단한다.
- **교체 범위**　[drive_runtime.inc 기존 274~279행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L274-L279)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 318~327행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L318-L327)이다.

~~~c
static void dv_applied(uint32_t seq)
{
    if (!dv.active || !seq || seq <= dv.reply.report.applied_seq) return;
    if (!trk_output_matches(g179.axis[0].applied, g179.axis[1].applied)) {
        air48_trip("output");
        return;
    }
    dv.reply.report.applied_seq = seq;
    dv_event(seq == dv.reply.report.accepted_seq ? DRIVE_REPLY_APPLIED : DRIVE_REPLY_ACCEPTED);
}
~~~

## track183.inc

### 10. trk_abs · trk_output_matches

**기존 코드**　8~8행

~~~c
static unsigned trk_abs(int x) { return (unsigned)(x<0 ? -x : x); }
~~~

**교체 코드**

- **역할**　현재 양쪽 출력이 기대한 값과 일치하는지 검사한다.
- **연결**　air48_guard, dv_set, dv_applied가 같은 비교를 사용한다.
- **변경**　부호를 포함한 소프트웨어 출력과 양쪽 PWM 레지스터 검사를 한 함수로 묶는다.
- **교체 범위**　[track183.inc 기존 8~8행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L8-L8)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 8~15행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L8-L15)이다.

~~~c
static unsigned trk_abs(int x) { return (unsigned)(x<0 ? -x : x); }

static bool trk_output_matches(int left, int right)
{
    motor_output_applied_t out = motor_output_get_applied();
    return out.left_signed_permille == left && out.right_signed_permille == right &&
           air48_pwm(trk_abs(left), trk_abs(right));
}
~~~

### 11. trk_initial 아래 선언

**기존 코드**　38~42행

~~~c
static int trk_initial(unsigned i)
{
    const track183_plan_t *p=&trk.plan;
    return p->sign[i]*(int)(p->boost_ms ? p->launch[i] : p->goal[i]);
}
~~~

**교체 코드**

- **역할**　기동 출력과 주기 제어에서 쓰는 함수의 선언 순서를 맞춘다.
- **연결**　track183.inc를 먼저 포함하고 drive_runtime.inc를 뒤에서 포함한다.
- **변경**　기동 계산은 유지한다. trk_update가 뒤에서 정의하는 두 함수를 부를 수 있게 한다.
- **교체 범위**　[track183.inc 기존 38~42행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L38-L42)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 45~52행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L45-L52)이다.

~~~c
static int trk_initial(unsigned i)
{
    const track183_plan_t *p=&trk.plan;
    return p->sign[i]*(int)(p->boost_ms ? p->launch[i] : p->goal[i]);
}

static bool dv_queue_pi(uint32_t now, uint32_t dt);
static const char *trk_speed_pair(int next[2], uint32_t dt);
~~~

### 12. trk_update · trk_speed_pair

**기존 코드**　109~126행

~~~c
    } else {
        for (unsigned i=0;i<2;++i) {
            if (!p->sign[i]) continue;
            int cps=(i ? s_right_cps : s_left_cps)*p->sign[i];
            if (cps<=0) return "feedback";
            int pm=trk_regulate(i,cps,dt);
            if (!pm) return "pi_low";
            next[i]=p->sign[i]*pm;
        }
    }
    trk.tracking=ready;
    for (unsigned i=0;i<2;++i) {
        g179.axis[i].next=next[i];
        if (next[i]!=g179.axis[i].applied) g179.pending=true;
    }
    if (g179.pending) g179.pending_ms=now;
    return NULL;
}
~~~

**교체 코드**

- **역할**　속도 표본을 판정하고 양쪽에 같은 P·PI 계산식을 적용한다.
- **연결**　g179_observe가 trk_update를 부른다. DV1은 수신 처리 후, 기존 TX1은 이 위치에서 trk_speed_pair를 부른다.
- **변경**　역방향·무응답을 먼저 검사한다. DV1은 계산 시점을 늦춰 속도 구간 경계에 도착한 목표를 반영한다. FF, 게인, 포화와 적분 한계는 유지한다.
- **교체 범위**　[track183.inc 기존 109~126행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L109-L126)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 119~150행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L119-L150)이다.

~~~c
    } else {
        for (unsigned i=0;i<2;++i) {
            if (!p->sign[i]) continue;
            int cps=(i ? s_right_cps : s_left_cps)*p->sign[i];
            if (cps<=0) return "feedback";
        }
        if (dv_queue_pi(now,dt)) return NULL;
        const char *why=trk_speed_pair(next,dt);
        if (why) return why;
    }
    trk.tracking=ready;
    for (unsigned i=0;i<2;++i) {
        g179.axis[i].next=next[i];
        if (next[i]!=g179.axis[i].applied) g179.pending=true;
    }
    if (g179.pending) g179.pending_ms=now;
    return NULL;
}

/* g179_observe validates both speeds and their window before either path. */
static const char *trk_speed_pair(int next[2], uint32_t dt)
{
    for (unsigned i=0;i<2;++i) {
        const int sign=trk.plan.sign[i];
        if (!sign) { next[i]=0; continue; }
        const int cps=(i ? s_right_cps : s_left_cps)*sign;
        const int pm=trk_regulate(i,cps,dt);
        if (!pm) return "pi_low";
        next[i]=sign*pm;
    }
    return NULL;
}
~~~

## air48.inc

### 13. air48_guard · ADC

**기존 코드**　182~184행

~~~c
    if (pending && (!tx_only || !active || air48.phase >= A48_RUN ||
                    dry44.pending || now - air48_ms != 100U)) return "dma_pending";
    if (active && usb != air48.usb) return "usb_loss";
~~~

**교체 코드**

- **역할**　전압 블록이 제때 확인됐는지 검사한다.
- **연결**　air48_capture의 DMA 상태를 받아 불확실하면 dma_pending을 반환한다.
- **변경**　기존 dry44.pending에서 분리한 DV1 회신도 기동 전 DMA 예외 처리에서 빠지지 않게 한다.
- **교체 범위**　[air48.inc 기존 182~184행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L182-L184)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 182~187행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L182-L187)이다.

~~~c
    if (pending && (!tx_only || !active || air48.phase >= A48_RUN ||
                    dry44.pending || now - air48_ms != 100U)) return "dma_pending";
#if TMR_TRACK183_ENABLED
    if (pending && dv_feedback_pending()) return "dma_pending";
#endif
    if (active && usb != air48.usb) return "usb_loss";
~~~

### 14. air48_guard · 출력

**기존 코드**　201~205행

~~~c
#if TMR_TRACK183_ENABLED
    const int r = run ? g179.axis[1].applied : 0;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm(trk_abs(l),trk_abs(r))) return "output";
~~~

**교체 코드**

- **역할**　주행 상태와 모터 출력, 타이머를 대조한다.
- **연결**　실제 출력 검사와 적용 순번 확정이 trk_output_matches를 공유한다.
- **변경**　두 경로가 같은 값으로 판정하도록 중복 비교를 한곳에 둔다.
- **교체 범위**　[air48.inc 기존 201~205행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L201-L205)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 204~206행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L204-L206)이다.

~~~c
#if TMR_TRACK183_ENABLED
    const int r = run ? g179.axis[1].applied : 0;
    if (!trk_output_matches(l,r)) return "output";
~~~

### 15. air48_guard · 속도 구간

**기존 코드**　221~233행

~~~c
    }
    bool calculation = dv.active && run && !g179.pending && !pending &&
        air48.left_ms != g179.window && now - air48.on >= trk.plan.boost_ms &&
        now - air48.on >= air48.left_ms - g179.window;
    const char *why = g179_observe(e, now, pending);
    if (calculation && !why) {
        dv.selected = dv.reply.report.accepted_seq;
        if (!g179.pending) dv_applied(dv.selected);
    }
    return why;
#else
    return g179_observe(e, now, pending);
#endif
~~~

**교체 코드**

- **역할**　엔코더 입력에서 제어 가능 여부를 확인한다.
- **연결**　g179_observe가 검사 결과를 전달하고 trk_update가 구간을 예약한다.
- **변경**　이 지점에서 접수 번호를 미리 적용 번호로 고정하던 동작을 뺀다.
- **교체 범위**　[air48.inc 기존 221~233행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L221-L233)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 222~224행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L222-L224)이다.

~~~c
    }
#endif
    return g179_observe(e, now, pending);
~~~

### 16. link44_poll

**기존 코드**　325~340행

~~~c
static void link44_poll(uint32_t now)
{
#if TMR_TRACK183_ENABLED
    dv_publish();
    dv_observe_stop(now);
#endif
    if (!dry44.active) return;
    const char *why = air48_guard(&now, true);
    if (why) {
        air48_trip(why);
#if TMR_TRACK183_ENABLED
        /* Queue the DV1 end reason before this TX poll can offer a new S41. */
        dv_publish();
#endif
        return;
    }
~~~

**교체 코드**

- **역할**　주기적으로 정지 상태와 운전 조건을 검사한다.
- **연결**　uart_tx_poll에서 호출하며 오류 시 air48_trip이 출력을 차단한다.
- **변경**　회신 문자열 생성을 송신 가능 시점으로 옮긴다. 전송 도중에도 정지 검사는 계속한다.
- **교체 범위**　[air48.inc 기존 325~340행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L325-L340)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 316~326행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L316-L326)이다.

~~~c
static void link44_poll(uint32_t now)
{
#if TMR_TRACK183_ENABLED
    dv_observe_stop(now);
#endif
    if (!dry44.active) return;
    const char *why = air48_guard(&now, true);
    if (why) {
        air48_trip(why);
        return;
    }
~~~

### 17. pivot_start_ready

**기존 코드**　356~362행

~~~c
#if TMR_TRACK183_ENABLED
    if (dv.active) {
        if (now - air48.since >= 500U) { air48_trip("start_late"); return false; }
        return !dv_deadline(now) && !s_line_len && !ring_buffer_available(&s_rx_rb) &&
               !dry44.pending;
    }
#endif
~~~

**교체 코드**

- **역할**　최초 기동과 방향 재설정 후 출력 진입을 허용할지 판단한다.
- **연결**　air48_start가 기동 대기와 입력 검사를 마친 뒤 사용한다.
- **변경**　첫 출력에는 미송신 DV1 회신 대기를 유지한다. 주행 중 갱신만 분리한다.
- **교체 범위**　[air48.inc 기존 356~362행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L356-L362)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 342~348행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L342-L348)이다.

~~~c
#if TMR_TRACK183_ENABLED
    if (dv.active) {
        if (now - air48.since >= 500U) { air48_trip("start_late"); return false; }
        return !dv_deadline(now) && !s_line_len && !ring_buffer_available(&s_rx_rb) &&
               !dry44.pending && !dv_feedback_pending();
    }
#endif
~~~

### 18. air48_start · 주행 중 갱신

**기존 코드**　409~417행

~~~c
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_TRACK183_ENABLED
        if (dv_deadline(at) || at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            at - g179.pending_ms >= 20U || !trk_write_ok(l,r)) {
            air48_trip("track_write");
            return;
        }
~~~

**교체 코드**

- **역할**　수신 처리 후 최종 조건을 재검사하고 양쪽 출력을 적용한다.
- **연결**　uart_mvp_process가 처리한 수신 상태와 예약된 속도 구간을 받는다.
- **변경**　미완성 입력과 새 수신이 없을 때만 계산한다. 기존 출력과 같으면 재기록을 생략하고 비교 후 순번을 확정한다. 적용 기한은 그대로다.
- **교체 범위**　[air48.inc 기존 409~417행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L409-L417)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 395~418행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L395-L418)이다.

~~~c
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
#if TMR_TRACK183_ENABLED
        /* Only DV1 RUN can consume a window independently of feedback TX.
         * A boost cap or single-axis cut has no new PI sequence to claim. */
        uint32_t selected = 0;
        if (dv.active && dv.pi_dt) {
            why = dv_compute_pi(&selected);
            if (why) { air48_trip(why); return; }
            if (!selected) return;
        }
#endif
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_TRACK183_ENABLED
        if (dv_deadline(at) || at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            at - g179.pending_ms >= 20U || !trk_write_ok(l,r)) {
            air48_trip("track_write");
            return;
        }
        if (selected && l == g179.axis[0].applied && r == g179.axis[1].applied) {
            g179.pending = false;
            dv_applied(selected);
            return;
        }
~~~

### 19. air48_start · 쓰기 성공

**기존 코드**　468~473행

~~~c
        ++g179.updates;
        g179.pending = false;
#if TMR_TRACK183_ENABLED
        dv_applied(dv.selected);
#endif
        link44_poll(HAL_GetTick());
~~~

**교체 코드**

- **역할**　실제 변경 횟수를 세고 대기 중인 출력을 해제한다.
- **연결**　trk_write 성공 뒤 dv_applied가 실제 반영한 순번을 기록한다.
- **변경**　이 계산에서 선택한 지역 변수만 전달한다. 한 채널 차단이나 기동 상한 조정은 PI 적용으로 잘못 집계하지 않는다.
- **교체 범위**　[air48.inc 기존 468~473행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L468-L473)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 469~474행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L469-L474)이다.

~~~c
        ++g179.updates;
        g179.pending = false;
#if TMR_TRACK183_ENABLED
        dv_applied(selected);
#endif
        link44_poll(HAL_GetTick());
~~~

### 20. air48_start · 첫 출력

**기존 코드**　528~533행

~~~c
#if TMR_TRACK183_ENABLED
    if (dv.active) {
        if (!dv.started) { dv.first_on = now; dv.started = true; }
        dv_applied(dv.reply.report.accepted_seq);
    }
#endif
~~~

**교체 코드**

- **역할**　최초 출력 시각과 순번을 기록한다.
- **연결**　방향 대기 후 PWM 쓰기에 성공한 경로에서 호출한다.
- **변경**　기동에 사용한 목표 순번을 목표 저장소에서 직접 읽는다.
- **교체 범위**　[air48.inc 기존 528~533행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L528-L533)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 529~534행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L529-L534)이다.

~~~c
#if TMR_TRACK183_ENABLED
    if (dv.active) {
        if (!dv.started) { dv.first_on = now; dv.started = true; }
        dv_applied(dv.mailbox.update.target_seq);
    }
#endif
~~~

### 21. link44_request

**기존 코드**　567~570행

~~~c
        if (dry44.pending) why = "pending";
#if TMR_TRACK183_ENABLED
        else if (dry44.bound_esp && (dry44.bound_esp!=m->esp ||
                 s_last_seq!=dry44.last_seq || air48.log_pending)) why="bound";
~~~

**교체 코드**

- **역할**　기존 시험 경로의 새 선택을 검사한다.
- **연결**　이전 DV1 세션과 새 시험의 회신이 섞이지 않게 한다.
- **변경**　기존 회신과 DV1 회신 어느 쪽이라도 대기 중이면 새 선택을 거절한다.
- **교체 범위**　[air48.inc 기존 567~570행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L567-L570)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 568~572행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L568-L572)이다.

~~~c
        if (dry44.pending) why = "pending";
#if TMR_TRACK183_ENABLED
        else if (dv_feedback_pending()) why = "pending";
        else if (dry44.bound_esp && (dry44.bound_esp!=m->esp ||
                 s_last_seq!=dry44.last_seq || air48.log_pending)) why="bound";
~~~

## uart_mvp_protocol.c

### 22. link44_poll 아래 선언

**기존 코드**　367~367행

~~~c
static void link44_poll(uint32_t now);
~~~

**교체 코드**

- **역할**　송신기가 사용할 DV1 함수의 형식을 선언한다.
- **연결**　uart_tx_poll보다 뒤에서 포함되는 drive_runtime.inc의 두 함수를 연결한다.
- **변경**　TRK183을 켠 구성에서만 DV1 회신을 확인하고 가져올 수 있게 한다.
- **교체 범위**　[uart_mvp_protocol.c 기존 367~367행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L367-L367)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 367~371행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L367-L371)이다.

~~~c
static void link44_poll(uint32_t now);
#if TMR_TRACK183_ENABLED
static bool dv_feedback_pending(void);
static uint16_t dv_take_feedback(char *out, size_t size);
#endif
~~~

### 23. uart_tx_poll

**기존 코드**　585~586행

~~~c
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    else if (dry44.pending && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
~~~

**교체 코드**

- **역할**　전송이 끝난 UART에 다음 프레임 한 건을 건넨다.
- **연결**　일반 응답 다음, 기존 회신과 TEL 앞에서 dv_take_feedback을 호출한다.
- **변경**　UART가 비고 수신 중인 줄이 없을 때만 DV1 회신을 만든다. 이미 전송 중인 바이트는 바꾸지 않는다.
- **교체 범위**　[uart_mvp_protocol.c 기존 585~586행](https://github.com/pr0ved99/TIL/blob/79e139677fc17a8565308c546469db2d555c9d19/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L585-L586)을 아래 전체로 바꾼다. 앞뒤 코드는 유지한다. [교체 후 589~597행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L589-L597)이다.

~~~c
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
#if TMR_TRACK183_ENABLED
    /* Only serialize a DV1 report when USART1 can actually start it. */
    else if (dv_feedback_pending() && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dv_take_feedback((char *)s_tx_frame, sizeof s_tx_frame);
        if (!length) return;
    }
#endif
    else if (dry44.pending && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
~~~
