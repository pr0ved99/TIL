# ROOM-02에서 실물 로봇으로 첫 목표에 도착하기

**1/3 마감**　[측정 범위와 다음 확인](../../../docs/verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)　실제 전진 후 위치는 독립적으로 재지 못했다. 실물 목표 송신 전에 [조작기](ros2_turn.py#L69-L86)의 USB 의존성과 무선 데이터 단절 처리를 PC에서 검증한다.

**1/2 · [ROOM-02 목표 접근 검증](../../../assets/logs/sensor_design/2027-01-02_nav2_approach/README.md)**　[50개 경로 비교](../../../assets/logs/sensor_design/2027-01-02_nav2_approach/compare.html)에서 이전 MPPI의 7/15와 RPP 전방 45 cm 후보의 15/15를 대조했다. 동일 판정은 Nav2 성공, 모형 30 mm와 0.12 rad 이내, 정지·반납이다. [PC 실행기](room_motion.py)의 `pursuit45`만 [RPP 설정](room_pursuit.yaml)을 전방 45 cm·내부 반경 15 mm로 적용하고 내부 취소 결과를 100 ms까지 기다린다. `RELEASE` 송신과 DV1 유효시간은 유지한다. 다음은 실제 위치·경계와 수동 정지 거리 확인이다. 실물 Nav2 송신은 잠겨 있다.

**1/2 · [출발 방향 5종 비교](../../../assets/logs/sensor_design/2027-01-02_nav2_heading/README.md)**　[가중치 4의 경로와 정지점](../../../assets/logs/sensor_design/2027-01-02_nav2_heading/compare.html)을 회차별로 비교할 수 있다. 기준과 ±5°, ±10°에서 각 3회씩 PC에서 실행했다. 15회 중 Nav2 도착 9회, 모형 30 mm 이내 7회다. +5°와 +10°의 6회는 TIME_LIMIT으로 정지했으며 반납은 미확인이다. 기본값은 유지한다.

**1/2 · [이동 중 Nav2와 DV1 연결](../../../assets/logs/sensor_design/2027-01-02_nav2_dv1_motion/README.md)**　[실행기](nav2_motion.py)와 두 보드 모형에서 정지 및 제어권 반납 8건을 확인했다. [경로와 오차 비교](../../../assets/logs/sensor_design/2027-01-02_nav2_dv1_motion/compare.html)에서 기본 설정의 진행 중단과 방향 보정 후보 3회를 비교할 수 있다. 실측 출발점에서 후보의 모형 오차는 28.35~29.61 mm였다. 실물 명령은 보내지 않았다.

**1/2 · [실시간 C1 비용 지도와 RViz](../../../assets/logs/sensor_design/2027-01-02_room02_rviz/README.md)**　[화면](../../../assets/logs/sensor_design/2027-01-02_room02_rviz/rviz.png)과 [좌우 목표 속도](../../../assets/logs/sensor_design/2027-01-02_room02_rviz/preview.png)를 저장했다. 정지 실측에서 경로점 22개, 속도 목표 10건 후 PC 취소를 확인했다. 로봇에는 주행 명령을 보내지 않았다. [PC 재현](../../../assets/logs/sensor_design/2027-01-02_room02_rviz/replay/README.md)에는 21시 55분 자료를 쓴다.

**1/2 · [USB선을 고정한 정지 비교](../../../assets/logs/sensor_design/2027-01-02_room02_cable/README.md)**　[전후 비용 지도](../../../assets/logs/sensor_design/2027-01-02_room02_cable/comparison.png)에서 오른쪽 장애물 칸이 사라졌다. C1을 그대로 반영하고 출발 비용 136·138, 경로점 24개, 속도 목표 10건 뒤 취소까지 확인했다. PC 재생이며 실물 구동은 없었다.

**1/2 · [C1을 비용 지도에 반영](../../../assets/logs/sensor_design/2027-01-02_room02_obstacles/README.md)**　PC에서 두 녹화 모두 출발 오른쪽의 근거리 반사점이 계획 반경 안에 들어왔다. 경로 거절 208, SET 0건. [그림](../../../assets/logs/sensor_design/2027-01-02_room02_obstacles/comparison.png)에서 해당 위치를 확인할 수 있다. 사용자가 해당 위치의 USB선을 확인했다.

**1/2 · [ROOM-02 실시간 정지 센서와 Nav2](../../../assets/logs/sensor_design/2027-01-02_room02_live/README.md)**　C1·휠·IMU·EKF를 받으면서 PC에서 경로점 22개, 좌우 목표 10건과 취소를 확인했다. 구동 송신은 없었다. 이 시점에는 정적 지도와 팽창만 사용했다.

**1/2 · [Nav2 센서 유실 처리](../../../assets/logs/sensor_design/2027-01-02_nav2_sensor_loss/README.md)**　PC에서 C1·EKF·휠·IMU 입력을 각각 끊었다. 새 속도가 들어와도 SET을 차단하고 RELEASE 생성과 목표 취소를 확인했다. 별도 보드 모형에서 정지와 제어권 반납을 대조했다. 실물 송신은 없었다.

**1/2 · [현 설치판 정지 스캔과 ROOM-02 비교](../../../assets/logs/sensor_design/2027-01-02_room02_stationary/README.md)**　실물에서 받은 스캔 120개 중 초기 12개를 제외한 108개의 유효점 97.23%가 지도 점유 칸 중심 10 cm 이내였다. 같은 기록의 PC 경로점 25개와 SET 10건, 취소까지 확인했다.

**1/2 · [기존 ROOM-02에서 명령 미리보기](../../../assets/logs/sensor_design/2027-01-02_nav2_room_preview/README.md)**　이전 정지 기록으로 경로점 28개와 좌우 목표 10건, 취소를 확인했다. 실제 로봇에는 보내지 않았다.

**1/2 · [Nav2 목표와 속도 입력 연결](nav2_input.md)**　로컬 ROS 2에서 목표 핸들과 Twist·TwistStamped를 DV1 세션에 연결했다. 저장한 모의 주행 10건의 SET 1,058건을 대조했다. 기존 송신기의 실물 명령 경로는 그대로다.

**1/2 · [카펫 전후진과 출력 종료 비교](../../../assets/logs/sensor_design/2027-01-02_common_drive/straight_stop/README.md)**　[그래프](../../../assets/logs/sensor_design/2027-01-02_common_drive/straight_stop/compare.html)에서 앞뒤 방향을 바꿔 보면서 각 표본을 확인할 수 있다. 500 CPS 요청에서 마지막 1초 좌우 평균은 전진 624.8, 후진 633.9 CPS였다. 차체의 실제 정지 거리는 미측정이다.

**1/2 · [ROS 2 지면 주행의 60 cm 목표 재확인](../../../assets/logs/sensor_design/2027-01-02_nav2_travel/README.md)**　[수정 전후 그래프](../../../assets/logs/sensor_design/2027-01-02_nav2_travel/compare.html)에서 STM32 시험 거리 제한으로 약 18 cm에 멈춘 두 기록과 변경 후 두 기록을 비교한다. 변경 후에는 두 번 모두 Nav2 도착과 제어권 반납을 확인했다. 목표 도착은 PC 모의 시험 결과다. 이후 STM32 Run과 [USB 기동](../../../assets/logs/sensor_design/2027-01-02_dv1_ground_usb/README.md)을 확인했다. 변경 후 실물 주행은 남아 있다. 새 기록은 `analyze_nav2_session.py --travel`로 검증한다.

**1/2 · [Nav2 목표와 DV1 제어권](../../../assets/logs/sensor_design/2027-01-02_nav2_session/README.md)**　PC에서 STM32·ESP32 제어 코드를 연결했다. 15 cm 목표는 두 번 도착했다. 60 cm에서는 기존 2,100카운트 제한으로 약 18 cm에서 멈췄다. [비교 그래프](../../../assets/logs/sensor_design/2027-01-02_nav2_session/compare.html)에서 정상 도착·취소·진행 실패·거리 제한을 비교한다. 실물 송신과 펌웨어 변경은 없다.

**1/2 · [Gazebo에서 DV1의 500 CPS 제한으로 60 cm 목표 주행](../../../assets/logs/sensor_design/2027-01-02_nav2_dv1_loop/README.md)**　기존 10초·50 cm 진행 조건은 429 mm를 주행한 뒤 오류 105로 종료됐다. 모의 진행 거리를 20 cm로 바꾸자 3/3회 도착했다. [거리와 마지막 속도 비교](../../../assets/logs/sensor_design/2027-01-02_nav2_dv1_loop/compare.html)에서 중단 회차와 기존 속도 조건도 볼 수 있다. 아직 실물 전송은 없다.

**1/2 · [Nav2 60 cm 명령을 DV1에 재생](../../../assets/logs/sensor_design/2027-01-02_nav2_dv1/README.md)**　[속도 비교 그래프](../../../assets/logs/sensor_design/2027-01-02_nav2_dv1/compare.html)에서 원본과 500 CPS 제한을 거친 목표를 비교한다. 여섯 기록을 두 시간축으로 재생해 STM32 적용 순번과 정지·반납을 확인했다. 다음은 달라진 속도를 Gazebo에 반영해 도착 오차와 소요 시간을 비교하는 작업이다.

**1/2 · [통합 조작기 D키 해제](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_17/README.md)**　17차 카펫 우회전에서 5초 상한 전에 D를 놓아 출력을 종료했다. 정지와 PC 제어권 반납, 재출발 없음을 확인했다.

**1/2 · [통합 수동 조작기](ros2_manual.md)**　W·A·S·D, 방향키, 마우스로 전진·후진·제자리 좌우 회전을 선택한다. 기본 실행은 송신 없는 미리보기다. 네 방향 모두 PC에서 확인했고 카펫에서 [우회전](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_12/README.md), [좌회전](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_13/README.md), [전진](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_forward_14/README.md), [후진](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_reverse_15/README.md)을 각각 한 번 확인했다.

**12/31 · Gazebo**　[Nav2 위치 허용 반경 50·30 mm 비교](../../../assets/logs/sensor_design/2026-12-31_drive_goal30/README.md) · [거리와 감속 그래프](../../../assets/logs/sensor_design/2026-12-31_drive_goal30/compare.html)　[실행기](goal60.py)에 `--xy-mm 30`을 주면 새 설정 파일을 만들고 서버의 응답을 확인한 뒤 목표를 전송한다. 기본값은 50 mm다. [판독기](compare_goal60.py)는 양쪽 모두 50 mm 기준으로 평가한다. 새 설정의 가상 차체 오차 중앙값은 25.21 mm였다.

**12/31 · [저장 자료 대조](../../../assets/logs/sensor_design/2026-12-31_drive_odometry/README.md)**　엔코더 순변화는 USB·무선에서 17건 모두 같았다. 4차 무선 자이로 공백은 최대 300 ms다. [그래프](../../../assets/logs/sensor_design/2026-12-31_drive_odometry/compare.html)에서 누락 시점을 확인할 수 있다.

**12/31 · [EKF 추정 궤적](../../../assets/logs/sensor_design/2026-12-31_drive_ekf/README.md)**　시각 기준별 최종 위치 차이는 최대 0.010 mm였다. 2초 우회전 영상과 EKF의 중심 변위 차이는 약 13 mm로 남았다. [기준점 재측정](../../../assets/logs/sensor_design/2026-12-31_drive_reference/README.md)으로 바뀐 값은 약 0.07 mm다. 12월 14일 LiDAR 동시 기록은 별도 사례다.

**12/31 · [ROOM-02와 별도 주행 기록 비교](../../../assets/logs/sensor_design/2026-12-31_drive_room/README.md)**　[19회차 지도](../../../assets/logs/sensor_design/2026-12-31_drive_room/compare.html)에서 마지막 16개 스캔은 AMCL 보정 후 97.40%가 일치했다. 거울과 가림막 표시 부근의 1,236~1,251번은 44.09%였다. [89회차 가상 경로 대조](../../../assets/logs/sensor_design/2026-12-31_drive_route/README.md)에서 최저 일치 구간까지 거리는 최소 1.92 m였다. [지점별 비교](../../../assets/logs/sensor_design/2026-12-31_drive_route/compare.html)에서 지정 목표와 비슷한 방향으로 접근한 기록은 가장 가까운 것도 34.5 cm 떨어졌다. 실물 절대 위치와 정지 여유는 아직 확인하지 못했다.

**12/31 · Gazebo**　[60 cm 목표 주행](../../../assets/logs/sensor_design/2026-12-31_drive_goal60/README.md) · [회차별 비교](../../../assets/logs/sensor_design/2026-12-31_drive_goal60/compare.html)　[목표 선정](goal_selection.md) · [실행](goal60.py) · [판독](analyze_goal60.py). 세 번 모두 Nav2가 도착했고 두 번은 가상 차체 중심이 목표에서 50 mm 이내에 멈췄다. 2차는 50.096 mm였다. 기존 89회차의 PC 모의 수신기는 이번 비교에 연결하지 않았다.

**12/31 · [ROS 2 단독 우회전 실측](../../../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[공통 PI 4단계](common_drive.md)에서 시간 종료와 정지를 확인했다. [PC 수신 처리](ros2_drive.md) 수정 후 5차에서 정상 반납까지 확인했다. 6·7차는 feedback 정지 후 추가 PWM이 없었다. 8차는 버튼 해제 후 정상 정지와 반납을 확인했다. 9차는 ROS 2 제어 소켓 종료 후 정지와 재출발 없음을 확인했다. 사용자가 조작한 시험이며 Nav2 자율주행은 아직 보류다.

**12/30 · [범용 주행 UART 형식 초안](drive_wire.md)**　[BEGIN 저장본](../../../03_Firmware/shared/drive_begin.h)으로 시작 메시지 세 건을 대조했다. [SET 저장본](../../../03_Firmware/shared/drive_set.h#L21-L53)으로 [기존 목표 337쌍](../../../assets/logs/sensor_design/2026-12-30_common_drive/README.md)을 두 주체별로 89바이트씩 변환해 확인했다. [END 저장본](../../../03_Firmware/shared/drive_end.h)과 [FEEDBACK 저장본](../../../03_Firmware/shared/drive_feedback_wire.h)으로 종료 요청 10건과 회신 1,237건을 대조했다. [전후 비교](../../../03_Firmware/tests/common_drive/wire_common.md)에서 설정별 1,931건이 모두 일치했다. 다음은 수신 형식과 CRC 검사다. 실제 두 보드는 기존 TRK183이다.

**12/29 · [ROS 2 명령·정지 경로 대조](command_path.md)**　ROOM-02의 Nav2는 Gazebo와 PC 모의 수신기까지 연결된다. 실물 TRK183은 전용 시험 명령을 받는다. PC에서 양방향 UART가 끊기면 STM32가 마지막 유효 요청 300 ms 뒤 출력을 끄고 ESP32에는 정지 미확인이 남았다. 이후 브라우저와 공유하는 범용 입력으로 개발 방향을 정했다. 실물 목표 전송은 보류한다.

**12/29 · [카펫 직진 9%·2초와 종료 사유 검증](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/README.md)**　영상 전진량 약 42.7 mm, 엔코더 환산 42.74 mm다. STM32의 시간 종료와 두 번의 정지 보고를 확인했다. 최대 전진점까지 남은 거리는 마지막 점등 기준 1.92 mm, 첫 소등 기준 0.93 mm다. 촬영 간격 33.3 ms와 절대 시차의 영향이 있어 실물 Nav2 제동 여유로 쓰지 않는다. 이후 [명령 취소·통신 유실·정지 경로](command_path.md)를 대조했다.

**12/29 · [TRK183 영상 시각 대조](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/video_sync/README.md)**　카펫 우회전 두 건에서 점등 경계로 예측한 출력 종료 구간과 실제 소등 구간이 겹쳤다. 영상과 STM32 기록의 구동 시간 차이는 +30·0 ms였다. 이후 위의 저속 직진에서 종료 후보 프레임별로 추가 전진량을 대조했다. 절대 시차와 제동 여유가 미확정이라 실제 Nav2 목표 전송은 보류한다.

**12/29 · [직진 영상의 표시등과 최대 전진점](../../../assets/logs/sensor_design/2026-12-29_straight_stop/README.md)**　기존 카펫 직진 두 건 모두 빨간 표시등 신호가 절반 아래로 떨어진 다음 프레임에서 가장 멀리 나갔다. 기준을 한 장 앞당기면 추가 전진량이 1 mm 넘게 바뀐다. 당시 영상만으로 STM32 정지 결정 시각을 확정할 수 없었다.

**12/29 · [실측 기록 21건으로 오도메트리 재생](../../../assets/logs/sensor_design/2026-12-29_track_odometry/README.md)**　직진 2건의 엔코더 환산과 영상 전진량 차이는 0.23·0.81 mm였다. 카펫 회전 18건의 엔코더와 자이로 방향은 일치했다. 이후 [고정 영상 대조](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pivot_video/README.md)에서 2초 우회전은 영상 38.98°, 엔코더 39.10°, 자이로 39.02°였다. 중심 이동량 차이가 남아 궤간은 유지한다.

**12/29 · 속도 유지 성능은 실물 Nav2 목표 주행 중에 평가한다.** [카펫 우회전 2초 실측](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_fixed15_right/README.md)은 비교 자료로 남긴다. 별도 PI 튜닝을 먼저 진행하지 않는다. 목표 주행 중에는 각 궤도의 목표 속도가 일정한 구간에서 실제 속도의 평균 오차와 변동을 확인하고, 가감속 구간은 구분한다. 지면 회전·정지 거리와 오도메트리 등 기존 실물 검증 순서는 유지한다.

**12/27 · [검증 67](../../../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　C-49c 및 좌우 공중 단측 전진·정지까지 확인했다. 지면 회전·정지와 실제 odom을 확인하기 전까지 실물 목표 전송은 보류한다.

**12/23 재개 기준**　공중 우회전 기본 동작을 확인했다. [지면 우회전](../../../assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)에서 기동 후 유지가 되지 않아 [쉴드 계측](../../../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md)을 먼저 진행했다. 지면 회전·정지 거리를 확보하기 전까지 실제 목표 전송은 보류한다.

2026-12-21 기준. 첫 목표는 사용자가 RViz에서 방 안쪽의 가까운 한 점을 지정하고, 실제 로봇이 스스로 이동해 그 지점에 멈추는 것이다. PCB 1장 검증은 병행한다. P 제어 전용 조종 화면과 추가 게인 비교는 뒤로 옮겼다.

[검증 59](../../../docs/verification/59_Pivot_PI_2026-12-21_ko.md) · [일자별 계획](../../../docs/plans/2026-11-27_TMR_Daily_Plan_ko.md)

## 개발 순서와 개선 보고서

1. **기본 동작**. 159 화면의 우회전 D에서 공중 좌측 전진·우측 후진·정상 정지를 확인했다. 미출발, 반대 방향, 중단이나 정지 이상은 사유를 먼저 확인한다. 공중에서 양쪽이 돈 기록만으로 지면 회전각을 판정하지 않는다.
2. **실물 첫 도착**. 지면 회전과 실제 정지 거리, 오도메트리, ROS 2의 엔코더·IMU·LiDAR 및 위치 추정, 명령과 정지 경로를 검증하고 실물 Nav2 목표 도착까지 연결한다. 안전과 진행을 막는 문제를 우선 해결한다.
3. **기준 주행과 개선**. 첫 도착 후 설정과 버전을 고정하고 출발 자세, 목표, 바닥, 배터리 조건, 경로와 실패한 시도까지 기록한다. 이후 모터 특성과 PI·PID 보정을 검토한다. 같은 조건으로 반복한 결과에서 목표 위치 오차, 경로 이탈, 속도·회전각 오차, 소요 시간과 성공률을 비교해 보고서를 작성한다.

## 지금 확인한 범위

- [카펫 우회전 중단 사유 PC 대조](../../../assets/logs/sensor_design/2026-12-21_sensor_link_168/README.md)에서 PI 연결 직전 출발 실패 시 어느 쪽인지 누락되는 경로를 재현했다. 첫 실측의 정확한 사유는 미확정이다. 임시 수정은 PC에서만 검증했다.
- [카펫 우회전 두 시도](../../../assets/logs/sensor_design/2026-12-21_sensor_link_167/README.md) 모두 PI 보정 보고 0회로 끝났다. 첫 건은 중단 사유 검증 실패, 두 번째는 양쪽 출발 실패다. 지면 회전각 측정에 앞서 출발 단계와 중단 기록을 확인한다.
- [복구 후 공중 우회전 1건](../../../assets/logs/sensor_design/2026-12-21_sensor_link_166/README.md)은 5초를 완료했다. 누적 차이는 최대 30카운트, 정지 후 7카운트였다.
- [공중 우회전 후속 5건](../../../assets/logs/sensor_design/2026-12-21_sensor_link_164/README.md) 모두 편차 중단을 임시 해제한 상태에서 완주했다. 첫 시도는 294카운트 차이가 남았다. [165회차](../../../assets/logs/sensor_design/2026-12-21_sensor_link_165/README.md)에서 D 예외를 삭제하고 원래 빌드와 일치함을 확인했다. 실제 지면 회전각은 미확인이다.
- [공중 우회전 3건](../../../assets/logs/sensor_design/2026-12-21_sensor_link_163/README.md) 모두 왼쪽 선행으로 중단했다. 한 건은 오른쪽이 후진 2카운트에서 멎었고 두 건은 PI 보정 중에도 좌우 차이가 커졌다. 당시에는 지면 회전을 보류했다.
- [실측 10건](../../../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md)에서 공중 좌회전 출발을 확인했다. 오른쪽이 속도 유지 구간에서 평균 31.4카운트 더 돌았다. [왼쪽 후진 기본 듀티 +4‰](../../../assets/logs/sensor_design/2026-12-21_sensor_link_162/README.md)는 PC에서만 비교했다.
- [144회차 제자리 회전 측정안](../../../assets/logs/sensor_design/2026-12-21_sensor_link_144/README.md). 18·25회차의 엔코더·EKF·라이다 각도는 서로 달랐다. 좌우 지면 회전각과 중심 이동의 고정 영상 측정은 남아 있다.
- [143회차 카펫 주행 두 건 비교](../../../assets/logs/sensor_design/2026-12-21_sensor_link_143/README.md) · [그래프](../../../assets/logs/sensor_design/2026-12-21_sensor_link_143/distance143.pdf). 400 CPS·5초에서 추가 영상 약 155 mm, 엔코더 환산 154.0 mm다. 두 건 모두 첫 1초에 목표 대비 회전량 부족의 절반가량이 발생했다. 저장 영상은 모두 30 fps다.
- [142회차 카펫 고정 영상 대조](../../../assets/logs/sensor_design/2026-12-21_sensor_link_142/README.md) · [그래프](../../../assets/logs/sensor_design/2026-12-21_sensor_link_142/distance142.pdf). 양쪽 목표 400 CPS·5초 한 건에서 실제 전진량 추정 약 153 mm, 엔코더 환산 152.7 mm, 로봇 왼쪽으로 약 1~2 mm였다. 정지 거리와 비상정지 성능은 미측정이다.
- [141회차 지면 직진 거리와 쏠림 측정안](../../../assets/logs/sensor_design/2026-12-20_sensor_link_141/README.md) · [저장 자료 15건](../../../assets/logs/sensor_design/2026-12-20_sensor_link_141/runs.csv). 정상 완료 14건, 중단 1건이다. 엔코더로 궤도 회전량을 확인했다. 고정 영상과 비교할 판독 절차를 정했다. 정지 거리에는 정지 결정 시각과 영상을 연결할 근거도 필요하다.
- [140회차 카펫 직진 PI](../../../assets/logs/sensor_design/2026-12-20_sensor_link_140/README.md). 양쪽 목표 400 CPS·5초, 누적 보정 상한 +12‰에서 세 건 모두 완료했다. 속도 개선은 확인되지 않았다.
- [132회차 대리석·카펫 400 CPS](../../../assets/logs/sensor_design/2026-12-20_sensor_link_132/README.md) · [그래프](../../../assets/logs/sensor_design/2026-12-20_sensor_link_132/ground132.pdf). 바닥별 3건 모두 정지까지 보고했다. 10% 도달은 없었다. 카펫의 목표 대비 평균 절대 오차는 500 CPS 때 14.6%에서 11.4%로 줄었고, 같은 시점의 좌우 속도 차이는 32.3에서 37.3 CPS로 늘었다.
- [129회차 PI 출력 제한 분석](../../../assets/logs/sensor_design/2026-12-20_sensor_link_129/README.md) · [그래프](../../../assets/logs/sensor_design/2026-12-20_sensor_link_129/response.pdf). 카펫에서 총 102개 중 51개가 10%를 넘게 계산돼 제한됐다. 후속 비교에서 직진 400 CPS를 측정했다. ROOM-02의 전체 속도 제한은 변경하지 않았다.
- [128회차 대리석·카펫 비교](../../../assets/logs/sensor_design/2026-12-20_sensor_link_128/README.md) · [그래프](../../../assets/logs/sensor_design/2026-12-20_sensor_link_128/ground128.pdf). 125 설치판에서 바닥별 3건 모두 정지까지 보고했다. 목표 500 CPS에서 10% 상한에 닿은 비율은 대리석 28.4%, 카펫 54.9%였다.
- [127회차 공중 직진 PI](../../../assets/logs/sensor_design/2026-12-20_sensor_link_127/README.md) · [그래프](../../../assets/logs/sensor_design/2026-12-20_sensor_link_127/air127.pdf). 125 화면에서 저장한 3건이 모두 2초 전진과 정지 확인을 마쳤다. 첫 회는 USB와 사용자 확인만 있다. 지면 중단 원인은 아직 확인하지 못했다.
- [126회차 두 보드 다운로드와 준비 잠금](../../../assets/logs/sensor_design/2026-12-20_sensor_link_126/README.md). USB 전원에서 125 화면과 비상정지·좌우 0, 준비 잠금을 확인했다. 구동 전원은 분리했다.
- [125회차 함수별 교체 코드](../../../03_Firmware/tests/ground_output_125/README.md) · [PC 검사](../../../assets/logs/sensor_design/2026-12-20_sensor_link_125/README.md). 2초 경계에서 정상 정지와 출력 오류를 구분했다. 저장본 PC·Chrome 76건과 좌우 PI 비교 10건이 통과했다.
- [124회차 카펫과 대리석 비교](../../../assets/logs/sensor_design/2026-12-20_sensor_link_124/README.md) · [카펫 그래프](../../../assets/logs/sensor_design/2026-12-20_sensor_link_124/carpet124.pdf). 두 바닥에서 저장한 각 3건은 2초 구동 후 정지까지 확인했다. 카펫은 평균 좌 439.0·우 435.6 CPS, 상한 도달률 51.0%였다.

- [123회차 대리석 직진 PI 실측](../../../assets/logs/sensor_design/2026-12-20_sensor_link_123/README.md) · [그래프](../../../assets/logs/sensor_design/2026-12-20_sensor_link_123/marble123.pdf). 저장 3건은 2초 완료, 평균 좌 475.2·우 468.5 CPS였다. 다른 시도의 출력 관련 중단 원인은 미확인이다.

- [122회차 배터리 단독 연결](../../../assets/logs/sensor_design/2026-12-20_sensor_link_122/README.md). 두 보드 USB를 분리하고 E5V 구성으로 119 화면과 비상정지·준비 잠금을 확인했다. 모터 구동 없이 종료했다.
- [121회차 공중 전진과 PC 저장](../../../assets/logs/sensor_design/2026-12-20_sensor_link_121/README.md) · [속도와 출력](../../../assets/logs/sensor_design/2026-12-20_sensor_link_121/air121.pdf). 첫 회는 중단됐고 이후 두 번은 양쪽 500 CPS로 최대 2초 전진을 완료했다. 저장한 보정 34쌍이 PC 계산과 일치했다.
- [120회차 다운로드와 화면 잠금](../../../assets/logs/sensor_design/2026-12-20_sensor_link_120/README.md). 두 보드에 119회차를 올리고 모터 전원 분리 상태에서 공중 확인·500 CPS·2초와 준비 잠금을 확인했다.
- [119회차 함수별 입력 안내](../../../03_Firmware/tests/ground_pi_119/README.md) · [PC 검사와 기록 판독](../../../assets/logs/sensor_design/2026-12-20_sensor_link_119/README.md). 직진 PI 500 CPS 2초 모드의 저장본과 두 보드 빌드를 확인했다. 이때는 지면 주행 전이었다.
- [118회차 대리석·카펫 시험 설계](../../../assets/logs/sensor_design/2026-12-20_sensor_link_118/README.md) · [비교표](../../../assets/logs/sensor_design/2026-12-20_sensor_link_118/surfaces.csv). 각 바닥의 출발과 500 CPS 추종을 같은 조건에서 관찰한다. 배터리 단독 운용 시 종료 전에 PC로 기록을 넘기는 형식을 검토했다. 첫 대리석 실측은 123회차에 기록했다.
- [117회차 지면 PI 직진과 정지 시험안](../../../assets/logs/sensor_design/2026-12-20_sensor_link_117/README.md). 좌우 500 CPS로 최대 2초, 출발 9%·각 10% 상한을 제안했다. 정지 결정부터 차체가 실제 멈출 때까지 영상으로 재는 방법과 양쪽 동시 중단 조건을 정했다. PC에서 과거 기록을 대조했고 이후 119회차에 전용 모드를 구현했다.
- [116회차 가변 목표 PI 공중 실측](../../../assets/logs/sensor_design/2026-12-20_sensor_link_116/README.md) · [실측 그래프](../../../assets/logs/sensor_design/2026-12-20_sensor_link_116/tracking.pdf). 5초 전진 후 정지했다. 좌우 목표가 바뀐 뒤 첫 100 ms 구간에서 더 빠른 쪽이 바뀌었다. 오른쪽 230 CPS를 적용한 한 구간의 평균은 260 CPS였다. 경로 구간 평균 절대 오차는 좌 20.8·우 23.5 CPS다.
- [113회차 가변 목표 PI 설계](../../../assets/logs/sensor_design/2026-12-20_sensor_link_113/README.md) · [5초 시간표와 확대도](../../../assets/logs/sensor_design/2026-12-20_sensor_link_113/profile.pdf). 준비 후 마지막 2.403초에 143~172번을 원래 시간 간격으로 읽는다. 230 CPS가 계산 시점 사이에 지나갈 수 있어 시험 완료와 저속 응답을 구분한다. 114회차에 구현하고 115회차에 다운로드와 준비 잠금을 확인했다.
- [112회차 연속 목표 비교](../../../assets/logs/sensor_design/2026-12-20_sensor_link_112/README.md)에서 ROOM-02 도착 경로의 이동 명령 172건을 100 ms 간격으로 읽었다. 좌우 목표 변화량을 각자 ±15 CPS로 제한한다고 가정하면 최신 목표를 그대로 쓸 때보다 회전 방향 전환 요청이 200~300 ms 더 늦어진다. [계산 시작 시점 조절](../../../assets/logs/sensor_design/2026-12-20_sensor_link_112/timing.html) · [PDF](../../../assets/logs/sensor_design/2026-12-20_sensor_link_112/timing.pdf)
- [110·111회차 공중 실측](../../../assets/logs/sensor_design/2026-12-20_sensor_link_111/README.md)에서 107회차 펌웨어로 왼쪽 500 유지와 오른쪽 280·230 CPS 감속을 각각 세 번 완료했다. 감속 후 오른쪽은 평균 276.1·221.7 CPS였다. 109회차에서 한 번 발생한 상태 수신 지연 원인은 미확인이다.
- [105회차 좌우 독립 PI 실측](../../../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md)에서 왼쪽은 500 CPS, 오른쪽은 500에서 320 CPS로 낮추도록 설정했다. 공중 전진 5초 중 첫 엔코더 변화 후 2.0~4.5초 평균은 좌 500.8·우 318.4 CPS였다. 보정 47회 중 양쪽 모두 10% 상한에 닿지 않았다. [실측 그래프](../../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf)
- [103회차 좌우 독립 PI 모의시험](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/README.md)에서 빠른 쪽을 500 CPS로 제한했을 때 필요한 최저 목표는 오른쪽 229.56 CPS였다. 0.1초에 15 CPS씩 낮춰 좌 500·우 320을 유지하는 계산은 12개 조건 모두 측정 자료 범위에 머물렀다. 우 230으로 낮추는 계산에는 동시 구동의 저속 자료가 부족했다. [경로와 감속 그래프](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/forward103.pdf)
- [102회차 전진 PI 500 CPS 실측](../../../assets/logs/sensor_design/2026-12-18_sensor_link_102/README.md)에서 [101회차 소스](../../../assets/logs/sensor_design/2026-12-18_sensor_link_101/README.md)의 5초 시험을 완료했다. 가운데 4초 평균은 좌 507.5·우 500.25 CPS였고 47회 중 10% 도달은 좌 0회·우 1회였다. 공중에서 양쪽 목표가 같은 전진 1회다.
- [100회차 공중 전진 실측](../../../assets/logs/sensor_design/2026-12-18_sensor_link_100/README.md)에서 [99회차](../../../docs/progress/2026-12-18_progress.md)의 12% 양쪽 전진 5초 요청을 완료했다. 가운데 4초 평균은 좌 856.25·우 698.25 CPS였다. 같은 구간의 100 ms별 최솟값은 좌 810·우 620 CPS였다. 양쪽 모두 후보 속도 500 CPS를 넘었다. 고정 출력에서의 속도를 측정한 회차다. 500 CPS를 목표로 둔 공중 PI 결과는 위의 102회차에서 확인했고, 지면 측정은 123회차를 참고한다.
- [98회차 공중 전진](../../../assets/logs/sensor_design/2026-12-18_sensor_link_98/README.md)에서 양쪽 12%를 1초 요청했다. 후반 0.5초는 좌 870·우 562 CPS였다. [97회차 설치판](../../../assets/logs/sensor_design/2026-12-18_sensor_link_97/README.md)의 12% 메뉴는 양쪽 전진에만 쓴다. 전류와 지면 속도는 미측정이다.
- [95회차 좌우 독립 PI 계산](../../../assets/logs/sensor_design/2026-12-17_sensor_link_95/README.md)은 저장된 명령을 PC에서 재생했다. 좌우 목표가 다른 172개에서 회전 방향을 유지했다. 첫 99개를 받은 뒤 7.977초에 느린 쪽이 설정한 범위 아래로 내려가 모의 출력을 껐다. [목표와 모의 응답 그래프](../../../assets/logs/sensor_design/2026-12-17_sensor_link_95/pair_pi_95_ko.pdf)
- [89회차 실시간 연결](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md)에서 ROOM-02 목표에 도착했고 가상 차체의 위치 오차는 2.82 cm였다. 도중 취소와 PC 중단 조건 5개에서 모의 출력이 0으로 돌아왔다. 별도 파이프로 받은 명령을 모의 수신기가 처리했고 Gazebo는 기존 속도 명령으로 움직였다. [도착 경로와 좌우 속도](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/nav2_89_ko.pdf)
- [88회차 공중 전진](../../../assets/logs/sensor_design/2026-12-17_sensor_link_88/README.md)에서 PI의 좌우 평균 속도 차이는 7.25 CPS였다. 실시간 도착 경로의 이동 명령 172개는 전부 좌우 목표가 달랐다. 빠른 쪽을 320 CPS로 제한해 좌우 비율을 유지하면 71개에서 느린 쪽이 현재 시험 메뉴의 최솟값 280 CPS를 밑돈다.

- [29회차](../../../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)에서 가상 로봇은 중앙 목표에 3회 모두 도착했다. 평균 오차 2.85 cm는 가상 차체 중심 기준이다. 실제 출발 위치와 목표는 새로 잡는다.
- [30회차](../../../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)의 도착 1회와 취소 6회를 [31회차 PC 수신기](../../../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)로 재생했다. 이동 입력 844개에서 명령 530개가 나왔다. 7회 모두 마지막에 DISARMED와 좌우 출력 0을 확인했다. 변환·수신 CSV 14개가 보관본과 바이트 단위로 일치했다.
- [도착 주행](../../../assets/logs/sensor_design/2026-12-14_sensor_link_31/results/arrival/conversion.csv)의 명령 169개 모두 좌우 이론 목표 속도가 달랐다. 첫 명령은 왼쪽 33.835, 오른쪽 36.165 mm/s였다. [70회차 빌드](../../../docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)는 공통 목표 하나를 받아 좌우 출력을 따로 보정한다. Nav2가 요청하는 방향 보정을 살리려면 양쪽 목표 속도를 독립적으로 다룰 수 있어야 한다.
- 159회차 당시 화면은 [공통 설정](../../../03_Firmware/shared/ground_pi.def)을 사용한다. 공중 좌회전 출발 보정 GLL5와 지면 직진은 별도 시험이다. [ESP32](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L222)의 `preview_command_locked`는 일반 주행 요청에 `PREVIEW_ONLY`를 반환한다. [STM32](../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)의 `preview_intercept`도 시험 절차 밖의 일반 주행을 차단한다. 위 PC 수신기는 일반 명령 처리 모듈을 분리해 실행한다. 실시간 ROS 명령을 실제 보드로 전송하는 경로는 여전히 닫혀 있다.

## 진행 순서

[목표 지점 선정 기준과 기록 양식](goal_selection.md) · 후보마다 필요한 동작과 성공 기준을 미리 정하고 Gazebo에서 실제 발생한 명령을 확인한다. 89회차의 한 경로에서 빠진 왼쪽 저속·후진·제자리 회전 등은 따로 구분한다.

1. **범용 주행 인터페이스**　[4단계 계획](common_drive.md)에 따라 PC에서 통신 규격과 입력 변환을 맞춘 뒤 두 보드와 브라우저를 연결한다. 아래 구동 전 확인은 4단계 실물 검증에 포함한다.
2. **구동 전 비상정지 입력 확인**　128회차와 134회차에서 종료 후 S0 잠금 신호를 확인했다. 다음 지면 시험 전 모터 전원 미인가 상태에서 물리 잠금과 새 보드 보고를 대조하고 불일치가 남으면 구동을 보류한다. 출력과 시간 상한을 유지하고 실물 Nav2 전송은 계속 차단한다.
3. **실물 주행 준비**　실제 제어 경로의 속도 응답과 정지 동작, ROOM-02 위치 추정과 센서 시각, 시뮬레이션 수용 조건을 확인한다. 신발장 단차 5 cm는 높이이고 표시한 가림막과 실제 바닥 경계는 다를 수 있다. 경계를 확인하고 감독하에 제한 구역에서 저속 수동 주행으로 실제 정지 거리를 측정한다.
4. **첫 실물 도착**　정지 여유가 확보된 평지에서 거울과 단차를 피해 회전이 적은 짧은 경로를 고른다. 출발 전에 도착 허용 오차와 중단 조건을 정한다. Nav2 성공 상태, 실제 차체의 목표 오차, 좌우 출력·속도 0과 실제 정지를 함께 남긴다. 이후 취소·장애물·신호 유실을 포함한 정식 시연으로 확장한다.

[통합 계획의 G4·G6 및 I03·R02~R05](../../../docs/plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md) · [PCB 첫 판정 12/24 예정 및 정식 시연 2/12 기준일](../../../docs/plans/2026-11-27_TMR_Milestone_Deadlines_ko.md)

## PC 재현

프로젝트 루트에서 실행한다. [31회차 재생](check_replay.py)과 [로컬 파이프 검사](check_stops.py)는 일반 주행 명령을 쓰던 `7ccb5ba8`의 C 입력을 로컬 Git에서 임시 디렉터리로 읽는다. 해당 이력이 필요하다. 현재 TRK183의 입력 차단 설정과 당시 설정이 달라 두 검사를 구분한다. 작업 트리와 보관본은 바꾸지 않는다.

```bash
source /opt/ros/jazzy/setup.bash
bench=05_ROS2_Integration/bench/nav2_first_goal
out=$(mktemp -d)
python3 -B "$bench/check_replay.py"
python3 -B "$bench/check_stops.py" "$out/faults"
(cd "$bench" && python3 -B -m unittest discover)
```

재생 결과는 경로 7개의 변환·수신 CSV 14개, 유실 상황 4개와 명령 조합 1개를 합쳐 19개 파일을 원본과 바이트 단위로 비교한다. 로컬 파이프에서는 속도 0·취소·입력 만료·다른 제어자·순번 중복·방향 충돌·송신 프로세스 종료를 검사한다. 모두 출력 0과 종료 후 이동 명령 거부를 확인해야 통과한다.

### 113회차 가변 목표 PI 시험 설계

저장된 경로에서 시간표를 만들고 독립적인 1 ms 단위 대조와 PC 계산 검사를 실행한다. 그래프에는 Matplotlib과 Noto Sans CJK가 필요하다.

```bash
bench=05_ROS2_Integration/bench/nav2_first_goal
out=$(mktemp -d)
python3 -B "$bench/room02_profile.py" "$out"
python3 -B "$bench/plot_room02_profile.py" "$out"
(cd "$bench" && python3 -B -m unittest -v test_room02_profile test_timing test_forward test_pair_pi)
```

[결과 판정과 근거](../../../assets/logs/sensor_design/2026-12-20_sensor_link_113/README.md) · [시간표 계산](room02_profile.py) · [검사](test_room02_profile.py) · [그래프 생성](plot_room02_profile.py)

### 103회차 좌우 독립 목표와 저속 구간 확인

기존 측정 CSV와 저장된 명령으로 계산한다. 아래 출력 경로에는 새 모의 결과만 생성한다.

```bash
bench=05_ROS2_Integration/bench/nav2_first_goal
out=$(mktemp -d)
python3 -B "$bench/test_forward.py"
python3 -B "$bench/replay_forward.py" "$out"
python3 -B "$bench/plot_forward.py" "$out"
```

[전진 목표 계산](forward_pair.py) · [재생 코드](replay_forward.py) · [판정과 한계](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/README.md)

### 95회차 좌우 목표 제어와 정지 재현

저장된 89회차 명령과 66회차 공중 회전 모델을 읽는다. C 계산 대조에는 PC용 GCC를 쓴다. 이 검사는 ROS 노드나 USB를 열지 않는다.

```bash
bench=05_ROS2_Integration/bench/nav2_first_goal
out=$(mktemp -d)
python3 -B "$bench/test_pair_pi.py"
python3 -B "$bench/replay_pair_pi.py" "$out"
python3 -B "$bench/plot_pair_pi.py" "$out"
```

[계산 코드](pair_pi.py) · [단위 검사](test_pair_pi.py) · [모의 재생](replay_pair_pi.py) · [결과 해석과 한계](../../../assets/logs/sensor_design/2026-12-17_sensor_link_95/README.md)

### 실시간 도착·취소·중단 검사

프로젝트 루트에서 Jazzy 환경과 기존 ROOM-02 입력을 사용한다. PC 수신기는 위와 같은 일반 명령 기준판을 사용한다. 각 주행은 비어 있는 ROS 도메인 하나와 임시 Gazebo 파티션을 사용한다. 시작 전에 별도 로봇을 켜거나 연결할 필요가 없다. 30회차 출력 제어기가 최종 명령을 발행하는 시점에 [실행기](run_live.py)가 복사본을 [PC 수신기](live_receiver.py)에 보낸다. 저장된 경로를 읽어 이동 명령을 만들지 않는다.

```bash
bench=05_ROS2_Integration/bench/nav2_first_goal
dds=05_ROS2_Integration/bench/encoder_odom/local_dds.py
out=$(mktemp -d)
ROS_DOMAIN_ID=105 python3 -B "$dds" python3 -B "$bench/run_live.py" arrive "$out/arrive"
ROS_DOMAIN_ID=106 python3 -B "$dds" python3 -B "$bench/run_live.py" cancel "$out/cancel"
ROS_DOMAIN_ID=107 python3 -B "$dds" python3 -B "$bench/check_cancel.py" "$out/cancel100"
python3 -B "$bench/check_stops.py" "$out/faults"
python3 -B "$bench/analyze_live.py" "$out"
python3 -B "$bench/plot_live.py" "$out"
```

[취소 대조](check_cancel.py)는 Nav2가 내부 동작의 종료 응답을 기다리는 시간만 100 ms로 설정한다. [중단 검사](check_stops.py)는 위 7가지 상황을 모의 수신기에 넣는다. [분석](analyze_live.py)은 가상 차체의 위치, 발행한 값과 수신 기록, 좌우 부호 및 출력 해제를 대조하고 [그래프](plot_live.py)는 그 결과를 PDF로 만든다. 실행마다 명령 수와 위치 오차는 달라질 수 있다.
