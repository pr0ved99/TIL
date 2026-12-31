/* Included only by uart_mvp_protocol.c in legacy UART fault-test builds.
 * These hooks change replies. Motor shutdown stays in handle_disarm(). */
static uint8_t s_stale_disarm_ack_sent;
static uint8_t s_duplicate_disarm_ack_seq_sent;
static uint8_t s_trailing_comma_disarm_ack_sent;
static uint8_t s_overflow_disarm_ack_seq_sent;
static uint8_t s_partial_frame_name_disarm_ack_sent;
static uint8_t s_wrong_disarm_ack_type_sent;
static uint8_t s_embedded_cr_disarm_ack_sent;
static uint8_t s_control_byte_disarm_ack_sent;
static uint8_t s_overlong_disarm_ack_sent;
static uint8_t s_stale_pong_sent;

#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
static uint8_t s_cmd_ack_drop_used;
static uint8_t s_cmd_ack_drop_zero_count;
#endif

#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
typedef struct {
    uint8_t used;
    uint8_t pending;
    uint8_t zero_cmd_seen;
    uint32_t seq;
    uint32_t processed_ms;
} delayed_disarm_ack_t;

static delayed_disarm_ack_t s_delayed_disarm_ack;
#endif

static void uart_fault_reset(void)
{
    s_stale_disarm_ack_sent = 0u;
    s_duplicate_disarm_ack_seq_sent = 0u;
    s_trailing_comma_disarm_ack_sent = 0u;
    s_overflow_disarm_ack_seq_sent = 0u;
    s_partial_frame_name_disarm_ack_sent = 0u;
    s_embedded_cr_disarm_ack_sent = 0u;
    s_control_byte_disarm_ack_sent = 0u;
    s_overlong_disarm_ack_sent = 0u;
    s_wrong_disarm_ack_type_sent = 0u;
    s_stale_pong_sent = 0u;
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    s_delayed_disarm_ack = (delayed_disarm_ack_t){0};
#endif
#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
    s_cmd_ack_drop_used = 0U;
    s_cmd_ack_drop_zero_count = 0U;
#endif
}

#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
static uint8_t drop_cmd_ack_once(uint32_t seq)
{
    const motor_output_applied_t applied = motor_output_get_applied();
    if (s_cmd_ack_drop_used != 0U) {
        return 0U;
    }
    if (s_state != ROBOT_ARMED || s_estop_latched != 0U ||
        estop_input_active() != 0U || s_vx_mmps != 0 || s_w_mradps != 0 ||
        applied.left_signed_permille != 0 || applied.right_signed_permille != 0 ||
        s_left_cps != 0 || s_right_cps != 0) {
        s_cmd_ack_drop_zero_count = 0U;
        return 0U;
    }
    if (++s_cmd_ack_drop_zero_count < 10U) {
        return 0U;
    }
    s_cmd_ack_drop_used = 1U;
    uart_sendf("TEST_CMD_ACK_DROP,seq=%lu,t_ms=%lu,zero_count=%lu\n",
        (unsigned long)seq,
        (unsigned long)HAL_GetTick(),
        (unsigned long)s_cmd_ack_drop_zero_count);
    return 1U;
}
#endif

#if UART_MVP_CMD_FAULTS
static void uart_fault_on_arm(void)
{
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    s_delayed_disarm_ack.zero_cmd_seen = 0U;
#endif
#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
    s_cmd_ack_drop_zero_count = 0U;
#endif
}

static bool uart_fault_on_cmd(uint32_t seq)
{
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    s_delayed_disarm_ack.zero_cmd_seen =
        (uint8_t)(s_vx_mmps == 0 && s_w_mradps == 0);
#endif
#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
    return drop_cmd_ack_once(seq) != 0U;
#else
    (void)seq;
    return false;
#endif
}
#endif

#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
static uint8_t take_delayed_disarm_ack_eligibility(void)
{
    const motor_output_applied_t applied = motor_output_get_applied();
    const uint8_t eligible = (uint8_t)(s_delayed_disarm_ack.used == 0U &&
        s_delayed_disarm_ack.zero_cmd_seen != 0U &&
        s_state == ROBOT_ARMED && s_estop_latched == 0U &&
        estop_input_active() == 0U && s_vx_mmps == 0 && s_w_mradps == 0 &&
        applied.left_signed_permille == 0 && applied.right_signed_permille == 0 &&
        s_left_cps == 0 && s_right_cps == 0);
    s_delayed_disarm_ack.zero_cmd_seen = 0U;
    return eligible;
}

