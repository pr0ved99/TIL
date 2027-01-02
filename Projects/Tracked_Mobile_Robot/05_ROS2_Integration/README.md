# TMR ROS 2 시뮬레이션 인터페이스

**1/3 마감**　[ROOM-02 실시간 정지 측정과 수동 전진](../docs/verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)　정지 센서로 경로를 만들고 PC에서 취소했다. RPP 도착 15건은 모의 결과다. 다음은 무선 주행 준비 조건을 저장본으로 확인하는 작업이다.

**1/2 마감 · [실물과 모의 주행](../docs/verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)**　[수동 조작기](bench/nav2_first_goal/ros2_manual.md)의 네 방향과 조기 해제를 카펫에서 확인했다. [60 cm 모의 목표](../assets/logs/sensor_design/2027-01-02_nav2_travel/compare.html)는 두 번 성공했다. 새 STM32 Run 이후 실물 Nav2는 아직 연결하지 않았다.

**12/31 · Gazebo**　[Nav2 위치 허용 반경 50·30 mm 비교](../assets/logs/sensor_design/2026-12-31_drive_goal30/README.md) · [거리와 감속 그래프](../assets/logs/sensor_design/2026-12-31_drive_goal30/compare.html)　세 번씩 주행해 같은 50 mm 기준으로 차체 정지 위치를 확인했다. 통과 횟수는 2 → 3회였다. [판독기](bench/nav2_first_goal/compare_goal60.py)는 저장본만 읽는다.

**12/31 · Gazebo**　[60 cm 목표 주행](../assets/logs/sensor_design/2026-12-31_drive_goal60/README.md) · [회차별 비교](../assets/logs/sensor_design/2026-12-31_drive_goal60/compare.html)　Nav2가 5.778~5.941초에 도착을 보고했다. 정지 후 차체 중심에서 목표까지는 39.815~50.096 mm였다. [실행기](bench/nav2_first_goal/goal60.py)는 기존 ROOM-02 지도를 확인한 뒤 목표 자세만 바꾼다.

**12/31 · [ROOM-02 위치 추정 재생](../assets/logs/sensor_design/2026-12-31_drive_room/README.md)**　지도 제작과 별도인 세 회차에서 AMCL 보정 전후를 비교했다. [구간별 지도](../assets/logs/sensor_design/2026-12-31_drive_room/compare.html)에서 오도메트리만 사용한 경우와 보정한 경우를 바꿔 볼 수 있다. [재생 코드](bench/room_localization/replay_room.py)는 로컬 PC에서 센서와 좌표 변환만 사용한다. [89회차 경로 대조](../assets/logs/sensor_design/2026-12-31_drive_route/README.md) · [지점별 방향 차이](../assets/logs/sensor_design/2026-12-31_drive_route/compare.html)

**12/31 · [주행 17건의 오도메트리와 표본 시각](../assets/logs/sensor_design/2026-12-31_drive_odometry/README.md)**　USB와 무선의 엔코더 순변화가 일치했다. ROS 2 단독 4차에서 무선 자이로 4개가 빠져 USB 기록을 [EKF 시각 비교](../assets/logs/sensor_design/2026-12-31_drive_ekf/README.md)에 사용했다. [회차별 그래프](../assets/logs/sensor_design/2026-12-31_drive_odometry/compare.html) · [영상 중앙과 base_footprint 대조](../assets/logs/sensor_design/2026-12-31_drive_reference/README.md)

