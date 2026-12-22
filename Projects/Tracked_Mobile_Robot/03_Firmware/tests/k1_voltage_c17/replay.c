/* Host-side only. Feed ADC blocks on stdin, print one observation per line. */
#include "k1_voltage.h"
#include <inttypes.h>
#include <stdio.h>

static const char *const names[] = {
    [K1_PENDING] = "PENDING", [K1_BOTH_LOW] = "BOTH_LOW",
    [K1_J7_ONLY] = "J7_ONLY", [K1_BOTH_HIGH] = "BOTH_HIGH",
    [K1_UNRESOLVED] = "UNRESOLVED", [K1_REVIEW] = "REVIEW",
    [K1_OUT_OF_RANGE] = "OUT_OF_RANGE", [K1_INVALID] = "INVALID",
    [K1_STALE] = "STALE"
};

int main(void)
{
    k1_voltage_monitor_t monitor;
    k1_voltage_block_t b;
    uint16_t cal;
    uint32_t start;
    if (scanf("%" SCNu32, &start) != 1) return 1;
    k1_voltage_begin(&monitor, start);
    while (scanf("%" SCNu32 " %" SCNu32 " %" SCNu16 " %" SCNu32 " %" SCNu32 " %" SCNu32,
                 &b.seq, &b.board_ms, &cal, &b.pa4_x100, &b.pb0_x100, &b.vrefint_x100) == 6) {
        k1_voltage_report_t r = k1_voltage_update(&monitor, &b, cal);
        printf("%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%s,%s\n",
               r.seq, r.board_ms, r.vdda_uv, r.j7_uv, r.j8_uv, names[r.state], r.reason);
    }
    return ferror(stdin) || !feof(stdin);
}
