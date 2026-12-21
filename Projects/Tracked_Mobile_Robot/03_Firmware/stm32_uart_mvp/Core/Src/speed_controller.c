#include "main.h"
#if TMR_DUTY_BENCH_ENABLED
#include "speed_controller.h"
#include "../../../shared/ground_pi.h"
#include <stddef.h>

/* This controller attaches only after both tracks have started. */
enum { MAX_PERMILLE = GROUND_PI_MAX_PM, LEASE_MS = 300, FRESH_MS = 20, POLL_MS = 20, WINDOW_MS = 100 };

static speed_result_t zero_result(speed_status_t reason)
{
    return (speed_result_t){.pm = {0, 0}, .status = reason};
}

static bool valid_gain(uint16_t kp_milli)
{
    return kp_milli == 0 || kp_milli == 25 || kp_milli == 50 || kp_milli == 75 ||
           kp_milli == 100 || kp_milli == 150 || kp_milli == 200 || kp_milli == 300;
}

/* Units are 0.001 permille. Ground profiles supply their own feedforward
 * values. Reverse and the low-speed reference points retain the measured fit. */
static int32_t feedforward_milli(int32_t target_cps)
{
    switch (target_cps) {
    case  280: return 66323;
    case  320: return 70376;
    case -280: return 68228;
    case -300: return 70531;
    case -320: return 72833;
    default: return ground_base_milli(target_cps);
    }
}

static bool matches_direction(int32_t value, int direction)
{
    return direction > 0 ? value > 0 : value < 0;
}

speed_result_t calculate_proportional_pwm(int32_t target_cps, int32_t left_cps, int32_t right_cps,
                           uint16_t kp_milli, uint16_t cap_permille)
{
    if (target_cps == 0) return zero_result(SPEED_LOOP_ZERO);
    int32_t base = feedforward_milli(target_cps);
    if (!base || !valid_gain(kp_milli) || !cap_permille || cap_permille > MAX_PERMILLE)
        return zero_result(SPEED_LOOP_CONFIG);

    const int direction = target_cps > 0 ? 1 : -1;
    const int32_t cps[2] = {left_cps, right_cps};
    speed_result_t out = zero_result(SPEED_LOOP_COMPUTED);
    for (unsigned i = 0; i < 2; ++i) {
        if (!cps[i]) return zero_result(SPEED_LOOP_LOST_MOTION);
        if (!matches_direction(cps[i], direction)) return zero_result(SPEED_LOOP_DIRECTION);
        int64_t error_cps = ((int64_t)target_cps - cps[i]) * direction;
        int64_t milli = base + kp_milli * error_cps;
        if (milli < 500) return zero_result(SPEED_LOOP_NONPOSITIVE);
        int64_t output_permille = (milli + 500) / 1000;
        if (output_permille > cap_permille) output_permille = cap_permille;
        out.pm[i] = (int16_t)(direction * output_permille);
    }
    return out;
}

static speed_result_t stop_speed_loop(speed_loop_t *s, speed_status_t reason)
{
    s->result = zero_result(reason);
    return s->result;
}

static bool speed_loop_running(const speed_loop_t *s)
{
    return s->result.status == SPEED_LOOP_HOLD || s->result.status == SPEED_LOOP_COMPUTED;
}

static speed_status_t check_speed_input(const speed_loop_config_t *cfg, int32_t target_cps,
                          const duty_input_t *in, uint32_t now_ms)
{
    if (!target_cps) return SPEED_LOOP_ZERO;
    if (!cfg->arm_seq || !feedforward_milli(target_cps) || !valid_gain(cfg->kp_milli) ||
        !cfg->cap_pm || cfg->cap_pm > MAX_PERMILLE) return SPEED_LOOP_CONFIG;
    if (!in || !in->permitted || in->arm_seq != cfg->arm_seq) return SPEED_LOOP_PERMISSION;
    if (now_ms - in->last_cmd_ms >= LEASE_MS) return SPEED_LOOP_TIMEOUT;
    if (!in->valid || now_ms - in->sample_ms > FRESH_MS) return SPEED_LOOP_SAMPLE;
    return SPEED_LOOP_HOLD;
}

