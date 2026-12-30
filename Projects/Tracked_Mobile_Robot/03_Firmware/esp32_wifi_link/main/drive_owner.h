#ifndef TMR_ESP_DRIVE_OWNER_H
#define TMR_ESP_DRIVE_OWNER_H

#include "wifi_control_owner.h"
#include "../../shared/drive_feedback_history.h"

#if TMR_TRACK183_ENABLED

typedef enum {
    DRIVE_IDLE = 0,
    DRIVE_OPENING,
    DRIVE_ACTIVE,
    DRIVE_CLOSING
} drive_owner_phase_t;

typedef struct {
    wifi_control_owner_t slot;
    drive_session_id_t session;
    drive_owner_phase_t phase;
} drive_owner_state_t;

/* One instance under s_stm_lock. Initialize slot once per ESP boot. */
static inline bool drive_owner_reserve(drive_owner_state_t *s, drive_owner_t owner,
                                       uint32_t client, uint32_t stm_boot, bool ready)
{
    if (!s || !ready || s->phase != DRIVE_IDLE || !s->slot.boot_id || !stm_boot ||
        (owner != DRIVE_OWNER_BROWSER && owner != DRIVE_OWNER_ROS2)) return false;

    uint32_t id;
    if (wifi_control_owner_reserve(&s->slot, client, &id) != WIFI_OWNER_OK) return false;
    s->session = (drive_session_id_t){owner, s->slot.boot_id, stm_boot, id};
    s->phase = DRIVE_OPENING;
    return true;
}

static inline bool drive_owner_can_set(const drive_owner_state_t *s, uint32_t client,
                                       const drive_session_id_t *id)
{
    return s && s->phase == DRIVE_ACTIVE && drive_session_matches(&s->session, id) &&
           wifi_control_owner_matches(&s->slot, id->esp_boot, client, id->session_id);
}

static inline void drive_owner_close(drive_owner_state_t *s)
{
    if (!s || s->phase == DRIVE_IDLE) return;
    wifi_control_owner_revoke(&s->slot);
    s->phase = DRIVE_CLOSING;
}

/* Use accepted history only. Pass NULL until post-end stillness is verified. */
static inline void drive_owner_sync(drive_owner_state_t *s, const drive_feedback_history_t *h,
                                    const drive_session_id_t *still)
{
    if (!s || !h || !h->last.reply_seq || s->phase == DRIVE_IDLE) return;
    const drive_feedback_t *r = &h->last.report;
    if (!drive_session_matches(&s->session, &r->session)) return;

    if (r->end_reason != DRIVE_END_NONE) {
        drive_owner_close(s);
        if (drive_end_stop_reported(&s->session, r) && drive_session_matches(&s->session, still)) {
            s->session = (drive_session_id_t){0};
            s->phase = DRIVE_IDLE;
        }
    } else if (s->phase == DRIVE_OPENING && h->last.kind == 'A' &&
               h->ack_seq == 1U && h->last.reply_seq == 1U && r->state == DRIVE_REPLY_NONE) {
        s->phase = DRIVE_ACTIVE;
    }
}

#endif
#endif
