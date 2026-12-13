# SENSOR-LINK-09 · BNO085 첫 준비 신호가 없을 때 한 번 복구하기

**STM32 저장본 PC 검사 완료 · 보드 미검증.** [저장본 검사](../../assets/logs/sensor_design/2026-12-13_sensor_link_09/README.md) 당시 두 구간은 793~830행과 851~855행이다. 아래 입력 순서는 수정 전 행 번호를 사용한 기록이므로 다시 입력하지 않는다.

[08 실물 기록](../../assets/logs/sensor_design/2026-12-13_sensor_link_08/README.md)에서 플래시 마지막 기동과 B2 리셋 뒤에는 첫 500 ms 안에 INT의 LOW를 관측하지 못했다. 허브 전원을 다시 공급한 회차는 첫 자이로가 679 ms에 왔다. 센서의 내부 상태나 INT의 실제 파형은 미확인이다.

| STM32가 본 상황 | 이번 후보의 동작 |
| --- | --- |
| 정상 기동 알림 또는 이미 전송 중인 자이로 수신 | 기존 경로를 유지한다. 센서 리셋 0회 |
| 첫 500 ms 내내 INT가 HIGH이며 마감 때도 HIGH | I²C로 BNO085에만 리셋을 한 번 요청한다 |
| 리셋 송신 성공 | 새 기동 광고 → 리셋 완료와 시스템 초기화 성공 알림 둘 다 → 자이로 설정 한 번 → 실제 첫 표본을 확인한다 |
| 준비 알림 누락, 읽기 실패, 형식 오류, 설정 실패 | 사유를 남긴다. 리셋을 반복하지 않는다 |

## 입력 순서

[main.c](../stm32_uart_mvp/Core/Src/main.c)의 `/* USER CODE BEGIN 2 */` 안에서 아래 두 구간을 한 번에 작업한다. 두 블록이 `reset_sent`를 공유한다. **아래쪽 ①부터 입력하고 ②까지 끝낸 뒤 저장**하면 행 번호가 밀리지 않는다. `main.h`, ESP32, 배선은 유지한다.

### ① [기존 828행 바로 위](../stm32_uart_mvp/Core/Src/main.c#L828)에 삽입

`wait_error = "ready_packet_format";`의 검사 블록을 닫은 뒤, `if (first_packet) {` 바로 앞 빈 위치에 넣는다. 기존 `if (first_packet) {`과 그 아래 `imu_boot_save("first_rx", ...)`는 유지한다. 이 조건을 먼저 넣는 이유는 리셋 전에 쌓인 자이로가 기존 `already_streaming` 경로를 열지 못하게 하기 위해서다.

```c
    /* 리셋 뒤에는 이전 보고서를 건너뛰고 새 기동 광고부터 읽는다. */
    if (reset_sent && first_packet &&
        (boot_packet[2] != 0U || boot_packet[4] != 0U)) {
      continue;
    }
```

### ② [기존 793~808행](../stm32_uart_mvp/Core/Src/main.c#L793-L808) 전체 교체

`uint32_t wait_start = HAL_GetTick();`부터 `HAL_Delay(1U);`와 `continue;`가 있는 조건문을 닫는 `}`까지 바꾼다. 바로 아래 `/* 한 트랜잭션으로 읽고, 헤더 길이까지만 사용한다. */`와 `saw_int = true;`는 유지한다.

```c
  bool reset_sent = false;
  uint32_t wait_start = HAL_GetTick();

  while (!(reset_seen && init_seen) && !active_gyro) {
    uint32_t elapsed = HAL_GetTick() - wait_start;
    bool pending = HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin) == GPIO_PIN_RESET;
    if (first_packet && elapsed >= 500U && (saw_int || !pending)) {
      if (reset_sent) {
        wait_error = saw_int ? "reset_advert_timeout" : "reset_int_timeout";
        break;
      }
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
    }
    if (elapsed >= 1000U) {
      wait_error = "ready_timeout";
      break;
    }
    if (!pending) {
      HAL_Delay(1U);
      continue;
    }
```

## 리셋을 보냈다는 것과 회복했다는 것