static speed_result_t attach_previous(speed_loop_t *s, speed_loop_config_t cfg, int32_t target_cps,
                        bool rolling, const duty_input_t *in, speed_clock_t speed, uint32_t now_ms,
                        unsigned pivot_pm)
{
    if (!s) return zero_result(SPEED_LOOP_CONFIG);
    if (s->result.status != SPEED_LOOP_IDLE) {
        return speed_loop_running(s) ? stop_speed_loop(s, SPEED_LOOP_REENTRY) : s->result;
    }
    speed_status_t why = check_speed_input(&cfg, target_cps, in, now_ms);
    if (why != SPEED_LOOP_HOLD) return stop_speed_loop(s, why);
    if (!rolling) return stop_speed_loop(s, SPEED_LOOP_NO_START);
    /* The two CPS windows must begin at this exact count snapshot. */
    if (speed.tim3_ms != in->sample_ms || speed.tim5_ms != in->sample_ms)
        return stop_speed_loop(s, SPEED_LOOP_SAMPLE);
    int8_t direction = target_cps > 0 ? 1 : -1;
    for (unsigned i = 0; i < 2; ++i) {
        if (!in->cps[i] || !in->applied[i]) return stop_speed_loop(s, SPEED_LOOP_NO_START);
        if (!matches_direction(in->cps[i], direction) || !matches_direction(in->applied[i], direction))
            return stop_speed_loop(s, SPEED_LOOP_DIRECTION);
        if (pivot_pm) {
            if (target_cps != GROUND_TURN_CPS || cfg.cap_pm != MAX_PERMILLE ||
                pivot_pm > MOTOR_OUTPUT_MAX_DUTY_PERMILLE || (int)pivot_pm != in->applied[i])
                return stop_speed_loop(s, SPEED_LOOP_OUTPUT);
        } else if (direction * in->applied[i] > cfg.cap_pm) return stop_speed_loop(s, SPEED_LOOP_OUTPUT);
    }
    /* Copy the previous authorized pair only. A complete new measurement
     * interval is needed before the first proportional correction. */
    *s = (speed_loop_t){
        .config = cfg, .last = *in, .baseline = {in->count[0], in->count[1]},
        .poll_ms = now_ms, .window_ms = in->sample_ms, .direction = direction,
        .result = {.pm = {in->applied[0], in->applied[1]}, .status = SPEED_LOOP_HOLD}
    };
    return s->result;
}

speed_result_t speed_loop_attach(speed_loop_t *s, speed_loop_config_t cfg, int32_t target_cps,
                        bool rolling, const duty_input_t *in, speed_clock_t speed, uint32_t now_ms)
{
    return attach_previous(s, cfg, target_cps, rolling, in, speed, now_ms, 0U);
}

speed_result_t speed_loop_attach_pivot(speed_loop_t *s, speed_loop_config_t cfg, unsigned start_pm,
                        const duty_input_t *in, speed_clock_t speed, uint32_t now_ms)
{
    if (!s) return zero_result(SPEED_LOOP_CONFIG);
    if (!start_pm) return stop_speed_loop(s, SPEED_LOOP_CONFIG);
    return attach_previous(s, cfg, GROUND_TURN_CPS, true, in, speed, now_ms, start_pm);
}

