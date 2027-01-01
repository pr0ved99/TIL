/* TX1 runs inside the guarded UART task. Only air48_start may apply PWM. */
static struct {
    track_control_plan_t plan;
    bool configured, tracking, ros_ground;
    int integral[2];
} trk;

static unsigned trk_abs(int x) { return (unsigned)(x<0 ? -x : x); }

static bool track_output_matches(int left, int right)
{
    motor_output_applied_t out = motor_output_get_applied();
    return out.left_signed_permille == left && out.right_signed_permille == right &&
           air48_pwm(trk_abs(left), trk_abs(right));
}

/* The SEL tag encodes both directions before ZERO. Keep those DIR pins
 * unchanged through live zero crossings so the other track never drops. */
static HAL_StatusTypeDef track_apply_duty(int left_permille, int right_permille)
{
    return motor_output_set_raw(
        trk_abs(left_permille), dry44.id.tag[6] == 'R' ? GPIO_PIN_SET : GPIO_PIN_RESET,
        trk_abs(right_permille), dry44.id.tag[7] == 'F' ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

/* KEEP includes the full configuration. Match its session and validate both
 * axes before accepting either. No queued relative steps, no hot reversal. */
static bool trk_keep(const char *line, size_t len, unsigned index)
{
    track_control_plan_t p;
    if (len < TRK_LEN || !trk_decode(line, TRK_LEN, &p) ||
        !air48_match(p.text,line,len,&dry44.id,index,dry44.stamp,false)) return false;
    if (!trk.configured) {
        char tag[15];
        trk_tag(&p,tag);
        if (!trk_start_valid(&p) || air48.phase!=A48_REST || strcmp(tag,dry44.id.tag)) return false;
        trk.configured=true;
    } else if (strcmp(p.text,trk.plan.text)) {
        if (air48.phase!=A48_RUN || !trk.tracking || g179.pending ||
            !trk_change_ok(&trk.plan,&p)) return false;
    }
    trk.plan=p;
    return true;
}

static int track_initial_duty_permille(unsigned track_index)
{
    const track_control_plan_t *plan = &trk.plan;
    return plan->sign[track_index] *
           (int)(plan->boost_ms ? plan->launch[track_index] : plan->goal[track_index]);
}

static bool drive_queue_pi_window(uint32_t now_ms, uint32_t elapsed_ms);
static const char *track_compute_duty_pair(int next_duty[2], uint32_t elapsed_ms);

/* TRK183 only. Retain the original three calibration points.
 * No high-speed feedforward data: hold the 500 CPS baseline above it. */
static int trk_base_milli(unsigned goal)
{
    if (goal >= 500U) return ground_base_milli(500);
    const int lo = goal < 300U ? 0 : (goal < 400U ? 300 : 400);
    const int hi = lo ? lo + 100 : 300;
    const int a = lo ? ground_base_milli(lo) : 0;
    const int b = ground_base_milli(hi);
    return a + ((b-a)*((int)goal-lo) + (hi-lo)/2)/(hi-lo);
}

/* Measured speed is positive in the commanded direction. Form the PI sum
 * in 64 bits at 1,000,000 units per permille. Round only after limiting. */
static int track_compute_duty_permille(unsigned track_index, int measured_cps, unsigned elapsed_ms)
{
    const track_control_plan_t *plan = &trk.plan;
    const bool custom_pi = plan->text[0] == 'W';
    const int64_t error_cps = (int64_t)plan->goal[track_index] - measured_cps;
    const int feedforward_scaled = custom_pi && plan->ff_pm[track_index] != TRK_AUTO
                                       ? (int)plan->ff_pm[track_index] * 1000
                                       : trk_base_milli(plan->goal[track_index]);
    const unsigned kp = custom_pi ? plan->axis_kp[track_index] : plan->kp;
    const unsigned ki = custom_pi ? plan->axis_ki[track_index] : plan->ki;
    const int64_t cap = (int64_t)plan->cap[track_index] * 1000000;
    const int64_t base_output = (feedforward_scaled + kp * error_cps) * 1000;
    if (plan->mode == 'I') {
        int64_t next_integral = trk.integral[track_index] + ki * error_cps * elapsed_ms;
        const bool custom_limits = custom_pi && plan->i_minus_pm != TRK_AUTO;
        const int integral_max = custom_limits
                                     ? (int)plan->i_plus_pm * 1000000
                                     : (plan->goal[track_index] == 400 ? 12000000 : 10000000);
        const int integral_min = custom_limits ? -(int)plan->i_minus_pm * 1000000 : -10000000;
        if (next_integral > integral_max) next_integral = integral_max;
        if (next_integral < integral_min) next_integral = integral_min;
        if (!((error_cps > 0 && base_output + next_integral >= cap) ||
              (error_cps < 0 && base_output + next_integral < 500000)))
            trk.integral[track_index] = (int)next_integral;
    }
    const int64_t output_scaled = base_output + trk.integral[track_index];
    if (output_scaled < 500000) return 0;
    if (output_scaled >= cap) return (int)plan->cap[track_index];
    return (int)((output_scaled + 500000) / 1000000);
}

static const char *track_update_output(uint32_t now_ms, bool new_speed_window, uint32_t elapsed_ms)
{
    const track_control_plan_t *plan = &trk.plan;
    const uint32_t run_ms = now_ms - air48.on;
    if (plan->seconds && run_ms >= 1000U * plan->seconds) return "time";
    if (g179.pending) {
        if (now_ms - g179.pending_ms >= 20U) return "apply_late";
        return NULL;
    }
    if (run_ms < plan->boost_ms) return NULL;
    int next_duty[2] = {0, 0};
    bool ready = true;
    if (plan->mode == 'U') {
        for (unsigned track_index = 0; track_index < 2; ++track_index)
            next_duty[track_index] = plan->sign[track_index] * (int)plan->goal[track_index];
    } else if (!new_speed_window || run_ms < elapsed_ms) {
        /* Never integrate a partial speed window. The steady-state cap applies
         * from the end of boost even when the next speed window is not due yet. */
        if (trk.tracking) return NULL;
        if (run_ms >= plan->boost_ms + 120U) return "speed_age";
        for (unsigned track_index = 0; track_index < 2; ++track_index) {
            unsigned duty_permille = plan->cap[track_index] < plan->launch[track_index]
                                         ? plan->cap[track_index]
                                         : plan->launch[track_index];
            next_duty[track_index] = plan->sign[track_index] * (int)duty_permille;
        }
        ready = false;
    } else {
        for (unsigned track_index = 0; track_index < 2; ++track_index) {
            if (!plan->sign[track_index]) continue;
            int measured_cps = (track_index ? s_right_cps : s_left_cps) * plan->sign[track_index];
            if (measured_cps <= 0) return "feedback";
        }
        if (drive_queue_pi_window(now_ms, elapsed_ms)) return NULL;
        const char *fault = track_compute_duty_pair(next_duty, elapsed_ms);
        if (fault) return fault;
    }
    trk.tracking = ready;
    for (unsigned track_index = 0; track_index < 2; ++track_index) {
        g179.axis[track_index].next = next_duty[track_index];
        if (next_duty[track_index] != g179.axis[track_index].applied) g179.pending = true;
    }
    if (g179.pending) g179.pending_ms = now_ms;
    return NULL;
}

/* drive_monitor_motion validates both speeds and their window before either path. */
static const char *track_compute_duty_pair(int next_duty[2], uint32_t elapsed_ms)
{
    for (unsigned track_index = 0; track_index < 2; ++track_index) {
        const int sign = trk.plan.sign[track_index];
        if (!sign) {
            next_duty[track_index] = 0;
            continue;
        }
        const int measured_cps = (track_index ? s_right_cps : s_left_cps) * sign;
        const int duty_permille =
            track_compute_duty_permille(track_index, measured_cps, elapsed_ms);
        if (!duty_permille) return "pi_low";
        next_duty[track_index] = sign * duty_permille;
    }
    return NULL;
}

static bool track_duty_allowed(int left, int right)
{
    const int duty_permille[] = {left, right};
    if (!trk.configured || (!left && !right)) return false;
    for (unsigned track_index = 0; track_index < 2; ++track_index) {
        if (duty_permille[track_index] &&
            duty_permille[track_index] * trk.plan.sign[track_index] <= 0)
            return false;
        if (trk_abs(duty_permille[track_index]) > (trk.tracking ? trk.plan.cap[track_index]
                                                   : trk.plan.boost_ms
                                                       ? trk.plan.launch[track_index]
                                                       : trk.plan.cap[track_index]))
            return false;
    }
    return true;
}

static int trk_log(char *dst, unsigned size)
{
    return snprintf(dst,size,
        "TRK183,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "changes=%u,l=%d,r=%d,%sdl=%ld,dr=%ld\r\n",
        (unsigned long)dry44.id.base,air48.end_phase,(unsigned long)air48.on,
        (unsigned long)air48.off,(unsigned long)air48.end_ms,air48.reason,
        g179.updates,g179.axis[0].applied,g179.axis[1].applied,
        trk.ros_ground ? "src=R," : "",
        (long)g179.axis[0].progress,-(long)g179.axis[1].progress);
}
