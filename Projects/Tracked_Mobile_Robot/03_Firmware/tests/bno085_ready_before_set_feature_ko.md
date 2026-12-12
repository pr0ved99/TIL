# BNO085 기동 알림 후 자이로 설정 · 비교 시험

**12/13 이력 안내**　두 회차의 첫 자이로를 각각 699 ms에 확인했다. [근거](../../docs/verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md) 아래는 적용 당시 기록이다. 재입력할 필요가 없다.

## 이번에 바꾸는 동작

허브 복구 후 회차에서는 MCU 191 ms에 설정 요청을 보내고, 226 ms와 229 ms에 초기화·리셋 알림에 해당하는 바이트를 읽었다. 첫 자이로는 1초 안에 오지 않았다. B2 성공 회차에서도 설정 요청은 알림 수신보다 앞섰다. 따라서 요청 시점이 실패 원인인지는 열려 있다. 이번 시험은 센서가 준비됐다는 근거를 먼저 얻고, 이전과 같은 21바이트의 Set Feature(보정 자이로, 100,000 µs)를 한 번 보낸다. [실패 회차](../../assets/logs/sensor_design/2026-12-12_bno085/hub_reconnect_run01/README.md) · [B2 성공 회차](../../assets/logs/sensor_design/2026-12-12_bno085/b2_module_connected_run01/README.md)

| MCU가 읽은 패킷 | 상태와 다음 동작 |
| --- | --- |
| 채널 0의 기동 광고 | 새 기동으로 보고 이전 리셋·초기화 표시를 지운다. |
| 채널 1 리셋 완료, 채널 2 시스템 초기화 성공 | 어느 순서든 두 종류를 모두 읽은 뒤 설정한다. 같은 종류를 두 번 받아도 다른 조건을 충족하지 않는다. |
| 첫 유효 패킷부터 채널 3의 완전한 자이로 보고서 | 센서 전원을 유지하고 MCU만 재시작한 경우를 위해 `already_streaming`으로 기록하고 설정한다. 냉기동 판정은 별도로 한다. 시간 기준 보고서만 있거나 다른 센서의 값만 있으면 이 조건은 성립하지 않는다. |
| 준비 신호 누락·초기화 실패·I²C 읽기 실패 | 구체적인 이유를 기록하고 설정 송신을 건너뛴다. 이후 기존 ADC·엔코더 벤치가 시작된다. |

## 입력할 코드

[main.c](../stm32_uart_mvp/Core/Src/main.c)의 `/* USER CODE BEGIN 2 */` → `#if TMR_ADC_BENCH_ENABLED` 안에서 **기존 590행의 `uint32_t wait_start = HAL_GetTick();`부터 659행의 `uint32_t gyro_last_report_ms = HAL_GetTick();`까지 양 끝 줄을 포함해** 아래 한 블록으로 교체한다. 다음의 `uint32_t last_block = 0U;`는 교체 범위 바깥이다.

```c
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
  uint32_t wait_start = HAL_GetTick();

  while (!(reset_seen && init_seen) && !active_gyro) {
    uint32_t elapsed = HAL_GetTick() - wait_start;
    if (first_packet && elapsed >= 500U) {
      wait_error = saw_int ? "first_packet_timeout" : "first_int_timeout";
      break;
    }
    if (elapsed >= 1000U) {
      wait_error = "ready_timeout";
      break;
    }
    if (HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin) == GPIO_PIN_SET) {
      HAL_Delay(1U);
      continue;
    }

    /* 한 트랜잭션으로 읽고, 헤더 길이까지만 사용한다. */
    saw_int = true;
    HAL_StatusTypeDef status = HAL_I2C_Master_Receive(
        &hi2c1, 0x4BU << 1, boot_packet, sizeof boot_packet, 100U);
    uint32_t rx_ms = HAL_GetTick();
    if (status != HAL_OK) {
      wait_error = first_packet ? "first_read_fail" : "ready_read_fail";
      break;
    }
    uint16_t length = imu_packet_length(boot_packet);
    if (length == 0U || length == 4U) {
      continue;
    }
    if (length < 5U || length > sizeof boot_packet || (boot_packet[1] & 0x80U)) {
      error_bytes = 4U;
      wait_error = "ready_packet_format";
      break;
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

  bool gyro_stream_enabled = false;
  if (wait_error != NULL) {
    imu_boot_save(wait_error, HAL_GetTick(), boot_packet, error_bytes, true);
    imu_len = snprintf(imu_line, sizeof imu_line, "IMU_GYRO,ERROR,%s\r\n", wait_error);
  } else {
    uint8_t gyro_request[] = {
        0x15, 0x00, 0x02, 0x00, 0xFD, 0x02, 0x00, 0x00, 0x00,
        0xA0, 0x86, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
    };
    HAL_StatusTypeDef gyro_tx = HAL_I2C_Master_Transmit(
        &hi2c1, 0x4BU << 1, gyro_request, sizeof gyro_request, 100U);
    gyro_stream_enabled = (gyro_tx == HAL_OK);
    imu_boot_save(gyro_stream_enabled ? "set_tx_ok" : "set_tx_fail", HAL_GetTick(),
                  gyro_request, sizeof gyro_request, !gyro_stream_enabled);
    if (gyro_stream_enabled) {
      imu_len = snprintf(imu_line, sizeof imu_line, "IMU_GYRO,TX_OK\r\n");
    } else {
      imu_len = snprintf(imu_line, sizeof imu_line, "IMU_GYRO,TX_FAIL=%u\r\n",
                         (unsigned)gyro_tx);
    }
  }
  if (imu_len > 0 && (size_t)imu_len < sizeof imu_line) {
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)imu_line, (uint16_t)imu_len, 20U);
  }
  uint32_t gyro_last_report_ms = HAL_GetTick();
```

