# SENSOR-LINK-114 · ROOM-02 좌우 가변 목표 PI 입력 안내

**기준은 107회차의 네 파일이다.** 기존 320·280·230 메뉴를 보존하고, 전진 전용 시험을 한 가지 추가한다. 첫 출력부터 5초, 출발 9%, PI 상한 10%다. 엔코더 시각에 맞춰 두 목표를 읽고 같은 회차의 측정 속도와 출력을 정지 후 CSV로 확인한다.

[한 블록씩 보기 · 입력 도우미](input.html)

[① STM32 헤더](#header) · [② STM32 PI](#speed) · [③ STM32 통신](#uart) · [④ ESP32](#esp) · [검사와 판정](#checks) · [그래프](../../../assets/logs/sensor_design/2026-12-20_sensor_link_113/profile.pdf)

**파일마다 아래 순서대로 큰 행 번호부터** 수정한다. Ctrl+G로 첫 줄로 이동하고 끝 줄까지 포함해 교체한다. 경로의 번호와 코드 안의 시간은 각각 원본 명령 순번과 첫 출력부터 경과한 ms다. 다른 이름의 함수나 코드가 보이면 행 번호만 보고 덮어쓰지 않는다.

새 모드는 N으로 구별한다. 이전 빌드가 일반 명령으로 해석하지 않도록 양쪽에서 전용 모드와 목표 조합을 확인한다. 구동 중에는 새로운 HTTP 요청을 보내지 않는다. CSV 조회는 양쪽 정지 판정까지 끝난 뒤에만 가능하다.

<a id="header"></a>

## 1. speed_controller.h · 시험 이름과 시간표

[stm32_uart_mvp/Core/Inc/speed_controller.h](../../stm32_uart_mvp/Core/Inc/speed_controller.h)

### 1-1 · [113~114행](../../stm32_uart_mvp/Core/Inc/speed_controller.h#L113) 교체

기존 함수 아래 전용 함수를 선언한다.

```c
p67_result_t update_split104(p67_loop_t *loop, control70_t *ctl, unsigned committed,
                             const duty_input_t *in, p67_clock_t clock, uint32_t now);

p67_result_t update_room114(p67_loop_t *loop, control70_t *ctl, uint32_t first_pwm,
                            const duty_input_t *in, p67_clock_t clock, uint32_t now);
```

### 1-2 · [98~101행](../../stm32_uart_mvp/Core/Inc/speed_controller.h#L98) 교체

목표를 양쪽 적분값과 함께 보관한다. 처리 중인 KEEP 때문에 출력을 잠시 미뤄도 두 값이 같이 이동한다.

```c
typedef struct {
    char mode;
    int32_t integral[2];  /* micro-permille, each track accumulates separately */
    room_goal_t selected;
} control70_t;
```

### 1-3 · [60~74행](../../stm32_uart_mvp/Core/Inc/speed_controller.h#L60) 교체

시험 식별자 N과 113회차 시간표다. 한 행은 시작 시각(ms), 왼쪽 목표, 오른쪽 목표다. 준비 구간의 번호는 0이다.

```c
enum { MODE70_OFF = 'O', MODE70_P = 'P', MODE70_PI = 'I', MODE104_SPLIT = 'J',
       MODE107_R280 = 'K', MODE107_R230 = 'L', MODE114_ROOM = 'N' };

static inline const char *name70(char mode)
{
    switch (mode) {
        case MODE70_OFF: return "OFF";
        case MODE70_P: return "P";
        case MODE70_PI: return "PI";
        case MODE104_SPLIT: return "PI_PAIR";
        case MODE107_R280: return "PI_R280";
        case MODE107_R230: return "PI_R230";
        case MODE114_ROOM: return "PI_ROOM";
        default: return NULL;
    }
}

/* Forward-only targets. Epoch = first nonzero DUTY_POINT, not ARM or KEEP. */
typedef struct { uint16_t id, left, right; } room_goal_t;

static inline room_goal_t room114(uint32_t ms)
{
    static const uint16_t path[30][3] = {
        {2597, 381, 500}, {2677, 434, 500}, {2758, 493, 500},
        {2838, 500, 463}, {2918, 500, 432}, {2999, 500, 425},
        {3079, 500, 403}, {3160, 500, 384}, {3240, 500, 376},
        {3321, 500, 368}, {3402, 500, 356}, {3482, 500, 357},
        {3562, 500, 345}, {3643, 500, 338}, {3723, 500, 323},
        {3804, 500, 318}, {3885, 500, 313}, {3967, 500, 305},
        {4048, 500, 300}, {4128, 500, 286}, {4208, 500, 271},
        {4288, 500, 278}, {4368, 500, 277}, {4448, 500, 281},
        {4529, 500, 256}, {4610, 500, 243}, {4691, 500, 230},
        {4771, 500, 249}, {4852, 500, 289}, {4933, 500, 277},
    };
    if (ms >= 5000U) return (room_goal_t){0, 0, 0};
    if (ms < path[0][0]) {
        unsigned left = ms < 1000U ? 500U :
                        ms >= 1700U ? 383U : 500U - 15U * (ms / 100U - 9U);
        return (room_goal_t){0, (uint16_t)left, 500};
    }
    unsigned i = 0;
    while (i + 1U < 30U && path[i + 1U][0] <= ms) ++i;
    return (room_goal_t){(uint16_t)(143U + i), path[i][1], path[i][2]};
}
```

<a id="speed"></a>

## 2. speed_controller.c · 양쪽 목표 계산

[stm32_uart_mvp/Core/Src/speed_controller.c](../../stm32_uart_mvp/Core/Src/speed_controller.c)

### 2-1 · [274행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L274) 교체

파일 마지막 #endif 바로 앞에 전용 함수를 둔다. 검사에 쓰는 500은 전진과 직전 출력을 확인하는 공통 기준이다. 최종 출력은 이 함수에서 선택한 두 목표로 계산한다.

```c
p67_result_t update_room114(p67_loop_t *loop, control70_t *ctl, uint32_t first_pwm,
                            const duty_input_t *in, p67_clock_t clock, uint32_t now)
{
    if (!loop) return reset70(ctl, P67_CONFIG);
    if (!ctl || ctl->mode != MODE114_ROOM || loop->direction != 1 ||
        loop->config.kp_milli != gain70(ctl->mode) || loop->config.cap_pm != MAX_PM)
        return loop->result = reset70(ctl, P67_CONFIG);

    uint32_t previous = loop->window_ms;
    p67_result_t checked = p67_update(loop, 500, in, clock, now);
    if (checked.status == P67_HOLD) return checked;
    if (checked.status != P67_COMPUTED) return reset70(ctl, checked.status);
    /* predict68 closes the drive before any write at the 5 s boundary. */
    if (now - first_pwm >= 5000U)
        return loop->result = reset70(ctl, P67_HOLD);
    const uint32_t offset = loop->window_ms - first_pwm;
    if (offset < 300U || offset >= 5000U)
        return loop->result = reset70(ctl, P67_SAMPLE);
    ctl->selected = room114(offset);
    loop->result = finish_targets(ctl, ctl->selected.left, ctl->selected.right,
                                  in->cps[0], in->cps[1], loop->window_ms - previous,
                                  loop->config.cap_pm, checked);
    return loop->result;
}

#endif
```

### 2-2 · [240~243행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L240) 교체

일반 속도 명령에서 시간표 모드로 들어가는 경로를 차단한다.

```c
    if (!ctl || !name70(ctl->mode) || ctl->mode == MODE114_ROOM || split_floor107(ctl->mode) ||
        (goal == 500 && ctl->mode != MODE70_PI) ||
        loop->config.kp_milli != gain70(ctl->mode))
        return loop->result = reset70(ctl, P67_CONFIG);
```

### 2-3 · [193~202행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L193) 교체

새 모드에서는 양쪽 목표에 따라 각각 기본 듀티를 보간한다. 이후 P와 I 계산, 누적 제한과 10% 상한은 공통 코드를 쓴다.

```c
    const bool room = ctl->mode == MODE114_ROOM;
    int minimum = split_floor107(ctl->mode);
    if (!room && ctl->mode != MODE70_PI && !minimum) return out;

    int32_t base = base_milli(goal);
    int32_t right_base = base;
    if (room) {
        if (goal < 230 || goal > 500 || right_goal < 230 || right_goal > 500)
            return reset70(ctl, P67_CONFIG);
        base = split_base107(goal);
        right_base = split_base107(right_goal);
    } else if (minimum) {
        if (goal != 500 || right_goal < minimum || right_goal > 500)
            return reset70(ctl, P67_CONFIG);
        right_base = split_base107(right_goal);
    }
```

<a id="uart"></a>

## 3. uart_mvp_protocol.c · 적용과 보고

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)

