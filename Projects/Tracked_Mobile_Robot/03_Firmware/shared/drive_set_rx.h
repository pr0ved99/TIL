#ifndef TMR_DRIVE_SET_RX_H
#define TMR_DRIVE_SET_RX_H

#include "drive_wire_rx.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_timed_target_t command;
    uint32_t tx;
    uint32_t ack_seq;
    uint16_t hold_ms;
    uint16_t crc;
} drive_rx_set_t;

/* Use only at known offsets inside a length-checked frame. */
static inline bool drive_rx_number(const char *p, uint32_t *out)
{
    return p[8] == ',' && link44_hex(p, out) && *out != 0U;
}

static inline bool drive_rx_decimal(const char *p, unsigned digits, uint16_t *out)
{
    if (!digits || digits > 4U || p[digits] != ',') return false;
    unsigned value = 0;
    for (unsigned i = 0; i < digits; ++i) {
        if (p[i] < '0'|| p[i] > '9') return false;
        value = value * 10U + (unsigned)(p[i] - '0');
    }
    *out = (uint16_t)value;
    return true;
}

static inline bool drive_rx_cps(const char *p, int16_t *out)
{
    uint16_t magnitude;
    if ((*p != '+' && *p != '-') || !drive_rx_decimal(p + 1, 4, &magnitude) ||
        magnitude > DRIVE_SET_MAX_CPS || (*p == '-' && !magnitude))
        return false;
    *out = (int16_t)(*p == '-' ? -(int)magnitude : (int)magnitude);
    return true;
}

/* Decode only. The caller checks the line session, sequence and time budget. */
static inline bool drive_decode_set(const char *wire, size_t len, drive_rx_set_t *out)
{
    _Static_assert(DRIVE_SET_BYTES == 89, "Review DV1 SET offsets");
    if (!out || len != DRIVE_SET_BYTES) return false;
    const drive_rx_frame_t frame = drive_check_frame(wire, len);
    if (frame.kind != DRIVE_RX_SET) return false;

    drive_rx_set_t next = {0};
    drive_target_update_t *update = &next.command.update;
    drive_session_id_t *id = &update->session;
    id->owner = wire[8] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
    if (!drive_rx_number(wire + 10, &id->esp_boot) ||
        !drive_rx_number(wire + 19, &id->stm_boot) ||
        !drive_rx_number(wire + 28, &id->session_id) ||
        !drive_rx_number(wire + 37, &next.tx) ||
        !drive_rx_number(wire + 46, &update->target_seq) ||
        !drive_rx_decimal(wire + 55, 3, &next.command.remaining_ms) ||
        !drive_rx_cps(wire + 59, &update->target.left_cps) ||
        !drive_rx_cps(wire + 65, &update->target.right_cps) ||
        !drive_rx_number(wire + 71, &next.ack_seq) ||
        !drive_rx_decimal(wire + 80, 3, &next.hold_ms))
        return false;

    if (!next.command.remaining_ms || next.command.remaining_ms > DRIVE_TARGET_VALID_MS ||
        next.hold_ms >= DRIVE_TARGET_VALID_MS)
        return false;

    next.crc = frame.crc;
    *out = next;
    return true;
}

#endif
#endif
