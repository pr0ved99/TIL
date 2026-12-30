# DV1 수신 ④ · END에서 종료할 세션과 사유 읽기

[새 헤더 전체](#새-헤더-전체)를 `03_Firmware/shared/drive_end_rx.h` 한 파일에 입력한다. [③ BEGIN](begin_rx.md)은 시작 설정을, [② SET](set_rx.md)은 좌우 목표를, 이번 END는 **어떤 세션을 왜 끝내려는지**를 전달한다.

## 취소 한 줄 따라가기

[송신 예시](end.md#속도-0과-종료의-차이)에서 ROS 2가 목표 2까지 보낸 뒤 취소했다. 맨 끝 LF를 포함해 58바이트다.

```text
END,DV1,R,0000000B,00000016,00000001,00000067,CANCEL,10E7
```

| 0부터 센 위치 | 원문 | 복원한 값 |
|---|---|---|
| 8 | `R` | ROS 2. 브라우저는 `B` |
| 10~17, 19~26, 28~35 | `0000000B,00000016,00000001` | ESP32 기동 11, STM32 기동 22, 세션 1 |
| 37~44 | `00000067` | UART 전송 번호 103. 마지막 목표 순번 2는 END에 들어 있지 않다. |
| 45 | `,` | `drive_rx_number()`가 전송 번호 끝에서 확인하는 쉼표 |
| 46~51 | `CANCEL` | 종료 요청 사유 `DRIVE_END_CANCEL` |
| 52~57 | `,10E7`와 LF | 요청 CRC `0x10E7`. 회신에서 이 요청을 식별할 때 쓴다. |

**왜 `REASON_AT`은 46일까?** `END,DV1,R,`가 10바이트다. 이어지는 번호 네 개는 쉼표까지 각각 9바이트라서 첫 사유 글자가 `10 + 4 × 9 = 46`에 온다. 공통 검사에서 얻은 본문 길이 52에서 46을 빼면 `CANCEL` 여섯 글자가 남는다.

| 사유 | 의미 | 사유 길이 | LF 포함 전체 길이 |
|---|---|---:|---:|
| `CANCEL` | 주행 취소 | 6 | 58 |
| `RELEASE` | 조작 해제 | 7 | 59 |
| `COMPLETE` | 주행 완료 | 8 | 60 |
| `SOURCE_LOST` | 명령 출처와의 연결 유실 | 11 | 63 |

## 기존 코드와 변경 이유

기존 [drive_end_request_t 21~24행](../../shared/drive_feedback.h#L21-L24)에는 세션과 사유가 있다. 아래는 읽기용이다.

```text
typedef struct {
    drive_session_id_t session;
    drive_end_reason_t reason;
} drive_end_request_t;
```

수신 결과에는 위 구조체에 전송 번호와 CRC를 붙인다. [송신 함수 13~22행](../../shared/drive_end.h#L13-L22)이 쓰는 사유 이름을 그대로 가져온다. [종료 사유 enum 8~19행](../../shared/drive_feedback.h#L8-L19)에는 STM32 내부에서 판단하는 `TIME_LIMIT` 등도 들어 있어 숫자 범위로 허용하면 안 된다.

예를 들어 `CANCELX`는 `CANCEL`과 앞 여섯 글자가 같고 총 길이도 59바이트라 공통 검사를 통과할 수 있다. 이름의 길이까지 비교해야 이 요청을 거부할 수 있다. `strlen()`은 송신부의 고정 문자열에만 사용하고, NUL이 없는 수신 원문은 `memcmp()`로 지정한 길이만 읽는다.

## 새 헤더 전체

- **역할** `drive_decode_end()`가 END 한 줄을 읽어 세션·종료 사유·전송 번호·요청 CRC를 `drive_rx_end_t`에 담는다.
- **연결** PC 검사기가 원문 주소·LF 포함 길이·결과 주소를 넘긴다. [drive_check_frame() 25~73행](../../shared/drive_wire_rx.h#L25-L73)과 [drive_rx_number() 17~20행](../../shared/drive_set_rx.h#L17-L20)을 사용한다. 이후 세션 관리 코드가 세션과 번호를 대조할 예정이다.
- **변경** [drive_format_end() 25~45행](../../shared/drive_end.h#L25-L45)이 보낸 네 가지 요청만 정확한 길이와 이름으로 구분한다. 모든 검사가 끝나면 `*out`을 한 번 갱신한다. 실패하면 `false`를 반환하고 이전 결과는 그대로 둔다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 `drive_end_rx.h`를 새로 만들고 빈 파일 1~48행에 아래 전체를 입력한다. 기존 `drive_end.h`, `drive_feedback.h`와 나머지 송수신 코드는 유지한다.

```c
#ifndef TMR_DRIVE_END_RX_H
#define TMR_DRIVE_END_RX_H

#include "drive_set_rx.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_end_request_t request;
    uint32_t tx;
    uint16_t crc;
} drive_rx_end_t;

/* Decode one END request. Session checks and output handling stay with the caller. */
static inline bool drive_decode_end(const char *wire, size_t len, drive_rx_end_t *out)
{
    enum { REASON_AT = 46 };
    static const drive_end_reason_t reasons[] = {
        DRIVE_END_RELEASE, DRIVE_END_CANCEL, DRIVE_END_COMPLETE, DRIVE_END_SOURCE_LOST
    };
    if (!out) return false;
    const drive_rx_frame_t frame = drive_check_frame(wire, len);
    if (frame.kind != DRIVE_RX_END || frame.body_len <= REASON_AT) return false;

    drive_rx_end_t next = {0};
    drive_session_id_t *id = &next.request.session;
    id->owner = wire[8] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
    if (!drive_rx_number(wire + 10, &id->esp_boot) ||
        !drive_rx_number(wire + 19, &id->stm_boot) ||
        !drive_rx_number(wire + 28, &id->session_id) ||
        !drive_rx_number(wire + 37, &next.tx))
        return false;

    const size_t n = frame.body_len - REASON_AT;
    for (size_t i = 0; i < sizeof reasons / sizeof reasons[0]; ++i) {
        const char *name = drive_end_request_name(reasons[i]);
        if (name && strlen(name) == n && memcmp(wire + REASON_AT, name, n) == 0) {
            next.request.reason = reasons[i];
            next.crc = frame.crc;
            *out = next;
            return true;
        }
    }
    return false;
}

#endif
#endif
```

## 종료 요청 이후

`SET(+0000,+0000)`은 같은 세션에서 일시 정지를 요청한다. 유효한 `END`를 처리할 때는 세션을 닫고 이후 옛 목표가 도착해도 재출발하지 않아야 한다. 이 함수의 `true`는 원문을 복원했다는 뜻이다. 실제 세션 대조, 출력 차단, 적분과 대기 목표 삭제는 아직 연결하지 않았다. `false`면 이전 결과를 새 명령으로 처리하거나 기한을 연장하지 않는다.

[PC 검사](check_end_rx.py)의 [취소 예시](end_rx_host.c)에서는 마지막 접수 목표 2, 적용 목표 1을 가정한다. 요청 번호 103과 CRC `10E7`을 두 회신에 유지한다.

1. 출력 차단을 가정한 `OUTPUT_OFF`의 회신 CRC는 `B62D`다. [drive_end_stop_reported()](../../shared/drive_feedback.h#L42-L50)는 아직 거짓이다.
2. 이후 정지 증거가 들어왔다고 가정한 `STOPPED`의 회신 CRC는 `9121`이다. 이때 같은 세션의 종료 보고로 판정한다.

## PC 확인 기준

`check_end_rx.py --guide`는 이 문서의 C 코드만 임시 폴더에서 검사한다. 옵션이 없으면 저장한 `drive_end_rx.h`를 사용한다.

- 기존 네 사유와 두 제어 주체, 첫 SET 전 취소와 마지막 일반 전송 번호를 포함한 송신 예시 10건이 필드와 CRC까지 일치해야 한다.
- 잘못된 번호·구분자·사유·CRC와 잘린 줄은 거부하고 출력 구조체를 바꾸지 않아야 한다. 잘못된 한 줄 다음에 오는 정상 요청도 읽어야 한다.
- 위 두 회신은 PC에서 만든 예시다. 보드의 실제 UART·제어권 회수·정지 동작은 별도 검증이 필요하다.

**다음 입력**　[⑤ FEEDBACK 수신부](feedback_rx.md#새-헤더-전체)에서 위 두 회신을 읽고 출력 차단과 정지 확인을 구분한다.
