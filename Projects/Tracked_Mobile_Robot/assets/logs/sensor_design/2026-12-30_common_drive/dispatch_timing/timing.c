/* Host-only replay. stdin contains the two directions of a recorded DV1 session. */
#include <assert.h>
#include "drive_begin_rx.h"
#include "drive_next_set.h"
#include "drive_set_timing.h"

typedef struct {
    drive_feedback_history_t history;
    drive_rx_set_t set;
    uint32_t dispatch, issued;
} step_t;

static size_t line(char *s)
{
    assert(fgets(s, LINK44_SIZE, stdin));
    return strlen(s);
}

static drive_rx_set_t format(const drive_begin_t *begin, const step_t *s,
                             unsigned now, unsigned issued, const char *original)
{
    char buf[LINK44_SIZE];
    drive_timed_target_t t = s->set.command;
    t.remaining_ms = DRIVE_TARGET_VALID_MS;
    int n = drive_format_next_set(buf, sizeof buf, begin, &s->history, &t,
                                  now - issued + 2U, now, 2U);
    assert(n > 0);
    if (original) assert(!strcmp(buf, original));
    drive_rx_set_t out;
    assert(drive_decode_set(buf, n, &out));
    return out;
}

int main(void)
{
    char wire[LINK44_SIZE];
    drive_rx_begin_t open;
    assert(drive_decode_begin(wire, line(wire), &open));
    const drive_begin_t *b = &open.begin;
    unsigned n;
    assert(scanf("%u\n", &n)==1 && (n==3 || n==5));
    step_t steps[6] = {0};
    drive_feedback_history_t h = {.pending = {b->base, open.crc}};
    unsigned checked = 0;
    for (unsigned i=1; i<=n; ++i) {
        step_t *s = &steps[i];
        char ack[LINK44_SIZE];
        size_t len = line(ack);
        assert(drive_decode_set(wire, line(wire), &s->set));
        unsigned lo, hi, status, ack_log;
        assert(scanf("%u %u %u %u\n",&lo,&hi,&status,&ack_log)==4);
        assert(lo<=hi && hi-lo<20U);
        for (unsigned tick=lo; tick<=hi; ++tick) {
            unsigned received = tick - s->set.hold_ms - 2U;
            unsigned issued = tick - (DRIVE_TARGET_VALID_MS - s->set.command.remaining_ms - 2U);
            assert(received<=ack_log && issued>=status);
            s->history = h;
            assert(drive_receive_feedback(b,&s->history,ack,len,received)==DRIVE_MATCH_ACK);
            s->dispatch=tick;
            s->issued=issued;
            format(b,s,tick,issued,wire);
            ++checked;
        }
        h=s->history;
        h.pending=(drive_request_ref_t){s->set.tx,s->set.crc};
    }
    unsigned last, previous, accepted, end;
    assert(scanf("%u%u%u%u",&last,&previous,&accepted,&end)==4);
    assert(last==3 || last==4);
    const step_t *s=&steps[last];
    /* The previous target was live. Assume ACK formation in the acceptance tick. */
    drive_set_check_t a=drive_check_received_set(b,&s->history.last,1U,&s->set,
                                                accepted-previous+2U);
    assert(a.action==DRIVE_SET_ACCEPT);
    printf("ACK in same tick: deadline %u, end %u ms.\n", accepted+a.remaining_ms,end);
    assert(end-accepted-a.remaining_ms == (last==3 ? 1U : 0U));
    if (last==3) {
        /* A one-tick delay in forming ACK2 also explains the first trace. */
        drive_set_check_t later=drive_check_received_set(b,&s->history.last,1U,&s->set,
                                                        accepted-previous+1U);
        assert(later.action==DRIVE_SET_ACCEPT && accepted+later.remaining_ms==end);
    }
    printf("%u SETs, %u byte-exact reconstructions. STM SET%u: %u + %u = %u ms.\n",
           n,checked,last,accepted,a.remaining_ms,accepted+a.remaining_ms);
    if (last!=4) return 0;

    const step_t *next=&steps[5];
    unsigned ws;
    assert(scanf("%u",&ws)==1);
    assert(next->dispatch-ws==17 && a.remaining_ms==83);
    /* Sensitivity only: change dispatch and the forward delay relative to SET4.
       No assumption that the two board clocks have the same origin. */
    for (unsigned wait=0; wait<=17; ++wait) {
        drive_rx_set_t set=format(b,next,ws+wait,next->issued,NULL);
        for (int variation=-20; variation<=20; ++variation) {
            int dt=(int)(ws+wait-s->dispatch)+variation;
            assert(dt>0);
            unsigned left=drive_remaining_ms(a.remaining_ms,(unsigned)dt);
            drive_set_check_t c=drive_check_received_set(b,&next->history.last,left,
                                                        &set,(unsigned)dt+2U);
            assert(c.action==(dt<83 ? DRIVE_SET_ACCEPT : DRIVE_SET_EXPIRED));
            if (!variation && (wait==0 || wait==1 || wait==17))
                printf("model only: wait %u ms, STM gap %d ms, %s\n",wait,dt,
                       c.action==DRIVE_SET_ACCEPT ? "accept" : "expired");
        }
    }
    puts("738 dispatch/forward-delay cases checked");
}
