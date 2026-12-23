# C-32 · J5와 J6 온도 입력을 USB에 기록하기

**[1호 USB 확인 완료](../../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c32/README.md)**　STM32 `b55a995f` 빌드와 다운로드 후 전류 414건, 온도 41건을 받았어. 이후 [C-33 저항 대입 시험](../../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c33/README.md)에서 J5와 J6을 각각 세 점씩 확인했어.

**저장본 확인 완료**　사용자가 두 구간을 입력했고 PC 검사를 통과했어. 현재 [수집 164~208행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L164-L208)과 [송신 77~126행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L77-L126)에 반영돼 있어. 아래 줄 번호는 변경 전 기준이야. 다시 입력할 필요 없어.

**수정할 파일은 [k1_runtime.inc](../../stm32_uart_mvp/Core/Src/k1_runtime.inc) 하나야.** C-29가 반영된 원본에서 아래 ① → ② 순서로 두 구간만 바꿔 줘. 아래쪽부터 바꾸면 ②의 줄 번호가 그대로야. 두 구간을 모두 저장할 때까지 새 변수에 밑줄이 생길 수 있어. `main.c`, ESP32와 CubeMX 설정은 그대로 둬.

| 순서 | 원본의 교체 범위 | 새 동작 |
|---|---|---|
| ① | [143~172행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L143-L172) | 전압·전류를 읽는 반복문에서 온도 입력도 채널별로 합산해. |
| ② | [77~105행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L77-L105) | 합계를 보관하고 유효 블록이 연속 10개 모일 때마다 전류와 온도 두 줄을 묶어 보내. |

