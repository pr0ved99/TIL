# 범용 주행 3단계 · 기존 코드와 반영한 코드

**현행 소스**　[주행 코드 대조표](../../TRK183_Drive_Names_ko.md) · [현재 PI 계산을 한 줄씩 읽기](drive_pi_walkthrough.md)　아래 예제의 행 번호와 코드 링크는 3단계 당시의 파일을 따른다.

[동작 흐름과 검증](drive_runtime.md) · [새 코드 한 줄씩 읽기](drive_runtime_walkthrough.md)

**읽기 기준**　이 문서의 코드는 3단계 설치판 `249fbff8` 기준이다. 이후 변경한 목표 갱신과 종료 처리는 [4단계 수정 전후 비교](target_expiry.md)에서 확인한다.

직접 반영한 저장본을 검토하는 문서다. 이전 기준은 로컬 커밋 `ee41d8e2`이다. 행 번호는 위아래를 포함하며 각 블록은 같은 기준본과 비교한다. 여러 변경을 따라 입력할 때에는 같은 파일의 아래쪽부터 본다. 앞뒤가 같은 줄은 위치를 확인하도록 같이 실었다.

## [bench_ws_parser.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc)

함수와 상태　`parse_bench_ws_message`

### [bench_ws_parser.inc 7~17행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L7-L17)

기존 코드　`ee41d8e2`의 [bench_ws_parser.inc 7~12행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L7-L12) · 링크는 당시 기준본을 연다.

~~~c
    uint32_t boot, session, request, ticket, selection;
#if TMR_MANUAL_ENABLED && !TMR_TRACK183_ENABLED
    uint32_t pct;
#endif
    dp_plan_t plan;
} pv_message_t;
~~~

- **역할**　WebSocket 본문을 요청 하나로 해석한다.
- **연결**　pv_receive가 받은 문자열을 pv_admit_locked가 쓸 후보로 바꾼다.
- **변경**　DV1 명령 여부와 원본 나이 필드 존재를 구분한다. 기존 계획 전체와 실시간 부호 있는 속도 두 개를 구분하고, 목표 나이를 검증한다.
- **교체 범위**　기준본 7~12행을 [bench_ws_parser.inc 7~17행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L7-L17)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    uint32_t boot, session, request, ticket, selection;
#if TMR_MANUAL_ENABLED && !TMR_TRACK183_ENABLED
    uint32_t pct;
#endif
#if TMR_TRACK183_ENABLED
    bool dv1, has_age;
    int16_t cps[2];
    uint32_t age_ms;
#endif
    dp_plan_t plan;
} pv_message_t;
~~~

### [bench_ws_parser.inc 84~93행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L84-L93)

기존 코드　`ee41d8e2`의 [bench_ws_parser.inc 79~84행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L79-L84) · 링크는 당시 기준본을 연다.

~~~c
    pv_message_t msg = {0};
    const bool air = take_literal(&cursor, "BV,AIR");
    if (air || take_literal(&cursor, "BV,GROUND")) msg.op = PV_SELECT;
    else if (take_literal(&cursor, TMR_SELECT)) msg.op = PV_LINK;
    else if (take_literal(&cursor, TMR_HOLD)) msg.op = PV_HOLD;
    else if (take_literal(&cursor, "BV,RELEASE")) msg.op = PV_RELEASE;
~~~

- **역할**　WebSocket 본문을 요청 하나로 해석한다.
- **연결**　pv_receive가 받은 문자열을 pv_admit_locked가 쓸 후보로 바꾼다.
- **변경**　시작 문자열을 새 PI 경로로 분류한다. 기존 계획 전체와 실시간 부호 있는 속도 두 개를 구분하고, 목표 나이를 검증한다.
- **교체 범위**　기준본 79~84행을 [bench_ws_parser.inc 84~93행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L84-L93)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    pv_message_t msg = {0};
    const bool air = take_literal(&cursor, "BV,AIR");
    if (air || take_literal(&cursor, "BV,GROUND")) msg.op = PV_SELECT;
#if TMR_TRACK183_ENABLED
    else if (take_literal(&cursor, "BV,DV1_RUN")) { msg.dv1=true; msg.op=PV_LINK; }
    else if (take_literal(&cursor, "BV,DV1_SET")) { msg.dv1=true; msg.op=PV_HOLD; }
#endif
    else if (take_literal(&cursor, TMR_SELECT)) msg.op = PV_LINK;
    else if (take_literal(&cursor, TMR_HOLD)) msg.op = PV_HOLD;
    else if (take_literal(&cursor, "BV,RELEASE")) msg.op = PV_RELEASE;
~~~

### [bench_ws_parser.inc 132~150행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L132-L150)

기존 코드　`ee41d8e2`의 [bench_ws_parser.inc 123~129행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L123-L129) · 링크는 당시 기준본을 연다.

~~~c
        return false;
    }
#if TMR_TRACK183_ENABLED
    if (msg.op == PV_HOLD) {
        if (!take_literal(&cursor,",v=") ||
            !trk_decode(cursor,strlen(cursor),&msg.plan.track)) return false;
        cursor+=TRK_LEN;
~~~

- **역할**　WebSocket 본문을 요청 하나로 해석한다.
- **연결**　pv_receive가 받은 문자열을 pv_admit_locked가 쓸 후보로 바꾼다.
- **변경**　DV1 실시간 목표 전용 문법을 적용한다. 기존 계획 전체와 실시간 부호 있는 속도 두 개를 구분하고, 목표 나이를 검증한다.
- **교체 범위**　기준본 123~129행을 [bench_ws_parser.inc 132~150행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L132-L150)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
        return false;
    }
#if TMR_TRACK183_ENABLED
    if (msg.dv1 && msg.op == PV_HOLD) {
        for (unsigned i=0; i<2; ++i) {
            if (!take_literal(&cursor, i ? ",r=" : ",l=")) return false;
            bool negative = take_literal(&cursor, "-");
            uint32_t magnitude;
            if (!take_u32_field(&cursor, "", &magnitude) || magnitude > 8000U ||
                (negative && !magnitude)) return false;
            msg.cps[i] = negative ? -(int)magnitude : (int)magnitude;
        }
        msg.has_age = *cursor != 0;
        if (msg.has_age && (!take_u32_field(&cursor,",age=",&msg.age_ms) || msg.age_ms >= 200U))
            return false;
    } else if (msg.op == PV_HOLD) {
        if (!take_literal(&cursor,",v=") ||
            !trk_decode(cursor,strlen(cursor),&msg.plan.track)) return false;
        cursor+=TRK_LEN;
~~~

## [bench_owner.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc)

함수와 상태　`s_dv1` · `preview_closed_locked` · `dry44_inputs_locked` · `pv_take_ticket_locked` · `pv_admit_locked`

### [bench_owner.inc 24~59행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L24-L59)

기존 코드　`ee41d8e2`의 [bench_owner.inc 24~29행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L24-L29) · 링크는 당시 기준본을 연다.

~~~c
}

#if TMR_TRACK183_ENABLED
static void drive_abort_locked(uint32_t browser, const char *reason);
#endif

~~~

- **역할**　동시에 하나의 제어권만 관리한다.
- **연결**　소켓의 요청과 표 발행 시각을 보드 상태에 대조한 후 시작 또는 갱신 함수에 맡긴다.
- **변경**　제어권 전이 함수를 먼저 보이게 한다. 출처와 연결, 주행 중의 ARM 표식, 일회용 표 시작 시각을 같은 세션으로 묶는다.
- **교체 범위**　기준본 24~29행을 [bench_owner.inc 24~59행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L24-L59)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
}

#if TMR_TRACK183_ENABLED
#include "../drive_owner.h"
#include "../../../shared/drive_next_set.h"

static struct {
    drive_owner_state_t owner;
    drive_begin_t begin;
    drive_feedback_history_t history;
    uint32_t peer_boot;  /* Only a verified DV1 peer may set this. TRK183 MATCH is insufficient. */
    struct {
        drive_begin_t begin;
        drive_owner_t owner;
        uint32_t client;  /* zero means no request */
        uint64_t queued_at;
    } request;
    uint64_t sent_at;
    struct {
        uint32_t client, selection, seq, tick, first;
        uint64_t issued, received, end_at;
        int64_t left, right;
        track183_plan_t plan;
        drive_timed_target_t target;
        unsigned quiet;
        bool queued, release, complete, armed;
    } stream;
    const char *failure;
} s_dv1;

static inline bool drive_queue_begin_locked(drive_owner_t owner, uint32_t client,
                                            bool ready, char surface,
                                            const drive_start_config_t *config);
static void drive_abort_locked(uint32_t browser, const char *reason);
#endif

~~~

### [bench_owner.inc 61~67행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L61-L67)

기존 코드　`ee41d8e2`의 [bench_owner.inc 31~37행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L31-L37) · 링크는 당시 기준본을 연다.

~~~c
static void preview_closed_locked(uint32_t id)
{
#if TMR_TRACK183_ENABLED
    if (id) drive_abort_locked(id, "owner_closed");
#endif
    for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] && s_sessions[i]->id == id) preview_owner.closed[i] = id;
~~~

- **역할**　동시에 하나의 제어권만 관리한다.
- **연결**　소켓의 요청과 표 발행 시각을 보드 상태에 대조한 후 시작 또는 갱신 함수에 맡긴다.
- **변경**　닫힌 창이 현재 제어권자이면 출처에 관계없이 취소한다. 출처와 연결, 주행 중의 ARM 표식, 일회용 표 시작 시각을 같은 세션으로 묶는다.
- **교체 범위**　기준본 31~37행을 [bench_owner.inc 61~67행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L61-L67)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
static void preview_closed_locked(uint32_t id)
{
#if TMR_TRACK183_ENABLED
    if (id) drive_abort_locked(id == s_dv1.stream.client ? 0 : id, "owner_closed");
#endif
    for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] && s_sessions[i]->id == id) preview_owner.closed[i] = id;
~~~

### [bench_owner.inc 108~118행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L108-L118)

기존 코드　`ee41d8e2`의 [bench_owner.inc 78~83행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L78-L83) · 링크는 당시 기준본을 연다.

~~~c
    if (!strcmp(t->state, "DISARMED"))
        return !t->encoder_arm_valid && !t->left_pwm && !t->right_pwm &&
            !t->left_cps && !t->right_cps;
    return preview_owner.live && !preview_owner.pending && !strcmp(t->state, "ARMED");
#else
    return TMR_C41_SENSOR_ONLY && wifi_control_ready_locked() && !pair41.restart &&
~~~

- **역할**　동시에 하나의 제어권만 관리한다.
- **연결**　소켓의 요청과 표 발행 시각을 보드 상태에 대조한 후 시작 또는 갱신 함수에 맡긴다.
- **변경**　시작 또는 활성 단계의 DV1에 한해 ARM 표식을 본다. 출처와 연결, 주행 중의 ARM 표식, 일회용 표 시작 시각을 같은 세션으로 묶는다.
- **교체 범위**　기준본 78~83행을 [bench_owner.inc 108~118행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L108-L118)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    if (!strcmp(t->state, "DISARMED"))
        return !t->encoder_arm_valid && !t->left_pwm && !t->right_pwm &&
            !t->left_cps && !t->right_cps;
