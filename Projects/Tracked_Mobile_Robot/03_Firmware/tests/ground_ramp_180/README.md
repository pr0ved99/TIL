# GND180 · 카펫 우회전 기동 듀티 측정

**현재 측정판은 [M50 · 함수별 변경과 확인 범위](m50.md)**다. GND180에서 역방향 엔코더 변위와 PWM 갱신 대기 5 ms 초과에 따른 자동 중단을 해제했다. 새 KEEP 전에는 다음 단계로 올리지 않는다. 기존 출력이 더 오래 유지될 수 있다. 사용자가 빌드와 Run을 완료했다. 양쪽 빌드의 M50 태그와 실물 ESP32 화면을 확인했다. 이 확인에 구동 시험은 포함하지 않았다.

## 이전 Z50 설치 기록과 코드

**현재 설치판은 Z50 · 소스 `51ad0d4d`**. [이번 변경의 기존 코드·판단·교체 범위](cut_on_hit.md)와 [USB 설치 기록](../../../assets/logs/sensor_design/2026-12-28_sensor_link_180/usb_Z50/README.md)을 확인한다. 두 보드 빌드와 설치를 마쳤다. [Z50 실측 5회](../../../assets/logs/sensor_design/2026-12-28_sensor_link_180/Z50_D/README.md) 중 5회차의 오른쪽 17%는 공중에서 관측했다. 카펫에서는 오른쪽 기동값이 미확인이다. 아래 코드는 반영본이라 다시 입력하지 않는다.

