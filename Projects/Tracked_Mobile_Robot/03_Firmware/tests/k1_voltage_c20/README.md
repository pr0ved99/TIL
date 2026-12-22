# C-20 · STM32가 K1 전압 상태 전환을 USB에 기록하기

**[main.c](../../stm32_uart_mvp/Core/Src/main.c) 한 파일에서 아래 네 곳만 위에서부터 순서대로 입력해 줘.** 원본은 C-19 종료 시점의 `ff53a48f`야. 큰 행 번호부터 고치면 다음 교체 위치가 밀리지 않아. 네 곳을 모두 저장한 뒤 알려 줘. 지금은 빌드·다운로드·통전 없이 모터 B+선도 분리·절연 상태로 두면 돼.

## 어떤 문제가 해결되나

C-19에서는 사람이 디버거를 보고 상태 순서를 확인했어. USB에는 ADC 원시값이 남아서 PC가 같은 계산을 다시 했지. 이번엔 **STM32가 직접 판단한 상태와 이유가 언제 바뀌었는지**도 PC가 저장할 수 있게 해. 시험 중에 디버거를 계속 지켜볼 필요가 줄어들어.

| 순서 | 원본 위치 | 바뀌는 동작 |
|---|---|---|
| 1 | [1139~1142행](../../stm32_uart_mvp/Core/Src/main.c#L1139-L1142) | ADC 측정이 중단되면 기존 오류를 먼저 보내고 마지막 판정을 남겨. |
| 2 | [1129~1131행](../../stm32_uart_mvp/Core/Src/main.c#L1129-L1131) | 정상 블록의 기존 출력을 마친 뒤 변경된 판정을 보내. |
| 3 | [1049행](../../stm32_uart_mvp/Core/Src/main.c#L1049) | 새 계산 직전에 직전 판정을 복사해. |
| 4 | [478~480행](../../stm32_uart_mvp/Core/Src/main.c#L478-L480) | 두 판정을 비교해 USB 한 줄을 만드는 함수를 추가해. |

실행할 때는 ③에서 보관한 직전 판정과 이번 판정을 ②가 ④에 넘겨. ①은 측정이 중단될 때만 실행돼. `k1_voltage.c`, `k1_voltage.h`, ESP32, 모터 출력과 정지 조건은 그대로야.

## 1. `main()` · 측정 중단 시 마지막 판정 전송

**역할**　`main()`은 ADC 측정을 시작하고 블록을 처리해. 측정을 이어갈 수 없을 때는 타이머와 DMA를 멈추고 오류를 알리는 책임도 맡아.

**연결**　바로 위의 `k1_voltage_fault()`가 `k1_monitor.last`와 디버거 변수에 오류를 저장해. 여기서는 기존 `ADC_BLOCK,valid=0`을 먼저 보내고, 성공하면 ④의 함수에 마지막 판정을 넘겨. 이후 기존 `Error_Handler()`로 들어가.

**변경**　비교할 직전 값 대신 `NULL`을 넘겨서 마지막 판정을 한 번만 전송해. 시간 초과는 `STALE`, 그 밖의 측정 중단은 `INVALID`야. UART 자체가 끊기면 오류 줄도 빠질 수 있으므로 전송을 반복하지 않아.

**교체 범위**　[main.c 원본 1139~1142행](../../stm32_uart_mvp/Core/Src/main.c#L1139-L1142)에서 `int len = snprintf`로 시작하는 `ADC_BLOCK,valid=0` 줄부터 그 아래 `if`의 닫는 중괄호까지 교체해. 위의 `HAL_ADC_Stop_DMA()`와 아래의 `Error_Handler();`는 남겨 둬.

```c
  int len = snprintf(line, sizeof(line), "ADC_BLOCK,valid=0,reason=%s\r\n", fault);
  if (len > 0 && (size_t)len < sizeof(line) &&
      HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)len, 20U) == HAL_OK) {
    (void)k1_emit_change(NULL, &k1_monitor.last, line, sizeof(line));
  }
```

## 2. `main()` · 기존 블록 출력 뒤 전환 기록

**역할**　`main()`의 ADC 반복문은 100 ms마다 한 블록을 처리하고, 다음 블록의 누락과 시간 초과를 검사할 수 있게 순번과 시각을 기억해.

**연결**　`ENC`, `ADC_BLOCK`, 해당 주기의 `TEMP_AVG`와 `imu_boot_emit()` 처리가 끝나면 ③의 `previous`와 최신 `k1_monitor.last`를 ④에 넘겨. 기존 192바이트 버퍼 `line`을 재사용해.

**변경**　변경이 없거나 전송이 성공하면 다음 블록으로 넘어가. 줄 생성 또는 전송 실패는 `k1_uart`로 표시하고 기존 중단 처리 ①로 넘어가. 전압 판정 자체가 릴레이를 조작하지는 않아.

**교체 범위**　[main.c 원본 1129~1131행](../../stm32_uart_mvp/Core/Src/main.c#L1129-L1131)의 `imu_boot_emit(block);`부터 `last_ms = now_ms;`까지 세 줄을 교체해. 바로 아래 반복문을 닫는 중괄호는 남겨 둬.

```c
    imu_boot_emit(block);
    if (!k1_emit_change(&previous, &k1_monitor.last, line, sizeof(line))) {
      fault = "k1_uart";
      break;
    }
    last_block = block;
    last_ms = now_ms;
```

## 3. `main()` · 직전 판정 보관

**역할**　`main()`은 DMA 평균을 묶어 전압 계산에 넘기고 STM32의 이번 판정을 디버거에서도 볼 수 있게 저장해.

**연결**　`k1_voltage_begin()`이 첫 판정을 초기화해. 이후 `k1_voltage_update()`가 `k1_monitor.last`를 갱신하고 같은 결과를 반환해. ②가 새 결과를 직전 값과 비교할 수 있도록 현재 반복 안에서만 복사본을 보관해.

**변경**　계산 전의 구조체 값을 복사해야 해. 주소만 기억하면 함수 실행 뒤 두 변수가 같은 새 결과를 가리키게 돼. 기존 전압 계산은 그대로 한 번만 호출해.

**교체 범위**　[main.c 원본 1049행](../../stm32_uart_mvp/Core/Src/main.c#L1049)의 `s_k1_voltage = k1_voltage_update(...);` 한 줄을 아래 두 줄로 교체해. 위의 `k1_block` 초기화와 아래의 `static bool enc_started`는 남겨 둬.

```c
    const k1_voltage_report_t previous = k1_monitor.last;
    s_k1_voltage = k1_voltage_update(&k1_monitor, &k1_block, k1_cal);
```

## 4. `k1_emit_change()` · 상태와 이유를 비교해 한 줄 전송

**역할**　새 함수가 ADC 측정 모드에서만 두 판정을 비교하고, 필요한 경우 STM32의 진단 한 줄을 USART2로 보내. 성공 또는 생략은 `true`, 형식·길이·전송 오류는 `false`를 반환해.

**연결**　②가 직전·현재 판정을 주고, ①은 현재의 종료 판정만 줘. 상태 이름은 [k1_voltage.h의 열거형](../../stm32_uart_mvp/Core/Inc/k1_voltage.h#L8-L12)에 맞췄어. [PC 판독기](../../../04_PC_Serial_Control/tools/check_k1_events.py)는 같은 순번의 ADC 원시값과 이 줄을 대조해.

**변경**　순번이나 전압이 바뀌어도 상태와 이유가 같으면 전송을 생략해. 반대로 상태가 같아도 이유가 바뀌면 보내. 첫 블록은 초기 이유 `no_block`에서 바뀌므로 전송돼. 이유가 빈 문자열이면 화면과 CSV에 `-`로 표시해.

**교체 범위**　[main.c 원본 478~480행](../../stm32_uart_mvp/Core/Src/main.c#L478-L480)의 `#if TMR_ADC_BENCH_ENABLED`와 빈 줄, `static void imu_boot_emit(uint32_t block)` 선언까지 교체해. 바로 위 `imu_boot_save()` 닫는 중괄호와 아래 `imu_boot_emit()`의 여는 중괄호 및 본문은 남겨 둬. 아래 코드 마지막 줄은 기존 함수 선언이야.

```c
#if TMR_ADC_BENCH_ENABLED

static bool k1_emit_change(const k1_voltage_report_t *previous,
                           const k1_voltage_report_t *current,
                           char *line, size_t capacity)
{
  static const char *const names[] = {
    [K1_PENDING] = "PENDING",
    [K1_BOTH_LOW] = "BOTH_LOW",
    [K1_J7_ONLY] = "J7_ONLY",
    [K1_BOTH_HIGH] = "BOTH_HIGH",
    [K1_UNRESOLVED] = "UNRESOLVED",
    [K1_REVIEW] = "REVIEW",
    [K1_OUT_OF_RANGE] = "OUT_OF_RANGE",
    [K1_INVALID] = "INVALID",
    [K1_STALE] = "STALE"
  };
  unsigned state = (unsigned)current->state;
  if (state >= sizeof(names) / sizeof(names[0]) || names[state] == NULL) {
    return false;
  }
  if (previous != NULL && previous->state == current->state &&
      strcmp(previous->reason, current->reason) == 0) {
    return true;
  }

  int n = snprintf(line, capacity,
                   "K1_STATE,seq=%lu,ms=%lu,state=%s,reason=%s,j7_uv=%lu,j8_uv=%lu\r\n",
                   (unsigned long)current->seq, (unsigned long)current->board_ms,
                   names[state], current->reason[0] ? current->reason : "-",
                   (unsigned long)current->j7_uv, (unsigned long)current->j8_uv);
  return n > 0 && (size_t)n < capacity &&
         HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 20U) == HAL_OK;
}

static void imu_boot_emit(uint32_t block)
```

## 저장 후 어떻게 검증하나

아래는 [C-19 실측 원시값](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_k1_transition_194457.log)을 PC에서 재생할 때 기대하는 두 줄이야. 당시 보드가 전송한 USB 원본은 그대로 보존해.

```text
K1_STATE,seq=1143,ms=114803,state=PENDING,reason=BOTH_HIGH,j7_uv=12623288,j8_uv=12624171
K1_STATE,seq=1144,ms=114903,state=BOTH_HIGH,reason=-,j7_uv=12628218,j8_uv=12624390
```

- `seq`와 `ms`는 같은 ADC 블록의 순번과 보드 시각이야. 물리 스위치 조작 시각이나 비상정지 지연을 나타내지 않아. 환산 불가 때 `4294967295`는 전압을 알 수 없다는 표시야.
- 원시값 재생에서 2,274건의 상태·이유 변화를 따라 정확히 18줄이 나와야 해. 상태와 이유가 모두 같은 구간은 한 번만 보내. 전환 구간도 저장해.
- PC에서는 모의 ADC 반복문으로 기존 출력 순서와 오류 처리도 확인해. 실제 USB 통신 시간, 100 ms 간격 유지, 자이로 수신 영향은 STM32 빌드 후 별도로 확인해야 해.
- 다음 실측에서는 PC가 **전체 USB 원본**을 저장해야 해. ADC 전용 로그에는 새 줄이 빠지므로 전환 대조에 쓸 수 없어. STM32는 이 기록을 플래시에 보관하지 않아.

### PC 검증과 다음 실측의 구분

이 절의 명령은 내가 PC에서 실행해. 입력할 펌웨어 코드는 위의 네 블록이 전부야.

- PC 검사는 프로젝트 루트에서 실행해. 수정 전에는 문서의 네 블록을 임시 복사본에 넣어 검사하고, 저장한 뒤에는 실제 소스에 추가된 함수와 ADC 반복문을 추출해 검사해. 임시 복사본 통과와 실제 입력본 통과는 구분해 기록해.
- 실측 때는 USB 수신을 먼저 시작해서 각 기동의 ADC 1번부터 저장해. 판독기는 기동별로 상태를 초기화하고 C-17의 환산 계수와 같은 보드의 교정값을 사용해. PC 계산과 줄이 다르거나, 전환 줄 누락·중복, ADC 순번·시각 불연속, 측정 중단이 있으면 오류를 알려 줘. 원본은 보존해.
- CSV의 `run`은 파일 내 기동 순서, `source_line`은 USB 원본의 줄 번호야. CSV 일치는 기록 대조 결과만 의미해. 구동 가능 여부는 판단하지 않아.
- [USART2 설정](../../stm32_uart_mvp/Core/Src/usart.c#L66-L74)은 115200 bit/s, 8N1이야. 위 예시의 첫 줄은 줄바꿈을 포함해 90바이트라서 전송만 약 7.8 ms가 걸려. 매 블록에 같은 줄을 보내면 그만큼 자이로를 처리할 시간이 줄어들어. 상태·이유가 바뀔 때만 보내는 이유야.

```bash
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/k1_voltage_c17 03_Firmware/tests/k1_voltage_c20 04_PC_Serial_Control/tests
```

다음 명령은 C-20이 실제로 적용된 뒤 1호 기판의 USB 원본을 `capture.bin`으로 저장한 경우에만 사용해. 1508은 [이 NUCLEO에서 읽어 둔 VREFINT_CAL](../../../assets/logs/mvp_measurements/2026-11-24_e07_m01_pa4_vrefint/pa4_dmm_comparison.json)의 값이야.

```bash
python3 -B 04_PC_Serial_Control/tools/check_k1_events.py capture.bin --vrefint-cal 1508 > k1_events.csv
```
