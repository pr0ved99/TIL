/* Keep the original CRC and the reserved base together in read-only history. */
static void drive_record_locked(const char *line, size_t len)
{
    char record[LINK44_SIZE + 16];
    int n = snprintf(record,sizeof record,"DV,%" PRIu32 ",%.*s",s_dv1.begin.base,(int)len,line);
    if (n > 0 && (size_t)n < sizeof record) history183_line_locked(record);
}

/* One queued start under s_stm_lock. Only the UART task consumes it.
 * owner and client come from the validated input adapter, never the packet. */
static inline bool drive_queue_begin_locked(drive_owner_t owner, uint32_t client,
                                             bool source_ready, char surface,
                                             const drive_start_config_t *config)
{
    const uint64_t now = wifi_control_now();
    if (!source_ready || !client || !config || !s_dv1.peer_boot ||
        (owner != DRIVE_OWNER_BROWSER && owner != DRIVE_OWNER_ROS2) ||
        s_dv1.peer_boot != pair41.stm || s_dv1.request.client || preview_owner.used ||
        s_dv1.owner.phase != DRIVE_IDLE || !dry44_ready_locked(now)) return false;

    s_dv1.request.begin = (drive_begin_t){
        .session.stm_boot = pair41.stm, .offer = pair41.round,
        .surface = surface, .config = *config
    };
    s_dv1.request.owner = owner;
    s_dv1.request.client = client;
    s_dv1.request.queued_at = now;
    return true;
}

/* A browser disconnect is local to that tab. Zero cancels either source. */
static void drive_abort_locked(uint32_t browser, const char *reason)
{
    if (s_dv1.request.client && (!browser || (s_dv1.request.owner == DRIVE_OWNER_BROWSER &&
                                             s_dv1.request.client == browser))) {
        s_dv1.request.client = 0;
        s_dv1.failure = reason;
    }

    drive_owner_state_t *owner = &s_dv1.owner;
    if (owner->phase == DRIVE_IDLE || owner->phase == DRIVE_CLOSING) return;
    if (browser && (owner->session.owner != DRIVE_OWNER_BROWSER ||
                    owner->slot.ws_session_id != browser)) return;
    drive_owner_close(owner);
    s_dv1.failure = reason;
    preview_owner.used = preview_owner.stop_requested = true;
}

/* Peek at the shared cursor without consuming a partial range on failure. */
static uint32_t drive_begin_base(void)
{
    uint64_t base = s_wifi_uart_next_seq;
    const uint32_t reserved[] = {s_stm_startup.disarm_seq, s_stm_startup.ping_seq};
    for (unsigned i = 0; i < 2; ++i) {
        if (reserved[i] >= base && reserved[i] - base < LINK44_SPAN)
            base = (uint64_t)reserved[i] + 1U;
    }
    return base <= UINT32_MAX && drive_base_valid((uint32_t)base) ? (uint32_t)base : 0;
}

/* Called with the lock held. Consume each queued request at most once. */
static void drive_begin_step_locked(void)
{
    const uint64_t now = wifi_control_now();
    if (s_dv1.owner.phase == DRIVE_OPENING) {
        if (now < s_dv1.sent_at || now - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS)
            drive_abort_locked(0, "ack_timeout");
        else if (!dry44_inputs_locked(now) || pair41.queued ||
                 pair41.stm != s_dv1.begin.session.stm_boot || pair41.stm != s_dv1.peer_boot)
            drive_abort_locked(0, "link_inputs");
        return;
    }

    const uint32_t client = s_dv1.request.client;
    if (!client) return;
    s_dv1.request.client = 0;
    s_dv1.failure = "link_inputs";
    drive_begin_t begin = s_dv1.request.begin;
    if (dp.phase != DP_IDLE || preview_owner.stop_requested ||
        s_stm_startup.state != STM_STARTUP_READY || now < s_dv1.request.queued_at ||
        begin.session.stm_boot != pair41.stm || pair41.stm != s_dv1.peer_boot ||
        begin.offer != pair41.round) return;

    const uint64_t queue_end = s_dv1.request.queued_at + WIFI_CONTROL_QUEUE_MS;
    const uint64_t offer_end = pair41.received + SEL67_LIMIT;
    const uint64_t deadline = queue_end < offer_end ? queue_end : offer_end;
    begin.base = drive_begin_base();
    if (!begin.base || now >= deadline) {
        s_dv1.failure = begin.base ? "begin_timeout" : "sequence";
        return;
    }

    char line[LINK44_SIZE];
    const int n = drive_prepare_begin_locked(line, sizeof line, begin,
                                             s_dv1.request.owner, client, deadline);
    if (!n) {
        s_dv1.failure = wifi_control_now() >= deadline ? "begin_timeout" : "begin_invalid";
        return;
    }

    /* Commit before unlocking. A cancellation from here on requires DISARM. */
    s_wifi_uart_next_seq = (uint64_t)begin.base + LINK44_SPAN;
    pair41_drop_locked("CHECK");
    s_dv1.sent_at = wifi_control_now();
    s_dv1.failure = NULL;
    xSemaphoreGive(s_stm_lock);
    const int written = uart_write_bytes(STM_UART_PORT, line, (size_t)n);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    if (written == n) drive_record_locked(line,(size_t)n-1U);
    if (written != n) drive_abort_locked(0, "short_write");
    else if (wifi_control_now() - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS)
        drive_abort_locked(0, "ack_timeout");
}
