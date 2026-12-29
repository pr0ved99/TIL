#ifndef TMR_DRIVE_SPEED_TARGET_H
#define TMR_DRIVE_SPEED_TARGET_H

#include <stdint.h>

/* Absolute targets in counts/s. Positive is forward, negative is reverse. */
typedef struct {
    int16_t left_cps;
    int16_t right_cps;
} drive_speed_target_t;

#endif
