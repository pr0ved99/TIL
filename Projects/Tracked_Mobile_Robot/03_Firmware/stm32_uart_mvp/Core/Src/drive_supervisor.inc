/* AS1 belongs to the main-loop UART task. Use the DS1 ticket storage and
 * scheduler only. Never route a motion request through the legacy parser. */
#include "../../../shared/motor_bench.h"
enum { A48_IDLE, A48_SEL, A48_ARM, A48_ZERO, A48_REST, A48_RUN, A48_COAST, A48_DONE };
static struct {
    unsigned phase, good;
    motor_bench_t plan;
    uint32_t poll, since, on, off, still, usb, window, sample, left_ms, right_ms;
    int64_t prev, baseline;
    int32_t cps;
    uint32_t last_sample;
    bool window_seen, offered, confirmed, log_pending, idle_fault;
    const char *reason;
    uint32_t end_ms;
    unsigned end_phase;
    air48_adc_t end_adc;
    uint32_t syncs, wait_seq;
    bool waiting_irq;
    uint32_t back_ms, end_sample;
    int64_t back_prev, end_prev, end_count;
    int32_t back_cps, end_cps;
    bool end_valid;
} air48;
#if TMR_AXIS_CONTROL_ENABLED
#include "drive_motion_monitor.inc"
#endif

#if TMR_TRACK183_ENABLED
static const char *drive_check_safety(uint32_t *clock, bool tx_only);
#include "drive_runtime.inc"
#endif

void air48_encoder_time(uint32_t ms, uint32_t left_ms, uint32_t right_ms)
{
    air48.sample = ms;
    air48.left_ms = left_ms;
    air48.right_ms = right_ms;
}

void drive_abort(const char *reason)
{
    if (!dry44.active) return;
    motor_output_stop_all();
    air48.end_ms = HAL_GetTick();
    air48.end_phase = air48.phase;
    air48.end_adc = air48_adc_snapshot();
    const bool left = air48.plan.side == 1U;
    air48.end_valid = s_encoder_sample.valid;
    air48.end_sample = s_encoder_sample.sample_ms;
    air48.end_prev = air48.prev;
    air48.end_count = left ? s_encoder_sample.left_count : s_encoder_sample.right_count;
    air48.end_cps = left ? s_left_cps : s_right_cps;
    if (air48.phase == A48_RUN) air48.off = air48.end_ms;
    air48.reason = reason;
    air48.log_pending = true;
    dry44.active = false;
    dry44.pending = 0;
    s_encoder_arm_valid = s_encoder_sample.arm_valid = false;
    s_encoder_arm_seq = s_encoder_sample.arm_seq = 0;
    s_has_accepted_cmd = false;
    if (!estop_enforce_latch()) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
    pair41_clear();
#if TMR_TRACK183_ENABLED
    dv_off(reason);
    /* Capture after the outputs are off, independently of the USB log reader. */
    track183_queue_end(trk_log);
#endif
}

int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
#if TMR_TRACK183_ENABLED
    return trk_log(dst, size);
#elif TMR_MANUAL_ENABLED
    return g181_log(dst, size);
#elif TMR_GROUND180_ENABLED
    return g180_log(dst, size);
#elif TMR_GROUND179_ENABLED
    return snprintf(dst, size,
        "GND179,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "updates=%u,first=%lu,l=%u,r=%u,dl=%lu,dr=%lu\r\n",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        g179.updates, (unsigned long)g179.first_ms, g179.first[0], g179.first[1],
        (unsigned long)g179.axis[0].progress, (unsigned long)g179.axis[1].progress);
