/* PC-only test fixture and in-process bridge for the Python model. */
#include "speed_p67.h"
#include <assert.h>
#include <stddef.h>
#include <stdio.h>

static p67_loop_t loop;
static duty_input_t in;
static uint32_t now;
static const p67_config_t cfg = {.arm_seq = 42, .kp_milli = 100, .cap_pm = 100};
static unsigned checks;

static void expect(p67_result_t r, p67_status_t status, int l, int rgt)
{
    if (r.status != status || r.pm[0] != l || r.pm[1] != rgt)
        fprintf(stderr, "case %u actual %d %d %d expected %d %d %d\n",
                checks + 1, r.status, r.pm[0], r.pm[1], status, l, rgt);
    assert(r.status == status && r.pm[0] == l && r.pm[1] == rgt);
    ++checks;
}

/* The synthetic encoder reports the latest completed speed interval. */
static p67_clock_t stamp(void)
{
    uint32_t t = loop.result.status == P67_IDLE || in.sample_ms - loop.window_ms >= 100
               ? in.sample_ms : loop.window_ms;
    return (p67_clock_t){t, t};
}

static void init(uint32_t start, int dir)
{
    now = start;
    loop = (p67_loop_t){0};
    in = (duty_input_t){
        .arm_seq = cfg.arm_seq, .permitted = true, .valid = true,
        .cps = {dir * 300, dir * 300}, .applied = {(int16_t)(dir * 70), (int16_t)(dir * 70)},
        .last_cmd_ms = start, .sample_ms = start
    };
}

static void begin(uint32_t start, int dir)
{
    init(start, dir);
    expect(p67_attach(&loop, cfg, dir * 300, true, &in, stamp(), now), P67_HOLD, dir * 70, dir * 70);
}

static p67_result_t tick(uint32_t step, int target)
{
    now += step;
    in.sample_ms = now;
    p67_result_t result = p67_update(&loop, target, &in, stamp(), now);
    in.applied[0] = result.pm[0];
    in.applied[1] = result.pm[1];
    return result;
}

static void math_cases(void)
{
    for (int d = -1; d <= 1; d += 2) {
        int base = d == 1 ? 68 : 71;
        expect(p67_calculate(300*d, 280*d, 320*d, 100, 100), P67_COMPUTED,
               d * (base + 2), d * (base - 2));
        expect(p67_calculate(300*d, 280*d, 320*d, 0, 100), P67_COMPUTED, d*base, d*base);
        expect(p67_calculate(320*d, 10*d, 10*d, 300, 100), P67_COMPUTED, d*100, d*100);
        expect(p67_calculate(320*d, 10*d, 10*d, 300, 31), P67_COMPUTED, d*31, d*31);
        expect(p67_calculate(300*d, 500*d, 300*d, 100, 100), P67_COMPUTED, d*(base-20), d*base);
        expect(p67_calculate(300*d, 300*d, 0, 100, 100), P67_LOST_MOTION, 0, 0);
        expect(p67_calculate(300*d, -300*d, 280*d, 100, 100), P67_DIRECTION, 0, 0);
    }
    expect(p67_calculate(320, 300, 320, 100, 100), P67_COMPUTED, 72, 70);
    expect(p67_calculate(0, INT32_MAX, INT32_MIN, 999, 999), P67_ZERO, 0, 0);
    expect(p67_calculate(INT32_MIN, 1, 1, 100, 100), P67_CONFIG, 0, 0);
    expect(p67_calculate(-320, -320, INT32_MIN, 300, 100), P67_NONPOSITIVE, 0, 0);
    expect(p67_calculate(280, INT32_MAX, 280, 100, 100), P67_NONPOSITIVE, 0, 0);
    expect(p67_calculate(299, 300, 300, 100, 100), P67_CONFIG, 0, 0);
    expect(p67_calculate(300, 300, 300, 101, 100), P67_CONFIG, 0, 0);
    expect(p67_calculate(300, 300, 300, 100, 101), P67_CONFIG, 0, 0);
    expect(p67_calculate(300, 300, 300, 100, 0), P67_CONFIG, 0, 0);
}

static void guards(void)
{
    init(500, 1);
    expect(p67_update(&loop, 300, &in, stamp(), now), P67_IDLE, 0, 0);
    expect(p67_update(NULL, 300, &in, stamp(), now), P67_CONFIG, 0, 0);
    expect(p67_attach(NULL, cfg, 300, true, &in, stamp(), now), P67_CONFIG, 0, 0);
    expect(p67_attach(&loop, cfg, 300, false, &in, stamp(), now), P67_NO_START, 0, 0);
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_NO_START, 0, 0);
    init(500, 1);
    in.cps[1] = 0;
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_NO_START, 0, 0);
    init(500, 1);
    in.applied[0] = 0;
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_NO_START, 0, 0);
    init(500, 1);
    in.applied[1] = 101;
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_OUTPUT, 0, 0);
    init(500, -1);
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_DIRECTION, 0, 0);
    init(500, 1);
    in.last_cmd_ms = now - 299;
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_HOLD, 70, 70);
    expect(tick(1, 300), P67_TIMEOUT, 0, 0);
    init(500, 1);
    in.last_cmd_ms = now - 299;
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_HOLD, 70, 70);
    in.last_cmd_ms = now + 1;
    expect(tick(1, 300), P67_TIMEOUT, 0, 0); /* new command after a 300 ms gap */
    init(500, 1);
    in.last_cmd_ms = now - 300;
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_TIMEOUT, 0, 0);
    begin(500, 1);
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_REENTRY, 0, 0);
    begin(500, 1);
    expect(tick(0, 0), P67_ZERO, 0, 0);
    expect(tick(5, 300), P67_ZERO, 0, 0);
    begin(500, 1);
    in.permitted = false;
    expect(tick(1, 300), P67_PERMISSION, 0, 0);
    in.permitted = true;
    expect(tick(1, 300), P67_PERMISSION, 0, 0);
    begin(500, 1);
    ++in.arm_seq;
    expect(tick(1, 300), P67_PERMISSION, 0, 0);
    begin(500, 1);
    expect(p67_update(&loop, 300, NULL, stamp(), now), P67_PERMISSION, 0, 0);
    begin(500, 1);
    expect(tick(5, -300), P67_DIRECTION, 0, 0);
    begin(500, 1);
    expect(tick(5, 400), P67_CONFIG, 0, 0);
    begin(500, 1);
    in.applied[1] = 69;
    expect(tick(0, 300), P67_OUTPUT, 0, 0);
}

