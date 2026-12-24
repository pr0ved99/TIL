/* Host process, one synthetic session per invocation. No hardware entry points. */
#include "esp_core.inc"
#include "exchange.inc"

static uint32_t stm_clock(unsigned dt)
{
    /* Different time origins. Cross the STM tick wrap during the test. */
    return UINT32_MAX - 100U + dt;
}

int main(int argc, char **argv)
{
    assert(argc == 2 && TMR_C41_SENSOR_ONLY);
    mock_roots();
    s_boot_id = 99;
    s_stm_startup_status = "READY";
    s_stm_startup.state = STM_STARTUP_READY;
    wifi_ws_session_t owner = {.id = 1, .last_request_id = 1};
    s_sessions[0] = &owner;
    /* The C-42 selection and the pair are inputs. Do not change the installed
     * SELECT guard. Populate the private PC copies of the two contexts. */
    air43_binding_t id = {.esp=99, .stm=11, .session=1, .base=72, .offer=1};
    assert(strlen(argv[1]) == MOTOR_BENCH_TAG_LEN);
    memcpy(id.tag, argv[1], sizeof id.tag);
    air43_stm_t stm = {.id=id, .stamp=stm_clock(0)};
    air43_esp_t esp = {.id=id, .selection=1};
    assert(motor_bench_decode(id.tag, &dp.plan.air));
    preview_owner.plan = dp.plan;
    preview_owner.used = preview_owner.live = true;
    preview_owner.session = preview_owner.selection = 1;
    preview_owner.boot = s_boot_id;
    preview_owner.refreshed_at_ms = dp.last_tel_at = 1000;
    dp.last_tel_tick = dp.last_ack_tick = stm_clock(0);
    dp.base = id.base;
    dp.phase = DP_SELECT;

    char input[300], request[WIFI_CONTROL_UART_FRAME_SIZE] = {0};
    char reply[WIFI_CONTROL_UART_FRAME_SIZE] = {0};
    int count = 0;
    while (fgets(input, sizeof input, stdin)) {
        unsigned dt;
        int pos;
        assert(sscanf(input, "%u %n", &dt, &pos) == 1);
        char *event = input + pos;
        event[strcspn(event, "\n")] = 0;
        const uint64_t now = mock_now_ms = 1000U + dt;
        const uint32_t tick = stm_clock(dt);
        const unsigned before = mock_write_count;
        if (!strcmp(event, "fresh")) {
            dp.last_tel_at = now;
            dp.last_tel_tick = tick;
            assert(preview_hold_locked(&owner, 99, 1, 1, owner.last_request_id + 1));
            continue;
        }
        if (!strcmp(event, "tel")) {
            dp.last_tel_at = now;
            dp.last_tel_tick = tick;
            continue;
        }
        if (!strcmp(event, "hold")) {
            assert(preview_hold_locked(&owner, 99, 1, 1, owner.last_request_id + 1));
            continue;
        }
        if (!strcmp(event, "deliver_stop") || !strcmp(event, "ack_stop") ||
            !strncmp(event, "wire=", 5)) {
            assert(!strcmp(mock_uart_line, WIFI_CONTROL_UART_CANCEL "DISARM,seq=4167\n"));
            stm_close(&stm, "disarm");
            if (!strcmp(event, "deliver_stop")) continue;
            if (!strncmp(event, "wire=", 5)) {
                accept_bench_reply(event + 5, now);
                continue;
            }
            char ack[WIFI_CONTROL_UART_FRAME_SIZE];
            snprintf(ack, sizeof ack, "ACK,seq=%u,type=DISARM,t_ms=%u", id.base+4095U, tick);
            accept_bench_reply(ack, now);
            continue;
        }
        if (!strcmp(event, "zero")) {
            stm_telemetry_t tel = {.valid=true, .encoder_valid=true, .state="DISARMED",
                .reason="DISARM", .last_seq=id.base+4095U, .t_ms=tick,
                .encoder_t_ms=tick, .rx_ms=now};
            accept_bench_telemetry(&tel, now);
            continue;
        }
        if (!strncmp(event, "stm", 3)) {
            const char *wire = request;
            size_t len = strlen(request), cap = sizeof reply;
            if (!strcmp(event,"stm_idle")) wire = NULL;
            else if (!strcmp(event,"stm_small")) cap = 16;
            else if (!strcmp(event,"stm_truncate")) { assert(len); --len; }
            else if (!strcmp(event,"stm_null")) { assert(len > 13); request[12] = 0; }
            else if (!strcmp(event,"stm_restart")) ++stm.id.stm;
            else if (!strcmp(event,"stm_old")) --stm.stamp;
            else if (!strncmp(event,"stm=",4)) {
                wire = event+4;
                len = strlen(wire);
                event[4+len++] = '\n';
            } else assert(!strcmp(event,"stm") || !strcmp(event,"stm_s0") || !strcmp(event,"stm_fault"));
            int n = stm_receive(&stm, tick, !strcmp(event,"stm_s0"), strcmp(event,"stm_fault") != 0,
                                wire, len, reply, cap);
            if (n) {
                assert((size_t)n == strlen(reply));
                printf("RX %s", reply);
            }
            continue;
        }

        bool stop = !strcmp(event,"stop") || !strcmp(event,"race");
        bool link = strcmp(event,"link_loss") != 0;
        const char *line = NULL;
        size_t len = 0;
        if (!strcmp(event,"race") || !strcmp(event,"ack") || !strcmp(event,"ack_null")) {
            line = reply;
            len = strlen(reply);
            if (!strcmp(event,"ack_null")) { assert(len > 13); reply[12]=0; }
        } else if (!strncmp(event,"ack=",4)) {
            line = event+4;
            len = strlen(line);
            event[4+len++] = '\n';
        } else if (!strcmp(event,"close")) preview_closed_locked(owner.id);
        else if (!strcmp(event,"boot")) ++s_boot_id;
        else if (!strcmp(event,"owner")) ++preview_owner.session;
        else if (!strcmp(event,"selection")) ++preview_owner.selection;
        else if (!strcmp(event,"release")) preview_revoke_locked("released");
        else if (!strcmp(event,"short")) mock_short_write = true;
        else if (!strcmp(event,"exhausted")) dp.keeps = 4090;
        else assert(stop || !link || !strcmp(event,"tx"));
        esp_poll(&esp, now, stop, link, line, len);
        mock_short_write = false;
        if (before != mock_write_count) {
            if (dp.phase >= DP_STOP) {
                assert(!strcmp(mock_uart_line, WIFI_CONTROL_UART_CANCEL "DISARM,seq=4167\n"));
                printf("STOP %s", mock_uart_line + 2);
            } else {
                assert(before + 1 == mock_write_count);
                assert(strlen(mock_uart_line) < sizeof request);
                strcpy(request, mock_uart_line);
                printf("TX %s", request);
            }
            count++;
        }
        assert(!mock_lock_depth);
    }
    printf("END %d %u %s %s %s\n", count, stm.offset, stm.closed ? stm.closed : "-",
           dp.failure ? dp.failure : "-",
           dp.phase == DP_ABORTED ? "aborted" : dp.phase == DP_UNCONFIRMED ? "unconfirmed" :
           dp.phase == DP_STOP_TEL ? "zero_wait" : dp.phase == DP_STOP ? "stop_sent" :
           dp.waiting ? "pending" : "accepted");
    return 0;
}
