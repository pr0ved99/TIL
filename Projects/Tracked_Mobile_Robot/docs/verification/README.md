# Verification Documentation

**1/3 마감**　[검증 73 · ROOM-02 정지 센서 통합, PC 목표 접근 비교와 USB 수리 후 전진](73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)　정지 회신과 제어권 반납을 확인했다. 독립 위치 기준으로 측정한 정지 거리는 없다.

**1/2 마감**　[검증 72 · 수동 주행 10~17차와 Nav2 60 cm 모의 주행](72_DV1_Manual_and_Nav2_2027-01-02_ko.md)　마지막 STM32 변경은 Run까지 완료했고 변경 뒤 실물 구동은 미검증이다.

**12/31 · [검증 71 · DV1 인계와 단독 우회전](71_DV1_ROS2_Turn_2026-12-31_ko.md)**　ROS 2 좌우 0 인계와 반납, 별도 단독 우회전과 정지를 확인했다. 4차의 PC 수신은 LINK_OK 전에 끝났다. 단독 5차에서는 PC가 시간 종료·정지·정상 반납을 확인했다. 마지막 SET이 거절된 경우의 반납은 모의 검증까지다. [6차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_06/README.md)와 [7차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_07/README.md)는 feedback·FAULT 정지였다. 7차는 해제 입력보다 먼저 출력이 꺼졌다. [8차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_08/README.md)는 버튼 해제 후 LINK_OK·STOPPED·RELEASE와 재출발 없음을 확인했다.

**12/31 · [9차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md) 제어 소켓 유실**　ROS 2 제어 연결 종료 후 STM32가 cancel로 출력을 껐다. 독립 기록과 실제 관찰에서 정지와 재출발 없음을 확인했다. 재접속 뒤 이전 명령 거부는 PC 모의 검사까지다.

**12/30 · [검증 70 · TRK183과 DV1](70_TRK183_and_DV1_2026-12-30_ko.md)**　PI 우회전과 직진의 시간 종료를 확인했다. 범용 명령의 목표 337쌍과 DV1 송신 4종은 PC 검사까지다. 다음은 수신 형식과 CRC다.

