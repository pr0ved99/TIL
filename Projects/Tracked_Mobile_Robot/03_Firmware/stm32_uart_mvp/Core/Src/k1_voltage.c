#include "k1_voltage.h"
#include <string.h>

/* C-16 ovservation thresholds in microvolts. */
enum {
    LOW_ENTER_UV = 50000, LOW_EXIT_UV = 60000,
    HIGH_ENTER_UV = 10000000, INPUT_MAX_UV = 16000000,
    MAX_PAIR_GAP_UV = 100000, MAX_STEP_UV = 100000,
    PERIOD_MS = 100
};

/* One spelling for USB change events and the live USART1 stream. */
const char *k1_voltage_state_name(k1_voltage_state_t state)
{
    static const char *const names[] = {
      [K1_PENDING] = "PENDING",
      [K1_BOTH_LOW] = "BOTH_LOW",
      [K1_J7_ONLY] = "J7_ONLY",
      [K1_BOTH_HIGH] = "BOTH_HIGH",
      [K1_UNRESOLVED] = "UNRESOLVED",
      [K1_REVIEW] = "REVIEW",
      [K1_OUT_OF_RANGE] = "OUT_OF_RANGE",
      [K1_INVALID] = "INVALID",
      [K1_STALE] = "STALE"
    };
    return (unsigned)state < sizeof names / sizeof names[0] ? names[state] : NULL;
}

/* Round to nearest, ties to even matching the six-place PC export. */
static uint64_t round_ratio(uint64_t n, uint32_t d)
{
    uint64_t q = n / d;
    uint32_t twice = 2U * (uint32_t)(n % d);
    return q + (twice > d || (twice == d && (q & 1U)));
}

static uint32_t input_uv(uint32_t counts, uint16_t cal, uint32_t ref)
{
    /* 3300000 iV times nominal divider gain 7.27208, with x100 cancelling. */
    return (uint32_t)round_ratio(33ULL * cal * 727208U *counts, 4095U * ref);
}

static uint32_t distance_uv(uint32_t a, uint32_t b)
{
    return a > b ? a - b : b - a;
}

static k1_voltage_report_t unavailable(uint32_t seq, uint32_t ms,
                                       k1_voltage_state_t state, const char *why)
{
    return (k1_voltage_report_t){
        .seq = seq, .board_ms = ms, .state = state, .reason = why,
        .vdda_uv = UINT32_MAX, .j7_uv = UINT32_MAX, .j8_uv = UINT32_MAX
    };
}

k1_voltage_report_t k1_voltage_begin(k1_voltage_monitor_t * m, uint32_t ms)
{
    *m = (k1_voltage_monitor_t){ .have_time = true };
    m->last = unavailable(0U, ms, K1_PENDING, "no_block");
    return m->last;
}

k1_voltage_report_t k1_voltage_fault(k1_voltage_monitor_t *m, uint32_t seq,
                                     uint32_t ms, const char *reason)
{
    /* The bench supplies a persistent reason string, including HAL errors. */
    *m = (k1_voltage_monitor_t){0};
    k1_voltage_state_t state = strcmp(reason, "block_timeout") == 0
                                ? K1_STALE : K1_INVALID;
    m->last = unavailable(seq, ms, state, reason);
    return m->last;
}

static k1_voltage_state_t classify(uint32_t up, uint32_t down,
                                   k1_voltage_state_t last, const char **reason)
{
    uint32_t both_low = last == K1_BOTH_LOW ? LOW_EXIT_UV : LOW_ENTER_UV;
    uint32_t down_low = last == K1_J7_ONLY ? LOW_EXIT_UV : LOW_ENTER_UV;
    if (up > INPUT_MAX_UV || down > INPUT_MAX_UV) {
        *reason = "input_range";
        return K1_OUT_OF_RANGE;
    }
    if (up <= both_low && down <= both_low) {
        *reason = "BOTH_LOW";
        return K1_BOTH_LOW;
    }
    if (up >= HIGH_ENTER_UV && down <= down_low) {
        *reason = "J7_ONLY";
        return K1_J7_ONLY;
    }
    if (up <= LOW_ENTER_UV && down >= HIGH_ENTER_UV) {
        *reason = "j8_only";
        return K1_REVIEW;
    }
    if (up >= HIGH_ENTER_UV && down >= HIGH_ENTER_UV) {
        if (distance_uv(up, down) > MAX_PAIR_GAP_UV) {
            *reason = "pair_gap";
            return K1_REVIEW;
        }
        *reason = "BOTH_HIGH";
        return K1_BOTH_HIGH;
    }
    *reason = "intermediate";
    return K1_UNRESOLVED;
}

static void observe(k1_voltage_monitor_t *m, k1_voltage_report_t *r)
{
    k1_voltage_state_t old = m->candidate;
    m->candidate = K1_PENDING;
    if (m->have_time) {
        uint32_t dt = r->board_ms - m->last.board_ms;
        if (dt >= K1_BLOCK_TIMEOUT_MS && dt < 0x80000000U) {
            r->state = K1_STALE;
            r->reason = "block_timeout";
            return;
        }
        if (dt >= 0x80000000U || (m->have_block &&
            (r->seq - m->last.seq != 1U || dt != PERIOD_MS))) {
            r->state = K1_INVALID;
            r->reason = "discontinuity";
            return;
        }
    }

    k1_voltage_state_t next = classify(r->j7_uv, r->j8_uv, m->last.state, &r->reason);
    if (next != K1_BOTH_LOW && next != K1_J7_ONLY && next != K1_BOTH_HIGH) {
        r->state = next;
        return;
    }
    m->candidate = next;
    r->state = K1_PENDING;
    if (old != next) {
        return;
    }
    if (distance_uv(r->j7_uv, m->last.j7_uv) > MAX_STEP_UV ||
        distance_uv(r->j8_uv, m->last.j8_uv) > MAX_STEP_UV) {
        r->reason = "voltage_step";
        return;
    }
    r->state = next;
    r->reason = "";
}

k1_voltage_report_t k1_voltage_update(k1_voltage_monitor_t *m,
                                      const k1_voltage_block_t *b, uint16_t cal)
{
    uint32_t ref = b->vrefint_x100;
    if (ref == 0U) {
        return k1_voltage_fault(m, b->seq, b->board_ms, "zero_vrefint");
    }
    if (cal == 0U || cal > 4095U || ref > 409500U ||
        b->pa4_x100 >409500U || b->pb0_x100 > 409500U) {
        return k1_voltage_fault(m, b->seq, b->board_ms, "adc_range");
    }
    uint64_t vdda = round_ratio(330000000ULL * cal, ref);
    if (vdda < 3200000U || vdda > 3400000U) {
        return k1_voltage_fault(m, b->seq, b->board_ms, "reference_range");
    }
    k1_voltage_report_t r = {
        .seq = b->seq, .board_ms = b->board_ms, .vdda_uv = (uint32_t)vdda,
        .j7_uv = input_uv(b->pa4_x100, cal, ref),
        .j8_uv = input_uv(b->pb0_x100, cal, ref)
    };
    observe(m, &r);
    m->have_time = true;
    m->have_block = true;
    m->last = r;
    return r;
}