#ifndef TMR_DRIVE_END_H
#define TMR_DRIVE_END_H

#include <stdio.h>
#include "drive_begin.h"
#include "drive_feedback.h"

#if TMR_TRACK183_ENABLED

enum { DRIVE_END_MAX_BYTES = 63 };
_Static_assert(DRIVE_END_MAX_BYTES + 1 <= LINK44_SIZE, "DV1 END buffer");

static inline const char *drive_end_request_name(drive_end_reason_t reason)
{
    switch (reason) {
    case DRIVE_END_RELEASE:     return "RELEASE";
    case DRIVE_END_CANCEL:      return "CANCEL";
    case DRIVE_END_COMPLETE:    return "COMPLETE";
    case DRIVE_END_SOURCE_LOST: return "SOURCE_LOST";
    default:                    return NULL;
    }
}

/* Format only. The caller owns the active session and the next UART index. */
static inline int drive_format_end(char *out, size_t size, const drive_begin_t *begin,
                                   uint32_t index, const drive_end_request_t *request)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || !request || !drive_session_matches(&begin->session, &request->session) ||
        !begin->base || begin->base > UINT32_MAX - (LINK44_SPAN - 1U) ||
        !index || index >= LINK44_COUNT)
        return 0;

    const char *name = drive_end_request_name(request->reason);
    if (!name) return 0;

    const drive_session_id_t *id = &begin->session;
    int n = snprintf(out, size, "END,DV1,%c,%08lX,%08lX,%08lX,%08lX,%s",
        id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R',
        (unsigned long)id->esp_boot, (unsigned long)id->stm_boot,
        (unsigned long)id->session_id, (unsigned long)(begin->base + index), name);

    if (n <= 0 || n > DRIVE_END_MAX_BYTES - 6 || size <= (size_t)n + 6U ||
        snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n)) != 6) {
        out[0] = '\0';
        return 0;
    }
    return n + 6;
}

#endif
#endif
