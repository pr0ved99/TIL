/* PC only. Reuse the C-25 UART input, then probe the current ESP32 UI and
 * plan entry gates. No ticket exchange, UART command transmission or PWM. */
#define main read_c25
#include "esp_host.c"
#undef main

int main(int argc, char **argv)
{
    assert(argc == 3 && !read_c25(1, argv));
    assert(s_stm_telemetry.valid && s_stm_tel_count == 1);
    assert(!strcmp(argv[1], "READY") || !strcmp(argv[1], "FAILED"));
    s_stm_startup_status = argv[1];
    s_stm_startup.state = !strcmp(argv[1], "READY") ? STM_STARTUP_READY : STM_STARTUP_FAILED;

    wifi_ws_session_t session = {.id = 1};
    char json[1024];
    int n = pv_snapshot(&session, json, sizeof json);
    assert(n > 0 && (size_t)n < sizeof json && !mock_lock_depth);
    puts(json);

    pv_message_t selection;
    assert(parse_bench_ws_message((const uint8_t *)argv[2], strlen(argv[2]), &selection));
    assert(selection.op == PV_SELECT);
    /* Isolate one gate with a hypothetical exclusive owner. Stop at SELECT. */
    bool accepted = begin_bench_trial(selection.plan, &s_stm_telemetry, wifi_control_now(), true);
    assert(dp.phase == (accepted ? DP_SELECT : DP_IDLE));
    puts(accepted ? "SELECT" : "IDLE");
    return 0;
}
