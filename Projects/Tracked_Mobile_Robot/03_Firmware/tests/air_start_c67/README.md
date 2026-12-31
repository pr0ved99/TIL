# C-67 · W 요청의 전송 시한과 STM32 거부 사유 기록

**직접 입력용** · [C-66 실측과 재현](../../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c66/README.md) · [PC 대조기](check.py) · [원인별 검사](selection_cases.py)

C-66에서 ESP32는 W를 접수했지만 첫 SEL 회신을 확인하기 전에 `new_offer`로 멈췄다. 같은 화면을 만든 세 조건 중 실물에서 어느 조건이 발생했는지는 아직 모른다. 이번 변경은 시간 여유가 작은 첫 요청을 줄이고 차단 시점을 기록한다. 양쪽 모두 공중 단측 시험에만 적용한다. 기존 파일명과 화면의 C-48 표기는 유지한다. PWM·기동·정지 판정, 최초 1회 제한과 STM32의 150ms 기한은 유지한다.

## 입력 방법

**총 5개 파일, 12곳**이다. 1번은 STM32, 2~12번은 ESP32다. 기준 커밋은 `6f07207a`다. 아래 표의 **입력 전** 링크를 따라 파일마다 아래쪽부터 순서대로 교체한다. 한 구간이 끝날 때마다 위쪽 줄 번호가 그대로 유지된다. 본문 제목 바로 아래 링크는 전부 입력한 뒤의 위치다. STM32와 ESP32에 같은 이름의 air48.inc가 있으니 경로를 확인한다. 모든 블록을 저장한 뒤 함께 대조한다. 지금은 소스 입력까지만 진행한다.

