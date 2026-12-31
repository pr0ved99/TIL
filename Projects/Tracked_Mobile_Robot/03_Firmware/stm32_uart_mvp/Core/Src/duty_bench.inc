#include "duty_uart.h"

#if TMR_SENSOR_LINK_BENCH_ENABLED || UART_MVP_OUTPUT_TEST_ENABLED || \
    UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED || UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
#error "Use a dedicated duty preview build"
#endif

typedef enum {
    PREVIEW_IDLE, PREVIEW_WAIT_ARM, PREVIEW_WAIT_ZERO,
    PREVIEW_WAIT_START, PREVIEW_WAIT_KEEP, PREVIEW_CLOSED
} preview_phase_t;

static struct {
    preview_phase_t phase;
    uint32_t arm, seq, selected_ms, errors, drops;
    duty_trial_t trial;
    unsigned track_pair;
} preview;

/* F5 = forward 120 permille for 5 s. Reject the old 1 s tag "12". */
enum { PAIR_FORWARD_12 = 5, FORWARD_12_PM = 120 };

static const char *track_pair_code(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR", "F5"};
    return id <= PAIR_FORWARD_12 ? allowed[id] : "";
}

static bool tracks_opposed(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left_track_sign(unsigned id)
{
    return id == 1U || id == 4U || id == PAIR_FORWARD_12 ? 1 : -1;
}

static uint16_t track_pair_permille(unsigned id)
{
    if (id == PAIR_FORWARD_12) return FORWARD_12_PM;
    return id >= 1U && id <= 4U ? 90U : 0U;
}

static int16_t right_track_pwm(int16_t level)
{
    return tracks_opposed(preview.track_pair) ? (int16_t)-level : level;
}
/* 첫 적용값을 최종 결과 프레임과 대조한다. */
static volatile int16_t preview_first_permille;

#include "speed_controller.h"
#include "../../../shared/ground_pi.h"
#include "../../../shared/motor_bench.h"

static motor_bench_t air_plan;
static int16_t air_pwm[2];

typedef struct {
    bool enabled, tracking;
    uint32_t arm;
    int32_t target;
    speed_loop_t loop;
    speed_control_t ctl;
    uint32_t waiting_keep;
    bool held, keep_ready;
    speed_result_t pending_output;
    speed_control_t pending_ctl;
    encoder_sample_t window_sample;
    int64_t origin[2];
} speed_trial_t;

static speed_trial_t speed;
static speed_clock_t encoder_clocks;
static uint32_t encoder_snapshot_ms;

/* Called by the same foreground code as uart_mvp_set_encoder_sample.
 * Capture both timestamps with this counter snapshot, before polling UART. */
void uart_mvp_speed_snapshot(uint32_t sample, uint32_t tim3, uint32_t tim5)
{
    encoder_snapshot_ms = sample;
    encoder_clocks = (speed_clock_t){tim3, tim5};
}

/* Freeze the physical direction at SELECT through the terminal reply. */
static ground_profile_t trial_profile;

static inline int16_t expected_track_pwm(const duty_trial_t *t, const speed_trial_t *s, unsigned side)
{
    if (air_plan.tag[0]) return air_pwm[side];
    const int16_t level = s->tracking ? s->loop.result.pm[side] :
                          duty_trial_output(t, side);
    if (s->enabled) return (int16_t)(ground_sign(trial_profile, side) * level);
    return side == 1U ? right_track_pwm(level) : level;
}
static void preview_close(void)
{
    if (preview.phase == PREVIEW_IDLE || preview.phase == PREVIEW_CLOSED) return;
    preview.phase = PREVIEW_CLOSED;
    air_pwm[0] = air_pwm[1] = 0;
    duty_trial_cancel(&preview.trial);
    speed = (speed_trial_t){0};
    motor_output_stop_all();
    if (s_state == ROBOT_ARMED) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
}

/* 선택 대기 중과 ARM 이후의 조건을 분리한다. */
static bool preview_ready(void)
{
    const motor_output_applied_t out = motor_output_get_applied();
    return !s_tx_fault && !s_estop_latched && !estop_input_active() &&
        !s_rx_desync_pending && s_rx_line_mode == UART_RX_COLLECT &&
        !s_line_overflow && !s_distance_mm && !s_vx_mmps && !s_w_mradps &&
        out.left_signed_permille==expected_track_pwm(&preview.trial, &speed, 0) &&
        out.right_signed_permille==expected_track_pwm(&preview.trial, &speed, 1);
}

static bool preview_live(uint32_t now)
{
    if (!preview_ready() || s_error_count != preview.errors ||
        ring_buffer_dropped(&s_rx_rb) != preview.drops) return false;
    if (preview.phase == PREVIEW_WAIT_ARM)
        return s_state == ROBOT_DISARMED &&
            now - preview.selected_ms < CMD_TIMEOUT_DEFAULT_MS;
    return s_state == ROBOT_ARMED && s_encoder_arm_valid &&
        s_encoder_arm_seq == preview.arm && s_cmd_timeout_ms == CMD_TIMEOUT_DEFAULT_MS &&
        now - s_last_cmd_ms < CMD_TIMEOUT_DEFAULT_MS;
}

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
    /* Only normalize the controller's private sample. Wrong-way motion
     * remains negative. TEL, DRIVE and the stored encoder sample stay physical. */
    if (speed.enabled && trial_profile.turn) {
        const unsigned i = ground_sign(trial_profile, 0) < 0 ? 0U : 1U;
        const int max_pm = trial_profile.start_pm > GROUND_PI_MAX_PM ?
            (int)trial_profile.start_pm : GROUND_PI_MAX_PM;
        if (!ground_valid(trial_profile) || sample.count[i] == INT64_MIN ||
            sample.cps[i] == INT32_MIN || sample.applied[i] < -max_pm || sample.applied[i] > max_pm) {
            sample.valid = false;
        } else {
            sample.count[i] = -sample.count[i];
            sample.cps[i] = -sample.cps[i];
            sample.applied[i] = (int16_t)-sample.applied[i];
        }
    } else if (tracks_opposed(preview.track_pair)) {
        if (sample.count[1] == INT64_MIN || sample.cps[1] == INT32_MIN ||
            sample.applied[1] < -90 || sample.applied[1] > 90) {
            sample.valid = false;
        } else {
            sample.count[1] = -sample.count[1];
            sample.cps[1] = -sample.cps[1];
            sample.applied[1] = right_track_pwm(sample.applied[1]);
        }
    }
    return sample;
}

