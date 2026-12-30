#ifndef TMR_DRIVE_NEXT_SET_H
#define TMR_DRIVE_NEXT_SET_H

#include "drive_feedback_history.h"

#if TMR_TRACK183_ENABLED

/* For a live session only. Capture now_ms and the target's wait bound together. */
static inline int drive_format_next_set(
    char *out, size_t size, const drive_begin_t *begin,
    const drive_feedback_history_t *history, const drive_timed_target_t *target,
    uint64_t wait_upper_ms, uint32_t now_ms, uint32_t clock_error_ms)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || !history || !target || history->pending.tx || !history->ack_seq)
        return 0;

    const drive_feedback_frame_t *last = &history->last;
    if (!drive_session_matches(&begin->session, &last->report.session) ||
        last->report.end_reason != DRIVE_END_NONE ||
        last->request_tx < begin->base ||
        last->request_tx - begin->base >= LINK44_COUNT - 1U)
        return 0;

    const uint32_t elapsed = now_ms - history->ack_received_ms;
    const uint32_t lower = elapsed > clock_error_ms ? elapsed - clock_error_ms : 0U;
    if (lower >= DRIVE_TARGET_VALID_MS) return 0;

    drive_set_t set = {
        .command = *target,
        .index = last->request_tx - begin->base + 1U,
        .ack_seq = history->ack_seq,
        .hold_ms = (uint16_t)lower
    };
    set.command.remaining_ms = drive_remaining_ms(target->remaining_ms, wait_upper_ms);
    return drive_format_set(out, size, begin, last->report.accepted_seq, &set);
}

#endif
#endif
