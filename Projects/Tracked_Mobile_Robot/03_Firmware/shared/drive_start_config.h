#ifndef TMR_DRIVE_START_CONFIG_H
#define TMR_DRIVE_START_CONFIG_H

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    DRIVE_MODE_PWM  = 'U',
    DRIVE_MODE_P    = 'P',
    DRIVE_MODE_PI   = 'I'
} drive_mode_t;

typedef struct {
    uint16_t launch_pm;
    uint16_t cap_pm;
    uint16_t kp_milli;
    uint16_t ki_milli;
    bool ff_auto;
    uint16_t ff_pm;
} drive_pi_axis_t;

typedef struct {
    drive_mode_t mode;
    drive_pi_axis_t left;
    drive_pi_axis_t right;
    uint16_t boost_ms;
    uint16_t time_limit_s;
    bool auto_i_limits;
    uint16_t i_minus_pm;
    uint16_t i_plus_pm;
} drive_start_config_t;

#endif