[기동 판정](../../stm32_uart_mvp/Core/Src/ground180.inc) · [종료 조건](#conditions) · [빌드](#build) · [전체 함수별 변경](#changes) · [모의 시험 코드](ramp_cases.py)

## 왜 먼저 기동한 쪽의 출력을 끄나

[첫 시험](../../../assets/logs/sensor_design/2026-12-28_sensor_link_180/carpet_D/README.md)은 첫 PWM 전 `first_keep`로 끝났다. [첫 출력 대기 수정](first_keep.md) 뒤 [두 번째 시험](../../../assets/logs/sensor_design/2026-12-28_sensor_link_180/carpet_D_02/README.md)에서는 왼쪽 13%를 유지하는 동안 오른쪽이 18%로 올라갔다. 345 ms에 112−12=100으로 편차 차단이 먼저 작동했다. 19·20%의 반응은 관측되지 않았다.

Z50은 D를 유지하는 동안 한 번만 측정한다. 예를 들어 왼쪽이 13%에서 연속 진행하면 **+12/−12 → +13/−13 → 0/−14 → 0/−15 → …** 순서로 쓴다. 오른쪽이 먼저 통과하면 왼쪽만 올린다. 먼저 끈 쪽은 같은 시험에서 다시 켜지지 않는다. 두 값 확인, 상한 소진 또는 중단 시 두 PWM을 모두 끈다. 실물에서 20%까지 도달한다고 보장할 수 없다.

**해석 범위**　두 구간을 처음 통과한 각 축의 듀티를 기록한다. 한쪽만 구동하는 동안 차체가 이동하거나 다른 축의 부하가 달라질 수 있다. 각 축의 결과로 동시 기동, 최저 정지 마찰 극복 듀티, 지속 선회 성능을 확정하지 않는다.

| 선택 | 판단 근거 |
|---|---|
| 12~20%, 1%p 간격 | 마지막 12%를 같은 방향으로 비교하고 한 단계씩 올린다. [과거 20% 카펫 기록](../../../assets/logs/sensor_design/2026-12-28_sensor_link_179/carpet_history.md)에서 1,020 CPS와 진행량 차이 111·113을 보았다. 20%는 사용자가 정한 탐색 상한이다. 기존 보호 한도는 유지한다. |
| 명목 25 ms 두 번 | 한 번에 튄 카운트를 제외한다. 100 ms 속력 표본이 두 단계를 걸칠 수 있어 각 단계의 실제 시간과 엔코더 누계로 판정한다. |
| 매 구간 25 ms당 5카운트 이상 | 200 CPS에 해당하는 임시 기준이다. 12%에서 관측된 우측 초반의 짧은 반응을 가려내기 위한 값이다. 기존 100 ms 로그로 당시의 25 ms 두 구간을 확정할 수는 없다. |
| 최대 아홉 단계, 명목 450 ms | 기존의 단계당 120 ms로는 9단계에 1,080 ms가 걸려 500 ms 기동 기한을 넘는다. 구간을 줄였으므로 관성이나 순간 반응의 영향을 더 받을 수 있다. 주 루프는 500 ms에 도달한 것을 확인하면 중단한다. 실물의 최악 지연은 측정 전이다. |

<a id="conditions"></a>
## 입력과 종료 조건

- 공통 준비, 전압 대조, 새 D 입력과 일회용 승인, SEL → ARM → ZERO → START → KEEP, 정지 상태 400 ms 대기는 유지한다. 출력은 왼쪽 전진과 오른쪽 후진이다. 브라우저가 듀티나 시간을 보내지 않는다.
- `g180_begin`은 적용 시각, 두 진행량과 직전 수신 번호를 저장한다. `g180_moving`은 `카운트 증가량 × 25 ≥ 5 × 실제 경과 ms`를 각 구간에 적용한다. 먼저 통과한 쪽은 다음 단계부터 g180_duty가 0을 반환한다. PWM이 0이어도 두 축의 진척과 방향을 계속 검사한다.
- `g180_observe`는 미확인 축만 10‰ 올리도록 예약한다. `g180_can_write`가 새 KEEP, 5 ms 이내의 갱신, 적용 순서와 상한을 검사한다. 수신을 비운 뒤 `air48_start`만 출력을 쓴다. ESP32는 시작 전후에 25 ms 간격으로 KEEP 전송을 시도하고 그 외에는 90 ms를 쓴다. 실제 수신 지연은 미확인이다. 브라우저가 키를 놓거나 초점을 잃으면 중단을 요청한다.
- 양쪽 기동 확인 또는 9단계 소진 시 두 PWM을 즉시 0으로 만들고 정지 관찰로 넘어간다. PI 전환과 자동 반복이 없다. 예를 들어 좌 12%, 우 14%에서 각각 통과하면 `+12/−12 → 0/−13 → 0/−14 → 0/0` 순서다.
- **중단 조건**에는 S0, 전압·센서 유효성·통신·출력 대조 이상, 역방향, 1,000 CPS, 2,100카운트, 좌우 차이 100카운트 도달이 포함된다. 통과한 축의 0%는 의도한 상태다. 출력 비교값이 다르거나, 다른 쪽이 구동 중에 어느 한쪽이라도 역방향으로 진행하면 중단한다. 시간 초과는 `ramp_timeout`, 다음 단계에 필요한 KEEP이 없으면 `ramp_keep`이다. 상한까지 가기 전에 끝날 수 있다. **과전류·과열 자동 차단은 없다.** 이 문서는 통전이나 실물 구동 지시를 포함하지 않는다.
- 100 ms TEL 사이에 두 단계가 들어갈 수 있다. `g180_levels`가 KEEP 회신에 구동 중 마지막으로 인가한 단계 `PlrX` 또는 양쪽 출력 종료 후의 이력 `ZlrX`를 담는다. P에서 단계가 다르면 낮은 쪽이 이미 0%다. ESP32는 회신의 단계 순서와 TEL의 실제 PWM을 구분한다. 증량에는 새 KEEP이 필요하다.
- STM32가 PWM 0 이후 정숙 200 ms를 보아야 `RlrX`를 보낸다. `l`과 `r`은 각각 0 미확인, 1~9는 12~20%다. `X`는 A에서 `(종류의 ASCII 값 + 3×l + 7×r) mod 23`만큼 이동한 검산 문자다. ESP32는 마지막 PWM·시각·세션을 대조하고 REST로 회신한다. STM32가 400 ms 정숙과 회신을 확인하면 DONE, 이후 ESP32는 DISARM 회신과 100 ms 간격 정지 표본 두 개를 별도로 요구한다.
- `g180_log`의 USB `step_ms=50,cut=1` 형식에서 `windows`는 `경과ms:좌증분:우증분`을 순서대로 기록한다. [PC 판독기](../../../04_PC_Serial_Control/tools/monitor_c46.py)는 완료 건의 각 단계와 기동 판정을 재계산한다. `l/r`은 단계 번호, PC의 `gd_hit_l_pm/gd_hit_r_pm`은 크기 ‰, JSON의 `hitPct`는 크기 %다. 미확인은 USB와 CSV에서 0, 최종 JSON `hitPct`에서는 `null`이다. 오류나 정지 미확인으로 끝난 JSON에는 최종 `hitPct`가 없을 수 있다.

| 결과 | 해석 |
|---|---|
| `LINK_OK` | 각 축이 한 번씩 기준 통과, 정지 증거 충족 |
| `LINK_LIMIT` | 20%까지 탐색한 축 중 미확인이 남음, 정지 증거 충족 |
| `LINK_ABORTED` | 중단 후 정지 증거 충족. USB에 남은 단계는 참고용 |
| `LINK_UNCONFIRMED` 또는 증거 누락 | 정지 미확인. 측정 성공으로 쓰지 않음 |

<a id="build"></a>
## 빌드 구성과 확인 범위

두 로컬 설정의 `TMR_GROUND179_ENABLED=1` 한 항목을 `TMR_GROUND180_ENABLED=1`로 교체했다. [STM32 Debug](../../stm32_uart_mvp/.cproject)와 [ESP32 main](../../esp32_wifi_link/main/CMakeLists.txt)에만 임시 적용하며 Git 커밋에서 제외한다. 공중 모드와 ADC 진단은 끈 상태다. 별도 선택이 없는 저장소 기본값은 SENSOR다.

1. 사용자가 기존 GND180 설정으로 두 보드를 빌드했다. STM32 Debug ELF와 ESP32 ELF·BIN에 `G180D120200Z50`을 확인했다. ESP32는 `gd2z`를 표시하고 JSON에 `cutOnHit:true`를 넣는다. 이전 세션과 GND180 표기는 같아 MATCH만으로 버전을 구분할 수 없다.
2. USB에서 새 화면과 저전압·출력 0을 확인했다. 설치와 실제 카펫 기동은 별도 결과로 기록한다.
3. [모의 시험 코드](ramp_cases.py)에 양쪽 선행 순서와 마지막 단계 기동, 상한 소진, 편차 차단, 브라우저와 옛 태그 거절을 반영했다. 요청대로 이번 PC 모의·회귀 검사는 실행하지 않았다. 과거 15% 초안의 결과를 여기에 적용하지 않는다.

<a id="changes"></a>
## 함수별 변경을 읽는 법

기준은 `496ef20c`다. 같은 파일은 기존 행 번호가 큰 부분부터 읽는다. **기존 코드** 링크는 기준 커밋, **교체 범위** 링크는 반영한 저장본을 가리킨다. 두 범위의 첫 행과 마지막 행을 모두 포함한다. 새 파일만 빈 파일 전체에 해당한다.

## 1. air48.h · 모드 선택과 g180_action

**기존 코드**　[air48.h 12~43행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/shared/air48.h#L12-L43)　기존 모드는 센서 관측, 공중 구동, 지면 PI를 선택했다.

```c
#ifndef TMR_GROUND179_ENABLED
#define TMR_GROUND179_ENABLED 0
#endif
#if (TMR_GROUND179_ENABLED != 0 && TMR_GROUND179_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED && TMR_AIR48_ENABLED)
#error "Choose exactly one drive profile or neither"
#endif
#define TMR_DRIVE_LINK_ENABLED (TMR_AIR48_ENABLED || TMR_GROUND179_ENABLED)

#if TMR_GROUND179_ENABLED
#define TMR_PAIR_NAME "GND179"
#define TMR_EXCHANGE "GD1"
#define TMR_SELECT "BV,GD1_D"
#define TMR_HOLD "BV,GD1_HOLD"
#define TMR_PAIR_DRIVE "true"
#define G179_TAG "G179D12040005S"
enum { G179_START = 120, G179_CAP = 100, G179_GOAL = 400,
       G179_SECONDS = 5, G179_MAX_CPS = 1000, G179_DISTANCE = 2100, G179_SKEW = 100 };
_Static_assert(sizeof(G179_TAG) == 15, "GD1 selection size");
#elif TMR_AIR48_ENABLED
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
```

**변경 판단**　구형 화면이나 다른 쪽 보드가 5초 PI로 해석하는 일을 막아야 한다.

### 교체 코드 · 반영본

**역할**　빌드할 때 두 보드가 사용할 명령 이름과 고정 조건을 정한다.

**연결**　브라우저의 선택, UART 쌍 확인, STM32 응답 생성과 ESP32 검산이 같은 정의를 읽는다.

**변경**　태그 G180D120200Z50이 0% 전환 규칙을 구분한다. P와 Z는 마지막으로 출력했던 단계 번호를 보관하고 R은 통과 단계나 0을 담는다.

**교체 범위**　[`shared/air48.h` 반영 후 12~74행](../../shared/air48.h#L12-L74)　기존 12~43행을 교체하고 범위 밖은 유지한다.

```c
#ifndef TMR_GROUND179_ENABLED
#define TMR_GROUND179_ENABLED 0
#endif
#ifndef TMR_GROUND180_ENABLED
#define TMR_GROUND180_ENABLED 0
#endif
#if (TMR_GROUND179_ENABLED != 0 && TMR_GROUND179_ENABLED != 1) || \
    (TMR_GROUND180_ENABLED != 0 && TMR_GROUND180_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED + TMR_GROUND180_ENABLED + TMR_AIR48_ENABLED > 1)
#error "Select at most one drive profile"
#endif
#define TMR_PIVOT_ENABLED (TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED)
#define TMR_DRIVE_LINK_ENABLED (TMR_AIR48_ENABLED || TMR_PIVOT_ENABLED)

#if TMR_PIVOT_ENABLED
enum { G179_START = 120, G179_CAP = 100, G179_GOAL = 400,
       G179_SECONDS = 5, G179_MAX_CPS = 1000, G179_DISTANCE = 2100, G179_SKEW = 100 };
#endif
#if TMR_GROUND180_ENABLED
#define TMR_PAIR_NAME "GND180"
#define TMR_EXCHANGE "GD2"
#define TMR_SELECT "BV,GD2_D"
#define TMR_HOLD "BV,GD2_HOLD"
#define TMR_PAIR_DRIVE "true"
#define TMR_PIVOT_TAG "G180D120200Z50"
enum { G180_STEP = 10, G180_CAP = 200, G180_HALF_MS = 25, G180_MIN = 5,
       G180_LEVELS = 9, G180_LIMIT_MS = 500, G180_LEVEL_MS = 2 * G180_HALF_MS };
_Static_assert(sizeof(TMR_PIVOT_TAG) == 15 && G179_START + (G180_LEVELS - 1) * G180_STEP == G180_CAP &&
               G180_LEVELS <= 9 && G180_LEVEL_MS * G180_LEVELS < G180_LIMIT_MS, "GD2 ramp");

/* Z50 profile. P/Z carry the last powered levels, R the first hits.
 * Unequal P levels mean the LOWER side has already been set to zero.
 * A single altered level or kind must also fail the check character. */
static inline void g180_action(char out[5], char kind, unsigned left, unsigned right)
{
    out[0] = kind;
    out[1] = (char)('0' + left);
    out[2] = (char)('0' + right);
    out[3] = (char)('A' + ((unsigned)kind + 3U * left + 7U * right) % 23U);
    out[4] = 0;
}
#elif TMR_GROUND179_ENABLED
#define TMR_PAIR_NAME "GND179"
#define TMR_EXCHANGE "GD1"
#define TMR_SELECT "BV,GD1_D"
#define TMR_HOLD "BV,GD1_HOLD"
#define TMR_PAIR_DRIVE "true"
#define G179_TAG "G179D12040005S"
#define TMR_PIVOT_TAG G179_TAG
_Static_assert(sizeof(G179_TAG) == 15, "GD1 selection size");
#elif TMR_AIR48_ENABLED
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
```

## 2. link44.h · link44_tag

**기존 코드**　[link44.h 18~25행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/shared/link44.h#L18-L25)　기존 지면 경로는 G179 태그 한 개만 받았다.

```c
static inline bool link44_tag(const char *tag)
{
#if TMR_GROUND179_ENABLED
    return !strcmp(tag, G179_TAG);
#else
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
#endif
}
```

**변경 판단**　GD2 선택이 GD1 또는 공중 단측 요청과 섞이면 잘못된 시험이 실행될 수 있다.

### 교체 코드 · 반영본

**역할**　현재 모드에서 허용한 태그인지 검사한다.

**연결**　브라우저 명령 파서와 두 보드의 link44_format이 호출한다.

**변경**　지면 두 모드는 각각 자기 빌드의 TMR_PIVOT_TAG 전체와 일치해야 한다.

**교체 범위**　[`shared/link44.h` 반영 후 18~25행](../../shared/link44.h#L18-L25)　기존 18~25행을 교체하고 범위 밖은 유지한다.

```c
static inline bool link44_tag(const char *tag)
{
#if TMR_PIVOT_ENABLED
    return !strcmp(tag, TMR_PIVOT_TAG);
#else
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
#endif
}
```

## 3. ground180.inc · g180_begin · g180_duty · g180_can_write · g180_moving · g180_observe · g180_levels · g180_log

**기존 코드**　[기존 g179_observe 106~121행 비교용](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L106-L121)　기존에는 아래 비교 코드가 속도 창으로 출발을 확인하고 다음 PI 출력 두 개를 계산했다. 이 파일은 새로 만든다.

```c
    if (run && window) {
        /* The first window can include time before PWM. Do not count it. */
        if (g179.good >= 2U) {
            if (g179.pending) return "rx_timeout";
            for (unsigned i = 0; i < 2; ++i) {
                g179_axis_t *a = &g179.axis[i];
                a->next = g179_pi(a, dt, g179.updates);
                if (!a->next || a->next > G179_CAP) return "pi";
            }
            g179.pending = true;
            g179.pending_ms = tick;
        } else {
            g179.good = g179.seen && cps[0] && cps[1] ? g179.good + 1U : 0U;
            g179.seen = true;
        }
    }
```

**변경 판단**　100 ms 속력에는 직전 듀티가 섞인다. 12%의 짧은 반응 뒤 멎는 현상을 구분하려면 실제 적용 시점의 진행량과 연속 두 구간이 필요하다.

### 교체 코드 · 반영본

**역할**　매 단계의 시작 시각과 진행량, 첫 통과 단계, 다음 출력과 종료 근거를 관리한다.

**연결**　air48_start가 기준을 저장하고 쓰기를 검사한다. g179_observe가 새 표본을 전달하고 air48_log가 종료 후 기록을 꺼낸다.

**변경**　g180_duty가 통과한 쪽을 다음 단계부터 0으로 정한다. 남은 축만 올린다. PWM을 끈 축도 진행량을 계속 기록하며 처음 통과한 값을 유지한다. USB에 cut=1과 최대 열여덟 구간을 남긴다.

**교체 범위**　[`stm32_uart_mvp/Core/Src/ground180.inc` 반영 후 1~125행](../../stm32_uart_mvp/Core/Src/ground180.inc#L1-L125)　빈 파일 기준 1~1행 전체를 아래 내용으로 만든다.

```c
/* GD2 shares GD1's direction, encoder window, skew and settling guards.
 * A level contains two separate forward-progress intervals per track. */
_Static_assert(G180_CAP <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G180_LIMIT_MS <= GROUND_BOOST_MS, "GD2 output bounds");
static struct {
    uint32_t start, anchor_ms, anchor[2];
    unsigned hit[2], halves, keep, start_rx_index;
    unsigned char dt[2 * G180_LEVELS], counts[2 * G180_LEVELS][2];
    char offer[5];
} g180;

static void g180_begin(uint32_t at)
{
    g180.start = g180.anchor_ms = at;
    g180.keep = dry44.index;
    for (unsigned i = 0; i < 2; ++i) g180.anchor[i] = g179.axis[i].progress;
}

/* A hit is final for this selection. The next write removes that PWM.
 * During the pending interval the previous pair is still being checked. */
static int g180_duty(unsigned axis, unsigned level)
{
    if (g180.hit[axis] && g180.hit[axis] < level) return 0;
    return G179_START + (int)(level - 1U) * G180_STEP;
}

/* Never issue a queued increase after a fault, stale count or incomplete RX. */
static bool g180_can_write(uint32_t at, int left, int right)
{
    const int request[2] = {left, right};
    if (dry44.index <= g180.keep || at - g179.pending_ms > 5U || at - air48.on >= G180_LIMIT_MS ||
        g179.updates >= G180_LEVELS - 1U || g180.halves != (g179.updates + 1U) * 2U)
        return false;
    const unsigned level = g179.updates + 1U;
    for (unsigned i = 0; i < 2; ++i) {
        if (g180.hit[i] > level || g179.axis[i].applied != g180_duty(i, level) ||
            request[i] != g180_duty(i, level + 1U) ||
            (g180.hit[i] ? request[i] != 0 : request[i] != g179.axis[i].applied + G180_STEP) ||
            request[i] < 0 || request[i] > G180_CAP)
            return false;
    }
    return left || right;
}

static bool g180_moving(unsigned n, unsigned i)
{
    return g180.counts[n][i] * G180_HALF_MS >= G180_MIN * g180.dt[n];
}

static const char *g180_observe(uint32_t sample, uint32_t now)
{
    if (g179.pending) return NULL;
    unsigned n = g180.halves;
    if (n >= 2U * G180_LEVELS || n / 2U != g179.updates) return "ramp_state";
    /* A poll can still see the last sample from before the PWM write. */
    if (sample - g180.start > now - g180.start) return NULL;
    uint32_t dt = sample - g180.anchor_ms;
    if (dt < G180_HALF_MS) return NULL;
    if (dt > G180_HALF_MS + 20U || now - sample > 5U) return "ramp_sample";
    for (unsigned i = 0; i < 2; ++i) {
        uint32_t count = g179.axis[i].progress - g180.anchor[i];
        if (count * 1000U >= G179_MAX_CPS * dt) return "speed";
        /* Still log coast counts. Direction, distance, speed and skew
         * remain guarded on both tracks even with one compare at zero. */
        if (g179.axis[i].applied != g180_duty(i, g179.updates + 1U))
            return "ramp_state";
        g180.counts[n][i] = (unsigned char)count;
        g180.anchor[i] = g179.axis[i].progress;
    }
    g180.dt[n] = (unsigned char)dt;
    g180.anchor_ms = sample;
    ++g180.halves;
    if (!(n & 1U)) return NULL;

    unsigned level = g179.updates + 1U;
    for (unsigned i = 0; i < 2; ++i) {
        if (!g180.hit[i] && g180_moving(n - 1U, i) && g180_moving(n, i))
            g180.hit[i] = level;
    }
    if ((g180.hit[0] && g180.hit[1]) || level == G180_LEVELS) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
        return NULL;
    }
    for (unsigned i = 0; i < 2; ++i)
        g179.axis[i].next = g180_duty(i, level + 1U);
    g179.pending_ms = sample;
    g179.pending = true;
    return NULL;
}

/* Report the checked pair on KEEP even between two 100 ms TEL frames.
 * After power-off the pair is historical, not an instruction to reapply it. */
static const char *g180_levels(char kind)
{
    const unsigned level = g179.updates + 1U;
    const unsigned l = g179.axis[0].applied ? level : g180.hit[0];
    const unsigned r = g179.axis[1].applied ? level : g180.hit[1];
    g180_action(g180.offer, kind, l, r);
    return g180.offer;
}

/* Emit only after stop. Each triple is elapsed ms, left counts, right counts. */
static int g180_log(char *dst, unsigned size)
{
    int used = snprintf(dst, size,
        "GND180,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "step_ms=50,cut=1,steps=%u,l=%u,r=%u,dl=%lu,dr=%lu,windows=",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        (g179.axis[0].applied || g179.axis[1].applied) ? g179.updates + 1U : 0U,
        g180.hit[0], g180.hit[1],
        (unsigned long)g179.axis[0].progress, (unsigned long)g179.axis[1].progress);
    if (used < 0 || (unsigned)used >= size) return -1;
    for (unsigned n = 0; n < g180.halves; ++n) {
        int add = snprintf(dst + used, size - used, "%s%u:%u:%u", n ? "/" : "",
            (unsigned)g180.dt[n], (unsigned)g180.counts[n][0], (unsigned)g180.counts[n][1]);
        if (add < 0 || (unsigned)add >= size - used) return -1;
        used += add;
    }
    if (size - used < 3U) return -1;
    memcpy(dst + used, "\r\n", 3U);
    return used + 2;
}
```

## 4. ground179.inc · g179_observe

**기존 코드**　[ground179.inc 60~134행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L60-L134)　기존에는 기동 시간 초과를 no_start 또는 launch_timeout으로 나누고 첫 PI를 예약했다.

```c
static const char *g179_observe(encoder_sample_t e, uint32_t now, bool pending_irq)
{
    const bool run = air48.phase == A48_RUN, coast = air48.phase >= A48_COAST;
    const bool moving = run || coast;
    const int64_t raw[2] = {e.left_count, e.right_count};
    const int64_t origin[2] = {dry44.left, dry44.right};
    const int64_t cps[2] = {s_left_cps, -(int64_t)s_right_cps};
    uint32_t pos[2];
    bool changed = false;
    const uint32_t tick = air48.left_ms, dt = tick - g179.window;
    const bool window = moving && dt;
    if (window && (e.sample_ms != tick || dt < 100U || dt > 120U)) return "window";
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
    if (pending_irq) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
    }
    for (unsigned i = 0; i < 2; ++i) {
        g179_axis_t *a = &g179.axis[i];
        if (i ? raw[i] > origin[i] : raw[i] < origin[i]) return "reverse";
        const uint64_t distance = i ? (uint64_t)origin[i] - (uint64_t)raw[i] :
                                      (uint64_t)raw[i] - (uint64_t)origin[i];
        if (distance >= G179_DISTANCE) return "distance";
        pos[i] = (uint32_t)distance;
        if (!moving && (pos[i] || cps[i])) return "not_still";
        if (cps[i] >= G179_MAX_CPS || cps[i] <= -G179_MAX_CPS) return "speed";
        if (air48.last_sample == e.sample_ms &&
            (pos[i] != a->progress || cps[i] != a->cps)) return "sample";
        if (pending_irq) continue;
        if (coast && !air48.offered) {
            if (!g179_settling(a, pos[i], e.sample_ms, now)) return "reverse";
        } else if (pos[i] < a->progress || cps[i] < 0) return "reverse";
        if (window) {
            int32_t delta = (int32_t)pos[i] - (int32_t)a->anchor;
            if (delta * 1000 / (int32_t)dt != cps[i]) return "window";
            if (run && g179.good >= 2U && (!delta || !cps[i])) return "stalled";
            a->anchor = pos[i];
        } else if (moving && cps[i] != a->cps) return "window";
        if (pos[i] != a->progress || cps[i]) changed = true;
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
    if (pending_irq) return NULL;
    if (run && window) {
        /* The first window can include time before PWM. Do not count it. */
        if (g179.good >= 2U) {
            if (g179.pending) return "rx_timeout";
            for (unsigned i = 0; i < 2; ++i) {
                g179_axis_t *a = &g179.axis[i];
                a->next = g179_pi(a, dt, g179.updates);
                if (!a->next || a->next > G179_CAP) return "pi";
            }
            g179.pending = true;
            g179.pending_ms = tick;
        } else {
            g179.good = g179.seen && cps[0] && cps[1] ? g179.good + 1U : 0U;
            g179.seen = true;
        }
    }
    if (window) g179.window = tick;
    if (coast) {
        if (changed) {
            if (air48.offered) return "moved_after_rest";
            air48.still = now;
        }
        if (air48.still - air48.off >= 1600U) return "coast";
        if (!air48.confirmed && now - air48.still >= 400U) return "quiet_timeout";
    }
    air48.last_sample = e.sample_ms;
    air48.poll = now;
    return NULL;
}
```

**변경 판단**　기동 전 정체와 먼저 기동해 출력을 끈 축의 정지는 허용한다. 두 축의 역방향·속력·편차와 주기 이상 검사는 계속 필요하다.

### 교체 코드 · 반영본

**역할**　누계와 속력을 검산하고 구동 중의 진행량, 방향, 정지 후의 되돌림을 감시한다.

**연결**　air48_guard에서 호출된다. 반환한 오류명은 air48_trip과 USB 종료 기록으로 전달된다.

**변경**　GD2는 500 ms와 새 KEEP 기한을 확인한다. 기존 역방향·거리·속력·진행차 검사를 거친 후 매 표본을 g180_observe로 보낸다. GD1에는 기존 PI 분기를 유지한다.

**교체 범위**　[`stm32_uart_mvp/Core/Src/ground179.inc` 반영 후 64~151행](https://github.com/pr0ved99/TIL/blob/51ad0d4d2e1efff027c7a3bf5b92464aa2173c81/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L64-L151)　기존 60~134행을 교체하고 범위 밖은 유지한다.

```c
static const char *g179_observe(encoder_sample_t e, uint32_t now, bool pending_irq)
{
    const bool run = air48.phase == A48_RUN, coast = air48.phase >= A48_COAST;
    const bool moving = run || coast;
    const int64_t raw[2] = {e.left_count, e.right_count};
    const int64_t origin[2] = {dry44.left, dry44.right};
    const int64_t cps[2] = {s_left_cps, -(int64_t)s_right_cps};
    uint32_t pos[2];
    bool changed = false;
    const uint32_t tick = air48.left_ms, dt = tick - g179.window;
    const bool window = moving && dt;
    if (window && (e.sample_ms != tick || dt < 100U || dt > 120U)) return "window";
#if TMR_GROUND180_ENABLED
    if (run && now - air48.on >= G180_LIMIT_MS) return "ramp_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U &&
        dry44.index == g180.keep) return "ramp_keep";
#else
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
#endif
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
    if (pending_irq) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
    }
    for (unsigned i = 0; i < 2; ++i) {
        g179_axis_t *a = &g179.axis[i];
        if (i ? raw[i] > origin[i] : raw[i] < origin[i]) return "reverse";
        const uint64_t distance = i ? (uint64_t)origin[i] - (uint64_t)raw[i] :
                                      (uint64_t)raw[i] - (uint64_t)origin[i];
        if (distance >= G179_DISTANCE) return "distance";
        pos[i] = (uint32_t)distance;
        if (!moving && (pos[i] || cps[i])) return "not_still";
        if (cps[i] >= G179_MAX_CPS || cps[i] <= -G179_MAX_CPS) return "speed";
        if (air48.last_sample == e.sample_ms &&
            (pos[i] != a->progress || cps[i] != a->cps)) return "sample";
        if (pending_irq) continue;
        if (coast && !air48.offered) {
            if (!g179_settling(a, pos[i], e.sample_ms, now)) return "reverse";
        } else if (pos[i] < a->progress || cps[i] < 0) return "reverse";
        if (window) {
            int32_t delta = (int32_t)pos[i] - (int32_t)a->anchor;
            if (delta * 1000 / (int32_t)dt != cps[i]) return "window";
            if (run && g179.good >= 2U && (!delta || !cps[i])) return "stalled";
            a->anchor = pos[i];
        } else if (moving && cps[i] != a->cps) return "window";
        if (pos[i] != a->progress || cps[i]) changed = true;
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
    if (pending_irq) return NULL;
#if TMR_GROUND180_ENABLED
    if (run) {
        const char *fault = g180_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#else
    if (run && window) {
        /* The first window can include time before PWM. Do not count it. */
        if (g179.good >= 2U) {
            if (g179.pending) return "rx_timeout";
            for (unsigned i = 0; i < 2; ++i) {
                g179_axis_t *a = &g179.axis[i];
                a->next = g179_pi(a, dt, g179.updates);
                if (!a->next || a->next > G179_CAP) return "pi";
            }
            g179.pending = true;
            g179.pending_ms = tick;
        } else {
            g179.good = g179.seen && cps[0] && cps[1] ? g179.good + 1U : 0U;
            g179.seen = true;
        }
    }
#endif
    if (window) g179.window = tick;
    if (coast) {
        if (changed) {
            if (air48.offered) return "moved_after_rest";
            air48.still = now;
        }
        if (air48.still - air48.off >= 1600U) return "coast";
        if (!air48.confirmed && now - air48.still >= 400U) return "quiet_timeout";
    }
    air48.last_sample = e.sample_ms;
    air48.poll = now;
    return NULL;
}
```

## 5. ground179.inc · g179_axis_t · g179_pi와 측정 코드 선택

**기존 코드**　[ground179.inc 1~41행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L1-L41)　좌우 진행량과 PI 누산기를 한 파일에서 관리했다.

```c
/* GD1. Included only in the voltage-guarded dispatcher, never the duty bench.
 * Counts, speeds and PWM below are magnitudes along the commanded pivot. */
_Static_assert(G179_START <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G179_CAP == GROUND_PI_MAX_PM && G179_GOAL == GROUND_TURN_CPS &&
               G179_SECONDS == GROUND_TURN_SECONDS, "GD1 profile");

typedef struct {
    uint32_t progress, anchor, peak, back;
    int32_t cps, integral;
    int applied, next;
} g179_axis_t;

static struct {
    g179_axis_t axis[2];
    uint32_t window, pending_ms, first_ms;
    unsigned good, updates, first[2];
    bool seen, pending;
} g179;

/* Fixed-point PI in 0.000001 permille. Same gains, anti-windup and cap
 * as the 400 CPS loop. Only the first two feedforward values differ. */
static int g179_pi(g179_axis_t *a, uint32_t dt, unsigned n)
{
    const int32_t base = ground_base_milli(G179_GOAL);
    const int32_t cap = G179_CAP * 1000;
    if (base <= 0 || base > cap || dt < 100U || dt > 120U ||
        a->cps <= 0 || a->cps >= G179_MAX_CPS) return 0;
    const int32_t ff = n == 0 ? cap : n == 1 ? (cap + base) / 2 : base;
    const int32_t err = G179_GOAL - a->cps;
    const int32_t p = (ff + 100 * err) * 1000;
    if (p < 500000) return 0;
    int32_t sum = a->integral + 200 * err * (int32_t)dt;
    if (sum < -10000000) sum = -10000000;
    if (sum > 12000000) sum = 12000000;
    if (!((err > 0 && p + sum >= cap * 1000) || (err < 0 && p + sum < 500000)))
        a->integral = sum;
    int32_t raw = p + a->integral;
    if (raw < 500000) return 0;
    return raw >= cap * 1000 ? G179_CAP : (raw + 500000) / 1000000;
}

```

**변경 판단**　기동 중에는 단계 측정만 수행한다. 기존 부호와 정지 판정을 재사용해 두 모드가 같은 기준으로 멈추게 한다.

### 교체 코드 · 반영본

**역할**　좌우 상태를 저장하고 GD1에서 속력 오차로 다음 듀티를 계산한다.

**연결**　air48.inc가 이 파일을 포함하고 아래의 g179_observe가 선택된 계산을 부른다.

**변경**　GD2 빌드에서만 ground180.inc를 포함한다. 기존 g179_pi는 GD1 전용으로 남긴다.

**교체 범위**　[`stm32_uart_mvp/Core/Src/ground179.inc` 반영 후 1~45행](https://github.com/pr0ved99/TIL/blob/51ad0d4d2e1efff027c7a3bf5b92464aa2173c81/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L1-L45)　기존 1~41행을 교체하고 범위 밖은 유지한다.

```c
/* GD1 / GD2. Included only in the voltage-guarded dispatcher, never the duty bench.
 * Counts, speeds and PWM below are magnitudes along the commanded pivot. */
_Static_assert(G179_START <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G179_CAP == GROUND_PI_MAX_PM && G179_GOAL == GROUND_TURN_CPS &&
               G179_SECONDS == GROUND_TURN_SECONDS, "GD1 profile");

typedef struct {
    uint32_t progress, anchor, peak, back;
    int32_t cps, integral;
    int applied, next;
} g179_axis_t;

static struct {
    g179_axis_t axis[2];
    uint32_t window, pending_ms, first_ms;
    unsigned good, updates, first[2];
    bool seen, pending;
} g179;

#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#else
/* Fixed-point PI in 0.000001 permille. Same gains, anti-windup and cap
 * as the 400 CPS loop. Only the first two feedforward values differ. */
static int g179_pi(g179_axis_t *a, uint32_t dt, unsigned n)
{
    const int32_t base = ground_base_milli(G179_GOAL);
    const int32_t cap = G179_CAP * 1000;
    if (base <= 0 || base > cap || dt < 100U || dt > 120U ||
        a->cps <= 0 || a->cps >= G179_MAX_CPS) return 0;
    const int32_t ff = n == 0 ? cap : n == 1 ? (cap + base) / 2 : base;
    const int32_t err = G179_GOAL - a->cps;
    const int32_t p = (ff + 100 * err) * 1000;
    if (p < 500000) return 0;
    int32_t sum = a->integral + 200 * err * (int32_t)dt;
    if (sum < -10000000) sum = -10000000;
    if (sum > 12000000) sum = 12000000;
    if (!((err > 0 && p + sum >= cap * 1000) || (err < 0 && p + sum < 500000)))
        a->integral = sum;
    int32_t raw = p + a->integral;
    if (raw < 500000) return 0;
    return raw >= cap * 1000 ? G179_CAP : (raw + 500000) / 1000000;
}
#endif

```

## 6. air48.inc · link44_request

**기존 코드**　[air48.inc 393~471행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L393-L471)　지면 태그를 받고 누계를 초기화한 뒤 정숙하면 REST를 제안했다.

```c
        else if (now - m->ms >= SENSOR41_WAIT) why = "expired";
        else if (!link44_hex(line + 26, &id.session) ||
                 !link44_hex(line + 35, &id.base)) goto reject;
        else if (id.base <= s_last_seq) why = "sequence";
        else {
            memcpy(id.tag, line + 53, 14);
#if TMR_GROUND179_ENABLED
            if (!link44_tag(id.tag)) goto reject;
            air48.plan = (motor_bench_t){.run=G179_SECONDS};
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
    const bool confirm = air48.offered && !air48.confirmed;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE ||
        !air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false)) {
        if (initial) air67_decline(line, len, rx, now, "offer");
        goto reject;
    }
    const char *action = NULL;
    if (!index) {
        dry44.bound_esp = dry44.id.esp;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
#if TMR_GROUND179_ENABLED
        memset(&g179, 0, sizeof g179);
#endif
        air48.prev = air48.plan.side == 1U ? dry44.left : dry44.right;
        air48.last_sample = s_encoder_sample.sample_ms;
        air48.back_ms = 0U;
        air48.back_prev = 0;
        air48.back_cps = 0;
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
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) goto reject;
#if TMR_GROUND179_ENABLED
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
```

**변경 판단**　기동 후보를 확정한 STM32가 결과를 함께 보내야 화면이 드문 속도 보고만 보고 추정하는 일을 막을 수 있다.

### 교체 코드 · 반영본

**역할**　선택, 준비, 무출력, 시작, 유지와 정지 확인 요청을 순서대로 처리한다.

**연결**　검증된 UART 요청이 들어오면 세션 상태를 갱신하고 link44_format이 ECHO를 만든다.

**변경**　선택 시 상태를 초기화한다. P는 각 축의 마지막 인가 단계를 담는다. 서로 다르면 낮은 번호 쪽은 이미 0%다. Z는 양쪽이 꺼진 후의 이력이다. 200 ms 정숙 후 R을 보내며 REST와 DONE 절차를 유지한다.

**교체 범위**　[`stm32_uart_mvp/Core/Src/air48.inc` 반영 후 453~547행](https://github.com/pr0ved99/TIL/blob/51ad0d4d2e1efff027c7a3bf5b92464aa2173c81/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L453-L547)　기존 393~471행을 교체하고 범위 밖은 유지한다.

```c
        else if (now - m->ms >= SENSOR41_WAIT) why = "expired";
        else if (!link44_hex(line + 26, &id.session) ||
                 !link44_hex(line + 35, &id.base)) goto reject;
        else if (id.base <= s_last_seq) why = "sequence";
        else {
            memcpy(id.tag, line + 53, 14);
#if TMR_PIVOT_ENABLED
            if (!link44_tag(id.tag)) goto reject;
            air48.plan = (motor_bench_t){.run=G179_SECONDS};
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
    const bool confirm = air48.offered && !air48.confirmed;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE ||
        !air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false)) {
        if (initial) air67_decline(line, len, rx, now, "offer");
        goto reject;
    }
    const char *action = NULL;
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
        air48.last_sample = s_encoder_sample.sample_ms;
        air48.back_ms = 0U;
        air48.back_prev = 0;
        air48.back_cps = 0;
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
    } else if (air48.phase == A48_COAST) {
        if (confirm) air48.confirmed = true;
        if (!air48.offered && now - air48.still >= 200U) {
            air48.offered = true;
#if TMR_GROUND180_ENABLED
            g180_action(g180.offer, 'R', g180.hit[0], g180.hit[1]);
            action = g180.offer;
#else
            action = "REST";
#endif
#if TMR_GROUND180_ENABLED
        } else if (!air48.offered) {
            action = g180_levels('Z');
#endif
        } else if (air48.confirmed && now - air48.still >= 400U) {
            air48.phase = A48_DONE;
            action = "DONE";
        }
    }
    s_last_seq = dry44.id.base + index;
    if (index) {
```

## 7. air48.inc · g180_start_ready · air48_start

**기존 코드**　[air48.inc 290~356행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L290-L356)　기동 후 새 PI 쌍을 적용하고 첫 PI 시점과 두 값을 저장했다.

```c
/* Only after the RX queue has been serviced. A partial frame vetoes
 * the first write. ZERO has already settled both direction pins at PWM 0. */
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
#if TMR_GROUND179_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = air48_guard(&now, false);
        if (why) { air48_trip(why); return; }
        if (now - air48.on >= G179_SECONDS * 1000U) { link44_poll(now); return; }
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
        if (at - g179.pending_ms > 5U || at - air48.on >= G179_SECONDS * 1000U ||
            (!g179.updates && at - air48.on >= GROUND_BOOST_MS) ||
            l <= 0 || r <= 0 || l > G179_CAP || r > G179_CAP) {
            air48_trip("pi_deadline");
            return;
        }
        if (motor_output_set_signed(l, -r) != HAL_OK || ring_buffer_available(&s_rx_rb)) {
            air48_trip("write");
            return;
        }
        g179.axis[0].applied = l;
        g179.axis[1].applied = r;
        if (g179.updates == 0U) {
            g179.first_ms = at - air48.on;
            g179.first[0] = (unsigned)l;
            g179.first[1] = (unsigned)r;
        }
        ++g179.updates;
        g179.pending = false;
        link44_poll(HAL_GetTick());
        return;
    }
#endif
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
    const char *why = air48_guard(&now, false);
    if (why) { air48_trip(why); return; }
    if (now - dry44.stamp >= 220U || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#if TMR_GROUND179_ENABLED
    g179.window = air48.left_ms;
    g179.axis[0].applied = g179.axis[1].applied = G179_START;
    const int l = G179_START, r = -G179_START;
#else
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    const int l = left ? pm : 0, r = left ? 0 : pm;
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
}
```

**변경 판단**　첫 시험에서 정상 KEEP을 다섯 번 수락한 뒤 400 ms 경계에서 first_keep로 중단했다. 수신 중이거나 회신을 아직 보내지 못했다면 PWM 0에서만 처리를 마칠 시간을 준다. 증량을 예약한 뒤에도 취소·불완전한 수신·시간 초과를 감시한다.

### 교체 코드 · 반영본

**역할**　수신 큐를 처리한 주 루프에서 처음 또는 다음 좌우 출력을 함께 쓴다.

**연결**　정지와 통신을 air48_guard로 다시 점검하고 motor_output_set_signed에 부호를 붙여 전달한다.

**변경**　첫 PWM 전에는 400~419 ms 범위에서 UART 준비를 확인한다. 이후 새 KEEP과 5 ms 기한을 확인하고 두 방향 핀을 RESET으로 유지한 채 비교값만 갱신한다. 오른쪽을 0으로 설정할 때 방향 변경 대기로 왼쪽까지 끊는 일을 피한다.

**교체 범위**　[`stm32_uart_mvp/Core/Src/air48.inc` 반영 후 292~416행](https://github.com/pr0ved99/TIL/blob/51ad0d4d2e1efff027c7a3bf5b92464aa2173c81/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L292-L416)　기존 290~356행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_GROUND180_ENABLED
/* KEEP may straddle the end of the 400 ms zero-output interval. Return
 * to the UART loop at PWM 0. Fit inside the ESP's 420 + 500 ms envelope.
 * Never renew the deadline or accept a partial line as a fresh KEEP. */
static bool g180_start_ready(uint32_t now)
{
    if (dry44.index <= 4U || now - dry44.stamp >= 220U) {
        air48_trip(dry44.index <= 4U ? "start_missing" : "start_stale");
        return false;
    }
    if (s_line_len || ring_buffer_available(&s_rx_rb))
        g180.start_rx_index = dry44.index;
    /* After observing incoming bytes, require a validated next request.
     * Cancellation or a malformed request terminates the active session. */
    const bool receiving = dry44.index <= g180.start_rx_index;
    if (now - air48.since >= 420U) {
        air48_trip(receiving ? "start_rx" :
                   dry44.pending ? "start_reply" : "start_late");
        return false;
    }
    return !receiving && !dry44.pending;
}
#endif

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
        if (now - air48.on >= G179_SECONDS * 1000U) { link44_poll(now); return; }
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_GROUND180_ENABLED
        /* Never increase on the same KEEP that authorized the last write. */
        if (dry44.index == g180.keep && at - g179.pending_ms <= 5U) return;
        if (!g180_can_write(at, l, r)) {
            air48_trip("ramp_deadline");
            return;
        }
#else
        if (at - g179.pending_ms > 5U || at - air48.on >= G179_SECONDS * 1000U ||
            (!g179.updates && at - air48.on >= GROUND_BOOST_MS) ||
            l <= 0 || r <= 0 || l > G179_CAP || r > G179_CAP) {
            air48_trip("pi_deadline");
            return;
        }
#endif
#if TMR_GROUND180_ENABLED
        /* Preserve the two DIR levels established for the pivot. Signed
         * right zero would select forward and interrupt both channels. */
        HAL_StatusTypeDef status = motor_output_set_raw((uint16_t)l, GPIO_PIN_RESET,
                                                        (uint16_t)r, GPIO_PIN_RESET);
#else
        HAL_StatusTypeDef status = motor_output_set_signed(l, -r);
#endif
        if (status != HAL_OK || ring_buffer_available(&s_rx_rb)) {
            air48_trip("write");
            return;
        }
        g179.axis[0].applied = l;
        g179.axis[1].applied = r;
#if TMR_GROUND180_ENABLED
        g180_begin(at);
#else
        if (g179.updates == 0U) {
            g179.first_ms = at - air48.on;
            g179.first[0] = (unsigned)l;
            g179.first[1] = (unsigned)r;
        }
#endif
        ++g179.updates;
        g179.pending = false;
        link44_poll(HAL_GetTick());
        return;
    }
#endif
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
#if TMR_GROUND180_ENABLED
    if (!g180_start_ready(now)) return;
#else
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
#endif
    const char *why = air48_guard(&now, false);
    if (why) { air48_trip(why); return; }
#if TMR_GROUND180_ENABLED
    now = HAL_GetTick();
    if (!g180_start_ready(now)) return;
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
}
```

## 8. air48.inc · air48_guard

**기존 코드**　[air48.inc 175~185행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L175-L185)　지면에만 양축 출력 대조와 부호 검사가 적용됐다.

```c
#if TMR_GROUND179_ENABLED
    const bool run = active && air48.phase == A48_RUN;
    const int l = run ? g179.axis[0].applied : 0;
    const int r = run ? -g179.axis[1].applied : 0;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm((unsigned)l, (unsigned)-r)) return "output";
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    return g179_observe(e, now, pending);
#else
    const bool left = air48.plan.side == 1U;
```

**변경 판단**　오른쪽 후진은 단측 전진용 검사에서 거부된다.

### 교체 코드 · 반영본

**역할**　센서 시각, 제어 상태와 실제 PWM을 요청한 출력과 비교한다.

**연결**　수신·송신 경로와 쓰기 직전 모두 이 함수를 거쳐 g179_observe를 호출한다.

**변경**　두 지면 모드 모두 왼쪽 양수·오른쪽 음수와 두 비교 레지스터를 검산한다.

**교체 범위**　[`stm32_uart_mvp/Core/Src/air48.inc` 반영 후 177~187행](https://github.com/pr0ved99/TIL/blob/51ad0d4d2e1efff027c7a3bf5b92464aa2173c81/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L177-L187)　기존 175~185행을 교체하고 범위 밖은 유지한다.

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
#else
    const bool left = air48.plan.side == 1U;
```

## 9. air48.inc · air48_log

**기존 코드**　[air48.inc 63~76행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L63-L76)　GND179 기록은 첫 PI 시각과 보정값 중심이었다.

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
#if TMR_GROUND179_ENABLED
    return snprintf(dst, size,
        "GND179,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "updates=%u,first=%lu,l=%u,r=%u,dl=%lu,dr=%lu\r\n",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        g179.updates, (unsigned long)g179.first_ms, g179.first[0], g179.first[1],
        (unsigned long)g179.axis[0].progress, (unsigned long)g179.axis[1].progress);
#else
    char prev[21], count[21], back_prev[21];
```

**변경 판단**　이번 결과는 각 축의 첫 통과 단계와 그 근거가 필요하다.

### 교체 코드 · 반영본

**역할**　시험 종료 직후 대기 중인 종료 사건을 한 번 직렬화한다.

**연결**　main.c의 USB 송신부가 부르고 PC 모니터가 한 줄을 읽는다.

**변경**　GD2에서는 g180_log를 선택한다. 이전 모드의 레코드는 유지한다.

**교체 범위**　[`stm32_uart_mvp/Core/Src/air48.inc` 반영 후 63~78행](https://github.com/pr0ved99/TIL/blob/51ad0d4d2e1efff027c7a3bf5b92464aa2173c81/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L63-L78)　기존 63~76행을 교체하고 범위 밖은 유지한다.

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
#if TMR_GROUND180_ENABLED
    return g180_log(dst, size);
#elif TMR_GROUND179_ENABLED
    return snprintf(dst, size,
        "GND179,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "updates=%u,first=%lu,l=%u,r=%u,dl=%lu,dr=%lu\r\n",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        g179.updates, (unsigned long)g179.first_ms, g179.first[0], g179.first[1],
        (unsigned long)g179.axis[0].progress, (unsigned long)g179.axis[1].progress);
#else
    char prev[21], count[21], back_prev[21];
```

## 10. air48.inc · air48 상태와 조건부 포함

**기존 코드**　[air48.inc 23~26행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L23-L26)　지면 관측기는 GND179일 때만 포함됐다.

```c
} air48;
#if TMR_GROUND179_ENABLED
#include "ground179.inc"
#endif
```

**변경 판단**　두 모드가 같은 방향과 진행량 제한을 사용한다.

### 교체 코드 · 반영본

**역할**　주 루프 세션과 지면 관측기를 한 번역 단위에 둔다.

**연결**　uart_mvp_protocol.c가 air48.inc를 포함한다.

**변경**　두 지면 모드에 공통 코드를 연결한다. 공중 및 SENSOR에는 추가하지 않는다.

**교체 범위**　[`stm32_uart_mvp/Core/Src/air48.inc` 반영 후 23~26행](https://github.com/pr0ved99/TIL/blob/51ad0d4d2e1efff027c7a3bf5b92464aa2173c81/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L23-L26)　기존 23~26행을 교체하고 범위 밖은 유지한다.

```c
} air48;
#if TMR_PIVOT_ENABLED
#include "ground179.inc"
#endif
```

## 11. bench_ws_parser.inc · parse_bench_ws_message

**기존 코드**　[bench_ws_parser.inc 89~97행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L89-L97)　지면 선택은 G179_TAG와 양축 지정만 받았다.

```c
        (!take_u32_field(&cursor, ",k=", &msg.ticket) || !msg.ticket)) return false;
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
#if TMR_GROUND179_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor, ",p=") || !link44_tag(cursor)) return false;
        msg.plan.target = DP_BOTH;
        memcpy(msg.plan.air.tag, G179_TAG, sizeof G179_TAG);
        cursor += sizeof G179_TAG - 1U;
#else
        if (air || msg.op == PV_LINK) {
```

**변경 판단**　웹 입력으로 계단 높이나 출력 시간을 바꿀 수 있으면 측정 범위를 보장할 수 없다.

### 교체 코드 · 반영본

**역할**　브라우저 문자열을 소유권 검사에 전달할 후보 메시지로 바꾼다.

**연결**　pv_receive에서 호출하고 유효한 메시지만 승인 처리로 보낸다.

**변경**　GD2에서도 PV_LINK와 고정 태그를 검사한 뒤 DP_BOTH만 저장한다.

**교체 범위**　[`esp32_wifi_link/main/bench/bench_ws_parser.inc` 반영 후 89~97행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L89-L97)　기존 89~97행을 교체하고 범위 밖은 유지한다.

```c
        (!take_u32_field(&cursor, ",k=", &msg.ticket) || !msg.ticket)) return false;
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
#if TMR_PIVOT_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor, ",p=") || !link44_tag(cursor)) return false;
        msg.plan.target = DP_BOTH;
        memcpy(msg.plan.air.tag, TMR_PIVOT_TAG, sizeof TMR_PIVOT_TAG);
        cursor += sizeof TMR_PIVOT_TAG - 1U;
#else
        if (air || msg.op == PV_LINK) {
```

## 12. bench_ws_parser.inc · parse_ground_selection 포함 조건

**기존 코드**　[bench_ws_parser.inc 27~29행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L27-L29)　기존 일반 지면 파서는 GND179에서만 빠졌다.

```c
#if !TMR_GROUND179_ENABLED
static bool parse_ground_selection(const char **cursor, dp_plan_t *plan)
{
```

**변경 판단**　임의 속력·시간 필드는 이번 측정 모드에서 사용하지 않는다.

### 교체 코드 · 반영본

**역할**　일반 시험의 속력과 시간을 해석하는 함수의 포함 여부를 결정한다.

**연결**　parse_bench_ws_message의 일반 선택 분기와 맞춘다.

**변경**　두 지면 전용 모드 모두 일반 파서를 제외한다.

**교체 범위**　[`esp32_wifi_link/main/bench/bench_ws_parser.inc` 반영 후 27~29행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L27-L29)　기존 27~29행을 교체하고 범위 밖은 유지한다.

```c
#if !TMR_PIVOT_ENABLED
static bool parse_ground_selection(const char **cursor, dp_plan_t *plan)
{
```

## 13. bench_web.inc · pv_snapshot · 결과 전송

**기존 코드**　[bench_web.inc 300~329행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L300-L329)　기존 완료 화면에는 시작 진단과 정지 증거가 있었다.

```c
    const bool report47 = dry && s->id == preview_owner.session &&
                          (preview_owner.finished || pv_public.proof.stage);
    const stop_evidence47_t proof = pv_public.proof;
#if TMR_DRIVE_LINK_ENABLED
    const sel67_t d = sel67;
#endif
    xSemaphoreGive(s_stm_lock);
#if TMR_DRIVE_LINK_ENABLED
    if (report47 && d.base && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"start67\":{\"base\":%" PRIu32 ",\"offer\":%" PRIu32
            ",\"admit\":%d,\"tx\":%d,\"sent\":%s,\"rx\":%d,\"check\":%d,"
            "\"why\":\"%s\",\"next\":%" PRIu32 ",\"pair\":\"%s\"}}",
            d.base, d.offer, d.admit, d.tx, d.sent ? "true" : "false",
            d.rx, d.check, d.why, d.next, d.pair ? d.pair : "");
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
#endif
    if (include) len = append_trial_trace(&snapshot, dst, size, len);
    if (report47 && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"proof47\":{\"stage\":%u,\"stm\":%" PRIu32 ",\"stop\":%" PRIu32
            ",\"ack\":%" PRIu32 ",\"first\":%" PRIu32 ",\"second\":%" PRIu32 "}}",
            proof.stage, proof.stm, proof.stop, proof.ack, proof.first, proof.second);
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
```

**변경 판단**　최종 PWM은 항상 0이라 그 값으로 시작 단계를 복원할 수 없다.

### 교체 코드 · 반영본

**역할**　잠금 안에서 복사한 상태를 소유자에게 보낼 JSON에 담는다.

**연결**　link44_reply_locked가 저장한 두 단계 번호를 ws.onmessage가 사용한다.

**변경**　GD2의 소유자 결과에 hit 배열을 더한다. 길이가 버퍼를 넘으면 전송할 레코드를 만들지 않는다.

**교체 범위**　[`esp32_wifi_link/main/bench/bench_web.inc` 반영 후 309~346행](../../esp32_wifi_link/main/bench/bench_web.inc#L309-L346)　기존 300~329행을 교체하고 범위 밖은 유지한다.

```c
    const bool report47 = dry && s->id == preview_owner.session &&
                          (preview_owner.finished || pv_public.proof.stage);
    const stop_evidence47_t proof = pv_public.proof;
#if TMR_DRIVE_LINK_ENABLED
    const sel67_t d = sel67;
#endif
    xSemaphoreGive(s_stm_lock);
#if TMR_DRIVE_LINK_ENABLED
    if (report47 && d.base && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"start67\":{\"base\":%" PRIu32 ",\"offer\":%" PRIu32
            ",\"admit\":%d,\"tx\":%d,\"sent\":%s,\"rx\":%d,\"check\":%d,"
            "\"why\":\"%s\",\"next\":%" PRIu32 ",\"pair\":\"%s\"}}",
            d.base, d.offer, d.admit, d.tx, d.sent ? "true" : "false",
            d.rx, d.check, d.why, d.next, d.pair ? d.pair : "");
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
#endif
#if TMR_GROUND180_ENABLED
    if (report47 && d.base && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room, ",\"hit\":[%u,%u]}", d.hit[0], d.hit[1]);
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
#endif
    if (include) len = append_trial_trace(&snapshot, dst, size, len);
    if (report47 && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"proof47\":{\"stage\":%u,\"stm\":%" PRIu32 ",\"stop\":%" PRIu32
            ",\"ack\":%" PRIu32 ",\"first\":%" PRIu32 ",\"second\":%" PRIu32 "}}",
            proof.stage, proof.stm, proof.stop, proof.ack, proof.first, proof.second);
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
```

## 14. bench_web.inc · pv_snapshot · 상태 분리

**기존 코드**　[bench_web.inc 187~206행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L187-L206)　기존 LINK_OK는 계획 완료와 정지 확인을 의미했다.

```c
        ticket = 0;
        if (preview_owner.finished) {
            phase = pv_public.phase == DP_UNCONFIRMED ? "LINK_UNCONFIRMED" :
                (!pv_public.reason && (TMR_DRIVE_LINK_ENABLED ? dp.calculated : preview_owner.echoes == LINK44_COUNT) ?
                 "LINK_OK" : "LINK_ABORTED");
        } else phase = preview_owner.live && pv_public.phase < DP_STOP ? "LINK" : "LINK_STOP";
    }
    const char *reason=pv_public.reason ? pv_public.reason :
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_GROUND179_ENABLED
        ",\"gd1\":true"
#endif
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32 ",\"rc\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,(unsigned)preview_owner.plan.target,phase,
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
```

**변경 판단**　상한까지 돌지 않은 축이 있는 경우에도 출력 종료와 정지 확인은 성공할 수 있다.

### 교체 코드 · 반영본

**역할**　화면에 보낼 시험 상태와 시험 종류를 결정한다.

**연결**　통신 종료와 정지 증거를 확인한 뒤 브라우저가 상태에 맞는 문구를 표시한다.

**변경**　Z50 화면은 gd2z 표시를 요구한다. 기동을 확인하지 못한 축이 있으면 LINK_LIMIT으로 구분한다.

**교체 범위**　[`esp32_wifi_link/main/bench/bench_web.inc` 반영 후 190~215행](../../esp32_wifi_link/main/bench/bench_web.inc#L190-L215)　기존 187~206행을 교체하고 범위 밖은 유지한다.

```c
        ticket = 0;
        if (preview_owner.finished) {
            phase = pv_public.phase == DP_UNCONFIRMED ? "LINK_UNCONFIRMED" :
                (!pv_public.reason && (TMR_DRIVE_LINK_ENABLED ? dp.calculated : preview_owner.echoes == LINK44_COUNT) ?
                 "LINK_OK" : "LINK_ABORTED");
#if TMR_GROUND180_ENABLED
            if (!strcmp(phase, "LINK_OK") && !(sel67.hit[0] && sel67.hit[1]))
                phase = "LINK_LIMIT";
#endif
        } else phase = preview_owner.live && pv_public.phase < DP_STOP ? "LINK" : "LINK_STOP";
    }
    const char *reason=pv_public.reason ? pv_public.reason :
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_GROUND180_ENABLED
        ",\"gd2z\":true"
#elif TMR_GROUND179_ENABLED
        ",\"gd1\":true"
#endif
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32 ",\"rc\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,(unsigned)preview_owner.plan.target,phase,
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
```

## 15. bench_web.inc · sel67_t

**기존 코드**　[bench_web.inc 9~18행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L9-L18)　선택 수락과 거절 진단만 저장했다.

```c
#if TMR_DRIVE_LINK_ENABLED
typedef struct {
    uint32_t base, offer, next;
    int admit, tx, rx, check;
    bool sent;
    char why[19];
    const char *pair;
} sel67_t;
static sel67_t sel67;
#endif
```

**변경 판단**　결과는 시험마다 초기화되고 시작 진단과 같은 세션을 가리켜야 한다.

### 교체 코드 · 반영본

**역할**　선택부터 종료까지 한 세션의 단서를 보관한다.

**연결**　link44_begin_locked가 초기화하고 pv_snapshot이 복사한다.

**변경**　GD2 전용 hit 두 칸을 추가한다. 0은 관측하지 못한 축이다.

**교체 범위**　[`esp32_wifi_link/main/bench/bench_web.inc` 반영 후 9~21행](../../esp32_wifi_link/main/bench/bench_web.inc#L9-L21)　기존 9~18행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_DRIVE_LINK_ENABLED
typedef struct {
    uint32_t base, offer, next;
    int admit, tx, rx, check;
    bool sent;
#if TMR_GROUND180_ENABLED
    unsigned hit[2]; /* one-based GD2 levels, zero for no qualifying pair */
#endif
    char why[19];
    const char *pair;
} sel67_t;
static sel67_t sel67;
#endif
```

## 16. link44.inc · link44_step_locked

**기존 코드**　[link44.inc 350~359행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L350-L359)　다음 유지 요청 간격이 120 ms였다.

```c
        preview_permitted_locked(now);
        link44_begin_locked(now);
    }
    link44_check_locked(now);
    if (dp.phase < DP_STOP && !dp.waiting &&
        (!TMR_DRIVE_LINK_ENABLED || dp.phase != DP_KEEP1 || dp.witnessed) &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= 120U ||
         (TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed))) {
        char line[LINK44_SIZE];
        const char *action = TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed ? "REST" : NULL;
```

**변경 판단**　120 ms는 새 단계 길이 50 ms를 초과한다. 새 KEEP이 도착해야 다음 단계로 넘어갈 수 있다.

### 교체 코드 · 반영본

**역할**　검사 후 다음 UART 명령을 한 번 보낸다.

**연결**　UART 작업이 호출하며 STM32가 유효한 번호를 확인해야 다음 단계로 올라간다.

**변경**　GD2 기동 구간은 25 ms, 나머지는 90 ms로 설정한다. 대기 중 중복 요청은 보내지 않는다.

**교체 범위**　[`esp32_wifi_link/main/bench/link44.inc` 반영 후 516~533행](../../esp32_wifi_link/main/bench/link44.inc#L516-L533)　기존 350~359행을 교체하고 범위 밖은 유지한다.

```c
        preview_permitted_locked(now);
        link44_begin_locked(now);
    }
    link44_check_locked(now);
    /* Shorten only the launch exchange. Preserve the independent browser lease. */
#if TMR_GROUND180_ENABLED
    const uint64_t since = now - dp.start_at;
    const unsigned keep_ms = dp.phase == DP_KEEP1 && !link44.ramp_ended &&
        since >= 300U && since < 950U ? 25U : 90U;
#else
    const unsigned keep_ms = 120U;
#endif
    if (dp.phase < DP_STOP && !dp.waiting &&
        (!TMR_DRIVE_LINK_ENABLED || dp.phase != DP_KEEP1 || dp.witnessed) &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= keep_ms ||
         (TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed))) {
        char line[LINK44_SIZE];
        const char *action = TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed ? "REST" : NULL;
```

## 17. link44.inc · link44_tel_locked

**기존 코드**　[link44.inc 305~321행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L305-L321)　기존에는 PI 상한 이하의 출력을 보면 보정 진입을 기록했다.

```c
#if TMR_DRIVE_LINK_ENABLED
#if TMR_GROUND179_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
        if (t->left_pwm <= G179_CAP) link44.regulating = true;
    } else if (dp.air_motion) {
        link44.coasting = true;
    }
    if (dp.air_motion) {
        const uint32_t l = (uint32_t)((uint64_t)t->left_count - (uint64_t)link44.left);
        const uint32_t r = (uint32_t)((uint64_t)link44.right - (uint64_t)t->right_count);
        if (l > link44.seen_l) link44.seen_l = l;
        if (r > link44.seen_r) link44.seen_r = r;
    }
#else
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
```

**변경 판단**　시작 듀티를 찾는 동안 각 축의 마지막 관측 단계가 달라질 수 있다.

### 교체 코드 · 반영본

**역할**　유효한 텔레메트리를 받아 출력 이력과 정지 여부를 갱신한다.

**연결**　air48_telemetry_locked를 통과한 TEL에서 다음 대조의 기준을 만든다.

**변경**　PWM이 있는 쪽만 1~9단계로 환산한다. 0%로 내려간 쪽은 tel_cut에 기록해 재출력을 검출한다. 양쪽 0은 정지 관찰로 분리한다.

**교체 범위**　[`esp32_wifi_link/main/bench/link44.inc` 반영 후 456~487행](../../esp32_wifi_link/main/bench/link44.inc#L456-L487)　기존 305~321행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_DRIVE_LINK_ENABLED
#if TMR_PIVOT_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
#if TMR_GROUND180_ENABLED
        if (t->left_pwm)
            link44.tel_level[0] = (unsigned)(t->left_pwm - G179_START) / G180_STEP + 1U;
        else link44.tel_cut = 1U;
        if (t->right_pwm)
            link44.tel_level[1] = (unsigned)(-t->right_pwm - G179_START) / G180_STEP + 1U;
        else link44.tel_cut = 2U;
        link44.last_pwm_tick = t->t_ms;
#else
        if (t->left_pwm <= G179_CAP) link44.regulating = true;
#endif
#if TMR_GROUND180_ENABLED
    } else if (link44.level[0] && t->t_ms - dp.start_tick >= 400U + G180_LEVEL_MS) {
        dp.air_motion = true;
        link44.coasting = true;
#endif
    } else if (dp.air_motion) {
        link44.coasting = true;
    }
    if (dp.air_motion) {
        const uint32_t l = (uint32_t)((uint64_t)t->left_count - (uint64_t)link44.left);
        const uint32_t r = (uint32_t)((uint64_t)link44.right - (uint64_t)t->right_count);
        if (l > link44.seen_l) link44.seen_l = l;
        if (r > link44.seen_r) link44.seen_r = r;
    }
#else
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
```

## 18. link44.inc · link44_reply_locked

**기존 코드**　[link44.inc 204~248행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L204-L248)　REST와 DONE을 비교하며 5초 운전 후 5,800 ms를 완료의 가장 이른 시점으로 보았다.

```c
    }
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
#if TMR_DRIVE_LINK_ENABLED
         !rest && !done &&
#endif
         !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true))) {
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
```

**변경 판단**　이번에는 1단계만에 끝나도 정지 확인이 가능해야 한다. 너무 이른 완료는 거절해야 한다.

### 교체 코드 · 반영본

**역할**　기동 번호, 세션, 순번, 시각과 회신 전체를 검사하고 다음 교환으로 이동한다.

**연결**　UART 회신에서 측정값을 검산하고 DP_STOP으로 넘어가면 별도 DISARM을 보낸다.

**변경**　첫 좌우 단계 분리 회신의 시각 split_tick을 저장한다. P·Z의 마지막 인가 단계와 R의 통과 단계를 대조하고 정숙 400 ms 및 정지 표본을 확인한 후 DONE을 받는다.

**교체 범위**　[`esp32_wifi_link/main/bench/link44.inc` 반영 후 318~399행](../../esp32_wifi_link/main/bench/link44.inc#L318-L399)　기존 204~248행을 교체하고 범위 밖은 유지한다.

```c
    }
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
    if (!dp.waiting || len < 8 || !link44_hex(line + len - 8, &tick) ||
        tick == dp.last_ack_tick || tick - dp.last_ack_tick >= LINK44_LEASE ||
        (tick - dp.last_tel_tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS &&
         dp.last_tel_tick - tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS) ||
        (
#if TMR_DRIVE_LINK_ENABLED
#if TMR_GROUND180_ENABLED
         !report && !done &&
#else
         !rest && !done &&
#endif
#endif
         !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true))) {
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
    if (dp.quiet) dp.echoed = true;
#if TMR_GROUND180_ENABLED
    if (report && !rest) {
        if (link44.level[0] == link44.level[1] && result[1] != result[2])
            link44.split_tick = tick;
        link44.level[0] = (unsigned)(result[1] - '0');
        link44.level[1] = (unsigned)(result[2] - '0');
        if (result[0] == 'Z' && !link44.ramp_ended) {
            link44.ramp_ended = true;
            link44.zero_tick = tick;
        }
        if (!link44.ramp_ended) link44.last_pwm_tick = tick;
    }
#endif
    if (rest) {
#if TMR_GROUND180_ENABLED
        sel67.hit[0] = (unsigned)(result[1] - '0');
        sel67.hit[1] = (unsigned)(result[2] - '0');
#endif
        dp.quiet = true;
    }
    if (done) {
#if TMR_GROUND180_ENABLED
        const unsigned last = link44.level[0] > link44.level[1] ? link44.level[0] : link44.level[1];
        const uint32_t earliest = 800U + 2U * G180_HALF_MS * last;
#else
        const uint32_t earliest = 5800U;
#endif
        if (tick - dp.start_tick < earliest || !telemetry_is_stopped(&s_stm_telemetry)) {
            cancel_bench_trial("early_done");
            return;
        }
        dp.calculated = true;
        dp.phase = DP_STOP;
    }
    if (preview_owner.echoes == 4U) dp.start_tick = tick;
```

## 19. link44.inc · link44_begin_locked

**기존 코드**　[link44.inc 126~134행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L126-L134)　지면 세션 시작 때 PI 전환 여부를 초기화했다.

```c
#if TMR_DRIVE_LINK_ENABLED
    link44.coasting = false;
#if TMR_GROUND179_ENABLED
    link44.regulating = false;
    link44.seen_l = link44.seen_r = 0;
#else
    link44.peak = 0;
#endif
#endif
```

**변경 판단**　이전 측정의 단계 번호가 새 세션에 남아서는 안 된다.

### 교체 코드 · 반영본

**역할**　선택 요청에 기동 번호와 세션을 묶고 직전 정지 표본을 기준으로 잡는다.

**연결**　첫 선택 직전에 실행해 다음 TEL 및 회신 대조의 기준을 만든다.

**변경**　새 선택 때만 단계와 tel_cut, split_tick, 마지막 PWM 및 종료 시각을 초기화한다.

**교체 범위**　[`esp32_wifi_link/main/bench/link44.inc` 반영 후 232~248행](../../esp32_wifi_link/main/bench/link44.inc#L232-L248)　기존 126~134행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_DRIVE_LINK_ENABLED
    link44.coasting = false;
#if TMR_PIVOT_ENABLED
#if TMR_GROUND180_ENABLED
    link44.level[0] = link44.level[1] = 0;
    link44.tel_level[0] = link44.tel_level[1] = 0;
    link44.tel_cut = 0;
    link44.ramp_ended = false;
    link44.last_pwm_tick = link44.split_tick = link44.zero_tick = 0;
#else
    link44.regulating = false;
#endif
    link44.seen_l = link44.seen_r = 0;
#else
    link44.peak = 0;
#endif
#endif
```

## 20. link44.inc · g180_pwm_allowed · g180_pair_allowed · g180_reply_locked · air48_telemetry_locked

**기존 코드**　[link44.inc 20~58행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L20-L58)　기존에는 12%에서 PI로 내려간 뒤 5초에 출력을 끄는 흐름을 기대했다.

```c
#if TMR_DRIVE_LINK_ENABLED
/* Observe only a powered-to-zero transition in the selected run.
 * The STM32 checks each individual count. The ESP32 sees 100 ms TEL. */
static bool air48_telemetry_locked(const stm_telemetry_t *t)
{
#if TMR_GROUND179_ENABLED
    const bool pwm = t->left_pwm || t->right_pwm;
    const bool still = !pwm && !t->left_cps && !t->right_cps &&
        t->left_count == link44.left && t->right_count == link44.right;
    if (!strcmp(t->state, "DISARMED"))
        return !dp.witnessed && (dp.phase <= DP_ARM ||
            dp.arm_tick - t->t_ms < WIFI_CONTROL_TEL_MS) && still;
    if (!t->encoder_arm_valid) return !dp.witnessed && dp.phase <= DP_KEEP1 && still;
    if (t->encoder_arm_seq != dp.base + 1U || t->last_seq < dp.base + 1U ||
        t->last_seq > dp.base + preview_owner.echoes) return false;
    if (!pwm && !dp.air_motion) return still;
    if (t->left_count < link44.left || t->right_count > link44.right) return false;
    const uint64_t l = (uint64_t)t->left_count - (uint64_t)link44.left;
    const uint64_t r = (uint64_t)link44.right - (uint64_t)t->right_count;
    const uint32_t dt = t->t_ms - dp.start_tick;
    if (l >= G179_DISTANCE || r >= G179_DISTANCE || l >= r + G179_SKEW ||
        r >= l + G179_SKEW || t->left_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    if (pwm) {
        if (dp.phase != DP_KEEP1 || dp.quiet || link44.coasting || dt < 400U ||
            dt >= 5400U || t->left_cps < 0 || t->right_cps > 0 ||
            l < link44.seen_l || r < link44.seen_r) return false;
        if (t->left_pwm == G179_START && t->right_pwm == -G179_START)
            return !link44.regulating && dt < 920U;
        return dp.air_motion && dt >= 700U && t->left_pwm > 0 && t->left_pwm <= G179_CAP &&
            t->right_pwm < 0 && t->right_pwm >= -G179_CAP &&
            t->left_cps > 0 && t->right_cps < 0 && l && r;
    }
    if (!link44.regulating || dt < 5400U || dt >= 8000U ||
        l + 4U < link44.seen_l || r + 4U < link44.seen_r) return false;
    if (dp.quiet && (t->left_cps || t->right_cps)) return false;
    return (t->left_cps >= 0 && t->right_cps <= 0) ||
           (dt < 5900U && t->left_cps >= -40 && t->right_cps <= 40);
#else
```

**변경 판단**　각 축이 처음 통과한 단계에서 다음 단계로 넘어갈 때 한쪽만 0%가 될 수 있다. 잘못된 무출력과 정상 전환을 분리해야 한다.

### 교체 코드 · 반영본

**역할**　단계와 경과 시간, 한쪽 출력 종료, 회신 문자와 순서, 이동 방향·속력·진행량과 정지 전환을 검사한다.

**연결**　link44_valid_locked와 link44_reply_locked가 현재 TEL, 세션 및 회신을 대조한다.

**변경**　같은 듀티로 시작한다. 한쪽만 0이면 그 축의 누계가 10 이상이고 상대 축이 더 높은 단계여야 한다. 이후 먼저 끈 축에 재출력을 허용하지 않는다. 분리 회신보다 앞선 시각의 기존 TEL은 시간과 공통 단계로 구분한다.

**교체 범위**　[`esp32_wifi_link/main/bench/link44.inc` 반영 후 26~164행](../../esp32_wifi_link/main/bench/link44.inc#L26-L164)　기존 20~58행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_DRIVE_LINK_ENABLED
#if TMR_GROUND180_ENABLED
/* TEL can skip a 50 ms pulse. Every increase requires a fresh KEEP,
 * whose ECHO carries the previous pair. Check that sequence independently. */
static bool g180_pwm_allowed(unsigned pm, unsigned previous, unsigned echoed, uint32_t dt)
{
    if (pm < G179_START || pm > G180_CAP || (pm - G179_START) % G180_STEP) return false;
    unsigned level = (pm - G179_START) / G180_STEP + 1U;
    return level >= previous && level <= echoed + 1U &&
           dt >= 400U + (level - 1U) * G180_LEVEL_MS;
}

/* A TEL can precede the first ECHO of a new level. One zero is legal
 * only after its last powered level and two intervals of progress.
 * The following P/Z must confirm that exact cut, in the same direction. */
static bool g180_pair_allowed(const stm_telemetry_t *t, uint32_t dt, uint64_t l, uint64_t r)
{
    if (t->left_pwm < 0 || t->right_pwm > 0 || t->right_pwm < -G180_CAP) return false;
    const unsigned pm[2] = {(unsigned)t->left_pwm, (unsigned)-t->right_pwm};
    for (unsigned i = 0; i < 2; ++i) {
        if (pm[i] && !g180_pwm_allowed(pm[i], link44.tel_level[i], link44.level[i], dt))
            return false;
    }
    if (pm[0] && pm[1]) {
        if (pm[0] != pm[1] || link44.tel_cut) return false;
        if (link44.level[0] == link44.level[1]) return true;
        /* STM sends ECHO before a queued TEL. Only an earlier sample at
         * or below the last common duty can predate this transition. */
        const unsigned level = (pm[0] - G179_START) / G180_STEP + 1U;
        return dt <= link44.split_tick - dp.start_tick &&
            level <= link44.level[0] && level <= link44.level[1];
    }
    const unsigned cut = pm[0] ? 1U : 0U;
    const unsigned active = 1U - cut;
    if (!pm[active] || !link44.level[cut] ||
        (link44.tel_cut && link44.tel_cut != cut + 1U) ||
        link44.level[cut] > link44.level[active]) return false;
    const unsigned level = (pm[active] - G179_START) / G180_STEP + 1U;
    return level > link44.level[cut] && (cut ? r : l) >= 2U * G180_MIN;
}

static bool g180_reply_locked(const char *line, size_t len, uint32_t tick, char action[5])
{
    const size_t pos = sizeof("ECHO," TMR_EXCHANGE ",") - 1U + 5U * 9U + sizeof(TMR_PIVOT_TAG);
    if (len < pos + 4U) return false;
    const char kind = line[pos];
    if (kind != 'P' && kind != 'Z' && kind != 'R') return false;
    unsigned l = (unsigned)(line[pos + 1U] - '0'), r = (unsigned)(line[pos + 2U] - '0');
    if (l > G180_LEVELS || r > G180_LEVELS) return false;
    g180_action(action, kind, l, r);
    if (!air48_match(action, line, len, &link44.id, preview_owner.echoes, tick, true))
        return false;

    const uint32_t dt = tick - dp.start_tick;
    if (kind == 'R') {
        unsigned steps = !l || !r ? G180_LEVELS : (l > r ? l : r);
        return link44.ramp_ended && dp.air_motion && link44.coasting &&
            telemetry_is_stopped(&s_stm_telemetry) &&
            (l ? l : G180_LEVELS) == link44.level[0] &&
            (r ? r : G180_LEVELS) == link44.level[1] &&
            dt >= 600U + steps * G180_LEVEL_MS;
    }
    const unsigned prior = link44.level[0] > link44.level[1] ? link44.level[0] : link44.level[1];
    if ((link44.tel_cut == 1U && (l >= r || l != link44.level[0])) ||
        (link44.tel_cut == 2U && (r >= l || r != link44.level[1]))) return false;
    unsigned pair[2] = {l, r};
    for (unsigned i = 0; i < 2; ++i) {
        if (!pair[i] || pair[i] < link44.level[i] || pair[i] > link44.level[i] + 1U ||
            pair[i] < link44.tel_level[i] ||
            ((link44.ramp_ended || link44.level[i] < prior) && pair[i] != link44.level[i]))
            return false;
    }
    const unsigned last = l > r ? l : r;
    if (kind == 'P')
        return !link44.ramp_ended && !link44.coasting &&
            dt >= 400U + (last - 1U) * G180_LEVEL_MS && dt < 420U + G180_LIMIT_MS;
    return dt >= 400U + last * G180_LEVEL_MS;
}
#endif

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
#if TMR_GROUND180_ENABLED
    /* A short first pulse may start and end between two TEL reports. */
    if (!pwm && !dp.air_motion && (!link44.level[0] ||
        t->t_ms - dp.start_tick < 400U + G180_LEVEL_MS)) return still;
#else
    if (!pwm && !dp.air_motion) return still;
#endif
    if (t->left_count < link44.left || t->right_count > link44.right) return false;
    const uint64_t l = (uint64_t)t->left_count - (uint64_t)link44.left;
    const uint64_t r = (uint64_t)link44.right - (uint64_t)t->right_count;
    const uint32_t dt = t->t_ms - dp.start_tick;
    if (l >= G179_DISTANCE || r >= G179_DISTANCE || l >= r + G179_SKEW ||
        r >= l + G179_SKEW || t->left_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
#if TMR_GROUND180_ENABLED
    if (pwm) {
        return dp.phase == DP_KEEP1 && !dp.quiet && !link44.coasting &&
            (!link44.ramp_ended || dt <= link44.zero_tick - dp.start_tick) &&
            dt < 400U + 20U + G180_LIMIT_MS && t->left_cps >= 0 && t->right_cps <= 0 &&
            l >= link44.seen_l && r >= link44.seen_r &&
            g180_pair_allowed(t, dt, l, r);
    }
    if (dt < 400U + 2U * G180_HALF_MS || dt >= 3500U ||
        l + 4U < link44.seen_l || r + 4U < link44.seen_r ||
        (dp.quiet && (t->left_cps || t->right_cps))) return false;
    return (t->left_cps >= 0 && t->right_cps <= 0) ||
           (t->t_ms - link44.last_pwm_tick < 500U && t->left_cps >= -40 && t->right_cps <= 40);
#else
    if (pwm) {
        if (dp.phase != DP_KEEP1 || dp.quiet || link44.coasting || dt < 400U ||
            dt >= 5400U || t->left_cps < 0 || t->right_cps > 0 ||
            l < link44.seen_l || r < link44.seen_r) return false;
        if (t->left_pwm == G179_START && t->right_pwm == -G179_START)
            return !link44.regulating && dt < 920U;
        return dp.air_motion && dt >= 700U && t->left_pwm > 0 && t->left_pwm <= G179_CAP &&
            t->right_pwm < 0 && t->right_pwm >= -G179_CAP &&
            t->left_cps > 0 && t->right_cps < 0 && l && r;
    }
    if (!link44.regulating || dt < 5400U || dt >= 8000U ||
        l + 4U < link44.seen_l || r + 4U < link44.seen_r) return false;
    if (dp.quiet && (t->left_cps || t->right_cps)) return false;
    return (t->left_cps >= 0 && t->right_cps <= 0) ||
           (dt < 5900U && t->left_cps >= -40 && t->right_cps <= 40);
#endif
#else
```

## 21. link44.inc · link44 상태

**기존 코드**　[link44.inc 4~18행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L4-L18)　기존 지면 전용 필드는 PI 전환 여부였다.

```c
static struct {
    link44_id_t id;
    uint32_t selection;
    int64_t left, right;
#if TMR_DRIVE_LINK_ENABLED
    bool coasting;
#if TMR_GROUND179_ENABLED
    bool regulating;
    uint32_t seen_l, seen_r;
#else
    int64_t peak;
#endif
#endif
    uint64_t checked;
} link44;
```

**변경 판단**　초기 출발부터 무출력 전환까지 각 축의 실제 계단을 추적해야 한다.

### 교체 코드 · 반영본

**역할**　ESP32가 세션별로 관찰한 상태를 보관한다.

**연결**　UART 소유자만 갱신하고 다음 표본·결과 검사에서 읽는다.

**변경**　회신과 TEL의 단계 이력, 먼저 끈 축, 단계 분리 시각과 출력 종료 시각을 보관한다.

**교체 범위**　[`esp32_wifi_link/main/bench/link44.inc` 반영 후 4~24행](../../esp32_wifi_link/main/bench/link44.inc#L4-L24)　기존 4~18행을 교체하고 범위 밖은 유지한다.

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
    uint32_t last_pwm_tick, split_tick, zero_tick;
#else
    bool regulating;
#endif
    uint32_t seen_l, seen_r;
#else
    int64_t peak;
#endif
#endif
    uint64_t checked;
} link44;
```

## 22. k1_panel.inc · k1Panel.update

**기존 코드**　[k1_panel.inc 60~87행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L60-L87)　지면 화면은 GND179와 GD1으로만 표시했다.

```c
#if TMR_GROUND179_ENABLED
    "    if(p&&p.mode==='GND179'&&p.drive===true){\n"
#elif TMR_AIR48_ENABLED
    "    if(p&&p.mode==='AIR048'&&p.drive===true){\n"
#else
    "    if(p&&p.mode==='SENSOR'&&p.drive===false){\n"
#endif
    "      const labels={WAIT:'상대 공지 대기',CHECK:'회신 확인 중',MATCH:'양쪽 확인',\n"
    "        RESTART:'재기동 감지',ORDER:'순서 오류',STALE:'기한 만료',MISMATCH:'응답 불일치',\n"
    "        FORMAT:'형식 불일치',TX:'송신 오류',RX:'수신 오류',CANCEL:'취소',\n"
    "        STARTUP:'기동 확인 대기',EXHAUSTED:'번호 소진'};\n"
    "      let match=p.state==='MATCH'&&data.startup_state==='READY'&&data.stm_connected===true&&\n"
    "        data.stm_stale===false&&u32(p.ms)&&u32(p.stm)&&p.stm&&u32(data.boot_id)&&data.boot_id&&\n"
    "        u32(p.age_ms)&&p.age_ms<300&&u32(data.stm_age_ms)&&data.stm_age_ms<250;\n"
    "      if(match){\n"
    "        const id=[data.boot_id,p.stm,p.ms].join('/'), now=performance.now();\n"
    "        const until=now+Math.min(300-p.age_ms,250-data.stm_age_ms);\n"
    "        pairEnd=id===pairId?Math.min(pairEnd,until):until;pairId=id;\n"
    "        match=pairEnd>now;if(match)wait=pairEnd-now;\n"
    "      }\n"
    "      const name=p.state==='MATCH'&&!match?'STALE':p.state;\n"
#if TMR_GROUND179_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_AIR48_ENABLED
    "      link.textContent+=' · 공중 전용 · AS1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#else
    "      link.textContent+=' · 센서 전용 · 구동 차단 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#endif
```

**변경 판단**　캐시된 페이지나 옛 펌웨어가 다른 시험을 같은 것으로 표시할 수 있다.

### 교체 코드 · 반영본

**역할**　기동 상태와 전압 표본의 유효 시간, 보드 대조 상태를 표시한다.

**연결**　STM_UART 상태를 받아 상단의 전압과 연결 안내를 갱신한다.

**변경**　GND180의 구동 모드와 GD2 표기를 선택한다. 이전 모드 표시는 그대로 둔다.

**교체 범위**　[`esp32_wifi_link/main/ui/k1_panel.inc` 반영 후 62~93행](../../esp32_wifi_link/main/ui/k1_panel.inc#L62-L93)　기존 60~87행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_GROUND180_ENABLED
    "    if(p&&p.mode==='GND180'&&p.drive===true){\n"
#elif TMR_GROUND179_ENABLED
    "    if(p&&p.mode==='GND179'&&p.drive===true){\n"
#elif TMR_AIR48_ENABLED
    "    if(p&&p.mode==='AIR048'&&p.drive===true){\n"
#else
    "    if(p&&p.mode==='SENSOR'&&p.drive===false){\n"
#endif
    "      const labels={WAIT:'상대 공지 대기',CHECK:'회신 확인 중',MATCH:'양쪽 확인',\n"
    "        RESTART:'재기동 감지',ORDER:'순서 오류',STALE:'기한 만료',MISMATCH:'응답 불일치',\n"
    "        FORMAT:'형식 불일치',TX:'송신 오류',RX:'수신 오류',CANCEL:'취소',\n"
    "        STARTUP:'기동 확인 대기',EXHAUSTED:'번호 소진'};\n"
    "      let match=p.state==='MATCH'&&data.startup_state==='READY'&&data.stm_connected===true&&\n"
    "        data.stm_stale===false&&u32(p.ms)&&u32(p.stm)&&p.stm&&u32(data.boot_id)&&data.boot_id&&\n"
    "        u32(p.age_ms)&&p.age_ms<300&&u32(data.stm_age_ms)&&data.stm_age_ms<250;\n"
    "      if(match){\n"
    "        const id=[data.boot_id,p.stm,p.ms].join('/'), now=performance.now();\n"
    "        const until=now+Math.min(300-p.age_ms,250-data.stm_age_ms);\n"
    "        pairEnd=id===pairId?Math.min(pairEnd,until):until;pairId=id;\n"
    "        match=pairEnd>now;if(match)wait=pairEnd-now;\n"
    "      }\n"
    "      const name=p.state==='MATCH'&&!match?'STALE':p.state;\n"
#if TMR_GROUND180_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD2 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND179_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_AIR48_ENABLED
    "      link.textContent+=' · 공중 전용 · AS1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#else
    "      link.textContent+=' · 센서 전용 · 구동 차단 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#endif
```

## 23. k1_panel.inc · K1 패널 제목

**기존 코드**　[k1_panel.inc 14~20행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L14-L20)　기존 지면 제목은 지면 179였다.

```c
#if TMR_GROUND179_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 179</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_AIR48_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-48</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#else
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-41</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#endif
```

**변경 판단**　전압 화면 자체에서도 선택한 모드가 보여야 한다.

### 교체 코드 · 반영본

**역할**　공유 K1 패널의 정적 제목을 만든다.

**연결**　PAGE가 이 파일을 포함한다.

**변경**　지면 180 전용 제목을 추가한다.

**교체 범위**　[`esp32_wifi_link/main/ui/k1_panel.inc` 반영 후 14~22행](../../esp32_wifi_link/main/ui/k1_panel.inc#L14-L22)　기존 14~20행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_GROUND180_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 180</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_GROUND179_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 179</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_AIR48_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-48</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#else
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-41</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#endif
```

## 24. air48.inc · save.onclick

**기존 코드**　[air48.inc 243~252행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L243-L252)　기존 파일명에는 G179가 들어갔다.

```c
    "save.onclick=()=>{\n"
    "  if(!done||!record)return;\n"
    "  const a=document.createElement('a');\n"
    "  a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));\n"
#if TMR_GROUND179_ENABLED
    "  a.download='TMR_G179_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#else
    "  a.download='TMR_C48_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#endif
    "};\n"
```

**변경 판단**　PI 기록과 탐색 기록은 필드와 판단 기준이 다르다.

### 교체 코드 · 반영본

**역할**　끝난 시험의 JSON을 내려받는다.

**연결**　finish가 저장을 허용하면 버튼이 record를 직렬화한다.

**변경**　측정 전용 파일명을 TMR_G180_으로 구분한다.

**교체 범위**　[`esp32_wifi_link/main/ui/air48.inc` 반영 후 277~288행](../../esp32_wifi_link/main/ui/air48.inc#L277-L288)　기존 243~252행을 교체하고 범위 밖은 유지한다.

```c
    "save.onclick=()=>{\n"
    "  if(!done||!record)return;\n"
    "  const a=document.createElement('a');\n"
    "  a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));\n"
#if TMR_GROUND180_ENABLED
    "  a.download='TMR_G180_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND179_ENABLED
    "  a.download='TMR_G179_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#else
    "  a.download='TMR_C48_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#endif
    "};\n"
```

## 25. air48.inc · ws.onmessage

**기존 코드**　[air48.inc 184~242행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L184-L242)　기존에는 지면 PI 완료와 중단을 정지 증거로 나눴다.

```c
    "ws.onmessage=e=>{\n"
    "  let x;\n"
    "  try{x=JSON.parse(e.data)}catch{return lost()}\n"
    "  if(!x||typeof x!=='object')return lost();\n"
    "  if(x.source==='STM_UART'||x.source==='ESP_ONLY'){k1Panel.update(x);return}\n"
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
#if TMR_GROUND179_ENABLED
    "  if(x.kind==='pv_state'&&x.gd1!==true)return lost();\n"
#endif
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
#if TMR_GROUND179_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#else
    "      x.target!==(epoch.side==='L'?1:2)||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#endif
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
#if TMR_GROUND179_ENABLED
    "  result.textContent='우회전 시험 · D 유지';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 전진 시험 · W 유지';\n"
#endif
    "  get('detail').textContent='STM32 회신 '+x.echoes+'건';\n"
#if TMR_GROUND179_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD1_HOLD',',k='+x.k44+',sel=1');\n"
#else
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('AS1_HOLD',',k='+x.k44+',sel=1');\n"
#endif
    "};\n"
```

**변경 판단**　양쪽 기동 확인, 상한 소진과 정지 미확인을 화면과 저장 파일에서 구분해야 한다.

### 교체 코드 · 반영본

**역할**　상태와 ACK를 수신해 세션, 정지 근거와 결과를 검사하며 유효한 동안만 유지 요청을 보낸다.

**연결**　ESP32의 pv_state를 받아 결과 문구와 record를 갱신한다.

**변경**　gd2z를 확인하고 두 정지 표본이 있어야 결과를 표시한다. 개별 기동값을 %로 바꾸며 미확인 축은 null로 남긴다.

**교체 범위**　[`esp32_wifi_link/main/ui/air48.inc` 반영 후 200~276행](../../esp32_wifi_link/main/ui/air48.inc#L200-L276)　기존 184~242행을 교체하고 범위 밖은 유지한다.

```c
    "ws.onmessage=e=>{\n"
    "  let x;\n"
    "  try{x=JSON.parse(e.data)}catch{return lost()}\n"
    "  if(!x||typeof x!=='object')return lost();\n"
    "  if(x.source==='STM_UART'||x.source==='ESP_ONLY'){k1Panel.update(x);return}\n"
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
#if TMR_GROUND180_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd2z!==true||x.gd2===true||x.gd1===true))return lost();\n"
#elif TMR_GROUND179_ENABLED
    "  if(x.kind==='pv_state'&&x.gd1!==true)return lost();\n"
#endif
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
#if TMR_PIVOT_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#else
    "      x.target!==(epoch.side==='L'?1:2)||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#endif
    "  note('state',x);\n"
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인');\n"
    "  if(x.phase==='LINK_STOP'){\n"
    "    if(!ending)stopAt=now();\n"
    "    ending=true;result.textContent='출력 종료 · 정지 확인 중';return;\n"
    "  }\n"
#if TMR_GROUND180_ENABLED
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_LIMIT'||x.phase==='LINK_ABORTED'){\n"
#else
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
#endif
    "    const p=x.proof47,u=v=>Number.isInteger(v)&&v>=0&&v<=0xffffffff;\n"
    "    if(!p||p.stage!==3||!positive(p.stm)||!positive(p.stop)||![p.ack,p.first,p.second].every(u)||\n"
    "       ((p.first-p.ack)>>>0)>=400||((p.second-p.first)>>>0)!==100||\n"
    "       x.left!==0||x.right!==0||x.lc!==0||x.rc!==0)return finish('정지 미확인');\n"
    "    get('detail').textContent='DISARM #'+p.stop+' · 회신과 정지 표본 2건 확인';\n"
#if TMR_GROUND180_ENABLED
    "    if(x.phase!=='LINK_ABORTED'){\n"
    "      if(!Array.isArray(x.hit)||x.hit.length!==2||!x.hit.every(i=>u(i)&&i<=record.levelsPm.length)||\n"
    "         (x.phase==='LINK_OK')!==x.hit.every(Boolean))return finish('측정값 오류 · 정지 확인');\n"
    "      const duty=x.hit.map(i=>i?record.levelsPm[i-1]/10:null);\n"
    "      record.hitPct=duty;\n"
    "      const fmt=v=>v===null?'미확인':v+'%';\n"
    "      return finish((x.phase==='LINK_OK'?'개별 기동 확인':'상한 도달')+' · 좌 '+fmt(duty[0])+' / 우 '+fmt(duty[1])+' · 정지 확인');\n"
    "    }\n"
#endif
    "    return finish(x.phase==='LINK_OK'?'완료 · 정지 확인':'중단 · 정지 확인 · '+x.reason);\n"
    "  }\n"
    "  if(x.phase!=='LINK'||!x.fresh)return cancel('state');\n"
    "  if(ending)return;\n"
#if TMR_PIVOT_ENABLED
    "  result.textContent='우회전 시험 · D 유지';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 전진 시험 · W 유지';\n"
#endif
    "  get('detail').textContent='STM32 회신 '+x.echoes+'건';\n"
#if TMR_GROUND180_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD2_HOLD',',k='+x.k44+',sel=1');\n"
#elif TMR_GROUND179_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD1_HOLD',',k='+x.k44+',sel=1');\n"
#else
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('AS1_HOLD',',k='+x.k44+',sel=1');\n"
#endif
    "};\n"
```

## 26. air48.inc · arm.onclick · keydown · keyup

**기존 코드**　[air48.inc 140~169행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L140-L169)　D 입력은 GD1에만 연결됐다.

```c
    "arm.onclick=()=>{\n"
    "  if(arm.disabled||!air.checked||!tags[side.value]||pressed||!ready())return;\n"
    "  epoch={boot:view.boot,session:view.session,side:side.value};\n"
    "  air.disabled=side.disabled=arm.disabled=true;stop.disabled=false;prepared=now()+5000;\n"
#if TMR_GROUND179_ENABLED
    "  result.textContent='우회전 선택 · D 입력 대기';\n"
#else
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 선택 · W 입력 대기';\n"
#endif
    "};\n"
    "stop.onclick=()=>cancel('button');air.onchange=side.onchange=draw;\n"
    "window.addEventListener('keydown',e=>{\n"
    "  if(e.code==='Space'){e.preventDefault();cancel('space');return}\n"
#if TMR_GROUND179_ENABLED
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
#if TMR_GROUND179_ENABLED
    "  if(e.code==='KeyD'){pressed=false;cancel('keyup');draw()}\n"
#else
    "  if(e.code==='KeyW'){pressed=false;cancel('keyup');draw()}\n"
#endif
    "});\n"
```

**변경 판단**　공중용 W나 이전부터 눌린 키로 측정이 시작되면 안 된다.

### 교체 코드 · 반영본

**역할**　선택한 방향으로 준비하고 새 키 입력과 해제를 처리한다.

**연결**　준비된 화면에서 실제 D 입력은 start, 해제는 cancel을 호출한다.

**변경**　GD1과 GD2는 준비 후 D 입력을 공유한다. 반복·합성 키, 초점 이탈과 Space 중단 처리는 유지한다.

**교체 범위**　[`esp32_wifi_link/main/ui/air48.inc` 반영 후 156~185행](../../esp32_wifi_link/main/ui/air48.inc#L156-L185)　기존 140~169행을 교체하고 범위 밖은 유지한다.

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
    "});\n"
```

## 27. air48.inc · start

**기존 코드**　[air48.inc 124~139행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L124-L139)　기존 JSON에는 목표 속력과 출발 듀티가 있었다.

```c
    "function start(){\n"
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44))return;\n"
    "  if(now()-at>=20)return;\n"
    "  begin=now();live=true;\n"
#if TMR_GROUND179_ENABLED
    "  record={schema:179,profile:tags.D,surface:'carpet',goal:[400,-400],start:[120,-120],utc:new Date().toISOString(),...epoch,events:[]};\n"
#else
    "  record={schema:48,utc:new Date().toISOString(),...epoch,events:[]};\n"
#endif
    "  result.textContent='시험 요청 전송';\n"
#if TMR_GROUND179_ENABLED
    "  send('GD1_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#else
    "  send('AS1_W',',k='+view.k44+',p='+tags[epoch.side]);\n"
#endif
    "}\n"
```

**변경 판단**　이번 기록은 단계 후보와 관측 간격을 재현할 수 있어야 한다.

### 교체 코드 · 반영본

**역할**　준비된 한 세션의 기록을 만들고 선택 요청을 보낸다.

**연결**　keydown 또는 새 pv_state가 호출하며 send가 선택 태그를 전송한다.

**변경**　schema 180에 Z50 태그, cutOnHit, 후보 목록, 구간 길이와 판정 기준을 저장한다. GD2_D만 전송한다.

**교체 범위**　[`esp32_wifi_link/main/ui/air48.inc` 반영 후 136~155행](../../esp32_wifi_link/main/ui/air48.inc#L136-L155)　기존 124~139행을 교체하고 범위 밖은 유지한다.

```c
    "function start(){\n"
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44))return;\n"
    "  if(now()-at>=20)return;\n"
    "  begin=now();live=true;\n"
#if TMR_GROUND180_ENABLED
    "  record={schema:180,profile:tags.D,cutOnHit:true,surface:'carpet',levelsPm:[120,130,140,150,160,170,180,190,200],halfMs:25,minCount:5,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND179_ENABLED
    "  record={schema:179,profile:tags.D,surface:'carpet',goal:[400,-400],start:[120,-120],utc:new Date().toISOString(),...epoch,events:[]};\n"
#else
    "  record={schema:48,utc:new Date().toISOString(),...epoch,events:[]};\n"
#endif
    "  result.textContent='시험 요청 전송';\n"
#if TMR_GROUND180_ENABLED
    "  send('GD2_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND179_ENABLED
    "  send('GD1_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#else
    "  send('AS1_W',',k='+view.k44+',p='+tags[epoch.side]);\n"
#endif
    "}\n"
```

## 28. air48.inc · tags

**기존 코드**　[air48.inc 74~78행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L74-L78)　지면 태그는 GD1 고정 문자열이었다.

```c
#if TMR_GROUND179_ENABLED
    "const tags={D:'G179D12040005S'};\n"
#else
    "const tags={L:'MXULF090050143',R:'MXURF090050167'};\n"
#endif
```

**변경 판단**　상대 보드와 같은 태그인지 전처리 때부터 일치시켜야 한다.

### 교체 코드 · 반영본

**역할**　화면이 선택할 수 있는 방향을 정한다.

**연결**　방향 선택과 start가 공유한다.

**변경**　공유 헤더의 GD2 고정 태그만 D에 연결한다.

**교체 범위**　[`esp32_wifi_link/main/ui/air48.inc` 반영 후 84~90행](../../esp32_wifi_link/main/ui/air48.inc#L84-L90)　기존 74~78행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_GROUND180_ENABLED
    "const tags={D:'" TMR_PIVOT_TAG "'};\n"
#elif TMR_GROUND179_ENABLED
    "const tags={D:'G179D12040005S'};\n"
#else
    "const tags={L:'MXULF090050143',R:'MXURF090050167'};\n"
#endif
```

## 29. air48.inc · PAGE · 시험 조건과 방향

**기존 코드**　[air48.inc 24~58행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L24-L58)　기존 안내에는 PI 속력과 최대 5초를 표시했다.

```c
#if TMR_GROUND179_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 179　 /　 GD1</header>\n"
#else
    "<header>TRACKED MOBILE ROBOT　 /　 C-48　 /　 AS1</header>\n"
#endif
#if TMR_GROUND179_ENABLED
    "<h1>제자리 우회전</h1>\n"
#else
    "<h1>공중 단측 전진</h1>\n"
#endif
#include "k1_panel.inc"
    "<article>\n"
#if TMR_GROUND179_ENABLED
    "<div class=\"row\"><strong>출발 12% · PI 상한 10% · 최대 5초</strong><small>좌 +400 / 우 −400 CPS · 1회</small></div>\n"
#else
    "<div class=\"row\"><strong>고정 듀티 9% · 전진 5초</strong><small>한 번 기동할 때 한쪽만 시험</small></div>\n"
#endif
#if TMR_GROUND179_ENABLED
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 카펫 시험 구역을 비웠고 궤도 밖에서 즉시 차단할 수 있습니다.</label>\n"
#else
    "<label><input type=\"checkbox\" id=\"air\" autocomplete=\"off\"> 차체를 고정했고 두 궤도 주변이 비어 있습니다.</label>\n"
#endif
    "<div class=\"row\">\n"
#if TMR_GROUND179_ENABLED
    "<select id=\"side\" aria-label=\"방향 확인\" autocomplete=\"off\"><option value=\"\">방향 확인</option><option value=\"D\">왼쪽 전진 · 오른쪽 후진</option></select>\n"
#else
    "<select id=\"side\" aria-label=\"시험할 궤도\" autocomplete=\"off\"><option value=\"\">궤도 선택</option><option value=\"L\">왼쪽만</option><option value=\"R\">오른쪽만</option></select>\n"
#endif
    "<button id=\"arm\" disabled>준비</button>\n"
    "</div>\n"
#if TMR_GROUND179_ENABLED
    "<p>준비 후 D를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#else
    "<p>준비 후 W를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#endif
```

**변경 판단**　이 화면에서 시험 종류와 출력 범위, 종료 조건을 알 수 있어야 한다.

### 교체 코드 · 반영본

**역할**　측정 방식과 준비 조건을 안내한다.

**연결**　브라우저가 표시하는 체크박스와 방향을 준비 함수가 읽는다.

**변경**　먼저 기동한 축의 출력 종료, 한쪽만 구동할 때의 차체 이동 가능성과 중단 조건을 표시한다.

**교체 범위**　[`esp32_wifi_link/main/ui/air48.inc` 반영 후 26~68행](../../esp32_wifi_link/main/ui/air48.inc#L26-L68)　기존 24~58행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_GROUND180_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 180　 /　 GD2 · Z50</header>\n"
#elif TMR_GROUND179_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 179　 /　 GD1</header>\n"
#else
    "<header>TRACKED MOBILE ROBOT　 /　 C-48　 /　 AS1</header>\n"
#endif
#if TMR_GROUND180_ENABLED
    "<h1>우회전 방향 · 좌우 개별 기동 측정</h1>\n"
#elif TMR_GROUND179_ENABLED
    "<h1>제자리 우회전</h1>\n"
#else
    "<h1>공중 단측 전진</h1>\n"
#endif
#include "k1_panel.inc"
    "<article>\n"
#if TMR_GROUND180_ENABLED
    "<div class=\"row\"><strong>12 → 20% · 단계당 약 50 ms</strong><small>먼저 기동한 축은 0% 유지 · 1회</small></div>\n"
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
#if TMR_GROUND180_ENABLED
    "<p>D를 유지하는 동안 먼저 기동한 쪽의 출력을 끄고 다른 쪽만 올립니다. 한쪽만 구동할 때 차체가 이동할 수 있습니다. 두 값 확인 또는 상한에서 종료합니다. 보호 조건이 걸리면 더 일찍 끝납니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#elif TMR_GROUND179_ENABLED
    "<p>준비 후 D를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#else
    "<p>준비 후 W를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#endif
```

## 30. air48.inc · PAGE · 탭 제목

**기존 코드**　[air48.inc 6~10행](https://github.com/pr0ved99/TIL/blob/496ef20c07ff6768df1ebeb33c0cc5b06b6639f2/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L6-L10)　기존에는 지면 179와 공중 시험을 구분했다.

```c
#if TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
```

**변경 판단**　여러 버전의 탭을 혼동하지 않도록 한다.

### 교체 코드 · 반영본

**역할**　브라우저 탭의 표시명을 정한다.

**연결**　ESP32가 보내는 PAGE를 브라우저가 표시한다.

**변경**　제목에 Z50과 좌우 기동 듀티 측정을 명시한다.

**교체 범위**　[`esp32_wifi_link/main/ui/air48.inc` 반영 후 6~12행](../../esp32_wifi_link/main/ui/air48.inc#L6-L12)　기존 6~10행을 교체하고 범위 밖은 유지한다.

```c
#if TMR_GROUND180_ENABLED
    "<title>지면 180 · Z50 · 좌우 기동 듀티 측정</title>\n"
#elif TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
```
