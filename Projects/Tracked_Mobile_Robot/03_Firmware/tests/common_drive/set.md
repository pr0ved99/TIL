# 범용 주행 DV1 · SET으로 좌우 목표 한 쌍 보내기

**[공통 헤더 폴더](../../shared)에 `drive_set.h` 한 개만 만든다.** [새 헤더 전체](#새-헤더-전체)에 입력할 코드가 있다. 이번 함수는 ESP32가 보낼 문자열까지 만든다. 기존 송신 코드와 STM32 제어 루프는 그대로 둔다.

## 492 CPS와 500 CPS가 들어가는 자리

[기존 도착 기록](../../../assets/logs/sensor_design/2026-12-30_common_drive/targets.csv#L2-L4)의 첫 세 목표를 사용한다. [BEGIN](begin.md)의 첫 전송 번호 `base`는 100이다. 첫 SET의 `index`는 1이다.

| 목표 발송 시각 | UART 번호 `base + index` | 원본 순번 `target_seq` | 왼쪽 CPS | 오른쪽 CPS | 남은 시간 |
|---:|---:|---:|---:|---:|---:|
| 0 ms | 101 | 1 | 391 | 418 | 200 ms |
| 82 ms | 102 | 2 | 492 | 500 | 167 ms |
| 162 ms | 103 | 4 | 481 | 500 | 187 ms |

두 번째 목표를 [DV1 설계 예시](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#L7-L21)처럼 표현하면 아래 한 줄이다.

```text
SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249
```

- `R,0000000B,00000016,00000001`은 ROS 2, ESP32 기동 11, STM32 기동 22, 세션 1이다.
- `00000066`은 UART 번호 102를 16진수로 쓴 값이다. 그 다음 `00000002`는 원본 순번이다. 다음 목표가 4번으로 건너뛰어도 UART 번호는 103으로 한 칸만 증가한다.
- `167,+0492,+0500`은 남은 ms와 두 축의 절대 목표다. `%+05d`는 부호를 포함해 다섯 칸을 쓴다. `-0492`는 후진 492 CPS, `+0000`은 해당 축 정지 요청이다. 둘 다 0이면 유효한 세션에서 일시 정지를 요청한다.
- 마지막 `00000002,061`은 직전 접수 회신 번호와 그 회신을 받은 뒤 ESP32에서 경과했다고 보장할 수 있는 시간의 하한이다. 두 값은 예시용이다. `ack_seq`는 상태 알림이 끼어들면 목표 순번과 달라질 수 있다. `E249`는 본문의 CRC다.

## 기존 코드와 변경 이유

[ESP32의 `link44_step_locked()` 631~635행](../../esp32_wifi_link/main/bench/link44.inc#L631-L635)은 주행을 유지할 때마다 설정 문자열을 가져온다. 다음은 읽기용이다.

```c
        const char *action=NULL;
        if (dp.phase==DP_KEEP1) {
            link44.sent=preview_owner.plan.track;
            action=link44.sent.text;
        }
```

이 문자열은 [649~650행](../../esp32_wifi_link/main/bench/link44.inc#L649-L650)에서 [`link44_format()`](../../shared/link44.h#L37-L51)으로 전달된다. [기존 V·W의 속도 표현](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L107-L117)은 10 CPS 단위라서 492를 정확히 담을 수 없다. 새 공통 경로에서는 PI 설정은 BEGIN에서 한 번 정하고 이후 1 CPS 단위로 목표 한 쌍을 갱신한다. 예전 TX1 시험 코드도 유지한다.

## 새 헤더 전체

- **역할** `drive_set_t`는 시간 정보가 있는 목표 한 쌍에 UART 순번 계산용 위치와 직전 회신 정보를 붙인다. `drive_format_set()`은 이를 검사하고 CRC와 LF까지 붙인 89바이트를 만든다.
- **연결** [`drive_begin_t` 12~18행](../../shared/drive_begin.h#L12-L18)과 [`drive_timed_target_t` 9~12행](../../shared/drive_target_time.h#L9-L12)을 사용한다. 이후 ESP32 송신부가 확인된 BEGIN과 직전 목표 순번, 보낼 SET을 넘긴다. 현재는 PC 검사기에서 호출한다.
- **변경** [기존 `link44_format()` 37~51행](../../shared/link44.h#L37-L51)의 번호 범위와 [`drive_target_is_newer()` 40~47행](../../shared/drive_session.h#L40-L47)의 세션·순번 검사를 사용한다. 기동 듀티와 게인을 다시 보내지 않고 부호가 있는 좌우 속도를 넣는다.
- **교체 범위** [`drive_begin.h` 옆](../../shared)에 새 파일 `drive_set.h`를 만들고 **1~61행**에 아래 블록 전체를 입력한다. 기존 파일에서 삭제하거나 교체할 행은 없다.

```c
#ifndef TMR_DRIVE_SET_H
#define TMR_DRIVE_SET_H

#include <stdio.h>
#include "drive_begin.h"
#include "drive_target_time.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_timed_target_t command;
    uint32_t index;
    uint32_t ack_seq;
    uint16_t hold_ms;
} drive_set_t;

enum { DRIVE_SET_BYTES = 89, DRIVE_SET_MAX_CPS = 8000 };
_Static_assert(DRIVE_SET_BYTES + 1 <= LINK44_SIZE, "DV1 SET buffer");

/* Format only. The caller owns the live session, expiry and ACK history. */
static inline int drive_format_set(char *out, size_t size, const drive_begin_t *begin,
                                   uint32_t last_target_seq, const drive_set_t *set)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || !set || size <= DRIVE_SET_BYTES) return 0;

    const drive_session_id_t *id = &begin->session;
    const drive_target_update_t *update = &set->command.update;
    if (!drive_target_is_newer(id, last_target_seq, update) ||
        !begin->offer || begin->config.mode != DRIVE_MODE_PI ||
        !begin->base || begin->base > UINT32_MAX - (LINK44_SPAN - 1U) ||
        !set->index || set->index >= LINK44_COUNT || !set->ack_seq ||
        !set->command.remaining_ms || set->command.remaining_ms > DRIVE_TARGET_VALID_MS ||
        set->hold_ms >= DRIVE_TARGET_VALID_MS)
        return 0;

    const int left = update->target.left_cps;
    const int right = update->target.right_cps;
    if (left < -DRIVE_SET_MAX_CPS || left > DRIVE_SET_MAX_CPS ||
        right < -DRIVE_SET_MAX_CPS || right > DRIVE_SET_MAX_CPS)
        return 0;

    int n = snprintf(out, size,
        "SET,DV1,%c,%08lX,%08lX,%08lX,%08lX,%08lX,%03u,%+05d,%+05d,%08lX,%03u",
        id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R',
        (unsigned long)id->esp_boot, (unsigned long)id->stm_boot,
        (unsigned long)id->session_id, (unsigned long)(begin->base + set->index),
        (unsigned long)update->target_seq, (unsigned)set->command.remaining_ms,
        left, right, (unsigned long)set->ack_seq, (unsigned)set->hold_ms);

    if (n != DRIVE_SET_BYTES - 6 ||
        snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n)) != 6) {
        out[0] = '\0';
        return 0;
    }
    return DRIVE_SET_BYTES;
}

#endif
#endif
```

## 함수가 하는 일과 이후 연결할 부분

1. **세션과 순번**　`last_target_seq`에는 같은 세션에서 직전에 접수가 확인된 목표 순번을 준다. 첫 SET에서는 0이다. 세션과 두 기동 번호가 맞고 원본 순번이 더 커야 한다. `index`는 0을 BEGIN에, 4095를 DISARM에 남긴다. 이 함수는 번호를 발급하거나 갱신하지 않는다. 이전 전송에 맞는 회신을 받았는지와 다음 전송 번호가 연속인지는 송신부가 관리한다.
2. **남은 시간**　`remaining_ms`는 송신 시점의 1~200 ms, `hold_ms`는 0~199 ms다. 두 시간을 합치지 않는다. 이후 수신부는 [전달 시간 계산안](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#L54-L60)에 따라 직전 회신 번호를 대조하고 [`drive_check_set()`](../../shared/drive_target_time.h#L31-L43)으로 기존 기한과 새 목표의 남은 시간을 검사해야 한다. 실물 시계 오차와 전달 상한은 미확정이다.
3. **형식과 실패 처리**　좌우 범위는 각각 −8,000~+8,000 CPS다. 이는 목표 표현 한계다. 실제 출력과 실측 보호 기준은 그대로다. 본문 83바이트에 쉼표·CRC 4자리·LF를 더해 89바이트를 전송하며 메모리에는 끝의 `\0`까지 90바이트가 필요하다. 실패하면 0을 반환하고 쓸 공간이 있으면 첫 문자를 `\0`으로 지운다. 호출부는 실패한 줄을 보내거나 이전 명령의 기한을 갱신하지 않는다.

## PC 검사

[검사기](check_set.py)가 [C 검사 코드](set_host.c)를 컴파일한다. `--guide`는 위 블록을 임시 폴더에 추출하고 옵션이 없으면 사용자가 저장한 파일을 읽는다. 브라우저와 ROS 2 각각 337쌍을 [Python 형식과 판독기](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.py)에 대조한다. 기존 기록의 발송 시점 잔여 시간을 그대로 사용하며 회신은 모의 값이다. 설계 예시와 별도 6쌍으로 정지·후진·±8,000·회신 번호 차이도 다룬다.

합격 기준은 C11 기본 설정과 짧은 enum에서 각각 681줄의 전체 바이트와 해석값이 일치하고 이전 세션·중복·유효시간 범위 오류·부족한 버퍼를 거부하는 것이다. 보드 빌드나 설치는 이번 범위에 없다.
