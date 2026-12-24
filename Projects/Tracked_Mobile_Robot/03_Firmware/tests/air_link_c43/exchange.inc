/* PC experiment only. The two state machines have separate clocks and identities.
 * Their only cross-input is a bounded LF-terminated byte string. No output driver. */
enum { AIR43_BLOCK = 4096, AIR43_MIN_KEEP = 120, AIR43_MAX_KEEP = 220 };
typedef struct {
    uint32_t esp, stm, session, base, offer;
    char tag[MOTOR_BENCH_TAG_LEN + 1];
} air43_binding_t;

static bool binding_ok(const air43_binding_t *b)
{
    motor_bench_t plan;
    return b->esp && b->stm && b->session && b->offer && b->base &&
        b->base <= UINT32_MAX - (AIR43_BLOCK - 1) &&
        motor_bench_decode(b->tag, &plan) &&
        (plan.side == 1 || plan.side == 2) && plan.pattern == 'F' && !plan.pi &&
        plan.value == 90 && plan.run == 5 && !plan.rest && plan.cycles == 1;
}

/* C-42 binding prefix. Each request carries the preceding STM receipt tick
 * (initially the invitation tick). Each response supplies a new STM tick. */
static int air43_line(char *out, size_t capacity, const air43_binding_t *b,
                      const char *op, uint32_t seq, uint32_t tick, bool echo)
{
    int n = snprintf(out, capacity,
        "%s,AS1,%08" PRIX32 ",%08" PRIX32 ",%08" PRIX32 ",%08" PRIX32
        ",%08" PRIX32 ",%s%s%s,%08" PRIX32 ",%08" PRIX32 "\n",
        echo ? "ECHO" : op, b->esp, b->stm, b->session, b->base, b->offer,
        b->tag, echo ? "," : "", echo ? op : "", seq, tick);
    return n > 0 && (size_t)n < capacity ? n : -1;
}

static bool read_tick(const char *line, size_t len, uint32_t *out)
{
    if (len < 10 || len >= WIFI_CONTROL_UART_FRAME_SIZE ||
        line[len-10] != ',' || line[len-1] != '\n') return false;
    uint32_t value = 0;
    for (size_t i = len-9; i < len-1; ++i) {
        unsigned c = (unsigned char)line[i];
        if (c >= '0' && c <= '9') c -= '0';
        else if (c >= 'A' && c <= 'F') c = c - 'A' + 10U;
        else return false;
        value = (value << 4) | c;
    }
    *out = value;
    return true;
}

typedef struct {
    air43_binding_t id;
    uint32_t stamp, offset;
    const char *closed;
} air43_stm_t;

static void stm_close(air43_stm_t *s, const char *why)
{
    if (!s->closed) s->closed = why;
}

/* Independent STM polling, including when no UART bytes arrive. The host supplies
 * the result of local sensor, boot and interlock checks. No ACK can clear a stop. */
static int stm_receive(air43_stm_t *s, uint32_t now, bool estop, bool sensors_ok,
                       const char *line, size_t len, char *reply, size_t capacity)
{
    static const char *const commands[] = {"SEL","ARM","ZERO","START","KEEP"};
    uint32_t dt = now - s->stamp;
    if (estop) stm_close(s, "estop");
    if (!sensors_ok) stm_close(s, "sensor");
    if (dt >= WIFI_CONTROL_STM_TIMEOUT_MS) stm_close(s, "stm_timeout");
    if (s->closed || !line) return 0;
    if (!binding_ok(&s->id) || s->offset >= AIR43_BLOCK - 1) {
        stm_close(s, "scope");
        return 0;
    }
    const char *op = commands[s->offset < 4 ? s->offset : 4];
    uint32_t seq = s->id.base + s->offset;
    char expected[WIFI_CONTROL_UART_FRAME_SIZE];
    int n = air43_line(expected, sizeof expected, &s->id, op, seq, s->stamp, false);
    if (!dt || n < 0 || len != (size_t)n || memcmp(line, expected, len)) {
        stm_close(s, "request");
        return 0;
    }
    n = air43_line(reply, capacity, &s->id, op, seq, now, true);
    if (n < 0) {
        stm_close(s, "reply_size");
        return 0;
    }
    s->stamp = now;
    ++s->offset;
    return n;
}

