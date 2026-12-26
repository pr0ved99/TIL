/* The host fixture supplies real C dispatch, ADC callbacks and motor mapping.
 * Only input pins, compare registers and the injected shaft trajectory are fake. */
#define main previous_main
#include "air_hal.c"
#undef main

int main(void)
{
    scenario = "air48";
    uart_mvp_init(&huart1);
    uart_mvp_start_rx();
    assert(motor_output_init(&htim4) == HAL_OK);
    k1_service_start();
    running = 1;
    char buf[320];
    int64_t count[2] = {0}, prev[2] = {0};
    int cps[2] = {0};
    while (fgets(buf, sizeof buf, stdin)) {
        int pos;
        assert(sscanf(buf, "%u %n", &ms, &pos) == 1);
        char *op = buf + pos;
        if (*op == '!') estop = 1;
        if (*op == '~') estop = 0;
        if (*op == 'u') ++link_usb_errors;
        if (*op == 'e') ++s_error_count;
        if (*op == 'd') ++s_adc_dma_completed_blocks;
        if (*op == 'g') link_error = "test";
        if (*op == 'p') compare[1] = 41U;
        if (*op == 'o') ++count[1];
        if (*op == 'q') --count[1];
        if (*op == 'r') --count[0];
        if (*op == 'j') count[0] += 5000;
        if (*op == 'm') ++count[0];
        if (*op == 'h') {
            k1_voltage_report_t v = s_k1_monitor.last;
            v.j8_uv = v.j7_uv - 100001U;
            uart_mvp_queue_k1(&v);
        }
        if (*op == 'i') uart_mvp_queue_k1(&s_k1_monitor.last);
        if (*op == 's') cps[0] = 1000;
        if (*op == 'x') air48_channels_ok = false;
        if (*op == 'a') ++s_encoder_arm_seq;
        if (*op == 'v') air48_high = false;
        if (*op == 'c') feed("KEEP,AS");
        if (*op == 'b') stream.CR = 0;
        if (*op == 'w') inject_write = 1;
        if (*op == 'z') inject_write = 2;
        if (*op == 'f') freeze = true;
        if (*op == '#' && !stops) {
            /* # defaults to both rails high on boot 11. L = both low,
             * J = upstream only, H = both high. Optional 2 marks a fresh MCU. */
            bool next = op[1] != '\n' && op[1] != 0 && op[2] == '2';
            uart_mvp_note_boot(next ? 12U : 11U);
            complete(ms/100U % 2U == 0, op[1] == 'L' ? 200 : 215000, 150800,
                     (op[1] == 'L' || op[1] == 'J') ? 200 : 215000);
            k1_service_poll();
        } else if (*op == '$') feed("\x18\nDISARM,seq=4167\n");
        else if (*op == '&') { feed(op+1); feed("\x18\nDISARM,seq=4167\n"); }
        else if (*op >= 'A' && *op <= 'Z') feed(op);
        if (*op == '.' || *op == '#') {
            for (unsigned i=0; i<2; ++i) {
                if (compare[i+1] && !freeze) count[i] += 4;
                if (!(ms%100)) {
                    cps[i] = (int)(count[i]-prev[i])*10;
                    prev[i] = count[i];
                }
            }
        }
        air48_encoder_time(ms, ms-ms%100, ms-ms%100);
        uart_mvp_set_encoder_sample(cps[0], cps[1], count[0], count[1], ms, *op != 'n');
        air48_gyro_ms = ms;
        ++link_gyro_count;
        air48_preempt();
        for (int i=0; i<10; ++i) uart_mvp_process();
        fputs(uart,stdout);
        uart[0]=0;
        printf("END %u %u %u %u %s %u %u\n", air48.phase, dry44.active, compare[1], compare[2],
            air48.reason ? air48.reason : "-", air48.on, air48.off);
        fflush(stdout);
    }
}
