#include "duty_trial.h"
#include <stddef.h>

/* 공중 시험 시간 기준(ms). 명령 만료와 비상정지는 별도로 확인한다. */
enum {
    SAMPLE_MS = 20, POLL_MS = 20, COMMAND_MS = 300,
    REST_MS = 400, REST_LIMIT_MS = 2000, WINDOW_MS = 100,
    START_LIMIT_MS = 500, STEP_MS = 1000, FORWARD12_MS = 5000, DUTY_FULL = 1000
};

static void fail(duty_trial_t *t, duty_reason_t reason, unsigned sides)
{
    t->request = 0;
    if (t->phase == DUTY_DONE || t->phase == DUTY_ABORT) return;
    t->reason = reason;
    t->fault_sides = sides;
    t->phase = DUTY_ABORT;
}

void duty_trial_cancel(duty_trial_t *t)
{
    if (t != NULL) fail(t, DUTY_PERMISSION, 0);
}

static bool allowed(duty_trial_t *t, const duty_input_t *in, uint32_t now)
{
    if (in == NULL || !in->permitted || in->arm_seq != t->arm_seq)
        fail(t, DUTY_PERMISSION, 0);
    /* 만료 직후 들어온 새 명령으로 끊긴 구간을 덮지 않는다. */
    else if (now - in->last_cmd_ms >= COMMAND_MS ||
             in->last_cmd_ms - t->prev.last_cmd_ms >= COMMAND_MS)
        fail(t, DUTY_TIMEOUT, 0);
    else if (!in->valid || now - in->sample_ms > SAMPLE_MS)
        fail(t, DUTY_SAMPLE, 0);
    else if (in->applied[0] != duty_output(t->plan.target, 0, t->request) ||
             in->applied[1] != duty_output(t->plan.target, 1, t->request))
        fail(t, DUTY_OUTPUT, 0);
    return t->phase != DUTY_ABORT;
}

static bool same_counts(const duty_input_t *a, const duty_input_t *b)
{
    return a->count[0] == b->count[0] && a->count[1] == b->count[1];
}

static bool descending(duty_mode_t mode)
{
    return mode == DUTY_DOWN || mode == DUTY_RESTART_DOWN;
}

bool duty_trial_begin(duty_trial_t *t, const duty_plan_t *p, uint16_t limit,
                      const duty_input_t *in, uint32_t now)
{
    if (t == NULL) return false;
    if (t->phase != DUTY_IDLE || p == NULL || in == NULL ||
        (p->mode != DUTY_UP && p->mode != DUTY_DOWN && p->mode != DUTY_RESTART &&
         p->mode != DUTY_RESTART_DOWN && !duty_seeking(p->mode)) ||
        (duty_seeking(p->mode) && (p->target == DUTY_BOTH || p->direction != -1 ||
         p->low != 40U || p->high != 100U || p->step != 1U)) ||
        (unsigned)p->target > DUTY_RIGHT ||
        (p->direction != 1 && p->direction != -1) ||
        p->low == 0 || p->low > p->high || p->high > limit || limit > DUTY_FULL ||
        p->step == 0 || p->step > DUTY_FULL || (p->high - p->low) % p->step != 0) {
        fail(t, DUTY_PLAN, 0);
        return false;
    }
    *t = (duty_trial_t){
        .phase = DUTY_REST, .plan = *p, .limit = limit,
        .level = descending(p->mode) ? p->high : p->low,
        .arm_seq = in->arm_seq, .poll_ms = now, .phase_ms = now,
        .still_ms = now, .prev = *in
    };
    if (!allowed(t, in, now)) return false;
    if (in->cps[0] || in->cps[1]) fail(t, DUTY_NOT_STILL, 0);
    return t->phase == DUTY_REST;
}

/* 5 ms마다 같은 CPS를 읽어도 100 ms마다 한 번만 판단한다.
 * 두 번 연속으로 방향과 이동을 확인한 뒤에만 회전 중으로 인정한다. */
static duty_reason_t observe(duty_side_t *s, int dir, int64_t count, int32_t cps,
                             uint32_t elapsed)
{
    bool same = count == s->baseline;
    bool forward = dir > 0 ? count > s->baseline && cps > 0
                           : count < s->baseline && cps < 0;
    s->baseline = count;
    s->good = forward ? s->good + 1U : 0U;
    if (s->good >= 2U) s->rolling = true;
    if (!s->rolling) return elapsed >= START_LIMIT_MS ? DUTY_NO_START : DUTY_OK;

    s->quiet = same && cps == 0 ? s->quiet + 1U : 0U;
    s->missing = forward ? 0U : s->missing + 1U;
    if (s->quiet >= 3U) return DUTY_STOPPED;
    /* CPS만 남거나 카운트만 변해도 계속 구동하지 않는다. */
    return s->missing >= 4U ? DUTY_UNCONFIRMED : DUTY_OK;
}

static void start_level(duty_trial_t *t, uint32_t now)
{
    if (t->level == 0 || t->level > t->limit || t->limit > DUTY_FULL) {
        fail(t, DUTY_PLAN, 0);
        return;
    }
    t->motion_seen = false;
    if (t->phase == DUTY_REST) {
        for (unsigned i = 0; i < 2; ++i)
            t->side[i] = (duty_side_t){.baseline = t->prev.count[i]};
        t->window_ms = now;
    }
    /* 연속 증감에서는 감시 이력을 유지한다. */
    t->phase = DUTY_RUN;
    t->phase_ms = now;
    t->request = (int16_t)(t->plan.direction * t->level);
}

