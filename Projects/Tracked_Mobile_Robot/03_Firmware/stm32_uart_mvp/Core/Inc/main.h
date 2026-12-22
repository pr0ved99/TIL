/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.h
  * @brief          : Header for main.c file.
  *                   This file contains the common defines of the application.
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

/* Define to prevent recursive inclusion -------------------------------------*/
#ifndef __MAIN_H
#define __MAIN_H

#ifdef __cplusplus
extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/
#include "stm32f4xx_hal.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */

/* USER CODE END Includes */

/* Exported types ------------------------------------------------------------*/
/* USER CODE BEGIN ET */

/* USER CODE END ET */

/* Exported constants --------------------------------------------------------*/
/* USER CODE BEGIN EC */

/* USER CODE END EC */

/* Exported macro ------------------------------------------------------------*/
/* USER CODE BEGIN EM */

/* USER CODE END EM */

/* Exported functions prototypes ---------------------------------------------*/
void Error_Handler(void);

/* USER CODE BEGIN EFP */

/* USER CODE END EFP */

/* Private defines -----------------------------------------------------------*/
#define B1_Pin GPIO_PIN_13
#define B1_GPIO_Port GPIOC
#define USART_TX_Pin GPIO_PIN_2
#define USART_TX_GPIO_Port GPIOA
#define USART_RX_Pin GPIO_PIN_3
#define USART_RX_GPIO_Port GPIOA
#define LD2_Pin GPIO_PIN_5
#define LD2_GPIO_Port GPIOA
#define IMU_INT_Pin GPIO_PIN_1
#define IMU_INT_GPIO_Port GPIOB
#define ESTOP_SENSE_Pin GPIO_PIN_7
#define ESTOP_SENSE_GPIO_Port GPIOC
#define MOTOR_LEFT_DIR_Pin GPIO_PIN_8
#define MOTOR_LEFT_DIR_GPIO_Port GPIOC
#define MOTOR_RIGHT_DIR_Pin GPIO_PIN_9
#define MOTOR_RIGHT_DIR_GPIO_Port GPIOC
#define TMS_Pin GPIO_PIN_13
#define TMS_GPIO_Port GPIOA
#define TCK_Pin GPIO_PIN_14
#define TCK_GPIO_Port GPIOA
#define SWO_Pin GPIO_PIN_3
#define SWO_GPIO_Port GPIOB
#define MOTOR_LEFT_PWM_Pin GPIO_PIN_6
#define MOTOR_LEFT_PWM_GPIO_Port GPIOB
#define MOTOR_RIGHT_PWM_Pin GPIO_PIN_7
#define MOTOR_RIGHT_PWM_GPIO_Port GPIOB

/* USER CODE BEGIN Private defines */
/* C-24 measures K1 with drive inhibited. C-20 uses only the ADC bench. */
#define TMR_ADC_BENCH_ENABLED         0U
#define TMR_K1_RUNTIME_ENABLED        1U
#define TMR_SENSOR_LINK_BENCH_ENABLED 1U
#define TMR_DUTY_BENCH_ENABLED        0U
#define TMR_GYRO_STREAM_ENABLED       1U /* BNO085 to ESP32 over USART1. */
#define TMR_LINK_DIAGNOSTICS_ENABLED  1U /* Timing and runtime USB traces. */

#if !defined(TMR_SENSOR_LINK_BENCH_ENABLED) || !defined(TMR_GYRO_STREAM_ENABLED) || \
    !defined(TMR_LINK_DIAGNOSTICS_ENABLED)
#error "Missing sensor link setting"
#endif
/* USER CODE END Private defines */

#ifdef __cplusplus
}
#endif

#endif /* __MAIN_H */
