/* PC only. Exercise the production scheduler using C-24's mock peripherals. */
#define main run_sensor_link
#include "sensor_link_host_fixture.c"
#undef main

int main(int argc, char **argv)
{
    if (argc == 2) {
        int result = run_sensor_link(argc, argv);
        assert(!strstr(uart, "CURRENT_ADC"));
        fputs(usb, stdout);
        return result;
    }
    scenario = "current";
    ms = 0;
    k1_service_start();
    running = 1;
    unsigned left, right, ref;
    while (scanf("%u %u %u", &left, &right, &ref) == 3) {
        ms += 100;
        unsigned half = s_k1_stats.processed & 1U;
        complete(half, 200, ref, 300);
        /* Reconstruct only the two historical means. Interrupt and readout
         * run sequentially in this mock, before k1_service_poll reads DMA. */
        for (unsigned i = 0; i < 200; ++i) {
            unsigned at = half * 1400 + 7 * i;
            samples[at + 3] = left / 100 + (i < 2 * (left % 100));
            samples[at + 4] = right / 100 + (i < 2 * (right % 100));
        }
        k1_service_poll();
        assert(!stops && s_k1_voltage.board_ms == ms);
        /* Exercise the actual asynchronous USB buffer until it drains. */
        for (step = 0; step < 60; ++step) {
            progress();
            link_diagnostics_process();
        }
        assert(!huart2.busy && !link_usb_errors && !motor_timer);
        fputs(usb, stdout);
        usb[0] = 0;
    }
    assert(feof(stdin));
    /* Simulate two blocks while USB is occupied, then a capture fault. */
    for (int i = 0; i < 2; ++i) {
        ms += 100;
        complete(s_k1_stats.processed & 1U, 200, 150800, 300);
        k1_service_poll();
    }
    char line[224];
    assert(current_adc_take(line, sizeof line, &link_usb_errors) > 0);
    assert(link_usb_errors == 1 && strstr(line, "pc0_x100=111100,pc1_x100=222200"));
    assert(!current_adc_take(line, sizeof line, &link_usb_errors));
    ms += 300;
    k1_service_poll();
    assert(current_adc_take(line, sizeof line, &link_usb_errors) > 0);
    assert(strstr(line, "valid=0,reason=block_timeout") && !strstr(line, "pc0"));
    assert(!current_adc_take(line, sizeof line, &link_usb_errors));
    return 0;
}
