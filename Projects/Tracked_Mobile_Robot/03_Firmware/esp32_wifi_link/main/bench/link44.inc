/* ESP UART task only. The owner and published fields share s_stm_lock.
 * Do not use begin_bench_trial or its non-stop writer in this mode. */
_Static_assert(LINK44_SIZE <= WIFI_CONTROL_UART_FRAME_SIZE, "DS1 buffer");
static struct {
    link44_id_t id;
    uint32_t selection;
    int64_t left, right;
#if TMR_DRIVE_LINK_ENABLED
    bool coasting;
#if TMR_AXIS_CONTROL_ENABLED
#if TMR_GROUND180_ENABLED
    unsigned level[2], tel_level[2], tel_cut; /* 0 neither, 1 left, 2 right */
    bool ramp_ended;
    uint32_t split_tick, zero_tick;
#elif TMR_TRACK183_ENABLED
    track_control_plan_t sent, echoed;
    uint32_t echo_seq, echo_tick;
    int previous[2];
#elif TMR_MANUAL_ENABLED
    char sent[5];
    int previous_pm, requested_pm;
#else
    bool regulating;
    uint32_t seen_l, seen_r;
#endif
#else
    int64_t peak;
#endif
#endif
    uint64_t checked;
} link44;

#if TMR_DRIVE_LINK_ENABLED
#if TMR_GROUND180_ENABLED
/* TEL can skip a 50 ms pulse. Every increase requires a fresh KEEP,
 * whose ECHO carries the previous pair. Check that sequence independently. */
static bool g180_pwm_allowed(unsigned pm, unsigned previous, unsigned echoed, uint32_t dt)
{
    if (pm < G179_START || pm > G180_CAP || (pm - G179_START) % G180_STEP) return false;
    unsigned level = (pm - G179_START) / G180_STEP + 1U;
    return level >= previous && level <= echoed + 1U &&
           dt >= 400U + (level - 1U) * G180_LEVEL_MS;
}

/* A TEL can precede ECHO. A track can roll back after its hit, so net
 * travel cannot prove the hit. The next P/Z must confirm the cut level. */
static bool g180_pair_allowed(const stm_telemetry_t *t, uint32_t dt)
{
    if (t->left_pwm < 0 || t->right_pwm > 0 || t->right_pwm < -G180_CAP) return false;
    const unsigned pm[2] = {(unsigned)t->left_pwm, (unsigned)-t->right_pwm};
    for (unsigned i = 0; i < 2; ++i) {
        if (pm[i] && !g180_pwm_allowed(pm[i], link44.tel_level[i], link44.level[i], dt))
            return false;
    }
    if (pm[0] && pm[1]) {
        if (pm[0] != pm[1] || link44.tel_cut) return false;
        if (link44.level[0] == link44.level[1]) return true;
        /* STM sends ECHO before a queued TEL. Only an earlier sample at
         * or below the last common duty can predate this transition. */
        const unsigned level = (pm[0] - G179_START) / G180_STEP + 1U;
        return dt <= link44.split_tick - dp.start_tick &&
            level <= link44.level[0] && level <= link44.level[1];
    }
    const unsigned cut = pm[0] ? 1U : 0U;
    const unsigned active = 1U - cut;
    if (!pm[active] || !link44.level[cut] ||
        (link44.tel_cut && link44.tel_cut != cut + 1U) ||
        link44.level[cut] > link44.level[active]) return false;
    const unsigned level = (pm[active] - G179_START) / G180_STEP + 1U;
    return level > link44.level[cut];
}

