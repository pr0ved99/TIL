#ifndef TMR_DUTY_UART_H
#define TMR_DUTY_UART_H

#include <stddef.h>
#include "duty_trial.h"

/* 정지는 기존 DISARM을 그대로 쓴다. KEEP은 계획을 바꿀 수 없다. */
typedef enum { DUTY_MSG_NONE, DUTY_MSG_START, DUTY_MSG_KEEP, DUTY_MSG_SELECT } duty_msg_type_t;

typedef struct {
    duty_msg_type_t type;
    uint32_t seq;       /* 이번 명령 번호 */
    uint32_t arm_seq;   /* 이 시험을 준비한 ARM 번호 */
    duty_plan_t plan;   /* START에서만 유효 */
} duty_msg_t;

/* CR/LF가 제거된 한 줄. 구문이 맞아도 시작 허가와 상한은 별도로 확인한다. */
bool duty_uart_parse(const char *line, size_t len, duty_msg_t *out);

#endif
