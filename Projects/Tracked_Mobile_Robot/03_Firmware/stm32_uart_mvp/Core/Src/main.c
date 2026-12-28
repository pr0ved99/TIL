/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"
#include "adc.h"
#include "dma.h"
#include "i2c.h"
#include "tim.h"
#include "usart.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include "uart_mvp_protocol.h"
#include "motor_output.h"
#include "encoder_speed.h"
#include <stdio.h>
#include <string.h>
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
/* Output-shaft count, calibrated with STM32 quadrature x4 decoding. */
#define ENCODER_COUNTS_PER_OUTPUT_REV       1560U
#include "../../../shared/air48.h"
#if TMR_DRIVE_LINK_ENABLED
#include "air48_port.h"
#if !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED
#error "AS1 requires the guarded sensor link"
#endif
#endif
#define MOTOR_OUTPUT_PIN_TEST_ENABLED       0U
#define MOTOR_FAULT_INJECTION_TEST_ENABLED  0U

#ifndef TMR_ADC_QUALITY_ENABLED
#define TMR_ADC_QUALITY_ENABLED 0
#endif
_Static_assert(TMR_ADC_QUALITY_ENABLED == 0 || TMR_ADC_QUALITY_ENABLED == 1,
               "Invalid ADC quality setting");
#if TMR_ADC_QUALITY_ENABLED && (TMR_DRIVE_LINK_ENABLED || !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED)
#error "ADC quality requires the drive-inhibited sensor link"
#endif

#ifndef TMR_ADC_RAW_ENABLED
#define TMR_ADC_RAW_ENABLED 0
#endif
_Static_assert(TMR_ADC_RAW_ENABLED == 0 || TMR_ADC_RAW_ENABLED == 1,
               "Invalid ADC raw setting");
#if TMR_ADC_RAW_ENABLED && !TMR_ADC_QUALITY_ENABLED
#error "ADCR1 requires ADC quality on the drive-inhibited sensor link"
#endif

#if TMR_ADC_CAPTURE88_ENABLED && (TMR_ADC_CAPTURE88_ENABLED != 1 || !TMR_ADC_RAW_ENABLED || \
    !TMR_ADC_QUALITY_ENABLED || TMR_DRIVE_LINK_ENABLED || !TMR_K1_RUNTIME_ENABLED || \
    !TMR_SENSOR_LINK_BENCH_ENABLED || !TMR_LINK_DIAGNOSTICS_ENABLED || !TMR_GYRO_STREAM_ENABLED)
#error "C-88 requires the drive-inhibited C-78 sensor build"
#endif

_Static_assert(TMR_ADC_BENCH_ENABLED == 0U || TMR_ADC_BENCH_ENABLED == 1U,
               "Invalid ADC bench setting");
_Static_assert(TMR_K1_RUNTIME_ENABLED == 0U || TMR_K1_RUNTIME_ENABLED == 1U,
               "Invalid K1 runtime setting");
_Static_assert(TMR_DUTY_BENCH_ENABLED == 0U || TMR_DUTY_BENCH_ENABLED == 1U,
               "invalid duty bench setting");
_Static_assert(TMR_SENSOR_LINK_BENCH_ENABLED == 0U || TMR_SENSOR_LINK_BENCH_ENABLED == 1U,
               "Invalid drive inhibit setting");
_Static_assert(TMR_GYRO_STREAM_ENABLED == 0U || TMR_GYRO_STREAM_ENABLED == 1U,
               "Invalid gyro stream setting");
_Static_assert(TMR_LINK_DIAGNOSTICS_ENABLED == 0U || TMR_LINK_DIAGNOSTICS_ENABLED == 1U,
               "Invalid link diagnostic setting");

#if (TMR_DUTY_BENCH_ENABLED || TMR_SENSOR_LINK_BENCH_ENABLED || TMR_GYRO_STREAM_ENABLED || TMR_LINK_DIAGNOSTICS_ENABLED) && \
    (TMR_ADC_BENCH_ENABLED || MOTOR_OUTPUT_PIN_TEST_ENABLED || MOTOR_FAULT_INJECTION_TEST_ENABLED)
#error "Sensor link requires ADC and motor test off"
#endif

#if TMR_K1_RUNTIME_ENABLED && (!TMR_SENSOR_LINK_BENCH_ENABLED || TMR_DUTY_BENCH_ENABLED || \
                              !TMR_GYRO_STREAM_ENABLED || !TMR_LINK_DIAGNOSTICS_ENABLED)
#error "K1 runtime requires inhibited sensor link, gyro and diagnostics without duty tests"
#endif

#define MOTOR_OUTPUT_PIN_TEST_DUTY_PERMILLE 100U
#define MOTOR_OUTPUT_PIN_TEST_DEBOUNCE_MS   50U
#define ENCODER_SPEED_SAMPLE_PERIOD_MS      100U
#define ENCODER_COUNT_SAMPLE_PERIOD_MS      5U

#if MOTOR_FAULT_INJECTION_TEST_ENABLED && !MOTOR_OUTPUT_PIN_TEST_ENABLED
#error "Fault injection requires the motor output pin test"
#endif
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/

/* USER CODE BEGIN PV */
#if TMR_ADC_BENCH_ENABLED || TMR_K1_RUNTIME_ENABLED
#include "stm32f4xx_ll_adc.h"
#include "k1_voltage.h"

_Static_assert(VREFINT_CAL_VREF == 3300UL, "Check K1 VREFINT calibration voltage");
static volatile k1_voltage_report_t s_k1_voltage;

enum {
  ADC_SLOT_PA4 = 0,
  ADC_SLOT_VREFINT,
  ADC_SLOT_PB0,
  ADC_SLOT_PC0,
  ADC_SLOT_PC1,
  ADC_SLOT_PC2,
  ADC_SLOT_PC3,
  ADC_BENCH_CHANNELS
};

enum {
  ADC_BENCH_SCANS_PER_HALF = 200U,
  ADC_BENCH_HALF_SAMPLES = ADC_BENCH_CHANNELS * ADC_BENCH_SCANS_PER_HALF,
  ADC_BENCH_BUFFER_SAMPLES = 2U * ADC_BENCH_HALF_SAMPLES
};

static volatile uint16_t s_adc_dma_raw[ADC_BENCH_BUFFER_SAMPLES] __ALIGNED(4);
static volatile uint32_t s_adc_dma_completed_blocks = 0U;
#endif

static uint8_t s_motor_output_test_step;

static GPIO_PinState s_motor_output_test_button_raw = GPIO_PIN_SET;
static GPIO_PinState s_motor_output_test_button_stable = GPIO_PIN_SET;

static uint32_t s_motor_output_test_button_change_ms;

static encoder_speed_t s_encoder_tim3;
static encoder_speed_t s_encoder_tim5;
static uint32_t s_encoder_last_publish_ms;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
/* USER CODE BEGIN PFP */
static void motor_output_pin_test_process(void);
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */
#if TMR_K1_RUNTIME_ENABLED
#include "k1_runtime.inc"
#endif
static bool encoder_speed_self_test_case(
  encoder_counter_width_t counter_width,
  uint32_t previous_raw,
  uint32_t current_raw,
  int64_t expected_delta
){
  encoder_speed_t test_state;

  if (!encoder_speed_init(
      &test_state,
      counter_width,
      previous_raw,
      0U,
      100U
  )){
    return false;
  }

  if (!encoder_speed_update(
      &test_state,
      current_raw,
      100U
  )){
    return false;
  }

  return (
    test_state.delta_count == expected_delta &&
    test_state.accumulated_count == expected_delta &&
    test_state.counts_per_second == expected_delta * 10LL
  );
}