### 3-1 · [1292~1295행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1292) 교체

정상 보정, KEEP 예측, 보류 후 적용에서 같은 시작 시각을 쓴다. 전체 5초 제한과 이후 정지 판정은 기존 코드에 맡긴다.

```c
    p67_result_t out;
    if (s->ctl.mode == MODE114_ROOM)
        out = update_room114(&s->loop, &s->ctl, t->phase_ms, in, clocks68, now);
    else if (split_floor107(s->ctl.mode))
        out = update_split104(&s->loop, &s->ctl, reports69, in, clocks68, now);
    else
        out = update70(&s->loop, &s->ctl, s->target, in, clocks68, now);
```

### 3-2 · [1145행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1145) 교체

출력 적용이 끝난 시점에 실제 선택한 목표와 엔코더 시각을 함께 보고한다. at은 STM32의 소프트웨어 반영 시각이다.

```c
    if (mode70 == MODE114_ROOM) {
        const room_goal_t g = speed.ctl.selected;
        reply69("DRIVE,arm=%lu,lc=%ld,rc=%ld,lp=%d,rp=%d,id=%u,lg=%u,rg=%u,at=%lu,t_ms=%lu\n",
                (unsigned long)preview.arm, (long)s_left_cps, (long)s_right_cps,
                a.left_signed_permille, a.right_signed_permille, (unsigned)g.id,
                (unsigned)g.left, (unsigned)g.right, (unsigned long)HAL_GetTick(),
                (unsigned long)speed.loop.window_ms);
        return;
    }
    if (split_floor107(mode70)) {
```

