/* Parse a candidate using the frame bound and decimal reader in wifi_link_main.c.
 * Only the owner code can accept a request or renew a lease. */
#include "../../../shared/link44.h"
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE, PV_LINK } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
#if TMR_MANUAL_ENABLED && !TMR_TRACK183_ENABLED
    uint32_t pct;
#endif
#if TMR_TRACK183_ENABLED
    bool dv1, has_age;
    uint64_t ws_rx_ms;  /* Local observation only. Never used to renew a target. */
    int16_t cps[2];
    uint32_t age_ms;
#endif
    dp_plan_t plan;
} pv_message_t;

static bool take_literal(const char **cursor, const char *literal)
{
    const size_t length = strlen(literal);
    if (strncmp(*cursor, literal, length)) return false;
    *cursor += length;
    return true;
}

static bool take_u32_field(const char **cursor, const char *name, uint32_t *value)
{
    if (!take_literal(cursor, name)) return false;
    /* Canonical decimal fields have no leading zeroes. */
    if (**cursor == '0' && (*cursor)[1] >= '0' && (*cursor)[1] <= '9') return false;
    return wifi_command_parse_u32(cursor, value);
}

#if !TMR_AXIS_CONTROL_ENABLED
static bool parse_ground_selection(const char **cursor, dp_plan_t *plan)
{
    uint32_t goal_cps, seconds, limit;
    char turn = 0;
    if (take_literal(cursor, ",d=A")) turn = 'A';
    else if (take_literal(cursor, ",d=D")) turn = 'D';
    else if (!take_literal(cursor, ",d=F")) return false;

    uint32_t start, right;
    const char *label = turn == 'A' ? "PI_LEFT_START" : turn == 'D' ? "PI_RIGHT_START" : BENCH_PI_LABEL;
    if (!take_u32_field(cursor, ",cps=", &goal_cps) || goal_cps > INT32_MAX ||
        !take_u32_field(cursor, ",sec=", &seconds) ||
        !take_u32_field(cursor, ",limit=", &limit) ||
        !take_u32_field(cursor, ",start=", &start)) return false;
    if (turn == 'A' && **cursor == '/') {
        if (start != GROUND_LIFTED_LEFT_PM ||
            !take_u32_field(cursor, "/", &right) || right != GROUND_LIFTED_RIGHT_PM) return false;
        turn = GROUND_LIFTED_LEFT;
        label = "PI_AIR_LEFT";
    } else if (!turn && start != GROUND_STRAIGHT_START_PM) return false;
    if (!take_literal(cursor, ",ctl=") || !take_literal(cursor, label)) return false;

    const ground_profile_t profile = {
        .cps = (int)goal_cps, .seconds = seconds, .limit = limit, .turn = turn,
        .start_pm = (turn == 'A' || turn == 'D') ? start : 0U
    };
    if (!ground_valid(profile)) return false;
    const uint16_t level = ground_level_pm(profile);
    *plan = (dp_plan_t){
        .mode = DP_DOWN, .target = DP_BOTH, .direction = 1,
        .low = level, .high = level, .step = 1, .ctl = SPEED_MODE_PI,
        .ground = profile
    };
    return bench_plan_valid(*plan);
}

