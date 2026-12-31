# GND180 Z50 · 먼저 기동한 축의 출력 종료

[두 번째 실측](../../../assets/logs/sensor_design/2026-12-28_sensor_link_180/carpet_D_02/README.md)에서 왼쪽 13%를 유지하다가 편차가 100에 도달해 오른쪽 18% 도중 끝났다. 이번 변경은 먼저 통과한 쪽을 0%로 내린다. 미확인 쪽만 최대 20%까지 올리며, 기존 좌우 차이 100카운트와 출력 기한 500 ms를 유지한다. 예를 들어 P23은 왼쪽이 2단계에서 통과해 현재 0%, 오른쪽이 3단계에서 −14%라는 뜻이다. P는 실제로 검산 문자까지 네 글자다.

| 조건 | Z50의 처리 |
|---|---|
| 양쪽 모두 아직 미통과 | 다음 단계에서 두 축을 1%p씩 올림 |
| 한쪽만 통과 | 다음 단계부터 통과한 쪽의 PWM을 0으로 유지하고 나머지만 올림 |
| 두 축의 첫 통과값 확보 또는 9단계 완료 | 양쪽 PWM 0, 정숙과 정지 회신 확인. 통과한 적 없는 축은 미확인 |
| 구동 중 S0·통신·전압·센서 이상, 역방향·과속·편차·기한 초과 | 양쪽 출력 종료. 20% 이전에도 중단 가능 |

전환 후 한쪽만 구동하면 부하가 달라진다. 측정값은 해당 순서에서 각 축이 기준을 처음 통과한 듀티다. 지면에서의 동시 기동이나 지속 우회전은 별도로 판단한다. 먼저 꺼진 축이 상대 축 구동 중에 되밀리면 기존 역방향 보호가 작동할 수 있다. 과전류·과열 자동 차단은 없다.

## 읽는 순서

이전 소스 `87e93548`과 반영본 `51ad0d4d`를 비교한다. 같은 파일은 원래 행 번호가 큰 범위부터 배치했다. [전체 코드와 판정 조건](README.md) · [사용자 빌드 및 USB 설치 자료](../../../assets/logs/sensor_design/2026-12-28_sensor_link_180/usb_Z50/README.md). 아래 내용은 이미 반영돼 재입력할 필요가 없다.

