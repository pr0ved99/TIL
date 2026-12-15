/* 시험용 빌드는 한 회차의 첫 듀티만 계산하고 종료한다. */
#if TMR_DUTY_PREVIEW_ENABLED
#include "duty_uart.h"

#if TMR_SENSOR_LINK_BENCH_ENABLED || UART_MVP_OUTPUT_TEST_ENABLED || \
    UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED || UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
#error "Use a dedicated duty preview build"
#endif

typedef enum {
    PREVIEW_IDLE, PREVIEW_WAIT_ARM, PREVIEW_WAIT_ZERO,
    PREVIEW_WAIT_START, PREVIEW_WAIT_KEEP, PREVIEW_CLOSED
} preview_phase_t;

static struct {
    preview_phase_t phase;
    uint32_t arm, seq, selected_ms, errors, drops;
    duty_trial_t trial;
} preview;
/* 디버거에서도 읽을 수 있는 계산값. PWM 적용값은 계속 0이다. */
static volatile int16_t preview_first_permille;

static void preview_close(void)
{
    if (preview.phase == PREVIEW_IDLE || preview.phase == PREVIEW_CLOSED) return;
    preview.phase = PREVIEW_CLOSED;
    duty_trial_cancel(&preview.trial);
    motor_output_stop_all();
    if (s_state == ROBOT_ARMED) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
}

/* 선택 대기 중과 ARM 이후의 조건을 분리한다. */
static bool preview_ready(void)
{
    const motor_output_applied_t out = motor_output_get_applied();
    return !s_tx_fault && !s_estop_latched && !estop_input_active() &&
        !s_rx_desync_pending && s_rx_line_mode == UART_RX_COLLECT &&
        !s_line_overflow && !s_distance_mm && !s_vx_mmps && !s_w_mradps &&
        !out.left_signed_permille && !out.right_signed_permille;
}

static bool preview_live(uint32_t now)
{
    if (!preview_ready() || s_error_count != preview.errors ||
        ring_buffer_dropped(&s_rx_rb) != preview.drops) return false;
    if (preview.phase == PREVIEW_WAIT_ARM)
        return s_state == ROBOT_DISARMED &&
            now - preview.selected_ms < CMD_TIMEOUT_DEFAULT_MS;
    return s_state == ROBOT_ARMED && s_encoder_arm_valid &&
        s_encoder_arm_seq == preview.arm && s_cmd_timeout_ms == CMD_TIMEOUT_DEFAULT_MS &&
        now - s_last_cmd_ms < CMD_TIMEOUT_DEFAULT_MS;
}

static duty_input_t preview_input(uint32_t now)
{
    const motor_output_applied_t out = motor_output_get_applied();
    return (duty_input_t){
        .count = {s_encoder_sample.left_count, s_encoder_sample.right_count},
        .cps = {s_left_cps, s_right_cps},
        .applied = {out.left_signed_permille, out.right_signed_permille},
        .sample_ms = s_encoder_sample.sample_ms, .arm_seq = s_encoder_sample.arm_seq,
        .last_cmd_ms = s_last_cmd_ms,
        .valid = s_encoder_sample.valid && s_encoder_sample.arm_valid &&
                 s_encoder_sample.arm_seq == preview.arm,
        .permitted = preview_live(now)
    };
}

static void preview_ack(uint32_t seq, const char *type, uint32_t now)
{
    preview.seq = s_last_seq = seq;
    s_last_accepted_cmd_ms = s_last_cmd_ms = now;
    s_has_accepted_cmd = 1U;
    send_ack(seq, type);
}