#if TMR_TRACK183_ENABLED
    if (s_dv1.owner.phase == DRIVE_ACTIVE || s_dv1.owner.phase == DRIVE_OPENING)
        return !strcmp(t->state,"ARMED") && t->encoder_arm_valid &&
               t->encoder_arm_seq == s_dv1.begin.base + 1U;
#endif
    return preview_owner.live && !preview_owner.pending && !strcmp(t->state, "ARMED");
#else
    return TMR_C41_SENSOR_ONLY && wifi_control_ready_locked() && !pair41.restart &&
~~~

### [bench_owner.inc 142~147행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L142-L147)

기존 코드　`ee41d8e2`의 [bench_owner.inc 107~129행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L107-L129) · 링크는 당시 기준본을 연다.

~~~c
}

#if TMR_TRACK183_ENABLED
#include "../drive_owner.h"

static struct {
    drive_owner_state_t owner;
    drive_begin_t begin;
    drive_feedback_history_t history;
    uint32_t peer_boot;  /* Only a verified DV1 peer may set this. TRK183 MATCH is insufficient. */
    struct {
        drive_begin_t begin;
        drive_owner_t owner;
        uint32_t client;  /* zero means no request */
        uint64_t queued_at;
    } request;
    uint64_t sent_at;
    const char *failure;
} s_dv1;

static inline int drive_prepare_begin_locked(char *out, size_t size, drive_begin_t begin,
                                             drive_owner_t owner, uint32_t client, uint64_t deadline)
{
~~~

- **역할**　동시에 하나의 제어권만 관리한다.
- **연결**　소켓의 요청과 표 발행 시각을 보드 상태에 대조한 후 시작 또는 갱신 함수에 맡긴다.
- **변경**　기존 상태 구조체는 앞쪽 선언으로 옮겼으므로 이전 사본을 제거한다. 출처와 연결, 주행 중의 ARM 표식, 일회용 표 시작 시각을 같은 세션으로 묶는다.
- **교체 범위**　기준본 107~129행을 [bench_owner.inc 142~147행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L142-L147)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
}

#if TMR_TRACK183_ENABLED
static inline int drive_prepare_begin_locked(char *out, size_t size, drive_begin_t begin,
                                             drive_owner_t owner, uint32_t client, uint64_t deadline)
{
~~~

### [bench_owner.inc 284~292행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L284-L292)

기존 코드　`ee41d8e2`의 [bench_owner.inc 266~271행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L266-L271) · 링크는 당시 기준본을 연다.

~~~c
                ticket.selection != msg->selection) continue;
            if (now_ms < ticket.issued_ms ||
                now_ms - ticket.issued_ms >= WIFI_CONTROL_TICKET_VALID_MS) return false;
            memset(offers + i, 0, (BENCH_TICKET_COUNT - i) * sizeof(*offers));
            return true;
        }
~~~

- **역할**　동시에 하나의 제어권만 관리한다.
- **연결**　소켓의 요청과 표 발행 시각을 보드 상태에 대조한 후 시작 또는 갱신 함수에 맡긴다.
- **변경**　발급 시각을 보관해 표가 이동한 시간도 기한에서 뺀다. 출처와 연결, 주행 중의 ARM 표식, 일회용 표 시작 시각을 같은 세션으로 묶는다.
- **교체 범위**　기준본 266~271행을 [bench_owner.inc 284~292행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L284-L292)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
                ticket.selection != msg->selection) continue;
            if (now_ms < ticket.issued_ms ||
                now_ms - ticket.issued_ms >= WIFI_CONTROL_TICKET_VALID_MS) return false;
#if TMR_TRACK183_ENABLED
            session->issued = ticket.issued_ms;
#endif
            memset(offers + i, 0, (BENCH_TICKET_COUNT - i) * sizeof(*offers));
            return true;
        }
~~~

### [bench_owner.inc 294~313행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L294-L313)

기존 코드　`ee41d8e2`의 [bench_owner.inc 273~283행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L273-L283) · 링크는 당시 기준본을 연다.

~~~c
    return false;
}

static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    if (TMR_DRIVE_LINK_ENABLED && msg->op != PV_RELEASE &&
        (session->last_request_id == UINT32_MAX || msg->request != session->last_request_id + 1U))
        return false;
    if (msg->op == PV_RELEASE) {
        return preview_release_locked(session, msg->boot, msg->session, msg->selection, msg->request);
    }
~~~

- **역할**　동시에 하나의 제어권만 관리한다.
- **연결**　소켓의 요청과 표 발행 시각을 보드 상태에 대조한 후 시작 또는 갱신 함수에 맡긴다.
- **변경**　입력 어댑터를 제어권 검사 뒤에 배치한다. 출처와 연결, 주행 중의 ARM 표식, 일회용 표 시작 시각을 같은 세션으로 묶는다.
- **교체 범위**　기준본 273~283행을 [bench_owner.inc 294~313행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L294-L313)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    return false;
}

#if TMR_TRACK183_ENABLED
#include "drive_input.inc"
#endif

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
    if (msg->op == PV_RELEASE) {
        return preview_release_locked(session, msg->boot, msg->session, msg->selection, msg->request);
    }
~~~

## [drive_input.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_input.inc)

함수와 상태　`drive_axis` · `drive_input_locked`

### [drive_input.inc 1~70행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_input.inc#L1-L70)

기존에는 이 파일이 없었다.

