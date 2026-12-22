/* Only the board formatter and the real C-17 voltage code run on the PC. */
#include "k1_voltage.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#define HAL_OK 0
#define HAL_UART_Transmit(h, p, n, timeout) (fwrite(p, 1, n, stdout) == (n) ? HAL_OK : 1)
#include "bench_events.inc"

int main(void)
{
    char line[192];
    k1_voltage_monitor_t monitor;
    k1_voltage_block_t b;
    uint32_t start;
    uint16_t cal;
    if (scanf("%" SCNu32, &start) != 1) return 1;
    k1_voltage_begin(&monitor, start);
    while (scanf("%" SCNu32 " %" SCNu32 " %" SCNu16 " %" SCNu32 " %" SCNu32 " %" SCNu32,
                 &b.seq, &b.board_ms, &cal, &b.pa4_x100, &b.pb0_x100, &b.vrefint_x100) == 6) {
        const k1_voltage_report_t previous = monitor.last;
        k1_voltage_update(&monitor, &b, cal);
        assert(k1_emit_change(&previous, &monitor.last, line, sizeof line));
    }
    assert(!k1_emit_change(NULL, &monitor.last, line, 4U));
    return ferror(stdin) || !feof(stdin);
}
