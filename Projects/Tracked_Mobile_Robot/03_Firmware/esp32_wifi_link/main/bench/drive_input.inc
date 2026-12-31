/* A disabled browser axis has no settings in TX1. Give it minimum nonzero
 * wire limits and forbid every nonzero target for that axis at admission. */
static drive_pi_axis_t drive_axis(const track_control_plan_t *p, unsigned i)
{
    if (!p->sign[i]) return (drive_pi_axis_t){.launch_pm=1,.cap_pm=1,.ff_auto=true};
    bool custom = p->text[0] == 'W';
    bool automatic = !custom || p->ff_pm[i] == TRK_AUTO;
    return (drive_pi_axis_t){
        .launch_pm=p->launch[i], .cap_pm=p->cap[i],
        .kp_milli=custom ? p->axis_kp[i] : p->kp,
        .ki_milli=custom ? p->axis_ki[i] : p->ki,
        .ff_auto=automatic, .ff_pm=automatic ? 0U : p->ff_pm[i]
    };
}

/* Scope diagnostics to the connection that owns this BEGIN. Never publish a
 * ticket or raw payload. The history timestamp marks the decision. */
static void drive_note_set_locked(const wifi_ws_session_t *s, uint32_t q,
                                  uint64_t received, const char *rejected)
{
    const drive_begin_t *b = &s_dv1.begin;
    if (!s->id || s->id != s_dv1.stream.client || s_dv1.request.client ||
        !b->base || s_dv1.stream.bound_base != b->base || b->session.esp_boot != s_boot_id) return;
    history183_item_t *item = history183_next_locked();
    int n = snprintf(item->text, sizeof item->text,
        "WSSET,%" PRIu32 ",%" PRIu32 ",%c,%" PRIu32 ",%" PRIu32
        ",%" PRIu32 ",%" PRIu64 ",%" PRIu32 ",%s",
        b->session.stm_boot,b->base,s->ros ? 'R' : 'B',b->session.session_id,
        s->id,q,received,rejected ? 0U : s_dv1.stream.seq,rejected ? rejected : "accepted");
    if (n <= 0 || (size_t)n >= sizeof item->text) strcpy(item->text,"X,wsset");
}

/* NULL means the new target has been queued. A rejection never renews the lease. */
static const char *drive_set_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    if (!preview_session_locked(s,m->boot,m->session,m->request)) return "session";
    const drive_owner_t source = s->ros ? DRIVE_OWNER_ROS2 : DRIVE_OWNER_BROWSER;
    const uint64_t now = wifi_control_now();
    if (s->ros != m->has_age) return "age_field";
    if (s_dv1.stream.client != s->id || m->selection != s_dv1.stream.selection ||
        s_dv1.begin.session.owner != source ||
        !drive_owner_can_set(&s_dv1.owner,s->id,&s_dv1.begin.session)) return "owner";
    if (now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS) return "source_timeout";
    if (!dry44_inputs_locked(now)) return "inputs";
    if (!pv_take_ticket_locked(s,m)) return "ticket";
    for (unsigned i=0; i<2; ++i) {
        if (s->ros && (m->cps[i] < -500 || m->cps[i] > 500)) return "range";
        int sign = s_dv1.stream.plan.sign[i];
        if (m->cps[i] && (!sign || (!s->ros && sign*m->cps[i] < 0))) return "direction";
    }
    s_dv1.stream.target = (drive_timed_target_t){
        .update={.session=s_dv1.begin.session,.target_seq=++s_dv1.stream.seq,
                 .target={m->cps[0],m->cps[1]}},
        .remaining_ms=DRIVE_TARGET_VALID_MS - m->age_ms
    };
    s_dv1.stream.issued = s->issued;
    s_dv1.stream.received = now;
    s_dv1.stream.queued = true;
    s->last_request_id = m->request;
    s->last_accepted_ms = now;
    return NULL;
}

static bool drive_input_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    if (!preview_session_locked(s,m->boot,m->session,m->request)) return false;
    const drive_owner_t source = s->ros ? DRIVE_OWNER_ROS2 : DRIVE_OWNER_BROWSER;
    const uint64_t now = wifi_control_now();
    if (m->op == PV_RELEASE) {
        if (m->selection != s_dv1.stream.selection) return false;
        s_dv1.stream.queued = false;
        s_dv1.stream.release = true;
        if (s_dv1.request.client || s_dv1.owner.phase == DRIVE_OPENING)
            drive_abort_locked(0,"early_release");
        else if (s_dv1.owner.phase == DRIVE_ACTIVE)
            drive_owner_close(&s_dv1.owner);
    } else if (m->op == PV_LINK) {
        const track_control_plan_t *p = &m->plan.track;
        if (p->mode != 'I' || m->request != 1U || !pv_take_ticket_locked(s,m)) return false;
        if (s->ros && (strncmp(p->text,"WGI",3) || !p->sign[0] || !p->sign[1])) return false;
        const bool automatic = p->text[0] != 'W' || p->i_minus_pm == TRK_AUTO;
        drive_start_config_t cfg = {
            .mode=DRIVE_MODE_PI, .left=drive_axis(p,0), .right=drive_axis(p,1),
            .boost_ms=p->boost_ms, .time_limit_s=p->seconds, .auto_i_limits=automatic,
            .i_minus_pm=automatic ? 0 : p->i_minus_pm, .i_plus_pm=automatic ? 0 : p->i_plus_pm
        };
        if (!drive_queue_begin_locked(source,s->id,true,p->text[1],&cfg)) return false;
        memset(&s_dv1.stream,0,sizeof s_dv1.stream);
        s_dv1.stream.client = s->id;
        s_dv1.stream.selection = m->request;
        s_dv1.stream.plan = *p;
        s_dv1.stream.received = now;
        s_dv1.failure = NULL;
    } else return false;
    s->last_request_id = m->request;
    s->last_accepted_ms = now;
    return true;
}
