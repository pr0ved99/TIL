# SENSOR-LINK 169 · 직진과 제자리 회전의 출발 듀티 분리

> 아래 `duty_page.inc` 행 번호는 당시 교체 코드를 복원하는 데 쓰인다. 지금은 [화면 선택기](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L8)에서 분기한다. [현재 plan()](../../esp32_wifi_link/main/ui/duty176.inc#L142) · [현재 configure()](../../esp32_wifi_link/main/ui/duty176.inc#L587)

**입력 완료**　[사용자 저장본 검사](#saved)를 마쳤어. 아래 교체는 반복하지 마. Git `833acf0e`의 수정 전 행 번호 기준이야. [PC 검사](#check) · [출발값 설정](#values) · [STM32](#stm) · [ESP32](#esp) · [화면](#page)

## 지금 바꾸는 것

출발 직후의 PWM을 정하는 설정을 분리해. **이번 입력에서는 직진과 일반 회전을 모두 90‰로 유지해.** 일반 좌회전과 우회전은 `GROUND_TURN_START_PM` 하나를 함께 사용해. 이후 이 값을 바꿀 때는 두 보드를 같은 설정으로 다시 빌드해야 해. 브라우저는 보드가 허용한 값을 표시하고 요청해. 화면에서 출발 듀티를 직접 입력하는 기능은 추가하지 않아.

| 동작 | 출발 설정 | 왼쪽 / 오른쪽 PWM |
|---|---|---|
| 직진 W | `GROUND_STRAIGHT_START_PM` | +90 / +90‰ |
| 일반 좌회전 A | `GROUND_TURN_START_PM` | −90 / +90‰ |
| 일반 우회전 D | `GROUND_TURN_START_PM` | +90 / −90‰ |
| 공중 전용 좌회전 L 선택 후 A | `GROUND_LIFTED_LEFT_PM`과 `GROUND_LIFTED_RIGHT_PM` | −95 / +90‰ |

1. 화면의 `plan()`이 출발 크기를 고정하고 ESP32가 승인된 설정과 대조해. 일반 회전은 한 숫자, 공중 전용 좌회전은 `95/90` 두 숫자를 써.
2. ESP32가 STM32에 시작 명령의 `low`와 `high`를 같은 값으로 보내. STM32가 선택된 동작과 다르면 출력을 시작하지 않아. [기존 시작 처리](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1594-L1608)는 일반 동작에서 한 가지 듀티로 출발하고 공중 전용일 때만 왼쪽을 따로 지정해.
3. 양쪽이 출발하고 속도 표본 조건을 만족해야 PI로 넘어가. [속도 제어기](../../stm32_uart_mvp/Core/Src/speed_controller.c#L87)와 [속도별 기본값](../../shared/ground_pi.def)은 그대로 둬. 회전 목표 400 CPS·5초, 자동 한도 2,100카운트, PWM 상한 100‰, 미출발·역방향·누적 차이 100카운트·키 해제·통신 만료·비상정지 조건을 유지해.
4. 화면과 저장 파일은 169로 구분해. 파일의 `startPm`은 명령에 쓰는 양수 한 개야. `launch`는 부호까지 포함한 왼쪽과 오른쪽의 출발값이야. PC 판독기에서는 기록한 출발 크기, ESP32가 보고한 좌우 값, 완료한 출발 단계를 대조해. 기존 159 파일은 기존 값으로 검사해.

## 입력 순서

**6개 파일, 12곳**이야. 파일마다 큰 행 번호부터 아래 순서대로 양 끝을 포함해 교체해. 각 제목이 원본 위치로 연결돼. 화면의 따옴표·역슬래시·전처리 지시문도 코드에 포함돼. 모든 교체 뒤 저장하고 대조한 다음 빌드해.

| 순서 | 파일 | 원본 행 |
|---|---|---|
| 1 | [shared/ground_pi.h](#values) | 83~87 → 11~16 |
| 2 | [stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](#stm) | 1216 |
| 3 | [esp32_wifi_link/main/bench/bench_plan.h](#esp) | 44 |
| 4 | [esp32_wifi_link/main/bench/bench_ws_parser.inc](#parser) | 40~50 |
| 5 | [esp32_wifi_link/main/bench/bench_feedback.inc](#feedback) | 215 |
| 6 | [esp32_wifi_link/main/ui/duty_page.inc](#page) | 602~604 → 198 → 146 → 102 → 30 → 8 |

<a id="values"></a>

## 1. 공통 설정 · [ground_pi.h](../../shared/ground_pi.h)

### 1. [ground_pi.h 83~87행](../../shared/ground_pi.h#L83-L87) · ground_level_pm · ground_start_pm

- **역할**　두 보드가 명령에 쓰는 출발 크기와 각 궤도에 적용할 크기를 결정해.
- **연결**　ESP32의 parse_ground_selection과 STM32의 speed_plan_ok가 ground_level_pm을 호출해. ground_start_pm은 좌우 PWM을 정할 때 쓰고, ground_sign이 부호를 붙여.
- **변경**　직진은 0, 일반 좌우회전은 A·D, 공중 전용은 L로 구분해. L의 공통 단계값은 오른쪽 90‰이고 왼쪽에만 95‰를 적용해. 알 수 없는 동작은 0으로 돌려줘.
- **교체 범위**　`/* Magnitudes before the first PI window. The nominal point …`로 시작하는 83~87행 전체 교체. 바로 아래 빈 줄은 유지해.

```c
/* The command carries one magnitude. LL alone has a left override. */
static inline uint16_t ground_level_pm(char turn)
{
    switch (turn) {
    case 0: return GROUND_STRAIGHT_START_PM;
    case 'A':
    case 'D': return GROUND_TURN_START_PM;
    case GROUND_LIFTED_LEFT: return GROUND_LIFTED_RIGHT_PM;
    default: return 0;
    }
}

static inline uint16_t ground_start_pm(ground_profile_t p, unsigned side)
{
    if (p.turn == GROUND_LIFTED_LEFT && side == 0U) return GROUND_LIFTED_LEFT_PM;
    return ground_level_pm(p.turn);
}
```

### 2. [ground_pi.h 11~16행](../../shared/ground_pi.h#L11-L16) · 출발 설정 · 컴파일 시 검사

- **역할**　두 보드와 브라우저가 함께 사용하는 출발 듀티를 정해. 90‰는 9%야.
- **연결**　ground_level_pm과 ground_start_pm이 아래 값을 읽고 ESP32가 PAGE에 같은 상수를 넣어.
- **변경**　직진과 일반 회전에 별도 이름을 줘. 두 값은 90으로 두고 특수 공중 시험의 95/90은 고정해. 0 또는 상한 초과 설정은 컴파일 단계에서 거절해.
- **교체 범위**　`#define GROUND_START_PM 90`로 시작하는 11~16행 전체 교체. 바로 아래의 `typedef struct {` 부분은 유지해.

```c
#define GROUND_STRAIGHT_START_PM 90
#define GROUND_TURN_START_PM 90

/* The existing LL comparison stays independent of W, A and D. */
#define GROUND_LIFTED_LEFT 'L'
#define GROUND_LIFTED_LEFT_PM 95
#define GROUND_LIFTED_RIGHT_PM 90
_Static_assert(GROUND_STRAIGHT_START_PM > 0 && GROUND_STRAIGHT_START_PM <= 100,
               "straight start");
_Static_assert(GROUND_TURN_START_PM > 0 && GROUND_TURN_START_PM <= 100,
               "turn start");
_Static_assert(GROUND_LIFTED_LEFT_PM == 95 && GROUND_LIFTED_RIGHT_PM == 90,
               "fixed lifted comparison");
```

<a id="stm"></a>

## 2. STM32 · [uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)

### 3. [uart_mvp_protocol.c 1216행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1216-L1216) · speed_plan_ok

- **역할**　STM32가 시작 명령의 목표, 제어 방식, 출발 크기를 앞에서 선택한 시험과 대조해.
- **연결**　preview_message에서 speed_plan_ok를 통과해야 duty_trial_begin이 첫 단계를 만들고 duty_trial_output이 모터 출력을 결정해.
- **변경**　선택할 때 저장한 trial_profile.turn으로 허용값을 고르게 해. 기존 low와 high 일치 검사, 공중 전용 왼쪽 보정과 출력 상한은 유지해.
- **교체 범위**　`p->high == GROUND_START_PM &&`로 시작하는 1216행 한 줄 교체. 바로 아래의 `p->low == p->high && p->step == 1U && speed.ctl.mode == SPEE…` 부분은 유지해.

```c
        p->high == ground_level_pm(trial_profile.turn) &&
```

<a id="esp"></a>

## 3. ESP32 설정 검사 · [bench_plan.h](../../esp32_wifi_link/main/bench/bench_plan.h)

### 4. [bench_plan.h 44행](../../esp32_wifi_link/main/bench/bench_plan.h#L44-L44) · bench_plan_valid

- **역할**　ESP32가 완성된 시험 설정이 허용된 조합인지 확인해.
- **연결**　parse_ground_selection이 만든 plan을 여기서 검사하고 검사를 통과한 설정을 시험 시작 처리로 전달해.
- **변경**　출발 크기를 동작에 맞춰 대조해. 양쪽 구동·단일 단계·PI 조건은 유지해.
- **교체 범위**　`plan.low == GROUND_START_PM && plan.high == plan.low && plan…`로 시작하는 44행 한 줄 교체. 바로 아래의 `}` 부분은 유지해.

```c
           plan.low == ground_level_pm(plan.ground.turn) && plan.high == plan.low && plan.step == 1U;
```

<a id="parser"></a>

## 4. ESP32 요청 처리 · [bench_ws_parser.inc](../../esp32_wifi_link/main/bench/bench_ws_parser.inc)

### 5. [bench_ws_parser.inc 40~50행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L40-L50) · parse_ground_selection

- **역할**　브라우저가 보낸 방향과 시작 조건을 읽어 ESP32의 시험 설정으로 바꿔.
- **연결**　parse_bench_ws_message → parse_ground_selection → bench_plan_valid. 승인된 low와 high가 STM32로 보내는 시작 명령에 들어가.
- **변경**　일반 회전의 단일 숫자와 공중 전용의 두 숫자를 슬래시로 구분해. 일반 좌회전이 95‰가 돼도 95/90과 섞이지 않아. 입력값을 공통 설정과 비교한 다음 승인된 크기만 사용해.
- **교체 범위**　`if (turn == 'A' && start == GROUND_LIFTED_LEFT_PM) {`로 시작하는 40~50행 전체 교체. 바로 아래의 `};` 부분은 유지해.

```c
    if (turn == 'A' && **cursor == '/') {
        if (start != GROUND_LIFTED_LEFT_PM ||
            !take_u32_field(cursor, "/", &right) || right != GROUND_LIFTED_RIGHT_PM) return false;
        turn = GROUND_LIFTED_LEFT;
        label = "PI_AIR_LEFT";
    } else if (start != ground_level_pm(turn)) return false;
    if (!take_literal(cursor, ",ctl=") || !take_literal(cursor, label)) return false;

    const uint16_t level = ground_level_pm(turn);
    *plan = (dp_plan_t){
        .mode = DP_DOWN, .target = DP_BOTH, .direction = 1,
        .low = level, .high = level, .step = 1, .ctl = SPEED_MODE_PI,
        .ground = {.cps = (int)goal_cps, .seconds = seconds, .limit = limit, .turn = turn}
```

<a id="feedback"></a>

## 5. ESP32 출력 확인 · [bench_feedback.inc](../../esp32_wifi_link/main/bench/bench_feedback.inc)

### 6. [bench_feedback.inc 215행](../../esp32_wifi_link/main/bench/bench_feedback.inc#L215-L215) · bench_output_matches

- **역할**　ESP32가 STM32의 실제 PWM 보고와 현재 단계의 기대 출력을 대조해.
- **연결**　speed_output_matches가 첫 PI 보정 전에 이 함수를 호출해. 이어서 launch_pwm이 좌우 부호와 크기를 계산해.
- **변경**　정지 단계에서 0을 허용하고 회전 출발 때는 선택한 단계값만 허용해. 바로 다음 줄이 양쪽의 실제 부호와 크기를 계속 대조해.
- **교체 범위**　`return (!level || level == GROUND_START_PM) &&`로 시작하는 215행 한 줄 교체. 바로 아래의 `t->left_pwm == launch_pwm(0, level) && t->right_pwm == launc…` 부분은 유지해.

```c
            return (!level || level == ground_level_pm(dp.plan.ground.turn)) &&
```

<a id="page"></a>

## 6. ESP32가 보내는 브라우저 화면 · [duty_page.inc](../../esp32_wifi_link/main/ui/duty_page.inc)

### 7. [duty_page.inc 602~604행](../../esp32_wifi_link/main/ui/duty_page.inc#L602-L604) · mount 내부 키 입력 처리

- **역할**　준비할 때 고정한 설정으로 첫 요청을 만들고 저장할 출발 정보를 남겨.
- **연결**　plan → picked → send → ESP32의 parse_ground_selection. 저장한 startPm과 launch는 PC의 ground119.py가 대조해.
- **변경**　일반 출발은 선택한 크기 하나, 공중 전용은 왼쪽/오른쪽 순서로 전송해. 출발 단계 숫자와 부호가 있는 좌우 출력을 각각 기록해.
- **교체 범위**　`"    log.launch=picked.launch;log.liftedTurn=picked.liftedTu…`로 시작하는 602~604행 전체 교체. 바로 아래의 `"    const label=picked.liftedTurn?'PI_AIR_LEFT':dir==='A'?'…` 부분은 유지해.

```c
    "    log.launch=picked.launch;log.liftedTurn=picked.liftedTurn;log.startPm=picked.value;\n"
    "    const dir=picked.key==='W'?'F':picked.key;\n"
    "    const initial=picked.liftedTurn?liftLeftPm+'/'+picked.value:picked.value;\n"
```

### 8. [duty_page.inc 198행](../../esp32_wifi_link/main/ui/duty_page.inc#L198-L198) · mount 내부 기록 초기화

- **역할**　브라우저가 한 시험의 상태와 엔코더 기록을 담는 객체를 생성해.
- **연결**　mount → collectTrialData → PC 기록 저장. 판독기는 ui로 기존 파일과 새 파일을 구분해.
- **변경**　화면에 표시할 버전과 같은 번호를 사용해. 기존 파일 형식 번호와 상태 목록은 유지해.
- **교체 범위**　`"  const rows=[], log={version:119,ui:159,states:[],telemetr…`로 시작하는 198행 한 줄 교체. 바로 아래의 `"  let pairId=null;\n"` 부분은 유지해.

```c
    "  const rows=[], log={version:119,ui:" BENCH_UI_REV ",states:[],telemetry:[],overflow:false};\n"
```

### 9. [duty_page.inc 146행](../../esp32_wifi_link/main/ui/duty_page.inc#L146-L146) · plan

- **역할**　브라우저가 선택한 동작을 화면 표시, 시험 요청, 응답 검증에 쓸 계획으로 정리해.
- **연결**　plan이 정한 launchPm을 바로 아래 value·lo·hi에서 사용해. launch는 pair와 outputMatches가 사용해.
- **변경**　공중 전용 L을 먼저 구별하고, 직진 W와 일반 회전 A·D에 각각의 설정을 사용해. 직전 줄의 ls와 rs가 방향을 결정해.
- **교체 범위**　`"  const launch=[ls*(liftedTurn?liftLeftPm:launchPm),rs*laun…`로 시작하는 146행 한 줄 교체. 바로 아래의 `"  return {surface,ctl:'PI_GROUND',goal,seconds,limit,ms:sec…` 부분은 유지해.

```c
    "  const launchPm=liftedTurn?liftRightPm:(key==='W'?straightPm:turnPm);\n"
    "  const launch=[ls*(liftedTurn?liftLeftPm:launchPm),rs*launchPm];\n"
```

### 10. [duty_page.inc 102행](../../esp32_wifi_link/main/ui/duty_page.inc#L102-L102) · PAGE의 자바스크립트 상수

- **역할**　ESP32가 화면을 만들 때 공통 헤더의 숫자를 자바스크립트에 포함해.
- **연결**　ground_pi.h → TURN_LITERAL → PAGE → 브라우저 plan 순서로 이어져.
- **변경**　화면에 숫자를 따로 적지 않고 직진·일반 회전·공중 전용 좌우 값을 공통 헤더에서 가져와.
- **교체 범위**　`"const launchPm=" TURN_LITERAL(GROUND_START_PM) ",liftLeftPm…`로 시작하는 102행 한 줄 교체. 바로 아래의 `"const turnCps=" TURN_LITERAL(GROUND_TURN_CPS) ",turnSeconds…` 부분은 유지해.

```c
    "const straightPm=" TURN_LITERAL(GROUND_STRAIGHT_START_PM) ",turnPm=" TURN_LITERAL(GROUND_TURN_START_PM) ";\n"
    "const liftLeftPm=" TURN_LITERAL(GROUND_LIFTED_LEFT_PM) ",liftRightPm=" TURN_LITERAL(GROUND_LIFTED_RIGHT_PM) ";\n"
```

### 11. [duty_page.inc 30행](../../esp32_wifi_link/main/ui/duty_page.inc#L30-L30) · PAGE의 상단 표시

- **역할**　브라우저에서 로봇 시험 화면 버전을 눈으로 확인하는 자리야.
- **연결**　PAGE가 HTTP로 전달되면 브라우저가 제목과 상단 정보를 표시해.
- **변경**　탭 제목과 저장 기록에 쓰는 공통 버전 문자열을 상단에도 사용해.
- **교체 범위**　`"<header><span>TMR　/　SENSOR-LINK 159</span><span id=\"source…`로 시작하는 30행 한 줄 교체. 바로 아래의 `"<h1>궤도 속도와 방향 시험</h1>\n"` 부분은 유지해.

```c
    "<header><span>TMR　/　SENSOR-LINK " BENCH_UI_REV "</span><span id=\"source\">직진 · 회전 · 공중 모터 측정</span></header>\n"
```

### 12. [duty_page.inc 8행](../../esp32_wifi_link/main/ui/duty_page.inc#L8-L8) · PAGE의 버전 정의와 탭 제목

- **역할**　ESP32가 보내는 HTML의 탭 제목과 화면 버전을 정해.
- **연결**　BENCH_UI_REV → 탭 제목·상단 표시·mount의 저장 기록 번호 세 군데에 같은 값이 들어가.
- **변경**　기존 159와 구분하도록 새 화면 번호를 한 곳에 정의해. 첫 줄은 큰따옴표 밖의 C 전처리 지시문이야.
- **교체 범위**　`"<title>TMR 159 · 모터 시험</title>\n"`로 시작하는 8행 한 줄 교체. 바로 아래의 `"<style>\n"` 부분은 유지해.

```c
#define BENCH_UI_REV "169"
    "<title>TMR " BENCH_UI_REV " · 모터 시험</title>\n"
```

<a id="check"></a>

## 입력 후 확인

- 여섯 파일을 저장하면 PC에서 위 교체 블록과 대조할 수 있어. 사용자가 코드를 입력하는 범위는 여기까지야.
- 완료 기준은 W·A·D의 기존 부호와 출발값 유지, 공중 전용 L의 95/90 유지, 서로 다른 설정의 시작 명령 거부, 회전이 끝난 뒤 좌우 출력 0이야. 첫 PI 보정 전과 보정 후의 판정을 따로 검사해.
- 프로젝트 폴더에서 `python3 -B 03_Firmware/tests/ground_pi_169/verify.py --browser`로 안내서 코드를 임시 폴더에 조립해 검사해. `--saved`는 주석과 공백까지 정확히 일치할 때만 통과해.
- [재현 검사](verify.py) · [결과](results.txt). 브라우저와 양 보드 제어 코드를 가상 엔코더에 연결한 PC 시험이야. 보드 빌드·다운로드와 실제 카펫에서의 기동은 미검증이야. 이 단계에서 모터를 돌릴 필요는 없어.
- [168회차의 중단 원인 표시](../../../assets/logs/sensor_design/2026-12-21_sensor_link_168/README.md)는 별도 변경으로 남겨 뒀어. 이번 입력으로 기동 실패가 해결됐다고 판단할 수는 없어.

<a id="saved"></a>

## 사용자 저장본 검사 · `8dda09e7`

- 6개 중 4개 파일은 안내서와 정확히 일치해. `ground_pi.h`는 주석과 서식, `bench_feedback.inc`는 들여쓰기가 달라. 14행의 `staus`는 `stays`의 오타야. 두 파일의 변경 부분을 직접 대조했고 C 전처리 후 공백을 정리한 결과도 같았어.
- 이 차이로 안내서의 엄격한 문자열 일치 검사는 통과하지 않아. PC에서는 저장된 소스를 그대로 사용해 `check133.py --browser`, `check145.py --browser`, `check150.py`를 실행했어. 추가로 임시 복사본에서만 일반 회전 설정을 95‰와 100‰로 바꿔 `variant.py`의 브라우저 검사를 실행했어.
- 브라우저 34건과 판독기 단위 검사 12건이 예상대로 동작했어. 각 설정에서 W·A·D·공중 전용 좌회전이 정상 조건에서 47회 보고 후 멈췄어. 회전 출발값이 맞지 않는 브라우저 요청과 STM32 시작 명령은 모두 출력 전에 거부됐어. [검사 기록](saved-results.txt)
- 저장한 두 설정은 모두 90‰야. 사용자 보드의 빌드·다운로드·카펫 출발은 아직 확인하지 않았어.