[쉴드 연결표](../../../09_Electrical_Design/23_Temperature_Channel_Verification_Spec_2026-10-27_ko.md)에서 왼쪽 J5는 TP5 → PC2, 오른쪽 J6은 TP6 → PC3이야. [ADC1의 6·7번째 순서](../../stm32_uart_mvp/Core/Src/adc.c#L111-L126)로 이미 읽고 있어. 이번 작업은 두 입력의 ADC 카운트를 보존해. 온도로 환산하려면 각 분압 회로의 저항값과 센서 특성이 필요해.

## 1. `k1_service_poll()` · DMA에서 읽은 J5와 J6을 따로 누적하기

**역할**　이 함수는 ADC가 채운 DMA 버퍼 절반을 안전하게 읽을 수 있는지 확인하고, 한 블록을 처리할 때마다 K1 전압 판정과 USB에 보낼 측정값을 갱신해.

**연결**　`main()`이 이 함수를 반복 호출해. DMA가 100 ms 동안 수집한 채널별 200개 표본을 읽어. `k1_voltage_update()`가 블록의 순번·시각과 기준 전압을 확인해. ②에서 정의할 `s_temp_adc`에 PC2와 PC3 합계를 남기면 `current_adc_take()`가 읽어.

**변경**　먼저 지역 변수에 두 입력을 따로 더해. DMA 오류나 버퍼 덮어쓰기가 없음을 재확인한 뒤 누적값에 합쳐. K1이 무효 또는 시간 초과로 판정한 블록은 앞선 합계와 함께 버려. 10블록이 완성되면 다음 블록에서 새로 시작해. 이렇게 하면 USB가 바빠도 예전 평균에 새 순번이 붙지 않아.

**교체 범위**　[k1_runtime.inc 원본 143~172행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L143-L172)의 `uint32_t up = 0U, down = 0U, ref = 0U;`부터 `s_current_adc.vrefint_x100 = block.vrefint_x100;`까지 **두 줄 모두 포함**해 교체해. 위쪽의 첫 `if (!k1_half_readable(done))` 검사와 바로 아래 `s_k1_last_seq = done.seq;`부터는 유지해.

```c
  uint32_t up = 0U, down = 0U, ref = 0U;
  uint32_t left = 0U, right = 0U;
  uint32_t pc2 = 0U, pc3 = 0U;
  uint32_t start = done.half * ADC_BENCH_HALF_SAMPLES;
  for (uint32_t i = start; i < start + ADC_BENCH_HALF_SAMPLES; i += ADC_BENCH_CHANNELS) {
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
```

## 2. `current_adc_take()` · 완성된 1초 평균을 전류 기록 뒤에 붙이기

**역할**　이 함수는 USB로 보낼 새 블록이 있는지 확인하고, 한 번의 송신에 쓸 문자열을 만들어 길이를 반환해. 새 자료가 없으면 0을 반환해.

**연결**　[main.c의 link_diagnostics_process()](../../stm32_uart_mvp/Core/Src/main.c#L740-L803)가 USB 송신기를 쓸 수 있을 때 224바이트 버퍼를 넘겨. 이 함수는 ①의 두 합계와 같은 블록의 순번·시각을 사용해. 실제 전송과 길이 오류 처리는 호출자가 맡아.

**변경**　기존 전류 문자열의 길이 `n`을 확인하고 10블록이 모였을 때만 그 뒤에 `TEMP_AVG`를 붙여. 200개씩 열 번 모은 원시 표본 2,000개를 마지막에 한 번만 반올림해. `line + n`은 첫 줄 바로 다음 위치이고 `size - n`은 남은 공간이야. 수집 중단이나 무효 판정 때는 기존 오류 한 줄만 보내.

**교체 범위**　[k1_runtime.inc 원본 77~105행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L77-L105)의 `s_current_adc`를 선언하는 `static struct {`부터 `current_adc_take()`를 닫는 마지막 `}`까지 **두 줄 모두 포함**해 교체해. 위의 `k1_mean_x100()`과 아래의 `static void k1_service_poll(void)`부터는 유지해. ①에서 바꾼 내용도 그대로 둬.

```c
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

static int current_adc_take(char *line, size_t size, uint32_t *errors)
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
```

## 기록 해석과 확인 순서

예를 들어 10번째 블록에서는 아래 두 줄이 이어져. **형식 예시**이며 실제 보드에서 읽은 값은 아직 없어.

```text
CURRENT_ADC,seq=10,ms=1000,pc0_x100=111100,pc1_x100=222200,vrefint_x100=150800,cal=1508,valid=1
TEMP_AVG,seq=10,ms=1000,pc2_x100=204800,pc3_x100=102400,valid=1
```

- `pc2_x100=204800`은 J5 평균 2048.00카운트야. `valid=1`은 ADC 수집이 유효했다는 뜻이야. 센서 연결과 온도 정확도는 따로 확인해.
- 이 방식은 100 ms별 반올림 오차와 USB 사용량을 줄여. 대신 한 구간 안의 순간 변화는 평균에 묻혀. 과열 보호나 모터 허가에 사용하지 않아.
- 최댓값에서 두 줄은 줄바꿈 포함 190바이트야. 종료 문자까지 191바이트로 기존 224바이트 안에 들어가. 채널별 반올림 직전 분자는 최대 819,001,000으로 32비트 부호 없는 정수 범위에 들어가.
- 오류로 수집이 멈추면 `CURRENT_ADC,seq=...,ms=...,valid=0,reason=...`에 원인이 남아. USB 지연으로 마지막 블록을 보내지 못하면 다음 전류 기록에 이전 온도 평균을 붙이지 않아. 기존 `usb_err`와 PC의 순번 검사로 누락을 확인해. 전압 판정·구동 차단·ESP32 통신은 그대로야.

## PC 검사 결과와 다음 작업

**2026-12-23**　마크다운의 두 구간을 임시 복사본에 넣어 PC 검사 **146건**이 통과했어. 사용자가 207행의 블록 수 증가를 보완한 뒤 저장본도 146건 통과했어. 모의 실행에서 전류 12줄 중 순번 10에 온도 1줄을 확인했어. [검사 코드](test_c32.py)는 보드와 통신하지 않아.

| 검사 | 통과 기준과 결과 |
|---|---|
| STM32 C 코드와 기존 기능 | PC 컴파일러로 HAL 헤더를 포함한 문법 검사 통과. 모의 메인 루프에서 구동 명령 거부, PWM 0, K1 전압과 전류·엔코더·자이로 기록 유지. |
| 장시간 모의 송신 | C-28의 일곱 조건 각각에서 전류 3,672줄과 온도 367줄을 확인했어. 마지막 두 블록만으로 온도 줄을 만들지 않았어. |
| 좌우 입력과 계산 | [12/08 저항 대입 기록 6개](../../../assets/logs/mvp_measurements/2026-12-08_e07_ntc/substitution_bench_summary_ko.md)에서 양쪽 모두 100 ms 평균 10개가 남은 495구간을 비교했어. 두 채널 모두 원본의 1초 평균과 차이가 0.01카운트 이내였어. 당시의 반올림된 평균으로 가능한 표본을 재구성했어. 당시 개별 원시 표본은 남아 있지 않아. |
| 오류 처리 | 기준 전압 오류, DMA 누락과 덮어쓰기, 시간 초과, USB 지연과 버퍼 부족을 모의했어. 오류 전후 표본을 합치거나 미전송 평균을 새 순번에 붙이지 않았어. 32비트 순번과 시각이 최댓값에서 0으로 돌아가도 처리했어. |

프로젝트 폴더에서 다음 명령으로 확인할 수 있어. 첫 줄의 `guide on temporary copy`는 입력 전 복사본 검사, `saved`는 저장한 두 구간을 확인한 검사야.

```bash
python3 -B 03_Firmware/tests/temperature_adc_c32/test_c32.py
```

[PC 판독기](../../../04_PC_Serial_Control/tools/export_temperature_adc.py)는 이후 USB 원본에 남은 전류 기록의 순번과 100 ms 간격, 기준 전압을 확인해. 온도 기록은 바로 앞 전류 기록과 순번·시각이 같아야 해. 중간 누락·중복·무효·시간 불일치가 있으면 해당 원인을 알리고 새 CSV 생성을 중단해. 원본과 기존 CSV를 덮어쓰지 않아.

```bash
python3 -B 04_PC_Serial_Control/tools/export_temperature_adc.py capture.bin temperature.csv
```

- `observed_blocks`가 10인 행이 비교 대상이야. 중간부터 녹화해 첫 평균의 근거가 부족하면 해당 행에는 관측한 블록 수와 카운트만 남겨. 완전한 구간이 하나 이상 필요해.
- 기본은 `raw_only`야. 실제로 잰 풀업 저항을 Ω 단위로 `--pc2-fixed-ohm` 또는 `--pc3-fixed-ohm`에 넣은 채널만 기존 명목 저항·온도표로 환산해. 분압 전원과 ADC 기준 전압의 비를 1로 가정해. 평균이 0 또는 4095면 `adc_rail`, 표의 0~100°C 범위를 벗어나면 `outside_rt_table`로 표시하고 그 채널의 온도를 비워 둬. 이 표시만으로 배선 상태를 확정할 수 없어.
- USB 기록까지 확인했어. 두 입력의 정확도는 미검증이야. J5·J6 저항 대입과 실제 NTC 측정은 이후 단계야.
