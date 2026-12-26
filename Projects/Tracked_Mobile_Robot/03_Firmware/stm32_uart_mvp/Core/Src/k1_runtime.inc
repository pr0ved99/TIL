/* Included by main.c only for the drive-inhibited K1 sensor link.
 * The ADC bench and this service use the same rank order and circular buffer.
 * Only the two DMA callbacks write the completion record. */
static volatile uint32_t s_k1_irq_ms, s_k1_irq_half;

typedef struct {
  uint32_t seq, ms, half;
} k1_completion_t;

static k1_voltage_monitor_t s_k1_monitor;
static uint16_t s_k1_cal;
static uint32_t s_k1_last_seq, s_k1_last_ms;

/* Live Expressions. All diagnostic writes are in the main loop. */
static volatile struct {
  uint32_t processed;
  uint32_t invalid_blocks;
  uint32_t last_poll_ms;
  uint32_t max_lag_ms;
  bool stopped;
} s_k1_stats;

static k1_completion_t k1_completion(void)
{
  uint32_t mask = __get_PRIMASK();
  __disable_irq();
  k1_completion_t done = {s_adc_dma_completed_blocks, s_k1_irq_ms, s_k1_irq_half};
  __set_PRIMASK(mask);
  return done;
}

#if TMR_AIR48_ENABLED
static bool air48_channels_ok;
#endif

static void k1_stop_sampling(uint32_t seq, uint32_t now, const char *why)
{
#if TMR_AIR48_ENABLED
  air48_trip(why);
#endif
  /* Stop the trigger. HAL_ADC_Stop_DMA can wait for a DMA abort, so keep
   * it off the control path. Nothing restarts TIM2 after a fault. */
  (void)HAL_TIM_Base_Stop(&htim2);
  s_k1_voltage = k1_voltage_fault(&s_k1_monitor, seq, now, why);
  s_k1_stats.stopped = true;
  uart_mvp_queue_k1(&s_k1_monitor.last);
}

static void k1_service_start(void)
{
  s_k1_cal = *VREFINT_CAL_ADDR;
  s_k1_last_ms = HAL_GetTick();
  s_k1_voltage = k1_voltage_begin(&s_k1_monitor, s_k1_last_ms);
  if (HAL_ADC_Start_DMA(&hadc1, (uint32_t *)s_adc_dma_raw,
                        ADC_BENCH_BUFFER_SAMPLES) != HAL_OK) {
    k1_stop_sampling(0U, HAL_GetTick(), "adc_dma_start");
  } else if (HAL_TIM_Base_Start(&htim2) != HAL_OK) {
    k1_stop_sampling(0U, HAL_GetTick(), "tim2_start");
  }
}

static bool k1_capture_error(void)
{
  return HAL_ADC_GetError(&hadc1) != HAL_ADC_ERROR_NONE ||
         __HAL_ADC_GET_FLAG(&hadc1, ADC_FLAG_OVR) != RESET ||
         (hadc1.DMA_Handle->Instance->CR & DMA_SxCR_EN) == 0U;
}

static bool k1_half_matches(uint32_t remaining, uint32_t half)
{
  /* NDTR also catches an overwrite before its pending IRQ has run.
   * Remaining 1..1400 writes the second half, 1401..2800 the first. */
  return remaining > 0U && remaining <= ADC_BENCH_BUFFER_SAMPLES &&
         (remaining > ADC_BENCH_HALF_SAMPLES) == (half == 1U);
}

static bool k1_half_readable(k1_completion_t done)
{
  uint32_t remaining = __HAL_DMA_GET_COUNTER(hadc1.DMA_Handle);
  return k1_half_matches(remaining, done.half) && s_adc_dma_completed_blocks == done.seq;
}

static uint32_t k1_mean_x100(uint32_t sum)
{
  return (sum * 100U + ADC_BENCH_SCANS_PER_HALF / 2U) / ADC_BENCH_SCANS_PER_HALF;
}

enum {
  TEMP_BLOCKS_PER_WINDOW = 10U,
  TEMP_SAMPLES_PER_WINDOW = TEMP_BLOCKS_PER_WINDOW * ADC_BENCH_SCANS_PER_HALF
};

