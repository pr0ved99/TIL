# MAN181 · 카펫 우회전 수동 듀티 시험

**두 보드 소스에 반영한 변경 내역**이다. 아래 코드를 다시 붙여 넣을 필요는 없다. 변경 직전의 로컬 파일을 기준으로 했다. [이전 고정 시험 기록](../../../assets/logs/sensor_design/2026-12-28_sensor_link_181/carpet_D/README.md)은 그대로 보존한다.

## 어떤 동작이 바뀌었나

지난 고정 시험에서 오른쪽 엔코더는 두 번째 100 ms에 3카운트 진행했다. 3 × 1,000 < 50 × 100이 성립해 STM32가 양쪽 출력을 200 ms에 차단했다. 50 CPS는 당시 정한 통과 기준이다. 사용자가 직접 최소 듀티를 찾을 때는 그 속도 아래도 측정해야 한다. MAN181은 양쪽 모터의 듀티를 사용자가 지정한다. 기존 GD3와 이번 GD4 모두 속도 PI는 꺼져 있다.

| 입력 또는 상황 | GD4 동작 |
|---|---|
| 기존 준비 절차 후 D를 새로 눌러 유지 | 통신·정지 확인 뒤 좌 +12%, 우 −12%로 시작한다. |
| ↑ 또는 + 버튼 한 번 | 두 궤도 듀티의 절댓값을 1%p 높인다. 상한은 20%다. |
| ↓ 또는 − 버튼 한 번 | 두 궤도 듀티의 절댓값을 1%p 낮춘다. 하한은 12%다. |
| 아직 요청값과 적용값이 다름 | 추가 조절을 받지 않는다. 키 자동 반복을 무시한다. |
| 엔코더가 0, 저속, 반대 부호, 좌우 차이 발생 | 계속 측정한다. PI 보정·자동 증량·먼저 움직인 축의 출력 차단이 없다. |
| D를 놓음, Space, 종료 | RELEASE 후 ESP32가 DISARM을 보낸다. STM32가 PWM을 끈다. 화면은 회신과 100 ms 간격 정지 표본 두 건을 확인한다. |
| 창 전환·입력 만료·통신 오류 | 출력을 취소한다. 확인 자료가 부족하면 정지 미확인으로 남긴다. |

## 범위와 한계

