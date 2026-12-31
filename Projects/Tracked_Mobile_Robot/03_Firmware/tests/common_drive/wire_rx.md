# DV1 수신 ① · 한 줄의 형식과 CRC 검사

**이번에 입력할 파일은 `03_Firmware/shared/drive_wire_rx.h` 하나다.** [새 헤더 전체](#새-헤더-전체)를 입력한다. 앞서 만든 송신 함수와 보드의 UART 코드는 그대로 둔다.

## SET 한 줄을 따라가기

[두 번째 목표](../../../assets/logs/sensor_design/2026-12-30_common_drive/targets.csv#L3)의 좌 492·우 500 CPS를 담은 [송신 예시](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#한-쌍이-지나가는-과정)다. 아래 줄 끝에는 LF 한 바이트가 있다.

```text
SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249
```

| 0부터 센 위치 | 내용 | 수신부에서 확인할 것 |
|---|---|---|
| 0~82 | `SET`의 S부터 `061`의 1까지 | 본문 83바이트에 빈칸 없는 13개 필드가 있다. 본문 안의 쉼표 12개도 CRC 계산에 포함한다. |
| 83 | `,` | 본문과 CRC를 구분한다. 이 쉼표부터는 계산에서 뺀다. |
| 84~87 | `E249` | [송신과 같은 계산](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L22-L31)으로 구한 값의 상위 네 비트부터 대문자 16진수 한 글자씩 비교한다. |
| 88 | LF | 줄 끝이다. 총 89바이트이며 C 문자열의 마지막 NUL은 전송하지 않는다. |

1. **길이와 줄 끝**을 먼저 본다. [송신 함수](../../shared/drive_wire_common.h#L16-L32)가 붙인 여섯 바이트 `,XXXX\n`를 제외하면 본문 길이 `n`이 나온다. 길이 검사부터 해야 빈 줄에서 `len - 1`이나 `n - 1`로 버퍼 밖을 읽지 않는다.
2. **본문**에 허용한 문자와 쉼표만 있는지 검사하면서 필드를 센다. 첫 칸·중간·마지막의 빈 필드를 모두 거부한다.
3. **형식 표**에서 전체 길이·필드 수·종류·버전을 대조하고, 다음 한 글자가 브라우저 `B` 또는 ROS 2 `R`인지 확인한다. `p`는 고정 접두부의 길이로, 예시에서는 `SET,DV1,` 다음의 `R`이 있는 위치 8이다. `strlen`은 고정 문자열에만 사용한다.
4. **CRC**까지 맞으면 `{DRIVE_RX_SET, 83, 0xE249}`를 반환한다. 틀리면 `{DRIVE_RX_INVALID, 0, 0}`을 반환한다. CRC가 우연히 `0000`인 정상 줄도 있으므로 성공 여부는 `kind`로 판단한다.

예시에서 `+0492` 한 자리만 바꿔 `+0493`을 받고 끝이 그대로 `E249`이면, 계산값이 `D7FA`이므로 여기서 거부한다. 반면 `+8001`과 그에 맞는 CRC `1966`을 받으면 **형식 검사는 통과한다.** 다음 단계의 SET 해석기가 ±8,000 CPS 제한으로 거부해야 한다. `-0000`, 남은 시간, 번호와 실제 명령권도 각자 확인할 단계가 남아 있다.

## 새 헤더 전체

- **역할** `drive_check_frame()`은 DV1 한 줄의 공통 형식과 CRC를 검사하고 종류·본문 길이·CRC를 돌려준다. 본문 숫자 변환이나 목표 적용은 하지 않는다.
- **연결** PC 검사기가 [SET 송신 함수](../../shared/drive_set.h#L21-L53) 등에서 만든 줄의 첫 주소와 LF를 포함한 실제 길이를 전달한다. 다음 단계의 해석기가 같은 원문의 처음 `body_len`바이트를 읽는다.
- **변경** 기존 [drive_finish_frame() 16~32행](../../shared/drive_wire_common.h#L16-L32)의 마무리 규칙을 수신 측에서도 한 번만 구현한다. `BEGIN`·`SET`은 길이가 고정이다. `END`는 가장 짧은 `CANCEL`일 때 58바이트, `FEEDBACK`은 `NONE,NONE`일 때 100바이트부터 시작한다. 네 줄의 필드 수는 CRC를 제외한다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 `drive_wire_rx.h`를 새로 만들고 빈 파일 1~72행에 아래 블록 전체를 입력한다. 기존 `drive_wire_common.h`와 네 송신 헤더는 모두 유지한다.

```c
#ifndef TMR_DRIVE_WIRE_RX_H
#define TMR_DRIVE_WIRE_RX_H

#include <string.h>
#include "drive_set.h"
#include "drive_feedback_wire.h"

#if TMR_TRACK183_ENABLED

typedef enum {
    DRIVE_RX_INVALID, DRIVE_RX_BEGIN, DRIVE_RX_SET, DRIVE_RX_END, DRIVE_RX_FEEDBACK
} drive_rx_kind_t;

typedef struct {
    drive_rx_kind_t kind;
    size_t body_len;
    uint16_t crc;
} drive_rx_frame_t;

/* One complete line including LF. No NUL required. Check fields separately. */
static inline drive_rx_frame_t drive_check_frame(const char *wire, size_t len)
{
    static const struct {
        const char *prefix;
        unsigned min_bytes, max_bytes, fields;
        drive_rx_kind_t kind;
    } rules[] = {
        {"BEGIN,DV1,",    DRIVE_BEGIN_BYTES, DRIVE_BEGIN_BYTES,        24, DRIVE_RX_BEGIN},
        {"SET,DV1,",      DRIVE_SET_BYTES,   DRIVE_SET_BYTES,          13, DRIVE_RX_SET},
        {"END,DV1,",      58,                DRIVE_END_MAX_BYTES,       8, DRIVE_RX_END},
        {"FEEDBACK,DV1,", 100,               DRIVE_FEEDBACK_MAX_BYTES, 14, DRIVE_RX_FEEDBACK}
    };
    const drive_rx_frame_t bad = {DRIVE_RX_INVALID, 0, 0};
    if (!wire || len <= DRIVE_SUFFIX_BYTES || len >= LINK44_SIZE || wire[len - 1] != '\n')
        return bad;

    const size_t n = len - DRIVE_SUFFIX_BYTES;
    if (wire[n] != ',' || wire[n - 1] == ',') return bad;

    unsigned fields = 1;
    for (size_t i = 0; i < n; ++i) {
        const unsigned char c = (unsigned char)wire[i];
        if (c == ',') {
            if (!i || wire[i - 1] == ',') return bad;
            ++fields;
        } else if (!(c >= 'A' && c <= 'Z') && !(c >= '0' && c <= '9') &&
                   c != '+' && c != '-' && c != '_') {
            return bad;
        }
    }

    for (size_t i = 0; i < sizeof rules / sizeof rules[0]; ++i) {
        if (len < rules[i].min_bytes || len > rules[i].max_bytes ||
            fields != rules[i].fields) continue;
        const size_t p = strlen(rules[i].prefix);
        if (n < p + 2 || memcmp(wire, rules[i].prefix, p) != 0) continue;
        if ((wire[p] != 'B' && wire[p] != 'R') || wire[p + 1] != ',') return bad;

        const unsigned crc = trk_crc(wire, (unsigned)n);
        static const char hex[] = "0123456789ABCDEF";
        for (unsigned j = 0; j < 4; ++j) {
            const unsigned digit = (crc >> (12U - 4U * j)) & 15U;
            if (wire[n + 1 + j] != hex[digit]) return bad;
        }
        const drive_rx_frame_t frame = {rules[i].kind, n, (uint16_t)crc};
        return frame;
    }
    return bad;
}

#endif
#endif
```

## 보드에 연결할 때 남은 일

[STM32 2674~2691행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2674-L2691)과 [ESP32 2713~2734행](../../esp32_wifi_link/main/wifi_link_main.c#L2713-L2734)은 LF를 받으면 직전 CR을 지운 뒤 기존 처리 함수에 넘긴다. 이 단계가 지나면 `CRLF`를 쓴 줄과 `LF`만 쓴 줄을 구분할 수 없다. 추후 DV1은 넘친 줄을 버린 뒤, CR을 지우기 전에 받은 LF까지 포함한 원문으로 검사한다. 기존 통신의 처리 방식과 독립 정지 경로는 보존한다.

이 함수에는 시간과 세션 입력이 없다. 실패한 줄로 목표·유효 시간·회신 번호를 바꾸지 않는다. 성공한 줄도 종류별 필드 검사와 세션·순번·만료 검사를 마치기 전에는 실행하거나 기한을 갱신하지 않는다.

## PC 확인 기준

[PC 검사기](check_wire_rx.py)가 [C 검사 프로그램](wire_rx_host.c)을 기본 C11과 `-fshort-enums`로 실행한다. `--guide`는 이 문서의 코드만 임시 파일에 추출하고, 옵션이 없으면 사용자가 저장한 헤더를 읽는다.

- 기존 네 송신 함수가 만든 1,931줄의 종류·본문 길이·CRC가 모두 일치해야 한다.
- 잘림, 여분 바이트, CRLF, 중간 NUL, 빈 필드, 잘못된 종류·버전·주체 및 CRC를 거부해야 한다. 본문을 고친 뒤 CRC를 다시 계산해도 형식 오류는 거부해야 한다.
- 필드 값 검사와의 경계는 `+8001` 등으로 확인한다. 이번 검사는 보드 빌드·UART 송수신·실시간 기한·구동을 다루지 않는다.

**다음 입력**　[② SET에서 좌우 목표 한 쌍 복원하기](set_rx.md#새-헤더-전체)에서 같은 예시의 속도·순번·남은 시간을 읽는다.
