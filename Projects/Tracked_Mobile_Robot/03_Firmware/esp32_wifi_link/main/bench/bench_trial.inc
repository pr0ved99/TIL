/* UART task only. Reserve sequence numbers, advance phases and schedule writes. */
typedef enum {
    DP_IDLE, DP_SELECT, DP_ARM, DP_ZERO, DP_START, DP_KEEP1, DP_KEEP2,
    DP_RESULT, DP_STOP, DP_STOP_TEL, DP_PASS, DP_ABORTED, DP_UNCONFIRMED
} dp_phase_t;

typedef struct {
    int32_t lc, rc;
    uint16_t ms, applied;
    int16_t left, right;
    uint8_t source;
    int8_t lp, rp;
} room_row_t;

static struct {
    dp_phase_t phase;
    dp_plan_t plan;
    uint32_t base, arm_tick, start_tick, last_ack_tick, last_tel_tick, drop, err;
    unsigned corrections;
    room_row_t rows[GROUND_REPORT_CAPACITY];
    bool saw230;
    uint32_t first_pwm_ms;
    unsigned cap_left, cap_right;
    uint32_t correction_ms;
    bool witnessed;
    int32_t left_permille, right_permille;
    int32_t previous_left_permille, previous_right_permille;
    int32_t left_cps, right_cps;
    uint64_t sent_at, start_at, last_tel_at;
    bool waiting, calculated, sample_ready;
    int expected;
    uint32_t point_tick, points, keeps, sides, since;
    bool quiet, echoed, air_motion;
    int point_value, previous_value;
    uint64_t point_at;
    uint64_t misses; // bit 0 = 40‰, bit 60 = 100‰. Only completed search steps count.
    const char *failure;
    struct {
        uint32_t site, elapsed;
        int32_t ql, qr, al, ar;
    } output;
    bool off_seen, have_zero;
    uint32_t zero_tick;
    uint64_t zero_at;
    int64_t zero_left, zero_right;
} dp;

static bool bench_trial_active(void)
{
    return dp.phase >= DP_SELECT && dp.phase <= DP_STOP_TEL;
}

static void cancel_bench_trial(const char *reason)
{
    if (!bench_trial_active()) return;
    if (!dp.failure) dp.failure = reason;
    /* Stop is sent once, even if a late reply or a second cancel arrives. */
    if (dp.phase < DP_STOP) {
        dp.phase = DP_STOP;
        dp.waiting = false;
    }
}

static bool telemetry_is_stopped(const stm_telemetry_t *t)
{
    return t->valid && !t->left_pwm && !t->right_pwm &&
        !t->vx_mmps && !t->w_mradps && !t->left_cps && !t->right_cps;
}

static bool mode_decreases(dp_mode_t mode)
{
    return mode==DP_DOWN || mode==DP_RESTART_DOWN;
}

static bool mode_restarts(dp_mode_t mode)
{
    return mode==DP_RESTART || mode==DP_RESTART_DOWN || mode==DP_SEEK_STEP;
}

static bool mode_seeks_start(dp_mode_t mode)
{
    return mode==DP_SEEK || mode==DP_SEEK_STEP;
}

/* F5 = forward 120 permille for 5 s. Reject the old 1 s tag "12". */
enum { PAIR_FORWARD_12 = 5, FORWARD_12_PM = 120 };

static const char *track_pair_code(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR", "F5"};
    return id <= PAIR_FORWARD_12 ? allowed[id] : "";
}

static unsigned parse_track_pair(const char *text)
{
    for (unsigned i = 1; i <= PAIR_FORWARD_12; ++i)
        if (!strncmp(text, track_pair_code(i), 2)) return i;
    return 0;
}

static bool tracks_opposed(unsigned id)
{
    return id == 3U || id == 4U;
}

