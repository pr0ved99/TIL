# 진행 기록

**1/3 마감**　[1월 3일](2027-01-03_progress.md) · [검증 73](../verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)　STM32 단자 복구 후 수동 전진 2초와 정지·반납을 확인했다.

**1/2 마감**　[1월 2일 전체 기록](2027-01-02_progress.md) · [검증 72](../verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)　네 방향·D 해제, Nav2 60 cm 모의 목표 두 건, STM32 빌드·Run까지 구분했다.

[1월 2일 ROS 2 우회전 11차](2027-01-02_progress.md)　2초 시간 종료 후 PC가 정지·반납 회신을 받았다. 10차의 마지막 요청 거절은 재현되지 않았다.

[1월 1일 주행 코드 복습](2027-01-01_progress.md)　[현행 PI 계산 해설](../../03_Firmware/tests/common_drive/drive_pi_walkthrough.md)과 [이름 대조표](../../03_Firmware/TRK183_Drive_Names_ko.md)를 연결하고, 3단계 해설의 코드와 해당 버전의 원문을 대조했다.

[1월 1일 STM32 UART 응답 오류 시험 분리](2027-01-01_progress.md)　통신 시험 13개를 분리하고 PC에서 분리 전후의 응답과 PWM을 비교했다. [시험 목록과 정지 처리 순서](../../03_Firmware/TRK183_Cleanup_Audit_ko.md) 8절

[12월 31일 ROOM-02 재생](../../assets/logs/sensor_design/2026-12-31_drive_room/README.md) · [구간별 비교 화면](../../assets/logs/sensor_design/2026-12-31_drive_room/compare.html)　별도 기록 3건을 평가했다. [첫 목표 경로 대조](../../assets/logs/sensor_design/2026-12-31_drive_route/README.md)와 [지도](../../assets/logs/sensor_design/2026-12-31_drive_route/compare.html)에 실물 기록의 방향 차이를, [진행 기록](2026-12-31_progress.md)에 목표 선정 근거를 남겼다.

[60 cm 목표 주행](../../assets/logs/sensor_design/2026-12-31_drive_goal60/README.md) · [회차별 비교](../../assets/logs/sensor_design/2026-12-31_drive_goal60/compare.html)　Gazebo에서 새 경로로 세 번 모두 도착했다. 차체 중심이 반경 50 mm 안에 멈춘 경우는 두 번이었다.

[Nav2 위치 허용 반경 50·30 mm 비교](../../assets/logs/sensor_design/2026-12-31_drive_goal30/README.md) · [거리와 감속 그래프](../../assets/logs/sensor_design/2026-12-31_drive_goal30/compare.html)　위치 허용 반경을 30 mm로 줄이자 같은 목표에서 가상 차체 오차 중앙값이 49.17 → 25.21 mm가 됐다. [진행 기록](2026-12-31_progress.md)에 설정 확인과 판독 범위를 남겼다.

**12/31 · [오도메트리와 센서 시각](../../assets/logs/sensor_design/2026-12-31_drive_odometry/README.md)**　17건의 좌우 엔코더 순변화를 대조했다. USB에 남은 자이로 515개 중 무선 이력에는 511개가 있었다. [EKF 비교](../../assets/logs/sensor_design/2026-12-31_drive_ekf/README.md)에서 두 시각 기준의 최종 위치 차이는 최대 0.010 mm였다. [우회전 기준점 대조](../../assets/logs/sensor_design/2026-12-31_drive_reference/README.md)와 [진행 기록](2026-12-31_progress.md)에 차체 중앙을 다시 잰 결과와 한계를 남겼다.

**12/31 · [범용 주행 4단계 기록](2026-12-31_progress.md)**　카펫 PI 2초 정상 종료 후 인계 2차에서 337 ms 만에 목표가 만료됐다. [STM32 회신 시각 변경](../../03_Firmware/tests/common_drive/drive_ack_clock.md)과 PC 검사·Debug 빌드 대조를 마쳤다. [STM32 Run 후 USB 준비 잠금](../../assets/logs/sensor_design/2026-12-31_common_drive/ack_clock_idle/README.md)을 확인했다. [인계 3차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)에서 브라우저 두 건 모두 2초 시간 종료, 첫 주행과 같은 기동에서 ROS 2 좌우 0 접수·적용·반납을 확인했다. [ROS 2 단독 우회전 1차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_01/README.md)는 첫 속도 요청이 거절돼 기동하지 않았다. [첫 상태 보고 수정](../../03_Firmware/tests/common_drive/drive_arm_sample.md)과 PC 검사를 마쳤다. [STM32 Run 후 MATCH 208건](../../assets/logs/sensor_design/2026-12-31_common_drive/arm_sample_idle/README.md)을 확인했다. [우회전 2차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_02/README.md)는 PC가 시작 응답 전에 취소했다. [PC 수정](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)과 모의 검사를 마쳤다. [우회전 3차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_03/README.md)에서 첫 속도 접수·2초 우회전·양쪽 정지를 확인했다. 종료 회신보다 상태 보고가 10 ms 먼저 도착해 정상 반납은 실패했다. [STM32 종료 회신 우선 처리](../../03_Firmware/tests/common_drive/drive_off_order.md)를 소스에 반영했고 PC 검사 632건을 통과했다. [STM32 Run 후 MATCH 205건](../../assets/logs/sensor_design/2026-12-31_common_drive/off_order_idle/README.md)을 확인했다.

**12/31 · [ROS 2 우회전 4차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)**　2초 출력·정지와 종료 회신 순서를 확인했다. 마지막 속도 요청 거절 뒤에도 정지 확인을 기다리도록 [PC 수신 처리](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)를 수정했다. PC 검사 507건이 통과했다. [5차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)에서 PC가 LINK_OK를 받았다. [6차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_06/README.md)는 feedback 정지 후 재출발이 없었다. 이후 PC 취소 송신을 수정했다. [7차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_07/README.md)는 마우스 해제 전에 300 ms 만에 멈췄다. [8차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_08/README.md)는 출력 1,830 ms 뒤 버튼 해제로 종료했고 정상 반납을 확인했다.

**12/31 · [9차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md) 제어 소켓 유실**　ROS 2 제어 연결 종료 후 STM32가 cancel로 출력을 껐다. 독립 기록과 실제 관찰에서 정지와 재출발 없음을 확인했다. 재접속 뒤 이전 명령 거부는 PC 모의 검사까지다.

**12/30 · [범용 주행 4단계 수정본](../../03_Firmware/tests/common_drive/target_expiry.md)**　브라우저 PI 최소 간격 50 ms, 웹 수신 판정과 종료 회신 수정. PC 검사 469건과 사용자 두 보드 빌드 완료. [수정본 설치와 준비 잠금](../../assets/logs/sensor_design/2026-12-30_common_drive/refresh_idle/README.md)을 확인했다. [카펫 PI 재시험](../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_02/README.md)은 기동 전에 목표가 만료됐다. 정지 확인과 중단 후 제어권 반납은 확인했다.

**12/30 · [범용 주행 3단계와 설치](2026-12-30_progress.md)**　[PC 대조 320건](../../03_Firmware/tests/common_drive/drive_runtime.md)과 두 보드 빌드·설치를 마쳤다. [설치 후 대기 상태](../../assets/logs/sensor_design/2026-12-30_common_drive/install_idle/README.md)를 확인했다. [K1 연결 중단과 PC 기록기 수정](../../assets/logs/sensor_design/2026-12-30_common_drive/k1_stream/README.md) 뒤 저전압에서 화면 연결을 100초 확인했다. 4단계 실물 주행과 제어권 전환은 남아 있다. [카펫 PI 미기동 분석](../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/README.md)에서 STM32 접수 3·적용 0과 목표 만료를 확인했다.

**12/29 · [검증 69](../verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[29일 실적](2026-12-29_progress.md) · [카펫 16회](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md) · [목표 확장 후 설치 대조](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/README.md). 28일 GND179~AIR182에서 29일 TRK183으로 이어졌다.

**12/28 · [지면 우회전 179](../../03_Firmware/tests/ground_pi_179/README.md#check)**　[7건 분석](../../assets/logs/sensor_design/2026-12-28_sensor_link_179/README.md)과 두 보드의 PC 모의 검사 494건을 마쳤다. [당일 진행 기록](2026-12-28_progress.md)에서 사용자 빌드·설치·실측 상태를 확인한다.

**[ADC 진단 마감 · 검증 68](../verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[27일 저녁 전압·전류 검토](2026-12-27_progress.md)와 [28일 ADC 마감](2026-12-28_progress.md). ADC 진단 중 마지막 STM32 설치판은 C-78이다. C-88은 PC 검증에서 종료했다.

## 12/28 · [C-88 구동 차단판 ADC 저장·지연 전송 통합](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/README.md)

[당일 기록](2026-12-28_progress.md) · [함수별 안내](../../03_Firmware/tests/adc_capture_c88/README.md) · [조건별 결과](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/cases.csv). 사용자가 C-88에 한해 PC 검증 후 STM32 소스와 안내서 반영을 요청했다. 세 구간 모두 정지 조건이다. PC에서 4,200개 코드를 복원했고 켬·끔 16쌍에서 기존 USB 기록이 일치했다. 옵션 기본값은 0이며 보드 빌드·설치와 실물 검증은 진행하지 않았다.

## 12/28 · [C-87 정지 후 ADC 전송의 영향 검증](../../assets/logs/pcb_design/2026-12-22_first_board/drive_transfer_c87/README.md)

[당일 기록](2026-12-28_progress.md) · [PC 제어 비교](../../assets/logs/pcb_design/2026-12-22_first_board/drive_transfer_c87/native.csv) · [C-68 재생](../../assets/logs/pcb_design/2026-12-22_first_board/drive_transfer_c87/replay.csv). 진단 한 줄을 마칠 여유가 없으면 미루는 방식으로 PC 모의 송신 대기가 원래 수준으로 돌아왔다. 정상과 오류 모두 기존 정지 결과를 보존했다. C-87 당시에는 C-88을 보류했다.

## 12/28 · [C-86 구동 중 ADC 원시값의 저장 시점과 전송 부담](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c86/README.md)

[당일 기록](2026-12-28_progress.md) · [PWM 위치 모의 계산](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c86/review.html) · [네 회차 대조](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c86/replay.csv). 구동 전에 끝난 고정 순번 저장의 한계를 확인했다. 7채널 200스캔을 100쌍으로 나눠 저장하는 안은 타이머 모형의 4,421개 시작 위치에서 모두 PWM 켜짐 구간을 포함했다. 펌웨어와 구동 차단은 그대로다. 다음은 PC에서 정지 후 지연 전송 중 누락·재기동·지연이 생겨도 기존 제어·정지 결과가 보존되는지 모의하는 작업이다.

## 12/28 · [C-85 공중 단측 전진 전후의 센서와 통신 비교](../../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/README.md)

[당일 기록](2026-12-28_progress.md) · [회차별 그래프](../../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/review.html). 기존 네 회차에서 구동 쪽 전류 입력의 100 ms 평균 표준편차는 직전 정지의 4.54~6.01배였다. 출력 중 HTTP 134건의 전압이 USB와 일치했다. H11 전체 판정을 보류하고 구동 중 원시값과 독립 기준의 동기 측정 방법을 검토한다.

## 12/28 · [C-84 센서 갱신 중단과 복구](../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)

[당일 기록](2026-12-28_progress.md) · [모의 화면](../../assets/logs/pcb_design/2026-12-22_first_board/monitor_c84/simulation.html). 중복·역전 표본을 제외하고 USB 지연과 센서별 갱신 중단을 구분했다. PC 검사 265건 통과, 10개 보관 기록의 27,262행이 수정 전과 일치했다. 펌웨어·실물 변경 없음.

## 12/28 · [C-83 전원 전환과 고장 조건 14개 대조](../../assets/logs/pcb_design/2026-12-22_first_board/power_fault_c83/README.md)

[당일 기록](2026-12-28_progress.md) · [전압 재생](../../assets/logs/pcb_design/2026-12-22_first_board/power_fault_c83/rails.csv) · [센서 기록](../../assets/logs/pcb_design/2026-12-22_first_board/power_fault_c83/sensors.csv). 전압 상태와 사유 15,773건 일치. 센서 분리 뒤에도 전압 환산은 가능했다. H10 전체 판정은 보류한다. 다음은 PC에서 채널별 갱신 중단과 복구 표시를 확인한다.

## 12/28 · [C-82 입력 전환 후 ADC 평균 반영 시간](../../assets/logs/pcb_design/2026-12-22_first_board/adc_response_c82/README.md)

[당일 기록](2026-12-28_progress.md) · [실제 USB 수신 간격](../../assets/logs/pcb_design/2026-12-22_first_board/adc_response_c82/observed_spacing.csv). C-81은 J3 기준 입력의 상대 안정성 근거가 부족해 독립 대입을 생략했다. 전압·전류 100 ms와 온도 1초 평균은 유지한다. 모의 계산에서 온도 상승 방향은 2초 목표까지 25.46 ms가 남았다. H08 간섭 정량과 H09 실제 응답은 미결이다.

## 12/28 · [C-80 J8 전압 전환과 J3·J4 전류 입력 비교](../../assets/logs/pcb_design/2026-12-22_first_board/adc_neighbors_c80/README.md)

[당일 기록](2026-12-28_progress.md) · [전환 14건 재생](../../assets/logs/pcb_design/2026-12-22_first_board/adc_neighbors_c80/review.html). 구동하지 않은 네 기록에서 J8 상승 때 J3·J4가 함께 내려갔다. J8이 낮은 채 J7만 상승할 때도 같은 방향의 변화가 있었다. 현재 ADC 순서와 평균을 유지한다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-79 정지 상태 ADC 출력 변동과 설계 기준](../../assets/logs/pcb_design/2026-12-22_first_board/adc_noise_c79/README.md)

[당일 기록](2026-12-28_progress.md) · [99행 계산표](../../assets/logs/pcb_design/2026-12-22_first_board/adc_noise_c79/comparison.csv). 저전압 정지 9구간, 구동 직전 정지 4구간과 공통 전압 4구간을 대조했다. 전압·전류 100 ms와 온도 1초 평균을 유지한다. 잡음 단독 한도와 독립 기준값이 없어 H08 판정을 보류한다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-78 정지 상태 원시 ADC 200스캔 복원](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/README.md)

[당일 기록](2026-12-28_progress.md) · [실측 그래프](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html) · [원시 CSV](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/scans.csv) · [함수별 설명](../../03_Firmware/tests/adc_raw_c78/README.md). 201번 100 ms 블록의 40조각과 집계 일치, 30초 300블록 누락 0을 확인했다. STM32만 재기동해 ESP32는 SENSOR·RESTART·구동 차단을 유지했다. H08 전체 판정은 남았다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-77 정지 중 ADC 변동과 채널 간 영향](../../assets/logs/pcb_design/2026-12-22_first_board/adc_quality_c77/README.md)

[당일 기록](2026-12-28_progress.md) · [기동별 비교 화면](../../assets/logs/pcb_design/2026-12-22_first_board/adc_quality_c77/review.html). 저전압 정지 8구간과 과거 입력 변경 기록을 대조했다. 현 환산식과 배선을 유지한다. 개별 표본의 잡음과 채널 간섭의 정량 판정은 남았다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-76 ADC 진단 판독기와 STM32 입력 가이드](../../03_Firmware/tests/adc_quality_c76/README.md)

[당일 기록](2026-12-28_progress.md) · [모의 입력 비교](../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/simulation.html) · [진단 OFF·ON 실측](../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/README.md). 사용자 입력과 양쪽 SENSOR 빌드·설치, PC 검사 169건을 확인했다. 정지 중 전후 각 300쌍과 온도 30건, ON 진단 300건이 일치했다. 루프 최대 간격은 1→3 ms, 엔코더는 5 ms 유지. H08은 미결이다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-75 ADC 순간값 진단 설계](../../assets/logs/pcb_design/2026-12-22_first_board/adc_budget_c75/README.md)

[당일 기록](2026-12-28_progress.md) · [USB 전송량](../../assets/logs/pcb_design/2026-12-22_first_board/adc_budget_c75/traffic.csv) · [처리 비용 가정](../../assets/logs/pcb_design/2026-12-22_first_board/adc_budget_c75/cpu.csv). 기존 최대 671 B/100 ms에 요약 129 B를 추가하는 안이다. PC 모의 재생 17,039행이 원본과 일치했다. STM32 구현과 실측은 남아 있다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-74 여섯 채널 수신과 정지 중 변동](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_quality_c74/README.md)

[당일 기록](2026-12-28_progress.md) · [정지 구간 그래프](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_quality_c74/stationary.html). 전류 17,041개 중 17,039개에 전압이 대응한다. 두 손상 행은 구동 구간 밖에 있었다. H08의 순간 포화와 인접 입력 영향은 미확인이다.

## 12/28 · [C-73 PC 모니터](../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)

[당일 기록](2026-12-28_progress.md) · [모의 재생](../../assets/logs/pcb_design/2026-12-22_first_board/monitor_c73/simulation.html). 온도 환산 실패와 지연을 구분하고 같은 시각의 정상 채널을 보존했다. PC 검사 131건 통과. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-72 온도 환산 검토](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c72/README.md)

[당일 기록](2026-12-28_progress.md) · 10 kΩ 명목식을 유지하고 전 범위 정확도 판정은 보류했다. 다음은 C-73 PC 모니터다. 한쪽 온도가 표 밖일 때 같은 시점의 반대쪽 온도와 전압·전류를 보존하고, 무효값과 오래된 표본을 구분한다.

## 12/27 저녁 · [C-71 전류 비교](../../assets/logs/pcb_design/2026-12-22_first_board/current_c71/README.md)

[당일 기록](2026-12-27_progress.md) · 구동 직전 대비 평균 전류 변화는 구동 쪽 +210~237 mA, 반대쪽 절댓값 3 mA 이내였다. 고정 영점은 적용하지 않았다. 다음은 C-72 온도 자료 검토다.

## 12/27 마감 · [검증 67](../verification/67_RevA3_C69_2026-12-27_ko.md)

[12/26 · 전원선 복원과 엔코더 교환](2026-12-26_progress.md) · [12/27 · 정지 판정과 첫 선택 확인](2026-12-27_progress.md) · [다음 작업](../handoff/NEXT_SESSION_START_PROMPT.md). 아래 회차의 다음 작업은 각 기록 당시 기준이다.

## 12/27 · C-69 왼쪽 공중 전진과 정지 확인

[왼쪽 JSON과 재검사](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c69/README.md) · STM32 기준 107ms에 첫 선택을 승인했다. 왼쪽 9% 출력 84건, 오른쪽 출력과 속도는 전체 0이었다. 정지 명령 회신 뒤 57ms·157ms에 정지 표본을 확인했고 사용자가 왼쪽만 전진한 뒤 양쪽이 멈췄다고 보고했다. 후속 조회에서 S0 활성·양쪽 저전압을 확인했다.

C-67 적용 후 좌우 공중 단측에서 각각 1회 정상 완료했다. 이번 왼쪽은 구동 중 USB 원본이 없어 정확한 출력 시간과 전류는 미확인이다. 미기동이 재발하면 `start67`의 전송 여부와 거부 사유를 먼저 대조한다.

## 12/27 · C-68 오른쪽 공중 전진과 첫 선택 승인 확인

[시험 기록과 원본](../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c68/README.md) · C-67 소스 `39e3a544`. ESP32는 첫 선택을 73ms에 보냈고 STM32는 자체 기준 96ms에 승인했다. 오른쪽만 9%로 5초 전진하고 양쪽이 정지했다. STM32 `done`과 브라우저 ‘완료 · 정지 확인’ 및 사용자 관찰이 일치했다. S0 잠금·S1 OFF·양쪽 저전압 복귀·USB 분리 확인.

초기 오버런 1건은 증가하지 않았고 재기동 후 구동 구간에서 오류·누락은 0이었다. 전단 전압 하강 시 양쪽 엔코더가 한 카운트씩 변했다. C-66의 간헐적 미기동 원인과 개선 효과는 미확인이다. 다음 후보는 같은 펌웨어의 왼쪽 단측 공중 시험 1회다.

## 12/27 · C-67 설치 후 USB 준비 잠금 확인

[설치 기록과 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c67/README.md) · 소스 `39e3a544`, 저장본 PC 검사 368건 통과. 사용자 빌드·설치 성공. 설치 중 Wi-Fi 상태 조회 21건은 시간 초과였다. 복귀 뒤 88건 모두 MATCH·ESTOP_ACTIVE·양쪽 저전압·좌우 출력 및 속도 0이었다. 전압과 자이로도 88건 모두 USB 원본과 일치했다. 사용자가 준비 잠금·정지·USB 분리를 확인했고 ESP32 임시 CMake 옵션은 제거됐다.

