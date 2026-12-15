/* PC candidate for preview-only /ws. Session, lease and tickets use
 * s_stm_lock. The HTTP task reads a publication, never UART task state. */
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
    dp_plan_t plan;
} pv_message_t;

static struct {
    dp_phase_t phase;
    int proposed;
    const char *reason;
} pv_public;

/* Called at the end of a UART decision with s_stm_lock already held. */
static void pv_publish_locked(void)
{
    pv_public.phase = dp.phase;
    pv_public.proposed = dp.phase == DP_PASS ? dp.expected : 0;
    pv_public.reason = dp.failure;
}

static bool pv_take(const char **p, const char *literal)
{
    size_t n = strlen(literal);
    if (strncmp(*p, literal, n)) return false;
    *p += n;
    return true;
}

static bool pv_number(const char **p, const char *name, uint32_t *v)
{
    if (!pv_take(p, name) || (**p == '0' && (*p)[1] >= '0' && (*p)[1] <= '9')) return false;
    return wifi_command_parse_u32(p, v);
}

static bool pv_parse(const uint8_t *data, size_t n, pv_message_t *out)
{
    if (!data || !out || !n || n > WIFI_COMMAND_MAX_FRAME_SIZE) return false;
    for (size_t i=0; i<n; ++i)
        if (data[i] < 0x21 || data[i] > 0x7e) return false;
    char text[WIFI_COMMAND_MAX_FRAME_SIZE+1];
    memcpy(text,data,n);
    text[n]=0;
    const char *p=text;
    pv_message_t msg={0};
    if (pv_take(&p,"PV,SELECT")) msg.op=PV_SELECT;
    else if (pv_take(&p,"PV,HOLD")) msg.op=PV_HOLD;
    else if (pv_take(&p,"PV,RELEASE")) msg.op=PV_RELEASE;
    else return false;
    if (!pv_number(&p,",b=",&msg.boot) || !pv_number(&p,",s=",&msg.session) ||
        !pv_number(&p,",q=",&msg.request) || !msg.request || !msg.session) return false;
    if (msg.op != PV_RELEASE && (!pv_number(&p,",k=",&msg.ticket) || !msg.ticket)) return false;
    if (msg.op == PV_SELECT) {
        if (pv_take(&p,",m=UP")) msg.plan.mode=DP_UP;
        else if (pv_take(&p,",m=DOWN")) msg.plan.mode=DP_DOWN;
        else if (pv_take(&p,",m=RESTART")) msg.plan.mode=DP_RESTART;
        else return false;
        if (pv_take(&p,",d=F")) msg.plan.direction=1;
        else if (pv_take(&p,",d=R")) msg.plan.direction=-1;
        else return false;
        uint32_t lo,hi,step;
        if (!pv_number(&p,",lo=",&lo) || !pv_number(&p,",hi=",&hi) ||
            !pv_number(&p,",step=",&step) || !lo || lo>hi || hi>150 ||
            !step || step>1000 || (hi-lo)%step) return false;
        msg.plan.low=(uint16_t)lo;
        msg.plan.high=(uint16_t)hi;
        msg.plan.step=(uint16_t)step;
    } else if (!pv_number(&p,",sel=",&msg.selection) || !msg.selection) return false;
    if (*p) return false;
    *out=msg;
    return true;
}

/* A new offer every 50 ms. Permit an in-flight response to a recent offer.
 * Consuming an offer also retires all older offers for the same session.
 * These numbers limit replay and queue age. They are not authentication. */
typedef struct {
    uint32_t id, session, selection;
    uint64_t issued;
} pv_offer_t;
static pv_offer_t pv_offers[WS_MAX_CLIENTS][3];
static uint32_t pv_next;

static uint32_t pv_issue_locked(size_t slot, uint32_t session, uint32_t selection, uint64_t now)
{
    if (pv_next == UINT32_MAX) return 0;
    pv_offer_t *offers=pv_offers[slot];
    memmove(offers+1,offers,2*sizeof(*offers));
    offers[0]=(pv_offer_t){++pv_next,session,selection,now};
    return pv_next;
}

