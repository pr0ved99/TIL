/* Host-only. Compare UART responses and the state after each injected line. */
#include "virtual_hal.inc"
#include "uart_mvp_protocol.c"

static void observe(void)
{
    uart_tx_poll();
    motor_output_applied_t pwm = motor_output_get_applied();
    printf("STATE %u %u %u %u %u %d %d %d %d %u %u %u\n%s",
        ms, s_state, s_reason, s_estop_latched, s_last_seq, s_vx_mmps, s_w_mradps,
        pwm.left_signed_permille, pwm.right_signed_permille,
        s_encoder_sample.valid, s_encoder_arm_valid, s_encoder_arm_seq, uart);
    if (huart1.busy) {
        huart1.busy = 0;
        s_tx_completed = 1;
        uart_tx_poll();
    }
    uart[0] = 0;
}

static void issue(const char *line)
{
    ++ms;
    handle_line(line, strlen(line));
    observe();
}

int main(void)
{
    scenario = "dispatch";
    running = 1;
    assert(motor_output_init(&htim4) == HAL_OK);
    uart_mvp_init(&huart1);
    uart_mvp_start_rx();
    issue("PING,seq=1");
    issue("PING,seq=2");
    issue("ARM,seq=X");
    issue("BAD,seq=3");
    issue("ARM,seq=4");
    issue("CMD,seq=5,vx_mmps=50,w_mradps=0,timeout_ms=300");
    for (unsigned i = 6; i <= 16; ++i) {
        char cmd[96];
        snprintf(cmd, sizeof cmd, "CMD,seq=%u,vx_mmps=0,w_mradps=0,timeout_ms=300", i);
        issue(cmd);
    }
    issue("DISARM,seq=17");
    ms += 499;
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    delayed_disarm_ack_poll();
#endif
    observe();
    ++ms;
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    delayed_disarm_ack_poll();
#endif
    observe();
    issue("ARM,seq=18");
    issue("CMD,seq=19,vx_mmps=35,w_mradps=0,timeout_ms=300");
    issue("DISARM,seq=20");
    assert(!compare[0] && !compare[1] && !s_vx_mmps && !s_w_mradps);
    estop = 1;
    issue("ARM,seq=21");
    issue("CMD,seq=22,vx_mmps=10,w_mradps=0,timeout_ms=300");
    issue("ESTOP_RESET,seq=23");
    issue("DISARM,seq=24");
    assert(s_estop_latched);
    estop = 0;
    issue("ARM,seq=25");
    issue("ESTOP_RESET,seq=26");
    issue("ARM,seq=27");
    s_tx_fault = 1;
    issue("CMD,seq=28,vx_mmps=10,w_mradps=0,timeout_ms=300");
    issue("ARM,seq=29");
    assert(!compare[0] && !compare[1]);
    return 0;
}
