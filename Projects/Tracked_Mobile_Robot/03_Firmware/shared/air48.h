#ifndef TMR_AIR48_H
#define TMR_AIR48_H

/* Explicit build option. No browser, UART command or persisted setting can enable it. */
#ifndef TMR_AIR48_ENABLED
#define TMR_AIR48_ENABLED 0
#endif
#if TMR_AIR48_ENABLED != 0 && TMR_AIR48_ENABLED != 1
#error "Invalid AS1 build selection"
#endif

#if TMR_AIR48_ENABLED
#define TMR_PAIR_NAME "AIR048"
#define TMR_EXCHANGE "AS1"
#define TMR_SELECT "BV,AS1_W"
#define TMR_HOLD "BV,AS1_HOLD"
#define TMR_PAIR_DRIVE "true"
#else
#define TMR_PAIR_NAME "SENSOR"
#define TMR_EXCHANGE "DS1"
#define TMR_SELECT "BV,LINK"
#define TMR_HOLD "BV,HOLD"
#define TMR_PAIR_DRIVE "false"
#endif

#include <stdbool.h>
#include <stdint.h>
static inline bool air48_voltage(uint32_t a, uint32_t b)
{
    return a >= 10000000U && a <= 16000000U && b >= 10000000U && b <= 16000000U &&
        (a > b ? a - b : b - a) <= 100000U;
}
#endif
