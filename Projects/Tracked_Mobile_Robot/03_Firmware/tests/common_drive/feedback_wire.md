# 범용 주행 DV1 · FEEDBACK으로 요청 처리 결과와 이후 상태 알리기

[공통 헤더 폴더](../../shared)에 **`drive_feedback_wire.h` 한 개만 새로 만든다.** [새 헤더 전체](#새-헤더-전체)를 입력하고 저장한다. 이미 작성한 [`drive_feedback.h`](../../shared/drive_feedback.h)는 그대로 둔다.

## 취소 요청 하나에 회신이 두 번 오는 이유

[앞 단계의 END](end.md#속도-0과-종료의-차이)에서 ROS 2가 주행을 취소했다. STM32는 목표 2까지 접수했고 제어기에 마지막으로 적용한 목표는 1이다. 두 회신 사이에 모터가 멈추는 시간이 있다.

| 순서 | 방향 | 요청 번호 | 회신 번호 | 접수 / 적용 | 의미 |
|---|---|---:|---:|---|---|
| `END` | ESP32 → STM32 | 103 | 없음 | 없음 | 세션 1 취소 요청 |
| `A` | STM32 → ESP32 | 103 | 5 | 2 / 1 | 요청을 처리하고 양쪽 PWM을 0으로 기록했다. |
| `E` | STM32 → ESP32 | 103 | 6 | 2 / 1 | 이후 양쪽 정지를 확인했다. |

아래 두 줄이 [UART 설계 예시](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#네-가지-메시지)의 회신이다.

```text
FEEDBACK,DV1,R,0000000B,00000016,00000001,00000067,A,10E7,00000005,00000002,00000001,OUTPUT_OFF,CANCEL,B62D
FEEDBACK,DV1,R,0000000B,00000016,00000001,00000067,E,10E7,00000006,00000002,00000001,STOPPED,CANCEL,9121
```

- **어느 요청인가**　`request_tx`는 요청의 UART 전송 번호 103이다. 16진수로 `00000067`이다. `request_crc`는 수신한 END의 CRC `10E7`이다. 두 회신에 그대로 복사한다.
- **언제 보냈나**　`kind`의 `A`는 요청 처리 직후의 회신, `E`는 그 뒤의 상태 알림이다. 세션의 첫 `reply_seq`는 1이고, `A`와 `E`를 보낼 때마다 한 칸씩 증가한다. 다음 SET의 `ack_seq`에는 직전 요청의 `A` 번호를 사용한다. 중간에 `E`가 와도 이 기준은 그대로다. END 이후에는 같은 세션의 SET을 더 받지 않는다.
- **어디까지 반영했나**　`accepted_seq`와 `applied_seq`는 원본 목표 순번이다. 취소된 2번은 적용되지 않았으므로 정지한 뒤에도 `2 / 1`을 유지한다.
- **어느 줄에 대한 CRC인가**　마지막 `B62D`와 `9121`은 STM32가 각 회신 본문으로 새로 계산한 CRC다. 요청 CRC는 16비트라서 `0000`도 가능하다.

## 기존 코드와 변경 이유

[STM32 `link44_request()` 642~646행](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L642-L646)에서 기존 요청을 처리한 뒤 회신을 준비한다. 아래는 읽기용이다.

```c
    int n = link44_format(action, dry44.reply, sizeof dry44.reply, &dry44.id, index, now, true);
    if (n <= 0) goto reject;
    ++dry44.index;
    dry44.stamp = now;
    dry44.pending = (uint16_t)n;
```

[기존 ECHO 형식](../../shared/link44.h#L37-L51)은 해당 요청과 번호를 되돌려 준다. 범용 주행에서는 다음 PI 계산 전에 새 목표가 도착할 수 있다. [취소 대조 기록의 마지막 두 건](../../../assets/logs/sensor_design/2026-12-30_common_drive/targets.csv#L337-L338)에서는 128번을 적용하고 130번을 접수한 뒤 다음 계산 전에 취소됐다. 이 차이를 유지하기 위해 [기존 상태 구조체](../../shared/drive_feedback.h#L34-L40)를 새 회신에 넣는다.

## 새 헤더 전체

- **역할** `drive_feedback_frame_t`는 상태 보고에 요청 번호·요청 CRC·회신 번호·회신 구분을 더한다. `drive_feedback_reason_name()`과 `drive_feedback_state_name()`은 사유와 상태를 글자로 바꾼다. `drive_format_feedback()`은 검사한 값으로 한 줄을 만든다.
- **연결** 이후 STM32 송신부가 [세션 시작 정보](../../shared/drive_begin.h#L12-L18)와 [상태 보고](../../shared/drive_feedback.h#L34-L40)가 담긴 회신 정보를 넘긴다. 호출부는 반환된 바이트 수만큼 전송한다. 지금은 PC에서만 호출한다.
- **변경** [기존 END 사유 변환 함수](../../shared/drive_end.h#L13-L22)를 재사용하고 STM32가 직접 판정하는 사유를 추가한다. [기존 세션 검사 27~38행](../../shared/drive_session.h#L27-L38)에 더해 접수·적용 순번과 상태 조합을 확인한다. 기존 ECHO와 모터 제어 함수는 유지한다.
- **교체 범위** [`drive_feedback.h`와 같은 폴더](../../shared)에 새 파일 `drive_feedback_wire.h`를 만들고 **1~94행**에 아래 블록 전체를 입력한다. 기존 파일에서 교체하거나 지울 행은 없다.

```c
#ifndef TMR_DRIVE_FEEDBACK_WIRE_H
#define TMR_DRIVE_FEEDBACK_WIRE_H

#include <stdio.h>
#include "drive_end.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_feedback_t report;
    uint32_t request_tx;
    uint32_t reply_seq;
    uint16_t request_crc;
    char kind;
} drive_feedback_frame_t;

enum { DRIVE_FEEDBACK_MAX_BYTES = 116 };
_Static_assert(DRIVE_FEEDBACK_MAX_BYTES + 1 <= LINK44_SIZE, "DV1 FEEDBACK buffer");

static inline const char *drive_feedback_reason_name(drive_end_reason_t reason)
{
    switch (reason) {
    case DRIVE_END_NONE:           return "NONE";
    case DRIVE_END_TIME_LIMIT:     return "TIME_LIMIT";
    case DRIVE_END_TARGET_EXPIRED: return "TARGET_EXPIRED";
    case DRIVE_END_UART_TIMEOUT:   return "UART_TIMEOUT";
    case DRIVE_END_ESTOP:          return "ESTOP";
    case DRIVE_END_FAULT:          return "FAULT";
    default:                       return drive_end_request_name(reason);
    }
}

static inline const char *drive_feedback_state_name(const drive_feedback_t *r)
{
    if (!r || r->applied_seq > r->accepted_seq) return NULL;
    const bool ended = r->end_reason != DRIVE_END_NONE;
    const bool applied = r->applied_seq && r->applied_seq == r->accepted_seq;

    switch (r->state) {
    case DRIVE_REPLY_NONE:
        return !ended && !r->accepted_seq ? "NONE" : NULL;
    case DRIVE_REPLY_ACCEPTED:
        return !ended && r->accepted_seq > r->applied_seq ? "ACCEPTED" : NULL;
    case DRIVE_REPLY_APPLIED:
        return !ended && applied ? "APPLIED" : NULL;
    case DRIVE_REPLY_OUTPUT_OFF:
        return ended || applied ? "OUTPUT_OFF" : NULL;
    case DRIVE_REPLY_STOPPED:
        return ended || applied ? "STOPPED" : NULL;
    default:
        return NULL;
    }
}

/* The caller retains the original request and assigns the next reply number. */
static inline int drive_format_feedback(char *out, size_t size, const drive_begin_t *begin,
                                        const drive_feedback_frame_t *frame)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || !frame || !begin->base || begin->base > UINT32_MAX - (LINK44_SPAN - 1U) ||
        frame->request_tx < begin->base || frame->request_tx - begin->base >= LINK44_COUNT ||
        !frame->reply_seq || (frame->kind != 'A' && frame->kind != 'E'))
        return 0;

    const drive_feedback_t *r = &frame->report;
    const drive_session_id_t *id = &begin->session;
    if (!drive_session_matches(id, &r->session) ||
        (frame->request_tx == begin->base && r->accepted_seq) ||
        (r->state == DRIVE_REPLY_NONE && (frame->request_tx != begin->base || frame->kind != 'A')))
        return 0;

    const char *state = drive_feedback_state_name(r);
    const char *reason = drive_feedback_reason_name(r->end_reason);
    if (!state || !reason) return 0;

    int n = snprintf(out, size,
        "FEEDBACK,DV1,%c,%08lX,%08lX,%08lX,%08lX,%c,%04X,%08lX,%08lX,%08lX,%s,%s",
        id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R',
        (unsigned long)id->esp_boot, (unsigned long)id->stm_boot,
        (unsigned long)id->session_id, (unsigned long)frame->request_tx,
        frame->kind, (unsigned)frame->request_crc, (unsigned long)frame->reply_seq,
        (unsigned long)r->accepted_seq, (unsigned long)r->applied_seq, state, reason);

    if (n <= 0 || n > DRIVE_FEEDBACK_MAX_BYTES - 6 || size <= (size_t)n + 6U ||
        snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n)) != 6) {
        out[0] = '\0';
        return 0;
    }
    return n + 6;
}

#endif
#endif
```

## 상태를 읽는 기준

[PC 수신 모형](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_converter.py#L117-L181)에 맞춰 한 시점의 상태와 두 순번을 같이 본다. 모든 상태에서 적용 순번이 접수 순번을 넘으면 잘못된 보고다.

| 상태 | 순번과 사유의 조건 | 읽는 방법 |
|---|---|---|
| `NONE` | BEGIN의 `A`, 0 / 0, 사유 없음 | 아직 받은 목표가 없다. |
| `ACCEPTED` | 접수 > 적용, 사유 없음 | 더 최근 목표가 계산을 기다린다. |
| `APPLIED` | 접수 = 적용 > 0, 사유 없음 | 제어기가 최신 목표를 선택했다. 실제 목표 속도 도달 여부는 별도다. |
| `OUTPUT_OFF` | 일시 정지면 접수 = 적용 > 0, 종료면 직전 순번 유지 | 출력이 0이다. 관성으로 움직일 수 있다. |
| `STOPPED` | 일시 정지와 종료를 사유로 구분 | 정지 판정을 받았다. `NONE`이면 세션을 유지한다. |

`SET(0, 0)`은 새 목표 두 값을 즉시 적용하므로 접수와 적용 순번이 같아진다. 종료 사유가 있으면 첫 SET 이전의 0 / 0도 가능하다. 처음부터 목표가 오지 않아 만료된 경우에는 BEGIN의 번호와 CRC를 보관해 `E`로 보고할 수 있다.

## 검사와 실패 처리

1. **입력**　세션과 두 기동 번호가 맞아야 한다. `request_tx`에는 요청에서 읽은 전체 번호를 넣는다. 이미 `base`가 포함돼 있다. `base + 4095`는 [DISARM용](../../shared/link44.h#L17-L20)이다.
2. **출력**　성공 시에는 LF를 포함한 길이를 반환한다. 가장 긴 `OUTPUT_OFF,TARGET_EXPIRED`는 116바이트여서 끝의 `\0`까지 117바이트가 필요하다. 실패 시에는 0을 반환하고 공간이 있으면 첫 글자를 지운다. 이전 회신을 재전송하지 않는다.
3. **호출부**　이 함수는 상태를 판정하거나 변경하지 않는다. 실제 요청 확인, 회신 번호 발급·중복 검사, 만료 감시, 출력 차단, 엔코더 정지 판정은 이후 송수신부와 제어부에서 연결한다. 종료 회신을 만들지 못하거나 받지 못하면 정지 미확인으로 남긴다. ESP32는 요청과 회신을 대조한 뒤 [종료 보고 검사](../../shared/drive_feedback.h#L42-L50)와 [기존 정지 표본 확인](../../esp32_wifi_link/main/bench/link44.inc#L484-L518)을 거쳐야 한다.

## PC 검사

[검사기](check_feedback_wire.py)가 [C 검사 코드](feedback_wire_host.c)를 기본 C11과 `-fshort-enums`로 실행한다. `--guide`는 위 블록을 임시 폴더에 추출한다. 옵션이 없으면 실제 저장본을 검사한다.

- [저장된 PC 모형 결과](../../../assets/logs/sensor_design/2026-12-30_common_drive/README.md)에서 첫 계산이 0 ms인 경우를 사용한다. 브라우저와 ROS 2 각각 접수 337건·적용 272건에 취소 대조의 출력 차단·정지 알림 두 건을 더한다. 회신 시점과 번호, 정지 알림은 모의 값이다.
- 위 1,222건과 별도 예시 15건을 합쳐 설정별 1,237줄이 [Python 기준 형식](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.py#L18-L27)과 CRC까지 일치해야 한다. 세션·상태·순번 오류를 거부하고 가장 짧은 줄과 긴 줄에서 버퍼 크기 0~128을 검사한다.
- 저장한 END 함수가 만든 취소 요청에서 전송 번호 103과 CRC `10E7`을 읽어 두 회신을 만든다. CRC가 차례로 `B62D`, `9121`이고 [종료 보고 판정](../../shared/drive_feedback.h#L42-L50)이 `OUTPUT_OFF`와 `STOPPED,NONE`에서 거짓, `STOPPED,CANCEL`에서 참이어야 한다.
- PC 검사는 메시지 생성과 모의 상태 대조까지다. 보드 빌드·설치·실물 회전이나 정지 확인은 포함하지 않는다.
