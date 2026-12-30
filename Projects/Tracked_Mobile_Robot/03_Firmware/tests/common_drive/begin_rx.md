# DV1 수신 ③ · BEGIN에서 세션과 좌우 PI 설정 복원하기

[새 헤더 전체](#새-헤더-전체)에서 `03_Firmware/shared/drive_begin_rx.h`를 만든다. [② SET](set_rx.md)에서 만든 숫자 읽기 함수 두 개를 재사용한다.

## BEGIN은 무엇을 정하나

처음에 **어떤 세션에서 어떤 PI 설정으로 주행할지**를 한 번 정한다. 이후 `SET`은 같은 세션에 좌우 목표를 보낸다. [송신 예시](begin.md)에서 세션 1의 시작 번호는 100이다. [앞서 본 SET](set_rx.md#이번에-복원할-값)은 전송 번호 102에 목표 2를 담았다.

```text
BEGIN,DV1,R,0000000B,00000016,00000001,00000064,00000001,G,I,150,180,100,200,150,150,180,100,200,150,250,00,AUT,AUT,B3B8
```

| 0부터 센 위치 | 입력 | 의미 |
|---|---|---|
| 10, 12, 21, 30에서 시작 | `R,0000000B,00000016,00000001` | ROS 2, ESP32 기동 11, STM32 기동 22, 세션 1 |
| 39, 48 | `00000064,00000001` | 첫 전송 번호 100, 준비 상태를 대조할 offer 1 |
| 57, 59 | `G,I` | 지면·PI. 환경은 `A` 공중 또는 `G` 지면, DV1 모드는 `I`만 허용 |
| 61~80, 81~100 | 각 `150,180,100,200,150,` | 좌우 각각 기동 15%, 유지 상한 18%, Kp 0.1, Ki 0.2, 직접 지정 FF 15% |
| 101, 105 | `250,00` | 기동 250 ms, 별도 시험 시간 제한 없음. 목표 만료 검사는 유지 |
| 108, 112 | `AUT,AUT` | 적분 음·양 한계 모두 기존 자동 설정 |
| 115~120 | `,B3B8`와 LF | 115바이트 본문의 CRC와 줄 끝 |

**왜 61 다음이 81일까?** 각 축의 숫자 세 자리와 뒤 쉼표를 합쳐 4바이트씩 다섯 번 읽는다. `drive_rx_axis()`를 왼쪽과 오른쪽에 한 번씩 호출하면 같은 검사로 서로 다른 값도 복원할 수 있다.

## 기존 코드와 변경 이유

[기존 송신 함수 23~45행](../../shared/drive_begin.h#L23-L45)은 자동 설정을 `AUT`로 쓰고 숫자를 세 자리로 보낸다. 아래는 읽기용이다.

```text
if (automatic) {
    if (value != 0U) return false;
    memcpy(out, "AUT", 4);
    return true;
}
```

- `AUT`와 `000` 모두 숫자 저장값은 0이다. `automatic`이 참이면 자동 계산, 거짓이면 직접 지정 0이다. [좌우 FF](../../shared/drive_start_config.h#L13-L20)는 각 축에서 따로 결정한다.
- [적분 한계](../../shared/drive_start_config.h#L22-L31)는 `auto_i_limits` 하나를 공유한다. `AUT,AUT`와 `000,900`은 허용하고 `AUT,900`은 거부한다. `plus_auto`는 양쪽 표시가 같은지 비교하는 임시 변수다.
- 기동 출력과 유지 상한은 각각 1~900‰다. 기동 20%와 유지 상한 15%를 함께 쓸 수 있다. 직접 지정 FF는 해당 축의 유지 상한을 넘을 수 없다. Kp와 Ki는 각각 0~300, 0~500을 1,000으로 나눈 값이다.

## 새 헤더 전체

- **역할** `drive_decode_begin()`은 세션과 시작 설정을 읽는다. `drive_rx_axis()`는 한 축의 다섯 값을 확인하고 `drive_rx_option()`은 자동과 숫자를 구분한다. 성공하면 `drive_rx_begin_t`에 시작 설정과 요청 CRC를 함께 담는다.
- **연결** PC 검사기가 LF를 포함한 원문과 길이, 결과 주소를 넘긴다. [drive_check_frame() 25~73행](../../shared/drive_wire_rx.h#L25-L73)과 [drive_rx_number()·drive_rx_decimal() 16~32행](../../shared/drive_set_rx.h#L16-L32)을 재사용한다. 이후 세션 관리 코드가 `begin`의 번호와 설정을 대조하고 회신에 `crc`를 쓴다.
- **변경** [drive_format_begin() 49~80행](../../shared/drive_begin.h#L49-L80)의 순서와 범위를 수신 측에 적용한다. [기존 drive_begin_t 12~18행](../../shared/drive_begin.h#L12-L18)를 그대로 쓰고 모든 검사를 통과한 뒤에만 `*out`을 갱신한다.
- **교체 범위** [공통 헤더 폴더](../../shared)에 새 파일 `drive_begin_rx.h`를 만들고 빈 파일 1~77행에 아래 전체를 입력한다. 기존 `drive_begin.h`, `drive_wire_rx.h`와 보드별 코드는 유지한다.

```c
#ifndef TMR_DRIVE_BEGIN_RX_H
#define TMR_DRIVE_BEGIN_RX_H

#include "drive_set_rx.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_begin_t begin;
    uint16_t crc;
} drive_rx_begin_t;

/* AUT and an explicitly configured zero have different meanings. */
static inline bool drive_rx_option(const char *p, uint16_t limit,
                                   bool *automatic, uint16_t *value)
{
    *automatic = memcmp(p, "AUT,", 4) == 0;
    if (*automatic) {
        *value = 0;
        return true;
    }
    return drive_rx_decimal(p, 3, value) && *value <= limit;
}

static inline bool drive_rx_axis(const char *p, drive_pi_axis_t *axis)
{
    return drive_rx_decimal(p, 3, &axis->launch_pm) &&
           axis->launch_pm > 0U && axis->launch_pm <= TRK_MAX &&
           drive_rx_decimal(p + 4, 3, &axis->cap_pm) &&
           axis->cap_pm > 0U && axis->cap_pm <= TRK_MAX &&
           drive_rx_decimal(p + 8, 3, &axis->kp_milli) && axis->kp_milli <= 300U &&
           drive_rx_decimal(p + 12, 3, &axis->ki_milli) && axis->ki_milli <= 500U &&
           drive_rx_option(p + 16, axis->cap_pm, &axis->ff_auto, &axis->ff_pm);
}

/* Decode only. No session change, deadline renewal or motor output. */
static inline bool drive_decode_begin(const char *wire, size_t len, drive_rx_begin_t *out)
{
    _Static_assert(DRIVE_BEGIN_BYTES == 121, "Review DV1 BEGIN offsets");
    if (!out || len != DRIVE_BEGIN_BYTES) return false;
    const drive_rx_frame_t frame = drive_check_frame(wire, len);
    if (frame.kind != DRIVE_RX_BEGIN) return false;

    drive_rx_begin_t next = {0};
    drive_begin_t *b = &next.begin;
    drive_start_config_t *cfg = &b->config;
    b->session.owner = wire[10] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
    if (!drive_rx_number(wire + 12, &b->session.esp_boot) ||
        !drive_rx_number(wire + 21, &b->session.stm_boot) ||
        !drive_rx_number(wire + 30, &b->session.session_id) ||
        !drive_rx_number(wire + 39, &b->base) || !drive_base_valid(b->base) ||
        !drive_rx_number(wire + 48, &b->offer))
        return false;

    b->surface = wire[57];
    if ((b->surface != 'A' && b->surface != 'G') || memcmp(wire + 58, ",I,", 3) != 0)
        return false;
    cfg->mode = DRIVE_MODE_PI;

    bool plus_auto;
    if (!drive_rx_axis(wire + 61, &cfg->left) ||
        !drive_rx_axis(wire + 81, &cfg->right) ||
        !drive_rx_decimal(wire + 101, 3, &cfg->boost_ms) ||
        cfg->boost_ms < 100U || cfg->boost_ms > 500U ||
        !drive_rx_decimal(wire + 105, 2, &cfg->time_limit_s) || cfg->time_limit_s > 60U ||
        !drive_rx_option(wire + 108, TRK_MAX, &cfg->auto_i_limits, &cfg->i_minus_pm) ||
        !drive_rx_option(wire + 112, TRK_MAX, &plus_auto, &cfg->i_plus_pm) ||
        cfg->auto_i_limits != plus_auto)
        return false;

    next.crc = frame.crc;
    *out = next;
    return true;
}

#endif
#endif
```

## 성공과 실패 이후

`true`면 세션과 PI 후보 설정이 복원됐다. 현재 보드 기동 번호·offer 일치, 명령권, 이미 시작된 세션 여부는 이후에 확인한다. BEGIN에는 속도 목표가 없고 이 함수는 출력과 기한을 변경하지 않는다. `false`면 호출자는 이전 결과를 새 명령으로 사용하지 않는다. 첫 목표 만료나 UART 감시도 이 함수에서 갱신하지 않는다.

## PC 확인 기준

[검사기](check_begin_rx.py)가 [C 검사 프로그램](begin_rx_host.c)을 기본 C11과 짧은 enum에서 실행한다. `--guide`는 이 문서의 BEGIN 코드, 옵션이 없으면 새 헤더의 저장본을 사용한다. 공통 수신부·SET 수신부·송신부는 양쪽 모두 저장본을 쓴다.

- 기존 세 송신 예시와 좌우 비대칭·경계 설정을 읽어 필드와 자동 플래그를 확인한다. 다시 송신했을 때 CRC와 LF까지 원문과 같아야 한다.
- 번호 0, 예약 범위 초과, 잘못된 환경·모드, 각 축의 범위 초과, 적분 자동·수동 혼용은 CRC까지 맞아도 거부한다. 실패할 때 결과가 변경되면 안 된다.
- 보드 빌드·설치, 실제 UART 지연과 주행은 이 검사에서 확인하지 않는다.

**다음 입력**　[④ END 종료 요청 복원](end_rx.md#새-헤더-전체)에서 같은 세션의 전송 번호와 종료 사유를 읽는다.
