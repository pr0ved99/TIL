# C-45 · BNO085 기동 실패와 STM32의 INT·RST 처리

STM32가 재시작할 때 BNO085도 PC4로 초기화하고 PB1이 데이터 준비를 알릴 때 읽는다. **C-44의 구동 차단과 C-44.1 ESP32 코드는 그대로다.** 아래는 STM32 적용본 대조용이다. 사용자가 다시 입력할 필요는 없다. [실물 두 기동의 원본과 대조 결과](../../../assets/logs/pcb_design/2026-12-22_first_board/imu_c45/README.md)에서 자이로 793개가 순번 누락 없이 기록됐다. STM32를 먼저 연결한 USB 재인가 구간에서 UART 오류 14건이 관측됐다.

## 확인된 고장과 근거

이전 STM32는 PB1에서 처음 500ms 동안 준비 신호를 한 번도 못 보면 I²C로 소프트웨어 리셋을 요청했다. HAL이 성공을 반환하지 않으면 `reset_tx_fail`을 저장했고, `link_sensor_process`가 해당 기동의 자이로 처리를 계속 건너뛰었다. 당시 기록에는 HAL의 구체적인 오류와 두 신호의 파형이 없다. 센서가 응답하지 않은 첫 원인, 선 접촉, 전원, 재시작 시점과 버스 상태 중 어느 하나도 확정하지 않았다.

| 기존 USB 원본 | 리셋 송신 실패 행 | 그 앞의 imu=OK | 이후 gyro_n=0, imu=reset_tx_fail, usb_err=0 | 이후 자이로 표본 |
|---|---:|---:|---:|---:|
| [C-24](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_k1_link_210735.bin) | 175 | 0 | 979 | 0 |
| [C-26](../../../assets/logs/pcb_design/2026-12-22_first_board/k1_c26_232039.bin) | 1120 | 0 | 173 | 0 |
| [C-29](../../../assets/logs/pcb_design/2026-12-22_first_board/current_c29/raw.bin) | 315 | 100 | 710 | 0 |
| [C-44](../../../assets/logs/pcb_design/2026-12-22_first_board/air_link_c44/raw.bin) | 198 | 34 | 881 | 0 |

오류가 명시된 네 파일의 행 수다. 한 파일에 여러 기동이 들어가므로 이 표로 실패율을 계산할 수 없다. [C-44.1 정상 구간](../../../assets/logs/pcb_design/2026-12-22_first_board/air_link_c44_1/README.md)에는 자이로가 995개 연속으로 들어왔다. PC가 기동 이후에 연결돼 초기 상태는 알 수 없다.

## 이미 연결된 두 선의 역할

| 신호 | 배선과 기존 사용 | 이번 기동에서 하는 일 |
|---|---|---|
| INT | PB1 · CN10 24번 · JDBG_IMU 2번 · Net24. 기존에도 풀업 입력으로 읽었다. | IMU가 LOW로 알리면 STM32가 I²C로 패킷을 읽는다. 기동은 1ms 간격으로 확인하고 이후에는 기존 루프를 사용한다. 별도 EXTI 설정은 필요 없다. |
| RST | PC4 · CN10 34번 · JDBG_IMU 1번 · Net23. 기존 코드에서 사용하지 않았다. | STM32가 I²C에 명령을 보낼 수 없을 때도 IMU를 초기화한다. NUCLEO 자체 NRST와 별개다. 오픈 드레인으로 LOW를 만들고 해제할 때는 풀업을 사용한다. |
| SCL·SDA | I²C1 PB8·PB9, 100kHz, 7비트 주소 0x4B | 기존 핀과 속도를 유지한다. 신호선을 임의로 출력으로 바꾸거나 클록을 강제로 주지 않는다. |

