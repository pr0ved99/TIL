# Hardware Validation

**1/3 마감**　[STM32 USB 복구와 전진 기록](../docs/verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)　사용자가 ST-LINK 단자를 재납땜했다. 복구 후 전진 1회 동안 연결이 유지됐다. 단자 내구성과 차체 정지 거리는 미검증이다.

**12/31 · [카펫 실측](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　ROS 2 우회전 4차에서 좌 +883·우 −821카운트와 정지 표본 두 건을 확인했다. 반납 확인과 주행 중 연결 유실 검증은 남아 있다.

**12/30 · [카펫 실측](../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[우회전 두 건](../assets/logs/sensor_design/2026-12-29_sensor_link_183/pivot_video/README.md)과 [직진 한 건](../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/README.md)을 영상과 대조했다. 제동 여유는 미확정이다.

**12/29 · [검증 69](../docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[14% 좌회전](../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md) 때 오른쪽 +14% 출력이 남은 채 엔코더가 4.2초 멎었다. 15%에서는 양방향 회전이 이어졌다. 원인 부품과 바닥별 최소 듀티는 미확정이다.

**12/28 · [검증 68](../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[정지 실측 200스캔](../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html)과 [단측 구동 이력](../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/review.html)의 측정 조건을 구분했다. C-88은 PC 모의 입력이다.

**12/27 · [검증 67](../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　MDD10A B+선은 와고에 체결돼 있다. C-60에서 엔코더 플러그를 교환한 뒤 왼쪽은 M1·J3·TIM3, 오른쪽은 M2·J4·TIM5로 확인했다. 단측 정지 관찰과 물리적 제동 시간은 따로 검증한다.

**12/24 · [RevA.3 1호](../docs/verification/65_RevA3_C49_2026-12-24_ko.md)**　[온도 저항 3점](../assets/logs/pcb_design/2026-12-22_first_board/temperature_c33/README.md) · [센서 장착 후 영점과 실온](../assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/README.md) · [모터 경로 저항](../assets/logs/pcb_design/2026-12-22_first_board/motor_path_c37/README.md) · [전단 단독 재기동](../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/README.md). 장착 후 실제 모터 부하와 보호는 남아 있다.

**12/23**　[지면 우회전 7건](../assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)을 비교한 뒤 모터 구동을 보류하고 [1호 검증](../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md)으로 전환했다. C-31에서는 별도 부하로 센서 두 개를 비교했다. 지면 회전 유지와 회전각은 미확인이다.

## 12/21 · 지면 직진과 공중 회전의 측정 범위

카펫 직진 두 건에서 영상 변위는 약 153·155 mm였다. 159 화면의 공중 좌회전은 10회 모두 종료했고 정지 후 양쪽 출력과 속도가 0이었다. 실제 지면의 회전각과 제동 거리는 별도 측정이 필요하다.

[직진 영상 분석](../assets/logs/sensor_design/2026-12-21_sensor_link_143/README.md) · [실측 10건](../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · [검증 59](../docs/verification/59_Pivot_PI_2026-12-21_ko.md)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [소스 위치와 원본](../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md) · [실측 그래프 PDF](../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf)

104회차 전용 메뉴에서 STM32가 왼쪽 목표를 500 CPS로 두고 오른쪽 목표만 보정마다 15씩 320까지 낮춘다. ESP32는 목표와 순번을 대조한다. 105회차는 공중 전진 5초, 9% 출발, 10% 상한으로 47회 보고와 정지 확인을 마쳤다. 70회차 설명·비교 PDF와 PC 검사 결과는 당시 버전 기준이다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[두 보드 변경점](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 공중에서 좌우 비교

공중에서 한쪽씩 감속한 8회에서 마지막으로 1초간 회전을 유지한 듀티는 좌·우 순으로 전진 4.7%·5.3%, 후진 4.8%·5.4%였다. 정지 후 재출발은 전진 5.6%·6.1%, 후진 4.9%·6.1%까지 확인했다. 한 조건당 한 번씩 공중에서 측정했다. 지상 최저 속도·PID·Nav2 설정은 미확정이다.

[실측 비교 PDF](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 공중에서 출발과 회전 유지 확인

65‰에서 시작한 단계별 재출발은 전진 좌 59·우 60‰, 후진 좌 56·우 60‰까지 확인했다. 연속 감속은 전진 좌 50·우 53‰, 후진 좌 55·우 53‰까지 1초를 채웠다. 지상 부하 시험과 정지 거리 검증은 남아 있다.

[검증 55](../docs/verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

이 폴더는 궤도형 모바일 로봇의 전원, 배선, 모터 드라이버, 엔코더, 초기 구동을 실제로 검증한 기록을 남기는 공간이다.

**상태 대조: 2026-11-12.** 10/18 지상 주행·10/20 유실/timeout 기능·10/23 1m 거리 기록·10/24 시연과 11/5 외부 전류/온도 관측까지 [최신 검증표](../docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)에 연결한다. 아래 단계별 체크리스트는 초기 시험과 각 회차 기록이다. 완료 시험을 자동 반복하지 않는다.

11/5 전원 분리 보고 이후 새 실물 실행은 없다. 전체 MVP PARTIAL/OPEN, T005A PARTIAL/T007 BLOCKED와 정식 열적 수용 미완료를 유지한다. [재개점](../docs/handoff/CURRENT_SESSION_CONTEXT.md)을 따른다.

시스템 아키텍처 문서가 "어떻게 설계할 것인가"를 다룬다면, 이 폴더는 "실제로 안전하게 동작하는지 어떻게 확인했는가"를 다룬다.

## Validation Principle

핵심 원칙:

```text
무전원 검사 -> 전원 검증 -> logic 검증 -> motor power 검증 -> encoder 검증 -> 한쪽 모터 -> 좌우 구동
```

Firmware보다 먼저 확인할 것:

- Battery polarity
- Fuse and switch path
- Buck converter output voltage
- Common ground
- Motor PWM zero default state
- PWM output zero at boot
- Encoder signal voltage
- STM32/ESP32 UART wiring polarity and common ground when doing board-only bridge tests

## Document Order

| Step | Document | Purpose |
| --- | --- | --- |
| 0 | `00_MDD10A_Visual_and_Multimeter_Inspection.md` | MDD10A unpowered visual and hard-short inspection |
| 1 | `01_Power_Bringup_Checklist.md` | Battery, fuse, switch, wiring, no-load power checks |
| 2 | `02_Buck_Converter_Calibration_Log.md` | XL4015 calibration and load validation |
| 3 | `03_MDD10A_Logic_Input_Test.md` | STM32 pin-only 및 MDD10A powered/no-motor PWM/DIR 검증 |
| 4 | `04_Encoder_Signal_Safety_Test.md` | Encoder voltage and STM32-safe signal validation |
| 5 | `05_First_Motor_No_Load_Test.md` | One motor, lifted/no-load, low-duty test |
| 6 | `06_Left_Right_Drivetrain_Test.md` | Left/right drivetrain low-speed validation |
| 7 | `07_STM32_ESP32_UART_Wiring_Checklist.md` | Board-only STM32/ESP32 UART wiring and bring-up checklist |
| 8 | `08_Adapter_Plate_Fit_Check.md` | Fabricated adapter plate dimensions, chassis fit, module mounting, and clearance validation |
| Safety gate | `09_Motor_Output_Waveform_and_Shutdown_Latency_Test.md` | Logic analyzer 기반 PWM/duty, direction settle, boot/DISARM/timeout/fault actual pin timing 검증 |

## Evidence Policy

각 test는 다음 중 가능한 증거를 남긴다.

- Multimeter measurement
- Wiring photo
- Fuse rating used
- Oscilloscope or logic analyzer capture if available
- Serial log
- Short video or photo of test state
- Observed heat, smell, noise, vibration
- Pass/fail decision and next action

Test ID·시험 조건·소스/빌드/플래시 식별값과 원본/발췌 구분은 [증거 보존 절차](../docs/verification/EVIDENCE_CAPTURE_GUIDE_ko.md)를 따른다.
원본이 없는 과거 시험은 그 한계를 유지하고, 새 시험부터 기록한다.

## Safety Rules

- LiPo battery는 테스트가 끝나면 즉시 분리한다.
- Buck converter output은 MCU/ESP32/sensor 연결 전에 반드시 측정한다.
- 첫 motor test는 track을 띄운 상태에서 low duty로만 진행한다.
- Fuse rating은 테스트 단계에 맞게 낮은 값부터 시작한다.
- Motor current는 perfboard copper trace로 흘리지 않는다.
- Unknown encoder output은 STM32에 바로 연결하지 않는다.
- Motor PWM은 reset 중 zero가 기본이어야 한다.

## Current Validation Status

| Area | Status | Evidence |
| --- | --- | --- |
| MDD10A visual/DMM pre-check | PASS | `00_MDD10A_Visual_and_Multimeter_Inspection.md`, `../assets/photos/mdd10a/2026-07-09_01_mdd10a_unpowered_overview.jpg` |
| Power path | PASS | `01_Power_Bringup_Checklist.md`; 2026-07-26 battery 12.36 V / MDD10A input 12.35 V powered-no-motor check 포함 |
| Buck converter output / board power | PASS for XL4015 #1 functional logic-power subset; PARTIAL for XL4015 #2 evidence | 2026-09-08 dual-2P #1 path: 5.02 V pre-connect, 4.97 V individual and 4.95 V combined OUT; NUC E5V 4.94 V/ESP 5V 4.95 V combined, power-off 0 V PASS. #2 J3 5.08 V and conditioned PC7 0.06/3.27 V released/asserted PASS; current/drop/temperature and raw evidence open |
| MDD10A logic input | PASS — motor-disconnected input scope | `03_MDD10A_Logic_Input_Test.md`; permanent signal별 10 kΩ, final perfboard CH1/CH2 19.049/19.058 kHz active 6-step, pre/post-DIR zero 약 2 ms와 hook-0 all-LOW PASS. Physical E-stop, power stage와 actual motor는 별도 Gate |
| Encoder input/count | PARTIAL | 1560 counts/rev 보정 이력 유지. 9/26 report 29: A=left/JENC_1/TIM3, B=right/JENC_2/TIM5 교환 후 독립 손회전·전진 부호·정지 0 사용자 보고 PASS; powered-noise와 external RPM/wheel scale 미검증 |
| First motor no-load | PARTIAL — bounded single-motor observations PASS | reports31/32: B 방향 보정·양방향 단발, A 전진·active DISARM·S0 정지 관측, A/B 각각10%·3초 구동. 전체 T-MOTOR-003의 전류/열·반복/부하 조건 미완료 |
| Left/right drivetrain | Not started | TBD |
| STM32/ESP32 UART bridge wiring | PASS | `07_STM32_ESP32_UART_Wiring_Checklist.md`, `../assets/logs/esp32_uart_bridge/2026-07-20_scripted_safety_sequence_pass.txt` |
| Wi-Fi status / nonmotor command | W4/W5 PASS — USB two-board scope | [report34](../docs/verification/34_W5_PING_DISARM_WebSocket_and_Response_Matching_2026-10-10_ko.md): 실제 TEL/WS·PING/DISARM·입력 거부·timeout/재접속. ARM/CMD 구동·전체 UART release와 별개 |
| Physical E-stop integration | T004 PASS / T005A PARTIAL / formal T-ESTOP-007 BLOCKED | reports26/27/32: conditioned sense/latch/reset/PWM, rail 일부 관측, A S0/PWM/CPS 정지 관측. 기계 정지 시간/거리·rail 동시 계측·전력단 수용 미완료 |
| Adapter plate fit | User-reported received / Ready / Not tested | `08_Adapter_Plate_Fit_Check.md`, `../08_Mechanical_Design/03_Adapter_Plate_RevB_EStop_Mounting_Preflight_2026-08-26_ko.md` |
| Motor output waveform/timing | PASS — motor-disconnected MCU-pin scope | `09_Motor_Output_Waveform_and_Shutdown_Latency_Test.md`; waveform/direction, active DISARM 23.50 us, 300 ms timeout shutdown, fault next-pulse/latch와 signal별 10 kΩ 적용 external-reset LOW PASS. Driver power stage와 actual motor는 별도 gate |

완료한 관측과 남은 순서는 다음과 같다. 아래 과거 검사 개수·safe restore는 당시 시험 범위이며 최신 앱 상태는 현재 인수인계를 따른다.

```text
STM32 PWM/DIR safe output 구현 완료
-> MCU 핀 단독 static/DMM PASS
-> MDD10A powered-no-motor static/LED PASS
-> encoder loaded-voltage safety CONDITIONAL PASS
-> TIM3 PB4/PB5 TI12 x4 motor-power-off count/sign PASS
-> TIM5 PA0/PA1 및 dual independent motor-power-off count/sign PASS
-> 16/32-bit modular delta, wrap-safe accumulation과 counts/s bench PASS
-> active timeout/DISARM powered/no-motor LED functional PASS, hook `0U` 복구 PASS
-> production TEL -> ESP32 dual CPS independent CW/CCW PASS
-> 방향별 50회전 1560 counts/output-rev + wrap/mRPM self-test·dynamic formula PASS
-> 7/30 당시 A=right/TIM5, B=left/TIM3 sign PASS; 9/26 현재 A=left/TIM3, B=right/TIM5로 정정하고 손회전 회귀 PASS (report 29)
-> software fault output-zero/latch와 final button-test `0U` 회귀 PASS
-> historical 20.1005 kHz 시험 뒤 vendor 상한 margin을 반영해 final perfboard CH1/CH2 19.049/19.058 kHz, 약 10%, direction 전후 약 2 ms zero PASS
-> active DISARM 23.50 us, timeout scoped baseline, software-fault next-pulse/latch와 external-reset 10 kΩ pull-down MCU-pin PASS
-> 모든 controlled hook `0U`, contract 15/15, final safe UART post-READY TEL 155/155 over 15.4 s PASS; exact board-artifact/setup provenance pending
-> RevB/permanent 10 kΩ pull-down continuity + board power/back-power PASS
-> final perfboard MDD10A-input 19 kHz active DIR/PWM 6-step + restored all-LOW PASS
-> conditioned physical E-stop T004 PASS / 전체 T005A PARTIAL
-> 단일 모터 방향·A DISARM/S0·A/B 각각10%/3초 관측 PASS (reports31/32)
-> 전류/열·반복/부하·powered encoder noise·rail/기계 정지 수용 조건 미완료
-> 기구 통합·left/right 동시 구동·지상 주행 미실행
```