static bool g180_reply_locked(const char *line, size_t len, uint32_t tick, char action[5])
{
    const size_t pos = sizeof("ECHO," TMR_EXCHANGE ",") - 1U + 5U * 9U + sizeof(TMR_AXIS_TAG);
    if (len < pos + 4U) return false;
    const char kind = line[pos];
    if (kind != 'P' && kind != 'Z' && kind != 'R') return false;
    unsigned l = (unsigned)(line[pos + 1U] - '0'), r = (unsigned)(line[pos + 2U] - '0');
    if (l > G180_LEVELS || r > G180_LEVELS) return false;
    g180_action(action, kind, l, r);
    if (!air48_match(action, line, len, &link44.id, preview_owner.echoes, tick, true))
        return false;

    const uint32_t dt = tick - dp.start_tick;
    if (kind == 'R') {
        unsigned steps = !l || !r ? G180_LEVELS : (l > r ? l : r);
        return link44.ramp_ended && dp.air_motion && link44.coasting &&
            telemetry_is_stopped(&s_stm_telemetry) &&
            (l ? l : G180_LEVELS) == link44.level[0] &&
            (r ? r : G180_LEVELS) == link44.level[1] &&
            dt >= 600U + steps * G180_LEVEL_MS;
    }
    const unsigned prior = link44.level[0] > link44.level[1] ? link44.level[0] : link44.level[1];
    if ((link44.tel_cut == 1U && (l >= r || l != link44.level[0])) ||
        (link44.tel_cut == 2U && (r >= l || r != link44.level[1]))) return false;
    unsigned pair[2] = {l, r};
    for (unsigned i = 0; i < 2; ++i) {
        if (!pair[i] || pair[i] < link44.level[i] || pair[i] > link44.level[i] + 1U ||
            pair[i] < link44.tel_level[i] ||
            ((link44.ramp_ended || link44.level[i] < prior) && pair[i] != link44.level[i]))
            return false;
    }
    const unsigned last = l > r ? l : r;
    if (kind == 'P')
        return !link44.ramp_ended && !link44.coasting &&
            dt >= 400U + (last - 1U) * G180_LEVEL_MS && dt < 420U + G180_LIMIT_MS;
    return dt >= 400U + last * G180_LEVEL_MS;
}
#endif

/* Observe only a powered-to-zero transition in the selected run.
 * The STM32 checks each individual count. The ESP32 sees 100 ms TEL. */
