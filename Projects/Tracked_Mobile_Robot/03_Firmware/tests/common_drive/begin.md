# 범용 주행 DV1 · BEGIN 한 줄 만들기

**이번에 입력할 곳은 [공통 헤더 폴더](../../shared)의 새 파일 `drive_begin.h` 한 곳이다.** [새 헤더 전체](#새-헤더-전체)를 입력하면 된다. 기존 헤더·ESP32·STM32 코드와 빌드 설정은 그대로 둔다.

## 예시부터 읽기

[UART 설계안](../../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md)의 예시를 만든다. 기동 번호가 11과 22인 두 보드에서 ROS 2가 세션 1로 지면 PI 주행을 요청한다고 가정한다. 예약한 첫 전송 번호는 100이고 보드 대조 번호는 1이다.

```text
BEGIN,DV1,R,0000000B,00000016,00000001,00000064,00000001,G,I,150,180,100,200,150,150,180,100,200,150,250,00,AUT,AUT,B3B8
```

| 입력 | 전송 내용 | 의미 |
|---|---|---|
| [세션](../../shared/drive_session.h#L8-L19) | `R,0000000B,00000016,00000001` | ROS 2와 양쪽 기동 번호, 세션 번호다. 브라우저면 `B`다. |
| `base`, `offer` | `00000064,00000001` | 100은 16진수로 64다. 이번 안은 BEGIN에 전송 번호 묶음의 첫 번호를 쓴다. |
| `surface`, `mode` | `G,I` | 지면과 PI다. 공중이면 `A`다. |
| [왼쪽 설정](../../shared/drive_start_config.h#L13-L20) | `150,180,100,200,150` | 기동 15%, 유지 상한 18%, Kp 0.1, Ki 0.2, FF 직접 지정 15%다. |
| 오른쪽 설정 | `150,180,100,200,150` | 같은 순서로 오른쪽 값을 따로 읽는다. |
| [양쪽 공통 설정](../../shared/drive_start_config.h#L22-L31) | `250,00,AUT,AUT` | 기동 250 ms, 시험 시간 제한 0초(별도 제한 없음), 기존 적분 한계다. |
| [CRC](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L22-L31) | `B3B8` | 앞의 115바이트로 계산한 전송 오류 검사값이다. |

이 예시에는 좌우 목표 속도가 없다. 500 CPS로 직진하려면 이후 `SET`에 `+0500,+0500`을 보낸다. 첫 유효 목표를 받기 전 출력은 0으로 유지하도록 수신부에서 처리할 예정이다.

## 기존 코드와 변경 이유

[기존 `link44_format()` 45~51행](../../shared/link44.h#L45-L51)은 전송 형식을 정하고 `snprintf()`가 만든 바이트 수를 검사한다. 아래는 읽기용이다.

```c
    int n = snprintf(out, size,
        "%s," TMR_EXCHANGE ",%08lX,%08lX,%08lX,%08lX,%08lX,%s%s%s,%08lX,%08lX\n",
        reply ? "ECHO" : name, (unsigned long)id->esp, (unsigned long)id->stm,
        (unsigned long)id->session, (unsigned long)id->base, (unsigned long)id->offer,
        id->tag, reply ? "," : "", reply ? name : "",
        (unsigned long)(id->base + index), (unsigned long)tick);
    return n > 0 && (size_t)n < size ? n : 0;
```

기존 [TRK183 설정 문자열](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L9-L20)에는 방향과 목표도 들어 있다. 이번에는 앞서 작성한 세션과 PI 설정을 묶어 시작 시점에 한 번만 보낼 수 있게 한다. TX1 함수는 계속 사용하므로 유지한다.

이번 함수는 [ESP32가 이미 예약하는 전송 번호 범위](../../esp32_wifi_link/main/bench/link44.inc#L254-L275)와 [기존 PI 허용 범위](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L54-L70)를 사용한다. 예약 자체, 제어권 확인, 같은 세션의 두 번째 BEGIN 거부, 200 ms 만료 판정은 송수신 상태를 관리하는 코드에서 맡는다. 문자열을 만드는 동안 세션과 모터 상태는 바뀌지 않는다.

## 새 헤더 전체

- **역할** `drive_format_begin()`은 `drive_begin_t`의 세션·전송 정보·PI 설정을 검사하고 CRC와 줄바꿈을 포함한 한 줄을 만든다. `drive_begin_option()`은 자동과 숫자를 구분하고 `drive_begin_axis()`는 한 축의 다섯 값을 묶는다.
- **연결** 이후 ESP32의 시작 처리에서 입력 구조체와 출력 버퍼를 넘길 예정이다. 지금은 PC 검사기만 호출한다. [기존 `link44.h`](../../shared/link44.h#L1-L20)가 TRK183 구성에서 불러오는 `trk_crc()`와 한계값을 재사용한다.
- **변경** [기존 `link44_format()` 37~51행](../../shared/link44.h#L37-L51)의 길이 검사 방식을 적용해 DV1 전용 시작 줄을 만든다. 이 단계에서는 [기존 송신 위치](../../esp32_wifi_link/main/bench/link44.inc#L631-L653)에 연결하지 않는다.
- **교체 범위** [`drive_start_config.h` 옆](../../shared)에 `drive_begin.h`를 새로 만들고 **1~88행**에 아래 블록 전체를 입력한다. 기존 파일에서 삭제하거나 교체할 행은 없다.

```c
#ifndef TMR_DRIVE_BEGIN_H
#define TMR_DRIVE_BEGIN_H

#include <stdio.h>
#include <string.h>
#include "drive_session.h"
#include "drive_start_config.h"
#include "link44.h"

#if TMR_TRACK183_ENABLED

typedef struct {
    drive_session_id_t session;
    uint32_t base;
    uint32_t offer;
    char surface;
    drive_start_config_t config;
} drive_begin_t;

enum { DRIVE_BEGIN_BYTES = 121 };
_Static_assert(DRIVE_BEGIN_BYTES + 1 <= LINK44_SIZE, "DV1 BEGIN buffer");

static inline bool drive_begin_option(char out[4], bool automatic,
                                      unsigned value, unsigned limit)
{
    if (automatic) {
        if (value != 0U) return false;
        memcpy(out, "AUT", 4);
        return true;
    }
    return value <= limit && snprintf(out, 4, "%03u", value) == 3;
}

static inline bool drive_begin_axis(char out[20], const drive_pi_axis_t *axis)
{
    char ff[4];
    if (!axis->launch_pm || axis->launch_pm > TRK_MAX ||
        !axis->cap_pm || axis->cap_pm > TRK_MAX ||
        axis->kp_milli > 300U || axis->ki_milli > 500U ||
        !drive_begin_option(ff, axis->ff_auto, axis->ff_pm, axis->cap_pm))
        return false;

    return snprintf(out, 20, "%03u,%03u,%03u,%03u,%s",
                    (unsigned)axis->launch_pm, (unsigned)axis->cap_pm,
                    (unsigned)axis->kp_milli, (unsigned)axis->ki_milli, ff) == 19;
}

/* Return wire bytes including LF, excluding NUL. Zero means do not send. */
static inline int drive_format_begin(char *out, size_t size, const drive_begin_t *begin)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    if (!begin || size <= DRIVE_BEGIN_BYTES) return 0;

    const drive_session_id_t *id = &begin->session;
    const drive_start_config_t *cfg = &begin->config;
    if ((id->owner != DRIVE_OWNER_BROWSER && id->owner != DRIVE_OWNER_ROS2) ||
        !id->esp_boot || !id->stm_boot || !id->session_id || !begin->offer ||
        !begin->base || begin->base > UINT32_MAX - (LINK44_SPAN - 1U) ||
        (begin->surface != 'A' && begin->surface != 'G') ||
        cfg->mode != DRIVE_MODE_PI || cfg->boost_ms < 100U ||
        cfg->boost_ms > 500U || cfg->time_limit_s > 60U)
        return 0;

    char left[20], right[20], minus[4], plus[4];
    if (!drive_begin_axis(left, &cfg->left) || !drive_begin_axis(right, &cfg->right) ||
        !drive_begin_option(minus, cfg->auto_i_limits, cfg->i_minus_pm, TRK_MAX) ||
        !drive_begin_option(plus, cfg->auto_i_limits, cfg->i_plus_pm, TRK_MAX))
        return 0;

    int n = snprintf(out, size,
        "BEGIN,DV1,%c,%08lX,%08lX,%08lX,%08lX,%08lX,%c,I,%s,%s,%03u,%02u,%s,%s",
        id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R',
        (unsigned long)id->esp_boot, (unsigned long)id->stm_boot,
        (unsigned long)id->session_id, (unsigned long)begin->base,
        (unsigned long)begin->offer, begin->surface, left, right,
        (unsigned)cfg->boost_ms, (unsigned)cfg->time_limit_s, minus, plus);

    if (n != DRIVE_BEGIN_BYTES - 6 ||
        snprintf(out + n, size - (size_t)n, ",%04X\n", trk_crc(out, (unsigned)n)) != 6) {
        out[0] = '\0';
        return 0;
    }
    return DRIVE_BEGIN_BYTES;
}

#endif
#endif
```

## 함수에서 눈여겨볼 부분

1. `drive_begin_option()`은 자동 설정을 `AUT`로, 직접 입력한 0을 `000`으로 쓴다. 자동을 선택하면 대응하는 수동 입력은 [기존 설정 규칙](start_config.md#값을-읽는-법)에 따라 0으로 둔다. 숫자 세 자리와 문자열 끝 `\0`까지 네 칸이 필요하다.
2. `drive_begin_axis()`는 한 축에서 3자리 값 5개와 쉼표 4개를 합쳐 19바이트를 만든다. 이번 안에서는 두 축의 PI 설정을 모두 준비하고 한쪽 정지는 SET에서 표현한다. 양쪽 기동 듀티와 유지 상한은 각각 1~900‰다. 직접 지정 FF는 해당 축의 유지 상한 이하다. Kp·Ki는 1,000배 정수로 각각 0~300, 0~500이다.
3. `drive_format_begin()`은 세션 식별자와 환경, [공통 기동 시간 100~500 ms와 시험 제한 0~60초](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L98-L109)를 검사한다. 마지막 전송 번호인 `base + 4095`를 DISARM에 남길 수 있어야 한다. 실제로 예약된 번호인지와 offer가 유효한지는 연결할 때 대조한다.
4. `snprintf()`는 버퍼 끝의 `\0`을 제외한 길이를 돌려준다. 본문 115바이트 뒤에 쉼표 1개, CRC 4자리, LF 1개를 덧붙여 **121**을 반환한다. 메모리에는 `\0`까지 최소 122바이트가 필요하다. 버퍼가 작거나 값이 잘못되면 0을 반환한다. 쓸 공간이 있으면 첫 문자를 `\0`으로 지워 직전 줄의 재사용을 막는다. 호출부는 반환값이 0일 때 전송하지 않아야 한다.

## 확인 범위

[PC 검사기](check_begin.py)가 [C 예제](begin_host.c)를 임시 폴더에서 컴파일한다. `--guide`를 주면 위 블록을 추출하고, 옵션을 빼면 사용자 저장본을 읽는다. TRK183 설정을 켠 PC용 C11 기본 빌드와 `-fshort-enums`에서 같은 3개 메시지가 나와야 한다. 자동 FF와 직접 0, 서로 다른 좌우 설정, 번호·설정 범위, 버퍼 크기 0~128과 CRC를 대조한다.

이 단계에서 두 보드 빌드·설치·실제 UART 전송은 없다. 사용자가 입력한 헤더를 확인한 뒤 다음 주제로 넘어간다.
