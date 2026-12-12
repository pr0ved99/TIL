# STM32 무구동 UART·엔코더·BNO085 동시 시험

2026-12-12 입력안 · 2026-12-13 SENSOR-LINK-01 정지 상태 USB 연속 수신 통과

최종 목표는 Wi-Fi로 조종하면서 ROS 2에서 차체의 이동량과 회전 속도를 받아 LiDAR 지도를 그리는 거야. 이번에는 STM32가 센서 데이터를 수집하는 동안에도 제때 UART를 처리하는지 확인했어. 아래 14개 구간은 이미 반영된 입력 기록이야. ESP32는 `C1_COMBINED_STM_UART 0`인 MONITOR 상태이고 이번 STM32 펌웨어는 구동을 차단해.

**[실측과 원본](../../assets/logs/sensor_design/2026-12-13_sensor_link_01/README.md)** · 포트를 연 뒤 2~37초 구간에 엔코더와 자이로가 각각 350개씩 수신됐고 순번 누락은 없었어. UART 처리 함수 진입 간격은 최대 1 ms, 엔코더 내부 갱신 간격은 최대 5 ms였어. 기동 직후 같은 시각으로 들어온 자이로 표본과 USB 포트를 다시 열 때의 오래된 데이터·불완전한 줄은 따로 기록했어. ESP32의 실제 USART1 수신은 후속 시험이야.

## 동작을 먼저 살펴보자

