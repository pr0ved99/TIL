/* PC-only checks. No serial ports, control loop or motor output. */
#include <drive_target_time.h>
#include <drive_target_time.h>
#include "link44.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>

_Static_assert(DRIVE_TARGET_VALID_MS == 200U, "target lifetime");
_Static_assert(LINK44_LEASE == 300U, "existing UART lease");

static const drive_session_id_t session = {
    .owner = DRIVE_OWNER_ROS2, .esp_boot = 10, .stm_boot = 20, .session_id = 30
};

static void check_timing(void)
{
    assert(drive_remaining_ms(0, 0) == 0);
    assert(drive_remaining_ms(201, 0) == 0);
    assert(drive_remaining_ms(UINT32_MAX, 0) == 0);
    assert(drive_remaining_ms(200, UINT64_MAX) == 0);
    assert(drive_remaining_ms(200, UINT64_C(1) << 32) == 0);
    for (unsigned budget = 1; budget <= 200; ++budget) {
        assert(drive_remaining_ms(budget, 0) == budget);
        assert(drive_remaining_ms(budget, budget - 1) == 1);
        assert(drive_remaining_ms(budget, budget) == 0);
        assert(drive_remaining_ms(budget, budget + 1) == 0);
    }
    const uint32_t start = UINT32_MAX - 9U, now = 5U;
    assert(drive_remaining_ms(200, (uint32_t)(now - start)) == 185);

    /* Source age, inbound delivery bound, local queue, outbound delivery bound. */
    drive_timed_target_t set = {
        .update = {.session = session, .target_seq = 1, .target = {500, 500}},
        .remaining_ms = drive_remaining_ms(200, 50)
    };
    drive_set_check_t esp = drive_check_set(&session, 0, 100, &set, 20);
    assert(esp.action == DRIVE_SET_ACCEPT && esp.remaining_ms == 130);
    set.remaining_ms = drive_remaining_ms(esp.remaining_ms, 10);
    drive_set_check_t stm = drive_check_set(&session, 0, 60, &set, 5);
    assert(stm.action == DRIVE_SET_ACCEPT && stm.remaining_ms == 115);

    /* Neither a KEEP nor a duplicate grants a new lifetime. */
    assert(drive_check_set(&session, 1, 1, NULL, 0).action == DRIVE_SET_IGNORE);
    assert(drive_check_set(&session, 1, 1, &set, 0).action == DRIVE_SET_IGNORE);
    assert(drive_check_set(&session, 2, 1, &set, 0).action == DRIVE_SET_IGNORE);
    assert(drive_check_set(&session, 1, 0, NULL, 0).action == DRIVE_SET_EXPIRED);
    set.update.target_seq = 2;
    set.remaining_ms = 200;
    assert(drive_check_set(&session, 1, 1, &set, 0).action == DRIVE_SET_ACCEPT);
    assert(drive_check_set(&session, 1, 0, &set, 0).action == DRIVE_SET_EXPIRED);
    assert(drive_check_set(&session, 1, 201, &set, 0).action == DRIVE_SET_EXPIRED);
    set.update.target = (drive_speed_target_t){0, 0};
    assert(drive_check_set(&session, 1, 1, &set, 199).action == DRIVE_SET_ACCEPT);
    assert(drive_check_set(&session, 1, 1, &set, 200).action == DRIVE_SET_IGNORE);
    assert(drive_check_set(NULL, 1, 1, &set, 0).action == DRIVE_SET_IGNORE);
    set.remaining_ms = 201;
    assert(drive_check_set(&session, 1, 1, &set, 1).action == DRIVE_SET_IGNORE);
    set.remaining_ms = 0;
    assert(drive_check_set(&session, 1, 1, &set, 0).action == DRIVE_SET_IGNORE);
    set.remaining_ms = 200;
    ++set.update.session.stm_boot;
    assert(drive_check_set(&session, 1, 1, &set, 0).action == DRIVE_SET_IGNORE);
}

int main(void)
{
    check_timing();
    /* One process per session. Only the sender uses the original sample stamp. */
    uint32_t last_seq = 0, last_rx = 0, sent, stamp, transit;
    uint16_t budget = DRIVE_TARGET_VALID_MS;
    drive_timed_target_t set = {.update.session = session};
    drive_target_update_t *u = &set.update;
    while (scanf("%" SCNu32 " %" SCNu32 " %" SCNu32 " %" SCNu32 " %" SCNd16 " %" SCNd16,
                 &sent, &stamp, &transit, &u->target_seq,
                 &u->target.left_cps, &u->target.right_cps) == 6) {
        set.remaining_ms = drive_remaining_ms(DRIVE_TARGET_VALID_MS, sent - stamp);
        uint32_t rx = sent + transit;
        uint16_t left = drive_remaining_ms(budget, rx - last_rx);
        drive_set_check_t result = drive_check_set(&session, last_seq, left, &set, transit);
        if (result.action == DRIVE_SET_EXPIRED) {
            puts("expired");
            return 0;
        }
        assert(result.action == DRIVE_SET_ACCEPT);
        last_seq = u->target_seq;
        last_rx = rx;
        budget = result.remaining_ms;
        printf("%" PRIu32 " %d %d %u\n", last_seq, u->target.left_cps,
               u->target.right_cps, (unsigned)budget);
    }
    return !feof(stdin) || !last_seq;
}
