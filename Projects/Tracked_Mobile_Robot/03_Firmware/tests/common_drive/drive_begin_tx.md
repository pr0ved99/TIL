# 3-2 · ESP32가 BEGIN을 한 번만 보내는 과정

**현행 소스**　[주행 코드 대조표](../../TRK183_Drive_Names_ko.md) · [현재 PI 계산을 한 줄씩 읽기](drive_pi_walkthrough.md)　아래 예제는 3-2단계의 `ee41d8e2` 기준이다. [현재 BEGIN 송신 함수](../../esp32_wifi_link/main/bench/drive_begin_tx.inc#L62)는 62행에서 시작한다.

**이 문서는 시작 송신을 연결한 시점의 기록이다.** 이후 [회신과 실제 입력 연결](drive_runtime.md)을 추가했다. 통합 당시의 [줄별 해설](drive_runtime_walkthrough.md)과 [현행 코드의 주행 흐름](../../TRK183_Drive_Names_ko.md)을 구분해 읽는다.

[한 줄씩 해설](drive_begin_tx_walkthrough.md) · [시작 요청 준비](drive_link.md) · [제어권](owner.md) · [송신 원본](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc)

**먼저 볼 곳은 [54~104행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L54-L104)이다.** PC에서 STM32 기동 번호 22, 회차 8, 전송 번호 100으로 시작한 예를 따라가자.

1. PC가 모의로 승인한 시작 요청을 한 건 넣는다. 여기서 성공했다는 것은 요청을 맡겼다는 뜻이다. 아직 번호는 쓰지 않았다.
2. UART 태스크가 요청을 꺼낸다. 요청이 기다린 시간은 50 ms 미만이고, 직전 회차를 받은 뒤 110 ms 미만이어야 한다. 두 기한 중 먼저 오는 쪽을 적용한다. 110 ms는 기존 `SEL67_LIMIT`의 값이다.
3. 기한 안에 121바이트를 완성하면 세션 1과 전송 번호 100~4195를 예약한다. 100은 BEGIN, 4195는 독립 DISARM이다. 공용 발급기는 4196부터 이어진다. 회차 8은 한 번만 쓴다.
4. 공유 잠금을 풀고 UART에 쓴다. 이 사이에도 창 닫힘 처리가 잠금을 얻을 수 있다. 첫 유효한 응답을 기다리는 상태는 `OPENING`이다.
5. 확인 가능한 시간은 송신 확정부터 150 ms 미만이다. 이번 변경은 응답이 없을 때의 처리까지 다룬다. 첫 응답을 UART에서 읽어 `ACTIVE`로 넘어가는 부분은 다음 작업이다.

| 취소 또는 실패 시점 | 이번 요청의 UART 기록 | 이후 상태 |
|---|---|---|
| 보내기 전 창 닫힘, 통신 단절, 기한 초과 | BEGIN 없음 | 대기 요청 삭제. 자동 재시도 없음 |
| 보내기 전 수동 DISARM | 별도 DISARM만 전송 | 기존 정지 절차 진행 |
| BEGIN 쓰기 도중 창 닫힘, 부분 전송, 첫 회신 시간 초과 | BEGIN 쓰기 시도 뒤 취소 바이트와 DISARM 4195 | `CLOSING`에서 새 주행 거절 |
| DISARM까지 부분 전송 | 재전송 없음 | 기존 시험은 `DP_UNCONFIRMED`. 정지 근거가 없으므로 제어권을 넘기지 않음 |

**현재 설치판과의 경계**　기존 TRK183의 `MATCH`는 DV1 지원을 증명하지 않는다. `s_dv1.peer_boot`는 0으로 시작한다. 이 값과 입력 승인을 주는 곳은 현재 PC 모형뿐이다. 실제 보드에서 이 값을 임의로 채우지 않는다. 브라우저와 ROS 2 입력, STM32의 지원 확인 및 DV1 수신, 정지 표본 대조는 아직 연결하지 않았다.

## PC 검사

이 폴더에서 `python3 check_drive_link.py`를 실행한다. [검사기](check_drive_link.py)는 실제 `stm_uart_dispatch()`를 호출하는 [모의 시험](drive_begin_tx_host.inc)에서 시각과 UART 쓰기 결과를 제어한다. 기동 때 필요한 초기화 구간은 저장한 `app_main()`에서 가져온다.

- TRK183 활성 구성에서 송신 시나리오 19가지와 입력 거부 및 번호 충돌 검사를 통과했다. 비활성 구성에서는 기존 시험 요청이 여전히 접수된다.
- 승인되지 않은 출처와 지원 미확인 보드에는 프레임을 보내지 않는다. 대기 49 ms와 회차 109 ms에서는 전송하고 각 경계에 닿으면 거절한다. 마지막으로 가능한 연속 구간은 허용하고 한 칸 모자라면 거절한다.
- 정상 송신은 정확히 한 줄이다. 전송 중 취소와 일부 쓰기를 재현했고 두 번째 쓰기까지 실패하면 정지 미확인으로 남았다. 모의 UART는 잠금이 잡혀 있는 동안 쓰면 실패한다.
- 실제 선로와 보드의 시간, 양방향 통신, 모터 정지는 측정하지 않았다.

## 소스 변경 내역

기준 커밋은 `70aa1dad`다. 아래 코드는 이미 저장돼 있다. 변경 전 범위는 이 커밋에서 읽고, 교체 범위 링크는 반영 직후의 `ee41d8e2` 소스를 연다. 각 범위 밖의 코드는 유지했다.

### 1. BEGIN 한 건을 UART에 넘기는 네 함수

기존에 이 파일은 없었다. 기존 TRK183의 시험 계획과 전송 경로는 그대로 유지한다.

- **역할** `drive_queue_begin_locked()`는 시작 요청을 한 건만 보관한다. `drive_begin_step_locked()`는 첫 전송과 대기 시간을 관리한다.
- **연결** 입력 경로가 출처를 확인한 뒤 요청을 넣는다. UART 태스크가 요청을 꺼내 [준비 함수](drive_link.md)에 넘긴다. `drive_begin_base()`는 첫 번호를 찾고 `drive_abort_locked()`는 취소 시점을 구분한다.
- **변경** 같은 요청을 두 번 보내지 않는다. 메시지를 완성하고 기한을 통과한 후에만 번호 범위와 회차를 소비한다.
- **교체 범위** 새 파일 [`bench/drive_begin_tx.inc` 1~104행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L1-L104) 전체다. 기존 시험 파일은 유지한다.

```c
/* One queued start under s_stm_lock. Only the UART task consumes it.
 * owner and client come from the validated input adapter, never the packet. */
static inline bool drive_queue_begin_locked(drive_owner_t owner, uint32_t client,
                                             bool source_ready, char surface,
                                             const drive_start_config_t *config)
{
    const uint64_t now = wifi_control_now();
    if (!source_ready || !client || !config || !s_dv1.peer_boot ||
        (owner != DRIVE_OWNER_BROWSER && owner != DRIVE_OWNER_ROS2) ||
        s_dv1.peer_boot != pair41.stm || s_dv1.request.client || preview_owner.used ||
        s_dv1.owner.phase != DRIVE_IDLE || !dry44_ready_locked(now)) return false;

    s_dv1.request.begin = (drive_begin_t){
        .session.stm_boot = pair41.stm, .offer = pair41.round,
        .surface = surface, .config = *config
    };
    s_dv1.request.owner = owner;
    s_dv1.request.client = client;
    s_dv1.request.queued_at = now;
    return true;
}

/* A browser disconnect is local to that tab. Zero cancels either source. */
static void drive_abort_locked(uint32_t browser, const char *reason)
{
    if (s_dv1.request.client && (!browser || (s_dv1.request.owner == DRIVE_OWNER_BROWSER &&
                                             s_dv1.request.client == browser))) {
        s_dv1.request.client = 0;
        s_dv1.failure = reason;
    }

    drive_owner_state_t *owner = &s_dv1.owner;
    if (owner->phase == DRIVE_IDLE || owner->phase == DRIVE_CLOSING) return;
    if (browser && (owner->session.owner != DRIVE_OWNER_BROWSER ||
                    owner->slot.ws_session_id != browser)) return;
    drive_owner_close(owner);
    s_dv1.failure = reason;
    preview_owner.used = preview_owner.stop_requested = true;
}

/* Peek at the shared cursor without consuming a partial range on failure. */
static uint32_t drive_begin_base(void)
{
    uint64_t base = s_wifi_uart_next_seq;
    const uint32_t reserved[] = {s_stm_startup.disarm_seq, s_stm_startup.ping_seq};
    for (unsigned i = 0; i < 2; ++i) {
        if (reserved[i] >= base && reserved[i] - base < LINK44_SPAN)
            base = (uint64_t)reserved[i] + 1U;
    }
    return base <= UINT32_MAX && drive_base_valid((uint32_t)base) ? (uint32_t)base : 0;
}

/* Called with the lock held. Consume each queued request at most once. */
static void drive_begin_step_locked(void)
{
    const uint64_t now = wifi_control_now();
    if (s_dv1.owner.phase == DRIVE_OPENING) {
        if (now < s_dv1.sent_at || now - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS)
            drive_abort_locked(0, "ack_timeout");
        else if (!dry44_inputs_locked(now) || pair41.queued ||
                 pair41.stm != s_dv1.begin.session.stm_boot || pair41.stm != s_dv1.peer_boot)
            drive_abort_locked(0, "link_inputs");
        return;
    }

    const uint32_t client = s_dv1.request.client;
    if (!client) return;
    s_dv1.request.client = 0;
    s_dv1.failure = "link_inputs";
    drive_begin_t begin = s_dv1.request.begin;
    if (dp.phase != DP_IDLE || preview_owner.stop_requested ||
        s_stm_startup.state != STM_STARTUP_READY || now < s_dv1.request.queued_at ||
        begin.session.stm_boot != pair41.stm || pair41.stm != s_dv1.peer_boot ||
        begin.offer != pair41.round) return;

    const uint64_t queue_end = s_dv1.request.queued_at + WIFI_CONTROL_QUEUE_MS;
    const uint64_t offer_end = pair41.received + SEL67_LIMIT;
    const uint64_t deadline = queue_end < offer_end ? queue_end : offer_end;
    begin.base = drive_begin_base();
    if (!begin.base || now >= deadline) {
        s_dv1.failure = begin.base ? "begin_timeout" : "sequence";
        return;
    }

    char line[LINK44_SIZE];
    const int n = drive_prepare_begin_locked(line, sizeof line, begin,
                                             s_dv1.request.owner, client, deadline);
    if (!n) {
        s_dv1.failure = wifi_control_now() >= deadline ? "begin_timeout" : "begin_invalid";
        return;
    }

    /* Commit before unlocking. A cancellation from here on requires DISARM. */
    s_wifi_uart_next_seq = (uint64_t)begin.base + LINK44_SPAN;
    pair41_drop_locked("CHECK");
    s_dv1.sent_at = wifi_control_now();
    s_dv1.failure = NULL;
    xSemaphoreGive(s_stm_lock);
    const int written = uart_write_bytes(STM_UART_PORT, line, (size_t)n);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    if (written != n) drive_abort_locked(0, "short_write");
    else if (wifi_control_now() - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS)
        drive_abort_locked(0, "ack_timeout");
}
```

### 2. 창 닫힘과 전체 통신 단절

변경 전 `bench/bench_owner.inc` 26~41행이다.

```text
/* A failed response can call closed(id) before the server frees the slot. */
static void preview_closed_locked(uint32_t id)
{
    for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] && s_sessions[i]->id == id) preview_owner.closed[i] = id;
    }
    if (id && id==preview_owner.session) {
        preview_revoke_locked("owner_closed");
    }
}

static void preview_transport_lost_locked(void)
{
    preview_owner.invalid_through = s_wifi_ws_next_session_id;
    preview_revoke_locked("transport_lost");
}
```

- **역할** `preview_closed_locked()`는 닫힌 창의 권한을 회수한다. `preview_transport_lost_locked()`는 연결 전체가 끊겼을 때 동작한다.
- **연결** 기존 웹소켓과 전송 오류 처리에서 잠금을 잡고 호출한다. `drive_abort_locked()`의 정의는 뒤에 포함되므로 선언을 먼저 둔다.
- **변경** 다른 창을 닫았을 때 현재 주행을 취소하지 않도록 출처와 연결 번호를 함께 비교한다. 전체 단절은 양쪽 출처에 적용한다.
- **교체 범위** 기존 26~41행을 [`bench/bench_owner.inc` 현재 26~51행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L26-L51)으로 교체했다. 앞뒤 구간은 그대로 둔다.

```c
#if TMR_TRACK183_ENABLED
static void drive_abort_locked(uint32_t browser, const char *reason);
#endif

/* A failed response can call closed(id) before the server frees the slot. */
static void preview_closed_locked(uint32_t id)
{
#if TMR_TRACK183_ENABLED
    if (id) drive_abort_locked(id, "owner_closed");
#endif
    for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] && s_sessions[i]->id == id) preview_owner.closed[i] = id;
    }
    if (id && id==preview_owner.session) {
        preview_revoke_locked("owner_closed");
    }
}

static void preview_transport_lost_locked(void)
{
#if TMR_TRACK183_ENABLED
    drive_abort_locked(0, "transport_lost");
#endif
    preview_owner.invalid_through = s_wifi_ws_next_session_id;
    preview_revoke_locked("transport_lost");
}
```

### 3. 대기 중인 요청과 확정한 세션 구분

변경 전 `bench/bench_owner.inc` 99~142행이다.

```text
#if TMR_TRACK183_ENABLED
#include "../drive_owner.h"

static struct {
    drive_owner_state_t owner;
    drive_begin_t begin;
    drive_feedback_history_t history;
} s_dv1;

static inline int drive_prepare_begin_locked(char *out, size_t size, drive_begin_t begin,
                                             drive_owner_t owner, uint32_t client, bool source_ready)
{
    if (!out || !size) return 0;
    out[0] = '\0';
    drive_owner_state_t next = s_dv1.owner;
    const bool ready = source_ready && !preview_owner.used && next.slot.boot_id == s_boot_id &&
                       dry44_ready_locked(wifi_control_now());
    if (!drive_owner_reserve(&next, owner, client, pair41.stm, ready)) return 0;

    begin.session = next.session;
    begin.offer = pair41.round;
    const int n = drive_format_begin(out, size, &begin);
    if (!n) return 0;
    const drive_rx_frame_t frame = drive_check_frame(out, (size_t)n);
    if (frame.kind != DRIVE_RX_BEGIN) {
        out[0] = '\0';
        return 0;
    }

    s_dv1.owner = next;
    s_dv1.begin = begin;
    s_dv1.history = (drive_feedback_history_t){.pending = {begin.base, frame.crc}};
    return n;
}
#endif

static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
#if TMR_TRACK183_ENABLED
    if (s_dv1.owner.phase != DRIVE_IDLE) return false;
#endif
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
```

- **역할** `drive_prepare_begin_locked()`가 최종 문자열을 만들고 `preview_queue_locked()`가 기존 시험의 시작을 검사한다.
- **연결** UART 태스크가 선택한 첫 번호와 절대 기한을 받는다. 요청 출처는 앞서 대기 요청을 만들 때 검사한다. [각 행의 설명](drive_link_walkthrough.md)에 두 구조체의 용도를 적었다.
- **변경** 대기 요청이 생기는 순간부터 기존 시험을 막는다. 문자열 완성 직후 기한을 다시 확인해 늦은 요청에는 세션 번호를 발급하지 않는다.
- **교체 범위** 기존 99~142행을 [`bench/bench_owner.inc` 현재 109~162행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L109-L162)으로 교체했다. 앞뒤 구간은 그대로 둔다.

```c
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
    if (!out || !size) return 0;
    out[0] = '\0';
    drive_owner_state_t next = s_dv1.owner;
    const bool ready = s_dv1.peer_boot == pair41.stm && !preview_owner.used &&
                       next.slot.boot_id == s_boot_id &&
                       dry44_ready_locked(wifi_control_now());
    if (!drive_owner_reserve(&next, owner, client, pair41.stm, ready)) return 0;

    begin.session = next.session;
    begin.offer = pair41.round;
    const int n = drive_format_begin(out, size, &begin);
    if (!n) return 0;
    const drive_rx_frame_t frame = drive_check_frame(out, (size_t)n);
    if (frame.kind != DRIVE_RX_BEGIN || wifi_control_now() >= deadline) {
        out[0] = '\0';
        return 0;
    }

    s_dv1.owner = next;
    s_dv1.begin = begin;
    s_dv1.history = (drive_feedback_history_t){.pending = {begin.base, frame.crc}};
    return n;
}
#endif

static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
#if TMR_TRACK183_ENABLED
    if (s_dv1.request.client || s_dv1.owner.phase != DRIVE_IDLE) return false;
#endif
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
```

### 4. 수동 DISARM

변경 전 `bench/bench_owner.inc` 202~212행이다.

```text
static const char *preview_command_locked(wifi_ws_session_t *s, wifi_command_request_t *r)
{
    if (r->type != WIFI_COMMAND_DISARM) return "PREVIEW_ONLY";
    if (preview_owner.finished) return "PREVIEW_CLOSED";
    r->ws_session_id = s->id;
    s->last_request_id = r->request_id;
    s->last_accepted_ms = r->accepted_ms = wifi_control_now();
    preview_owner.used = preview_owner.stop_requested = true;
    preview_revoke_locked("manual_stop");
    return NULL;
}
```

- **역할** `preview_command_locked()`가 별도의 정지 요청을 접수한다.
- **연결** 일반 명령 창에서 들어온 DISARM을 먼저 DV1 취소 처리에 넘기고 기존 정지 경로를 계속 실행한다.
- **변경** 예약 전이면 시작 대기를 지운다. 이미 출력을 요청할 수 있는 단계라면 권한을 회수한다. 명시적인 정지 요청 자체는 두 경우 모두 처리한다.
- **교체 범위** 기존 202~212행을 [`bench/bench_owner.inc` 현재 222~235행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L222-L235)으로 교체했다. 앞뒤 구간은 그대로 둔다.

```c
static const char *preview_command_locked(wifi_ws_session_t *s, wifi_command_request_t *r)
{
    if (r->type != WIFI_COMMAND_DISARM) return "PREVIEW_ONLY";
#if TMR_TRACK183_ENABLED
    drive_abort_locked(0, "manual_stop");
#endif
    if (preview_owner.finished) return "PREVIEW_CLOSED";
    r->ws_session_id = s->id;
    s->last_request_id = r->request_id;
    s->last_accepted_ms = r->accepted_ms = wifi_control_now();
    preview_owner.used = preview_owner.stop_requested = true;
    preview_revoke_locked("manual_stop");
    return NULL;
}
```

### 5. K1 수신 무효화

변경 전 `wifi_link_main.c` 2214~2226행이다.

```text
static void k1_clear(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_stm_k1 = (stm_k1_t){0};
#if TMR_TRACK183_ENABLED
    history183_line_locked("X,rx");
#endif
#if TMR_DRIVE_LINK_ENABLED
    preview_revoke_locked("k1_lost");
#endif
    pair41_drop_locked("RX");
    xSemaphoreGive(s_stm_lock);
}
```

- **역할** `k1_clear()`가 더 이상 유효하지 않은 전압 정보를 폐기한다.
- **연결** 수신 파싱 오류가 나면 전압 기록과 대조 회차를 무효화한다. 이때 같은 잠금 안에서 DV1도 취소한다.
- **변경** 다음에 정상 표본이 들어와도 그 전에 대기하던 요청은 살아나지 않는다.
- **교체 범위** 기존 2214~2226행을 [`wifi_link_main.c` 현재 2214~2227행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2214-L2227)으로 교체했다. 앞뒤 구간은 그대로 둔다.

```c
static void k1_clear(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_stm_k1 = (stm_k1_t){0};
#if TMR_TRACK183_ENABLED
    history183_line_locked("X,rx");
    drive_abort_locked(0, "k1_lost");
#endif
#if TMR_DRIVE_LINK_ENABLED
    preview_revoke_locked("k1_lost");
#endif
    pair41_drop_locked("RX");
    xSemaphoreGive(s_stm_lock);
}
```

### 6. K1 전압 및 표본 간격 검사

변경 전 `wifi_link_main.c` 2237~2242행이다.

```text
#if TMR_DRIVE_LINK_ENABLED
    if (!next.valid || strcmp(next.state, "BOTH_HIGH") ||
        !air48_voltage(next.j7_uv, next.j8_uv) || !s_stm_k1.state ||
        next.seq - s_stm_k1.seq != 1U || next.ms - s_stm_k1.ms != 100U)
        preview_revoke_locked("k1_changed");
#endif
```

- **역할** `stm_accept_k1()`가 전압, 순번, 시각 간격을 확인한다.
- **연결** K1 행을 받은 태스크가 직전 표본과 비교해 기존 시험과 DV1의 권한을 각각 회수한다.
- **변경** 기존 판정식을 유지하고 조건에 걸리면 DV1 대기도 함께 지운다.
- **교체 범위** 기존 2237~2242행을 [`wifi_link_main.c` 현재 2238~2247행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2238-L2247)으로 교체했다. 앞뒤 구간은 그대로 둔다.

```c
#if TMR_DRIVE_LINK_ENABLED
    if (!next.valid || strcmp(next.state, "BOTH_HIGH") ||
        !air48_voltage(next.j7_uv, next.j8_uv) || !s_stm_k1.state ||
        next.seq - s_stm_k1.seq != 1U || next.ms - s_stm_k1.ms != 100U) {
        preview_revoke_locked("k1_changed");
#if TMR_TRACK183_ENABLED
        drive_abort_locked(0, "k1_changed");
#endif
    }
#endif
```

### 7. 송신 파일 포함

변경 전 `wifi_link_main.c` 2409~2409행이다.

```text
#include "bench/link44.inc"
```

- **역할** `wifi_link_main.c`가 UART 태스크에서 사용할 함수를 포함한다.
- **연결** 기존 `link44.inc`와 같은 번역 단위에서 번호 발급기와 공용 잠금을 사용한다.
- **변경** TRK183을 켠 구성에서만 포함한다. CMake에 별도 소스를 등록할 필요가 없다.
- **교체 범위** 기존 2409~2409행을 [`wifi_link_main.c` 현재 2414~2417행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2414-L2417)으로 교체했다. 앞뒤 구간은 그대로 둔다.

```c
#include "bench/link44.inc"
#if TMR_TRACK183_ENABLED
#include "bench/drive_begin_tx.inc"
#endif
```

### 8. 예비 정지 번호

변경 전 `wifi_link_main.c` 2446~2459행이다.

```text
static void preview_stop_only(void)
{
    uint32_t seq;
    dp.failure = "manual_stop";
    if (!wifi_uart_allocate_seq(&seq)) {
        dp.phase = DP_UNCONFIRMED;
        return;
    }
    dp.base = seq - 4095U;
    dp.last_ack_tick = dp.last_tel_tick = s_stm_telemetry.t_ms;
    dp.drop = s_stm_telemetry.drop;
    dp.err = s_stm_telemetry.err;
    dp.phase = DP_STOP;
}
```

- **역할** `preview_stop_only()`는 시작 절차가 완료되기 전에도 정지 프레임을 준비한다.
- **연결** `preview_step()`이 정지 요청을 확인하면 `dp`에 번호와 상태를 담고 기존 `advance_bench_trial()`이 쓴다.
- **변경** 확정한 DV1에는 예약한 마지막 번호를 쓴다. DV1이 없는 기존 정지는 원래 발급기를 쓴다.
- **교체 범위** 기존 2446~2459행을 [`wifi_link_main.c` 현재 2454~2473행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2454-L2473)으로 교체했다. 앞뒤 구간은 그대로 둔다.

```c
static void preview_stop_only(void)
{
    uint32_t seq = 0;
    dp.failure = "manual_stop";
#if TMR_TRACK183_ENABLED
    if (s_dv1.owner.phase == DRIVE_CLOSING) {
        seq = s_dv1.begin.base + LINK44_SPAN - 1U;
        dp.failure = s_dv1.failure;
    }
#endif
    if (!seq && !wifi_uart_allocate_seq(&seq)) {
        dp.phase = DP_UNCONFIRMED;
        return;
    }
    dp.base = seq - 4095U;
    dp.last_ack_tick = dp.last_tel_tick = s_stm_telemetry.t_ms;
    dp.drop = s_stm_telemetry.drop;
    dp.err = s_stm_telemetry.err;
    dp.phase = DP_STOP;
}
```

### 9. UART 태스크에서 호출

변경 전 `wifi_link_main.c` 2492~2496행이다.

```text
    if (preview_owner.dry44) {
        link44_step_locked();
        xSemaphoreGive(s_stm_lock);
        return;
    }
```

- **역할** `preview_step()`은 기존 시험의 정리, 새 요청 확인, 정지 처리를 순서대로 실행한다.
- **연결** [기존 UART 분기](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2808-L2814)가 이 함수를 호출한다. 새 함수는 공유 잠금을 잡은 채 들어가고 돌아온다.
- **변경** 기존 구동 분기 앞에 배치해 전송 실패 시 바로 아래 정지 분기에서 처리한다.
- **교체 범위** 기존 2492~2496행을 [`wifi_link_main.c` 현재 2506~2513행](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2506-L2513)으로 교체했다. 앞뒤 구간은 그대로 둔다.

```c
#if TMR_TRACK183_ENABLED
    drive_begin_step_locked();
#endif
    if (preview_owner.dry44) {
        link44_step_locked();
        xSemaphoreGive(s_stm_lock);
        return;
    }
```
