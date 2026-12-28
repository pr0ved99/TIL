#ifndef UART_MVP_PROTOCOL_H
#define UART_MVP_PROTOCOL_H

#include "main.h"
#include <stdbool.h>
#include <stdint.h>

#ifndef TMR_ADC_CAPTURE88_ENABLED
#define TMR_ADC_CAPTURE88_ENABLED 0
#endif

#if TMR_K1_RUNTIME_ENABLED
#include "k1_voltage.h"
#if TMR_ADC_CAPTURE88_ENABLED
typedef struct {
    int64_t left, right;
    uint32_t stm, esp, round, errors;
} capture88_context_t;
bool uart_mvp_capture88_context(capture88_context_t *ctx);
#endif
void uart_mvp_note_boot(uint32_t tag);
#if TMR_TRACK183_ENABLED
void uart_mvp_queue_track_adc(uint32_t seq, uint32_t ms, uint32_t left, uint32_t right,
                              uint32_t ref, unsigned cal, uint32_t temp_l, uint32_t temp_r,
                              uint32_t lag, bool channels_ok);
#endif
void uart_mvp_queue_k1(const k1_voltage_report_t *sample);
int uart_mvp_format_k1(char *out, unsigned size, const k1_voltage_report_t *sample);
int uart_mvp_format_diag(char *out, unsigned size, uint32_t now);
#endif
void uart_mvp_init(UART_HandleTypeDef *huart);
void uart_mvp_start_rx(void);
void uart_mvp_on_rx_complete(UART_HandleTypeDef *huart);
void uart_mvp_on_uart_error(UART_HandleTypeDef *huart);
void uart_mvp_on_tx_complete(UART_HandleTypeDef *huart);
#if TMR_GYRO_STREAM_ENABLED
void uart_mvp_queue_gyro(const char *line, uint16_t length, uint32_t rx_ms);
#endif
#if TMR_DUTY_BENCH_ENABLED
void uart_mvp_speed_snapshot(uint32_t sample, uint32_t tim3, uint32_t tim5);
#if TMR_LINK_DIAGNOSTICS_ENABLED
uint16_t uart_mvp_take_rx_trace(char *line, uint16_t capacity);
#endif
#endif
void uart_mvp_set_encoder_sample(
    int32_t left_cps,
    int32_t right_cps,
    int64_t left_count,
    int64_t right_count,
    uint32_t sample_ms,
    bool valid
);
void uart_mvp_process(void);

#endif // UART_MVP_PROTOCOL_H