static void sensors(void)
{
    begin(500, 1);
    in.valid = false;
    expect(tick(0, 300), P67_SAMPLE, 0, 0);
    begin(500, 1);
    expect(p67_update(&loop, 300, &in, stamp(), 520), P67_HOLD, 70, 70);
    expect(p67_update(&loop, 300, &in, stamp(), 521), P67_SAMPLE, 0, 0);
    begin(500, 1);
    expect(tick(21, 300), P67_POLL_GAP, 0, 0);
    begin(500, 1);
    expect(p67_update(&loop, 300, &in, stamp(), 510), P67_HOLD, 70, 70);
    expect(tick(21, 300), P67_SAMPLE, 0, 0);
    begin(500, 1);
    in.sample_ms = 499;
    expect(p67_update(&loop, 300, &in, stamp(), now), P67_SAMPLE, 0, 0);
    begin(500, 1);
    ++in.count[0];
    expect(tick(0, 300), P67_SAMPLE, 0, 0);
    begin(500, 1);
    in.cps[1] = 400;
    expect(tick(0, 300), P67_SAMPLE, 0, 0);
    begin(500, 1);
    in.cps[1] = 0;
    expect(tick(5, 300), P67_LOST_MOTION, 0, 0);
    begin(500, -1);
    in.cps[1] = 30;
    expect(tick(5, -300), P67_DIRECTION, 0, 0);
    begin(500, -1);
    ++in.count[0];
    expect(tick(5, -300), P67_DIRECTION, 0, 0);
    begin(500, 1);
    for (int n = 1; n <= 5; ++n) {
        in.count[0] += 6;
        if (n < 5) expect(tick(20, 300), P67_HOLD, 70, 70);
        else expect(tick(20, 300), P67_LOST_MOTION, 0, 0);
    }
    init(500, 1);
    expect(p67_attach(&loop, cfg, 300, true, &in, (p67_clock_t){500,495}, now),
           P67_SAMPLE, 0, 0);
    begin(500, 1);
    in.sample_ms = 505;
    expect(p67_update(&loop, 300, &in, (p67_clock_t){505,505}, 505), P67_SAMPLE, 0, 0);
    for (unsigned mode = 0; mode < 3; ++mode) {
        begin(500, 1);
        for (int n = 0; n < 4; ++n) {
            in.count[0] += 6;
            in.count[1] += 6;
            expect(tick(20, 300), P67_HOLD, 70, 70);
        }
        in.sample_ms = 600;
        in.count[0] = in.count[1] = 30;
        p67_clock_t clock = {600, 600};
        if (mode == 0) clock.tim5_ms = 500;
        if (mode == 1) clock.tim3_ms = clock.tim5_ms = 500;
        if (mode == 2) in.cps[1] = 290;
        expect(p67_update(&loop, 300, &in, clock, 600), P67_SAMPLE, 0, 0);
    }
    /* Identical snapshots cannot advance the 100 ms window. */
    begin(UINT32_MAX - 70U, 1);
    for (int n = 1; n <= 19; ++n) {
        in.count[0] = n;
        in.count[1] = 2*n;
        expect(tick(5, 300), P67_HOLD, 70, 70);
        expect(tick(0, 300), P67_HOLD, 70, 70);
    }
    in.count[0] = 21;
    in.count[1] = 42;
    in.cps[0] = 200;
    in.cps[1] = 400;
    expect(tick(10, 300), P67_COMPUTED, 78, 58); /* 105 ms -> 200/400 CPS */
    expect(tick(0, 300), P67_HOLD, 78, 58);
    expect(tick(1, 0), P67_ZERO, 0, 0);
    init(500, 1);
    in.count[0] = INT64_MIN;
    expect(p67_attach(&loop, cfg, 300, true, &in, stamp(), now), P67_HOLD, 70, 70);
    for (int n = 0; n < 4; ++n) expect(tick(20, 300), P67_HOLD, 70, 70);
    in.count[0] = INT64_MAX;
    expect(tick(20, 300), P67_SAMPLE, 0, 0);
}

int main(void)
{
    math_cases();
    guards();
    sensors();
    printf("PASS %u C result checks including timing, rollover and paired cancellation\n", checks);
    return 0;
}
