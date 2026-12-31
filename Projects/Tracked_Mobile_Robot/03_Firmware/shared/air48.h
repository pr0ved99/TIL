#ifndef TMR_AIR48_H
#define TMR_AIR48_H

#include <stdbool.h>
#include <stdint.h>

/* Explicit build option. No browser, UART command or persisted setting can enable it. */
#ifndef TMR_AIR48_ENABLED
#define TMR_AIR48_ENABLED 0
#endif
#if TMR_AIR48_ENABLED != 0 && TMR_AIR48_ENABLED != 1
#error "Invalid AS1 build selection"
#endif

#ifndef TMR_GROUND179_ENABLED
#define TMR_GROUND179_ENABLED 0
#endif
#ifndef TMR_GROUND180_ENABLED
#define TMR_GROUND180_ENABLED 0
#endif
#ifndef TMR_GROUND181_ENABLED
#define TMR_GROUND181_ENABLED 0
#endif
#ifndef TMR_AIR182_ENABLED
#define TMR_AIR182_ENABLED 0
#endif
#ifndef TMR_TRACK183_ENABLED
#define TMR_TRACK183_ENABLED 0
#endif
#if (TMR_TRACK183_ENABLED != 0 && TMR_TRACK183_ENABLED != 1) || \
    (TMR_AIR182_ENABLED != 0 && TMR_AIR182_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED != 0 && TMR_GROUND179_ENABLED != 1) || \
    (TMR_GROUND180_ENABLED != 0 && TMR_GROUND180_ENABLED != 1) || \
    (TMR_GROUND181_ENABLED != 0 && TMR_GROUND181_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED + TMR_GROUND180_ENABLED + TMR_GROUND181_ENABLED + \
     TMR_AIR48_ENABLED + TMR_AIR182_ENABLED + TMR_TRACK183_ENABLED > 1)
#error "Select at most one drive profile"
#endif
#define TMR_PIVOT_ENABLED (TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED)

/* AIR182 shares the command/feedback loop, never the pivot output pair. */
#define TMR_MANUAL_ENABLED (TMR_TRACK183_ENABLED || TMR_GROUND181_ENABLED || TMR_AIR182_ENABLED)
#define TMR_AXIS_CONTROL_ENABLED (TMR_TRACK183_ENABLED || TMR_PIVOT_ENABLED || TMR_AIR182_ENABLED)
#define TMR_DRIVE_LINK_ENABLED (TMR_AIR48_ENABLED || TMR_AXIS_CONTROL_ENABLED)

#if TMR_AXIS_CONTROL_ENABLED
enum { G179_START = 120, G179_CAP = 100, G179_GOAL = 400,
       G179_SECONDS = 5, G179_MAX_CPS = 1000, G179_DISTANCE = 2100, G179_SKEW = 100 };
#endif
#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
/* GD2, GD4 and AR1. Subtract in the unsigned domain to handle extreme raw counts
 * without signed overflow. Orient the right track by swapping the inputs. */
static inline bool g180_position(int64_t from, int64_t to, int32_t *pos)
{
    uint64_t distance = to < from ? (uint64_t)from - (uint64_t)to :
                                    (uint64_t)to - (uint64_t)from;
    if (distance >= G179_DISTANCE) return false;
    *pos = to < from ? -(int32_t)distance : (int32_t)distance;
    return true;
}
#endif

#if TMR_TRACK183_ENABLED
#include "track_control_config.h"
#define TMR_PAIR_DRIVE "true"
#define TMR_PAIR_NAME "TRK183"
#define TMR_EXCHANGE "TX1"
#define TMR_SELECT "BV,TX1_RUN"
#define TMR_HOLD "BV,TX1_HOLD"
#elif TMR_MANUAL_ENABLED
#define TMR_PAIR_DRIVE "true"
#if TMR_AIR182_ENABLED
#define TMR_PAIR_NAME "AIR182"
#define TMR_EXCHANGE "AR1"
#define TMR_SELECT "BV,AR1_S"
#define TMR_HOLD "BV,AR1_HOLD"
#define TMR_AXIS_TAG "A182S120200RGT"
#define TMR_MANUAL_KEY 'S'
#else
#define TMR_PAIR_NAME "MAN181"
#define TMR_EXCHANGE "GD4"
#define TMR_SELECT "BV,GD4_D"
#define TMR_HOLD "BV,GD4_HOLD"
#define TMR_AXIS_TAG "G181D120200MAN"
#define TMR_MANUAL_KEY 'D'
#endif

