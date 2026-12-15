/* PC only. One dedicated, locally selected session per test process.
 * This temporary adapter never forwards a proposed duty to motor_output. */
#if !defined(__linux__) || defined(NDEBUG)
#error Native test with assertions required
#endif
#include "duty_uart.h"

typedef enum { WAIT_ARM, WAIT_ZERO, WAIT_START, WAIT_KEEP, CLOSED } pc_phase_t;
static pc_phase_t pc_phase;
static uint32_t pc_arm, pc_seq, pc_errors, pc_drops;
static duty_trial_t pc_trial;
static int16_t pc_observed;
static uint32_t pc_first_ms;
static bool pc_enabled;

static void pc_end(void)
{
    pc_phase = CLOSED;
    duty_trial_cancel(&pc_trial);
    motor_output_stop_all();
    if (s_state == ROBOT_ARMED) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
}

static duty_input_t pc_input(void)
{
    motor_output_applied_t out = motor_output_get_applied();
    return (duty_input_t){
        .count = {s_encoder_sample.left_count, s_encoder_sample.right_count},
        .cps = {s_left_cps, s_right_cps},
        .applied = {out.left_signed_permille, out.right_signed_permille},
        .sample_ms = s_encoder_sample.sample_ms, .arm_seq = s_encoder_sample.arm_seq,
        .last_cmd_ms = s_last_cmd_ms,
        .valid = s_encoder_sample.valid && s_encoder_sample.arm_valid &&
                 s_encoder_sample.arm_seq == pc_arm,
        .permitted = pc_enabled && s_state == ROBOT_ARMED && s_encoder_arm_valid &&
            s_encoder_arm_seq == pc_arm && !s_estop_latched && !estop_input_active() &&
            !s_tx_fault && !s_rx_desync_pending && s_rx_line_mode == UART_RX_COLLECT &&
            !s_distance_mm && !s_vx_mmps && !s_w_mradps &&
            s_error_count == pc_errors && ring_buffer_dropped(&s_rx_rb) == pc_drops
    };
}

static bool pc_accept(const duty_msg_t *m)
{
    uint32_t now = HAL_GetTick();
    duty_input_t in = pc_input();
    if (!in.permitted || !in.valid || m->arm_seq != pc_arm ||
        pc_seq == UINT32_MAX || m->seq != pc_seq + 1U ||
        now - s_last_cmd_ms >= 300U || s_cmd_timeout_ms != 300U) return false;

    if (m->type == DUTY_MSG_START) {
        if (pc_phase != WAIT_START || !s_has_accepted_cmd ||
            s_last_accepted_cmd_ms != s_last_cmd_ms) return false;
        in.last_cmd_ms = now;
        /* The sender has no field for the local cap. */
        if (!duty_trial_begin(&pc_trial, &m->plan, 150U, &in, now)) return false;
        pc_phase = WAIT_KEEP;
    } else {
        if (pc_phase != WAIT_KEEP || m->type != DUTY_MSG_KEEP) return false;
        /* Validate against the OLD heartbeat and sample before ACK. Leave
         * any transition to pc_poll, after the rest of this RX batch. */
        duty_trial_t check = pc_trial;
        (void)duty_trial_update(&check, &in, now);
        if (check.phase == DUTY_ABORT || check.phase == DUTY_DONE) {
            pc_trial = check;
            return false;
        }
    }

    s_last_seq = pc_seq = m->seq;
    s_last_accepted_cmd_ms = s_last_cmd_ms = now;
    send_ack(m->seq, m->type == DUTY_MSG_START ? "DUTY_START" : "DUTY_KEEP");
    return true;
}

/* false hands the line back to the saved UART implementation. */
static bool pc_intercept(const char *line, size_t len, uart_frame_parse_result_t parsed,
                         const uart_frame_t *f)
{
    if (parsed == UART_FRAME_PARSE_OK) {
        if (f->type == UART_FRAME_TYPE_DISARM) {
            pc_end();
            return false;
        }
        if (f->type == UART_FRAME_TYPE_PING) return false;
        if (pc_enabled && pc_phase == WAIT_ARM && f->type == UART_FRAME_TYPE_ARM &&
            f->seq <= UINT32_MAX - 3U && s_state == ROBOT_DISARMED &&
            !s_tx_fault && !s_estop_latched && !estop_input_active()) {
            pc_arm = pc_seq = f->seq;
            pc_errors = s_error_count;
            pc_drops = ring_buffer_dropped(&s_rx_rb);
            pc_phase = WAIT_ZERO;
            return false;
        }
        if (pc_enabled && pc_phase == WAIT_ZERO && f->type == UART_FRAME_TYPE_CMD &&
            s_state == ROBOT_ARMED && f->seq == pc_arm + 1U && f->timeout_ms == 300U &&
            !f->vx_mmps && !f->w_mradps && !f->distance_mm) {
            pc_seq = f->seq;
            pc_phase = WAIT_START;
            return false;
        }
    }
    duty_msg_t m;
    bool decoded = duty_uart_parse(line, len, &m);
    if (decoded && pc_accept(&m)) return true;
    pc_end();
    send_err(decoded ? m.seq : f->seq, decoded ?
        (m.type == DUTY_MSG_START ? "DUTY_START" : "DUTY_KEEP") :
        uart_frame_type_name(f->type), "TRIAL_BLOCKED");
    return true;
}

static void pc_poll(void)
{
    if (pc_phase == CLOSED || pc_phase == WAIT_ARM) return;
    duty_input_t in = pc_input();
    if (!in.permitted || s_line_overflow) {
        pc_end();
        return;
    }
    if (pc_phase != WAIT_KEEP) return;
    uint32_t now = HAL_GetTick();
    /* Check a tentative transition every poll. While a line is incomplete,
     * the old state retains its clocks. Noise cannot buy a fresh timeout. */
    duty_trial_t next = pc_trial;
    int16_t level = duty_trial_update(&next, &in, now);
    if (level && (s_line_len || ring_buffer_available(&s_rx_rb))) return;
    pc_trial = next;
    if (level) {
        pc_observed = level;
        pc_first_ms = now;
    }
    if (level || next.phase == DUTY_ABORT || next.phase == DUTY_DONE) pc_end();
}
