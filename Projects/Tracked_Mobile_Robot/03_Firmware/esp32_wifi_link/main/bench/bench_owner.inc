/* 시험 요청과 허가는 s_stm_lock 안에서만 변경한다. */
static struct {
    uint32_t session, boot, selection;
    uint32_t invalid_through, closed[WS_MAX_CLIENTS];
    uint64_t queued_at_ms, refreshed_at_ms;
    dp_plan_t plan;
    bool used, pending, live, stop_requested, finished, retired;
    bool dry44;
    unsigned echoes;
#if TMR_TRACK183_ENABLED
    bool adjustable;
#elif TMR_MANUAL_ENABLED
    unsigned manual_pct;
#endif
    const char *loss;
} preview_owner;

static void preview_revoke_locked(const char *reason)
{
    if (!preview_owner.live) return;
    preview_owner.live = false;
    preview_owner.pending = false;
    preview_owner.loss = reason;
}

#if TMR_TRACK183_ENABLED
#include "../drive_owner.h"
#include "../../../shared/drive_next_set.h"

static struct {
    drive_owner_state_t owner;
    drive_begin_t begin;
    drive_feedback_history_t history;
    uint32_t peer_boot;  /* Only a verified DV1 peer may set this. TRK183 MATCH is insufficient. */
    struct {
        drive_begin_t begin;
        drive_owner_t owner;
        uint32_t client;  /* zero means no request */
        uint64_t queued_at;
    } request;
    uint64_t sent_at;
    struct {
        uint32_t client, selection, seq, tick, first, bound_base;
        uint64_t issued, received, end_at;
        int64_t left, right;
        track_control_plan_t plan;
        drive_timed_target_t target;
        unsigned quiet;
        bool queued, release, complete, armed;
    } stream;
    const char *failure;
} s_dv1;

static inline bool drive_queue_begin_locked(drive_owner_t owner, uint32_t client,
                                            bool ready, char surface,
                                            const drive_start_config_t *config);
static void drive_abort_locked(uint32_t browser, const char *reason);
#endif

/* A failed response can call closed(id) before the server frees the slot. */
static void preview_closed_locked(uint32_t id)
{
#if TMR_TRACK183_ENABLED
    if (id) drive_abort_locked(id == s_dv1.stream.client ? 0 : id, "owner_closed");
#endif
    for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] && s_sessions[i]->id == id) preview_owner.closed[i] = id;
    }
    if (id && id==preview_owner.session) {
        preview_revoke_locked("owner_closed");
    }
}

static void preview_transport_lost_locked(void)
{
#if TMR_TRACK183_ENABLED
    drive_abort_locked(0, "transport_lost");
#endif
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

/* Only the selected build's admission conditions are compiled. */
static bool dry44_inputs_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    const stm_k1_t *k = &s_stm_k1;
#if TMR_DRIVE_LINK_ENABLED
    if (!wifi_control_ready_locked() || pair41.restart || !t->valid || now < t->rx_ms ||
        now - t->rx_ms >= WIFI_CONTROL_TEL_MS || !t->encoder_valid ||
        t->t_ms - t->encoder_t_ms > 20U || t->vx_mmps || t->w_mradps ||
        !k->valid || !k->reason || !k->state || strcmp(k->state, "BOTH_HIGH") ||
        !air48_voltage(k->j7_uv, k->j8_uv) || now < k->received_ms ||
        now - k->received_ms >= K1_FRESH_MS ||
        (t->t_ms - k->ms >= K1_FRESH_MS && k->ms - t->t_ms >= K1_FRESH_MS)) return false;
    if (!strcmp(t->state, "DISARMED"))
        return !t->encoder_arm_valid && !t->left_pwm && !t->right_pwm &&
            !t->left_cps && !t->right_cps;
#if TMR_TRACK183_ENABLED
    if (s_dv1.owner.phase == DRIVE_ACTIVE || s_dv1.owner.phase == DRIVE_OPENING)
        return !strcmp(t->state,"ARMED") && t->encoder_arm_valid &&
               t->encoder_arm_seq == s_dv1.begin.base + 1U;
#endif
    return preview_owner.live && !preview_owner.pending && !strcmp(t->state, "ARMED");
#else
    return TMR_C41_SENSOR_ONLY && wifi_control_ready_locked() && !pair41.restart &&
        t->valid && now >= t->rx_ms && now - t->rx_ms < WIFI_CONTROL_TEL_MS &&
        !strcmp(t->state, "FAULT") && !strcmp(t->reason, "ESTOP_ACTIVE") &&
        t->encoder_valid && !t->encoder_arm_valid && t->t_ms - t->encoder_t_ms <= 20U &&
        !t->vx_mmps && !t->w_mradps && !t->left_pwm && !t->right_pwm &&
        !t->left_cps && !t->right_cps && k->valid && k->state &&
        !strcmp(k->state, "BOTH_LOW") && k->j7_uv <= 60000U && k->j8_uv <= 60000U &&
        now >= k->received_ms && now - k->received_ms < K1_FRESH_MS &&
        (t->t_ms - k->ms < K1_FRESH_MS || k->ms - t->t_ms < K1_FRESH_MS);
#endif
}

/* Selection remains visible between S41 offers. Only ready permits DS1. */
static bool dry44_paired_locked(uint64_t now)
{
    return dry44_inputs_locked(now) && pair41.state && !strcmp(pair41.state, "MATCH") &&
        pair41.stm && pair41.round && (pair41.waiting || pair41.queued) &&
        now >= pair41.received && now - pair41.received < SENSOR41_ECHO;
}

