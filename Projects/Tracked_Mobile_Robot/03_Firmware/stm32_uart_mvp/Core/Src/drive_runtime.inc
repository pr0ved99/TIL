/* DV1 runs only in the UART task. It borrows the TRK183 guard, encoder
 * observer, PI and final output writer. No parser writes nonzero PWM. */
#include "../../../shared/drive_begin_rx.h"
#include "../../../shared/drive_end_rx.h"
#include "../../../shared/drive_set_timing.h"

static struct {
    bool active, ending, started, changing, event, queued_ack;
    drive_begin_t begin;
    drive_feedback_frame_t ack, reply;
    drive_speed_target_t target;
    uint32_t budget, ack_ms, first_on, selected, sampled, idle_since;
    int64_t left, right;
    unsigned quiet;
} dv;

static const char *dv_deadline(uint32_t now)
{
    if (!dv.active) return NULL;
    if (now - dry44.stamp >= dv.budget) return "target_expired";
    unsigned limit = dv.begin.config.time_limit_s;
    if (dv.started && limit && now - dv.first_on >= 1000U * limit) return "time";
    return NULL;
}

/* Prioritize A over E. An event can be coalesced into a later ACK. */
static void dv_publish(void)
{
    if (!dv.event || dry44.pending) return;
    drive_feedback_frame_t *f = &dv.reply;
    ++f->reply_seq;
    int n = drive_format_feedback(dry44.reply, sizeof dry44.reply, &dv.begin, f);
    dv.event = false;
    if (!n) {
        if (dv.active) air48_trip("dv_format");
        return;
    }
    if (f->kind == 'A') {
        dv.ack = *f;
        dv.ack_ms = HAL_GetTick();
    }
    dv.queued_ack = f->kind == 'A';
    dry44.pending = (uint16_t)n;
}

static void dv_ack(uint32_t tx, uint16_t crc)
{
    dv.reply.kind = 'A';
    dv.reply.request_tx = tx;
    dv.reply.request_crc = crc;
    dv.event = true;
    dv_publish();
}

static void dv_event(drive_reply_state_t state)
{
    dv.reply.kind = 'E';
    dv.reply.report.state = state;
    dv.event = true;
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
    dv.target = (drive_speed_target_t){0};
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
    if (dv.quiet < 2U || now - dv.idle_since < 100U || dv.event) return;
    if (dv.ending) {
        dv.ending = false;
        dv_event(DRIVE_REPLY_STOPPED);
    } else if (!dv.target.left_cps && !dv.target.right_cps &&
               dv.reply.report.state != DRIVE_REPLY_STOPPED) {
        dv_event(DRIVE_REPLY_STOPPED);
    }
}

