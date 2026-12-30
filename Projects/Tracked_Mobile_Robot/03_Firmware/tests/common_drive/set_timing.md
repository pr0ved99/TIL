# DV1 수신 ⑦ · STM32에서 SET의 남은 시간 계산하기

[새 헤더 전체](#새-헤더-전체)를 `03_Firmware/shared/drive_set_timing.h`에 입력한다. [⑥](feedback_match.md#새-헤더-전체)은 ESP32에서 이전 요청의 회신을 대조한다. 이번에는 **STM32가 자신이 보낸 마지막 직접 회신 `A`를 기준으로 다음 SET을 검사한다.** 파일은 하나다. [한 줄씩 읽기 · ⑦ STM32의 기준 회신과 시간 판정](set_walkthrough.md#stm32-수신-시각-판정)

## 167 ms가 남았는데 왜 146 ms만 쓸까

[②에서 복원한 SET](set_rx.md#이번에-복원할-값)을 다시 본다. 좌 492, 우 500 CPS다.

```text
SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249
```

이 예시에서는 STM32가 요청 101을 처리하고 직접 회신 2번을 보냈다. 다음 SET의 전송 번호는 102이고, 끝의 `00000002,061`은 **기준 회신 2번과 ESP32가 그 회신을 받은 뒤 SET을 준비할 때까지의 경과 하한 61 ms**다. 우연히 목표 순번도 2다. 이 두 번호는 서로 달라도 된다.

| 어느 시계에서 측정하나 | 시작과 끝 | 예시 |
|---|---|---:|
| STM32 | [송신 승인을 받은 `A`의 HAL 호출 직전](drive_ack_clock.md)부터 다음 SET을 판정할 때까지의 경과 상한 | 82 ms |
| ESP32 | 같은 `A`를 전부 받은 뒤부터 다음 SET의 남은 시간을 계산할 때까지의 경과 하한 | 61 ms |

ESP32가 기다린 61 ms는 STM32에서 잰 82 ms 안에 들어 있다. 이 구간을 빼면 **회신 전달과 SET 전달에 쓴 시간의 상한은 82 − 61 = 21 ms**다. SET 안의 167 ms에서 21 ms를 차감해 **146 ms**를 돌려준다. 이 계산은 회신이 돌아간 시간까지 포함하므로 실제 목표 수명보다 일찍 끝날 수 있다. 21 ms는 [계산 예시](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#전달-시간을-반영하는-방법)에서 나온 값이다. 코드에 고정하지 않는다.

## 기존 코드와 변경 이유

[기존 drive_check_set() 31~43행](../../shared/drive_target_time.h#L31-L43)은 진행 중인 세션의 남은 시간과 새 목표의 남은 시간을 나눠 처리한다. 아래는 읽기용이다.

```text
    if (!active_left_ms || active_left_ms > DRIVE_TARGET_VALID_MS)
        return (drive_set_check_t){DRIVE_SET_EXPIRED, 0U};

    if (next && drive_target_is_newer(active, last_target_seq, &next->update)) {
        uint16_t left = drive_remaining_ms(next->remaining_ms, transit_ms);
        if (left) return (drive_set_check_t){DRIVE_SET_ACCEPT, left};
    }
    return (drive_set_check_t){DRIVE_SET_IGNORE, 0U};
```

이 함수는 `transit_ms`를 인자로 받는다. 새 함수가 직전 회신과 SET이 서로 맞는지 확인하고 `transit_ms`를 계산한다. 현재 세션 만료, 새 목표 순번과 시간 차감은 기존 함수 한 곳에서 계속 처리한다. SET에 적힌 세션과 목표 순번은 [drive_target_is_newer()](../../shared/drive_session.h#L40-L47)가 대조한다.

## 새 헤더 전체

- **역할** `drive_set_reference_matches()`는 마지막 직접 회신과 SET이 같은 기준을 쓰는지 판정한다. `drive_check_received_set()`은 현재 기한을 먼저 검사하고, 새 목표를 채택할 수 있을 때만 남은 시간을 돌려준다.
- **연결** [PC 검사 프로그램](set_timing_host.c)이 [시작 정보 12~18행](../../shared/drive_begin.h#L12-L18), [STM32가 보관한 A 9~15행](../../shared/drive_feedback_wire.h#L9-L15), 현재 기한까지 남은 시간, [복원된 SET 8~14행](../../shared/drive_set_rx.h#L8-L14), STM32 경과 상한을 전달한다. 이후 STM32 호출부가 반환값으로 목표 교체 여부를 판단한다.
- **변경** [기존 시간 판정 25~43행](../../shared/drive_target_time.h#L25-L43)에 넘길 전달 시간을 계산한다. 기동·세션·회신·전송 번호가 맞지 않거나 경과 상한을 알 수 없으면 새 목표로 기한을 갱신하지 않는다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 `drive_set_timing.h`를 새로 만들고 빈 파일 1~48행에 아래 전체를 입력한다. `drive_target_time.h`, `drive_set_rx.h`, ⑤·⑥과 나머지 펌웨어는 유지한다.

```c
#ifndef TMR_DRIVE_SET_TIMING_H
#define TMR_DRIVE_SET_TIMING_H

#include "drive_set_rx.h"

#if TMR_TRACK183_ENABLED

/* Use the last A sent by this STM32, even if an E followed it. */
static inline bool drive_set_reference_matches(
    const drive_begin_t *begin, const drive_feedback_frame_t *ack,
    const drive_rx_set_t *set)
{
    if (!begin || !ack || !set || !drive_base_valid(begin->base) ||
        ack->kind != 'A' || !ack->reply_seq || ack->reply_seq != set->ack_seq ||
        !drive_session_matches(&begin->session, &ack->report.session) ||
        ack->report.end_reason != DRIVE_END_NONE || !drive_feedback_state_name(&ack->report))
        return false;

    if (ack->request_tx < begin->base ||
        ack->request_tx - begin->base >= LINK44_COUNT - 1U ||
        set->tx != ack->request_tx + 1U)
        return false;

    if (ack->request_tx == begin->base)
        return ack->reply_seq == 1U && ack->report.state == DRIVE_REPLY_NONE;
    return ack->reply_seq > 1U && ack->report.accepted_seq != 0U;
}

/* No candidate can renew an expired session. UINT64_MAX means unknown. */
static inline drive_set_check_t drive_check_received_set(
    const drive_begin_t *begin, const drive_feedback_frame_t *ack,
    uint32_t active_left_ms, const drive_rx_set_t *set, uint64_t stm_upper_ms)
{
    const drive_set_check_t idle = drive_check_set(NULL, 0U, active_left_ms, NULL, 0U);
    if (idle.action == DRIVE_SET_EXPIRED || !drive_set_reference_matches(begin, ack, set))
        return idle;

    if (stm_upper_ms == UINT64_MAX || set->hold_ms >= DRIVE_TARGET_VALID_MS ||
        stm_upper_ms < set->hold_ms)
        return idle;

    const uint64_t transit_ms = stm_upper_ms - set->hold_ms;
    return drive_check_set(&begin->session, ack->report.accepted_seq, active_left_ms,
                           &set->command, transit_ms);
}

#endif
#endif
```

## 코드를 따라갈 때 볼 곳

1. `idle`은 **새 목표가 없다고 가정했을 때의 판정**이다. `drive_check_set()`에 목표를 `NULL`로 주면 기존 기한이 끝났을 때 `EXPIRED`, 아직 남았을 때 `IGNORE`가 된다. 잘못된 SET이 들어온 순간에도 기존 만료를 놓치지 않는다.
2. `ack`는 STM32가 이 세션에서 **실제로 마지막으로 보낸 A**다. BEGIN을 받았으면 첫 기준은 회신 1번이다. SET을 받았으면 그때 접수한 목표 순번을 쓴다. 그 뒤 `E`가 나가도 이 기록은 유지한다. `ack`와 그 송신 시각은 한 쌍으로 관리한다.
3. SET의 전송 번호는 직전 요청 번호보다 정확히 1 커야 한다. 반면 [목표 순번](../../shared/drive_session.h#L40-L47)은 113에서 115로 건너뛸 수 있다. [마지막 번호는 DISARM 전용](../../shared/link44.h#L17-L20)이므로 덧셈 전에 남은 범위를 확인한다.
4. 두 보드의 절대 시각은 비교하지 않는다. `stm_upper_ms`는 STM32 시계 오차를 반영해 올린 경과 시간이다. 상한을 모르면 `UINT64_MAX`를 넘긴다. ESP32 경과 하한만 모르면 송신할 때 `hold_ms`를 0으로 둔다. 상한이 하한보다 작으면 뺄셈 전에 거부한다.
5. `ACCEPT`일 때만 좌우 목표를 함께 바꾸고 반환된 `remaining_ms`를 사용한다. `IGNORE`의 0은 새로 부여할 시간이 없다는 뜻이다. 기존 기한은 그대로 흘러간다. `EXPIRED`면 해당 세션은 끝난다. 진행 중인 세션이 없거나 이미 종료했다면 호출부가 이전 `A`를 재사용하면 안 된다.

## PC 확인 기준

[검사기](check_set_timing.py)는 `--guide`일 때 위 코드를 임시 폴더에 추출하고 옵션이 없으면 저장한 헤더를 쓴다. 송신 형식과 SET 복원은 기존 헤더로 검사한다.

- [목표 337쌍](../../../assets/logs/sensor_design/2026-12-30_common_drive/targets.csv)을 브라우저와 ROS 2로 각각 재생한다. 추가 지연이 없는 모형과 회신 12 ms·SET 9 ms를 가정한 모형에서 순번과 잔여 시간을 비교한다.
- [취소 기록 113 → 115](../../../assets/logs/sensor_design/2026-12-30_common_drive/targets.csv#L328-L329)에서 기본 지연이 0일 때 67 ms를 추가하면 101 ms가 남는다. 68 ms를 추가하면 기존 세션이 먼저 만료된다. 회신 12 ms와 SET 9 ms를 반영한 모형에서는 같은 경계가 각각 추가 46 ms와 47 ms다. 모두 PC에서 가정한 시간이다.
- 번호 불일치, `E`를 기준으로 쓴 경우, 중복 목표, 상한 불명, 경과 역전, 예산 소진을 확인한다. 새 목표가 없어도 기존 기한이 끝나면 만료가 우선이다.

이 코드는 시간과 순번을 판정한다. 실제 시계 오차·전송 시간의 상한 측정, 주기적인 만료 감시와 PWM 차단은 보드 연결 단계에 남아 있다.

**다음 입력**　[⑧ ESP32에서 마지막 직접 회신의 번호와 수신 시각 보관](feedback_history.md#새-헤더-전체)