/* ESP adapter. Only the proposed non-stop exchange is modelled. Use the existing
 * UART owner, final write check, sequence reservation layout and stop path. */
typedef struct {
    air43_binding_t id;
    uint32_t selection;
    uint64_t checked;
} air43_esp_t;

static void esp_stop(const char *why, uint64_t now)
{
    preview_revoke_locked(why);
    cancel_bench_trial(why);
    advance_bench_trial(now, false);
}

static const char *air43_operation(void)
{
    switch (dp.phase) {
    case DP_SELECT: return "SEL";
    case DP_ARM: return "ARM";
    case DP_ZERO: return "ZERO";
    case DP_START: return "START";
    case DP_KEEP1: return "KEEP";
    default: return NULL;
    }
}

static bool current_reply(const air43_esp_t *e, const char *op,
                          const char *line, size_t len, uint32_t *tick)
{
    if (!dp.waiting || !read_tick(line, len, tick)) return false;
    uint32_t delta = *tick - dp.last_ack_tick;
    if (!delta || delta >= WIFI_CONTROL_STM_TIMEOUT_MS ||
        (*tick - dp.last_tel_tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS &&
         dp.last_tel_tick - *tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS)) return false;
    char expected[WIFI_CONTROL_UART_FRAME_SIZE];
    int n = air43_line(expected, sizeof expected, &e->id, op,
                       bench_command_sequence(), *tick, true);
    return n > 0 && len == (size_t)n && !memcmp(line, expected, len);
}

/* One scheduling decision. Stop and expiry beat even a matching reply in this poll.
 * Once stopping, old trial replies are ignored. The actual DISARM ACK and stopped
 * telemetry have their own existing parsers, called separately by the host. */
static void esp_poll(air43_esp_t *e, uint64_t now, bool stop, bool link_ok,
                     const char *reply, size_t len)
{
    if (dp.phase >= DP_STOP) {
        advance_bench_trial(now, false);
        return;
    }
    const char *op = air43_operation();
    const char *reason = NULL;
    if (stop || preview_owner.stop_requested) reason = "manual_stop";
    else if (now < e->checked || now < dp.last_tel_at) reason = "clock";
    else if (!op || !link_ok || !binding_ok(&e->id) || dp.base != e->id.base ||
        e->id.esp != s_boot_id || e->id.session != preview_owner.session ||
        !e->selection || e->selection != preview_owner.selection ||
        strcmp(e->id.tag, preview_owner.plan.air.tag) ||
        !preview_permitted_locked(now)) reason = "permission";
    else if (now - dp.last_tel_at >= WIFI_CONTROL_TEL_MS) reason = "stale_tel";
    else if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_ACK_MS) reason = "ack_timeout";
    if (reason) {
        esp_stop(reason, now);
        return;
    }
    e->checked = now;
    if (reply) {
        uint32_t tick;
        if (!current_reply(e, op, reply, len, &tick)) {
            esp_stop("reply", now);
            return;
        }
        dp.last_ack_tick = tick;
        dp.waiting = false;
        if (dp.phase == DP_KEEP1) ++dp.keeps;
        else dp.phase = (dp_phase_t)(dp.phase + 1);
        return;
    }
    if (dp.waiting) return;
    if (dp.phase == DP_KEEP1) {
        if (now - dp.sent_at >= AIR43_MAX_KEEP || dp.keeps >= 4090U) {
            esp_stop(dp.keeps >= 4090U ? "sequence" : "keep_late", now);
            return;
        }
        if (now - dp.sent_at < AIR43_MIN_KEEP) return;
    }
    char line[WIFI_CONTROL_UART_FRAME_SIZE];
    int n = air43_line(line, sizeof line, &e->id, op, bench_command_sequence(),
                       dp.last_ack_tick, false);
    if (n < 0 || preview_write(STM_UART_PORT, line, n) != n) {
        esp_stop("short_write", now);
        return;
    }
    dp.sent_at = now;
    dp.waiting = true;
}
