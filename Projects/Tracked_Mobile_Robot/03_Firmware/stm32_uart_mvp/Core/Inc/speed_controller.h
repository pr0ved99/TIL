#ifndef TMR_SPEED70_H
#define TMR_SPEED70_H

#include <stddef.h>
#ifndef TMR_SPEED_P67_H
#define TMR_SPEED_P67_H

/* SENSOR-LINK 67. Calculation only. No actuator or serial interface. */
#include "duty_trial.h"  /* existing count/CPS, time, permission and output snapshot */

typedef enum {
    P67_IDLE, P67_HOLD, P67_COMPUTED, P67_ZERO, P67_CONFIG, P67_NO_START,
    P67_PERMISSION, P67_TIMEOUT, P67_POLL_GAP, P67_SAMPLE, P67_OUTPUT,
    P67_DIRECTION, P67_LOST_MOTION, P67_NONPOSITIVE, P67_REENTRY
} p67_status_t;

typedef struct {
    int16_t pm[2];           /* signed permille request, left then right */
    p67_status_t status;
} p67_result_t;

/* Use the two encoder_speed_t.last_sample_ms values, never the poll time. */
typedef struct { uint32_t tim3_ms, tim5_ms; } p67_clock_t;

typedef struct {
    uint32_t arm_seq;
    uint16_t kp_milli;       /* 75 = 0.075 permille per CPS */
    uint16_t cap_pm;         /* supplied ceiling, 1..100, no nonzero floor */
} p67_config_t;

typedef struct {
    p67_config_t config;
    duty_input_t last;
    int64_t baseline[2];
    uint32_t poll_ms, window_ms;
    int8_t direction;
    p67_result_t result;
} p67_loop_t;

/* Pure math for already moving tracks. Either invalid side cancels the pair. */
p67_result_t p67_calculate(int32_t target_cps, int32_t left_cps, int32_t right_cps,
                           uint16_t kp_milli, uint16_t cap_pm);

/* One zero-initialized loop per separately authorized session. Does not start
 * motors. Call at a joint speed update after the external owner has already
 * confirmed BOTH tracks rolling. */
p67_result_t p67_attach(p67_loop_t *loop, p67_config_t config, int32_t target_cps,
                        bool both_rolling, const duty_input_t *in, p67_clock_t speed, uint32_t now_ms);
p67_result_t p67_update(p67_loop_t *loop, int32_t target_cps,
                        const duty_input_t *in, p67_clock_t speed, uint32_t now_ms);

#endif


#ifndef TMR_TAGS70_H
#define TMR_TAGS70_H
#include <stddef.h>

/* Explicit tags. An uninitialized  transaction cannot fall back to OFF. */
enum { MODE70_OFF = 'O', MODE70_P = 'P', MODE70_PI = 'I', MODE104_SPLIT = 'J',
       MODE107_R280 = 'K', MODE107_R230 = 'L' };

static inline const char *name70(char mode)
{
    switch (mode) {
        case MODE70_OFF: return "OFF";
        case MODE70_P: return "P";
        case MODE70_PI: return "PI";
        case MODE104_SPLIT: return "PI_PAIR";
        case MODE107_R280: return "PI_R280";
        case MODE107_R230: return "PI_R230";
        default: return NULL;
    }
}

/* One tag per fixed forward profile. Other modes cannot request a split. */
static inline int split_floor107(char mode)
{
    switch (mode) {
        case MODE104_SPLIT: return 320;
        case MODE107_R280: return 280;
        case MODE107_R230: return 230;
        default: return 0;
    }
}

/* Index zero is the shared start. Advance only on committed DRIVE reports. */
static inline int right_goal107(char mode, unsigned index)
{
    int minimum = split_floor107(mode);
    if (!minimum || index >= 18U) return minimum;
    int next = 500 - 15 * (int)index;
    return next < minimum ? minimum : next;
}
#endif


typedef struct {
    char mode;
    int32_t integral[2];  /* micro-permille, each track accumulates separately */
} control70_t;

static inline uint16_t gain70(char mode)
{
    return mode == MODE70_OFF ? 0U : 100U;
}

/* Called after the common startup and p67_attach. The caller owns this state
 * and copies both objects before running a predictive KEEP check. */
p67_result_t update70(p67_loop_t *loop, control70_t *ctl, int32_t goal,
                      const duty_input_t *in, p67_clock_t clock, uint32_t now);

p67_result_t update_split104(p67_loop_t *loop, control70_t *ctl, unsigned committed,
                             const duty_input_t *in, p67_clock_t clock, uint32_t now);

#endif