- **역할**　PI 설정을 한 번 확정하고 후속 입력의 허용 범위를 검사한다.
- **연결**　pv_admit_locked에서 검사를 통과한 연결이 BEGIN 대기열이나 최신 목표 한 칸을 채운다.
- **변경**　설정 재전송을 없애고 두 출처의 방향 규칙과 원본 시각을 구분한다.
- **교체 범위**　새 파일 [drive_input.inc 1~70행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_input.inc#L1-L70) 전체다. 포함 위치는 연결 파일에서 확인한다.

~~~c
/* A disabled browser axis has no settings in TX1. Give it minimum nonzero
 * wire limits and forbid every nonzero target for that axis at admission. */
static drive_pi_axis_t drive_axis(const track183_plan_t *p, unsigned i)
{
    if (!p->sign[i]) return (drive_pi_axis_t){.launch_pm=1,.cap_pm=1,.ff_auto=true};
    bool custom = p->text[0] == 'W';
    bool automatic = !custom || p->ff_pm[i] == TRK_AUTO;
    return (drive_pi_axis_t){
        .launch_pm=p->launch[i], .cap_pm=p->cap[i],
        .kp_milli=custom ? p->axis_kp[i] : p->kp,
        .ki_milli=custom ? p->axis_ki[i] : p->ki,
        .ff_auto=automatic, .ff_pm=automatic ? 0U : p->ff_pm[i]
    };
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

## [drive_begin_tx.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc)

함수와 상태　`drive_record_locked` · `drive_begin_step_locked`

### [drive_begin_tx.inc 1~11행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L1-L11)

기존 코드　`ee41d8e2`의 [drive_begin_tx.inc 1~3행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L1-L3) · 링크는 당시 기준본을 연다.

~~~c
/* One queued start under s_stm_lock. Only the UART task consumes it.
 * owner and client come from the validated input adapter, never the packet. */
static inline bool drive_queue_begin_locked(drive_owner_t owner, uint32_t client,
~~~

- **역할**　BEGIN을 한 번 보내고 이력을 기록한다.
- **연결**　기존 UART 태스크가 history183_line_locked에 전량 전달된 줄을 넘긴다.
- **변경**　무선 이력에도 원본 CRC와 기준 번호를 함께 둔다. 제어 요청을 무선으로 다시 읽을 때 원래 기준 번호와 CRC로 목표 및 회신을 묶는다.
- **교체 범위**　기준본 1~3행을 [drive_begin_tx.inc 1~11행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L1-L11)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
/* Keep the original CRC and the reserved base together in read-only history. */
static void drive_record_locked(const char *line, size_t len)
{
    char record[LINK44_SIZE + 16];
    int n = snprintf(record,sizeof record,"DV,%" PRIu32 ",%.*s",s_dv1.begin.base,(int)len,line);
    if (n > 0 && (size_t)n < sizeof record) history183_line_locked(record);
}

/* One queued start under s_stm_lock. Only the UART task consumes it.
 * owner and client come from the validated input adapter, never the packet. */
static inline bool drive_queue_begin_locked(drive_owner_t owner, uint32_t client,
~~~

### [drive_begin_tx.inc 106~112행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L106-L112)

기존 코드　`ee41d8e2`의 [drive_begin_tx.inc 98~103행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L98-L103) · 링크는 당시 기준본을 연다.

~~~c
    xSemaphoreGive(s_stm_lock);
    const int written = uart_write_bytes(STM_UART_PORT, line, (size_t)n);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    if (written != n) drive_abort_locked(0, "short_write");
    else if (wifi_control_now() - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS)
        drive_abort_locked(0, "ack_timeout");
~~~

- **역할**　BEGIN을 한 번 보내고 이력을 기록한다.
- **연결**　기존 UART 태스크가 history183_line_locked에 전량 전달된 줄을 넘긴다.
- **변경**　전량 전달된 BEGIN부터 이력에 남긴다. 제어 요청을 무선으로 다시 읽을 때 원래 기준 번호와 CRC로 목표 및 회신을 묶는다.
- **교체 범위**　기준본 98~103행을 [drive_begin_tx.inc 106~112행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L106-L112)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    xSemaphoreGive(s_stm_lock);
    const int written = uart_write_bytes(STM_UART_PORT, line, (size_t)n);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    if (written == n) drive_record_locked(line,(size_t)n-1U);
    if (written != n) drive_abort_locked(0, "short_write");
    else if (wifi_control_now() - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS)
        drive_abort_locked(0, "ack_timeout");
~~~

## [drive_exchange.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc)

함수와 상태　`drive_feedback_line` · `drive_still_locked` · `drive_exchange_locked`

### [drive_exchange.inc 1~127행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L1-L127)

기존에는 이 파일이 없었다.

- **역할**　회신 대조와 목표 갱신, 제어권 반납을 처리한다.
- **연결**　UART 수신과 주기 처리에서 동일한 회신 이력을 보고 다음 요청과 화면 상태를 결정한다.
- **변경**　초기 승인과 주행 중 명령, 정지 표본을 한 순서로 처리하고 지연된 응답의 재사용을 차단한다.
- **교체 범위**　새 파일 [drive_exchange.inc 1~127행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L1-L127) 전체다. 포함 위치는 연결 파일에서 확인한다.

~~~c
/* UART task only. RX has already consumed LF. The match includes both boot
 * numbers, source, session, request number, request CRC and reply order. */
static void drive_feedback_line(const char *line)
{
    char wire[LINK44_SIZE];
    size_t n = strlen(line);
    if (n >= sizeof wire - 1U) return;
    memcpy(wire,line,n);
    wire[n++] = '\n';
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    const uint64_t now = wifi_control_now();
    drive_feedback_history_t *h = &s_dv1.history;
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
    }
    xSemaphoreGive(s_stm_lock);
}

/* The matching STOPPED event and two fresh, unchanged TELs are independent
 * evidence. Neither silence nor elapsed time returns control to another user. */
static void drive_still_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    drive_feedback_t *r = &s_dv1.history.last.report;
    bool estop = r->end_reason == DRIVE_END_ESTOP && !strcmp(t->state,"FAULT") &&
                 (!strcmp(t->reason,"ESTOP_ACTIVE") || !strcmp(t->reason,"ESTOP_LATCHED"));
    if (!t->valid || !t->encoder_valid || t->encoder_arm_valid ||
        t->t_ms - t->encoder_t_ms > 20U || now - t->rx_ms >= WIFI_CONTROL_TEL_MS ||
        t->last_seq != s_dv1.history.last.request_tx ||
        (!estop && strcmp(t->state,"DISARMED")) || !telemetry_is_stopped(t) ||
        t->left_cps || t->right_cps || pair41.restart || pair41.stm != r->session.stm_boot) {
        s_dv1.stream.quiet = 0;
        return;
    }
    if (t->t_ms != s_dv1.stream.tick) {
        bool same = s_dv1.stream.quiet && t->t_ms - s_dv1.stream.tick == 100U &&
            t->left_count == s_dv1.stream.left && t->right_count == s_dv1.stream.right;
        s_dv1.stream.quiet = same ? 2U : 1U;
        s_dv1.stream.first = same ? s_dv1.stream.tick : t->t_ms;
        s_dv1.stream.tick = t->t_ms;
        s_dv1.stream.left = t->left_count;
        s_dv1.stream.right = t->right_count;
    }
    if (s_dv1.stream.quiet == 2U && drive_end_stop_reported(&s_dv1.owner.session,r)) {
        drive_owner_sync(&s_dv1.owner,&s_dv1.history,&s_dv1.begin.session);
        s_dv1.stream.complete = s_dv1.owner.phase == DRIVE_IDLE;
        memset(pv_offers,0,sizeof pv_offers);
    }
}

static void drive_exchange_locked(void)
{
    const uint64_t now = wifi_control_now();
    drive_feedback_history_t *h = &s_dv1.history;
    const drive_begin_t *b = &s_dv1.begin;
    if (s_dv1.owner.phase == DRIVE_IDLE || s_dv1.owner.phase == DRIVE_OPENING ||
        s_dv1.failure) return;
    if (s_dv1.stream.end_at) {
        drive_still_locked(now);
        if (!s_dv1.stream.complete && now - s_dv1.stream.end_at >= 1200U)
            s_dv1.failure = "stop_timeout";
        return;
    }
    if (h->pending.tx && now - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS) {
        if (s_dv1.owner.phase == DRIVE_CLOSING) {
            s_dv1.failure = "end_timeout";
            preview_owner.used = preview_owner.stop_requested = true;
        } else drive_abort_locked(0,"ack_timeout");
        return;
    }
    char line[LINK44_SIZE];
    int n;
    uint32_t previous = h->pending.tx ? h->pending.tx : h->last.request_tx;
    uint32_t index = previous - b->base + 1U;
    if (s_dv1.owner.phase == DRIVE_ACTIVE) {
        if (!dry44_inputs_locked(now) || pair41.queued || pair41.stm != b->session.stm_boot ||
            (s_dv1.stream.armed && strcmp(s_stm_telemetry.state,"ARMED"))) {
            drive_abort_locked(0,"link_inputs");
            return;
        }
        if (!strcmp(s_stm_telemetry.state,"ARMED")) s_dv1.stream.armed = true;
        if (now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS ||
            index >= LINK44_COUNT - 1U) {
            drive_owner_close(&s_dv1.owner);
            s_dv1.stream.release = true;
            s_dv1.stream.queued = false;
        }
    }
    if (s_dv1.stream.release) {
        drive_end_request_t end = {b->session,
            now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS ?
            DRIVE_END_SOURCE_LOST : DRIVE_END_RELEASE};
        n = drive_format_end(line,sizeof line,b,index,&end);
        s_dv1.stream.release = false;
    } else {
        if (s_dv1.owner.phase != DRIVE_ACTIVE || h->pending.tx || !s_dv1.stream.queued) return;
        n = drive_format_next_set(line,sizeof line,b,h,&s_dv1.stream.target,
                                  now - s_dv1.stream.issued + 2U,(uint32_t)now,2U);
        s_dv1.stream.queued = false;
    }
    drive_rx_frame_t frame = n ? drive_check_frame(line,(size_t)n) : (drive_rx_frame_t){0};
    if (frame.kind != DRIVE_RX_SET && frame.kind != DRIVE_RX_END) {
        drive_abort_locked(0,"frame");
        s_dv1.failure = "frame";
        preview_owner.used = preview_owner.stop_requested = true;
        return;
    }
    h->pending = (drive_request_ref_t){previous + 1U,frame.crc};
    s_dv1.sent_at = now;
    xSemaphoreGive(s_stm_lock);
    int written = uart_write_bytes(STM_UART_PORT,line,(size_t)n);
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    if (written == n) drive_record_locked(line,(size_t)n-1U);
    if (written != n) {
        drive_abort_locked(0,"short_write");
        s_dv1.failure = "short_write";
        preview_owner.used = preview_owner.stop_requested = true;
    }
}
~~~

## [drive_view.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_view.inc)

함수와 상태　`drive_view_locked`

### [drive_view.inc 1~43행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_view.inc#L1-L43)

기존에는 이 파일이 없었다.

- **역할**　공통 주행 중 읽을 상태 자료를 만든다.
- **연결**　pv_snapshot이 각 연결용 JSON을 받아 화면 또는 ROS 2 어댑터에 제공한다.
- **변경**　관측자에게 상태를 제공하고 갱신용 표는 현재 소유자에게만 발급한다.
- **교체 범위**　새 파일 [drive_view.inc 1~43행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_view.inc#L1-L43) 전체다. 포함 위치는 연결 파일에서 확인한다.

~~~c
/* One WS status frame for both adapters. Ticket issuance is scoped to the
 * originating connection and begins only after the matched BEGIN ACK. */
static int drive_view_locked(wifi_ws_session_t *s, char *dst, size_t size, uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    const drive_feedback_t *r = &s_dv1.history.last.report;
    const bool fresh = t->valid && now - t->rx_ms < WIFI_CONTROL_TEL_MS;
    const bool complete = s_dv1.stream.complete;
    bool closing = s_dv1.owner.phase == DRIVE_CLOSING;
    bool normal = r->end_reason == DRIVE_END_RELEASE || r->end_reason == DRIVE_END_TIME_LIMIT ||
                  r->end_reason == DRIVE_END_COMPLETE;
    const char *phase = s_dv1.request.client ? "OPENING" :
                        complete ? (normal ? "LINK_OK" : "LINK_ABORTED") :
                        s_dv1.failure ? "LINK_UNCONFIRMED" :
                        closing ? "LINK_STOP" : "LINK";
    uint32_t ticket = 0;
    if (drive_owner_can_set(&s_dv1.owner,s->id,&s_dv1.begin.session) && fresh) {
        for (size_t i=0; i<WS_MAX_CLIENTS; ++i)
            if (s_sessions[i] == s && s->id != preview_owner.closed[i])
                ticket = pv_issue_locked(i,s->id,s_dv1.stream.selection,now);
    }
    const track183_plan_t *p = &s_dv1.stream.plan;
    const bool edit = r->applied_seq && r->applied_seq == s_dv1.stream.seq;
    const drive_speed_target_t goal = s_dv1.stream.target.update.target;
    const char *reason = s_dv1.failure ? s_dv1.failure : drive_feedback_reason_name(r->end_reason);
    int n = snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"tx1\":true,\"dv1\":true,\"drive\":true,\"ticket\":0,\"k44\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"phase\":\"%s\",\"target\":%u,"
        "\"fresh\":%s,\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32
        ",\"rc\":%" PRIi32 ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64
        "\"],\"stm\":%" PRIu32 ",\"control\":%" PRIu32 ",\"source\":\"%s\","
        "\"accepted\":%" PRIu32 ",\"applied\":%" PRIu32 ",\"state\":\"%s\",\"reason\":\"%s\","
        "\"edit\":%s,\"goal\":[%d,%d],\"still\":[%" PRIu32 ",%" PRIu32 "]}",
        s_boot_id,s->id,ticket,s_dv1.stream.client,s_dv1.stream.selection,phase,
        !p->sign[0] ? 2U : !p->sign[1] ? 1U : 0U,
        fresh?"true":"false",t->left_pwm,t->right_pwm,t->left_cps,t->right_cps,
        t->t_ms,t->left_count,t->right_count,s_dv1.begin.session.stm_boot,
        s_dv1.begin.session.session_id,s_dv1.request.owner==DRIVE_OWNER_ROS2?"ros2":"browser",
        r->accepted_seq,r->applied_seq,drive_feedback_state_name(r),reason,
        edit?"true":"false",goal.left_cps,goal.right_cps,s_dv1.stream.first,s_dv1.stream.tick);
    return n > 0 && (size_t)n < size ? n : -1;
}
~~~

## [bench_web.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc)

함수와 상태　`pv_snapshot`

### [bench_web.inc 162~171행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L162-L171)

기존 코드　`ee41d8e2`의 [bench_web.inc 162~167행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L162-L167) · 링크는 당시 기준본을 연다.

~~~c
    return len;
}

/* A queued selection can be revoked before UART sees it, with no stop sent.
 * Keep that outcome separate from an acknowledged stop. */
static int pv_snapshot(wifi_ws_session_t *s, char *dst, size_t size)
~~~

- **역할**　브라우저와 ROS 2 연결의 현재 상태를 만든다.
- **연결**　주기 송신기가 연결별로 호출해 최신 센서·세션 정보를 받는다.
- **변경**　공통 상태 응답을 만드는 함수를 연결한다. 시작 전에는 새 형식 지원 여부를 알리고 운전 중에는 해당 세션의 회신을 표시한다.
- **교체 범위**　기준본 162~167행을 [bench_web.inc 162~171행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L162-L171)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    return len;
}

#if TMR_TRACK183_ENABLED
#include "drive_view.inc"
#endif

/* A queued selection can be revoked before UART sees it, with no stop sent.
 * Keep that outcome separate from an acknowledged stop. */
static int pv_snapshot(wifi_ws_session_t *s, char *dst, size_t size)
~~~

### [bench_web.inc 173~186행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L173-L186)

기존 코드　`ee41d8e2`의 [bench_web.inc 169~174행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L169-L174) · 링크는 당시 기준본을 연다.

