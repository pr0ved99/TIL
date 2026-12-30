/* PC only. Each record starts with one length byte, followed by raw UART bytes. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <drive_begin_rx.h>
#include <drive_begin_rx.h>

#if TMR_TRACK183_ENABLED
static void inspect(const char *wire, size_t len)
{
    drive_rx_begin_t result;
    unsigned char before[sizeof result];
    memset(&result, 0x5A, sizeof result);
    memcpy(before, &result, sizeof result);
    if (!drive_decode_begin(wire, len, &result)) {
        assert(!memcmp(&result, before, sizeof result));
        puts("INVALID");
        return;
    }

    /* The existing encoder checks every field including AUT versus explicit 000. */
    char encoded[LINK44_SIZE];
    assert(len == DRIVE_BEGIN_BYTES);
    assert(drive_format_begin(encoded, sizeof encoded, &result.begin) == (int)len);
    assert(!memcmp(encoded, wire, len));
    const drive_start_config_t *cfg = &result.begin.config;
    printf("%04X %d %d %d\n", (unsigned)result.crc, (int)cfg->left.ff_auto,
           (int)cfg->right.ff_auto, (int)cfg->auto_i_limits);
}
#endif

int main(void)
{
#if TMR_TRACK183_ENABLED
    drive_rx_begin_t result;
    assert(!drive_decode_begin(NULL, DRIVE_BEGIN_BYTES, &result));
    assert(!drive_decode_begin("", SIZE_MAX, &result));
    char empty[DRIVE_BEGIN_BYTES] = {0};
    assert(!drive_decode_begin(empty, sizeof empty, NULL));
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
