/* Included by uart_mvp_protocol.c inside the exclusive duty bench build.
 * The host never advances a leg. Every hold and rest uses the same ARM,
 * live lease, physical feedback and clock. No restart after cancellation. */
static struct {
    uint32_t phase, still, poll, window, rx_since;
    int64_t origin[2], baseline[2];
    unsigned good[2];
    bool window_valid, rx_wait;
    duty_input_t prev;
    speed_control_t pi, pending_pi;
    int pending_pm[2];
} mb;

static bool motor_bench_begin(const duty_msg_t *m, const duty_input_t *in, uint32_t now)
{
    const int first = motor_bench_level(air_plan, 1);
    const int mag = first < 0 ? -first : first;
    if ((unsigned)m->plan.target != air_plan.side || m->plan.mode != DUTY_DOWN ||
        m->plan.low != mag || m->plan.high != mag || m->plan.step != 1 ||
        m->plan.direction != (first < 0 ? -1 : 1) ||
        !in->valid || now-in->sample_ms > 20U || in->cps[0] || in->cps[1] ||
        in->applied[0] || in->applied[1]) return false;
    memset(&mb, 0, sizeof mb);
    mb.phase = mb.still = mb.poll = now;
    mb.prev = *in;
    preview.trial.phase = DUTY_REST;
    preview_first_permille = (int16_t)first;
    return true;
}

static duty_reason_t motor_bench_guard(const duty_input_t *in, uint32_t now, unsigned *sides)
{
    if (!in->permitted || in->arm_seq != preview.arm) return DUTY_PERMISSION;
    if (now - mb.poll > 20U) return DUTY_POLL_GAP;
    if (!in->valid || now-in->sample_ms > 20U || in->sample_ms-mb.prev.sample_ms > 20U ||
        encoder_snapshot_ms != in->sample_ms || encoder_clocks.tim3_ms != encoder_clocks.tim5_ms ||
        in->sample_ms-encoder_clocks.tim3_ms >= 100U) return DUTY_SAMPLE;
    const int dir = motor_bench_level(air_plan, bench_index) < 0 ? -1 : 1;
    const bool run = preview.trial.phase == DUTY_RUN;
    uint64_t delta[2] = {0};
    for (unsigned i=0; i<2; ++i) {
        const int64_t n = in->count[i], prev = mb.prev.count[i];
        const int32_t cps = in->cps[i];
        if (in->applied[i] != air_pwm[i]) return DUTY_OUTPUT;
        if (in->sample_ms == mb.prev.sample_ms && (n != prev || cps != mb.prev.cps[i]))
            return DUTY_SAMPLE;
        *sides = 1U << i;
        if (!motor_bench_side(air_plan, i)) {
            if (n != prev || cps) return DUTY_IDLE_MOVED;
            continue;
        }
        if (cps >= MOTOR_BENCH_MAX_CPS || cps <= -MOTOR_BENCH_MAX_CPS) return DUTY_GROUND_SPEED;
        if (!run) continue;
        if (dir > 0 ? (n < prev || cps < 0) : (n > prev || cps > 0)) return DUTY_REVERSE;
        delta[i] = dir > 0 ? (uint64_t)n - (uint64_t)mb.origin[i] :
                             (uint64_t)mb.origin[i] - (uint64_t)n;
        if (delta[i] >= motor_bench_limit(air_plan)) return DUTY_GROUND_DISTANCE;
        if (mb.good[i] >= 2 && !cps) return DUTY_STOPPED;
        if (now - mb.phase >= 500U && mb.good[i] < 2) return DUTY_NO_START;
    }
    *sides = 0;
    if (run && !air_plan.side) {
        const unsigned lead = delta[0] > delta[1] ? 0U : 1U;
        if (delta[lead]-delta[1U-lead] >= MOTOR_BENCH_SKEW) {
            *sides = 1U << lead;
            return DUTY_GROUND_SKEW;
        }
    }
    return DUTY_OK;
}

/* Do not start or adjust into an incomplete stop. A partial KEEP can
 * defer a write, but never renew the lease or advance the integrator. */
