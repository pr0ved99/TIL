/* Host-only replay of the PI arithmetic. One input stream per configuration,
 * one independent controller per file. No hardware or command transport. */
#include "speed_controller.c"
#include <inttypes.h>
#include <stdio.h>

int main(void)
{
    speed_control_t ctl = {0};
    unsigned n = 0;
    int l, r;
    while (scanf("%d%d", &l, &r) == 2) {
        if (n % 47 == 0) ctl = (speed_control_t){.mode = SPEED_MODE_PI};
        speed_result_t out = apply_common_target(&ctl, 400, l, r, 100U, 100U,
            (speed_result_t){.status = SPEED_LOOP_COMPUTED});
        if (out.status != SPEED_LOOP_COMPUTED) return 1;
        printf("%d %d %" PRId32 " %" PRId32 "\n",
               out.pm[0], out.pm[1], ctl.integral[0], ctl.integral[1]);
        ++n;
    }
    return !feof(stdin) || !n || n % 47 != 0;
}
