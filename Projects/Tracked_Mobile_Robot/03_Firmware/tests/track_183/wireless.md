# TRK183 · USB 없이 Wi-Fi로 주행 상태 기록하기

**실물 후속 기록**　[배터리 단독 카펫 비교](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_carpet_12/README.md)와 [16회 판독](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md)을 보존했다. 16회 중 6회만 STM32 종료 사유가 남았다. 이후 속도 목표 형식은 [V2](speed_target_8000.md)로 확장했다.

2026-12-29 · [통합 시험](README.md) · [PC 실행과 재생](../../../04_PC_Serial_Control/tools/monitor_wifi183.md) · [판독기](../../../04_PC_Serial_Control/tools/wifi183.py) · [PC 검사](../../../04_PC_Serial_Control/tests/test_monitor_wifi183.py)

**두 보드 설치와 [정지 상태 실측](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_idle/README.md) 완료.** 기존 두 프로젝트의 `TMR_TRACK183_ENABLED=1`을 사용한다. 추가 전처리 옵션은 없다. 이 변경은 데이터 경로만 다룬다. 보드 전원 공급 방식과 배선은 변경하지 않는다.

## 무엇을 볼 수 있는가

이전 기록에서 ESP32 사유가 `new_offer`여도 STM32의 실제 종료 원인은 `time`이나 `distance`였다. PC는 USB의 종료 행을 함께 봐야 원인을 구분할 수 있었다. ESP32가 수신한 표본을 보관하고 STM32 원인과 ESP32의 회신·정지 확인을 같은 회차에 기록한다.

| 구분 | 기록 내용 | 해석 |
|---|---|---|
| T | 보드 대조, 시작 상태, S0 관련 사유, 명령 번호와 경과, 적용 PWM, 엔코더 CPS·누계, err·drop | STM32 TEL을 받았을 때 ESP32가 본 값이다. 대조용 S41은 구동 중 중단되므로 STALE만으로 구동 중 통신 단절을 판정하지 않는다. |
| K1, IMU_GYRO | J7·J8 전압과 판정, 자이로 세 축 | ESP32의 기존 형식·순서 검사를 거친다. 채널 오류와 순서 이상을 기록한다. |
| D183 | J3·J4 평균, VREFINT·교정값, J5·J6 평균, ADC 지연과 채널 상태, UART IRQ·대기·송신 생략 누계 | 100 ms 블록을 사용한다. 온도는 10블록 평균이 완성될 때만 보낸다. PC는 전압과 추정 온도를 환산한다. 별도 기준이 있어야 ΔA를 표시한다. |
| P | 요청 설정, 진행 단계, DISARM 번호와 회신 시각, 정지 표본 시각, ESP32 사유 | 요청과 실제 PWM을 분리한다. 티켓을 소비하지 않는다. 단계 3은 ESP32에서 정지 표본 두 개를 확인한 기록이다. |
| R183 | STM32의 TRK183 종료 원문과 기동 번호 | 출력 시작·차단·종료 시각, 실제 종료 사유, 마지막 좌우 출력과 순변위를 USB와 동일한 함수로 생성한다. |
| X | 수신 실패, 크기 초과, 순서 이상, CRC 오류 | PC는 손상된 구간의 센서값을 다음 구간에 재사용하지 않는다. |

### 데이터 흐름과 한계

1. STM32가 기존 USART1을 쓴다. ADC·종료 슬롯은 하나씩이며 응답·제어 회신·TEL·자이로·K1·S41 순서를 보존한다. 남는 순서에서 R183을 먼저 보내고 이어서 D183을 보낸다. 대기 중인 ADC를 새 표본으로 바꾸면 생략 수가 증가한다. 두 새 행의 본문에 기존 CRC16을 적용한다.
2. ESP32는 최근 **160개 이벤트**를 RAM에 저장한다. 100 ms마다 T·K1·자이로·D183이 각각 한 번 온다면 약 4초 분량이다. 설정 변경 등으로 더 짧아질 수 있다. 저장 공간은 보통 항목 232바이트 × 160과 응답 3,072바이트를 합해 약 39.3 KiB다. 실제 빌드의 메모리 사용량은 실측 기록에 첨부했다.
3. PC가 `GET /api/track183?boot=0&after=0`으로 시작한다. 응답 첫 줄은 `W183,1,ESP기동,ESP현재ms,최초번호,마지막번호`다. 이후 각 행은 `번호,ESP수신ms,내용`이다. PC는 마지막 번호 다음부터 조회하고, 밀린 페이지를 먼저 복원한다. ESP32 재부팅으로 RAM이 사라지거나 버퍼 범위 밖으로 밀린 부분은 복원할 수 없다.
4. PC가 `wire.jsonl`과 시험별 JSON을 기록한다. Ctrl+C로 종료하면 CSV와 재생용 HTML이 생성된다. 평소 조회 주기는 150 ms, 밀린 페이지의 목표 간격은 25 ms다. 오류가 나면 500 ms 후 같은 위치에서 요청한다. USB의 고속 원시 ADC와 모든 내부 디버깅 행을 무선에 복제하지 않는다.
5. 이 조회에는 ARM·유지·DISARM 전송, 자동 재개, 구동 시간 연장 기능이 없다. 정지 판정은 [기존 1초 기준](stop_window.md)을 유지한다. PWM 0, 정지 증거, 실제 움직임과 전원 차단은 구분한다. 수신 누락을 정지 성공으로 판정하지 않는다.

