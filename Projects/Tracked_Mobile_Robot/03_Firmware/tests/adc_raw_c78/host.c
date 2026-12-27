/* PC-only. One boot per scenario, using the real user sections and mock HAL. */
#define TMR_ADC_QUALITY_ENABLED 1
#ifndef TMR_ADC_RAW_ENABLED
#define TMR_ADC_RAW_ENABLED 1
#endif
#define HAL_DMA_GetError(dma_handle) 0U
#define main sensor_link_main
#include "sensor_link_host_fixture.c"
#undef main

static void cycle(unsigned ticks)
{
    for (unsigned n = 0; n < ticks; ++n, ++step) {
        progress();
        link_diagnostics_process();
    }
    assert(!motor_timer && !strstr(uart, "ADCR1"));
    fputs(usb, stdout);
    usb[0] = 0;
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    if (CASE("overwrite")) scenario = "pre_overwrite";
    ms = 358;
    k1_service_start();
    running = 1;
    for (unsigned seq = 1; seq <= 300; ++seq) {
        unsigned half = (seq - 1U) % 2U;
        ms += 100;
        complete(half, 200, 150200, 200);
        if (seq == 201) {
            assert(half == 0);
            for (unsigned i = 0; i < 200; ++i) {
                for (unsigned ch = 0; ch < 7; ++ch) {
                    unsigned v;
                    assert(scanf("%u", &v) == 1 && v <= 4095);
                    samples[7*i + ch] = (uint16_t)v;
                }
            }
            if (CASE("zero_ref"))
                for (unsigned i = 0; i < 200; ++i) samples[7*i+1] = 0;
            if (CASE("pre_overwrite")) { scenario = "overwrite"; counter_reads = 0; }
            if (CASE("adcq_usb_fail")) mock_usb_fail = 1;
        }
        if (seq == 204 && CASE("adcr_usb_fail")) mock_usb_fail = 1;
        if (seq == 207 && CASE("dma_off")) stream.CR = 0;
        k1_service_poll();
        if (s_k1_stats.stopped) {
            assert(stops == 1 && (CASE("overwrite") || CASE("dma_off")));
            cycle(100);
            return 0;
        }
        assert(s_k1_stats.processed == seq);
        /* Overwrite the source immediately. Every later frame must use the snapshot. */
        memset(samples, 0x5A, 2800 * sizeof *samples);
        if (seq == 201 && CASE("backlog")) {
            huart2.busy = 1;
            link_diagnostics_process();
            huart2.busy = 0;
            continue;
        }
#if TMR_ADC_RAW_ENABLED
        if (seq == 201 && CASE("late")) {
            for (unsigned i = 0; i < 90 && s_adcr.state != ADCR_DUE; ++i) cycle(1);
            assert(s_adcr.state == ADCR_DUE);
            continue;
        }
        if (seq == 201 && CASE("normal")) {
            char line[185];
            assert(adcr_format(line, sizeof line - 1) < 0);
            assert(adcr_format(line, sizeof line) == 184);
        }
#endif
        cycle(100);
        assert(!huart2.busy);
    }
    assert(!mock_usb_fail);
    assert(link_usb_errors == (unsigned)(CASE("adcr_usb_fail") || CASE("adcq_usb_fail")));
#if TMR_ADC_RAW_ENABLED
    assert(s_adcr.state == ADCR_END);
    if (CASE("normal")) {
        assert(s_adcr.part == 40);
        fprintf(stderr, "Snapshot state on PC: %zu bytes\n", sizeof s_adcr);
    }
#endif
    return 0;
}
