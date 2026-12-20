#ifndef TMR_SPEED_CONTROLLER_H
#define TMR_SPEED_CONTROLLER_H

#include <stddef.h>
#ifndef TMR_SPEED_LOOP_H
#define TMR_SPEED_LOOP_H

/* SENSOR-LINK 67. Calculation only. No actuator or serial interface. */
#include "duty_trial.h"  /* existing count/CPS, time, permission and output snapshot */

typedef enum {
    SPEED_LOOP_IDLE, SPEED_LOOP_HOLD, SPEED_LOOP_COMPUTED, SPEED_LOOP_ZERO, SPEED_LOOP_CONFIG, SPEED_LOOP_NO_START,
    SPEED_LOOP_PERMISSION, SPEED_LOOP_TIMEOUT, SPEED_LOOP_POLL_GAP, SPEED_LOOP_SAMPLE, SPEED_LOOP_OUTPUT,
    SPEED_LOOP_DIRECTION, SPEED_LOOP_LOST_MOTION, SPEED_LOOP_NONPOSITIVE, SPEED_LOOP_REENTRY
} speed_status_t;

typedef struct {
    int16_t pm[2];           /* signed permille request, left then right */
    speed_status_t status;
} speed_result_t;

/* Use the two encoder_speed_t.last_sample_ms values, never the poll time. */
typedef struct { uint32_t tim3_ms, tim5_ms; } speed_clock_t;

typedef struct {
    uint32_t arm_seq;
    uint16_t kp_milli;       /* 75 = 0.075 permille per CPS */
    uint16_t cap_pm;         /* supplied ceiling, 1..100, no nonzero floor */
} speed_loop_config_t;

typedef struct {
    speed_loop_config_t config;
    duty_input_t last;
    int64_t baseline[2];
    uint32_t poll_ms, window_ms;
    int8_t direction;
    speed_result_t result;
} speed_loop_t;

/* Pure math for already moving tracks. Either invalid side cancels the pair. */
speed_result_t calculate_proportional_pwm(int32_t target_cps, int32_t left_cps, int32_t right_cps,
                           uint16_t kp_milli, uint16_t cap_pm);

/* One zero-initialized loop per separately authorized session. Does not start
 * motors. Call at a joint speed update after the external owner has already
 * confirmed BOTH tracks rolling. */
speed_result_t speed_loop_attach(speed_loop_t *loop, speed_loop_config_t config, int32_t target_cps,
                        bool both_rolling, const duty_input_t *in, speed_clock_t speed, uint32_t now_ms);
speed_result_t speed_loop_update(speed_loop_t *loop, int32_t target_cps,
                        const duty_input_t *in, speed_clock_t speed, uint32_t now_ms);

#endif


#ifndef TMR_SPEED_MODES_H
#define TMR_SPEED_MODES_H
#include <stddef.h>

/* Explicit tags. An uninitialized  transaction cannot fall back to OFF. */
enum { SPEED_MODE_OFF = 'O', SPEED_MODE_P = 'P', SPEED_MODE_PI = 'I', SPEED_MODE_SPLIT = 'J',
       SPEED_MODE_RIGHT_280 = 'K', SPEED_MODE_RIGHT_230 = 'L', SPEED_MODE_ROOM = 'N' };

static inline const char *speed_mode_name(char mode)
{
    switch (mode) {
        case SPEED_MODE_OFF: return "OFF";
        case SPEED_MODE_P: return "P";
        case SPEED_MODE_PI: return "PI";
        case SPEED_MODE_SPLIT: return "PI_PAIR";
        case SPEED_MODE_RIGHT_280: return "PI_R280";
        case SPEED_MODE_RIGHT_230: return "PI_R230";
        case SPEED_MODE_ROOM: return "PI_ROOM";
        default: return NULL;
    }
}

/* Forward-only targets. Epoch = first nonzero DUTY_POINT, not ARM or KEEP. */
typedef struct { uint16_t id, left, right; } room_goal_t;

static inline room_goal_t room_goal_at_ms(uint32_t ms)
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
static inline int split_minimum_cps(char mode)
{
    switch (mode) {
        case SPEED_MODE_SPLIT: return 320;
        case SPEED_MODE_RIGHT_280: return 280;
        case SPEED_MODE_RIGHT_230: return 230;
        default: return 0;
    }
}

/* Index zero is the shared start. Advance only on committed DRIVE reports. */
static inline int split_right_goal_cps(char mode, unsigned index)
{
    int minimum = split_minimum_cps(mode);
    if (!minimum || index >= 18U) return minimum;
    int next = 500 - 15 * (int)index;
    return next < minimum ? minimum : next;
}
#endif


typedef struct {
    char mode;
    int32_t integral[2];  /* micro-permille, each track accumulates separately */
    room_goal_t selected;
} speed_control_t;

static inline uint16_t speed_kp_milli(char mode)
{
    return mode == SPEED_MODE_OFF ? 0U : 100U;
}

/* Called after the common startup and speed_loop_attach. The caller owns this state
 * and copies both objects before running a predictive KEEP check. */
speed_result_t update_speed_control(speed_loop_t *loop, speed_control_t *ctl, int32_t goal,
                      const duty_input_t *in, speed_clock_t clock, uint32_t now);

speed_result_t update_split_control(speed_loop_t *loop, speed_control_t *ctl, unsigned committed,
                             const duty_input_t *in, speed_clock_t clock, uint32_t now);

speed_result_t update_room_control(speed_loop_t *loop, speed_control_t *ctl, uint32_t first_pwm,
                            const duty_input_t *in, speed_clock_t clock, uint32_t now);

#endif
