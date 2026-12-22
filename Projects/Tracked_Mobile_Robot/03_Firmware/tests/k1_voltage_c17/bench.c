/* Test the ADC branch extracted from main.c. No target hardware or real I/O. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define TMR_ADC_BENCH_ENABLED 1
#define __ALIGNED(n)
#include "bench_data.inc"

static uint32_t tick;
static bool missed, fail_event;
static const uint16_t cal = 1508;
static bool timer_stopped, dma_stopped;

static void wait_for_block(void)
{
    tick += 100U;
    assert(tick <= 1300U);
    if (tick <= 1000U) {
        ++s_adc_dma_completed_blocks;
    } else if (missed) {
        s_adc_dma_completed_blocks += 2U;
    }
}

static void check_result(uint32_t seq)
{
    assert(s_k1_voltage.seq == seq && s_k1_voltage.board_ms == tick);
    assert(s_k1_voltage.vdda_uv == 3300000U);
    assert(s_k1_voltage.j7_uv > 12000000U && s_k1_voltage.j8_uv < 20000U);
    assert(s_k1_voltage.state == (seq == 1U ? K1_PENDING : K1_J7_ONLY));
}

#define HAL_OK 0
#define HAL_ADC_ERROR_NONE 0
#define RESET 0
#define HAL_GetTick() tick
#define HAL_ADC_Start_DMA(...) HAL_OK
#define HAL_TIM_Base_Start(...) HAL_OK
#define HAL_ADC_GetError(...) 0
#define __HAL_ADC_GET_FLAG(...) RESET
#define __WFI() wait_for_block()
#define imu_poll_gyro(...) NULL
#define imu_boot_save(...) ((void)0)
#define HAL_TIM_Encoder_Start(...) HAL_OK
#define __HAL_TIM_GET_COUNTER(...) 123U
static int transmit(const uint8_t *data, size_t len)
{
    if (fail_event && len >= 9 && !memcmp(data, "K1_STATE,", 9)) {
        fail_event = false;
        return 1;
    }
    return fwrite(data, 1, len, stdout) == len ? HAL_OK : 1;
}
#define HAL_UART_Transmit(h, data, len, timeout) transmit(data, len)
#define imu_boot_emit(seq) check_result(seq)
#define HAL_TIM_Base_Stop(...) (timer_stopped = true)
#define HAL_ADC_Stop_DMA(...) (dma_stopped = true)
#define Error_Handler() return

#include "bench_events.inc"

static void bench(void)
{
    bool gyro_stream_enabled = false;
    uint32_t gyro_last_report_ms = 0;
    char imu_line[80];
#include "bench_loop.inc"
    assert(0);
}

int main(int argc, char **argv)
{
    missed = argc > 1 && !strcmp(argv[1], "missed");
    bool uart_error = argc > 1 && !strcmp(argv[1], "uart_error");
    fail_event = uart_error;
    for (unsigned i = 0; i < ADC_BENCH_BUFFER_SAMPLES; i += ADC_BENCH_CHANNELS) {
        s_adc_dma_raw[i + ADC_SLOT_PA4] = 2150;
        s_adc_dma_raw[i + ADC_SLOT_PB0] = 2;
        s_adc_dma_raw[i + ADC_SLOT_VREFINT] = 1508;
    }
    bench();
    assert(timer_stopped && dma_stopped);
    assert(s_k1_voltage.j7_uv == UINT32_MAX && s_k1_voltage.j8_uv == UINT32_MAX);
    assert(s_k1_voltage.state == (missed || uart_error ? K1_INVALID : K1_STALE));
    assert(!strcmp(s_k1_voltage.reason, uart_error ? "k1_uart" :
                   missed ? "missed_block" : "block_timeout"));
    return 0;
}
