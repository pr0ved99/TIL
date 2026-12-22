#ifndef TMR_K1_VOLTAGE_H
#define TMR_K1_VOLTAGE_H

#include <stdbool.h>
#include <stdint.h>

/* Shared by the ADC bench and the inhibited sensor link. */
enum { K1_BLOCK_TIMEOUT_MS = 300U };

/* Observation only. No relay, arming or drive decisions. */
typedef enum {
    K1_PENDING, K1_BOTH_LOW, K1_J7_ONLY, K1_BOTH_HIGH,
    K1_UNRESOLVED, K1_REVIEW, K1_OUT_OF_RANGE, K1_INVALID, K1_STALE
} k1_voltage_state_t;

typedef struct {
    uint32_t seq, board_ms;
    uint32_t pa4_x100, pb0_x100, vrefint_x100;
} k1_voltage_block_t;

typedef struct {
    uint32_t seq, board_ms;
    uint32_t vdda_uv, j7_uv, j8_uv; /* UINT32_MAX if unavailable */
    k1_voltage_state_t state;
    const char *reason;
} k1_voltage_report_t;

typedef struct {
    k1_voltage_report_t last;
    k1_voltage_state_t candidate;
    bool have_time, have_block;
} k1_voltage_monitor_t;

const char *k1_voltage_state_name(k1_voltage_state_t state);
k1_voltage_report_t k1_voltage_begin(k1_voltage_monitor_t *monitor, uint32_t ms);
k1_voltage_report_t k1_voltage_update(k1_voltage_monitor_t *monitor,
                                      const k1_voltage_block_t *block, uint16_t cal);
k1_voltage_report_t k1_voltage_fault(k1_voltage_monitor_t *monitor,
                                     uint32_t seq, uint32_t ms, const char *reason);

#endif