static bool motor_bench_write(const duty_input_t *in, int l, int r, uint32_t now)
{
    const unsigned cap = air_plan.pi ? MOTOR_BENCH_PI_CAP : air_plan.value;
    const int dir = motor_bench_level(air_plan, bench_index | 1U) < 0 ? -1 : 1;
    const int pm[2] = {l, r};
    for (unsigned i=0; i<2; ++i) {
        if (motor_bench_side(air_plan, i) ?
            (pm[i]*dir <= 0 || pm[i]*dir > (int)cap) : pm[i] != 0) {
            bench_fault(DUTY_OUTPUT, 0, now);
            return false;
        }
    }
    unsigned queued = ring_buffer_available(&s_rx_rb);
    if (s_line_len || queued) {
        if (!mb.rx_wait) mb.rx_since = now;
        mb.rx_wait = true;
        if (check_keep_prefix(queued) || now-mb.rx_since >= 5U)
            bench_fault(DUTY_RX_UPDATE, 0, now);
        return false;
    }
    uint32_t at = HAL_GetTick();
    if (mb.rx_wait && at-mb.rx_since > 5U) {
        bench_fault(DUTY_RX_UPDATE, 0, at);
        return false;
    }
    if (!preview_live(at) || at-in->sample_ms > 20U ||
        (preview.trial.phase == DUTY_RUN && at-mb.phase >= air_plan.run*1000U) ||
        motor_output_set_signed((int16_t)l,(int16_t)r) != HAL_OK) {
        bench_fault(DUTY_OUTPUT, 0, at);
        return false;
    }
    mb.rx_wait = false;
    air_pwm[0] = (int16_t)l;
    air_pwm[1] = (int16_t)r;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}

static void motor_bench_point(uint32_t now)
{
    ++bench_index;
    mb.phase = mb.still = now;
    mb.window_valid = mb.rx_wait = false;
    mb.pi = (speed_control_t){.mode=SPEED_MODE_PI};
    quiet_sent = quiet_echoed = false;
    preview.trial.phase = bench_index & 1U ? DUTY_RUN : DUTY_REST;
    send_trial_reply("DUTY_POINT,arm=%lu,i=%u,value=%d,t_ms=%lu\n",
        (unsigned long)preview.arm, bench_index, motor_bench_level(air_plan,bench_index),
        (unsigned long)now);
}

static void motor_bench_rest(const duty_input_t *in, uint32_t now)
{
    uint32_t age = now-mb.phase;
    if (in->cps[0] || in->cps[1] || in->count[0] != mb.prev.count[0] ||
        in->count[1] != mb.prev.count[1]) {
        if (!bench_index || quiet_sent) {
            bench_fault(DUTY_NOT_STILL, 0, now);
            return;
        }
        mb.still = now;
    }
    if (bench_index) {
        if (mb.still-mb.phase >= 1600U || (!quiet_echoed && now-mb.still >= 400U)) {
            bench_fault(DUTY_NOT_STILL, 0, now);
            return;
        }
        if (!quiet_sent && now-mb.still >= 200U && now-in->sample_ms <= 5U) {
            quiet_sent = true;
            quiet_since = mb.still;
            send_trial_reply("DUTY_QUIET,arm=%lu,i=%u,since=%lu,t_ms=%lu\n",
                (unsigned long)preview.arm,bench_index,(unsigned long)quiet_since,(unsigned long)now);
        }
        if (!quiet_echoed || age < air_plan.rest*1000U) return;
    }
    if (now-mb.still < 400U) return;
    if (bench_index == motor_bench_points(air_plan)) {
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        preview_close();
        send_trial_reply("DUTY_RESULT,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu\n",
            (unsigned long)preview.arm,(unsigned long)preview.seq,(int)preview_first_permille,
            (unsigned long)now);
        return;
    }
    if (preview.seq <= preview.arm+2U || now-s_last_cmd_ms >= 220U) {
        bench_fault(DUTY_PERMISSION, 0, now);
        return;
    }
    int v = motor_bench_level(air_plan,bench_index+1U);
    if (!motor_bench_write(in, air_plan.side==2 ? 0 : v, air_plan.side==1 ? 0 : v, now)) return;
    for (unsigned i=0; i<2; ++i) {
        mb.origin[i] = mb.baseline[i] = in->count[i];
        mb.good[i] = 0;
    }
    motor_bench_point(now);
}

