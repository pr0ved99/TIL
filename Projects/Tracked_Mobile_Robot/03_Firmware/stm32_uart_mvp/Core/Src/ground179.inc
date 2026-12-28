/* GD1 PI, GD2 ramp, GD3 fixed pulse. Only the voltage-guarded dispatcher. */
_Static_assert(G179_START <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G179_CAP == GROUND_PI_MAX_PM && G179_GOAL == GROUND_TURN_CPS &&
               G179_SECONDS == GROUND_TURN_SECONDS, "GD1 profile");

#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
typedef int32_t g179_pos_t;
#else
typedef uint32_t g179_pos_t;
#endif

typedef struct {
    g179_pos_t progress, anchor;
    uint32_t peak, back;
    int32_t cps, integral;
    int applied, next;
} g179_axis_t;

static struct {
    g179_axis_t axis[2];
    uint32_t window, pending_ms, first_ms;
    unsigned good, updates, first[2];
    bool seen, pending;
#if TMR_GROUND181_ENABLED
    unsigned start_rx_index, intervals;
    uint32_t elapsed[G181_STEPS];
    int32_t last[2], delta[G181_STEPS][2];
#endif
} g179;

#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#elif TMR_GROUND181_ENABLED
_Static_assert(G181_LEFT <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G181_RIGHT <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G181_LIMIT_MS <= GROUND_BOOST_MS, "GD3 output bounds");

/* The wall clock ends PWM even if the latest encoder sample is older.
 * Use the actual sample intervals for the rate, never pad a missing one. */
static const char *g181_observe(uint32_t sample, uint32_t now)
{
    const unsigned n = g179.intervals;
    const uint32_t age = now - air48.on;
    if (n >= G181_STEPS) return "hold_state";
    if (age < (n + 1U) * G181_STEP_MS) return NULL;
    const bool last = age >= G181_LIMIT_MS;
    if (last) motor_output_stop_all();
    const uint32_t stamp = sample - air48.on;
    const uint32_t dt = stamp - (n ? g179.elapsed[n - 1U] : 0U);
    if (stamp > age || now - sample > 20U || dt < 60U || dt > 140U ||
        age > (n + 1U) * G181_STEP_MS + 20U ||
        last != (n + 1U == G181_STEPS)) return "hold_sample";

    g179.elapsed[n] = stamp;
    ++g179.intervals;
    for (unsigned i = 0; i < 2; ++i) {
        g179.delta[n][i] = g179.axis[i].progress - g179.last[i];
        g179.last[i] = g179.axis[i].progress;
    }
    for (unsigned i = 0; i < 2; ++i) {
        const int32_t count = g179.delta[n][i];
        if (count < 0) return i ? "reverse_r" : "reverse_l";
        if (!count) return i ? "stalled_r" : "stalled_l";
        if (count * 1000 < G181_MIN_CPS * (int32_t)dt)
            return i ? "slow_r" : "slow_l";
        if (count * 1000 >= G179_MAX_CPS * (int32_t)dt) return "speed";
    }
    if (last) {
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
    }
    return NULL;
}

