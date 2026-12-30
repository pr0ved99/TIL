/* PC only. The two input paths share one ESP owner. Readiness and TEL proof are simulated. */
#include <drive_owner.h>
#include <drive_owner.h>
#include <assert.h>

#if TMR_TRACK183_ENABLED
#include <drive_begin_rx.h>
#include <drive_end_rx.h>
#include <drive_next_set.h>

typedef struct {
    drive_begin_t begin;
    drive_feedback_history_t history;
} exchange_t;

static exchange_t opening(const drive_owner_state_t *s)
{
    const drive_pi_axis_t axis = {.launch_pm=150, .cap_pm=180, .ff_pm=150};
    const drive_begin_t b = {
        .session = s->session, .base = 100, .offer = 1, .surface = 'G',
        .config = {.mode=DRIVE_MODE_PI, .left=axis, .right=axis, .boost_ms=250}
    };
    char line[LINK44_SIZE];
    drive_rx_begin_t rx;
    int n = drive_format_begin(line, sizeof line, &b);
    assert(n > 0 && drive_decode_begin(line, (size_t)n, &rx));
    assert(drive_session_matches(&s->session, &rx.begin.session));
    return (exchange_t){.begin=rx.begin, .history.pending={b.base, rx.crc}};
}

/* Always use the stage-two encoder, decoder, request matching and ACK history. */
static void receive(drive_owner_state_t *s, exchange_t *x, char kind, uint32_t seq,
                    drive_reply_state_t state, drive_end_reason_t end)
{
    drive_feedback_history_t *h = &x->history;
    const drive_feedback_frame_t f = {
        .kind=kind, .reply_seq=h->last.reply_seq+1U,
        .request_tx=kind=='A' ? h->pending.tx : h->last.request_tx,
        .request_crc=kind=='A' ? h->pending.crc : h->last.request_crc,
        .report={x->begin.session, seq, seq, state, end}
    };
    char line[LINK44_SIZE];
    int n = drive_format_feedback(line, sizeof line, &x->begin, &f);
    assert(n > 0);
    const uint32_t now = 10U * f.reply_seq;
    const drive_feedback_match_t expected = kind=='A' ? DRIVE_MATCH_ACK : DRIVE_MATCH_EVENT;
    assert(drive_receive_feedback(&x->begin, h, line, (size_t)n, now) == expected);
    drive_owner_sync(s, h, NULL);
    assert(drive_receive_feedback(&x->begin, h, line, (size_t)n, now+1U) == DRIVE_MATCH_IGNORE);
}

static void target(drive_owner_state_t *s, exchange_t *x, uint32_t client, int16_t cps)
{
    drive_feedback_history_t *h = &x->history;
    const uint32_t seq = h->last.report.accepted_seq + 1U;
    const drive_timed_target_t t = {{s->session, seq, {cps, cps}}, 200};
    char line[LINK44_SIZE];
    drive_rx_set_t rx;
    assert(drive_owner_can_set(s, client, &t.update.session));
    int n = drive_format_next_set(line, sizeof line, &x->begin, h, &t, 0, h->ack_received_ms+1, 0);
    assert(n > 0 && drive_decode_set(line, (size_t)n, &rx));
    assert(rx.command.update.target.left_cps == cps && rx.command.update.target.right_cps == cps);
    h->pending = (drive_request_ref_t){rx.tx, rx.crc};
    receive(s, x, 'A', seq, DRIVE_REPLY_APPLIED, DRIVE_END_NONE);
}

