/* Offline input: new case, unclipped case, Kp x 1000, target, previous L/R CPS,
 * previous L/R PWM. Only the PC fixture synthesizes 5 ms counter snapshots. */
#include "speed_p67.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    p67_loop_t loop = {0};
    duty_input_t in = {0};
    uint32_t now = 0;
    int first, full, k, ref, l, r, prev_l, prev_r, n;
    while ((n = scanf("%d%d%d%d%d%d%d%d", &first, &full, &k, &ref, &l, &r,
                      &prev_l, &prev_r)) != EOF) {
        assert(n == 8 && k >= 0 && k <= 300);
        p67_result_t math = p67_calculate(ref, l, r, (uint16_t)k, 100);
        assert(math.status == P67_COMPUTED);
        if (full) {
            assert(l % 10 == 0 && r % 10 == 0);
            if (first) {
                now = 1000;
                loop = (p67_loop_t){0};
                in = (duty_input_t){
                    .permitted = true, .valid = true, .arm_seq = 123, .sample_ms = now,
                    .last_cmd_ms = now, .applied = {(int16_t)prev_l, (int16_t)prev_r},
                    .cps = {l, r}
                };
                p67_config_t cfg = {123, (uint16_t)k, 100};
                assert(p67_attach(&loop, cfg, ref, true, &in, (p67_clock_t){now, now}, now).status == P67_HOLD);
            }
            assert(in.applied[0] == prev_l && in.applied[1] == prev_r);
            int64_t a = in.count[0], b = in.count[1];
            for (int j = 1; j <= 20; ++j) {
                now += 5;
                in.sample_ms = now;
                in.count[0] = a + (int64_t)j * l / 200;
                in.count[1] = b + (int64_t)j * r / 200;
                if (j == 20) {
                    in.cps[0] = l;
                    in.cps[1] = r;
                    in.last_cmd_ms = now;
                }
                /* Only the final snapshot in the window can change the pair. */
                uint32_t t = j == 20 ? now : loop.window_ms;
                p67_result_t step = p67_update(&loop, ref, &in, (p67_clock_t){t, t}, now);
                if (j < 20) {
                    assert(step.status == P67_HOLD);
                    assert(step.pm[0] == prev_l && step.pm[1] == prev_r);
                } else {
                    assert(step.status == P67_COMPUTED);
                    assert(step.pm[0] == math.pm[0] && step.pm[1] == math.pm[1]);
                    in.applied[0] = step.pm[0];
                    in.applied[1] = step.pm[1];
                }
            }
        }
        printf("%d %d\n", math.pm[0], math.pm[1]);
    }
    return ferror(stdin) || ferror(stdout);
}