#else
    char prev[21], count[21], back_prev[21];
    i64_to_decimal(air48.end_prev, prev);
    i64_to_decimal(air48.end_count, count);
    i64_to_decimal(air48.back_prev, back_prev);
    return snprintf(dst, size,
        "AIR48,base=%lu,tag=%s,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "pub=%lu,dma=%lu,ndtr=%lu,sync=%lu,"
        "valid=%u,sample=%lu,prev=%s,count=%s,cps=%ld,back=%lu,bprev=%s,bcps=%ld\r\n",
        (unsigned long)dry44.id.base, dry44.id.tag, air48.end_phase,
        (unsigned long)air48.on, (unsigned long)air48.off,
        (unsigned long)air48.end_ms, air48.reason,
        (unsigned long)air48.end_adc.published, (unsigned long)air48.end_adc.completed,
        (unsigned long)air48.end_adc.remaining, (unsigned long)air48.syncs,
        (unsigned)air48.end_valid, (unsigned long)air48.end_sample,
        prev, count, (long)air48.end_cps, (unsigned long)air48.back_ms,
        back_prev, (long)air48.back_cps);
#endif
}

void air48_preempt(void)
{
    if (estop_enforce_latch()) {
        drive_abort("estop");
        return;
    }
    if (!dry44.active) {
        motor_output_applied_t out = motor_output_get_applied();
        if (out.left_signed_permille || out.right_signed_permille || !air48_pwm(0, 0)) {
            motor_output_stop_all();
            air48.idle_fault = true;
        }
        if (air48.idle_fault) {
            s_state = ROBOT_FAULT;
            s_reason = ROBOT_REASON_OUTPUT_ERROR;
        }
    }
}

static void link44_end(void)
{
    drive_abort(air48.phase == A48_DONE ? "done" : "cancel");
    pair41_clear();
}

static const char *air48_input_fault(uint32_t now)
{
    const bool active = dry44.active, armed = active && air48.phase >= A48_ARM;
    if (estop_enforce_latch()) return "estop";
    if (air48.idle_fault || s_state != (armed ? ROBOT_ARMED : ROBOT_DISARMED) ||
        s_encoder_arm_valid != armed || s_vx_mmps || s_w_mradps || s_distance_mm ||
        (armed && s_encoder_arm_seq != dry44.id.base + 1U)) return "arm";
    if (!link_synced || s_tx_fault || s_rx_desync_pending || s_rx_line_mode != UART_RX_COLLECT ||
        s_line_overflow || (active && (s_error_count != dry44.errors ||
        ring_buffer_dropped(&s_rx_rb) != dry44.drops))) return "uart";
#if TMR_TRACK183_ENABLED
    const char *expired = dv_deadline(now);
    if (expired) return expired;
#endif
    if (active && now - dry44.stamp >= LINK44_LEASE) return "lease";
    if (active && now - air48.poll > 20U) return "poll_gap";
    if (!air48_high) return "voltage";
    if (now - air48_ms >= 300U) return "adc_age";
    return NULL;
}

/* Never refresh a late lease. New blocks must follow the same 100 ms cadence
 * as the raw acquisition. Repeated polls of one block do not renew its age. */
static const char *drive_check_safety(uint32_t *clock, bool tx_only)
{
    uint32_t now = *clock;
    const bool active = dry44.active, armed = active && air48.phase >= A48_ARM;
    const char *input = air48_input_fault(now);
    if (input) return input;
    const uint32_t before = air48_seq;
    uint32_t usb;
    const char *fault = air48_capture(before, &usb);
    /* A nested K1 failure has already stopped PWM and cleared the session.
     * Never continue a request or replace the original reason after that. */
    if (active && !dry44.active) return air48.reason;
    now = HAL_GetTick();
    *clock = now;
    input = air48_input_fault(now);
    if (input) return input;
    const bool pending = fault && !strcmp(fault, "dma_pending");
    if (fault && !pending) return fault;
    if (air48.waiting_irq && air48_seq - air48.wait_seq != 1U) return "dma_pending";
    if (active && (before != air48_seq || air48.waiting_irq)) ++air48.syncs;
    air48.waiting_irq = false;
    /* One TX check at the expected edge, only before PWM. Requests, first
     * writes and running output all require an already validated block. */
    if (pending && (!tx_only || !active || air48.phase >= A48_RUN ||
                    dry44.pending || now - air48_ms != 100U)) return "dma_pending";
#if TMR_TRACK183_ENABLED
    if (pending && dv_feedback_pending()) return "dma_pending";
#endif
    if (active && usb != air48.usb) return "usb_loss";
    air48.usb = usb;
    const encoder_sample_t e = s_encoder_sample;
    if (!e.valid || now - e.sample_ms > 20U || e.sample_ms != air48.sample ||
        air48.left_ms != air48.right_ms || e.sample_ms - air48.left_ms >= 100U ||
        (active && e.sample_ms - air48.last_sample > 20U)) return "encoder";
    /* ARM does not retrospectively tag the old sample. Require a fresh one
     * before ZERO and allow at most one sampling interval plus jitter. */
    if (armed && (!e.arm_valid || e.arm_seq != s_encoder_arm_seq) &&
        !(air48.phase == A48_ARM && !e.arm_valid && now - air48.since < 20U))
        return "encoder_arm";
#if TMR_AXIS_CONTROL_ENABLED
    const bool run = active && air48.phase == A48_RUN;
    const int l = run ? g179.axis[0].applied : 0;
#if TMR_AIR182_ENABLED
    if (l) return "output";
#endif
#if TMR_TRACK183_ENABLED
    const int r = run ? g179.axis[1].applied : 0;
    if (!track_output_matches(l,r)) return "output";
#else
    const int r = run ? -g179.axis[1].applied : 0;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm((unsigned)l, (unsigned)-r)) return "output";