~~~c
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    const uint64_t now=wifi_control_now();
    const stm_telemetry_t *t=&s_stm_telemetry;
    const bool fresh=t->valid && now>=t->rx_ms && now-t->rx_ms<WIFI_CONTROL_TEL_MS;
    const bool ready=!TMR_C41_SENSOR_ONLY && fresh && t->encoder_valid &&
                     telemetry_is_stopped(t) && !strcmp(t->state,"DISARMED");
~~~

- **역할**　브라우저와 ROS 2 연결의 현재 상태를 만든다.
- **연결**　주기 송신기가 연결별로 호출해 최신 센서·세션 정보를 받는다.
- **변경**　세션이 있고 본인이 조회하는 경우를 확인한다. 시작 전에는 새 형식 지원 여부를 알리고 운전 중에는 해당 세션의 회신을 표시한다.
- **교체 범위**　기준본 169~174행을 [bench_web.inc 173~186행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L173-L186)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    const uint64_t now=wifi_control_now();
    const stm_telemetry_t *t=&s_stm_telemetry;
#if TMR_TRACK183_ENABLED
    if (s_dv1.stream.client && (s->id == s_dv1.stream.client ||
        s_dv1.request.client || s_dv1.owner.phase != DRIVE_IDLE)) {
        int n = drive_view_locked(s,dst,size,now);
        xSemaphoreGive(s_stm_lock);
        return n;
    }
#endif
    const bool fresh=t->valid && now>=t->rx_ms && now-t->rx_ms<WIFI_CONTROL_TEL_MS;
    const bool ready=!TMR_C41_SENSOR_ONLY && fresh && t->encoder_valid &&
                     telemetry_is_stopped(t) && !strcmp(t->state,"DISARMED");
~~~

### [bench_web.inc 252~266행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L252-L266)

기존 코드　`ee41d8e2`의 [bench_web.inc 240~245행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L240-L245) · 링크는 당시 기준본을 연다.

~~~c
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
        t->left_pwm,t->right_pwm,t->left_cps,t->right_cps);
    if ((dry || k44 || wait44) && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
~~~

- **역할**　브라우저와 ROS 2 연결의 현재 상태를 만든다.
- **연결**　주기 송신기가 연결별로 호출해 최신 센서·세션 정보를 받는다.
- **변경**　일반 준비 화면에 DV1 지원 여부를 추가할 조건을 본다. 시작 전에는 새 형식 지원 여부를 알리고 운전 중에는 해당 세션의 회신을 표시한다.
- **교체 범위**　기준본 240~245행을 [bench_web.inc 252~266행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L252-L266)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
        t->left_pwm,t->right_pwm,t->left_cps,t->right_cps);
#if TMR_TRACK183_ENABLED
    if (!dry && (k44 || wait44) && len > 0 && (size_t)len < size) {
        size_t space = size - (size_t)len + 1;
        int n = snprintf(dst + len - 1, space, ",\"dv1\":%s,\"stm\":%" PRIu32 "}",
                         s_dv1.peer_boot && s_dv1.peer_boot == pair41.stm ? "true" : "false",pair41.stm);
        if (n <= 0 || (size_t)n >= space) len = -1;
        else len += n - 1;
    }
#endif
    if ((dry || k44 || wait44) && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
~~~

## [wifi_link_main.c](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c)

함수와 상태　`wifi_ws_session_t` · `ws_receive_from` · `server_start` · `preview_step` · `pair41_accept` · `stm_uart_handle_line` · `stm_uart_handle_byte`

### [wifi_link_main.c 439~448행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L439-L448)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 439~444행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L439-L444) · 링크는 당시 기준본을 연다.

~~~c
    uint64_t last_accepted_ms;
    uint64_t last_cmd_ms;
    bool have_cmd;
    wifi_control_ticket_t ticket;
} wifi_ws_session_t;

~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　소켓이 ROS 전용 주소로 들어왔는지 보관한다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 439~444행을 [wifi_link_main.c 439~448행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L439-L448)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    uint64_t last_accepted_ms;
    uint64_t last_cmd_ms;
    bool have_cmd;
#if TMR_TRACK183_ENABLED
    bool ros;
    uint64_t issued;
#endif
    wifi_control_ticket_t ticket;
} wifi_ws_session_t;

~~~

### [wifi_link_main.c 725~733행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L725-L733)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 721~728행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L721-L728) · 링크는 당시 기준본을 연다.

~~~c
    return result;
}

static esp_err_t ws_receive(httpd_req_t *req)
{
    httpd_ws_frame_t frame = {0};
    esp_err_t result = httpd_ws_recv_frame(req, &frame, 0);
    if (result != ESP_OK) return result;
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　두 주소가 같은 수신 코드를 쓰되 출처를 별도 인자로 받는다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 721~728행을 [wifi_link_main.c 725~733행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L725-L733)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    return result;
}

static esp_err_t ws_receive_from(httpd_req_t *req, bool ros)
{
    (void)ros;
    httpd_ws_frame_t frame = {0};
    esp_err_t result = httpd_ws_recv_frame(req, &frame, 0);
    if (result != ESP_OK) return result;
~~~

### [wifi_link_main.c 743~759행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L743-L759)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 738~748행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L738-L748) · 링크는 당시 기준본을 연다.

~~~c
    if (pong) return ESP_OK;
    wifi_ws_session_t *session = wifi_ws_session_get(req);
    if (session == NULL) return ESP_FAIL;
    /* HELLO only registers the live connection. It never queues a UART command. */
    if (frame.len == 5U && memcmp(payload, "HELLO", 5U) == 0) return ESP_OK;
#if TMR_ESP_DUTY_BENCH_ENABLED
    if (frame.len >= 3U && memcmp(payload, "BV,", 3U) == 0)
        return pv_receive(req, session, payload, frame.len);
#endif
    wifi_command_request_t request = {0};
    if (!wifi_command_parse((const char *)payload, frame.len, &request)) {
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　본문을 해석하기 전에 연결 경로를 소켓에 기록한다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 738~748행을 [wifi_link_main.c 743~759행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L743-L759)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    if (pong) return ESP_OK;
    wifi_ws_session_t *session = wifi_ws_session_get(req);
    if (session == NULL) return ESP_FAIL;
#if TMR_TRACK183_ENABLED
    session->ros = ros;
#endif
    /* HELLO only registers the live connection. It never queues a UART command. */
    if (frame.len == 5U && memcmp(payload, "HELLO", 5U) == 0) return ESP_OK;
#if TMR_ESP_DUTY_BENCH_ENABLED
    if (frame.len >= 3U && memcmp(payload, "BV,", 3U) == 0)
        return pv_receive(req, session, payload, frame.len);
#endif
#if TMR_TRACK183_ENABLED
    if (ros) return ESP_FAIL;
#endif
    wifi_command_request_t request = {0};
    if (!wifi_command_parse((const char *)payload, frame.len, &request)) {
~~~

### [wifi_link_main.c 803~813행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L803-L813)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 792~797행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L792-L797) · 링크는 당시 기준본을 연다.

~~~c
    if (result != ESP_OK) wifi_control_closed(session->id);
    return result;
}

/* HTTP 태스크에서만 실행: 결과를 요청했던 연결 하나에 전달한다. */
static void ws_command_results(httpd_handle_t server)
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　기존 주소는 브라우저 입력으로 보낸다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 792~797행을 [wifi_link_main.c 803~813행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L803-L813)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    if (result != ESP_OK) wifi_control_closed(session->id);
    return result;
}

static esp_err_t ws_receive(httpd_req_t *req) { return ws_receive_from(req, false); }
#if TMR_TRACK183_ENABLED
static esp_err_t ws_ros_receive(httpd_req_t *req) { return ws_receive_from(req, true); }
#endif

/* HTTP 태스크에서만 실행: 결과를 요청했던 연결 하나에 전달한다. */
static void ws_command_results(httpd_handle_t server)
~~~

### [wifi_link_main.c 963~972행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L963-L972)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 947~952행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L947-L952) · 링크는 당시 기준본을 연다.

~~~c
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &page_uri));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &status_uri));
#if TMR_TRACK183_ENABLED
    const httpd_uri_t history_uri = {
        .uri = "/api/track183", .method = HTTP_GET, .handler = history183_get
    };
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　ROS 전용 주소를 위한 등록 구조체다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 947~952행을 [wifi_link_main.c 963~972행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L963-L972)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &page_uri));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &status_uri));
#if TMR_TRACK183_ENABLED
    const httpd_uri_t ros_uri = {
        .uri = "/ws/ros2", .method = HTTP_GET, .handler = ws_ros_receive, .is_websocket = true
    };
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &ros_uri));
    const httpd_uri_t history_uri = {
        .uri = "/api/track183", .method = HTTP_GET, .handler = history183_get
    };
~~~

### [wifi_link_main.c 2434~2440행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2434-L2440)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 2414~2419행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2414-L2419) · 링크는 당시 기준본을 연다.

~~~c
#include "bench/link44.inc"
#if TMR_TRACK183_ENABLED
#include "bench/drive_begin_tx.inc"
#endif

static void preview_tel_locked(const stm_telemetry_t *tel)
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　UART 송수신과 정지 확인 구현을 포함한다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 2414~2419행을 [wifi_link_main.c 2434~2440행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2434-L2440)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
#include "bench/link44.inc"
#if TMR_TRACK183_ENABLED
#include "bench/drive_begin_tx.inc"
#include "bench/drive_exchange.inc"
#endif

static void preview_tel_locked(const stm_telemetry_t *tel)
~~~

### [wifi_link_main.c 2526~2532행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2526-L2532)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 2505~2510행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2505-L2510) · 링크는 당시 기준본을 연다.

~~~c
    }
#if TMR_TRACK183_ENABLED
    drive_begin_step_locked();
#endif
    if (preview_owner.dry44) {
        link44_step_locked();
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　기존 UART 주기에서 SET과 END를 처리한다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 2505~2510행을 [wifi_link_main.c 2526~2532행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2526-L2532)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    }
#if TMR_TRACK183_ENABLED
    drive_begin_step_locked();
    drive_exchange_locked();
