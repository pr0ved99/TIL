# TRK183 주행 중 K1 전압 표본과 자이로의 UART 전송 순서

2026-12-31 · [STM32 소스](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) · [카펫 3차 실측과 재생](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_03/README.md) · [PC 검사](../track_183/test_k1_priority.py) · [C 부하 모형](../track_183/k1_priority_host.c)

**STM32 소스에 반영했고 사용자 Debug 빌드에서 호출까지 확인했다.** 아래 코드는 비교용이다. 다시 입력할 필요가 없다. ESP32와 브라우저는 그대로다. 사용자 Run과 [카펫 4차 기록](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_04/README.md)을 확인했다.

## 왜 바꿨나

카펫 3차에서 양쪽 궤도가 출발했다. 614 ms 뒤 ESP32가 전압 표본의 순번 단절을 감지해 `k1_changed`로 멈췄다. 544번의 USB 전압은 전단 12.514 V, 후단 12.515 V였다. 같은 블록의 D183 진단은 ESP32에 도착했지만 K1 줄은 빠졌다.

- [앞선 미기동](dispatch_wake.md)에서는 ESP32가 웹 목표를 받은 뒤 STM32로 보내기까지의 대기를 줄였다. 이번에는 STM32가 ESP32로 상태를 보내는 순서만 바꾼다.
- 기존 순서는 응답 → TEL → 자이로 → K1이었다. 회신 두 줄·TEL·자이로 563바이트를 연속으로 보내는 시간만 약 48.87 ms다. K1 전송을 시작할 수 있는 50 ms까지 약 1.13 ms가 남는다. 전송 사이에 작업이 밀리면 K1이 폐기될 수 있다. 실제 폐기 분기를 실행한 시각은 측정하지 못했다.
- 자이로가 오히려 먼저 들어오는 기동도 있었다. K1을 무조건 먼저 보내면 아직 유효한 자이로가 기다리다가 만료된다. 두 표본의 나이와 자이로 전송 시간을 함께 본다.

## 바뀐 동작

`uart_mvp_process()`가 `uart_tx_poll()`을 호출한다. 먼저 기존 정지 감시와 전송 중인 프레임 처리를 거친다. 송신 대기열에서 일반 응답, 전송 가능한 시험 회신, TEL을 고른 뒤에야 두 센서의 순서를 판단한다. K1과 자이로는 각각 가장 최근 표본 한 건만 보관한다.

| 조건 | 동작 |
|---|---|
| TRK183이 꺼져 있거나 시험이 비활성 | 기존 자이로 우선 순서 유지 |
| 한쪽만 대기 | 그 표본의 유효시간 확인 후 전송 |
| 두 표본 모두 유효하고 K1이 더 오래됐거나 동시 | K1 먼저 |
| 자이로가 더 오래됐고 먼저 보내도 K1이 50 ms 안에 시작 가능 | 자이로 먼저 |
| 자이로가 더 오래됐지만 예상 전송 후 K1이 50 ms 초과 | K1 먼저 |
| 한쪽만 만료 | 유효한 표본을 먼저 처리한다. 만료된 표본은 기존 폐기 조건을 적용한다. |
| 둘 다 만료 | 양쪽 모두 보내지 않는다. 한 번의 송신 선택에서 한 슬롯씩 정리한다. |