static bool preview_message(const duty_msg_t *m, uint32_t now)
{
    if (m->type == DUTY_MSG_SELECT) {
        /* 선택만으로 ARM을 실행하지 않는다. seq 순환은 허용하지 않는다. */
        if (preview.phase != PREVIEW_IDLE || s_state != ROBOT_DISARMED ||
            !preview_ready() || m->seq > UINT32_MAX - 4U ||
            m->arm_seq != m->seq + 1U) return false;
        preview.phase = PREVIEW_WAIT_ARM;
        preview.arm = m->arm_seq;
        preview.seq = m->seq;
        preview.selected_ms = now;
        preview.errors = s_error_count;
        preview.drops = ring_buffer_dropped(&s_rx_rb);
        send_ack(m->seq, "DUTY_SELECT");
        return true;
    }

    duty_input_t in = preview_input(now);
    if (!in.permitted || !in.valid || m->arm_seq != preview.arm ||
        preview.seq == UINT32_MAX || m->seq != preview.seq + 1U) return false;
    if (m->type == DUTY_MSG_START && preview.phase == PREVIEW_WAIT_START) {
        in.last_cmd_ms = now;
        if (!duty_trial_begin(&preview.trial, &m->plan, 150U, &in, now)) return false;
        preview.phase = PREVIEW_WAIT_KEEP;
        preview_ack(m->seq, "DUTY_START", now);
        return true;
    }
    if (m->type != DUTY_MSG_KEEP || preview.phase != PREVIEW_WAIT_KEEP) return false;

    /* 이전 승인 시각으로 먼저 검사한다. 남은 RX 처리 전에 전환을 확정하지 않는다. */
    duty_trial_t check = preview.trial;
    (void)duty_trial_update(&check, &in, now);
    if (check.phase == DUTY_ABORT || check.phase == DUTY_DONE) {
        preview.trial = check;
        return false;
    }
    preview_ack(m->seq, "DUTY_KEEP", now);
    return true;
}

/* false일 때만 기존 처리기로 넘긴다. 허용 목록은 PING, DISARM, 선택 후 ARM이다. */
static bool preview_intercept(const char *line, size_t len,
    uart_frame_parse_result_t parsed, const uart_frame_t *f)
{
    const uint32_t now = HAL_GetTick();
    if (parsed == UART_FRAME_PARSE_OK) {
        if (f->type == UART_FRAME_TYPE_DISARM) {
            preview_close();
            return false;
        }
        if (f->type == UART_FRAME_TYPE_PING) return false;
        if (f->type == UART_FRAME_TYPE_ARM && preview.phase == PREVIEW_WAIT_ARM &&
            f->seq == preview.arm && preview_live(now)) {
            preview.seq = f->seq;
            preview.phase = PREVIEW_WAIT_ZERO;
            return false;
        }
        /* 0 명령도 일반 모터 변환 함수를 통과시키지 않는다. */
        if (f->type == UART_FRAME_TYPE_CMD && preview.phase == PREVIEW_WAIT_ZERO &&
            preview_live(now) && f->seq == preview.arm + 1U &&
            f->timeout_ms == CMD_TIMEOUT_DEFAULT_MS &&
            !f->vx_mmps && !f->w_mradps && !f->distance_mm) {
            preview.phase = PREVIEW_WAIT_START;
            preview_ack(f->seq, "CMD", now);
            return true;
        }
    }
    duty_msg_t m;
    bool decoded = duty_uart_parse(line, len, &m);
    if (decoded && preview_message(&m, now)) return true;
    preview_close();
    const char *type = uart_frame_type_name(f->type);
    if (decoded) {
        if (m.type == DUTY_MSG_SELECT) type = "DUTY_SELECT";
        else if (m.type == DUTY_MSG_START) type = "DUTY_START";
        else type = "DUTY_KEEP";
    }
    send_err(decoded ? m.seq : f->seq, type, "PREVIEW_BLOCKED");
    return true;
}

static void preview_poll(void)
{
    if (preview.phase == PREVIEW_IDLE || preview.phase == PREVIEW_CLOSED) return;
    const uint32_t now = HAL_GetTick();
    if (!preview_live(now)) {
        preview_close();
        return;
    }
    if (preview.phase != PREVIEW_WAIT_KEEP) return;

    duty_input_t in = preview_input(now);
    duty_trial_t next = preview.trial;
    const int16_t level = duty_trial_update(&next, &in, now);
    /* 분할 수신 동안 직전 확정 시각을 유지한다. 정지 요청이 뒤에 있을 수 있다. */
    if (level && (s_line_len || ring_buffer_available(&s_rx_rb))) return;
    preview.trial = next;
    if (level || next.phase == DUTY_ABORT || next.phase == DUTY_DONE) {
        preview_close();
        if (level) {
            preview_first_permille = level;
            uart_sendf("DUTY_PREVIEW,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu\n",
                (unsigned long)preview.arm, (unsigned long)preview.seq,
                (int)level, (unsigned long)now);
        }
    }
}
#endif
