# DV1 명령 갱신 대기 줄이기

2026-12-31 · ESP32 소스 반영 · 사용자 Build 및 Flash 성공 · [설치와 준비 잠금 확인](../../../assets/logs/sensor_design/2026-12-31_common_drive/dispatch_idle/README.md) · [실물 기동 후 614 ms에 K1 순번 단절](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_03/README.md) · [후속 STM32 전송 순서 수정](k1_priority.md)

[카펫 두 번째 실패](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_02/README.md)에서 STM32는 네 번째 목표까지 수락했지만 한 번도 출력에 적용하지 못했다. 네 번째 목표의 남은 시간이 83 ms인 상태에서 `TARGET_EXPIRED`로 끝났다. 이번에는 브라우저에서 한 번, ESP32 안에서 한 번 생기는 대기를 줄였다. STM32의 PI 계산, 목표 유효시간 200 ms, 정지 판정, 전압·통신·비상정지 처리는 유지했다.

## 명령이 가는 순서

1. ESP32가 브라우저에 보낸 상태에는 한 번 쓸 수 있는 요청표 번호 `k44`가 들어 있다. [발급 및 소비](../../esp32_wifi_link/main/bench/bench_owner.inc#L267-L296) 때 세션·선택·발급 시각을 확인한다.
2. G를 유지한 상태에서 브라우저는 가장 최근의 유효한 요청표 한 장을 보관한다. 앞선 요청에 대한 ESP32 수락 응답 `pv_ack`가 와야 다음 요청을 보낼 수 있다. 이 응답은 웹 요청 접수만 의미한다.
3. ESP32는 접수한 목표를 공유 상태에 보관하고 UART 작업을 깨운다. UART 작업 하나가 수신과 송신을 계속 담당한다. [이전 STM32 회신 대기와 남은 시간 계산](../../esp32_wifi_link/main/bench/drive_exchange.inc#L94-L125)을 그대로 거쳐 전달한다. 이벤트 큐에 남은 신호만으로는 명령을 만들 수 없다.
4. STM32의 실제 접수와 출력 적용은 각각 `accepted`와 `applied`로 확인한다. 이미 만료된 목표의 효력을 되살릴 수 없다. 키 해제, 통신 유실, 거절과 종료 경로에서도 대기 중인 목표가 다시 나가면 안 된다.

## 실제 기록과 PC 재생

| 조건 | 확인한 결과 |
|---|---|
| [첫 실패 기록](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/replay_page.py) | 동일한 입력을 재생하면 과거 최소 간격 75 ms에서 SET 전송은 120·196·300·430 ms, 현재 50 ms에서는 120·196·262·370 ms다. |
| 두 번째 실패 기록 | SET 4를 330 ms에 보낸 뒤 352 ms에 188번 표가 왔다. 399 ms에 응답이 왔지만 기존 화면은 419 ms까지 기다려 189번 표를 사용했다. 새 화면은 **399 ms에 188번으로 SET 5를 보냈다.** 달라진 첫 전송 뒤의 장치 응답은 예측하지 않았다. |
| UART 대기 | [기존 읽기 실험](../../../assets/logs/sensor_design/2026-12-30_common_drive/dispatch_timing/README.md)에서 63바이트를 받은 뒤 64번째 바이트에 대해 2틱 대기를 요청할 수 있었다. 새 경로의 데이터 읽기는 0틱이다. 수신 버퍼가 비었을 때만 이벤트를 최대 20 ms 기다린다. |
| 제한 | 당시 웹 처리 진입에서 UART 송신 처리까지의 17 ms 중 실제 읽기 대기가 차지한 시간은 모른다. 알림을 보내도 실행 시각은 스케줄링, 잠금, 이전 회신에 영향을 받는다. |

브라우저의 50 ms는 직전 전송 뒤 최소 간격이며, 따로 적용한 캐시 보관 한도도 50 ms다. 상태 갱신 한 주기를 넘긴 표를 다음 응답에 사용하지 않으려는 선택이다. ESP32가 검사하는 실제 표의 유효시간 150 ms와 구분한다. 표가 발급된 뒤 지난 시간은 전송할 목표의 잔여 시간에서 차감한다.

### 네 번째 목표 만료까지 남는 시간의 계산 예

[복원 표](../../../assets/logs/sensor_design/2026-12-30_common_drive/dispatch_timing/timing.csv)의 네 번째 송신 처리 시각 48,765 ms와 남은 시간 83 ms를 고정했다. 브라우저에서 앞당긴 20 ms가 ESP32 웹 처리 진입에도 그대로 반영되고 네 번째와 다섯 번째의 송신 처리 이후 전달 시간이 같다고 가정했다. 두 보드의 절대 시각을 서로 빼지 않는다.

| ESP32에서 가정한 조건 | 다섯 번째 송신 처리 | 두 명령의 간격 | 네 번째 만료까지 여유 |
|---|---:|---:|---:|
| 기존 송신 처리 시각 복원 | 48,864 ms | 99 ms | 16 ms 초과 |
| UART 대기만 0 ms | 48,847 ms | 82 ms | 1 ms |
| 브라우저 전송 20 ms 단축, ESP32 대기 17 ms | 48,844 ms | 79 ms | 4 ms |
| 브라우저 전송 20 ms 단축, ESP32 대기 0 ms | 48,827 ms | 62 ms | 21 ms |

**21 ms는 가정한 여유다.** 188번을 발급하기 직전의 상태 시각 48,749 ms를 발급 시각의 하한으로 쓰면 마지막 행의 전송 잔여 시간은 `200 − (48,827 − 48,749 + 2) = 120 ms`다. 직전 회신 48,796 ms를 기준으로 `hold_ms = 29`다. [STM32 공통 검사](../../shared/drive_set_timing.h)에서 전달 상한 `62 + 2 − 29 = 35 ms`를 더 공제하면 새 목표에는 85 ms가 남는다. 이 가정에서 ESP32 대기만 0~21 ms로 바꾼 C 검사에서는 20 ms까지 접수하고 21 ms에서 만료했다. 이후 갱신까지 보장하지 않는다.

## 검사 범위

- [실패 기록·브라우저 검사](../track_183/test_drive_wake.py)와 [UART 이벤트 모형](../track_183/drive_wake_host.c)을 포함해 486건 통과. 요청표 중복·역순·소실, 응답 오류·시간 초과, 종료·키 해제, 큐 포화와 분할 읽기를 검사했다. 설치된 ESP-IDF v6.0.2의 읽기 함수도 PC 수신 버퍼 모형에서 실행했다.
- TRK183 켬·끔 두 구성의 ASan/UBSan 검사 통과. 추가로 기존 WebSocket 검사기의 함수 추출 목록에서 빠졌던 `ws_receive_from`을 복원해 W5 21건과 어댑터 22건을 통과했다. PC의 모의 이벤트 순서는 실제 RTOS의 실행 시간 측정과 구분한다.
- 후속 실물 시험에서 목표 19번까지 적용했다. 목표 5번의 웹 수신에서 UART 쓰기 기록까지 2 ms가 걸렸다. K1 순번 단절로 중단되어 시간 종료와 제어권 반납은 확인하지 못했다.

프로젝트 루트에서 다음 명령으로 PC 검사를 재현한다.

~~~sh
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183 03_Firmware/tests/manual_181 05_ROS2_Integration/bench/nav2_first_goal/test_ros2_drive.py 04_PC_Serial_Control/tests/test_monitor_wifi183.py 04_PC_Serial_Control/tests/test_monitor_c46.py assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/replay_page.py
python3 -B 03_Firmware/tests/common_drive/check_drive_link.py
W5_HOST_CC=cc python3 -B 03_Firmware/tests/test_wifi_control_main.py 03_Firmware/esp32_wifi_link/main/wifi_link_main.c
~~~

## 변경 전후 코드 읽는 법

이미 적용된 코드다. 다시 입력할 필요가 없다. 행 범위는 양 끝을 포함한다. 원본 `bea07647`을 기준으로 파일별 아래쪽부터 교체하면 각 파일의 반영본과 일치한다. 화면의 C 문자열도 파일에 저장한 형태로 실었다.

## 1. `drive_wake_uart`와 `drive_uart_read`

**기존 코드**　기존에는 전용 파일이 없었다. 아래 5절의 UART 읽기에서 직접 대기했다.

**교체 코드**

- **역할**　하나의 UART 작업이 수신 데이터와 웹 요청 중 먼저 들어온 쪽에 반응한다.
- **연결**　웹 처리가 끝나면 `drive_wake_uart`가 큐에 신호를 넣는다. `stm_uart_rx_task`는 `drive_uart_read`가 반환한 바이트 수만큼 기존 파서를 호출한다.
- **변경**　첫 읽기에서 데이터가 있으면 즉시 반환하고 음수도 그대로 전달한다. 비었을 때만 최대 20 ms 동안 이벤트를 기다린다. 이벤트가 없어도 다시 읽고 기한을 검사한다. `UART_EVENT_MAX`는 이 큐 안에서만 쓰는 알림 값이다. 큐가 이미 찼으면 받을 이벤트가 있으므로 웹 작업을 멈추지 않는다.
- **교체 범위**　새 파일 [bench/drive_wake.inc 1~23행](../../esp32_wifi_link/main/bench/drive_wake.inc#L1-L23) 전체다.

~~~c
/* Only stm_uart_rx_task reads the ring buffer and dispatches commands.
 * Both hardware and software events are hints, never a command or a byte count. */
static QueueHandle_t s_stm_events;

static void drive_wake_uart(void)
{
    if (!s_stm_events) return;
    const uart_event_t wake = {.type = UART_EVENT_MAX};
    /* A full queue already guarantees a wake. Never block the WS task. */
    (void)xQueueSend(s_stm_events, &wake, 0);
}

static int drive_uart_read(uint8_t *bytes, size_t capacity)
{
    /* A single RX event can cover multiple chunks. Check for leftovers first. */
    int count = uart_read_bytes(STM_UART_PORT, bytes, capacity, 0);
    if (count != 0) return count;

    uart_event_t event;
    (void)xQueueReceive(s_stm_events, &event, pdMS_TO_TICKS(20));
    /* Dispatch even on a timeout or a software wake with no RX bytes. */
    return uart_read_bytes(STM_UART_PORT, bytes, capacity, 0);
}
~~~

## 2. `drive_wake_uart` 선언과 연결 해제 처리

**기존 코드**　`bea07647`의 `wifi_link_main.c` 490~529행이다.

~~~c
#if TMR_ESP_DUTY_BENCH_ENABLED
#include "bench/bench_ws_parser.inc"
#include "bench/bench_owner.inc"

static int pv_snapshot(wifi_ws_session_t *, char *, size_t);
static esp_err_t pv_receive(httpd_req_t *, wifi_ws_session_t *, const uint8_t *, size_t);
#endif

static void wifi_control_closed(uint32_t id)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_ESP_DUTY_BENCH_ENABLED
    preview_closed_locked(id);
#endif
    wifi_control_executor_owner_closed(&s_control, id, wifi_control_now());
    if (s_wifi_command_owner_session_id == id) {
        s_wifi_command_owner_session_id = 0U;
        (void)xQueueReset(s_wifi_command_queue);
    }
    wifi_control_cleanup_locked();
    xSemaphoreGive(s_stm_lock);
}

static void wifi_control_transport_lost(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_ESP_DUTY_BENCH_ENABLED
    preview_transport_lost_locked();
#endif
    wifi_uart_test_cancel_locked();
    /* An unrelated read-only tab must not stop a different owner. This helper
     * is for loss of the whole transport; per-session loss uses closed(id). */
    if (s_control.state.owner.ws_session_id != 0U) {
        wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_OWNER_CLOSED, wifi_control_now());
    }
    s_wifi_command_owner_session_id = 0U;
    (void)xQueueReset(s_wifi_command_queue);
    wifi_control_cleanup_locked();
    xSemaphoreGive(s_stm_lock);
}
~~~

**교체 코드**

- **역할**　`wifi_control_closed`는 해당 연결의 제어권을 정리하고 `wifi_control_transport_lost`는 전송 경로 전체의 유실을 처리한다.
- **연결**　세션 해제와 통신 오류 처리가 기존 종료 상태를 기록한다. UART 작업은 그 상태를 읽고 기존 종료 절차를 실행한다.
- **변경**　두 경로 모두 잠금을 풀고 알린다. 다른 탭의 종료를 소유자 종료로 처리할지 결정하는 기존 조건은 유지한다.
- **교체 범위**　`wifi_link_main.c` 원본 490~529행을 [490~538행](../../esp32_wifi_link/main/wifi_link_main.c#L490-L538)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
#if TMR_ESP_DUTY_BENCH_ENABLED
#include "bench/bench_ws_parser.inc"
#include "bench/bench_owner.inc"

#if TMR_TRACK183_ENABLED
static void drive_wake_uart(void);
#endif
static int pv_snapshot(wifi_ws_session_t *, char *, size_t);
static esp_err_t pv_receive(httpd_req_t *, wifi_ws_session_t *, const uint8_t *, size_t);
#endif

static void wifi_control_closed(uint32_t id)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_ESP_DUTY_BENCH_ENABLED
    preview_closed_locked(id);
#endif
    wifi_control_executor_owner_closed(&s_control, id, wifi_control_now());
    if (s_wifi_command_owner_session_id == id) {
        s_wifi_command_owner_session_id = 0U;
        (void)xQueueReset(s_wifi_command_queue);
    }
    wifi_control_cleanup_locked();
    xSemaphoreGive(s_stm_lock);
#if TMR_ESP_DUTY_BENCH_ENABLED && TMR_TRACK183_ENABLED
    drive_wake_uart();
#endif
}

static void wifi_control_transport_lost(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_ESP_DUTY_BENCH_ENABLED
    preview_transport_lost_locked();
#endif
    wifi_uart_test_cancel_locked();
    /* An unrelated read-only tab must not stop a different owner. This helper
     * is for loss of the whole transport; per-session loss uses closed(id). */
    if (s_control.state.owner.ws_session_id != 0U) {
        wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_OWNER_CLOSED, wifi_control_now());
    }
    s_wifi_command_owner_session_id = 0U;
    (void)xQueueReset(s_wifi_command_queue);
    wifi_control_cleanup_locked();
    xSemaphoreGive(s_stm_lock);
#if TMR_ESP_DUTY_BENCH_ENABLED && TMR_TRACK183_ENABLED
    drive_wake_uart();
#endif
}
~~~

