# STM32 USB 엔코더·자이로 벤치

**12/13 이력 안내**　USB 기반 EKF와 C1 손회전 결과를 확인했다. 마지막 실행은 무구동 센서 통신 구성이다. [측정과 재개점](../../../docs/progress/2026-12-13_progress.md) 아래는 적용 당시 기록이다. 재입력할 필요가 없다.

NUCLEO의 ST-LINK USB 한 포트에서 좌우 엔코더와 BNO085 자이로를 함께 읽어 ROS 2로 전달한다. ESP에는 기존 C1 Wi-Fi 스캔 전용 이미지가 있다. STM32의 TIM3은 차량 왼쪽, TIM5는 오른쪽이다. 엔코더 부호는 PC에서 왼쪽만 한 번 반전한다. [좌우 손회전 실측](../../../docs/verification/29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md)

## STM32에 입력할 블록

[main.c](../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c)의 `#if TMR_ADC_BENCH_ENABLED` 구간에서 `"ADC_BLOCK,seq=%lu,ms=%lu,pa4_x100=...`를 찾는다. 바로 위의 `int len = snprintf(line, sizeof(line),` **앞**에 다음 블록을 한 번 삽입한다. 앞쪽 ADC 샘플 복사·유효성 검사와 뒤쪽 ADC 출력은 그대로 둔다.

```c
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
```

첫 유효 ADC 블록에서 두 타이머의 엔코더 입력을 시작한다. 이후 블록마다(명목 100 ms) STM32 시각과 두 카운터 원값을 USART2/ST-LINK로 보낸다. 시작·출력 오류는 기존 벤치 오류 처리로 전달한다. 이 루프에는 모터 PWM 시작이나 구동 명령 처리가 없다.

## PC에서 읽는 법

사용자가 보드 입력·빌드·플래시를 마치고 USB 벤치 전원 구성을 확인한 뒤 쓴다. 프로젝트 루트에서 `port:=`에는 NUCLEO의 실제 ST-LINK VCP 경로를 넣는다.

```bash
source /opt/ros/jazzy/setup.bash
ROS_DOMAIN_ID=179 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ros2 launch 05_ROS2_Integration/bench/encoder_odom/live.launch.py port:=/dev/serial/by-id/usb-STMicroelectronics_STM32_STLink_066AFF495051727187255228-if02
```

브리지는 115200 8N1에서 `ENC`와 `IMU_GYRO,rx_ms=…` 줄을 읽는다. 두 토픽의 ROS 헤더에는 각각 PC가 해당 줄을 처리한 시각을 쓴다.

- **엔코더**의 첫 표본은 카운터 기준점이다. 연속 두 표본부터 `/odom`, `odom → base_footprint` TF 및 `/joint_states`를 발행한다. 속도 계산에는 STM32의 표본 간 시간을 쓴다. 중복은 건너뛰고 수신 단절·리셋·순번 누락 구간을 가로지르는 변위는 적분하지 않는다.
- **자이로**는 각 표본을 `sensor_msgs/msg/Imu`로 `/imu/data`에 발행한다. 프레임은 `imu_link`이고 X·Y·Z는 센서 축 그대로 mrad/s에서 rad/s로 환산한다. 자세와 선가속도는 해당 공분산 첫 원소를 −1로 표시한다. 각속도 공분산은 미측정이므로 모두 0이다. 차체에 장착한 축 방향은 실물 회전으로 따로 확인한다.

## 확인 결과와 실물 판정 기준

12/12 PC 시험에서 가상 시리얼 포트에 ADC·IMU 줄과 ENC 줄을 섞어 넣었다. 양쪽 전진 입력에서 `/odom`의 x가 증가했고, 오른쪽만 전진시켰을 때 각속도 z가 양수였다. 같은 표본의 TF와 관절 상태도 수신했다. 카운터와 시각의 순환, 중복, 순번 누락, 손상된 줄, 수신 중단 뒤 재개를 확인했다. 시험 중 PC가 시리얼로 송신한 데이터는 0바이트였다.

12/12 허브 냉기동 2회차의 UART 원문을 MCU 시각 간격에 맞춰 가상 시리얼 포트에 재생했다. 실제 브리지의 ROS 출력을 구독해 저장한 결과, 자이로 235개(ROS 헤더 기준 평균 10.00 Hz)의 세 축 705개가 원본의 단위 환산값과 모두 일치했다. 엔코더 238개 중 첫 기준점을 제외한 237개가 `/odom`, `/joint_states`, TF에 각각 도착했고 차체 정지값을 유지했다. [UART 원문](../../../assets/logs/sensor_design/2026-12-12_bno085/ready_cold_usb_run02/uart.log) · [재생 검증 결과](../../../assets/logs/ros2/2026-12-12_encoder_imu_uart_replay/result.json) · [수신한 ROS bag](../../../assets/logs/ros2/2026-12-12_encoder_imu_uart_replay/rosbag)