static bool encoder_speed_wrap_self_test(void){
  return (
    encoder_speed_self_test_case(
      ENCODER_COUNTER_WIDTH_16,
      65530U,
      5U,
      11LL
    ) &&
    encoder_speed_self_test_case(
      ENCODER_COUNTER_WIDTH_16,
      5U,
      65530U,
      -11LL
    ) &&
    encoder_speed_self_test_case(
      ENCODER_COUNTER_WIDTH_32,
      0xFFFFFFFAUL,
      5U,
      11LL
    ) &&
    encoder_speed_self_test_case(
      ENCODER_COUNTER_WIDTH_32,
      5U,
      0xFFFFFFFAUL,
      -11LL
    )
  );
}

static bool encoder_millirpm_self_test_case(
  int64_t counts_per_second,
  int32_t expected_millirpm
){
  int32_t actual_millirpm;

  if (!encoder_speed_cps_to_millirpm(
    counts_per_second,
    ENCODER_COUNTS_PER_OUTPUT_REV,
    &actual_millirpm
  )){
    return false;
  }

  return actual_millirpm == expected_millirpm;
}

static bool encoder_millirpm_self_test(void){
  int32_t ignored_millirpm;

  return (
    encoder_millirpm_self_test_case(
      0LL,
      0
    ) &&
    encoder_millirpm_self_test_case(
      780LL,
      30000
    ) &&
    encoder_millirpm_self_test_case(
      -780LL,
      -30000
    ) &&
    encoder_millirpm_self_test_case(
      1560LL,
      60000
    ) &&
    encoder_millirpm_self_test_case(
      -1560LL,
      -60000
    ) &&
    !encoder_speed_cps_to_millirpm(
      0LL,
      0U,
      &ignored_millirpm
    ) &&
    !encoder_speed_cps_to_millirpm(
      0LL,
      ENCODER_COUNTS_PER_OUTPUT_REV,
      NULL
    ) &&
    !encoder_speed_cps_to_millirpm(
      INT64_MAX,
      ENCODER_COUNTS_PER_OUTPUT_REV,
      &ignored_millirpm
    ) &&
    !encoder_speed_cps_to_millirpm(
      INT64_MIN,
      ENCODER_COUNTS_PER_OUTPUT_REV,
      &ignored_millirpm
    )
  );
}

static int32_t encoder_cps_to_i32(int64_t cps){
    if (cps > (int64_t)INT32_MAX){
        return INT32_MAX;
    }
    if (cps < (int64_t)INT32_MIN){
        return INT32_MIN;
    }
    return (int32_t)cps;
}

static void encoder_sample_and_publish(void){
    uint32_t now_ms = HAL_GetTick();
    uint32_t raw3;
    uint32_t raw5;
    int64_t left_raw_count;
    int64_t right_count;
    bool valid;

    /* Publish fresh counts every 5 ms. Speed uses the last complete 100 ms window. */
    if ((uint32_t)(now_ms - s_encoder_last_publish_ms) <
        ENCODER_COUNT_SAMPLE_PERIOD_MS){
        return;
    }
    s_encoder_last_publish_ms = now_ms;
    raw3 = __HAL_TIM_GET_COUNTER(&htim3);
    raw5 = __HAL_TIM_GET_COUNTER(&htim5);
    (void)encoder_speed_update(&s_encoder_tim3, raw3, now_ms);
    (void)encoder_speed_update(&s_encoder_tim5, raw5, now_ms); // 100ms 전엔 false지만 무시

    valid = encoder_speed_snapshot(&s_encoder_tim3, raw3, &left_raw_count) &&
        encoder_speed_snapshot(&s_encoder_tim5, raw5, &right_count) &&
        left_raw_count != INT64_MIN;
#if TMR_DRIVE_LINK_ENABLED
    air48_encoder_time(now_ms, s_encoder_tim3.last_sample_ms, s_encoder_tim5.last_sample_ms);
#endif
#if TMR_DUTY_BENCH_ENABLED
    uart_mvp_speed_snapshot(now_ms, s_encoder_tim3.last_sample_ms, s_encoder_tim5.last_sample_ms);
#endif
    uart_mvp_set_encoder_sample(
        encoder_cps_to_i32(-s_encoder_tim3.counts_per_second), // 직전 100ms에 구한 속도
        encoder_cps_to_i32(s_encoder_tim5.counts_per_second),
        valid ? -left_raw_count : 0,  // 방금 5ms 시점의 누적 카운트
        valid ? right_count : 0,
        now_ms,
        valid
    );
}

static void motor_output_pin_test_process(void){
    GPIO_PinState button_now;
    uint32_t now_ms;
    HAL_StatusTypeDef status = HAL_OK;

    if (MOTOR_OUTPUT_PIN_TEST_ENABLED == 0U){
        return;
    }

    button_now = HAL_GPIO_ReadPin(B1_GPIO_Port, B1_Pin);
    now_ms = HAL_GetTick();

    if (button_now != s_motor_output_test_button_raw){
        s_motor_output_test_button_raw = button_now;
        s_motor_output_test_button_change_ms = now_ms;
        return;
    }

    if (button_now == s_motor_output_test_button_stable){
        return;
    }

    if (
        (now_ms - s_motor_output_test_button_change_ms) <
        MOTOR_OUTPUT_PIN_TEST_DEBOUNCE_MS
    ){
        return;
    }

    s_motor_output_test_button_stable = button_now;

    if (button_now != GPIO_PIN_RESET){
        return;
    }

    s_motor_output_test_step++;

    switch (s_motor_output_test_step){
        case 1U:
            status = motor_output_set_raw(
                MOTOR_OUTPUT_PIN_TEST_DUTY_PERMILLE,
                GPIO_PIN_RESET,
                (MOTOR_FAULT_INJECTION_TEST_ENABLED != 0U)
                ? MOTOR_OUTPUT_PIN_TEST_DUTY_PERMILLE
                : 0U,
                GPIO_PIN_RESET
            );
            HAL_GPIO_WritePin(
                LD2_GPIO_Port,
                LD2_Pin,
                (MOTOR_FAULT_INJECTION_TEST_ENABLED != 0U)
                ? GPIO_PIN_RESET
                : GPIO_PIN_SET
            );
            break;

        case 2U:
            if (MOTOR_FAULT_INJECTION_TEST_ENABLED != 0U){
              Error_Handler();
            }
            status = motor_output_set_raw(
                MOTOR_OUTPUT_PIN_TEST_DUTY_PERMILLE,
                GPIO_PIN_SET,
                0U,
                GPIO_PIN_RESET
            );
            break;

        case 3U:
            motor_output_stop_all();
            HAL_GPIO_WritePin(
                LD2_GPIO_Port,
                LD2_Pin,
                GPIO_PIN_RESET
            );
            break;

        case 4U:
            status = motor_output_set_raw(
                0U,
                GPIO_PIN_RESET,
                MOTOR_OUTPUT_PIN_TEST_DUTY_PERMILLE,
                GPIO_PIN_RESET
            );
            HAL_GPIO_WritePin(
                LD2_GPIO_Port,
                LD2_Pin,
                GPIO_PIN_SET
            );
            break;

        case 5U:
            status = motor_output_set_raw(
                0U,
                GPIO_PIN_RESET,
                MOTOR_OUTPUT_PIN_TEST_DUTY_PERMILLE,
                GPIO_PIN_SET
            );
            break;

        case 6U:
        default:
            motor_output_stop_all();
            HAL_GPIO_WritePin(
                LD2_GPIO_Port,
                LD2_Pin,
                GPIO_PIN_RESET
            );
            s_motor_output_test_step = 0U;
            break;
    }

    if (status != HAL_OK){
        Error_Handler();
    }
}
#if TMR_LINK_DIAGNOSTICS_ENABLED
static uint32_t link_gyro_count, link_usb_errors;
#if TMR_GYRO_STREAM_ENABLED
enum { LINK_USB_DEPTH = 27 };
static struct {
  uint8_t data[112];
  uint16_t length;
} link_usb_gyro[LINK_USB_DEPTH];
static unsigned link_usb_head, link_usb_count;
#endif
#endif

