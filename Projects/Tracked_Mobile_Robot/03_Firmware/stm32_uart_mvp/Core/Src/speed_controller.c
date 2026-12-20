#include "main.h"
#if TMR_DUTY_BENCH_ENABLED
#include "speed_controller.h"
#include "../../../shared/ground_pi.h"
#include <stddef.h>

/* Times follow the existing duty_trial guard. This is not a startup controller. */
enum { MAX_PM = 100, LEASE_MS = 300, FRESH_MS = 20, POLL_MS = 20, WINDOW_MS = 100 };

static speed_result_t zero(speed_status_t reason)
{
    return (speed_result_t){.pm = {0, 0}, .status = reason};
}

static bool valid_gain(uint16_t k)
{
    return k == 0 || k == 25 || k == 50 || k == 75 ||
           k == 100 || k == 150 || k == 200 || k == 300;
}

/* 280..320 use the fits from 66. At +500 use the 90 permille bench
 * starting point, without extrapolating the low-speed fit. */
static int32_t base_milli(int32_t target)
{
    switch (target) {
    case  280: return 66323;
    case  320: return 70376;
    case -280: return 68228;
    case -300: return 70531;
    case -320: return 72833;
    default: return ground_base_milli(target);
    }
}

static bool along(int32_t value, int dir)
{
    return dir > 0 ? value > 0 : value < 0;
}

speed_result_t calculate_proportional_pwm(int32_t target, int32_t left, int32_t right,
                           uint16_t k, uint16_t cap)
{
    if (target == 0) return zero(SPEED_LOOP_ZERO);
    int32_t base = base_milli(target);
    if (!base || !valid_gain(k) || !cap || cap > MAX_PM) return zero(SPEED_LOOP_CONFIG);

    const int dir = target > 0 ? 1 : -1;
    const int32_t cps[2] = {left, right};
    speed_result_t out = zero(SPEED_LOOP_COMPUTED);
    for (unsigned i = 0; i < 2; ++i) {
        if (!cps[i]) return zero(SPEED_LOOP_LOST_MOTION);
        if (!along(cps[i], dir)) return zero(SPEED_LOOP_DIRECTION);
        int64_t error = ((int64_t)target - cps[i]) * dir;
        int64_t milli = base + k * error;
        if (milli < 500) return zero(SPEED_LOOP_NONPOSITIVE);
        int64_t pm = (milli + 500) / 1000;
        if (pm > cap) pm = cap;
        out.pm[i] = (int16_t)(dir * pm);
    }
    return out;
}

static speed_result_t stop(speed_loop_t *s, speed_status_t reason)
{
    s->result = zero(reason);
    return s->result;
}

static bool running(const speed_loop_t *s)
{
    return s->result.status == SPEED_LOOP_HOLD || s->result.status == SPEED_LOOP_COMPUTED;
}

static speed_status_t check(const speed_loop_config_t *cfg, int32_t target,
                          const duty_input_t *in, uint32_t now)
{
    if (!target) return SPEED_LOOP_ZERO;
    if (!cfg->arm_seq || !base_milli(target) || !valid_gain(cfg->kp_milli) ||
        !cfg->cap_pm || cfg->cap_pm > MAX_PM) return SPEED_LOOP_CONFIG;
    if (!in || !in->permitted || in->arm_seq != cfg->arm_seq) return SPEED_LOOP_PERMISSION;
    if (now - in->last_cmd_ms >= LEASE_MS) return SPEED_LOOP_TIMEOUT;
    if (!in->valid || now - in->sample_ms > FRESH_MS) return SPEED_LOOP_SAMPLE;
    return SPEED_LOOP_HOLD;
}

