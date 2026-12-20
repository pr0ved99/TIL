#ifndef TMR_MOTOR_BENCH_H
#define TMR_MOTOR_BENCH_H
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "ground_pi.h"

/* Separate, lifted-only test contract. This never changes the ground profiles.
 * MX + U/P (fixed duty/PI) + B/L/R + F/R/C + value + run + rest + cycles
 * + two decimal check digits. The last two detect transcription errors only. */
#define MOTOR_BENCH_MIN_PM 50
#define MOTOR_BENCH_MAX_PM 120
#define MOTOR_BENCH_PI_CAP 100
#define MOTOR_BENCH_START 90
#define MOTOR_BENCH_MIN_RUN 5
#define MOTOR_BENCH_MIN_REST 3
#define MOTOR_BENCH_MAX_SEC 60
#define MOTOR_BENCH_PI_MARGIN 100
#define MOTOR_BENCH_MAX_CPS 1000
#define MOTOR_BENCH_SKEW 100
#define MOTOR_BENCH_TAG_LEN 14

typedef struct {
    char tag[MOTOR_BENCH_TAG_LEN + 1];
    unsigned side, value, run, rest, cycles;
    bool pi;
    char pattern;
} motor_bench_t;

static inline bool motor_bench_decode(const char *tag, motor_bench_t *out)
{
    if (!tag || !out || strncmp(tag, "MX", 2) ||
        (tag[2] != 'P' && tag[2] != 'U') ||
        (tag[3] != 'B' && tag[3] != 'L' && tag[3] != 'R') ||
        (tag[4] != 'F' && tag[4] != 'R' && tag[4] != 'C')) return false;
    unsigned sum = 0;
    for (unsigned i = 0; i < MOTOR_BENCH_TAG_LEN; ++i) {
        if (i >= 5 && (tag[i] < '0' || tag[i] > '9')) return false;
        if (i < 12) sum += (i + 1U) * (unsigned char)tag[i];
    }
    if (sum % 97U != (unsigned)((tag[12]-'0')*10 + tag[13]-'0')) return false;
    motor_bench_t p = {
        .side = tag[3]=='L' ? 1U : tag[3]=='R' ? 2U : 0U,
        .value = (unsigned)((tag[5]-'0')*100 + (tag[6]-'0')*10 + tag[7]-'0'),
        .run = (unsigned)((tag[8]-'0')*10 + tag[9]-'0'),
        .rest = (unsigned)(tag[10]-'0'), .cycles = (unsigned)(tag[11]-'0'),
        .pi = tag[2]=='P', .pattern = tag[4]
    };
    if (p.pi ? !ground_base_milli((int)p.value) :
        (p.value < MOTOR_BENCH_MIN_PM || p.value > MOTOR_BENCH_MAX_PM)) return false;
    if (p.run < MOTOR_BENCH_MIN_RUN || p.run > MOTOR_BENCH_MAX_SEC) return false;
    if (p.pattern == 'C') {
        if (p.rest < MOTOR_BENCH_MIN_REST || !p.cycles || 2U * (p.run + p.rest) * p.cycles > MOTOR_BENCH_MAX_SEC)
            return false;
    } else if (p.rest || p.cycles != 1) return false;
    memcpy(p.tag, tag, MOTOR_BENCH_TAG_LEN);
    *out = p;
    return true;
}

static inline bool motor_bench_side(motor_bench_t p, unsigned side)
{
    return !p.side || p.side == side + 1U;
}

static inline unsigned motor_bench_points(motor_bench_t p)
{
    return p.pattern=='C' ? 4U * p.cycles : 2U;
}

static inline int motor_bench_level(motor_bench_t p, unsigned point)
{
    if (!(point & 1U)) return 0;
    int magnitude = p.pi ? MOTOR_BENCH_START : (int)p.value;
    return p.pattern=='R' || (p.pattern=='C' && point%4U==3U) ? -magnitude : magnitude;
}

/* Bound each leg, including an independent speed cutout. A reversal
 * never subtracts the previous leg's travel from the new budget. */
static inline unsigned motor_bench_limit(motor_bench_t p)
{
    return p.pi ? p.run * p.value + MOTOR_BENCH_PI_MARGIN : p.run * MOTOR_BENCH_MAX_CPS;
}
#endif
