/* Host UART/ADC fixture. PWM start and nonzero GPIO writes assert in the mock. */
#define main previous_fixture
#include "sensor_link_host_fixture.c"
#undef main

int main(void)
{
    scenario = "c41";
    uart_mvp_init(&huart1);
    uart_mvp_start_rx();
    k1_service_start();
    running = 1;
    char input[200];
    while (fgets(input, sizeof input, stdin)) {
        if (*input == '@') {
            assert(sscanf(input+1, "%u", &ms) == 1);
        } else if (*input == '#') {
            complete(0, 215000, 150800, 215000);
            k1_service_poll();
            assert(pair41.msg.stm && !s_k1_stats.stopped);
        } else if (*input == '!') {
            ms = 300;
            feed("DISARM,seq=19\n"); /* Stop and next offer due on precisely the same poll. */
        } else if (*input == '%') {
            char line[SENSOR41_LEN+2];
            sensor41_t reply = {pair41.msg.stm, pair41.msg.ms, 99, 1};
            assert(sensor41_write(line, sizeof line, 'E', reply) == SENSOR41_LEN+1);
            line[21] = 0;
            for (size_t i=0; i<=SENSOR41_LEN; ++i) {
                *rx = (uint8_t)line[i];
                HAL_UART_RxCpltCallback(&huart1);
            }
        } else if (*input == '?') {
            printf("peer=%u,%u,%u,%u,err=%u,last=%u\n", pair41.msg.stm, pair41.msg.ms,
                   pair41.msg.esp, pair41.msg.round, s_error_count, s_last_seq);
        } else {
            feed(input);
        }
        for (unsigned i=0; i<10; ++i) uart_mvp_process();
        assert(!s_has_accepted_cmd && !s_encoder_arm_valid && !s_tx_fault);
        assert(s_state != ROBOT_ARMED);
        fputs(uart, stdout);
        uart[0] = 0;
    }
    return 0;
}
