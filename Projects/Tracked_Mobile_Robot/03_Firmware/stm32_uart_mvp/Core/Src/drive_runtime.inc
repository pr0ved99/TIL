/* DV1 runs only in the UART task. It borrows the TRK183 guard, encoder
 * observer, PI and final output writer. No parser writes nonzero PWM. */
#include "../../../shared/drive_begin_rx.h"
#include "../../../shared/drive_end_rx.h"
#include "../../../shared/drive_set_timing.h"

/* Main loop is the only reader and writer. The ISR only queues bytes.
 * SET replaces one validated target. The control window consumes it once. */
static struct {
    bool active, ending, started, changing;
    drive_begin_t begin;
    drive_feedback_frame_t ack, reply;
    drive_timed_target_t mailbox;
    uint32_t ack_tx_ms, first_on, pi_interval_ms, sampled, idle_since;
    int64_t left, right;
    unsigned quiet;
} dv;

static const char *dv_deadline(uint32_t now)
{
    if (!dv.active) return NULL;
    if (now - dry44.stamp >= dv.mailbox.remaining_ms) return "target_expired";
    unsigned limit = dv.begin.config.time_limit_s;
    if (dv.started && limit && now - dv.first_on >= 1000U * limit) return "time";
    return NULL;
}

/* DV1 allows one outstanding request. Keep its reference while folding
 * newer state into an unsent A. Once dequeued, the UART owns a byte copy. */
static bool dv_feedback_pending(void)
{
    return dv.reply.kind != 0;
}

static uint16_t dv_prepare_feedback(char *out, size_t size)
{
    drive_feedback_frame_t *f = &dv.reply;
    ++f->reply_seq;
    int n = drive_format_feedback(out, size, &dv.begin, f);
    if (!n) {
        f->kind = 0;
        if (dv.active) drive_abort("dv_format");
        return 0;
    }
    return (uint16_t)n;
}

/* Main-loop only. Keep the reference and its timestamp together. The peer
 * can measure hold only after this A arrives. Queue time precedes its TX. */
static void dv_finish_feedback(bool started, uint32_t tx_ms)
{
    if (started && dv.reply.kind == 'A') {
        dv.ack = dv.reply;
        dv.ack_tx_ms = tx_ms;
    }
    dv.reply.kind = 0;
}

static void dv_ack(uint32_t tx, uint16_t crc)
{
    dv.reply.kind = 'A';
    dv.reply.request_tx = tx;
    dv.reply.request_crc = crc;
}

static void dv_event(drive_reply_state_t state)
{
    if (!dv_feedback_pending()) dv.reply.kind = 'E';
    dv.reply.report.state = state;
}

static void dv_reset_still(uint32_t now)
{
    dv.idle_since = now;
    dv.sampled = air48.left_ms;
    dv.left = s_encoder_sample.left_count;
    dv.right = s_encoder_sample.right_count;
    dv.quiet = 0;
}

/* Called by every trip path after stopping both channels. Never erase
 * accepted/applied numbers on cancellation or a failed output write. */
static void dv_off(const char *why)
{
    if (!dv.active) return;
    dv.active = false;
    dv.ending = true;
    g179.pending = false;
    trk.integral[0] = trk.integral[1] = 0;
    dv.mailbox = (drive_timed_target_t){0};
    dv.pi_interval_ms = 0;
    drive_feedback_t *r = &dv.reply.report;
    if (!r->end_reason) {
        r->end_reason = !strcmp(why,"time") ? DRIVE_END_TIME_LIMIT :
            !strcmp(why,"target_expired") ? DRIVE_END_TARGET_EXPIRED :
            !strcmp(why,"estop") ? DRIVE_END_ESTOP :
            !strcmp(why,"lease") ? DRIVE_END_UART_TIMEOUT : DRIVE_END_FAULT;
    }
    /* Only report a sequence actually seen. Keep base+4095 for DISARM. */
    dry44.last_seq = s_last_seq;
    dv_reset_still(air48.end_ms);
    dv_event(DRIVE_REPLY_OUTPUT_OFF);
}

