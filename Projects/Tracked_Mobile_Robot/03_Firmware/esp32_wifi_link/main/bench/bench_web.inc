/* Read-only DISARM evidence for the link test. A tick of zero is valid. */
typedef struct {
    unsigned stage; /* 0 no write, 1 written, 2 ACK, 3 stopped TEL pair */
    uint32_t stm, stop, ack, first, second;
} stop_evidence47_t;

enum { SEL67_LIMIT = SENSOR41_WAIT - (TMR_DRIVE_LINK_ENABLED ? 40 : 0) };
_Static_assert(SEL67_LIMIT > WS_PERIOD_MS, "selection window");
#if TMR_DRIVE_LINK_ENABLED
typedef struct {
    uint32_t base, offer, next;
    int admit, tx, rx, check;
    bool sent;
#if TMR_GROUND180_ENABLED
    unsigned hit[2]; /* one-based GD2 levels, zero for no qualifying pair */
#endif
    char why[19];
    const char *pair;
} sel67_t;
static sel67_t sel67;
#endif

/* Publish progress under s_stm_lock. CSV snapshots copy the completed
 * rows under that same lock before writing the HTTP response. */
static struct {
    dp_phase_t phase;
    int proposed;
    unsigned index, sides, corrections;
    uint32_t edge;
    unsigned cap_left, cap_right;
    uint64_t misses;
    int level;
    const char *reason;
    stop_evidence47_t proof;
} pv_public;

/* Called at the end of a UART decision with s_stm_lock already held. */
static void pv_publish_locked(void)
{
    pv_public.phase = dp.phase;
    pv_public.index=dp.points;
    pv_public.edge=dp.point_tick;
    pv_public.corrections=dp.corrections;
    pv_public.cap_left=dp.cap_left;
    pv_public.cap_right=dp.cap_right;
    pv_public.misses=dp.misses;
    pv_public.sides=dp.sides;
    pv_public.level=dp.point_value;
    pv_public.proposed = dp.phase == DP_PASS ? dp.expected : 0;
    pv_public.reason = dp.failure;

    /* Observe transitions already validated by the UART task. Never infer
     * receipt from a write, or a stopped pair from an idle snapshot. */
    stop_evidence47_t *p = &pv_public.proof;
    if (!preview_owner.dry44) {
        *p = (stop_evidence47_t){0};
        return;
    }
    if (!p->stm) p->stm = pair41.stm;
    if (dp.phase == DP_STOP && dp.waiting && p->stage == 0) {
        p->stop = bench_command_sequence();
        p->stage = 1;
    } else if (dp.phase == DP_STOP_TEL && p->stage == 1) {
        p->ack = dp.last_ack_tick;
        p->stage = 2;
    } else if (dp.phase == DP_ABORTED && p->stage == 2) {
        p->first = dp.zero_tick;
        p->second = dp.last_tel_tick;
        p->stage = 3;
    }
#if TMR_TRACK183_ENABLED
    /* Log transitions and requested settings, never browser tickets. */
    static uint32_t previous_base;
    static unsigned previous_stage, previous_phase;
    static char previous_plan[TRK_LEN + 1];
    const char *plan = preview_owner.plan.track.text;
    if (dp.base && (previous_base != dp.base || previous_stage != p->stage ||
        previous_phase != dp.phase || strcmp(previous_plan, plan))) {
        previous_base = dp.base;
        previous_stage = p->stage;
        previous_phase = dp.phase;
        memcpy(previous_plan, plan, sizeof previous_plan);
        history183_item_t *item = history183_next_locked();
        int n = snprintf(item->text, sizeof item->text,
            "P,%" PRIu32 ",%" PRIu32 ",%u,%u,%" PRIu32 ",%" PRIu32 ",%" PRIu32
            ",%" PRIu32 ",%s,%s", p->stm, dp.base, (unsigned)dp.phase, p->stage,
            p->stop, p->ack, p->first, p->second, plan, dp.failure ? dp.failure : "-");
        if (n <= 0 || (size_t)n >= sizeof item->text) strcpy(item->text, "X,proof");
    }
#endif
}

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
    /* An in-flight HOLD or RELEASE may reach a finished trial.
     * Report that ordering separately. Never grant it or refresh the lease. */
    const bool late=parsed && preview_owner.finished && !preview_owner.live &&
        (pv_public.phase==DP_PASS || pv_public.phase==DP_ABORTED) &&
        (m.op==PV_HOLD || m.op==PV_RELEASE) &&
        m.session==preview_owner.session && m.selection==preview_owner.selection &&
        m.boot==preview_owner.boot && preview_session_locked(s,m.boot,m.session,m.request) &&
        m.request==s->last_request_id+1U && (m.op==PV_RELEASE || pv_take_ticket_locked(s,&m));
    const uint32_t passed=late && pv_public.phase==DP_PASS ? m.selection : 0U;
    const uint32_t aborted=late && pv_public.phase==DP_ABORTED ? m.selection : 0U;
    const bool accepted=parsed && !late && pv_admit_locked(s,&m);
    if (!accepted) preview_closed_locked(s->id);
    xSemaphoreGive(s_stm_lock);
