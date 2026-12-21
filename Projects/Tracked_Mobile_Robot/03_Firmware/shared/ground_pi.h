#ifndef TMR_GROUND_PI_H
#define TMR_GROUND_PI_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include "motor_limits.h"

/* Both boards and the page use the same permitted pivot profile. */
#define GROUND_TURN_CPS 400
#define GROUND_TURN_SECONDS 5
#define GROUND_STRAIGHT_START_PM 90
#define GROUND_TURN_START_PM 100
#define GROUND_PI_MAX_PM 100
#define GROUND_BOOST_MS 500

/* The existing LL comparison stays independent of W, A and D.*/
#define GROUND_LIFTED_LEFT 'L'
#define GROUND_LIFTED_LEFT_PM 95
#define GROUND_LIFTED_RIGHT_PM 90
_Static_assert(GROUND_STRAIGHT_START_PM > 0 && GROUND_STRAIGHT_START_PM <= 100, "straight start");
_Static_assert(GROUND_TURN_START_PM > 0 && GROUND_TURN_START_PM <= GROUND_PI_MAX_PM, "turn default");
_Static_assert(GROUND_PI_MAX_PM == 100 && MOTOR_OUTPUT_MAX_DUTY_PERMILLE >= GROUND_PI_MAX_PM &&
               MOTOR_OUTPUT_MAX_DUTY_PERMILLE <= 999, "PI and Pnnn launch fields");
_Static_assert(GROUND_LIFTED_LEFT_PM == 95 && GROUND_LIFTED_RIGHT_PM == 90, "fixed lifted comparison");

typedef struct {
    unsigned seconds;
    int cps;
    unsigned limit;
    unsigned start_pm; /* Only A/D carry a selectable launch. */
    char turn; /* 0 straight, A and lifted L counterclockwise, D clockwise */
} ground_profile_t;

/* Keep G5,... unchanged. One damaged turn letter must not swap directions. */
/* Pnnn, binds launch to SELECT, START, KEEP and all replies. W/LL
 * omit this field. A pre-selector A/D frame is never a default request. */
static inline const char *ground_start_tag(unsigned pm, char tag[6])
{
    if (!pm) return "";
    if (pm > MOTOR_OUTPUT_MAX_DUTY_PERMILLE) return "P!,";
    char *p = tag;
    *p++ = 'P';
    if (pm >= 100U) *p++ = (char)('0' + pm / 100U);
    if (pm >= 10U) *p++ = (char)('0' + pm / 10U % 10U);
    *p++ = (char)('0' + pm % 10U);
    *p++ = ',';
    *p = 0;
    return tag;
}
#define GROUND_TRIAL_TAG "G%s%u,%d,%u,%s"
#define GROUND_TRIAL_ARGS(p) \
    ((p).turn == GROUND_LIFTED_LEFT ? "LL" : (p).turn == 'A' ? "AA" : (p).turn == 'D' ? "DD" : (p).turn ? "XX" : ""), \
    (p).seconds, (p).cps, (p).limit, ground_start_tag((p).start_pm, (char[6]){0})
enum {
    GROUND_FIRST_MS = 300U, GROUND_PERIOD_MS = 100U,
    GROUND_LAST_WINDOW_MS = 120U, GROUND_MAX_SECONDS = 5U,
    GROUND_REPORT_CAPACITY = (1000U * GROUND_MAX_SECONDS - GROUND_FIRST_MS) / GROUND_PERIOD_MS
};

#define GROUND_SPEED(cps, base) \
    _Static_assert((cps) >= 100 && (cps) <= 500 && (base) > 0 && (base) <= 100000, "PI target");
#define GROUND_TIME(sec, fixed, scale) \
    _Static_assert((sec) > 0 && (sec) <= GROUND_MAX_SECONDS && (fixed) > 0 && (scale) >= 0 && \
                   (fixed) + 500 * (scale) <= 2600, "PI time");
#include "ground_pi.def"
#undef GROUND_SPEED
#undef GROUND_TIME

static inline int32_t ground_base_milli(int32_t goal)
{
    switch (goal) {
#define GROUND_SPEED(cps, base) case cps: return base;
#define GROUND_TIME(sec, fixed, scale)
#include "ground_pi.def"
#undef GROUND_SPEED
#undef GROUND_TIME
    default: return 0;
    }
}