**계산 예시**　USART1은 [115200 baud, 8N1](../../stm32_uart_mvp/Core/Src/usart.c#L43-L46)이다. 시작 1비트·데이터 8비트·정지 1비트로 한 바이트당 10비트가 필요하다. 68바이트는 약 5.90 ms이므로 정수 계산에서는 올림해 6 ms를 쓴다.

- K1이 45 ms, 자이로가 19 ms 기다렸으면 K1을 먼저 보낸다. 자이로부터 보내면 K1의 예상 시작 시점은 51 ms가 된다.
- K1이 40 ms, 자이로가 48 ms 기다렸으면 자이로를 먼저 보낸다. K1은 약 46 ms에 시작할 수 있다.
- K1이 44 ms, 자이로가 46 ms 기다렸을 때 69바이트라면 6 ms, 70바이트라면 7 ms다. 전자는 자이로를 먼저 보내고 후자는 K1을 먼저 보낸다.

여기서 50 ms는 **송신 시작 시점의 표본 나이**다. 이미 시작한 프레임은 중간에 끊지 않는다. 상위 응답이 추가되거나 다음 호출이 늦어지면 여전히 만료될 수 있다. 전송 도중 멈춘 UART에 대한 100 ms 감시, 목표 유효시간 200 ms, K1 전압·순번 검사, 비상정지, PI 계산은 유지한다.

## 소스 변경 내역

기존 행 번호는 Git `21271cef` 기준이다. UART 링크는 반영 당시 `a4fef447`의 파일에 맞췄다. 각 코드 블록은 해당 범위 전체다.

### 1. 세 표본이 공유하는 50 ms 상수

**기존 코드** · `uart_mvp_protocol.c` 312~314행

```c
#define UART_TX_RESPONSE_SLOTS 4U
#define UART_TX_DEADLINE_MS 100U
#define UART_RX_POLL_BYTE_BUDGET 64U
```

**교체 코드**

- **역할**　`uart_tx_poll()`은 전송 중인 프레임의 완료를 확인하고 다음 한 프레임을 선택한다.
- **연결**　TEL·자이로·K1의 만료 검사와 새 순서 판단 함수가 같은 기한을 읽는다.
- **변경**　세 곳의 50을 `UART_TX_SAMPLE_MAX_MS`로 모았다. 순서 판단과 실제 폐기 기준이 달라지는 것을 방지한다.
- **교체 범위**　기존 312~314행을 [반영 당시 312~315행](https://github.com/pr0ved99/TIL/blob/a4fef447eae8dc3eb23b917b7796ef32569af09b/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L312-L315)으로 교체했다. 바로 아래 `s_tx_frame`부터는 유지한다.

```c
#define UART_TX_RESPONSE_SLOTS 4U
#define UART_TX_DEADLINE_MS 100U
#define UART_TX_SAMPLE_MAX_MS 50U
#define UART_RX_POLL_BYTE_BUDGET 64U
```

### 2. uart_tx_select_gyro 추가

**기존 코드** · 별도 선택 함수가 없었다. 기존 `uart_tx_poll()`은 자이로가 대기 중이면 항상 그 슬롯을 먼저 처리했다. 해당 분기는 3번의 기존 코드에 있다.

**추가 코드**

- **역할**　자이로 슬롯을 이번 호출에서 선택할지 결정한다. 표본을 지우거나 모터 출력을 바꾸지 않는다.
- **연결**　`uart_tx_poll()`이 TEL 처리 뒤에 호출한다. 참이면 자이로를 검사한다. 거짓이면 다음 K1 분기로 진행한다.
- **변경**　주행 중에는 K1 시각과 자이로 시각을 같은 STM32 시계로 비교한다. 이미 만료한 자이로가 유효한 K1을 한 번 더 기다리게 하지 않는다. 더 오래된 자이로는 선로 점유 시간을 올림해 K1의 여유 시간과 비교한다.
- **교체 범위**　기존 530행 `uart_tx_poll()` 바로 앞에 [반영 당시 531~553행](https://github.com/pr0ved99/TIL/blob/a4fef447eae8dc3eb23b917b7796ef32569af09b/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L531-L553)을 추가했다. 앞의 `uart_tx_enqueue()`는 유지한다.

```c
#if TMR_GYRO_STREAM_ENABLED
static bool uart_tx_select_gyro(uint32_t now_ms)
{
    if (!s_tx_gyro_len) return false;
#if TMR_TRACK183_ENABLED
    if (!dry44.active || !s_tx_k1_len) return true;

    const uint32_t k1_age = now_ms - s_tx_k1_ms;
    const uint32_t gyro_age = now_ms - s_tx_gyro_ms;
    if (k1_age > UART_TX_SAMPLE_MAX_MS) return true;
    if (gyro_age > UART_TX_SAMPLE_MAX_MS || k1_age >= gyro_age) return false;

    /* An older gyro may lead only if K1 can still start on time.
     * USART1 8N1: ten bits per byte. Round wire time up to whole ticks. */
    const uint32_t baud = 115200U;
    const uint32_t gyro_ms = (s_tx_gyro_len * 10U * 1000U + baud - 1U) / baud;
    return k1_age + gyro_ms <= UART_TX_SAMPLE_MAX_MS;
#else
    (void)now_ms;
    return true;
#endif
}
#endif
```

### 3. uart_tx_poll에서 다음 프레임 선택

**기존 코드** · `uart_mvp_protocol.c` 530~614행

```c
static void uart_tx_poll(void){
    uint16_t length;
    uint32_t now_ms = HAL_GetTick();
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    link44_poll(now_ms);
#if TMR_DRIVE_LINK_ENABLED
    /* The guard can publish a newly completed K1 block. */
    now_ms = HAL_GetTick();
#endif
#endif
    if (s_tx_fault != 0U){
        uart_tx_force_safe();
        return;
    }
    if (s_tx_active != 0U){
        if (s_tx_completed == 0U){
            if ((uint32_t)(now_ms - s_tx_started_ms) >= UART_TX_DEADLINE_MS){
                uart_tx_force_safe();
            }
            return;
        }
        s_tx_active = 0U;
        s_tx_completed = 0U;
    }
    if (s_tx_count != 0U){
        length = s_tx_response_len[s_tx_head];
        memcpy(s_tx_frame, s_tx_responses[s_tx_head], length);
        s_tx_head = (uint8_t)((s_tx_head + 1U) % UART_TX_RESPONSE_SLOTS);
        s_tx_count--;
    }
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    else if (dry44.pending && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dry44.pending;
        dry44.pending = 0;
        memcpy(s_tx_frame, dry44.reply, length);
    }
#endif
    else if (s_tx_tel_len != 0U){
        length = s_tx_tel_len;
        s_tx_tel_len = 0U;
        /* Do not transmit a TEL that aged behind a response burst. */
        if ((uint32_t)(now_ms - s_tx_tel_ms) > 50U){
            return;
        }
        memcpy(s_tx_frame, s_tx_tel, length);
    }
#if TMR_GYRO_STREAM_ENABLED
    else if (s_tx_gyro_len != 0U) {
        length = s_tx_gyro_len;
        s_tx_gyro_len = 0U;
        if ((uint32_t)(now_ms - s_tx_gyro_ms) > 50U) {
            return;
        }
        memcpy(s_tx_frame, s_tx_gyro, length);
    }
#endif
#if TMR_K1_RUNTIME_ENABLED
    else if (s_tx_k1_len != 0U) {
        length = s_tx_k1_len;
        s_tx_k1_len = 0U;
        if (now_ms - s_tx_k1_ms > 50U) return;
        memcpy(s_tx_frame, s_tx_k1, length);
    }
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
#else
    else{
        return;
    }
#endif
    s_tx_started_ms = now_ms;
    s_tx_completed = 0U;
    s_tx_active = 1U;
    if (HAL_UART_Transmit_IT(s_uart, s_tx_frame, length) != HAL_OK){
        uart_tx_force_safe();
    }
}
```

**교체 코드**

- **역할**　전송 완료·오류·정지 조건을 확인하고, 한 번에 한 프레임만 UART 인터럽트 송신에 넘긴다.
- **연결**　`uart_mvp_process()`가 호출한다. 송신 완료 인터럽트가 다음 호출에 완료 사실을 전달한다. `link44_poll()`의 감시와 응답 우선순위는 그대로다.
- **변경**　자이로 길이만 보던 조건을 선택 함수로 바꿨다. 전송할 표본의 나이를 원래 시각에서 다시 확인한다. 나이가 정확히 50 ms이면 전송할 수 있고, 51 ms이면 폐기한다.
- **교체 범위**　기존 530~614행 전체를 [반영 당시 555~639행](https://github.com/pr0ved99/TIL/blob/a4fef447eae8dc3eb23b917b7796ef32569af09b/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L555-L639)으로 교체했다. 뒤의 `uart_sendf()`는 유지한다.

```c
static void uart_tx_poll(void){
    uint16_t length;
    uint32_t now_ms = HAL_GetTick();
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    link44_poll(now_ms);
#if TMR_DRIVE_LINK_ENABLED
    /* The guard can publish a newly completed K1 block. */
    now_ms = HAL_GetTick();
#endif
#endif
    if (s_tx_fault != 0U){
        uart_tx_force_safe();
        return;
    }
    if (s_tx_active != 0U){
        if (s_tx_completed == 0U){
            if ((uint32_t)(now_ms - s_tx_started_ms) >= UART_TX_DEADLINE_MS){
                uart_tx_force_safe();
            }
            return;
        }
        s_tx_active = 0U;
        s_tx_completed = 0U;
    }
    if (s_tx_count != 0U){
        length = s_tx_response_len[s_tx_head];
        memcpy(s_tx_frame, s_tx_responses[s_tx_head], length);
        s_tx_head = (uint8_t)((s_tx_head + 1U) % UART_TX_RESPONSE_SLOTS);
        s_tx_count--;
    }
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    else if (dry44.pending && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dry44.pending;
        dry44.pending = 0;
        memcpy(s_tx_frame, dry44.reply, length);
    }
#endif
    else if (s_tx_tel_len != 0U){
        length = s_tx_tel_len;
        s_tx_tel_len = 0U;
        /* Do not transmit a TEL that aged behind a response burst. */
        if ((uint32_t)(now_ms - s_tx_tel_ms) > UART_TX_SAMPLE_MAX_MS){
            return;
        }
        memcpy(s_tx_frame, s_tx_tel, length);
    }
#if TMR_GYRO_STREAM_ENABLED
    else if (uart_tx_select_gyro(now_ms)) {
        length = s_tx_gyro_len;
        s_tx_gyro_len = 0U;
        if ((uint32_t)(now_ms - s_tx_gyro_ms) > UART_TX_SAMPLE_MAX_MS) {
            return;
        }
        memcpy(s_tx_frame, s_tx_gyro, length);
    }
#endif
#if TMR_K1_RUNTIME_ENABLED
    else if (s_tx_k1_len != 0U) {
        length = s_tx_k1_len;
        s_tx_k1_len = 0U;
        if (now_ms - s_tx_k1_ms > UART_TX_SAMPLE_MAX_MS) return;
        memcpy(s_tx_frame, s_tx_k1, length);
    }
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
#else
    else{
        return;
    }
#endif
    s_tx_started_ms = now_ms;
    s_tx_completed = 0U;
    s_tx_active = 1U;
    if (HAL_UART_Transmit_IT(s_uart, s_tx_frame, length) != HAL_OK){
        uart_tx_force_safe();
    }
}
```

## 검증 결과와 한계

세 번의 실측에서 구동 또는 중단 직전 자이로 시각과 가장 가까운 K1 표본 시각의 차이는 −11, −10, −8, −7, +25, +26 ms였다. 이 여섯 차이에 첫 선택 시 K1 나이 30~50 ms를 1 ms씩 조합했다. 자이로는 68바이트, K1은 84바이트로 두고 전송 완료를 각각 6 ms와 8 ms 후로 모의했다. 결과는 실제 주행 성공률을 뜻하지 않는다.

| 126개 조합 | K1 송신 | 자이로 송신 | 둘 다 송신 |
|---|---:|---:|---:|
| 기존 자이로 우선 | 110 | 90 | 78 |
| K1 고정 우선 | 126 | 58 | 58 |
| 이번 조건부 선택 | 126 | 90 | 90 |

처음 선택할 때 이미 만료된 자이로가 36건이었다. 나머지 90건은 모두 보냈다. 별도 검사에서 두 센서가 동시에 대기하는 상태로 K1을 44·45 ms에 선택했다. 다음 24개 시점 각각에 일반 응답 또는 시험 회신을 추가한 96가지 경우 모두 현재 프레임이 끝난 후 첫 빈 슬롯에서 회신했다. 이 모형의 추가 대기는 최대 8 ms 이하였다. 일반 응답 슬롯에 넣은 짧은 시험용 문자열은 송신 순서만 검사한다. 실제 비상정지까지 걸리는 시간은 측정하지 않았다.

경계 검사로 32비트 시계 순환, 50·51 ms, 빈 슬롯, 시험 비활성, 응답·TEL 우선, 과부하 시 두 표본 폐기를 확인했다. PC에서 주행·무선·ROS 2 모형 등 기존 486건, 추가 송신 검사 1건, 기존 K1 검사 33건을 통과했다. 추가 검사는 모의 HAL로 완료 시점을 지정하고 제어 루프의 입력을 고정했다. 기존 주행 회귀 검사는 두 보드 제어 경로를 함께 사용한다.

사용자가 STM32 Debug 빌드에 성공했다. `TMR_TRACK183_ENABLED=1`, `TMR_AIR48_ENABLED=0`을 확인했다. ARM ELF의 `uart_tx_poll`에서 `uart_tx_select_gyro`로 가는 호출과 50 ms 비교를 확인했다. ELF SHA-256은 `3fd9a5074e6e3da4e37b3e74e685d6e9845e216361c7294d98699123aabbb64e`다.

**실물 대조**　사용자가 5초를 지정했고 BEGIN과 일치했다. USB·ESP32에서 K1 476~492번, 자이로 216~232번이 각각 일치했다. 출력은 422 ms 뒤 `apply_late`로 꺼졌다. 접수 15번·적용 14번까지 회신이 일치했고 화면은 `정지 미확인 · link_inputs`였다. 직전 614 ms보다 짧은 구간이므로 K1 재발 방지 효과와 시간 종료·제어권 반납은 미확인이다.

프로젝트 루트에서 PC 검사를 재현한다. 이전 실측 재생은 원래 송신 순서를 읽기 위해 Git `21271cef`가 필요하다.

~~~sh
python3 -B -m pytest -q -s -p no:cacheprovider 03_Firmware/tests/track_183/test_k1_priority.py
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183 03_Firmware/tests/manual_181 05_ROS2_Integration/bench/nav2_first_goal/test_ros2_drive.py 04_PC_Serial_Control/tests/test_monitor_wifi183.py 04_PC_Serial_Control/tests/test_monitor_c46.py assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/replay_page.py
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/k1_voltage_c25/test_c25.py
python3 -B assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_03/review.py
~~~
