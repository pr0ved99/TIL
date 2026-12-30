/* Host only. Raw input has a one-byte length prefix. No UART or motor access. */
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <drive_end_rx.h>
#include <drive_end_rx.h>

#if TMR_TRACK183_ENABLED
static void cancellation(void)
{
    const drive_begin_t begin = {.session = {DRIVE_OWNER_ROS2, 11, 22, 1}, .base = 100};
    const drive_end_request_t request = {begin.session, DRIVE_END_CANCEL};
    char line[LINK44_SIZE];
    int len = drive_format_end(line, sizeof line, &begin, 3, &request);
    drive_rx_end_t end;
    assert(len == 58 && drive_decode_end(line, (size_t)len, &end));
    assert(drive_session_matches(&begin.session, &end.request.session));
    assert(end.request.reason == DRIVE_END_CANCEL && end.tx == 103 && end.crc == 0x10E7);

    /* Simulate a receiver that accepted target 2 but last applied target 1. */
    drive_feedback_frame_t f = {
        .report = {end.request.session, 2, 1, DRIVE_REPLY_OUTPUT_OFF, end.request.reason},
        .request_tx = end.tx, .request_crc = end.crc, .reply_seq = 5, .kind = 'A'
    };
    assert(!drive_end_stop_reported(&begin.session, &f.report));
    assert(drive_format_feedback(line, sizeof line, &begin, &f) == 108);
    assert(!strcmp(line + 102, ",B62D\n"));

    f.kind = 'E';
    ++f.reply_seq;
    f.report.state = DRIVE_REPLY_STOPPED;
    assert(drive_end_stop_reported(&begin.session, &f.report));
    assert(drive_format_feedback(line, sizeof line, &begin, &f) == 105);
    assert(!strcmp(line + 99, ",9121\n"));
    ++f.report.session.session_id;
    assert(!drive_end_stop_reported(&begin.session, &f.report));
}

static void inspect(const char *wire, size_t len)
{
    drive_rx_end_t end;
    unsigned char before[sizeof end];
    memset(&end, 0x5A, sizeof end);
    memcpy(before, &end, sizeof end);
    if (!drive_decode_end(wire, len, &end)) {
        assert(!memcmp(before, &end, sizeof end));
        puts("INVALID");
        return;
    }
    const drive_session_id_t *id = &end.request.session;
    const char *name = drive_end_request_name(end.request.reason);
    assert(name && (id->owner == DRIVE_OWNER_BROWSER || id->owner == DRIVE_OWNER_ROS2));
    printf("%c %" PRIu32 " %" PRIu32 " %" PRIu32 " %" PRIu32 " %s %04X\n",
           id->owner == DRIVE_OWNER_BROWSER ? 'B' : 'R', id->esp_boot, id->stm_boot,
           id->session_id, end.tx, name, (unsigned)end.crc);
}
#endif

int main(void)
{
#if TMR_TRACK183_ENABLED
    drive_rx_end_t end;
    assert(!drive_decode_end(NULL, 58, &end));
    assert(!drive_decode_end("", SIZE_MAX, &end));
    assert(!drive_decode_end("", 0, NULL));
    cancellation();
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
