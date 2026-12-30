/* PC only. Feed each simulated STM32 response back through the ESP32 receiver. */
#include <drive_next_set.h>
#include <drive_next_set.h>
#include <drive_set_timing.h>
#include <drive_begin_rx.h>
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#if TMR_TRACK183_ENABLED
static void boundaries(void)
{
    const drive_begin_t begin = {
        .session = {DRIVE_OWNER_ROS2, 11, 22, 1}, .base = 100, .offer = 1,
        .surface = 'G', .config.mode = DRIVE_MODE_PI
    };
    const drive_feedback_history_t saved = {
        .last = {.report = {.session = begin.session, .accepted_seq = 1, .applied_seq = 1,
                            .state = DRIVE_REPLY_APPLIED},
                 .request_tx = 101, .reply_seq = 3, .kind = 'E'},
        .ack_seq = 2, .ack_received_ms = 21
    };
    const drive_timed_target_t goal = {
        .update = {begin.session, 2, {492, 500}}, .remaining_ms = 200
    };
    char wire[DRIVE_SET_BYTES + 1];
    drive_rx_set_t s;
    drive_feedback_history_t h = saved;
    drive_timed_target_t g = goal;
    assert(drive_format_next_set(wire, sizeof wire, &begin, &h, &g, 33, 82, 0) == DRIVE_SET_BYTES);
    assert(!strcmp(wire,
        "SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249\n"));
    assert(drive_decode_set(wire, DRIVE_SET_BYTES, &s));
    drive_feedback_frame_t ack = saved.last;
    ack.report.applied_seq = 0;
    ack.report.state = DRIVE_REPLY_ACCEPTED;
    ack.kind = 'A';
    ack.reply_seq = 2;
    drive_set_check_t check = drive_check_received_set(&begin, &ack, 118, &s, 82);
    assert(check.action == DRIVE_SET_ACCEPT && check.remaining_ms == 146);

    /* No line, including a stale buffer, may escape a rejected request. */
#define REJECT(change, wait, tick, size) do { \
        h = saved; g = goal; change; wire[0] = 'X'; \
        assert(!drive_format_next_set(wire, size, &begin, &h, &g, wait, tick, 0)); \
        assert(!wire[0]); \
    } while (0)
    REJECT(h.pending.tx = 102, 33, 82, sizeof wire);
    REJECT(h.ack_seq = 0, 33, 82, sizeof wire);
    REJECT(++h.last.report.session.session_id, 33, 82, sizeof wire);
    REJECT(h.last.report.state = DRIVE_REPLY_OUTPUT_OFF;
           h.last.report.end_reason = DRIVE_END_CANCEL, 33, 82, sizeof wire);
    REJECT(h.last.report.state = DRIVE_REPLY_STOPPED;
           h.last.report.end_reason = DRIVE_END_CANCEL, 33, 82, sizeof wire);
    REJECT(h.last.request_tx = 99, 33, 82, sizeof wire);
    REJECT(h.last.request_tx = begin.base + LINK44_COUNT - 1U, 33, 82, sizeof wire);
    REJECT(++g.update.session.esp_boot, 33, 82, sizeof wire);
    REJECT(g.update.target_seq = 1, 33, 82, sizeof wire);
    REJECT(g.update.target.left_cps = 8001, 33, 82, sizeof wire);
    REJECT(g.remaining_ms = 201, 33, 82, sizeof wire);
    REJECT(g.remaining_ms = 33, 33, 82, sizeof wire);
    REJECT((void)0, UINT64_MAX, 82, sizeof wire);
    REJECT((void)0, 33, 221, sizeof wire);
    REJECT((void)0, 33, 82, DRIVE_SET_BYTES);
#undef REJECT
    assert(!drive_format_next_set(NULL, 0, &begin, &saved, &goal, 0, 0, 0));
    assert(!drive_format_next_set(wire, sizeof wire, NULL, &saved, &goal, 0, 0, 0));
    assert(!drive_format_next_set(wire, sizeof wire, &begin, NULL, &goal, 0, 0, 0));
    assert(!drive_format_next_set(wire, sizeof wire, &begin, &saved, NULL, 0, 0, 0));

    h = saved;
    h.last.report.state = DRIVE_REPLY_STOPPED; /* Pause, no end reason. */
    h.last.request_tx = begin.base + LINK44_COUNT - 2U;
    h.ack_received_ms = UINT32_MAX - 19U;
    g = goal;
    g.remaining_ms = 167;
    g.update.target_seq = 4;
    assert(drive_format_next_set(wire, sizeof wire, &begin, &h, &g, 0, 42, 1) == DRIVE_SET_BYTES);
    assert(drive_decode_set(wire, DRIVE_SET_BYTES, &s));
    assert(s.hold_ms == 61 && s.tx == begin.base + LINK44_COUNT - 1U &&
           s.command.remaining_ms == 167 && s.command.update.target_seq == 4);
    assert(drive_format_next_set(wire, sizeof wire, &begin, &h, &g, 166, 42, UINT32_MAX));
    assert(drive_decode_set(wire, DRIVE_SET_BYTES, &s));
    assert(!s.hold_ms && s.command.remaining_ms == 1);
    assert(drive_format_next_set(wire, sizeof wire, &begin, &saved, &goal, 0, 220, 0));
    assert(drive_decode_set(wire, DRIVE_SET_BYTES, &s) && s.hold_ms == 199);
}