static bool dry44_ready_locked(uint64_t now)
{
    return dry44_paired_locked(now) && pair41.waiting && !pair41.queued &&
        now - pair41.received < SENSOR41_WAIT;
}

#if TMR_TRACK183_ENABLED
static inline int drive_prepare_begin_locked(char *out, size_t size, drive_begin_t begin,
                                             drive_owner_t owner, uint32_t client, uint64_t deadline)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    drive_owner_state_t next = s_dv1.owner;
    const bool ready = s_dv1.peer_boot == pair41.stm && !preview_owner.used &&
                       next.slot.boot_id == s_boot_id &&
                       dry44_ready_locked(wifi_control_now());
    if (!drive_owner_reserve(&next, owner, client, pair41.stm, ready)) return 0;

    begin.session = next.session;
    begin.offer = pair41.round;
    const int n = drive_format_begin(out, size, &begin);
    if (!n) return 0;
    const drive_rx_frame_t frame = drive_check_frame(out, (size_t)n);
    if (frame.kind != DRIVE_RX_BEGIN || wifi_control_now() >= deadline) {
        out[0] = '\0';
        return 0;
    }

    s_dv1.owner = next;
    s_dv1.begin = begin;
    s_dv1.stream.bound_base = begin.base;
    s_dv1.history = (drive_feedback_history_t){.pending = {begin.base, frame.crc}};
    return n;
}
#endif

static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
#if TMR_TRACK183_ENABLED
    if (s_dv1.request.client || s_dv1.owner.phase != DRIVE_IDLE) return false;
#endif
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.dry44 = diagnostic;
#if TMR_MANUAL_ENABLED && !TMR_TRACK183_ENABLED
    preview_owner.manual_pct = G181_MIN;
#endif
    preview_owner.plan = plan;
    preview_owner.boot = boot;
    preview_owner.session = session;
    preview_owner.selection = s->last_request_id = request;
    preview_owner.queued_at_ms = preview_owner.refreshed_at_ms = s->last_accepted_ms = now;
    return true;
}

static bool preview_select_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                  uint32_t request, dp_plan_t plan)
{
    if (TMR_C41_SENSOR_ONLY) return false;
    return preview_queue_locked(s, boot, session, request, plan, false);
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
#if TMR_TRACK183_ENABLED
    drive_abort_locked(0, "manual_stop");
#endif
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
#if TMR_TRACK183_ENABLED
            session->issued = ticket.issued_ms;
#endif
            memset(offers + i, 0, (BENCH_TICKET_COUNT - i) * sizeof(*offers));
            return true;
        }
    }
    return false;
}

#if TMR_TRACK183_ENABLED
#include "drive_input.inc"
#endif

static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    const bool ordered = !TMR_DRIVE_LINK_ENABLED || msg->op == PV_RELEASE ||
        (session->last_request_id != UINT32_MAX && msg->request == session->last_request_id + 1U);
#if TMR_TRACK183_ENABLED
    if (msg->dv1 && msg->op == PV_HOLD) {
        const char *rejected = ordered ? drive_set_locked(session,msg) : "sequence";
        drive_note_set_locked(session,msg->request,msg->ws_rx_ms,rejected);
        return !rejected;
    }
#endif
    if (!ordered) return false;
#if TMR_TRACK183_ENABLED
    if (msg->dv1 || (msg->op == PV_RELEASE && s_dv1.stream.client == session->id))
        return drive_input_locked(session, msg);
    if (session->ros) return false;
#endif
    if (msg->op == PV_RELEASE) {
        return preview_release_locked(session, msg->boot, msg->session, msg->selection, msg->request);
    }
    if (!preview_session_locked(session, msg->boot, msg->session, msg->request) ||
        !pv_take_ticket_locked(session, msg)) return false;
    if (msg->op == PV_LINK) {
        return dry44_ready_locked(wifi_control_now()) && link44_tag(msg->plan.air.tag) &&
            preview_queue_locked(session, msg->boot, msg->session, msg->request, msg->plan, true);
    }
    if (msg->op == PV_SELECT) {
        return preview_select_locked(session, msg->boot, msg->session, msg->request, msg->plan);
    }
    if (msg->plan.track_pair != preview_owner.plan.track_pair) return false;
#if TMR_TRACK183_ENABLED
    const bool changed=strcmp(preview_owner.plan.track.text,msg->plan.track.text)!=0;
    if (changed && (!preview_owner.adjustable || !dry44_inputs_locked(wifi_control_now()) ||
                    !trk_change_ok(&preview_owner.plan.track,&msg->plan.track))) return false;
#elif TMR_MANUAL_ENABLED
    /* A new click is valid only after TEL has shown the previous setting.
     * Never accumulate a sequence of increases while the operator waits. */
    if (msg->pct != preview_owner.manual_pct) {
        const int pm = (int)preview_owner.manual_pct * 10;
        if (msg->pct + 1U < preview_owner.manual_pct || msg->pct > preview_owner.manual_pct + 1U ||
            s_stm_telemetry.left_pwm != manual_left_pm(pm) || s_stm_telemetry.right_pwm != -pm ||
            !dry44_inputs_locked(wifi_control_now())) return false;
    }
#endif
    if (!preview_hold_locked(session, msg->boot, msg->session, msg->selection, msg->request))
        return false;
#if TMR_TRACK183_ENABLED
    if (changed) {
        preview_owner.plan.track=msg->plan.track;
        preview_owner.adjustable=false;
    }
#elif TMR_MANUAL_ENABLED
    preview_owner.manual_pct = msg->pct;
#endif
    return true;
}