static void dv_configure(const drive_start_config_t *cfg, char surface)
{
    memset(&trk, 0, sizeof trk);
    trk.configured = true;
    track183_plan_t *p = &trk.plan;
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
    if (dry44.active || dry44.pending || dv.ending || pair41.pending ||
        air48.log_pending || !m->round || b->offer != m->round ||
        b->session.stm_boot != m->stm || b->session.esp_boot != m->esp ||
        b->base <= s_last_seq || b->offer <= dry44.last_offer ||
        b->session.session_id <= dv.begin.session.session_id ||
        (dry44.bound_esp && (dry44.bound_esp != m->esp || s_last_seq != dry44.last_seq)) ||
        air48_guard(&now, false) || now - m->ms >= SENSOR41_WAIT) return;

    memset(&dv, 0, sizeof dv);
    dv.active = true;
    dv.begin = *b;
    dv.reply.report.session = b->session;
    dv.budget = DRIVE_TARGET_VALID_MS;
    dv_configure(&b->config, b->surface);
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

/* Reversals and starting a previously idle axis require a zero-output
 * interval. A single-axis zero can drop just that channel immediately. */
static void dv_set(const drive_rx_set_t *s, uint32_t now)
{
    const char *fault = air48_guard(&now, false);
    if (fault) { air48_trip(fault); return; }
    uint32_t left = drive_remaining_ms(dv.budget, now - dry44.stamp);
    drive_set_check_t check = drive_check_received_set(&dv.begin, &dv.ack, left, s,
        (uint64_t)(now - dv.ack_ms) + 2U);
    if (check.action == DRIVE_SET_EXPIRED) { air48_trip("target_expired"); return; }
    if (check.action != DRIVE_SET_ACCEPT || (dry44.pending && dv.queued_ack)) return;
    /* An unsent E may yield to A. Its applied number survives in the new A. */
    dry44.pending = 0;
    dv.budget = check.remaining_ms;
    dry44.stamp = s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    s_last_seq = s->tx;
    dv.target = s->command.update.target;
    drive_feedback_t *r = &dv.reply.report;
    r->accepted_seq = s->command.update.target_seq;
    r->state = DRIVE_REPLY_ACCEPTED;
    int v[] = {dv.target.left_cps, dv.target.right_cps};
    bool zero = !v[0] && !v[1];
    bool change = zero;
    for (unsigned i=0; i<2; ++i)
        if (v[i] && dv_sign(v[i]) != trk.plan.sign[i]) change = true;
    if (change && !dv.changing) {
        motor_output_stop_all();
        air48.on = air48.off = 0;
        dv.changing = true;
        dv_reset_still(now);
        memset(&g179, 0, sizeof g179);
        trk.tracking = false;
        trk.integral[0] = trk.integral[1] = 0;
        if (air48.phase != A48_ARM) air48.phase = A48_ZERO;
    }
    if (zero) {
        r->applied_seq = r->accepted_seq;
        r->state = dv.quiet >= 2U ? DRIVE_REPLY_STOPPED : DRIVE_REPLY_OUTPUT_OFF;
    } else if (!dv.changing) {
        for (unsigned i=0; i<2; ++i) {
            trk.plan.goal[i] = trk_abs(v[i]);
            if (v[i] || !trk.plan.sign[i]) continue;
            trk.plan.sign[i] = 0;
            trk.integral[i] = 0;
            if (air48.phase == A48_RUN) {
                /* Discard an uncommitted pair. Drop this channel at the next
                 * guarded write without changing the other channel's DIR. */
                if (!g179.pending) {
                    g179.pending = true;
                    g179.pending_ms = now;
                }
                g179.axis[i].next = 0;
                g179.axis[1U-i].next = g179.axis[1U-i].applied;
                dv.selected = 0;
            }
        }
    }
    dv_ack(s->tx, s->crc);
}

/* Only select a target with a current arm-tagged sample. Reset the position
 * origin after coast, before asking the existing writer to settle the pins. */
static void dv_ready(uint32_t now)
{
    if (!dv.active || !dv.changing || dv.quiet < 2U ||
        (!dv.target.left_cps && !dv.target.right_cps) ||
        !s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) return;
    int v[] = {dv.target.left_cps, dv.target.right_cps};
    for (unsigned i=0; i<2; ++i) {
        trk.plan.sign[i] = dv_sign(v[i]);
        trk.plan.goal[i] = trk_abs(v[i]);
        dry44.id.tag[6+i] = v[i] < 0 ? 'R' : 'F';
    }
    if (trk_write(0,0) != HAL_OK || !air48_pwm(0,0)) { air48_trip("dv_zero"); return; }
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
    dv.reply.report.applied_seq = seq;
    dv_event(seq == dv.reply.report.accepted_seq ? DRIVE_REPLY_APPLIED : DRIVE_REPLY_ACCEPTED);
}

static void dv_line(const char *line, size_t len)
{
    if (len + 1U >= LINK44_SIZE) return;
    char wire[LINK44_SIZE];
    memcpy(wire,line,len);
    wire[len++] = '\n';
    uint32_t now = HAL_GetTick();
    if (!dv.active) {
        drive_rx_begin_t b;
        if (drive_decode_begin(wire,len,&b)) dv_open(&b,now);
        return;
    }
    drive_rx_end_t end;
    if (drive_decode_end(wire,len,&end) &&
        drive_session_matches(&dv.begin.session,&end.request.session) &&
        end.tx > s_last_seq && end.tx - dv.begin.base < LINK44_COUNT) {
        s_last_seq = end.tx;
        dv.reply.report.end_reason = end.request.reason;
        air48_trip("dv_end");
        dv_ack(end.tx,end.crc);
        return;
    }
    drive_rx_set_t s;
    if (drive_decode_set(wire,len,&s)) dv_set(&s,now);
}
