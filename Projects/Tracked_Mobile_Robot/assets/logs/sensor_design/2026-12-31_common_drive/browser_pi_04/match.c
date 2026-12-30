/* Host only. An unmatched event must not advance the receiver's history. */
#include "drive_begin_rx.h"
#include "drive_feedback_history.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
    char line[LINK44_SIZE];
    drive_rx_begin_t b;
    drive_rx_set_t s;
    drive_feedback_history_t h = {0};
    drive_feedback_frame_t event;
    assert(fgets(line, sizeof line, stdin) && drive_decode_begin(line, strlen(line), &b));
    assert(fgets(line, sizeof line, stdin) && drive_decode_set(line, strlen(line), &s));
    h.pending = (drive_request_ref_t){s.tx, s.crc};
    assert(fgets(line, sizeof line, stdin) && drive_decode_feedback(line, strlen(line), &h.last));
    assert(fgets(line, sizeof line, stdin) && drive_decode_feedback(line, strlen(line), &event));
    assert(h.last.report.accepted_seq == 15 && event.report.accepted_seq == 16);
    assert(event.request_tx == s.tx && event.request_crc == s.crc && event.kind == 'E');
    assert(drive_receive_feedback(&b.begin, &h, line, strlen(line), 1425) == DRIVE_MATCH_IGNORE);
    assert(h.last.report.accepted_seq == 15 && h.pending.tx == s.tx);
    return 0;
}
