/* C-88. One stationary capture per boot. Included only by the inhibited
 * sensor build. No drive commands, trial state writes or peripheral setup. */
enum {
  C88_PRE = 251U, C88_MID = C88_PRE + 13U, C88_POST = C88_PRE + 62U,
  C88_BLOCKS = 22U, C88_TOTAL = 3U * ADC_BENCH_HALF_SAMPLES,
  C88_PARTS = 3U * ADCR_PARTS, C88_BYTES = 179U,
  C88_PERIOD_MS = 100U, C88_RESERVE_MS = 20U
};
_Static_assert(ADCR_TARGET + ADCR_PARTS <= C88_PRE && C88_TOTAL == 4200U &&
               C88_PARTS == 120U && C88_PARTS * ADCR_WORDS == C88_TOTAL,
               "C-88 depends on the C-78 layout and a separate time window");

static struct {
  uint16_t words[C88_TOTAL];
  uint32_t anchor_ms[3], count, crc, hashed, part, last_tx;
  uint32_t copy_us, crc_us, format_us;
  capture88_context_t context;
  enum { C88_WAIT, C88_COPY, C88_HASH, C88_SEND, C88_SUBMITTED, C88_ABORT } state;
} s_c88;

/* Read the existing 1 ms HAL timebase. No changes to SysTick or IRQ masking.
 * Only short elapsed times are used, including across the uint32_t wrap. */
static uint32_t capture88_us(void)
{
  uint32_t tick = HAL_GetTick();
  const uint32_t reload = SysTick->LOAD;
  uint32_t value = SysTick->VAL;
  if (tick != HAL_GetTick()) {
    tick = HAL_GetTick();
    value = SysTick->VAL;
  }
  return tick * 1000U + (reload - value) * 1000U / (reload + 1U);
}

static void capture88_peak(uint32_t start, uint32_t *peak)
{
  uint32_t dt = capture88_us() - start;
  if (dt > *peak) *peak = dt;
}

/* Called between the two DMA ownership checks. The bytes are provisional
 * until the service has published this same block and the guard accepts it. */
static void capture88_copy(k1_completion_t done)
{
  if (s_c88.state != C88_COPY) return;
  uint32_t mid = done.seq - C88_MID;
  if (done.seq != C88_PRE && done.seq != C88_POST && mid >= C88_BLOCKS) return;
  uint32_t start = capture88_us();
  const volatile uint16_t *raw = s_adc_dma_raw + done.half * ADC_BENCH_HALF_SAMPLES;
  if (mid >= C88_BLOCKS) {
    unsigned slot = done.seq == C88_PRE ? 0U : 2U;
    if (s_c88.count != slot * ADC_BENCH_HALF_SAMPLES) {
      s_c88.state = C88_ABORT;
      return;
    }
    s_c88.anchor_ms[slot] = done.ms;
    for (unsigned i = 0; i < ADC_BENCH_HALF_SAMPLES; ++i)
      s_c88.words[s_c88.count++] = raw[i];
  } else {
    if (mid == 0U) s_c88.anchor_ms[1] = done.ms;
    if (s_c88.count < ADC_BENCH_HALF_SAMPLES) {
      s_c88.state = C88_ABORT;
      return;
    }
    /* C-86: 100 adjacent pairs spread over 22 DMA halves. */
    while (s_c88.count < 2U * ADC_BENCH_HALF_SAMPLES) {
      unsigned pair = (s_c88.count - ADC_BENCH_HALF_SAMPLES) / (2U * ADC_BENCH_CHANNELS);
      unsigned scan = 2U * (pair * 4421U / 200U);
      if (scan / ADC_BENCH_SCANS_PER_HALF != mid) break;
      unsigned offset = (scan % ADC_BENCH_SCANS_PER_HALF) * ADC_BENCH_CHANNELS;
      for (unsigned j = 0; j < 2U * ADC_BENCH_CHANNELS; ++j)
        s_c88.words[s_c88.count++] = raw[offset + j];
    }
  }
  capture88_peak(start, &s_c88.copy_us);
}