#endif
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
#if TMR_TRACK183_ENABLED
    if (dv.active && dv.changing) {
        if (s_left_cps >= G179_MAX_CPS || s_left_cps <= -G179_MAX_CPS ||
            s_right_cps >= G179_MAX_CPS || s_right_cps <= -G179_MAX_CPS) return "speed";
        if (pending) return "dma_pending";
        air48.last_sample = e.sample_ms;
        air48.poll = now;
        return NULL;
    }
#endif
    return drive_monitor_motion(e, now, pending);
#else
    const bool left = air48.plan.side == 1U;
    const unsigned pm = active && air48.phase == A48_RUN ? air48.plan.value : 0U;
    const int l = left ? (int)pm : 0, r = left ? 0 : (int)pm;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm(l, r)) return "output";
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    if (left ? e.right_count != dry44.right || s_right_cps :
               e.left_count != dry44.left || s_left_cps) return "idle_moved";
    int64_t count = left ? e.left_count : e.right_count;
    int32_t cps = left ? s_left_cps : s_right_cps;
    bool changed = count != air48.prev;
    if (e.sample_ms == air48.last_sample && (changed || cps != air48.cps)) return "sample";
    if (air48.phase < A48_RUN && (changed || cps)) return "not_still";
    if (cps >= MOTOR_BENCH_MAX_CPS) return "speed";
    if (air48.phase != A48_COAST || air48.offered) {
        if (cps < 0 || count < air48.prev) return "reverse";
    } else {
        /* Both PWM values were verified zero above. A single settling
         * excursion may delay REST, never start or prolong powered motion. */
        const uint32_t age = now - air48.off;
        if (count < air48.prev) {
            const uint32_t before = air48.last_sample - air48.off;
            const uint32_t after = e.sample_ms - air48.off;
            if (!before || before >= after || after > age ||
                age > (air48.back_ms ? 200U : 100U) ||
                (uint64_t)air48.prev - (uint64_t)count != 1U) return "reverse";
            if (!air48.back_ms) {
                air48.back_ms = after;
                air48.back_prev = air48.prev;
                air48.back_cps = cps;
            }
        }
        if (air48.back_ms && (count > air48.prev ||
            (uint64_t)air48.back_prev - (uint64_t)count > 4U)) return "reverse";
        /* The 100 ms speed can lag the 5 ms counter. Accept a negative
         * window only if those exact counts explain it, then keep
         * resetting still below until the published speed is zero. */
        if (air48.left_ms != air48.window) {
            const uint32_t dt = air48.left_ms - air48.window;
            if (e.sample_ms != air48.left_ms || dt < 100U || dt > 120U) return "window";
            if (count < air48.baseline || cps < 0) {
                const uint64_t n = (uint64_t)air48.baseline - (uint64_t)count;
                if (!air48.back_ms || !n || n > 4U || cps != -(int32_t)(n * 1000U / dt))
                    return "reverse";
            }
            air48.window = air48.left_ms;
            air48.baseline = count;
        } else if (cps != air48.cps) {
            return cps < 0 ? "reverse" : "window";
        }
    }
    if ((uint64_t)count - (uint64_t)(left ? dry44.left : dry44.right) >=
        motor_bench_limit(air48.plan)) return "distance";
    if (pending) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
        return NULL;  /* no refresh of poll, sample, lease or output */
    }
    if (air48.phase == A48_RUN) {
        if (air48.good >= 2U && !cps) return "stalled";
        if (now - air48.on >= 500U && air48.good < 2U) return "no_start";
        uint32_t tick = air48.left_ms;
        if (tick - air48.on <= now - air48.on && (!air48.window_seen || tick != air48.window)) {
            uint32_t dt = tick - air48.window;
            uint64_t n = (uint64_t)count - (uint64_t)air48.baseline;
            if (e.sample_ms != tick || (air48.window_seen &&
                (dt < 100U || dt > 120U || n * 1000U / dt != (unsigned)cps))) return "window";
            air48.good = n && cps ? air48.good + 1U : 0U;
            air48.window_seen = true;
            air48.window = tick;
            air48.baseline = count;
        }
    } else if (air48.phase >= A48_COAST) {
        if (changed || cps) {
            if (air48.offered) return "moved_after_rest";
            air48.still = now;
        }
        if (air48.still - air48.off >= 1600U) return "coast";
        if (!air48.confirmed && now - air48.still >= 400U) return "quiet_timeout";
    }
    air48.prev = count;
    air48.cps = cps;
    air48.last_sample = e.sample_ms;
    air48.poll = now;
    return NULL;