[9월 도통과 12월 도면 대조](../../../docs/progress/2026-12-09_progress.md#L48-L54) · [만능기판 연결](../../../09_Electrical_Design/VeroRoute/README.md#L27-L42) · [핀 배정](../../../01_System_Architecture/06_MCU_Pin_Allocation_Candidate_ko.md#L71-L74). 쉴드의 PC0~PC3은 전류와 온도에 사용한다. PC4는 `main.c`의 USER CODE에서만 초기화한다. CubeMX의 .ioc에는 PC4를 별도로 배정하지 않았으므로 핀 재할당 전 이 용도를 확인한다.

CEVA BNO08X Datasheet 1000-3927 v1.17 [13쪽 그림 1-11 주 1~4](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf#page=13)에서 H_INTN, NRST와 BOOTN을 확인했다. [47쪽 §6.5.3 그림 6-8·6-9](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf#page=47)의 tnrst는 최소 10ns, t1은 최소 90ms, t2는 통상 4ms다. [48쪽 §6.5.4 그림 6-10](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf#page=48)에 I²C 수신 시 INT 해제가 나온다. 94ms를 준비 완료 시각으로 단정할 수 없다. 5ms 리셋과 500ms·1초 제한, 10ms STOP 대기 및 최대 두 번은 프로젝트에서 정한 값이다.

## 함수와 데이터 흐름

1. [imu_reset_device](../../stm32_uart_mvp/Core/Src/main.c#L496)에서 PC4의 출력 래치를 먼저 해제 상태로 두고 오픈 드레인으로 설정한다. 약 5ms 이상 LOW를 유지하며 [HAL_I2C_Init](../../stm32_uart_mvp/Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_i2c.c#L495-L506)으로 STM32 I²C1을 다시 초기화한다. 실패해도 PC4는 해제한다. PC4의 LOW·HIGH 판독은 MCU 핀 수준의 확인이다. 센서 단자의 전압 파형과 도통은 별도 검증 영역이다.
2. [imu_boot_exchange](../../stm32_uart_mvp/Core/Src/main.c#L549)는 각 시도에서 수신 상태를 새로 만든다. 초기화 구간을 기다린 뒤 PB1이 LOW일 때만 읽는다. 새 채널 0 광고를 보고 채널 1 리셋 완료와 채널 2 초기화 성공을 모두 받아야 100ms 주기 보정 자이로를 요청한다. 광고가 다시 오면 이전 완료 표시는 취소한다. 이전 기동의 자이로만으로 통과할 수 없다.
3. [imu_note_start](../../stm32_uart_mvp/Core/Src/main.c#L526)는 시도별 진단을 USB에 쓴다. [imu_start_gyro](../../stm32_uart_mvp/Core/Src/main.c#L699)는 [HAL의 STOP 요청과 반환 순서](../../stm32_uart_mvp/Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_i2c.c#L1149-L1159)를 고려해 송신 뒤 BUSY가 해제되기를 최대 10ms 기다린다. 전송 실패·응답 지연 등에는 PC4 초기화부터 한 번만 더 진행한다. RST 판독 불일치와 IMU의 명시적 초기화 실패에서는 즉시 끝낸다.
4. `main`은 기동 절차가 끝나면 기존 엔코더·UART·ADC 처리를 시작한다. 자이로 설정이 실패해도 이 경로는 유지된다. `link_diagnostics_process`는 30번째 엔코더 보고 이후 다른 송신이 없는 틈에 시도별 진단을 한 번씩 다시 내보낸다. 같은 기동에서 같은 try가 반복되면 같은 기록이다.
5. 실제 첫 표본 이후에만 `imu=OK`가 된다. 설정 성공 후에도 1초간 표본이 없으면 `no_report_1s`로 구분한다. 주 루프에서 리셋이나 긴 대기를 수행하지 않는다. 센서 전용 모드에서 매번 기동을 새로 맞추는 만큼 정상 재시작도 시간이 들고 IMU의 이전 스트림은 이어지지 않는다. 이전 ADC 실험 모드와 K1이 없는 예전 프로필은 기존 경로를 유지한다.

## USB 기록 읽기

- `IMU_START`에서 `try`는 이번 기동의 시도 번호, `ms`는 그 시도의 소요 시간, `int_ms`는 RST 해제 후 처음 INT를 LOW로 읽기까지의 시간이다. 0은 준비 신호를 채택하지 못했다는 뜻이다. `int`는 진단을 작성할 때의 핀 값이므로 첫 LOW와 다를 수 있다.
- `io`는 마지막 HAL 반환값(0 OK, 1 ERROR, 2 BUSY, 3 TIMEOUT), `err`는 16진수 HAL 오류 비트다. `busy`, `rst`, `int`, `scl`, `sda`는 진단 시점의 상태다. 핀 검사에서 끝나면 HAL 오류가 없어도 실패할 수 있다.
- `rst_not_low`·`rst_held_low`는 PC4 판독 불일치, `scl_low`·`sda_low`·`i2c_busy`는 교환 전 버스 상태, `reset_int_timeout`은 준비 신호 미관측, `reset_advert_timeout`은 첫 유효 광고 미수신이다. `set_tx_ok` 뒤 실제 수신과 자이로 순번까지 확인한다. `set_bus_busy`는 송신 후에도 버스가 풀리지 않은 경우다.
- [PC 판독기](audit.py)는 인수 없이 실행하면 위 네 원본의 해시와 행 수를 다시 센다. 한 번의 기동을 담은 USB 파일을 주면 기동 기록, 상태와 자이로 각각 100건 이상, 실제 순번 연속성, 1초 미만 표본 간격, 마지막 OK와 USB 오류를 검사한다. 전환 중 다른 기동이 섞이면 원본을 보존하고 해당 구간을 분리한다. 이는 구동 허가나 각속도 정밀도 판정에 사용할 수 없다.

## PC 확인과 실물 확인 방법

프로젝트 폴더에서 아래 명령을 실행한다. 첫 명령은 기존 654건, 두 번째는 C-45 전용 검사다. 두 검사 모두 PC에서만 수행한다.

```sh
python3 -B 03_Firmware/tests/air_link_c44/check.py
python3 -B 03_Firmware/tests/imu_c45/check.py
python3 -B 03_Firmware/tests/imu_c45/audit.py
```

실물은 USB 단독으로 대조했다. ①은 ESP32 → STM32 연결 후 STM32 Run, ②는 Run 없이 STM32 → ESP32 순으로 USB를 다시 연결했다. 두 시험 모두 나중에 연결한 보드를 먼저 분리했다. 모터 B+ 분리·절연, 외부 전원과 배터리 분리, S0 잠금·S1 OFF 및 구동 차단을 유지한다. IMU 초기화, 연속 자이로, 전류·온도·전압 수신과 기존 통신을 함께 대조한다. 두 번째 시도에 성공하면 첫 실패 사유도 남긴다. 소수의 성공으로 장기 재발률까지 판정할 수 없다.

## 적용 코드

기준은 `2933bcb0`의 STM32 `main.c`다. 아래 링크는 적용 후 구간이며 교체 범위는 적용 전 행 번호다. 원본에 재현할 때는 아래 순서대로 파일 뒤쪽부터 바꾼다.

LF 기준 원본 SHA-256은 `b397ea096ca7620c1a368b8214cc328e2ba09e31f6ad8c97d7db74a09c843999`, 적용본은 `f6bfb0402e0e5041e366ebaa035332c6ee18b1535021427d90600d40ac8d3abd`이다.

## 1. main · 기동 결과 전달

**역할**　STM32 주변장치를 준비하고 센서 기동 결과에 따라 인터럽트 수신과 주 루프를 시작한다.

**연결**　MX_I2C1_Init 이후 imu_start_gyro의 반환값을 받아 기존 수신 허가와 link_error에 전달한다.

**변경**　기존 긴 기동 절차를 함수로 옮긴다. ADC 모드에서만 쓰는 문자열 버퍼는 그 분기에 남긴다.

**교체 범위**　[main.c 적용본 1170~1177행](../../stm32_uart_mvp/Core/Src/main.c#L1170-L1177). `2933bcb0` 기준 899~1059행 양 끝을 포함해 교체한다. 구간 앞뒤의 코드는 그대로 유지한다.

```c
#if TMR_ADC_BENCH_ENABLED || TMR_GYRO_STREAM_ENABLED
  const char *wait_error = imu_start_gyro();
  bool gyro_stream_enabled = wait_error == NULL;
  uint32_t gyro_last_report_ms = HAL_GetTick();
#endif

#if TMR_ADC_BENCH_ENABLED
  char imu_line[96];
```

## 2. link_diagnostics_process · 늦게 연결된 USB에 진단 재전송

**역할**　주기적인 엔코더와 통신 진단, 자이로, 전압·전류·온도 대기열을 차례로 처리한다.

**연결**　주 루프가 송신 가능 여부를 확인한 뒤 imu_note_start가 보존한 정적 버퍼를 USART2로 보낸다.

**변경**　기동 직후 노트북이 놓친 메시지를 약 3초 후 한 번 더 보낸다. 기존 센서와 진단이 대기 중이면 양보한다.

**교체 범위**　[main.c 적용본 1063~1078행](../../stm32_uart_mvp/Core/Src/main.c#L1063-L1078). `2933bcb0` 기준 805~807행 양 끝을 포함해 교체한다. 구간 앞뒤의 코드는 그대로 유지한다.

```c
#else
  const char *imu = "OFF";
#endif

#if TMR_K1_RUNTIME_ENABLED
  /* Replay each startup record once for a late USB host, in spare slots only. */
  static unsigned replay;
  if (seq >= 30U && replay < imu_start_count && !used &&
      now - last_diag < 1000U && now - last_enc_ms < 100U) {
    char *note = imu_start_log[replay++];
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)note, (uint16_t)strlen(note)) != HAL_OK) {
      ++link_usb_errors;
    }
    return;
  }
#endif
```

## 3. imu_reset_device · imu_note_start · imu_boot_exchange · imu_start_gyro

**역할**　IMU를 초기화하고 새 기동 응답을 검증해 보정 자이로를 요청한다. 각 함수의 책임은 위의 함수와 데이터 흐름에 정리했다.

**연결**　main이 한 번 호출한다. GPIO와 I²C에서 얻은 결과는 imu_boot_save, USB 진단과 기존 link_error로 이어진다.

**변경**　기존 imu_boot_save의 끝과 K1 ADC 실험 분기 사이에 네 함수를 추가한다. 첫 시도의 실패 이유를 저장하고 다음 시도로 완료 표시가 넘어가지 않게 한다.

**교체 범위**　[main.c 적용본 488~747행](../../stm32_uart_mvp/Core/Src/main.c#L488-L747). `2933bcb0` 기준 488~489행 양 끝을 포함해 교체한다. 구간 앞뒤의 코드는 그대로 유지한다.

```c
}

#if TMR_K1_RUNTIME_ENABLED
/* Driven only during inhibited startup. PC4 is routed to BNO085 NRST. */
enum { IMU_RESET_MS = 5U, IMU_INIT_MS = 90U, IMU_ATTEMPTS = 2U };
static char imu_start_log[IMU_ATTEMPTS][160];
static unsigned imu_start_count;

static const char *imu_reset_device(HAL_StatusTypeDef *io, uint32_t *released)
{
  GPIO_InitTypeDef pin = {0};
  pin.Pin = GPIO_PIN_4;
  pin.Mode = GPIO_MODE_OUTPUT_OD;
  pin.Pull = GPIO_PULLUP;
  pin.Speed = GPIO_SPEED_FREQ_LOW;
  /* MX_GPIO_Init has enabled GPIOC. Preload release before enabling OD. */
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_4, GPIO_PIN_SET);
  HAL_GPIO_Init(GPIOC, &pin);
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_4, GPIO_PIN_RESET);
  HAL_Delay(IMU_RESET_MS);
  bool low = HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_4) == GPIO_PIN_RESET;
  /* Reinitialize the master while the IMU is in reset, before enabling IRQs. */
  if (low) *io = HAL_I2C_Init(&hi2c1);
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_4, GPIO_PIN_SET);
  *released = HAL_GetTick();
  HAL_Delay(1U);
  if (!low) return "rst_not_low";
  if (HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_4) != GPIO_PIN_SET) return "rst_held_low";
  if (*io != HAL_OK) return "i2c_init_fail";

  /* H_INTN can be undefined during t1. Still wait for PB1 after this delay. */
  HAL_Delay(IMU_INIT_MS);
  if (HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_8) != GPIO_PIN_SET) return "scl_low";
  if (HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_9) != GPIO_PIN_SET) return "sda_low";
  if (__HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET) return "i2c_busy";
  return NULL;
}

static void imu_note_start(const char *reason, HAL_StatusTypeDef io,
                           uint32_t started, uint32_t int_ms)
{
  if (imu_start_count >= IMU_ATTEMPTS) return;
  char *line = imu_start_log[imu_start_count];
  int n = snprintf(line, sizeof imu_start_log[0],
      "IMU_START,v=45,try=%u,ms=%lu,result=%s,int_ms=%lu,io=%u,err=%lX,"
      "busy=%u,rst=%u,int=%u,scl=%u,sda=%u\r\n",
      imu_start_count + 1U, (unsigned long)(HAL_GetTick() - started),
      reason ? reason : "set_tx_ok", (unsigned long)int_ms, (unsigned)io,
      (unsigned long)HAL_I2C_GetError(&hi2c1),
      (unsigned)(__HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET),
      (unsigned)HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_4),
      (unsigned)HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin),
      (unsigned)HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_8),
      (unsigned)HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_9));
  if (n > 0 && (size_t)n < sizeof imu_start_log[0]) {
    ++imu_start_count;
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 20U);
  }
}
#endif

static const char *imu_boot_exchange(bool reset_sent, uint32_t wait_start,
                                     HAL_StatusTypeDef *io, uint32_t *int_ms)
{
  char imu_line[96];
  int imu_len;
  static uint8_t boot_packet[276];
  bool first_packet = true;
  bool saw_int = false;
  bool reset_seen = false;
  bool init_seen = false;
  bool active_gyro = false;
  const char *wait_error = NULL;
  size_t error_bytes = 0U;

  while (!(reset_seen && init_seen) && !active_gyro) {
    uint32_t elapsed = HAL_GetTick() - wait_start;
    bool pending = HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin) == GPIO_PIN_RESET;
    if (first_packet && elapsed >= 500U && (saw_int || !pending)) {
      if (reset_sent) {
        wait_error = saw_int ? "reset_advert_timeout" : "reset_int_timeout";
        break;
      }
#if !TMR_K1_RUNTIME_ENABLED
      if (saw_int || !TMR_GYRO_STREAM_ENABLED) {
        wait_error = saw_int ? "first_packet_timeout" : "first_int_timeout";
        break;
      }

      /* INT가 한 번도 없을 때만 채널 1로 BNO085 리셋을 한 번 요청한다. */
      uint8_t request[] = {5U, 0U, 1U, 0U, 1U};
      if (HAL_I2C_Master_Transmit(&hi2c1, 0x4BU << 1, request,
                                  sizeof request, 100U) != HAL_OK) {
        wait_error = "reset_tx_fail";
        break;
      }
      reset_sent = true;
      wait_start = HAL_GetTick();
      imu_boot_save("reset_tx_ok", wait_start, request, sizeof request, false);
      static uint8_t note[] = "IMU_RECOVERY,first_int_timeout,reset_tx_ok\r\n";
      (void)HAL_UART_Transmit(&huart2, note, sizeof note - 1U, 20U);
      continue;
#endif
    }
    if (elapsed >= 1000U) {
      wait_error = "ready_timeout";
      break;
    }
    if (!pending) {
      HAL_Delay(1U);
      continue;
    }

    /* 한 트랜잭션으로 읽고, 헤더 길이까지만 사용한다. */
    if (!saw_int) *int_ms = elapsed;
    saw_int = true;
    *io = HAL_I2C_Master_Receive(
        &hi2c1, 0x4BU << 1, boot_packet, sizeof boot_packet, 100U);
    uint32_t rx_ms = HAL_GetTick();
    if (*io != HAL_OK) {
      wait_error = first_packet ? "first_read_fail" : "ready_read_fail";
      break;
    }
    uint16_t length = imu_packet_length(boot_packet);
    if (length == 0U || length == 4U) {
      HAL_Delay(1U);
      continue;
    }
    /* 기동 직후 앞부분이 없는 채널 3 조각은 표본으로 쓰지 않는다. */
    if (TMR_GYRO_STREAM_ENABLED && first_packet && !reset_sent &&
        length >= 5U && length <= sizeof boot_packet &&
        boot_packet[2] == 3U && (boot_packet[1] & 0x80U) != 0U) {
      imu_boot_save("skip_cont", rx_ms, boot_packet, 4U, false);
      imu_len = snprintf(imu_line, sizeof imu_line,
                         "IMU_SKIP,ch=3,len=%u,seq=%u\r\n",
                         (unsigned)length, (unsigned)boot_packet[3]);
      if (imu_len > 0 && (size_t)imu_len < sizeof imu_line) {
        (void)HAL_UART_Transmit(&huart2, (uint8_t *)imu_line, (uint16_t)imu_len, 20U);
      }
      continue;
    }
    if (length < 5U || length > sizeof boot_packet || (boot_packet[1] & 0x80U)) {
      error_bytes = 4U;
      wait_error = "ready_packet_format";
      break;
    }
    /* 리셋 뒤에는 이전 보고서를 건너뛰고 새 기동 광고부터 읽는다. */
    if (reset_sent && first_packet &&
        (boot_packet[2] != 0U || boot_packet[4] != 0U)) {
      continue;
    }
    if (first_packet) {
      imu_boot_save("first_rx", rx_ms, boot_packet, length, false);
      imu_len = snprintf(imu_line, sizeof imu_line,
                         "IMU_PKT,len=%u,ch=%u,seq=%u,data0=%02X\r\n",
                         (unsigned)length, (unsigned)boot_packet[2],
                         (unsigned)boot_packet[3], (unsigned)boot_packet[4]);
      if (imu_len > 0 && (size_t)imu_len < sizeof imu_line) {
        (void)HAL_UART_Transmit(&huart2, (uint8_t *)imu_line, (uint16_t)imu_len, 20U);
      }
    }

    const char *event = "wait_rx";
    if (boot_packet[2] == 0U && boot_packet[4] == 0U) {
      /* 새 기동 광고를 경계로 이전 알림을 지운다. */
      reset_seen = false;
      init_seen = false;
      event = "advert";
    } else if (boot_packet[2] == 1U && length == 5U && boot_packet[4] == 0x01U) {
      reset_seen = true;
      event = "reset_ready";
    } else if (boot_packet[2] == 2U && length >= 20U &&
               boot_packet[4] == 0xF1U && boot_packet[6] == 0x84U &&
               boot_packet[10] == 0x01U) {
      if (boot_packet[9] != 0U) {
        error_bytes = length;
        wait_error = "init_failed";
        break;
      }
      init_seen = true;
      event = "init_ready";
    } else if (first_packet && boot_packet[2] == 3U) {
      /* MCU만 재시작했을 때, 이미 실행 중인 보정 자이로인지 확인한다. */
      unsigned offset = 4U;
      while (length - offset >= 5U &&
             (boot_packet[offset] == 0xFBU || boot_packet[offset] == 0xFAU)) {
        offset += 5U;
      }
      if (length - offset >= 10U && boot_packet[offset] == 0x02U) {
        active_gyro = true;
        event = "already_streaming";
      }
    }
    imu_boot_save(event, rx_ms, boot_packet, length, false);
    first_packet = false;
  }

  if (wait_error != NULL) {
    imu_boot_save(wait_error, HAL_GetTick(), boot_packet, error_bytes, false);
    return wait_error;
  }
  uint8_t gyro_request[] = {
      0x15, 0x00, 0x02, 0x00, 0xFD, 0x02, 0x00, 0x00, 0x00,
      0xA0, 0x86, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
  };
  *io = HAL_I2C_Master_Transmit(&hi2c1, 0x4BU << 1, gyro_request, sizeof gyro_request, 100U);
  imu_boot_save(*io == HAL_OK ? "set_tx_ok" : "set_tx_fail", HAL_GetTick(),
                gyro_request, sizeof gyro_request, false);
  return *io == HAL_OK ? NULL : "set_tx_fail";
}

static const char *imu_start_gyro(void)
{
  const char *reason = NULL;
  HAL_StatusTypeDef io = HAL_OK;
  uint32_t int_ms = 0U;
#if TMR_K1_RUNTIME_ENABLED
  for (unsigned attempt = 0U; attempt < IMU_ATTEMPTS; ++attempt) {
    uint32_t started = HAL_GetTick(), released;
    int_ms = 0U;
    io = HAL_OK;
    reason = imu_reset_device(&io, &released);
    if (!reason) reason = imu_boot_exchange(true, released, &io, &int_ms);
    /* HAL_OK follows the STOP request. Allow the peripheral to finish STOP. */
    if (!reason) {
      uint32_t tx_end = HAL_GetTick();
      while (__HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET) {
        if (HAL_GetTick() - tx_end >= 10U) {
          reason = "set_bus_busy";
          break;
        }
        HAL_Delay(1U);
      }
    }
    imu_note_start(reason, io, started, int_ms);
    if (!reason || !strcmp(reason, "init_failed") ||
        !strcmp(reason, "rst_not_low") || !strcmp(reason, "rst_held_low")) break;
  }
#else
  reason = imu_boot_exchange(false, HAL_GetTick(), &io, &int_ms);
#endif
  char line[96];
  int n;
  if (reason) {
    imu_boot_save(reason, HAL_GetTick(), NULL, 0U, true);
    if (!strcmp(reason, "set_tx_fail")) {
      n = snprintf(line, sizeof line, "IMU_GYRO,TX_FAIL=%u\r\n", (unsigned)io);
    } else {
      n = snprintf(line, sizeof line, "IMU_GYRO,ERROR,%s\r\n", reason);
    }
  } else {
    n = snprintf(line, sizeof line, "IMU_GYRO,TX_OK\r\n");
  }
  if (n > 0 && (size_t)n < sizeof line) {
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 20U);
  }
  return reason;
}

#if TMR_ADC_BENCH_ENABLED
```
