/* Host only. Use the C-41 owner and sequencer as built. Do not open any port. */
#define main page_main
#include "esp_host.c"
#undef main

static pv_message_t parse(const char *line)
{
    pv_message_t m;
    assert(parse_bench_ws_message((const uint8_t *)line, strlen(line), &m));
    return m;
}

int main(int argc, char **argv)
{
    assert(argc == 2 && TMR_C41_SENSOR_ONLY);
    const char *scenario = argv[1];
    mock_roots();
    s_boot_id = 99;
    s_stm_startup_status = "READY";
    s_stm_startup.state = STM_STARTUP_READY;
    wifi_ws_session_t a = {.id=1}, b = {.id=2};
    s_sessions[0] = &a;
    s_sessions[1] = &b;
    s_wifi_ws_next_session_id = 2;
    mock_now_ms = 1000;
    pv_message_t m = parse("BV,AIR,b=99,s=1,q=1,k=1,p=MXULF090050143");

    if (!strcmp(scenario, "sensor")) {
        /* Even an injected valid offer must not turn C-41 into a drive profile. */
        assert(pv_issue_locked(0, 1, 0, mock_now_ms) == 1);
        assert(!pv_admit_locked(&a,&m));
        assert(!preview_owner.live && !preview_owner.pending && dp.phase == DP_IDLE);
        assert(!mock_write_count);
        puts("blocked");
        return 0;
    }
    if (!strcmp(scenario, "queue")) {
        for (unsigned i=1; i<=3; ++i)
            assert(pv_issue_locked(0,1,0,mock_now_ms) == i);
        m.ticket = 2;
        assert(pv_take_ticket_locked(&a,&m));
        assert(!pv_take_ticket_locked(&a,&m));
        m.ticket = 1;
        assert(!pv_take_ticket_locked(&a,&m));
        m.ticket = 3;
        assert(!pv_take_ticket_locked(&b,&m));
        assert(pv_take_ticket_locked(&a,&m));
        pv_next = UINT32_MAX;
        assert(!pv_issue_locked(0,1,0,mock_now_ms));
        puts("retired");
        return 0;
    }
    if (!strcmp(scenario, "range")) {
        /* Exercise only the real allocator and phase-to-sequence mapping. */
        s_wifi_uart_next_seq = 72;
        for (int i=0;i<2;i++) {
            uint32_t seq;
            assert(wifi_uart_allocate_seq(&dp.base));
            for (int j=1;j<=4095;j++) assert(wifi_uart_allocate_seq(&seq) && seq==dp.base+j);
            dp.phase=DP_SELECT;
            printf("%u ",bench_command_sequence());
            dp.phase=DP_STOP;
            printf("%u\n",bench_command_sequence());
        }
        s_wifi_uart_next_seq = UINT32_MAX;
        uint32_t last;
        assert(wifi_uart_allocate_seq(&last) && last==UINT32_MAX);
        assert(!wifi_uart_allocate_seq(&last));
        return 0;
    }
    if (!strcmp(scenario,"busy")) {
        dp.phase = DP_SELECT;
        pair41.queued = true;
        pair41.received = mock_now_ms;
        pair41_send();
        assert(!pair41.queued && !pair41.waiting && !mock_write_count);
        puts(pair41.state);
        return 0;
    }
    /* Isolate dormant owner renewal functions using a synthetic active owner.
     * Production selection stays locked. No trial or output task is called. */
    preview_owner.session = a.id;
    preview_owner.selection = a.last_request_id = 1;
    preview_owner.boot = s_boot_id;
    preview_owner.plan = m.plan;
    preview_owner.used = preview_owner.live = true;
    preview_owner.queued_at_ms = preview_owner.refreshed_at_ms = mock_now_ms;
    assert(pv_issue_locked(0,1,1,mock_now_ms)==1);
    assert(pv_issue_locked(1,2,1,mock_now_ms)==2);
    m = parse("BV,HOLD,b=99,s=1,q=2,k=1,sel=1");
    wifi_ws_session_t *s = &a;
    if (!strcmp(scenario,"other")) {
        s = &b;
        m = parse("BV,HOLD,b=99,s=2,q=2,k=2,sel=1");
    } else if (!strcmp(scenario,"closed")) preview_closed_locked(a.id);
    else if (!strcmp(scenario,"disconnect")) preview_transport_lost_locked();
    else if (!strcmp(scenario,"boot")) m.boot++;
    else if (!strcmp(scenario,"selection")) m.selection++;
    else if (!strcmp(scenario,"request")) m.request--;
    else if (!strcmp(scenario,"unready")) s_stm_startup_status = "FAILED";
    else if (!strcmp(scenario,"release")) {
        pv_message_t release = parse("BV,RELEASE,b=99,s=1,q=2,sel=1");
        assert(pv_admit_locked(&a,&release));
        m.request = 3;
    } else if (!strncmp(scenario,"offer",5)) mock_now_ms += atoi(scenario+5);
    else if (!strncmp(scenario,"owner",5)) {
        mock_now_ms += atoi(scenario+5);
        m.ticket = pv_issue_locked(0,1,1,mock_now_ms);
    } else if (!strncmp(scenario,"pending",7)) {
        preview_owner.pending = true;
        mock_now_ms += atoi(scenario+7);
    } else assert(false);

    bool held = pv_admit_locked(s,&m);
    assert(!pv_admit_locked(s,&m));
    assert(!mock_write_count && dp.phase==DP_IDLE);
    printf("%d %d %" PRIu64 "\n",held,preview_owner.live,preview_owner.refreshed_at_ms);
    return 0;
}
