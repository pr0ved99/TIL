#include "duty_uart.h"
#include "uart_frame_parser.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

#define PLAN "DUTY_START,seq=12,arm=10,mode=UP,dir=F,lo=70,hi=90,step=10"
#define KEEP "DUTY_KEEP,seq=13,arm=10"

static void reject(const char *line, size_t size)
{
    duty_msg_t m = {.type=DUTY_MSG_START, .seq=1, .plan.high=777};
    assert(!duty_uart_parse(line, size, &m));
    assert(!m.type && !m.seq && !m.arm_seq && !m.plan.high && !m.plan.direction);
}

int main(void)
{
    const char *bad[] = {
        "", "DUTY_KEEP", "DUTY_KEEP,seq=0", "DUTY_KEEP,seq=01,arm=10",
        "DUTY_KEEP,arm=10,seq=13", "DUTY_KEEP,seq=-1,arm=10",
        "DUTY_KEEP,seq=4294967296,arm=10", "DUTY_KEEP,seq=1,arm=4294967296",
        KEEP "\r", KEEP "\n", KEEP ",arm=10", KEEP ",step=10", PLAN ",cap=1000",
        "DUTY_START,seq=1,arm=2,mode=UP,dir=F,lo=0,hi=100,step=1",
        "DUTY_START,seq=1,arm=2,mode=UP,dir=F,lo=1,hi=1001,step=1",
        "DUTY_START,seq=1,arm=2,mode=UP,dir=F,lo=1,hi=65537,step=1",
        "DUTY_START,seq=1,arm=2,mode=UP,dir=F,lo=10,hi=20,step=3",
        "DUTY_START,seq=1,arm=2,mode=UP,dir=F,lo=10,hi=20,step=0",
        "DUTY_START,seq=1,arm=2,mode=UP,dir=F,lo=20,hi=10,step=1",
        "DUTY_START,seq=1,arm=2,mode=UP,dir=X,lo=1,hi=2,step=1"
    };
    const char *old[] = {"ARM,seq=10","DISARM,seq=11","PING,seq=0","ESTOP_RESET,seq=2",
        "CMD,seq=11,vx_mmps=0,w_mradps=0,timeout_ms=300",
        "CMD,seq=3,vx_mmps=100,w_mradps=0,timeout_ms=300,distance_mm=50"};
    duty_msg_t m;
    uart_frame_t f;
    reject(NULL,0);
    reject(PLAN,128);
    reject(PLAN "\0X",sizeof(PLAN "\0X")-1);
    assert(!duty_uart_parse(PLAN,strlen(PLAN),NULL));
    for (size_t i=0;i<sizeof bad/sizeof *bad;i++) reject(bad[i],strlen(bad[i]));
    for (size_t i=0;i<sizeof old/sizeof *old;i++) {
        reject(old[i],strlen(old[i]));
        assert(uart_frame_parse(old[i],strlen(old[i]),&f)==UART_FRAME_PARSE_OK);
    }
    assert(uart_frame_parse(PLAN,strlen(PLAN),&f)==UART_FRAME_PARSE_BAD_TYPE);
    assert(uart_frame_parse(KEEP,strlen(KEEP),&f)==UART_FRAME_PARSE_BAD_TYPE);
    char b[sizeof PLAN - 1];
    memcpy(b,PLAN,sizeof b);
    assert(duty_uart_parse(b,sizeof b,&m));
    assert(m.type==DUTY_MSG_START && m.seq==12 && m.arm_seq==10 &&
           m.plan.mode==DUTY_UP && m.plan.direction==1 &&
           m.plan.low==70 && m.plan.high==90 && m.plan.step==10);
    for (size_t i=0;i<sizeof b;i++) {
        b[i]='\0';
        reject(b,sizeof b);
        b[i]=PLAN[i];
    }
    const char top[]="DUTY_START,seq=4294967295,arm=1,mode=RESTART,dir=R,lo=1,hi=1000,step=1";
    assert(duty_uart_parse(top,strlen(top),&m) && m.seq==UINT32_MAX &&
           m.plan.mode==DUTY_RESTART && m.plan.direction==-1 && m.plan.high==1000);
    assert(duty_uart_parse(KEEP,strlen(KEEP),&m) && m.type==DUTY_MSG_KEEP && !m.plan.high);
    puts("PASS bounded parser, invalid fields, NUL at each offset, 6 legacy frames.");
}
