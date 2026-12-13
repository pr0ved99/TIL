/* Native PC fixture. The only endpoints are the simulated ESP and JS harness. */
extern void link_begin(void);
extern void link_reply(unsigned tick, const char *bytes);
extern void link_input(unsigned tick, const char *cmd);
extern const char *link_pump(unsigned tick, int broadcast);

static unsigned wire_ms(size_t n) { return (10000U * n + 115199U) / 115200U; }

int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    estop = CASE("active");
    ms = 1000U;
#if !TMR_SENSOR_LINK_BENCH_ENABLED
    TIM_HandleTypeDef htim4 = { .Instance = TIM4 };
#endif
    #include "start.inc"
    assert(rx && starts == (TMR_SENSOR_LINK_BENCH_ENABLED ? 0U : 2U));
    running = 1;
    link_begin();
    int cut = 0, no_rx = 0, frozen = 0;
    unsigned arrive = 0;
    char flight[160] = {0};
    for (step = 0; step < 4500U; ++step) {
        if (step % 20U == 0) {
            char msg[256];
            for (;;) {
                if (!fgets(msg, sizeof msg, stdin)) return 0;
                msg[strcspn(msg, "\r\n")] = 0;
                if (!strcmp(msg, "!tick")) break;
                if (!strcmp(msg, "!cut")) cut = 1;
                else if (!strcmp(msg, "!rx")) no_rx = 1;
                else if (!strcmp(msg, "!freeze")) frozen = 1;
                else if (!strcmp(msg, "!estop")) estop = 1;
                else if (!strcmp(msg, "!release")) estop = 0;
                else link_input(step, msg);
            }
            const char *out = link_pump(step, !frozen);
            if (*out) {
                printf("TX %u ", step);
                for (const char *c = out; *c; ++c) {
                    if (*c == '\x18') printf("<CAN>");
                    else if (*c == '\n') printf("<LF>");
                    else if (*c != '\r') putchar(*c);
                }
                putchar('\n');
            }
            if (*out && !cut) {
                assert(!*flight && strlen(out) < sizeof flight);
                strcpy(flight, out);
                arrive = step + wire_ms(strlen(out));
            }
        }
        if (step == arrive && *flight) {
            if (!cut) feed(flight);
            flight[0] = 0;
        }
        if (huart1.busy && step == uart_done) {
            if (!cut && !no_rx) link_reply(step, uart);
            huart1.busy = 0;
            uart[0] = 0;
            HAL_UART_TxCpltCallback(&huart1);
        }
        progress();
        if (ms <= 1000U + step) {
            ms = 1000U + step;
            #include "step.inc"
            assert(!s_tx_fault);
            motor_output_applied_t a = motor_output_get_applied();
            assert(pwm[1] == motor_left_duty_permille && pwm[2] == motor_right_duty_permille);
            assert(pwm[1] <= 200 && pwm[2] <= 200);
            if (TMR_SENSOR_LINK_BENCH_ENABLED || s_state != ROBOT_ARMED || estop)
                assert(!pwm[1] && !pwm[2]);
            static int old_left, old_right;
            static robot_state_t old_state;
            static uint32_t prev_cmd;
            static robot_reason_t old_reason;
            if (old_left != a.left_signed_permille || old_right != a.right_signed_permille ||
                old_state != s_state || old_reason != s_reason || prev_cmd != s_last_cmd_ms || !step) {
                printf("OBS %u %s %s %d %d %d %d %u\n", ms-1000U, state_name(s_state),
                       reason_name(s_reason), (int)s_vx_mmps, (int)s_w_mradps,
                       a.left_signed_permille, a.right_signed_permille,
                       s_last_cmd_ms ? (unsigned)(s_last_cmd_ms-1000U) : 0U);
                old_left = a.left_signed_permille;
                old_right = a.right_signed_permille;
                old_state = s_state;
                old_reason = s_reason;
                prev_cmd = s_last_cmd_ms;
            }
        }
        if (step % 20U == 19U) {
            printf("TICK %u %u %u %u\n", step+1, (unsigned)link_gyro_count,
                   (unsigned)link_poll_max_ms, (unsigned)link_enc_max_ms);
            fflush(stdout);
        }
    }
    return 0;
}
