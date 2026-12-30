/* Host only. Each input has an unsigned byte length, then the exact UART bytes. */
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <drive_set_rx.h>
#include <drive_set_rx.h>

#if TMR_TRACK183_ENABLED
static void check_example(void)
{
    static const char wire[] =
        "SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249\n";
    const drive_session_id_t active = {DRIVE_OWNER_ROS2, 11, 22, 1};
    drive_rx_set_t s;
    assert(!drive_decode_set(NULL, DRIVE_SET_BYTES, &s));
    assert(!drive_decode_set(wire, sizeof wire - 1, NULL));
    assert(!drive_decode_set(wire, SIZE_MAX, &s));
    assert(drive_decode_set(wire, sizeof wire - 1, &s));
    assert(s.tx == 102 && s.ack_seq == 2 && s.hold_ms == 61 && s.crc == 0xE249);
    const drive_set_check_t result = drive_check_set(&active, 1, 100, &s.command, 82 - s.hold_ms);
    assert(result.action == DRIVE_SET_ACCEPT && result.remaining_ms == 146);
    assert(drive_check_set(&active, 2, 100, &s.command, 0).action == DRIVE_SET_IGNORE);
    assert(drive_check_set(&active, 1, 0, &s.command, 0).action == DRIVE_SET_EXPIRED);
    assert(s.command.remaining_ms == 167);
}

static void inspect(const char *wire, size_t len)
{
    drive_rx_set_t s;
    unsigned char before[sizeof s];
    memset(&s, 0x5a, sizeof s);
    memcpy(before, &s, sizeof s);
    if (!drive_decode_set(wire, len, &s)) {
        assert(memcmp(before, &s, sizeof s) == 0);
        puts("INVALID");
        return;
    }
    const drive_target_update_t *u = &s.command.update;
    const drive_session_id_t *id = &u->session;
    assert(id->owner == DRIVE_OWNER_BROWSER || id->owner == DRIVE_OWNER_ROS2);
    printf("%c %" PRIu32 " %" PRIu32 " %" PRIu32 " %" PRIu32 " %" PRIu32
           " %" PRIu32 " %u %d %d %u %04X\n",
           id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R', id->esp_boot, id->stm_boot,
           id->session_id, s.tx, u->target_seq, s.ack_seq, (unsigned)s.command.remaining_ms,
           (int)u->target.left_cps, (int)u->target.right_cps, (unsigned)s.hold_ms, (unsigned)s.crc);
}
#endif

int main(void)
{
#if TMR_TRACK183_ENABLED
    check_example();
    int n;
    while ((n = getchar()) != EOF) {
        const size_t len = (size_t)n;
        char *wire = malloc(len ? len : 1);
        if (!wire || fread(wire, 1, len, stdin) != len) return EXIT_FAILURE;
        inspect(wire, len);
        free(wire);
    }
    if (ferror(stdin)) return EXIT_FAILURE;
#endif
    return EXIT_SUCCESS;
}
