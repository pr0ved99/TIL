# C-78 · 100 ms 원시 ADC 블록 한 번 저장하기

**아래 네 구간은 STM32 소스에 반영했다. 다시 입력할 필요가 없다.** [PC 모의 화면](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/simulation.html)에서 J3의 88번과 89번 스캔을 비교할 수 있다. 두 값은 순서 검사용으로 넣었다. [실측 화면](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html)에서는 J3의 40→41번, J4의 150→151번을 비교한다. [실측 검증](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/README.md)에서 조각 40개와 기존 300블록을 확인했다.

### 목적과 경계

[C-77 정지 기록](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_quality_c77/README.md)은 200스캔의 평균과 범위, 끝값 횟수를 남겼다. 같은 최솟값·최댓값과 평균에서도 연속한 두 샘플의 차이가 달라질 수 있다. 이 차이를 보려고 스캔 순서를 보존한다. 센서 전용 모드에서 기동당 한 번만 저장한다. 모터 제어, ADC 순서와 주기, 기존 환산식, ESP32와 배선은 유지한다.

[기존 진단](../adc_quality_c76/README.md)의 메인 루프에서 읽은 값을 재사용한다. 2,000스캔/s × 7채널 × 2 B는 28,000 B/s라서 현재 USART2의 115,200 bit/s, 8N1에서 가능한 11,520 B/s를 넘는다. 200스캔만 보관하면 배열은 2,800 B다. 관리 정보까지 PC 모의 구조체 크기는 2,844 B였다. 설치용 ELF의 저장소는 2,844 B, 전체 BSS 증가는 2,848 B였다. 실측에서 루프와 엔코더 처리 최대 간격은 3·5 ms였다.

1. `ADCR_WAIT`에서 201번 블록을 기다린다. ADC 시작 후 약 20.0~20.1초 구간이다. 기동 초기에 PC가 연결될 시간을 확보하기 위해 이 시점을 골랐다.
2. `k1_service_poll`이 1,400개 값을 복사한다. DMA와 ADC 검사 및 K1 유효성 확인을 통과하면 `ADCR_HELD`로 바뀐다. 같은 저장소를 전송 중에 다시 채우지 않는다.
3. `link_diagnostics_process`가 기존 대기열을 먼저 처리한다. `adcq_send`에서 해당 주기의 요약 송신이 접수되면 `ADCR_DUE`가 된다. 다음 빈 송신 기회에 5스캔을 보내고 `ADCR_HELD`로 돌아간다.
4. 201~240번 요약 뒤에 한 줄씩 전송한다. 40번째 조각을 보냈거나 오류가 나면 `ADCR_END`로 끝낸다. 이전 조각이 밀리면 남은 조각을 몰아 보내지 않는다. 기존 샘플링 중단 조건과 오류 보고는 유지한다. USB 전송 접수만으로 PC 수신을 보장할 수 없어 PC에서도 다시 검사한다.

### 파일과 적용 순서

기준 소스는 `5db4e267`이다. 같은 파일 안에서 아래쪽부터 적용하는 순서로 적었다. 기준 링크의 행 번호는 그 시점 기준이고 반영 후 링크는 현재 구현 기준이다. 각 코드 블록이 해당 구간 전체다. [검사기](check.py)가 기준 파일과 교체 블록으로 결과를 복원해 실파일과 비교한다.

## 1. main.c · 진단 기능 선택

**역할** 컴파일 단계에서 구동 차단과 센서 전용 구성의 조합을 확인한다.

**연결** Debug의 전처리 기호가 `k1_runtime.inc`의 저장소·복사·송신 코드를 선택한다. C-76의 검사도 그대로 실행된다.

**변경** `TMR_ADC_RAW_ENABLED`는 기본 0으로 둔다. 1은 ADC 품질 진단이 켜진 경우에만 허용한다. 0과 1 외의 값 및 AIR48과의 동시 사용은 컴파일에서 거부한다.

