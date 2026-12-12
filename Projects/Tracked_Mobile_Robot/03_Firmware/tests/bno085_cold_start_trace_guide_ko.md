# BNO085 냉기동 진단 · STM32 USB 벤치

**12/13 이력 안내**　기동 추적 뒤 준비 알림을 기다리는 방식으로 변경했다. [근거](../../docs/verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md) 아래는 적용 당시 기록이다. 재입력할 필요가 없다.

12/09에는 B2 리셋 3회 모두 첫 자이로가 왔고, USB 전원 재연결 3회는 설정 송신 성공 뒤 `no_report_1s`로 끝났다. 오늘 엔코더 펌웨어의 실행 중 캡처에도 자이로 줄이 없었다. 이 캡처는 기동 후 한참 지나 시작했다. [기존 6회 원문](../../assets/logs/sensor_design/2026-12-09_bno085/bno085_restart_events.txt) · [12/12 실행 중 원문](../../assets/logs/sensor_design/2026-12-12_bno085/running_before_reset_190700_433192.log)

## 입력 방법

[main.c](../stm32_uart_mvp/Core/Src/main.c)의 활성 ADC 벤치 안에 아래 내용을 한 묶음으로 추가하고 저장한다. 기존 줄은 유지한다. 위치는 저장 전 실제 파일의 줄 번호와 검색할 문자열로 표시했다. 보드 조작은 코드 확인 뒤 별도 단계에서 진행한다.

첫 수신 → 설정 요청 송신 결과 → 제어 패킷 → 첫 자이로 또는 실패 시각을 STM32의 같은 ms 시계로 저장한다. 실제로 읽힌 순서를 기록하며 센서 초기화를 기다리는 지연이나 재요청을 넣지 않는다. 앞선 패킷으로 버퍼가 가득 차도 마지막 한 칸에는 성공 또는 실패가 남는다. 추가 기동 로그는 RAM에 먼저 쓰고 기존 ADC가 유효 블록을 내는 동안 나중에 USB로 한 줄씩 출력한다. 코드 위치는 다음과 같다.

### 기동 기록을 RAM에 보관하고 한 줄씩 출력하는 함수

기존 408행 · 기존 `/* 한 번 호출할 때 패킷 하나까지 수신하고 자이로 한 줄까지 출력한다. */` 주석 바로 **위**.

```c
enum { IMU_BOOT_EVENTS = 16, IMU_BOOT_PREFIX = 13 };
static struct {
  const char *event;
  uint32_t ms;
  uint8_t size;
  uint8_t prefix[IMU_BOOT_PREFIX];
} imu_boot_log[IMU_BOOT_EVENTS];

static unsigned imu_boot_count;
static unsigned imu_boot_dropped;
static bool imu_boot_done;

static void imu_boot_save(const char *event, uint32_t ms,
                          const uint8_t *data, size_t size, bool terminal)
{
  if (imu_boot_done) {
    return;
  }
  /* 마지막 한 칸은 첫 자이로 또는 오류용이다. */
  if (!terminal && imu_boot_count == IMU_BOOT_EVENTS - 1U) {
    ++imu_boot_dropped;
    return;
  }
  unsigned i = imu_boot_count++;
  size_t n = size < IMU_BOOT_PREFIX ? size : IMU_BOOT_PREFIX;
  imu_boot_log[i].event = event;
  imu_boot_log[i].ms = ms;
  imu_boot_log[i].size = (uint8_t)n;
  for (size_t k = 0; k < n; ++k) {
    imu_boot_log[i].prefix[k] = data[k];
  }
  imu_boot_done = terminal;
}

static void imu_boot_emit(uint32_t block)
{
  if (!imu_boot_done || block < 20U) {
    return;
  }
  unsigned i = (block - 20U) % 50U;
  if (i >= imu_boot_count) {
    return;
  }

  static const char hex[] = "0123456789ABCDEF";
  char prefix[2U * IMU_BOOT_PREFIX + 1U];
  unsigned n = imu_boot_log[i].size;
  for (unsigned k = 0; k < n; ++k) {
    uint8_t b = imu_boot_log[i].prefix[k];
    prefix[2U * k] = hex[b >> 4];
    prefix[2U * k + 1U] = hex[b & 15U];
  }
  prefix[2U * n] = '\0';

  char line[120];
  int len = snprintf(line, sizeof line,
                     "IMU_BOOT,i=%u,n=%u,drop=%u,ms=%lu,event=%s,hex=%s\r\n",
                     i, imu_boot_count, imu_boot_dropped,
                     (unsigned long)imu_boot_log[i].ms,
                     imu_boot_log[i].event, prefix);
  if (len > 0 && (size_t)len < sizeof line) {
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)len, 15U);
  }
}
```

### imu_poll_gyro · 일반 입력 채널 외의 수신 패킷

기존 438행 · `if (header[2] != 3U) {` **안**, 기존 `return NULL;` 바로 위.

```c
      imu_boot_save("rx", HAL_GetTick(), packet, length, false);
```

### imu_poll_gyro · 첫 유효 자이로

기존 473행 · 자이로 한 줄을 UART에 보낸 뒤의 `cursor += 10U;` 바로 **위**.

```c
    imu_boot_save("first_gyro", rx_ms, report, 10U, true);
```

### main · 첫 인터럽트 타임아웃

기존 533행 · 첫 인터럽트를 기다리는 분기의 `"IMU_PKT,INT_TIMEOUT`을 출력하는 `imu_len = snprintf(...` 줄 바로 **위**.

