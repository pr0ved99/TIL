# C-48 · 공중에서 한쪽 궤도만 전진시키는 시험

> 아래 `duty_page.inc` 행 번호는 당시 교체 코드를 복원하는 데 쓰인다. 지금은 [화면 선택기](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L8)에서 분기한다. [C-48 화면](../../esp32_wifi_link/main/ui/air48.inc#L1-L16)

**이 문서의 코드와 행 번호는 C-48 설치판을 다룬다.** [C-54 실측](../../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c54/README.md) 이후의 STM32 변경은 [C-55 함수별 안내서](../air_adc_c55/README.md)에서 확인한다. 이 문서의 교체 코드는 `950eb31a` 시점과 대조한다.

PC 검사에 이어 [두 보드 설치와 USB 단독 확인](../../../assets/logs/pcb_design/2026-12-22_first_board/air_drive_c48/README.md)을 마쳤다. [C-50](../../../docs/verification/66_RevA3_C50_2026-12-26_ko.md)에서 모터 B+선을 체결했다. [C-51](../../../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/README.md)에서는 리셋 없이 K1만 전환해 잠금 유지와 무입력 정지를 확인한 뒤 전원을 분리했다. [C-52](../../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/README.md)에서 전진 준비가 차단됐다. 보드 일치와 STM32의 대기 상태는 별도로 확인한다. 실제 구동은 아직 시험하지 않았다.

**이 로봇의 ESP32 버튼**　HG-ESP32-S3-DevKitC-1의 안테나가 위, USB가 아래일 때 **왼쪽 `BOOT` 표기가 실제 리셋(EN)**이다. 오른쪽 `RESET` 표기는 GPIO0만 0 V로 내렸고 EN과 송신은 유지됐다. [검증 27 §4](../../../docs/verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md#L58-L68)의 실측을 기준으로 안내한다. 모터 전원이 들어온 상태에서는 리셋하지 않는다.

## 무엇을 검증하는가

C-47에서 확인한 것은 명령 전달과 정지 회신이다. C-48에서는 STM32가 센서를 읽는 동안 선택한 쪽에만 일정한 PWM을 내고, 반대쪽에서 움직임이 감지되거나 명령이 끊기면 출력을 끄도록 구현했다. 좌우를 독립적으로 비교하려고 [C-40의 시험 조건](../air_sensor_c40/air_policy.py)을 따랐다. 이번 수치로 지면 기동 듀티나 좌우 정밀 보정값을 정하지 않는다.

| 항목 | C-47 기본 빌드 | C-48 공중 시험 빌드 |
|---|---|---|
| 공통 매크로 `TMR_AIR48_ENABLED` | 0 또는 미지정 | 두 보드 모두 1 |
| 상대 식별 / 시험 표식 | `SENSOR` / `DS1` | `AIR048` / `AS1` |
| 입력 | 저전압에서 버튼으로 통신 확인 | 공중 고정 확인, 좌우 한쪽 선택, 준비 후 새 W 입력 유지 |
| STM32 출력 | 구동 차단 | 선택한 쪽만 90‰(9%) 전진, 최대 설정 시간 5초 |
| 종료 | 45회 교환 또는 중단 뒤 정지 확인 | 감속과 정지 확인 또는 중단 뒤 정지 확인 |

### 빌드에서 구분할 점

[공통 헤더](../../shared/air48.h#L4-L10)의 기본값은 0이다. **매크로 지정 없이 새로 컴파일하면 C-47 경로를 사용한다.** 기존 빌드 디렉터리에는 이전 옵션과 산출물이 남을 수 있으므로 실제 컴파일 인자와 ELF를 확인한다. C-48 빌드는 STM32와 ESP32의 C 전처리기에 각각 `TMR_AIR48_ENABLED=1`을 정의한다. 컴파일러 인자 표기는 `-DTMR_AIR48_ENABLED=1`이다. STM32의 main.c와 uart_mvp_protocol.c 두 파일 모두, ESP32의 wifi_link_main.c에 같은 값이 적용돼야 한다. 소스의 기본값과 기존 시험 옵션은 그대로 둔다. `.inc`는 포함한 파일의 일부로 컴파일한다.

양쪽 빌드가 서로 다르면 상대 확인에 실패한다. `TMR_C41_SENSOR_ONLY`는 기존 범용 구동 요청을 막는 데 계속 사용한다. `drive=true`는 공중 시험 기능이 포함됐다는 표시다. 실제 출력은 좌우 PWM과 TIM4 비교값으로 확인한다. 브라우저에서 프로필을 변경할 수 없다.

12월 24일에는 두 보드에 임시 빌드 옵션을 적용해 사용자 빌드와 설치를 마쳤다. ELF와 ESP32 BIN에서 AIR048과 AS1을 확인했다. 이후 프로젝트의 임시 옵션은 제거했다. 설치한 펌웨어는 C-48이다.

### S0를 해제해도 준비가 잠기는 경우

[PC 재현 검사](test_c48.py)에서 S0 입력을 해제해도 STM32의 `ESTOP_LATCHED`가 남았다. [STM32 일반 명령 처리](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2367-L2373)는 AS1에서 일반 `ESTOP_RESET`을 거부한다. 기존 방식대로 B2로 STM32만 재기동할 때 [ESP32의 상대 확인](../../esp32_wifi_link/main/wifi_link_main.c#L2471-L2498)은 바뀐 기동 번호를, [상태 수신](../../esp32_wifi_link/main/wifi_link_main.c#L2594-L2602)은 되돌아간 보드 시각을 각각 감지할 수 있다. 두 경우 모두 `RESTART`로 진행을 막는다. 이전 세션과 번호는 재사용하지 않는다.

[C-49a USB 재기동 실측](../../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49a/README.md)에서 S0 잠금과 저전압을 유지한 채 STM32 B2 뒤 `RESTART`, ESP32 재기동 뒤 새 `MATCH`와 준비 잠금을 확인했다. [PC 재현](test_recovery.py)에서는 이전 기동 번호의 요청을 거부했다. [C-49b 전단 단독 실측](../../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/README.md)에서 S0 입력을 해제해도 잠금이 유지됐고, STM32 B2 뒤 ESP32를 재기동하자 `MATCH · DISARMED · J7_ONLY`가 71건 연속 확인됐다. S0 재잠금 신호도 복귀했다. 이때 모터 B+선은 분리했고 실제 구동 조건은 검증하지 않았다.

## 입력부터 종료까지

1. STM32가 기동 번호를 보내면 ESP32가 일치하는 프로필로 회신한다. 정지한 `DISARMED`, 유효한 엔코더, 양쪽 전압과 신선한 보고가 필요하다. 공중 고정 여부는 작업자가 확인한다. 센서가 차체 위치를 판정하지 않는다.
2. 화면의 준비 유효 시간은 5초다. 이미 누른 W, 자동 반복 또는 합성 키 이벤트로 시작하지 않는다. ESP32는 새 선택 번호를 한 번만 소비한다. 좌우 태그는 [공통 모터 계획](../../shared/motor_bench.h)에서 해석한다. 두 궤도 동시 구동, 후진과 임의 듀티는 선택할 수 없다.
3. `SEL → ARM → ZERO → START`를 순서대로 확인한다. STM32는 ARM 이후의 새 엔코더 표본을 기다리고 ZERO에서 출력 0으로 방향을 준비한다. START부터 400ms 동안 정지한 채 KEEP을 받는다. 수신 큐나 미완성 메시지가 남으면 첫 출력을 취소한다.
4. STM32가 PWM을 한 번 적용하고 5초가 지난 첫 검사에서 0으로 내린다. 매 명령의 시간 연장을 5초 구동 시간에 더하지 않는다. 일반 KEEP 전송 간격은 120ms 이상이며 220ms에 이르면 ESP32가 중단한다. STM32는 직전 유효 명령 이후 300ms부터 만료로 처리한다.
5. 관성으로 움직인 시간은 출력 시간과 따로 본다. STM32는 속도 0과 카운트 불변이 200ms 이어지면 REST를 제안한다. ESP32가 REST를 회신하고 400ms 이상 정지가 이어지면 STM32가 DONE을 보낸다. 정지 확인 도중 다시 움직이거나 확인이 늦으면 중단한다.
6. ESP32가 독립적으로 `DISARM`을 보내고 해당 번호의 ACK, 이어서 100ms 간격의 정지 보고 두 건을 확인한다. 좌우 PWM과 속도가 0이며 카운트가 같아야 한다. 정상 완료에는 DONE까지 필요하다. 중단 경로도 정지 확인을 거친다. ACK 또는 표본이 빠지면 화면에 **정지 미확인**을 남긴다. 화면을 새로고침해도 한 기동에서 다시 선택할 수 없다.

## 조건을 잃으면 어떻게 멈추는가

| 감시 주체 | 중단 근거와 동작 |
|---|---|
| 브라우저 | W 해제, Space, 중단 버튼, 창 이탈, 탭 숨김, 상태 200ms 또는 응답 150ms 지연 시 유지 요청을 끝내고 RELEASE를 시도한다. 연결을 잃으면 확인할 수 없는 상태를 표시한다. |
| ESP32 | 대기열 50ms, UART 회신 150ms, 사용자 유지 200ms, TEL 250ms와 K1 300ms를 검사한다. START 회신 후 8초와 교환 96건은 추가 제한이다. 중단 시 취소와 DISARM을 담당한다. |
| STM32 통신·전원 | S0 입력·래치, UART 오류 또는 유실 증가, 시각·순번 오류, 기한 만료, USB 송신 오류 누계 증가에서 중단한다. K1은 BOTH_HIGH, J7·J8 각각 10~16V, 두 값 차이 0.10V 이내이고 시험 중 연속된 100ms 보고여야 한다. |
| STM32 취득 | ADC/DMA 오류와 덮어쓰기, 300ms 이상 오래된 자이로, J3~J6 중 100ms 평균이 16카운트 이하 또는 4,079 이상이면 중단한다. 20ms를 넘는 검사 공백과 오래된 엔코더도 거부한다. |
| STM32 구동 | 반대편 움직임, 역방향, 1,000 CPS 이상, 누적 5,000카운트 이상, 500ms 안에 연속 두 속도 구간에서 기동 미확인, 기동 뒤 속도 0, PWM 불일치에서 정지한다. 대기 중 출력 불일치는 0으로 내리고 재기동 전까지 시험을 막는다. |

이 검사는 메인 루프와 통신이 실행되는 조건에서 동작한다. 명령 만료 시각은 궤도가 물리적으로 멈추는 시각을 보장하지 않는다. TIM4 읽기는 MCU 레지스터 대조다. 실제 단자와 회전 방향은 실물에서 따로 확인한다. 송신 오류 감시만으로 PC에 도착한 USB 기록의 누락을 모두 찾을 수 없다. J3~J6 검사는 ADC 범위 점검이며 과전류·과열 차단이나 센서 정확도 검증은 이번 범위에 포함되지 않는다.

## 함수별로 읽는 순서

| STM32 함수 | 입력과 결정 |
|---|---|
| `air48_encoder_time` | 카운트 발행 시각과 양쪽 속도 구간 끝을 보관한다. |
| `air48_preempt` | S0를 먼저 적용하고 시험 밖에서 남은 출력을 제거한다. |
| `air48_capture` · `air48_pwm` | IMU, ADC와 DMA 상태를 확인하고 명령 듀티를 TIM4 비교값으로 환산해 대조한다. |
| `link44_request` | 일회용 번호와 직전 회신 시각을 확인하고 다음 단계의 ECHO를 만든다. |
| `air48_start` | 수신 처리 뒤 정지 기간과 유지 요청을 다시 확인하고 선택한 쪽을 구동한다. |
| `air48_guard` | 재검사마다 상대, 센서, 반대쪽 카운트, 속도, 출력과 정지 조건을 평가한다. |
| `link44_poll` | 실패를 전달하고 구동 시간이 끝나면 양쪽을 0으로 내린 뒤 감속 감시로 옮긴다. |
| `link44_end` · `air48_trip` | 중단과 완료를 구분해 출력을 끄고 ARM 관련 값을 폐기한다. |
| `air48_log` | 종료 시각과 사유를 진단 UART에 한 번 제공한다. |

| 브라우저 함수 | 입력과 결정 |
|---|---|
| `ready` · `draw` | 최신 발행값, 기동·세션 번호, 선택과 공중 확인란으로 준비 버튼을 제어한다. |
| `arm.onclick` · `start` · `send` | 준비할 때 대상과 세션을 고정하고 새 W 입력과 유효한 번호가 모두 있어야 요청을 전송한다. |
| `tick` · `cancel` · `lost` | 키와 창 상태 또는 기한을 잃으면 갱신을 멈춘다. 중단 표시와 정지 확인을 구분한다. |
| `ws.onmessage` | 상대 세션과 ACK를 대조한다. 유지 요청은 유효한 새 번호에서만 보낸다. 마지막 정지 근거의 시간 간격과 실제 보고값을 확인한다. |
| `note` · `finish` · `save.onclick` | 요청과 상태 이력을 저장하고 종료 뒤 JSON 저장 버튼을 연다. |

## 기록 해석과 PC 통과 기준

- [모니터](../../../04_PC_Serial_Control/tools/monitor_c46.py)는 USB에서 `AIR48,base=…,tag=…,phase=…,on=…,off=…,end=…,reason=…`를 읽는다. 시간은 STM32 기동 기준 ms다. phase 1~7은 차례로 선택, ARM, ZERO, 출력 전 대기, 구동, 감속, DONE이다. 출력 전에 중단하면 on과 off가 0일 수 있다. `done` 한 줄만으로 브라우저의 정지 확인을 판정하지 않는다.
- J3·J4는 센서 입력 V, J5·J6은 1초 집계 온도다. AS1에서는 격리된 무전류 기준을 새로 만들지 않는다. 따라서 전류 환산값이 비어 있더라도 0A로 읽으면 안 된다. PC는 보고된 PWM, CPS, 카운트와 전압·자이로를 기록한다.
- [시험 코드](test_c48.py)가 [PC 측 STM32 실행부](stm.c)와 ESP32 처리기를 연결한다. 카운트 변화, 시각, 레지스터와 전송은 모의 입력이다. 실제 Chrome에서 W, 키 해제, Space와 창 이탈을 검사한다. 출력은 좌우별로 한쪽만 90‰, 반대편은 0, 모의 시각 차이는 5,000ms여야 한다.
- 중단 시 두 명령 출력이 0이어야 한다. 회신이 빠지거나 정지 표본 시각이 잘못되면 성공으로 표시할 수 없다. 이전 빌드와의 혼용, 잘못된 태그, 명령 재사용도 거부해야 한다. 이 검사는 보드의 실행 시간, 부하 전류와 전기적 차단을 검증하지 않는다.
- [검사기](check.py)는 `597f7d5c`의 원문에 각 파일의 블록을 아래 행부터 적용한다. 제목은 수정 전 행 번호, 링크는 수정 후 위치다. 새 파일의 1~1행은 빈 파일을 뜻한다. 줄바꿈 형식을 통일해 재구성 결과와 작업 트리 16개 파일을 대조한다. 프로젝트 폴더에서 다음 명령을 사용한다.

```sh
python3 -B 03_Firmware/tests/air_drive_c48/check.py --guide-only
python3 -B 03_Firmware/tests/air_drive_c48/check.py
```

## 1. [air48.h 1~1행](../../shared/air48.h#L1-L33) · air48_voltage() · 빌드 선택

**역할**　양쪽 펌웨어가 사용할 프로필과 전압 허용 범위를 하나로 정의한다.

**연결**　빌드 정의가 통신 이름과 웹 요청 이름을 정한다. STM32와 ESP32는 같은 함수에 J7과 J8의 µV 값을 넣는다.

**변경**　기본값 0은 C-47을 유지한다. 값 1에만 공중 시험을 포함한다. 두 입력 모두 범위 안에 들어오고 서로 가까워야 한다.

**교체 범위**　새 파일 기준 1~1행의 빈 파일 전체를 아래 내용으로 작성한다.

```c
#ifndef TMR_AIR48_H
#define TMR_AIR48_H

/* Explicit build option. No browser, UART command or persisted setting can enable it. */
#ifndef TMR_AIR48_ENABLED
#define TMR_AIR48_ENABLED 0
#endif
#if TMR_AIR48_ENABLED != 0 && TMR_AIR48_ENABLED != 1
#error "Invalid AS1 build selection"
#endif

#if TMR_AIR48_ENABLED
#define TMR_PAIR_NAME "AIR048"
#define TMR_EXCHANGE "AS1"
#define TMR_SELECT "BV,AS1_W"
#define TMR_HOLD "BV,AS1_HOLD"
#define TMR_PAIR_DRIVE "true"
#else
#define TMR_PAIR_NAME "SENSOR"
#define TMR_EXCHANGE "DS1"
#define TMR_SELECT "BV,LINK"
#define TMR_HOLD "BV,HOLD"
#define TMR_PAIR_DRIVE "false"
#endif

#include <stdbool.h>
#include <stdint.h>
static inline bool air48_voltage(uint32_t a, uint32_t b)
{
    return a >= 10000000U && a <= 16000000U && b >= 10000000U && b <= 16000000U &&
        (a > b ? a - b : b - a) <= 100000U;
}
#endif
```

## 2. [sensor_pair.h 1~43행](../../shared/sensor_pair.h#L1-L44) · sensor41_write() · sensor41_read()

**역할**　두 보드가 기동 번호와 현재 상대를 확인하는 41 메시지를 만들고 파싱한다.

**연결**　STM32가 S41을 제안하고 ESP32가 E41을 돌려준다. 수신측은 고정 길이와 이름을 대조한 뒤 번호를 읽는다.

**변경**　6글자 이름을 빌드에 맞춰 선택해 한 보드만 교체한 상태에서는 상대 확인이 성립하지 않게 한다.

**교체 범위**　수정 전 597f7d5c 기준 1~43행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#ifndef TMR_SENSOR_PAIR_H
#define TMR_SENSOR_PAIR_H
#include "air48.h"
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { SENSOR41_LEN = 46, SENSOR41_PERIOD = 200, SENSOR41_WAIT = 150,
       SENSOR41_ECHO = 300, SENSOR41_EXPIRY = 500 };

typedef struct {
    uint32_t stm, ms, esp, round;
} sensor41_t;

static inline int sensor41_write(char *out, size_t size, char from, sensor41_t m)
{
    int n = snprintf(out, size, "%c41," TMR_PAIR_NAME ",%08lX,%08lX,%08lX,%08lX\n",
                     from, (unsigned long)m.stm, (unsigned long)m.ms,
                     (unsigned long)m.esp, (unsigned long)m.round);
    return n == SENSOR41_LEN + 1 && (size_t)n < size ? n : 0;
}

static inline bool sensor41_read(const char *line, size_t len, char from, sensor41_t *out)
{
    if (len != SENSOR41_LEN || line[0] != from || memcmp(line + 1, "41," TMR_PAIR_NAME ",", 10))
        return false;
    uint32_t v[4] = {0};
    size_t at = 11;
    for (unsigned i = 0; i < 4; ++i) {
        if (i && line[at++] != ',') return false;
        for (unsigned j = 0; j < 8; ++j) {
            unsigned c = (unsigned char)line[at++];
            if (c >= '0' && c <= '9') c -= '0';
            else if (c >= 'A' && c <= 'F') c = c - 'A' + 10U;
            else return false;
            v[i] = v[i] * 16U + c;
        }
    }
    if (!v[0] || (!v[2] != !v[3]) || (from == 'E' && !v[2])) return false;
    *out = (sensor41_t){v[0], v[1], v[2], v[3]};
    return true;
}
#endif
```

## 3. [link44.h 1~61행](../../shared/link44.h#L1-L80) · link44_tag() · link44_format() · link44_line() · air48_match() · link44_match()

**역할**　시험 요청과 회신을 같은 필드 순서로 생성하고 수신 원문을 바이트 단위로 검사한다.

**연결**　양쪽 UART 처리기가 기동 번호, 세션, 시작 번호, 제안 번호, 태그, 순번과 시각을 넘긴다. 수신측은 같은 문자열을 만들어 대조한다.

**변경**　AS1에서만 REST와 DONE을 허용한다. KEEP 개수는 96건 미만의 인덱스로 제한한다. DS1은 기존 45건을 유지한다.

**교체 범위**　수정 전 597f7d5c 기준 1~61행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#ifndef TMR_LINK44_H
#define TMR_LINK44_H
#include "air48.h"

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* DS1 is an output-inhibited line protocol. Never pass a label to motor dispatch.
 * Only these two C-43 vectors are identifiers, never PWM setpoints. */
enum { LINK44_SIZE = 96, LINK44_COUNT = TMR_AIR48_ENABLED ? 96 : 45, LINK44_LEASE = 300, LINK44_SPAN = 4096 };
typedef struct {
    uint32_t esp, stm, session, base, offer;
    char tag[15];
} link44_id_t;

static inline bool link44_tag(const char *tag)
{
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
}

static inline int link44_format(const char *action, char *out, size_t size, const link44_id_t *id,
                              unsigned index, uint32_t tick, bool reply)
{
    static const char *const names[] = {"SEL", "ARM", "ZERO", "START", "KEEP"};
    if (!id->esp || !id->stm || !id->session || !id->offer || !id->base ||
        id->base > UINT32_MAX - (LINK44_SPAN - 1U) || index >= LINK44_COUNT ||
        !link44_tag(id->tag)) return 0;
    const char *name = action ? action : names[index < 4U ? index : 4U];
    int n = snprintf(out, size,
        "%s," TMR_EXCHANGE ",%08lX,%08lX,%08lX,%08lX,%08lX,%s%s%s,%08lX,%08lX\n",
        reply ? "ECHO" : name, (unsigned long)id->esp, (unsigned long)id->stm,
        (unsigned long)id->session, (unsigned long)id->base, (unsigned long)id->offer,
        id->tag, reply ? "," : "", reply ? name : "",
        (unsigned long)(id->base + index), (unsigned long)tick);
    return n > 0 && (size_t)n < size ? n : 0;
}

static inline int link44_line(char *out, size_t size, const link44_id_t *id,
                              unsigned index, uint32_t tick, bool reply)
{
    return link44_format(NULL, out, size, id, index, tick, reply);
}

#if TMR_AIR48_ENABLED
/* REST is offered only after coast. Confirm it on the next request.
 * DONE must be followed by the independent DISARM exchange. */
static inline bool air48_match(const char *action, const char *line, size_t len,
                               const link44_id_t *id, unsigned index, uint32_t tick, bool reply)
{
    char expected[LINK44_SIZE];
    int n = link44_format(action, expected, sizeof expected, id, index, tick, reply);
    return n > 0 && len == (size_t)n - 1U && !memcmp(line, expected, len);
}
#endif

static inline bool link44_hex(const char *p, uint32_t *out)
{
    uint32_t v = 0;
    for (unsigned i = 0; i < 8; ++i) {
        unsigned c = (unsigned char)p[i];
        if (c >= '0' && c <= '9') c -= '0';
        else if (c >= 'A' && c <= 'F') c = c - 'A' + 10U;
        else return false;
        v = (v << 4) | c;
    }
    *out = v;
    return true;
}

/* Both UART line parsers have already consumed LF. Compare all bytes, even NUL. */
static inline bool link44_match(const char *line, size_t len, const link44_id_t *id,
                                unsigned index, uint32_t tick, bool reply)
{
    char expected[LINK44_SIZE];
    int n = link44_line(expected, sizeof expected, id, index, tick, reply);
    return n > 0 && len == (size_t)n - 1U && !memcmp(line, expected, len);
}
#endif
```

## 4. [air48_port.h 1~1행](../../stm32_uart_mvp/Core/Src/air48_port.h#L1-L11) · air48_capture() 등 모듈 간 선언

**역할**　메인 루프가 가진 센서·타이머와 UART 처리기가 가진 시험 상태 사이의 호출 경계를 정한다.

**연결**　main.c와 uart_mvp_protocol.c가 필요한 함수 선언만 공유한다. 센서 원본과 시험 상태는 각 파일 내부에 둔다.

**변경**　새 소스 파일을 따로 빌드 목록에 추가하지 않아도 양쪽에서 함수 인자와 반환형을 검사한다.

**교체 범위**　새 파일 기준 1~1행의 빈 파일 전체를 아래 내용으로 작성한다.

```c
#ifndef TMR_AIR48_PORT_H
#define TMR_AIR48_PORT_H
#include <stdbool.h>
#include <stdint.h>
bool air48_capture(uint32_t now, uint32_t seq, uint32_t *usb_errors);
bool air48_pwm(unsigned left, unsigned right);
void air48_encoder_time(uint32_t ms, uint32_t left_ms, uint32_t right_ms);
int air48_log(char *dst, unsigned size);
void air48_preempt(void);
void air48_trip(const char *reason);
#endif
```

## 5. [air48.inc 1~1행](https://github.com/pr0ved99/TIL/blob/e60d9b2fc2d876564e7f4670430fc1d45fa31e2a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L1-L273) · link44_request() · air48_guard() · air48_start() · link44_poll() · air48_trip()

**역할**　공중 시험 한 건의 선택, 준비, 출력, 감속, 정지와 실패를 관리한다. 각 함수의 판단은 앞의 표에 정리했다.

**연결**　uart_mvp_protocol.c가 전용 경로에서 이 파일을 포함한다. main.c의 표본과 직전 ECHO 시각을 받아 motor_output과 USB 기록에 전달한다.

**변경**　선택 직후 PWM을 쓰지 않는다. 정지 상태와 새 엔코더 표본을 확인한 뒤 한쪽에 한 번만 출력한다. 조건을 잃으면 출력과 유효한 세션을 함께 해제한다.

**교체 범위**　새 파일 기준 1~1행의 빈 파일 전체를 아래 내용으로 작성한다.

```c
/* AS1 belongs to the main-loop UART task. Use the DS1 ticket storage and
 * scheduler only. Never route a motion request through the legacy parser. */
#include "../../../shared/motor_bench.h"
enum { A48_IDLE, A48_SEL, A48_ARM, A48_ZERO, A48_REST, A48_RUN, A48_COAST, A48_DONE };
static struct {
    unsigned phase, good;
    motor_bench_t plan;
    uint32_t poll, since, on, off, still, usb, window, sample, left_ms, right_ms;
    int64_t prev, baseline;
    int32_t cps;
    uint32_t last_sample;
    bool window_seen, offered, confirmed, log_pending, idle_fault;
    const char *reason;
    uint32_t end_ms;
    unsigned end_phase;
} air48;

void air48_encoder_time(uint32_t ms, uint32_t left_ms, uint32_t right_ms)
{
    air48.sample = ms;
    air48.left_ms = left_ms;
    air48.right_ms = right_ms;
}

void air48_trip(const char *reason)
{
    if (!dry44.active) return;
    motor_output_stop_all();
    air48.end_ms = HAL_GetTick();
    air48.end_phase = air48.phase;
    if (air48.phase == A48_RUN) air48.off = air48.end_ms;
    air48.reason = reason;
    air48.log_pending = true;
    dry44.active = false;
    dry44.pending = 0;
    s_encoder_arm_valid = s_encoder_sample.arm_valid = false;
    s_encoder_arm_seq = s_encoder_sample.arm_seq = 0;
    s_has_accepted_cmd = false;
    if (!estop_enforce_latch()) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
    pair41_clear();
}

int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
    return snprintf(dst, size,
        "AIR48,base=%lu,tag=%s,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s\r\n",
        (unsigned long)dry44.id.base, dry44.id.tag, air48.end_phase,
        (unsigned long)air48.on, (unsigned long)air48.off,
        (unsigned long)air48.end_ms, air48.reason);
}

void air48_preempt(void)
{
    if (estop_enforce_latch()) {
        air48_trip("estop");
        return;
    }
    if (!dry44.active) {
        motor_output_applied_t out = motor_output_get_applied();
        if (out.left_signed_permille || out.right_signed_permille || !air48_pwm(0, 0)) {
            motor_output_stop_all();
            air48.idle_fault = true;
        }
        if (air48.idle_fault) {
            s_state = ROBOT_FAULT;
            s_reason = ROBOT_REASON_OUTPUT_ERROR;
        }
    }
}

static void link44_end(void)
{
    air48_trip(air48.phase == A48_DONE ? "done" : "cancel");
    pair41_clear();
}

/* Never refresh a late lease. New blocks must follow the same 100 ms cadence
 * as the raw acquisition. Repeated polls of one block do not renew its age. */
static const char *air48_guard(uint32_t now)
{
    const bool active = dry44.active, armed = active && air48.phase >= A48_ARM;
    if (estop_enforce_latch()) return "estop";
    if (air48.idle_fault || s_state != (armed ? ROBOT_ARMED : ROBOT_DISARMED) ||
        s_encoder_arm_valid != armed || s_vx_mmps || s_w_mradps || s_distance_mm ||
        (armed && s_encoder_arm_seq != dry44.id.base + 1U)) return "arm";
    if (!link_synced || s_tx_fault || s_rx_desync_pending || s_rx_line_mode != UART_RX_COLLECT ||
        s_line_overflow || (active && (s_error_count != dry44.errors ||
        ring_buffer_dropped(&s_rx_rb) != dry44.drops))) return "uart";
    if (active && now - dry44.stamp >= LINK44_LEASE) return "lease";
    if (active && now - air48.poll > 20U) return "poll_gap";
    uint32_t usb;
    if (!air48_high || now - air48_ms >= 300U ||
        !air48_capture(now, air48_seq, &usb)) return "sensors";
    if (active && usb != air48.usb) return "usb_loss";
    air48.usb = usb;
    const encoder_sample_t e = s_encoder_sample;
    if (!e.valid || now - e.sample_ms > 20U || e.sample_ms != air48.sample ||
        air48.left_ms != air48.right_ms || e.sample_ms - air48.left_ms >= 100U ||
        (active && e.sample_ms - air48.last_sample > 20U)) return "encoder";
    /* ARM does not retrospectively tag the old sample. Require a fresh one
     * before ZERO and allow at most one sampling interval plus jitter. */
    if (armed && (!e.arm_valid || e.arm_seq != s_encoder_arm_seq) &&
        !(air48.phase == A48_ARM && !e.arm_valid && now - air48.since < 20U))
        return "encoder_arm";
    const bool left = air48.plan.side == 1U;
    const unsigned pm = active && air48.phase == A48_RUN ? air48.plan.value : 0U;
    const int l = left ? (int)pm : 0, r = left ? 0 : (int)pm;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm(l, r)) return "output";
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    if (left ? e.right_count != dry44.right || s_right_cps :
               e.left_count != dry44.left || s_left_cps) return "idle_moved";
    int64_t count = left ? e.left_count : e.right_count;
    int32_t cps = left ? s_left_cps : s_right_cps;
    bool changed = count != air48.prev;
    if (e.sample_ms == air48.last_sample && (changed || cps != air48.cps)) return "sample";
    if (air48.phase < A48_RUN && (changed || cps)) return "not_still";
    if (count < air48.prev || cps < 0) return "reverse";
    if (cps >= MOTOR_BENCH_MAX_CPS) return "speed";
    if ((uint64_t)count - (uint64_t)(left ? dry44.left : dry44.right) >=
        motor_bench_limit(air48.plan)) return "distance";
    if (air48.phase == A48_RUN) {
        if (air48.good >= 2U && !cps) return "stalled";
        if (now - air48.on >= 500U && air48.good < 2U) return "no_start";
        uint32_t tick = air48.left_ms;
        if (tick - air48.on <= now - air48.on && (!air48.window_seen || tick != air48.window)) {
            uint32_t dt = tick - air48.window;
            uint64_t n = (uint64_t)count - (uint64_t)air48.baseline;
            if (e.sample_ms != tick || (air48.window_seen &&
                (dt < 100U || dt > 120U || n * 1000U / dt != (unsigned)cps))) return "window";
            air48.good = n && cps ? air48.good + 1U : 0U;
            air48.window_seen = true;
            air48.window = tick;
            air48.baseline = count;
        }
    } else if (air48.phase >= A48_COAST) {
        if (changed || cps) {
            if (air48.offered) return "moved_after_rest";
            air48.still = now;
        }
        if (air48.still - air48.off >= 1600U) return "coast";
        if (!air48.confirmed && now - air48.still >= 400U) return "quiet_timeout";
    }
    air48.prev = count;
    air48.cps = cps;
    air48.last_sample = e.sample_ms;
    air48.poll = now;
    return NULL;
}

/* This is also called from the TX scheduler. It may stop, never start. */
static void link44_poll(uint32_t now)
{
    if (!dry44.active) return;
    const char *why = air48_guard(now);
    if (why) {
        air48_trip(why);
        return;
    }
    if (air48.phase == A48_RUN && now - air48.on >= air48.plan.run * 1000U) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
    }
}

/* Only after the RX queue has been serviced. A partial frame vetoes
 * the first write. ZERO has already settled both direction pins at PWM 0. */
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
    const char *why = air48_guard(now);
    if (why) { air48_trip(why); return; }
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    air48.on = now;
    air48.phase = A48_RUN;
    air48.baseline = air48.prev;
    if (motor_output_set_signed(left ? pm : 0, left ? 0 : pm) != HAL_OK ||
        ring_buffer_available(&s_rx_rb)) {
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
}

static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    const char *why = air48_guard(now);
    if (why) { air48_trip(why); return; }
    if (dry44.pending || (dry44.active && air48.phase == A48_DONE)) goto reject;
    if (!dry44.active) {
        if (dry44.bound_esp || len != 85U || memcmp(line, "SEL,AS1,", 8) ||
            pair41.pending || !m->esp || !m->round || now - m->ms >= SENSOR41_WAIT) goto reject;
        link44_id_t id = {.esp=m->esp, .stm=m->stm, .offer=m->round};
        if (!link44_hex(line + 26, &id.session) || !link44_hex(line + 35, &id.base) ||
            id.base <= s_last_seq) goto reject;
        memcpy(id.tag, line + 53, 14);
        if (!link44_tag(id.tag) || !motor_bench_decode(id.tag, &air48.plan)) goto reject;
        dry44.id = id;
        dry44.stamp = m->ms;
    }
    unsigned index = dry44.index;
    const bool confirm = air48.offered && !air48.confirmed;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE ||
        !air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false))
        goto reject;
    const char *action = NULL;
    if (!index) {
        dry44.bound_esp = dry44.id.esp;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
        air48.prev = air48.plan.side == 1U ? dry44.left : dry44.right;
        air48.last_sample = s_encoder_sample.sample_ms;
        air48.phase = A48_SEL;
        air48.poll = now;
        dry44.active = true;
    } else if (index == 1U) {
        motor_output_stop_all();
        s_cmd_timeout_ms = LINK44_LEASE;
        s_state = ROBOT_ARMED;
        s_reason = ROBOT_REASON_NONE;
        s_encoder_arm_valid = true;
        s_encoder_arm_seq = dry44.id.base + 1U;
        air48.phase = A48_ARM;
        air48.since = now;
    } else if (index == 2U) {
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq ||
            motor_output_set_signed(0, 0) != HAL_OK) goto reject;
        air48.phase = A48_ZERO;
    } else if (index == 3U) {
        air48.phase = A48_REST;
        air48.since = now;
    } else if (air48.phase == A48_COAST) {
        if (confirm) air48.confirmed = true;
        if (!air48.offered && now - air48.still >= 200U) {
            air48.offered = true;
            action = "REST";
        } else if (air48.confirmed && now - air48.still >= 400U) {
            air48.phase = A48_DONE;
            action = "DONE";
        }
    }
    s_last_seq = dry44.id.base + index;
    if (index) {
        s_last_cmd_ms = s_last_accepted_cmd_ms = now;
        s_has_accepted_cmd = true;
    }
    int n = link44_format(action, dry44.reply, sizeof dry44.reply, &dry44.id, index, now, true);
    if (n <= 0) goto reject;
    ++dry44.index;
    dry44.stamp = now;
    dry44.pending = (uint16_t)n;
    return;
reject:
    air48_trip("request");
    pair41_clear();
}
```

## 6. [k1_runtime.inc 227~232행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L234-L249) · k1_service_poll()

**역할**　완료된 DMA 절반에서 각 입력 평균을 계산하고 전압, 전류와 온도 표본을 갱신한다.

**연결**　메인 루프가 100ms마다 완성되는 블록을 처리한다. air48_capture가 네 입력의 유효 여부를 확인한다.

**변경**　1초 온도 집계 전에 각 블록에서 J3~J6의 평균이 ADC 양 끝에 붙는지 확인한다. 값은 100배 정수로 비교한다.

**교체 범위**　수정 전 597f7d5c 기준 227~232행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
  }
#if TMR_AIR48_ENABLED
  /* Check every block, not just the once-per-second temperature report.
   * Rail/open screening is not a calibrated current or thermal cutout. */
  const uint32_t channels[] = {left, right, pc2, pc3};
  air48_channels_ok = true;
  for (unsigned i = 0; i < 4; ++i) {
    uint32_t mean = k1_mean_x100(channels[i]);
    if (mean <= 1600U || mean >= 407900U) air48_channels_ok = false;
  }
#endif
  s_k1_last_seq = done.seq;
  s_k1_last_ms = done.ms;
  ++s_k1_stats.processed;
  if (s_k1_voltage.state == K1_INVALID) ++s_k1_stats.invalid_blocks;
}
```

## 7. [k1_runtime.inc 31~40행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L31-L47) · k1_stop_sampling()

**역할**　ADC 취득을 멈추고 마지막 전압 상태에 오류를 남긴다.

**연결**　DMA 진행과 표본을 확인하는 k1_service_poll이 호출한다. 전압 판정과 UART가 오류를 받는다.

**변경**　ADC 중단 처리에 들어갈 때 먼저 진행 중인 시험을 끝낸다. 아래의 채널 검사 결과도 이 파일에서 보관한다.

**교체 범위**　수정 전 597f7d5c 기준 31~40행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c

#if TMR_AIR48_ENABLED
static bool air48_channels_ok;
#endif

static void k1_stop_sampling(uint32_t seq, uint32_t now, const char *why)
{
#if TMR_AIR48_ENABLED
  air48_trip("adc_stop");
#endif
  /* Stop the trigger. HAL_ADC_Stop_DMA can wait for a DMA abort, so keep
   * it off the control path. Nothing restarts TIM2 after a fault. */
  (void)HAL_TIM_Base_Stop(&htim2);
  s_k1_voltage = k1_voltage_fault(&s_k1_monitor, seq, now, why);
  s_k1_stats.stopped = true;
  uart_mvp_queue_k1(&s_k1_monitor.last);
}
```

## 8. [main.c 1452~1466행](../../stm32_uart_mvp/Core/Src/main.c#L1493-L1512) · main() · 반복 처리 순서

**역할**　표본 갱신, 비상정지 확인, UART 처리와 진단 송신의 실행 순서를 관리한다.

**연결**　엔코더 갱신 이후 air48_preempt와 k1_service_poll을 호출하고 직전 IMU 갱신 시각을 공유한 뒤 UART를 처리한다.

**변경**　명령을 해석하기 전에 S0와 최신 ADC 블록을 검사한다. 기존 경로의 ADC 호출과 중복되지 않게 한다.

**교체 범위**　수정 전 597f7d5c 기준 1452~1466행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
    encoder_sample_and_publish();
    motor_output_pin_test_process();
#if TMR_LINK_DIAGNOSTICS_ENABLED
    link_measure_gaps();
#endif
#if TMR_AIR48_ENABLED
    air48_preempt();
    k1_service_poll();
    air48_gyro_ms = gyro_last_report_ms;
#endif
    uart_mvp_process();
#if TMR_GYRO_STREAM_ENABLED
    link_sensor_process(&gyro_last_report_ms);
#endif
#if TMR_K1_RUNTIME_ENABLED && !TMR_AIR48_ENABLED
    k1_service_poll();
#endif
#if TMR_LINK_DIAGNOSTICS_ENABLED
    link_diagnostics_process();
#endif
```

## 9. [main.c 1361~1367행](../../stm32_uart_mvp/Core/Src/main.c#L1402-L1408) · main() · 모터 초기화

**역할**　기동할 때 시험 모드에 맞춰 모터 출력부를 초기화한다.

**연결**　TIM4를 motor_output_init에 넘기고 초기화가 실패하면 Error_Handler로 간다.

**변경**　AS1에서 PWM을 0으로 초기화한다. DS1 센서 모드에서는 기존 정지 처리만 한다.

**교체 범위**　수정 전 597f7d5c 기준 1361~1367행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#if TMR_SENSOR_LINK_BENCH_ENABLED && !TMR_AIR48_ENABLED
  motor_output_stop_all();
#else
  if (motor_output_init(&htim4) != HAL_OK){
    Error_Handler();
  }
#endif
```

## 10. [main.c 1034~1037행](../../stm32_uart_mvp/Core/Src/main.c#L1066-L1078) · link_diagnostics_process()

**역할**　진단용 USB UART가 비었을 때 다음 기록을 전송한다.

**연결**　air48_log가 한 번 보관한 종료 정보를 메인 루프에서 읽고 USART2에 비동기로 보낸다.

**변경**　종료 시각과 이유 한 줄에 우선순위를 준다. 형식이나 전송이 실패하면 오류 수를 올린다.

**교체 범위**　수정 전 597f7d5c 기준 1034~1037행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
  if (HAL_UART_GetState(&huart2) != HAL_UART_STATE_READY) {
    return;
  }
#if TMR_AIR48_ENABLED
  int event = air48_log(line, sizeof line);
  if (event) {
    if (event < 0 || (size_t)event >= sizeof line ||
        HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)event) != HAL_OK)
      ++link_usb_errors;
    return;
  }
