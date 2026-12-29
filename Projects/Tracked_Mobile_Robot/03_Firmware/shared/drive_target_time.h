#ifndef TMR_DRIVE_TARGET_TIME_H
#define TMR_DRIVE_TARGET_TIME_H

#include <stdint.h>
#include "drive_session.h"

enum { DRIVE_TARGET_VALID_MS = 200U };

typedef struct {
    drive_target_update_t update;
    uint16_t remaining_ms;
} drive_timed_target_t;

typedef enum {
    DRIVE_SET_EXPIRED,
    DRIVE_SET_IGNORE,
    DRIVE_SET_ACCEPT
} drive_set_action_t;

typedef struct {
    drive_set_action_t action;
    uint16_t remaining_ms;
} drive_set_check_t;

static inline uint16_t drive_remaining_ms(uint32_t budget_ms, uint64_t elapsed_ms)
{
    if (budget_ms > DRIVE_TARGET_VALID_MS || elapsed_ms >= budget_ms) return 0U;
    return (uint16_t)(budget_ms - elapsed_ms);
}

static inline drive_set_check_t drive_check_set(
    const drive_session_id_t *active, uint32_t last_target_seq,
    uint32_t active_left_ms, const drive_timed_target_t *next, uint64_t transit_ms)
{
    if (!active_left_ms || active_left_ms > DRIVE_TARGET_VALID_MS)
        return (drive_set_check_t){DRIVE_SET_EXPIRED, 0U};

    if (next && drive_target_is_newer(active, last_target_seq, &next->update)) {
        uint16_t left = drive_remaining_ms(next->remaining_ms, transit_ms);
        if (left) return (drive_set_check_t){DRIVE_SET_ACCEPT, left};
    }
    return (drive_set_check_t){DRIVE_SET_IGNORE, 0U};
}

#endif
