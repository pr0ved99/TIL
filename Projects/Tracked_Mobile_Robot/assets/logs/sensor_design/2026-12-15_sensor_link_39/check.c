/* PC-only range experiment. No motor, UART, socket or board HAL. */
#if !defined(__linux__) || defined(NDEBUG)
#error Run on the Linux host with assertions enabled.
#endif
#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include "drive_command_mapper.h"
#include "wifi_control_state.c"  /* exercise the real active_tel_valid() */

/* Simulation only. One direction at a time, equal duty, no straight-line gain.
 * The independent run limit is fixed locally, never taken from a drive request.
 * A real controller also needs stop latching, timing and sensor interlocks. */
static bool preview(int dir, int magnitude, int run_limit, drive_command_request_t *out)
{
    *out = (drive_command_request_t){0};
    if ((dir != 1 && dir != -1) || run_limit < 0 || run_limit > 1000 ||
        magnitude < 0 || magnitude > run_limit) return false;
    out->left_signed_permille = out->right_signed_permille = dir * magnitude;
    return true;
}

int main(void)
{
    drive_command_request_t r;
    for (int v = -100; v <= 100; ++v) {
        int sign = v < 0 ? -1 : 1;
        int right = sign*v*150/100;
        int left = (right*(v < 0 ? 930 : 960)+500)/1000;
        assert(drive_command_map(v, 0, 150, &r));
        assert(r.left_signed_permille == sign*left && r.right_signed_permille == sign*right);
        assert(!drive_command_map(v, 0, 1000, &r));
        assert(!r.left_signed_permille && !r.right_signed_permille);
    }
    puts("STM saved mapper: all 201 straight requests at cap 150 match; cap 1000 rejected, request cleared");
    assert(drive_command_map(0,500,200,&r));
    assert(r.left_signed_permille == -200 && r.right_signed_permille == 200);
    assert(drive_command_map(100,250,150,&r));
    assert(r.left_signed_permille == 50 && r.right_signed_permille == 150);
    puts("STM saved mapper: pure turn -200/+200 and mixed +50/+150 unchanged");

    for (int d = -1; d <= 1; d += 2) {
        wifi_control_tel_t tel = {.state=WIFI_CONTROL_STM_ARMED, .vx_mmps=d*100};
        for (int mag = 0; mag <= 1001; ++mag) {
            tel.left_pwm = tel.right_pwm = d*mag;
            assert(active_tel_valid(&tel) == (mag <= 200));
        }
        for (int cap = 0; cap <= 1000; ++cap) {
            for (int mag = 0; mag <= 1001; ++mag) {
                bool ok = preview(d,mag,cap,&r);
                assert(ok == (mag <= cap));
                int expected = ok ? d*mag : 0;
                assert(r.left_signed_permille == expected && r.right_signed_permille == expected);
            }
        }
    }
    puts("ESP saved ACTIVE TEL validator: both directions allow 0..200 and reject 201..1001 with nonzero vx");
    assert(!preview(0,10,150,&r) && !preview(2,10,150,&r));
    assert(!preview(1,0,-1,&r) && !preview(1,10,1001,&r));
    assert(!preview(-1,INT_MIN,150,&r) && !preview(1,INT_MAX,150,&r));
    assert(!r.left_signed_permille && !r.right_signed_permille);
    puts("PC candidate: independent per-run limit 0..1000, both signs, equal raw duty, excess rejected");
    puts("No physical output, firmware edit or actuation test.");
}