speed_result_t speed_loop_update(speed_loop_t *s, int32_t target_cps, const duty_input_t *in,
                                 speed_clock_t speed, uint32_t now_ms)
{
    if (!s) return zero_result(SPEED_LOOP_CONFIG);
    if (!speed_loop_running(s)) return s->result;
    speed_status_t why = check_speed_input(&s->config, target_cps, in, now_ms);
    if (why != SPEED_LOOP_HOLD) return stop_speed_loop(s, why);
    if (!matches_direction(target_cps, s->direction)) return stop_speed_loop(s, SPEED_LOOP_DIRECTION);
    /* A late renewal cannot bridge a gap in the previous command lease. */
    if (in->last_cmd_ms - s->last.last_cmd_ms >= LEASE_MS) return stop_speed_loop(s, SPEED_LOOP_TIMEOUT);
    if (now_ms - s->poll_ms > POLL_MS) return stop_speed_loop(s, SPEED_LOOP_POLL_GAP);
    uint32_t elapsed_ms = in->sample_ms - s->last.sample_ms;
    if (elapsed_ms > FRESH_MS) return stop_speed_loop(s, SPEED_LOOP_SAMPLE);
    for (unsigned i = 0; i < 2; ++i) {
        if (in->applied[i] != s->result.pm[i]) return stop_speed_loop(s, SPEED_LOOP_OUTPUT);
        if (!elapsed_ms && (in->count[i] != s->last.count[i] || in->cps[i] != s->last.cps[i]))
            return stop_speed_loop(s, SPEED_LOOP_SAMPLE);
        if (!in->cps[i]) return stop_speed_loop(s, SPEED_LOOP_LOST_MOTION);
        if (!matches_direction(in->cps[i], s->direction) ||
            (s->direction > 0 ? in->count[i] < s->last.count[i]
                              : in->count[i] > s->last.count[i]))
            return stop_speed_loop(s, SPEED_LOOP_DIRECTION);
    }
    s->poll_ms = now_ms;
    s->last = *in;
    uint32_t window_elapsed_ms = in->sample_ms - s->window_ms;
    /* Between updates, both timers must still identify the previous window.
     * Once due, never mix a 5 ms position with an older speed estimate. */
    uint32_t expected_ms = window_elapsed_ms < WINDOW_MS ? s->window_ms : in->sample_ms;
    if (speed.tim3_ms != expected_ms || speed.tim5_ms != expected_ms)
        return stop_speed_loop(s, SPEED_LOOP_SAMPLE);
    if (window_elapsed_ms < WINDOW_MS) {
        s->result.status = SPEED_LOOP_HOLD;
        return s->result;
    }
    int32_t cps[2];
    for (unsigned i = 0; i < 2; ++i) {
        /* Compare signed counts first. Unsigned subtraction avoids overflow
         * at INT64_MIN/MAX. Never promote a stale nonzero CPS into motion. */
        uint64_t initial = (uint64_t)s->baseline[i];
        uint64_t current = (uint64_t)in->count[i];
        uint64_t delta_counts = s->direction > 0 ? current - initial : initial - current;
        if (!delta_counts) return stop_speed_loop(s, SPEED_LOOP_LOST_MOTION);
        if (delta_counts > (uint64_t)INT32_MAX * window_elapsed_ms / 1000U)
            return stop_speed_loop(s, SPEED_LOOP_SAMPLE);
        cps[i] = s->direction * (int32_t)(delta_counts * 1000U / window_elapsed_ms);
        if (cps[i] != in->cps[i]) return stop_speed_loop(s, SPEED_LOOP_SAMPLE);
    }
    s->window_ms = in->sample_ms;
    s->baseline[0] = in->count[0];
    s->baseline[1] = in->count[1];
    s->result = calculate_proportional_pwm(target_cps, cps[0], cps[1],
                                           s->config.kp_milli, s->config.cap_pm);
    return s->result;
}

enum { KI_MILLI = 200, SCALE = 1000000, I_LIMIT = 10 * SCALE };

static speed_result_t reset_speed_control(speed_control_t *ctl, speed_status_t status)
{
    if (ctl) *ctl = (speed_control_t){0};
    return zero_result(status);
}

/* Split and ROOM targets interpolate the forward profile down to 230 CPS.
 * Ordinary PI still uses the discrete feedforward targets. */
static int32_t interpolate_feedforward_milli(int32_t cps)
{
    const int32_t lo = cps >= 320 ? 320 : cps >= 300 ? 300 : cps >= 280 ? 280 : 230;
    const int32_t hi = cps >= 320 ? 500 : cps >= 300 ? 320 : cps >= 280 ? 300 : 280;
    const int32_t a = lo == 230 ? 61257 : feedforward_milli(lo);
    const int32_t b = feedforward_milli(hi);
    return a + ((b - a) * (cps - lo) + (hi - lo) / 2) / (hi - lo);
}

/* P is computed in 1/1000 permille, then scaled to the integrator's
 * 1/1000000 permille. Commit both integrators only after both sides pass. */