#endif
}

/* This is also called from the TX scheduler. It may stop, never start. */
static void link44_poll(uint32_t now)
{
#if TMR_TRACK183_ENABLED
    dv_observe_stop(now);
#endif
    if (!dry44.active) return;
    const char *why = drive_check_safety(&now, true);
    if (why) {
        drive_abort(why);
        return;
    }
#if !TMR_MANUAL_ENABLED
    if (air48.phase == A48_RUN && now - air48.on >= air48.plan.run * 1000U) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
    }
#endif
}

#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
/* KEEP may straddle the end of the 400 ms zero-output interval. Return
 * to the UART loop at PWM 0. Fit inside the ESP's 420 + 500 ms envelope.
 * Never renew the deadline or accept a partial line as a fresh KEEP. */
static bool pivot_start_ready(uint32_t now)
{
#if TMR_TRACK183_ENABLED
    if (dv.active) {
        if (now - air48.since >= 500U) { drive_abort("start_late"); return false; }
        return !dv_deadline(now) && !s_line_len && !ring_buffer_available(&s_rx_rb) &&
               !dry44.pending && !dv_feedback_pending();
    }
#endif
    if (dry44.index <= 4U || now - dry44.stamp >= 220U) {
        drive_abort(dry44.index <= 4U ? "start_missing" : "start_stale");
        return false;
    }
#if TMR_MANUAL_ENABLED
    unsigned *rx_index = &g179.start_rx_index;
#else
    unsigned *rx_index = &g180.start_rx_index;
#endif
    if (s_line_len || ring_buffer_available(&s_rx_rb))
        *rx_index = dry44.index;
    /* After observing incoming bytes, require a validated next request.
     * Cancellation or a malformed request terminates the active session. */
    const bool receiving = dry44.index <= *rx_index;
    if (now - air48.since >= 420U) {
        drive_abort(receiving ? "start_rx" :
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
#if TMR_TRACK183_ENABLED
    if (dv.active && dv.changing) {
        const char *fault = drive_check_safety(&now, false);
        if (fault) drive_abort(fault);
        else if (!s_line_len && !ring_buffer_available(&s_rx_rb)) dv_ready(now);
        return;
    }
#endif
#if TMR_AXIS_CONTROL_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = drive_check_safety(&now, false);
        if (why) { drive_abort(why); return; }
        if (!g179.pending || air48.phase != A48_RUN) return;
#if TMR_MANUAL_ENABLED
        if (dry44.pending) return;
#else
        if (now - air48.on >= G179_SECONDS * 1000U) { link44_poll(now); return; }
#endif
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
#if TMR_TRACK183_ENABLED
        /* Only DV1 RUN can consume a window independently of feedback TX.
         * A boost cap or single-axis cut has no new PI sequence to claim. */
        uint32_t selected_seq = 0;
        if (dv.active && dv.pi_interval_ms) {
            why = drive_compute_pi_output(&selected_seq);
            if (why) { drive_abort(why); return; }
            if (!selected_seq) return;
        }
#endif
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_TRACK183_ENABLED
        if (dv_deadline(at) || at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            at - g179.pending_ms >= 20U || !track_duty_allowed(l,r)) {
            drive_abort("track_write");
            return;
        }
        if (selected_seq && l == g179.axis[0].applied && r == g179.axis[1].applied) {
            g179.pending = false;
            dv_applied(selected_seq);
            return;
        }
#elif TMR_MANUAL_ENABLED
        const int change = r - g179.axis[1].applied;
        if (at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            l != manual_left_pm(r) || r < G181_MIN * 10 || r > G181_MAX * 10 ||
            (change != 10 && change != -10)) {
            drive_abort("manual_write");
            return;
        }
#elif TMR_GROUND180_ENABLED
        /* Keep polling the guards until a new KEEP arrives. No lease renewal here. */
        if (dry44.index == g180.keep) return;
        if (!g180_can_write(at, l, r)) {
            drive_abort("ramp_deadline");
            return;
        }
#else
        if (at - g179.pending_ms > 5U || at - air48.on >= G179_SECONDS * 1000U ||
            (!g179.updates && at - air48.on >= GROUND_BOOST_MS) ||
            l <= 0 || r <= 0 || l > G179_CAP || r > G179_CAP) {
            drive_abort("pi_deadline");
            return;
        }
#endif
#if TMR_GROUND180_ENABLED
        /* Preserve the two DIR levels established for the pivot. Signed
         * right zero would select forward and interrupt both channels. */
        HAL_StatusTypeDef status = motor_output_set_raw((uint16_t)l, GPIO_PIN_RESET,
                                                        (uint16_t)r, GPIO_PIN_RESET);
#elif TMR_TRACK183_ENABLED
        HAL_StatusTypeDef status = track_apply_duty(l,r);
#else
        HAL_StatusTypeDef status = motor_output_set_signed(l, -r);
#endif
        if (status != HAL_OK || ring_buffer_available(&s_rx_rb)) {
            drive_abort("write");
            return;
        }
        g179.axis[0].applied = l;
        g179.axis[1].applied = r;
#if TMR_GROUND180_ENABLED
        uint32_t wait = at - g179.pending_ms;
        if (wait > g180.max_wait_ms) g180.max_wait_ms = wait;
        g180_begin(at);
#elif TMR_GROUND179_ENABLED
        if (g179.updates == 0U) {
            g179.first_ms = at - air48.on;
            g179.first[0] = (unsigned)l;
            g179.first[1] = (unsigned)r;
        }
#endif
        ++g179.updates;
        g179.pending = false;
#if TMR_TRACK183_ENABLED
        dv_applied(selected_seq);
#endif
        link44_poll(HAL_GetTick());
        return;
    }
#endif
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
    if (!pivot_start_ready(now)) return;
#else
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        drive_abort("first_keep");
        return;
    }
#endif
    const char *why = drive_check_safety(&now, false);
    if (why) { drive_abort(why); return; }
#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
    now = HAL_GetTick();
    if (!pivot_start_ready(now)) return;
#else
    if (now - dry44.stamp >= 220U || ring_buffer_available(&s_rx_rb)) {
        drive_abort("first_keep");
        return;
    }
#endif
#if TMR_AXIS_CONTROL_ENABLED
    g179.window = air48.left_ms;
#if TMR_TRACK183_ENABLED
    const int l = track_initial_duty_permille(0), r = track_initial_duty_permille(1);
    if (!track_duty_allowed(l,r)) { drive_abort("track_start"); return; }
#else
    const int l = TMR_AIR182_ENABLED ? 0 : G179_START, r = -G179_START;
#endif
    g179.axis[0].applied = l;
    g179.axis[1].applied = TMR_TRACK183_ENABLED ? r : -r;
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
#if TMR_TRACK183_ENABLED
    const HAL_StatusTypeDef started=track_apply_duty(l,r);
#else
    const HAL_StatusTypeDef started=motor_output_set_signed(l,r);
#endif
    if (started != HAL_OK || ring_buffer_available(&s_rx_rb)) {
        drive_abort("write");
        return;
    }
#if TMR_TRACK183_ENABLED
    if (dv.active) {
        if (!dv.started) { dv.first_on = now; dv.started = true; }
        dv_applied(dv.mailbox.update.target_seq);
    }
#endif
    link44_poll(HAL_GetTick());
}