static bool air48_telemetry_locked(const stm_telemetry_t *t)
{
#if TMR_AXIS_CONTROL_ENABLED
    const bool pwm = t->left_pwm || t->right_pwm;
    const bool still = !pwm && !t->left_cps && !t->right_cps &&
        t->left_count == link44.left && t->right_count == link44.right;
    if (!strcmp(t->state, "DISARMED"))
        return !dp.witnessed && (dp.phase <= DP_ARM ||
            dp.arm_tick - t->t_ms < WIFI_CONTROL_TEL_MS) && still;
    if (!t->encoder_arm_valid) return !dp.witnessed && dp.phase <= DP_KEEP1 && still;
    if (t->encoder_arm_seq != dp.base + 1U || t->last_seq < dp.base + 1U ||
        t->last_seq > dp.base + preview_owner.echoes) return false;
    const uint32_t dt = t->t_ms - dp.start_tick;
#if TMR_TRACK183_ENABLED
    if (!pwm) return !dp.air_motion && still;
    if (dp.phase!=DP_KEEP1 || dt<400U || dt>INT32_MAX) return false;
    const track_control_plan_t *p=&link44.sent;
    const int out[2]={t->left_pwm,t->right_pwm};
    const int cps[2]={t->left_cps,t->right_cps};
    const int64_t count[2]={t->left_count,t->right_count};
    const int64_t origin[2]={link44.left,link44.right};
    bool launch=p->boost_ms && dt<420U+p->boost_ms+20U;
    bool previous=true, goal=true;
    for (unsigned i=0;i<2;++i) {
        int32_t displacement;
        if (!g180_position(origin[i],count[i],&displacement) ||
            cps[i]>=G179_MAX_CPS || cps[i]<=-G179_MAX_CPS ||
            (p->text[1]=='A' && !p->sign[i] && (displacement || cps[i]))) return false;
        if (out[i] && out[i]*p->sign[i]<=0) return false;
        const int magnitude=out[i]*p->sign[i];
        launch &= magnitude==(int)p->launch[i];
        previous &= out[i]==link44.previous[i] && magnitude<=(int)p->cap[i] &&
                    (!link44.echo_seq || t->last_seq<link44.echo_seq || t->t_ms-link44.echo_tick<20U ||
                     strcmp(link44.echoed.text,p->text));
        goal &= p->mode=='U' ? magnitude==(int)p->goal[i] :
                (!p->sign[i] || (magnitude>0 && magnitude<=(int)p->cap[i]));
    }
    return launch || goal || (p->mode=='U' && previous);
#elif TMR_MANUAL_ENABLED
    /* The first powered TEL must follow START. Later 0 CPS is a measurement.
     * Only the previous or most recently requested duty can be in flight. */
    if (!pwm) return !dp.air_motion && still;
    int32_t l, r;
    if (!g180_position(link44.left, t->left_count, &l) ||
        !g180_position(t->right_count, link44.right, &r) ||
        t->left_cps >= G179_MAX_CPS || t->left_cps <= -G179_MAX_CPS ||
        t->right_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    if (TMR_AIR182_ENABLED && (l || t->left_cps)) return false;
    if (t->right_pwm >= 0 || t->right_pwm < -G181_MAX * 10) return false;
    const int pm = -t->right_pwm;
    return dp.phase == DP_KEEP1 && dt >= 400U && dt <= INT32_MAX &&
        pm >= G181_MIN * 10 && pm <= G181_MAX * 10 && pm % 10 == 0 &&
        t->left_pwm == manual_left_pm(pm) && (pm == link44.previous_pm || pm == link44.requested_pm);
#elif TMR_GROUND180_ENABLED
    /* A short first pulse may start and end between two TEL reports. */
    if (!pwm && !dp.air_motion && (!link44.level[0] ||
        dt < 400U + G180_LEVEL_MS)) return still;
    int32_t l, r;
    if (!g180_position(link44.left, t->left_count, &l) ||
        !g180_position(t->right_count, link44.right, &r) ||
        l >= r + G179_SKEW || r >= l + G179_SKEW ||
        t->left_cps >= G179_MAX_CPS || t->left_cps <= -G179_MAX_CPS ||
        t->right_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    if (pwm) {
        return dp.phase == DP_KEEP1 && !dp.quiet && !link44.coasting &&
            (!link44.ramp_ended || dt <= link44.zero_tick - dp.start_tick) &&
            dt < 400U + 20U + G180_LIMIT_MS && g180_pair_allowed(t, dt);
    }
    return dt >= 400U + G180_LEVEL_MS && dt < 3500U &&
        (!dp.quiet || (!t->left_cps && !t->right_cps));
#else
    if (!pwm && !dp.air_motion) return still;
    if (t->left_count < link44.left || t->right_count > link44.right) return false;
    const uint64_t l = (uint64_t)t->left_count - (uint64_t)link44.left;
    const uint64_t r = (uint64_t)link44.right - (uint64_t)t->right_count;
    if (l >= G179_DISTANCE || r >= G179_DISTANCE || l >= r + G179_SKEW ||
        r >= l + G179_SKEW || t->left_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    if (pwm) {
        if (dp.phase != DP_KEEP1 || dp.quiet || link44.coasting || dt < 400U ||
            dt >= 5400U || t->left_cps < 0 || t->right_cps > 0 ||
            l < link44.seen_l || r < link44.seen_r) return false;
        if (t->left_pwm == G179_START && t->right_pwm == -G179_START)
            return !link44.regulating && dt < 920U;
        return dp.air_motion && dt >= 700U && t->left_pwm > 0 && t->left_pwm <= G179_CAP &&
            t->right_pwm < 0 && t->right_pwm >= -G179_CAP &&
            t->left_cps > 0 && t->right_cps < 0 && l && r;
    }
    if (!link44.regulating || dt < 5400U || dt >= 8000U ||
        l + 4U < link44.seen_l || r + 4U < link44.seen_r) return false;
    if (dp.quiet && (t->left_cps || t->right_cps)) return false;
    return (t->left_cps >= 0 && t->right_cps <= 0) ||
           (dt < 5900U && t->left_cps >= -40 && t->right_cps <= 40);
#endif
#else
    const bool left = link44.id.tag[3] == 'L';
    int pwm = left ? t->left_pwm : t->right_pwm;
    int cps = left ? t->left_cps : t->right_cps;
    if (left ? t->right_pwm || t->right_cps || t->right_count != link44.right :
               t->left_pwm || t->left_cps || t->left_count != link44.left) return false;
    if ((pwm && (pwm != 90 || link44.coasting)) || cps >= MOTOR_BENCH_MAX_CPS) return false;
    if (!strcmp(t->state, "DISARMED"))
        return !dp.witnessed && (dp.phase <= DP_ARM || dp.arm_tick - t->t_ms < WIFI_CONTROL_TEL_MS) && !pwm && !cps;
    if (!t->encoder_arm_valid)
        return !dp.witnessed && dp.phase <= DP_KEEP1 && !pwm && !cps;
    if (t->encoder_arm_seq != dp.base + 1U || t->last_seq < dp.base + 1U ||
        t->last_seq > dp.base + preview_owner.echoes) return false;
    if (pwm) return dp.phase == DP_KEEP1 && !dp.quiet && cps >= 0;
    if (!dp.air_motion) return cps >= 0;

    /* Start tick precedes the 400 ms wait and 5000 ns pulse. Never
     * interpret a negative run sample as a late zero-output report. */
    const uint32_t elapsed = t->t_ms - dp.start_tick;
    const int64_t count = left ? t->left_count : t->right_count;
    if (elapsed < 5400U || elapsed >= 8000U) return false;
    if (link44.coasting && count <link44.peak &&
        (uint64_t)link44.peak - (uint64_t)count > 4U) return false;
    if (dp.quiet && cps) return false;
    return cps >= 0 || (dp.phase == DP_KEEP1 && elapsed < 5900U && cps >= -40);
#endif
}
#endif

static bool link44_valid_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    return dry44_inputs_locked(now) && link44.id.esp == s_boot_id &&
        link44.id.stm == pair41.stm && link44.id.session == preview_owner.session &&
        link44.selection == preview_owner.selection && link44.id.base == dp.base &&
        !strcmp(link44.id.tag, preview_owner.plan.air.tag) &&
        dp.drop == t->drop && dp.err == t->err &&
#if TMR_DRIVE_LINK_ENABLED
        air48_telemetry_locked(t);
#else
        link44.left == t->left_count && link44.right == t->right_count;
#endif
}

static void link44_begin_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    uint32_t base;
    if (!wifi_uart_allocate_seq(&base) || !base || base > UINT32_MAX - (LINK44_SPAN - 1U)) {
        dp.failure = "sequence";
        dp.phase = DP_UNCONFIRMED;
        return;
    }
    /* Reserve a contiguous block from the same allocator as PING and DISARM. */
    for (unsigned i = 1; i < LINK44_SPAN; ++i) {
        uint32_t n;
        if (!wifi_uart_allocate_seq(&n) || n != base + i) {
            dp.failure = "sequence";
            dp.phase = DP_UNCONFIRMED;
            return;
        }
    }
    link44.id = (link44_id_t){.esp = s_boot_id, .stm = pair41.stm,
        .session = preview_owner.session, .base = base, .offer = pair41.round};
    memcpy(link44.id.tag, preview_owner.plan.air.tag, sizeof link44.id.tag);
    link44.selection = preview_owner.selection;
    link44.left = t->left_count;
    link44.right = t->right_count;
#if TMR_DRIVE_LINK_ENABLED
    link44.coasting = false;
#if TMR_AXIS_CONTROL_ENABLED
#if TMR_GROUND180_ENABLED
    link44.level[0] = link44.level[1] = 0;
    link44.tel_level[0] = link44.tel_level[1] = 0;
    link44.tel_cut = 0;
    link44.ramp_ended = false;
    link44.split_tick = link44.zero_tick = 0;
#elif TMR_TRACK183_ENABLED
    link44.sent=preview_owner.plan.track;
    link44.echoed=(track_control_plan_t){0};
    link44.echo_seq=link44.echo_tick=0;
    link44.previous[0]=link44.previous[1]=0;
#elif TMR_MANUAL_ENABLED
    link44.previous_pm = link44.requested_pm = G179_START;
    link44.sent[0] = 0;
#else
    link44.regulating = false;
    link44.seen_l = link44.seen_r = 0;
#endif
#else
    link44.peak = 0;
#endif
#endif
    link44.checked = now;
    dp.base = base;
    dp.drop = t->drop;
    dp.err = t->err;
    dp.last_tel_at = t->rx_ms;
    dp.last_tel_tick = t->t_ms;
    dp.last_ack_tick = pair41.ms;
    dp.phase = DP_SELECT;
#if TMR_DRIVE_LINK_ENABLED
    const uint64_t queued = preview_owner.queued_at_ms;
    sel67 = (sel67_t){.base=base, .offer=pair41.round,
        .admit=queued >= pair41.received && queued - pair41.received < SENSOR41_WAIT ?
            (int)(queued - pair41.received) : -1,
        .tx=-1, .rx=-1, .check=-1};
#endif
    if (!preview_owner.pending || !dry44_ready_locked(now)) cancel_bench_trial("link_not_ready");
    preview_owner.pending = false;
    pair41_drop_locked("CHECK");
}

static void link44_check_locked(uint64_t now)
{
    if (dp.phase >= DP_STOP) {
        check_bench_deadlines(now);
        return;
    }
#if TMR_MANUAL_ENABLED
    if (preview_owner.echoes >= LINK44_COUNT) cancel_bench_trial("sequence");
#else
    if (TMR_DRIVE_LINK_ENABLED && (preview_owner.echoes >= LINK44_COUNT ||
        (dp.phase == DP_KEEP1 && now - dp.start_at >= 8000U)))
        cancel_bench_trial("trial_timeout");
#endif
    else if (preview_owner.stop_requested || !preview_permitted_locked(now))
        cancel_bench_trial(preview_owner.loss ? preview_owner.loss : "manual_stop");
    else if (now < link44.checked || now < dp.last_tel_at || !link44_valid_locked(now))
        cancel_bench_trial("link_inputs");
    else if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_ACK_MS)
        cancel_bench_trial("ack_timeout");
    else if (dp.phase == DP_KEEP1 && now - dp.sent_at >= 220U)
        cancel_bench_trial("keep_late");
    link44.checked = now;
}

