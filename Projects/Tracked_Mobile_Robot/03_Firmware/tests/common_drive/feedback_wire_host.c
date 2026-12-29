/* Host-only FEEDBACK formatter tests. No serial port, scheduler or motor access. */
#include <drive_feedback_wire.h>
#include <drive_feedback_wire.h>
#include <assert.h>
#include <inttypes.h>
#include <string.h>

static const drive_begin_t start = {
    .session = {DRIVE_OWNER_ROS2, 11, 22, 1},
    .base = 100, .offer = 1, .surface = 'G',
    .config = {
        .mode = DRIVE_MODE_PI,
        .left = {150, 180, 100, 200, false, 150},
        .right = {150, 180, 100, 200, false, 150},
        .boost_ms = 250, .auto_i_limits = true
    }
};

static const drive_feedback_frame_t event = {
    .report = {{DRIVE_OWNER_ROS2, 11, 22, 1}, 2, 1, DRIVE_REPLY_OUTPUT_OFF,
               DRIVE_END_TARGET_EXPIRED},
    .request_tx = 102, .reply_seq = 5, .request_crc = 0xE249, .kind = 'E'
};

static void reject(const drive_begin_t *b, const drive_feedback_frame_t *f)
{
    char out[LINK44_SIZE] = "old feedback";
    assert(!drive_format_feedback(out, sizeof out, b, f) && !out[0]);
}

static void invalid(void)
{
    assert(!drive_format_feedback(NULL, LINK44_SIZE, &start, &event));
    reject(NULL, &event);
    reject(&start, NULL);
    drive_begin_t b = start;
    b.base = 0;
    reject(&b, &event);
    b.base = UINT32_MAX - (LINK44_SPAN - 2U);
    drive_feedback_frame_t f = event;
    f.request_tx = b.base + 1;
    reject(&b, &f);

#define BAD(field, value) do { f = event; f.field = (value); reject(&start, &f); } while (0)
    BAD(kind, 'X');
    BAD(reply_seq, 0);
    BAD(request_tx, 99);
    BAD(request_tx, 100);
    BAD(request_tx, 100 + LINK44_COUNT);
    BAD(report.session.owner, DRIVE_OWNER_BROWSER);
    BAD(report.session.esp_boot, 12);
    BAD(report.session.stm_boot, 23);
    BAD(report.session.session_id, 2);
    BAD(report.applied_seq, 3);
    BAD(report.state, (drive_reply_state_t)99);
    BAD(report.end_reason, (drive_end_reason_t)99);
    BAD(report.state, DRIVE_REPLY_ACCEPTED);
    BAD(report.state, DRIVE_REPLY_APPLIED);
    BAD(report.end_reason, DRIVE_END_NONE);
#undef BAD

    f = event;
    f.report = (drive_feedback_t){.session = start.session};
    reject(&start, &f);  /* NONE on a SET */
    f.request_tx = start.base;
    reject(&start, &f);  /* E cannot announce a new BEGIN */
    f.kind = 'A';
    f.report.end_reason = DRIVE_END_ESTOP;
    reject(&start, &f);
    f.request_tx++;
    f.report.end_reason = DRIVE_END_NONE;
    f.report.state = DRIVE_REPLY_APPLIED;
    reject(&start, &f);
    f.report.accepted_seq = 8;
    f.report.applied_seq = 7;
    reject(&start, &f);
    f.report.state = DRIVE_REPLY_STOPPED;
    reject(&start, &f);  /* A pause must have applied the zero pair. */
    f.report.applied_seq = 8;
    f.report.state = DRIVE_REPLY_ACCEPTED;
    reject(&start, &f);
}

static void buffers(drive_feedback_frame_t f, size_t expected)
{
    char guard[LINK44_SIZE + 2];
    char *out = guard + 1;
    for (size_t size = 0; size <= LINK44_SIZE; ++size) {
        memset(guard, '!', sizeof guard);
        int n = drive_format_feedback(out, size, &start, &f);
        assert(guard[0] == '!' && out[size] == '!');
        if (size <= expected) {
            assert(!n && (!size || !out[0]));
        } else {
            assert(n == (int)expected && out[n - 1] == '\n' && !out[n]);
            assert(strlen(out) == expected);
        }
    }
}

