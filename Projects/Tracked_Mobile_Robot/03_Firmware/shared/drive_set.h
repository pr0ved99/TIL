#ifndef TMR_DRIVE_SET_H
#define TMR_DRIVE_SET_H

#include <stdio.h>
#include "drive_begin.h"
#include "drive_target_time.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_timed_target_t command;
    uint32_t index;
    uint32_t ack_seq;
    uint16_t hold_ms;
} drive_set_t;

enum { DRIVE_SET_BYTES = 89, DRIVE_SET_MAX_CPS = 8000 };
_Static_assert(DRIVE_SET_BYTES + 1 <= LINK44_SIZE, "DV1 SET buffer");

/* Format only. The caller owns the live session, expiry and ACK history. */
static inline int drive_format_set(char *out, size_t size, const drive_begin_t *begin,
                                   uint32_t last_target_seq, const drive_set_t *set)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || !set || size <= DRIVE_SET_BYTES) return 0;

    const drive_session_id_t *id = &begin->session;
    const drive_target_update_t *update = &set->command.update;
    if (!drive_target_is_newer(id, last_target_seq, update) ||
        !begin->offer || begin->config.mode != DRIVE_MODE_PI ||
        !begin->base || begin->base > UINT32_MAX - (LINK44_SPAN - 1U) ||
        !set->index || set->index >= LINK44_COUNT || !set->ack_seq ||
        !set->command.remaining_ms || set->command.remaining_ms > DRIVE_TARGET_VALID_MS ||
        set->hold_ms >= DRIVE_TARGET_VALID_MS)
        return 0;

    const int left = update->target.left_cps;
    const int right = update->target.right_cps;
    if (left < -DRIVE_SET_MAX_CPS || left > DRIVE_SET_MAX_CPS ||
        right < -DRIVE_SET_MAX_CPS || right > DRIVE_SET_MAX_CPS)
        return 0;

    int n = snprintf(out, size,
        "SET,DV1,%c,%08lX,%08lX,%08lX,%08lX,%08lX,%03u,%+05d,%+05d,%08lX,%03u",
        id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R',
        (unsigned long)id->esp_boot, (unsigned long)id->stm_boot,
        (unsigned long)id->session_id, (unsigned long)(begin->base + set->index),
        (unsigned long)update->target_seq, (unsigned)set->command.remaining_ms,
        left, right, (unsigned long)set->ack_seq, (unsigned)set->hold_ms);

    if (n != DRIVE_SET_BYTES - 6 ||
        snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n)) != 6) {
        out[0] = '\0';
        return 0;
    }
    return DRIVE_SET_BYTES;
}

#endif
#endif