**실측 경계**　송신 중인 UART 한 행은 중간에 선점할 수 없다. 115200 bps, 8N1에서 100바이트는 약 8.7 ms다. 송신 슬롯의 최대 191바이트는 약 16.6 ms다. 실제 전송 지연, 제어 응답 간격, Wi-Fi 부하, 장시간 누락률은 보드에서 확인해야 한다. 주행 제어와 진단이 UART를 공유하므로 PC 검사 통과만으로 실시간 영향을 확정할 수 없다.

## PC에서 확인한 범위

- [TRK183 모의 시험](test_track183.py) 75건과 무선 기록기 28건, 기존 수동·지면 348건 및 공중·모니터 159건까지 610건이 통과했다. C 상태 기계는 모의 레지스터와 시각으로 실행했다. 실제 보드는 빌드하거나 조작하지 않았다.
- 모의 주행에서 R183의 종료 사유·시각과 기존 USB TRK183 값이 일치했다. 별도 조회 중에는 키 유지가 만료되면 기존 기한 내에 PWM이 0으로 돌아왔다. 두 조회 위치는 서로 독립적이었다.
- 기존 기록을 읽은 뒤 자이로 이벤트 170개를 추가한 검사에서 누락 10개를 검출하고 160개를 회수했다. 손상된 CRC, 기동 변경, 전압 오류, 정지 표본 시간 오류, 오래된 화면과 재연결을 검사했다.
- 기존 USB에서 가져온 ADC 블록의 전류 센서 전압·온도 환산이 같았다. 로컬 HTTP 모의 장치로 기록한 파일과 오프라인 재생 산출물이 일치했다. Chrome에서 재생 화면과 500 ms 후 현재값 숨김을 확인했다.

```sh
# 03_Firmware에서 실행
python3 -m pytest -q -p no:cacheprovider tests/track_183/test_track183.py ../04_PC_Serial_Control/tests/test_monitor_wifi183.py
python3 -m pytest -q -p no:cacheprovider tests/manual_181/test_manual.py tests/ground_pi_179/pivot_cases.py tests/ground_ramp_180/ramp_cases.py
python3 -m pytest -q -p no:cacheprovider tests/air_drive_c48/test_c48.py ../04_PC_Serial_Control/tests/test_monitor_c46.py
```

두 빌드에서 D183·R183·W183과 메모리 사용량을 대조했다. 설치 후 USB와 무선의 같은 표본이 모두 일치했다. USB 판독 종료 후에도 응답 107건을 받았다. 케이블을 뺀 별도 전원 환경과 주행 중 종료 판정은 미검증이다.

## 함수별 기존 코드와 교체 코드

기준은 `9f4587aa`다. 모든 블록은 이미 소스에 적용했다. 기존 파일은 아래에서 해당 범위만 교체하며 새 inc는 소스에서 포함한다. 새 파일을 별도 컴파일하지 않는다.

### 1. uart_mvp_queue_track_adc 선언 · [uart_mvp_protocol.h 반영 후 21~27행](../../stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h#L21-L27)

기존 코드

```c
void uart_mvp_note_boot(uint32_t tag);
void uart_mvp_queue_k1(const k1_voltage_report_t *sample);
```