#endif
#if TMR_DUTY_BENCH_ENABLED
```

## 11. [main.c 962~964행](../../stm32_uart_mvp/Core/Src/main.c#L972-L996) · air48_capture() · air48_pwm()

**역할**　최근 자이로와 DMA 표본을 사용할 수 있는지, TIM4 비교 레지스터 값이 예상과 맞는지 검사한다.

**연결**　air48_guard가 ADC 순번과 좌우 듀티를 전달한다. 대기 중 air48_preempt도 PWM 0을 확인한다.

**변경**　ADC 덮어쓰기, 자이로 갱신 정지, 비교값 불일치를 검출한다. USB 송신 오류 누계도 돌려준다.

**교체 범위**　수정 전 597f7d5c 기준 962~964행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
static const char *link_error;

#if TMR_AIR48_ENABLED
static uint32_t air48_gyro_ms;

/* Main loop only. Check actual DMA ownership even between publications. */
bool air48_capture(uint32_t now, uint32_t seq, uint32_t *usb_errors)
{
  *usb_errors = link_usb_errors;
  return link_gyro_count && !link_error && now - air48_gyro_ms < 300U &&
      !s_k1_stats.stopped && s_k1_last_seq == seq && air48_channels_ok &&
      !k1_capture_error() && s_adc_dma_completed_blocks == seq &&
      k1_half_readable((k1_completion_t){seq, s_k1_last_ms, s_k1_irq_half});
}

bool air48_pwm(unsigned left, unsigned right)
{
  const uint32_t period = __HAL_TIM_GET_AUTORELOAD(&htim4) + 1U;
  return period >= 1000U &&
      __HAL_TIM_GET_COMPARE(&htim4, TIM_CHANNEL_1) == period * left / 1000U &&
      __HAL_TIM_GET_COMPARE(&htim4, TIM_CHANNEL_2) == period * right / 1000U;
}
#endif

static void link_sensor_process(uint32_t *last_gyro)
```

