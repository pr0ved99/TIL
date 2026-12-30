/* UART task only. RX has already consumed LF. The match includes both boot
 * numbers, source, session, request number, request CRC and reply order. */
static void drive_feedback_line(const char *line)
{
    char wire[LINK44_SIZE];
    size_t n = strlen(line);
    if (n >= sizeof wire - 1U) return;
    memcpy(wire,line,n);
    wire[n++] = '\n';
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    const uint64_t now = wifi_control_now();
    drive_feedback_history_t *h = &s_dv1.history;
    if (s_dv1.owner.phase != DRIVE_IDLE &&
        (!h->pending.tx || now - s_dv1.sent_at < WIFI_CONTROL_ACK_MS) &&
        drive_receive_feedback(&s_dv1.begin,h,wire,n,(uint32_t)now) != DRIVE_MATCH_IGNORE) {
        drive_record_locked(line,n-1U);
        drive_owner_sync(&s_dv1.owner,h,NULL);
        if (h->last.report.end_reason && !s_dv1.stream.end_at) {
            /* A matched terminal event can cross one more request in flight.
             * Retire it without ACK so its timer cannot hide STOPPED. */
            h->pending = (drive_request_ref_t){0};
            s_dv1.stream.release = s_dv1.stream.queued = false;
            s_dv1.stream.end_at = now;
            s_dv1.stream.tick = s_stm_telemetry.t_ms;
        }
    }
    xSemaphoreGive(s_stm_lock);
}

/* The matching STOPPED event and two fresh, unchanged TELs are independent
 * evidence. Neither silence nor elapsed time returns control to another user. */
static void drive_still_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    drive_feedback_t *r = &s_dv1.history.last.report;
    bool estop = r->end_reason == DRIVE_END_ESTOP && !strcmp(t->state,"FAULT") &&
                 (!strcmp(t->reason,"ESTOP_ACTIVE") || !strcmp(t->reason,"ESTOP_LATCHED"));
    if (!t->valid || !t->encoder_valid || t->encoder_arm_valid ||
        t->t_ms - t->encoder_t_ms > 20U || now - t->rx_ms >= WIFI_CONTROL_TEL_MS ||
        t->last_seq != s_dv1.history.last.request_tx ||
        (!estop && strcmp(t->state,"DISARMED")) || !telemetry_is_stopped(t) ||
        t->left_cps || t->right_cps || pair41.restart || pair41.stm != r->session.stm_boot) {
        s_dv1.stream.quiet = 0;
        return;
    }
    if (t->t_ms != s_dv1.stream.tick) {
        bool same = s_dv1.stream.quiet && t->t_ms - s_dv1.stream.tick == 100U &&
            t->left_count == s_dv1.stream.left && t->right_count == s_dv1.stream.right;
        s_dv1.stream.quiet = same ? 2U : 1U;
        s_dv1.stream.first = same ? s_dv1.stream.tick : t->t_ms;
        s_dv1.stream.tick = t->t_ms;
        s_dv1.stream.left = t->left_count;
        s_dv1.stream.right = t->right_count;
    }
    if (s_dv1.stream.quiet == 2U && drive_end_stop_reported(&s_dv1.owner.session,r)) {
        drive_owner_sync(&s_dv1.owner,&s_dv1.history,&s_dv1.begin.session);
        s_dv1.stream.complete = s_dv1.owner.phase == DRIVE_IDLE;
        memset(pv_offers,0,sizeof pv_offers);
    }
}

static void drive_exchange_locked(void)
{
    const uint64_t now = wifi_control_now();
    drive_feedback_history_t *h = &s_dv1.history;
    const drive_begin_t *b = &s_dv1.begin;
    if (s_dv1.owner.phase == DRIVE_IDLE || s_dv1.owner.phase == DRIVE_OPENING ||
        s_dv1.failure) return;
    if (s_dv1.stream.end_at) {
        drive_still_locked(now);
        if (!s_dv1.stream.complete && now - s_dv1.stream.end_at >= 1200U)
            s_dv1.failure = "stop_timeout";
        return;
    }
    if (h->pending.tx && now - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS) {
        if (s_dv1.owner.phase == DRIVE_CLOSING) {
            s_dv1.failure = "end_timeout";
            preview_owner.used = preview_owner.stop_requested = true;
        } else drive_abort_locked(0,"ack_timeout");
        return;
    }
    char line[LINK44_SIZE];
    int n;
    uint32_t previous = h->pending.tx ? h->pending.tx : h->last.request_tx;
    uint32_t index = previous - b->base + 1U;
    if (s_dv1.owner.phase == DRIVE_ACTIVE) {
        if (!dry44_inputs_locked(now) || pair41.queued || pair41.stm != b->session.stm_boot ||
            (s_dv1.stream.armed && strcmp(s_stm_telemetry.state,"ARMED"))) {
            drive_abort_locked(0,"link_inputs");
            return;
        }
        if (!strcmp(s_stm_telemetry.state,"ARMED")) s_dv1.stream.armed = true;
        if (now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS ||
            index >= LINK44_COUNT - 1U) {
            drive_owner_close(&s_dv1.owner);
            s_dv1.stream.release = true;
            s_dv1.stream.queued = false;
        }
    }
    if (s_dv1.stream.release) {
        drive_end_request_t end = {b->session,
            now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS ?
            DRIVE_END_SOURCE_LOST : DRIVE_END_RELEASE};
        n = drive_format_end(line,sizeof line,b,index,&end);
        s_dv1.stream.release = false;
    } else {
        if (s_dv1.owner.phase != DRIVE_ACTIVE || h->pending.tx || !s_dv1.stream.queued) return;
        n = drive_format_next_set(line,sizeof line,b,h,&s_dv1.stream.target,
                                  now - s_dv1.stream.issued + 2U,(uint32_t)now,2U);
        s_dv1.stream.queued = false;
    }
    drive_rx_frame_t frame = n ? drive_check_frame(line,(size_t)n) : (drive_rx_frame_t){0};
    if (frame.kind != DRIVE_RX_SET && frame.kind != DRIVE_RX_END) {
        drive_abort_locked(0,"frame");
        s_dv1.failure = "frame";
        preview_owner.used = preview_owner.stop_requested = true;
        return;
    }
    h->pending = (drive_request_ref_t){previous + 1U,frame.crc};
    s_dv1.sent_at = now;
    xSemaphoreGive(s_stm_lock);
    int written = uart_write_bytes(STM_UART_PORT,line,(size_t)n);
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    if (written == n) drive_record_locked(line,(size_t)n-1U);
    if (written != n) {
        drive_abort_locked(0,"short_write");
        s_dv1.failure = "short_write";
        preview_owner.used = preview_owner.stop_requested = true;
    }
}
