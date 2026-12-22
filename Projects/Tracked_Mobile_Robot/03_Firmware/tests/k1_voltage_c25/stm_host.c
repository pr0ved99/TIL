/* Same HAL and DMA mock as C-24. Keep its original main and regression checks. */
#define main run_c24
#include "sensor_link_host_fixture.c"
#undef main

static void priority_test(void)
{
    k1_voltage_report_t k = {.seq=2, .board_ms=ms, .state=K1_BOTH_LOW, .reason=""};
    const char gyro[] = "IMU_GYRO,rx_ms=9\r\n";
    const uint8_t tel[] = "TEL,example\n", reply[] = "ACK,example\n";
    uart_mvp_queue_k1(&k);
    k.seq++;
    uart_mvp_queue_k1(&k);
    uart_mvp_queue_gyro(gyro, sizeof gyro - 1, ms);
    uart_tx_enqueue(tel, sizeof tel - 1, true);
    uart_tx_enqueue(reply, sizeof reply - 1, false);
    for (int i = 0; i < 6; ++i) uart_tx_poll();
    assert(!strcmp(uart, "ACK,example\nTEL,example\nIMU_GYRO,rx_ms=9\r\n"
                        "K1,seq=3,ms=100,valid=1,j7_uv=0,j8_uv=0,state=BOTH_LOW,reason=-\r\n"));
    uart[0] = 0;
    uart_mvp_queue_k1(&k);
    ms += 51;
    uart_tx_poll();
    assert(!uart[0] && !s_tx_k1_len && !s_tx_fault);
    k.board_ms=ms;
    uart_mvp_queue_k1(&k);
    uart_mvp_init(&huart1);
    uart_tx_poll();
    assert(!s_tx_k1_len && !uart[0]);
}

int main(int argc, char **argv)
{
    if (argc > 1) {
        int result=run_c24(argc, argv);
        fputs(uart, stdout);
        return result;
    }
    scenario="normal";
    ms=100;
    uart_mvp_init(&huart1);
    running=1;
    priority_test();
    unsigned seq, at, up, ref, down;
    assert(scanf("%u", &ms) == 1);
    running=0;
    k1_service_start();
    running=1;
    while (scanf("%u %u %u %u %u", &seq,&at,&up,&ref,&down)==5) {
        ms=at;
        complete((seq-1U)%2U,up,ref,down);
        k1_service_poll();
        uart_tx_poll();
        assert(!s_tx_fault && !s_k1_stats.stopped && !strncmp(uart,"K1,",3));
        fputs(uart,stdout);
        uart[0]=0;
    }
    assert(feof(stdin));
    return 0;
}
