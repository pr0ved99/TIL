# C-76 · STM32의 ADC 원시 범위와 수집 중단 기록

**여섯 구간은 `3d622cc2`에 반영됐다. 같은 변경을 다시 입력할 필요가 없다.** [main.c](../../stm32_uart_mvp/Core/Src/main.c)와 [k1_runtime.inc](../../stm32_uart_mvp/Core/Src/k1_runtime.inc)는 같은 번역 단위다. 이 가이드는 원본과의 차이를 재현하기 위한 자료다. [진단을 끈 빌드 확인 기록](../../../docs/progress/2026-12-28_progress.md)에 두 결과물의 모드와 크기를 남겼다.

원본은 `244b936b`다. **각 파일의 아래쪽부터** 번호대로 적용하면 `기준` 행 번호가 밀리지 않는다. 절마다 첫 링크는 원본 위치이고, ‘반영 후’ 링크는 입력이 끝난 파일의 위치다. 공백 행과 양옆 전처리 지시문을 보존한다. C 파일은 기존 줄바꿈을 유지한다. 검사기는 저장한 두 파일과 블록별 교체 결과를 대조한다. 이 검사는 PC에서만 실행한다.

[모의 입력 비교](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/simulation.html)에서 ①과 ②를 누르면 왼쪽 전류 J3의 평균이 똑같은데 원시 범위가 어떻게 다른지 볼 수 있다. ③은 온도 두 채널에 200회 연속 끝값이 들어간 예다. [PC 진단 판독법](../../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)에서 누락과 오류를 구분한다.

### 무엇을 남기는가

[기존 30초](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/before/README.md)에서 평균값은 300쌍이었다. 한 블록 안에 0이나 4095가 섞였는지는 기존 기록으로 알 수 없다. [C-75 전송 형식](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_budget_c75/README.md)대로 100 ms마다 7채널의 원시 범위와 끝 코드 횟수를 저장한다. ADC 설정과 전압·전류·온도 평균 계산식, 구동 차단과 정지 조건은 유지한다.

- 정상 경로는 DMA 콜백 → `k1_service_poll` → 읽기 전후 확인 → 대기 한 건 → 기존 진단 송신이 모두 끝난 뒤 `ADCQ1`이다.
- 오류 경로는 `k1_stop_sampling` → 기존 타이머 정지·오류 보고 → `ADCF1`이다. 폐기한 원시값을 다시 쓰지 않는다.
- 대역폭이 부족하면 가장 최근의 정상 진단만 보관하고 미송신 누계를 올린다. [PC 판독기](../../../04_PC_Serial_Control/tools/adc_quality.py)는 이 누계와 순번 차이를 대조한다. 기존 `CURRENT_ADC`·`K1`·`TEMP_AVG` 출력과 USB 오류 누계는 계속 별도로 사용한다.

## 1. link_diagnostics_process · 남은 송신 기회만 사용

**역할** 기존 USB 대기열과 전송 중인 공용 문자열을 보호하며 한 번에 한 줄만 보낸다.

**연결** 메인 루프가 호출한다. USART2 준비 상태와 기존 큐를 확인한 뒤 `adcq_send`가 `line`을 사용한다.

**변경** 자이로·엔코더·기존 진단·전류·온도·전압 순서를 유지한다. `else if (used)` 바로 뒤의 마지막 `else`에서만 새 진단을 시도한다.

