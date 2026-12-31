# 범용 주행 2-3 · 종료 사유와 응답 상태

[공통 헤더 폴더](../../shared)에 `drive_feedback.h` 한 개를 만든다. **입력할 부분은 [새 헤더 전체](#새-헤더-전체) 한 블록이다.** 기존 파일은 그대로 둔다.

## 명령 하나를 따라가기

브라우저로 주행 중 7번 목표를 적용했고 8번 목표를 접수한 직후 사용자가 G를 놓았다고 하자. 8번은 아직 제어기에 반영되지 않았다.

| 발생한 일 | 응답 상태 | 마지막 접수 | 마지막 적용 | 종료 사유 |
|---|---|---:|---:|---|
| 7번 목표를 제어기에 반영 | `APPLIED` | 7 | 7 | `NONE` |
| 8번 목표를 접수 | `ACCEPTED` | 8 | 7 | `NONE` |
| G 해제 후 8번을 폐기하고 양쪽 PWM을 0으로 설정 | `OUTPUT_OFF` | 8 | 7 | `RELEASE` |
| 해당 종료 이후 엔코더 정지 확인 | `STOPPED` | 8 | 7 | `RELEASE` |

마지막 응답에 **8과 7이 같이 남아야** 취소된 목표를 구별할 수 있다. 적용한 목표가 없으면 `applied_seq`는 0이다. `END`에는 세션과 종료 사유만 넣고 새 목표 순번을 소비하지 않는다.

## 기존 코드와 변경 이유

[STM32 `air48_trip()` 35~39행](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L35-L39)의 시작 부분이다. 아래는 읽기용이다.

```c
void air48_trip(const char *reason)
{
    if (!dry44.active) return;
    motor_output_stop_all();
    air48.end_ms = HAL_GetTick();
```

기존 [`trk_keep()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L20-L36)는 설정을 접수한다. [출력 쓰기 성공 후](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L393-L403)에 적용값을 기록한다. 종료할 때는 [STM32가 사유를 남기고](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L48-L53), [ESP32가 정지 회신 뒤 100 ms 간격의 두 표본](../../esp32_wifi_link/main/bench/link44.inc#L484-L518)으로 양쪽 속도와 누계까지 대조한다. 새 공통 응답은 이 시점들을 구분한다. 기존 판정 코드는 유지한다.

## 새 헤더 전체

- **역할** `drive_end_request_t`는 어느 세션을 왜 끝내는지 담는다. `drive_feedback_t`는 접수·적용 순번과 현재 상태, 종료 사유를 담는다. `drive_end_stop_reported()`는 종료를 기다리던 세션의 정지 보고인지 판정한다.
- **연결** [기존 세션 자료형과 대조 함수](../../shared/drive_session.h#L14-L38)를 사용한다. 이후 수신부가 통신 순서와 응답의 유효성을 확인하고, 종료 중인 세션의 식별자와 응답을 함수에 전달한다. 결과는 종료 처리에 쓴다.
- **변경** [기존 종료 사유 기록](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L140-L149)에 더해 어떤 목표까지 실제로 적용했는지 표현한다. 일시 정지나 이전 세션의 응답으로 현재 종료를 확정할 수 없도록 구분한다.
- **교체 범위** [`drive_session.h` 옆](../../shared)에 새 파일 `drive_feedback.h`를 만들고 1~52행에 아래 전체를 입력한다. 기존 헤더에서 삭제할 행은 없다.

```c
#ifndef TMR_DRIVE_FEEDBACK_H
#define TMR_DRIVE_FEEDBACK_H

#include <stdbool.h>
#include <stdint.h>
#include "drive_session.h"

typedef enum {
    DRIVE_END_NONE = 0,
    DRIVE_END_RELEASE,
    DRIVE_END_CANCEL,
    DRIVE_END_COMPLETE,
    DRIVE_END_TIME_LIMIT,
    DRIVE_END_TARGET_EXPIRED,
    DRIVE_END_SOURCE_LOST,
    DRIVE_END_UART_TIMEOUT,
    DRIVE_END_ESTOP,
    DRIVE_END_FAULT
} drive_end_reason_t;

typedef struct {
    drive_session_id_t session;
    drive_end_reason_t reason;
} drive_end_request_t;

typedef enum {
    DRIVE_REPLY_NONE = 0,
    DRIVE_REPLY_ACCEPTED,
    DRIVE_REPLY_APPLIED,
    DRIVE_REPLY_OUTPUT_OFF,
    DRIVE_REPLY_STOPPED
} drive_reply_state_t;

typedef struct {
    drive_session_id_t session;
    uint32_t accepted_seq;
    uint32_t applied_seq;
    drive_reply_state_t state;
    drive_end_reason_t end_reason;
} drive_feedback_t;

static inline bool drive_end_stop_reported(const drive_session_id_t *closing,
                                           const drive_feedback_t *reply)
{
    return reply && drive_session_matches(closing, &reply->session) &&
           reply->state == DRIVE_REPLY_STOPPED &&
           reply->end_reason >= DRIVE_END_RELEASE &&
           reply->end_reason <= DRIVE_END_FAULT &&
           reply->applied_seq <= reply->accepted_seq;
}

#endif
```

## 종료 사유를 읽는 법

| 사유 | 의미 |
|---|---|
| `NONE` | 세션을 유지한다. `SET(0, 0)`으로 멈춘 경우도 포함한다. |
| `RELEASE` · `CANCEL` · `COMPLETE` | 조작 해제 또는 사용자 종료 · 목표 취소 · 목표 완료 |
| `TIME_LIMIT` · `TARGET_EXPIRED` | 시험 시간 제한 도달 · 새 목표가 없어 200 ms 기한 만료 |
| `SOURCE_LOST` · `UART_TIMEOUT` | 외부 명령 출처와 연결 유실 · 보드 간 유효 요청이 300 ms 동안 없음 |
| `ESTOP` · `FAULT` | 비상정지 · 그 밖의 보호 동작. 기존 상세 진단 사유도 보존한다. |

## 판정과 제어권

- **일시 정지**　유효한 `SET(0, 0)`은 새 목표로 접수하고 적용한다. 정지가 확인돼도 `end_reason == DRIVE_END_NONE`이므로 함수는 거짓이다. 기한 안에 같은 세션으로 새 목표를 받을 수 있다.
- **종료**　현재 세션의 유효한 `END`나 내부 종료 조건이 발생하면 즉시 명령권을 회수하고 대기 목표와 적분을 지운다. 종료 응답 대조용으로 세션 식별자를 따로 보관한다. 종료 전 일시 정지 표본은 재사용하지 않는다. 세션 종료 뒤에는 그 세션의 `SET`을 더 받지 않는다.
- **응답 확인**　`STOPPED`와 유효한 종료 사유가 함께 오고 세션이 일치해야 한다. 적용 순번이 접수 순번보다 크면 잘못된 응답이다. 회신이 없으면 정지 미확인으로 남긴다. `state`는 최신 상태이고 두 순번은 이력이다. 모든 중간 상태를 수신해야 하는 구조는 아니다.
- **다음 주행**　함수가 참이어도 새 제어권을 자동 부여하지 않는다. 정지 확인에 더해 비상정지·고장·준비 조건을 확인하고 새 `BEGIN`을 받아야 한다. 독립적인 S0와 기존 `DISARM`은 이 함수로 차단하지 않는다.

실제 연결 때 일반 `END`의 출처와 사유를 검증한다. 외부 요청으로 내부 보호 사유를 덮어쓰지 않는다. 구조체와 열거형의 메모리 배치를 그대로 전송하지 않는다.

## PC 확인 범위

[PC 검사 코드](feedback_host.c)는 위 표의 접수 8·적용 7, 일시 정지, 다른 세션, 잘못된 순번과 사유, 응답 누락, 비상정지 후 정지 보고를 구분한다. 이번 범위는 자료형과 보고 판정까지다. 실제 권한 회수, 출력 쓰기, 엔코더 표본 판정과 통신 연결은 이후 단계에서 구현한다.