## 12. [main.c 298~301행](../../stm32_uart_mvp/Core/Src/main.c#L305-L311) · encoder_sample_and_publish()

**역할**　두 타이머의 카운트와 속도를 같은 시점에 읽어 UART 쪽에 전달한다.

**연결**　메인 루프에서 TIM3, TIM5를 갱신한 직후 읽은 시각과 속도 계산 시각을 air48_guard에 전달한다.

**변경**　5ms 단위 카운트와 100ms 단위 속도 표본을 구별한다. 같은 속도 값을 여러 번 읽어도 기동 성공 횟수가 늘지 않는다.

**교체 범위**　수정 전 597f7d5c 기준 298~301행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
        left_raw_count != INT64_MIN;
#if TMR_AIR48_ENABLED
    air48_encoder_time(now_ms, s_encoder_tim3.last_sample_ms, s_encoder_tim5.last_sample_ms);
#endif
#if TMR_DUTY_BENCH_ENABLED
    uart_mvp_speed_snapshot(now_ms, s_encoder_tim3.last_sample_ms, s_encoder_tim5.last_sample_ms);
#endif
```

## 13. [main.c 45~47행](../../stm32_uart_mvp/Core/Src/main.c#L45-L54) · main() · 컴파일 조건

**역할**　메인 루프에 포함할 측정 기능과 시험 모드를 정한다.

**연결**　공통 헤더의 선택값과 STM32 설정을 확인해 전용 호출 경계를 연다.

**변경**　전압 측정과 센서 링크가 빠진 빌드가 공중 시험을 사용하려 하면 컴파일을 중단한다.

**교체 범위**　수정 전 597f7d5c 기준 45~47행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#define ENCODER_COUNTS_PER_OUTPUT_REV       1560U
#include "../../../shared/air48.h"
#if TMR_AIR48_ENABLED
#include "air48_port.h"
#if !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED
#error "AS1 requires the guarded sensor link"
#endif
#endif
#define MOTOR_OUTPUT_PIN_TEST_ENABLED       0U
#define MOTOR_FAULT_INJECTION_TEST_ENABLED  0U
```

