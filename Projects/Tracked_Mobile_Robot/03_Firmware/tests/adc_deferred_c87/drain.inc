/* C-87 native mock only. The production main loop never includes this file.
 * Run the saved USB scheduler first. The dummy packet occupies the line for
 * its full duration but has no code that can arm or start a trial. */
enum { PART_BYTES = 179, PARTS = 120 };
static unsigned sent, received, first_tx, last_tx, max_delay, max_gap, last_adc;
static unsigned n_adc, n_k1, n_gyro, n_enc, errors_at, result_done;
static uint32_t observed_peer;
static int edge_seen;
static char event[352], packet[PART_BYTES];
static int closed;

static void observe_tx(void)
{
    progress(); /* existing HAL model verifies the in-flight buffer */
    if (!usb[0]) return;
    if (!strncmp(usb, "AIR48,", 6)) {
        assert(!result_done && !sent && !compare[1] && !compare[2]);
        assert(strlen(usb) < sizeof event);
        strcpy(event, usb);
        result_done = ms;
    } else if (!strncmp(usb, "CURRENT_ADC,", 12)) {
        ++n_adc;
    } else if (!strncmp(usb, "K1,", 3)) {
        ++n_k1;
    } else if (!strncmp(usb, "ENC,", 4)) {
        ++n_enc;
    } else if (!strncmp(usb, "IMU_GYRO,", 9)) {
        ++n_gyro;
    } else if (!strncmp(usb, "DRAW1,", 6)) {
        assert(strlen(usb) == PART_BYTES && received < sent);
        ++received;
    }
    usb[0] = 0;
}

static int eligible(void)
{
    return result_done && !air48.log_pending && !dry44.active &&
        observed_peer && observed_peer == dry44.id.esp &&
        !air48.idle_fault && air48.reason && !strcmp(air48.reason, "done") &&
        estop && !compare[1] && !compare[2] && !s_left_cps && !s_right_cps &&
        s_k1_voltage.state == K1_BOTH_LOW && !s_k1_stats.stopped &&
        ms - s_k1_voltage.board_ms < 100U && link_usb_errors == errors_at;
}

static void poll_usb(const char *mode, unsigned elapsed)
{
    step = ms;
    observe_tx();
    /* A second stream uses the real gyro queue at 10 Hz. */
    if (ms % 100 == 2) {
        unsigned idx = (link_usb_head + link_usb_count) % LINK_USB_DEPTH;
        char *p = (char *)link_usb_gyro[idx].data;
        int n = snprintf(p, sizeof link_usb_gyro[idx].data,
            "IMU_GYRO,rx_ms=%u,seq=%u,x_mrad_s=0,y_mrad_s=0,z_mrad_s=0\r\n",
            ms, (ms/100)%256);
        assert(n > 0 && n < (int)sizeof link_usb_gyro[idx].data && link_usb_count < LINK_USB_DEPTH);
        link_usb_gyro[idx].length = (uint16_t)n;
        ++link_usb_count;
    }
    if (!strncmp(mode, "outage", 6) && elapsed >= 3000 && elapsed < 3700) {
        /* HAL busy for all traffic. The four-entry ADC queue still runs. */
        int prior = huart2.busy;
        huart2.busy = 1;
        link_diagnostics_process();
        huart2.busy = prior;
        return;
    }
    int idle = !huart2.busy;
    link_diagnostics_process();
    if (idle && huart2.busy && !memcmp(saved, "CURRENT_ADC,", 12)) {
        unsigned acquired;
        char copy[256];
        memcpy(copy, saved, tx_size);
        copy[tx_size] = 0;
        assert(sscanf(copy, "CURRENT_ADC,seq=%*u,ms=%u,", &acquired) == 1);
        unsigned age = ms - acquired;
        if (age > max_delay) max_delay = age;
        if (last_adc && ms-last_adc > max_gap) max_gap = ms-last_adc;
        last_adc = ms;
    }
    if (sent && !eligible()) closed = 1;
    if (!eligible() || closed || sent == PARTS || huart2.busy ||
            !strcmp(mode, "off") || !strcmp(mode, "outage_off")) return;
    if (sent && ms-last_tx < 100U) return;
    if (!strcmp(mode, "lag") && elapsed >= 3000 && elapsed < 3900) return;
    /* Simulate a line becoming available immediately before a DMA boundary.
     * 'unguarded' is the counterexample. The candidate defers late packets. */
    if (!edge_seen && (!strcmp(mode, "unguarded") || !strcmp(mode, "edge"))) {
        if (ms%100 != 99) return;
        edge_seen = 1;
    }
    if (strcmp(mode, "unguarded") &&
        ms - s_k1_voltage.board_ms >= 100U - (1U + PART_BYTES/11U)) return;
    if (!strcmp(mode, "refuse") && sent == 20) {
        /* Model one rejected auxiliary submission. No retry, no catch-up. */
        closed = 1;
        ++link_usb_errors;
        return;
    }
    assert(!air48.log_pending && !dry44.active && ms > result_done);
    assert(!sent || ms - last_tx >= 100U);
    memset(packet, '0', sizeof packet);
    memcpy(packet, "DRAW1,", 6);
    packet[sizeof packet-2] = '\r';
    packet[sizeof packet-1] = '\n';
    assert(HAL_UART_Transmit_IT(&huart2, (uint8_t *)packet, sizeof packet) == HAL_OK);
    if (!sent) first_tx = ms;
    last_tx = ms;
    ++sent;
}

