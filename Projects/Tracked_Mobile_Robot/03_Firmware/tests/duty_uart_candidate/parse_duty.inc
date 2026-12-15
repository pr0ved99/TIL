#include "duty_uart.h"

/* uart_frame_parser.c의 길이 제한 파서를 재사용한다. */
static bool duty_field(parser_cursor_t *c, const char *key, uint32_t *value)
{
    if (!consume_literal(c, key)) return false;
    size_t first = c->position;
    if (parse_u32_value(c, value) != NUMBER_PARSE_OK) return false;
    return c->position == first + 1U || c->data[first] != '0';
}

bool duty_uart_parse(const char *line, size_t len, duty_msg_t *out)
{
    if (out == NULL) return false;
    *out = (duty_msg_t){0};
    if (line == NULL || len == 0 || len > 127U) return false;

    parser_cursor_t c = {line, len, 0};
    duty_msg_t msg = {0};
    if (consume_literal(&c, "DUTY_START")) msg.type = DUTY_MSG_START;
    else if (consume_literal(&c, "DUTY_KEEP")) msg.type = DUTY_MSG_KEEP;
    else return false;

    if (!duty_field(&c, ",seq=", &msg.seq) ||
        !duty_field(&c, ",arm=", &msg.arm_seq)) return false;

    if (msg.type == DUTY_MSG_START) {
        if (consume_literal(&c, ",mode=UP")) msg.plan.mode = DUTY_UP;
        else if (consume_literal(&c, ",mode=DOWN")) msg.plan.mode = DUTY_DOWN;
        else if (consume_literal(&c, ",mode=RESTART")) msg.plan.mode = DUTY_RESTART;
        else return false;

        if (consume_literal(&c, ",dir=F")) msg.plan.direction = 1;
        else if (consume_literal(&c, ",dir=R")) msg.plan.direction = -1;
        else return false;

        /* 32비트로 읽고 범위 확인 후 축소한다. 단위는 모두 천분율이다. */
        uint32_t lo, hi, step;
        if (!duty_field(&c, ",lo=", &lo) || !duty_field(&c, ",hi=", &hi) ||
            !duty_field(&c, ",step=", &step) ||
            lo == 0 || lo > hi || hi > 1000U || step == 0 || step > 1000U ||
            (hi - lo) % step != 0) return false;
        msg.plan.low = (uint16_t)lo;
        msg.plan.high = (uint16_t)hi;
        msg.plan.step = (uint16_t)step;
    }
    if (c.position != len) return false;
    *out = msg;
    return true;
}