1. **기동** · 기존 ADC 시험 루프는 계속 그 안에서 실행되므로 아래쪽 UART 루프까지 도달하지 않아. ADC 시험만 끄고 BNO085의 기동 확인과 100 ms 간격 자이로 요청을 그대로 사용해. 이때는 아직 명령 수신을 시작하기 전이야. TIM3·TIM5 엔코더를 시작하고 자체 시험이 성공하면 USART1 수신을 시작해.
2. **구동 차단** · TIM4 초기 설정은 유지하고 PWM을 시작하는 `motor_output_init()`은 건너뛰어. 기존 비상 정지와 송신 오류 처리를 거친 뒤 `PING`과 `DISARM`만 허용해. `ARM`·일반 및 거리 `CMD`·`ESTOP_RESET`은 실행되지 않아. S0가 걸려 있으면 `FAULT`와 `ESTOP_ACTIVE`가 보일 수 있어. 비상 정지 해제는 이 단계에 필요 없어.
3. **주기 처리** · 엔코더 누적값은 5 ms마다, 속도와 USART1의 기존 `TEL`은 100 ms마다 갱신해. USB에는 ROS 2 [기존 수신기](../../05_ROS2_Integration/bench/encoder_odom/live_odom.py)의 `ENC` 원시 카운터와 `IMU_GYRO`를 유지해. 왼쪽 부호는 USB 경로에서 PC가 한 번, TEL 경로에서 STM32가 한 번 보정해. 이번 단계에서 자이로는 USB로만 나가. ESP32의 수신과 Wi-Fi 전달은 다음 단계야.
4. **I²C 읽기** · 기존 본문 읽기 제한은 35 ms야. 100 kHz에서 276바이트의 데이터와 ACK 비트에만 약 24.84 ms가 걸릴 수 있어. [거리 제어](../stm32_uart_mvp/Core/Inc/distance_move.h)의 표본 나이와 처리 간격 한계는 각각 20 ms야. 실제 자이로 패킷은 더 짧을 수 있고 이 계산값은 실측 지연과 달라. 그래서 기동 뒤에는 헤더 요청 → 헤더 확인 → 본문 요청 → 본문 확인으로 나누고, 전송 중엔 바로 UART 루프로 돌아가. 기존 패킷 검사와 Q9 변환은 공유해.
5. **인터럽트 처리** · I²C1 이벤트·오류 인터럽트를 HAL로 전달하고 상태와 수신 버퍼는 메인 루프에서 확인해. [HAL 내부의 BUSY 대기](../stm32_uart_mvp/Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_i2c.c#L1756)를 피하려고 요청 직전에도 BUSY를 확인해. USB 송신 버퍼는 완료까지 유지해. USB가 사용 중이면 다음 루프에 같은 자이로 표본부터 다시 시도해. 현재 프로젝트의 I²C1 벡터는 시작 코드에 약한 심벌로만 있어. 이번에는 `main.c` 사용자 영역에 두 핸들러를 두고 CubeMX 인터럽트 설정은 그대로 둬.
6. **오류** · 기동 실패, 잘못된 패킷, 읽기 시작 후 50 ms 경과, 자이로 1초 공백 등의 원인을 `imu`에 남겨. 50 ms는 이번 비동기 읽기의 진단 기준이야. 루프가 50 ms 동안 기다리는 동작은 없어. 오류가 나면 그 회차의 IMU 읽기를 중단하고 UART와 엔코더 처리는 계속해. 자동 복구는 하지 않아.

## 입력 순서

경로는 모두 `03_Firmware/stm32_uart_mvp/Core/` 기준이야. 번호는 입력 전 파일 기준이고 아래 순서대로 진행하면 `main.c`의 원래 행 번호를 그대로 쓸 수 있어. 각 위치의 완성 코드를 적었어. 8~13번의 조건문은 서로 연결돼 있으니 전체 입력 뒤에 검사해. 기존 파일의 줄바꿈 형식은 유지해 줘.

### 1. [Inc/main.h 88행](../stm32_uart_mvp/Core/Inc/main.h#L88)

공통 모드 선택. `USER CODE BEGIN Private defines`와 `USER CODE END Private defines` 사이의 빈 줄에 넣어 줘.

```c
#define TMR_SENSOR_LINK_BENCH_ENABLED 1U
```

### 2. [Src/uart_mvp_protocol.c 917~918행](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L917)

`handle_line()`에서 `ESTOP_LATCHED`를 반환하는 검사 다음, `switch(frame.type)` 바로 앞의 빈 두 줄을 교체해. 앞쪽 송신 오류와 비상 정지 검사는 그대로 둬.

```c

#if TMR_SENSOR_LINK_BENCH_ENABLED
    if (frame.type != UART_FRAME_TYPE_PING &&
        frame.type != UART_FRAME_TYPE_DISARM) {
        send_err(frame.seq, uart_frame_type_name(frame.type), "SENSOR_LINK_ONLY");
        return;
    }
#endif

```

### 3. [Src/main.c 948~950행](../stm32_uart_mvp/Core/Src/main.c#L948)

`main()` 맨 아래 `USER CODE BEGIN 3` 안의 세 호출을 교체해. 루프의 중괄호는 그대로 둬.

```c
    encoder_speed_log_process();
    motor_output_pin_test_process();
#if TMR_SENSOR_LINK_BENCH_ENABLED
    link_measure_gaps();
#endif
    uart_mvp_process();
#if TMR_SENSOR_LINK_BENCH_ENABLED
    link_sensor_process(&gyro_last_report_ms);
#endif
```

### 4. [Src/main.c 937~938행](../stm32_uart_mvp/Core/Src/main.c#L937)

`main()`에서 엔코더 자체 시험이 끝난 뒤 `uart_mvp_init`과 `uart_mvp_start_rx` 두 줄을 교체해.

```c
#if TMR_SENSOR_LINK_BENCH_ENABLED
  if (gyro_stream_enabled) {
    HAL_NVIC_SetPriority(I2C1_EV_IRQn, 1U, 0U);
    HAL_NVIC_SetPriority(I2C1_ER_IRQn, 1U, 0U);
    HAL_NVIC_EnableIRQ(I2C1_ER_IRQn);
    HAL_NVIC_EnableIRQ(I2C1_EV_IRQn);
  } else {
    link_error = wait_error != NULL ? wait_error : "set_tx_fail";
  }
#endif
  uart_mvp_init(&huart1);
  uart_mvp_start_rx();
```

### 5. [Src/main.c 874~876행](../stm32_uart_mvp/Core/Src/main.c#L874)

`main()`에서 `if (motor_output_init(&htim4)`부터 해당 `}`까지 교체해. 다음 TIM3·TIM5 설정은 유지해.

```c
#if TMR_SENSOR_LINK_BENCH_ENABLED
  motor_output_stop_all();
#else
  if (motor_output_init(&htim4) != HAL_OK){
    Error_Handler();
  }
#endif
```

### 6. [Src/main.c 705~707행](../stm32_uart_mvp/Core/Src/main.c#L705)

`gyro_last_report_ms` 선언부터 `uint32_t last_block = 0U;` 직전까지 교체해. 여기서 공통 기동 구간을 닫고 기존 ADC 전용 루프를 열어.

```c
  uint32_t gyro_last_report_ms = HAL_GetTick();
#endif

#if TMR_ADC_BENCH_ENABLED
```

### 7. [Src/main.c 589행](../stm32_uart_mvp/Core/Src/main.c#L589)

`USER CODE BEGIN 2` 바로 아래, `char imu_line[96];` 위의 조건문 한 줄을 교체해.

```c
#if TMR_ADC_BENCH_ENABLED || TMR_SENSOR_LINK_BENCH_ENABLED
```

### 8. [Src/main.c 546행](../stm32_uart_mvp/Core/Src/main.c#L546)

`imu_poll_gyro()`를 닫는 `}` 바로 다음의 `#endif` 한 줄을 교체해. `USER CODE END 0`은 그대로 둬.

```c
#if TMR_SENSOR_LINK_BENCH_ENABLED
static const char *link_error;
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

static void link_sensor_process(uint32_t *last_gyro)
{
  static char line[224];
  static uint32_t last_enc_ms, seq, usb_errors;
  uint32_t now = HAL_GetTick();
  if (now - last_enc_ms >= 100U &&
      HAL_UART_GetState(&huart2) == HAL_UART_STATE_READY) {
    last_enc_ms = now;
    uint32_t raw3 = __HAL_TIM_GET_COUNTER(&htim3);
    uint32_t raw5 = __HAL_TIM_GET_COUNTER(&htim5);
    int n = snprintf(line, sizeof line,
        "ENC,seq=%lu,t_ms=%lu,tim3=%lu,tim5=%lu\r\n"
        "SENSOR_LINK,poll_max_ms=%lu,enc_max_ms=%lu,gyro_n=%lu,imu=%s,usb_err=%lu\r\n",
        (unsigned long)++seq, (unsigned long)now,
        (unsigned long)raw3, (unsigned long)raw5,
        (unsigned long)link_poll_max_ms, (unsigned long)link_enc_max_ms,
        (unsigned long)link_gyro_count, link_error ? link_error :
        (link_gyro_count ? "OK" : "WAIT"), (unsigned long)usb_errors);
    if (n <= 0 || (size_t)n >= sizeof line ||
        HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
      ++usb_errors;
    }
  }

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
#endif
```

### 9. [Src/main.c 529~539행](../stm32_uart_mvp/Core/Src/main.c#L529)

`imu_poll_gyro()` 안에서 `char line[112];`부터 `imu_boot_save("first_gyro", ...);`까지 교체해. 아래 `cursor += 10U;`는 그대로 둬.

```c
    static char line[112];
#if TMR_SENSOR_LINK_BENCH_ENABLED
    if (HAL_UART_GetState(&huart2) != HAL_UART_STATE_READY) {
      return NULL;
    }
#endif
    int n = snprintf(line, sizeof line,
                     "IMU_GYRO,rx_ms=%lu,seq=%u,x_mrad_s=%ld,y_mrad_s=%ld,z_mrad_s=%ld\r\n",
                     (unsigned long)rx_ms, (unsigned)report[1],
                     imu_gyro_mrad_s(report + 4), imu_gyro_mrad_s(report + 6),
                     imu_gyro_mrad_s(report + 8));
    if (n <= 0 || (size_t)n >= sizeof line) {
      return "uart_format";
    }
#if TMR_SENSOR_LINK_BENCH_ENABLED
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
      return "uart_write";
    }
    ++link_gyro_count;
#else
    if (HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 15U) != HAL_OK) {
      return "uart_write";
    }
#endif
    imu_boot_save("first_gyro", rx_ms, report, 10U, true);
```

### 10. [Src/main.c 481~499행](../stm32_uart_mvp/Core/Src/main.c#L481)

`imu_poll_gyro()`의 `if (cursor == end) {` **안쪽** `uint8_t header[4];`부터 본문 읽기 실패 시 `return "payload_read";`를 감싸는 `}`까지 교체해. 아래 `if (imu_packet_length(packet) != length ...`부터는 두 모드가 공유해.

```c
    static uint8_t header[4];
#if TMR_SENSOR_LINK_BENCH_ENABLED
    uint16_t length = 0U;
    const char *error = link_read_packet(header, packet, sizeof packet, &length);
    if (error || length == 0U) {
      return error;
    }
#else
    if (HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin) == GPIO_PIN_SET) {
      return NULL;
    }
    if (HAL_I2C_Master_Receive(&hi2c1, 0x4BU << 1, header, 4U, 8U) != HAL_OK) {
      return "header_read";
    }
    uint16_t length = imu_packet_length(header);
    if (length == 0U || length == 4U) {
      return NULL;
    }
    if (length < 4U || length > sizeof packet) {
      return "packet_size";
    }
    if (HAL_I2C_Master_Receive(&hi2c1, 0x4BU << 1, packet, length, 35U) != HAL_OK) {
      return "payload_read";
    }
#endif
```

### 11. [Src/main.c 472행](../stm32_uart_mvp/Core/Src/main.c#L472)

`imu_boot_emit()` 뒤, `/* 한 번 호출할 때 ... */` 주석 바로 위 빈 줄에 넣어 줘. `#else`는 다음 단계에서 `imu_boot_emit()` 앞에 넣을 조건과 짝이야.

```c
#else
static uint32_t link_gyro_count;

void I2C1_EV_IRQHandler(void) { HAL_I2C_EV_IRQHandler(&hi2c1); }
void I2C1_ER_IRQHandler(void) { HAL_I2C_ER_IRQHandler(&hi2c1); }

static const char *link_read_packet(uint8_t *header, uint8_t *packet,
                                    uint16_t capacity, uint16_t *ready)
{
  static enum { LINK_IDLE, LINK_HEADER, LINK_BODY_START, LINK_BODY } phase;
  static uint32_t started;
  static uint16_t length;
  uint32_t now = HAL_GetTick();
  *ready = 0U;
  if (phase == LINK_IDLE) {
    if (HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin) == GPIO_PIN_SET ||
        __HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET) {
      return NULL;
    }
    started = now;
    if (HAL_I2C_Master_Receive_IT(&hi2c1, 0x4BU << 1, header, 4U) != HAL_OK) {
      return "header_start";
    }
    phase = LINK_HEADER;
    return NULL;
  }
  if (now - started >= 50U) {
    return "read_timeout";
  }
  if (HAL_I2C_GetState(&hi2c1) != HAL_I2C_STATE_READY) {
    return NULL;
  }
  if (HAL_I2C_GetError(&hi2c1) != HAL_I2C_ERROR_NONE) {
    return "i2c_error";
  }
  if (phase == LINK_HEADER) {
    length = imu_packet_length(header);
    if (length == 0U || length == 4U) {
      phase = LINK_IDLE;
      return NULL;
    }
    if (length < 5U || length > capacity) {
      return "packet_size";
    }
    phase = LINK_BODY_START;
  }
  if (phase == LINK_BODY_START) {
    if (__HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET) {
      return NULL;
    }
    if (HAL_I2C_Master_Receive_IT(&hi2c1, 0x4BU << 1, packet, length) != HAL_OK) {
      return "payload_start";
    }
    phase = LINK_BODY;
    return NULL;
  }
  *ready = length;
  phase = LINK_IDLE;
  return NULL;
}
#endif

```

### 12. [Src/main.c 441행](../stm32_uart_mvp/Core/Src/main.c#L441)

`imu_boot_save()`가 끝난 뒤 `static void imu_boot_emit(uint32_t block)` 바로 위 빈 줄에 넣어 줘.

```c
#if TMR_ADC_BENCH_ENABLED
```

### 13. [Src/main.c 392행](../stm32_uart_mvp/Core/Src/main.c#L392)

`static uint16_t imu_packet_length(...)` 바로 위 조건문 한 줄을 교체해.

```c
#if TMR_ADC_BENCH_ENABLED || TMR_SENSOR_LINK_BENCH_ENABLED
```

### 14. [Src/main.c 43~47행](../stm32_uart_mvp/Core/Src/main.c#L43)

`USER CODE BEGIN PD` 바로 아래 `TMR_ADC_BENCH_ENABLED`부터 `MOTOR_FAULT_INJECTION_TEST_ENABLED`까지 교체해. `MOTOR_OUTPUT_PIN_TEST_DUTY_PERMILLE` 아래는 유지해.

```c
#define TMR_ADC_BENCH_ENABLED               0U
/* Output-shaft count, calibrated with STM32 quadrature x4 decoding. */
#define ENCODER_COUNTS_PER_OUTPUT_REV       1560U
#define MOTOR_OUTPUT_PIN_TEST_ENABLED       0U
#define MOTOR_FAULT_INJECTION_TEST_ENABLED  0U

#ifndef TMR_SENSOR_LINK_BENCH_ENABLED
#error "Select the sensor link mode in main.h"
#endif
#if TMR_SENSOR_LINK_BENCH_ENABLED && \
    (TMR_ADC_BENCH_ENABLED || MOTOR_OUTPUT_PIN_TEST_ENABLED || MOTOR_FAULT_INJECTION_TEST_ENABLED)
#error "Sensor link bench requires ADC and motor tests off"
#endif
```

## 입력 뒤 검증 기록

첫 저장본에서 오류 응답 함수 이름을 `send_err`로 바로잡고, 중첩된 조건부 컴파일을 닫는 `#endif` 하나를 추가했어. 수정한 저장본은 PC 모의 시험 12개를 통과했고, 사용자가 STM32CubeIDE 빌드 오류·경고 0건과 플래시·F8 실행 완료, 궤도 정지를 확인했어.

### PC 모의 시험

[시험 실행기](test_sensor_link_bench.py)가 [PC용 HAL 모의 코드](sensor_link_host_fixture.c)와 STM32 사용자 코드, UART 파서, 엔코더, 거리 제어, 모터 출력 모듈을 함께 검사해. 입력 전에는 `--candidate`로 이 문서의 코드를 임시 폴더에 적용하고 저장한 뒤에는 옵션 없이 실제 저장본을 읽어. 보드 통신과 MCU 빌드는 수행하지 않아.

- 정상, I²C BUSY, 전송 미완료, 버스 오류, 길이 초과, 헤더 불일치, 표본 없음, 기동 실패, 시간 카운터 순환, 처리 지연, 비상 정지, 패킷당 표본 2개를 각각 확인해.
- 모의 입력에는 차단 여부를 검사하기 위한 명령이 들어 있어. 실제 보드에는 보내지 않아. 모든 경우에 PWM 미시작과 구동 명령 거부, PONG·DISARM 응답, 엔코더 수신 지속이 필요해.
- 지연을 넣은 회차에서 UART 호출 간격 21 ms와 엔코더 갱신 간격 25 ms를 검출해야 해. 이 수치는 모의 입력에서 예상하는 값이야.

### 보드에서 확인한 항목과 판정 기준

| USB 기록 | 판정 기준 |
| --- | --- |
| `ENC` | 순번이 이어지고 TIM3·TIM5 원시값을 읽을 수 있어야 해. 목표 주기는 100 ms야. |
| `IMU_GYRO` | `TX_OK` 이후 실제 축 값이 들어오고 자이로 표본이 약 10 Hz로 이어져야 해. `rx_ms`는 STM32가 패킷을 확인한 시각이야. |
| `SENSOR_LINK` | 시작 직후 `WAIT`에서 `imu=OK`로 바뀐 뒤 USB 송신을 시작한 자이로 개수 `gyro_n`이 증가하고, ENC·상태 송신 시작 오류 `usb_err`는 0을 유지해야 해. |
| `poll_max_ms` · `enc_max_ms` | 각각 UART 처리 함수 진입 간격과 엔코더 갱신 간격의 누적 최댓값이야. 기동 이후 반복 루프에서 측정해. 둘 다 20 ms 이하이고 엔코더 갱신은 5 ms 부근인지 확인해. 이 두 값만으로 실제 거리 제어의 표본 나이나 정지 시간을 확정할 수 없어. |

현재 ESP32는 MONITOR여서 USART1 응답이나 실제 `TEL` 도착은 따로 확인해야 해. 정지 상태의 USB 로그가 통과해도 무선 명령 수신, 명령 타임아웃의 실물 동작, PWM 파형, 주행, SLAM은 별도 검증 대상이야.