- **역할** UART 모듈이 받을 ADC 표본 형식을 공개한다.
- **연결** k1_service_poll이 측정값과 진단 정보를 전달한다.
- **변경** K1 전압 외의 전류·온도·시각 정보를 TRK183일 때만 전달하도록 입구를 추가한다.
- **교체 범위** [기존 21~22행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h#L21-L22) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
void uart_mvp_note_boot(uint32_t tag);
#if TMR_TRACK183_ENABLED
void uart_mvp_queue_track_adc(uint32_t seq, uint32_t ms, uint32_t left, uint32_t right,
                              uint32_t ref, unsigned cal, uint32_t temp_l, uint32_t temp_r,
                              uint32_t lag, bool channels_ok);
#endif
void uart_mvp_queue_k1(const k1_voltage_report_t *sample);
```

### 2. 진단 두 슬롯과 CRC · [track183_tx.inc 반영 후 1~60행](../../stm32_uart_mvp/Core/Src/track183_tx.inc#L1-L60)

기존 파일 없음. 기존 USB 큐는 계속 독립적으로 사용한다.

- **역할** track183_seal은 길이와 CRC를 검사하고 uart_mvp_queue_track_adc는 D183을 최신 한 건으로 교체한다. track183_queue_end는 R183을 만들고 track183_take_monitor는 종료부터 꺼낸다.
- **연결** ADC 처리와 air48_trip이 저장한다. uart_tx_poll이 다음 송신 프레임에 복사한다.
- **변경** 센서가 몰릴 때도 종료 근거를 별도 보관하고 제어 응답 큐가 진단으로 차지 않게 한다.
- **교체 범위** 새 파일 [1~60행](../../stm32_uart_mvp/Core/Src/track183_tx.inc#L1-L60) 전체를 추가한다. 기존 파일은 이 블록에서 바꾸지 않는다.

```c
/* Main loop only. One latest ADC block and a separate terminal report.
 * No writes to the control FIFO, command clocks, USB queue or error latch. */
typedef struct {
    char data[192];
    uint16_t len;
} track183_slot_t;
static track183_slot_t track_adc, track_end;
static uint32_t track_skipped;

static void track183_seal(track183_slot_t *slot, int n)
{
    slot->len = 0;
    if (n <= 0 || (size_t)n + 7U > sizeof slot->data ||
        snprintf(slot->data + n, 7U, ",%04X\n", trk_crc(slot->data, (unsigned)n)) != 6) {
        ++track_skipped;
        return;
    }
    slot->len = (uint16_t)(n + 6);
}

void uart_mvp_queue_track_adc(uint32_t seq, uint32_t ms, uint32_t left, uint32_t right,
                              uint32_t ref, unsigned cal, uint32_t temp_l, uint32_t temp_r,
                              uint32_t lag, bool channels_ok)
{
    if (track_adc.len) ++track_skipped;
    int n = snprintf(track_adc.data, sizeof track_adc.data,
        "D183,%lu,%lu,%lu,%lu,%lu,%lu,%u,%lu,%lu,%lu,%u,%lu,%lu,%lu",
        (unsigned long)pair41.msg.stm, (unsigned long)seq, (unsigned long)ms,
        (unsigned long)left, (unsigned long)right, (unsigned long)ref, cal,
        (unsigned long)temp_l, (unsigned long)temp_r, (unsigned long)lag,
        channels_ok ? 1U : 0U, (unsigned long)link_counts[LINK_IRQ],
        (unsigned long)link_waits, (unsigned long)track_skipped);
    track183_seal(&track_adc, n);
}

static void track183_queue_end(int (*format)(char *, unsigned))
{
    if (track_end.len) ++track_skipped;
    char *buf = track_end.data;
    int prefix = snprintf(buf, sizeof track_end.data, "R183,%lu,", (unsigned long)pair41.msg.stm);
    if (prefix <= 0 || prefix > 16) {
        track183_seal(&track_end, 0);
        return;
    }
    unsigned room = sizeof track_end.data - (unsigned)prefix;
    int n = format(buf + prefix, room);
    /* Replace the USB CRLF with the checksum and a single LF. */
    track183_seal(&track_end, n > 2 && (unsigned)n < room ? prefix + n - 2 : 0);
}

static uint16_t track183_take_monitor(void)
{
    track183_slot_t *slot = track_end.len ? &track_end : &track_adc;
    uint16_t n = slot->len;
    if (n) {
        memcpy(s_tx_frame, slot->data, n);
        slot->len = 0;
    }
    return n;
}
```

### 3. 진단 송신부 포함 · [uart_mvp_protocol.c 반영 후 417~426행](https://github.com/pr0ved99/TIL/blob/29e58318be2fe76eed39893e1f1888d2aa4735a3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L417-L426)

기존 코드

```c
static char s_tx_k1[128];
static uint16_t s_tx_k1_len;
static uint32_t s_tx_k1_ms;

int uart_mvp_format_k1(char *out, unsigned size, const k1_voltage_report_t *sample)
{
```

- **역할** UART 파일 안에서 진단 슬롯과 함수를 사용할 수 있게 한다.
- **연결** 앞쪽에 선언된 송신 버퍼와 기동 번호를 사용하고 뒤의 스케줄러가 호출한다.
- **변경** 내부 상태를 파일 밖에 노출하지 않고 TRK183에만 포함한다.
- **교체 범위** [기존 417~422행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L417-L422) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
static char s_tx_k1[128];
static uint16_t s_tx_k1_len;
static uint32_t s_tx_k1_ms;

#if TMR_TRACK183_ENABLED
#include "track183_tx.inc"
#endif

int uart_mvp_format_k1(char *out, unsigned size, const k1_voltage_report_t *sample)
{
```

### 4. uart_mvp_init · [uart_mvp_protocol.c 반영 후 2443~2450행](https://github.com/pr0ved99/TIL/blob/29e58318be2fe76eed39893e1f1888d2aa4735a3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2443-L2450)

기존 코드

```c
#if TMR_K1_RUNTIME_ENABLED
    memset(&pair41, 0, sizeof pair41);
#if TMR_SENSOR_LINK_BENCH_ENABLED
    memset(&dry44, 0, sizeof dry44);
```

- **역할** UART 상태와 송신 큐를 초기화한다.
- **연결** 통신 초기화 시 이전 슬롯과 진단 생략 수를 지운다.
- **변경** 재초기화 전에 대기하던 시험 종료나 센서값이 다음 세션으로 넘어가지 않게 한다.
- **교체 범위** [기존 2433~2436행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2433-L2436) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
#if TMR_K1_RUNTIME_ENABLED
    memset(&pair41, 0, sizeof pair41);
#if TMR_TRACK183_ENABLED
    track_adc.len = track_end.len = 0U;
    track_skipped = 0U;
#endif
#if TMR_SENSOR_LINK_BENCH_ENABLED
    memset(&dry44, 0, sizeof dry44);
```

### 5. k1_service_poll · [k1_runtime.inc 반영 후 499~514행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L499-L514)

기존 코드

```c
  s_k1_last_seq = done.seq;
  s_k1_last_ms = done.ms;
  ++s_k1_stats.processed;
  if (s_k1_voltage.state == K1_INVALID) ++s_k1_stats.invalid_blocks;
}
```

- **역할** DMA로 완성된 ADC 블록을 검증하고 채널 통계와 판정을 갱신한다.
- **연결** 이미 계산한 J3·J4, 온도 누계, 기준 전압, 완료 순번과 지연을 송신부로 전달한다.
- **변경** USB와 동일한 반올림을 적용한다. 10블록이 모이기 전에는 두 온도에 UINT32_MAX를 넣어 부분 평균을 구분한다.
- **교체 범위** [기존 499~503행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/k1_runtime.inc#L499-L503) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
  s_k1_last_seq = done.seq;
  s_k1_last_ms = done.ms;
  ++s_k1_stats.processed;
  if (s_k1_voltage.state == K1_INVALID) ++s_k1_stats.invalid_blocks;
#if TMR_TRACK183_ENABLED
  if (valid) {
    const bool full = s_temp_adc.blocks == TEMP_BLOCKS_PER_WINDOW;
    const uint32_t n = TEMP_SAMPLES_PER_WINDOW;
    uart_mvp_queue_track_adc(done.seq, done.ms, s_current_adc.pc0_x100,
        s_current_adc.pc1_x100, block.vrefint_x100, s_k1_cal,
        full ? (s_temp_adc.pc2_sum * 100U + n / 2U) / n : UINT32_MAX,
        full ? (s_temp_adc.pc3_sum * 100U + n / 2U) / n : UINT32_MAX,
        lag, air48_channels_ok);
  }
#endif
}
```

### 6. air48_trip · [air48.inc 반영 후 59~65행](https://github.com/pr0ved99/TIL/blob/29e58318be2fe76eed39893e1f1888d2aa4735a3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L59-L65)

기존 코드

```c
    }
    pair41_clear();
}
```

- **역할** 구동을 멈추고 상태 및 종료 시각을 정리한다.
- **연결** 출력을 차단하고 페어 정보를 정리한 뒤 trk_log로 별도 R183을 만든다.
- **변경** USB용 log_pending을 소비하지 않고 같은 종료 사유와 마지막 적용값을 무선에도 남긴다.
- **교체 범위** [기존 59~61행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L59-L61) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
    }
    pair41_clear();
