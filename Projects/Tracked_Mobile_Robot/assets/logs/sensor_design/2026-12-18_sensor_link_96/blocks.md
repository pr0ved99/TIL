# SENSOR-LINK-96 · 양쪽 전진 12% 1초 후보

PC 모의 검증용이다. [결과와 범위](README.md)를 참고한다. 보드에 적용하거나 구동하지 않았다.
원본은 92회차 저장본이다. 파일마다 아래쪽 행부터 위로 교체하면 이후 원본 행 번호가 유지된다. 각 범위의 첫 줄과 마지막 줄을 모두 포함한다. 두 보드의 표식이 같아야 동작한다.

## uart_mvp_protocol.c

### [원본 1625~1640행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1625)

preview_poll · 첫 유지 요청과 방금 승인한 출력값을 쓰기 직전에 다시 확인한다. 0 요청이 우선이다.

~~~c
        if (value!=old) {
            if (!value) motor_output_stop_all();
            else if ((preview.pair91 && (preview.seq <= preview.arm + 2U ||
                      value != pair_level96(preview.pair91) * left91(preview.pair91))) ||
                     value < -100 || value > (preview.pair91 == PAIR_FORWARD_12 ? FORWARD_12_PM : 100) ||
                     !preview_live(HAL_GetTick()) ||
                     motor_output_set_signed(duty_output(next.plan.target,0,value),
                                             right91(duty_output(next.plan.target,1,value)))!=HAL_OK) {
                bench_fault(DUTY_OUTPUT,0U,now);
                return;
            }
            preview.trial=next;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
        } else preview.trial=next;
~~~

### [원본 1494~1498행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1494)

preview_message · 두 궤도 전진, 고정값 한 단계만 허용한다. 일반 시험은 기존 100‰ 상한을 유지한다.

~~~c
        const uint16_t limit = pair ? pair_level96(pair) : 100U;
        if (pair && (!limit || speed.enabled || m->plan.target != DUTY_BOTH ||
            m->plan.mode != DUTY_DOWN || m->plan.direction != left91(pair) ||
            m->plan.low != limit || m->plan.high != limit || m->plan.step != 1U)) return false;
        if (!speed_plan_ok(m)) return false;
        if (!duty_trial_begin(&preview.trial, &m->plan, limit, &in, now)) return false;
~~~

### [원본 933~955행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L933)

tracks91부터 left91까지 · 두 보드가 같은 표로 시험 번호와 방향, 고정 듀티를 해석한다.

~~~c
/* FF/RR/RF/FR stay at 90 permille. "12" is forward only for one second. */
enum { PAIR_FORWARD_12 = 5, FORWARD_12_PM = 120 };

static const char *tracks91(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR", "12"};
    return id <= PAIR_FORWARD_12 ? allowed[id] : "";
}

static unsigned parse91(const char *text)
{
    for (unsigned i = 1; i <= PAIR_FORWARD_12; ++i)
        if (!strncmp(text, tracks91(i), 2)) return i;
    return 0;
}

