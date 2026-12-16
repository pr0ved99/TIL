/* Linux fixture only. Included beside the existing bench_update in the temporary
 * UART translation unit. No new command grants permission to run this mode. */
#ifndef TMR_HOST_68
#error "Host test only"
#endif

/* The fixture supplies an explicit one-shot selection tied to a specific ARM.
 * This selection cannot be requested from the existing duty protocol. */
static bool speed_plan_ok(const duty_msg_t *m)
{
    const duty_plan_t *p = &m->plan;
    return !speed.enabled || (speed.arm == m->arm_seq && speed.loop.result.status == P67_IDLE &&
        p->target == DUTY_BOTH && p->mode == DUTY_DOWN && p->high == 70U &&
        p->low == p->high && p->step == 1U && speed.target == p->direction * 320);
}

static duty_reason_t speed_failure(p67_status_t status)
{
    switch (status) {
    case P67_ZERO: case P67_PERMISSION: return DUTY_PERMISSION;
    case P67_TIMEOUT: return DUTY_TIMEOUT;
    case P67_POLL_GAP: return DUTY_POLL_GAP;
    case P67_SAMPLE: return DUTY_SAMPLE;
    case P67_DIRECTION: return DUTY_REVERSE;
    case P67_NO_START: return DUTY_NO_START;
    case P67_LOST_MOTION: return DUTY_STOPPED;
    default: return DUTY_OUTPUT;
    }
}

static void reject_speed(duty_trial_t *t, duty_reason_t reason)
{
    duty_trial_cancel(t);
    t->reason = reason;
}

/* Only modifies the proposed states. A KEEP validates copies using the OLD
 * command time. No output, point count or window is committed by the parser. */
static void predict68(duty_trial_t *t, speed68_t *s, duty_input_t *in, uint32_t now)
{
    if (!s->enabled || t->final_rest) {
        (void)bench_update(t, in, now);
        return;
    }
    if (s->arm != in->arm_seq || s->target != t->plan.direction * 320) {
        reject_speed(t, DUTY_PERMISSION);
        return;
    }
    if (snapshot68 != in->sample_ms || clocks68.tim3_ms != clocks68.tim5_ms ||
        in->sample_ms - clocks68.tim3_ms >= 100U) {
        reject_speed(t, DUTY_SAMPLE);
        return;
    }

    if (!s->tracking) {
        /* Original quiet check, fixed drive and 500 ms startup supervision. */
        (void)bench_update(t, in, now);
        if (t->phase == DUTY_ABORT) return;
        if (t->final_rest) {
            reject_speed(t, DUTY_UNCONFIRMED);
            return;
        }
        if (t->phase != DUTY_RUN) return;
        if (now - t->phase_ms >= 1000U) {
            reject_speed(t, DUTY_UNCONFIRMED);
            return;
        }
        if (!t->side[0].rolling || !t->side[1].rolling ||
            t->side[0].good < 2U || t->side[1].good < 2U ||
            in->sample_ms != clocks68.tim3_ms) return;

        const p67_config_t cfg = {.arm_seq=s->arm, .kp_milli=100, .cap_pm=t->limit};
        p67_result_t first = p67_attach(&s->loop, cfg, s->target, true, in, clocks68, now);
        if (first.status != P67_HOLD) {
            reject_speed(t, speed_failure(first.status));
            return;
        }
        s->tracking = true;
        return;
    }

    /* During P the old equal-output check cannot run alongside p67_update.
     * Keep the initial phase_ms. Handoff does not grant another second. */
    p67_result_t out = p67_update(&s->loop, s->target, in, clocks68, now);
    if (out.status != P67_HOLD && out.status != P67_COMPUTED) {
        reject_speed(t, speed_failure(out.status));
        return;
    }
    if (now - t->phase_ms >= 1000U) {
        /* Close the only drive step even on a duplicate snapshot. Let the
         * existing final REST, quiet echo and DONE checks own the rest. */
        s->tracking = false;
        s->loop = (p67_loop_t){0};
        t->request = 0;
        t->phase = DUTY_REST;
        t->final_rest = true;
        t->phase_ms = t->still_ms = t->poll_ms = now;
        t->prev = *in;
    }
}

static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now)
{
    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    const bool changed = left != expected68(&preview.trial, &speed, 0) ||
                         right != expected68(&preview.trial, &speed, 1);
    const bool pending = s_line_len || ring_buffer_available(&s_rx_rb);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
    } else {
        if (pending && (changed || proposed.tracking != speed.tracking)) {
            /* A partial line might be a stop. Never apply a deferred correction. */
            bench_fault(DUTY_PERMISSION, 0U, now);
            return false;
        }
        if (changed && (left < -100 || left > 100 || right < -100 || right > 100 ||
            !preview_live(HAL_GetTick()) || motor_output_set_signed(left, right) != HAL_OK)) {
            bench_fault(DUTY_OUTPUT, 0U, now);
            return false;
        }
    }
    if (pending && next.phase == DUTY_DONE) return false;
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}