static void link44_reply_locked(const char *line, uint64_t now)
{
    link44_check_locked(now);
    if (dp.phase >= DP_STOP) {
        if (dp.phase == DP_STOP && dp.waiting && !strncmp(line, "ACK,", 4))
            accept_bench_reply(line, now);
        return;
    }
    const size_t len = strlen(line);
    uint32_t tick;
#if TMR_DRIVE_LINK_ENABLED
    if (!strncmp(line, "N67,", 4)) {
        uint32_t rx, checked;
        const size_t text = 108U;
        if (dp.phase != DP_SELECT || !dp.waiting || !sel67.sent ||
            len <= text || len - text >= sizeof sel67.why ||
            line[89] != ',' || line[98] != ',' || line[107] != ',' ||
            !link44_match(line + 4, 85U, &link44.id, 0U, dp.last_ack_tick, false) ||
            !link44_hex(line + 90, &rx) || !link44_hex(line + 99, &checked) ||
            rx > checked || checked > INT32_MAX || !strcmp(line + text, "accepted") ||
            strspn(line + text, "abcdefghijklmnopqrstuvwxyz_") != len - text) {
            cancel_bench_trial("link_reply");
            return;
        }
        sel67.rx = (int)rx;
        sel67.check = (int)checked;
        memcpy(sel67.why, line + text, len - text + 1U);
        cancel_bench_trial("sel_reject");
        return;
    }
#if TMR_MANUAL_ENABLED
    /* Validate the duty actually sent, even if a new WS HOLD arrived. */
#if TMR_TRACK183_ENABLED
    const char *expected = dp.phase == DP_KEEP1 ? link44.sent.text : NULL;
#else
    const char *expected = dp.phase == DP_KEEP1 ? link44.sent : NULL;
#endif
#else
#if TMR_GROUND180_ENABLED
    char result[5];
    const bool report = dp.phase == DP_KEEP1 && !dp.quiet &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        g180_reply_locked(line, len, tick, result);
    const bool rest = report && result[0] == 'R';
#else
    bool rest = dp.phase == DP_KEEP1 && !dp.quiet && dp.air_motion &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("REST", line, len, &link44.id, preview_owner.echoes, tick, true);
#endif
    bool done = dp.phase == DP_KEEP1 && dp.echoed && dp.quiet &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("DONE", line, len, &link44.id, preview_owner.echoes, tick, true);
#endif
#endif
    if (!dp.waiting || len < 8 || !link44_hex(line + len - 8, &tick) ||
        tick == dp.last_ack_tick || tick - dp.last_ack_tick >= LINK44_LEASE ||
        (tick - dp.last_tel_tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS &&
         dp.last_tel_tick - tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS) ||
#if TMR_MANUAL_ENABLED
        !air48_match(expected, line, len, &link44.id, preview_owner.echoes, tick, true)) {
#else
        (
#if TMR_DRIVE_LINK_ENABLED
#if TMR_GROUND180_ENABLED
         !report && !done &&
#else
         !rest && !done &&
#endif
#endif
         !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true))) {
#endif
        cancel_bench_trial("link_reply");
        return;
    }