#endif
    if (preview_owner.dry44) {
        link44_step_locked();
~~~

### [wifi_link_main.c 2558~2569행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2558-L2569)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 2536~2542행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2536-L2542) · 링크는 당시 기준본을 연다.

~~~c
static void pair41_accept(const char *line)
{
    sensor41_t in;
    bool ok = sensor41_read(line, strlen(line), 'S', &in);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    uint64_t now = wifi_control_now();
    const stm_telemetry_t *t = &s_stm_telemetry;
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　수신한 S41 전체 길이를 구한다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 2536~2542행을 [wifi_link_main.c 2558~2569행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2558-L2569)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
static void pair41_accept(const char *line)
{
    sensor41_t in;
    size_t length = strlen(line);
#if TMR_TRACK183_ENABLED
    const bool capable = length == SENSOR41_LEN + 4U && !strcmp(line + SENSOR41_LEN, ",DV1");
    if (capable) length = SENSOR41_LEN;
#endif
    bool ok = sensor41_read(line, length, 'S', &in);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    uint64_t now = wifi_control_now();
    const stm_telemetry_t *t = &s_stm_telemetry;
~~~

### [wifi_link_main.c 2590~2598행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2590-L2598)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 2563~2568행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2563-L2568) · 링크는 당시 기준본을 연다.

~~~c
        sel67.next = ok ? in.round : 0U;
        sel67.pair = reason ? reason : (ok && in.esp ? "MATCH" : "CHECK");
    }
#endif
    if (reason) {
        pair41_drop_locked(reason);
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　모든 대조에 성공하고 지원 표기도 있을 때만 기동 번호를 기억한다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 2563~2568행을 [wifi_link_main.c 2590~2598행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2590-L2598)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
        sel67.next = ok ? in.round : 0U;
        sel67.pair = reason ? reason : (ok && in.esp ? "MATCH" : "CHECK");
    }
#endif
#if TMR_TRACK183_ENABLED
    s_dv1.peer_boot = !reason && capable ? in.stm : 0;
#endif
    if (reason) {
        pair41_drop_locked(reason);
~~~

### [wifi_link_main.c 2642~2651행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2642-L2651)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 2612~2617행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2612-L2617) · 링크는 당시 기준본을 연다.

~~~c
static void stm_uart_handle_line(const char *line)
{
#if TMR_TRACK183_ENABLED
    if (!strncmp(line, "D183,", 5U) || !strncmp(line, "R183,", 5U)) {
        history183_diag(line);
        return;
~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　DV1 응답의 고유 접두어를 확인한다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 2612~2617행을 [wifi_link_main.c 2642~2651행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2642-L2651)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
static void stm_uart_handle_line(const char *line)
{
#if TMR_TRACK183_ENABLED
    if (!strncmp(line, "FEEDBACK,DV1,", 13)) {
        drive_feedback_line(line);
        return;
    }
    if (!strncmp(line, "D183,", 5U) || !strncmp(line, "R183,", 5U)) {
        history183_diag(line);
        return;
~~~

### [wifi_link_main.c 2755~2771행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2755-L2771)

기존 코드　`ee41d8e2`의 [wifi_link_main.c 2721~2733행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2721-L2733) · 링크는 당시 기준본을 연다.

~~~c

        /* CRLF 형식이면 마지막 CR을 제거한다. */
        if (s_stm_rx_length > 0U &&
            s_stm_rx_line[s_stm_rx_length - 1U] == '\r') {
            --s_stm_rx_length;
        }

        s_stm_rx_line[s_stm_rx_length] = '\0';

        if (s_stm_rx_length > 0U) {
            stm_uart_handle_line(s_stm_rx_line);
        }

~~~

- **역할**　소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다.
- **연결**　HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.
- **변경**　보통의 CRLF 처리 조건을 시작한다. 주소와 지원 여부를 명시하고 DV1 원문이 변형된 상태로 수신 검사에 들어가는 일을 막는다.
- **교체 범위**　기준본 2721~2733행을 [wifi_link_main.c 2755~2771행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2755-L2771)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c

        /* CRLF 형식이면 마지막 CR을 제거한다. */
        if (s_stm_rx_length > 0U &&
            s_stm_rx_line[s_stm_rx_length - 1U] == '\r'
#if TMR_TRACK183_ENABLED
            && (s_stm_rx_length < 13U || memcmp(s_stm_rx_line,"FEEDBACK,DV1,",13))
#endif
            ) {
            --s_stm_rx_length;
        }

        s_stm_rx_line[s_stm_rx_length] = '\0';

        if (s_stm_rx_length > 0U && !memchr(s_stm_rx_line, 0, s_stm_rx_length)) {
            stm_uart_handle_line(s_stm_rx_line);
        }

~~~

## [uart_mvp_protocol.c](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)

함수와 상태　`pair41_offer` · `handle_line` · `uart_mvp_init` · `process_rx`

### [uart_mvp_protocol.c 393~404행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L393-L404)

기존 코드　`ee41d8e2`의 [uart_mvp_protocol.c 393~398행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L393-L398) · 링크는 당시 기준본을 연다.

~~~c
    if (m->esp && now - pair41.confirmed_ms >= SENSOR41_EXPIRY) pair41_clear();
    m->ms = now;
    int length = sensor41_write(out, size, 'S', *m);
    pair41.sent = pair41.pending = length > 0;
    return (uint16_t)length;
}
~~~

- **역할**　STM32의 UART 수신과 센서 회차 알림을 맡는다.
- **연결**　센서 송신에서 지원을 표시하고 입력 한 줄을 DV1 또는 기존 처리기로 보낸다.
- **변경**　S41 전송에 성공했고 확장 공간이 있는지 확인한다. 부팅한 보드가 새 형식을 지원하는지 구별하고 서로 다른 명령을 한 세션에 섞지 않는다.
- **교체 범위**　기준본 393~398행을 [uart_mvp_protocol.c 393~404행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L393-L404)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    if (m->esp && now - pair41.confirmed_ms >= SENSOR41_EXPIRY) pair41_clear();
    m->ms = now;
    int length = sensor41_write(out, size, 'S', *m);
#if TMR_TRACK183_ENABLED
    if (length > 0 && size >= SENSOR41_LEN + 6U) {
        memcpy(out + SENSOR41_LEN, ",DV1\n", 6);
        length += 4;
    }
#endif
    pair41.sent = pair41.pending = length > 0;
    return (uint16_t)length;
}
~~~

### [uart_mvp_protocol.c 2363~2377행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2363-L2377)

기존 코드　`ee41d8e2`의 [uart_mvp_protocol.c 2357~2362행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2357-L2362) · 링크는 당시 기준본을 연다.

~~~c
#if TMR_K1_RUNTIME_ENABLED
#if TMR_SENSOR_LINK_BENCH_ENABLED
    const char *comma = memchr(line, ',', line_len);
    if (comma && (size_t)(comma - line) <= LINK44_ACTION_MAX &&
        line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, "," TMR_EXCHANGE ",", 5)) {
        link44_request(line, line_len, HAL_GetTick());
~~~

- **역할**　STM32의 UART 수신과 센서 회차 알림을 맡는다.
- **연결**　센서 송신에서 지원을 표시하고 입력 한 줄을 DV1 또는 기존 처리기로 보낸다.
- **변경**　첫 쉼표 이후의 DV1 식별자를 길이와 함께 확인한다. 부팅한 보드가 새 형식을 지원하는지 구별하고 서로 다른 명령을 한 세션에 섞지 않는다.
- **교체 범위**　기준본 2357~2362행을 [uart_mvp_protocol.c 2363~2377행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2363-L2377)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
#if TMR_K1_RUNTIME_ENABLED
#if TMR_SENSOR_LINK_BENCH_ENABLED
    const char *comma = memchr(line, ',', line_len);
#if TMR_TRACK183_ENABLED
    if (comma && line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, ",DV1,", 5)) {
        dv_line(line, line_len);
        return;
    }
    if (dv.active) link44_end();
    if (dv.ending && comma && line_len - (size_t)(comma - line) >= 5U &&
        !memcmp(comma, "," TMR_EXCHANGE ",", 5)) return;
#endif
    if (comma && (size_t)(comma - line) <= LINK44_ACTION_MAX &&
        line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, "," TMR_EXCHANGE ",", 5)) {
        link44_request(line, line_len, HAL_GetTick());
~~~

### [uart_mvp_protocol.c 2463~2471행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2463-L2471)

기존 코드　`ee41d8e2`의 [uart_mvp_protocol.c 2448~2453행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2448-L2453) · 링크는 당시 기준본을 연다.

~~~c
#endif
#if TMR_SENSOR_LINK_BENCH_ENABLED
    memset(&dry44, 0, sizeof dry44);
#endif
    s_tx_k1_len = 0U;
#endif
~~~

- **역할**　STM32의 UART 수신과 센서 회차 알림을 맡는다.
- **연결**　센서 송신에서 지원을 표시하고 입력 한 줄을 DV1 또는 기존 처리기로 보낸다.
- **변경**　UART 초기화 시 이전 회신과 기동 정보를 비운다. 부팅한 보드가 새 형식을 지원하는지 구별하고 서로 다른 명령을 한 세션에 섞지 않는다.
- **교체 범위**　기준본 2448~2453행을 [uart_mvp_protocol.c 2463~2471행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2463-L2471)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
#endif
#if TMR_SENSOR_LINK_BENCH_ENABLED
    memset(&dry44, 0, sizeof dry44);
#if TMR_TRACK183_ENABLED
    memset(&dv, 0, sizeof dv);
#endif
#endif
    s_tx_k1_len = 0U;
#endif
~~~

### [uart_mvp_protocol.c 2690~2701행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2690-L2701)

기존 코드　`ee41d8e2`의 [uart_mvp_protocol.c 2672~2678행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2672-L2678) · 링크는 당시 기준본을 연다.

~~~c
        }

        if(byte == '\n'){
            if(s_line_len > 0u && s_line[s_line_len - 1u] == '\r'){
                s_line_len--;
            }
            if(s_line_len > UART_FRAME_MAX_LEN){
~~~

- **역할**　STM32의 UART 수신과 센서 회차 알림을 맡는다.
- **연결**　센서 송신에서 지원을 표시하고 입력 한 줄을 DV1 또는 기존 처리기로 보낸다.
- **변경**　줄 끝의 CR 여부를 판정한다. 부팅한 보드가 새 형식을 지원하는지 구별하고 서로 다른 명령을 한 세션에 섞지 않는다.
- **교체 범위**　기준본 2672~2678행을 [uart_mvp_protocol.c 2690~2701행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2690-L2701)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
        }

        if(byte == '\n'){
            if(s_line_len > 0u && s_line[s_line_len - 1u] == '\r'
#if TMR_TRACK183_ENABLED
                && (s_line_len < 8U || ((s_line_len < 10U || memcmp(s_line,"BEGIN,DV1,",10)) &&
                    memcmp(s_line,"SET,DV1,",8) && memcmp(s_line,"END,DV1,",8)))
#endif
            ){
                s_line_len--;
            }
            if(s_line_len > UART_FRAME_MAX_LEN){
~~~

## [drive_runtime.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc)

함수와 상태　`dv_open` · `dv_set` · `dv_line` · `dv_ready` · `dv_applied` · `dv_off` · `dv_observe_stop`

### [drive_runtime.inc 1~305행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L1-L305)

기존에는 이 파일이 없었다.

- **역할**　한 세션의 기한, 속도 쌍, 정지와 회신을 관리한다.
- **연결**　handle_line이 받은 명령을 검사하고 air48_start와 link44_poll이 기존 PI, 출력과 회신을 처리한다.
- **변경**　BEGIN에서 설정을 고정하고 SET에서 양쪽 목표만 바꾼다. 출력 차단과 정지 증거를 분리한다.
- **교체 범위**　새 파일 [drive_runtime.inc 1~305행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L1-L305) 전체다. 포함 위치는 연결 파일에서 확인한다.

~~~c
/* DV1 runs only in the UART task. It borrows the TRK183 guard, encoder
 * observer, PI and final output writer. No parser writes nonzero PWM. */
#include "../../../shared/drive_begin_rx.h"
#include "../../../shared/drive_end_rx.h"
#include "../../../shared/drive_set_timing.h"

static struct {
    bool active, ending, started, changing, event, queued_ack;
    drive_begin_t begin;
    drive_feedback_frame_t ack, reply;
    drive_speed_target_t target;
    uint32_t budget, ack_ms, first_on, selected, sampled, idle_since;
    int64_t left, right;
    unsigned quiet;
} dv;

static const char *dv_deadline(uint32_t now)
{
    if (!dv.active) return NULL;
    if (now - dry44.stamp >= dv.budget) return "target_expired";
    unsigned limit = dv.begin.config.time_limit_s;
    if (dv.started && limit && now - dv.first_on >= 1000U * limit) return "time";
    return NULL;
}

/* Prioritize A over E. An event can be coalesced into a later ACK. */
static void dv_publish(void)
{
    if (!dv.event || dry44.pending) return;
    drive_feedback_frame_t *f = &dv.reply;
    ++f->reply_seq;
    int n = drive_format_feedback(dry44.reply, sizeof dry44.reply, &dv.begin, f);
    dv.event = false;
    if (!n) {
        if (dv.active) air48_trip("dv_format");
        return;
    }
    if (f->kind == 'A') {
        dv.ack = *f;
        dv.ack_ms = HAL_GetTick();
    }
    dv.queued_ack = f->kind == 'A';
    dry44.pending = (uint16_t)n;
}

static void dv_ack(uint32_t tx, uint16_t crc)
{
    dv.reply.kind = 'A';
    dv.reply.request_tx = tx;
    dv.reply.request_crc = crc;
    dv.event = true;
    dv_publish();
}

static void dv_event(drive_reply_state_t state)
{
    dv.reply.kind = 'E';
    dv.reply.report.state = state;
    dv.event = true;
}

static void dv_reset_still(uint32_t now)
{
    dv.idle_since = now;
    dv.sampled = air48.left_ms;
    dv.left = s_encoder_sample.left_count;
    dv.right = s_encoder_sample.right_count;
    dv.quiet = 0;
}

/* Called by every trip path after stopping both channels. Never erase
 * accepted/applied numbers on cancellation or a failed output write. */
static void dv_off(const char *why)
{
    if (!dv.active) return;
    dv.active = false;
    dv.ending = true;
    g179.pending = false;
    trk.integral[0] = trk.integral[1] = 0;
    dv.target = (drive_speed_target_t){0};
    drive_feedback_t *r = &dv.reply.report;
    if (!r->end_reason) {
        r->end_reason = !strcmp(why,"time") ? DRIVE_END_TIME_LIMIT :
            !strcmp(why,"target_expired") ? DRIVE_END_TARGET_EXPIRED :
            !strcmp(why,"estop") ? DRIVE_END_ESTOP :
            !strcmp(why,"lease") ? DRIVE_END_UART_TIMEOUT : DRIVE_END_FAULT;
    }
    /* Only report a sequence actually seen. Keep base+4095 for DISARM. */
    dry44.last_seq = s_last_seq;
    dv_reset_still(air48.end_ms);
    dv_event(DRIVE_REPLY_OUTPUT_OFF);
}

/* Two different complete 100 ms speed windows, with no count drift. */
static void dv_observe_stop(uint32_t now)
{
    if (!dv.ending && !(dv.active && dv.changing)) return;
    const encoder_sample_t e = s_encoder_sample;
    if (!e.valid || e.sample_ms != air48.sample || now - e.sample_ms > 20U ||
        air48.left_ms != air48.right_ms || !air48_pwm(0,0) ||
        e.left_count != dv.left || e.right_count != dv.right ||
        s_left_cps || s_right_cps) {
        dv_reset_still(now);
        return;
    }
    uint32_t elapsed = air48.left_ms - dv.sampled;
    if (!elapsed) return;
    if (elapsed < 100U || elapsed > 120U || e.sample_ms - air48.left_ms >= 100U) {
        dv_reset_still(now);
        return;
    }
    dv.sampled = air48.left_ms;
    if (dv.quiet < 2U) ++dv.quiet;
    if (dv.quiet < 2U || now - dv.idle_since < 100U || dv.event) return;
    if (dv.ending) {
        dv.ending = false;
        dv_event(DRIVE_REPLY_STOPPED);
    } else if (!dv.target.left_cps && !dv.target.right_cps &&
               dv.reply.report.state != DRIVE_REPLY_STOPPED) {
        dv_event(DRIVE_REPLY_STOPPED);
    }
}

static void dv_configure(const drive_start_config_t *cfg, char surface)
{
    memset(&trk, 0, sizeof trk);
    trk.configured = true;
    track183_plan_t *p = &trk.plan;
    p->text[0] = 'W';
    p->text[1] = surface;
    p->mode = 'I';
    p->boost_ms = cfg->boost_ms;
    p->i_minus_pm = cfg->auto_i_limits ? TRK_AUTO : cfg->i_minus_pm;
    p->i_plus_pm = cfg->auto_i_limits ? TRK_AUTO : cfg->i_plus_pm;
    for (unsigned i=0; i<2; ++i) {
        const drive_pi_axis_t *a = i ? &cfg->right : &cfg->left;
        p->launch[i] = a->launch_pm;
        p->cap[i] = a->cap_pm;
        p->axis_kp[i] = a->kp_milli;
        p->axis_ki[i] = a->ki_milli;
        p->ff_pm[i] = a->ff_auto ? TRK_AUTO : a->ff_pm;
    }
}

static void dv_open(const drive_rx_begin_t *rx, uint32_t now)
{
    const drive_begin_t *b = &rx->begin;
    const sensor41_t *m = &pair41.msg;
    if (dry44.active || dry44.pending || dv.ending || pair41.pending ||
        air48.log_pending || !m->round || b->offer != m->round ||
        b->session.stm_boot != m->stm || b->session.esp_boot != m->esp ||
        b->base <= s_last_seq || b->offer <= dry44.last_offer ||
        b->session.session_id <= dv.begin.session.session_id ||
        (dry44.bound_esp && (dry44.bound_esp != m->esp || s_last_seq != dry44.last_seq)) ||
        air48_guard(&now, false) || now - m->ms >= SENSOR41_WAIT) return;

    memset(&dv, 0, sizeof dv);
    dv.active = true;
    dv.begin = *b;
    dv.reply.report.session = b->session;
    dv.budget = DRIVE_TARGET_VALID_MS;
    dv_configure(&b->config, b->surface);
    dry44.id = (link44_id_t){.esp=m->esp, .stm=m->stm, .session=b->session.session_id,
                              .base=b->base, .offer=m->round};
    dry44.bound_esp = m->esp;
    dry44.last_seq = b->base + LINK44_SPAN - 1U;
    dry44.last_offer = b->offer;
    dry44.errors = s_error_count;
    dry44.drops = ring_buffer_dropped(&s_rx_rb);
    dry44.left = s_encoder_sample.left_count;
    dry44.right = s_encoder_sample.right_count;
    memset(&g179, 0, sizeof g179);
    motor_output_stop_all();
    s_cmd_timeout_ms = LINK44_LEASE;
    s_state = ROBOT_ARMED;
    s_reason = ROBOT_REASON_NONE;
    s_encoder_arm_valid = true;
    s_encoder_arm_seq = b->base + 1U;
    s_last_seq = b->base;
    s_has_accepted_cmd = true;
    s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    air48.on = air48.off = 0;
    air48.last_sample = s_encoder_sample.sample_ms;
    air48.phase = A48_ARM;
    air48.since = air48.poll = dry44.stamp = now;
    dry44.active = true;
    dv_ack(b->base, rx->crc);
}

static int dv_sign(int v) { return (v > 0) - (v < 0); }

/* Reversals and starting a previously idle axis require a zero-output
 * interval. A single-axis zero can drop just that channel immediately. */
static void dv_set(const drive_rx_set_t *s, uint32_t now)
{
    const char *fault = air48_guard(&now, false);
    if (fault) { air48_trip(fault); return; }
    uint32_t left = drive_remaining_ms(dv.budget, now - dry44.stamp);
    drive_set_check_t check = drive_check_received_set(&dv.begin, &dv.ack, left, s,
        (uint64_t)(now - dv.ack_ms) + 2U);
    if (check.action == DRIVE_SET_EXPIRED) { air48_trip("target_expired"); return; }
    if (check.action != DRIVE_SET_ACCEPT || (dry44.pending && dv.queued_ack)) return;
    /* An unsent E may yield to A. Its applied number survives in the new A. */
    dry44.pending = 0;
    dv.budget = check.remaining_ms;
    dry44.stamp = s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    s_last_seq = s->tx;
    dv.target = s->command.update.target;
    drive_feedback_t *r = &dv.reply.report;
    r->accepted_seq = s->command.update.target_seq;
    r->state = DRIVE_REPLY_ACCEPTED;
    int v[] = {dv.target.left_cps, dv.target.right_cps};
    bool zero = !v[0] && !v[1];
    bool change = zero;
    for (unsigned i=0; i<2; ++i)
        if (v[i] && dv_sign(v[i]) != trk.plan.sign[i]) change = true;
    if (change && !dv.changing) {
        motor_output_stop_all();
        air48.on = air48.off = 0;
        dv.changing = true;
        dv_reset_still(now);
        memset(&g179, 0, sizeof g179);
        trk.tracking = false;
        trk.integral[0] = trk.integral[1] = 0;
        if (air48.phase != A48_ARM) air48.phase = A48_ZERO;
    }
    if (zero) {
        r->applied_seq = r->accepted_seq;
        r->state = dv.quiet >= 2U ? DRIVE_REPLY_STOPPED : DRIVE_REPLY_OUTPUT_OFF;
    } else if (!dv.changing) {
        for (unsigned i=0; i<2; ++i) {
            trk.plan.goal[i] = trk_abs(v[i]);
            if (v[i] || !trk.plan.sign[i]) continue;
            trk.plan.sign[i] = 0;
            trk.integral[i] = 0;
            if (air48.phase == A48_RUN) {
                /* Discard an uncommitted pair. Drop this channel at the next
                 * guarded write without changing the other channel's DIR. */
                if (!g179.pending) {
                    g179.pending = true;
                    g179.pending_ms = now;
                }
                g179.axis[i].next = 0;
                g179.axis[1U-i].next = g179.axis[1U-i].applied;
                dv.selected = 0;
            }
        }
    }
    dv_ack(s->tx, s->crc);
}

/* Only select a target with a current arm-tagged sample. Reset the position
 * origin after coast, before asking the existing writer to settle the pins. */
static void dv_ready(uint32_t now)
{
    if (!dv.active || !dv.changing || dv.quiet < 2U ||
        (!dv.target.left_cps && !dv.target.right_cps) ||
        !s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) return;
    int v[] = {dv.target.left_cps, dv.target.right_cps};
    for (unsigned i=0; i<2; ++i) {
        trk.plan.sign[i] = dv_sign(v[i]);
        trk.plan.goal[i] = trk_abs(v[i]);
        dry44.id.tag[6+i] = v[i] < 0 ? 'R' : 'F';
    }
    if (trk_write(0,0) != HAL_OK || !air48_pwm(0,0)) { air48_trip("dv_zero"); return; }
    dv.changing = false;
    dry44.left = s_encoder_sample.left_count;
    dry44.right = s_encoder_sample.right_count;
    memset(&g179, 0, sizeof g179);
    air48.phase = A48_REST;
    air48.since = now;
}

static void dv_applied(uint32_t seq)
{
    if (!dv.active || !seq || seq <= dv.reply.report.applied_seq) return;
    dv.reply.report.applied_seq = seq;
    dv_event(seq == dv.reply.report.accepted_seq ? DRIVE_REPLY_APPLIED : DRIVE_REPLY_ACCEPTED);
}

static void dv_line(const char *line, size_t len)
{
    if (len + 1U >= LINK44_SIZE) return;
    char wire[LINK44_SIZE];
    memcpy(wire,line,len);
    wire[len++] = '\n';
    uint32_t now = HAL_GetTick();
    if (!dv.active) {
        drive_rx_begin_t b;
        if (drive_decode_begin(wire,len,&b)) dv_open(&b,now);
        return;
    }
    drive_rx_end_t end;
    if (drive_decode_end(wire,len,&end) &&
        drive_session_matches(&dv.begin.session,&end.request.session) &&
        end.tx > s_last_seq && end.tx - dv.begin.base < LINK44_COUNT) {
        s_last_seq = end.tx;
        dv.reply.report.end_reason = end.request.reason;
        air48_trip("dv_end");
        dv_ack(end.tx,end.crc);
        return;
    }
    drive_rx_set_t s;
    if (drive_decode_set(wire,len,&s)) dv_set(&s,now);
}
~~~

## [air48.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc)

함수와 상태　`air48_trip` · `air48_input_fault` · `air48_guard` · `link44_poll` · `pivot_start_ready` · `air48_start`

### [air48.inc 23~33행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L23-L33)

기존 코드　`ee41d8e2`의 [air48.inc 23~28행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L23-L28) · 링크는 당시 기준본을 연다.

~~~c
} air48;
#if TMR_AXIS_CONTROL_ENABLED
#include "ground179.inc"
#endif

void air48_encoder_time(uint32_t ms, uint32_t left_ms, uint32_t right_ms)
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　보호 함수가 뒤에 정의되어도 새 구현에서 호출할 수 있게 한다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 23~28행을 [air48.inc 23~33행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L23-L33)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
} air48;
#if TMR_AXIS_CONTROL_ENABLED
#include "ground179.inc"
#endif

#if TMR_TRACK183_ENABLED
static const char *air48_guard(uint32_t *clock, bool tx_only);
#include "drive_runtime.inc"
#endif

void air48_encoder_time(uint32_t ms, uint32_t left_ms, uint32_t right_ms)
~~~

### [air48.inc 64~70행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L64-L70)

기존 코드　`ee41d8e2`의 [air48.inc 59~64행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L59-L64) · 링크는 당시 기준본을 연다.

~~~c
    }
    pair41_clear();
#if TMR_TRACK183_ENABLED
    /* Capture after the outputs are off, independently of the USB log reader. */
    track183_queue_end(trk_log);
#endif
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　실제 출력 차단 후 세션을 종료 관측으로 보낸다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 59~64행을 [air48.inc 64~70행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L64-L70)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    }
    pair41_clear();
#if TMR_TRACK183_ENABLED
    dv_off(reason);
    /* Capture after the outputs are off, independently of the USB log reader. */
    track183_queue_end(trk_log);
#endif
~~~

### [air48.inc 143~152행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L143-L152)

기존 코드　`ee41d8e2`의 [air48.inc 137~142행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L137-L142) · 링크는 당시 기준본을 연다.

~~~c
    if (!link_synced || s_tx_fault || s_rx_desync_pending || s_rx_line_mode != UART_RX_COLLECT ||
        s_line_overflow || (active && (s_error_count != dry44.errors ||
        ring_buffer_dropped(&s_rx_rb) != dry44.drops))) return "uart";
    if (active && now - dry44.stamp >= LINK44_LEASE) return "lease";
    if (active && now - air48.poll > 20U) return "poll_gap";
    if (!air48_high) return "voltage";
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　현재 목표와 총 시간 기한을 확인한다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 137~142행을 [air48.inc 143~152행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L143-L152)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    if (!link_synced || s_tx_fault || s_rx_desync_pending || s_rx_line_mode != UART_RX_COLLECT ||
        s_line_overflow || (active && (s_error_count != dry44.errors ||
        ring_buffer_dropped(&s_rx_rb) != dry44.drops))) return "uart";
#if TMR_TRACK183_ENABLED
    const char *expired = dv_deadline(now);
    if (expired) return expired;
#endif
    if (active && now - dry44.stamp >= LINK44_LEASE) return "lease";
    if (active && now - air48.poll > 20U) return "poll_gap";
    if (!air48_high) return "voltage";
~~~

### [air48.inc 210~236행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L210-L236)

기존 코드　`ee41d8e2`의 [air48.inc 200~206행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L200-L206) · 링크는 당시 기준본을 연다.

~~~c
        !air48_pwm((unsigned)l, (unsigned)-r)) return "output";
#endif
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    return g179_observe(e, now, pending);
#else
    const bool left = air48.plan.side == 1U;
    const unsigned pm = active && air48.phase == A48_RUN ? air48.plan.value : 0U;
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　아직 방향을 준비 중인 무출력 구간을 처리한다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 200~206행을 [air48.inc 210~236행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L210-L236)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
        !air48_pwm((unsigned)l, (unsigned)-r)) return "output";
