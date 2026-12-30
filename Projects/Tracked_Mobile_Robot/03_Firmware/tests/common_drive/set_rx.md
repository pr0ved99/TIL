# DV1 수신 ② · SET에서 좌우 목표 한 쌍 복원하기

[① 공통 검사](wire_rx.md#새-헤더-전체)의 `drive_wire_rx.h`에 이어 **`03_Firmware/shared/drive_set_rx.h` 한 개**를 추가한다. [입력 코드로 이동](#새-헤더-전체)

## 이번에 복원할 값

[송신 예시](set.md#492-cps와-500-cps가-들어가는-자리)의 원문이다. 마지막 LF까지 89바이트다.

```text
SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249
```

| 위치 · 0부터 시작 | 받은 글자 | 복원한 값 |
|---|---|---|
| 8 | `R` | 제어 주체 ROS 2. 브라우저는 `B` |
| 10~17, 19~26, 28~35 | `0000000B,00000016,00000001` | ESP32 기동 11, STM32 기동 22, 세션 1 |
| 37~44, 46~53 | `00000066,00000002` | UART 전송 번호 102, 원본 목표 순번 2 |
| 55~57 | `167` | 송신 시점에 남은 시간 167 ms |
| 59~63, 65~69 | `+0492,+0500` | 왼쪽 +492 CPS, 오른쪽 +500 CPS |
| 71~78, 80~82 | `00000002,061` | 직전 접수 회신 번호 2, ESP32에서의 경과 하한 61 ms |
| 84~87 | `E249` | 추후 회신에 넣을 요청 CRC `0xE249` |

**`wire + 59`는 왜 59일까?** 맨 앞 S를 0으로 세면 왼쪽 부호가 59에 있다. `drive_rx_cps()`가 그 부호를 보고 `p + 1`부터 `0492` 네 자리를 읽는다. 64번 위치에는 쉼표가 있어야 한다. 마지막 `061` 뒤에도 83번 위치에 CRC 앞 쉼표가 있어 같은 숫자 함수를 쓴다. 고정 위치를 사용하면 NUL, 복사 버퍼, 원문 수정이 필요 없다. 형식이 바뀌면 이 표와 코드를 함께 갱신해야 한다.

## 기존 코드와 변경 이유

[송신 함수 44~52행](../../shared/drive_set.h#L44-L52)에서 번호를 만드는 부분이다. 아래는 읽기용이다.

```text
(unsigned long)(begin->base + set->index)
```

송신 예시에서 `base = 100`, `index = 2`라서 102를 보냈다. 수신한 글자 `00000066`은 16진수로 102다. 줄 안에는 `base`가 없으므로 수신 결과에는 `tx = 102`를 그대로 보관한다. [송신 구조체](../../shared/drive_set.h#L10-L15)의 `index`에 102를 쓰면 다시 보낼 때 100을 더해 202가 된다. 목표 순번과 회신 번호도 서로 독립적이다.

[공통 검사](wire_rx.md#새-헤더-전체)만으로는 잘못된 목표에 맞춰 CRC까지 계산한 경우를 가려낼 수 없다. 예를 들어 오른쪽만 `-0000`인 줄은 여기서 거부한다. 왼쪽까지 먼저 바뀌는 일을 막기 위해 `next`에 모두 읽어 놓고 성공했을 때만 `*out = next`로 한 쌍을 넘긴다. 실패하면 호출자는 이전 결과를 재사용하거나 기한을 갱신하지 않는다.

## 새 헤더 전체

- **역할** `drive_decode_set()`이 원문을 `drive_rx_set_t`로 복원한다. `drive_rx_number()`는 0이 아닌 8자리 16진수 번호, `drive_rx_decimal()`은 정해진 자릿수의 10진수, `drive_rx_cps()`는 부호가 있는 좌우 속도를 읽는다.
- **연결** PC에서 원문 주소, LF 포함 길이, 출력 주소를 전달한다. 내부에서 `drive_check_frame()`을 한 번 호출한다. [기존 세션과 목표](../../shared/drive_session.h#L14-L25)는 [시간을 포함한 목표](../../shared/drive_target_time.h#L9-L12) 안에 그대로 담긴다. 반환값이 `true`일 때만 다음 판정에 넘긴다.
- **변경** [기존 link44_hex() 72~84행](../../shared/link44.h#L72-L84)을 재사용한다. [송신 측 범위 30~42행](../../shared/drive_set.h#L30-L42)에 맞춰 남은 시간 1~200 ms, 경과 하한 0~199 ms, 목표 ±8,000 CPS를 검사한다. 정지는 `+0000`으로만 받는다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 새 파일 `drive_set_rx.h`를 만들고 빈 파일 1~78행에 아래 전체를 입력한다. 앞 단계의 `drive_wire_rx.h`, 기존 `drive_set.h`와 보드별 코드는 그대로 둔다.

```c
#ifndef TMR_DRIVE_SET_RX_H
#define TMR_DRIVE_SET_RX_H

#include "drive_wire_rx.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_timed_target_t command;
    uint32_t tx;
    uint32_t ack_seq;
    uint16_t hold_ms;
    uint16_t crc;
} drive_rx_set_t;

/* Use only at known offsets inside a length-checked frame. */
static inline bool drive_rx_number(const char *p, uint32_t *out)
{
    return p[8] == ',' && link44_hex(p, out) && *out != 0U;
}

static inline bool drive_rx_decimal(const char *p, unsigned digits, uint16_t *out)
{
    if (!digits || digits > 4U || p[digits] != ',') return false;
    unsigned value = 0;
    for (unsigned i = 0; i < digits; ++i) {
        if (p[i] < '0' || p[i] > '9') return false;
        value = value * 10U + (unsigned)(p[i] - '0');
    }
    *out = (uint16_t)value;
    return true;
}

static inline bool drive_rx_cps(const char *p, int16_t *out)
{
    uint16_t magnitude;
    if ((*p != '+' && *p != '-') || !drive_rx_decimal(p + 1, 4, &magnitude) ||
        magnitude > DRIVE_SET_MAX_CPS || (*p == '-' && !magnitude))
        return false;
    *out = (int16_t)(*p == '-' ? -(int)magnitude : (int)magnitude);
    return true;
}

/* Decode only. The caller checks the live session, sequence and time budget. */
static inline bool drive_decode_set(const char *wire, size_t len, drive_rx_set_t *out)
{
    _Static_assert(DRIVE_SET_BYTES == 89, "Review DV1 SET offsets");
    if (!out || len != DRIVE_SET_BYTES) return false;
    const drive_rx_frame_t frame = drive_check_frame(wire, len);
    if (frame.kind != DRIVE_RX_SET) return false;

    drive_rx_set_t next = {0};
    drive_target_update_t *update = &next.command.update;
    drive_session_id_t *id = &update->session;
    id->owner = wire[8] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
    if (!drive_rx_number(wire + 10, &id->esp_boot) ||
        !drive_rx_number(wire + 19, &id->stm_boot) ||
        !drive_rx_number(wire + 28, &id->session_id) ||
        !drive_rx_number(wire + 37, &next.tx) ||
        !drive_rx_number(wire + 46, &update->target_seq) ||
        !drive_rx_decimal(wire + 55, 3, &next.command.remaining_ms) ||
        !drive_rx_cps(wire + 59, &update->target.left_cps) ||
        !drive_rx_cps(wire + 65, &update->target.right_cps) ||
        !drive_rx_number(wire + 71, &next.ack_seq) ||
        !drive_rx_decimal(wire + 80, 3, &next.hold_ms))
        return false;

    if (!next.command.remaining_ms || next.command.remaining_ms > DRIVE_TARGET_VALID_MS ||
        next.hold_ms >= DRIVE_TARGET_VALID_MS)
        return false;

    next.crc = frame.crc;
    *out = next;
    return true;
}

#endif
#endif
```

## 복원 이후의 판정

`true`는 한 줄에서 값을 모두 읽었다는 뜻이다. 같은 줄을 두 번 받아도 복원은 두 번 성공할 수 있다. 같은 세션에서 이미 목표 2를 접수했다면 [drive_check_set() 31~43행](../../shared/drive_target_time.h#L31-L43)이 중복 목표 2를 무시한다. UART 전송 번호, 직전 회신 대조와 실제 지연 상한 확인도 별도로 남아 있다.

예시의 `167`에서 `061`을 바로 빼지 않는다. [시간 계산 예시](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#전달-시간을-반영하는-방법)에서 STM32가 측정한 경과 상한이 82 ms라면 지연 상한은 82 − 61 = 21 ms다. 다음 판정에 사용할 잔여 시간은 167 − 21 = 146 ms다. 이번 함수는 원래의 167과 61을 각각 보존한다.

## PC 확인 기준

[PC 검사기](check_set_rx.py)가 [C 검사 프로그램](set_rx_host.c)으로 읽은 모든 필드를 [Python 기준 함수](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.py#L30-L41)와 대조한다. `--guide`는 두 안내서의 코드를 임시 폴더에 추출한다. 옵션을 빼면 두 저장본을 사용한다.

- 기존 송신 함수가 만든 브라우저·ROS 2 목표 674줄과 별도 7줄이 모두 일치해야 한다.
- 올바른 CRC가 있어도 0인 번호, 부호·자리·범위가 틀린 값은 거부해야 한다. 실패하면 출력 구조체가 그대로여야 한다.
- 복원된 예시로 잔여 146 ms, 중복 무시, 기한 만료를 구분해야 한다. 실제 보드의 전송 지연이나 모터 동작은 이 검사에서 확인할 수 없다.

**다음 입력**　[③ BEGIN의 세션과 좌우 PI 설정 복원하기](begin_rx.md#새-헤더-전체)에서 두 숫자 읽기 함수를 재사용한다.
