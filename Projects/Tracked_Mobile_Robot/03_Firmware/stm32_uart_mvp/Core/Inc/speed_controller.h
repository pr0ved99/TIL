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
       MODE107_R280 = 'K', MODE107_R230 = 'L', MODE114_ROOM = 'N' };

static inline const char *name70(char mode)
{
    switch (mode) {
        case MODE70_OFF: return "OFF";
        case MODE70_P: return "P";
        case MODE70_PI: return "PI";
        case MODE104_SPLIT: return "PI_PAIR";
        case MODE107_R280: return "PI_R280";
        case MODE107_R230: return "PI_R230";
        case MODE114_ROOM: return "PI_ROOM";
        default: return NULL;
    }
}

/* Forward-only targets. Epoch = first nonzero DUTY_POINT, not ARM or KEEP. */
typedef struct { uint16_t id, left, right; } room_goal_t;

static inline room_goal_t room114(uint32_t ms)
{
    static const uint16_t path[30][3] = {
        {2597, 381, 500}, {2677, 434, 500}, {2758, 493, 500},
        {2838, 500, 463}, {2918, 500, 432}, {2999, 500, 425},
        {3079, 500, 403}, {3160, 500, 384}, {3240, 500, 376},
        {3321, 500, 368}, {3402, 500, 356}, {3482, 500, 357},
        {3562, 500, 345}, {3643, 500, 338}, {3723, 500, 323},
        {3804, 500, 318}, {3885, 500, 313}, {3967, 500, 305},
        {4048, 500, 300}, {4128, 500, 286}, {4208, 500, 271},
        {4288, 500, 278}, {4368, 500, 277}, {4448, 500, 281},
        {4529, 500, 256}, {4610, 500, 243}, {4691, 500, 230},
        {4771, 500, 249}, {4852, 500, 289}, {4933, 500, 277},
    };
    if (ms >= 5000U) return (room_goal_t){0, 0, 0};
    if (ms < path[0][0]) {
        unsigned left = ms < 1000U ? 500U :
                        ms >= 1700U ? 383U : 500U - 15U * (ms / 100U - 9U);
        return (room_goal_t){0, (uint16_t)left, 500};
    }
    unsigned i = 0;
    while (i + 1U < 30U && path[i + 1U][0] <= ms) ++i;
    return (room_goal_t){(uint16_t)(143U + i), path[i][1], path[i][2]};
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
    room_goal_t selected;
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

p67_result_t update_room114(p67_loop_t *loop, control70_t *ctl, uint32_t first_pwm,
                            const duty_input_t *in, p67_clock_t clock, uint32_t now);

#endif