#if TMR_TRACK183_ENABLED
    /* Capture after the outputs are off, independently of the USB log reader. */
    track183_queue_end(trk_log);
#endif
}
```

### 7. uart_tx_poll · [uart_mvp_protocol.c 반영 후 587~596행](https://github.com/pr0ved99/TIL/blob/29e58318be2fe76eed39893e1f1888d2aa4735a3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L587-L596)

기존 코드

```c
    else {
        length = pair41_offer((char *)s_tx_frame, sizeof s_tx_frame, now_ms);
        if (!length) return;
    }
```

- **역할** 다음 비동기 UART 전송을 선택한다.
- **연결** 제어 응답과 기존 정기 전송, pair41_offer가 보낼 것이 없을 때 진단 슬롯을 조회한다.
- **변경** 수신 중인 명령이나 동기화 실패가 있으면 진단을 보류한다. 송신 중인 행의 직렬 전송 시간은 남는다.
- **교체 범위** [기존 583~586행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L583-L586) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
    else {
        length = pair41_offer((char *)s_tx_frame, sizeof s_tx_frame, now_ms);
#if TMR_TRACK183_ENABLED
        /* Monitoring never reserves a response slot or delays a queued control frame. */
        if (!length && link_synced && !s_rx_desync_pending &&
            s_rx_line_mode == UART_RX_COLLECT && !s_line_len && !ring_buffer_available(&s_rx_rb))
            length = track183_take_monitor();
#endif
        if (!length) return;
    }
```