구동 입력은 없었다. 다음은 오른쪽 단측 공중 시험 한 번에서 JSON `start67`과 첫 선택 회신, 실제 움직임·정지를 대조하는 것이다. C-66의 미기동 원인과 40ms 여유의 효과는 아직 미확인이다.

## 12/27 · C-66 오른쪽 W 요청 후 첫 선택 회신 전 중단 분석

[01:52 브라우저 JSON과 PC 재현](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c66/README.md) · ESP32가 W 요청을 접수하고 유효한 선택 회신을 받기 전에 `new_offer`로 취소했다. 요청 후 126ms에 중단 표시, 296ms에 정지 확인. 좌우 PWM과 속도 0, `echoes=0`으로 ARM 전 단계에서 끝났다. 직전 성공은 91ms에 회신 2건이었다.

PC 검사 12건 통과. STM32의 150ms 경계 거부·선택 요청 미도달·초기 입력 검사 실패가 같은 화면 결과를 냈다. 선택을 승인하고 회신만 누락한 경우에는 `ack_timeout`이 나왔다. 실제 원인을 가리려면 ESP32의 선택 전송 시각·첫 S41 번호와 STM32의 선택 도착 시 대조 경과 시간·거부 사유가 필요하다. 이번에는 펌웨어 변경 없이 분석만 했다.

## 12/27 · C-65 재시험에서 오른쪽 전진 후 정상 정지 확인

[브라우저 원본과 종료 기록](../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c65_retry/README.md) · 새 기동에서 오른쪽만 전진하고 양쪽이 멈췄다. 오른쪽 +90‰ 표본 83건, 왼쪽 출력·속도 0. DISARM 회신 후 79ms와 179ms에 정지 표본이 확인돼 `LINK_OK`와 ‘완료 · 정지 확인’으로 종료했다. 동일 기동의 후속 상태 44건을 대조했다. 사용자 전원 분리·소등 보고와 PC의 두 USB 장치 분리까지 확인했다.

C-64의 오른쪽 공중 전진 후 정지 판정과 화면 전달을 1회 확인했다. 구동 중 USB 원본이 없어 세부 카운트 감소와 실제 정지 시간은 미확인이다. 첫 미기동은 별개로 남긴다. 다음 C-66 검토는 선택 요청의 전송 여유와 초기 거부 사유 기록이다.

## 12/27 · C-65 오른쪽 공중 전진 요청 후 미기동

[실측과 PC 재현](../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c65/README.md) · W 입력 후 움직임이 없었다. 양쪽 고전압 상태 768건 모두 STM32 `DISARMED`·좌우 PWM과 속도 0이었다. 보드 대조는 `MATCH → CANCEL → CHECK → MATCH`였다. S0 활성과 양쪽 저전압 복귀 뒤 USB 수신이 종료됐고 사용자가 분리를 보고했다. 첫 시도는 구동 후 정지 판정까지 도달하지 못했다.

PC 검사 7건 통과. ESP32 전송 전과 STM32 수신 시점에 각각 150ms 시한이 만료되는 두 경로로 같은 취소 순서를 재현했다. 실물의 브라우저 JSON과 UART 도착 시각은 미확보다. 다음은 구동 재시도 전에 선택 요청의 전송 여유와 초기 거부 사유 기록을 검토하는 일이다. 펌웨어와 정지 기준은 그대로다.

## 12/27 · C-64 두 보드 설치와 USB 단독 준비 잠금 확인

[C-64 설치 기록과 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_stop_c64/README.md) · 두 소스 `29daa81d`, PC 검사 338건 통과. 사용자 설치 후 ESP32 응답 987건이 모두 `AIR048 · MATCH · ESTOP_ACTIVE`였고 양쪽 저전압·좌우 PWM과 속도 0을 확인했다. 사용자 확인은 준비 잠금·양쪽 정지·소등까지다. ESP32 임시 CMake 옵션은 제거됐다. USB 자이로 5줄과 엔코더 3줄이 불완전했다. 설치 당시에는 구동 후 정지 판정을 확인하지 않았다.

## 12/26 · C-63 오른쪽 공중 9% 전진 5초 후 두 번째 감소로 중단

[원본·판독·PC 재현](../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c63/README.md) · 오른쪽만 실제 전진했다. PWM 종료 +55ms에 2,300→2,299, +65ms에 2,299→2,298로 줄어 STM32가 `reverse`로 중단했다. +165ms에 2,296, +269ms에 −20 CPS가 관측됐다. ESP32는 정지 명령 회신을 받았지만 화면은 ‘정지 미확인’이었다. 이후 사용자 양쪽 정지·전원 분리·소등 확인. 자동 시험 미통과다.

## 12/26 · C-62 STM32 정지 판정 반영과 USB 동시 기동 확인

[소스와 검사](../../03_Firmware/tests/air_coast_c62/README.md) · [빌드 근거](../../assets/logs/pcb_design/2026-12-22_first_board/air_coast_c62/build.json) · 사용자 입력 6개 블록 일치, 실제 저장 소스로 PC 검사 179건 통과. 23시 24분 44초 Debug 증분 빌드에서 오류·경고 0건.

[설치 후 USB 기록](../../assets/logs/pcb_design/2026-12-22_first_board/air_coast_c62/README.md) · 사용자 다운로드 완료. STM32 설치 직후 `RESTART`가 유지돼 USB로 두 보드를 함께 다시 켰다. 419건 모두 `MATCH`·`ESTOP_ACTIVE`·양쪽 저전압·좌우 출력과 속도 0이었다. 첫 1초의 UART 오버런 1건은 더 늘지 않았다. 사용자 정지·소등 확인. 다음은 오른쪽 공중 전진 9%·5초 한 번으로 C-61 중단 재발 여부와 새 종료 기록을 확인한다. 실물 정지 판정은 미검증이다.

## 12/26 · C-61 오른쪽 9% 전진 5초 후 정지 확인 중 reverse

[원본과 판독](../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c61/README.md) · 오른쪽만 실제 전진했고 TIM5 +2,218·TIM3 0, J4 평균 약 +0.235A였다. C-60과 합쳐 좌우 엔코더 대응을 확인했다. 출력 종료 53ms 뒤 STM32가 `reverse`로 중단했고 화면은 `new_offer`와 정지 확인을 남겼다. 자동 시험은 미통과다.

## 12/26 · C-60 엔코더 플러그 교환 후 왼쪽 완료·오른쪽 구동 전 중단

[원본과 판독](../../assets/logs/pcb_design/2026-12-22_first_board/air_after_c60/README.md) · 만능기판 엔코더 플러그 두 개를 서로 바꿨다. 왼쪽만 실제 전진했고 9%·5초 완료 후 TIM3 +2,600·TIM5 0이었다. 오른쪽은 `link_not_ready`로 출력 전에 중단, 정지 확인까지 완료했다.

## 12/26 · C-59 MDD10A 수동 시험에서 엔코더 교차 확인

[버튼별 근거](../../assets/logs/pcb_design/2026-12-22_first_board/button_current_c59/README.md) · [7개 구간 CSV](../../assets/logs/pcb_design/2026-12-22_first_board/button_current_c59/windows.csv) · M1A·M1B에 J3와 TIM5, M2A·M2B에 J4와 TIM3가 반응했다. 기존 M1→TIM3·M2→TIM5 배정과 양쪽 모두 어긋난다. C-56의 `idle_moved`는 M1 첫 신호를 우측 움직임으로 처리했을 가능성이 크다. 다음은 무전원 하네스 경로 확인이다.

## 12/26 · C-58 왼쪽 전진 명령 후 500ms 분석

[시간축](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c58/timeline.html) · [분석과 검증](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c58/README.md) · 첫 35ms에 정지. 왼쪽 전류 센서 상승과 우측 누계 −1을 확인했다. 왼쪽 9% 기동 여부와 우측 신호 원인은 미판정이다.

## 12/26 · C-57 왼쪽 기동 시험 중단 원인 대조

