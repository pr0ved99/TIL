/* Host only. Exercise the PI bounds independently of the PWM hardware. */
#include "speed_controller.c"
#include <assert.h>
#include <stdio.h>

static speed_result_t step(speed_control_t *ctl, int left_goal, int right_goal, int l, int r)
{
    speed_result_t out = apply_pi_targets(ctl, left_goal, right_goal, l, r, 100, 100,
                                          (speed_result_t){.status = SPEED_LOOP_COMPUTED});
    assert(out.status == SPEED_LOOP_COMPUTED);
    return out;
}

static void check_limits(void)
{
    speed_control_t ctl = {.mode = SPEED_MODE_PI};
    for (int n = 1; n <= 14; n++) {
        step(&ctl, 400, 400, 350, 450);
        assert(ctl.integral[0] == (n < 12 ? n : 12) * SCALE);
        assert(ctl.integral[1] == -(n < 10 ? n : 10) * SCALE);
    }
    speed_result_t out = step(&ctl, 400, 400, 400, 400);
    assert(out.pm[0] == 91 && out.pm[1] == 69);
    step(&ctl, 400, 400, 450, 350);
    assert(ctl.integral[0] == 11 * SCALE && ctl.integral[1] == -9 * SCALE);
    /* +11 to +12 would cross the final ceiling. Freeze only the left side. */
    out = step(&ctl, 400, 400, 300, 350);
    assert(ctl.integral[0] == 11 * SCALE && ctl.integral[1] == -8 * SCALE);
    assert(out.pm[0] == 100 && out.pm[1] == 76);
    step(&ctl, 400, 400, 450, 400);
    assert(ctl.integral[0] == 10 * SCALE);
    for (int n = 0; n < 22; n++) step(&ctl, 400, 400, 450, 350);
    assert(ctl.integral[0] == -10 * SCALE && ctl.integral[1] == 12 * SCALE);

    /* An error on the second track must discard the first track's proposal. */
    out = apply_common_target(&ctl, 400, 350, 1250, 100, 100,
                              (speed_result_t){.status = SPEED_LOOP_COMPUTED});
    assert(out.status == SPEED_LOOP_NONPOSITIVE && !out.pm[0] && !out.pm[1]);
    assert(!ctl.integral[0] && !ctl.integral[1]);
}

static void check_default(char mode, int l, int r)
{
    speed_control_t ctl = {.mode = mode};
    const int delta = l > 0 ? 50 : -50;
    for (int n = 0; n < 14; n++) step(&ctl, l, r, l - delta, r - delta);
    assert(ctl.integral[0] == 10 * SCALE && ctl.integral[1] == 10 * SCALE);
}

static void check_stop(speed_status_t why)
{
    speed_control_t ctl = {.mode = SPEED_MODE_PI, .integral = {12*SCALE, 11*SCALE}};
    speed_loop_t loop = {0};
    speed_loop_config_t cfg = {.arm_seq = 1, .kp_milli = 100, .cap_pm = 100};
    speed_clock_t clock = {.tim3_ms = 500, .tim5_ms = 500};
    duty_input_t in = {.valid = true, .permitted = true, .arm_seq = 1,
                       .sample_ms = 500, .last_cmd_ms = 500,
                       .applied = {91, 90}, .cps = {400, 400}};
    if (why == SPEED_LOOP_TIMEOUT) in.last_cmd_ms = 205;
    assert(speed_loop_attach(&loop, cfg, 400, true, &in, clock, 500).status == SPEED_LOOP_HOLD);
    in.sample_ms = 505;
    if (why == SPEED_LOOP_LOST_MOTION) in.cps[1] = 0;
    if (why == SPEED_LOOP_PERMISSION) in.permitted = false;
    if (why == SPEED_LOOP_OUTPUT) in.applied[1]--;
    if (why == SPEED_LOOP_SAMPLE) clock.tim5_ms--;
    speed_result_t out = update_speed_control(&loop, &ctl, 400, &in, clock, 505);
    assert(out.status == why && !out.pm[0] && !out.pm[1]);
    assert(!ctl.mode && !ctl.integral[0] && !ctl.integral[1]);
}

int main(void)
{
    check_limits();
    check_default(SPEED_MODE_PI, 300, 300);
    check_default(SPEED_MODE_PI, -300, -300);
    check_default(SPEED_MODE_ROOM, 400, 400);
    check_default(SPEED_MODE_PI, 400, 300);
    check_default(SPEED_MODE_PI, 300, 400);
    check_stop(SPEED_LOOP_TIMEOUT);
    check_stop(SPEED_LOOP_LOST_MOTION);
    check_stop(SPEED_LOOP_PERMISSION);
    check_stop(SPEED_LOOP_OUTPUT);
    check_stop(SPEED_LOOP_SAMPLE);
    puts("PASS +12/-10, independent tracks, 91/69, saturation and unwind, defaults, fault resets");
}
