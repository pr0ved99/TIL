/* Simulated UART with preview disabled. The existing command parser must
 * reject the three preview frames without ever arming the robot. */
int main(void)
{
    scenario = "normal";
    ms = 1000U;
    TIM_HandleTypeDef htim4 = {.Instance=TIM4};
    #include "start.inc"
    running = 1;
    assert(starts == 2);
    for (step = 0; step < 150; ++step, ++ms) {
        if (huart1.busy && step == uart_done) {
            huart1.busy = 0;
            HAL_UART_TxCpltCallback(&huart1);
        }
        progress();
        if (step == 10) feed("DUTY_SELECT,seq=9,arm=10\n");
        if (step == 30) feed("DUTY_START,seq=12,arm=10,mode=UP,dir=F,lo=1,hi=100,step=1\n");
        if (step == 50) feed("DUTY_KEEP,seq=13,arm=10\n");
        if (step == 75) feed("PING,seq=14\n");
        #include "step.inc"
        assert(s_state == ROBOT_DISARMED && !s_tx_fault);
        assert(!pwm[1] && !pwm[2]);
    }
    assert(!strstr(uart,"ACK,") && !strstr(uart,"DUTY_PREVIEW,"));
    assert(strstr(uart,"PONG,seq=14,"));
    const char *msg = uart;
    for (int i=0; i<3; ++i) {
        msg = strstr(msg, "ERR,");
        assert(msg);
        ++msg;
    }
    assert(!strstr(msg, "ERR,"));
    puts("PASS preview off: SELECT/START/KEEP rejected, PING answered");
    return 0;
}