**12/31 · [실물 저속 우회전](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[제어권 인계](../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)의 좌우 0 반납과 단독 주행의 2초 출력·정지를 확인했다. [수정 PC](bench/nav2_first_goal/ros2_drive.md)가 단독 5차에서 정상 반납을 확인했다. 6·7차는 feedback 정지 후 추가 PWM이 없었다. 8차는 버튼 해제 후 정상 정지와 반납을 확인했다. 9차는 ROS 2 제어 소켓 종료 후 정지와 재출발 없음을 확인했다. Nav2 목표 도착은 미검증이다.

**12/30 · [범용 PI 주행 인터페이스](../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[PC 재생](../assets/logs/sensor_design/2026-12-30_common_drive/README.md) 337쌍과 [DV1 송신](bench/nav2_first_goal/drive_wire.md)을 확인했다. 실물 설치판은 TRK183이다. [4단계 계획](bench/nav2_first_goal/common_drive.md)에서 다음은 수신 검증이다.

**12/27 · [검증 67](../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　공중 단측 좌우 전진·정지를 각각 확인했다. 별도 기동의 속도 차이를 지면 오도메트리 보정에 사용하지 않는다. 실제 회전·정지 거리와 실물 목표 도착은 남았다.

**12/24 · 실물 통합 전제**　[1호 센서와 구동 잠금](../docs/verification/65_RevA3_C49_2026-12-24_ko.md)은 C-49b까지 모터 전원선을 분리해 검증했다. 지면 회전·정지 거리, 실제 오도메트리와 실물 Nav2 첫 도착은 남았다. 시뮬레이션 결과는 별도로 유지한다.

**12/23 · 실물 진행 범위**　공중 우회전 확인 후 [지면 7건](../assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)을 비교했다. 현재 [1호 쉴드 계측](../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md) 중이다. 지면 회전과 정지 거리, 오도메트리, 실물 Nav2 도착은 남아 있다.

## 12/21 · ROOM-02 기록 재생과 실물 진행 범위

주행 기록에서 양쪽 목표를 뽑아 공중에서 재생했다. 지면에서는 직진 변위를 대조했고 공중에서는 좌회전 출발을 확인했다. 일반 ROS 주행 요청은 차단돼 있다. 지면 회전각·정지 거리와 오도메트리를 확인한 뒤 실물 목표 도착을 검증한다.

[실물 Nav2 계획](bench/nav2_first_goal/README.md) · [가변 목표 재생](../assets/logs/sensor_design/2026-12-20_sensor_link_116/README.md) · [검증 59](../docs/verification/59_Pivot_PI_2026-12-21_ko.md)

## 12/18 당시 · [ROOM-02 실물 Nav2 첫 도착 계획](bench/nav2_first_goal/README.md)

[89회차](../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md)에서 실시간 Nav2 명령을 PC 모의 수신기에 연결했다. ROOM-02 가상 도착 오차는 2.82 cm였다. 취소 및 중단 상황에서 모의 출력이 0으로 돌아왔다. [105회차 공중 실측](../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md)에서 좌 500·우 320 CPS 감속 후 평균은 500.8·318.4 CPS였다. 12/21에는 우 280 미만인 8개 요청의 지속 시간을 검토한다. 실물 목표 전송은 닫아 두었다. [경로와 좌우 목표 속도 그래프](../assets/logs/sensor_design/2026-12-17_sensor_link_89/nav2_89_ko.pdf)

## 12/16 · SENSOR-LINK-54 · 출발 듀티와 주행 속도의 차이

오른쪽은 전후진 모두 6.1%까지 재출발을 확인했다. 후진 연속 감속에서는 같은 듀티에서 좌우 속도 차이의 중앙값이 0 CPS였다. 한 조건당 한 번씩 공중에서 측정했다. 지상 최저 속도·PID·Nav2 설정은 미확정이다.

[실측 비교 PDF](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 저속 실측과 Nav2의 경계

공중에서 전후진 출발과 회전 유지를 비교했다. 휠 CPS는 바닥 이동이나 실제 정지 거리를 보장하지 않는다. Nav2 목표 주행과 최저 속도 적용은 보류한다.

[검증 55](../docs/verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/15 마감**　기존 지도 실물 AMCL 추적과 ROOM-02 재매핑을 확인했다. 중앙 목표 도착·취소와 명령 변환은 PC에서 확인했다. 실물 Nav2 목표 주행은 보류한다.

[21~35회차 결과와 한계](../docs/verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [PCB 수령·검수](../docs/verification/51_RevA3_First_Board_Inspection_ko.md) · [일정](../docs/plans/2026-11-27_TMR_Daily_Plan_ko.md)

### 회차별 기록

**12/15 새벽 · [SENSOR-LINK-35](../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)**　[ESP32 저속 시험 화면](../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [교체 코드](../assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt)　PC에서 정상 24개 조합과 중단·오류 45개를 확인했다. 사용자가 PAGE를 반영했고 저장본 PC 검사를 통과했다. ESP-IDF 빌드 성공, 앱 파티션 12% 여유. 플래시와 실물 시험은 남았다.

**12/15 새벽 · [SENSOR-LINK-34](../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md)**　[모의 화면](../assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.png)　정지 출발·출력 하향의 정상 24개 조합과 예외 29개를 PC에서 검증했다. 이 모형을 바탕으로 35회차 조종 화면을 설계했다.

**12/14 밤 · [SENSOR-LINK-33](../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)**　[출발과 회전 유지 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png)　5%에서 정지 후 출발한 근거가 부족하다. 기존 직진 입력의 좌우 출력을 양방향 100단계씩 계산했다. 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-32](../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)**　[궤도와 차체 속도 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_32/compare.html)　전진 100 mm/s 요청에서 엔코더 81.5, LiDAR 80.9 mm/s가 중앙값이었다. 회전 중 밀림과 안쪽 궤도 카운트 정체를 구분했다. PC 후보의 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-31](../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)**　[Nav2 입력과 PWM 방향 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_31/compare.html)　PC에서 7회 주행의 이동 입력 844개를 530개 CMD로 변환하고 취소·갱신 중단·재연결을 모사했다. 일부 조합에서 궤도 목표와 PWM 부호가 반대여서 PC 후보에서 차단했다. 실물 전송은 보류한다.

**12/14 밤 · [SENSOR-LINK-30](../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)**　[취소 전후 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_30/compare.html)　가상 주행 6회 중 2회에서 취소 후 전진 값이 다시 나왔다. 최종 출력을 먼저 닫아 Gazebo 쪽에서 받은 취소 후 명령 549개 모두 0을 확인했다.

**12/14 밤 · [ROOM-02 비교 화면](../assets/logs/sensor_design/2026-12-14_sensor_link_29/compare.html)**　[밀림 보정 후보](../assets/logs/sensor_design/2026-12-14_room_02_slip/README.md)로 회전 구간 SLAM과 AMCL 간 최대 차이가 18.63 → 2.80 cm로 줄었다. [29회차 Nav2 가상 주행](../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)은 별도로 3회 도착, 평균 오차 2.85 cm였다. 취소 직후 전진 명령 1건이 더 관측됐다. 실물 적용은 보류한다.

**12/14 저녁 · [ROOM-02 위치 검증](../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)**　[회전 중 밀림과 AMCL 비교](../assets/logs/sensor_design/2026-12-14_room_02_amcl/compare.html)　같은 주행의 SLAM과 보정본 AMCL 위치 차이 중앙값 2.83 cm, 최대 18.63 cm. [Space 해제 분석](../assets/logs/sensor_design/2026-12-14_space/README.md)에서 83.2초는 정지 구간으로 확인했다. 사용자는 Space 후 구동이 차단된다고 설명했다. 별도 재시험은 생략한다.

**12/14 저녁 · [ROOM-02 새 지도](../assets/logs/sensor_design/2026-12-14_room_02/README.md)**　[거울과 가림막 보정 전후](../assets/logs/sensor_design/2026-12-14_room_02/map.html)　원본·보정본 각각 13,340칸 일치. 방 중앙 경로 계획을 확인했다. 실제 단차선과 정지 여유는 미확인으로 자율주행을 보류한다.　조종 창과 직접 로그가 동시에 열리면 추가 HTTP 조회를 하지 않는다.

**12/14 · [실내 지도](../assets/logs/sensor_design/2026-12-14_sensor_link_19/README.md)와 [AMCL 재생](../assets/logs/sensor_design/2026-12-14_sensor_link_20/README.md)**　[Nav2 ZIP](../assets/logs/sensor_design/2026-12-14_sensor_link_19/tmr_room_map.zip) 9,512칸 재로딩. 주행 기록으로 위치 추정, 같은 시각 160쌍 중앙값 2.27 cm. 실제 주행의 절대 오차는 모른다. [두 경로 기록](bench/encoder_odom/paired_status.py)과 [사후 대조](bench/encoder_odom/audit_pair.py)는 선택 기능이다. [무구동 재개 조건](../docs/verification/53_Room_Map_and_WiFi_2026-12-14_ko.md)

### 이전 단계

**12/14 · [SENSOR-LINK-18 지상 좌회전과 부분 지도](../assets/logs/sensor_design/2026-12-14_sensor_link_18/README.md)**　[실물 좌회전 정합](../assets/logs/sensor_design/2026-12-14_sensor_link_18/turn.png) · [무선 기록을 재생한 부분 지도](../assets/logs/sensor_design/2026-12-14_sensor_link_18/map_filtered/preview.png) · [차체 내부 반사점 처리 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_18/comparison.png). 08회차에 직진 동시 기록을 확보했다. [PC 수신기](bench/encoder_odom/wifi_motion.py)의 원본 분리 기록은 로컬 재생에서 확인했다. 이전 항목의 다음 작업은 각 회차 당시 계획이다.

**12/14 · [SENSOR-LINK-17 무선 주행용 수신기](../assets/logs/sensor_design/2026-12-14_sensor_link_17/README.md)**　[전후진·회전 그래프](../assets/logs/sensor_design/2026-12-14_sensor_link_17/motion.png) · [RViz 재생](../assets/logs/sensor_design/2026-12-14_sensor_link_17/rviz_turn.png) · [ROS 2 실행 설정](bench/encoder_odom/wifi_motion.launch.py). [배터리 단독 정지 시험](../assets/logs/sensor_design/2026-12-13_sensor_link_16/README.md) 뒤 조종 기록을 PC에서 재생했다. 이후 18회차에서 실물 연결과 이동 중 C1 정합을 확인했다.

**실물 · 12/13**　[USB 엔코더·자이로](bench/encoder_odom/live.launch.py)와 [Wi-Fi C1](bench/rplidar_c1/ekf_scan.launch.py)을 합쳐 손회전 때의 자세를 확인했다. [부분 지도 재로딩](bench/rplidar_c1/show_saved_map.launch.py)에서 5,332셀이 일치했다. [확인 범위](../docs/verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md)

바퀴 전진 속도와 IMU Z 각속도 → EKF → `odom → base_footprint`. 스캔과 장착 TF → SLAM → `map → odom`. 현재 [USB 수신기](bench/encoder_odom/live_odom.py)는 PC에서 시각을 붙인다. 무선 경로는 STM32 표본 간격을 사용하고 PC 시각으로 환산한다. [재개 기준](../docs/handoff/CURRENT_SESSION_CONTEXT.md)

### 첫 스캔 당시의 구성

**실물 LiDAR · 12/12.** 공유기 STA에서 C1 스캔 290개를 받아 RViz의 실시간 정면 거리와 왼쪽 +Y를 확인했다. 실물 모드는 `base_link` 고정이며 자세 추정은 후속이다. [실행 파일](bench/rplidar_c1/live_esp_frame.launch.py) [실측과 근거](../docs/progress/2026-12-12_progress.md)

SIM-01에서 정한 토픽과 TF 기준, SIM-02에서 작성한 첫 [TMR 모델](src/tmr_description/urdf/tmr.urdf.xacro)을 담고 있다. 첫 TMR 모델은 좌우 궤도를 차동 구동으로 근사한다. Gazebo에서 기본 주행을 확인했다. 가상 LiDAR, 고정 지도와 AMCL 초기화·전진 후 위치 갱신을 확인했다. NAV-02에서 Gazebo 오도메트리로 목표 도착·취소 후 정지·추가 벽 우회를 확인했다. 가상 IMU의 좌·우회전 각속도와 정지를 확인했다. 별도 EKF로 직진·회전을 비교했다. EKF 모드 패키지 런처로 Nav2 연결과 P05 도착을 확인했다. [EKF 주행 근거](../assets/logs/ros2/2026-11-23_tmr_nav_ekf/README.md) [EKF 측정](../assets/logs/ros2/2026-11-23_tmr_ekf_comparison/README.md) [IMU 측정 결과](../assets/logs/ros2/2026-11-23_tmr_imu_turns/result.json) [시뮬레이션 로드맵](../docs/plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md)

독립 Python 2D 환경에서 전후진·회전 명령, 규칙 제어기와 PPO 모델을 실행할 수 있다. RL-04에서는 두 배치와 세 개의 PPO 학습 시드로 주행 결과를 비교했다. RL-05에서는 Gazebo에서 P01 직접 PPO, P05 지도 경로·AMCL·PPO의 도착과 정지를 확인했다. [2D 실습과 독립 평가](rl/README.md#rl-04-독립-평가) · [Gazebo 목표 도착·재현](../docs/verification/48_Simulation_Gate02_2026-11-24_ko.md)

## 첫 모델의 기준점과 치수

평평한 바닥에서 가상 구동축 중앙을 바닥에 내린 점을 `base_footprint` 원점으로 잡았다. `base_link`는 수평 좌표를 공유하고, 현재 모델에서 바닥보다 50mm 높다. 몸체와 센서의 위치는 `base_link`를 기준으로 기록한다. 좌우 바퀴 축은 모두 `+Y` 방향이며, 바퀴 중심을 반지름만큼 들어 올려 충돌 실린더의 최하점이 바닥에 닿게 했다. [모델 원본](src/tmr_description/urdf/tmr.urdf.xacro)

| 모델 입력 | 첫 모델 값 | 근거 |
| --- | --- | --- |
| 조립 질량 | 3.25kg | 사용자 실측 보고를 사용했다. 모델의 질량은 차체 3.05kg와 가상 바퀴 각 0.10kg으로 배분하고, 관성은 직육면체와 실린더로 근사했다. [운용 기준](../docs/handoff/CURRENT_MVP_OPERATION_RUNBOOK_ko.md) |
| 구동부 중심 간격 | 233mm | 양 궤도를 한 링크씩 단축한 실물의 사용자 실측값을 초기 간격으로 사용했다. 중심 위치는 좌 `+116.5mm`, 우 `−116.5mm`다. 회전 오차 보정에 쓰는 유효 궤간은 주행 실측에서 따로 정한다. [구동부 기록](../docs/progress/2026-10-23_progress.md) |
| 가상 구동 바퀴 반지름 | 21.48mm | 톱니 14개와 링크 피치 대표값 9.64mm로 한 바퀴당 궤도 진행량 134.96mm를 구했다. 같은 진행량을 갖는 원의 반지름 `134.96 ÷ (2π)`를 사용했다. [궤도 기하 기록](../assets/logs/wifi_link/2026-10-20_track_geometry_14t_revision/geometry_model.json) |
| 차체와 궤도 외형 | 차체 209 × 174 × 60mm, 하단 높이 20mm, 궤도 외형 각 약 270 × 35 × 50mm | 차체 길이·폭은 어댑터 도면을 참고해 배치한 근사값이다. 궤도 길이는 61링크의 피치선 둘레를 직선 두 구간과 같은 반지름의 양 끝 호로 근사했다. 차체 높이·하단 간격과 궤도 폭·높이는 초기 가정이다. [어댑터 도면 치수](../08_Mechanical_Design/README.md) · [궤도 기하 기록](../assets/logs/wifi_link/2026-10-20_track_geometry_14t_revision/geometry_model.json) |
| 센서 위치 | `laser_frame`은 차체 기준 앞 65mm·위 45mm, `imu_link`는 차체 중심 위 35mm | LiDAR는 가상 센서 배치 가정이다. IMU는 기존 중심 근처 배치 원칙을 적용했고 높이와 축 정렬은 초기 모델 가정이다. [IMU 배치 기준](../08_Mechanical_Design/01_Adapter_Plate_and_Electronics_Layout_ko.md#placement-decisions) |

회색 궤도는 표시용 형상이다. Gazebo의 평지 주행 근사에는 좌우 구동 바퀴와 차체 앞뒤의 구형 지지 접점을 사용한다. 지지 접점은 차체 중앙에서 앞뒤로 각각 90mm, 반지름 10mm다. 수평일 때 접점 아래로 0.2mm를 비워 중앙 바퀴가 먼저 바닥에 닿게 했다. 이 값들은 시뮬레이션 가정이다. 20mm 높이에서 놓은 뒤 60초 시점에 앞뒤 기울기가 기존 모델 약 11.05°, 수정본 약 0.13°였다. 주행 중 마찰과 회전 거동은 구동부를 연결한 뒤 확인한다. [정지 자세 검증](../docs/progress/2026-11-21_progress.md)

## RViz에서 모델 열기

TIL 저장소 루트의 Bash 터미널에서 실행한다. 이 노트북의 새 Bash는 `/opt/ros/jazzy/setup.bash`와 빌드된 작업공간의 `install/local_setup.bash`를 자동으로 불러온다. 기본 `ROS_DOMAIN_ID=84`, 탐색 범위는 `LOCALHOST`다. RViz는 `base_footprint`를 기준으로 차체를 보여준다. 도메인 85는 예제 TurtleBot3 실습의 도메인 84와 분리해 모델을 확인하기 위한 값이다.

```bash
cd Projects/Tracked_Mobile_Robot/05_ROS2_Integration
source /opt/ros/jazzy/setup.bash
colcon build --base-paths src --symlink-install --packages-select tmr_description
source install/setup.bash
ROS_DOMAIN_ID=85 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ros2 launch tmr_description display.launch.py
```

RViz에서 **파란 차체, 좌우 회색 궤도, 전방 주황색 LiDAR 표시**를 확인한다. 왼쪽 `TF` 항목을 켜면 원점과 센서 프레임을 볼 수 있다. RViz 창을 닫으면 미리보기 노드도 함께 종료된다. 화면 없이 토픽과 TF만 확인할 때는 launch에 `rviz:=false`를 붙인다.

## Gazebo에서 전진과 정지 확인

정지 자세를 확인한 모델을 평지에서 짧게 주행한다. 처음 설치할 때 이 작업공간에서 `colcon build --base-paths src --symlink-install --packages-up-to tmr_sim`을 실행하고 작업공간 환경을 불러온다. 주행용 터미널에서 다음 명령으로 Gazebo 창을 하나 연다.

```bash
ROS_DOMAIN_ID=85 ros2 launch tmr_sim drive.launch.py
```

새 월드에는 `ground_plane`과 구동 가능한 `tmr`이 있다. 도메인 85는 TurtleBot3 예제의 도메인 84와 분리된다. 앞 절에서 도메인 85로 연 모델 미리보기는 창을 닫고 주행 런치를 실행한다. 두 런치 모두 같은 로봇의 TF를 발행한다. Gazebo Transport의 기본 파티션 이름은 `<호스트명>-<사용자명>-tmr-drive-<ROS 도메인 ID>`이며, 환경변수 `GZ_PARTITION`으로 지정할 수 있다. 주행 월드를 열어 둔 상태에서 다른 터미널에서 다음 명령을 한 번 실행한다.

```bash
ROS_DOMAIN_ID=85 ros2 run tmr_sim forward_stop
```

이 실습 명령은 시뮬레이션 시간 2초 동안 약 10Hz로 `linear.x = 0.10 m/s`를 보내고 이어서 0을 보낸다. 한 번 실행할 때 목표 이동량은 약 20cm다. `/cmd_vel`을 받은 Gazebo 차동 구동 플러그인이 좌우 바퀴를 구동한다. ROS에서 받는 `/odom`은 바퀴의 회전량을 적분한 값이다. 검증할 때 Gazebo 월드가 보고하는 위치와 각각 비교했다. [브리지 연결](src/tmr_sim/config/drive_bridge.yaml) · [전진·정지 측정 기록](../docs/progress/2026-11-21_progress.md#sim-03-평지-전진과-정지)

같은 월드에서 후진을 확인할 때는 다음 명령을 사용한다. 회전 속도는 0이고, 시뮬레이션 시간 2초 동안 `linear.x = −0.10 m/s`를 보낸 뒤 정지한다.

```bash
ROS_DOMAIN_ID=85 ros2 run tmr_sim reverse_stop
```

회전 명령에서 `left`와 `right`는 각각 양수와 음수의 `angular.z`를 선택한다. 현재 사용자가 저장한 값은 ±π/8 rad/s이고, `drive_step.py`가 시뮬레이션 시간을 기준으로 2초를 지시한 뒤 0을 발행한다. 명령상 회전량은 ±45°다. 월드와 바퀴 오도메트리에서 관측한 회전량은 [좌우 회전 실습 기록](../docs/progress/2026-11-21_progress.md#sim-03-제자리-회전-실습)에 있다.

```bash
ROS_DOMAIN_ID=85 ros2 run tmr_sim turn_stop left
ROS_DOMAIN_ID=85 ros2 run tmr_sim turn_stop right
ROS_DOMAIN_ID=85 ros2 run tf2_ros tf2_echo base_link laser_frame
```

## 가상 2D LiDAR와 고정 지도

`drive.launch.py`는 Sensors 플러그인이 있는 [drive.sdf](src/tmr_sim/worlds/drive.sdf)를 열고 `/model/tmr/scan`을 ROS `/scan`으로 연결한다. 가상 LiDAR는 `laser_frame`을 측정 원점으로 수평 1° 간격 360개를 10Hz로 측정한다. 실습 범위는 0.10~8.0m다. 센서 설치 위치는 임시값이다. 실물 장착 때 측정 원점까지의 `xyz/rpy`를 반영해 다시 검증한다.

가상 벽 정면 1.000m를 0.999870m로 읽었다. 고정 지도를 로드하고 AMCL을 초기화했다. 약 0.396m 전진 후 지도 기준 위치의 평면 차이는 Gazebo 대비 약 6.3mm였다. RViz에서 `Fixed Frame=map`, `Map`의 `/map`은 `Transient Local`, `LaserScan`은 `/scan`으로 두고 벽 정렬을 확인했다. [11/22 결과와 실행 순서](../assets/logs/ros2/2026-11-22_tmr_lidar_amcl/README.md)

고정 지도와 AMCL을 실행한 뒤 `ros2 launch tmr_sim navigation.launch.py`로 TMR의 Nav2를 실행한다. NAV-03 예비 주행은 별도 도메인 86에서 `drive.launch.py headless:=true seed:=3101` 등으로 새 월드를 열고 5개 경로를 비교한다. [예비 주행 절차](../assets/logs/ros2/2026-11-23_tmr_nav03_baseline/README.md) · [정식 평가 결과](../assets/logs/ros2/2026-11-23_tmr_nav03_evaluation/README.md)

바퀴 모드는 `ros2 launch tmr_sim drive.launch.py`, EKF 모드는 `ros2 launch tmr_sim drive_ekf.launch.py`로 선택한다. EKF 모드는 바퀴 원본 `/wheel/odom`에서 전진 속도를, `/imu/data`에서 차체의 Z축 각속도를 받아 평면 자세를 추정한다. 두 모드 모두 Nav2가 구독하는 토픽은 `/odom`이다.

## SIM-06 모의 배터리 전압 한 표본

`/tmr/sim/battery_voltage`에서 `diagnostic_msgs/msg/DiagnosticArray` 한 건을 발행하고 별도 ROS 구독자로 수신했다. 기존 [TEL 예제](../01_System_Architecture/07_ESP32S3_Features_and_Project_Role_ko.md)의 `batt_mv=11820`을 11.82 V로 환산한 모의값이다. `status[0].values`의 문자열 쌍에 `voltage`, `unit`, `source=SIM`, `valid=true`를 넣고 `header.stamp`는 모의 측정 생성 시각으로 쓴다. 이번 시험은 ROS 시스템 시각을 사용했다. `age`는 수신 측에서 현재 시각과 마지막 측정 시각의 차이로 계산한다.

Jazzy 환경의 첫 번째 터미널에서 구독을 먼저 시작한다.

```bash
ROS_DOMAIN_ID=77 ros2 topic echo --no-daemon /tmr/sim/battery_voltage diagnostic_msgs/msg/DiagnosticArray --once
```

두 번째 터미널에서 다음 명령으로 한 번 발행한다.

```bash
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-23_tmr_sim06_battery
ROS_DOMAIN_ID=77 ros2 topic pub --once /tmr/sim/battery_voltage diagnostic_msgs/msg/DiagnosticArray "$(cat sample.yaml)"
```

구독 메시지에서 전압 11.82, 단위 V, 출처 SIM, 유효 표시 true, 0보다 큰 측정 시각을 확인한다. [발행 입력](../assets/logs/ros2/2026-11-23_tmr_sim06_battery/sample.yaml) · [수신 표본](../assets/logs/ros2/2026-11-23_tmr_sim06_battery/received.yaml) · [시각 비교](../assets/logs/ros2/2026-11-23_tmr_sim06_battery/receipt.json)

### 발행 중단과 재개 확인

ROS Jazzy를 불러온 두 터미널에서 각각 위의 `sample.yaml` 폴더로 이동한다. 첫 번째 터미널에서 감시기를 실행한다.

```bash
ROS_DOMAIN_ID=77 /usr/bin/python3 watch_voltage_age.py
```

두 번째 터미널에서 0.5초 간격으로 네 번 발행한다. 첫 번째 터미널에 `STALE`이 뜨면 같은 발행 명령을 한 번 더 실행한다.

```bash
ROS_DOMAIN_ID=77 ros2 topic pub --rate 2 --times 4 -w 1 \
  /tmr/sim/battery_voltage diagnostic_msgs/msg/DiagnosticArray "$(cat sample.yaml)"
```

감시기는 표본을 기다리는 동안 `WAITING`을 표시한다. 표본이 들어오면 0.1초마다 현재 시각에서 가장 최근 표본의 `header.stamp`를 빼서 경과 시간을 구한다. 실습 기준인 1.5초 미만이면 `FRESH`, 1.5초 이상이면 `STALE`을 표시한다. 전압이 계속 11.82 V여도 새 시각의 표본이 들어오면 다시 `FRESH`가 된다. 상태가 바뀔 때만 출력하며, `Ctrl+C`로 종료한다. [감시기 코드](../assets/logs/ros2/2026-11-23_tmr_sim06_battery/watch_voltage_age.py) · [전환 기록](../assets/logs/ros2/2026-11-23_tmr_sim06_battery/freshness_transitions.log)

사용자 회차에서 마지막 표본은 0.002초에 `FRESH`, 1.502초에 `STALE`이었다. 이때 사용한 `watch_voltage_age.py`는 시각만 검사한다. [사용자 관찰 기록](../docs/progress/2026-11-23_progress.md)

### 최근에 도착한 무효 표본 확인

첫 번째 터미널에서 감시기를 실행한다. 첫 표본을 기다리는 동안 `WAITING`이 표시된다.

```bash
ROS_DOMAIN_ID=77 ros2 run tmr_sim watch_voltage_state
```

두 번째 터미널에서 11.82 V 모의 표본을 한 번 발행한다. `invalid.yaml`에서 발행자가 측정값의 유효성을 `false`로 지정한다.

```bash
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-24_tmr_sim06_voltage_validity
ROS_DOMAIN_ID=77 ros2 topic pub --once -w 1 \
  /tmr/sim/battery_voltage diagnostic_msgs/msg/DiagnosticArray "$(cat invalid.yaml)"
```

첫 번째 터미널에 `FRESH valid=false`가 뜬다. 새 표본 없이 측정 시각에서 1.5초가 지나면 `STALE valid=false`가 된다. 같은 명령에서 파일명을 `../2026-11-23_tmr_sim06_battery/sample.yaml`로 바꾸면 유효한 새 표본을 발행해 `FRESH valid=true`를 확인할 수 있다. 감시기는 상태가 바뀔 때만 출력한다. [감시기 코드](src/tmr_sim/scripts/watch_voltage_state) · [무효 표본](../assets/logs/ros2/2026-11-24_tmr_sim06_voltage_validity/invalid.yaml) · [ROS 수신 결과](../assets/logs/ros2/2026-11-24_tmr_sim06_voltage_validity/transitions.log)

### 모의 주행 요청 시 전압 표본 확인

`watch_voltage_state`의 `/tmr/sim/check_drive_request` 서비스는 요청을 받을 때 최신 표본의 경과 시간을 다시 계산한다. `success=True`는 측정 후 1.5초 미만이고 발행자의 `valid`가 `true`라는 뜻이다. `message`에 판정 당시 상태가 담긴다. 이 서비스의 동작 범위는 전압 표본의 시각과 유효 표시를 평가해 응답하는 데까지다. [시험 응답](../assets/logs/ros2/2026-11-24_tmr_sim06_voltage_validity/drive_request_results.log)

1. 첫 번째 터미널에서 이전 감시기를 `Ctrl+C`로 종료한 뒤 서비스가 추가된 감시기를 실행한다.

   ```bash
   ROS_DOMAIN_ID=77 ros2 run tmr_sim watch_voltage_state
   ```

2. 두 번째 터미널에서 유효한 11.82 V 표본을 0.5초마다 발행한다. 첫 번째 터미널에 `FRESH valid=true`가 뜨면 발행을 켜 둔다.

   ```bash
   cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-23_tmr_sim06_battery
   ROS_DOMAIN_ID=77 ros2 topic pub --rate 2 -w 1 \
     /tmr/sim/battery_voltage diagnostic_msgs/msg/DiagnosticArray "$(cat sample.yaml)"
   ```

3. 세 번째 터미널에서 모의 요청을 보낸다. `success=True`를 확인한 뒤 두 번째 터미널에서 발행을 `Ctrl+C`로 멈춘다. 첫 번째 터미널에 `STALE valid=true`가 뜨면 세 번째 터미널에서 같은 요청을 다시 보내 `success=False`를 확인한다.

   ```bash
   ROS_DOMAIN_ID=77 ros2 service call /tmr/sim/check_drive_request std_srvs/srv/Trigger '{}'
   ```

## SIM-06 왼쪽 모터 모의 전류 한 표본

전기 설계의 왼쪽 모터 전류 채널 `I_LEFT`에 대응하는 실습 토픽은 `/tmr/sim/left_motor_current`다. 메시지 형식은 모의 전압과 같은 `diagnostic_msgs/msg/DiagnosticArray`다. 표본의 `0.50 A`는 통신 실습용으로 정한 값이며 `source=SIM`으로 표시한다. [전류 채널 정의](../09_Electrical_Design/20_Analog_6Ch_Contract_and_Stage2_Review_2026-10-23_ko.md) · [발행 표본](../assets/logs/ros2/2026-11-24_tmr_sim06_current/sample.yaml)

첫 번째 터미널에서 표본 하나를 기다린다.

```bash
ROS_DOMAIN_ID=77 ros2 topic echo --no-daemon /tmr/sim/left_motor_current diagnostic_msgs/msg/DiagnosticArray --once
```

두 번째 터미널에서 표본을 한 번 보낸다.

```bash
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-24_tmr_sim06_current
ROS_DOMAIN_ID=77 ros2 topic pub --once -w 1 /tmr/sim/left_motor_current diagnostic_msgs/msg/DiagnosticArray "$(cat sample.yaml)"
```

첫 번째 터미널의 `status[0].values`에서 `current=0.50`, `unit=A`, `source=SIM`, `valid=true`를 확인한다. `header: auto`는 ROS CLI가 발행할 때 측정 시각을 채운다. [도메인 78에서 검증한 수신 원본](../assets/logs/ros2/2026-11-24_tmr_sim06_current/received.yaml)

사용자도 도메인 77에서 같은 전류 표본을 수신했다. [사용자 수신 출력](../assets/logs/ros2/2026-11-24_tmr_sim06_current/user_received.yaml)

## SIM-06 왼쪽 모터 케이스 모의 온도 한 표본

왼쪽 모터 케이스 온도 채널 `T_LEFT`의 실습용 값은 25.0 °C다. 첫 번째 터미널에서 구독하고 두 번째 터미널에서 발행한다. [입력 표본](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature/sample.yaml)

```bash
ROS_DOMAIN_ID=77 ros2 topic echo --no-daemon /tmr/sim/left_motor_case_temperature diagnostic_msgs/msg/DiagnosticArray --once
```

```bash
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-24_tmr_sim06_temperature
ROS_DOMAIN_ID=77 ros2 topic pub --once -w 1 /tmr/sim/left_motor_case_temperature diagnostic_msgs/msg/DiagnosticArray "$(cat sample.yaml)"
```

도메인 77에서 사용자가 `temperature=25.0`, `unit=°C`, `source=SIM`, `valid=true`를 수신했다. [사용자 수신 출력](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature/user_received.yaml) · [도메인 78 수신 원본](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature/received.yaml)

## SIM-06 온도 발행이 끊겼을 때의 세 채널 상태

`watch_sensor_states`는 전압·전류·온도의 마지막 측정 시각과 유효 표시를 채널별로 보관한다. ROS 시스템 시각을 기준으로 1.5초 이상 지난 채널을 `STALE`로 표시한다. 어느 한 채널의 상태나 유효 표시가 바뀌면 세 채널의 경과 시간을 같은 시점에 한 줄로 출력한다. [감시기](src/tmr_sim/scripts/watch_sensor_states) · [측정 시각 판정](src/tmr_sim/scripts/diagnostic_sample.py)

첫 번째 터미널에서 감시기를 실행한다.

```bash
ROS_DOMAIN_ID=77 ros2 run tmr_sim watch_sensor_states
```

두 번째 터미널에서 실습 발행기를 실행한다. 앞서 사용한 전압 11.82 V, 전류 0.50 A, 케이스 온도 25.0 °C 표본을 0.5초마다 새 시각으로 발행한다. 온도는 여섯 번 발행한 뒤 멈추고 전압·전류는 계속 보낸다.

```bash
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-24_tmr_sim06_temperature_gap
ROS_DOMAIN_ID=77 /usr/bin/python3 publish_temperature_gap.py
```

첫 번째 터미널에서 세 채널이 모두 `FRESH`가 된 줄과 온도만 `STALE`이 된 줄을 비교한다. 출력된 온도 `age`는 마지막 온도 측정 후 경과 시간이다. 도메인 77 사용자 회차에서는 온도만 1.501초에 STALE이었다. [사용자 출력](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature_gap/user_transitions.log)

온도 복귀를 확인하려면 앞의 두 터미널을 켜 두고 세 번째 터미널에서 [온도 표본 한 건 발행 명령](#sim-06-왼쪽-모터-케이스-모의-온도-한-표본)을 한 번 실행한다. 사용자는 도메인 77에서 온도만 FRESH로 복귀한 뒤 새 표본 없이 약 1.5초가 지나 다시 STALE이 된 것을 확인했다. [복귀 검증](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature_gap/temperature_recovery.log)

첫 번째 터미널에 전압·전류가 FRESH이고 온도만 STALE인 줄이 보이는지 확인한다. 전압과 전류도 STALE이고 두 번째 터미널이 셸 프롬프트로 돌아왔다면 위의 `publish_temperature_gap.py`를 다시 실행한다. 같은 줄에서 전압·전류가 FRESH이고 온도만 STALE이 되면, 발행기를 계속 실행한 상태로 세 번째 터미널에서 아래 명령을 입력한다. 같은 25.0 °C에 `valid=false`를 붙인 온도 표본만 0.5초 간격으로 여섯 번 발행한다.

```bash
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-24_tmr_sim06_temperature
ROS_DOMAIN_ID=77 ros2 topic pub --rate 2 --times 6 -w 1 \
  /tmr/sim/left_motor_case_temperature diagnostic_msgs/msg/DiagnosticArray "$(cat invalid.yaml)"
```

발행 중 전압·전류는 FRESH valid=true이고 온도는 FRESH valid=false다. 발행이 끝나고 1.5초가 지나면 온도는 STALE valid=false가 된다. [무효 입력](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature/invalid.yaml) · [도메인 78 검증](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature_gap/invalid_temperature.log)

관찰 후 두 번째 터미널에서 발행기를 `Ctrl+C`로 종료하면 전압과 전류도 발행이 멈춘다. 첫 번째 터미널의 감시기도 `Ctrl+C`로 종료한다. [발행기](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature_gap/publish_temperature_gap.py) · [도메인 78 재현 기록](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature_gap/transitions.log)

### 세 채널로 모의 주행 요청 판정

`watch_sensor_states`의 `/tmr/sim/check_drive_sensors` 서비스는 요청을 받을 때 하나의 현재 시각으로 세 채널을 평가한다. 각 표본의 경과 시간이 1.5초 미만이고 발행자의 `valid`가 `true`이면 해당 채널이 통과한다. 세 채널이 모두 통과할 때만 `success=True`를 반환하고, `message`에 세 채널의 상태를 담는다. 실습 서비스는 판정 결과만 반환한다. [구현](src/tmr_sim/scripts/watch_sensor_states) · [도메인 78 서비스 응답](../assets/logs/ros2/2026-11-24_tmr_sim06_temperature_gap/drive_sensor_requests.log)

1. 기존 세 채널 감시기를 종료하고 첫 번째 터미널에서 다시 실행한다.

   ```bash
   ROS_DOMAIN_ID=77 ros2 run tmr_sim watch_sensor_states
   ```

2. 두 번째 터미널에서 서비스를 1 Hz로 호출한다. 발행 전에는 세 채널이 `WAITING`이고 응답은 `False`다.

   ```bash
   ROS_DOMAIN_ID=77 ros2 service call --rate 1 /tmr/sim/check_drive_sensors std_srvs/srv/Trigger '{}'
   ```

3. 세 번째 터미널에서 온도 발행 중단 실습을 시작한다.

   ```bash
   cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-24_tmr_sim06_temperature_gap
   ROS_DOMAIN_ID=77 /usr/bin/python3 publish_temperature_gap.py
   ```

두 번째 터미널에서 세 채널이 `FRESH valid=true`인 동안 `success=True`가 나온다. 온도만 `STALE valid=true`가 되면 같은 요청이 `success=False`로 바뀐다. 응답을 확인한 뒤 두 번째 터미널에서 `Ctrl+C`를 누르면 반복 호출이 끝난다. 세 번째 터미널의 발행기를 켜 두면 온도 복귀 실습 중에도 전압·전류가 갱신된다.

### 저장 표본으로 SIM-06 일괄 재생

빈 상태, 정상, 채널별 단선 모의·복구·발행 중단·재개, 전체 발행 중단·재개를 한 번에 검사한다. 저장된 표본의 값과 단위를 유지하고 `source=REPLAY` 및 원래 측정 시각 `recorded_stamp`를 넣는다. `header.stamp`는 매번 현재 재생 시각으로 채운다. 세 원본은 서로 다른 때에 수신했으며, 재생기가 단선·중단·복귀 순서를 만든다. 모의 단선 시 값의 유효 표시를 false로 바꾸고, 중단 시 해당 채널의 발행을 멈춘다. [재생기](../assets/logs/ros2/2026-11-24_tmr_sim06_replay/replay_sensor_checks.py) · [구독자가 확인한 원래 시각과 재생 시각](../assets/logs/ros2/2026-11-24_tmr_sim06_replay/wire_samples.json)

독립 재현 시 첫 번째 터미널에서 도메인 78 감시기를 새로 실행한다. 두 번째 터미널의 재생기는 각 경우에 실제 서비스를 호출해 채널 상태와 응답을 대조하고 종료한다.

```bash
ROS_DOMAIN_ID=78 ros2 run tmr_sim watch_sensor_states
```

```bash
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/assets/logs/ros2/2026-11-24_tmr_sim06_replay
ROS_DOMAIN_ID=78 /usr/bin/python3 replay_sensor_checks.py
```

16건 모두 기대 응답과 일치했다. 세 채널 전체를 멈춘 회차에서 모두 STALE이었고 요청은 보류됐다. 세 채널을 재개하자 FRESH valid=true로 돌아와 요청이 통과했다. [전체 응답 CSV](../assets/logs/ros2/2026-11-24_tmr_sim06_replay/requests.csv)

## 주행과 센서 토픽

Gazebo의 차동 구동 플러그인은 속도 명령을 받아 좌우 구동 관절에 적용하고, 그 관절의 운동을 바탕으로 오도메트리를 계산한다. `ros_gz_bridge`가 명령을 ROS에서 Gazebo로 보내고, 오도메트리와 센서 데이터는 Gazebo에서 ROS로 가져온다. 기본 주행에서는 수동 조종 노드가 `/cmd_vel`을 보낸다. 목표 이동에서는 Nav2의 최종 출력이 같은 역할을 맡는다. 한 주행 회차에는 한 명령 경로가 구동부를 제어한다. [Gazebo DiffDrive](https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1DiffDrive.html) · [ROS와 Gazebo 메시지 변환](https://github.com/gazebosim/ros_gz/blob/jazzy/ros_gz_bridge/README.md)

| ROS 토픽 | 메시지 | 발행 주체와 수신 주체 | 값과 좌표계 | 사용 시점 |
| --- | --- | --- | --- | --- |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | 수동 조종 또는 Nav2 최종 출력 → `ros_gz_bridge` → Gazebo 차동 구동 | 로봇 기준 `linear.x`는 m/s, `angular.z`는 rad/s. 앞쪽과 좌회전이 양수. 나머지 네 성분은 `0` | 기본 주행 |
| `/odom` | `nav_msgs/msg/Odometry` | 바퀴 모드는 `tmr_drive_bridge`, EKF 모드는 `ekf_filter_node` → RViz·Nav2 | `header.frame_id=odom`, `child_frame_id=base_footprint`. `pose`는 `odom` 기준 위치(m)·방향, `twist`는 `base_footprint` 기준 선속도(m/s)·각속도(rad/s) | 기본 주행 |
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo 월드 → `ros_gz_bridge` → 시뮬레이션 노드 | 월드에서 진행된 시뮬레이션 시간. ROS의 `/clock`에 월드 하나를 연결 | 모델 실행 |
| `/joint_states` | `sensor_msgs/msg/JointState` | Gazebo 관절 상태 플러그인 → `ros_gz_bridge` → `robot_state_publisher` | 관절 이름은 URDF와 일치. 회전 관절 위치 rad, 속도 rad/s | 구동 관절 표시 |
| `/scan` | `sensor_msgs/msg/LaserScan` | Gazebo 2D LiDAR → `ros_gz_bridge` → RViz·AMCL·Nav2 costmap | `header.frame_id=laser_frame`. 거리 m, 각도 rad. 센서가 측정한 시각을 유지 | LiDAR 연결 |
| `/imu/data` | `sensor_msgs/msg/Imu` | Gazebo IMU → `ros_gz_bridge` → 기록·EKF | `header.frame_id=imu_link`. 각속도 rad/s, 선가속도 m/s². 좌회전 Z 양수·우회전 Z 음수, 정지 시 Z 가속도 약 +9.8 m/s², 첫 표본 공분산 미지정 | 시뮬레이션에서 발행 및 EKF 각속도 입력 확인 |
| `/map` | `nav_msgs/msg/OccupancyGrid` | `map_server` → RViz·AMCL·Nav2 costmap | `header.frame_id=map`. 해상도는 셀당 m. 첫 목표 이동에는 고정 지도를 사용 | 지도 연결 |

설치된 Jazzy 예제에서 `/cmd_vel`의 `Twist`, `/odom`의 `odom`·`base_footprint`와 bridge의 메시지 전달을 확인했다. 초기 TMR bridge는 예제의 RELIABLE/VOLATILE을 출발점으로 삼는다. 지도 `/map`과 고정 변환 `/tf_static`은 RELIABLE/TRANSIENT_LOCAL로 발행해 늦게 접속한 RViz도 받을 수 있게 한다. `/imu/data`와 `laser_frame`은 TMR에서 사용할 이름이다. bridge에서 ROS와 Gazebo 양쪽 토픽 이름을 명시하고, 센서 메시지의 `frame_id`를 실제 TF 프레임과 대조한다. [예제 실행 기록](../docs/progress/2026-11-20_progress.md#ubuntu-ros-2-환경과-turtlebot3-목표-이동-확인) · [Jazzy Odometry 메시지 정의](https://github.com/ros2/common_interfaces/blob/jazzy/nav_msgs/msg/Odometry.msg)

## 좌표계와 발행 주체

`base_footprint`는 로봇을 바닥 평면에 투영한 주행 기준이고, `base_link`는 차체와 함께 움직이는 기준이다. 두 프레임의 축은 앞 `+X`, 왼쪽 `+Y`, 위 `+Z`로 잡는다. 첫 평면 월드에서는 둘 사이를 고정 조인트로 두고, 높이와 센서 설치 위치는 모델을 작성할 때 정한다. `odom → base_link`는 `base_footprint`를 거쳐 얻는다. 이 구조는 프로젝트의 실물 ROS bridge 구상에도 적혀 있는 `odom → base_footprint`와 맞는다. [ROS 좌표계 규약](https://github.com/ros-infrastructure/rep/blob/master/rep-0105.rst#coordinate-frames) · [프로젝트 ROS bridge 경로](../01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md#future-ros2-bridge-path)

```text
map
└── odom                AMCL
    └── base_footprint  Gazebo 차동 구동과 ros_gz_bridge
        └── base_link   robot_state_publisher
            ├── laser_frame
            └── imu_link
```

| TF | 발행 주체 | 사용 시점 |
| --- | --- | --- |
| `odom → base_footprint` | 바퀴 모드는 `tmr_drive_bridge`, EKF 모드는 `ekf_filter_node`가 `/tf`에 전달 | EKF 모드에서 브리지의 원래 차체 변환은 별도 토픽 `/wheel/tf`로 전달 |
| `base_footprint → base_link`, `base_link → laser_frame`, `base_link → imu_link` | `robot_state_publisher`가 URDF 고정 조인트를 `/tf_static`에 발행 | 차체·센서 모델을 띄울 때 |
| `map → odom` | AMCL이 LiDAR 스캔과 지도로 계산해 `/tf`에 발행 | 고정 지도와 자기 위치 추정을 연결할 때 |

각 자식 프레임에는 부모 하나를 지정하고, 같은 변환은 발행 주체 하나가 담당한다. 구동 관절의 동적 변환은 `robot_state_publisher`가 `/joint_states`를 받아 갱신한다.

기본 주행에서 RViz의 Fixed Frame은 `odom`을 쓴다. 고정 지도 주행에서는 `map`으로 전환하고, AMCL의 `base_frame_id`는 `base_footprint`, Nav2의 `robot_base_frame`은 `base_link`를 사용한다. Nav2의 로봇 외곽 다각형은 차체 치수를 정한 뒤 `base_link` 기준으로 작성한다. [Nav2 AMCL 변환 발행](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_amcl/src/amcl_node.cpp#L953)

## 시간과 데이터 확인

- 시뮬레이션 노드는 `use_sim_time: true`로 `/clock`을 사용한다. Gazebo에서 생성한 `/odom`, `/scan`, `/imu/data`, 동적 TF의 시각을 bridge가 유지한다. 센서 검증에서는 프레임 이름과 측정 시각을 확인하고, 이용 가능한 TF로 측정 시점의 좌표를 변환할 수 있는지 확인한다. 월드를 재시작해 시간이 역행하면 새 시험으로 기록한다.
- `/cmd_vel`의 `Twist`는 헤더가 없는 메시지다. 첫 주행 시험은 유한한 속도 입력과 명시적인 0 명령을 사용한다. 입력 유실에 따른 정지는 후속 시험에서 마지막 명령을 수신한 시각을 기준으로 검증한다. 수신 간격과 속도 상한은 주행 모델과 시험 조건을 정할 때 기록한다.
- Gazebo가 보고하는 오도메트리는 Nav2와 RViz에 사용한다. Gazebo 월드에서 읽은 모델 위치는 주행 결과를 평가할 때 사용한다. 센서의 발행률, 공분산과 지연은 해당 센서를 연결한 뒤 측정한다.
- 시뮬레이션 런치는 전용 ROS 도메인과 Gazebo Transport 파티션에서 실행한다. 실물 연동 런치는 실물 센서와 주행 브리지를 별도 구성으로 실행한다. 이 인터페이스의 속도 단위와 프레임 이름은 상위 계층을 연결할 때 재사용한다.

## 단계별 확인 기준

| 단계 | 확인 결과 |
| --- | --- |
| SIM-02 모델 | RViz에서 `base_footprint`, `base_link`와 센서 프레임이 연결된다. 센서 위치·차체 치수·관성의 근거와 가정을 기록한다. |
| SIM-03 기본 주행 | 전진·후진·좌우 회전에서 `/cmd_vel`의 부호와 모델의 움직임이 일치한다. 0 명령 후 시뮬레이터에서 정지하며 `/odom` 속도가 0으로 수렴한다. `/odom`의 두 프레임과 동적 TF의 일치를 확인한다. |
| 센서·지도 연결 | RViz에서 LiDAR 스캔이 지도와 맞고, 초기 위치 지정 후 AMCL의 `map → odom`과 전체 TF 경로가 연결된다. |
| 첫 Nav2 목표 이동 | RViz에서 찍은 한 목표가 `SUCCEEDED`로 끝나고 모델이 정지한다. 목표·종료 좌표, 최종 위치 오차, 정지 여부를 저장한다. 목표 허용 오차는 Nav2 설정에서 기록한다. |

`tmr_description`은 Jazzy에서 빌드했고 `check_urdf`로 링크 구조를 확인했다. 설치된 launch를 도메인 85에서 실행해 `/robot_description`, 좌우 `/joint_states`, `base_footprint` 기준 다섯 TF의 위치와 RViz의 모델 렌더링을 확인했다. [검증 진행 기록](../docs/progress/2026-11-20_progress.md#tmr-첫-차체-모델-sim-02)
