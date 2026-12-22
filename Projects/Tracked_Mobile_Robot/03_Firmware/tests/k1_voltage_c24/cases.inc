/* Reconstruct one possible set of 200 scans for each recorded mean x 100.
 * The other half is deliberately different. No individual scans were logged. */
static void complete(unsigned half, unsigned up, unsigned ref, unsigned down)
{
    const unsigned means[7] = {up, ref, down, 111100, 222200, 333300, 409500};
    assert(half <= 1 && starts == 1 && !stops);
    for (unsigned scan = 0; scan < 200; ++scan) {
        for (unsigned rank = 0; rank < 7; ++rank) {
            samples[half * 1400 + scan * 7 + rank] =
                means[rank] / 100 + (scan < 2 * (means[rank] % 100));
        }
    }
    stream.NDTR = half ? 2800 : 1400;
    if (half) HAL_ADC_ConvCpltCallback(&hadc1);
    else HAL_ADC_ConvHalfCpltCallback(&hadc1);
}

static void replay_capture(void)
{
    static const char *const names[] = {
        [K1_PENDING]="PENDING", [K1_BOTH_LOW]="BOTH_LOW", [K1_J7_ONLY]="J7_ONLY",
        [K1_BOTH_HIGH]="BOTH_HIGH", [K1_UNRESOLVED]="UNRESOLVED", [K1_REVIEW]="REVIEW",
        [K1_OUT_OF_RANGE]="OUT_OF_RANGE", [K1_INVALID]="INVALID", [K1_STALE]="STALE"
    };
    unsigned seq, time, up, ref, down;
    while (scanf("%u %u %u %u %u", &seq, &time, &up, &ref, &down) == 5) {
        ms = time;
        complete((seq - 1U) % 2U, up, ref, down);
        ms += seq % 5U;
        k1_service_poll();
        k1_service_poll();
        assert(!stops && s_k1_stats.processed == seq);
        assert(s_k1_stats.last_poll_ms == ms && s_k1_voltage.board_ms == time);
        printf("%u,%u,%u,%u,%u,%s,%s\n", s_k1_voltage.seq, s_k1_voltage.board_ms,
               s_k1_voltage.vdda_uv, s_k1_voltage.j7_uv, s_k1_voltage.j8_uv,
               names[s_k1_voltage.state], s_k1_voltage.reason);
    }
    assert(feof(stdin) && s_k1_stats.max_lag_ms == 4 && !s_k1_stats.invalid_blocks);
}

static void adc_progress(void)
{
    if (stops) return;
    if (step == 1) {
        ADC_HandleTypeDef unrelated = {0};
        HAL_ADC_ConvHalfCpltCallback(&unrelated);
        stream.CR = 0;
        HAL_ADC_ConvCpltCallback(&hadc1);
        assert(s_adc_dma_completed_blocks == 0);
        stream.CR = DMA_SxCR_EN;
        if (CASE("seq_wrap")) {
            s_adc_dma_completed_blocks = s_k1_last_seq = UINT32_MAX - 1U;
        }
    }
    if (CASE("late_first")) {
        if (step == 100) {
            ms += 200U;
            complete(0, 215000, 150800, 200);
        }
        return;
    }
    if (step == 105 && CASE("stream_off")) stream.CR = 0;
    if (CASE("no_block") || (CASE("timer_lost") && step > 200)) return;
    if (!step || step % 100U) return;
    unsigned half = (step / 100U - 1U) % 2U;
    if (CASE("wrong_half")) half ^= 1U;
    if (CASE("lag")) ms -= 3U;
    complete(half, 215000, CASE("zero_ref") && step == 100 ? 0 : 150800,
             CASE("both_high") ? 215000 : 200);
    if (CASE("lag")) ms += 3U;
    if (CASE("missed")) complete(1U, 215000, 150800, 200);
    if (CASE("wrong_position")) stream.NDTR = 2800U;
}

static void check_adc(void)
{
    const char *failure = CASE("adc_start") ? "adc_dma_start" :
        CASE("timer_start") ? "tim2_start" :
        CASE("no_block") || CASE("timer_lost") || CASE("late_first") ? "block_timeout" :
        CASE("adc_error") || CASE("stream_off") || CASE("overrun") ? "adc_or_dma_error" :
        CASE("missed") || CASE("wrong_half") ? "missed_block" :
        CASE("irq_during_read") || CASE("wrong_position") || CASE("overwrite") ?
        "block_changed" : NULL;
    assert(starts == 1 && !strstr(usb, "ADC_BLOCK") && !strstr(usb, "K1_STATE"));
    assert(!strstr(uart, "K1_STATE") && strstr(uart, "batt_mv=0,"));
    assert(strstr(uart, "ERR,seq=18,type=ARM,") && strstr(uart, "ERR,seq=19,type=CMD,"));
    if (CASE("both_high")) {
        assert(strstr(uart, "ERR,seq=18,type=ARM,code=SENSOR_LINK_ONLY"));
        assert(strstr(uart, "ERR,seq=19,type=CMD,code=SENSOR_LINK_ONLY"));
        assert(strstr(uart, "ERR,seq=20,type=ARM,code=ESTOP_LATCHED"));
    }
    if (failure) {
        assert(stops == 1 && s_k1_stats.stopped);
        assert(!strcmp(s_k1_voltage.reason, failure));
        assert(s_k1_voltage.j7_uv == UINT32_MAX && s_k1_voltage.j8_uv == UINT32_MAX);
        bool timeout = CASE("no_block") || CASE("timer_lost") || CASE("late_first");
        assert(s_k1_voltage.state == (timeout ? K1_STALE : K1_INVALID));
        unsigned count = CASE("timer_lost") ? 2U : CASE("adc_error") || CASE("stream_off");
        assert(s_k1_stats.processed == count);
        if (timeout) assert(s_k1_voltage.board_ms == s_k1_last_ms + 300U);
    } else {
        assert(!stops && !s_k1_stats.stopped && s_k1_stats.processed == 12);
        assert(s_k1_voltage.state == (CASE("both_high") ? K1_BOTH_HIGH : K1_J7_ONLY));
        assert(s_k1_voltage.seq == (CASE("seq_wrap") ? 10U : 12U));
        assert(s_k1_stats.max_lag_ms == (CASE("lag") ? 3U : 0U));
        assert(s_k1_stats.invalid_blocks == (CASE("zero_ref") || CASE("delayed")));
    }
}
