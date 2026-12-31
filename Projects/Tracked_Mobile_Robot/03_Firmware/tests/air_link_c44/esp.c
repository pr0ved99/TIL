#define main old_main
#include "esp_host.c"
#undef main

#if defined(TMR_TRACK183_ENABLED) && TMR_TRACK183_ENABLED
static const char *history_query;
static int mock_get_query(char *buf, size_t size)
{
    if (strlen(history_query) >= size) return ESP_FAIL;
    strcpy(buf, history_query);
    return ESP_OK;
}
#define httpd_req_get_url_query_len(r) strlen(history_query)
#define httpd_req_get_url_query_str(r,d,n) mock_get_query(d,n)
#define httpd_resp_send(r,d,n) (assert(!mock_lock_depth),printf("%.*s",(n),(d)),ESP_OK)
#undef httpd_resp_set_type
#undef httpd_resp_set_hdr
#define httpd_resp_set_type(r,t) ((void)(r))
#define httpd_resp_set_hdr(r,k,v) ((void)(r))
#include "bench/track183_http.inc"
#endif

int main(int argc, char **argv)
{
    if (argc > 1) return old_main(argc, argv);
    mock_roots();
    stm_startup_begin();
    s_wifi_uart_next_seq = s_stm_startup.ping_seq + 1U;
    s_boot_id = 99;
#if TMR_TRACK183_ENABLED
    wifi_control_owner_init(&s_dv1.owner.slot, s_boot_id);
    s_wifi_ws_next_session_id = 2;
#endif
    wifi_ws_session_t sessions[2] = {{.id=1}, {.id=2}};
    s_sessions[0] = &sessions[0];
    s_sessions[1] = &sessions[1];
    char buf[1024], json[640];
    while (fgets(buf, sizeof buf, stdin)) {
        int offset;
        assert(sscanf(buf, "%" SCNu64 " %n", &mock_now_ms, &offset) == 1);
        char *op = buf + offset;
        unsigned before = mock_write_count;
#if defined(TMR_TRACK183_ENABLED) && TMR_TRACK183_ENABLED
        if (*op == '^') {
            if (op[1] == '+') {
                assert(!s_sessions[1]);
                sessions[1] = (wifi_ws_session_t){.id=++s_wifi_ws_next_session_id};
                s_sessions[1] = &sessions[1];
            }
            sessions[1].ros = true;
        } else if (*op == '~') {
            /* Exercise the real WebSocket handler, including parse failures. */
            httpd_req_t req = {0};
            ++op;
            unsigned slot = *op == '2' && sessions[1].ros ? 1U : 0U;
            op += slot;
            assert(pv_receive(&req, s_sessions[slot], (const uint8_t *)op,
                              strcspn(op, "\n")) == ESP_OK);
            puts(mock_ws_output);
        } else if (*op == '@') {
            op[strcspn(op, "\n")] = 0;
            history_query = op + 1;
            if (history183_get(NULL) != ESP_OK) puts("BAD_QUERY");
            assert(before == mock_write_count);
        } else
#endif
        if (*op == '?') {
            assert(pv_snapshot(s_sessions[op[1]=='2'], json, sizeof json) > 0);
            puts(json);
        } else {
            if (!strncmp(op, "BV,", 3)) {
                pv_message_t m;
                bool parsed = parse_bench_ws_message((uint8_t *)op, strcspn(op, "\n"), &m);
#if TMR_TRACK183_ENABLED
                if (parsed) m.ws_rx_ms = mock_now_ms;
#endif
                bool accepted = parsed && pv_admit_locked(s_sessions[m.session == 2], &m);
                printf("WS %u\n", accepted);
            }
#if TMR_TRACK183_ENABLED
            else if (*op == '!' && op[1] == '2') {
                /* Mirror session retirement without freeing the host's stack storage. */
                assert(s_sessions[1] && sessions[1].ros);
                preview_closed_locked(sessions[1].id);
                if (preview_owner.session == sessions[1].id) preview_owner.retired = true;
                s_sessions[1] = NULL;
            }
#endif
            else if (*op == '!') {
                preview_closed_locked(1);
            } else if (*op == '$') {
                preview_transport_lost_locked();
            } else if (*op == '#') {
                wifi_command_request_t stop = {.type = WIFI_COMMAND_DISARM, .request_id = 10};
                assert(!preview_command_locked(s_sessions[1], &stop));
                if (op[1] != '\n') inject_record(op + 1);
            } else if (*op == '%') {
                mock_short_write = true;
                if (op[1] != '\n') inject_record(op + 1);
            }
            else if (*op == '+') s_wifi_uart_next_seq = UINT32_MAX;
            else if (*op != '.') inject_record(op);
            stm_startup_step(mock_now_ms);
            stm_startup_publish_status();
            stm_uart_dispatch();
            if (before != mock_write_count) {
                assert(mock_write_count == before + 1 || mock_short_write);
                fputs(mock_uart_line, stdout);
            }
            mock_short_write = false;
        }
        assert(!mock_lock_depth && TMR_C41_SENSOR_ONLY);
        printf("END %u %u %s\n", dp.phase, preview_owner.echoes, dp.failure ? dp.failure : "-");
        fflush(stdout);
    }
}