#endif
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
#if TMR_TRACK183_ENABLED
    if (dv.active && dv.changing) {
        if (s_left_cps >= G179_MAX_CPS || s_left_cps <= -G179_MAX_CPS ||
            s_right_cps >= G179_MAX_CPS || s_right_cps <= -G179_MAX_CPS) return "speed";
        if (pending) return "dma_pending";
        air48.last_sample = e.sample_ms;
        air48.poll = now;
        return NULL;
    }
    bool calculation = dv.active && run && !g179.pending && !pending &&
        air48.left_ms != g179.window && now - air48.on >= trk.plan.boost_ms &&
        now - air48.on >= air48.left_ms - g179.window;
    const char *why = g179_observe(e, now, pending);
    if (calculation && !why) {
        dv.selected = dv.reply.report.accepted_seq;
        if (!g179.pending) dv_applied(dv.selected);
    }
    return why;
#else
    return g179_observe(e, now, pending);
#endif
#else
    const bool left = air48.plan.side == 1U;
    const unsigned pm = active && air48.phase == A48_RUN ? air48.plan.value : 0U;
~~~

### [air48.inc 324~333행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L324-L333)

기존 코드　`ee41d8e2`의 [air48.inc 294~299행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L294-L299) · 링크는 당시 기준본을 연다.

