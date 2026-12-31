# AIR182 · 공중에서 오른쪽 궤도만 후진하는 수동 시험

**현재 상태**　[12월 28일 실측](../../../assets/logs/sensor_design/2026-12-28_sensor_link_182/README.md)에서 왼쪽은 0%, 오른쪽은 첫 −12%에서 후진했다. 화면은 ‘정지 미확인’으로 끝났고 후속 조회에서 양쪽 PWM과 속도 0을 확인했다. 아래 코드는 이미 작업 폴더에 반영했다.

## 왜 오른쪽을 따로 보는가

[MAN181 실측 4회차](../../../assets/logs/sensor_design/2026-12-28_sensor_link_181/manual_GD4/README.md)에서 공중으로 들어 올린 차체의 왼쪽이 속도 한계에 먼저 도달했다. 오른쪽은 두 카운트 진행한 뒤 거의 원위치였다. 그 뒤 사용자가 드라이버 버튼으로 구동했다고 설명했다. [이전 기록](../../../assets/logs/sensor_design/2026-12-28_sensor_link_181/manual_GD4/after.jsonl)과 [후속 기록](../../../assets/logs/sensor_design/2026-12-28_sensor_link_181/manual_GD4/button_followup.jsonl) 사이에서 오른쪽 누계가 960카운트 감소했다. 이 구간에는 연속 기록이 없어 누른 버튼·순서·속도·PWM 파형은 알 수 없다. 버튼 조작과 STM32의 TIM4 출력은 구분해야 한다.

이번에는 **왼쪽을 0%로 고정**하고 오른쪽에 기존 MAN181과 같은 후진 명령을 준다. 과거 [공중 단독 후진](../../../assets/logs/sensor_design/2026-12-21_sensor_link_154/README.md)에서 12%로 진행한 기록이 있다. 12%는 이번 비교의 시작값이다. 현재의 최소 기동값은 미확정이다.

## 조작과 판정

| 구간 | 동작 |
|---|---|
| 모드 선택 | 빌드에서 AIR182를 단독 선택한다. 양쪽 기동 확인은 AIR182, UART는 AR1, 시험 태그는 A182S120200RGT다. 이전 AS1·GD4 요청은 거절한다. |
| 준비 | 공중 고정 확인과 ‘오른쪽만 후진’ 선택 후 준비를 누른다. 준비한 뒤 새로 누른 S만 받는다. W와 D는 이 화면의 구동 키가 아니다. |
| 시작 | 브라우저가 AR1_S를 보낸다. ESP32의 SEL → ARM → ZERO → START, STM32의 약 400 ms 정지 대기와 유효한 유지 요청을 거쳐 좌 0‰·우 −120‰로 시작한다. |
| 조절 | S를 유지하며 ↑·↓ 또는 버튼을 한 번 누를 때마다 오른쪽 듀티 크기가 12~20% 범위에서 1%p씩 바뀐다. 앞선 값이 적용된 뒤에만 다음 입력을 받는다. 자동 증량과 속도 PI는 없다. |
| 수동 종료 | S를 놓거나 Space·종료 버튼을 누르면 RELEASE 후 DISARM으로 이어진다. 화면의 ‘수동 종료 · 정지 확인’은 정지 회신과 100 ms 간격의 정지 표본 2건을 확인한 경우에만 표시한다. |
| 별도 차단 | 왼쪽 카운트나 속도 변화, 출력 불일치, S0, 입력 만료, 전압·센서·통신 이상, 표본 불일치, 절대 속도 1,000 CPS 이상 또는 시작점 대비 절대 순변위 2,100카운트 이상이면 중단한다. 유효한 구동 교환은 최대 4,095건이다. |

기존 AIR048은 단측 전진 고정 듀티와 500 ms 기동 판정을 유지한다. AIR182는 같은 전압 감시와 정지 확인 경로에서 MAN181의 수동 갱신을 사용한다. 오른쪽 저속·무반응·잠깐의 반대 부호와 좌우 편차는 기록한다. 오른쪽이 계속 멎어 있어도 유효한 유지 명령이 들어오면 출력이 남는다. 브라우저 상태 갱신 기한은 200 ms, STM32 명령 유효시간은 300 ms다.

