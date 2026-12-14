# C1 10 Hz와 브라우저 조종 화면 동시 실행

**12/15 안내**　아래 수정 절차와 행 번호는 해당 회차의 기록이다. 재입력하지 않는다. 현재 [모드 설정](../esp32_wifi_link/main/wifi_link_main.c#L3150-L3154)과 [기동 분기](../esp32_wifi_link/main/wifi_link_main.c#L3496)는 STM UART를 포함한다. [실물 동시 수신 근거](../../docs/verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md)

**12/13 이력 안내**　MONITOR 동시 시험은 1,207스캔이다. 이후 STM UART를 활성화했다. [근거](../../docs/verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md) 아래는 적용 당시 기록이다. 재입력할 필요가 없다.

2026-12-12 · 당시 ESP32-S3 입력안과 PC 모의 시험

[수정할 wifi_link_main.c](../esp32_wifi_link/main/wifi_link_main.c)에서 아래 구간을 한 묶음으로 입력한다. **당시 파일의 아래쪽부터 위로** 진행하면 다음 위치의 원래 줄 번호를 그대로 쓸 수 있다. 각 코드 칸에는 해당 위치에 들어갈 완성 코드가 있다. 전부 저장한 뒤 `확인해봐`라고 알려주면 실제 저장본을 대조한다.

## 이번 시험의 동작

`C1_INFO_BENCH_MODE 3`, `C1_COMBINED_STM_UART 0`으로 시작한다. 공유기에서 ESP가 주소를 받으면 브라우저는 `http://<ESP_IP>/`와 `/ws`를 사용하고 ROS 브리지는 `http://<ESP_IP>:8080/c1/scan`에 접속한다. 두 HTTP 서버는 각자 요청을 처리한다. 스캔 전송이 지연될 때 조종 화면의 WebSocket 처리가 같은 서버 작업에서 함께 기다리는 것을 피하려는 구성이다. 무선 링크와 CPU는 공유하므로 두 경로의 실제 지연을 동시에 측정한다.

- **브라우저**가 연결되면 `HELLO`로 상태 수신을 등록한다. `app_main()`은 20 ms마다 WebSocket 작업을 예약한다. `MONITOR`에서 STM UART 태스크는 시작하지 않고 화면의 조종 버튼이 비활성화된다. STM32의 현재 센서 시험 루프는 USART2로 엔코더와 자이로를 출력한다.
- **첫 스캔 요청**이 시작 세마포어를 주면 별도 C1 태스크가 UART2로 센서를 초기화한다. 매 회전의 최신 프레임을 길이 1인 큐에 저장한다. 첫 프레임이 준비되기 전에는 HTTP 204를 반환한다. **JLIDAR 전원 확인 후** 첫 요청을 보낸다.
- **모드 3에서 STM UART를 켜면** 기존 부팅 시 DISARM·PING과 명령 처리 경로가 시작된다. 이번 입력값은 `0`이다. 이후 STM32의 구동 루프와 센서 처리를 함께 검증하면서 연결할 기능이다.

## 입력 순서

### 시작 경로와 태스크

시작점은 STA 설정이 끝나는 `#endif` 다음의 `if (C1_INFO_BENCH_MODE == 2) {`다. 끝점은 `for (;;) {` 바로 앞의 **두 번째** `ESP_ERROR_CHECK(esp_wifi_start());`다. 그 아래 `ws_schedule()`을 호출하는 루프는 계속 쓴다.

**[3229~3256행 교체](../esp32_wifi_link/main/wifi_link_main.c#L3229)** · `app_main()`에서 Wi-Fi 설정 직후부터 `esp_wifi_start()`까지

```c
    if (C1_INFO_BENCH_MODE == 3) {
        if (xTaskCreate(c1_capture_task, "c1_capture", 4096, NULL, 3, NULL) != pdPASS) {
            ESP_LOGE(TAG, "C1 capture task allocation failed");
            return;
        }
    }

    if (C1_INFO_BENCH_MODE == 0 ||
        (C1_INFO_BENCH_MODE == 3 && C1_COMBINED_STM_UART)) {
        stm_uart_init();
        if (xTaskCreate(stm_uart_rx_task, "stm_uart_rx", 6144, NULL, 5, NULL) != pdPASS) {
            ESP_LOGE(TAG, "STM UART RX task allocation failed");
            return;
        }
        ESP_LOGI(TAG, "Wi-Fi + STM UART RX: mode=%s boot_id=%" PRIu32,
                 WIFI_LINK_MODE_NAME, s_boot_id);
    } else if (C1_INFO_BENCH_MODE == 3) {
        s_stm_startup_status = "MONITOR";
        ESP_LOGI(TAG, "C1 + dashboard: MONITOR, STM UART disabled");
    }

#if !WIFI_LINK_USE_AP
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
#endif
    if (C1_WIFI_ENABLED) {
        ESP_LOGI(TAG, "Waiting for the first GET /c1/scan (%s)", WIFI_LINK_MODE_NAME);
    }
    ESP_ERROR_CHECK(esp_wifi_start());

    if (C1_INFO_BENCH_MODE == 2) {
        xSemaphoreTake(s_c1_capture_start, portMAX_DELAY);
        c1_read_device_info();
        return;
    }
```

### 큐와 잠금 생성

기존 NVS 초기화 오류 분기에서 모드 2와 3 모두 오류를 기록하고 반환한다. 다음 두 편집은 스캔용 큐와 브라우저용 잠금·명령 큐를 각자 생성하도록 한다. 모드 3에는 두 그룹이 모두 필요하다.

**[3176행 교체](../esp32_wifi_link/main/wifi_link_main.c#L3176)** · `app_main()`의 NVS 오류 처리 조건

```c
        if (C1_WIFI_ENABLED) {
```

**[3156행 교체](../esp32_wifi_link/main/wifi_link_main.c#L3156)** · `app_main()`에서 `s_server_lock = xSemaphoreCreateMutex();` 바로 위의 `} else {`

```c
    }

    if (C1_INFO_BENCH_MODE != 2) {
```

**[3149행 교체](../esp32_wifi_link/main/wifi_link_main.c#L3149)** · `app_main()`에서 `s_c1_wifi_frames = xQueueCreate(...)` 바로 위의 조건

```c
    if (C1_WIFI_ENABLED) {
```

### LiDAR 수집 태스크와 수집 시간

기존에는 `app_main()`이 첫 요청과 스캔 수집을 직접 기다렸다. 모드 3에서는 우선순위 3의 태스크가 대기와 수집을 담당한다. 초기화 실패 또는 UART 읽기 오류로 수집 함수가 반환하면 태스크가 종료된다. 종료 뒤 재시작에는 ESP 재부팅이 필요하다.

**[3132행 앞에 삽입](../esp32_wifi_link/main/wifi_link_main.c#L3132)** · `void app_main(void)` 바로 위에 함수 삽입

```c
static void c1_capture_task(void *arg)
{
    (void)arg;
    if (xSemaphoreTake(s_c1_capture_start, portMAX_DELAY) == pdTRUE) {
        c1_read_device_info();
    }
    vTaskDelete(NULL);
}
```

**[2991행 교체](../esp32_wifi_link/main/wifi_link_main.c#L2991)** · `c1_collect_frames()`의 `capture_ms` 선언

```c
    const uint32_t capture_ms = C1_WIFI_ENABLED ? C1_WIFI_CAPTURE_MS : 60000U;
```

### 두 서버의 시작과 종료

기존 `c1_scan_get()` 다음부터 `static void wifi_event(` 직전까지 교체한다. `s_server`는 브라우저, `s_c1_server`는 스캔을 맡는다. 내부 제어용 UDP 포트도 분리한다. 현재 소켓 한도는 10개다. 서버별 내부 소켓 3개씩과 브라우저 연결 2개, 스캔 연결 1개를 합쳐 최대 9개를 배정한다. Wi-Fi가 끊기면 두 서버를 닫고, IP를 다시 받으면 서버만 다시 연다.

**[2866~2905행 교체](../esp32_wifi_link/main/wifi_link_main.c#L2866)** · `wifi_network_ready()`와 `wifi_network_down()` 두 함수 전체

```c
static httpd_handle_t s_c1_server;

static void wifi_network_ready(void)
{
    const bool combined = C1_INFO_BENCH_MODE == 3;
    if (C1_INFO_BENCH_MODE != 2) {
        server_start(combined ? 2U : WS_MAX_CLIENTS);
    }
    if (!C1_WIFI_ENABLED || s_c1_server != NULL) {
        return;
    }

    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.stack_size = 6144;
    config.max_open_sockets = combined ? 1U : 2U;
    config.max_uri_handlers = 1;
    config.lru_purge_enable = true;
    config.recv_wait_timeout = 1;
    config.send_wait_timeout = 1;
    if (combined) {
        config.server_port = 8080;
        config.ctrl_port = ESP_HTTPD_DEF_CTRL_PORT + 1U;
    }

    const httpd_uri_t scan_uri = {
        .uri = "/c1/scan",
        .method = HTTP_GET,
        .handler = c1_scan_get
    };
    ESP_ERROR_CHECK(httpd_start(&s_c1_server, &config));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_c1_server, &scan_uri));

    esp_netif_ip_info_t info;
    ESP_ERROR_CHECK(esp_netif_get_ip_info(s_netif, &info));
    ESP_LOGI(TAG, "C1 scan URL: http://" IPSTR ":%u/c1/scan",
             IP2STR(&info.ip), (unsigned)config.server_port);
}

static void wifi_network_down(void)
{
    if (C1_INFO_BENCH_MODE != 2) {
        server_stop();
    }
    if (s_c1_server != NULL) {
        ESP_ERROR_CHECK(httpd_stop(s_c1_server));
        s_c1_server = NULL;
    }
}
```

### 모드와 전송 간격

모드 0은 기존 STM 제어, 1은 USB 스캔, 2는 80번 포트의 스캔 전용, 3은 브라우저와 스캔 동시 실행이다. Wi-Fi는 매 회전, USB는 두 회전마다 한 프레임을 저장한다.

**[2812~2818행 교체](../esp32_wifi_link/main/wifi_link_main.c#L2812)** · 모드 설명 주석부터 모드 범위 검사의 `#endif`까지

```c
// 0: STM control, 1: C1 USB, 2: C1 Wi-Fi, 3: C1 Wi-Fi + dashboard
#define C1_INFO_BENCH_MODE 3
#define C1_COMBINED_STM_UART 0
#define C1_WIFI_ENABLED (C1_INFO_BENCH_MODE >= 2)
#define C1_FRAME_INTERVAL_SCANS (C1_WIFI_ENABLED ? 1U : 2U)
#define C1_WIFI_CAPTURE_MS 0U

#if C1_INFO_BENCH_MODE < 0 || C1_INFO_BENCH_MODE > 3
#error "C1_INFO_BENCH_MODE must be 0, 1, 2 or 3"
#endif
#if C1_COMBINED_STM_UART != 0 && C1_COMBINED_STM_UART != 1
#error "C1_COMBINED_STM_UART must be 0 or 1"
#endif
#if C1_INFO_BENCH_MODE == 3 && WIFI_UART_PARTIAL_TEST_MODE != 0U
#error "Disable the UART partial test in combined mode"
#endif
```

### 브라우저 서버의 최대 연결 수

`server_start`에서 두 줄만 교체한다. 기존 모드 0은 `WS_MAX_CLIENTS`, 동시 실행 모드는 2를 인자로 받는다.

**[1395행 교체](../esp32_wifi_link/main/wifi_link_main.c#L1395)** · `server_start()`의 소켓 수 설정

```c
    config.max_open_sockets = max_clients;
```

**[1385행 교체](../esp32_wifi_link/main/wifi_link_main.c#L1385)** · `server_start()`의 함수 선언

```c
static void server_start(uint16_t max_clients)
```

### 브라우저의 수신 전용 표시

아래 세 위치는 C 문자열에 들어 있는 JavaScript다. 각 줄의 큰따옴표와 `\n`도 입력한다. `MONITOR`를 `ESP_ONLY`에서만 허용한다. 이 상태에서는 기존 `startupFinished`가 거짓이고 `ARM`용 티켓을 발급하지 않는다.

**[758행 교체](../esp32_wifi_link/main/wifi_link_main.c#L758)** · `PAGE`의 `validStatus(s)`에서 허용하는 기동 상태 목록

```c
    "  !['SETTLE','SYNC_WAIT','WAIT_DISARM_ACK','WAIT_PONG','READY','FAILED','MONITOR'].includes(s.startup_state)||\n"
    "  (s.startup_state==='MONITOR'&&s.source!=='ESP_ONLY')||\n"
```

**[694행 교체](../esp32_wifi_link/main/wifi_link_main.c#L694)** · `PAGE`의 `handleControl(r)`에서 `control.textContent` 한 줄

```c
    " control.textContent=latestTel&&latestTel.startup_state==='MONITOR'?'수신 전용 · 조종 비활성':\n"
    "  '제어 상태 · '+r.phase+(r.zero_only?' · 속도 0 전용':' · 방향 입력 모드');\n"
```

**[464행 교체](../esp32_wifi_link/main/wifi_link_main.c#L464)** · `PAGE`의 `if(online&&!hasTel)`로 시작하는 한 줄

```c
    " if(online&&r&&r.startup_state==='MONITOR'){\n"
    "  label='LiDAR 통신 시험 · 조종 비활성';detail='STM UART 꺼짐 · 스캔은 RViz에서 확인';\n"
    " }else if(online&&!hasTel)label='STM TEL 수신 대기';\n"
```

## 저장 후 확인할 항목

1. 저장한 코드에서 모드 3, STM UART 비활성, Wi-Fi 연속 수집, 두 서버의 독립 종료와 재접속을 확인한다. PC 모의 시험 다음에 사용자가 ESP-IDF 빌드와 플래시를 진행한다.
2. 실제 부팅 로그에서 `C1 + dashboard: MONITOR, STM UART disabled`, 브라우저 주소와 8080번 스캔 주소를 확인한다. 브라우저에서 상태 갱신과 조종 비활성 표시를 확인한다. `TX UART1` 또는 `STARTUP READY`가 보이면 모드 설정부터 대조한다.
3. S0 잠금·S2 미조작, 직전 USB 벤치 전원 구성과 JLIDAR 5 V를 확인한 뒤 ROS 수신을 시작한다. WebSocket 상태와 `/c1_live/scan`을 동시에 120초 이상 기록한다. 부팅 ID 유지, 조종 티켓 0, 궤도 정지, 60초 이후의 스캔 갱신과 약 10 Hz 수신을 확인한다. 스캔 순번 누락, 최장 공백, WebSocket 간격, 여유 힙도 기록한다.
4. 재부팅, 의도하지 않은 조종 활성화, 궤도 움직임이나 전원 이상이 있으면 S1을 끄고 시험을 중단한다. 연속 수집 중에는 PC 수신을 닫아도 LiDAR가 회전하므로 종료 시 S1 OFF와 정지를 확인한다.

[직전 스캔 단독 2차 기록](../../assets/logs/ros2/2026-12-12_c1_wifi_10hz/run02/bridge.txt) · [현재 STM32 센서 시험 경로](../../05_ROS2_Integration/bench/encoder_odom/STM32_USB_bench.md)
