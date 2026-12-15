/* Native test only. No peripheral, network or firmware build. */
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include "duty_trial.c"

static duty_trial_t t;
static duty_input_t in;
static uint32_t now;
static const duty_plan_t basic = {DUTY_UP, 1, 70, 90, 10};

static void begin(duty_plan_t plan, uint16_t cap, uint32_t at)
{
    now = at;
    in = (duty_input_t){.permitted=true, .valid=true, .arm_seq=7,
                        .sample_ms=at, .last_cmd_ms=at};
    t = (duty_trial_t){0};
    assert(duty_trial_begin(&t, &plan, cap, &in, now));
    assert(t.phase == DUTY_REST && t.request == 0);
}

/* Simulated main loop. Encoder positions every 5 ms, CPS updated every 100 ms. */
static void tick(int left, int right)
{
    now += 5;
    in.sample_ms = in.last_cmd_ms = now;
    in.count[0] += left;
    in.count[1] += right;
    if (now % 100 == 0) {
        in.cps[0] = left * 200;
        in.cps[1] = right * 200;
    }
    in.applied[0] = in.applied[1] = t.request;
    assert(duty_trial_update(&t, &in, now) == t.request);
}

static void run_ms(unsigned ms, int l, int r)
{
    for (unsigned i = 0; i < ms; i += 5) tick(l, r);
}

static void spinning(void)
{
    begin(basic,150,0);
    run_ms(400,0,0);
    assert(t.request == 70);
    run_ms(200,1,1);
    assert(t.side[0].rolling && t.side[1].rolling);
}

static void stopped(duty_reason_t why, unsigned bad)
{
    assert(t.phase==DUTY_ABORT && t.reason==why && t.fault_sides==bad);
    assert(t.request==0);
    in.permitted = true;
    in.valid = true;
    run_ms(500,0,0);
    assert(t.request==0 && t.phase==DUTY_ABORT);
    assert(!duty_trial_begin(&t,&basic,150,&in,now));
    assert(t.reason==why && !t.request);
}

static void sweep(duty_mode_t mode, int8_t dir, uint16_t step)
{
    duty_plan_t p = {mode,dir,step,1000,step};
    begin(p,1000,0);
    unsigned n = 1000U/step;
    for (unsigned k = 0; k < n; ++k) {
        if (mode==DUTY_RESTART || k==0) {
            assert(t.phase==DUTY_REST && !t.request);
            while (t.phase==DUTY_REST) tick(0,0);
        }
        int expected = dir * (int)((mode==DUTY_DOWN ? n-k : k+1)*step);
        for (unsigned j=0;j<200;++j) {
            assert(t.phase==DUTY_RUN && t.request==expected);
            tick(dir,dir);
        }
    }
    assert(!t.request && t.phase==DUTY_REST);
    run_ms(600,0,0);
    assert(t.phase==DUTY_DONE && !t.request);
    assert(!duty_trial_begin(&t,&p,1000,&in,now));
}

static void invalid_plans(void)
{
    duty_plan_t bad[] = {
        {0,1,1,2,1},{DUTY_UP,0,1,2,1},{DUTY_DOWN,2,1,2,1},
        {DUTY_UP,1,0,20,1},{DUTY_RESTART,1,90,50,1},
        {DUTY_UP,1,10,100,0},{DUTY_UP,1,20,31,2},{DUTY_UP,1,10,151,1}
    };
    for (unsigned i=0; i<sizeof bad/sizeof *bad; ++i) {
        t=(duty_trial_t){0};
        assert(!duty_trial_begin(&t,&bad[i],150,&in,now));
        stopped(DUTY_PLAN,0);
    }
    t=(duty_trial_t){0};
    assert(!duty_trial_begin(&t,&basic,1001,&in,now));
    stopped(DUTY_PLAN,0);
}

