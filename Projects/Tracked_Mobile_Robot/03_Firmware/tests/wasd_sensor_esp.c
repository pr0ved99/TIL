/* Appended to the PC mock of the ESP32 HTTP/UART adapter. No sockets. */
void link_begin(void)
{
    reset_fixture();
    first = (httpd_req_t){0};
    client = wifi_ws_session_get(&first);
    CHECK(client);
    s_stm_discard_until_lf = false; /* begin at a complete frame, after startup */
}

void link_reply(unsigned tick, const char *bytes)
{
    mock_now_ms = 1000U + tick;
    if (strstr(bytes, "SENSOR_LINK_ONLY")) printf("ERR %u %s", tick, bytes);
    while (*bytes) stm_uart_handle_byte((uint8_t)*bytes++);
}

void link_input(unsigned tick, const char *cmd)
{
    mock_now_ms = 1000U + tick;
    if (!strcmp(cmd, "!close")) {
        wifi_ws_session_free(client);
        first.sess_ctx = NULL;
        client = NULL;
    } else if (!strcmp(cmd, "!lost")) {
        wifi_control_transport_lost();
    } else {
        CHECK(client);
        mock_ws_input = cmd;
        CHECK(ws_receive(&first) == ESP_OK);
        mock_ws_input = NULL;
    }
}

const char *link_pump(unsigned tick, int broadcast)
{
    mock_now_ms = 1000U + tick;
    unsigned before = mock_write_count;
    wifi_control_step();
    wifi_command_step();
    CHECK(mock_write_count <= before + 1);
    if (broadcast && client) ws_broadcast(NULL);
    CHECK(mock_lock_depth == 0);
    return mock_write_count == before ? "" : mock_uart_line;
}
