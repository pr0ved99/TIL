/* GPIO, ADC and encoders are simulated. Firmware processes every UART byte. */
#define main prior_main
#include "sensor_link_host_fixture.c"
#undef main

int main(void)
{
    scenario = "dry44";
    estop = 1;
    uart_mvp_init(&huart1);
    uart_mvp_start_rx();
    running = 1;
    char buf[300];
    int64_t position = 0;
    while (fgets(buf, sizeof buf, stdin)) {
        int offset;
        assert(sscanf(buf, "%u %n", &ms, &offset) == 1);
        char *op = buf + offset;
        if (*op == '!') estop = 0;
        if (*op == '+') ++position;
        uart_mvp_set_encoder_sample(0, 0, position, 0, ms, true);
        if (*op == '#' || *op == '^') {
            uart_mvp_note_boot(11);
            k1_voltage_report_t k = {.state = *op == '#' ? K1_BOTH_LOW : K1_J7_ONLY,
                .seq = ms/100, .board_ms = ms, .reason = "-", .j7_uv = *op == '#' ? 0 : 12000000};
            uart_mvp_queue_k1(&k);
        } else if (*op == '&') {
            /* One RX poll. CAN and DISARM are already queued behind the request. */
            feed(op + 1);
            feed("\x18\nDISARM,seq=4167\n");
        } else if (*op == '$') {
            feed("\x18\nDISARM,seq=4167\n");
        } else if (*op == '%') {
            ++s_error_count;
        } else if (!strchr(".!+", *op)) feed(op);
        for (int i = 0; i < 10; ++i) uart_mvp_process();
        assert(!s_has_accepted_cmd && !s_encoder_arm_valid && !s_tx_fault && s_state != ROBOT_ARMED);
        assert(s_estop_latched);
        fputs(uart, stdout);
        uart[0] = 0;
        printf("END %u %u %u\n", dry44.active, dry44.index, s_last_seq);
        fflush(stdout);
    }
}
