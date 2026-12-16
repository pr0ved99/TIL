/* Use the unchanged encoder arithmetic on the host. Two timers, no HAL.
 * A made-up change of speed at 200 ms illustrates differing time windows. */
#include "speed_p67.h"
#include "encoder_speed.h"
#include <assert.h>
#include <stdio.h>

static uint32_t raw(unsigned side, int dir, uint32_t ms)
{
    uint32_t amount = ms <= 200 ? 300U * ms / 1000U : 60U + 180U * (ms - 200U) / 1000U;
    int polarity = side ? dir : -dir; /* TIM3 is reversed on the vehicle. */
    uint32_t value = polarity > 0 ? amount : 0U - amount;
    return side ? value : value & UINT16_MAX;
}

static void example(int dir, uint32_t offset)
{
    encoder_speed_t enc[2];
    assert(encoder_speed_init(&enc[0], ENCODER_COUNTER_WIDTH_16, 0, 0, 100));
    assert(encoder_speed_init(&enc[1], ENCODER_COUNTER_WIDTH_32, 0, 0, 100));
    p67_loop_t loop = {0};
    p67_config_t cfg = {.arm_seq = 8, .kp_milli = 100, .cap_pm = 100};
    duty_input_t in = {.valid = true, .permitted = true, .arm_seq = 8,
                       .applied = {(int16_t)(dir * 70), (int16_t)(dir * 70)}};
    const uint32_t first = 100U + offset;
    const uint32_t aligned = offset ? 200U : 100U;
    int observed = 0, shifted = 0, reported_pm = 0, shifted_pm = 0;
    for (uint32_t t = 5; t <= aligned + 100U; t += 5) {
        in.sample_ms = in.last_cmd_ms = t;
        for (unsigned s = 0; s < 2; ++s) {
            uint32_t counter = raw(s, dir, t);
            bool fresh = encoder_speed_update(&enc[s], counter, t);
            assert(fresh == (t % 100U == 0));
            int64_t count;
            assert(encoder_speed_snapshot(&enc[s], counter, &count));
            in.count[s] = s ? count : -count;
            in.cps[s] = (s ? 1 : -1) * (int32_t)enc[s].counts_per_second;
        }
        p67_clock_t clocks = {enc[0].last_sample_ms, enc[1].last_sample_ms};
        if (t == first && offset != 0) {
            p67_loop_t premature = {0};
            p67_result_t early = p67_attach(&premature, cfg, dir * 300, true, &in, clocks, t);
            assert(early.status == P67_SAMPLE && early.pm[0] == 0 && early.pm[1] == 0);
        }
        if (t == first + 100U) {
            /* What a separate, phase-shifted 100 ms counter would see. */
            shifted = dir * (int)(raw(1, 1, t) - raw(1, 1, first)) * 10;
            observed = in.cps[0];
            assert(observed == dir * 300 && in.cps[1] == observed);
            reported_pm = p67_calculate(300 * dir, observed, observed, 100, 100).pm[0];
            shifted_pm = p67_calculate(300 * dir, shifted, shifted, 100, 100).pm[0];
            if (!offset) assert(shifted == observed && reported_pm == shifted_pm);
            if (offset == 50) assert(shifted == 240 * dir && shifted_pm - reported_pm == dir * 6);
        }
        /* Separate valid fixture, never resume the one that rejected attachment. */
        if (t < aligned) continue;
        p67_result_t r = t == aligned ? p67_attach(&loop, cfg, dir * 300, true, &in, clocks, t)
                                      : p67_update(&loop, dir * 300, &in, clocks, t);
        if (t < aligned + 100U) {
            assert(r.status == P67_HOLD && r.pm[0] == 70 * dir && r.pm[1] == 70 * dir);
            continue;
        }
        assert(r.status == P67_COMPUTED && r.pm[0] == r.pm[1]);
        assert(in.cps[0] == dir * (offset ? 180 : 300) && in.cps[0] == in.cps[1]);
        assert(r.pm[0] == p67_calculate(dir * 300, in.cps[0], in.cps[1], 100, 100).pm[0]);
        printf("%d,%u,100,200,%u,%u,%d,%d,%d,%d,%u,%u,%d,%d\n", dir, (unsigned)offset,
               (unsigned)first, (unsigned)(first + 100), observed, shifted, reported_pm,
               shifted_pm, (unsigned)aligned, (unsigned)t, (int)in.cps[0], (int)r.pm[0]);
    }
}

int main(void)
{
    puts("direction,phase_ms,cps_begin,cps_end,count_begin,count_end,reported_cps,derived_cps,via_report_pm,via_count_pm,aligned_begin,aligned_end,aligned_cps,aligned_request_pm");
    for (int d = -1; d <= 1; d += 2)
        for (uint32_t offset = 0; offset < 100; offset += 5) example(d, offset);
    return ferror(stdout);
}