/* Exclusive control of the UART also reserves all the sequence numbers for this trial. */
static bool begin_bench_trial(dp_plan_t plan, const stm_telemetry_t *t,
                     uint64_t now, bool exclusive)
{
    if (TMR_C41_SENSOR_ONLY || !exclusive || dp.phase != DP_IDLE ||
        s_stm_startup.state != STM_STARTUP_READY ||
        !telemetry_is_stopped(t) || !t->encoder_valid || strcmp(t->state, "DISARMED") || now < t->rx_ms ||
        now - t->rx_ms >= WIFI_CONTROL_TEL_MS ||
        (unsigned)plan.target > DP_RIGHT || (unsigned)plan.mode > DP_SEEK_STEP ||
        !bench_plan_valid(plan) || (plan.direction != 1 && plan.direction != -1) ||
        !plan.low || plan.low > plan.high ||
        plan.high > (plan.air.tag[0] ? MOTOR_BENCH_MAX_PM : plan.track_pair == PAIR_FORWARD_12 ? FORWARD_12_PM :
                     plan.ground.start_pm ? plan.ground.start_pm : GROUND_PI_MAX_PM) ||
        !plan.step || plan.step > 1000 || (plan.high-plan.low) % plan.step) return false;
    uint32_t base;
    if (!wifi_uart_allocate_seq(&base) || base > UINT32_MAX - 4095U) return false;
    for (unsigned i = 1; i <= 4095; ++i) {
        uint32_t n;
        if (!wifi_uart_allocate_seq(&n) || n != base + i) return false;
    }
    dp.plan = plan;
    dp.base = base;
    dp.expected = plan.direction * (mode_decreases(plan.mode) ? plan.high : plan.low);
    dp.last_tel_at = t->rx_ms;
    dp.last_tel_tick = dp.last_ack_tick = t->t_ms;
    dp.drop = t->drop;
    dp.err = t->err;
    dp.phase = DP_SELECT;
    return true;
}

static const char *bench_command_type(void)
{
    switch (dp.phase) {
    case DP_SELECT: return "DUTY_GROUND";
    case DP_ARM: return "ARM";
    case DP_ZERO: return "CMD";
    case DP_START:
        return dp.plan.target==DP_LEFT ? "DUTY_LEFT" :
               dp.plan.target==DP_RIGHT ? "DUTY_RIGHT" : "DUTY_START";
    case DP_KEEP1: case DP_KEEP2: return "DUTY_KEEP";
    case DP_STOP: return "DISARM";
    default: return "";
    }
}

static const char *expected_bench_ack_type(void)
{
    if (dp.phase==DP_START && dp.plan.mode==DP_SEEK)
        return dp.plan.target==DP_LEFT ? "SEEK_LEFT" : "SEEK_RIGHT";
    if (dp.phase==DP_START && dp.plan.mode==DP_SEEK_STEP)
        return dp.plan.target==DP_LEFT ? "SSTEP_LEFT" : "SSTEP_RIGHT";
    return bench_command_type();
}

static uint32_t bench_command_sequence(void)
{
    /* The final number is reserved for DISARM, including early termination. */
    if (dp.phase>=DP_STOP) return dp.base+4095U;
    if (dp.phase==DP_KEEP1) return dp.base+4U+dp.keeps;
    return dp.base+(unsigned)(dp.phase-DP_SELECT);
}

/* Use local receipt times for deadlines. Compare STM ticks only to STM ticks. */
/* UART reason numbers mirror duty_reason_t on STM32. */
enum { DUTY_PERMISSION=2, DUTY_SAMPLE=4, DUTY_POLL_GAP=5, DUTY_OUTPUT=6, DUTY_NOT_STILL=7, DUTY_REVERSE=8,
       DUTY_NO_START=9, DUTY_STOPPED=10, DUTY_UNCONFIRMED=11, DUTY_IDLE_MOVED=12,
       DUTY_RX_START=13, DUTY_RX_ATTACH=14, DUTY_RX_UPDATE=15,
    DUTY_GROUND_DISTANCE = 16, DUTY_GROUND_SKEW = 17, DUTY_GROUND_SPEED = 18,
    DUTY_LAUNCH_TIMEOUT = 19 };

static unsigned count_levels(void)
{
    return 1U + (dp.plan.high-dp.plan.low)/dp.plan.step;
}

