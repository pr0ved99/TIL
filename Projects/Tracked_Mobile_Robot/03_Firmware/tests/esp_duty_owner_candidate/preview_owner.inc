/* Candidate. Only the UART task owns dp and sequence numbers. All access to
 * preview_owner, including from HTTP session cleanup, uses s_stm_lock.
 * No pointer into an HTTP session survives an unlock. */
#if WIFI_UART_PARTIAL_TEST_MODE != 0U
#error "Preview and partial UART/watchdog diagnostics cannot share UART1"
#endif

static struct {
    uint32_t session, boot, selection;
    uint32_t invalid_through, closed[WS_MAX_CLIENTS];
    uint64_t queued_at, refreshed_at;
    dp_plan_t plan;
    bool used, pending, live, stop_requested, finished;
    const char *loss;
} preview_owner;

static void preview_revoke_locked(const char *reason)
{
    if (!preview_owner.live) return;
    preview_owner.live = false;
    preview_owner.pending = false;
    preview_owner.loss = reason;
}

/* A failed response can call closed(id) before the server frees the slot. */
static void preview_closed_locked(uint32_t id)
{
    for (size_t i=0; i<WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] && s_sessions[i]->id == id) preview_owner.closed[i] = id;
    }
    if (id == preview_owner.session) preview_revoke_locked("owner_closed");
}

static void preview_transport_lost_locked(void)
{
    preview_owner.invalid_through = s_wifi_ws_next_session_id;
    preview_revoke_locked("transport_lost");
}

static bool preview_session_locked(const wifi_ws_session_t *s, uint32_t boot,
                                   uint32_t session, uint32_t request)
{
    if (!s || !session || boot != s_boot_id || session <= preview_owner.invalid_through ||
        !wifi_control_ready_locked()) return false;
    for (size_t i=0; i<WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] == s && preview_owner.closed[i] != session &&
            s->id == session && request > s->last_request_id) return true;
    }
    return false;
}

/* PC injects explicit selection and hold events here. Neither HELLO nor
 * socket activity is permission. dp_begin validates the copied plan and TEL. */
static bool preview_select_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                  uint32_t request, dp_plan_t plan)
{
    if (preview_owner.used || !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.plan = plan;
    preview_owner.boot = boot;
    preview_owner.session = session;
    preview_owner.selection = s->last_request_id = request;
    preview_owner.queued_at = preview_owner.refreshed_at = s->last_accepted_ms = now;
    return true;
}

static bool preview_permitted_locked(uint64_t now)
{
    if (!preview_owner.live) return false;
    if (!wifi_control_ready_locked() || s_boot_id != preview_owner.boot)
        preview_revoke_locked("not_ready");
    else if (now < preview_owner.refreshed_at ||
             now - preview_owner.refreshed_at >= WIFI_CONTROL_SOURCE_MS)
        preview_revoke_locked("hold_timeout");
    else if (preview_owner.pending && now - preview_owner.queued_at >= WIFI_CONTROL_QUEUE_MS)
        preview_revoke_locked("queue_timeout");
    return preview_owner.live;
}

static bool preview_hold_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                uint32_t selection, uint32_t request)
{
    const uint64_t now = wifi_control_now();
    if (!preview_permitted_locked(now) || session != preview_owner.session ||
        selection != preview_owner.selection ||
        !preview_session_locked(s, boot, session, request)) return false;
    s->last_request_id = request;
    preview_owner.refreshed_at = s->last_accepted_ms = now;
    return true;
}

static bool preview_release_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                   uint32_t selection, uint32_t request)
{
    if (!preview_owner.live || session != preview_owner.session ||
        selection != preview_owner.selection ||
        !preview_session_locked(s, boot, session, request)) return false;
    s->last_request_id = request;
    s->last_accepted_ms = wifi_control_now();
    preview_revoke_locked("released");
    return true;
}

/* Existing DISARM bypasses ownership. ACCEPTED only means queued locally. */
static const char *preview_command_locked(wifi_ws_session_t *s, wifi_command_request_t *r)
{
    if (r->type != WIFI_COMMAND_DISARM) return "PREVIEW_ONLY";
    if (preview_owner.finished) return "PREVIEW_CLOSED";
    r->ws_session_id = s->id;
    s->last_request_id = r->request_id;
    s->last_accepted_ms = r->accepted_ms = wifi_control_now();
    preview_owner.used = preview_owner.stop_requested = true;
    preview_revoke_locked("manual_stop");
    return NULL;
}
