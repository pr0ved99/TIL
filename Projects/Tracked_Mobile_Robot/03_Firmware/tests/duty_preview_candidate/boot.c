/* Native PC only. Link mocked ESP startup against a temporary STM loop. */
extern void launch(int monitor);
extern const char *cycle(unsigned now, const char *input);
extern int ready(void);
extern unsigned sent(void);

int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    ms = 1000;
    #include "start.inc"
    running = 1;
    launch(0);
    unsigned select_at = 0;
    int selected = 0, dropped = 0, ack_arm = 0, ack_start = 0, ack_stop = 0;
    for (step=0; step<2100; ++step, ++ms) {
        progress();
        if (CASE("retry") && !dropped && strstr(uart,"ACK,seq=70,type=DISARM,")) {
            uart[0] = 0;
            dropped = 1;
        }
        if (strstr(uart,"ACK,seq=72,type=DUTY_SELECT,")) ++selected;
        if (strstr(uart,"ACK,seq=73,type=ARM,")) ++ack_arm;
        if (strstr(uart,"ACK,seq=75,type=DUTY_START,")) ++ack_start;
        if (strstr(uart,"ACK,seq=81,type=DISARM,")) ++ack_stop;
        const char *msg = cycle(step, uart);
        uart[0] = 0;
        if (*msg) feed(msg);
        if (ready() && !select_at) select_at = step + 20;
        if (!select_at || step < select_at) {
            assert(preview.phase == PREVIEW_IDLE && !preview_first_permille && s_state == ROBOT_DISARMED);
        } else {
            unsigned t = step - select_at;
            /* Inject test traffic only after the real startup sequence is ready. */
            if (t == 0 && !CASE("no_selection") && !CASE("idle"))
                feed("DUTY_SELECT,seq=72,arm=73\n");
            if (t == 5 && CASE("pre_arm_stop")) feed("\x18\nDISARM,seq=81\n");
            if (!CASE("idle")) {
                if (t == 10) feed("ARM,seq=73\n");
                if (t == 20) feed("CMD,seq=74,vx_mmps=0,w_mradps=0,timeout_ms=300\n");
                if (t == 30) feed("DUTY_START,seq=75,arm=73,mode=UP,dir=F,lo=70,hi=90,step=10\n");
                if (t>=100 && t<=420 && (t-100)%80==0 && !CASE("lost")) {
                    char line[64];
                    snprintf(line, sizeof line, "DUTY_KEEP,seq=%u,arm=73\n",76+(t-100)/80);
                    feed(line);
                }
                if (t == 150 && CASE("disarm")) feed("\x18\nDISARM,seq=81\n");
                if (t == 150 && CASE("estop")) estop=1;
                if (t == 150 && CASE("mixed")) feed("CMD,seq=77,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
                if (t == 160 && CASE("disarm")) feed("ARM,seq=82\n");
                if (t == 150 && CASE("stop_split")) feed("\x18\n");
                if (t == 154 && CASE("stop_split")) feed("DISARM,seq=81\n");
            }
        }
        #include "step.inc"
        assert(!motor_timer);
        assert(!motor_left_duty_permille && !motor_right_duty_permille);
        assert(!s_vx_mmps && !s_w_mradps && !s_distance_mm && !s_tx_fault);
        if (select_at && step >= select_at+150 &&
            (CASE("disarm") || CASE("stop_split") || CASE("estop")))
            assert(s_state != ROBOT_ARMED);
    }
    assert(select_at && ready() && sent()==(CASE("retry") ? 4U : 3U));
    assert(s_state == (CASE("estop") ? ROBOT_FAULT : ROBOT_DISARMED));
    int accepted = !(CASE("idle") || CASE("no_selection") ||
                     CASE("pre_arm_stop"));
    assert(ack_arm == accepted && ack_start == accepted);
    assert(ack_stop == (CASE("disarm") || CASE("stop_split") || CASE("pre_arm_stop")));
    assert(preview_first_permille == ((CASE("selected") || CASE("retry")) ? 70 : 0));
    if (CASE("lost")) assert(s_reason == ROBOT_REASON_CMD_TIMEOUT);
    assert(selected == !(CASE("idle") || CASE("no_selection")));
    assert(preview.phase == (selected ? PREVIEW_CLOSED : PREVIEW_IDLE));
    printf("%-15s READY writes=%u selected=%d ARM_ACK=%d START_ACK=%d first=%d PWM=0/0 %s\n",
           scenario, sent(), selected, ack_arm, ack_start, preview_first_permille, state_name(s_state));
    return 0;
}