static void delayed_disarm_ack_schedule(uint32_t seq)
{
    s_delayed_disarm_ack.used = 1U;
    s_delayed_disarm_ack.pending = 1U;
    s_delayed_disarm_ack.seq = seq;
    s_delayed_disarm_ack.processed_ms = HAL_GetTick();
    uart_sendf("TEST_ACK_DELAY,seq=%lu,t_ms=%lu,delay_ms=%lu\n",
        (unsigned long)seq,
        (unsigned long)s_delayed_disarm_ack.processed_ms,
        (unsigned long)UART_MVP_DELAY_DISARM_ACK_MS);
}

static void delayed_disarm_ack_poll(void)
{
    if (s_delayed_disarm_ack.pending == 0U ||
        (uint32_t)(HAL_GetTick() - s_delayed_disarm_ack.processed_ms) <
            UART_MVP_DELAY_DISARM_ACK_MS) {
        return;
    }
    s_delayed_disarm_ack.pending = 0U;
    /* Original processing time: this is an old response, not a new stop. */
    uart_sendf("ACK,seq=%lu,type=DISARM,t_ms=%lu\n",
        (unsigned long)s_delayed_disarm_ack.seq,
        (unsigned long)s_delayed_disarm_ack.processed_ms);
}
#endif

#if UART_MVP_PONG_FAULTS
static bool try_test_pong(uint32_t command_seq)
{
#if UART_MVP_SUPPRESS_PONG_TEST_ENABLED
    (void)command_seq;
    return true;
#else
    if (s_stale_pong_sent == 0u) {
        s_stale_pong_sent = 1u;
        uart_sendf("PONG,seq=%lu,t_ms=%lu\n",
                (unsigned long)(command_seq - 1u),
                (unsigned long)HAL_GetTick());
        return true;
    }
    return false;
#endif
}
#endif

#if UART_MVP_DISARM_FAULTS
/* A one-shot fault replaces the normal reply, never the stop operation. */
static bool try_disarm_test_ack(uint32_t command_seq)
{
    (void)command_seq;
#if UART_MVP_DUPLICATE_DISARM_ACK_SEQ_ONCE_TEST_ENABLED
    if (s_duplicate_disarm_ack_seq_sent == 0u) {
        s_duplicate_disarm_ack_seq_sent = 1u;
        uart_sendf(
            "ACK,seq=%lu,seq=%lu,type=DISARM,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_TRAILING_COMMA_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_trailing_comma_disarm_ack_sent == 0u) {
        s_trailing_comma_disarm_ack_sent = 1u;
        uart_sendf(
            "ACK,seq=%lu,type=DISARM,t_ms=%lu,\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_OVERFLOW_DISARM_ACK_SEQ_ONCE_TEST_ENABLED
    if (s_overflow_disarm_ack_seq_sent == 0u) {
        s_overflow_disarm_ack_seq_sent = 1u;
        uart_sendf(
            "ACK,seq=4294967296,type=DISARM,t_ms=%lu\n",
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_PARTIAL_FRAME_NAME_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_partial_frame_name_disarm_ack_sent == 0U) {
        s_partial_frame_name_disarm_ack_sent = 1U;
        uart_sendf(
            "AC,seq=%lu,type=DISARM,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_EMBEDDED_CR_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_embedded_cr_disarm_ack_sent == 0u) {
        s_embedded_cr_disarm_ack_sent = 1u;
        uart_sendf(
            "ACK,seq=%lu,\rtype=DISARM,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_CONTROL_BYTE_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_control_byte_disarm_ack_sent == 0u) {
        s_control_byte_disarm_ack_sent = 1u;
        uart_sendf(
            "ACK,seq=%lu," "\x01" "type=DISARM,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_OVERLONG_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_overlong_disarm_ack_sent == 0u) {
        uint8_t overlong_tail[257u];
        size_t i;

        s_overlong_disarm_ack_sent = 1u;

        uart_sendf(
            "ACK,seq=%lu,type=DISARM,t_ms=%lu,",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );

        for (i = 0U; i < 256U; i++) {
            overlong_tail[i] = (uint8_t)'X';
        }

        overlong_tail[256U] = (uint8_t)'\n';

        (void)HAL_UART_Transmit(
            s_uart,
            overlong_tail,
            (uint16_t)sizeof(overlong_tail),
            100
        );
        return true;
    }
#endif
#if UART_MVP_STALE_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_stale_disarm_ack_sent == 0u) {
        s_stale_disarm_ack_sent = 1u;
        send_ack(command_seq - 1u, "DISARM");
        return true;
    }
#endif
#if UART_MVP_WRONG_DISARM_ACK_TYPE_ONCE_TEST_ENABLED
    if (s_wrong_disarm_ack_type_sent == 0u) {
        s_wrong_disarm_ack_type_sent = 1u;
        send_ack(command_seq, "ARM");
        return true;
    }
#endif
    return false;
}
#endif
