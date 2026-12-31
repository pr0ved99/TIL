/* One WS status frame for both adapters. Ticket issuance is scoped to the
 * originating connection and begins only after the matched BEGIN ACK. */
static int drive_view_locked(wifi_ws_session_t *s, char *dst, size_t size, uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    const drive_feedback_t *r = &s_dv1.history.last.report;
    const bool fresh = t->valid && now - t->rx_ms < WIFI_CONTROL_TEL_MS;
    const bool complete = s_dv1.stream.complete;
    bool closing = s_dv1.owner.phase == DRIVE_CLOSING;
    bool normal = r->end_reason == DRIVE_END_RELEASE || r->end_reason == DRIVE_END_TIME_LIMIT ||
                  r->end_reason == DRIVE_END_COMPLETE;
    const char *phase = s_dv1.request.client ? "OPENING" :
                        complete ? (normal ? "LINK_OK" : "LINK_ABORTED") :
                        s_dv1.failure ? "LINK_UNCONFIRMED" :
                        closing ? "LINK_STOP" : "LINK";
    uint32_t ticket = 0;
    if (drive_owner_can_set(&s_dv1.owner,s->id,&s_dv1.begin.session) && fresh) {
        for (size_t i=0; i<WS_MAX_CLIENTS; ++i)
            if (s_sessions[i] == s && s->id != preview_owner.closed[i])
                ticket = pv_issue_locked(i,s->id,s_dv1.stream.selection,now);
    }
    const track_control_plan_t *p = &s_dv1.stream.plan;
    const bool edit = r->applied_seq && r->applied_seq == s_dv1.stream.seq;
    const drive_speed_target_t goal = s_dv1.stream.target.update.target;
    const char *reason = s_dv1.failure ? s_dv1.failure : drive_feedback_reason_name(r->end_reason);
    int n = snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"tx1\":true,\"dv1\":true,\"drive\":true,\"ticket\":0,\"k44\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"phase\":\"%s\",\"target\":%u,"
        "\"fresh\":%s,\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32
        ",\"rc\":%" PRIi32 ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64
        "\"],\"stm\":%" PRIu32 ",\"control\":%" PRIu32 ",\"source\":\"%s\","
        "\"accepted\":%" PRIu32 ",\"applied\":%" PRIu32 ",\"state\":\"%s\",\"reason\":\"%s\","
        "\"edit\":%s,\"goal\":[%d,%d],\"still\":[%" PRIu32 ",%" PRIu32 "]}",
        s_boot_id,s->id,ticket,s_dv1.stream.client,s_dv1.stream.selection,phase,
        !p->sign[0] ? 2U : !p->sign[1] ? 1U : 0U,
        fresh?"true":"false",t->left_pwm,t->right_pwm,t->left_cps,t->right_cps,
        t->t_ms,t->left_count,t->right_count,s_dv1.begin.session.stm_boot,
        s_dv1.begin.session.session_id,s_dv1.request.owner==DRIVE_OWNER_ROS2?"ros2":"browser",
        r->accepted_seq,r->applied_seq,drive_feedback_state_name(r),reason,
        edit?"true":"false",goal.left_cps,goal.right_cps,s_dv1.stream.first,s_dv1.stream.tick);
    return n > 0 && (size_t)n < size ? n : -1;
}