| 순서 | 함수와 입력 전 위치 |
|---:|---|
| 1 | STM32 · air67_decline 추가와 link44_request 첫 선택 검사 · [air48.inc 296~317행](https://github.com/pr0ved99/TIL/blob/39e3a5449df11142379d9654e2b805a27d76b0cc/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L296-L317) |
| 2 | ESP32 · pv_snapshot 종료 자료 복사 · [bench_web.inc 287~288행](../../esp32_wifi_link/main/bench/bench_web.inc#L287-L288) |
| 3 | ESP32 · pv_snapshot 선택 번호 발급 · [bench_web.inc 166~169행](../../esp32_wifi_link/main/bench/bench_web.inc#L166-L169) |
| 4 | ESP32 · sel67_t와 전송 여유 선언 · [bench_web.inc 5~5행](../../esp32_wifi_link/main/bench/bench_web.inc#L5-L5) |
| 5 | ESP32 · link44_step_locked 전송 결과 · [link44.inc 274~275행](../../esp32_wifi_link/main/bench/link44.inc#L274-L275) |
| 6 | ESP32 · link44_reply_locked 선택 승인 기록 · [link44.inc 153~154행](../../esp32_wifi_link/main/bench/link44.inc#L153-L154) |
| 7 | ESP32 · link44_reply_locked 거부 회신 검사 · [link44.inc 131~133행](../../esp32_wifi_link/main/bench/link44.inc#L131-L133) |
| 8 | ESP32 · link44_begin_locked 요청 초기화 · [link44.inc 96~97행](../../esp32_wifi_link/main/bench/link44.inc#L96-L97) |
| 9 | ESP32 · pair41_accept 첫 후속 S41 기록 · [wifi_link_main.c 2495~2496행](../../esp32_wifi_link/main/wifi_link_main.c#L2495-L2496) |
| 10 | ESP32 · preview_write 전송 직전 검사 · [wifi_link_main.c 2291~2295행](../../esp32_wifi_link/main/wifi_link_main.c#L2291-L2295) |
| 11 | ESP32 · ws_broadcast 상태 버퍼 · [wifi_link_main.c 856~856행](../../esp32_wifi_link/main/wifi_link_main.c#L856-L856) |
| 12 | ESP32 화면 · start 첫 요청 · [air48.inc 93~93행](../../esp32_wifi_link/main/ui/air48.inc#L93-L93) |

## 1. STM32 · air67_decline 추가와 link44_request 첫 선택 검사

[stm32_uart_mvp/Core/Src/air48.inc · 입력 후 296~352행](https://github.com/pr0ved99/TIL/blob/39e3a5449df11142379d9654e2b805a27d76b0cc/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L296-L352)

**역할**　link44_request가 첫 선택을 검사해 통과한 요청만 기존 SEL 단계로 보낸다. air67_decline은 거부된 요청을 확인해 진단 한 줄을 보낸다.

**연결**　handle_line이 전달한 줄에서 ESP·STM 기동 번호, 세션, 명령 번호, 대조 번호, 방향 태그와 시각을 다시 대조한다. 거부 시 ESP32의 link44_reply_locked가 N67을 읽는다.

**변경**　수신 처리 시작과 검사 시각을 원래 S41 생성 시각 기준으로 기록한다. 입력·대조·시한·번호 거부를 나눈다. 잘못된 형식이나 다른 STM 기동 번호에는 진단을 보내지 않는다. 송신 오류나 다른 응답 대기 중에는 진단을 생략한다. 활성 시험의 기존 중단 경로와 150ms 미만 조건을 유지한다.

**교체 범위**　`6f07207a` 기준 296~317행. `static void link44_request` 선언부터 `!air48_match` 다음의 `goto reject;`까지다. 앞의 air48_start 전체와 뒤의 `const char *action = NULL;`부터 함수 끝의 reject 라벨까지 유지한다.

```c
/* Report only a well-formed first selection addressed to this STM boot.
 * The request is echoed byte for byte so another offer cannot claim it. */
static void air67_decline(const char *line, size_t len, uint32_t rx,
                          uint32_t checked, const char *why)
{
    if (s_tx_fault || s_tx_count || len != 85U || memcmp(line, "SEL,AS1,", 8)) return;
    link44_id_t id = {.stm = pair41.msg.stm};
    uint32_t stamp;
    if (!link44_hex(line + 8, &id.esp) || !link44_hex(line + 26, &id.session) ||
        !link44_hex(line + 35, &id.base) || !link44_hex(line + 44, &id.offer) ||
        !link44_hex(line + 77, &stamp)) return;
    memcpy(id.tag, line + 53, 14);
    if (!link44_match(line, len, &id, 0U, stamp, false)) return;
    uart_sendf("N67,%.85s,%08lX,%08lX,%s\n", line,
               (unsigned long)(rx - stamp), (unsigned long)(checked - stamp), why);
}

static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    const uint32_t rx = now;
    const bool initial = !dry44.active;
    const char *why = air48_guard(&now, false);
    if (why) {
        if (initial) air67_decline(line, len, rx, now, why);
        air48_trip(why);
        return;
    }
    if (initial) {
        link44_id_t id = {.esp=m->esp, .stm=m->stm, .offer=m->round};
        if (dry44.pending) why = "pending";
        else if (dry44.bound_esp) why = "bound";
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
        if (why) {
            air67_decline(line, len, rx, now, why);
            goto reject;
        }
        dry44.id = id;
        dry44.stamp = m->ms;
    } else if (dry44.pending || air48.phase == A48_DONE) goto reject;
    unsigned index = dry44.index;
    const bool confirm = air48.offered && !air48.confirmed;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE ||
        !air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false)) {
        if (initial) air67_decline(line, len, rx, now, "offer");
        goto reject;
    }
```

## 2. ESP32 · pv_snapshot 종료 자료 복사

[esp32_wifi_link/main/bench/bench_web.inc · 입력 후 299~316행](../../esp32_wifi_link/main/bench/bench_web.inc#L299-L316)

**역할**　pv_snapshot은 시험 소유자에게 보낼 상태와 정지 증거를 만든다.

**연결**　UART 작업에서 채운 sel67을 proof47과 같은 잠금 안에서 복사한다. 아래의 기존 proof47 추가 코드는 유지한다.

**변경**　정지 절차에 들어간 뒤 시험 소유자의 상태에만 start67을 추가한다. 진단 문자열은 잠금을 푼 뒤 작성한다. 값이 없는 시각은 −1이다. 기존 센서 전용 모드는 그대로다.

**교체 범위**　`6f07207a` 기준 287~288행. `const stop_evidence47_t proof`와 바로 다음 잠금 해제 한 줄을 교체한다. 위의 report47 계산과 아래의 `if (include)`부터 유지한다.

```c
    const stop_evidence47_t proof = pv_public.proof;
#if TMR_AIR48_ENABLED
    const sel67_t d = sel67;
#endif
    xSemaphoreGive(s_stm_lock);
#if TMR_AIR48_ENABLED
    if (report47 && d.base && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"start67\":{\"base\":%" PRIu32 ",\"offer\":%" PRIu32
            ",\"admit\":%d,\"tx\":%d,\"sent\":%s,\"rx\":%d,\"check\":%d,"
            "\"why\":\"%s\",\"next\":%" PRIu32 ",\"pair\":\"%s\"}}",
            d.base, d.offer, d.admit, d.tx, d.sent ? "true" : "false",
            d.rx, d.check, d.why, d.next, d.pair ? d.pair : "");
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
#endif
```

## 3. ESP32 · pv_snapshot 선택 번호 발급

[esp32_wifi_link/main/bench/bench_web.inc · 입력 후 179~181행](../../esp32_wifi_link/main/bench/bench_web.inc#L179-L181)

**역할**　pv_snapshot이 준비된 브라우저에 첫 선택용 번호를 발급한다.

**연결**　dry44_ready_locked와 대조 메시지 수신 시각을 확인해 k44 또는 wait44를 보낸다. 페이지는 wait44 동안 선택 요청을 유보한다.

**변경**　공중 시험에서 화면 갱신 50ms와 전송 여유 40ms를 남긴다. 대조 메시지 수신 후 60ms부터 새 번호 발급을 멈춘다. 이미 선택된 시험의 HOLD는 기존 경로를 쓴다.

**교체 범위**　`6f07207a` 기준 166~169행. `Leave one UI period` 주석부터 wait44 대입의 끝까지다. 위의 세션 검사와 아래 `if (!wait44)`는 유지한다.

```c
            /* Keep a full display interval plus the UART reserve. */
            wait44 = !dry44_ready_locked(now) ||
                     now - pair41.received + WS_PERIOD_MS >= SEL67_LIMIT;
```

## 4. ESP32 · sel67_t와 전송 여유 선언

[esp32_wifi_link/main/bench/bench_web.inc · 입력 후 5~18행](../../esp32_wifi_link/main/bench/bench_web.inc#L5-L18)

**역할**　정지 확인과 첫 선택 진단을 따로 저장한다.

**연결**　bench_web.inc는 wifi_link_main.c 안에서 preview_write와 link44.inc보다 먼저 포함된다. 이 선언으로 UART 처리와 화면 기록이 같은 값을 공유한다.

**변경**　공중 시험에만 40ms를 남긴다. sel67_t에는 같은 요청을 식별할 번호와 처리 시각, 안전하게 복사한 사유를 넣는다. 평상시 DS1은 기존 150ms를 쓴다.

**교체 범위**　`6f07207a` 기준 5~5행. `} stop_evidence47_t;` 한 줄을 아래 전체로 바꾼다. 첫 줄은 원래 선언을 닫는다. 뒤의 pv_public은 그대로 둔다.

```c
} stop_evidence47_t;

enum { SEL67_LIMIT = SENSOR41_WAIT - (TMR_AIR48_ENABLED ? 40 : 0) };
_Static_assert(SEL67_LIMIT > WS_PERIOD_MS, "selection window");
#if TMR_AIR48_ENABLED
typedef struct {
    uint32_t base, offer, next;
    int admit, tx, rx, check;
    bool sent;
    char why[19];
    const char *pair;
} sel67_t;
static sel67_t sel67;
#endif
```

## 5. ESP32 · link44_step_locked 전송 결과

[esp32_wifi_link/main/bench/link44.inc · 입력 후 306~310행](../../esp32_wifi_link/main/bench/link44.inc#L306-L310)

**역할**　link44_step_locked가 현재 단계의 요청을 한 번 보내고 그 결과를 검사한다.

**연결**　preview_write가 돌려준 길이와 요청 길이를 비교한 sent를 잠금을 다시 잡은 뒤 복사한다.

**변경**　첫 선택 전송 결과만 남긴다. 후속 명령이나 정지 전송으로 덮지 않는다. 부분 쓰기는 이전처럼 취소한다.

**교체 범위**　`6f07207a` 기준 274~275행. `bool sent` 바로 아래의 잠금 획득과 short_write 검사 두 줄을 바꾼다. 다음 link44_check_locked부터 유지한다.

```c
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_AIR48_ENABLED
        if (dp.phase == DP_SELECT) sel67.sent = sent;
#endif
        if (!sent) cancel_bench_trial("short_write");
```

## 6. ESP32 · link44_reply_locked 선택 승인 기록

[esp32_wifi_link/main/bench/link44.inc · 입력 후 179~186행](../../esp32_wifi_link/main/bench/link44.inc#L179-L186)

**역할**　link44_reply_locked가 대조를 통과한 정상 회신을 다음 단계로 넘긴다.

**연결**　SEL 회신 시각과 원래 S41 시각은 모두 STM32 시계에 속한다. dp.last_ack_tick을 갱신하기 직전에 차이를 계산한다.

**변경**　승인된 선택에서는 STM32가 회신에 담은 검사 시각만 알 수 있다. rx는 −1로 남긴다. 기존 회신 수와 ARM 전환은 아래에서 그대로 처리한다.

**교체 범위**　`6f07207a` 기준 153~154행. `dp.last_ack_tick = tick;`과 `dp.waiting = false;`를 바꾼다. 바로 위 link_reply 거부 블록과 아래 KEEP 처리는 유지한다.

```c
#if TMR_AIR48_ENABLED
    if (dp.phase == DP_SELECT) {
        sel67.check = (int)(tick - dp.last_ack_tick);
        memcpy(sel67.why, "accepted", sizeof "accepted");
    }
#endif
    dp.last_ack_tick = tick;
    dp.waiting = false;
```

## 7. ESP32 · link44_reply_locked 거부 회신 검사

[esp32_wifi_link/main/bench/link44.inc · 입력 후 138~159행](../../esp32_wifi_link/main/bench/link44.inc#L138-L159)

**역할**　기다리던 선택 요청과 N67이 일치하는지 판별하고 정지 절차로 전환한다.

**연결**　기존 시간 검사와 정지 ACK 처리를 먼저 거친다. 4바이트 접두어 뒤에 원래 SEL 85바이트, 쉼표로 구분된 8자리 16진수 시각 두 개, 짧은 사유가 온다.

**변경**　요청 전체와 기동 번호·세션·방향·대조 시각이 정확히 맞아야 거부 사유를 채택한다. 형식 오류도 중단한다. N67은 회신 수를 올리거나 ARM을 허용하지 않는다.

**교체 범위**　`6f07207a` 기준 131~133행. `const size_t len = strlen(line);`부터 tick 선언 다음 `#if TMR_AIR48_ENABLED`까지다. 아래 `bool rest`부터 유지한다.

```c
    const size_t len = strlen(line);
    uint32_t tick;
#if TMR_AIR48_ENABLED
    if (!strncmp(line, "N67,", 4)) {
        uint32_t rx, checked;
        const size_t text = 108U;
        if (dp.phase != DP_SELECT || !dp.waiting || !sel67.sent ||
            len <= text || len - text >= sizeof sel67.why ||
            line[89] != ',' || line[98] != ',' || line[107] != ',' ||
            !link44_match(line + 4, 85U, &link44.id, 0U, dp.last_ack_tick, false) ||
            !link44_hex(line + 90, &rx) || !link44_hex(line + 99, &checked) ||
            rx > checked || checked > INT32_MAX || !strcmp(line + text, "accepted") ||
            strspn(line + text, "abcdefghijklmnopqrstuvwxyz_") != len - text) {
            cancel_bench_trial("link_reply");
            return;
        }
        sel67.rx = (int)rx;
        sel67.check = (int)checked;
        memcpy(sel67.why, line + text, len - text + 1U);
        cancel_bench_trial("sel_reject");
        return;
    }
```

## 8. ESP32 · link44_begin_locked 요청 초기화

[esp32_wifi_link/main/bench/link44.inc · 입력 후 96~104행](../../esp32_wifi_link/main/bench/link44.inc#L96-L104)

**역할**　시험마다 예약된 첫 명령 번호와 대조 번호를 기록한다.

**연결**　WebSocket 접수 때 저장한 queued_at_ms에서 같은 ESP32의 S41 수신 처리 시각을 뺀다. 그 뒤의 link_not_ready 검사와 pair41_drop_locked는 유지한다.

**변경**　이전 결과를 비우고 아직 지나지 않은 단계의 시각을 −1로 둔다. 대조 메시지가 접수 후 바뀌어 기준 시각이 역전된 경우에도 −1로 표시한다.

**교체 범위**　`6f07207a` 기준 96~97행. `dp.last_ack_tick = pair41.ms;`부터 `dp.phase = DP_SELECT;`까지다. 바로 뒤의 pending과 dry44_ready_locked 검사를 유지한다.

```c
    dp.last_ack_tick = pair41.ms;
    dp.phase = DP_SELECT;
#if TMR_AIR48_ENABLED
    const uint64_t queued = preview_owner.queued_at_ms;
    sel67 = (sel67_t){.base=base, .offer=pair41.round,
        .admit=queued >= pair41.received && queued - pair41.received < SENSOR41_WAIT ?
            (int)(queued - pair41.received) : -1,
        .tx=-1, .rx=-1, .check=-1};
#endif
```

## 9. ESP32 · pair41_accept 첫 후속 S41 기록

[esp32_wifi_link/main/wifi_link_main.c · 입력 후 2505~2513행](../../esp32_wifi_link/main/wifi_link_main.c#L2505-L2513)

**역할**　STM32가 다시 보낸 대조 메시지의 형식과 번호를 확인한다.

**연결**　위의 new_offer 취소로 첫 회신 전에 멈춘 경우, 아래의 pair41_drop_locked와 pair41_send가 대조 상태를 바꾸기 전에 값을 보관한다.

**변경**　새 S41에 담긴 번호와 검사 결과를 한 번만 기록한다. CHECK는 ESP 번호가 비어 있는 경우다. 잘못된 행은 in을 읽지 않는다. 기존 취소 동작은 유지한다.

**교체 범위**　`6f07207a` 기준 2495~2496행. `if (reason) {`와 그 안의 `pair41_drop_locked(reason);` 두 줄이다. 바로 아래 `} else {`부터 유지한다.

```c
#if TMR_AIR48_ENABLED
    if (!sel67.pair && !preview_owner.echoes && dp.failure &&
        !strcmp(dp.failure, "new_offer")) {
        sel67.next = ok ? in.round : 0U;
        sel67.pair = reason ? reason : (ok && in.esp ? "MATCH" : "CHECK");
    }
#endif
    if (reason) {
        pair41_drop_locked(reason);
```

## 10. ESP32 · preview_write 전송 직전 검사

[esp32_wifi_link/main/wifi_link_main.c · 입력 후 2291~2305행](../../esp32_wifi_link/main/wifi_link_main.c#L2291-L2305)

**역할**　실제 UART 쓰기 직전에 소유권과 입력 조건을 다시 검사한다.

**연결**　link44_step_locked가 첫 SEL을 보낼 때 잠금을 다시 잡은 상태에서 S41 수신 이후의 경과 시간을 읽는다. 아래의 uart_write_bytes는 기존처럼 잠금 밖에서 실행한다.

**변경**　공중 시험의 첫 선택만 110ms 미만일 때 보낸다. 시각이 역전되거나 여유가 부족하면 sel_window로 취소한다. 기존 실패 사유와 단일 DISARM 경로를 유지한다. 정지 명령에는 이 제한을 적용하지 않는다.

**교체 범위**　`6f07207a` 기준 2291~2295행. `const bool commit`부터 `if (!commit) return -1;`까지다. 위의 now 선언과 아래의 닫는 중괄호 및 uart_write_bytes 호출은 유지한다.

```c
        bool commit = preview_permitted_locked(now) &&
            (!preview_owner.dry44 || (!preview_owner.stop_requested && dry44_inputs_locked(now)));
        if (!commit) dp.failure = preview_owner.loss;
#if TMR_AIR48_ENABLED
        if (commit && preview_owner.dry44 && dp.phase == DP_SELECT) {
            const uint64_t age = now - pair41.received;
            sel67.tx = now >= pair41.received && age <= INT32_MAX ? (int)age : -1;
            if (sel67.tx < 0 || age >= SEL67_LIMIT) {
                cancel_bench_trial("sel_window");
                commit = false;
            }
        }
#endif
        xSemaphoreGive(s_stm_lock);
        if (!commit) return -1;
```

## 11. ESP32 · ws_broadcast 상태 버퍼

[esp32_wifi_link/main/wifi_link_main.c · 입력 후 856~856행](../../esp32_wifi_link/main/wifi_link_main.c#L856-L856)

**역할**　한 탭에 전송할 제어 상태 문자열을 담는다.

**연결**　wifi_control_snapshot이 pv_snapshot에서 만든 JSON을 이 버퍼에 쓴다.

**변경**　공중 시험일 때만 96바이트를 더 확보해 큰 기동 번호와 종료 진단이 함께 들어가게 한다. 전송 길이는 실제 JSON 길이를 쓴다.

**교체 범위**　`6f07207a` 기준 856~856행. `char control[640];` 한 줄만 교체한다. 위의 전처리 지시문과 아래 length 계산은 유지한다.

```c
            char control[TMR_AIR48_ENABLED ? 736 : 640];
```

## 12. ESP32 화면 · start 첫 요청

[esp32_wifi_link/main/ui/air48.inc · 입력 후 93~94행](../../esp32_wifi_link/main/ui/air48.inc#L93-L94)

**역할**　준비된 탭에서 W를 누르고 있는 동안 유효한 번호로 첫 요청을 한 번 보낸다.

**연결**　키 입력과 상태 수신이 start를 호출한다. 기존 ready·prepared·held·live 검사와 키 해제 처리, 5초 준비 만료를 유지한다.

**변경**　받은 지 20ms 이상 지난 화면 번호는 넘기고 W를 계속 누르고 있을 때만 다음 유효한 상태에서 최초 요청을 보낸다. 이미 전송한 요청은 다시 보내지 않는다. note가 start67을 포함한 상태 전체를 저장한다.

**교체 범위**　`6f07207a` 기준 93~93행. `function start(){` 다음 첫 조건 한 줄을 교체한다. 아래 `begin=now();live=true;`부터 유지한다. 두 줄 모두 따옴표와 끝의 역슬래시 n을 포함한다.

```c
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44))return;\n"
    "  if(now()-at>=20)return;\n"
```

## 동작과 판독 기준

- **시간 여유**　STM32는 S41 생성부터 150ms 미만을 허용한다. ESP32는 S41 수신 처리부터 시간을 센다. 115200 8N1에서 두 프레임의 전송에만 약 11.55ms가 걸린다. 수신 처리와 대기 시간을 고려해 ESP32 쪽에 임시로 40ms를 남긴다. 실제 지연의 상한은 아직 모른다. 시한을 늘리면 오래된 선택을 더 오래 허용하게 된다.
- **첫 전송**　ESP32는 처음 60ms 동안 번호를 발급한다. 화면에 도착한 지 20ms 미만일 때만 첫 요청을 보낸다. W를 놓거나 탭이 비활성화되면 대기를 취소한다. ESP32는 UART 쓰기 직전 110ms 경계에서 한 번 더 막는다. 무선 지연이나 스케줄링으로 W가 항상 승인된다는 보장은 없다.
- **정상 경로**　SEL의 유효한 회신만 ARM으로 이어진다. ZERO와 START, 첫 유지 요청 및 기존 검사를 거쳐야 출력이 가능하다. 실제 구동 전후의 차단 조건은 그대로 둔다.
- **중단 경로**　첫 선택을 취소하면 기존 DISARM 회신과 두 정지 표본을 계속 요구한다. 자동 재전송하지 않는다. 손상된 요청, 송신 대기, 회신 누락 등에서는 거부 사유가 도달하지 않을 수 있다. 잘못된 N67은 구동 허가나 정지 증거로 쓰지 않는다.

### 저장 JSON

기존 schema 48의 `events`에서 정지 절차가 시작된 뒤 `event=state`인 항목의 `start67`을 본다. 진단은 시험 소유자에게만 전송한다. 브라우저의 `ms`는 요청 전송 이후의 시간이다. 아래 시각은 각 보드가 대조 메시지를 기준으로 센 경과 시간이다. 알 수 없는 시각은 −1이다.

| 필드 | 의미 |
|---|---|
| `base`, `offer` | 첫 명령 번호와 대조 번호. 기동 번호와 세션도 함께 대조한다. |
| `admit`, `tx`, `sent` | ESP32가 접수했을 때와 UART 쓰기 직전의 경과 ms, 쓰기 함수가 전체 길이를 반환했는지 여부. 선로 전달과 STM32 수신은 별도다. |
| `rx`, `check`, `why` | STM32가 거부한 경우 수신 처리 시작과 검사 시점의 경과 ms 및 사유. 승인 시에는 `check`와 `accepted`만 있다. 빈 문자열은 명시적 회신 미확인이다. |
| `next`, `pair` | 첫 선택 회신 전에 new_offer로 취소한 경우 첫 후속 S41에 담긴 번호와 검사 결과. 빈 문자열이면 해당 기록이 없다. |

| 관측 | 해석 |
|---|---|
| `sel_window`, `sent=false` | ESP32가 전송 여유 부족으로 선택을 보내지 않았다. 더 일찍 기존 검사에서 막히면 link_not_ready 또는 웹 요청 거부로 남는다. |
| `sel_reject`, `why=expired` | STM32가 150ms 이상에서 거부했다. rx와 check를 비교하면 검사 중 경계를 넘었는지도 구분할 수 있다. |
| `sel_reject`, `why=adc_channel` 등 | STM32가 실제로 보고한 최초 입력 검사 실패다. bound는 같은 STM32 기동에 선택이 이미 성립한 이력이다. |
| `new_offer`, `echoes=0` | 첫 유효 회신을 확인하지 못했다. next와 pair는 대조 상태의 단서다. 이 값만으로 요청 유실을 단정하지 않는다. |
| `why=accepted` | 첫 선택만 승인됐다. 시험 완료 판정은 기존 LINK_OK와 proof47을 따로 본다. |

### 검증과 다음 단계

[검사기](check.py)는 이 문서에서 C 블록과 위치를 읽어 임시 복사본에 적용한다. PC에서 같은 요청의 시한·미도달·입력 거부·거부 메시지 손상·정상 회신·정지 확인과 브라우저의 키 해제 및 JSON 저장 결과를 확인한다. 109ms 전송과 110ms 차단, STM32 149ms 승인과 150ms 거부, 잘못된 요청의 ARM 금지와 정지 증거 보존이 기준이다.

저장 후에는 내가 실제 파일과 비교한다. PC 결과는 보드 빌드·설치·실측을 대신하지 않는다. 이번 입력 범위에 CMakeLists.txt와 .cproject는 없다. 두 보드의 공중 시험 빌드 옵션은 다음 빌드 전에 별도로 확인한다.
