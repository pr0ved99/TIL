/* Input events from the local test runner only, step, action, hex bytes. */
int main(void)
{
    scenario = "wire";
    ms = 1000U;
    TIM_HandleTypeDef htim4 = {.Instance=TIM4};
    #include "start.inc"
    running = 1;
    pc_enabled = true;
    unsigned when, first = 0, closed = 0;
    char what, payload[1025];
    int next = scanf("%u %c %1024s", &when, &what, payload);
    for (step = 0; step < 680; ++step, ++ms) {
        progress();
        while (next == 3 && when == step) {
            switch (what) {
            case 'B':
                assert(strlen(payload) % 2 == 0);
                for (size_t i=0; payload[i]; i+=2) {
                    unsigned byte;
                    assert(sscanf(payload+i, "%2x", &byte)==1);
                    *rx = (uint8_t)byte;
                    HAL_UART_RxCpltCallback(&huart1);
                }
                break;
            case 'E': estop = 1; break;
            case 'M': --htim3.counter; break;
            case 'R': uart_mvp_on_uart_error(&huart1); break;
            case 'T': uart_tx_force_safe(); break;
            case 'G': ms += 25; break;
            case 'X': pc_enabled = false; break;
            default: assert(0);
            }
            next = scanf("%u %c %1024s", &when, &what, payload);
        }
        if (step == 580) {
            assert(pc_phase == CLOSED && s_state != ROBOT_ARMED);
            assert(!pc_trial.request && pc_trial.phase == DUTY_ABORT);
            printf("RESULT %d %u %u %s %d\n", pc_observed, first, closed,
                   state_name(s_state), s_reason == ROBOT_REASON_CMD_TIMEOUT);
        }
        /* A delayed ARM plus old activity must not restart an ended session. */
        if (step == 590) feed("ARM,seq=99\n");
        if (step == 605) feed("DUTY_KEEP,seq=19,arm=10\n");
        if (step == 620) feed("CMD,seq=100,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
        #include "step.inc"
        if (pc_observed && !first) {
            first = step;
            assert(pc_first_ms == ms);
        }
        if (pc_phase == CLOSED && !closed) closed = step;
        if (closed) assert(pc_phase == CLOSED && s_state != ROBOT_ARMED);
        assert(!motor_left_duty_permille && !motor_right_duty_permille);
        assert(!s_vx_mmps && !s_w_mradps && !s_distance_mm);
    }
    assert(next == EOF);
    assert(!strstr(uart, "ACK,seq=99,type=ARM,"));
    assert(strstr(uart, "left_pwm=0,right_pwm=0,"));
    fputs(uart, stdout);
    return 0;
}