## 14. [uart_mvp_protocol.c 2641~2643행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2683-L2688) · uart_mvp_process()

**역할**　수신 큐 처리와 명령 만료 검사, 송신 예약을 한 주기씩 실행한다.

**연결**　메인 루프가 호출한다. 수신 처리 후 air48_start가 첫 출력 가능 여부를 다시 확인한다.

**변경**　같은 수신 묶음의 취소와 미완성 줄을 확인할 수 있도록 첫 PWM 쓰기를 수신 처리 뒤로 미룬다.

**교체 범위**　수정 전 597f7d5c 기준 2641~2643행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#else
    (void)process_rx(UART_RX_POLL_BYTE_BUDGET);
#if TMR_AIR48_ENABLED
    air48_start();
#endif
#endif
```

## 15. [uart_mvp_protocol.c 2283~2289행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2325-L2331) · handle_line()

**역할**　수신한 한 줄을 전용 시험 메시지와 일반 프레임으로 분류한다.

**연결**　수신 루프가 완성한 한 줄을 받아 해당 프로필과 일치하면 link44_request에 넘긴다.

**변경**　빌드가 선택한 표식만 받는다. 시험 중 다른 종류의 줄이 들어오면 시험을 종료한다.

**교체 범위**　수정 전 597f7d5c 기준 2283~2289행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
    const char *comma = memchr(line, ',', line_len);
    if (comma && (size_t)(comma - line) <= 5U &&
        line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, "," TMR_EXCHANGE ",", 5)) {
        link44_request(line, line_len, HAL_GetTick());
        return;
    }
    if (dry44.active) link44_end();
```

