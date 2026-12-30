# 3-2 · ESP32에서 DV1 시작 요청과 회신 연결하기

**다음 단계 예습용 초안** · [3-1 제어권](owner.md) · [교체안 한 줄씩 읽기](drive_link_walkthrough.md) · [전송 규격](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md)

현재 실물용 소스에는 아래 두 블록을 적용하지 않았다. 이번 문서에서는 기존 시험과 새 주행 중 한쪽만 시작하도록 검사하고, DV1의 첫 요청 `BEGIN` 한 줄과 대조할 번호를 준비하는 지점까지 다룬다. 실제 송신과 회신 처리까지의 흐름은 뒤에 정리했다.

## 왜 기존 브라우저 쪽도 바꿔야 하나

3-1에서 `drive_owner_reserve()`는 하나의 상태를 공유하는 브라우저 PI와 ROS 2 PI 중 하나만 예약한다. 현재 설치판에서 PWM·P·PI 시험이 쓰는 [`preview_owner`](../../esp32_wifi_link/main/bench/bench_owner.inc#L1-L24)는 별도 구조체다. 서로의 상태를 읽지 않으면 두 경로가 각각 시작할 수 있다.

| 먼저 들어온 요청 | 나중에 들어온 요청 | 나중 요청을 거부하는 기준 |
|---|---|---|
| 기존 브라우저 시험 | DV1 시작 | `preview_owner.used`가 참이다. G를 놓아 `live`가 거짓이어도 정지 확인과 기존 시험 정리가 남아 있을 수 있다. |
| DV1 시작 | 기존 브라우저 시험 | `s_dv1.owner.phase`가 `OPENING`, `ACTIVE` 또는 `CLOSING`이다. |
| DV1 시작 | 다른 출처의 DV1 시작 | [3-1 예약 검사](../../esp32_wifi_link/main/drive_owner.h#L23-L34)가 이미 사용 중인 상태를 확인한다. |

시작 요청 사이의 경쟁을 막으려면 검사와 예약을 [`s_stm_lock`](../../esp32_wifi_link/main/wifi_link_main.c#L434-L448) 한 번 안에서 끝내야 한다. 기존 [독립 DISARM 처리](../../esp32_wifi_link/main/bench/bench_owner.inc#L162-L173)는 시작 검사 밖에 둔다.

## A · 시작 한 줄을 완성한 뒤 예약 확정

기존 [`preview_queue_locked()` 99~103행](../../esp32_wifi_link/main/bench/bench_owner.inc#L99-L103)이다.

```text
static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
```

기동 시간이 잘못돼 `drive_format_begin()`이 실패하는 예를 생각해 보자. 전역 상태부터 `OPENING`으로 바꾸면 송신하지 못한 요청의 회신을 계속 기다리게 된다. 아래에서는 `next`에 복사해 먼저 검사하고, 전송할 한 줄이 완성되면 그때만 실제 상태에 기록한다.

- **역할** `drive_prepare_begin_locked()`는 제어권을 예약해 BEGIN을 만들고, `preview_queue_locked()`는 기존 시험의 시작 가능 여부를 검사한다.
- **연결** 향후 ESP32 UART 태스크가 유효한 출처·연결 번호와 `base`, 환경, PI 설정을 전달한다. 반환 길이가 양수일 때만 해당 길이만큼 전송을 시도한다. [⑧ 회신 대조](../../shared/drive_feedback_history.h#L18-L38)는 `history.pending`의 전송 번호와 CRC를 사용한다.
- **변경** 두 경로가 시작 직전에 서로의 상태를 검사한다. 세션과 offer는 ESP32가 현재 가진 값으로 채운다. 기존 시험을 시작하는 나머지 코드는 보존한다.
- **교체 범위** [`bench/bench_owner.inc` 기존 99~103행](../../esp32_wifi_link/main/bench/bench_owner.inc#L99-L103)만 아래 전체로 바꾼다. 기존 104행 `const uint64_t now = wifi_control_now();`부터 함수 끝까지 그대로 둔다.

```c
#if TMR_TRACK183_ENABLED
#include "../drive_owner.h"

static struct {
    drive_owner_state_t owner;
    drive_begin_t begin;
    drive_feedback_history_t history;
} s_dv1;

static inline int drive_prepare_begin_locked(char *out, size_t size, drive_begin_t begin,
                                             drive_owner_t owner, uint32_t client, bool source_ready)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    drive_owner_state_t next = s_dv1.owner;
    const bool ready = source_ready && !preview_owner.used && next.slot.boot_id == s_boot_id &&
                       dry44_ready_locked(wifi_control_now());
    if (!drive_owner_reserve(&next, owner, client, pair41.stm, ready)) return 0;

    begin.session = next.session;
    begin.offer = pair41.round;
    const int n = drive_format_begin(out, size, &begin);
    if (!n) return 0;
    const drive_rx_frame_t frame = drive_check_frame(out, (size_t)n);
    if (frame.kind != DRIVE_RX_BEGIN) {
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
    if (s_dv1.owner.phase != DRIVE_IDLE) return false;
#endif
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
```

## B · ESP32 기동 때 번호 발급기 초기화

기존 [`app_main()` 3255~3257행](../../esp32_wifi_link/main/wifi_link_main.c#L3255-L3257)이다.

```text
        s_boot_id = esp_random();
        wifi_control_executor_init(&s_control, s_boot_id);
        wifi_control_ticket_pool_init(&s_ticket_pool, s_boot_id);
```

- **역할** `app_main()`이 ESP32 기동 번호를 만든 직후 DV1의 첫 제어 번호를 준비한다.
- **연결** [`wifi_control_owner_init()`](../../esp32_wifi_link/main/wifi_control_owner.c#L3-L12)이 현재 ESP32 기동 번호를 보관하고 다음 발급 번호를 1로 둔다. A에서 같은 값을 대조한다.
- **변경** 기존 실행기와 티켓 초기화는 유지한다. 브라우저 재접속, G 해제, 주체 전환 시에는 다시 초기화하지 않는다.
- **교체 범위** [`wifi_link_main.c` 기존 3255~3257행](../../esp32_wifi_link/main/wifi_link_main.c#L3255-L3257)을 아래 전체로 바꾼다. 기존 3254행의 조건문과 3258행의 닫는 중괄호는 유지한다.

```c
        s_boot_id = esp_random();
        wifi_control_executor_init(&s_control, s_boot_id);
        wifi_control_ticket_pool_init(&s_ticket_pool, s_boot_id);
#if TMR_TRACK183_ENABLED
        wifi_control_owner_init(&s_dv1.owner.slot, s_boot_id);
#endif
```

## 3-2에서 이어서 연결할 순서

| 순서 | 실행 위치와 값 | 실패할 때 |
|---|---|---|
| 1. 입력 확인 | 브라우저는 [연결·요청·티켓](../../esp32_wifi_link/main/bench/bench_owner.inc#L195-L228)을 확인한다. ROS 2 연결도 ESP32가 출처와 유효시간을 확인해야 한다. `source_ready`는 이 판정 결과다. | 무효 요청을 폐기한다. 예전에 거절한 요청을 자동으로 재시작하지 않는다. |
| 2. BEGIN 준비 | [기존 전송 번호 할당](../../esp32_wifi_link/main/bench/link44.inc#L263-L274)과 같은 번호 공간에서 연속 범위를 확보한다. A는 현재 offer와 두 기동 번호를 고정하고 BEGIN 121바이트의 첫 전송 번호·CRC를 저장한다. | 아직 전송하지 못한 잘못된 설정은 예약으로 남지 않는다. 번호 할당과 offer 소비 시점은 송신부에서 관리한다. |
| 3. UART 쓰기 | 실제 쓰기 직전에 취소와 offer 기한을 확인한다. 잠금을 풀고 UART 태스크 한 곳에서 쓴다. 끝의 LF를 포함하고 C 문자열의 NUL은 제외한다. | 전송 일부만 나간 경우 자동 재시도하지 않는다. 권한을 회수하고 독립 정지 경로를 사용한다. |
| 4. 회신 받기 | [UART 수신 분기](../../esp32_wifi_link/main/wifi_link_main.c#L2599-L2622)에서 DV1 회신을 구분한다. [⑧](../../shared/drive_feedback_history.h#L18-L38)에 LF 포함 길이를 전달하고 채택한 회신만 [3-1 sync](../../esp32_wifi_link/main/drive_owner.h#L51-L68)에 넘긴다. | 다른 세션·옛 순번·CRC 불일치는 무시한다. 회신이 없을 때 기한을 연장하지 않는다. |
| 5. 목표 갱신 | `ACTIVE`에서 출처·연결·세션·기한 확인 후 [⑨](../../shared/drive_next_set.h#L9-L38)로 최신 목표 한 쌍을 만든다. | 회신 대기 중에는 새 SET을 전송하지 않는다. 목표 0은 일시 정지이고, 만료되면 세션을 닫는다. |
| 6. 종료 | G 해제·취소·유실 시 먼저 권한과 대기 목표를 지운다. [END](../../shared/drive_end.h#L23-L45)를 우선하고 [종료 후 표본](../../esp32_wifi_link/main/bench/link44.inc#L485-L518)과 종료 회신을 같은 세션으로 대조한다. | SET 응답을 기다리느라 정지를 늦추지 않는다. 근거가 끊기면 정지 미확인으로 남긴다. |

## PC에서 확인한 범위

두 블록을 임시 복사본에 적용해 기존 ESP32 PC 모형과 함께 실행했다. TRK183을 켠 구성에서 준비 불충족, 재기동 신호, 잘못된 기동 시간, 짧은 버퍼를 거부했다. 기존 시험이 먼저 시작한 경우와 DV1이 먼저 시작한 경우를 모두 확인했다. 정상 BEGIN 121바이트를 복원한 뒤 전송 번호·CRC가 일치하는 A로 `OPENING → ACTIVE`를 확인했다. TRK183을 끈 구성도 컴파일했다.

실제 ESP32 소스에 두 블록을 적용하거나 기기와 통신하지 않았다. 이 초안만으로는 DV1 시작 요청을 보내지 않는다. 입력 출처 연결, 실제 UART 송수신·취소 경쟁과 타이밍, 정지 표본 연결은 이후 확인할 항목이다.
