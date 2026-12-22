/* The C-25 ESP32 host adapter defines clocks, locks and mock UART writes. */
static void tick(uint64_t at)
{
    mock_now_ms = at;
    stm_startup_step(at);
    stm_startup_publish_status();
}

static void receive_line(const char *line)
{
    while (*line) stm_uart_handle_byte((uint8_t)*line++);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    mock_roots();
    mock_now_ms = 0;
    s_boot_id = 99;
    stm_startup_begin();
    tick(500);
    tick(600);
    assert(s_stm_startup.state == STM_STARTUP_WAIT_DISARM_ACK);
    char line[512];
    if (!strcmp(argv[1], "late")) {
        tick(1100);
        tick(1600);
        tick(2100);
        assert(s_stm_startup.state == STM_STARTUP_FAILED);
    } else {
        snprintf(line, sizeof line, "ACK,seq=%" PRIu32 ",type=DISARM,t_ms=601\n", s_stm_startup.disarm_seq);
        receive_line(line);
        tick(601);
        assert(s_stm_startup.state == STM_STARTUP_WAIT_PONG);
        snprintf(line, sizeof line, "PONG,seq=%" PRIu32 ",t_ms=602\n", s_stm_startup.ping_seq);
        receive_line(line);
        tick(602);
        assert(s_stm_startup.state == STM_STARTUP_READY);
    }
    tick(14000);
    while (fgets(line, sizeof line, stdin)) receive_line(line);
    tick(14001);
    char json[STATUS_JSON_SIZE];
    assert(status_json(json, sizeof json) > 0);
    puts(json);
    return 0;
}