#if TMR_ADC_BENCH_ENABLED || TMR_GYRO_STREAM_ENABLED
static uint16_t imu_packet_length(const uint8_t *header)
{
  return (uint16_t)(header[0] | ((uint16_t)(header[1] & 0x7FU) << 8));
}

/* 보정 자이로의 2바이트 부호 있는 Q9 값을 mrad/s로 반올림한다. */
static long imu_gyro_mrad_s(const uint8_t *bytes)
{
  long raw = (long)bytes[0] + 256L * bytes[1];
  if (raw >= 32768L) {
    raw -= 65536L;
  }
  return (raw * 1000L + (raw < 0L ? -256L : 256L)) / 512L;
}

enum { IMU_BOOT_EVENTS = 16, IMU_BOOT_PREFIX = 13 };
static struct {
  const char *event;
  uint32_t ms;
  uint8_t size;
  uint8_t prefix[IMU_BOOT_PREFIX];
} imu_boot_log[IMU_BOOT_EVENTS];

static unsigned imu_boot_count;
static unsigned imu_boot_dropped;
static bool imu_boot_done;

static void imu_boot_save(const char *event, uint32_t ms,
                          const uint8_t *data, size_t size, bool terminal)
{
  if (imu_boot_done) {
    return;
  }
  /* 마지막 한 칸은 첫 자이로 또는 오류용이다. */
  if (!terminal && imu_boot_count == IMU_BOOT_EVENTS - 1U) {
    ++imu_boot_dropped;
    return;
  }
  unsigned i = imu_boot_count++;
  size_t n = size < IMU_BOOT_PREFIX ? size : IMU_BOOT_PREFIX;
  imu_boot_log[i].event = event;
  imu_boot_log[i].ms = ms;
  imu_boot_log[i].size = (uint8_t)n;
  for (size_t k = 0; k < n; ++k) {
    imu_boot_log[i].prefix[k] = data[k];
  }
  imu_boot_done = terminal;
}

#if TMR_K1_RUNTIME_ENABLED
/* Driven only during inhibited startup. PC4 is routed to BNO085 NRST. */
enum { IMU_RESET_MS = 5U, IMU_INIT_MS = 90U, IMU_ATTEMPTS = 2U };
static char imu_start_log[IMU_ATTEMPTS][160];
static unsigned imu_start_count;

static const char *imu_reset_device(HAL_StatusTypeDef *io, uint32_t *released)
{
  GPIO_InitTypeDef pin = {0};
  pin.Pin = GPIO_PIN_4;
  pin.Mode = GPIO_MODE_OUTPUT_OD;
  pin.Pull = GPIO_PULLUP;
  pin.Speed = GPIO_SPEED_FREQ_LOW;
  /* MX_GPIO_Init has enabled GPIOC. Preload release before enabling OD. */
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_4, GPIO_PIN_SET);
  HAL_GPIO_Init(GPIOC, &pin);
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_4, GPIO_PIN_RESET);
  HAL_Delay(IMU_RESET_MS);
  bool low = HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_4) == GPIO_PIN_RESET;
  /* Reinitialize the master while the IMU is in reset, before enabling IRQs. */
  if (low) *io = HAL_I2C_Init(&hi2c1);
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_4, GPIO_PIN_SET);
  *released = HAL_GetTick();
  HAL_Delay(1U);
  if (!low) return "rst_not_low";
  if (HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_4) != GPIO_PIN_SET) return "rst_held_low";
  if (*io != HAL_OK) return "i2c_init_fail";

  /* H_INTN can be undefined during t1. Still wait for PB1 after this delay. */
  HAL_Delay(IMU_INIT_MS);
  if (HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_8) != GPIO_PIN_SET) return "scl_low";
  if (HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_9) != GPIO_PIN_SET) return "sda_low";
  if (__HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET) return "i2c_busy";
  return NULL;
}

static void imu_note_start(const char *reason, HAL_StatusTypeDef io,
                           uint32_t started, uint32_t int_ms)
{
  if (imu_start_count >= IMU_ATTEMPTS) return;
  char *line = imu_start_log[imu_start_count];
  int n = snprintf(line, sizeof imu_start_log[0],
      "IMU_START,v=45,try=%u,ms=%lu,result=%s,int_ms=%lu,io=%u,err=%lX,"
      "busy=%u,rst=%u,int=%u,scl=%u,sda=%u\r\n",
      imu_start_count + 1U, (unsigned long)(HAL_GetTick() - started),
      reason ? reason : "set_tx_ok", (unsigned long)int_ms, (unsigned)io,
      (unsigned long)HAL_I2C_GetError(&hi2c1),
      (unsigned)(__HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET),
      (unsigned)HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_4),
      (unsigned)HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin),
      (unsigned)HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_8),
      (unsigned)HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_9));
  if (n > 0 && (size_t)n < sizeof imu_start_log[0]) {
    ++imu_start_count;
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 20U);
  }
}
#endif

