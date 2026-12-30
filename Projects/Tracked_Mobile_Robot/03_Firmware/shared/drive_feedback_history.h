#ifndef TMR_DRIVE_FEEDBACK_HISTORY_H
#define TMR_DRIVE_FEEDBACK_HISTORY_H

#include "drive_feedback_rx.h"
#include "drive_feedback_match.h"

#if TMR_TRACK183_ENABLED

/* Start with {0} for each new session. The sender fills pending. */
typedef struct {
    drive_request_ref_t pending;
    drive_feedback_frame_t last;
    uint32_t ack_seq;
    uint32_t ack_received_ms;
} drive_feedback_history_t;

/* received_ms is the local time when the complete line arrived. */
static inline drive_feedback_match_t drive_receive_feedback(
    const drive_begin_t *begin, drive_feedback_history_t *history,
    const char *wire, size_t len, uint32_t received_ms)
{
    drive_feedback_frame_t f;
    if (!begin || !history || !drive_decode_feedback(wire, len, &f))
        return DRIVE_MATCH_IGNORE;

    const drive_request_ref_t *pending = history->pending.tx ? &history->pending : NULL;
    const drive_feedback_frame_t *last = history->last.reply_seq ? &history->last : NULL;
    const drive_feedback_match_t result = drive_match_feedback(begin, pending, last, &f);
    if (result == DRIVE_MATCH_IGNORE) return result;

    history->last = f;
    if (result == DRIVE_MATCH_ACK) {
        history->pending = (drive_request_ref_t){0};
        history->ack_seq = f.reply_seq;
        history->ack_received_ms = received_ms;
    }
    return result;
}

#endif
#endif
