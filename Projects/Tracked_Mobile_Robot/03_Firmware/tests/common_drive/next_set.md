# DV1 ⑨ · 마지막 직접 회신을 기준으로 다음 SET 만들기

[새 헤더 전체](#새-헤더-전체)를 `03_Firmware/shared/drive_next_set.h`에 입력한다. [⑧ 수신 기록](feedback_history.md#새-헤더-전체)을 읽어 ESP32가 보낼 한 줄을 만든다. 반대편 [⑦ STM32 시간 판정](../../shared/drive_set_timing.h#L30-L45)은 그 줄의 번호와 시간을 검사한다. [한 줄씩 읽기 · ⑨ ESP32의 다음 SET 생성](set_walkthrough.md#esp32-송신-준비)

## 회신이 3번까지 왔는데 왜 2번을 보낼까?

ESP32가 SET 101에 대한 직접 회신 `A` 2번을 받고, 이어서 목표가 실제 적용됐다는 알림 `E` 3번을 받았다. 다음에 보낼 [두 번째 목표](../../../assets/logs/sensor_design/2026-12-30_common_drive/targets.csv#L3)는 좌 492·우 500 CPS다.

| 다음 SET에 쓸 값 | 어디에서 가져오나 | 결과 |
|---|---|---|
| 전송 번호 | `last.request_tx`에 1을 더한다. `base`가 100이면 `index`는 2다. | 102 |
| 원본 목표 순번 | 새 목표의 `target_seq`를 그대로 쓴다. | 2 |
| 기준 회신 번호 | `history.ack_seq`를 쓴다. `last.reply_seq`는 알림 번호 3이다. | 2 |
| 목표의 남은 시간 | 원래 시간 200 ms에서 이미 지난 시간의 상한 33 ms를 뺀다. | 167 ms |
| 회신 뒤 경과 하한 | `A` 수신 시각 21 ms에서 계산 시각 82 ms까지의 차이다. 예시의 시계 오차는 0이다. | 61 ms |

```text
SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249
```

**33 ms와 61 ms는 서로 다른 시점에서 시작한다.** 목표 2가 생긴 시각은 예시로 49 ms이고, 직전 `A`를 받은 시각은 21 ms다. 둘 다 82 ms에서 계산한다. 33 ms는 목표 수명에서 한 번 뺀다. 61 ms는 상대 보드에 알려 준다. [⑦ 계산 예시](set_timing.md)에서 STM32가 경과 상한 82 ms를 썼다면 167 − (82 − 61) = 146 ms가 남는다. 두 보드의 절대 시각은 서로 비교하지 않는다.

## 기존 코드와 변경 이유

[기존 drive_format_set() 21~35행](../../shared/drive_set.h#L21-L35)은 다음 세 값이 이미 정해졌다고 가정한다. 아래는 [drive_set_t 10~15행](../../shared/drive_set.h#L10-L15)의 읽기용 발췌다.

```text
typedef struct {
    drive_timed_target_t command;
    uint32_t index;
    uint32_t ack_seq;
    uint16_t hold_ms;
} drive_set_t;
```

기존 [PC 모형 17~30행](check_set_timing.py#L17-L30)은 이 값을 모의 시계와 순번으로 만들었다. 이제 ⑧의 기록을 읽어서 채운다. 같은 자료로 만들어진 문자열이 기존 PC 모형과 바이트 단위로 같아야 한다. 숫자 형식과 CRC 계산은 기존 함수가 맡는다.

## 새 헤더 전체

- **역할** `drive_format_next_set()`이 살아 있는 한 세션의 다음 좌우 목표를 SET 한 줄로 만든다. 성공하면 LF를 포함한 길이 89를 반환한다. 실패하면 0을 반환하고 쓸 수 있는 출력 버퍼의 첫 글자를 지운다.
- **연결** [PC 검사 프로그램](next_set_host.c)이 출력 버퍼·크기, 시작 정보, [⑧ 수신 기록](feedback_history.md#L51-L57), 시간 정보가 붙은 목표, 추가 경과 상한, 계산 시각, 경과 측정 오차 상한을 넘긴다. 이후 ESP32 송신부가 완성된 한 줄을 사용한다.
- **변경** 직접 회신을 기다리는 동안과 종료 보고 후에는 SET을 만들지 않는다. 마지막 직접 회신에서 경과 하한을 계산하고 [drive_remaining_ms() 25~29행](../../shared/drive_target_time.h#L25-L29)으로 목표의 남은 시간을 구한다. [기존 송신 함수 21~53행](../../shared/drive_set.h#L21-L53)이 목표 순번·범위·형식과 CRC를 처리한다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 `drive_next_set.h`를 새로 만들고 빈 파일 1~41행에 아래 전체를 입력한다. `drive_set.h`, ⑥~⑧과 두 보드 실행 코드는 그대로 둔다.

```c
#ifndef TMR_DRIVE_NEXT_SET_H
#define TMR_DRIVE_NEXT_SET_H

#include "drive_feedback_history.h"

#if TMR_TRACK183_ENABLED

/* For a live session only. Capture now_ms and the target's wait bound together. */
static inline int drive_format_next_set(
    char *out, size_t size, const drive_begin_t *begin,
    const drive_feedback_history_t *history, const drive_timed_target_t *target,
    uint64_t wait_upper_ms, uint32_t now_ms, uint32_t clock_error_ms)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || !history || !target || history->pending.tx || !history->ack_seq)
        return 0;

    const drive_feedback_frame_t *last = &history->last;
    if (!drive_session_matches(&begin->session, &last->report.session) ||
        last->report.end_reason != DRIVE_END_NONE ||
        last->request_tx < begin->base ||
        last->request_tx - begin->base >= LINK44_COUNT - 1U)
        return 0;

    const uint32_t elapsed = now_ms - history->ack_received_ms;
    const uint32_t lower = elapsed > clock_error_ms ? elapsed - clock_error_ms : 0U;
    if (lower >= DRIVE_TARGET_VALID_MS) return 0;

    drive_set_t set = {
        .command = *target,
        .index = last->request_tx - begin->base + 1U,
        .ack_seq = history->ack_seq,
        .hold_ms = (uint16_t)lower
    };
    set.command.remaining_ms = drive_remaining_ms(target->remaining_ms, wait_upper_ms);
    return drive_format_set(out, size, begin, last->report.accepted_seq, &set);
}

#endif
#endif
```

## 호출할 때 지킬 점

1. `history`는 매 세션마다 초기화하고 ⑧에서 채택한 회신만 사용한다. 호출부가 제어권과 세션 기한을 먼저 확인한다. `pending.tx`가 남아 있으면 최신 목표만 보관한다. 종료·차단은 이 함수를 거치지 않고 우선 처리한다.
2. `target->remaining_ms`가 계산된 뒤 `now_ms`까지 지난 시간의 상한만 `wait_upper_ms`로 준다. 원본 생성 이후의 전달·대기를 빠뜨리거나 두 번 빼지 않는다. 예를 들어 이미 167 ms로 갱신한 순간 바로 전송하면 추가 경과는 0이다. 상한을 모르면 `UINT64_MAX`로 보내 생성을 거부한다.
3. `now_ms`와 `ack_received_ms`는 같은 ESP32의 단조 증가 32비트 ms 시각이다. 같은 기동에서 한 바퀴 미만의 시간차만 허용한다. `clock_error_ms`에는 분해능·시계 오차로 경과를 과대 측정할 수 있는 최대 ms를 준다. 모르면 `UINT32_MAX`로 두면 경과 하한은 0이다. 0 ms 오차 가정은 PC 예시에서만 쓴다.
4. `.command = *target`은 목표를 복사한다. `set.command.remaining_ms`를 바꿔도 원본과 `history`는 그대로다. 실제 송신이 확정될 때 송신부가 전송 번호와 CRC를 `pending`에 함께 기록해야 한다. 송신이 지연되면 최신 값으로 다시 계산한다. 실패한 버퍼나 만료된 세션을 재사용하지 않는다.
5. `STOPPED,NONE`인 일시 정지 뒤에는 세션이 여전히 유효하면 새 목표를 만들 수 있다. `OUTPUT_OFF,CANCEL`과 `STOPPED,CANCEL`은 종료 보고이므로 전송을 막는다. 이 함수는 PWM과 제어권을 변경하지 않는다.

## PC 확인 기준

[검사기](check_next_set.py)가 [⑦의 PC 모형](check_set_timing.py)을 기준으로 SET 원문과 STM32의 잔여 시간을 비교한다. `--guide`는 ⑧·⑨를 안내서에서 읽고, 옵션이 없으면 모두 저장본을 읽는다.

- 브라우저와 ROS 2 각각 목표 337쌍을 지연 조건 두 가지로 재생한다. 직접 회신 뒤에 적용 알림이 와도 다음 SET의 기준은 그대로여야 한다.
- 회신 대기·종료·세션 불일치·만료·순번 소진 시 생성을 거부해야 한다. 시간 오차를 모를 때, 시계가 0으로 돌아갈 때, 목표 순번을 건너뛸 때도 확인한다.
- 모의 회신을 사용한다. 실제 UART 전송·시계 오차 상한·모터 출력은 이번 검사 범위에 없다.

**저장본 확인**　[drive_next_set.h](../../shared/drive_next_set.h#L1-L41) 41줄이 위 코드와 일치했다. [①~⑨ PC 통합 검사](stage2_check.md)를 통과했다.