#endif
static bool parse_bench_ws_message(const uint8_t *data, size_t length, pv_message_t *out)
{
    if (!data || !out || !length || length > WIFI_COMMAND_MAX_FRAME_SIZE) return false;
    for (size_t i = 0; i < length; ++i) {
        if (data[i] < 0x21 || data[i] > 0x7e) return false;
    }
    char text[WIFI_COMMAND_MAX_FRAME_SIZE + 1];
    memcpy(text, data, length);
    text[length] = '\0';

    const char *cursor = text;
    pv_message_t msg = {0};
    const bool air = take_literal(&cursor, "BV,AIR");
    if (air || take_literal(&cursor, "BV,GROUND")) msg.op = PV_SELECT;
#if TMR_TRACK183_ENABLED
    else if (take_literal(&cursor, "BV,DV1_RUN")) { msg.dv1=true; msg.op=PV_LINK; }
    else if (take_literal(&cursor, "BV,DV1_SET")) { msg.dv1=true; msg.op=PV_HOLD; }
#endif
    else if (take_literal(&cursor, TMR_SELECT)) msg.op = PV_LINK;
    else if (take_literal(&cursor, TMR_HOLD)) msg.op = PV_HOLD;
    else if (take_literal(&cursor, "BV,RELEASE")) msg.op = PV_RELEASE;
    else return false;

    if (!take_u32_field(&cursor, ",b=", &msg.boot) ||
        !take_u32_field(&cursor, ",s=", &msg.session) ||
        !take_u32_field(&cursor, ",q=", &msg.request) || !msg.request || !msg.session) return false;
    /* RELEASE identifies the active selection and never needs a fresh ticket. */
    if (msg.op != PV_RELEASE &&
        (!take_u32_field(&cursor, ",k=", &msg.ticket) || !msg.ticket)) return false;
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
#if TMR_TRACK183_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor,",v=") ||
            !trk_decode(cursor,strlen(cursor),&msg.plan.track)) return false;
        if (!trk_start_valid(&msg.plan.track)) return false;
        trk_tag(&msg.plan.track,msg.plan.air.tag);
        msg.plan.target = !msg.plan.track.sign[0] ? DP_RIGHT :
                          !msg.plan.track.sign[1] ? DP_LEFT : DP_BOTH;
        cursor+=TRK_LEN;
#elif TMR_AXIS_CONTROL_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor, ",p=") || !link44_tag(cursor)) return false;
        msg.plan.target = TMR_AIR182_ENABLED ? DP_RIGHT : DP_BOTH;
        memcpy(msg.plan.air.tag, TMR_AXIS_TAG, sizeof TMR_AXIS_TAG);
        cursor += sizeof TMR_AXIS_TAG - 1U;
#else
        if (air || msg.op == PV_LINK) {
            if (msg.op == PV_LINK && (strncmp(cursor, ",p=", 3) || !link44_tag(cursor + 3)))
                return false;
            motor_bench_t p;
            if (!take_literal(&cursor,",p=") || strlen(cursor)!=MOTOR_BENCH_TAG_LEN ||
                !motor_bench_decode(cursor,&p)) return false;
            const int first = motor_bench_level(p,1);
            const uint16_t level = (uint16_t)(first < 0 ? -first : first);
            msg.plan = (dp_plan_t){.mode=DP_DOWN, .target=(dp_target_t)p.side,
                .direction=first<0 ? -1 : 1, .low=level, .high=level, .step=1, .air=p};
            if (!bench_plan_valid(msg.plan)) return false;
            cursor += MOTOR_BENCH_TAG_LEN;
        } else if (!parse_ground_selection(&cursor, &msg.plan)) return false;
#endif
    } else if (!take_u32_field(&cursor, ",sel=", &msg.selection) || !msg.selection) {
        return false;
    }
#if TMR_TRACK183_ENABLED
    if (msg.dv1 && msg.op == PV_HOLD) {
        for (unsigned i=0; i<2; ++i) {
            if (!take_literal(&cursor, i ? ",r=" : ",l=")) return false;
            bool negative = take_literal(&cursor, "-");
            uint32_t magnitude;
            if (!take_u32_field(&cursor, "", &magnitude) || magnitude > 8000U ||
                (negative && !magnitude)) return false;
            msg.cps[i] = negative ? -(int)magnitude : (int)magnitude;
        }
        msg.has_age = *cursor != 0;
        if (msg.has_age && (!take_u32_field(&cursor,",age=",&msg.age_ms) || msg.age_ms >= 200U))
            return false;
    } else if (msg.op == PV_HOLD) {
        if (!take_literal(&cursor,",v=") ||
            !trk_decode(cursor,strlen(cursor),&msg.plan.track)) return false;
        cursor+=TRK_LEN;
    }
#elif TMR_MANUAL_ENABLED
    if (msg.op == PV_HOLD && (!take_u32_field(&cursor, ",pct=", &msg.pct) ||
        msg.pct < G181_MIN || msg.pct > G181_MAX)) return false;
#endif
    if (*cursor) return false;
    *out = msg;
    return true;
}
