/* GD1 PI, GD2 ramp, GD4 / AR1 manual duty. Only the voltage-guarded dispatcher. */
_Static_assert(G179_START <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE &&
               G179_CAP == GROUND_PI_MAX_PM && G179_GOAL == GROUND_TURN_CPS &&
               G179_SECONDS == GROUND_TURN_SECONDS, "GD1 profile");

#if TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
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
#if TMR_MANUAL_ENABLED
    unsigned start_rx_index;
    char reply[5];
#endif
} g179;

#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#elif TMR_TRACK183_ENABLED
#include "track_controller.inc"
#elif TMR_MANUAL_ENABLED
_Static_assert(G181_MAX * 10 <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE, "manual PWM cap");

/* Accept an absolute, checked pair only in a live KEEP. Repeated requests
 * hold the same level. Only air48_start may write after draining RX. */
static bool g181_keep(const char *line, size_t len, unsigned index)
{
    if (len < 5U || line[0] != TMR_MANUAL_KEY || line[1] < '0' || line[1] > '9' ||
        line[2] < '0' || line[2] > '9') return false;
    const unsigned pct = 10U * (unsigned)(line[1] - '0') + (unsigned)(line[2] - '0');
    if (!g181_action(g179.reply, pct) ||
        !air48_match(g179.reply, line, len, &dry44.id, index, dry44.stamp, false))
        return false;
    if (air48.phase == A48_REST) return pct == G181_MIN;
    if (air48.phase != A48_RUN) return false;
    const int pm = (int)pct * 10, change = pm - g179.axis[1].applied;
    if (change < -10 || change > 10) return false;
    g179.axis[0].next = manual_left_pm(pm);
    g179.axis[1].next = pm;
    g179.pending = change != 0;
    return true;
}

/* Final summary. The continuous TEL stream is the applied-duty trace. */
static int g181_log(char *dst, unsigned size)
{
    return snprintf(dst, size,
        TMR_PAIR_NAME ",base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "changes=%u,last_pm=%d,dl=%ld,dr=%ld\r\n",
        (unsigned long)dry44.id.base, air48.end_phase, (unsigned long)air48.on,
        (unsigned long)air48.off, (unsigned long)air48.end_ms, air48.reason,
        g179.updates, g179.axis[1].applied,
        (long)g179.axis[0].progress, (long)g179.axis[1].progress);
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

#if TMR_TRACK183_ENABLED
/* Only a validated ground ROS session can travel beyond the bench range.
 * Subtract in unsigned space. Both signed results must be safe to negate. */
static bool track_position(int64_t from, int64_t to, int32_t *pos)
{
    if (!trk.ros_ground) return g180_position(from, to, pos);
    const uint64_t magnitude = to < from ? (uint64_t)from - (uint64_t)to :
                                           (uint64_t)to - (uint64_t)from;
    if (magnitude > INT32_MAX) return false;
    *pos = to < from ? -(int32_t)magnitude : (int32_t)magnitude;
    return true;
}
#endif

/* In manual mode a slow or stationary driven track is an observation.
 * Every profile checks the encoder sample, position range and absolute speed. */
static const char *drive_monitor_motion(encoder_sample_t e, uint32_t now, bool pending_irq)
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
#if TMR_TRACK183_ENABLED
    if (run && trk.plan.text[1]=='A') {
        for (unsigned i=0;i<2;++i)
            if (!trk.plan.sign[i] && (raw[i]!=origin[i] || cps[i])) return "idle_moved";
    }
#elif TMR_AIR182_ENABLED
    /* With the chassis lifted, the unpowered left track must stay still. */
    if (raw[0] != origin[0] || cps[0]) return "idle_moved";
#endif
    if (pending_irq) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
    }
    for (unsigned i = 0; i < 2; ++i) {
        g179_axis_t *a = &g179.axis[i];
#if TMR_TRACK183_ENABLED
        if (!track_position(i ? raw[i] : origin[i], i ? origin[i] : raw[i], &pos[i]))
            return "distance";
#elif TMR_GROUND180_ENABLED || TMR_MANUAL_ENABLED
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
#if TMR_GROUND179_ENABLED
        if (coast && !air48.offered) {
            if (!g179_settling(a, pos[i], e.sample_ms, now)) return "reverse";
        } else if (pos[i] < a->progress || cps[i] < 0) return "reverse";
#endif
        if (window) {
            const int64_t delta = (int64_t)pos[i] - (int64_t)a->anchor;
            if (delta * 1000 / (int32_t)dt != cps[i]) return "window";
#if TMR_GROUND179_ENABLED
            if (run && g179.good >= 2U && (!delta || !cps[i])) return "stalled";
#endif
            a->anchor = pos[i];
        } else if (moving && cps[i] != a->cps) return "window";
        if (pos[i] != a->progress || cps[i]) changed = true;
        a->progress = pos[i];
        a->cps = (int32_t)cps[i];
    }
#if !TMR_MANUAL_ENABLED
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
#endif
    if (pending_irq) return NULL;
#if TMR_TRACK183_ENABLED
    if (run) {
        const char *failure=track_update_output(now,window,dt);
        if (failure) return failure;
    }
#elif TMR_GROUND180_ENABLED
    if (run) {
        const char *fault = g180_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND179_ENABLED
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