#if TMR_TRACK183_ENABLED
    if (!accepted || m.dv1 || m.op==PV_RELEASE) drive_wake_uart();
#endif
    char buf[192];
    const int len=snprintf(buf,sizeof buf,
        "{\"kind\":\"pv_ack\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"q\":%" PRIu32 ",\"accepted\":%s,\"finished_sel\":%" PRIu32
        ",\"aborted_sel\":%" PRIu32 "}",
        s_boot_id,s->id,m.request,accepted?"true":"false",passed,aborted);
    esp_err_t status=ESP_FAIL;
    if (len>0 && (size_t)len<sizeof buf) {
        httpd_ws_frame_t frame={.type=HTTPD_WS_TYPE_TEXT,.payload=(uint8_t *)buf,.len=(size_t)len};
        status=httpd_ws_send_frame(req,&frame);
    }
    if (status!=ESP_OK) wifi_control_closed(s->id);
    return status;
}

/* SENSOR-LINK 62. Observer only, under s_stm_lock. The existing hook
 * names are retained. TR_ZERO now means a completed pair in t62. */
enum {
    TR_ARM = 1, TR_REPORT = 2, TR_INVALID = 4, TR_SKIPPED = 8,
    TR_WRITE = 16, TR_ACK = 32, TR_OFF = 64, TR_ZERO = 128,
    TR_DECIDED = 256, TR_LEFT_SAME = 512, TR_RIGHT_SAME = 1024,
    TR_PHASE_SHIFT = 12, TR_PHASE_MASK = 0xf000
};
_Static_assert(DP_ARM == 2 && DP_ZERO == 3 && DP_START == 4, "t62 phase codes");

typedef struct {
    uint32_t flags, seq, arm_stm, arm_esp, tel_stm, enc_stm, tel_esp;
    uint32_t write_esp, ack_stm, ack_esp, off_stm, off_esp;
    uint32_t pair_stm, zero_esp, end_esp;
} trial_trace_t;
static trial_trace_t pv_trace;

static int append_trial_trace(const trial_trace_t *r, char *dst, size_t size, int len)
{
    /* 4 flag digits + fourteen 32-bit words. Keep the original JSON on overflow. */
    enum { EXTRA = 125 };
    if (!r->seq || !(r->flags & TR_DECIDED) || len <= 0 ||
        (size_t)len >= size || size - (size_t)len <= EXTRA || dst[len-1] != '}') {
        return len;
    }
    int n = snprintf(dst + len - 1, size - (size_t)len + 1,
        ",\"t62\":\"%04" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "\"}",
        r->flags, r->seq, r->arm_stm, r->arm_esp, r->tel_stm, r->enc_stm, r->tel_esp,
        r->write_esp, r->ack_stm, r->ack_esp, r->off_stm, r->off_esp,
        r->pair_stm, r->zero_esp, r->end_esp);
    if (n == EXTRA + 1) return len + EXTRA;
    dst[len-1] = '}';
    dst[len] = 0;
    return len;
}

