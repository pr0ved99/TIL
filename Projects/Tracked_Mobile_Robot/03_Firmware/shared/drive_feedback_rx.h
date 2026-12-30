#ifndef TMR_DRIVE_FEEDBACK_RX_H
#define TMR_DRIVE_FEEDBACK_RX_H

#include "drive_set_rx.h"

#if TMR_TRACK183_ENABLED

/* Only name is NULL-terminated. The UART input has an explicit length. */
static inline bool drive_rx_label(const char *p, size_t n, const char *name)
{
    return name && strlen(name) == n && memcmp(p, name, n) == 0;
}

/* The state depends on both target numbers and the end reason. */
static inline bool drive_rx_feedback_labels(const char *p, size_t n, drive_feedback_t *r)
{
    const char *comma = memchr(p, ',', n);
    if (!comma) return false;
    const size_t state_len = (size_t)(comma - p);
    const size_t reason_len = n - state_len - 1U;

    for (unsigned i = DRIVE_END_NONE; i <= DRIVE_END_FAULT; ++i) {
        const drive_end_reason_t reason = (drive_end_reason_t)i;
        if (!drive_rx_label(comma + 1, reason_len, drive_feedback_reason_name(reason)))
            continue;
        r->end_reason = reason;
        for (unsigned j = DRIVE_REPLY_NONE; j <= DRIVE_REPLY_STOPPED; ++j)
        {
            r->state = (drive_reply_state_t)j;
            if (drive_rx_label(p, state_len, drive_feedback_state_name(r)))
                return true;
        }
        return false;
    }
    return false;
}

/* Decode only. The caller matches the outstanding request and reply order. */
static inline bool drive_decode_feedback(const char *wire, size_t len,
                                         drive_feedback_frame_t *out)
{
    enum { STATE_AT = 85 };
    if (!out) return false;
    const drive_rx_frame_t frame = drive_check_frame(wire, len);
    if (frame.kind != DRIVE_RX_FEEDBACK || frame.body_len <= STATE_AT)
        return false;

    drive_feedback_frame_t next = {0};
    drive_feedback_t *r = &next.report;
    drive_session_id_t *id = &r->session;
    id->owner = wire[13] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
    if (!drive_rx_number(wire + 15, &id->esp_boot) ||
        !drive_rx_number(wire + 24, &id->stm_boot) ||
        !drive_rx_number(wire + 33, &id->session_id) ||
        !drive_rx_number(wire + 42, &next.request_tx))
        return false;

    next.kind = wire[51];
    if ((next.kind != 'A' && next.kind != 'E') || wire[52] != ',' || wire[57] != ',')
        return false;

    char padded[8] = {'0', '0', '0', '0'};
    memcpy(padded + 4, wire + 53, 4);
    uint32_t crc;
    if (!link44_hex(padded, &crc)) return false;
    next.request_crc = (uint16_t)crc;

    if (!drive_rx_number(wire + 58, &next.reply_seq) ||
        !link44_hex(wire + 67, &r->accepted_seq) || wire[75] != ',' ||
        !link44_hex(wire + 76, &r->applied_seq) || wire[84] != ',' ||
        !drive_rx_feedback_labels(wire + STATE_AT, frame.body_len - STATE_AT, r) ||
        (r->state == DRIVE_REPLY_NONE && next.kind != 'A'))
        return false;

    *out = next;
    return true;
}

#endif
#endif