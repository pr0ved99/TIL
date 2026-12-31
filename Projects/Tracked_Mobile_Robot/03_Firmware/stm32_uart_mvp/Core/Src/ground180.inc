/* M50 logs signed travel. Only two positive intervals qualify as a hit. */
_Static_assert(G180_CAP <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G180_LIMIT_MS <= GROUND_BOOST_MS, "GD2 output bounds");
static struct {
    uint32_t start, anchor_ms, max_wait_ms;
    int32_t anchor[2];
    unsigned hit[2], halves, keep, start_rx_index;
    uint8_t dt[2 * G180_LEVELS];
    int8_t counts[2 * G180_LEVELS][2];
    char offer[5];
} g180;

static void g180_begin(uint32_t at)
{
    g180.start = g180.anchor_ms = at;
    g180.keep = dry44.index;
    for (unsigned i = 0; i < 2; ++i) g180.anchor[i] = g179.axis[i].progress;
}

/* A hit is final for this selection. The next write removes that PWM.
 * During the pending interval the previous pair is still being checked. */
static int g180_duty(unsigned axis, unsigned level)
{
    if (g180.hit[axis] && g180.hit[axis] < level) return 0;
    return G179_START + (int)(level - 1U) * G180_STEP;
}

/* Never issue a queued increase after a fault, stale count or incomplete RX. */
static bool g180_can_write(uint32_t at, int left, int right)
{
    const int request[2] = {left, right};
    if (dry44.index <= g180.keep || at - dry44.stamp >= LINK44_LEASE ||
        at - air48.last_sample > 20U || at - air48.on >= G180_LIMIT_MS ||
        g179.updates >= G180_LEVELS - 1U || g180.halves != (g179.updates + 1U) * 2U)
        return false;
    const unsigned level = g179.updates + 1U;
    for (unsigned i = 0; i < 2; ++i) {
        if (g180.hit[i] > level || g179.axis[i].applied != g180_duty(i, level) ||
            request[i] != g180_duty(i, level + 1U) ||
            (g180.hit[i] ? request[i] != 0 : request[i] != g179.axis[i].applied + G180_STEP) ||
            request[i] < 0 || request[i] > G180_CAP)
            return false;
    }
    return left || right;
}

static bool g180_moving(unsigned n, unsigned i)
{
    int count = g180.counts[n][i];
    return count > 0 && count * G180_HALF_MS >= G180_MIN * g180.dt[n];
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
    /* drive_check_safety already checks the current sample age and poll interval. */
    if (dt > G180_HALF_MS + 20U) return "ramp_sample";
    for (unsigned i = 0; i < 2; ++i) {
        int32_t count = g179.axis[i].progress - g180.anchor[i];
        /* Positions are bounded to +/-2099. A valid half has |count| < dt <= 45. */
        uint32_t magnitude = (uint32_t)(count < 0 ? -count : count);
        if (magnitude * 1000U >= G179_MAX_CPS * dt) return "speed";
        if (g179.axis[i].applied != g180_duty(i, g179.updates + 1U))
            return "ramp_state";
        g180.counts[n][i] = (int8_t)count;
        g180.anchor[i] = g179.axis[i].progress;
    }
    g180.dt[n] = (unsigned char)dt;
    g180.anchor_ms = sample;
    ++g180.halves;
    if (!(n & 1U)) return NULL;

    unsigned level = g179.updates + 1U;
    for (unsigned i = 0; i < 2; ++i) {
        if (!g180.hit[i] && g180_moving(n - 1U, i) && g180_moving(n, i))
            g180.hit[i] = level;
    }
    if ((g180.hit[0] && g180.hit[1]) || level == G180_LEVELS) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
        return NULL;
    }
    for (unsigned i = 0; i < 2; ++i)
        g179.axis[i].next = g180_duty(i, level + 1U);
    g179.pending_ms = sample;
    g179.pending = true;
    return NULL;
}

/* Report the checked pair on KEEP even between two 100 ms TEL frames.
 * After power-off the pair is historical, not an instruction to reapply it. */
static const char *g180_levels(char kind)
{
    const unsigned level = g179.updates + 1U;
    const unsigned l = g179.axis[0].applied ? level : g180.hit[0];
    const unsigned r = g179.axis[1].applied ? level : g180.hit[1];
    g180_action(g180.offer, kind, l, r);
    return g180.offer;
}

/* Emit only after stop. Each triple is elapsed ms, left counts, right counts. */
static int g180_log(char *dst, unsigned size)
{
    int used = snprintf(dst, size,
        "GND180,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "step_ms=50,cut=1,m50=1,wait=%lu,steps=%u,l=%u,r=%u,dl=%ld,dr=%ld,windows=",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        (unsigned long)g180.max_wait_ms,
        (g179.axis[0].applied || g179.axis[1].applied) ? g179.updates + 1U : 0U,
        g180.hit[0], g180.hit[1],
        (long)g179.axis[0].progress, (long)g179.axis[1].progress);
    if (used < 0 || (unsigned)used >= size) return -1;
    for (unsigned n = 0; n < g180.halves; ++n) {
        int add = snprintf(dst + used, size - used, "%s%u:%d:%d", n ? "/" : "",
            (unsigned)g180.dt[n], (int)g180.counts[n][0], (int)g180.counts[n][1]);
        if (add < 0 || (unsigned)add >= size - used) return -1;
        used += add;
    }
    if (size - used < 3U) return -1;
    memcpy(dst + used, "\r\n", 3U);
    return used + 2;
}