/* Report only a well-formed first selection addressed to this STM boot.
 * The request is echoed byte for byte so another offer cannot claim it. */
static void air67_decline(const char *line, size_t len, uint32_t rx,
                          uint32_t checked, const char *why)
{
    if (s_tx_fault || s_tx_count || len != 85U || memcmp(line, "SEL," TMR_EXCHANGE ",", 8)) return;
    link44_id_t id = {.stm = pair41.msg.stm};
    uint32_t stamp;
    if (!link44_hex(line + 8, &id.esp) || !link44_hex(line + 26, &id.session) ||
        !link44_hex(line + 35, &id.base) || !link44_hex(line + 44, &id.offer) ||
        !link44_hex(line + 77, &stamp)) return;
    memcpy(id.tag, line + 53, 14);
    if (!link44_match(line, len, &id, 0U, stamp, false)) return;
    uart_sendf("N67,%.85s,%08lX,%08lX,%s\n", line,
               (unsigned long)(rx - stamp), (unsigned long)(checked - stamp), why);
}

static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    const uint32_t rx = now;
    const bool initial = !dry44.active;
    const char *why = drive_check_safety(&now, false);
    if (why) {
        if (initial) air67_decline(line, len, rx, now, why);
        drive_abort(why);
        return;
    }
    if (initial) {
        link44_id_t id = {.esp=m->esp, .stm=m->stm, .offer=m->round};
        if (dry44.pending) why = "pending";
#if TMR_TRACK183_ENABLED
        else if (dv_feedback_pending()) why = "pending";
        else if (dry44.bound_esp && (dry44.bound_esp!=m->esp ||
                 s_last_seq!=dry44.last_seq || air48.log_pending)) why="bound";
#else
        else if (dry44.bound_esp) why = "bound";
#endif
        else if (len != 85U || memcmp(line, "SEL," TMR_EXCHANGE ",", 8)) goto reject;
        else if (pair41.pending) why = "pair_pending";
        else if (!m->esp || !m->round) why = "no_pair";
        else if (now - m->ms >= SENSOR41_WAIT) why = "expired";
        else if (!link44_hex(line + 26, &id.session) ||
                 !link44_hex(line + 35, &id.base)) goto reject;
#if TMR_TRACK183_ENABLED
        else if (id.session<=dry44.last_session || id.offer<=dry44.last_offer) why="order";
#endif
        else if (id.base <= s_last_seq) why = "sequence";
        else {
            memcpy(id.tag, line + 53, 14);
#if TMR_AXIS_CONTROL_ENABLED
            if (!link44_tag(id.tag)) goto reject;
#if !TMR_MANUAL_ENABLED
            air48.plan = (motor_bench_t){.run=G179_SECONDS};
#endif
#else
            if (!link44_tag(id.tag) || !motor_bench_decode(id.tag, &air48.plan)) goto reject;
#endif
        }
        if (why) {
            air67_decline(line, len, rx, now, why);
            goto reject;
        }
#if TMR_TRACK183_ENABLED
        dry44.index=0;
#endif
        dry44.id = id;
        dry44.stamp = m->ms;
    } else if (dry44.pending || air48.phase == A48_DONE) goto reject;
    unsigned index = dry44.index;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE) goto reject;
    const char *action = NULL;