static struct {
  uint32_t blocks, pc2_sum, pc3_sum;
} s_temp_adc;

static struct {
  uint32_t pc0_x100, pc1_x100, vrefint_x100;
} s_current_adc;

static int current_adc_take(char *line, size_t size,  uint32_t *errors)
{
  static uint32_t taken;
  static bool stop_sent;
  uint32_t processed = s_k1_stats.processed;
  uint32_t waiting = processed - taken;
  bool stopped = s_k1_stats.stopped;
  if (stop_sent || (!stopped && waiting == 0U)) return 0;

  *errors += stopped ? waiting : waiting - 1U;
  taken = processed;
  stop_sent = stopped;
  const k1_voltage_report_t *r = &s_k1_monitor.last;
  if (stopped || r->state == K1_INVALID || r->state == K1_STALE) {
    return snprintf(line, size,
        "CURRENT_ADC,seq=%lu,ms=%lu,valid=0,reason=%s\r\n",
        (unsigned long)r->seq, (unsigned long)r->board_ms, r->reason);
  }
  int n = snprintf(line, size,
      "CURRENT_ADC,seq=%lu,ms=%lu,pc0_x100=%lu,pc1_x100=%lu,"
      "vrefint_x100=%lu,cal=%u,valid=1\r\n",
      (unsigned long)r->seq, (unsigned long)r->board_ms,
      (unsigned long)s_current_adc.pc0_x100, (unsigned long)s_current_adc.pc1_x100,
      (unsigned long)s_current_adc.vrefint_x100, (unsigned)s_k1_cal);
  if (n <= 0 || (size_t)n >= size || s_temp_adc.blocks != TEMP_BLOCKS_PER_WINDOW) {
    return n;
  }

  const uint32_t count = TEMP_SAMPLES_PER_WINDOW;
  uint32_t pc2_x100 = (s_temp_adc.pc2_sum * 100U + count / 2U) / count;
  uint32_t pc3_x100 = (s_temp_adc.pc3_sum * 100U + count / 2U) / count;
  int extra = snprintf(line + n, size - (size_t)n,
      "TEMP_AVG,seq=%lu,ms=%lu,pc2_x100=%lu,pc3_x100=%lu,valid=1\r\n",
      (unsigned long)r->seq, (unsigned long)r->board_ms,
      (unsigned long)pc2_x100, (unsigned long)pc3_x100);
  return extra > 0 ? n + extra : -1;
}

