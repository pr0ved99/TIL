# DV1 수신 ⑤ · FEEDBACK에서 요청 결과와 상태 변화 읽기

[새 헤더 전체](#새-헤더-전체)를 `03_Firmware/shared/drive_feedback_rx.h` 한 파일에 입력한다. [④ END 수신부](end_rx.md)는 STM32가 종료 요청을 읽는 쪽이다. 이번 함수는 **ESP32가 STM32의 회신을 읽는 쪽**이다. 두 파일은 각각 작성할 수 있다. [한 줄씩 읽기 · ⑤ 수신 함수 세 개](feedback_walkthrough.md#회신-복원)

## 취소 요청 한 건에 대한 회신 두 줄

[기존 송신 예시](feedback_wire.md#취소-요청-하나에-회신이-두-번-오는-이유)에서 ROS 2가 보낸 `END`의 전송 번호는 103이고 CRC는 `10E7`이다. STM32는 목표 2까지 접수했지만 마지막으로 적용한 목표는 1이다.

```text
FEEDBACK,DV1,R,0000000B,00000016,00000001,00000067,A,10E7,00000005,00000002,00000001,OUTPUT_OFF,CANCEL,B62D
FEEDBACK,DV1,R,0000000B,00000016,00000001,00000067,E,10E7,00000006,00000002,00000001,STOPPED,CANCEL,9121
```

위치는 줄 시작부터 센 바이트 수다. 표의 기동 번호와 순번은 읽기 쉽게 10진수로 풀어 썼다. 예를 들어 `0000000B`는 11이다.

| 0부터 센 위치 | 첫 줄 | 두 번째 줄 | 의미 |
|---|---|---|---|
| 13, 15, 24, 33 | `R`, 11, 22, 1 | 동일 | ROS 2, ESP32 기동 번호, STM32 기동 번호, 세션 번호 |
| 42~49 | `00000067` | 동일 | 원래 요청의 UART 전송 번호 103 |
| 51 | `A` | `E` | 요청에 대한 즉시 회신, 이후 상태 변화 알림 |
| 53~56 | `10E7` | `10E7` | 두 줄이 가리키는 원래 요청의 CRC |
| 58~65 | `00000005` | `00000006` | 회신 번호 5와 6 |
| 67~74, 76~83 | 2, 1 | 2, 1 | 접수한 마지막 목표와 실제 적용한 마지막 목표의 순번 |
| 85부터 | `OUTPUT_OFF,CANCEL` | `STOPPED,CANCEL` | 취소로 출력 차단, 이후 정지 확인 |
| 마지막 쉼표 뒤 | `B62D` | `9121` | 각 회신 본문으로 계산한 CRC |

첫 줄에서 출력이 0이 돼도 관성으로 궤도가 더 움직일 수 있다. 두 번째 줄에서 정지가 보고됐다. `STOPPED,NONE`이라면 같은 세션을 유지하는 일시 정지다. [종료 보고 판정](../../shared/drive_feedback.h#L42-L50)은 종료 사유와 세션까지 확인한다.

## 기존 코드와 변경 이유

[기존 drive_feedback_frame_t 9~15행](../../shared/drive_feedback_wire.h#L9-L15)에 필요한 값이 이미 모두 있다. 아래는 읽기용이다.

```text
typedef struct {
    drive_feedback_t report;
    uint32_t request_tx;
    uint32_t reply_seq;
    uint16_t request_crc;
    char kind;
} drive_feedback_frame_t;
```

- **번호 0의 의미**　기동·세션·요청·회신 번호는 0을 허용하지 않아 [drive_rx_number()](../../shared/drive_set_rx.h#L17-L20)를 쓴다. 아직 접수·적용된 목표가 없으면 그 순번은 0이다. 이 두 값은 [link44_hex()](../../shared/link44.h#L72-L84)로 읽고 뒤의 쉼표를 따로 확인한다.
- **CRC 두 개**　`drive_check_frame()`이 줄 끝의 회신 CRC를 검사한다. `request_crc`에 넣을 값은 53번 위치부터 네 글자다. `10E7` 앞에 문자 `0` 네 개를 붙여 `000010E7`로 만들면 기존 여덟 자리 함수를 쓸 수 있다. `0000`도 유효하다. `padded`는 정확히 여덟 칸만 읽는 배열이다.
- **사유부터 읽는 이유**　원문에는 상태가 먼저 나오지만, [기존 상태 변환 함수](../../shared/drive_feedback_wire.h#L33-L53)는 사유와 두 순번을 알아야 가능한 상태를 판별한다. 예를 들어 접수 2·적용 1인 경우 `STOPPED,CANCEL`은 가능하고 `STOPPED,NONE`은 거부한다. 이 규칙을 수신부에서도 그대로 쓴다.
- **가변 길이**　`STATE_AT`은 85다. 첫 줄은 본문 102바이트에서 앞부분 85바이트를 뺀 17바이트가 `OUTPUT_OFF,CANCEL`이다. `memchr()`로 그 안의 쉼표를 찾는다. `strlen()`은 길이를 보장하는 고정 이름에만 쓴다.

## 새 헤더 전체

- **역할** `drive_decode_feedback()`이 FEEDBACK 한 줄을 `drive_feedback_frame_t`로 복원한다. `drive_rx_label()`은 문자열 길이와 내용을 대조하고, `drive_rx_feedback_labels()`는 사유와 상태를 순번에 맞게 복원한다.
- **연결** PC 검사기가 원문 주소, LF를 포함한 실제 길이와 출력 주소를 넘긴다. [drive_check_frame() 25~73행](../../shared/drive_wire_rx.h#L25-L73)이 형식과 CRC를 확인한다. 이후 ESP32는 복원한 세션·요청 번호·요청 CRC와 회신 순서를 보관한 기록과 대조해야 한다.
- **변경** [기존 사유·상태 함수 20~53행](../../shared/drive_feedback_wire.h#L20-L53)을 재사용한다. [두 enum 8~32행](../../shared/drive_feedback.h#L8-L32)의 값을 순회하며 일치하는 이름을 찾는다. 실패하면 `false`를 반환하고 결과를 그대로 둔다. 성공했을 때만 `*out`에 한 번 복사한다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 `drive_feedback_rx.h`를 새로 만들고 빈 파일 1~78행에 아래 전체를 입력한다. `drive_feedback.h`, `drive_feedback_wire.h`, `drive_end_rx.h`와 기존 보드별 코드는 유지한다.

```c
#ifndef TMR_DRIVE_FEEDBACK_RX_H
#define TMR_DRIVE_FEEDBACK_RX_H

#include "drive_set_rx.h"

#if TMR_TRACK183_ENABLED

/* Only name is NUL-terminated. The UART input has an explicit length. */
static inline bool drive_rx_label(const char *p, size_t n, const char *name)
{
    return name && strlen(name) == n && memcmp(p, name, n) == 0;
}

/* The state depends on both target numbers and the end reason. */
static inline bool drive_rx_feedback_labels(const char *p, size_t n, drive_feedback_t *r)
{
    const char *comma = memchr(p, ',', n);
    if (!comma) return false;
    const size_t state_len = (size_t)(comma - p);
    const size_t reason_len = n - state_len - 1U;

    for (unsigned i = DRIVE_END_NONE; i <= DRIVE_END_FAULT; ++i) {
        const drive_end_reason_t reason = (drive_end_reason_t)i;
        if (!drive_rx_label(comma + 1, reason_len, drive_feedback_reason_name(reason)))
            continue;
        r->end_reason = reason;
        for (unsigned j = DRIVE_REPLY_NONE; j <= DRIVE_REPLY_STOPPED; ++j) {
            r->state = (drive_reply_state_t)j;
            if (drive_rx_label(p, state_len, drive_feedback_state_name(r)))
                return true;
        }
        return false;
    }
    return false;
}

/* Decode only. The caller matches the outstanding request and reply order. */
static inline bool drive_decode_feedback(const char *wire, size_t len,
                                         drive_feedback_frame_t *out)
{
    enum { STATE_AT = 85 };
    if (!out) return false;
    const drive_rx_frame_t frame = drive_check_frame(wire, len);
    if (frame.kind != DRIVE_RX_FEEDBACK || frame.body_len <= STATE_AT) return false;

    drive_feedback_frame_t next = {0};
    drive_feedback_t *r = &next.report;
    drive_session_id_t *id = &r->session;
    id->owner = wire[13] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
    if (!drive_rx_number(wire + 15, &id->esp_boot) ||
        !drive_rx_number(wire + 24, &id->stm_boot) ||
        !drive_rx_number(wire + 33, &id->session_id) ||
        !drive_rx_number(wire + 42, &next.request_tx))
        return false;

    next.kind = wire[51];
    if ((next.kind != 'A' && next.kind != 'E') || wire[52] != ',' || wire[57] != ',')
        return false;

    char padded[8] = {'0', '0', '0', '0'};
    memcpy(padded + 4, wire + 53, 4);
    uint32_t crc;
    if (!link44_hex(padded, &crc)) return false;
    next.request_crc = (uint16_t)crc;

    if (!drive_rx_number(wire + 58, &next.reply_seq) ||
        !link44_hex(wire + 67, &r->accepted_seq) || wire[75] != ',' ||
        !link44_hex(wire + 76, &r->applied_seq) || wire[84] != ',' ||
        !drive_rx_feedback_labels(wire + STATE_AT, frame.body_len - STATE_AT, r) ||
        (r->state == DRIVE_REPLY_NONE && next.kind != 'A'))
        return false;

    *out = next;
    return true;
}

#endif
#endif
```

## 이번 함수가 판단하는 범위

[송신 함수](../../shared/drive_feedback_wire.h#L56-L86)는 세션의 첫 전송 번호 `base`를 알고 있다. 위 수신 함수에는 한 줄만 들어오므로 `NONE` 상태는 `A`에만 허용하고, 실제 BEGIN 요청에 대한 회신인지는 이후의 요청 대조에서 확인한다. 같은 회신을 두 번 읽더라도 복원은 두 번 성공할 수 있다.

따라서 `true`만 보고 목표 기한을 갱신하거나 종료를 확정하면 안 된다. `A`를 기준으로 삼을 때도 보관한 요청과 일치해야 한다. `E`가 도착해도 직전 `A`의 시간 기준점은 유지한다. 이 함수는 제어권·출력·기한을 바꾸지 않는다.

## PC 확인 기준

[PC 검사기](check_feedback_rx.py)가 [C 검사 프로그램](feedback_rx_host.c)을 기본 C11과 짧은 enum에서 실행한다. `--guide`는 이 문서의 코드를 임시 폴더에 추출한다. 옵션이 없으면 저장한 헤더를 읽는다. `drive_end_rx.h` 입력을 기다리지 않고 검사할 수 있다.

- [기존 회신 예시와 재생 자료](check_feedback_wire.py) 1,237건을 C 송신 함수로 만든 뒤 복원한 모든 필드가 기준값과 일치해야 한다.
- 요청 CRC `0000`, 접수·적용 순번 0, 일시 정지와 종료 보고, 취소 직전 접수 130·적용 128을 구분해야 한다.
- 번호·구분자·상태·사유 오류와 잘린 줄은 거부하고 출력 구조체를 바꾸지 않아야 한다. 정상 줄을 이어서 받으면 다시 읽어야 한다.
- PC에서 저장된 자료와 모의 회신을 확인한다. 실제 UART, 회신 시간과 실물 정지는 별도 검증이 필요하다.

**다음 입력**　[⑥ 보낸 요청과 FEEDBACK 대조](feedback_match.md#새-헤더-전체)에서 대기 중인 요청의 직접 회신과 이전 요청의 상태 알림을 구분한다.

**함께 읽기**　[취소 요청 103으로 구조체·enum·포인터 따라가기](feedback_walkthrough.md)
