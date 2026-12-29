#ifndef TMR_DRIVE_WIRE_COMMON_H
#define TMR_DRIVE_WIRE_COMMON_H

#include "link44.h"

#if TMR_TRACK183_ENABLED

enum { DRIVE_SUFFIX_BYTES = 6 };  /* comma, four CRC digits, LF */
typedef enum { DRIVE_EXACT, DRIVE_AT_MOST } drive_length_rule_t;

static inline bool drive_base_valid(uint32_t base)
{
    return base != 0U && base <= UINT32_MAX - (LINK44_SPAN - 1U);
}

/* n is the body's snprintf result. The wire length includes LF, not NUL. */
static inline int drive_finish_frame(char *out, size_t size, int n,
                                     drive_length_rule_t rule, int limit)
{
    if (!out || !size) return 0;
    if (n > 0 && n < LINK44_SIZE - DRIVE_SUFFIX_BYTES) {
        const int total = n + DRIVE_SUFFIX_BYTES;
        const bool valid = (rule == DRIVE_EXACT && total == limit) ||
                           (rule == DRIVE_AT_MOST && total <= limit);
        if (valid && (size_t)total < size &&
            snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n))
                == DRIVE_SUFFIX_BYTES)
            return total;
    }
    out[0] = '\0';
    return 0;
}

#endif
#endif
