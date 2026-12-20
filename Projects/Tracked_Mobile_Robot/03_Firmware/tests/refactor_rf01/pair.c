/* Native PC test. Exercise the saved controller, including the moving-window guard. */
#include "speed_controller.h"
#include <assert.h>
#include <string.h>

#ifdef REVIEW_VERSION
#define speed_loop_t p67_loop_t
#define speed_loop_config_t p67_config_t
#define speed_control_t control70_t
#define speed_result_t p67_result_t
#define speed_clock_t p67_clock_t
#define speed_loop_attach p67_attach
#define update_split_control update_split104
#define SPEED_MODE_SPLIT MODE104_SPLIT
#define SPEED_LOOP_HOLD P67_HOLD
#define SPEED_LOOP_COMPUTED P67_COMPUTED
#define SPEED_LOOP_LOST_MOTION P67_LOST_MOTION
#define speed_mode_name name70
#define GOAL(index) right_goal104(index)
#else
#define GOAL(index) split_right_goal_cps(SPEED_MODE_SPLIT, index)
#endif

int main(void)
{
    assert(!strcmp(speed_mode_name(SPEED_MODE_SPLIT), "PI_PAIR"));
#ifndef REVIEW_VERSION
    assert(!strcmp(speed_mode_name(SPEED_MODE_PI), "PI"));
    assert(speed_mode_name(0) == NULL);
#endif
    for (int n = 0; n <= 47; ++n)
        assert(GOAL(n) == (n >= 12 ? 320 : 500 - n * 15));

    speed_loop_t loop = {0};
    speed_control_t ctl = {.mode = SPEED_MODE_SPLIT};
    speed_loop_config_t cfg = {.arm_seq = 1, .kp_milli = 100, .cap_pm = 100};
    duty_input_t in = {.valid = true, .permitted = true, .arm_seq = 1,
                       .applied = {90, 90}, .cps = {500, 500}};
    speed_clock_t clock = {0, 0};
    speed_result_t result = speed_loop_attach(&loop, cfg, 500, true, &in, clock, 0);
    assert(result.status == SPEED_LOOP_HOLD);
    const int right_cps[] = {450, 300, 480};
    const int right_pm[] = {93, 100, 83};
    const int integral[] = {0, 700000, 700000, 200000};
    for (unsigned n = 0; n < 3; ++n) {
        for (unsigned dt = 5; dt <= 100; dt += 5) {
            unsigned now = n * 100 + dt;
            in.sample_ms = in.last_cmd_ms = now;
            in.count[0] = now / 2;
            in.count[1] = loop.baseline[1] + right_cps[n] * dt / 1000;
            if (dt == 100) {
                in.cps[1] = right_cps[n];
                clock.tim3_ms = clock.tim5_ms = now;
            }
            result = update_split_control(&loop, &ctl, n, &in, clock, now);
            assert(result.pm[0] == 90 && ctl.integral[0] == 0);
            if (dt < 100) {
                assert(result.status == SPEED_LOOP_HOLD);
                assert(result.pm[1] == in.applied[1] && ctl.integral[1] == integral[n]);
            } else {
                assert(result.status == SPEED_LOOP_COMPUTED);
                assert(result.pm[1] == right_pm[n] && ctl.integral[1] == integral[n+1]);
                in.applied[1] = result.pm[1];
            }
        }
    }
    in.sample_ms = in.last_cmd_ms = 305;
    in.cps[1] = 0;
    result = update_split_control(&loop, &ctl, 3, &in, clock, 305);
    assert(result.status == SPEED_LOOP_LOST_MOTION);
    assert(!result.pm[0] && !result.pm[1] && !ctl.integral[0] && !ctl.integral[1]);
    return 0;
}
