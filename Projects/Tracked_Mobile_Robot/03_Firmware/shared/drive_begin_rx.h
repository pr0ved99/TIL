#ifndef TMR_DRIVE_BEGIN_RX_H
#define TMR_DRIVE_BEGIN_RX_H

#include "drive_set_rx.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_begin_t begin;
    uint16_t crc;
} drive_rx_begin_t;

/* AUT nad an explicitly configured zero have different meanings. */
static inline bool drive_rx_option(const char *p, uint16_t limit,
                                   bool *automatic, uint16_t *value)
{
    *automatic = memcmp(p, "AUT,", 4) == 0;
    if (*automatic) {
        *value = 0;
        return true;
    }
    return drive_rx_decimal(p, 3, value) && *value <= limit;
}

static inline bool drive_rx_axis(const char *p, drive_pi_axis_t *axis)
{
    return drive_rx_decimal(p, 3, &axis->launch_pm) &&
           axis->launch_pm > 0U && axis->launch_pm <= TRK_MAX &&
           drive_rx_decimal(p + 4, 3, &axis->cap_pm) &&
           axis->cap_pm > 0U && axis->cap_pm <= TRK_MAX &&
           drive_rx_decimal(p + 8, 3, &axis->kp_milli) && axis->kp_milli <= 300U &&
           drive_rx_decimal(p + 12, 3, &axis->ki_milli) && axis->ki_milli <= 500U &&
           drive_rx_option(p + 16, axis->cap_pm, &axis->ff_auto, &axis->ff_pm);
}

/* Decode only. No session change, deadline renewal or motor output. */
static inline bool drive_decode_begin(const char *wire, size_t len, drive_rx_begin_t *out)
{
    _Static_assert(DRIVE_BEGIN_BYTES == 121, "Review DV1 BEGIN offsets");
    if (!out || len != DRIVE_BEGIN_BYTES) return false;
    const drive_rx_frame_t frame = drive_check_frame(wire, len);
    if (frame.kind != DRIVE_RX_BEGIN) return false;

    drive_rx_begin_t next = {0};
    drive_begin_t *b = &next.begin;
    drive_start_config_t *cfg = &b->config;
    b->session.owner = wire[10] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
    if (!drive_rx_number(wire + 12, &b->session.esp_boot) ||
        !drive_rx_number(wire + 21, &b->session.stm_boot) ||
        !drive_rx_number(wire + 30, &b->session.session_id) ||
        !drive_rx_number(wire + 39, &b->base) || !drive_base_valid(b->base) ||
        !drive_rx_number(wire + 48, &b->offer))
        return false;

    b->surface = wire[57];
    if ((b->surface != 'A' && b->surface != 'G') || memcmp(wire + 58, ",I,", 3) != 0)
        return false;
    cfg->mode = DRIVE_MODE_PI;

    bool plus_auto;
    if (!drive_rx_axis(wire + 61, &cfg->left) ||
        !drive_rx_axis(wire + 81, &cfg->right) ||
        !drive_rx_decimal(wire + 101, 3, &cfg->boost_ms) ||
        cfg->boost_ms < 100U || cfg->boost_ms > 500U ||
        !drive_rx_decimal(wire + 105, 2, &cfg->time_limit_s) || cfg->time_limit_s > 60U ||
        !drive_rx_option(wire + 108, TRK_MAX, &cfg->auto_i_limits, &cfg->i_minus_pm) ||
        !drive_rx_option(wire + 112, TRK_MAX, &plus_auto, &cfg->i_plus_pm) ||
        cfg->auto_i_limits != plus_auto)
        return false;

    next.crc = frame.crc;
    *out = next;
    return true;
}

#endif
#endif