static speed_result_t apply_pi_targets(speed_control_t *ctl, int32_t goal_cps, int32_t right_goal_cps,
                                   int32_t left_cps, int32_t right_cps, uint32_t elapsed_ms,
                                   uint16_t cap_permille, speed_result_t out)
{
    if (out.status != SPEED_LOOP_COMPUTED) return reset_speed_control(ctl, out.status);
    if (elapsed_ms < WINDOW_MS || elapsed_ms > WINDOW_MS + FRESH_MS)
        return reset_speed_control(ctl, SPEED_LOOP_SAMPLE);
    const bool room = ctl->mode == SPEED_MODE_ROOM;
    int minimum_cps = split_minimum_cps(ctl->mode);
    if (!room && ctl->mode != SPEED_MODE_PI && !minimum_cps) return out;

    int32_t base = feedforward_milli(goal_cps);
    int32_t right_base = base;
    if (room) {
        if (goal_cps < 230 || goal_cps > 500 || right_goal_cps < 230 || right_goal_cps > 500)
            return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
        base = interpolate_feedforward_milli(goal_cps);
        right_base = interpolate_feedforward_milli(right_goal_cps);
    } else if (minimum_cps) {
        if (goal_cps != 500 || right_goal_cps < minimum_cps || right_goal_cps > 500)
            return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
        right_base = interpolate_feedforward_milli(right_goal_cps);
    }
    const int direction = goal_cps > 0 ? 1 : -1;
    const int32_t measured_cps[2] = {left_cps, right_cps};
    const int64_t ceiling = (int64_t)cap_permille * SCALE;
    int32_t next_integral[2];
    for (unsigned i = 0; i < 2; ++i) {
        int64_t error_cps = ((int64_t)(i ? right_goal_cps : goal_cps) - measured_cps[i]) * direction;
        int64_t base_plus_p = ((i ? right_base : base) + error_cps * speed_kp_milli(ctl->mode)) * 1000;
        /* Check the actual side target before I can mask a nonpositive P. */
        if (base_plus_p < SCALE / 2) return reset_speed_control(ctl, SPEED_LOOP_NONPOSITIVE);
        int64_t integral = ctl->integral[i];
        int64_t candidate_i = integral + KI_MILLI * error_cps * elapsed_ms;
        /* Extra positive trim only for common forward PI at 400 CPS. */
        const int32_t upper_i_limit =
            (ctl->mode == SPEED_MODE_PI && goal_cps == 400 && right_goal_cps == goal_cps)
                ? 12 * SCALE : I_LIMIT;
        if (candidate_i > upper_i_limit) candidate_i = upper_i_limit;
        if (candidate_i < -I_LIMIT) candidate_i = -I_LIMIT;
        /* Freeze outward integration on saturation. Permit unwinding. */
        if (!((error_cps > 0 && base_plus_p + candidate_i >= ceiling) ||
              (error_cps < 0 && base_plus_p + candidate_i < SCALE / 2))) {
            integral = candidate_i;
        }
        int64_t raw = base_plus_p + integral;
        if (raw < SCALE / 2) return reset_speed_control(ctl, SPEED_LOOP_NONPOSITIVE);
        int64_t output_permille = (raw + SCALE / 2) / SCALE;
        out.pm[i] = (int16_t)(direction * (output_permille > cap_permille ? cap_permille : output_permille));
        next_integral[i] = (int32_t)integral;
    }
    ctl->integral[0] = next_integral[0];
    ctl->integral[1] = next_integral[1];
    return out;
}

static speed_result_t apply_common_target(speed_control_t *ctl, int32_t goal_cps,
                                          int32_t left_cps, int32_t right_cps,
                                          uint32_t elapsed_ms, uint16_t cap_permille, speed_result_t out)
{
    return apply_pi_targets(ctl, goal_cps, goal_cps, left_cps, right_cps, elapsed_ms, cap_permille, out);
}

/* The lifted bench validates direction, idle track and encoder windows
 * before calling this math. Only enabled tracks keep an integrator. */
speed_result_t motor_bench_pi(speed_control_t *ctl, unsigned side, int goal,
                              int left, int right, uint32_t elapsed_ms)
{
    if (!ctl || ctl->mode != SPEED_MODE_PI || side > 2 || !ground_base_milli(goal))
        return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
    if (side == 1) right = goal;
    if (side == 2) left = goal;
    speed_result_t result = calculate_proportional_pwm(goal, left, right,
                                                       speed_kp_milli(ctl->mode), MAX_PERMILLE);
    result = apply_common_target(ctl, goal, left, right, elapsed_ms, MAX_PERMILLE, result);
    if (side) {
        const unsigned idle = side == 1 ? 1U : 0U;
        result.pm[idle] = 0;
        ctl->integral[idle] = 0;
    }
    return result;
}

