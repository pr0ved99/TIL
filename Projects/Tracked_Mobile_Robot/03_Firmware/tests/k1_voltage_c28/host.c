/* Native PC only. Reuse the C-24 simulated peripherals and production main loop. */
#define main previous_main
#include "sensor_link_host_fixture.c"
#undef main

int main(int argc, char **argv)
{
    assert(argc == 3);
    scenario = argv[1];
    unsigned injections = 0;
    assert(sscanf(argv[2], "%u", &injections) == 1 && injections < 1400);
    ms = 100;
    estop = 1;
    #include "start.inc"
    assert(rx != NULL);
    running = 1;
    no_packet = 0;
    /* One call to the production main-loop body per simulated millisecond.
     * Model late ESP startup. No ARM, RESET or motor requests. */
    for (step = 0; step < 367250; ++step, ++ms) {
        progress();
        if (CASE("invalid_text")) {
            if (step % 10 == 0 && step / 10 < injections) feed("?\n");
        } else if (step < injections) {
            HAL_UART_ErrorCallback(CASE("other_port") ? &huart2 : &huart1);
        }
        if (step == 14000) feed("\x18\n");
        if (step == 14100) feed("\x18\nDISARM,seq=11\n");
        if (step == 14200) feed("PING,seq=12\n");
        if (step && step % 100U == 0)
            complete((step/100U-1U) % 2U, 200, 150800, 200);
        #include "step.inc"
        assert(s_state == ROBOT_FAULT && !s_has_accepted_cmd && !s_tx_fault);
        assert(motor_timer == NULL && !stops && link_usb_errors == 0);
        if (step >= 500) assert(s_k1_voltage.state == K1_BOTH_LOW);
        if (usb[0]) {
            fputs(usb, stdout);
            usb[0] = 0;
        }
        if (uart[0]) {
            fputs(uart, stderr);
            uart[0] = 0;
        }
    }
    assert(!huart2.busy && !link_usb_count && !s_k1_stats.invalid_blocks);
    return 0;
}
