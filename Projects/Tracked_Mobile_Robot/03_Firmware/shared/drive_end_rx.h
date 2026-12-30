#ifndef TMR_DRIVE_END_RX_H
#define TMR_DRIVE_END_RX_H

#include "drive_set_rx.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_end_request_t request;
    uint32_t tx;
    uint16_t crc;
} drive_rx_end_t;

/* Decode one END request. Session checks and output handing stay with the caller. */
static inline bool drive_decode_end(const char *wire, size_t len, drive_rx_end_t *out)
{
    enum { REASON_AT = 46 };
    static const drive_end_reason_t reasons[] = {
        DRIVE_END_RELEASE,
        DRIVE_END_CANCEL,
        DRIVE_END_COMPLETE,
        DRIVE_END_SOURCE_LOST
    };
    if (!out) return false;
    const drive_rx_frame_t frame = drive_check_frame(wire, len);
    if (frame.kind != DRIVE_RX_END || frame.body_len <= REASON_AT) return false;

    drive_rx_end_t next = {0};
    drive_session_id_t *id = &next.request.session;
    id->owner = wire[8] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
    if (!drive_rx_number(wire + 10, &id->esp_boot) ||
        !drive_rx_number(wire + 19, &id->stm_boot) ||
        !drive_rx_number(wire + 28, &id->session_id) ||
        !drive_rx_number(wire + 37, &next.tx))
        return false;

    const size_t n = frame.body_len - REASON_AT;
    for (size_t i = 0; i < sizeof reasons / sizeof reasons[0]; ++i) {
        const char *name = drive_end_request_name(reasons[i]);
        if (name && strlen(name) == n && memcmp(wire + REASON_AT, name, n) == 0) {
            next.request.reason = reasons[i];
            next.crc = frame.crc;
            *out = next;
            return true;
        }
    }
    return false;
}

#endif
#endif
