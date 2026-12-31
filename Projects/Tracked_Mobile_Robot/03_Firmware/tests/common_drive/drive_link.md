# 3-2 · ESP32에서 DV1 시작 요청 준비하기

**현행 소스**　[주행 코드 대조표](../../TRK183_Drive_Names_ko.md) · [현재 PI 계산을 한 줄씩 읽기](drive_pi_walkthrough.md)　아래 예제는 3-2단계의 `ee41d8e2` 기준이다. [현재 BEGIN 송신 함수](../../esp32_wifi_link/main/bench/drive_begin_tx.inc#L62)는 62행에서 시작한다.

**ESP32 소스 반영 · PC 검사 통과** · [3-1 제어권](owner.md) · [저장본 한 줄씩 읽기](drive_link_walkthrough.md) · [전송 규격](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md)

아래 A와 B를 ESP32 소스에 반영했다. **`BEGIN`은 주행 세션을 열어 달라는 첫 요청이다.** ESP32는 이 한 줄을 완성할 수 있을 때만 자리를 예약한다. [UART 송신부](drive_begin_tx.md)가 이 함수를 호출한다. [실물 인계 3차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)에서 브라우저 종료 후 ROS 2의 새 BEGIN과 좌우 0 접수·적용·반납까지 확인했다.

[PC 예시](drive_link_host.c)에서 기존 브라우저 창 7이 시험 중이면 ROS 2 연결 8의 요청은 거절된다. 창 7의 시험을 정리한 뒤 새 요청을 받으면 다음 순서로 처리한다.

1. 복사본 `next`에 세션 1을 예약한다. 설정이 잘못되면 이 복사본을 버린다. 다음 요청에도 세션 1을 쓸 수 있다.
2. 정상 요청이면 STM32가 제시한 회차 8과 전송 번호 100을 담아 121바이트를 만든다. 이때 예약을 확정하고 `OPENING`에서 기다린다.
3. PC에서 전송 번호 100에 대한 회신을 넣는다. 요청의 CRC가 다르면 무시한다. 같은 세션의 첫 유효 회신 `A`를 받아야 `ACTIVE`로 넘어간다. 모터 목표는 이후 `SET`으로 전달한다.

## 왜 기존 브라우저 쪽도 바꿔야 하나

3-1에서 `drive_owner_reserve()`는 하나의 상태를 공유하는 브라우저 PI와 ROS 2 PI 중 하나만 예약한다. 현재 설치판에서 PWM·P·PI 시험이 쓰는 [`preview_owner`](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L1-L24)는 별도 구조체다. 서로의 상태를 읽지 않으면 두 경로가 각각 시작할 수 있다.

| 먼저 들어온 요청 | 나중에 들어온 요청 | 나중 요청을 거부하는 기준 |
|---|---|---|
| 기존 브라우저 시험 | DV1 시작 | `preview_owner.used`가 참이다. G를 놓아 `live`가 거짓이어도 정지 확인과 기존 시험 정리가 남아 있을 수 있다. |
| DV1 시작 | 기존 브라우저 시험 | `s_dv1.request.client`가 0이 아니거나 `s_dv1.owner.phase`가 `OPENING`, `ACTIVE` 또는 `CLOSING`이다. |
| DV1 시작 | 다른 출처의 DV1 시작 | [3-1 예약 검사](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/drive_owner.h#L23-L34)가 이미 사용 중인 상태를 확인한다. |

시작 요청 사이의 경쟁을 막으려면 검사와 예약을 [`s_stm_lock`](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L434-L448) 한 번 안에서 끝내야 한다. 기존 [독립 DISARM 처리](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L221-L235)는 시작 검사 밖에 둔다.

## A · 시작 한 줄을 완성한 뒤 예약 확정

변경 전 `f15007e3`의 `preview_queue_locked()` 99~103행이다. [현재 함수](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L155-L175)는 155행에서 시작한다.

```text
static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
```

기동 시간이 잘못돼 `drive_format_begin()`이 실패하는 예를 생각해 보자. 전역 상태부터 `OPENING`으로 바꾸면 송신하지 못한 요청의 회신을 계속 기다리게 된다. 아래에서는 `next`에 복사해 먼저 검사하고, 전송할 한 줄이 완성되면 그때만 실제 상태에 기록한다.

- **역할** `drive_prepare_begin_locked()`는 제어권을 예약해 BEGIN을 만들고, `preview_queue_locked()`는 기존 시험의 시작 가능 여부를 검사한다.
- **연결** [UART 태스크의 송신 함수](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L54-L104)가 유효한 출처·연결 번호와 `base`, 환경, PI 설정을 전달한다. 반환 길이가 양수일 때만 해당 길이만큼 전송을 시도한다. [⑧ 회신 대조](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/shared/drive_feedback_history.h#L18-L38)는 `history.pending`의 전송 번호와 CRC를 사용한다.
- **변경** 두 경로가 시작 직전에 서로의 상태를 검사한다. 세션과 offer는 ESP32가 현재 가진 값으로 채운다. 기존 시험을 시작하는 나머지 코드는 보존한다.
- **교체 범위** `bench/bench_owner.inc` 기존 99~103행을 [현재 109~162행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L109-L162)으로 교체했다. 기존 104행부터의 본문은 현재 163행부터 이어진다.

```c
#if TMR_TRACK183_ENABLED
#include "../drive_owner.h"

static struct {
    drive_owner_state_t owner;
    drive_begin_t begin;
    drive_feedback_history_t history;
    uint32_t peer_boot;  /* Only a verified DV1 peer may set this. TRK183 MATCH is insufficient. */
    struct {
        drive_begin_t begin;
        drive_owner_t owner;
        uint32_t client;  /* zero means no request */
        uint64_t queued_at;
    } request;
    uint64_t sent_at;
    const char *failure;
} s_dv1;

static inline int drive_prepare_begin_locked(char *out, size_t size, drive_begin_t begin,
                                             drive_owner_t owner, uint32_t client, uint64_t deadline)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    drive_owner_state_t next = s_dv1.owner;
    const bool ready = s_dv1.peer_boot == pair41.stm && !preview_owner.used &&
                       next.slot.boot_id == s_boot_id &&
                       dry44_ready_locked(wifi_control_now());
    if (!drive_owner_reserve(&next, owner, client, pair41.stm, ready)) return 0;

    begin.session = next.session;
    begin.offer = pair41.round;
    const int n = drive_format_begin(out, size, &begin);
    if (!n) return 0;
    const drive_rx_frame_t frame = drive_check_frame(out, (size_t)n);
    if (frame.kind != DRIVE_RX_BEGIN || wifi_control_now() >= deadline) {
        out[0] = '\0';
        return 0;
    }

    s_dv1.owner = next;
    s_dv1.begin = begin;
    s_dv1.history = (drive_feedback_history_t){.pending = {begin.base, frame.crc}};
    return n;
}
#endif

static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
#if TMR_TRACK183_ENABLED
    if (s_dv1.request.client || s_dv1.owner.phase != DRIVE_IDLE) return false;
#endif
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
```

## B · ESP32 기동 때 번호 발급기 초기화

변경 전 `f15007e3`의 [`app_main()` 3255~3257행](https://github.com/pr0ved99/TIL/blob/f15007e38ad606c4226d8340a9721dfd66726e27/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3255-L3257)이다.

```text
        s_boot_id = esp_random();
        wifi_control_executor_init(&s_control, s_boot_id);
        wifi_control_ticket_pool_init(&s_ticket_pool, s_boot_id);
```

- **역할** `app_main()`이 ESP32 기동 번호를 만든 직후 DV1의 첫 제어 번호를 준비한다.
- **연결** [`wifi_control_owner_init()`](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_control_owner.c#L3-L12)이 현재 ESP32 기동 번호를 보관하고 다음 발급 번호를 1로 둔다. A에서 같은 값을 대조한다.
- **변경** 기존 실행기와 티켓 초기화는 유지한다. 브라우저 재접속, G 해제, 주체 전환 시에는 다시 초기화하지 않는다.
- **교체 범위** `wifi_link_main.c` 기존 3255~3257행을 [현재 3272~3277행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3272-L3277)으로 교체했다. 바깥 조건문과 닫는 중괄호는 유지했다.

```c
        s_boot_id = esp_random();
        wifi_control_executor_init(&s_control, s_boot_id);
        wifi_control_ticket_pool_init(&s_ticket_pool, s_boot_id);
#if TMR_TRACK183_ENABLED
        wifi_control_owner_init(&s_dv1.owner.slot, s_boot_id);
#endif
```

## 3-2 연결 순서와 현재 범위

| 순서 | 실행 위치와 값 | 실패할 때 |
|---|---|---|
| 1. 입력 확인 | 브라우저는 [연결·요청·티켓](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L257-L290)을 확인한다. ROS 2 연결도 ESP32가 출처와 유효시간을 확인해야 한다. `source_ready`는 이 판정 결과다. 현재 PC에서만 모의한다. | 무효 요청을 폐기한다. 예전에 거절한 요청을 자동으로 재시작하지 않는다. |
| 2. BEGIN 준비 | [기존 전송 번호 할당](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L263-L274)과 같은 번호 공간에서 연속 범위를 확보한다. A는 현재 offer와 두 기동 번호를 고정하고 BEGIN 121바이트의 첫 전송 번호·CRC를 저장한다. | 아직 전송하지 못한 잘못된 설정은 예약으로 남지 않는다. [송신부](drive_begin_tx.md)가 번호와 회차를 한 번만 소비한다. |
| 3. UART 쓰기 | 실제 쓰기 직전에 취소와 offer 기한을 확인한다. 잠금을 풀고 UART 태스크 한 곳에서 쓴다. 끝의 LF를 포함하고 C 문자열의 NUL은 제외한다. | 전송 일부만 나간 경우 자동 재시도하지 않는다. 권한을 회수하고 독립 정지 경로를 사용한다. |
| 4. 회신 받기 | [UART 수신 분기](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2616-L2639)에서 DV1 회신을 구분한다. [⑧](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/shared/drive_feedback_history.h#L18-L38)에 LF 포함 길이를 전달하고 채택한 회신만 [3-1 sync](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/drive_owner.h#L51-L68)에 넘긴다. | 다른 세션·옛 순번·CRC 불일치는 무시한다. 회신이 없을 때 기한을 연장하지 않는다. |
| 5. 목표 갱신 | `ACTIVE`에서 출처·연결·세션·기한 확인 후 [⑨](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/shared/drive_next_set.h#L9-L38)로 최신 목표 한 쌍을 만든다. | 회신 대기 중에는 새 SET을 전송하지 않는다. 목표 0은 일시 정지이고, 만료되면 세션을 닫는다. |
| 6. 종료 | G 해제·취소·유실 시 먼저 권한과 대기 목표를 지운다. [END](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/shared/drive_end.h#L23-L45)를 우선하고 [종료 후 표본](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L485-L518)과 종료 회신을 같은 세션으로 대조한다. | SET 응답을 기다리느라 정지를 늦추지 않는다. 근거가 끊기면 정지 미확인으로 남긴다. |

## PC에서 확인한 범위

이 폴더에서 `python3 check_drive_link.py`를 실행하면 [검사기](check_drive_link.py)가 저장된 `app_main()`의 기동 번호 초기화 부분과 `bench_owner.inc`를 기존 ESP32 PC 모형에 넣는다. [검사 코드](drive_link_host.c)는 모의 시계와 전압·엔코더 표본을 사용한다.

- TRK183 켜짐과 꺼짐 모두 C11 및 ASan·UBSan 검사를 통과했다. 꺼진 구성에서도 기존 시험의 시작 요청을 받아들였다.
- 기동 불일치 신호, 만료된 회차, 허가되지 않은 출처, 잔여 속도, 후단 저전압, 유효하지 않은 기동 시간, 짧은 출력 공간에서는 예약과 이전 기록을 보존했다.
- 기존 시험 진행 중과 해제 직후에 DV1 요청을 거절했다. 반대 순서에서는 `OPENING`·`ACTIVE`·`CLOSING` 모두 기존 시험의 시작을 거절하고 별도의 `DISARM` 요청은 받아들였다.
- BEGIN 복원과 첫 회신 대조를 통과했다. 준비 함수의 UART 쓰기는 0회다. PC가 첫 회신을 직접 넣고 `drive_owner_sync()`를 호출했다.

**남은 범위**는 실제 입력과 상대 보드의 DV1 지원 확인, UART 회신 수신, SET·END와 정지 표본 연결이다. [송신 검사](drive_begin_tx.md)는 모의 UART에서 수행했다. 이 검사에서는 보드 빌드·설치와 실제 태스크 타이밍, 모터 동작을 확인하지 않는다.
