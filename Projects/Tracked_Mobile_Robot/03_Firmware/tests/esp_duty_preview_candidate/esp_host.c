/* Native PC harness after the extracted ESP32 startup and UART functions. */
void pc_launch(unsigned offset)
{
    clock_ms = offset;
    launch(0);
    s_wifi_uart_next_seq = (uint32_t)(s_stm_startup.ping_seq + 1U);
}

/* No operator permission comes from the MCU boot or a client reconnect. */
void pc_pump(uint64_t now, const char *data, size_t count, const char *test,
             int mode, int direction, int lo, int hi, int increment, bool select, bool held)
{
    clock_ms = now;
    if (dp_active() && !held && dp.phase < DP_STOP) dp_cancel("permission");
    for (size_t i=0; i<count; ++i) {
        stm_uart_handle_byte((uint8_t)data[i]);
        if (s_stm_discard_until_lf) dp_cancel("invalid_line");
    }
    stm_startup_step(now);
    stm_startup_publish_status();
    if (select) {
        const dp_plan_t plan = {(dp_mode_t)mode, direction, lo, hi, increment};
        if (!strcmp(test,"near_wrap")) s_wifi_uart_next_seq = UINT32_MAX - 5U;
        if (!strcmp(test,"max_seq")) s_wifi_uart_next_seq = UINT32_MAX - 6U;
        if (!strcmp(test,"reserved_gap")) s_wifi_uart_next_seq = 68U;
        if (!strcmp(test,"invalid_encoder")) s_stm_telemetry.encoder_valid = false;
        if (!strcmp(test,"initial_motion")) s_stm_telemetry.right_cps = 1;
        if (!strcmp(test,"initial_stale")) s_stm_telemetry.rx_ms = now - WIFI_CONTROL_TEL_MS;
        bool chosen = dp_begin(plan, &s_stm_telemetry, now, held && strcmp(test,"owner_busy"));
        if (chosen) assert(!dp_begin(plan, &s_stm_telemetry, now, true));
    }
    dp_step(now,held);
    if (dp_active() && dp.phase < DP_STOP)
        assert(dp.phase < DP_KEEP1 || dp.sample_ready);
}

const char *pc_result(int proposal)
{
    assert(s_stm_startup.state == STM_STARTUP_READY);
    if (dp.phase != DP_IDLE) assert(!dp_begin(dp.plan, &s_stm_telemetry, clock_ms, true));
    switch (dp.phase) {
    case DP_IDLE: return "IDLE";
    case DP_PASS:
        assert(dp.calculated && !dp.failure && proposal == dp.expected);
        return "PASS";
    case DP_ABORTED: assert(dp.failure); return "ABORTED";
    case DP_UNCONFIRMED: assert(dp.failure); return "UNCONFIRMED";
    default: assert(0); return "-";
    }
}

const char *pc_reason(void) { return dp.failure ? dp.failure : "-"; }
unsigned pc_tel(void) { return s_stm_tel_count; }
unsigned pc_gyro(void) { return s_stm_gyro.valid; }
bool pc_complete(void) { return dp.phase >= DP_PASS; }
