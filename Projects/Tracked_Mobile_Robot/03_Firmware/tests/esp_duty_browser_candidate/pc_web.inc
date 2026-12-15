/* Native-only line bridge to the isolated browser. Never use a real socket. */
static void at_boundary(bool committed) { (void)committed; }

static void web_input(void)
{
    char state[320], line[320];
    CHECK(pv_snapshot(client,state,sizeof state)>0);
    printf("STATE %s\n",state);
    fflush(stdout);
    while (fgets(line,sizeof line,stdin)) {
        char *nl=strchr(line,'\n');
        CHECK(nl);
        *nl=0;
        if (!*line) return;
        if (!strcmp(line,"@reopen")) {
            const uint32_t old=client->id;
            first.free_ctx(first.sess_ctx);
            first=(httpd_req_t){0};
            client=wifi_ws_session_get(&first);
            CHECK(client && client->id!=old);
            continue;
        }
        if (!strcmp(line,"@lost")) { wifi_control_transport_lost(); continue; }
        if (!strcmp(line,"@fail")) { mock_ws_send_fail=true; continue; }
        mock_ws_input=line;
        mock_ws_output[0]=0;
        esp_err_t status=ws_receive(&first);
        if (status!=ESP_OK) wifi_control_closed(client->id);
        if (mock_ws_output[0] && status==ESP_OK) printf("ACK %s\n",mock_ws_output);
        else if (status!=ESP_OK) puts("CLOSED");
        mock_ws_send_fail=false;
        mock_ws_input=NULL;
    }
    CHECK(false);
}

void pc_launch(unsigned offset)
{
    reset_fixture();
    mock_now_ms=offset;
    stm_uart_rx_task(NULL);
    client=wifi_ws_session_get(&first);
    CHECK(client);
    /* Round-trip validity and boundaries independent of the 50 ms polling grid. */
    const uint8_t max[]="PV,SELECT,b=4294967295,s=4294967295,q=4294967295,k=4294967295,m=RESTART,d=R,lo=1,hi=150,step=1";
    pv_message_t msg={0};
    CHECK(pv_parse(max,sizeof max-1,&msg) && msg.boot==UINT32_MAX &&
          msg.session==UINT32_MAX && msg.plan.direction==-1 && msg.plan.high==150);
    CHECK(!pv_parse(max,sizeof max,&msg));
    CHECK(!pv_parse(max,129,&msg));
    const uint8_t nul[]="PV,RELEASE,b=123,s=1,q=1,sel=1\0junk";
    CHECK(!pv_parse(nul,sizeof nul-1,&msg));
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    msg.ticket=pv_issue_locked(0,client->id,0,0);
    mock_now_ms=149;
    CHECK(pv_take_ticket_locked(client,&msg) && !pv_take_ticket_locked(client,&msg));
    msg.ticket=pv_issue_locked(0,client->id,0,149);
    mock_now_ms=299;
    CHECK(!pv_take_ticket_locked(client,&msg));
    memset(pv_offers,0,sizeof pv_offers);
    pv_next=0;
    mock_now_ms=offset;
    xSemaphoreGive(s_stm_lock);
}

void pc_pump(uint64_t now,const char *data,size_t count,const char *test,
             int mode,int direction,int lo,int hi,int inc,bool selected,bool awake)
{
    mock_now_ms=now;
    scenario=test;
    if (now>=800 && now%50==0) {
        web_input();
        if (!preview_owner.live && preview_owner.used && !revoked_at) revoked_at=(unsigned)now;
    }
    input_bytes=data;
    input_count=count;
    if (awake) poll_uart();
    CHECK(!mock_write_count && !mock_lock_depth && !s_manual_stop_pending && !mock_request_present);
}

const char *pc_result(int proposal)
{
    CHECK(!mock_write_count && !preview_owner.live);
    if (dp.phase==DP_PASS)
        CHECK(!dp.failure && dp.calculated && proposal==pv_public.proposed && proposal==dp.expected);
    else CHECK(!pv_public.proposed);
    first.free_ctx(first.sess_ctx);
    switch (dp.phase) {
    case DP_IDLE: return "IDLE";
    case DP_PASS: return "PASS";
    case DP_ABORTED: return "ABORTED";
    case DP_UNCONFIRMED: return "UNCONFIRMED";
    default: CHECK(false); return "-";
    }
}
const char *pc_reason(void) { return dp.failure ? dp.failure : "-"; }
unsigned pc_tel(void) { return s_stm_tel_count; }
unsigned pc_gyro(void) { return s_stm_gyro.valid; }
bool pc_complete(void) { return dp.phase>=DP_PASS; }
