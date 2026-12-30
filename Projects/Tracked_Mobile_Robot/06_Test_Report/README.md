# 시험 보고서 위치

**12/31 · [검증 71 · 명령 경로와 정지](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　브라우저에서 ROS 2 좌우 0 인계, 별도 우회전 2초와 정지를 실측했다. 단독 주행의 최종 PC 반납 회신은 모의 시험까지다.

**12/30 · [검증 70](../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　PI 우회전·직진 실측과 범용 목표 337쌍 및 송신 검사 결과를 나눴다. 실물 ROS 2 목표 전송은 미검증이다.

**12/29 · [검증 69](../docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[카펫 회차표](../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/trials.csv)와 [설치 식별값](../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/build.json). 정지 증거는 16회, STM32 종료 사유가 있는 회차는 6회다.

**12/28 · [검증 68](../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[C-78 실측](../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/README.md) · [C-85 구동 이력 재생](../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/README.md) · [C-88 PC 검사](../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/README.md). 마지막 설치판과 PC에서 검증한 소스의 범위를 구분했다.

**12/27 · [검증 67](../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　[12/26 엔코더 채널 교환](../assets/logs/pcb_design/2026-12-22_first_board/air_after_c60/README.md)과 [12/27 정지 확인](../assets/logs/pcb_design/2026-12-22_first_board/air_left_c69/README.md)을 연결했다. 선택 승인과 실제 움직임, 제동 시간의 근거를 구분한다.

[12/26 검증 66](../docs/verification/66_RevA3_C50_2026-12-26_ko.md)은 B+선 복원과 보호 범위를, [C-51](../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/README.md)은 K1 전환 중 무입력 정지를 다룬다. [재생 화면](../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/monitor.html)

[12/24 검증 65](../docs/verification/65_RevA3_C49_2026-12-24_ko.md)는 1호 센서 장착, 정지 상태의 통신, C-48 설치와 재기동 판정을 묶었다. 12/24 당시에는 C-49b까지 실측했고 C-49c는 PC에서만 검사했다.

[12/23 검증 60](../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md)은 1호의 전압·전류 실측과 다음 온도 검토를 다룬다. [C-31 원본과 환산 근거](../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)에서 정방향 재측정과 역방향 비교를 구분한다.

실물 시험의 요구사항, 시험별 판정과 원본 근거는 [검증 보고서 색인](../docs/verification/README.md)에서 찾는다. ROS 2 시뮬레이션은 [실행 안내](../05_ROS2_Integration/README.md)와 [날짜별 측정 자료](../assets/logs/ros2/)에 기록한다.

12/12 실물 센서 시험은 [C1 공유기 경유 스캔·RViz 거리와 왼쪽 축](../docs/progress/2026-12-12_progress.md)이다. 하위 보드의 [BNO085 기동 비교](../docs/progress/2026-12-09_progress.md)와 [7채널 ADC와 원형 DMA](../docs/verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md)에도 원본이 있다.
