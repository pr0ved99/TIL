# 범용 주행 2-2 · 새 목표의 유효시간

**입력할 파일은 [shared 폴더](../../shared)의 `drive_target_time.h` 하나다.** [새 헤더 전체](#새-헤더-전체)만 입력한다. 기존 세 헤더와 두 보드의 송수신 코드는 그대로 둔다.

## 기존 코드와 변경 이유

[STM32 `air48_input_fault()` 140행](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L140)은 유효한 UART 요청이 끊겼는지 확인한다. 아래는 읽기용이다.

```c
    if (active && now - dry44.stamp >= LINK44_LEASE) return "lease";
```

[`LINK44_LEASE`는 300 ms](../../shared/link44.h#L17)다. [요청을 정상 처리하면](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L637-L646) STM32가 `dry44.stamp`에 자신의 시각을 저장한다. ESP32가 예전 속도만 계속 중계하면 UART 요청은 정상적으로 도착할 수 있다.

새 규칙은 **한 번 생성된 좌우 목표에 총 200 ms**를 준다. 예를 들어 목표가 생긴 뒤 50 ms 만에 PC가 전송하면 남은 시간은 150 ms다. ESP32가 전달에 20 ms, 자체 대기에 10 ms를 반영하면 120 ms를 보낸다. STM32가 전달에 5 ms를 반영하면 115 ms가 남는다. 각 숫자는 계산 예시다. 목표 만료와 통신 두절 중 먼저 발생한 조건을 처리한다.

## 새 헤더 전체

- **역할** `drive_remaining_ms()`는 남은 시간을 계산한다. `drive_check_set()`은 현재 세션을 닫을지, 들어온 목표를 무시할지, 새 목표가 시간·순번 검사를 통과했는지 알려 준다.
- **연결** 이후 ESP32와 STM32의 공통 주행 수신부가 [기존 세션·순번 함수](../../shared/drive_session.h#L27-L47)를 재사용한다. 유효한 `SET` 한 건에는 [좌우 목표와 순번](../../shared/drive_session.h#L21-L25), 보낸 시점의 남은 시간이 들어간다.
- **변경** 기존 UART 검사에 영향을 주지 않고 목표의 남은 시간을 별도로 계산한다. 수신부가 목표를 교체하기 전에 이전 기한부터 확인한다. 두 함수는 세션이나 PWM을 직접 변경하지 않는다.
- **교체 범위** [`drive_session.h` 옆](../../shared)에 `drive_target_time.h`를 새로 만들고 1~45행에 아래 전체를 입력한다. 기존 코드에서 지우거나 바꿀 행은 없다.

```c
#ifndef TMR_DRIVE_TARGET_TIME_H
#define TMR_DRIVE_TARGET_TIME_H

#include <stdint.h>
#include "drive_session.h"

enum { DRIVE_TARGET_VALID_MS = 200U };

typedef struct {
    drive_target_update_t update;
    uint16_t remaining_ms;
} drive_timed_target_t;

typedef enum {
    DRIVE_SET_EXPIRED,
    DRIVE_SET_IGNORE,
    DRIVE_SET_ACCEPT
} drive_set_action_t;

typedef struct {
    drive_set_action_t action;
    uint16_t remaining_ms;
} drive_set_check_t;

static inline uint16_t drive_remaining_ms(uint32_t budget_ms, uint64_t elapsed_ms)
{
    if (budget_ms > DRIVE_TARGET_VALID_MS || elapsed_ms >= budget_ms) return 0U;
    return (uint16_t)(budget_ms - elapsed_ms);
}

static inline drive_set_check_t drive_check_set(
    const drive_session_id_t *active, uint32_t last_target_seq,
    uint32_t active_left_ms, const drive_timed_target_t *next, uint64_t transit_ms)
{
    if (!active_left_ms || active_left_ms > DRIVE_TARGET_VALID_MS)
        return (drive_set_check_t){DRIVE_SET_EXPIRED, 0U};

    if (next && drive_target_is_newer(active, last_target_seq, &next->update)) {
        uint16_t left = drive_remaining_ms(next->remaining_ms, transit_ms);
        if (left) return (drive_set_check_t){DRIVE_SET_ACCEPT, left};
    }
    return (drive_set_check_t){DRIVE_SET_IGNORE, 0U};
}

#endif
```

## 수신부에서 읽는 순서

1. 현재 목표를 받았을 때 남아 있던 시간에서 **이 보드에서 지난 시간**을 `drive_remaining_ms()`로 뺀다. 그 결과가 `active_left_ms`다. 첫 목표를 기다릴 때는 공통 주행 세션이 열리며 좌우 0으로 시작한 시점부터 계산한다. 준비 절차의 시간과 구분한다.
2. `next`에는 새 목표를, `transit_ms`에는 보낸 시점부터 이번 검사까지 소요된 시간의 보수적인 상한을 넣는다. 수신이 없어도 주기적으로 기한을 확인한다. 새 목표가 없으면 `next`는 널 포인터다.
3. 아래 결과를 읽는다. 기존 비상정지·취소·종료와 통신 보호는 별도로 처리한다. 종료 요청을 `SET`의 순번이나 시간 검사로 막지 않는다.

| 결과 | 판정 | 이후 수신부의 처리 |
|---|---|---|
| `DRIVE_SET_EXPIRED` | 현재 남은 시간이 0이거나 200 ms를 초과해 잘못됨 | 양쪽 출력 0, 대기 목표와 적분 제거, 세션 종료. 새 제어권이 필요하다. |
| `DRIVE_SET_IGNORE` | 현재 기한이 남아 있고, 새 목표가 없거나 다른 세션·중복·역순·유효시간 오류 | 이전 목표·순번·기한을 그대로 유지한다. 반환값의 0을 현재 기한에 덮어쓰지 않는다. |
| `DRIVE_SET_ACCEPT` | 현재 기한 안에 같은 세션의 새 순번이 도착했고 새 목표의 시간도 남음 | 권한·전송·목표 범위 등 나머지 검사도 통과하면 좌우 목표·순번·남은 시간·로컬 기준 시각을 함께 저장한다. |

`elapsed_ms >= budget_ms`를 먼저 검사하므로 시간이 다 됐을 때 0을 반환하고, 기한이 지나도 뺄셈 결과가 큰 양수로 바뀌지 않는다. 전달되는 `remaining_ms`의 허용 범위는 1~200이다. 이후 통신 해석부에서 정수 폭을 줄이기 전에 범위를 검사한다. 구조체의 메모리를 그대로 전송하지 않는다.

속도가 매번 500 CPS여도 실제로 새로 받은 입력이면 새 순번으로 갱신한다. 마지막 값을 복사한 중계기나 통신 유지용 `KEEP`은 새 목표 순번을 만들 수 없다. 양쪽 0도 새로 받은 유효 목표라면 세션을 유지하는 일시 정지다. 만료 뒤에는 새 순번이 와도 다시 시작할 수 없다.

## 시계가 다른 두 구간

PC·ESP32·STM32의 부팅 시각은 서로 다르다. 각 장치의 단조 시계로 계산한 **경과 시간**만 사용한다. STM32의 32비트 밀리초 카운터는 한 주기 이내에서 `(uint32_t)(now - start)`로 차이를 먼저 구한다. 재기동하면 이전 세션을 폐기한다.

단순히 남은 시간만 복사하면 선로에서 보낸 시간이 빠진다. 수신 측이 먼저 번호를 발급하고 송신 측이 그 번호를 받은 뒤 남은 시간을 계산해 돌려주면, 발급부터 회신까지 수신 측에서 잰 시간은 전달 시간의 상한으로 쓸 수 있다. [ESP32의 발급 시각](../../esp32_wifi_link/main/bench/bench_owner.inc#L237-L270)과 [STM32의 응답 시각](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L642-L646)이 참고할 지점이다. 왕복 전체를 빼면 일찍 만료될 수 있으므로 실제 전송 형식과 시간 측정은 별도로 검토한다. 지연 상한을 알 수 없으면 후보를 채택하지 않는다. PC에서 추가 지연이 없도록 구성한 경우에만 0을 사용한다.

## PC 확인

Codex가 [검사기](check_target_time.py)와 [C 검사](target_time_host.c)를 실행한다. 안내서는 `python3 -B 03_Firmware/tests/common_drive/check_target_time.py --guide`로, 입력한 파일은 `--guide`를 빼고 검사한다.

- [이전 150 ms 대조](../../../05_ROS2_Integration/bench/nav2_first_goal/common_drive.md#2-2-목표-유효시간-검토)는 그대로 보존한다. 200 ms에서 [113번](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/targets.csv#L328-L329)의 기한은 5,600 + 200 = 5,800 ms다. 115번을 5,732 ms보다 67 ms 늦추면 5,799 ms에 수락하고 68 ms 늦추면 5,800 ms에 기존 세션이 만료돼야 한다.
- 기록 337쌍의 수락 결과·남은 시간을 PC 모형과 비교한다. 중복·역순·세션 변경·같은 속도의 새 입력·일시 정지·기한 경계·시간 초과·시계 순환과 기존 UART 300 ms 상수를 별도로 확인한다.
- 공통 판정 규칙까지 확인한다. 실제 전송 지연, PWM 차단, 정지 확인과 보드 설치는 아직 검증하지 않는다.