## 16. [uart_mvp_protocol.c 2200~2274행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2238-L2316) · link44_end() · link44_poll() · link44_request()

**역할**　현재 빌드에 맞는 UART 시험 처리기를 하나만 선택한다.

**연결**　handle_line과 송신 스케줄러가 같은 이름의 함수를 호출한다. AS1 구현은 앞의 air48.inc에 있다.

**변경**　기존 DS1의 구동 차단 처리를 보존하고 AS1에서만 전용 상태 기계를 포함한다.

**교체 범위**　수정 전 597f7d5c 기준 2200~2274행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
#if TMR_AIR48_ENABLED
#include "air48.inc"
#else
/* Link diagnostics run only with S0 physically locked and the two rails low. */
static bool link44_still(uint32_t now)
{
    const motor_output_applied_t pwm = motor_output_get_applied();
    if (pwm.left_signed_permille || pwm.right_signed_permille || !link_synced || !estop_input_active() || !s_estop_latched ||
        s_state != ROBOT_FAULT || s_reason != ROBOT_REASON_ESTOP_ACTIVE ||
        !dry44.low || now - dry44.low_ms >= LINK44_LEASE ||
        s_tx_fault || s_rx_desync_pending || s_rx_line_mode != UART_RX_COLLECT ||
        s_has_accepted_cmd || s_encoder_arm_valid || !s_encoder_sample.valid ||
        now - s_encoder_sample.sample_ms > 20U || s_left_cps || s_right_cps ||
        s_vx_mmps || s_w_mradps) return false;
    return !dry44.active || (dry44.errors == s_error_count &&
        dry44.drops == ring_buffer_dropped(&s_rx_rb) &&
        dry44.left == s_encoder_sample.left_count && dry44.right == s_encoder_sample.right_count);
}

static void link44_end(void)
{
    dry44.active = false;
    dry44.pending = 0;
    pair41_clear();
}

static void link44_poll(uint32_t now)
{
    if (dry44.active && (now - dry44.stamp >= LINK44_LEASE || !link44_still(now)))
        link44_end();
}

/* The last completed E41 exchange supplies one invitation. No motor command,
 * ARM latch or accepted drive sequence is written by this path. */
static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    if (!link44_still(now) || dry44.pending) goto reject;
    if (!dry44.active) {
        if (len != 85U || memcmp(line, "SEL,DS1,", 8) || pair41.pending ||
            !m->esp || !m->round || now - m->ms >= LINK44_LEASE ||
            (dry44.bound_esp && dry44.bound_esp != m->esp)) goto reject;
        link44_id_t id = {.esp = m->esp, .stm = m->stm, .offer = m->round};
        /* Five fixed-width numbers precede the 14-byte tag. Match delimiters,
         * identifiers, phase, sequence and timestamp as one canonical line below. */
        if (!link44_hex(line + 26, &id.session) || !link44_hex(line + 35, &id.base) ||
            id.session <= dry44.last_session || id.base <= dry44.last_seq ||
            id.base <= s_last_seq || id.offer <= dry44.last_offer) goto reject;
        memcpy(id.tag, line + 53, 14);
        dry44.id = id;
        dry44.index = 0;
        dry44.stamp = m->ms;
    }
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE ||
        !link44_match(line, len, &dry44.id, dry44.index, dry44.stamp, false)) goto reject;
    int n = link44_line(dry44.reply, sizeof dry44.reply, &dry44.id, dry44.index, now, true);
    if (n <= 0) goto reject;
    if (!dry44.active) {
        dry44.bound_esp = dry44.id.esp;
        dry44.last_session = dry44.id.session;
        dry44.last_seq = dry44.id.base + LINK44_SPAN - 1U;
        dry44.last_offer = dry44.id.offer;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
        dry44.active = true;
    }
    ++dry44.index;
    dry44.stamp = now;
    dry44.pending = (uint16_t)n;
    return;
reject:
    link44_end();
}
#endif
#endif

```

## 17. [uart_mvp_protocol.c 410~416행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L437-L454) · uart_mvp_queue_k1()

**역할**　STM32가 계산한 K1 전압 보고를 다음 UART 전송에 등록한다.

**연결**　k1_service_poll에서 넘긴 판정과 측정값을 검사하고 진행 중 불일치하면 air48_trip을 호출한다.

**변경**　시험 중에는 양쪽 전압, 순번 증가량 1과 시각 증가량 100ms를 모두 요구한다. 중간에 빠진 표본을 덮어쓰지 않는다.

**교체 범위**　수정 전 597f7d5c 기준 410~416행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
void uart_mvp_queue_k1(const k1_voltage_report_t *sample)
{
#if TMR_SENSOR_LINK_BENCH_ENABLED
#if TMR_AIR48_ENABLED
    const bool high = sample && sample->state == K1_BOTH_HIGH &&
        air48_voltage(sample->j7_uv, sample->j8_uv);
    if (dry44.active && (!high || sample->seq - air48_seq != 1U ||
        sample->board_ms - air48_ms != 100U)) air48_trip(high ? "adc_gap" : "voltage");
    air48_high = high;
    if (sample) {
        air48_seq = sample->seq;
        air48_ms = sample->board_ms;
    }
#endif
    dry44.low = sample && sample->state == K1_BOTH_LOW &&
        sample->j7_uv <= 60000U && sample->j8_uv <= 60000U;
    if (dry44.low) dry44.low_ms = sample->board_ms;
#endif
```

## 18. [uart_mvp_protocol.c 343~344행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L366-L371) · uart_mvp_queue_k1() · 최근 블록 상태

**역할**　UART 처리기가 직전 전압 판정의 시각과 순번을 기억한다.

**연결**　전압 보고를 받을 때 갱신하고 air48_guard가 DMA 블록 및 현재 시각과 대조한다.

**변경**　새 표본과 직전 보고를 구분할 수 있게 AS1 전용 상태를 추가한다.

**교체 범위**　수정 전 597f7d5c 기준 343~344행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
static void link44_poll(uint32_t now);
#if TMR_AIR48_ENABLED
static bool air48_high;
static uint32_t air48_seq, air48_ms;
#endif
#endif
```

## 19. [uart_mvp_protocol.c 92~94행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L92-L117) · uart_mvp_process() · 모드 검사

**역할**　UART 처리기에 들어갈 시험 기능의 조합을 제한한다.

**연결**　전처리기가 STM32 시험 옵션과 전압·IMU·진단 설정을 확인한다.

**변경**　AS1에서 기존 듀티 벤치 또는 고장 주입 옵션을 동시에 사용하거나 필요한 측정을 끄면 빌드를 거부한다.

**교체 범위**　수정 전 597f7d5c 기준 92~94행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#endif

#include "../../../shared/air48.h"
#if TMR_AIR48_ENABLED
#include "air48_port.h"
#if !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED || TMR_DUTY_BENCH_ENABLED || \
    !TMR_GYRO_STREAM_ENABLED || !TMR_LINK_DIAGNOSTICS_ENABLED || \
    UART_MVP_OUTPUT_TEST_ENABLED || \
    UART_MVP_STALE_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_WRONG_DISARM_ACK_TYPE_ONCE_TEST_ENABLED || \
    UART_MVP_DUPLICATE_DISARM_ACK_SEQ_ONCE_TEST_ENABLED || \
    UART_MVP_TRAILING_COMMA_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_OVERFLOW_DISARM_ACK_SEQ_ONCE_TEST_ENABLED || \
    UART_MVP_PARTIAL_FRAME_NAME_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_EMBEDDED_CR_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_CONTROL_BYTE_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_OVERLONG_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_STALE_PONG_ONCE_TEST_ENABLED || \
    UART_MVP_SUPPRESS_PONG_TEST_ENABLED || \
    UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
#error "AS1 cannot share legacy motor, injection or non-sensor modes"
#endif
#endif

typedef enum{
```

## 20. [bench_ws_parser.inc 75~80행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L75-L80) · parse_bench_ws_message()

**역할**　브라우저의 한 요청을 연산과 번호, 시험 계획으로 분해한다.

**연결**　WebSocket 수신 콜백이 파싱된 결과를 pv_admit_locked에 전달한다.

**변경**　AS1에서는 선택과 유지 명령을 AS1_W와 AS1_HOLD로 분리한다. 이전 탭이 보낸 LINK와 HOLD가 시험을 시작할 수 없다.

**교체 범위**　수정 전 597f7d5c 기준 75~80행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
    const bool air = take_literal(&cursor, "BV,AIR");
    if (air || take_literal(&cursor, "BV,GROUND")) msg.op = PV_SELECT;
    else if (take_literal(&cursor, TMR_SELECT)) msg.op = PV_LINK;
    else if (take_literal(&cursor, TMR_HOLD)) msg.op = PV_HOLD;
    else if (take_literal(&cursor, "BV,RELEASE")) msg.op = PV_RELEASE;
    else return false;
```

## 21. [bench_owner.inc 192~206행](../../esp32_wifi_link/main/bench/bench_owner.inc#L206-L223) · pv_admit_locked()

**역할**　요청자의 세션과 일회용 번호를 확인하고 선택, 유지 또는 해제를 처리한다.

**연결**　pv_receive의 요청을 받아 preview_queue_locked 또는 해당 유지·해제 함수로 전달한다.

**변경**　AS1의 요청 번호가 건너뛰거나 되감기면 거부한다. 중단은 요청 누락이 있어도 기존 소유권 검사로 처리한다.

**교체 범위**　수정 전 597f7d5c 기준 192~206행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    if (TMR_AIR48_ENABLED && msg->op != PV_RELEASE &&
        (session->last_request_id == UINT32_MAX || msg->request != session->last_request_id + 1U))
        return false;
    if (msg->op == PV_RELEASE) {
        return preview_release_locked(session, msg->boot, msg->session, msg->selection, msg->request);
    }
    if (!preview_session_locked(session, msg->boot, msg->session, msg->request) ||
        !pv_take_ticket_locked(session, msg)) return false;
    if (msg->op == PV_LINK) {
        return dry44_ready_locked(wifi_control_now()) && link44_tag(msg->plan.air.tag) &&
            preview_queue_locked(session, msg->boot, msg->session, msg->request, msg->plan, true);
    }
    if (msg->op == PV_SELECT) {
        return preview_select_locked(session, msg->boot, msg->session, msg->request, msg->plan);
    }
    if (msg->plan.track_pair != preview_owner.plan.track_pair) return false;
```

## 22. [bench_owner.inc 50~64행](../../esp32_wifi_link/main/bench/bench_owner.inc#L50-L78) · dry44_inputs_locked()

**역할**　현재 STM32 상태에서 시험을 시작하거나 유지할 수 있는지 검사한다.

**연결**　상대 확인과 시험 갱신 단계에서 상태 보고, 엔코더 시각 및 K1 값을 읽는다.

**변경**　AS1에서는 정지한 DISARMED 또는 현재 소유자가 진행하는 ARMED, 신선한 양쪽 고전압이 필요하다. DS1의 기존 저전압 조건은 유지한다.

**교체 범위**　수정 전 597f7d5c 기준 50~64행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
/* Only the selected build's admission conditions are compiled. */
static bool dry44_inputs_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    const stm_k1_t *k = &s_stm_k1;
#if TMR_AIR48_ENABLED
    if (!wifi_control_ready_locked() || pair41.restart || !t->valid || now < t->rx_ms ||
        now - t->rx_ms >= WIFI_CONTROL_TEL_MS || !t->encoder_valid ||
        t->t_ms - t->encoder_t_ms > 20U || t->vx_mmps || t->w_mradps ||
        !k->valid || !k->reason || !k->state || strcmp(k->state, "BOTH_HIGH") ||
        !air48_voltage(k->j7_uv, k->j8_uv) || now < k->received_ms ||
        now - k->received_ms >= K1_FRESH_MS ||
        (t->t_ms - k->ms >= K1_FRESH_MS && k->ms - t->t_ms >= K1_FRESH_MS)) return false;
    if (!strcmp(t->state, "DISARMED"))
        return !t->encoder_arm_valid && !t->left_pwm && !t->right_pwm &&
            !t->left_cps && !t->right_cps;
    return preview_owner.live && !preview_owner.pending && !strcmp(t->state, "ARMED");
