#ifndef TMR_DRIVE_WIRE_RX_H
#define TMR_DRIVE_WIRE_RX_H

#include <string.h>
#include "drive_set.h"
#include "drive_feedback_wire.h"

#if TMR_TRACK183_ENABLED

typedef enum {
    DRIVE_RX_INVALID,
    DRIVE_RX_BEGIN,
    DRIVE_RX_SET,
    DRIVE_RX_END,
    DRIVE_RX_FEEDBACK
} drive_rx_kind_t;

typedef struct {
    drive_rx_kind_t kind;
    size_t body_len;
    uint16_t crc;
} drive_rx_frame_t;

/* One complete line including LF. No NUL required. Check fields separately. */
static inline drive_rx_frame_t drive_check_frame(const char *wire, size_t len)
{
    static const struct {
        const char *prefix;
        unsigned min_bytes, max_bytes, fields;
        drive_rx_kind_t kind;
    } rules[] = {
        {"BEGIN,DV1,",      DRIVE_BEGIN_BYTES,  DRIVE_BEGIN_BYTES,          24, DRIVE_RX_BEGIN},
        {"SET,DV1,",        DRIVE_SET_BYTES,    DRIVE_SET_BYTES,            13, DRIVE_RX_SET},
        {"END,DV1,",        58,                 DRIVE_END_MAX_BYTES,        8,  DRIVE_RX_END},
        {"FEEDBACK,DV1,",   100,                DRIVE_FEEDBACK_MAX_BYTES,   14, DRIVE_RX_FEEDBACK}
    };
    const drive_rx_frame_t bad = {DRIVE_RX_INVALID, 0, 0};
    if (!wire || len <= DRIVE_SUFFIX_BYTES || len >= LINK44_SIZE || wire[len - 1] != '\n')
        return bad;

    const size_t n = len - DRIVE_SUFFIX_BYTES;
    if (wire[n] != ',' || wire[n - 1] == ',') return bad;

    unsigned fields = 1;
    for (size_t i = 0; i < n; ++i) {
        const unsigned char c = (unsigned char)wire[i];
        if (c == ',') {
            if (!i || wire[i - 1] == ',') return bad;
            ++fields;
        } else if (!(c >= 'A' && c <= 'Z') && !(c >= '0' && c <= '9') &&
                   c != '+' && c != '-' && c != '_') {
            return bad;
        }
    }

    for (size_t i = 0; i < sizeof rules / sizeof rules[0]; ++i) {
        if (len < rules[i].min_bytes || len > rules[i].max_bytes ||
            fields != rules[i].fields) continue;
        const size_t p = strlen(rules[i].prefix);
        if (n < p + 2 || memcmp(wire, rules[i].prefix, p) != 0) continue;
        if ((wire[p] != 'B' && wire[p] != 'R') || wire[p + 1] != ',') return bad;

        const unsigned crc = trk_crc(wire, (unsigned)n);
        static const char hex[] = "0123456789ABCDEF";
        for (unsigned j = 0; j < 4; ++j) {
            const unsigned digit = (crc >> (12U - 4U * j)) & 15U;
            if (wire[n + 1 + j] != hex[digit]) return bad;
        }
        const drive_rx_frame_t frame = {rules[i].kind, n, (uint16_t)crc};
        return frame;
    }
    return bad;
}

#endif
#endif