```text
첫 INT 대기 ── LOW가 보임 ──────→ 기존 패킷 판독
   │
   └─ 500 ms 동안 LOW 미관측 → 리셋 요청 1회
                                    ↓
                           새 기동 광고 수신
                                    ↓
                   reset_ready + init_ready 확인
                                    ↓
                       자이로 10 Hz 설정 송신
                                    ↓
                 실제 첫 각속도와 후속 표본 확인
```

| USB에서 볼 표시 | 판정 |
| --- | --- |
| `IMU_RECOVERY,first_int_timeout,reset_tx_ok` | 첫 대기 실패 후 리셋 송신이 끝났다. 여기서부터 500 ms 대기 시간을 새로 잰다 |
| `IMU_PKT,len=...,ch=0,...` | 복구 경로에서 새 광고를 확인했다. 이전 채널 3 보고서만 오면 여기까지 진행하지 않는다 |
| `IMU_GYRO,TX_OK` | 두 알림을 확인한 뒤 자이로 설정 송신을 마쳤다 |
| `IMU_GYRO,rx_ms=...`와 `imu=OK` | 실제 표본이 도착했다. Wi-Fi의 같은 시각·순번·세 축도 확인한다 |
| `reset_tx_fail` | I²C 리셋 송신 실패. 버스 사용 중, 타임아웃 등의 세부 원인은 이 표시만으로 구분할 수 없다 |
| `reset_int_timeout` / `reset_advert_timeout` | 리셋 뒤 INT 미관측 / INT는 봤으나 기동 광고 미확인 |
| `ready_timeout` / `no_report_1s` | 새 대기 시작 후 1초 안에 두 알림 미확인 / 설정 뒤 표본 공백이 1초 이상 |

**설계 범위**　이 코드는 STM32 기동 중 PWM과 UART 수신 시작 전에만 실행한다. 소프트웨어 리셋은 기존 I²C 선을 쓰며 PC4의 전기적 구성을 바꾸지 않는다. 전원이나 버스 자체가 응답하지 않으면 이 방법도 실패할 수 있다. 500 ms와 1,000 ms는 프로젝트 대기 기준이며 HAL 전송 시간은 따로 든다. 복구 시 ESP32가 보내는 초기 통신 요청과 겹칠 수 있어 실물에서 `READY`와 오류 카운터도 확인한다. 운전 중 재시도나 IMU 고장 시 구동 차단은 추가하지 않는다.

**실물 판정**　리셋 시도를 관측한 회차에서만 복구를 판정한다. 같은 기동에서 송신 표시 → 새 광고 → 설정 송신 → 첫 표본과 연속 표본을 확인해야 한다. 리셋 없이 정상 기동했다면 정상 경로 결과만 기록한다. 기존 [08 회차](../../assets/logs/sensor_design/2026-12-13_sensor_link_08/README.md)의 `err=1`은 별도 미해결 항목이다. 이번 입력 단계는 저장까지만 진행한다.

## 5바이트를 읽는 법

| 바이트 | 의미 | 읽을 곳 |
| --- | --- | --- |
| `05 00` | 헤더 포함 5바이트, 하위 바이트부터 | [CEVA Sensor Hub Transport Protocol 1000-3535 v1.10](https://www.ceva-ip.com/wp-content/uploads/Sensor-Hub-Transport-Protocol.pdf#page=5) 인쇄 4쪽, PDF 5쪽, §2.2.1 그림 2 Length |
| `01 00` | 실행 채널 1, 이번 호스트 기동에서 채널 1 첫 송신 순번 0 | 같은 그림의 Channel·SeqNum. 채널과 방향별로 순번을 관리한다 |
| 마지막 `01` | 해당 채널의 리셋 명령 | [CEVA BNO08X Datasheet 1000-3927 v1.17](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf#page=23) 인쇄·PDF 23쪽 §1.3.1 그림 1-27의 Write 1. Read 1은 리셋 완료 알림이다 |

[같은 데이터시트 인쇄·PDF 43쪽 §5.2.1](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf#page=43)의 기동 순서와 [Adafruit의 I²C 초기화 구현](https://github.com/adafruit/Adafruit_BNO08x/blob/master/src/Adafruit_BNO08x.cpp#L265-L279)의 패킷을 대조했다. 재시도 횟수와 대기 조건은 이 프로젝트에서 정했다.

[PC 검사 방법과 결과](../../assets/logs/sensor_design/2026-12-13_sensor_link_09/README.md)