/* Two different complete 100 ms speed windows, with no count drift. */
static void dv_observe_stop(uint32_t now)
{
    if (!dv.ending && !(dv.active && dv.changing)) return;
    const encoder_sample_t e = s_encoder_sample;
    if (!e.valid || e.sample_ms != air48.sample || now - e.sample_ms > 20U ||
        air48.left_ms != air48.right_ms || !air48_pwm(0,0) ||
        e.left_count != dv.left || e.right_count != dv.right ||
        s_left_cps || s_right_cps) {
        dv_reset_still(now);
        return;
    }
    uint32_t elapsed = air48.left_ms - dv.sampled;
    if (!elapsed) return;
    if (elapsed < 100U || elapsed > 120U || e.sample_ms - air48.left_ms >= 100U) {
        dv_reset_still(now);
        return;
    }
    dv.sampled = air48.left_ms;
    if (dv.quiet < 2U) ++dv.quiet;
    if (dv.quiet < 2U || now - dv.idle_since < 100U || dv_feedback_pending()) return;
    if (dv.ending) {
        dv.ending = false;
        dv_event(DRIVE_REPLY_STOPPED);
    } else if (!dv.mailbox.update.target.left_cps && !dv.mailbox.update.target.right_cps &&
               dv.reply.report.state != DRIVE_REPLY_STOPPED) {
        dv_event(DRIVE_REPLY_STOPPED);
    }
}

static void dv_configure(const drive_start_config_t *cfg, char surface)
{
    memset(&trk, 0, sizeof trk);
    trk.configured = true;
    track_control_plan_t *p = &trk.plan;
    p->text[0] = 'W';
    p->text[1] = surface;
    p->mode = 'I';
    p->boost_ms = cfg->boost_ms;
    p->i_minus_pm = cfg->auto_i_limits ? TRK_AUTO : cfg->i_minus_pm;
    p->i_plus_pm = cfg->auto_i_limits ? TRK_AUTO : cfg->i_plus_pm;
    for (unsigned i=0; i<2; ++i) {
        const drive_pi_axis_t *a = i ? &cfg->right : &cfg->left;
        p->launch[i] = a->launch_pm;
        p->cap[i] = a->cap_pm;
        p->axis_kp[i] = a->kp_milli;
        p->axis_ki[i] = a->ki_milli;
        p->ff_pm[i] = a->ff_auto ? TRK_AUTO : a->ff_pm;
    }
}

static void dv_open(const drive_rx_begin_t *rx, uint32_t now)
{
    const drive_begin_t *b = &rx->begin;
    const sensor41_t *m = &pair41.msg;
    if (dry44.active || dry44.pending || dv_feedback_pending() || dv.ending || pair41.pending ||
        air48.log_pending || !m->round || b->offer != m->round ||
        b->session.stm_boot != m->stm || b->session.esp_boot != m->esp ||
        b->base <= s_last_seq || b->offer <= dry44.last_offer ||
        b->session.session_id <= dv.begin.session.session_id ||
        (dry44.bound_esp && (dry44.bound_esp != m->esp || s_last_seq != dry44.last_seq)) ||
        drive_check_safety(&now, false) || now - m->ms >= SENSOR41_WAIT) return;

    memset(&dv, 0, sizeof dv);
    dv.active = true;
    dv.begin = *b;
    dv.reply.report.session = b->session;
    dv.mailbox.remaining_ms = DRIVE_TARGET_VALID_MS;
    dv_configure(&b->config, b->surface);
    trk.ros_ground = b->session.owner == DRIVE_OWNER_ROS2 && b->surface == 'G';
    dry44.id = (link44_id_t){.esp=m->esp, .stm=m->stm, .session=b->session.session_id,
                              .base=b->base, .offer=m->round};
    dry44.bound_esp = m->esp;
    dry44.last_seq = b->base + LINK44_SPAN - 1U;
    dry44.last_offer = b->offer;
    dry44.errors = s_error_count;
    dry44.drops = ring_buffer_dropped(&s_rx_rb);
    dry44.left = s_encoder_sample.left_count;
    dry44.right = s_encoder_sample.right_count;
    memset(&g179, 0, sizeof g179);
    motor_output_stop_all();
    s_cmd_timeout_ms = LINK44_LEASE;
    s_state = ROBOT_ARMED;
    s_reason = ROBOT_REASON_NONE;
    s_encoder_arm_valid = true;
    s_encoder_arm_seq = b->base + 1U;
    s_last_seq = b->base;
    s_has_accepted_cmd = true;
    s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    air48.on = air48.off = 0;
    air48.last_sample = s_encoder_sample.sample_ms;
    air48.phase = A48_ARM;
    air48.since = air48.poll = dry44.stamp = now;
    dry44.active = true;
    dv_ack(b->base, rx->crc);
}

