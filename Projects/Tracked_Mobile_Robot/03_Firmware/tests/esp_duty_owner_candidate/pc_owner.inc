/* Scripted HTTP events. Selection/hold are typed inputs, not a web protocol. */
static wifi_ws_session_t *viewer;
static dp_plan_t selected;
static uint32_t request_no;
static unsigned probes;

static void ws_text(httpd_req_t *req, const char *text, const char *expected)
{
    mock_ws_input=text;
    mock_ws_output[0]=0;
    CHECK(ws_receive(req)==ESP_OK);
    if (expected && !strstr(mock_ws_output,expected)) {
        fprintf(stderr,"RX %s -> %s expected %s\n",text,mock_ws_output,expected);
        CHECK(false);
    }
    mock_ws_input=NULL;
}

static wifi_ws_session_t *reopen(httpd_req_t *req)
{
    const uint32_t old=((wifi_ws_session_t *)req->sess_ctx)->id;
    req->free_ctx(req->sess_ctx);
    *req=(httpd_req_t){0};
    ws_text(req,"HELLO",NULL);
    wifi_ws_session_t *fresh=req->sess_ctx;
    CHECK(fresh && fresh->id>old);
    return fresh;
}

static void probe(void)
{
    /* Force a fresh zero TEL into the legacy executor so the ticket check
     * exercises the preview switch even when everything else is eligible. */
    tel_at(WIFI_CONTROL_STM_DISARMED,0,UINT32_MAX);
    char json[320];
    CHECK(wifi_control_snapshot(viewer,json,sizeof json)>0);
    CHECK(strstr(json,"\"ticket\":0,") && !viewer->ticket.valid);
    ws_text(&second,"ARM,boot_id=123,request_id=500,ticket=1","PREVIEW_ONLY");
    ws_text(&second,"CMD,boot_id=123,request_id=501,control_id=1,ticket=1,vx_mmps=100,w_mradps=0","PREVIEW_ONLY");
    ws_text(&second,"PING,boot_id=123,request_id=502","PREVIEW_ONLY");
    httpd_req_t http={.content_len=3};
    mock_http_body="123";
    mock_http_offset=0;
    CHECK(wifi_uart_test_post(&http)==ESP_OK && mock_http_offset==0 &&
          !strcmp(mock_http_response,"DISABLED") && !strcmp(mock_http_status,"404 Not Found"));
    CHECK(!s_manual_stop_pending && !mock_request_present && !s_control.queued &&
          !s_control.prepared && !s_control.waiting && !s_wifi_uart_pending.active);
    ++probes;
}

static void revoked(void)
{
    CHECK(!preview_owner.live && !preview_owner.pending);
    revoked_at=(unsigned)mock_now_ms;
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    CHECK(!preview_hold_locked(client,123,client->id,1,1000));
    CHECK(!preview_select_locked(client,123,client->id,1001,selected));
    CHECK(!preview_select_locked(viewer,123,viewer->id,1001,selected));
    xSemaphoreGive(s_stm_lock);
}

static void at_boundary(bool committed)
{
    if (!cutoff || injected || mock_now_ms!=cutoff) return;
    if (committed ? strncmp(scenario,"during_",7) : strncmp(scenario,"before_",7)) return;
    CHECK(!mock_lock_depth);
    ++injected;
    after_commit=committed;
    client=reopen(&first);
    revoked();
}

void pc_launch(unsigned offset)
{
    reset_fixture();
    mock_now_ms=offset;
    stm_uart_rx_task(NULL);
    client=wifi_ws_session_get(&first);
    viewer=wifi_ws_session_get(&second);
    CHECK(client && viewer && client!=viewer);
}

static void choose(void)
{
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    CHECK(!preview_select_locked(client,122,client->id,1,selected));
    CHECK(!preview_select_locked(client,123,viewer->id,1,selected));
    CHECK(!preview_select_locked(client,123,client->id,0,selected));
    CHECK(preview_select_locked(client,123,client->id,1,selected));
    request_no=1;
    CHECK(!preview_select_locked(client,123,client->id,2,selected));
    CHECK(!preview_select_locked(viewer,123,viewer->id,1,selected));
    xSemaphoreGive(s_stm_lock);
}

static void drop(void)
{
    ++injected;
    if (!strncmp(scenario,"close_",6) || !strncmp(scenario,"gap_",4)) client=reopen(&first);
    else if (!strncmp(scenario,"lost_",5)) {
        wifi_control_transport_lost();
        client=reopen(&first);
    } else if (!strncmp(scenario,"manual_",7)) {
        ws_text(&second,"DISARM,boot_id=123,request_id=5","ACCEPTED");
        ws_text(&second,"DISARM,boot_id=123,request_id=5","DUPLICATE");
    } else if (!strncmp(scenario,"other_",6)) {
        viewer=reopen(&second);
        CHECK(preview_owner.live);
        return;
    } else if (!strncmp(scenario,"release_",8)) {
        xSemaphoreTake(s_stm_lock,portMAX_DELAY);
        CHECK(!preview_release_locked(viewer,123,viewer->id,1,2));
        CHECK(preview_release_locked(client,123,client->id,1,++request_no));
        xSemaphoreGive(s_stm_lock);
    } else if (IS("bad_frame_990")) {
        ws_text(&first,"garbled","BAD_FORMAT");
    } else if (IS("send_fail_990")) {
        mock_ws_send_fail=true;
        mock_ws_input="PING,boot_id=123,request_id=55";
        CHECK(ws_receive(&first)==ESP_FAIL);
        mock_ws_send_fail=false;
    } else CHECK(false);
    revoked();
}

