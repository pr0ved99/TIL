/* PC fixture. Include the production guard verbatim, with no motor or HAL APIs. */
#include <stdio.h>
#include "duty_trial.h"
#include "motor_bench.h"

static motor_bench_t air_plan;
static unsigned bench_index = 1;
static int16_t air_pwm[2];
static uint32_t encoder_snapshot_ms = 1000;
static struct { uint32_t tim3_ms, tim5_ms; } encoder_clocks = {1000, 1000};
static struct { uint32_t arm; struct { duty_phase_t phase; } trial; } preview = {7, {DUTY_RUN}};
static struct {
    uint32_t phase, poll;
    int64_t origin[2];
    unsigned good[2];
    duty_input_t prev;
} mb = {.phase=700, .poll=990, .prev.sample_ms=990};
#include "guard.inc"

static const char *reason(duty_reason_t r)
{
    switch (r) {
#define NAME(x) case x: return #x
    NAME(DUTY_OK);
    NAME(DUTY_PERMISSION);
    NAME(DUTY_POLL_GAP);
    NAME(DUTY_SAMPLE);
    NAME(DUTY_OUTPUT);
    NAME(DUTY_IDLE_MOVED);
    NAME(DUTY_REVERSE);
    NAME(DUTY_GROUND_SPEED);
    NAME(DUTY_GROUND_DISTANCE);
    NAME(DUTY_NO_START);
    NAME(DUTY_STOPPED);
    default: return "unexpected";
    }
}

int main(int argc, char **argv)
{
    if (argc != 3) return 1;
    if (strlen(argv[1]) != MOTOR_BENCH_TAG_LEN || !motor_bench_decode(argv[1], &air_plan)) {
        puts("INVALID");
        return 0;
    }
    if (!strcmp(argv[2], "decode")) {
        printf("%u %u %u %u %u %u %c\n", air_plan.side, air_plan.value, air_plan.run,
               air_plan.rest, air_plan.cycles, (unsigned)air_plan.pi, air_plan.pattern);
        return 0;
    }
    if (!air_plan.side) return 1;
    unsigned i = air_plan.side-1, sides = 0;
    duty_input_t in = {.sample_ms=1000, .arm_seq=7, .valid=true, .permitted=true};
    in.applied[i] = air_pwm[i] = motor_bench_level(air_plan, 1);
    in.cps[i] = 400;
    in.count[i] = 100;
    mb.good[i] = 2;
    const char *fault = argv[2];
    if (!strcmp(fault, "arm")) in.arm_seq++;
    else if (!strcmp(fault, "permit")) in.permitted = false;
    else if (!strcmp(fault, "gap20")) mb.poll = 980;
    else if (!strcmp(fault, "gap21")) mb.poll = 979;
    else if (!strcmp(fault, "clock")) encoder_clocks.tim5_ms--;
    else if (!strcmp(fault, "old")) encoder_clocks.tim3_ms = encoder_clocks.tim5_ms = 900;
    else if (!strcmp(fault, "invalid")) in.valid = false;
    else if (!strcmp(fault, "pwm")) in.applied[i]++;
    else if (!strcmp(fault, "opposite")) in.count[1-i] = 1;
    else if (!strcmp(fault, "reverse")) in.cps[i] = -1;
    else if (!strcmp(fault, "speed")) in.cps[i] = 1000;
    else if (!strcmp(fault, "distance")) in.count[i] = 5000;
    else if (!strcmp(fault, "stall")) in.cps[i] = 0;
    else if (!strcmp(fault, "start")) {
        mb.phase = 500;
        mb.good[i] = 0;
        in.cps[i] = in.count[i] = 0;
    }
    else if (strcmp(fault, "normal")) return 1;
    duty_reason_t result = motor_bench_guard(&in, 1000, &sides);
    puts(reason(result));
    return 0;
}
