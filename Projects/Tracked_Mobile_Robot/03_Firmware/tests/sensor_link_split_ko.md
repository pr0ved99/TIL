# SENSOR-LINK-06 · STM32 주행 차단과 자이로 송신 분리

**사용자 저장 및 PC 검사 완료**　[05 정지 시험](../../assets/logs/sensor_design/2026-12-13_sensor_link_05/README.md)의 STM32 소스 기준. ESP32와 배선은 그대로 둔다. S0 잠금, S1 OFF, S2 미조작, LiPo 분리, 두 보드 USB 허브 유지. 아래 1~14는 편집 전 행 번호를 사용한 이력이다. 다시 입력할 필요 없다.

| 설정 | 이번 값 | 담당하는 일 |
| --- | --- | --- |
| `TMR_SENSOR_LINK_BENCH_ENABLED` | **1U 유지** | 모터 초기화 생략과 주행 명령 거부. 기존 차단 조건과 이름을 보존한다 |
| `TMR_GYRO_STREAM_ENABLED` | **1U** | BNO085 기동, I²C 수신과 ESP32용 USART1 자이로 송신 |
| `TMR_LINK_DIAGNOSTICS_ENABLED` | **1U** | 주기 측정과 실행 중 USART2 진단 출력. 기동 메시지는 기존대로 유지한다 |

```text
엔코더 → TEL ──────────────────┐
BNO085 → 각속도 한 줄 ┬→ 최신 1개 ┴→ USART1 → ESP32 → Wi-Fi
                      └→ 순서대로 최대 27개 → USART2 → ST-LINK USB
```

### USB가 밀리면 어떻게 될까?

| 경로 | 기다리는 데이터 | 바쁠 때 처리 |
| --- | --- | --- |
| USART1 · ESP32 | 대기 중인 자이로 최신 한 줄 | 응답 → TEL → 자이로 순서로 송신. 기존처럼 자이로 대기 시간이 50 ms를 넘으면 폐기 |
| USART2 · USB | 먼저 들어온 순서대로 최대 27줄 | 가득 차면 가장 오래된 대기 표본을 버리고 `usb_err` 증가. USB 송신 시작 실패도 이 카운터에 기록 |

기존 코드에서는 USB가 바쁘면 ESP32로 보낼 자이로 처리도 기다렸다. 이번에는 ESP32 송신 버퍼로 먼저 복사한다. USB 송신 중인 메모리와 대기 중인 메모리도 분리한다.

**왜 27줄일까?** 276바이트 패킷에서 헤더 4바이트를 빼면 10바이트 보고서가 최대 27개 들어간다. [기동 로그](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/README.md)에는 한 시각에 18개가 있었다. 자이로와 진단이 모두 켜졌을 때 대기열 배열은 약 3 KiB다. 실제 RAM 여유는 CubeIDE 빌드 결과에서 확인한다.

## 입력 순서

| 번호 | 파일 | 원본 행 번호 |
| --- | --- | --- |
| 1 | `Inc/main.h` | 88 |
| 2 | `Inc/uart_mvp_protocol.h` | 13 |
| 3~5 | `Src/uart_mvp_protocol.c` | 1178 → 372 → 273 |
| 6~14 | `Src/main.c` | 1113~1119 → 1090 → 738 → 607~695 → 553 → 482~483 → 401 → 49~55 → 33 |

아래 번호대로 교체하면 앞선 편집 때문에 다음 행 번호가 밀리지 않는다. 단일 행은 해당 줄 전체만 교체한다. 각 제목을 누르면 원본 파일이 열린다. **전체 검색 치환은 하지 않는다.** `main.c` 1023행과 `uart_mvp_protocol.c` 945행은 기존 주행 차단을 유지한다.

### 1. [Inc/main.h 88행](../stm32_uart_mvp/Core/Inc/main.h#L88)

`USER CODE BEGIN Private defines` 아래 기존 설정 한 줄을 아래로 교체한다. 기존 이름은 주행 차단에만 남긴다.