static void finish_level(duty_trial_t *t, uint32_t now)
{
    bool down = descending(t->plan.mode);
    t->final_rest = t->level == (down ? t->plan.low : t->plan.high);
    if (!t->final_rest) {
        t->level = (uint16_t)(down ? t->level - t->plan.step : t->level + t->plan.step);
        if (t->plan.mode != DUTY_RESTART && t->plan.mode != DUTY_RESTART_DOWN &&
            t->plan.mode != DUTY_SEEK_STEP) {
            start_level(t, now);
            return;
        }
    }
    t->request = 0;
    t->phase = DUTY_REST;
    t->phase_ms = t->still_ms = now;
}

int16_t duty_trial_update(duty_trial_t *t, const duty_input_t *in, uint32_t now)
{
    if (t == NULL || (t->phase != DUTY_RUN && t->phase != DUTY_REST)) return 0;
    if (!allowed(t, in, now)) return 0;
    if (now - t->poll_ms > POLL_MS) {
        fail(t, DUTY_POLL_GAP, 0);
        return 0;
    }
    t->prev.last_cmd_ms = in->last_cmd_ms;
    t->poll_ms = now;
    uint32_t age = now - t->phase_ms;
    if (t->phase == DUTY_REST && age >= REST_LIMIT_MS) {
        fail(t, DUTY_NOT_STILL, 0);
        return 0;
    }
    uint32_t dt = in->sample_ms - t->prev.sample_ms;
    bool same = same_counts(in, &t->prev);
    if (dt > SAMPLE_MS || (dt == 0 && (!same || in->cps[0] != t->prev.cps[0] ||
                                               in->cps[1] != t->prev.cps[1]))) {
        fail(t, DUTY_SAMPLE, 0);
        return 0;
    }
    /* 반대편은 구동하지 않는다. 준비, 구동, 정지 대기 중 한 카운트라도
     * 바뀌면 출발 실패와 구분해 즉시 양쪽 출력을 해제한다. */
    for (unsigned i = 0; i < 2; ++i) {
        if (!duty_selected(t->plan.target, i) &&
            (in->count[i] != t->prev.count[i] || in->cps[i] != 0)) {
            fail(t, DUTY_IDLE_MOVED, 1U << i);
            return 0;
        }
    }
    if (dt == 0) return t->request; /* 중복 표본으로 진행하지 않는다. */
    if (t->phase == DUTY_REST) {
        t->prev = *in;
        if (!same || in->cps[0] || in->cps[1]) {
            /* 최초 준비 중 이동은 중단. 출력 해제 직후의 관성만 기다린다. */
            if (!t->final_rest && t->level ==
                (descending(t->plan.mode) ? t->plan.high : t->plan.low)) {
                fail(t, DUTY_NOT_STILL, 0);
                return 0;
            }
            t->still_ms = now;
        }
        if (now - t->still_ms >= REST_MS) {
            if (t->final_rest) t->phase = DUTY_DONE;
            else start_level(t, now);
        }
        return t->request;
    }

    const bool seek = duty_seeking(t->plan.mode);
    int dir = t->plan.direction;
    unsigned bad = 0;
    for (unsigned i = 0; i < 2; ++i) {
        int64_t prev = t->prev.count[i];
        if (dir > 0 ? in->count[i] < prev || in->cps[i] < 0
                    : in->count[i] > prev || in->cps[i] > 0) bad |= 1U << i;
    }
    if (bad) {
        fail(t, DUTY_REVERSE, bad);
        return 0;
    }
    if (!same || in->cps[0] || in->cps[1]) t->motion_seen = true;
    t->prev = *in;
    if (now - t->window_ms >= WINDOW_MS) {
        t->window_ms = now;
        duty_reason_t cause = DUTY_OK;
        for (unsigned i = 0; i < 2; ++i) {
            if (!duty_selected(t->plan.target, i)) continue;
            duty_reason_t why = observe(&t->side[i], dir, in->count[i], in->cps[i], age);
            /* 탐색에서는 출발 전 500 ms 판정만 보류한다. 회전 중 멎음은 즉시 중단한다. */
            if (seek && why == DUTY_NO_START) continue;
            if (why != DUTY_OK) {
                if (cause == DUTY_OK) cause = why;
                bad |= 1U << i;
            }
        }
        if (bad) {
            fail(t, cause, bad);
            return 0;
        }
    }
    /* F5 runs one continuous step. KEEP never resets the first PWM timestamp. */
    if (age >= (t->forward12_5s ? FORWARD12_MS : STEP_MS)) {
        for (unsigned i = 0; i < 2; ++i) {
            if (!duty_selected(t->plan.target, i)) continue;
            const duty_side_t *s = &t->side[i];
            if (s->rolling && !s->missing) continue;
            /* 온전한 1초간 유효한 정지 표본만 받은 경우가 미출발이다.
             * 카운트가 조금 튀거나 속도만 남은 경우는 불확실하므로 올리지 않는다. */
            if (seek && !s->rolling && !t->motion_seen && t->level >= 40U && t->level <= 100U) {
                unsigned bit = t->level - 40U;
                t->misses[bit / 32U] |= UINT32_C(1) << (bit % 32U);
            } else bad |= 1U << i;
        }
        if (bad) fail(t, DUTY_UNCONFIRMED, bad);
        else finish_level(t, now);
    }
    return t->request;
}
