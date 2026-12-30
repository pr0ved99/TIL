/* Offline only. Decode recorded DV1 frames with the firmware's shared C headers. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "drive_begin_rx.h"
#include "drive_feedback_rx.h"
#include "drive_set_timing.h"

static size_t read_line(char *buf)
{
    assert(fgets(buf, LINK44_SIZE, stdin));
    return strlen(buf);
}

int main(void)
{
    char buf[LINK44_SIZE];
    drive_rx_begin_t open;
    drive_feedback_frame_t a13, a14;
    drive_rx_set_t s14, s15;
    assert(drive_decode_begin(buf, read_line(buf), &open));
    const drive_begin_t *begin = &open.begin;
    assert(drive_decode_feedback(buf, read_line(buf), &a13));
    assert(drive_decode_set(buf, read_line(buf), &s14));
    assert(drive_decode_feedback(buf, read_line(buf), &a14));
    assert(drive_decode_set(buf, read_line(buf), &s15));
    assert(a14.request_crc == s14.crc && a14.request_tx == s14.tx);
    assert(drive_set_reference_matches(begin, &a13, &s14));
    assert(drive_set_reference_matches(begin, &a14, &s15));
    unsigned tel12, accepted, off, model_tx;
    assert(scanf("%u %u %u %u", &tel12, &accepted, &off, &model_tx) == 4);
    /* Hypothesis only: timestamp the reply at UART handoff after the TEL,
     * leaving the recorded target and ACK frames entirely unchanged. */
    drive_set_check_t model = drive_check_received_set(begin, &a13, 1, &s14,
                                                        accepted - model_tx + 2);
    assert(model.action == DRIVE_SET_ACCEPT && model.remaining_ms == 86);
    unsigned matches = 0;
    /* TEL still showed SET12. ACK13 could only be created from that tick on.
     * Acceptance proves the old target was live. Its exact balance is immaterial. */
    for (unsigned ack = tel12; ack <= accepted; ++ack) {
        unsigned upper = accepted - ack + 2;
        drive_set_check_t r = drive_check_received_set(begin, &a13, 1, &s14, upper);
        if (r.action != DRIVE_SET_ACCEPT || accepted + r.remaining_ms > off) continue;
        ++matches;
        assert(r.remaining_ms == 61 + matches - 1);
        /* Sweep possible STM32 arrival intervals, not measured UART delays.
         * Use SET14 acceptance as the reference tick for ACK14 in both cases. */
        for (unsigned gap = 60; gap <= 90; ++gap) {
            unsigned left = drive_remaining_ms(r.remaining_ms, gap);
            drive_set_check_t next = drive_check_received_set(begin, &a14, left, &s15, gap + 2);
            assert(next.action == (gap < r.remaining_ms ? DRIVE_SET_ACCEPT : DRIVE_SET_EXPIRED));
            left = drive_remaining_ms(model.remaining_ms, gap);
            next = drive_check_received_set(begin, &a14, left, &s15, gap + 2);
            assert(next.action == (gap < model.remaining_ms ? DRIVE_SET_ACCEPT : DRIVE_SET_EXPIRED));
        }
        printf("ACK13 tick candidate %u: SET14 %u ms, TX timestamp model %u ms\n",
               ack, r.remaining_ms, model.remaining_ms);
    }
    assert(matches == 3);
    return 0;
}
