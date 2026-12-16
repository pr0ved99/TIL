#include "speed70.h"

/* Host-only translation unit. Compile this INSTEAD of speed_p67.c to reuse
 * its exact feedforward table and all sample checks without forking them. */
#include "speed_p67.c"

enum { KI_MILLI = 200, SCALE = 1000000, I_LIMIT = 10 * SCALE };

static p67_result_t reset70(control70_t *ctl, p67_status_t status)
{
    if (ctl) *ctl = (control70_t){0};
    return zero(status);
}

static p67_result_t finish70(control70_t *ctl, int32_t goal, int32_t left, int32_t right,
                             uint32_t dt, uint16_t cap, p67_result_t out)
{
    if (out.status != P67_COMPUTED) return reset70(ctl, out.status);
    if (dt < WINDOW_MS || dt > WINDOW_MS + FRESH_MS) return reset70(ctl, P67_SAMPLE);
    if (ctl->mode != MODE70_PI) return out;

    /* P67 has checked motion, base, direction and cap, including rejecting a
     * nonpositive P request. The I term must never mask such a rejection. */
    const int dir = goal > 0 ? 1 : -1;
    const int32_t speed[2] = {left, right};
    const int64_t ceiling = (int64_t)cap * SCALE;
    int32_t next[2];
    for (unsigned i=0; i<2; ++i) {
        int64_t error = ((int64_t)goal - speed[i]) * dir;
        int64_t p = (base_milli(goal) + error * gain70(ctl->mode)) * 1000;
        int64_t integral = ctl->integral[i];
        int64_t proposed = integral + KI_MILLI * error * dt;
        if (proposed > I_LIMIT) proposed = I_LIMIT;
        if (proposed < -I_LIMIT) proposed = -I_LIMIT;
        /* Freeze outward integration on saturation. Permit unwinding. */
        if (!((error > 0 && p + proposed >= ceiling) ||
              (error < 0 && p + proposed < SCALE/2))) integral = proposed;
        int64_t raw = p + integral;
        if (raw < SCALE/2) return reset70(ctl, P67_NONPOSITIVE);
        int64_t pm = (raw + SCALE/2) / SCALE;
        out.pm[i] = (int16_t)(dir * (pm > cap ? cap : pm));
        next[i] = (int32_t)integral;
    }
    ctl->integral[0] = next[0];
    ctl->integral[1] = next[1];
    return out;
}

p67_result_t calculate70(control70_t *ctl, int32_t goal, int32_t left, int32_t right,
                         uint32_t dt, uint16_t cap)
{
    if (!ctl || !name70(ctl->mode)) return reset70(ctl, P67_CONFIG);
    p67_result_t checked = p67_calculate(goal, left, right, gain70(ctl->mode), cap);
    return finish70(ctl, goal, left, right, dt, cap, checked);
}

p67_result_t update70(p67_loop_t *loop, control70_t *ctl, int32_t goal,
                      const duty_input_t *in, p67_clock_t clock, uint32_t now)
{
    if (!loop) return reset70(ctl, P67_CONFIG);
    if (!ctl || !name70(ctl->mode) || loop->config.kp_milli != gain70(ctl->mode))
        return loop->result = reset70(ctl, P67_CONFIG);

    uint32_t previous = loop->window_ms;
    p67_result_t checked = p67_update(loop, goal, in, clock, now);
    if (checked.status == P67_HOLD) return checked;
    if (checked.status != P67_COMPUTED) return reset70(ctl, checked.status);
    loop->result = finish70(ctl, goal, in->cps[0], in->cps[1],
                            loop->window_ms - previous, loop->config.cap_pm, checked);
    return loop->result;
}
