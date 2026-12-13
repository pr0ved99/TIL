# SENSOR-LINK-09 · 기동 중 채널 3의 이어지는 조각 처리

**저장본 PC 검사와 실물 조각 처리 확인 완료.** [검사 결과](../../assets/logs/sensor_design/2026-12-13_sensor_link_09/continuation/saved.json) 기준으로 846~858행에 반영됐다. 아래는 입력 당시 안내다. [이전 복구 코드](bno085_boot_recovery_ko.md)는 적용된 상태다. 이 처리는 첫 유효 패킷을 기다리는 동안에만 동작한다.

## [main.c 기존 846행](../stm32_uart_mvp/Core/Src/main.c#L846) 바로 위에 삽입

`/* USER CODE BEGIN 2 */` 안의 `uint16_t length = imu_packet_length(boot_packet);`을 찾는다. `length == 0U || length == 4U` 검사 블록을 닫은 뒤, `if (length < 5U || length > sizeof boot_packet || (boot_packet[1] & 0x80U)) {` **바로 앞에** 아래 코드를 넣는다. 기존 형식 검사와 아래쪽 리셋 처리 코드는 남겨 둔다.

```c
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
```

## 네 숫자가 알려 준 것

[첫 회차의 Live Expressions 값](../../assets/logs/sensor_design/2026-12-13_sensor_link_09/run01/prefix.json)을 16진수로 바꾸어 SHTP 헤더를 읽는다.

| 순서 | 10진수 | 16진수 | 의미 |
| --- | ---: | --- | --- |
| 0 | 192 | C0 | 길이 하위 바이트 |
| 1 | 128 | 80 | 최상위 비트가 1이라 앞 전송에 이어지는 조각이다 |
| 2 | 3 | 03 | 입력 센서 보고 채널 |
| 3 | 1 | 01 | SHTP 채널 순번. 자이로 표본 순번과 구분한다 |

길이 두 바이트를 합치면 `0x80C0`다. 이어짐 표시를 빼면 `0x80C0 & 0x7FFF = 192`다. 헤더를 포함해 192바이트이므로 276바이트 버퍼에 들어간다. [CEVA Sensor Hub Transport Protocol 1000-3535 v1.10](https://www.ceva-ip.com/wp-content/uploads/Sensor-Hub-Transport-Protocol.pdf#page=5) 인쇄 4쪽(PDF 5쪽) §2.2.1 그림 2의 Length·Channel·SeqNum과 [인쇄 5쪽(PDF 6쪽) §2.3.1 첫 규칙](https://www.ceva-ip.com/wp-content/uploads/Sensor-Hub-Transport-Protocol.pdf#page=6)을 참조했다.

## 4U가 정하는 범위

[850행](../stm32_uart_mvp/Core/Src/main.c#L850)의 `4U`는 진단 기록에 복사할 헤더 길이 4바이트(32비트)다. [849행](../stm32_uart_mvp/Core/Src/main.c#L849)의 `0x80U`는 둘째 바이트에서 이어짐 표시 1비트만 검사한다. [857행](../stm32_uart_mvp/Core/Src/main.c#L857)의 `continue`는 이미 읽은 조각 전체에 대해 남은 해석을 생략한다. 이번 192바이트 조각은 헤더 4바이트와 본문 188바이트로 구성된다. 본문은 표본으로 쓰지 않는다.

## 왜 건너뛰나

앞부분을 저장하지 않은 STM32는 이 조각만으로 센서 표본의 경계를 신뢰할 수 없다. 이미 읽은 조각은 진단에만 남기고 다음 패킷을 기다린다. `continue`가 `first_packet = false;`보다 먼저 실행되므로 다음 온전한 보고서에 기존 `already_streaming` 검사를 적용할 수 있다.

| 조건 | 처리 |
| --- | --- |
| 첫 패킷 대기 중, 리셋 요청 전, 길이 5~276, 채널 3의 이어지는 조각 | USB에 `IMU_SKIP,ch=3,len=192,seq=1` 형식으로 표시한 뒤 다음 패킷을 기다린다. 표시의 숫자는 실제 수신값에 따른다 |
| 유효한 다음 패킷이 오지 않음 | `saw_int`는 유지한다. 500 ms 대기 기준 이후 `first_packet_timeout`으로 종료한다. 대기 시작 시각을 갱신하지 않는다 |
| 기동 광고를 이미 수신했거나 리셋을 보냈거나 다른 채널의 조각인 경우 | 기존 형식 검사 유지 |
| 기동이 끝난 뒤 주행 중 센서 데이터 | 기존 파서 유지. 운전 중 조각을 임의로 건너뛰지 않는다 |

**검증 범위**　[실물 3회 기록](../../assets/logs/sensor_design/2026-12-13_sensor_link_09/README.md)에서 194바이트 조각(순번 247)을 건너뛰고 24바이트 패킷(순번 248)을 읽었다. 같은 기동에서 설정 송신 뒤 160 ms 시각에 첫 자이로를 받았다. 35초간 USB와 Wi-Fi 고유 표본 351쌍이 일치했다. 첫 INT가 오지 않을 때 쓰는 자동 리셋은 이 회차에서 실행되지 않았다.
