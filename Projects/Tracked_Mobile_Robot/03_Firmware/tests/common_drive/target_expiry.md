# DV1 · 속도 목표 갱신과 종료 사유 전달 수정

**2026-12-30 · 두 보드 소스 반영 및 빌드 성공.** 이미 반영한 코드를 설명한다. 다시 입력할 필요가 없다. [수정본 설치와 준비 잠금](../../../assets/logs/sensor_design/2026-12-30_common_drive/refresh_idle/README.md)을 확인했다. [카펫 PI 재시험](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_02/README.md)에서 목표 4개를 접수하고 출력 전에 만료했다. 종료 사유 전달·정지 확인과 중단 후 제어권 반납은 확인했다. 정상 주행은 미검증이다.

[실물에서 멈춘 구간과 JSON](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/README.md) · [3단계의 동작 흐름](drive_runtime.md) · [PC 무선 판독기](../../../04_PC_Serial_Control/tools/monitor_wifi183.md)

### 한 요청이 지나가는 순서

1. 브라우저에서 G를 유지하면 새 요청표와 직전 수신 확인이 있는 경우에만 속도 목표를 보낸다. 저장한 화면을 재생하니 직전 송신에서 69 ms 뒤에 온 요청표는 75 ms 조건을 충족하지 못했다. 최소 대기를 50 ms로 줄였다.
2. ESP32가 받은 웹 요청 번호 `q`와 접수한 목표 번호 `target_seq`를 기록한다. 예를 들어 웹 요청 1번이 시작 요청이었다면 웹 요청 5번은 네 번째 목표가 될 수 있다. 수신과 실제 모터 출력은 별개다.
3. STM32가 기한 만료를 판정하면 출력부터 끈다. 종료 사유를 다음 연결 확인보다 먼저 보낸다. ESP32는 종료 직전에 추가로 보낸 요청이 있어도 정지 회신을 끝까지 검사한다.

### 바꾸지 않은 조건

- 목표 유효시간 200 ms, UART 통신 기한 300 ms, 요청표 유효시간 150 ms, 미응답 제한과 PI 계산을 유지한다. 앞선 요청의 확인이 없으면 다음 목표를 보내지 않는다.
- 출력 차단과 정지 확인을 구분한다. 제어권 반납에는 일치하는 `STOPPED`와 100 ms 간격의 정지 표본 두 개가 필요하다. `OUTPUT_OFF`만으로 정지를 확정하지 않는다.
- 아래 행 번호는 양 끝을 포함한다. 링크는 반영한 소스 기준이다. 기존 코드는 `207a1a12`에서 추출했다.

## 1. ESP32 화면 · ws.onmessage의 DV1 갱신