#if TMR_TRACK183_ENABLED
#include "drive_view.inc"
#endif

/* A queued selection can be revoked before UART sees it, with no stop sent.
 * Keep that outcome separate from an acknowledged stop. */
static int pv_snapshot(wifi_ws_session_t *s, char *dst, size_t size)
{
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
    /* The normal ticket stays zero. A link ticket is consumed only by this
     * diagnostic or its owner's HOLD. No drive-ready or trial PASS is published. */
    uint32_t k44 = 0;
    const bool dry = preview_owner.dry44;
    bool wait44 = false;
    if (!preview_owner.used && dry44_paired_locked(now) && pv_next != UINT32_MAX) {
        for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
            if (s_sessions[i] != s || s->id <= preview_owner.invalid_through ||
                s->id == preview_owner.closed[i]) continue;
            /* Keep a full display interval plus the UART reserve. */
            wait44 = !dry44_ready_locked(now) ||
                     now - pair41.received + WS_PERIOD_MS >= SEL67_LIMIT;
            if (!wait44) k44 = pv_issue_locked(i, s->id, 0, now);
            break;
        }
    } else if (dry) {
        k44 = ticket;
        ticket = 0;
        if (preview_owner.finished) {
            phase = pv_public.phase == DP_UNCONFIRMED ? "LINK_UNCONFIRMED" :
                (!pv_public.reason && (TMR_DRIVE_LINK_ENABLED ? dp.calculated : preview_owner.echoes == LINK44_COUNT) ?
                 "LINK_OK" : "LINK_ABORTED");
#if TMR_GROUND180_ENABLED
            if (!strcmp(phase, "LINK_OK") && !(sel67.hit[0] && sel67.hit[1]))
                phase = "LINK_LIMIT";
#endif
        } else phase = preview_owner.live && pv_public.phase < DP_STOP ? "LINK" : "LINK_STOP";
    }
    const char *reason=pv_public.reason ? pv_public.reason :
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_TRACK183_ENABLED
        ",\"tx1\":true"
#elif TMR_AIR182_ENABLED
        ",\"ar1\":true"
#elif TMR_GROUND181_ENABLED
        ",\"gd4\":true"
#elif TMR_GROUND180_ENABLED
        ",\"gd2m\":true"
#elif TMR_GROUND179_ENABLED
        ",\"gd1\":true"
