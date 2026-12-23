/* One clock-driven ESP32 startup. Read each UART line through production framing. */
#define main prior_host
#include "esp_host.c"
#undef main

int main(int argc, char **argv)
{
    if (argc > 1) return prior_host(argc, argv);
    mock_roots();
    stm_startup_begin();
    s_wifi_uart_next_seq = s_stm_startup.ping_seq + 1U;
    s_boot_id = 99;
    char buf[1024], json[STATUS_JSON_SIZE];
    while (fgets(buf, sizeof buf, stdin)) {
        unsigned before = mock_write_count;
        if (buf[0] == '@') {
            assert(sscanf(buf+1, "%" SCNu64, &mock_now_ms) == 1);
        } else if (buf[0] == '!') {
            mock_short_write = true;
        } else if (buf[0] == '?') {
            assert(status_json(json, sizeof json) > 0);
            puts(json);
            continue;
        } else {
            inject_record(buf);
        }
        stm_startup_step(mock_now_ms);
        stm_startup_publish_status();
        if (mock_write_count != before) {
            assert(mock_write_count == before + 1);
            assert(!strncmp(mock_uart_line, WIFI_CONTROL_UART_CANCEL, 2) ||
                   !strncmp(mock_uart_line, "PING,seq=", 9));
            fputs(mock_uart_line, stdout);
        }
    }
    assert(!mock_lock_depth && dp.phase == DP_IDLE);
    return 0;
}
