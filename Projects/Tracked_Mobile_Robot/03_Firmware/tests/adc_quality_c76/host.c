/* PC-only mock. The guide is applied to a private Core. */
#ifndef TMR_ADC_QUALITY_ENABLED
#define TMR_ADC_QUALITY_ENABLED 1
#endif
#define HAL_DMA_GetError(dma_handle) (CASE("stream_off") ? 1U : 0U)
#define main existing_sensor_run
#include "sensor_link_host_fixture.c"
#undef main

static void drain(void)
{
    for (unsigned n = 0; n < 95; ++n, ++step) {
        progress();
        link_diagnostics_process();
    }
    assert(!huart2.busy && !motor_timer);
    fputs(usb, stdout);
    usb[0] = 0;
}

static void inject(unsigned number)
{
    unsigned half = (number - 1U) & 1U;
    ms += 100;
    complete(half, 200, 150200, 200);
    const uint16_t value[7] = {2, 1502, 2, 2048, 2048, 2050, 2050};
    for (unsigned i = 0; i < 200; ++i) {
        for (unsigned rank = 0; rank < 7; ++rank)
            samples[half * 1400 + 7 * i + rank] = value[rank];
        if (number == 1 && i < 3)
            samples[7 * i + 3] = (uint16_t[]){0, 4095, 2049}[i];
        if (number == 3) {
            samples[7 * i + 6] = 0;
            samples[7 * i + 5] = 4095;
        }
    }
    k1_service_poll();
    assert(s_k1_stats.processed == number && !s_k1_stats.stopped);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    if (!CASE("rails") && !CASE("backlog") && !CASE("pending_fault") &&
        !CASE("scan_fault") && !CASE("adcq_usb_fail")) {
        int result = existing_sensor_run(argc, argv);
        assert(!strstr(uart, "ADCQ1") && !strstr(uart, "ADCF1"));
        drain();
        return result;
    }
    ms = 358;
    k1_service_start();
    running = 1;
    for (unsigned i = 1; i <= 10; ++i) {
        inject(i);
        if (CASE("adcq_usb_fail") && i == 2) mock_usb_fail = 1;
#if TMR_ADC_QUALITY_ENABLED
        assert(s_adcq_pending);
        char scratch[130];
        assert(adcq_format(scratch, 129) == -1);
        assert(adcq_format(scratch, 130) == 129);
        assert(adcq_crc("123456789", 9) == 0x29B1U);
#endif
        if (CASE("pending_fault")) {
            ms += 300;
            k1_service_poll();
            assert(s_k1_stats.stopped && stops == 1);
            drain();
            break;
        }
        if (CASE("scan_fault")) {
            drain();
            scenario = "irq_during_read";
            counter_reads = 0;
            ms += 100;
            complete(1, 200, 150200, 200);
            k1_service_poll();
            assert(s_k1_stats.processed == 1 && s_k1_stats.stopped && stops == 1);
            drain();
            break;
        }
        if (CASE("backlog") && (i == 2 || i == 3)) {
            huart2.busy = 1;
            link_diagnostics_process();
            huart2.busy = 0;
        } else {
            drain();
        }
    }
    /* The legacy sender reports a waiting CURRENT_ADC lost on stop. */
    assert(link_usb_errors == (unsigned)(CASE("pending_fault") || CASE("adcq_usb_fail")));
    assert(!mock_usb_fail && !motor_timer);
    return 0;
}
