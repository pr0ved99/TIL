/* Include the temporary PC harness created by check133. It supplies mock time,
 * a lock counter and the saved ESP application's private functions. */
#include "esp.c"

static unsigned sent;
int pc_write(int port, const char *line, int n)
{
    assert(port == 1 && mock_lock_depth == 0);
    assert(n > 0 && line[n-1] == '\n');
    ++sent;
    return n;
}

static void stopping(void)
{
    memset(&dp, 0, sizeof dp);
    dp.phase = DP_STOP_TEL;
    dp.base = 72;
    dp.calculated = dp.waiting = true;
    dp.sent_at = dp.last_ack_tick = 1000;
}

static void sample(unsigned tick, int count, int speed)
{
    stm_telemetry_t t = {.t_ms = tick, .rx_ms = tick, .valid = true,
        .state = "DISARMED", .reason = "DISARM", .last_seq = 4167,
        .encoder_valid = true, .encoder_t_ms = tick, .left_count = count,
        .right_count = 8, .left_cps = speed};
    accept_bench_telemetry(&t, tick);
}

static void stop_tests(void)
{
    stopping();
    check_bench_deadlines(1299);
    assert(dp.phase == DP_STOP_TEL);
    check_bench_deadlines(1300);
    assert(dp.phase == DP_UNCONFIRMED && !strcmp(dp.failure,"stop_timeout"));

    stopping();
    sample(1299, 7, 10); /* off, still rolling */
    assert(dp.off_seen && !dp.have_zero);
    check_bench_deadlines(1499);
    assert(dp.phase == DP_STOP_TEL);
    check_bench_deadlines(1500);
    assert(dp.phase == DP_UNCONFIRMED);

    for (int dt = 99; dt <= 101; ++dt) {
        stopping();
        sample(1100, 7, 0);
        assert(dp.have_zero && dp.phase == DP_STOP_TEL);
        sample(1100+dt, 7, 0);
        assert(dp.phase == (dt == 100 ? DP_PASS : DP_STOP_TEL));
    }
    stopping();
    sample(1100, 7, 0);
    sample(1200, 8, 0);
    assert(dp.phase == DP_STOP_TEL);
    sample(1300, 8, 0);
    assert(dp.phase == DP_PASS);

    stopping();
    dp.failure = "released";
    sample(1100, 7, 0);
    sample(1150, 7, 10); /* intervening motion breaks the zero pair */
    sample(1200, 7, 0);
    assert(dp.phase == DP_STOP_TEL);
    sample(1300, 7, 0);
    assert(dp.phase == DP_ABORTED);
}

static void owner_tests(void)
{
    s_stm_startup_status = "READY";
    s_boot_id = 123;
    wifi_ws_session_t a = {.id = 1}, b = {.id = 2};
    s_sessions[0] = &a;
    s_sessions[1] = &b;
    mock_now_ms = 1149;
    pv_message_t request = {.selection = 3, .ticket = pv_issue_locked(0,1,3,1000)};
    assert(!pv_take_ticket_locked(&b, &request));
    assert(pv_take_ticket_locked(&a, &request));
    assert(!pv_take_ticket_locked(&a, &request));
    request.ticket = pv_issue_locked(0,1,3,1000);
    mock_now_ms = 1150;
    assert(!pv_take_ticket_locked(&a, &request));

    assert(!preview_session_locked(&a, 122, 1, 1));
    assert(preview_select_locked(&a, 123, 1, 3, (dp_plan_t){0}));
    assert(!preview_hold_locked(&b, 123, 2, 3, 4));
    assert(!preview_hold_locked(&a, 123, 1, 3, 3)); /* replay */
    assert(!preview_hold_locked(&a, 123, 1, 2, 4)); /* stale selection */
    assert(preview_permitted_locked(1199));
    assert(!preview_permitted_locked(1200));
    assert(!strcmp(preview_owner.loss, "queue_timeout"));

    memset(&preview_owner, 0, sizeof preview_owner);
    mock_now_ms = 2000;
    assert(preview_select_locked(&a, 123, 1, 5, (dp_plan_t){0}));
    preview_owner.pending = false;
    dp.phase = DP_SELECT;
    const char frame[] = "ARM,seq=73\n";
    mock_now_ms = 2199;
    assert(preview_write(1, frame, sizeof frame-1) == sizeof frame-1 && sent == 1);
    mock_now_ms = 2200;
    assert(preview_write(1, frame, sizeof frame-1) == -1 && sent == 1);
    assert(!strcmp(preview_owner.loss, "hold_timeout"));
    assert(!preview_hold_locked(&a, 123, 1, 5, 6));
    dp.phase = DP_STOP;
    const char stop[] = "\x18\nDISARM,seq=4167\n";
    assert(preview_write(1, stop, sizeof stop-1) == sizeof stop-1 && sent == 2);
    assert(!mock_lock_depth);
    s_sessions[0] = s_sessions[1] = NULL;
}

int main(void)
{
    stop_tests();
    owner_tests();
    return 0;
}
