# 3-1 · ESP32에서 브라우저와 ROS 2의 제어권 나누기

**[drive_owner.h 저장본](../../esp32_wifi_link/main/drive_owner.h) · [한 줄씩 읽기](owner_walkthrough.md) · [PC에서 재현한 순서](owner_host.c)**

ESP32가 브라우저와 ROS 2 중 누구의 좌우 목표를 받을 수 있는지 결정한다. 3-1 당시 PC에서 검사한 뒤 [실제 주행 경로](drive_runtime.md)에 연결했다. [인계 3차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)에서 같은 기동의 브라우저 정지 뒤 ROS 2가 제어권을 받아 좌우 0을 적용하고 반납했다.

## 같은 로봇에 두 요청이 오면

예를 들어 ESP32 기동 번호 11, STM32 기동 번호 22에서 브라우저 창의 연결 번호가 7이라고 하자. ESP32가 그 창에 DV1 세션 1을 예약하고, ROS 2는 연결 8에서 시작을 요청한다. 아래 숫자는 PC 예시다.

| 일어난 일 | ESP32의 상태 | 새 속도 목표 SET | ROS 2가 시작할 수 있나 |
|---|---|---|---|
| 브라우저가 준비 조건을 통과해 첫 자리를 예약함 | `OPENING` | 아직 보낼 수 없음 | 대기 중에도 거부 |
| STM32가 BEGIN을 수락한 첫 직접 회신 A가 도착함 | `ACTIVE` | 창 7의 세션 1만 가능 | 거부 |
| 양쪽에 0 CPS를 요청해 `STOPPED,NONE`을 받음 | `ACTIVE` | 같은 세션에서 새 목표 가능 | 거부 |
| 브라우저가 G를 놓음 | `CLOSING` | 즉시 차단 | 거부 |
| STM32가 `OUTPUT_OFF,RELEASE`를 보냄 | `CLOSING` | 차단 | 거부 |
| `STOPPED,RELEASE`가 왔으나 ESP32 정지 표본이 부족함 | `CLOSING` | 차단 | 거부 |
| 같은 세션에 대해 종료 후 정지 표본까지 확인함 | `IDLE` | 차단 | 준비 조건을 다시 확인한 새 요청만 가능 |
| ROS 2가 새로 요청해 세션 2를 예약함 | `OPENING` | 새 BEGIN 회신을 기다림 | 이전 브라우저 요청은 폐기 |

**먼저 거부한 ROS 2 요청을 저장해 두었다가 자동 실행하지 않는다.** 같은 브라우저라도 다른 탭은 연결 번호가 다르다. 속도 목표를 바꾸려면 연결 번호와 함께 주체·두 기동 번호·DV1 세션 번호가 모두 일치해야 한다.

## 처음 읽을 때 따라갈 순서

소스의 선언 순서와 실행 순서가 다르다. 먼저 아래 순서대로 함수 안에서 바뀌는 값만 따라가 보자.

