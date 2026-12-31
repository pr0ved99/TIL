# 범용 주행 2-1 · 좌우 목표 속도를 한 쌍으로 표현하기

**입력할 곳은 한 곳이다.** [03_Firmware/shared](../../shared)에 `drive_speed_target.h`를 만들고 아래 [새 헤더 전체](#새-헤더-전체)를 입력한다. 두 보드가 이 파일 하나를 공유한다. 기존 파일, 빌드 설정과 설치판은 그대로 둔다.

## 기존 코드에서 값 하나 따라가기

[기존 `track183_plan_t` 14~20행](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L14-L20)은 시험 한 번에 필요한 설정 전체를 담는다. 아래는 읽기용이다.

```c
typedef struct {
    char text[TRK_LEN + 1];
    char mode;
    int sign[2];
    unsigned launch[2], boost_ms, cap[2], kp, ki, seconds, goal[2];
    unsigned ff_pm[2], axis_kp[2], axis_ki[2], i_minus_pm, i_plus_pm;
} track183_plan_t;
```

예를 들어 PI에서 왼쪽 전진 500 CPS, 오른쪽 후진 490 CPS를 선택하면 다음 순서로 전달된다.

1. [브라우저 `encode()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L153-L161)가 전진·후진을 `FR`로, 두 속도의 크기를 10으로 나눠 `050049`로 쓴다.
2. [ESP32 수신부](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L95-L96)와 [STM32 `trk_keep()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L20-L35)가 사용하는 [`trk_decode()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L101-L120)는 `sign = {1, -1}`, `goal = {500, 490}`으로 복원한다. 배열의 0번이 왼쪽, 1번이 오른쪽이다.
3. [STM32 속도 보정](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L110-L116)은 오른쪽 실측값이 −460 CPS일 때 방향 −1을 곱해 460을 얻는다. [`trk_regulate()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L57-L67)는 목표 크기 490에서 460을 뺀 30 CPS를 오차로 사용한다. 보정 후 출력에 다시 부호를 붙인다.

## 변경 이유

기존 `goal`은 모드에 따라 듀티 또는 속도를 담는다. 새 공통 경로에서는 브라우저와 ROS 2 양쪽에서 **각 궤도의 방향과 목표 속도를 하나의 정수로** 받는다. 예를 들어 오른쪽 후진 490 CPS는 `right_cps = -490`이다. 이 값은 매번 적용하고 싶은 절대 목표다. 같은 값을 두 번 보내도 목표의 크기는 490이다.

방향을 부호로 표현하는 결정과 속도를 1 CPS 단위로 표현하는 결정은 독립적이다. [Nav2 도착 기록 27번째 명령](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/targets.csv#L28)은 좌 500·우 497 CPS다. [현재 입력창](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L116)은 10 CPS 간격이라 497을 거부한다. 임의로 반올림하면 500·500이 되어 좌우 차이가 사라진다. 새 자료형은 이 3 CPS 차이를 그대로 담는다.

## 새 헤더 전체

- **역할** `drive_speed_target_t`는 차체 전진 기준의 좌우 목표 속도 한 쌍이다. CPS는 엔코더의 초당 카운트 수다. 양수는 전진, 음수는 후진, 0은 해당 궤도 정지 요청이다.
- **연결** 이후 ESP32와 STM32의 공통 메시지 처리 함수가 이 타입을 사용한다. 이번에는 타입만 선언한다. 호출 함수, 실제 목표를 저장할 변수, 모터 출력은 아직 추가하지 않는다.
- **변경** 두 개의 `int16_t` 필드에 좌우를 이름으로 구분해 담는다. 기존 [`track183_plan_t` 14~20행](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L14-L20)은 수동 PWM과 시험 설정에 계속 쓰이므로 유지한다.
- **교체 범위** [shared 폴더](../../shared)의 `track183.h` 옆에 새 파일 `drive_speed_target.h`를 만든다. 빈 파일의 1행부터 아래 12행 전체를 입력한다. 기존 파일에서 지울 행은 없다.

```c
#ifndef TMR_DRIVE_SPEED_TARGET_H
#define TMR_DRIVE_SPEED_TARGET_H

#include <stdint.h>

/* Absolute targets in counts/s. Positive is forward, negative is reverse. */
typedef struct {
    int16_t left_cps;
    int16_t right_cps;
} drive_speed_target_t;

#endif
```

첫 두 줄과 마지막 줄은 같은 번역 단위에서 여러 경로로 이 헤더를 포함해도 선언이 한 번만 보이게 한다. `<stdint.h>`가 제공하는 `int16_t`의 범위는 −32,768~32,767이다. `typedef`로 타입 이름을 붙여 두면 나중에 `drive_speed_target_t target;`처럼 변수를 선언할 수 있다.

| 왼쪽 CPS | 오른쪽 CPS | 목표의 의미 |
|---:|---:|---|
| +500 | +497 | 양쪽 전진, 오른쪽 목표가 3 CPS 낮음 |
| +500 | −490 | 왼쪽 전진, 오른쪽 후진 |
| 0 | −490 | 왼쪽 정지 요청, 오른쪽 후진 |
| 0 | 0 | 양쪽 정지 요청, 유효한 세션 유지 |

## 저장 후 확인

저장하면 Codex가 실제 파일을 다시 읽고 PC에서 C11로 검사한다. 헤더를 두 번 포함해도 컴파일되고, 양쪽 필드가 각각 `int16_t`이며, 부호·0·±8,000과 [기준 기록 337쌍](../../../05_ROS2_Integration/bench/nav2_first_goal/common_drive.md#목표값과-화면-버튼-간격)이 그대로 보존되면 자료형 검사를 통과한다. 이 단계에서 보드 빌드·설치는 필요 없다.

**적용 범위**　자료형 자체는 범위를 검사하지 않는다. 수신부에서는 넓은 정수로 먼저 읽고 좌우 모두 허용 범위인지 확인한 뒤 변환해야 한다. 1 CPS는 표현 단위이며 저속에서 실제로 유지할 수 있는 속도는 별도 검증 대상이다. 기존 입력창과 UART 형식도 아직 그대로다.

정지 요청과 실측 정지 확인은 구분한다. 취소·만료는 제어권을 닫고, 방향 전환은 출력 0과 실제 정지 확인을 거치도록 이후 제어 단계에서 처리한다. 다음 [2-2](../../../05_ROS2_Integration/bench/nav2_first_goal/common_drive.md#2단계-수정안과-함께-읽는-순서)에서 시작할 때 정할 설정과 매번 갱신할 목표를 구분하고 전송 형식을 정한다.