static void handoff(drive_owner_t first, drive_owner_t second)
{
    drive_owner_state_t s = {0};
    wifi_control_owner_init(&s.slot, 11);
    assert(drive_owner_reserve(&s, first, 7, 22, true));
    const drive_session_id_t id = s.session;
    assert(id.owner == first && id.session_id == 1 && s.phase == DRIVE_OPENING);
    assert(!drive_owner_can_set(&s, 7, &id));
    assert(!drive_owner_reserve(&s, second, 8, 22, true));
    exchange_t x = opening(&s);
    drive_owner_sync(&s, &x.history, NULL);
    assert(s.phase == DRIVE_OPENING);
    receive(&s, &x, 'A', 0, DRIVE_REPLY_NONE, DRIVE_END_NONE);
    assert(s.phase == DRIVE_ACTIVE);
    assert(!drive_owner_reserve(&s, first, 8, 22, true));
    assert(!drive_owner_can_set(&s, 8, &id));
    assert(!drive_owner_can_set(&s, 7, NULL));
    drive_session_id_t stale[] = {id, id, id, id};
    stale[0].owner=second;
    ++stale[1].esp_boot;
    ++stale[2].stm_boot;
    ++stale[3].session_id;
    for (unsigned i=0; i<4; ++i) assert(!drive_owner_can_set(&s, 7, &stale[i]));
    target(&s, &x, 7, 300);
    target(&s, &x, 7, 0);
    receive(&s, &x, 'E', 2, DRIVE_REPLY_STOPPED, DRIVE_END_NONE);
    drive_owner_sync(&s, &x.history, &id);
    assert(s.phase == DRIVE_ACTIVE && !drive_owner_reserve(&s, second, 8, 22, true));
    target(&s, &x, 7, 500);

    drive_owner_close(&s);
    assert(s.phase == DRIVE_CLOSING && !s.slot.ws_session_id && !s.slot.control_id);
    assert(!drive_owner_can_set(&s, 7, &id) && drive_session_matches(&s.session, &id));
    assert(!drive_owner_reserve(&s, first, 7, 22, true));
    const drive_end_request_t end = {id, first == DRIVE_OWNER_BROWSER ?
                                        DRIVE_END_RELEASE : DRIVE_END_CANCEL};
    char line[LINK44_SIZE];
    drive_rx_end_t rx;
    int n = drive_format_end(line, sizeof line, &x.begin, 4, &end);
    assert(n > 0 && drive_decode_end(line, (size_t)n, &rx));
    x.history.pending = (drive_request_ref_t){rx.tx, rx.crc};
    receive(&s, &x, 'A', 3, DRIVE_REPLY_OUTPUT_OFF, end.reason);
    drive_owner_sync(&s, &x.history, &id);
    assert(s.phase == DRIVE_CLOSING && !drive_owner_reserve(&s, second, 8, 22, true));
    receive(&s, &x, 'E', 3, DRIVE_REPLY_STOPPED, end.reason);
    for (unsigned i=0; i<4; ++i) {
        drive_owner_sync(&s, &x.history, &stale[i]);
        assert(s.phase == DRIVE_CLOSING);
    }
    assert(!drive_owner_reserve(&s, second, 8, 22, true));
    drive_owner_sync(&s, &x.history, &id);
    assert(s.phase == DRIVE_IDLE && !s.session.session_id);
    assert(!drive_owner_reserve(&s, second, 8, 22, false));
    assert(drive_owner_reserve(&s, second, 8, 22, true));
    assert(s.session.session_id == 2);
    exchange_t y = opening(&s);
    receive(&s, &y, 'A', 0, DRIVE_REPLY_NONE, DRIVE_END_NONE);
    drive_owner_sync(&s, &x.history, &id); /* Delayed end from session one. */
    assert(!drive_owner_can_set(&s, 7, &s.session));
    assert(!drive_owner_can_set(&s, 7, &id) && !drive_owner_can_set(&s, 8, &id));
    target(&s, &y, 8, 497);
}