실물 판정은 따로 한다. 정지 상태에서 순번·시각은 증가하고 양쪽 카운터와 RViz 자세는 일정해야 한다. 이후 좌우 궤도를 개별적으로 손으로 전진 방향으로 돌릴 때 왼쪽은 TIM3 감소, 오른쪽은 TIM5 증가이며 반대쪽 카운터는 일정해야 한다. 이 조건과 ROS 출력이 모두 맞으면 실시간 엔코더 수신을 통과로 기록한다. 이 확인에서 표시하는 자세는 바퀴 회전으로 계산한 값이다.

## 전진 속도와 자이로를 결합한 실물 EKF

위 실행 명령에 `mode:=ekf`를 추가하면 RViz의 고정 좌표계 `odom`에서 차체의 추정 방향을 볼 수 있다. 창 없이 기록할 때는 `rviz:=false`를 추가한다.

| 모드 | 바퀴 오도메트리 | RViz가 읽는 `/odom`과 `odom → base_footprint` TF 발행자 |
| --- | --- | --- |
| `encoder` (기본) | `/odom` | STM32 USB 브리지 |
| `ekf` | `/wheel/odom` | `ekf_filter_node` |

실물 모드는 PC 시계를 쓰고 기존 2차원 EKF 설정에서 바퀴의 전진 속도와 IMU의 Z축 각속도를 결합한다. 이번 벤치에서 입력 오차의 표준편차는 전진 속도 0.05 m/s, 자이로 각 축 0.02 rad/s로 가정했다. 실차 주행에서 보정할 값이다. 방향은 시작 자세를 기준으로 한 상대각이며, 정지 중 자이로 편향도 누적될 수 있다. [사용한 EKF 설정](../../src/tmr_sim/config/ekf.yaml)

12/12 손회전 CSV의 두 동작 구간에서 센서값과 표본 간격을 재생했다. 자이로 각속도는 원래 측정값을 사용했고, 원본에서 전진·회전 속도가 모두 0인 바퀴 입력은 고정 카운터로 재구성했다. EKF 방향 변화는 왼쪽 +33.94°, 오른쪽 −45.06°였다. 자이로 적분과 같은 회전 방향이었고 두 구간의 필터 출력과 같은 시각의 TF 방향이 모두 일치했다. 각도를 독립적으로 실측하지 않았다. 별도 합성 전진 입력에서는 필터 위치가 0.025 m 변했다. [원래 손회전 기록](../../../assets/logs/ros2/2026-12-12_imu_chassis_yaw/run01) · [재생 결과](../../../assets/logs/ros2/2026-12-12_chassis_ekf/replay_run01/result.json)

## Wi-Fi C1과 EKF를 같은 RViz에서 보기

프로젝트 루트에서 다음과 같이 실행한다. STM32 USB 브리지가 엔코더와 자이로를 읽고, RViz는 `odom`에 고정해 `/c1_live/scan`과 차체를 함께 표시한다. ESP의 첫 스캔 요청으로 약 60초의 측정이 시작되므로 RViz와 기록기를 먼저 준비할 수 있다.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=88 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
ros2 launch 05_ROS2_Integration/bench/rplidar_c1/ekf_scan.launch.py port:=/dev/serial/by-id/usb-STMicroelectronics_STM32_STLink_066AFF495051727187255228-if02
```

C1 전원과 기록 준비가 끝나면 같은 ROS 환경의 두 번째 터미널에서 `python3 05_ROS2_Integration/bench/rplidar_c1/live_esp_frame.py "http://${esp_ip}/c1/scan"`을 실행한다. `esp_ip`에는 공유기가 ESP에 할당한 주소를 사용한다. 준비된 상태에서 한 번에 시작할 때는 위 launch에 `scan_url:="http://${esp_ip}/c1/scan"`을 추가한다.

차체를 제자리에서 돌리기 전과 멈춘 뒤, 고정된 벽의 점들이 `odom`의 같은 위치에 겹치는지 본다. 실제 차체가 회전 중에 평행 이동하면 수동 벤치의 엔코더가 그 이동을 반영하지 못할 수 있다. 스캔 헤더는 PC 수신 시각이므로 회전 중의 어긋남과 정지 후의 어긋남을 구분해서 기록한다.