#if TMR_DRIVE_LINK_ENABLED
    if (dp.phase == DP_SELECT) {
        sel67.check = (int)(tick - dp.last_ack_tick);
        memcpy(sel67.why, "accepted", sizeof "accepted");
    }
#endif
#if TMR_TRACK183_ENABLED
    if (dp.phase==DP_KEEP1 && strcmp(link44.sent.text,link44.echoed.text)) {
        link44.echoed=link44.sent;
        link44.echo_seq=dp.base+preview_owner.echoes;
        link44.echo_tick=tick;
    }
#endif
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
#if TMR_DRIVE_LINK_ENABLED
    ++preview_owner.echoes;
    if (preview_owner.echoes == 2U) dp.arm_tick = tick;
    if (preview_owner.echoes == 4U) dp.start_at = now;
#if !TMR_MANUAL_ENABLED
    if (dp.quiet) dp.echoed = true;
#if TMR_GROUND180_ENABLED
    if (report && !rest) {
        if (link44.level[0] == link44.level[1] && result[1] != result[2])
            link44.split_tick = tick;
        link44.level[0] = (unsigned)(result[1] - '0');
        link44.level[1] = (unsigned)(result[2] - '0');
        if (result[0] == 'Z' && !link44.ramp_ended) {
            link44.ramp_ended = true;
            link44.zero_tick = tick;
        }
    }