#endif
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32 ",\"rc\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,(unsigned)preview_owner.plan.target,phase,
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
            ",\"k44\":%" PRIu32 ",\"echoes\":%u,\"drive\":" TMR_PAIR_DRIVE "%s}",
            k44, preview_owner.echoes, wait44 ? ",\"wait44\":true" : "");
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
#if TMR_MANUAL_ENABLED
    /* Keep the terminal proof small. Active snapshots retain exact 64-bit counts. */
    if (dry && preview_owner.live && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
#if TMR_TRACK183_ENABLED
            ",\"edit\":%s,\"plan\":\"%s\""
            ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
            preview_owner.adjustable ? "true" : "false",preview_owner.plan.track.text,
#else
            ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
#endif
            t->t_ms, t->left_count, t->right_count);
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
#endif
    if (!dry && preview_owner.plan.air.tag[0] && len>0 && (size_t)len<size) {
        const motor_bench_t p = preview_owner.plan.air;
        int more = snprintf(dst+len-1,size-(size_t)len+1,
            ",\"air\":\"%s\",\"motion\":\"%c\",\"edge\":%" PRIu32
            ",\"tick\":%" PRIu32 ",\"enc\":%" PRIu32 ",\"arm\":%" PRIu32
            ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
            p.tag, p.pattern=='R' ? 'S' : 'W', pv_public.edge,
            t->t_ms,t->encoder_t_ms,t->encoder_arm_seq,t->left_count,t->right_count);
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (preview_owner.plan.track_pair && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"tracks\":\"%s\"}",track_pair_code(preview_owner.plan.track_pair));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (preview_owner.plan.ground.cps && len>0 && (size_t)len<size) {
        const ground_profile_t p = preview_owner.plan.ground;
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"motion\":\"%c\",\"launch\":[%d,%d],\"seconds\":%u,\"goal\":%d,\"limit\":%u,\"updates\":%u,\"ctl\":\"%s\"}",
            ground_motion(p), ground_sign(p,0) * ground_start_pm(p,0), ground_sign(p,1) * ground_start_pm(p,1),
            p.seconds, p.cps, p.limit,
            pv_public.corrections,bench_mode_label(preview_owner.plan.ctl));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    /* Tag only actual launch TEL samples. A first DRIVE may arrive before
     * its corresponding TEL. Keep both clocks in STM time, including wrap. */
    if (preview_owner.plan.ground.start_pm && pv_public.index == 1U &&
        pv_public.corrections <= 1U && fresh && t->encoder_valid &&
        t->left_pwm && t->right_pwm && len > 0 && (size_t)len < size) {
        const uint32_t ms = t->t_ms - pv_public.edge;
        if (ms < 1000U && (!pv_public.corrections || ms < dp.rows[0].ms)) {
            const size_t room = size - (size_t)len + 1U;
            int more = snprintf(dst + len - 1, room, ",\"launchSampleMs\":%" PRIu32 "}", ms);
            if (more <= 0 || (size_t)more >= room) len = -1;
            else len += more - 1;
        }
    }
    if (preview_owner.plan.ctl == SPEED_MODE_PI && s->id == preview_owner.session &&
        len > 0 && (size_t)len < size) {
        const unsigned count = pv_public.corrections;
        if (count > ground_report_limit(preview_owner.plan.ground)) len = -1;
        else {
            size_t room = size - (size_t)len + 1U;
            int more = snprintf(dst + len - 1, room, ",\"g\":[%" PRIu32 ",%" PRIu32 "]}",
                                count ? dp.base + 1U : 0U, count ? dp.first_pwm_ms : 0U);
            if (more <= 0 || (size_t)more >= room) len = -1;
            else len += more - 1;
            for (unsigned i = count > 2U ? count - 2U : 0U; i < count && len > 1; ++i) {
                room_row_t r = dp.rows[i];
                room = size - (size_t)len + 2U;
                more = snprintf(dst + len - 2, room,
                    ",[%u,%u,%" PRIi32 ",%" PRIi32 ",%d,%d]]}",
                    (unsigned)r.ms, (unsigned)r.applied, r.lc, r.rc,
                    (int)r.lp, (int)r.rp);
                if (more <= 0 || (size_t)more >= room) len = -1;
                else len += more - 2;
            }
        }
    }
    if (preview_owner.plan.ctl == SPEED_MODE_PI && ground_valid(preview_owner.plan.ground) && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"capL\":%u,\"capR\":%u}",pv_public.cap_left,pv_public.cap_right);
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (s->id == preview_owner.session && dp.output.site &&
        !strcmp(reason, "output") && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"out\":[%" PRIu32 ",%" PRIu32 ",%" PRIi32 ",%" PRIi32
            ",%" PRIi32 ",%" PRIi32 "]}",
            dp.output.site, dp.output.elapsed, dp.output.ql, dp.output.qr,
            dp.output.al, dp.output.ar);
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
    /* Copy only a completed trial for a non-owner. Format after unlocking. */
    const bool include = preview_owner.finished && s->id != preview_owner.session &&
                         (pv_trace.flags & TR_DECIDED);
    trial_trace_t snapshot;
    if (include) snapshot = pv_trace;
    const bool report47 = dry && s->id == preview_owner.session &&
                          (preview_owner.finished || pv_public.proof.stage);
    const stop_evidence47_t proof = pv_public.proof;
#if TMR_DRIVE_LINK_ENABLED
    const sel67_t d = sel67;
#endif
    xSemaphoreGive(s_stm_lock);
#if TMR_DRIVE_LINK_ENABLED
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
#if TMR_GROUND180_ENABLED
    if (report47 && d.base && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room, ",\"hit\":[%u,%u]}", d.hit[0], d.hit[1]);
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
#endif
    if (include) len = append_trial_trace(&snapshot, dst, size, len);
    if (report47 && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"proof47\":{\"stage\":%u,\"stm\":%" PRIu32 ",\"stop\":%" PRIu32
            ",\"ack\":%" PRIu32 ",\"first\":%" PRIu32 ",\"second\":%" PRIu32 "}}",
            proof.stage, proof.stm, proof.stop, proof.ack, proof.first, proof.second);
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
#if TMR_TRACK183_ENABLED
    /* Attach an optional STM32 result only to the owner's terminal snapshot. */
    if (report47 && d.base && proof.stm && len > 1 && (size_t)len < size &&
        (!strcmp(phase, "LINK_OK") || !strcmp(phase, "LINK_ABORTED") ||
         !strcmp(phase, "LINK_UNCONFIRMED"))) {
        char key[48];
        int n = snprintf(key, sizeof key, "R183,%" PRIu32 ",TRK183,base=%" PRIu32 ",",
                        proof.stm, d.base);
        if (n > 0 && (size_t)n < sizeof key) {
            xSemaphoreTake(s_stm_lock, portMAX_DELAY);
            const uint64_t head = history183_head;
            for (unsigned i = 0; i < HISTORY183_CAP && i < head; ++i) {
                const char *line = history183[(head - 1U - i) % HISTORY183_CAP].text;
                if (strncmp(line, key, (size_t)n)) continue;
                /* history183_diag checked the CRC. Keep proof47 even if full. */
                const char tag[] = ",\"r183\":\"";
                const size_t bytes = strlen(line);
                if (bytes < 192 && size - (size_t)len > sizeof tag + bytes &&
                    bytes == strspn(line, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                                          "abcdefghijklmnopqrstuvwxyz0123456789,=_-")) {
                    /* Replace the closing brace. Net growth include the closing quote. */
                    char *p = dst + len - 1;
                    memcpy(p, tag, sizeof tag - 1U);
                    memcpy(p + sizeof tag - 1U, line, bytes);
                    memcpy(p + sizeof tag - 1U + bytes, "\"}", 3);
                    len += (int)(sizeof tag + bytes);
                }
                break;
            }
            xSemaphoreGive(s_stm_lock);
        }
    }
#endif
    return len>0 && (size_t)len<size ? len : -1;
}