### 8. 이력 저장 및 페이지 생성 · [track183_history.inc 반영 후 1~89행](../../esp32_wifi_link/main/bench/track183_history.inc#L1-L89)

기존 파일 없음. 기존 상태 조회는 가장 최근 값만 제공했다.

- **역할** history183_next_locked가 다음 슬롯을 잡고 history183_line_locked와 history183_tel_locked가 행을 저장한다. history183_diag는 CRC를 검증하고 history183_page는 번호순으로 복사한다.
- **연결** UART 수신과 시험 상태 발행이 생산자다. HTTP 작업이 조회 시점의 마지막 번호까지 읽는다.
- **변경** 고정 크기 큐를 사용해 메모리 사용량을 제한한다. 개별 항목만 잠금 안에서 복사하고 페이지 생성 중 덮어쓰기가 발생하면 재조회하게 한다.
- **교체 범위** 새 파일 [1~89행](../../esp32_wifi_link/main/bench/track183_history.inc#L1-L89) 전체를 추가한다. 기존 파일은 이 블록에서 바꾸지 않는다.

```c
/* TRK183 read-only history. The UART task appends under s_stm_lock. HTTP
 * copies one entry at a time and releases the lock before formatting/I/O. */
enum { HISTORY183_CAP = 160, HISTORY183_PAGE = 3072 };
typedef struct {
    uint64_t rx_ms;
    char text[224];
} history183_item_t;
static history183_item_t history183[HISTORY183_CAP];
static uint64_t history183_head;

static history183_item_t *history183_next_locked(void)
{
    history183_item_t *item = &history183[history183_head % HISTORY183_CAP];
    item->rx_ms = (uint64_t)esp_timer_get_time() / 1000U;
    ++history183_head;
    return item;
}

static void history183_line_locked(const char *line)
{
    history183_item_t *item = history183_next_locked();
    size_t n = strlen(line);
    if (n >= sizeof item->text) strcpy(item->text, "X,size");
    else memcpy(item->text, line, n + 1U);
}

static void history183_tel_locked(const stm_telemetry_t *t)
{
    history183_item_t *item = history183_next_locked();
    const char *pair = pair41.state ? pair41.state : "WAIT";
    if (!strcmp(pair, "MATCH") || !strcmp(pair, "CHECK")) {
        if (strcmp(s_stm_startup_status, "READY")) pair = "STARTUP";
        else if (item->rx_ms - pair41.received >= SENSOR41_ECHO) pair = "STALE";
    }
    int n = snprintf(item->text, sizeof item->text,
        "T,%" PRIu32 ",%s,%s,%" PRIu32 ",%s,%s,%" PRIu32 ",%" PRIu32
        ",%" PRIi32 ",%" PRIi32 ",%u,%" PRIu32 ",%" PRIi32 ",%" PRIi32
        ",%" PRId64 ",%" PRId64 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32,
        pair41.stm, s_stm_startup_status, pair, t->t_ms, t->state, t->reason,
        t->last_seq, t->command_age_ms, t->left_pwm, t->right_pwm,
        (unsigned)t->encoder_valid, t->encoder_t_ms, t->left_cps, t->right_cps,
        t->left_count, t->right_count, t->err, t->drop, s_stm_tel_count);
    if (n <= 0 || (size_t)n >= sizeof item->text) strcpy(item->text, "X,tel");
}

/* No diagnostic payload goes through command parsing or refreshes any lease. */
static void history183_diag(const char *line)
{
    size_t n = strlen(line);
    char crc[5];
    bool ok = n > 10 && n < 192 && line[n - 5] == ',';
    if (ok) {
        snprintf(crc, sizeof crc, "%04X", trk_crc(line, (unsigned)n - 5U));
        ok = !strcmp(crc, line + n - 4);
    }
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    history183_line_locked(ok ? line : "X,crc");
    xSemaphoreGive(s_stm_lock);
}

/* Cursor is private to the caller. Zero boot requests the oldest available
 * record. A reboot yields a different boot ID and starts a fresh segment. */
static int history183_page(char *dst, size_t size, uint32_t boot, uint64_t after)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    uint64_t last = history183_head;
    uint64_t now = (uint64_t)esp_timer_get_time() / 1000U;
    xSemaphoreGive(s_stm_lock);
    uint64_t first = last < HISTORY183_CAP ? 1U : last - HISTORY183_CAP + 1U;
    if (boot != s_boot_id) after = 0;
    if (after > last) return -1;
    int n = snprintf(dst, size, "W183,1,%" PRIu32 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",
                     s_boot_id, now, first, last);
    if (n < 0 || (size_t)n >= size) return -1;
    for (uint64_t id = after < first ? first : after + 1U; id <= last; ++id) {
        history183_item_t item;
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
        bool overrun = history183_head - id >= HISTORY183_CAP;
        if (!overrun) item = history183[(id - 1U) % HISTORY183_CAP];
        xSemaphoreGive(s_stm_lock);
        if (overrun) return -1; /* Retry against the new oldest record. */
        int len = snprintf(dst + n, size - n, "%" PRIu64 ",%" PRIu64 ",%s\n",
                           id, item.rx_ms, item.text);
        if (len < 0) return -1;
        if ((size_t)len >= size - n) break;
        n += len;
    }
    return n;
}
```

### 9. 이력 모듈 포함 · [wifi_link_main.c 반영 후 406~413행](../../esp32_wifi_link/main/wifi_link_main.c#L406-L413)

기존 코드

```c
    return k1_append_json(json, capacity, offset + (size_t)more, &k1, uptime_ms, tel.t_ms, fresh);
}

static esp_err_t page_get(httpd_req_t *req)
```

- **역할** 상태 구조체를 볼 수 있는 위치에 이력 코드를 둔다.
- **연결** 기존 상태 형식과 보드 대조 자료를 사용한다.
- **변경** 기존 status_json 형식과 그 응답 버퍼 크기를 보존한다.
- **교체 범위** [기존 406~409행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L406-L409) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
    return k1_append_json(json, capacity, offset + (size_t)more, &k1, uptime_ms, tel.t_ms, fresh);
}

