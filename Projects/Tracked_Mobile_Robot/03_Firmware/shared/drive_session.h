#ifndef TMR_DRIVE_SESSION_H
#define TMR_DRIVE_SESSION_H

#include <stdbool.h>
#include <stdint.h>
#include "drive_speed_target.h"

typedef enum {
    DRIVE_OWNER_NONE = 0,
    DRIVE_OWNER_BROWSER,
    DRIVE_OWNER_ROS2
} drive_owner_t;

typedef struct {
    drive_owner_t owner;
    uint32_t esp_boot;
    uint32_t stm_boot;
    uint32_t session_id;
} drive_session_id_t;

typedef struct {
    drive_session_id_t session;
    uint32_t target_seq;
    drive_speed_target_t target;
} drive_target_update_t;

static inline bool drive_session_matches(const drive_session_id_t *active,
                                         const drive_session_id_t *received)
{
    if (!active || !received) return false;
    if (active->owner != DRIVE_OWNER_BROWSER &&
        active->owner != DRIVE_OWNER_ROS2) return false;

    return active->owner == received->owner &&
           active->esp_boot != 0U && active->esp_boot == received->esp_boot &&
           active->stm_boot != 0U && active->stm_boot == received->stm_boot &&
           active->session_id != 0U && active->session_id == received->session_id;
}

/* Order only. The caller checks expiry and limits before committing a pair. */
static inline bool drive_target_is_newer(const drive_session_id_t *active,
                                         uint32_t last_target_seq,
                                         const drive_target_update_t *update)
{
    return update && drive_session_matches(active, &update->session) &&
           update->target_seq > last_target_seq;
}

#endif