static void guards(void)
{
    begin(basic,150,0); run_ms(400,0,0); run_ms(500,1,0);
    stopped(DUTY_NO_START,2);
    begin(basic,150,0); run_ms(400,0,0); run_ms(500,0,0);
    stopped(DUTY_NO_START,3);
    begin((duty_plan_t){DUTY_DOWN,-1,20,70,10},150,0);
    run_ms(400,0,0); run_ms(500,0,-1); stopped(DUTY_NO_START,1);

    spinning(); run_ms(295,1,0); assert(t.request==70);
    tick(1,0); stopped(DUTY_STOPPED,2);
    spinning(); run_ms(300,0,0); stopped(DUTY_STOPPED,3);
    spinning(); run_ms(200,0,1); run_ms(100,1,1); assert(t.request==70);
    run_ms(300,0,1); stopped(DUTY_STOPPED,1);
    spinning(); run_ms(700,1,1); run_ms(100,1,0); stopped(DUTY_UNCONFIRMED,2);
    spinning(); tick(1,-1); stopped(DUTY_REVERSE,2);
    spinning();
    for (int i=0;i<80;++i) {
        now+=5; in.sample_ms=in.last_cmd_ms=now; ++in.count[0];
        duty_trial_update(&t,&in,now); /* CPS remains positive despite frozen count. */
    }
    stopped(DUTY_UNCONFIRMED,2);

    spinning(); in.permitted=false; tick(1,1); stopped(DUTY_PERMISSION,0);
    spinning(); ++in.arm_seq; tick(1,1); stopped(DUTY_PERMISSION,0);
    spinning(); in.valid=false; tick(1,1); stopped(DUTY_SAMPLE,0);
    spinning(); in.applied[1]=0;
    duty_trial_update(&t,&in,now); stopped(DUTY_OUTPUT,0);
    spinning();
    for (unsigned i=1; i<=299; ++i) {
        ++now;
        if (i%5==0) {
            in.sample_ms=now;
            ++in.count[0]; ++in.count[1];
        }
        duty_trial_update(&t,&in,now);
    }
    assert(t.request==70);
    duty_trial_update(&t,&in,++now); stopped(DUTY_TIMEOUT,0);
    spinning();
    for (unsigned i=1; i<=60; ++i) {
        now+=5; in.sample_ms=now; ++in.count[0]; ++in.count[1];
        if (i==60) in.last_cmd_ms=now; /* fresh message exactly at expiry */
        duty_trial_update(&t,&in,now);
    }
    stopped(DUTY_TIMEOUT,0);
    spinning(); duty_trial_cancel(&t); stopped(DUTY_PERMISSION,0);
    spinning(); duty_trial_update(&t,NULL,now); stopped(DUTY_PERMISSION,0);
    spinning(); now+=21; in.sample_ms=now;
    duty_trial_update(&t,&in,now); stopped(DUTY_POLL_GAP,0);
    spinning(); for (int i=0; i<20; ++i) duty_trial_update(&t,&in,++now);
    assert(t.request==70);
    duty_trial_update(&t,&in,++now); stopped(DUTY_SAMPLE,0);
    spinning(); ++in.count[1]; duty_trial_update(&t,&in,now); stopped(DUTY_SAMPLE,0);
    spinning(); --in.sample_ms; duty_trial_update(&t,&in,now); stopped(DUTY_SAMPLE,0);
    spinning(); duty_trial_update(&t,&in,now-1); stopped(DUTY_TIMEOUT,0);
    spinning(); assert(!duty_trial_begin(&t,&basic,150,&in,now)); stopped(DUTY_PLAN,0);
    begin(basic,150,UINT32_MAX-199U); run_ms(400,0,0); assert(t.request==70);
    begin(basic,150,0); run_ms(395,0,0); assert(!t.request);
    tick(1,1); stopped(DUTY_NOT_STILL,0);
    begin((duty_plan_t){DUTY_RESTART,1,70,80,10},150,0);
    run_ms(400,0,0); run_ms(1000,1,1); run_ms(2000,1,1);
    stopped(DUTY_NOT_STILL,0);

    begin((duty_plan_t){DUTY_RESTART,1,70,80,10},150,0);
    run_ms(400,0,0); run_ms(1000,1,1); assert(!t.request);
    run_ms(300,0,0); tick(1,0); run_ms(395,0,0); assert(!t.request);
    tick(0,0); assert(t.request==80); /* count change restarted the rest clock */
    run_ms(500,0,1); stopped(DUTY_NO_START,1);
    begin(basic,150,0); run_ms(400,0,0);
    for (int n=0;n<3;n++) {
        run_ms(100,1,0); tick(1,1); run_ms(95,1,0);
    }
    stopped(DUTY_NO_START,2); /* isolated count pulses do not qualify */
}

/* Replay only the window classifier. TEL cannot reconstruct 5 ms loop timing. */
static void replay(void)
{
    duty_side_t sides[2] = {0};
    uint32_t tel, elapsed;
    int64_t count[2];
    int32_t cps[2];
    while (scanf("%" SCNu32 " %" SCNu32 " %" SCNd64 " %" SCNd64
                 " %" SCNd32 " %" SCNd32, &tel,&elapsed,&count[0],&count[1],
                 &cps[0],&cps[1])==6) {
        for (unsigned i=0;i<2;i++) {
            if (!elapsed) {
                sides[i].baseline=count[i];
                continue;
            }
            duty_reason_t why = observe(&sides[i],1,count[i],cps[i],elapsed);
            if (why!=DUTY_OK) {
                printf("%" PRIu32 " %u %s\n",tel,i,why==DUTY_STOPPED?"STOPPED":"OTHER");
                return;
            }
        }
    }
    puts("CLEAR");
}

int main(int argc, char **argv)
{
    (void)argv;
    if (argc==2) { replay(); return 0; }
    for (int8_t d=-1; d<=1; d+=2)
        for (duty_mode_t m=DUTY_UP; m<=DUTY_RESTART; ++m) {
            sweep(m,d,10);
            sweep(m,d,1);
        }
    puts("PASS 6 direction/profile combinations, 1%p and 0.1%p increments with simulated rotation");
    invalid_plans();
    guards();
    puts("PASS bounds, start, stall, feedback, stale inputs, cancellation, no resume, rest and wrap");
    return 0;
}
