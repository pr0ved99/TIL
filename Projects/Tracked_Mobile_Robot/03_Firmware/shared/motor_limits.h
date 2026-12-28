#ifndef TMR_MOTOR_LIMITS_H
#define TMR_MOTOR_LIMITS_H

/* Absolute motor driver limit, shared with the pivot launch selector. */
#if defined(TMR_TRACK183_ENABLED) && TMR_TRACK183_ENABLED == 1
#define MOTOR_OUTPUT_MAX_DUTY_PERMILLE 900
#else
#define MOTOR_OUTPUT_MAX_DUTY_PERMILLE 200
#endif

#endif