#if TMR_TRACK183_ENABLED
#include "bench/track183_history.inc"
#endif

static esp_err_t page_get(httpd_req_t *req)
```

### 10. k1_clear · [wifi_link_main.c 반영 후 2214~2222행](../../esp32_wifi_link/main/wifi_link_main.c#L2214-L2222)

기존 코드

```c
static void k1_clear(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_stm_k1 = (stm_k1_t){0};
#if TMR_DRIVE_LINK_ENABLED
    preview_revoke_locked("k1_lost");
```

- **역할** 신뢰할 수 없는 전압 상태를 지운다.
- **연결** 수신 오류 처리와 기존 페어 무효화 경로에서 호출한다.
- **변경** PC에도 X,rx를 전달해 과거 전압을 재사용하지 않게 한다.
- **교체 범위** [기존 2200~2205행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2200-L2205) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
static void k1_clear(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_stm_k1 = (stm_k1_t){0};
#if TMR_TRACK183_ENABLED
    history183_line_locked("X,rx");
#endif
#if TMR_DRIVE_LINK_ENABLED
    preview_revoke_locked("k1_lost");
```

### 11. stm_accept_k1 · [wifi_link_main.c 반영 후 2249~2265행](../../esp32_wifi_link/main/wifi_link_main.c#L2249-L2265)

기존 코드

```c
        if (!delta || delta > INT32_MAX || !dt || dt > INT32_MAX) {
            s_stm_k1.valid = false;
            s_stm_k1.reason = NULL;
            xSemaphoreGive(s_stm_lock);
            return;
        }
        if (delta != 1U) next.reason = NULL;
    }
    s_stm_k1 = next;
    xSemaphoreGive(s_stm_lock);
}
```

- **역할** 전압의 유효성과 순번을 검사한다.
- **연결** UART에서 읽은 K1을 검증한 뒤 이력에 넘긴다.
- **변경** 중복과 역순은 X,order로, 건너뛴 표본은 X,gap으로 남긴다. 무효 전압이 정상으로 보이는 것을 방지한다.
- **교체 범위** [기존 2232~2242행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2232-L2242) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
        if (!delta || delta > INT32_MAX || !dt || dt > INT32_MAX) {
            s_stm_k1.valid = false;
            s_stm_k1.reason = NULL;
#if TMR_TRACK183_ENABLED
            history183_line_locked("X,order");
#endif
            xSemaphoreGive(s_stm_lock);
            return;
        }
        if (delta != 1U) next.reason = NULL;
    }
    s_stm_k1 = next;
#if TMR_TRACK183_ENABLED
    history183_line_locked(next.reason ? line : "X,gap");
