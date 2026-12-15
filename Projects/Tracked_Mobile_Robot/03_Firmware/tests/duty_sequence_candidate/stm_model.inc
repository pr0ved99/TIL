/* Native PC only. This test model is never input to a board build.
 * The hardware-side state and TEL stay stopped. Only the local copy passed
 * to duty_trial_update sees a virtual encoder and its previous request. */
#if !defined(TMR_PC_SEQUENCE) || defined(__arm__) || defined(ESP_PLATFORM)
#error "PC test fixture only"
#endif

static unsigned point_number;
#include <stdlib.h>
static unsigned coast_ms;
#ifdef TMR_REST_PROOF
static bool quiet_sent, quiet_echoed;
static uint32_t quiet_since;

/* The existing parser handles plain KEEP. Only the exact pending echo can
 * qualify a rest, and it still goes through the normal KEEP checks. */
static bool quiet_echo(const char *line, size_t len, duty_msg_t *m)
{
    if (!quiet_sent || quiet_echoed || preview.trial.phase!=DUTY_REST ||
        preview.phase!=PREVIEW_WAIT_KEEP || preview.seq==UINT32_MAX) return false;
    char expected[96];
    int n=snprintf(expected,sizeof expected,
        "DUTY_KEEP,seq=%lu,arm=%lu,quiet=%u,since=%lu",
        (unsigned long)preview.seq+1UL,(unsigned long)preview.arm,point_number,
        (unsigned long)quiet_since);
    if (n<=0 || (size_t)n>=sizeof expected || (size_t)n!=len || memcmp(line,expected,len)) return false;
    *m=(duty_msg_t){.type=DUTY_MSG_KEEP,.seq=preview.seq+1U,.arm_seq=preview.arm};
    quiet_echoed=true;
    return true;
}
#endif

static void report_failure(const duty_trial_t *next, uint32_t now)
{
    printf("FAULT %u %u %u\n",now,(unsigned)next->reason,next->fault_sides);
    uart_sendf("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=%u,t_ms=%lu\n",
               (unsigned long)preview.arm,(unsigned long)preview.seq,
               (unsigned)next->reason,next->fault_sides,(unsigned long)now);
}

static int16_t model_update(duty_trial_t *t, const duty_input_t *board, uint32_t now)
{
    duty_input_t model = *board;
    for (unsigned i=0; i<2; ++i) {
        if (board->applied[i] || board->cps[i] || board->count[i]) {
            duty_trial_cancel(t);
            return 0;
        }
        const bool blocked=CASE("no_both") ||
            (i==1 && (CASE("no_right") || CASE("bad_abort") ||
                     (CASE("stall_right") && point_number>=2))) ||
            (!i && CASE("no_restart") && point_number>=3);
        const bool advancing=t->request && !blocked;
        int sign=advancing ? t->plan.direction : 0;
        if (CASE("reverse_left") && !i && point_number>=2) sign=-sign;
        model.applied[i]=t->request;
        model.count[i]=t->prev.count[i];
        model.cps[i]=t->prev.cps[i];
        if (board->sample_ms != t->prev.sample_ms) {
            model.count[i]+=sign;
            model.cps[i]=sign*200;
            /* Match only the observed pattern near 0.9 s, not an inferred
             * 5 ms trajectory. Counts stop first, CPS falls one window later. */
            const uint32_t age=now-t->phase_ms;
            if (CASE("tail_loss") && i==1 && point_number==1 && age>800U) {
                model.count[i]=t->prev.count[i];
                model.cps[i]=age<=900U ? t->plan.direction*20 : 0;
            }
            /* A synthetic tail after zero, independent of the stopped mock HAL.
             * Both stale CPS alone and count changes must reset still_ms. */
            if (point_number && t->phase==DUTY_REST &&
                !(i==0 && CASE("right_only")) &&
                !(i==1 && CASE("left_only")) &&
                (age<=coast_ms || (CASE("rebound") && age==coast_ms+250U))) {
                const int tail=CASE("rollback") ? -t->plan.direction : t->plan.direction;
                if (!CASE("cps_only")) model.count[i]+=tail;
                if (!CASE("count_only")) model.cps[i]=tail*10;
            }
        }
    }
#ifdef TMR_REST_PROOF
    /* Deny the transition before the unmodified trial can commit RUN or DONE.
     * A 2 s timeout is still diagnosed by the trial itself. */
    if (point_number && t->phase==DUTY_REST && now-t->phase_ms<2000U &&
        !quiet_echoed && now-t->still_ms>=400U) model.permitted=false;
#endif
    int16_t value=duty_trial_update(t,&model,now);
#ifdef TMR_REST_PROOF
    if (quiet_sent && t->phase==DUTY_REST && t->still_ms!=quiet_since) {
        /* The final KEEP schedule may already be closing. Do not restart. */
        duty_trial_cancel(t);
        return 0;
    }
#endif
    return value;
}

static void report_point(int16_t value, uint32_t now)
{
#ifdef TMR_REST_PROOF
    quiet_sent=quiet_echoed=false;
    printf("LOCAL %u %u %d\n",point_number+1U,now,(int)value);
#endif
    if (!value) {
        const char *tail=getenv("TMR_PC_COAST_MS");
        coast_ms=tail ? (unsigned)atoi(tail) : 0;
    }
    if (!point_number) preview_first_permille=value;
    ++point_number;
    uart_sendf("DUTY_POINT,arm=%lu,i=%u,value=%d,t_ms=%lu\n",
               (unsigned long)preview.arm,point_number,(int)value,(unsigned long)now);
}

static void preview_poll(void)
{
    if (preview.phase == PREVIEW_IDLE || preview.phase == PREVIEW_CLOSED) return;
    const uint32_t now=HAL_GetTick();
    if (!preview_live(now)) {
        preview_close();
        return;
    }
    if (preview.phase!=PREVIEW_WAIT_KEEP) return;
    duty_input_t in=preview_input(now);
    duty_trial_t next=preview.trial;
    const int16_t old=next.request;
    const int16_t value=model_update(&next,&in,now);
    if (next.phase==DUTY_ABORT) {
        report_failure(&next,now);
        preview.trial=next;
        preview_close();
        return;
    }
    /* An incomplete RX line may be a stop. Never advance into a new
     * nonzero level, or certify completion, before draining the line. */
    if (((value && value!=old) || next.phase==DUTY_DONE) &&
        (s_line_len || ring_buffer_available(&s_rx_rb))) return;
    preview.trial=next;
    if (value!=old) report_point(value,now);
#ifdef TMR_REST_PROOF
    /* Halfway through the quiet window. The trial still requires all 400 ms. */
    if (point_number && !quiet_sent && next.phase==DUTY_REST &&
        next.still_ms-next.phase_ms<1600U && now-next.still_ms>=200U && now==in.sample_ms) {
        quiet_sent=true;
        quiet_since=next.still_ms;
        uart_sendf("DUTY_QUIET,arm=%lu,i=%u,since=%lu,t_ms=%lu\n",
                   (unsigned long)preview.arm,point_number,(unsigned long)quiet_since,
                   (unsigned long)now);
    }
#endif
    if (next.phase==DUTY_DONE) {
        printf("DONE %u\n",now);
        preview_close();
        uart_sendf("DUTY_PREVIEW,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu\n",
                   (unsigned long)preview.arm,(unsigned long)preview.seq,
                   (int)preview_first_permille,(unsigned long)now);
    }
}
