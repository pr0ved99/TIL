# DV1 수신 ⑧ · 회신을 읽고 마지막 A의 시각 보관하기

[새 헤더 전체](#새-헤더-전체)를 `03_Firmware/shared/drive_feedback_history.h`에 입력한다. [⑤ 회신 복원](feedback_rx.md#새-헤더-전체)과 [⑥ 요청 대조](feedback_match.md#새-헤더-전체)가 여기서 만난다. [한 줄씩 읽기 · ⑧ 수신 기록과 갱신 함수](feedback_walkthrough.md#회신-기록)

## 취소 요청 103으로 따라가기

ESP32가 취소 요청 103을 전송하고 그 요청의 CRC `10E7`을 기억한다. 직전 요청 102의 직접 회신은 4번이었다. 아래 시각은 ESP32에서 한 줄을 끝까지 받았다고 가정한 예시다.

| 시각 | 이번 입력 | 판정 | 대기 요청 | 마지막 회신 | 마지막 A 번호와 시각 |
|---|---|---|---|---|---|
| 900 ms | 요청 102의 `A` 4번 | `ACK` | 없음 | 4 | 4 · 900 ms |
| 취소 전송 | `END` 103 전송 | 송신부 기록 | 103 · `10E7` | 4 | 4 · 900 ms |
| 1,000 ms | `A` 5번 · `OUTPUT_OFF,CANCEL` | `ACK` | 없음 | 5 | 5 · 1,000 ms |
| 1,260 ms | `E` 6번 · `STOPPED,CANCEL` | `EVENT` | 없음 | 6 | 5 · 1,000 ms |
| 1,300 ms | 같은 `E` 6번 재수신 | `IGNORE` | 없음 | 6 | 5 · 1,000 ms |

마지막 회신과 마지막 직접 회신은 다를 수 있다. 주행 중이라면 [⑦ SET 시간 판정](set_timing.md)에서 STM32가 기준으로 삼는 번호에 맞춰 ESP32도 같은 `A`를 기억해야 한다. 이 예시는 취소이므로 다음 SET을 보내지 않는다.

## 기존 코드와 변경 이유

[⑥ PC 모형 80~86행](feedback_match_host.c#L80-L86)은 아래처럼 대조하고 기록한다. 읽기용이다.

```text
    const drive_feedback_match_t match = drive_match_feedback(
        &start.begin, pending.tx ? &pending : NULL, last.reply_seq ? &last : NULL, &f);
    if (match == DRIVE_MATCH_ACK) {
        pending.tx = 0;
        ack_seq = f.reply_seq;
    }
    if (match != DRIVE_MATCH_IGNORE) last = f;
```

이 모형은 `A`를 받은 시각을 기억하지 않는다. 이번에는 대기 요청·마지막 회신·마지막 직접 회신 번호와 시각을 한 구조체에 두고, 대조 결과에 따라 필요한 값만 갱신한다. `E`를 받으면 최신 상태는 바뀌어도 직접 회신 시각은 유지된다.

## 새 헤더 전체

- **역할** `drive_feedback_history_t`가 한 세션의 수신 기록을 보관한다. `drive_receive_feedback()`은 완성된 한 줄을 읽고 대조해 `ACK`·`EVENT`·`IGNORE` 중 하나를 돌려준다.
- **연결** [PC 검사 프로그램](feedback_history_host.c)이 시작 정보, 수신 기록 주소, 원문과 LF 포함 길이, 수신 완료 시각을 넘긴다. 앞으로 ESP32 송신부가 `pending`을 채우고 다음 SET을 만들 때 `ack_seq`와 `ack_received_ms`를 읽는다.
- **변경** [⑤ drive_decode_feedback() 39~77행](../../shared/drive_feedback_rx.h#L39-L77)의 결과를 [⑥ drive_match_feedback() 입력 예시](feedback_match.md#L58-L100)에 넘긴다. 성공한 `A`만 대기 요청을 지우고 시간 기준을 옮긴다. `E`는 `last`만 바꾼다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 `drive_feedback_history.h`를 새로 만들고 빈 파일 1~41행에 아래 전체를 입력한다. 기존 ⑤·⑥·⑦과 보드별 코드는 유지한다.

```c
#ifndef TMR_DRIVE_FEEDBACK_HISTORY_H
#define TMR_DRIVE_FEEDBACK_HISTORY_H

#include "drive_feedback_rx.h"
#include "drive_feedback_match.h"

#if TMR_TRACK183_ENABLED

/* Start with {0} for each new session. The sender fills pending. */
typedef struct {
    drive_request_ref_t pending;
    drive_feedback_frame_t last;
    uint32_t ack_seq;
    uint32_t ack_received_ms;
} drive_feedback_history_t;

/* received_ms is the local time when the complete line arrived. */
static inline drive_feedback_match_t drive_receive_feedback(
    const drive_begin_t *begin, drive_feedback_history_t *history,
    const char *wire, size_t len, uint32_t received_ms)
{
    drive_feedback_frame_t f;
    if (!begin || !history || !drive_decode_feedback(wire, len, &f))
        return DRIVE_MATCH_IGNORE;

    const drive_request_ref_t *pending = history->pending.tx ? &history->pending : NULL;
    const drive_feedback_frame_t *last = history->last.reply_seq ? &history->last : NULL;
    const drive_feedback_match_t result = drive_match_feedback(begin, pending, last, &f);
    if (result == DRIVE_MATCH_IGNORE) return result;

    history->last = f;
    if (result == DRIVE_MATCH_ACK) {
        history->pending = (drive_request_ref_t){0};
        history->ack_seq = f.reply_seq;
        history->ack_received_ms = received_ms;
    }
    return result;
}

#endif
#endif
```

## 호출할 때 지킬 점

- 새 세션마다 기록을 `{0}`으로 시작한다. 요청을 보낼 때마다 송신한 원문의 전송 번호와 CRC를 `pending`에 기록한다. 종료 요청이 대기 중인 SET을 대체할 수 있다. 이전 요청의 `A`가 뒤늦게 도착해도 새 요청을 지우면 안 된다.
- `pending.tx == 0`은 대기 요청 없음, `last.reply_seq == 0`은 아직 받은 회신 없음을 뜻한다. 실제로 0이 될 수 있는 CRC와 시각은 이 판단에 쓰지 않는다.
- `received_ms`는 ESP32의 로컬 시계로 마지막 LF까지 받은 시각이다. `A` 뒤에 `E`가 오면 `ack_received_ms`가 유지된다. 송신 시점의 경과 하한 계산, 시계 오차 보정과 순환 처리는 호출부에서 다룬다.
- 형식 오류와 대조 실패는 둘 다 `IGNORE`로 돌아온다. 원인을 따로 기록하려면 ⑤ 반환값과 ⑥ 결과를 구분해 관측한다. 무시된 회신은 기한을 늘리지 않는다.
- 이 함수는 수신 기록만 갱신한다. `ACK`는 요청에 대응하는 회신이라는 뜻이다. 목표 적용·세션 유지·실제 정지 여부는 `last.report`와 별도 조건으로 판정한다. 종료 또는 만료 이후에는 이전 기록으로 주행을 재개하지 않는다.

## PC 확인 기준

[PC 검사기](check_feedback_history.py)에서 `--guide`는 ⑥·⑧ 안내서 코드와 ⑤ 저장본을 함께 사용한다. 옵션이 없으면 모두 저장한 헤더를 읽는다. ⑦은 STM32 쪽 판정이므로 이 함수가 직접 호출하지 않는다.

- [⑥ 기록 재생과 별도 예시](check_feedback_match.py)의 요청·회신 결과를 대조한다. 다른 세션과 잘못된 번호·CRC, 중복·역순, 잘린 줄은 기록을 바꾸지 않아야 한다.
- 위 취소 예시와 이전 요청의 적용 알림이 새 요청과 엇갈린 경우를 따로 본다. `ACK`일 때만 번호·시각이 함께 바뀌어야 한다. 수신 시각 0도 유효해야 한다.
- 실제 UART의 수신 완료 시각과 통신 지연, 보드 출력은 확인하지 않는다.

**다음 입력**　[⑨ ESP32에서 다음 SET 만들기](next_set.md#새-헤더-전체)에서 `ack_seq`와 `ack_received_ms`를 사용한다.
