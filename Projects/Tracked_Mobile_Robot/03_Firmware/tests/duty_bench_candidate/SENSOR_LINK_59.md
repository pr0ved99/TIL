# SENSOR-LINK 59 · ESP32 시험 시각 기록

[수정할 wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c) 한 파일에서 **아래쪽 ①을 먼저, 위쪽 ②를 나중에** 교체한다. 행 번호는 55회차 원본 기준이다. 각 블록 오른쪽 위의 복사 기능으로 코드만 옮길 수 있다. 두 구간을 모두 바꾸고 한 번에 저장한다. ①은 ②의 자료형을 사용하므로 중간 상태에서는 빌드하지 않는다.

기존 판정 함수의 입력과 결과를 관찰한다. ARM 승인 후 경과 시간과 엔코더 측정 후 경과 시간을 구분한다. 정지 요청의 승인 응답과 속도 0 보고도 따로 기록한다. [설계·검사와 한계](../../../assets/logs/sensor_design/2026-12-16_sensor_link_59/README.md)

## ① 4320~4385행 · 세 가지 처리 직후 시각 남기기

시작은 `static void preview_tel_locked(const stm_telemetry_t *tel)`이다. 끝은 `static void preview_step(void)`의 닫는 중괄호다. 바로 아래 `#endif`와 `static void stm_uart_handle_line`은 남긴다.

상태 수신, 응답 수신, 주기 처리에서 기존 함수의 호출 전 단계와 호출 후 결과를 비교한다. 승인 번호 검사를 통과해 단계가 바뀔 때만 승인 시각을 적는다. 정지 송신은 최초 시도 시각을 기록한다. 시간 초과로 판정한 후 속도 0이 도착해도 종료 시각과 결과는 유지한다. 새 시험으로 넘어갈 때 이전 기록을 지운다.