/* Terminal snapshot only. A CSV read never claims a session or extends a lease. */
static esp_err_t room_csv_get(httpd_req_t *req)
{
    room_row_t rows[GROUND_REPORT_CAPACITY];
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const unsigned count = pv_public.corrections;
    const bool pass = pv_public.phase == DP_PASS;
    const bool ok = preview_owner.finished && !preview_owner.live &&
        preview_owner.plan.ctl == SPEED_MODE_ROOM && dp.plan.ctl == SPEED_MODE_ROOM &&
        (pass || pv_public.phase == DP_ABORTED) && count && count <= GROUND_REPORT_CAPACITY;
    const uint32_t session = preview_owner.session, sel = preview_owner.selection;
    const uint32_t arm = dp.base + 1U, first = dp.first_pwm_ms;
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
            ",%u,%u,%u,%u,%u,%d,%d,%" PRIi32 ",%" PRIi32 ",%d,%d\n",
            s_boot_id, session, sel, arm, pass ? "PASS" : "ABORTED", first, count, i+1U,
            (unsigned)r.ms, (unsigned)r.applied, (unsigned)r.source, (int)r.left,
            (int)r.right, r.lc, r.rc, (int)r.lp, (int)r.rp);
        if (n<=0 || (size_t)n>=sizeof line ||
            httpd_resp_send_chunk(req, line, n) != ESP_OK) return ESP_FAIL;
    }
    return httpd_resp_send_chunk(req, NULL, 0);
}
