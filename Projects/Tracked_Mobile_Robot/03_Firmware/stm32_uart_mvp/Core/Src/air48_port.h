#ifndef TMR_AIR48_PORT_H
#define TMR_AIR48_PORT_H
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    uint32_t published, completed, remaining;
} air48_adc_t;
air48_adc_t air48_adc_snapshot(void);
const char *air48_capture(uint32_t seq, uint32_t *usb_errors);
bool air48_pwm(unsigned left, unsigned right);
void air48_encoder_time(uint32_t ms, uint32_t left_ms, uint32_t right_ms);
int air48_log(char *dst, unsigned size);
void air48_preempt(void);
void drive_abort(const char *reason);
#endif
