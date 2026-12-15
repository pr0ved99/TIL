/* Native PC experiment only. Included before handle_cmd in a temporary copy.
 * The test fixture is the only caller of preview_start. No new wire command.
 * Observe at most the first proposed level. Never pass it to the timer. */
#if !defined(__linux__) || defined(NDEBUG)
#error Requires a native test harness with assertions
#endif
#include "duty_trial.h"
static duty_trial_t preview;
static int16_t first_request;
static unsigned preview_started;
static bool preview_zero;
static uint32_t starting_errors, starting_drops, preview_seq, preview_zero_seq;

static duty_input_t preview_input(void)
{
    motor_output_applied_t out = motor_output_get_applied();
    return (duty_input_t){
        .count = {s_encoder_sample.left_count, s_encoder_sample.right_count},
        .cps = {s_left_cps, s_right_cps},
        .applied = {out.left_signed_permille, out.right_signed_permille},
        .sample_ms = s_encoder_sample.sample_ms,
        .arm_seq = s_encoder_sample.arm_seq, .last_cmd_ms = s_last_cmd_ms,
        .valid = s_encoder_sample.valid && s_encoder_sample.arm_valid &&
                 s_encoder_sample.arm_seq == s_encoder_arm_seq,
        .permitted = s_state == ROBOT_ARMED && s_encoder_arm_valid &&
            !s_estop_latched && !estop_input_active() && !s_tx_fault &&
            !s_rx_desync_pending && s_rx_line_mode == UART_RX_COLLECT &&
            !s_distance_mm && !s_vx_mmps && !s_w_mradps &&
            s_error_count == starting_errors &&
            s_rx_rb.drop_count == starting_drops
    };
}

static void preview_end(void)
{
    duty_trial_cancel(&preview);
    motor_output_stop_all();
    if (s_state == ROBOT_ARMED) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
}

/* An explicit local start in the test process only, after an accepted zero. */
static bool preview_start(duty_plan_t plan)
{
    if (preview_started || !preview_zero || s_state != ROBOT_ARMED || !s_has_accepted_cmd ||
        s_encoder_arm_seq == UINT32_MAX || s_line_len || ring_buffer_available(&s_rx_rb) ||
        s_last_accepted_cmd_ms != s_last_cmd_ms || s_last_seq != preview_zero_seq ||
        preview_zero_seq != s_encoder_arm_seq + 1U ||
        s_distance_mm || s_vx_mmps || s_w_mradps) return false;
    starting_errors = s_error_count;
    preview_seq = s_last_seq;
    starting_drops = s_rx_rb.drop_count;
    duty_input_t in = preview_input();
    preview_started = 1;
    if (duty_trial_begin(&preview, &plan, 150, &in, HAL_GetTick())) return true;
    preview_end();
    return false;
}

static void preview_poll(void)
{
    if (!preview_started || preview.phase == DUTY_ABORT) return;
    duty_input_t in = preview_input();
    /* A stop might be in an unfinished line or behind the RX byte budget.
     * Fail closed at the first possible handoff, even for a partial PING. */
    if (HAL_GetTick() - preview.still_ms >= 400U &&
        (s_line_len || s_line_overflow || ring_buffer_available(&s_rx_rb)))
        in.permitted = false;
    int16_t proposed = duty_trial_update(&preview, &in, HAL_GetTick());
    if (proposed != 0) first_request = proposed;
    if (proposed || preview.phase == DUTY_ABORT || preview.phase == DUTY_DONE)
        preview_end();
}

/* This experimental session is one-shot. Permit only zero refreshes while
 * waiting. Block mixed motion and re-ARM even in the same RX batch. */
static bool preview_reject(uart_frame_parse_result_t parsed, const uart_frame_t *f)
{
    if (!preview_started) return false;
    if (parsed == UART_FRAME_PARSE_OK) {
        if (f->type == UART_FRAME_TYPE_DISARM || f->type == UART_FRAME_TYPE_PING)
            return false;
        if (preview.phase == DUTY_REST && f->type == UART_FRAME_TYPE_CMD &&
            !f->vx_mmps && !f->w_mradps && !f->distance_mm && f->timeout_ms == 300U &&
            preview_seq != UINT32_MAX && f->seq == preview_seq + 1U) {
            preview_seq = f->seq;
            return false;
        }
    }
    preview_end();
    return true;
}
