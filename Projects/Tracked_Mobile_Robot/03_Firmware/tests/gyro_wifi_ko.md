# SENSOR-LINK-03 · BNO085 각속도를 Wi-Fi 상태에 싣기

**12/15 안내**　아래 수정 절차와 행 번호는 해당 회차의 기록이다. 재입력하지 않는다. 현재 [자이로 수신](../esp32_wifi_link/main/wifi_link_main.c#L2925)과 [상태 작성](../esp32_wifi_link/main/wifi_link_main.c#L1130)을 참조한다.

2026-12-13 · **[두 보드 빌드·플래시 및 정지 상태 실물 수신 통과](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/README.md)**. 아래 1~9번은 수정 이력이야. 다시 입력할 필요 없어. 이전 단계의 [엔코더 수신](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/README.md)에 자이로 전달을 추가했어.

## 데이터가 가는 길

```text
BNO085 → STM32에서 세 축을 mrad/s로 변환
             ├─ USART2 → ST-LINK USB → 기존 ROS 2 수신기
             └─ USART1 → ESP32 UART1 → 공유기 → PC의 /ws 또는 /api/status
```

[기존 TEL 해석기](../esp32_wifi_link/main/wifi_link_main.c#L1937-L1959)는 필드가 정확히 20개인지 확인해. 이 형식은 유지해. 자이로는 USB에 이미 보내는 한 줄을 그대로 사용해. UART1을 공유하면서도 엔코더와 자이로가 각자 새 표본이 생긴 시각과 순번을 유지할 수 있어.

```text
IMU_GYRO,rx_ms=1250,seq=7,x_mrad_s=1000,y_mrad_s=-1000,z_mrad_s=500
```

예시에서 Z축은 500 mrad/s, 즉 0.5 rad/s야. 각속도 단위 변환은 [ROS 2 메시지를 만들 때](../../05_ROS2_Integration/bench/encoder_odom/live_odom.py#L70) 한 번 해. `rx_ms`는 STM32가 IMU 패킷을 읽은 시각이야. 한 패킷에 든 여러 표본에 같은 값이 찍힐 수 있어. `seq`는 센서의 8비트 순번으로 255 다음은 0이야.

## 입력 당시 위치와 순서

아래 행 번호는 입력 전 파일을 기준으로 했어. STM32는 1~5번, ESP32는 6~9번 순으로 반영했어. 현 소스에서는 함수 이름을 기준으로 찾아 줘.

## A. STM32에서 같은 표본을 두 곳으로 보내기

USART1 송신은 기존 `uart_tx_poll()`만 시작해. 먼저 송신 중인 한 줄을 끝내고 응답, TEL, 자이로 순서로 다음 줄을 선택해. 대기 중인 자이로는 최신 한 줄만 유지해. USB 출력 버퍼는 다음 표본에 재사용되므로 별도 공간에 내용을 복사해. 실제 송신 중에는 기존 `s_tx_frame`이 데이터를 보관해.

### 1. [stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h 12행](../stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h#L12)

송신 완료 함수 선언 바로 아래에 새 함수를 선언해. 이 헤더는 main.h를 이미 포함해.

```c
void uart_mvp_on_tx_complete(UART_HandleTypeDef *huart);
#if TMR_SENSOR_LINK_BENCH_ENABLED
void uart_mvp_queue_gyro(const char *line, uint16_t length, uint32_t rx_ms);
#endif
```

### 2. [stm32_uart_mvp/Core/Src/uart_mvp_protocol.c 1149행](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1149)

uart_mvp_init()에서 TEL 대기 길이를 지우는 줄에 이어 자이로 대기 길이도 초기화해.

```c
    s_tx_tel_len = 0U;
#if TMR_SENSOR_LINK_BENCH_ENABLED
    s_tx_gyro_len = 0U;
#endif
```

### 3. [stm32_uart_mvp/Core/Src/uart_mvp_protocol.c 352~356행](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L352)

uart_tx_poll()의 TEL 복사 줄부터 그 뒤의 마지막 else 블록까지야. 50 ms를 초과한 대기 표본을 버리고 다음 루프로 돌아가. 바로 아래 s_tx_started_ms 대입은 유지해.

```c
        memcpy(s_tx_frame, s_tx_tel, length);
    }
#if TMR_SENSOR_LINK_BENCH_ENABLED
    else if (s_tx_gyro_len != 0U){
        length = s_tx_gyro_len;
        s_tx_gyro_len = 0U;
        if ((uint32_t)(now_ms - s_tx_gyro_ms) > 50U){
            return;
        }
        memcpy(s_tx_frame, s_tx_gyro, length);
    }
#endif
    else{
        return;
    }
```

### 4. [stm32_uart_mvp/Core/Src/uart_mvp_protocol.c 271행](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L271)

기존 s_tx_completed 선언부터 교체해. 이 함수는 메인 루프에서만 호출해. 길이는 줄 끝의 CR과 LF를 포함하며 문자열 종료 문자는 제외해.

```c
static volatile uint8_t s_tx_completed;

#if TMR_SENSOR_LINK_BENCH_ENABLED
static uint8_t s_tx_gyro[112];
static uint16_t s_tx_gyro_len;
static uint32_t s_tx_gyro_ms;

void uart_mvp_queue_gyro(const char *line, uint16_t length, uint32_t rx_ms){
    if (s_tx_fault || !line || length < 11U || length >= sizeof s_tx_gyro ||
        memcmp(line, "IMU_GYRO,", 9U) != 0 ||
        line[length - 2U] != '\r' || line[length - 1U] != '\n' ||
        memchr(line, '\n', length - 1U) != NULL){
        return;
    }
    memcpy(s_tx_gyro, line, length);
    s_tx_gyro_ms = rx_ms;
    s_tx_gyro_len = length;
}
#endif
```

### 5. [stm32_uart_mvp/Core/Src/main.c 621~625행](../stm32_uart_mvp/Core/Src/main.c#L621)

imu_poll_gyro()에서 USART2 비동기 송신이 접수된 직후 같은 줄을 복사해. 바로 뒤의 #else와 그 아래 코드는 유지해. 추가되는 코드는 ++link_gyro_count 바로 위의 uart_mvp_queue_gyro() 호출 한 줄이야.

```c
#if TMR_SENSOR_LINK_BENCH_ENABLED
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
      return "uart_write";
    }
    uart_mvp_queue_gyro(line, (uint16_t)n, rx_ms);
    ++link_gyro_count;
```

### A에서 확인할 동작

기존 USB 전송이 바쁘면 다음 루프에 다시 시도해. USB 송신 접수 실패나 센서 오류로 기존 수집기가 정지하면 자이로도 더 이상 갱신되지 않아. 이 구성은 USB 쪽 UART의 송신 접수에 의존해. PC가 USB 포트를 열어 읽을 필요는 없어. 대기 중 덮어쓰기와 50 ms 초과 폐기로 순번이 건너뛸 수 있어. 50 ms는 기존 TEL 대기 제한을 참고한 이번 시험값이야. 응답 대기열, 기존 송신 오류 처리와 무구동 조건은 유지해.

## B. ESP32에서 자이로를 분리해 읽고 상태 JSON에 추가하기

자이로와 TEL을 독립적으로 보관해. 자이로 수신은 TEL 수신 횟수와 제어 상태를 갱신하지 않아. 상태를 읽을 때 같은 잠금 안에서 두 값을 복사하고 잠금을 푼 뒤 문자열로 변환해. 아래 네 구간은 모두 wifi_link_main.c에 있어.

### 6. [esp32_wifi_link/main/wifi_link_main.c 2716~2717행](../esp32_wifi_link/main/wifi_link_main.c#L2716)

stm_uart_handle_line()에서 새 TEL을 저장하는 위치야. STM32 시간이 이전 값보다 뒤로 돌아가면 기존 자이로 표본을 무효화해. 정상적인 32비트 시계 순환은 작은 양수 차이로 처리해.

```c
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    if (s_stm_telemetry.valid &&
        (uint32_t)(parsed.t_ms - s_stm_telemetry.t_ms) > INT32_MAX) {
        s_stm_gyro.valid = false;
    }
    s_stm_telemetry = parsed;
```

### 7. [esp32_wifi_link/main/wifi_link_main.c 2687~2688행](../esp32_wifi_link/main/wifi_link_main.c#L2687)

stm_uart_handle_line() 선언과 여는 중괄호 두 줄을 교체해. 아래의 wifi_control_handle_response() 호출은 유지해. 헬퍼는 키 5개, 정수 범위, 수신 시각을 확인해. 한 패킷에서 같은 시각이 반복되면 처음 받은 한 표본만 유지해.

```c
static void stm_accept_gyro(const char *line)
{
    stm_gyro_t gyro = {0};
    unsigned fields = 0U;
    for (const char *p = line; *p; ++p) {
        if (*p == ',') {
            ++fields;
        }
    }
    if (fields != 5U ||
        !stm_parse_u32_field(line, "rx_ms=", &gyro.rx_ms) ||
        !stm_parse_u32_field(line, "seq=", &gyro.seq) || gyro.seq > UINT8_MAX ||
        !stm_parse_i32_field(line, "x_mrad_s=", &gyro.x) ||
        !stm_parse_i32_field(line, "y_mrad_s=", &gyro.y) ||
        !stm_parse_i32_field(line, "z_mrad_s=", &gyro.z) ||
        gyro.x < -64000 || gyro.x > 63998 ||
        gyro.y < -64000 || gyro.y > 63998 ||
        gyro.z < -64000 || gyro.z > 63998) {
        return;
    }

    gyro.received_ms = (uint64_t)esp_timer_get_time() / 1000U;
    gyro.valid = true;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const uint32_t delta = gyro.rx_ms - s_stm_gyro.rx_ms;
    if (!s_stm_gyro.valid || (delta > 0U && delta <= INT32_MAX)) {
        s_stm_gyro = gyro;
    }
    xSemaphoreGive(s_stm_lock);
}

static void stm_uart_handle_line(const char *line)
{
    if (strncmp(line, "IMU_GYRO,", 9U) == 0) {
        stm_accept_gyro(line);
        return;
    }
```

### 8. [esp32_wifi_link/main/wifi_link_main.c 907~984행](../esp32_wifi_link/main/wifi_link_main.c#L907)

status_json() 함수 전체를 보여 줄게. 기존 코드를 살려 두고 909행 다음에 지역 변수 gyro, 914행 다음에 잠금 안의 복사, 923행 앞에 gyro_json 생성 부분을 추가해도 돼. 944행과 966행의 JSON 끝부분, 977행의 마지막 인자도 확인해. /api/status와 /ws가 이 출력을 공유해.

```c
static int status_json(char *json, size_t capacity)
{
    stm_telemetry_t tel;
    stm_gyro_t gyro;
    uint32_t tel_count;
    const char *startup_state;

    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    tel = s_stm_telemetry;
    gyro = s_stm_gyro;
    tel_count = s_stm_tel_count;
    startup_state = s_stm_startup_status;
    xSemaphoreGive(s_stm_lock);

    /* Snapshot을 복사한 뒤 시각을 읽어 rx_ms보다 앞서지 않게 한다. */
    const uint64_t uptime_ms = (uint64_t)esp_timer_get_time() / 1000U;
    const uint64_t age_ms = tel.valid ? uptime_ms - tel.rx_ms : 0U;
    const bool fresh = tel.valid && age_ms <= STM_TEL_STALE_MS;
    char gyro_json[144] = "null";
    if (fresh && gyro.valid && uptime_ms - gyro.received_ms <= STM_GYRO_STALE_MS) {
        const int n = snprintf(
            gyro_json, sizeof gyro_json,
            "{\"rx_ms\":%" PRIu32 ",\"seq\":%" PRIu32
            ",\"x_mrad_s\":%" PRIi32 ",\"y_mrad_s\":%" PRIi32
            ",\"z_mrad_s\":%" PRIi32 ",\"age_ms\":%" PRIu64 "}",
            gyro.rx_ms, gyro.seq, gyro.x, gyro.y, gyro.z,
            uptime_ms - gyro.received_ms);
        if (n <= 0 || (size_t)n >= sizeof gyro_json) {
            return -1;
        }
    }
    int length;

    if (!tel.valid) {
        length = snprintf(
            json, capacity,
            "{\"source\":\"ESP_ONLY\",\"mode\":\"%s\","
            "\"boot_id\":%" PRIu32 ",\"uptime_ms\":%" PRIu64 ","
            "\"free_heap_bytes\":%" PRIu32 ","
            "\"startup_state\":\"%s\","
            "\"stm_connected\":false,\"stm_stale\":false,"
            "\"stm_age_ms\":null,\"stm_age_limit_ms\":%u,"
            "\"tel_count\":0,\"stm_t_ms\":null,"
            "\"state\":null,\"reason\":null,"
            "\"command_age_ms\":null,\"last_seq\":null,"
            "\"vx_mmps\":null,\"w_mradps\":null,"
            "\"left_pwm\":null,\"right_pwm\":null,"
            "\"left_cps\":null,\"right_cps\":null,"
            "\"encoder_valid\":null,\"encoder_t_ms\":null,"
            "\"left_count\":null,\"right_count\":null,"
            "\"encoder_arm_valid\":null,\"encoder_arm_seq\":null,"
            "\"batt_mv\":null,\"battery_available\":false,"
            "\"drop\":null,\"err\":null,\"gyro\":null}",
            WIFI_LINK_MODE_NAME, s_boot_id, uptime_ms,
            esp_get_free_heap_size(), startup_state, STM_TEL_STALE_MS);
    } else {
        length = snprintf(
            json, capacity,
            "{\"source\":\"STM_UART\",\"mode\":\"%s\","
            "\"boot_id\":%" PRIu32 ",\"uptime_ms\":%" PRIu64 ","
            "\"free_heap_bytes\":%" PRIu32 ","
            "\"startup_state\":\"%s\","
            "\"stm_connected\":%s,\"stm_stale\":%s,"
            "\"stm_age_ms\":%" PRIu64 ",\"stm_age_limit_ms\":%u,"
            "\"tel_count\":%" PRIu32 ",\"stm_t_ms\":%" PRIu32 ","
            "\"state\":\"%s\",\"reason\":\"%s\","
            "\"command_age_ms\":%" PRIu32 ",\"last_seq\":%" PRIu32 ","
            "\"vx_mmps\":%" PRIi32 ",\"w_mradps\":%" PRIi32 ","
            "\"left_pwm\":%" PRIi32 ",\"right_pwm\":%" PRIi32 ","
            "\"left_cps\":%" PRIi32 ",\"right_cps\":%" PRIi32 ","
            "\"encoder_valid\":%s,\"encoder_t_ms\":%" PRIu32 ","
            "\"left_count\":\"%" PRId64 "\",\"right_count\":\"%" PRId64 "\","
            "\"encoder_arm_valid\":%s,\"encoder_arm_seq\":%" PRIu32 ","
            "\"batt_mv\":null,\"battery_available\":false,"
            "\"drop\":%" PRIu32 ",\"err\":%" PRIu32 ",\"gyro\":%s}",
            WIFI_LINK_MODE_NAME, s_boot_id, uptime_ms,
            esp_get_free_heap_size(), startup_state,
            fresh ? "true" : "false", fresh ? "false" : "true",
            age_ms, STM_TEL_STALE_MS, tel_count, tel.t_ms,
            tel.state, tel.reason, tel.command_age_ms, tel.last_seq,
            tel.vx_mmps, tel.w_mradps, tel.left_pwm, tel.right_pwm,
            tel.left_cps, tel.right_cps,
            tel.encoder_valid ? "true" : "false", tel.encoder_t_ms,
            tel.left_count, tel.right_count,
            tel.encoder_arm_valid ? "true" : "false", tel.encoder_arm_seq,
            tel.drop, tel.err, gyro_json);
    }

    if (length < 0 || (size_t)length >= capacity) {
        return -1;
    }
    return length;
}
```

### 9. [esp32_wifi_link/main/wifi_link_main.c 105행](../esp32_wifi_link/main/wifi_link_main.c#L105)

s_stm_telemetry 선언 위치야. 기존 전역 변수 하나와 새 자이로 보관 공간을 나란히 둬. 아래의 s_stm_tel_count 선언은 유지해.

```c
static stm_telemetry_t s_stm_telemetry;

#define STM_GYRO_STALE_MS 250U
typedef struct {
    uint32_t rx_ms;
    uint32_t seq;
    int32_t x;
    int32_t y;
    int32_t z;
    uint64_t received_ms;
    bool valid;
} stm_gyro_t;

static stm_gyro_t s_stm_gyro;
```

### B에서 확인할 동작

- 축별 범위는 현재 STM32의 부호 있는 16비트 Q9 변환식으로 계산했어. 최솟값은 −64,000이고 최댓값은 +63,998 mrad/s야. 센서 측정 정확도를 뜻하지 않아.
- `gyro.age_ms`는 ESP32가 UART 한 줄을 읽은 뒤 경과한 시간이야. 10 Hz 주기의 2.5배인 250 ms를 이번 수신 시험 기준으로 정했어. 경과 시간이 250 ms를 넘거나 기존 TEL이 유효하지 않으면 `gyro`는 `null`이 돼. 0 rad/s는 정지 측정값으로 남겨 둬. 잘못된 줄과 같은 시각의 반복은 시각을 갱신하지 않아.
- WebSocket은 같은 표본을 두 번 보낼 수 있어. 다음 ROS 2 단계에서는 ESP 부팅 번호, STM 시각의 연속성, 자이로의 `rx_ms`와 `seq`를 검사해서 새 표본만 사용해. 센서 측정 시각의 복원과 EKF 입력은 이번 범위에 포함하지 않아.
- 상태 JSON과 UART 제어 메시지의 역할을 분리해. 이전의 구동 차단, S0 잠금, S1 OFF, S2 미조작, LiDAR 첫 스캔 대기 상태를 유지해. 이 입력안은 어떤 구동 명령도 추가하지 않아.

## 입력 전 PC 검사

[검사 코드](test_gyro_wifi.py)는 안내서에서 위 아홉 구간을 읽어 임시 복사본에만 적용해. STM32의 응답 우선순위와 송신 버퍼 복사, 50 ms 전후 폐기, ESP32에서 형식 오류·중복·시간 역행·시계 순환·기동 초기화·250 ms 경계를 확인했어. [PC 결과](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/candidate_pc.json)와 [실행 출력](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/pc_checks.txt)을 보관했어.

[앞선 USB 실측](../../assets/logs/sensor_design/2026-12-13_sensor_link_01/README.md)의 연속 구간에서 자이로 350개를 꺼내 가상의 TEL을 먼저 내보낸 뒤 자이로를 보내도록 재생했어. ESP32 상태 JSON까지 시각, 순번, 세 축이 350개 모두 일치했어. 전송 시간은 115200 bit/s, 8N1 기준으로 계산했어. 실제 보드에서의 인터럽트 지연과 Wi-Fi 전송은 실물로 확인해야 해.

03_Firmware에서 PC로 재현하는 명령은 입력 전에는 `python3 -B tests/test_gyro_wifi.py --mode candidate`, STM32 저장 후에는 `--mode stm-saved`, 두 보드 모두 저장한 뒤에는 `--mode saved`야. 중간 단계에서는 ESP32만 안내서 후보를 사용해.

## 저장본 PC 검사

STM32 선언과 시간 차 계산의 `uint32_t`, 자이로 송신부의 `TMR_SENSOR_LINK_BENCH_ENABLED` 철자를 수정한 뒤 네 파일을 다시 읽었어. `python3 -B tests/test_gyro_wifi.py --mode saved`로 [저장본의 해시와 검사 결과](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/saved_pc.json)를 기록했어. 센서 처리 12건과 UART 통신 6건이 통과했고, USB 원본 350개를 재생해 순번 순환 2회를 포함한 시각·순번·세 축 값의 일치를 확인했어. [화면과 조종부를 포함한 PC 검사 출력](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/saved_checks.txt)도 보관했어.

## 실물 시험 결과

사용자가 STM32 플래시와 F8 실행, ESP32 플래시 후 READY와 TEL 증가, 궤도 정지를 확인했어. [35초 기록](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/summary.json)에서 자이로는 9.982 Hz, 엔코더 TEL은 10.000 Hz였어. USB와 Wi-Fi의 자이로 352개가 시각·순번·세 축까지 모두 일치했어. PC에서 [404.643 ms 수신 공백과 묶음 도착](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/timing.json)이 한 번 있었어. 다음 ROS 2 수신 단계에 이 원본을 재사용해.

### 시험 당시 기준

두 저장본 확인과 사용자 빌드 후 별도 순서로 플래시해. 정상 기동과 초기 묶음 표본을 구분하고 정지 상태에서 35초간 기록해. 같은 STM32 시각과 순번을 가진 USB 및 Wi-Fi 자이로의 세 축 정수값이 일치해야 해. 두 경로가 모두 수신 중인 구간에서 8비트 순번 순환, 누락, 중복 표본과 지연을 집계해. TEL은 약 10 Hz, READY와 STM_UART가 유지되고 PWM·속도 명령은 0, drop·err 증가가 없어야 해. 수신 중단이나 반복 재기동, 예상 밖 출력이 있으면 멈추고 원문으로 원인을 확인해. 손회전과 기존 실물 EKF 시험을 반복할 필요는 없어.

**이후 구동 단계** · 지금은 STM32에서 `TMR_SENSOR_LINK_BENCH_ENABLED`가 켜졌을 때만 이 코드가 실행돼. 이 값을 0으로 내리면 자이로 수집 경로도 함께 꺼져. 향후 WASD 주행 전에는 센서 수집과 구동 차단 설정을 분리한 뒤 확인해야 해.