static void interruptions(void)
{
    drive_owner_state_t s = {0};
    wifi_control_owner_init(&s.slot, 11);
    assert(drive_owner_reserve(&s, DRIVE_OWNER_BROWSER, 7, 22, true));
    exchange_t x = opening(&s);
    drive_feedback_frame_t bad = {
        .kind='A', .reply_seq=1, .request_tx=x.begin.base,
        .request_crc=(uint16_t)(x.history.pending.crc ^ 1U), .report.session=s.session
    };
    char line[LINK44_SIZE];
    int n = drive_format_feedback(line, sizeof line, &x.begin, &bad);
    assert(n > 0);
    assert(drive_receive_feedback(&x.begin, &x.history, line, (size_t)n, 5) == DRIVE_MATCH_IGNORE);
    drive_owner_sync(&s, &x.history, NULL);
    assert(s.phase == DRIVE_OPENING);
    drive_owner_close(&s);
    drive_owner_close(&s);
    receive(&s, &x, 'A', 0, DRIVE_REPLY_NONE, DRIVE_END_NONE);
    assert(s.phase == DRIVE_CLOSING && !drive_owner_can_set(&s, 7, &s.session));
    assert(!drive_owner_reserve(&s, DRIVE_OWNER_ROS2, 8, 22, true));

    /* The STM may report a terminal reason without a local END request. */
    for (int reason=DRIVE_END_RELEASE; reason<=DRIVE_END_FAULT; ++reason) {
        drive_owner_state_t a = {0};
        wifi_control_owner_init(&a.slot, 11);
        assert(drive_owner_reserve(&a, DRIVE_OWNER_ROS2, 8, 22, true));
        const drive_session_id_t id = a.session;
        exchange_t y = opening(&a);
        receive(&a, &y, 'A', 0, DRIVE_REPLY_NONE, DRIVE_END_NONE);
        receive(&a, &y, 'E', 0, DRIVE_REPLY_OUTPUT_OFF, (drive_end_reason_t)reason);
        assert(a.phase == DRIVE_CLOSING && !drive_owner_can_set(&a, 8, &id));
        receive(&a, &y, 'E', 0, DRIVE_REPLY_STOPPED, (drive_end_reason_t)reason);
        assert(a.phase == DRIVE_CLOSING);
        drive_owner_sync(&a, &y.history, &id);
        assert(a.phase == DRIVE_IDLE);
    }
}

static void bounds(void)
{
    drive_owner_state_t s = {0};
    const drive_owner_t b = DRIVE_OWNER_BROWSER;
    assert(!drive_owner_reserve(NULL, b, 7, 22, true));
    assert(!drive_owner_reserve(&s, b, 7, 22, true));
    wifi_control_owner_init(&s.slot, 11);
    assert(!drive_owner_reserve(&s, b, 0, 22, true));
    assert(!drive_owner_reserve(&s, b, 7, 0, true));
    assert(!drive_owner_reserve(&s, DRIVE_OWNER_NONE, 7, 22, true));
    assert(!drive_owner_reserve(&s, (drive_owner_t)99, 7, 22, true));
    assert(!drive_owner_reserve(&s, b, 7, 22, false));
    drive_owner_close(&s);
    assert(s.phase == DRIVE_IDLE && s.slot.next_control_id == 1);
    s.slot.next_control_id = UINT32_MAX;
    assert(drive_owner_reserve(&s, b, 7, 22, true));
    const drive_session_id_t id = s.session;
    assert(id.session_id == UINT32_MAX);
    exchange_t x = opening(&s);
    receive(&s, &x, 'A', 0, DRIVE_REPLY_STOPPED, DRIVE_END_FAULT);
    assert(s.phase == DRIVE_CLOSING);
    drive_owner_sync(&s, &x.history, &id);
    assert(s.phase == DRIVE_IDLE && !drive_owner_reserve(&s, b, 7, 22, true));
}
#endif

int main(void)
{
#if TMR_TRACK183_ENABLED
    handoff(DRIVE_OWNER_BROWSER, DRIVE_OWNER_ROS2);
    handoff(DRIVE_OWNER_ROS2, DRIVE_OWNER_BROWSER);
    interruptions();
    bounds();
#endif
    return 0;
}
