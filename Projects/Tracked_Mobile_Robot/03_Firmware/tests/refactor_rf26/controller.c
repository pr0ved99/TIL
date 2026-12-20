/* The same input sequence drives the frozen and current public interfaces. */
#include "speed_controller.h"
#include <assert.h>
#include <stdio.h>

static void run(char mode, int goal)
{
    const int sign = goal > 0 ? 1 : -1;
    speed_control_t control = {.mode = mode};
    speed_loop_t loop = {0};
    speed_loop_config_t cfg = {.arm_seq = 1, .kp_milli = speed_kp_milli(mode), .cap_pm = 100};
    speed_clock_t clock = {0};
    duty_input_t in = {.valid = true, .permitted = true, .arm_seq = 1,
                       .applied = {sign * 90, sign * 90}, .cps = {goal, goal}};
    speed_result_t result = speed_loop_attach(&loop, cfg, goal, true, &in, clock, 0);
    assert(result.status == SPEED_LOOP_HOLD);
    for (unsigned index = 0; index < 47; ++index) {
        /* A complete window includes increases, decreases and clipped requests. */
        int left_counts = sign * (20 + (int)(index * 7 % 42));
        int right_counts = sign * (17 + (int)(index * 11 % 39));
        for (unsigned dt = 5; dt <= 100; dt += 5) {
            unsigned ms = index * 100 + dt;
            in.sample_ms = in.last_cmd_ms = ms;
            in.count[0] = loop.baseline[0] + left_counts * (int)dt / 100;
            in.count[1] = loop.baseline[1] + right_counts * (int)dt / 100;
            if (dt == 100) {
                in.cps[0] = left_counts * 10;
                in.cps[1] = right_counts * 10;
                clock.tim3_ms = clock.tim5_ms = ms;
            }
            if (mode == SPEED_MODE_ROOM) {
                result = update_room_control(&loop, &control, 0U - 200U, &in, clock, ms);
            } else if (split_minimum_cps(mode)) {
                result = update_split_control(&loop, &control, index, &in, clock, ms);
            } else {
                result = update_speed_control(&loop, &control, goal, &in, clock, ms);
            }
            assert(result.status == (dt == 100 ? SPEED_LOOP_COMPUTED : SPEED_LOOP_HOLD));
            printf("%c %d %u %d %d %d %d %d %u %u %u\n", mode, goal, ms, result.status,
                   result.pm[0], result.pm[1], control.integral[0], control.integral[1],
                   control.selected.id, control.selected.left, control.selected.right);
            in.applied[0] = result.pm[0];
            in.applied[1] = result.pm[1];
        }
    }
}

int main(void)
{
    for (unsigned ms = 0; ms <= 5000; ++ms) {
        room_goal_t g = room_goal_at_ms(ms);
        printf("ROOM %u %u %u %u\n", ms, g.id, g.left, g.right);
    }
    run(SPEED_MODE_OFF, 320);
    run(SPEED_MODE_P, 320);
    run(SPEED_MODE_PI, -300);
    run(SPEED_MODE_PI, 300);
    run(SPEED_MODE_PI, 400);
    run(SPEED_MODE_PI, 500);
    run(SPEED_MODE_SPLIT, 500);
    run(SPEED_MODE_RIGHT_280, 500);
    run(SPEED_MODE_RIGHT_230, 500);
    run(SPEED_MODE_ROOM, 500);
}