static void receive(const drive_begin_t *b, drive_feedback_history_t *h,
                    const drive_feedback_frame_t *f, uint32_t tick)
{
    char wire[LINK44_SIZE];
    int n = drive_format_feedback(wire, sizeof wire, b, f);
    assert(n > 0);
    drive_feedback_match_t match = drive_receive_feedback(b, h, wire, (size_t)n, tick);
    assert(match == (f->kind == 'A' ? DRIVE_MATCH_ACK : DRIVE_MATCH_EVENT));
}

/* One session starts with BEGIN, followed by target inputs on simulated clocks. */
static void replay(void)
{
    char wire[LINK44_SIZE];
    drive_rx_begin_t start = {0};
    drive_begin_t *b = &start.begin;
    drive_feedback_history_t h = {0};
    drive_feedback_frame_t ack = {0};
    uint32_t back = 0, previous = 0, budget = 0;
    while (fgets(wire, sizeof wire, stdin)) {
        if (wire[0] == 'B') {
            assert(drive_decode_begin(wire, strlen(wire), &start));
            assert(fgets(wire, sizeof wire, stdin) && sscanf(wire, "%" SCNu32, &back) == 1);
            previous = 0;
            budget = DRIVE_TARGET_VALID_MS;
            h = (drive_feedback_history_t){.pending = {b->base, start.crc}};
            ack = (drive_feedback_frame_t){
                .report.session = b->session, .request_tx = b->base,
                .request_crc = start.crc, .reply_seq = 1, .kind = 'A'
            };
            receive(b, &h, &ack, back);
            continue;
        }
        uint32_t send, now, seq, wait;
        int left, right;
        unsigned event;
        assert(sscanf(wire, "%" SCNu32 " %" SCNu32 " %" SCNu32 " %" SCNu32 " %d %d %u",
                      &send, &now, &seq, &wait, &left, &right, &event) == 7);
        assert(now >= previous && send >= h.ack_received_ms);
        const drive_timed_target_t target = {
            .update = {b->session, seq, {left, right}}, .remaining_ms = DRIVE_TARGET_VALID_MS
        };
        int n = drive_format_next_set(wire, sizeof wire, b, &h, &target, wait, send, 0);
        assert(n == DRIVE_SET_BYTES);
        drive_rx_set_t s;
        assert(drive_decode_set(wire, (size_t)n, &s));
        h.pending = (drive_request_ref_t){s.tx, s.crc};
        uint32_t elapsed = now - previous;
        drive_set_check_t result = drive_check_received_set(
            b, &ack, drive_remaining_ms(budget, elapsed), &s, elapsed);
        if (result.action == DRIVE_SET_EXPIRED) {
            printf("EXPIRED %s", wire);
            budget = 0;
            continue;
        }
        assert(result.action == DRIVE_SET_ACCEPT);
        printf("%u %s", (unsigned)result.remaining_ms, wire);
        previous = now;
        budget = result.remaining_ms;
        ack = (drive_feedback_frame_t){
            .report = {.session = b->session, .accepted_seq = s.command.update.target_seq,
                       .applied_seq = h.last.report.applied_seq, .state = DRIVE_REPLY_ACCEPTED},
            .request_tx = s.tx, .request_crc = s.crc, .reply_seq = h.last.reply_seq + 1U,
            .kind = 'A'
        };
        receive(b, &h, &ack, now + back);
        if (event) {
            drive_feedback_frame_t e = ack;
            e.kind = 'E';
            ++e.reply_seq;
            e.report.state = DRIVE_REPLY_APPLIED;
            e.report.applied_seq = e.report.accepted_seq;
            receive(b, &h, &e, now + back + 1U);
        }
        assert(h.ack_seq == ack.reply_seq && h.ack_received_ms == now + back && !h.pending.tx);
    }
    assert(feof(stdin) && !ferror(stdin));
}
#endif

int main(void)
{
#if TMR_TRACK183_ENABLED
    boundaries();
    replay();
#endif
    return 0;
}