static void k1_service_poll(void)
{
  if (s_k1_stats.stopped) return;
  if (k1_capture_error()) {
    k1_stop_sampling(s_adc_dma_completed_blocks, HAL_GetTick(), "adc_or_dma_error");
    return;
  }
  /* Leave IRQs enabled on the common path with no new block. Recheck at
   * the timeout boundary in case a completion arrived during the poll. */
  if (s_adc_dma_completed_blocks == s_k1_last_seq &&
      HAL_GetTick() - s_k1_last_ms < K1_BLOCK_TIMEOUT_MS) {
    return;
  }

  k1_completion_t done = k1_completion();
  uint32_t now = HAL_GetTick();
  if (done.seq == s_k1_last_seq) {
    k1_stop_sampling(done.seq, now, "block_timeout");
    return;
  }
  if (done.seq - s_k1_last_seq != 1U || done.half != (s_k1_last_seq & 1U)) {
    k1_stop_sampling(done.seq, now, "missed_block");
    return;
  }
  uint32_t lag = now - done.ms;
  s_k1_stats.last_poll_ms = now;
  if (lag > s_k1_stats.max_lag_ms) s_k1_stats.max_lag_ms = lag;
  if (done.ms - s_k1_last_ms >= K1_BLOCK_TIMEOUT_MS || lag >= K1_BLOCK_TIMEOUT_MS) {
    k1_stop_sampling(done.seq, now, "block_timeout");
    return;
  }
  if (!k1_half_readable(done)) {
    k1_stop_sampling(done.seq, now, "block_changed");
    return;
  }
  if (done.seq == 1U) {
    uint32_t tag = 2166136261U ^ done.ms;
    uint32_t base = done.half * ADC_BENCH_HALF_SAMPLES;
    for (uint32_t j = 0; j < 32U && j < ADC_BENCH_SCANS_PER_HALF; ++j) {
      uint32_t i = base + j * ADC_BENCH_CHANNELS;
      uint32_t reference = s_adc_dma_raw[i + ADC_SLOT_VREFINT];
      uint32_t current = s_adc_dma_raw[i + ADC_SLOT_PC0];
      tag = (tag ^ (reference << 16) ^ current) * 16777619U;
    }
    if (k1_capture_error()) {
      k1_stop_sampling(done.seq, HAL_GetTick(), "adc_or_dma_error");
      return;
    }
    if (!k1_half_readable(done)) {
      k1_stop_sampling(done.seq, HAL_GetTick(), "block_changed");
      return;
    }
    uart_mvp_note_boot(tag);
  }

  uint32_t up = 0U, down = 0U, ref = 0U;
  uint32_t left = 0U, right = 0U;
  uint32_t pc2 = 0U, pc3 = 0U;
  uint32_t start = done.half * ADC_BENCH_HALF_SAMPLES;
  for (uint32_t i = start; i < start + ADC_BENCH_HALF_SAMPLES; i += ADC_BENCH_CHANNELS)
  {
    up += s_adc_dma_raw[i + ADC_SLOT_PA4];
    ref += s_adc_dma_raw[i + ADC_SLOT_VREFINT];
    down += s_adc_dma_raw[i + ADC_SLOT_PB0];
    left += s_adc_dma_raw[i + ADC_SLOT_PC0];
    right += s_adc_dma_raw[i + ADC_SLOT_PC1];
    pc2 += s_adc_dma_raw[i + ADC_SLOT_PC2];
    pc3 += s_adc_dma_raw[i + ADC_SLOT_PC3];
  }
  if (k1_capture_error()) {
    k1_stop_sampling(done.seq, HAL_GetTick(), "adc_or_dma_error");
    return;
  }
  if (!k1_half_readable(done)) {
    k1_stop_sampling(done.seq, HAL_GetTick(), "block_changed");
    return;
  }

  const k1_voltage_block_t block = {
    .seq = done.seq, .board_ms = done.ms,
    .pa4_x100 = k1_mean_x100(up), .pb0_x100 = k1_mean_x100(down),
    .vrefint_x100 = k1_mean_x100(ref)
  };
  s_k1_voltage = k1_voltage_update(&s_k1_monitor, &block, s_k1_cal);
  uart_mvp_queue_k1(&s_k1_monitor.last);
  s_current_adc.pc0_x100 = k1_mean_x100(left);
  s_current_adc.pc1_x100 = k1_mean_x100(right);
  s_current_adc.vrefint_x100 = block.vrefint_x100;

  bool valid = s_k1_voltage.state != K1_INVALID && s_k1_voltage.state != K1_STALE;
  if (!valid || s_temp_adc.blocks == TEMP_BLOCKS_PER_WINDOW) {
    s_temp_adc.blocks = 0U;
    s_temp_adc.pc2_sum = 0U;
    s_temp_adc.pc3_sum = 0U;
  }
  if (valid) {
    s_temp_adc.pc2_sum += pc2;
    s_temp_adc.pc3_sum += pc3;
    ++s_temp_adc.blocks;
  }
#if TMR_AIR48_ENABLED
  /* Check every block, not just the once-per-second temperature report.
   * Rail/open screening is not a calibrated current or thermal cutout. */
  const uint32_t channels[] = {left, right, pc2, pc3};
  air48_channels_ok = true;
  for (unsigned i = 0; i < 4; ++i) {
    uint32_t mean = k1_mean_x100(channels[i]);
    if (mean <= 1600U || mean >= 407900U) air48_channels_ok = false;
  }
#endif
  s_k1_last_seq = done.seq;
  s_k1_last_ms = done.ms;
  ++s_k1_stats.processed;
  if (s_k1_voltage.state == K1_INVALID) ++s_k1_stats.invalid_blocks;
}