void pc_pump(uint64_t now, const char *bytes, size_t count, const char *test,
             int mode, int dir, int lo, int hi, int inc, bool select, bool uart_awake)
{
    mock_now_ms=now;
    scenario=test;
    if (!now) {
        const char *at=strrchr(test,'_');
        cutoff=at ? (unsigned)atoi(at+1) : 0;
        xSemaphoreTake(s_stm_lock,portMAX_DELAY);
        CHECK(!preview_select_locked(client,123,client->id,1,selected));
        xSemaphoreGive(s_stm_lock);
    }
    input_bytes=bytes;
    input_count=count;
    if (now==780 && IS("early_close")) {
        wifi_control_closed(client->id);
        xSemaphoreTake(s_stm_lock,portMAX_DELAY);
        CHECK(!preview_select_locked(client,123,client->id,1,selected));
        xSemaphoreGive(s_stm_lock);
        client=reopen(&first);
    }
    if (now==800 && IS("no_selection")) {
        wifi_control_transport_lost();
        xSemaphoreTake(s_stm_lock,portMAX_DELAY);
        CHECK(!preview_select_locked(client,123,client->id,1,selected));
        xSemaphoreGive(s_stm_lock);
        client=reopen(&first);
    }
    const bool delayed=IS("queue49") || IS("queue50");
    if (delayed ? now==(IS("queue49") ? 801U : 800U) : select) {
        selected=(dp_plan_t){(dp_mode_t)mode,dir,lo,hi,inc};
        if (!IS("manual_850")) choose();
    }
    if (cutoff && now==cutoff && strncmp(test,"before_",7) && strncmp(test,"during_",7)) drop();
    if (now>=800 && now%40U==0) probe();
    if (preview_owner.live && now>850) {
        const uint64_t age=now-preview_owner.refreshed_at;
        xSemaphoreTake(s_stm_lock,portMAX_DELAY);
        CHECK(!preview_hold_locked(viewer,123,viewer->id,1,9));
        CHECK(!preview_hold_locked(client,123,client->id,2,request_no+1));
        CHECK(!preview_hold_locked(client,122,client->id,1,request_no+1));
        CHECK(!preview_hold_locked(client,123,client->id,1,request_no));
        CHECK(age==now-preview_owner.refreshed_at);
        if (IS("silent") || IS("expired")) {
            if (age==199) CHECK(preview_owner.live);
            if (age==200 && IS("expired"))
                CHECK(!preview_hold_locked(client,123,client->id,1,++request_no));
        } else if (age==(IS("limit") ? 199U : 100U)) {
            CHECK(preview_hold_locked(client,123,client->id,1,++request_no));
        }
        xSemaphoreGive(s_stm_lock);
    }
    if (IS("silent") && now>850 && now%50==0) ws_text(&first,"HELLO",NULL);
    if (!uart_awake) return;
    poll_uart();
    if (IS("rx_error") && now==990) {
        CHECK(stop_at==990 && !strcmp(preview_owner.loss,"transport_lost"));
        revoked();
    }
    if (IS("queue50") && now==850) {
        CHECK(!strcmp(preview_owner.loss,"queue_timeout"));
        revoked();
    }
    CHECK(!mock_lock_depth && !mock_write_count);
    if (now==1050 && (IS("expired") || IS("silent"))) {
        CHECK(!strcmp(preview_owner.loss,"hold_timeout"));
        revoked();
    }
    if (preview_owner.finished && now==2000) {
        client=reopen(&first);
        xSemaphoreTake(s_stm_lock,portMAX_DELAY);
        CHECK(!preview_select_locked(client,123,client->id,1,selected));
        CHECK(!preview_hold_locked(client,123,client->id,1,2));
        xSemaphoreGive(s_stm_lock);
    }
}

const char *pc_result(int proposal)
{
    CHECK(s_stm_startup.state==(IS("rx_error") ? STM_STARTUP_FAILED : STM_STARTUP_READY));
    CHECK(!mock_write_count && probes==35);
    CHECK(!cutoff || injected==1);
    CHECK(!preview_owner.live && !preview_owner.pending);
    CHECK(!preview_owner.used || preview_owner.finished || dp.phase==DP_IDLE);
    CHECK(preview_owner.finished==(dp.phase>=DP_PASS));
    if (revoked_at && dp.phase!=DP_IDLE)
        CHECK(stop_at && stop_at<=revoked_at+(!strncmp(scenario,"gap_",4) ? 20U : 1U));
    if (after_commit) CHECK(normal_frames>0);
    if (IS("close_ack_950") || IS("lost_tel_951")) CHECK(dp.phase==DP_UNCONFIRMED && stop_at==cutoff);
    if (dp.phase==DP_PASS) CHECK(!revoked_at && !dp.failure && dp.calculated && proposal==dp.expected);
    if (dp.phase==DP_ABORTED || dp.phase==DP_UNCONFIRMED) CHECK(dp.failure);
    printf("loss=%-4u stop=%-4u ",revoked_at,stop_at);
    first.free_ctx(first.sess_ctx);
    second.free_ctx(second.sess_ctx);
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