/* Each triple contains end time from PWM on, left and right increments. */
static int g181_log(char *dst, unsigned size)
{
    int used = snprintf(dst, size,
        "GND181,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "dl=%ld,dr=%ld,windows=",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        (long)g179.axis[0].progress, (long)g179.axis[1].progress);
    if (used < 0 || (unsigned)used >= size) return -1;
    for (unsigned n = 0; n < g179.intervals; ++n) {
        int add = snprintf(dst + used, size - used, "%s%lu:%ld:%ld", n ? "/" : "",
            (unsigned long)g179.elapsed[n], (long)g179.delta[n][0], (long)g179.delta[n][1]);
        if (add < 0 || (unsigned)add >= size - used) return -1;
        used += add;
    }
    if (size - used < 3U) return -1;
    memcpy(dst + used, "\r\n", 3U);
    return used + 2;
}
#else
/* Fixed-point PI in 0.000001 permille. Same gains, anti-windup and cap
 * as the 400 CPS loop. Only the first two feedforward values differ. */
static int g179_pi(g179_axis_t *a, uint32_t dt, unsigned n)
{
    const int32_t base = ground_base_milli(G179_GOAL);
    const int32_t cap = G179_CAP * 1000;
    if (base <= 0 || base > cap || dt < 100U || dt > 120U ||
        a->cps <= 0 || a->cps >= G179_MAX_CPS) return 0;
    const int32_t ff = n == 0 ? cap : n == 1 ? (cap + base) / 2 : base;
    const int32_t err = G179_GOAL - a->cps;
    const int32_t p = (ff + 100 * err) * 1000;
    if (p < 500000) return 0;
    int32_t sum = a->integral + 200 * err * (int32_t)dt;
    if (sum < -10000000) sum = -10000000;
    if (sum > 12000000) sum = 12000000;
    if (!((err > 0 && p + sum >= cap * 1000) || (err < 0 && p + sum < 500000)))
        a->integral = sum;
    int32_t raw = p + a->integral;
    if (raw < 500000) return 0;
    return raw >= cap * 1000 ? G179_CAP : (raw + 500000) / 1000000;
}
/* A bounded settling excursion is allowed only after BOTH outputs read zero. */
static bool g179_settling(g179_axis_t *a, uint32_t pos, uint32_t ms, uint32_t now)
{
    if (pos < a->progress) {
        uint32_t before = air48.last_sample - air48.off, after = ms - air48.off;
        if (!before || before >= after || after > now - air48.off ||
            now - air48.off > (a->back ? 200U : 100U) || a->progress - pos != 1U)
            return false;
        if (!a->back) {
            a->back = after;
            a->peak = a->progress;
        }
    }
    return !a->back || (pos <= a->progress && a->peak - pos <= 4U);
}
#endif

/* Called from the RX and TX guards. Stage at most one pair per joint
 * encoder window. Only the foreground after RX may commit PWM. */
static const char *g179_observe(encoder_sample_t e, uint32_t now, bool pending_irq)
{
    const bool run = air48.phase == A48_RUN, coast = air48.phase >= A48_COAST;
    const bool moving = run || coast;
    const int64_t raw[2] = {e.left_count, e.right_count};
    const int64_t origin[2] = {dry44.left, dry44.right};
    const int64_t cps[2] = {s_left_cps, -(int64_t)s_right_cps};
    g179_pos_t pos[2];
    bool changed = false;
    const uint32_t tick = air48.left_ms, dt = tick - g179.window;
    const bool window = moving && dt;
    if (window && (e.sample_ms != tick || dt < 100U || dt > 120U)) return "window";
#if TMR_GROUND180_ENABLED
    if (run && now - air48.on >= G180_LIMIT_MS) return "ramp_timeout";
#elif TMR_GROUND179_ENABLED
    if (run && !g179.updates && now - air48.on >= GROUND_BOOST_MS)
        return g179.good < 2U ? "no_start" : "launch_timeout";
    if (run && g179.pending && now - g179.pending_ms > 5U) return "rx_timeout";
#endif
    if (pending_irq) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
    }
    for (unsigned i = 0; i < 2; ++i) {
        g179_axis_t *a = &g179.axis[i];
#if TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED
        if (!g180_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
#else
        if (i ? raw[i] > origin[i] : raw[i] < origin[i]) return "reverse";
        const uint64_t distance = i ? (uint64_t)origin[i] - (uint64_t)raw[i] :
                                      (uint64_t)raw[i] - (uint64_t)origin[i];
        if (distance >= G179_DISTANCE) return "distance";
        pos[i] = (uint32_t)distance;
#endif
        if (!moving && (pos[i] || cps[i])) return "not_still";
        if (cps[i] >= G179_MAX_CPS || cps[i] <= -G179_MAX_CPS) return "speed";
        if (air48.last_sample == e.sample_ms &&
            (pos[i] != a->progress || cps[i] != a->cps)) return "sample";
        if (pending_irq) continue;
#if TMR_GROUND181_ENABLED
        if (run && cps[i] < 0) return i ? "reverse_r" : "reverse_l";
#elif TMR_GROUND179_ENABLED
        if (coast && !air48.offered) {
            if (!g179_settling(a, pos[i], e.sample_ms, now)) return "reverse";
        } else if (pos[i] < a->progress || cps[i] < 0) return "reverse";
#endif
        if (window) {
            int32_t delta = (int32_t)pos[i] - (int32_t)a->anchor;
            if (delta * 1000 / (int32_t)dt != cps[i]) return "window";
            if (run && g179.good >= 2U && (!delta || !cps[i])) return "stalled";
            a->anchor = pos[i];
        } else if (moving && cps[i] != a->cps) return "window";
        if (pos[i] != a->progress || cps[i]) changed = true;
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
    if (pending_irq) return NULL;
#if TMR_GROUND181_ENABLED
    if (run) {
        const char *fault = g181_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND180_ENABLED
    if (run) {
        const char *fault = g180_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#else
    if (run && window) {
        /* The first window can include time before PWM. Do not count it. */
        if (g179.good >= 2U) {
            if (g179.pending) return "rx_timeout";
            for (unsigned i = 0; i < 2; ++i) {
                g179_axis_t *a = &g179.axis[i];
                a->next = g179_pi(a, dt, g179.updates);
                if (!a->next || a->next > G179_CAP) return "pi";
            }
            g179.pending = true;
            g179.pending_ms = tick;
        } else {
            g179.good = g179.seen && cps[0] && cps[1] ? g179.good + 1U : 0U;
            g179.seen = true;
        }
    }
#endif
    if (window) g179.window = tick;
    if (coast) {
        if (changed) {
            if (air48.offered) return "moved_after_rest";
            air48.still = now;
        }
        if (air48.still - air48.off >= 1600U) return "coast";
        if (!air48.confirmed && now - air48.still >= 400U) return "quiet_timeout";
    }
    air48.last_sample = e.sample_ms;
    air48.poll = now;
    return NULL;
}