```c
/* Observe existing decisions, including zero reports received after expiry.
 * Never refresh an input, grant a request or change a previous verdict. */
static void trace58_after_locked(dp_phase_t before, const stm_telemetry_t *tel, uint64_t now)
{
    trace58_t *r = &pv_trace;
    if (!r->seq) return;
    if (before == DP_ARM && dp.phase == DP_ZERO) {
        r->flags |= TR_ARM;
        r->arm_stm = dp.arm_tick;
        r->arm_esp = (uint32_t)now;
    }
    if (tel && before >= DP_ARM && before <= DP_START &&
        !strcmp(tel->state, "ARMED") && (!(r->flags & TR_REPORT) || !tel->encoder_valid)) {
        /* Prefer an invalid start-up sample over an earlier valid one. */
        r->flags &= ~(TR_PHASE_MASK | TR_SKIPPED);
        r->flags |= TR_REPORT | ((uint32_t)before << TR_PHASE_SHIFT);
        if (!tel->encoder_valid) {
            r->flags |= TR_INVALID;
            if (before == DP_ZERO && dp.phase == DP_ZERO) r->flags |= TR_SKIPPED;
        }
        r->tel_stm = tel->t_ms;
        r->enc_stm = tel->encoder_t_ms;
        r->tel_esp = (uint32_t)now;
    }
    if (!(r->flags & TR_WRITE) && dp.waiting &&
        (dp.phase == DP_STOP || dp.phase == DP_UNCONFIRMED)) {
        r->flags |= TR_WRITE;
        r->write_esp = (uint32_t)dp.sent_at;
    }
    if (before == DP_STOP && dp.phase == DP_STOP_TEL) {
        r->flags |= TR_ACK;
        r->ack_stm = dp.last_ack_tick;
        r->ack_esp = (uint32_t)now;
    }
    if (dp.phase >= DP_PASS && !(r->flags & TR_DECIDED)) {
        r->flags |= TR_DECIDED;
        r->end_esp = (uint32_t)now;
    }
    if (!tel || !(r->flags & TR_WRITE) || (r->flags & TR_ZERO) || !tel->valid ||
        tel->last_seq != r->seq + 4094U || strcmp(tel->state, "DISARMED") ||
        strcmp(tel->reason, "DISARM")) return;
    if (!(r->flags & TR_OFF)) {
        r->flags |= TR_OFF;
        r->off_stm = tel->t_ms;
        r->off_esp = (uint32_t)now;
    }
    if (tel->encoder_valid && dp_zero(tel)) {
        r->flags |= TR_ZERO;
        r->zero_stm = tel->t_ms;
        r->zero_esp = (uint32_t)now;
    }
}

static void preview_tel_locked(const stm_telemetry_t *tel)
{
    preview_check_locked();
    const dp_phase_t before = dp.phase;
    const uint64_t now = wifi_control_now();
    dp_tel(tel, now);
    trace58_after_locked(before, tel, now);
    preview_finish_locked();
}

static void preview_reply(const char *line)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    preview_check_locked();
    const dp_phase_t before = dp.phase;
    const uint64_t now = wifi_control_now();
    dp_reply(line, now);
    trace58_after_locked(before, NULL, now);
    preview_finish_locked();
    xSemaphoreGive(s_stm_lock);
}

/* DISARM can arrive before SELECT has been transmitted. Send just the stop,
 * without selecting, arming, or claiming that STM has acknowledged it. */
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

static void preview_step(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    /* Reopening the page clears only a fully confirmed, retired session.
     * It never selects a plan or sends ARM. Old tickets cannot transfer. */
    if (preview_owner.finished && preview_owner.retired &&
        (dp.phase==DP_PASS || dp.phase==DP_ABORTED) && dp_zero(&s_stm_telemetry) &&
        !strcmp(s_stm_telemetry.state,"DISARMED") && s_stm_telemetry.encoder_valid &&
        wifi_control_now()-s_stm_telemetry.rx_ms<WIFI_CONTROL_TEL_MS) {
        uint32_t old=preview_owner.session;
        if (old<preview_owner.invalid_through) old=preview_owner.invalid_through;
        memset(&dp,0,sizeof dp);
        memset(&pv_trace, 0, sizeof pv_trace);
        memset(&pv_offers,0,sizeof pv_offers);
        memset(&preview_owner,0,sizeof preview_owner);
        preview_owner.invalid_through=old;
        pv_publish_locked();
    }
    const bool permitted = preview_check_locked();
    if (preview_owner.stop_requested && dp.phase == DP_IDLE) {
        preview_stop_only();
    } else if (permitted && preview_owner.pending) {
        preview_owner.pending = false;
        if (!dp_begin(preview_owner.plan, &s_stm_telemetry, wifi_control_now(), true))
            preview_revoke_locked("selection_rejected");
        else
            pv_trace.seq = dp.base + 1U;
    }
    pv_publish_locked();
    xSemaphoreGive(s_stm_lock);
    const dp_phase_t before = dp.phase;
    const uint64_t now = wifi_control_now();
    dp_step(now, permitted);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    trace58_after_locked(before, NULL, now);
    preview_check_locked();
    preview_finish_locked();
    xSemaphoreGive(s_stm_lock);
}
```

## ② 4246~4286행 · 진단 데이터와 관측 메시지

시작은 `/* A queued selection can be revoked before UART sees it, with no stop sent.` 주석이다. 끝은 `static int pv_snapshot(...)`의 닫는 중괄호다. 뒤의 `/* Called only by stm_uart_rx_task.` 주석과 `preview_write` 함수는 남긴다. 파일 앞쪽의 함수 선언은 그대로 둔다.

아래의 `t58`과 `trace58_t`는 58회차 PC 판독기와 맞춘 기록 형식이다. 종료 시 관측 연결에만 이 필드를 추가한다. 잠금 안에서 필요한 값만 복사하고 잠금을 푼 후 변환한다. 공간이 모자라면 기존 결과를 유지하고 진단을 생략한다.