#endif
    xSemaphoreGive(s_stm_lock);
}
```

### 12. stm_accept_gyro · [wifi_link_main.c 반영 후 2291~2298행](../../esp32_wifi_link/main/wifi_link_main.c#L2291-L2298)

기존 코드

```c
    const uint32_t delta = gyro.rx_ms - s_stm_gyro.rx_ms;
    if (!s_stm_gyro.valid || (delta > 0U && delta <= INT32_MAX)) {
        s_stm_gyro = gyro;
    }
    xSemaphoreGive(s_stm_lock);
```

- **역할** 새 자이로 표본을 검사하고 게시한다.
- **연결** 기존 시각 검사를 통과한 IMU_GYRO만 저장한다.
- **변경** PC는 수신한 전체 자이로를 별도 CSV로 보전하고 TEL 시각에 맞춰 각속도를 표시한다.
- **교체 범위** [기존 2268~2272행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2268-L2272) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
    const uint32_t delta = gyro.rx_ms - s_stm_gyro.rx_ms;
    if (!s_stm_gyro.valid || (delta > 0U && delta <= INT32_MAX)) {
        s_stm_gyro = gyro;
#if TMR_TRACK183_ENABLED
        history183_line_locked(line);
#endif
    }
    xSemaphoreGive(s_stm_lock);
```

### 13. stm_uart_handle_line · 진단 분기 · [wifi_link_main.c 반영 후 2595~2605행](../../esp32_wifi_link/main/wifi_link_main.c#L2595-L2605)

기존 코드

```c
static void stm_uart_handle_line(const char *line)
{
#if TMR_ESP_DUTY_BENCH_ENABLED
    if (!strncmp(line, "S41", 3U)) {
        pair41_accept(line);
```

- **역할** STM32 수신 행의 용도를 구분한다.
- **연결** D183과 R183을 history183_diag에 넘긴 뒤 처리를 마친다.
- **변경** 센서 기록이 시험 응답으로 해석되거나 구동 명령의 유효시간을 갱신하지 않게 한다.
- **교체 범위** [기존 2569~2573행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2569-L2573) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
static void stm_uart_handle_line(const char *line)
{
#if TMR_TRACK183_ENABLED
    if (!strncmp(line, "D183,", 5U) || !strncmp(line, "R183,", 5U)) {
        history183_diag(line);
        return;
    }
#endif
#if TMR_ESP_DUTY_BENCH_ENABLED
    if (!strncmp(line, "S41", 3U)) {
        pair41_accept(line);
```

### 14. stm_uart_handle_line · TEL 저장 · [wifi_link_main.c 반영 후 2676~2683행](../../esp32_wifi_link/main/wifi_link_main.c#L2676-L2683)

기존 코드

```c
    wifi_control_cleanup_locked();
#endif
    const uint32_t count = ++s_stm_tel_count;
    xSemaphoreGive(s_stm_lock);

```

- **역할** 검증된 실제 출력을 수신 순서대로 게시한다.
- **연결** TEL 처리 후 누계를 올리고 같은 잠금 안에서 보드 대조 상태와 엔코더를 저장한다.
- **변경** PC 조회 간격보다 짧게 존재한 상태도 최근 이력에서 회수할 수 있게 한다.
- **교체 범위** [기존 2644~2648행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2644-L2648) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
    wifi_control_cleanup_locked();
#endif
    const uint32_t count = ++s_stm_tel_count;
#if TMR_TRACK183_ENABLED
    history183_tel_locked(&parsed);
#endif
    xSemaphoreGive(s_stm_lock);

```

### 15. pv_publish_locked · [bench_web.inc 반영 후 66~91행](../../esp32_wifi_link/main/bench/bench_web.inc#L66-L91)

기존 코드

```c
    } else if (dp.phase == DP_ABORTED && p->stage == 2) {
        p->first = dp.zero_tick;
        p->second = dp.last_tel_tick;
        p->stage = 3;
    }
}
```

- **역할** 브라우저용 시험 단계와 정지 회신 증거를 갱신한다.
- **연결** 이미 검증한 단계와 설정, 정지 번호와 시각을 같은 시험 번호의 P 행에 넣는다.
- **변경** 회차·단계·설정이 달라질 때만 기록한다. 조회 중 시험 티켓을 만들지 않고 요청값과 STM32의 실제 종료를 분리한다.
- **교체 범위** [기존 66~71행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L66-L71) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
    } else if (dp.phase == DP_ABORTED && p->stage == 2) {
        p->first = dp.zero_tick;
        p->second = dp.last_tel_tick;
        p->stage = 3;
    }
#if TMR_TRACK183_ENABLED
    /* Log transitions and requested settings, never browser tickets. */
    static uint32_t previous_base;
    static unsigned previous_stage, previous_phase;
    static char previous_plan[TRK_LEN + 1];
    const char *plan = preview_owner.plan.track.text;
    if (dp.base && (previous_base != dp.base || previous_stage != p->stage ||
        previous_phase != dp.phase || strcmp(previous_plan, plan))) {
        previous_base = dp.base;
        previous_stage = p->stage;
        previous_phase = dp.phase;
        memcpy(previous_plan, plan, sizeof previous_plan);
        history183_item_t *item = history183_next_locked();
        int n = snprintf(item->text, sizeof item->text,
            "P,%" PRIu32 ",%" PRIu32 ",%u,%u,%" PRIu32 ",%" PRIu32 ",%" PRIu32
            ",%" PRIu32 ",%s,%s", p->stm, dp.base, (unsigned)dp.phase, p->stage,
            p->stop, p->ack, p->first, p->second, plan, dp.failure ? dp.failure : "-");
        if (n <= 0 || (size_t)n >= sizeof item->text) strcpy(item->text, "X,proof");
    }
#endif
}
```

### 16. history183_get · [track183_http.inc 반영 후 1~29행](../../esp32_wifi_link/main/bench/track183_http.inc#L1-L29)

기존 파일 없음. 이전에는 이력 조회 경로가 없었다.

- **역할** 조회 위치와 기동 번호를 검사하고 이력 페이지를 응답한다.
- **연결** 읽기 전용 HTTP 요청을 history183_page에 전달한다.
- **변경** 잘못된 숫자나 범위는 거절한다. 캐시를 금지하고 하나의 제한된 페이지를 돌려준다.
- **교체 범위** 새 파일 [1~29행](../../esp32_wifi_link/main/bench/track183_http.inc#L1-L29) 전체를 추가한다. 기존 파일은 이 블록에서 바꾸지 않는다.

```c
/* Called only by the HTTP server task. A bounded page avoids streaming an
 * entire backlog on the WebSocket server. No owner, session or UART writes. */