static const char *imu_boot_exchange(bool reset_sent, uint32_t wait_start,
                                     HAL_StatusTypeDef *io, uint32_t *int_ms)
{
  char imu_line[96];
  int imu_len;
  static uint8_t boot_packet[276];
  bool first_packet = true;
  bool saw_int = false;
  bool reset_seen = false;
  bool init_seen = false;
  bool active_gyro = false;
  const char *wait_error = NULL;
  size_t error_bytes = 0U;

  while (!(reset_seen && init_seen) && !active_gyro) {
    uint32_t elapsed = HAL_GetTick() - wait_start;
    bool pending = HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin) == GPIO_PIN_RESET;
    if (first_packet && elapsed >= 500U && (saw_int || !pending)) {
      if (reset_sent) {
        wait_error = saw_int ? "reset_advert_timeout" : "reset_int_timeout";
        break;
      }
#if !TMR_K1_RUNTIME_ENABLED
      if (saw_int || !TMR_GYRO_STREAM_ENABLED) {
        wait_error = saw_int ? "first_packet_timeout" : "first_int_timeout";
        break;
      }

      /* INT가 한 번도 없을 때만 채널 1로 BNO085 리셋을 한 번 요청한다. */
      uint8_t request[] = {5U, 0U, 1U, 0U, 1U};
      if (HAL_I2C_Master_Transmit(&hi2c1, 0x4BU << 1, request,
                                  sizeof request, 100U) != HAL_OK) {
        wait_error = "reset_tx_fail";
        break;
      }
      reset_sent = true;
      wait_start = HAL_GetTick();
      imu_boot_save("reset_tx_ok", wait_start, request, sizeof request, false);
      static uint8_t note[] = "IMU_RECOVERY,first_int_timeout,reset_tx_ok\r\n";
      (void)HAL_UART_Transmit(&huart2, note, sizeof note - 1U, 20U);
      continue;
#endif
    }
    if (elapsed >= 1000U) {
      wait_error = "ready_timeout";
      break;
    }
    if (!pending) {
      HAL_Delay(1U);
      continue;
    }

    /* 한 트랜잭션으로 읽고, 헤더 길이까지만 사용한다. */
    if (!saw_int) *int_ms = elapsed;
    saw_int = true;
    *io = HAL_I2C_Master_Receive(
        &hi2c1, 0x4BU << 1, boot_packet, sizeof boot_packet, 100U);
    uint32_t rx_ms = HAL_GetTick();
    if (*io != HAL_OK) {
      wait_error = first_packet ? "first_read_fail" : "ready_read_fail";
      break;
    }
    uint16_t length = imu_packet_length(boot_packet);
    if (length == 0U || length == 4U) {
      HAL_Delay(1U);
      continue;
    }
    /* 기동 직후 앞부분이 없는 채널 3 조각은 표본으로 쓰지 않는다. */
    if (TMR_GYRO_STREAM_ENABLED && first_packet && !reset_sent &&
        length >= 5U && length <= sizeof boot_packet &&
        boot_packet[2] == 3U && (boot_packet[1] & 0x80U) != 0U) {
      imu_boot_save("skip_cont", rx_ms, boot_packet, 4U, false);
      imu_len = snprintf(imu_line, sizeof imu_line,
                         "IMU_SKIP,ch=3,len=%u,seq=%u\r\n",
                         (unsigned)length, (unsigned)boot_packet[3]);
      if (imu_len > 0 && (size_t)imu_len < sizeof imu_line) {
        (void)HAL_UART_Transmit(&huart2, (uint8_t *)imu_line, (uint16_t)imu_len, 20U);
      }
      continue;
    }
    if (length < 5U || length > sizeof boot_packet || (boot_packet[1] & 0x80U)) {
      error_bytes = 4U;
      wait_error = "ready_packet_format";
      break;
    }
    /* 리셋 뒤에는 이전 보고서를 건너뛰고 새 기동 광고부터 읽는다. */
    if (reset_sent && first_packet &&
        (boot_packet[2] != 0U || boot_packet[4] != 0U)) {
      continue;
    }
    if (first_packet) {
      imu_boot_save("first_rx", rx_ms, boot_packet, length, false);
      imu_len = snprintf(imu_line, sizeof imu_line,
                         "IMU_PKT,len=%u,ch=%u,seq=%u,data0=%02X\r\n",
                         (unsigned)length, (unsigned)boot_packet[2],
                         (unsigned)boot_packet[3], (unsigned)boot_packet[4]);
      if (imu_len > 0 && (size_t)imu_len < sizeof imu_line) {
        (void)HAL_UART_Transmit(&huart2, (uint8_t *)imu_line, (uint16_t)imu_len, 20U);
      }
    }

    const char *event = "wait_rx";
    if (boot_packet[2] == 0U && boot_packet[4] == 0U) {
      /* 새 기동 광고를 경계로 이전 알림을 지운다. */
      reset_seen = false;
      init_seen = false;
      event = "advert";
    } else if (boot_packet[2] == 1U && length == 5U && boot_packet[4] == 0x01U) {
      reset_seen = true;
      event = "reset_ready";
    } else if (boot_packet[2] == 2U && length >= 20U &&
               boot_packet[4] == 0xF1U && boot_packet[6] == 0x84U &&
               boot_packet[10] == 0x01U) {
      if (boot_packet[9] != 0U) {
        error_bytes = length;
        wait_error = "init_failed";
        break;
      }
      init_seen = true;
      event = "init_ready";
    } else if (first_packet && boot_packet[2] == 3U) {
      /* MCU만 재시작했을 때, 이미 실행 중인 보정 자이로인지 확인한다. */
      unsigned offset = 4U;
      while (length - offset >= 5U &&
             (boot_packet[offset] == 0xFBU || boot_packet[offset] == 0xFAU)) {
        offset += 5U;
      }
      if (length - offset >= 10U && boot_packet[offset] == 0x02U) {
        active_gyro = true;
        event = "already_streaming";
      }
    }
    imu_boot_save(event, rx_ms, boot_packet, length, false);
    first_packet = false;
  }

  if (wait_error != NULL) {
    imu_boot_save(wait_error, HAL_GetTick(), boot_packet, error_bytes, false);
    return wait_error;
  }
  uint8_t gyro_request[] = {
      0x15, 0x00, 0x02, 0x00, 0xFD, 0x02, 0x00, 0x00, 0x00,
      0xA0, 0x86, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
  };
  *io = HAL_I2C_Master_Transmit(&hi2c1, 0x4BU << 1, gyro_request, sizeof gyro_request, 100U);
  imu_boot_save(*io == HAL_OK ? "set_tx_ok" : "set_tx_fail", HAL_GetTick(),
                gyro_request, sizeof gyro_request, false);
  return *io == HAL_OK ? NULL : "set_tx_fail";
}

static const char *imu_start_gyro(void)
{
  const char *reason = NULL;
  HAL_StatusTypeDef io = HAL_OK;
  uint32_t int_ms = 0U;
#if TMR_K1_RUNTIME_ENABLED
  for (unsigned attempt = 0U; attempt < IMU_ATTEMPTS; ++attempt) {
    uint32_t started = HAL_GetTick(), released;
    int_ms = 0U;
    io = HAL_OK;
    reason = imu_reset_device(&io, &released);
    if (!reason) reason = imu_boot_exchange(true, released, &io, &int_ms);
    /* HAL_OK follows the STOP request. Allow the peripheral to finish STOP. */
    if (!reason) {
      uint32_t tx_end = HAL_GetTick();
      while (__HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET) {
        if (HAL_GetTick() - tx_end >= 10U) {
          reason = "set_bus_busy";
          break;
        }
        HAL_Delay(1U);
      }
    }
    imu_note_start(reason, io, started, int_ms);
    if (!reason || !strcmp(reason, "init_failed") ||
        !strcmp(reason, "rst_not_low") || !strcmp(reason, "rst_held_low")) break;
  }
#else
  reason = imu_boot_exchange(false, HAL_GetTick(), &io, &int_ms);
#endif
  char line[96];
  int n;
  if (reason) {
    imu_boot_save(reason, HAL_GetTick(), NULL, 0U, true);
    if (!strcmp(reason, "set_tx_fail")) {
      n = snprintf(line, sizeof line, "IMU_GYRO,TX_FAIL=%u\r\n", (unsigned)io);
    } else {
      n = snprintf(line, sizeof line, "IMU_GYRO,ERROR,%s\r\n", reason);
    }
  } else {
    n = snprintf(line, sizeof line, "IMU_GYRO,TX_OK\r\n");
  }
  if (n > 0 && (size_t)n < sizeof line) {
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 20U);
  }
  return reason;
}

#if TMR_ADC_BENCH_ENABLED

static bool k1_emit_change(const k1_voltage_report_t *previous,
                           const k1_voltage_report_t *current,
                           char *line, size_t capacity)
{
  const char *name = k1_voltage_state_name(current->state);
  if (!name) return false;
  if (previous != NULL && previous->state == current->state &&
      strcmp(previous->reason, current->reason) == 0) {
    return true;
  }

  int n = snprintf(line, capacity,
                   "K1_STATE,seq=%lu,ms=%lu,state=%s,reason=%s,j7_uv=%lu,j8_uv=%lu\r\n",
                   (unsigned long)current->seq, (unsigned long)current->board_ms,
                   name, current->reason[0] ? current->reason : "-",
                   (unsigned long)current->j7_uv, (unsigned long)current->j8_uv);
  return n > 0 && (size_t)n < capacity &&
         HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 20U) == HAL_OK;
}

static void imu_boot_emit(uint32_t block)
{
  if (!imu_boot_done || block < 20U) {
    return;
  }
  unsigned i = (block - 20U) % 50U;
  if (i >= imu_boot_count) {
    return;
  }

  static const char hex[] = "0123456789ABCDEF";
  char prefix[2U * IMU_BOOT_PREFIX + 1U];
  unsigned n = imu_boot_log[i].size;
  for (unsigned k = 0; k < n; ++k) {
    uint8_t b = imu_boot_log[i].prefix[k];
    prefix[2U * k] = hex[b >> 4];
    prefix[2U * k + 1U] = hex[b & 15U];
  }
  prefix[2U * n] = '\0';

  char line[120];
  int len = snprintf(line, sizeof line,
                     "IMU_BOOT,i=%u,n=%u,drop=%u,ms=%lu,event=%s,hex=%s\r\n",
                     i, imu_boot_count, imu_boot_dropped,
                     (unsigned long)imu_boot_log[i].ms,
                     imu_boot_log[i].event, prefix);
  if (len > 0 && (size_t)len < sizeof line) {
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)len, 15U);
  }
}
#else