/* A malformed abort still stops the run, but cannot assign a motor fault. */
static void accept_abort(const char *line, uint32_t tick)
{
    uint32_t code, sides;
    char expected[160];
    if (dp.phase!=DP_KEEP1 || tick-dp.last_ack_tick>INT32_MAX ||
        !stm_parse_u32_field(line,"code=",&code) ||
        !stm_parse_u32_field(line,"sides=",&sides) ||
        !((dp.plan.air.tag[0] && ((code==DUTY_SAMPLE || code==DUTY_POLL_GAP || code==DUTY_RX_UPDATE) && sides<=3U)) ||
          ((code==DUTY_PERMISSION || code==DUTY_NOT_STILL || code==DUTY_OUTPUT) && sides==0) ||
          (dp.plan.ground.cps && sides==0 &&
           ((code==DUTY_RX_START && dp.points==0U && !dp.corrections) ||
            (code==DUTY_RX_ATTACH && dp.points==1U && !dp.corrections) ||
            (code==DUTY_RX_UPDATE && dp.points==1U))) ||
          (code==DUTY_LAUNCH_TIMEOUT && dp.plan.ground.start_pm>GROUND_PI_MAX_PM &&
           dp.points==1U && !dp.corrections && !sides && tick-dp.first_pwm_ms>=GROUND_BOOST_MS) ||
          ((code==DUTY_GROUND_SPEED || code==DUTY_GROUND_DISTANCE) &&
           (dp.points==1U || dp.plan.air.tag[0]) && sides>=1 && sides<=3) ||
          (code==DUTY_GROUND_SKEW && (dp.points==1U || dp.plan.air.tag[0]) && (sides==1 || sides==2)) ||
          ((code==DUTY_REVERSE || code==DUTY_NO_START || code==DUTY_STOPPED ||
            code==DUTY_UNCONFIRMED) && sides>=1 && sides<=3) ||
          (code==DUTY_IDLE_MOVED && ((dp.plan.target==DP_LEFT && sides==2U) ||
                                     (dp.plan.target==DP_RIGHT && sides==1U))))) {
        cancel_bench_trial("invalid_abort");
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
        if (!dp.plan.ground.cps ||
            !stm_parse_u32_field(line, "site=", &site) || site < 1U || site > 5U ||
            !stm_parse_i32_field(line, "ql=", &ql) || ql < INT16_MIN || ql > INT16_MAX ||
            !stm_parse_i32_field(line, "qr=", &qr) || qr < INT16_MIN || qr > INT16_MAX ||
            !stm_parse_i32_field(line, "al=", &al) || al < INT16_MIN || al > INT16_MAX ||
            !stm_parse_i32_field(line, "ar=", &ar) || ar < INT16_MIN || ar > INT16_MAX) {
            cancel_bench_trial("invalid_abort");
            return;
        }
        size_t room = sizeof expected - (size_t)n;
        int more = snprintf(expected + n, room,
            ",site=%" PRIu32 ",ql=%" PRIi32 ",qr=%" PRIi32 ",al=%" PRIi32 ",ar=%" PRIi32,
            site, ql, qr, al, ar);
        if (more <= 0 || (size_t)more >= room || strcmp(line, expected)) {
            cancel_bench_trial("invalid_abort");
            return;
        }
        dp.output.site = site;
        dp.output.elapsed = dp.points ? tick - dp.first_pwm_ms : 0U;
        dp.output.ql = ql;
        dp.output.qr = qr;
        dp.output.al = al;
        dp.output.ar = ar;
    } else if (n<=0 || (size_t)n>=sizeof expected || strcmp(line,expected)) {
        cancel_bench_trial("invalid_abort");
        return;
    }
    dp.sides=sides;
    if (code==DUTY_SAMPLE || code==DUTY_POLL_GAP) { cancel_bench_trial("sample_timeout"); return; }
    if (code==DUTY_RX_START) { cancel_bench_trial("rx_start"); return; }
    if (code==DUTY_RX_ATTACH) { cancel_bench_trial("rx_attach"); return; }
    if (code==DUTY_RX_UPDATE) { cancel_bench_trial("rx_update"); return; }
    if (code==DUTY_LAUNCH_TIMEOUT) { cancel_bench_trial("launch_timeout"); return; }
    if (code==DUTY_GROUND_DISTANCE) { cancel_bench_trial("ground_distance"); return; }
    if (code==DUTY_GROUND_SKEW) { cancel_bench_trial("ground_skew"); return; }
    if (code==DUTY_GROUND_SPEED) { cancel_bench_trial("ground_speed"); return; }
    cancel_bench_trial(code==DUTY_OUTPUT ? "output" : code==DUTY_NOT_STILL ? "not_still" : code==DUTY_PERMISSION ? "model_guard" :
              code==DUTY_NO_START ? "no_start" : code==DUTY_STOPPED ? "stopped" :
              code==DUTY_REVERSE ? "reverse" : code==DUTY_IDLE_MOVED ? "idle_moved" : "motion_unknown");
}