/* The right duty magnitude is the reference for both manual profiles. */
static inline int manual_left_pm(int pm)
{
    return TMR_AIR182_ENABLED ? 0 : pm;
}

enum { G181_MIN = 12,
       G181_MAX = 20 };
_Static_assert(sizeof(TMR_AXIS_TAG) == 15 && G181_MIN * 10 == G179_START &&
               G181_MAX == 20, "manual range");

/* D12A .. D20I or S12A .. S20I. Only commands from the current session may use these. */
static inline bool g181_action(char out[5], unsigned pct)
{
    if (pct < G181_MIN || pct > G181_MAX) return false;
    out[0] = TMR_MANUAL_KEY;
    out[1] = (char)('0' + pct / 10U);
    out[2] = (char)('0' + pct % 10U);
    out[3] = (char)('A' + pct - G181_MIN);
    out[4] = 0;
    return true;
}
#elif TMR_GROUND180_ENABLED
#define TMR_PAIR_NAME "GND180"
#define TMR_EXCHANGE "GD2"
#define TMR_SELECT "BV,GD2_D"
#define TMR_HOLD "BV,GD2_HOLD"
#define TMR_PAIR_DRIVE "true"
#define TMR_AXIS_TAG "G180D120200M50"
enum { G180_STEP = 10, G180_CAP = 200, G180_HALF_MS = 25, G180_MIN = 5,
       G180_LEVELS = 9, G180_LIMIT_MS = 500, G180_LEVEL_MS = 2 * G180_HALF_MS };
_Static_assert(sizeof(TMR_AXIS_TAG) == 15 && G179_START + (G180_LEVELS - 1) * G180_STEP == G180_CAP &&
               G180_LEVELS <= 9 && G180_LEVEL_MS * G180_LEVELS < G180_LIMIT_MS, "GD2 ramp");

/* M50 profile. P/Z carry the last powered levels, R the first hits.
 * Unequal P levels mean the LOWER side has already been set to zero.
 * A single altered level or kind must also fail the check character. */
static inline void g180_action(char out[5], char kind, unsigned left, unsigned right)
{
    out[0] = kind;
    out[1] = (char)('0' + left);
    out[2] = (char)('0' + right);
    out[3] = (char)('A' + ((unsigned)kind + 3U * left + 7U * right) % 23U);
    out[4] = 0;
}
#elif TMR_GROUND179_ENABLED
#define TMR_PAIR_NAME "GND179"
#define TMR_EXCHANGE "GD1"
#define TMR_SELECT "BV,GD1_D"
#define TMR_HOLD "BV,GD1_HOLD"
#define TMR_PAIR_DRIVE "true"
#define G179_TAG "G179D12040005S"
#define TMR_AXIS_TAG G179_TAG
_Static_assert(sizeof(G179_TAG) == 15, "GD1 selection size");
#elif TMR_AIR48_ENABLED
#define TMR_PAIR_NAME "AIR048"
#define TMR_EXCHANGE "AS1"
#define TMR_SELECT "BV,AS1_W"
#define TMR_HOLD "BV,AS1_HOLD"
#define TMR_PAIR_DRIVE "true"
#else
#define TMR_PAIR_NAME "SENSOR"
#define TMR_EXCHANGE "DS1"
#define TMR_SELECT "BV,LINK"
#define TMR_HOLD "BV,HOLD"
#define TMR_PAIR_DRIVE "false"
#endif

static inline bool air48_voltage(uint32_t a, uint32_t b)
{
    return a >= 10000000U && a <= 16000000U && b >= 10000000U && b <= 16000000U &&
        (a > b ? a - b : b - a) <= 100000U;
}
#endif