speed_result_t update_speed_control(speed_loop_t *loop, speed_control_t *ctl, int32_t goal_cps,
                      const duty_input_t *in, speed_clock_t clock, uint32_t now_ms)
{
    if (!loop) return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
    if (!ctl || !speed_mode_name(ctl->mode) || ctl->mode == SPEED_MODE_ROOM ||
        split_minimum_cps(ctl->mode) ||
        (goal_cps > 320 && ctl->mode != SPEED_MODE_PI) ||
        loop->config.kp_milli != speed_kp_milli(ctl->mode))
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_CONFIG);

    uint32_t previous_window_ms = loop->window_ms;
    speed_result_t checked = speed_loop_update(loop, goal_cps, in, clock, now_ms);
    if (checked.status == SPEED_LOOP_HOLD) return checked;
    if (checked.status != SPEED_LOOP_COMPUTED) return reset_speed_control(ctl, checked.status);
    loop->result = apply_common_target(ctl, goal_cps, in->cps[0], in->cps[1],
                            loop->window_ms - previous_window_ms, loop->config.cap_pm, checked);
    return loop->result;
}

speed_result_t update_split_control(speed_loop_t *loop, speed_control_t *ctl, unsigned committed,
                             const duty_input_t *in, speed_clock_t clock, uint32_t now_ms)
{
    if (!loop) return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
    if (!ctl || !split_minimum_cps(ctl->mode) || loop->config.kp_milli != speed_kp_milli(ctl->mode)
        || loop->config.cap_pm != MAX_PERMILLE || loop->direction != 1)
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_CONFIG);

    /* The common guard verifies both encoders and the previous output.
     * Its provisional P values never reach the driver. */
    uint32_t previous_window_ms = loop->window_ms;
    speed_result_t checked = speed_loop_update(loop, 500, in, clock, now_ms);
    if (checked.status == SPEED_LOOP_HOLD) return checked;
    if (checked.status != SPEED_LOOP_COMPUTED) return reset_speed_control(ctl, checked.status);
    loop->result = apply_pi_targets(ctl, 500, split_right_goal_cps(ctl->mode, committed + 1U),
                                  in->cps[0], in->cps[1], loop->window_ms - previous_window_ms,
                                  loop->config.cap_pm, checked);
    return loop->result;
}

speed_result_t update_room_control(speed_loop_t *loop, speed_control_t *ctl, uint32_t first_pwm_ms,
                            const duty_input_t *in, speed_clock_t clock, uint32_t now_ms)
{
    if (!loop) return reset_speed_control(ctl, SPEED_LOOP_CONFIG);
    if (!ctl || ctl->mode != SPEED_MODE_ROOM || loop->direction != 1 ||
        loop->config.kp_milli != speed_kp_milli(ctl->mode) || loop->config.cap_pm != MAX_PERMILLE)
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_CONFIG);

    uint32_t previous_window_ms = loop->window_ms;
    speed_result_t checked = speed_loop_update(loop, 500, in, clock, now_ms);
    if (checked.status == SPEED_LOOP_HOLD) return checked;
    if (checked.status != SPEED_LOOP_COMPUTED) return reset_speed_control(ctl, checked.status);
    /* predict_trial_state closes the drive before any write at the 5 s boundary. */
    if (now_ms - first_pwm_ms >= 5000U)
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_HOLD);
    const uint32_t offset_ms = loop->window_ms - first_pwm_ms;
    if (offset_ms < 300U || offset_ms >= 5000U)
        return loop->result = reset_speed_control(ctl, SPEED_LOOP_SAMPLE);
    ctl->selected = room_goal_at_ms(offset_ms);
    loop->result = apply_pi_targets(ctl, ctl->selected.left, ctl->selected.right,
                                  in->cps[0], in->cps[1], loop->window_ms - previous_window_ms,
                                  loop->config.cap_pm, checked);
    return loop->result;
}

#endif