#else
    return TMR_C41_SENSOR_ONLY && wifi_control_ready_locked() && !pair41.restart &&
        t->valid && now >= t->rx_ms && now - t->rx_ms < WIFI_CONTROL_TEL_MS &&
        !strcmp(t->state, "FAULT") && !strcmp(t->reason, "ESTOP_ACTIVE") &&
        t->encoder_valid && !t->encoder_arm_valid && t->t_ms - t->encoder_t_ms <= 20U &&
        !t->vx_mmps && !t->w_mradps && !t->left_pwm && !t->right_pwm &&
        !t->left_cps && !t->right_cps && k->valid && k->state &&
        !strcmp(k->state, "BOTH_LOW") && k->j7_uv <= 60000U && k->j8_uv <= 60000U &&
        now >= k->received_ms && now - k->received_ms < K1_FRESH_MS &&
        (t->t_ms - k->ms < K1_FRESH_MS || k->ms - t->t_ms < K1_FRESH_MS);
#endif
}
```

## 23. [link44.inc 129~159행](../../esp32_wifi_link/main/bench/link44.inc#L225-L258) · link44_step_locked()

**역할**　각 단계에서 한 번에 한 프레임을 전송하고 정지 절차로 인계한다.

**연결**　UART 태스크가 전송 기한과 회신 여부를 보고 link44_format과 preview_write를 호출한다.

**변경**　새 ARM 표본 전에는 첫 KEEP을 보류한다. REST를 받으면 다음 주기까지 기다리지 않고 확인을 보낸다.

**교체 범위**　수정 전 597f7d5c 기준 129~159행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
/* Enter and leave with the lock held. Only existing DISARM can use the
 * legacy transmitter. No lock spans UART I/O. */
static void link44_step_locked(void)
{
    uint64_t now = wifi_control_now();
    if (dp.phase == DP_IDLE) {
        preview_permitted_locked(now);
        link44_begin_locked(now);
    }
    link44_check_locked(now);
    if (dp.phase < DP_STOP && !dp.waiting &&
        (!TMR_AIR48_ENABLED || dp.phase != DP_KEEP1 || dp.witnessed) &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= 120U ||
         (TMR_AIR48_ENABLED && dp.quiet && !dp.echoed))) {
        char line[LINK44_SIZE];
        const char *action = TMR_AIR48_ENABLED && dp.quiet && !dp.echoed ? "REST" : NULL;
        int n = link44_format(action, line, sizeof line, &link44.id, preview_owner.echoes,
                            dp.last_ack_tick, false);
        dp.waiting = true;
        dp.sent_at = now;
        xSemaphoreGive(s_stm_lock);
        bool sent = n > 0 && preview_write(STM_UART_PORT, line, n) == n;
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
        if (!sent) cancel_bench_trial("short_write");
        link44_check_locked(wifi_control_now());
    }
    if (dp.phase == DP_STOP && !dp.waiting) {
        preview_owner.live = false;
        xSemaphoreGive(s_stm_lock);
        advance_bench_trial(wifi_control_now(), false);
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    }
    preview_finish_locked();
}
```

## 24. [link44.inc 100~127행](../../esp32_wifi_link/main/bench/link44.inc#L157-L223) · air48_stopped_locked() · link44_tel_locked()

**역할**　주기 보고의 ARM 상태와 정지 회신 이후의 표본 두 개를 검사한다.

**연결**　TEL을 받을 때마다 시각, 마지막 명령 번호, PWM, 속도와 누적 카운트를 확인하고 결과를 pv_publish_locked에 전달한다.

**변경**　중단 중 릴레이가 열려도 정지 증거를 수집한다. FAULT 또는 통신 오류는 정상 완료가 될 수 없다. 두 표본 사이 카운트가 바뀌면 다시 기다린다.

**교체 범위**　수정 전 597f7d5c 기준 100~127행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c

#if TMR_AIR48_ENABLED
/* After DISARM the relay may be open or S0 latched. Require two actual
 * post-ACK still samples in one epoch, without requiring BOTH_HIGH. */
static void air48_stopped_locked(const stm_telemetry_t *t, uint64_t now)
{
    if (dp.phase != DP_STOP_TEL) return;
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (pair41.restart || !t->valid || !t->encoder_valid || t->encoder_arm_valid ||
        t->t_ms - t->encoder_t_ms > 20U || t->last_seq != bench_command_sequence() ||
        t->t_ms - dp.last_ack_tick >= stop_timeout_ms() ||
        t->encoder_t_ms - dp.last_ack_tick >= stop_timeout_ms() ||
        !telemetry_is_stopped(t) || (strcmp(t->state, "DISARMED") && strcmp(t->state, "FAULT")))
        return;
    if (t->err != dp.err || t->drop != dp.drop || strcmp(t->state, "DISARMED"))
        cancel_bench_trial("stop_inputs");
    dp.off_seen = true;
    dp.last_tel_tick = t->t_ms;
    if (previous && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U &&
        t->left_count == dp.zero_left && t->right_count == dp.zero_right) {
        dp.phase = DP_ABORTED;  /* terminal link state, result also requires DONE */
        return;
    }
    dp.zero_left = t->left_count;
    dp.zero_right = t->right_count;
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
}
#endif

/* FAULT/ESTOP_ACTIVE is required for diagnostics. Never reinterpret this as
 * DISARMED, clear the latch, or produce DP_PASS. Verify two post-ACK samples. */
static void link44_tel_locked(const stm_telemetry_t *t, uint64_t now)
{
    link44_check_locked(now);
    if (!bench_trial_active()) return;
#if TMR_AIR48_ENABLED
    if (dp.phase >= DP_STOP) {
        air48_stopped_locked(t, now);
        return;
    }
    if (t->encoder_arm_valid) dp.witnessed = true;
    if (t->left_pwm || t->right_pwm) dp.air_motion = true;
#endif
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (!link44_valid_locked(now) || t->t_ms == dp.last_tel_tick ||
        t->t_ms - dp.last_tel_tick > INT32_MAX) {
        cancel_bench_trial("link_tel");
        return;
    }
    dp.last_tel_tick = t->t_ms;
    dp.last_tel_at = now;
    if (dp.phase != DP_STOP_TEL || t->last_seq != bench_command_sequence() ||
        t->t_ms - dp.last_ack_tick >= stop_timeout_ms() ||
        t->encoder_t_ms - dp.last_ack_tick >= stop_timeout_ms()) return;
    dp.off_seen = true;
    if (previous && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U) {
        dp.phase = DP_ABORTED;
        return;
    }
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
}
```

## 25. [link44.inc 76~99행](../../esp32_wifi_link/main/bench/link44.inc#L104-L156) · link44_reply_locked()

**역할**　대기 중인 회신의 번호와 STM32 시각을 검증하고 다음 단계로 옮긴다.

**연결**　ESP32가 ECHO를 받아 ARM, START와 감속 확인 시점을 기억하고 STOP 단계에 넘긴다.

**변경**　REST를 확인한 뒤의 DONE만 인정한다. START 회신에서 최소 5,800ms가 경과하고 최근 표본에 출력과 속도가 0이어야 한다.

**교체 범위**　수정 전 597f7d5c 기준 76~99행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
static void link44_reply_locked(const char *line, uint64_t now)
{
    link44_check_locked(now);
    if (dp.phase >= DP_STOP) {
        if (dp.phase == DP_STOP && dp.waiting && !strncmp(line, "ACK,", 4))
            accept_bench_reply(line, now);
        return;
    }
    const size_t len = strlen(line);
    uint32_t tick;
#if TMR_AIR48_ENABLED
    bool rest = dp.phase == DP_KEEP1 && !dp.quiet && dp.air_motion &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("REST", line, len, &link44.id, preview_owner.echoes, tick, true);
    bool done = dp.phase == DP_KEEP1 && dp.echoed && dp.quiet &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("DONE", line, len, &link44.id, preview_owner.echoes, tick, true);
#endif
    if (!dp.waiting || len < 8 || !link44_hex(line + len - 8, &tick) ||
        tick == dp.last_ack_tick || tick - dp.last_ack_tick >= LINK44_LEASE ||
        (tick - dp.last_tel_tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS &&
         dp.last_tel_tick - tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS) ||
        (
#if TMR_AIR48_ENABLED
         !rest && !done &&
#endif
         !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true))) {
        cancel_bench_trial("link_reply");
        return;
    }
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
#if TMR_AIR48_ENABLED
    ++preview_owner.echoes;
    if (preview_owner.echoes == 2U) dp.arm_tick = tick;
    if (preview_owner.echoes == 4U) dp.start_at = now;
    if (dp.quiet) dp.echoed = true;
    if (rest) dp.quiet = true;
    if (done) {
        if (tick - dp.start_tick < 5800U || !telemetry_is_stopped(&s_stm_telemetry)) {
            cancel_bench_trial("early_done");
            return;
        }
        dp.calculated = true;
        dp.phase = DP_STOP;
    }
    if (preview_owner.echoes == 4U) dp.start_tick = tick;
#else
    if (++preview_owner.echoes == LINK44_COUNT) dp.phase = DP_STOP;
#endif
}
```

## 26. [link44.inc 59~74행](../../esp32_wifi_link/main/bench/link44.inc#L84-L102) · link44_check_locked()

**역할**　UART 시험을 계속할 수 있는지 시각, 소유권, 센서와 응답 기한을 확인한다.

**연결**　송신과 수신을 진행하기 전후에 검사하고 실패하면 cancel_bench_trial을 호출한다.

**변경**　AS1에서 회신 횟수와 START 회신 후 경과 시간에 상한을 둔다. 기한을 놓치면 기존 정지 절차를 시작한다.

**교체 범위**　수정 전 597f7d5c 기준 59~74행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
static void link44_check_locked(uint64_t now)
{
    if (dp.phase >= DP_STOP) {
        check_bench_deadlines(now);
        return;
    }
    if (TMR_AIR48_ENABLED && (preview_owner.echoes >= LINK44_COUNT ||
        (dp.phase == DP_KEEP1 && now - dp.start_at >= 8000U)))
        cancel_bench_trial("trial_timeout");
    else if (preview_owner.stop_requested || !preview_permitted_locked(now))
        cancel_bench_trial(preview_owner.loss ? preview_owner.loss : "manual_stop");
    else if (now < link44.checked || now < dp.last_tel_at || !link44_valid_locked(now))
        cancel_bench_trial("link_inputs");
    else if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_ACK_MS)
        cancel_bench_trial("ack_timeout");
    else if (dp.phase == DP_KEEP1 && now - dp.sent_at >= 220U)
        cancel_bench_trial("keep_late");
    link44.checked = now;
}
```

## 27. [link44.inc 10~20행](../../esp32_wifi_link/main/bench/link44.inc#L10-L45) · air48_telemetry_locked() · link44_valid_locked()

**역할**　시험 중인 세션과 STM32의 실제 상태 보고를 대조한다.

**연결**　UART 처리기가 선택한 쪽과 최초 카운트, ARM 순번, 최근 TEL을 읽고 유지 가능 여부를 반환한다.

**변경**　ARM 직후에 이전 표본이 잠깐 남을 수 있다. 새 ARM 표본을 받은 뒤에는 이전 상태를 허용하지 않는다. 반대편의 카운트와 두 출력도 확인한다.

**교체 범위**　수정 전 597f7d5c 기준 10~20행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c

#if TMR_AIR48_ENABLED
/* Never authorize an opposite track or a reversed/overspeed TEL. Allow
 * a pre-ARM TEL only until a post-ARM encoder sample has arrived. */
static bool air48_telemetry_locked(const stm_telemetry_t *t)
{
    const bool left = link44.id.tag[3] == 'L';
    int pwm = left ? t->left_pwm : t->right_pwm;
    int cps = left ? t->left_cps : t->right_cps;
    if (left ? t->right_pwm || t->right_cps || t->right_count != link44.right :
               t->left_pwm || t->left_cps || t->left_count != link44.left) return false;
    if ((pwm && pwm != 90) || cps < 0 || cps >= MOTOR_BENCH_MAX_CPS) return false;
    if (!strcmp(t->state, "DISARMED"))
        return !dp.witnessed && (dp.phase <= DP_ARM || dp.arm_tick - t->t_ms < WIFI_CONTROL_TEL_MS) && !pwm && !cps;
    if (!t->encoder_arm_valid)
        return !dp.witnessed && dp.phase <= DP_KEEP1 && !pwm && !cps;
    return t->encoder_arm_seq == dp.base + 1U && t->last_seq >= dp.base + 1U &&
        t->last_seq <= dp.base + preview_owner.echoes &&
        (!pwm || (dp.phase == DP_KEEP1 && !dp.quiet));
}
#endif

static bool link44_valid_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    return dry44_inputs_locked(now) && link44.id.esp == s_boot_id &&
        link44.id.stm == pair41.stm && link44.id.session == preview_owner.session &&
        link44.selection == preview_owner.selection && link44.id.base == dp.base &&
        !strcmp(link44.id.tag, preview_owner.plan.air.tag) &&
        dp.drop == t->drop && dp.err == t->err &&
#if TMR_AIR48_ENABLED
        air48_telemetry_locked(t);
#else
        link44.left == t->left_count && link44.right == t->right_count;
#endif
}
```