#endif
    if (rest) {
#if TMR_GROUND180_ENABLED
        sel67.hit[0] = (unsigned)(result[1] - '0');
        sel67.hit[1] = (unsigned)(result[2] - '0');
#endif
        dp.quiet = true;
    }
    if (done) {
#if TMR_GROUND180_ENABLED
        const unsigned last = link44.level[0] > link44.level[1] ? link44.level[0] : link44.level[1];
        const uint32_t earliest = 800U + 2U * G180_HALF_MS * last;
#else
        const uint32_t earliest = 5800U;
#endif
        if (tick - dp.start_tick < earliest || !telemetry_is_stopped(&s_stm_telemetry)) {
            cancel_bench_trial("early_done");
            return;
        }
        dp.calculated = true;
        dp.phase = DP_STOP;
    }
#endif
    if (preview_owner.echoes == 4U) dp.start_tick = tick;
#else
    if (++preview_owner.echoes == LINK44_COUNT) dp.phase = DP_STOP;
#endif
}

#if TMR_DRIVE_LINK_ENABLED
/* After DISARM the relay may be open or S0 latched. Require two actual
 * post-ACK still samples in one epoch, without requiring BOTH_HIGH. */
static void air48_stopped_locked(const stm_telemetry_t *t, uint64_t now)
{
    if (dp.phase != DP_STOP_TEL) return;
    const uint32_t limit = stop_timeout_ms();
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (pair41.restart || !t->valid || !t->encoder_valid || t->encoder_arm_valid ||
        t->t_ms - t->encoder_t_ms > 20U || t->last_seq != bench_command_sequence() ||
        t->t_ms - dp.last_ack_tick >= limit ||
        t->encoder_t_ms - dp.last_ack_tick >= limit ||
        !telemetry_is_stopped(t) || (strcmp(t->state, "DISARMED") && strcmp(t->state, "FAULT")))
        return;
    if (t->err != dp.err || t->drop != dp.drop || strcmp(t->state, "DISARMED"))
        cancel_bench_trial("stop_inputs");
    dp.off_seen = true;
    dp.last_tel_tick = t->t_ms;
    if (previous && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U &&
        t->left_count == dp.zero_left && t->right_count == dp.zero_right) {
        dp.phase = DP_ABORTED;  /* terminal link state, result also requires DONE */
        return;
    }
#if TMR_TRACK183_ENABLED
    /* A broken pair cannot restart in the extra 100 ms. */
    if (now - dp.sent_at >= TRK183_FIRST_ZERO_MS ||
        t->t_ms - dp.last_ack_tick >= TRK183_FIRST_ZERO_MS) return;
#endif
    dp.zero_left = t->left_count;
    dp.zero_right = t->right_count;
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
}
#endif