**기존 코드**　`207a1a12`의 `track183.inc` 459~462행이다. 반영된 위치는 [track183.inc 459~462행](https://github.com/pr0ved99/TIL/blob/d28d10d599a84876e2eb1b438d14fb3c21ba3938/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L459-L462)이다.

~~~c
    "    if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75){\n"
    "      const [l,r]=targets();\n"
    "      send('DV1_SET',',k='+x.k44+',sel=1,l='+l+',r='+r);\n"
    "    }\n"
~~~

**변경 이유와 교체 코드**

- **역할**　브라우저에서 누르고 있는 G와 현재 설정을 좌우 CPS로 바꾼다.
- **연결**　ESP32 상태의 새 요청표 `k44`를 받아 `send()`가 `DV1_SET`을 전송한다.
- **변경**　최소 간격만 75에서 50 ms로 바꿨다. 50 ms마다 강제로 보내는 타이머는 없다. ACK 대기, 키 유지, 요청표 검사를 모두 통과해야 한다.
- **교체 범위**　`track183.inc` 기존 459~462행을 [track183.inc 459~462행](https://github.com/pr0ved99/TIL/blob/d28d10d599a84876e2eb1b438d14fb3c21ba3938/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L459-L462)으로 교체했다. 아래쪽 TX1의 75 ms 조건은 유지했다.

~~~c
    "    if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=50){\n"
    "      const [l,r]=targets();\n"
    "      send('DV1_SET',',k='+x.k44+',sel=1,l='+l+',r='+r);\n"
    "    }\n"
~~~

## 2. ESP32 · pv_message_t

**기존 코드**　`207a1a12`의 `bench_ws_parser.inc` 11~16행이다. 반영된 위치는 [bench_ws_parser.inc 11~17행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L11-L17)이다.

~~~c
#if TMR_TRACK183_ENABLED
    bool dv1, has_age;
    int16_t cps[2];
    uint32_t age_ms;
#endif
    dp_plan_t plan;
~~~

**변경 이유와 교체 코드**

- **역할**　웹 요청 하나를 해석한 뒤 승인 함수까지 전달한다.
- **연결**　`pv_receive()`가 프레임 처리 시작 시각을 넣고 `pv_admit_locked()`가 읽는다.
- **변경**　ESP32의 64비트 밀리초 시각을 담을 `ws_rx_ms`를 더했다. 웹에서 받은 값으로 채울 수 없으며 목표 기한 계산에도 사용하지 않는다.
- **교체 범위**　`bench_ws_parser.inc` 기존 11~16행을 [bench_ws_parser.inc 11~17행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L11-L17)으로 교체했다. 입력 문자열 형식과 파서의 허용 범위는 유지했다.

~~~c
#if TMR_TRACK183_ENABLED
    bool dv1, has_age;
    uint64_t ws_rx_ms;  /* Local observation only. Never used to renew a target. */
    int16_t cps[2];
    uint32_t age_ms;
#endif
    dp_plan_t plan;
~~~

## 3. ESP32 · pv_receive()

**기존 코드**　`207a1a12`의 `bench_web.inc` 93~97행이다. 반영된 위치는 [bench_web.inc 93~106행](../../esp32_wifi_link/main/bench/bench_web.inc#L93-L106)이다.

~~~c
static esp_err_t pv_receive(httpd_req_t *req, wifi_ws_session_t *s, const uint8_t *data, size_t n)
{
    pv_message_t m={0};
    const bool parsed=parse_bench_ws_message(data,n,&m);
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
~~~

**변경 이유와 교체 코드**

- **역할**　WebSocket으로 들어온 시험 요청을 해석하고 승인 결과를 회신한다.
- **연결**　완성된 프레임이 핸들러에 들어온 시각을 해석과 잠금 대기 전에 저장한다. 수신 시각은 ESP32 기준이며 전파 도착 시각은 알 수 없다.
- **변경**　정상 요청에는 수신 시각을 붙인다. DV1_SET으로 시작하지만 해석할 수 없는 프레임은 신뢰할 번호가 없어서 `q=0, format`으로 남긴다.
- **교체 범위**　`bench_web.inc` 기존 93~97행을 [bench_web.inc 93~106행](../../esp32_wifi_link/main/bench/bench_web.inc#L93-L106)으로 교체했다. 뒤의 지연 요청 판정과 ACK 송신은 유지했다.

~~~c
static esp_err_t pv_receive(httpd_req_t *req, wifi_ws_session_t *s, const uint8_t *data, size_t n)
{
#if TMR_TRACK183_ENABLED
    const uint64_t received = wifi_control_now();
#endif
    pv_message_t m={0};
    const bool parsed=parse_bench_ws_message(data,n,&m);
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
#if TMR_TRACK183_ENABLED
    m.ws_rx_ms = received;
    if (!parsed && data && n >= sizeof("BV,DV1_SET") - 1U &&
        !memcmp(data,"BV,DV1_SET",sizeof("BV,DV1_SET") - 1U))
        drive_note_set_locked(s,0U,received,"format");
#endif
~~~

## 4. ESP32 · s_dv1.stream

**기존 코드**　`207a1a12`의 `bench_owner.inc` 42~44행이다. 반영된 위치는 [bench_owner.inc 42~44행](../../esp32_wifi_link/main/bench/bench_owner.inc#L42-L44)이다.

~~~c
    struct {
        uint32_t client, selection, seq, tick, first;
        uint64_t issued, received, end_at;
~~~

**변경 이유와 교체 코드**

- **역할**　현재 제어 연결의 목표와 시각을 보관한다.
- **연결**　새 주행 시작 요청에서 초기화되고 `drive_prepare_begin_locked()`에서 시험 기준 번호가 결정된다.
- **변경**　새 연결이 이전 주행의 이력에 섞이지 않도록 `bound_base`를 추가했다.
- **교체 범위**　`bench_owner.inc` 기존 42~44행을 [bench_owner.inc 42~44행](../../esp32_wifi_link/main/bench/bench_owner.inc#L42-L44)으로 교체했다. 주행 제어권과 UART 순번의 기존 필드는 그대로다.

~~~c
    struct {
        uint32_t client, selection, seq, tick, first, bound_base;
        uint64_t issued, received, end_at;
~~~

## 5. ESP32 · drive_prepare_begin_locked()

**기존 코드**　`207a1a12`의 `bench_owner.inc` 166~169행이다. 반영된 위치는 [bench_owner.inc 166~170행](../../esp32_wifi_link/main/bench/bench_owner.inc#L166-L170)이다.

~~~c
    s_dv1.owner = next;
    s_dv1.begin = begin;
    s_dv1.history = (drive_feedback_history_t){.pending = {begin.base, frame.crc}};
    return n;
~~~

**변경 이유와 교체 코드**

- **역할**　확인된 상대 보드와 시작 요청으로 새 제어 세션을 준비한다.
- **연결**　BEGIN을 완성한 시점의 `base`를 `drive_note_set_locked()`에서 대조한다.
- **변경**　기한과 시작 프레임 검사까지 통과한 시점에만 이력의 기준 번호를 묶는다.
- **교체 범위**　`bench_owner.inc` 기존 166~169행을 [bench_owner.inc 166~170행](../../esp32_wifi_link/main/bench/bench_owner.inc#L166-L170)으로 교체했다. 직전의 시작 조건과 이후 응답 대기 번호를 유지했다.

~~~c
    s_dv1.owner = next;
    s_dv1.begin = begin;
    s_dv1.stream.bound_base = begin.base;
    s_dv1.history = (drive_feedback_history_t){.pending = {begin.base, frame.crc}};
    return n;
~~~

## 6. ESP32 · drive_note_set_locked(), drive_set_locked(), drive_input_locked()

**기존 코드**　`207a1a12`의 `drive_input.inc` 16~70행이다. 반영된 위치는 [drive_input.inc 16~98행](../../esp32_wifi_link/main/bench/drive_input.inc#L16-L98)이다.

~~~c
static bool drive_input_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    if (!preview_session_locked(s,m->boot,m->session,m->request)) return false;
    const drive_owner_t source = s->ros ? DRIVE_OWNER_ROS2 : DRIVE_OWNER_BROWSER;
    const uint64_t now = wifi_control_now();
    if (m->op == PV_RELEASE) {
        if (m->selection != s_dv1.stream.selection) return false;
        s_dv1.stream.queued = false;
        s_dv1.stream.release = true;
        if (s_dv1.request.client || s_dv1.owner.phase == DRIVE_OPENING)
            drive_abort_locked(0,"early_release");
        else if (s_dv1.owner.phase == DRIVE_ACTIVE)
            drive_owner_close(&s_dv1.owner);
    } else if (m->op == PV_LINK) {
        const track183_plan_t *p = &m->plan.track;
        if (p->mode != 'I' || m->request != 1U || !pv_take_ticket_locked(s,m)) return false;
        if (s->ros && (strncmp(p->text,"WGI",3) || !p->sign[0] || !p->sign[1])) return false;
        const bool automatic = p->text[0] != 'W' || p->i_minus_pm == TRK_AUTO;
        drive_start_config_t cfg = {
            .mode=DRIVE_MODE_PI, .left=drive_axis(p,0), .right=drive_axis(p,1),
            .boost_ms=p->boost_ms, .time_limit_s=p->seconds, .auto_i_limits=automatic,
            .i_minus_pm=automatic ? 0 : p->i_minus_pm, .i_plus_pm=automatic ? 0 : p->i_plus_pm
        };
        if (!drive_queue_begin_locked(source,s->id,true,p->text[1],&cfg)) return false;
        memset(&s_dv1.stream,0,sizeof s_dv1.stream);
        s_dv1.stream.client = s->id;
        s_dv1.stream.selection = m->request;
        s_dv1.stream.plan = *p;
        s_dv1.stream.received = now;
        s_dv1.failure = NULL;
    } else {
        if (s->ros != m->has_age) return false;
        if (s_dv1.stream.client != s->id || m->selection != s_dv1.stream.selection ||
            s_dv1.begin.session.owner != source ||
            !drive_owner_can_set(&s_dv1.owner,s->id,&s_dv1.begin.session) ||
            now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS ||
            !dry44_inputs_locked(now) || !pv_take_ticket_locked(s,m)) return false;
        for (unsigned i=0; i<2; ++i) {
            if (s->ros && (m->cps[i] < -500 || m->cps[i] > 500)) return false;
            int sign = s_dv1.stream.plan.sign[i];
            if (m->cps[i] && (!sign || (!s->ros && sign*m->cps[i] < 0))) return false;
        }
        s_dv1.stream.target = (drive_timed_target_t){
            .update={.session=s_dv1.begin.session,.target_seq=++s_dv1.stream.seq,
                     .target={m->cps[0],m->cps[1]}},
            .remaining_ms=DRIVE_TARGET_VALID_MS - m->age_ms
        };
        s_dv1.stream.issued = s->issued;
        s_dv1.stream.received = now;
        s_dv1.stream.queued = true;
    }
    s->last_request_id = m->request;
    s->last_accepted_ms = now;
    return true;
}
~~~

**변경 이유와 교체 코드**

- **역할**　기존 `drive_input_locked()`의 목표 갱신 부분을 `drive_set_locked()`로 분리했다. 시작과 해제는 기존 함수가 맡는다. `drive_note_set_locked()`는 판정이 끝난 요청을 읽기 전용 이력에 남긴다.
- **연결**　명령을 보내는 연결과 같은 시험 번호에만 기록한다. PC가 `WSSET`의 웹 번호를 실제 UART SET의 목표 번호와 대조할 수 있다. 요청표 값과 원문은 저장하지 않는다.
- **변경**　예전에는 여러 거절 조건이 모두 false였다. 지금은 첫 실패 이유를 반환한다. 성공은 NULL이다. 접수한 경우에만 목표 번호와 갱신 시각을 전진시킨다. 판정에 쓰는 현재 시각과 기록용 수신 시각은 따로 둔다.
- **교체 범위**　`drive_input.inc` 기존 16~70행을 [drive_input.inc 16~98행](../../esp32_wifi_link/main/bench/drive_input.inc#L16-L98)으로 교체했다. 파일 앞쪽 `drive_axis()`는 유지했다.

~~~c
/* Scope diagnostics to the connection that owns this BEGIN. Never publish a
 * ticket or raw payload. The history timestamp marks the decision. */
static void drive_note_set_locked(const wifi_ws_session_t *s, uint32_t q,
                                  uint64_t received, const char *rejected)
{
    const drive_begin_t *b = &s_dv1.begin;
    if (!s->id || s->id != s_dv1.stream.client || s_dv1.request.client ||
        !b->base || s_dv1.stream.bound_base != b->base || b->session.esp_boot != s_boot_id) return;
    history183_item_t *item = history183_next_locked();
    int n = snprintf(item->text, sizeof item->text,
        "WSSET,%" PRIu32 ",%" PRIu32 ",%c,%" PRIu32 ",%" PRIu32
        ",%" PRIu32 ",%" PRIu64 ",%" PRIu32 ",%s",
        b->session.stm_boot,b->base,s->ros ? 'R' : 'B',b->session.session_id,
        s->id,q,received,rejected ? 0U : s_dv1.stream.seq,rejected ? rejected : "accepted");
    if (n <= 0 || (size_t)n >= sizeof item->text) strcpy(item->text,"X,wsset");
}

/* NULL means the new target has been queued. A rejection never renews the lease. */
static const char *drive_set_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    if (!preview_session_locked(s,m->boot,m->session,m->request)) return "session";
    const drive_owner_t source = s->ros ? DRIVE_OWNER_ROS2 : DRIVE_OWNER_BROWSER;
    const uint64_t now = wifi_control_now();
    if (s->ros != m->has_age) return "age_field";
    if (s_dv1.stream.client != s->id || m->selection != s_dv1.stream.selection ||
        s_dv1.begin.session.owner != source ||
        !drive_owner_can_set(&s_dv1.owner,s->id,&s_dv1.begin.session)) return "owner";
    if (now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS) return "source_timeout";
    if (!dry44_inputs_locked(now)) return "inputs";
    if (!pv_take_ticket_locked(s,m)) return "ticket";
    for (unsigned i=0; i<2; ++i) {
        if (s->ros && (m->cps[i] < -500 || m->cps[i] > 500)) return "range";
        int sign = s_dv1.stream.plan.sign[i];
        if (m->cps[i] && (!sign || (!s->ros && sign*m->cps[i] < 0))) return "direction";
    }
    s_dv1.stream.target = (drive_timed_target_t){
        .update={.session=s_dv1.begin.session,.target_seq=++s_dv1.stream.seq,
                 .target={m->cps[0],m->cps[1]}},
        .remaining_ms=DRIVE_TARGET_VALID_MS - m->age_ms
    };
    s_dv1.stream.issued = s->issued;
    s_dv1.stream.received = now;
    s_dv1.stream.queued = true;
    s->last_request_id = m->request;
    s->last_accepted_ms = now;
    return NULL;
}

static bool drive_input_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    if (!preview_session_locked(s,m->boot,m->session,m->request)) return false;
    const drive_owner_t source = s->ros ? DRIVE_OWNER_ROS2 : DRIVE_OWNER_BROWSER;
    const uint64_t now = wifi_control_now();
    if (m->op == PV_RELEASE) {
        if (m->selection != s_dv1.stream.selection) return false;
        s_dv1.stream.queued = false;
        s_dv1.stream.release = true;
        if (s_dv1.request.client || s_dv1.owner.phase == DRIVE_OPENING)
            drive_abort_locked(0,"early_release");
        else if (s_dv1.owner.phase == DRIVE_ACTIVE)
            drive_owner_close(&s_dv1.owner);
    } else if (m->op == PV_LINK) {
        const track183_plan_t *p = &m->plan.track;
        if (p->mode != 'I' || m->request != 1U || !pv_take_ticket_locked(s,m)) return false;
        if (s->ros && (strncmp(p->text,"WGI",3) || !p->sign[0] || !p->sign[1])) return false;
        const bool automatic = p->text[0] != 'W' || p->i_minus_pm == TRK_AUTO;
        drive_start_config_t cfg = {
            .mode=DRIVE_MODE_PI, .left=drive_axis(p,0), .right=drive_axis(p,1),
            .boost_ms=p->boost_ms, .time_limit_s=p->seconds, .auto_i_limits=automatic,
            .i_minus_pm=automatic ? 0 : p->i_minus_pm, .i_plus_pm=automatic ? 0 : p->i_plus_pm
        };
        if (!drive_queue_begin_locked(source,s->id,true,p->text[1],&cfg)) return false;
        memset(&s_dv1.stream,0,sizeof s_dv1.stream);
        s_dv1.stream.client = s->id;
        s_dv1.stream.selection = m->request;
        s_dv1.stream.plan = *p;
        s_dv1.stream.received = now;
        s_dv1.failure = NULL;
    } else return false;
    s->last_request_id = m->request;
    s->last_accepted_ms = now;
    return true;
}
~~~

## 7. ESP32 · pv_admit_locked()

**기존 코드**　`207a1a12`의 `bench_owner.inc` 301~310행이다. 반영된 위치는 [bench_owner.inc 302~318행](../../esp32_wifi_link/main/bench/bench_owner.inc#L302-L318)이다.

~~~c
static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    if (TMR_DRIVE_LINK_ENABLED && msg->op != PV_RELEASE &&
        (session->last_request_id == UINT32_MAX || msg->request != session->last_request_id + 1U))
        return false;
#if TMR_TRACK183_ENABLED
    if (msg->dv1 || (msg->op == PV_RELEASE && s_dv1.stream.client == session->id))
        return drive_input_locked(session, msg);
    if (session->ros) return false;
#endif
~~~

**변경 이유와 교체 코드**

- **역할**　요청 순번과 종류에 따라 적절한 승인 함수를 호출한다.
- **연결**　정상적인 DV1 속도 요청만 `drive_set_locked()`로 보낸다. 거절과 접수 모두 같은 이력 함수에 전달한다.
- **변경**　기존 순번 판정을 `ordered`에 저장해 순번 자체가 틀린 요청도 `sequence`로 기록한다. 잘못된 순번에서는 목표 갱신 함수를 호출하지 않는다.
- **교체 범위**　`bench_owner.inc` 기존 301~310행을 [bench_owner.inc 302~318행](../../esp32_wifi_link/main/bench/bench_owner.inc#L302-L318)으로 교체했다. 해제 예외와 다른 모드의 명령 경로를 유지했다.

~~~c
static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    const bool ordered = !TMR_DRIVE_LINK_ENABLED || msg->op == PV_RELEASE ||
        (session->last_request_id != UINT32_MAX && msg->request == session->last_request_id + 1U);
#if TMR_TRACK183_ENABLED
    if (msg->dv1 && msg->op == PV_HOLD) {
        const char *rejected = ordered ? drive_set_locked(session,msg) : "sequence";
        drive_note_set_locked(session,msg->request,msg->ws_rx_ms,rejected);
        return !rejected;
    }
#endif
    if (!ordered) return false;
#if TMR_TRACK183_ENABLED
    if (msg->dv1 || (msg->op == PV_RELEASE && s_dv1.stream.client == session->id))
        return drive_input_locked(session, msg);
    if (session->ros) return false;
#endif
~~~

## 8. STM32 · link44_poll()

**기존 코드**　`207a1a12`의 `air48.inc` 332~336행이다. 반영된 위치는 [air48.inc 332~340행](https://github.com/pr0ved99/TIL/blob/d28d10d599a84876e2eb1b438d14fb3c21ba3938/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L332-L340)이다.

~~~c
    const char *why = air48_guard(&now, true);
    if (why) {
        air48_trip(why);
        return;
    }
~~~

**변경 이유와 교체 코드**

- **역할**　주행 조건 위반을 검사하고 두 모터 출력을 차단한다.
- **연결**　`uart_tx_poll()`에서 호출한다. `air48_trip()`이 끈 뒤 `dv_off()`가 만든 종료 사건을 `dv_publish()`가 회신 대기열에 넣는다.
- **변경**　기존에는 함수 입구에서만 대기열에 넣었다. 그 뒤 만들어진 종료 사건보다 다음 연결 확인 S41이 먼저 나가 ESP32가 `link_inputs`로 종료했다. 차단 직후 한 번 더 호출하면 같은 송신 순서에서 S41보다 회신이 우선한다. 대기 중인 회신은 덮어쓰지 않는다.
- **교체 범위**　`air48.inc` 기존 332~336행을 [air48.inc 332~340행](https://github.com/pr0ved99/TIL/blob/d28d10d599a84876e2eb1b438d14fb3c21ba3938/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L332-L340)으로 교체했다. 앞쪽의 기존 호출, 비활성 검사와 뒤쪽 수동 시험 분기는 유지했다.

~~~c
    const char *why = air48_guard(&now, true);
    if (why) {
        air48_trip(why);
#if TMR_TRACK183_ENABLED
        /* Queue the DV1 end reason before this TX poll can offer a new S41. */
        dv_publish();
#endif
        return;
    }
~~~

## 9. ESP32 · drive_feedback_line()

**기존 코드**　`207a1a12`의 `drive_exchange.inc` 13~22행이다. 반영된 위치는 [drive_exchange.inc 13~25행](../../esp32_wifi_link/main/bench/drive_exchange.inc#L13-L25)이다.

~~~c
    if (s_dv1.owner.phase != DRIVE_IDLE &&
        (!h->pending.tx || now - s_dv1.sent_at < WIFI_CONTROL_ACK_MS) &&
        drive_receive_feedback(&s_dv1.begin,h,wire,n,(uint32_t)now) != DRIVE_MATCH_IGNORE) {
        drive_record_locked(line,n-1U);
        drive_owner_sync(&s_dv1.owner,h,NULL);
        if (h->last.report.end_reason && !s_dv1.stream.end_at) {
            s_dv1.stream.release = s_dv1.stream.queued = false;
            s_dv1.stream.end_at = now;
            s_dv1.stream.tick = s_stm_telemetry.t_ms;
        }
~~~

**변경 이유와 교체 코드**

- **역할**　현재 주행과 일치하는 STM32 회신을 적용하고 종료 시 정지 확인으로 넘어간다.
- **연결**　일치하는 종료 사유를 받으면 새 목표를 보낼 수 없게 된다. `drive_still_locked()`가 같은 세션의 STOPPED와 정지 표본을 확인한다.
- **변경**　50 ms PC 검사에서 시간 제한과 추가 SET이 겹쳤다. 이미 끝난 주행의 미응답 SET이 150 ms를 넘기면서 뒤따른 STOPPED까지 차단했다. 유효한 종료 사유를 처음 받으면 남은 요청 하나의 대기 정보만 지운다. 그 요청을 접수 또는 적용으로 세지 않는다.
- **교체 범위**　`drive_exchange.inc` 기존 13~22행을 [drive_exchange.inc 13~25행](../../esp32_wifi_link/main/bench/drive_exchange.inc#L13-L25)으로 교체했다. 앞쪽의 기동·세션·순번·CRC 대조와 뒤쪽의 정지 표본 검사를 유지했다.

~~~c
    if (s_dv1.owner.phase != DRIVE_IDLE &&
        (!h->pending.tx || now - s_dv1.sent_at < WIFI_CONTROL_ACK_MS) &&
        drive_receive_feedback(&s_dv1.begin,h,wire,n,(uint32_t)now) != DRIVE_MATCH_IGNORE) {
        drive_record_locked(line,n-1U);
        drive_owner_sync(&s_dv1.owner,h,NULL);
        if (h->last.report.end_reason && !s_dv1.stream.end_at) {
            /* A matched terminal event can cross one more request in flight.
             * Retire it without ACK so its timer cannot hide STOPPED. */
            h->pending = (drive_request_ref_t){0};
            s_dv1.stream.release = s_dv1.stream.queued = false;
            s_dv1.stream.end_at = now;
            s_dv1.stream.tick = s_stm_telemetry.t_ms;
        }
~~~

## PC 판독기 부록

PC 기록기의 변경도 이미 반영했다. 기존 이력에는 웹 수신 사건이 없으므로 과거 자료에서 없는 데이터를 추정하지 않는다.

## 10. PC · ws_set_event()

**기존 코드**　`207a1a12`의 `wifi183.py` 207행이다. 반영된 위치는 [wifi183.py 207~224행](../../../04_PC_Serial_Control/tools/wifi183.py#L207-L224)이다.

~~~python
class History:
~~~

**변경 이유와 교체 코드**

- **역할**　ESP32의 웹 요청 기록을 검사하고 구조화한다.
- **연결**　`History.event()`가 받은 이력 한 행에서 보드·세션·시험 번호와 수신부터 판정까지 걸린 시간을 복원한다.
- **변경**　접수된 목표만 양수 순번을 가질 수 있다. 파싱하지 못한 프레임의 요청 번호는 0이다. 잘못된 시각이나 판정 값은 오류로 분류한다.
- **교체 범위**　`wifi183.py` 기존 207행을 [wifi183.py 207~224행](../../../04_PC_Serial_Control/tools/wifi183.py#L207-L224)으로 교체했다. 기존 History 클래스 선언 앞에 추가했다.

~~~python
def ws_set_event(fields, recorded_ms):
    """ESP32 WebSocket observation only. Admission does not prove UART delivery."""
    stm, base, source, control, session, q, received, target, result = fields
    require(source in ("B", "R") and result in (
        "accepted", "format", "sequence", "session", "age_field", "owner",
        "source_timeout", "inputs", "ticket", "range", "direction"), "WSSET result")
    received = number(received, recorded_ms)
    q, target = number(q), number(target)
    require((q == 0) == (result == "format") and
            (target > 0) == (result == "accepted"), "WSSET sequence")
    return number(stm, UINT32_MAX, 1), number(base, UINT32_MAX-4095, 1), dict(
        dv1="WS_SET", owner="browser" if source == "B" else "ros2",
        control=number(control, UINT32_MAX, 1), ws_session=number(session, UINT32_MAX, 1),
        q=q, ws_rx_ms=received, decision_ms=recorded_ms-received,
        target_seq=target, decision=result)


class History:
~~~

## 11. PC · History.event()

**기존 코드**　`207a1a12`의 `wifi183.py` 314~316행이다. 반영된 위치는 [wifi183.py 331~336행](../../../04_PC_Serial_Control/tools/wifi183.py#L331-L336)이다.

~~~python
        elif kind == "DV":
            stm, base, record = drive_event(fields, self.esp)
            self.report(stm, base, rx, stamp, record)
~~~

**변경 이유와 교체 코드**

- **역할**　수신 이력을 종류에 따라 분리하고 해당 시험 JSON에 합친다.
- **연결**　`WSSET`은 `dv1_ws_set`과 전체 `events`에 들어간다. 실제 UART 송신 `dv1_set`과 STM32 접수·적용 `dv1_feedback`은 따로 남는다.
- **변경**　웹 요청을 받았다는 사실을 STM32의 실제 접수로 잘못 세지 않도록 사건 종류를 분리했다.
- **교체 범위**　`wifi183.py` 기존 314~316행을 [wifi183.py 331~336행](../../../04_PC_Serial_Control/tools/wifi183.py#L331-L336)으로 교체했다. 기존 DV 사건 처리와 그 뒤의 분기는 유지했다.

~~~python
        elif kind == "WSSET":
            stm, base, record = ws_set_event(fields, rx)
            self.report(stm, base, rx, stamp, record)
        elif kind == "DV":
            stm, base, record = drive_event(fields, self.esp)
            self.report(stm, base, rx, stamp, record)
~~~

## 확인한 결과와 남은 범위

| 상황 | PC 결과 |
|---|---|
| 이전 실물 JSON의 ACK와 상태를 고정해 화면 재생 | 네 번째 송신 430 → 370 ms. 수신 시각을 고정한 비교이며 무선 성공률은 미확인 |
| 50 ms 또는 100 ms 간격으로 목표 세 개 뒤 중단 | 접수 3, 적용 0, PWM 0, `LINK_ABORTED · TARGET_EXPIRED` |
| 같은 두 간격으로 2초 유지 | 모의 PWM 좌 +15%·우 −15%로 기동, 시간 제한으로 출력 종료, `LINK_OK · TIME_LIMIT` |
| 종료 순간 추가 SET을 송신 | 미접수 요청을 접수 수에 더하지 않고 정지 확인 |
| 같은 경우에 STOPPED를 누락 | `LINK_UNCONFIRMED · stop_timeout` 유지 |

[주행과 정지 검사](../track_183/test_drive_runtime.py) · [브라우저 재생](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/replay_page.py) · [PC 판독 검사](../../../04_PC_Serial_Control/tests/test_monitor_wifi183.py)

PC 검사 469건을 통과했다. 추가로 ESP32 모의 환경에서 TRK183 활성·비활성 설정을 ASan과 UBSan으로 검사했다. 과거 원본도 이전과 동일하게 복원됐다. 사용자가 두 보드 빌드 성공을 보고했고, STM32 ELF의 `air48_trip → dv_publish` 호출과 ESP32 BIN의 50 ms 조건·WSSET 문자열을 확인했다.

STM32 Debug ELF의 SHA-256은 `144f6da97dfe237fe03e015f07e7fe7dc3e593fc13baea9a99e9733aadfc37a7`이다. ESP32 BIN은 `c738ee6fe34f7e6f79ccb5859aa884eff2c051eb67b71327aa4dcf3b4749a1e0`이다.

### 다음 실물 기록에서 볼 항목

브라우저 JSON의 `events[]` 중 `kind=request`이고 `data.op=DV1_SET`인 행에서 `data.q`를 읽는다. PC가 저장한 `trial-*.json`의 `events[]`에서 같은 연결의 `dv1=WS_SET`과 `q`를 찾는다. `decision=accepted`이면 `target_seq`로 UART의 `SET`을 찾고, STM32 `FEEDBACK`의 `accepted_seq`와 `applied_seq`를 따로 확인한다. 웹 수신 기록이 없다면 기록 누락, 수신 전 지연, 연결 종료 등을 아직 구분할 수 없다. 원인이 밝혀질 때까지 지연이나 유실로 단정하지 않는다.

### 실행한 PC 검사

프로젝트 폴더 기준이다. 보드에 연결하지 않는다.

~~~sh
python3 -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183 03_Firmware/tests/manual_181 05_ROS2_Integration/bench/nav2_first_goal/test_ros2_drive.py 04_PC_Serial_Control/tests/test_monitor_wifi183.py 04_PC_Serial_Control/tests/test_monitor_c46.py assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/replay_page.py
python3 03_Firmware/tests/common_drive/check_drive_link.py
python3 -B assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/review.py
~~~