static bool pv_take_ticket_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    const uint64_t now=wifi_control_now();
    for (size_t slot=0; slot<WS_MAX_CLIENTS; ++slot) {
        if (s_sessions[slot] != s) continue;
        pv_offer_t *offers=pv_offers[slot];
        for (size_t i=0; i<3; ++i) {
            const pv_offer_t t=offers[i];
            if (t.id != m->ticket || t.session != s->id || t.selection != m->selection) continue;
            if (now<t.issued || now-t.issued>=WIFI_CONTROL_TICKET_VALID_MS) return false;
            memset(offers+i,0,(3-i)*sizeof(*offers));
            return true;
        }
    }
    return false;
}

static bool pv_admit_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    if (m->op==PV_RELEASE)
        return preview_release_locked(s,m->boot,m->session,m->selection,m->request);
    if (!preview_session_locked(s,m->boot,m->session,m->request) ||
        !pv_take_ticket_locked(s,m)) return false;
    if (m->op==PV_SELECT)
        return preview_select_locked(s,m->boot,m->session,m->request,m->plan);
    return preview_hold_locked(s,m->boot,m->session,m->selection,m->request);
}

static esp_err_t pv_receive(httpd_req_t *req, wifi_ws_session_t *s, const uint8_t *data, size_t n)
{
    pv_message_t m={0};
    const bool parsed=pv_parse(data,n,&m);
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    const bool accepted=parsed && pv_admit_locked(s,&m);
    if (!accepted) preview_closed_locked(s->id);
    xSemaphoreGive(s_stm_lock);
    char buf[160];
    const int len=snprintf(buf,sizeof buf,
        "{\"kind\":\"pv_ack\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"q\":%" PRIu32 ",\"accepted\":%s}",s_boot_id,s->id,m.request,accepted?"true":"false");
    esp_err_t status=ESP_FAIL;
    if (len>0 && (size_t)len<sizeof buf) {
        httpd_ws_frame_t frame={.type=HTTPD_WS_TYPE_TEXT,.payload=(uint8_t *)buf,.len=(size_t)len};
        status=httpd_ws_send_frame(req,&frame);
    }
    if (status!=ESP_OK) wifi_control_closed(s->id);
    return status;
}

/* A queued selection can be revoked before UART sees it, with no stop sent.
 * Keep that outcome separate from an acknowledged stop. */
static int pv_snapshot(wifi_ws_session_t *s, char *dst, size_t size)
{
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    const uint64_t now=wifi_control_now();
    const stm_telemetry_t *t=&s_stm_telemetry;
    const bool fresh=t->valid && now>=t->rx_ms && now-t->rx_ms<WIFI_CONTROL_TEL_MS;
    const bool ready=fresh && t->encoder_valid && dp_zero(t) && !strcmp(t->state,"DISARMED");
    const char *phase="WAIT";
    uint32_t ticket=0;
    if (preview_owner.finished) {
        phase=pv_public.phase==DP_PASS ? "PASS" :
              pv_public.phase==DP_ABORTED ? "ABORTED" : "UNCONFIRMED";
    } else if (preview_owner.used) {
        phase=pv_public.phase==DP_IDLE && !preview_owner.live &&
              !preview_owner.stop_requested ? "CANCELLED" :
              (!preview_owner.live || pv_public.phase>=DP_STOP ? "STOPPING" : "RUNNING");
    } else if (ready && wifi_control_ready_locked()) phase="READY";

    for (size_t i=0; i<WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i]!=s || s->id<=preview_owner.invalid_through ||
            s->id==preview_owner.closed[i]) continue;
        if (!strcmp(phase,"READY") || (preview_owner.live && preview_owner.session==s->id))
            ticket=pv_issue_locked(i,s->id,preview_owner.selection,now);
        break;
    }
    const char *reason=pv_public.reason ? pv_public.reason :
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
        ",\"phase\":\"%s\",\"proposed\":%d,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,phase,
        pv_public.proposed,reason,fresh?"true":"false",t->left_pwm,t->right_pwm);
    xSemaphoreGive(s_stm_lock);
    return len>0 && (size_t)len<size ? len : -1;
}
