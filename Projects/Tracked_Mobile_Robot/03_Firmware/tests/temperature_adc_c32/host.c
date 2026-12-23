/* PC only. Run the same scheduler as the C-24 and C-29 fixtures. */
#define main run_sensor_link
#include "sensor_link_host_fixture.c"
#undef main

/* Reconstruct a possible set of 200 scans given their sum, before the main
 * loop has seen the DMA completion. The other half retains its prior data. */
static void block(unsigned pc2, unsigned pc3, unsigned ref)
{
    unsigned half = s_k1_stats.processed & 1U;
    ms += 100;
    complete(half, 200, ref, 300);
    for (unsigned i = 0; i < 200; ++i) {
        unsigned at = half * 1400 + 7 * i;
        samples[at + 5] = pc2 / 200 + (i < pc2 % 200);
        samples[at + 6] = pc3 / 200 + (i < pc3 % 200);
    }
    k1_service_poll();
    assert(!stops && s_k1_voltage.board_ms == ms);
}

static void drain(void)
{
    for (step = 0; step < 60; ++step) {
        progress();
        link_diagnostics_process();
    }
    assert(!huart2.busy && !link_usb_errors && !motor_timer);
    fputs(usb, stdout);
    usb[0] = 0;
}

int main(int argc, char **argv)
{
    if (argc == 2) {
        int result = run_sensor_link(argc, argv);
        assert(!strstr(uart, "TEMP_AVG") && !strstr(uart, "CURRENT_ADC"));
        fputs(usb, stdout);
        return result;
    }
    scenario = "temperature";
    k1_service_start();
    running = 1;
    unsigned pc2, pc3, ref;
    while (scanf("%u %u %u", &pc2, &pc3, &ref) == 3) {
        block(pc2, pc3, ref);
        drain();
    }
    assert(feof(stdin));
    if (s_k1_stats.processed) return 0;

    /* Lose the tenth block while USB is busy. The eleventh must not carry it. */
    char line[224];
    for (unsigned i = 0; i < 11; ++i) {
        block(200, 400, 150800);
        if (i == 9) continue;
        assert(current_adc_take(line, sizeof line, &link_usb_errors) > 0);
        assert(!strstr(line, "TEMP_AVG"));
    }
    assert(link_usb_errors == 1 && strstr(line, "seq=11,"));
    for (unsigned i = 0; i < 9; ++i) block(200, 400, 150800);
    int n = current_adc_take(line, sizeof line, &link_usb_errors);
    assert(n > 0 && (size_t)n == strlen(line));
    assert(strstr(line, "\r\nTEMP_AVG,seq=20,ms=2000,pc2_x100=100,pc3_x100=200,valid=1\r\n"));
    assert(!current_adc_take(line, sizeof line, &link_usb_errors));

    /* Both snprintf sizes must cause the caller to reject a truncated line. */
    unsigned sizes[] = {8, 120};
    for (unsigned i = 0; i < 2; ++i) {
        for (unsigned j = 0; j < 10; ++j) block(200, 400, 150800);
        memset(line, '!', sizeof line);
        n = current_adc_take(line, sizes[i], &link_usb_errors);
        assert(n >= (int)sizes[i] && line[sizes[i]] == '!');
    }
    /* A capture fault supersedes a pending average, even on the last block. */
    for (unsigned i = 0; i < 10; ++i) block(200, 400, 150800);
    ms += 300;
    k1_service_poll();
    assert(current_adc_take(line, sizeof line, &link_usb_errors) > 0);
    assert(strstr(line, "valid=0,reason=block_timeout") && !strstr(line, "TEMP_AVG"));
    assert(!current_adc_take(line, sizeof line, &link_usb_errors));
    return 0;
}