## USB 허브로 냉기동하는 방법

NUCLEO-F446RE(STM32)와 ESP32-S3는 같은 USB 허브에 꽂아 둔다. S1 OFF·LiPo 분리 상태에서 PC와 허브 사이의 USB 케이블 한 개를 뽑아 두 보드의 USB 전원을 함께 끊는다. IMU 소켓의 전원 차단 전압을 기록하고 ST-LINK 수신기를 대기시킨 뒤, 같은 케이블을 다시 꽂아 자동 기동 로그를 받는다. 허브를 뽑을 때 PC에서 허브와 두 보드가 함께 사라지는 것이 이 절차의 예상 동작이다.

## 로그를 읽는 기준

- 전원을 내린 뒤 기동한 회차에서 `reset_ready`와 `init_ready`가 모두 `set_tx_ok`보다 앞서고, 뒤이어 `first_gyro`와 실제 `IMU_GYRO,rx_ms=...`가 나오는지 본다. 같은 부팅의 보고서 순번·연속 표본, ADC와 ENC 진행도 대조한다. `IMU_BOOT`는 같은 기록을 재출력하므로 한 회차 안에서는 `i`를 기준으로 대조하고 `drop`도 확인한다. 다른 실행에서 저장한 로그를 합쳐 성공으로 집계하지 않는다.
- 설정 응답은 기존 기록이 열려 있는 구간의 채널 2 `rx`에서 `FC 02`와 주기 필드를 확인한다. 첫 표본이 먼저 와 기록이 닫히거나 응답이 패킷 접두부에 보이지 않으면 설정 응답은 미관측으로 두고 실제 자이로 수신 결과를 따로 기록한다. `first_gyro`는 설정 후 수신 경로에서 확인한 첫 표본이며, `already_streaming` 회차에는 이미 그 전에 데이터가 있었다.
- 첫 유효 패킷을 500 ms 동안 기다리고, 두 알림의 대기 한도는 함수 진입이 아닌 이 코드의 `wait_start`로부터 총 1,000 ms다. 이는 이번 벤치에서 고른 상한이다. 이미 시작한 HAL 읽기는 자체 타임아웃 100 ms의 영향을 받는다. `ready_timeout`이면 TX가 0회인지를, `no_report_1s`면 TX 이후 표본이 끊겼는지를 구분한다. 준비 대기는 ADC/DMA 시작 **전**이라 첫 ADC·ENC 시각은 예전보다 늦어질 수 있다.
- 초기 기동 알림은 한 번에 최대 276바이트를 읽고 SHTP 헤더가 가리키는 실제 길이까지만 해석한다. 짧은 응답을 읽을 때도 패딩 전송 시간이 들어간다. 후속 자이로 처리는 기존 2단계 읽기를 쓴다. 기동용 판독은 지금 관측한 독립 리셋 패킷과 제어 페이로드 **맨 앞**의 완전한 16바이트 초기화 보고서를 인식한다. 다른 제어 보고서 뒤에 합쳐진 초기화나 분할된 패킷에는 별도 해석이 필요하다.
- 같은 하드웨어와 요청 바이트로 전후를 비교한다. 한 번 성공하면 그 회차의 수신 성공으로 기록한다. USB 허브가 열거되지 않아 ST-LINK가 나타나지 않은 회차는 미판정으로 남긴다. [이전 허브 오류 회차](../../assets/logs/sensor_design/2026-12-12_bno085/cold_usb_run01/README.md)

## 프로토콜 근거와 PC 검증

CEVA BNO08X Datasheet 1000-3927 v1.17 인쇄/PDF 43~44쪽 §5.2.1~5.2.2의 채널 1 리셋 메시지, 채널 2 초기화 메시지와 설정 후 보고 순서를 기준으로 삼았다. SH-2 Reference Manual 1000-3625 v1.9 인쇄 50쪽(PDF 51쪽) Fig. 52~53의 Command 0x84, R0=0(성공), R1=1(SensorHub)을 검사한다. SHTP 1000-3535 v1.10 인쇄/PDF 6쪽 §2.3.1에 짧은 페이로드 이후의 0 패딩 규칙이 있다. [BNO08X 기동 순서](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf#page=43) · [SH-2 초기화 응답](https://www.ceva-ip.com/wp-content/uploads/SH-2-Reference-Manual.pdf#page=51) · [SHTP 읽기 규칙](https://www.ceva-ip.com/wp-content/uploads/Sensor-Hub-Transport-Protocol.pdf#page=6)

위 교체 블록을 PC에서 모의 HAL과 함께 실행했다. 두 실제 로그의 알림 순서와 접두부를 사용하고, 단일 읽기 헤더와 보관되지 않은 예비 바이트는 모의 입력으로 구성했다. 19개 경우에서 정상 순서·역순·활성 자이로·알림 누락·중복·잘못된 상태·읽기 및 송신 실패 등을 대조했다. 원래 설정 요청과 21바이트 전체가 일치했다. MCU 빌드 및 실물 냉기동 결과는 코드 입력 후 다음 단계에서 확인한다.