/* Keep the report count available after preview_close clears the loop. */
static unsigned speed_report_count;

static void send_trial_reply(const char *fmt, ...)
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
    if (air_plan.tag[0]) uart_sendf("%s,%s",air_plan.tag,text);
    else if (preview.track_pair) uart_sendf("B1%s,%s", track_pair_code(preview.track_pair), text);
    else if (trial_profile.cps) uart_sendf(GROUND_TRIAL_TAG "%u,%s",
            GROUND_TRIAL_ARGS(trial_profile), speed_report_count, text);
    else uart_sendf("%s", text);
}

static void send_trial_ack(uint32_t seq, const char *type)
{
    if ((!trial_profile.cps && !preview.track_pair && !air_plan.tag[0]) || !strcmp(type, "CMD")) send_ack(seq, type);
    else send_trial_reply("ACK,seq=%lu,type=%s,t_ms=%lu\n",
                (unsigned long)seq, type, (unsigned long)HAL_GetTick());
}

/* Called once after the actual signed output has been applied and checked.
 * Increment even when two successive corrections happen to be identical. */
static void send_speed_report(uint32_t now)
{
    if (!speed.tracking || speed.loop.result.status != SPEED_LOOP_COMPUTED) return;
    motor_output_applied_t a = motor_output_get_applied();
    /* DRIVE t_ms identifies the encoder window, not UART send time. */
    ++speed_report_count;
    /* If a periodic TEL already used this tick, schedule the new snapshot
     * for the next tick. Never delay the control loop or invent a timestamp. */
    const uint32_t defer_ms = (s_last_tel_ms == now) ? 1U : 0U;
    s_last_tel_ms = now - TEL_PERIOD_MS + defer_ms;
    send_trial_reply("DRIVE,arm=%lu,lc=%ld,rc=%ld,lp=%d,rp=%d,at=%lu,t_ms=%lu\n",
            (unsigned long)preview.arm, (long)s_left_cps, (long)s_right_cps,
            a.left_signed_permille, a.right_signed_permille,
            (unsigned long)HAL_GetTick(), (unsigned long)speed.loop.window_ms);
}
static void preview_ack(uint32_t seq, const char *type, uint32_t now)
{
    preview.seq = s_last_seq = seq;
    s_last_accepted_cmd_ms = s_last_cmd_ms = now;
    s_has_accepted_cmd = 1U;
    send_trial_ack(seq, type);
}