[Cytron MDD10A V2.0 설명서 인쇄 10쪽, PDF 10쪽 §6.1 항목 1](https://cdn.robotshop.com/media/c/cyt/rb-cyt-153/pdf/rb-cyt-153_-_mdd10a_users_manual_v2.0_-_2017-06.pdf#page=10)은 Sign-Magnitude 방식의 PWM과 DIR 역할을 설명한다. 실제 방향과 0 명령 처리는 [프로젝트 모터 출력 코드](../../stm32_uart_mvp/Core/Src/motor_output.c)를 기준으로 했다.

## 1. air48.h · 모드 선택과 g180_action

**기존 코드**　[shared/air48.h 12~73행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/shared/air48.h#L12-L73)

<details>
<summary>변경 전 코드 보기</summary>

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
#define TMR_PIVOT_TAG "G180D120200050"
enum { G180_STEP = 10, G180_CAP = 200, G180_HALF_MS = 25, G180_MIN = 5,
       G180_LEVELS = 9, G180_LIMIT_MS = 500, G180_LEVEL_MS = 2 * G180_HALF_MS };
_Static_assert(sizeof(TMR_PIVOT_TAG) == 15 && G179_START + (G180_LEVELS - 1) * G180_STEP == G180_CAP &&
               G180_LEVELS <= 9 && G180_LEVEL_MS * G180_LEVELS < G180_LIMIT_MS, "GD2 ramp");

/* P = active, Z = last levels after zero, R = first qualifying levels.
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

</details>

**변경 판단**　같은 길이와 듀티 표를 재사용해도 축별 출력 규칙이 달라졌다. 기존 고정 듀티 설치판의 선택 요청을 거절해야 한다.

### 교체 코드 · 반영본

**역할**　빌드할 때 두 보드가 사용할 명령 이름과 고정 조건을 정한다.

**연결**　브라우저의 선택, UART 쌍 확인, STM32 응답 생성과 ESP32 검산이 같은 정의를 읽는다.

**변경**　태그 G180D120200Z50이 0% 전환 규칙을 구분한다. P와 Z는 마지막으로 출력했던 단계 번호를 보관하고 R은 통과 단계나 0을 담는다.

**교체 범위**　기존 12~73행 전체를 [반영본 12~74행](../../shared/air48.h#L12-L74)으로 교체하고 나머지 코드를 유지한다.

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

## 2. ground180.inc · g180_begin · g180_duty · g180_can_write · g180_moving · g180_observe · g180_levels · g180_log

**기존 코드**　[stm32_uart_mvp/Core/Src/ground180.inc 1~110행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground180.inc#L1-L110)

<details>
<summary>변경 전 코드 보기</summary>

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

/* Never issue a queued increase after a fault, stale count or incomplete RX. */
static bool g180_can_write(uint32_t at, int left, int right)
{
    const int request[2] = {left, right};
    if (dry44.index <= g180.keep || at - g179.pending_ms > 5U || at - air48.on >= G180_LIMIT_MS ||
        g179.updates >= G180_LEVELS - 1U || g180.halves != (g179.updates + 1U) * 2U)
        return false;
    for (unsigned i = 0; i < 2; ++i) {
        int expected = g179.axis[i].applied + (g180.hit[i] ? 0 : G180_STEP);
        if (request[i] != expected || expected < G179_START || expected > G180_CAP)
            return false;
    }
    return !g180.hit[0] || !g180.hit[1];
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
        if (g180.hit[i] && !count) return "stalled";
        g180.counts[n][i] = (unsigned char)count;
        g180.anchor[i] = g179.axis[i].progress;
    }
    g180.dt[n] = (unsigned char)dt;
    g180.anchor_ms = sample;
    ++g180.halves;
    if (!(n & 1U)) return NULL;

    unsigned level = g179.updates + 1U;
    for (unsigned i = 0; i < 2; ++i) {
        if (g180_moving(n - 1U, i) && g180_moving(n, i)) {
            if (!g180.hit[i]) g180.hit[i] = level;
        } else if (g180.hit[i]) return "lost_motion";
    }
    if ((g180.hit[0] && g180.hit[1]) || level == G180_LEVELS) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
        return NULL;
    }
    for (unsigned i = 0; i < 2; ++i)
        g179.axis[i].next = g179.axis[i].applied + (g180.hit[i] ? 0 : G180_STEP);
    g179.pending_ms = sample;
    g179.pending = true;
    return NULL;
}

/* Report the checked pair on KEEP even between two 100 ms TEL frames.
 * After power-off the pair is historical, not an instruction to reapply it. */
static const char *g180_levels(char kind)
{
    const unsigned l = 1U + (unsigned)(g179.axis[0].applied - G179_START) / G180_STEP;
    const unsigned r = 1U + (unsigned)(g179.axis[1].applied - G179_START) / G180_STEP;
    g180_action(g180.offer, kind, l, r);
    return g180.offer;
}