### 3-3 · [1078행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1078) 교체

전진 +500 CPS로 시작하는 시험만 허용한다.

```c
    if (mode == MODE114_ROOM || split_floor107(mode)) return cps == 500;
```

<a id="esp"></a>

## 4. wifi_link_main.c · 기록 대조와 조종 화면

[esp32_wifi_link/main/wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c)

### 4-1 · [5043~5044행](../../esp32_wifi_link/main/wifi_link_main.c#L5043) 교체

preview_step이 끝나는 중괄호부터 바로 다음 #endif까지다. 정지를 확인한 회차에서만 기록을 복사하고, 잠금을 놓은 뒤 전송한다.

```c
}

/* Terminal snapshot only. A CSV read never claims a session or extends a lease. */
static esp_err_t room114_get(httpd_req_t *req)
{
    room_row_t rows[SPEED_MAX_REPORTS];
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const unsigned count = pv_public.corrections;
    const bool pass = pv_public.phase == DP_PASS;
    const bool ok = preview_owner.finished && !preview_owner.live &&
        preview_owner.plan.ctl == MODE114_ROOM && dp.plan.ctl == MODE114_ROOM &&
        (pass || pv_public.phase == DP_ABORTED) && count && count <= SPEED_MAX_REPORTS;
    const uint32_t session = preview_owner.session, sel = preview_owner.selection;
    const uint32_t arm = dp.base + 1U, first = dp.first_pwm;
    if (ok) memcpy(rows, dp.rows, count * sizeof rows[0]);
    xSemaphoreGive(s_stm_lock);
    if (!ok) return httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "No stopped ROOM-02 record");
    if (httpd_resp_set_type(req, "text/csv; charset=utf-8") != ESP_OK ||
        httpd_resp_set_hdr(req, "Cache-Control", "no-store") != ESP_OK ||
        httpd_resp_set_hdr(req, "Content-Disposition", "attachment; filename=room02.csv") != ESP_OK)
        return ESP_FAIL;
    static const char header[] =
        "boot,session,sel,arm,phase,first_ms,count,n,ms,applied_ms,source,goal_L,goal_R,cps_L,cps_R,pm_L,pm_R\n";
    if (httpd_resp_send_chunk(req, header, sizeof header - 1U) != ESP_OK) return ESP_FAIL;
    for (unsigned i=0; i<count; ++i) {
        const room_row_t r = rows[i];
        char line[160];
        int n = snprintf(line, sizeof line,
            "%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%s,%" PRIu32
            ",%u,%u,%u,%u,%u,%u,%u,%" PRIi32 ",%" PRIi32 ",%u,%u\n",
            s_boot_id, session, sel, arm, pass ? "PASS" : "ABORTED", first, count, i+1U,
            (unsigned)r.ms, (unsigned)r.applied, (unsigned)r.source, (unsigned)r.left,
            (unsigned)r.right, r.lc, r.rc, (unsigned)r.lp, (unsigned)r.rp);
        if (n<=0 || (size_t)n>=sizeof line ||
            httpd_resp_send_chunk(req, line, n) != ESP_OK) return ESP_FAIL;
    }
    return httpd_resp_send_chunk(req, NULL, 0);
}
#endif
```

