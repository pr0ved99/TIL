#ifndef TMR_DRIVE_SET_TIMING_H
#define TMR_DRIVE_SET_TIMING_H

#include "drive_set_rx.h"

#if TMR_TRACK183_ENABLED

/* Use the last A sent by this STM32, even if an E followed it. */
static inline bool drive_set_reference_matches(
    const drive_begin_t *begin, const drive_feedback_frame_t *ack,
    const drive_rx_set_t *set)
{
    if (!begin || !ack || !set || !drive_base_valid(begin->base) ||
        ack->kind != 'A' || !ack->reply_seq || ack->reply_seq != set->ack_seq ||
        !drive_session_matches(&begin->session, &ack->report.session) ||
        ack->report.end_reason != DRIVE_END_NONE || !drive_feedback_state_name(&ack->report))
        return false;

    if (ack->request_tx < begin->base ||
        ack->request_tx - begin->base >= LINK44_COUNT - 1U ||
        set->tx != ack->request_tx + 1U)
        return false;

    if (ack->request_tx == begin->base)
        return ack->reply_seq == 1U && ack->report.state == DRIVE_REPLY_NONE;
    return ack->reply_seq > 1U && ack->report.accepted_seq != 0U;
}

/* No candidate can renew an expired session. UINT64_MAX means unknown. */
static inline drive_set_check_t drive_check_received_set(
    const drive_begin_t *begin, const drive_feedback_frame_t *ack,
    uint32_t active_left_ms, const drive_rx_set_t *set, uint64_t stm_upper_ms)
{
    const drive_set_check_t idle = drive_check_set(NULL, 0U, active_left_ms, NULL, 0U);
    if (idle.action == DRIVE_SET_EXPIRED || !drive_set_reference_matches(begin, ack, set))
        return idle;

    if (stm_upper_ms == UINT64_MAX || set->hold_ms >= DRIVE_TARGET_VALID_MS ||
        stm_upper_ms < set->hold_ms)
        return idle;

    const uint64_t transit_ms = stm_upper_ms - set->hold_ms;
    return drive_check_set(&begin->session, ack->report.accepted_seq, active_left_ms,
                           &set->command, transit_ms);
}

#endif
#endif
