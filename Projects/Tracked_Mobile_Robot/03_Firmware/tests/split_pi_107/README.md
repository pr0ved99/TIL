# SENSOR-LINK-107 · 오른쪽 280·230 CPS 시험 추가

**2026-12-20 저장본 PC 검사 통과 및 두 보드 빌드 완료**　아래 행 번호는 편집 전 104회차 소스 기준이야. 이미 반영한 코드는 다시 입력할 필요 없어. [검사 결과와 재현 방법](#saved107)을 참고해.

[1. STM32 헤더](#stm-header) · [2. STM32 PI](#stm-pi) · [3. STM32 통신](#stm-uart) · [4. ESP32 화면과 통신](#esp)

왼쪽 목표를 500 CPS로 유지하면서 오른쪽 목표를 낮춰도 회전이 이어지는지 확인해. 기존 320은 유지해. 280과 230은 **각각 선택하는 5초 시험**이야. 두 시험이 자동으로 이어지지 않아.

| 전진 W | 화면에서 보내는 이름 | 두 보드 사이의 문자 | 오른쪽 목표가 끝값에 도달하는 보고 |
|---|---|---|---|
| 기존 320 | `PI_PAIR` | J | 12회째 320 |
| 새 280 | `PI_R280` | K | 15회째 280. 직전 290에서 10만 내림 |
| 새 230 | `PI_R230` | L | 18회째 230 |

양쪽 9% 출발 → 양쪽 회전 확인 → 보정할 때마다 우측 목표를 최대 15 CPS씩 감소 → 끝값 유지 → 출발부터 5초에 출력 해제 및 정지 확인. 출력 상한 10%, 기존 PI 계수와 통신 시간 제한은 그대로야. 키를 놓거나 보정 중 회전이 감지되지 않으면 양쪽 출력을 꺼. 자동 재출발은 없어.

[저속 요청 분석](../../../assets/logs/sensor_design/2026-12-20_sensor_link_106/README.md) · [기본 출력 계산 근거](../../../05_ROS2_Integration/bench/nav2_first_goal/forward_pair.py). 230 CPS에서 실제 회전이 유지되는지는 실측으로 판단해.

<a id="stm-header"></a>

## 1. speed_controller.h · 시험 종류와 오른쪽 목표 계산

[`stm32_uart_mvp/Core/Inc/speed_controller.h`](../../stm32_uart_mvp/Core/Inc/speed_controller.h)

### 1-1 · [91~96행](../../stm32_uart_mvp/Core/Inc/speed_controller.h#L91) 삭제

기존 `right_goal104` 함수와 그 위 주석을 삭제해. 97행의 `update_split104` 선언은 유지해.

### 1-2 · [59~71행](../../stm32_uart_mvp/Core/Inc/speed_controller.h#L59) 교체

`enum`과 `name70`을 교체해. 보정 결과를 보고할 때만 순번이 하나 올라가. 세 시험의 오른쪽 목표는 이 순번으로 정해져.

```c
/* Explicit tags. An uninitialized transaction cannot fall back to OFF. */
enum { MODE70_OFF = 'O', MODE70_P = 'P', MODE70_PI = 'I', MODE104_SPLIT = 'J',
       MODE107_R280 = 'K', MODE107_R230 = 'L' };

static inline const char *name70(char mode)
{
    switch (mode) {
    case MODE70_OFF: return "OFF";
    case MODE70_P: return "P";
    case MODE70_PI: return "PI";
    case MODE104_SPLIT: return "PI_PAIR";
    case MODE107_R280: return "PI_R280";
    case MODE107_R230: return "PI_R230";
    default: return NULL;
    }
}

/* One tag per fixed forward profile. Other modes cannot request a split. */
static inline int split_floor107(char mode)
{
    switch (mode) {
    case MODE104_SPLIT: return 320;
    case MODE107_R280: return 280;
    case MODE107_R230: return 230;
    default: return 0;
    }
}

/* Index zero is the shared start. Advance only on committed DRIVE reports. */
static inline int right_goal107(char mode, unsigned index)
{
    int minimum = split_floor107(mode);
    if (!minimum || index >= 18U) return minimum;
    int next = 500 - 15 * (int)index;
    return next < minimum ? minimum : next;
}
```

<a id="stm-pi"></a>

## 2. speed_controller.c · PI에 적용할 기본 출력과 목표

[`stm32_uart_mvp/Core/Src/speed_controller.c`](../../stm32_uart_mvp/Core/Src/speed_controller.c)

### 2-1 · [227~263행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L227) 교체

`update70`과 `update_split104` 두 함수를 함께 교체해. 일반 속도 제어에 독립 시험이 섞이지 않게 하고, 기존 회전 확인을 통과해야만 오른쪽 목표를 계산해.

```c
p67_result_t update70(p67_loop_t *loop, control70_t *ctl, int32_t goal,
                      const duty_input_t *in, p67_clock_t clock, uint32_t now)
{
    if (!loop) return reset70(ctl, P67_CONFIG);
    if (!ctl || !name70(ctl->mode) || split_floor107(ctl->mode) ||
        (goal == 500 && ctl->mode != MODE70_PI) ||
        loop->config.kp_milli != gain70(ctl->mode))
        return loop->result = reset70(ctl, P67_CONFIG);

    uint32_t previous = loop->window_ms;
    p67_result_t checked = p67_update(loop, goal, in, clock, now);
    if (checked.status == P67_HOLD) return checked;
    if (checked.status != P67_COMPUTED) return reset70(ctl, checked.status);
    loop->result = finish70(ctl, goal, in->cps[0], in->cps[1],
                            loop->window_ms - previous, loop->config.cap_pm, checked);
    return loop->result;
}

p67_result_t update_split104(p67_loop_t *loop, control70_t *ctl, unsigned committed,
                             const duty_input_t *in, p67_clock_t clock, uint32_t now)
{
    if (!loop) return reset70(ctl, P67_CONFIG);
    if (!ctl || !split_floor107(ctl->mode) || loop->config.kp_milli != gain70(ctl->mode)
        || loop->config.cap_pm != MAX_PM || loop->direction != 1)
        return loop->result = reset70(ctl, P67_CONFIG);

    /* The common guard verifies both encoders and the previous output.
     * Its provisional P values never reach the driver. */
    uint32_t previous = loop->window_ms;
    p67_result_t checked = p67_update(loop, 500, in, clock, now);
    if (checked.status == P67_HOLD) return checked;
    if (checked.status != P67_COMPUTED) return reset70(ctl, checked.status);
    loop->result = finish_targets(ctl, 500, right_goal107(ctl->mode, committed + 1U),
                                  in->cps[0], in->cps[1], loop->window_ms - previous,
                                  loop->config.cap_pm, checked);
    return loop->result;
}
```

### 2-2 · [176~193행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L176) 교체

`finish_targets` 시작부터 기존 `right_base` 계산이 끝나는 중괄호까지 교체해. 아래의 `const int dir`부터는 유지해. 230 CPS의 기본 듀티 후보는 6.1257%야. 중간 목표에서는 이웃한 두 값 사이를 비례 계산해. 실제 PWM은 이 값에 PI 보정을 더해서 결정해.

```c
/* Forward split test only. 230 CPS uses the #66 fit from the #103 model.
 * Ordinary PI still uses the discrete base_milli() targets. */
static int32_t split_base107(int32_t cps)
{
    const int32_t lo = cps >= 320 ? 320 : cps >= 300 ? 300 : cps >= 280 ? 280 : 230;
    const int32_t hi = cps >= 320 ? 500 : cps >= 300 ? 320 : cps >= 280 ? 300 : 280;
    const int32_t a = lo == 230 ? 61257 : base_milli(lo);
    const int32_t b = base_milli(hi);
    return a + ((b - a) * (cps - lo) + (hi - lo) / 2) / (hi - lo);
}

static p67_result_t finish_targets(control70_t *ctl, int32_t goal, int32_t right_goal,
                                   int32_t left, int32_t right, uint32_t dt,
                                   uint16_t cap, p67_result_t out)
{
    if (out.status != P67_COMPUTED) return reset70(ctl, out.status);
    if (dt < WINDOW_MS || dt > WINDOW_MS + FRESH_MS) return reset70(ctl, P67_SAMPLE);
    int minimum = split_floor107(ctl->mode);
    if (ctl->mode != MODE70_PI && !minimum) return out;

    int32_t base = base_milli(goal);
    int32_t right_base = base;
    if (minimum) {
        if (goal != 500 || right_goal < minimum || right_goal > 500)
            return reset70(ctl, P67_CONFIG);
        right_base = split_base107(right_goal);
    }
```

<a id="stm-uart"></a>

## 3. uart_mvp_protocol.c · 보정 실행과 보고

[`stm32_uart_mvp/Core/Src/uart_mvp_protocol.c`](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)

### 3-1 · [1312~1314행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1312) 교체

`predict68`에서 어느 제어 함수를 호출할지 결정하는 세 줄이야.

```c
    p67_result_t out = split_floor107(s->ctl.mode)
        ? update_split104(&s->loop, &s->ctl, reports69, in, clocks68, now)
        : update70(&s->loop, &s->ctl, s->target, in, clocks68, now);
```

### 3-2 · [1164~1170행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1164) 교체

`report69`에서 실제 적용한 보정의 오른쪽 목표를 `rg`에 담아 보내.

```c
    if (split_floor107(mode70)) {
        reply69("DRIVE,arm=%lu,lc=%ld,rc=%ld,lp=%d,rp=%d,rg=%d,t_ms=%lu\n",
                (unsigned long)preview.arm, (long)s_left_cps, (long)s_right_cps,
                a.left_signed_permille, a.right_signed_permille, right_goal107(mode70, reports69),
                (unsigned long)speed.loop.window_ms);
        return;
    }
```

### 3-3 · [1071~1100행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1071) 교체

`#ifndef TMR_TAGS70_H`부터 `target69` 끝까지 교체해. 972행에서 포함한 `speed_controller.h`에 같은 정의가 있으므로 중복을 제거해. 위쪽의 `SPEED_WIRE_69_H`와 아래의 `prefix69`는 그대로 둬.

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* Split ramps always start with both goals at +500 CPS. */
static bool target69(int cps, char mode)
{
    if (split_floor107(mode)) return cps == 500;
    if (cps == 500) return mode == MODE70_PI;
    return cps == 280 || cps == 300 || cps == 320 || cps == -280 || cps == -300 || cps == -320;
}
```

<a id="esp"></a>

## 4. wifi_link_main.c · ESP32의 명령 확인과 조종 화면

[`esp32_wifi_link/main/wifi_link_main.c`](../../esp32_wifi_link/main/wifi_link_main.c)

### 4-1 · [4826~4831행](../../esp32_wifi_link/main/wifi_link_main.c#L4826) 교체

`pv_snapshot`에서 브라우저로 보낼 현재 오른쪽 목표를 계산해.

```c
    if (split_floor107(preview_owner.plan.ctl) && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"goalR\":%d}", right_goal107(preview_owner.plan.ctl, pv_public.corrections));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
```

### 4-2 · [4619~4623행](../../esp32_wifi_link/main/wifi_link_main.c#L4619) 교체

`pv_parse`에서 긴 모드 이름을 `PI`보다 먼저 읽어야 해.

```c
        if (pv_take(&p,",ctl=OFF")) msg.plan.ctl=MODE70_OFF;
        else if (pv_take(&p,",ctl=PI_PAIR")) msg.plan.ctl=MODE104_SPLIT;
        else if (pv_take(&p,",ctl=PI_R280")) msg.plan.ctl=MODE107_R280;
        else if (pv_take(&p,",ctl=PI_R230")) msg.plan.ctl=MODE107_R230;
        else if (pv_take(&p,",ctl=PI")) msg.plan.ctl=MODE70_PI;
        else if (pv_take(&p,",ctl=P")) msg.plan.ctl=MODE70_P;
        else return false;
```

### 4-3 · [4281~4286행](../../esp32_wifi_link/main/wifi_link_main.c#L4281) 교체

`drive69`에서 STM32의 오른쪽 목표가 다음 보고 순번과 맞는지 검사해. 마지막 `else {`까지 포함해.

```c
    if (split_floor107(dp.plan.ctl)) {
        n = snprintf(canonical, sizeof canonical,
            "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
            ",rp=%" PRIi32 ",rg=%d,t_ms=%" PRIu32, dp.base+1U, lc, rc, lp, rp,
            right_goal107(dp.plan.ctl, dp.corrections + 1U), tick);
    } else {
```

### 4-4 · [4258~4263행](../../esp32_wifi_link/main/wifi_link_main.c#L4258) 삭제

이전 `right_goal104` 함수와 바로 위 주석을 삭제해. 원래 4264행의 `drive69`는 유지해.

### 4-5 · [4114~4119행](../../esp32_wifi_link/main/wifi_link_main.c#L4114) 교체

`accept_point`에서 오른쪽 목표가 끝까지 내려가기 전에 도착한 완료 보고를 거부해.

```c
    if (dp.plan.speed_cps && index==2 && (!dp.corrections ||
        (split_floor107(dp.plan.ctl) &&
         right_goal107(dp.plan.ctl, dp.corrections) != split_floor107(dp.plan.ctl)) ||
        (!dp.witnessed && (tick==dp.corrected_at || tick-dp.corrected_at>50U)))) {
        dp_cancel("no_speed_report");
        return;
    }
```

### 4-6 · [3789~3814행](../../esp32_wifi_link/main/wifi_link_main.c#L3789) 교체

ESP32도 STM32와 같은 순서로 목표를 계산해. 두 보드가 각각 계산한 결과를 대조할 수 있어.

```c
/* Explicit tags. An uninitialized transaction cannot fall back to OFF. */
enum { MODE70_OFF = 'O', MODE70_P = 'P', MODE70_PI = 'I', MODE104_SPLIT = 'J',
       MODE107_R280 = 'K', MODE107_R230 = 'L' };

static inline const char *name70(char mode)
{
    switch (mode) {
    case MODE70_OFF: return "OFF";
    case MODE70_P: return "P";
    case MODE70_PI: return "PI";
    case MODE104_SPLIT: return "PI_PAIR";
    case MODE107_R280: return "PI_R280";
    case MODE107_R230: return "PI_R230";
    default: return NULL;
    }
}

/* One tag per fixed forward profile. Other modes cannot request a split. */
static inline int split_floor107(char mode)
{
    switch (mode) {
    case MODE104_SPLIT: return 320;
    case MODE107_R280: return 280;
    case MODE107_R230: return 230;
    default: return 0;
    }
}

/* Index zero is the shared start. Advance only on committed DRIVE reports. */
static inline int right_goal107(char mode, unsigned index)
{
    int minimum = split_floor107(mode);
    if (!minimum || index >= 18U) return minimum;
    int next = 500 - 15 * (int)index;
    return next < minimum ? minimum : next;
}

#endif
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* Split ramps always start with both goals at +500 CPS. */
static bool target69(int cps, char mode)
{
    if (split_floor107(mode)) return cps == 500;
    if (cps == 500) return mode == MODE70_PI;
    return cps == 280 || cps == 300 || cps == 320 || cps == -280 || cps == -300 || cps == -320;
}
```

### 4-7 · [722행](../../esp32_wifi_link/main/wifi_link_main.c#L722) 교체

`configure`에서 세 시험 모두 방향과 출력을 고정해. 여기부터는 웹 화면을 담은 C 문자열이야. 따옴표와 역슬래시를 포함해서 입력해.

```c
    "    const split=!!splitPlan();\n"
```

### 4-8 · [642~645행](../../esp32_wifi_link/main/wifi_link_main.c#L642) 교체

보고마다 오른쪽 목표와 순번을 대조하고 잘못된 완료 표시를 막아.

```c
    "      const split=picked.floor;\n"
    "      if(split && (x.goalR!==Math.max(split,500-15*x.updates) || (x.phase==='PASS' && x.goalR!==split)))\n"
    "        return invalid('오른쪽 목표와 보정 순번이 맞지 않아.');\n"
    "      if(!split && 'goalR' in x)return invalid('다른 시험의 목표가 수신됐어.');\n"
```

### 4-9 · [492~493행](../../esp32_wifi_link/main/wifi_link_main.c#L492) 교체

`controls`에서 선택한 목표를 시험 전에 보여 줘.

```c
    "      p && p.floor?\n"
    "      'W · 출발 +90‰ · 5초 · 왼쪽 500 CPS 유지 · 오른쪽 500 → '+p.floor+' CPS (보정마다 최대 15씩 감소)':\n"
```

### 4-10 · [343~347행](../../esp32_wifi_link/main/wifi_link_main.c#L343) 교체

`plan`의 시작과 기존 독립 시험 분기를 교체해. 바로 아래 `forward12` 분기부터 그대로 둬.

```c
    "function splitPlan(){\n"
    "  switch($('test').value){\n"
    "    case 'split':return {ctl:'PI_PAIR',floor:320};\n"
    "    case 'split280':return {ctl:'PI_R280',floor:280};\n"
    "    case 'split230':return {ctl:'PI_R230',floor:230};\n"
    "    default:return null;\n"
    "  }\n"
    "}\n"
    "function plan(){\n"
    "  const split=splitPlan();\n"
    "  if(split){\n"
    "    return {...split,goal:500,key:'W',d:'F',value:90,lo:90,hi:90,step:1,\n"
    "            m:'DOWN',target:0,down:true,restart:false,seek:false};\n"
    "  }\n"
```

### 4-11 · [301행](../../esp32_wifi_link/main/wifi_link_main.c#L301) 교체

기존 독립 PI 한 줄을 세 줄로 바꿔. 같은 탭에서 한 번에 한 가지 시험만 선택해.

```c
    "<option value=\"split\">좌우 독립 PI · 우 320 CPS · 전진 W · 5초</option>\n"
    "<option value=\"split280\">좌우 독립 PI · 우 280 CPS · 전진 W · 5초</option>\n"
    "<option value=\"split230\">좌우 독립 PI · 우 230 CPS · 전진 W · 5초</option></select></label>\n"
```

### 4-12 · [290행](../../esp32_wifi_link/main/wifi_link_main.c#L290) 교체

페이지 상단에 107을 표시해.

```c
    "<header><span>TMR　/　SENSOR-LINK 107</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
```

## 저장한 뒤

네 파일을 저장하면 우선 입력 내용을 확인해. PC에서는 각 모드의 첫 출력과 47회 보정, 오른쪽 목표, 10% 상한, 출력 해제, 잘못된 요청 거절을 점검해. 실물에서는 화면의 완료 여부와 별도로 엔코더 속도가 목표에 얼마나 가까웠는지 봐야 해. 화면에 280 또는 230이 표시됐다고 해당 속도를 달성한 것은 아니야.

두 보드 빌드와 다운로드는 사용자가 진행해. 빌드 성공이 확인되면 펌웨어 변경을 함께 커밋하고, 실제 280 측정 결과를 검토한 뒤 230을 진행할지 판단해. 기존 320 시험은 다시 할 필요 없어.

<a id="saved107"></a>

## 2026-12-20 저장본 검사

입력 전에는 `b3eabf21`의 네 파일에 이 안내서를 적용한 임시 사본으로 PC 검사 70건을 통과했다. [sources.txt](sources.txt)의 두 해시는 각각 편집 전 원본과 안내서 적용본이다.

입력 후에는 ESP32의 `accept_point()`에 중복된 `drive69()` 코드가 들어간 것을 발견했다. 사용자가 4-5의 완료 조건으로 고친 뒤 네 파일을 다시 비교했다. 안내서와의 차이는 공백뿐이다. 저장본으로 아래 결과를 확인했다.

| 검사 | 결과 |
|---|---|
| 오른쪽 320·280·230 CPS | 목표별 2회씩 총 6건 통과. 각 5초, 47회 보고, 출력 상한 10%, 종료 시 좌우 출력 0 |
| 중단과 입력 거절 | 키 해제·회전 멈춤·통신 오류 등 27건과 잘못된 설정 18건 통과 |
| 기존 좌우 동일 목표 | OFF·P·PI 및 전진 PI 500 총 19건 통과 |
| 격리된 Chrome | 목표별 4건씩 총 12건 통과. 정상 완료, 키 해제 후 중단, 오른쪽 목표 불일치와 시험 종류 불일치 시 결과 미확인 |

이 폴더에서 실행한다. 첫 명령에 `--guide`를 붙이면 입력 전 임시 사본을 검사한다.

```sh
python3 -B check107.py
python3 -B browser107.py
```

PC에서 엔코더와 통신을 모의했다. 280·230 CPS에서 실제 궤도가 계속 회전하는지는 실측으로 확인해야 한다.

사용자가 두 보드 빌드를 완료했다. [빌드 파일 대조](../../../assets/logs/sensor_design/2026-12-20_sensor_link_107/build.json)에서 관련 소스 저장 뒤 오브젝트와 실행 파일이 생성된 순서를 확인했다. STM32 ELF에는 `right_goal107`과 `split_base107`이 들어 있다. ESP32 ELF와 BIN에 포함된 107 화면은 소스에서 추출한 32,769바이트와 일치했다. [저장본과 빌드 파일의 SHA-256](../../../assets/logs/sensor_design/2026-12-20_sensor_link_107/build.sha256)은 이 시점의 네 소스와 두 ELF, ESP32 BIN을 구분한다. 보드 다운로드와 실측은 별도 단계다.
