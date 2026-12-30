# DV1 수신 ⑥ · 보낸 요청과 FEEDBACK 대조하기

[새 헤더 전체](#새-헤더-전체)를 `03_Firmware/shared/drive_feedback_match.h`에 입력한다. [⑤ 복원](feedback_rx.md#새-헤더-전체)을 거친 회신이 **이번에 보낸 요청의 답인지, 앞서 접수된 요청의 상태가 바뀐 것인지** 구분한다. 입력할 파일은 하나다. [한 줄씩 읽기 · ⑥ 요청 구조체와 대조 함수](feedback_walkthrough.md#요청-대조)

## 같은 취소 요청에 회신이 두 번 오면

[④ 취소 예시](end_rx.md#종료-요청-이후)에서 ESP32가 보낸 `END`의 전송 번호는 103이고 요청 CRC는 `10E7`이다. 16진수 전송 번호 `00000067`을 10진수로 쓰면 103이다. 두 회신 모두 목표 2까지 접수하고 1까지 적용했다고 보고한다.

| 들어온 회신 | 대조할 기록 | 반환값 | 처리 후 마지막 회신 | 마지막 A |
|---|---|---|---:|---:|
| `A` 5번, `OUTPUT_OFF,CANCEL` | 대기 중인 요청 103 · `10E7` | `DRIVE_MATCH_ACK` | 5 | 5 |
| `E` 6번, `STOPPED,CANCEL` | 5번에 기록한 요청 103 · `10E7` | `DRIVE_MATCH_EVENT` | 6 | 5 |
| 같은 `E` 6번 재수신 | 마지막 회신이 이미 6번 | `DRIVE_MATCH_IGNORE` | 6 | 5 |

`A`는 요청에 대한 직접 회신이다. `E`는 그 뒤 상태가 바뀌었을 때 도착한다. `E`를 읽었다고 `A`의 수신 시각을 바꾸면 [다음 SET의 전달 시간 계산](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#전달-시간을-반영하는-방법)에 잘못된 기준점이 들어간다. 위 예시는 취소라서 다음 SET을 보내지 않는다.

## 기존 코드와 변경 이유

[⑤의 마지막 부분](feedback_rx.md#새-헤더-전체)은 한 줄 안에서 사유와 상태가 맞으면 복원한 값을 넘긴다. 아래는 읽기용이다.

```text
    *out = next;
    return true;
```

이전 줄을 다시 받아도 그 줄의 CRC는 맞는다. 다른 세션의 회신도 마찬가지다. 그래서 ESP32에서 보관할 다음 두 기록을 사용한다.

- `pending`은 **ESP32가 직접 전송한 요청**의 번호와 CRC다. 회신에서 복사해 두면 자기 자신과 비교하게 된다. 대기 중인 요청이 없을 때는 `NULL`을 넘긴다. 요청 CRC `0000`도 유효하다.
- `last`는 같은 세션에서 대조를 통과한 마지막 회신이다. 처음에는 `NULL`이다. SET 102를 보내고 그 답을 기다리는 동안 SET 101의 적용 알림이 들어오면 `last`에 있는 101과 대조한다. 일치해도 102는 계속 대기한다.

## 새 헤더 전체

- **역할** `drive_match_feedback()`은 복원된 회신을 무시할지, 보낸 요청의 직접 회신으로 볼지, 이전 요청의 상태 알림으로 볼지 판정한다.
- **연결** [PC 검사 프로그램](feedback_match_host.c)이 [시작 정보 12~18행](../../shared/drive_begin.h#L12-L18), 대기 요청, 마지막 회신과 [새 회신 9~15행](../../shared/drive_feedback_wire.h#L9-L15)을 건넨다. 호출자가 반환값에 따라 기록을 바꾼다. 향후 ESP32에서 같은 순서로 호출할 예정이다.
- **변경** [세션 검사 27~38행](../../shared/drive_session.h#L27-L38)을 재사용한다. 회신 번호와 목표 순번이 과거로 돌아가는지 검사한다. `A`는 대기 요청, `E`는 마지막으로 확인한 요청과 대조한다. 모든 입력을 읽기 전용으로 받아 함수가 직접 기한이나 상태를 바꿀 수 없도록 한다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 `drive_feedback_match.h`를 새로 만들고 빈 파일 1~65행에 아래 전체를 입력한다. `drive_end_rx.h`, `drive_feedback_rx.h`와 기존 송신 및 제어 코드는 그대로 둔다.

```c
#ifndef TMR_DRIVE_FEEDBACK_MATCH_H
#define TMR_DRIVE_FEEDBACK_MATCH_H

#include "drive_feedback_wire.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    uint32_t tx;
    uint16_t crc;
} drive_request_ref_t;

typedef enum {
    DRIVE_MATCH_IGNORE,
    DRIVE_MATCH_ACK,
    DRIVE_MATCH_EVENT
} drive_feedback_match_t;

/* Compare decoded replies only. The caller owns the history and the clock. */
static inline drive_feedback_match_t drive_match_feedback(
    const drive_begin_t *begin, const drive_request_ref_t *pending,
    const drive_feedback_frame_t *last, const drive_feedback_frame_t *f)
{
    if (!begin || !f || !drive_base_valid(begin->base) ||
        !drive_session_matches(&begin->session, &f->report.session) ||
        f->request_tx < begin->base || f->request_tx - begin->base >= LINK44_COUNT)
        return DRIVE_MATCH_IGNORE;

    const drive_feedback_t *r = &f->report;
    if (!last) {
        if (f->kind != 'A' || f->reply_seq != 1U ||
            f->request_tx != begin->base || r->accepted_seq)
            return DRIVE_MATCH_IGNORE;
    } else {
        const drive_feedback_t *prev = &last->report;
        if (!drive_session_matches(&begin->session, &prev->session) ||
            f->reply_seq <= last->reply_seq || r->state == DRIVE_REPLY_NONE ||
            r->accepted_seq < prev->accepted_seq || r->applied_seq < prev->applied_seq)
            return DRIVE_MATCH_IGNORE;

        if (prev->end_reason != DRIVE_END_NONE &&
            (f->kind != 'E' || r->end_reason != prev->end_reason ||
             r->applied_seq != prev->applied_seq || prev->state != DRIVE_REPLY_OUTPUT_OFF ||
             r->state != DRIVE_REPLY_STOPPED))
            return DRIVE_MATCH_IGNORE;

        if (f->kind == 'E') {
            if (f->request_tx != last->request_tx || f->request_crc != last->request_crc ||
                r->accepted_seq != prev->accepted_seq ||
                (r->state == prev->state && r->end_reason == prev->end_reason &&
                 r->applied_seq == prev->applied_seq))
                return DRIVE_MATCH_IGNORE;
            return DRIVE_MATCH_EVENT;
        }
        if (f->request_tx <= last->request_tx) return DRIVE_MATCH_IGNORE;
    }

    if (f->kind != 'A' || !pending || f->request_tx != pending->tx ||
        f->request_crc != pending->crc)
        return DRIVE_MATCH_IGNORE;
    return DRIVE_MATCH_ACK;
}

#endif
#endif
```

## 판정 순서와 호출부 책임

1. 시작 시 세션의 주체·두 기동 번호·세션 번호와 [일반 전송 범위](../../shared/link44.h#L17-L20)를 확인한다. `base`보다 작은 번호를 먼저 걸러 뺄셈의 부호 없는 정수 언더플로를 피한다. 마지막 한 칸은 DISARM용이다.
2. 첫 회신은 BEGIN의 전송 번호와 CRC를 돌려주는 1번 `A`여야 한다. 이후에는 더 큰 회신 번호만 비교한다. 번호가 건너뛰어도 빠진 상태를 추정하지 않는다. 실제 송신 번호 발급과 누락 감지는 호출부 몫이다.
3. `A`는 새 요청의 번호와 CRC가 모두 같아야 한다. `E`는 기존 요청의 접수 순번을 유지해야 한다. 상태·사유·적용 순번이 모두 같으면 새 알림으로 처리하지 않는다. 적용 순번은 증가할 수 있다.
4. 종료 사유가 있는 `OUTPUT_OFF` 뒤에는 같은 요청·사유·목표 순번의 `STOPPED` 알림만 연결한다. `STOPPED,NONE`은 일시 정지이므로 같은 세션의 새 요청을 대조할 수 있다. SET 회신을 기다리느라 END 송신이나 차단을 늦추지 않는다.
5. `IGNORE`는 대조 기록을 그대로 둔다. 일치하면 호출자가 `last`를 갱신한다. `ACK`일 때만 해당 대기 요청을 소비하고 직접 회신 번호와 수신 시각을 따로 기록한다. `EVENT`는 그 기준점과 대기 요청을 유지한다.

이 함수는 요청과의 대응만 판정한다. 각 명령의 목표값·종료 사유가 의도와 맞는지, 유효시간이 남았는지, 정지 표본이 충분한지는 별도 판정이다. 대조 실패 시 이전 명령의 수명을 늘리지 않는다. 비상정지·오류 대응은 회신 대조 성공 여부와 독립적으로 처리한다.

## PC 확인 기준

[검사기](check_feedback_match.py)의 `--guide`는 ⑤·⑥ 문서의 C 코드를 임시 폴더에 추출한다. 옵션 없이 실행하면 두 파일 모두 사용자가 입력한 저장본으로 확인한다. 공통 형식·BEGIN·SET·END는 두 경우 모두 저장본을 사용한다.

- 브라우저와 ROS 2에서 각각 [같은 337쌍](../../../assets/logs/sensor_design/2026-12-30_common_drive/README.md)을 재생한다. 접수와 적용의 차이를 보존하고, 다음 SET이 참조하는 번호가 직전 `A`와 같아야 한다.
- 다른 세션, 번호·요청 CRC 불일치, 중복, 뒤늦은 회신은 기록을 바꾸지 않아야 한다. 이전 목표의 적용 알림이 끼어들어도 새 요청의 답을 받을 수 있어야 한다.
- 위 취소 예시와 일시 정지 후 재개를 따로 검사한다. 회신은 PC에서 생성한다. 실제 시각은 측정하지 않는다. 보드 UART·실제 출력·정지 동작은 확인하지 않는다.

**다음 입력**　[⑦ STM32에서 SET의 남은 시간 계산](set_timing.md#새-헤더-전체)에서 마지막 `A`를 기준으로 전달 시간을 차감한다.

**함께 읽기**　[취소 요청 103으로 구조체·enum·포인터 따라가기](feedback_walkthrough.md)
