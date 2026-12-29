#ifndef TMR_DRIVE_FEEDBACK_WIRE_H
#define TMR_DRIVE_FEEDBACK_WIRE_H

#include <stdio.h>
#include "drive_end.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_feedback_t report;
    uint32_t request_tx;
    uint32_t reply_seq;
    uint16_t request_crc;
    char kind;
} drive_feedback_frame_t;

enum { DRIVE_FEEDBACK_MAX_BYTES = 116 };
_Static_assert(DRIVE_FEEDBACK_MAX_BYTES + 1 <= LINK44_SIZE, "DV1 FEEDBACK buffer");

static inline const char *drive_feedback_reason_name(drive_end_reason_t reason)
{
    switch (reason) {
    case DRIVE_END_NONE:            return "NONE";
    case DRIVE_END_TIME_LIMIT:      return "TIME_LIMIT";
    case DRIVE_END_TARGET_EXPIRED:  return "TARGET_EXPIRED";
    case DRIVE_END_UART_TIMEOUT:    return "UART_TIMEOUT";
    case DRIVE_END_ESTOP:           return "ESTOP";
    case DRIVE_END_FAULT:           return "FAULT";
    default:                        return drive_end_request_name(reason);
    }
}

static inline const char *drive_feedback_state_name(const drive_feedback_t *r)
{
    if (!r || r->applied_seq > r->accepted_seq) return NULL;
    const bool ended = r->end_reason != DRIVE_END_NONE;
    const bool applied = r->applied_seq && r->applied_seq == r->accepted_seq;

    switch (r->state) {
    case DRIVE_REPLY_NONE:
        return !ended && !r->accepted_seq ? "NONE" : NULL;
    case DRIVE_REPLY_ACCEPTED:
        return !ended && r->accepted_seq > r->applied_seq ? "ACCEPTED" : NULL;
    case DRIVE_REPLY_APPLIED:
        return !ended && applied ? "APPLIED" : NULL;
    case DRIVE_REPLY_OUTPUT_OFF:
        return ended || applied ? "OUTPUT_OFF" : NULL;
    case DRIVE_REPLY_STOPPED:
        return ended || applied ? "STOPPED" : NULL;
    default:
        return NULL;
    }
}

/* The caller retains the original request and assigns the next reply number. */
static inline int drive_format_feedback(char *out, size_t size, const drive_begin_t *begin,
                                        const drive_feedback_frame_t *frame)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || !frame || !begin->base || begin->base > UINT32_MAX - (LINK44_SPAN - 1U) ||
        frame->request_tx < begin->base || frame->request_tx - begin->base >= LINK44_COUNT ||
        !frame->reply_seq || (frame->kind != 'A' && frame->kind != 'E'))
        return 0;

    const drive_feedback_t *r = &frame->report;
    const drive_session_id_t *id = &begin->session;
    if (!drive_session_matches(id, &r->session) ||
        (frame->request_tx == begin->base && r->accepted_seq) ||
        (r->state == DRIVE_REPLY_NONE && (frame->request_tx != begin->base || frame->kind != 'A')))
        return 0;

    const char *state = drive_feedback_state_name(r);
    const char *reason = drive_feedback_reason_name(r->end_reason);
    if (!state || !reason) return 0;

    int n = snprintf(out, size,
        "FEEDBACK,DV1,%c,%08lX,%08lX,%08lX,%08lX,%c,%04X,%08lX,%08lX,%08lX,%s,%s",
        id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R',
        (unsigned long)id->esp_boot, (unsigned long)id->stm_boot,
        (unsigned long)id->session_id, (unsigned long)frame->request_tx,
        frame->kind, (unsigned)frame->request_crc, (unsigned long)frame->reply_seq,
        (unsigned long)r->accepted_seq, (unsigned long)r->applied_seq, state, reason);

    if (n <= 0 || n > DRIVE_FEEDBACK_MAX_BYTES - 6 || size <= (size_t)n + 6U ||
        snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n)) != 6) {
        out[0] = '\0';
        return 0;
    }
    return n + 6;
}

#endif
#endif