#if TMR_MANUAL_ENABLED
    if (index >= 4U) {
#if TMR_TRACK183_ENABLED
        if (!trk_keep(line,len,index)) goto reject;
        action=trk.plan.text;
#else
        if (!g181_keep(line, len, index)) goto reject;
        action = g179.reply;
#endif
    } else if (!link44_match(line, len, &dry44.id, index, dry44.stamp, false)) goto reject;
#else
    const bool confirm = air48.offered && !air48.confirmed;
    if (!air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false))
        goto reject;
#endif
    if (!index) {
#if TMR_TRACK183_ENABLED
        memset(&trk,0,sizeof trk);
        air48.on=air48.off=0;
        dry44.last_session=dry44.id.session;
        dry44.last_offer=dry44.id.offer;
        dry44.last_seq=dry44.id.base+LINK44_SPAN-1U;
#endif
        dry44.bound_esp = dry44.id.esp;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
#if TMR_AXIS_CONTROL_ENABLED
        memset(&g179, 0, sizeof g179);
#if TMR_GROUND180_ENABLED
        memset(&g180, 0, sizeof g180);
#endif
#endif
        air48.prev = air48.plan.side == 1U ? dry44.left : dry44.right;
        air48.last_sample = s_encoder_sample.sample_ms;
        air48.back_ms = 0U;
        air48.back_prev = 0;
        air48.back_cps = 0;
        air48.phase = A48_SEL;
        air48.poll = now;
        dry44.active = true;
    } else if (index == 1U) {
        motor_output_stop_all();
        s_cmd_timeout_ms = LINK44_LEASE;
        s_state = ROBOT_ARMED;
        s_reason = ROBOT_REASON_NONE;
        s_encoder_arm_valid = true;
        s_encoder_arm_seq = dry44.id.base + 1U;
        air48.phase = A48_ARM;
        air48.since = now;
    } else if (index == 2U) {
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) goto reject;
#if TMR_TRACK183_ENABLED
        if (track_apply_duty(0,0)!=HAL_OK || !air48_pwm(0,0)) goto reject;