/* FAULT/ESTOP_ACTIVE is required for diagnostics. Never reinterpret this as
 * DISARMED, clear the latch, or produce DP_PASS. Verify two post-ACK samples. */
static void link44_tel_locked(const stm_telemetry_t *t, uint64_t now)
{
    link44_check_locked(now);
    if (!bench_trial_active()) return;
#if TMR_DRIVE_LINK_ENABLED
    if (dp.phase >= DP_STOP) {
        air48_stopped_locked(t, now);
        return;
    }
    if (t->encoder_arm_valid) dp.witnessed = true;
#endif
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (!link44_valid_locked(now) || t->t_ms == dp.last_tel_tick ||
        t->t_ms - dp.last_tel_tick > INT32_MAX) {
        cancel_bench_trial("link_tel");
        return;
    }
#if TMR_DRIVE_LINK_ENABLED
#if TMR_AXIS_CONTROL_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
#if TMR_TRACK183_ENABLED
        const track_control_plan_t *p=&preview_owner.plan.track;
        link44.previous[0]=t->left_pwm;
        link44.previous[1]=t->right_pwm;
        preview_owner.adjustable=link44.echo_seq && t->last_seq>=link44.echo_seq &&
            !strcmp(link44.echoed.text,p->text) &&
            t->t_ms-dp.start_tick>=420U+p->boost_ms+140U &&
            (p->mode!='U' || (t->left_pwm==p->sign[0]*(int)p->goal[0] &&
                               t->right_pwm==p->sign[1]*(int)p->goal[1]));
#elif TMR_MANUAL_ENABLED
        link44.previous_pm = -t->right_pwm;
#elif TMR_GROUND180_ENABLED
        if (t->left_pwm)
            link44.tel_level[0] = (unsigned)(t->left_pwm - G179_START) / G180_STEP + 1U;
        else link44.tel_cut = 1U;
        if (t->right_pwm)
            link44.tel_level[1] = (unsigned)(-t->right_pwm - G179_START) / G180_STEP + 1U;
        else link44.tel_cut = 2U;
#elif TMR_GROUND179_ENABLED
        if (t->left_pwm <= G179_CAP) link44.regulating = true;
#endif
#if TMR_GROUND180_ENABLED
    } else if (link44.level[0] && t->t_ms - dp.start_tick >= 400U + G180_LEVEL_MS) {
        dp.air_motion = true;
        link44.coasting = true;
#endif
    } else if (dp.air_motion) {
        link44.coasting = true;
    }
