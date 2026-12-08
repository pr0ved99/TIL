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
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
#define TMR_ADC_BENCH_ENABLED	1U
/* Output-shaft count, calibrated with STM32 quadrature x4 decoding. */
#define ENCODER_COUNTS_PER_OUTPUT_REV       1560U
#define MOTOR_OUTPUT_PIN_TEST_ENABLED       0U
#define MOTOR_FAULT_INJECTION_TEST_ENABLED  0U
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
#if TMR_ADC_BENCH_ENABLED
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

static void encoder_speed_log_process(void){
    uint32_t now_ms = HAL_GetTick();
    uint32_t raw3;
    uint32_t raw5;
    int64_t left_raw_count;
    int64_t right_count;
    bool valid;

    /* Name retained for the existing loop call; runtime USB logging removed. */
    if ((uint32_t)(now_ms - s_encoder_last_publish_ms) <
        ENCODER_COUNT_SAMPLE_PERIOD_MS){
        return;
    }
    s_encoder_last_publish_ms = now_ms;
    raw3 = __HAL_TIM_GET_COUNTER(&htim3);
    raw5 = __HAL_TIM_GET_COUNTER(&htim5);
    (void)encoder_speed_update(&s_encoder_tim3, raw3, now_ms);
    (void)encoder_speed_update(&s_encoder_tim5, raw5, now_ms);

    valid = encoder_speed_snapshot(&s_encoder_tim3, raw3, &left_raw_count) &&
        encoder_speed_snapshot(&s_encoder_tim5, raw5, &right_count) &&
        left_raw_count != INT64_MIN;
    uart_mvp_set_encoder_sample(
        encoder_cps_to_i32(-s_encoder_tim3.counts_per_second),
        encoder_cps_to_i32(s_encoder_tim5.counts_per_second),
        valid ? -left_raw_count : 0,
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
#if TMR_ADC_BENCH_ENABLED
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

/* 한 번 호출할 때 패킷 하나까지 수신하고 자이로 한 줄까지 출력한다. */
static const char *imu_poll_gyro(uint32_t *last_report_ms)
{
  static uint8_t packet[276];
  static uint16_t cursor, end;
  static uint32_t rx_ms;

  if (cursor == end) {
    uint8_t header[4];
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
    /* 두 번째 읽기에도 4바이트 헤더가 붙는다. 길이와 채널을 대조한다. */
    if (HAL_I2C_Master_Receive(&hi2c1, 0x4BU << 1, packet, length, 35U) != HAL_OK) {
      return "payload_read";
    }
    if (imu_packet_length(packet) != length || packet[2] != header[2]) {
      return "header_mismatch";
    }
    if (header[2] != 3U) {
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

    char line[112];
    int n = snprintf(line, sizeof line,
                     "IMU_GYRO,rx_ms=%lu,seq=%u,x_mrad_s=%ld,y_mrad_s=%ld,z_mrad_s=%ld\r\n",
                     (unsigned long)rx_ms, (unsigned)report[1],
                     imu_gyro_mrad_s(report + 4), imu_gyro_mrad_s(report + 6),
                     imu_gyro_mrad_s(report + 8));
    if (n <= 0 || (size_t)n >= sizeof line ||
        HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)n, 15U) != HAL_OK) {
      return "uart_write";
    }
    cursor += 10U;
    *last_report_ms = rx_ms;
    break;
  }
  return NULL;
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
#if TMR_ADC_BENCH_ENABLED
  uint32_t wait_start = HAL_GetTick();
  GPIO_PinState imu_int;
  char imu_line[64];
  int imu_len;

  do {
    imu_int = HAL_GPIO_ReadPin(IMU_INT_GPIO_Port, IMU_INT_Pin);
  } while (imu_int == GPIO_PIN_SET && HAL_GetTick() - wait_start < 500U);

  if (imu_int == GPIO_PIN_SET) {
    imu_len = snprintf(imu_line, sizeof imu_line, "IMU_PKT,INT_TIMEOUT\r\n");
  } else {
    static uint8_t packet[276];
    HAL_StatusTypeDef status = HAL_I2C_Master_Receive(
        &hi2c1, 0x4BU << 1, packet, sizeof packet, 100U);

    if (status != HAL_OK) {
      imu_len = snprintf(imu_line, sizeof imu_line,
                         "IMU_PKT,READ_FAIL=%u\r\n", (unsigned)status);
    } else {
      unsigned length = ((unsigned)(packet[1] & 0x7FU) << 8) | packet[0];
      unsigned continuation = (unsigned)packet[1] >> 7;

      if (length == sizeof packet && continuation == 0U) {
        imu_len = snprintf(imu_line, sizeof imu_line,
                           "IMU_PKT,len=%u,ch=%u,seq=%u,data0=%02X\r\n",
                           length, (unsigned)packet[2], (unsigned)packet[3],
                           (unsigned)packet[4]);
      } else {
        imu_len = snprintf(imu_line, sizeof imu_line,
                           "IMU_PKT,OTHER,len=%u,ch=%u,cont=%u\r\n",
                           length, (unsigned)packet[2], continuation);
      }
    }
  }

  if (imu_len > 0 && (size_t)imu_len < sizeof imu_line) {
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)imu_line, (uint16_t)imu_len, 20U);
  }

  uint8_t gyro_request[] = {
      0x15, 0x00, 0x02, 0x00,  /* 21바이트, 제어 채널 2, 첫 송신 순번 0 */
      0xFD, 0x02,              /* Set Feature, 보정된 자이로 */
      0x00, 0x00, 0x00,        /* 기능 플래그, 변화량 기준 */
      0xA0, 0x86, 0x01, 0x00,  /* 보고 주기 100,000 us */
      0x00, 0x00, 0x00, 0x00,  /* 여러 샘플을 모아 보내는 지연 시간 0 */
      0x00, 0x00, 0x00, 0x00   /* 센서별 추가 설정 0 */
  };

  HAL_StatusTypeDef gyro_tx = HAL_I2C_Master_Transmit(
      &hi2c1, 0x4BU << 1, gyro_request, sizeof gyro_request, 100U);

  if (gyro_tx == HAL_OK) {
    imu_len = snprintf(imu_line, sizeof imu_line, "IMU_GYRO,TX_OK\r\n");
  } else {
    imu_len = snprintf(imu_line, sizeof imu_line,
                       "IMU_GYRO,TX_FAIL=%u\r\n", (unsigned)gyro_tx);
  }

  if (imu_len > 0 && (size_t)imu_len < sizeof imu_line) {
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)imu_line,
                            (uint16_t)imu_len, 20U);
  }

  bool gyro_stream_enabled = (gyro_tx == HAL_OK);
  uint32_t gyro_last_report_ms = HAL_GetTick();

  uint32_t last_block = 0U;
  uint32_t last_ms = HAL_GetTick();
  const char *fault = NULL;
  char line[192];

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
      if (now_ms - last_ms >= 300U) {
        fault = "block_timeout";
        break;
      }
      if (gyro_stream_enabled && now_ms - last_ms < 35U) {
        const char *reason = imu_poll_gyro(&gyro_last_report_ms);
        if (reason == NULL && HAL_GetTick() - gyro_last_report_ms >= 1000U) {
          reason = "no_report_1s";
        }
        if (reason != NULL) {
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

    last_block = block;
    last_ms = now_ms;
  }

  (void)HAL_TIM_Base_Stop(&htim2);
  (void)HAL_ADC_Stop_DMA(&hadc1);

  int len = snprintf(line, sizeof(line), "ADC_BLOCK,valid=0,reason=%s\r\n", fault);
  if (len > 0 && (size_t)len < sizeof(line)) {
    (void)HAL_UART_Transmit(&huart2, (uint8_t *)line, (uint16_t)len, 20U);
  }
  Error_Handler();
#endif

  if (motor_output_init(&htim4) != HAL_OK){
    Error_Handler();
  }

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
  uart_mvp_init(&huart1);
  uart_mvp_start_rx();
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
    encoder_speed_log_process();
    motor_output_pin_test_process();
    uart_mvp_process();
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
#if TMR_ADC_BENCH_ENABLED
void HAL_ADC_ConvHalfCpltCallback(ADC_HandleTypeDef *hadc)
{
  if (hadc == &hadc1 && (hadc->DMA_Handle->Instance->CR & DMA_SxCR_EN) != 0U) {
    ++s_adc_dma_completed_blocks;
  }
}

void HAL_ADC_ConvCpltCallback(ADC_HandleTypeDef *hadc)
{
  if (hadc == &hadc1 && (hadc->DMA_Handle->Instance->CR & DMA_SxCR_EN) != 0U) {
    ++s_adc_dma_completed_blocks;
  }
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
