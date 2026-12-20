/* C grammar on the receiving side. The framing layer already removed LF. */
#include <assert.h>
#include <string.h>
#include "uart_frame_parser.h"
#include "duty_uart.h"

#define PARSE(s) uart_frame_parse(s, sizeof(s)-1, &frame)
#define TRIAL(s) duty_uart_parse(s, sizeof(s)-1, &msg)

int main(void)
{
    uart_frame_t frame;
    duty_msg_t msg;
    assert(PARSE("PING,seq=4294967295") == UART_FRAME_PARSE_OK && frame.seq == UINT32_MAX);
    assert(PARSE("ARM,seq=4294967296") == UART_FRAME_PARSE_INVALID_SEQ);
    assert(PARSE("DISARM,seq=3") == UART_FRAME_PARSE_OK && frame.type == UART_FRAME_TYPE_DISARM);
    assert(PARSE("DISARM,seq=3,seq=4") == UART_FRAME_PARSE_EXTRA_DATA);
    assert(PARSE("DISARM,seq=3\n") == UART_FRAME_PARSE_INVALID_SEQ);
    assert(PARSE("ESTOP_RESET,seq=9") == UART_FRAME_PARSE_OK);
    assert(PARSE("CMD,seq=2,vx_mmps=-100,w_mradps=25,timeout_ms=300") == UART_FRAME_PARSE_OK);
    assert(frame.seq==2 && frame.vx_mmps==-100 && frame.w_mradps==25 && frame.timeout_ms==300);
    assert(PARSE("CMD,seq=2,w_mradps=25,vx_mmps=-100,timeout_ms=300") == UART_FRAME_PARSE_BAD_FIELD_ORDER);
    assert(PARSE("CMD,seq=2,vx_mmps=0,w_mradps=0,timeout_ms=4294967296") == UART_FRAME_PARSE_TIMEOUT_OUT_OF_RANGE);
    assert(TRIAL("DUTY_GROUND,seq=72,arm=73") && msg.type == DUTY_MSG_SELECT);
    assert(!TRIAL("DUTY_LIFTED,seq=72,arm=73"));
    assert(TRIAL("DUTY_START,seq=75,arm=73,mode=DOWN,dir=F,lo=90,hi=90,step=1"));
    assert(msg.type==DUTY_MSG_START && msg.arm_seq==73 && msg.plan.direction==1);
    assert(TRIAL("DUTY_KEEP,seq=76,arm=73") && msg.type == DUTY_MSG_KEEP);
    assert(!TRIAL("DUTY_KEEP,seq=076,arm=73"));
    assert(!TRIAL("DUTY_KEEP,arm=73,seq=76"));
    assert(!TRIAL("DUTY_KEEP,seq=76,arm=73,lo=0"));
    assert(!TRIAL("DUTY_KEEP,seq=76,arm=73\0extra"));
    assert(msg.type==DUTY_MSG_NONE && msg.seq==0);
    return 0;
}