/* Zero means unsupported. The wire never supplies the count threshold. */
static inline unsigned ground_count_limit(unsigned seconds, int goal)
{
    if (!ground_base_milli(goal)) return 0U;
    switch (seconds) {
#define GROUND_SPEED(cps, base)
#define GROUND_TIME(sec, fixed, scale) case sec: return (fixed) + (scale) * (unsigned)goal;
#include "ground_pi.def"
#undef GROUND_SPEED
#undef GROUND_TIME
    default: return 0U;
    }
}

static inline bool ground_valid(ground_profile_t p)
{
    if (p.turn && ((p.turn != 'A' && p.turn != 'D' && p.turn != GROUND_LIFTED_LEFT) ||
                   p.seconds != GROUND_TURN_SECONDS || p.cps != GROUND_TURN_CPS))
        return false;
    if (p.turn == 'A' || p.turn == 'D') {
        if (!p.start_pm || p.start_pm > MOTOR_OUTPUT_MAX_DUTY_PERMILLE) return false;
    } else if (p.start_pm) return false;
    return p.limit > 0 && p.limit <= ground_count_limit(p.seconds, p.cps);
}

static inline char ground_motion(ground_profile_t p)
{
    return p.turn == GROUND_LIFTED_LEFT ? 'A' : p.turn ? p.turn : 'W';
}

/* The command carries one magnitude. LL alone has left override. */
static inline uint16_t ground_level_pm(ground_profile_t p)
{
    switch (p.turn) {
        case 0: return GROUND_STRAIGHT_START_PM;
        case 'A':
        case 'D': return (uint16_t)p.start_pm;
        case GROUND_LIFTED_LEFT: return GROUND_LIFTED_RIGHT_PM;
        default: return 0;
    }
}

static inline uint16_t ground_start_pm(ground_profile_t p, unsigned side)
{
    if (p.turn == GROUND_LIFTED_LEFT && side == 0U) return GROUND_LIFTED_LEFT_PM;
    return ground_level_pm(p);
}

static inline int ground_sign(ground_profile_t p, unsigned side)
{
    return (ground_motion(p) == 'A' && side == 0U) || (p.turn == 'D' && side == 1U) ? -1 : 1;
}

static inline bool ground_same(ground_profile_t a, ground_profile_t b)
{
    return a.turn == b.turn && a.start_pm == b.start_pm &&
           a.seconds == b.seconds && a.cps == b.cps && a.limit == b.limit;
}

static inline unsigned ground_ms(ground_profile_t p)
{
    return 1000U * p.seconds;
}

static inline unsigned ground_report_limit(ground_profile_t p)
{
    if (!ground_valid(p)) return 0;
    return (ground_ms(p) - GROUND_FIRST_MS) / GROUND_PERIOD_MS;
}

/* Every field is a positive decimal with no leading zero and a trailing comma.
 * The digit cap bounds arithmetic before profile validation. */
static inline bool ground_field(const char **ptr, unsigned *value)
{
    const char *s = *ptr;
    if (*s < '1' || *s > '9') return false;
    unsigned n = 0;
    do {
        if (n >= 1000U) return false;
        n = n * 10U + (unsigned)(*s++ - '0');
    } while (*s >= '0' && *s <= '9');
    if (*s != ',') return false;
    *ptr = s + 1;
    *value = n;
    return true;
}

/* Plain ACKs are allowed only by the caller for ARM, zero CMD and DISARM. */
static inline const char *ground_prefix(const char *line, ground_profile_t *out)
{
    *out = (ground_profile_t){0};
    if (*line != 'G') return line;
    ++line;
    char turn = 0;
    if (*line == 'A' || *line == 'D' || *line == GROUND_LIFTED_LEFT) {
        turn = *line++;
        if (*line++ != turn) return NULL;
    }
    unsigned seconds, cps, limit;
    if (!ground_field(&line, &seconds) || !ground_field(&line, &cps) ||
        !ground_field(&line, &limit)) return NULL;
    ground_profile_t p = {.seconds=seconds, .cps=(int)cps, .limit=limit, .turn=turn};
    if ((turn == 'A' || turn == 'D') &&
        (*line++ != 'P' || !ground_field(&line, &p.start_pm))) return NULL;
    if (!ground_valid(p)) return NULL;
    *out = p;
    return line;
}

#endif
