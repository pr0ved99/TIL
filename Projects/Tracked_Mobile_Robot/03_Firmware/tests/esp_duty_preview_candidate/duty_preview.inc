/* Candidate for the single ESP UART task. The PC harness owns selection and
 * permission. No web entry point, motor request or automatic selection. */
typedef enum {
    DP_IDLE, DP_SELECT, DP_ARM, DP_ZERO, DP_START, DP_KEEP1, DP_KEEP2,
    DP_RESULT, DP_STOP, DP_STOP_TEL, DP_PASS, DP_ABORTED, DP_UNCONFIRMED
} dp_phase_t;

typedef enum { DP_UP, DP_DOWN, DP_RESTART } dp_mode_t;
typedef struct {
    dp_mode_t mode;
    int direction;
    uint16_t low, high, step; /* 1 = 0.1 percentage point */
} dp_plan_t;

static struct {
    dp_phase_t phase;
    dp_plan_t plan;
    uint32_t base, arm_tick, start_tick, last_ack_tick, last_tel_tick, drop, err;
    uint64_t sent_at, start_at, last_tel_at;
    bool waiting, calculated, sample_ready;
    int expected;
    const char *failure;
} dp;

static bool dp_active(void)
{
    return dp.phase >= DP_SELECT && dp.phase <= DP_STOP_TEL;
}

static void dp_cancel(const char *reason)
{
    if (!dp_active()) return;
    if (!dp.failure) dp.failure = reason;
    /* Stop is sent once, even if a late reply or a second cancel arrives. */
    if (dp.phase < DP_STOP) {
        dp.phase = DP_STOP;
        dp.waiting = false;
    }
}

static bool dp_zero(const stm_telemetry_t *t)
{
    return t->valid && !t->left_pwm && !t->right_pwm &&
        !t->vx_mmps && !t->w_mradps && !t->left_cps && !t->right_cps;
}

/* The caller must own the UART exclusively, including every reserved seq.
 * The current controller, W5 and watchdog cannot be writers during a preview. */
static bool dp_begin(dp_plan_t plan, const stm_telemetry_t *t,
                     uint64_t now, bool exclusive)
{
    if (!exclusive || dp.phase != DP_IDLE || s_stm_startup.state != STM_STARTUP_READY ||
        !dp_zero(t) || !t->encoder_valid || strcmp(t->state, "DISARMED") || now < t->rx_ms ||
        now - t->rx_ms >= WIFI_CONTROL_TEL_MS ||
        (unsigned)plan.mode > DP_RESTART || (plan.direction != 1 && plan.direction != -1) ||
        !plan.low || plan.low > plan.high || plan.high > 150 ||
        !plan.step || plan.step > 1000 || (plan.high-plan.low) % plan.step) return false;
    uint32_t base;
    if (!wifi_uart_allocate_seq(&base) || base > UINT32_MAX - 6U) return false;
    for (unsigned i = 1; i <= 6; ++i) {
        uint32_t n;
        if (!wifi_uart_allocate_seq(&n) || n != base + i) return false;
    }
    dp.plan = plan;
    dp.base = base;
    dp.expected = plan.direction * (plan.mode == DP_DOWN ? plan.high : plan.low);
    dp.last_tel_at = t->rx_ms;
    dp.last_tel_tick = dp.last_ack_tick = t->t_ms;
    dp.drop = t->drop;
    dp.err = t->err;
    dp.phase = DP_SELECT;
    return true;
}

static const char *dp_type(void)
{
    switch (dp.phase) {
    case DP_SELECT: return "DUTY_SELECT";
    case DP_ARM: return "ARM";
    case DP_ZERO: return "CMD";
    case DP_START: return "DUTY_START";
    case DP_KEEP1: case DP_KEEP2: return "DUTY_KEEP";
    case DP_STOP: return "DISARM";
    default: return "";
    }
}

static uint32_t dp_seq(void)
{
    /* The final number is reserved for DISARM, including early termination. */
    return dp.base + (dp.phase >= DP_STOP ? 6U : (unsigned)(dp.phase - DP_SELECT));
}

