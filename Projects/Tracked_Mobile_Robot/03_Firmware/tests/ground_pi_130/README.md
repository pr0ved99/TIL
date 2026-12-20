# SENSOR-LINK 130 · 직진 PI 400 / 500 CPS 선택

**펌웨어 입력 전 안내서** · [PC 검사 결과](../../../assets/logs/sensor_design/2026-12-20_sensor_link_130/README.md) · [STM32 계산](#step1) · [STM32 통신](#step2) · [ESP32와 화면](#step3) · [검사 순서](#finish)

대리석과 카펫에서 500 CPS에 도달하기 어려웠어. [129회차 분석](../../../assets/logs/sensor_design/2026-12-20_sensor_link_129/README.md)에서 카펫은 102개 출력 중 51개가 10%를 넘게 계산됐어. 이번에는 직진 목표를 400으로 낮췄을 때 출력이 덜 제한되는지 확인할 수 있게 해.

| 항목 | 125 화면 | 130 화면 |
|---|---|---|
| 목표 | 500 CPS 고정 | 400 또는 500 CPS를 직접 선택 |
| 출발 | 양쪽 +90‰ | 그대로 |
| PI 보정의 기본값 | 500일 때 90‰ | 400일 때 79.098‰, 500일 때 90‰ |
| 운전 조건 | 양쪽 전진 W, 최대 2초, 상한 100‰ | 그대로 |
| 저장 | 장소와 세션 | 파일명과 JSON에 목표도 포함 |

**400 CPS 예시**　오른쪽이 350 CPS이면 오차는 +50이야. 적분이 0에서 시작하고 보정 간격이 100 ms이면 기본 79.098‰ + 현재 오차 보정 5‰ + 누적 오차 보정 1‰를 반올림해 85‰가 돼. 실제 출발 단계는 목표와 관계없이 90‰야.

화면에서 선택 → ESP32가 목표를 고정 → STM32가 좌우 속도를 따로 읽고 PI 계산 → ESP32가 보고를 대조 → 화면에서 결과 저장 순서야. 400과 500은 한 번에 하나만 실행해. 중간에 목표를 바꾸는 기능은 없어.

**입력할 곳은 총 22곳이야.** STM32의 두 파일과 ESP32의 한 파일만 열어 줘. 각 항목의 **역할**은 함수 전체가 하는 일, **연결**은 앞뒤 함수와 데이터 흐름, **변경**은 이번에 고치는 부분의 목적이야. `PAGE`는 화면을 담은 문자열이라 브라우저가 어떻게 사용하는지 적었어.

## 입력 순서

행 번호는 Git `00150ff6`의 **수정 전 파일** 기준이야. 파일마다 아래 표 순서대로 큰 행 번호부터 교체해. 각 제목 링크의 시작 행부터 끝 행까지 양 끝을 포함해 코드 블록 전체로 바꾸면 돼. ESP32의 화면 부분은 바깥 큰따옴표와 `\n`도 C 코드에 포함돼. 여러 줄을 수정하는 중에는 빌드하거나 내려받지 마.

| 순서 | 파일 | 교체 시작 행 |
|---|---|---|
| 1 | [speed_controller.c](#step1) · 2곳 | 247 → 27 |
| 2 | [uart_mvp_protocol.c](#step2) · 5곳 | 1660 → 1424 → 1224 → 1115 → 1076 |
| 3 | [wifi_link_main.c](#step3) · 15곳 | 4782 → 4579 → 4283 → 4273 → 4210 → 3793 → 703 → 625 → 601 → 490 → 448 → 352 → 315 → 290 → 268 |

<a id="step1"></a>

## 1. STM32의 PI 계산

[stm32_uart_mvp/Core/Src/speed_controller.c](../../stm32_uart_mvp/Core/Src/speed_controller.c)

### [247행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L247) 교체 · 1-1 update_speed_control

- **역할**　공통 목표와 제어 모드를 검사한 다음 두 궤도의 보정을 시작해.
- **연결**　predict_trial_state → update_speed_control → speed_loop_update → finish_common_target → finish_targets.
- **변경**　400도 500과 같은 PI 전용으로 묶어. 다른 모드가 이 목표를 쓰면 기존 설정 오류 처리로 빠져.
- **교체 범위**　`(goal == 500 && ctl->mode != SPEED_MODE_PI) ||` 한 줄

```c
        ((goal == 400 || goal == 500) && ctl->mode != SPEED_MODE_PI) ||
```

### [27~28행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L27) 교체 · 1-2 base_milli

- **역할**　목표 속도에 대응하는 기본 PWM을 0.001‰ 단위로 반환해.
- **연결**　speed_loop_attach와 speed_loop_update의 설정 검사, calculate_proportional_pwm과 finish_targets의 보정 계산이 이 값을 읽어.
- **변경**　320과 500 사이에서 기존 split_base_milli와 같은 직선 보간을 적용해. 70,376 + 반올림(19,624 × 80 ÷ 180) = 79,098이야. 출발은 그대로 90‰이고 첫 보정부터 79.098‰에 P와 I를 더해. 지면 실측으로 확정한 기본값은 아직 없어.
- **교체 범위**　`case  320: return 70376;`부터 `case  500: return 90000;`까지

```c
    case  320: return 70376;
    case  400: return 79098;  /* Interpolated between 320 and 500 CPS. */
    case  500: return 90000;
```

<a id="step2"></a>

## 2. STM32의 명령과 응답

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)

### [1660행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1660) 교체 · 2-1 preview_intercept

- **역할**　수신한 한 줄이 지면 시험에서 허용되는 명령인지 검사해.
- **연결**　parse_speed_prefix → preview_intercept → duty_uart_parse → preview_message.
- **변경**　고정된 500 검사 대신 공통 허용 목록을 써. 그 아래 기존의 선택 목표와 후속 명령 대조는 유지해.
- **교체 범위**　`bool decoded = !pair && mode == SPEED_MODE_PI && goal == 500 && body && skip < len &&` 한 줄

```c
    bool decoded = !pair && valid_speed_target(goal, mode) && body && skip < len &&
```

### [1424~1425행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1424) 교체 · 2-2 check_keep_prefix

- **역할**　PWM 갱신 직전에 덜 들어온 유지 메시지가 예상한 내용과 같은지 검사해.
- **연결**　apply_motor_output이 호출하고 완성된 줄은 preview_intercept가 따로 검사해.
- **변경**　예상 문자열에 이번 시험의 목표를 넣어. 400 시험에서 정상 유지 메시지를 잘못 거부하지 않도록 해. 일부만 받은 메시지로 구동을 승인하지 않아.
- **교체 범위**　`int n = snprintf(expected, sizeof expected, GROUND_TRIAL_TAG "DUTY_KEEP,seq=%lu,arm=%lu\n",`부터 `(unsigned long)preview.seq + 1UL, (unsigned long)preview.arm);`까지

```c
    int n = snprintf(expected, sizeof expected, GROUND_TRIAL_TAG "DUTY_KEEP,seq=%lu,arm=%lu\n",
                     trial_target_cps, (unsigned long)preview.seq + 1UL, (unsigned long)preview.arm);
```

### [1224행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1224) 교체 · 2-3 speed_plan_ok

- **역할**　선택한 시험이 양쪽 전진 한 단계인지 확인해.
- **연결**　preview_message가 시작 요청을 받으면 이 조건과 duty_trial_begin 결과를 확인해.
- **변경**　허용된 두 목표 모두 90‰로 출발해. 바로 다음 줄의 목표 검사와 low·high·step 검사는 그대로 둬.
- **교체 범위**　`p->high == ((speed.target == 300 || speed.target == 320 || speed.target == 500) ? 90U : 70U) &&` 한 줄

```c
        p->high == 90U &&
```

### [1115행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1115) 교체 · 2-4 send_trial_reply

- **역할**　응답 본문에 현재 시험 태그와 보고 횟수를 붙여 UART로 보내.
- **연결**　send_trial_ack와 send_speed_report 등에서 호출하고 ESP32의 unwrap_speed_reply가 검사해.
- **변경**　첫 번째 %d에 trial_target_cps를 전달해. 다음 %u는 보정 횟수야.
- **교체 범위**　`else if (trial_target_cps) uart_sendf(GROUND_TRIAL_TAG "%u,%s", speed_report_count, text);` 한 줄

```c
    else if (trial_target_cps) uart_sendf(GROUND_TRIAL_TAG "%u,%s", trial_target_cps, speed_report_count, text);
```

### [1076~1092행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1076) 교체 · 2-5 valid_speed_target · parse_speed_prefix

- **역할**　첫 함수가 허용한 목표와 모드를 검사해. 둘째 함수가 UART 메시지 앞부분을 읽어 목표와 본문을 분리해.
- **연결**　preview_intercept가 받은 줄을 나누고 speed_plan_ok와 predict_trial_state가 목표를 재확인해.
- **변경**　전진 PI에 400과 500만 허용해. 송신할 때 %d 자리에 선택한 목표를 넣고 수신할 때 두 문자열을 정확히 대조해. 모르는 태그는 미인식 상태로 돌려줘.
- **교체 범위**　`#define GROUND_TRIAL_TAG "G,2,500,"`부터 두 번째 함수 `parse_speed_prefix`의 마지막 `}`까지

```c
#define GROUND_TRIAL_TAG "G,2,%d,"

static bool valid_speed_target(int cps, char mode)
{
    return mode == SPEED_MODE_PI && (cps == 400 || cps == 500);
}

static const char *parse_speed_prefix(const char *line, int *cps, char *mode)
{
    const size_t n = sizeof "G,2,400," - 1U;
    *mode = 0;
    *cps = 0;
    if (!strncmp(line, "G,2,400,", n)) *cps = 400;
    else if (!strncmp(line, "G,2,500,", n)) *cps = 500;
    else return line;
    *mode = SPEED_MODE_PI;
    return line + n;
}
```

<a id="step3"></a>

## 3. ESP32의 명령과 조종 화면

[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c)

### [4782행](../../esp32_wifi_link/main/wifi_link_main.c#L4782) 교체 · 3-1 pv_snapshot

- **역할**　조종 탭용 상태를 JSON으로 만들어.
- **연결**　pv_publish_locked가 공유한 횟수를 pv_snapshot이 보낸 뒤 브라우저 receive가 대조해.
- **변경**　400 시험에서도 10%에 닿은 횟수 capL과 capR을 전달해.
- **교체 범위**　`if (preview_owner.plan.speed_cps == 500 && len>0 && (size_t)len<size) {` 한 줄

```c
    if (valid_speed_target(preview_owner.plan.speed_cps, preview_owner.plan.ctl) && len>0 && (size_t)len<size) {
```

### [4579~4581행](../../esp32_wifi_link/main/wifi_link_main.c#L4579) 교체 · 3-2 pv_parse

- **역할**　브라우저 명령을 읽어 시험 계획을 만들어.
- **연결**　브라우저 send → pv_parse → dp_search_valid. 승인된 시험 계획은 dp_begin이 사용해.
- **변경**　속도만 지정된 두 값 중에서 받아. 누락·다른 속도·불필요한 필드·후진·다른 출발 듀티는 거절해.
- **교체 범위**　`if (!pv_take(&p,",d=F,cps=500,start=90,ctl=PI_GROUND")) return false;`부터 `.low=90, .high=90, .step=1, .ctl=SPEED_MODE_PI, .speed_cps=500};`까지

```c
        int goal;
        if (pv_take(&p,",d=F,cps=400,start=90,ctl=PI_GROUND")) goal = 400;
        else if (pv_take(&p,",d=F,cps=500,start=90,ctl=PI_GROUND")) goal = 500;
        else return false;
        msg.plan = (dp_plan_t){.mode=DP_DOWN, .target=DP_BOTH, .direction=1,
            .low=90, .high=90, .step=1, .ctl=SPEED_MODE_PI, .speed_cps=goal};
```

### [4283~4287행](../../esp32_wifi_link/main/wifi_link_main.c#L4283) 교체 · 3-3 accept_speed_report · 상한 횟수

- **역할**　검사를 통과한 보정 보고마다 좌우 100‰ 도달 횟수를 세.
- **연결**　accept_speed_report → pv_publish_locked → pv_snapshot → 화면의 보정 횟수.
- **변경**　함수 앞에서 목표와 보고 유효성을 검사했으니 500 전용 분기를 빼고 각 궤도를 한 번씩만 세.
- **교체 범위**　`/* Count accepted DRIVE reports once, regardless of browser refresh rate. */`부터 `if (dp.plan.speed_cps == 500)` 블록의 마지막 `}`까지

```c
    /* Count accepted DRIVE reports once, regardless of browser refresh rate. */
    if (lp == 100) ++dp.cap_left;
    if (rp == 100) ++dp.cap_right;
```

### [4273~4274행](../../esp32_wifi_link/main/wifi_link_main.c#L4273) 교체 · 3-4 accept_speed_report · 보정 행

- **역할**　승인된 속도와 출력 한 쌍을 내부 배열에 저장해.
- **연결**　unwrap_speed_reply에서 목표를 대조한 뒤 accept_speed_report가 dp.rows를 채워. pv_snapshot이 최신 행을 읽어.
- **변경**　좌우 열에 실제 선택한 공통 목표를 저장해. 화면으로 가는 보정 행 여섯 칸의 순서는 유지해.
- **교체 범위**　`dp.rows[dp.corrections] = (room_row_t){lc, rc, (uint16_t)ms,`부터 `(uint16_t)(applied-dp.first_pwm), 500, 500, 0, (uint8_t)lp, (uint8_t)rp};`까지

```c
    dp.rows[dp.corrections] = (room_row_t){lc, rc, (uint16_t)ms,
        (uint16_t)(applied-dp.first_pwm),
        (uint16_t)dp.plan.speed_cps, (uint16_t)dp.plan.speed_cps, 0, (uint8_t)lp, (uint8_t)rp};
```

### [4210행](../../esp32_wifi_link/main/wifi_link_main.c#L4210) 교체 · 3-5 dp_step

- **역할**　현재 단계에 맞게 STM32로 보낼 명령을 만들어.
- **연결**　dp_begin에서 고정한 dp.plan을 읽고 SELECT·START·KEEP을 STM32의 preview_intercept에 전달해.
- **변경**　동일한 시험의 모든 명령에 같은 목표를 넣어. ARM·출력 0·DISARM의 형식은 유지해.
- **교체 범위**　`n = snprintf(line, sizeof line, GROUND_TRIAL_TAG "%s", original);` 한 줄

```c
        n = snprintf(line, sizeof line, GROUND_TRIAL_TAG "%s", dp.plan.speed_cps, original);
```

### [3793~3809행](../../esp32_wifi_link/main/wifi_link_main.c#L3793) 교체 · 3-6 valid_speed_target · parse_speed_prefix

- **역할**　첫 함수가 허용한 목표와 모드를 검사해. 둘째 함수가 UART 메시지 앞부분을 읽어 목표와 본문을 분리해.
- **연결**　dp_search_valid가 요청을 검사하고 unwrap_speed_reply가 STM32 응답을 같은 방식으로 읽어.
- **변경**　전진 PI에 400과 500만 허용해. 송신할 때 %d 자리에 선택한 목표를 넣고 수신할 때 두 문자열을 정확히 대조해. 모르는 태그는 미인식 상태로 돌려줘.
- **교체 범위**　`#define GROUND_TRIAL_TAG "G,2,500,"`부터 두 번째 함수 `parse_speed_prefix`의 마지막 `}`까지

```c
#define GROUND_TRIAL_TAG "G,2,%d,"

static bool valid_speed_target(int cps, char mode)
{
    return mode == SPEED_MODE_PI && (cps == 400 || cps == 500);
}

static const char *parse_speed_prefix(const char *line, int *cps, char *mode)
{
    const size_t n = sizeof "G,2,400," - 1U;
    *mode = 0;
    *cps = 0;
    if (!strncmp(line, "G,2,400,", n)) *cps = 400;
    else if (!strncmp(line, "G,2,500,", n)) *cps = 500;
    else return line;
    *mode = SPEED_MODE_PI;
    return line + n;
}
```

### [703~704행](../../esp32_wifi_link/main/wifi_link_main.c#L703) 교체 · 3-7 mount · keydown 처리

- **역할**　준비 상태에서 W가 처음 눌릴 때 선택 명령을 한 번 보내.
- **연결**　준비 버튼이 저장한 picked → send → ESP32의 pv_parse. PC로 저장할 log도 이때 채워.
- **변경**　화면에서 확정한 목표 하나를 명령과 파일 양쪽에 넣어. W를 누른 뒤 메뉴를 다시 읽지 않아.
- **교체 범위**　`"    Object.assign(log,{surface:picked.surface,boot:state.boot,session:state.session,sel:selection});\n"`부터 `"    send('GROUND2',',k='+state.ticket+',d=F,cps=500,start=90,ctl=PI_GROUND');\n"`까지

```c
    "    Object.assign(log,{surface:picked.surface,goal:picked.goal,boot:state.boot,session:state.session,sel:selection});\n"
    "    send('GROUND2',',k='+state.ticket+',d=F,cps='+picked.goal+',start=90,ctl=PI_GROUND');\n"
```

### [625행](../../esp32_wifi_link/main/wifi_link_main.c#L625) 교체 · 3-8 receive · 결과 표시

- **역할**　보정 횟수와 10% 출력 횟수를 화면에 보여 줘.
- **연결**　pv_snapshot에서 받은 x를 검사한 뒤 compare 영역에 적어.
- **변경**　검사에 통과한 목표 x.goal을 표시해. 시험 결과가 실제 설정과 같아야 해.
- **교체 범위**　`"    $('compare').textContent='PI · 양쪽 500 CPS · 보고 '+n+'회 · 10% 출력 좌 '+x.capL+'회 / 우 '+x.capR+'회';\n"` 한 줄

```c
    "    $('compare').textContent='PI · 양쪽 '+x.goal+' CPS · 보고 '+n+'회 · 10% 출력 좌 '+x.capL+'회 / 우 '+x.capR+'회';\n"
```

### [601행](../../esp32_wifi_link/main/wifi_link_main.c#L601) 교체 · 3-9 receive · 목표 대조

- **역할**　수신한 상태가 선택한 시험과 일치하는지 확인해.
- **연결**　collectTrialData → receive → invalid 또는 결과 표시.
- **변경**　보드가 돌려준 목표를 준비할 때 확정한 값과 대조해. 도중에 목표가 바뀌면 성공으로 처리하지 않아.
- **교체 범위**　`"    if(x.ctl!==picked.ctl || x.goal!==500 || 'path' in x || 'goalR' in x ||\n"` 한 줄

```c
    "    if(x.ctl!==picked.ctl || x.goal!==picked.goal || 'path' in x || 'goalR' in x ||\n"
```

### [490행](../../esp32_wifi_link/main/wifi_link_main.c#L490) 교체 · 3-10 end · 파일 이름

- **역할**　시험 종료 시 이 탭의 기록을 내려받을 링크를 만들어.
- **연결**　end → link.download → PC 기록 저장 → ground119.py.
- **변경**　파일 이름에 목표를 넣어 대리석 400과 500을 구분해. 판독기는 파일 안의 목표와 보드 상태도 대조해.
- **교체 범위**　`"      link.download='ground119-'+log.surface+'-'+log.boot+'-'+log.session+'-'+selection+'.json';\n"` 한 줄

```c
    "      link.download='ground119-'+log.surface+'-'+log.goal+'cps-'+log.boot+'-'+log.session+'-'+selection+'.json';\n"
```

### [448~449행](../../esp32_wifi_link/main/wifi_link_main.c#L448) 교체 · 3-11 controls

- **역할**　현재 선택을 요약하고 준비 버튼을 잠그거나 풀어.
- **연결**　plan과 configure가 선택을 확인하고 controls가 plan 영역을 갱신해.
- **변경**　대기 중에는 선택값, 준비 후에는 확정된 목표를 표시해. 둘 중 하나를 고르지 않았으면 준비할 수 없어.
- **교체 범위**　`"    const p=plan();\n"`부터 `"    $('plan').textContent=p?'W · 양쪽 500 CPS · 출발 +90/+90‰ · 2초':'장소를 선택해 줘.';\n"`까지

```c
    "    const p=picked || plan();\n"
    "    $('plan').textContent=p?'W · 양쪽 '+p.goal+' CPS · 출발 +90/+90‰ · 2초':'장소와 목표 속도를 선택해 줘.';\n"
```

### [352행](../../esp32_wifi_link/main/wifi_link_main.c#L352) 교체 · 3-12 mount · 저장 형식

- **역할**　탭마다 독립된 기록을 시작해.
- **연결**　mount → collectTrialData → end → PC 판독기.
- **변경**　기록 형식 119는 보존해. 화면 번호 130으로 새 기록의 목표 필드를 구분해.
- **교체 범위**　`"  const rows=[], log={version:119,ui:125,states:[],telemetry:[],overflow:false};\n"` 한 줄

```c
    "  const rows=[], log={version:119,ui:130,states:[],telemetry:[],overflow:false};\n"
```

### [315~321행](../../esp32_wifi_link/main/wifi_link_main.c#L315) 교체 · 3-13 plan

- **역할**　화면에서 고른 장소와 속도로 시험 계획을 만들어.
- **연결**　controls와 준비 버튼이 plan을 호출해. 준비할 때 확정한 picked를 W 처리와 receive가 사용해.
- **변경**　목표를 명시적으로 고르게 해. 허용된 문자열만 숫자로 바꾸고 양쪽 전진 90‰ 한 단계를 고정해.
- **교체 범위**　`"function plan(){\n"`부터 `"function signed(n){return (n>0?'+':'−')+Math.abs(n)+'‰'}\n"`까지

```c
    "function plan(){\n"
    "  const surface=$('surface').value;\n"
    "  if(!['air','marble','carpet'].includes(surface))return null;\n"
    "  const goal=$('goal').value;\n"
    "  if(!['400','500'].includes(goal))return null;\n"
    "  return {surface,ctl:'PI_GROUND',goal:Number(goal),key:'W',d:'F',value:90,\n"
    "    lo:90,hi:90,step:1,target:0,down:true,restart:false,seek:false};\n"
    "}\n"
    "function signed(n){return (n>0?'+':'−')+Math.abs(n)+'‰'}\n"
```

### [290~298행](../../esp32_wifi_link/main/wifi_link_main.c#L290) 교체 · 3-14 PAGE · 장소와 목표 선택

- **역할**　ESP32가 전송하는 HTML 안에 조종 탭의 입력 메뉴가 있어.
- **연결**　기존 form 안의 두 선택값이 oninput → configure → controls → plan으로 전달돼.
- **변경**　장소 다음에 400·500 CPS를 넣어. 기본값은 선택 전이고 준비 후에는 같은 fieldset이 함께 잠겨.
- **교체 범위**　`"<header><span>TMR　/　SENSOR-LINK 125</span><span id=\"source\">전진 전용</span></header>\n"`부터 `"</select></label><div id=\"plan\"></div>\n"`까지

```c
    "<header><span>TMR　/　SENSOR-LINK 130</span><span id=\"source\">전진 전용</span></header>\n"
    "<h1>양쪽 직진 PI · 2초</h1>\n"
    "<p>장소와 목표 속도를 선택해. W를 놓으면 중단해. 구동이 끝나면 먼저 안전하게 종료하고 이 탭에서 기록을 저장해.</p>\n"
    "<section><div><fieldset id=\"form\">\n"
    "<legend>측정 장소와 목표 속도</legend>\n"
    "<label>장소<select id=\"surface\" autocomplete=\"off\">\n"
    "<option value=\"\">선택해 줘</option><option value=\"air\">공중 확인</option>\n"
    "<option value=\"marble\">대리석</option><option value=\"carpet\">카펫</option>\n"
    "</select></label>\n"
    "<label>양쪽 목표 속도<select id=\"goal\" autocomplete=\"off\">\n"
    "<option value=\"\">선택해 줘</option><option value=\"400\">400 CPS</option>\n"
    "<option value=\"500\">500 CPS</option></select></label><div id=\"plan\"></div>\n"
```

### [268행](../../esp32_wifi_link/main/wifi_link_main.c#L268) 교체 · 3-15 PAGE · 제목

- **역할**　브라우저 탭 제목을 지정해.
- **연결**　ESP32의 페이지 응답이 이 문자열을 브라우저에 보내.
- **변경**　125와 구분할 수 있게 제목도 130으로 맞춰.
- **교체 범위**　`"<title>TMR 125 · 직진 PI 2초</title>\n"` 한 줄

```c
    "<title>TMR 130 · 직진 PI 2초</title>\n"
```

<a id="finish"></a>

## 입력 후 확인

세 파일을 저장한 뒤 **확인해봐**라고 해 줘. PC 판독기와 검사 코드는 준비돼 있어서 직접 입력할 필요 없어. 코드 위치와 시험을 확인한 다음 네가 STM32와 ESP32를 각각 빌드하고 다운로드하는 순서야. PC 검사는 실제 보드 동작까지 확인할 수 없어.

- 목표가 비어 있으면 준비 버튼이 잠겨야 해. 선택한 목표와 STM32가 돌려준 목표가 다르면 중단해야 해.
- 400·500 모두 2초, 양쪽 전진, 90‰ 출발, 100‰ 상한이야. 정지 명령, 통신 지연, 미출발, 속도·카운트·좌우 편차 제한은 기존과 같아.
- 125 화면은 여전히 500만 요청해. 두 보드 모두 변경한 뒤 130 화면을 확인해야 400을 비교할 수 있어. 이전 설정과 새 설정을 섞어서 실물로 시험하지 마.
- 현재 배선은 배터리 단독 E5V 구성이었어. 아직 USB나 모터 전원을 연결하지 마. 전원 전환과 구동 전 S0 잠금 신호 확인은 별도 단계야.