/* Follow the documented cancellation using the saved END formatter. */
static void cancellation(void)
{
    const drive_end_request_t request = {start.session, DRIVE_END_CANCEL};
    char line[LINK44_SIZE];
    assert(drive_format_end(line, sizeof line, &start, 3, &request) == 58);
    drive_feedback_frame_t f = {
        .report = {request.session, 2, 1, DRIVE_REPLY_OUTPUT_OFF, request.reason},
        .reply_seq = 5, .kind = 'A'
    };
    assert(sscanf(line, "END,DV1,R,%*8X,%*8X,%*8X,%8" SCNx32 ",CANCEL,%4" SCNx16,
                  &f.request_tx, &f.request_crc) == 2);
    assert(f.request_tx == 103 && f.request_crc == 0x10E7);
    assert(!drive_end_stop_reported(&request.session, &f.report));
    assert(drive_format_feedback(line, sizeof line, &start, &f) == 108);
    assert(!strcmp(line + 102, ",B62D\n"));

    /* Simulated stop witness. Keep the request and both target numbers. */
    f.kind = 'E';
    ++f.reply_seq;
    f.report.state = DRIVE_REPLY_STOPPED;
    assert(drive_end_stop_reported(&request.session, &f.report));
    assert(drive_format_feedback(line, sizeof line, &start, &f) == 105);
    assert(!strcmp(line + 99, ",9121\n"));
    f.report.end_reason = DRIVE_END_NONE;
    f.report.applied_seq = f.report.accepted_seq;
    assert(!drive_end_stop_reported(&request.session, &f.report));
}

int main(void)
{
    invalid();
    cancellation();
    buffers(event, 116);
    drive_feedback_frame_t f = event;
    f.report = (drive_feedback_t){.session = start.session};
    f.request_tx = 100;
    f.kind = 'A';
    f.reply_seq = 1;
    f.request_crc = 0xB3B8;
    buffers(f, 100);

    /* Input numbers select named cases only. No enum values are sent on DV1. */
    static const drive_reply_state_t states[] = {
        DRIVE_REPLY_NONE, DRIVE_REPLY_ACCEPTED, DRIVE_REPLY_APPLIED,
        DRIVE_REPLY_OUTPUT_OFF, DRIVE_REPLY_STOPPED
    };
    static const drive_end_reason_t reasons[] = {
        DRIVE_END_NONE, DRIVE_END_RELEASE, DRIVE_END_CANCEL, DRIVE_END_COMPLETE,
        DRIVE_END_TIME_LIMIT, DRIVE_END_TARGET_EXPIRED, DRIVE_END_SOURCE_LOST,
        DRIVE_END_UART_TIMEOUT, DRIVE_END_ESTOP, DRIVE_END_FAULT
    };
    drive_begin_t b = start;
    char owner, out[LINK44_SIZE];
    unsigned state, reason;
    while (scanf(" %c %" SCNu32 " %" SCNu32 " %c %" SCNx16 " %" SCNu32
                 " %" SCNu32 " %" SCNu32 " %u %u",
                 &owner, &b.base, &f.request_tx, &f.kind, &f.request_crc, &f.reply_seq,
                 &f.report.accepted_seq, &f.report.applied_seq, &state, &reason) == 10) {
        assert(owner == 'B' || owner == 'R');
        assert(state < sizeof states / sizeof states[0]);
        assert(reason < sizeof reasons / sizeof reasons[0]);
        b.session.owner = owner == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
        f.report.session = b.session;
        f.report.state = states[state];
        f.report.end_reason = reasons[reason];
        int n = drive_format_feedback(out, sizeof out, &b, &f);
        assert(n > 0 && n <= 116 && out[n] == '\0');
        assert(fwrite(out, 1, (size_t)n, stdout) == (size_t)n);
    }
    return feof(stdin) ? 0 : 1;
}