#elif TMR_AXIS_CONTROL_ENABLED
        /* Left forward and right reverse both use RESET. Settle at zero. */
        motor_output_stop_all();
        if (!air48_pwm(0, 0)) goto reject;
#else
        if (motor_output_set_signed(0, 0) != HAL_OK) goto reject;
#endif
        air48.phase = A48_ZERO;
    } else if (index == 3U) {
        air48.phase = A48_REST;
        air48.since = now;
#if TMR_GROUND180_ENABLED
    } else if (air48.phase == A48_RUN) {
        action = g180_levels('P');
#endif
#if !TMR_MANUAL_ENABLED
    } else if (air48.phase == A48_COAST) {
        if (confirm) air48.confirmed = true;
        if (!air48.offered && now - air48.still >= 200U) {
            air48.offered = true;
#if TMR_GROUND180_ENABLED
            g180_action(g180.offer, 'R', g180.hit[0], g180.hit[1]);
            action = g180.offer;
#else
            action = "REST";
#endif
#if TMR_GROUND180_ENABLED
        } else if (!air48.offered) {
            action = g180_levels('Z');
#endif
        } else if (air48.confirmed && now - air48.still >= 400U) {
            air48.phase = A48_DONE;
            action = "DONE";
        }
#endif
    }
    s_last_seq = dry44.id.base + index;
    if (index) {
        s_last_cmd_ms = s_last_accepted_cmd_ms = now;
        s_has_accepted_cmd = true;
    }
    int n = link44_format(action, dry44.reply, sizeof dry44.reply, &dry44.id, index, now, true);
    if (n <= 0) goto reject;
    ++dry44.index;
    dry44.stamp = now;
    dry44.pending = (uint16_t)n;
    return;
reject:
    drive_abort("request");
    pair41_clear();
}
