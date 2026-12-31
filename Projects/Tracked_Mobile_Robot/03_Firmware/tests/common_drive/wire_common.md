# DV1 전송 코드 공통화

**검토 대상은 두 함수다.** `drive_base_valid()`는 예약 번호 전체가 32비트 안에 들어가는지 검사한다. `drive_finish_frame()`은 본문 길이와 남은 공간을 확인하고 CRC와 LF를 붙인다. 네 메시지의 공개 함수 이름과 인자, 전송 내용은 그대로 둔다.

[공통 헤더](../../shared/drive_wire_common.h#L11-L32)와 네 메시지 함수에 아래 변경을 모두 반영했다. 교체 범위는 변경 전 커밋 `8978a96d`의 행 번호다. 현재 저장본에는 다시 적용하지 않는다.

네 함수의 끝 처리에서 총 20행이 줄고 공통 헤더 35행이 생겨 전체는 15행 늘어난다. 네 메시지의 CRC와 길이 검사를 한곳에서 수정하고 같은 경계값으로 검사할 수 있다는 점이 이 설계의 이점이다.

## 무엇이 달라지나

| 단계 | 기존 처리 | 제안 |
|---|---|---|
| 시작 번호 | 네 함수에 `!begin->base \|\| begin->base > UINT32_MAX - (LINK44_SPAN - 1U)`가 반복된다. | `!drive_base_valid(begin->base)`로 바꾼다. 개별 전송 번호는 각 함수에서 검사한다. |
| 본문 | 각 함수에서 입력을 검사하고 `snprintf()`로 본문을 만든다. | 그대로 유지한다. |
| 고정 길이 | BEGIN과 SET은 본문 길이가 정확히 맞아야 한다. | `DRIVE_EXACT`로 전체 길이 121·89바이트를 요구한다. |
| 가변 길이 | END와 FEEDBACK은 사유·상태의 글자 수에 따라 길이가 달라진다. | `DRIVE_AT_MOST`로 각각 63·116바이트 상한을 적용한다. |
| 끝 처리 | 네 함수에 쉼표·4자리 CRC·LF 기록과 오류 처리가 반복된다. | 공통 함수가 전송 길이를 반환한다. 실패 시 0을 반환하고 쓸 수 있으면 첫 문자를 지운다. |

**예를 들어 CANCEL을 보낼 때** [기존 END](../../shared/drive_end.h#L39-L49)가 만든 본문 길이는 52다. 끝의 `,10E7`과 LF를 더하면 58이 된다. 63 이하라서 통과하지만 로컬 버퍼는 NUL까지 59바이트가 필요하다. 58바이트 버퍼로는 전송하지 않는다. 같은 길이를 SET에 넣으면 89와 달라서 실패한다.

**그대로 두는 코드**　브라우저·ROS 2를 `B`·`R`로 바꾸는 한 줄과 각 메시지의 형식 문자열은 현재 위치에서 함께 읽을 수 있다. 앞부분을 별도로 출력하면 중간 길이와 잘림 여부를 한 번 더 관리해야 한다. 초기 버퍼 검사는 본문을 쓰기 전에도 필요하다. 세션·목표·시간·사유·정지 보고 판정, 기존 [CRC 계산](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L22-L31)도 유지한다.

## 적용안

행 번호는 모두 변경 전 기준이다. 한 파일 안에서 여러 블록을 바꿀 때는 아래 순서대로 진행하면 다음 교체 위치의 번호가 유지된다. 각 함수의 마지막 닫는 중괄호는 남긴다.

### 1. 공통 헤더

- **역할** `drive_base_valid()`는 0을 제외하고 마지막 예약 번호까지 확보 가능한지 확인한다. `drive_finish_frame()`은 전송 길이와 버퍼를 확인하고 CRC를 붙인다.
- **연결** [예약 단위와 버퍼 17~20행](../../shared/link44.h#L17-L20)을 사용한다. 네 함수는 첫 `snprintf()`의 반환값을 그대로 넘긴다.
- **변경** 기존 [고정 길이 처리](../../shared/drive_begin.h#L79-L84)와 [가변 길이 처리](../../shared/drive_end.h#L44-L49)의 공통 부분을 한곳에 둔다. 본문 길이 `n`을 먼저 제한해 음수·과대 길이·잘린 본문으로 CRC를 읽지 않는다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 새 파일 `drive_wire_common.h`를 만들고 1~35행에 아래 전체를 입력한다. 기존 파일을 덮어쓰지 않는다.

```c
#ifndef TMR_DRIVE_WIRE_COMMON_H
#define TMR_DRIVE_WIRE_COMMON_H

#include "link44.h"

#if TMR_TRACK183_ENABLED

enum { DRIVE_SUFFIX_BYTES = 6 };  /* comma, four CRC digits, LF */
typedef enum { DRIVE_EXACT, DRIVE_AT_MOST } drive_length_rule_t;

static inline bool drive_base_valid(uint32_t base)
{
    return base != 0U && base <= UINT32_MAX - (LINK44_SPAN - 1U);
}

/* n is the body's snprintf result. The wire length includes LF, not NUL. */
static inline int drive_finish_frame(char *out, size_t size, int n,
                                     drive_length_rule_t rule, int limit)
{
    if (!out || !size) return 0;
    if (n > 0 && n < LINK44_SIZE - DRIVE_SUFFIX_BYTES) {
        const int total = n + DRIVE_SUFFIX_BYTES;
        const bool valid = (rule == DRIVE_EXACT && total == limit) ||
                           (rule == DRIVE_AT_MOST && total <= limit);
        if (valid && (size_t)total < size &&
            snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n))
                == DRIVE_SUFFIX_BYTES)
            return total;
    }
    out[0] = '\0';
    return 0;
}

#endif
#endif
```

### 2. 공통 선언 연결

- **역할** `drive_format_begin()`과 이 헤더를 포함하는 세 함수에 공통 처리를 제공한다.
- **연결** `drive_wire_common.h`에서 `link44.h`를 포함한다.
- **변경** 기존 `#include "link44.h"` 한 줄을 바꾼다. 헤더 간 순환 참조는 없다.
- **교체 범위** [drive_begin.h 8행](../../shared/drive_begin.h#L8-L8) 한 줄만 바꾸고 나머지는 유지한다.

```c
#include "drive_wire_common.h"
```

### 3. BEGIN 끝 처리

- **역할** `drive_format_begin()`은 세션 설정을 한 줄로 만든다.
- **연결** 앞에서 만든 PI 설정 본문의 `n`을 넘긴다.
- **변경** 기존 `n != DRIVE_BEGIN_BYTES - 6` 검사와 CRC 추가를 합친다. 121바이트만 성공한다.
- **교체 범위** [drive_begin.h 79~84행](../../shared/drive_begin.h#L79-L84) 전체를 바꾸고 나머지는 유지한다.

```c
    return drive_finish_frame(out, size, n, DRIVE_EXACT, DRIVE_BEGIN_BYTES);
```

### 4. BEGIN 번호 검사

- **역할** `drive_format_begin()`은 시작 번호를 확인한다.
- **연결** 앞뒤의 `offer`와 환경 검사 사이에 둔다.
- **변경** 반복된 `!begin->base`와 덧셈 범위 검사를 한 함수로 바꾼다.
- **교체 범위** [drive_begin.h 59행](../../shared/drive_begin.h#L59-L59) 한 줄만 바꾸고 나머지는 유지한다.

```c
        !drive_base_valid(begin->base) ||
```

### 5. SET 끝 처리

- **역할** `drive_format_set()`은 좌우 목표 한 쌍을 한 줄로 만든다.
- **연결** 목표 순번·유효시간·두 속도를 기록한 본문 길이를 넘긴다.
- **변경** 기존 `n != DRIVE_SET_BYTES - 6` 검사와 CRC 추가를 합친다. 89바이트만 성공한다.
- **교체 범위** [drive_set.h 52~57행](../../shared/drive_set.h#L52-L57) 전체를 바꾸고 나머지는 유지한다.

```c
    return drive_finish_frame(out, size, n, DRIVE_EXACT, DRIVE_SET_BYTES);
```

### 6. SET 번호 검사

- **역할** `drive_format_set()`은 새 목표에 쓸 번호를 확인한다.
- **연결** 앞뒤의 PI 모드와 `index` 검사 사이에 둔다.
- **변경** `base` 범위만 공통 함수로 옮긴다. 순번과 시간 조건은 유지한다.
- **교체 범위** [drive_set.h 32행](../../shared/drive_set.h#L32-L32) 한 줄만 바꾸고 나머지는 유지한다.

```c
        !drive_base_valid(begin->base) ||
```

### 7. END 끝 처리

- **역할** `drive_format_end()`는 현재 세션의 종료 사유를 보낸다.
- **연결** 사유 문자열까지 쓴 본문 길이를 넘긴다.
- **변경** 기존 본문 상한 검사와 CRC 추가를 합친다. 58바이트 `CANCEL`과 63바이트 `SOURCE_LOST`를 모두 허용한다.
- **교체 범위** [drive_end.h 44~49행](../../shared/drive_end.h#L44-L49) 전체를 바꾸고 나머지는 유지한다.

```c
    return drive_finish_frame(out, size, n, DRIVE_AT_MOST, DRIVE_END_MAX_BYTES);
```

### 8. END 번호 검사

- **역할** `drive_format_end()`는 종료 요청 번호를 확인한다.
- **연결** 세션 대조 뒤, `index` 검사 앞에 둔다.
- **변경** `base` 범위만 공통화한다. 목표 유효시간이나 접수 회신을 요구하지 않는다.
- **교체 범위** [drive_end.h 31행](../../shared/drive_end.h#L31-L31) 한 줄만 바꾸고 나머지는 유지한다.

```c
        !drive_base_valid(begin->base) ||
```

### 9. FEEDBACK 끝 처리

- **역할** `drive_format_feedback()`은 요청 처리 결과와 상태 변화를 회신한다.
- **연결** 상태와 사유까지 쓴 본문 길이를 넘긴다.
- **변경** 기존 본문 상한 검사와 CRC 추가를 합친다. 최장 116바이트이며 더 짧은 회신도 가능하다.
- **교체 범위** [drive_feedback_wire.h 85~90행](../../shared/drive_feedback_wire.h#L85-L90) 전체를 바꾸고 나머지는 유지한다.

```c
    return drive_finish_frame(out, size, n, DRIVE_AT_MOST, DRIVE_FEEDBACK_MAX_BYTES);
```

### 10. FEEDBACK 번호 검사

- **역할** `drive_format_feedback()`은 원래 요청의 UART 번호를 대조한다.
- **연결** `begin`과 `frame`을 먼저 확인해 널 포인터 접근을 막는다.
- **변경** 기존 조건의 뒷부분만 바꾼다. `request_tx` 범위와 `A`·`E` 검사는 그대로 둔다.
- **교체 범위** [drive_feedback_wire.h 61행](../../shared/drive_feedback_wire.h#L61-L61) 한 줄만 바꾸고 나머지는 유지한다.

```c
    if (!begin || !frame || !drive_base_valid(begin->base) ||
```

## PC 검증 결과와 재검사 방법

기준 커밋의 헤더 네 개와 사용자가 저장한 공통화 결과를 대조했다. 기본 C11과 `-fshort-enums`에서 각각 1,931줄, **189,757바이트**가 모두 일치했다. 네 종류의 Python 기준값과도 일치했다. TRK183 활성·비활성에서 공통 헤더 10개를 함께 포함해 확인했다.

프로젝트 루트에서 [비교 검사기](check_wire_common.py)를 `python3 -B 03_Firmware/tests/common_drive/check_wire_common.py --guide`로 실행하면 이전 네 안내서의 전체 코드와 위 적용안을 임시 폴더에서 대조한다. 옵션을 빼면 이전 네 안내서와 현재 저장한 헤더를 대조한다. PC 검사는 Codex가 맡는다.

- [공통 함수 검사](wire_common_host.c)에서 예약 가능한 마지막 번호, 고정 길이 불일치, 가변 상한, 음수·과대 반환값, 잘린 버퍼와 NUL 경계를 확인한다. `123456789`에 붙는 CRC는 `29B1`이어야 한다.
- [BEGIN](check_begin.py) 3건, [SET](check_set.py) 681건, [END](check_end.py) 10건, [FEEDBACK](check_feedback_wire.py) 1,237건의 전체 바이트를 변경 전과 비교한다. 기본 C11과 `-fshort-enums` 각각 1,931줄이 CRC·LF까지 일치해야 한다.
- 실제 주행·UART 전송·보드 빌드는 이번 범위에 없다.
