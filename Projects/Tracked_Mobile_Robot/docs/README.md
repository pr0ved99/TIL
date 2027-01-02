# 분야별 문서 색인

**1/3 마감**　[검증 73 · ROOM-02 센서 통합과 수동 전진](verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md) · [진행 기록](progress/2027-01-03_progress.md) · [재개 순서](handoff/NEXT_SESSION_START_PROMPT.md)

**1/2 마감**　[검증 72](verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md) · [진행 기록](progress/2027-01-02_progress.md) · [다음 작업](handoff/NEXT_SESSION_START_PROMPT.md)

**1/1 · [펌웨어 복습](../03_Firmware/tests/common_drive/drive_pi_walkthrough.md)**　[현재 소스와 설치판](progress/2027-01-01_progress.md) · [이름 대조표](../03_Firmware/TRK183_Drive_Names_ko.md) · [재개 순서](handoff/NEXT_SESSION_START_PROMPT.md)

**12/31 · [검증 71 · DV1 실물 우회전](verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[31일 진행](progress/2026-12-31_progress.md) · [재개 순서](handoff/NEXT_SESSION_START_PROMPT.md). 제어권 인계와 ROS 2 단독 주행 결과를 나눴다.

**12/30 · [검증 70 · 실물 주행과 PC 검증](verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[범용 주행 계획](../05_ROS2_Integration/bench/nav2_first_goal/common_drive.md) · [30일 진행](progress/2026-12-30_progress.md) · [재개 순서](handoff/NEXT_SESSION_START_PROMPT.md)

**12/29 · [검증 69](verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[29일 기록](progress/2026-12-29_progress.md) · [통합 주행 화면](../03_Firmware/tests/track_183/README.md) · [재개점](handoff/NEXT_SESSION_START_PROMPT.md). 카펫 16회와 이후의 목표 확장판 설치를 구분한다.

**12/28 · [검증 68](verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[당일 진행](progress/2026-12-28_progress.md) · [센서 모니터](../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md) · [재개 안내](handoff/NEXT_SESSION_START_PROMPT.md). 구동 차단 상태의 C-78 실측과 C-88 PC 검사를 구분한다.

## 12/27 · 엔코더 교환과 단측 전진·정지

[검증 67](verification/67_RevA3_C69_2026-12-27_ko.md)에서 [C-50 전원선 복원](verification/66_RevA3_C50_2026-12-26_ko.md) 이후의 중단 사유, 엔코더 교환 및 C-67 설치 후 좌우 실측을 비교한다. [12/26 진행](progress/2026-12-26_progress.md) · [12/27 진행](progress/2026-12-27_progress.md) · [다음 작업](handoff/NEXT_SESSION_START_PROMPT.md)

## 12/24 · 센서 장착부터 재기동 확인까지

[검증 65](verification/65_RevA3_C49_2026-12-24_ko.md)에서 채널별 측정값과 미결을 본다. [실물 기록](progress/2026-12-24_progress.md) · [C-49b 재생](../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/monitor.html)

## 12/23 · 1호 조립에서 전류 센서 확인까지

[검증 60](verification/60_RevA3_Board1_C31_2026-12-23_ko.md)에서 지면 회전 보류 이유, 쉴드 6개 입력의 확인 범위, 정역 부하 비교와 미결 사항을 확인한다. [조립·전압 검사표](verification/51_RevA3_First_Board_Inspection_ko.md) · [전류 그래프](../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md) · [재개점](handoff/NEXT_SESSION_START_PROMPT.md)

## 12/21 · SENSOR-LINK 106~161 길잡이

ROOM-02의 저속 목표와 실제 카펫 직진량, 공중 좌회전 편차를 검증 59에 모았다. 다음 분석과 PCB 1호 검수는 별도로 추적한다.

[검증 59](verification/59_Pivot_PI_2026-12-21_ko.md) · [12/20 기록](progress/2026-12-20_progress.md) · [12/21 기록](progress/2026-12-21_progress.md) · [다음 세션](handoff/NEXT_SESSION_START_PROMPT.md) · [간트](plans/2026-11-27_TMR_Project_Gantt_ko.md)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [실측 그래프 PDF](../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf) · [일자별 계획](../docs/plans/2026-11-27_TMR_Daily_Plan_ko.md) · [간트 차트](../docs/plans/2026-11-27_TMR_Project_Gantt_ko.md)

104회차 펌웨어를 두 보드에 적용했다. 105회차 공중 전진 5초에서 좌 500·우 320 CPS로 목표를 나눴고 감속 후 2.5초 평균은 좌 500.8·우 318.4 CPS였다. 지면 정지 거리와 실물 Nav2 도착은 미확인이다.

12/18~19 예정 작업은 비우고 20일 일요일 휴식도 유지한다. 21일에 ROOM-02 후반 저속 요청 8건과 PCB 1호 검수부터 재개한다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[두 보드 변경점](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 공중 감속 실측과 후진 탐색

후진 증가 시험은 좌우 모두 −40‰에서 작은 움직임이 발생해 중단됐다. 사용자 선택에 따라 전진·후진 모두 100→40‰ 감속으로 비교했다. 전진 왼쪽과 후진 오른쪽 연속 감속은 보드가 중단과 정지를 확인했지만 화면에는 ‘결과 미확인’이 떴다. PC에서 거절 응답과 종료 상태의 순서를 바꿔 같은 문구를 재현했다. 실제 조종 탭의 응답 순서는 미확정이다.

[실측 비교 PDF](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 공중 저속 시험

36~53회차의 실제 구동과 PC 검사를 분리했다. [현재 인수인계](handoff/CURRENT_SESSION_CONTEXT.md) · [일정](plans/2026-11-27_TMR_Daily_Plan_ko.md)

[검증 55](verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/15 마감**　실물 위치 추적과 ROOM-02 기록부터 35회차 사용자 빌드까지 정리했다. 다음은 ESP32 플래시 전 전원 구성 확인이다.

[21~35회차 결과와 한계](verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [PCB 수령·검수](verification/51_RevA3_First_Board_Inspection_ko.md) · [일정](plans/2026-11-27_TMR_Daily_Plan_ko.md)

### 회차별 기록

**12/15 새벽 · [SENSOR-LINK-35](../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)**　[ESP32 저속 시험 화면](../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [교체 코드](../assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt)　PC에서 정상 24개 조합과 중단·오류 45개를 확인했다. 사용자가 PAGE를 반영했고 저장본 PC 검사를 통과했다. ESP-IDF 빌드 성공, 앱 파티션 12% 여유. 플래시와 실물 시험은 남았다.

**12/15 새벽 · [SENSOR-LINK-34](../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md)**　[모의 화면](../assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.png)　정지 출발·출력 하향의 정상 24개 조합과 예외 29개를 PC에서 검증했다. 이 모형을 바탕으로 35회차 조종 화면을 설계했다.

**12/14 밤 · [SENSOR-LINK-33](../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)**　[출발과 회전 유지 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png)　5%에서 정지 후 출발한 근거가 부족하다. 기존 직진 입력의 좌우 출력을 양방향 100단계씩 계산했다. 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-32](../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)**　[궤도와 차체 속도 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_32/compare.html)　전진 100 mm/s 요청에서 엔코더 81.5, LiDAR 80.9 mm/s가 중앙값이었다. 회전 중 밀림과 안쪽 궤도 카운트 정체를 구분했다. PC 후보의 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-31](../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)**　[Nav2 입력과 PWM 방향 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_31/compare.html)　PC에서 7회 주행의 이동 입력 844개를 530개 CMD로 변환하고 취소·갱신 중단·재연결을 모사했다. 일부 조합에서 궤도 목표와 PWM 부호가 반대여서 PC 후보에서 차단했다. 실물 전송은 보류한다.

**12/14 밤 · [SENSOR-LINK-30](../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)**　[취소 전후 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_30/compare.html)　가상 주행 6회 중 2회에서 취소 후 전진 값이 다시 나왔다. 최종 출력을 먼저 닫아 Gazebo 쪽에서 받은 취소 후 명령 549개 모두 0을 확인했다.

**12/14 밤 · [ROOM-02 비교 화면](../assets/logs/sensor_design/2026-12-14_sensor_link_29/compare.html)**　[밀림 보정 후보](../assets/logs/sensor_design/2026-12-14_room_02_slip/README.md)로 회전 구간 SLAM과 AMCL 간 최대 차이가 18.63 → 2.80 cm로 줄었다. [29회차 Nav2 가상 주행](../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)은 별도로 3회 도착, 평균 오차 2.85 cm였다. 취소 직후 전진 명령 1건이 더 관측됐다. 실물 적용은 보류한다.

**12/14**　[실물 지도와 무선 수신](verification/53_Room_Map_and_WiFi_2026-12-14_ko.md) · [진행 기록](progress/2026-12-14_progress.md) · [인수인계](handoff/CURRENT_SESSION_CONTEXT.md)

[ROOM-02 재매핑과 통신 분석](../assets/logs/sensor_design/2026-12-14_room_02/README.md)　사용자가 거울과 가림막 위치를 표시했다. 주행 중 414 ms 수신 공백을 두 경로로 보완했다. [새 지도 AMCL 재생](../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)에서 회전 중 밀림을 확인했다. [Space 해제 경로](../assets/logs/sensor_design/2026-12-14_space/README.md)를 PC에서 검증했다. 사용자 설명에 따라 Space 재시험을 생략한다.

### 이전 기록

**12/13**　[무선 센서 검증과 부분 지도](verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md) · [기능과 검증 그림 교재](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Sensor_Link_ko.pdf) · [재개점](handoff/CURRENT_SESSION_CONTEXT.md)

**12/12 실물 LiDAR.** ESP32-S3에서 공유기를 거쳐 받은 스캔으로 RViz 거리와 차체 왼쪽 +Y를 확인했다. 다음 벤치는 BNO085 냉기동이다. [실측과 근거](progress/2026-12-12_progress.md)

**12/08 주문 완료.** RevA.3 미실장 PCB 5장과 국내 부품 주문을 완료했다. 기존 NUCLEO의 7채널 연속 수집과 중단 복구를 확인했다. B2 리셋에서는 첫 자이로 표본이 3/3회, USB 전원 재연결에서는 0/3회 수신됐다. [6채널 PC 환산·IMU 기록](progress/2026-12-09_progress.md) [12/08 발주 기록](progress/2026-12-08_progress.md)

**12/02 모니터 쉴드.** 최종 RevA.3의 기본 회로도·배치·배선 PDF와 제조 ZIP, 한 세트 구매 수량표를 연결했다. 발주 전 납기·실물 재고·업체 미리보기가 남았다. [12/02 마감과 재개점](progress/2026-12-02_progress.md) · [발주 수량표](../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_Order_BOM_2026-12-01.xlsx)

**11/27 · 실물 계측과 시뮬레이션.** TMR이 Gazebo에서 벽 뒤 목표 P05에 도착했다. Nav2는 4.30 cm, A* 경로·AMCL 위치 보정·PPO 속도 제어는 두 번 실행해 8.49 cm와 8.10 cm 오차였다. 세 회차 모두 장애물 접촉 0회와 2초 이상 정지를 확인했다. 기본 주행은 Nav2다. 노트북에서는 ELEC-01 보호 회로를 검토한다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 12/08에 상태 B의 60.2초 연속 수신과 TIM2 중단·복구를 확인했다. [측정 기록](progress/2026-12-08_progress.md) [7채널 벤치 실측](verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [결과·실패 회차·재현 명령](verification/48_Simulation_Gate02_2026-11-24_ko.md)

**11/17 마감 이력:** 보호 저항의 목적은 합선 판별이 아닌 전류 제한이다. 지속 단락 정격/설치 조건을 확인하고 TCR는 오차 상한 비교로 검토 깊이를 제한한다. 보유24AWG는 실리콘 피복 연선이라는 사용자 보고를 반영했다. 내부1TB SSD 절반을 Ubuntu 듀얼부팅에 배정할 계획이며11/19 백업·점검→조건 충족 시11/20 전환을 권고한다. PCB와 가상 IMU/LiDAR·odom/TF·Nav2를 병행하고 RL은 기준선 이후 선택적으로 비교한다. 새 설치/구현·실측 완료는 아니다. [새 단계·일자별 계획](plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md) · [11/17 기록](progress/2026-11-17_progress.md) · [검증/게시](../assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래 날짜별 설명은 당시 범위다.

**이전 · 2026-11-15 마감:** B Retry01의 평균 효과와5mV 편향 잔류를 확인했고 사용자는 편향이 평균으로 제거되지 않음을 이해했다고 보고했다. C는 사용자 선택으로 실행 생략.03_15 감지선 단락의 R7 유무 비교 회로·CSV·워크북을 확보했다(공급7.266mA 대8.000A). 실제 ADC 잡음/보호/열 검증이나 제작 CAD 반영은 아니다. 다음은 J7/J8 하네스·설치 조건 → 보호 저항 정격 대조이며 새 감지선 사양은 미정이다. 수기 전체 완료는 미보고, NotebookLM 별도. [진행·근거](progress/2026-11-15_progress.md) · [배터리 ADC 제조사 근거](../09_Electrical_Design/31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md).

[프로젝트 소개로 돌아가기](../README.md)

기존 프로젝트 README의 상세 문서 링크를 분야별로 보존한 탐색용 목록이다.
날짜가 붙은 문서와 설명은 해당 시점의 기록이며, 현재 완료 상태는
[현재 작업 현황](handoff/CURRENT_SESSION_CONTEXT.md)과 [최신 진행 기록](progress/README.md)을 따른다.
아키텍처의 한국어 `_ko.md` 문서를 우선 참조한다.

기초부터 실제 코드를 공부하려면 [STM32·ESP32 펌웨어 교과서](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/STM32_ESP32_Firmware_Textbook_ko.md)를 읽는다. 순차 본문·PC 예제·문제 해설·소스 지도를 포함하며, 현재 상태를 판정하는 검증 보고서와는 별도다.

기본 열람용 회로도는 [전기 설계 PDF](../09_Electrical_Design/README.md), RevA.3의 파생 도면·파일 대조는 [12/02 마감](progress/2026-12-02_progress.md), 다른 영역을 포함한 이전 점검은 [11/22 당시 기록](progress/2026-11-22_progress.md#프로젝트-자료-점검)에 있다.

## 기획과 요구사항

| 문서 | 내용 |
| --- | --- |
| [`PROJECT_MEMORY.md`](../PROJECT_MEMORY.md) | Stable project memory, fixed decisions, open decisions, next actions |
| [`AGENTS.md`](../AGENTS.md) | Project-specific Codex instructions |
| [`01_Goal_and_Scope.md`](../00_Project_Charter/01_Goal_and_Scope.md) | Project goal, scope, MVP boundary, learning goals |
| [`02_Component_Inventory.md`](../00_Project_Charter/02_Component_Inventory.md) | Available components, missing items, purchase status |
| [`03_Initial_Purchase_and_Safety.md`](../00_Project_Charter/03_Initial_Purchase_and_Safety.md) | Initial purchase list, LiPo safety, fuse/switch decisions |

## 시스템 아키텍처

| 문서 | 내용 |
| --- | --- |
| [`01_MCU_Datasheet_Reading_Map_ko.md`](../01_System_Architecture/01_MCU_Datasheet_Reading_Map_ko.md) | STM32 datasheet reading map and project-relevant sections |
| [`02_MCU_Introduction_and_Description_ko.md`](../01_System_Architecture/02_MCU_Introduction_and_Description_ko.md) | STM32F446RE feature summary and project fit |
| [`03_MCU_Core_Memory_Interrupts_ko.md`](../01_System_Architecture/03_MCU_Core_Memory_Interrupts_ko.md) | Core, memory, interrupt, clock implications |
| [`04_MCU_Timers_and_Watchdogs_ko.md`](../01_System_Architecture/04_MCU_Timers_and_Watchdogs_ko.md) | Timer, PWM, encoder, watchdog architecture |
| [`05_MCU_Communication_and_IO_Peripherals_ko.md`](../01_System_Architecture/05_MCU_Communication_and_IO_Peripherals_ko.md) | UART, I2C, SPI, bxCAN, GPIO, ADC analysis |
| [`06_MCU_Pin_Allocation_Candidate_ko.md`](../01_System_Architecture/06_MCU_Pin_Allocation_Candidate_ko.md) | First STM32 pin allocation candidate |
| [`07_ESP32S3_Features_and_Project_Role_ko.md`](../01_System_Architecture/07_ESP32S3_Features_and_Project_Role_ko.md) | ESP32-S3 features and support-controller role |
| [`08_Motor_Driver_and_HBridge_Control_ko.md`](../01_System_Architecture/08_Motor_Driver_and_HBridge_Control_ko.md) | MDD10A decision and PWM+DIR control model |
| [`09_STM32_ESP32_UART_Interface_Contract_ko.md`](../01_System_Architecture/09_STM32_ESP32_UART_Interface_Contract_ko.md) | UART command/telemetry contract |
| [`10_System_Architecture_Roadmap_CAN_RTOS_LL_ko.md`](../01_System_Architecture/10_System_Architecture_Roadmap_CAN_RTOS_LL_ko.md) | CAN, FreeRTOS, LL Driver roadmap |
| [`11_System_Block_Diagram_and_Interface_Map_ko.md`](../01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md) | Hardware/software interface map |
| [`12_Power_Distribution_and_Safety_Architecture_ko.md`](../01_System_Architecture/12_Power_Distribution_and_Safety_Architecture_ko.md) | Power domains, fuse, switch, buck, grounding |
| [`13_FreeRTOS_Task_Architecture_ko.md`](../01_System_Architecture/13_FreeRTOS_Task_Architecture_ko.md) | RTOS task ownership, timing, queue model |
| [`14_CAN_Bus_Integration_Plan_ko.md`](../01_System_Architecture/14_CAN_Bus_Integration_Plan_ko.md) | CAN hardware, IDs, frames, validation plan |
| [`15_HAL_to_LL_Driver_Migration_Strategy_ko.md`](../01_System_Architecture/15_HAL_to_LL_Driver_Migration_Strategy_ko.md) | HAL baseline and LL migration strategy |
| [`16_Control_Loop_and_State_Machine_ko.md`](../01_System_Architecture/16_Control_Loop_and_State_Machine_ko.md) | Safety state machine and motor control loop |
| [`17_Drivetrain_Kinematics_and_Odometry_Plan_ko.md`](../01_System_Architecture/17_Drivetrain_Kinematics_and_Odometry_Plan_ko.md) | Tracked drivetrain kinematics and odometry |
| [`18_Fault_Model_and_Safety_Cases_ko.md`](../01_System_Architecture/18_Fault_Model_and_Safety_Cases_ko.md) | Fault cases, detection, safe responses |
| [`19_Architecture_Decision_Record_ko.md`](../01_System_Architecture/19_Architecture_Decision_Record_ko.md) | Accepted, deferred, rejected architecture decisions |
| [`20_Motor_Driver_Selection_Comparison_ko.md`](../01_System_Architecture/20_Motor_Driver_Selection_Comparison_ko.md) | BTS7960 to MDD10A decision history and driver comparison |
| [`21_Physical_EStop_Architecture_ko.md`](../01_System_Architecture/21_Physical_EStop_Architecture_ko.md) | Physical E-stop safety goal, K1 relay energy path and independent sense path |
| [`22_Physical_EStop_Hazard_Analysis_ko.md`](../01_System_Architecture/22_Physical_EStop_Hazard_Analysis_ko.md) | E-stop life-cycle hazards, initial risk screening and derived design inputs |
| [`23_Physical_EStop_FMEA_ko.md`](../01_System_Architecture/23_Physical_EStop_FMEA_ko.md) | K1/S0/re-enable/monitoring failure modes, effects, detection and treatments |
| [`24_Physical_EStop_Safety_Requirements_ko.md`](../01_System_Architecture/24_Physical_EStop_Safety_Requirements_ko.md) | 20 testable E-stop safety requirements, acceptance criteria and TBR register |
| [`25_Physical_EStop_RevB_Circuit_Architecture_ko.md`](../01_System_Architecture/25_Physical_EStop_RevB_Circuit_Architecture_ko.md) | RevB K1 three-wire control, independent sense와 connector/test-point baseline; dual rail diagnostic은 post-MVP option |
| [`26_Physical_EStop_Component_and_Rating_Selection_ko.md`](../01_System_Architecture/26_Physical_EStop_Component_and_Rating_Selection_ko.md) | S0/S2/K2/opto candidates, minimum-load correction, K1/F1/main-current coordination gates |
| [`27_Production_Open_Loop_Command_Mapper_ko.md`](../01_System_Architecture/27_Production_Open_Loop_Command_Mapper_ko.md) | P-02A normalized differential mixer, coupled saturation, pure interface and host vectors |

## 하드웨어 검증

| 문서 | 내용 |
| --- | --- |
| [`README.md`](../02_Hardware_Validation/README.md) | Hardware validation sequence and evidence policy |
| [`00_MDD10A_Visual_and_Multimeter_Inspection.md`](../02_Hardware_Validation/00_MDD10A_Visual_and_Multimeter_Inspection.md) | MDD10A unpowered visual inspection and hard-short check |
| [`01_Power_Bringup_Checklist.md`](../02_Hardware_Validation/01_Power_Bringup_Checklist.md) | Battery, fuse, switch, wiring, and no-load power checks |
| [`02_Buck_Converter_Calibration_Log.md`](../02_Hardware_Validation/02_Buck_Converter_Calibration_Log.md) | XL4015 output calibration and load checks |
| [`03_MDD10A_Logic_Input_Test.md`](../02_Hardware_Validation/03_MDD10A_Logic_Input_Test.md) | MDD10A PWM/DIR logic input and safe output behavior test |
| [`04_Encoder_Signal_Safety_Test.md`](../02_Hardware_Validation/04_Encoder_Signal_Safety_Test.md) | Encoder voltage, pull-up, direction, and STM32-safe input checks |
| [`05_First_Motor_No_Load_Test.md`](../02_Hardware_Validation/05_First_Motor_No_Load_Test.md) | One-motor lifted/no-load low-duty validation |
| [`06_Left_Right_Drivetrain_Test.md`](../02_Hardware_Validation/06_Left_Right_Drivetrain_Test.md) | Left/right drivetrain low-speed chassis validation |
| [`07_STM32_ESP32_UART_Wiring_Checklist.md`](../02_Hardware_Validation/07_STM32_ESP32_UART_Wiring_Checklist.md) | STM32 + ESP32 board-only UART wiring checklist |
| [`08_Adapter_Plate_Fit_Check.md`](../02_Hardware_Validation/08_Adapter_Plate_Fit_Check.md) | Fabricated adapter plate dimensions, chassis fit, module mounting, and clearance validation |
| [`09_Motor_Output_Waveform_and_Shutdown_Latency_Test.md`](../02_Hardware_Validation/09_Motor_Output_Waveform_and_Shutdown_Latency_Test.md) | Motor-output PWM/DIR, active shutdown and reset-boot logic-analyzer results with remaining power-stage boundary |

## 펌웨어와 PC 검증

| 문서 | 내용 |
| --- | --- |
| [펌웨어 앱·모듈 목차](../03_Firmware/README.md) | 마지막 보드 실행·기초 모듈 준비·다음 구현, 앱별 빌드 폴더 구분 |
| [STM32 프로젝트](../03_Firmware/stm32_uart_mvp/) | CubeMX 설정과 HAL 기반 펌웨어 |
| [STM32 제어·통신 코드](../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) | 명령 검증, 상태 전이, timeout, E-stop latch/reset |
| [PWM/DIR 출력](../03_Firmware/stm32_uart_mvp/Core/Src/motor_output.c) | 출력 허용 조건과 채널별 구동 신호 |
| [엔코더 처리](../03_Firmware/stm32_uart_mvp/Core/Src/encoder_speed.c) | 카운트 차이, 누적값과 속도 환산 |
| [ESP32 UART 브리지](../03_Firmware/esp32_uart_bridge/README.md) | ESP-IDF 프로젝트와 통신 흐름 |
| [현재 ESP Wi-Fi 앱](../03_Firmware/esp32_wifi_link/README.md) | W4/W5 실제 TEL/WS·비구동 PING/DISARM, 기초 제어 모듈과 미연결 실행 경로 |
| [PC 검증 코드](../03_Firmware/tests/) | 정적 소스/참조 모델·실제 C 함수/모듈·PAGE JavaScript 모의 검사 |
| [검증 종류·실행 안내](../03_Firmware/tests/README.md#검사-종류와-선택) | Python/C·Node.js 선택, PASS/SKIP과 사용자 빌드·보드 증거 구분 |

## PC 도구와 대시보드

| 문서 | 내용 |
| --- | --- |
| [`README.md`](../04_PC_Serial_Control/README.md) | PC-side UART command, telemetry logging, and dashboard mock direction |
| [`tools/UartMvpTool.ps1`](../04_PC_Serial_Control/tools/UartMvpTool.ps1) | Windows PowerShell UART MVP frame builder, sender, monitor, and logger |
| [`tools/uart_mvp_tool.sh`](../04_PC_Serial_Control/tools/uart_mvp_tool.sh) | Ubuntu/Linux Bash UART MVP frame builder, sender, monitor, and logger |
| [`tools/uart_mvp_tool.py`](../04_PC_Serial_Control/tools/uart_mvp_tool.py) | PC-side UART MVP frame builder, sender, monitor, and logger |
| [`tools/ServeWebDashboard.ps1`](../04_PC_Serial_Control/tools/ServeWebDashboard.ps1) | Windows localhost server for the browser Web Serial dashboard |
| [`tools/serve_web_dashboard.sh`](../04_PC_Serial_Control/tools/serve_web_dashboard.sh) | Ubuntu/Linux localhost server for the browser Web Serial dashboard |
| [`web_serial_dashboard`](../04_PC_Serial_Control/web_serial_dashboard/README.md) | Browser-based Web Serial UART MVP dashboard |
| [`docs/01_PC_UART_MVP_Test_Tool_ko.md`](../04_PC_Serial_Control/docs/01_PC_UART_MVP_Test_Tool_ko.md) | PC-side UART MVP test tool usage guide |
| [`docs/02_STM32_UART_MVP_Firmware_Guide_ko.md`](../04_PC_Serial_Control/docs/02_STM32_UART_MVP_Firmware_Guide_ko.md) | STM32 USART2/ring-buffer/parser firmware guide for the PC-first UART MVP |
| [`docs/03_Ubuntu_UART_MVP_Test_Tool_ko.md`](../04_PC_Serial_Control/docs/03_Ubuntu_UART_MVP_Test_Tool_ko.md) | Ubuntu PC-side UART MVP test tool usage guide |
| [`docs/04_Web_Serial_Dashboard_ko.md`](../04_PC_Serial_Control/docs/04_Web_Serial_Dashboard_ko.md) | Web Serial UART MVP dashboard usage guide |
| [`docs/05_UART_MVP_Runbook_ko.md`](../04_PC_Serial_Control/docs/05_UART_MVP_Runbook_ko.md) | End-to-end UART MVP execution guide |
| [`docs/06_STM32_UART_MVP_Detailed_Implementation_ko.md`](../04_PC_Serial_Control/docs/06_STM32_UART_MVP_Detailed_Implementation_ko.md) | STM32CubeMX-first detailed firmware implementation guide for UART MVP |

## 학습 노트

| 문서 | 내용 |
| --- | --- |
| [`README.md`](../07_Embedded_Learning_Notes/README.md) | Embedded learning note policy and folder map |
| [`01_Concept_Notes/README.md`](../07_Embedded_Learning_Notes/01_Concept_Notes/README.md) | Concept note index |
| [`01_GPIO_Alternate_Function_and_CubeMX_ko.md`](../07_Embedded_Learning_Notes/01_Concept_Notes/01_GPIO_Alternate_Function_and_CubeMX_ko.md) | GPIO alternate function and CubeMX-generated initialization |
| [`02_UART_Interrupt_Ring_Buffer_ko.md`](../07_Embedded_Learning_Notes/01_Concept_Notes/02_UART_Interrupt_Ring_Buffer_ko.md) | UART RX interrupt, ISR, ring buffer, parser split |
| [`03_Timer_Encoder_Mode_ko.md`](../07_Embedded_Learning_Notes/01_Concept_Notes/03_Timer_Encoder_Mode_ko.md) | Timer encoder mode and A/B quadrature counting |
| [`04_DMA_Interrupt_Timer_Comparison_ko.md`](../07_Embedded_Learning_Notes/01_Concept_Notes/04_DMA_Interrupt_Timer_Comparison_ko.md) | DMA, interrupt, and timer role comparison |
| [`05_HAL_LL_Direct_Register_ko.md`](../07_Embedded_Learning_Notes/01_Concept_Notes/05_HAL_LL_Direct_Register_ko.md) | HAL, LL, direct-register development strategy |
| [`06_I2C_SPI_IMU_Interface_Choice_ko.md`](../07_Embedded_Learning_Notes/01_Concept_Notes/06_I2C_SPI_IMU_Interface_Choice_ko.md) | I2C-first and SPI-fallback IMU interface rationale |
| [`02_STM32_Board_Practice/README.md`](../07_Embedded_Learning_Notes/02_STM32_Board_Practice/README.md) | NUCLEO-F446RE practice log index |
| [`03_ESP32_Board_Practice/README.md`](../07_Embedded_Learning_Notes/03_ESP32_Board_Practice/README.md) | ESP32-S3 practice log index |
| [`03_ESP32_Board_Practice/001_ESP32_UART_Command_Bridge_ko.md`](../07_Embedded_Learning_Notes/03_ESP32_Board_Practice/001_ESP32_UART_Command_Bridge_ko.md) | ESP32 UART command source and telemetry relay practice |
| [`04_Interface_Protocol_Practice/README.md`](../07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/README.md) | UART/CAN command and telemetry protocol practice |
| [`001_UART_Command_Telemetry_Protocol_ko.md`](../07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/001_UART_Command_Telemetry_Protocol_ko.md) | UART command/telemetry frame, required fields, ACK/ERR, safety-state behavior |
| [`002_PC_Telemetry_Dashboard_Mock_ko.md`](../07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/002_PC_Telemetry_Dashboard_Mock_ko.md) | PC-side telemetry dashboard mock plan |
| [`003_Optional_WebSocket_AI_Log_Diagnosis_ko.md`](../07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/003_Optional_WebSocket_AI_Log_Diagnosis_ko.md) | Optional WebSocket dashboard and AI-assisted log diagnosis extension |
| [`05_Debugging_Measurement/README.md`](../07_Embedded_Learning_Notes/05_Debugging_Measurement/README.md) | Measurement and debugging evidence index |

## 기구 설계

| 문서 | 내용 |
| --- | --- |
| [`README.md`](../08_Mechanical_Design/README.md) | Mechanical design index, revision policy, and current release gate |
| [`01_Adapter_Plate_and_Electronics_Layout_ko.md`](../08_Mechanical_Design/01_Adapter_Plate_and_Electronics_Layout_ko.md) | Adapter plate geometry, electronics placement, Draft history, and Rev A state |
| [`02_Adapter_Plate_RevA_Manufacturing_Preflight_ko.md`](../08_Mechanical_Design/02_Adapter_Plate_RevA_Manufacturing_Preflight_ko.md) | Rev A dimension, A4 1:1, vector PDF, and vendor-order preflight report |
| [`source/chassis/README.md`](../08_Mechanical_Design/source/chassis/README.md) | Preserved R3 tracked-chassis hole-pattern DWG and SHA-256 |
| [`releases/revA/README.md`](../08_Mechanical_Design/releases/revA/README.md) | Rev A DWG, DXF, SVG, PDF release artifacts and SHA-256 index |
| [`references/vendor_templates/README.md`](../08_Mechanical_Design/references/vendor_templates/README.md) | Preserved Multimaker source template and SHA-256 |

## 전기 설계

| 문서 | 내용 |
| --- | --- |
| [`README.md`](../09_Electrical_Design/README.md) | Electrical design scope, RevA status, verified/TBD boundary and artifact index |
| [`Tracked_Mobile_Robot_Wiring_RevA.kicad_sch`](../09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevA/Tracked_Mobile_Robot_Wiring_RevA.kicad_sch) | RevA KiCad functional wiring source |
| [`2026-07-28_Tracked_Mobile_Robot_Wiring_RevA_erc.rpt`](../09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevA/reports/2026-07-28_Tracked_Mobile_Robot_Wiring_RevA_erc.rpt) | Dated ERC evidence, 0 errors / 0 warnings |
| [`2026-07-28_Tracked_Mobile_Robot_Wiring_RevA_draft.pdf`](../09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevA/exports/2026-07-28_Tracked_Mobile_Robot_Wiring_RevA_draft.pdf) | Human-readable RevA draft review export |

## 실행 계획

현재 재개는 [10/11 진행 기록](progress/2026-10-11_progress.md), [ARM/CMD 초기 계약](plans/2026-10-10_WiFi_ARM_CMD_Control_Contract_ko.md)와 [작업 현황](handoff/CURRENT_SESSION_CONTEXT.md)을 따른다.
W4/W5 비구동과 단일 모터의 제한된 관측은 완료했다. parser/ticket/owner 실제PC15/12/9 PASS·ESP 빌드 성공 사용자 확인 이후 상태·시간 제한·ACK/TEL·취소/정지 흐름이 다음 작업이다. 큐/UART·브라우저 제어 연결과 새 보드 시험은 남아 있다. 아래 날짜별 계획은 당시 순서다.

| 문서 | 내용 |
| --- | --- |
| [UART·헤더 배치와 T004 계획](plans/2026-09-11_UART_Debug_Header_and_T004_Continuation_Plan_ko.md) | 9/15까지 누적된 도면 검토와 미완료 단계 |
| [`docs/plans/README.md`](../docs/plans/README.md) | Short-term execution plan index |
| [`docs/plans/00_Project_Master_Plan_To_Final_MVP_ko.md`](../docs/plans/00_Project_Master_Plan_To_Final_MVP_ko.md) | Current V-model gate roadmap to the portfolio-ready final MVP |
| [`docs/plans/2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md`](../docs/plans/2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md) | recorded continuation: remaining wire-open, conditioned sense, firmware and direct downstream-rail gates |
| [`docs/plans/2026-09-03_RevC_Unpowered_Photo_Hole_DMM_Inspection_Plan_ko.md`](../docs/plans/2026-09-03_RevC_Unpowered_Photo_Hole_DMM_Inspection_Plan_ko.md) | Historical RevC local unpowered inspection runbook and K2 bottom-view erratum |
| [`docs/plans/2026-06-08_to_2026-06-10_hardware_execution_plan.md`](../docs/plans/2026-06-08_to_2026-06-10_hardware_execution_plan.md) | Fuse soldering, MDD10A inspection, and Wednesday parts follow-up plan |
| [`docs/plans/2026-07-10_board_only_stm32_esp32_uart_bridge_plan.md`](../docs/plans/2026-07-10_board_only_stm32_esp32_uart_bridge_plan.md) | STM32 + ESP32 board-only UART bridge plan |
| [`docs/plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`](../docs/plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md) | Recorded scope/sequence for final critical path, P-01~P-09 and arrival-day gates |
| [`docs/plans/2026-08-26_Pre_Arrival_Schedule_ko.md`](../docs/plans/2026-08-26_Pre_Arrival_Schedule_ko.md) | Historical pre-arrival schedule baseline through 2026-09-15, including milestones, buffers and delivery transitions |

## 포트폴리오

| 문서 | 내용 |
| --- | --- |
| [`docs/portfolio/README.md`](../docs/portfolio/README.md) | Portfolio strategy index |
| [`docs/portfolio/01_Robotics_System_Integration_Engineer_Strengths_ko.md`](../docs/portfolio/01_Robotics_System_Integration_Engineer_Strengths_ko.md) | Robotics system-integration engineer strengths to emphasize |
| [`docs/portfolio/02_Tracked_Mobile_Robot_Portfolio_Strengths_and_Next_Additions_ko.md`](../docs/portfolio/02_Tracked_Mobile_Robot_Portfolio_Strengths_and_Next_Additions_ko.md) | Current project portfolio strengths, gaps, and next additions |
| [`docs/portfolio/03_Engineering_Basis_and_Standards_Traceability_ko.md`](../docs/portfolio/03_Engineering_Basis_and_Standards_Traceability_ko.md) | Engineering Basis IDs, standards-informed claim boundaries, retrospective alignment, and forward design criteria |

## 요구사항 추적과 시험 보고서

| 문서 | 내용 |
| --- | --- |
| [`docs/verification/README.md`](../docs/verification/README.md) | Lightweight V-model verification index |
| [시험·빌드 증거 보존 절차](verification/EVIDENCE_CAPTURE_GUIDE_ko.md) | 원본/발췌·소스/빌드/플래시 식별값·조건·판정·마감 기록 방법. 과거 원본 부재는 유지 |
| [`docs/verification/01_UART_MVP_Requirements_ko.md`](../docs/verification/01_UART_MVP_Requirements_ko.md) | UART MVP requirements and acceptance criteria |
| [`docs/verification/02_UART_MVP_Verification_Matrix_ko.md`](../docs/verification/02_UART_MVP_Verification_Matrix_ko.md) | UART MVP requirements-to-evidence verification matrix |
| [`docs/verification/03_UART_MVP_Test_Report_2026-07-09_ko.md`](../docs/verification/03_UART_MVP_Test_Report_2026-07-09_ko.md) | 2026-07-09 STM32 + Web Serial UART MVP test report |
| [`docs/verification/04_ESP32_STM32_UART_Bridge_Verification_Plan_ko.md`](../docs/verification/04_ESP32_STM32_UART_Bridge_Verification_Plan_ko.md) | ESP32 -> STM32 UART bridge verification plan |
| [`docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md`](../docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md) | Project-wide power, mechanical, motor, encoder, drivetrain, and acceptance traceability matrix |
| [`docs/verification/06_Physical_EStop_Requirements_and_Verification_Plan_ko.md`](../docs/verification/06_Physical_EStop_Requirements_and_Verification_Plan_ko.md) | Physical E-stop requirements and staged verification plan |
| [`docs/verification/07_STM32_Motor_Output_Waveform_and_Direction_Timing_Test_Report_2026-08-03_ko.md`](../docs/verification/07_STM32_Motor_Output_Waveform_and_Direction_Timing_Test_Report_2026-08-03_ko.md) | Logic-analyzer PWM/duty/direction-settle test report and open safety gates |
| [`docs/verification/08_ESP32_STM32_UART_Strict_Parser_Normal_Sequence_Test_Report_2026-08-03_ko.md`](../docs/verification/08_ESP32_STM32_UART_Strict_Parser_Normal_Sequence_Test_Report_2026-08-03_ko.md) | Historical fixed-delay strict-parser normal-sequence report |
| [`docs/verification/09_ESP32_STM32_UART_Response_Gated_Startup_Test_Report_2026-08-03_ko.md`](../docs/verification/09_ESP32_STM32_UART_Response_Gated_Startup_Test_Report_2026-08-03_ko.md) | Gate A/B and wrong-ACK response-gated runtime report with evidence limits |
| [`docs/verification/10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md`](../docs/verification/10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md) | Active DISARM UART-to-PWM MCU-pin first baseline report |
| [`docs/verification/11_ESP32_Duplicate_Required_Seq_ACK_Recovery_Test_Report_2026-08-06_ko.md`](../docs/verification/11_ESP32_Duplicate_Required_Seq_ACK_Recovery_Test_Report_2026-08-06_ko.md) | T-BRIDGE-008A duplicate required `seq` rejection/recovery subvector and safe restore report |
| [`docs/verification/12_ESP32_Trailing_Comma_ACK_Recovery_Test_Report_2026-08-07_ko.md`](../docs/verification/12_ESP32_Trailing_Comma_ACK_Recovery_Test_Report_2026-08-07_ko.md) | T-BRIDGE-008A trailing-comma rejection/recovery, safe restore, full-build 0/0 and artifact reproduction report |
| [`docs/verification/13_ESP32_Required_Seq_Uint32_Overflow_ACK_Recovery_Test_Report_2026-08-07_ko.md`](../docs/verification/13_ESP32_Required_Seq_Uint32_Overflow_ACK_Recovery_Test_Report_2026-08-07_ko.md) | T-BRIDGE-008A required-`seq` uint32 overflow rejection/recovery and post-test safe restore report |
| [`docs/verification/14_ESP32_Partial_Frame_Name_ACK_Recovery_Test_Report_2026-08-11_ko.md`](../docs/verification/14_ESP32_Partial_Frame_Name_ACK_Recovery_Test_Report_2026-08-11_ko.md) | T-BRIDGE-008A partial-frame-name rejection/recovery and safe full-build/flash/runtime closeout report |
| [`docs/verification/15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md`](../docs/verification/15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md) | T-BRIDGE-008A remaining response vectors, T-BRIDGE-008B 8-vector와 final safe evidence report |
| [`docs/verification/16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md`](../docs/verification/16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md) | Timeout/fault/reset FAIL→10 kΩ PASS, evidence hash와 final safe restore report |
| [`docs/verification/17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md`](../docs/verification/17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md) | Final perfboard MDD10A-input 19 kHz active DIR/PWM, direction margin and hook-0 all-LOW closeout |
| [`docs/verification/18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md`](../docs/verification/18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md) | Direct-PC7 E-stop latch/reset runtime과 F1/K2/resistor component incoming precheck evidence |
| [`docs/verification/19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md`](../docs/verification/19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md) | K1/S0/S2/VO617A-3/P6KE/F2 unpowered incoming screens and loose 6P connector/tooling evidence boundary |
| [`docs/verification/20_P03_Command_Timeout_Disarmed_Rearm_Target_Runtime_Test_Report_2026-08-28_ko.md`](../docs/verification/20_P03_Command_Timeout_Disarmed_Rearm_Target_Runtime_Test_Report_2026-08-28_ko.md) | recorded-default P-03 target UART/PWM recovery, evidence hashes and all-hooks-`0U` safe restore |
| [`docs/verification/21_REQ_SAFE_004_500ms_Command_Timeout_and_Recovery_Target_Runtime_Test_Report_2026-08-28_ko.md`](../docs/verification/21_REQ_SAFE_004_500ms_Command_Timeout_and_Recovery_Target_Runtime_Test_Report_2026-08-28_ko.md) | Canonical 500 ms same-run UART/PWM acceptance and run04 post-run safe restore evidence/hashes |
| [`docs/verification/22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md`](../docs/verification/22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md) | Software-applied signed PWM TEL/ESP parser runtime, hook-0 safe restore and evidence boundary |
| [`docs/verification/23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md`](../docs/verification/23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md) | Stop reason/accepted-CMD age telemetry와 direct-PC7 active/latch UART subset; reset 및 hook-0 target reflash/runtime restore는 OPEN |
| [`docs/verification/24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md`](../docs/verification/24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md) | RevC/6P/K1 assembly, K2 polarity corrective action and bounded 12.24 V control-only nominal test report |
| [로직 전원·감지 신호 검사](verification/25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md) | XL4015 두 전원 경로와 conditioned PC7 LOW/HIGH/wire-open의 사용자 보고 결과 |
| [T004 펌웨어·PWM 통합시험](verification/26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md) | 감지·latch/reset·단선 시 PWM 차단과 all-hooks-0U 복구 PASS |
| [T005A 전력단 시험과 복구](verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md) | MDD B+ 연결 후 직접 전압·6캡처·복구 기록; 전체 판정 PARTIAL |
| [엔코더 조정부 납땜·전기 검사](verification/28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md) | 저항·연결·JENC +5.05V PASS; 실제 엔코더 후속 결과는 reports 29/30 |
| [차량 좌우 정정·손회전 확인](verification/29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md) | 현재 A=left/M1/TIM3, B=right/M2/TIM5; 교환 후 사용자 보고 PASS |
| [실제 엔코더·전력단 검사 마감](verification/30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md) | warm reset169TEL, 전압·배터리·S1 CPS 관측과 M1 코드 입력 WIP |
| [단일 모터 구동·교차시험·DIR 보정](verification/31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md) | A/M1 회전과 B/M2 양방향·timeout 확인, 현재 시험 이미지와 미완료 범위 |

## 계측·빌드 원본 자료

| 문서 | 내용 |
| --- | --- |
| [`assets/logs/firmware_build/2026-08-07_post_t_bridge_008a_trailing_comma_safe_clean_build_pass.txt`](../assets/logs/firmware_build/2026-08-07_post_t_bridge_008a_trailing_comma_safe_clean_build_pass.txt) | Post-Clean 31-object full-build and link console, 0 errors / 0 warnings |
| [`assets/logs/firmware_build/2026-08-07_t_bridge_008a_required_seq_uint32_overflow_ack_controlled_and_safe_build_flash.md`](../assets/logs/firmware_build/2026-08-07_t_bridge_008a_required_seq_uint32_overflow_ack_controlled_and_safe_build_flash.md) | Required-`seq` uint32 overflow controlled/safe build, artifact and session-observed flash evidence |
| [`assets/logs/firmware_build/2026-08-29_p04b_hook0_isolated_build_pass.md`](../assets/logs/firmware_build/2026-08-29_p04b_hook0_isolated_build_pass.md) | P-04B all-hooks-`0U` isolated STM32/ESP32 build, artifact hashes and target reflash/runtime boundary |

## 진행 기록

| 문서 | 내용 |
| --- | --- |
| [2026-09-15 문서 개편과 현황 정리](progress/2026-09-15_progress.md) | README 개편, 9/15 도면 검토 기록과 현재 저장본 차이, 다음 작업 |
| [2026-09-19 배선 마감](progress/2026-09-19_progress.md) | UART/CTRL/ENC/IMU 배선과 무전원 검사 완료 기록 |
| [2026-09-22 T004 완료](progress/2026-09-22_progress.md) | Conditioned firmware/PWM 통합시험과 안전 설정 복구 |
| [2026-09-23 엔코더 조정부 마감](progress/2026-09-23_progress.md) | 당시 영구 조정부 검사와 T005A 증거 보존 |
| [2026-09-27 엔코더·전력단 마감과 코드 WIP](progress/2026-09-27_progress.md) | 실제 엔코더·좌우 정정·warm reset 결과, M1 코드 중단 위치와 재개 순서 |
| [`docs/progress/README.md`](../docs/progress/README.md) | Progress log policy and index |
| [`docs/progress/2026-06-08_progress.md`](../docs/progress/2026-06-08_progress.md) | recorded project progress snapshot |
| [`docs/progress/2026-06-21_progress.md`](../docs/progress/2026-06-21_progress.md) | MDD10A/BTS7960 document consistency update |
| [`docs/progress/2026-06-22_progress.md`](../docs/progress/2026-06-22_progress.md) | STM32CubeMX-first UART MVP firmware implementation guide update |
| [`docs/progress/2026-07-09_progress.md`](../docs/progress/2026-07-09_progress.md) | STM32 UART MVP Web Serial validation, evidence capture, and verification docs |
| [`docs/progress/2026-07-10_progress.md`](../docs/progress/2026-07-10_progress.md) | MDD10A inspection, fused power path validation, XL4015 #1/#2 no-load calibration |
| [`docs/progress/2026-07-14_progress.md`](../docs/progress/2026-07-14_progress.md) | ESP-IDF setup, ESP32 UART loopback, STM32 `TEL/PING/PONG`, ESP32 frame classification |
| [`docs/progress/2026-07-18_progress.md`](../docs/progress/2026-07-18_progress.md) | ESP32 structured telemetry parser and XL4015 load validation |
| [`docs/progress/2026-07-20_progress.md`](../docs/progress/2026-07-20_progress.md) | ESP32 scripted safety sequence, timeout-zero, and UART bridge closeout |
| [`docs/progress/2026-07-23_progress.md`](../docs/progress/2026-07-23_progress.md) | Adapter plate Draft, electronics placement, Onshape Version, and mechanical-layout evidence |
| [`docs/progress/2026-07-24_progress.md`](../docs/progress/2026-07-24_progress.md) | Rev A preflight/vendor blocker and project-wide V-model roadmap refresh |
| [`docs/progress/2026-07-26_progress.md`](../docs/progress/2026-07-26_progress.md) | STM32/MDD10A static routing, encoder conditioning, and TIM3 hand-count checkpoint |
| [`docs/progress/2026-07-27_progress.md`](../docs/progress/2026-07-27_progress.md) | TIM3/TIM5 dual encoder independent motor-off hand-count validation |
| [`docs/progress/2026-07-28_progress.md`](../docs/progress/2026-07-28_progress.md) | KiCad RevA functional wiring draft, dated ERC and PDF evidence |
| [`docs/progress/2026-07-29_progress.md`](../docs/progress/2026-07-29_progress.md) | Dual encoder modular delta/CPS, production TEL -> ESP32 CW/CCW, direction functional regression and Plus transition preparation |
| [`docs/progress/2026-07-30_progress.md`](../docs/progress/2026-07-30_progress.md) | 50-revolution output-shaft calibration and signed CPS-to-mRPM validation |
| [`docs/progress/2026-07-31_progress.md`](../docs/progress/2026-07-31_progress.md) | Strict UART parser fail-closed/recovery test and startup-session weakness discovery |
| [`docs/progress/2026-08-03_progress.md`](../docs/progress/2026-08-03_progress.md) | USART1/PWM/DIR logic-analyzer verification, strict-parser normal sequence와 response-gated ESP32 startup source/static/build checkpoint |
| [`docs/progress/2026-08-04_progress.md`](../docs/progress/2026-08-04_progress.md) | Gate A/B and wrong-ACK runtime, active DISARM 23.50 us, safe-image behavior/provenance boundary and recorded test-hook state |
| [`docs/progress/2026-08-06_progress.md`](../docs/progress/2026-08-06_progress.md) | Safe baseline, T-BRIDGE-008A duplicate-seq subvector PASS (008A overall PARTIAL), safe restore/build/session-observed reflash verify and 14.42 s/TEL 150 regression |
| [`docs/progress/2026-08-07_progress.md`](../docs/progress/2026-08-07_progress.md) | T-BRIDGE-008A trailing-comma와 required-`seq` uint32 overflow subvectors PASS, 각 safe restore/build/reflash/runtime regression |
| [`docs/progress/2026-08-10_progress.md`](../docs/progress/2026-08-10_progress.md) | Engineering Basis catalog, standards claim boundary, and final MVP matrix Basis ID adoption |
| [`docs/progress/2026-08-11_progress.md`](../docs/progress/2026-08-11_progress.md) | Historical T-BRIDGE-008A partial-frame-name PASS and all-hooks-0U safe closeout checkpoint |
| [`docs/progress/2026-08-12_progress.md`](../docs/progress/2026-08-12_progress.md) | UART Gate C와 motor-disconnected timeout/fault/reset-boot PASS; external 10 kΩ pull-down 결정과 power/E-stop next |
| [`docs/progress/2026-08-18_progress.md`](../docs/progress/2026-08-18_progress.md) | MG540 manufacturer data, final perfboard 19 kHz/safe restore PASS, TE K1 catalog numerical PASS와 order, F1/AWG 12/K1 incoming next |
| [`docs/progress/2026-08-24_progress.md`](../docs/progress/2026-08-24_progress.md) | Direct-PC7 latch/reset runtime, recorded host/static 20/20 and F1/K2 incoming precheck evidence |
| [`docs/progress/2026-08-25_progress.md`](../docs/progress/2026-08-25_progress.md) | recorded scope baseline: final remaining-work audit, evidence boundary, E-stop 005A/005B split and pre-arrival queue |
| [`docs/progress/2026-08-26_progress.md`](../docs/progress/2026-08-26_progress.md) | Previous schedule baseline: dated pre-arrival priorities and evidence boundary |
| [`docs/progress/2026-08-27_progress.md`](../docs/progress/2026-08-27_progress.md) | Historical P-02B~P-02C-2와 P-03A/P-03B source/static/full-build completion, canonical `26/26` PASS and partial-arrival transition |
| [`docs/progress/2026-08-28_progress.md`](../docs/progress/2026-08-28_progress.md) | Historical K1/S0/S2/VO617A-3/P6KE/F2 incoming and P-03/REQ-SAFE-004 target-runtime checkpoint |
| [`docs/progress/2026-08-29_progress.md`](../docs/progress/2026-08-29_progress.md) | Historical P-04A completion and P-04B reason/command-age/direct-PC7 active-latch checkpoint; pre-reset-harness `28/28` and paired hook-0 isolated-build boundary |
| [`docs/progress/2026-08-30_progress.md`](../docs/progress/2026-08-30_progress.md) | Previous continuation: canonical `29/29`, default-off reset-harness source/static + ESP isolated build PASS, reset-harness board runtime/target flash OPEN, VH-30J/WX-03B arrived but inspection/first-article crimp NOT RUN |
| [`docs/progress/2026-09-01_progress.md`](../docs/progress/2026-09-01_progress.md) | Physical E-stop perfboard RevC FINAL/PDF checkpoint and user-reported partial R14/U1/K2/D2/JESTOP soldering; assembled continuity/isolation/powered evidence OPEN |
| [`docs/progress/2026-09-03_progress.md`](../docs/progress/2026-09-03_progress.md) | RevC partial-assembly rail/U1/K2 unpowered inspection checkpoint |
| [`docs/progress/2026-09-05_progress.md`](../docs/progress/2026-09-05_progress.md) | RevC/K1/6P completion, K2 polarity correction and motor-disconnected control-only E-stop results |

## 인수인계

| 문서 | 내용 |
| --- | --- |
| [현재 작업 현황](handoff/CURRENT_SESSION_CONTEXT.md) | 재개 지점과 검증 범위 |
| [`docs/handoff/2026-08-18_k1_order_and_physical_estop_continuation_ko.md`](../docs/handoff/2026-08-18_k1_order_and_physical_estop_continuation_ko.md) | Historical K1 order/F1 continuation; superseded by 2026-08-25 progress and plan |
| [`docs/handoff/2026-08-13_power_and_physical_estop_session_ko.md`](../docs/handoff/2026-08-13_power_and_physical_estop_session_ko.md) | Historical RevB pull-down, board power/back-power and early Physical E-stop baseline |
| [`docs/handoff/2026-08-12_focused_uart_gate_c_session_plan_ko.md`](../docs/handoff/2026-08-12_focused_uart_gate_c_session_plan_ko.md) | Completed historical Gate C execution runbook |
| [`docs/handoff/2026-08-06_safe_uart_baseline_handoff.md`](../docs/handoff/2026-08-06_safe_uart_baseline_handoff.md) | Historical pre-partial-name UART checkpoint; superseded by later reports and the 2026-08-18 handoff |
| [`docs/handoff/2026-08-04_uart_runtime_and_active_disarm_handoff.md`](../docs/handoff/2026-08-04_uart_runtime_and_active_disarm_handoff.md) | Historical controlled-test handoff superseded by the 2026-08-06 handoff |
| [`docs/handoff/README.md`](../docs/handoff/README.md) | Handoff index and continuation reading order |
| [`docs/handoff/NEXT_SESSION_START_PROMPT.md`](../docs/handoff/NEXT_SESSION_START_PROMPT.md) | Prompt to paste into a new Codex session |
| [`docs/handoff/2026-07-28_kicad_reva_wiring_handoff.md`](../docs/handoff/2026-07-28_kicad_reva_wiring_handoff.md) | KiCad RevA draft baseline, safety boundary and next firmware/hardware gate |
| [`docs/handoff/2026-07-20_esp32_stm32_uart_bridge_closeout_handoff.md`](../docs/handoff/2026-07-20_esp32_stm32_uart_bridge_closeout_handoff.md) | Historical UART bridge closeout and MDD10A logic-test continuation point |
| [`docs/handoff/2026-07-14_esp32_stm32_uart_bridge_handoff.md`](../docs/handoff/2026-07-14_esp32_stm32_uart_bridge_handoff.md) | Historical handoff from the validated bridge link to structured TEL parsing |
| [`docs/handoff/2026-06-22_tracked_mobile_robot_handoff.md`](../docs/handoff/2026-06-22_tracked_mobile_robot_handoff.md) | Historical STM32CubeMX-first UART MVP handoff |
