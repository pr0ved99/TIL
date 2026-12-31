# GND181 · 카펫 우회전 지속 시험 교체 코드

**수동 입력용**　기준은 `eddca9bd`와 현재 로컬 Debug·ESP-IDF 설정이다. **문서 순서대로 한 블록씩** 바꾼다. 같은 파일에서는 줄 번호가 밀리지 않도록 아래쪽 코드를 먼저 배치했다. 접힌 부분이 현재 코드이고, 그 아래가 교체 후 코드다. 행 번호가 달라졌으면 원문과 앞뒤 문맥을 먼저 맞춘다. 기존 코드가 일치하지 않는 곳에 덧붙이지 않는다.

## 변경 판단

M50의 첫 기록은 좌 12%·우 미확인으로 끝났다. 카펫에서 진행한 두 번째 기록은 좌 12%·우 14%에서 각각 기동을 판정했다. M50은 왼쪽이 먼저 기동하면 다음 단계에서 왼쪽 PWM을 0으로 내린다. 실제 차체도 움찔한 뒤 거의 원위치로 돌아왔다. 두 값은 동시 회전을 시험할 후보로만 사용한다.

| 기존 M50 | 이번 GD3 |
|---|---|
| 12%부터 20%까지 개별 기동을 찾고 기동한 축부터 끈다. | 좌 +12%와 우 −14%를 동시에 한 번 인가한다. 듀티 상승·PI 보정·자동 재시작은 없다. |
| 같은 단계의 25 ms 두 구간으로 기동을 정한다. | PWM 시작부터 100 ms 간격으로 다섯 구간을 본다. 구간마다 두 축의 지시 방향 순증을 실제 표본 간격으로 나눈다. |
| 한쪽의 기동 기록을 다음 단계에도 보관한다. | 매 구간 두 축이 각각 50 CPS 이상, 1,000 CPS 미만이어야 한다. 진행 부족·멎음·역방향이면 남은 출력을 취소한다. |

50 CPS는 100 ms당 5카운트에 해당하는 **임시 관찰 기준**이다. 한두 카운트의 흔들림으로 통과하지 않으면서 M50의 기동 기준인 200 CPS보다 느린 진행도 관찰하려고 선택했다. 500 ms는 STM32가 검사하는 출력 종료 시각이다. 실제 차체의 정지 시각은 별개다. 300 ms 명령 유효시간, 좌우 100카운트 편차 제한, 거리·속도·전압·표본·통신·비상정지 검사와 정지 회신 검사는 유지한다. 과전류·과열 자동 차단은 없다.

`LINK_OK`는 양쪽의 다섯 구간과 정지 회신·정지 표본 두 건을 확인한 결과다. 각 구간 안의 순간 정지나 미끄러짐, 차체가 실제로 돌아간 각도는 확인할 수 없다.

## 파일별 교체 순서

1~9가 두 보드에 필요한 변경이다. 10~12는 보드 빌드와 별개로 기존 PC 모니터와 VS Code가 181을 인식하도록 하는 교체 코드다. 8~9번은 이 작업공간의 로컬 설정 기준이다.

**2026-12-28 빌드 확인**　소스와 로컬 설정을 반영했다. STM32 Debug ELF와 ESP32 앱 이미지에 같은 식별자 `G181D120140500`이 들어 있고, ESP32 화면에는 좌 +12%·우 −14%·500 ms가 표시된다. 이 확인 범위는 빌드 산출물까지다. 8~9번의 시험 모드 선택은 로컬에만 유지한다.