**교체 범위** [main.c 원본](../../stm32_uart_mvp/Core/Src/main.c#L1199-L1201) · [반영 후](../../stm32_uart_mvp/Core/Src/main.c#L1208-L1213) · 기준 1199~1201행. `voltage = !voltage;`와 그 다음 `return;`은 유지한다. 아래 `#else` 앞의 세 줄을 바꾼다.

```c
    } else {
#if TMR_ADC_QUALITY_ENABLED
      adcq_send(line, sizeof line, &link_usb_errors);
#endif
      return;
    }
```

## 2. 빌드 옵션 · 진단과 공중 구동 분리

**역할** 메인 루프와 K1 코드에서 진단을 같은 조건으로 컴파일한다.

**연결** `shared/air48.h`와 `main.h`에서 정의한 모드에 따라 사용 가능한 조합을 정한다.

**변경** 기본값은 0이다. 진단을 켰을 때 공중 구동이나 센서 전용 경로가 빠진 빌드를 컴파일 단계에서 차단한다.

**교체 범위** [main.c 원본](../../stm32_uart_mvp/Core/Src/main.c#L53-L54) · [반영 후](../../stm32_uart_mvp/Core/Src/main.c#L53-L63) · 기준 53~54행. 기존 모터 시험 상수 두 줄을 포함해 교체한다. 위쪽 `#endif`와 아래쪽 기존 `_Static_assert`는 유지한다.

```c
#define MOTOR_OUTPUT_PIN_TEST_ENABLED       0U
#define MOTOR_FAULT_INJECTION_TEST_ENABLED  0U

#ifndef TMR_ADC_QUALITY_ENABLED
#define TMR_ADC_QUALITY_ENABLED 0
#endif
_Static_assert(TMR_ADC_QUALITY_ENABLED == 0 || TMR_ADC_QUALITY_ENABLED == 1,
               "Invalid ADC quality setting");
#if TMR_ADC_QUALITY_ENABLED && (TMR_AIR48_ENABLED || !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED)
#error "ADC quality requires the drive-inhibited sensor link"
#endif
```

## 3. k1_service_poll · 한 번의 순회로 합과 원시 범위 집계

**역할** 완료된 절반의 200스캔을 읽고, 유효한 경우 기존 전압·전류·온도 계산에 합계를 넘긴다.

**연결** `k1_half_readable`에서 확인한 NDTR과 `done`을 쓴다. 진단을 켰을 때만 `adcq_publish`가 결과를 보관한다.

**변경** 진단 모드에서는 각 원시값을 한 번 읽어 합계와 `adcq_observe`에 같이 쓴다. 기존 모드는 원래 루프 그대로다. 하드웨어 오류나 버퍼 변경 시 통계를 게시하지 않는다.

**교체 범위** [k1_runtime.inc 원본](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L194-L215) · [반영 후](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L316-L360) · 기준 194~215행. `uint32_t up = 0U`로 시작해서 두 번째 `block_changed` 검사 끝 중괄호까지다. 위의 기동 태그와 아래의 `const k1_voltage_block_t block`은 유지한다.

```c
#if TMR_ADC_QUALITY_ENABLED
  adcq_block_t q = {.done = done, .before = s_adcq_ndtr};
  uint32_t sum[ADC_BENCH_CHANNELS] = {0};
  uint32_t start = done.half * ADC_BENCH_HALF_SAMPLES;
  for (unsigned ch = 0; ch < ADC_BENCH_CHANNELS; ++ch) q.rank[ch].lo = 4095U;
  for (uint32_t i = start; i < start + ADC_BENCH_HALF_SAMPLES; i += ADC_BENCH_CHANNELS) {
    for (unsigned ch = 0; ch < ADC_BENCH_CHANNELS; ++ch) {
      uint16_t value = s_adc_dma_raw[i + ch];
      sum[ch] += value;
      adcq_observe(&q.rank[ch], value);
    }
    ++q.scans;
  }
  uint32_t up = sum[ADC_SLOT_PA4], ref = sum[ADC_SLOT_VREFINT];
  uint32_t down = sum[ADC_SLOT_PB0];
  uint32_t left = sum[ADC_SLOT_PC0], right = sum[ADC_SLOT_PC1];
  uint32_t pc2 = sum[ADC_SLOT_PC2], pc3 = sum[ADC_SLOT_PC3];
#else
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
#endif
  if (k1_capture_error()) {
    k1_stop_sampling(done.seq, HAL_GetTick(), "adc_or_dma_error");
    return;
  }
  if (!k1_half_readable(done)) {
    k1_stop_sampling(done.seq, HAL_GetTick(), "block_changed");
    return;
  }
#if TMR_ADC_QUALITY_ENABLED
  q.after = s_adcq_ndtr;
  adcq_publish(&q);
#endif
```

## 4. k1_half_readable · 검사 시점의 NDTR 보관

**역할** DMA가 현재 반대편 절반을 쓰고 있는지, 완료 순번이 그대로인지 확인한다.

**연결** `k1_service_poll`의 각 검사에서 읽은 값을 사용한다. 마지막으로 확인한 값이 `q.before` 또는 `q.after`가 된다.

**변경** 기존 레지스터 읽기를 재사용한다. 판정 조건과 IRQ 처리는 그대로다.

**교체 범위** [k1_runtime.inc 원본](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L77-L81) · [반영 후](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L196-L203) · 기준 77~81행. 함수 전체를 교체한다. 위 `k1_half_matches`와 아래 `k1_mean_x100`은 유지한다.

```c
static bool k1_half_readable(k1_completion_t done)
{
  uint32_t remaining = __HAL_DMA_GET_COUNTER(hadc1.DMA_Handle);
#if TMR_ADC_QUALITY_ENABLED
  s_adcq_ndtr = remaining;
#endif
  return k1_half_matches(remaining, done.half) && s_adc_dma_completed_blocks == done.seq;
}
```

## 5. k1_stop_sampling · 최초 실패 원인 보관

**역할** 오류 발생 시 기존 정지와 K1 무효 보고를 처리한다. 트리거는 자동 재시작하지 않는다.

**연결** `k1_service_start` 또는 `k1_service_poll`에서 받은 순번·검출 시각·이유를 `adcq_stop`에 넘긴다.

**변경** 타이머 정지 직후 오류 관측값만 복사한다. HAL DMA 중단 대기와 문자열 변환은 이 함수에서 하지 않는다.

**교체 범위** [k1_runtime.inc 원본](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L36-L47) · [반영 후](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L152-L166) · 기준 36~47행. 함수 전체를 교체한다. 다음 `k1_service_start`와 위쪽 조건부 선언은 유지한다.

```c
static void k1_stop_sampling(uint32_t seq, uint32_t now, const char *why)
{
#if TMR_AIR48_ENABLED
  air48_trip(why);
#endif
  /* Stop the trigger. HAL_ADC_Stop_DMA can wait for a DMA abort, so keep
   * it off the control path. Nothing restarts TIM2 after a fault. */
  (void)HAL_TIM_Base_Stop(&htim2);
#if TMR_ADC_QUALITY_ENABLED
  adcq_stop(seq, now, why);
#endif
  s_k1_voltage = k1_voltage_fault(&s_k1_monitor, seq, now, why);
  s_k1_stats.stopped = true;
  uart_mvp_queue_k1(&s_k1_monitor.last);
}
```

## 6. adcq_observe · adcq_publish · adcq_stop · adcq_crc · adcq_format · adcq_send

**역할** 채널별 최솟값·최댓값·양 끝 횟수를 계산하고, 최근 정상 블록 또는 최초 중단 기록을 USB 한 줄로 보낸다.

**연결** `k1_completion` 다음에 정의한다. ADC 처리는 지역 집계와 대기 슬롯만 쓴다. `link_diagnostics_process`에서 UART가 준비됐을 때만 문자열을 만든다.

**변경** 정상 대기 슬롯이 교체되면 `s_adcq_dropped`를 올린다. 오류가 발생하면 기존 대기값을 폐기하고 최초 오류를 보존한다. 형식 오류나 HAL 거부 시 기존 USB 오류 누계에 반영한다. 각 함수의 상세 동작은 아래 표에 정리했다.

**교체 범위** [k1_runtime.inc 원본](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L32-L34) · [반영 후](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L32-L150) · 기준 32~34행. `air48_channels_ok`를 감싼 세 줄 전체를 다음 블록으로 교체한다. 원래 세 줄도 블록 맨 위에 포함돼 있다. 위 `k1_completion`과 아래 `k1_stop_sampling`을 보존한다.

```c
#if TMR_AIR48_ENABLED
static bool air48_channels_ok;
#endif

#if TMR_ADC_QUALITY_ENABLED
_Static_assert(ADC_BENCH_CHANNELS == 7 && ADC_BENCH_SCANS_PER_HALF == 200,
               "ADCQ1 requires 200 scans of seven ranks");

typedef struct {
  uint16_t lo, hi;
  uint8_t low, high;
} adcq_rank_t;

typedef struct {
  k1_completion_t done;
  uint32_t before, after, scans;
  adcq_rank_t rank[ADC_BENCH_CHANNELS];
} adcq_block_t;

static adcq_block_t s_adcq_block;
static uint32_t s_adcq_ndtr, s_adcq_dropped;
static bool s_adcq_pending;
static struct {
  const char *why;
  uint32_t seq, ms, half, last, ndtr, adc, dma, flags;
} s_adcq_fault;

static void adcq_observe(adcq_rank_t *r, uint16_t value)
{
  if (value < r->lo) r->lo = value;
  if (value > r->hi) r->hi = value;
  if (value == 0U) ++r->low;
  if (value == 4095U) ++r->high;
}

static void adcq_publish(const adcq_block_t *q)
{
  if (s_adcq_pending) ++s_adcq_dropped;
  s_adcq_block = *q;
  s_adcq_pending = true;
}

static void adcq_stop(uint32_t seq, uint32_t ms, const char *why)
{
  if (s_adcq_fault.why) return;
  if (s_adcq_pending) ++s_adcq_dropped;
  k1_completion_t done = k1_completion();
  s_adcq_fault.why = why;
  s_adcq_fault.seq = seq;
  s_adcq_fault.ms = ms;
  s_adcq_fault.last = s_k1_last_seq;
  s_adcq_fault.half = (seq && done.seq == seq) ? done.half : 15U;
  s_adcq_fault.adc = HAL_ADC_GetError(&hadc1);
  s_adcq_fault.ndtr = 4095U;
  s_adcq_fault.flags = 4U;
  if (hadc1.DMA_Handle && hadc1.DMA_Handle->Instance) {
    s_adcq_fault.flags = (__HAL_ADC_GET_FLAG(&hadc1, ADC_FLAG_OVR) != RESET ? 1U : 0U) |
        ((hadc1.DMA_Handle->Instance->CR & DMA_SxCR_EN) ? 0U : 2U);
    uint32_t n = __HAL_DMA_GET_COUNTER(hadc1.DMA_Handle);
    if (n < 4095U) s_adcq_fault.ndtr = n;
    s_adcq_fault.dma = HAL_DMA_GetError(hadc1.DMA_Handle);
  }
  s_adcq_pending = true;
}

static uint16_t adcq_crc(const char *data, size_t n)
{
  uint16_t crc = 0xFFFFU;
  for (size_t i = 0; i < n; ++i) {
    crc ^= (uint16_t)((uint16_t)(uint8_t)data[i] << 8);
    for (unsigned bit = 0; bit < 8U; ++bit)
      crc = (uint16_t)(((uint32_t)crc << 1) ^ ((crc & 0x8000U) ? 0x1021U : 0U));
  }
  return crc;
}

static int adcq_format(char *line, size_t size)
{
  int n;
  if (s_adcq_fault.why) {
    n = snprintf(line, size, "ADCF1,%08lX,%08lX,%lX,%08lX,%s,%03lX,%08lX,%08lX,%02lX,%08lX",
        (unsigned long)s_adcq_fault.seq, (unsigned long)s_adcq_fault.ms,
        (unsigned long)s_adcq_fault.half, (unsigned long)s_adcq_fault.last,
        s_adcq_fault.why, (unsigned long)s_adcq_fault.ndtr, (unsigned long)s_adcq_fault.adc,
        (unsigned long)s_adcq_fault.dma, (unsigned long)s_adcq_fault.flags,
        (unsigned long)s_adcq_dropped);
    if (n <= 0 || (size_t)n >= size) return -1;
  } else {
    const adcq_block_t *q = &s_adcq_block;
    n = snprintf(line, size, "ADCQ1,%08lX,%08lX,%lX,%02lX,%03lX,%03lX,%08lX",
        (unsigned long)q->done.seq, (unsigned long)q->done.ms, (unsigned long)q->done.half,
        (unsigned long)q->scans, (unsigned long)q->before, (unsigned long)q->after,
        (unsigned long)s_adcq_dropped);
    if (n != 45 || (size_t)n >= size) return -1;
    for (unsigned i = 0; i < ADC_BENCH_CHANNELS; ++i) {
      const adcq_rank_t *r = &q->rank[i];
      int added = snprintf(line + n, size - (size_t)n, ",%03X%03X%02X%02X",
          (unsigned)r->lo, (unsigned)r->hi, (unsigned)r->low, (unsigned)r->high);
      if (added != 11 || (size_t)added >= size - (size_t)n) return -1;
      n += added;
    }
  }
  unsigned crc = adcq_crc(line, (size_t)n);
  int tail = snprintf(line + n, size - (size_t)n, "*%04X\r\n", crc);
  return tail == 7 && (size_t)tail < size - (size_t)n ? n + tail : -1;
}

static void adcq_send(char *line, size_t size, uint32_t *errors)
{
  if (!s_adcq_pending) return;
  int n = adcq_format(line, size);
  s_adcq_pending = false;
  if (n <= 0 || (size_t)n >= size ||
      HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
    ++*errors;
    ++s_adcq_dropped;
  }
}
#endif
```

### 보조 함수별 확인점

| 함수 | 호출과 책임 |
|---|---|
| `adcq_observe` | 루프에서 읽은 값 하나를 해당 채널에 반영한다. 최대 200회라 8비트 횟수 두 개로 충분하다. |
| `adcq_publish` | 양쪽 NDTR 검사가 끝난 지역 집계를 대기 슬롯에 복사한다. 송신 중인 `line`은 건드리지 않는다. |
| `adcq_stop` | 최초 종료 사유와 HAL 오류 코드를 기록한다. 시점이 다른 절반은 F, 미확인 NDTR은 FFF다. 플래그 하위 세 비트는 각각 OVR 관측·DMA EN 해제·상태 미확인이다. 플래그는 오류 처리 시점에 관측한 값이며 먼저 지워진 오류를 복원할 수 없다. 시작 실패에서도 이전 표본은 재사용하지 않는다. |
| `adcq_crc` | 별표 앞 본문에 CRC-16/CCITT-FALSE를 적용한다. PC의 `crc_hqx(body, 0xffff)`와 대조한다. |
| `adcq_format` | 정상은 헤더 45 B, 채널 7 × 11 B, CRC와 CRLF 7 B로 합계 129 B다. 사유가 있는 경우 통계 없이 ADCF1을 만든다. 길이 초과 시 전송을 거부한다. |
| `adcq_send` | 기존 큐가 비고 UART가 준비됐을 때만 호출한다. 미송신 누계는 대기 교체·폐기·제출 실패를 센다. HAL 거부 시 반복 전송하지 않는다. 오류 정보는 `s_adcq_fault`에 남는다. |

### 입력 후 대조와 이후 빌드 구분

1. [검사기](check.py)는 저장소 원본에 위 블록만 반영한 임시 복사본으로 PC 모의 시험을 한다. `--installed`는 입력한 두 파일까지 대조한다. 줄바꿈 방식은 정규화한다. 실제 소스와 보드에 쓰지 않는다.
2. C-67 설치판은 AIR048이었다. C-76에서 센서 전용으로 전환할 때 STM32와 ESP32 모두 `TMR_AIR48_ENABLED`를 생략하거나 0으로 맞춘다. [양쪽 이름이 같은 경우에만 대조](../../shared/sensor_pair.h#L16-L27)된다. ESP32 소스에 새 진단 코드를 넣을 필요는 없다.
3. 비교 기준은 양쪽 SENSOR, STM32 `TMR_ADC_QUALITY_ENABLED=0`이다. 그다음 같은 구성에서 STM32만 `TMR_ADC_QUALITY_ENABLED=1`로 바꾼다. 진단과 AIR048을 함께 켜면 의도적으로 컴파일이 중단된다. 매크로를 소스와 IDE에 중복 정의하지 않는다. 기존 AIR048 기록은 전환 전의 참고값이다.
4. PC 재현의 통과 기준은 진단 전후 기존 센서 출력 일치, 송신 중 메모리 보존, 순번·통계·CRC 일치, 오류 발생 시 정상 통계 미게시, 일반 대기 교체와 실제 송신 오류 구분이다. 메인 루프 지연과 실제 수집률·순간 포화는 보드에서 별도로 확인한다. 이 진단은 과전류·과열 보호 기능을 추가하지 않는다.

### PC 검사 재현

이 문서가 있는 폴더에서 `python3 -B check.py`를 실행한다. 사용자 입력이 끝난 뒤에는 `python3 -B check.py --installed`로 파일 두 개까지 확인한다. 이 옵션은 디스크의 소스를 비교한다. MCU에 설치한 바이너리는 읽지 않는다. `--write-demo`는 모의 화면을 다시 만들 때만 쓴다.

| PC에 넣은 조건 | 확인한 결과 |
|---|---|
| 100 ms × 10블록, 진단 켜기·끄기 | 진단 줄을 제외한 두 USB 기록의 바이트가 일치했다. 평균이 같은 J3 두 블록 중 첫 블록만 0과 4095에 각각 1번 도달했다. |
| UART 사용 중 두 블록 교체 | 기존 전류·전압 10쌍 유지. 진단은 1번 다음 4번, 미송신 증가 2건, 원인 미확인 0건이었다. |
| HAL이 2번 진단 송신을 거부 | 기존 전류 10건 유지. 2번 진단만 빠지고 다음 미송신 누계와 기존 USB 오류 누계가 각각 1 증가했다. |
| 대기 중 수집 중단과 두 번째 블록 집계 도중 IRQ | 첫 경우 대기 진단은 폐기되고 기존 전류 대기 손실은 진단을 꺼도 같았다. 두 번째 경우 1번만 정상이고 2번은 `block_changed`였다. |
| ADC 시작 실패·타이머 실패·오버런·DMA 비활성·완료 지연 | [PC 모의 장치](host.c)의 중단 사유와 Python에서 읽은 오류 정보가 일치했다. |

모의 장치의 처리 속도와 USB 지연은 실제 보드와 다르다. 기존 기록부터 우선 송신해도 이미 시작된 진단 한 줄은 도중에 선점할 수 없다. 이 때문에 나중에 같은 센서 전용 설정에서 루프·엔코더 최대 간격과 USB 누락 여부를 함께 비교한다.