| 호출 | 확인할 줄 | 브라우저 연결 7이 출발하고 종료하는 예 |
|---|---|---|
| [`drive_owner_reserve()`](../../esp32_wifi_link/main/drive_owner.h#L23-L34) | 30~32 | 연결 7에 새 번호 1을 발급하고 `session = {BROWSER, 11, 22, 1}`을 저장한다. 이때는 `OPENING`이다. |
| [`drive_owner_sync()`](../../esp32_wifi_link/main/drive_owner.h#L51-L68) | 54~56, 64~66 | ⑧에서 채택한 첫 직접 회신 A가 정상일 때만 `ACTIVE`로 바꾼다. |
| [`drive_owner_can_set()`](../../esp32_wifi_link/main/drive_owner.h#L36-L41) | 39~40 | 세션 네 항목이 같아도 창 8은 실제 연결 번호가 달라서 거부한다. 창 7의 유효한 요청만 다음 순번·시간 검사로 넘어간다. |
| [`drive_owner_close()`](../../esp32_wifi_link/main/drive_owner.h#L43-L48) | 46~47 | G 해제 시 `slot`의 현재 연결·제어 번호는 0이 된다. 마지막 보고를 대조하려고 `session`에 1을 남기고 `CLOSING`으로 바꾼다. |
| [`drive_owner_sync()`](../../esp32_wifi_link/main/drive_owner.h#L58-L63) | 60~62 | 종료 사유가 있는 `STOPPED`와 같은 세션의 사후 정지 확인을 모두 얻으면 `session`을 비우고 `IDLE`로 돌아간다. 다음 발급 번호는 2다. |

**왜 회신을 두 번 보는가?** 첫 번째는 시작 요청을 상대가 받았는지, 마지막은 앞선 주행을 끝내고 다른 주체가 시작할 수 있는지를 판단한다. 중간에도 새 회신이 오면 상태를 갱신한다. 시작 회신 전에 취소하면 47행에서 이미 `CLOSING`이므로 뒤늦은 A가 와도 64행의 `OPENING` 조건을 통과하지 못한다.

**두 가지 0을 구분하자.** 좌우 목표 `0, 0`은 잠시 멈추라는 명령이다. 이때도 브라우저 연결 7에는 권한이 남아 있을 수 있다. 반면 `slot.control_id == 0`은 현재 연결의 권한을 거둔 상태다. 이 사실만으로 궤도가 멈췄다고 판단할 수 없다.

## 기존 코드와 변경 이유

[preview_queue_locked() 155~175행](../../esp32_wifi_link/main/bench/bench_owner.inc#L155-L175) 중 161~164행이다. 현재 브라우저 시험은 `preview_owner`에 한 명의 선택을 기록한다.

```text
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
```

[기존 preview_revoke_locked() 18~24행](../../esp32_wifi_link/main/bench/bench_owner.inc#L18-L24)은 조작 허가를 거둔다. [preview_step() 2475~2505행](../../esp32_wifi_link/main/wifi_link_main.c#L2475-L2505)은 종료 근거와 이전 브라우저 연결의 정리까지 확인해야 다음 시험을 받는다. DV1에서는 발신자가 두 종류다. ROS 2로 넘길 때도 **현재 조작 허가 회수**와 **다음 주체의 시작 허용** 사이에 정지 확인이 필요하다.

[기존 번호 발급·대조·회수 함수](../../esp32_wifi_link/main/wifi_control_owner.c#L3-L52)를 사용한다. 기존 구조체의 `ws_session_id`에는 ESP32가 관리하는 연결 번호를 넣고 `control_id`는 새 DV1 세션 번호로 쓴다. 번호가 같은 요청을 구별하는 데 [2단계 세션 대조](../../shared/drive_session.h#L27-L38)도 사용한다. 두 출처가 하나의 DV1 상태를 공유하며, 기존 실행기의 `s_control.state.owner`를 덮어쓰지 않는다.

## 새 헤더 전체

- **역할** `drive_owner_reserve()`가 자리를 예약하고 `drive_owner_can_set()`이 목표를 보낼 자격을 검사한다. `drive_owner_close()`는 자격을 회수하고 `drive_owner_sync()`는 회신과 정지 확인 결과로 상태를 갱신한다.
- **연결** ESP32의 입력 처리와 UART 처리에서 같은 상태를 사용한다. [⑧ drive_receive_feedback()](../../shared/drive_feedback_history.h#L18-L38)이 채택한 기록을 읽고 [⑨ drive_format_next_set()](../../shared/drive_next_set.h#L9-L38)을 호출하기 전에 권한을 확인한다. 실제 호출부 연결은 다음 작업이다.
- **변경** 첫 회신을 기다릴 때와 정지 확인을 기다릴 때는 양쪽 주체 모두 새 SET을 보낼 수 없다. 종료 시 기존 연결 번호를 지워도 대조할 DV1 식별자를 남긴다.
- **교체 범위** [esp32_wifi_link/main](../../esp32_wifi_link/main)에 새 파일 `drive_owner.h`를 만들고 1~71행에 아래 코드를 반영했다. 기존 `wifi_control_owner.h`, `bench_owner.inc`, `wifi_link_main.c`와 공통 헤더는 수정하지 않는다.

```c
#ifndef TMR_ESP_DRIVE_OWNER_H
#define TMR_ESP_DRIVE_OWNER_H

#include "wifi_control_owner.h"
#include "../../shared/drive_feedback_history.h"

#if TMR_TRACK183_ENABLED

typedef enum {
    DRIVE_IDLE = 0,
    DRIVE_OPENING,
    DRIVE_ACTIVE,
    DRIVE_CLOSING
} drive_owner_phase_t;

typedef struct {
    wifi_control_owner_t slot;
    drive_session_id_t session;
    drive_owner_phase_t phase;
} drive_owner_state_t;

/* One instance under s_stm_lock. Initialize slot once per ESP boot. */
static inline bool drive_owner_reserve(drive_owner_state_t *s, drive_owner_t owner,
                                       uint32_t client, uint32_t stm_boot, bool ready)
{
    if (!s || !ready || s->phase != DRIVE_IDLE || !s->slot.boot_id || !stm_boot ||
        (owner != DRIVE_OWNER_BROWSER && owner != DRIVE_OWNER_ROS2)) return false;

    uint32_t id;
    if (wifi_control_owner_reserve(&s->slot, client, &id) != WIFI_OWNER_OK) return false;
    s->session = (drive_session_id_t){owner, s->slot.boot_id, stm_boot, id};
    s->phase = DRIVE_OPENING;
    return true;
}

static inline bool drive_owner_can_set(const drive_owner_state_t *s, uint32_t client,
                                       const drive_session_id_t *id)
{
    return s && s->phase == DRIVE_ACTIVE && drive_session_matches(&s->session, id) &&
           wifi_control_owner_matches(&s->slot, id->esp_boot, client, id->session_id);
}

static inline void drive_owner_close(drive_owner_state_t *s)
{
    if (!s || s->phase == DRIVE_IDLE) return;
    wifi_control_owner_revoke(&s->slot);
    s->phase = DRIVE_CLOSING;
}

/* Use accepted history only. Pass NULL until post-end stillness is verified. */
static inline void drive_owner_sync(drive_owner_state_t *s, const drive_feedback_history_t *h,
                                    const drive_session_id_t *still)
{
    if (!s || !h || !h->last.reply_seq || s->phase == DRIVE_IDLE) return;
    const drive_feedback_t *r = &h->last.report;
    if (!drive_session_matches(&s->session, &r->session)) return;

    if (r->end_reason != DRIVE_END_NONE) {
        drive_owner_close(s);
        if (drive_end_stop_reported(&s->session, r) && drive_session_matches(&s->session, still)) {
            s->session = (drive_session_id_t){0};
            s->phase = DRIVE_IDLE;
        }
    } else if (s->phase == DRIVE_OPENING && h->last.kind == 'A' &&
               h->ack_seq == 1U && h->last.reply_seq == 1U && r->state == DRIVE_REPLY_NONE) {
        s->phase = DRIVE_ACTIVE;
    }
}

#endif
#endif
```

## 호출부와 나누는 책임

1. ESP32 기동 시 DV1용 `drive_owner_state_t` 하나를 0으로 초기화하고 `wifi_control_owner_init(&state.slot, s_boot_id)`을 한 번 호출한다. 탭을 닫거나 제어권을 넘길 때 카운터를 초기화하면 예전 번호가 재발급된다. 새 세션의 목표는 0이고 회신 기록은 비워 시작한다.
2. [브라우저와 UART가 공유하는 잠금](../../esp32_wifi_link/main/wifi_link_main.c#L434-L448) 안에서 준비 판정과 예약을 한 번에 처리한다. `ready`에는 [기존 준비 조건](../../esp32_wifi_link/main/bench/bench_owner.inc#L65-L107), 유효한 새 요청, 기존 PWM·P 등 다른 실행 경로가 비어 있다는 확인을 모두 반영한다. [3-2의 시작 검사](drive_link.md)에서 기존 경로도 DV1이 `IDLE`일 때만 시작할 수 있게 했다. 실제 송수신 중에는 잠금을 풀고 UART 쓰기는 기존 UART 태스크가 맡는다.
3. `owner`와 `client`는 ESP32가 각 입력 경로와 접속에서 알아낸 값이다. ROS 2 연결에도 ESP32가 유효한 번호를 지정해야 한다. 상대가 메시지에 적은 번호를 그대로 믿지 않는다. 여기서는 ROS 2와 ESP32 사이의 통신 방식을 결정하지 않는다.
4. `drive_owner_can_set()`은 권한만 확인한다. [세션과 목표의 200 ms 기한](../../shared/drive_target_time.h), [전송 번호와 미수신 회신](../../shared/drive_next_set.h#L14-L37), 기존 보호는 별도로 검사한다. 대기한 목표는 전송 직전에도 재확인한다. 만료·연결 유실·종료 시에는 즉시 `drive_owner_close()`를 호출하고 대기 목표를 비우며 종료 처리를 우선한다. 이 함수 자체는 모터 출력을 바꾸거나 END를 전송하지 않는다.
5. 일반 해제는 해당 연결과 세션을 대조한 후 처리한다. BEGIN 회신을 기다리는 중에도 취소할 수 있어야 한다. 독립 정지·비상정지는 SET 자격 검사에 막히지 않아야 한다. 정상 시작 회신이 늦게 도착해도 `CLOSING`을 풀지 않는다.
6. `still`은 기본적으로 `NULL`이다. [기존 두 정지 표본 대조](../../esp32_wifi_link/main/bench/link44.inc#L485-L518)에 해당하는 검사를 **이번 종료 뒤에** 통과할 때만 그 세션 식별자의 복사본을 넘긴다. 일시 정지 때의 표본을 재사용하지 않는다. 마지막 회신과 정지 표본 중 늦게 들어오는 쪽에서도 `drive_owner_sync()`를 다시 부른다. 회신이 유실되면 시간만으로 다음 주체를 허용하지 않는다.

## PC 검사

[검사기](check_owner.py)와 [모의 송수신 코드](owner_host.c)는 Codex가 관리한다. 지금은 보드 빌드·설치·구동이 필요 없다.

- 12월 30일 프로젝트 루트에서 `python3 03_Firmware/tests/common_drive/check_owner.py --sanitize`로 저장본을 직접 확인했다. C11 기본 설정과 짧은 enum, ASan·UBSan 검사에서 모두 통과했다. TRK183을 끈 구성에서도 헤더를 두 번 포함해 문법을 확인했다. `--guide`를 추가하면 이 문서의 코드로 비교할 수 있다.
- 통과하려면 두 출처의 선점 시도, 이전 연결과 세션의 요청, 잘못된 회신, 번호 소진을 거부해야 한다. 일시 정지 후 같은 세션으로 재개하고 종료 중에는 SET을 막아야 한다. 정지 확인과 새 시작 요청 후에만 다른 출처로 넘어간다.
- 이 검사는 준비 판정과 정지 표본 확인 결과를 모의한다. 기존 시험과의 상호 배제는 [3-2 PC 검사](check_drive_link.py)에서 다룬다. 실제 두 태스크의 경합, UART 지연과 모터 정지는 호출부 연결 후에 확인한다.