- [1. 공통 헤더](#file-1)　`air48.h`
- [2. STM32 · 엔코더 판정](#file-2)　`ground179.inc`
- [3. STM32 · 출력과 정지](#file-3)　`air48.inc`
- [4. ESP32 · 상태 대조](#file-4)　`link44.inc`
- [5. ESP32 · 상태 JSON](#file-5)　`bench_web.inc`
- [6. ESP32 · 시험 화면](#file-6)　`air48.inc`
- [7. ESP32 · K1 패널](#file-7)　`k1_panel.inc`
- [8. STM32 · Debug 설정](#file-8)　`.cproject`
- [9. ESP32 · 컴파일 설정](#file-9)　`CMakeLists.txt`
- [10. 부록 · PC USB 판독](#file-10)　`monitor_c46.py`
- [11. 부록 · PC 모니터 표시](#file-11)　`monitor_c46.html`
- [12. 부록 · VS Code 선언 인식](#file-12)　`stm32_intellisense.py`

<a id="file-1"></a>

## 1. 공통 헤더

[03_Firmware/shared/air48.h](../../../03_Firmware/shared/air48.h)

### 1.1　TMR_PIVOT_TAG · g180_position

<details>
<summary>기존 코드 · 33~55행</summary>

```c
#if TMR_GROUND180_ENABLED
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

/* M50 only. Subtract in the unsigned domain to handle extreme raw counts
 * without signed overflow. Orient the right track by swapping the inputs. */
static inline bool g180_position(int64_t from, int64_t to, int32_t *pos)
{
    uint64_t distance = to < from ? (uint64_t)from - (uint64_t)to :
                                    (uint64_t)to - (uint64_t)from;
    if (distance >= G179_DISTANCE) return false;
    *pos = to < from ? -(int32_t)distance : (int32_t)distance;
    return true;
}

```

</details>

**변경 판단**　M50은 한쪽이 기동하면 다음 단계에서 그쪽을 끈다. 두 출력을 함께 유지하는 시험에서 이 명령을 재사용하면 이전 보드와 혼동된다.

**역할**　양쪽 보드가 동일한 시험과 방향으로 해석할 식별자와 상수를 정의한다.

**연결**　보드 대조, link44_tag(), STM32 출력과 ESP32 감시가 이 값을 공유한다.

**변경**　GD3와 14글자 태그를 분리한다. 좌우 절댓값은 120·140‰, 고정 출력 기한은 500 ms로 둔다. 양쪽의 부호 있는 진행량 계산만 공유한다.

**교체 범위**　[air48.h 33~55행](../../../03_Firmware/shared/air48.h#L33-L55) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
/* GD2 and GD3. Subtract in the unsigned domain to handle extreme raw counts
 * without signed overflow. Orient the right track by swapping the inputs. */
static inline bool g180_position(int64_t from, int64_t to, int32_t *pos)
{
    uint64_t distance = to < from ? (uint64_t)from - (uint64_t)to :
                                    (uint64_t)to - (uint64_t)from;
    if (distance >= G179_DISTANCE) return false;
    *pos = to < from ? -(int32_t)distance : (int32_t)distance;
    return true;
}
#endif

#if TMR_GROUND181_ENABLED
#define TMR_PAIR_NAME "GND181"
#define TMR_EXCHANGE "GD3"
#define TMR_SELECT "BV,GD3_D"
#define TMR_HOLD "BV,GD3_HOLD"
#define TMR_PAIR_DRIVE "true"
#define TMR_PIVOT_TAG "G181D120140500"
enum { G181_LEFT = 120, G181_RIGHT = 140, G181_STEP_MS = 100,
       G181_STEPS = 5, G181_LIMIT_MS = G181_STEP_MS * G181_STEPS,
       G181_MIN_CPS = 50 };
_Static_assert(sizeof(TMR_PIVOT_TAG) == 15 && G181_LEFT == 120 && G181_RIGHT == 140 &&
               G181_LIMIT_MS == 500 && G181_STEPS == 5, "GD3 selection");
#elif TMR_GROUND180_ENABLED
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

### 1.2　TMR_PIVOT_ENABLED

<details>
<summary>기존 코드 · 21~26행</summary>

```c
#if (TMR_GROUND179_ENABLED != 0 && TMR_GROUND179_ENABLED != 1) || \
    (TMR_GROUND180_ENABLED != 0 && TMR_GROUND180_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED + TMR_GROUND180_ENABLED + TMR_AIR48_ENABLED > 1)
#error "Select at most one drive profile"
#endif
#define TMR_PIVOT_ENABLED (TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED)
```

</details>

**변경 판단**　기존 합계에는 181이 없어 이전 시험과 동시 선택을 막지 못한다.

**역할**　컴파일할 시험을 하나로 제한한다.

**연결**　두 보드의 전처리기 설정을 받아 TMR_DRIVE_LINK_ENABLED와 모드 선택에 전달한다.

**변경**　181을 기본 0으로 두고 중복 선택과 0·1 이외의 값을 빌드 오류로 처리한다.

**교체 범위**　[air48.h 21~26행](../../../03_Firmware/shared/air48.h#L21-L26) 전체를 교체한다. 앞뒤 코드는 유지한다.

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
```


<a id="file-2"></a>

## 2. STM32 · 엔코더 판정

[03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc)

### 2.1　g179_observe() · 모드 호출

<details>
<summary>기존 코드 · 127~128행</summary>

```c
#if TMR_GROUND180_ENABLED
    if (run) {
```

</details>

**변경 판단**　GD2의 기동 즉시 차단과 GD1의 PI 전환은 고정 출력 시험에는 맞지 않는다.

**역할**　공통 검사 이후 해당 시험만 실행한다.

**연결**　기존 표본·속도·거리·좌우 편차와 IRQ 검사 뒤 호출하고 기존 정지 처리로 복귀한다.

**변경**　GD3에서는 구간 판정만 수행한다. 아래 공통 window, coast 및 poll 갱신을 건너뛰지 않는다.

**교체 범위**　[ground179.inc 127~128행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L127-L128) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    if (run) {
        const char *fault = g181_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND180_ENABLED
    if (run) {
```

### 2.2　g179_observe() · 역방향 검사

<details>
<summary>기존 코드 · 110~111행</summary>

```c
#if !TMR_GROUND180_ENABLED
        if (coast && !air48.offered) {
```

</details>

**변경 판단**　정지 후 되돌림으로 시험 전체를 실패 처리하면 구동 중 역방향과 혼동된다.

**역할**　출력 중 지시 방향에 반하는 속도 보고를 차단한다.

**연결**　100 ms 속도와 RUN 상태를 받아 실패 시 air48_trip()을 부른다.

**변경**　181은 출력 중 음의 방향 보정 속도를 차단한다. 출력 종료 후에는 기존 정지 확인과 재이동 감시를 유지한다.

**교체 범위**　[ground179.inc 110~111행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L110-L111) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
        if (run && cps[i] < 0) return i ? "reverse_r" : "reverse_l";
#elif TMR_GROUND179_ENABLED
        if (coast && !air48.offered) {
```

### 2.3　g179_observe() · 위치 계산

<details>
<summary>기존 코드 · 95~97행</summary>

```c
#if TMR_GROUND180_ENABLED
        if (!g180_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
```

</details>

**변경 판단**　좌우의 회전 방향이 달라 오른쪽의 감소가 시험 진행이다.

**역할**　누적 엔코더를 시험 시작점 기준으로 변환한다.

**연결**　dry44의 원점과 현재 카운트를 받아 pos에 넣는다.

**변경**　GD2와 같은 부호 계산과 2,100카운트 거리 제한을 쓴다.

**교체 범위**　[ground179.inc 95~97행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L95-L97) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
        if (!g180_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
```

### 2.4　g179_observe() · 시간 제한

<details>
<summary>기존 코드 · 82~88행</summary>

```c
#if TMR_GROUND180_ENABLED
    if (run && now - air48.on >= G180_LIMIT_MS) return "ramp_timeout";
#else
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
#endif
```

</details>

**변경 판단**　181은 듀티를 갱신하거나 PI 제어로 전환하지 않으므로 updates가 항상 0이다. GD1 조건을 그대로 쓰면 500 ms에 no_start가 된다.

**역할**　모드에 따라 적용할 구동 기한을 선택한다.

**연결**　air48_guard()에서 RUN일 때 검사한다.

**변경**　GD1의 첫 보정 기한과 5 ms 갱신 제한은 GD1에만 둔다. 181은 g181_observe()에서 기한을 적용한다.

**교체 범위**　[ground179.inc 82~88행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L82-L88) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND180_ENABLED
    if (run && now - air48.on >= G180_LIMIT_MS) return "ramp_timeout";
#elif TMR_GROUND179_ENABLED
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
#endif
```

### 2.5　g179 · g181_observe() · g181_log()

<details>
<summary>기존 코드 · 24~29행</summary>

```c
    bool seen, pending;
} g179;

#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#else
```

</details>

**변경 판단**　기존 기동 판정은 서로 다른 시점의 성공을 합친다. 두 궤도가 함께 진행했는지 알려면 출력 시작을 기준으로 같은 시간 구간을 비교해야 한다.

**역할**　g179는 한 시험의 구간을 보존한다. g181_observe()가 두 축의 진행을 검사하고 g181_log()가 종료 후 그 근거를 출력한다.

**연결**　link44_request()의 기존 memset이 선택 시 값을 비운다. g179_observe()가 표본 시각과 현재 시각을 넘긴다. 실패 사유는 air48_trip()으로, 성공은 A48_COAST로, 로그는 air48_log()로 간다.

**변경**　100 ms마다 다섯 번 확인한다. 축별 순증이 음수·0·저속이면 사유를 남기고 중단한다. 마지막 경계는 표본을 기다리지 않고 PWM부터 내린다. windows에는 출력 시작부터의 표본 시각과 해당 구간 좌우 증분을 넣는다.

**교체 범위**　[ground179.inc 24~29행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L24-L29) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
    bool seen, pending;
#if TMR_GROUND181_ENABLED
    unsigned start_rx_index, intervals;
    uint32_t elapsed[G181_STEPS];
    int32_t last[2], delta[G181_STEPS][2];
#endif
} g179;

#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#elif TMR_GROUND181_ENABLED
_Static_assert(G181_LEFT <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G181_RIGHT <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G181_LIMIT_MS <= GROUND_BOOST_MS, "GD3 output bounds");

/* The wall clock ends PWM even if the latest encoder sample is older.
 * Use the actual sample intervals for the rate, never pad a missing one. */
static const char *g181_observe(uint32_t sample, uint32_t now)
{
    const unsigned n = g179.intervals;
    const uint32_t age = now - air48.on;
    if (n >= G181_STEPS) return "hold_state";
    if (age < (n + 1U) * G181_STEP_MS) return NULL;
    const bool last = age >= G181_LIMIT_MS;
    if (last) motor_output_stop_all();
    const uint32_t stamp = sample - air48.on;
    const uint32_t dt = stamp - (n ? g179.elapsed[n - 1U] : 0U);
    if (stamp > age || now - sample > 20U || dt < 60U || dt > 140U ||
        age > (n + 1U) * G181_STEP_MS + 20U ||
        last != (n + 1U == G181_STEPS)) return "hold_sample";

    g179.elapsed[n] = stamp;
    ++g179.intervals;
    for (unsigned i = 0; i < 2; ++i) {
        g179.delta[n][i] = g179.axis[i].progress - g179.last[i];
        g179.last[i] = g179.axis[i].progress;
    }
    for (unsigned i = 0; i < 2; ++i) {
        const int32_t count = g179.delta[n][i];
        if (count < 0) return i ? "reverse_r" : "reverse_l";
        if (!count) return i ? "stalled_r" : "stalled_l";
        if (count * 1000 < G181_MIN_CPS * (int32_t)dt)
            return i ? "slow_r" : "slow_l";
        if (count * 1000 >= G179_MAX_CPS * (int32_t)dt) return "speed";
    }
    if (last) {
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
    }
    return NULL;
}

/* Each triple contains end time from PWM on, left and right increments. */
static int g181_log(char *dst, unsigned size)
{
    int used = snprintf(dst, size,
        "GND181,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "dl=%ld,dr=%ld,windows=",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        (long)g179.axis[0].progress, (long)g179.axis[1].progress);
    if (used < 0 || (unsigned)used >= size) return -1;
    for (unsigned n = 0; n < g179.intervals; ++n) {
        int add = snprintf(dst + used, size - used, "%s%lu:%ld:%ld", n ? "/" : "",
            (unsigned long)g179.elapsed[n], (long)g179.delta[n][0], (long)g179.delta[n][1]);
        if (add < 0 || (unsigned)add >= size - used) return -1;
        used += add;
    }
    if (size - used < 3U) return -1;
    memcpy(dst + used, "\r\n", 3U);
    return used + 2;
}
#else
```

### 2.6　g179_pos_t

<details>
<summary>기존 코드 · 1~7행</summary>

```c
/* GD1 / GD2. Included only in the voltage-guarded dispatcher, never the duty bench.
 * GD2 measures signed travel along the commanded pivot. PWM stays unsigned. */
_Static_assert(G179_START <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G179_CAP == GROUND_PI_MAX_PM && G179_GOAL == GROUND_TURN_CPS &&
               G179_SECONDS == GROUND_TURN_SECONDS, "GD1 profile");

#if TMR_GROUND180_ENABLED
```

</details>

**변경 판단**　오른쪽 후진의 원시 증분은 음수다. 출력이 꺼진 뒤 반대 방향으로 조금 되돌아올 수도 있다.

**역할**　좌우 엔코더 진행량의 자료형을 고른다.

**연결**　g179_axis_t의 progress와 anchor를 g179_observe()가 읽고 쓴다.

**변경**　GD3도 지시 방향을 양수로 환산하고 되돌림은 음수로 보존한다.

**교체 범위**　[ground179.inc 1~7행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L1-L7) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
/* GD1 PI, GD2 ramp, GD3 fixed pulse. Only the voltage-guarded dispatcher. */
_Static_assert(G179_START <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G179_CAP == GROUND_PI_MAX_PM && G179_GOAL == GROUND_TURN_CPS &&
               G179_SECONDS == GROUND_TURN_SECONDS, "GD1 profile");

#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
```


<a id="file-3"></a>

## 3. STM32 · 출력과 정지

[03_Firmware/stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc)

### 3.1　air48_start() · 첫 출력

<details>
<summary>기존 코드 · 377~400행</summary>

```c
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
```

</details>

**변경 판단**　M50은 양쪽 12%에서 시작해 왼쪽을 먼저 껐다. 카펫에서 동시에 유지할 때도 12%와 14%가 유효한지는 따로 확인해야 한다.

**역할**　정지 확인과 입력 검사 이후 좌우 PWM을 한 번 쓴다.

**연결**　앞의 pivot_start_ready()와 air48_guard()를 통과한 뒤 아래의 공통 motor_output_set_signed(l, r)로 전달한다.

**변경**　GD3의 명령은 좌 +120, 우 −140‰로 고정한다. 출력 대조용 applied에는 두 절댓값을 둔다. 기존 인가 시각·오류 처리와 첫 출력 후 재검사를 그대로 이용한다.

**교체 범위**　[air48.inc 377~400행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L377-L400) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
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
#if TMR_GROUND181_ENABLED
    g179.window = air48.left_ms;
    g179.axis[0].applied = G181_LEFT;
    g179.axis[1].applied = G181_RIGHT;
    const int l = G181_LEFT, r = -G181_RIGHT;
#elif TMR_PIVOT_ENABLED
    g179.window = air48.left_ms;
    g179.axis[0].applied = g179.axis[1].applied = G179_START;
    const int l = G179_START, r = -G179_START;
```

### 3.2　air48_start() · 재출력 경로

<details>
<summary>기존 코드 · 321~322행</summary>

```c
#if TMR_PIVOT_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
```

</details>

**변경 판단**　고정 듀티에서는 갱신 경로 자체가 필요 없다.

**역할**　대기 중인 새 듀티를 반영한다.

**연결**　UART 수신 처리 뒤 g179.pending을 확인한다.

**변경**　PI와 램프에서만 이 블록을 컴파일한다.

**교체 범위**　[air48.inc 321~322행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L321-L322) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
```

### 3.3　pivot_start_ready() · 기존 g180_start_ready()

<details>
<summary>기존 코드 · 292~306행</summary>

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
```

</details>

**변경 판단**　GD3도 명령이 반만 들어온 상태에서는 출발하면 안 된다. GD2 구조체를 181에 포함할 필요는 없다.

**역할**　첫 PWM을 쓰기 전 KEEP의 수신 상태와 응답 대기를 확인한다.

**연결**　air48_start()에서 센서 검사 전후에 호출한다.

**변경**　시작 검사 함수를 공유하되 각 모드의 수신 번호를 따로 쓴다. 400~420 ms 준비 시간과 KEEP 검사 조건은 유지한다.

**교체 범위**　[air48.inc 292~306행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L292-L306) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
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
    if (s_line_len || ring_buffer_available(&s_rx_rb))
        *rx_index = dry44.index;
    /* After observing incoming bytes, require a validated next request.
     * Cancellation or a malformed request terminates the active session. */
    const bool receiving = dry44.index <= *rx_index;
```

### 3.4　air48_log()

<details>
<summary>기존 코드 · 67~68행</summary>

```c
#if TMR_GROUND180_ENABLED
    return g180_log(dst, size);
```

</details>

**변경 판단**　GD2의 hit와 단계 번호로는 다섯 구간의 동시 진행을 복원할 수 없다.

**역할**　중단 또는 완료 후 한 번만 USB 기록을 내보낸다.

**연결**　link_diagnostics_process()가 요청하고 PC의 monitor_c46.py가 받는다.

**변경**　GD3에는 GND181 전용 로그를 쓴다. 앞쪽 log_pending 검사는 유지한다.

**교체 범위**　[air48.inc 67~68행](https://github.com/pr0ved99/TIL/blob/28c97c86cf4f9045f885e8eed71e9d3c0dab0bc6/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L67-L68) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    return g181_log(dst, size);
#elif TMR_GROUND180_ENABLED
    return g180_log(dst, size);
```


<a id="file-4"></a>

## 4. ESP32 · 상태 대조

[03_Firmware/esp32_wifi_link/main/bench/link44.inc](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc)

### 4.1　link44_tel_locked()

<details>
<summary>기존 코드 · 464~475행</summary>

```c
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
#if !TMR_GROUND180_ENABLED
```

</details>

**변경 판단**　GD3에는 PI 전환과 부호 없는 최고 이동량을 이용하는 복귀 규칙이 없다.

**역할**　통과한 TEL에서 구동과 정지 전환을 기억한다.

**연결**　dp.air_motion과 link44.coasting을 갱신해 다음 TEL 및 REST 검사에 전달한다.

**변경**　두 규칙은 GD1에만 남기고 GD3는 실제 구동과 0 복귀만 기억한다.

**교체 범위**　[link44.inc 464~475행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L464-L475) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#elif TMR_GROUND179_ENABLED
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
#if TMR_GROUND179_ENABLED
```

### 4.2　link44_reply_locked() · DONE

<details>
<summary>기존 코드 · 383~384행</summary>

```c
#if TMR_GROUND180_ENABLED
        const unsigned last = link44.level[0] > link44.level[1] ? link44.level[0] : link44.level[1];
```

</details>

**변경 판단**　기존 5.8초는 GD1용이고 GD2 단계 수는 GD3에 존재하지 않는다.

**역할**　시험이 완료될 수 있는 가장 이른 시각을 확인한다.

**연결**　STM32 DONE과 마지막 정지 보고를 확인하고 DP_STOP으로 넘긴다.

**변경**　400 + 500 + 400 = 1,300 ms를 최솟값으로 쓴다. DISARM 회신과 후속 정지 표본 두 건은 따로 요구한다.

**교체 범위**　[link44.inc 383~384행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L383-L384) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
        const uint32_t earliest = 800U + G181_LIMIT_MS;
#elif TMR_GROUND180_ENABLED
        const unsigned last = link44.level[0] > link44.level[1] ? link44.level[0] : link44.level[1];
```

### 4.3　link44_reply_locked() · REST

<details>
<summary>기존 코드 · 324~326행</summary>

```c
    bool rest = dp.phase == DP_KEEP1 && !dp.quiet && dp.air_motion &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        air48_match("REST", line, len, &link44.id, preview_owner.echoes, tick, true);
```

</details>

**변경 판단**　고정 시험에서 정지 회신 하나만으로 실제 구동 구간이 끝났다고 볼 수 없다.

**역할**　응답이 현재 시험의 정지 관찰 단계에 속하는지 검사한다.

**연결**　STM32의 REST를 받고 다음 송신에서 같은 동작을 확인한다.

**변경**　GD3에서 PWM 인가와 0 복귀가 모두 관측되고 최소 준비 400 ms, 출력 500 ms, 정지 관찰 200 ms가 지난 경우만 REST를 인정한다.

**교체 범위**　[link44.inc 324~326행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L324-L326) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
    bool rest = dp.phase == DP_KEEP1 && !dp.quiet && dp.air_motion &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
#if TMR_GROUND181_ENABLED
        link44.coasting && tick - dp.start_tick >= 600U + G181_LIMIT_MS &&
#endif
        air48_match("REST", line, len, &link44.id, preview_owner.echoes, tick, true);
```

### 4.4　air48_telemetry_locked()

<details>
<summary>기존 코드 · 120~121행</summary>

```c
#if TMR_GROUND180_ENABLED
    /* A short first pulse may start and end between two TEL reports. */
```

</details>

**변경 판단**　기존 램프는 한쪽이 먼저 0이 되는 조합도 허용했다. 동시 출력에서는 이 상태가 오류다.

**역할**　수신한 PWM, 속도, 엔코더와 시각이 선택한 시험에 맞는지 검사한다.

**연결**　link44_valid_locked()가 STM32 TEL을 받아 호출한다. 거짓이면 ESP32가 시험을 취소한다.

**변경**　출력 중에는 +120/−140‰만 허용한다. 양쪽 0을 관측한 뒤 재출력하면 거부한다. 20 ms는 마지막 상태 보고의 판정 여유이고 STM32 출력 연장 명령은 없다.

**교체 범위**　[link44.inc 120~121행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L120-L121) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    if (!pwm && !dp.air_motion) return still;
    int32_t l, r;
    if (!g180_position(link44.left, t->left_count, &l) ||
        !g180_position(t->right_count, link44.right, &r) ||
        l >= r + G179_SKEW || r >= l + G179_SKEW ||
        t->left_cps >= G179_MAX_CPS || t->left_cps <= -G179_MAX_CPS ||
        t->right_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    if (pwm)
        return dp.phase == DP_KEEP1 && !dp.quiet && !link44.coasting &&
            dt >= 400U && dt < 420U + G181_LIMIT_MS + 20U &&
            t->left_pwm == G181_LEFT && t->right_pwm == -G181_RIGHT &&
            t->left_cps >= 0 && t->right_cps <= 0;
    return dt >= 400U + G181_LIMIT_MS && dt < 3500U &&
        (!dp.quiet || (!t->left_cps && !t->right_cps));
#elif TMR_GROUND180_ENABLED
    /* A short first pulse may start and end between two TEL reports. */
```


<a id="file-5"></a>

## 5. ESP32 · 상태 JSON

[03_Firmware/esp32_wifi_link/main/bench/bench_web.inc](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc)

### 5.1　pv_snapshot()

<details>
<summary>기존 코드 · 206~207행</summary>

```c
#if TMR_GROUND180_ENABLED
        ",\"gd2m\":true"
```

</details>

**변경 판단**　예전 화면의 명령이나 응답이 새 시험 결과처럼 보이면 안 된다.

**역할**　ESP32 시험 상태를 WebSocket JSON으로 만든다.

**연결**　pv_state를 받은 브라우저가 프로필을 확인한다.

**변경**　GD3 응답에 전용 식별자를 붙인다.

**교체 범위**　[bench_web.inc 206~207행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L206-L207) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
        ",\"gd3\":true"
#elif TMR_GROUND180_ENABLED
        ",\"gd2m\":true"
```


<a id="file-6"></a>

## 6. ESP32 · 시험 화면

[03_Firmware/esp32_wifi_link/main/ui/air48.inc](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc)

### 6.1　save.onclick

<details>
<summary>기존 코드 · 282~283행</summary>

```c
#if TMR_GROUND180_ENABLED
    "  a.download='TMR_G180_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
```

</details>

**변경 판단**　M50 결과와 파일명이 같으면 분석을 혼동한다.

**역할**　완료 또는 중단 후 기록을 내려받는다.

**연결**　record를 직렬화한 뒤 브라우저가 파일을 만든다.

**변경**　TMR_G181_ 접두사를 쓴다.

**교체 범위**　[air48.inc 282~283행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L282-L283) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "  a.download='TMR_G181_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#elif TMR_GROUND180_ENABLED
    "  a.download='TMR_G180_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
```

### 6.2　ws.onmessage · 유지

<details>
<summary>기존 코드 · 270~271행</summary>

```c
#if TMR_GROUND180_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD2_HOLD',',k='+x.k44+',sel=1');\n"
```

</details>

**변경 판단**　다른 프로필의 HOLD는 사용할 수 없다.

**역할**　D를 누르는 동안만 명령을 갱신한다.

**연결**　유효한 pv_state의 k44와 held를 확인해 ESP32에 보낸다.

**변경**　기존 75 ms 하한과 응답 대기를 유지하고 GD3_HOLD를 보낸다.

**교체 범위**　[air48.inc 270~271행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L270-L271) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD3_HOLD',',k='+x.k44+',sel=1');\n"
#elif TMR_GROUND180_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD2_HOLD',',k='+x.k44+',sel=1');\n"
```

### 6.3　ws.onmessage · 결과

<details>
<summary>기존 코드 · 250~251행</summary>

```c
#if TMR_GROUND180_ENABLED
    "    if(x.phase!=='LINK_ABORTED'){\n"
```

</details>

**변경 판단**　엔코더만으로 차체의 회전각과 미끄러짐은 알 수 없다.

**역할**　정지 증거를 확인한 뒤 완료 문구를 선택한다.

**연결**　proof47과 좌우 0 검사 다음에 finish()가 화면과 저장 기록에 쓴다.

**변경**　성공 범위를 엔코더 5구간으로 명시한다. 중단은 기존 사유 표시를 유지한다.

**교체 범위**　[air48.inc 250~251행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L250-L251) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "    if(x.phase==='LINK_OK')return finish('양쪽 엔코더 5구간 통과 · 정지 확인');\n"
#elif TMR_GROUND180_ENABLED
    "    if(x.phase!=='LINK_ABORTED'){\n"
```

### 6.4　ws.onmessage · 식별

<details>
<summary>기존 코드 · 207~208행</summary>

```c
#if TMR_GROUND180_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd2m!==true||x.gd2z===true||x.gd2===true||x.gd1===true))return lost();\n"
```

</details>

**변경 판단**　구형 화면이나 다른 보드의 상태로 준비하면 안 된다.

**역할**　수신 상태가 현재 보드의 시험인지 확인한다.

**연결**　WebSocket 수신 직후 상태를 검사하고 불일치 시 lost()로 넘긴다.

**변경**　gd3가 참이고 옛 모드 표시가 없을 때만 진행한다.

**교체 범위**　[air48.inc 207~208행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L207-L208) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd3!==true||x.gd2m||x.gd2z||x.gd2||x.gd1))return lost();\n"
#elif TMR_GROUND180_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd2m!==true||x.gd2z===true||x.gd2===true||x.gd1===true))return lost();\n"
```

### 6.5　start() · 선택

<details>
<summary>기존 코드 · 149~150행</summary>

```c
#if TMR_GROUND180_ENABLED
    "  send('GD2_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
```

</details>

**변경 판단**　GD2_D는 램프 전용이다.

**역할**　준비 후 새 D 입력 한 번을 보낸다.

**연결**　기존 세션·티켓·선택 태그를 ESP32의 pv_receive()로 전달한다.

**변경**　GD3_D를 사용하고 기존 세션과 티켓 검사는 유지한다.

**교체 범위**　[air48.inc 149~150행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L149-L150) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "  send('GD3_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
#elif TMR_GROUND180_ENABLED
    "  send('GD2_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
```

### 6.6　start() · JSON

<details>
<summary>기존 코드 · 141~142행</summary>

```c
#if TMR_GROUND180_ENABLED
    "  record={schema:180,profile:tags.D,cutOnHit:true,surface:'carpet',levelsPm:[120,130,140,150,160,170,180,190,200],halfMs:25,minCount:5,utc:new Date().toISOString(),...epoch,events:[]};\n"
```

</details>

**변경 판단**　이전 JSON은 카펫 여부를 상수로 기록했고 듀티도 탐색 단계들이었다.

**역할**　한 시험의 요청과 상태를 저장한다.

**연결**　D 입력 후 epoch와 명령 조건을 담아 save.onclick에 전달한다.

**변경**　체크 여부만 저장한다. 바닥 종류와 차체 회전은 별도의 실물 관찰로 구분한다. pwmPm은 명령값이다.

**교체 범위**　[air48.inc 141~142행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L141-L142) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "  record={schema:181,profile:tags.D,surfaceCheck:air.checked,pwmPm:[120,-140],limitMs:500,intervalMs:100,minCps:50,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND180_ENABLED
    "  record={schema:180,profile:tags.D,cutOnHit:true,surface:'carpet',levelsPm:[120,130,140,150,160,170,180,190,200],halfMs:25,minCount:5,utc:new Date().toISOString(),...epoch,events:[]};\n"
```

### 6.7　tags.D

<details>
<summary>기존 코드 · 85~86행</summary>

```c
#if TMR_GROUND180_ENABLED
    "const tags={D:'" TMR_PIVOT_TAG "'};\n"
```

</details>

**변경 판단**　GD3에서 별도 태그 문자열을 하드코딩하면 보드와 다르게 바뀔 수 있다.

**역할**　선택한 방향을 시험 태그로 바꾼다.

**연결**　start()가 선택 명령과 JSON에 사용한다.

**변경**　공통 헤더의 TMR_PIVOT_TAG를 GD3에서도 사용한다.

**교체 범위**　[air48.inc 85~86행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L85-L86) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
    "const tags={D:'" TMR_PIVOT_TAG "'};\n"
```

### 6.8　PAGE · D 안내

<details>
<summary>기존 코드 · 63~64행</summary>

```c
#if TMR_GROUND180_ENABLED
    "<p>D를 유지하는 동안 먼저 기동한 쪽의 출력을 끄고 다른 쪽만 올립니다. 한쪽만 구동할 때 차체가 이동할 수 있습니다. 두 값 확인 또는 상한에서 종료합니다. 보호 조건이 걸리면 더 일찍 끝납니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
```

</details>

**변경 판단**　기존 설명은 한 축의 PWM을 끄고 다른 축을 올리는 동작이다.

**역할**　현재 시험의 동작과 한계를 브라우저에 표시한다.

**연결**　ESP32의 PAGE 초기화 문자열이 HTTP로 전달된다.

**변경**　새 키 입력, 구간 중단과 보호 범위를 알려 준다.

**교체 범위**　[air48.inc 63~64행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L63-L64) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "<p>준비 후 D를 새로 눌러 유지하세요. 한쪽이라도 구간 진행량이 부족하면 중단합니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다. 과전류·과열 자동 차단은 없습니다.</p>\n"
#elif TMR_GROUND180_ENABLED
    "<p>D를 유지하는 동안 먼저 기동한 쪽의 출력을 끄고 다른 쪽만 올립니다. 한쪽만 구동할 때 차체가 이동할 수 있습니다. 두 값 확인 또는 상한에서 종료합니다. 보호 조건이 걸리면 더 일찍 끝납니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
```

### 6.9　PAGE · 출력값

<details>
<summary>기존 코드 · 42~43행</summary>

```c
#if TMR_GROUND180_ENABLED
    "<div class=\"row\"><strong>12 → 20% · 단계당 약 50 ms</strong><small>먼저 기동한 축은 0% 유지 · 1회</small></div>\n"
```

</details>

**변경 판단**　단계 상승 또는 PI 상한으로 오인할 수 있다.

**역할**　현재 시험의 동작과 한계를 브라우저에 표시한다.

**연결**　ESP32의 PAGE 초기화 문자열이 HTTP로 전달된다.

**변경**　고정 명령과 관찰 시간을 표시한다.

**교체 범위**　[air48.inc 42~43행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L42-L43) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "<div class=\"row\"><strong>좌 +12% · 우 −14% · 500 ms</strong><small>100 ms × 5구간 · 1회</small></div>\n"
#elif TMR_GROUND180_ENABLED
    "<div class=\"row\"><strong>12 → 20% · 단계당 약 50 ms</strong><small>먼저 기동한 축은 0% 유지 · 1회</small></div>\n"
```

### 6.10　PAGE · h1

<details>
<summary>기존 코드 · 33~34행</summary>

```c
#if TMR_GROUND180_ENABLED
    "<h1>우회전 방향 · 좌우 개별 기동 측정</h1>\n"
```

</details>

**변경 판단**　M50의 개별 측정과 판정 목적이 다르다.

**역할**　현재 시험의 동작과 한계를 브라우저에 표시한다.

**연결**　ESP32의 PAGE 초기화 문자열이 HTTP로 전달된다.

**변경**　두 축을 함께 관찰한다는 점을 표시한다.

**교체 범위**　[air48.inc 33~34행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L33-L34) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "<h1>우회전 방향 · 두 궤도 지속 확인</h1>\n"
#elif TMR_GROUND180_ENABLED
    "<h1>우회전 방향 · 좌우 개별 기동 측정</h1>\n"
```

### 6.11　PAGE · header

<details>
<summary>기존 코드 · 26~27행</summary>

```c
#if TMR_GROUND180_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 180　 /　 GD2 · M50</header>\n"
```

</details>

**변경 판단**　두 보드의 프로필을 화면에서도 대조해야 한다.

**역할**　현재 시험의 동작과 한계를 브라우저에 표시한다.

**연결**　ESP32의 PAGE 초기화 문자열이 HTTP로 전달된다.

**변경**　181과 GD3를 표시한다.

**교체 범위**　[air48.inc 26~27행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L26-L27) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 181　 /　 GD3</header>\n"
#elif TMR_GROUND180_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 180　 /　 GD2 · M50</header>\n"
```

### 6.12　PAGE · title

<details>
<summary>기존 코드 · 6~7행</summary>

```c
#if TMR_GROUND180_ENABLED
    "<title>지면 180 · M50 · 좌우 기동 듀티 측정</title>\n"
```

</details>

**변경 판단**　브라우저 탭에서 기존 시험과 구분해야 한다.

**역할**　현재 시험의 동작과 한계를 브라우저에 표시한다.

**연결**　ESP32의 PAGE 초기화 문자열이 HTTP로 전달된다.

**변경**　181 제목을 추가한다.

**교체 범위**　[air48.inc 6~7행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L6-L7) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "<title>지면 181 · 우회전 지속 확인</title>\n"
#elif TMR_GROUND180_ENABLED
    "<title>지면 180 · M50 · 좌우 기동 듀티 측정</title>\n"
```


<a id="file-7"></a>

## 7. ESP32 · K1 패널

[03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc)

### 7.1　k1Panel.update() · 표시

<details>
<summary>기존 코드 · 85~86행</summary>

```c
#if TMR_GROUND180_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD2 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
```

</details>

**변경 판단**　두 보드의 시험 버전을 혼동하기 쉽다.

**역할**　현재 시험의 동작과 한계를 브라우저에 표시한다.

**연결**　ESP32의 PAGE 초기화 문자열이 HTTP로 전달된다.

**변경**　기존 대조 결과에 GD3를 표시한다.

**교체 범위**　[k1_panel.inc 85~86행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L85-L86) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD3 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND180_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD2 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
```

### 7.2　k1Panel.update() · 대조

<details>
<summary>기존 코드 · 62~63행</summary>

```c
#if TMR_GROUND180_ENABLED
    "    if(p&&p.mode==='GND180'&&p.drive===true){\n"
```

</details>

**변경 판단**　현재 구동 모드와 보드 정보가 일치해야 한다.

**역할**　현재 시험의 동작과 한계를 브라우저에 표시한다.

**연결**　ESP32의 PAGE 초기화 문자열이 HTTP로 전달된다.

**변경**　GND181과 drive를 함께 확인한다.

**교체 범위**　[k1_panel.inc 62~63행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L62-L63) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "    if(p&&p.mode==='GND181'&&p.drive===true){\n"
#elif TMR_GROUND180_ENABLED
    "    if(p&&p.mode==='GND180'&&p.drive===true){\n"
```

### 7.3　K1 패널 · 제목

<details>
<summary>기존 코드 · 14~15행</summary>

```c
#if TMR_GROUND180_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 180</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
```

</details>

**변경 판단**　구형 시험명은 표시와 실제 기능을 혼동하게 한다.

**역할**　현재 시험의 동작과 한계를 브라우저에 표시한다.

**연결**　ESP32의 PAGE 초기화 문자열이 HTTP로 전달된다.

**변경**　관측 패널 제목에 181을 표시한다.

**교체 범위**　[k1_panel.inc 14~15행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L14-L15) 전체를 교체한다. 앞뒤 코드는 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 181</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_GROUND180_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 180</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
```


<a id="file-8"></a>

## 8. STM32 · Debug 설정

[03_Firmware/stm32_uart_mvp/.cproject](../../../03_Firmware/stm32_uart_mvp/.cproject)

### 8.1　CubeIDE · Debug · Define symbols

<details>
<summary>기존 코드 · 45행</summary>

```xml
									<listOptionValue builtIn="false" value="TMR_GROUND180_ENABLED=1"/>
```

</details>

**변경 판단**　현재 로컬 Debug는 M50을 선택한다. 180과 181을 한꺼번에 켜면 빌드가 거부된다.

**역할**　어떤 STM32 시험 경로를 컴파일할지 선택한다.

**연결**　MCU GCC Compiler의 Preprocessor가 shared/air48.h에 기호를 전달한다.

**변경**　CubeIDE의 Properties → C/C++ Build → Settings → Tool Settings → MCU GCC Compiler → Preprocessor → Define symbols에서 TMR_GROUND180_ENABLED=1 항목 하나를 TMR_GROUND181_ENABLED=1로 바꾼다. 아래 XML은 대조용이다. IDE 입력란에는 기호만 넣는다.

**교체 범위**　[.cproject 45행](../../../03_Firmware/stm32_uart_mvp/.cproject#L45) 전체를 교체한다. 해당 항목 외의 설정은 유지한다.

```xml
									<listOptionValue builtIn="false" value="TMR_GROUND181_ENABLED=1"/>
```


<a id="file-9"></a>

## 9. ESP32 · 컴파일 설정

[03_Firmware/esp32_wifi_link/main/CMakeLists.txt](../../../03_Firmware/esp32_wifi_link/main/CMakeLists.txt)

### 9.1　target_compile_definitions()

<details>
<summary>기존 코드 · 10행</summary>

```cmake
target_compile_definitions(${COMPONENT_LIB} PRIVATE TMR_GROUND180_ENABLED=1 TMR_AIR48_ENABLED=0)
```

</details>

**변경 판단**　현재 로컬 마지막 줄은 GD2를 빌드한다. 두 보드의 시험 번호가 다르면 대조되지 않는다.

**역할**　이 ESP-IDF 컴포넌트가 사용할 시험을 선택한다.

**연결**　기존 COMPONENT_LIB에 적용되어 GD3 통신과 브라우저 화면을 함께 선택한다.

**변경**　기존 한 줄을 교체한다. 줄을 추가하지 않는다. 공통 헤더의 기본값은 계속 구동 차단이다.

**교체 범위**　[CMakeLists.txt 10행](../../../03_Firmware/esp32_wifi_link/main/CMakeLists.txt#L10) 전체를 교체한다. 해당 항목 외의 설정은 유지한다.

```cmake
target_compile_definitions(${COMPONENT_LIB} PRIVATE TMR_GROUND181_ENABLED=1 TMR_AIR48_ENABLED=0)
```


<a id="file-10"></a>

## 10. 부록 · PC USB 판독

[04_PC_Serial_Control/tools/monitor_c46.py](../../../04_PC_Serial_Control/tools/monitor_c46.py)

### 10.1　Monitor.usb()

<details>
<summary>기존 코드 · 231행</summary>

```python
            elif tag == b"GND180":
```

</details>

**변경 판단**　기존 기동 측정으로 분류하면 안 된다.

**역할**　USB 줄의 종류에 맞는 판독기를 선택한다.

**연결**　raw를 fixed181()에 넘겨 해당 부팅의 ground_end에 저장한다.

**변경**　GND181을 구분하고 같은 부팅의 중복 결과를 거절한다.

**교체 범위**　[monitor_c46.py 231행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L231) 전체를 교체한다. 앞뒤 코드는 유지한다.

```python
            elif tag == b"GND181":
                require(not self.air_end and not self.ground_end, "GND181 duplicate")
                self.ground_end = fixed181(raw)
            elif tag == b"GND180":
```

### 10.2　Monitor.status()

<details>
<summary>기존 코드 · 173~175행</summary>

```python
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180") and pair["drive"] is not True:
```

</details>

**변경 판단**　기존 목록에는 181이 없다.

**역할**　상태 자료가 허용된 구동 모드에 속하는지 검사한다.

**연결**　ESP32의 pair41과 k1을 받아 유효한 상태만 저장한다.

**변경**　181을 추가하고 drive 값도 함께 검사한다.

**교체 범위**　[monitor_c46.py 173~175행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L173-L175) 전체를 교체한다. 앞뒤 코드는 유지한다.

```python
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180", "GND181"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180", "GND181") and pair["drive"] is not True:
```

### 10.3　fixed181()

<details>
<summary>기존 코드 · 55행</summary>

```python
def ramp180(raw):
```

</details>

**변경 판단**　M50의 windows는 구간 길이이고 GD3는 시작 후 누적 시각이다. 기존 판독을 그대로 적용하면 진행 속도를 잘못 계산한다.

**역할**　종료 줄을 읽어 구간별 진행량과 정지 조건을 다시 계산한다.

**연결**　Monitor.usb()가 GND181 한 줄을 넘기면 CSV와 화면에 보낼 gd_ 필드를 반환한다.

**변경**　앞 표본과의 시각 차로 속도를 판정한다. 종료 후 되돌림을 포함하는 dl·dr은 다섯 구간 합과 별개다. 중단을 일으킨 마지막 구간은 실패 증거로 보존한다.

**교체 범위**　[monitor_c46.py 55행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L55) 전체를 교체한다. 앞뒤 코드는 유지한다.

```python
def fixed181(raw):
    """Recheck the actual elapsed sample times, including the last short interval."""
    m = re.fullmatch(
        rb"GND181,base=(\d{1,10}),phase=([1-7]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
        rb"reason=([a-z_]{1,24}),dl=(-?\d{1,4}),dr=(-?\d{1,4}),"
        rb"windows=((?:\d{1,3}:-?\d{1,4}:-?\d{1,4}(?:/\d{1,3}:-?\d{1,4}:-?\d{1,4}){0,4})?)\r\n", raw)
    require(m, "GND181 format")
    base, phase, on, off, end, why, dl, dr, trace = m.groups()
    base, phase, on, off, end, dl, dr = map(int, (base, phase, on, off, end, dl, dr))
    require(base and max(base, on, off, end) <= UINT32_MAX and
            max(abs(dl), abs(dr)) < 2100, "GND181 range")
    rows = [list(map(int, w.split(b":"))) for w in trace.split(b"/") if w]
    total = elapsed(off, on)
    if why == b"done":
        require(phase == 7 and 500 <= total <= 520 and len(rows) == 5 and
                400 <= elapsed(end, off) < 3000 and abs(dl - dr) < 100, "GND181 stop")
    prev = l = r = 0
    for n, (ms, a, b) in enumerate(rows, 1):
        dt = ms - prev
        require(phase >= 5 and 60 <= dt <= 140 and abs(ms - n * 100) <= 20 and
                ms <= total and max(abs(a), abs(b)) < 4200, "GND181 interval")
        l, r, prev = l + a, r + b, ms
        require(max(abs(l), abs(r)) < 2100 and abs(l - r) < 100, "GND181 travel")
        if why == b"done" or n < len(rows):
            require(all(50 * dt <= x * 1000 < 1000 * dt for x in (a, b)), "GND181 speed")
    return dict(gd_base=base, gd_phase=phase, gd_on=on, gd_off=off, gd_end=end,
                gd_reason=why.decode(), gd_last_l_count=dl, gd_last_r_count=dr,
                gd_step_ms=100, gd_steps=len(rows), gd_windows=trace.decode(),
                gd_outcome="sustained" if why == b"done" else "fixed_abort")



def ramp180(raw):
```


<a id="file-11"></a>

## 11. 부록 · PC 모니터 표시

[04_PC_Serial_Control/tools/monitor_c46.html](../../../04_PC_Serial_Control/tools/monitor_c46.html)

### 11.1　paint() · 실시간

<details>
<summary>기존 코드 · 251행</summary>

```javascript
 else if(net&&r.mode==="GND180")badge("drive","우회전 기동 듀티 측정 · "+(r.left_pwm_permille||r.right_pwm_permille?"PWM 출력 중":"PWM 0"),"warn");
```

</details>

**변경 판단**　181도 실제 출력과 준비 상태를 구별해야 한다.

**역할**　구동 중인지 표시한다.

**연결**　Wi-Fi에서 받은 좌우 PWM을 표시한다.

**변경**　종료 기록 전에는 PWM 유무만 표시한다.

**교체 범위**　[monitor_c46.html 251행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L251) 전체를 교체한다. 앞뒤 코드는 유지한다.

```javascript
 else if(net&&r.mode==="GND181")badge("drive","지면 181 · "+(r.left_pwm_permille||r.right_pwm_permille?"PWM 출력 중":"PWM 0"),"warn");
 else if(net&&r.mode==="GND180")badge("drive","우회전 기동 듀티 측정 · "+(r.left_pwm_permille||r.right_pwm_permille?"PWM 출력 중":"PWM 0"),"warn");
```

### 11.2　paint() · 종료

<details>
<summary>기존 코드 · 243행</summary>

```javascript
 if(ok&&r.gd_outcome){
```

</details>

**변경 판단**　기존 문구는 기동 듀티가 있는 M50용이다.

**역할**　판독한 결과와 구간 수를 표시한다.

**연결**　gd_outcome과 gd_steps를 읽어 drive 칸을 갱신한다.

**변경**　181의 통과와 실패 원인을 구별한다.

**교체 범위**　[monitor_c46.html 243행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L243) 전체를 교체한다. 앞뒤 코드는 유지한다.

```javascript
 if(ok&&["sustained","fixed_abort"].includes(r.gd_outcome)){
   const pass=r.gd_outcome==="sustained";
   badge("drive",(pass?"엔코더 5구간 통과":"중단 · "+r.gd_reason)+" · "+r.gd_steps+"/5",pass?"quiet":"warn");
 }
 else if(ok&&r.gd_outcome){
```

### 11.3　paint() · trial

<details>
<summary>기존 코드 · 234행</summary>

```javascript
 const restart=net&&r.pair==="RESTART",trial=net&&["GND180","GND179","AIR048"].includes(r.mode);
```

</details>

**변경 판단**　181도 구동 가능한 시험이다.

**역할**　구동 시험에서만 쓸 대조와 정지 표시를 고른다.

**연결**　Wi-Fi mode를 받아 DISARMED와 잠금 상태의 설명에 쓴다.

**변경**　구동 모드 목록에 GND181을 더한다.

**교체 범위**　[monitor_c46.html 234행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L234) 전체를 교체한다. 앞뒤 코드는 유지한다.

```javascript
 const restart=net&&r.pair==="RESTART",trial=net&&["GND181","GND180","GND179","AIR048"].includes(r.mode);
```


<a id="file-12"></a>

## 12. 부록 · VS Code 선언 인식

[03_Firmware/tools/stm32_intellisense.py](../../../03_Firmware/tools/stm32_intellisense.py)

### 12.1　inc_contexts()

<details>
<summary>기존 코드 · 20행</summary>

```python
    pivot = gd2 or "-DTMR_GROUND179_ENABLED=1" in uart_args
```

</details>

**변경 판단**　기존에는 179와 180만 인식해 181에서 선언 오류가 표시될 수 있다.

**역할**　VS Code에서 중첩된 inc 파일의 선언을 불러온다.

**연결**　CubeIDE의 실제 Debug 매크로를 보고 ground179.inc용 문맥을 만든다.

**변경**　GD3도 ground179.inc까지 포함한다. ground180.inc는 계속 GD2에서만 사용한다.

**교체 범위**　[stm32_intellisense.py 20행](../../../03_Firmware/tools/stm32_intellisense.py#L20) 전체를 교체한다. 앞뒤 코드는 유지한다.

```python
    pivot = gd2 or "-DTMR_GROUND181_ENABLED=1" in uart_args or "-DTMR_GROUND179_ENABLED=1" in uart_args
```