### 4-2 · [4857행](../../esp32_wifi_link/main/wifi_link_main.c#L4857) 교체

상태 메시지에는 마지막 목표와 230 선택 여부만 보낸다. 기존 모드의 송수신 내용은 유지한다.

```c
    if (preview_owner.plan.ctl == MODE114_ROOM && len>0 && (size_t)len<size) {
        unsigned count = pv_public.corrections;
        if (count > SPEED_MAX_REPORTS) len = -1;
        else {
            room_row_t r = count ? dp.rows[count-1U] : (room_row_t){.left=500, .right=500};
            int more=snprintf(dst+len-1,size-(size_t)len+1,
                ",\"path\":[%u,%u,%u,%u,%u]}", (unsigned)r.ms, (unsigned)r.source,
                (unsigned)r.left, (unsigned)r.right, (unsigned)dp.saw230);
            if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
            else len+=more-1;
        }
    }
    if (split_floor107(preview_owner.plan.ctl) && len>0 && (size_t)len<size) {
```

### 4-3 · [4651~4652행](../../esp32_wifi_link/main/wifi_link_main.c#L4651) 교체

PI보다 긴 이름을 먼저 판독한다. 입력은 기존 SPEED5의 전진·양쪽·출발 9% 형식으로 제한한다.

```c
        else if (pv_take(&p,",ctl=PI_R230")) msg.plan.ctl=MODE107_R230;
        else if (pv_take(&p,",ctl=PI_ROOM")) msg.plan.ctl=MODE114_ROOM;
        else if (pv_take(&p,",ctl=PI")) msg.plan.ctl=MODE70_PI;
```

### 4-4 · [4320~4321행](../../esp32_wifi_link/main/wifi_link_main.c#L4320) 교체

검증을 통과한 행만 한 번씩 저장한다. 회전 유지와 230 목표 선택은 따로 판단한다.

```c
    if (n <= 0 || (size_t)n >= sizeof canonical || strcmp(line, canonical)) return false;
    if (dp.plan.ctl == MODE114_ROOM) {
        dp.rows[dp.corrections] = row;
        if (row.source == 169U) dp.saw230 = true;
    }
    dp.previous_left = dp.corrections ? dp.left : dp.point_value;
```

### 4-5 · [4307~4310행](../../esp32_wifi_link/main/wifi_link_main.c#L4307) 교체

엔코더 시각에 맞는 목표와 원본 번호를 ESP32에서 재계산한다. 지연·순번·상한이 맞고 행 전체가 일치해야 보관한다.

```c
    char canonical[128];
    int n;
    room_row_t row = {0};
    if (dp.plan.ctl == MODE114_ROOM) {
        const uint32_t ms = tick - dp.first_pwm;
        uint32_t applied;
        if (ms >= SPEED_RUN_MS || dp.corrections >= SPEED_MAX_REPORTS ||
            dp.corrections >= sizeof dp.rows / sizeof dp.rows[0] ||
            !stm_parse_u32_field(line, "at=", &applied) ||
            applied - tick > 20U || applied - dp.first_pwm >= SPEED_RUN_MS) return false;
        const room_goal_t g = room114(ms);
        n = snprintf(canonical, sizeof canonical,
            "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
            ",rp=%" PRIi32 ",id=%u,lg=%u,rg=%u,at=%" PRIu32 ",t_ms=%" PRIu32,
            dp.base+1U, lc, rc, lp, rp, (unsigned)g.id, (unsigned)g.left,
            (unsigned)g.right, applied, tick);
        row = (room_row_t){lc, rc, (uint16_t)ms, (uint16_t)(applied-dp.first_pwm),
                           g.left, g.right, (uint8_t)g.id, (uint8_t)lp, (uint8_t)rp};
    } else if (split_floor107(dp.plan.ctl)) {
```

### 4-6 · [4148~4157행](../../esp32_wifi_link/main/wifi_link_main.c#L4148) 교체