~~~c
/* This is also called from the TX scheduler. It may stop, never start. */
static void link44_poll(uint32_t now)
{
    if (!dry44.active) return;
    const char *why = air48_guard(&now, true);
    if (why) {
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　대기 중인 A 또는 E를 송신 칸에 올린다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 294~299행을 [air48.inc 324~333행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L324-L333)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
/* This is also called from the TX scheduler. It may stop, never start. */
static void link44_poll(uint32_t now)
{
#if TMR_TRACK183_ENABLED
    dv_publish();
    dv_observe_stop(now);
#endif
    if (!dry44.active) return;
    const char *why = air48_guard(&now, true);
    if (why) {
~~~

### [air48.inc 349~361행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L349-L361)

기존 코드　`ee41d8e2`의 [air48.inc 315~320행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L315-L320) · 링크는 당시 기준본을 연다.

~~~c
 * Never renew the deadline or accept a partial line as a fresh KEEP. */
static bool pivot_start_ready(uint32_t now)
{
    if (dry44.index <= 4U || now - dry44.stamp >= 220U) {
        air48_trip(dry44.index <= 4U ? "start_missing" : "start_stale");
        return false;
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　DV1의 첫 출력 준비 조건을 구분한다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 315~320행을 [air48.inc 349~361행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L349-L361)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
 * Never renew the deadline or accept a partial line as a fresh KEEP. */
static bool pivot_start_ready(uint32_t now)
{
#if TMR_TRACK183_ENABLED
    if (dv.active) {
        if (now - air48.since >= 500U) { air48_trip("start_late"); return false; }
        return !dv_deadline(now) && !s_line_len && !ring_buffer_available(&s_rx_rb) &&
               !dry44.pending;
    }
#endif
    if (dry44.index <= 4U || now - dry44.stamp >= 220U) {
        air48_trip(dry44.index <= 4U ? "start_missing" : "start_stale");
        return false;
~~~

### [air48.inc 384~397행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L384-L397)

기존 코드　`ee41d8e2`의 [air48.inc 343~348행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L343-L348) · 링크는 당시 기준본을 연다.

~~~c
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
#if TMR_AXIS_CONTROL_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = air48_guard(&now, false);
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　시작 또는 방향 변경 중 검사한다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 343~348행을 [air48.inc 384~397행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L384-L397)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
#if TMR_TRACK183_ENABLED
    if (dv.active && dv.changing) {
        const char *fault = air48_guard(&now, false);
        if (fault) air48_trip(fault);
        else if (!s_line_len && !ring_buffer_available(&s_rx_rb)) dv_ready(now);
        return;
    }
#endif
#if TMR_AXIS_CONTROL_ENABLED
    if (dry44.active && air48.phase == A48_RUN && g179.pending) {
        const char *why = air48_guard(&now, false);
~~~

### [air48.inc 406~412행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L406-L412)

기존 코드　`ee41d8e2`의 [air48.inc 357~363행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L357-L363) · 링크는 당시 기준본을 연다.

~~~c
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_TRACK183_ENABLED
        if (at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            at - g179.pending_ms >= 20U || !trk_write_ok(l,r)) {
            air48_trip("track_write");
            return;
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　실제 PWM 쓰기 직전 목표 기한도 다시 검사한다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 357~363행을 [air48.inc 406~412행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L406-L412)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_TRACK183_ENABLED
        if (dv_deadline(at) || at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            at - g179.pending_ms >= 20U || !trk_write_ok(l,r)) {
            air48_trip("track_write");
            return;
~~~

### [air48.inc 463~471행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L463-L471)

기존 코드　`ee41d8e2`의 [air48.inc 414~419행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L414-L419) · 링크는 당시 기준본을 연다.

~~~c
#endif
        ++g179.updates;
        g179.pending = false;
        link44_poll(HAL_GetTick());
        return;
    }
~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　쓰기 성공 후 계산에 실제로 사용한 목표 번호를 기록한다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 414~419행을 [air48.inc 463~471행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L463-L471)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
#endif
        ++g179.updates;
        g179.pending = false;
#if TMR_TRACK183_ENABLED
        dv_applied(dv.selected);
#endif
        link44_poll(HAL_GetTick());
        return;
    }
~~~

### [air48.inc 521~532행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L521-L532)

기존 코드　`ee41d8e2`의 [air48.inc 469~474행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L469-L474) · 링크는 당시 기준본을 연다.

~~~c
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
}

~~~

- **역할**　기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다.
- **연결**　DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.
- **변경**　첫 출력 성공 시에만 DV1 이력을 갱신한다. 동일한 PI 계산과 기존 출력 검사를 재사용하고 기한, 적용 순번과 종료 관측을 연결한다.
- **교체 범위**　기준본 469~474행을 [air48.inc 521~532행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L521-L532)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
        air48_trip("write");
        return;
    }
#if TMR_TRACK183_ENABLED
    if (dv.active) {
        if (!dv.started) { dv.first_on = now; dv.started = true; }
        dv_applied(dv.reply.report.accepted_seq);
    }
#endif
    link44_poll(HAL_GetTick());
}

~~~

## [track183.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc)

함수와 상태　`PAGE` · `targets` · `editable` · `start` · `ws.onmessage`

### [track183.inc 56~62행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L56-L62)

기존 코드　`ee41d8e2`의 [track183.inc 56~62행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L56-L62) · 링크는 당시 기준본을 연다.

~~~c
    "}\n"
    "</style>\n"
    "<main>\n"
    "<header><div><strong>TMR　/　TRK183　·　TX1</strong><h1>궤도 주행 통합 시험</h1></div>\n"
    "<div class=\"row\"><span id=\"state\">수신 대기</span><button id=\"save\" disabled>JSON 저장</button><button id=\"next\" disabled>다음 시험</button></div></header>\n"
#include "k1_panel.inc"
    "<div class=\"grid\">\n"
~~~

- **역할**　시험 설정과 사용자의 입력, 수신 상태와 기록을 관리한다.
- **연결**　준비·G 입력으로 요청을 보내고 pv_snapshot 응답으로 다음 갱신과 종료를 결정한다.
- **변경**　화면 제목에 PI와 PWM·P가 사용하는 형식을 구분해 보여 준다. PI에서 목표만 갱신하고 접수와 적용을 분리해 보여 준다. 기존 PWM·P 동작을 보존한다.
- **교체 범위**　기준본 56~62행을 [track183.inc 56~62행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L56-L62)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    "}\n"
    "</style>\n"
    "<main>\n"
    "<header><div><strong>TMR　/　TRK183　·　PI DV1　/　PWM·P TX1</strong><h1>궤도 주행 통합 시험</h1></div>\n"
    "<div class=\"row\"><span id=\"state\">수신 대기</span><button id=\"save\" disabled>JSON 저장</button><button id=\"next\" disabled>다음 시험</button></div></header>\n"
#include "k1_panel.inc"
    "<div class=\"grid\">\n"
~~~

### [track183.inc 220~229행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L220-L229)

기존 코드　`ee41d8e2`의 [track183.inc 220~228행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L220-L228) · 링크는 당시 기준본을 연다.

~~~c
    "    view.owner===0&&view.ticket===0&&positive(view.boot)&&positive(view.session)&&\n"
    "    zero(view)&&(positive(view.k44)||view.wait44===true)&&now()-at<150;\n"
    "}\n"
    "function editable(){\n"
    "  return live&&held&&!done&&!ending&&view.phase==='LINK'&&view.fresh&&\n"
    "    view.edit===true&&view.plan===encode(plan)&&now()-at<150;\n"
    "}\n"
    "function candidate(which,delta){\n"
    "  if(!editable())return null;\n"
~~~

- **역할**　시험 설정과 사용자의 입력, 수신 상태와 기록을 관리한다.
- **연결**　준비·G 입력으로 요청을 보내고 pv_snapshot 응답으로 다음 갱신과 종료를 결정한다.
- **변경**　화면에서 고른 후진 방향에 음수 부호를 붙인다. PI에서 목표만 갱신하고 접수와 적용을 분리해 보여 준다. 기존 PWM·P 동작을 보존한다.
- **교체 범위**　기준본 220~228행을 [track183.inc 220~229행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L220-L229)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    "    view.owner===0&&view.ticket===0&&positive(view.boot)&&positive(view.session)&&\n"
    "    zero(view)&&(positive(view.k44)||view.wait44===true)&&now()-at<150;\n"
    "}\n"
    "function targets(){return plan.goal.map((v,i)=>plan.dirs[i]==='R'?-v:v)}\n"
    "function editable(){\n"
    "  return live&&held&&!done&&!ending&&view.phase==='LINK'&&view.fresh&&\n"
    "    view.edit===true&&now()-at<150&&(record?.wire==='DV1'?targets().every((v,i)=>v===view.goal?.[i]):view.plan===encode(plan));\n"
    "}\n"
    "function candidate(which,delta){\n"
    "  if(!editable())return null;\n"
~~~

### [track183.inc 351~359행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L351-L359)

기존 코드　`ee41d8e2`의 [track183.inc 350~356행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L350-L356) · 링크는 당시 기준본을 연다.

~~~c
    "  record={schema:183,mode:'TRK183',wire:'TX1',utc:new Date().toISOString(),...epoch,\n"
    "    initial:JSON.parse(JSON.stringify(plan)),settings:settings(),status:lastStatus,events:[]};\n"
    "  result.textContent='시험 요청 전송';\n"
    "  send('TX1_RUN',',k='+view.k44+',v='+encode(plan));\n"
    "}\n"
    "arm.onclick=()=>{\n"
    "  if(arm.disabled||!check.checked||!ready()||pressed||document.hidden)return;\n"
~~~

- **역할**　시험 설정과 사용자의 입력, 수신 상태와 기록을 관리한다.
- **연결**　준비·G 입력으로 요청을 보내고 pv_snapshot 응답으로 다음 갱신과 종료를 결정한다.
- **변경**　PI 사용 시 상대의 DV1 지원을 명시적으로 요구한다. PI에서 목표만 갱신하고 접수와 적용을 분리해 보여 준다. 기존 PWM·P 동작을 보존한다.
- **교체 범위**　기준본 350~356행을 [track183.inc 351~359행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L351-L359)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    "  record={schema:183,mode:'TRK183',wire:'TX1',utc:new Date().toISOString(),...epoch,\n"
    "    initial:JSON.parse(JSON.stringify(plan)),settings:settings(),status:lastStatus,events:[]};\n"
    "  result.textContent='시험 요청 전송';\n"
    "  if(plan.mode==='I'&&view.dv1!==true)return lost();\n"
    "  if(plan.mode==='I'&&view.dv1){record.wire='DV1';record.planWire=encode(plan)}\n"
    "  send(record.wire==='DV1'?'DV1_RUN':'TX1_RUN',',k='+view.k44+',v='+encode(plan));\n"
    "}\n"
    "arm.onclick=()=>{\n"
    "  if(arm.disabled||!check.checked||!ready()||pressed||document.hidden)return;\n"
~~~

### [track183.inc 430~467행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L430-L467)

기존 코드　`ee41d8e2`의 [track183.inc 427~436행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L427-L436) · 링크는 당시 기준본을 연다.

~~~c
    "  at=now();view=x;el('state').textContent=x.phase;telemetry(x);\n"
    "  if(!live){\n"
    "    if(prepared&&!ready())return cancel('inputs');\n"
    "    draw();start();return;\n"
    "  }\n"
    "  note('state',x);\n"
    "  if(x.phase==='WAIT'&&awaiting===1)return;\n"
    "  if(x.drive!==true||x.owner!==epoch.session||x.sel!==1||x.ticket!==0||\n"
    "     x.target!==epoch.target||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>4095)return lost();\n"
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인',false,x);\n"
~~~

- **역할**　시험 설정과 사용자의 입력, 수신 상태와 기록을 관리한다.
- **연결**　준비·G 입력으로 요청을 보내고 pv_snapshot 응답으로 다음 갱신과 종료를 결정한다.
- **변경**　최신 상태를 그리고 시작 조건을 확인한다. PI에서 목표만 갱신하고 접수와 적용을 분리해 보여 준다. 기존 PWM·P 동작을 보존한다.
- **교체 범위**　기준본 427~436행을 [track183.inc 430~467행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L430-L467)으로 교체한다. 범위 밖은 그대로 둔다.

~~~c
    "  at=now();view=x;el('state').textContent=x.phase;telemetry(x);\n"
    "  if(!live){\n"
    "    if(prepared&&!ready())return cancel('inputs');\n"
    "    draw();start();\n"
    "    if(x.dv1&&x.owner&&x.source==='ros2'){result.textContent='ROS 2 · '+x.state;detail.textContent='접수 '+x.accepted+' · 적용 '+x.applied+' · '+x.reason}\n"
    "    return;\n"
    "  }\n"
    "  note('state',x);\n"
    "  if(x.phase==='WAIT'&&awaiting===1)return;\n"
    "  if(record.wire==='DV1'){\n"
    "    if(x.phase==='OPENING'&&x.owner===epoch.session&&!record.control)return;\n"
    "    if(!x.dv1||x.source!=='browser'||x.owner!==epoch.session||x.sel!==1||x.target!==epoch.target||\n"
    "       !positive(x.stm)||!positive(x.control)||x.applied>x.accepted)return lost();\n"
    "    if(record.control&&(record.control!==x.control||record.stm!==x.stm))return lost();\n"
    "    record.control=x.control;record.stm=x.stm;\n"
    "    if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인 · '+x.reason);\n"
    "    if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
    "      const ok=x.state==='STOPPED'&&x.reason!=='NONE'&&x.fresh&&zero(x)&&\n"
    "        Array.isArray(x.still)&&((x.still[1]-x.still[0])>>>0)===100;\n"
    "      record.feedback=x;\n"
    "      return finish('STM32 '+x.reason+' · '+(ok?'정지 확인':'정지 미확인'),ok);\n"
    "    }\n"
    "    if(x.phase==='LINK_STOP'){\n"
    "      held=false;if(!ending)stopAt=now();ending=true;\n"
    "      result.textContent='출력 종료 · 정지 확인 중';draw();return;\n"
    "    }\n"
    "    if(x.phase!=='LINK'||!x.fresh)return cancel('state');\n"
    "    if(ending)return;\n"
    "    result.textContent='PI · 접수 '+x.accepted+' · 적용 '+x.applied;draw();\n"
    "    if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75){\n"
    "      const [l,r]=targets();\n"
    "      send('DV1_SET',',k='+x.k44+',sel=1,l='+l+',r='+r);\n"
    "    }\n"
    "    return;\n"
    "  }\n"
    "  if(x.drive!==true||x.owner!==epoch.session||x.sel!==1||x.ticket!==0||\n"
    "     x.target!==epoch.target||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>4095)return lost();\n"
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인',false,x);\n"
~~~