## 28. [bench_web.inc 174~200행](../../esp32_wifi_link/main/bench/bench_web.inc#L174-L200) · pv_snapshot()

**역할**　한 브라우저 세션에 보낼 상태, 번호와 정지 확인 근거를 직렬화한다.

**연결**　WebSocket 송신부가 잠금 안에서 발행한 결과와 소유자 상태를 받아 화면으로 전달한다.

**변경**　AS1의 정상 완료 조건에는 STM32의 DONE이 필요하다. drive 필드는 빌드의 기능을 나타낸다.

**교체 범위**　수정 전 597f7d5c 기준 174~200행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
        k44 = ticket;
        ticket = 0;
        if (preview_owner.finished) {
            phase = pv_public.phase == DP_UNCONFIRMED ? "LINK_UNCONFIRMED" :
                (!pv_public.reason && (TMR_AIR48_ENABLED ? dp.calculated : preview_owner.echoes == LINK44_COUNT) ?
                 "LINK_OK" : "LINK_ABORTED");
        } else phase = preview_owner.live && pv_public.phase < DP_STOP ? "LINK" : "LINK_STOP";
    }
    const char *reason=pv_public.reason ? pv_public.reason :
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32 ",\"rc\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,(unsigned)preview_owner.plan.target,phase,
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
        t->left_pwm,t->right_pwm,t->left_cps,t->right_cps);
    if ((dry || k44 || wait44) && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"k44\":%" PRIu32 ",\"echoes\":%u,\"drive\":" TMR_PAIR_DRIVE "%s}",
            k44, preview_owner.echoes, wait44 ? ",\"wait44\":true" : "");
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
```

## 29. [wifi_link_main.c 2418~2422행](../../esp32_wifi_link/main/wifi_link_main.c#L2430-L2434) · preview_step()

**역할**　현재 브라우저 소유자의 요청을 UART 처리기에 전달하고 종료된 시험을 정리한다.

**연결**　UART 태스크가 소유권과 종료 표시를 확인하고 다음 선택 가능 여부를 결정한다.

**변경**　AS1에서는 한 번 사용한 시험을 같은 기동에서 다시 열지 않는다. 화면 새로고침으로도 재시작할 수 없다.

**교체 범위**　수정 전 597f7d5c 기준 2418~2422행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
    if (!TMR_AIR48_ENABLED && preview_owner.finished && preview_owner.retired &&
        (dp.phase==DP_PASS || dp.phase==DP_ABORTED) && telemetry_is_stopped(&s_stm_telemetry) &&
        (preview_owner.dry44 ? dry44_inputs_locked(wifi_control_now()) :
         !strcmp(s_stm_telemetry.state,"DISARMED")) && s_stm_telemetry.encoder_valid &&
        wifi_control_now()-s_stm_telemetry.rx_ms<WIFI_CONTROL_TEL_MS) {
```

## 30. [wifi_link_main.c 2205~2214행](../../esp32_wifi_link/main/wifi_link_main.c#L2211-L2226) · stm_accept_k1()

**역할**　STM32의 K1 보고를 해석하고 최신 상태를 저장한다.

**연결**　UART 파서가 넘긴 판정, 전압, 순번과 시각을 직전 보고와 대조한다.

**변경**　시험 중 전압 이탈, 누락, 순번 불연속 또는 시간 차이가 발견되면 즉시 진행을 취소한다.

