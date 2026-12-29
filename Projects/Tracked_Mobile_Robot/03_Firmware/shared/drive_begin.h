#ifndef TMR_DRIVE_BEGIN_H
#define TMR_DRIVE_BEGIN_H

#include <stdio.h>
#include <string.h>
#include "drive_session.h"
#include "drive_start_config.h"
#include "link44.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_session_id_t session;
    uint32_t base;
    uint32_t offer;
    char surface;
    drive_start_config_t config;
} drive_begin_t;

enum { DRIVE_BEGIN_BYTES = 121 };
_Static_assert(DRIVE_BEGIN_BYTES + 1 <= LINK44_SIZE, "DV1 BEGIN buffer");

static inline bool drive_begin_option(char out[4], bool automatic,
                                      unsigned value, unsigned limit)
{
    if (automatic) {
        if (value != 0U) return false;
        memcpy(out, "AUT", 4);
        return true;
    }
    return value <= limit && snprintf(out, 4, "%03u", value) == 3;
}

static inline bool drive_begin_axis(char out[20], const drive_pi_axis_t *axis)
{
    char ff[4];
    if (!axis->launch_pm || axis->launch_pm > TRK_MAX ||
        !axis->cap_pm || axis->cap_pm > TRK_MAX ||
        axis->kp_milli > 300U || axis->ki_milli > 500U ||
        !drive_begin_option(ff, axis->ff_auto, axis->ff_pm, axis->cap_pm))
        return false;

    return snprintf(out, 20, "%03u,%03u,%03u,%03u,%s",
                    (unsigned)axis->launch_pm, (unsigned)axis->cap_pm,
                    (unsigned)axis->kp_milli, (unsigned)axis->ki_milli, ff) == 19;
}

/* Return wire bytes including LF, excluding NUL. Zero means do not send. */
static inline int drive_format_begin(char *out, size_t size, const drive_begin_t * begin)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || size <= DRIVE_BEGIN_BYTES) return 0;

    const drive_session_id_t *id = &begin->session;
    const drive_start_config_t *cfg = &begin->config;
    if ((id->owner != DRIVE_OWNER_BROWSER && id->owner != DRIVE_OWNER_ROS2) ||
        !id->esp_boot || !id->stm_boot || !id->session_id || !begin->offer ||
        !begin->base || begin->base > UINT32_MAX - (LINK44_SPAN - 1U) ||
        (begin->surface != 'A' && begin->surface != 'G') ||
        cfg->mode != DRIVE_MODE_PI || cfg->boost_ms < 100U ||
        cfg->boost_ms > 500U || cfg->time_limit_s > 60U)
        return 0;

    char left[20], right[20], minus[4], plus[4];
    if (!drive_begin_axis(left, &cfg->left) || !drive_begin_axis(right, &cfg->right) ||
        !drive_begin_option(minus, cfg->auto_i_limits, cfg->i_minus_pm, TRK_MAX) ||
        !drive_begin_option(plus, cfg->auto_i_limits, cfg->i_plus_pm, TRK_MAX))
        return 0;

    int n = snprintf(out, size,
        "BEGIN,DV1,%c,%08lX,%08lX,%08lX,%08lX,%08lX,%c,I,%s,%s,%03u,%02u,%s,%s",
        id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R',
        (unsigned long)id->esp_boot, (unsigned long)id->stm_boot,
        (unsigned long)id->session_id, (unsigned long)begin->base,
        (unsigned long)begin->offer, begin->surface, left, right,
        (unsigned)cfg->boost_ms, (unsigned)cfg->time_limit_s, minus, plus);

    if (n != DRIVE_BEGIN_BYTES - 6 ||
        snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n)) != 6) {
        out[0] = '\0';
        return 0;
    }
    return DRIVE_BEGIN_BYTES;
}

#endif
#endif
