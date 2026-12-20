#ifndef TMR_BENCH_PLAN_H
#define TMR_BENCH_PLAN_H

#include "../../../shared/ground_pi.h"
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
} dp_plan_t;

static inline bool bench_plan_valid(dp_plan_t plan)
{
    return !plan.track_pair && plan.ctl == SPEED_MODE_PI && ground_valid(plan.ground) &&
           plan.mode == DP_DOWN && plan.target == DP_BOTH && plan.direction == 1 &&
           plan.low == 90U && plan.high == 90U && plan.step == 1U;
}

#endif