static int dv_sign(int v) { return (v > 0) - (v < 0); }

/* Reserve the validated speed window even if a SET is crossing its edge.
 * RX can update the target, but cannot restart this 20 ms deadline. */
static bool drive_queue_pi_window(uint32_t now_ms, uint32_t elapsed_ms)
{
    if (!dv.active) return false;
    dv.pi_interval_ms = elapsed_ms;
    g179.pending_ms = now_ms;
    g179.pending = true;
    return true;
}

/* After draining RX, use the sequence and both goals from one snapshot.
 * A byte arriving during PI defers this window without integrating twice. */
static const char *drive_compute_pi_output(uint32_t *selected_seq)
{
    const drive_target_update_t input = dv.mailbox.update;
    const drive_speed_target_t target = input.target;
    if (!input.target_seq || !drive_session_matches(&dv.begin.session, &input.session) ||
        dv_sign(target.left_cps) != trk.plan.sign[0] ||
        dv_sign(target.right_cps) != trk.plan.sign[1])
        return "track_write";
    trk.plan.goal[0] = trk_abs(target.left_cps);
    trk.plan.goal[1] = trk_abs(target.right_cps);
    const int previous_integral[2] = {trk.integral[0], trk.integral[1]};
    int next_duty[2];
    const char *fault = track_compute_duty_pair(next_duty, dv.pi_interval_ms);
    if (fault) return fault;
    if (ring_buffer_available(&s_rx_rb)) {
        trk.integral[0] = previous_integral[0];
        trk.integral[1] = previous_integral[1];
        return NULL; /* Leave selected_seq zero and the original deadline intact. */
    }
    dv.pi_interval_ms = 0;
    trk.tracking = true;
    g179.axis[0].next = next_duty[0];
    g179.axis[1].next = next_duty[1];
    *selected_seq = input.target_seq;
    return NULL;
}

/* Reversals and starting a previously idle axis require a zero-output
 * interval. A single-axis zero can drop just that channel immediately. */
static void drive_accept_speed_target(const drive_rx_set_t *set_frame, uint32_t now_ms)
{
    const char *fault = drive_check_safety(&now_ms, false);
    if (fault) {
        drive_abort(fault);
        return;
    }
    uint32_t remaining_ms = drive_remaining_ms(dv.mailbox.remaining_ms, now_ms - dry44.stamp);
    drive_set_check_t check = drive_check_received_set(&dv.begin, &dv.ack, remaining_ms, set_frame,
                                                       (uint64_t)(now_ms - dv.ack_tx_ms) + 2U);
    if (check.action == DRIVE_SET_EXPIRED) {
        drive_abort("target_expired");
        return;
    }
    if (check.action != DRIVE_SET_ACCEPT || dv.reply.kind == 'A') return;
    dv.mailbox = set_frame->command;
    dv.mailbox.remaining_ms = check.remaining_ms;
    dry44.stamp = s_last_cmd_ms = s_last_accepted_cmd_ms = now_ms;
    s_last_seq = set_frame->tx;
    drive_feedback_t *report = &dv.reply.report;
    report->accepted_seq = dv.mailbox.update.target_seq;
    report->state = DRIVE_REPLY_ACCEPTED;
    dv_ack(set_frame->tx, set_frame->crc);
    const drive_speed_target_t target = dv.mailbox.update.target;
    int target_cps[] = {target.left_cps, target.right_cps};
    bool both_zero = !target_cps[0] && !target_cps[1];
    bool requires_stop = both_zero;
    for (unsigned track_index = 0; track_index < 2; ++track_index)
        if (target_cps[track_index] &&
            dv_sign(target_cps[track_index]) != trk.plan.sign[track_index])
            requires_stop = true;
    if (requires_stop && !dv.changing) {
        motor_output_stop_all();
        air48.on = air48.off = 0;
        dv.changing = true;
        dv.pi_interval_ms = 0;
        dv_reset_still(now_ms);
        memset(&g179, 0, sizeof g179);
        trk.tracking = false;
        trk.integral[0] = trk.integral[1] = 0;
        if (air48.phase != A48_ARM) air48.phase = A48_ZERO;
    }
    if (both_zero) {
        if (!track_output_matches(0, 0)) {
            drive_abort("output");
            return;
        }
        report->applied_seq = report->accepted_seq;
        report->state = dv.quiet >= 2U ? DRIVE_REPLY_STOPPED : DRIVE_REPLY_OUTPUT_OFF;
    } else if (!dv.changing) {
        for (unsigned track_index = 0; track_index < 2; ++track_index) {
            if (target_cps[track_index] || !trk.plan.sign[track_index]) continue;
            trk.plan.sign[track_index] = 0;
            trk.integral[track_index] = 0;
            if (air48.phase == A48_RUN) {
                /* Discard an uncommitted pair. Drop this channel at the next
                 * guarded write without changing the other channel's DIR. */
                if (!g179.pending) {
                    g179.pending = true;
                    g179.pending_ms = now_ms;
                }
                g179.axis[track_index].next = 0;
                g179.axis[1U - track_index].next = g179.axis[1U - track_index].applied;
                dv.pi_interval_ms = 0;
            }
        }
    }
}