speed_result_t speed_loop_attach(speed_loop_t *s, speed_loop_config_t cfg, int32_t target,
                        bool rolling, const duty_input_t *in, speed_clock_t speed, uint32_t now)
{
    if (!s) return zero(SPEED_LOOP_CONFIG);
    if (s->result.status != SPEED_LOOP_IDLE) {
        return running(s) ? stop(s, SPEED_LOOP_REENTRY) : s->result;
    }
    speed_status_t why = check(&cfg, target, in, now);
    if (why != SPEED_LOOP_HOLD) return stop(s, why);
    if (!rolling) return stop(s, SPEED_LOOP_NO_START);
    /* The two CPS windows must begin at this exact count snapshot. */
    if (speed.tim3_ms != in->sample_ms || speed.tim5_ms != in->sample_ms)
        return stop(s, SPEED_LOOP_SAMPLE);
    int8_t dir = target > 0 ? 1 : -1;
    for (unsigned i = 0; i < 2; ++i) {
        if (!in->cps[i] || !in->applied[i]) return stop(s, SPEED_LOOP_NO_START);
        if (!along(in->cps[i], dir) || !along(in->applied[i], dir))
            return stop(s, SPEED_LOOP_DIRECTION);
        if (dir * in->applied[i] > cfg.cap_pm) return stop(s, SPEED_LOOP_OUTPUT);
    }
    /* Copy the previous authorized pair only. A complete new measurement
     * interval is needed before the first proportional correction. */
    *s = (speed_loop_t){
        .config = cfg, .last = *in, .baseline = {in->count[0], in->count[1]},
        .poll_ms = now, .window_ms = in->sample_ms, .direction = dir,
        .result = {.pm = {in->applied[0], in->applied[1]}, .status = SPEED_LOOP_HOLD}
    };
    return s->result;
}

speed_result_t speed_loop_update(speed_loop_t *s, int32_t target, const duty_input_t *in, speed_clock_t speed, uint32_t now)
{
    if (!s) return zero(SPEED_LOOP_CONFIG);
    if (!running(s)) return s->result;
    speed_status_t why = check(&s->config, target, in, now);
    if (why != SPEED_LOOP_HOLD) return stop(s, why);
    if (!along(target, s->direction)) return stop(s, SPEED_LOOP_DIRECTION);
    /* A late renewal cannot bridge a gap in the previous command lease. */
    if (in->last_cmd_ms - s->last.last_cmd_ms >= LEASE_MS) return stop(s, SPEED_LOOP_TIMEOUT);
    if (now - s->poll_ms > POLL_MS) return stop(s, SPEED_LOOP_POLL_GAP);
    uint32_t dt = in->sample_ms - s->last.sample_ms;
    if (dt > FRESH_MS) return stop(s, SPEED_LOOP_SAMPLE);
    for (unsigned i = 0; i < 2; ++i) {
        if (in->applied[i] != s->result.pm[i]) return stop(s, SPEED_LOOP_OUTPUT);
        if (!dt && (in->count[i] != s->last.count[i] || in->cps[i] != s->last.cps[i]))
            return stop(s, SPEED_LOOP_SAMPLE);
        if (!in->cps[i]) return stop(s, SPEED_LOOP_LOST_MOTION);
        if (!along(in->cps[i], s->direction) ||
            (s->direction > 0 ? in->count[i] < s->last.count[i]
                              : in->count[i] > s->last.count[i]))
            return stop(s, SPEED_LOOP_DIRECTION);
    }
    s->poll_ms = now;
    s->last = *in;
    uint32_t elapsed = in->sample_ms - s->window_ms;
    /* Between updates, both timers must still identify the previous window.
     * Once due, never mix a 5 ms position with an older speed estimate. */
    uint32_t expected = elapsed < WINDOW_MS ? s->window_ms : in->sample_ms;
    if (speed.tim3_ms != expected || speed.tim5_ms != expected) return stop(s, SPEED_LOOP_SAMPLE);
    if (elapsed < WINDOW_MS) {
        s->result.status = SPEED_LOOP_HOLD;
        return s->result;
    }
    int32_t cps[2];
    for (unsigned i = 0; i < 2; ++i) {
        /* Compare signed counts first. Unsigned subtraction avoids overflow
         * at INT64_MIN/MAX. Never promote a stale nonzero CPS into motion. */
        uint64_t a = (uint64_t)s->baseline[i], b = (uint64_t)in->count[i];
        uint64_t delta = s->direction > 0 ? b - a : a - b;
        if (!delta) return stop(s, SPEED_LOOP_LOST_MOTION);
        if (delta > (uint64_t)INT32_MAX * elapsed / 1000U) return stop(s, SPEED_LOOP_SAMPLE);
        cps[i] = s->direction * (int32_t)(delta * 1000U / elapsed);
        if (cps[i] != in->cps[i]) return stop(s, SPEED_LOOP_SAMPLE);
    }
    s->window_ms = in->sample_ms;
    s->baseline[0] = in->count[0];
    s->baseline[1] = in->count[1];
    s->result = calculate_proportional_pwm(target, cps[0], cps[1], s->config.kp_milli, s->config.cap_pm);
    return s->result;
}

