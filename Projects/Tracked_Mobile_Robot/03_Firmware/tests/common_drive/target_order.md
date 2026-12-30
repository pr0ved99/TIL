# 범용 주행 2-2 · 어느 세션의 몇 번째 목표인가

**이번 입력은 [shared 폴더](../../shared)에 `drive_session.h` 한 개를 만드는 것까지다.** 아래 [새 헤더 전체](#새-헤더-전체)를 입력한다. 앞에서 작성한 두 헤더와 기존 브라우저·UART 코드는 유지한다.

## 목표 순번과 전송 순번

[ROOM-02 도착 기록](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/arrive/targets.csv#L2-L6)의 첫 다섯 행과 [당시 모의 UART 기록](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/arrive/native.csv#L4-L8)을 나란히 읽어 보자.

| 전달 시각(ms) | PC가 붙인 입력 번호 `sample` | 당시 모의 UART 이동 명령 `seq` |
|---:|---:|---:|
| 0 | 1 | 3 |
| 82 | 2 | 4 |
| 162 | 4 | 5 |
| 242 | 5 | 6 |
| 323 | 7 | 7 |

[기록기](../../../05_ROS2_Integration/bench/nav2_first_goal/run_live.py#L44-L55)가 입력마다 번호를 붙였다. [변환기](../../../assets/logs/sensor_design/2026-12-14_sensor_link_31/bridge.py#L122-L128)는 전송할 때까지 가장 최근 입력을 보관했다. 162 ms에는 3번 대신 더 최근에 들어온 4번을 보냈고, UART에는 바로 다음 전송 번호인 5번을 썼다. 이때의 `sample`을 이번 PC 검사에서 `target_seq`로 사용한다. 원본 입력의 시계와 보드의 시계는 서로 다르다.

## 기존 코드와 변경 이유

[ESP32 `pv_admit_locked()` 253~257행](../../esp32_wifi_link/main/bench/bench_owner.inc#L253-L257)의 기존 요청 검사다. 읽기용으로 남겨 둔다.

```c
static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    if (TMR_DRIVE_LINK_ENABLED && msg->op != PV_RELEASE &&
        (session->last_request_id == UINT32_MAX || msg->request != session->last_request_id + 1U))
        return false;
```

이 검사는 브라우저와 ESP32 사이의 요청 번호를 본다. 별도로 [`link44_format()`](../../shared/link44.h#L37-L51)은 ESP32와 STM32 사이에서 `base + index`를 붙이고 [`air48_match()`](../../shared/link44.h#L61-L68)가 예상한 전송 내용과 대조한다. 이 두 검사는 그대로 둔다.

새 `target_seq`는 같은 주행에서 만들어진 **좌우 절대 목표의 순서**다. 좌우 값을 항상 한 쌍으로 보내므로 앞 목표가 빠져도 새 목표를 해석할 수 있다. [PC 모형의 순번 검사](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_session.py#L52-L60)처럼 마지막으로 접수한 번호보다 큰지 본다. 목표만 바뀌는 `SET`에 이 규칙을 쓴다. 제어권을 여는 `BEGIN`, 종료·취소, 비상정지는 별도 경로로 처리한다.

## 새 헤더 전체

- **역할** `drive_session_matches()`는 제어 주체·두 보드의 기동 번호·주행 세션 번호를 대조한다. `drive_target_is_newer()`는 같은 세션에서 더 나중에 만들어진 목표인지 확인한다. 두 함수는 입력을 읽고 참·거짓만 돌려준다.
- **연결** 이후 `SET` 수신부가 현재 유효한 세션, 마지막으로 접수한 목표 순번, 이번 목표를 전달한다. [2-1의 목표 자료형](../../shared/drive_speed_target.h#L6-L10)을 재사용한다. [시작 설정](../../shared/drive_start_config.h#L22-L31)은 세션 시작 시 따로 저장한다.
- **변경** [기존 전송 순번](../../shared/link44.h#L37-L51)을 보존하고 목표에만 `>` 비교를 추가한다. 다른 세션의 큰 번호, 중복, 역순, 0은 거부한다. `true`는 세션과 순번 검사 통과만 의미한다.
- **교체 범위** [`drive_speed_target.h` 옆](../../shared)에 `drive_session.h`를 새로 만들고 1~49행에 아래 블록 전체를 입력한다. 기존 파일에서 지울 행은 없다.

```c
#ifndef TMR_DRIVE_SESSION_H
#define TMR_DRIVE_SESSION_H

#include <stdbool.h>
#include <stdint.h>
#include "drive_speed_target.h"

typedef enum {
    DRIVE_OWNER_NONE = 0,
    DRIVE_OWNER_BROWSER,
    DRIVE_OWNER_ROS2
} drive_owner_t;

typedef struct {
    drive_owner_t owner;
    uint32_t esp_boot;
    uint32_t stm_boot;
    uint32_t session_id;
} drive_session_id_t;

typedef struct {
    drive_session_id_t session;
    uint32_t target_seq;
    drive_speed_target_t target;
} drive_target_update_t;

static inline bool drive_session_matches(const drive_session_id_t *active,
                                         const drive_session_id_t *received)
{
    if (!active || !received) return false;
    if (active->owner != DRIVE_OWNER_BROWSER &&
        active->owner != DRIVE_OWNER_ROS2) return false;

    return active->owner == received->owner &&
           active->esp_boot != 0U && active->esp_boot == received->esp_boot &&
           active->stm_boot != 0U && active->stm_boot == received->stm_boot &&
           active->session_id != 0U && active->session_id == received->session_id;
}

/* Order only. The caller checks expiry and limits before committing a pair. */
static inline bool drive_target_is_newer(const drive_session_id_t *active,
                                         uint32_t last_target_seq,
                                         const drive_target_update_t *update)
{
    return update && drive_session_matches(active, &update->session) &&
           update->target_seq > last_target_seq;
}

#endif
```

## 변수와 비교 순서

| 변수 | 담는 값 |
|---|---|
| `owner` | 제어권을 가진 브라우저 또는 ROS 2. `NONE`은 제어권이 없는 상태 |
| `esp_boot`, `stm_boot` | [보드가 서로 확인한 기동 번호](../../esp32_wifi_link/main/bench/link44.inc#L270-L275). 어느 쪽이든 재기동하면 이전 목표를 거부한다. |
| `session_id` | 한 번의 주행에 부여할 번호. 같은 두 보드가 켜져 있는 동안 새 주행에는 새 번호를 쓴다. |
| `last_target_seq` | 이 세션에서 마지막으로 접수한 목표 순번. 새 세션을 열면 0에서 시작한다. |
| `target_seq`, `target` | 입력을 만들 때 붙인 양의 순번과 [좌우 CPS](../../shared/drive_speed_target.h#L6-L10). 같은 목표의 재전송은 원래 번호를 유지한다. |

`active`는 수신부가 제어권을 확인한 뒤 보관한 값이다. 통신 상대가 보낸 `owner`만으로 권한을 부여하지 않는다. 세션이 끝났으면 현재 세션 자리에 널 포인터나 `DRIVE_OWNER_NONE` 상태를 전달한다. `&&`는 왼쪽이 거짓이면 오른쪽을 계산하지 않으므로, `update`가 널일 때 그 멤버를 읽지 않는다.

같은 세션에서 1번 전진 뒤 3번 일시 정지 목표가 유효하게 접수되면 마지막 번호는 3이다. 늦게 도착한 2번 전진과 중복 3번은 모두 거부한다. 새 세션에서는 1번을 다시 쓸 수 있다. `UINT32_MAX` 다음에는 같은 세션에서 0으로 돌리지 않는다.

**수신부가 지킬 조건**　순번만 통과한 시점에는 목표와 유효시간을 갱신하지 않는다. 전송·권한·시각·범위 등 모든 검사가 통과해야 좌우 목표와 마지막 접수 순번을 함께 반영한다. 거부된 목표는 기한을 연장하지 않는다. 만료 시 세션을 닫고 출력을 끄는 동작은 이후 수신부에서 연결한다. 이 헤더의 메모리 배치를 그대로 전송하지 않는다.

## PC 확인

Codex가 [PC 검사기](check_target_order.py)와 [C 검사 코드](target_order_host.c)를 실행한다. 다른 주체·세션·기동 번호, 0·중복·역순·최댓값, 일시 정지 뒤 지연 입력을 검사한다. 별도로 기존 UART 검사에 예상 번호와 다른 프레임을 주면 거부해야 한다.

안내서의 코드로 [89회차](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md)와 [103회차](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/targets.csv)를 대조했다. 도착 172쌍·취소 84쌍·취소 대조 81쌍을 모두 읽었다. 전송 시점에 선택되지 않은 중간 입력은 각 104·50·49개였고 세 기록 모두 모의 UART 이동 명령의 순번은 연속이었다. 이 숫자는 전송 도중의 패킷 손실을 나타내지 않는다.

안내서의 C 블록은 `python3 -B 03_Firmware/tests/common_drive/check_target_order.py --guide`로 확인한다. 사용자가 입력한 파일은 같은 명령에서 `--guide`를 빼고 검사한다. 보드 빌드·설치·실물 주행은 이 단계에 포함하지 않는다. 다음에 함께 정할 항목은 지연된 목표의 유효시간이다.