void I2C1_EV_IRQHandler(void) { HAL_I2C_EV_IRQHandler(&hi2c1); }
void I2C1_ER_IRQHandler(void) { HAL_I2C_ER_IRQHandler(&hi2c1); }

static const char *link_read_packet(uint8_t *header, uint8_t *packet,
                                    uint16_t capacity, uint16_t *ready)
{
  static enum { LINK_IDLE, LINK_HEADER, LINK_BODY_START, LINK_BODY } phase;
  static uint32_t started;
  static uint16_t length;
  uint32_t now = HAL_GetTick();
  *ready = 0U;
  if (phase == LINK_IDLE) {
    if (HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin) == GPIO_PIN_SET ||
        __HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET) {
      return NULL;
    }
    started = now;
    if (HAL_I2C_Master_Receive_IT(&hi2c1, 0x4BU << 1, header, 4U) != HAL_OK) {
      return "header_start";
    }
    phase = LINK_HEADER;
    return NULL;
  }
  if (now - started >= 50U) {
    return "read_timeout";
  }
  if (HAL_I2C_GetState(&hi2c1) != HAL_I2C_STATE_READY) {
    return NULL;
  }
  if (HAL_I2C_GetError(&hi2c1) != HAL_I2C_ERROR_NONE) {
    return "i2c_error";
  }
  if (phase == LINK_HEADER) {
    length = imu_packet_length(header);
    if (length == 0U || length == 4U) {
      phase = LINK_IDLE;
      return NULL;
    }
    if (length < 5U || length > capacity) {
      return "packet_size";
    }
    phase = LINK_BODY_START;
  }
  if (phase == LINK_BODY_START) {
    if (__HAL_I2C_GET_FLAG(&hi2c1, I2C_FLAG_BUSY) != RESET) {
      return NULL;
    }
    if (HAL_I2C_Master_Receive_IT(&hi2c1, 0x4BU << 1, packet, length) != HAL_OK) {
      return "payload_start";
    }
    phase = LINK_BODY;
    return NULL;
  }
  *ready = length;
  phase = LINK_IDLE;
  return NULL;
}
#endif

/* 한 번 호출할 때 패킷 하나까지 수신하고 자이로 한 줄까지 출력한다. */
static const char *imu_poll_gyro(uint32_t *last_report_ms)
{
  static uint8_t packet[276];
  static uint16_t cursor, end;
  static uint32_t rx_ms;

  if (cursor == end) {
    static uint8_t header[4];
#if TMR_GYRO_STREAM_ENABLED
    uint16_t length = 0U;
    const char *error = link_read_packet(header, packet, sizeof packet, &length);
    if (error || length == 0U) {
      return error;
    }
#else
    if (HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin) == GPIO_PIN_SET) {
      return NULL;
    }
    if (HAL_I2C_Master_Receive(&hi2c1, 0x4BU << 1, header, 4U, 8U) != HAL_OK) {
      return "header_read";
    }
    uint16_t length = imu_packet_length(header);
    if (length == 0U || length == 4U) {
      return NULL;
    }
    if (length < 4U || length > sizeof packet) {
      return "packet_size";
    }
    if (HAL_I2C_Master_Receive(&hi2c1, 0x4BU << 1, packet, length, 35U) != HAL_OK) {
      return "payload_read";
    }
#endif

    if (imu_packet_length(packet) != length || packet[2] != header[2]) {
      return "header_mismatch";
    }
    if (header[2] != 3U) {
      imu_boot_save("rx", HAL_GetTick(), packet, length, false);
      return NULL;
    }
    if ((header[1] & 0x80U) != 0U) {
      return "fragmented_input";
    }
    rx_ms = HAL_GetTick();
    cursor = 4U;
    end = length;
  }

  while (cursor < end) {
    const uint8_t *report = &packet[cursor];
    uint16_t remaining = (uint16_t)(end - cursor);
    if (report[0] == 0xFBU || report[0] == 0xFAU) {
      if (remaining < 5U) {
        return "short_timestamp";
      }
      cursor += 5U;
      continue;
    }
    if (report[0] != 0x02U || remaining < 10U) {
      return "unexpected_gyro_report";
    }

    static char line[112];
    int n = snprintf(line, sizeof line,
                    "IMU_GYRO,rx_ms=%lu,seq=%u,x_mrad_s=%ld,y_mrad_s=%ld,z_mrad_s=%ld\r\n",
                    (unsigned long)rx_ms, (unsigned)report[1],
                    imu_gyro_mrad_s(report + 4), imu_gyro_mrad_s(report + 6),
                    imu_gyro_mrad_s(report + 8));
    if (n <= 0 || (size_t)n >= sizeof line) {
      return "uart_format";
    }
#if TMR_GYRO_STREAM_ENABLED
    uart_mvp_queue_gyro(line, (uint16_t)n, rx_ms);
#if TMR_LINK_DIAGNOSTICS_ENABLED
    _Static_assert(sizeof line <= sizeof link_usb_gyro[0].data, "USB slot too small");
    ++link_gyro_count;
    if (link_usb_count == LINK_USB_DEPTH) {
      link_usb_head = (link_usb_head + 1U) % LINK_USB_DEPTH;
      --link_usb_count;
      ++link_usb_errors;
    }
    unsigned tail = (link_usb_head + link_usb_count) % LINK_USB_DEPTH;
    memcpy(link_usb_gyro[tail].data, line, (size_t)n);
    link_usb_gyro[tail].length = (uint16_t)n;
    ++link_usb_count;
#endif
#else
    if (HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 15U) != HAL_OK) {
      return "uart_write";
    }
#endif
    imu_boot_save("first_gyro", rx_ms, report, 10U, true);
    cursor += 10U;
    *last_report_ms = rx_ms;
    break;
  }
  return NULL;
}
#endif

#if TMR_GYRO_STREAM_ENABLED
static const char *link_error;

#if TMR_DRIVE_LINK_ENABLED
static uint32_t air48_gyro_ms;

/* Read NDTR before the completion counter, as in k1_half_readable(). */
air48_adc_t air48_adc_snapshot(void)
{
  air48_adc_t view;
  view.published = s_k1_last_seq;
  view.remaining = __HAL_DMA_GET_COUNTER(hadc1.DMA_Handle);
  view.completed = s_adc_dma_completed_blocks;
  return view;
}

/* Main loop only. A single new completion can arrive between the regular
 * K1 poll and a UART guard. Never use the old block across that boundary. */
