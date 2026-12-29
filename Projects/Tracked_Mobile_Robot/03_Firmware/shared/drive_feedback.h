#ifndef TMR_DRIVE_FEEDBACK_H
#define TMR_DRIVE_FEEDBACK_H

#include <stdbool.h>
#include <stdint.h>
#include "drive_session.h"

typedef enum {
    DRIVE_END_NONE = 0,
    DRIVE_END_RELEASE,
    DRIVE_END_CANCEL,
    DRIVE_END_COMPLETE,
    DRIVE_END_TIME_LIMIT,
    DRIVE_END_TARGET_EXPIRED,
    DRIVE_END_SOURCE_LOST,
    DRIVE_END_UART_TIMEOUT,
    DRIVE_END_ESTOP,
    DRIVE_END_FAULT
} drive_end_reason_t;

typedef struct {
    drive_session_id_t session;
    drive_end_reason_t reason;
} drive_end_request_t;

typedef enum {
    DRIVE_REPLY_NONE = 0,
    DRIVE_REPLY_ACCEPTED,
    DRIVE_REPLY_APPLIED,
    DRIVE_REPLY_OUTPUT_OFF,
    DRIVE_REPLY_STOPPED
} drive_reply_state_t;

typedef struct {
    drive_session_id_t session;
    uint32_t accepted_seq;
    uint32_t applied_seq;
    drive_reply_state_t state;
    drive_end_reason_t end_reason;
} drive_feedback_t;

static inline bool drive_end_stop_reported(const drive_session_id_t *closing,
                                           const drive_feedback_t *reply)
{
    return reply && drive_session_matches(closing, &reply->session) &&
           reply->state == DRIVE_REPLY_STOPPED &&
           reply->end_reason >= DRIVE_END_RELEASE &&
           reply->end_reason <= DRIVE_END_FAULT &&
           reply->applied_seq <= reply->accepted_seq;
}

#endif
