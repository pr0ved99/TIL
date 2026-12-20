/* Use the virtual HAL, actual STM receive ring, parser, motor state and protocol. */
#define main original_pair_main
#include "stm.c"
#undef main

static void init(void)
{
    scenario = "rf";
    running = 1;
    ms = 10;
    huart1.busy = 0;
    uart[0] = 0;
    assert(motor_output_init(&htim4) == HAL_OK);
    uart_mvp_init(&huart1);
    uart_mvp_start_rx();
}

static void armed(void)
{
    init();
    s_state = ROBOT_ARMED;
    s_last_cmd_ms = ms;
    s_vx_mmps = 100;
    s_w_mradps = 10;
    assert(motor_output_set_signed(90, -70) == HAL_OK);
    motor_output_applied_t pwm = motor_output_get_applied();
    assert(pwm.left_signed_permille == 90 && pwm.right_signed_permille == -70);
}

static void stopped(void)
{
    motor_output_applied_t pwm = motor_output_get_applied();
    assert(!pwm.left_signed_permille && !pwm.right_signed_permille);
    assert(!s_vx_mmps && !s_w_mradps && s_state == ROBOT_DISARMED);
}

int main(void)
{
    init();
    assert(motor_output_set_signed(-200, 200) == HAL_OK);
    assert(motor_output_get_applied().left_signed_permille == -200);
    assert(motor_output_get_applied().right_signed_permille == 200);
    assert(motor_output_set_signed(-201, 200) == HAL_ERROR);
    stopped();
    feed("ARM,seq=1\n");
    uart_mvp_process();
    stopped();
    assert(strstr(uart, "ERR,seq=1,type=ARM,code=BENCH_BLOCKED"));
    init();
    feed("CMD,seq=2,vx_mmps=10,w_mradps=0,timeout_ms=300\n");
    uart_mvp_process();
    stopped();
    assert(strstr(uart, "ERR,seq=2,type=CMD,code=BENCH_BLOCKED"));
    init();
    for (int i=0; i<70; ++i) feed("\n");
    uart_mvp_process();
    assert(ring_buffer_available(&s_rx_rb) == 6);
    uart_mvp_process();
    assert(ring_buffer_available(&s_rx_rb) == 0);
    feed("PING,seq=12\r");
    uart_mvp_process();
    assert(!uart[0]);
    feed("\n");
    uart_mvp_process();
    assert(!strcmp(uart,"PONG,seq=12,t_ms=10\n"));

    armed();
    feed("ARM,seq=77\x18\nDISARM,seq=78\n");
    uart_mvp_process();
    stopped();
    assert(s_reason == ROBOT_REASON_DISARM && s_last_seq == 78);
    assert(!strcmp(uart, "ACK,seq=78,type=DISARM,t_ms=10\n"));

    armed();
    ms += 299;
    command_timeout_enforce();
    assert(s_state == ROBOT_ARMED && motor_output_get_applied().left_signed_permille == 90);
    ++ms;
    command_timeout_enforce();
    stopped();
    assert(s_reason == ROBOT_REASON_CMD_TIMEOUT);
    return 0;
}
