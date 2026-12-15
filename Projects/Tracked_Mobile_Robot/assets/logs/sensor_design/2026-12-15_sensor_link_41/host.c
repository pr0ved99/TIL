/* Appended to an isolated HAL fixture on Linux, never linked on STM32. */
int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    ms = 1000U;
    TIM_HandleTypeDef htim4 = {.Instance=TIM4};
    #include "start.inc"
    running=1;
    duty_plan_t plan = { DUTY_UP, 1, 70, 90, 10 };
    if (strstr(scenario,"reverse")) plan.direction=-1;
    if (strstr(scenario,"down")) plan.mode=DUTY_DOWN;
    if (strstr(scenario,"restart")) plan.mode=DUTY_RESTART;
    if (CASE("over_cap")) plan.high=160;
    unsigned seq=11;
    /* First fresh 5 ms sample after the 400 ms rest in this fixture.
     * Check this time against all six unobstructed cases below. */
    enum { FIRST_STEP = 433 };
    assert(!preview_start(plan));
    for (step=0; step<880; ++step,++ms) {
        progress();
        if (step==10) feed("ARM,seq=10\n");
        if (step==15) assert(!preview_start(plan));
        if (step==20) {
            feed("CMD,seq=11,vx_mmps=0,w_mradps=0,timeout_ms=300\n");
            if (CASE("stale_zero")) feed("ARM,seq=20\n");
        }
        if (CASE("stale_zero") && step==24) feed("PING,seq=21\n");
        if (CASE("stale_zero") && step==29) {
            assert(s_state==ROBOT_ARMED && !preview_zero && !preview_start(plan));
            feed("DISARM,seq=22\n");
        }
        if (CASE("stale_zero") && step>=30) {
            assert(s_state==ROBOT_DISARMED && !preview_started && !first_request);
            break;
        }
        if (step==30) {
            assert(s_state==ROBOT_ARMED && s_encoder_sample.valid);
            if (CASE("prior_arm")) --s_encoder_sample.arm_seq;
            assert(preview_start(plan)==!(CASE("over_cap") || CASE("prior_arm")));
        }
        if (step==140) {
            if (CASE("estop")) estop=1;
            if (CASE("disarm")) feed("DISARM,seq=41\n");
            if (CASE("forward")) feed("CMD,seq=13,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
            if (CASE("yaw")) feed("CMD,seq=13,vx_mmps=0,w_mradps=500,timeout_ms=300\n");
            if (CASE("distance")) feed("CMD,seq=13,vx_mmps=100,w_mradps=0,timeout_ms=300,distance_mm=50\n");
            if (CASE("wrong_timeout")) feed("CMD,seq=13,vx_mmps=0,w_mradps=0,timeout_ms=500\n");
            if (CASE("duplicate")) feed("CMD,seq=12,vx_mmps=0,w_mradps=0,timeout_ms=300\n");
            if (CASE("rearm")) feed("ARM,seq=13\n");
            if (CASE("mixed")) feed("DISARM,seq=13\nARM,seq=14\nCMD,seq=15,vx_mmps=90,w_mradps=0,timeout_ms=300\n");
            if (CASE("moving")) --htim3.counter;
            if (CASE("bad_frame")) feed("CMD,seq=z\n");
            if (CASE("tx_fault")) uart_tx_force_safe();
            if (CASE("rx_error")) uart_mvp_on_uart_error(&huart1);
            if (CASE("gap")) ms+=25;
        }
        if (step==320 && CASE("late_zero"))
            feed("CMD,seq=12,vx_mmps=0,w_mradps=0,timeout_ms=300\n");
        if (step==FIRST_STEP) {
            if (CASE("last_estop")) estop=1;
            if (CASE("last_disarm")) feed("DISARM,seq=41\n");
            if (CASE("partial")) feed("DISAR");
            if (CASE("queued")) {
                for (unsigned i=0; i<64; ++i) feed("\n");
                feed("DISARM,seq=41\n");
            }
        }
        if (step==435 && CASE("partial")) feed("M,seq=41\n");
        if (step>=100 && step<=420 && (step-100)%80==0 &&
            preview.phase==DUTY_REST && !CASE("lost") && !CASE("late_zero")) {
            if (CASE("ping_only")) feed("PING,seq=55\n");
            else {
                char msg[96];
                snprintf(msg,sizeof msg,"CMD,seq=%u,vx_mmps=0,w_mradps=0,timeout_ms=300\n",++seq);
                feed(msg);
            }
        }
        if (step==600) feed("ARM,seq=99\n");
        if (step==670) feed("CMD,seq=100,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
        #include "step.inc"
        assert(!motor_left_duty_permille && !motor_right_duty_permille);
        assert(!s_vx_mmps && !s_w_mradps && !s_distance_mm);
        if (step==320 && (CASE("lost") || CASE("ping_only") || CASE("late_zero")))
            assert(s_state==ROBOT_DISARMED && s_reason==ROBOT_REASON_CMD_TIMEOUT);
        if (step<FIRST_STEP) assert(!first_request);
        if (step==FIRST_STEP && strstr(scenario,"normal")) assert(first_request);
        if (step==FIRST_STEP && (CASE("queued") || CASE("partial") ||
                          CASE("last_estop") || CASE("last_disarm")))
            assert(preview.phase==DUTY_ABORT && !first_request);
        if (step==440) {
            int expected = strstr(scenario,"normal") ? plan.direction *
                (plan.mode==DUTY_DOWN ? plan.high : plan.low) : 0;
            assert(first_request == expected);
            assert(preview.phase==DUTY_ABORT && preview.request==0);
            if (CASE("estop") || CASE("last_estop")) assert(s_state==ROBOT_FAULT && s_estop_latched);
            else assert(s_state==ROBOT_DISARMED);
            if (CASE("moving")) assert(preview.reason==DUTY_NOT_STILL);
            if (CASE("gap")) assert(preview.reason==DUTY_POLL_GAP);
            if (CASE("over_cap")) assert(preview.reason==DUTY_PLAN);
            if (CASE("prior_arm")) assert(preview.reason==DUTY_SAMPLE);
            if (CASE("tx_fault")) assert(s_tx_fault);
            if (CASE("disarm") || CASE("last_disarm") || CASE("partial") || CASE("queued"))
                assert(strstr(uart,"ACK,seq=41,type=DISARM,"));
        }
        if (step>=440) assert(s_state!=ROBOT_ARMED);
    }
    assert(!preview_start(plan));
    if (!CASE("stale_zero")) assert(strstr(uart,"left_pwm=0,right_pwm=0,"));
    assert(!strstr(uart,"ACK,seq=99,type=ARM,"));
    printf("%-17s proposed=%4d permille   mock PWM=0/0   final=%s\n",
           scenario,first_request,state_name(s_state));
    return 0;
}