/* Advance the USB peripheral to the next command, without changing the
 * control input times supplied by the original C-48 fixture. */
static unsigned cursor;
static void advance_usb(void)
{
    unsigned target = ms;
    if (dry44.active && !observed_peer) observed_peer = dry44.id.esp;
    for (ms=cursor; ms<target; ++ms) poll_usb("normal", 0);
    cursor = target;
    ms = target;
    assert(!sent);
}

static void finish(const char *mode)
{
    assert(!dry44.active && !compare[1] && !compare[2] && !sent);
    unsigned start = cursor;
    unsigned duration = !strcmp(mode, "cut") ? 3400 : 15500;
    unsigned old_off = air48.off, old_end = air48.end_ms;
    const char *old_reason = air48.reason;
    errors_at = link_usb_errors;
    for (unsigned i=0; i<duration; ++i) {
        ms = start+i;
        /* S0 and rail decay are synthetic. Never delay them for data. */
        if (i == 200) estop = 1;
        if (i == 3400 && !strcmp(mode, "release")) estop = 0;
        if (i == 3400 && !strcmp(mode, "reboot")) ++observed_peer;
        if (ms%100 == 0 && !stops) {
            unsigned code = i < 700 || !strcmp(mode, "high") ? 215000 : 200;
            if (i >= 3400 && !strcmp(mode, "rise")) code = 215000;
            complete(s_adc_dma_completed_blocks % 2, code, 150800, code);
        }
        if (ms%5 == 0) {
            air48_encoder_time(ms, ms-ms%100, ms-ms%100);
            uart_mvp_set_encoder_sample(0, 0, s_encoder_sample.left_count,
                                        s_encoder_sample.right_count, ms, true);
        }
        air48_preempt();
        k1_service_poll();
        uart_mvp_process();
        uart[0] = 0;
        poll_usb(mode, i);
        assert(!compare[1] && !compare[2] && !dry44.active);
        assert(air48.off == old_off && air48.end_ms == old_end && air48.reason == old_reason);
        if (i == 1200) {
            n_adc = n_k1 = n_enc = n_gyro = 0;
            max_delay = max_gap = 0;
        }
    }
    assert(result_done && event[0]);
    fputs(event, stdout);
    printf("STATS %u %u %u %u %u %u %u %u %u %u %u %u %u\n", sent, received,
           result_done, first_tx, last_tx, n_adc, n_k1, n_enc, n_gyro,
           max_delay, max_gap, link_usb_errors, closed);
    puts("END log");
    fflush(stdout);
}
