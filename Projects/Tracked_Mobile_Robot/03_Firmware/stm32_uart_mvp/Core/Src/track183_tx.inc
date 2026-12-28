/* Main loop only. One latest ADC block and a separate terminal report.
 * No writes to the control FIFO, command clocks, USB queue or error latch. */
typedef struct {
    char data[192];
    uint16_t len;
} track183_slot_t;
static track183_slot_t track_adc, track_end;
static uint32_t track_skipped;

static void track183_seal(track183_slot_t *slot, int n)
{
    slot->len = 0;
    if (n <= 0 || (size_t)n + 7U > sizeof slot->data ||
        snprintf(slot->data + n, 7U, ",%04X\n", trk_crc(slot->data, (unsigned)n)) != 6) {
        ++track_skipped;
        return;
    }
    slot->len = (uint16_t)(n + 6);
}

void uart_mvp_queue_track_adc(uint32_t seq, uint32_t ms, uint32_t left, uint32_t right,
                              uint32_t ref, unsigned cal, uint32_t temp_l, uint32_t temp_r,
                              uint32_t lag, bool channels_ok)
{
    if (track_adc.len) ++track_skipped;
    int n = snprintf(track_adc.data, sizeof track_adc.data,
        "D183,%lu,%lu,%lu,%lu,%lu,%lu,%u,%lu,%lu,%lu,%u,%lu,%lu,%lu",
        (unsigned long)pair41.msg.stm, (unsigned long)seq, (unsigned long)ms,
        (unsigned long)left, (unsigned long)right, (unsigned long)ref, cal,
        (unsigned long)temp_l, (unsigned long)temp_r, (unsigned long)lag,
        channels_ok ? 1U : 0U, (unsigned long)link_counts[LINK_IRQ],
        (unsigned long)link_waits, (unsigned long)track_skipped);
    track183_seal(&track_adc, n);
}

static void track183_queue_end(int (*format)(char *, unsigned))
{
    if (track_end.len) ++track_skipped;
    char *buf = track_end.data;
    int prefix = snprintf(buf, sizeof track_end.data, "R183,%lu,", (unsigned long)pair41.msg.stm);
    if (prefix <= 0 || prefix > 16) {
        track183_seal(&track_end, 0);
        return;
    }
    unsigned room = sizeof track_end.data - (unsigned)prefix;
    int n = format(buf + prefix, room);
    /* Replace the USB CRLF with the checksum and a single LF. */
    track183_seal(&track_end, n > 2 && (unsigned)n < room ? prefix + n - 2 : 0);
}

static uint16_t track183_take_monitor(void)
{
    track183_slot_t *slot = track_end.len ? &track_end : &track_adc;
    uint16_t n = slot->len;
    if (n) {
        memcpy(s_tx_frame, slot->data, n);
        slot->len = 0;
    }
    return n;
}