static unsigned count_points(void)
{
    if (dp.plan.air.tag[0]) return motor_bench_points(dp.plan.air);
    return mode_restarts(dp.plan.mode) ? 2U*count_levels() : count_levels()+1U;
}

static int expected_point(unsigned index)
{
    if (dp.plan.air.tag[0]) return motor_bench_level(dp.plan.air,index);
    unsigned i=index-1U;
    if (mode_restarts(dp.plan.mode)) {
        if (i%2U) return 0;
        i/=2U;
    }
    if (i>=count_levels()) return 0;
    const int delta=(int)i*dp.plan.step;
    const int level=mode_decreases(dp.plan.mode) ? dp.plan.high-delta : dp.plan.low+delta;
    return dp.plan.direction*level;
}

enum { FORWARD12_RUN_MS = 5000 };

static uint32_t point_interval(void)
{
    if (dp.plan.air.tag[0] && dp.points) {
        if (dp.point_value) return dp.plan.air.run*1000U;
        if (dp.plan.air.rest) return dp.plan.air.rest*1000U;
    }
    if (!dp.point_value) return 400U;
    if (dp.plan.track_pair == PAIR_FORWARD_12) return FORWARD12_RUN_MS;
    return dp.plan.ground.cps ? ground_ms(dp.plan.ground) : 1000U;
}

/* The first preparation has no prior output. Subsequent zeros are different:
 * even with PWM off, counts or CPS may still be changing. */
static uint32_t point_deadline(void)
{
    if (dp.points && !dp.point_value && !dp.plan.air.rest) return 2000U;
    return point_interval();
}

static bool interval_ok(uint32_t tick)
{
    uint32_t origin=dp.points ? dp.point_tick : dp.start_tick;
    if (dp.points && !dp.point_value) {
        if (!dp.quiet || !dp.echoed) return false;
        if (!dp.plan.air.rest) {
            if (tick-dp.point_tick>=2000U) return false;
            origin=dp.since;
        }
    }
    const uint32_t gap=tick-origin;
    return gap>=point_interval() && gap<=point_interval()+20U;
}

/* A zero point can overtake the last queued TEL. The motor is already
 * commanded off. Do not renew KEEP or accept quiet until that TEL matches. */
static bool awaiting_final_tel(void)
{
    return dp.phase==DP_KEEP1 && dp.plan.ground.cps && dp.points==2U && !dp.witnessed;
}