static void capture88_watch(uint32_t errors, bool imu_ok)
{
  if (s_c88.state == C88_SUBMITTED || s_c88.state == C88_ABORT ||
      s_k1_last_seq < C88_PRE - 1U) return;
  capture88_context_t ctx;
  if (errors || !imu_ok || s_adcq_dropped || s_k1_stats.stopped ||
      s_k1_voltage.state != K1_BOTH_LOW || s_adcr.state != ADCR_END ||
      s_adcr.part != ADCR_PARTS || !uart_mvp_capture88_context(&ctx)) {
    s_c88.state = C88_ABORT;
    return;
  }
  if (s_c88.state == C88_WAIT) {
    s_c88.context = ctx;
    s_c88.state = C88_COPY;
  }
  const capture88_context_t *id = &s_c88.context;
  if (ctx.stm != id->stm || ctx.esp != id->esp || ctx.errors != id->errors ||
      ctx.left != id->left || ctx.right != id->right) {
    s_c88.state = C88_ABORT;
  } else if (s_c88.state == C88_COPY && s_k1_last_seq == C88_POST) {
    s_c88.crc = UINT32_MAX;
    s_c88.state = s_c88.count == C88_TOTAL ? C88_HASH : C88_ABORT;
  }
}

/* One 70-byte slice at most per idle poll. CRC32 uses little-endian samples. */
static void capture88_hash(void)
{
  uint32_t start = capture88_us();
  uint32_t crc = s_c88.crc;
  for (unsigned i = 0; i < ADCR_WORDS; ++i) {
    uint16_t v = s_c88.words[s_c88.hashed++];
    if (v > 4095U) {
      s_c88.state = C88_ABORT;
      return;
    }
    crc ^= v;
    for (unsigned bit = 0; bit < 16U; ++bit)
      crc = (crc >> 1) ^ ((crc & 1U) ? 0xedb88320U : 0U);
  }
  s_c88.crc = crc;
  if (s_c88.hashed == C88_TOTAL) {
    s_c88.crc = ~crc;
    s_c88.state = C88_SEND;
  }
  capture88_peak(start, &s_c88.crc_us);
}

/* S is reserved for stationary SENSOR data. The E41 round identifies the
 * capture, not a drive session. No result here can prove a stop. */
static int capture88_format(char *line, size_t size)
{
  if (size <= C88_BYTES || s_c88.part > C88_PARTS) return -1;
  const capture88_context_t *id = &s_c88.context;
  int n;
  if (s_c88.part == C88_PARTS) {
    n = snprintf(line, size, "DSTAT1,%08lx,%08lx,%08lx,%08lx,%08lx,%08lx,%08lx",
        (unsigned long)id->stm, (unsigned long)id->esp, (unsigned long)id->round,
        (unsigned long)s_c88.crc, (unsigned long)s_c88.copy_us,
        (unsigned long)s_c88.crc_us, (unsigned long)s_c88.format_us);
    if (n != 69) return -1;
  } else {
    const uint32_t seq[] = {C88_PRE, C88_MID, C88_POST};
    unsigned slot = s_c88.part / ADCR_PARTS;
    n = snprintf(line, size, "DRAW1,%08lx,%08lx,%08lx,S,%u,%08lx,%08lx,%02x,%08lx,",
        (unsigned long)id->stm, (unsigned long)id->esp, (unsigned long)id->round, slot,
        (unsigned long)seq[slot], (unsigned long)s_c88.anchor_ms[slot],
        (unsigned)(s_c88.part % ADCR_PARTS), (unsigned long)s_c88.crc);
    if (n != 67) return -1;
    for (unsigned i = 0; i < ADCR_WORDS; ++i) {
      unsigned word = s_c88.words[s_c88.part * ADCR_WORDS + i];
      if (word > 4095U) return -1;
      for (int shift = 8; shift >= 0; shift -= 4)
        line[n++] = "0123456789abcdef"[(word >> shift) & 15U];
    }
  }
  unsigned crc = adcq_crc(line, (size_t)n);
  int tail = snprintf(line + n, size - (size_t)n, "*%04X\r\n", crc);
  return tail == 7 ? n + tail : -1;
}

static bool capture88_room(uint32_t now)
{
  return s_adc_dma_completed_blocks == s_k1_last_seq &&
         now - s_k1_last_ms < C88_PERIOD_MS - C88_RESERVE_MS &&
         (!s_c88.part || now - s_c88.last_tx >= C88_PERIOD_MS);
}

/* Last USB consumer. Reuse the scheduler's static line until HAL completes. */
static void capture88_idle(char *line, size_t size, uint32_t *errors)
{
  if (s_c88.state == C88_HASH) {
    capture88_hash();
    return;
  }
  if (s_c88.state != C88_SEND || !capture88_room(HAL_GetTick())) return;
  uint32_t start = capture88_us();
  int n = capture88_format(line, size);
  capture88_peak(start, &s_c88.format_us);
  uint32_t now = HAL_GetTick();
  if (!capture88_room(now)) return;
  if (n < 0 || (size_t)n >= size ||
      HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
    s_c88.state = C88_ABORT;
    ++*errors;
    return;
  }
  s_c88.last_tx = now;
  if (++s_c88.part > C88_PARTS) s_c88.state = C88_SUBMITTED;
}