**주의**　과전류·과열 자동 차단이 없다. [TI SLVAFQ3 1쪽 Introduction](https://www.ti.com/lit/ab/slvafq3/slvafq3.pdf#page=1)은 구속 중 과도한 구동에 따른 발열과 기계적 부담을 설명한다. 걸림·이상음·지속적인 방향 이상·발열 시 즉시 입력을 놓고 S0 잠금·S1 OFF로 차단한다. 화면의 PWM 0은 물리적 전원 분리를 증명하지 않는다.

## 어떤 기록으로 판단하는가

- 브라우저의 `TMR_AIR182_*.json`에는 시험 설정과 `set` 입력, `hold` 전송, `state` 표본, 종료 근거가 들어간다. `liftedCheck`는 사용자 체크 여부다. `state.left/right`는 STM32 보고값(‰)이다. 같은 STM32 `tick`은 한 번만 센다.
- 오른쪽 후진 시 원본 `counts[1]`은 감소하고 `rc`는 음수가 예상된다. USB 종료행 `dr`은 후진을 양수로 환산한 마지막 검증 표본이다. `dl`은 0이어야 한다. `idle_moved`로 중단될 때는 차단을 일으킨 표본이 요약에 들어가기 전일 수 있다. `last_pm`은 오른쪽 마지막 지령의 절댓값이다.
- 이후 실물에서 구분할 항목은 좌 0·우 음수 적용, J4 전류 변화, 오른쪽 누계와 실제 회전, 종료 후 두 궤도 정지다. PWM과 전류가 있어도 카운트가 멎으면 전기·기계 원인을 더 구분해야 한다. 눈으로 회전이 보이는데 카운트가 멎으면 엔코더 경로를 우선 확인한다. TIM4 비교값만으로 드라이버 입력 파형을 확정할 수 없다.

## PC 검증

PC 모의·회귀 검사 507건 통과. 위 실측에서는 시작 듀티에서의 단독 후진을 확인했다. 이번 회차의 전류와 STM32 USB 종료 사유는 미확인이다.

[공통 모의 시험](../manual_181/test_manual.py)은 두 보드의 C 처리 함수와 실제 페이지를 PC에서 연결한다. 메모리로 대체한 TIM4의 모든 왼쪽 쓰기가 0이어야 한다. 오른쪽 무반응과 두 카운트 뒤 복귀를 넣어도 사용자가 다음 단계를 선택할 수 있어야 한다. 키 해제·Space·종료 버튼·창 이탈·통신 만료·잘못된 부호와 왼쪽 출력도 검사한다. 정지 표본의 왼쪽 PWM이 0이 아니면 ‘정지 미확인’으로 남아야 한다.

`03_Firmware`에서 실행한다.

```sh
python3 -m pytest -q -p no:cacheprovider tests/manual_181/test_manual.py tests/ground_pi_179/pivot_cases.py tests/ground_ramp_180/ramp_cases.py tests/air_drive_c48/test_c48.py ../04_PC_Serial_Control/tests/test_monitor_c46.py
```

## 함수별 변경 내역

원본은 변경 전 로컬 파일 기준이다. 각 링크는 반영된 소스 위치로 연결한다. 같은 파일의 교체 범위는 아래쪽부터 제시한다. 마지막 두 항목은 현재 PC의 임시 빌드 설정이다. 다른 프로젝트에 기본으로 적용되지 않는다.

- [1. shared / air48.h](#f1)
- [2. shared / link44.h](#f2)
- [3. Src / ground179.inc](#f3)
- [4. Src / air48.inc](#f4)
- [5. bench / bench_ws_parser.inc](#f5)
- [6. bench / bench_owner.inc](#f6)
- [7. bench / bench_web.inc](#f7)
- [8. bench / link44.inc](#f8)
- [9. ui / k1_panel.inc](#f9)
- [10. ui / air48.inc](#f10)
- [11. tools / monitor_c46.py](#f11)
- [12. tools / monitor_c46.html](#f12)
- [13. tools / stm32_intellisense.py](#f13)
- [14. stm32_uart_mvp / .cproject](#f14)
- [15. main / CMakeLists.txt](#f15)

<a id="f1"></a>

## 1. shared / air48.h

### 1.1　GD1 태그

[air48.h 기존 97~105행 · 반영 후 122~130행](../../../03_Firmware/shared/air48.h#L122-L130)

<details>
<summary>기존 코드</summary>

```c
#elif TMR_GROUND179_ENABLED
#define TMR_PAIR_NAME "GND179"
#define TMR_EXCHANGE "GD1"
#define TMR_SELECT "BV,GD1_D"
#define TMR_HOLD "BV,GD1_HOLD"
#define TMR_PAIR_DRIVE "true"
#define G179_TAG "G179D12040005S"
#define TMR_PIVOT_TAG G179_TAG
_Static_assert(sizeof(G179_TAG) == 15, "GD1 selection size");
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　기존 PI 제어의 식별자를 선언한다.

**연결**　구형 GD1 모드에서 공통 태그 검사기로 전달한다.

**변경**　같은 식별자 이름을 사용해 모드별 중복 코드를 줄인다. GD1 문자열은 그대로다.

**교체 범위**　[air48.h 기존 97~105행](../../../03_Firmware/shared/air48.h#L122-L130) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#elif TMR_GROUND179_ENABLED
#define TMR_PAIR_NAME "GND179"
#define TMR_EXCHANGE "GD1"
#define TMR_SELECT "BV,GD1_D"
#define TMR_HOLD "BV,GD1_HOLD"
#define TMR_PAIR_DRIVE "true"
#define G179_TAG "G179D12040005S"
#define TMR_AXIS_TAG G179_TAG
_Static_assert(sizeof(G179_TAG) == 15, "GD1 selection size");
```

</details>

### 1.2　GD2 태그

[air48.h 기존 75~84행 · 반영 후 100~109행](../../../03_Firmware/shared/air48.h#L100-L109)

<details>
<summary>기존 코드</summary>

```c
#define TMR_PAIR_NAME "GND180"
#define TMR_EXCHANGE "GD2"
#define TMR_SELECT "BV,GD2_D"
#define TMR_HOLD "BV,GD2_HOLD"
#define TMR_PAIR_DRIVE "true"
#define TMR_PIVOT_TAG "G180D120200M50"
enum { G180_STEP = 10, G180_CAP = 200, G180_HALF_MS = 25, G180_MIN = 5,
       G180_LEVELS = 9, G180_LIMIT_MS = 500, G180_LEVEL_MS = 2 * G180_HALF_MS };
_Static_assert(sizeof(TMR_PIVOT_TAG) == 15 && G179_START + (G180_LEVELS - 1) * G180_STEP == G180_CAP &&
               G180_LEVELS <= 9 && G180_LEVEL_MS * G180_LEVELS < G180_LIMIT_MS, "GD2 ramp");
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　단계별 기동 측정판의 식별자를 선언한다.

**연결**　공통 태그 검사기와 GD2 응답 해석기가 읽는다.

**변경**　공중 단독 시험과 공유하는 이름을 TMR_AXIS_TAG로 바꾼다. 기존 문자열과 길이는 유지한다.

**교체 범위**　[air48.h 기존 75~84행](../../../03_Firmware/shared/air48.h#L100-L109) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#define TMR_PAIR_NAME "GND180"
#define TMR_EXCHANGE "GD2"
#define TMR_SELECT "BV,GD2_D"
#define TMR_HOLD "BV,GD2_HOLD"
#define TMR_PAIR_DRIVE "true"
#define TMR_AXIS_TAG "G180D120200M50"
enum { G180_STEP = 10, G180_CAP = 200, G180_HALF_MS = 25, G180_MIN = 5,
       G180_LEVELS = 9, G180_LIMIT_MS = 500, G180_LEVEL_MS = 2 * G180_HALF_MS };
_Static_assert(sizeof(TMR_AXIS_TAG) == 15 && G179_START + (G180_LEVELS - 1) * G180_STEP == G180_CAP &&
               G180_LEVELS <= 9 && G180_LEVEL_MS * G180_LEVELS < G180_LIMIT_MS, "GD2 ramp");
```

</details>

### 1.3　manual_left_pm · g181_action

[air48.h 기존 51~73행 · 반영 후 59~98행](../../../03_Firmware/shared/air48.h#L59-L98)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND181_ENABLED
#define TMR_PAIR_NAME "MAN181"
#define TMR_EXCHANGE "GD4"
#define TMR_SELECT "BV,GD4_D"
#define TMR_HOLD "BV,GD4_HOLD"
#define TMR_PAIR_DRIVE "true"
#define TMR_PIVOT_TAG "G181D120200MAN"
enum { G181_MIN = 12,
       G181_MAX = 20 };
_Static_assert(sizeof(TMR_PIVOT_TAG) == 15 && G181_MIN * 10 == G179_START &&
               G181_MAX == 20, "GD4 manual range");

/* D12A .. D20I. Only commands from the current session may use these. */
static inline bool g181_action(char out[5], unsigned pct)
{
    if (pct < G181_MIN || pct > G181_MAX) return false;
    out[0] = 'D';
    out[1] = (char)('0' + pct / 10U);
    out[2] = (char)('0' + pct % 10U);
    out[3] = (char)('A' + pct - G181_MIN);
    out[4] = 0;
    return true;
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　사용자 듀티에서 좌측 출력과 UART 유지 명령을 만든다.

**연결**　ESP32가 만드는 네 글자 명령을 STM32가 같은 함수로 대조한다.

**변경**　오른쪽 후진에는 S12A~S20I, 지면 우회전에는 D12A~D20I를 사용한다. 같은 12% 요청에서도 AIR182의 왼쪽 값은 항상 0이다.

**교체 범위**　[air48.h 기존 51~73행](../../../03_Firmware/shared/air48.h#L59-L98) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_MANUAL_ENABLED
#define TMR_PAIR_DRIVE "true"
#if TMR_AIR182_ENABLED
#define TMR_PAIR_NAME "AIR182"
#define TMR_EXCHANGE "AR1"
#define TMR_SELECT "BV,AR1_S"
#define TMR_HOLD "BV,AR1_HOLD"
#define TMR_AXIS_TAG "A182S120200RGT"
#define TMR_MANUAL_KEY 'S'
#else
#define TMR_PAIR_NAME "MAN181"
#define TMR_EXCHANGE "GD4"
#define TMR_SELECT "BV,GD4_D"
#define TMR_HOLD "BV,GD4_HOLD"
#define TMR_AXIS_TAG "G181D120200MAN"
#define TMR_MANUAL_KEY 'D'
#endif

/* The right duty magnitude is the reference for both manual profiles. */
static inline int manual_left_pm(int pm)
{
    return TMR_AIR182_ENABLED ? 0 : pm;
}

enum { G181_MIN = 12,
       G181_MAX = 20 };
_Static_assert(sizeof(TMR_AXIS_TAG) == 15 && G181_MIN * 10 == G179_START &&
               G181_MAX == 20, "manual range");

/* D12A .. D20I or S12A .. S20I. Only commands from the current session may use these. */
static inline bool g181_action(char out[5], unsigned pct)
{
    if (pct < G181_MIN || pct > G181_MAX) return false;
    out[0] = TMR_MANUAL_KEY;
    out[1] = (char)('0' + pct / 10U);
    out[2] = (char)('0' + pct % 10U);
    out[3] = (char)('A' + pct - G181_MIN);
    out[4] = 0;
    return true;
}
```

</details>

### 1.4　빌드 모드와 공통 제어 분기

[air48.h 기존 21~40행 · 반영 후 21~48행](../../../03_Firmware/shared/air48.h#L21-L48)

<details>
<summary>기존 코드</summary>

```c
#ifndef TMR_GROUND181_ENABLED
#define TMR_GROUND181_ENABLED 0
#endif
#if (TMR_GROUND179_ENABLED != 0 && TMR_GROUND179_ENABLED != 1) || \
    (TMR_GROUND180_ENABLED != 0 && TMR_GROUND180_ENABLED != 1) || \
    (TMR_GROUND181_ENABLED != 0 && TMR_GROUND181_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED + TMR_GROUND180_ENABLED + TMR_GROUND181_ENABLED + TMR_AIR48_ENABLED > 1)
#error "Select at most one drive profile"
#endif
#define TMR_PIVOT_ENABLED (TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED)

#define TMR_DRIVE_LINK_ENABLED (TMR_AIR48_ENABLED || TMR_PIVOT_ENABLED)

#if TMR_PIVOT_ENABLED
enum { G179_START = 120, G179_CAP = 100, G179_GOAL = 400,
       G179_SECONDS = 5, G179_MAX_CPS = 1000, G179_DISTANCE = 2100, G179_SKEW = 100 };
#endif
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
/* GD2 and GD4. Subtract in the unsigned domain to handle extreme raw counts
 * without signed overflow. Orient the right track by swapping the inputs. */
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　컴파일할 구동 모드를 하나로 제한한다.

**연결**　두 보드가 같은 헤더를 읽어 전압 감시가 있는 실행 경로를 선택한다.

**변경**　공중 후진을 별도 옵션으로 추가한다. 수동 명령 처리와 축별 검사는 함께 쓰고 카펫 시험 선택은 분리한다. 상충하는 설정은 컴파일 오류로 처리한다.

**교체 범위**　[air48.h 기존 21~40행](../../../03_Firmware/shared/air48.h#L21-L48) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#ifndef TMR_GROUND181_ENABLED
#define TMR_GROUND181_ENABLED 0
#endif
#ifndef TMR_AIR182_ENABLED
#define TMR_AIR182_ENABLED 0
#endif
#if (TMR_AIR182_ENABLED != 0 && TMR_AIR182_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED != 0 && TMR_GROUND179_ENABLED != 1) || \
    (TMR_GROUND180_ENABLED != 0 && TMR_GROUND180_ENABLED != 1) || \
    (TMR_GROUND181_ENABLED != 0 && TMR_GROUND181_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED + TMR_GROUND180_ENABLED + TMR_GROUND181_ENABLED + \
     TMR_AIR48_ENABLED + TMR_AIR182_ENABLED > 1)
#error "Select at most one drive profile"
#endif
#define TMR_PIVOT_ENABLED (TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED)

/* AIR182 shares the command/feedback loop, never the pivot output pair. */
#define TMR_MANUAL_ENABLED (TMR_GROUND181_ENABLED || TMR_AIR182_ENABLED)
#define TMR_AXIS_CONTROL_ENABLED (TMR_PIVOT_ENABLED || TMR_AIR182_ENABLED)
#define TMR_DRIVE_LINK_ENABLED (TMR_AIR48_ENABLED || TMR_AXIS_CONTROL_ENABLED)

#if TMR_AXIS_CONTROL_ENABLED
enum { G179_START = 120, G179_CAP = 100, G179_GOAL = 400,
       G179_SECONDS = 5, G179_MAX_CPS = 1000, G179_DISTANCE = 2100, G179_SKEW = 100 };
#endif
#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
/* GD2, GD4 and AR1. Subtract in the unsigned domain to handle extreme raw counts
 * without signed overflow. Orient the right track by swapping the inputs. */
```

</details>

<a id="f2"></a>

## 2. shared / link44.h

### 2.1　LINK44_COUNT · link44_tag

[link44.h 기존 12~28행 · 반영 후 12~28행](../../../03_Firmware/shared/link44.h#L12-L28)

<details>
<summary>기존 코드</summary>

```c
enum { LINK44_SIZE = 96, LINK44_LEASE = 300, LINK44_SPAN = 4096,
       /* Reserve base + 4095 for DISARM. */
       LINK44_COUNT = TMR_GROUND181_ENABLED ? LINK44_SPAN - 1 :
                      (TMR_DRIVE_LINK_ENABLED ? 96 : 45) };
typedef struct {
    uint32_t esp, stm, session, base, offer;
    char tag[15];
} link44_id_t;

static inline bool link44_tag(const char *tag)
{
#if TMR_PIVOT_ENABLED
    return !strcmp(tag, TMR_PIVOT_TAG);
#else
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
#endif
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　해당 모드의 교환 횟수와 허용된 태그를 검사한다.

**연결**　UART 형식 검사와 웹 선택 요청 검사가 공통으로 호출한다.

**변경**　두 수동 모드가 4,095회와 별도 DISARM 번호를 공유한다. AIR182는 전용 태그 하나만 받는다.

**교체 범위**　[link44.h 기존 12~28행](../../../03_Firmware/shared/link44.h#L12-L28) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
enum { LINK44_SIZE = 96, LINK44_LEASE = 300, LINK44_SPAN = 4096,
       /* Reserve base + 4095 for DISARM. */
       LINK44_COUNT = TMR_MANUAL_ENABLED ? LINK44_SPAN - 1 :
                      (TMR_DRIVE_LINK_ENABLED ? 96 : 45) };
typedef struct {
    uint32_t esp, stm, session, base, offer;
    char tag[15];
} link44_id_t;

static inline bool link44_tag(const char *tag)
{
#if TMR_AXIS_CONTROL_ENABLED
    return !strcmp(tag, TMR_AXIS_TAG);
#else
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
#endif
}
```

</details>

<a id="f3"></a>

## 3. Src / ground179.inc

### 3.1　g179_observe · 편차

[ground179.inc 기존 160~166행 · 반영 후 165~171행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L165-L171)

<details>
<summary>기존 코드</summary>

```c
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
#if !TMR_GROUND181_ENABLED
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
#endif
    if (pending_irq) return NULL;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　두 축의 변위 차이에 대한 적용 조건을 고른다.

**연결**　시작점 기준 진행량을 갱신한 다음 검사한다.

**변경**　우측만 회전하면 좌우 차이가 당연히 커진다. 두 수동 시험에서는 편차로 차단하지 않는다. 각 축의 절대 속도와 변위 제한은 유지한다.

**교체 범위**　[ground179.inc 기존 160~166행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L165-L171) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
#if !TMR_MANUAL_ENABLED
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
#endif
    if (pending_irq) return NULL;
```

</details>

### 3.2　g179_observe · 표본 검사

[ground179.inc 기존 104~136행 · 반영 후 105~141행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L105-L141)

<details>
<summary>기존 코드</summary>

```c
/* In GD4, slow, zero, reverse and unequal counts are observations.
 * Every profile still checks the encoder sample, travel and absolute speed. */
static const char *g179_observe(encoder_sample_t e, uint32_t now, bool pending_irq)
{
    const bool run = air48.phase == A48_RUN, coast = air48.phase >= A48_COAST;
    const bool moving = run || coast;
    const int64_t raw[2] = {e.left_count, e.right_count};
    const int64_t origin[2] = {dry44.left, dry44.right};
    const int64_t cps[2] = {s_left_cps, -(int64_t)s_right_cps};
    g179_pos_t pos[2];
    bool changed = false;
    const uint32_t tick = air48.left_ms, dt = tick - g179.window;
    const bool window = moving && dt;
    if (window && (e.sample_ms != tick || dt < 100U || dt > 120U)) return "window";
#if TMR_GROUND180_ENABLED
    if (run && now - air48.on >= G180_LIMIT_MS) return "ramp_timeout";
#elif TMR_GROUND179_ENABLED
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
#endif
    if (pending_irq) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
    }
    for (unsigned i = 0; i < 2; ++i) {
        g179_axis_t *a = &g179.axis[i];
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
        if (!g180_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
#else
        if (i ? raw[i] > origin[i] : raw[i] < origin[i]) return "reverse";
        const uint64_t distance = i ? (uint64_t)origin[i] - (uint64_t)raw[i] :
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　엔코더 시각, 기준점과 속도를 대조한다.

**연결**　air48_guard가 두 엔코더를 넘기고 오류가 있으면 air48_trip으로 차단한다.

**변경**　공중에서 정지해야 하는 왼쪽은 카운트나 속도가 달라지면 idle_moved로 남긴다. 오른쪽의 저속과 정체는 관측값으로 남긴다.

**교체 범위**　[ground179.inc 기존 104~136행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L105-L141) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
/* In manual mode a slow or stationary driven track is an observation.
 * Every profile still checks the encoder sample, travel and absolute speed. */
static const char *g179_observe(encoder_sample_t e, uint32_t now, bool pending_irq)
{
    const bool run = air48.phase == A48_RUN, coast = air48.phase >= A48_COAST;
    const bool moving = run || coast;
    const int64_t raw[2] = {e.left_count, e.right_count};
    const int64_t origin[2] = {dry44.left, dry44.right};
    const int64_t cps[2] = {s_left_cps, -(int64_t)s_right_cps};
    g179_pos_t pos[2];
    bool changed = false;
    const uint32_t tick = air48.left_ms, dt = tick - g179.window;
    const bool window = moving && dt;
    if (window && (e.sample_ms != tick || dt < 100U || dt > 120U)) return "window";
#if TMR_GROUND180_ENABLED
    if (run && now - air48.on >= G180_LIMIT_MS) return "ramp_timeout";
#elif TMR_GROUND179_ENABLED
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
#endif
#if TMR_AIR182_ENABLED
    /* With the chassis lifted, the unpowered left track must stay still. */
    if (raw[0] != origin[0] || cps[0]) return "idle_moved";
#endif
    if (pending_irq) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
    }
    for (unsigned i = 0; i < 2; ++i) {
        g179_axis_t *a = &g179.axis[i];
#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
        if (!g180_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
#else
        if (i ? raw[i] > origin[i] : raw[i] < origin[i]) return "reverse";
        const uint64_t distance = i ? (uint64_t)origin[i] - (uint64_t)raw[i] :
```

</details>

### 3.3　g181_log

[ground179.inc 기존 54~64행 · 반영 후 55~65행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L55-L65)

<details>
<summary>기존 코드</summary>

```c
/* Final summary. The continuous TEL stream is the applied-duty trace. */
static int g181_log(char *dst, unsigned size)
{
    return snprintf(dst, size,
        "MAN181,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "changes=%u,last_pm=%d,dl=%ld,dr=%ld\r\n",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        g179.updates, g179.axis[0].applied,
        (long)g179.axis[0].progress, (long)g179.axis[1].progress);
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　시험 종료 시 USB 요약 한 줄을 생성한다.

**연결**　air48_log가 가져가고 PC가 모드명·최종 듀티·변위를 판독한다.

**변경**　왼쪽 값 0을 우측 최종 듀티로 오인하지 않도록 오른쪽 크기를 저장하고 빌드 식별자를 붙인다.

**교체 범위**　[ground179.inc 기존 54~64행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L55-L65) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
/* Final summary. The continuous TEL stream is the applied-duty trace. */
static int g181_log(char *dst, unsigned size)
{
    return snprintf(dst, size,
        TMR_PAIR_NAME ",base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "changes=%u,last_pm=%d,dl=%ld,dr=%ld\r\n",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        g179.updates, g179.axis[1].applied,
        (long)g179.axis[0].progress, (long)g179.axis[1].progress);
}
```

</details>

### 3.4　g181_keep

[ground179.inc 기존 30~52행 · 반영 후 30~53행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L30-L53)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#elif TMR_GROUND181_ENABLED
_Static_assert(G181_MAX * 10 <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE, "GD4 PWM cap");

/* Accept an absolute, checked pair only in a live KEEP. Repeated requests
 * hold the same level. Only air48_start may write after draining RX. */
static bool g181_keep(const char *line, size_t len, unsigned index)
{
    if (len < 5U || line[0] != 'D' || line[1] < '0' || line[1] > '9' ||
        line[2] < '0' || line[2] > '9') return false;
    const unsigned pct = 10U * (unsigned)(line[1] - '0') + (unsigned)(line[2] - '0');
    if (!g181_action(g179.reply, pct) ||
        !air48_match(g179.reply, line, len, &dry44.id, index, dry44.stamp, false))
        return false;
    if (air48.phase == A48_REST) return pct == G181_MIN;
    if (air48.phase != A48_RUN) return false;
    const int pm = (int)pct * 10, change = pm - g179.axis[0].applied;
    if (change < -10 || change > 10) return false;
    g179.axis[0].next = g179.axis[1].next = pm;
    g179.pending = change != 0;
    return true;
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　현재 세션의 유효한 유지 요청만 해석한다.

**연결**　link44_request가 전달한 키와 듀티를 확인한 뒤 다음 출력을 예약한다.

**변경**　기존 왼쪽 기준으로는 왼쪽 0에서 첫 변경을 계산할 수 없다. 오른쪽 절댓값에서 한 단계만 허용하고 왼쪽은 프로필에 맞춰 별도로 예약한다.

**교체 범위**　[ground179.inc 기존 30~52행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L30-L53) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#elif TMR_MANUAL_ENABLED
_Static_assert(G181_MAX * 10 <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE, "manual PWM cap");

/* Accept an absolute, checked pair only in a live KEEP. Repeated requests
 * hold the same level. Only air48_start may write after draining RX. */
static bool g181_keep(const char *line, size_t len, unsigned index)
{
    if (len < 5U || line[0] != TMR_MANUAL_KEY || line[1] < '0' || line[1] > '9' ||
        line[2] < '0' || line[2] > '9') return false;
    const unsigned pct = 10U * (unsigned)(line[1] - '0') + (unsigned)(line[2] - '0');
    if (!g181_action(g179.reply, pct) ||
        !air48_match(g179.reply, line, len, &dry44.id, index, dry44.stamp, false))
        return false;
    if (air48.phase == A48_REST) return pct == G181_MIN;
    if (air48.phase != A48_RUN) return false;
    const int pm = (int)pct * 10, change = pm - g179.axis[1].applied;
    if (change < -10 || change > 10) return false;
    g179.axis[0].next = manual_left_pm(pm);
    g179.axis[1].next = pm;
    g179.pending = change != 0;
    return true;
}
```

</details>

### 3.5　g179_pos_t · g179

[ground179.inc 기존 1~28행 · 반영 후 1~28행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L1-L28)

<details>
<summary>기존 코드</summary>

```c
/* GD1 PI, GD2 ramp, GD4 manual duty. Only the voltage-guarded dispatcher. */
_Static_assert(G179_START <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G179_CAP == GROUND_PI_MAX_PM && G179_GOAL == GROUND_TURN_CPS &&
               G179_SECONDS == GROUND_TURN_SECONDS, "GD1 profile");

#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
typedef int32_t g179_pos_t;
#else
typedef uint32_t g179_pos_t;
#endif

typedef struct {
    g179_pos_t progress, anchor;
    uint32_t peak, back;
    int32_t cps, integral;
    int applied, next;
} g179_axis_t;

static struct {
    g179_axis_t axis[2];
    uint32_t window, pending_ms, first_ms;
    unsigned good, updates, first[2];
    bool seen, pending;
#if TMR_GROUND181_ENABLED
    unsigned start_rx_index;
    char reply[5];
#endif
} g179;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　두 엔코더의 진행량과 다음 출력·명령 상태를 보관한다.

**연결**　g181_keep가 예약한 값은 air48_start에서 적용한다.

**변경**　AR1도 부호가 있는 위치와 회신 버퍼를 사용한다. 반대 부호의 작은 변화가 큰 양수로 해석되지 않는다.

**교체 범위**　[ground179.inc 기존 1~28행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L1-L28) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
/* GD1 PI, GD2 ramp, GD4 / AR1 manual duty. Only the voltage-guarded dispatcher. */
_Static_assert(G179_START <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G179_CAP == GROUND_PI_MAX_PM && G179_GOAL == GROUND_TURN_CPS &&
               G179_SECONDS == GROUND_TURN_SECONDS, "GD1 profile");

#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
typedef int32_t g179_pos_t;
#else
typedef uint32_t g179_pos_t;
#endif

typedef struct {
    g179_pos_t progress, anchor;
    uint32_t peak, back;
    int32_t cps, integral;
    int applied, next;
} g179_axis_t;

static struct {
    g179_axis_t axis[2];
    uint32_t window, pending_ms, first_ms;
    unsigned good, updates, first[2];
    bool seen, pending;
#if TMR_MANUAL_ENABLED
    unsigned start_rx_index;
    char reply[5];
#endif
} g179;
```

</details>

<a id="f4"></a>

## 4. Src / air48.inc

### 4.1　link44_request · ZERO와 수동 종료

[air48.inc 기존 540~558행 · 반영 후 544~562행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L544-L562)

<details>
<summary>기존 코드</summary>

```c
    } else if (index == 2U) {
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) goto reject;
#if TMR_PIVOT_ENABLED
        /* Left forward and right reverse both use RESET. Settle at zero. */
        motor_output_stop_all();
        if (!air48_pwm(0, 0)) goto reject;
#else
        if (motor_output_set_signed(0, 0) != HAL_OK) goto reject;
#endif
        air48.phase = A48_ZERO;
    } else if (index == 3U) {
        air48.phase = A48_REST;
        air48.since = now;
#if TMR_GROUND180_ENABLED
    } else if (air48.phase == A48_RUN) {
        action = g180_levels('P');
#endif
#if !TMR_GROUND181_ENABLED
    } else if (air48.phase == A48_COAST) {
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　PWM 0에서 방향을 맞추고 정지 절차를 고른다.

**연결**　ZERO 이후 START와 첫 유지 명령을 기다린다.

**변경**　오른쪽 후진은 DIR이 RESET이다. 미리 양쪽을 0으로 만든 뒤 확인하고 수동 종료 시에는 DISARM과 정지 표본을 사용한다.

**교체 범위**　[air48.inc 기존 540~558행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L544-L562) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    } else if (index == 2U) {
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) goto reject;
#if TMR_AXIS_CONTROL_ENABLED
        /* Left forward and right reverse both use RESET. Settle at zero. */
        motor_output_stop_all();
        if (!air48_pwm(0, 0)) goto reject;
#else
        if (motor_output_set_signed(0, 0) != HAL_OK) goto reject;
#endif
        air48.phase = A48_ZERO;
    } else if (index == 3U) {
        air48.phase = A48_REST;
        air48.since = now;
#if TMR_GROUND180_ENABLED
    } else if (air48.phase == A48_RUN) {
        action = g180_levels('P');
#endif
#if !TMR_MANUAL_ENABLED
    } else if (air48.phase == A48_COAST) {
```

</details>

### 4.2　link44_request · 선택과 유지

[air48.inc 기존 481~523행 · 반영 후 485~527행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L485-L527)

<details>
<summary>기존 코드</summary>

```c
            memcpy(id.tag, line + 53, 14);
#if TMR_PIVOT_ENABLED
            if (!link44_tag(id.tag)) goto reject;
#if !TMR_GROUND181_ENABLED
            air48.plan = (motor_bench_t){.run=G179_SECONDS};
#endif
#else
            if (!link44_tag(id.tag) || !motor_bench_decode(id.tag, &air48.plan)) goto reject;
#endif
        }
        if (why) {
            air67_decline(line, len, rx, now, why);
            goto reject;
        }
        dry44.id = id;
        dry44.stamp = m->ms;
    } else if (dry44.pending || air48.phase == A48_DONE) goto reject;
    unsigned index = dry44.index;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE) goto reject;
    const char *action = NULL;
#if TMR_GROUND181_ENABLED
    if (index >= 4U) {
        if (!g181_keep(line, len, index)) goto reject;
        action = g179.reply;
    } else if (!link44_match(line, len, &dry44.id, index, dry44.stamp, false)) goto reject;
#else
    const bool confirm = air48.offered && !air48.confirmed;
    if (!air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false))
        goto reject;
#endif
    if (!index) {
        dry44.bound_esp = dry44.id.esp;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
#if TMR_PIVOT_ENABLED
        memset(&g179, 0, sizeof g179);
#if TMR_GROUND180_ENABLED
        memset(&g180, 0, sizeof g180);
#endif
#endif
        air48.prev = air48.plan.side == 1U ? dry44.left : dry44.right;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　선택 태그와 현재 순번의 명령을 검증한다.

**연결**　SEL에서 기준 카운트를 저장하고 이후 유효한 유지 요청을 g181_keep로 보낸다.

**변경**　AR1 태그와 수동 회신 형식만 허용해 이전 전진·우회전 명령이 실행되지 않게 한다.

**교체 범위**　[air48.inc 기존 481~523행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L485-L527) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
            memcpy(id.tag, line + 53, 14);
#if TMR_AXIS_CONTROL_ENABLED
            if (!link44_tag(id.tag)) goto reject;
#if !TMR_MANUAL_ENABLED
            air48.plan = (motor_bench_t){.run=G179_SECONDS};
#endif
#else
            if (!link44_tag(id.tag) || !motor_bench_decode(id.tag, &air48.plan)) goto reject;
#endif
        }
        if (why) {
            air67_decline(line, len, rx, now, why);
            goto reject;
        }
        dry44.id = id;
        dry44.stamp = m->ms;
    } else if (dry44.pending || air48.phase == A48_DONE) goto reject;
    unsigned index = dry44.index;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE) goto reject;
    const char *action = NULL;
#if TMR_MANUAL_ENABLED
    if (index >= 4U) {
        if (!g181_keep(line, len, index)) goto reject;
        action = g179.reply;
    } else if (!link44_match(line, len, &dry44.id, index, dry44.stamp, false)) goto reject;
#else
    const bool confirm = air48.offered && !air48.confirmed;
    if (!air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false))
        goto reject;
#endif
    if (!index) {
        dry44.bound_esp = dry44.id.esp;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
#if TMR_AXIS_CONTROL_ENABLED
        memset(&g179, 0, sizeof g179);
#if TMR_GROUND180_ENABLED
        memset(&g180, 0, sizeof g180);
#endif
#endif
        air48.prev = air48.plan.side == 1U ? dry44.left : dry44.right;
```

</details>

### 4.3　air48_start · 첫 출력

[air48.inc 기존 397~438행 · 반영 후 400~442행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L400-L442)

<details>
<summary>기존 코드</summary>

```c
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
    if (!pivot_start_ready(now)) return;
#else
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#endif
    const char *why = air48_guard(&now, false);
    if (why) { air48_trip(why); return; }
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
    now = HAL_GetTick();
    if (!pivot_start_ready(now)) return;
#else
    if (now - dry44.stamp >= 220U || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#endif
#if TMR_PIVOT_ENABLED
    g179.window = air48.left_ms;
    g179.axis[0].applied = g179.axis[1].applied = G179_START;
    const int l = G179_START, r = -G179_START;
#else
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    const int l = left ? pm : 0, r = left ? 0 : pm;
#endif
#if TMR_GROUND180_ENABLED
    g180_begin(now);
#endif
    air48.on = now;
    air48.phase = A48_RUN;
    air48.baseline = air48.prev;
    if (motor_output_set_signed(l, r) != HAL_OK ||
        ring_buffer_available(&s_rx_rb)) {
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　정지 구간 뒤에 첫 PWM을 한 번 적용한다.

**연결**　유효한 요청과 센서 입력을 다시 확인한 뒤 motor_output_set_signed에 전달한다.

**변경**　첫 쓰기부터 좌 0·우 −120‰다. 기존 우회전 모드는 양쪽을 구동한다. 설정값과 기록값을 같은 변수에서 만든다.

**교체 범위**　[air48.inc 기존 397~438행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L400-L442) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
    if (!pivot_start_ready(now)) return;
#else
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#endif
    const char *why = air48_guard(&now, false);
    if (why) { air48_trip(why); return; }
#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
    now = HAL_GetTick();
    if (!pivot_start_ready(now)) return;
#else
    if (now - dry44.stamp >= 220U || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#endif
#if TMR_AXIS_CONTROL_ENABLED
    g179.window = air48.left_ms;
    const int l = TMR_AIR182_ENABLED ? 0 : G179_START, r = -G179_START;
    g179.axis[0].applied = l;
    g179.axis[1].applied = -r;
#else
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    const int l = left ? pm : 0, r = left ? 0 : pm;
#endif
#if TMR_GROUND180_ENABLED
    g180_begin(now);
#endif
    air48.on = now;
    air48.phase = A48_RUN;
    air48.baseline = air48.prev;
    if (motor_output_set_signed(l, r) != HAL_OK ||
        ring_buffer_available(&s_rx_rb)) {
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
```

</details>

### 4.4　air48_start · 사용 중 듀티 변경

[air48.inc 기존 325~350행 · 반영 후 328~353행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L328-L353)

<details>
<summary>기존 코드</summary>

```c
/* Only after the RX queue has been serviced. A partial frame vetoes
 * the first write. ZERO has already settled both direction pins at PWM 0. */
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
#if TMR_PIVOT_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = air48_guard(&now, false);
        if (why) { air48_trip(why); return; }
        if (!g179.pending || air48.phase != A48_RUN) return;
#if TMR_GROUND181_ENABLED
        if (dry44.pending) return;
#else
        if (now - air48.on >= G179_SECONDS * 1000U) { link44_poll(now); return; }
#endif
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_GROUND181_ENABLED
        const int change = l - g179.axis[0].applied;
        if (at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            l != r || l < G181_MIN * 10 || l > G181_MAX * 10 ||
            (change != 10 && change != -10)) {
            air48_trip("manual_write");
            return;
        }
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　수신 버퍼를 비운 뒤 예약된 PWM을 쓴다.

**연결**　g181_keep가 요청한 좌우 값과 마지막 적용값을 다시 확인한다.

**변경**　오른쪽 기준 10‰ 증감과 프로필이 정한 왼쪽 값만 허용한다. 허용 범위 밖이면 쓰기 전에 중단한다.

**교체 범위**　[air48.inc 기존 325~350행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L328-L353) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
/* Only after the RX queue has been serviced. A partial frame vetoes
 * the first write. ZERO has already settled both direction pins at PWM 0. */
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
#if TMR_AXIS_CONTROL_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = air48_guard(&now, false);
        if (why) { air48_trip(why); return; }
        if (!g179.pending || air48.phase != A48_RUN) return;
#if TMR_MANUAL_ENABLED
        if (dry44.pending) return;
#else
        if (now - air48.on >= G179_SECONDS * 1000U) { link44_poll(now); return; }
#endif
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_MANUAL_ENABLED
        const int change = r - g179.axis[1].applied;
        if (at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            l != manual_left_pm(r) || r < G181_MIN * 10 || r > G181_MAX * 10 ||
            (change != 10 && change != -10)) {
            air48_trip("manual_write");
            return;
        }
```

</details>

### 4.5　link44_poll · pivot_start_ready

[air48.inc 기존 287~310행 · 반영 후 290~313행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L290-L313)

<details>
<summary>기존 코드</summary>

```c
#if !TMR_GROUND181_ENABLED
    if (air48.phase == A48_RUN && now - air48.on >= air48.plan.run * 1000U) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
    }
#endif
}

#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
/* KEEP may straddle the end of the 400 ms zero-output interval. Return
 * to the UART loop at PWM 0. Fit inside the ESP's 420 + 500 ms envelope.
 * Never renew the deadline or accept a partial line as a fresh KEEP. */
static bool pivot_start_ready(uint32_t now)
{
    if (dry44.index <= 4U || now - dry44.stamp >= 220U) {
        air48_trip(dry44.index <= 4U ? "start_missing" : "start_stale");
        return false;
    }
#if TMR_GROUND181_ENABLED
    unsigned *rx_index = &g179.start_rx_index;
#else
    unsigned *rx_index = &g180.start_rx_index;
#endif
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　자동 시간 종료와 첫 출력 전 수신 대기를 처리한다.

**연결**　UART 루프가 유효 시간과 아직 끝나지 않은 바이트를 확인한다.

**변경**　수동 프로필은 고정 5초 계획을 사용하지 않는다. 시작 전 KEEP과 입력 지연 검사는 유지한다.

**교체 범위**　[air48.inc 기존 287~310행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L290-L313) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if !TMR_MANUAL_ENABLED
    if (air48.phase == A48_RUN && now - air48.on >= air48.plan.run * 1000U) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
    }
#endif
}

#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
/* KEEP may straddle the end of the 400 ms zero-output interval. Return
 * to the UART loop at PWM 0. Fit inside the ESP's 420 + 500 ms envelope.
 * Never renew the deadline or accept a partial line as a fresh KEEP. */
static bool pivot_start_ready(uint32_t now)
{
    if (dry44.index <= 4U || now - dry44.stamp >= 220U) {
        air48_trip(dry44.index <= 4U ? "start_missing" : "start_stale");
        return false;
    }
#if TMR_MANUAL_ENABLED
    unsigned *rx_index = &g179.start_rx_index;
#else
    unsigned *rx_index = &g180.start_rx_index;
#endif
```

</details>

### 4.6　air48_guard

[air48.inc 기존 179~187행 · 반영 후 179~190행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L179-L190)

<details>
<summary>기존 코드</summary>

```c
#if TMR_PIVOT_ENABLED
    const bool run = active && air48.phase == A48_RUN;
    const int l = run ? g179.axis[0].applied : 0;
    const int r = run ? -g179.axis[1].applied : 0;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm((unsigned)l, (unsigned)-r)) return "output";
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    return g179_observe(e, now, pending);
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　상태와 실제로 쓴 PWM 비교값을 검사한다.

**연결**　송수신 및 출력 직전에 적용값과 TIM4 두 채널을 대조한다.

**변경**　AIR182는 왼쪽 목표가 0인지 먼저 확인한다. 오른쪽 지령은 음수, 타이머 비교값은 절댓값으로 대조한다.

**교체 범위**　[air48.inc 기존 179~187행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L179-L190) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_AXIS_CONTROL_ENABLED
    const bool run = active && air48.phase == A48_RUN;
    const int l = run ? g179.axis[0].applied : 0;
#if TMR_AIR182_ENABLED
    if (l) return "output";
#endif
    const int r = run ? -g179.axis[1].applied : 0;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm((unsigned)l, (unsigned)-r)) return "output";
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    return g179_observe(e, now, pending);
```

</details>

### 4.7　air48_log

[air48.inc 기존 63~70행 · 반영 후 63~70행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L63-L70)

<details>
<summary>기존 코드</summary>

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
#if TMR_GROUND181_ENABLED
    return g181_log(dst, size);
#elif TMR_GROUND180_ENABLED
    return g180_log(dst, size);
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　보류 중인 진단 한 건만 꺼낸다.

**연결**　USB 송신기가 호출하고 각 모드의 서식을 선택한다.

**변경**　수동 공중 후진에서도 마지막 듀티와 진행량이 있는 요약을 사용한다.

**교체 범위**　[air48.inc 기존 63~70행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L63-L70) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
#if TMR_MANUAL_ENABLED
    return g181_log(dst, size);
#elif TMR_GROUND180_ENABLED
    return g180_log(dst, size);
```

</details>

### 4.8　축 제어 코드 선택

[air48.inc 기존 24~26행 · 반영 후 24~26행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L24-L26)

<details>
<summary>기존 코드</summary>

```c
#if TMR_PIVOT_ENABLED
#include "ground179.inc"
#endif
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　활성 프로필에서 사용하는 축별 함수를 불러온다.

**연결**　UART 처리 파일 안에서 air48 상태 선언 뒤에 포함된다.

**변경**　AR1에서도 공통 엔코더 관찰과 수동 갱신을 사용한다.

**교체 범위**　[air48.inc 기존 24~26행](https://github.com/pr0ved99/TIL/blob/b10204ab27801272a0df37c73f030fefc723d093/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L24-L26) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_AXIS_CONTROL_ENABLED
#include "ground179.inc"
#endif
```

</details>

<a id="f5"></a>

## 5. bench / bench_ws_parser.inc

### 5.1　parse_bench_ws_message

[bench_ws_parser.inc 기존 93~124행 · 반영 후 93~124행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L93-L124)

<details>
<summary>기존 코드</summary>

```c
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
#if TMR_PIVOT_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor, ",p=") || !link44_tag(cursor)) return false;
        msg.plan.target = DP_BOTH;
        memcpy(msg.plan.air.tag, TMR_PIVOT_TAG, sizeof TMR_PIVOT_TAG);
        cursor += sizeof TMR_PIVOT_TAG - 1U;
#else
        if (air || msg.op == PV_LINK) {
            if (msg.op == PV_LINK && (strncmp(cursor, ",p=", 3) || !link44_tag(cursor + 3)))
                return false;
            motor_bench_t p;
            if (!take_literal(&cursor,",p=") || strlen(cursor)!=MOTOR_BENCH_TAG_LEN ||
                !motor_bench_decode(cursor,&p)) return false;
            const int first = motor_bench_level(p,1);
            const uint16_t level = (uint16_t)(first < 0 ? -first : first);
            msg.plan = (dp_plan_t){.mode=DP_DOWN, .target=(dp_target_t)p.side,
                .direction=first<0 ? -1 : 1, .low=level, .high=level, .step=1, .air=p};
            if (!bench_plan_valid(msg.plan)) return false;
            cursor += MOTOR_BENCH_TAG_LEN;
        } else if (!parse_ground_selection(&cursor, &msg.plan)) return false;
#endif
    } else if (!take_u32_field(&cursor, ",sel=", &msg.selection) || !msg.selection) {
        return false;
    }
#if TMR_GROUND181_ENABLED
    if (msg.op == PV_HOLD && (!take_u32_field(&cursor, ",pct=", &msg.pct) ||
        msg.pct < G181_MIN || msg.pct > G181_MAX)) return false;
#endif
    if (*cursor) return false;
    *out = msg;
    return true;
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　세션과 요청 항목을 해석한다.

**연결**　pv_receive에서 받아 pv_admit_locked에 전달한다.

**변경**　AR1은 DP_RIGHT와 고정된 전용 태그만 허용한다. HOLD의 듀티가 생략되거나 12~20%를 벗어나면 거절한다.

**교체 범위**　[bench_ws_parser.inc 기존 93~124행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L93-L124) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
#if TMR_AXIS_CONTROL_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor, ",p=") || !link44_tag(cursor)) return false;
        msg.plan.target = TMR_AIR182_ENABLED ? DP_RIGHT : DP_BOTH;
        memcpy(msg.plan.air.tag, TMR_AXIS_TAG, sizeof TMR_AXIS_TAG);
        cursor += sizeof TMR_AXIS_TAG - 1U;
#else
        if (air || msg.op == PV_LINK) {
            if (msg.op == PV_LINK && (strncmp(cursor, ",p=", 3) || !link44_tag(cursor + 3)))
                return false;
            motor_bench_t p;
            if (!take_literal(&cursor,",p=") || strlen(cursor)!=MOTOR_BENCH_TAG_LEN ||
                !motor_bench_decode(cursor,&p)) return false;
            const int first = motor_bench_level(p,1);
            const uint16_t level = (uint16_t)(first < 0 ? -first : first);
            msg.plan = (dp_plan_t){.mode=DP_DOWN, .target=(dp_target_t)p.side,
                .direction=first<0 ? -1 : 1, .low=level, .high=level, .step=1, .air=p};
            if (!bench_plan_valid(msg.plan)) return false;
            cursor += MOTOR_BENCH_TAG_LEN;
        } else if (!parse_ground_selection(&cursor, &msg.plan)) return false;
#endif
    } else if (!take_u32_field(&cursor, ",sel=", &msg.selection) || !msg.selection) {
        return false;
    }
#if TMR_MANUAL_ENABLED
    if (msg.op == PV_HOLD && (!take_u32_field(&cursor, ",pct=", &msg.pct) ||
        msg.pct < G181_MIN || msg.pct > G181_MAX)) return false;
#endif
    if (*cursor) return false;
    *out = msg;
    return true;
}
```

</details>

### 5.2　parse_ground_selection

[bench_ws_parser.inc 기존 30~32행 · 반영 후 30~32행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L30-L32)

<details>
<summary>기존 코드</summary>

```c
#if !TMR_PIVOT_ENABLED
static bool parse_ground_selection(const char **cursor, dp_plan_t *plan)
{
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　기존 지면 주행 계획을 해석한다.

**연결**　직접 주행 계획을 쓰는 빌드에서만 포함한다.

**변경**　AR1에서 예전 지면 주행 선택을 받지 않는다.

**교체 범위**　[bench_ws_parser.inc 기존 30~32행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L30-L32) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if !TMR_AXIS_CONTROL_ENABLED
static bool parse_ground_selection(const char **cursor, dp_plan_t *plan)
{
```

</details>

### 5.3　pv_message_t

[bench_ws_parser.inc 기존 4~11행 · 반영 후 4~11행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L4-L11)

<details>
<summary>기존 코드</summary>

```c
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE, PV_LINK } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
#if TMR_GROUND181_ENABLED
    uint32_t pct;
#endif
    dp_plan_t plan;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　웹 요청의 해석 결과를 보관한다.

**연결**　웹 프레임에서 읽은 pct를 제어권 검사에 넘긴다.

**변경**　두 수동 모드에서만 듀티를 받는다.

**교체 범위**　[bench_ws_parser.inc 기존 4~11행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L4-L11) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE, PV_LINK } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
#if TMR_MANUAL_ENABLED
    uint32_t pct;
#endif
    dp_plan_t plan;
```

</details>

<a id="f6"></a>

## 6. bench / bench_owner.inc

### 6.1　pv_admit_locked

[bench_owner.inc 기존 230~245행 · 반영 후 230~245행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L230-L245)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND181_ENABLED
    /* A new click is valid only after TEL has shown the previous setting.
     * Never accumulate a sequence of increases while the operator waits. */
    if (msg->pct != preview_owner.manual_pct) {
        const int pm = (int)preview_owner.manual_pct * 10;
        if (msg->pct + 1U < preview_owner.manual_pct || msg->pct > preview_owner.manual_pct + 1U ||
            s_stm_telemetry.left_pwm != pm || s_stm_telemetry.right_pwm != -pm ||
            !dry44_inputs_locked(wifi_control_now())) return false;
    }
#endif
    if (!preview_hold_locked(session, msg->boot, msg->session, msg->selection, msg->request))
        return false;
#if TMR_GROUND181_ENABLED
    preview_owner.manual_pct = msg->pct;
#endif
    return true;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　한 단계 변경을 허용할지 판단한다.

**연결**　마지막 TEL이 직전 요청과 일치하면 다음 HOLD를 받아들인다.

**변경**　이전의 양쪽 대칭 조건은 좌 0일 때 항상 실패한다. 오른쪽 후진과 모드별 왼쪽 목표를 따로 비교한다.

**교체 범위**　[bench_owner.inc 기존 230~245행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L230-L245) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_MANUAL_ENABLED
    /* A new click is valid only after TEL has shown the previous setting.
     * Never accumulate a sequence of increases while the operator waits. */
    if (msg->pct != preview_owner.manual_pct) {
        const int pm = (int)preview_owner.manual_pct * 10;
        if (msg->pct + 1U < preview_owner.manual_pct || msg->pct > preview_owner.manual_pct + 1U ||
            s_stm_telemetry.left_pwm != manual_left_pm(pm) || s_stm_telemetry.right_pwm != -pm ||
            !dry44_inputs_locked(wifi_control_now())) return false;
    }
#endif
    if (!preview_hold_locked(session, msg->boot, msg->session, msg->selection, msg->request))
        return false;
#if TMR_MANUAL_ENABLED
    preview_owner.manual_pct = msg->pct;
#endif
    return true;
```

</details>

### 6.2　preview_queue_locked

[bench_owner.inc 기존 101~108행 · 반영 후 101~108행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L101-L108)

<details>
<summary>기존 코드</summary>

```c
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.dry44 = diagnostic;
#if TMR_GROUND181_ENABLED
    preview_owner.manual_pct = G181_MIN;
#endif
    preview_owner.plan = plan;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　새 시험의 제어권을 등록한다.

**연결**　선택이 허용되면 UART가 읽을 초기값을 준비한다.

**변경**　두 수동 프로필은 매번 12%부터 시작한다.

**교체 범위**　[bench_owner.inc 기존 101~108행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L101-L108) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.dry44 = diagnostic;
#if TMR_MANUAL_ENABLED
    preview_owner.manual_pct = G181_MIN;
#endif
    preview_owner.plan = plan;
```

</details>

### 6.3　preview_owner

[bench_owner.inc 기존 8~13행 · 반영 후 8~13행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L8-L13)

<details>
<summary>기존 코드</summary>

```c
    bool dry44;
    unsigned echoes;
#if TMR_GROUND181_ENABLED
    unsigned manual_pct;
#endif
    const char *loss;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　현재 운전 입력과 세션을 보관한다.

**연결**　웹 입력과 UART 작업에서 같은 잠금 아래 접근한다.

**변경**　AR1에서도 직전 듀티를 보관해 중복 증량을 막는다.

**교체 범위**　[bench_owner.inc 기존 8~13행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L8-L13) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    bool dry44;
    unsigned echoes;
#if TMR_MANUAL_ENABLED
    unsigned manual_pct;
#endif
    const char *loss;
```

</details>

<a id="f7"></a>

## 7. bench / bench_web.inc

### 7.1　pv_snapshot

[bench_web.inc 기존 203~239행 · 반영 후 203~241행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L203-L241)

<details>
<summary>기존 코드</summary>

```c
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_GROUND181_ENABLED
        ",\"gd4\":true"
#elif TMR_GROUND180_ENABLED
        ",\"gd2m\":true"
#elif TMR_GROUND179_ENABLED
        ",\"gd1\":true"
#endif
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
#if TMR_GROUND181_ENABLED
    /* Keep the terminal proof small. Active snapshots retain exact 64-bit counts. */
    if (dry && preview_owner.live && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
            t->t_ms, t->left_count, t->right_count);
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
#endif
    if (!dry && preview_owner.plan.air.tag[0] && len>0 && (size_t)len<size) {
        const motor_bench_t p = preview_owner.plan.air;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　브라우저에 보낼 상태를 만든다.

**연결**　현재 선택, 출력과 엔코더 누계를 웹 소켓으로 전달한다.

**변경**　AR1의 상태 표지와 구동 중 정확한 64비트 누계를 담아 JSON에서 원위치 복귀를 구분한다.

**교체 범위**　[bench_web.inc 기존 203~239행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L203-L241) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_AIR182_ENABLED
        ",\"ar1\":true"
#elif TMR_GROUND181_ENABLED
        ",\"gd4\":true"
#elif TMR_GROUND180_ENABLED
        ",\"gd2m\":true"
#elif TMR_GROUND179_ENABLED
        ",\"gd1\":true"
#endif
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
#if TMR_MANUAL_ENABLED
    /* Keep the terminal proof small. Active snapshots retain exact 64-bit counts. */
    if (dry && preview_owner.live && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
            t->t_ms, t->left_count, t->right_count);
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
#endif
    if (!dry && preview_owner.plan.air.tag[0] && len>0 && (size_t)len<size) {
        const motor_bench_t p = preview_owner.plan.air;
```

</details>

<a id="f8"></a>

## 8. bench / link44.inc

### 8.1　link44_step_locked

[link44.inc 기존 567~581행 · 반영 후 569~583행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L569-L583)

<details>
<summary>기존 코드</summary>

```c
        char line[LINK44_SIZE];
#if TMR_GROUND181_ENABLED
        const char *action = NULL;
        if (dp.phase == DP_KEEP1) {
            if (!g181_action(link44.sent, preview_owner.manual_pct)) {
                cancel_bench_trial("manual_range");
                return;
            }
            action = link44.sent;
            link44.requested_pm = (int)preview_owner.manual_pct * 10;
        }
#else
        const char *action = TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed ? "REST" : NULL;
#endif
        int n = link44_format(action, line, sizeof line, &link44.id, preview_owner.echoes,
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　현재 단계에 맞는 UART 프레임을 준비한다.

**연결**　웹 입력의 pct를 검증된 유지 명령으로 만들어 STM32에 전달한다.

**변경**　공중 오른쪽 후진에서도 현재 듀티를 매회 보낸다. 누르고 있는 시간으로 자동 증가시키지 않는다.

**교체 범위**　[link44.inc 기존 567~581행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L569-L583) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
        char line[LINK44_SIZE];
#if TMR_MANUAL_ENABLED
        const char *action = NULL;
        if (dp.phase == DP_KEEP1) {
            if (!g181_action(link44.sent, preview_owner.manual_pct)) {
                cancel_bench_trial("manual_range");
                return;
            }
            action = link44.sent;
            link44.requested_pm = (int)preview_owner.manual_pct * 10;
        }
#else
        const char *action = TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed ? "REST" : NULL;
#endif
        int n = link44_format(action, line, sizeof line, &link44.id, preview_owner.echoes,
```

</details>

### 8.2　link44_tel_locked

[link44.inc 기존 489~495행 · 반영 후 491~497행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L491-L497)

<details>
<summary>기존 코드</summary>

```c
#if TMR_PIVOT_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
#if TMR_GROUND181_ENABLED
        link44.previous_pm = t->left_pwm;
#elif TMR_GROUND180_ENABLED
        if (t->left_pwm)
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　새 TEL에서 다음 비교에 쓸 적용값을 갱신한다.

**연결**　승인된 오른쪽 출력의 절댓값을 다음 TEL 대조에 전달한다.

**변경**　왼쪽 0을 직전 듀티로 잘못 저장하지 않는다.

**교체 범위**　[link44.inc 기존 489~495행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L491-L497) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_AXIS_CONTROL_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
#if TMR_MANUAL_ENABLED
        link44.previous_pm = -t->right_pwm;
#elif TMR_GROUND180_ENABLED
        if (t->left_pwm)
```

</details>

### 8.3　link44_reply_locked

[link44.inc 기존 341~397행 · 반영 후 343~399행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L343-L399)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND181_ENABLED
    /* Validate the duty actually sent, even if a new WS HOLD arrived. */
    const char *expected = dp.phase == DP_KEEP1 ? link44.sent : NULL;
#else
#if TMR_GROUND180_ENABLED
    char result[5];
    const bool report = dp.phase == DP_KEEP1 && !dp.quiet &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        g180_reply_locked(line, len, tick, result);
    const bool rest = report && result[0] == 'R';
#else
    bool rest = dp.phase == DP_KEEP1 && !dp.quiet && dp.air_motion &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("REST", line, len, &link44.id, preview_owner.echoes, tick, true);
#endif
    bool done = dp.phase == DP_KEEP1 && dp.echoed && dp.quiet &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("DONE", line, len, &link44.id, preview_owner.echoes, tick, true);
#endif
#endif
    if (!dp.waiting || len < 8 || !link44_hex(line + len - 8, &tick) ||
        tick == dp.last_ack_tick || tick - dp.last_ack_tick >= LINK44_LEASE ||
        (tick - dp.last_tel_tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS &&
         dp.last_tel_tick - tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS) ||
#if TMR_GROUND181_ENABLED
        !air48_match(expected, line, len, &link44.id, preview_owner.echoes, tick, true)) {
#else
        (
#if TMR_DRIVE_LINK_ENABLED
#if TMR_GROUND180_ENABLED
         !report && !done &&
#else
         !rest && !done &&
#endif
#endif
         !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true))) {
#endif
        cancel_bench_trial("link_reply");
        return;
    }
#if TMR_DRIVE_LINK_ENABLED
    if (dp.phase == DP_SELECT) {
        sel67.check = (int)(tick - dp.last_ack_tick);
        memcpy(sel67.why, "accepted", sizeof "accepted");
    }
#endif
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
#if TMR_DRIVE_LINK_ENABLED
    ++preview_owner.echoes;
    if (preview_owner.echoes == 2U) dp.arm_tick = tick;
    if (preview_owner.echoes == 4U) dp.start_at = now;
#if !TMR_GROUND181_ENABLED
    if (dp.quiet) dp.echoed = true;
#if TMR_GROUND180_ENABLED
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　보낸 요청과 수신한 응답의 일치를 검사한다.

**연결**　UART의 ECHO를 대기 중인 교환과 대조한다.

**변경**　수동 명령은 마지막으로 보낸 S 또는 D 단계와 정확히 일치해야 하며 고정 시험의 REST·DONE으로 완료하지 않는다.

**교체 범위**　[link44.inc 기존 341~397행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L343-L399) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_MANUAL_ENABLED
    /* Validate the duty actually sent, even if a new WS HOLD arrived. */
    const char *expected = dp.phase == DP_KEEP1 ? link44.sent : NULL;
#else
#if TMR_GROUND180_ENABLED
    char result[5];
    const bool report = dp.phase == DP_KEEP1 && !dp.quiet &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        g180_reply_locked(line, len, tick, result);
    const bool rest = report && result[0] == 'R';
#else
    bool rest = dp.phase == DP_KEEP1 && !dp.quiet && dp.air_motion &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("REST", line, len, &link44.id, preview_owner.echoes, tick, true);
#endif
    bool done = dp.phase == DP_KEEP1 && dp.echoed && dp.quiet &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("DONE", line, len, &link44.id, preview_owner.echoes, tick, true);
#endif
#endif
    if (!dp.waiting || len < 8 || !link44_hex(line + len - 8, &tick) ||
        tick == dp.last_ack_tick || tick - dp.last_ack_tick >= LINK44_LEASE ||
        (tick - dp.last_tel_tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS &&
         dp.last_tel_tick - tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS) ||
#if TMR_MANUAL_ENABLED
        !air48_match(expected, line, len, &link44.id, preview_owner.echoes, tick, true)) {
#else
        (
#if TMR_DRIVE_LINK_ENABLED
#if TMR_GROUND180_ENABLED
         !report && !done &&
#else
         !rest && !done &&
#endif
#endif
         !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true))) {
#endif
        cancel_bench_trial("link_reply");
        return;
    }
#if TMR_DRIVE_LINK_ENABLED
    if (dp.phase == DP_SELECT) {
        sel67.check = (int)(tick - dp.last_ack_tick);
        memcpy(sel67.why, "accepted", sizeof "accepted");
    }
#endif
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
#if TMR_DRIVE_LINK_ENABLED
    ++preview_owner.echoes;
    if (preview_owner.echoes == 2U) dp.arm_tick = tick;
    if (preview_owner.echoes == 4U) dp.start_at = now;
#if !TMR_MANUAL_ENABLED
    if (dp.quiet) dp.echoed = true;
#if TMR_GROUND180_ENABLED
```

</details>

### 8.4　link44_check_locked

[link44.inc 기존 287~300행 · 반영 후 289~302행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L289-L302)

<details>
<summary>기존 코드</summary>

```c
static void link44_check_locked(uint64_t now)
{
    if (dp.phase >= DP_STOP) {
        check_bench_deadlines(now);
        return;
    }
#if TMR_GROUND181_ENABLED
    if (preview_owner.echoes >= LINK44_COUNT) cancel_bench_trial("sequence");
#else
    if (TMR_DRIVE_LINK_ENABLED && (preview_owner.echoes >= LINK44_COUNT ||
        (dp.phase == DP_KEEP1 && now - dp.start_at >= 8000U)))
        cancel_bench_trial("trial_timeout");
#endif
    else if (preview_owner.stop_requested || !preview_permitted_locked(now))
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　통신·입력 기한과 순번을 점검한다.

**연결**　송수신 시점마다 실행하며 유효하지 않은 요청을 취소한다.

**변경**　수동 모드에 고정 시간 시험 만료를 적용하지 않는다. 별도 정지 번호는 남긴다.

**교체 범위**　[link44.inc 기존 287~300행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L289-L302) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
static void link44_check_locked(uint64_t now)
{
    if (dp.phase >= DP_STOP) {
        check_bench_deadlines(now);
        return;
    }
#if TMR_MANUAL_ENABLED
    if (preview_owner.echoes >= LINK44_COUNT) cancel_bench_trial("sequence");
#else
    if (TMR_DRIVE_LINK_ENABLED && (preview_owner.echoes >= LINK44_COUNT ||
        (dp.phase == DP_KEEP1 && now - dp.start_at >= 8000U)))
        cancel_bench_trial("trial_timeout");
#endif
    else if (preview_owner.stop_requested || !preview_permitted_locked(now))
```

</details>

### 8.5　link44_begin_locked

[link44.inc 기존 247~259행 · 반영 후 249~261행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L249-L261)

<details>
<summary>기존 코드</summary>

```c
#if TMR_DRIVE_LINK_ENABLED
    link44.coasting = false;
#if TMR_PIVOT_ENABLED
#if TMR_GROUND180_ENABLED
    link44.level[0] = link44.level[1] = 0;
    link44.tel_level[0] = link44.tel_level[1] = 0;
    link44.tel_cut = 0;
    link44.ramp_ended = false;
    link44.split_tick = link44.zero_tick = 0;
#elif TMR_GROUND181_ENABLED
    link44.previous_pm = link44.requested_pm = G179_START;
    link44.sent[0] = 0;
#else
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　보드 사이의 새 세션을 시작한다.

**연결**　선택 시각과 직전 PWM 크기를 초기화한다.

**변경**　AR1에서도 첫 요청과 이전 적용값을 120‰로 맞춘다.

**교체 범위**　[link44.inc 기존 247~259행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L249-L261) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_DRIVE_LINK_ENABLED
    link44.coasting = false;
#if TMR_AXIS_CONTROL_ENABLED
#if TMR_GROUND180_ENABLED
    link44.level[0] = link44.level[1] = 0;
    link44.tel_level[0] = link44.tel_level[1] = 0;
    link44.tel_cut = 0;
    link44.ramp_ended = false;
    link44.split_tick = link44.zero_tick = 0;
#elif TMR_MANUAL_ENABLED
    link44.previous_pm = link44.requested_pm = G179_START;
    link44.sent[0] = 0;
#else
```

</details>

### 8.6　air48_telemetry_locked

[link44.inc 기존 108~136행 · 반영 후 108~138행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L108-L138)

<details>
<summary>기존 코드</summary>

```c
/* Observe only a powered-to-zero transition in the selected run.
 * The STM32 checks each individual count. The ESP32 sees 100 ms TEL. */
static bool air48_telemetry_locked(const stm_telemetry_t *t)
{
#if TMR_PIVOT_ENABLED
    const bool pwm = t->left_pwm || t->right_pwm;
    const bool still = !pwm && !t->left_cps && !t->right_cps &&
        t->left_count == link44.left && t->right_count == link44.right;
    if (!strcmp(t->state, "DISARMED"))
        return !dp.witnessed && (dp.phase <= DP_ARM ||
            dp.arm_tick - t->t_ms < WIFI_CONTROL_TEL_MS) && still;
    if (!t->encoder_arm_valid) return !dp.witnessed && dp.phase <= DP_KEEP1 && still;
    if (t->encoder_arm_seq != dp.base + 1U || t->last_seq < dp.base + 1U ||
        t->last_seq > dp.base + preview_owner.echoes) return false;
    const uint32_t dt = t->t_ms - dp.start_tick;
#if TMR_GROUND181_ENABLED
    /* The first powered TEL must follow START. Later 0 CPS is a measurement.
     * Only the previous or most recently requested duty can be in flight. */
    if (!pwm) return !dp.air_motion && still;
    int32_t l, r;
    if (!g180_position(link44.left, t->left_count, &l) ||
        !g180_position(t->right_count, link44.right, &r) ||
        t->left_cps >= G179_MAX_CPS || t->left_cps <= -G179_MAX_CPS ||
        t->right_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    const int pm = t->left_pwm;
    return dp.phase == DP_KEEP1 && dt >= 400U && dt <= INT32_MAX &&
        pm >= G181_MIN * 10 && pm <= G181_MAX * 10 && pm % 10 == 0 &&
        t->right_pwm == -pm && (pm == link44.previous_pm || pm == link44.requested_pm);
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　STM32의 재전송과 실제 출력 상태를 검사한다.

**연결**　link44_valid_locked가 받은 TEL을 현재 운전 조건과 대조한다.

**변경**　오른쪽 음수 PWM에서 크기를 계산하고 왼쪽 PWM과 엔코더를 별도로 확인한다. 부호와 범위를 먼저 검사해 부호 반전 시 정수 넘침을 피한다.

**교체 범위**　[link44.inc 기존 108~136행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L108-L138) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
/* Observe only a powered-to-zero transition in the selected run.
 * The STM32 checks each individual count. The ESP32 sees 100 ms TEL. */
static bool air48_telemetry_locked(const stm_telemetry_t *t)
{
#if TMR_AXIS_CONTROL_ENABLED
    const bool pwm = t->left_pwm || t->right_pwm;
    const bool still = !pwm && !t->left_cps && !t->right_cps &&
        t->left_count == link44.left && t->right_count == link44.right;
    if (!strcmp(t->state, "DISARMED"))
        return !dp.witnessed && (dp.phase <= DP_ARM ||
            dp.arm_tick - t->t_ms < WIFI_CONTROL_TEL_MS) && still;
    if (!t->encoder_arm_valid) return !dp.witnessed && dp.phase <= DP_KEEP1 && still;
    if (t->encoder_arm_seq != dp.base + 1U || t->last_seq < dp.base + 1U ||
        t->last_seq > dp.base + preview_owner.echoes) return false;
    const uint32_t dt = t->t_ms - dp.start_tick;
#if TMR_MANUAL_ENABLED
    /* The first powered TEL must follow START. Later 0 CPS is a measurement.
     * Only the previous or most recently requested duty can be in flight. */
    if (!pwm) return !dp.air_motion && still;
    int32_t l, r;
    if (!g180_position(link44.left, t->left_count, &l) ||
        !g180_position(t->right_count, link44.right, &r) ||
        t->left_cps >= G179_MAX_CPS || t->left_cps <= -G179_MAX_CPS ||
        t->right_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    if (TMR_AIR182_ENABLED && (l || t->left_cps)) return false;
    if (t->right_pwm >= 0 || t->right_pwm < -G181_MAX * 10) return false;
    const int pm = -t->right_pwm;
    return dp.phase == DP_KEEP1 && dt >= 400U && dt <= INT32_MAX &&
        pm >= G181_MIN * 10 && pm <= G181_MAX * 10 && pm % 10 == 0 &&
        t->left_pwm == manual_left_pm(pm) && (pm == link44.previous_pm || pm == link44.requested_pm);
```

</details>

### 8.7　g180_reply_locked

[link44.inc 기존 69~73행 · 반영 후 69~73행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L69-L73)

<details>
<summary>기존 코드</summary>

```c
static bool g180_reply_locked(const char *line, size_t len, uint32_t tick, char action[5])
{
    const size_t pos = sizeof("ECHO," TMR_EXCHANGE ",") - 1U + 5U * 9U + sizeof(TMR_PIVOT_TAG);
    if (len < pos + 4U) return false;
    const char kind = line[pos];
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　GD2 응답의 필드 위치를 구한다.

**연결**　공유 헤더의 태그 크기에서 응답 위치를 계산한다.

**변경**　태그 상수 이름을 맞춘다. 기존 GD2 응답 오프셋은 유지한다.

**교체 범위**　[link44.inc 기존 69~73행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L69-L73) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
static bool g180_reply_locked(const char *line, size_t len, uint32_t tick, char action[5])
{
    const size_t pos = sizeof("ECHO," TMR_EXCHANGE ",") - 1U + 5U * 9U + sizeof(TMR_AXIS_TAG);
    if (len < pos + 4U) return false;
    const char kind = line[pos];
```

</details>

### 8.8　link44

[link44.inc 기존 4~25행 · 반영 후 4~25행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L4-L25)

<details>
<summary>기존 코드</summary>

```c
static struct {
    link44_id_t id;
    uint32_t selection;
    int64_t left, right;
#if TMR_DRIVE_LINK_ENABLED
    bool coasting;
#if TMR_PIVOT_ENABLED
#if TMR_GROUND180_ENABLED
    unsigned level[2], tel_level[2], tel_cut; /* 0 neither, 1 left, 2 right */
    bool ramp_ended;
    uint32_t split_tick, zero_tick;
#elif TMR_GROUND181_ENABLED
    char sent[5];
    int previous_pm, requested_pm;
#else
    bool regulating;
    uint32_t seen_l, seen_r;
#endif
#else
    int64_t peak;
#endif
#endif
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　현재 운전의 보드 간 교환 상태를 보관한다.

**연결**　입력과 회신, TEL 간 시차를 대조한다.

**변경**　AR1도 보낸 단계와 이전 적용값을 구분해 보관한다.

**교체 범위**　[link44.inc 기존 4~25행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L4-L25) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
static struct {
    link44_id_t id;
    uint32_t selection;
    int64_t left, right;
#if TMR_DRIVE_LINK_ENABLED
    bool coasting;
#if TMR_AXIS_CONTROL_ENABLED
#if TMR_GROUND180_ENABLED
    unsigned level[2], tel_level[2], tel_cut; /* 0 neither, 1 left, 2 right */
    bool ramp_ended;
    uint32_t split_tick, zero_tick;
#elif TMR_MANUAL_ENABLED
    char sent[5];
    int previous_pm, requested_pm;
#else
    bool regulating;
    uint32_t seen_l, seen_r;
#endif
#else
    int64_t peak;
#endif
#endif
```

</details>

<a id="f9"></a>

## 9. ui / k1_panel.inc

### 9.1　k1Panel.update · 표시

[k1_panel.inc 기존 93~97행 · 반영 후 97~103행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L97-L103)

<details>
<summary>기존 코드</summary>

```c
#elif TMR_GROUND179_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_AIR48_ENABLED
    "      link.textContent+=' · 공중 전용 · AS1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#else
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　기동과 대조 결과를 읽기 전용으로 보여 준다.

**연결**　대조 응답의 이름을 한글 상태로 바꾼다.

**변경**　프로필 이름과 교환 규격 AR1을 함께 표시한다.

**교체 범위**　[k1_panel.inc 기존 93~97행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L97-L103) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#elif TMR_GROUND179_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_AIR182_ENABLED
    "      link.textContent+=' · 공중 오른쪽 후진 · AR1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_AIR48_ENABLED
    "      link.textContent+=' · 공중 전용 · AS1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#else
```

</details>

### 9.2　k1Panel.update · 모드 확인

[k1_panel.inc 기존 68~72행 · 반영 후 70~76행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L70-L76)

<details>
<summary>기존 코드</summary>

```c
#elif TMR_GROUND179_ENABLED
    "    if(p&&p.mode==='GND179'&&p.drive===true){\n"
#elif TMR_AIR48_ENABLED
    "    if(p&&p.mode==='AIR048'&&p.drive===true){\n"
#else
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　보드 상태가 현재 패널과 일치하는지 판별한다.

**연결**　pair41의 모드명과 구동 플래그를 읽는다.

**변경**　다른 모드에서 받은 MATCH를 공중 후진의 대조 결과로 표시하지 않는다.

**교체 범위**　[k1_panel.inc 기존 68~72행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L70-L76) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#elif TMR_GROUND179_ENABLED
    "    if(p&&p.mode==='GND179'&&p.drive===true){\n"
#elif TMR_AIR182_ENABLED
    "    if(p&&p.mode==='AIR182'&&p.drive===true){\n"
#elif TMR_AIR48_ENABLED
    "    if(p&&p.mode==='AIR048'&&p.drive===true){\n"
#else
```

</details>

### 9.3　K1 패널 제목

[k1_panel.inc 기존 18~22행 · 반영 후 18~24행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L18-L24)

<details>
<summary>기존 코드</summary>

```c
#elif TMR_GROUND179_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 179</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_AIR48_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-48</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#else
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　전압 패널의 시험명을 표시한다.

**연결**　현재 빌드의 HTML에 포함된다.

**변경**　AIR182를 화면에서 식별할 수 있게 한다.

**교체 범위**　[k1_panel.inc 기존 18~22행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L18-L24) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#elif TMR_GROUND179_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 179</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_AIR182_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · AIR182</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_AIR48_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-48</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#else
```

</details>

<a id="f10"></a>

## 10. ui / air48.inc

### 10.1　ws.onmessage · HOLD와 save.onclick

[air48.inc 기존 340~375행 · 반영 후 374~417행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L374-L417)

<details>
<summary>기존 코드</summary>

```c
#if TMR_PIVOT_ENABLED
    "  result.textContent='우회전 시험 · D 유지';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 전진 시험 · W 유지';\n"
#endif
#if TMR_GROUND181_ENABLED
    "  get('detail').textContent=(adjustable()?'입력 가능':'적용 대기')+' · 엔코더 '+(x.counts?x.counts.join(' / '):'대기');\n"
#else
    "  get('detail').textContent='STM32 회신 '+x.echoes+'건';\n"
#endif
#if TMR_GROUND181_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75){\n"
    "    note('hold',{pct});send('GD4_HOLD',',k='+x.k44+',sel=1,pct='+pct);\n"
    "  }\n"
#elif TMR_GROUND180_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD2_HOLD',',k='+x.k44+',sel=1');\n"
#elif TMR_GROUND179_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD1_HOLD',',k='+x.k44+',sel=1');\n"
#else
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('AS1_HOLD',',k='+x.k44+',sel=1');\n"
#endif
    "};\n"
    "save.onclick=()=>{\n"
    "  if(!done||!record)return;\n"
    "  const a=document.createElement('a');\n"
    "  a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));\n"
#if TMR_GROUND181_ENABLED
    "  a.download='TMR_MAN181_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND180_ENABLED
    "  a.download='TMR_G180_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND179_ENABLED
    "  a.download='TMR_G179_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#else
    "  a.download='TMR_C48_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#endif
    "};\n"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　입력 갱신을 보내고 종료된 기록을 저장한다.

**연결**　전용 AR1_HOLD의 pct와 STM32 누계, 종료 결과를 JSON으로 연결한다.

**변경**　S 유지 표시와 AIR182 파일명을 사용해 카펫 시험과 구분한다.

**교체 범위**　[air48.inc 기존 340~375행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L374-L417) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_AIR182_ENABLED
    "  result.textContent='오른쪽 후진 시험 · S 유지';\n"
#elif TMR_PIVOT_ENABLED
    "  result.textContent='우회전 시험 · D 유지';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 전진 시험 · W 유지';\n"
#endif
#if TMR_MANUAL_ENABLED
    "  get('detail').textContent=(adjustable()?'입력 가능':'적용 대기')+' · 엔코더 '+(x.counts?x.counts.join(' / '):'대기');\n"
#else
    "  get('detail').textContent='STM32 회신 '+x.echoes+'건';\n"
#endif
#if TMR_MANUAL_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75){\n"
#if TMR_AIR182_ENABLED
    "    note('hold',{pct});send('AR1_HOLD',',k='+x.k44+',sel=1,pct='+pct);\n"
#else
    "    note('hold',{pct});send('GD4_HOLD',',k='+x.k44+',sel=1,pct='+pct);\n"
#endif
    "  }\n"
#elif TMR_GROUND180_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD2_HOLD',',k='+x.k44+',sel=1');\n"
#elif TMR_GROUND179_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD1_HOLD',',k='+x.k44+',sel=1');\n"
#else
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('AS1_HOLD',',k='+x.k44+',sel=1');\n"
#endif
    "};\n"
    "save.onclick=()=>{\n"
    "  if(!done||!record)return;\n"
    "  const a=document.createElement('a');\n"
    "  a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));\n"
#if TMR_AIR182_ENABLED
    "  a.download='TMR_AIR182_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND181_ENABLED
    "  a.download='TMR_MAN181_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND180_ENABLED
    "  a.download='TMR_G180_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND179_ENABLED
    "  a.download='TMR_G179_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#else
    "  a.download='TMR_C48_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#endif
    "};\n"
```

</details>

### 10.2　ws.onmessage · 정지 결과

[air48.inc 기존 320~325행 · 반영 후 354~359행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L354-L359)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND181_ENABLED
    "    if(x.phase==='LINK_OK')return finish('예상 밖 종료 · 정지 확인');\n"
    "    if(x.reason==='released'&&record.stopInput){\n"
    "      const manualStop=['keyup','button','space'].includes(record.stopInput);\n"
    "      return finish((manualStop?'수동 종료':'중단 · '+record.stopInput)+' · 정지 확인');\n"
    "    }\n"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　정지 근거가 있는 경우 결과 문구를 정한다.

**연결**　회신과 100 ms 간격의 정지 표본을 확인한 뒤 종료 입력을 대조한다.

**변경**　수동 종료와 보호 중단을 구분한다. 예상하지 못한 자동 완료를 정상 주행으로 표시하지 않는다.

**교체 범위**　[air48.inc 기존 320~325행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L354-L359) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_MANUAL_ENABLED
    "    if(x.phase==='LINK_OK')return finish('예상 밖 종료 · 정지 확인');\n"
    "    if(x.reason==='released'&&record.stopInput){\n"
    "      const manualStop=['keyup','button','space'].includes(record.stopInput);\n"
    "      return finish((manualStop?'수동 종료':'중단 · '+record.stopInput)+' · 정지 확인');\n"
    "    }\n"
```

</details>

### 10.3　ws.onmessage · 적용값과 대상

[air48.inc 기존 281~308행 · 반영 후 313~342행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L313-L342)

<details>
<summary>기존 코드</summary>

```c
    "  at=now();view=x;\n"
#if TMR_GROUND181_ENABLED
    "  manual();\n"
    "  get('meters').textContent='STM32 적용　좌 '+x.left/10+'% / 우 '+x.right/10+'% · '+x.lc+' / '+x.rc+' CPS';\n"
#else
    "  get('meters').textContent='좌 / 우　'+x.left+' / '+x.right+' ‰　 ·　 '+x.lc+' / '+x.rc+' CPS';\n"
#endif
    "  if(!live){\n"
    "    if(prepared&&!ready())return cancel('inputs');\n"
    "    draw();start();return;\n"
    "  }\n"
    "  if(x.phase==='WAIT'&&awaiting===1)return;\n"
    "  if(x.drive!==true||x.owner!==epoch.session||x.sel!==1||x.ticket!==0||\n"
#if TMR_GROUND181_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>4095)return lost();\n"
#elif TMR_PIVOT_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#else
    "      x.target!==(epoch.side==='L'?1:2)||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#endif
    "  note('state',x);\n"
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인');\n"
    "  if(x.phase==='LINK_STOP'){\n"
#if TMR_GROUND181_ENABLED
    "    held=false;manual();\n"
#endif
    "    if(!ending)stopAt=now();\n"
    "    ending=true;result.textContent='출력 종료 · 정지 확인 중';return;\n"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　보고된 출력을 표시하고 제어권과 대상을 확인한다.

**연결**　TEL이 반영된 좌우 값과 target을 화면·기록에 전달한다.

**변경**　AR1은 오른쪽 대상 2와 유효한 수동 순번만 받는다. 종료 처리 중 조절을 끈다.

**교체 범위**　[air48.inc 기존 281~308행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L313-L342) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    "  at=now();view=x;\n"
#if TMR_MANUAL_ENABLED
    "  manual();\n"
    "  get('meters').textContent='STM32 적용　좌 '+x.left/10+'% / 우 '+x.right/10+'% · '+x.lc+' / '+x.rc+' CPS';\n"
#else
    "  get('meters').textContent='좌 / 우　'+x.left+' / '+x.right+' ‰　 ·　 '+x.lc+' / '+x.rc+' CPS';\n"
#endif
    "  if(!live){\n"
    "    if(prepared&&!ready())return cancel('inputs');\n"
    "    draw();start();return;\n"
    "  }\n"
    "  if(x.phase==='WAIT'&&awaiting===1)return;\n"
    "  if(x.drive!==true||x.owner!==epoch.session||x.sel!==1||x.ticket!==0||\n"
#if TMR_AIR182_ENABLED
    "      x.target!==2||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>4095)return lost();\n"
#elif TMR_GROUND181_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>4095)return lost();\n"
#elif TMR_PIVOT_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#else
    "      x.target!==(epoch.side==='L'?1:2)||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#endif
    "  note('state',x);\n"
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인');\n"
    "  if(x.phase==='LINK_STOP'){\n"
#if TMR_MANUAL_ENABLED
    "    held=false;manual();\n"
#endif
    "    if(!ending)stopAt=now();\n"
    "    ending=true;result.textContent='출력 종료 · 정지 확인 중';return;\n"
```

</details>

### 10.4　tick · ws.onmessage

[air48.inc 기존 244~271행 · 반영 후 274~303행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L274-L303)

<details>
<summary>기존 코드</summary>

```c
    "ws.onopen=()=>ws.send('HELLO');ws.onclose=ws.onerror=lost;\n"
    "function tick(){\n"
    "  if(done)return;\n"
    "  if(ending){if(now()-stopAt>=1200)finish('정지 미확인');return}\n"
    "  if(live){\n"
    "    if(!held||!air.checked||side.value!==epoch.side||document.hidden||!document.hasFocus()||\n"
#if TMR_GROUND181_ENABLED
    "       now()-at>=200||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
#else
    "       now()-at>=200||now()-begin>=8500||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
#endif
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
#if TMR_GROUND181_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd4!==true||x.gd3||x.gd2m||x.gd2z||x.gd2||x.gd1))return lost();\n"
#elif TMR_GROUND180_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd2m!==true||x.gd2z===true||x.gd2===true||x.gd1===true))return lost();\n"
#elif TMR_GROUND179_ENABLED
    "  if(x.kind==='pv_state'&&x.gd1!==true)return lost();\n"
#endif
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　기한과 수신 화면의 일치를 검사한다.

**연결**　웹 소켓 상태를 입력 갱신과 세션 유효성 판단에 사용한다.

**변경**　AR1 전용 상태를 확인한다. 고정 시험의 8.5초 종료를 제외하고 갱신과 회신 기한은 유지한다.

**교체 범위**　[air48.inc 기존 244~271행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L274-L303) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    "ws.onopen=()=>ws.send('HELLO');ws.onclose=ws.onerror=lost;\n"
    "function tick(){\n"
    "  if(done)return;\n"
    "  if(ending){if(now()-stopAt>=1200)finish('정지 미확인');return}\n"
    "  if(live){\n"
    "    if(!held||!air.checked||side.value!==epoch.side||document.hidden||!document.hasFocus()||\n"
#if TMR_MANUAL_ENABLED
    "       now()-at>=200||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
#else
    "       now()-at>=200||now()-begin>=8500||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
#endif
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
#if TMR_AIR182_ENABLED
    "  if(x.kind==='pv_state'&&(x.ar1!==true||x.gd4||x.gd3||x.gd2m||x.gd2z||x.gd2||x.gd1))return lost();\n"
#elif TMR_GROUND181_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd4!==true||x.gd3||x.gd2m||x.gd2z||x.gd2||x.gd1))return lost();\n"
#elif TMR_GROUND180_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd2m!==true||x.gd2z===true||x.gd2===true||x.gd1===true))return lost();\n"
#elif TMR_GROUND179_ENABLED
    "  if(x.kind==='pv_state'&&x.gd1!==true)return lost();\n"
#endif
```

</details>

### 10.5　arm.onclick · keydown · keyup

[air48.inc 기존 202~239행 · 반영 후 226~269행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L226-L269)

<details>
<summary>기존 코드</summary>

```c
    "arm.onclick=()=>{\n"
    "  if(arm.disabled||!air.checked||!tags[side.value]||pressed||!ready())return;\n"
    "  epoch={boot:view.boot,session:view.session,side:side.value};\n"
    "  air.disabled=side.disabled=arm.disabled=true;stop.disabled=false;prepared=now()+5000;\n"
#if TMR_PIVOT_ENABLED
    "  result.textContent='우회전 선택 · D 입력 대기';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 선택 · W 입력 대기';\n"
#endif
    "};\n"
    "stop.onclick=()=>cancel('button');air.onchange=side.onchange=draw;\n"
    "window.addEventListener('keydown',e=>{\n"
    "  if(e.code==='Space'){e.preventDefault();cancel('space');return}\n"
#if TMR_GROUND181_ENABLED
    "  if(e.code==='ArrowUp'||e.code==='ArrowDown'){\n"
    "    if(!live||!held)return;\n"
    "    e.preventDefault();\n"
    "    if(e.isTrusted&&!e.repeat&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.shiftKey)\n"
    "      adjust(e.code==='ArrowUp'?1:-1);\n"
    "    return;\n"
    "  }\n"
#endif
#if TMR_PIVOT_ENABLED
    "  if(!e.isTrusted||e.code!=='KeyD'||e.repeat||pressed)return;\n"
#else
    "  if(!e.isTrusted||e.code!=='KeyW'||e.repeat||pressed)return;\n"
#endif
    "  pressed=true;\n"
    "  if(e.ctrlKey||e.altKey||e.shiftKey||e.metaKey||document.hidden||\n"
    "     !document.hasFocus()||!prepared||now()>=prepared||!ready()||live||done)return draw();\n"
    "  held=true;start();\n"
    "});\n"
    "window.addEventListener('keyup',e=>{\n"
#if TMR_PIVOT_ENABLED
    "  if(e.code==='KeyD'){pressed=false;cancel('keyup');draw()}\n"
#else
    "  if(e.code==='KeyW'){pressed=false;cancel('keyup');draw()}\n"
#endif
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　준비 후 새 키 입력을 확인한다.

**연결**　실제 S 입력만 출발에 사용하며 키 해제는 취소로 전달한다.

**변경**　D와 W를 배제하고 S를 명시한다. 반복·보조키·포커스 상실과 준비 전 입력 제한은 유지한다.

**교체 범위**　[air48.inc 기존 202~239행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L226-L269) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    "arm.onclick=()=>{\n"
    "  if(arm.disabled||!air.checked||!tags[side.value]||pressed||!ready())return;\n"
    "  epoch={boot:view.boot,session:view.session,side:side.value};\n"
    "  air.disabled=side.disabled=arm.disabled=true;stop.disabled=false;prepared=now()+5000;\n"
#if TMR_AIR182_ENABLED
    "  result.textContent='오른쪽 후진 · S 입력 대기';\n"
#elif TMR_PIVOT_ENABLED
    "  result.textContent='우회전 선택 · D 입력 대기';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 선택 · W 입력 대기';\n"
#endif
    "};\n"
    "stop.onclick=()=>cancel('button');air.onchange=side.onchange=draw;\n"
    "window.addEventListener('keydown',e=>{\n"
    "  if(e.code==='Space'){e.preventDefault();cancel('space');return}\n"
#if TMR_MANUAL_ENABLED
    "  if(e.code==='ArrowUp'||e.code==='ArrowDown'){\n"
    "    if(!live||!held)return;\n"
    "    e.preventDefault();\n"
    "    if(e.isTrusted&&!e.repeat&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.shiftKey)\n"
    "      adjust(e.code==='ArrowUp'?1:-1);\n"
    "    return;\n"
    "  }\n"
#endif
#if TMR_AIR182_ENABLED
    "  if(!e.isTrusted||e.code!=='KeyS'||e.repeat||pressed)return;\n"
#elif TMR_PIVOT_ENABLED
    "  if(!e.isTrusted||e.code!=='KeyD'||e.repeat||pressed)return;\n"
#else
    "  if(!e.isTrusted||e.code!=='KeyW'||e.repeat||pressed)return;\n"
#endif
    "  pressed=true;\n"
    "  if(e.ctrlKey||e.altKey||e.shiftKey||e.metaKey||document.hidden||\n"
    "     !document.hasFocus()||!prepared||now()>=prepared||!ready()||live||done)return draw();\n"
    "  held=true;start();\n"
    "});\n"
    "window.addEventListener('keyup',e=>{\n"
#if TMR_AIR182_ENABLED
    "  if(e.code==='KeyS'){pressed=false;cancel('keyup');draw()}\n"
#elif TMR_PIVOT_ENABLED
    "  if(e.code==='KeyD'){pressed=false;cancel('keyup');draw()}\n"
#else
    "  if(e.code==='KeyW'){pressed=false;cancel('keyup');draw()}\n"
#endif
```

</details>

### 10.6　cancel · start

[air48.inc 기존 165~201행 · 반영 후 185~225행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L185-L225)

<details>
<summary>기존 코드</summary>

```c
    "function cancel(why){\n"
    "  held=false;\n"
    "  if(done||ending)return;\n"
    "  if(!live){\n"
    "    prepared=0;air.disabled=side.disabled=false;stop.disabled=true;draw();return;\n"
    "  }\n"
    "  ending=true;stopAt=now();note('stop',{why});\n"
#if TMR_GROUND181_ENABLED
    "  record.stopInput=why;manual();\n"
#endif
    "  result.textContent='중단 요청 · 정지 확인 중';\n"
    "  send('RELEASE',',sel=1');\n"
    "}\n"
    "function start(){\n"
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44))return;\n"
    "  if(now()-at>=20)return;\n"
    "  begin=now();live=true;\n"
#if TMR_GROUND181_ENABLED
    "  record={schema:181,profile:tags.D,surfaceCheck:air.checked,mode:'MAN181',startPct:12,maxPct:20,pi:false,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND180_ENABLED
    "  record={schema:180,profile:tags.D,cutOnHit:true,surface:'carpet',levelsPm:[120,130,140,150,160,170,180,190,200],halfMs:25,minCount:5,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND179_ENABLED
    "  record={schema:179,profile:tags.D,surface:'carpet',goal:[400,-400],start:[120,-120],utc:new Date().toISOString(),...epoch,events:[]};\n"
#else
    "  record={schema:48,utc:new Date().toISOString(),...epoch,events:[]};\n"
#endif
    "  result.textContent='시험 요청 전송';\n"
#if TMR_GROUND181_ENABLED
    "  send('GD4_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND180_ENABLED
    "  send('GD2_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND179_ENABLED
    "  send('GD1_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#else
    "  send('AS1_W',',k='+view.k44+',p='+tags[epoch.side]);\n"
#endif
    "}\n"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　사용자 중단과 새 요청을 구분하고 기록을 시작한다.

**연결**　브라우저에서 AR1_S 또는 RELEASE를 전송한다.

**변경**　기존 D 요청과 분리하고 방향·고정 확인·시작값과 종료 입력을 JSON에 남긴다.

**교체 범위**　[air48.inc 기존 165~201행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L185-L225) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    "function cancel(why){\n"
    "  held=false;\n"
    "  if(done||ending)return;\n"
    "  if(!live){\n"
    "    prepared=0;air.disabled=side.disabled=false;stop.disabled=true;draw();return;\n"
    "  }\n"
    "  ending=true;stopAt=now();note('stop',{why});\n"
#if TMR_MANUAL_ENABLED
    "  record.stopInput=why;manual();\n"
#endif
    "  result.textContent='중단 요청 · 정지 확인 중';\n"
    "  send('RELEASE',',sel=1');\n"
    "}\n"
    "function start(){\n"
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44))return;\n"
    "  if(now()-at>=20)return;\n"
    "  begin=now();live=true;\n"
#if TMR_AIR182_ENABLED
    "  record={schema:182,profile:tags.R,liftedCheck:air.checked,mode:'AIR182',direction:'reverse',startPct:12,maxPct:20,pi:false,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND181_ENABLED
    "  record={schema:181,profile:tags.D,surfaceCheck:air.checked,mode:'MAN181',startPct:12,maxPct:20,pi:false,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND180_ENABLED
    "  record={schema:180,profile:tags.D,cutOnHit:true,surface:'carpet',levelsPm:[120,130,140,150,160,170,180,190,200],halfMs:25,minCount:5,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND179_ENABLED
    "  record={schema:179,profile:tags.D,surface:'carpet',goal:[400,-400],start:[120,-120],utc:new Date().toISOString(),...epoch,events:[]};\n"
#else
    "  record={schema:48,utc:new Date().toISOString(),...epoch,events:[]};\n"
#endif
    "  result.textContent='시험 요청 전송';\n"
#if TMR_AIR182_ENABLED
    "  send('AR1_S',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND181_ENABLED
    "  send('GD4_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND180_ENABLED
    "  send('GD2_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND179_ENABLED
    "  send('GD1_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#else
    "  send('AS1_W',',k='+view.k44+',p='+tags[epoch.side]);\n"
#endif
    "}\n"
```

</details>

### 10.7　finish

[air48.inc 기존 143~151행 · 반영 후 163~171행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L163-L171)

<details>
<summary>기존 코드</summary>

```c
    "function finish(text){\n"
    "  if(done)return;\n"
    "  done=true;held=false;stop.disabled=true;arm.disabled=true;\n"
#if TMR_GROUND181_ENABLED
    "  manual();\n"
#endif
    "  result.textContent=text;\n"
    "  if(record){\n"
    "    note('end',{text});record.result=text;save.disabled=false;\n"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　세션의 최종 표시와 저장 가능 여부를 정한다.

**연결**　종료 결과를 기록하고 조절 버튼을 갱신한다.

**변경**　AR1도 끝난 뒤에는 듀티를 바꿀 수 없다.

**교체 범위**　[air48.inc 기존 143~151행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L163-L171) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    "function finish(text){\n"
    "  if(done)return;\n"
    "  done=true;held=false;stop.disabled=true;arm.disabled=true;\n"
#if TMR_MANUAL_ENABLED
    "  manual();\n"
#endif
    "  result.textContent=text;\n"
    "  if(record){\n"
    "    note('end',{text});record.result=text;save.disabled=false;\n"
```

</details>

### 10.8　tags · adjustable · manual · adjust

[air48.inc 기존 101~132행 · 반영 후 115~152행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L115-L152)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
    "const tags={D:'" TMR_PIVOT_TAG "'};\n"
#elif TMR_GROUND179_ENABLED
    "const tags={D:'G179D12040005S'};\n"
#else
    "const tags={L:'MXULF090050143',R:'MXURF090050167'};\n"
#endif
    "let view,epoch,at=0,prepared=0,held=false,live=false,ending=false,done=false;\n"
    "let q=0,awaiting=0,sentAt=0,begin=0,record=null,pressed=false,stopAt=0;\n"
    "air.checked=false;side.value='';\n"
    "function note(event,fields={}){\n"
    "  if(record)record.events.push({ms:Math.round(now()-begin),event,...fields});\n"
    "}\n"
#if TMR_GROUND181_ENABLED
    "let pct=12;\n"
    "function adjustable(){\n"
    "  return held&&live&&!done&&!ending&&view?.phase==='LINK'&&view.fresh===true&&\n"
    "    now()-at<150&&view.left===10*pct&&view.right===-10*pct;\n"
    "}\n"
    "function manual(){\n"
    "  const ok=adjustable();\n"
    "  get('less').disabled=!ok||pct===12;\n"
    "  get('more').disabled=!ok||pct===20;\n"
    "  get('request').textContent='요청 '+pct+'%';\n"
    "}\n"
    "function adjust(delta){\n"
    "  if(!adjustable()||pct+delta<12||pct+delta>20)return;\n"
    "  pct+=delta;note('set',{pct});manual();\n"
    "}\n"
    "get('more').onclick=e=>{if(e.isTrusted)adjust(1)};\n"
    "get('less').onclick=e=>{if(e.isTrusted)adjust(-1)};\n"
#endif
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　프로필, 적용값과 다음 조절의 가능 여부를 결정한다.

**연결**　마지막 상태와 요청 듀티를 비교해 버튼과 화살표 입력에 반영한다.

**변경**　오른쪽만 음수이고 왼쪽이 0인 경우에 다음 조절을 허용한다. 빠르게 연속 입력해도 요청을 쌓지 않는다.

**교체 범위**　[air48.inc 기존 101~132행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L115-L152) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_AIR182_ENABLED
    "const tags={R:'" TMR_AXIS_TAG "'};\n"
#elif TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
    "const tags={D:'" TMR_AXIS_TAG "'};\n"
#elif TMR_GROUND179_ENABLED
    "const tags={D:'G179D12040005S'};\n"
#else
    "const tags={L:'MXULF090050143',R:'MXURF090050167'};\n"
#endif
    "let view,epoch,at=0,prepared=0,held=false,live=false,ending=false,done=false;\n"
    "let q=0,awaiting=0,sentAt=0,begin=0,record=null,pressed=false,stopAt=0;\n"
    "air.checked=false;side.value='';\n"
    "function note(event,fields={}){\n"
    "  if(record)record.events.push({ms:Math.round(now()-begin),event,...fields});\n"
    "}\n"
#if TMR_MANUAL_ENABLED
    "let pct=12;\n"
    "function adjustable(){\n"
    "  return held&&live&&!done&&!ending&&view?.phase==='LINK'&&view.fresh===true&&\n"
#if TMR_AIR182_ENABLED
    "    now()-at<150&&view.left===0&&view.right===-10*pct;\n"
#else
    "    now()-at<150&&view.left===10*pct&&view.right===-10*pct;\n"
#endif
    "}\n"
    "function manual(){\n"
    "  const ok=adjustable();\n"
    "  get('less').disabled=!ok||pct===12;\n"
    "  get('more').disabled=!ok||pct===20;\n"
    "  get('request').textContent='요청 '+pct+'%';\n"
    "}\n"
    "function adjust(delta){\n"
    "  if(!adjustable()||pct+delta<12||pct+delta>20)return;\n"
    "  pct+=delta;note('set',{pct});manual();\n"
    "}\n"
    "get('more').onclick=e=>{if(e.isTrusted)adjust(1)};\n"
    "get('less').onclick=e=>{if(e.isTrusted)adjust(-1)};\n"
#endif
```

</details>

### 10.9　PAGE · 선택과 버튼

[air48.inc 기존 28~89행 · 반영 후 30~103행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L30-L103)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND181_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 MAN181　 /　 GD4</header>\n"
#elif TMR_GROUND180_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 180　 /　 GD2 · M50</header>\n"
#elif TMR_GROUND179_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 179　 /　 GD1</header>\n"
#else
    "<header>TRACKED MOBILE ROBOT　 /　 C-48　 /　 AS1</header>\n"
#endif
#if TMR_GROUND181_ENABLED
    "<h1>카펫 우회전 · 수동 듀티</h1>\n"
#elif TMR_GROUND180_ENABLED
    "<h1>우회전 방향 · 좌우 개별 기동 측정</h1>\n"
#elif TMR_GROUND179_ENABLED
    "<h1>제자리 우회전</h1>\n"
#else
    "<h1>공중 단측 전진</h1>\n"
#endif
#include "k1_panel.inc"
    "<article>\n"
#if TMR_GROUND181_ENABLED
    "<div class=\"row\"><strong>왼쪽 전진 · 오른쪽 후진</strong><small>12~20% · 속도 PI 꺼짐</small></div>\n"
#elif TMR_GROUND180_ENABLED
    "<div class=\"row\"><strong>12 → 20% · 단계당 약 50 ms</strong><small>먼저 기동한 축은 0% 유지 · 1회</small></div>\n"
    "<p><strong>최대 500 ms · 역회전 자동 중단 없음</strong><br>새 KEEP을 기다리는 동안 기존 출력이 유지될 수 있습니다. 역방향 이동은 기동에 포함하지 않습니다.</p>\n"
#elif TMR_GROUND179_ENABLED
    "<div class=\"row\"><strong>출발 12% · PI 상한 10% · 최대 5초</strong><small>좌 +400 / 우 −400 CPS · 1회</small></div>\n"
#else
    "<div class=\"row\"><strong>고정 듀티 9% · 전진 5초</strong><small>한 번 기동할 때 한쪽만 시험</small></div>\n"
#endif
#if TMR_PIVOT_ENABLED
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 카펫 시험 구역을 비웠고 궤도 밖에서 즉시 차단할 수 있습니다.</label>\n"
#else
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 차체를 고정했고 두 궤도 주변이 비어 있습니다.</label>\n"
#endif
    "<div class=\"row\">\n"
#if TMR_PIVOT_ENABLED
    "<select id=\"side\" aria-label=\"방향 확인\" autocomplete=\"off\"><option value=\"\">방향 확인</option><option value=\"D\">왼쪽 전진 · 오른쪽 후진</option></select>\n"
#else
    "<select id=\"side\" aria-label=\"시험할 궤도\" autocomplete=\"off\"><option value=\"\">궤도 선택</option><option value=\"L\">왼쪽만</option><option value=\"R\">오른쪽만</option></select>\n"
#endif
    "<button id=\"arm\" disabled>준비</button>\n"
    "</div>\n"
#if TMR_GROUND181_ENABLED
    "<p>D를 누르는 동안만 출력합니다. 적용값을 확인한 뒤 ↑·↓ 또는 버튼으로 양쪽을 1%p씩 조절하세요. 움직이지 않아도 현재 출력이 유지됩니다.</p>\n"
    "<div class=\"row\"><button id=\"less\" disabled>− 1%p ↓</button><strong id=\"request\" aria-live=\"polite\">요청 12%</strong><button id=\"more\" disabled>+ 1%p ↑</button></div>\n"
    "<p>종료는 D 놓기 · Space · 종료 버튼입니다. 걸림이나 이상 발열 시 즉시 차단하세요.</p>\n"
#elif TMR_GROUND180_ENABLED
    "<p>D를 유지하는 동안 먼저 기동한 쪽의 출력을 끄고 다른 쪽만 올립니다. 한쪽만 구동할 때 차체가 이동할 수 있습니다. 두 값 확인 또는 상한에서 종료합니다. 보호 조건이 걸리면 더 일찍 끝납니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#elif TMR_GROUND179_ENABLED
    "<p>준비 후 D를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#else
    "<p>준비 후 W를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#endif
    "<small>전류와 온도는 기록합니다. 과전류·과열 자동 차단 기능은 없습니다.</small>\n"
    "</article>\n"
    "<aside>\n"
#if TMR_GROUND181_ENABLED
    "<div class=\"row\"><output id=\"result\">상태 수신 대기</output><button id=\"stop\" disabled>종료 · Space</button></div>\n"
#else
    "<div class=\"row\"><output id=\"result\">상태 수신 대기</output><button id=\"stop\" disabled>중단 · Space</button></div>\n"
#endif
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　시험 방향과 고정 확인, 입력 방법을 제공한다.

**연결**　선택값 R과 공중 고정 체크를 준비 조건으로 전달한다.

**변경**　오른쪽 후진 한 가지만 표시한다. S 유지, 1%p 변경, 종료 방법과 자동 차단 한계를 명시한다.

**교체 범위**　[air48.inc 기존 28~89행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L30-L103) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_AIR182_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 AIR182　 /　 AR1</header>\n"
#elif TMR_GROUND181_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 MAN181　 /　 GD4</header>\n"
#elif TMR_GROUND180_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 180　 /　 GD2 · M50</header>\n"
#elif TMR_GROUND179_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 179　 /　 GD1</header>\n"
#else
    "<header>TRACKED MOBILE ROBOT　 /　 C-48　 /　 AS1</header>\n"
#endif
#if TMR_AIR182_ENABLED
    "<h1>공중 시험 · 오른쪽만 후진</h1>\n"
#elif TMR_GROUND181_ENABLED
    "<h1>카펫 우회전 · 수동 듀티</h1>\n"
#elif TMR_GROUND180_ENABLED
    "<h1>우회전 방향 · 좌우 개별 기동 측정</h1>\n"
#elif TMR_GROUND179_ENABLED
    "<h1>제자리 우회전</h1>\n"
#else
    "<h1>공중 단측 전진</h1>\n"
#endif
#include "k1_panel.inc"
    "<article>\n"
#if TMR_AIR182_ENABLED
    "<div class=\"row\"><strong>왼쪽 0% 고정 · 오른쪽 후진</strong><small>12~20% · 속도 PI 꺼짐</small></div>\n"
#elif TMR_GROUND181_ENABLED
    "<div class=\"row\"><strong>왼쪽 전진 · 오른쪽 후진</strong><small>12~20% · 속도 PI 꺼짐</small></div>\n"
#elif TMR_GROUND180_ENABLED
    "<div class=\"row\"><strong>12 → 20% · 단계당 약 50 ms</strong><small>먼저 기동한 축은 0% 유지 · 1회</small></div>\n"
    "<p><strong>최대 500 ms · 역회전 자동 중단 없음</strong><br>새 KEEP을 기다리는 동안 기존 출력이 유지될 수 있습니다. 역방향 이동은 기동에 포함하지 않습니다.</p>\n"
#elif TMR_GROUND179_ENABLED
    "<div class=\"row\"><strong>출발 12% · PI 상한 10% · 최대 5초</strong><small>좌 +400 / 우 −400 CPS · 1회</small></div>\n"
#else
    "<div class=\"row\"><strong>고정 듀티 9% · 전진 5초</strong><small>한 번 기동할 때 한쪽만 시험</small></div>\n"
#endif
#if TMR_PIVOT_ENABLED
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 카펫 시험 구역을 비웠고 궤도 밖에서 즉시 차단할 수 있습니다.</label>\n"
#else
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 차체를 고정했고 두 궤도 주변이 비어 있습니다.</label>\n"
#endif
    "<div class=\"row\">\n"
#if TMR_AIR182_ENABLED
    "<select id=\"side\" aria-label=\"시험할 궤도\" autocomplete=\"off\"><option value=\"\">방향 확인</option><option value=\"R\">오른쪽만 후진</option></select>\n"
#elif TMR_PIVOT_ENABLED
    "<select id=\"side\" aria-label=\"방향 확인\" autocomplete=\"off\"><option value=\"\">방향 확인</option><option value=\"D\">왼쪽 전진 · 오른쪽 후진</option></select>\n"
#else
    "<select id=\"side\" aria-label=\"시험할 궤도\" autocomplete=\"off\"><option value=\"\">궤도 선택</option><option value=\"L\">왼쪽만</option><option value=\"R\">오른쪽만</option></select>\n"
#endif
    "<button id=\"arm\" disabled>준비</button>\n"
    "</div>\n"
#if TMR_AIR182_ENABLED
    "<p>S를 누르는 동안 오른쪽만 후진합니다. ↑·↓ 또는 버튼으로 1%p씩 바꿉니다. 무반응이어도 자동으로 멈추지 않습니다.</p>\n"
    "<div class=\"row\"><button id=\"less\" disabled>− 1%p ↓</button><strong id=\"request\" aria-live=\"polite\">요청 12%</strong><button id=\"more\" disabled>+ 1%p ↑</button></div>\n"
    "<p>S 놓기 · Space · 종료 버튼으로 중단합니다. 걸림·왼쪽 움직임·이상 발열 시 즉시 차단하세요.</p>\n"
#elif TMR_GROUND181_ENABLED
    "<p>D를 누르는 동안만 출력합니다. 적용값을 확인한 뒤 ↑·↓ 또는 버튼으로 양쪽을 1%p씩 조절하세요. 움직이지 않아도 현재 출력이 유지됩니다.</p>\n"
    "<div class=\"row\"><button id=\"less\" disabled>− 1%p ↓</button><strong id=\"request\" aria-live=\"polite\">요청 12%</strong><button id=\"more\" disabled>+ 1%p ↑</button></div>\n"
    "<p>종료는 D 놓기 · Space · 종료 버튼입니다. 걸림이나 이상 발열 시 즉시 차단하세요.</p>\n"
#elif TMR_GROUND180_ENABLED
    "<p>D를 유지하는 동안 먼저 기동한 쪽의 출력을 끄고 다른 쪽만 올립니다. 한쪽만 구동할 때 차체가 이동할 수 있습니다. 두 값 확인 또는 상한에서 종료합니다. 보호 조건이 걸리면 더 일찍 끝납니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#elif TMR_GROUND179_ENABLED
    "<p>준비 후 D를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#else
    "<p>준비 후 W를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#endif
    "<small>전류와 온도는 기록합니다. 과전류·과열 자동 차단 기능은 없습니다.</small>\n"
    "</article>\n"
    "<aside>\n"
#if TMR_MANUAL_ENABLED
    "<div class=\"row\"><output id=\"result\">상태 수신 대기</output><button id=\"stop\" disabled>종료 · Space</button></div>\n"
#else
    "<div class=\"row\"><output id=\"result\">상태 수신 대기</output><button id=\"stop\" disabled>중단 · Space</button></div>\n"
#endif
```

</details>

### 10.10　PAGE · 탭 제목

[air48.inc 기존 6~14행 · 반영 후 6~16행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L6-L16)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND181_ENABLED
    "<title>수동 우회전 · MAN181</title>\n"
#elif TMR_GROUND180_ENABLED
    "<title>지면 180 · M50 · 좌우 기동 듀티 측정</title>\n"
#elif TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　열려 있는 시험 화면을 구분한다.

**연결**　ESP32가 모드별 HTML을 브라우저에 제공한다.

**변경**　이전 우회전 탭과 구분되도록 시험 번호와 방향을 표시한다.

**교체 범위**　[air48.inc 기존 6~14행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L6-L16) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_AIR182_ENABLED
    "<title>AIR182 · 공중 오른쪽 후진</title>\n"
#elif TMR_GROUND181_ENABLED
    "<title>수동 우회전 · MAN181</title>\n"
#elif TMR_GROUND180_ENABLED
    "<title>지면 180 · M50 · 좌우 기동 듀티 측정</title>\n"
#elif TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
```

</details>

<a id="f11"></a>

## 11. tools / monitor_c46.py

### 11.1　Monitor.usb

[monitor_c46.py 기존 287~289행 · 반영 후 290~292행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L290-L292)

<details>
<summary>기존 코드</summary>

```python
            elif tag == b"MAN181":
                require(not self.air_end and not self.ground_end, "MAN181 duplicate")
                self.ground_end = manual181(raw)
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　수신한 종료행을 모드별로 구분한다.

**연결**　AIR182와 MAN181의 종료행을 공통 판독기에 전달한다.

**변경**　같은 기동의 중복 종료행을 허용하지 않는다.

**교체 범위**　[monitor_c46.py 기존 287~289행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L290-L292) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```python
            elif tag in (b"MAN181", b"AIR182"):
                require(not self.air_end and not self.ground_end, "manual duplicate")
                self.ground_end = manual181(raw)
```

</details>

### 11.2　Monitor.status

[monitor_c46.py 기존 227~232행 · 반영 후 230~235행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L230-L235)

<details>
<summary>기존 코드</summary>

```python
                return
            k, pair = msg["k1"], msg["pair41"]
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180", "GND181", "MAN181"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180", "GND181", "MAN181") and pair["drive"] is not True:
                return
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　Wi-Fi의 현재 상태를 받을지 결정한다.

**연결**　대조를 마친 상태를 같은 STM32 USB 시각에 결합한다.

**변경**　AIR182를 구동 모드로 구분하고 drive 확인을 유지한다.

**교체 범위**　[monitor_c46.py 기존 227~232행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L230-L235) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```python
                return
            k, pair = msg["k1"], msg["pair41"]
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180", "GND181", "MAN181", "AIR182"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180", "GND181", "MAN181", "AIR182") and pair["drive"] is not True:
                return
```

</details>

### 11.3　manual181

[monitor_c46.py 기존 55~76행 · 반영 후 55~79행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L55-L79)

<details>
<summary>기존 코드</summary>

```python
def manual181(raw):
    """USB summary only. A cancel does not prove a physical stop."""
    m = re.fullmatch(
        rb"MAN181,base=(\d{1,10}),phase=([1-5]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
        rb"reason=([a-z_]{1,24}),changes=(\d{1,4}),last_pm=(\d{1,3}),"
        rb"dl=(-?\d{1,4}),dr=(-?\d{1,4})\r\n", raw)
    require(m, "MAN181 format")
    base, phase, on, off, end, why, changes, pm, left, right = m.groups()
    base, phase, on, off, end, changes, pm, left, right = map(
        int, (base, phase, on, off, end, changes, pm, left, right))
    require(0 < base <= UINT32_MAX - 4095 and max(on, off, end) <= UINT32_MAX and
            why != b"done" and changes <= 4090 and max(abs(left), abs(right)) < 2100,
            "MAN181 range")
    if phase == 5:
        require(off == end and 120 <= pm <= 200 and pm % 10 == 0 and
                changes >= (pm - 120) // 10 and (changes - pm // 10) % 2 == 0,
                "MAN181 output")
    else:
        require(not any((changes, pm, on, off, left, right)), "MAN181 before PWM")
    return dict(gd_base=base, gd_phase=phase, gd_on=on, gd_off=off, gd_end=end,
                gd_reason=why.decode(), gd_updates=changes, gd_last_pm=pm,
                gd_last_l_count=left, gd_last_r_count=right, gd_outcome="manual")
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　USB 수동 종료 요약을 해석한다.

**연결**　Monitor.usb에서 받은 행을 기존 CSV 필드로 보관한다.

**변경**　AIR182의 마지막 오른쪽 듀티와 후진 변위에 별도 결과 이름을 준다. 왼쪽 진행이 기록된 요약은 오류다.

**교체 범위**　[monitor_c46.py 기존 55~76행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L55-L79) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```python
def manual181(raw):
    """USB summary only. A cancel does not prove a physical stop."""
    m = re.fullmatch(
        rb"(?:MAN181|AIR182),base=(\d{1,10}),phase=([1-5]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
        rb"reason=([a-z_]{1,24}),changes=(\d{1,4}),last_pm=(\d{1,3}),"
        rb"dl=(-?\d{1,4}),dr=(-?\d{1,4})\r\n", raw)
    require(m, "manual format")
    reverse = raw.startswith(b"AIR182,")
    base, phase, on, off, end, why, changes, pm, left, right = m.groups()
    base, phase, on, off, end, changes, pm, left, right = map(
        int, (base, phase, on, off, end, changes, pm, left, right))
    require(0 < base <= UINT32_MAX - 4095 and max(on, off, end) <= UINT32_MAX and
            why != b"done" and changes <= 4090 and max(abs(left), abs(right)) < 2100,
            "manual range")
    if reverse:
        require(left == 0, "AIR182 idle track")
    if phase == 5:
        require(off == end and 120 <= pm <= 200 and pm % 10 == 0 and
                changes >= (pm - 120) // 10 and (changes - pm // 10) % 2 == 0,
                "manual output")
    else:
        require(not any((changes, pm, on, off, left, right)), "manual before PWM")
    return dict(gd_base=base, gd_phase=phase, gd_on=on, gd_off=off, gd_end=end,
                gd_reason=why.decode(), gd_updates=changes, gd_last_pm=pm,
                gd_last_l_count=left, gd_last_r_count=right, gd_outcome="air_reverse" if reverse else "manual")
```

</details>

<a id="f12"></a>

## 12. tools / monitor_c46.html

### 12.1　paint

[monitor_c46.html 기존 234~246행 · 반영 후 234~250행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L234-L250)

<details>
<summary>기존 코드</summary>

```html
 const restart=net&&r.pair==="RESTART",trial=net&&["MAN181","GND181","GND180","GND179","AIR048"].includes(r.mode);
 badge("pair",restart?"ESP32 · STM32 재기동 감지 (RESTART)":"보드 대조　"+(net?r.pair:"—"),restart?"warn":"quiet");
 const stopText=!net?"S0 · 미확인":
  r.reason==="ESTOP_ACTIVE"?"S0 잠금 신호 (ESTOP_ACTIVE)":
  r.reason==="ESTOP_LATCHED"?"S0 해제 후 STM32 잠금 유지 (ESTOP_LATCHED)":
  trial&&r.state==="DISARMED"?"STM32 대기 (DISARMED)":
  trial?"STM32 · "+r.state+" / "+r.reason:"S0 잠금 미확인";
 badge("stop",stopText,net&&r.reason!=="ESTOP_ACTIVE"&&r.state!=="DISARMED"?"warn":"quiet");
 if(trial&&(restart||r.state==="FAULT"))problems.push("구동 차단 · "+[restart?"보드 재기동 감지":"",r.state==="FAULT"?r.reason:""].filter(Boolean).join(" · "));
 if(ok&&r.gd_outcome==="manual"){
   badge("drive","수동 출력 종료 · "+r.gd_reason+" · 변경 "+r.gd_updates+"회 · 마지막 "+r.gd_last_pm/10+"%",r.gd_reason==="cancel"?"quiet":"warn");
 }
 else if(net&&r.mode==="MAN181")badge("drive","수동 · 좌 "+r.left_pwm_permille/10+"% / 우 "+r.right_pwm_permille/10+"%","warn");
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　PC 모니터의 구동 표시를 갱신한다.

**연결**　Wi-Fi에서 적용값을 받고 USB에서 종료 사유를 받는다.

**변경**　우측 후진 듀티에 음수 부호를 붙이고 지시 방향 순변위를 표시한다.

**교체 범위**　[monitor_c46.html 기존 234~246행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L234-L250) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```html
 const restart=net&&r.pair==="RESTART",trial=net&&["AIR182","MAN181","GND181","GND180","GND179","AIR048"].includes(r.mode);
 badge("pair",restart?"ESP32 · STM32 재기동 감지 (RESTART)":"보드 대조　"+(net?r.pair:"—"),restart?"warn":"quiet");
 const stopText=!net?"S0 · 미확인":
  r.reason==="ESTOP_ACTIVE"?"S0 잠금 신호 (ESTOP_ACTIVE)":
  r.reason==="ESTOP_LATCHED"?"S0 해제 후 STM32 잠금 유지 (ESTOP_LATCHED)":
  trial&&r.state==="DISARMED"?"STM32 대기 (DISARMED)":
  trial?"STM32 · "+r.state+" / "+r.reason:"S0 잠금 미확인";
 badge("stop",stopText,net&&r.reason!=="ESTOP_ACTIVE"&&r.state!=="DISARMED"?"warn":"quiet");
 if(trial&&(restart||r.state==="FAULT"))problems.push("구동 차단 · "+[restart?"보드 재기동 감지":"",r.state==="FAULT"?r.reason:""].filter(Boolean).join(" · "));
 if(ok&&r.gd_outcome==="air_reverse"){
   badge("drive","오른쪽 후진 종료 · "+r.gd_reason+" · 마지막 −"+r.gd_last_pm/10+"% · 후진 순변위 "+r.gd_last_r_count+"카운트",r.gd_reason==="cancel"?"quiet":"warn");
 }
 else if(net&&r.mode==="AIR182")badge("drive","공중 후진 · 좌 "+r.left_pwm_permille/10+"% / 우 "+r.right_pwm_permille/10+"%","warn");
 else if(ok&&r.gd_outcome==="manual"){
   badge("drive","수동 출력 종료 · "+r.gd_reason+" · 변경 "+r.gd_updates+"회 · 마지막 "+r.gd_last_pm/10+"%",r.gd_reason==="cancel"?"quiet":"warn");
 }
 else if(net&&r.mode==="MAN181")badge("drive","수동 · 좌 "+r.left_pwm_permille/10+"% / 우 "+r.right_pwm_permille/10+"%","warn");
```

</details>

<a id="f13"></a>

## 13. tools / stm32_intellisense.py

### 13.1　inc_contexts

[stm32_intellisense.py 기존 19~28행 · 반영 후 19~29행](../../../03_Firmware/tools/stm32_intellisense.py#L19-L29)

<details>
<summary>기존 코드</summary>

```python
    gd2 = "-DTMR_GROUND180_ENABLED=1" in uart_args
    pivot = gd2 or "-DTMR_GROUND181_ENABLED=1" in uart_args or "-DTMR_GROUND179_ENABLED=1" in uart_args
    drive = pivot or "-DTMR_AIR48_ENABLED=1" in uart_args
    parent = "uart_mvp_protocol.c"
    previous = ""
    for enabled, child, header, guard in (
        (drive, "air48.inc", "uart_before_air48.h",
         "#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED\n#if TMR_DRIVE_LINK_ENABLED"),
        (pivot, "ground179.inc", "air48_before_ground179.h", "#if TMR_PIVOT_ENABLED"),
        (gd2, "ground180.inc", "ground179_before_ground180.h", "#if TMR_GROUND180_ENABLED"),
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　편집기에 포함 파일의 상위 선언을 공급한다.

**연결**　최근 Debug 빌드 명령에서 활성 옵션을 읽어 가상 헤더를 만든다.

**변경**　AIR182가 사용하는 축 관찰 함수도 포함한다. 보드 빌드 후 갱신하는 편집기용 설정이다.

**교체 범위**　[stm32_intellisense.py 기존 19~28행](../../../03_Firmware/tools/stm32_intellisense.py#L19-L29) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```python
    gd2 = "-DTMR_GROUND180_ENABLED=1" in uart_args
    pivot = gd2 or "-DTMR_GROUND181_ENABLED=1" in uart_args or "-DTMR_GROUND179_ENABLED=1" in uart_args
    axes = pivot or "-DTMR_AIR182_ENABLED=1" in uart_args
    drive = axes or "-DTMR_AIR48_ENABLED=1" in uart_args
    parent = "uart_mvp_protocol.c"
    previous = ""
    for enabled, child, header, guard in (
        (drive, "air48.inc", "uart_before_air48.h",
         "#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED\n#if TMR_DRIVE_LINK_ENABLED"),
        (axes, "ground179.inc", "air48_before_ground179.h", "#if TMR_AXIS_CONTROL_ENABLED"),
        (gd2, "ground180.inc", "ground179_before_ground180.h", "#if TMR_GROUND180_ENABLED"),
```

</details>

<a id="f14"></a>

## 14. stm32_uart_mvp / .cproject

### 14.1　CubeIDE Debug · 임시 설정

[.cproject 기존 44~45행 · 반영 후 44~45행](../../../03_Firmware/stm32_uart_mvp/.cproject#L44-L45)

<details>
<summary>기존 코드</summary>

```c
									<listOptionValue builtIn="false" value="TMR_AIR48_ENABLED=0"/>
									<listOptionValue builtIn="false" value="TMR_GROUND181_ENABLED=1"/>
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　STM32의 구동 프로필을 선택한다.

**연결**　Debug 전처리기에서 공통 헤더로 전달한다.

**변경**　기존 MAN181 선택만 AIR182로 바꾼다. ADC 진단과 Release 설정은 유지한다.

**교체 범위**　[.cproject 기존 44~45행](../../../03_Firmware/stm32_uart_mvp/.cproject#L44-L45) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
									<listOptionValue builtIn="false" value="TMR_AIR48_ENABLED=0"/>
									<listOptionValue builtIn="false" value="TMR_AIR182_ENABLED=1"/>
```

</details>

<a id="f15"></a>

## 15. main / CMakeLists.txt

### 15.1　ESP-IDF main · 임시 설정

[CMakeLists.txt 기존 10~10행 · 반영 후 10~10행](../../../03_Firmware/esp32_wifi_link/main/CMakeLists.txt#L10-L10)

<details>
<summary>기존 코드</summary>

```cmake
target_compile_definitions(${COMPONENT_LIB} PRIVATE TMR_GROUND181_ENABLED=1 TMR_AIR48_ENABLED=0)
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　ESP32의 구동 프로필을 선택한다.

**연결**　컴파일 옵션으로 UART 규격과 웹 화면을 동시에 선택한다.

**변경**　STM32와 동일한 AIR182 한 가지 모드만 켠다.

**교체 범위**　[CMakeLists.txt 기존 10~10행](../../../03_Firmware/esp32_wifi_link/main/CMakeLists.txt#L10-L10) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```cmake
target_compile_definitions(${COMPONENT_LIB} PRIVATE TMR_AIR182_ENABLED=1 TMR_AIR48_ENABLED=0)
```

</details>