#if TMR_GROUND179_ENABLED
    if (dp.air_motion) {
        const uint32_t l = (uint32_t)((uint64_t)t->left_count - (uint64_t)link44.left);
        const uint32_t r = (uint32_t)((uint64_t)link44.right - (uint64_t)t->right_count);
        if (l > link44.seen_l) link44.seen_l = l;
        if (r > link44.seen_r) link44.seen_r = r;
    }
#endif
#else
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
    } else if (dp.air_motion) {
        int64_t count = link44.id.tag[3] == 'L' ? t->left_count : t->right_count;
        if (!link44.coasting || count > link44.peak) link44.peak = count;
        link44.coasting = true;
    }
#endif
#endif
    dp.last_tel_tick = t->t_ms;
    dp.last_tel_at = now;
    if (dp.phase != DP_STOP_TEL || t->last_seq != bench_command_sequence() ||
        t->t_ms - dp.last_ack_tick >= stop_timeout_ms() ||
        t->encoder_t_ms - dp.last_ack_tick >= stop_timeout_ms()) return;
    dp.off_seen = true;
    if (previous && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U) {
        dp.phase = DP_ABORTED;
        return;
    }
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
}

/* Enter and leave with the lock held. Only existing DISARM can use the
 * legacy transmitter. No lock spans UART I/O. */
static void link44_step_locked(void)
{
    uint64_t now = wifi_control_now();
    if (dp.phase == DP_IDLE) {
        preview_permitted_locked(now);
        link44_begin_locked(now);
    }
    link44_check_locked(now);
    /* Shorten only the launch exchange. Preserve the independent browser lease. */
#if TMR_GROUND180_ENABLED
    const uint64_t since = now - dp.start_at;
    const unsigned keep_ms = dp.phase == DP_KEEP1 && !link44.ramp_ended &&
        since >= 300U && since < 950U ? 25U : 90U;
#else
    const unsigned keep_ms = 120U;
#endif
    if (dp.phase < DP_STOP && !dp.waiting &&
        (!TMR_DRIVE_LINK_ENABLED || dp.phase != DP_KEEP1 || dp.witnessed) &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= keep_ms ||
         (TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed))) {
        char line[LINK44_SIZE];
#if TMR_TRACK183_ENABLED
        const char *action=NULL;
        if (dp.phase==DP_KEEP1) {
            link44.sent=preview_owner.plan.track;
            action=link44.sent.text;
        }
#elif TMR_MANUAL_ENABLED
        const char *action = NULL;
        if (dp.phase == DP_KEEP1) {
            if (!g181_action(link44.sent, preview_owner.manual_pct)) {
                cancel_bench_trial("manual_range");
                return;
            }
            action = link44.sent;
            link44.requested_pm = (int)preview_owner.manual_pct * 10;
        }
#else
        const char *action = TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed ? "REST" : NULL;
#endif
        int n = link44_format(action, line, sizeof line, &link44.id, preview_owner.echoes,
                            dp.last_ack_tick, false);
        dp.waiting = true;
        dp.sent_at = now;
        xSemaphoreGive(s_stm_lock);
        bool sent = n > 0 && preview_write(STM_UART_PORT, line, n) == n;
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_DRIVE_LINK_ENABLED
        if (dp.phase == DP_SELECT) sel67.sent = sent;
#endif
        if (!sent) cancel_bench_trial("short_write");
        link44_check_locked(wifi_control_now());
    }
    if (dp.phase == DP_STOP && !dp.waiting) {
        preview_owner.live = false;
        xSemaphoreGive(s_stm_lock);
        advance_bench_trial(wifi_control_now(), false);
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    }
    preview_finish_locked();
}