enum { KI_MILLI = 200, SCALE = 1000000, I_LIMIT = 10 * SCALE };

static speed_result_t reset_speed_control(speed_control_t *ctl, speed_status_t status)
{
    if (ctl) *ctl = (speed_control_t){0};
    return zero(status);
}

/* Forward split test only. 230 CPS uses the #66 fit from the #103 model.
 * Ordinary PI still uses the discrete base_milli() targets. */
static int32_t split_base_milli(int32_t cps)
{
    const int32_t lo = cps >= 320 ? 320 : cps >= 300 ? 300 : cps >= 280 ? 280 : 230;
    const int32_t hi = cps >= 320 ? 500 : cps >= 300 ? 320 : cps >= 280 ? 300 : 280;
    const int32_t a = lo == 230 ? 61257 : base_milli(lo);
    const int32_t b = base_milli(hi);
    return a + ((b - a) * (cps - lo) + (hi - lo) / 2) / (hi - lo);
}

static speed_result_t finish_targets(speed_control_t *ctl, int32_t goal, int32_t right_goal,
                                   int32_t left, int32_t right, uint32_t dt,
                                   uint16_t cap, speed_result_t out)
{
    if (out.status != SPEED_LOOP_COMPUTED) return reset_speed_control(ctl, out.status);
    if (dt < WINDOW_MS || dt > WINDOW_MS + FRESH_MS) return reset_speed_control(ctl, SPEED_LOOP_SAMPLE);
    const bool room = ctl->mode == SPEED_MODE_ROOM;
    int minimum = split_minimum_cps(ctl->mode);
    if (!room && ctl->mode != SPEED_MODE_PI && !minimum) return out;

    int32_t base = base_milli(goal);
    int32_t right_base = base;
    if (room) {
        if (goal < 230 || goal > 500 || right_goal < 230 || right_goal > 500)
            return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
        base = split_base_milli(goal);
        right_base = split_base_milli(right_goal);
    } else if (minimum) {
        if (goal != 500 || right_goal < minimum || right_goal > 500)
            return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
        right_base = split_base_milli(right_goal);
    }
    const int dir = goal > 0 ? 1 : -1;
    const int32_t speed[2] = {left, right};
    const int64_t ceiling = (int64_t)cap * SCALE;
    int32_t next[2];
    for (unsigned i=0; i<2; ++i) {
        int64_t error = ((int64_t)(i ? right_goal : goal) - speed[i]) * dir;
        int64_t p = ((i ? right_base : base) + error * speed_kp_milli(ctl->mode)) * 1000;
        /* Check the actual side target before I can mask a nonpositive P. */
        if (p < SCALE/2) return reset_speed_control(ctl, SPEED_LOOP_NONPOSITIVE);
        int64_t integral = ctl->integral[i];
        int64_t proposed = integral + KI_MILLI * error * dt;
        if (proposed > I_LIMIT) proposed = I_LIMIT;
        if (proposed < -I_LIMIT) proposed = -I_LIMIT;
        /* Freeze outward integration on saturation. Permit unwinding. */
        if (!((error > 0 && p + proposed >= ceiling) ||
              (error < 0 && p + proposed < SCALE/2))) integral = proposed;
        int64_t raw = p + integral;
        if (raw < SCALE/2) return reset_speed_control(ctl, SPEED_LOOP_NONPOSITIVE);
        int64_t pm = (raw + SCALE/2) / SCALE;
        out.pm[i] = (int16_t)(dir * (pm > cap ? cap : pm));
        next[i] = (int32_t)integral;
    }
    ctl->integral[0] = next[0];
    ctl->integral[1] = next[1];
    return out;
}

