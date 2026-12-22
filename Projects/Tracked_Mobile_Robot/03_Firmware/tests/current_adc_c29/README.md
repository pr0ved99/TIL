# C-29 · 좌우 전류 센서의 출력 전압을 USB로 기록하기

**2026-12-23 진행 상태**　STM32 `8709c958`에 아래 세 구간을 반영했고 사용자가 빌드와 다운로드를 마쳤어. [USB 실측 결과](#c29-usb)에서 수신 범위와 남은 점검을 볼 수 있어. 아래 교체 안내는 변경 전 원본 기준이야. 이미 반영했다면 다시 입력할 필요 없어.

| 순서 | 원본에서 찾을 곳 | 바뀌는 동작 |
|---|---|---|
| 1 | [k1_runtime.inc 113~135행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L113-L135) | 전압과 같은 시점의 좌우 ADC 값을 평균 내. |
| 2 | [k1_runtime.inc 77행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L77) | 마지막 평균값을 보관하고 USB 기록 한 줄을 만들어. |
| 3 | [main.c 778~793행](../../stm32_uart_mvp/Core/Src/main.c#L778-L793) | 기존 USB 진단 사이에 새 기록을 전송해. |

실행할 때는 `main()`이 `k1_service_poll()`로 수집하고, `link_diagnostics_process()`가 USB 송신기를 쓸 수 있을 때 `current_adc_take()`를 호출해. [ADC1 순서](../../stm32_uart_mvp/Core/Src/adc.c#L65-L126)는 그대로야. 쉴드 **J3 → TP3 → PC0**이 왼쪽, **J4 → TP4 → PC1**이 오른쪽이야. 차체 만능기판의 `J3_AUX5V`와 쉴드 J3는 서로 다른 커넥터야.

## 1. `k1_service_poll()` · 같은 100 ms 구간에서 좌우 200개씩 평균 내기

**역할**　이 함수는 ADC가 채운 DMA 버퍼 절반을 검사하고, 같은 시간에 수집한 표본으로 K1 전단과 후단의 상태를 갱신해.

**연결**　`main()`이 반복해서 호출해. `k1_completion()`이 정한 버퍼에서 PA4·PB0·VREFINT와 PC0·PC1을 읽어. `k1_voltage_update()`와 `uart_mvp_queue_k1()`은 기존 전압 판정을 담당하고, 아래 ②의 `s_current_adc`가 좌우 센서 평균과 기준값을 보관해.

**변경**　기존 반복문에서 PC0·PC1도 더해. `k1_mean_x100()`은 200개 표본의 평균을 100배 한 정수로 만들어. 예를 들어 204892는 2048.92카운트야. 읽는 도중 DMA가 버퍼를 덮어쓰면 합계를 버리고 기존 수집 중단 경로로 들어가. 원래 오류 검사 두 개를 모두 남겨야 해.

**교체 범위**　[k1_runtime.inc 원본 113~135행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L113-L135)의 `uint32_t up = 0U`로 시작하는 줄부터 `uart_mvp_queue_k1(&s_k1_monitor.last);`까지 포함해 교체해. 위쪽의 첫 번째 `k1_half_readable(done)` 검사와 바로 아래 `s_k1_last_seq = done.seq;`부터는 유지해.

```c
  uint32_t up = 0U, down = 0U, ref = 0U;
  uint32_t left = 0U, right = 0U;
  uint32_t start = done.half * ADC_BENCH_HALF_SAMPLES;
  for (uint32_t i = start; i < start + ADC_BENCH_HALF_SAMPLES; i += ADC_BENCH_CHANNELS) {
    up += s_adc_dma_raw[i + ADC_SLOT_PA4];
    ref += s_adc_dma_raw[i + ADC_SLOT_VREFINT];
    down += s_adc_dma_raw[i + ADC_SLOT_PB0];
    left += s_adc_dma_raw[i + ADC_SLOT_PC0];
    right += s_adc_dma_raw[i + ADC_SLOT_PC1];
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
```

## 2. `current_adc_take()` · 새 블록을 한 번만 문자열로 만들기

**역할**　새 함수가 PC로 보낼 진단 한 줄을 만들어. 반환값은 문자열 길이야. 새로 보낼 값이 없으면 0을 반환해.

**연결**　③의 `link_diagnostics_process()`가 송신 버퍼와 오류 카운터를 넘겨. ①의 평균과 `s_k1_monitor.last`의 순번·측정 시각을 함께 읽어. 두 자료는 같은 메인 루프에서만 갱신되고 DMA 인터럽트는 완료 정보만 남겨.

**변경**　USB가 바쁠 때는 가장 최근 한 블록만 보관해. 보내지 못한 이전 블록 수는 `usb_err`에 더해. `taken`은 이미 꺼낸 블록 수, `stop_sent`는 수집 중단 기록을 한 번만 꺼내기 위한 표시야. 기준값 오류나 수집 중단이 발생하면 이전 측정값을 빼고 사유를 보내. `valid=1`은 ADC 블록의 유효성만 나타내며 센서 연결이나 영점은 따로 검증해야 해.

**교체 범위**　[k1_runtime.inc 원본 77행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L77)의 `static void k1_service_poll(void)` **한 줄만** 아래 전체로 교체해. 위의 `k1_mean_x100()`과 아래의 여는 중괄호 `{` 및 본문은 그대로 둬. 코드 마지막 줄에 원래 함수 선언이 다시 들어 있어.

```c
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
  return snprintf(line, size,
      "CURRENT_ADC,seq=%lu,ms=%lu,pc0_x100=%lu,pc1_x100=%lu,"
      "vrefint_x100=%lu,cal=%u,valid=1\r\n",
      (unsigned long)r->seq, (unsigned long)r->board_ms,
      (unsigned long)s_current_adc.pc0_x100, (unsigned long)s_current_adc.pc1_x100,
      (unsigned long)s_current_adc.vrefint_x100, (unsigned)s_k1_cal);
}

static void k1_service_poll(void)
```

## 3. `link_diagnostics_process()` · 기존 USB 기록과 함께 전송하기

**역할**　이 함수는 ST-LINK USB로 나갈 USART2 데이터를 선택하고 인터럽트 송신을 시작해. 송신이 끝날 때까지 메인 루프는 다른 일을 계속해.

**연결**　`main()`에서 ① 다음에 호출돼. 함수 앞부분이 UART 사용 중인지 확인하고 자이로 대기열을 먼저 처리해. 아래 구간이 엔코더와 진단을 먼저 선택하고, 그 차례가 아니면 ②에서 줄을 받아 `HAL_UART_Transmit_IT()`로 넘겨.

**변경**　기존 `ENC`와 `SENSOR_LINK`의 내용은 유지해. 전류 센서 기록도 같은 224바이트 정적 버퍼와 송신 오류 처리를 사용해. USART1으로 가는 K1 전압, ESP32 화면, 모터 출력 차단과 명령 거부 조건은 그대로야.

**교체 범위**　[main.c 원본 778~793행](../../stm32_uart_mvp/Core/Src/main.c#L778-L793)의 `if (now - last_enc_ms >= 100U) {`부터 그 조건문을 닫는 두 칸 들여쓴 `}`까지 교체해. 앞의 `imu` 선택과 원본 794행의 **함수를 닫는** `}`, 그 아래 `#endif`는 유지해.

```c
  int n;
  if (now - last_enc_ms >= 100U) {
    last_enc_ms = now;
    uint32_t raw3 = __HAL_TIM_GET_COUNTER(&htim3);
    uint32_t raw5 = __HAL_TIM_GET_COUNTER(&htim5);
    n = snprintf(line, sizeof line,
        "ENC,seq=%lu,t_ms=%lu,tim3=%lu,tim5=%lu\r\n"
        "SENSOR_LINK,poll_max_ms=%lu,enc_max_ms=%lu,gyro_n=%lu,imu=%s,usb_err=%lu\r\n",
        (unsigned long)++seq, (unsigned long)now,
        (unsigned long)raw3, (unsigned long)raw5,
        (unsigned long)link_poll_max_ms, (unsigned long)link_enc_max_ms,
        (unsigned long)link_gyro_count, imu, (unsigned long)link_usb_errors);
  } else {
#if TMR_K1_RUNTIME_ENABLED
    n = current_adc_take(line, sizeof line, &link_usb_errors);
    if (n == 0) return;
#else
    return;
#endif
  }
  if (n <= 0 || (size_t)n >= sizeof line ||
      HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
    ++link_usb_errors;
  }
```

## 입력 후 확인할 내용

[main.h의 기존 설정](../../stm32_uart_mvp/Core/Inc/main.h#L89-L94)은 유지해. 이 단계에서는 STM32만 빌드해. ESP32 소스와 센서 배선은 그대로 둬.

**새 USB 기록 예시**　아래 숫자는 형식을 보여 주는 모의 입력이야. `seq`와 `ms`는 같은 ADC 블록의 K1 순번과 완료 시각이야. `ENC` 줄의 순번은 별도야.

```text
CURRENT_ADC,seq=7,ms=700,pc0_x100=204750,pc1_x100=202500,vrefint_x100=150800,cal=1508,valid=1
```

- [PC 판독기](../../../04_PC_Serial_Control/tools/export_current_adc.py)는 해당 보드의 교정값 `cal`과 같은 블록에서 측정한 VREFINT 평균을 사용해. VDDA는 `3.30 V × cal ÷ VREFINT 평균 카운트`, 센서 핀 전압은 `VDDA × 해당 핀 평균 카운트 ÷ 4095`로 계산해. USB에 개별 200개 표본은 남지 않아.
- 기본 CSV에는 두 핀의 평균 카운트와 전압이 기록돼. [지난 영점 기록](../../../assets/logs/mvp_measurements/2026-12-08_e07_current_zero/capture_index.csv)에서 1번 PC0은 1.658783 V, 2번 PC1은 1.659583 V였어. 1번의 최초 파일명에는 PC0이 있지만 실제 연결은 PC1이어서 PC0 재확인 값을 골랐어. 두 수치는 이번 쉴드와 비교할 자료야.
- 새 쉴드에서 각각 영점을 측정한 뒤에만 해당 값을 `--pc0-zero-v` 또는 `--pc1-zero-v`로 지정해. 그때만 [기존 환산식](../../../04_PC_Serial_Control/tools/export_adc_blocks.py)의 공칭 0.044 V/A를 적용해 전류 추정값을 추가해. 채널의 물리적 방향, 영점, 오차는 C-30·31에서 따로 검증할 예정이야. 이 기록은 순간 피크나 과전류 차단용으로 쓰지 않아.
- 기준 전압 오류, 끊긴 전류 기록, 순번 누락·중복, 100 ms 간격 불일치가 감지되면 판독기는 문제가 있는 행을 알리고 CSV 생성을 중단해. 원본은 유지해. 기록 중간부터 수신할 수 있어 첫 순번이 1이라는 보장은 없어. 전류 줄만 검사하므로 다른 진단 줄 누락과 마지막 정상 줄 뒤의 수신 중단은 별도로 확인해.

## PC 검증 결과와 실물 확인 범위

2026-12-23에 [안내서 코드 검사](test_c29.py)가 **임시 복사본**에서 세 구간을 교체했어. PC 컴파일러와 [모의 DMA·USB](host.c)를 사용했어. 이 과정에서 보드용 프로젝트 파일은 바꾸지 않았어.

- 12월 8일 [영점 7건](../../../assets/logs/mvp_measurements/2026-12-08_e07_current_zero/)과 [부하 4건](../../../assets/logs/mvp_measurements/2026-12-08_e07_current_dc/)의 저장 평균을 재현했어. 3,805개 블록 모두 PC0·PC1·VREFINT 카운트와 VDDA·센서 핀 전압이 당시 CSV와 일치했어. 이전 파일에서 한 핀만 연결된 경우에도 두 ADC 열의 계산만 비교했어.
- 안내서로 검사한 185건에 문자열 보존 검사를 추가했어. 사용자 저장본으로 C-29 35건을 포함해 C-17·20·23·24·25·28과 PC 판독기 검사 총 186건이 통과했어. 전압 판정과 브라우저 표시, 구동 거부, DMA 오류와 시간 초과, USB 전송 중 버퍼 유지, 순번 순환을 확인했어. 아래는 프로젝트 폴더에서 C-29만 검사하는 명령이야.

```sh
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/current_adc_c29
```

[USART2 115,200 baud, 8N1](../../stm32_uart_mvp/Core/Src/usart.c#L72-L80)에서 정상 형식 한 줄은 최대 111바이트야. 선로에서 약 9.64 ms가 걸려. [기존 통합 기준](../../../docs/verification/51c_RevA3_K1_Drive_Integration_ko.md)으로 진단 지연과 누락을 확인했어.

<a id="c29-usb"></a>

## 2026-12-23 · C-29 USB 실측

사용자가 STM32 다운로드 성공과 USB 분리를 보고했어. [USB 원본](../../../assets/logs/pcb_design/2026-12-22_first_board/current_c29/raw.bin)은 이전 펌웨어 구간과 다운로드 때의 재기동도 포함해. 마지막 자체 검사인 316행부터 새 기동으로 구분했고, [판독 CSV](../../../assets/logs/pcb_design/2026-12-22_first_board/current_c29/current.csv)의 첫 블록은 원본 321행이야.

| 확인 항목 | 관측값 | 판정 범위 |
|---|---|---|
| STM32 USB | `CURRENT_ADC` 순번 1~709, 보드 시각 632~71,432 ms, 간격 100 ms | 전부 유효, 누락·중복 없음 |
| STM32 진단 | 710건, 폴링 최대 1 ms, 엔코더 갱신 최대 5 ms, `usb_err=0` | 모두 20 ms 이내. 자이로는 `reset_tx_fail`로 표본 0건이라 자이로 송신이 겹치는 조건은 미확인 |
| 정지 관측 | 엔코더 710건 변화 없음. 유효 K1 응답에서 `ESTOP_ACTIVE`, 좌우 PWM·CPS 모두 0 | 구동 명령이나 부하 시험은 진행하지 않았어. |
| ESP32 K1 | 유효 621건 중 첫 응답 `PENDING`, 이후 620건 `BOTH_LOW` | 중복 포함 621건 모두 USB 순번·보드 시각 일치. 서로 다른 순번은 612개야. |

[상태 응답](../../../assets/logs/pcb_design/2026-12-22_first_board/current_c29/status.jsonl)에서 00시 46분 59.073초와 00시 47분 08.688초 사이에 9.615초 공백이 있어. 그 전후에 ESP32 기동 ID가 바뀌었고 K1 순번은 156에서 252로 건너뛰었어. [조회 기록](../../../assets/logs/pcb_design/2026-12-22_first_board/current_c29/wifi.log)에 시간 초과가 남았어. 이 구간도 STM32 USB 순번은 연속이야. ESP32 재기동 원인과 화면 연속성은 미확인이야.

**센서 영점**　PC0·PC1의 평균 핀 전압은 0.592528 V와 0.696635 V였어. 이번 시험에서는 센서 연결과 무전류 조건을 검증하지 않았어. 이 값은 영점으로 사용하지 않고, 전류 환산은 C-30에서 각 센서의 무전류 기준을 확보한 뒤 진행해.

**재검사**　프로젝트 폴더에서 아래 명령으로 저장한 자료만 읽어. [검사 코드](../../../assets/logs/pcb_design/2026-12-22_first_board/current_c29/check_capture.py)는 USB 원본에서 CSV를 다시 만들어 비교하고 K1의 순번과 측정 시각을 대조해. 같은 폴더에 USB 행별 수신 시각(`rx.time`), 읽기 단위별 시각과 바이트 수(`reads.time`), [USB 연결·분리 기록](../../../assets/logs/pcb_design/2026-12-22_first_board/current_c29/usb_events.txt)도 있어.

```sh
python3 -B assets/logs/pcb_design/2026-12-22_first_board/current_c29/check_capture.py
```
