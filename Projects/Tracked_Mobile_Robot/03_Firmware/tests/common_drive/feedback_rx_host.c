/* Host only. Each input is length-prefixed and has no extra NUL byte. */
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <drive_feedback_rx.h>
#include <drive_feedback_rx.h>

#if TMR_TRACK183_ENABLED
static void inspect(const char *wire, size_t len)
{
    drive_feedback_frame_t f;
    unsigned char before[sizeof f];
    memset(&f, 0x5A, sizeof f);
    memcpy(before, &f, sizeof f);
    assert(!drive_decode_feedback(wire, len, NULL));
    if (!drive_decode_feedback(wire, len, &f)) {
        assert(!memcmp(before, &f, sizeof f));
        puts("INVALID");
        return;
    }

    const drive_feedback_t *r = &f.report;
    const drive_session_id_t *id = &r->session;
    assert(id->owner == DRIVE_OWNER_BROWSER || id->owner == DRIVE_OWNER_ROS2);
    drive_session_id_t other = *id;
    other.session_id = id->session_id == 1U ? 2U : 1U;
    assert(!drive_end_stop_reported(&other, r));
    printf("%c %" PRIu32 " %" PRIu32 " %" PRIu32 " %" PRIu32 " %c %04X "
           "%" PRIu32 " %" PRIu32 " %" PRIu32 " %d %d %d\n",
           id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R', id->esp_boot, id->stm_boot,
           id->session_id, f.request_tx, f.kind, (unsigned)f.request_crc, f.reply_seq,
           r->accepted_seq, r->applied_seq, (int)r->state, (int)r->end_reason,
           (int)drive_end_stop_reported(id, r));
}
#endif

int main(void)
{
#if TMR_TRACK183_ENABLED
    drive_feedback_frame_t f;
    assert(!drive_decode_feedback(NULL, 108, &f));
    assert(!drive_decode_feedback("", SIZE_MAX, &f));
    int n;
    while ((n = getchar()) != EOF) {
        const size_t len = (size_t)n;
        char *wire = malloc(len ? len : 1);
        if (!wire) return EXIT_FAILURE;
        if (fread(wire, 1, len, stdin) != len) {
            free(wire);
            return EXIT_FAILURE;
        }
        inspect(wire, len);
        free(wire);
    }
    if (ferror(stdin)) return EXIT_FAILURE;
#endif
    return EXIT_SUCCESS;
}
