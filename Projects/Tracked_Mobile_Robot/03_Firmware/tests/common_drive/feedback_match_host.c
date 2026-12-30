/* Host only. BEGIN starts an independent fixture, no hardware or wall clock. */
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <drive_feedback_match.h>
#include <drive_feedback_match.h>

#if TMR_TRACK183_ENABLED
#include <drive_begin_rx.h>
#include <drive_end_rx.h>
#include <drive_feedback_rx.h>

static void boundaries(void)
{
    drive_begin_t begin = {
        .session = {DRIVE_OWNER_ROS2, 11, 22, 1},
        .base = UINT32_MAX - (LINK44_SPAN - 1U)
    };
    drive_request_ref_t ref = {begin.base, 0};
    drive_feedback_frame_t first = {
        .report.session = begin.session, .request_tx = begin.base, .reply_seq = 1, .kind = 'A'
    };
    assert(drive_match_feedback(&begin, &ref, NULL, &first) == DRIVE_MATCH_ACK);
    assert(drive_match_feedback(NULL, &ref, NULL, &first) == DRIVE_MATCH_IGNORE);
    assert(drive_match_feedback(&begin, &ref, NULL, NULL) == DRIVE_MATCH_IGNORE);
    assert(drive_match_feedback(&begin, NULL, NULL, &first) == DRIVE_MATCH_IGNORE);

    drive_feedback_frame_t f = first;
    f.report.state = DRIVE_REPLY_ACCEPTED;
    f.report.accepted_seq = 1;
    f.reply_seq = UINT32_MAX;
    ref.tx = f.request_tx = begin.base + LINK44_COUNT - 1U;
    assert(drive_match_feedback(&begin, &ref, &first, &f) == DRIVE_MATCH_ACK);
    ++first.report.session.session_id;
    assert(drive_match_feedback(&begin, &ref, &first, &f) == DRIVE_MATCH_IGNORE);
    --first.report.session.session_id;
    ref.tx = f.request_tx = UINT32_MAX;  /* DISARM only. */
    assert(drive_match_feedback(&begin, &ref, &first, &f) == DRIVE_MATCH_IGNORE);
    ref.tx = f.request_tx = begin.base - 1U;
    assert(drive_match_feedback(&begin, &ref, &first, &f) == DRIVE_MATCH_IGNORE);
    ++begin.base;
    ref.tx = first.request_tx = begin.base;
    assert(drive_match_feedback(&begin, &ref, NULL, &first) == DRIVE_MATCH_IGNORE);
}
#endif

int main(void)
{
#if TMR_TRACK183_ENABLED
    boundaries();
    drive_rx_begin_t start = {0};
    drive_request_ref_t pending = {0};
    drive_feedback_frame_t last = {0};
    uint32_t ack_seq = 0;
    char line[LINK44_SIZE];
    while (fgets(line, sizeof line, stdin)) {
        const size_t len = strlen(line);
        assert(len && line[len - 1] == '\n');
        /* Recover the request key from the actual outbound bytes, never from a reply. */
        if (line[0] == 'B') {
            assert(drive_decode_begin(line, len, &start));
            pending = (drive_request_ref_t){start.begin.base, start.crc};
            last = (drive_feedback_frame_t){0};
            ack_seq = 0;
        } else if (line[0] == 'S') {
            drive_rx_set_t set;
            assert(drive_decode_set(line, len, &set));
            assert(drive_session_matches(&start.begin.session, &set.command.update.session));
            assert(!pending.tx && set.ack_seq == ack_seq);
            pending = (drive_request_ref_t){set.tx, set.crc};
        } else if (line[0] == 'E') {
            drive_rx_end_t end;
            assert(drive_decode_end(line, len, &end));
            assert(drive_session_matches(&start.begin.session, &end.request.session));
            pending = (drive_request_ref_t){end.tx, end.crc};
        } else {
            drive_feedback_frame_t f;
            assert(drive_decode_feedback(line, len, &f));
            const drive_feedback_match_t match = drive_match_feedback(
                &start.begin, pending.tx ? &pending : NULL, last.reply_seq ? &last : NULL, &f);
            if (match == DRIVE_MATCH_ACK) {
                pending.tx = 0;
                ack_seq = f.reply_seq;
            }
            if (match != DRIVE_MATCH_IGNORE) last = f;
            printf("%c %" PRIu32 " %" PRIu32 " %" PRIu32 "\n",
                   match == DRIVE_MATCH_ACK ? 'A' : match == DRIVE_MATCH_EVENT ? 'E' : '-',
                   last.reply_seq, ack_seq, pending.tx);
        }
    }
    assert(!ferror(stdin));
#endif
    return 0;
}