/* Emit only after stop. Each triple is elapsed ms, left counts, right counts. */
static int g180_log(char *dst, unsigned size)
{
    int used = snprintf(dst, size,
        "GND180,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "step_ms=50,steps=%u,l=%u,r=%u,dl=%lu,dr=%lu,windows=",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        g179.axis[0].applied ? g179.updates + 1U : 0U, g180.hit[0], g180.hit[1],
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

</details>

**변경 판단**　이전에는 먼저 통과한 축의 듀티를 계속 인가해 편차가 누적됐다. 의도해서 끈 축에서 진행량이 0인 구간은 정상이다. 출력을 끈 뒤에도 속력·편차·방향을 감시하고, 먼저 통과한 단계를 보존한다.

### 교체 코드 · 반영본

**역할**　매 단계의 시작 시각과 진행량, 첫 통과 단계, 다음 출력과 종료 근거를 관리한다.

**연결**　air48_start가 기준을 저장하고 쓰기를 검사한다. g179_observe가 새 표본을 전달하고 air48_log가 종료 후 기록을 꺼낸다.

**변경**　g180_duty가 통과한 쪽을 다음 단계부터 0으로 정한다. 남은 축만 올린다. PWM을 끈 축도 진행량을 계속 기록하며 처음 통과한 값을 유지한다. USB에 cut=1과 최대 열여덟 구간을 남긴다.

**교체 범위**　기존 1~110행 전체를 [반영본 1~125행](../../stm32_uart_mvp/Core/Src/ground180.inc#L1-L125)으로 교체하고 나머지 코드를 유지한다.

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

## 3. air48.inc · g180_start_ready · air48_start

**기존 코드**　[stm32_uart_mvp/Core/Src/air48.inc 292~408행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L292-L408)

<details>
<summary>변경 전 코드 보기</summary>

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
        if (motor_output_set_signed(l, -r) != HAL_OK || ring_buffer_available(&s_rx_rb)) {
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

</details>

**변경 판단**　기존 motor_output_set_signed는 오른쪽 0을 정방향으로 분류한다. 우회전 중 DIR이 바뀌면 두 채널 모두 정지 대기를 거치므로, 검증한 0~200‰ 값과 기존 방향 두 개를 motor_output_set_raw에 함께 전달한다.

### 교체 코드 · 반영본

**역할**　수신 큐를 처리한 주 루프에서 처음 또는 다음 좌우 출력을 함께 쓴다.

**연결**　정지와 통신을 air48_guard로 다시 점검하고 motor_output_set_signed에 부호를 붙여 전달한다.

**변경**　첫 PWM 전에는 400~419 ms 범위에서 UART 준비를 확인한다. 이후 새 KEEP과 5 ms 기한을 확인하고 두 방향 핀을 RESET으로 유지한 채 비교값만 갱신한다. 오른쪽을 0으로 설정할 때 방향 변경 대기로 왼쪽까지 끊는 일을 피한다.

**교체 범위**　기존 292~408행 전체를 [반영본 292~416행](https://github.com/pr0ved99/TIL/blob/51ad0d4d2e1efff027c7a3bf5b92464aa2173c81/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L292-L416)으로 교체하고 나머지 코드를 유지한다.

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

## 4. bench_web.inc · pv_snapshot · 상태 분리

**기존 코드**　[esp32_wifi_link/main/bench/bench_web.inc 190~215행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L190-L215)

<details>
<summary>변경 전 코드 보기</summary>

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
        ",\"gd2\":true"
#elif TMR_GROUND179_ENABLED
        ",\"gd1\":true"
#endif
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32 ",\"rc\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,(unsigned)preview_owner.plan.target,phase,
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
```

</details>

**변경 판단**　gd2만으로는 이전 탭과 현재 탭을 구분할 수 없다. 새 화면이 구형 상태를 받아 준비하지 않도록 한다.

### 교체 코드 · 반영본

**역할**　화면에 보낼 시험 상태와 시험 종류를 결정한다.

**연결**　통신 종료와 정지 증거를 확인한 뒤 브라우저가 상태에 맞는 문구를 표시한다.

**변경**　Z50 화면은 gd2z 표시를 요구한다. 기동을 확인하지 못한 축이 있으면 LINK_LIMIT으로 구분한다.

**교체 범위**　기존 190~215행 전체를 [반영본 190~215행](../../esp32_wifi_link/main/bench/bench_web.inc#L190-L215)으로 교체하고 나머지 코드를 유지한다.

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

## 5. link44.inc · link44_tel_locked

**기존 코드**　[esp32_wifi_link/main/bench/link44.inc 424~451행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L424-L451)

<details>
<summary>변경 전 코드 보기</summary>

```c
#if TMR_DRIVE_LINK_ENABLED
#if TMR_PIVOT_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
#if TMR_GROUND180_ENABLED
        link44.tel_level[0] = (unsigned)(t->left_pwm - G179_START) / G180_STEP + 1U;
        link44.tel_level[1] = (unsigned)(-t->right_pwm - G179_START) / G180_STEP + 1U;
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

</details>

**변경 판단**　0에서 120을 뺀 뒤 부호 없는 수로 바꾸면 잘못된 단계가 된다. 꺼진 쪽은 별도 표시한다.

### 교체 코드 · 반영본

**역할**　유효한 텔레메트리를 받아 출력 이력과 정지 여부를 갱신한다.

**연결**　air48_telemetry_locked를 통과한 TEL에서 다음 대조의 기준을 만든다.

**변경**　PWM이 있는 쪽만 1~9단계로 환산한다. 0%로 내려간 쪽은 tel_cut에 기록해 재출력을 검출한다. 양쪽 0은 정지 관찰로 분리한다.

**교체 범위**　기존 424~451행 전체를 [반영본 456~487행](../../esp32_wifi_link/main/bench/link44.inc#L456-L487)으로 교체하고 나머지 코드를 유지한다.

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

## 6. link44.inc · link44_reply_locked

**기존 코드**　[esp32_wifi_link/main/bench/link44.inc 288~367행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L288-L367)

<details>
<summary>변경 전 코드 보기</summary>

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

</details>

**변경 판단**　UART는 대기 중인 TEL보다 회신을 먼저 보낸다. 전환 전의 두 축 출력 표본이 전환 뒤에 도착할 수 있다.

### 교체 코드 · 반영본

**역할**　기동 번호, 세션, 순번, 시각과 회신 전체를 검사하고 다음 교환으로 이동한다.

**연결**　UART 회신에서 측정값을 검산하고 DP_STOP으로 넘어가면 별도 DISARM을 보낸다.

**변경**　첫 좌우 단계 분리 회신의 시각 split_tick을 저장한다. P·Z의 마지막 인가 단계와 R의 통과 단계를 대조하고 정숙 400 ms 및 정지 표본을 확인한 후 DONE을 받는다.

**교체 범위**　기존 288~367행 전체를 [반영본 318~399행](../../esp32_wifi_link/main/bench/link44.inc#L318-L399)으로 교체하고 나머지 코드를 유지한다.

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

## 7. link44.inc · link44_begin_locked

**기존 코드**　[esp32_wifi_link/main/bench/link44.inc 203~218행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L203-L218)

<details>
<summary>변경 전 코드 보기</summary>

```c
#if TMR_DRIVE_LINK_ENABLED
    link44.coasting = false;
#if TMR_PIVOT_ENABLED
#if TMR_GROUND180_ENABLED
    link44.level[0] = link44.level[1] = 0;
    link44.tel_level[0] = link44.tel_level[1] = 0;
    link44.ramp_ended = false;
    link44.last_pwm_tick = link44.zero_tick = 0;
#else
    link44.regulating = false;
#endif
    link44.seen_l = link44.seen_r = 0;
#else
    link44.peak = 0;
#endif
#endif
```

</details>

**변경 판단**　새 시험에 이전 시험의 차단 이력과 시각을 가져오면 첫 단계에서 잘못 거부할 수 있다.

### 교체 코드 · 반영본

**역할**　선택 요청에 기동 번호와 세션을 묶고 직전 정지 표본을 기준으로 잡는다.

**연결**　첫 선택 직전에 실행해 다음 TEL 및 회신 대조의 기준을 만든다.

**변경**　새 선택 때만 단계와 tel_cut, split_tick, 마지막 PWM 및 종료 시각을 초기화한다.

**교체 범위**　기존 203~218행 전체를 [반영본 232~248행](../../esp32_wifi_link/main/bench/link44.inc#L232-L248)으로 교체하고 나머지 코드를 유지한다.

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

## 8. link44.inc · g180_pwm_allowed · g180_pair_allowed · g180_reply_locked · air48_telemetry_locked

**기존 코드**　[esp32_wifi_link/main/bench/link44.inc 26~135행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L26-L135)

<details>
<summary>변경 전 코드 보기</summary>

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
            t->left_pwm > 0 && t->right_pwm < 0 && t->right_pwm >= -G180_CAP &&
            g180_pwm_allowed((unsigned)t->left_pwm, link44.tel_level[0], link44.level[0], dt) &&
            g180_pwm_allowed((unsigned)-t->right_pwm, link44.tel_level[1], link44.level[1], dt);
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

</details>

**변경 판단**　기존 검사는 두 PWM이 모두 있어야 통과했다. 이번에는 한쪽만 0이 되는 전환을 시간과 진행량으로 제한하고, P/Z가 이전 인가 단계와 일치하는지 다시 확인한다.

### 교체 코드 · 반영본

**역할**　단계와 경과 시간, 한쪽 출력 종료, 회신 문자와 순서, 이동 방향·속력·진행량과 정지 전환을 검사한다.

**연결**　link44_valid_locked와 link44_reply_locked가 현재 TEL, 세션 및 회신을 대조한다.

**변경**　같은 듀티로 시작한다. 한쪽만 0이면 그 축의 누계가 10 이상이고 상대 축이 더 높은 단계여야 한다. 이후 먼저 끈 축에 재출력을 허용하지 않는다. 분리 회신보다 앞선 시각의 기존 TEL은 시간과 공통 단계로 구분한다.

**교체 범위**　기존 26~135행 전체를 [반영본 26~164행](../../esp32_wifi_link/main/bench/link44.inc#L26-L164)으로 교체하고 나머지 코드를 유지한다.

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

## 9. link44.inc · link44 상태

**기존 코드**　[esp32_wifi_link/main/bench/link44.inc 4~24행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L4-L24)

<details>
<summary>변경 전 코드 보기</summary>

```c
static struct {
    link44_id_t id;
    uint32_t selection;
    int64_t left, right;
#if TMR_DRIVE_LINK_ENABLED
    bool coasting;
#if TMR_PIVOT_ENABLED
#if TMR_GROUND180_ENABLED
    unsigned level[2], tel_level[2];
    bool ramp_ended;
    uint32_t last_pwm_tick, zero_tick;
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

</details>

**변경 판단**　회신상 마지막 단계와 실시간 PWM이 다를 수 있어 먼저 꺼진 축과 전환 시각을 별도로 보관한다.

### 교체 코드 · 반영본

**역할**　ESP32가 세션별로 관찰한 상태를 보관한다.

**연결**　UART 소유자만 갱신하고 다음 표본·결과 검사에서 읽는다.

**변경**　회신과 TEL의 단계 이력, 먼저 끈 축, 단계 분리 시각과 출력 종료 시각을 보관한다.

**교체 범위**　기존 4~24행 전체를 [반영본 4~24행](../../esp32_wifi_link/main/bench/link44.inc#L4-L24)으로 교체하고 나머지 코드를 유지한다.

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

## 10. air48.inc · ws.onmessage

**기존 코드**　[esp32_wifi_link/main/ui/air48.inc 200~276행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L200-L276)

<details>
<summary>변경 전 코드 보기</summary>

```c
    "ws.onmessage=e=>{\n"
    "  let x;\n"
    "  try{x=JSON.parse(e.data)}catch{return lost()}\n"
    "  if(!x||typeof x!=='object')return lost();\n"
    "  if(x.source==='STM_UART'||x.source==='ESP_ONLY'){k1Panel.update(x);return}\n"
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
#if TMR_GROUND180_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd2!==true||x.gd1===true))return lost();\n"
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
    "      return finish((x.phase==='LINK_OK'?'기동 확인':'상한 도달')+' · 좌 '+fmt(duty[0])+' / 우 '+fmt(duty[1])+' · 정지 확인');\n"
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

</details>

**변경 판단**　이전 화면은 개별 기동과 양쪽 동시 회전의 차이를 드러내지 못했다. 구버전 화면에서 잘못된 기록을 남기지 않게 한다.

### 교체 코드 · 반영본

**역할**　상태와 ACK를 수신해 세션, 정지 근거와 결과를 검사하며 유효한 동안만 유지 요청을 보낸다.

**연결**　ESP32의 pv_state를 받아 결과 문구와 record를 갱신한다.

**변경**　gd2z를 확인하고 두 정지 표본이 있어야 결과를 표시한다. 개별 기동값을 %로 바꾸며 미확인 축은 null로 남긴다.

**교체 범위**　기존 200~276행 전체를 [반영본 200~276행](../../esp32_wifi_link/main/ui/air48.inc#L200-L276)으로 교체하고 나머지 코드를 유지한다.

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

## 11. air48.inc · start

**기존 코드**　[esp32_wifi_link/main/ui/air48.inc 136~155행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L136-L155)

<details>
<summary>변경 전 코드 보기</summary>

```c
    "function start(){\n"
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44))return;\n"
    "  if(now()-at>=20)return;\n"
    "  begin=now();live=true;\n"
#if TMR_GROUND180_ENABLED
    "  record={schema:180,profile:tags.D,surface:'carpet',levelsPm:[120,130,140,150,160,170,180,190,200],halfMs:25,minCount:5,utc:new Date().toISOString(),...epoch,events:[]};\n"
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

</details>

**변경 판단**　첫 통과 이후의 부하 조건이 이전 기록과 다르므로 JSON에 출력 종료 방식을 남긴다.

### 교체 코드 · 반영본

**역할**　준비된 한 세션의 기록을 만들고 선택 요청을 보낸다.

**연결**　keydown 또는 새 pv_state가 호출하며 send가 선택 태그를 전송한다.

**변경**　schema 180에 Z50 태그, cutOnHit, 후보 목록, 구간 길이와 판정 기준을 저장한다. GD2_D만 전송한다.

**교체 범위**　기존 136~155행 전체를 [반영본 136~155행](../../esp32_wifi_link/main/ui/air48.inc#L136-L155)으로 교체하고 나머지 코드를 유지한다.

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

## 12. air48.inc · PAGE · 시험 조건과 방향

**기존 코드**　[esp32_wifi_link/main/ui/air48.inc 26~68행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L26-L68)

<details>
<summary>변경 전 코드 보기</summary>

```c
#if TMR_GROUND180_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 180　 /　 GD2</header>\n"
#elif TMR_GROUND179_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 179　 /　 GD1</header>\n"
#else
    "<header>TRACKED MOBILE ROBOT　 /　 C-48　 /　 AS1</header>\n"
#endif
#if TMR_GROUND180_ENABLED
    "<h1>우회전 기동 듀티 측정</h1>\n"
#elif TMR_GROUND179_ENABLED
    "<h1>제자리 우회전</h1>\n"
#else
    "<h1>공중 단측 전진</h1>\n"
#endif
#include "k1_panel.inc"
    "<article>\n"
#if TMR_GROUND180_ENABLED
    "<div class=\"row\"><strong>12 → 20% · 50 ms마다 1%p</strong><small>양쪽 기동 시 즉시 출력 종료 · 1회</small></div>\n"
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
    "<p>준비 후 D를 한 번 눌러 유지하세요. 기동한 쪽은 고정하고 나머지만 올립니다. 양쪽 기동이나 상한 도달 시 출력을 끕니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#elif TMR_GROUND179_ENABLED
    "<p>준비 후 D를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#else
    "<p>준비 후 W를 새로 눌러 유지하세요. 키를 놓거나 창을 벗어나면 중단을 요청합니다.</p>\n"
#endif
```

</details>

**변경 판단**　한쪽 출력이 0이 되는 구간에 차체가 움직일 수 있다. 카펫 회전 중심이 고정된다고 가정하지 않는다.

### 교체 코드 · 반영본

**역할**　측정 방식과 준비 조건을 안내한다.

**연결**　브라우저가 표시하는 체크박스와 방향을 준비 함수가 읽는다.

**변경**　먼저 기동한 축의 출력 종료, 한쪽만 구동할 때의 차체 이동 가능성과 중단 조건을 표시한다.

**교체 범위**　기존 26~68행 전체를 [반영본 26~68행](../../esp32_wifi_link/main/ui/air48.inc#L26-L68)으로 교체하고 나머지 코드를 유지한다.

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

## 13. air48.inc · PAGE · 탭 제목

**기존 코드**　[esp32_wifi_link/main/ui/air48.inc 6~12행](https://github.com/pr0ved99/TIL/blob/87e9354854ca2adba3e9a3f195cad66f3fe949f3/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/air48.inc#L6-L12)

<details>
<summary>변경 전 코드 보기</summary>

```c
#if TMR_GROUND180_ENABLED
    "<title>지면 180 · 우회전 기동 듀티 측정</title>\n"
#elif TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
```

</details>

**변경 판단**　구형 브라우저 캐시와 새 화면을 탭에서 구분할 수 있게 한다.

### 교체 코드 · 반영본

**역할**　브라우저 탭의 표시명을 정한다.

**연결**　ESP32가 보내는 PAGE를 브라우저가 표시한다.

**변경**　제목에 Z50과 좌우 기동 듀티 측정을 명시한다.

**교체 범위**　기존 6~12행 전체를 [반영본 6~12행](../../esp32_wifi_link/main/ui/air48.inc#L6-L12)으로 교체하고 나머지 코드를 유지한다.

```c
#if TMR_GROUND180_ENABLED
    "<title>지면 180 · Z50 · 좌우 기동 듀티 측정</title>\n"
#elif TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
```

## 판독과 확인 기준

[PC 판독기](../../../04_PC_Serial_Control/tools/monitor_c46.py)의 ramp180은 `step_ms=50,cut=1`인 경우에만 첫 통과 이후 해당 축의 연속 기동 조건을 제외한다. 이력에서 꺼진 축의 증분은 삭제하지 않는다. 이전 유지 방식의 로그에는 원래 기준을 적용한다. [모의 시험 코드](ramp_cases.py)는 양쪽 선행 순서, 꺼진 축의 재출력 금지, 미기동과 편차 차단, 정지 응답을 다룬다. 사용자 요청에 따라 PC 모의·회귀 검사는 실행하지 않았다.

실물에서 단계와 실제 PWM·엔코더가 일치하고, 먼저 통과한 쪽이 다음 단계부터 0%를 유지하며, 마지막에 양쪽 PWM과 속도 0 및 정지 회신을 확인해야 한다. 양쪽 통과 시에만 개별 기동값 두 개를 확보한 것으로 판정한다. 상한 소진과 중도 차단은 구분한다. USB 설치만으로 이 동작은 검증되지 않는다.