**12/29 · [검증 69](69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[카펫 16회와 전류·엔코더](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md) · [설치 후 상태 226건](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/README.md). 이전 무선판에서 정지 표본을 대조했고 새 속도 목표판은 정지 상태까지 확인했다.

**12/28 · [검증 68](68_RevA3_ADC_C88_2026-12-28_ko.md)**　RevA.3 1호의 전압·전류·온도 근거와 남은 검증을 정리했다. [C-78 실측](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html) · [C-85 구동 기록](../../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/review.html) · [C-88 PC 대조표](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/cases.csv).

## 12/27 · [검증 67](67_RevA3_C69_2026-12-27_ko.md) · RevA.3 1호의 공중 단측 전진·정지

[엔코더 교차 확인](../../assets/logs/pcb_design/2026-12-22_first_board/button_current_c59/README.md) · [교환 후 왼쪽](../../assets/logs/pcb_design/2026-12-22_first_board/air_after_c60/README.md) · [C-66 미기동 재현](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c66/README.md) · [C-67 설치](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c67/README.md) · [C-68 오른쪽](../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c68/README.md) · [C-69 왼쪽](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c69/README.md)

[검증 66 · 모터 B+ 복원](66_RevA3_C50_2026-12-26_ko.md) · [C-51 무입력 정지](../../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/README.md) · [C-52 구동 전 차단](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/README.md)

## 12/26 · C-49c 모터 전원 분리 실측

[원본과 판정](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/README.md) · [구간별 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/monitor.html). K1 전환과 S0 재잠금 표시, 무선택 시 준비 버튼 비활성 및 양쪽 저전압 복귀를 확인했다. 실부하와 정지 거리는 미검증이다.

## 12/24 · 검증 61~65 · 센서와 시험 조건

[61 동시 기록](61_Sensor_Drive_C38_2026-12-24_ko.md) · [62 공중 시험 조건](62_Air_Sensor_C40_2026-12-24_ko.md) · [63 조작권](63_Air_Owner_C42_2026-12-24_ko.md) · [64 정지 회신](64_Air_Link_C43_2026-12-24_ko.md) · [65 1호 실측과 PC 판정](65_RevA3_C49_2026-12-24_ko.md)

12/24 당시 C-49b까지 실측했고 C-49c는 PC에서만 검사했다.

## 12/23 · 검증 60 · RevA.3 1호와 외부 직류 부하

[확인한 범위](60_RevA3_Board1_C31_2026-12-23_ko.md) · [1호 시험표](51_RevA3_First_Board_Inspection_ko.md) · [무전류 기준](../../assets/logs/pcb_design/2026-12-22_first_board/current_c30/README.md) · [직류 부하 전환](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md). 전압 경로와 전류 부호를 확인했다. 전체 정확도·모터 부하·온도 입력 판정은 남았다.

## 12/21 · 검증 59 · 공중 좌회전의 출발과 속도 유지

지면 직진 영상과 공중 좌회전 10건을 구분했다. 좌회전은 첫 보정 시점의 차이가 최대 17카운트였고 이후 오른쪽이 평균 31.4카운트 더 돌았다.

[검증 59](59_Pivot_PI_2026-12-21_ko.md) · [실측 10건](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · [직진 영상 분석](../../assets/logs/sensor_design/2026-12-21_sensor_link_143/README.md)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [실측 그래프 PDF](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf) · [일자별 계획](../../docs/plans/2026-11-27_TMR_Daily_Plan_ko.md) · [간트 차트](../../docs/plans/2026-11-27_TMR_Project_Gantt_ko.md)

104회차 펌웨어를 두 보드에 적용했다. 105회차 공중 전진 5초에서 좌 500·우 320 CPS로 목표를 나눴고 감속 후 2.5초 평균은 좌 500.8·우 318.4 CPS였다. 지면 정지 거리와 실물 Nav2 도착은 미확인이다.

12/18~19 예정 작업은 비우고 20일 일요일 휴식도 유지한다. 21일에 ROOM-02 후반 저속 요청 8건과 PCB 1호 검수부터 재개한다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[두 보드 변경점](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 검증 56 · 공중 감속과 첫 회전 판정

공중에서 한쪽씩 감속한 8회에서 마지막으로 1초간 회전을 유지한 듀티는 좌·우 순으로 전진 4.7%·5.3%, 후진 4.8%·5.4%였다. 정지 후 재출발은 전진 5.6%·6.1%, 후진 4.9%·6.1%까지 확인했다. 한 조건당 한 번씩 공중에서 측정했다. 지상 최저 속도·PID·Nav2 설정은 미확정이다.

[실측 비교 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 검증 55 · 좌우 저속 비교

65‰에서 시작한 단계별 재출발은 전진 좌 59·우 60‰, 후진 좌 56·우 60‰까지 확인했다. 연속 감속은 전진 좌 50·우 53‰, 후진 좌 55·우 53‰까지 1초를 채웠다. 오른쪽 전진 100‰부터 단계별 재출발은 미측정이다. 지상 구동 수용은 보류한다.

[검증 55](55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/15 마감**　AMCL 실물 추적, ROOM-02, PC 취소·저속 검사와 사용자 빌드를 구분했다. 실물 저속 성능과 정지 거리는 미확인이다.

[21~35회차 결과와 한계](54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [PCB 수령·검수](51_RevA3_First_Board_Inspection_ko.md) · [일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

### 회차별 기록

**12/15 새벽 · [SENSOR-LINK-35](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)**　[ESP32 저속 시험 화면](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [교체 코드](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt)　PC에서 정상 24개 조합과 중단·오류 45개를 확인했다. 사용자가 PAGE를 반영했고 저장본 PC 검사를 통과했다. ESP-IDF 빌드 성공, 앱 파티션 12% 여유. 플래시와 실물 시험은 남았다.

**12/15 새벽 · [SENSOR-LINK-34](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md)**　[모의 화면](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.png)　정지 출발·출력 하향의 정상 24개 조합과 예외 29개를 PC에서 검증했다. 이 모형을 바탕으로 35회차 조종 화면을 설계했다.

**12/14 밤 · [SENSOR-LINK-33](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)**　[출발과 회전 유지 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png)　5%에서 정지 후 출발한 근거가 부족하다. 기존 직진 입력의 좌우 출력을 양방향 100단계씩 계산했다. 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-32](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)**　[궤도와 차체 속도 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/compare.html)　전진 100 mm/s 요청에서 엔코더 81.5, LiDAR 80.9 mm/s가 중앙값이었다. 회전 중 밀림과 안쪽 궤도 카운트 정체를 구분했다. PC 후보의 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-31](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)**　[Nav2 입력과 PWM 방향 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/compare.html)　PC에서 7회 주행의 이동 입력 844개를 530개 CMD로 변환하고 취소·갱신 중단·재연결을 모사했다. 일부 조합에서 궤도 목표와 PWM 부호가 반대여서 PC 후보에서 차단했다. 실물 전송은 보류한다.

**12/14 밤 · [SENSOR-LINK-30](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)**　[취소 전후 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/compare.html)　가상 주행 6회 중 2회에서 취소 후 전진 값이 다시 나왔다. 최종 출력을 먼저 닫아 Gazebo 쪽에서 받은 취소 후 명령 549개 모두 0을 확인했다.

**12/14 밤 · [ROOM-02 비교 화면](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/compare.html)**　[밀림 보정 후보](../../assets/logs/sensor_design/2026-12-14_room_02_slip/README.md)로 회전 구간 SLAM과 AMCL 간 최대 차이가 18.63 → 2.80 cm로 줄었다. [29회차 Nav2 가상 주행](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)은 별도로 3회 도착, 평균 오차 2.85 cm였다. 취소 직후 전진 명령 1건이 더 관측됐다. 실물 적용은 보류한다.

**12/14**　[53 · 무선 주행 지도와 408.83 ms 공백](53_Room_Map_and_WiFi_2026-12-14_ko.md) · [그림 2쪽](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/TMR_WiFi_AMCL_ko.pdf)

[ROOM-02 재매핑과 통신 분석](../../assets/logs/sensor_design/2026-12-14_room_02/README.md)　사용자가 거울과 가림막 위치를 표시했다. 주행 중 414 ms 수신 공백을 두 경로로 보완했다. [새 지도 AMCL 재생](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)에서 회전 중 밀림을 확인했다. [Space 해제 경로](../../assets/logs/sensor_design/2026-12-14_space/README.md)를 PC에서 검증했다. 사용자 설명에 따라 Space 재시험을 생략한다.

### 이전 기록

**[52 · 무선 센서와 부분 지도](52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md)**　USB와 Wi-Fi의 정지 자이로 352개가 일치했다. 시간 처리, 동시 무선 주행과 방 전체 지도는 남았다.

**12/12 실물 센서 검증.** 유선·무선 100프레임 비교, 실시간 정면 거리 및 왼쪽 표적의 별도 282스캔을 기록했다. 로봇의 지도상 자세와 실차 자율주행은 후속 항목이다. [12/12 기록](../progress/2026-12-12_progress.md)

**12/09 · RevA.3 입고 준비.** [빈 기판 검수와 1호 조립 후 첫 측정 기록지](51_RevA3_First_Board_Inspection_ko.md)를 작성했다. 결과는 수령·시험 시 기입한다.

**12/08 주문 완료.** JLCPCB 미실장 PCB 5장 주문을 확인했다. 제조 전 147홀 대조와 조립 후 ADC·보호·CAN 실측은 다른 단계다. 기존 NUCLEO에서는 60.2초 연속 수집과 중단·복구를 확인했다. [12/08 발주 기록](../progress/2026-12-08_progress.md)

[실물·시뮬레이션 시험 보고서 위치](../../06_Test_Report/README.md)

**12/02 · RevA.3 제작 전 검사.** ERC·DRC·미배선·회로도 대조 오류는 각 0건이고 Gerber·드릴에서 외곽과 147개 홀을 대조했다. 제작업체 미리보기와 조립 후 ADC·보호·CAN 동작 확인이 남았다. [발주 준비 마감](../progress/2026-12-02_progress.md)

**11/27 · 실물 계측과 시뮬레이션.** TMR이 Gazebo에서 벽 뒤 목표 P05에 도착했다. Nav2는 4.30 cm, A* 경로·AMCL 위치 보정·PPO 속도 제어는 두 번 실행해 8.49 cm와 8.10 cm 오차였다. 세 회차 모두 장애물 접촉 0회와 2초 이상 정지를 확인했다. 기본 주행은 Nav2다. 노트북에서는 ELEC-01 보호 회로를 검토한다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 12/08에 상태 B의 60.2초 연속 수신과 TIM2 중단·복구를 확인했다. [측정 기록](../progress/2026-12-08_progress.md) [7채널 벤치 실측](50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [결과·실패 회차·재현 명령](48_Simulation_Gate02_2026-11-24_ko.md) · [GATE-01 검증](47_Simulation_Gate01_2026-11-24_ko.md)

**MVP 증거 대조 · 2026-11-20:** [통합 결과46](46_MVP_Nonphysical_Closeout_2026-11-20_ko.md)에 부품/선재 식별, 퓨즈·코일·옵토 계산, 저장 ERC와 기존 시험 근거 대조를 완료했다. 현재 소스27개에 대한 검사 입력29건의 해시가 이전 검사와 일치한다. 상위9 PASS·4 PARTIAL, T004/T005A 정상 기능 PASS 유지. 남은 것은R1 전체 보호협조 수용,R2 clamp stress 근거,R3 T002/T003 기록 수용,R4 엔코더 전기적·실제 정지 증거다. 자료 부족을 시험 미수행으로 바꾸거나 같은 부품/정상 동작을 재확인하지 않는다. 사용자 결정대로 기존 선행을 모두 닫은 뒤 촬영한다. 배선 길이/길이 기반 전압강하 검토는 제외했고, 후속 열·전류·T006을 새 필수로 복원하지 않는다.

**이전 구성 정정 — 2026-11-19:** **+버스바→K1 30번은12AWG, K1 87번→MDD10A B+도 중간 접속 없는12AWG**로 사용자 확인됐다. 새 배선 변경이 아니다.280756-4 지정 도체 범위12–10AWG에 포함되므로14AWG 불일치 지적과 이에 따른 선재/단자/압착기 추가 구매·교체 요구를 철회한다. 기존 손당김 미분리 보고는 보존하고 반복하지 않는다. [최종 정정 §9.9](../plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md). 상위9 PASS·4 PARTIAL, T005A PARTIAL/T007 BLOCKED 유지. 다음은 기존 전원 차단·실제 정지 수용 검토다.

최신 관측 대조: **2026-11-12**. 10/23 지상1m 실제/추정 거리·오차 기록, 10/24 149초 통합 시연, 11/5 짧은 공중 외부 전류·온도 표시 관측과 종료 전원 분리 보고를 반영한다. [검증 매트릭스](05_Final_MVP_Requirements_and_Verification_Matrix_ko.md) · [최근 외부 관측](../../assets/logs/mvp_measurements/2026-11-05_external_current_temperature_air_run01/README.md). 정밀도·장시간 열적 수용·전체 MUST 인수 완료는 아니다.

이전 비구동 Wi-Fi는 report37/38, 단일 모터는 report32의 해당 조건을 따른다. 현재 코드·PC 검사와 재개점은 [검사 안내](../../03_Firmware/tests/README.md)와 [인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)를 사용한다.
원본 로그·화면·빌드/플래시 식별값·관측 조건은 [증거 보존 절차](EVIDENCE_CAPTURE_GUIDE_ko.md)로 기록한다.

이 폴더는 Tracked Mobile Robot 프로젝트의 요구사항, 검증 항목, 테스트 증거를 연결해 두는 곳이다.

목표는 개인 프로젝트 규모에 맞는 경량 V-model을 적용하는 것이다. 즉, 큰 조직의 절차 문서를 흉내 내는 것이 아니라 다음 흐름을 작게라도 남긴다.

```text
Engineering Basis
-> 요구사항
-> 구현 대상
-> 검증 방법
-> 실제 증거
-> 결과와 다음 조치
```

계획·설계·구현·검증에 사용한 Basis ID, 적용 수준과 인증 주장 경계는 [`../portfolio/03_Engineering_Basis_and_Standards_Traceability_ko.md`](../portfolio/03_Engineering_Basis_and_Standards_Traceability_ko.md)를 정본으로 사용한다.

## Current Verification Scope

**2026-10-17 마감:** UR-02 부분 명령 복구와 AC-S 선택 zero-only 실물시험·PWM/PC7 관측을 [보고서37](37_Zero_Only_ACS_Bench_Closeout_2026-10-17_ko.md)에 통합했다. 다음은 별도 통합 Gate의 선행 조건 검토다. 아래 날짜별 현재/미연결 표현은 당시 이력이다.

**2026-10-11:** ARM/CMD parser·ticket·owner 실제 저장본 PC15/12/9 PASS. owner 포함 ESP 전체 빌드 성공은 사용자 확인이다.
기초 모듈은 main·큐/UART·브라우저에 미연결이며 새 플래시/보드 실행은 미확인이다. AC-H 전체·AC-B/S와 nonzero 구동 증거로 확대하지 않는다.

**2026-10-10:** W5 비구동 범위 마감. 각 USB·LiPo 미연결, 현재 WS 상태100ms/TEL100ms/stale500ms. 마지막 재접속 후 수동 PING1 OK·READY/fresh·출력0·drop/err0, 두 USB 분리 완료 사용자 확인. 실제 늦은 UART 주입·태스크 경합·구동 안전·전체 MVP로 확대하지 않는다.

**2026-10-08:** W4 읽기 전용 상태 전달 완료. 두 보드 USB·LiPo 미연결, STM TEL100ms·WS1000ms·TEL stale500ms.
READY/FAILED는 이번 ESP 부팅의 응답 확인 이력이며 현재 TEL freshness·구동 허가와 별개다.
마지막 실행은 READY·fresh·FAULT/ESTOP_ACTIVE·출력0·drop0·err1이다. 리셋 순간 err 증가의 완전한 전기 원인은 미확정이다.
아래 날짜별 `현재/다음/hook` 문구는 해당 시점의 이력이며 현재 Wi-Fi 앱 이미지로 해석하지 않는다.


**2026-09-29 당시:** [report31](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)에 단일 모터 구동·교차시험·오른쪽 DIR 보정과 원본12개를 보존했다.
B/M2 보정 후 양방향10%/300ms 실제 회전·CPS 부호·timeout 후0 복귀 PASS. A/M1 양수의 실제 전진 방향, 부하/주행과 전체T005A는 남아 있다.
현재 ESP는 M2 역방향 시험1U이며 safe/default 이미지 복구 상태가 아니다. 아래 날짜별 범위는 당시 이력이다.

**2026-09-27 당시 마감:** [report 30](30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)에 실제 엔코더 LOW/HIGH·정지·warm reset와 전력단·배터리 관측을 보존했다.
M1 수동 시험 코드는 사용자 입력 중이며 새 빌드·플래시·HELP·구동 검증은 하지 않았다.

**2026-09-26 검사 / 9/27 정리:** [report 29](29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md).
A=왼쪽/M1/JENC_1/TIM3/left, B=오른쪽/M2/JENC_2/TIM5/right로 현재 기준을 정정했다.
A 동력선은 M1에 연결했고 B 동력선은 분리 유지다. 커넥터 교환 후 독립 손회전·전진 양수/후진 음수·정지 0 사용자 보고 PASS.
새 원본 로그·정량 CPS 값은 없으며 실제 전동 구동과 powered-noise는 미검증이다.

**2026-09-23 이전 체크포인트:** [report 28](28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md)의
엔코더 영구 조정부 납땜·저항·전원 검사 사용자 보고 PASS, JENC_1/2 +5.05V.
당시 보류한 실제 엔코더 연결·LOW/HIGH·수동 회전은 이후 대화에서 사용자 보고 PASS로 확인했고, 최종 좌우 정정은 report 29를 따른다.
[report 27](27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md)에
MDD 전력단 연결 후 T005A 6캡처와 all-hooks-0U 복구를 보존했다. T005A 전체는 PARTIAL이다.

**2026-09-22 이전 완료:** T-ESTOP-004 conditioned S0-B/PC7 firmware/PWM/latch/reset/wire-open과
all-hooks-0U safe restore PASS. run06 PC7→PWM last-fall 357.25 µs, run07 25 s PWM HIGH0,
정적 검사 **30/30 PASS**. [report 26](26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)과 원본 증거를 기준으로 한다.
K1/MDD10A direct rail의 수용 기준 및 실제 모터 gate는 미완료다. 아래 8월~9/8 수치는 해당 시점의 이력이다.


현재 검증 범위는 기존 UART·모터 분리 제어 신호 시험에서 섀시 분리 단일 모터의 짧은 구동까지 확장됐다.
각 시험의 조건과 미완료 항목은 reports31/32와 아래 날짜별 보고서를 따른다. 현재 W5 경로와 초기 직접-PC 시험 경로를 구분한다.

```text
현재 Wi-Fi zero-only 경로
브라우저 WebSocket <-> ESP32 esp32_wifi_link
<-> ESP UART1 GPIO17/GPIO18 <-> STM USART1 PA10/PA9
<-> PING/PONG/ARM/zero-CMD/DISARM/ACK/ERR/TEL

초기 UART MVP의 직접-PC 시험 경로 (과거 ingress)
PC Web Serial Dashboard
<-> ST-LINK Virtual COM Port
<-> STM32 USART2
<-> UART MVP parser / safety state machine

별도 esp32_uart_bridge의 시험/콘솔 경로
ESP32 USB Monitor
<-> ESP32-S3 UART1 GPIO17/GPIO18
<-> STM32 USART1 PA10/PA9
<-> PING/PONG/ARM/CMD/DISARM/ACK/ERR/TEL
```

현재 production 명령 진입점은 ESP32이며 STM USART2는 bench logger다. Wi-Fi ARM/zero-CMD 실행은 연결됐지만 nonzero 구동 수용은 별도다.

ESP32 bridge는 2026-07-20 release baseline에서 loopback, `PING/PONG`, structured `TEL` parsing과
scripted safety sequence를 PASS했고, 2026-08-03~12에는 response-gated Gate A/B와
`T-BRIDGE-007/008` required runtime을 닫았다. P-02C-2 historical checkpoint는 `25/25`, P-03
checkpoint는 `26/26`이며 2026-08-28 current-default 300 ms와 canonical 500 ms timeout/recovery
target UART/PWM 및 hook-0 restore를 PASS했다.

2026-08-29 P-04A에서 TEL의 `left_pwm/right_pwm`를 software-cached signed applied output과
연결했고 P-04B에서 `reason/command_age_ms` actual source와 ESP32 parser/log를 추가했다. 당시
P-04B checkpoint는 **28/28 PASS**였다. 2026-08-30 default-`0U` reset closeout harness 계약을
추가한 당시 suite는 firmware `25/25` + mapper `2/2` + UART `2/2`, 합계 **29/29 PASS**였다. Positive symmetric
`50/50`, timeout/ARM-only/DISARM zero, no-CMD sentinel, accepted-CMD-only age reset과 direct-PC7
`ESTOP_ACTIVE -> ESTOP_LATCHED` target subset과 hook-0 isolated STM32/ESP32 build, current default-off
reset-harness ESP32 isolated build를 PASS했다. P-04B active reset `ERR`, released reset
`ACK` + `DISARMED/ESTOP_RESET/PWM 0/0` + `VECTOR DONE`와 target flash/runtime restore, measured physical PWM, exact
artifact/setup provenance가 남아 current bridge release 전체 판정은 `PARTIAL`이다.

2026-09-08 현재 검증된 추가 범위:

- MDD10A powered/no-motor routing, direction, timeout/DISARM와 software fault shutdown
- STM32 pin-only PWM frequency/duty, direction-change pre/post zero와 active DISARM 23.50 us first baseline
- Command-timeout shutdown scoped baseline과 software-fault next-pulse suppression/no-reactivation latch
- External reset 첫 FAIL에서 도출한 DIR/PWM별 `10 kΩ` pull-down과 5 s/20 M samples all-LOW 재시험 PASS
- Dual encoder conditioned input, TIM3/TIM5 count, CPS/mRPM와 vehicle-frame sign
- Fused/switched LiPo input과 XL4015 bench load
- Permanent perfboard 5-Net, nominal 19 kHz/10% active 6-step와 final hook-`0U` 5초 all-LOW
- Motor/LiPo/K1-disconnected direct-PC7 E-stop latch/reset runtime과 F1/K2/resistor unpowered subset
- K1 exact parts/`89.5 ohm`/de-energized NO/coil-contact gross-short, S0 2NC/latch, S2 momentary-NO,
  VO617A-3 diode/input-output gross-short, P6KE x3 identity/gross-short와 F2 continuity의 component-level unpowered subset
- RevC E-stop board soldering, 18 AWG 6P harness crimp/retention과 `1–2=S0-A NC`,
  `3–4=S0-B NC`, `5–6=S2 NO`의 operator-reported functional truth table
- K1 18 AWG coil/14 AWG main-terminal prototype assembly, `P6KE16CA` 85–86 clamp와
  `91~92.4 ohm` assembled-coil screen; 14 AWG-terminal release compatibility와 loaded/thermal은 OPEN
- Panasonic TX2 bottom-view/polarized-coil 해석 오류를 수정한 뒤 healthy-S2 조건의 K2 pickup/self-hold,
  K1 enable/87 output, S0 dropout, release-only no restart와 S1 power-cycle no restart의
  motor-disconnected control-relay subset
- P-03 current-default timeout/re-arm target UART sequence, 약 19.06 kHz/5% PWM burst와
  all-hooks-`0U` 10 s four-net all-LOW safe restore
- `REQ-SAFE-004 timeout_ms=500` same-run D4/D5 UART+D0~D3 timeout/rejection/expiry/recovery와
  final no-reactivation; operator dual-reset release의 RST net 자체는 미계측
- P-04A software-cached signed `left_pwm/right_pwm`의 STM TEL -> ESP parser/log 전달,
  positive symmetric `50/50`, timeout/ARM-only/DISARM zero와 hook-0 safe UART restore
- P-04B `reason/command_age_ms`의 STM TEL -> ESP parser/log 전달, 500 ms timeout marker와
  direct-PC7 active/latch subset; default-`0U` reset closeout harness source/static `29/29`과 current
  ESP32 isolated build. Reset runtime과 target flash/runtime은 제외
- 2026-09-05 조립·측정 결과는 operator-reported/session-attached evidence다. MDD10A `B+`가
  분리됐으므로 conditioned PC7, direct downstream rail, active PWM와 full `T-ESTOP-005A`는 미통과
- 2026-09-08 S0-A/S0-B 실제 한 가닥 단선·독립성·복구 기능 subset PASS
- XL4015 #1의 별도 26 AWG dual-2P에서 NUCLEO/ESP32 단독·동시 공급과 power-off 0 V PASS;
  combined OUT/NUC E5V/ESP 5V는 `4.95/4.94/4.95 V`
- XL4015 #2 J3 `5.08 V`에서 실제 conditioned `ESTOP_SENSE` released `0.06 V`,
  pressed와 S0-B wire-open `3.27 V` functional subset PASS. LED current, instrument/photo/raw evidence는 OPEN
- 9/8 당시 `T-ESTOP-004`는 미실행이었다. 9/22 실제 conditioned PWM/reset/wire-open과 hook0 복구를 report 26으로 완료했다.

아직 최종 검증에 포함하지 않은 것:

- 실제 DC motor의 부하·반복 기동·장시간 운전 검증(단발 구동 subset은 report31)
- Physical E-stop과 motor-connected stop
- MDD10A power-stage shutdown timing과 actual motor response
- Powered-motor encoder noise와 wheel-speed/odometry
- ROS 2 bridge

Physical E-stop MVP gate는 2026-08-25부터 `T-ESTOP-001~004 + T-ESTOP-005A`로 추적한다.
`005A`는 verified healthy S2/harness의 nominal direct rail-off/no-auto-motion 시험이다.
`FM-ESTOP-014` S2 stuck/6P pair-short single-fault extension은 post-MVP `T-ESTOP-005B`이며,
완료 전에는 single-fault tolerance 또는 산업 안전 적합성을 주장하지 않는다.

따라서 이 검증의 의미는 "로봇 전체가 움직였다"가 아니라, "STM32 하위 제어기가 command/telemetry protocol과 safety gate를 실제 보드에서 수행했다"이다.

## Documents

| Document | Purpose |
| --- | --- |
| [`01_UART_MVP_Requirements_ko.md`](01_UART_MVP_Requirements_ko.md) | UART MVP 요구사항과 acceptance criteria |
| [`02_UART_MVP_Verification_Matrix_ko.md`](02_UART_MVP_Verification_Matrix_ko.md) | 요구사항, 테스트 방법, 증거 파일, 결과 연결 |
| [`03_UART_MVP_Test_Report_2026-07-09_ko.md`](03_UART_MVP_Test_Report_2026-07-09_ko.md) | 2026-07-09 실제 STM32 + Web Serial 검증 리포트 |
| [`04_ESP32_STM32_UART_Bridge_Verification_Plan_ko.md`](04_ESP32_STM32_UART_Bridge_Verification_Plan_ko.md) | ESP32를 command source / telemetry relay로 붙이는 보드 단독 검증 계획 |
| [`05_Final_MVP_Requirements_and_Verification_Matrix_ko.md`](05_Final_MVP_Requirements_and_Verification_Matrix_ko.md) | 전원·기구·모터·엔코더·주행까지 확장한 최종 MVP 요구사항과 V-model 추적 매트릭스 |
| [`06_Physical_EStop_Requirements_and_Verification_Plan_ko.md`](06_Physical_EStop_Requirements_and_Verification_Plan_ko.md) | MCU와 독립적인 motor-energy 차단, fail-safe sense, latch/reset과 단계별 E-stop 검증 계획 |
| [`07_STM32_Motor_Output_Waveform_and_Direction_Timing_Test_Report_2026-08-03_ko.md`](07_STM32_Motor_Output_Waveform_and_Direction_Timing_Test_Report_2026-08-03_ko.md) | Logic analyzer로 확인한 boot inactive sampled interval, 양 채널 PWM frequency/duty와 direction settle 결과·한계 |
| [`08_ESP32_STM32_UART_Strict_Parser_Normal_Sequence_Test_Report_2026-08-03_ko.md`](08_ESP32_STM32_UART_Strict_Parser_Normal_Sequence_Test_Report_2026-08-03_ko.md) | Current strict parser의 controlled normal sequence PASS 결과와 startup/malformed 잔여 release gate |
| [`09_ESP32_STM32_UART_Response_Gated_Startup_Test_Report_2026-08-03_ko.md`](09_ESP32_STM32_UART_Response_Gated_Startup_Test_Report_2026-08-03_ko.md) | Gate A exact startup, Gate B bounded loss/stale response/reset recovery 결과와 evidence 한계 |
| [`10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md`](10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md) | DISARM UART RX frame end부터 PB6/PB7 last-active-edge까지 23.50 us MCU-pin baseline |
| [`11_ESP32_Duplicate_Required_Seq_ACK_Recovery_Test_Report_2026-08-06_ko.md`](11_ESP32_Duplicate_Required_Seq_ACK_Recovery_Test_Report_2026-08-06_ko.md) | T-BRIDGE-008A duplicate required `seq` ACK rejection, same-seq retry, exact-response recovery와 safe restore evidence |
| [`12_ESP32_Trailing_Comma_ACK_Recovery_Test_Report_2026-08-07_ko.md`](12_ESP32_Trailing_Comma_ACK_Recovery_Test_Report_2026-08-07_ko.md) | T-BRIDGE-008A trailing-comma ACK rejection/recovery, safe restore, full-build 0/0와 artifact hash reproduction evidence |
| [`13_ESP32_Required_Seq_Uint32_Overflow_ACK_Recovery_Test_Report_2026-08-07_ko.md`](13_ESP32_Required_Seq_Uint32_Overflow_ACK_Recovery_Test_Report_2026-08-07_ko.md) | T-BRIDGE-008A required-`seq` uint32-overflow ACK rejection/recovery와 current safe restore evidence |
| [`14_ESP32_Partial_Frame_Name_ACK_Recovery_Test_Report_2026-08-11_ko.md`](14_ESP32_Partial_Frame_Name_ACK_Recovery_Test_Report_2026-08-11_ko.md) | T-BRIDGE-008A partial-frame-name ACK rejection, 500 ms same-seq retry, exact-response recovery와 safe full-build/flash/runtime closeout evidence |
| [`15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md`](15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md) | T-BRIDGE-008A embedded-CR/control-byte/overlong response, T-BRIDGE-008B malformed-command 8-vector와 final all-hooks-`0U` safe runtime report |
| [`16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md`](16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md) | Command-timeout/fault shutdown, reset first FAIL, external `10 kΩ` pull-down 개선 PASS와 final safe restore report |
| [`17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md`](17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md) | Permanent perfboard를 통과한 nominal 19 kHz/10% 양 채널 6-step, DIR 전후 zero margin과 hook-0 5초 all-LOW report |
| [`18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md`](18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md) | Motor-disconnected PC7 direct latch/reset runtime과 F1/K2/저항 무전원 precheck; VO617/S0/K1 rail 및 전체 E-stop PASS는 미포함 |
| [`19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md`](19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md) | K1/S0/S2/VO617A-3/P6KE/F2 무전원 incoming screen과 loose 6P connector/tooling 상태; powered integration/rail-off PASS는 미포함 |
| [`20_P03_Command_Timeout_Disarmed_Rearm_Target_Runtime_Test_Report_2026-08-28_ko.md`](20_P03_Command_Timeout_Disarmed_Rearm_Target_Runtime_Test_Report_2026-08-28_ko.md) | Current-default 300 ms timeout-to-DISARMED/CMD-only reject/new ARM+CMD recovery, actual control-net burst와 all-hooks-`0U` safe restore evidence |
| [`21_REQ_SAFE_004_500ms_Command_Timeout_and_Recovery_Target_Runtime_Test_Report_2026-08-28_ko.md`](21_REQ_SAFE_004_500ms_Command_Timeout_and_Recovery_Target_Runtime_Test_Report_2026-08-28_ko.md) | Canonical 500 ms same-run UART/PWM timeout/reject/expiry/recovery, final safe tail와 post-run restore boundary |
| [`22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md`](22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md) | Software-cached signed applied PWM의 STM TEL/ESP parser 연결, positive symmetric/zero-state target runtime와 hook-0 safe restore boundary |
| [`23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md`](23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md) | Stop reason/accepted-CMD age의 STM TEL/ESP parser 연결, timeout와 direct-PC7 active/latch subset, hook-0 isolated build 및 남은 reset/target reflash-runtime boundary |
| [`24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md`](24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md) | RevC/6P/K1 조립, S0-A/S0-B/S2 truth table, K2 polarity correction과 motor-disconnected K2/K1 control-path subset; conditioned PC7/direct MDD rail/full E-stop PASS는 미포함 |
| [`25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md`](25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md) | XL4015 #1 dual-board logic power, #2 AUX path, S0-A/S0-B wire-open independence와 conditioned sense LOW/HIGH/open functional subsets; firmware/PWM/direct rail 미포함 |
| [26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md](26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md) | 9/22 T004 conditioned PWM/latch/reset/wire-open, 357.25 µs와 hook0 최종 복구 PASS; 전력단/실모터 미포함 |
| [T005A 전력단 시험과 복구](27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md) | MDD B+ 연결 후 직접 전압·6캡처·복구 기록; 전체 판정 PARTIAL |
| [엔코더 조정부 납땜·전기 검사](28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md) | 저항·연결·JENC +5.05V PASS; 실제 엔코더 후속 결과는 reports 29/30 |
| [차량 좌우 정정·손회전 확인](29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md) | 현재 A=left/M1/TIM3, B=right/M2/TIM5; 교환 후 사용자 보고 PASS |
| [실제 엔코더·전력단 검사 마감](30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md) | warm reset169TEL, 전압·배터리·S1 CPS 관측과 M1 코드 입력 WIP |
| [단일 모터 구동·교차시험·DIR 보정](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md) | A/M1 회전, B/M2 양방향 확인, 현재 시험 이미지와 미확정 오류 증가 |
| [단일 모터 3초·DISARM·S0·원시 엔코더](32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md) | A 실제 전진·A/B 각각10%/3초·1432/1384 ticks 대조. 전류/열·주행 미완료 |
| [W4 실제 UART·WebSocket·부팅 결과](33_W4_STM_UART_WebSocket_and_Startup_Status_2026-10-08_ko.md) | 읽기 전용 PASS, TEL stale/복구·재접속·ACK/PONG 누락 제한 실패·READY/FAILED 분리. err 진단의 한계와 W5 재개점 |

## Evidence Files

주요 증거 파일:

| Evidence | Path |
| --- | --- |
| Web Serial screenshots | [`../../assets/screenshots/uart_mvp`](../../assets/screenshots/uart_mvp) |
| UART validation CSV | [`../../04_PC_Serial_Control/logs/2026-07-09_uart_mvp_validation_session.csv`](../../04_PC_Serial_Control/logs/2026-07-09_uart_mvp_validation_session.csv) |
| ESP32-STM32 UART bridge screenshots | [`../../assets/screenshots/esp32_uart_bridge`](../../assets/screenshots/esp32_uart_bridge) |
| ESP32-STM32 UART bridge raw logs | [`../../assets/logs/esp32_uart_bridge`](../../assets/logs/esp32_uart_bridge) |
| Firmware build/flash evidence | [`../../assets/logs/firmware_build`](../../assets/logs/firmware_build) |
| Encoder calibration, CPS/mRPM and vehicle-sign evidence | [`../../assets/logs/encoder`](../../assets/logs/encoder) |
| Motor-output fault evidence | [`../../assets/logs/motor_output`](../../assets/logs/motor_output) |
| Logic-analyzer raw/session captures | [`../../assets/captures/logic_analyzer`](../../assets/captures/logic_analyzer) |
| Logic-analyzer measurement screenshots | [`../../assets/screenshots/logic_analyzer`](../../assets/screenshots/logic_analyzer) |

## Result Summary

2026-09-05 기준 누적 하드웨어/firmware subtest:

- 7월 당시 A=right/TIM5, B=left/TIM3 encoder-side sign subtest PASS. 현재는 report 29의 A=left/TIM3, B=right/TIM5 정정과 교환 후 손회전 PASS를 적용한다.
- 방향별 50회전 `1560 counts/output rev`, CPS-to-mRPM self-test와 dynamic calculation PASS
- Motor-disconnected software fault injection 뒤 MDD10A all-off, `PB6/PB7/PC8/PC9=0 V`와 reset 전 latch PASS
- Button output/fault test macro를 모두 `0U`로 복구한 뒤 B1 no-output regression PASS
- D0=DIR1, D1=PWM1, D2=DIR2, D3=PWM2 실제 mapping에서 양 PWM 20.1005 kHz, high 5.00 us, 약 10.05% PASS
- Direction-change PWM-zero interval은 CH1 pre/post 1.994/2.03875 ms, CH2 pre/post 1.54725/~2.040 ms로 모두 최소 1 ms PASS
- Current strict parser의 controlled normal sequence는 startup `PING/PONG`, `NOT_ARMED`, ARM/CMD ACK, timeout-zero, `OUT_OF_RANGE`, final DISARMED까지 PASS
- Response-gated `DISARM/ACK -> PING/PONG` Gate A actual runtime behavior PASS
- DISARM ACK/PONG 누락의 최대 3회 bounded failure, stale ACK/PONG seq rejection과 controlled reset recovery PASS
- T-BRIDGE-007 required UART runtime behavior PASS: matching seq `type=ARM` ACK를 무시하고
  500 ms 뒤 같은 DISARM seq를 재시도해 exact ACK/PONG에서만 READY
- Gate C ESP response parser required runtime vectors PASS: 기존 4개 vector와 embedded CR, control byte `0x01`, overlong line을 거부하고 same-seq retry 뒤 exact response에서만 recovery
- T-BRIDGE-008B PASS: STM32 malformed/unknown command 8개 fail-closed 거부, TEL 200/200 safe와 final matching PING/PONG recovery
- READY 이후 controlled normal sequence와 active DISARM PASS
- Current safe source는 모든 controlled hook `0U`; contract `15/15`, protocol source 재컴파일과 ELF relink `0 errors / 0 warnings`, controlled string 부재와 session-observed safe reflash verify PASS
- Post-motor-output-safety final safe board behavior PASS: retry/test/parser error 0, READY 후 15.4 s, post-READY TEL 155/155 DISARMED/zero/error 0, ARM/CMD 0
- UART log와 ELF의 exact linkage 및 physical no-power setup provenance는 pending
- Active DISARM UART-to-PWM MCU-pin baseline 23.50 us PASS; timeout scoped baseline, fault next-pulse suppression/latch와 reset-marker `10 kΩ` pull-down 재시험도 PASS. MDD10A power stage, physical E-stop과 motor-connected stop은 계속 `PARTIAL/NOT TESTED`
- 2026-08-18 final perfboard MDD10A-input에서 CH1/CH2 `19.049/19.058 kHz`, 약 10% duty, DIR 전후 약 2 ms PWM-zero와 inactive-channel LOW를 PASS했다. Hook 복구 뒤 final 5초 capture도 D0~D3 all-LOW였으며 actual motor는 계속 분리했다.
- MDD10A powered channel 1/2와 실제 좌우 motor 대응은 아직 `PARTIAL`
- 2026-08-28 P-03 target runtime은 current-default 300 ms에서 timeout 뒤 `DISARMED/zero`,
  CMD-only 거부, ARM-only expiry와 new ARM+CMD recovery를 PASS했다. D1/D3에는 약 19.06 kHz/5%
  burst 2개만 존재했고 D0/D2는 계속 LOW였다. Safe restore 뒤 D0~D3 10 s HIGH/transition 0,
  UART ARM/CMD TX 0을 확인했다. Exact controlled BIN linkage와 actual motor는 미포함이다.
- Canonical 500 ms run03은 같은 D4/D5 UART+D0~D3 timeline에서 first PWM `498.4085 ms`,
  timeout-to-`DISARMED`, CMD-only rejection, ARM-only old-command non-restoration/expiry, fresh
  recovery와 final 약 6.545 s no-edge를 PASS했다. Run04는 source hooks `0U`, host/static `26/26`,
  safe build/flash, script-disabled UART와 D0~D3 10 s all-LOW restore를 PASS했다. ESP-only restart의
  startup partial-frame `BAD_TYPE` 1회 뒤 DISARM/PING gate가 복구했으므로 clean cold-boot proof는 아니다.
- P-04A는 historical host/static `27/27`과 STM32 incremental build 0 errors/0 warnings를 통과했다.
  Target UART run의 active 7 TEL은 `left_pwm=50,right_pwm=50`, 나머지 42 TEL은 `0/0`이었고,
  hook-0 restore의 50개 TEL도 모두 `DISARMED/0/0`이었다. 이 값은 software-cached target이며 same-run
  physical PWM, reverse/asymmetric sign과 actual motor evidence는 아니다.
- P-04B reason/age historical checkpoint는 host/static `28/28`과 controlled STM32 build 0 errors/0 warnings를 통과했다.
  Run02는 no-CMD sentinel, age `485 -> 585` timeout과 fresh-CMD-only reset을, run04는
  `DISARM 6 -> ESTOP_ACTIVE 23 -> ESTOP_LATCHED 26`을 보존했고 모든 FAULT TEL은 PWM `0/0`이었다.
  Active reset reject와 released reset success, hook-0 target reflash/runtime은 아직 open이다. Hook-0 source의
  isolated STM32/ESP32 build와 artifact hash 기록은 PASS했다. 2026-08-30 default-`0U` reset harness를
  더한 current canonical `25 + 2 + 2 = 29/29`과 current ESP32 isolated build도 PASS했지만
  `ERR`/`ACK`/TEL/`VECTOR DONE` target runtime을 대신하지 않는다.
- 2026-09-05에는 RevC board와 6P 18 AWG harness의 조립·functional truth table, K1 prototype
  terminal assembly와 K2 polarity correction 후 healthy-path pickup/self-hold/dropout/no-restart를
  operator-reported 범위에서 통과했다. MDD10A `B+`는 분리됐고 conditioned PC7/PWM/direct downstream
  rail은 관찰하지 않았으므로 full `T-ESTOP-003/004/005A` 또는 Physical E-stop PASS가 아니다.

2026-07-20 기준 ESP32-STM32 board-only UART bridge MVP는 다음 항목을 실제 보드에서 확인했다.

- `CMD before ARM` -> `ERR,code=NOT_ARMED`
- `ARM` -> `ACK,type=ARM`, `TEL,state=ARMED`
- valid `CMD` -> `ACK,type=CMD`, `TEL,vx_mmps=50`
- command timeout 이후 `vx_mmps=0`, `w_mradps=0`
- invalid range command -> `ERR,code=OUT_OF_RANGE`, 이전 `last_seq` 유지
- `DISARM` -> `ACK,type=DISARM`, `TEL,state=DISARMED`
- evidence: [`screenshot`](../../assets/screenshots/esp32_uart_bridge/2026-07-20_esp32_stm32_scripted_safety_sequence_pass.png), [`raw log`](../../assets/logs/esp32_uart_bridge/2026-07-20_scripted_safety_sequence_pass.txt)

2026-08-03 fixed-delay와 response-gated Gate A/B, 2026-08-04 wrong-ACK, 2026-08-06~11 네 개 008A vector의 상세 이력은 report 08~14에 보존했다. 2026-08-12 [embedded-CR](../../assets/logs/esp32_uart_bridge/2026-08-12_response_gated_startup_embedded_cr_ack_rejection_recovery_pass.txt), [control-byte](../../assets/logs/esp32_uart_bridge/2026-08-12_response_gated_startup_control_byte_0x01_ack_rejection_recovery_pass.txt), [overlong-line](../../assets/logs/esp32_uart_bridge/2026-08-12_response_gated_startup_overlong_line_rx_overflow_rejection_recovery_pass.txt) response도 gate를 열지 않고 same-seq retry 뒤 exact ACK/PONG에서만 READY가 됐다. [008B log](../../assets/logs/esp32_uart_bridge/2026-08-12_t_bridge_008b_stm32_malformed_command_rejection_recovery_pass.txt)는 STM32가 malformed/unknown command 8개를 거부하고 `DISARMED/zero`를 유지한 뒤 `PING,seq=9009`에 matching PONG으로 복구함을 보여준다. [Post-motor-output-safety safe log](../../assets/logs/esp32_uart_bridge/2026-08-12_post_motor_output_safety_safe_uart_runtime_regression_pass.txt)는 all-hooks-`0U` source의 exact startup, retry/test/parser error/ARM/CMD 0과 READY 뒤 15.4 s/TEL 155 safe를 보존한다. Raw UART 로그가 physical power state나 flashed binary identity를 내장하지 않아 exact runtime-to-artifact linkage는 pending이다. RX desync는 오염 frame을 LF까지 버리고 다음 line boundary에서 복구하지만 즉시 motor stop을 실행하지 않으며, 현재 최대 500 ms command timeout이 fallback이다.

2026-07-09 기준 PC-first UART MVP는 다음 항목을 실제 보드에서 확인했다.

- Web Serial dashboard와 ST-LINK VCP 연결
- periodic `TEL` 수신
- `PING` -> `PONG`
- `CMD` before `ARM` -> `ERR,code=NOT_ARMED`
- `ARM` -> `ACK,type=ARM`, `TEL,state=ARMED`
- valid `CMD` -> `ACK,type=CMD`
- command timeout 이후 `vx_mmps=0`, `w_mradps=0`
- invalid command range -> `ERR,code=OUT_OF_RANGE`
- invalid timeout range -> `ERR,code=TIMEOUT_OUT_OF_RANGE`
- `DISARM` -> `ACK,type=DISARM`, `TEL,state=DISARMED`

## Visual Summary

아래 이미지는 2026-07-09 검증 세션의 핵심 장면이다. 전체 8개 스크린샷은 [`03_UART_MVP_Test_Report_2026-07-09_ko.md`](03_UART_MVP_Test_Report_2026-07-09_ko.md)에 순서대로 포함되어 있다.

### 1. Connected idle

![Connected idle](../../assets/screenshots/uart_mvp/2026-07-09_01_web_dashboard_connected_idle.png)

### 2. CMD before ARM rejected

![CMD before ARM rejected](../../assets/screenshots/uart_mvp/2026-07-09_03_cmd_before_arm_not_armed_error.png)

### 3. Valid CMD accepted

![Valid CMD accepted](../../assets/screenshots/uart_mvp/2026-07-09_05_valid_cmd_ack_armed.png)

### 4. Timeout output zero

![Timeout output zero](../../assets/screenshots/uart_mvp/2026-07-09_06_cmd_timeout_output_zero.png)

## 과거 검증 순서 — 2026-09-27 당시 계획

1. [M1 수동 코드 안내](../plans/2026-09-27_M1_One_Shot_Console_Code_Guide_ko.md)의 사용자 입력을 완성하고 저장 파일을 검토한다. 이후 사용자 ESP 빌드·플래시와 LiPo 분리 HELP 확인을 진행한다. 엔코더 LOW/HIGH·손회전·좌우 정정 검사는 완료했다.
2. T005A 전체는 PARTIAL이다. [report 30](30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)의 추가 rail 관측·Littelfuse 10A/1A 확인과 14AWG 유지 결정을 적용하되, report 27의 전체 수용 판정을 임의로 PASS로 바꾸지 않는다. 확인된 사실을 다시 묻지 않는다.
3. 첫 실모터 시험 전에 해당 전원/E-stop Gate와 제작품 fit·고정·절연 조건을 충족한다. 기본 저전압 경고/정지도 첫 주행 전에 준비한다.
4. Lifted 단일 모터 저 duty 시험에서 전류·온도·정지 동작·구동 중 엔코더 잡음과 방향을 확인한다.
5. 양쪽 구동계 매핑, 저속 주행, wheel travel/1 m odometry와 최종 정지 회귀·증거 추적을 진행한다.

T004의 active reset 거부/released reset 성공, conditioned sense/wire-open, hook-0 복구와 기존 UART 시험은 완료한 범위로 보존한다. 변경·실패 없이 다시 수행하지 않는다. 9/23 로그 이후 STM 단독 warm reset에서200~17000ms CPS0을 추가 확인했다. 최초0~200ms/cold boot의 전체 검증은 아니다. S1 전환 순간 ±10은 즉시0 복귀로 마감했다.