```c
/* Drive inhibit only. Keep both existing protection paths active. */
#define TMR_SENSOR_LINK_BENCH_ENABLED 1U
#define TMR_GYRO_STREAM_ENABLED        1U  /* BNO085 to ESP32 over USART1. */
#define TMR_LINK_DIAGNOSTICS_ENABLED   1U  /* Timing and runtime USB traces. */

#if !defined(TMR_SENSOR_LINK_BENCH_ENABLED) || !defined(TMR_GYRO_STREAM_ENABLED) || \
    !defined(TMR_LINK_DIAGNOSTICS_ENABLED)
#error "Missing sensor link setting"
#endif
```

### 2. [Inc/uart_mvp_protocol.h 13행](../stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h#L13)

`uart_mvp_queue_gyro()` 선언 바로 위 조건이다.

```c
#if TMR_GYRO_STREAM_ENABLED
```

### 3. [Src/uart_mvp_protocol.c 1178행](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1178)

`uart_mvp_init()`에서 `s_tx_gyro_len = 0U;` 바로 위 조건이다.

```c
#if TMR_GYRO_STREAM_ENABLED
```

### 4. [Src/uart_mvp_protocol.c 372행](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L372)

`uart_tx_poll()`에서 `else if (s_tx_gyro_len != 0U)` 바로 위다. **945행의 명령 차단은 그대로 둔다.**

```c
#if TMR_GYRO_STREAM_ENABLED
```

### 5. [Src/uart_mvp_protocol.c 273행](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L273)

`static uint8_t s_tx_gyro[112];` 바로 위다. 버퍼와 복사 함수가 함께 포함된다.

```c
#if TMR_GYRO_STREAM_ENABLED
```

### 6. [Src/main.c 1113~1119행](../stm32_uart_mvp/Core/Src/main.c#L1113-L1119)

`while (1)` 안의 `motor_output_pin_test_process();` 다음부터 기존 `link_sensor_process()` 아래의 `#endif`까지다. 엔코더 갱신과 UART 처리는 항상 유지한다.

```c
#if TMR_LINK_DIAGNOSTICS_ENABLED
    link_measure_gaps();
#endif
    uart_mvp_process();
#if TMR_GYRO_STREAM_ENABLED
    link_sensor_process(&gyro_last_report_ms);
#endif
#if TMR_LINK_DIAGNOSTICS_ENABLED
    link_diagnostics_process();
#endif
```

### 7. [Src/main.c 1090행](../stm32_uart_mvp/Core/Src/main.c#L1090)

`if (gyro_stream_enabled)` 직전의 I²C 인터럽트 활성화 조건이다. **1023행의 모터 초기화 차단은 그대로 둔다.**

```c
#if TMR_GYRO_STREAM_ENABLED
```

### 8. [Src/main.c 738행](../stm32_uart_mvp/Core/Src/main.c#L738)

`USER CODE BEGIN 2` 다음, `char imu_line[96];` 직전이다. 별도 ADC 벤치의 기존 기동 경로를 보존한다.

```c
#if TMR_ADC_BENCH_ENABLED || TMR_GYRO_STREAM_ENABLED
```

### 9. [Src/main.c 607~695행](../stm32_uart_mvp/Core/Src/main.c#L607-L695)

`imu_poll_gyro()` 안의 `static char line[112];`부터 `USER CODE END 0` 직전 마지막 `#endif`까지 교체한다. 603~606행의 보고서 형식 검사는 유지한다.

