/* Offline only. The input consists of recorded DV1 lines, including their CRCs. */
#include "drive_begin_rx.h"
#include "drive_feedback_rx.h"
#include "drive_set_timing.h"
#include <assert.h>

static size_t read_wire(char *line) {
    assert(fgets(line, LINK44_SIZE, stdin));
    return strlen(line);
}

int main(void) {
    char line[LINK44_SIZE];
    drive_rx_begin_t begin;
    drive_feedback_frame_t ack3, ack4;
    drive_rx_set_t fourth, fifth;
    assert(drive_decode_begin(line, read_wire(line), &begin));
    assert(begin.begin.config.time_limit_s == 5);
    assert(drive_decode_feedback(line, read_wire(line), &ack3));
    assert(drive_decode_set(line, read_wire(line), &fourth));
    assert(drive_decode_feedback(line, read_wire(line), &ack4));
    assert(drive_decode_set(line, read_wire(line), &fifth));

    /* Assume ACK creation in the same tick as acceptance, as in dv_set().
       Previous target was still live when the fourth was accepted. */
    unsigned third_ms, fourth_ms, off_ms;
    assert(scanf("%u%u%u", &third_ms, &fourth_ms, &off_ms) == 3);
    drive_set_check_t check = drive_check_received_set(
        &begin.begin, &ack3, 1U, &fourth, fourth_ms - third_ms + 2U);
    assert(check.action == DRIVE_SET_ACCEPT && check.remaining_ms == 83U);
    assert(fourth_ms + check.remaining_ms == off_ms);

    /* Test an arrival boundary, not an observed arrival time for SET 5. */
    for (unsigned when = off_ms - 1U; when <= off_ms + 1U; ++when) {
        const unsigned left = drive_remaining_ms(check.remaining_ms, when - fourth_ms);
        drive_set_check_t next = drive_check_received_set(
            &begin.begin, &ack4, left, &fifth, when - fourth_ms + 2U);
        assert(next.action == (when < off_ms ? DRIVE_SET_ACCEPT : DRIVE_SET_EXPIRED));
        printf("SET5 simulated %u: %s\n", when, when < off_ms ? "accept" : "expired");
    }
    return 0;
}