/* Use local receipt times for deadlines. Compare STM ticks only to STM ticks. */
static void dp_expire(uint64_t now)
{
    if (!dp_active()) return;
    if (dp.phase >= DP_STOP) {
        if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_STOP_CONFIRM_MS) {
            dp_cancel("stop_timeout");
            dp.phase = DP_UNCONFIRMED;
        }
        return;
    }
    if (now - dp.last_tel_at >= WIFI_CONTROL_TEL_MS) dp_cancel("stale_tel");
    else if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_ACK_MS) dp_cancel("ack_timeout");
    else if (dp.phase == DP_START && !dp.waiting && now-dp.sent_at >= 200U)
        dp_cancel("sample_timeout");
    else if (dp.phase >= DP_KEEP1 && now - dp.start_at >= 550U) dp_cancel("result_timeout");
}

static void dp_step(uint64_t now, bool permitted)
{
    dp_expire(now);
    if (!dp_active()) return;
    if (dp.phase < DP_STOP && (!permitted || s_stm_startup.state != STM_STARTUP_READY))
        dp_cancel("permission");
    if (dp.waiting || dp.phase == DP_RESULT || dp.phase == DP_STOP_TEL) return;
    if (dp.phase == DP_START && !dp.sample_ready) return;
    if (dp.phase == DP_KEEP1 || dp.phase == DP_KEEP2) {
        const uint64_t due = dp.phase == DP_KEEP1 ? 120U : 240U;
        if (now - dp.start_at < due) return;
        if (now - dp.start_at >= due + 100U) dp_cancel("keep_late");
    }

    char line[WIFI_CONTROL_UART_FRAME_SIZE];
    const uint32_t seq = dp_seq(), arm = dp.base + 1U;
    int n;
    switch (dp.phase) {
    case DP_SELECT: case DP_KEEP1: case DP_KEEP2:
        n = snprintf(line, sizeof line, "%s,seq=%" PRIu32 ",arm=%" PRIu32 "\n",
                     dp_type(), seq, arm);
        break;
    case DP_ARM:
        n = snprintf(line, sizeof line, "ARM,seq=%" PRIu32 "\n", seq);
        break;
    case DP_ZERO:
        n = snprintf(line, sizeof line, "CMD,seq=%" PRIu32
                     ",vx_mmps=0,w_mradps=0,timeout_ms=300\n", seq);
        break;
    case DP_START: {
        static const char *const modes[] = {"UP", "DOWN", "RESTART"};
        n = snprintf(line, sizeof line, "DUTY_START,seq=%" PRIu32 ",arm=%" PRIu32
                     ",mode=%s,dir=%c,lo=%u,hi=%u,step=%u\n", seq, arm,
                     modes[dp.plan.mode], dp.plan.direction == 1 ? 'F' : 'R',
                     (unsigned)dp.plan.low, (unsigned)dp.plan.high, (unsigned)dp.plan.step);
        dp.start_at = now;
        break;
    }
    case DP_STOP:
        n = snprintf(line, sizeof line, WIFI_CONTROL_UART_CANCEL "DISARM,seq=%" PRIu32 "\n", seq);
        break;
    default: return;
    }
    dp.sent_at = now;
    dp.waiting = true;
    if (n <= 0 || (size_t)n >= sizeof line || uart_write_bytes(STM_UART_PORT, line, n) != n) {
        bool stop_failed = dp.phase == DP_STOP;
        dp_cancel("short_write");
        if (stop_failed) dp.phase = DP_UNCONFIRMED;
    }
}

/* Only a complete, canonical acknowledgment for the one outstanding request
 * can advance the transaction. RESULT also binds the signed first value. */