static esp_err_t history183_get(httpd_req_t *req)
{
    static char page[HISTORY183_PAGE];
    char query[48];
    uint32_t boot = 0;
    uint64_t after = 0;
    if (httpd_req_get_url_query_len(req)) {
        if (httpd_req_get_url_query_str(req, query, sizeof query) != ESP_OK ||
            strncmp(query, "boot=", 5)) return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "cursor");
        const char *p = query + 5;
        if (!wifi_command_parse_u32(&p, &boot) || strncmp(p, "&after=", 7))
            return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "boot");
        p += 7;
        if (!*p) return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "after");
        while (*p) {
            unsigned digit = (unsigned)(*p++ - '0');
            if (digit > 9 || after > (UINT64_MAX - digit) / 10U)
                return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "after");
            after = 10U * after + digit;
        }
    }
    int n = history183_page(page, sizeof page, boot, after);
    if (n < 0) return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "cursor");
    httpd_resp_set_type(req, "text/plain");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    return httpd_resp_send(req, page, n);
}
```

### 17. HTTP 처리 함수 포함 · [wifi_link_main.c 반영 후 903~912행](../../esp32_wifi_link/main/wifi_link_main.c#L903-L912)

기존 코드

```c
#if TMR_ESP_DUTY_BENCH_ENABLED
static esp_err_t room_csv_get(httpd_req_t *req);
#endif

static void server_start(uint16_t max_clients)
{
```

- **역할** HTTP 서버가 이력 요청 함수를 참조하게 한다.
- **연결** 서버 생성 코드 앞에서 처리기를 준비한다.
- **변경** 기존 프로필이 이 경로를 등록하지 않도록 TRK183 빌드에 한정한다.
- **교체 범위** [기존 899~904행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L899-L904) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
#if TMR_ESP_DUTY_BENCH_ENABLED
static esp_err_t room_csv_get(httpd_req_t *req);
#endif

#if TMR_TRACK183_ENABLED
#include "bench/track183_http.inc"
#endif

static void server_start(uint16_t max_clients)
{
```

### 18. server_start · [wifi_link_main.c 반영 후 947~955행](../../esp32_wifi_link/main/wifi_link_main.c#L947-L955)

기존 코드

```c
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &page_uri));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &status_uri));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &ws_uri));
```

- **역할** 페이지와 상태·제어용 주소를 서버에 등록한다.
- **연결** PC 기록기가 /api/track183으로 읽는다.
- **변경** GET 전용 이력 경로를 별도로 등록한다. 기존 /api/status와 제어 WebSocket은 유지한다.
- **교체 범위** [기존 939~941행](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L939-L941) 전체를 아래 블록으로 바꾼다. 앞뒤 코드는 유지한다.

```c
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &page_uri));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &status_uri));
#if TMR_TRACK183_ENABLED
    const httpd_uri_t history_uri = {
        .uri = "/api/track183", .method = HTTP_GET, .handler = history183_get
    };
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &history_uri));
#endif
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &ws_uri));
```