static speed_result_t finish_common_target(speed_control_t *ctl, int32_t goal, int32_t left, int32_t right,
                             uint32_t dt, uint16_t cap, speed_result_t out)
{
    return finish_targets(ctl, goal, goal, left, right, dt, cap, out);
}

speed_result_t update_speed_control(speed_loop_t *loop, speed_control_t *ctl, int32_t goal,
                      const duty_input_t *in, speed_clock_t clock, uint32_t now)
{
    if (!loop) return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
    if (!ctl || !speed_mode_name(ctl->mode) || ctl->mode == SPEED_MODE_ROOM || split_minimum_cps(ctl->mode) ||
        (goal > 320 && ctl->mode != SPEED_MODE_PI) ||
        loop->config.kp_milli != speed_kp_milli(ctl->mode))
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_CONFIG);

    uint32_t previous = loop->window_ms;
    speed_result_t checked = speed_loop_update(loop, goal, in, clock, now);
    if (checked.status == SPEED_LOOP_HOLD) return checked;
    if (checked.status != SPEED_LOOP_COMPUTED) return reset_speed_control(ctl, checked.status);
    loop->result = finish_common_target(ctl, goal, in->cps[0], in->cps[1],
                            loop->window_ms - previous, loop->config.cap_pm, checked);
    return loop->result;
}

speed_result_t update_split_control(speed_loop_t *loop, speed_control_t *ctl, unsigned committed,
                             const duty_input_t *in, speed_clock_t clock, uint32_t now)
{
    if (!loop) return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
    if (!ctl || !split_minimum_cps(ctl->mode) || loop->config.kp_milli != speed_kp_milli(ctl->mode)
        || loop->config.cap_pm != MAX_PM || loop->direction != 1)
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_CONFIG);

    /* The common guard verifies both encoders and the previous output.
     * Its provisional P values never reach the driver. */
    uint32_t previous = loop->window_ms;
    speed_result_t checked = speed_loop_update(loop, 500, in, clock, now);
    if (checked.status == SPEED_LOOP_HOLD) return checked;
    if (checked.status != SPEED_LOOP_COMPUTED) return reset_speed_control(ctl, checked.status);
    loop->result = finish_targets(ctl, 500, split_right_goal_cps(ctl->mode, committed + 1U),
                                  in->cps[0], in->cps[1], loop->window_ms - previous,
                                  loop->config.cap_pm, checked);
    return loop->result;
}

speed_result_t update_room_control(speed_loop_t *loop, speed_control_t *ctl, uint32_t first_pwm,
                            const duty_input_t *in, speed_clock_t clock, uint32_t now)
{
    if (!loop) return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
    if (!ctl || ctl->mode != SPEED_MODE_ROOM || loop->direction != 1 ||
        loop->config.kp_milli != speed_kp_milli(ctl->mode) || loop->config.cap_pm != MAX_PM)
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_CONFIG);

    uint32_t previous = loop->window_ms;
    speed_result_t checked = speed_loop_update(loop, 500, in, clock, now);
    if (checked.status == SPEED_LOOP_HOLD) return checked;
    if (checked.status != SPEED_LOOP_COMPUTED) return reset_speed_control(ctl, checked.status);
    /* predict_trial_state closes the drive before any write at the 5 s boundary. */
    if (now - first_pwm >= 5000U)
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_HOLD);
    const uint32_t offset = loop->window_ms - first_pwm;
    if (offset < 300U || offset >= 5000U)
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_SAMPLE);
    ctl->selected = room_goal_at_ms(offset);
    loop->result = finish_targets(ctl, ctl->selected.left, ctl->selected.right,
                                  in->cps[0], in->cps[1], loop->window_ms - previous,
                                  loop->config.cap_pm, checked);
    return loop->result;
}

#endif