/* Only select a target with a current arm-tagged sample. Reset the position
 * origin after coast, before asking the existing writer to settle the pins. */
static void dv_ready(uint32_t now)
{
    const drive_speed_target_t target = dv.mailbox.update.target;
    if (!dv.active || !dv.changing || dv.quiet < 2U ||
        (!target.left_cps && !target.right_cps) ||
        !s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) return;
    int v[] = {target.left_cps, target.right_cps};
    for (unsigned i=0; i<2; ++i) {
        trk.plan.sign[i] = dv_sign(v[i]);
        trk.plan.goal[i] = trk_abs(v[i]);
        dry44.id.tag[6+i] = v[i] < 0 ? 'R' : 'F';
    }
    if (track_apply_duty(0,0) != HAL_OK || !air48_pwm(0,0)) { drive_abort("dv_zero"); return; }
    dv.changing = false;
    dry44.left = s_encoder_sample.left_count;
    dry44.right = s_encoder_sample.right_count;
    memset(&g179, 0, sizeof g179);
    air48.phase = A48_REST;
    air48.since = now;
}

static void dv_applied(uint32_t seq)
{
    if (!dv.active || !seq || seq <= dv.reply.report.applied_seq) return;
    if (!track_output_matches(g179.axis[0].applied, g179.axis[1].applied)) {
        drive_abort("output");
        return;
    }
    dv.reply.report.applied_seq = seq;
    dv_event(seq == dv.reply.report.accepted_seq ? DRIVE_REPLY_APPLIED : DRIVE_REPLY_ACCEPTED);
}

static void drive_handle_frame(const char *line, size_t len)
{
    if (len + 1U >= LINK44_SIZE) return;
    char wire[LINK44_SIZE];
    memcpy(wire, line, len);
    wire[len++] = '\n';
    uint32_t now_ms = HAL_GetTick();
    if (!dv.active) {
        drive_rx_begin_t begin_frame;
        if (drive_decode_begin(wire, len, &begin_frame)) dv_open(&begin_frame, now_ms);
        return;
    }
    drive_rx_end_t end;
    if (drive_decode_end(wire, len, &end) &&
        drive_session_matches(&dv.begin.session, &end.request.session) && end.tx > s_last_seq &&
        end.tx - dv.begin.base < LINK44_COUNT) {
        s_last_seq = end.tx;
        dv.reply.report.end_reason = end.request.reason;
        drive_abort("dv_end");
        dv_ack(end.tx, end.crc);
        return;
    }
    drive_rx_set_t set_frame;
    if (drive_decode_set(wire, len, &set_frame)) drive_accept_speed_target(&set_frame, now_ms);
}