```c
    imu_boot_save("first_int_timeout", HAL_GetTick(), NULL, 0U, false);
```

### main · 첫 I²C 수신 실패

기존 540행 · `"IMU_PKT,READ_FAIL=%u`를 출력하는 두 줄짜리 `imu_len = snprintf(...`의 첫 줄 바로 **위**.

```c
      imu_boot_save("first_read_fail", HAL_GetTick(), NULL, 0U, false);
```

### main · 처음 읽은 패킷

기존 544행 · `unsigned continuation = (unsigned)packet[1] >> 7;` 바로 **아래**.

```c
      size_t captured = (length >= 4U && length <= sizeof packet) ? length : 4U;
      imu_boot_save("first_rx", HAL_GetTick(), packet, captured, false);
```

### main · 자이로 설정 송신 결과

기존 575행 · `HAL_I2C_Master_Transmit(...)` 호출 다음, `if (gyro_tx == HAL_OK) {` 바로 **위**.

```c
  imu_boot_save(gyro_tx == HAL_OK ? "set_tx_ok" : "set_tx_fail", HAL_GetTick(),
                gyro_request, sizeof gyro_request, gyro_tx != HAL_OK);
```

### main · 첫 표본 이전의 오류 또는 1초 타임아웃

기존 623행 · `if (reason != NULL) {` 안의 `gyro_stream_enabled = false;` 바로 **위**.

```c
          imu_boot_save(reason, HAL_GetTick(), NULL, 0U, true);
```

### main · 유효 ADC 블록 처리 끝

기존 740행 · ADC 블록 루프 아래쪽 `last_block = block;` 바로 **위**.

```c
    imu_boot_emit(block);
```

## UART 판독

- `IMU_BOOT`의 `i`는 0부터 시작하는 사건 순번, `n`은 저장한 건수, `drop`은 공간 부족으로 생략한 사건 수다. `ms`는 사건 당시 MCU 시각이다. 첫 표본 또는 오류 이후, ADC 블록 20부터 최대 16줄을 블록당 한 줄씩 출력하고 50블록마다 같은 순번을 재출력한다. 명목 100 ms/블록에서 각각 약 2초와 5초다. 한 부팅 안에서 같은 순번을 중복 집계하지 않는다. ADC가 멈춰 출력이 끝나지 않았으면 RAM의 `imu_boot_log`와 `imu_boot_count`에서도 확인할 수 있다.
- `first_rx`, `rx`, `set_tx_ok` 및 `set_tx_fail`의 `hex`에는 SHTP 헤더부터 최대 13바이트가 있다. 바이트 0~1은 길이·연속 비트, 2는 채널, 3은 순번이다. 그다음이 페이로드다. `set_tx_*`는 호스트가 시도한 요청이고, `first_gyro`의 `hex`만 헤더를 제외한 자이로 보고서 10바이트다. 읽기 실패나 타임아웃에는 `hex`가 비어 있다.
- 기동 시 채널 0의 광고, 채널 1의 리셋 알림, 채널 2의 SH-2 초기화 메시지를 구분한다. 설정 송신 뒤에는 채널 2의 Get Feature Response(`FC`)에서 해당 센서 ID(`02`)와 보고 주기를 대조한다. 요청한 간격은 100,000 µs다. 수신 간격 필드는 전체 패킷의 바이트 9~12, 리틀엔디언이다. 연속 비트가 설정됐거나 길이가 부족하면 단일 설정 응답으로 판정할 수 없다. CEVA BNO08X Datasheet 1000-3927 v1.17의 §5.2.1 및 §5.2.2는 인쇄/PDF 43~44쪽, 명령 ID 표는 24쪽 Fig. 1-30이다. [기동과 설정 순서](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf#page=43) · [채널과 보고서 ID](https://www.ceva-ip.com/wp-content/uploads/BNO080_085-Datasheet.pdf#page=24)
- 한 제어 패킷에 여러 보고서가 묶이면 13바이트 뒤의 보고서는 보이지 않을 수 있다. 첫 자이로 또는 첫 오류에서 수집을 닫으므로 그 뒤에 도착한 응답도 이번 판독 범위 밖이다. 설정 응답의 식별자와 주기 위치는 CEVA SH-2 구현의 `GetFeatureResp_t`와도 대조했다. [CEVA 응답 구조와 복수 보고서 처리](https://github.com/ceva-dsp/sh2/blob/main/sh2.c)
- **진단 기록의 통과 기준**은 한 기동의 `i=0…n−1`과 `drop=0`, 최초 수신 또는 수신 실패, 설정 송신 결과 및 첫 자이로 또는 구체적인 실패가 있고 같은 부팅의 ADC·ENC가 계속되는 것이다. `first_gyro`는 센서 수신 성공, `no_report_1s`는 정해진 시간 내 첫 표본 수신 실패다. 후자도 진단 자료로 보존한다. 센서가 보냈지만 MCU가 읽지 못한 패킷과 실제 버스 신호는 이 기록만으로 판정할 수 없다. 원인 수정과 냉기동 반복 통과는 다음 시험에서 확인한다.

## 입력 전 PC 검증

12/12에 가이드의 C 코드 아홉 곳을 실제 소스의 임시 복사본과 대조했다. PC용 모의 UART로 성공, 설정 송신 실패, 기록 공간 초과 뒤 타임아웃을 실행해 종료 전 추가 UART 출력 0건, 마지막 사건 보존, 13바이트 제한 및 동일 기록의 재출력을 확인했다. MCU 빌드와 실물 부팅 시각·ADC 연속성은 적용 후 확인한다.
