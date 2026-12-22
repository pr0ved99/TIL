# C-17 · STM32에서 K1 전단과 후단의 전압 상태 확인하기

**입력 대상은 `stm32_uart_mvp` 하나야.** [C-16 PC 판정](../../../docs/verification/51b_RevA3_K1_Voltage_State_ko.md)을 STM32의 ADC 측정 모드에 넣는 단계야. 여기에는 네가 입력할 코드가 있어. 소스 저장까지만 진행하면 돼. 배터리·USB·MDD10A B+선은 현재 분리 상태로 유지해 줘.

## 먼저 흐름을 잡자

STM32는 이미 100 ms마다 채널별로 ADC를 200번 읽어서 평균을 계산해. 이번에 추가할 함수는 **같은 평균으로 전압과 그 의미를 함께 계산**해. 예를 들어 전단 전압이 12.63 V에서 11.12 V로 떨어지면 전단 전압은 여전히 10 V를 넘지만, 함수는 큰 변화가 발생한 순간부터 기존 판정을 보류해.

| 단계 | 입력 또는 작업 | 결과 |
| --- | --- | --- |
| 기존 DMA와 `main()` | 7채널 평균을 100배한 정수 `mean_x100` 생성 | PA4가 J7 전단, PB0가 J8 후단, VREFINT가 기준 채널 |
| 새 `k1_voltage_update()` | 위 세 값과 칩 교정값, 순번, 보드 시각을 받음 | VDDA, J7, J8 전압을 µV로 환산 |
| 새 `observe()`와 `classify()` | 이번 전압과 직전 기록을 비교 | 상태와 판정 이유 |
| 기존 `main()` | 반환값을 `s_k1_voltage`에 저장 | 디버거에서 한 변수로 확인 |