[과거 9% 주행 기록과 PC 시험](2026-12-26_progress.md#1226--c-57-왼쪽-기동-시험-중단-원인-대조) · 선택 전 우측 누계가 −1이어도 그대로 유지되면 완료했다. 시작 35ms 뒤 우측에서 새로 1카운트가 변한 경우 모두 중단됐다. 이번 차체의 기동 여부는 미판정이다. PC 검사 142건 통과, 필터 조정 보류.

## 12/26 · C-56 왼쪽 PWM 명령 35ms 뒤 오른쪽 엔코더 −1로 중단

[실측과 PC 대조](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c56/README.md) · [중단 시점 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c56/monitor.html) · **구동 재시도와 오른쪽 시험 보류.** C-55에서 ARM을 통과한 뒤 왼쪽 9% 요청 중 오른쪽 누계가 0에서 −1로 바뀌어 `idle_moved`로 끝났다. 사용자는 작은 소리와 움직임 없음, 정지·차단·USB 분리·소등을 보고했다. B+선은 체결 상태다. 다음은 무전원에서 오른쪽 엔코더 신호·접지와 모터선 배치를 검토하는 일이다.

## 12/26 · C-55 STM32 ADC 갱신 처리와 중단 사유 분리

[진행 기록](2026-12-26_progress.md) · [C-53](../../assets/logs/pcb_design/2026-12-22_first_board/pre_relay_c53_retry/README.md) · [C-54](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c54/README.md) · [C-55 안내서](../../03_Firmware/tests/air_adc_c55/README.md). C-54는 첫 PWM 전에 중단했다. C-55 소스와 판독기 PC 검사 897건 통과. [STM32 빌드와 Run 후 기록](../../assets/logs/pcb_design/2026-12-22_first_board/air_adc_c55/README.md)에서 새 기동과 PWM 0을 확인했다. ESP32는 기존 C-48을 유지했고 대조 상태는 `RESTART`다. 실물 재시험은 보류한다.

## 12/26 · C-52 왼쪽 전진 준비 중단

[C-52](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/README.md) · [재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/monitor.html). STM32가 정지 잠금을 유지했고, 이후에는 ESP32가 STM32의 재기동을 감지해 시험 선택을 막았다. 실제 전진은 시작되지 않았다. 다음은 S2 전 보드 일치와 STM32 대기 상태의 동시 확인이다.

[26일 진행 기록](2026-12-26_progress.md) · [C-50](../verification/66_RevA3_C50_2026-12-26_ko.md) · [C-51](../../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/README.md) · [C-51 재생](../../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/monitor.html) · [K1 전환과 준비 잠금](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/README.md) · [재생 화면](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/monitor.html) · [다음 조건](../plans/2026-12-24_TMR_Dec24_27_Plan_ko.md)

## 12/25 · RevA.3 조립·검사 자료

[안내서 8개와 보관 위치](2026-12-25_progress.md)에서 부품 방향, 측정점, 보호기판과 K1 검사표를 연다.

## 12/24 · C-32~49c

[12/23 후속](2026-12-23_progress.md)에서 온도 두 채널을 대조했다. [12/24](2026-12-24_progress.md)에는 네 센서 장착과 C-48 설치 후 C-49b까지 실측했다. [판정과 다음 작업](../verification/65_RevA3_C49_2026-12-24_ko.md)에서 C-49c 모의 검사와 실물 대기를 구분한다.

## 12/23 · C-29~31 전류 센서 두 개의 응답 확인

[12/23 기록](2026-12-23_progress.md) · [검증 60](../verification/60_RevA3_Board1_C31_2026-12-23_ko.md) · [C-31 원본과 그래프](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md) · [다음 세션](../handoff/NEXT_SESSION_START_PROMPT.md)

두 기동에서 전류 ADC 6,376건과 1,880건을 재생했다. 정방향과 역방향에서 약 0.8 A를 비교했다. 다음 후보는 J5·J6 온도 입력 기록이다.

## 12/22~23 · C-28 USB 연결 순서와 초기 통신 확인

[구간별 기록과 PC 재현](../../03_Firmware/tests/k1_voltage_c28/README.md) · [12/23 대조](2026-12-23_progress.md)　STM32 먼저 인식 시 한 구간에서 `READY / err=1198`, ESP32 먼저 인식 시 세 구간에서 `FAILED / err=0`을 봤다. USB 내부 줄 누락은 재현되지 않았다. 12/23에 기동 오류와 USB 기록 누락은 추후 통신 점검 때 함께 다루고 PCB 검증을 우선하기로 했다.

## 12/22 · RevA.3 1호 실차 전압 측정과 통합 설계

[C-23 설계와 PC 검사](../verification/51c_RevA3_K1_Drive_Integration_ko.md)에서 전압 수집과 제어를 함께 실행하는 순서를 정했다. [C-24 통합 소스와 PC 검사](../../03_Firmware/tests/k1_voltage_c24/README.md)에서 구동 명령 거부와 전압 판정을 확인했다. [통합판 USB 979쌍](../verification/51_RevA3_First_Board_Inspection_ko.md#c24-usb)에서 명령 점검 최대 1 ms, 엔코더 갱신 최대 5 ms였다. C-24 당시 자이로 기동은 실패했다. [C-25 전압 전송과 브라우저 표시](../../03_Firmware/tests/k1_voltage_c25/README.md)는 PC 검사 136건을 통과했다. 두 보드 빌드와 산출물 대조를 마쳤다. [C-26 만능기판 장착 후 USB 시험](../verification/51_RevA3_First_Board_Inspection_ko.md#c26-usb)에서 두 보드 다운로드 후 64건 모두 전단·후단 저전압과 자이로 동시 수신을 확인했다.

[C-27 릴레이 전환 기록](../verification/51_RevA3_First_Board_Inspection_ko.md#c27-relay)에서 화면과 전압 순서가 일치했다. 양쪽 고전압 표본 95건의 첫 시각과 끝 시각 차이는 9.4초로 5초 계획을 넘었다. 기동 후 첫 조회의 오류 수치와 불완전한 USB 줄이 다시 관측됐다.

[12/22 기록](2026-12-22_progress.md) · [C-19 디버거 확인](../verification/51_RevA3_First_Board_Inspection_ko.md#c19-transition) · [C-22 USB 전압 전환과 실측 그래프](../verification/51_RevA3_First_Board_Inspection_ko.md#c22-relay). C-22에서 STM32의 전환 15건이 ADC 5,179건의 PC 재생과 일치했다. 후단이 10 V 이상인 구간은 약 33.9초로 5초 계획을 넘었다. 모터 드라이버 B+선은 와고에서 분리·절연 상태로 유지한다.

## 12/21 · 최근 진행과 남은 작업

12/20에 저속 목표부터 지면 직진까지, 12/21 새벽에는 카펫 영상 대조와 공중 좌회전까지 확인했다. 왼쪽 후진 기본값은 PC 비교까지 마쳤다. 기존 우회전 동작 확인과 PCB 1호 검수를 이어간다.

[12/21 기록](2026-12-21_progress.md) · [12/20 기록](2026-12-20_progress.md) · [검증 59](../verification/59_Pivot_PI_2026-12-21_ko.md) · [다음 세션](../handoff/NEXT_SESSION_START_PROMPT.md)

## 12/18 당시의 재개 계획

12/18~19 예정 작업은 비우고 20일 일요일 휴식도 유지한다. 21일에 ROOM-02 후반 저속 요청 8건과 PCB 1호 검수부터 재개한다. 22일 조립·무전원 검사, 23일 조건부 첫 통전, 24일 기준 입력 판정으로 옮겼다. 105회차에서 확인한 500·320 CPS의 공중 전진은 반복할 필요가 없다. 다음은 [오른쪽 280 미만 요청](../../assets/logs/sensor_design/2026-12-18_sensor_link_101/below_280.csv)의 지속 시간과 필요한 감속량 비교다.

[검증 58](../../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [일자별 계획](../../docs/plans/2026-11-27_TMR_Daily_Plan_ko.md) · [간트 차트](../../docs/plans/2026-11-27_TMR_Project_Gantt_ko.md)

## 12/18 · SENSOR-LINK-104~105 · 좌우 독립 PI 전진 실측 완료

[변경 위치와 실측 근거](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md) · [속도 그래프](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf) · [구간별 수치](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speeds.csv)

104회차에 5초 전진 전용 메뉴를 추가했다. STM32는 왼쪽 500 CPS를 유지하고 오른쪽 목표만 보정마다 15씩 낮춰 12회째 320에 도달한다. ESP32는 양쪽 목표와 보고 순번을 대조한다. 요청대로 이번 PC 모의시험은 생략했고 사용자가 두 보드를 빌드·다운로드했다.

105회차 공중 전진 1회가 PASS 2/2로 끝났다. 47회 보고 중 10% 도달은 좌우 0회였다. 첫 엔코더 변화 후 2.0~4.5초 평균은 좌 500.8·우 318.4 CPS, 좌우 차이는 목표 180에 실측 182.4 CPS였다. 마지막 유지 요청이 종료 뒤 도착했다는 안내와 보드 PASS가 일치했다. 사용자 확인은 양쪽 정지·S0 잠금·S1 OFF·이상 없음, 보드 5회 모두 비상정지·양쪽 출력과 속도 0이다.

자이로는 `reset_tx_fail`로 속도만 분석했다. 다음은 ROOM-02의 오른쪽 280 CPS 미만 요청 8개에 필요한 저속 범위 검토다. 오른쪽 목표 230 유지, 접지 회전, 실제 Nav2 주행은 미확인이다.

## 12/18 · SENSOR-LINK-103 · 좌우 독립 PI와 ROOM-02 저속 구간

[PC 분석](../../assets/logs/sensor_design/2026-12-18_sensor_link_103/README.md) · [그래프](../../assets/logs/sensor_design/2026-12-18_sensor_link_103/forward103.pdf) · [검사 17개](../../assets/logs/sensor_design/2026-12-18_sensor_link_103/checks.txt)

172개 요청을 비율대로 최대 500 CPS까지 줄이면 우 280 미만은 8개, 합계 630 ms다. 169번째 좌 500·우 229.56 CPS는 80 ms 동안 유지됐다. 100 ms마다 우 목표를 15 CPS씩 낮추는 별도 모의시험에서 좌 500·우 320은 12개 조건 모두 끝까지 계산됐다. 우 230까지는 양쪽 동시 실측 자료의 최저 출력 6% 아래가 필요해 해당 모델의 계산을 중단했다.

다음 후보는 공중 전진 5초 동안 왼쪽 목표는 500 CPS로 유지하고 오른쪽 목표만 320 CPS까지 낮추는 시험이다. 두 보드 소스는 101회차와 같고 아직 공통 목표만 받는다. 이번에는 PC에서만 계산했다. 마지막 실측과 종료 확인은 102회차다. 우 230 유지·접지·Nav2 실물 주행은 미확인이다.

## 12/18 · SENSOR-LINK-102 · 양쪽 전진 PI 500 CPS 실측

[실측 근거와 한계](../../assets/logs/sensor_design/2026-12-18_sensor_link_102/README.md) · [속도 그래프](../../assets/logs/sensor_design/2026-12-18_sensor_link_102/speed102.pdf) · [보드 결과](../../assets/logs/sensor_design/2026-12-18_sensor_link_102/end.jsonl)

사용자가 101 화면에서 양쪽 전진 PI 500 CPS를 1회 실행했다. 9% 출발, 5초, PASS 2/2, 47회 보고 중 10% 도달은 좌 0회·우 1회였다. 가운데 4초의 좌우 평균은 507.5·500.25 CPS, 목표에서 벗어난 크기의 평균은 15·14.75 CPS였다. 자이로는 `reset_tx_fail`로 분석에서 제외했다.

사용자가 양쪽 전진 후 정지·S0 잠금·S1 OFF·이상 없음을 확인했다. [종료 후 상태 5건](../../assets/logs/sensor_design/2026-12-18_sensor_link_102/finish_012029.jsonl) 모두 비상정지 활성, 양쪽 출력과 속도 0이었다. USB 기록을 종료했다. 다음 분석 대상은 ROOM-02의 좌우 독립 목표와 오른쪽이 280 CPS 아래인 경로 후반 8개다. 접지 성능과 Nav2 실물 도착은 미확인이다.

## 12/18 · SENSOR-LINK-101 · 공중 전진 PI 500 CPS 추가

[근거·변경 위치·판독 방법](../../assets/logs/sensor_design/2026-12-18_sensor_link_101/README.md) · [모의 통신 49건](../../assets/logs/sensor_design/2026-12-18_sensor_link_101/cases.csv) · [오프라인 화면 13건](../../assets/logs/sensor_design/2026-12-18_sensor_link_101/browser.csv)

기존 PI 상한 10%로 함께 전진했던 52회차의 후반 0.5초는 좌 608·우 518 CPS였다. 사용자가 위임한 두 보드 소스에 양쪽 +500 CPS 전진 PI만 추가했다. 9%로 출발하고 5초 동안 10% 이내에서 보정한다. ESP32 101 화면은 각 궤도에서 10%에 도달한 보고 횟수를 표시한다. PC 62건이 예상과 일치했다. 기존 280·300·320 CPS, 12% 고정 전진, 일반 조종 잠금은 유지했다.

마지막 실측은 99 화면의 100회차다. 다음은 사용자 빌드와 모터 전원 분리 상태의 두 보드 다운로드 및 화면 잠금 확인이다. 실물 시험에서는 가운데 4초의 좌우 500 CPS 추종 오차와 전체 보정 보고의 10% 도달 횟수를 함께 본다. 도착 경로 172개 중 500 CPS 상한에서도 오른쪽이 280 미만인 8개는 별도 과제다.

## 12/18 · SENSOR-LINK-100 · 양쪽 전진 12% 5초 실측

[실측 기록](../../assets/logs/sensor_design/2026-12-18_sensor_link_100/README.md) · [속도 그래프](../../assets/logs/sensor_design/2026-12-18_sensor_link_100/speed100.pdf)

사용자가 두 보드 다운로드와 99 화면을 확인했다. 공중에서 양쪽 +120‰로 5초 전진 1회, 시험 완료 및 정지 확인 2/2, 양쪽 정지·S0 잠금·S1 OFF·이상 없음을 보고했다. STM32 USB 기준 가운데 4초간 좌 856.25·우 698.25 CPS로 차이는 158 CPS였다. 100 ms별로 좌 810~900·우 620~760 CPS였다. USB 기록은 종료했다. 자이로는 `reset_tx_fail`이었다. PC 펌웨어 검증은 요청대로 생략했다.

다음은 속도 제어용 출력 범위에서 좌우가 각각 500 CPS를 유지하며 오차를 보정할 여유가 있는지 판단하는 일이다. 12% 고정 전진에서 얻은 수치로 500 CPS 추종, 지면 주행, 전류·발열 여유를 확정하지 않는다.

## 12/18 · SENSOR-LINK-99 · 12% 양쪽 전진 측정 시간 변경

98회차의 1초 자료는 출발과 짧은 구간의 비교용으로 보존한다. 사용자의 요청으로 두 보드 소스에서 12% 양쪽 전진 한 단계만 출발 포함 5초로 바꿨다. [STM32 시작 처리](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)에서 새 식별자 `F5`로 승인된 회차에만 [전용 표시](../../03_Firmware/stm32_uart_mvp/Core/Inc/duty_trial.h)를 설정하고 [구동 시간](../../03_Firmware/stm32_uart_mvp/Core/Src/duty_trial.c)을 첫 출력부터 센다. [ESP32 화면과 응답 처리](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c)도 같은 식별자와 5초를 사용한다. 기존 96 화면의 1초 요청과 구분한다. 9% 방향 시험과 일반 듀티 시험은 단계당 1초를 유지한다.

사용자 요청으로 PC 검증을 생략했다. 99회차의 빌드·다운로드·실측은 미확인이고 마지막 설치 확인은 96 화면이다. 다음은 두 보드 빌드 후 모터 전원 분리 상태에서 99 화면과 준비 잠금을 확인하는 일이다. 실제 구동 전 연속 출력의 전류·발열 여유와 중단 조건을 검토한다. 이후 측정 시 출발과 종료 구간을 분리하고 0.5~4.5초의 좌우 평균 CPS와 변동을 비교한다.

## 12/18 · SENSOR-LINK-98 · 공중 양쪽 전진 12% 실측

[결과와 근거](../../assets/logs/sensor_design/2026-12-18_sensor_link_98/README.md) · [한 장 그래프](../../assets/logs/sensor_design/2026-12-18_sensor_link_98/speed98.pdf) · [속도 범위 비교](../../assets/logs/sensor_design/2026-12-18_sensor_link_98/route_limits.csv)

사용자가 12% 전진 1초를 한 번 실행했다. 양쪽 전진과 정지, 2/2, S0 잠금·S1 OFF·이상 없음을 확인했다. 후반 USB 0.5초는 좌 870·우 562 CPS로 차이가 308 CPS였다. 기동 전류와 지면 속도는 미측정이다. 도착 경로에서 상한을 320→500 CPS로 가정하면 280 CPS 미만 명령이 71→8개로 줄었다. 다음은 전진 500 CPS에서 좌우 제어 여유를 PC에서 평가하는 일이다. 실제 속도 제어 설정은 그대로다.

## 12/18 · SENSOR-LINK-97 · 12% 전진 시험 빌드와 화면 대조

[사용자 빌드와 두 보드 상태](../../assets/logs/sensor_design/2026-12-18_sensor_link_97/README.md) · [빌드 대조](../../assets/logs/sensor_design/2026-12-18_sensor_link_97/build.json)

96회차 저장본으로 사용자가 두 프로젝트를 빌드하고 STM32 다운로드 검증 성공을 확인했다. 사용자가 ESP32도 직접 플래시했다. 96 화면 30,486바이트는 BIN의 화면과 일치했다. 사용자가 실제 탭에서 +120/+120‰ 요청·실제 0/0·준비 잠금과 정지를 확인했다. 두 보드 재기동 뒤 비상정지·좌우 출력과 속도 0과 엔코더 갱신을 확인했다. 자이로는 수신되지 않았다. 다음은 공중 전진 12% 1초에서 양쪽 출발과 후반 0.5초 CPS 및 정지를 확인하는 일이다. 속도와 전류는 미측정이다.

## 12/18 · SENSOR-LINK-96 · 양쪽 전진 12% 1초 후보 PC 검증

[검증 결과](../../assets/logs/sensor_design/2026-12-18_sensor_link_96/README.md) · [입력 위치와 코드](../../assets/logs/sensor_design/2026-12-18_sensor_link_96/blocks.md)

도착 경로의 172개 이동 명령 중 141개에서 양쪽 원래 목표가 1,000 CPS를 넘었다. 실측 범위를 넓히기 위해 양쪽 전진 12% 한 단계만 별도 메뉴로 준비했다. PC 116건이 예상과 일치했고 기존 971행을 재현했다. 사용자가 입력한 [저장본](../../assets/logs/sensor_design/2026-12-18_sensor_link_96/saved_sources.sha256)을 PC에서 다시 검사했다. STM32 3곳과 ESP32 10곳은 모두 일치하며 STM32의 빈 줄 하나만 위치가 달랐다. 저장본으로도 116건과 기존 971행을 그대로 재현했다. 다음은 사용자 빌드다. 다운로드와 구동은 미확인이다. 12%의 실제 CPS와 전류는 미측정이다.

## 12/17 · SENSOR-LINK-95 · Nav2 좌우 목표 PI 제어 PC 검증

[근거와 판단](../../assets/logs/sensor_design/2026-12-17_sensor_link_95/README.md) · [그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_95/pair_pi_95_ko.pdf) · [PC 검사](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)

89회차 도착·취소 명령 337개를 대조했다. 도착 경로에서 좌우 목표를 같은 비율로 줄여 172개 모두 회전 지시를 유지했다. PC 후보는 100번째 명령인 7.977초에 좌 278.84·우 320 CPS를 받아 기존 메뉴 하한 280 아래에서 양쪽 출력을 껐다. 중단 전 79구간의 평균 절대 오차는 모의 OFF 15.79·P 8.64·PI 4.68 CPS였다. 취소 2건과 이상 입력 5건 모두 양쪽 모의 출력 0을 확인했다. 실물과 펌웨어 변경은 없다. 다음은 도착 경로의 147~279 CPS 구간과 기존 저속 실측을 대조해 좌우 목표 범위를 정하는 일이다.

## 12/17 · SENSOR-LINK-94 · MDD10A 양쪽 동시 구동 네 방향 실측

[기록과 근거](../../assets/logs/sensor_design/2026-12-17_sensor_link_94/README.md) · [한 장 그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_94/pairs94.pdf) · [네 방향 CSV](../../assets/logs/sensor_design/2026-12-17_sensor_link_94/later_runs.csv)

22시 54분 공중 수동 동시 구동의 가운데 2초 평균은 좌/우 CPS 기준 전진 +9,184.5/+8,712, 후진 −8,906.5/−8,748, 우회전 방향 +9,187/−8,793, 좌회전 방향 −8,907.5/+8,738이었다. 별도 LiPo +선 표시가 기본 0.33 A, 동시 출발 3 A 미만, 유지 0.93 A였다. 순간 기동 피크와 실제 듀티는 미확인이다. 사용자가 양쪽 정지·S0 잠금·S1 OFF를 확인했다. 종료 상태 5건 모두 비상정지·좌우 PWM과 속도 0이었다. 순차 기동 판독은 PC에서만 확인했다. 다음은 Nav2 좌우 목표를 독립 처리하는 PC 검증이다. 수동 속도를 지상 상한에 적용하지 않는다.

## 12/17 · SENSOR-LINK-93 · 공중 양쪽 방향 시험 4/4 완료

[실측 기록과 판정](../../assets/logs/sensor_design/2026-12-17_sensor_link_93/README.md) · [구간별 카운트](../../assets/logs/sensor_design/2026-12-17_sensor_link_93/observed.csv) · [종료 상태](../../assets/logs/sensor_design/2026-12-17_sensor_link_93/finish_223313.jsonl)

양쪽 9%·1초에서 좌/우 순카운트는 W +510/+269, S −509/−447, A −458/+345, D +504/−451이었다. 네 방향 모두 사용자 관찰과 엔코더 부호가 맞았고 화면은 각각 2/2 완료였다. 양쪽 정지·S0 잠금·S1 OFF 후 5회 모두 비상정지·좌우 PWM과 속도 0을 확인했다. 자이로 초기화 오류가 남아 있다. 지면 주행과 양쪽 동시 최대 CPS는 미측정이다. 다음은 동시 최대 CPS 측정에 필요한 전원·전류 한계와 비교 기준을 정하는 일이다.

## 12/17 · SENSOR-LINK-92 · 양쪽 방향 시험 두 보드 적용

[적용과 9% 선택 근거](../../assets/logs/sensor_design/2026-12-17_sensor_link_92/README.md) · [ESP32의 91 화면 대조](../../assets/logs/sensor_design/2026-12-17_sensor_link_92/page_222201.json) · [플래시 후 상태](../../assets/logs/sensor_design/2026-12-17_sensor_link_92/after_esp_222201.jsonl)

사용자가 두 프로젝트 빌드와 STM32 Run·ESP32 플래시를 마쳤다. 화면 30,034바이트가 빌드와 일치했다. 적용 전과 각 보드 적용 후 5회씩 비상정지·좌우 PWM과 속도 0을 확인했다. 자이로 값은 없었다. 네 방향의 9%·1초 요청과 잠금은 오프라인 화면에서 확인했다. 실제 탭의 방향 선택과 공중 양쪽 구동은 미확인이다. 9%는 전진 출발 이력을 참고한 방향 확인용이다. 다음은 실제 화면 점검 후 공중에서 양쪽 동작을 확인하는 일이다.

## 12/17 · SENSOR-LINK-91 · 양쪽 전후진과 제자리 좌우 회전 PC 검증

[시험 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_91/README.md) · [두 파일의 수정 위치와 코드](../../assets/logs/sensor_design/2026-12-17_sensor_link_91/blocks.md)

양쪽 90‰ 한 단계 1초 후보에서 ESP32와 STM32가 두 방향을 일치시킨 뒤 출력하도록 했다. 모의 UART 228건, Chrome 28건, 구버전 혼합 8건, 연속 회차 25건이 예상과 맞았다. 기존 시험 715행도 87회차와 일치했다. 실제 소스 변경·보드 빌드·플래시·실물 구동은 없었다. 다음은 두 파일에 반영한 뒤 저장본을 대조하고 각각 빌드하는 일이다. 동시 기동 전류와 실제 제자리 회전은 미검증이다.

## 12/17 · SENSOR-LINK-90 · MDD10A 수동 버튼 단독 공중 전진·후진 측정

[그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_90/button_speed_ko.pdf) · [방향별 원본과 한계](../../assets/logs/sensor_design/2026-12-17_sensor_link_90/README.md) · [두 궤도 PC 시험](../../assets/logs/sensor_design/2026-12-17_sensor_link_90/pair_host.csv)

단독 1회씩 전진 좌 9,185·우 8,742 CPS, 후진 좌 8,948.5·우 8,728 CPS였다. 엔코더 변화가 계획한 1초보다 긴 3.5~4.4초여서 가운데 2초 평균을 비교했다. 버튼 듀티와 기동 전류는 미측정이다. 73회차 왼쪽 방향 표기를 전진 6,580·후진 6,990 CPS로 정정했다. 사용자는 추가 구동 없이 양쪽 정지·S0 잠금·S1 OFF로 종료했다. 종료 후 5회 모두 ESTOP_ACTIVE·출력과 속도 0이었다. USB 기록기는 종료했다.

동시 구동은 PC에서만 확인했다. 전진·후진·좌우 제자리 회전 90‰ 1초 모형 4건과 중단 72건에서 최종 출력이 0이었다. 다음은 양 보드의 방향 일치와 해제를 PC에서 검증하는 일이다. 현재 설치판의 양쪽 선택은 같은 방향만 지원한다. 실제 동시 고속, 접지 Nav2와 독립 PI는 미검증이다. 펌웨어 변경 없음.

## 12/17 · SENSOR-LINK-89 · 실시간 Nav2 명령과 PC 모의 수신기 연결

[경로와 속도 그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_89/nav2_89_ko.pdf) · [시험 기록](../../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md) · [실행 방법](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)

ROOM-02 가상 도착 오차는 2.82 cm였다. 취소 2회와 중단 조건 5개에서 PC 모의 출력이 0으로 돌아왔고 재연결만으로 움직이지 않았다. 첫 취소 때 내부 추적기의 종료 결과 대기 시간이 초과됐다. 대조 실행에서만 대기를 20→100 ms로 바꾸자 오류가 재현되지 않았다. 두 실행 모두 취소 40 ms 뒤 정지 표본이 잡혔다. Gazebo는 원래 속도 명령을 따랐고 모의 PWM은 별도로 기록했다.

도착 명령 172개 모두 좌우 목표가 달랐다. 치수 기준으로 빠른 쪽을 320 CPS에 맞춰 좌우를 함께 줄이면 71개에서 느린 쪽이 280 CPS 미만이다. 다음은 PC에서 좌우 목표를 따로 받는 PI와 저속·한쪽 정지 처리를 확인하는 일이다. 88회차 이후 추가 실물 구동·보드 변경은 없었다. 실제 Nav2 전송은 계속 차단한다. IMU 통신, 접지 정지 거리와 위치 추정은 미검증이다.

## 12/17 · SENSOR-LINK-88 · 320 CPS 공중 전진 P·PI·OFF 모두 47회·2/2 완료

[그래프 PDF](../../assets/logs/sensor_design/2026-12-17_sensor_link_88/speed_comparison_ko.pdf) · [해석과 한계](../../assets/logs/sensor_design/2026-12-17_sensor_link_88/README.md) · [결과표](../../assets/logs/sensor_design/2026-12-17_sensor_link_88/summary.csv) · [재잠금](../../assets/logs/sensor_design/2026-12-17_sensor_link_88/finish.jsonl)

## 12/17 · SENSOR-LINK-87 · OFF·P·PI 보정과 유지 명령 수신 분리, STM32 저장본 PC 2,220건 통과 · 빌드 성공

[결과와 검증 범위](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/README.md) · [STM32 변경 위치 7곳](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/blocks.md) · [86회차 재생](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/installed/replay86_at87.csv) · [반복 수신](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/installed/repeated87.csv)

## 12/17 · SENSOR-LINK-86 · P 320 CPS 39회 뒤 중단, 수신 순서 PC 재현

[실물 결과와 PC 비교](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/README.md) · [USB](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/forward_usb.txt) · [화면](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/browser.txt) · [재현 6건](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/replay86.csv)

## 12/17 · SENSOR-LINK-85 · STM32 수신 재확인 저장본 PC 2,039건 통과 · 빌드 성공

[수정 위치와 이유](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/README.md) · [세 구간 전체](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/blocks.md) · [저장본 재현 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/installed/replay84_at85.csv) · [도착 위치별 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/installed/cuts85.csv)

## 12/17 · SENSOR-LINK-84 · P 320 CPS에서 수신 대기 1바이트로 중단

[실물 기록과 해석](../../assets/logs/sensor_design/2026-12-17_sensor_link_84/README.md) · [USB 원본](../../assets/logs/sensor_design/2026-12-17_sensor_link_84/forward_usb.txt) · [PC 대조](../../assets/logs/sensor_design/2026-12-17_sensor_link_84/replay84.csv)

## 12/17 · SENSOR-LINK-83 · STM32 수신 중단 진단 저장본 PC 검증 완료

[STM32 입력 위치 세 곳과 코드](../../assets/logs/sensor_design/2026-12-17_sensor_link_83/README.md) · [USB 진단 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_83/installed/usb83.csv)

## 12/17 · SENSOR-LINK-82 · P 320 CPS 재시험 두 번 모두 중단

[실측 및 판정 근거](../../assets/logs/sensor_design/2026-12-17_sensor_link_82/README.md) · [화면](../../assets/logs/sensor_design/2026-12-17_sensor_link_82/browser.txt) · [모의시험 20건](../../assets/logs/sensor_design/2026-12-17_sensor_link_82/replay82.csv)

## 12/17 · SENSOR-LINK-81 · 수신 중 보정 한 번 보류하는 STM32 변경안

[입력 위치 두 곳과 코드](../../assets/logs/sensor_design/2026-12-17_sensor_link_81/README.md) · [PC 재현 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_81/replay81.csv) · [중단 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_81/faults81.csv)

## 12/17 · SENSOR-LINK-80 · 전진 320 CPS에서 P 중단 재현

[실측 그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_80/forward_80_ko.pdf) · [중단 근거와 PC 재현](../../assets/logs/sensor_design/2026-12-17_sensor_link_80/README.md)

## 12/17 · SENSOR-LINK-79 · ESP32 유지 명령 시점 조정안

[두 줄 추가 위치와 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_79/README.md) · [PC 검사](../../03_Firmware/tests/speed_guard_77/check79.py)

## 12/17 · SENSOR-LINK-76 · 9% 출발 및 P 조기 중단

[그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_76/start_76_ko.pdf) · [실측과 PC 재현](../../assets/logs/sensor_design/2026-12-17_sensor_link_76/README.md)

## 12/17 · SENSOR-LINK-74 · 공중 전진 출발 듀티

[출발 실측과 PC 대조](../../assets/logs/sensor_design/2026-12-17_sensor_link_74/README.md) · [USB 카운트](../../assets/logs/sensor_design/2026-12-17_sensor_link_74/measured.csv) · [오늘 진행 기록](2026-12-17_progress.md)

## 12/17 · SENSOR-LINK-71 · 전진 비교와 후진 출발 확인

[실물 비교](../../assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/README.md) · [전진 그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/speed_comparison_ko.pdf) · [구간별 기록](../../assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/intervals.csv)

공중 전진 300 CPS에서 OFF·P·PI 모두 보고 7회·2/2로 끝났다. USB 후반 약 0.5초에서 평균 절대 오차는 각각 35.0·30.9·15.0 CPS였다. 각 1회 측정이다. 후진 OFF는 첫 중단 뒤 15시 38분에 7회·2/2로 완료했다. 후진 P·PI 전 오른쪽 출발을 먼저 확인한다.

## 12/17 · SENSOR-LINK-70 · 당시 기록 · OFF·P·PI 공중 시험용 소스 반영

[두 보드 변경점](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../verification/57_Speed_Control_Build_2026-12-17_ko.md)

[교체 ZIP](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/TMR_70_replacements.zip) · [반영 전 안내 보관본](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/APPLY_ko.md) · [PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/README.md) · [비교 PDF](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/speed_modes_70_ko.pdf)

[진행일지](2026-12-17_progress.md) · STM32·ESP32 소스 4개를 수정하고 2개를 추가했다. 6개 모두 PC 검증본과 일치한다. 두 프로젝트 모두 사용자 빌드가 성공했고 산출물에서 70회차 변경을 확인했다. 플래시와 실물 동작은 미확인이다.

## 12/17 · SENSOR-LINK-69 · 당시 기록 · 목표 속도와 좌우 출력의 통신 검증

[진행일지](2026-12-17_progress.md) · [PC 통신 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_69/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_69/speed_p_69_ko.pdf)

PC에서 ESP32가 목표를 보내고 STM32가 좌우 출력을 보정해 돌려주는 전 과정을 확인했다. 단독 120건과 재부팅 없는 연속 시험 6개 조합이 모두 예상과 일치했다. 정상 P 시험 62건의 속도·출력 보고 434쌍이 일치했다.

68회차 PC 검사 248건도 재현했다. [기존 정적 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/static_checks.md)는 27건 중 같은 5건이 실패했다.

[실물 Nav2 첫 목표 도착](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)을 우선하고 PCB 1장 검증을 병행한다. 다음은 PC에서 실시간 Nav2 속도 명령을 모의 수신기에 연결해 좌우 목표 속도와 취소·통신 중단 시 정지를 확인하는 일이다. P 전용 화면은 후순위다.

## 12/17 · SENSOR-LINK-68 · 당시 기록 · 출발 후 P 제어 전환과 정지 확인

[진행일지](2026-12-17_progress.md) · [PC 통합 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/speed_p_68_ko.pdf)

기존 STM32 코드의 임시 복사본에 67회차 P 제어를 연결했다. 양쪽 회전 확인 뒤 새 속도로 보정하고 첫 출력부터 1초에 양쪽을 껐다. PC 통합 검사 248건이 예상대로 동작했다.

[별도 정적 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/static_checks.md)는 27건 중 5건이 실패했다. 새 후보를 제외한 복사본에서도 같았다.

다음은 ESP32와 STM32가 P 시험 선택, 목표 속도, 좌우 출력과 종료 사유를 같은 회차로 주고받는지 PC에서 검증하는 일이다. 실제 출발 듀티와 Kp는 미정이다.

## 12/17 · SENSOR-LINK-67 · 당시 기록 · P 제어 C 후보와 엔코더 갱신 시각

[진행일지](2026-12-17_progress.md) · [PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_67/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_67/speed_p_67_ko.pdf) · [C 후보](../../03_Firmware/tests/speed_control_candidate/README.md)

⑤ 중 PC용 C 후보를 작성했다. 66회차 288조건의 요청 69,120개 중 69,109개는 제한 전 수식과 같고, 11개는 100‰ 상한에 걸렸다. 204조건은 상태 검사까지, 84조건은 계산만 대조했다. 양쪽이 이미 회전 중인 공중 조건용 PC 후보이며 기동 로직과 실물용 Kp는 미정이다. 보드 소스 변경·MCU 빌드·플래시·추가 구동은 없었다.

## 12/16 · SENSOR-LINK-66 · 당시 기록 · 같은 목표 속도와 좌우 P 제어 PC 실험

[진행일지](2026-12-16_progress.md) · [평가 방법과 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/speed_p_66_ko.pdf)

③ 평가 기준과 ④ P 제어 PC 실험을 완료했다. 300→320→280→300 CPS의 기본 모델에서 Kp 0.10은 평균 목표 오차를 전진 14.3→8.1, 후진 20.4→12.2 CPS로 줄였다. 목표 변경 6구간 모두 ±20 CPS를 유지했고 ±10 CPS를 유지한 구간은 없었다. 실물용 Kp는 미확정이다.

## 12/16 · SENSOR-LINK-65 · 당시 기록 · 좌우 궤도의 전진·후진 속도 비교

[진행일지](2026-12-16_progress.md) · [분석 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/speed_65_ko.pdf)

54회차 공중 단독 구동 8건에서 6.1~9.9%의 동일 듀티 39개씩을 비교했다. 전진 재출발은 37단계, 후진 재출발은 36단계에서 왼쪽이 빨랐다. 좌우 속도 차이의 중앙값은 각각 왼쪽 +58, +30 CPS였다. 반면 52·53회차 양쪽 동시 감속 7.9→6.0%에서 누적 카운트는 오른쪽이 전진 6.5%, 후진 15.7% 많았다. 구동 조건과 회차가 달라 고정 듀티 보정이나 지면 속도 환산은 보류한다.

## 12/16 · SENSOR-LINK-64 · 당시 기록 · 왼쪽 전진 한 단계 완료와 기록기 자동 종료

[진행일지](2026-12-16_progress.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/README.md)

공중에서 왼쪽만 전진 100‰로 1초 구동한 뒤 화면과 보드 모두 시험 완료·정지를 확인했다. 전환은 2/2였다. 양쪽 PWM과 속도가 0이 된 뒤 ESP32가 DISARM 송신을 시도했고, 91·191 ms 뒤 정지 보고가 연속으로 들어왔다. 누적 카운트는 두 번 모두 좌우 539/0이었다.

PC 기록기 자동 종료와 Chrome 수신 유지를 실물에서 확인했다.

## 12/16 · SENSOR-LINK-63 · 당시 기록 · 공중에서 W 해제 후 정지 보고 두 건 확인

[진행일지](2026-12-16_progress.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/README.md) · [대조 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/checks.txt)

공중에서 왼쪽 전진 100‰(10%) 한 단계 중 사용자가 W를 놓았다. ESP32가 DISARM 송신을 시도한 뒤 20 ms에 승인, 64 ms에 양쪽 PWM 0을 확인했다. 263·363 ms에 속도 0과 누적 카운트 122/0이 연속으로 들어왔다. 실제 `t62`와 STM 보고 4037·4038번이 일치했다.

## 12/16 · SENSOR-LINK-62 · 당시 기록 · 공중 시험 정지 확인과 PC 판독

[진행일지](2026-12-16_progress.md) · [ESP32 교체 코드](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_62.md) · [재생 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/README.md) · [검사 로그](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/checks.txt)

28건 PC 재생에서 59·60회차는 191·361 ms에 확인했다. 나머지 26건은 송신 시각을 가정했다. 7쌍 비교에서 해제 송신과 출력 변화가 같았다. 정상 완료·W 해제 중단·누락 잠금을 구분했다. 공중 시험 결과로 지면 정지 시간을 정할 수 없다.

사용자가 ESP32 빌드·플래시를 마쳤다. 새 화면 24,531바이트가 BIN과 일치했고 대기 보고 65건 모두 시험 준비가 잠겼다. 공중 시험에서 실제 `t62`와 STM 원본 두 보고의 대조는 남아 있다.

## 12/16 · SENSOR-LINK-61 · 당시 기록 · 정지 확인 기한과 연속 보고 비교

[진행일지](2026-12-16_progress.md) · [28건 PC 재생 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_61/README.md)

28건 중 4건은 첫 0 뒤에 오른쪽 속도가 다시 잡혔다. 100 ms 간격으로 두 번 연속 양쪽 출력·속도 0과 누적 카운트 일치를 확인한 뒤에는 관찰 구간 안에서 추가 변화가 없었다.

## 12/16 · SENSOR-LINK-60 · 당시 기록 · 회전 중 W 키 해제

[진행일지](2026-12-16_progress.md) · [실측과 PC 재현](../../assets/logs/sensor_design/2026-12-16_sensor_link_60/README.md)

왼쪽 전진 중 W를 놓아 중단했고 양쪽 정지를 확인했다. ESP32 내부 확인은 261 ms, 조종 탭 요청부터 결과 기록까지는 351 ms였다.

## 12/16 · SENSOR-LINK-59 · 당시 기록 · ESP32 출발·정지 시각 실물 확인

[진행일지](2026-12-16_progress.md) · [교체 코드 ①·②](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_59.md) · [PC 확인 결과와 한계](../../assets/logs/sensor_design/2026-12-16_sensor_link_59/README.md)

[왼쪽 전진 1초 실측](../../assets/logs/sensor_design/2026-12-16_sensor_link_59/left_forward/README.md)에서 ESP32 진단 기록을 확인했다. 화면과 종료 보고 18건 모두 PASS·2/2였다. 왼쪽 +592, 오른쪽 0카운트였다.

## 12/16 · SENSOR-LINK-58 · 당시 기록 · 출발·정지 시각 기록 PC 검증

[진행일지](2026-12-16_progress.md) · [모의 시험 원리 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_58/how_pc_test_ko.pdf) · [기록 형식과 검사 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_58/README.md)

PC에서 ARM 승인 후 경과 시간과 엔코더 표본 나이를 분리하고 정지 승인 누락과 속도 0 보고 지연을 구분했다. 기록 추가 전후 9가지 조건에서 모의 출력값·시각과 기존 관측 필드가 일치했다. 진단은 보드에 미적용이다.

## 12/16 · SENSOR-LINK-57 · 당시 기록 · 첫 출력 전 중단과 정지 미확인

[12월 16일 진행일지](2026-12-16_progress.md) · [6건 분석과 한계](../../assets/logs/sensor_design/2026-12-16_sensor_link_57/README.md) · [한 장 요약](../../assets/logs/sensor_design/2026-12-16_sensor_link_57/timing_57_ko.pdf)

출발 전 중단 두 건을 듀티 측정에서 제외하고 정지 미확인 네 건의 시간 초과를 PC에서 재현했다. 실제 제동 시간과 ARM 직후 세부 판정은 미확정이다.

## 12/16 · SENSOR-LINK-56 · 당시 기록 · 한 회차 기록과 화면 전환

[12월 16일 진행일지](2026-12-16_progress.md) · [기록기와 검증 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_56/README.md)

PC에서 기록 중인 파일로 상태를 조회하고, 한 회차가 끝나면 종료 구간을 남긴 뒤 기록기 연결만 닫게 했다. 11건을 재생해 감속 9건의 완료 단계 428개와 11건의 정지 표본 152행이 전체 기록 분석과 일치했다. USB 전원에서 로컬 상태 조회 5회 동안 같은 Chrome 연결이 유지됐다. 이전 ABORTED를 새 종료로 처리하지 않아 PC에서 기록기를 직접 닫았다. 실제 구동 뒤 자동 종료와 다음 화면 전환은 아직 관측하지 않았다.

## 12/16 · SENSOR-LINK-55 · [12월 16일 진행일지](2026-12-16_progress.md)

[ESP32 교체 코드](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_55.md) · [PC 검사와 재현 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/README.md)

사용자가 ESP32에 55회차를 플래시했다. STM32는 54회차를 유지했다. 실제 ESP32 화면 24,516바이트가 소스와 BIN에 일치했고, 사용자도 Chrome에서 55회차·상태 대기·좌우 0‰·준비 버튼 잠금과 궤도 정지를 확인했다. [왼쪽 전진과 응답 순서 비교](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/left_forward/README.md)에서 52‰까지 유지한 뒤 51‰에서 멎었다. 화면과 보드 모두 50/62에서 ‘중단 · 정지 확인’이었다. 마지막 유지 요청은 승인됐다. 이미 중단된 시험의 요청이 거절되는 경우는 PC에서 두 화면을 각각 다섯 조건으로 재생해 비교했다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · [12월 16일 진행일지](2026-12-16_progress.md)

54회차 설치 후 전진과 후진 감속 8회를 기록했다. S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드는 USB 전원만 유지하고 양쪽 궤도는 정지했다. JP5 U5V, XL4015 #1 보드용 2핀 두 개 분리. 다음은 조종 탭에서 요청 번호와 응답·종료 상태의 수신 순서를 기록할 방법을 점검한다. 정지 조건과 100‰ 상한을 유지한다.

[실측 비교 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · [12월 16일 진행일지](2026-12-16_progress.md)

공중에서 좌우를 따로 구동해 출발과 유지 조건을 대조했다. 브라우저 재연결과 ARM 직후 무효 표본, 정지 확인 지연부터 PC에서 점검한다. 실물은 오른쪽 전진 100→45‰ 단계별 감소가 남았다.

[검증 55](../verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/16 · SENSOR-LINK-52**　[저속 듀티 시험](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/README.md)　STM32·ESP32 모두 실제 PWM 시험판으로 교체했다. 공중 고정 전용으로 연속 증가·감소와 정지 후 재출발을 지원한다. 상한은 100‰(10%)다. 이전 첫 계산 전용 절차를 사용하지 않는다.

**12/16 새벽 · SENSOR-LINK-51**　[진행일지](2026-12-16_progress.md) · [실측 재분석과 PC 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_51/README.md)　출발과 유지 판정을 구분했다. 마지막 움직임부터 정지 대기를 세도록 PC 모형을 수정하고 40건을 검사했다. 실물은 49회차 상태다.

**12/15 밤 · SENSOR-LINK-50**　[전진·후진 100단계 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_50/README.md)　연속 증가·감소와 정지 후 재출발 등 여섯 계획의 전환 804개를 화면과 모의 UART에서 대조했다. 미출발 때 0.5초 만에 중단되므로 출발과 유지 조건을 따로 확인한다. 실물은 49회차의 첫 계산 전용 상태다.

**12/15 밤 · SENSOR-LINK-49**　[실물에서 첫 듀티 +1‰ 계산과 해제 확인](../../assets/logs/sensor_design/2026-12-15_sensor_link_49/README.md)　사용자가 두 보드를 플래시했다. 전진 증가 한 회차에서 첫 값 +1‰를 확인했다. PWM 보고값은 계속 0이었고 궤도도 정지했다. 현재는 첫 계산 전용 펌웨어다.

**12/15 저녁 · SENSOR-LINK-48**　[48회차 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_48/README.md) · [검사 출력](../../assets/logs/sensor_design/2026-12-15_sensor_link_48/checks.txt) · [입력 위치와 완성 코드](../../03_Firmware/tests/esp_duty_firmware_candidate/README.md)　일반 제어 98건과 시험 모드 2,908건이 예상과 일치했다. 실제 내장 화면으로 PC에서 계산 완료와 연결 종료를 확인했다. [저장본 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_48/saved.txt)도 통과했다. [사용자 ESP-IDF 빌드와 BIN 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_48/build.txt)까지 확인했다.

**12/15 저녁 · SENSOR-LINK-47**　[47회차 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_47/README.md) · [검사 출력](../../assets/logs/sensor_design/2026-12-15_sensor_link_47/checks.txt)　브라우저와 C 모형 연동 34건, 메시지 39건, 화면 설정 8건이 모두 예상과 일치했다. 해제 승인과 새 정지 표본을 확인한 뒤에만 첫 값을 표시했다. 다음은 ESP32 시험 전용 화면과 통신 코드 입력안이다.

**12/15 저녁 · SENSOR-LINK-46**　[46회차 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_46/README.md) · [검사 출력](../../assets/logs/sensor_design/2026-12-15_sensor_link_46/checks.txt)　시험 탭 종료·통신 단절·입력 해제 시 허가 철회와 재연결 후 재시작 차단을 확인했다. 관찰 탭 종료는 시험에 영향을 주지 않았다. 시험 모드 2,908건과 기존 제어 98건이 예상과 일치했다. 다음은 브라우저 입력과 결과 표시의 PC 검증이다.

**12/15 저녁 · SENSOR-LINK-45**　[45회차 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_45/README.md) · [실행 원본](../../assets/logs/sensor_design/2026-12-15_sensor_link_45/checks.txt)　첫 계산값과 해제 후 새 정지 표본을 함께 확인했다. 387건 모두 예상과 일치했다. 다음은 ESP32에서 일반 조종·진단과 시험의 UART 사용을 분리하고 연결이 끊길 때 시험 허가 철회를 PC에서 검증하는 단계다.

**12/15 저녁 · [SENSOR-LINK-44](../../assets/logs/sensor_design/2026-12-15_sensor_link_44/README.md)**　[STM32 입력안](../../03_Firmware/tests/duty_preview_candidate/README.md)에서 듀티 시험을 따로 선택하고 PWM을 시작하지 않은 채 첫 값만 계산했다. [저장본 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_44/saved.txt) 통과. [Debug 빌드와 ELF 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_44/build.txt) 오류·경고 0건. 다음은 ESP32 시험 송수신을 PC에서 확인한다.

**12/15 저녁 · [SENSOR-LINK-43](../../assets/logs/sensor_design/2026-12-15_sensor_link_43/README.md)**　PC에서 기동 DISARM과 시험 중 해제를 구분했다. 기동 10건 통과. 다음은 일반 조종과 시험 선택을 분리하는 STM32 무출력 연결부 설계다.

**12/15 저녁 · [SENSOR-LINK-42](../../assets/logs/sensor_design/2026-12-15_sensor_link_42/README.md)**　듀티 시험 시작·유지 명령과 기존 DISARM을 PC에서 검증했다. 회차 61건·분할 수신 109건 통과. [저장본 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_42/saved.txt)도 통과했다. [사용자 Debug 빌드](../../assets/logs/sensor_design/2026-12-15_sensor_link_42/build.txt) 오류·경고 0건.

**12/15 저녁 · [SENSOR-LINK-41](../../assets/logs/sensor_design/2026-12-15_sensor_link_41/README.md)**　[사용자 Debug 빌드](../../assets/logs/sensor_design/2026-12-15_sensor_link_40/build.txt) 오류·경고 0건. 미호출 함수는 최종 ELF에서 제외됐다. PC 무출력 검사 30건 통과. 다음은 시험 전용 UART 명령 설계다.

**12/15 저녁 · [SENSOR-LINK-40](../../assets/logs/sensor_design/2026-12-15_sensor_link_40/README.md)**　[39회차 상한 검토](../../assets/logs/sensor_design/2026-12-15_sensor_link_39/README.md) 이후 STM32 시험 순서와 중단 판정을 PC에서 확인했다. [두 파일 저장본 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_40/saved.txt)까지 완료했다. 다음은 무출력 통합 검토다.

**12/15 저녁 · [SENSOR-LINK-38](../../assets/logs/sensor_design/2026-12-15_sensor_link_38/README.md)**　공중 전진에서 정지 출발 60·감속 100 → 50은 양쪽 회전 유지, 정지 출발 50·감속 100 → 40은 오른쪽 정체. 다음은 PC에서 한쪽 미출발과 회전 중 정체를 구분하는 검사다.

[12/15 진행일지](2026-12-15_progress.md) · [21~35회차 결과와 한계](../verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [PCB 수령·검수](../verification/51_RevA3_First_Board_Inspection_ko.md) · [일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

### 회차별 기록

**12/15 저녁 · [SENSOR-LINK-37](../../assets/logs/sensor_design/2026-12-15_sensor_link_37/README.md)**　[36회차 플래시와 잠금](../../assets/logs/sensor_design/2026-12-15_sensor_link_36/README.md)에 이어 무구동으로 저속 선택·취소를 확인했다. 다음은 저속 출발과 회전 유지 실측 준비다.

**12/15 새벽 · [SENSOR-LINK-35](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)**　[ESP32 저속 시험 화면](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [교체 코드](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt)　PC에서 정상 24개 조합과 중단·오류 45개를 확인했다. 사용자가 PAGE를 반영했고 저장본 PC 검사를 통과했다. ESP-IDF 빌드 성공, 앱 파티션 12% 여유. 플래시와 실물 시험은 남았다.

**12/15 새벽 · [SENSOR-LINK-34](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md)**　[모의 화면](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.png) · [12/15 진행](2026-12-15_progress.md)　정지 출발·출력 하향의 정상 24개 조합과 예외 29개를 PC에서 검증했다. 이 모형을 바탕으로 35회차 조종 화면을 설계했다.

**12/14 밤 · [SENSOR-LINK-33](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)**　[출발과 회전 유지 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png)　5%에서 정지 후 출발한 근거가 부족하다. 기존 직진 입력의 좌우 출력을 양방향 100단계씩 계산했다. 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-32](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)**　[궤도와 차체 속도 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/compare.html)　전진 100 mm/s 요청에서 엔코더 81.5, LiDAR 80.9 mm/s가 중앙값이었다. 회전 중 밀림과 안쪽 궤도 카운트 정체를 구분했다. PC 후보의 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-31](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)**　[Nav2 입력과 PWM 방향 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/compare.html)　PC에서 7회 주행의 이동 입력 844개를 530개 CMD로 변환하고 취소·갱신 중단·재연결을 모사했다. 일부 조합에서 궤도 목표와 PWM 부호가 반대여서 PC 후보에서 차단했다. 실물 전송은 보류한다.

**12/14 밤 · [SENSOR-LINK-30](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)**　[취소 전후 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/compare.html)　가상 주행 6회 중 2회에서 취소 후 전진 값이 다시 나왔다. 최종 출력을 먼저 닫아 Gazebo 쪽에서 받은 취소 후 명령 549개 모두 0을 확인했다.

**12/14 밤 · [ROOM-02 비교 화면](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/compare.html)**　[밀림 보정 후보](../../assets/logs/sensor_design/2026-12-14_room_02_slip/README.md)로 회전 구간 SLAM과 AMCL 간 최대 차이가 18.63 → 2.80 cm로 줄었다. [29회차 Nav2 가상 주행](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)은 별도로 3회 도착, 평균 오차 2.85 cm였다. 취소 직후 전진 명령 1건이 더 관측됐다. 실물 적용은 보류한다.

**12/14 저녁 · [ROOM-02 위치 검증](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)**　[회전 중 밀림과 AMCL 비교](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/compare.html)　같은 주행의 SLAM과 보정본 AMCL 위치 차이 중앙값 2.83 cm, 최대 18.63 cm. [Space 해제 분석](../../assets/logs/sensor_design/2026-12-14_space/README.md)에서 83.2초는 정지 구간으로 확인했다. 사용자는 Space 후 구동이 차단된다고 설명했다. 별도 재시험은 생략한다.

**12/14 저녁 · [ROOM-02 새 지도](../../assets/logs/sensor_design/2026-12-14_room_02/README.md)**　[거울과 가림막 보정 전후](../../assets/logs/sensor_design/2026-12-14_room_02/map.html)　원본·보정본 각각 13,340칸 일치. 방 중앙 경로 계획을 확인했다. 실제 단차선과 정지 여유는 미확인으로 자율주행을 보류한다.

**12/14**　[12/14 실물 지도·통신·AMCL](2026-12-14_progress.md) · [검증 53](../verification/53_Room_Map_and_WiFi_2026-12-14_ko.md)

[28회차 가상 LiDAR·AMCL](../../assets/logs/sensor_design/2026-12-14_sensor_link_28/README.md)　방 중앙 가상 주행에서 도착 오차가 줄었다. 신발장 단차는 5cm이고 경계 미확인으로 실물 자율주행은 보류한다.

### 이전 기록

**12/13 · 무선 센서와 만능기판 전체 배선도.** 정지 상태에서 USB와 Wi-Fi 자이로 352개가 일치했다. S1 OFF, LiPo·두 보드 USB 분리. [기록과 재개점](2026-12-13_progress.md) · [Rev C 전체 배선 PDF](../../09_Electrical_Design/VeroRoute/exports/TMR_Perfboard_RevC_CURRENT.pdf)

**12/12 · C1 유선·무선 벤치.** RViz에서 거리 변화와 왼쪽 방향을 확인했다. 무선 290프레임, 별도 왼쪽 표적 282스캔을 저장했다. [실측과 근거](2026-12-12_progress.md)

**12/11 · C1 수령과 USB 첫 스캔.** 동봉 어댑터에서 정면 상자의 거리와 가로 이동을 측정했다. [12/11 기록](2026-12-11_progress.md)

**12/09 · BNO085 수동 회전.** UART 1,212표본과 반시계 회전 Z축 양수를 확인했다. B2 리셋에서는 첫 자이로 표본이 3/3회, USB 전원 재연결에서는 0/3회 수신됐다. 다음은 USB 재연결 때의 설정 응답 추적이다. [측정과 일정 변경](2026-12-09_progress.md#실물-imu-회전-수신과-일정-변경)

**12/09 · 실물 LiDAR 주문 완료.** 디바이스마트에 RPLIDAR C1을 주문했다. [주문과 수령 후 첫 시험](2026-12-09_progress.md#실물-lidar-주문과-쉴드-조립-공구-확인)

**12/09 · 6채널 PC 환산.** 45행 측정 대조표와 12/10 예정이던 전류·온도 환산 및 무효 처리를 확인했다. [여섯 입력과 실제 계산 예제](2026-12-09_progress.md)

**12/08 실측·발주.** NUCLEO 수집·복구·온도 평균, 전류·온도 센서와 K1 개방 조건의 전후단 전압을 확인했다. 국내 부품과 JLCPCB 미실장 PCB 5장은 주문 완료했다. [실측과 발주 기록](2026-12-08_progress.md) · [입고 전후 개정 일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

**12/07 견적 비교.** 국내 부품 주문을 확인하고 JLCPCB와 한샘디지텍의 기판 견적을 비교했다. [업체 비교](2026-12-07_progress.md)

**12/03 RevA.3 발주 준비 완료 · 주문 전.** 시간대별 장바구니와 업체 뷰어의 147개 홀 대조를 기록했다. [12/03 마감과 발주 순서](2026-12-03_progress.md) · [예비분 포함 최종 구매표](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_DeviceMart_Cart_2026-12-03.xlsx)

**12/02** · RevA.3 발주 준비 마감. 쉴드 43자리와 차체 부자재 10종의 구매 수량을 대조하고 기본 PDF와 일정표를 갱신했다. U2 1개·감지 하네스 2개 납기, 집에서 확인할 품목, 실제 제작업체 미리보기가 남았다. [12/02 마감과 재개점](2026-12-02_progress.md) · [발주 수량표](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_Order_BOM_2026-12-01.xlsx)

[12/01 K1·CAN 실측, CAD와 제조 파일](2026-12-01_progress.md) · [11/28 모니터 쉴드 필터 재배치 · GND 면·양면 배선 검증](2026-11-28_progress.md) · [11/27 집 벤치와 기상 후 작업](2026-11-27_progress.md) · [11/25 진행·재개점](2026-11-25_progress.md) · [11/24 G1·GATE-02](2026-11-24_progress.md)

**11/27 · 실물 계측과 시뮬레이션.** TMR이 Gazebo에서 벽 뒤 목표 P05에 도착했다. Nav2는 4.30 cm, A* 경로·AMCL 위치 보정·PPO 속도 제어는 두 번 실행해 8.49 cm와 8.10 cm 오차였다. 세 회차 모두 장애물 접촉 0회와 2초 이상 정지를 확인했다. 기본 주행은 Nav2다. 노트북에서는 ELEC-01 보호 회로를 검토한다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 12/08에 상태 B의 60.2초 수신과 TIM2 중단·복구를 확인했다. [측정 기록](2026-12-08_progress.md) [7채널 벤치 실측](../verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [결과·실패 회차·재현 명령](../verification/48_Simulation_Gate02_2026-11-24_ko.md)

**11/22 Ubuntu 시뮬레이션.** TMR 가상 LiDAR의 `/scan` 프레임·시각·정면 1m 거리·RViz 표시를 확인했다. NAV-01 임시 방에서 고정 지도와 AMCL을 연결했고 전진 후 위치 갱신·정지·스캔 정렬을 확인했다. 다음은 TMR의 첫 Nav2 목표 이동이다. [실습 기록](2026-11-22_progress.md)

**11/21 Ubuntu 시뮬레이션 마감.** TMR의 정지 자세, 전진·후진·좌우 회전 및 0 명령 정지를 확인했다. 사용자가 각속도를 직접 수정한 회차의 명령·오도메트리·월드 결과, 최종 TF와 임시 센서 위치를 보존했다. 다음은 SIM-04 가상 LiDAR와 `/scan`이다. [실습 및 마감 기록](2026-11-21_progress.md)

**11/20 TMR 시뮬레이션:** TurtleBot3의 Nav2 목표 이동을 확인하고 TMR 토픽·TF 규약과 첫 Xacro 모델을 작성했다. 빌드·TF·RViz 렌더링 확인 뒤 모델 배치를 함께 검토한다. 초기 ADC 실측은 NUCLEO·저전압 시험 입력·임시 배선으로 별도 진행한다. [현재 재개점](../handoff/CURRENT_SESSION_CONTEXT.md) · [11/20 기록](2026-11-20_progress.md#tmr-첫-차체-모델-sim-02)

**11/20 비실물 대조:** [결과46](../verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md) — 부품/선재 기록과 계산·기존 시험 대조 완료. 현재 남은 설계/기록 수용과 실물 증거를 구분하며 이전 날짜의 다음 작업을 재실행하지 않는다.


**MVP 수용 기록 · 2026-11-20:** [수용 변경안 채택44 §10](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)으로 **T005A PASS — 모터 분리·시험한 정상 전원 구성의 공급 차단/PWM 정지/무자동 재출발 기능 범위**. 수치 잔류 전압/에너지·전체 역급전 수용은 OPEN이다. 상위9 PASS·4 PARTIAL, T007 나머지 선행/정량 실측은 BLOCKED. 120fps 촬영 설정 보고를 확보했다. 수시로 바뀌는 모터 연결 상태와 다음 무전원 준비는 현재 인수인계/결정44의 최신 실물 기록을 따른다. 잔여 선행 수용과 정지 측정 준비가 남아 있다. K1 양쪽12AWG 확인으로14AWG 기반 교체/공구 구매 요구는 철회됐다. 새 회로/실물/빌드·플래시/외부 게시 없음. 아래 날짜별 판정은 당시 이력이다.

**이전 수용 검토 — 2026-11-19:** UT210E·9.95kΩ 부하 진단과 전원 분리·저항 제거를 완료했다. 이어 T005A의 여섯 정상 동작 근거를 대조하고 [수용 범위 변경안44 §9](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)를 작성했다. 정상 기능의 한정 PASS와 수치 rail-off/잔류 에너지 OPEN을 분리하는 제안으로 **아직 미채택**이다. 다음은 사용자 검토. T005A PARTIAL/T007 BLOCKED·상위9 PASS·4 PARTIAL 유지. 모터 전력4선은 분리 상태이며 새 구동 지시가 아니다. [진행 기록](2026-11-19_progress.md). 아래는 앞선 구성 정정과 이전 이력이다.

**이전 구성 정정 — 2026-11-19:** **+버스바→K1 30번은12AWG, K1 87번→MDD10A B+도 중간 접속 없는12AWG**로 사용자 확인됐다. 새 배선 변경이 아니다.280756-4 지정 도체 범위12–10AWG에 포함되므로14AWG 불일치 지적과 이에 따른 선재/단자/압착기 추가 구매·교체 요구를 철회한다. 기존 손당김 미분리 보고는 보존하고 반복하지 않는다. [최종 정정 §9.9](../plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md). 상위9 PASS·4 PARTIAL, T005A PARTIAL/T007 BLOCKED 유지. 다음은 기존 전원 차단·실제 정지 수용 검토다.

**검토 중 · 2026-11-18:** [11/18 계획 작성 기록](2026-11-18_progress.md). 최종 완성까지의 계획 검토본을 작성했다. 실제 회로/코드/시험은 변경하지 않았으며 다음은 사용자 검토다.

**직전 마감 · 2026-11-17:** 보호 저항의 목적은 합선 판별이 아닌 전류 제한이다. 지속 단락 정격/설치 조건을 확인하고 TCR는 오차 상한 비교로 검토 깊이를 제한한다. 보유24AWG는 실리콘 피복 연선이라는 사용자 보고를 반영했다. 내부1TB SSD 절반을 Ubuntu 듀얼부팅에 배정할 계획이며11/19 백업·점검→조건 충족 시11/20 전환을 권고한다. PCB와 가상 IMU/LiDAR·odom/TF·Nav2를 병행하고 RL은 기준선 이후 선택적으로 비교한다. 새 설치/구현·실측 완료는 아니다. [새 단계·일자별 계획](../plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md) · [11/17 기록](2026-11-17_progress.md) · [검증/게시](../../assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래 날짜별 설명은 당시 범위다.

**이전 · 2026-11-15 마감:** B Retry01의 평균 효과와5mV 편향 잔류를 확인했고 사용자는 편향이 평균으로 제거되지 않음을 이해했다고 보고했다. C는 사용자 선택으로 실행 생략.03_15 감지선 단락의 R7 유무 비교 회로·CSV·워크북을 확보했다(공급7.266mA 대8.000A). 실제 ADC 잡음/보호/열 검증이나 제작 CAD 반영은 아니다. 다음은 J7/J8 하네스·설치 조건 → 보호 저항 정격 대조이며 새 감지선 사양은 미정이다. 수기 전체 완료는 미보고, NotebookLM 별도. [진행·근거](2026-11-15_progress.md) · [배터리 ADC 제조사 근거](../../09_Electrical_Design/31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md).

**이전 · 2026-11-14 마감:** 실습 A·B의 사용자 KiCad 원본과 CSV 후처리 결과를 확보했다. B는 VADC 뒤에 가상 잡음을 더해 평균의 효과를 관찰한 학습 모델이며, 실제 RC 잡음 억제·ADC 잡음 예산 검증이 아니다. 사용자가 B의 의미가 불분명하다고 밝혀 목적을 다시 설명했으며 수기·이해 완료는 미보고다. 다음은 B의 목적·결론을 짧게 연결해 확인한 뒤 기존 C(주기성 성분·alias) → 03_15 감지선 단락 실습 → 하네스·보호 정격 검토다. B 반복 실행이나 새 HTML/FFT 실습을 자동 추가하지 않는다.  [마감·재개 근거](2026-11-14_progress.md).

**이전 · 2026-11-14:** [실습 B 사용자 CSV와 평균 결과](2026-11-14_progress.md). B 회로/워크북/10초 CSV를 확인하고2kHz/200개 평균을 계산했다. 표준편차2.995477mV→0.221188mV, 고정 오차5mV 유지. 현재 B 결과 해석/필기 단계이며 사용자 이해 완료는 미보고다. C/단락 실습은 이후다. B HTML은 별도 가상 표본 보조 자료다. 아래 현재/다음 문구는 각 작성 당시 이력이다.

**이전 · 2026-11-13 순서 변경:** 사용자 요청으로 미뤄진37-4/40-2통합실습을먼저진행한다. 첫A-1은04_01 입력파형설정이며저장/실행/관측전. 단락실습은이후다. [오늘기록](2026-11-13_progress.md).

**이전 · 2026-11-13:** 사용자가 고장 위치와 변화 이해를 위해 KiCad실습 추가를 요청했다. [단락 실습 안내·진행](2026-11-13_progress.md)을 작성했으며 다음은 사용자03_15구성/저장본 확인이다. 아직실행/관측전이며 부품정격검토는실습뒤로이동한다.

**이전 · 2026-11-13 설계 적용:** [감지 분기 조건표·보호 방식 비교](2026-11-13_progress.md). 출발점 직렬2.2kΩ을 우선 검토값으로 제안했다. 다음은 하네스/설치 조건과 저항 후보 정격 대조다. 정상 환산비 변화와 지속 단락 전력을 계산했으며 회로 반영/실측 전이다.

**이전 · 2026-11-13 후속:** [41-6/41-7 번호 정돈과41-8 검증 기준](2026-11-13_progress.md). 출발점 보호/보드 입력 보호를 독립 절로 나누고 정상 측정·고장 보호·데이터 유효성의 기준과 우선순위를 작성했다. 다음은 J7/J8 감지 분기 조건표와 출발점 보호 방식 비교다. 수기·이해/실측 완료는 별도이며 아래는 작성 당시 이력이다.

**이전 · 2026-11-13 후속:** [41-6 보드 입구·ADC 앞 보호/측정 영향](2026-11-13_progress.md). 가상24V 저항망 모델, 공급 감시와 외부 과전압의 차이, 클램프 귀환/역급전, 추가 누설1µA의 입력 환산 약30.1mV를 정리했다. 다음은 같은41-6의 고장별 검증 기준표·보완 우선순위다. 자료 작성·수기/이해·실측과 전체 절 완료는 별도다.

**이전 · 2026-11-13 마감 후 재개:** [41-6 감지선 출발점 보호 자료 작성](2026-11-13_progress.md). 저항 앞 단락의 경로, 정상/고장 전류 구분, 분기 보호 요구를 정리했다. 다음은 같은41-6의 보드 입구·ADC 앞 보호와 측정 영향이다. 수기·이해/실측과41-6 전체 완료는 별도이며 아래 마감 이후의 로컬 후속이다.

**이전 · 2026-11-13 마감:** 41-1~41-5 포트·정상조건·전원 전이·고장/오접속 설명 자료와 기본 도면·보고서/자료 최신화 누락 수정을 마감한다. 사용자 수기/이해 완료는 미보고이며 ADC 구현·실측/보호 PASS와 구분한다. 다음은41-6 보호 경로·검증 기준이다. [마감 기록](2026-11-13_progress.md). 아래는 당시 이력이며 실제 게시 상태는 마감 영수증을 따른다.

**이전 · 2026-11-12 마감:** 40-2의 블록 평균·G(f)·두 단계 alias와 40-3 온도 창 비교를 정리했다. 온도 A(1초 평균)를 비교 기준으로 유지하며 B(최근0.5초 평균/출력1Hz)는 응답 개선 대안이다. 사용자는 마지막 B안의 진폭비/alias 구분 이해를 보고했다. 자료 작성·사용자 수기·실제 구현/검증은 별도다. **다음은 포트·전원 조건표**이며 새 정현파/PWM/FFT 실습을 추가하지 않는다.

[11/12 실적·마감](2026-11-12_progress.md) · [게시 영수증](../../assets/logs/pcb_design/2026-11-12_sampling_filter_closeout/README.md). 아래의 현재/다음/로컬 미게시 문구는 각 작성 당시 이력이다.

**이전 · 2026-11-12:** [alias 검토 목적과 보드 처리 구분](2026-11-12_progress.md). 현재 계획은 ADC 수집·평균·환산이며 FFT 기반 잡음 식별/자동 필터 조정 기능을 추가하지 않았다.40-3 비교 기준과 다음 포트·전원 조건표 순서는 유지한다.

**이전 · 2026-11-11:** 사용자40-2 부분 이해 보고 후 [40-3 온도 평균 창 비교](2026-11-11_progress.md)를 진행했다.1초 평균은 명목 최대응답 약1.975초, 최근0.5초 평균은 약1.487초이나 간섭 감쇠가 약해진다. 온도1초 평균을 비교 기준으로 유지하며 다음은 포트·전원 조건표다. 아래는 이전 질문별 진행 이력이다.

**이전 질문 · 2026-11-11:** [40-2 진폭비 G(f) 개념 보충](2026-11-11_progress.md). 시간 관계 복습에 이어 중심 전압과 변동 진폭, 평균의 상쇄, 사인 비와 수치 대입을 설명했다. 사용자 이해 완료 보고와 자료 작성은 구분한다.

**이전 우선 · 2026-11-11:** 사용자가40-2 블록 평균·응답 시간부터 이해하지 못했다고 보고하여 [수기용 시간 관계 복습](2026-11-11_progress.md)을 작성했다.40-3 온도 평균 창 비교보다40-2 이해 보완을 먼저 진행한다. 아래40-3 자료 작성과 사용자 이해 상태를 구분한다.

**이전 · 2026-11-11:** [40-3 수집·필터 조건표](2026-11-11_progress.md)를 작성했다. 전류·전압 2kHz/200개를 비교 기준으로 유지하며, 온도 1초 평균의 응답 여유를 확인했다. 다음은 같은 40-3의 온도 평균 창 비교 → 포트·전원 조건표다. 아래 11/8 문구는 당시 진행/게시 이력이다.

**11/8 후속 — 40-2 자료 작성 완료:** 평균의 주파수 응답과 두 단계alias를 계산했다. 다음은40-3 수집·필터 조건표이며2kHz/200개는 비교 후보로 유지한다. [진행 근거](2026-11-08_progress.md). 사용자40-2 수기/이해 완료는 미보고이며 로컬 후속이다.

**11/8 마감 후 학습:** 사용자37-2수기·두시정수원리이해보고를반영하고40-2블록평균/응답시간을작성했다. 다음은주파수응답/PWM alias비교다. [후속기록](2026-11-08_progress.md#후속--37-2-수기원리-이해-보고와40-2-시간-비교). 로컬후속이며아래게시마감과구분한다.

**이전 마감 · 2026-11-08:** [14장·37-2 실습과 위임받은 Notion 필기 마감](2026-11-08_progress.md). 사용자 관측/계산/필기 작성/이해 상태를 구분했다. 다음은 C2 제외 근사와 포함 모델 차이 → VADC 노드 전류식부터 복습이다. 40-2로 바로 넘어가지 않는다. 게시 결과는11/8 영수증을 따른다.

아래11/7 문구는 중간 진행과 이전 CAD 마감 이력이다.

**11/7 후속 — 14장 정량 보완 완료:** [1τ/99% 방전 커서·PNG/CSV/워크북 확인](../../assets/logs/pcb_design/2026-11-07_discharge_check/README.md).872.468678mV/23.8408803mV 관측과CSV 출력 정밀도 한계를 기록했다. 다음은37-2 정상 ON 입력 정착의 사용자 회로 준비다. 새 실습 실행/외부 게시 전이다.

**11/7 후속 — 40장 이전 실습 점검:** [장별 근거와 다음 실습 권고](../../assets/logs/pcb_design/2026-11-07_pre40_practice_audit/README.md).14장 방전 커서 전압의 정량 보완과37-2 정상 ON 입력 정착 실습을 우선 권고한다.36·38 계산 실습은 선택,37-4는40-2와 통합하며 새 실습 실행은 아직 없다.

**11/7 마감 후 학습 재개:** [40-1 측정 목적·7개 신호 수집 시간 예산](2026-11-07_progress.md#마감-뒤-새-작업--수집필터-설계-시작). 14MHz·480cycles에서7변환246µs, 채널당2kHz를 모터 운용 우선 비교안으로 제안했다. 다음은40-2 평균·응답·PWM alias 계산이다. 기존100Hz DC 시험 유지, 설정 구현/실측 전이며 이번은 로컬 후속이다.

**이전 마감 · 2026-11-07:** [11/6 Shield 연결/ERC0/0·MVP 도면 최신화·다섯 항목 마감](2026-11-07_progress.md). 다음은 수집·필터 표와 포트·전원 조건표다. 실제 게시 결과는 마감 기록의 영수증을 따른다. 기존19개 무관한 변경과 MVP/실물 검증 경계를 유지한다.

아래는 각 시점의 이전 이력이다.

**11/5 마감 후 학습 재개:** [39-3 최종 판단표와 KiCad 회로도 인계](2026-11-05_progress.md)까지 설명 자료를 작성했다. 목표/현재 회로 유지와39-2 기준으로 전압2채널 초안을 구체화하는 판단,오차 합산/판정/연결/ERC/후속 검증을 정리했다. 다음은 기존 TMR_Monitor_Shield_RevA 초안과2채널 계약 대조·반영 범위/연결표다. 자료39-3과 필기 완료 보고36-19를 구분하며 실제 잡음·계수·잔차는 후속 실측 항목이다. 이번도 로컬 후속으로 아래 마감 게시 범위와 구분한다. NotebookLM은 별도 작업이다.

아래 요약은 각 작업 당시 이력이다.

**11/5 마감:** 공중 전류/온도 관측4건과 정정·전원 분리 완료 기록. 장시간 열적 수용은 미완료, 기존 MVP 판정 유지. 학습 자료37-3까지/다음37-4. 후속 요청으로 NotebookLM 전체14단원 제작 안내와 한 노트북용39소스 묶음 준비; 업로드/영상 생성은 미실행. [실적·게시 기록](2026-11-05_progress.md).

**학습 실적 · 2026-11-05:** [37-3 ADC 취득·채널 전환](2026-11-05_progress.md). 내부 RADC/CADC·외부 입력 모델·VREFINT 최소 취득 시간과 현재 클록을 대조했다.14MHz·480cycles는 향후 검증 후보이며 구현/실측 PASS가 아니다. 다음37-4 잡음/처리이며 이번 마감의 실제 게시 범위는 11/5 진행 기록과 게시 영수증을 따른다.

**이전 마감 · 2026-11-04:** [11/3 필기30~35·문서/폴더 점검](2026-11-04_progress.md). 전원/연결/상태/후보 판단 자료를 마감하고 현재 안내/계획/메모리를36절 전체 전압 오차 예산으로 맞췄다. 실물/정확도/제작 승인은 계속 미완료. Git·Notion·Calendar의 실제 완료 범위는 게시 영수증을 따른다.

아래는 날짜별 당시 진행 이력이다.

**진행 중 · 2026-11-03:** [전압 보호회로 필기30~35](2026-11-03_progress.md). 전원/핀/상태 초안과 후보 판단을 작성했다. TPS3840PL30–TMUX1511은 후속 계산 후보로 유지, 최종 부품/제작 승인은 보류했다. CT-open tD는MAX50µs로 정정했다. 다음36절 보호 부하 포함 전체 전압 오차 예산이며, 실제 전원 과도·잔류/ADC 유효화·정확도 검증은 남는다. 실물/제작 검증과 외부 게시 완료를 뜻하지 않는다.

**이전 마감 · 2026-10-31:** [전압 ADC 부품 조건·제어 초안](2026-10-31_progress.md). 사용자 TRAN에서 고정30µs 검출 지연과 가정한 빠른 하강을 확인했고, 보호 부하 포함 ±0.1% OP 최대/최소 VADC2.37547/2.36724V를 확인했다. TMUX1511·STM32·TPS3840의 조건별 규격, 기준 계기/온도 오차, VIT−/VIT+·하강/복귀 지연을 학습했다. Nucleo의 실제 VDDA/VDD 전원 경로와 취출 지점을 확인하고, TPS3840PL30–TMUX1511 연결 초안의 MR/CT/SEL/디커플링·시작/하강/복귀 조건을 정리한다. 이후 후보 채택/남은 실측 조건 → 전체 ±0.10V 오차 예산 → 준비된 제작 회로도/ERC로 이어간다. 전체 설계/보호 검증은 진행 중이며 아래 다음 작업은 당시 이력이다.

**이전 마감 · 2026-10-30:** [전압 ADC 공차·보정·차단·방전](2026-10-30_progress.md). 전압 분압의 공차·보정·가정한1µA 누설과 일반 스위치 ON/OFF·VDDA 연동·C2 방전을 사용자 GUI에서 확인했다. ON/OFF VADC는2.37135V/123.143µV, 마지막 TRAN은701행과 지수형 하강을 관찰했다. 03_09 저장 모델에서 실제 ADC 쪽 정전용량과 감지/차단 지연의 근거·적용 조건부터 정리한다. 이후 보호 구조에 맞는 환산비와 ±0.10V 오차 예산으로 복귀한다. 100pF는가정이며실물보호미검증. 아래각회차의다음작업은당시이력이다.

**이전 · [10/29 시뮬레이션 학습 마감](2026-10-29_progress.md):** 10/28전류RC·NTC25/50·전압분압OP/AC사용자실습과PNG/CSV저장완료. 상세학습노트20·설계판단24·기존현재상태를맞췄다. 다음전압±0.10V오차예산·보호조건,실물/제작승인아님. 아래이전재개점은당시이력이다.

- **[10/28 마감 후 RC 시뮬레이션](2026-10-28_progress.md#마감-후-새-작업--전류-rc-시뮬레이션과-순서-조정):** 사용자 제안으로 전류 RC→NTC 모델 비교를 기존 전원/보호 계획 앞에 추가. KiCad 전류12k/100nF 모델의 ngspice AC/계단 해석·계산 대조 완료, fc132.63Hz·99% 도달5.53ms. 다음 NTC 모델 후 기존 전원/보호→전압2채널로 복귀. 로컬 저장, 부품 확정/실물 검증 아님.

- **[10/28 설계 문서 마감](2026-10-28_progress.md):** 10/27 비교 평가·AI 후속안·정확도 범위·전류/온도 명세를 마감하고 센서 단독 검증 방법/미결을 보충했다. 다음은 전원/보호와 전압2채널, 실물 NOT_RUN. Git·기존 Calendar·Notion의 실제 게시 근거는 해당 기록을 따른다. 아래 각 회차의 다음 작업/미게시 표기는 당시 이력이다.

- **[10/27 전류·온도 검증 명세](2026-10-27_progress.md):** [전류22](../../09_Electrical_Design/22_Current_Channel_Verification_Spec_2026-10-27_ko.md) · [온도23](../../09_Electrical_Design/23_Temperature_Channel_Verification_Spec_2026-10-27_ko.md). 시험용 오차 배분·기준 장비 경계·보정/독립점·회차 기록을 작성했다. 실물 NOT_RUN, 다음은 전원/보호 미결과 전압2채널 설계다. 아래3-1 재개 표기는 당시 이력이다.

- **[10/27 정확도 범위 보충 노트·Notion 저장](2026-10-27_progress.md):** [3-1 보충](../../07_Embedded_Learning_Notes/01_Concept_Notes/19_Total_Measurement_vs_Input_Chain_Accuracy_ko.md) · [Notion](https://app.notion.com/p/406a7326f87b81d0a897f34791e226c8). 센서 포함 전류 시험/센서 제외 전압 대입의 경계·계산·보정·허용치 차이를 설명했다. 본문 재조회·기존 학습 페이지 연결, 실물 NOT_RUN·PCB 3-1 재개점 유지.

- **[10/27 AI 후속 계획 문서화](2026-10-27_progress.md):** [노트북 AI 계획](../plans/2026-10-27_Laptop_AI_Integration_Plan_ko.md)에 첫 기능/모델·상태/기한·검증/기록·탑재 판단을 작성했다. 문서화만 요청, 구현/추론 NOT_RUN. 다음은 기존 **PCB 3-1 검증 대상과 합격 기준**, 작업 순서와 MVP 인수 경계 유지.

- **[10/27 MVP 사전 설계·구현 평가](2026-10-27_progress.md):** [평가42](../verification/42_MVP_Design_Philosophy_Assessment_2026-10-27_ko.md). 안전 책임·단계적 검증의 강점, K2 사전 대조/지연 여유/인수 조건의 부족을 구분. 기존 판정·후속 범위·재개점 유지, 새 시험 없음.

- **[10/27 유사 프로젝트 비교·평가](2026-10-27_progress.md):** Waveshare UGV01/General Driver·ODrive v3.5·VESC6.5 RevB의 측정 위치/부품/구조 대조. 현재 방향 타당, 전체 입력계 결정·한 채널 검증 필요. [보고서21](../../09_Electrical_Design/21_External_Project_Monitoring_Architecture_Review_2026-10-27_ko.md). 새 부품 채택·CAD·실측·외부 게시 없음.

- **[10/26 3장 전체 학습 노트 마감](2026-10-26_progress.md):** 3-1~3-4 네 편 작성, 2장 추가 자료까지 정리. 다음은 3-1부터 함께 읽기. 실물 검증 NOT_RUN·후보 유지, 게시 결과는 해당 기록/영수증을 따른다.

아래 10/25 단계별 다음 작업과 미게시 문구는 당시 이력이다.

- **[10/25 필기2-6 후보 종합 판단](2026-10-25_progress.md):** 12k/100nF·ADC 후보 유지,100Hz·10개 평균은DC 시험 시작 조건 제안. 정확도/응답 미판정. 다음3-1 검증 대상·합격 기준.

- **[10/25 필기2-5 오차 예산·보정](2026-10-25_progress.md):** 읽음값 기반 목표·전체8.8mV 환산, 가상 영점/감도 보정과 잔차. 예산 배분은 설명용이며 미채택. 다음2-6 후보 종합 판단.

- **[10/25 ADC 수집 주기 비교 재개](2026-10-25_progress.md):** 획득/반복/결과 주기와100Hz·1kHz/C 회복/PWM alias 비교. 수집률·RC 미선정, 이번 추가 작업 외부 게시 미실시.

- **[10/25 PCB 학습 마감](2026-10-25_progress.md):** 10/24 측정 요구·NTC·RC·ADC 설명을 로컬/Notion 상세 노트로 저장했다. 다음은 수집 주기·PWM/aliasing·평균 지연·보정 후 오차 예산. 요구/부품은 후보, CAD·MCU·실측 변경 없음. Git/외부 반영은 최신 영수증을 따른다.

아래 날짜별 “다음”과 미게시 표기는 당시 이력이다.

- **[10/24 통합 시연 제작·최종 마감](2026-10-24_progress.md#통합-시연-제작과-최종-마감):** 기존65초+카펫/S0 복구149초1080p30 무음 완성,4470프레임 디코딩·21표본 확인. 문서/진행·Git·기존 Calendar/Notion은 해당 마감 영수증을 따른다. 아래 단계별 기록은 당시 이력이다.

- **[10/24 카펫 주행·S0 복구 영상](2026-10-24_progress.md#카펫-주행과-s0-복구-영상-판독):** 지상 이동과 두 번의 ACTIVE fault→LATCHED→DISARMED/BOOT·ARM 차단/재허용 표본 확인.1m 이상은 사용자 보고, 정밀 거리/지연·전체 인수로 확대하지 않음. 원본 보존·새 편집 미실시.

- **[10/24 대표 시연 편집](2026-10-24_progress.md#대표-시연-무음-편집본-제작):**65초 무음1080p/24fps MP4 완료. 로봇/버튼/피드백 동시 배치,8동작·최종 DISARM 자막. 공통12전이 정렬·전체1560프레임 디코딩 검증, 원본 보존. 다음 사용자 재생 확인.

- **[10/24 브라우저 구성 보완](2026-10-24_progress.md#브라우저-구성-보완--로컬-검증-완료-보드-적용-대기):** 실제 PAGE 요약판/십자 버튼/DISARM/지연 표시. PC105·Chrome4너비 PASS, 다음 사용자 ESP 빌드. 새 보드 적용/영상 미실시.

- **[10/24 중복 조사 정정·시연 원본 준비](2026-10-24_progress.md#중복-조사-재개-정정과-기존-시연-영상-준비):**10/17 이미 검토·후속 제외한 rail-off 조사 재개 취소. 기존 MP4 4개 식별, 대표 전후진/회전2개·편집 순서/내레이션 준비. 다음은 원본 재생 검토와 편집, 새 시험/인수 변경/게시 없음.

- **[10/24 잔여 인수 대조](2026-10-24_progress.md#잔여-인수-항목-대조와-readme-요구사항-판정):** MVP-012 로컬 README 정보 요구사항 PASS, 전체 감사·실물 인수는 미완료. 기존 엔코더/S0 파형 근거를 연결하고 다음 T005A 수용 기준 근거 검토로 좁힘. 새 실물 시험 없음.

- **[10/24 운용·재현 자료 작성](2026-10-24_progress.md#운용재현-절차와-시연-구성안-작성):** 전원/배선·펌웨어 해시 기준, 시작~종료/복구 절차·기존 근거와 시연 구성안 작성. 소스13·산출물6 동일성 확인, 새 실물 시험/영상/게시 없음. 기존 인수 판정 유지.

- **[10/24 v5.2 실제 브라우저 3조건 관측 완료](2026-10-24_progress.md):** IDLE94.801초·속도0 ACTIVE36.522초·전진49.225초. 해당 구간 앱최대0.6/0.6/0.8ms, 계측 누락0·자동 정지0. [전진/3조건 비교](../../assets/logs/wifi_link/2026-10-24_handler_timing_air_forward_run01/README.md). 추가 반복 없이 기존 MVP 인수 경계로 복귀, 과거 원인OPEN.

- **[10/23 WS 전달 경로·최소 관측 설계](2026-10-23_progress.md#ws-전달-경로-검토와-최소-관측-설계):** 실제 ESP/SDK/브라우저 경로 확인. 과거 TEL 생성239ms→기록4.5ms burst 확인, 원인OPEN. 다음은 브라우저 처리 시간 관측기 후보 구현·PC 검증. [보고서40](../verification/40_WS_Delivery_Path_and_Minimal_Observation_2026-10-23_ko.md).

- **[10/23 귀가 후 통신 관측·잔여 인수 확정](2026-10-23_progress.md#귀가-후-통신-관측과-최종-인수-잔여-항목-확정):** IDLE74.702초·속도0 ACTIVE70.945초·공중 전진24.274초의 근거 연결 완료. 전진 자동 DISARM0·수동 종료OK, 기존 MUST/전체 인수 미완료 유지. 다음은 ESP 전송/브라우저 수신 코드 경로·관측 지점 설계. [보고서39](../verification/39_Home_Communication_Observation_and_MVP_Acceptance_Review_2026-10-23_ko.md).

- [10/23 현재 회로 함께 읽기](2026-10-23_progress.md#현재-회로-함께-읽기--전원과-왼쪽-ntc): 새 netlist로 STM_3V3/현재 커넥터 순서 확인, J5/R3/R4/C3 분압/RC 설명. 다음은 NTC 공급안과 ADC 보호 비교.

- [10/23 ADC6채널 계약·2단계 종합 검토](2026-10-23_progress.md#adc6채널-계약과-2단계-종합-검토): 전류/NTC/전압 포트·기준·입력 이상 대조. 구성 검토본 작성, 최종 승인 전. 다음3단계는 ADC 기준·NTC 여기·무전원 보호 비교/계산.

- [10/23 CAN GPIO·커넥터 초안](2026-10-23_progress.md#can-gpio와-커넥터-계약-초안): ESP GPIO4 TX/GPIO5 RX와 ESP 가까운 트랜시버 제안, 전원/논리/버스 분리·끝점 종단. 다음은 ADC6채널 포트/기준 계약과2단계 종합 검토.

- [10/23 확장3.3V 공급 구조·조립 검토](2026-10-23_progress.md#확장-33v-공급-구조와-조립-검토): 단일 LDO/TO-220급 제안, 출력 오차 포함0.615W 사례. MCP1825S는 정밀도 조건 미달로 미선정. 다음은 ESP GPIO/커넥터·무전원 조건 계약.

- [10/23 XL4015 #2 확장 전원 부하 계산](2026-10-23_progress.md#xl4015-2번-확장-전원-부하-계산): #2 AUX5V 분기·3.3V 생성안, 계산 예산235mA/연속 설계300mA, LDO 약0.51~0.59W. 레귤레이터500mA급 이상 검토. 엔코더 소비/#2 전체 여유 미정.

- [10/23 확장 회로 XL4015 전원 입력 선택](2026-10-23_progress.md#확장-회로-xl4015-전원-입력-선택): #1 로직5V 별도 분기·확장부3.3V 생성안, 변환기/정격 미선정. 다음은 추가 부하·발열·전원 순서·NTC 기준 전압 검토.

- [10/23 ESP–STM CAN 목표 구성 채택](2026-10-23_progress.md#espstm-can-목표-구성-채택): STM 센서/구동 집중·ESP 무선 게이트웨이·CANable 개발용 관측, 별도 센서 MCU 추가 없음. 다음은 두 노드 전원 부하 계산.

- [10/23 PCB 전체 블록도·인터페이스 초안](2026-10-23_progress.md#pcb-전체-블록도와-인터페이스-초안): 2단계 시작. 신호/전원 블록도와ADC6개+CAN2개 핀 후보, 기존 IMU 유지·외부 전력 경계 대조. 다음은 전원 여유·핀 조건·커넥터 계약이며 CAD 초안 유지.

- [10/23 PCB CAN·전원·제작 조건 제안](2026-10-23_progress.md#pcb-can-환경과-전원-제작-조건-제안): 두 노드/Classical500kbit/s/초기1m 실내, 기존 전원 전환·무전원 역급전 방지, 2층·손납땜·상면 쉴드 제안. 요구사항1차 검토본 작성, 보호/절연/가용 전류·치수/비용 미정.

- [10/23 PCB 측정 성능 목표 제안](2026-10-23_progress.md#pcb-측정-성능-목표-제안): 요구사항1단계, 전류/전압10Hz·온도1Hz와범위/오차/응답 목표 제안. 사용자 검토 전이며 실측·안전 운전 한계가 아님. CAD 초안 유지.

- [10/23 PCB 요구사항 정의 시작](2026-10-23_progress.md#pcb-요구사항-정의-시작): 단계별 설계 순서 반영, 기능·요구조건 초안 저장. ADC6채널+CAN 포함 후보와 기존 IMU 유지, 수치 성능 미정. CAD는 참고 초안 유지.

- [10/23 확장 PCB 기능 범위 정정·기존 IMU 유지](2026-10-23_progress.md#확장-pcb-기능-범위-정정과-기존-imu-유지): 현재 CAD는 센서 부분 초안. 누락된 CAN·전압2채널을 포함해 ADC6채널+CAN 검토, IMU는 기존 만능기판 유지. LiDAR 부품은 모델/전원/인터페이스 선정 후 결정.

- [10/23 외출 중 센서 쉴드 PCB 설계 시작](2026-10-23_progress.md#외출-중-센서-쉴드-pcb-설계-시작): 전류2·온도2채널 독립 KiCad 회로도·부품22개 배치 초안. ERC0, 회로도/PCB 불일치0, 미배선32. 기존 MVP는 저녁 이후 재개하며 쉴드 제작을 선행 조건으로 추가하지 않음.

- [10/23 전원 재설정·중량 정정 후 최종 마감](2026-10-23_progress.md#전원-재설정중량-정정-후-최종-마감): 보드연결5.02V·중량3.25kg, 새153초/16동작 지연성정지0건. 개선관측/원인미확정, 다섯항목정리규칙 반영.


- [10/23 세션 마감·전압 추가 관측·다음 재개점](2026-10-23_progress.md#세션-마감과-다음-재개점): 거리/알람 기록 완료, 자동 DISARM 수신 지연 구간은 OPEN. 기존 제한값 유지, 수면 후 조사.

**[2026-10-23 전진·좌회전 자동 DISARM](2026-10-23_progress.md#전진좌회전-중-자동-disarm의-실제-지연-관측)** — TEL250ms/control200ms freshness 조건에 따른 보호 정지 확인. 수신 공백·묶음 도착의 원인은 미결, 다음은 기존 제한 유지하 지연 구간 조사.

**[2026-10-23 DISARM PC 검토 마감](2026-10-23_progress.md#disarm-버튼-현상-pc-검토-마감)** — 추가24·기존67검사 PASS, 원본4개 대조. 과거 원인 미확정/미재현 유지, MCU 수정·추가 실물 시험 없음. 다음은 최종 인수 범위 대조.

**[2026-10-23 리포 알람 과거 경고음 확인](2026-10-23_progress.md#리포-알람-실제-경고-동작의-과거-관측-확인)** — 과거 주행 중 셀 전압이 설정값 아래로 내려가 경고음이 울렸고 전원을 껐다는 사용자 보고 확인. REQ-POWER-004/T-PWR-004 PASS — USER-REPORTED 감독하 운영 범위. 반복 시험 요구 없음.

**[2026-10-23 지상1m 비교·DISARM 관찰 마감](2026-10-23_progress.md#지상-1m-거리-비교와-disarm-관찰-마감)** — run03/04 실측1002mm, 평균1002.640333/1000.953333mm. T-ODO-001은 거리/오차 기록 범위 PASS. 관찰기v5.1·수동 DISARM 경로 확인, run02 기록 누락/간헐 UI 원인은 OPEN. 전체 MVP 인수는 잔여 경계 대조 중.

**[2026-10-23 기존 모터 유지·온도 검증 후속 분리](2026-10-23_progress.md#기존-모터-유지와-온도-검증-후속-분리)** — 사용자 결정으로 외부 온도는 DEFERRED / NOT_RUN. 온도계·열 기준 대기를 지상1m/MVP 선행에서 제외하고 열 미검증을 한계로 남긴다. 기존 출력/정지/셀 알람 운영 유지.

**[2026-10-23 JGB37-520 교체 후보 조사](2026-10-23_progress.md)** — XYT/ASLONG 제조사 원문·도면 보관. 세부 모델별 성능 차이와 동작 환경 온도 확인, 케이스/권선 한계·연속 운전 조건은 미확보. AliExpress 상품과 자료의 동일성 미확인, 구매·교체 미확정.

**[2026-10-22 모터 모니터링4채널 확장 연결안](2026-10-22_progress.md#모터-모니터링-4채널-확장-연결안)** — 기존 기판 유지·별도 신호 기판, 후보4접점 Net0/기준4핀 대조·CN7 bridge 조건 반영. 전류12kΩ/100nF 계산안과커넥터 초안 준비, 실물/제작 미확정. 다음은 독립 회로도·보호/누설/전원·ADC 검토다.

**[2026-10-22 NTC 온도2채널 입력 계산](2026-10-22_progress.md#배송-대기-중-ntc-온도-입력-회로-계산)** — 채널별10kΩ±0.1%·1kΩ·100nF, 제조사21점 분압 표·자가발열/ADC 획득 계산과 유효성 처리 준비. 실제84MHz PCLK2 기반14MHz/480cycles 후보, 미구현/미실측. 다음은 전류 필터·ADC/영점과전체3.3V 부하다.

**[2026-10-22 구매 모델·전 품목 배송 대기·계측 양식 준비](2026-10-22_progress.md)** — 온도103JT-025·전류Pololu#5241 모델 확인. 네 품목 모두 배송 대기. 외부 전류 양식/CSV와 기존 온도 기록 연결 준비, 실제 설치·수치 기준 확정·실측은 미실시.

**[2026-10-22 구매 마감 후 재개 — 펌웨어 기준점 대조](2026-10-22_progress.md)** — 핵심 소스13·기존 PC 입력35개 hash 일치. STM 거리/비동기 TX 함수 포함, ESP ELF/BIN 식별·현재 PAGE 일치,10·15cm 원본 보존 확인. 보드 실행 hash는 미확인. 다음은 실제 주문 모델/수령 구성과 계측 준비다.

**[2026-10-22 센서·측정기 구매 완료와 세션 마감](2026-10-22_progress.md)** — 온도센서2·전류센서2·GM-1312·UT210E 구매 완료(사용자 보고). 수령·SKU/구성·실측은 미확인. 다음은 수령 확인과 계측 준비이며 오늘 새 펌웨어/물리 시험 없음.

**[2026-10-21 문서·Git·Notion·캘린더 마감](2026-10-21_progress.md#세션-마감--문서gitnotion캘린더-최신화)** — 공중5·10·15cm 결과/한계·20cm 미실시를 정합화했다. Notion6페이지·Calendar12개 기존 시간대 보존을 재조회했고 실제 저장본 STM/ESP 회귀·거리 분석45개 PASS. Git 게시 결과는 오늘 최종 게시 항목을 따른다.

**[2026-10-21 공중 거리 실측 정리 — 20cm 미실시](2026-10-21_progress.md#공중-거리-실측-정리--20cm-미실시)** — 5cm 좌우52mm, 10cm 좌102/우101~102mm, 15cm 좌우151~152mm. 10·15cm 원본에서 목표 도달·정지 확인. 20cm는 사용자 요청으로 미실시, 계수/출력 유지. 각 목표 단일 공중 회차이며 반복 정밀도·지상 거리 검증은 별도다.

**[2026-10-21 ESP 상태 페이지 반응형 레이아웃 적용](2026-10-21_progress.md#esp-상태-페이지-반응형-레이아웃-적용)** — 넓은 화면 2열·좁은 화면 1열, 거리 기록 복사 유지. 기존 기능 회귀와 Chrome 다섯 화면 폭 검사 PASS. 사용자 ESP 재빌드·플래시 후 화면/복사 확인 대기. 좌우52mm 사용자 보고가 있으나 제공된 거리 JSON은 빈 회차여서 count 대조는 미완료다.

**[2026-10-21 거리 버튼 교정 직접 적용·저장본 PASS](2026-10-21_progress.md#거리-버튼-교정-직접-적용저장본-pass)** — 사용자 위임으로 실제 main PAGE5개 함수 교정, 저장본 거리23·기존 브라우저67 등 PC PASS. 다음은 사용자 ESP 재빌드/flash 후 정지 중 버튼 안정성 확인이며 실제 거리 구동은 이후다.

**[2026-10-21 STM 빌드·Run 성공 보고](2026-10-21_progress.md#stm-빌드run-성공-사용자-보고)** — 사용자 STM 빌드·Run 성공 보고. 다음은 ESP 프로젝트의 사용자 빌드이며 실제 거리·정지 검증은 이후다.

**[2026-10-21 브라우저 거리 제어 실제 저장본 PASS](2026-10-21_progress.md#브라우저-거리-제어-실제-저장본-pass)** — PAGE 단일 정의·후보 정확 일치와 실제 저장본 PC 검사 통과. 기존 브라우저67·거리16·main adapter/C initializer 검증. 다음은 사용자 STM 빌드(distance_move.c 포함 확인)이며 보드 flash·물리 거리 검증은 별도다.

**[2026-10-21 ESP 거리 공통 계층 실제 저장본 PASS](2026-10-21_progress.md#esp-거리-명령-공통-계층-실제-저장본-pass)** — 현재 빌드 대상 executor 수정 확인,3개 실제 파일 native 컴파일·거리 전달/제어권·정지 회귀 통과. 다음은 브라우저 거리 선택/정지 대기/hold-to-run 연결이다.

**[2026-10-21 STM 거리 명령 실제 저장본 PASS](2026-10-21_progress.md#stm-거리-명령-실제-저장본-pass)** — 헤더 오타 교정 확인, 실제 저장본 native 컴파일·거리 제어/타이밍 회귀 통과. 다음은 ESP/브라우저 거리 명령 연결이며 보드·실물 거리 검증은 별도다.

**[2026-10-21 타이밍 실제 저장본 PASS](2026-10-21_progress.md#타이밍-실제-저장본-최종-pass)** — 중복 제거·오타 교정 완료, 실제 C native 검사 통과. 다음은 목표 거리 명령·PWM 차단·ESP UI 연결이며 보드 검증은 별도다. 아래 FAIL은 이전 검토 이력이다.

**[2026-10-21 타이밍 저장본 교정 대기](2026-10-21_progress.md#타이밍-저장본-오류와-교정-후보)** — 저장본6문제/구조 검사 FAIL,3개 파일의4개 전체 교정 블록 준비. 교정 후보 native PASS이며 실제 파일에는 미적용이다. 사용자 교정 후 저장본 재검사가 다음이다.

**[2026-10-21 빠른 count·비동기 UART 후보 PASS](2026-10-21_progress.md#빠른-count와-비동기-uart-입력-준비)** —5ms 목표 count/100ms CPS·고정 버퍼 IT 송신·응답 우선/포화 정지 후보와5개 파일 전체 입력 묶음 준비. native 후보 회귀 PASS, 사용자 입력 대기. 실제 목표 명령/PWM 연결·보드 검증은 다음 단계다.

**[2026-10-21 목표 거리 모듈 저장본 PASS](2026-10-21_progress.md)** — 사용자 입력 `distance_move.h/.c`는 후보와 일치하며 실제 저장본 native PC25개 시나리오 묶음/합성120회 통과. 다음은 빠른 encoder/정지 판정·송신 구조와 출력 경로 연결이다. STM 보드 빌드/실물 거리 검증은 별도다.

**[2026-10-20 공중 목표 거리 정지 모듈 준비](2026-10-20_progress.md)** — 사용자가 원하는5·10·15·20cm 명령→자동 정지→좌우 링크 실측으로 범위 정정. 독립 C 후보25개 시나리오 묶음/합성120회 PASS, 사용자 새 파일 입력 대기. 생산 펌웨어 연결/빠른 샘플·송신 구조/실험은 아직 미완료.

**[2026-10-20 현재 보정값 거리 검증 준비](2026-10-20_progress.md#현재-보정값-기준-거리-검증과-실측-비교-도구)** — PC 분석기에 실측 변위·명시적 ARM 구간을 연결하는 오차 계산 추가, 관련45검사 PASS. 현재 gain/출력·거리 계수 유지. 실제 지상1m는 기본 온도 판정 대기이며 새 측정값 없음.

**[2026-10-20 ESP·배선·BX100 마감](2026-10-20_progress.md#esp-복원배선-경로bx100-확인-마감)** — ESP 복원·배선 경로 사용자 확인 완료. BX100 조작 후 설정3.40V/셀, 셀 표시4.05/4.09/4.06V 기록. 알람·주전원 분리 완료. 1m 기록표 준비, 실제 온도/1m는 장비·선행 판정 대기.

**[2026-10-20 장비 대기 중 잔여 증거 정리](2026-10-20_progress.md#장비-대기-중-tk-mvp-05-02-증거-대조)** — 기존 이미지/원본 확인, 기구 장착의 오래된 미시험 표기 정정과 count·정지 근거 연결. 05-02 실행 목록 준비 후 위 사용자 확인을 추가했다. 실제 알람 경고·열·거리 등 미결은 유지한다.

**[2026-10-20 외부 온도 문서 준비](2026-10-20_progress.md#외부-온도-계획과-기록-양식-준비)** — 모터/드라이버/전원부의 2채널 측정 쌍, 고정 후보, 짧은 주행 프로파일·세션/CSV 양식 준비. 이후 GM-1312 주문 완료 보고, 10/21~22 수령 예상(미확정). 실제 부착·수치 기준은 미확정, T-LOAD-001은 PLANNED 유지. 다음은 수령/프로브 확인과 기준 확정.

**[2026-10-20 후속: UART 단절·timeout 정지와 복구](2026-10-20_progress.md#공중-uart-명령선-단절timeout-정지재연결-복구-완료)** — GPIO17 단절 뒤 STM CMD_TIMEOUT·실제 정지(S0 미사용), 재연결 후3초 실제 정지 유지, 수동 DISARM/IDLE 복구 확인. REQ-DRIVE-003/T-DRIVE-001의 기능 범위 PASS, ST-MVP-02 완료. 원본2건·분석 보존; 정확한 차단 시간/전체 MVP 수용과 구분. 다음은 전원 종료 상태 확인·GM-1312 외부 온도 준비다.

**[2026-10-20 count 실물·14톱니 모델 정정](2026-10-20_progress.md)** — 실물 톱니 **14개** 확인. 연속6개 링크 동일 형상1→6의5간격48.1~48.3mm에서 피치9.62~9.66mm, 대표값9.64mm. 기존 실측1560counts/output rev 유지 →134.96mm/rev, 좌우 공통 초기 k=1687/19500≈0.08651282mm/count. 대표값은 측정 범위 중간값이며 수동 checkpoint 회귀 보정값이 아니다. 분석기36·CLI3·거부2 PASS. 수동 참조는 윗쪽 직선 궤도 이동이며 지상 차체 거리 정확도는 미검증. 다음은 인수 이미지 기준점 대조·고정.

**[2026-10-19 계측 검토·MVP 부하 범위 재판단](2026-10-19_progress.md)** — 실제 궤도 하중의 기본 동작과 GM-1312 외부 온도는 MVP, 정량 전류 측정·전류/전압 ADC/브라우저는 post-MVP로 정리했다. MVP-014는 DEFERRED, MVP-015 외부 온도는 PLANNED. IMU 첫 후속 순서와 기존 실물 판정 유지. 구매·코드/배선·새 실측 없음.

이 폴더에는 날짜별 수행 내용·관측·결정·다음 행동을 남긴다. 문서 상단의 **한눈에 보기**로 재개 지점을 파악하고, 필요할 때 상세 기록과 원본 증거를 읽는다.
10/19에 [스토리·태스크 백로그](../plans/README.md#스토리태스크-백로그)를 추가하고 `TK-MVP-05-01` [미결 감사](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md#tk-mvp-05-01-감사-결과--2026-10-19)를 완료했다. 과거 기구 확인 근거를 정합화하고 활성 미결·제외 조사·후속을 구분했다. 현재 `TK-MVP-03-01` 거리 모델/원시 count 계약 진행 중이며 기존 누적기를 생산 TEL/브라우저 로그로 연결할 설계를 준비한다. 새 firmware/실물 시험은 없다.
같은 날 [일자별 실행안](../plans/README.md#일자별-실행안--2026-10-19-시작)을 추가했다. 하루 약2시간 가정으로10/28 인수 검토·10/29~30 보완 기간, 이후 조건부 IMU 첫 세션을 배치했다. 온도계 납기·사용 가능 시간·기존 미결에 따라 이동하는 목표 일정이며 실적/완료 판정이 아니다.
날짜가 지난 기록의 ‘현재’와 ‘다음’은 당시 상태다. 프로젝트 최신 상태는 [현재 인수인계](../handoff/CURRENT_SESSION_CONTEXT.md), 판정과 증거는 [검증 매트릭스](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)에서 확인한다.

## 최신 기록

**[2026-10-18 배터리 단독 지상 수동 주행·1차 직진 보정 완료](2026-10-18_progress.md)** — 일반15%/회전20%, 직진 왼쪽 gain960/930. 전진→좌회전→전진→우회전→후진과 매 동작 사이 zero/PWM/CPS0·최종 DISARM 확인. 사용자 휨 감소·방향 전환/놓음 정지 문제없음 확인. [최종 회차](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json). 전체 MVP·정밀 주행·장시간 신뢰성 수용은 별도.

**[2026-10-17 AC-S·nonzero NZ-01~04 마감](2026-10-17_progress.md)** — Wi-Fi nonzero core/PAGE 통합·mode0 사용자 빌드/플래시와 NZ-01~04 모터 분리 UART/DIR/PWM 시험을 완료했다. 방향 입력·놓음 zero·출력 중 DISARM·창 전환 정지/자동 재무장 방지의 선택 시나리오 PASS다. 실제 모터 부하·주행은 다음 별도 회차다. [보고서38](../verification/38_WiFi_Nonzero_Disconnected_Motor_Bench_Closeout_2026-10-17_ko.md) 참조. 최신 DISARM436 OK/IDLE/DISARMED, 이번 종료 전원 분리는 미보고.

**[2026-10-16 UART 줄 폐기·부분 명령 실물 시험·일반 이미지 복원](2026-10-16_progress.md)** — UR-02 재연결·부분 CMD·LF 없는 ARM 폐기 및 첫 DISARM 복구 PASS. mode0 복원 뒤 boot3996125447, 시험 배너 없음·READY/IDLE 확인. D1 단발 샘플 차이 원인·전체 AC-S는 미완료. 다음은 UR-03 잔여 항목. [보고서36](../verification/36_UART_Line_Cancel_Recovery_2026-10-16_ko.md).

**[2026-10-15 zero-only 정지·리셋·두 연결·UART 단절](2026-10-15_progress.md)** — 기능 관측을 [보고서35](../verification/35_WiFi_Zero_Control_Fault_Recovery_2026-10-15_ko.md)에 보존. 마지막 DISARM24 OK/IDLE이나 첫 복구 DISARM23 실패는 OPEN. 전체 AC-S 및 실제 PWM 측정 미완료. 문서화10/16.

**[2026-10-13 zero-only 통합·교과서·Git 정리](2026-10-13_progress.md)** — 사용자 빌드/플래시와 ARM/zero·정지 관측, 최신 저장 main C42·PAGE JS46 PASS. STM·ESP 교과서와 예제 5개, 12개 학습 단위 완료. 전체 AC-B/S·nonzero 구동은 미완료이며 종료 전원 상태는 미보고다.

**[2026-10-12 state 저장본·ESP 빌드 확인](2026-10-12_progress.md)** — 최종 실제 .h/.c 안내 일치·PC27 PASS、ESP 전체 빌드 성공 사용자 확인. STM·ESP는 만능기판 장착·USB 공급·XL4015 분리 사용자 보고다. 다음은 main의 제어 실행 adapter 연결이다.

**[2026-10-11 owner PC·ESP 빌드 확인과 문서 정합성 마감](2026-10-11_progress.md)** — 실제 parser PC15·ticket PC12·owner PC9 PASS, owner 포함 ESP 전체 빌드 성공 사용자 확인. 프로젝트/앱/분야 목차·Memory의 현재 요약을 대조하고 펌웨어 목차·증거 보존 절차를 추가했다. 다음은 phase/기한·ACK/TEL·취소/정지 흐름이다. 큐/UART 연결과 새 보드 동작은 미실행이다.

**[2026-10-10 W5 마감·ARM/CMD 초기 설계](2026-10-10_progress.md)** — W5 왕복·거부·timeout/복구·결과/버튼·재접속 마감과 Git 반영. JS57·C21은 별도 증거, 두 USB 분리 완료 사용자 확인. 후속 [ARM/CMD 계약·검증 계획](../plans/2026-10-10_WiFi_ARM_CMD_Control_Contract_ko.md)을 작성했고 다음은 ESP 데이터/입력 검사 구현이다. 새 제어 송신·보드 시험은 미실행이다. [보고서34](../verification/34_W5_PING_DISARM_WebSocket_and_Response_Matching_2026-10-10_ko.md).

**[2026-10-08 W4 실제 TEL·WebSocket·STARTUP 마감](2026-10-08_progress.md)** — 실제 TEL 전달·stale/복구·WS 재접속·ACK/PONG 제한 실패·READY/FAILED 독립 표시 PASS. PA10 pull-up과 리셋 err의 관측·해석 한계를 보존했다. 마지막 READY/fresh 복원, 다음 W5는 비구동 PING/DISARM부터다. [보고서33](../verification/33_W4_STM_UART_WebSocket_and_Startup_Status_2026-10-08_ko.md).

**[2026-10-06 HTTP·WebSocket 학습과 W4 준비](2026-10-06_progress.md)** — 사용자 보고로 04 `/hello` 응답과 05 두 탭 브로드캐스트를 확인했다. 실제 앱은 HTTP 폴링이며 W4/W5는 남아 있다. TEL 100ms·CPS·배터리 자리표시자를 실제 소스와 대조하고 모의 제안·시간 보장 설명을 정리했다. 집에서 실제 UART를 연결해 재개한다.

**[2026-10-04 FreeRTOS 예제 구조 검토](2026-10-04_progress.md)** — 02 저장본의 fast/slow/main 역할과 공유 카운터·Mutex·대기 흐름을 확인했다. 로컬 SDK로 스택 단위와 main 태스크 진입 구조를 대조했으며, 빌드·보드 실행 로그는 미확인이다.

**[2026-10-03 Wi-Fi 설정 확인·ESP 예제 검토](2026-10-03_progress.md)** — 당시 검토에서는 실제 앱이 HTTP 폴링이며 01 빌드 성공 기록과 02~05 빈 폴더를 안내했다. 이후 저장본·실행 결과는 10/4·10/6 기록을 따른다. 설정 재현과 빌드 생성 파일 Git 제외는 후속 보완 대상이다.

**[2026-10-02 재배선 점검](2026-10-02_progress.md)** — 6핀/JESTOP 유지, 전원 분배와 접점 도통 확인. Bar 12.11V, XL4015 출력5.02V/4.95V, S0/S2 및 S1 재투입에 따른 전압 변화를 사용자 보고로 기록했다.
최종 전원 분리 완료를 사용자 확인했고 바탕화면 배선 사진5장을 검토했다. 배선 정리1차는 마무리, 보호·고정·현가/궤도 간섭은 조립 마감 때 확인한다. 낮은 차단 후 전압을 전체 rail-off PASS로 확대하지 않으며, 새 모터 구동·펌웨어 변경은 없다.
사진 원본은 10/3에 [프로젝트 배선 사진 폴더](../../assets/photos/wiring/README.md)로 이름 변경·이동했다.

**[2026-10-01 마감 기록](2026-10-01_progress.md)** — 9/30 단일 모터 시험 결과와 계측 구매 검토·PCB 검토 의견을 정리했다.
[report32](../verification/32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)에 A 전진 방향·active DISARM·S0 관측과 A/B 각각10%·3초 구동을 보존했다.
현재 휴대한 ESP에는 별도 Wi-Fi 앱을 플래시했다. M2_RUN 시험1U는 로봇 UART bridge의 마지막 시험 설정이며 전류/온도·정상모드 복구·최종 전원 분리 확인은 당시 미완료다.
재개는 [현재 인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)를 따른다. 이전 계획의 A 방향 확인부터 반복하지 않는다.

같은 날 후속으로 노트북·ESP만 있는 환경의 [Wi-Fi·PCB·문서 이해 계획](../plans/2026-10-01_Laptop_ESP_WiFi_PCB_and_Project_Review_Plan_ko.md)을 마련했다.
이후 사용자 빌드·플래시와 AP HTTP 접속·상태 갱신·연결 해제 표시·재접속 복구를 확인했다.
STA·WebSocket·STM 통합/무선 명령과 PCB CAD는 남아 있다. 앞선 낡은 현재 안내3곳의 수정 이력도 같은 날 기록에 보존했다.

9/30 전반부 문서 개편·확장 기판 분석은 [9/30 기록](2026-09-30_progress.md), 이전 시험은 report25~31에 있다.

## 작성 방법

1. 아래 템플릿을 복사해 `YYYY-MM-DD_progress.md`를 만들고, 첫 요약의 다섯 항목을 짧게 채운다.
2. 같은 날짜의 다른 작업 묶음은 상세 기록에 추가한다. 기존 측정·결정 이력을 보존하고 상단에는 그날의 마감 상태를 요약한다.
3. 하드웨어 시험 중에는 결과를 모아 작업 묶음 마감 때 기록한다. 사용자의 즉시 문서화 요청이나 잘못된 현재 지시를 바로잡아야 할 때는 그 시점에 갱신한다.
4. 작업일과 문서화일이 다르면 둘 다 적는다. 과거 기록에 나중에 요약을 추가하면 추가 날짜를 밝히고 당시 판정을 바꾸지 않는다.
5. 기준점에는 확인한 커밋·미커밋 상태와 시험 설정을 적는다. 소스 해시·바이너리·배선·전압이 미기록이면 추정해서 채우지 않는다.
6. 코드 검사·빌드·보드 동작·전기적 계측·사용자 보고의 범위를 구분한다. 문서만 정리한 날은 해당 사실을 명시한다.
7. 요약과 상세에 같은 긴 로그를 복제하지 않고 원본 보고서·파일에 연결한다. 다음 행동은 1~3개와 완료 조건으로 제한한다.
8. 사용하지 않은 템플릿 항목은 삭제하거나 ‘해당 없음/미실행/미기록’으로 표시한다. 이전 날짜 전체를 일괄 재작성할 필요는 없다.
9. 기록을 마감하면 아래 색인과 현재 인수인계의 최신 위치를 갱신한다. 계획은 실행 계획에, 최신 판정은 검증 매트릭스에 반영한다.

## 공통 템플릿

문서 작업과 보드 시험에 같은 첫 요약을 사용한다. 아래는 작성 틀이며 실제 결과가 아니다.

```md
# YYYY-MM-DD 진행 기록

## 한눈에 보기

| 항목 | 내용 |
| --- | --- |
| 목표 | 오늘 확인하거나 정리할 대상과 관련 요구사항·Test ID(해당할 때) |
| 작업·시험 기준점 | 마지막 커밋과 미커밋 여부, 사용한 소스/문서. 하드웨어 시험이면 보드·배선·전원·시험 설정도 기록 |
| 결과 | 완료·부분 완료·미실행을 범위와 함께 요약. 실제 관측과 사용자 보고를 구분 |
| 결정과 영향 | 바꾼 이유, 영향받는 코드·배선·문서와 유지한 조건 |
| 다음 행동 | 바로 실행할 작업 1~3개와 각 완료 조건. 장비가 필요한 일은 구분 |

## 결과와 근거

| 항목 | 판정·확인한 범위 | 근거 | 미확인·남은 조건 |
| --- | --- | --- | --- |
| 작업/시험 이름 | PASS·PARTIAL·미실행 등과 구체적인 범위 | 보고서·로그·사진·측정표 또는 변경 파일 | 전체 완료로 확대할 수 없는 범위 |

## 결정과 미완료

- 결정과 이유:
- 영향받는 항목:
- 미확인 사항·진행을 막는 조건:

## 다음 행동

1. 다음 작업 — 선행 조건과 완료 기준.
2. 필요한 경우에만 추가. 이미 통과한 검사를 반복하려면 변경·실패 근거를 기록.

## 상세 작업 기록

### 작업 묶음 이름

- 문제/목적과 실제 수행 내용.
- 관측값·단위·조건·사용자 보고·해석을 구분하고 원본에 연결.
- 문서 작업만 했다면 변경 내용과 확인 방법을 기록. 새 빌드·플래시·물리 시험을 수행한 것으로 쓰지 않음.

## 변경 파일과 검증

- 변경 파일:
- 수행한 검사와 결과:
- 실행하지 않은 검증(결과 해석에 필요할 때):
```

## 날짜별 기록

| 날짜 | 기록 | 당시 작업 요약 |
| --- | --- | --- |
| 2026-10-12 | [2026-10-12_progress.md](2026-10-12_progress.md) | state 실제PC27 PASS·ESP 전체 빌드 성공 사용자 확인, 보드 장착·USB/XL4015 조건 기록 |
| 2026-10-11 | [2026-10-11_progress.md](2026-10-11_progress.md) | owner 실제PC9 PASS·owner 포함 ESP 전체 빌드 성공 사용자 확인, 제어 UART 미연결 |
| 2026-10-10 | [2026-10-10_progress.md](2026-10-10_progress.md) | W5 마감·Git 반영 / ARM/CMD 설계·parser/ticket 실제 PC 검사와 parser 빌드 확인, 제어 UART 미연결 |
| 2026-10-08 | [2026-10-08_progress.md](2026-10-08_progress.md) | 10/7~8 W4 통합·리셋 진단·부팅/TEL 상태 분리·정상 복원 마감 |
| 2026-10-01 | [2026-10-01_progress.md](2026-10-01_progress.md) | 9/30 모터 시험 증거 마감·계측 구매 한계·PCB 전환 의견 |
| 2026-09-30 | [2026-09-30_progress.md](2026-09-30_progress.md) | 전반부 문서 개편·공간 분석; 후반부 모터 시험은10/1 기록과 report32로 마감 |
| 2026-09-29 | [2026-09-29_progress.md](2026-09-29_progress.md) | B 교차시험·오른쪽 DIR 보정·양방향 구동/정지, 노트북 복습·파일명 정리·문서 개편 1~3단계; M2 역방향 시험 이미지 유지 |
| 2026-09-28 | [2026-09-28_progress.md](2026-09-28_progress.md) | 수동 콘솔·COM5·ESP 세 가닥 연장, A/M1 ±10% 회전, 초기 B/M2 미회전과 A 교차시험 |
| 2026-09-27 | [2026-09-27_progress.md](2026-09-27_progress.md) | 실제 엔코더·warm reset·좌우 정정·전력단 관측 보존; ESP M1 수동 콘솔 사용자 입력 WIP, 다음 상태 변수 설명 |
| 2026-09-23 | [2026-09-23_progress.md](2026-09-23_progress.md) | 엔코더 영구 조정부 납땜/저항/전원 검사와 +5.05V PASS; 정지 TEL400 CPS0, 실제 엔코더 연결 다음; T005A 6캡처 마감 |
| 2026-09-22 | [2026-09-22_progress.md](2026-09-22_progress.md) | T004 conditioned PWM/latch/reset/wire-open 및 hook0 복구 PASS; left encoder 임시 pull-down, 30/30, 다음은 T005A 준비 |
| 2026-09-19 | [2026-09-19_progress.md](2026-09-19_progress.md) | 측정 배선·무전원 검사·마감 사용자 보고 PASS; CTRL/ENC 각 3핀 두 개, T004 사용자 빌드부터 재개 |
| 2026-09-15 | [2026-09-15_progress.md](2026-09-15_progress.md) | README 162줄 개편, 상세 색인 보존, 9/15 도면 검토와 이후 저장본 경계 정리; 기존 배선 도면 잔여 검토부터 재개 |
| 2026-09-10 | [`2026-09-10_progress.md`](2026-09-10_progress.md) | Daily UART/debug-header plan; carried-forward scheduler correction and hook-0 30/30 PASS; T004-only 1U confirmed, user build/flash/runtime unreported |
| 2026-09-09 | [`2026-09-09_progress.md`](2026-09-09_progress.md) | Historical initial paused checkpoint; subsequent scheduler/test completion and current resume point are carried forward in 2026-09-10 progress |
| 2026-09-08 | [`2026-09-08_progress.md`](2026-09-08_progress.md) | K2/S0 wire-break, XL4015 #1 dual-board power, #2 AUX path와 conditioned sense 0.06/3.27 V 기능 subset PASS; T004 firmware/PWM NOT RUN |
| 2026-09-07 | [`2026-09-07_progress.md`](2026-09-07_progress.md) | Session/documentation 복원, host 29/29 PASS, K2 VeroRoute/PDF Label 정정 확인 및 R02/R03 재측정 low-Ω PASS; 전체 E-stop PARTIAL |
| 2026-09-05 | [`2026-09-05_progress.md`](2026-09-05_progress.md) | K2 bottom-view/polarity as-built correction 뒤 12.24 V control-only K2/K1/S2/S0/S1 nominal subset와 S0-B contact truth table PASS; MDD10A B+ disconnected, wire-break/T003/full rail gate OPEN |
| 2026-09-03 | [`2026-09-03_progress.md`](2026-09-03_progress.md) | RevC 무전원 검사 IN PROGRESS; rail 0 V와 U1 방향/forward `0.918 V`/reverse-open PASS, 나머지 local continuity/isolation OPEN |
| 2026-09-01 | [`2026-09-01_progress.md`](2026-09-01_progress.md) | RevC E-stop VeroRoute FINAL과 component/solder mirror PDF 고정; R14/U1/K2/D2/JESTOP 및 세 배선 구간 user-reported partial solder, 무전원 실물 continuity/isolation OPEN |
| 2026-08-30 | [`2026-08-30_progress.md`](2026-08-30_progress.md) | P-04B default-`0U` reset closeout harness, current canonical `29/29`과 ESP32 isolated build PASS; reset target runtime OPEN; crimp tool user-reported arrived/unverified, 6P unassembled |
| 2026-08-29 | [`2026-08-29_progress.md`](2026-08-29_progress.md) | P-04A complete, P-04B reason/command-age와 timeout/direct-PC7 active-latch subset PASS, historical checkpoint `28/28`와 hook-0 isolated build PASS, reset/target reflash-runtime pending |
| 2026-08-28 | [`2026-08-28_progress.md`](2026-08-28_progress.md) | K1/S0/S2/VO617A-3/P6KE/F2 unpowered screen, P-03/REQ-SAFE-004 target runtime와 run04 safe restore PASS, 6P/tooling boundary와 next work |
| 2026-08-27 | [`2026-08-27_progress.md`](2026-08-27_progress.md) | P-02B~P-02C-2와 P-03A/P-03B source/static/full-build 완료, 당시 canonical `26/26` PASS, P-03 target runtime pending, Physical E-stop partial arrival와 received-subset 무전원 입고검사 전환 |
| 2026-08-26 | [`2026-08-26_progress.md`](2026-08-26_progress.md) | 2026-09-15까지의 dated pre-arrival schedule, priority/milestone/buffer와 delivery transition rule |
| 2026-08-25 | [`2026-08-25_progress.md`](2026-08-25_progress.md) | Four-chapter remaining-work rebaseline, production CMD mapper/data-path gaps, E-stop `005A/005B` scope split and `P-01~P-09` pre-arrival queue |
| 2026-08-24 | [`2026-08-24_progress.md`](2026-08-24_progress.md) | PC7 direct latch/reset runtime, host contract 20/20, F1/K2 무전원 입고 precheck와 S2 stuck/short no-auto-reenable blocker 확인 |
| 2026-08-18 | [`2026-08-18_progress.md`](2026-08-18_progress.md) | MG540 제조사 수치, nominal 19 kHz final perfboard gate PASS, TE K1 assembly 주문·catalog numerical PASS와 AWG 12 common-path 우선 결정 |
| 2026-08-16 | [`2026-08-16_progress.md`](2026-08-16_progress.md) | VeroRoute `55 x 37` target-hole-area에서 `C1..C55/R1..R37` 전체 포함을 확인하고 PDF export Gate로 전환 |
| 2026-08-15 | [`2026-08-15_progress.md`](2026-08-15_progress.md) | 실사 joint + Onshape 교차검토로 만능기판 예비 좌표/keep-out을 작성하고, 실물 dry placement 전 VeroRoute 2.40 기반 1:1 component/solder-side와 KiCad-net-to-hole Gate 채택 |
| 2026-08-14 | [`2026-08-14_progress.md`](2026-08-14_progress.md) | 실제 만능기판 component-side 정면 사진을 `assets/photos/perfboard`에 보존하고 fixed-header/open-area 확인 및 다음 solder-side/scale 입력 정의 |
| 2026-08-13 | [`2026-08-13_progress.md`](2026-08-13_progress.md) | Physical E-stop RevB 기능 회로도 재배치, 전체 Reference/Value `50/40 mil`, ERC 0/0·넷리스트 120 보존; 기능 흐름 재배치는 학습 후 후속 작업으로 동결 |
| 2026-08-12 | [`2026-08-12_progress.md`](2026-08-12_progress.md) | UART Gate C PASS에 이어 STM32 timeout/fault/reset-boot MCU-pin 시험 완료; reset 부동 HIGH FAIL을 `10 kΩ` pull-down으로 개선·재시험 PASS, all-hooks-`0U`/contract `15/15`/final safe UART PASS |
| 2026-08-11 | [`2026-08-11_progress.md`](2026-08-11_progress.md) | T-BRIDGE-008A partial-frame-name rejection/recovery PASS; all-hooks-`0U`, contract `15/15`, safe full-build/flash와 post-READY TEL 164/164 회귀 PASS; invalid terminator/control next |
| 2026-08-10 | [`2026-08-10_progress.md`](2026-08-10_progress.md) | Engineering Basis·표준 추적성 정본과 E-stop Step 1~7 진행; K2 분리/5 V-opto 보정, S0/S2/K2/opto 후보 선정, K1/F1 motor-data blocked |
| 2026-08-07 | [`2026-08-07_progress.md`](2026-08-07_progress.md) | T-BRIDGE-008A required-`seq` uint32-overflow까지 3개 subvector PASS; all-hooks-`0U`, contract `15/15`, protocol recompile+relink `0/0`, safe flash와 READY 후 14.43 s/TEL 145 회귀 PASS; partial frame-name vector next |
| 2026-08-06 | [`2026-08-06_progress.md`](2026-08-06_progress.md) | Safe baseline 뒤 T-BRIDGE-008A duplicate-required-seq subvector PASS; all-hooks-`0U`, contract `15/15`, safe build/reflash와 READY 후 14.42 s/TEL 150 회귀 PASS; remaining 008A와 008B next |
| 2026-08-04 | [`2026-08-04_progress.md`](2026-08-04_progress.md) | Gate A/B response-gated runtime과 active DISARM 23.50 us PASS; safe source/contract/isolated build PASS, board reflash/run·wrong ACK type·Gate C two-parser recovery pending |
| 2026-08-03 | [`2026-08-03_progress.md`](2026-08-03_progress.md) | USART1/PWM/DIR 로직 분석기 검증, safe STM32 runtime과 strict-parser controlled normal sequence PASS, response-gated startup source·contract `15/15`·ESP build PASS; actual board retry/wrong-response/malformed 회귀는 PARTIAL |
| 2026-07-31 | [`2026-07-31_progress.md`](2026-07-31_progress.md) | Strict UART frame parser fail-closed/recovery board-only 시험과 startup PING/desynchronization 한계 확인 |
| 2026-07-30 | [`2026-07-30_progress.md`](2026-07-30_progress.md) | 1560 counts/rev·mRPM, vehicle-frame sign, software fault latch 검증과 default-off 회귀; firmware safety contract 12/12 및 격리 STM32+ESP32 build PASS |
| 2026-07-29 | [`2026-07-29_progress.md`](2026-07-29_progress.md) | Dual encoder modular delta/CPS와 production TEL -> ESP32 independent CW/CCW PASS, direction 6-step 회귀, timeout/DISARM LED shutdown, Plus 전환 인수인계 |
| 2026-07-28 | [`2026-07-28_progress.md`](2026-07-28_progress.md) | KiCad RevA functional wiring draft, PDF export와 ERC 0/0; XL4015 #1 backfeed·fuse rating·vehicle mapping·BNO085는 TBD |
| 2026-07-27 | [`2026-07-27_progress.md`](2026-07-27_progress.md) | TIM5 PA0/PA1 추가, TIM3/TIM5 dual motor-off 독립 count/sign 및 약 1560 count/rev 재현 PASS; speed·vehicle sign·powered-noise는 PARTIAL |
| 2026-07-26 | [`2026-07-26_progress.md`](2026-07-26_progress.md) | STM32 PWM/DIR·MDD10A 6-step 검증과 swap 교정, MG540-A/B conditioned TIM3 TI12 x4 motor-power-off count/sign PASS; TIM5, powered-noise와 active safety는 PARTIAL |
| 2026-07-24 | [`2026-07-24_progress.md`](2026-07-24_progress.md) | Rev A 제조 사전검증과 주문 blocker, 최신 V-model master plan 및 final MVP traceability matrix 작성 |
| 2026-07-23 | [`2026-07-23_progress.md`](2026-07-23_progress.md) | 209 x 174 mm 알루미늄 어댑터 플레이트와 전장 배치 Draft 캡처; CAD 트리 오류 검증과 제조 release는 미완료 |
| 2026-07-20 | [`2026-07-20_progress.md`](2026-07-20_progress.md) | ESP32 scripted safety sequence, timeout-zero, board-only UART bridge MVP PASS |
| 2026-07-18 | [`2026-07-18_progress.md`](2026-07-18_progress.md) | ESP32 structured `TEL` parser implementation and real STM32 link validation |
| 2026-07-14 | [`2026-07-14_progress.md`](2026-07-14_progress.md) | ESP-IDF setup, UART1 loopback, STM32 `TEL/PING/PONG`, ESP32 TEL/PONG parser classification |
| 2026-07-10 | [`2026-07-10_progress.md`](2026-07-10_progress.md) | MDD10A inspection, fused power path validation, XL4015 #1/#2 no-load calibration, XL4016 scope correction |
| 2026-07-09 | [`2026-07-09_progress.md`](2026-07-09_progress.md) | STM32 UART MVP Web Serial validation, evidence capture, and verification docs |
| 2026-06-22 | [`2026-06-22_progress.md`](2026-06-22_progress.md) | STM32CubeMX-first UART MVP firmware guide and handoff cleanup |
| 2026-06-21 | [`2026-06-21_progress.md`](2026-06-21_progress.md) | MDD10A/BTS7960 document consistency update |
| 2026-06-08 | [`2026-06-08_progress.md`](2026-06-08_progress.md) | Architecture baseline, learning maps, MDD10A update, current next actions |

Related execution plans:

- [`../plans/2026-08-26_Pre_Arrival_Schedule_ko.md`](../plans/2026-08-26_Pre_Arrival_Schedule_ko.md)
- [`../plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`](../plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md)
- [`../plans/2026-06-08_to_2026-06-10_hardware_execution_plan.md`](../plans/2026-06-08_to_2026-06-10_hardware_execution_plan.md)
- [`../plans/2026-07-10_board_only_stm32_esp32_uart_bridge_plan.md`](../plans/2026-07-10_board_only_stm32_esp32_uart_bridge_plan.md)