static void motor_bench_drive(const duty_input_t *in, uint32_t now)
{
    uint32_t age = now-mb.phase;
    if (age >= air_plan.run*1000U) {
        motor_output_stop_all();
        air_pwm[0] = air_pwm[1] = 0;
        motor_bench_point(now);
        return;
    }
    uint32_t tick = encoder_clocks.tim3_ms;
    if (mb.rx_wait) {
        if (tick != mb.window || in->cps[0] != mb.prev.cps[0] || in->cps[1] != mb.prev.cps[1]) {
            bench_fault(DUTY_SAMPLE,0,now);
            return;
        }
        if (motor_bench_write(in,mb.pending_pm[0],mb.pending_pm[1],now))
            mb.pi = mb.pending_pi;
        return;
    }
    if (tick-mb.phase > age || (mb.window_valid && tick == mb.window)) return;
    const int dir = motor_bench_level(air_plan,bench_index) < 0 ? -1 : 1;
    const uint32_t dt = tick-mb.window;
    if (mb.window_valid && (dt < 100U || dt > 120U)) {
        bench_fault(DUTY_SAMPLE,0,now);
        return;
    }
    /* A clock edge must be paired with its exact encoder counts. */
    if (tick != in->sample_ms) {
        bench_fault(DUTY_SAMPLE,0,now);
        return;
    }
    unsigned good[2] = {mb.good[0],mb.good[1]};
    bool rolling = true;
    for (unsigned i=0; i<2; ++i) {
        if (!motor_bench_side(air_plan,i)) continue;
        uint64_t n = dir > 0 ? (uint64_t)in->count[i]-(uint64_t)mb.baseline[i] :
                              (uint64_t)mb.baseline[i]-(uint64_t)in->count[i];
        if (mb.window_valid && n * 1000U / dt != (unsigned)(dir*in->cps[i])) {
            bench_fault(DUTY_SAMPLE,0,now);
            return;
        }
        good[i] = n && in->cps[i] ? good[i]+1U : 0;
        if (good[i] < 2) rolling = false;
    }
    if (air_plan.pi && mb.window_valid && rolling && tick-mb.phase >= GROUND_FIRST_MS) {
        speed_control_t next = mb.pi;
        speed_result_t r = motor_bench_pi(&next,air_plan.side,(int)air_plan.value,
                                           dir*in->cps[0],dir*in->cps[1],dt);
        if (r.status != SPEED_LOOP_COMPUTED) {
            bench_fault(DUTY_OUTPUT,0,now);
            return;
        }
        mb.pending_pm[0] = dir*r.pm[0];
        mb.pending_pm[1] = dir*r.pm[1];
        mb.pending_pi = next;
        if (motor_bench_write(in,mb.pending_pm[0],mb.pending_pm[1],now))
            mb.pi = next;
        else if (preview.phase != PREVIEW_WAIT_KEEP) return;
    }
    mb.window_valid = true;
    mb.window = tick;
    for (unsigned i=0; i<2; ++i) {
        mb.good[i] = good[i];
        mb.baseline[i] = in->count[i];
    }
}

static void motor_bench_poll(uint32_t now)
{
    duty_input_t in = preview_input(now);
    unsigned sides = 0;
    duty_reason_t why = motor_bench_guard(&in, now, &sides);
    if (why != DUTY_OK) {
        bench_fault(why, sides, now);
        return;
    }
    mb.poll = now;
    if (preview.trial.phase == DUTY_RUN) motor_bench_drive(&in, now);
    else if (mb.rx_wait || in.sample_ms != mb.prev.sample_ms) motor_bench_rest(&in, now);
    mb.prev = in;
}