const char *air48_capture(uint32_t seq, uint32_t *usb_errors)
{
  *usb_errors = link_usb_errors;
  if (!link_gyro_count || link_error) return "gyro_fault";
  if (HAL_GetTick() - air48_gyro_ms >= 300U) return "gyro_age";
  if (s_k1_stats.stopped) return "adc_stopped";
  if (k1_capture_error()) return "adc_hw";
  if (!air48_channels_ok) return "adc_channel";

  air48_adc_t view = air48_adc_snapshot();
  if (view.published != seq) return "adc_publish";
  if (!view.remaining || view.remaining > ADC_BENCH_BUFFER_SAMPLES) return "dma_range";
  if (view.completed == seq) {
    uint32_t half = s_k1_irq_half;
    if (s_adc_dma_completed_blocks == seq) {
      if (half != ((seq - 1U) & 1U)) return "dma_half";
      /* The half can switch just before its IRQ. Never spin for the ISR. */
      return k1_half_matches(view.remaining, half) ? NULL : "dma_pending";
    }
  }
  if (s_adc_dma_completed_blocks - seq != 1U) return "dma_gap";
  if (s_k1_irq_half != (seq & 1U)) return "dma_half";

  /* Normal K1 path owns timing, raw half checks on both sides of the sum,
   * voltage classification and publication. It can trip the trial itself. */
  k1_service_poll();
  if (s_k1_stats.stopped) return "adc_stopped";
  if (s_k1_last_seq - seq != 1U) return "adc_publish";
  if (!air48_channels_ok) return "adc_channel";
  if (k1_capture_error()) return "adc_hw";
  if (HAL_GetTick() - air48_gyro_ms >= 300U) return "gyro_age";
  if (!k1_half_readable((k1_completion_t){s_k1_last_seq, s_k1_last_ms, s_k1_irq_half}))
    return "dma_changed";
  return NULL;
}

bool air48_pwm(unsigned left, unsigned right)
{
  const uint32_t period = __HAL_TIM_GET_AUTORELOAD(&htim4) + 1U;
  return period >= 1000U &&
      __HAL_TIM_GET_COMPARE(&htim4, TIM_CHANNEL_1) == period * left / 1000U &&
      __HAL_TIM_GET_COMPARE(&htim4, TIM_CHANNEL_2) == period * right / 1000U;
}
#endif

static void link_sensor_process(uint32_t *last_gyro)
{
  if (!link_error) {
    link_error = imu_poll_gyro(last_gyro);
    if (!link_error && HAL_GetTick() - *last_gyro >= 1000U) {
      link_error = "no_report_1s";
    }
    if (link_error) {
      HAL_NVIC_DisableIRQ(I2C1_EV_IRQn);
      HAL_NVIC_DisableIRQ(I2C1_ER_IRQn);
    }
  }
}
#endif

#if TMR_LINK_DIAGNOSTICS_ENABLED
static uint32_t link_poll_max_ms, link_enc_max_ms;

static void link_measure_gaps(void)
{
  static bool started;
  static uint32_t last_poll, last_enc;
  uint32_t now = HAL_GetTick();
  if (started) {
    uint32_t poll_gap = now - last_poll;
    uint32_t enc_gap = s_encoder_last_publish_ms - last_enc;
    if (poll_gap > link_poll_max_ms) link_poll_max_ms = poll_gap;
    if (enc_gap > link_enc_max_ms) link_enc_max_ms = enc_gap;
  }
  started = true;
  last_poll = now;
  last_enc = s_encoder_last_publish_ms;
}

static void link_diagnostics_process(void)
{
#if TMR_GROUND180_ENABLED
  static char line[400];  /* Signed M50 log, up to 18 half-windows. */
#elif TMR_DRIVE_LINK_ENABLED
  static char line[352];
#else
  static char line[256];
#endif
  static uint32_t last_enc_ms, seq;
  uint32_t now = HAL_GetTick();
#if TMR_ADC_CAPTURE88_ENABLED
  capture88_watch(link_usb_errors, link_gyro_count && !link_error);
#endif
#if TMR_K1_RUNTIME_ENABLED
  typedef struct {
    char adc[224], k1[128];
    int na, nk;
  } sensor_usb_t;
  enum { USB_BLOCKS = 4 };
  static sensor_usb_t queue[USB_BLOCKS];
  static unsigned head, used;
  static bool voltage;
  static uint32_t last_diag, lost;
  sensor_usb_t *slot = &queue[(head + used) % USB_BLOCKS];
  if (used == USB_BLOCKS) {
    if (current_adc_take(NULL, 0U, &link_usb_errors) != 0) {
      ++lost;
      ++link_usb_errors;
    }
  } else {
    int a = current_adc_take(slot->adc, sizeof slot->adc, &link_usb_errors);
    if (a != 0) {
      int k = uart_mvp_format_k1(slot->k1, sizeof slot->k1, &s_k1_monitor.last);
      if (a > 0 && (size_t)a < sizeof slot->adc && k > 0 && (size_t)k < sizeof slot->k1) {
        slot->na = a;
        slot->nk = k;
        ++used;
      } else {
        ++lost;
        ++link_usb_errors;
      }
    }
  }
#endif
  if (HAL_UART_GetState(&huart2) != HAL_UART_STATE_READY) {
    return;
  }
#if TMR_DRIVE_LINK_ENABLED
  int event = air48_log(line, sizeof line);
  if (event) {
    if (event < 0 || (size_t)event >= sizeof line ||
        HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)event) != HAL_OK)
      ++link_usb_errors;
    return;
  }
#endif
#if TMR_DUTY_BENCH_ENABLED
  static uint16_t rx_len;
  bool retry = rx_len != 0U;
  if (!retry) rx_len = uart_mvp_take_rx_trace(line, sizeof line);
  if (rx_len) {
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, rx_len) == HAL_OK) {
      rx_len = 0U;
    } else {
      ++link_usb_errors;
      if (retry) rx_len = 0U;
    }
    return;
  }
#endif
#if TMR_GYRO_STREAM_ENABLED
  if (link_usb_count != 0U) {
    uint16_t length = link_usb_gyro[link_usb_head].length;
    memcpy(line, link_usb_gyro[link_usb_head].data, length);
    link_usb_head = (link_usb_head + 1U) % LINK_USB_DEPTH;
    --link_usb_count;
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, length) != HAL_OK) {
      ++link_usb_errors;
    }
    return;
  }
  const char *imu = link_error ? link_error : (link_gyro_count ? "OK" : "WAIT");
#else
  const char *imu = "OFF";
#endif

#if TMR_K1_RUNTIME_ENABLED
  /* Replay each startup record once for a late USB host, in spare slots only. */
  static unsigned replay;
  if (seq >= 30U && replay < imu_start_count && !used &&
      now - last_diag < 1000U && now - last_enc_ms < 100U) {
    char *note = imu_start_log[replay++];
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)note, (uint16_t)strlen(note)) != HAL_OK) {
      ++link_usb_errors;
    }
    return;
  }
#endif

  int n;
  if (now - last_enc_ms >= 100U) {
    last_enc_ms = now;
    uint32_t raw3 = __HAL_TIM_GET_COUNTER(&htim3);
    uint32_t raw5 = __HAL_TIM_GET_COUNTER(&htim5);
    n = snprintf(line, sizeof line,
        "ENC,seq=%lu,t_ms=%lu,tim3=%lu,tim5=%lu\r\n"
        "SENSOR_LINK,poll_max_ms=%lu,enc_max_ms=%lu,gyro_n=%lu,imu=%s,usb_err=%lu\r\n",
        (unsigned long)++seq, (unsigned long)now,
        (unsigned long)raw3, (unsigned long)raw5,
        (unsigned long)link_poll_max_ms, (unsigned long)link_enc_max_ms,
        (unsigned long)link_gyro_count, imu, (unsigned long)link_usb_errors);
  } else {
#if TMR_K1_RUNTIME_ENABLED
    if (now - last_diag >= 1000U) {
      last_diag = now;
      n = uart_mvp_format_diag(line, sizeof line, now);
      if (n > 2 && (size_t)n < sizeof line) {
        int extra = snprintf(line + n - 2, sizeof line - (size_t)n + 2U,
            ",q=%u,lost=%lu\r\n", used, (unsigned long)lost);
        n = extra > 0 ? n - 2 + extra : -1;
      }
    } else if (used) {
      sensor_usb_t *item = &queue[head];
      n = voltage ? item->nk : item->na;
      memcpy(line, voltage ? item->k1 : item->adc, (size_t)n);
      if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
        ++link_usb_errors;
        return;
      }
      if (voltage) {
        head = (head + 1U) % USB_BLOCKS;
        --used;
      }
      voltage = !voltage;
      return;
    } else {
#if TMR_ADC_QUALITY_ENABLED
#if TMR_ADC_CAPTURE88_ENABLED
      if (!s_adcq_pending && s_adcr.state == ADCR_END) {
        capture88_idle(line, sizeof line, &link_usb_errors);
        return;
      }
#endif
      adcq_send(line, sizeof line, &link_usb_errors);
#endif
      return;
    }