```c
    static char line[112];
    int n = snprintf(line, sizeof line,
                     "IMU_GYRO,rx_ms=%lu,seq=%u,x_mrad_s=%ld,y_mrad_s=%ld,z_mrad_s=%ld\r\n",
                     (unsigned long)rx_ms, (unsigned)report[1],
                     imu_gyro_mrad_s(report + 4), imu_gyro_mrad_s(report + 6),
                     imu_gyro_mrad_s(report + 8));
    if (n <= 0 || (size_t)n >= sizeof line) {
      return "uart_format";
    }
#if TMR_GYRO_STREAM_ENABLED
    uart_mvp_queue_gyro(line, (uint16_t)n, rx_ms);
#if TMR_LINK_DIAGNOSTICS_ENABLED
    _Static_assert(sizeof line <= sizeof link_usb_gyro[0].data, "USB slot too small");
    ++link_gyro_count;
    if (link_usb_count == LINK_USB_DEPTH) {
      link_usb_head = (link_usb_head + 1U) % LINK_USB_DEPTH;
      --link_usb_count;
      ++link_usb_errors;
    }
    unsigned tail = (link_usb_head + link_usb_count) % LINK_USB_DEPTH;
    memcpy(link_usb_gyro[tail].data, line, (size_t)n);
    link_usb_gyro[tail].length = (uint16_t)n;
    ++link_usb_count;
#endif
#else
    if (HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 15U) != HAL_OK) {
      return "uart_write";
    }
#endif
    imu_boot_save("first_gyro", rx_ms, report, 10U, true);
    cursor += 10U;
    *last_report_ms = rx_ms;
    break;
  }
  return NULL;
}
#endif

#if TMR_GYRO_STREAM_ENABLED
static const char *link_error;

static void link_sensor_process(uint32_t *last_gyro)
{
  if (!link_error) {
    link_error = imu_poll_gyro(last_gyro);
    if (!link_error && HAL_GetTick() - *last_gyro >= 1000U) {
      link_error = "no_report_1s";
    }
    if (link_error) {
      HAL_NVIC_DisableIRQ(I2C1_EV_IRQn);
      HAL_NVIC_DisableIRQ(I2C1_ER_IRQn);
    }
  }
}
#endif

#if TMR_LINK_DIAGNOSTICS_ENABLED
static uint32_t link_poll_max_ms, link_enc_max_ms;

static void link_measure_gaps(void)
{
  static bool started;
  static uint32_t last_poll, last_enc;
  uint32_t now = HAL_GetTick();
  if (started) {
    uint32_t poll_gap = now - last_poll;
    uint32_t enc_gap = s_encoder_last_publish_ms - last_enc;
    if (poll_gap > link_poll_max_ms) link_poll_max_ms = poll_gap;
    if (enc_gap > link_enc_max_ms) link_enc_max_ms = enc_gap;
  }
  started = true;
  last_poll = now;
  last_enc = s_encoder_last_publish_ms;
}

static void link_diagnostics_process(void)
{
  static char line[224];
  static uint32_t last_enc_ms, seq;
  uint32_t now = HAL_GetTick();
  if (HAL_UART_GetState(&huart2) != HAL_UART_STATE_READY) {
    return;
  }

#if TMR_GYRO_STREAM_ENABLED
  if (link_usb_count != 0U) {
    uint16_t length = link_usb_gyro[link_usb_head].length;
    memcpy(line, link_usb_gyro[link_usb_head].data, length);
    link_usb_head = (link_usb_head + 1U) % LINK_USB_DEPTH;
    --link_usb_count;
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, length) != HAL_OK) {
      ++link_usb_errors;
    }
    return;
  }
  const char *imu = link_error ? link_error : (link_gyro_count ? "OK" : "WAIT");
#else
  const char *imu = "OFF";
#endif

  if (now - last_enc_ms >= 100U) {
    last_enc_ms = now;
    uint32_t raw3 = __HAL_TIM_GET_COUNTER(&htim3);
    uint32_t raw5 = __HAL_TIM_GET_COUNTER(&htim5);
    int n = snprintf(line, sizeof line,
        "ENC,seq=%lu,t_ms=%lu,tim3=%lu,tim5=%lu\r\n"
        "SENSOR_LINK,poll_max_ms=%lu,enc_max_ms=%lu,gyro_n=%lu,imu=%s,usb_err=%lu\r\n",
        (unsigned long)++seq, (unsigned long)now,
        (unsigned long)raw3, (unsigned long)raw5,
        (unsigned long)link_poll_max_ms, (unsigned long)link_enc_max_ms,
        (unsigned long)link_gyro_count, imu, (unsigned long)link_usb_errors);
    if (n <= 0 || (size_t)n >= sizeof line ||
        HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
      ++link_usb_errors;
    }
  }
}
#endif
```

### 10. [Src/main.c 553행](../stm32_uart_mvp/Core/Src/main.c#L553)

`imu_poll_gyro()` 안에서 `uint16_t length = 0U;` 직전이다. 비동기 I²C 수신을 선택한다.

```c
#if TMR_GYRO_STREAM_ENABLED
```

### 11. [Src/main.c 482~483행](../stm32_uart_mvp/Core/Src/main.c#L482-L483)

