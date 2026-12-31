# 지면 우회전 179 · D 한 방향의 기동과 PI 전환

> 아래 `duty_page.inc` 행 번호는 당시 교체 코드를 복원하는 데 쓰인다. 지금은 [화면 선택기](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L8)에서 분기한다. [지면 179 화면](../../esp32_wifi_link/main/ui/air48.inc#L12-L13)

**소스 반영 완료**　두 보드의 저장본 15개가 아래 74개 입력 블록과 일치해. 다시 입력할 필요 없어. [빌드 구성과 확인 기준](#check)에서 지면 우회전용 임시 옵션을 확인할 수 있어. 실제 빌드와 설치 상태는 [진행 기록](../../../docs/progress/2026-12-28_progress.md)에 따로 남겨.

[7건의 근거와 계산](../../../assets/logs/sensor_design/2026-12-28_sensor_link_179/README.md) · [교체 순서](#order) · [STM32 제어](#file3) · [ESP32 수신](#file5) · [시험 화면](#file8) · [이름만 바꾸는 파일](#macro) · [저장 후 확인](#check)

> **읽는 법**　각 번호의 **기존 코드**는 Git `05da6cbb`에서 가져온 비교용 원문이야. **변경 판단**을 읽고 **교체 코드 · 입력용**에서 실제 반영한 내용을 확인해. 새 파일인 [5번](#file3)은 기존 기동·PI·정지 판정 코드 세 곳을 비교용으로 담았어. 교체 범위 링크의 행 번호는 모두 변경 전 기준이야.

## 왜 이 제어를 시험하나

- [기존 7건](../../../assets/logs/sensor_design/2026-12-28_sensor_link_179/counts.csv) 중 6건은 PI 출력 보고 전에 끝났어. 그중 기동 미확인 4건은 첫 출력 보고 뒤 왼쪽 누계가 늘지 않았어. 먼저 두 축이 함께 출발하는지 확인해야 해.
- 카펫 20% 한 건은 기동에 성공했어. 340 ms의 진행 방향 속력 700 / 410 CPS를 기존 식에 넣으면 첫 보정은 좌 43 / 우 78‰야. 다음 구간은 양쪽 100‰까지 올랐지만 회전이 멎었어. 부하와 마찰, 관성, 최소 유지 출력의 영향은 따로 확인되지 않았어.
- 이번 **비교 후보**는 카펫 한 곳, 좌 전진과 우 후진, 출발 120‰, 목표 속력 각 400 CPS, PI 상한 100‰, 출력 최대 5초야. 이전 20% 시험과 비교하면 출발값과 PI 기본값이 함께 달라져. 같은 속력을 넣은 계산으로 보정 효과를 비교하고, 실제 기동 결과와는 구분해. 자동 증량이나 반복은 없어.

### 왜 출발과 첫 보정을 따로 바꾸나

| 판단할 점 | 기존 근거 | 이번 선택과 한계 |
|---|---|---|
| 출발할 때 얼마를 줄까 | [카펫 9%·10%는 네 번 모두 첫 PI 보고가 없었어](../../../assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md). 15%에서 출발한 과거 기록은 바닥이 불분명해. | 10%와 15% 사이의 12%를 첫 비교값으로 골랐어. 출발에 필요한 최솟값은 아직 몰라. |
| 왜 20%를 그대로 쓰지 않을까 | PI 상한이 10%라 출발 20%에서는 보정에 들어갈 때 최소 10%p가 떨어져. [엔코더 시각 340 ms의 PWM 보고값](../../../assets/logs/sensor_design/2026-12-21_sensor_link_177/timeline.csv)은 좌 +4.3%·우 −7.8%였어. | 출발 12%면 상한 때문에 반드시 줄어드는 폭이 2%p로 작아져. 속력 오차에 따라 실제 감소 폭은 더 클 수 있어. |
| 첫 보정의 기본값은 왜 100 → 89.549 → 79.098‰일까 | [400 CPS에 대응하는 기본값](../../shared/ground_pi.def#L4-L4)은 79.098‰야. 여기서 속력 초과에 따른 보정량을 빼면 첫 구간부터 더 낮아져. | 상한 100‰에서 시작해 두 번째에 두 값의 중간값을 쓰고 세 번째부터 기존 식으로 돌아가. P·I 이득과 상한을 고정해 같은 속력에서 기본값이 만든 차이를 계산할 수 있어. |
| 왜 기존 공중 제어와 분리할까 | [단측 검사](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L162-L172)는 반대쪽이 움직이면 중단해. | 지면에서는 왼쪽 전진과 오른쪽 후진을 함께 검사해. 통신·전압·정지 확인 절차는 재사용하고 단측 검사는 공중 모드에 남겨. |

다른 모드의 명령을 거부하고 표본 누락 때 중단하는 코드는 새 구동 경로에 넣은 예방 조치야. 과거 7건이 이런 이유로 멈췄다는 증거는 없어.

## 판정과 데이터 흐름

1. **공유 설정**　기본값은 구동 차단 SENSOR야. 두 보드가 모두 지면 모드를 선택해야 GND179로 서로를 확인해. 공중 모드와 동시 선택은 컴파일 오류야. 구형 선택형 구동 경로를 켜지 않고 현재 센서 통신에 포함된 전압·정지 검사를 재사용해.
2. **화면과 ESP32**　지면용 화면은 카펫 구역 확인, 방향 선택, 준비 이후의 새 D 입력만 받아. 구동 요청은 GD1과 고정 태그로 묶어. ESP32가 기동 번호, 세션, 순번, 일회용 승인 번호(ticket)와 전압·정지를 확인하고 SEL → ARM → ZERO → START → KEEP을 교환해. ESP32는 출력을 직접 정하지 않아.
3. **STM32**　정지 대기 400 ms와 KEEP을 확인한 뒤 좌 +120 / 우 −120‰로 출발해. [기존 엔코더 처리](../../stm32_uart_mvp/Core/Src/main.c#L308-L344)에서 왼쪽 TIM3 부호는 이미 보정돼 있어. 오른쪽 TIM5만 후진 진행량과 속력을 양수로 환산해. 카운트는 약 5 ms마다, 속도는 같은 시각의 100~120 ms 구간마다 대조해.
4. **전환**　출발 전 시간이 섞일 수 있는 첫 구간은 기동 판정에서 제외해. 두 궤도가 각각 지시 방향으로 움직인 두 연속 구간을 확인한 후 다음 구간에서도 진행해야 첫 PI를 적용해. 첫 적용은 출발 뒤 300 ms 이상, 500 ms 미만이어야 해. 수신 처리가 끝난 주 루프에서만 두 계산값을 함께 반영해. 속도 표본 시각에서 5 ms가 넘으면 중단해.
5. **정지**　키 해제, 창 이탈, 전압 이탈, 표본 오류, S0, 통신 기한 초과 등에서 취소해. ESP32의 KEEP 지연 한도는 220 ms, STM32의 명령 유효 시간은 300 ms야. STM32는 역방향, 한 축이라도 1,000 CPS 또는 2,100카운트 도달, 양축 진행차 100카운트 도달, 기동 확인 뒤 한 축 정지에도 양쪽 출력을 꺼. 임계값은 보정·보호용 가설이야. 과전류·과열 자동 차단은 없어.
6. **종료 근거**　정상 경로에서 양쪽 PWM이 0이면 두 축의 움직임을 관찰해. 첫 100 ms 안에 시작한 되돌림만 200 ms까지 표본당 1카운트, 축당 총 4카운트 안에서 허용하고 정지 시계를 다시 시작해. 200 ms 정숙 후 REST를 제안하고 회신 및 400 ms 정숙을 확인한 뒤 DONE을 보내. ESP32가 별도로 DISARM 회신과 100 ms 간격 정지 표본 두 개를 확인해. 증거가 빠지면 화면은 정지 미확인으로 남아. 실제 궤도 정지 여부는 별도 관찰 항목이야.

### 새 파일의 세 함수

| 함수 | 입력과 판단 | 결과 |
|---|---|---|
| `g179_pi` | 진행 방향 속력, 실제 구간 길이, 이미 적용한 횟수를 받아. 기존 기본값은 [ground_pi.def](../../shared/ground_pi.def)의 79.098‰야. | 최초 100 → 다음 89.549 → 이후 79.098‰에 각각 P와 I를 더해. 축별 적분 한도는 −10~+12‰야. 포화 방향의 적분 누적을 막고 출력 크기를 100‰로 제한해. 유효하지 않으면 0을 돌려 시험을 중단해. |
| `g179_settling` | 두 출력이 0으로 확인된 뒤 축별 최고점과 첫 감소 시각을 기록해. | 제한을 넘는 되돌림이나 재상승은 거절해. 출력 중에는 이 예외를 사용하지 않아. |
| `g179_observe` | 공통 입력 검사를 마친 표본에서 방향, 누계, 속도, 기동과 정지 단계를 대조해. | 오류 이유를 반환하거나 다음 좌우 PWM을 하나씩 예약해. 호출 경로에서 직접 PWM을 높일 수 없어. |

예를 들어 좌우 속력이 700·410 CPS이고 첫 구간이 100 ms, 적분이 0이면 왼쪽은 100 − 30 − 6 = 64‰, 오른쪽은 100 − 1 − 0.2 = 98.8‰를 반올림해 99‰야. 이 예에서 좌우 차이는 35‰로 같고 두 값이 각각 21‰ 높아져. 기본값이 내려가도 실제 출력은 속도에 따라 커질 수 있어. 정해진 출력 곡선을 강제하지 않아.

<a id="order"></a>

## 입력 순서

아래는 원래의 교체 절차야. 이미 반영된 파일에는 다시 적용하지 마. 기준은 Git `05da6cbb`의 **수정 전 행 번호**야. 각 파일에서 아래쪽부터 위로 바꿔. 제목이 같은 두 `air48.inc`는 STM32의 제어 파일과 ESP32의 UI 파일로 경로가 달라. 새 파일은 STM32의 `Core/Src/ground179.inc` 하나야. 따로 컴파일하는 .c 파일로 등록하지 않아.

1~45번은 표 위쪽 9개 파일에 순서대로 입력해. 마지막 6개 파일의 46~74번은 **각 파일 안에서만** `TMR_AIR48_ENABLED`를 `TMR_DRIVE_LINK_ENABLED`로 모두 바꿔도 돼. 표의 개수와 일치하는지 확인해. **전체 프로젝트 일괄 치환은 피해야 해**. 공용 헤더의 모드 선택과 설정 파일이 달라질 수 있어. 코드 블록은 앞뒤 문맥까지 포함한 완성본이야. C 문자열의 따옴표와 역슬래시도 그대로 복사해.

| 파일 | 블록 번호 | 교체 시작 행 또는 치환 수 |
|---|---|---|
| [shared/air48.h](#file1) | 1 | 12 |
| [shared/link44.h](#file2) | 2~4 | 46 → 20 → 12 |
| [STM32 / ground179.inc](#file3) | 5 | 새 파일 |
| [STM32 / air48.inc](#file4) | 6~14 | 378 → 359 → 328 → 301 → 268 → 247 → 161 → 60 → 23 |
| [ESP32 / bench/bench_ws_parser.inc](#file5) | 15~17 | 88 → 61 → 27 |
| [ESP32 / bench/link44.inc](#file6) | 18~30 | 295 → 260 → 246 → 209 → 172 → 140 → 116 → 98 → 86 → 55 → 43 → 15 → 8 |
| [ESP32 / bench/bench_web.inc](#file7) | 31~34 | 300 → 198 → 190 → 7 |
| [ESP32 / ui/air48.inc](#file8) | 35~42 | 180 → 172 → 155 → 137 → 96 → 46 → 20 → 6 |
| [ESP32 / ui/k1_panel.inc](#file9) | 43~45 | 77 → 58 → 14 |
| [STM32 / k1_runtime.inc](#file10) | 46~48 | 일괄 3곳 |
| [STM32 / main.c](#file11) | 49~58 | 일괄 10곳 |
| [STM32 / uart_mvp_protocol.c](#file12) | 59~64 | 일괄 6곳 |
| [ESP32 / bench/bench_owner.inc](#file13) | 65~66 | 일괄 2곳 |
| [ESP32 / wifi_link_main.c](#file14) | 67~73 | 일괄 7곳 |
| [ESP32 / ui/duty_page.inc](#file15) | 74 | 일괄 1곳 |

<a id="file1"></a>

# shared/air48.h

## 1. 빌드 선택과 G179_TAG

**기존 코드**　공중 옵션이 켜지면 AIR048, 꺼지면 SENSOR로 두 보드의 이름과 명령을 정했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면 우회전을 AIR048로 보내면 상대가 단측 전진을 예상해도 모드가 일치해 보여. 지면에 별도 이름을 주고 두 구동 옵션이 동시에 켜진 구성은 빌드에서 걸러야 해. 둘 다 끄면 구동 차단 상태인 SENSOR를 유지해.

### 교체 코드 · 입력용

**역할**　두 보드가 같은 시험 유형과 고정 상수를 쓰게 해.

**연결**　sensor_pair.h와 link44.h가 보드 이름, 명령 이름과 시험 식별자를 읽어.

**변경**　지면 선택은 기본 0으로 두고 공중 모드와 동시 선택을 거부해. 마지막 #elif는 바로 아래 기존 AIR048 선언으로 이어져.

**교체 범위**　[shared/air48.h](../../shared/air48.h#L12-L12) 기준 12~12행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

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
```

<a id="file2"></a>

# shared/link44.h

## 2. air48_match

**기존 코드**　REST·DONE 원문을 대조하는 함수는 공중 빌드에서만 컴파일됐어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면에서도 다른 시험의 정지 회신을 받아들이면 안 돼. 기존 함수가 세션·순번·시각까지 재구성하므로 같은 대조 방식을 두 구동 모드에서 쓸 수 있어.

### 교체 코드 · 입력용

**역할**　보관한 세션과 순번으로 예상 줄을 다시 만들어 수신 줄과 대조해.

**연결**　STM32의 link44_request와 ESP32의 link44_reply_locked가 REST와 DONE을 검사해.

**변경**　두 구동 모드에서 같은 길이와 바이트 일치 검사를 사용해.

**교체 범위**　[shared/link44.h](../../shared/link44.h#L46-L46) 기준 46~46행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 3. link44_tag

**기존 코드**　좌우 공중 전진 9%를 나타내는 두 문자열만 허용했어.

```c
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
```

**변경 판단**　우회전에서는 두 축의 방향과 출력이 함께 달라져. 고정 태그 하나를 양쪽에서 확인하면 한쪽 펌웨어만 바뀌거나 출발값을 바꾼 요청을 시작 전에 걸러낼 수 있어.

### 교체 코드 · 입력용

**역할**　한 번의 시험에서 허용하는 태그를 판별해.

**연결**　양쪽의 메시지 생성기와 선택 검사가 참일 때만 다음 단계로 넘어가.

**변경**　GD1에서는 고정 우회전 문자열 전체가 일치해야 해. 출발값과 방향을 바꾼 요청은 거절해.

**교체 범위**　[shared/link44.h](../../shared/link44.h#L20-L20) 기준 20~20행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_GROUND179_ENABLED
    return !strcmp(tag, G179_TAG);
#else
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
#endif
```

## 4. LINK44_COUNT

**기존 코드**　공중 구동에는 최대 96회, 센서 통신 확인에는 45회 교환 한도를 뒀어.

```c
enum { LINK44_SIZE = 96, LINK44_COUNT = TMR_AIR48_ENABLED ? 96 : 45, LINK44_LEASE = 300, LINK44_SPAN = 4096 };
```

**변경 판단**　지면에서도 준비, 최대 5초의 구동, 감속과 정지 확인까지 교환이 이어져. 45회에서 잘리면 정상 절차도 중간에 끝날 수 있어. 구동에 쓰던 96회 한도를 공유하고 각 명령의 유효 시간은 300 ms로 유지해.

### 교체 코드 · 입력용

**역할**　교환 번호와 프레임 길이 한도를 정해.

**연결**　link44_format과 두 보드의 진행 검사가 같은 상한을 읽어.

**변경**　지면과 공중은 정지 확인까지 최대 96건을 허용하고 센서 통신 검사는 45건을 유지해.

**교체 범위**　[shared/link44.h](../../shared/link44.h#L12-L12) 기준 12~12행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
enum { LINK44_SIZE = 96, LINK44_COUNT = TMR_DRIVE_LINK_ENABLED ? 96 : 45, LINK44_LEASE = 300, LINK44_SPAN = 4096 };
```

<a id="file3"></a>

# STM32 / ground179.inc

## 5. g179_axis_t · g179_pi · g179_settling · g179_observe

**기존 코드**　이번에 만드는 `ground179.inc`에는 교체할 원문이 없어. 아래 세 곳은 기동, PI 계산, 정지 판정을 설계할 때 참고한 기존 코드야.

비교용 발췌 · [uart_mvp_protocol.c 1534~1541행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1534-L1541)　기존 지면 제어도 양쪽에 연속 두 구간의 기동 근거가 있어야 PI로 넘겼어. 새 g179_observe는 두 축의 기동 확인과 첫 보정 적용 시각을 구분해.

```c
        if (!t->side[0].rolling || !t->side[1].rolling ||
            t->side[0].good < 2U || t->side[1].good < 2U ||
            in->sample_ms != encoder_clocks.tim3_ms) return;

        const speed_loop_config_t cfg = {.arm_seq=s->arm, .kp_milli=speed_kp_milli(s->ctl.mode), .cap_pm=GROUND_PI_MAX_PM};
        speed_result_t first = trial_profile.start_pm ?
            speed_loop_attach_pivot(&s->loop, cfg, trial_profile.start_pm, in, encoder_clocks, now) :
            speed_loop_attach(&s->loop, cfg, s->target, true, in, encoder_clocks, now);
```

비교용 발췌 · [speed_controller.c 239~246행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L239-L246)　기존 PI는 [두 축의 기본값](../../stm32_uart_mvp/Core/Src/speed_controller.c#L224-L225)을 정한 뒤 각각 P와 I를 계산했어. 새 g179_pi는 첫 두 구간의 기본값만 높이고, 속력 오차에 따른 보정은 첫 구간부터 적용해.

```c
    int32_t next_integral[2];
    for (unsigned i = 0; i < 2; ++i) {
        int64_t error_cps = ((int64_t)(i ? right_goal_cps : goal_cps) - measured_cps[i]) * direction;
        int64_t base_plus_p = ((i ? right_base : base) + error_cps * speed_kp_milli(ctl->mode)) * 1000;
        /* Check the actual side target before I can mask a nonpositive P. */
        if (base_plus_p < SCALE / 2) return reset_speed_control(ctl, SPEED_LOOP_NONPOSITIVE);
        int64_t integral = ctl->integral[i];
        int64_t candidate_i = integral + KI_MILLI * error_cps * elapsed_ms;
```

비교용 발췌 · [air48.inc 177~196행](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L177-L196)　기존 공중 정지 판정은 한 축의 이전 카운트와 되돌림 시각을 보관했어. 새 g179_settling은 오른쪽 후진까지 진행 방향을 맞춘 뒤 축마다 감소량을 따로 검사해.

```c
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
```

**변경 판단**　7건 중 6건에서 첫 PI 보고가 없었으니 기동 확인을 독립적으로 남겨야 해. 20% 한 건은 첫 PI에서 출력이 급감했어. 처음 두 구간의 기본값만 조정하면 기존 이득과 상한을 유지한 채 급감 폭을 비교할 수 있어. 공중 시험의 정지 검사는 양쪽에 각각 적용하고 한쪽이라도 조건을 벗어나면 전체를 중단해.

### 교체 코드 · 입력용

**역할**　두 축의 진행량을 같은 방향으로 환산하고 출발, 속도 보정, 출력 종료 뒤 정지를 판정해.

**연결**　air48_guard가 엔코더 표본을 넘겨. g179_observe가 두 보조 함수를 쓰고 오류 문자열 또는 다음 출력 한 쌍을 남겨. 실제 반영은 air48_start가 맡아.

**변경**　두 축에 독립적인 적분값과 공동 시간창을 둬. 기본값을 두 단계에 걸쳐 낮춰. 기동을 확인한 뒤에는 한쪽만 멎어도 전체를 중단해. 아래 세 함수는 이 파일 하나에 순서대로 들어가.

**교체 범위**　`stm32_uart_mvp/Core/Src/ground179.inc`을 [air48.inc 23행](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L23-L23)과 같은 폴더에 새로 만들어. 빈 파일 기준 1~1행에 아래 전체를 넣어. 기존 air48.inc는 다음 절에서 수정해.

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

/* A bounded settling excursion is allowed only after BOTH outputs read zero. */
static bool g179_settling(g179_axis_t *a, uint32_t pos, uint32_t ms, uint32_t now)
{
    if (pos < a->progress) {
        uint32_t before = air48.last_sample - air48.off, after = ms - air48.off;
        if (!before || before >= after || after > now - air48.off ||
            now - air48.off > (a->back ? 200U : 100U) || a->progress - pos != 1U)
            return false;
        if (!a->back) {
            a->back = after;
            a->peak = a->progress;
        }
    }
    return !a->back || (pos <= a->progress && a->peak - pos <= 4U);
}

/* Called from the RX and TX guards. Stage at most one pair per joint
 * encoder window. Only the foreground after RX may commit PWM. */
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

<a id="file4"></a>

# STM32 / air48.inc

## 6. link44_request · ZERO

**기존 코드**　ARM 표본 확인 뒤 좌우에 0을 전달했어. [부호 해석](../../stm32_uart_mvp/Core/Src/motor_output.c#L195-L218)에서 0은 양쪽 모두 전진 방향으로 처리돼.

```c
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq ||
            motor_output_set_signed(0, 0) != HAL_OK) goto reject;
```

**변경 판단**　오른쪽은 우회전 시작과 함께 후진해야 해. 0을 전진으로 처리하면 첫 출력 직전에 DIR을 다시 바꾸고 대기하게 돼. [왼쪽 전진과 오른쪽 후진](../../stm32_uart_mvp/Core/Src/motor_output.c#L10-L13)은 모두 DIR이 RESET이야. 두 DIR이 RESET인 [정지 상태](../../stm32_uart_mvp/Core/Src/motor_output.c#L36-L54)를 먼저 만들면 방향 전환을 첫 PWM 쓰기에서 분리할 수 있어.

### 교체 코드 · 입력용

**역할**　ARM 이후 새 엔코더 표본과 무출력 상태를 확인해.

**연결**　ARM 순번이 일치하면 ZERO로 전환하고 다음 START가 정지 대기를 시작해.

**변경**　왼쪽 전진과 오른쪽 후진에 쓰는 두 DIR 레벨을 RESET으로 맞추고 비교값 0을 확인해. 공중은 기존 함수로 처리해.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L378-L379) 기준 378~379행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) goto reject;
#if TMR_GROUND179_ENABLED
        /* Left forward and right reverse both use RESET. Settle at zero. */
        motor_output_stop_all();
        if (!air48_pwm(0, 0)) goto reject;
#else
        if (motor_output_set_signed(0, 0) != HAL_OK) goto reject;
#endif
```

## 7. link44_request · 원점

**기존 코드**　양쪽 원점을 저장하고 실제로 추적할 한쪽만 골라 직전 누계로 썼어.

```c
        dry44.right = s_encoder_sample.right_count;
        air48.prev = air48.plan.side == 1U ? dry44.left : dry44.right;
```

**변경 판단**　좌우 원점은 재사용할 수 있어도 새 제어기의 적분값과 미적용 PWM까지 남아 있으면 첫 보정의 근거가 달라져. 선택을 수락한 시점에 두 축의 제어 이력을 함께 비워.

### 교체 코드 · 입력용

**역할**　선택을 수락할 때 현재 좌우 누계를 기준점으로 잡아.

**연결**　s_encoder_sample의 누계와 새 제어 상태를 g179_observe가 함께 사용해.

**변경**　오른쪽 원점 저장 직후 이전 적분과 진행량, 예약 상태를 모두 초기화해.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L359-L360) 기준 359~360행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
        dry44.right = s_encoder_sample.right_count;
#if TMR_GROUND179_ENABLED
        memset(&g179, 0, sizeof g179);
#endif
        air48.prev = air48.plan.side == 1U ? dry44.left : dry44.right;
```

## 8. link44_request · 첫 요청

**기존 코드**　선택 메시지가 SEL,AS1으로 시작하는지 확인하고 공중 모터 계획으로 해석했어.

```c
        else if (len != 85U || memcmp(line, "SEL,AS1,", 8)) goto reject;
        else if (pair41.pending) why = "pair_pending";
        else if (!m->esp || !m->round) why = "no_pair";
        else if (now - m->ms >= SENSOR41_WAIT) why = "expired";
        else if (!link44_hex(line + 26, &id.session) ||
                 !link44_hex(line + 35, &id.base)) goto reject;
        else if (id.base <= s_last_seq) why = "sequence";
        else {
            memcpy(id.tag, line + 53, 14);
            if (!link44_tag(id.tag) || !motor_bench_decode(id.tag, &air48.plan)) goto reject;
        }
```

**변경 판단**　GD1에는 공중의 좌·우 선택과 속도 단계가 없어. 보드·세션 검사는 그대로 거치고 정해진 우회전 태그가 맞을 때만 고정 실행 시간을 사용해.

### 교체 코드 · 입력용

**역할**　요청이 현재 보드와 회차에 속하는지 확인해 상태 전환을 허용해.

**연결**　ESP32의 SEL을 해석해 dry44.id와 air48.plan에 넣고 link44_poll이 실행 기한을 읽어.

**변경**　GD1은 우회전 태그만 통과시키고 고정 시간을 넣어. 공중 태그 해석은 AS1에서만 실행해.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L328-L338) 기준 328~338행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
        else if (len != 85U || memcmp(line, "SEL," TMR_EXCHANGE ",", 8)) goto reject;
        else if (pair41.pending) why = "pair_pending";
        else if (!m->esp || !m->round) why = "no_pair";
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
```

## 9. air67_decline

**기존 코드**　거절 사유를 보낼 때도 요청의 첫 여덟 바이트를 SEL,AS1과 비교했어.

```c
    if (s_tx_fault || s_tx_count || len != 85U || memcmp(line, "SEL,AS1,", 8)) return;
```

**변경 판단**　선택부만 바꾸면 정상 형식의 GD1 요청을 거절했을 때 N67 사유가 빠져. 이러면 시간 초과와 명시적 거절을 구분하기 어려워.

### 교체 코드 · 입력용

**역할**　첫 선택을 거절한 이유를 원래 요청에 묶어 회신해.

**연결**　link44_request가 넘긴 원문과 시각을 검증하고 N67을 ESP32로 돌려줘.

**변경**　AS1 고정 비교를 빌드에 맞는 3글자 교환 이름으로 바꿔. 원문 길이는 같아.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L301-L301) 기준 301~301행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    if (s_tx_fault || s_tx_count || len != 85U || memcmp(line, "SEL," TMR_EXCHANGE ",", 8)) return;
```

## 10. air48_start

**기존 코드**　정지 대기와 첫 KEEP을 확인한 뒤 선택한 쪽에 고정 PWM을 한 번 썼어. RUN에 들어가면 이 함수의 시작 조건을 통과하지 못했어.

```c
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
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
```

**변경 판단**　PI는 주행 중에도 출력이 바뀌어. 수신이 끝나는 지점에서만 예약값을 반영해야 대기 중인 정지 요청과 오래된 속도 표본을 먼저 검사할 수 있어. 5 ms는 [누계 게시 주기](../../stm32_uart_mvp/Core/Src/main.c#L308-L331) 한 번에 해당하는 제한으로 정했어. 실제 보드의 처리 여유는 측정 전이야.

### 교체 코드 · 입력용

**역할**　수신 큐를 처리한 뒤 새 PWM 한 쌍을 적용하는 유일한 경로야.

**연결**　uart_mvp_process가 호출해. g179.pending과 air48_guard의 결과를 보고 motor_output_set_signed로 보낸 뒤 다시 검사해.

**변경**　400 ms 정지 대기와 첫 KEEP 검사를 유지해. 지면에서는 +120과 −120으로 출발하고 계산된 다음 값은 5 ms 내에만 적용해. 대기 중 기한이 지나면 양쪽을 꺼.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L268-L294) 기준 268~294행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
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

## 11. air48_guard · 공중 분기 종료

**기존 코드**　단측 검사에 문제가 없으면 NULL을 반환하면서 함수가 끝났어.

```c
    return NULL;
}
```

**변경 판단**　12번에서 여는 모드 분기를 여기서 닫아야 이후의 출력 종료 시각 검사인 link44_poll을 지면과 공중이 함께 사용해. 이 위치의 수정은 12번과 한 쌍이야.

### 교체 코드 · 입력용

**역할**　선택한 모드의 상태가 유효한지 검사해.

**연결**　두 모드가 같은 호출부에 오류 또는 NULL을 반환해.

**변경**　기존 단측 판정이 끝나는 위치에 #endif를 넣어. 아래 link44_poll은 양쪽에서 공통으로 써.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L247-L248) 기준 247~248행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    return NULL;
#endif
}
```

## 12. air48_guard · 지면 분기

**기존 코드**　공통 ARM 검사 다음에 한쪽을 고르고 [반대쪽의 누계나 속도가 변하면 중단](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L162-L172)했어.

```c
        return "encoder_arm";
    const bool left = air48.plan.side == 1U;
```

**변경 판단**　우회전은 좌우가 함께 움직여야 하므로 기존 검사에선 정상 움직임도 오류가 돼. 공통 검사를 유지하면서 두 축의 방향, 명령과 타이머 비교값, 진행량을 각각 대조해야 해.

### 교체 코드 · 입력용

**역할**　센서, 시간, 출력과 엔코더를 검증해 오류 이유를 돌려줘.

**연결**　요청 처리, 송신 점검과 쓰기 직전 경로가 호출해. 오류는 air48_trip으로 이어져.

**변경**　기존 공통 검사를 통과한 뒤 두 축의 부호와 타이머 비교값을 검사하고 g179_observe로 넘겨. #else 다음 단측 경로도 보존해.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L161-L162) 기준 161~162행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
        return "encoder_arm";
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

## 13. air48_log

**기존 코드**　공중 종료 기록에는 한쪽의 이전·최종 카운트, 되돌림과 ADC 관련 진단값이 담겼어.

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
    char prev[21], count[21], back_prev[21];
    i64_to_decimal(air48.end_prev, prev);
    i64_to_decimal(air48.end_count, count);
    i64_to_decimal(air48.back_prev, back_prev);
    return snprintf(dst, size,
        "AIR48,base=%lu,tag=%s,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "pub=%lu,dma=%lu,ndtr=%lu,sync=%lu,"
        "valid=%u,sample=%lu,prev=%s,count=%s,cps=%ld,back=%lu,bprev=%s,bcps=%ld\r\n",
        (unsigned long)dry44.id.base, dry44.id.tag, air48.end_phase,
        (unsigned long)air48.on, (unsigned long)air48.off,
        (unsigned long)air48.end_ms, air48.reason,
        (unsigned long)air48.end_adc.published, (unsigned long)air48.end_adc.completed,
        (unsigned long)air48.end_adc.remaining, (unsigned long)air48.syncs,
        (unsigned)air48.end_valid, (unsigned long)air48.end_sample,
        prev, count, (long)air48.end_cps, (unsigned long)air48.back_ms,
        back_prev, (long)air48.back_cps);
}
```

**변경 판단**　지면에서 먼저 구분할 것은 PI에 도달했는지와 도달한 뒤 양쪽 출력이 어떻게 달라졌는지야. 새 요약에 첫 적용 시각과 두 값을 넣어. 기존 공중 로그의 세부 DMA 정보는 지면 요약에 들어가지 않으므로 이 한 줄만으로 입력 오류의 세부 원인까지 알 수는 없어.

### 교체 코드 · 입력용

**역할**　종료 원인과 마지막 제어 상태를 USB에 한 번 남겨.

**연결**　air48_trip이 기록을 예약하고 link_diagnostics_process가 버퍼를 받아 PC로 보내.

**변경**　첫 PI 지연과 좌우 출력 크기, 적용 횟수, 마지막 진행량을 GND179 한 줄로 남겨. 공중 로그 형식은 유지해.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L60-L80) 기준 60~80행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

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
    i64_to_decimal(air48.end_prev, prev);
    i64_to_decimal(air48.end_count, count);
    i64_to_decimal(air48.back_prev, back_prev);
    return snprintf(dst, size,
        "AIR48,base=%lu,tag=%s,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "pub=%lu,dma=%lu,ndtr=%lu,sync=%lu,"
        "valid=%u,sample=%lu,prev=%s,count=%s,cps=%ld,back=%lu,bprev=%s,bcps=%ld\r\n",
        (unsigned long)dry44.id.base, dry44.id.tag, air48.end_phase,
        (unsigned long)air48.on, (unsigned long)air48.off,
        (unsigned long)air48.end_ms, air48.reason,
        (unsigned long)air48.end_adc.published, (unsigned long)air48.end_adc.completed,
        (unsigned long)air48.end_adc.remaining, (unsigned long)air48.syncs,
        (unsigned)air48.end_valid, (unsigned long)air48.end_sample,
        prev, count, (long)air48.end_cps, (unsigned long)air48.back_ms,
        back_prev, (long)air48.back_cps);
#endif
}
```

## 14. air48 상태 선언과 포함 위치

**기존 코드**　공통 시험 상태인 air48 구조체 선언이 여기에서 끝났어.

```c
} air48;
```

**변경 판단**　새 관찰 함수는 이 구조체와 UART 파일의 내부 변수들을 읽어. 선언 뒤, 호출부 앞에 포함하면 새 전역 인터페이스를 열거나 같은 상태를 두 벌로 둘 필요가 없어.

### 교체 코드 · 입력용

**역할**　현재 시험 단계와 정지 판정 시각을 한 번만 보관해.

**연결**　공통 상태 선언 직후에 포함해야 g179_observe가 air48을 보고 뒤의 air48_guard가 함수를 호출할 수 있어.

**변경**　구조체 닫는 줄을 포함해 교체해. GD1 선택 때만 새 파일을 같은 번역 단위로 읽어.

**교체 범위**　[stm32_uart_mvp/Core/Src/air48.inc](https://github.com/pr0ved99/TIL/blob/05da6cbbfbb7ac7670885decd25bd21e5582655c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L23-L23) 기준 23~23행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
} air48;
#if TMR_GROUND179_ENABLED
#include "ground179.inc"
#endif
```

<a id="file5"></a>

# ESP32 / bench/bench_ws_parser.inc

## 15. parse_bench_ws_message

**기존 코드**　선택 메시지에서 공중 태그를 해석하거나 방향·시간·출발값을 따로 받는 기존 지면 계획을 만들었어.

```c
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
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
```

**변경 판단**　이번 비교는 카펫 D 한 조건으로 고정했어. 정상 화면에 선택지를 숨겨도 예전 탭은 다른 계획을 보낼 수 있으므로 수신부에서도 전용 요청과 정확한 태그를 요구해.

### 교체 코드 · 입력용

**역할**　브라우저 프레임의 형식, 순번, 표와 시험 계획을 읽어.

**연결**　웹소켓 수신부가 원문을 넘기고 pv_admit_locked가 해석 결과를 심사해.

**변경**　GD1은 PV_LINK와 정확한 태그만 받아 DP_BOTH로 고정해. 일반 AIR·GROUND의 선택과 임의 값은 거절하고 RELEASE 경로는 유지해.

**교체 범위**　[esp32_wifi_link/main/bench/bench_ws_parser.inc](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L88-L101) 기준 88~101행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
#if TMR_GROUND179_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor, ",p=") || !link44_tag(cursor)) return false;
        msg.plan.target = DP_BOTH;
        memcpy(msg.plan.air.tag, G179_TAG, sizeof G179_TAG);
        cursor += sizeof G179_TAG - 1U;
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
```

## 16. parse_ground_selection · 끝

**기존 코드**　기존 지면 계획 파서가 끝난 뒤 공통 웹소켓 파서가 바로 이어졌어.

```c
}

static bool parse_bench_ws_message(const uint8_t *data, size_t length, pv_message_t *out)
```

**변경 판단**　17번의 조건을 공통 파서 앞에서 닫아야 GD1에서도 세션·순번과 RELEASE를 검사할 수 있어.

### 교체 코드 · 입력용

**역할**　이전 선택형 계획을 검사하고 성공 여부를 돌려줘.

**연결**　바로 다음 parse_bench_ws_message는 모든 모드에 필요해.

**변경**　기존 계획 검사 함수만 조건부로 닫아. 다음 함수의 선언은 유지해.

**교체 범위**　[esp32_wifi_link/main/bench/bench_ws_parser.inc](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L61-L63) 기준 61~63행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
}

#endif
static bool parse_bench_ws_message(const uint8_t *data, size_t length, pv_message_t *out)
```

## 17. parse_ground_selection · 시작

**기존 코드**　가변형 지면 계획을 읽는 함수가 항상 정의돼 있었어.

```c
static bool parse_ground_selection(const char **cursor, dp_plan_t *plan)
{
```

**변경 판단**　GD1은 고정 태그만 허용해서 이 함수를 부르지 않아. 새 모드에서 불필요한 파서를 제외하면 사용하지 않는 정적 함수 경고도 피할 수 있어.

### 교체 코드 · 입력용

**역할**　이전 지면 시험의 목표와 출발값을 읽어 계획을 만들어.

**연결**　기존 parse_bench_ws_message의 PV_SELECT 분기에서만 호출해.

**변경**　GD1에는 선택형 지면 명령을 넣지 않아. 이전 파서를 조건부로 열어.

**교체 범위**　[esp32_wifi_link/main/bench/bench_ws_parser.inc](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L27-L28) 기준 27~28행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if !TMR_GROUND179_ENABLED
static bool parse_ground_selection(const char **cursor, dp_plan_t *plan)
{
```

<a id="file6"></a>

# ESP32 / bench/link44.inc

## 18. link44_step_locked

**기존 코드**　공중에서만 ARM 표본을 확인하고, 정지 제안을 받으면 다음 유지 주기 전에 REST를 회신했어.

```c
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
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면도 ARM이 실제 반영됐는지 확인해야 해. 정지 제안 뒤 120 ms 간격만 기다리면 회신에 쓸 시간이 줄어들어. 첫 전송 여부도 함께 남겨야 통신 중단 지점을 알 수 있어.

### 교체 코드 · 입력용

**역할**　보낼 단계와 시점을 정하고 잠금을 놓은 동안 요청 한 줄을 전송해.

**연결**　UART 루프가 호출해. 마지막 회신, 경과 시간과 정지 판정을 link44_format과 preview_write로 넘겨.

**변경**　ARM 관측 후에만 유지하고 정지 제안에는 REST를 회신해. 첫 전송 성공도 기록해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L295-L307) 기준 295~307행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
        (!TMR_DRIVE_LINK_ENABLED || dp.phase != DP_KEEP1 || dp.witnessed) &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= 120U ||
         (TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed))) {
        char line[LINK44_SIZE];
        const char *action = TMR_DRIVE_LINK_ENABLED && dp.quiet && !dp.echoed ? "REST" : NULL;
        int n = link44_format(action, line, sizeof line, &link44.id, preview_owner.echoes,
                            dp.last_ack_tick, false);
        dp.waiting = true;
        dp.sent_at = now;
        xSemaphoreGive(s_stm_lock);
        bool sent = n > 0 && preview_write(STM_UART_PORT, line, n) == n;
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_DRIVE_LINK_ENABLED
```

## 19. link44_tel_locked · 누계

**기존 코드**　PWM이 사라지면 선택한 궤도 하나의 최고 누계만 보관했어.

```c
#if TMR_AIR48_ENABLED
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
    } else if (dp.air_motion) {
        int64_t count = link44.id.tag[3] == 'L' ? t->left_count : t->right_count;
        if (!link44.coasting || count > link44.peak) link44.peak = count;
        link44.coasting = true;
    }
#endif
```

**변경 판단**　오른쪽은 후진할수록 원래 카운트가 줄어들어. 각 축을 진행 방향으로 환산한 뒤 따로 최고점을 남겨야 한쪽의 되돌림을 놓치지 않아. PI 진입 이후에 출발 출력이 다시 나타나는 경우도 구분해.

### 교체 코드 · 입력용

**역할**　검증을 통과한 TEL에서 다음 대조에 필요한 운동 이력을 저장해.

**연결**　현재 PWM과 두 누계를 읽어 air48_telemetry_locked가 사용할 기준을 갱신해.

**변경**　출발, PI, 감속을 한 방향으로 진행시키고 두 축의 최대 진행량을 따로 기록해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L260-L268) 기준 260~268행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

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
    } else if (dp.air_motion) {
        int64_t count = link44.id.tag[3] == 'L' ? t->left_count : t->right_count;
        if (!link44.coasting || count > link44.peak) link44.peak = count;
        link44.coasting = true;
    }
#endif
#endif
```

## 20. link44_tel_locked · 정지

**기존 코드**　공중일 때만 정지 단계의 TEL을 별도 판정 함수로 보내고 ARM 표본 관측 여부를 남겼어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　구동을 끝내면 전압 조건이나 ARM 상태가 바뀔 수 있어. 이때는 구동 유지 검사를 계속하기보다 정지 전용 기준으로 후속 표본을 검사해야 해.

### 교체 코드 · 입력용

**역할**　들어온 텔레메트리를 현재 단계에 맞게 처리해.

**연결**　정지 단계의 TEL을 air48_stopped_locked로 전달해.

**변경**　두 구동 모드가 같은 정지 증거 검사를 거쳐. ARM 관측도 유지해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L246-L246) 기준 246~246행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 21. air48_stopped_locked

**기존 코드**　DISARM 회신 이후 정지한 표본 두 개를 대조하는 함수가 공중 빌드에서만 정의됐어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　양쪽 PWM이 0이어도 궤도가 아직 돌 수 있어. 20번의 호출부와 같은 조건으로 이 함수를 포함해 양측의 속도와 누계를 다시 확인해.

### 교체 코드 · 입력용

**역할**　DISARM 수신 확인 뒤 정지 표본 두 개를 대조해.

**연결**　link44_tel_locked가 보낸 표본으로 정지 증거 단계를 갱신해.

**변경**　GD1에서도 구동 해제 회신과 실제 정지 보고를 모두 요구해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L209-L209) 기준 209~209행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 22. link44_reply_locked · 순서

**기존 코드**　공중에서만 REST·DONE을 일반 회신과 구분하고 첫 선택 시각과 ARM·START 진행을 기록했어.

```c
#if TMR_AIR48_ENABLED
         !rest && !done &&
#endif
         !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true))) {
        cancel_bench_trial("link_reply");
        return;
    }
#if TMR_AIR48_ENABLED
    if (dp.phase == DP_SELECT) {
        sel67.check = (int)(tick - dp.last_ack_tick);
        memcpy(sel67.why, "accepted", sizeof "accepted");
    }
#endif
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
#if TMR_AIR48_ENABLED
```

**변경 판단**　구동 시간이 끝났다는 사실만으로 정지를 확정할 수 없어. 정지 교환의 순서와 실행 시간을 확인한 뒤 별도 DISARM 절차로 넘어가야 해.

### 교체 코드 · 입력용

**역할**　회신 원문과 순번, 시각을 확인하고 다음 요청 단계를 결정해.

**연결**　REST와 DONE의 검증 결과 및 ECHO를 받아 단계와 회신 횟수를 올려.

**변경**　두 구동 모드가 정지 교환과 선택 수락 기록을 공유해. 정지 확인과 일반 KEEP을 구분해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L172-L189) 기준 172~189행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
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
```

## 23. link44_reply_locked · 거절

**기존 코드**　선택 거절 메시지인 N67을 해석하는 분기가 공중에서만 열렸어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　STM32가 보낸 거절을 현재 요청과 대조해야 시작 전에 거절된 시험과 회전 도중 멎은 시험을 구분할 수 있어. STM32의 9번과 함께 바꿔.

### 교체 코드 · 입력용

**역할**　선택 거절과 정상 응답을 구분하고 회신 순서를 확인해.

**연결**　UART가 보낸 줄과 현재 시험 정보를 비교해 취소 이유 또는 다음 상태를 남겨.

**변경**　GD1에서도 대응하는 N67만 받아 첫 선택 실패를 표시해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L140-L140) 기준 140~140행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 24. link44_check_locked

**기존 코드**　전체 회신 횟수와 START 이후 유지 시간의 상한을 공중에서만 적용했어.

```c
    if (TMR_AIR48_ENABLED && (preview_owner.echoes >= LINK44_COUNT ||
```

**변경 판단**　짧은 응답은 계속 오더라도 종료 단계에 도달하지 못할 수 있어. 지면도 별도의 전체 기한으로 묶어. 이 기한은 모터의 5초 출력 제한을 늘리지 않아.

### 교체 코드 · 입력용

**역할**　통신 기한과 세션 유효성을 반복 확인해.

**연결**　송수신 루프의 현재 시각과 회신 횟수를 읽어 cancel_bench_trial을 호출해.

**변경**　두 구동 모드에 회신 수 상한과 시작 후 8초 제한을 적용해. 모터 5초 제한은 STM32에서 별도로 걸어.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L116-L116) 기준 116~116행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    if (TMR_DRIVE_LINK_ENABLED && (preview_owner.echoes >= LINK44_COUNT ||
```

## 25. link44_begin_locked · 시각

**기존 코드**　공중 요청에서만 페어링 제안이 들어온 뒤 선택을 수락하기까지의 경과 시간을 기록했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　사용자 입력 때 남은 시간과 실제 UART 전송 때 남은 시간을 비교하려면 두 시점이 모두 필요해. 69번의 송신 시각과 함께 읽어.

### 교체 코드 · 입력용

**역할**　시작 시각과 선택 요청 당시 조건을 보존해.

**연결**　브라우저 요청 시각과 직전 회신으로 sel67을 만들어 종료 JSON에 넘겨.

**변경**　GD1도 선택 당시 남은 시간과 접수 시각을 기록해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L98-L98) 기준 98~98행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 26. link44_begin_locked · 상태

**기존 코드**　시작 시 감속 여부와 한 축의 최고 누계만 초기화했어.

```c
#if TMR_AIR48_ENABLED
    link44.coasting = false;
    link44.peak = 0;
#endif
```

**변경 판단**　지난 진행량이나 PI 진입 표시가 남으면 정상 출발도 후퇴 또는 재출발로 판단할 수 있어. 양쪽 원점이 정해질 때 새 상태도 초기화해.

### 교체 코드 · 입력용

**역할**　시험 한 건의 소유권과 기준점을 정해.

**연결**　선택이 수락되면 현재 TEL을 기록하고 다음 운동 검사에 사용해.

**변경**　시험마다 감속, PI 진입 표시와 양쪽 최대 진행량을 초기화해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L86-L89) 기준 86~89행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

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

## 27. link44_valid_locked

**기존 코드**　공중 이외의 모드에서는 좌우 누계가 처음과 같아야만 유효했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　정지 통신 검사 기준으로는 지면에서 첫 카운트가 들어오는 순간 실패해. 구동 중에는 방향·속도·한도를 모두 검사하는 함수로 넘겨.

### 교체 코드 · 입력용

**역할**　현재 보드, 세션, 태그와 수신 상태를 함께 검증해.

**연결**　link44_check_locked와 link44_tel_locked가 호출해 승인 여부를 받아.

**변경**　구동 중에는 모드별 운동 검사를 호출하고 센서 전용에서는 두 누계 불변 검사를 유지해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L55-L55) 기준 55~55행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 28. air48_telemetry_locked · 공중 분기 종료

**기존 코드**　단측 감속 중에 짧은 역방향 속도를 허용하는 식이 함수의 마지막이었어.

```c
    return cps >= 0 || (dp.phase == DP_KEEP1 && elapsed < 5900U && cps >= -40);
}
```

**변경 판단**　우회전에서 오른쪽의 음수 속도는 구동 중에도 정상이야. 단측 전진 기준이 지면 판정에 섞이지 않도록 29번의 분기를 여기서 닫아.

### 교체 코드 · 입력용

**역할**　수신한 TEL의 운동 상태를 대조해.

**연결**　기존 단측 궤도 검사 결과를 link44_valid_locked에 반환해.

**변경**　단측 검사만 #else 안에 남기고 함수 끝에서 GD1 분기를 닫아. 아래 기존 #endif는 유지해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L43-L44) 기준 43~44행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    return cps >= 0 || (dp.phase == DP_KEEP1 && elapsed < 5900U && cps >= -40);
#endif
}
```

## 29. air48_telemetry_locked · 지면 분기

**기존 코드**　공중은 [한쪽만 90‰이고 반대쪽은 정지](../../esp32_wifi_link/main/bench/link44.inc#L20-L32)했는지 검사했어.

```c
#if TMR_AIR48_ENABLED
/* Observe only a powered-to-zero transition in the selected AS1 run.
 * The STM32 checks each individual count. The ESP32 sees 100 ms TEL. */
static bool air48_telemetry_locked(const stm_telemetry_t *t)
{
    const bool left = link44.id.tag[3] == 'L';
```

**변경 판단**　지면의 정상 출발은 +120 / −120‰이고 이후 보정값도 서로 달라질 수 있어. 출발·보정·감속 순서와 두 부호를 검사해야 정상 회전과 잘못된 재출력을 구분해. ESP32는 약 100 ms마다 보고를 받으므로 짧은 변화는 STM32가 확인해.

### 교체 코드 · 입력용

**역할**　보고된 방향, PWM, 속도와 시간 순서가 선택한 시험과 맞는지 검사해.

**연결**　link44_valid_locked가 최신 TEL을 넘겨. 불일치하면 시험을 취소해.

**변경**　양쪽이 반대 방향인 출발과 PI, 두 출력이 모두 0인 감속을 구분해. 기동 보고 없이 PI가 보이거나 감속 후 재출력되면 거절해.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L15-L20) 기준 15~20행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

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
    const bool left = link44.id.tag[3] == 'L';
```

## 30. link44 상태

**기존 코드**　감속 중인지와 한 궤도의 최고 누계를 저장했어.

```c
#if TMR_AIR48_ENABLED
    bool coasting;
    int64_t peak;
#endif
```

**변경 판단**　지면은 한쪽만 멎거나 한쪽만 되돌아갈 수 있어. 축별 최고 진행량 두 개와 공통 PI 진입 여부를 보관해야 19번과 29번의 대조가 가능해.

### 교체 코드 · 입력용

**역할**　시험 식별자와 텔레메트리 대조 기준을 보관해.

**연결**　link44_begin_locked가 초기화하고 link44_tel_locked가 갱신해.

**변경**　지면은 PI 진입 여부와 각 축의 최대 진행량을 따로 저장해. 공중은 기존 단일 peak를 써.

**교체 범위**　[esp32_wifi_link/main/bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L8-L11) 기준 8~11행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
    bool coasting;
#if TMR_GROUND179_ENABLED
    bool regulating;
    uint32_t seen_l, seen_r;
#else
    int64_t peak;
#endif
#endif
```

<a id="file7"></a>

# ESP32 / bench/bench_web.inc

## 31. pv_snapshot · 시작 기록

**기존 코드**　공중 모드에서만 잠금을 잡은 동안 sel67을 복사하고, 잠금을 푼 뒤 복사본을 JSON에 넣었어.

```c
#if TMR_AIR48_ENABLED
    const sel67_t d = sel67;
#endif
    xSemaphoreGive(s_stm_lock);
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면에서도 선택 접수와 UART 송신 사이의 지연을 추적해야 해. 두 조건을 같이 바꿔야 일관된 한 시점의 값으로 기록하고 문자열을 만드는 동안에는 다른 처리를 막지 않아.

### 교체 코드 · 입력용

**역할**　종료 기록을 읽을 때 같은 시점의 진단과 정지 증거를 묶어.

**연결**　잠금 안에서 sel67을 복사하고 잠금 해제 뒤 요청자 JSON에 붙여.

**변경**　GD1에서도 시작 전 거절과 송신 이후의 중단을 나눌 수 있게 해.

**교체 범위**　[esp32_wifi_link/main/bench/bench_web.inc](../../esp32_wifi_link/main/bench/bench_web.inc#L300-L304) 기준 300~304행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
    const sel67_t d = sel67;
#endif
    xSemaphoreGive(s_stm_lock);
#if TMR_DRIVE_LINK_ENABLED
```

## 32. pv_snapshot · 화면 식별

**기존 코드**　pv_state에 소유자, 선택 번호, 승인 번호와 대상은 담았지만 지면 시험을 뜻하는 표식은 없었어.

```c
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
```

**변경 판단**　공중과 지면 모두 drive가 참일 수 있어. 지면 상태에만 gd1을 붙여야 38번에서 현재 탭에 맞는 상태인지 구분할 수 있어.

### 교체 코드 · 입력용

**역할**　현재 웹 세션과 시험 상태를 JSON으로 직렬화해.

**연결**　ws_broadcast를 거쳐 화면의 ws.onmessage가 읽어.

**변경**　GD1이 보낸 상태에 gd1 표식을 넣어 다른 펌웨어의 화면 응답을 구별해.

**교체 범위**　[esp32_wifi_link/main/bench/bench_web.inc](../../esp32_wifi_link/main/bench/bench_web.inc#L198-L199) 기준 198~199행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_GROUND179_ENABLED
        ",\"gd1\":true"
#endif
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
```

## 33. pv_snapshot · 종료

**기존 코드**　완료 판정에 공중은 dp.calculated를, 그 외에는 회신 45회 충족 여부를 썼어.

```c
                (!pv_public.reason && (TMR_AIR48_ENABLED ? dp.calculated : preview_owner.echoes == LINK44_COUNT) ?
```

**변경 판단**　회신 횟수만으로는 양쪽 궤도가 정지했는지 알 수 없어. 지면도 DONE을 확인하고 별도 정지 절차까지 마쳐야 완료를 표시하도록 구동 경로를 공유해.

### 교체 코드 · 입력용

**역할**　브라우저로 보낼 현재 진행과 종료 상태를 확정해.

**연결**　시험 상태와 계산 완료 여부를 읽고 LINK_OK 또는 중단 상태를 반환해.

**변경**　두 구동 모드 모두 DONE 확인 결과를 요구해. 45회 통신 확인은 센서 모드에만 써.

**교체 범위**　[esp32_wifi_link/main/bench/bench_web.inc](../../esp32_wifi_link/main/bench/bench_web.inc#L190-L190) 기준 190~190행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
                (!pv_public.reason && (TMR_DRIVE_LINK_ENABLED ? dp.calculated : preview_owner.echoes == LINK44_COUNT) ?
```

## 34. SEL67_LIMIT · sel67_t

**기존 코드**　공중 선택에서만 제안의 유효 시간 중 40 ms를 남겨 두고 선택 이력을 선언했어.

```c
enum { SEL67_LIMIT = SENSOR41_WAIT - (TMR_AIR48_ENABLED ? 40 : 0) };
_Static_assert(SEL67_LIMIT > WS_PERIOD_MS, "selection window");
#if TMR_AIR48_ENABLED
```

**변경 판단**　화면에서 제때 수락해도 UART로 보내기 직전에 기한을 넘길 수 있어. 기존 40 ms 여유와 이력을 그대로 써서 25번의 접수와 69번의 송신을 같은 기준으로 검사해.

### 교체 코드 · 입력용

**역할**　선택 승인 번호의 사용 가능 시간과 시작 기록 형식을 정해.

**연결**　요청 처리와 preview_write가 남은 시간을 검사하고 pv_snapshot이 읽어.

**변경**　구동 모드에서는 전송 여유 40 ms를 남기고 첫 접수 이력을 사용해.

**교체 범위**　[esp32_wifi_link/main/bench/bench_web.inc](../../esp32_wifi_link/main/bench/bench_web.inc#L7-L9) 기준 7~9행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
enum { SEL67_LIMIT = SENSOR41_WAIT - (TMR_DRIVE_LINK_ENABLED ? 40 : 0) };
_Static_assert(SEL67_LIMIT > WS_PERIOD_MS, "selection window");
#if TMR_DRIVE_LINK_ENABLED
```

<a id="file8"></a>

# ESP32 / ui/air48.inc

## 35. PAGE · save.onclick

**기존 코드**　저장하는 파일명이 항상 TMR_C48_로 시작했어.

```c
    "  a.download='TMR_C48_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
```

**변경 판단**　공중과 지면은 목표와 정상 출력의 부호가 달라. 파일을 고를 때부터 구분할 수 있게 지면에만 별도 접두어를 붙여. 파일 안의 시험 조건은 39번에서 확인해.

### 교체 코드 · 입력용

**역할**　브라우저가 가지고 있는 한 시험의 이력을 JSON 파일로 저장해.

**연결**　종료한 record를 직렬화해 다운로드 링크에 연결해.

**변경**　파일 이름을 TMR_G179_로 구분해서 C-48 기록과 섞이지 않게 해.

**교체 범위**　[esp32_wifi_link/main/ui/air48.inc](../../esp32_wifi_link/main/ui/air48.inc#L180-L180) 기준 180~180행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_GROUND179_ENABLED
    "  a.download='TMR_G179_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#else
    "  a.download='TMR_C48_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
#endif
```

## 36. PAGE · ws.onmessage · 유지

**기존 코드**　화면은 W 유지를 요청하고 승인 번호가 들어오면 AS1_HOLD를 보냈어.

```c
    "  result.textContent=(epoch.side==='L'?'왼쪽':'오른쪽')+' 전진 시험 · W 유지';\n"
    "  get('detail').textContent='STM32 회신 '+x.echoes+'건';\n"
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)send('AS1_HOLD',',k='+x.k44+',sel=1');\n"
```

**변경 판단**　시작만 지면 명령으로 바꾸면 유지 단계에서 상대가 공중 명령을 받게 돼. 화면의 키 안내와 유지 명령을 함께 바꾸고 회신 대기와 전송 간격은 그대로 둬.

### 교체 코드 · 입력용

**역할**　유효한 상태와 새 승인 번호가 도착하면 유지 메시지를 한 번 보내.

**연결**　키와 이전 ACK를 확인하고 ESP32에 GD1_HOLD를 전달해.

**변경**　D 유지 표시와 전용 메시지로 바꿔. 75 ms 간격과 승인 번호 조건은 유지해.

**교체 범위**　[esp32_wifi_link/main/ui/air48.inc](../../esp32_wifi_link/main/ui/air48.inc#L172-L174) 기준 172~174행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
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
```

## 37. PAGE · ws.onmessage · 대상

**기존 코드**　선택한 쪽에 따라 회신의 target이 왼쪽 1 또는 오른쪽 2인지 확인했어.

```c
    "      x.target!==(epoch.side==='L'?1:2)||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
```

**변경 판단**　지면 우회전은 [두 축을 뜻하는 DP_BOTH](../../esp32_wifi_link/main/bench/bench_plan.h#L17-L17)를 사용해. 기존 식은 D도 오른쪽 단측으로 해석해 정상 회신인 0을 거절해. 대상만 바꾸고 회신 수 검사는 유지해.

### 교체 코드 · 입력용

**역할**　현재 세션과 목표를 매 상태마다 대조해.

**연결**　선택 회신의 target과 echoes가 맞을 때만 기록과 정지 검사로 넘어가.

**변경**　지면에서는 DP_BOTH의 값 0만 허용해.

**교체 범위**　[esp32_wifi_link/main/ui/air48.inc](../../esp32_wifi_link/main/ui/air48.inc#L155-L155) 기준 155~155행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_GROUND179_ENABLED
    "      x.target!==0||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#else
    "      x.target!==(epoch.side==='L'?1:2)||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>96)return lost();\n"
#endif
```

## 38. PAGE · ws.onmessage · 유형

**기존 코드**　완료 전 pv_state와 pv_ack는 모두 종류를 확인한 뒤 수신 시각을 갱신했어.

```c
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
    "  tick();\n"
```

**변경 판단**　32번에서 지면 표식을 붙이는 메시지는 pv_state야. 그 상태를 확인하기 전에 수신 시각을 갱신하면 잘못된 화면의 연결도 유효해 보일 수 있어. 공통 ACK에는 이 표식을 요구하지 않아.

### 교체 코드 · 입력용

**역할**　수신한 웹소켓 상태를 현재 화면에 반영해.

**연결**　pv_snapshot의 식별자를 검사한 뒤에만 화면의 보드 상태를 갱신해.

**변경**　GD1 상태에서 gd1 표식이 없으면 lost로 종료해. ACK 형식은 유지해.

**교체 범위**　[esp32_wifi_link/main/ui/air48.inc](../../esp32_wifi_link/main/ui/air48.inc#L137-L138) 기준 137~138행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
#if TMR_GROUND179_ENABLED
    "  if(x.kind==='pv_state'&&x.gd1!==true)return lost();\n"
#endif
    "  tick();\n"
```

## 39. PAGE · start · arm.onclick · keydown · keyup

**기존 코드**　공중 시험은 새 W 입력에서 시작해 W를 놓으면 취소했고 단측 시험 조건을 JSON에 남겼어.

```c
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
```

**변경 판단**　사용자가 누르는 키, 시작 요청, 취소할 키가 모두 같은 동작을 가리켜야 해. D로 세 곳을 맞추고 JSON에 출발값과 PI 목표를 구분해 남겨. 누른 채 준비하거나 자동 반복으로 다시 시작하는 동작은 계속 거부해.

### 교체 코드 · 입력용

**역할**　준비와 새 키 입력을 구분하고 사용자가 유지하는 동안 한 번만 시작해.

**연결**　세션, 방향, 승인 번호를 start가 확인해 GD1_D를 보내고 키를 놓으면 cancel이 RELEASE를 보내.

**변경**　GD1은 새 D 입력으로 제한해. JSON에 목표, 출발값과 카펫 조건을 넣어. 기존 초점, 자동 반복, Space 검사를 유지해.

**교체 범위**　[esp32_wifi_link/main/ui/air48.inc](../../esp32_wifi_link/main/ui/air48.inc#L96-L116) 기준 96~116행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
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
```

## 40. PAGE · tags

**기존 코드**　L과 R을 각각 왼쪽·오른쪽 단측 태그에 연결했어.

```c
    "const tags={L:'MXULF090050143',R:'MXURF090050167'};\n"
```

**변경 판단**　한쪽 전진과 두 축 우회전은 다른 명령이야. D 하나를 3번에서 허용한 고정 태그와 일치시키면 화면과 수신부가 서로 다른 계획을 선택할 여지가 줄어들어.

### 교체 코드 · 입력용

**역할**　허용하는 키와 시험 태그를 정해.

**연결**　방향 선택을 draw와 start가 태그로 변환해.

**변경**　지면에서는 D에 단일 태그만 연결해.

**교체 범위**　[esp32_wifi_link/main/ui/air48.inc](../../esp32_wifi_link/main/ui/air48.inc#L46-L46) 기준 46~46행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_GROUND179_ENABLED
    "const tags={D:'G179D12040005S'};\n"
#else
    "const tags={L:'MXULF090050143',R:'MXURF090050167'};\n"
#endif
```

## 41. PAGE · header와 입력

**기존 코드**　공중 고정을 확인하고 전진시킬 궤도 하나를 선택하는 화면이었어.

```c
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
```

**변경 판단**　지면에서는 양쪽이 반대 방향으로 움직여. 준비하기 전에 바닥 조건과 두 방향, 출발 12%와 보정 상한 10%의 차이를 볼 수 있어야 해. 체크는 사용자의 확인만 기록하며 실제 바닥을 감지하지 않아.

### 교체 코드 · 입력용

**역할**　현재 방향과 출력 한도를 보여 주고 사용자의 확인을 받아.

**연결**　체크박스와 방향 선택을 draw와 arm.onclick에서 검사해.

**변경**　지면의 선택지는 D 하나야. 두 궤도의 방향, 기동 출력과 PI 한도를 구분하고 기존 K1 패널을 유지해.

**교체 범위**　[esp32_wifi_link/main/ui/air48.inc](../../esp32_wifi_link/main/ui/air48.inc#L20-L30) 기준 20~30행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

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

## 42. PAGE · title

**기존 코드**　브라우저 탭 제목이 공중 단측 시험으로 고정돼 있었어.

```c
    "<title>C-48 · 공중 단측 전진</title>\n"
```

**변경 판단**　같은 주소에서 빌드에 따라 동작이 달라져. 탭을 전환할 때도 지면 시험을 식별할 수 있게 해. 실제 수신 데이터는 38번에서 다시 확인해.

### 교체 코드 · 입력용

**역할**　브라우저 탭에 시험 종류를 표시해.

**연결**　ESP32의 HTTP 응답을 읽은 브라우저가 탭 이름을 보여 줘.

**변경**　지면 179와 공중 C-48의 제목을 분리해.

**교체 범위**　[esp32_wifi_link/main/ui/air48.inc](../../esp32_wifi_link/main/ui/air48.inc#L6-L6) 기준 6~6행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_GROUND179_ENABLED
    "<title>지면 179 · 제자리 우회전</title>\n"
#else
    "<title>C-48 · 공중 단측 전진</title>\n"
#endif
```

<a id="file9"></a>

# ESP32 / ui/k1_panel.inc

## 43. k1Panel.update · 문구

**기존 코드**　대조 결과 문구는 공중 시험과 센서 전용 상태만 구분했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　전압 대조가 같아도 준비 뒤 실행되는 동작은 달라. 지면에서 확인된 모드를 우회전으로 명시하고, 준비 가능 여부는 별도 검사에 맡겨.

### 교체 코드 · 입력용

**역할**　보드 대조와 데이터 신선도 결과를 표시해.

**연결**　대조 상태와 표시 이름을 읽어 link.textContent를 갱신해.

**변경**　GD1 지면 우회전임을 함께 보여 줘. 이 문구만으로는 모터를 허가하지 않아.

**교체 범위**　[esp32_wifi_link/main/ui/k1_panel.inc](../../esp32_wifi_link/main/ui/k1_panel.inc#L77-L77) 기준 77~77행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_GROUND179_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD1 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_AIR48_ENABLED
```

## 44. k1Panel.update · 모드

**기존 코드**　공중 빌드에서는 AIR048과 구동 플래그를 확인하고 나머지는 센서 모드로 대조했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면의 두 보드가 모두 GND179로 합의했는지 표시해야 해. 이름과 구동 플래그를 함께 대조하면 센서 전용 응답이나 공중 시험 응답을 지면과 일치한다고 표시하지 않아.

### 교체 코드 · 입력용

**역할**　수신한 보드 대조 상태가 이 화면과 맞는지 확인해.

**연결**　ESP32 상태의 mode와 drive를 읽어 보드 표시를 정해.

**변경**　GND179와 구동 플래그가 함께 확인될 때만 해당 모드로 표시해.

**교체 범위**　[esp32_wifi_link/main/ui/k1_panel.inc](../../esp32_wifi_link/main/ui/k1_panel.inc#L58-L58) 기준 58~58행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_GROUND179_ENABLED
    "    if(p&&p.mode==='GND179'&&p.drive===true){\n"
#elif TMR_AIR48_ENABLED
```

## 45. K1 패널 제목

**기존 코드**　전압 패널 자체의 제목은 공중 C-48 또는 센서 C-41 중 하나였어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　탭 제목이 가려진 상태에서도 전압을 보고 있는 시험을 구분할 수 있게 해. 이 제목은 빌드에서 정해지고 현재 통신 상태는 44번에서 따로 판단해.

### 교체 코드 · 입력용

**역할**　전단·후단 전압을 읽기 전용으로 표시해.

**연결**　PAGE가 포함한 패널을 브라우저가 그려.

**변경**　지면 빌드의 패널 제목을 지면 179로 고정해.

**교체 범위**　[esp32_wifi_link/main/ui/k1_panel.inc](../../esp32_wifi_link/main/ui/k1_panel.inc#L14-L14) 기준 14~14행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_GROUND179_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 179</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_AIR48_ENABLED
```

<a id="macro"></a>

# 같은 이름만 바뀌는 6개 파일

표에 있는 마지막 여섯 파일에서만 파일별로 모두 바꿔도 돼. 이미 바꿨다면 이 아래 코드는 대조용이야.

<a id="file10"></a>

# STM32 / k1_runtime.inc

## 46. k1_service_poll

**기존 코드**　두 전류·두 온도 입력의 평균이 ADC 양 끝에 붙었는지 매 블록 검사하는 코드는 공중에서만 실행됐어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　온도 보고는 1초 간격이라 그 보고만 기다리면 입력 이상을 늦게 발견할 수 있어. 지면에서도 100 ms 블록마다 네 입력의 범위를 확인해. 이 검사는 실제 과전류·과열 차단 기능을 제공하지 않아.

### 교체 코드 · 입력용

**역할**　완료한 DMA 반쪽을 처리하고 전압·전류·온도를 게시해.

**연결**　ADC 합계 검사 결과를 구동 직전 검사에 넘겨.

**변경**　지면에서도 매 블록의 채널 단선·범위 검사를 적용해.

**교체 범위**　[stm32_uart_mvp/Core/Src/k1_runtime.inc](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L489-L489) 기준 489~489행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 47. k1_stop_sampling

**기존 코드**　ADC 수집이 중단될 때 구동 시험을 즉시 취소하는 호출은 공중에만 있었어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　수집이 멎으면 새 전압과 센서 표본이 오지 않아. 다음 표본을 기다리지 않고 오류를 발견한 곳에서 지면 구동도 중단해야 해.

### 교체 코드 · 입력용

**역할**　ADC 실패를 기록하고 샘플링을 중단해.

**연결**　ADC 오류를 air48_trip에 즉시 넘겨.

**변경**　GD1도 ADC가 중단되면 두 출력을 해제해.

**교체 범위**　[stm32_uart_mvp/Core/Src/k1_runtime.inc](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L237-L237) 기준 237~237행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 48. air48_channels_ok

**기존 코드**　채널 검사 결과를 담는 air48_channels_ok를 공중 빌드에만 선언했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　46번이 값을 쓰고 54번이 읽어. 두 곳이 지면에서도 같은 결과를 보려면 저장 공간도 같은 조건에서 선언해야 해.

### 교체 코드 · 입력용

**역할**　직전 전류·온도 채널의 유효 여부를 보관해.

**연결**　k1_service_poll이 쓰고 air48_capture가 읽어.

**변경**　지면 모드에도 이 채널 검사 결과를 둬.

**교체 범위**　[stm32_uart_mvp/Core/Src/k1_runtime.inc](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L32-L32) 기준 32~32행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

<a id="file11"></a>

# STM32 / main.c

## 49. main · 수신 이후

**기존 코드**　공중이 아닌 K1 구성은 UART 처리와 센서 처리 뒤에 k1_service_poll을 호출했어.

```c
#if TMR_K1_RUNTIME_ENABLED && !TMR_AIR48_ENABLED
```

**변경 판단**　50번에서 지면의 정기 갱신을 수신 앞으로 옮겨. 이 자리는 기존 센서용 호출만 남겨야 같은 루프에서 정기 갱신을 두 번 예약하지 않아. DMA 완료 시 추가 확인은 54번에서 맡아.

### 교체 코드 · 입력용

**역할**　일반 모드에서 K1 샘플을 갱신해.

**연결**　UART와 자이로 처리 뒤 센서 전용일 때 k1_service_poll을 불러.

**변경**　구동판에서는 앞에서 처리한 K1 갱신을 여기서 반복하지 않아.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L1585-L1585) 기준 1585~1585행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_K1_RUNTIME_ENABLED && !TMR_DRIVE_LINK_ENABLED
```

## 50. main · 수신 직전

**기존 코드**　UART 처리 전에 중단 조건과 K1을 확인하고 최근 자이로 시각을 저장하는 순서는 공중에만 적용됐어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　명령을 받아 출력을 결정한 뒤에 새 전압을 확인하면 한 번 전의 표본을 쓸 수 있어. 지면도 우선 중단 검사와 센서 갱신을 거친 다음 수신 처리를 시작해.

### 교체 코드 · 입력용

**역할**　주 루프에서 긴급 정지와 입력 갱신을 먼저 처리해.

**연결**　엔코더 게시 뒤 air48_preempt와 K1 처리가 실행되고 UART가 읽어.

**변경**　지면에서도 수신 명령 전에 최신 근거를 확보해.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L1576-L1576) 기준 1576~1576행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 51. main · 초기화

**기존 코드**　센서 통신을 쓰고 공중 옵션이 꺼져 있으면 출력을 0으로 두고 TIM4 모터 초기화를 건너뛰었어.

```c
#if TMR_SENSOR_LINK_BENCH_ENABLED && !TMR_AIR48_ENABLED
```

**변경 판단**　지면도 센서 통신을 사용해서 기존 조건으로는 PWM 초기화를 건너뛰어. 명시적으로 선택된 두 구동 모드만 초기화 경로를 사용하고 기본 SENSOR는 계속 출력을 차단해.

### 교체 코드 · 입력용

**역할**　빌드에 맞게 모터 출력 주변장치를 초기화해.

**연결**　전원 투입 시 선택된 모드를 보고 정지 전용 경로 또는 PWM 초기화 경로로 들어가.

**변경**　GD1은 구동판 초기화를 사용하고 센서판은 출력 0을 유지해.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L1480-L1480) 기준 1480~1480행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_SENSOR_LINK_BENCH_ENABLED && !TMR_DRIVE_LINK_ENABLED
```

## 52. link_diagnostics_process · 이벤트

**기존 코드**　진단 송신 순서 중 air48_log를 읽어 내는 부분은 공중에만 포함됐어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　13번에서 지면 종료 기록을 만들어도 이 호출이 빠지면 USB로 나가지 않아. 기존 송신 순서를 이용해 첫 PI와 중단 사유를 PC까지 전달해.

### 교체 코드 · 입력용

**역할**　USB 기록 중 종료 원인을 한 번 전달해.

**연결**　air48_log가 줄을 반환하면 같은 진단 루프에서 전송해.

**변경**　지면 종료 기록도 기존 송신 순서에 넣어.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L1138-L1138) 기준 1138~1138행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 53. link_diagnostics_process · 버퍼

**기존 코드**　구동용 진단 버퍼는 공중에서 352바이트, 나머지는 256바이트였어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면도 구동 기록과 기존 진단 줄을 같은 버퍼로 보내. 이미 쓰는 구동용 크기를 공유하는 선택이야. 256바이트에서 실제 잘림이 발생했다는 근거는 없어.

### 교체 코드 · 입력용

**역할**　USB로 진단 줄을 순서대로 전송해.

**연결**　air48_log가 채울 버퍼를 확보하고 USB 송신부가 읽어.

**변경**　GD1에도 기존 구동판의 352바이트 공간을 사용해.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L1094-L1094) 기준 1094~1094행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 54. air48_adc_snapshot · air48_capture

**기존 코드**　DMA 완료 순번과 읽을 수 있는 반쪽, ADC 오류와 자이로 시각을 대조하는 함수는 공중에만 있었어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　일반 갱신과 출력 판단 사이에 DMA가 완료될 수 있어. 새 블록 하나는 즉시 반영하고 누락·표본 불일치 또는 자이로 경과 300 ms 이상이면 지면에서도 중단해야 해.

### 교체 코드 · 입력용

**역할**　현재 ADC 진행과 자이로 상태를 확인해.

**연결**　air48_guard가 DMA와 마지막 처리 번호를 대조하고 오류를 받아.

**변경**　두 구동 모드 모두 새 블록 처리와 자이로 신선도 검사를 사용해.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L998-L998) 기준 998~998행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 55. encoder_sample_and_publish

**기존 코드**　좌우 엔코더 시각을 구동 검사에 전달하는 호출은 공중에만 있었어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　누계는 약 5 ms마다, 속도는 약 100 ms마다 바뀌어. 좌우 표본의 시각이 어긋나면 같은 구간의 속력 차이로 볼 수 없어서 PI에 쓰기 전에 두 시각을 대조해.

### 교체 코드 · 입력용

**역할**　두 축의 누계와 최근 속도를 게시해.

**연결**　TIM3과 TIM5의 시각을 air48_encoder_time으로 넘겨.

**변경**　GD1에서도 두 속도가 같은 구간에서 나왔는지 확인할 수 있게 해.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L330-L330) 기준 330~330행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 56. main · C-88 설정

**기존 코드**　C-88 원시 기록 구성 검사에서 공중 구동 조합을 직접 금지했어.

```c
    !TMR_ADC_QUALITY_ENABLED || TMR_AIR48_ENABLED || !TMR_K1_RUNTIME_ENABLED || \
```

**변경 판단**　C-88은 구동을 차단한 상태에서만 확인한 진단이야. 57번의 품질 설정 검사와 별개로 이 구성의 제약도 지면까지 명시해. 두 줄에 걸친 조건이므로 바깥 줄과의 연결은 유지해.

### 교체 코드 · 입력용

**역할**　원시 데이터 저장에 필요한 설정을 검사해.

**연결**　컴파일 전에 C-88과 구동 사용 여부를 검사해.

**변경**　GD1과 C-88의 결합을 거절해. 끝의 역슬래시도 포함해.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L75-L75) 기준 75~75행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    !TMR_ADC_QUALITY_ENABLED || TMR_DRIVE_LINK_ENABLED || !TMR_K1_RUNTIME_ENABLED || \
```

## 57. main · ADC 품질 설정

**기존 코드**　ADC 품질 진단과 공중 모드를 함께 켜면 빌드를 거부했어. 원시 기록도 품질 진단에 의존해.

```c
#if TMR_ADC_QUALITY_ENABLED && (TMR_AIR48_ENABLED || !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED)
```

**변경 판단**　구동 중에 진단까지 돌릴 때의 처리 시간은 검증하지 않았어. 지면에서도 이 조합을 빌드 단계에서 걸러. 46번의 일반 채널 검사는 계속 필요해.

### 교체 코드 · 입력용

**역할**　빌드 조합이 센서 전용 조건을 지키는지 확인해.

**연결**　전처리기가 ADC 품질과 구동 선택을 읽고 충돌하면 빌드를 중단해.

**변경**　GD1에서도 ADC 품질 진단의 동시 선택을 금지해.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L61-L61) 기준 61~61행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_ADC_QUALITY_ENABLED && (TMR_DRIVE_LINK_ENABLED || !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED)
```

## 58. main · air48_port.h

**기존 코드**　air48_port.h와 K1·센서 통신 필수 설정 검사를 공중일 때만 포함했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면에서도 같은 인터페이스로 센서와 출력을 대조해. 필요한 선언을 가져오면서 필수 관측 경로가 빠진 구성도 시작 전에 걸러야 해.

### 교체 코드 · 입력용

**역할**　주 루프와 UART가 교환할 형식과 호출을 선언해.

**연결**　K1과 센서 링크를 요구하는 조건을 포함하고 main에서 참조해.

**변경**　두 구동 모드에 같은 선언과 필수 조건을 적용해.

**교체 범위**　[stm32_uart_mvp/Core/Src/main.c](../../stm32_uart_mvp/Core/Src/main.c#L47-L47) 기준 47~47행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

<a id="file12"></a>

# STM32 / uart_mvp_protocol.c

## 59. uart_mvp_process

**기존 코드**　수신 큐를 처리한 뒤 air48_start를 부르는 코드는 공중에서만 실행됐어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면의 관찰 함수는 PWM 두 값을 예약만 해. 10번에서 바꾼 적용 함수를 이 위치에서 호출해야 앞서 도착한 중단 요청을 처리하고 남은 유효한 예약만 반영해.

### 교체 코드 · 입력용

**역할**　수신 명령과 송신 처리를 주 루프에 연결해.

**연결**　process_rx 다음에 air48_start가 현재 출력을 결정해.

**변경**　GD1도 수신 큐를 먼저 처리한 뒤에만 PWM을 쓸 수 있어.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2709-L2709) 기준 2709~2709행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 60. link44_request · 포함 분기

**기존 코드**　공중에는 air48.inc를 포함하고 나머지는 센서 통신 확인용 요청 처리기로 보냈어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면 명령은 8번에서 선택하고 12번에서 두 축을 검사해. 공통 구동 처리기를 포함해야 이 함수들이 실제 UART 요청에 연결돼. 센서 전용의 통신 검사는 유지해.

### 교체 코드 · 입력용

**역할**　시험 패킷을 담당할 구현을 선택해.

**연결**　UART 수신부가 선택한 구현에 SEL부터 KEEP까지 넘겨.

**변경**　지면과 공중은 air48.inc 내부에서 분기하고 센서 전용은 기존 통신 검사에 남아.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2249-L2249) 기준 2249~2249행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 61. uart_tx_poll

**기존 코드**　구동 검사인 link44_poll을 마친 뒤 현재 시각을 다시 읽는 코드는 공중에서만 실행됐어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　54번이 새 ADC 블록을 처리하는 사이에 시간이 지날 수 있어. 검사 전 시각과 새로 게시된 시각이 뒤집히지 않도록 후속 송신 판단에 쓸 시간을 갱신해.

### 교체 코드 · 입력용

**역할**　보내기 전에 제어 상태와 기한을 다시 확인해.

**연결**　link44_poll이 ADC까지 갱신할 수 있어 송신 판단에 새 시각을 써.

**변경**　두 구동 모드에서 이전 시각으로 다음 기한을 판단하지 않게 해.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L525-L525) 기준 525~525행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 62. uart_mvp_queue_k1

**기존 코드**　공중 시험에서만 각 K1 표본의 전압과 순번·시각을 검사하고 실행 중 이탈하면 시험을 중단했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　BOTH_HIGH라는 분류만으로는 전단과 후단이 얼마나 다른지 알 수 없어. 지면에도 [두 전압 각각 10~16 V, 차이 100 mV 이하](../../shared/air48.h#L28-L32)와 연속 표본 조건을 적용해.

### 교체 코드 · 입력용

**역할**　K1 관측값을 전송 대기열과 구동 조건에 반영해.

**연결**　K1 판정과 두 전압을 받아 air48_high 등으로 게시해.

**변경**　양쪽 전압이 조건을 벗어나면 지면 시험에도 허가를 주지 않아.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L440-L440) 기준 440~440행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 63. link44_poll · 전압 상태

**기존 코드**　두 전압이 구동 범위에 있었는지와 마지막 표본의 순번·시각을 공중에서만 보관했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　이전 표본이 있어야 62번이 순번 누락이나 100 ms 주기 이탈을 구분할 수 있어. 기록과 검사를 같은 모드에서 포함해야 해.

### 교체 코드 · 입력용

**역할**　마지막 승인 전압과 블록 순번을 보관해.

**연결**　uart_mvp_queue_k1이 갱신하고 air48_guard가 읽어.

**변경**　GD1에서 전압과 신선도 검사가 사용할 상태를 선언해.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L367-L367) 기준 367~367행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 64. UART 설정 검사

**기존 코드**　공중 설정에서만 구동용 선언을 읽고 센서 통신·자이로·진단을 요구하거나 별도 출력 시험 및 오류 주입 조합을 거부했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면도 공통 UART 경로에서 명령과 정지 회신을 검사해. 다른 시험이 응답을 바꾸거나 출력을 따로 쓸 수 있는 구성은 컴파일 단계에서 제외해야 해.

### 교체 코드 · 입력용

**역할**　기존 구동 시험이나 오류 주입과 전용 통신의 동시 선택을 막아.

**연결**　UART 컴파일 전에 기능 조합을 검사해.

**변경**　GD1도 같은 배타 조건을 사용해.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L95-L95) 기준 95~95행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

<a id="file13"></a>

# ESP32 / bench/bench_owner.inc

## 65. pv_admit_locked

**기존 코드**　공중 시험에서는 RELEASE 이외의 요청 번호가 직전 번호보다 정확히 1 커야 했어.

```c
    if (TMR_AIR48_ENABLED && msg->op != PV_RELEASE &&
```

**변경 판단**　요청을 놓치거나 같은 명령이 다시 온 상태에서 지면 동작을 이어가지 않도록 해. 중단 요청은 이 연속성 검사에서 계속 제외하고 기존 해제 함수가 검증해.

### 교체 코드 · 입력용

**역할**　웹 세션의 요청 순번과 사용 가능한 승인 번호를 검사해.

**연결**　브라우저 요청을 받아 preview 소유권을 승인하거나 거절해.

**변경**　지면에서도 RELEASE를 제외한 요청 순번이 하나씩 증가해야 해.

**교체 범위**　[esp32_wifi_link/main/bench/bench_owner.inc](../../esp32_wifi_link/main/bench/bench_owner.inc#L208-L208) 기준 208~208행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    if (TMR_DRIVE_LINK_ENABLED && msg->op != PV_RELEASE &&
```

## 66. dry44_inputs_locked

**기존 코드**　공중은 최신 전압·엔코더와 DISARMED 상태 등을 확인했어. 센서 전용 검사는 비상 정지와 양쪽 저전압을 전제로 했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면 구동에는 양쪽 전압이 유효하고 새 명령 전 좌우 출력과 속도가 0이어야 해. 공통 구동 검사를 사용해 시작 전과 이미 실행 중인 세션을 구분해.

### 교체 코드 · 입력용

**역할**　최신 보드 짝, 전압, 운동 상태를 확인해.

**연결**　텔레메트리와 K1을 읽고 시작·유지 허가 검사에 결과를 줘.

**변경**　지면은 구동용 전압과 정지 조건을 요구해.

**교체 범위**　[esp32_wifi_link/main/bench/bench_owner.inc](../../esp32_wifi_link/main/bench/bench_owner.inc#L55-L55) 기준 55~55행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

<a id="file14"></a>

# ESP32 / wifi_link_main.c

## 67. pair41_accept

**기존 코드**　첫 회신 전 새 페어링 제안으로 실패하면 다음 순번과 대조 결과를 공중에서만 기록했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　지면에서도 첫 회신이 없었던 이유를 좁혀야 해. new_offer가 발생한 경우에만 그 직후 제안을 남기면 31번의 시작 이력에서 요청과 새 제안의 순서를 대조할 수 있어.

### 교체 코드 · 입력용

**역할**　보드 짝 확인 줄을 검증하고 회차를 갱신해.

**연결**　새 제안이 진행 중인 선택을 끊었다면 세션 정보와 사유를 저장해.

**변경**　GD1에서도 첫 회신 전 새 제안으로 인한 거절을 판별해.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c#L2505-L2505) 기준 2505~2505행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 68. preview_step

**기존 코드**　공중 이외의 구성에서는 종료 확인을 마친 세션을 화면 재접속 뒤 조건에 따라 정리하고 새 선택을 받을 수 있었어.

```c
    if (!TMR_AIR48_ENABLED && preview_owner.finished && preview_owner.retired &&
```

**변경 판단**　한 번의 기동에서 한 번의 우회전만 비교하려고 해. 지면에서 페이지를 다시 열어도 이전 완료 상태가 자동으로 지워지지 않게 해.

### 교체 코드 · 입력용

**역할**　시험 종료 뒤 세션을 어떻게 처리할지 결정해.

**연결**　종료 표식과 정지를 확인한 뒤 다음 선택 가능 여부를 정해.

**변경**　지면에서도 같은 기동에 두 번째 선택을 자동으로 허용하지 않아.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c#L2440-L2440) 기준 2440~2440행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
    if (!TMR_DRIVE_LINK_ENABLED && preview_owner.finished && preview_owner.retired &&
```

## 69. preview_write

**기존 코드**　공중의 첫 선택을 UART로 쓰기 직전에 제안 경과 시간을 다시 재고 기한이 지나면 송신을 취소했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　접수 이후 대기 때문에 유효 시간이 소진될 수 있어. 34번의 송신 여유를 여기서 다시 확인하고 기한 초과를 sel_window로 남겨야 전송 전 취소를 구분할 수 있어.

### 교체 코드 · 입력용

**역할**　UART에 쓰기 직전 소유권과 송신 기한을 검사해.

**연결**　SEL 송신 조건과 승인 번호가 발행된 뒤 지난 시간을 확인하고 진단 시각을 기록해.

**변경**　GD1의 첫 선택에도 전송 여유와 지연 검사를 적용해.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c#L2294-L2294) 기준 2294~2294행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 70. stm_accept_k1

**기존 코드**　형식을 읽은 K1 표본이 무효이거나 전압과 순번·시각이 조건을 벗어나면 공중 모드만 요청을 바로 취소했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　한 건이 빠진 뒤 다시 정상 전압이 와도 빠진 구간의 상태는 확인할 수 없어. 지면도 표본을 받는 순간 불연속을 검사해 이전 허가가 이어지지 않게 해.

### 교체 코드 · 입력용

**역할**　파싱한 전압을 검사하고 최신 표본으로 게시해.

**연결**　K1 줄에서 얻은 양쪽 전압과 상태를 소유권 검사에 전달해.

**변경**　GD1에서도 불연속이나 범위 이탈에 반응해.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c#L2220-L2220) 기준 2220~2220행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 71. k1_clear

**기존 코드**　K1 정보를 비울 때 공중에서는 k1_lost로 요청까지 취소했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　파싱에 실패하면 70번의 새 표본 검사에 도달하지 못해. 이 경로에서도 지면 요청을 취소해야 마지막 정상 전압을 근거로 동작을 이어가지 않아.

### 교체 코드 · 입력용

**역할**　손실된 K1 관측을 무효화해.

**연결**　수신 오류가 오면 시험 소유권과 보드 짝을 취소해.

**변경**　GD1도 전압 근거가 사라지면 구동 요청을 취소해.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c#L2204-L2204) 기준 2204~2204행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

## 72. ws_broadcast

**기존 코드**　웹소켓 송신 버퍼를 공중에서는 736바이트, 나머지에서는 640바이트로 잡았어.

```c
            char control[TMR_AIR48_ENABLED ? 736 : 640];
```

**변경 판단**　지면도 시작 시각과 정지 증거를 같은 응답에 싣고 gd1까지 추가해. 기존 구동용 크기를 사용해 기록 공간을 확보해. 작은 버퍼에서 이미 문제가 발생했다는 뜻은 아니야.

### 교체 코드 · 입력용

**역할**　웹소켓에 현재 상태를 방송해.

**연결**　wifi_control_snapshot이 채운 버퍼를 연결된 탭에 보내.

**변경**　지면도 진단과 정지 증거가 들어갈 736바이트 버퍼를 써.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c#L856-L856) 기준 856~856행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
            char control[TMR_DRIVE_LINK_ENABLED ? 736 : 640];
```

## 73. ESP32 설정 검사

**기존 코드**　공중에서만 전용 통신 처리와 시험 기능을 요구하고 UART 일부 전송 시험을 금지했어.

```c
#if TMR_AIR48_ENABLED && (!TMR_C41_SENSOR_ONLY || !TMR_ESP_DUTY_BENCH_ENABLED || WIFI_UART_PARTIAL_TEST_MODE)
```

**변경 판단**　지면에서도 두 보드가 동일한 형식으로 명령과 회신을 교환해야 해. 전용 처리기가 없거나 일부 전송을 주입하는 빌드는 64번의 STM32 조건에 맞춰 ESP32에서도 제외해.

### 교체 코드 · 입력용

**역할**　전용 UART 처리와 오류 주입의 조합을 제한해.

**연결**　빌드 옵션에서 C41 경로, 벤치 화면과 오류 주입 여부를 검사해.

**변경**　지면도 기존 전용 통신 경로에서만 컴파일해.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c#L265-L265) 기준 265~265행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED && (!TMR_C41_SENSOR_ONLY || !TMR_ESP_DUTY_BENCH_ENABLED || WIFI_UART_PARTIAL_TEST_MODE)
```

<a id="file15"></a>

# ESP32 / ui/duty_page.inc

## 74. PAGE · 포함 분기

**기존 코드**　웹 페이지를 고르는 곳에서 공중 빌드만 ui/air48.inc를 사용했어.

```c
#if TMR_AIR48_ENABLED
```

**변경 판단**　35~42번의 지면 화면은 그 파일 안에 있어. 마지막으로 페이지 선택 조건도 바꿔야 GD1이 준비된 보드에서 D 전용 화면을 실제로 제공해.

### 교체 코드 · 입력용

**역할**　HTTP로 보낼 단일 페이지를 선택해.

**연결**　브라우저가 HTTP 루트에서 선택된 PAGE를 받아.

**변경**　GD1도 전용 페이지를 쓰고 내부에서 D와 W 화면을 분기해.

**교체 범위**　[esp32_wifi_link/main/ui/duty_page.inc](../../esp32_wifi_link/main/ui/duty_page.inc#L2-L2) 기준 2~2행만 양 끝을 포함해 바꿔. 범위 밖은 유지해.

```c
#if TMR_DRIVE_LINK_ENABLED
```

<a id="check"></a>

# 저장 후 확인

실제 저장본은 이 디렉터리에서 `python3 -B check.py --installed`로 검사해. 이 명령은 소스와 빌드 설정을 바꾸지 않아.

| 확인 | 통과 기준 |
|---|---|
| [문서 복원](check.py) | 이 디렉터리에서 `python3 -B check.py --guide-only`가 기존 코드 73곳과 비교용 발췌 3곳을 Git `05da6cbb`와 대조해. 변경 판단과 설명 네 항목의 유무, 교체 범위, 본문 링크와 복원한 파일 15개의 [해시](hashes.txt)도 확인해. |
| [제어 모의 검사](pivot_cases.py) | `python3 -B check.py --focused`가 임시 복사본에서 [가상 타이머와 엔코더](stm.c), UART 두 방향과 브라우저를 확인해. 양쪽 400 CPS를 주면 출력 크기 120 → 100 → 90 → 79‰, 5초 뒤 0, 회신과 정지 표본 두 건이 필요해. |
| 전체 PC 검사 | `python3 -B check.py`로 기존 SENSOR, 공중 구동, 정지, PC 모니터 회귀 검사를 포함해. 보드 버전 혼합과 재전송은 거부하고 수신 중단 시 출력은 0으로 돌아가야 해. |
| [저장본 대조](check.py) | `python3 -B check.py --installed`가 15개 저장본을 문서에서 복원한 내용과 대조한 뒤 실제 소스로 PC 검사를 실행해. 보드 설치 여부는 확인하지 않아. |

### 지면 우회전용 임시 빌드 설정

소스의 기본 구성은 구동 차단 SENSOR야. 이번 빌드에서는 두 보드에 같은 지면 모드를 지정해. 공중 모드와 지면 모드를 동시에 선택하면 [공유 헤더](../../shared/air48.h)에서 거절해. STM32의 ADC 품질·원시 기록은 구동 차단 상태에서만 허용하므로 지면 모드에서는 둘 다 꺼. 일반 K1·전류·온도 관측은 유지해.

| 대상 | 임시 설정 | 빌드 확인 |
|---|---|---|
| STM32 Debug | [CubeIDE 설정](../../stm32_uart_mvp/.cproject)의 C 컴파일러에 `TMR_GROUND179_ENABLED=1`, `TMR_AIR48_ENABLED=0`, `TMR_ADC_QUALITY_ENABLED=0`, `TMR_ADC_RAW_ENABLED=0`을 사용해. `TMR_ADC_CAPTURE88_ENABLED`는 [기본값 0](../../stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h)을 유지해. | 프로젝트를 새로고침한 뒤 Build Project를 실행해. 새 ELF에서 `GND179,base=`와 `G179D12040005S`를 확인해. |
| ESP32 | [main/CMakeLists.txt](../../esp32_wifi_link/main/CMakeLists.txt)의 컴포넌트 등록 아래에 임시로 `target_compile_definitions(${COMPONENT_LIB} PRIVATE TMR_GROUND179_ENABLED=1 TMR_AIR48_ENABLED=0)`을 한 번만 넣어. | ESP-IDF Build 후 새 앱 BIN에서 `지면 179 · 제자리 우회전`, `GD1_D`, `G179D12040005S`를 확인해. |

두 빌드가 성공해도 보드에 설치된 판은 그대로야. 실제 설치와 전원 조작은 별도 단계야. 임시 설정은 소스 커밋에서 제외해. 원래 설정으로 복원할 때는 STM32에서 지면 선택만 제거하고 품질·원시 기록을 각각 1로 되돌려. ESP32에서는 위 임시 설정 한 줄만 제거해.

**기록 판독**　브라우저 JSON에는 요청과 회신, 종료 증거가 들어가. STM32의 GND179 줄에서 `first`는 실제 PWM을 시작한 뒤 첫 PI를 적용하기까지의 ms, `l/r`는 그때의 출력 크기(‰), `dl/dr`는 마지막으로 검사를 통과해 저장한 축별 진행량이야. `updates=0`이면 첫 PI를 적용하지 않았어. `no_start`는 두 연속 구간을 얻지 못한 경우, `launch_timeout`은 확인 뒤 전환 기한이 지난 경우, `stalled`는 기동 확인 뒤 한쪽 이상이 멎은 경우야. [PC 모니터](../../../04_PC_Serial_Control/tools/monitor_c46.py)는 이 값을 gd_ 열로 남겨.

### PC 모의 관찰

12월 28일에 이 문서의 74개 교체 블록으로 임시 복사본 15개를 복원해 대조했어. 전용 63건과 기존 회귀 431건을 합쳐 494건이 통과했어. 아래 수치는 PC에서 만든 입력에 대한 결과야. 실제 소스에 반영한 뒤에도 `python3 -B check.py --installed`로 15개 파일의 일치와 494건 통과를 확인했어.

| 주입한 조건 | 확인한 동작 |
|---|---|
| 같은 400 CPS를 계속 보고 | 두 축 모두 120 → 100 → 90 → 79‰ 순으로 반영하고 5초에 출력 0. DONE 뒤 정지 증거가 유효할 때만 완료로 표시했어. |
| 177의 두 속력 쌍 700 / 410 → 90 / 50 → 정지 | 첫 PI는 +64 / −99‰, 다음은 +100 / −100‰였어. 다음 구간에 카운트가 증가하지 않으면 `stalled`로 끝났어. 이전 지면의 출발값과 누계는 재현하지 않았어. |
| 첫 PI 직전 수신 줄이 미완성 | 새 출력을 적용하지 않고 `rx_timeout`으로 끝났어. |
| 좌·우에 따로 1카운트씩 총 4회 되돌림 | 허용 시간 안에서 네 번까지 정지 시계를 다시 시작했어. 다섯 번째 감소, 늦은 첫 감소, 200 ms 이후 추가 감소는 각각 `reverse`로 중단했어. |
| AS1과 GD1 보드 혼용, 다른 화면·방향·출발값, 세션 안의 명령 재전송 | 혼용과 잘못된 선택은 시작하지 않았어. 실행 중 중복 명령은 출력을 0으로 돌렸어. |
| DISARM 회신 또는 후속 정지 보고 누락 | STM32의 종료 사유가 done이어도 ESP32는 LINK_UNCONFIRMED, 화면은 정지 미확인으로 남겨야 해. |

**검증 한계**　PC 모형은 카운트를 입력해 제어와 기록만 대조해. 마찰, 미끄러짐, 실제 회전 방향과 각도, 모터 부하, 보드의 타이밍을 재현하지 않아. 12% 기동과 10% 유지가 가능한지는 미확인이고, 보드 빌드·설치·실물 구동은 별도 단계야.
