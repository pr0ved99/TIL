# 시스템 아키텍처 문서 안내

**12/31 · [범용 주행 명령의 경계](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[DV1](../03_Firmware/tests/common_drive/drive_runtime.md)에서 ESP32는 제어권, STM32는 PI 출력과 정지, PC는 최종 반납 응답을 확인한다. 실물 인계와 단독 주행의 결과를 구분한다.

**12/28 · [검증 68](../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　STM32가 여섯 입력과 VREFINT를 수집한다. ESP32는 상태를 전달하고 [PC 판독기](../04_PC_Serial_Control/tools/adc_capture88.py)는 저장된 진단을 복원한다. 복원 여부는 구동 허가나 정지 판정에 쓰지 않는다.

**12/27 · [검증 67](../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　STM32가 첫 선택을 판정하고 정지 표본을 보낸다. ESP32는 전송 시한을 확인하고 결과를 JSON에 보존한다. 두 보드의 기준 시각은 다르다.

**12/24 · [센서와 통신 경로](../docs/verification/65_RevA3_C49_2026-12-24_ko.md)**　STM32는 전류·온도·전압을 두 채널씩 읽고 K1 상태를 판정한다. ESP32는 두 보드의 기동 번호를 대조해 화면에 표시한다. 모터 전원과 펌웨어의 선택 허가는 각각 확인한다.

**12/23 · 전압과 전류 관측**　[1호 실측 범위](../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md)에 K1 전압과 외부 부하 전류의 측정 경로를 구분했다. 모터 전원선은 분리·절연, 전압 판정은 관측용이다. [마지막 배선](../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_K1_preflight.html#mount)

**12/11 실물 센서 경로.** RPLIDAR C1의 USB 어댑터에서 노트북 ROS 2 Jazzy까지 스캔 수신을 확인했다. 차체에서는 전용 UART로 ESP32-S3에 연결하고 상위 ROS 2로 전달하는 구성을 검토한다. STM32는 기존 IMU와 주행·정지 제어를 담당한다. [실물 스캔·장착 계획](../docs/progress/2026-12-11_progress.md)

**11/27 재개점.** Gazebo GATE-02와 SIM-06 세 채널 재생을 마쳤다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 12/08에 상태 B의 60.2초 연속 수신과 TIM2 중단·복구를 확인했다. [측정 기록](../docs/progress/2026-12-08_progress.md) [7채널 벤치 실측](../docs/verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [현재 인수인계](../docs/handoff/CURRENT_SESSION_CONTEXT.md) [11/24 실측과 재개점](../docs/progress/2026-11-24_progress.md)

**11/20 비실물 대조:** [결과46](../docs/verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md) — 부품/선재 기록과 계산·기존 시험 대조 완료. 현재 남은 설계/기록 수용과 실물 증거를 구분하며 이전 날짜의 다음 작업을 재실행하지 않는다.


**MVP 수용 기록 · 2026-11-20:** [수용 변경안 채택44 §10](../docs/verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)으로 **T005A PASS — 모터 분리·시험한 정상 전원 구성의 공급 차단/PWM 정지/무자동 재출발 기능 범위**. 수치 잔류 전압/에너지·전체 역급전 수용은 OPEN이다. 상위9 PASS·4 PARTIAL, T007 나머지 선행/정량 실측은 BLOCKED. 120fps 촬영 설정 보고를 확보했다. 수시로 바뀌는 모터 연결 상태와 다음 무전원 준비는 현재 인수인계/결정44의 최신 실물 기록을 따른다. 잔여 선행 수용과 정지 측정 준비가 남아 있다. K1 양쪽12AWG 확인으로14AWG 기반 교체/공구 구매 요구는 철회됐다. 새 회로/실물/빌드·플래시/외부 게시 없음. 아래 날짜별 판정은 당시 이력이다.

**2026-11-17 로드맵 작성 이력:** [Ubuntu 듀얼부팅·Nav2·RL 로드맵](../docs/plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md). PCB와 가상 센서/odom/TF/Nav2를 병행하고 RL은 재현 가능한 기준선 뒤 선택적으로 비교한다. Ubuntu24.04/Jazzy/Harmonic은 제안이며 새 설치/실행 전이다. 내장ADC·실물IMU/LiDAR와 물리속도 제어는 미완료다. 기존 ESP 단일 ingress/STM 최종 안전 권한, CAN/RTOS/LL 후속 목표를 유지한다.


상태 대조일: **2026-11-12**. 기존 코드·시험 기록·현재 CAD를 대조한 문서 갱신이며 새 실물 시험 결과가 아니다.

이 폴더는 **현재 설계 계약과 그 결정 근거**를 관리한다. 한국어 `_ko.md`가 정본이고 영문은 보조 참고본이다.
초기 후보·과거 시험 기록·향후 계획은 해당 시점과 범위를 표시해 보존한다.
파일명에 Candidate/Plan이 있거나 작성일이 오래됐다는 이유만으로 폐기된 설계로 취급하지 않는다.

**2026-10-27 AI 후속 계획:** [노트북 인식·판단·후속 통합 계획](../docs/plans/2026-10-27_Laptop_AI_Integration_Plan_ko.md)을 문서화했다. 상위 연산은 노트북에서 먼저 검증하고 ESP 단일 명령 입구/STM 최종 출력을 유지하는 방향이다. 구현·실측·기존 인터페이스 계약 변경은 없으며 이는 당시 다음 순서다. 현재 전기 작업은 보호/설치 결정표 마감이며 새 시뮬레이션 병행 순서는 상단11/17 계획을 따른다.

## 현재 구현과 검증 범위

| 영역 | 현재 기준 | 아직 완료하지 않은 범위 |
| --- | --- | --- |
| 제어 책임 | STM32가 출력·명령 timeout·최종 안전 판단을 소유. ESP32가 production 명령 진입점 | 일반 PC forwarding, CAN transport, STM32 FreeRTOS/LL 전환 |
| 통신 | ESP GPIO17/18 ↔ STM USART1 PA9/10. USART2 PA2/3는 bench logger | 전체 UART/bridge release의 잔여 증거·시험 |
| Wi-Fi·제어 | 현재 앱 `esp32_wifi_link`의 ARM/CMD·owner/state/executor·UART·브라우저 연결. 10/18 지상 주행, 10/20 유실/timeout 기능, 10/24 새 UI·통합 시연 근거 | 전체 오류 조합/시간 수용과 이미지 식별은 각 시험 범위대로 남김 |
| 상태·TEL | 현재 코드 state=`DISARMED/ARMED/FAULT`, 원인은 별도 `reason`. 적용 PWM·command age·CPS 보고 | 확장 상태머신·저전압 입력/정지·IMU 통합. TEL PWM은 소프트웨어 적용값이며 실측 출력 피드백이 아님 |
| 모터 매핑 | A=왼쪽/M1/JENC_1/TIM3, B=오른쪽/M2/JENC_2/TIM5. 지상 전·후진/양방향 회전 및 10/23 1m 실측·추정 기록 확보 | 정밀도·직진성·다양한 하중/노면 수용 |
| PWM/DIR | PB6/PC8=M1, PB7/PC9=M2. B DIR HIGH=전진/LOW=후진 보정 뒤 양방향 단발 확인, A active DISARM과 A/B 각각10%·3초 구동 관측 | 부하·전류·온도·노이즈·반복 기동 및 전체 T-MOTOR-003 수용 조건 |
| 엔코더 | PB4/PB5·PA0/PA1, 1kΩ 직렬+15kΩ 풀다운. CPS/count 및 10/23 지상1m 기록, k=1687/19500mm/count | 외부 기준 속도·노면/하중별 정확도·전체 구동 잡음 검증 |
| 비상정지 | PC7은 `GPIO_Input`이며 EXTI 구현이 아님. conditioned sense/latch/reset/PWM의 모터 분리 T004 PASS, A 구동 중 S0/PWM/CPS 정지 관측 | 11/20 T005A 정상 기능 한정 PASS. T007 정량 정지 및 나머지 선행 수용 미완료. 수치 잔류 에너지·전체 역급전 수용 OPEN |
| 전원 | F1→S1→+버스바에서 K1·두 XL4015·F2 제어 분기. K1 87→MDD B+, MDD B−→GND. 11/5 종료 후 전원 분리 보고 | 정격·열·단자/전원 전이 등 기존 인수 미결. 사용자 제외한 rail-off 조사를 새 선행으로 복원하지 않음 |
| IMU | PB8/PB9 I2C, PB1 INT, PC4 RST 배선·무전원 검사 완료 | CubeMX 설정·센서 전원/모드·풀업·실제 통신과 센서값 |
| CAN | STM PA11 RX/PA12 TX 예약, MCU-230 및 CANable V2.0 Pro 보유 보고. 현재 운영은 UART | 실제 모듈·전원·종단·버스/펌웨어 검증, ESP GPIO4/5는 제안 |
| ADC·Shield | 전류2·온도2·PA4/PB0 전압2의 40부품 회로도, TPS/TMUX 포함. 기본 PDF/연결 목록 최신화 | PCB22풋프린트로 18부품 미반영·미배선. 보호·핀/하네스·기구·ADC/잡음/보정 검증. 자동 저전압은 후속 |

**최근 실물 회차:** 11/5 기존 로봇의 짧은 공중 전진·후진에서 외부 전류/온도를 관측했고 전원 분리 완료를 사용자가 보고했다. [관측·한계](../assets/logs/mvp_measurements/2026-11-05_external_current_temperature_air_run01/README.md). 최신 ESP 앱은 `esp32_wifi_link`이며 10/24 UI 플래시 사용자 보고가 있다. STM/ESP 새 빌드·플래시를 이번 문서 점검에서 수행하지 않았다.

**9/30 로봇 시험 이력:** 당시 ESP는 기판 밖에 두고 GPIO17·18·GND를 연장했다. 두 보드 USB 공급과 XL4015 #1 보드용2P 분리·절연은 최종 로봇 전원 구조와 구분한다.
별도 `esp32_uart_bridge`의 M2_RUN 수동 hook1U·기존 자동 hook4개0U, 정적30 PASS/1 FAIL(default-off)은 해당 앱의 마지막 시험 소스 이력이다. 현재 Wi-Fi 플래시 앱의 설정이 아니다.
과거 all-hooks0U 복구 기록을 이 별도 앱의 복구 완료로 해석하지 않는다. 실제 재개 조건은 [현재 인수인계](../docs/handoff/CURRENT_SESSION_CONTEXT.md), 앱/모듈 구분은 [펌웨어 목차](../03_Firmware/README.md)를 따른다.

## 무엇을 읽을까

| 목적 | 문서 | 읽는 방법 |
| --- | --- | --- |
| MCU 원리 복습 | [01 자료 읽기](01_MCU_Datasheet_Reading_Map_ko.md), [02 개요](02_MCU_Introduction_and_Description_ko.md), [03 코어](03_MCU_Core_Memory_Interrupts_ko.md), [04 타이머](04_MCU_Timers_and_Watchdogs_ko.md), [05 통신·I/O](05_MCU_Communication_and_IO_Peripherals_ko.md) | 개념과 초기 후보를 학습. 실제 배정은 06 기준 |
| 핀·역할·연결 이해 | [06 핀 배정](06_MCU_Pin_Allocation_Candidate_ko.md), [07 ESP 역할](07_ESP32S3_Features_and_Project_Role_ko.md), [11 블록도](11_System_Block_Diagram_and_Interface_Map_ko.md) | 설정·배선·동작 검증을 구분 |
| 출력·통신 계약 | [08 드라이버](08_Motor_Driver_and_HBridge_Control_ko.md), [09 UART](09_STM32_ESP32_UART_Interface_Contract_ko.md), [16 상태·제어](16_Control_Loop_and_State_Machine_ko.md), [27 명령 변환](27_Production_Open_Loop_Command_Mapper_ko.md) | 현재 구현 계약과 향후 확장 모델을 구분 |
| 무선 제어 구현 이해 | [초기 계약](../docs/plans/2026-10-10_WiFi_ARM_CMD_Control_Contract_ko.md), [현재 실행 경로](../03_Firmware/README.md#armcmd-모듈과-실행-경로) | 현재 모듈은 연결되어 있다. 초기 입력 지시를 최신 코드에 덮어쓰지 않고 구현/관측 범위를 대조 |
| 향후 확장 | [10 로드맵](10_System_Architecture_Roadmap_CAN_RTOS_LL_ko.md), [13 FreeRTOS](13_FreeRTOS_Task_Architecture_ko.md), [14 CAN](14_CAN_Bus_Integration_Plan_ko.md), [15 LL](15_HAL_to_LL_Driver_Migration_Strategy_ko.md), [17 주행·오도메트리](17_Drivetrain_Kinematics_and_Odometry_Plan_ko.md) | 목표·진입 조건이며 구현 완료 목록이 아님 |
| 전원·고장·선택 이유 | [12 전원](12_Power_Distribution_and_Safety_Architecture_ko.md), [18 고장 정책](18_Fault_Model_and_Safety_Cases_ko.md), [19 ADR](19_Architecture_Decision_Record_ko.md), [20 드라이버 비교](20_Motor_Driver_Selection_Comparison_ko.md) | 정책과 구현 여부, 당시 선택 이력을 구분 |
| 물리 비상정지 | [21 구조](21_Physical_EStop_Architecture_ko.md), [22 위험 분석](22_Physical_EStop_Hazard_Analysis_ko.md), [23 FMEA](23_Physical_EStop_FMEA_ko.md), [24 요구사항](24_Physical_EStop_Safety_Requirements_ko.md), [25 회로](25_Physical_EStop_RevB_Circuit_Architecture_ko.md), [26 부품](26_Physical_EStop_Component_and_Rating_Selection_ko.md) | 각 Step 종료 기록은 당시 상태. 최신 시험 범위는 아래 근거와 대조 |

## 근거와 문서별 역할

- **설계 계약:** 이 폴더의 한국어 문서. 역할·인터페이스·안전 정책·CAN 프레임 등 변경 시 해당 본문을 갱신한다.
- **현재 판정:** [최종 검증 매트릭스](../docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md). 이 안내의 요약과 충돌하면 시험 범위·기준 시점을 먼저 대조한다.
- **실제 관측:** [25 전원·감지](../docs/verification/25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md), [26 T004](../docs/verification/26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md), [27 T005A](../docs/verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md), [28 엔코더 조정부](../docs/verification/28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md), [29 좌우 정정](../docs/verification/29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md), [30 전력단·엔코더](../docs/verification/30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md), [31 단일 모터](../docs/verification/31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md).
- **다음 작업과 완료 조건:** [전체 실행 계획](../docs/plans/00_Project_Master_Plan_To_Final_MVP_ko.md). 이미 완료한 기능 검사를 옛 문서의 ‘다음 단계’만 보고 반복하지 않는다.
- **후속 완료 범위:** [32 단일 모터 DISARM/S0·3초 구동](../docs/verification/32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md), [33 W4](../docs/verification/33_W4_STM_UART_WebSocket_and_Startup_Status_2026-10-08_ko.md), [34 W5](../docs/verification/34_W5_PING_DISARM_WebSocket_and_Response_Matching_2026-10-10_ko.md), [10/11 모듈·빌드 기록](../docs/progress/2026-10-11_progress.md). 실제 모터·비구동 통신·PC 검사·사용자 빌드의 증거 범위를 합치지 않는다.
- **재개 연결·이미지:** [현재 인수인계](../docs/handoff/CURRENT_SESSION_CONTEXT.md). `PROJECT_MEMORY`는 안정적인 사실과 요약을 보조하며 이 폴더의 설계 계약을 폐기하지 않는다.
- **미확정 배치 제안:** [2층 확장·층간 연결](../09_Electrical_Design/13_Two_Deck_Perfboard_Expansion_Feasibility_2026-09-30_ko.md). 제안 단계이며 현행 VRT나 실장 완료 상태를 바꾸지 않는다.

## 갱신 원칙

1. 현재 설계나 구현이 바뀌면 관련 본문의 상태·표·다음 행동도 함께 수정한다. 앞에 최신 문단만 추가하고 뒤의 현재형 오류를 남기지 않는다.
2. 시험 당시 수치·로그·해시·검사 개수는 날짜가 있는 이력으로 보존한다. 새 결과를 과거 시험에 소급 적용하지 않는다.
3. `선정`, `배선 완료`, `설정 완료`, `제한 조건 검증`, `전체 수용`을 구분한다. 모터가 회전했다는 사실만으로 전체 선행 Gate를 PASS로 바꾸지 않는다.
4. 영문은 대응 한국어 정본과 이 안내로 연결한다. 영문 본문의 과거 checkpoint는 해당 날짜의 기록이며 현재 배선 지시로 사용하지 않는다.
5. ADR·Hazard/FMEA의 과거 근거는 유지하고 변경 결정·조치 결과를 덧붙인다. 제안 중인 확장안을 Accepted 또는 실장 완료로 기록하지 않는다.
