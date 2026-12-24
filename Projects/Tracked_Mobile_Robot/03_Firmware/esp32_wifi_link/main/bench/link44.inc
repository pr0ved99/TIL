/* ESP UART task only. The owner and published fields share s_stm_lock.
 * Do not use begin_bench_trial or its non-stop writer in this mode. */
_Static_assert(LINK44_SIZE <= WIFI_CONTROL_UART_FRAME_SIZE, "DS1 buffer");
static struct {
    link44_id_t id;
    uint32_t selection;
    int64_t left, right;
    uint64_t checked;
} link44;

static bool link44_valid_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    return dry44_inputs_locked(now) && link44.id.esp == s_boot_id &&
        link44.id.stm == pair41.stm && link44.id.session == preview_owner.session &&
        link44.selection == preview_owner.selection && link44.id.base == dp.base &&
        !strcmp(link44.id.tag, preview_owner.plan.air.tag) &&
        dp.drop == t->drop && dp.err == t->err &&
        link44.left == t->left_count && link44.right == t->right_count;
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
    link44.checked = now;
    dp.base = base;
    dp.drop = t->drop;
    dp.err = t->err;
    dp.last_tel_at = t->rx_ms;
    dp.last_tel_tick = t->t_ms;
    dp.last_ack_tick = pair41.ms;
    dp.phase = DP_SELECT;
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
    if (preview_owner.stop_requested || !preview_permitted_locked(now))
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
    if (!dp.waiting || len < 8 || !link44_hex(line + len - 8, &tick) ||
        tick == dp.last_ack_tick || tick - dp.last_ack_tick >= LINK44_LEASE ||
        (tick - dp.last_tel_tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS &&
         dp.last_tel_tick - tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS) ||
        !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true)) {
        cancel_bench_trial("link_reply");
        return;
    }
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
    if (++preview_owner.echoes == LINK44_COUNT) dp.phase = DP_STOP;
}

/* FAULT/ESTOP_ACTIVE is required for diagnostics. Never reinterpret this as
 * DISARMED, clear the latch, or produce DP_PASS. Verify two post-ACK samples. */
static void link44_tel_locked(const stm_telemetry_t *t, uint64_t now)
{
    link44_check_locked(now);
    if (!bench_trial_active()) return;
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (!link44_valid_locked(now) || t->t_ms == dp.last_tel_tick ||
        t->t_ms - dp.last_tel_tick > INT32_MAX) {
        cancel_bench_trial("link_tel");
        return;
    }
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
    if (dp.phase < DP_STOP && !dp.waiting &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= 120U)) {
        char line[LINK44_SIZE];
        int n = link44_line(line, sizeof line, &link44.id, preview_owner.echoes,
                            dp.last_ack_tick, false);
        dp.waiting = true;
        dp.sent_at = now;
        xSemaphoreGive(s_stm_lock);
        bool sent = n > 0 && preview_write(STM_UART_PORT, line, n) == n;
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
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
