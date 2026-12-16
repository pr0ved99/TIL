/* Native arithmetic tests with the controller compiled under UBSan. */
#include "speed70.h"
#include <assert.h>
#include <stdio.h>

static unsigned checks;

static void verify(bool condition)
{
    assert(condition);
    ++checks;
}

static void cleared(const control70_t *c, p67_result_t r, p67_status_t why)
{
    verify(!c->mode && !c->integral[0] && !c->integral[1]);
    verify(r.status == why && !r.pm[0] && !r.pm[1]);
}

static void arithmetic(int dir)
{
    control70_t c = {.mode=MODE70_PI};
    p67_result_t r;
    const int goal=dir*320;
    for (unsigned i=0; i<15; ++i) {
        r = calculate70(&c, goal, dir*300, dir*340, 100, 100);
        verify(r.status == P67_COMPUTED);
        verify(c.integral[0] == (int32_t)(i+1)*400000 && c.integral[1] == -c.integral[0]);
    }
    r = calculate70(&c, goal, dir*100, dir*100, 100, 100);
    /* Existing +6 and proposed +10 on the left would send duty past
     * 100. On the right the same positive error unwinds a negative sum. */
    verify(c.integral[0]==6000000 && c.integral[1]==-1600000);
    verify(r.pm[0]*dir<=100 && r.pm[1]*dir<=100);
    r=calculate70(&c,goal,dir,dir,100,100);
    verify(r.pm[0]==dir*100 && r.pm[1]==dir*100);
    verify(c.integral[0]==6000000 && c.integral[1]==-1600000);
    r=calculate70(&c,goal,dir*340,goal,120,100);
    verify(c.integral[0]==5520000 && c.integral[1]==-1600000);
    for(unsigned i=0;i<50;++i)
        r=calculate70(&c,goal,dir*300,dir*340,100,100);
    verify(c.integral[0]==10000000 && c.integral[1]==-10000000);
    r=calculate70(&c,goal,goal,dir*1000,100,100);
    cleared(&c,r,P67_NONPOSITIVE);
    cleared(&c,calculate70(&c,goal,goal,goal,100,100),P67_CONFIG);
    const char modes[] = {MODE70_OFF, MODE70_P, MODE70_PI};
    for(unsigned i=0;i<sizeof modes;++i) {
        control70_t a={.mode=modes[i]}, b=a, d=a, e=a, f=a, g=a;
        cleared(&a,calculate70(&a,0,goal,goal,100,100),P67_ZERO);
        cleared(&b,calculate70(&b,goal,0,goal,100,100),P67_LOST_MOTION);
        cleared(&d,calculate70(&d,goal,goal,-goal,100,100),P67_DIRECTION);
        cleared(&e,calculate70(&e,goal,goal,goal,99,100),P67_SAMPLE);
        cleared(&f,calculate70(&f,goal,goal,goal,121,100),P67_SAMPLE);
        cleared(&g,calculate70(&g,goal,goal,goal,100,101),P67_CONFIG);
    }
    c=(control70_t){.mode=MODE70_PI};
    cleared(&c,calculate70(&c,goal,dir*INT32_MAX,goal,100,100),P67_NONPOSITIVE);
}

static void window_test(void)
{
    p67_loop_t loop={0};
    control70_t c={.mode=MODE70_PI};
    const uint32_t start=UINT32_MAX-52U;
    duty_input_t in={.permitted=true,.valid=true,.arm_seq=123,.sample_ms=start,
                     .last_cmd_ms=start,.applied={70,70},.cps={300,320}};
    p67_config_t config={123,100,100};
    p67_clock_t clock={start,start};
    verify(p67_attach(&loop,config,320,true,&in,clock,start).status==P67_HOLD);
    for(unsigned i=1;i<=20;++i) {
        in.sample_ms=start+5*i;
        in.count[0]=30*i/20;
        in.count[1]=32*i/20;
        if(i==20) clock=(p67_clock_t){in.sample_ms,in.sample_ms};
        p67_result_t out=update70(&loop,&c,320,&in,clock,in.sample_ms);
        verify(out.status==(i==20?P67_COMPUTED:P67_HOLD));
        verify(c.integral[0]==(i==20?400000:0) && !c.integral[1]);
        in.applied[0]=out.pm[0];
        in.applied[1]=out.pm[1];
    }
    /* Duplicate reads of the same encoder window cannot integrate twice. */
    for(unsigned i=0;i<5;++i) {
        verify(update70(&loop,&c,320,&in,clock,in.sample_ms).status==P67_HOLD);
        verify(c.integral[0]==400000);
    }
    cleared(&c,update70(&loop,&c,-320,&in,clock,in.sample_ms),P67_DIRECTION);
}

int main(void)
{
    arithmetic(1);
    arithmetic(-1);
    window_test();
    printf("70 arithmetic and timing checks: %u OK\n",checks);
}