static void accept_quiet(const char *line, uint32_t tick)
{
    uint32_t since;
    char canonical[112];
    if (dp.phase!=DP_KEEP1 || !dp.points || dp.point_value || dp.quiet || awaiting_final_tel() ||
        !stm_parse_u32_field(line,"since=",&since) ||
        since-dp.point_tick>=1600U || tick-since<200U || tick-since>220U ||
        tick-dp.last_ack_tick>INT32_MAX) {
        cancel_bench_trial("invalid_quiet");
        return;
    }
    int n=snprintf(canonical,sizeof canonical,
        "DUTY_QUIET,arm=%" PRIu32 ",i=%" PRIu32 ",since=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U,dp.points,since,tick);
    if (n<=0 || (size_t)n>=sizeof canonical || strcmp(line,canonical)) {
        cancel_bench_trial("invalid_quiet");
        return;
    }
    dp.quiet=true;
    dp.since=since;
}

/* STM repeats all completed no-start bits at every edge and at the end.
 * Only the preceding nonzero level can add a bit. A continuous track
 * cannot return to the pre-start state once rotation has been proven. */
static bool dp_match_history(const char *suffix, uint64_t mask)
{
    if (!mode_seeks_start(dp.plan.mode)) return *suffix=='\0';
    char history[24];
    int n=snprintf(history,sizeof history,",m=%08" PRIx32 "%08" PRIx32,
                   (uint32_t)(mask>>32),(uint32_t)mask);
    return n==19 && !strcmp(history,suffix);
}

static bool dp_point_history(const char *suffix)
{
    if (dp_match_history(suffix,dp.misses)) return true;
    if (!mode_seeks_start(dp.plan.mode) || dp.point_value > -40 || dp.point_value < -100)
        return false;
    uint64_t bit=UINT64_C(1) << (unsigned)(-dp.point_value-40);
    if (dp.plan.mode==DP_SEEK && dp.misses!=bit-1U) return false;
    if (!dp_match_history(suffix,dp.misses|bit)) return false;
    dp.misses|=bit;
    return true;
}

static void accept_point(const char *line, uint32_t tick, uint64_t now)
{
    const unsigned index=dp.points+1;
    if (dp.phase!=DP_KEEP1 || index>count_points() || dp.failure) {
        cancel_bench_trial("unexpected_point");
        return;
    }
    char expected[112];
    int value=expected_point(index);
    int n=snprintf(expected,sizeof expected,
        "DUTY_POINT,arm=%" PRIu32 ",i=%u,value=%d,t_ms=%" PRIu32,
        dp.base+1U,index,value,tick);
    if (n<=0 || (size_t)n>=sizeof expected || strncmp(line,expected,(size_t)n) ||
        !interval_ok(tick) || tick-dp.last_ack_tick>INT32_MAX ||
        !dp_point_history(line+n)) {
        cancel_bench_trial("point_mismatch");
        return;
    }
    if (dp.plan.ground.cps && index==2 && (!dp.corrections ||
        dp.correction_ms - dp.first_pwm_ms < ground_ms(dp.plan.ground) - GROUND_LAST_WINDOW_MS ||
        (!dp.witnessed && (tick==dp.correction_ms || tick-dp.correction_ms>50U)))) {
        cancel_bench_trial("no_speed_report");
        return;
    }
    if (dp.plan.air.tag[0] && !value && !dp.air_motion) {
        cancel_bench_trial("motion_unknown");
        return;
    }
    dp.air_motion = false;
    if (index == 1U) dp.first_pwm_ms = tick;
    dp.points=index;
    dp.quiet=dp.echoed=false;
    dp.point_tick=tick;
    dp.previous_value=dp.point_value;
    dp.point_value=value;
    dp.point_at=now;
}

/* The final 400 ms at zero still needs a fresh KEEP. Wait until an ACK in
 * that window, then stop issuing KEEP before the terminal message. */
static void keep_due(uint64_t now)
{
    const uint32_t origin=dp.quiet && !dp.plan.air.rest ? dp.since : dp.point_tick;
    const uint32_t wait=dp.plan.air.rest ? dp.plan.air.rest*1000U : 400U;
    if (dp.points==count_points() &&
        dp.quiet && dp.echoed &&
        dp.last_ack_tick-origin<=wait && dp.last_ack_tick-origin>=wait-255U) {
        dp.phase=DP_RESULT;
        return;
    }
    uint64_t since=now-dp.sent_at;
    if (since>=220U || dp.keeps>=4090U) cancel_bench_trial("keep_late");
}

#if TMR_TRACK183_ENABLED
enum { TRK183_FIRST_ZERO_MS = 1000U };
#endif

static uint32_t stop_timeout_ms(void)
{
    if (dp.phase != DP_STOP_TEL) return WIFI_CONTROL_STOP_CONFIRM_MS;
#if TMR_TRACK183_ENABLED
    /* Both deadlines run from the DISARM write. Allow one more TEL period
     * only to complete a pair that started inside the first second. */
    return TRK183_FIRST_ZERO_MS + (dp.have_zero ? 100U : 0U);
#else
    return dp.off_seen ? 500U : WIFI_CONTROL_STOP_CONFIRM_MS;
#endif
}

static void check_bench_deadlines(uint64_t now)
{
    if (!bench_trial_active()) return;
    if (dp.phase >= DP_STOP) {
        if (dp.waiting && now - dp.sent_at >= stop_timeout_ms()) {
            cancel_bench_trial("stop_timeout");
            dp.phase = DP_UNCONFIRMED;
        }
        return;
    }
    if (now - dp.last_tel_at >= WIFI_CONTROL_TEL_MS) cancel_bench_trial("stale_tel");
    else if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_ACK_MS) cancel_bench_trial("ack_timeout");
    else if (awaiting_final_tel() && now-dp.point_at>=50U) cancel_bench_trial("no_speed_report");
    else if (dp.phase == DP_START && !dp.waiting && now-dp.sent_at >= 200U)
        cancel_bench_trial("sample_timeout");
    else if (dp.phase>=DP_KEEP1 && now-(dp.points ? dp.point_at : dp.start_at)
             >=point_deadline()+150U) cancel_bench_trial("point_timeout");
}

