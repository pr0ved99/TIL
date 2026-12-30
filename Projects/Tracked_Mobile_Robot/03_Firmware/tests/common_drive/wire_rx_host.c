/* Host only. A one-byte length preserves CR, LF, NUL and truncated frames. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <drive_wire_rx.h>
#include <drive_wire_rx.h>

#if TMR_TRACK183_ENABLED
static const char *kind_name(drive_rx_kind_t kind)
{
    switch (kind) {
    case DRIVE_RX_INVALID:  return "INVALID";
    case DRIVE_RX_BEGIN:    return "BEGIN";
    case DRIVE_RX_SET:      return "SET";
    case DRIVE_RX_END:      return "END";
    case DRIVE_RX_FEEDBACK: return "FEEDBACK";
    default:                abort();
    }
}
#endif

int main(void)
{
#if TMR_TRACK183_ENABLED
    assert(drive_check_frame(NULL, DRIVE_SET_BYTES).kind == DRIVE_RX_INVALID);
    assert(drive_check_frame("", SIZE_MAX).kind == DRIVE_RX_INVALID);
    int n;
    while ((n = getchar()) != EOF) {
        const size_t len = (size_t)n;
        char *wire = malloc(len ? len : 1);
        if (!wire || fread(wire, 1, len, stdin) != len) return EXIT_FAILURE;
        const drive_rx_frame_t r = drive_check_frame(wire, len);
        free(wire);
        printf("%s %zu %04X\n", kind_name(r.kind), r.body_len, (unsigned)r.crc);
    }
    if (ferror(stdin)) return EXIT_FAILURE;
#endif
    return EXIT_SUCCESS;
}
