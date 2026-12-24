/* 시험 요청과 허가는 s_stm_lock 안에서만 변경한다. */
static struct {
    uint32_t session, boot, selection;
    uint32_t invalid_through, closed[WS_MAX_CLIENTS];
    uint64_t queued_at_ms, refreshed_at_ms;
    dp_plan_t plan;
    bool used, pending, live, stop_requested, finished, retired;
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
    for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] && s_sessions[i]->id == id) preview_owner.closed[i] = id;
    }
    if (id && id==preview_owner.session) {
        preview_revoke_locked("owner_closed");
    }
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
    for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] == s && preview_owner.closed[i] != session &&
            s->id == session && request > s->last_request_id) return true;
    }
    return false;
}

/* Enqueue the selection. The UART task rechecks the plan and stopped sample. */
static bool preview_select_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                  uint32_t request, dp_plan_t plan)
{
    if (TMR_C41_SENSOR_ONLY || preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.plan = plan;
    preview_owner.boot = boot;
    preview_owner.session = session;
    preview_owner.selection = s->last_request_id = request;
    preview_owner.queued_at_ms = preview_owner.refreshed_at_ms = s->last_accepted_ms = now;
    return true;
}

static bool preview_permitted_locked(uint64_t now)
{
    if (!preview_owner.live) return false;
    if (!wifi_control_ready_locked() || s_boot_id != preview_owner.boot)
        preview_revoke_locked("not_ready");
    else if (now < preview_owner.refreshed_at_ms ||
             now - preview_owner.refreshed_at_ms >= WIFI_CONTROL_SOURCE_MS)
        preview_revoke_locked("hold_timeout");
    else if (preview_owner.pending && now - preview_owner.queued_at_ms >= WIFI_CONTROL_QUEUE_MS)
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
    preview_owner.refreshed_at_ms = s->last_accepted_ms = now;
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

/* A new offer every 50 ms. Permit an in-flight response to a recent offer.
 * Consuming an offer also retires all older offers for the same session.
 * These numbers limit replay and queue age. They are not authentication. */
typedef struct {
    uint32_t id, session, selection;
    uint64_t issued_ms;
} pv_offer_t;
enum { BENCH_TICKET_COUNT = 3 };
static pv_offer_t pv_offers[WS_MAX_CLIENTS][BENCH_TICKET_COUNT];
static uint32_t pv_next;

static uint32_t pv_issue_locked(size_t slot, uint32_t session, uint32_t selection, uint64_t now_ms)
{
    if (pv_next == UINT32_MAX) return 0;
    pv_offer_t *offers = pv_offers[slot];
    memmove(offers + 1, offers, (BENCH_TICKET_COUNT - 1) * sizeof(*offers));
    offers[0] = (pv_offer_t){++pv_next, session, selection, now_ms};
    return pv_next;
}

static bool pv_take_ticket_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    const uint64_t now_ms = wifi_control_now();
    for (size_t slot = 0; slot < WS_MAX_CLIENTS; ++slot) {
        if (s_sessions[slot] != session) continue;
        pv_offer_t *offers = pv_offers[slot];
        for (size_t i = 0; i < BENCH_TICKET_COUNT; ++i) {
            const pv_offer_t ticket = offers[i];
            if (ticket.id != msg->ticket || ticket.session != session->id ||
                ticket.selection != msg->selection) continue;
            if (now_ms < ticket.issued_ms ||
                now_ms - ticket.issued_ms >= WIFI_CONTROL_TICKET_VALID_MS) return false;
            memset(offers + i, 0, (BENCH_TICKET_COUNT - i) * sizeof(*offers));
            return true;
        }
    }
    return false;
}

static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    if (msg->op == PV_RELEASE) {
        return preview_release_locked(session, msg->boot, msg->session, msg->selection, msg->request);
    }
    if (!preview_session_locked(session, msg->boot, msg->session, msg->request) ||
        !pv_take_ticket_locked(session, msg)) return false;
    if (msg->op == PV_SELECT) {
        return preview_select_locked(session, msg->boot, msg->session, msg->request, msg->plan);
    }
    if (msg->plan.track_pair != preview_owner.plan.track_pair) return false;
    return preview_hold_locked(session, msg->boot, msg->session, msg->selection, msg->request);
}
