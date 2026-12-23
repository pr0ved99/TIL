/* Drive the original UART byte parser, boot state machine, dispatch and JSON. */
#define main c25_page
#include "esp_host.c"
#undef main

int main(int argc, char **argv)
{
    if (argc > 1) return c25_page(argc, argv);
    mock_roots();
    stm_startup_begin();
    s_wifi_uart_next_seq = s_stm_startup.ping_seq + 1U;
    s_boot_id = 99;
    char buf[1024], json[STATUS_JSON_SIZE];
    while (fgets(buf, sizeof buf, stdin)) {
        unsigned before = mock_write_count;
        if (*buf == '@') {
            assert(sscanf(buf+1, "%" SCNu64, &mock_now_ms) == 1);
        } else if (*buf == '?') {
            assert(status_json(json, sizeof json) > 0);
            puts(json);
            continue;
        } else if (*buf == '!') {
            mock_short_write = true;
        } else if (*buf == '#') {
            preview_owner.stop_requested = true;
        } else if (*buf == '%') {
            pair41.round = UINT32_MAX;
        } else if (*buf == '~') {
            inject_record(buf+1); /* Delay TX to test a stop or a scheduler stall. */
            continue;
        } else if (*buf == '+') {
            wifi_ws_session_t session = {.id=1};
            s_sessions[0] = &session;
            pv_message_t m;
            size_t n = strcspn(buf+1, "\r\n");
            assert(parse_bench_ws_message((const uint8_t *)buf+1, n, &m));
            assert(!preview_select_locked(&session, 99, 1, 1, m.plan));
            assert(!begin_bench_trial(m.plan, &s_stm_telemetry, mock_now_ms, true));
            assert(pv_snapshot(&session, json, sizeof json) > 0);
            assert(!preview_owner.pending && !preview_owner.live && dp.phase == DP_IDLE);
            printf("bench=%s\n", json);
            s_sessions[0] = NULL;
            continue;
        } else {
            inject_record(buf);
        }
        stm_startup_step(mock_now_ms);
        stm_startup_publish_status();
        stm_uart_dispatch();
        if (before != mock_write_count) {
            assert(mock_write_count == before + 1);
            fputs(mock_uart_line, stdout);
        }
        assert(!mock_lock_depth);
    }
    return 0;
}
