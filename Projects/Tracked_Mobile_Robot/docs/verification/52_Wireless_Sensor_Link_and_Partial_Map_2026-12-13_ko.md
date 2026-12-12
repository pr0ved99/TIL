# 52 · 무선 센서 전달과 첫 부분 지도

**12/13 판정**　정지 상태에서 USB와 Wi-Fi로 받은 자이로 352개가 일치했다. 실물 세 센서의 무선 동시 수신, 구동 중 시간 정합과 방 전체 지도는 미검증이다.

[그림 교재 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Sensor_Link_ko.pdf) · [직접 풀기](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Sensor_Link_ko.html) · [노션 학습 기록](https://app.notion.com/p/434a7326f87b81afa10ec1511ea67a29) · [벤치 중단 상태](../progress/2026-12-13_progress.md)

## 같은 로봇을 서로 다른 구성으로 시험했다

| 시험 | 입력과 실제 경로 | 확인한 범위 |
| --- | --- | --- |
| BNO085 기동 | 기동 알림 → STM32 설정 요청 → 응답 → 각속도 | [실패 회차](../../assets/logs/sensor_design/2026-12-12_bno085/hub_reconnect_run01/README.md)에서 191 ms에 전송한 뒤 첫 표본 대기 시간 초과. [수정 뒤 1회](../../assets/logs/sensor_design/2026-12-12_bno085/ready_cold_usb_run01/uart.log)·[2회](../../assets/logs/sensor_design/2026-12-12_bno085/ready_cold_usb_run02/uart.log)에서 각각 699 ms에 첫 표본. 원인 단정과 장기 신뢰성 평가는 보류 |
| 엔코더 부호 | 좌우 한쪽씩 손회전 → ST-LINK → ROS 2 | 왼쪽 +1,022와 오른쪽 +1,075, 각 반대쪽은 0. [측정 구간과 한계](../../assets/logs/ros2/2026-12-12_encoder_usb_bench/README.md) |
| 실물 EKF | USB 엔코더의 전진 속도 + USB IMU Z 각속도 | 손회전 구간 바퀴 기준 방향각은 0°, EKF는 +1.36°에서 +29.36°로 증가. [좌우 회전](../../assets/logs/ros2/2026-12-12_chassis_ekf/live_run01/README.md) |
| 스캔과 자세 | USB 기반 EKF + Wi-Fi C1, 290스캔 | [손회전 전후 최근접점 중앙값](../../assets/logs/ros2/2026-12-12_c1_wifi_ekf/run02/README.md) 10.49 → 4.73 cm. 차체가 살짝 움직였고 실제 이동량은 미측정 |
| 부분 지도 | 위 기록 재생 → slam_toolbox → 파일 저장 → map_server | [86 × 62셀 전체 일치](../../assets/logs/ros2/2026-12-12_c1_partial_map/run01/README.md). 방 치수나 위치 정확도 판정은 남았다 |
| WASD | 저장된 브라우저 코드 + 모의 WebSocket | [키보드 13사례와 기존 검사](../../assets/logs/wifi_link/2026-12-12_wasd_saved_pc/pc_checks.txt). 기존 버튼 주행과 별개로 키 해제·창 전환·통신 유실의 실물 정지 확인 필요 |

[손회전 전후 지도 겹침](../../assets/logs/ros2/2026-12-12_c1_wifi_ekf/run02/scan_overlay.png) · [저장한 부분 지도](../../assets/logs/ros2/2026-12-12_c1_partial_map/run01/partial_map.pgm) · [RViz](../../assets/logs/ros2/2026-12-12_c1_partial_map/run01/rviz_map.png)

## C1 매 회전 송신 설정

[ESP 설정](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2940-L2945)과 [PC 수신기](../../05_ROS2_Integration/bench/rplidar_c1/live_esp_frame.py)를 기준으로 각 로그의 첫 발행과 마지막 발행 사이를 집계했다.

| 회차 | PC 발행 수 | 평균 Hz | 중간에 빠진 순번 수 | 최대 발행 간격 |
| --- | ---: | ---: | ---: | ---: |
| [단독 1](../../assets/logs/ros2/2026-12-12_c1_wifi_10hz/run01/bridge.txt) | 1,195 | 9.862 | 19 | 1,086.252 ms |
| [단독 2](../../assets/logs/ros2/2026-12-12_c1_wifi_10hz/run02/bridge.txt) | 1,254 | 9.943 | 8 | 640.826 ms |
| [수신 전용 대시보드 동시](../../assets/logs/ros2/2026-12-12_c1_wifi_dashboard/run01/measurements.json) | 1,207 | 9.719 | 37 | 633.486 ms |

평균은 (발행 수 − 1) / 경과 초, 빠진 순번 수는 마지막 순번 − 첫 순번 + 1 − 발행 수다. 원문에 남지 않은 순번만으로 센서 손실, ESP 처리 부하, 무선 지연의 기여도를 구분할 수 없다. 대시보드 회차는 STM UART가 비활성인 MONITOR 설정이었다.

## SENSOR-LINK · 구동 없이 한 단계씩 대조

| 단계 | 추가한 경로 | 통과 근거 |
| --- | --- | --- |
| [01](../../assets/logs/sensor_design/2026-12-13_sensor_link_01/README.md) | STM32 센서 처리와 UART 주기 측정 | USB에서 엔코더와 자이로를 동시 확인 |
| [02](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/README.md) | ESP UART1과 공유기 | 기동 응답과 고유 엔코더 353개, 10.000 Hz |
| [03](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/README.md) | 자이로를 USB와 Wi-Fi로 동시 수신 | 35.018초간 상태 585개 중 반복 233개, USB와 자이로 352쌍 일치. TEL 352개 연속. 스캔 요청과 주행 없음 |

[저장된 빌드 식별 정보](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/build_final.json)와 사용자 플래시 보고를 기준으로 한다. 플래시 전체 읽기 대조는 하지 않았다. STM32는 `TMR_SENSOR_LINK_BENCH_ENABLED=1U`, ESP는 모드 3과 STM UART 활성이다. ESP 기동 응답과 구동 허가는 별개다. 정지 시험에서 STM32는 FAULT / ESTOP_ACTIVE를 유지했다.

### 다음 수신기의 검증 문제

| 원문 | 처리 기준 |
| --- | --- |
| [365~372행](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/status.ndjson.gz) | 365행 다음에는 367·368·370·372행만 새 자이로다. 404.643 ms 공백 뒤 7개가 0.883 ms 안에 도착해도 STM32 간격 100 ms를 보존한다. 밀린 값을 최신 측정으로 발행하지 않는다 |
| [기동과 순번](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/README.md) | 첫 18개는 rx_ms가 55로 같다. 개별 시각을 추측하지 않는다. 재기동과 255 → 0 순환을 구분하고 이전 상태를 새 기동과 합치지 않는다 |
| [ESP와 PC의 시각 차이](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/timing.json) | ESP의 age_ms에는 이후 PC 대기 시간이 없다. 지연에 따른 보류·재개 조건을 PC에서 정하고 시험한다 |

마감 시 저장본 PC 검사 5종과 두 비교 스크립트를 실행했다. 임시 복사본에서 재생한 `summary.json`과 `timing.json`은 저장본과 바이트 단위로 일치했다. [검사 안내](../../03_Firmware/tests/README.md) · [첫 표본 해설](../../03_Firmware/tests/bno085_ready_before_set_feature_ko.md)
