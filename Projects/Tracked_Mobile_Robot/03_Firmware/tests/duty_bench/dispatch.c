/* Run the old ground selection through the real UART dispatcher with a fake HAL. */
#include "mock_uart.inc"

static void receive(const char *line)
{
    handle_line(line, strlen(line));
}

int main(void)
{
    scenario = "duty";
    uart_mvp_init(&huart1);
    assert(preview.phase == PREVIEW_IDLE && s_state == ROBOT_DISARMED);

    /* Invalid pair IDs must never produce a nonzero duty. */
    const int left[] = {0, 90, -90, -90, 90, 120, 0};
    const int right[] = {0, 90, -90, 90, -90, 120, 0};
    for (unsigned p = 0; p < sizeof left / sizeof left[0]; p++) {
        preview.track_pair = p;
        int pm = left_track_sign(p) * track_pair_permille(p);
        assert(pm == left[p] && right_track_pwm(pm) == right[p]);
    }
    preview.track_pair = 0;
    receive("GDD5,400,2100,P137,DUTY_GROUND,seq=9,arm=12");
    assert(preview.phase == PREVIEW_IDLE && s_state == ROBOT_DISARMED);
    receive("GDD5,400,2100,P137,DUTY_GROUND,seq=9,arm=10");
    assert(preview.phase == PREVIEW_WAIT_ARM && s_state == ROBOT_DISARMED);
    assert(preview_live(ms + 299) && !preview_live(ms + 300));
    estop = 1;
    assert(!preview_live(ms));
    estop = 0;
    receive("ARM,seq=10");
    assert(preview.phase == PREVIEW_WAIT_ZERO && s_state == ROBOT_ARMED);
    receive("CMD,seq=11,vx_mmps=0,w_mradps=0,timeout_ms=300");
    assert(preview.phase == PREVIEW_WAIT_START);
    receive("DISARM,seq=12");
    assert(preview.phase == PREVIEW_CLOSED && s_state == ROBOT_DISARMED);
    motor_output_applied_t pwm = motor_output_get_applied();
    assert(!pwm.left_signed_permille && !pwm.right_signed_permille);
    return 0;
}