`imu_boot_emit()` 아래의 `#else`와 기존 `static uint32_t link_gyro_count;`를 두 줄 모두 선택해 아래 한 줄로 교체한다. 카운터는 12번에서 진단 영역으로 옮긴다.

```c
#else
```

### 12. [Src/main.c 401행](../stm32_uart_mvp/Core/Src/main.c#L401)

`imu_packet_length()` 바로 위의 전처리 한 줄을 아래 전체로 교체한다.

```c
#if TMR_LINK_DIAGNOSTICS_ENABLED
static uint32_t link_gyro_count, link_usb_errors;
#if TMR_GYRO_STREAM_ENABLED
enum { LINK_USB_DEPTH = 27 };
static struct {
  uint8_t data[112];
  uint16_t length;
} link_usb_gyro[LINK_USB_DEPTH];
static unsigned link_usb_head, link_usb_count;
#endif
#endif

#if TMR_ADC_BENCH_ENABLED || TMR_GYRO_STREAM_ENABLED
```

### 13. [Src/main.c 49~55행](../stm32_uart_mvp/Core/Src/main.c#L49-L55)

`USER CODE BEGIN PD` 안에서 기존 `#ifndef TMR_SENSOR_LINK_BENCH_ENABLED`부터 두 번째 `#endif`까지 교체한다. 알 수 없는 이름을 전처리기가 0으로 간주해도 C 컴파일에서 잘못된 설정을 잡도록 한다.

```c
_Static_assert(TMR_SENSOR_LINK_BENCH_ENABLED == 0U || TMR_SENSOR_LINK_BENCH_ENABLED == 1U,
               "Invalid drive inhibit setting");
_Static_assert(TMR_GYRO_STREAM_ENABLED == 0U || TMR_GYRO_STREAM_ENABLED == 1U,
               "Invalid gyro stream setting");
_Static_assert(TMR_LINK_DIAGNOSTICS_ENABLED == 0U || TMR_LINK_DIAGNOSTICS_ENABLED == 1U,
               "Invalid link diagnostic setting");

#if (TMR_SENSOR_LINK_BENCH_ENABLED || TMR_GYRO_STREAM_ENABLED || TMR_LINK_DIAGNOSTICS_ENABLED) && \
    (TMR_ADC_BENCH_ENABLED || MOTOR_OUTPUT_PIN_TEST_ENABLED || MOTOR_FAULT_INJECTION_TEST_ENABLED)
#error "Sensor link requires ADC and motor tests off"
#endif
```

### 14. [Src/main.c 33행](../stm32_uart_mvp/Core/Src/main.c#L33)

`USER CODE BEGIN Includes` 안의 `#include <stdio.h>` 한 줄을 두 줄로 교체한다. `memcpy()`의 선언이 필요하다.

```c
#include <stdio.h>
#include <string.h>
```

## 저장 후 확인할 지점

| 상황 | 통과 기준 |
| --- | --- |
| 주행 차단 유지 | 모터 PWM 시작 호출 0회. ARM·CMD 거절. 비상정지 상태와 명령 타임아웃 처리 유지 |
| 진단만 껐을 때 | 실행 중 USB 진단 0건. ESP32 방향 TEL과 자이로 출력 유지 |
| USB가 밀릴 때 | 송신 중인 USB 버퍼 불변. ESP32로는 새 자이로가 계속 감 |
| 자이로만 껐을 때 | ESP32 방향 자이로 0건, TEL 유지. 진단이 켜져 있으면 `imu=OFF` |
| IMU 고장 | I²C 읽기를 시작하고 50 ms가 지나도록 끝나지 않거나 1초간 새 보고가 없으면 자이로 수신 중단. TEL·명령 차단 유지 |
| 전원 및 주행 | 이번 편집과 PC 시험에서 실물 동작은 미확인. 설정을 바꿔 보는 실험은 PC 복사본에서만 진행 |

이전과 같은 무구동 설정으로 실제 저장본을 검사한 뒤 사용자가 CubeIDE에서 빌드한다. 실물 검증은 별도 단계다. [검사 코드](test_sensor_link_split.py)

[후보와 저장본의 PC 검사 결과](../../assets/logs/sensor_design/2026-12-13_sensor_link_06/README.md)