#else
    return;
#endif
  }
  if (n <= 0 || (size_t)n >= sizeof line ||
      HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
    ++link_usb_errors;
  }
}
#endif
/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */
  uint32_t encoder_init_ms;
  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_DMA_Init();
  MX_USART2_UART_Init();
  MX_USART1_UART_Init();
  MX_TIM4_Init();
  MX_TIM3_Init();
  MX_TIM5_Init();
  MX_ADC1_Init();
  MX_TIM2_Init();
  MX_I2C1_Init();
  /* USER CODE BEGIN 2 */
#if TMR_ADC_BENCH_ENABLED || TMR_GYRO_STREAM_ENABLED
  const char *wait_error = imu_start_gyro();
  bool gyro_stream_enabled = wait_error == NULL;
  uint32_t gyro_last_report_ms = HAL_GetTick();
#endif

#if TMR_ADC_BENCH_ENABLED
  char imu_line[96];
  uint32_t last_block = 0U;
  uint32_t last_ms = HAL_GetTick();
  const char *fault = NULL;
  char line[192];
  k1_voltage_monitor_t k1_monitor;
  const uint16_t k1_cal = *VREFINT_CAL_ADDR;
  s_k1_voltage = k1_voltage_begin(&k1_monitor, last_ms);

  if (HAL_ADC_Start_DMA(&hadc1, (uint32_t *)s_adc_dma_raw,
                        ADC_BENCH_BUFFER_SAMPLES) != HAL_OK) {
    fault = "adc_dma_start";
  } else if (HAL_TIM_Base_Start(&htim2) != HAL_OK) {
    fault = "tim2_start";
  }

  while (fault == NULL) {
    uint32_t block = s_adc_dma_completed_blocks;
    uint32_t now_ms = HAL_GetTick();

    if (HAL_ADC_GetError(&hadc1) != HAL_ADC_ERROR_NONE ||
        __HAL_ADC_GET_FLAG(&hadc1, ADC_FLAG_OVR) != RESET) {
      fault = "adc_or_dma_error";
      break;
    }

    if (block == last_block) {
      if (now_ms - last_ms >= K1_BLOCK_TIMEOUT_MS) {
        fault = "block_timeout";
        break;
      }
      if (gyro_stream_enabled && now_ms - last_ms < 35U) {
        const char *reason = imu_poll_gyro(&gyro_last_report_ms);
        if (reason == NULL && HAL_GetTick() - gyro_last_report_ms >= 1000U) {
          reason = "no_report_1s";
        }
        if (reason != NULL) {
          imu_boot_save(reason, HAL_GetTick(), NULL, 0U, true);
          gyro_stream_enabled = false;
          int n = snprintf(imu_line, sizeof imu_line, "IMU_GYRO,ERROR,%s\r\n", reason);
          if (n > 0 && (size_t)n < sizeof imu_line) {
            (void)HAL_UART_Transmit(&huart2, (uint8_t *)imu_line, (uint16_t)n, 15U);
          }
        }
      }
      __WFI();
      continue;
    }


    if (block - last_block != 1U) {
      fault = "missed_block";
      break;
    }

    uint32_t first = (block % 2U == 1U) ? 0U : ADC_BENCH_HALF_SAMPLES;
    uint32_t sums[ADC_BENCH_CHANNELS] = {0U};
    unsigned long mean_x100[ADC_BENCH_CHANNELS];

    for (uint32_t i = first; i < first + ADC_BENCH_HALF_SAMPLES;
         i += ADC_BENCH_CHANNELS) {
      for (uint32_t slot = 0; slot < ADC_BENCH_CHANNELS; ++slot) {
        sums[slot] += s_adc_dma_raw[i + slot];
      }
    }

    if (s_adc_dma_completed_blocks != block) {
      fault = "block_changed";
      break;
    }
    
    for (uint32_t slot = 0; slot < ADC_BENCH_CHANNELS; ++slot) {
      mean_x100[slot] =
          (sums[slot] * 100U + ADC_BENCH_SCANS_PER_HALF / 2U)
          / ADC_BENCH_SCANS_PER_HALF;
    }

    const k1_voltage_block_t k1_block = {
      .seq = block, .board_ms = now_ms,
      .pa4_x100 = mean_x100[ADC_SLOT_PA4],
      .pb0_x100 = mean_x100[ADC_SLOT_PB0],
      .vrefint_x100 = mean_x100[ADC_SLOT_VREFINT]
    };
    const k1_voltage_report_t previous = k1_monitor.last;
    s_k1_voltage = k1_voltage_update(&k1_monitor, &k1_block, k1_cal);
    static bool enc_started = false;
    if (!enc_started) {
      if (HAL_TIM_Encoder_Start(&htim3, TIM_CHANNEL_ALL) != HAL_OK ||
          HAL_TIM_Encoder_Start(&htim5, TIM_CHANNEL_ALL) != HAL_OK) {
        fault = "encoder_start";
        break;
      }
      enc_started = true;
    }

    uint32_t enc_ms = HAL_GetTick();
    uint32_t raw3 = __HAL_TIM_GET_COUNTER(&htim3);
    uint32_t raw5 = __HAL_TIM_GET_COUNTER(&htim5);
    int enc_len = snprintf(line, sizeof(line),
                           "ENC,seq=%lu,t_ms=%lu,tim3=%lu,tim5=%lu\r\n",
                           (unsigned long)block, (unsigned long)enc_ms,
                           (unsigned long)raw3, (unsigned long)raw5);
    if (enc_len <= 0 || (size_t)enc_len >= sizeof(line) ||
        HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)enc_len, 20U) != HAL_OK) {
      fault = "encoder_uart";
      break;
    }


    int len = snprintf(line, sizeof(line),
                       "ADC_BLOCK,seq=%lu,ms=%lu,pa4_x100=%lu,vrefint_x100=%lu,"
                       "pb0_x100=%lu,pc0_x100=%lu,pc1_x100=%lu,"
                       "pc2_x100=%lu,pc3_x100=%lu,valid=1\r\n",
                       (unsigned long)block, (unsigned long)now_ms,
                       mean_x100[ADC_SLOT_PA4], mean_x100[ADC_SLOT_VREFINT],
                       mean_x100[ADC_SLOT_PB0], mean_x100[ADC_SLOT_PC0],
                       mean_x100[ADC_SLOT_PC1], mean_x100[ADC_SLOT_PC2],
                       mean_x100[ADC_SLOT_PC3]);

    if (len <= 0 || (size_t)len >= sizeof(line) ||
        HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)len, 20U) != HAL_OK) {
      fault = "uart";
      break;
    }

    enum {
    	TEMP_BLOCKS_PER_WINDOW = 10U,
    	TEMP_SAMPLES_PER_WINDOW = TEMP_BLOCKS_PER_WINDOW * ADC_BENCH_SCANS_PER_HALF
    };
    static uint32_t temp_blocks = 0U;
    static uint32_t pc2_sum = 0U;
    static uint32_t pc3_sum = 0U;

    if (now_ms - last_ms != 100U) {
    	temp_blocks = 0U;
    }
    if (temp_blocks == 0U) {
    	pc2_sum = 0U;
    	pc3_sum = 0U;
    }

    pc2_sum += sums[ADC_SLOT_PC2];
    pc3_sum += sums[ADC_SLOT_PC3];
    ++temp_blocks;

    if (temp_blocks == TEMP_BLOCKS_PER_WINDOW) {
    	const uint32_t pc2_x100 =
    			(pc2_sum * 100U + TEMP_SAMPLES_PER_WINDOW / 2U) / TEMP_SAMPLES_PER_WINDOW;
    	const uint32_t pc3_x100 =
    			(pc3_sum * 100U + TEMP_SAMPLES_PER_WINDOW / 2U) / TEMP_SAMPLES_PER_WINDOW;

    	len = snprintf(line, sizeof(line),
    			"TEMP_AVG,seq=%lu,ms=%lu,pc2_x100=%lu,pc3_x100=%lu,valid=1\r\n",
				(unsigned long)block, (unsigned long)now_ms,
				(unsigned long)pc2_x100, (unsigned long)pc3_x100);
    	if (len <= 0 || (size_t)len >= sizeof(line) ||
    			HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)len, 20U) != HAL_OK) {
    		fault = "uart";
    		break;
    	}
    	temp_blocks = 0U;
    }

    imu_boot_emit(block);
    if (!k1_emit_change(&previous, &k1_monitor.last, line, sizeof(line))) {
      fault = "k1_uart";
      break;
    }
    last_block = block;
    last_ms = now_ms;
  }

  s_k1_voltage = k1_voltage_fault(&k1_monitor, s_adc_dma_completed_blocks,
                                  HAL_GetTick(), fault);
  (void)HAL_TIM_Base_Stop(&htim2);
  (void)HAL_ADC_Stop_DMA(&hadc1);

  int len = snprintf(line, sizeof(line), "ADC_BLOCK,valid=0,reason=%s\r\n", fault);
  if (len > 0 && (size_t)len < sizeof(line) &&
      HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)len, 20U) == HAL_OK) {
    (void)k1_emit_change(NULL, &k1_monitor.last, line, sizeof(line));
  }
  Error_Handler();