**교체 범위** [main.c 원본](../../stm32_uart_mvp/Core/Src/main.c#L61-L63) · [반영 후](../../stm32_uart_mvp/Core/Src/main.c#L61-L72) · 기준 61~63행. 위쪽 품질 옵션의 정적 검사와 아래쪽 ADC 벤치 옵션의 정적 검사는 유지한다.

```c
#if TMR_ADC_QUALITY_ENABLED && (TMR_AIR48_ENABLED || !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED)
#error "ADC quality requires the drive-inhibited sensor link"
#endif

#ifndef TMR_ADC_RAW_ENABLED
#define TMR_ADC_RAW_ENABLED 0
#endif
_Static_assert(TMR_ADC_RAW_ENABLED == 0 || TMR_ADC_RAW_ENABLED == 1,
               "Invalid ADC raw setting");
#if TMR_ADC_RAW_ENABLED && !TMR_ADC_QUALITY_ENABLED
#error "ADCR1 requires ADC quality on the drive-inhibited sensor link"
#endif
```

## 2. k1_service_poll · 검사를 마친 블록만 공개

**역할** 한 DMA 절반을 읽고 오류, 덮어쓰기, 시간 간격을 확인한 뒤 센서별 보고 값을 갱신한다.

**연결** 전압 판정 직후의 `valid`와 원시 루프의 `capture`, `sum`, `done.ms`를 받아 `adcq_send`가 쓸 데이터를 완성한다.

**변경** 유효하지 않은 블록에서는 일회 전송을 종료한다. 목표 블록은 일곱 합계와 완료 시각을 저장한 뒤에만 대기 상태로 바꾼다. 읽기 검사에서 먼저 반환하면 복사한 값은 전송되지 않는다.

**교체 범위** [k1_runtime.inc 원본](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L373-L373) · [반영 후](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L462-L471) · 기준 373~373행. `bool valid` 한 줄을 포함해 교체한다. 바로 아래의 온도 창 초기화 조건은 유지한다.

```c
  bool valid = s_k1_voltage.state != K1_INVALID && s_k1_voltage.state != K1_STALE;
#if TMR_ADC_RAW_ENABLED
  if (!valid) {
    s_adcr.state = ADCR_END;
  } else if (capture) {
    memcpy(s_adcr.sums, sum, sizeof sum);
    s_adcr.ms = done.ms;
    s_adcr.state = ADCR_HELD;
  }
#endif
```

## 3. k1_service_poll · DMA 루프에서 순서 보존

**역할** 한 번 읽은 채널 값을 합계, 끝값 횟수, 범위 검사에 사용한다.

**연결** `done.half`가 DMA 시작 위치를 정한다. `i - start + ch`로 저장한 0~1399번 값을 `adcr_format`이 순서대로 읽는다.

**변경** 201번에서만 읽은 12비트 코드를 `uint16_t`로 보존한다. 순서가 달라져도 합계가 같을 수 있어 32비트 식별값도 함께 계산한다. DMA를 두 번 읽지 않는다.

**교체 범위** [k1_runtime.inc 원본](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L319-L328) · [반영 후](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L398-L417) · 기준 319~328행. 위쪽 `q`와 `sum` 선언, 아래쪽 `up`과 `ref` 계산은 유지한다.

```c
  uint32_t start = done.half * ADC_BENCH_HALF_SAMPLES;
#if TMR_ADC_RAW_ENABLED
  const bool capture = done.seq == ADCR_TARGET && s_adcr.state == ADCR_WAIT;
  if (capture) s_adcr.id = 2166136261U;
#endif
  for (unsigned ch = 0; ch < ADC_BENCH_CHANNELS; ++ch) q.rank[ch].lo = 4095U;
  for (uint32_t i = start; i < start + ADC_BENCH_HALF_SAMPLES; i += ADC_BENCH_CHANNELS) {
    for (unsigned ch = 0; ch < ADC_BENCH_CHANNELS; ++ch) {
      uint16_t value = s_adc_dma_raw[i + ch];
#if TMR_ADC_RAW_ENABLED
      if (capture) {
        s_adcr.words[i - start + ch] = value;
        s_adcr.id = (s_adcr.id ^ value) * 16777619U;
      }
#endif
      sum[ch] += value;
      adcq_observe(&q.rank[ch], value);
    }
    ++q.scans;
  }
```

## 4. adcr_hex · adcr_format · adcr_send · adcq_send

**역할** 정적 저장소 한 개를 관리하고 진단 요약에 우선권을 주면서 손상과 순서 오류를 구별할 수 있는 한 줄을 만든다.

**연결** `link_diagnostics_process`가 USART2 준비 상태와 기존 큐를 확인한 뒤 `adcq_send`를 호출한다. 요약이 없고 전송 차례이면 `adcr_send`가 `adcr_format`과 `adcr_hex`로 기존 정적 `line[256]`에 쓴다. HAL 인터럽트 송신 중에는 같은 배열을 다시 쓰지 않는다.

**변경** 조각은 5스캔으로 제한한다. 첫 조각에 일곱 합계를 싣고 각 줄에 CRC를 붙인다. 요약 유실·순번 불일치·기한 경과·송신 실패 시 종료한다. 원시 송신 실패는 USB 오류에만 더한다. 일반 보고의 드롭 수는 원래 의미를 유지한다.

**교체 범위** [k1_runtime.inc 원본](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L139-L149) · [반영 후](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L139-L228) · 기준 139~149행. 기존 `adcq_send` 전체를 바꾼다. 위 `adcq_format` 함수와 아래 품질 진단의 `#endif`는 유지한다.

```c
#if TMR_ADC_RAW_ENABLED
/* One snapshot per boot. Only the foreground loop accesses this storage. */
enum {
  ADCR_TARGET = 201U, ADCR_SCANS = 5U,
  ADCR_WORDS = ADCR_SCANS * ADC_BENCH_CHANNELS,
  ADCR_PARTS = ADC_BENCH_SCANS_PER_HALF / ADCR_SCANS
};
_Static_assert(ADCR_WORDS == 35 && ADCR_PARTS == 40, "ADCR1 wire shape");
static struct {
  uint16_t words[ADC_BENCH_HALF_SAMPLES];
  uint32_t sums[ADC_BENCH_CHANNELS], ms, id;
  unsigned part;
  enum { ADCR_WAIT, ADCR_HELD, ADCR_DUE, ADCR_END } state;
} s_adcr;

/* Fixed width, most significant nibble first. */
static void adcr_hex(char *dst, uint32_t x, unsigned width)
{
  while (width) {
    dst[--width] = "0123456789ABCDEF"[x & 15U];
    x >>= 4;
  }
}

static int adcr_format(char *line, size_t size)
{
  unsigned part = s_adcr.part;
  if (part >= ADCR_PARTS || size < 185U) return -1;
  int n = snprintf(line, size, "ADCR1,%08lX,%08lX,%02X,%08lX,",
      (unsigned long)ADCR_TARGET, (unsigned long)s_adcr.ms, part, (unsigned long)s_adcr.id);
  if (n != 36) return -1;
  for (unsigned i = 0; i < ADCR_WORDS; ++i) {
    uint16_t v = s_adcr.words[part * ADCR_WORDS + i];
    if (v > 4095U) return -1;
    adcr_hex(line + n, v, 3U);
    n += 3;
  }
  if (part == 0U) {
    line[n++] = ',';
    for (unsigned ch = 0; ch < ADC_BENCH_CHANNELS; ++ch) {
      adcr_hex(line + n, s_adcr.sums[ch], 5U);
      n += 5;
    }
  }
  unsigned crc = adcq_crc(line, (size_t)n);
  int tail = snprintf(line + n, size - (size_t)n, "*%04X\r\n", crc);
  return tail == 7 ? n + tail : -1;
}

static void adcr_send(char *line, size_t size, uint32_t *errors)
{
  if (s_adcr.state != ADCR_DUE) return;
  /* A new completion takes priority. Never catch up by bursting packets. */
  if (s_adc_dma_completed_blocks != ADCR_TARGET + s_adcr.part) {
    s_adcr.state = ADCR_END;
    return;
  }
  int n = adcr_format(line, size);
  if (n <= 0 || HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
    ++*errors;
    s_adcr.state = ADCR_END;
    return;
  }
  s_adcr.state = ++s_adcr.part == ADCR_PARTS ? ADCR_END : ADCR_HELD;
}
#endif

static void adcq_send(char *line, size_t size, uint32_t *errors)
{
  if (!s_adcq_pending) {
#if TMR_ADC_RAW_ENABLED
    adcr_send(line, size, errors);
#endif
    return;
  }
  int n = adcq_format(line, size);
  s_adcq_pending = false;
  if (n <= 0 || (size_t)n >= size ||
      HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
    ++*errors;
    ++s_adcq_dropped;
  }
#if TMR_ADC_RAW_ENABLED
  if (s_adcq_fault.why || s_adcq_dropped || s_adcr.state == ADCR_DUE) {
    s_adcr.state = ADCR_END;
  } else if (s_adcr.state == ADCR_HELD) {
    s_adcr.state = s_adcq_block.done.seq == ADCR_TARGET + s_adcr.part ? ADCR_DUE : ADCR_END;
  }
#endif
}
```

### 저장 기록 확인

[PC 판독기](../../../04_PC_Serial_Control/tools/adc_raw.py)는 한 기동에서 얻은 원본 `raw.bin`을 입력받는다. 순번과 시각을 맞춰 `CURRENT_ADC → K1 → ADCQ1 → ADCR1` 40묶음을 검사한다. 중간에 자이로, 엔코더, 온도 등 다른 기록을 허용한다. 중간 재기동·진단 중단·순서 변경·조각 중복·누락·체크섬 오류·요약 불일치는 거부한다. 완전한 블록을 검증한 뒤 새 출력 폴더를 만든다. 동작 중인 포트와 보드에는 접근하지 않는다.

```text
ADCR1,SSSSSSSS,MMMMMMMM,II,HHHHHHHH,DATA[,SUMS]*CCCC\r\n
```

- 숫자는 대문자 16진수다. S와 M은 모든 조각에서 같은 원본 순번 201과 완료 시각(ms)이다. I는 00~27이다. 동반하는 100 ms 요약 순번은 201부터 240까지 증가한다.
- DATA는 한 코드당 3자리, 5스캔 × 7채널 순으로 105자리다. 스캔 순서는 J7 → VREFINT → J8 → J3 → J4 → J5 → J6이다. SUMS는 첫 줄만 채널별 5자리씩 총 35자리다. 최대 합계는 819,000이다.
- H는 2,166,136,261에서 시작해 코드 하나마다 `(h ^ value) * 16777619`의 하위 32비트를 취한 값이다. 순서와 혼합을 확인하는 용도다. C는 별표 앞 본문에 대한 C-76과 같은 CRC-16/CCITT-FALSE다.
- 첫 줄 184 B와 나머지 39줄 각 148 B로 전송량은 5,956 B다. 약 4초간 초당 평균 1,489 B가 추가된다. C-76 실측의 1초 최대량 5,090 B와 함께 보아도 여유가 있지만 실제 응답 지연과 누락은 설치 후 별도 확인한다.
- 201번 원시값의 일곱 합계·최솟값·최댓값·0 및 4095 횟수를 대조한다. J3·J4와 VREFINT는 0.01카운트 단위 반올림을, J7·J8은 보정값을 사용한 정수 µV 환산과 동률 짝수 반올림을 재현한다. `TEMP_AVG`는 10블록 평균이라 J5·J6의 100 ms 평균과 직접 비교하지 않는다.

### 재현과 다음 단계

프로젝트 폴더에서 다음 두 명령으로 PC 검사만 실행한다.

```sh
python3 -B -m pytest -q -p no:cacheprovider 04_PC_Serial_Control/tests
python3 -B 03_Firmware/tests/adc_raw_c78/check.py
```

[모의 HAL](host.c)은 읽기가 끝나자마자 DMA 원본을 덮어쓴다. 정상 입력 5세트에서 1,400개 값의 순서와 내용이 모두 같고, 모의 실행 300블록에서 원시 진단을 끈 경우와 켠 경우의 기존 USB 줄이 동일해야 한다. DMA 읽기 중 변경, 기준전압 0, 요약 송신 실패, 대기열 정체, 차례 놓침, 원시 송신 실패, DMA 정지 7가지는 모두 완전한 블록으로 인정되지 않아야 한다.

다른 원본을 판독할 때는 프로젝트 폴더에서 아래 명령을 사용한다. 첫 번째 경로는 저장한 한 기동의 원본으로, 두 번째 경로는 새 폴더로 지정한다.

```sh
python3 -B 04_PC_Serial_Control/tools/adc_raw.py capture/raw.bin capture/review
```

출력은 리틀엔디언 16비트 원본 `scans.le16`, 순서와 설정상 오프셋을 담은 `scans.csv`, 채널별 그래프 `review.html`이다. 0.5 ms는 스캔 간격 설정이다. 일곱 채널의 동시각 측정이나 개별 변환 시각을 의미하지 않는다.

사용자가 STM32 Debug 빌드와 Run 검증을 마쳤다. 설치한 설정은 `TMR_AIR48_ENABLED=0`, `TMR_ADC_QUALITY_ENABLED=1`, `TMR_ADC_RAW_ENABLED=1`이다. 로컬 Debug 기호는 소스와 별도이며 마지막 기호를 제거하면 이전 진단만 남는다. ESP32는 변경하지 않았다. [H08](../../../docs/plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md#L336)의 정량적 채널 간섭과 장시간 잡음은 미확인이다.
