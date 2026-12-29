/* PC-only contract checks for drive_feedback.h. No transport or motor calls. */
#include <drive_feedback.h>
#include <drive_feedback.h>
#include <assert.h>
#include <stddef.h>

int main(void)
{
    const drive_end_request_t end = {
        .session = {DRIVE_OWNER_BROWSER, 11, 22, 33},
        .reason = DRIVE_END_RELEASE
    };
    const drive_session_id_t *closing = &end.session;
    drive_feedback_t r = {.session = end.session};
    assert(!drive_end_stop_reported(NULL, &r));
    assert(!drive_end_stop_reported(closing, NULL));
    assert(!drive_end_stop_reported(closing, &r));

    /* Goal 8 was cancelled before taking effect. Keep both numbers. */
    r.accepted_seq = r.applied_seq = 7;
    r.state = DRIVE_REPLY_APPLIED;
    assert(!drive_end_stop_reported(closing, &r));
    r.accepted_seq = 8;
    r.state = DRIVE_REPLY_ACCEPTED;
    assert(!drive_end_stop_reported(closing, &r));
    r.end_reason = end.reason;
    r.state = DRIVE_REPLY_OUTPUT_OFF;
    assert(!drive_end_stop_reported(closing, &r));
    r.state = DRIVE_REPLY_STOPPED;
    assert(drive_end_stop_reported(closing, &r));
    assert(r.accepted_seq == 8 && r.applied_seq == 7);

    drive_session_id_t other = *closing;
    ++other.session_id;
    assert(!drive_end_stop_reported(&other, &r));
    other = *closing;
    other.owner = DRIVE_OWNER_ROS2;
    assert(!drive_end_stop_reported(&other, &r));
    other = *closing;
    ++other.stm_boot;
    assert(!drive_end_stop_reported(&other, &r));

    r.applied_seq = 9;
    assert(!drive_end_stop_reported(closing, &r));
    r.applied_seq = 8;
    r.end_reason = DRIVE_END_NONE; /* Paused via SET(0, 0). */
    assert(!drive_end_stop_reported(closing, &r));
    r.end_reason = (drive_end_reason_t)99;
    assert(!drive_end_stop_reported(closing, &r));

    /* Stopping before the first target is valid, including after a fault.
     * The report cannot authorize motion or clear a latch. */
    r.applied_seq = r.accepted_seq = 0;
    const drive_end_reason_t reasons[] = {
        DRIVE_END_RELEASE, DRIVE_END_CANCEL, DRIVE_END_COMPLETE,
        DRIVE_END_TIME_LIMIT, DRIVE_END_TARGET_EXPIRED, DRIVE_END_SOURCE_LOST,
        DRIVE_END_UART_TIMEOUT, DRIVE_END_ESTOP, DRIVE_END_FAULT
    };
    for (size_t i = 0; i < sizeof reasons / sizeof reasons[0]; ++i) {
        r.end_reason = reasons[i];
        assert(drive_end_stop_reported(closing, &r));
    }
    return 0;
}
