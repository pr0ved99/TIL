#ifndef TMR_DRIVE_FEEDBACK_MATCH_H
#define TMR_DRIVE_FEEDBACK_MATCH_H

#include "drive_feedback_wire.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    uint32_t tx;
    uint16_t crc;
} drive_request_ref_t;

typedef enum {
    DRIVE_MATCH_IGNORE,
    DRIVE_MATCH_ACK,
    DRIVE_MATCH_EVENT
} drive_feedback_match_t;

/* Compare decoded replies only. The caller owns the history and the clock. */
static inline drive_feedback_match_t drive_match_feedback(
    const drive_begin_t *begin, const drive_request_ref_t *pending,
    const drive_feedback_frame_t *last, const drive_feedback_frame_t *f)
{
    if (!begin || !f || !drive_base_valid(begin->base) ||
        !drive_session_matches(&begin->session, &f->report.session) ||
        f->request_tx < begin->base || f->request_tx - begin->base >= LINK44_COUNT)
        return DRIVE_MATCH_IGNORE;

    const drive_feedback_t *r = &f->report;
    if (!last) {
        if (f->kind != 'A' || f->reply_seq != 1U ||
            f->request_tx != begin->base || r->accepted_seq)
            return DRIVE_MATCH_IGNORE;
    } else {
        const drive_feedback_t *prev = &last->report;
        if (!drive_session_matches(&begin->session, &prev->session) ||
            f->reply_seq <= last->reply_seq || r->state == DRIVE_REPLY_NONE ||
            r->accepted_seq < prev->accepted_seq || r->applied_seq < prev->applied_seq)
            return DRIVE_MATCH_IGNORE;

        if (prev->end_reason != DRIVE_END_NONE &&
            (f->kind != 'E' || r->end_reason != prev->end_reason ||
             r->applied_seq != prev->applied_seq || prev->state != DRIVE_REPLY_OUTPUT_OFF ||
             r->state != DRIVE_REPLY_STOPPED))
            return DRIVE_MATCH_IGNORE;

        if (f->kind == 'E') {
            if (f->request_tx != last->request_tx || f->request_crc != last->request_crc ||
                r->accepted_seq != prev->accepted_seq ||
                (r->state == prev->state && r->end_reason == prev->end_reason &&
                 r->applied_seq == prev->applied_seq))
                return DRIVE_MATCH_IGNORE;
            return DRIVE_MATCH_EVENT;
        }
        if (f->request_tx <= last->request_tx) return DRIVE_MATCH_IGNORE;
    }

    if (f->kind != 'A' || !pending || f->request_tx != pending->tx ||
        f->request_crc != pending->crc)
        return DRIVE_MATCH_IGNORE;
    return DRIVE_MATCH_ACK;
}

#endif
#endif
