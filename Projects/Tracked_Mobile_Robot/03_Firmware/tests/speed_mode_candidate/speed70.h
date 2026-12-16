#ifndef TMR_SPEED70_H
#define TMR_SPEED70_H

#include <stddef.h>
#include "speed_p67.h"

#include "tags70.h"

typedef struct {
    char mode;
    int32_t integral[2];  /* micro-permille, each track accumulates separately */
} control70_t;

static inline uint16_t gain70(char mode)
{
    return mode == MODE70_OFF ? 0U : 100U;
}

/* PC arithmetic fixture. Both values are signed CPS in the current direction. */
p67_result_t calculate70(control70_t *ctl, int32_t goal, int32_t left, int32_t right,
                         uint32_t dt_ms, uint16_t cap_pm);

/* Called after the common startup and p67_attach. The caller owns this state
 * and copies both objects before running a predictive KEEP check. */
p67_result_t update70(p67_loop_t *loop, control70_t *ctl, int32_t goal,
                      const duty_input_t *in, p67_clock_t clock, uint32_t now);

#endif