static void dp_reply(const char *line, uint64_t now)
{
    dp_expire(now);
    if (!dp_active()) return;
    char canonical[WIFI_CONTROL_UART_FRAME_SIZE];
    uint32_t tick;
    if (!stm_parse_u32_field(line, "t_ms=", &tick)) {
        dp_cancel("bad_tick");
        return;
    }
    if (dp.phase == DP_RESULT) {
        int n = snprintf(canonical, sizeof canonical,
            "DUTY_PREVIEW,arm=%" PRIu32 ",seq=%" PRIu32 ",proposed=%d,t_ms=%" PRIu32,
            dp.base+1U, dp.base+5U, dp.expected, tick);
        if (n <= 0 || (size_t)n >= sizeof canonical || strcmp(canonical, line) ||
            now - dp.start_at < 400U ||
            tick - dp.start_tick < 400U || tick - dp.start_tick >= 550U ||
            tick - dp.last_ack_tick > INT32_MAX) {
            dp_cancel("result_mismatch");
            return;
        }
        dp.last_ack_tick = tick;
        dp.calculated = true;
        dp.phase = DP_STOP;
        return;
    }
    int n = snprintf(canonical, sizeof canonical, "ACK,seq=%" PRIu32 ",type=%s,t_ms=%" PRIu32,
                     dp_seq(), dp_type(), tick);
    if (dp.phase == DP_STOP_TEL || !dp.waiting || n <= 0 || (size_t)n >= sizeof canonical ||
        strcmp(canonical, line) || tick - dp.last_ack_tick > INT32_MAX) {
        dp_cancel("ack_mismatch");
        return;
    }
    dp.last_ack_tick = tick;
    if (dp.phase == DP_ARM) dp.arm_tick = tick;
    if (dp.phase == DP_START) dp.start_tick = tick;
    if (dp.phase == DP_STOP) {
        dp.phase = DP_STOP_TEL; /* Keep the original deadline from the stop write. */
    } else {
        dp.phase = (dp_phase_t)(dp.phase + 1);
        dp.waiting = false;
    }
}

/* Even a correct preview is provisional until a new stopped TEL follows the
 * matching DISARM ACK. A stop without proof has its own terminal state. */
static void dp_tel(const stm_telemetry_t *t, uint64_t now)
{
    dp_expire(now);
    if (!dp_active()) return;
    uint32_t elapsed = t->t_ms - dp.last_tel_tick;
    if (!elapsed || elapsed > INT32_MAX || !dp_zero(t)) {
        dp_cancel("bad_tel");
        return;
    }
    /* ARM invalidates the preceding sample. That one transient TEL cannot
     * authorize START, refresh freshness, or mask nonzero output or a fault. */
    if (!t->encoder_valid) {
        if (dp.phase == DP_ZERO && t->t_ms - dp.arm_tick < 5U &&
            !strcmp(t->state,"ARMED") && t->last_seq == dp.base+1U &&
            !t->encoder_arm_valid && !t->encoder_arm_seq &&
            t->drop == dp.drop && t->err == dp.err) return;
        dp_cancel("invalid_encoder");
        return;
    }
    dp.last_tel_tick = t->t_ms;
    dp.last_tel_at = now;
    if (t->drop != dp.drop || t->err != dp.err) dp_cancel("uart_error");
    if (!strcmp(t->state, "FAULT")) dp_cancel("fault");
    if (dp.phase >= DP_START && dp.phase < DP_STOP) {
        const uint32_t age = t->encoder_t_ms - dp.arm_tick;
        if (dp.phase == DP_RESULT && !strcmp(t->state,"DISARMED")) {
            dp_cancel("no_result");
        } else if (strcmp(t->state,"ARMED") || !t->encoder_arm_valid ||
            t->encoder_arm_seq != dp.base+1U || t->t_ms-t->encoder_t_ms > 20U ||
            !age || age > INT32_MAX) {
            dp_cancel("arm_sample");
        } else if (dp.phase == DP_START && !dp.waiting &&
                   t->last_seq == dp.base+2U && t->t_ms-dp.last_ack_tick < 200U) {
            dp.sample_ready = true;
        }
    }
    if (dp.phase == DP_STOP_TEL && !strcmp(t->state, "DISARMED") &&
        !strcmp(t->reason,"DISARM") && t->last_seq == dp.base + 6U &&
        t->t_ms - dp.last_ack_tick < WIFI_CONTROL_STOP_CONFIRM_MS &&
        t->t_ms - t->encoder_t_ms <= 20U &&
        t->encoder_t_ms - dp.last_ack_tick < WIFI_CONTROL_STOP_CONFIRM_MS) {
        dp.phase = dp.calculated && !dp.failure ? DP_PASS : DP_ABORTED;
    }
}