- 이 변경은 기존 두 프로젝트의 `TMR_GROUND181_ENABLED=1` 구성에만 적용한다. 식별자는 `MAN181`, `GD4`, `G181D120200MAN`이다. 두 보드의 모드와 페이지가 일치해야 한다. 이전 화면을 그대로 쓰지 않는다.
- 기존 500 ms 고정 출력, 5초 계획, 8초·8.5초 시험 제한을 이 모드에서 제외했다. 시작 전 정지 확인, S0, 전압과 ADC, 통신, 엔코더 표본 유효성, PWM 일치 검사는 유지한다. 브라우저 입력 갱신 기한은 200 ms, STM32 명령 유효시간은 300 ms다. 정상적인 0카운트와 새 표본이 끊긴 경우를 구분한다.
- 각 축의 절대 속도 1,000 CPS 이상, 시작점 대비 절대 순변위 2,100카운트 이상이면 차단한다. 한 세션에서 구동 교환은 최대 4,095건이다. 마지막 별도 번호는 DISARM 전용이다. 장시간 연속 운전이나 과부하 허용 시간을 보증하지 않는다.
- 정지 중에도 토크가 걸릴 수 있다. [TI의 브러시 DC 모터 설명](https://www.ti.com/lit/ab/slvafq3/slvafq3.pdf)에 따르면 구속 상태가 지속되면 열과 기계적 부담이 커질 수 있다. 이 시험에는 과전류·과열 자동 차단이 없다. 걸림·역주행·이탈·이상 발열·선 당김 시 즉시 입력을 놓고 S0 잠금과 S1 OFF로 차단한다. 화면의 종료는 배터리 분리를 증명하지 않는다.
- 브라우저 JSON의 `set`은 조절 입력, `hold`는 전송 요청, `state`의 `left/right`는 STM32가 보고한 듀티(‰), `lc/rc`는 CPS다. `tick`이 같은 표본은 한 번만 센다. `counts`는 부호가 있는 원래 엔코더 누계 두 개다. USB 종료 요약의 `dl/dr`은 지시 방향으로 환산한다. 종료 시점의 `last_pm`은 마지막 구동 듀티의 절댓값이다. 관측만으로 차체 이동이나 최소 기동값을 확정하지 않는다.

## PC 검증

[모의 검사](test_manual.py)는 센서와 타이머 레지스터를 메모리에서 재현하고 두 보드의 C 코드, 실제 웹 페이지, USB 판독기를 연결한다. 새 명령이 없을 때 듀티가 바뀌지 않고, 양쪽 0카운트에서도 조절이 연속으로 적용되며, 중단 후 출력이 0이고 정지 증거가 없으면 성공으로 표시하지 않아야 한다. 이전 16·18 → 5·3카운트는 5 ms 단위로 재구성한 예다. 실제 데이터의 99 ms 첫 구간은 모의 시험에서 100 ms로 맞췄다.

PC에서 수동 모드 51건을 포함한 [회귀 검사 443건](../../../docs/progress/2026-12-28_progress.md)을 통과했다. 보드 빌드와 설치, 실제 궤도 움직임은 이 문서의 검증 범위 밖이다.

## 함수별 교체 내역

아래 행 번호는 변경 전 기준이고 링크는 교체 후 위치로 연결한다. 같은 파일에서는 아래쪽부터 교체하는 순서다. 두 보드와 PC를 한 번에 대조할 수 있도록 변경 전후 코드를 접어서 넣었다.
- [1. shared / air48.h](#f1)
- [2. shared / link44.h](#f2)
- [3. Src / ground179.inc](#f3)
- [4. Src / air48.inc](#f4)
- [5. bench / bench_ws_parser.inc](#f5)
- [6. bench / bench_owner.inc](#f6)
- [7. bench / link44.inc](#f7)
- [8. bench / bench_web.inc](#f8)
- [9. ui / air48.inc](#f9)
- [10. ui / k1_panel.inc](#f10)
- [11. tools / monitor_c46.py](#f11)
- [12. tools / monitor_c46.html](#f12)

<a id="f1"></a>

## 1. shared / air48.h

### 1.1　모드 선택과 g181_action

[air48.h 기존 39~65행 · 반영 후 39~73행](../../../03_Firmware/shared/air48.h#L39-L73)

<details>
<summary>기존 코드</summary>

```c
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
enum { G181_LEFT = 120,
       G181_RIGHT = 140,
       G181_STEP_MS = 100,
       G181_STEPS = 5,
       G181_LIMIT_MS = G181_STEP_MS * G181_STEPS,
       G181_MIN_CPS = 50 };
_Static_assert(sizeof(TMR_PIVOT_TAG) == 15 && G181_LEFT == 120 && G181_RIGHT == 140 &&
               G181_LIMIT_MS == 500 && G181_STEPS == 5, "GD3 selection");
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　구동 모드별 이름과 명령 형식을 고정한다.

**연결**　브라우저의 GD4 선택과 ESP32의 UART 요청을 STM32에서 같은 규칙으로 대조한다.

**변경**　좌 12%·우 14% 고정 상수와 50 CPS 판정을 없앤다. 12~20% 범위의 절대 요청을 네 글자로 표현하고 끝 글자로 잘못된 단계를 구분한다. 기존 GD3와 짝이 맞지 않도록 보드 식별자도 바꾼다.

**교체 범위**　[air48.h 기존 39~65행](../../../03_Firmware/shared/air48.h#L39-L73) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
/* GD2 and GD4. Subtract in the unsigned domain to handle extreme raw counts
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

<a id="f2"></a>

## 2. shared / link44.h

### 2.1　LINK44_COUNT

[link44.h 기존 10~12행 · 반영 후 10~15행](../../../03_Firmware/shared/link44.h#L10-L15)

<details>
<summary>기존 코드</summary>

```c
/* DS1 is an output-inhibited line protocol. Never pass a label to motor dispatch.
 * Only these two C-43 vectors are identifiers, never PWM setpoints. */
enum { LINK44_SIZE = 96, LINK44_COUNT = TMR_DRIVE_LINK_ENABLED ? 96 : 45, LINK44_LEASE = 300, LINK44_SPAN = 4096 };
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　요청 번호 범위와 유효시간을 정의한다.

**연결**　ESP32의 순번 할당과 양쪽 link44_format이 함께 읽는다.

**변경**　96건 제한으로 수동 측정이 도중에 끝나는 경우를 막는다. 기존 4,096개 번호 중 마지막 하나는 정지용으로 남긴다.

**교체 범위**　[link44.h 기존 10~12행](../../../03_Firmware/shared/link44.h#L10-L15) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
/* DS1 is an output-inhibited line protocol. Never pass a label to motor dispatch.
 * Only these two C-43 vectors are identifiers, never PWM setpoints. */
enum { LINK44_SIZE = 96, LINK44_LEASE = 300, LINK44_SPAN = 4096,
       /* Reserve base + 4095 for DISARM. */
       LINK44_COUNT = TMR_GROUND181_ENABLED ? LINK44_SPAN - 1 :
                      (TMR_DRIVE_LINK_ENABLED ? 96 : 45) };
```

</details>

<a id="f3"></a>

## 3. Src / ground179.inc

### 3.1　g179_observe

[ground179.inc 기존 134~235행 · 반영 후 104~202행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L104-L202)

<details>
<summary>기존 코드</summary>

```c
/* Called from the RX and TX guards. Stage at most one pair per joint
 * encoder window. Only the foreground after RX may commit PWM. */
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
                                      (uint64_t)raw[i] - (uint64_t)origin[i];
        if (distance >= G179_DISTANCE) return "distance";
        pos[i] = (uint32_t)distance;
#endif
        if (!moving && (pos[i] || cps[i])) return "not_still";
        if (cps[i] >= G179_MAX_CPS || cps[i] <= -G179_MAX_CPS) return "speed";
        if (air48.last_sample == e.sample_ms &&
            (pos[i] != a->progress || cps[i] != a->cps)) return "sample";
        if (pending_irq) continue;
#if TMR_GROUND181_ENABLED
        if (run && cps[i] < 0) return i ? "reverse_r" : "reverse_l";
#elif TMR_GROUND179_ENABLED
        if (coast && !air48.offered) {
            if (!g179_settling(a, pos[i], e.sample_ms, now)) return "reverse";
        } else if (pos[i] < a->progress || cps[i] < 0) return "reverse";
#endif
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
#if TMR_GROUND181_ENABLED
    if (run) {
        const char *fault = g181_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND180_ENABLED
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

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　좌우 엔코더 표본의 시각·부호·변위와 속도를 계산한다.

**연결**　air48_guard가 양쪽 누계와 최근 속도를 넘긴다. 반환된 오류만 air48_trip으로 이어진다.

**변경**　GD4에서는 표시용 진행량과 차이로 정지를 결정하지 않는다. GD1의 기동 판정·PI와 GD2의 측정은 원래 분기에 둔다. 표본 불일치와 과속·거리 검사는 별도로 남긴다.

**교체 범위**　[ground179.inc 기존 134~235행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L104-L202) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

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
                                      (uint64_t)raw[i] - (uint64_t)origin[i];
        if (distance >= G179_DISTANCE) return "distance";
        pos[i] = (uint32_t)distance;
#endif
        if (!moving && (pos[i] || cps[i])) return "not_still";
        if (cps[i] >= G179_MAX_CPS || cps[i] <= -G179_MAX_CPS) return "speed";
        if (air48.last_sample == e.sample_ms &&
            (pos[i] != a->progress || cps[i] != a->cps)) return "sample";
        if (pending_irq) continue;
#if TMR_GROUND179_ENABLED
        if (coast && !air48.offered) {
            if (!g179_settling(a, pos[i], e.sample_ms, now)) return "reverse";
        } else if (pos[i] < a->progress || cps[i] < 0) return "reverse";
#endif
        if (window) {
            int32_t delta = (int32_t)pos[i] - (int32_t)a->anchor;
            if (delta * 1000 / (int32_t)dt != cps[i]) return "window";
#if TMR_GROUND179_ENABLED
            if (run && g179.good >= 2U && (!delta || !cps[i])) return "stalled";
#endif
            a->anchor = pos[i];
        } else if (moving && cps[i] != a->cps) return "window";
        if (pos[i] != a->progress || cps[i]) changed = true;
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
#if !TMR_GROUND181_ENABLED
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
#endif
    if (pending_irq) return NULL;
#if TMR_GROUND180_ENABLED
    if (run) {
        const char *fault = g180_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND179_ENABLED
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

</details>

### 3.2　g181_observe 교체 · g181_keep와 g181_log

[ground179.inc 기존 1~94행 · 반영 후 1~64행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L1-L64)

<details>
<summary>기존 코드</summary>

```c
/* GD1 PI, GD2 ramp, GD3 fixed pulse. Only the voltage-guarded dispatcher. */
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
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　수동 듀티 요청을 해석하고 종료 시점의 상태를 남긴다.

**연결**　link44_request가 절대 듀티를 넘기면 g181_keep가 다음에 적용할 좌우 듀티를 지정한다. air48_log가 종료 정보를 USB로 보낸다.

**변경**　고정 시간창과 slow·stalled 분기를 없앤다. 이전과 같은 요청은 유지하고 한 단계 변화만 예약한다. 실제 PWM은 요청을 읽는 중에 쓰지 않는다.

**교체 범위**　[ground179.inc 기존 1~94행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L1-L64) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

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

<a id="f4"></a>

## 4. Src / air48.inc

### 4.1　link44_request

[air48.inc 기존 451~576행 · 반영 후 458~592행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L458-L592)

<details>
<summary>기존 코드</summary>

```c
static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    const uint32_t rx = now;
    const bool initial = !dry44.active;
    const char *why = air48_guard(&now, false);
    if (why) {
        if (initial) air67_decline(line, len, rx, now, why);
        air48_trip(why);
        return;
    }
    if (initial) {
        link44_id_t id = {.esp=m->esp, .stm=m->stm, .offer=m->round};
        if (dry44.pending) why = "pending";
        else if (dry44.bound_esp) why = "bound";
        else if (len != 85U || memcmp(line, "SEL," TMR_EXCHANGE ",", 8)) goto reject;
        else if (pair41.pending) why = "pair_pending";
        else if (!m->esp || !m->round) why = "no_pair";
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

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　보드와 시험 번호에 맞는 요청만 수락하고 현재 단계를 회신한다.

**연결**　STM32가 선택·준비·출발을 마친 뒤 g181_keep로 유지 명령을 확인한다. ESP32가 회신을 대조한다.

**변경**　수동 시험의 매 갱신에 듀티를 싣는다. 고정 시간 종료 후 쓰던 REST·DONE은 이 모드에서 사용하지 않는다. 표준 취소와 DISARM 처리는 유지한다.

**교체 범위**　[air48.inc 기존 451~576행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L458-L592) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    const uint32_t rx = now;
    const bool initial = !dry44.active;
    const char *why = air48_guard(&now, false);
    if (why) {
        if (initial) air67_decline(line, len, rx, now, why);
        air48_trip(why);
        return;
    }
    if (initial) {
        link44_id_t id = {.esp=m->esp, .stm=m->stm, .offer=m->round};
        if (dry44.pending) why = "pending";
        else if (dry44.bound_esp) why = "bound";
        else if (len != 85U || memcmp(line, "SEL," TMR_EXCHANGE ",", 8)) goto reject;
        else if (pair41.pending) why = "pair_pending";
        else if (!m->esp || !m->round) why = "no_pair";
        else if (now - m->ms >= SENSOR41_WAIT) why = "expired";
        else if (!link44_hex(line + 26, &id.session) ||
                 !link44_hex(line + 35, &id.base)) goto reject;
        else if (id.base <= s_last_seq) why = "sequence";
        else {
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
#if !TMR_GROUND181_ENABLED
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
#endif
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

</details>

### 4.2　air48_start

[air48.inc 기존 325~432행 · 반영 후 327~439행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L327-L439)

<details>
<summary>기존 코드</summary>

```c
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
#if TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = air48_guard(&now, false);
        if (why) { air48_trip(why); return; }
        if (!g179.pending || air48.phase != A48_RUN) return;
        if (now - air48.on >= G179_SECONDS * 1000U) { link44_poll(now); return; }
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_GROUND180_ENABLED
        /* Keep polling the guards until a new KEEP arrives. No lease renewal here. */
        if (dry44.index == g180.keep) return;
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
        uint32_t wait = at - g179.pending_ms;
        if (wait > g180.max_wait_ms) g180.max_wait_ms = wait;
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

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　최초 출발과 이후 양쪽 PWM 갱신을 한 곳에서 수행한다.

**연결**　uart_mvp_process가 RX를 처리한 뒤 호출한다. motor_output_set_signed가 출력하고 다음 검사에서 적용값을 대조한다.

**변경**　첫 출력을 +120·−120‰로 통일한다. 유효한 요청이 있을 때만 양쪽 크기를 함께 10‰ 바꾼다. 미완성 수신 중에는 올리지 않는다.

**교체 범위**　[air48.inc 기존 325~432행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L327-L439) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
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
#elif TMR_GROUND180_ENABLED
        /* Keep polling the guards until a new KEEP arrives. No lease renewal here. */
        if (dry44.index == g180.keep) return;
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
        uint32_t wait = at - g179.pending_ms;
        if (wait > g180.max_wait_ms) g180.max_wait_ms = wait;
        g180_begin(at);
#elif TMR_GROUND179_ENABLED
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
}
```

</details>

### 4.3　link44_poll

[air48.inc 기존 279~292행 · 반영 후 279~294행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L279-L294)

<details>
<summary>기존 코드</summary>

```c
static void link44_poll(uint32_t now)
{
    if (!dry44.active) return;
    const char *why = air48_guard(&now, true);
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
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　송수신 사이에도 출력 허가와 종료 조건을 검사한다.

**연결**　UART 송신 예약기가 호출하고 오류가 있으면 air48_trip이 출력과 세션을 해제한다.

**변경**　기존 5초 자동 종료를 수동 시험에 적용하지 않는다. 명령 만료와 센서 검사는 매회 실행한다.

**교체 범위**　[air48.inc 기존 279~292행](https://github.com/pr0ved99/TIL/blob/8c327f80bbbf238368ee1f547a891bf5ce0371e3/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L279-L294) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
static void link44_poll(uint32_t now)
{
    if (!dry44.active) return;
    const char *why = air48_guard(&now, true);
    if (why) {
        air48_trip(why);
        return;
    }
#if !TMR_GROUND181_ENABLED
    if (air48.phase == A48_RUN && now - air48.on >= air48.plan.run * 1000U) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
    }
#endif
}
```

</details>

<a id="f5"></a>

## 5. bench / bench_ws_parser.inc

### 5.1　parse_bench_ws_message

[bench_ws_parser.inc 기존 109~117행 · 반영 후 112~124행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L112-L124)

<details>
<summary>기존 코드</summary>

```c
        } else if (!parse_ground_selection(&cursor, &msg.plan)) return false;
#endif
    } else if (!take_u32_field(&cursor, ",sel=", &msg.selection) || !msg.selection) {
        return false;
    }
    if (*cursor) return false;
    *out = msg;
    return true;
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　입력 문자열의 필드 순서와 수치를 확인한다.

**연결**　GD4_HOLD에서 pct를 읽어 유효한 메시지만 허가 검사에 넘긴다.

**변경**　백분율 누락과 범위 초과를 거부한다. RELEASE에는 새 듀티 값이 필요 없다.

**교체 범위**　[bench_ws_parser.inc 기존 109~117행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L112-L124) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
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

### 5.2　pv_message_t

[bench_ws_parser.inc 기존 4~9행 · 반영 후 4~12행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L4-L12)

<details>
<summary>기존 코드</summary>

```c
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE, PV_LINK } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
    dp_plan_t plan;
} pv_message_t;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　브라우저가 보낸 한 요청의 항목을 담는다.

**연결**　해석기가 채우고 pv_admit_locked가 읽는다.

**변경**　GD4에서만 듀티 백분율을 저장한다.

**교체 범위**　[bench_ws_parser.inc 기존 4~9행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L4-L12) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE, PV_LINK } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
#if TMR_GROUND181_ENABLED
    uint32_t pct;
#endif
    dp_plan_t plan;
} pv_message_t;
```

</details>

<a id="f6"></a>

## 6. bench / bench_owner.inc

### 6.1　pv_admit_locked

[bench_owner.inc 기존 206~225행 · 반영 후 212~246행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L212-L246)

<details>
<summary>기존 코드</summary>

```c
static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    if (TMR_DRIVE_LINK_ENABLED && msg->op != PV_RELEASE &&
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
    return preview_hold_locked(session, msg->boot, msg->session, msg->selection, msg->request);
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　요청 순번과 제어 권한, 갱신 여부를 확인한다.

**연결**　화면과 같은 세션에서만 STM32 보고값에 맞춰 preview_owner를 바꾼다.

**변경**　직전 요청값이 적용된 뒤에만 다음 한 단계를 받는다. 한 번의 입력이 계속 증가하는 것을 막는다.

**교체 범위**　[bench_owner.inc 기존 206~225행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L212-L246) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    if (TMR_DRIVE_LINK_ENABLED && msg->op != PV_RELEASE &&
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
}
```

</details>

### 6.2　preview_queue_locked

[bench_owner.inc 기존 94~108행 · 반영 후 97~114행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L97-L114)

<details>
<summary>기존 코드</summary>

```c
static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.dry44 = diagnostic;
    preview_owner.plan = plan;
    preview_owner.boot = boot;
    preview_owner.session = session;
    preview_owner.selection = s->last_request_id = request;
    preview_owner.queued_at_ms = preview_owner.refreshed_at_ms = s->last_accepted_ms = now;
    return true;
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　검사한 새 세션 하나를 시작한다.

**연결**　pv_admit_locked가 넘긴 선택 정보를 UART 작업이 읽는다.

**변경**　시작값은 매번 12%다. 이전 요청값이 이어지지 않는다.

**교체 범위**　[bench_owner.inc 기존 94~108행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L97-L114) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.dry44 = diagnostic;
#if TMR_GROUND181_ENABLED
    preview_owner.manual_pct = G181_MIN;
#endif
    preview_owner.plan = plan;
    preview_owner.boot = boot;
    preview_owner.session = session;
    preview_owner.selection = s->last_request_id = request;
    preview_owner.queued_at_ms = preview_owner.refreshed_at_ms = s->last_accepted_ms = now;
    return true;
}
```

</details>

### 6.3　preview_owner

[bench_owner.inc 기존 1~11행 · 반영 후 1~14행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L1-L14)

<details>
<summary>기존 코드</summary>

```c
/* 시험 요청과 허가는 s_stm_lock 안에서만 변경한다. */
static struct {
    uint32_t session, boot, selection;
    uint32_t invalid_through, closed[WS_MAX_CLIENTS];
    uint64_t queued_at_ms, refreshed_at_ms;
    dp_plan_t plan;
    bool used, pending, live, stop_requested, finished, retired;
    bool dry44;
    unsigned echoes;
    const char *loss;
} preview_owner;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　제어 세션과 입력 갱신 상태를 보관한다.

**연결**　웹 입력 처리와 UART 전송에서 같은 잠금을 사용한다.

**변경**　직전 요청값을 ESP32가 보관해 입력이 없을 때 증량하지 않는다.

**교체 범위**　[bench_owner.inc 기존 1~11행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L1-L14) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
/* 시험 요청과 허가는 s_stm_lock 안에서만 변경한다. */
static struct {
    uint32_t session, boot, selection;
    uint32_t invalid_through, closed[WS_MAX_CLIENTS];
    uint64_t queued_at_ms, refreshed_at_ms;
    dp_plan_t plan;
    bool used, pending, live, stop_requested, finished, retired;
    bool dry44;
    unsigned echoes;
#if TMR_GROUND181_ENABLED
    unsigned manual_pct;
#endif
    const char *loss;
} preview_owner;
```

</details>

<a id="f7"></a>

## 7. bench / link44.inc

### 7.1　link44_step_locked

[link44.inc 기존 548~558행 · 반영 후 564~586행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L564-L586)

<details>
<summary>기존 코드</summary>

```c
        (!TMR_DRIVE_LINK_ENABLED || dp.phase != DP_KEEP1 || dp.witnessed) &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= keep_ms ||
         (TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed))) {
        char line[LINK44_SIZE];
        const char *action = TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed ? "REST" : NULL;
        int n = link44_format(action, line, sizeof line, &link44.id, preview_owner.echoes,
                            dp.last_ack_tick, false);
        dp.waiting = true;
        dp.sent_at = now;
        xSemaphoreGive(s_stm_lock);
        bool sent = n > 0 && preview_write(STM_UART_PORT, line, n) == n;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　주기적으로 현재 세션의 명령을 구성해 UART로 전송한다.

**연결**　허가받은 pct를 g181_action으로 바꿔 STM32에 보내고 회신을 기다린다.

**변경**　수동 시험에서는 KEEP 자리에 현재 듀티를 넣는다. 같은 값의 재전송은 같은 출력을 유지한다.

**교체 범위**　[link44.inc 기존 548~558행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L564-L586) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
        (!TMR_DRIVE_LINK_ENABLED || dp.phase != DP_KEEP1 || dp.witnessed) &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= keep_ms ||
         (TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed))) {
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
                            dp.last_ack_tick, false);
        dp.waiting = true;
        dp.sent_at = now;
        xSemaphoreGive(s_stm_lock);
        bool sent = n > 0 && preview_write(STM_UART_PORT, line, n) == n;
```

</details>

### 7.2　link44_tel_locked

[link44.inc 기존 474~486행 · 반영 후 488~502행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L488-L502)

<details>
<summary>기존 코드</summary>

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
#elif TMR_GROUND179_ENABLED
        if (t->left_pwm <= G179_CAP) link44.regulating = true;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　새 TEL에서 전원이 인가된 출력을 관측하고 다음 대조 기준을 갱신한다.

**연결**　승인된 텔레메트리의 왼쪽 PWM을 저장해 다음 값의 허용 여부를 확인한다.

**변경**　사용자가 선택한 단계와 실제 출력이 일치했는지 별도로 추적한다.

**교체 범위**　[link44.inc 기존 474~486행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L488-L502) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_DRIVE_LINK_ENABLED
#if TMR_PIVOT_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
#if TMR_GROUND181_ENABLED
        link44.previous_pm = t->left_pwm;
#elif TMR_GROUND180_ENABLED
        if (t->left_pwm)
            link44.tel_level[0] = (unsigned)(t->left_pwm - G179_START) / G180_STEP + 1U;
        else link44.tel_cut = 1U;
        if (t->right_pwm)
            link44.tel_level[1] = (unsigned)(-t->right_pwm - G179_START) / G180_STEP + 1U;
        else link44.tel_cut = 2U;
#elif TMR_GROUND179_ENABLED
        if (t->left_pwm <= G179_CAP) link44.regulating = true;
```

</details>

### 7.3　link44_reply_locked

[link44.inc 기존 333~421행 · 반영 후 341~435행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L341-L435)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND180_ENABLED
    char result[5];
    const bool report = dp.phase == DP_KEEP1 && !dp.quiet &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
        g180_reply_locked(line, len, tick, result);
    const bool rest = report && result[0] == 'R';
#else
    bool rest = dp.phase == DP_KEEP1 && !dp.quiet && dp.air_motion &&
        len >= 8 && link44_hex(line + len - 8, &tick) &&
#if TMR_GROUND181_ENABLED
        link44.coasting && tick - dp.start_tick >= 600U + G181_LIMIT_MS &&
#endif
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
#if TMR_GROUND181_ENABLED
        const uint32_t earliest = 800U + G181_LIMIT_MS;
#elif TMR_GROUND180_ENABLED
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
#else
    if (++preview_owner.echoes == LINK44_COUNT) dp.phase = DP_STOP;
#endif
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　한 번 보낸 명령에 해당하는 회신만 수락한다.

**연결**　STM32의 응답과 보류 중인 요청을 대조하고 다음 순번을 연다.

**변경**　수동 모드는 D12A부터 D20I까지 실제 요청한 네 글자를 대조한다. 고정 출력용 REST와 DONE으로 수동 종료를 판정하지 않는다.

**교체 범위**　[link44.inc 기존 333~421행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L341-L435) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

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
    if (report && !rest) {
        if (link44.level[0] == link44.level[1] && result[1] != result[2])
            link44.split_tick = tick;
        link44.level[0] = (unsigned)(result[1] - '0');
        link44.level[1] = (unsigned)(result[2] - '0');
        if (result[0] == 'Z' && !link44.ramp_ended) {
            link44.ramp_ended = true;
            link44.zero_tick = tick;
        }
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
#endif
    if (preview_owner.echoes == 4U) dp.start_tick = tick;
#else
    if (++preview_owner.echoes == LINK44_COUNT) dp.phase = DP_STOP;
#endif
}
```

</details>

### 7.4　link44_check_locked

[link44.inc 기존 283~301행 · 반영 후 287~309행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L287-L309)

<details>
<summary>기존 코드</summary>

```c
static void link44_check_locked(uint64_t now)
{
    if (dp.phase >= DP_STOP) {
        check_bench_deadlines(now);
        return;
    }
    if (TMR_DRIVE_LINK_ENABLED && (preview_owner.echoes >= LINK44_COUNT ||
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

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　세션의 유효성·응답 기한과 정지 필요성을 판단한다.

**연결**　UART 송수신마다 입력 갱신과 회신 시각을 검사해 취소 여부를 정한다.

**변경**　GD4의 기존 8초 시험 만료를 없앤다. 번호 소진과 연결 상실은 여전히 중단 사유다.

**교체 범위**　[link44.inc 기존 283~301행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L287-L309) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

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

</details>

### 7.5　link44_begin_locked

[link44.inc 기존 247~259행 · 반영 후 248~263행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L248-L263)

<details>
<summary>기존 코드</summary>

```c
    link44.coasting = false;
#if TMR_PIVOT_ENABLED
#if TMR_GROUND180_ENABLED
    link44.level[0] = link44.level[1] = 0;
    link44.tel_level[0] = link44.tel_level[1] = 0;
    link44.tel_cut = 0;
    link44.ramp_ended = false;
    link44.split_tick = link44.zero_tick = 0;
#else
    link44.regulating = false;
    link44.seen_l = link44.seen_r = 0;
#endif
#else
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　선택한 시험의 초기 상태를 만든다.

**연결**　기동 시 UART가 첫 상태를 받아 수동 제어 대조값으로 보관한다.

**변경**　첫 듀티는 두 축 모두 12%이므로 비교값을 120‰로 초기화한다.

**교체 범위**　[link44.inc 기존 247~259행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L248-L263) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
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
    link44.regulating = false;
    link44.seen_l = link44.seen_r = 0;
#endif
#else
```

</details>

### 7.6　air48_telemetry_locked

[link44.inc 기존 119~135행 · 반영 후 122~136행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L122-L136)

<details>
<summary>기존 코드</summary>

```c
    const uint32_t dt = t->t_ms - dp.start_tick;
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
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　STM32 상태가 선택한 시험과 일치하는지 검사한다.

**연결**　새 상태와 직전 적용값, 마지막 요청값을 읽어 link44_valid_locked에 결과를 준다.

**변경**　고정 120·140‰ 검사 대신 갱신 도중 허용되는 이전 또는 새 PWM 쌍과 방향을 확인한다. 속도가 낮거나 좌우 거리가 달라도 새 명령에 따라 계속 측정한다.

**교체 범위**　[link44.inc 기존 119~135행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L122-L136) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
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

### 7.7　link44

[link44.inc 기존 4~24행 · 반영 후 4~27행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L4-L27)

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
#else
    bool regulating;
    uint32_t seen_l, seen_r;
#endif
#else
    int64_t peak;
#endif
#endif
    uint64_t checked;
} link44;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　저장한 시험 번호와 UART 교환 상태를 관리한다.

**연결**　전송 시점의 단계와 마지막 적용값을 회신·표본 대조에 넘긴다.

**변경**　브라우저가 다음 값을 요청해도 직전 회신은 실제로 전송한 값으로 확인한다.

**교체 범위**　[link44.inc 기존 4~24행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L4-L27) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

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
    uint64_t checked;
} link44;
```

</details>

<a id="f8"></a>

## 8. bench / bench_web.inc

### 8.1　pv_snapshot

[bench_web.inc 기존 202~227행 · 반영 후 202~238행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L202-L238)

<details>
<summary>기존 코드</summary>

```c
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_GROUND181_ENABLED
        ",\"gd3\":true"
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
    if (!dry && preview_owner.plan.air.tag[0] && len>0 && (size_t)len<size) {
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　브라우저에 보낼 시험 상태 JSON을 만든다.

**연결**　현재 제어 세션과 STM32의 TEL 표본을 모아 웹 소켓으로 발행한다.

**변경**　새 화면은 gd4를 확인한다. 동작 중에는 표본 시각과 좌우 누계를 담고 종료 회신은 기존 크기 안에서 유지한다.

**교체 범위**　[bench_web.inc 기존 202~227행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L202-L238) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
                       preview_owner.loss ? preview_owner.loss : "";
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
```

</details>

<a id="f9"></a>

## 9. ui / air48.inc

### 9.1　save.onclick

[air48.inc 기존 298~311행 · 반영 후 362~375행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L362-L375)

<details>
<summary>기존 코드</summary>

```c
    "save.onclick=()=>{\n"
    "  if(!done||!record)return;\n"
    "  const a=document.createElement('a');\n"
    "  a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));\n"
#if TMR_GROUND181_ENABLED
    "  a.download='TMR_G181_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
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

**역할**　한 번의 시험 결과를 로컬 JSON으로 내려받는다.

**연결**　화면의 완료 기록을 브라우저 파일로 저장한다.

**변경**　고정 시험 기록과 파일 이름을 구별한다.

**교체 범위**　[air48.inc 기존 298~311행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L362-L375) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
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

### 9.2　ws.onmessage

[air48.inc 기존 215~297행 · 반영 후 259~361행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L259-L361)

<details>
<summary>기존 코드</summary>

```c
    "ws.onmessage=e=>{\n"
    "  let x;\n"
    "  try{x=JSON.parse(e.data)}catch{return lost()}\n"
    "  if(!x||typeof x!=='object')return lost();\n"
    "  if(x.source==='STM_UART'||x.source==='ESP_ONLY'){k1Panel.update(x);return}\n"
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
#if TMR_GROUND181_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd3!==true||x.gd2m||x.gd2z||x.gd2||x.gd1))return lost();\n"
#elif TMR_GROUND180_ENABLED
    "  if(x.kind==='pv_state'&&(x.gd2m!==true||x.gd2z===true||x.gd2===true||x.gd1===true))return lost();\n"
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
#if TMR_GROUND181_ENABLED
    "    if(x.phase==='LINK_OK')return finish('양쪽 엔코더 5구간 통과 · 정지 확인');\n"
#elif TMR_GROUND180_ENABLED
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
#if TMR_GROUND181_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD3_HOLD',',k='+x.k44+',sel=1');\n"
#elif TMR_GROUND180_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD2_HOLD',',k='+x.k44+',sel=1');\n"
#elif TMR_GROUND179_ENABLED
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('GD1_HOLD',',k='+x.k44+',sel=1');\n"
#else
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('AS1_HOLD',',k='+x.k44+',sel=1');\n"
#endif
    "};\n"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　보드 대조·요청 갱신·실제 출력·정지 증거를 처리한다.

**연결**　pv_state를 읽고 유효한 세션에 pct를 포함한 새 유지 명령을 보낸다.

**변경**　전송 요청과 실제 듀티를 구분하고 수동 종료 사유와 정지 확인 여부를 따로 기록한다. 0카운트는 통신 실패가 아니다.

**교체 범위**　[air48.inc 기존 215~297행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L259-L361) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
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
#if TMR_GROUND181_ENABLED
    "    if(x.phase==='LINK_OK')return finish('예상 밖 종료 · 정지 확인');\n"
    "    if(x.reason==='released'&&record.stopInput){\n"
    "      const manualStop=['keyup','button','space'].includes(record.stopInput);\n"
    "      return finish((manualStop?'수동 종료':'중단 · '+record.stopInput)+' · 정지 확인');\n"
    "    }\n"
#elif TMR_GROUND180_ENABLED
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
```

</details>

### 9.3　keydown · keyup · tick

[air48.inc 기존 182~214행 · 반영 후 213~258행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L213-L258)

<details>
<summary>기존 코드</summary>

```c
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
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　실제 키 입력 및 화면 활성 상태를 확인한다.

**연결**　D를 누르는 동안 화살표 입력만 조절 함수로 넘긴다. 창이 비활성화되거나 상태 갱신이 끊기면 종료한다.

**변경**　8.5초 자동 종료와 키 자동 반복을 제외한다. 입력 갱신 기한을 확인하고 D 해제와 Space는 바로 취소한다.

**교체 범위**　[air48.inc 기존 182~214행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L213-L258) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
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
#if TMR_GROUND181_ENABLED
    "       now()-at>=200||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
#else
    "       now()-at>=200||now()-begin>=8500||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
#endif
    "  }else if(prepared&&(!ready()||now()>=prepared))cancel('expired');\n"
    "  else if(!prepared)draw();\n"
    "}\n"
    "setInterval(tick,25);\n"
```

</details>

### 9.4　cancel · start

[air48.inc 기존 136~170행 · 반영 후 164~201행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L164-L201)

<details>
<summary>기존 코드</summary>

```c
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
    "  if(now()-at>=20)return;\n"
    "  begin=now();live=true;\n"
#if TMR_GROUND181_ENABLED
    "  record={schema:181,profile:tags.D,surfaceCheck:air.checked,pwmPm:[120,-140],limitMs:500,intervalMs:100,minCps:50,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND180_ENABLED
    "  record={schema:180,profile:tags.D,cutOnHit:true,surface:'carpet',levelsPm:[120,130,140,150,160,170,180,190,200],halfMs:25,minCount:5,utc:new Date().toISOString(),...epoch,events:[]};\n"
#elif TMR_GROUND179_ENABLED
    "  record={schema:179,profile:tags.D,surface:'carpet',goal:[400,-400],start:[120,-120],utc:new Date().toISOString(),...epoch,events:[]};\n"
#else
    "  record={schema:48,utc:new Date().toISOString(),...epoch,events:[]};\n"
#endif
    "  result.textContent='시험 요청 전송';\n"
#if TMR_GROUND181_ENABLED
    "  send('GD3_D',',k='+view.k44+',p='+tags[epoch.side]);\n"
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

**역할**　브라우저에서 요청을 시작하고 종료 의사를 보낸다.

**연결**　새 D 입력에서 시험 기록과 GD4 선택을 만들고 종료 원인을 RELEASE와 함께 기록한다.

**변경**　JSON에 고정 프로필 대신 수동 범위와 PI 꺼짐을 명시한다. 화면 전환으로 취소된 경우도 구별한다.

**교체 범위**　[air48.inc 기존 136~170행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L164-L201) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
    "}\n"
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

### 9.5　adjustable · manual · adjust · finish

[air48.inc 기존 105~125행 · 반영 후 111~153행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L111-L153)

<details>
<summary>기존 코드</summary>

```c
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
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　지금 듀티를 바꿀 수 있는지 판단하고 입력 및 종료 상태를 그린다.

**연결**　키와 버튼이 한 단계 변경을 요청한다. STM32 적용값을 받은 뒤 다음 입력을 활성화한다.

**변경**　아직 적용되지 않은 요청을 쌓지 않는다. 상하한과 요청값을 표시하고 종료 시 입력을 막는다.

**교체 범위**　[air48.inc 기존 105~125행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L111-L153) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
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
#if TMR_GROUND181_ENABLED
    "  manual();\n"
#endif
    "  result.textContent=text;\n"
    "  if(record){\n"
    "    note('end',{text});record.result=text;save.disabled=false;\n"
    "  }\n"
    "}\n"
```

</details>

### 9.6　PAGE · 조절부

[air48.inc 기존 1~89행 · 반영 후 1~95행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L1-L95)

<details>
<summary>기존 코드</summary>

```c
static const char PAGE[] =
    "<!doctype html>\n"
    "<html lang=\"ko\"><meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none';connect-src 'self';style-src 'unsafe-inline';script-src 'unsafe-inline'\">\n"
#if TMR_GROUND181_ENABLED
    "<title>지면 181 · 우회전 지속 확인</title>\n"
#elif TMR_GROUND180_ENABLED
    "<title>지면 180 · M50 · 좌우 기동 듀티 측정</title>\n"
#elif TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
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
#if TMR_GROUND181_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 181　 /　 GD3</header>\n"
#elif TMR_GROUND180_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 180　 /　 GD2 · M50</header>\n"
#elif TMR_GROUND179_ENABLED
    "<header>TRACKED MOBILE ROBOT　 /　 지면 179　 /　 GD1</header>\n"
#else
    "<header>TRACKED MOBILE ROBOT　 /　 C-48　 /　 AS1</header>\n"
#endif
#if TMR_GROUND181_ENABLED
    "<h1>우회전 방향 · 두 궤도 지속 확인</h1>\n"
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
    "<div class=\"row\"><strong>좌 +12% · 우 −14% · 500 ms</strong><small>100 ms × 5구간 · 1회</small></div>\n"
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
    "<p>준비 후 D를 새로 눌러 유지하세요. 한쪽이라도 구간 진행량이 부족하면 중단합니다. 키를 놓거나 창을 벗어나면 중단을 요청합니다. 과전류·과열 자동 차단은 없습니다.</p>\n"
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
    "<div class=\"row\"><output id=\"result\">상태 수신 대기</output><button id=\"stop\" disabled>중단 · Space</button></div>\n"
    "<p id=\"meters\">출력과 속도 대기</p>\n"
    "<div id=\"detail\">정지 회신 대기</div>\n"
    "</aside>\n"
    "<footer class=\"row\"><small id=\"hint\">종료 후 시험 기록을 저장할 수 있습니다.</small><button id=\"save\" disabled>JSON 저장</button></footer>\n"
    "</main>\n"
    "<script>\n"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　우회전 시험의 모드와 조작 방법을 표시한다.

**연결**　선택·준비·종료 요소와 두 조절 버튼을 브라우저 이벤트에 연결한다.

**변경**　고정 듀티 통과 설명을 수동 유지 동작으로 바꾸고 손을 떼는 즉시 종료할 수 있는 입력을 표시한다.

**교체 범위**　[air48.inc 기존 1~89행](../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L1-L95) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
static const char PAGE[] =
    "<!doctype html>\n"
    "<html lang=\"ko\"><meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none';connect-src 'self';style-src 'unsafe-inline';script-src 'unsafe-inline'\">\n"
#if TMR_GROUND181_ENABLED
    "<title>수동 우회전 · MAN181</title>\n"
#elif TMR_GROUND180_ENABLED
    "<title>지면 180 · M50 · 좌우 기동 듀티 측정</title>\n"
#elif TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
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
    "<p id=\"meters\">출력과 속도 대기</p>\n"
    "<div id=\"detail\">정지 회신 대기</div>\n"
    "</aside>\n"
    "<footer class=\"row\"><small id=\"hint\">종료 후 시험 기록을 저장할 수 있습니다.</small><button id=\"save\" disabled>JSON 저장</button></footer>\n"
    "</main>\n"
    "<script>\n"
```

</details>

<a id="f10"></a>

## 10. ui / k1_panel.inc

### 10.1　update

[k1_panel.inc 기존 64~94행 · 반영 후 64~94행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L64-L94)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND181_ENABLED
    "    if(p&&p.mode==='GND181'&&p.drive===true){\n"
#elif TMR_GROUND180_ENABLED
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
#if TMR_GROUND181_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD3 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND180_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD2 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND179_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　상단 패널에서 K1과 보드 대조 상태를 표시한다.

**연결**　상태 응답의 모드명과 기동 번호를 읽어 표시를 갱신한다.

**변경**　MAN181과 GD4를 식별한다. 화면 표시만으로 구동을 허가하지 않는다.

**교체 범위**　[k1_panel.inc 기존 64~94행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L64-L94) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```c
#if TMR_GROUND181_ENABLED
    "    if(p&&p.mode==='MAN181'&&p.drive===true){\n"
#elif TMR_GROUND180_ENABLED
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
#if TMR_GROUND181_ENABLED
    "      link.textContent+=' · 수동 우회전 · GD4 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND180_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD2 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND179_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
```

</details>

<a id="f11"></a>

## 11. tools / monitor_c46.py

### 11.1　Monitor.usb

[monitor_c46.py 기존 261~265행 · 반영 후 285~292행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L285-L292)

<details>
<summary>기존 코드</summary>

```python
            elif self.adc is not None and self.adc.stopped and tag in (b"CURRENT_ADC", b"TEMP_AVG", b"K1"):
                raise ValueError("ADC stopped")
            elif tag == b"GND181":
                require(not self.air_end and not self.ground_end, "GND181 duplicate")
                self.ground_end = fixed181(raw)
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　USB 행의 종류에 맞춰 판독기를 선택한다.

**연결**　MAN181 요약을 manual181로 넘겨 상태에 붙인다.

**변경**　예전 fixed181에는 다섯 구간 검사가 있어 별도 경로를 사용한다.

**교체 범위**　[monitor_c46.py 기존 261~265행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L285-L292) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```python
            elif self.adc is not None and self.adc.stopped and tag in (b"CURRENT_ADC", b"TEMP_AVG", b"K1"):
                raise ValueError("ADC stopped")
            elif tag == b"MAN181":
                require(not self.air_end and not self.ground_end, "MAN181 duplicate")
                self.ground_end = manual181(raw)
            elif tag == b"GND181":
                require(not self.air_end and not self.ground_end, "GND181 duplicate")
                self.ground_end = fixed181(raw)
```

</details>

### 11.2　Monitor.status

[monitor_c46.py 기존 204~208행 · 반영 후 228~232행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L228-L232)

<details>
<summary>기존 코드</summary>

```python
            k, pair = msg["k1"], msg["pair41"]
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180", "GND181"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180", "GND181") and pair["drive"] is not True:
                return
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　Wi-Fi 응답에서 유효한 모드와 전압 상태를 받아들인다.

**연결**　ESP32의 pair41 모드와 구동 여부를 PC 화면에 넘긴다.

**변경**　수동 버전을 별도 이름으로 인식하고 이전 버전도 보존한다.

**교체 범위**　[monitor_c46.py 기존 204~208행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L228-L232) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```python
            k, pair = msg["k1"], msg["pair41"]
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180", "GND181", "MAN181"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180", "GND181", "MAN181") and pair["drive"] is not True:
                return
```

</details>

### 11.3　COLUMNS · manual181

[monitor_c46.py 기존 47~54행 · 반영 후 47~78행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L47-L78)

<details>
<summary>기존 코드</summary>

```python
    "gd_step_ms", "gd_steps", "gd_hit_l_pm", "gd_hit_r_pm", "gd_windows", "gd_outcome",
    "gd_cut_on_hit", "gd_max_wait_ms"]


def elapsed(now, old):
    return (now - old) & UINT32_MAX


```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　종료 요약을 검증하고 PC 기록 필드를 만든다.

**연결**　STM32 USB의 MAN181 행을 읽어 마지막 듀티와 변경 횟수를 반환한다.

**변경**　변경 횟수와 마지막 적용값이 ±1%p 규칙에 맞는지 검사한다. 실제 정지나 기동 성공을 추론하지 않는다.

**교체 범위**　[monitor_c46.py 기존 47~54행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L47-L78) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

```python
    "gd_step_ms", "gd_steps", "gd_hit_l_pm", "gd_hit_r_pm", "gd_windows", "gd_outcome",
    "gd_cut_on_hit", "gd_max_wait_ms", "gd_last_pm"]


def elapsed(now, old):
    return (now - old) & UINT32_MAX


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

<a id="f12"></a>

## 12. tools / monitor_c46.html

### 12.1　모니터 화면 갱신

[monitor_c46.html 기존 234~245행 · 반영 후 234~249행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L234-L249)

<details>
<summary>기존 코드</summary>

```html
 const restart=net&&r.pair==="RESTART",trial=net&&["GND181","GND180","GND179","AIR048"].includes(r.mode);
 badge("pair",restart?"ESP32 · STM32 재기동 감지 (RESTART)":"보드 대조　"+(net?r.pair:"—"),restart?"warn":"quiet");
 const stopText=!net?"S0 · 미확인":
  r.reason==="ESTOP_ACTIVE"?"S0 잠금 신호 (ESTOP_ACTIVE)":
  r.reason==="ESTOP_LATCHED"?"S0 해제 후 STM32 잠금 유지 (ESTOP_LATCHED)":
  trial&&r.state==="DISARMED"?"STM32 대기 (DISARMED)":
  trial?"STM32 · "+r.state+" / "+r.reason:"S0 잠금 미확인";
 badge("stop",stopText,net&&r.reason!=="ESTOP_ACTIVE"&&r.state!=="DISARMED"?"warn":"quiet");
 if(trial&&(restart||r.state==="FAULT"))problems.push("구동 차단 · "+[restart?"보드 재기동 감지":"",r.state==="FAULT"?r.reason:""].filter(Boolean).join(" · "));
 if(ok&&["sustained","fixed_abort"].includes(r.gd_outcome)){
   const pass=r.gd_outcome==="sustained";
   badge("drive",(pass?"엔코더 5구간 통과":"중단 · "+r.gd_reason)+" · "+r.gd_steps+"/5",pass?"quiet":"warn");
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　대조·비상정지와 실제 출력을 표시한다.

**연결**　모니터의 적용값과 USB 종료 요약을 읽어 구동 표시를 갱신한다.

**변경**　수동 모드에서는 적용값과 마지막 듀티를 표시한다. 구형 파일의 고정 구간 결과는 원래대로 표시한다.

**교체 범위**　[monitor_c46.html 기존 234~245행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L234-L249) 양 끝을 포함해 교체한다. 이 범위 밖은 유지한다.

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
 else if(ok&&["sustained","fixed_abort"].includes(r.gd_outcome)){
   const pass=r.gd_outcome==="sustained";
   badge("drive",(pass?"엔코더 5구간 통과":"중단 · "+r.gd_reason)+" · "+r.gd_steps+"/5",pass?"quiet":"warn");
```

</details>
