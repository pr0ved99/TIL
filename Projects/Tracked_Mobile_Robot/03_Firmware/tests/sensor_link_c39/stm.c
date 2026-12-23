/* Host-only USART1 callback and USART2 scheduler tests. No physical device. */
#define main previous_fixture
#include "sensor_link_host_fixture.c"
#undef main

static void exercise_rx(void)
{
    char line[256];
    mock_rx_low = 1;
    uart_mvp_start_rx();
    for (ms = 0; ms < 3060; ++ms) link_rx_poll();
    assert(!rx && !s_error_count && link_waits == 1);
    mock_rx_low = 0;
    link_rx_poll();
    ms += 9;
    link_rx_poll();
    assert(!rx);
    mock_rx_low = 1;
    link_rx_poll();
    mock_rx_low = 0;
    ms = UINT32_MAX - 3U;
    link_rx_poll();
    ms += 10;
    link_rx_poll();
    assert(rx && huart1.mock_rx_drains == 1);

    *rx = 'X';
    huart1.ErrorCode = HAL_UART_ERROR_FE | HAL_UART_ERROR_NE;
    HAL_UART_RxCpltCallback(&huart1);
    assert(!ring_buffer_available(&s_rx_rb) && huart1.ErrorCode);
    HAL_UART_ErrorCallback(&huart1);
    assert(link_fe == 1 && link_ne == 1 && s_error_count == 1);
    uart_mvp_process();
    feed("\030\nDISARM,seq=72\nPING,seq=73\n");
    for (step = 0; step < 45; ++step) {
        progress();
        uart_mvp_process();
    }
    assert(link_synced && strstr(uart, "ACK,seq=72,type=DISARM") && strstr(uart, "PONG,seq=73"));
    mock_rx_low = 1;
    huart1.ErrorCode = HAL_UART_ERROR_ORE;
    HAL_UART_ErrorCallback(&huart1);
    assert(link_ore == 1 && link_waits == 1 && !link_waiting);
    uart_mvp_process();
    feed("\n");
    uart_mvp_process();
    feed("ARM,seq=7\n");
    uart_mvp_process();
    assert(s_error_count == 3 && link_counts[LINK_REJECT] == 1);
    for (int i = 0; i < 140; ++i) {
        feed("X");
        uart_mvp_process();
    }
    feed("\n");
    uart_mvp_process();
    assert(link_counts[LINK_LINE] == 1);
    while (!link_counts[LINK_RING]) feed("y");
    mock_arm_fail = 1;
    link_arm_rx();
    uart_tx_force_safe();
    uart_tx_force_safe();
    assert(link_counts[LINK_ARM_ERR] == 1 && s_error_count == 7);
    assert(uart_mvp_format_diag(line, sizeof line, ms) > 0);
    printf("%s", line);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    uart_mvp_init(&huart1);
    if (CASE("rx")) {
        running = 1;
        exercise_rx();
    } else if (CASE("exchange")) {
        uart_mvp_start_rx();
        running = estop = 1;
        while (fgets(saved, sizeof saved, stdin)) {
            feed(saved);
            for (step = 0; step < 18; ++step) {
                progress();
                uart_mvp_process();
            }
            fputs(uart, stdout);
            uart[0] = 0;
        }
    } else {
        if (CASE("wrap")) ms = UINT32_MAX - 499U;
        k1_service_start();
        running = 1;
        unsigned hold = CASE("busy") ? 4 : CASE("overflow") ? 5 : 0;
        for (unsigned i = 1; i <= 20; ++i) {
            ms += 100;
            complete((i - 1U) & 1U, 215000U, 150800U, i < 5 ? 200 : 215000U);
            k1_service_poll();
            if (i <= hold) {
                huart2.busy = 1;
                link_diagnostics_process();
                huart2.busy = 0;
                if (i < hold) continue;
            }
            for (unsigned j = 0; j < 90; ++j, ++step) {
                progress();
                if (CASE("refused") && i == 1 && !j) mock_usb_fail = 1;
                link_diagnostics_process();
            }
            fputs(usb, stdout);
            usb[0] = 0;
        }
        if (CASE("stop")) {
            ms += 500U;
            k1_service_poll();
            assert(s_k1_stats.stopped);
            for (unsigned j = 0; j < 90; ++j, ++step) {
                progress();
                link_diagnostics_process();
            }
            fputs(usb, stdout);
        }
        assert(!huart2.busy && (stops == (CASE("stop") ? 1U : 0U)));
        assert(link_usb_errors == (CASE("overflow") || CASE("refused") ? 1U : 0U));
    }
    assert(!motor_timer && !s_has_accepted_cmd && s_state != ROBOT_ARMED);
    return 0;
}
