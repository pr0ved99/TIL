/* PC fixture only. No peripheral, transport, or public command. */
#include "duty_trial.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

typedef enum { FORWARD, BACKWARD, TURN_LEFT, TURN_RIGHT } motion_t;
static const int sign[][2] = {{1,1},{-1,-1},{-1,1},{1,-1}};
static const char *const names[] = {"forward","reverse","left","right"};
enum { LEVEL = 90, PERIOD = 5 };

typedef struct {
    duty_trial_t trial;
    motion_t motion;
    int16_t out[2];
} pair_t;

/* Map physical feedback to distance along each requested direction. */
static bool normalize(motion_t m, duty_input_t *value) {
    if ((unsigned)m > TURN_RIGHT) return false;
    for (int i=0;i<2;++i) {
        if (value->count[i]==INT64_MIN || value->cps[i]==INT32_MIN ||
            abs(value->applied[i])>LEVEL) return false;
        value->count[i] *= sign[m][i];
        value->cps[i] *= sign[m][i];
        value->applied[i] *= sign[m][i];
    }
    return true;
}

static bool start(pair_t *p, motion_t m, duty_input_t value, uint32_t now) {
    if (p->trial.phase!=DUTY_IDLE || !normalize(m,&value)) {
        duty_trial_cancel(&p->trial);
        p->out[0]=p->out[1]=0;
        return false;
    }
    p->motion=m;
    duty_plan_t plan = {.mode=DUTY_DOWN,.direction=1,.low=LEVEL,.high=LEVEL,
                        .step=1,.target=DUTY_BOTH};
    return duty_trial_begin(&p->trial,&plan,LEVEL,&value,now);
}

static void step(pair_t *p, duty_input_t value, uint32_t now) {
    p->out[0]=p->out[1]=0;
    if (!normalize(p->motion,&value)) {
        duty_trial_cancel(&p->trial);
        return;
    }
    int16_t level=duty_trial_update(&p->trial,&value,now);
    assert(level==0 || level==LEVEL);
    for (int i=0;i<2;++i) p->out[i]=level*sign[p->motion][i];
}

typedef enum { NORMAL, PERMISSION, TIMEOUT, STALE, CANCEL, WRONG_ENCODER,
               WRONG_PWM, STILL, STALL, RESTART, BAD_ARM, OVERFLOW, OVERRANGE } fault_t;

static void test(motion_t m, fault_t fault, int side, int left, int right) {
    pair_t p={0};
    duty_input_t raw={.arm_seq=1,.valid=true,.permitted=true};
    const int expected[]={left,right};
    const duty_reason_t reasons[]={DUTY_OK,DUTY_PERMISSION,DUTY_TIMEOUT,DUTY_SAMPLE,
        DUTY_PERMISSION,DUTY_REVERSE,DUTY_OUTPUT,DUTY_NO_START,DUTY_STOPPED,
        DUTY_PERMISSION,DUTY_PERMISSION,DUTY_PERMISSION,DUTY_PERMISSION};
    assert(start(&p,m,raw,0));
    unsigned driven=0;
    for (uint32_t t=PERIOD;t<=2200;t+=PERIOD) {
        raw.sample_ms=t;
        if (t%100==0 && !(fault==TIMEOUT && t>=600)) raw.last_cmd_ms=t;
        for (int i=0;i<2;++i) {
            raw.applied[i]=p.out[i];
            int increment=p.out[i] ? (expected[i]>0 ? 2 : -2) : 0;
            if (i==side && (fault==STILL || (fault==STALL && t>700))) increment=0;
            if (i==side && fault==WRONG_ENCODER && t==450) increment=-increment;
            raw.count[i]+=increment;
            raw.cps[i]=increment*200;
        }
        if (t==450) {
            if (fault==WRONG_PWM) raw.applied[side]*=-1;
            if (fault==PERMISSION) raw.permitted=false;
            if (fault==BAD_ARM) raw.arm_seq++;
            if (fault==STALE) raw.sample_ms-=21;
            if (fault==CANCEL) duty_trial_cancel(&p.trial);
            if (fault==RESTART) assert(!start(&p,TURN_LEFT,raw,t));
            if (fault==OVERFLOW) raw.count[side]=INT64_MIN;
            if (fault==OVERRANGE) raw.applied[side]=91;
        }
        step(&p,raw,t);
        if (p.out[0] || p.out[1]) {
            assert(p.out[0]==left && p.out[1]==right);
            assert(t>=400 && t<1400);
            driven+=PERIOD;
        }
        if (fault==NORMAL && t>=400 && t<1400) assert(p.out[0] && p.out[1]);
        if (fault!=NORMAL && fault!=STILL && fault!=STALL && fault!=TIMEOUT && t>=450)
            assert(!p.out[0] && !p.out[1]);
    }
    assert(driven>0 && !p.out[0] && !p.out[1]);
    assert(p.trial.reason==reasons[fault]);
    assert(p.trial.phase==(fault==NORMAL ? DUTY_DONE : DUTY_ABORT));
    if (fault==NORMAL) assert(driven==1000);
    if (fault==STILL || fault==STALL || fault==WRONG_ENCODER)
        assert(p.trial.fault_sides==(1U<<side));
    printf("%s,%d,%d,%d,%d,%u,%d,%d,%d\n",names[m],left,right,fault,side,driven,
           p.trial.reason,p.out[0],p.out[1]);
}

int main(void) {
    const int expected[][2]={{90,90},{-90,-90},{-90,90},{90,-90}};
    puts("motion,left,right,fault,side,driven_ms,reason,final_left,final_right");
    for (int m=0;m<4;++m) for (int f=0;f<=OVERRANGE;++f) {
        int count=(f==WRONG_ENCODER || f==WRONG_PWM || f==STILL || f==STALL ||
                   f==OVERFLOW || f==OVERRANGE) ? 2 : 1;
        for (int i=0;i<count;++i) test((motion_t)m,(fault_t)f,i,expected[m][0],expected[m][1]);
    }
    pair_t p={0};
    duty_input_t raw={.arm_seq=1,.valid=true,.permitted=true};
    assert(!start(&p,(motion_t)4,raw,0) && !p.out[0] && !p.out[1]);
}
