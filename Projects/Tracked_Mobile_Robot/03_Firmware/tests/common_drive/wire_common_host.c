/* PC-only checks for DV1 number allocation and frame length boundaries. */
#include <drive_wire_common.h>
#include <drive_wire_common.h>
#include <assert.h>
#include <limits.h>
#include <string.h>

static void reject(int n, drive_length_rule_t rule, int limit)
{
    char out[LINK44_SIZE] = "123456789";
    assert(!drive_finish_frame(out, sizeof out, n, rule, limit));
    assert(!out[0]);
}

int main(void)
{
    const uint32_t last = UINT32_MAX - (LINK44_SPAN - 1U);
    assert(!drive_base_valid(0) && drive_base_valid(1));
    assert(drive_base_valid(last) && !drive_base_valid(last + 1U));
    assert(!drive_base_valid(UINT32_MAX));

    /* "123456789" has CRC 29B1. The extra byte is the local NUL. */
    char out[LINK44_SIZE] = "123456789";
    assert(!drive_finish_frame(NULL, 16, 9, DRIVE_EXACT, 15));
    assert(!drive_finish_frame(out, 0, 9, DRIVE_EXACT, 15) && out[0] == '1');
    assert(drive_finish_frame(out, 16, 9, DRIVE_EXACT, 15) == 15);
    assert(!strcmp(out, "123456789,29B1\n"));
    assert(drive_finish_frame(out, 16, 9, DRIVE_AT_MOST, 16) == 15);
    assert(!strcmp(out, "123456789,29B1\n"));
    reject(9, DRIVE_EXACT, 16);
    reject(9, DRIVE_EXACT, 14);
    reject(9, DRIVE_AT_MOST, 14);
    reject(9, (drive_length_rule_t)99, 15);
    reject(-1, DRIVE_AT_MOST, 116);
    reject(0, DRIVE_AT_MOST, 116);
    reject(INT_MAX, DRIVE_AT_MOST, INT_MAX);
    reject(LINK44_SIZE - 6, DRIVE_AT_MOST, LINK44_SIZE);

    /* Even when the body's snprintf was truncated, its return is the full length. */
    char tiny[2] = "x";
    assert(!drive_finish_frame(tiny, sizeof tiny, 90, DRIVE_AT_MOST, 116));
    assert(!tiny[0]);
    assert(!drive_finish_frame(out, 15, 9, DRIVE_EXACT, 15) && !out[0]);
    memset(out, 'a', sizeof out);
    assert(drive_finish_frame(out, sizeof out, LINK44_SIZE - 7,
                              DRIVE_AT_MOST, LINK44_SIZE - 1) == LINK44_SIZE - 1);
    assert(out[LINK44_SIZE - 2] == '\n' && out[LINK44_SIZE - 1] == '\0');
    return 0;
}