USB 출력 형식은 유지해. 기존 [PC 판독기](../../../04_PC_Serial_Control/tools/export_adc_blocks.py#L34-L52)는 허용 필드가 고정되어 있어. 이 방식에서는 디버거로 상태를 확인할 수 있고 USB에는 기존 원시 기록만 남아. 함수는 K1 코일, PWM, ARM, 비상정지 신호를 제어하지 않아.

[코드 입력 순서](#steps) · [함수별 설명](#k1-c) · [저장 후 확인](#verify)

<a id="steps"></a>
## 입력 순서

기준은 로컬 커밋 `9e10ae23`의 **수정 전** 파일이야. 아래 C 코드 블록 여섯 개를 순서대로 사용해. 새 파일 두 개에는 각 블록의 전체 내용을 넣어. 기존 `main.c`는 줄 번호가 큰 곳부터 한 줄씩 해당 블록 전체로 교체해. 원래 줄을 두 번 남기지 마. 번호가 다르면 표의 원래 코드와 주변 함수가 모두 일치하는지 먼저 봐 줘.

| 순서 | 파일 | 원래 위치 |
| --- | --- | --- |
| [1](#k1-h) | `Core/Inc/k1_voltage.h` | 새 헤더 전체 |
| [2](#k1-c) | `Core/Src/k1_voltage.c` | 새 소스 전체 |
| [3](#bench-fault) | `Core/Src/main.c` | 1117행 · `(void)HAL_TIM_Base_Stop(&htim2);` |
| [4](#bench-update) | 같은 파일 | 1034행 · `static bool enc_started = false;` |
| [5](#bench-begin) | 같은 파일 | 964행 · `char line[192];` |
| [6](#bench-declare) | 같은 파일 | 82행 · `#if TMR_ADC_BENCH_ENABLED` 바로 다음이 `ADC_SLOT_PA4`가 있는 enum |

<a id="k1-h"></a>
## 1. [Core/Inc](../../stm32_uart_mvp/Core/Inc) 안에 `k1_voltage.h` 만들기

**역할**　이 헤더는 `k1_voltage_begin()`, `k1_voltage_update()`, `k1_voltage_fault()` 세 함수가 주고받을 자료를 정의해.

**연결**　`main()`이 `k1_voltage_block_t`로 이번 측정값을 전달해. `k1_voltage_monitor_t`는 지난 판정과 후보를 간직하고, `k1_voltage_report_t`는 디버거에 보여 줄 결과 한 건이야.

**변경**　측정값, 내부 기억, 외부에 보여 줄 결과를 분리해. `UINT32_MAX`는 환산할 수 없는 전압의 표시값이야. 처음부터 측정값을 0 V로 오해하는 일을 막아.

**교체 범위**　[새 파일 1행부터 끝까지](#k1-h) · 기존 원본 행 없음. CubeIDE가 자동으로 넣은 빈 헤더 틀까지 아래 코드로 교체해. 다른 헤더는 그대로 둬.

```c
#ifndef TMR_K1_VOLTAGE_H
#define TMR_K1_VOLTAGE_H

#include <stdbool.h>
#include <stdint.h>

/* RevA.3 ADC bench only. No relay, arming or drive decisions. */
typedef enum {
    K1_PENDING, K1_BOTH_LOW, K1_J7_ONLY, K1_BOTH_HIGH,
    K1_UNRESOLVED, K1_REVIEW, K1_OUT_OF_RANGE, K1_INVALID, K1_STALE
} k1_voltage_state_t;

typedef struct {
    uint32_t seq, board_ms;
    uint32_t pa4_x100, pb0_x100, vrefint_x100;
} k1_voltage_block_t;

typedef struct {
    uint32_t seq, board_ms;
    uint32_t vdda_uv, j7_uv, j8_uv;  /* UINT32_MAX if unavailable */
    k1_voltage_state_t state;
    const char *reason;
} k1_voltage_report_t;

typedef struct {
    k1_voltage_report_t last;
    k1_voltage_state_t candidate;
    bool have_time, have_block;
} k1_voltage_monitor_t;

k1_voltage_report_t k1_voltage_begin(k1_voltage_monitor_t *monitor, uint32_t ms);
k1_voltage_report_t k1_voltage_update(k1_voltage_monitor_t *monitor,
                                      const k1_voltage_block_t *block, uint16_t cal);
k1_voltage_report_t k1_voltage_fault(k1_voltage_monitor_t *monitor,
                                     uint32_t seq, uint32_t ms, const char *reason);

#endif
```

<a id="k1-c"></a>
## 2. [Core/Src](../../stm32_uart_mvp/Core/Src) 안에 `k1_voltage.c` 만들기

### 함수별로 무엇을 하는가

| 함수 | 호출 관계와 기능 |
| --- | --- |
| `round_ratio()` | `k1_voltage_update()`와 `input_uv()`가 정수 나눗셈을 맡겨. 나머지가 정확히 절반이면 짝수 쪽으로 반올림해서 PC와 맞춰. |
| `input_uv()` | `k1_voltage_update()`가 채널마다 호출해. U2가 켜져 있을 때의 명목 분압 환산 계수 7.27208을 반영해. |
| `distance_uv()` | `classify()`는 두 채널의 차이, `observe()`는 같은 채널의 시점 간 차이를 계산할 때 사용해. |
| `unavailable()` | 시작과 오류 시점에 시각·상태·이유를 남기고 세 전압을 미확인으로 표시해. |
| `k1_voltage_begin()` | `main()`이 시작 시 호출해. 첫 기록을 기다리는 상태로 만들고 시간 초과를 검사할 시작 시각을 저장해. |
| `k1_voltage_fault()` | 기존 벤치가 중단되거나 환산할 수 없을 때 이전 후보를 지워. 시간 초과는 `STALE`, 나머지는 `INVALID`로 표시해. `reason`에는 수명이 유지되는 문자열 상수를 전달해. |
| `classify()` | `observe()`에서 호출해. 한 블록의 전단과 후단 전압이 어떤 조합인지 골라. 직전 확정 상태를 유지할 때만 낮은 전압의 경계를 넓혀. |
| `observe()` | 순번과 시각을 검사한 뒤 `classify()`의 후보를 비교해. 같은 후보 2건이 안정되면 확정하고, 중간값이나 오류에서는 즉시 기존 판정을 거둬. |
| `k1_voltage_update()` | `main()`이 블록마다 호출해. 기준값·범위를 검사하고 전압 환산과 상태 판정을 실행한 뒤 다음 비교에 쓸 기록을 갱신해. |

**역할**　이 파일은 전압을 계산하고 입력이 안정됐는지 판단하는 모듈이야. 하드웨어를 직접 읽지 않으므로 PC에서도 같은 C 코드를 실행할 수 있어.

**연결**　헤더에서 선언한 세 함수만 `main()`이 사용해. 나머지 여섯 함수는 이 파일 안에서만 호출해.

**변경**　부동소수점 계산 없이 채널별 평균에서 곧바로 전압을 구해. 입력 전압 식의 `33`은 기준 전압 3,300,000 µV를 분압 계수의 분모 100,000으로 나눈 값이야. 중간 곱이 32비트를 넘으므로 처음부터 `ULL`로 계산해. 변화량 100 mV는 두 채널이 동시에 높은지 볼 때와 시간에 따른 변화를 볼 때 각각 따로 검사해.

**교체 범위**　[새 파일 1행부터 끝까지](#k1-c) · 기존 원본 행 없음. 자동으로 만들어진 빈 소스 틀까지 아래 코드로 교체해. `main.c`에는 이 블록을 붙이지 마.

```c
#include "k1_voltage.h"
#include <string.h>

/* C-16 observation thresholds in microvolts. */
enum {
    LOW_ENTER_UV = 50000, LOW_EXIT_UV = 60000,
    HIGH_ENTER_UV = 10000000, INPUT_MAX_UV = 16000000,
    MAX_PAIR_GAP_UV = 100000, MAX_STEP_UV = 100000,
    PERIOD_MS = 100, TIMEOUT_MS = 300
};

/* Round to nearest, ties to even, matching the six-place PC export. */
static uint64_t round_ratio(uint64_t n, uint32_t d)
{
    uint64_t q = n / d;
    uint32_t twice = 2U * (uint32_t)(n % d);
    return q + (twice > d || (twice == d && (q & 1U)));
}

static uint32_t input_uv(uint32_t counts, uint16_t cal, uint32_t ref)
{
    /* 3300000 uV times nominal divider gain 7.27208, with x100 cancelling. */
    return (uint32_t)round_ratio(33ULL * cal * 727208U * counts, 4095U * ref);
}

static uint32_t distance_uv(uint32_t a, uint32_t b)
{
    return a > b ? a - b : b - a;
}

static k1_voltage_report_t unavailable(uint32_t seq, uint32_t ms,
                                       k1_voltage_state_t state, const char *why)
{
    return (k1_voltage_report_t){
        .seq = seq, .board_ms = ms, .state = state, .reason = why,
        .vdda_uv = UINT32_MAX, .j7_uv = UINT32_MAX, .j8_uv = UINT32_MAX
    };
}

k1_voltage_report_t k1_voltage_begin(k1_voltage_monitor_t *m, uint32_t ms)
{
    *m = (k1_voltage_monitor_t){ .have_time = true };
    m->last = unavailable(0U, ms, K1_PENDING, "no_block");
    return m->last;
}

k1_voltage_report_t k1_voltage_fault(k1_voltage_monitor_t *m, uint32_t seq,
                                     uint32_t ms, const char *reason)
{
    /* The bench supplies a persistent reason string, including HAL errors. */
    *m = (k1_voltage_monitor_t){0};
    k1_voltage_state_t state = strcmp(reason, "block_timeout") == 0
                                ? K1_STALE : K1_INVALID;
    m->last = unavailable(seq, ms, state, reason);
    return m->last;
}

static k1_voltage_state_t classify(uint32_t up, uint32_t down,
                                    k1_voltage_state_t last, const char **reason)
{
    uint32_t both_low = last == K1_BOTH_LOW ? LOW_EXIT_UV : LOW_ENTER_UV;
    uint32_t down_low = last == K1_J7_ONLY ? LOW_EXIT_UV : LOW_ENTER_UV;
    if (up > INPUT_MAX_UV || down > INPUT_MAX_UV) {
        *reason = "input_range";
        return K1_OUT_OF_RANGE;
    }
    if (up <= both_low && down <= both_low) {
        *reason = "BOTH_LOW";
        return K1_BOTH_LOW;
    }
    if (up >= HIGH_ENTER_UV && down <= down_low) {
        *reason = "J7_ONLY";
        return K1_J7_ONLY;
    }
    if (up <= LOW_ENTER_UV && down >= HIGH_ENTER_UV) {
        *reason = "j8_only";
        return K1_REVIEW;
    }
    if (up >= HIGH_ENTER_UV && down >= HIGH_ENTER_UV) {
        if (distance_uv(up, down) > MAX_PAIR_GAP_UV) {
            *reason = "pair_gap";
            return K1_REVIEW;
        }
        *reason = "BOTH_HIGH";
        return K1_BOTH_HIGH;
    }
    *reason = "intermediate";
    return K1_UNRESOLVED;
}

static void observe(k1_voltage_monitor_t *m, k1_voltage_report_t *r)
{
    k1_voltage_state_t old = m->candidate;
    m->candidate = K1_PENDING;
    if (m->have_time) {
        uint32_t dt = r->board_ms - m->last.board_ms;
        if (dt >= TIMEOUT_MS && dt < 0x80000000U) {
            r->state = K1_STALE;
            r->reason = "block_timeout";
            return;
        }
        if (dt >= 0x80000000U || (m->have_block &&
            (r->seq - m->last.seq != 1U || dt != PERIOD_MS))) {
            r->state = K1_INVALID;
            r->reason = "discontinuity";
            return;
        }
    }

    k1_voltage_state_t next = classify(r->j7_uv, r->j8_uv, m->last.state, &r->reason);
    if (next != K1_BOTH_LOW && next != K1_J7_ONLY && next != K1_BOTH_HIGH) {
        r->state = next;
        return;
    }
    m->candidate = next;
    r->state = K1_PENDING;
    if (old != next) {
        return;
    }
    if (distance_uv(r->j7_uv, m->last.j7_uv) > MAX_STEP_UV ||
        distance_uv(r->j8_uv, m->last.j8_uv) > MAX_STEP_UV) {
        r->reason = "voltage_step";
        return;
    }
    r->state = next;
    r->reason = "";
}

k1_voltage_report_t k1_voltage_update(k1_voltage_monitor_t *m,
                                      const k1_voltage_block_t *b, uint16_t cal)
{
    uint32_t ref = b->vrefint_x100;
    if (ref == 0U) {
        return k1_voltage_fault(m, b->seq, b->board_ms, "zero_vrefint");
    }
    if (cal == 0U || cal > 4095U || ref > 409500U ||
        b->pa4_x100 > 409500U || b->pb0_x100 > 409500U) {
        return k1_voltage_fault(m, b->seq, b->board_ms, "adc_range");
    }
    uint64_t vdda = round_ratio(330000000ULL * cal, ref);
    if (vdda < 3200000U || vdda > 3400000U) {
        return k1_voltage_fault(m, b->seq, b->board_ms, "reference_range");
    }
    k1_voltage_report_t r = {
        .seq = b->seq, .board_ms = b->board_ms, .vdda_uv = (uint32_t)vdda,
        .j7_uv = input_uv(b->pa4_x100, cal, ref),
        .j8_uv = input_uv(b->pb0_x100, cal, ref)
    };
    observe(m, &r);
    m->have_time = true;
    m->have_block = true;
    m->last = r;
    return r;
}
```

<a id="bench-fault"></a>
## 3. [main.c 1117행](../../stm32_uart_mvp/Core/Src/main.c#L1117-L1117) · `main()`의 ADC 오류 처리

**역할**　`main()`은 측정을 시작하고 각 블록을 처리하다가 오류가 나면 타이머와 DMA를 멈추고 사유를 전송해.

**연결**　ADC·DMA·엔코더·UART 오류 등으로 루프를 빠져나올 때 `fault`에 원래 사유가 들어 있어. `k1_voltage_fault()`가 그 사유를 디버거용 결과에 남겨.

**변경**　갱신이 중단된 뒤 이전 전압이 계속 정상처럼 보이지 않도록 결과를 무효로 만들어. 기존 300 ms 시간 초과와 `Error_Handler()` 경로는 유지해.

**교체 범위**　수정 전 [1117~1117행](../../stm32_uart_mvp/Core/Src/main.c#L1117-L1117) 한 줄 전체. 바로 아래 `HAL_ADC_Stop_DMA`부터 그대로 둬.

```c
  s_k1_voltage = k1_voltage_fault(&k1_monitor, s_adc_dma_completed_blocks,
                                  HAL_GetTick(), fault);
  (void)HAL_TIM_Base_Stop(&htim2);
```

<a id="bench-update"></a>
## 4. [main.c 1034행](../../stm32_uart_mvp/Core/Src/main.c#L1034-L1034) · `main()`의 평균 계산 직후

**역할**　`main()`은 완료된 DMA 버퍼 절반에서 각 채널 200개를 평균 내고 엔코더와 ADC 기록을 전송해.

**연결**　`mean_x100`에서 PA4, PB0, VREFINT를 이름으로 골라 `k1_voltage_update()`에 전달해. 반환값을 디버거용 `s_k1_voltage`에 써.

**변경**　블록 한 건당 한 번만 계산해. `block`과 `now_ms`를 그대로 사용하므로 같은 `ADC_BLOCK` 줄과 짝지어 볼 수 있어. 원래 엔코더 시작 변수는 블록 끝에 있어.

**교체 범위**　수정 전 [1034~1034행](../../stm32_uart_mvp/Core/Src/main.c#L1034-L1034) 한 줄 전체. 위의 평균 계산 반복문과 아래 `if (!enc_started)`는 그대로 둬.

```c
    const k1_voltage_block_t k1_block = {
        .seq = block, .board_ms = now_ms,
        .pa4_x100 = mean_x100[ADC_SLOT_PA4],
        .pb0_x100 = mean_x100[ADC_SLOT_PB0],
        .vrefint_x100 = mean_x100[ADC_SLOT_VREFINT]
    };
    s_k1_voltage = k1_voltage_update(&k1_monitor, &k1_block, k1_cal);

    static bool enc_started = false;
```

<a id="bench-begin"></a>
## 5. [main.c 964행](../../stm32_uart_mvp/Core/Src/main.c#L964-L964) · `main()`의 ADC 시작 준비

**역할**　`main()`은 ADC와 타이머를 시작하기 전에 루프에서 계속 사용할 변수를 준비해.

**연결**　`last_ms`는 관측을 시작한 시각이야. [기존 ST 헤더의 교정값 주소](../../stm32_uart_mvp/Drivers/STM32F4xx_HAL_Driver/Inc/stm32f4xx_ll_adc.h#L258-L259)에서 읽은 `k1_cal`과 `k1_monitor`는 4번의 입력으로 쓰여.

**변경**　교정값을 한 번 읽고 첫 판정을 대기로 초기화해. 1호에서 읽었던 1508을 고정하지 않아. 이 코드는 반복문 밖에 있어야 지난 블록을 기억해.

**교체 범위**　수정 전 [964~964행](../../stm32_uart_mvp/Core/Src/main.c#L964-L964) 한 줄 전체. 위 `const char *fault = NULL;`과 아래 `HAL_ADC_Start_DMA` 조건은 그대로 둬.

```c
  char line[192];
  k1_voltage_monitor_t k1_monitor;
  const uint16_t k1_cal = *VREFINT_CAL_ADDR;
  s_k1_voltage = k1_voltage_begin(&k1_monitor, last_ms);
```

<a id="bench-declare"></a>
## 6. [main.c 82행](../../stm32_uart_mvp/Core/Src/main.c#L82-L82) · `main()`이 사용하는 파일 내부 선언

**역할**　이 선언부는 ADC 벤치에서 사용하는 채널 순서와 버퍼를 정의해. 이번에는 마지막 진단 결과도 보관해.

**연결**　`main()`의 시작·갱신·오류 처리 세 곳에서 `s_k1_voltage`를 갱신해. 디버거는 이 변수를 읽어. HAL 콜백은 기존대로 DMA 완료 횟수만 올려.

**변경**　두 헤더와 결과 변수는 ADC 벤치 조건 안에 둬. ST 교정 전압과 환산식의 전제가 다른 경우 컴파일 단계에서 알려 줘. `volatile`은 디버거에서 읽을 값을 남기기 위한 것이며 구조체 전체의 동시 갱신을 보장하지 않아.

**교체 범위**　수정 전 [82~82행](../../stm32_uart_mvp/Core/Src/main.c#L82-L82) 한 줄 전체. 83행 `enum {`부터 기존 `#endif`까지 유지해. 44행의 모드 설정도 그대로 둬.

```c
#if TMR_ADC_BENCH_ENABLED
#include "stm32f4xx_ll_adc.h"
#include "k1_voltage.h"

_Static_assert(VREFINT_CAL_VREF == 3300UL, "Check K1 VREFINT calibration voltage");
static volatile k1_voltage_report_t s_k1_voltage;
```

<a id="verify"></a>
## 입력이 끝나면

세 파일을 저장하면 돼. **이 단계에서는 빌드·다운로드·통전까지 진행할 필요 없어.** 저장된 세 파일을 읽어서 PC에서 다시 대조할 수 있어. [PC 검사 코드](test_c17.py)는 임시 폴더에서만 실행 파일을 만들어.

| 확인 항목 | 통과 기준 |
| --- | --- |
| 저장 기록 재생 | 11,618건의 순번·시각·세 전압·상태·이유가 C-16과 전부 일치 |
| 예외 처리 | 잘못된 기준전압과 시간 초과가 기존 전압을 지우고, 누락이나 불연속 이후에는 정상 후보를 다시 두 번 확인 |
| 통신 유지 | 기존 `ENC`, `ADC_BLOCK`, `TEMP_AVG` 형식 및 벤치 오류 종료 흐름 유지 |
| 후속 보드 검증 | 사용자가 실제 빌드하고, 보드에서 계산 시간·블록 누락 여부와 디버거 결과를 대조해야 함 |

### 나중에 디버거에서 읽을 값

- `s_k1_voltage.seq`와 `board_ms`는 ADC 순번과 보드 시각이야. 급변 중에는 디버거가 한 번에 여러 필드를 읽는 사이 값이 바뀔 수 있어. 순번과 시각이 일치하는 기록을 대조해.
- `j7_uv`는 전단, `j8_uv`는 후단이야. 12,600,000은 12.60 V야. `UINT32_MAX`가 보이면 해당 전압은 미확인이야.
- `K1_BOTH_LOW`, `K1_J7_ONLY`, `K1_BOTH_HIGH`는 두 전압의 조합을 나타내. 진입 기준은 낮음 50 mV 이하, 높음 10 V 이상이고 같은 저전압 상태는 60 mV까지 유지해. 두 채널이 모두 높으면 두 값의 차이가 100 mV 이하여야 해.
- `K1_PENDING`은 추가 표본 대기, `K1_UNRESOLVED`는 중간 전압, `K1_REVIEW`는 후단만 높거나 두 높은 값의 차이가 큰 경우야. `K1_OUT_OF_RANGE`에서는 16 V를 넘은 값도 보존해.
- `K1_INVALID`와 `K1_STALE`이면 `reason`을 함께 봐. 시각 간격이 100 ms에서 벗어나면 이번 비교에서는 보수적으로 판정을 보류해. 실제 블록 누락 여부는 순번과 기존 벤치 오류로 확인해. `block_timeout`은 300 ms 이상 갱신이 끊긴 경우야.
- 판정 조건은 C-16의 무부하 관측용 후보야. 낮은 전압은 감지선 단선에서도 나타날 수 있어. 접점 개방, 비상정지 응답, 모터 구동 허용을 판정하는 데 사용하지 않아.

## PC 사전 검사 결과

2026-12-22에 위 코드 블록 6개를 임시 폴더에서 검사했어. 저장된 ADC 11,618건 모두에서 C-16과 순번, 보드 시각, VDDA·J7·J8 환산값, 상태와 사유가 일치했어. 모의 ADC 루프 두 번에 각각 정상 블록 10개를 넣고 시간 초과와 블록 누락을 따로 발생시켰어. 두 경우 모두 전압 표시를 무효화하고 기존 USB 출력과 오류 종료 흐름을 유지했어.

C-17 검사 7건과 기존 PC 검사 34건이 통과했어. STM32 실제 실행 시간과 UART 지연은 보드에서 확인해야 해. 아래 명령은 프로젝트 루트에서 PC 검사를 재현할 때 사용해. 실제 `main.c`에 `s_k1_voltage`가 있으면 저장한 세 파일을 사용하고, 아직 반영 전이면 문서의 여섯 블록을 임시 폴더에만 적용해.

```bash
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/k1_voltage_c17/test_c17.py 04_PC_Serial_Control/tests
```
