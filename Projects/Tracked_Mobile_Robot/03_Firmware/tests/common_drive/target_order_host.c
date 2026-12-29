/* Host-only contract checks. No serial port, transport or motor dispatch. */
#include <drive_session.h>
#include <drive_session.h>
#include "drive_start_config.h"
#include "link44.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>

static const drive_session_id_t browser = {
    .owner = DRIVE_OWNER_BROWSER, .esp_boot = 10, .stm_boot = 20, .session_id = 30
};

static void check_sessions(void)
{
    drive_target_update_t u = {.session = browser, .target_seq = 4, .target = {300, 300}};
    assert(!drive_session_matches(NULL, &browser));
    assert(!drive_session_matches(&browser, NULL));
    assert(!drive_target_is_newer(NULL, 0, &u));
    assert(!drive_target_is_newer(&browser, 0, NULL));

    drive_session_id_t changes[4] = {browser, browser, browser, browser};
    changes[0].owner = DRIVE_OWNER_ROS2;
    ++changes[1].esp_boot;
    ++changes[2].stm_boot;
    ++changes[3].session_id;
    for (unsigned i = 0; i < 4; ++i) {
        assert(!drive_target_is_newer(&changes[i], 0, &u));
        u.session = changes[i];
        assert(!drive_target_is_newer(&browser, 0, &u));
        assert(drive_target_is_newer(&changes[i], 0, &u));
        u.session = browser;
    }

    drive_session_id_t invalid[5] = {browser, browser, browser, browser, browser};
    invalid[0].owner = DRIVE_OWNER_NONE;
    invalid[1].owner = (drive_owner_t)99;
    invalid[2].esp_boot = 0;
    invalid[3].stm_boot = 0;
    invalid[4].session_id = 0;
    for (unsigned i = 0; i < 5; ++i)
        assert(!drive_session_matches(&invalid[i], &invalid[i]));
}

static void check_order(void)
{
    drive_target_update_t u = {.session = browser, .target = {300, 300}};
    assert(!drive_target_is_newer(&browser, 0, &u));
    u.target_seq = 1;
    assert(drive_target_is_newer(&browser, 0, &u));
    u.target = (drive_speed_target_t){0, 0};
    u.target_seq = 3;
    assert(drive_target_is_newer(&browser, 1, &u));
    u.target = (drive_speed_target_t){420, 420};
    assert(!drive_target_is_newer(&browser, 3, &u));
    u.target_seq = 2;
    assert(!drive_target_is_newer(&browser, 3, &u));

    drive_session_id_t fresh = browser;
    ++fresh.session_id;
    u.target_seq = 4;
    assert(!drive_target_is_newer(&fresh, 0, &u));
    u.session = fresh;
    u.target_seq = 1;
    assert(drive_target_is_newer(&fresh, 0, &u));
    assert(!drive_target_is_newer(&fresh, UINT32_MAX, &u));
    u.target_seq = UINT32_MAX;
    assert(drive_target_is_newer(&fresh, UINT32_MAX - 1U, &u));
    assert(!drive_target_is_newer(&fresh, UINT32_MAX, &u));
}

/* Existing TRK183 uses a separate transport sequence even when the goal is unchanged. */
static void check_transport(void)
{
    const link44_id_t id = {.esp=10, .stm=20, .session=30, .base=100, .offer=1,
                            .tag="T183GIFRV39774"};
    const char *plan = "WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774";
    char line[LINK44_SIZE];
    int n = link44_format(plan, line, sizeof line, &id, 5, 1000, false);
    assert(n > 0 && line[n-1] == '\n');
    for (unsigned expected = 4; expected <= 6; ++expected)
        assert(air48_match(plan, line, (size_t)n-1, &id, expected, 1000, false)
               == (expected == 5));
}

int main(void)
{
    check_sessions();
    check_order();
    check_transport();

    /* One recorded run per invocation. Only target order is checked here. */
    drive_session_id_t ros = browser;
    ros.owner = DRIVE_OWNER_ROS2;
    drive_target_update_t u = {.session = ros};
    uint32_t last = 0;
    while (scanf("%" SCNu32 " %" SCNd16 " %" SCNd16, &u.target_seq,
                 &u.target.left_cps, &u.target.right_cps) == 3) {
        assert(drive_target_is_newer(&ros, last, &u));
        last = u.target_seq;
        printf("%" PRIu32 " %d %d\n", last, u.target.left_cps, u.target.right_cps);
    }
    return !feof(stdin) || !last;
}
