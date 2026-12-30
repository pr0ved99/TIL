/* PC only. No UART, motor control or hardware clock. */
#include <drive_set_timing.h>
#include <drive_set_timing.h>
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#if TMR_TRACK183_ENABLED
static const drive_begin_t start = {
    .session = {DRIVE_OWNER_ROS2, 11, 22, 1},
    .base = 100, .offer = 1, .surface = 'G', .config.mode = DRIVE_MODE_PI
};

static void expect(const drive_begin_t *begin, const drive_feedback_frame_t *ack,
                   uint32_t left, const drive_rx_set_t *set, uint64_t upper,
                   drive_set_action_t action, uint16_t remaining)
{
    const drive_set_check_t got = drive_check_received_set(begin, ack, left, set, upper);
    assert(got.action == action && got.remaining_ms == remaining);
}

static void boundaries(void)
{
    const char line[] =
        "SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249\n";
    drive_rx_set_t s;
    assert(drive_decode_set(line, sizeof line - 1U, &s));
    drive_feedback_frame_t a = {
        .report = {.session = start.session, .accepted_seq = 1, .state = DRIVE_REPLY_ACCEPTED},
        .request_tx = 101, .reply_seq = 2, .kind = 'A'
    };
    expect(&start, &a, 1, &s, 82, DRIVE_SET_ACCEPT, 146);
    expect(&start, &a, 0, &s, 82, DRIVE_SET_EXPIRED, 0);
    expect(&start, &a, 201, &s, 82, DRIVE_SET_EXPIRED, 0);
    expect(NULL, NULL, 0, NULL, UINT64_MAX, DRIVE_SET_EXPIRED, 0);
    expect(&start, &a, 1, NULL, 82, DRIVE_SET_IGNORE, 0);
    expect(&start, NULL, 1, &s, 82, DRIVE_SET_IGNORE, 0);
    expect(NULL, &a, 1, &s, 82, DRIVE_SET_IGNORE, 0);
    expect(&start, &a, 1, &s, 60, DRIVE_SET_IGNORE, 0);
    expect(&start, &a, 1, &s, 61, DRIVE_SET_ACCEPT, 167);
    expect(&start, &a, 1, &s, 227, DRIVE_SET_ACCEPT, 1);
    expect(&start, &a, 1, &s, 228, DRIVE_SET_IGNORE, 0);
    expect(&start, &a, 1, &s, UINT64_MAX, DRIVE_SET_IGNORE, 0);
    expect(&start, &a, 1, &s, (UINT64_C(1) << 32) + 82, DRIVE_SET_IGNORE, 0);
    s.hold_ms = 200;
    expect(&start, &a, 1, &s, 201, DRIVE_SET_IGNORE, 0);
    s.hold_ms = 0;
    expect(&start, &a, 1, &s, 82, DRIVE_SET_ACCEPT, 85);
    s.hold_ms = 61;

    /* Every bad reference must preserve a live deadline and respect an expired one. */
    const drive_feedback_frame_t valid_ack = a;
    const drive_rx_set_t valid_set = s;
#define REJECT(change) do { \
        a = valid_ack; s = valid_set; change; \
        expect(&start, &a, 1, &s, 82, DRIVE_SET_IGNORE, 0); \
        expect(&start, &a, 0, &s, 82, DRIVE_SET_EXPIRED, 0); \
    } while (0)
    REJECT(a.kind = 'E');
    REJECT(a.report.session.owner = DRIVE_OWNER_BROWSER);
    REJECT(++a.report.session.esp_boot);
    REJECT(++a.report.session.stm_boot);
    REJECT(++a.report.session.session_id);
    REJECT(a.report.state = DRIVE_REPLY_STOPPED; a.report.end_reason = DRIVE_END_CANCEL);
    REJECT(++s.command.update.session.session_id);
    REJECT(++s.ack_seq);
    REJECT(++s.tx);
    REJECT(--s.tx);
    REJECT(--s.command.update.target_seq);
    REJECT(a.request_tx = 99; s.tx = 100);
    REJECT(a.request_tx = 100; s.tx = 101);
    REJECT(a.reply_seq = s.ack_seq = 1);
    REJECT(a.reply_seq = s.ack_seq = 0);
    REJECT(a.report.accepted_seq = 0; a.report.state = DRIVE_REPLY_NONE);
#undef REJECT

    drive_begin_t b = start;
    b.base = UINT32_MAX - (LINK44_SPAN - 1U);
    a = valid_ack;
    s = valid_set;
    a.request_tx = b.base + LINK44_COUNT - 2U;
    s.tx = a.request_tx + 1U;
    expect(&b, &a, 1, &s, 82, DRIVE_SET_ACCEPT, 146);
    ++a.request_tx;
    ++s.tx;
    expect(&b, &a, 1, &s, 82, DRIVE_SET_IGNORE, 0);  /* DISARM reserved. */
}

/* Each row gives the STM decision time, a mock E flag, and an actual DV1 SET. */
static void replay(void)
{
    drive_begin_t b = start;
    drive_feedback_frame_t ack = {0};
    uint32_t reply = 0, previous = 0, applied = 0, now;
    uint16_t budget = 0;
    unsigned event;
    char line[LINK44_SIZE];
    while (scanf("%" SCNu32 " %u ", &now, &event) == 2) {
        assert(fgets(line, sizeof line, stdin));
        drive_rx_set_t s;
        assert(drive_decode_set(line, strlen(line), &s));
        if (s.tx == b.base + 1U) {
            b.session.owner = s.command.update.session.owner;
            reply = 1;
            applied = 0;
            ack = (drive_feedback_frame_t){.report.session = b.session, .request_tx = b.base,
                                           .reply_seq = reply, .kind = 'A'};
            previous = 0;
            budget = DRIVE_TARGET_VALID_MS;
        }
        assert(now >= previous);
        const uint32_t elapsed = now - previous;
        const uint16_t left = drive_remaining_ms(budget, elapsed);
        const drive_set_check_t result = drive_check_received_set(&b, &ack, left, &s, elapsed);
        if (result.action == DRIVE_SET_EXPIRED) {
            puts("EXPIRED");
            budget = 0;
            continue;
        }
        assert(result.action == DRIVE_SET_ACCEPT);
        budget = result.remaining_ms;
        previous = now;
        ack.request_tx = s.tx;
        ack.request_crc = s.crc;
        ack.reply_seq = ++reply;
        ack.report.accepted_seq = s.command.update.target_seq;
        ack.report.applied_seq = applied;
        ack.report.state = DRIVE_REPLY_ACCEPTED;
        if (event) ++reply;  /* E gets its own number but never replaces A. */
        printf("%" PRIu32 " %d %d %u\n", ack.report.accepted_seq,
               s.command.update.target.left_cps, s.command.update.target.right_cps,
               (unsigned)budget);
        if (event) applied = ack.report.accepted_seq;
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
