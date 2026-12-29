# 범용 주행 DV1 · END로 현재 주행 세션 종료 요청하기

**[공통 헤더 폴더](../../shared)에 `drive_end.h` 한 개만 새로 만든다.** [새 헤더 전체](#새-헤더-전체)를 입력하고 저장한다. 이번에는 ESP32가 보낼 종료 요청 한 줄을 만든다. UART 송신과 STM32의 출력 제어는 이후 단계에서 연결한다.

## 속도 0과 종료의 차이

브라우저에서 잠깐 멈춘 뒤 같은 세션에서 다시 주행할 수 있게 하려면 `SET(0, 0)`을 보낸다. ROS 2가 목표를 취소해 **이전 목표가 뒤늦게 도착해도 다시 출발하면 안 되는 경우**에는 `END`를 보낸다. 수신부가 유효한 END를 처리하면 그 세션의 명령권을 회수하고 대기 목표와 적분값을 지운다.

[SET 예시](set.md#492-cps와-500-cps가-들어가는-자리)에서 목표 2까지 보낸 뒤 다음 목표를 보내기 전에 취소했다고 가정하자. [UART 설계 예시](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#네-가지-메시지)와 같은 줄이다.

| 전송 | UART 번호 | 원본 목표 순번 | 의미 |
|---|---:|---:|---|
| BEGIN | 100 | 없음 | ROS 2가 PI 설정으로 세션 1 시작 |
| SET | 101 | 1 | 좌 391, 우 418 CPS |
| SET | 102 | 2 | 좌 492, 우 500 CPS |
| END | 103 | 없음 | 같은 세션의 주행 취소 |

```text
END,DV1,R,0000000B,00000016,00000001,00000067,CANCEL,10E7
```

- `R`은 ROS 2다. ESP32 기동 11, STM32 기동 22, 세션 1을 그대로 쓴다.
- `00000067`은 `base + index = 100 + 3 = 103`을 16진수로 적은 값이다. UART 전송 번호만 한 칸 사용한다. 목표 순번은 2에 남는다.
- `CANCEL`은 취소 사유, `10E7`은 본문의 CRC다. 마지막 줄바꿈까지 58바이트다. 목표 2의 접수 여부와 실제 적용 여부는 STM32의 후속 회신에서 확인한다.

## 기존 코드와 변경 이유

[기존 `drive_end_request_t` 21~24행](../../shared/drive_feedback.h#L21-L24)은 종료할 세션과 사유를 이미 담고 있다. 아래는 읽기용이다.

```c
typedef struct {
    drive_session_id_t session;
    drive_end_reason_t reason;
} drive_end_request_t;
```

[종료 사유 목록 8~19행](../../shared/drive_feedback.h#L8-L19)에는 STM32가 자체 판단으로 보고할 사유도 들어 있다. ESP32가 종료를 요청할 때는 아래 네 가지를 명시적으로 고른다. enum의 정수값을 그대로 전송하면 숫자의 의미가 선언 순서에 의존한다. 문자열을 사용하면 로그에서 사유도 바로 읽을 수 있다.

| 요청에 쓸 값 | 전송 문자열 | 발생 예시 | LF 포함 |
|---|---|---|---:|
| `DRIVE_END_RELEASE` | `RELEASE` | 브라우저 주행 키 해제 | 59바이트 |
| `DRIVE_END_CANCEL` | `CANCEL` | 사용자 또는 ROS 2의 목표 취소 | 58바이트 |
| `DRIVE_END_COMPLETE` | `COMPLETE` | 상위 제어기가 목표 완료를 알림 | 60바이트 |
| `DRIVE_END_SOURCE_LOST` | `SOURCE_LOST` | ESP32가 상위 입력 끊김을 감지 | 63바이트 |

`NONE`은 종료 사유가 없다. `TIME_LIMIT`, `TARGET_EXPIRED`, `UART_TIMEOUT`, `ESTOP`, `FAULT`는 STM32의 판단을 회신할 때 쓴다. 일반 END에 이 값을 실으면 어느 쪽이 원인을 판단했는지 구분하기 어렵다.

## 새 헤더 전체

- **역할** `drive_end_request_name()`은 요청 가능한 사유를 문자열로 바꾼다. `drive_format_end()`는 현재 세션과 번호 범위를 대조하고 송신할 바이트 수를 반환한다.
- **연결** 이후 ESP32 송신부가 [시작 정보 12~18행](../../shared/drive_begin.h#L12-L18), 다음 UART 위치 `index`, [종료 요청 21~24행](../../shared/drive_feedback.h#L21-L24)을 넘긴다. 지금은 PC 검사기에서만 호출한다.
- **변경** [`drive_session_matches()` 27~38행](../../shared/drive_session.h#L27-L38)과 [전송 번호 예약 범위 17~20행](../../shared/link44.h#L17-L20)를 재사용한다. [`drive_format_set()` 21~53행](../../shared/drive_set.h#L21-L53)에서 요구하던 새 목표, 유효시간, 접수 회신 없이도 종료 요청을 만들 수 있다.
- **교체 범위** [`drive_set.h`와 같은 폴더](../../shared)에 새 파일 `drive_end.h`를 만들고 **1~53행**에 아래 블록 전체를 입력한다. 기존 파일은 모두 유지한다.

```c
#ifndef TMR_DRIVE_END_H
#define TMR_DRIVE_END_H

#include <stdio.h>
#include "drive_begin.h"
#include "drive_feedback.h"

#if TMR_TRACK183_ENABLED

enum { DRIVE_END_MAX_BYTES = 63 };
_Static_assert(DRIVE_END_MAX_BYTES + 1 <= LINK44_SIZE, "DV1 END buffer");

static inline const char *drive_end_request_name(drive_end_reason_t reason)
{
    switch (reason) {
    case DRIVE_END_RELEASE:     return "RELEASE";
    case DRIVE_END_CANCEL:      return "CANCEL";
    case DRIVE_END_COMPLETE:    return "COMPLETE";
    case DRIVE_END_SOURCE_LOST: return "SOURCE_LOST";
    default:                    return NULL;
    }
}

/* Format only. The caller owns the active session and the next UART index. */
static inline int drive_format_end(char *out, size_t size, const drive_begin_t *begin,
                                   uint32_t index, const drive_end_request_t *request)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || !request || !drive_session_matches(&begin->session, &request->session) ||
        !begin->base || begin->base > UINT32_MAX - (LINK44_SPAN - 1U) ||
        !index || index >= LINK44_COUNT)
        return 0;

    const char *name = drive_end_request_name(request->reason);
    if (!name) return 0;

    const drive_session_id_t *id = &begin->session;
    int n = snprintf(out, size, "END,DV1,%c,%08lX,%08lX,%08lX,%08lX,%s",
        id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R',
        (unsigned long)id->esp_boot, (unsigned long)id->stm_boot,
        (unsigned long)id->session_id, (unsigned long)(begin->base + index), name);

    if (n <= 0 || n > DRIVE_END_MAX_BYTES - 6 || size <= (size_t)n + 6U ||
        snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n)) != 6) {
        out[0] = '\0';
        return 0;
    }
    return n + 6;
}

#endif
#endif
```

## 읽을 때 확인할 부분

1. **세션**　주체와 두 보드의 기동 번호, 세션 번호가 모두 맞아야 한다. 호출부는 현재 제어권을 가진 세션의 시작 정보를 넘겨야 한다. 오래된 두 구조체끼리 일치하는 경우까지 이 함수가 판별할 수는 없다.
2. **번호**　첫 SET 전에 취소하면 `index = 1`이다. 0은 BEGIN, 4095는 독립 DISARM에 남겨 둔다. 송신부가 순서를 관리하고 번호를 소진하기 전에 종료할 자리를 남겨야 한다.
3. **길이**　`n`은 CRC를 붙이기 전 본문 길이다. 쉼표 1개, CRC 4자리, LF 1개로 6바이트가 늘어난다. 버퍼에는 끝의 `\0`까지 들어가야 해서 `size <= n + 6`이면 실패한다. 가장 긴 `SOURCE_LOST`에는 64바이트가 필요하다.
4. **실패**　0을 반환하면 그 줄은 보내지 않는다. 쓸 공간이 있으면 첫 문자를 지운다. 송신부 연결 시 일반 요청의 회신을 기다리느라 종료를 늦추지 않고 [기존 전송 취소](../../esp32_wifi_link/main/wifi_control_executor.h#L12-L13)와 [독립 DISARM 경로](../../esp32_wifi_link/main/bench/link44.inc#L607-L609)를 유지한다.
5. **종료 확인**　문자열 생성 성공은 정지 확인을 뜻하지 않는다. 이후 STM32가 출력 차단을 `OUTPUT_OFF`로, 실제 정지 판정을 `STOPPED`로 보고한다. [종료 보고 판정](../../shared/drive_feedback.h#L42-L50)은 종료 중인 세션과 사유도 대조한다.

## PC 검사

[검사기](check_end.py)가 [C 검사 코드](end_host.c)를 기본 C11과 `-fshort-enums`로 실행한다. `--guide`는 위 헤더를 임시 폴더에 추출한다. 옵션을 빼면 실제 저장본을 읽는다.

합격 기준은 두 주체별 네 사유, 첫 SET 전 취소, 마지막 일반 전송 번호까지 10줄이 [Python 기준값](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.py#L18-L28)과 CRC까지 일치하는 것이다. 세션 불일치, 내부 사유, 예약 번호, 범위를 벗어난 번호는 거부해야 한다. 버퍼 크기 0~128바이트에서 잘린 요청을 반환하거나 경계를 넘어서 쓰면 실패다. 보드 빌드·전송·실물 정지 검사는 이번 범위에 없다.
