# 범용 주행 2-2 · 시작할 때 정하는 제어 설정

**이번 입력은 [shared 폴더](../../shared)에 `drive_start_config.h` 한 파일을 만드는 것까지다.** [2-1의 좌우 목표](../../shared/drive_speed_target.h#L6-L10)와 기존 TRK183 파일은 그대로 둔다.

## 한 번만 정하는 값과 계속 바꾸는 값

[카펫 우회전 기록](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_fixed15_right/README.md#설정과-속도)의 시작 설정과 첫 목표를 나눠 보면 다음과 같다. 아래는 명령의 의미를 보여 주는 예시다. 전송할 문자열 형식은 아직 정하지 않았다.

| 시점 | 명령 | 처리할 값 |
|---|---|---|
| 새 세션을 열 때 | `BEGIN` | PI, 양쪽 기동 15%·250 ms, 상한 18%, 고정 FF 15%, Kp 0.100, Ki 0.200, 기존 적분 한계, 시간 제한 2초 |
| 첫 속도 요청 | `SET` | 왼쪽 +500, 오른쪽 −500 CPS |
| 다음 속도 요청 예시 | `SET` | 왼쪽 +500, 오른쪽 −490 CPS |
| 일시 정지 요청 예시 | `SET` | 양쪽 0 CPS, 현재 세션의 설정 유지 |
| 제어를 끝낼 때 | `END` | 해당 세션을 닫아 이후 도착한 옛 목표를 거부 |

`BEGIN` 직후에는 목표가 0이다. 유효한 첫 주행 목표가 와야 기동할 수 있다. 모드나 게인을 바꿀 때는 현재 세션을 종료하고 정지를 확인한 뒤 새로 시작한다. 목표를 보낼 때마다 기동 시간과 시험 제한 시간이 처음부터 다시 흐르면 안 된다.

## 기존 코드와 변경 이유

현재 [브라우저 시작](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L346-L354)과 [유지 요청](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L447-L451)은 모두 `encode(plan)`으로 전체 시험 설정을 보낸다. [기존 `track183_plan_t` 14~20행](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L14-L20)은 아래처럼 설정과 목표를 한곳에 담는다. 읽기용으로 남겨 둔다.

```c
typedef struct {
    char text[TRK_LEN + 1];
    char mode;
    int sign[2];
    unsigned launch[2], boost_ms, cap[2], kp, ki, seconds, goal[2];
    unsigned ff_pm[2], axis_kp[2], axis_ki[2], i_minus_pm, i_plus_pm;
} track183_plan_t;
```

[`trk_change_ok()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L150-L161)는 앞 28바이트가 같은지 검사한다. 여기에는 모드와 방향도 포함된다. 새 설계에서는 모드와 PI 설정을 시작할 때 저장하고, 방향은 각 목표의 부호로 표현한다. 전진에서 회전으로 경로가 바뀌어도 PI 모드는 유지된다. 부호가 바뀌는 축의 출력 0과 정지 확인은 STM32가 별도로 처리할 부분이다.

## 새 헤더 전체

- **역할** `drive_mode_t`는 제어 방식을 나타낸다. `drive_pi_axis_t`는 한쪽 궤도의 설정이고, `drive_start_config_t`는 좌우 설정과 양쪽이 공유하는 값을 묶는다.
- **연결** 이후 `BEGIN` 수신부가 검증한 설정을 세션에 저장한다. `SET` 수신부는 세션과 순번·유효시간을 확인하고 [`drive_speed_target_t`](../../shared/drive_speed_target.h#L6-L10)를 갱신한다. STM32 제어 루프는 두 값을 함께 읽는다. 이번 입력은 자료형 선언까지다.
- **변경** [기존 14~20행](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L14-L20)에서 시작 설정만 나눴다. 방향·목표·통신용 원문과 실행 중 누적되는 적분값은 제외했다. [기존 모드 문자](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L66-L68)를 유지한다. 첫 공통 경로에서 허용할 모드는 PI 하나다. 수동 PWM과 P는 기존 TRK183에서 계속 사용한다.
- **교체 범위** [`drive_speed_target.h` 옆](../../shared)에 새 파일 `drive_start_config.h`를 만든다. 1~33행에 아래 블록 전체를 입력한다. 기존 파일에서 교체하거나 지울 행은 없다.

```c
#ifndef TMR_DRIVE_START_CONFIG_H
#define TMR_DRIVE_START_CONFIG_H

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    DRIVE_MODE_PWM = 'U',
    DRIVE_MODE_P   = 'P',
    DRIVE_MODE_PI  = 'I'
} drive_mode_t;

typedef struct {
    uint16_t launch_pm;
    uint16_t cap_pm;
    uint16_t kp_milli;
    uint16_t ki_milli;
    bool ff_auto;
    uint16_t ff_pm;
} drive_pi_axis_t;

typedef struct {
    drive_mode_t mode;
    drive_pi_axis_t left;
    drive_pi_axis_t right;
    uint16_t boost_ms;
    uint16_t time_limit_s;
    bool auto_i_limits;
    uint16_t i_minus_pm;
    uint16_t i_plus_pm;
} drive_start_config_t;

#endif
```

## 값을 읽는 법

| 필드 | 의미 | 카펫 예시의 저장값 |
|---|---|---|
| `mode` | [제어 선택](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L67)의 문자에 이름을 붙인 값 | `DRIVE_MODE_PI` → `'I'` |
| `left`, `right` | 서로 독립적인 좌우 설정 | 이번 예시에서는 양쪽 값이 같음 |
| `launch_pm`, `cap_pm` | 기동 듀티와 유지 상한. 1‰는 0.1% | 150, 180 |
| `kp_milli`, `ki_milli` | 화면의 이득에 1,000을 곱한 정수 | 100, 200 |
| `ff_auto`, `ff_pm` | 자동 여부와 직접 지정한 FF | `false`, 150 |
| `boost_ms`, `time_limit_s` | 기동 시간은 ms, 시험 시간 제한은 초 | 250, 2 |
| `auto_i_limits`, `i_minus_pm`, `i_plus_pm` | 기존 적분 한계 사용 여부와 음·양 방향의 보정 폭. 두 폭은 모두 양의 크기 또는 0으로 저장 | `true`, 0, 0 |

자동을 선택하면 해당 수동 설정 필드는 0으로 두고 계산에서 제외한다. `ff_auto = false`이고 `ff_pm = 0`이면 직접 지정한 0%다. [기존 STM32 계산](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L57-L82)처럼 자동 FF를 선택하면 목표에 따라 기본 출력이 달라진다. 고정되는 것은 FF를 선택한 방식이다. 적분값과 최종 PWM도 주행 중 계속 변한다.

## 저장 후 확인

Codex가 헤더를 단독으로 두 번 포함한 C11 컴파일, 2-1 자료형과의 공존, 카펫 기록의 단위 변환, 좌우 독립 설정과 자동·직접 지정 0의 구분을 검사한다. 기존 브라우저와 MCU 코드는 이번에 연결하지 않는다. 보드 빌드·설치는 보류한다.

이 선언만으로 설정 변경이 차단되지는 않는다. 이후 수신부가 세션 중 설정 덮어쓰기를 거부하고, 종료·만료 뒤에는 새 시작과 새 목표가 있어야 출발하도록 처리한다. 제어 주체·환경·기동 번호·명령 순번·유효시간은 메시지를 설계할 때 다룬다. 구조체 메모리를 그대로 전송하지 않는다.