## 3. `stm_uart_init`의 이벤트 큐

**기존 코드**　`bea07647`의 `wifi_link_main.c` 1005~1027행이다.

~~~c
#define STM_UART_LINE_SIZE 512U

/* 이 수신 상태는 stm_uart_rx_task만 사용한다. */
static char s_stm_rx_line[STM_UART_LINE_SIZE];
static size_t s_stm_rx_length;

/* 수신 시작 시 이미 전송 중인 첫 줄은 버린다. */
static bool s_stm_discard_until_lf = true;

static void stm_uart_init(void)
{
    const uart_config_t config = {
        .baud_rate = 115200,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT
    };

    ESP_ERROR_CHECK(uart_driver_install(
        STM_UART_PORT, STM_UART_RX_BUFFER_SIZE,
        0, 0, NULL, 0));
~~~

**교체 코드**

- **역할**　UART1의 수신 버퍼와 드라이버를 준비한다.
- **연결**　`app_main`에서 드라이버를 설치할 때 이벤트 큐 핸들을 받고 이후 UART 작업과 웹 처리기가 공유한다.
- **변경**　TRK183 시험 빌드에만 32칸 큐를 둔다. 송신 버퍼 0, 수신 버퍼 1,024바이트, 115200 bps는 유지한다. 큐 한 칸이 명령 하나를 뜻하지 않는다.
- **교체 범위**　`wifi_link_main.c` 원본 1005~1027행을 [1014~1046행](../../esp32_wifi_link/main/wifi_link_main.c#L1014-L1046)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
#define STM_UART_LINE_SIZE 512U

#if TMR_ESP_DUTY_BENCH_ENABLED && TMR_TRACK183_ENABLED
#include "bench/drive_wake.inc"
#endif

/* 이 수신 상태는 stm_uart_rx_task만 사용한다. */
static char s_stm_rx_line[STM_UART_LINE_SIZE];
static size_t s_stm_rx_length;

/* 수신 시작 시 이미 전송 중인 첫 줄은 버린다. */
static bool s_stm_discard_until_lf = true;

static void stm_uart_init(void)
{
    const uart_config_t config = {
        .baud_rate = 115200,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT
    };

#if TMR_ESP_DUTY_BENCH_ENABLED && TMR_TRACK183_ENABLED
    ESP_ERROR_CHECK(uart_driver_install(
        STM_UART_PORT, STM_UART_RX_BUFFER_SIZE,
        0, 32, &s_stm_events, 0));
#else
    ESP_ERROR_CHECK(uart_driver_install(
        STM_UART_PORT, STM_UART_RX_BUFFER_SIZE,
        0, 0, NULL, 0));
#endif
~~~

## 4. `pv_receive`의 요청 판정과 알림

**기존 코드**　`bea07647`의 `bench/bench_web.inc` 117~120행이다.

~~~c
    const bool accepted=parsed && !late && pv_admit_locked(s,&m);
    if (!accepted) preview_closed_locked(s->id);
    xSemaphoreGive(s_stm_lock);
    char buf[192];
~~~

**교체 코드**

- **역할**　브라우저와 ROS 2의 요청을 검사하고 기존 상태에 반영한 뒤 접수 결과를 회신한다.
- **연결**　`ws_receive_from`에서 전달한 데이터를 `pv_admit_locked`로 검사한다. 실제 쓰기는 UART 작업이 담당한다.
- **변경**　유효한 DV1 시작·갱신과 종료 요청, 거절 후의 정리 경로에서 잠금을 푼 직후 UART 작업을 깨운다. 신호에 속도나 순번을 넣지 않아 뒤늦은 알림이 과거 명령을 재생할 수 없다.
- **교체 범위**　`bench/bench_web.inc` 원본 117~120행을 [117~123행](../../esp32_wifi_link/main/bench/bench_web.inc#L117-L123)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
    const bool accepted=parsed && !late && pv_admit_locked(s,&m);
    if (!accepted) preview_closed_locked(s->id);
    xSemaphoreGive(s_stm_lock);
#if TMR_TRACK183_ENABLED
    if (!accepted || m.dv1 || m.op==PV_RELEASE) drive_wake_uart();
#endif
    char buf[192];
~~~

## 5. `stm_uart_rx_task`의 수신과 송신 순서

**기존 코드**　`bea07647`의 `wifi_link_main.c` 2871~2876행이다.

~~~c
        stm_uart_dispatch();

        const int count = uart_read_bytes(
            STM_UART_PORT, bytes, sizeof(bytes),
            pdMS_TO_TICKS(20)
        );
~~~

**교체 코드**

- **역할**　상태와 회신을 읽고 보낼 명령이 있는지 확인한다.
- **연결**　반복문에서 읽기 전후로 `stm_uart_dispatch`를 호출한다. 음수는 기존 통신 오류 경로로 보내고 0이면 바이트 처리 없이 송신 조건을 확인한다.
- **변경**　TRK183은 현재 버퍼에 든 만큼 최대 64바이트를 읽는다. 63바이트만 있어도 다음 바이트를 기다리지 않는다. 다른 빌드의 읽기 방식은 유지한다.
- **교체 범위**　`wifi_link_main.c` 원본 2871~2876행을 [2890~2899행](../../esp32_wifi_link/main/wifi_link_main.c#L2890-L2899)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
        stm_uart_dispatch();

#if TMR_ESP_DUTY_BENCH_ENABLED && TMR_TRACK183_ENABLED
        const int count = drive_uart_read(bytes, sizeof(bytes));
#else
        const int count = uart_read_bytes(
            STM_UART_PORT, bytes, sizeof(bytes),
            pdMS_TO_TICKS(20)
        );
#endif
~~~

## 6. 브라우저의 요청표 상태

**기존 코드**　`bea07647`의 `ui/track183.inc` 212~214행이다.

~~~c
    "let view,at=-Infinity,epoch,plan,record,prepared=0,pressed=false,held=false,live=false,done=false;\n"
    "let ending=false,stopAt=0,q=0,awaiting=0,sentAt=0,begin=0,points=[],lastStatus;\n"
    "const positive=n=>Number.isInteger(n)&&n>0&&n<=4294967295;\n"
~~~

**교체 코드**

- **역할**　현재 시험에 쓸 수 있는 요청표와 이미 본 최대 번호를 분리한다.
- **연결**　`start`에서 기준 번호를 기록하고 `ws.onmessage`에서 받은 새 번호를 `refreshDrive`로 전달한다.
- **변경**　`driveTicket`은 대기 중인 한 장, `highestTicket`은 중복과 역순을 거르는 값이다. ESP32가 번호를 소진하면 0을 보내므로 번호를 순환시키지 않는다.
- **교체 범위**　`ui/track183.inc` 원본 212~214행을 [212~215행](https://github.com/pr0ved99/TIL/blob/32eed90d2a09c91ebcb34d54461b1f8a7d7fb39c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L212-L215)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
    "let view,at=-Infinity,epoch,plan,record,prepared=0,pressed=false,held=false,live=false,done=false;\n"
    "let ending=false,stopAt=0,q=0,awaiting=0,sentAt=0,begin=0,points=[],lastStatus;\n"
    "let driveTicket=0,highestTicket=0;\n"
    "const positive=n=>Number.isInteger(n)&&n>0&&n<=4294967295;\n"
~~~

## 7. `send`와 `refreshDrive`

**기존 코드**　`bea07647`의 `ui/track183.inc` 329~335행이다.

~~~c
    "function send(op,suffix){\n"
    "  if(ws.readyState!==1||ws.bufferedAmount)return lost();\n"
    "  awaiting=++q;sentAt=now();\n"
    "  const frame='BV,'+op+',b='+epoch.boot+',s='+epoch.session+',q='+q+suffix;\n"
    "  try{ws.send(frame)}catch{return lost()}\n"
    "  note('request',{q,op,frame});\n"
    "}\n"
~~~

**교체 코드**

- **역할**　`send`는 전송 순번과 시각을 기록한다. `refreshDrive`는 목표 한 건을 보낼 조건을 검사한다.
- **연결**　현재 유효한 요청표와 좌우 목표를 읽고 `DV1_SET`을 생성한다. `send`가 실제 WebSocket과 저장용 요청 기록을 담당한다.
- **변경**　기존 응답 대기가 끝나고 G 유지, 확인란, 포커스와 화면 상태가 모두 맞아야 한다. 수신 후 50 ms 이상 지난 요청표는 버린다. 직전 전송 후 최소 50 ms를 지키고 보내기 직전에 요청표를 소비한다.
- **교체 범위**　`ui/track183.inc` 원본 329~335행을 [330~346행](https://github.com/pr0ved99/TIL/blob/32eed90d2a09c91ebcb34d54461b1f8a7d7fb39c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L330-L346)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
    "function send(op,suffix){\n"
    "  if(ws.readyState!==1||ws.bufferedAmount)return lost();\n"
    "  awaiting=++q;sentAt=now();\n"
    "  const frame='BV,'+op+',b='+epoch.boot+',s='+epoch.session+',q='+q+suffix;\n"
    "  try{ws.send(frame)}catch{return lost()}\n"
    "  note('request',{q,op,frame});\n"
    "}\n"
    "function refreshDrive(){\n"
    "  if(!live||ending||done||!held||record.wire!=='DV1'||awaiting||!driveTicket)return;\n"
    "  if(!check.checked||document.hidden||!document.hasFocus())return cancel('deadline');\n"
    "  if(now()-at>=50){driveTicket=0;return}\n"
    "  if(now()-sentAt>=50){\n"
    "    const [l,r]=targets();\n"
    "    const ticket=driveTicket;driveTicket=0;\n"
    "    send('DV1_SET',',k='+ticket+',sel=1,l='+l+',r='+r);\n"
    "  }\n"
    "}\n"
~~~

## 8. `start`의 기동 요청표

**기존 코드**　`bea07647`의 `ui/track183.inc` 353~357행이다.

~~~c
    "  result.textContent='시험 요청 전송';\n"
    "  if(plan.mode==='I'&&view.dv1!==true)return lost();\n"
    "  if(plan.mode==='I'&&view.dv1){record.wire='DV1';record.planWire=encode(plan)}\n"
    "  send(record.wire==='DV1'?'DV1_RUN':'TX1_RUN',',k='+view.k44+',v='+encode(plan));\n"
    "}\n"
~~~

**교체 코드**

- **역할**　G를 처음 누르면 제어 모드와 최초 명령을 확정한다.
- **연결**　준비 상태의 `view.k44`를 시작 요청에 사용한다. 다음 상태의 번호는 이보다 커야 한다.
- **변경**　PI의 시작 번호를 기록해 시작 요청표를 속도 갱신에 다시 쓰지 않는다. TX1 시작은 그대로다.
- **교체 범위**　`ui/track183.inc` 원본 353~357행을 [364~368행](https://github.com/pr0ved99/TIL/blob/32eed90d2a09c91ebcb34d54461b1f8a7d7fb39c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L364-L368)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
    "  result.textContent='시험 요청 전송';\n"
    "  if(plan.mode==='I'&&view.dv1!==true)return lost();\n"
    "  if(plan.mode==='I'&&view.dv1){record.wire='DV1';record.planWire=encode(plan);highestTicket=view.k44}\n"
    "  send(record.wire==='DV1'?'DV1_RUN':'TX1_RUN',',k='+view.k44+',v='+encode(plan));\n"
    "}\n"
~~~

## 9. `tick` 이후 재평가

**기존 코드**　`bea07647`의 `ui/track183.inc` 391~394행이다.

~~~c
    "  else if(!prepared&&now()-at>=150)draw();\n"
    "}\n"
    "setInterval(tick,25);\n"
    "ws.onopen=()=>ws.send('HELLO');\n"
~~~

**교체 코드**

- **역할**　25 ms마다 기존 기한과 종료 조건부터 확인한다.
- **연결**　응답이 50 ms보다 일찍 왔을 때 다음 주기에 `refreshDrive`를 호출한다.
- **변경**　다음 화면 표본이 없어도 아직 유효한 요청표를 한 번 사용할 수 있다. 종료 중이거나 새 요청표가 없으면 아무것도 보내지 않는다.
- **교체 범위**　`ui/track183.inc` 원본 391~394행을 [402~405행](https://github.com/pr0ved99/TIL/blob/32eed90d2a09c91ebcb34d54461b1f8a7d7fb39c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L402-L405)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
    "  else if(!prepared&&now()-at>=150)draw();\n"
    "}\n"
    "setInterval(()=>{tick();refreshDrive()},25);\n"
    "ws.onopen=()=>ws.send('HELLO');\n"
~~~

## 10. `ws.onmessage`의 응답 처리

**기존 코드**　`bea07647`의 `ui/track183.inc` 422~430행이다.

~~~c
    "  if(x.kind==='pv_ack'){\n"
    "    if(!live)return;\n"
    "    note('ack',x);\n"
    "    if(ending)return;\n"
    "    if(!awaiting||x.q!==awaiting||x.accepted!==true)return cancel('rejected');\n"
    "    awaiting=0;return;\n"
    "  }\n"
    "  if(x.tx1!==true||x.ar1||x.gd4||x.gd3||x.gd2||x.gd1)return lost();\n"
    "  at=now();view=x;el('state').textContent=x.phase;telemetry(x);\n"
~~~

**교체 코드**

- **역할**　세션과 요청 순번이 맞는 수락 응답을 처리한다.
- **연결**　`pv_ack`가 오면 대기를 해제하고 가장 최근의 사용 가능한 표를 확인한다. 다음 `pv_state`가 오면 이전 표부터 지운다.
- **변경**　거절이나 다른 순번은 기존 중단 경로로 보낸다. 정상 응답이면 다음 표본을 기다리지 않고 재평가한다.
- **교체 범위**　`ui/track183.inc` 원본 422~430행을 [433~442행](https://github.com/pr0ved99/TIL/blob/32eed90d2a09c91ebcb34d54461b1f8a7d7fb39c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L433-L442)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
    "  if(x.kind==='pv_ack'){\n"
    "    if(!live)return;\n"
    "    note('ack',x);\n"
    "    if(ending)return;\n"
    "    if(!awaiting||x.q!==awaiting||x.accepted!==true)return cancel('rejected');\n"
    "    awaiting=0;refreshDrive();return;\n"
    "  }\n"
    "  if(x.tx1!==true||x.ar1||x.gd4||x.gd3||x.gd2||x.gd1)return lost();\n"
    "  driveTicket=0;\n"
    "  at=now();view=x;el('state').textContent=x.phase;telemetry(x);\n"
~~~

## 11. `ws.onmessage`의 DV1 상태 처리

**기존 코드**　`bea07647`의 `ui/track183.inc` 456~464행이다.

~~~c
    "    if(x.phase!=='LINK'||!x.fresh)return cancel('state');\n"
    "    if(ending)return;\n"
    "    result.textContent='PI · 접수 '+x.accepted+' · 적용 '+x.applied;draw();\n"
    "    if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=50){\n"
    "      const [l,r]=targets();\n"
    "      send('DV1_SET',',k='+x.k44+',sel=1,l='+l+',r='+r);\n"
    "    }\n"
    "    return;\n"
    "  }\n"
~~~

**교체 코드**

- **역할**　검증을 통과한 `LINK`에서 최신 요청표를 고른다.
- **연결**　부팅 번호, 소유자, 제어 번호, 상태와 유효성을 검사한 뒤 호출한다. 종료 상태는 위쪽 분기에서 이미 반환한다.
- **변경**　응답을 기다리는 중에도 새 표를 기억한다. 중복·역순·0은 대기 중인 표를 되살리지 않는다. 사용 가능 여부를 한 함수에서 판정한다.
- **교체 범위**　`ui/track183.inc` 원본 456~464행을 [468~474행](https://github.com/pr0ved99/TIL/blob/32eed90d2a09c91ebcb34d54461b1f8a7d7fb39c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L468-L474)으로 바꾸고 그 밖의 줄은 유지한다.

~~~c
    "    if(x.phase!=='LINK'||!x.fresh)return cancel('state');\n"
    "    if(ending)return;\n"
    "    result.textContent='PI · 접수 '+x.accepted+' · 적용 '+x.applied;draw();\n"
    "    if(positive(x.k44)&&x.k44>highestTicket){highestTicket=x.k44;driveTicket=x.k44}\n"
    "    refreshDrive();\n"
    "    return;\n"
    "  }\n"
~~~
