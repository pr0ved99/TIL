#ifndef TMR_SPEED_CONTROLLER_H
#define TMR_SPEED_CONTROLLER_H

#include "../../../shared/speed_modes.h"

/* Speed calculations have no actuator or serial interface. */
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
                           uint16_t kp_milli, uint16_t cap_permille);

/* One zero-initialized loop per separately authorized session. Does not start
 * motors. Call at a joint speed update after the external owner has already
 * confirmed BOTH tracks rolling. */
speed_result_t speed_loop_attach(speed_loop_t *loop, speed_loop_config_t config, int32_t target_cps,
                        bool both_rolling, const duty_input_t *in, speed_clock_t speed, uint32_t now_ms);
/* Only after both sides roll. The normalized prior pair must match the
 * selected launch exactly. The PI configuration keeps its ordinary cap. */
speed_result_t speed_loop_attach_pivot(speed_loop_t *loop, speed_loop_config_t config, unsigned start_pm,
                        const duty_input_t *in, speed_clock_t speed, uint32_t now_ms);
speed_result_t speed_loop_update(speed_loop_t *loop, int32_t target_cps,
                        const duty_input_t *in, speed_clock_t speed, uint32_t now_ms);

typedef struct {
    char mode;
    int32_t integral[2];  /* micro-permille, each track accumulates separately */
    room_goal_t selected;
} speed_control_t;

static inline uint16_t speed_kp_milli(char mode)
{
    return mode == SPEED_MODE_OFF ? 0U : 100U;
}

speed_result_t motor_bench_pi(speed_control_t *ctl, unsigned side, int goal,
                              int left, int right, uint32_t elapsed_ms);

/* Called after the common startup and speed_loop_attach. The caller owns this state
 * and copies both objects before running a predictive KEEP check. */
speed_result_t update_speed_control(speed_loop_t *loop, speed_control_t *ctl, int32_t goal_cps,
                      const duty_input_t *in, speed_clock_t clock, uint32_t now_ms);

speed_result_t update_split_control(speed_loop_t *loop, speed_control_t *ctl, unsigned committed,
                             const duty_input_t *in, speed_clock_t clock, uint32_t now_ms);

speed_result_t update_room_control(speed_loop_t *loop, speed_control_t *ctl, uint32_t first_pwm_ms,
                            const duty_input_t *in, speed_clock_t clock, uint32_t now_ms);

#endif