첫 출력 시각을 별도로 남긴다. 마지막 주기까지 보고가 이어졌는지 확인한다. 마지막 172번이나 230 CPS 선택 자체를 강제하지 않는다.

```c
    if (dp.plan.speed_cps && index==2 && (!dp.corrections ||
        (dp.plan.ctl == MODE114_ROOM && dp.corrected_at - dp.first_pwm < SPEED_RUN_MS - 120U) ||
        (split_floor107(dp.plan.ctl) &&
         right_goal107(dp.plan.ctl, dp.corrections) != split_floor107(dp.plan.ctl)) ||
        (!dp.witnessed && (tick==dp.corrected_at || tick-dp.corrected_at>50U)))) {
        dp_cancel("no_speed_report");
        return;
    }
    if (index == 1U) dp.first_pwm = tick;
    dp.points=index;
    dp.quiet=dp.echoed=false;
    dp.point_tick=tick;
```

### 4-7 · [3845행](../../esp32_wifi_link/main/wifi_link_main.c#L3845) 교체

전진 +500 CPS로 시작하는 시험만 허용한다.

```c
    if (mode == MODE114_ROOM || split_floor107(mode)) return cps == 500;
```

### 4-8 · [3801~3815행](../../esp32_wifi_link/main/wifi_link_main.c#L3801) 교체

STM32 헤더의 시간표와 동일한 블록이다. ESP32도 같은 시각으로 목표를 계산해 보고를 대조한다.

```c
enum { MODE70_OFF = 'O', MODE70_P = 'P', MODE70_PI = 'I', MODE104_SPLIT = 'J',
       MODE107_R280 = 'K', MODE107_R230 = 'L', MODE114_ROOM = 'N' };

static inline const char *name70(char mode)
{
    switch (mode) {
        case MODE70_OFF: return "OFF";
        case MODE70_P: return "P";
        case MODE70_PI: return "PI";
        case MODE104_SPLIT: return "PI_PAIR";
        case MODE107_R280: return "PI_R280";
        case MODE107_R230: return "PI_R230";
        case MODE114_ROOM: return "PI_ROOM";
        default: return NULL;
    }
}

/* Forward-only targets. Epoch = first nonzero DUTY_POINT, not ARM or KEEP. */
typedef struct { uint16_t id, left, right; } room_goal_t;

static inline room_goal_t room114(uint32_t ms)
{
    static const uint16_t path[30][3] = {
        {2597, 381, 500}, {2677, 434, 500}, {2758, 493, 500},
        {2838, 500, 463}, {2918, 500, 432}, {2999, 500, 425},
        {3079, 500, 403}, {3160, 500, 384}, {3240, 500, 376},
        {3321, 500, 368}, {3402, 500, 356}, {3482, 500, 357},
        {3562, 500, 345}, {3643, 500, 338}, {3723, 500, 323},
        {3804, 500, 318}, {3885, 500, 313}, {3967, 500, 305},
        {4048, 500, 300}, {4128, 500, 286}, {4208, 500, 271},
        {4288, 500, 278}, {4368, 500, 277}, {4448, 500, 281},
        {4529, 500, 256}, {4610, 500, 243}, {4691, 500, 230},
        {4771, 500, 249}, {4852, 500, 289}, {4933, 500, 277},
    };
    if (ms >= 5000U) return (room_goal_t){0, 0, 0};
    if (ms < path[0][0]) {
        unsigned left = ms < 1000U ? 500U :
                        ms >= 1700U ? 383U : 500U - 15U * (ms / 100U - 9U);
        return (room_goal_t){0, (uint16_t)left, 500};
    }
    unsigned i = 0;
    while (i + 1U < 30U && path[i + 1U][0] <= ms) ++i;
    return (room_goal_t){(uint16_t)(143U + i), path[i][1], path[i][2]};
}
```

### 4-9 · [3731~3735행](../../esp32_wifi_link/main/wifi_link_main.c#L3731) 교체

기존 dp에 47개짜리 고정 기록 공간을 둔다. 다음 시험 준비 시 dp와 함께 초기화된다.

```c
typedef struct {
    int32_t lc, rc;
    uint16_t ms, applied, left, right;
    uint8_t source, lp, rp;
} room_row_t;

static struct {
    dp_phase_t phase;
    dp_plan_t plan;
    uint32_t base, arm_tick, start_tick, last_ack_tick, last_tel_tick, drop, err;
    unsigned corrections;
    room_row_t rows[47];
    bool saw230;
    uint32_t first_pwm;
```

