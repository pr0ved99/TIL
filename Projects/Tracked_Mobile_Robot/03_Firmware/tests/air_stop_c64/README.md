# C-64 · 공중 단측 전진 후 정지 판정

**입력 순서**　`540db65d` 기준으로 STM32 [air48.inc](https://github.com/pr0ved99/TIL/blob/29daa81d84df6b931b57d0ffc5b2fca7293522d9/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc) 한 곳과 ESP32 [bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc) 네 곳을 1~5 순서로 바꾼다. ESP32는 파일 아래쪽부터 입력한다. 다섯 곳을 저장한 뒤 함께 대조한다. 맨 아래에 ESP32 공중 시험용 빌드 설정을 따로 적었다.

[C-63 기록](../../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c63/README.md)에서 PWM 종료 55ms 후 첫 감소, 65ms 후 두 번째 감소가 있었다. 이후 165ms에 2,296카운트, 269ms에 −20 CPS였다. 2,300에서 2,296까지의 차이는 관측값이다. 중간의 모든 표본과 실제 역방향 이동 원인은 확인하지 못했다.

**적용 범위**　공중 한쪽 전진 9%·5초에서만 쓰는 임시 후보값이다. 4카운트 이내의 실제 소폭 역방향 이동도 허용할 수 있다. 바닥 주행 허용치나 기계적 정지 시간으로 사용하지 않는다. 구동 중 역회전, 반대편 움직임, S0와 통신 이상에 대한 중단 조건은 유지한다. 구동 시간과 정지 명령 회신 시한도 그대로다.

| 순서 | 입력 전 위치 | 교체할 부분 |
|---|---|---|
| 1 | [STM32 176~190행](https://github.com/pr0ved99/TIL/blob/29daa81d84df6b931b57d0ffc5b2fca7293522d9/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L176-L190) | `air48_guard`의 역회전 판정 |
| 2 | [ESP32 200~210행](../../esp32_wifi_link/main/bench/link44.inc#L200-L210) | `link44_tel_locked`의 상태 표본 처리 |
| 3 | [ESP32 69~71행](../../esp32_wifi_link/main/bench/link44.inc#L69-L71) | `link44_begin_locked`의 시험별 초기화 |
| 4 | [ESP32 12~29행](../../esp32_wifi_link/main/bench/link44.inc#L12-L29) | `air48_telemetry_locked` 전체와 바로 위 주석 |
| 5 | [ESP32 7행](../../esp32_wifi_link/main/bench/link44.inc#L7) | `link44` 구조체 안의 기준 카운트 선언 |

표의 링크는 입력 전 위치이고 각 절의 링크는 입력 후 위치다. 2번 블록에 포함된 `#endif`는 원래 있던 줄이다. 5번까지 입력하면 `coasting`과 `peak` 선언이 완성된다. 같은 이름의 UI 파일은 수정하지 않는다.

## 1. STM32 · air48_guard

[air48.inc · air48_guard](https://github.com/pr0ved99/TIL/blob/29daa81d84df6b931b57d0ffc5b2fca7293522d9/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L176-L214)

**역할**　출력·센서·통신을 확인하고 엔코더 변화에 따라 관찰을 계속할지, 즉시 중단할지 정한다.

**연결**　5ms마다 누계가 바뀔 수 있고 속도는 약 100ms마다 바뀐다. 구동 중 마지막 속도 계산의 기준 시각과 카운트인 `window`·`baseline`을 정지 관찰까지 이어 쓴다. 이 아래의 기존 `changed || cps` 분기가 움직임이 보일 때마다 정지 대기 시작점을 갱신한다.

**변경**　출력이 이미 0인 A48_COAST에서만, REST 제안 전의 연속된 소폭 감소를 기록한다. 두 표본 모두 출력 종료 뒤여야 한다. 첫 감소는 100ms 이내, 이후 감소는 200ms 이내, 매번 정확히 1카운트, 첫 감소 직전부터 최대 4카운트다. 감소 뒤 재증가, 한 번에 2 이상 감소, 다섯 번째 감소는 중단한다. 뒤늦은 음수 속도는 같은 속도 창에서 관측한 감소량과 시간으로 계산한 값과 일치해야 한다. 속도 값이나 누계를 0으로 덮어쓰지 않는다.

**교체 범위**　`540db65d` 기준 176~190행. 함수 중간 `not_still` 바로 다음의 `if (cps < 0)`부터 기존 감소 처리의 닫는 중괄호까지다. 아래 `motor_bench_limit` 거리 검사부터 유지한다.

```c
    if (cps >= MOTOR_BENCH_MAX_CPS) return "speed";
    if (air48.phase != A48_COAST || air48.offered) {
        if (cps < 0 || count < air48.prev) return "reverse";
    } else {
        /* Both PWM values were verified zero above. A single settling
         * excursion may delay REST, never start or prolong powered motion. */
        const uint32_t age = now - air48.off;
        if (count < air48.prev) {
            const uint32_t before = air48.last_sample - air48.off;
            const uint32_t after = e.sample_ms - air48.off;
            if (!before || before >= after || after > age ||
                age > (air48.back_ms ? 200U : 100U) ||
                (uint64_t)air48.prev - (uint64_t)count != 1U) return "reverse";
            if (!air48.back_ms) {
                air48.back_ms = after;
                air48.back_prev = air48.prev;
                air48.back_cps = cps;
            }
        }
        if (air48.back_ms && (count > air48.prev ||
            (uint64_t)air48.back_prev - (uint64_t)count > 4U)) return "reverse";

        /* The 100 ms speed can lag the 5 ms counter. Accept a negative
         * window only if those exact counts explain it, then keep
         * resetting still below until the published speed is zero. */
        if (air48.left_ms != air48.window) {
            const uint32_t dt = air48.left_ms - air48.window;
            if (e.sample_ms != air48.left_ms || dt < 100U || dt > 120U) return "window";
            if (count < air48.baseline || cps < 0) {
                const uint64_t n = (uint64_t)air48.baseline - (uint64_t)count;
                if (!air48.back_ms || !n || n > 4U || cps != -(int32_t)(n * 1000U / dt))
                    return "reverse";
            }
            air48.window = air48.left_ms;
            air48.baseline = count;
        } else if (cps != air48.cps) {
            return cps < 0 ? "reverse" : "window";
        }
    }
```

## 2. ESP32 · link44_tel_locked

[link44.inc · link44_tel_locked](../../esp32_wifi_link/main/bench/link44.inc#L219-L237)

**역할**　STM32가 보낸 상태 표본을 검사한 뒤 시험 중의 이동과 출력 종료를 기록한다.

**연결**　기존 `link44_valid_locked`를 통과한 표본만 사용한다. 정지 명령 이후에는 이 코드보다 위에 있는 `air48_stopped_locked`가 종전대로 처리한다.

**변경**　구동 출력이 관측된 뒤에 처음 양쪽 PWM이 0이 되면 그 상태를 기억한다. 이후 선택한 쪽 누계의 최댓값을 보관한다. 같은 표본을 다시 검사해도 허용 범위가 늘어나지 않는다.

**교체 범위**　`540db65d` 기준 200~210행. `if (t->encoder_arm_valid) dp.witnessed = true;`부터 바로 아래의 `dp.last_tel_tick = t->t_ms;`까지다. 위의 정지 명령 처리 분기와 아래 `dp.last_tel_at = now;`는 유지한다.

```c
    if (t->encoder_arm_valid) dp.witnessed = true;
#endif
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (!link44_valid_locked(now) || t->t_ms == dp.last_tel_tick ||
        t->t_ms - dp.last_tel_tick > INT32_MAX) {
        cancel_bench_trial("link_tel");
        return;
    }
#if TMR_AIR48_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
    } else if (dp.air_motion) {
        int64_t count = link44.id.tag[3] == 'L' ? t->left_count : t->right_count;
        if (!link44.coasting || count > link44.peak) link44.peak = count;
        link44.coasting = true;
    }
#endif
    dp.last_tel_tick = t->t_ms;
```

## 3. ESP32 · link44_begin_locked

[link44.inc · link44_begin_locked](../../esp32_wifi_link/main/bench/link44.inc#L84-L90)

**역할**　시험 시작 때 좌우 엔코더 기준과 시각을 저장한다.

**연결**　같은 시험에서만 출력 종료 기록과 최댓값을 사용하도록 초기화한다.

**변경**　이전 시험의 출력 종료 표시와 최댓값을 지운다. 시험 승인과 번호 배정은 그대로 둔다.

**교체 범위**　`540db65d` 기준 69~71행. `link44.left = t->left_count;`부터 `link44.checked = now;`까지다.

```c
    link44.left = t->left_count;
    link44.right = t->right_count;
#if TMR_AIR48_ENABLED
    link44.coasting = false;
    link44.peak = 0;
#endif
    link44.checked = now;
```

## 4. ESP32 · air48_telemetry_locked

[link44.inc · air48_telemetry_locked](../../esp32_wifi_link/main/bench/link44.inc#L16-L44)

**역할**　선택한 쪽과 반대쪽의 상태가 현재 시험 단계와 맞는지 검사한다.

**연결**　ARM 번호·명령 순번과 함께 STM32 기준 시각을 쓴다. `dp.start_tick`은 PWM 시작 전 대기 진입 시각이다. 400ms 대기와 5,000ms 구동을 합치면 5,400ms다.

**변경**　이미 구동을 본 뒤 양쪽 PWM이 0이고 REST 전인 경우에만 짧은 음수 속도 보고를 관찰할 수 있다. 5,400ms 이상 5,900ms 미만의 범위는 카운트 관찰 200ms와 지연된 속도 창을 포함하는 PC 시험 후보값이다. −40 CPS는 100ms에 4카운트다. ESP32는 출력이 다시 나타나거나 관측한 최고 누계에서 4를 넘게 감소하면 거부한다. STM32가 각 표본을 따로 검사해야 한다.

**교체 범위**　`540db65d` 기준 12~29행. `#if TMR_AIR48_ENABLED` 다음 주석과 함수 전체다. 앞뒤 전처리 지시문을 유지한다.

```c
/* Observe only a powered-to-zero transition in the selected AS1 run.
 * The STM32 checks each individual count. The ESP32 sees 100 ms TEL. */
static bool air48_telemetry_locked(const stm_telemetry_t *t)
{
    const bool left = link44.id.tag[3] == 'L';
    int pwm = left ? t->left_pwm : t->right_pwm;
    int cps = left ? t->left_cps : t->right_cps;
    if (left ? t->right_pwm || t->right_cps || t->right_count != link44.right :
               t->left_pwm || t->left_cps || t->left_count != link44.left) return false;
    if ((pwm && (pwm != 90 || link44.coasting)) || cps >= MOTOR_BENCH_MAX_CPS) return false;
    if (!strcmp(t->state, "DISARMED"))
        return !dp.witnessed && (dp.phase <= DP_ARM || dp.arm_tick - t->t_ms < WIFI_CONTROL_TEL_MS) && !pwm && !cps;
    if (!t->encoder_arm_valid)
        return !dp.witnessed && dp.phase <= DP_KEEP1 && !pwm && !cps;
    if (t->encoder_arm_seq != dp.base + 1U || t->last_seq < dp.base + 1U ||
        t->last_seq > dp.base + preview_owner.echoes) return false;
    if (pwm) return dp.phase == DP_KEEP1 && !dp.quiet && cps >= 0;
    if (!dp.air_motion) return cps >= 0;

    /* Start tick precedes the 400 ms wait and 5000 ms pulse. Never
     * interpret a negative run sample as a late zero-output report. */
    const uint32_t elapsed = t->t_ms - dp.start_tick;
    const int64_t count = left ? t->left_count : t->right_count;
    if (elapsed < 5400U || elapsed >= 8000U) return false;
    if (link44.coasting && count < link44.peak &&
        (uint64_t)link44.peak - (uint64_t)count > 4U) return false;
    if (dp.quiet && cps) return false;
    return cps >= 0 || (dp.phase == DP_KEEP1 && elapsed < 5900U && cps >= -40);
}
```

## 5. ESP32 · link44 상태 구조체

[link44.inc · link44 상태 구조체](../../esp32_wifi_link/main/bench/link44.inc#L7-L11)

**역할**　시험 번호와 좌우 누계 기준을 보관한다.

**연결**　위 세 함수가 공유한다. 파일 상단의 익명 구조체 안이다.

**변경**　공중 시험 빌드에서만 출력 종료와 종료 이후 최고 누계를 추가한다.

**교체 범위**　`540db65d` 기준 7~7행. `int64_t left, right;` 한 줄만 교체한다. 바로 밑 `uint64_t checked;`는 유지한다.

```c
    int64_t left, right;
#if TMR_AIR48_ENABLED
    bool coasting;
    int64_t peak;
#endif
```

## 정지 확인과 실패 처리

1. STM32가 정해진 5초에 PWM을 끈다. 이후 카운트가 변하거나 속도가 0이 아닌 동안에는 `still`을 계속 갱신한다. 제한을 벗어나면 시험을 중단한다.
2. 마지막 갱신 후 200ms가 지나면 다음 요청에 `REST`를 제안한다. ESP32가 이를 확인하고 같은 기준에서 400ms가 지나면 `DONE`을 보낼 수 있다. `REST` 이후 움직임은 허용하지 않는다. [기존 지연과 확인 처리](https://github.com/pr0ved99/TIL/blob/29daa81d84df6b931b57d0ffc5b2fca7293522d9/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L296-L335)를 유지한다.
3. ESP32는 `DISARM` 전송 후 회신과 정지 표본을 확인한다. [기존 시간 제한](../../esp32_wifi_link/main/bench/bench_trial.inc#L419-L434)대로 첫 유효 표본은 명령 전송 후 300ms 미만에 들어와야 한다. 그때에만 총 500ms 미만까지 두 번째 표본을 기다린다. 두 표본은 STM32 시각 기준 100ms 간격이고 좌우 누계가 각각 같으며 PWM과 속도가 0이어야 한다.
4. 정상 완료와 정지 확인이 모두 있어야 화면에 ‘완료 · 정지 확인’이 나온다. 중단된 시험에도 정지가 확인될 수 있다. 정지 근거가 누락되면 ‘정지 미확인’을 유지한다.

## PC 검증

2026-12-27에 임시 복사본으로 C-64 전용 33건을 포함한 PC 검사 338건이 통과했다. 사용자 입력 후에도 실제 저장 파일로 같은 338건이 통과했다. 아래 원문 일치 검사는 빈 줄·공백과 ESP32 주석의 단위 차이로 불일치했다. 35행 주석의 `5000 ns`는 `5000 ms`의 오기다. 빌드 결과는 [진행 기록](../../../docs/progress/2026-12-27_progress.md)에 남겼다.

[검사기](check.py)는 이 문서의 다섯 블록을 임시 폴더에만 적용한다. [C-64 검사](cases.py)는 PC에서 두 보드의 C 판정 코드를 실행하며 타이머·UART·엔코더 입력을 모의한다. Chrome은 가상 WebSocket에 연결한다.

- [C-63 시점별 표본](../../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c63/timeline.csv)의 +55ms·+65ms 감소와 +97ms·+165ms 누계를 반영했다. 세 번째와 네 번째 감소는 각각 +95ms·+155ms로 가정했다. 속도 창 위치도 가정해 +450 → +200 → −20 → 0 CPS를 재현했다. 이 입력에서는 `done`과 정지 표본 두 건을 확인했다. 당시 실물 판정은 여전히 `reverse`와 정지 미확인이다.
- 별도 브라우저 검사에서 오른쪽 시험의 4카운트 감소와 음수 속도 표시 후 ‘완료 · 정지 확인’을 확인했다. 한 표본에서 2카운트 감소, 누적 5카운트 감소, 허용 시간 초과, 반대편 움직임, 비상 정지 신호, 출력 불일치와 누락된 정지 회신도 검사했다.
- 4카운트·100ms·200ms는 위 입력과 속도 갱신 주기에 맞춘 가설이다. 실제 첫 정지 표본의 도착 시간, 차체의 정지 시간, 부하가 걸린 지면의 허용 범위는 이 검사로 결정할 수 없다. 300ms 시한을 넘는 별도 통신 문제는 여전히 미확인으로 끝난다.

저장 후에는 두 파일 일치 여부부터 검사한다. 아래 명령은 프로젝트의 `03_Firmware` 폴더에서 실행한다. 보드 빌드나 설치는 수행하지 않는다.

```sh
python3 -B tests/air_stop_c64/check.py --installed
```

## ESP32 공중 시험용 빌드 설정

12월 27일 00시 58분 ESP32 빌드는 [기본값 0](../../shared/air48.h#L4-L23)으로 컴파일되어 `SENSOR / DS1`이 들어갔다. 이 BIN은 C-64 설치에 사용하지 않는다. 이번 STM32 Debug 빌드에는 이미 공중 시험 옵션이 적용됐다.

[esp32_wifi_link/main/CMakeLists.txt 1~9행 · idf_component_register](../../esp32_wifi_link/main/CMakeLists.txt#L1-L9)

**역할**　`idf_component_register`가 ESP-IDF의 main 컴포넌트를 등록한다.

**연결**　등록된 `COMPONENT_LIB`에서 `wifi_link_main.c`가 `bench/link44.inc`를 포함한다.

**변경**　`target_compile_definitions`로 main에만 공중 시험 옵션을 임시 적용한다. 공통 헤더 기본값과 STM32 설정은 유지한다.

**교체 범위**　기존 1~9행은 전부 유지하고 9행의 닫는 괄호 바로 아래에 다음 한 줄만 추가한다. 같은 설정이 이미 있으면 중복 입력하지 않는다.

```cmake
target_compile_definitions(${COMPONENT_LIB} PRIVATE TMR_AIR48_ENABLED=1)
```

ESP-IDF에서 기존 `~/.cache/tmr/esp32_wifi_link/build` 경로로 **ESP32 Build만** 한다. `wifi_link_main.c`의 컴파일 인자에 `-DTMR_AIR48_ENABLED=1`이 있고 새 ELF와 BIN이 일치하며 `AIR048` 및 `AS1` 시험 명령이 포함돼야 한다. 빌드 성공 표시만으로 설치하지 않는다. 설치 때 다시 빌드될 수 있으므로 설치 확인 후 임시 한 줄을 제거한다. 이 설정은 커밋하지 않는다.