static void advance_bench_trial(uint64_t now, bool permitted)
{
    check_bench_deadlines(now);
    if (!bench_trial_active()) return;
    if (dp.phase < DP_STOP && (!permitted || s_stm_startup.state != STM_STARTUP_READY))
        cancel_bench_trial("permission");
    if (dp.waiting || dp.phase == DP_RESULT || dp.phase == DP_STOP_TEL) return;
    if (dp.phase == DP_START && !dp.sample_ready) return;
    if (dp.phase==DP_KEEP1) {
        if (awaiting_final_tel()) return;
        keep_due(now);
        if (dp.phase==DP_RESULT || (dp.phase==DP_KEEP1 && now-dp.sent_at<120U)) return;

        if (dp.phase==DP_KEEP1 && dp.plan.ground.cps && dp.points==1U &&
            now-dp.last_tel_at>40U) return;
    }

    char line[WIFI_CONTROL_UART_FRAME_SIZE + 5U]; /* optional Pnnn, */
    const uint32_t seq = bench_command_sequence(), arm = dp.base + 1U;
    int n;
    switch (dp.phase) {
    case DP_SELECT: case DP_KEEP1: case DP_KEEP2:
        n = snprintf(line, sizeof line, "%s,seq=%" PRIu32 ",arm=%" PRIu32 "\n",
                     bench_command_type(), seq, arm);
        if (dp.phase==DP_KEEP1 && dp.quiet && !dp.echoed) {
            n=snprintf(line,sizeof line,
                "DUTY_KEEP,seq=%" PRIu32 ",arm=%" PRIu32 ",quiet=%" PRIu32 ",since=%" PRIu32 "\n",
                seq,arm,dp.points,dp.since);
            dp.echoed=true;
        }
        break;
    case DP_ARM:
        n = snprintf(line, sizeof line, "ARM,seq=%" PRIu32 "\n", seq);
        break;
    case DP_ZERO:
        n = snprintf(line, sizeof line, "CMD,seq=%" PRIu32
                     ",vx_mmps=0,w_mradps=0,timeout_ms=300\n", seq);
        break;
    case DP_START: {
        static const char *const modes[] = {"UP", "DOWN", "RESTART", "RDOWN", "SEEK", "SSTEP"};
        n = snprintf(line, sizeof line, "%s,seq=%" PRIu32 ",arm=%" PRIu32
                     ",mode=%s,dir=%c,lo=%u,hi=%u,step=%u\n", bench_command_type(), seq, arm,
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
    if (dp.plan.air.tag[0] && (dp.phase==DP_SELECT || dp.phase==DP_START ||
        dp.phase==DP_KEEP1 || dp.phase==DP_KEEP2) && n>0 && (size_t)n<sizeof line) {
        char body[sizeof line];
        memcpy(body,line,(size_t)n+1);
        n = snprintf(line,sizeof line,"%s,%s",dp.plan.air.tag,body);
    }
    if (dp.plan.ground.cps && (dp.phase==DP_SELECT || dp.phase==DP_START ||
        dp.phase==DP_KEEP1 || dp.phase==DP_KEEP2) && n>0 && (size_t)n<sizeof line) {
        char original[sizeof line];
        memcpy(original,line,(size_t)n+1);
        n = snprintf(line, sizeof line, GROUND_TRIAL_TAG "%s", GROUND_TRIAL_ARGS(dp.plan.ground), original);
    }
    if (dp.plan.track_pair && (dp.phase==DP_SELECT || dp.phase==DP_START ||
        dp.phase==DP_KEEP1 || dp.phase==DP_KEEP2) && n>0 && (size_t)n<sizeof line) {
        char body[sizeof line];
        memcpy(body, line, (size_t)n + 1U);
        n = snprintf(line, sizeof line, "B1%s,%s", track_pair_code(dp.plan.track_pair), body);
    }
    dp.sent_at = now;
    dp.waiting = true;
    if (n <= 0 || (size_t)n >= sizeof line || preview_write(STM_UART_PORT, line, n) != n) {
        bool stop_failed = dp.phase == DP_STOP;
        cancel_bench_trial("short_write");
        if (stop_failed) dp.phase = DP_UNCONFIRMED;
    }
}