### 4-10 · [2491행](../../esp32_wifi_link/main/wifi_link_main.c#L2491) 교체

기존 HTTP 서버에 결과 파일 조회 주소를 등록한다. 주행 명령을 받을 수 없는 GET 전용 주소다.

```c
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &ws_uri));

#if TMR_ESP_DUTY_BENCH_ENABLED
    const httpd_uri_t room_uri = {
        .uri = "/api/room02.csv", .method = HTTP_GET, .handler = room114_get
    };
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &room_uri));
#endif
```

### 4-11 · [2453행](../../esp32_wifi_link/main/wifi_link_main.c#L2453) 교체

공중 시험을 켠 빌드에만 기록 조회 함수를 선언한다.

```c
#if TMR_ESP_DUTY_BENCH_ENABLED
static esp_err_t room114_get(httpd_req_t *req);
#endif

static void server_start(uint16_t max_clients)
```

### 4-12 · [665~667행](../../esp32_wifi_link/main/wifi_link_main.c#L665) 교체

실제 선택한 목표를 표시한다. 230 선택 여부를 성공 여부와 분리한다.

```c
    "      const goals=picked.room?'PI · '+(x.path[1]?x.path[1]+'번':'준비 구간')+\n"
    "        ' · 목표 좌 '+x.path[2]+' / 우 '+x.path[3]:\n"
    "        split?'PI · 목표 좌 '+x.goal+' / 우 '+x.goalR:picked.ctl+'  /  '+picked.goal;\n"
    "      if(picked.room)counts+=x.path[4]?' · 230 선택':' · 230 미선택';\n"
    "      $('compare').textContent=goals+' CPS  /  보고 '+x.updates+'회'+counts;\n"
    "    }else if('ctl' in x || 'goal' in x || 'goalR' in x || 'updates' in x || 'path' in x)\n"
```

### 4-13 · [653~656행](../../esp32_wifi_link/main/wifi_link_main.c#L653) 교체

기존 세 시험과 새 시간표를 구분한다. 보고가 오기 전과 준비 구간, 경로 구간을 따로 확인한다.

```c
     "      const split=picked.floor;\n"
    "      if(split && (x.goalR!==Math.max(split,500-15*x.updates) || (x.phase==='PASS' && x.goalR!==split)))\n"
    "        return invalid('오른쪽 목표와 보정 순번이 맞지 않아.');\n"
    "      if(!split && 'goalR' in x)return invalid('다른 시험의 목표가 수신됐어.');\n"
    "      if(picked.room){\n"
    "        if(!Array.isArray(x.path) || x.path.length!==5 || !x.path.every(uint))\n"
    "          return invalid('경로 기록 누락');\n"
    "        const [ms,id,l,r,hit]=x.path;\n"
    "        if(ms>=5000 || hit>1 || (!x.updates && (ms || id || hit || l!==500 || r!==500)) ||\n"
    "           (x.updates && ms<300) || (ms<2597 ? id!==0 : id<143 || id>172) ||\n"
    "           l<230 || l>500 || r<230 || r>500 || (id===169 && (r!==230 || !hit)) ||\n"
    "           (x.phase==='PASS' && ms<4880))return invalid('경로 시각 또는 목표 불일치');\n"
    "      }else if('path' in x)return invalid('경로 시험 기록이 섞였어.');\n"
```

### 4-14 · [547행](../../esp32_wifi_link/main/wifi_link_main.c#L547) 교체

완료 또는 중단 후 정지까지 확인한 시험에서만 다운로드 링크를 만든다. 수신한 기록이 없으면 생략한다.

```c
    "                         state.fresh && !state.left && !state.right && !state.lc && !state.rc);\n"
    "    if(!$('again').hidden && picked && picked.room && state.updates){\n"
    "      const link=document.createElement('a');\n"
    "      link.href='/api/room02.csv';\n"
    "      link.download='room02-'+state.boot+'-'+state.session+'-'+state.sel+'.csv';\n"
    "      link.textContent='목표·속도·출력 CSV 저장 ('+state.updates+'회) · 다음 시험 전에 저장';\n"
    "      $('again').before(link);\n"
    "    }\n"
```

### 4-15 · [503행](../../esp32_wifi_link/main/wifi_link_main.c#L503) 교체

선택한 시험과 5초 동작을 준비 전에 보여 준다.

