# SENSOR-LINK 145 · 직진 PI로 제자리 좌회전과 우회전 제어하기

> 아래 `duty_page.inc` 행 번호는 당시 교체 코드를 복원하는 데 쓰인다. 지금은 [화면 선택기](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L8)에서 분기한다. [현재 plan()](../../esp32_wifi_link/main/ui/duty176.inc#L142) · [현재 configure()](../../esp32_wifi_link/main/ui/duty176.inc#L587)

**소스 반영 완료**　7개 파일이 아래 23개 블록을 적용한 검증본과 일치해. 실제 저장본으로 PC 검사를 마쳤어. 다시 입력할 필요 없어. 아래 행 번호는 수정 전 원본 기준이야. 두 보드의 빌드 파일을 확인했어. 실제 차체 회전각은 지면에서 따로 측정해.

## 먼저 이해할 한 가지

왼쪽으로 돌 때는 왼쪽 궤도가 뒤로 가야 해. 목표가 −400 CPS이고 실제로 −380 CPS라면 20 CPS만큼 더 빨리 돌려야 해. STM32는 후진하는 쪽의 **카운트·속도·적용 PWM에만 −1을 곱해** 기존 PI에 380을 넣어. 계산을 끝내면 그쪽 PWM의 부호를 다시 바꿔 모터로 보내. 반대로 실제 +380이 들어오면 계산에 쓰는 값은 −380이 돼서 역방향으로 중단해. 절댓값을 쓰면 이 오류를 놓쳐.

| 동작 | 화면 키 | 좌 / 우 목표 CPS | 좌 / 우 출발 PWM | 보드 간 첫 글자 |
|---|---|---|---|---|
| 전진 | W | 선택한 양수 / 같은 값 | +90 / +90‰ | `G` |
| 제자리 좌회전 | A | −400 / +400 | −90 / +90‰ | `GAA` |
| 제자리 우회전 | D | +400 / −400 | +90 / −90‰ | `GDD` |

- **화면 → ESP32**　동작을 고르면 회전은 400 CPS·최대 5초로 고정돼. 자동 한도는 궤도별 2,100카운트야. 이전처럼 더 낮은 한도도 입력할 수 있어. 준비 시 선택값을 고정하고 해당 키만 받아. 전진 W는 기존 설정을 유지해.
- **ESP32 → STM32**　선택 메시지의 방향과 제어 이름을 대조해. STM32로 보내는 선택·시작·유지 메시지와 응답은 같은 방향 표기를 써. 기존 `dir=F`는 두 궤도의 진행 방향을 각각 맞춰 놓은 뒤 계산할 때 쓰는 공통 양의 방향이야. 실제 좌우 방향은 맨 앞 표기가 정해. 판정이 다른 명령을 섞으면 거부해.
- **STM32 → 모터**　출발 때부터 좌우 방향을 적용해. 기존 [PI 계산](../../stm32_uart_mvp/Core/Src/speed_controller.c#L217)을 재사용하므로 400 CPS의 누적 보정 상한 +12‰도 양쪽에 적용돼. 후진 전용 보정값은 실측 전이야. 제자리 회전에서는 두 궤도가 명령 방향으로 각각 얼마나 진행했는지 비교해. 양쪽이 500카운트씩 반대로 돌면 진행량 차이는 0이야.
- **오류 → 정지**　출력 상한은 궤도별 100‰야. 한쪽의 역방향·미출발·멈춤, 1,000 CPS 이상, 한쪽 카운트 한도 도달, 좌우 진행량 차이 100카운트 이상, 키 해제·유지 명령 만료·비상정지 때 기존 중단 경로를 써. 화면은 정지 근거가 부족하면 미확인으로 남겨. 자동 재시작은 없어.
- **보드 → PC**　PI 내부에서만 방향을 맞추고 원본 누적 카운트·CPS·PWM은 실제 부호로 저장해. [회전각 판독기](../../../assets/logs/sensor_design/2026-12-21_sensor_link_145/README.md)는 정지 전후 카운트 차이와 영상 기준점을 대조해. ±85.1°는 목표 속도를 처음부터 끝까지 유지했을 때의 계산값이야. 이 코드는 각도에 맞춰 멈추지 않아.

## 교체 내역과 원본 기준 입력 순서

Git `bcfb56e5`의 원본 행 번호야. **7개 파일, 총 23개 블록**이야. 공통 헤더는 한 번만 수정해. 파일마다 아래에서 위로 교체하면 다음 행 번호가 유지돼. 제목의 링크로 이동해서 양 끝 행을 모두 선택하고 코드 전체로 덮어써. `.inc`의 따옴표·역슬래시·`\n`과 전처리 지시문도 포함해. 중간 상태에서는 두 보드의 메시지 형식이 다를 수 있어.

| 순서 | 파일 | 원본 교체 시작 행 |
|---|---|---|
| 1 | [shared/ground_pi.h](../../shared/ground_pi.h) | 97 → 58 → 8 |
| 2 | [stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) | 1471 → 1411 → 1140 → 1049 → 994 |
| 3 | [esp32_wifi_link/main/bench/bench_ws_parser.inc](../../esp32_wifi_link/main/bench/bench_ws_parser.inc) | 26 |
| 4 | [esp32_wifi_link/main/bench/bench_trial.inc](../../esp32_wifi_link/main/bench/bench_trial.inc) | 7 |
| 5 | [esp32_wifi_link/main/bench/bench_feedback.inc](../../esp32_wifi_link/main/bench/bench_feedback.inc) | 178 → 17 |
| 6 | [esp32_wifi_link/main/bench/bench_web.inc](../../esp32_wifi_link/main/bench/bench_web.inc) | 225 → 144 |
| 7 | [esp32_wifi_link/main/ui/duty_page.inc](../../esp32_wifi_link/main/ui/duty_page.inc) | 454 → 418 → 360 → 258 → 202 → 99 → 74 → 29 → 1 |

한 파일 안에서는 아래에 나온 순서대로 입력해. 각 블록에서 지정한 범위 밖의 원본은 그대로 둬.

## 1. 두 보드 공통 설정

`shared/ground_pi.h`

### 1. [ground_pi.h 97~109행](../../shared/ground_pi.h#L97-L109) · ground_prefix()

- **역할**　UART 한 줄의 맨 앞에서 시험 조건을 읽고 실제 명령이 시작하는 위치를 돌려줘.
- **연결**　STM32의 preview_intercept()와 ESP32의 unwrap_speed_reply()가 호출해. 결과는 양쪽에서 선택한 조건과 대조해.
- **변경**　G 다음이 숫자면 기존 전진이야. AA와 DD는 회전으로 읽고 한 글자만 있거나 AD처럼 섞이면 거부해.
- **교체 범위**　원본 97~109행 전체를 교체해. 앞의 ground_field()와 파일 끝 #endif 부분은 유지해.

```c
static inline const char *ground_prefix(const char *line, ground_profile_t *out)
{
    *out = (ground_profile_t){0};
    if (*line != 'G') return line;
    ++line;
    char turn = 0;
    if (*line == 'A' || *line == 'D') {
        turn = *line++;
        if (*line++ != turn) return NULL;
    }
    unsigned seconds, cps, limit;
    if (!ground_field(&line, &seconds) || !ground_field(&line, &cps) ||
        !ground_field(&line, &limit)) return NULL;
    const ground_profile_t p = {seconds, (int)cps, limit, turn};
    if (!ground_valid(p)) return NULL;
    *out = p;
    return line;
}
```

### 2. [ground_pi.h 58~66행](../../shared/ground_pi.h#L58-L66) · ground_valid() · ground_sign() · ground_same()

- **역할**　허용할 조건과 좌우별 방향, 두 요청이 같은 시험인지 판단하는 기준을 한곳에 둬.
- **연결**　양쪽 보드의 입력 검사와 PWM 계산이 이 함수들을 써. side 0은 왼쪽, 1은 오른쪽이야.
- **변경**　회전에는 지정된 속도와 시간만 허용해. 선택한 쪽의 부호는 −1이고 나머지는 +1이야. 속도와 시간이 같아도 방향이 달라지면 다른 시험으로 처리해.
- **교체 범위**　원본 58~66행 전체를 교체해. 바로 위 ground_count_limit()과 아래 ground_ms() 부분은 유지해.

```c
static inline bool ground_valid(ground_profile_t p)
{
    if (p.turn && ((p.turn != 'A' && p.turn != 'D') ||
                   p.seconds != GROUND_TURN_SECONDS || p.cps != GROUND_TURN_CPS))
        return false;
    return p.limit > 0 && p.limit <= ground_count_limit(p.seconds, p.cps);
}

static inline int ground_sign(ground_profile_t p, unsigned side)
{
    return (p.turn == 'A' && side == 0U) || (p.turn == 'D' && side == 1U) ? -1 : 1;
}

static inline bool ground_same(ground_profile_t a, ground_profile_t b)
{
    return a.turn == b.turn && a.seconds == b.seconds && a.cps == b.cps && a.limit == b.limit;
}
```

### 3. [ground_pi.h 8~16행](../../shared/ground_pi.h#L8-L16) · ground_profile_t · GROUND_TRIAL_TAG · GROUND_TRIAL_ARGS

- **역할**　한 번의 시험에서 두 보드가 공유할 값을 정하고 UART 표기로 바꿔.
- **연결**　parse_ground_selection()이 채워. advance_bench_trial()과 send_trial_reply(), check_keep_prefix()가 같은 형식을 사용해.
- **변경**　turn이 0인 전진의 기존 문자를 보존해. 회전 문자를 두 번 넣어서 한 글자가 빠지거나 바뀌면 거부할 수 있게 해. 회전 속도와 시간은 화면도 이 상수를 읽어.
- **교체 범위**　원본 8~16행 전체를 교체해. 위쪽 include와 바로 아래 enum 부분은 유지해.

```c
/* Both boards and the page use the same permitted pivot profile. */
#define GROUND_TURN_CPS 400
#define GROUND_TURN_SECONDS 5
typedef struct {
    unsigned seconds;
    int cps;
    unsigned limit;
    char turn; /* 0 straight, A counterclockwise, D clockwise */
} ground_profile_t;

/* Keep G5,... unchanged. One damaged turn letter must not swap directions. */
#define GROUND_TRIAL_TAG "G%s%u,%d,%u,"
#define GROUND_TRIAL_ARGS(p) \
    ((p).turn == 'A' ? "AA" : (p).turn == 'D' ? "DD" : (p).turn ? "XX" : ""), \
    (p).seconds, (p).cps, (p).limit
```

## 2. STM32 입력과 모터 출력

`stm32_uart_mvp/Core/Src/uart_mvp_protocol.c`

### 4. [uart_mvp_protocol.c 1471~1475행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1471-L1475) · apply_motor_output() · 최종 출력 검사

- **역할**　계산한 좌우 PWM을 실제 모터에 반영할지 결정해.
- **연결**　preview_poll()이 넘긴 두 출력과 시험 조건을 대조한 뒤 motor_output_set_signed() 또는 abort_on_output_fault()로 이어져.
- **변경**　양쪽 모두 양수여야 했던 자리에 각 방향을 곱한 결과가 1~100인지 확인해. 하나라도 잘못되면 두 출력을 중단해.
- **교체 범위**　원본 1471~1475행 전체를 교체해. 위쪽 거리 검사와 아래쪽 수신 중 검사부터 모터 쓰기까지 부분은 유지해.

```c
        const int along_left = ground_sign(trial_profile, 0) * left;
        const int along_right = ground_sign(trial_profile, 1) * right;
        if (next.phase != DUTY_RUN || !ground_valid(trial_profile) ||
            along_left <= 0 || along_left > 100 || along_right <= 0 || along_right > 100) {
            abort_on_output_fault(OUTPUT_FAULT_RANGE, left, right, &check, tick);
            return false;
        }
```

### 5. [uart_mvp_protocol.c 1411~1415행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1411-L1415) · apply_motor_output() · 유지 명령 대기

- **역할**　유지 명령이 도착하는 동안 표본이 바뀌었는지 살핀 뒤 출력을 갱신해.
- **연결**　preview_poll()에서 넘어온 이전 PI 표본과 STM32의 현재 원본 CPS를 비교해. 다르면 bench_fault()가 받아.
- **변경**　PI가 저장한 진행 방향 속도와 원본 속도의 기준을 맞춰. 왼쪽 −400과 내부 +400을 같은 측정으로 판단해. 곱하기 전에 넓은 정수형으로 바꿔.
- **교체 범위**　원본 1411~1415행 전체를 교체해. 위의 window_sample 저장과 아래의 proposed.tracking 조건 부분은 유지해.

```c
    if (speed.waiting_keep && proposed.tracking &&
        (speed.loop.last.cps[0] != (int64_t)s_left_cps * ground_sign(trial_profile, 0) ||
         speed.loop.last.cps[1] != (int64_t)s_right_cps * ground_sign(trial_profile, 1))) {
        bench_fault(DUTY_SAMPLE, 0U, now);
        return false;
    }
```

### 6. [uart_mvp_protocol.c 1140~1149행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1140-L1149) · abort_on_output_fault()

- **역할**　출력 오류가 발생한 위치와 요청값, 직전 적용값을 보존하고 시험을 닫아.
- **연결**　bench_fault()와 apply_motor_output()이 오류 위치와 직전 표본을 넘겨. send_trial_reply()가 ESP32에 중단 원인을 알려 줘.
- **변경**　PI에서 방향을 바꿔 둔 정상 범위의 직전 PWM을 물리 부호로 되돌려. 요청 PWM은 이미 실제 부호를 갖고 있어.
- **교체 범위**　원본 1140~1149행 전체를 교체해. 위의 OUTPUT_FAULT 열거형과 아래의 bench_fault() 부분은 유지해.

```c
static void abort_on_output_fault(unsigned site, int16_t left, int16_t right,
                            const duty_input_t *before, uint32_t now)
{
    /* The diagnostic uses the physical PWM just before the attempted update. */
    int applied[2] = {before->applied[0], before->applied[1]};
    for (unsigned i = 0; i < 2; ++i) {
        if (applied[i] >= -100 && applied[i] <= 100)
            applied[i] *= ground_sign(trial_profile, i);
    }
    preview_close();
    send_trial_reply("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=0,t_ms=%lu,"
            "site=%u,ql=%d,qr=%d,al=%d,ar=%d\n",
            (unsigned long)preview.arm, (unsigned long)preview.seq,
            (unsigned)DUTY_OUTPUT, (unsigned long)now, site,
            (int)left, (int)right, applied[0], applied[1]);
}
```

### 7. [uart_mvp_protocol.c 1049~1065행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1049-L1065) · preview_input() · trial_profile 선언 이동

- **역할**　같은 시점의 엔코더·모터 출력·허가 상태로 제어용 표본을 만들어.
- **연결**　preview_message()와 preview_poll()이 사용해. predict_trial_state()가 이 표본으로 출발과 PI를 판단하고 check_ground_limits()가 이동량을 비교해.
- **변경**　후진 쪽의 복사본만 뒤집어. 부호 반전이 불가능한 최솟값이나 범위를 벗어난 출력은 거부해. 기존 trial_profile 선언은 다음 블록으로 옮기므로 여기서 지워야 해.
- **교체 범위**　원본 1049~1065행 전체를 교체해. 함수 시작부터 sample 초기화 끝까지와 아래의 static unsigned speed_report_count 선언 부분은 유지해.

```c
    /* Only normalize the controller's private sample. Wrong-way motion
     * remains negative. TEL, DRIVE and the stored encoder sample stay physical. */
    if (speed.enabled && trial_profile.turn) {
        const unsigned i = ground_sign(trial_profile, 0) < 0 ? 0U : 1U;
        if (!ground_valid(trial_profile) || sample.count[i] == INT64_MIN ||
            sample.cps[i] == INT32_MIN || sample.applied[i] < -100 || sample.applied[i] > 100) {
            sample.valid = false;
        } else {
            sample.count[i] = -sample.count[i];
            sample.cps[i] = -sample.cps[i];
            sample.applied[i] = (int16_t)-sample.applied[i];
        }
    } else if (tracks_opposed(preview.track_pair)) {
        if (sample.count[1] == INT64_MIN || sample.cps[1] == INT32_MIN ||
            sample.applied[1] < -90 || sample.applied[1] > 90) {
            sample.valid = false;
        } else {
            sample.count[1] = -sample.count[1];
            sample.cps[1] = -sample.cps[1];
            sample.applied[1] = right_track_pwm(sample.applied[1]);
        }
    }
    return sample;
}

/* Keep the report count available after preview_close clears the loop. */
```

### 8. [uart_mvp_protocol.c 994~999행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L994-L999) · trial_profile · expected_track_pwm()

- **역할**　지금 모터에 걸려 있어야 할 좌우 출력을 구해.
- **연결**　preview_message()가 고정한 조건과 출발 요청 또는 PI 결과를 받아. preview_ready()와 apply_motor_output()이 이 값을 써.
- **변경**　trial_profile을 이 함수 위로 옮겨. 출발과 보정 모두 같은 방향 부호를 사용해서 역방향 궤도가 처음부터 올바른 쪽으로 돌게 해.
- **교체 범위**　원본 994~999행 전체를 교체해. 위의 uart_mvp_speed_snapshot()과 아래의 preview_close() 부분은 유지해.

```c
/* Freeze the physical direction at SELECT through the terminal reply. */
static ground_profile_t trial_profile;

static inline int16_t expected_track_pwm(const duty_trial_t *t, const speed_trial_t *s, unsigned side)
{
    const int16_t level = s->tracking ? s->loop.result.pm[side] :
                          duty_output(t->plan.target, side, t->request);
    if (s->enabled) return (int16_t)(ground_sign(trial_profile, side) * level);
    return side == 1U ? right_track_pwm(level) : level;
}
```

## 3. ESP32 화면 명령 해석

`esp32_wifi_link/main/bench/bench_ws_parser.inc`

### 9. [bench_ws_parser.inc 26~40행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L26-L40) · parse_ground_selection()

- **역할**　브라우저의 구동 요청을 한 번의 시험 계획으로 읽어.
- **연결**　pv_receive()가 parse_bench_ws_message()를 통해 호출해. bench_plan_valid()를 통과한 계획만 이후 소유권 검사로 넘어가.
- **변경**　F와 PI_GROUND, A와 PI_LEFT, D와 PI_RIGHT만 짝으로 받아. 방향을 따로 저장해서 기존 단일 속도 계산을 계속 써.
- **교체 범위**　원본 26~40행 전체를 교체해. 위의 take_u32_field()와 아래의 parse_bench_ws_message() 부분은 유지해.

```c
static bool parse_ground_selection(const char **cursor, dp_plan_t *plan)
{
    uint32_t goal_cps, seconds, limit;
    char turn = 0;
    if (take_literal(cursor, ",d=A")) turn = 'A';
    else if (take_literal(cursor, ",d=D")) turn = 'D';
    else if (!take_literal(cursor, ",d=F")) return false;

    const char *label = turn == 'A' ? "PI_LEFT" : turn == 'D' ? "PI_RIGHT" : BENCH_PI_LABEL;
    if (!take_u32_field(cursor, ",cps=", &goal_cps) || goal_cps > INT32_MAX ||
        !take_u32_field(cursor, ",sec=", &seconds) ||
        !take_u32_field(cursor, ",limit=", &limit) ||
        !take_literal(cursor, ",start=90,ctl=") || !take_literal(cursor, label)) return false;

    *plan = (dp_plan_t){
        .mode = DP_DOWN, .target = DP_BOTH, .direction = 1,
        .low = 90, .high = 90, .step = 1, .ctl = SPEED_MODE_PI,
        .ground = {.cps = (int)goal_cps, .seconds = seconds, .limit = limit, .turn = turn}
    };
    return bench_plan_valid(*plan);
}
```

## 4. ESP32 기록 자료형

`esp32_wifi_link/main/bench/bench_trial.inc`

### 10. [bench_trial.inc 7~11행](../../esp32_wifi_link/main/bench/bench_trial.inc#L7-L11) · room_row_t

- **역할**　PI가 한 번 계산한 시간·목표·측정값·PWM 한 쌍을 담는 자료형이야.
- **연결**　accept_speed_report()가 한 행을 기록하고 pv_snapshot()과 room_csv_get()이 읽어.
- **변경**　목표와 PWM을 부호 있는 정수로 바꿔. 예를 들어 −90이 166으로 저장되는 것을 막아. 시각과 원본 번호는 양수로 유지해.
- **교체 범위**　원본 7~11행 전체를 교체해. 위의 dp_phase_t와 아래의 dp 상태 구조체 부분은 유지해.

```c
typedef struct {
    int32_t lc, rc;
    uint16_t ms, applied;
    int16_t left, right;
    uint8_t source;
    int8_t lp, rp;
} room_row_t;
```

## 5. ESP32 방향 검증

`esp32_wifi_link/main/bench/bench_feedback.inc`

### 11. [bench_feedback.inc 178~187행](../../esp32_wifi_link/main/bench/bench_feedback.inc#L178-L187) · bench_output_matches()

- **역할**　STM32가 보낸 출력이 현재 단계에서 허용되는 값인지 검사해.
- **연결**　accept_bench_telemetry()와 speed_output_matches()가 TEL과 요청 단계값을 넘겨. 불일치는 취소 처리로 이어져.
- **변경**　회전인 경우 좌우 시작 PWM을 따로 비교해. 정지 요청 0은 부호와 무관하게 양쪽 모두 0이어야 해.
- **교체 범위**　원본 178~187행 전체를 교체해. 위의 accept_bench_reply()와 아래의 accept_bench_telemetry() 부분은 유지해.

```c
static bool bench_output_matches(const stm_telemetry_t *t, int level)
{
    switch (dp.plan.target) {
    case DP_LEFT: return t->left_pwm==level && !t->right_pwm && !t->right_cps;
    case DP_RIGHT: return t->right_pwm==level && !t->left_pwm && !t->left_cps;
    case DP_BOTH:
        if (dp.plan.ground.turn)
            return t->left_pwm == ground_sign(dp.plan.ground, 0) * level &&
                   t->right_pwm == ground_sign(dp.plan.ground, 1) * level;
        return t->left_pwm == level &&
               t->right_pwm == (tracks_opposed(dp.plan.track_pair) ? -level : level);
    default: return false;
    }
}
```

### 12. [bench_feedback.inc 17~61행](../../esp32_wifi_link/main/bench/bench_feedback.inc#L17-L61) · accept_speed_report()

- **역할**　PI 보고 한 건의 순서·시각·범위·방향을 확인한 뒤 표에 한 번만 기록해.
- **연결**　accept_bench_reply()가 DRIVE를 전달해. speed_output_matches()가 이전과 현재 출력으로 TEL을 대조하고 pv_snapshot()이 기록을 전달해.
- **변경**　좌우별 속도와 PWM의 부호를 살펴. 목표와 실제 출력은 부호를 보존해 저장하고 처음 비교할 출발 PWM에도 같은 부호를 넣어. −100과 +100을 모두 상한 도달로 세.
- **교체 범위**　원본 17~61행 전체를 교체해. 위의 speed_output_matches()와 아래의 unwrap_speed_reply() 부분은 유지해.

```c
static bool accept_speed_report(const char *line, uint32_t tick_ms)
{
    int32_t left_cps, right_cps, left_permille, right_permille;
    const int ls = ground_sign(dp.plan.ground, 0);
    const int rs = ground_sign(dp.plan.ground, 1);
    if (dp.corrections && !dp.witnessed) return false;
    if (dp.phase != DP_KEEP1 || dp.points != 1U || dp.failure ||
        tick_ms - dp.point_tick < GROUND_FIRST_MS || tick_ms - dp.point_tick >= ground_ms(dp.plan.ground) ||
        tick_ms - dp.last_ack_tick > INT32_MAX ||
        (dp.corrections && (tick_ms - dp.correction_ms < 100U || tick_ms - dp.correction_ms > 120U)) ||
        !stm_parse_i32_field(line,"lc=",&left_cps) || !stm_parse_i32_field(line,"rc=",&right_cps) ||
        !stm_parse_i32_field(line,"lp=",&left_permille) || !stm_parse_i32_field(line,"rp=",&right_permille) ||
        left_cps <= -1000 || left_cps >= 1000 || right_cps <= -1000 || right_cps >= 1000 ||
        left_permille < -100 || left_permille > 100 || right_permille < -100 || right_permille > 100 ||
        ls * left_cps <= 0 || rs * right_cps <= 0 ||
        ls * left_permille <= 0 || rs * right_permille <= 0) return false;
    char canonical[128];
    int n;
    const uint32_t elapsed_ms = tick_ms - dp.first_pwm_ms;
    uint32_t applied_ms;
    if (dp.plan.ctl != SPEED_MODE_PI || !ground_valid(dp.plan.ground) ||
        elapsed_ms >= ground_ms(dp.plan.ground) || dp.corrections >= ground_report_limit(dp.plan.ground) ||
        dp.corrections >= sizeof dp.rows / sizeof dp.rows[0] ||
        !stm_parse_u32_field(line, "at=", &applied_ms) ||
        applied_ms - tick_ms > 20U || applied_ms - dp.first_pwm_ms >= ground_ms(dp.plan.ground)) return false;
    n = snprintf(canonical, sizeof canonical,
        "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
        ",rp=%" PRIi32 ",at=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U, left_cps, right_cps, left_permille, right_permille, applied_ms, tick_ms);
    if (n <= 0 || (size_t)n >= sizeof canonical || strcmp(line, canonical)) return false;
    dp.rows[dp.corrections] = (room_row_t){left_cps, right_cps, (uint16_t)elapsed_ms,
        (uint16_t)(applied_ms-dp.first_pwm_ms),
        (int16_t)(ls * dp.plan.ground.cps), (int16_t)(rs * dp.plan.ground.cps),
        0, (int8_t)left_permille, (int8_t)right_permille};
    dp.previous_left_permille = dp.corrections ? dp.left_permille : ls * dp.point_value;
    dp.previous_right_permille = dp.corrections ? dp.right_permille : rs * dp.point_value;
    dp.left_cps = left_cps;
    dp.right_cps = right_cps;
    dp.left_permille = left_permille;
    dp.right_permille = right_permille;
    dp.correction_ms = tick_ms;
    dp.witnessed = false;
    /* Count accepted DRIVE reports once, regardless of browser refresh rate. */
    if (ls * left_permille == 100) ++dp.cap_left;
    if (rs * right_permille == 100) ++dp.cap_right;
    ++dp.corrections;
    return true;
}
```

## 6. ESP32 화면 응답과 CSV

`esp32_wifi_link/main/bench/bench_web.inc`

### 13. [bench_web.inc 225~231행](../../esp32_wifi_link/main/bench/bench_web.inc#L225-L231) · room_csv_get()

- **역할**　종료 후 요청된 CSV를 행 단위로 내보내는 기존 함수야.
- **연결**　복사해 둔 room_row_t에서 값을 읽어 httpd_resp_send_chunk()로 보내. 일반 PC 저장은 JSON을 사용해.
- **변경**　목표와 PWM을 부호 있는 십진수로 출력해. 음수가 큰 양수로 변환되지 않게 해.
- **교체 범위**　원본 225~231행 전체를 교체해. 위의 행 선택과 아래의 길이 검사 및 전송 부분은 유지해.

```c
        char line[160];
        int n = snprintf(line, sizeof line,
            "%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%s,%" PRIu32
            ",%u,%u,%u,%u,%u,%d,%d,%" PRIi32 ",%" PRIi32 ",%d,%d\n",
            s_boot_id, session, sel, arm, pass ? "PASS" : "ABORTED", first, count, i+1U,
            (unsigned)r.ms, (unsigned)r.applied, (unsigned)r.source, (int)r.left,
            (int)r.right, r.lc, r.rc, (int)r.lp, (int)r.rp);
```

### 14. [bench_web.inc 144~172행](../../esp32_wifi_link/main/bench/bench_web.inc#L144-L172) · pv_snapshot()

- **역할**　브라우저에 현재 시험 조건과 최신 PI 보고를 담은 상태를 만들어 보내.
- **연결**　화면 연결의 상태 전송 코드가 호출해. preview_owner의 계획과 dp.rows를 읽고 브라우저의 receive()가 대조해.
- **변경**　motion에 W·A·D를 넣어 시작 요청과 응답이 같은지 확인할 수 있게 해. 최신 두 행의 PWM은 음수도 그대로 보내. 시간과 목표는 이전 숫자 형식을 유지해.
- **교체 범위**　원본 144~172행 전체를 교체해. 위의 tracks 조건과 아래의 추가 상태 작성 및 버퍼 검사 부분은 유지해.

```c
    if (preview_owner.plan.ground.cps && len>0 && (size_t)len<size) {
        const ground_profile_t p = preview_owner.plan.ground;
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"motion\":\"%c\",\"seconds\":%u,\"goal\":%d,\"limit\":%u,\"updates\":%u,\"ctl\":\"%s\"}",
            p.turn ? p.turn : 'W', p.seconds, p.cps, p.limit,
            pv_public.corrections,bench_mode_label(preview_owner.plan.ctl));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (preview_owner.plan.ctl == SPEED_MODE_PI && s->id == preview_owner.session &&
        len > 0 && (size_t)len < size) {
        const unsigned count = pv_public.corrections;
        if (count > ground_report_limit(preview_owner.plan.ground)) len = -1;
        else {
            size_t room = size - (size_t)len + 1U;
            int more = snprintf(dst + len - 1, room, ",\"g\":[%" PRIu32 ",%" PRIu32 "]}",
                                count ? dp.base + 1U : 0U, count ? dp.first_pwm_ms : 0U);
            if (more <= 0 || (size_t)more >= room) len = -1;
            else len += more - 1;
            for (unsigned i = count > 2U ? count - 2U : 0U; i < count && len > 1; ++i) {
                room_row_t r = dp.rows[i];
                room = size - (size_t)len + 2U;
                more = snprintf(dst + len - 2, room,
                    ",[%u,%u,%" PRIi32 ",%" PRIi32 ",%d,%d]]}",
                    (unsigned)r.ms, (unsigned)r.applied, r.lc, r.rc,
                    (int)r.lp, (int)r.rp);
                if (more <= 0 || (size_t)more >= room) len = -1;
                else len += more - 2;
            }
        }
```

## 7. ESP32에 담는 브라우저 화면

`esp32_wifi_link/main/ui/duty_page.inc`

### 15. [duty_page.inc 454~472행](../../esp32_wifi_link/main/ui/duty_page.inc#L454-L472) · configure() · keydown 처리

- **역할**　설정 입력을 화면에 반영하고 사용자가 준비한 동작의 키를 누를 때 한 번만 시작을 요청해.
- **연결**　mount()와 폼 입력이 configure()를 호출해. 준비 버튼이 고정한 picked를 키 처리기가 읽고 send()를 통해 ESP32로 전달해.
- **변경**　회전 선택 시 목표와 시간을 자동으로 채우고 잠가. 처음 화면이 열릴 때도 같은 규칙을 적용해. 키와 방향 이름을 한 쌍으로 보내고 저장 정보에 동작도 남겨.
- **교체 범위**　원본 454~472행 전체를 교체해. 위의 준비 버튼 처리와 아래의 키 처리 닫는 줄 및 keyup 처리 부분은 유지해.

```c
    "  function configure(e){\n"
    "    if(stage!=='idle')return;\n"
    "    if(!e || e.target===$('motion')){\n"
    "      const turn=$('motion').value!=='W';\n"
    "      $('goal').disabled=$('seconds').disabled=turn;\n"
    "      if(turn){$('goal').value=turnCps;$('seconds').value=turnSeconds}\n"
    "    }\n"
    "    controls();\n"
    "  }\n"
    "  $('form').oninput=configure;\n"
    "  $('stop').onclick=release;\n"
    "  addEventListener('keydown',e=>{\n"
    "    if(stage!=='primed' && stage!=='running')return;\n"
    "    e.preventDefault();\n"
    "    if(e.code!=='Key'+picked.key || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey || e.isComposing)return release('다른 키 입력');\n"
    "    if(stage==='running'){\n"
    "      if(now()-lastKey>=1200 || !e.repeat)return release('키 반복 끊김');\n"
    "      lastKey=now();return;\n"
    "    }\n"
    "    if(e.repeat || stage!=='primed')return;\n"
    "    lastKey=now();\n"
    "    if(!fresh() || document.hidden || !document.hasFocus() || state.phase!=='READY')return release();\n"
    "    stage='running'; start=lastHold=now(); lastTicket=state.ticket;\n"
    "    selection=request+1;\n"
    "    show('구동 시험 중',picked.key+' 키를 유지해 줘.');controls();\n"
    "    Object.assign(log,{surface:picked.surface,motion:picked.key,goal:picked.goal,seconds:picked.seconds,limit:picked.limit,boot:state.boot,session:state.session,sel:selection});\n"
    "    const dir=picked.key==='W'?'F':picked.key;\n"
    "    const label=dir==='A'?'PI_LEFT':dir==='D'?'PI_RIGHT':'PI_GROUND';\n"
    "    send('GROUND',',k='+state.ticket+',d='+dir+',cps='+picked.goal+',sec='+picked.seconds+',limit='+picked.limit+',start=90,ctl='+label);\n"
```

### 16. [duty_page.inc 418행](../../esp32_wifi_link/main/ui/duty_page.inc#L418-L418) · receive() · 완료 표시

- **역할**　한 번의 요청이 정상적으로 끝났는지 판정하고 완료한 출발 출력을 보여 줘.
- **연결**　PASS 검사 뒤 x.proposed와 선택한 방향을 pair()에 넘겨 value 영역을 채워.
- **변경**　보드가 보고한 출발 크기 90에 좌우 부호를 붙여. 정지 상태의 현재 PWM과는 다른 항목이야.
- **교체 범위**　원본 418행 전체를 교체해. 앞의 PASS 판정과 뒤의 lateReply 분기 부분은 유지해.

```c
    "      if(!picked.seek)$('value').textContent=pair(picked,x.proposed);\n"
```

### 17. [duty_page.inc 360~393행](../../esp32_wifi_link/main/ui/duty_page.inc#L360-L393) · receive() · 상태와 보고 검증

- **역할**　수신한 상태가 이번 시험의 것이고 누락 없이 이어지는지 검사해.
- **연결**　collectTrialData()가 전달한 상태와 고정한 picked를 비교해. 문제는 invalid()로, 정상 기록은 rows와 진행 표시로 넘겨.
- **변경**　motion·방향별 CPS와 PWM·상한 횟수가 맞아야 채택해. 시각은 양수 범위, 출력과 속도는 부호 있는 정수로 검사해. 방향이 바뀐 응답으로 완료를 표시하지 않아.
- **교체 범위**　원본 360~393행 전체를 교체해. 위의 소유권 확인과 아래의 finalAt 검사 부분은 유지해.

```c
    "    if(x.motion!==picked.key || x.tracks!==picked.tracks)return invalid('좌우 방향 응답 불일치');\n"
    "    if(x.target!==picked.target)return invalid('구동할 궤도가 선택과 달라.');\n"
    "    if(x.phase==='UNCONFIRMED'){\n"
    "      const why=['stopped','no_start','reverse','motion_unknown','idle_moved',\n"
    "                 'output','model_guard','rx_start','rx_attach','rx_update'].includes(x.reason)\n"
    "        ? abortHint(x)+' · ' : '';\n"
    "      return end('정지 미확인',why+'정지 근거 부족 · 재시도 금지');\n"
    "    }\n"
    "    const n=x.updates,g=x.g;\n"
    "    if(x.ctl!==picked.ctl || x.goal!==picked.goal || x.seconds!==picked.seconds || x.limit!==picked.limit || 'path' in x || 'goalR' in x ||\n"
    "       !uint(n) || n<lastUpdate || n>picked.reports || !Array.isArray(g) ||\n"
    "       g.length!==2+Math.min(n,2) || !uint(g[0]) || !uint(g[1]) ||\n"
    "       (!n && (g[0] || g[1])) || (n && !g[0]))return invalid('시험 정보 불일치');\n"
    "    if(n){\n"
    "      const id=g[0]+'/'+g[1];\n"
    "      if(pairId && pairId!==id)return invalid('출발 정보 변경');\n"
    "      pairId=id;\n"
    "    }\n"
    "    for(let k=2;k<g.length;k++){\n"
    "      const i=n-g.length+k,r=g[k];\n"
    "      if(i>rows.length || !Array.isArray(r) || r.length!==6 || !uint(r[0]) || !uint(r[1]) || !r.every(Number.isInteger))\n"
    "        return invalid('보정 기록 누락');\n"
    "      const [ms,at,l,rgt,lp,rp]=r;\n"
    "      if(ms<300 || at<ms || at-ms>20 || at>=picked.ms || Math.abs(l)>=1000 || Math.abs(rgt)>=1000 ||\n"
    "         picked.ls*l<=0 || picked.rs*rgt<=0 || picked.ls*lp<=0 || picked.rs*rp<=0 ||\n"
    "         Math.abs(lp)>100 || Math.abs(rp)>100 ||\n"
    "         (i && (ms-rows[i-1][0]<100 || ms-rows[i-1][0]>120)) ||\n"
    "         (rows[i] && r.some((v,j)=>v!==rows[i][j])))return invalid('보정 기록 불일치');\n"
    "      rows[i]=r;\n"
    "    }\n"
    "    if(x.capL!==rows.filter(r=>Math.abs(r[4])===100).length ||\n"
    "       x.capR!==rows.filter(r=>Math.abs(r[5])===100).length ||\n"
    "       (x.phase==='PASS' && (!n || rows[n-1][0]<picked.ms-120)))return invalid('종료 기록 불일치');\n"
    "    lastUpdate=n;\n"
    "    $('compare').textContent='PI · '+picked.key+' · '+goals(picked)+' CPS · '+x.seconds+'초 · '+x.limit+'카운트 · 보고 '+n+'회 · 10% 출력 좌 '+x.capL+'회 / 우 '+x.capR+'회';\n"
```

### 18. [duty_page.inc 258행](../../esp32_wifi_link/main/ui/duty_page.inc#L258-L258) · end() · 파일 이름

- **역할**　마지막 상태를 고정하고 PC에 저장할 JSON 링크를 만들어.
- **연결**　종료 처리기가 log와 selection을 받아 저장 링크의 download 속성에 이름을 넣어.
- **변경**　제자리 회전은 파일 이름에 A 또는 D를 붙여. 전진은 기존 이름을 유지해. 실제 판독에는 JSON의 motion을 써.
- **교체 범위**　원본 258행 전체를 교체해. 위의 link.id와 아래의 link.href 부분은 유지해.

```c
    "      link.download='ground119-'+log.surface+'-'+(log.motion==='W'?'':log.motion+'-')+log.goal+'cps-'+log.seconds+'s-'+log.limit+'ct-'+log.boot+'-'+log.session+'-'+selection+'.json';\n"
```

### 19. [duty_page.inc 202~221행](../../esp32_wifi_link/main/ui/duty_page.inc#L202-L221) · progress() · controls()

- **역할**　진행 단계와 입력 조건을 표시하고 준비 버튼의 사용 가능 여부를 정해.
- **연결**　receive()와 configure()가 호출해. 현재 단계 또는 선택한 계획을 읽어 next·plan·arm을 갱신해.
- **변경**　좌우 요청 PWM을 표시하고 준비 전 키·목표·출발 부호를 같이 보여 줘. 준비 조건과 한도 계산식은 유지해.
- **교체 범위**　원본 202~221행 전체를 교체해. 위의 searchProgress 검사와 아래의 통신 기록 부분 부분은 유지해.

```c
    "  if(x.index>seen){\n"
    "    seen=x.index;\n"
    "    $('next').textContent=pair(picked,value);\n"
    "    $('counter').textContent=seen+' / '+count;\n"
    "  }\n"
    "  return true;\n"
    "}\n"
    "\n"
    "  function controls(){\n"
    "    const p=picked || plan();\n"
    "    const max=countCeiling(Number($('goal').value),Number($('seconds').value));\n"
    "    $('limit').placeholder=max?'자동 · '+max:'자동';\n"
    "    $('range').textContent=max?'한쪽이 도달하면 양쪽 정지 · 비워 두면 자동 · 1~'+max+' 입력':'속도와 시간을 고르면 한도가 표시돼.';\n"
    "    $('plan').textContent=p?p.key+' · '+goals(p)+' CPS · 출발 '+pair(p,p.value)+' · '+p.seconds+'초 · '+p.limit+'카운트':\n"
    "      (max && $('surface').value?'카운트 한도를 확인해 줘.':'장소, 목표 속도와 시간을 선택해 줘.');\n"
    "    $('form').disabled=stage!=='idle';\n"
    "    $('arm').disabled=!(stage==='idle' && p && fresh() && state.phase==='READY' && state.ticket>0);\n"
    "    $('stop').disabled=!['primed','running'].includes(stage);\n"
    "  }\n"
```

### 20. [duty_page.inc 99~117행](../../esp32_wifi_link/main/ui/duty_page.inc#L99-L117) · outputMatches() · mount()의 기록 초기화

- **역할**　구동 중 상태의 출력이 선택한 방향인지 보고, 탭마다 별도의 저장 공간을 만들어.
- **연결**　fresh()가 outputMatches()를 호출해. mount()에서 만든 log를 collectTrialData()와 end()가 사용해.
- **변경**　양쪽 0 또는 좌우별 허용 부호와 100‰ 이내의 출력을 확인해. JSON 형식 번호 119는 보존하고 화면 번호를 145로 기록해.
- **교체 범위**　원본 99~117행 전체를 교체해. 위의 picked.tracks 분기와 아래의 pairId 선언 부분은 유지해.

```c
    "    if(picked.ctl){\n"
    "      return (x.left===0 && x.right===0) ||\n"
    "        (Math.sign(x.left)===picked.ls && Math.sign(x.right)===picked.rs &&\n"
    "         Math.abs(x.left)<=100 && Math.abs(x.right)<=100);\n"
    "    }\n"
    "    if(picked.target===1 && (x.right || x.rc))return false;\n"
    "    if(picked.target===2 && (x.left || x.lc))return false;\n"
    "    if(!picked.target && x.left!==x.right)return false;\n"
    "    const v=picked.target===2?x.right:x.left;\n"
    "    return !v || Math.sign(v)===(picked.d==='F'?1:-1);\n"
    "  }\n"
    "  function show(title,hint){\n"
    "    $('phase').textContent=title;\n"
    "    $('hint').textContent=hint;\n"
    "  }\n"
    "// The operator tab validates progress independently from the UART parser.\n"
    "let lastUpdate=0,seen=0,lastKey=-Infinity,releaseCause='';\n"
    "  let lateReply='',finalAt=null,releasePending=false;\n"
    "  const rows=[], log={version:119,ui:145,states:[],telemetry:[],overflow:false};\n"
```

### 21. [duty_page.inc 74~86행](../../esp32_wifi_link/main/ui/duty_page.inc#L74-L86) · plan() · goals() · pair()

- **역할**　사용자가 선택한 장소·동작·속도·시간·한도를 실행할 계획으로 묶고 표시할 문구를 만들어.
- **연결**　controls()와 준비 버튼이 plan()을 호출해. 준비가 끝나면 picked에 고정하고 키 처리와 결과 검증에 써.
- **변경**　공통 헤더에서 회전 조건을 읽어. A는 왼쪽, D는 오른쪽에 −1을 저장해. d는 공통 단계의 크기를 계산할 때 쓰는 F로 유지해. 실제 방향은 key·ls·rs로 정해.
- **교체 범위**　원본 74~86행 전체를 교체해. 위의 countCeiling()과 아래의 mount() 시작 부분은 유지해.

```c
#define TURN_LITERAL_(n) #n
#define TURN_LITERAL(n) TURN_LITERAL_(n)
    "const turnCps=" TURN_LITERAL(GROUND_TURN_CPS) ",turnSeconds=" TURN_LITERAL(GROUND_TURN_SECONDS) ";\n"
#undef TURN_LITERAL
#undef TURN_LITERAL_
    "function plan(){\n"
    "  const surface=$('surface').value;\n"
    "  if(!['air','marble','carpet'].includes(surface))return null;\n"
    "  const goal=Number($('goal').value), seconds=Number($('seconds').value);\n"
    "  const key=$('motion').value;\n"
    "  if(!['W','A','D'].includes(key) || (key!=='W' && (goal!==turnCps || seconds!==turnSeconds)))return null;\n"
    "  const maximum=countCeiling(goal,seconds), raw=$('limit').value;\n"
    "  if(!maximum || (raw!=='' && !/^[1-9][0-9]{0,3}$/.test(raw)))return null;\n"
    "  const limit=raw===''?maximum:Number(raw);\n"
    "  if(limit>maximum)return null;\n"
    "  return {surface,ctl:'PI_GROUND',goal,seconds,limit,ms:seconds*1000,\n"
    "    reports:(seconds*1000-300)/100,key,d:'F',ls:key==='A'?-1:1,rs:key==='D'?-1:1,value:90,\n"
    "    lo:90,hi:90,step:1,target:0,down:true,restart:false,seek:false};\n"
    "}\n"
    "function goals(p){return p.key==='W'?'양쪽 '+p.goal:'좌 '+p.ls*p.goal+' / 우 '+p.rs*p.goal}\n"
    "function pair(p,v){return v?signed(p.ls*v)+' / '+signed(p.rs*v):'0‰ / 0‰'}\n"
    "function signed(n){return (n>0?'+':'−')+Math.abs(n)+'‰'}\n"
```

### 22. [duty_page.inc 29~38행](../../esp32_wifi_link/main/ui/duty_page.inc#L29-L38) · PAGE · 동작 선택 메뉴

- **역할**　ESP32가 보내는 페이지에서 장소와 시험 조건을 선택하게 해.
- **연결**　브라우저가 motion 선택기를 만들면 configure()와 plan()이 그 값을 읽어.
- **변경**　전진 W를 기본으로 두고 제자리 좌회전 A와 우회전 D를 추가해. 회전이 시간 기준으로 끝난다는 점도 표시해.
- **교체 범위**　원본 29~38행 전체를 교체해. 위의 main 시작과 아래의 기존 목표 선택지 부분은 유지해.

```c
    "<header><span>TMR　/　SENSOR-LINK 145</span><span id=\"source\">직진 · 제자리 회전</span></header>\n"
    "<h1>직진과 제자리 회전 PI</h1>\n"
    "<p>장소와 동작을 골라 줘. 회전은 시간을 기준으로 끝나. 키를 놓으면 중단해. 구동이 끝나면 먼저 안전하게 종료하고 이 탭에서 기록을 저장해.</p>\n"
    "<section><div><fieldset id=\"form\">\n"
    "<legend>측정 조건</legend>\n"
    "<label>장소<select id=\"surface\" autocomplete=\"off\">\n"
    "<option value=\"\">선택해 줘</option><option value=\"air\">공중 확인</option>\n"
    "<option value=\"marble\">대리석</option><option value=\"carpet\">카펫</option>\n"
    "</select></label>\n"
    "<label>동작<select id=\"motion\" autocomplete=\"off\">\n"
    "<option value=\"W\">전진 W</option><option value=\"A\">제자리 좌회전 A</option>\n"
    "<option value=\"D\">제자리 우회전 D</option></select></label>\n"
    "<div class=\"row\"><label>양쪽 목표 속도<select id=\"goal\" autocomplete=\"off\">\n"
```

### 23. [duty_page.inc 1~7행](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L7) · PAGE · 공통 헤더와 탭 제목

- **역할**　내장 화면을 하나의 C 문자열로 정의해.
- **연결**　wifi_link_main.c가 이 파일을 포함해. 브라우저 탭 제목과 plan()의 설정값이 여기서 만들어져.
- **변경**　공통 설정을 직접 포함해 화면을 단독으로 검사할 때도 같은 회전 조건을 사용해. 제목에 145를 표시해.
- **교체 범위**　원본 1~7행 전체를 교체해. 아래의 style 시작부터 원래 스타일 전체 부분은 유지해.

```c
#include "../../../shared/ground_pi.h"
static const char PAGE[] =
    "<!doctype html>\n"
    "<html lang=\"ko\">\n"
    "<meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'\">\n"
    "<title>TMR 145 · 직진과 제자리 회전 PI</title>\n"
```

## 저장본 대조 결과

저장한 7개 파일의 해시와 PC 검사 결과를 대조했어. 직진·회전·브라우저 검사 150건이 모두 예상과 일치했어. [기대 해시](sources.txt)는 각 파일의 교체 전·후 순서야.

PC 검사는 아래 항목을 판정해. [검사 결과와 판독 방법](../../../assets/logs/sensor_design/2026-12-21_sensor_link_145/README.md)에서 원문과 재현 명령을 볼 수 있어.

1. 기존 전진 요청은 같은 목표·한도·계산값으로 동작해야 해. 좌·우회전은 출발부터 반대 부호가 적용돼야 해.
2. 정상 모의 입력에서는 양쪽 방향 모두 5초, 보고 47회, 전환 2/2, 마지막 PWM·CPS 0이 확인돼야 해.
3. 잘못된 조합은 출발 전에 거부해야 해. 주행 중 방향이 바뀌거나 한쪽이 멎으면 양쪽 출력을 중단해야 해. 멈춤을 확인하지 못한 경우에는 성공 표시가 없어야 해.
4. 저장된 목표·속도·PWM 부호와 상한 횟수가 실제 보고와 맞아야 해. 엔코더 각도는 목표 속도 대신 출발 전후의 누적 카운트로 계산해.

PC 검사는 실제 바닥에서의 회전력이나 정지 거리를 측정하지 않아. 두 보드 빌드와 다운로드는 네가 맡아. 다음 실물 순서는 모터 전원을 분리한 상태의 화면 잠금과 S0 신호 확인 → 공중에서 한 방향씩 확인 → 지면에서 촬영이야. 이 문서로 바로 지면 구동을 시작하지 않아.
