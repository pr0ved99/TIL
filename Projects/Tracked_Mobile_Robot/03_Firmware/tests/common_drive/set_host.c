/* PC only. Exercise the SET formatter without a serial port or a motor loop. */
#include <drive_set.h>
#include <drive_set.h>
#include "drive_feedback.h"
#include <assert.h>
#include <inttypes.h>
#include <string.h>

static const drive_begin_t start = {
    .session = {DRIVE_OWNER_ROS2, 11, 22, 1},
    .base = 100, .offer = 1, .surface = 'G',
    .config = {
        .mode = DRIVE_MODE_PI,
        .left = {150, 180, 100, 200, false, 150},
        .right = {150, 180, 100, 200, false, 150},
        .boost_ms = 250, .auto_i_limits = true
    }
};

static const drive_set_t example = {
    .command = {
        .update = {{DRIVE_OWNER_ROS2, 11, 22, 1}, 2, {492, 500}},
        .remaining_ms = 167
    },
    .index = 2, .ack_seq = 2, .hold_ms = 61
};

static void check_buffers(void)
{
    char guard[LINK44_SIZE + 2];
    assert(drive_format_begin(guard, sizeof guard, &start) == 121);
    assert(drive_format_set(NULL, sizeof guard, &start, 1, &example) == 0);
    assert(drive_format_set(guard, sizeof guard, NULL, 1, &example) == 0 && !guard[0]);
    assert(drive_format_set(guard, sizeof guard, &start, 1, NULL) == 0 && !guard[0]);
    for (size_t size = 0; size <= LINK44_SIZE; ++size) {
        memset(guard, '!', sizeof guard);
        char *out = guard + 1;
        int n = drive_format_set(out, size, &start, 1, &example);
        assert(guard[0] == '!' && out[size] == '!');
        if (size < 90) {
            assert(!n && (!size || !out[0]));
        } else {
            assert(n == 89 && strlen(out) == 89 && out[88] == '\n');
            assert(!strcmp(out + 83, ",E249\n"));
        }
    }
}

static void reject(drive_begin_t b, uint32_t prev, drive_set_t s)
{
    char out[LINK44_SIZE] = "previous request";
    assert(!drive_format_set(out, sizeof out, &b, prev, &s));
    assert(!out[0]);
}

static void check_fields(void)
{
    reject(start, 2, example);
    reject(start, 3, example);
    reject(start, UINT32_MAX, example);
#define BAD(field, val) do { drive_set_t s = example; s.field = (val); reject(start, 0, s); } while (0)
    BAD(command.update.session.owner, DRIVE_OWNER_BROWSER);
    BAD(command.update.session.esp_boot, 12);
    BAD(command.update.session.stm_boot, 23);
    BAD(command.update.session.session_id, 2);
    BAD(command.update.target_seq, 0);
    BAD(command.update.target.left_cps, -8001);
    BAD(command.update.target.right_cps, 8001);
    BAD(command.update.target.left_cps, INT16_MAX);
    BAD(command.update.target.right_cps, INT16_MIN);
    BAD(command.remaining_ms, 0);
    BAD(command.remaining_ms, 201);
    BAD(index, 0);
    BAD(index, 4095);
    BAD(index, UINT32_MAX);
    BAD(ack_seq, 0);
    BAD(hold_ms, 200);
#undef BAD
#define BAD_START(field, val) do { drive_begin_t b = start; b.field = (val); reject(b, 1, example); } while (0)
    BAD_START(base, 0);
    BAD_START(base, UINT32_MAX - 4094U);
    BAD_START(offer, 0);
    BAD_START(config.mode, DRIVE_MODE_P);
#undef BAD_START

    drive_begin_t b = start;
    drive_set_t s = example;
    b.base = UINT32_MAX - 4095U;
    s.index = 4094;
    s.ack_seq = UINT32_MAX;
    s.command.update.target_seq = UINT32_MAX;
    char out[LINK44_SIZE];
    assert(drive_format_set(out, sizeof out, &b, UINT32_MAX - 1U, &s) == 89);
    assert(strstr(out, ",FFFFFFFE,FFFFFFFF,167,+0492,+0500,FFFFFFFF,061,"));
    b.session.session_id = s.command.update.session.session_id = 0;
    reject(b, 1, s);
}

int main(void)
{
    check_buffers();
    check_fields();
    char owner;
    drive_begin_t b = start;
    drive_set_t s = example;
    uint32_t previous;
    drive_target_update_t *u = &s.command.update;
    while (scanf(" %c %" SCNu32 " %" SCNu32 " %" SCNu32 " %" SCNu16
                 " %" SCNd16 " %" SCNd16 " %" SCNu32 " %" SCNu16,
                 &owner, &s.index, &previous, &u->target_seq, &s.command.remaining_ms,
                 &u->target.left_cps, &u->target.right_cps, &s.ack_seq, &s.hold_ms) == 9) {
        assert(owner == 'B' || owner == 'R');
        b.session.owner = owner == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;
        u->session = b.session;
        char out[LINK44_SIZE];
        int n = drive_format_set(out, sizeof out, &b, previous, &s);
        assert(n == 89 && out[89] == '\0');
        assert(fwrite(out, 1, 89, stdout) == 89);
    }
    return feof(stdin) ? 0 : 1;
}
