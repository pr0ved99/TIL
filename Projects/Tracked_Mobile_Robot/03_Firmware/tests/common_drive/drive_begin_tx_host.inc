/* Inject a disconnect or a partial write while the SDK mock owns the UART. */
static void cancel_during_write(void)
{
    mock_write_hook = NULL;
    assert(!mock_lock_depth && s_dv1.owner.phase == DRIVE_OPENING);
    wifi_control_closed(7);
}

static void short_both_writes(void)
{
    mock_short_write = true;
    mock_write_hook = NULL;
}

static void normal_stop_write(void)
{
    mock_short_write = false;
    mock_write_hook = NULL;
}

static void short_begin_only(void)
{
    mock_short_write = true;
    mock_write_hook = normal_stop_write;
}

static void slow_write(void)
{
    mock_now_ms += WIFI_CONTROL_ACK_MS;
    mock_write_hook = NULL;
}

static void check_begin_tx(drive_begin_t b, wifi_ws_session_t *ws)
{
    const pair41_peer_t paired = pair41;
    s_wifi_uart_next_seq = 100;
    assert(!drive_queue_begin_locked(DRIVE_OWNER_BROWSER, 7, true, 'G', &b.config));
    s_dv1.peer_boot = 22;  /* The present TRK183 installation cannot set this. */
    assert(!drive_queue_begin_locked(DRIVE_OWNER_BROWSER, 7, false, 'G', &b.config));
    assert(!drive_queue_begin_locked(DRIVE_OWNER_NONE, 7, true, 'G', &b.config));
    assert(!drive_queue_begin_locked(DRIVE_OWNER_ROS2, 0, true, 'G', &b.config));

    enum { RELEASE, LOST, QUEUE_OLD, OFFER_OLD, ROUND, BOOT, VOLTS, EXHAUSTED, INVALID, STOP,
           NORMAL, CAP, INTERRUPT, SHORT, BOTH_SHORT, SLOW, RX_TIMEOUT, POWER_LOSS, BAD_RX, COUNT };
    for (int scenario = 0; scenario < COUNT; ++scenario) {
        mock_now_ms = 1000;
        mock_write_count = 0;
        mock_short_write = false;
        memset(&s_dv1, 0, sizeof s_dv1);
        memset(&preview_owner, 0, sizeof preview_owner);
        memset(&dp, 0, sizeof dp);
        wifi_control_owner_init(&s_dv1.owner.slot, s_boot_id);
        s_dv1.peer_boot = 22;
        pair41 = paired;
        s_stm_k1.j8_uv = 12000000;
        ws->last_request_id = 0;
        const bool ros = scenario == NORMAL || scenario == LOST;
        const drive_owner_t owner = ros ? DRIVE_OWNER_ROS2 : DRIVE_OWNER_BROWSER;
        const uint64_t first = scenario == CAP ? UINT32_MAX - 4095U :
                               scenario == EXHAUSTED ? UINT32_MAX - 4094U : 100U;
        s_wifi_uart_next_seq = first;
        drive_start_config_t config = b.config;
        if (scenario == INVALID) config.boost_ms = 0;
        assert(drive_queue_begin_locked(owner, 7, true, 'G', &config));
        config.boost_ms = 0;  /* Caller edits do not change the queued copy. */
        assert(!drive_queue_begin_locked(owner, 7, true, 'G', &b.config));
        assert(!preview_queue_locked(ws, s_boot_id, 7, 1, (dp_plan_t){0}, true));
        preview_closed_locked(9);
        assert(s_dv1.request.client == 7);

        switch (scenario) {
        case RELEASE: preview_closed_locked(7); break;
        case LOST: wifi_control_transport_lost(); break;
        case QUEUE_OLD: mock_now_ms += WIFI_CONTROL_QUEUE_MS; break;
        case OFFER_OLD: pair41.received = mock_now_ms - SEL67_LIMIT; break;
        case ROUND: ++pair41.round; break;
        case BOOT: ++pair41.stm; break;
        case VOLTS: s_stm_k1.j8_uv = 0; break;
        case STOP: {
            wifi_command_request_t r = {.type = WIFI_COMMAND_DISARM, .request_id = 1};
            assert(!preview_command_locked(ws, &r));
            break;
        }
        case NORMAL:
            preview_closed_locked(7);  /* Matching number, different source. */
            mock_now_ms += WIFI_CONTROL_QUEUE_MS - 1U;
            pair41.received = mock_now_ms - SEL67_LIMIT + 1U;
            break;
        case INTERRUPT: mock_write_hook = cancel_during_write; break;
        case SHORT: mock_write_hook = short_begin_only; break;
        case BOTH_SHORT: mock_write_hook = short_both_writes; break;
        case SLOW: mock_write_hook = slow_write; break;
        }
        stm_uart_dispatch();
        assert(!mock_lock_depth && !s_dv1.request.client);
        if (scenario < STOP) {
            assert(!mock_write_count && s_wifi_uart_next_seq == first);
            assert(s_dv1.owner.phase == DRIVE_IDLE && s_dv1.owner.slot.next_control_id == 1);
            assert(pair41.waiting);
            assert(s_dv1.failure);
            if (scenario == QUEUE_OLD || scenario == OFFER_OLD)
                assert(!strcmp(s_dv1.failure, "begin_timeout"));
            if (scenario == EXHAUSTED) assert(!strcmp(s_dv1.failure, "sequence"));
            if (scenario == INVALID) assert(!strcmp(s_dv1.failure, "begin_invalid"));
            continue;
        }
        if (scenario == STOP) {
            assert(mock_write_count == 1 && !strcmp(mock_uart_line, WIFI_CONTROL_UART_CANCEL "DISARM,seq=100\n"));
            assert(s_dv1.owner.phase == DRIVE_IDLE);
            continue;
        }
        assert(!pair41.waiting && !pair41.queued && s_wifi_uart_next_seq == first + LINK44_SPAN);
        if (scenario < INTERRUPT || scenario > SLOW) {
            drive_rx_begin_t rx;
            assert(mock_write_count == 1 && strlen(mock_uart_line) == DRIVE_BEGIN_BYTES);
            assert(drive_decode_begin(mock_uart_line, DRIVE_BEGIN_BYTES, &rx));
            assert(rx.begin.session.owner == owner && rx.begin.offer == 8 && rx.begin.base == first);
            assert(rx.begin.config.boost_ms == 250 && rx.crc == s_dv1.history.pending.crc);
            assert(s_dv1.owner.phase == DRIVE_OPENING && s_dv1.history.pending.tx == first);
            mock_now_ms += WIFI_CONTROL_ACK_MS - 1U;
            stm_uart_dispatch();
            assert(mock_write_count == 1 && s_dv1.owner.phase == DRIVE_OPENING);
            if (scenario == NORMAL || scenario == CAP) continue;
            if (scenario == RX_TIMEOUT) ++mock_now_ms;
            if (scenario == POWER_LOSS) s_stm_k1.j8_uv = 0;
            if (scenario == BAD_RX) k1_clear();
            stm_uart_dispatch();
        }
        assert(mock_write_count == 2 && !strcmp(mock_uart_line, WIFI_CONTROL_UART_CANCEL "DISARM,seq=4195\n"));
        assert(s_dv1.owner.phase == DRIVE_CLOSING && !s_dv1.owner.slot.ws_session_id);
        assert(!strcmp(s_dv1.failure, scenario == INTERRUPT ? "owner_closed" :
                       scenario == SHORT || scenario == BOTH_SHORT ? "short_write" :
                       scenario == RX_TIMEOUT || scenario == SLOW ? "ack_timeout" :
                       scenario == BAD_RX ? "k1_lost" : "link_inputs"));
        assert(dp.phase == (scenario == BOTH_SHORT ? DP_UNCONFIRMED : DP_STOP));
        stm_uart_dispatch();
        assert(mock_write_count == 2);
    }
    s_wifi_uart_next_seq = 100;
    s_stm_startup.disarm_seq = 200;
    s_stm_startup.ping_seq = 201;
    assert(drive_begin_base() == 202 && s_wifi_uart_next_seq == 100);
}
