/* Host fixture only. The reference sessions use the same boot IDs and base. */
#include <drive_feedback_history.h>
#include <drive_feedback_history.h>
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
#if TMR_TRACK183_ENABLED
    drive_begin_t begin = {.session = {DRIVE_OWNER_ROS2, 11, 22, 1}, .base = 100};
    drive_feedback_history_t h = {0};
    assert(drive_receive_feedback(NULL, &h, NULL, 0, 0) == DRIVE_MATCH_IGNORE);
    assert(drive_receive_feedback(&begin, NULL, NULL, 0, 0) == DRIVE_MATCH_IGNORE);
    assert(drive_receive_feedback(&begin, &h, NULL, 100, 0) == DRIVE_MATCH_IGNORE);

    int op;
    while ((op = getchar()) != EOF) {
        uint32_t first;
        unsigned second;
        assert(scanf("%" SCNu32 " %u:", &first, &second) == 2);
        if (op != 'F') {
            /* A new browser/ROS session, or an outgoing SET/END in this session. */
            if (op == 'B' || op == 'R') {
                begin.session.owner = op == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
                h = (drive_feedback_history_t){0};
            } else {
                assert(op == 'P');
            }
            assert(second <= UINT16_MAX);
            h.pending = (drive_request_ref_t){first, (uint16_t)second};
            continue;
        }

        char wire[LINK44_SIZE];
        assert(second <= sizeof wire && fread(wire, 1, second, stdin) == second);
        unsigned char before[sizeof h];
        memcpy(before, &h, sizeof h);
        const drive_feedback_match_t result =
            drive_receive_feedback(&begin, &h, wire, second, first);
        if (result == DRIVE_MATCH_IGNORE) assert(memcmp(before, &h, sizeof h) == 0);
        if (result == DRIVE_MATCH_ACK) assert(!h.pending.tx && !h.pending.crc);
        assert(result == DRIVE_MATCH_ACK || result == DRIVE_MATCH_EVENT ||
               result == DRIVE_MATCH_IGNORE);
        printf("%c %" PRIu32 " %" PRIu32 " %" PRIu32 " %04X %" PRIu32
               " %" PRIu32 " %" PRIu32 " %d %d\n",
               result == DRIVE_MATCH_ACK ? 'A' : result == DRIVE_MATCH_EVENT ? 'E' : '-',
               h.last.reply_seq, h.ack_seq, h.pending.tx, (unsigned)h.pending.crc,
               h.ack_received_ms, h.last.report.accepted_seq, h.last.report.applied_seq,
               (int)h.last.report.state, (int)h.last.report.end_reason);
    }
    assert(!ferror(stdin));
#endif
    return 0;
}