/* A stop resets PWM immediately. The next step is possible only after
 * a fresh sample, a quiet interval and an echo bound to this run. */
static unsigned bench_index;
static bool quiet_sent, quiet_echoed;
static uint32_t quiet_since;

static bool bench_echo(const char *line, size_t len, duty_msg_t *m)
{
    if (!quiet_sent || quiet_echoed || preview.trial.phase!=DUTY_REST ||
        preview.phase!=PREVIEW_WAIT_KEEP || preview.seq==UINT32_MAX) return false;
    char expected[96];
    int n=snprintf(expected,sizeof expected,
        "DUTY_KEEP,seq=%lu,arm=%lu,quiet=%u,since=%lu",
        (unsigned long)preview.seq+1UL,(unsigned long)preview.arm,bench_index,
        (unsigned long)quiet_since);
    if (n<=0 || (size_t)n>=sizeof expected || (size_t)n!=len || memcmp(line,expected,len)) return false;
    *m=(duty_msg_t){.type=DUTY_MSG_KEEP,.seq=preview.seq+1U,.arm_seq=preview.arm};
    quiet_echoed=true;
    return true;
}

enum { OUTPUT_FAULT_CHECK = 1, OUTPUT_FAULT_RANGE, OUTPUT_FAULT_TIME, OUTPUT_FAULT_LIVE, OUTPUT_FAULT_WRITE };