static bool opposite91(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left91(unsigned id)
{
    return id == 1U || id == 4U || id == PAIR_FORWARD_12 ? 1 : -1;
}

static uint16_t pair_level96(unsigned id)
{
    if (id == PAIR_FORWARD_12) return FORWARD_12_PM;
    return id >= 1U && id <= 4U ? 90U : 0U;
}
~~~

## wifi_link_main.c

### [원본 4526~4527행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L4526)

pv_parse · 허용된 시험 번호로 값을 정한다. 추가 숫자나 시간은 받지 않는다.

~~~c
        const uint16_t level = pair_level96(id);
        msg.plan = (dp_plan_t){.mode=DP_DOWN, .direction=left91(id), .pair91=id,
                              .target=DP_BOTH, .low=level, .high=level, .step=1U};
~~~

### [원본 3843~3843행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3843)

dp_begin · 전용 계획만 120‰를 허용한다. 위의 dp_search_valid 검사와 함께 사용한다.

~~~c
        !plan.low || plan.low > plan.high ||
        plan.high > (plan.pair91 == PAIR_FORWARD_12 ? FORWARD_12_PM : 100) ||
~~~

### [원본 3820~3823행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3820)

dp_search_valid · 같은 번호로 모드, 양쪽 선택, 방향, 고정값을 다시 확인한다.

~~~c
    if (plan.pair91) {
        const uint16_t level = pair_level96(plan.pair91);
        return level && !plan.speed_cps && !plan.ctl && plan.mode == DP_DOWN &&
               plan.target == DP_BOTH && plan.direction == left91(plan.pair91) &&
               plan.low == level && plan.high == level && plan.step == 1U;
    }
~~~

### [원본 3794~3816행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3794)

tracks91부터 left91까지 · STM32의 공통 코드와 동일하다.

~~~c
/* FF/RR/RF/FR stay at 90 permille. "12" is forward only for one second. */
enum { PAIR_FORWARD_12 = 5, FORWARD_12_PM = 120 };

static const char *tracks91(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR", "12"};
    return id <= PAIR_FORWARD_12 ? allowed[id] : "";
}

static unsigned parse91(const char *text)
{
    for (unsigned i = 1; i <= PAIR_FORWARD_12; ++i)
        if (!strncmp(text, tracks91(i), 2)) return i;
    return 0;
}

static bool opposite91(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left91(unsigned id)
{
    return id == 1U || id == 4U || id == PAIR_FORWARD_12 ? 1 : -1;
}

static uint16_t pair_level96(unsigned id)
{
    if (id == PAIR_FORWARD_12) return FORWARD_12_PM;
    return id >= 1U && id <= 4U ? 90U : 0U;
}
~~~

### [원본 693~699행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L693)

configure · 이 시험에서는 방향과 출력 편집을 숨긴다.

~~~c
    "    const pair=$('test').value==='pair';\n"
    "    const fixed=pair || $('test').value==='forward12';\n"
    "    $('pairFields').hidden=$('tracks').disabled=!pair;\n"
    "    if(!pair)$('tracks').value='';\n"
    "    $('dir').parentElement.hidden=fixed;\n"
    "    $('target').parentElement.hidden=$('mode').parentElement.hidden=speed || fixed;\n"
    "    $('lo').closest('.row').hidden=speed || fixed;\n"
    "    if(fixed){\n"
~~~

### [원본 473~473행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L473)

controls · 두 궤도의 요청값과 W 키를 표시한다.

~~~c
    "    $('plan').textContent=($('test').value==='pair' || $('test').value==='forward12')?\n"
~~~

### [원본 375~378행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L375)

fresh · 전용 시험에서만 +120/+120 보고를 받는다. outputMatches의 정확한 일치 검사도 유지한다.

~~~c
    "  const fresh=()=>state && now()-last>=0 && now()-last<150 && state.fresh &&\n"
    "    ((Math.abs(state.left)<=100 && Math.abs(state.right)<=100) ||\n"
    "     (selection && picked && picked.tracks==='12' && state.left===120 && state.right===120)) &&\n"
    "    (selection && (state.phase==='RUNNING' || state.phase==='STOPPING')\n"
    "      ? outputMatches(state) : !state.left && !state.right && !state.lc && !state.rc);\n"
~~~

### [원본 339~339행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L339)

plan · 표식 12는 두 궤도 전진, +120‰ 한 단계로 고정한다.

~~~c
    "function plan(){\n"
    "  if($('test').value==='forward12'){\n"
    "    return {tracks:'12',key:'W',d:'F',value:120,other:120,lo:120,hi:120,step:1,\n"
    "            m:'DOWN',target:0,down:true,restart:false,seek:false};\n"
    "  }\n"
~~~

### [원본 298~298행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L298)

시험 종류 · 방향 시험과 별개로 전진 전용 항목을 추가한다.

~~~c
    "<option value=\"pair\">양쪽 방향 시험 · 9% · 1초</option>\n"
    "<option value=\"forward12\">양쪽 전진 측정 · 12% · 1초</option>\n"
~~~

### [원본 290~290행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L290)

상단 제목 · 이전 탭을 구별한다.

~~~c
    "<header><span>TMR　/　SENSOR-LINK 96</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
~~~
