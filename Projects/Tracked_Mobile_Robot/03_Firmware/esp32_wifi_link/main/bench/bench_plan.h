#ifndef TMR_BENCH_PLAN_H
#define TMR_BENCH_PLAN_H

#include "../../../shared/air48.h"
#include "../../../shared/ground_pi.h"
#include "../../../shared/motor_bench.h"
#include "../../../shared/speed_modes.h"

/* The web protocol uses a distinct label for straight-line PI trials. */
#define BENCH_PI_LABEL "PI_GROUND"

static inline const char *bench_mode_label(char mode)
{
    return mode == SPEED_MODE_PI ? BENCH_PI_LABEL : speed_mode_name(mode);
}

typedef enum { DP_UP, DP_DOWN, DP_RESTART, DP_RESTART_DOWN, DP_SEEK, DP_SEEK_STEP } dp_mode_t;
typedef enum { DP_BOTH = 0, DP_LEFT, DP_RIGHT } dp_target_t;
typedef struct {
    dp_mode_t mode;
    dp_target_t target;
    int direction;
    uint16_t low, high, step; /* 1 = 0.1 percentage point */
    ground_profile_t ground;
    char ctl;
    unsigned track_pair;
    motor_bench_t air;
#if TMR_TRACK183_ENABLED
    track_control_plan_t track;
#endif
} dp_plan_t;

static inline bool bench_plan_valid(dp_plan_t plan)
{
    if (plan.air.tag[0]) {
        motor_bench_t p;
        if (!motor_bench_decode(plan.air.tag, &p)) return false;
        int first = motor_bench_level(p,1);
        return p.pi==plan.air.pi && p.side==plan.air.side && p.pattern==plan.air.pattern &&
               p.value==plan.air.value && p.run==plan.air.run && p.rest==plan.air.rest &&
               p.cycles==plan.air.cycles && !plan.track_pair && !plan.ground.cps && !plan.ctl &&
               (unsigned)plan.target == p.side && plan.mode == DP_DOWN &&
               plan.direction == (first < 0 ? -1 : 1) && plan.step == 1U &&
               plan.low == plan.high && plan.low == first*plan.direction;
    }
    return !plan.track_pair && plan.ctl == SPEED_MODE_PI && ground_valid(plan.ground) &&
           plan.mode == DP_DOWN && plan.target == DP_BOTH && plan.direction == 1 &&
           plan.low == ground_level_pm(plan.ground) && plan.high == plan.low && plan.step == 1U;
}

#endif
