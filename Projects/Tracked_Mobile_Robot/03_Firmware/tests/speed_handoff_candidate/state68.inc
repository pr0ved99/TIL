#ifndef TMR_HOST_68
#error "Host test only"
#endif
#include "speed_p67.h"

typedef struct {
    bool enabled, tracking;
    uint32_t arm;
    int32_t target;
    p67_loop_t loop;
} speed68_t;

static speed68_t speed;
static p67_clock_t clocks68;
static uint32_t snapshot68;

/* Called by the same foreground code as uart_mvp_set_encoder_sample.
 * Capture both timestamps with this counter snapshot, before polling UART. */
static void stamp68(uint32_t sample, uint32_t tim3, uint32_t tim5)
{
    snapshot68 = sample;
    clocks68 = (p67_clock_t){tim3, tim5};
}

static inline int16_t expected68(const duty_trial_t *t, const speed68_t *s, unsigned side)
{
    if (s->tracking) return s->loop.result.pm[side];
    return duty_output(t->plan.target, side, t->request);
}