static void abort_on_output_fault(unsigned site, int16_t left, int16_t right,
                            const duty_input_t *before, uint32_t now)
{
    /* The diagnostic uses the physical PWM just before the attempted update. */
    int applied[2] = {before->applied[0], before->applied[1]};
    for (unsigned i = 0; i < 2; ++i) {
        if (applied[i] >= -MOTOR_OUTPUT_MAX_DUTY_PERMILLE && applied[i] <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE)
            applied[i] *= ground_sign(trial_profile, i);
    }
    preview_close();
    send_trial_reply("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=0,t_ms=%lu,"
            "site=%u,ql=%d,qr=%d,al=%d,ar=%d\n",
            (unsigned long)preview.arm, (unsigned long)preview.seq,
            (unsigned)DUTY_OUTPUT, (unsigned long)now, site,
            (int)left, (int)right, applied[0], applied[1]);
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

/* Use the measured encoder, CPS, and actual signed PWM. Never substitute
 * expected movement. The 300 ms lease also applies during a start search. */
static int16_t bench_update(duty_trial_t *t, duty_input_t *in, uint32_t now)
{
    if (bench_index && t->phase==DUTY_REST && now-t->phase_ms<2000U &&
        !quiet_echoed && now-t->still_ms>=400U) in->permitted=false;
    int16_t value=duty_trial_update(t,in,now);
    if (quiet_sent && t->phase==DUTY_REST && t->still_ms!=quiet_since) {
        duty_trial_cancel(t);
        return 0;
    }
    return value;
}

/* START 응답에 선택한 쪽을 그대로 돌려준다. ESP32는 일치해야 KEEP을 보낸다. */
static const char *bench_start_name(duty_target_t target)
{
    return target==DUTY_LEFT ? "DUTY_LEFT" : target==DUTY_RIGHT ? "DUTY_RIGHT" : "DUTY_START";
}

static bool speed_plan_ok(const duty_msg_t *m)
{
    const duty_plan_t *p = &m->plan;
    return !speed.enabled || (speed.arm == m->arm_seq && speed_mode_name(speed.ctl.mode) && speed.loop.result.status == SPEED_LOOP_IDLE &&
        p->target == DUTY_BOTH && p->mode == DUTY_DOWN &&
        p->high == ground_level_pm(trial_profile) &&
        p->low == p->high && p->step == 1U && speed.ctl.mode == SPEED_MODE_PI &&
        speed.target == trial_profile.cps && ground_valid(trial_profile) &&
        (speed.target > 0 ? 1 : -1) == p->direction);
}

static duty_reason_t speed_failure(speed_status_t status)
{
    switch (status) {
    case SPEED_LOOP_ZERO: case SPEED_LOOP_PERMISSION: return DUTY_PERMISSION;
    case SPEED_LOOP_TIMEOUT: return DUTY_TIMEOUT;
    case SPEED_LOOP_POLL_GAP: return DUTY_POLL_GAP;
    case SPEED_LOOP_SAMPLE: return DUTY_SAMPLE;
    case SPEED_LOOP_DIRECTION: return DUTY_REVERSE;
    case SPEED_LOOP_NO_START: return DUTY_NO_START;
    case SPEED_LOOP_LOST_MOTION: return DUTY_STOPPED;
    default: return DUTY_OUTPUT;
    }
}

static void reject_speed(duty_trial_t *t, duty_reason_t reason)
{
    duty_trial_cancel(t);
    t->reason = reason;
}

static duty_reason_t check_ground_limits(const speed_trial_t *s, const duty_input_t *in,
                                     unsigned *sides)
{
    unsigned reverse = 0, fast = 0, far = 0;
    uint64_t delta[2];
    for (unsigned i = 0; i < 2; ++i) {
        if (in->count[i] < s->origin[i] || in->cps[i] < 0) reverse |= 1U << i;
        if (in->cps[i] >= 1000) fast |= 1U << i;
        delta[i] = (uint64_t)in->count[i] - (uint64_t)s->origin[i];
        if (delta[i] >= trial_profile.limit) far |= 1U << i;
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
{
    if (!s->enabled || t->final_rest) {
        (void)bench_update(t, in, now);
        return;
    }
    if (s->arm != in->arm_seq || !ground_valid(trial_profile) || s->target != trial_profile.cps ||
        s->ctl.mode != SPEED_MODE_PI || (s->target > 0 ? 1 : -1) != t->plan.direction) {
        reject_speed(t, DUTY_PERMISSION);
        return;
    }
    if (encoder_snapshot_ms != in->sample_ms || encoder_clocks.tim3_ms != encoder_clocks.tim5_ms ||
        in->sample_ms - encoder_clocks.tim3_ms >= 100U) {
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
            duty_reason_t why = check_ground_limits(s, in, &sides);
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
            in->sample_ms != encoder_clocks.tim3_ms) return;

        const speed_loop_config_t cfg = {.arm_seq=s->arm, .kp_milli=speed_kp_milli(s->ctl.mode), .cap_pm=GROUND_PI_MAX_PM};
        speed_result_t first = trial_profile.start_pm ?
            speed_loop_attach_pivot(&s->loop, cfg, trial_profile.start_pm, in, encoder_clocks, now) :
            speed_loop_attach(&s->loop, cfg, s->target, true, in, encoder_clocks, now);
        if (first.status != SPEED_LOOP_HOLD) {
            reject_speed(t, speed_failure(first.status));
            return;
        }
        s->tracking = true;
        return;
    }

    /* Independent outputs replace the equal-output startup check. Keep
     * phase_ms anchored to the first PWM write across the handoff. */
    speed_result_t out = update_speed_control(&s->loop, &s->ctl, s->target, in, encoder_clocks, now);
    if (out.status != SPEED_LOOP_HOLD && out.status != SPEED_LOOP_COMPUTED) {

        reject_speed(t, speed_failure(out.status));
        for (unsigned i=0; i<2; ++i) {
            if (out.status == SPEED_LOOP_LOST_MOTION &&
                (!in->cps[i] || in->count[i] == s->loop.baseline[i]))
                t->fault_sides |= 1U<<i;
            if (out.status == SPEED_LOOP_DIRECTION && (t->plan.direction>0 ?
                in->cps[i]<0 || in->count[i]<s->loop.last.count[i] :
                in->cps[i]>0 || in->count[i]>s->loop.last.count[i]))
                t->fault_sides |= 1U<<i;
        }
        return;
    }
    unsigned sides;
    duty_reason_t why = check_ground_limits(s, in, &sides);
    if (why != DUTY_OK) {
        reject_speed(t, why);
        t->fault_sides = sides;
        return;
    }
    if (now - t->phase_ms >= ground_ms(trial_profile)) {
        enter_final_rest(t, s, in, now);
    }
}

/* Foreground only. Keep the decision inputs until USB is ready. */
#if TMR_LINK_DIAGNOSTICS_ENABLED
static struct {
    const char *why;
    uint32_t arm, tick, age, waiting;
    unsigned reports, len, queued, held;
} rx_fault_trace;

uint16_t uart_mvp_take_rx_trace(char *line, uint16_t capacity)
{
    if (!rx_fault_trace.why || s_state == ROBOT_ARMED || !line || !capacity) return 0U;
    int n = snprintf(line, capacity,
        "RX_UPDATE,arm=%lu,t_ms=%lu,reports=%u,why=%s,len=%u,queued=%u,"
        "age_ms=%lu,held=%u,waiting=%lu\r\n",
        (unsigned long)rx_fault_trace.arm, (unsigned long)rx_fault_trace.tick, rx_fault_trace.reports,
        rx_fault_trace.why, rx_fault_trace.len, rx_fault_trace.queued, (unsigned long)rx_fault_trace.age,
        rx_fault_trace.held, (unsigned long)rx_fault_trace.waiting);
    if (n <= 0 || n >= capacity) return 0U;
    rx_fault_trace.why = NULL;
    return (uint16_t)n;
}
#endif

static bool abort_rx_update(uint32_t now, const char *why, unsigned queued, uint32_t age)
{
#if TMR_LINK_DIAGNOSTICS_ENABLED
    rx_fault_trace.why = why;
    rx_fault_trace.arm = preview.arm;
    rx_fault_trace.tick = now;
    rx_fault_trace.age = age;
    rx_fault_trace.waiting = speed.waiting_keep;
    rx_fault_trace.reports = speed_report_count;
    rx_fault_trace.len = s_line_len;
    rx_fault_trace.queued = queued;
    rx_fault_trace.held = speed.held;
#else
    (void)why;
    (void)queued;
    (void)age;
#endif
    bench_fault(DUTY_RX_UPDATE, 0U, now);
    return false;
}

/* A partial line can veto a write. It can never authorize one. */
static const char *check_keep_prefix(unsigned queued)
{
    if (preview.seq == UINT32_MAX) return "seq_limit";
    char expected[64];
    int n = air_plan.tag[0] ?
        snprintf(expected, sizeof expected, "%s,DUTY_KEEP,seq=%lu,arm=%lu\n",
                 air_plan.tag, (unsigned long)preview.seq + 1UL, (unsigned long)preview.arm) :
        snprintf(expected, sizeof expected, GROUND_TRIAL_TAG "DUTY_KEEP,seq=%lu,arm=%lu\n",
                     GROUND_TRIAL_ARGS(trial_profile), (unsigned long)preview.seq + 1UL, (unsigned long)preview.arm);
    if (n <= 0 || (size_t)n >= sizeof expected || s_line_len + queued > (size_t)n ||
        memcmp(s_line, expected, s_line_len)) return "prefix";
    /* The ISR only appends. Leave all bytes for the normal parser. */
    unsigned tail = s_rx_rb.tail;
    for (unsigned i = 0; i < queued; ++i) {
        if (s_rx_rb.buffer[(tail + i) % RING_BUFFER_SIZE] !=
            (uint8_t)expected[s_line_len + i]) return "prefix";
    }
    return NULL;
}

/* A single slot belongs to the current 100 ms encoder window. While the
 * next KEEP is incomplete, advance the window but not PWM or the integrator. */
static bool apply_motor_output(duty_trial_t next, speed_trial_t proposed, uint32_t now, bool *retry_rx)
{
    /* Check the original PWM edge before any fragmented KEEP can defer a write. */
    if (trial_profile.start_pm > GROUND_PI_MAX_PM && !speed_report_count &&
        preview.trial.phase == DUTY_RUN && now - preview.trial.phase_ms >= GROUND_BOOST_MS) {
        bench_fault(DUTY_LAUNCH_TIMEOUT, 0U, now);
        return false;
    }
    bool update = speed.tracking && proposed.tracking &&
                  proposed.loop.result.status == SPEED_LOOP_COMPUTED;
    if (update) proposed.window_sample = s_encoder_sample;
    if (speed.waiting_keep && proposed.tracking &&
        (speed.loop.last.cps[0] != (int64_t)s_left_cps * ground_sign(trial_profile, 0) ||
         speed.loop.last.cps[1] != (int64_t)s_right_cps * ground_sign(trial_profile, 1))) {
        bench_fault(DUTY_SAMPLE, 0U, now);
        return false;
    }
    if (proposed.tracking && (update || speed.waiting_keep)) {
        unsigned queued = ring_buffer_available(&s_rx_rb);
        uint32_t age = HAL_GetTick() - proposed.loop.window_ms;
        if (speed.waiting_keep || queued || s_line_len) {
            if (age > 5U || (speed.waiting_keep && update))
                return abort_rx_update(now, "timeout", queued, age);
            if (queued && retry_rx) {
                *retry_rx = true;
                return false;
            }
            if (speed.keep_ready) {
                if (queued || s_line_len || !speed.waiting_keep ||
                    speed.waiting_keep != preview.seq + 1U)
                    return abort_rx_update(now, "extra", queued, age);
                proposed.loop.result = speed.pending_output;
                proposed.ctl = speed.pending_ctl;
                proposed.waiting_keep = 0U;
                proposed.held = false;
            } else {
                const char *why = check_keep_prefix(queued);
                if (why) return abort_rx_update(now, why, queued, age);
                if (update) {
                    proposed.pending_output = proposed.loop.result;
                    proposed.pending_ctl = proposed.ctl;
                    proposed.loop.result = speed.loop.result;
                    proposed.loop.result.status = SPEED_LOOP_HOLD;
                    proposed.ctl = speed.ctl;
                    proposed.waiting_keep = preview.seq + 1U;
                    proposed.held = true;
                }
            }
        }
    }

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
        const int along_left = ground_sign(trial_profile, 0) * left;
        const int along_right = ground_sign(trial_profile, 1) * right;
        const bool elevated = along_left > GROUND_PI_MAX_PM || along_right > GROUND_PI_MAX_PM;
        const bool launching = !speed_report_count &&
            (!proposed.tracking || proposed.loop.result.status == SPEED_LOOP_HOLD);
        if (next.phase != DUTY_RUN || !ground_valid(trial_profile) ||
            along_left <= 0 || along_right <= 0 ||
            (elevated && (!launching || along_left != (int)trial_profile.start_pm ||
                          along_right != (int)trial_profile.start_pm))) {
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
        /* A KEEP or an attach cannot restart the launch interval. */
        if (trial_profile.start_pm > GROUND_PI_MAX_PM && !speed_report_count &&
            at - next.phase_ms >= GROUND_BOOST_MS) {
            bench_fault(DUTY_LAUNCH_TIMEOUT, 0U, at);
            return false;
        }
        if (at - next.phase_ms >= ground_ms(trial_profile)) {
            if (at - next.phase_ms != ground_ms(trial_profile) || at - now != 1U ||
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
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}

#include "motor_bench.inc"

static bool preview_message(const duty_msg_t *m, uint32_t now, ground_profile_t profile,
                            unsigned pair, motor_bench_t air)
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
        preview.track_pair = pair;
        air_plan = air;
        trial_profile = profile;
        speed_report_count = 0;
        speed = (speed_trial_t){.enabled=!air.tag[0], .ctl={.mode=SPEED_MODE_PI},
                                .target=profile.cps, .arm=m->arm_seq};
        bench_index=0;
        quiet_sent=quiet_echoed=false;
        preview.phase = PREVIEW_WAIT_ARM;
        preview.arm = m->arm_seq;
        preview.seq = m->seq;
        preview.selected_ms = now;
        preview.errors = s_error_count;
        preview.drops = ring_buffer_dropped(&s_rx_rb);
        send_trial_ack(m->seq, "DUTY_GROUND");
        return true;
    }

    duty_input_t in = preview_input(now);
    if (!in.permitted || !in.valid || m->arm_seq != preview.arm ||
        preview.seq == UINT32_MAX || m->seq != preview.seq + 1U) return false;
    if (air_plan.tag[0]) {
        if (m->type == DUTY_MSG_START && preview.phase == PREVIEW_WAIT_START) {
            if (!motor_bench_begin(m, &in, now)) return false;
            preview.phase = PREVIEW_WAIT_KEEP;
            preview_ack(m->seq, bench_start_name(m->plan.target), now);
            return true;
        }
        if (m->type != DUTY_MSG_KEEP || preview.phase != PREVIEW_WAIT_KEEP) return false;
        unsigned sides = 0;
        duty_reason_t why = motor_bench_guard(&in, now, &sides);
        if (why != DUTY_OK) bench_fault(why, sides, now);
        else preview_ack(m->seq, "DUTY_KEEP", now);
        return true;
    }
    if (m->type == DUTY_MSG_START && preview.phase == PREVIEW_WAIT_START) {
        in.last_cmd_ms = now;
        const uint16_t limit = pair ? track_pair_permille(pair) :
            trial_profile.start_pm ? (uint16_t)trial_profile.start_pm : GROUND_PI_MAX_PM;
        if (pair && (!limit || speed.enabled || m->plan.target != DUTY_BOTH ||
            m->plan.mode != DUTY_DOWN || m->plan.direction != left_track_sign(pair) ||
            m->plan.low != limit || m->plan.high != limit || m->plan.step != 1U)) return false;
        if (!speed_plan_ok(m)) return false;
        if (!duty_trial_begin(&preview.trial, &m->plan, limit, &in, now)) return false;
        preview.trial.forward12_5s = (pair == PAIR_FORWARD_12);
        /* The profile was checked at SELECT and matched at START. Bind only
         * these magnitudes, never arbitrary per-track values from the wire. */
        if (speed.enabled && trial_profile.turn == GROUND_LIFTED_LEFT) {
            for (unsigned i = 0; i < 2; ++i)
                preview.trial.start_pm[i] = ground_start_pm(trial_profile, i);
        }

        preview.phase = PREVIEW_WAIT_KEEP;
        /* 첫 KEEP 전에 어느 궤도와 탐색 방식을 승인했는지 함께 대조한다. */
        const char *type = bench_start_name(m->plan.target);
        if (m->plan.mode == DUTY_SEEK)
            type = m->plan.target == DUTY_LEFT ? "SEEK_LEFT" : "SEEK_RIGHT";
        if (m->plan.mode == DUTY_SEEK_STEP)
            type = m->plan.target == DUTY_LEFT ? "SSTEP_LEFT" : "SSTEP_RIGHT";
        preview_ack(m->seq, type, now);
        return true;
    }
    if (m->type != DUTY_MSG_KEEP || preview.phase != PREVIEW_WAIT_KEEP) return false;

    /* 이전 승인 시각으로 먼저 검사한다. 남은 RX 처리 전에 전환을 확정하지 않는다. */
    duty_trial_t check = preview.trial;
    speed_trial_t dry = speed;
    predict_trial_state(&check, &dry, &in, now);
    if (check.phase == DUTY_ABORT || (!speed.enabled && check.phase == DUTY_DONE)) {
        if (check.phase==DUTY_ABORT) bench_fault(check.reason,check.fault_sides,now);
        else preview_close();
        return true;
    }
    /* If this KEEP completes in the control window, serialize DRIVE first.
     * Validate against the old lease above. Never acknowledge a fragment. */
    if (speed.tracking && dry.tracking &&
        (speed.waiting_keep || dry.loop.result.status == SPEED_LOOP_COMPUTED)) {
        if (speed.keep_ready) return false;
        speed.keep_ready = true;
    } else {
        preview_ack(m->seq, "DUTY_KEEP", now);
    }
    return true;
}

/* false일 때만 기존 처리기로 넘긴다. 허용 목록은 PING, DISARM, 선택 후 ARM이다. */
static bool preview_intercept(const char *line, size_t len,
    uart_frame_parse_result_t parsed, const uart_frame_t *f)
{
    const uint32_t now = HAL_GetTick();
    if (parsed == UART_FRAME_PARSE_OK) {
        if (f->type == UART_FRAME_TYPE_DISARM) {
            preview_close();
            return false;
        }
        if (f->type == UART_FRAME_TYPE_PING) return false;
        if (f->type == UART_FRAME_TYPE_ARM && preview.phase == PREVIEW_WAIT_ARM &&
            f->seq == preview.arm && preview_live(now)) {
            preview.seq = f->seq;
            preview.phase = PREVIEW_WAIT_ZERO;
            return false;
        }
        /* 0 명령도 일반 모터 변환 함수를 통과시키지 않는다. */
        if (f->type == UART_FRAME_TYPE_CMD && preview.phase == PREVIEW_WAIT_ZERO &&
            preview_live(now) && f->seq == preview.arm + 1U &&
            f->timeout_ms == CMD_TIMEOUT_DEFAULT_MS &&
            !f->vx_mmps && !f->w_mradps && !f->distance_mm) {
            preview.phase = PREVIEW_WAIT_START;
            preview_ack(f->seq, "CMD", now);
            return true;
        }
    }
    duty_msg_t m;

    ground_profile_t profile = {0};
    motor_bench_t air = {0};
    const bool motor = len > MOTOR_BENCH_TAG_LEN && line[MOTOR_BENCH_TAG_LEN] == ',' &&
                       motor_bench_decode(line, &air);
    const char *body = motor ? line + MOTOR_BENCH_TAG_LEN + 1 : ground_prefix(line, &profile);
    size_t skip = body ? (size_t)(body-line) : len;
    const bool same = ground_same(profile, trial_profile) && !preview.track_pair &&
                      !strcmp(air.tag, air_plan.tag);
    bool decoded = body && skip < len && (motor || ground_valid(profile)) &&
        (duty_uart_parse(body, len-skip, &m) || (same && bench_echo(body,len-skip,&m)));
    if (decoded && (m.type == DUTY_MSG_SELECT || same) &&
        preview_message(&m, now, profile, 0U, air)) return true;
    preview_close();
    const char *type = uart_frame_type_name(f->type);
    if (decoded) {
        if (m.type == DUTY_MSG_SELECT) type = "DUTY_GROUND";
        else if (m.type == DUTY_MSG_START) type = bench_start_name(m.plan.target);
        else type = "DUTY_KEEP";
    }
    send_err(decoded ? m.seq : f->seq, type, "BENCH_BLOCKED");
    return true;
}

static void preview_poll(bool *retry_rx)
{
    if (preview.phase==PREVIEW_IDLE || preview.phase==PREVIEW_CLOSED) return;
    uint32_t now=HAL_GetTick();
    if (!preview_live(now)) {
        preview_close();
        return;
    }
    if (preview.phase!=PREVIEW_WAIT_KEEP) return;
    if (air_plan.tag[0]) {
        motor_bench_poll(now);
        return;
    }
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
        if (speed.keep_ready) {
            speed.keep_ready = false;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
            preview_ack(preview.seq + 1U, "DUTY_KEEP", now);
        }
    } else {
        /* An unfinished line can be a stop. Do not postpone any zero. */
        if (((value && value!=old) || next.phase==DUTY_DONE) &&
            (s_line_len || ring_buffer_available(&s_rx_rb))) return;
        if (value!=old) {
            if (!value) motor_output_stop_all();
            else if ((preview.track_pair && (preview.seq <= preview.arm + 2U ||
                      value != track_pair_permille(preview.track_pair) * left_track_sign(preview.track_pair))) ||
                     value < -100 || value > (preview.track_pair == PAIR_FORWARD_12 ? FORWARD_12_PM : 100) ||
                     !preview_live(HAL_GetTick()) ||
                     motor_output_set_signed(duty_output(next.plan.target,0,value),
                                             right_track_pwm(duty_output(next.plan.target,1,value)))!=HAL_OK) {
                bench_fault(DUTY_OUTPUT,0U,now);
                return;
            }
            preview.trial=next;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
        } else preview.trial=next;
    }
    if (value!=old) {
        quiet_sent=quiet_echoed=false;
        if (!bench_index) preview_first_permille=value;
        ++bench_index;
        if (duty_seeking(next.plan.mode)) {
            send_trial_reply("DUTY_POINT,arm=%lu,i=%u,value=%d,t_ms=%lu,m=%08lx%08lx\n",
                       (unsigned long)preview.arm,bench_index,(int)value,(unsigned long)now,
                       (unsigned long)next.misses[1],(unsigned long)next.misses[0]);
        } else {
            send_trial_reply("DUTY_POINT,arm=%lu,i=%u,value=%d,t_ms=%lu\n",
                       (unsigned long)preview.arm,bench_index,(int)value,(unsigned long)now);
        }
    }
    /* Both tracks must be still. Signal the midpoint once, then require
     * the remaining 200 ms and a matching echo before any restart. */
    if (bench_index && !quiet_sent && next.phase==DUTY_REST &&
        next.still_ms-next.phase_ms<1600U && now-next.still_ms>=200U &&
        now-in.sample_ms<=5U) {
        quiet_sent=true;
        quiet_since=next.still_ms;
        send_trial_reply("DUTY_QUIET,arm=%lu,i=%u,since=%lu,t_ms=%lu\n",
                   (unsigned long)preview.arm,bench_index,(unsigned long)quiet_since,
                   (unsigned long)now);
    }
    if (next.phase==DUTY_DONE) {
        preview_close();
        if (duty_seeking(next.plan.mode)) {
            send_trial_reply("DUTY_RESULT,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu,m=%08lx%08lx\n",
                       (unsigned long)preview.arm,(unsigned long)preview.seq,
                       (int)preview_first_permille,(unsigned long)now,
                       (unsigned long)next.misses[1],(unsigned long)next.misses[0]);
        } else {
            send_trial_reply("DUTY_RESULT,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu\n",
                       (unsigned long)preview.arm,(unsigned long)preview.seq,
                       (int)preview_first_permille,(unsigned long)now);
        }
    }
}