```c
/* SENSOR-LINK 59. Observation only. Access pv_trace under s_stm_lock.
 * The PC reader recognizes the t58 field and compares clocks separately. */
enum {
    TR_ARM = 1, TR_REPORT = 2, TR_INVALID = 4, TR_SKIPPED = 8,
    TR_WRITE = 16, TR_ACK = 32, TR_OFF = 64, TR_ZERO = 128,
    TR_DECIDED = 256, TR_PHASE_SHIFT = 12, TR_PHASE_MASK = 0xf000
};
_Static_assert(DP_ARM == 2 && DP_ZERO == 3 && DP_START == 4, "t58 phase codes");

typedef struct {
    uint32_t flags, seq, arm_stm, arm_esp, tel_stm, enc_stm, tel_esp;
    uint32_t write_esp, ack_stm, ack_esp, off_stm, off_esp;
    uint32_t zero_stm, zero_esp, end_esp;
} trace58_t;
static trace58_t pv_trace;

static int trace58_append(const trace58_t *r, char *dst, size_t size, int len)
{
    /* 4 flag digits + fourteen 32-bit words. Keep the original JSON on overflow. */
    enum { EXTRA = 125 };
    if (!r->seq || !(r->flags & TR_DECIDED) || len <= 0 ||
        (size_t)len >= size || size - (size_t)len <= EXTRA || dst[len-1] != '}') {
        return len;
    }
    int n = snprintf(dst + len - 1, size - (size_t)len + 1,
        ",\"t58\":\"%04" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "\"}",
        r->flags, r->seq, r->arm_stm, r->arm_esp, r->tel_stm, r->enc_stm, r->tel_esp,
        r->write_esp, r->ack_stm, r->ack_esp, r->off_stm, r->off_esp,
        r->zero_stm, r->zero_esp, r->end_esp);
    if (n == EXTRA + 1) return len + EXTRA;
    dst[len-1] = '}';
    dst[len] = 0;
    return len;
}

/* A queued selection can be revoked before UART sees it, with no stop sent.
 * Keep that outcome separate from an acknowledged stop. */
static int pv_snapshot(wifi_ws_session_t *s, char *dst, size_t size)
{
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    const uint64_t now=wifi_control_now();
    const stm_telemetry_t *t=&s_stm_telemetry;
    const bool fresh=t->valid && now>=t->rx_ms && now-t->rx_ms<WIFI_CONTROL_TEL_MS;
    const bool ready=fresh && t->encoder_valid && dp_zero(t) && !strcmp(t->state,"DISARMED");
    const char *phase="WAIT";
    uint32_t ticket=0;
    if (preview_owner.finished) {
        phase=pv_public.phase==DP_PASS ? "PASS" :
              pv_public.phase==DP_ABORTED ? "ABORTED" : "UNCONFIRMED";
    } else if (preview_owner.used) {
        phase=pv_public.phase==DP_IDLE && !preview_owner.live &&
              !preview_owner.stop_requested ? "CANCELLED" :
              (!preview_owner.live || pv_public.phase>=DP_STOP ? "STOPPING" : "RUNNING");
    } else if (ready && wifi_control_ready_locked()) phase="READY";

    for (size_t i=0; i<WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i]!=s || s->id<=preview_owner.invalid_through ||
            s->id==preview_owner.closed[i]) continue;
        if (!strcmp(phase,"READY") || (preview_owner.live && preview_owner.session==s->id))
            ticket=pv_issue_locked(i,s->id,preview_owner.selection,now);
        break;
    }
    const char *reason=pv_public.reason ? pv_public.reason :
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32 ",\"rc\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,(unsigned)preview_owner.plan.target,phase,
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
        t->left_pwm,t->right_pwm,t->left_cps,t->right_cps);
    /* Copy only a completed trial for a non-owner. Format after unlocking. */
    const bool include = preview_owner.finished && s->id != preview_owner.session &&
                         (pv_trace.flags & TR_DECIDED);
    trace58_t snapshot;
    if (include) snapshot = pv_trace;
    xSemaphoreGive(s_stm_lock);
    if (include) len = trace58_append(&snapshot, dst, size, len);
    return len>0 && (size_t)len<size ? len : -1;
}
```

## 저장 후 확인

프로젝트 최상위에서 `python3 -B 03_Firmware/tests/duty_bench_candidate/review59.py --saved`로 저장본을 대조할 수 있다. PC 대조가 끝난 뒤 ESP-IDF 빌드는 별도로 진행한다. 조종 화면은 55회차가 유지된다. 화면 번호로 설치 여부를 판정할 수 없다.