#endif
#if TMR_SENSOR_LINK_BENCH_ENABLED && !TMR_DRIVE_LINK_ENABLED
  motor_output_stop_all();
#else
  if (motor_output_init(&htim4) != HAL_OK){
    Error_Handler();
  }
#endif

  __HAL_TIM_SET_COUNTER(&htim3, 32768U);
  __HAL_TIM_SET_COUNTER(&htim5, 0x80000000U);

  if (HAL_TIM_Encoder_Start(&htim3, TIM_CHANNEL_ALL) != HAL_OK){
    Error_Handler();
  }

  if (HAL_TIM_Encoder_Start(&htim5, TIM_CHANNEL_ALL) != HAL_OK){
    Error_Handler();
  }

  encoder_init_ms = HAL_GetTick();

  if (!encoder_speed_init(
      &s_encoder_tim3,
      ENCODER_COUNTER_WIDTH_16,
      __HAL_TIM_GET_COUNTER(&htim3),
      encoder_init_ms,
      ENCODER_SPEED_SAMPLE_PERIOD_MS
  )){
    Error_Handler();
  }

  if (!encoder_speed_init(
      &s_encoder_tim5,
      ENCODER_COUNTER_WIDTH_32,
      __HAL_TIM_GET_COUNTER(&htim5),
      encoder_init_ms,
      ENCODER_SPEED_SAMPLE_PERIOD_MS
  )){
    Error_Handler();
  }

  if (
    encoder_speed_wrap_self_test() &&
    encoder_millirpm_self_test()
  ){
    static uint8_t pass_message[] =
      "ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n";

    (void)HAL_UART_Transmit(
      &huart2,
      pass_message,
      (uint16_t)(sizeof(pass_message) - 1U),
      50U
    );
  } else {
    static uint8_t fail_message[] =
      "ENC_SELF_TEST,wrap_or_millirpm=FAIL\r\n";

    (void)HAL_UART_Transmit(
      &huart2,
      fail_message,
      (uint16_t)(sizeof(fail_message) - 1U),
      50U
    );

    Error_Handler();
  }
#if TMR_GYRO_STREAM_ENABLED
  if (gyro_stream_enabled) {
    HAL_NVIC_SetPriority(I2C1_EV_IRQn, 1U, 0U);
    HAL_NVIC_SetPriority(I2C1_ER_IRQn, 1U, 0U);
    HAL_NVIC_EnableIRQ(I2C1_ER_IRQn);
    HAL_NVIC_EnableIRQ(I2C1_EV_IRQn);
  } else {
    link_error = wait_error != NULL ? wait_error : "set_tx_fail";
  }
#endif
  uart_mvp_init(&huart1);
  uart_mvp_start_rx();
#if TMR_K1_RUNTIME_ENABLED
  k1_service_start();
#endif
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
    encoder_sample_and_publish();
    motor_output_pin_test_process();
#if TMR_LINK_DIAGNOSTICS_ENABLED
    link_measure_gaps();
#endif
#if TMR_DRIVE_LINK_ENABLED
    air48_preempt();
    k1_service_poll();
    air48_gyro_ms = gyro_last_report_ms;
#endif
    uart_mvp_process();
#if TMR_GYRO_STREAM_ENABLED
    link_sensor_process(&gyro_last_report_ms);
#endif
#if TMR_K1_RUNTIME_ENABLED && !TMR_DRIVE_LINK_ENABLED
    k1_service_poll();
#endif
#if TMR_LINK_DIAGNOSTICS_ENABLED
    link_diagnostics_process();
#endif
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Configure the main internal regulator output voltage
  */
  __HAL_RCC_PWR_CLK_ENABLE();
  __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE3);

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSI;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSI;
  RCC_OscInitStruct.PLL.PLLM = 16;
  RCC_OscInitStruct.PLL.PLLN = 336;
  RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV4;
  RCC_OscInitStruct.PLL.PLLQ = 2;
  RCC_OscInitStruct.PLL.PLLR = 2;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV2;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_2) != HAL_OK)
  {
    Error_Handler();
  }
}

/* USER CODE BEGIN 4 */
#if TMR_ADC_BENCH_ENABLED || TMR_K1_RUNTIME_ENABLED
static void adc_block_complete(ADC_HandleTypeDef *hadc, uint32_t half)
{
  if (hadc == &hadc1 && (hadc->DMA_Handle->Instance->CR & DMA_SxCR_EN) != 0U) {
#if TMR_K1_RUNTIME_ENABLED
    s_k1_irq_ms = HAL_GetTick();
    s_k1_irq_half = half;
#else
    (void)half;
#endif
    ++s_adc_dma_completed_blocks;
  }
}

void HAL_ADC_ConvHalfCpltCallback(ADC_HandleTypeDef *hadc)
{
  adc_block_complete(hadc, 0U);
}

void HAL_ADC_ConvCpltCallback(ADC_HandleTypeDef *hadc)
{
  adc_block_complete(hadc, 1U);
}
#endif

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart){
  uart_mvp_on_rx_complete(huart);
}

void HAL_UART_ErrorCallback(UART_HandleTypeDef *huart){
  uart_mvp_on_uart_error(huart);
}

void HAL_UART_TxCpltCallback(UART_HandleTypeDef *huart){
  uart_mvp_on_tx_complete(huart);
}
/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
#if MOTOR_FAULT_INJECTION_TEST_ENABLED
  HAL_GPIO_WritePin(
    LD2_GPIO_Port,
    LD2_Pin,
    GPIO_PIN_SET
  );
#endif

  motor_output_stop_all();
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}
#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
