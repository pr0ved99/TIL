/* Independent, strictly ordered check of each STM point on the PC bench.
 * One index per transition including stops. The final REST precedes RESULT. */
#if !defined(TMR_PC_SEQUENCE) || defined(ESP_PLATFORM) || defined(__arm__)
#error "PC test fixture only"
#endif

static unsigned count_levels(void)
{
    return 1U + (dp.plan.high-dp.plan.low)/dp.plan.step;
}

/* A malformed abort still stops the run, but cannot assign a motor fault. */
static void accept_abort(const char *line, uint32_t tick)
{
    uint32_t code, sides;
    char expected[112];
    if (dp.phase!=DP_KEEP1 || tick-dp.last_ack_tick>INT32_MAX ||
        !stm_parse_u32_field(line,"code=",&code) ||
        !stm_parse_u32_field(line,"sides=",&sides) ||
        !(((code==DUTY_PERMISSION || code==DUTY_NOT_STILL) && sides==0) ||
          ((code==DUTY_REVERSE || code==DUTY_NO_START || code==DUTY_STOPPED ||
            code==DUTY_UNCONFIRMED) && sides>=1 && sides<=3))) {
        dp_cancel("invalid_abort");
        return;
    }
    int n=snprintf(expected,sizeof expected,
        "DUTY_ABORT,arm=%" PRIu32 ",seq=%" PRIu32 ",code=%" PRIu32
        ",sides=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U,dp.base+3U+dp.keeps,code,sides,tick);
    if (n<=0 || (size_t)n>=sizeof expected || strcmp(line,expected)) {
        dp_cancel("invalid_abort");
        return;
    }
    dp.sides=sides;
    dp_cancel(code==DUTY_NOT_STILL ? "not_still" : code==DUTY_PERMISSION ? "model_guard" :
              code==DUTY_NO_START ? "no_start" : code==DUTY_STOPPED ? "stopped" :
              code==DUTY_REVERSE ? "reverse" : "motion_unknown");
}

static unsigned count_points(void)
{
    return dp.plan.mode==DP_RESTART ? 2U*count_levels() : count_levels()+1U;
}

static int expected_point(unsigned index)
{
    unsigned i=index-1U;
    if (dp.plan.mode==DP_RESTART) {
        if (i%2U) return 0;
        i/=2U;
    }
    if (i>=count_levels()) return 0;
    const int delta=(int)i*dp.plan.step;
    const int level=dp.plan.mode==DP_DOWN ? dp.plan.high-delta : dp.plan.low+delta;
    return dp.plan.direction*level;
}

static uint32_t point_interval(void)
{
    return dp.point_value==0 ? 400U : 1000U;
}

/* The first preparation has no prior output. Subsequent zeros are different:
 * even with PWM off, counts or CPS may still be changing. */
static uint32_t point_deadline(void)
{
#ifdef TMR_REST_PROOF
    if (dp.points && !dp.point_value) return 2000U;
#endif
    return point_interval();
}

static bool interval_ok(uint32_t tick)
{
    uint32_t origin=dp.points ? dp.point_tick : dp.start_tick;
#ifdef TMR_REST_PROOF
    if (dp.points && !dp.point_value) {
        if (!dp.quiet || tick-dp.point_tick>=2000U) return false;
        origin=dp.since;
    }
#endif
    const uint32_t gap=tick-origin;
    return gap>=point_interval() && gap<=point_interval()+20U;
}

#ifdef TMR_REST_PROOF
static void accept_quiet(const char *line, uint32_t tick)
{
    uint32_t since;
    char canonical[112];
    if (dp.phase!=DP_KEEP1 || !dp.points || dp.point_value || dp.quiet ||
        !stm_parse_u32_field(line,"since=",&since) ||
        since-dp.point_tick>=1600U || tick-since<200U || tick-since>220U ||
        tick-dp.last_ack_tick>INT32_MAX) {
        dp_cancel("invalid_quiet");
        return;
    }
    int n=snprintf(canonical,sizeof canonical,
        "DUTY_QUIET,arm=%" PRIu32 ",i=%" PRIu32 ",since=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U,dp.points,since,tick);
    if (n<=0 || (size_t)n>=sizeof canonical || strcmp(line,canonical)) {
        dp_cancel("invalid_quiet");
        return;
    }
    dp.quiet=true;
    dp.since=since;
    printf("QUIET %u %u %u\n",dp.points,since,tick);
}
#endif

static void accept_point(const char *line, uint32_t tick, uint64_t now)
{
    const unsigned index=dp.points+1;
    if (dp.phase!=DP_KEEP1 || index>count_points() || dp.failure) {
        dp_cancel("unexpected_point");
        return;
    }
    char expected[112];
    int value=expected_point(index);
    int n=snprintf(expected,sizeof expected,
        "DUTY_POINT,arm=%" PRIu32 ",i=%u,value=%d,t_ms=%" PRIu32,
        dp.base+1U,index,value,tick);
    if (n<=0 || (size_t)n>=sizeof expected || strcmp(line,expected) ||
        !interval_ok(tick) ||
        tick-dp.last_ack_tick>INT32_MAX) {
        dp_cancel("point_mismatch");
        return;
    }
    dp.points=index;
    dp.quiet=dp.echoed=false;
    dp.point_tick=tick;
    dp.point_value=value;
    dp.point_at=now;
    printf("POINT %u %" PRIu32 " %d\n",index,tick,value);
}

/* The final 400 ms at zero still needs a fresh KEEP. Wait until an ACK in
 * that window, then stop issuing KEEP before the terminal message. */
static void keep_due(uint64_t now)
{
    const uint32_t origin=dp.quiet ? dp.since : dp.point_tick;
    if (dp.points==count_points() &&
#ifdef TMR_REST_PROOF
        dp.quiet && dp.echoed &&
#endif
        dp.last_ack_tick-origin<=400U && dp.last_ack_tick-origin>=145U) {
        dp.phase=DP_RESULT;
        return;
    }
    uint64_t since=now-dp.sent_at;
    if (since>=220U || dp.keeps>=4090U) dp_cancel("keep_late");
}
