static bool bench_output_matches(const stm_telemetry_t *, int);

/* A queued TEL may still refer to the signed launch pair after DRIVE arrives. */
static int launch_pwm(unsigned side, int level)
{
    if (!level) return 0;
    return ground_sign(dp.plan.ground, side) * ground_start_pm(dp.plan.ground, side);
}

static bool speed_output_matches(const stm_telemetry_t *t)
{
    if (!dp.corrections) return bench_output_matches(t, dp.point_value);
    /* A response may overtake one queued TEL. Accept only the immediately
     * preceding pair for a timestamp strictly earlier than the new edge. */
    uint32_t age_ms = dp.correction_ms - t->t_ms;
    if (age_ms && age_ms <= 50U)
        return t->left_pwm == dp.previous_left_permille && t->right_pwm == dp.previous_right_permille;
    if (age_ms && age_ms <= INT32_MAX) return false;
    if (t->encoder_t_ms == dp.correction_ms &&
        (t->left_cps != dp.left_cps || t->right_cps != dp.right_cps)) return false;
    return t->left_pwm == dp.left_permille && t->right_pwm == dp.right_permille;
}

static bool accept_speed_report(const char *line, uint32_t tick_ms)
{
    int32_t left_cps, right_cps, left_permille, right_permille;
    const int ls = ground_sign(dp.plan.ground, 0);
    const int rs = ground_sign(dp.plan.ground, 1);
    if (dp.corrections && !dp.witnessed) return false;
    if (dp.phase != DP_KEEP1 || dp.points != 1U || dp.failure ||
        tick_ms - dp.point_tick < GROUND_FIRST_MS || tick_ms - dp.point_tick >= ground_ms(dp.plan.ground) ||
        tick_ms - dp.last_ack_tick > INT32_MAX ||
        (dp.corrections && (tick_ms - dp.correction_ms < 100U || tick_ms - dp.correction_ms > 120U)) ||
        !stm_parse_i32_field(line,"lc=",&left_cps) || !stm_parse_i32_field(line,"rc=",&right_cps) ||
        !stm_parse_i32_field(line,"lp=",&left_permille) || !stm_parse_i32_field(line,"rp=",&right_permille) ||
        left_cps <= -1000 || left_cps >= 1000 || right_cps <= -1000 || right_cps >= 1000 ||
        left_permille < -GROUND_PI_MAX_PM || left_permille > GROUND_PI_MAX_PM ||
        right_permille < -GROUND_PI_MAX_PM || right_permille > GROUND_PI_MAX_PM ||
        ls * left_cps <= 0 || rs * right_cps <= 0 ||
        ls * left_permille <= 0 || rs * right_permille <= 0) return false;
    char canonical[128];
    int n;
    const uint32_t elapsed_ms = tick_ms - dp.first_pwm_ms;
    uint32_t applied_ms;
    if (dp.plan.ctl != SPEED_MODE_PI || !ground_valid(dp.plan.ground) ||
        elapsed_ms >= ground_ms(dp.plan.ground) || dp.corrections >= ground_report_limit(dp.plan.ground) ||
        dp.corrections >= sizeof dp.rows / sizeof dp.rows[0] ||
        !stm_parse_u32_field(line, "at=", &applied_ms) ||
        (!dp.corrections && dp.plan.ground.start_pm > GROUND_PI_MAX_PM &&
         applied_ms - dp.first_pwm_ms >= GROUND_BOOST_MS) ||
        applied_ms - tick_ms > 20U || applied_ms - dp.first_pwm_ms >= ground_ms(dp.plan.ground)) return false;
    n = snprintf(canonical, sizeof canonical,
        "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
        ",rp=%" PRIi32 ",at=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U, left_cps, right_cps, left_permille, right_permille, applied_ms, tick_ms);
    if (n <= 0 || (size_t)n >= sizeof canonical || strcmp(line, canonical)) return false;
    dp.rows[dp.corrections] = (room_row_t){left_cps, right_cps, (uint16_t)elapsed_ms,
        (uint16_t)(applied_ms-dp.first_pwm_ms),
        (int16_t)(ls * dp.plan.ground.cps), (int16_t)(rs * dp.plan.ground.cps),
        0, (int8_t)left_permille, (int8_t)right_permille};
    dp.previous_left_permille = dp.corrections ? dp.left_permille : launch_pwm(0, dp.point_value);
    dp.previous_right_permille = dp.corrections ? dp.right_permille : launch_pwm(1, dp.point_value);
    dp.left_cps = left_cps;
    dp.right_cps = right_cps;
    dp.left_permille = left_permille;
    dp.right_permille = right_permille;
    dp.correction_ms = tick_ms;
    dp.witnessed = false;
    /* Count accepted DRIVE reports once, regardless of browser refresh rate. */
    if (ls * left_permille == GROUND_PI_MAX_PM) ++dp.cap_left;
    if (rs * right_permille == GROUND_PI_MAX_PM) ++dp.cap_right;
    ++dp.corrections;
    return true;
}

/* Keep the original ARM, zero CMD and DISARM acknowledgments unwrapped.
 * Other P replies echo the signed goal and the number of committed updates.
 * A missing final DRIVE is detectable even when the next frame is zero. */
static const char *unwrap_speed_reply(const char *line)
{
    if (dp.plan.air.tag[0]) {
        if (dp.phase==DP_ARM || dp.phase==DP_ZERO || dp.phase==DP_STOP)
            return !strncmp(line,"ACK,",4) ? line : NULL;
        if (dp.phase>=DP_STOP || strncmp(line,dp.plan.air.tag,MOTOR_BENCH_TAG_LEN) ||
            line[MOTOR_BENCH_TAG_LEN]!=',') return NULL;
        return line + MOTOR_BENCH_TAG_LEN + 1;
    }
    ground_profile_t received;
    const char *p = ground_prefix(line, &received);
    if (!p) return NULL;
    if (!dp.plan.ground.cps) return received.cps ? NULL : line;
    if (!received.cps) {
        if ((dp.phase == DP_ARM || dp.phase == DP_ZERO || dp.phase == DP_STOP) &&
            !strncmp(line, "ACK,", 4)) return line;
        return NULL;
    }
    if (dp.plan.ctl != SPEED_MODE_PI || !ground_same(received, dp.plan.ground) || dp.phase == DP_ARM || dp.phase == DP_ZERO ||
        dp.phase >= DP_STOP || p[0] < '0' || p[0] > '9') return NULL;
    unsigned count = (unsigned)(p[0]-'0');
    ++p;
    if (*p >= '0' && *p <= '9') {
        if (!count) return NULL;
        count = 10U * count + (unsigned)(*p - '0');
        ++p;
    }
    if (*p != ',' || count > ground_report_limit(dp.plan.ground)) return NULL;
    ++p;
    if (count != dp.corrections + (!strncmp(p,"DRIVE,",6) ? 1U : 0U)) return NULL;
    return p;
}

/* Only a complete, canonical acknowledgment for the one outstanding request
 * can advance the transaction. RESULT also binds the signed first value. */
static void accept_bench_reply(const char *line, uint64_t now)
{
    check_bench_deadlines(now);
    if (!bench_trial_active()) return;
    char canonical[WIFI_CONTROL_UART_FRAME_SIZE];
    uint32_t tick;
    if ((dp.plan.air.tag[0] || dp.plan.ground.cps || dp.plan.track_pair) && !strncmp(line,"ERR,",4)) {
        cancel_bench_trial("stm_rejected");
        return;
    }
    if (dp.plan.track_pair && dp.phase != DP_ARM && dp.phase != DP_ZERO &&
        dp.phase < DP_STOP) {
        if (strncmp(line, "B1", 2) || parse_track_pair(line + 2) != dp.plan.track_pair || line[4] != ',') {
            cancel_bench_trial("pair_mismatch");
            return;
        }
        line += 5;
    }
    line = unwrap_speed_reply(line);
    if (!line) {
        cancel_bench_trial("speed_tag");
        return;
    }
    if (!stm_parse_u32_field(line, "t_ms=", &tick)) {
        cancel_bench_trial("bad_tick");
        return;
    }
    if (dp.plan.ground.cps && !strncmp(line,"DRIVE,",6)) {
        if (!accept_speed_report(line,tick)) cancel_bench_trial("speed_report");
        return;
    }
    if (!strncmp(line,"DUTY_ABORT,",11)) {
        accept_abort(line,tick);
        return;
    }
    if (!strncmp(line,"DUTY_QUIET,",11)) {
        accept_quiet(line,tick);
        return;
    }
    if (!strncmp(line,"DUTY_POINT,",11)) {
        accept_point(line,tick,now);
        return;
    }
    if (dp.phase == DP_RESULT) {
        int n = snprintf(canonical, sizeof canonical,
            "DUTY_RESULT,arm=%" PRIu32 ",seq=%" PRIu32 ",proposed=%d,t_ms=%" PRIu32,
            dp.base+1U, dp.base+3U+dp.keeps, dp.expected, tick);
        if (n <= 0 || (size_t)n >= sizeof canonical || strncmp(canonical,line,(size_t)n) ||
            !dp_match_history(line+n,dp.misses) || now - dp.start_at < 400U ||
            dp.points!=count_points() || dp.point_value!=0 ||
            !interval_ok(tick) ||
            tick - dp.last_ack_tick > INT32_MAX) {
            cancel_bench_trial("result_mismatch");
            return;
        }
        dp.last_ack_tick = tick;
        if (mode_seeks_start(dp.plan.mode) && dp.misses==(UINT64_C(1)<<61)-1U) {
            dp.sides=(unsigned)dp.plan.target;
            cancel_bench_trial("no_start"); // All 61 levels observed, no confirmed rotation.
            return;
        }
        dp.calculated = true;
        dp.phase = DP_STOP;
        return;
    }
    int n = snprintf(canonical, sizeof canonical, "ACK,seq=%" PRIu32 ",type=%s,t_ms=%" PRIu32,
                     bench_command_sequence(), expected_bench_ack_type(), tick);
    if (dp.phase == DP_STOP_TEL || !dp.waiting || n <= 0 || (size_t)n >= sizeof canonical ||
        strcmp(canonical, line) || tick - dp.last_ack_tick > INT32_MAX) {
        cancel_bench_trial("ack_mismatch");
        return;
    }
    dp.last_ack_tick = tick;
    if (dp.phase == DP_ARM) dp.arm_tick = tick;
    if (dp.phase == DP_START) dp.start_tick = tick;
    if (dp.phase == DP_STOP) {
        dp.phase = DP_STOP_TEL; /* Keep the original deadline from the stop write. */
    } else {
        if (dp.phase==DP_KEEP1) ++dp.keeps;
        else dp.phase = (dp_phase_t)(dp.phase + 1);
        dp.waiting = false;
    }
}

static bool bench_output_matches(const stm_telemetry_t *t, int level)
{
    if (dp.plan.air.tag[0]) {
        const int pm[2]={t->left_pwm,t->right_pwm};
        const int cps[2]={t->left_cps,t->right_cps};
        for (unsigned i=0; i<2; ++i) {
            if (!motor_bench_side(dp.plan.air,i)) {
                if (pm[i] || cps[i]) return false;
            } else if (!level || !dp.plan.air.pi) {
                if (pm[i] != level) return false;
            } else if (pm[i] < -MOTOR_BENCH_PI_CAP || pm[i] > MOTOR_BENCH_PI_CAP ||
                       (level>0 ? pm[i]<=0 : pm[i]>=0)) return false;
        }
        return true;
    }
    switch (dp.plan.target) {
    case DP_LEFT: return t->left_pwm==level && !t->right_pwm && !t->right_cps;
    case DP_RIGHT: return t->right_pwm==level && !t->left_pwm && !t->left_cps;
    case DP_BOTH:
        if (dp.plan.ground.turn)
            return (!level || level == ground_level_pm(dp.plan.ground)) &&
                    t->left_pwm == launch_pwm(0, level) && t->right_pwm == launch_pwm(1, level);
        return t->left_pwm == level &&
               t->right_pwm == (tracks_opposed(dp.plan.track_pair) ? -level : level);
    default: return false;
    }
}

/* Lifted bench only. A matching DISARM ACK and a fresh zero-output TEL
 * must arrive within the original limit before pair verification can extend it. */
static void accept_bench_telemetry(const stm_telemetry_t *t, uint64_t now)
{
    check_bench_deadlines(now);
    if (!bench_trial_active()) return;
    /* Any rejected TEL breaks the pair, including the early returns below. */
    const bool previous_zero = dp.have_zero;
    dp.have_zero = false;
    uint32_t elapsed = t->t_ms - dp.last_tel_tick;
    /* A queued TEL can predate a point. Use its STM time to distinguish
     * that one old sample from an unexpected motor output. */
    int expected=0;
    if (dp.phase==DP_KEEP1 || dp.phase==DP_RESULT) {
        expected=dp.point_value;
        if (dp.points && t->t_ms-dp.point_tick>INT32_MAX &&
            dp.point_tick-t->t_ms<=50U) expected=dp.previous_value;
    }
    bool stopping=dp.phase==DP_STOP || dp.phase==DP_STOP_TEL;
    const bool final_tel=awaiting_final_tel();
    if (final_tel && (t->encoder_t_ms!=dp.correction_ms || t->t_ms==dp.point_tick ||
                      dp.point_tick-t->t_ms>50U)) {
        cancel_bench_trial("no_speed_report");
        return;
    }
    bool matches=bench_output_matches(t,expected);
    if (dp.plan.ground.cps && dp.corrections && dp.points==1U && !stopping)
        matches = speed_output_matches(t);
    if (dp.plan.ground.cps && dp.corrections && dp.points==2U &&
        dp.point_tick-t->t_ms<=50U && dp.point_tick!=t->t_ms && !stopping)
        matches = speed_output_matches(t);
    if (stopping && !strcmp(t->state,"ARMED") && dp.phase==DP_STOP)
        matches=matches || bench_output_matches(t,dp.point_value);
    if (!elapsed || elapsed>INT32_MAX || !t->valid || t->vx_mmps || t->w_mradps ||
        !matches || (dp.phase<=DP_START && !telemetry_is_stopped(t))) {
        cancel_bench_trial("bad_tel");
        return;
    }
    /* ARM invalidates the preceding sample. That one transient TEL cannot
     * authorize START, refresh freshness, or mask nonzero output or a fault. */
    if (!t->encoder_valid) {
        if (dp.phase == DP_ZERO && t->t_ms - dp.arm_tick < 5U &&
            !strcmp(t->state,"ARMED") && t->last_seq == dp.base+1U &&
            !t->encoder_arm_valid && !t->encoder_arm_seq &&
            t->drop == dp.drop && t->err == dp.err) return;
        cancel_bench_trial("invalid_encoder");
        return;
    }
    if (dp.plan.ground.cps && dp.corrections && (dp.points==1U || final_tel) &&
        !stopping && t->encoder_t_ms==dp.correction_ms) dp.witnessed=true;
    dp.last_tel_tick = t->t_ms;
    dp.last_tel_at = now;
    if (t->drop != dp.drop || t->err != dp.err) {
        cancel_bench_trial("uart_error");
        if (dp.phase == DP_STOP_TEL) {
            /* Reject this report. Later clean reports can only prove an abort. */
            dp.drop = t->drop;
            dp.err = t->err;
            return;
        }
    }
    if (!strcmp(t->state, "FAULT")) cancel_bench_trial("fault");
    if (dp.phase >= DP_START && dp.phase < DP_STOP) {
        const uint32_t age = t->encoder_t_ms - dp.arm_tick;
        if (dp.phase == DP_RESULT && !strcmp(t->state,"DISARMED")) {
            cancel_bench_trial("no_result");
        } else if (strcmp(t->state,"ARMED") || !t->encoder_arm_valid ||
            t->encoder_arm_seq != dp.base+1U || t->t_ms-t->encoder_t_ms > 20U ||
            !age || age > INT32_MAX) {
            cancel_bench_trial("arm_sample");
        } else if (dp.phase == DP_START && !dp.waiting &&
                   t->last_seq == dp.base+2U && t->t_ms-dp.last_ack_tick < 200U) {
            dp.sample_ready = true;
        }
    }
    if (dp.plan.air.tag[0] && dp.phase==DP_KEEP1 && dp.point_value &&
        t->t_ms-dp.point_tick < dp.plan.air.run*1000U) {
        const int sign=dp.point_value>0 ? 1 : -1;
        const int cps[2]={t->left_cps,t->right_cps};
        bool moving=true;
        for (unsigned i=0; i<2; ++i) {
            if (!motor_bench_side(dp.plan.air,i)) continue;
            if (cps[i]<=-MOTOR_BENCH_MAX_CPS || cps[i]>=MOTOR_BENCH_MAX_CPS ||
                sign*cps[i]<0) {
                cancel_bench_trial("bad_tel");
                return;
            }
            if (!cps[i]) moving=false;
        }
        if (moving) dp.air_motion=true;
    }
    if (dp.phase != DP_STOP_TEL) return;
    const uint32_t limit = stop_timeout_ms();
    if (strcmp(t->state, "DISARMED") || strcmp(t->reason, "DISARM") ||
        t->last_seq != dp.base + 4095U || t->left_pwm || t->right_pwm ||
        t->t_ms - dp.last_ack_tick >= limit || t->t_ms - t->encoder_t_ms > 20U ||
        t->encoder_t_ms - dp.last_ack_tick >= limit ||
        now < t->rx_ms || now - t->rx_ms >= WIFI_CONTROL_TEL_MS) return;

    dp.off_seen = true;
    if (!telemetry_is_stopped(t)) return;
    if (previous_zero && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U &&
        t->left_count == dp.zero_left && t->right_count == dp.zero_right) {
        dp.phase = dp.calculated && !dp.failure ? DP_PASS : DP_ABORTED;
        return;
    }
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
    dp.zero_left = t->left_count;
    dp.zero_right = t->right_count;
}
