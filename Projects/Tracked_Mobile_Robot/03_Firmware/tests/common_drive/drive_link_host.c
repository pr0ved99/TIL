#include "drive_begin_rx.h"
#if TMR_TRACK183_ENABLED
#include "drive_begin_tx_host.inc"
#endif

int main(void)
{
    mock_roots();
    /* APP_MAIN_BOOT */
    assert(s_boot_id != 0);
    mock_now_ms = 1000;
    s_stm_startup_status = "READY";
    s_stm_startup.state = STM_STARTUP_READY;
    wifi_ws_session_t ws = {.id = 7};
    s_sessions[0] = &ws;

#if TMR_TRACK183_ENABLED
    assert(s_dv1.owner.phase == DRIVE_IDLE && s_dv1.owner.slot.boot_id == s_boot_id);
    s_stm_telemetry = (stm_telemetry_t){
        .valid = true, .state = "DISARMED", .encoder_valid = true, .rx_ms = 1000,
        .t_ms = 400, .encoder_t_ms = 400
    };
    s_stm_k1 = (stm_k1_t){
        .valid = true, .reason = "ok", .state = "BOTH_HIGH", .received_ms = 1000,
        .ms = 400, .j7_uv = 12000000, .j8_uv = 12000000
    };
    pair41 = (pair41_peer_t){
        .stm = 22, .round = 8, .state = "MATCH", .waiting = true, .received = 999
    };
    assert(dry44_ready_locked(wifi_control_now()));
    const drive_pi_axis_t axis = {.launch_pm = 150, .cap_pm = 180, .ff_pm = 150};
    drive_begin_t b = {
        .base = 100, .surface = 'G',
        .config = {.mode = DRIVE_MODE_PI, .boost_ms = 250, .left = axis, .right = axis}
    };
    char line[LINK44_SIZE];
#define BEGIN(deadline) drive_prepare_begin_locked(line, sizeof line, b, DRIVE_OWNER_ROS2, 8, deadline)

    /* Failed preparation must not claim an ID or clear previous feedback. */
    s_dv1.history.ack_seq = 9;
    s_dv1.begin.base = 42;
    assert(!BEGIN(1050));
    s_dv1.peer_boot = 22;
    assert(!BEGIN(mock_now_ms));
    pair41.restart = true;
    assert(!BEGIN(1050));
    pair41.restart = false;
    pair41.received = mock_now_ms - SENSOR41_WAIT;
    assert(!BEGIN(1050));
    pair41.received = 999;
    s_stm_telemetry.right_cps = 1;
    assert(!BEGIN(1050));
    s_stm_telemetry.right_cps = 0;
    s_stm_k1.j8_uv = 0;
    assert(!BEGIN(1050));
    s_stm_k1.j8_uv = 12000000;
    b.config.boost_ms = 0;
    assert(!BEGIN(1050));
    b.config.boost_ms = 250;
    assert(!drive_prepare_begin_locked(line, 10, b, DRIVE_OWNER_ROS2, 8, 1050));
    assert(!line[0] && s_dv1.owner.phase == DRIVE_IDLE);
    assert(s_dv1.owner.slot.next_control_id == 1 && !s_dv1.owner.slot.ws_session_id);
    assert(s_dv1.history.ack_seq == 9 && s_dv1.begin.base == 42);

    /* A released legacy session still occupies the slot until cleanup. */
    assert(preview_queue_locked(&ws, s_boot_id, 7, 1, (dp_plan_t){0}, true));
    assert(!BEGIN(1050));
    preview_revoke_locked("released");
    assert(preview_owner.used && !preview_owner.live && !BEGIN(1050));
    memset(&preview_owner, 0, sizeof preview_owner);  /* Simulated cleanup. */

    int n = BEGIN(1050);
    drive_rx_begin_t rx;
    assert(n == 121 && drive_decode_begin(line, n, &rx) && rx.begin.offer == 8);
    assert(rx.begin.session.session_id == 1 && rx.begin.session.owner == DRIVE_OWNER_ROS2);
    assert(rx.begin.session.esp_boot == s_boot_id && rx.begin.session.stm_boot == 22);
    assert(!s_dv1.history.ack_seq && s_dv1.history.pending.tx == 100);
    assert(s_dv1.history.pending.crc == rx.crc && s_dv1.owner.phase == DRIVE_OPENING);
    assert(!BEGIN(1050));
    assert(!preview_queue_locked(&ws, s_boot_id, 7, 2, (dp_plan_t){0}, true));

    /* The fixture supplies the first reply. No UART traffic is generated. */
    drive_feedback_frame_t f = {
        .kind = 'A', .request_tx = 100, .request_crc = rx.crc ^ 1U,
        .reply_seq = 1, .report.session = rx.begin.session
    };
    n = drive_format_feedback(line, sizeof line, &s_dv1.begin, &f);
    assert(n > 0 && drive_receive_feedback(&s_dv1.begin, &s_dv1.history, line, n, 1005)
                    == DRIVE_MATCH_IGNORE);
    assert(s_dv1.history.pending.tx == 100 && s_dv1.owner.phase == DRIVE_OPENING);
    f.request_crc = rx.crc;
    n = drive_format_feedback(line, sizeof line, &s_dv1.begin, &f);
    assert(n > 0 && drive_receive_feedback(&s_dv1.begin, &s_dv1.history, line, n, 1010)
                    == DRIVE_MATCH_ACK);
    drive_owner_sync(&s_dv1.owner, &s_dv1.history, NULL);
    assert(s_dv1.owner.phase == DRIVE_ACTIVE);
    assert(!preview_queue_locked(&ws, s_boot_id, 7, 2, (dp_plan_t){0}, true));
    drive_owner_close(&s_dv1.owner);
    assert(s_dv1.owner.phase == DRIVE_CLOSING);
    assert(!preview_queue_locked(&ws, s_boot_id, 7, 2, (dp_plan_t){0}, true));
    assert(ws.last_request_id == 1 && !preview_owner.used);
    wifi_command_request_t stop = {.type = WIFI_COMMAND_DISARM, .request_id = 2};
    assert(!preview_command_locked(&ws, &stop) && preview_owner.stop_requested);
#else
    assert(preview_queue_locked(&ws, s_boot_id, 7, 1, (dp_plan_t){0}, true));
#endif
    assert(!mock_write_count);
#if TMR_TRACK183_ENABLED
    s_dv1.peer_boot = 0;
    check_begin_tx(b, &ws);
#endif
    return 0;
}
