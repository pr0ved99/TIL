/* GD2 shares GD1's direction, encoder window, skew and settling guards.
 * A level contains two separate forward-progress intervals per track. */
_Static_assert(G180_CAP <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G180_LIMIT_MS <= GROUND_BOOST_MS, "GD2 output bounds");
static struct {
    uint32_t start, anchor_ms, anchor[2];
    unsigned hit[2], halves, keep, start_rx_index;
    unsigned char dt[2 * G180_LEVELS], counts[2 * G180_LEVELS][2];
    char offer[5];
} g180;

static void g180_begin(uint32_t at)
{
    g180.start = g180.anchor_ms = at;
    g180.keep = dry44.index;
    for (unsigned i = 0; i < 2; ++i) g180.anchor[i] = g179.axis[i].progress;
}

/* Never issue a queued increase after a fault, stale count or incomplete RX. */
static bool g180_can_write(uint32_t at, int left, int right)
{
    const int request[2] = {left, right};
    if (dry44.index <= g180.keep || at - g179.pending_ms > 5U || at - air48.on >= G180_LIMIT_MS ||
        g179.updates >= G180_LEVELS - 1U || g180.halves != (g179.updates + 1U) * 2U)
        return false;
    for (unsigned i = 0; i < 2; ++i) {
        int expected = g179.axis[i].applied + (g180.hit[i] ? 0 : G180_STEP);
        if (request[i] != expected || expected < G179_START || expected > G180_CAP)
            return false;
    }
    return !g180.hit[0] || !g180.hit[1];
}

static bool g180_moving(unsigned n, unsigned i)
{
    return g180.counts[n][i] * G180_HALF_MS >= G180_MIN * g180.dt[n];
}

static const char *g180_observe(uint32_t sample, uint32_t now)
{
    if (g179.pending) return NULL;
    unsigned n = g180.halves;
    if (n >= 2U * G180_LEVELS || n / 2U != g179.updates) return "ramp_state";
    /* A poll can still see the last sample from before the PWM write. */
    if (sample - g180.start > now - g180.start) return NULL;
    uint32_t dt = sample - g180.anchor_ms;
    if (dt < G180_HALF_MS) return NULL;
    if (dt > G180_HALF_MS + 20U || now - sample > 5U) return "ramp_sample";
    for (unsigned i = 0; i < 2; ++i) {
        uint32_t count = g179.axis[i].progress - g180.anchor[i];
        if (count * 1000U >= G179_MAX_CPS * dt) return "speed";
        if (g180.hit[i] && !count) return "stalled";
        g180.counts[n][i] = (unsigned char)count;
        g180.anchor[i] = g179.axis[i].progress;
    }
    g180.dt[n] = (unsigned char)dt;
    g180.anchor_ms = sample;
    ++g180.halves;
    if (!(n & 1U)) return NULL;

    unsigned level = g179.updates + 1U;
    for (unsigned i = 0; i < 2; ++i) {
        if (g180_moving(n - 1U, i) && g180_moving(n, i)) {
            if (!g180.hit[i]) g180.hit[i] = level;
        } else if (g180.hit[i]) return "lost_motion";
    }
    if ((g180.hit[0] && g180.hit[1]) || level == G180_LEVELS) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
        return NULL;
    }
    for (unsigned i = 0; i < 2; ++i)
        g179.axis[i].next = g179.axis[i].applied + (g180.hit[i] ? 0 : G180_STEP);
    g179.pending_ms = sample;
    g179.pending = true;
    return NULL;
}

/* Report the checked pair on KEEP even between two 100 ms TEL frames.
 * After power-off the pair is historical, not an instruction to reapply it. */
static const char *g180_levels(char kind)
{
    const unsigned l = 1U + (unsigned)(g179.axis[0].applied - G179_START) / G180_STEP;
    const unsigned r = 1U + (unsigned)(g179.axis[1].applied - G179_START) / G180_STEP;
    g180_action(g180.offer, kind, l, r);
    return g180.offer;
}

/* Emit only after stop. Each triple is elapsed ms, left counts, right counts. */
static int g180_log(char *dst, unsigned size)
{
    int used = snprintf(dst, size,
        "GND180,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "step_ms=50,steps=%u,l=%u,r=%u,dl=%lu,dr=%lu,windows=",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        g179.axis[0].applied ? g179.updates + 1U : 0U, g180.hit[0], g180.hit[1],
        (unsigned long)g179.axis[0].progress, (unsigned long)g179.axis[1].progress);
    if (used < 0 || (unsigned)used >= size) return -1;
    for (unsigned n = 0; n < g180.halves; ++n) {
        int add = snprintf(dst + used, size - used, "%s%u:%u:%u", n ? "/" : "",
            (unsigned)g180.dt[n], (unsigned)g180.counts[n][0], (unsigned)g180.counts[n][1]);
        if (add < 0 || (unsigned)add >= size - used) return -1;
        used += add;
    }
    if (size - used < 3U) return -1;
    memcpy(dst + used, "\r\n", 3U);
    return used + 2;
}