**교체 범위**　수정 전 597f7d5c 기준 2205~2214행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
static void stm_accept_k1(const char *line)
{
    stm_k1_t next = {0};
    if (!k1_parse(line, &next)) {
        k1_clear();
        return;
    }
    next.received_ms = (uint64_t)esp_timer_get_time() / 1000U;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_AIR48_ENABLED
    if (!next.valid || strcmp(next.state, "BOTH_HIGH") ||
        !air48_voltage(next.j7_uv, next.j8_uv) || !s_stm_k1.state ||
        next.seq - s_stm_k1.seq != 1U || next.ms - s_stm_k1.ms != 100U)
        preview_revoke_locked("k1_changed");
#endif
    /* A sampling failure may reuse the last sequence. Never retain its volts.
```

## 31. [wifi_link_main.c 2197~2203행](../../esp32_wifi_link/main/wifi_link_main.c#L2200-L2209) · k1_clear()

**역할**　수신한 전압 정보가 더 이상 유효하지 않을 때 캐시를 지운다.

**연결**　전압 수신 경로가 잠금 안에서 최신값을 폐기하고 시험 관리자에게 알린다.

**변경**　AS1에서 진행 중인 시험이 이전 전압을 계속 사용하지 않게 소유권을 회수한다.

**교체 범위**　수정 전 597f7d5c 기준 2197~2203행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
static void k1_clear(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_stm_k1 = (stm_k1_t){0};
#if TMR_AIR48_ENABLED
    preview_revoke_locked("k1_lost");
#endif
    pair41_drop_locked("RX");
    xSemaphoreGive(s_stm_lock);
}
```

## 32. [wifi_link_main.c 394~397행](../../esp32_wifi_link/main/wifi_link_main.c#L397-L400) · status_json()

**역할**　PC와 K1 화면에 제공할 상태 보고를 만든다.

**연결**　상대 확인 정보와 펌웨어 종류를 HTTP 및 WebSocket 구독자에게 제공한다.

**변경**　AIR048과 SENSOR의 이름 및 drive 값을 구분해 PC가 구동용 빌드를 식별하게 한다.

**교체 범위**　수정 전 597f7d5c 기준 394~397행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
    int more = snprintf(json + offset, capacity - offset,
        ",\"startup_reason\":\"%s\",\"pair41\":{\"mode\":\"" TMR_PAIR_NAME "\",\"state\":\"%s\","
        "\"stm\":%" PRIu32 ",\"ms\":%" PRIu32 ",\"age_ms\":%" PRIu64 ",\"drive\":" TMR_PAIR_DRIVE "}}",
        startup_detail, state, peer.stm, peer.ms, age);
```

## 33. [wifi_link_main.c 264~265행](../../esp32_wifi_link/main/wifi_link_main.c#L264-L268) · preview_step() · 빌드 검사

**역할**　사용할 시험 명령 처리기를 빌드할 때 제한한다.

**연결**　ESP32 전처리기가 기존 전용 처리 설정과 장애 주입 옵션을 읽는다.

**변경**　AS1에서 우회하는 일반 구동 경로나 부분 전송 시험 옵션을 허용하지 않는다.

**교체 범위**　수정 전 597f7d5c 기준 264~265행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#include "../../shared/sensor_pair.h"
#if TMR_AIR48_ENABLED && (!TMR_C41_SENSOR_ONLY || !TMR_ESP_DUTY_BENCH_ENABLED || WIFI_UART_PARTIAL_TEST_MODE)
#error "AS1 requires the exclusive link-only dispatcher and no fault injection"
#endif

```

## 34. [duty_page.inc 699~700행](../../esp32_wifi_link/main/ui/duty_page.inc#L702-L704) · PAGE · 끝

**역할**　기존 페이지의 문자열과 조건부 컴파일 영역을 닫는다.

**연결**　기존 화면을 정의하는 빌드 분기가 이 위치에서 끝난다.

**변경**　파일 시작의 AS1 분기에 대응하는 종료 지시자를 추가한다.

**교체 범위**　수정 전 597f7d5c 기준 699~700행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
    "</script>\n"
    "</html>\n";
#endif
```

## 35. [duty_page.inc 1~2행](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L5) · PAGE · 시작

**역할**　브라우저가 받을 시험 페이지를 선택한다.

**연결**　ESP32 HTTP 처리기가 빌드에 맞게 정의된 PAGE를 반환한다.

**변경**　AS1에서만 새 공중 시험 페이지를 포함한다.

**교체 범위**　수정 전 597f7d5c 기준 1~2행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#include "../../../shared/motor_bench.h"
#if TMR_AIR48_ENABLED
#include "air48.inc"
#else
static const char PAGE[] =
```

## 36. [k1_panel.inc 69~69행](../../esp32_wifi_link/main/ui/k1_panel.inc#L77-L81) · k1Panel.update() · 문구

**역할**　상대 확인 결과를 짧은 한국어 상태로 표시한다.

**연결**　상대 확인 상태에 대응하는 문구를 화면 요소에 붙인다.

**변경**　AS1에는 공중 전용 문구와 프로토콜 이름을 붙인다.

**교체 범위**　수정 전 597f7d5c 기준 69~69행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#if TMR_AIR48_ENABLED
    "      link.textContent+=' · 공중 전용 · AS1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#else
    "      link.textContent+=' · 센서 전용 · 구동 차단 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#endif
```

## 37. [k1_panel.inc 54~54행](../../esp32_wifi_link/main/ui/k1_panel.inc#L58-L62) · k1Panel.update() · 상대 식별

**역할**　현재 수신한 전압 보고의 송신 프로필을 확인한다.

**연결**　브라우저 수신기가 전송한 pair41 객체에서 mode와 drive를 확인한다.

**변경**　빌드와 맞는 메시지만 해당 상태 문구로 표시한다.

**교체 범위**　수정 전 597f7d5c 기준 54~54행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#if TMR_AIR48_ENABLED
    "    if(p&&p.mode==='AIR048'&&p.drive===true){\n"
#else
    "    if(p&&p.mode==='SENSOR'&&p.drive===false){\n"
#endif
```

## 38. [k1_panel.inc 14~14행](../../esp32_wifi_link/main/ui/k1_panel.inc#L14-L18) · k1Panel · 제목

**역할**　전단과 후단 전압을 보여 주는 패널의 제목을 표시한다.

**연결**　선택된 PAGE에 패널 문자열을 포함한다.

**변경**　AS1 탭에서는 C-48이라는 버전을 표시한다.

**교체 범위**　수정 전 597f7d5c 기준 14~14행을 포함해 교체한다. 다른 범위는 그대로 둔다.

```c
#if TMR_AIR48_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-48</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#else
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-41</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#endif
```

## 39. [air48.inc 1~1행](../../esp32_wifi_link/main/ui/air48.inc#L1-L181) · PAGE · ready() · start() · cancel() · tick() · ws.onmessage

**역할**　한쪽을 선택하고 직접 W를 누르는 동안만 유지 요청을 보내며 정지 근거를 표시한다.

**연결**　사용자 조작, 세션 번호, 일회용 번호, ESP32 상태가 입력이다. 시험 요청과 취소를 보내고 종료 기록은 JSON으로 남긴다.

**변경**　공중 고정 확인과 새 W 입력을 모두 요구한다. 창 이탈과 시간 초과 시 중단하고 증거가 없으면 정지 미확인으로 끝낸다.

**교체 범위**　새 파일 기준 1~1행의 빈 파일 전체를 아래 내용으로 작성한다.

```c
static const char PAGE[] =
    "<!doctype html>\n"
    "<html lang=\"ko\"><meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none';connect-src 'self';style-src 'unsafe-inline';script-src 'unsafe-inline'\">\n"
    "<title>C-48 · 공중 단측 전진</title>\n"
    "<style>\n"
    "*{box-sizing:border-box}body{background:#eff3f6;color:#163349;font:16px/1.5 system-ui,sans-serif;word-break:keep-all}\n"
    "main{width:min(96%,800px);margin:4vh auto}header{font-size:13px;font-weight:bold;color:#8c3e0b}\n"
    "h1{font-size:clamp(24px,4vw,32px);letter-spacing:-.04em;margin:8px 0 20px}\n"
    "article{background:white;border:1px solid #cfdee5;border-radius:14px;padding:20px;margin-bottom:14px}\n"
    "aside{background:#14334a;color:white;border-radius:14px;padding:20px}\n"
    ".row{display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:space-between}\n"
    "button,select{font:inherit;font-weight:650;padding:12px;border:1px solid #bacbd4;border-radius:10px;background:white;color:#15364d}\n"
    "button:disabled{opacity:.43}button:not(:disabled){cursor:pointer}#arm{background:#00695e;color:white;flex-grow:1}#stop{background:#b92e24;color:white;border:0}\n"
    "label{display:block;padding:12px 0}input{width:18px;height:18px;vertical-align:middle}output{font-size:20px;font-weight:bold;color:#97efe3}\n"
    "p{margin:12px 0}#meters{font-variant-numeric:tabular-nums}small{color:#4e6373}footer{padding-top:16px}\n"
    "</style>\n"
    "<main>\n"
    "<header>TRACKED MOBILE ROBOT　 /　 C-48　 /　 AS1</header>\n"
    "<h1>공중 단측 전진</h1>\n"
#include "k1_panel.inc"
    "<article>\n"
    "<div class=\"row\"><strong>고정 듀티 9% · 전진 5초</strong><small>한 번 기동할 때 한쪽만 시험</small></div>\n"
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 차체를 고정했고 두 궤도 주변이 비어 있습니다.</label>\n"
    "<div class=\"row\">\n"
    "<select id=\"side\" aria-label=\"시험할 궤도\" autocomplete=\"off\"><option value=\"\">궤도 선택</option><option value=\"L\">왼쪽만</option><option value=\"R\">오른쪽만</option></select>\n"
    "<button id=\"arm\" disabled>준비</button>\n"
    "</div>\n"
    "<p>준비 후 W를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
    "<small>전류와 온도는 기록합니다. 과전류·과열 자동 차단 기능은 없습니다.</small>\n"
    "</article>\n"
    "<aside>\n"
    "<div class=\"row\"><output id=\"result\">상태 수신 대기</output><button id=\"stop\" disabled>중단 · Space</button></div>\n"
    "<p id=\"meters\">출력과 속도 대기</p>\n"
    "<div id=\"detail\">정지 회신 대기</div>\n"
    "</aside>\n"
    "<footer class=\"row\"><small id=\"hint\">종료 후 시험 기록을 저장할 수 있습니다.</small><button id=\"save\" disabled>JSON 저장</button></footer>\n"
    "</main>\n"
    "<script>\n"
    "'use strict';\n"
    "const get=id=>document.getElementById(id), arm=get('arm'), side=get('side'), air=get('air');\n"
    "const stop=get('stop'), result=get('result'), save=get('save'), now=()=>performance.now();\n"
    "const ws=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws');\n"
    "const positive=v=>Number.isInteger(v)&&v>0&&v<=0xffffffff;\n"
    "const tags={L:'MXULF090050143',R:'MXURF090050167'};\n"
    "let view,epoch,at=0,prepared=0,held=false,live=false,ending=false,done=false;\n"
    "let q=0,awaiting=0,sentAt=0,begin=0,record=null,pressed=false,stopAt=0;\n"
    "air.checked=false;side.value='';\n"
    "function note(event,fields={}){\n"
    "  if(record)record.events.push({ms:Math.round(now()-begin),event,...fields});\n"
    "}\n"
    "function ready(){\n"
    "  return view&&view.phase==='WAIT'&&view.drive===true&&view.fresh===true&&\n"
    "    view.owner===0&&view.ticket===0&&positive(view.boot)&&positive(view.session)&&\n"
    "    view.left===0&&view.right===0&&view.lc===0&&view.rc===0&&\n"
    "    (positive(view.k44)||view.wait44===true)&&now()-at<150;\n"
    "}\n"
    "function draw(){\n"
    "  arm.disabled=!!(done||prepared||live||pressed||!air.checked||!tags[side.value]||!ready());\n"
    "  if(!done&&!live&&!prepared)result.textContent=ready()?'전압과 통신 확인됨':'준비 잠금 · 전압과 통신 확인 중';\n"
    "}\n"
    "function finish(text){\n"
    "  if(done)return;\n"
    "  done=true;held=false;stop.disabled=true;arm.disabled=true;\n"
    "  result.textContent=text;\n"
    "  if(record){\n"
    "    note('end',{text});record.result=text;save.disabled=false;\n"
    "  }\n"
    "}\n"
    "function lost(){\n"
    "  finish(live?'연결 종료 · 정지 미확인':'연결 종료');\n"
    "  ws.close();\n"
    "}\n"
    "function send(op,suffix){\n"
    "  if(ws.readyState!==1||ws.bufferedAmount)return lost();\n"
    "  awaiting=++q;sentAt=now();\n"
    "  try{ws.send('BV,'+op+',b='+epoch.boot+',s='+epoch.session+',q='+q+suffix)}\n"
    "  catch{return lost()}\n"
    "  note('request',{op,q});\n"
    "}\n"
    "function cancel(why){\n"
    "  held=false;\n"
    "  if(done||ending)return;\n"
    "  if(!live){\n"
    "    prepared=0;air.disabled=side.disabled=false;stop.disabled=true;draw();return;\n"
    "  }\n"
    "  ending=true;stopAt=now();note('stop',{why});\n"
    "  result.textContent='중단 요청 · 정지 확인 중';\n"
    "  send('RELEASE',',sel=1');\n"
    "}\n"
    "function start(){\n"
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44))return;\n"
    "  begin=now();live=true;\n"
    "  record={schema:48,utc:new Date().toISOString(),...epoch,events:[]};\n"
    "  result.textContent='시험 요청 전송';\n"
    "  send('AS1_W',',k='+view.k44+',p='+tags[epoch.side]);\n"
    "}\n"
    "arm.onclick=()=>{\n"
    "  if(arm.disabled||!air.checked||!tags[side.value]||pressed||!ready())return;\n"
    "  epoch={boot:view.boot,session:view.session,side:side.value};\n"
    "  air.disabled=side.disabled=arm.disabled=true;stop.disabled=false;prepared=now()+5000;\n"
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 선택 · W 입력 대기';\n"
    "};\n"
    "stop.onclick=()=>cancel('button');air.onchange=side.onchange=draw;\n"
    "window.addEventListener('keydown',e=>{\n"
    "  if(e.code==='Space'){e.preventDefault();cancel('space');return}\n"
    "  if(!e.isTrusted||e.code!=='KeyW'||e.repeat||pressed)return;\n"
    "  pressed=true;\n"
    "  if(e.ctrlKey||e.altKey||e.shiftKey||e.metaKey||document.hidden||\n"
    "     !document.hasFocus()||!prepared||now()>=prepared||!ready()||live||done)return draw();\n"
    "  held=true;start();\n"
    "});\n"
    "window.addEventListener('keyup',e=>{\n"
    "  if(e.code==='KeyW'){pressed=false;cancel('keyup');draw()}\n"
    "});\n"
    "window.addEventListener('blur',()=>cancel('blur'));\n"
    "document.addEventListener('visibilitychange',()=>{if(document.hidden)cancel('hidden')});\n"
    "window.addEventListener('pagehide',()=>{cancel('pagehide');ws.close()});\n"
    "ws.onopen=()=>ws.send('HELLO');ws.onclose=ws.onerror=lost;\n"
    "function tick(){\n"
    "  if(done)return;\n"
    "  if(ending){if(now()-stopAt>=1200)finish('정지 미확인');return}\n"
    "  if(live){\n"
    "    if(!held||!air.checked||side.value!==epoch.side||document.hidden||!document.hasFocus()||\n"
    "       now()-at>=200||now()-begin>=8500||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
    "  }else if(prepared&&(!ready()||now()>=prepared))cancel('expired');\n"
    "  else if(!prepared)draw();\n"
    "}\n"
    "setInterval(tick,25);\n"
    "ws.onmessage=e=>{\n"
    "  let x;\n"
    "  try{x=JSON.parse(e.data)}catch{return lost()}\n"
    "  if(!x||typeof x!=='object')return lost();\n"
    "  if(x.source==='STM_UART'||x.source==='ESP_ONLY'){k1Panel.update(x);return}\n"
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
    "  tick();\n"
    "  if((prepared||live)&&(x.boot!==epoch.boot||x.session!==epoch.session))return lost();\n"
    "  if(x.kind==='pv_ack'){\n"
    "    if(!live)return;\n"
    "    note('ack',{q:x.q,accepted:x.accepted});\n"
    "    if(ending)return;\n"
    "    if(!awaiting||x.q!==awaiting||x.accepted!==true)return cancel('rejected');\n"
    "    awaiting=0;return;\n"
    "  }\n"
    "  at=now();view=x;\n"
    "  get('meters').textContent='좌 / 우　'+x.left+' / '+x.right+' ‰　 ·　 '+x.lc+' / '+x.rc+' CPS';\n"
    "  if(!live){\n"
    "    if(prepared&&!ready())return cancel('inputs');\n"
    "    draw();start();return;\n"
    "  }\n"
    "  if(x.phase==='WAIT'&&awaiting===1)return;\n"
    "  if(x.drive!==true||x.owner!==epoch.session||x.sel!==1||x.ticket!==0||\n"
    "      x.target!==(epoch.side==='L'?1:2)||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
    "  note('state',x);\n"
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인');\n"
    "  if(x.phase==='LINK_STOP'){\n"
    "    if(!ending)stopAt=now();\n"
    "    ending=true;result.textContent='출력 종료 · 정지 확인 중';return;\n"
    "  }\n"
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
    "    const p=x.proof47,u=v=>Number.isInteger(v)&&v>=0&&v<=0xffffffff;\n"
    "    if(!p||p.stage!==3||!positive(p.stm)||!positive(p.stop)||![p.ack,p.first,p.second].every(u)||\n"
    "       ((p.first-p.ack)>>>0)>=400||((p.second-p.first)>>>0)!==100||\n"
    "       x.left!==0||x.right!==0||x.lc!==0||x.rc!==0)return finish('정지 미확인');\n"
    "    get('detail').textContent='DISARM #'+p.stop+' · 회신과 정지 표본 2건 확인';\n"
    "    return finish(x.phase==='LINK_OK'?'완료 · 정지 확인':'중단 · 정지 확인 · '+x.reason);\n"
    "  }\n"
    "  if(x.phase!=='LINK'||!x.fresh)return cancel('state');\n"
    "  if(ending)return;\n"
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 전진 시험 · W 유지';\n"
    "  get('detail').textContent='STM32 회신 '+x.echoes+'건';\n"
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('AS1_HOLD',',k='+x.k44+',sel=1');\n"
    "};\n"
    "save.onclick=()=>{\n"
    "  if(!done||!record)return;\n"
    "  const a=document.createElement('a');\n"
    "  a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));\n"
    "  a.download='TMR_C48_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
    "};\n"
    "</script></html>\n";
```