```c
    "      p && p.room?'W · 출발 +90‰ · 5초 · ROOM-02 좌우 가변 PI · 143~172번':\n"
    "      p && p.floor?\n"
```

### 4-16 · [349행](../../esp32_wifi_link/main/wifi_link_main.c#L349) 교체

양쪽 전진 전용 고정 설정을 사용한다.

```c
    "    case 'split230':return {ctl:'PI_R230',floor:230};\n"
    "    case 'room':return {ctl:'PI_ROOM',room:true};\n"
```

### 4-17 · [303행](../../esp32_wifi_link/main/wifi_link_main.c#L303) 교체

기존 우 230 메뉴 다음에 ROOM-02를 추가한다.

```c
    "<option value=\"split230\">좌우 독립 PI · 우 230 CPS · 전진 W · 5초</option>\n"
    "<option value=\"room\">ROOM-02 · 좌우 가변 PI · 전진 W · 5초</option></select></label>\n"
```

### 4-18 · [290행](../../esp32_wifi_link/main/wifi_link_main.c#L290) 교체

이번 시험 화면 번호를 114로 표시한다.

```c
    "<header><span>TMR　/　SENSOR-LINK 114</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
```

<a id="checks"></a>

## 입력 후 확인할 내용

**지금은 네 파일을 저장하는 단계까지다.** 행 번호는 107회차 입력 전 기준이다. 1-3과 4-8은 같은 C 코드다. 두 보드의 시간표가 다르면 ESP32가 거부한다. 일반 조종, 모터 출력 상한, 비상정지와 회전 소실 시 중단 조건은 유지한다. 하나라도 조건이 맞지 않으면 임의로 듀티를 올리거나 자동 재시작하지 않는다.

| 순서 | 확인할 내용 |
|---|---|
| 준비 | 전진 전용으로 양쪽 +90‰에서 시작한다. 회전이 확인되면 500/500으로 제어하고 왼쪽을 383까지 낮춘다. |
| 시간표 | 2.597초부터 경로 143~172번의 최신 목표를 한 쌍으로 읽는다. 목표 역전은 2.838초, 169번은 4.691초 이상 4.771초 미만이다. |
| 보고 | 소프트웨어에서 출력과 누적값이 반영된 경우에만 보고한다. 명령 적용이 미뤄지면 같은 목표를 보관한다. 잘못된 목표·번호·시각은 거부한다. |
| 종료 | 첫 구동 단계 시작부터 5초에 출력 해제를 요청한다. 지연된 보고를 채우기 위해 시간을 연장하지 않는다. 중단과 시험 완료, 정지 미확인을 구분한다. |
| 기록 | 정상 완료 또는 중단 뒤 정지 확인까지 끝나고 수락된 보고가 있는 경우에만 CSV를 저장할 수 있다. 다음 화면이나 재부팅 전에 저장해야 한다. |

**기록 읽는 법**　첫 구동 단계의 STM32 시각은 `first_ms`다. `ms`는 이때부터 엔코더 구간 종료까지, `applied_ms`는 같은 기준으로 소프트웨어가 출력 결정을 반영한 시점까지의 경과 시간이다. 물리적인 모터 응답 시각은 별도로 판단한다. `source`는 원본 명령 번호, `goal_L/R`은 새 목표, `cps_L/R`은 직전 구간 속도, `pm_L/R`은 새 출력(‰)이다. 구간 안에서 목표가 섞였다면 별도로 표시한다.

**230 선택**은 해당 목표가 한 번이라도 반영됐다는 뜻이다. 속도 도달 여부는 다음 엔코더 측정으로 비교한다. 계산 시각 사이에 169번이 지나가면 5초를 완료해도 **230 미선택**으로 표시한다. 임의로 230을 끼워 넣지 않는다.

[PC 검사 결과와 한계](../../../assets/logs/sensor_design/2026-12-20_sensor_link_114/README.md) · [검사 코드](check114.py) · [브라우저 검사](browser114.py)

프로젝트 루트에서 다음 명령은 안내서 코드를 임시 폴더에서 확인한다. 두 명령에서 `--guide`를 빼면 사용자가 입력한 네 파일을 확인한다. 이 검사는 PC용 C와 격리된 브라우저를 사용한다. MCU 도구 및 실물 연결은 사용하지 않는다.

```bash
python3 -B 03_Firmware/tests/room02_pi_114/check114.py --guide
python3 -B 03_Firmware/tests/room02_pi_114/browser114.py --guide
```
