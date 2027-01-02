# 다음 세션 시작 프롬프트

[1/3 마감 · 실물과 모의 결과, 원본 및 미검증 항목](../verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md) · [진행 기록](../progress/2027-01-03_progress.md)

## 1/3 · [복구 후 카펫 전진 1회 완료](../../assets/logs/sensor_design/2027-01-03_room02_forward/README.md)

유선 W 전진 1회는 종료됐다. 수리한 ST-LINK가 구동 중 유지됐고 동일한 STM32 종료 보고를 무선 이력에서도 확인했다. 무선으로 이어갈 때는 먼저 PC에서 이번 기록을 재생해 구동 전 최신성·양쪽 기동 번호·기록 단절 시 정지 조건을 검토한다. 현행 [조작기](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_turn.py#L69-L86)는 시작 전 USB 원본 갱신도 요구한다. 배터리 단독 구성으로 이번 주행을 검증한 것은 아니다.

마지막 확인은 비상정지·양쪽 저전압·좌우 출력과 속도 0, PC 조작창·기록기 종료, 허브와 두 USB 분리다. 이번 실물 허용은 끝났다. 아래는 이전 시점의 기록이다.

## 1/3 · [STM32 USB 재납땜 후 수신 확인](../../assets/logs/sensor_design/2027-01-03_usb_repair/README.md)

사용자가 STM32 단자를 재납땜했고 로봇에 다시 연결한 뒤 USB와 무선 상태 수신을 확인했다. 다음 연결 확인 때 최신 보드 대조 상태부터 읽는다. 이전 W 1회 허용은 종료됐다. 마지막 대조는 RESTART·ESTOP_ACTIVE·양쪽 저전압·좌우 0이었다. MATCH와 주행 중 접촉 안정성은 미확인이다. 아래는 복구 전 기록이다.

## 1/3 · [USB 커넥터 파손으로 시험 종료](../../assets/logs/sensor_design/2027-01-03_room02_carpet/README.md)

**손상부 확인과 복구 전까지 재연결·통전·실물 주행 보류.** 실물 시험은 사용자가 종료했다. 이전의 USB 연결·주행 안내는 현재 적용하지 않는다. ST-LINK 장치 분리는 기록됐고 파손 위치와 범위는 미확인이다. 이번 W 전진 1회 허용은 끝났다. 기존 출발점은 전진 전 위치다. 아래 계획은 파손 전 기록이다.

## 1/2 · [다음은 실물 위치와 정지 거리 대조](../../assets/logs/sensor_design/2027-01-02_nav2_approach/README.md)

사용자가 요청한 실물 시험 직전까지 PC 검증을 마쳤다. 실물 구동 허용은 아직 없다. [49회 결과](../../assets/logs/sensor_design/2027-01-02_nav2_approach/summary.json)와 [각도별 비교](../../assets/logs/sensor_design/2027-01-02_nav2_approach/compare.html)를 기준으로 한다. PC에서만 RPP 전방 45 cm·내부 반경 15 mm를 사용했다. 15회 모두 모형 30 mm와 0.12 rad 이내였다. 시간 제한·명령 만료 회신도 재생으로 확인했다. 두 보드 펌웨어, 실물 기본 설정, Nav2 전송 차단을 유지한다.

실물 단계가 요청되면 차체 독립 기준점, 실제 단차·거울과 바닥 경계, 현재 S0 보고와 전원 구성을 먼저 대조한다. 첫 이동은 감독하의 짧은 수동 주행으로 한정해 실제 속도, 출력 종료부터 정지까지의 시간과 이동량을 바닥별로 비교한다. 같은 목표의 자동 송신은 별도 판단이다. 아래 기록은 이전 시점의 인수인계다.

## 1/2 · [출발 방향에 따른 정지 결과](../../assets/logs/sensor_design/2027-01-02_nav2_heading/README.md)

가중치 4의 5개 방향 15회 비교를 마쳤다. +10° [두 번째 원본](../../assets/logs/sensor_design/2027-01-02_nav2_heading/runs/p10_2.json.gz)에서 좌우 목표가 (+30, +270)에서 (−3, +234) CPS로 바뀌고 양쪽 PWM이 0이 됐다. 이후 113건을 더 접수했지만 적용 순번은 298에 머물렀다. 다음에는 이 명령열을 PC에서 재생해 방향 전환 시 두 정지 표본과 400 ms 대기가 얼마나 반복되는지 확인한다. TIME_LIMIT 6건의 PC 반납 확인도 남았다. 20초 제한과 기본 제어기 설정은 유지했다. 실물 목표 주행 허용은 별도다.

## 1/2 · [PC 이동 중 제어권 반납과 방향 보정 비교](../../assets/logs/sensor_design/2027-01-02_nav2_dv1_motion/README.md)

정지 전용 10건 미리보기를 유지하면서 별도 이동 실행기를 두 보드 모형까지 연결했다. 기본 설정은 실측 출발점에서 진행 부족 105로 중단됐다. 다음에는 위치 추정 오차와 가상 차체 오차를 구분해 출발 방향이 달라져도 [가중치 4 후보](../../assets/logs/sensor_design/2027-01-02_nav2_dv1_motion/profiles/weight.yaml)가 30 mm 이내로 멈추는지 비교한다. 3회 중 최소 여유는 0.39 mm였다. 두 취소에서 상위 CANCELED와 반납을 확인했지만 내부 FollowPath 결과 수신 오류가 남았다. 기본 설정·실물 송신 경로를 변경하지 않았다. 실물 주행 허용은 별도다.

## 1/2 · [실시간 센서로 경로 생성까지 확인](../../assets/logs/sensor_design/2027-01-02_room02_rviz/README.md)

정지 상태의 센서·위치·비용 지도·RViz 통합을 마쳤다. 다음에는 이동 중 Nav2 출력을 DV1에 전달할 실행기와 기존 PC 모형을 연결해 시작·갱신·취소·반납을 점검한다. 정지 전용 10건 미리보기는 그대로 둔다. 별도 실물 주행은 승인되지 않았다. 이번 ESP32 기동의 C1 시작 요청은 사용했다.

## 1/2 · [Wi-Fi 실시간 수신과 EKF](../../assets/logs/sensor_design/2027-01-02_room02_wifi_ekf/README.md)

실시간 휠·IMU와 EKF 대조를 마쳤다. 이어서 실제 C1을 비용 지도에 넣은 실시간 계획과 DV1 송신 전환을 구분한다. 기존 정지 전용 미리보기는 10개 명령 후 취소하고 이동에도 중단되므로 그대로 실물 주행에 쓰지 않는다. 주행 허용은 별도로 확인한다.

## 1/2 · [USB선 고정 후 ROOM-02 경로 생성](../../assets/logs/sensor_design/2027-01-02_room02_cable/README.md)

USB선을 스캔 평면 밖에 고정한 정지 비교를 마쳤다. [이전 계획 거절 208](../../assets/logs/sensor_design/2027-01-02_room02_obstacles/README.md)은 재현되지 않았다. 거리 하한과 차체 제외 영역을 유지한다. 같은 정지 측정을 반복하지 않는다.

다음에는 이 배선을 유지한 채 실제 이동에서 경로 추종·장애물 반영·정지 거리를 확인할 조건을 검토한다. 이번 PC 재생은 속도 목표 10건을 만들고 취소한 결과다. 전원 상태와 실물 주행 허용을 추정하지 않는다.

## 1/2 · [ROOM-02 실시간 정지 센서와 Nav2](../../assets/logs/sensor_design/2027-01-02_room02_live/README.md)

`2e24aee9`에서 실시간 네 입력, 목표 승인, PC용 SET 10건, 취소 확인까지 완료했다. S0 잠금 상태의 전단만 높은 360건 모두 실물 시작 조건에서 거부됐다. 실물 송신 없이 종료했다. 같은 정지 측정을 반복할 필요는 없다.

비용 지도 비교는 위 후속 기록을 따른다. 기존 지도에서 10 cm 넘게 떨어진 점 대부분이 지도 아래쪽에 모였다. 위치 오차나 실제 장애물의 종류는 단정하지 않는다. 모터 연결, 주행 승인은 별도다.

## 1/2 · [현 설치판의 정지 스캔과 기존 지도 대조 완료](../../assets/logs/sensor_design/2027-01-02_room02_stationary/README.md)

현재 정지 MCAP에 C1·엔코더·IMU·EKF가 있다. 무구동 PC 재생에서 AMCL 위치와 Nav2 경로, 명령과 취소를 확인했다. 확인한 위치에서 재매핑이나 같은 정지 시험 반복은 필요 없다. 해당 위치의 독립 실측 자료는 없다. [PC에서 센서 유실 4건](../../assets/logs/sensor_design/2027-01-02_nav2_sensor_loss/README.md)은 RELEASE 생성·Nav2 취소까지 확인했다. 두 보드의 C 코드를 PC에서 실행해 모의 정지와 반납, 불완전한 회신 거부도 확인했다. 실물 주행 승인과 모터 출력은 별도 확인이 필요하다.

## 1/2 오후 · [USB 단독 기동 확인 완료](../../assets/logs/sensor_design/2027-01-02_dv1_ground_usb/README.md)

`b89e224f`의 STM32 거리 판정과 `src=R`을 Debug ELF에서 대조했다. 사용자 Run 완료, ESP32 변경 없음. 재빌드나 재설치부터 반복할 필요는 없다. 실물 주행 허용은 17차까지였다. 17차는 기존 설치판에서 D 해제로 정지·반납했다.

17시 51분에 두 보드의 새 기동 번호와 `TRK183 · MATCH · ESTOP_ACTIVE`, 양쪽 저전압, 준비 잠금과 좌우 출력·속도 0을 확인했다. 변경 후 구동과 실물 Nav2 송신은 아직 진행하지 않았다.

[14·15차 카펫 전후진 대조](../../assets/logs/sensor_design/2027-01-02_common_drive/straight_stop/README.md)까지 완료했다. 출력 종료 약 0.1초 전에 이미 궤도 평균 102.7 / 100.7 mm로 500 CPS × 2초 기준 86.5 mm를 넘었다. [표본 비교](../../assets/logs/sensor_design/2027-01-02_common_drive/straight_stop/compare.html)에서 첫 PWM 0 보고 시각과 엔코더 시각을 구분했다.

실물 정지 여유를 측정할 때는 [기존 영상의 시간 오차](../../assets/logs/sensor_design/2026-12-29_straight_stop/README.md)를 참고해 STM32 출력 종료와 외부 위치 측정의 시각을 맞춘다. 실제 정지 거리는 미측정이다. [검증 72](../verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)의 모의 목표 허용 반경을 실물에 그대로 적용하지 않는다.

[60 cm 모의 목표](../../assets/logs/sensor_design/2027-01-02_nav2_travel/README.md) 두 건은 30 mm 허용 반경 안에 도착했다. 실제 전후진 속도 초과, 실제 위치 추정과 제동 여유는 남은 항목이다.

## 1/2 · [Gazebo 500 CPS 폐루프 비교 완료](../../assets/logs/sensor_design/2027-01-02_nav2_dv1_loop/README.md)

해당 비교에서는 속도 변환만 사용했다. 이후 PC에서 두 보드의 C 제어 코드를 포함해 세션 연결을 확인했다. 위 최신 결과를 참조한다.

비교 기준은 목표 60 cm, 허용 반경 30 mm, 500 CPS, 진행 판정 20 cm·10초다. 기존 50 cm·10초는 [진행 실패 재현](../../assets/logs/sensor_design/2027-01-02_nav2_dv1_loop/progress500/run.json)에 쓴다.

## 1/2 · [Nav2 60 cm 명령 재생을 마친 뒤](../../assets/logs/sensor_design/2027-01-02_nav2_dv1/README.md)

ROOM-02 허용 반경 30 mm 조건에서 속도 변환을 적용한 Gazebo 폐루프 비교를 마쳤다. [재생 그래프](../../assets/logs/sensor_design/2027-01-02_nav2_dv1/compare.html)의 속도 적분을 실제 도착 거리로 쓰지 않는다.

실시간 연결 전에는 별도의 새 0을 확인하고 시작하며, 목표 종료·취소를 RELEASE에 연결해 반납까지 확인해야 한다. 속도 0만으로는 종료되지 않는다. 실물 주행 허용은 17차에서 종료됐다.

## 1/2 · [통합 창 D키 해제와 반납 확인 완료](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_17/README.md)

17차 실물 허용은 종료됐다. 사용자가 우회전 중 D를 놓아 정지했고 추가 SET과 재출발이 없었다. 12~15차 네 방향 시간 종료와 17차 조기 해제를 기준으로 삼는다. 다음 주행 기록에 `skipped_k44`가 자연스럽게 나타나면 S41 변경과 시작 요청 횟수를 함께 대조한다. 이를 위해 따로 재시도하지 않는다. 연속 방향 변경과 실물 Nav2 주행은 별도 범위다.

## 1/2 · [통합 조작기 시작 대기 수정 완료](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_start_window/README.md)

PC `dee66e51` 검사 350건과 11~16차 첫 시작 번호 비교를 마쳤다. 17차 첫 유효 번호의 추정 나이는 송신 직전 57 ms였다. 번호를 건너뛰는 경로는 모의 검사에서만 확인했다.

기록에서 `skipped_k44`와 `estimated_age_ms`, 첫 `DV1_RUN`이 최대 한 번인지 확인한다. 대기 중 키를 놓았다면 RUN·SET이 없어야 한다. 주행 중 D를 놓았다면 추가 SET 없이 RELEASE, 정지·제어권 반납과 실제 정지·재출발 여부를 대조한다. 시작 전 종료와 시간 상한 종료는 조기 해제 실적으로 세지 않는다.

## 1/2 · [16차 미기동 원인과 재생](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_16/README.md)

5초 우회전 설정은 `--only d --seconds 5`다. 16차의 RELEASE는 출발 전 오류 처리였다. 실물 1회 허용은 끝났다. 이후 PC에서 시작 전 표본 선택을 수정했다.

## 1/2 · [통합 조작기 네 방향 확인 완료](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_reverse_15/README.md)

12~15차는 각각 한 방향 2초 시간 종료와 정지·반납을 확인했다. 8차의 조기 해제는 별도 우회전 전용 창, 17차는 통합 창에서 확인했다. 전후진의 속도 초과는 추후 목표 주행에서 고정 FF와 적분 보정 폭을 평가할 때 참고한다. 이 결과로 실물 Nav2 주행을 승인하지 않는다.

## 1/2 · [14차 전진 종료 및 다음 후보](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_forward_14/README.md)

후진은 15차에서 별도로 확인했다. 전후진 환산 거리나 목표 속도를 안전 여유로 쓰지 않는다.

## 1/2 · [13차 통합 창 좌회전 완료](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_13/README.md)

통합 창의 좌우 회전은 각각 카펫에서 한 번 확인했다. 전진은 14차에서 별도로 확인했다. 13차 조작 허용은 종료됐다.

## 1/2 · [12차 통합 창 우회전 완료](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_12/README.md)

실물 우회전에서 10차와 같은 거절 순서가 나왔고 PC까지 정지와 반납을 확인했다. 동일 시험을 반복할 필요는 없다. 반대 방향은 13차에서 확인했다. 이전 허용은 종료됐다.

## 1/2 · [통합 수동 조작기](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_manual.md)

네 방향의 목표 변환, 입력 해제, 시간 종료와 회신 지연을 PC에서 확인했다. 기본 미리보기는 보드 없이 쓴다. 11차와 같은 조건의 실물 비교는 이후 12차에서 마쳤다.

## 1/2 · [11차 PC 반납 확인 완료](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_11/README.md)

11차는 전부 승인된 경우다. 마지막 요청 거절 뒤의 LINK_STOP과 LINK_OK 수신은 12차에서 대조했다. 이번 실물 허용 범위는 한 번으로 끝났다.

## 1/1 밤 · [10차 종료 회신 순서](../../assets/logs/sensor_design/2027-01-01_drive_refactor/ros2_turn_10/README.md)

10차 실물 비교와 [PC 수신 처리 수정·재생 검사](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)를 마쳤다. 원본에 없는 PC의 LINK_OK와 독립 기록의 보드 정지를 구분한다. 1/2에 기존 두 보드를 그대로 쓰고 11차의 마지막 SET 응답과 LINK_STOP, LINK_OK·STOPPED·TIME_LIMIT 순서를 확인했다.

## 1/1 오후 · 설치 당시 계획

[두 보드 설치와 USB 대기 확인](../../assets/logs/sensor_design/2027-01-01_drive_refactor/README.md)을 마치고 10차에서 [기존 ROS 2 우회전 5차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)의 목표·출력 시간·정지·제어권 반납과 비교했다. 이후 통합 수동 조작기에서 방향별 목표와 키 해제 처리를 PC로 검증할 수 있다.

## 1/1 새벽 마감 · PI 계산 복습

1. [한 줄 해설](../../03_Firmware/tests/common_drive/drive_pi_walkthrough.md)에서 오른쪽 목표 −500 CPS와 가상 입력 −460 CPS를 놓고 첫 두 출력이 왜 −155‰, −156‰인지 계산한다. [이름 대조표](../../03_Firmware/TRK183_Drive_Names_ko.md)에서 예전 함수 이름을 찾을 수 있다.
2. `accepted_seq`가 갱신된 뒤 `applied_seq`가 바뀌는 지점을 확인한다. 두 순번이 같아도 실제 회전과 정지는 엔코더·정지 보고에서 따로 확인한다.
3. [실물 시험 기록](../verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)은 이름 변경 전 설치판 기준이다. [현재 소스 검사](../progress/2027-01-01_progress.md)의 기존 실패 6건을 구분해 둔다. 보드 빌드·설치와 구동은 이번 복습 범위에 없다.

Nav2로 돌아갈 때는 [30 mm 비교](../../assets/logs/sensor_design/2026-12-31_drive_goal30/README.md)의 마지막 저속 명령을 좌우 CPS로 환산해 기존 데이터와 비교할 수 있다. 실물 목표 전송은 보류한다.

## 12/31 · Gazebo 위치 허용 반경 비교 완료

[검증 71](../../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md) · [5차 원본](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md) · [PC 수정과 수신 조건](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)

1. 브라우저 종료 뒤 같은 기동에서 ROS 2의 좌우 0 인계·반납을 확인했다. ROS 2 단독 5차도 2초 우회전·정지 후 PC가 LINK_OK·STOPPED·TIME_LIMIT와 두 정지 표본을 받았다.
2. STM32 62ba191f, ESP32 32eed90d, 5차 PC c264b3af를 사용했다. 5차는 속도 요청 38건 모두 승인됐다. 4차와 같은 마지막 SET 거절 이후의 수신은 모의 검사에서 확인했다.
3. 재개 시 [운용 범위](CURRENT_MVP_OPERATION_RUNBOOK_ko.md)와 실제 배선·상태를 대조한다. 시험은 사용자와 범위를 다시 정한 뒤 직접 조작할 때만 진행한다. 접속이나 재구동을 자동으로 시작하지 않는다.
4. [6차 원본](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_06/README.md)은 짧은 우회전·정지·재출발 없음, 종료 사유는 feedback·FAULT다. [PC 1ea5ee06](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)에서 회신 대기 중 취소를 수정했다. 두 보드를 재설치할 필요가 없다.
5. [7차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_07/README.md)는 마우스 해제보다 PC의 OUTPUT_OFF 수신이 약 366 ms 빨랐다. 6·7차 모두 첫 PI 계산에 왼쪽 0 CPS로 멈췄다. 8차는 같은 구간에서 좌 +25·우 −19카운트였다. 기동 차이의 원인은 미확정이다.
6. [8차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_08/README.md)는 PC 849f7100의 5초 상한에서 출력 1,830 ms 후 사용자가 취소했다. 같은 번호의 END·OUTPUT_OFF·STOPPED 및 PC의 LINK_OK·STOPPED·RELEASE와 재출발 없음을 확인했다. 이 1회 조작은 끝났다.
7. [9차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)에서 ROS 2 제어 소켓만 끊었다. STM32 cancel, ESP32 OUTPUT_OFF·STOPPED, 차단 후 2,198건 모두 PWM 0이다. 사용자가 우회전·정지·재출발 없음과 종료를 확인했다. 최종 두 보드 대조 상태는 CANCEL이다. 재접속 뒤 이전 명령 거부는 [PC 모의 검사](../../03_Firmware/tests/track_183/test_drive_no_restart.py)에서만 확인했다.
8. [17건의 오도메트리와 센서 시각](../../assets/logs/sensor_design/2026-12-31_drive_odometry/README.md)을 대조했다. 4차 무선 자이로가 4개 빠지고 9차는 정지 전에 제어 연결이 닫혔다. USB 엔코더와 자이로는 모두 이어졌다.
9. [EKF 재생](../../assets/logs/sensor_design/2026-12-31_drive_ekf/README.md)에서 두 시각 기준의 최종 위치 차이는 최대 0.010 mm였다. 12월 14일 별도 스캔 1,348건은 모두 앞뒤 위치가 있었으나 이번 17건의 동시 스캔은 미확보다.
10. [우회전 기준점 대조](../../assets/logs/sensor_design/2026-12-31_drive_reference/README.md)에서 중앙을 다시 잡았을 때 2초 회차의 영상 변위는 13.05 mm였다. 외곽 직접 측정은 10.92 mm, EKF는 0.18 mm였다. 영상 원근과 높이 영향을 분리하지 못했다. 차체 원점과 EKF 설정은 유지한다.
11. [ROOM-02 재생](../../assets/logs/sensor_design/2026-12-31_drive_room/README.md)과 [비교 화면](../../assets/logs/sensor_design/2026-12-31_drive_room/compare.html)에서 12월 14일 19회차의 1,236~1,251번 스캔 일치율이 44.09%였다. 다른 회차의 스캔으로 12월 말 우회전 변위를 확정하지 않는다.
12. [89회차 경로 대조](../../assets/logs/sensor_design/2026-12-31_drive_route/README.md)에서 최저 일치 구간은 가상 경로와 최소 1.92 m 떨어졌다. [지도](../../assets/logs/sensor_design/2026-12-31_drive_route/compare.html)에서 지정 목표와 가상 정지점을 구분한다. 위치 차이 10 cm, 방향 차이 15° 이내인 실물 기록은 출발부터 64 cm까지 있었다.
13. [60 cm 목표 주행](../../assets/logs/sensor_design/2026-12-31_drive_goal60/README.md) · [회차별 비교](../../assets/logs/sensor_design/2026-12-31_drive_goal60/compare.html)　같은 가상 출발점에서 (0.791, 0.053) m, +1.23°로 세 번 주행했다. 세 번 모두 도착 후 정지했다. 2차는 추정 46.803 mm, 차체 50.096 mm로 반경 50 mm 판정이 달랐다.
14. [Nav2 위치 허용 반경 50·30 mm 비교](../../assets/logs/sensor_design/2026-12-31_drive_goal30/README.md) · [거리와 감속 그래프](../../assets/logs/sensor_design/2026-12-31_drive_goal30/compare.html)　같은 60 cm 목표로 30 mm 설정을 세 번 실행했다. 정지 후 가상 차체 중심의 오차는 23.255, 32.692, 25.210 mm로 기존 50 mm 기준을 세 번 모두 만족했다. 30 mm 설정이 실물의 정지 오차를 보장하지 않는다.
15. 추가 반경 조정은 계획하지 않았다. 후속 PC 검토 후보는 30 mm 설정의 마지막 저속 명령을 좌우 CPS로 변환해 기존 구동 자료와 대조하는 것이다. 현재 실물 위치 추정과 정지 여유를 확인하기 전 실물 Nav2 목표 전송은 보류한다.

## 12/30 · 당시 기록

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [3단계 동작과 PC 결과](../../03_Firmware/tests/common_drive/drive_runtime.md) · [설계와 완료 기준](../../05_ROS2_Integration/bench/nav2_first_goal/common_drive.md)

1. FEEDBACK부터 브라우저·ROS 2 입력까지 사용자가 직접 수정을 위임해 저장했다. 320건과 별도 2단계·제어권·시작 송신 검사를 통과했다. PC 어댑터는 `a91322f0`이다.
2. 최초 설치판 `249fbff8`의 [대기 상태](../../assets/logs/sensor_design/2026-12-30_common_drive/install_idle/README.md)에서 두 연결의 준비 잠금과 좌우 0을 확인했다. [카펫 PI 미기동 분석](../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/README.md)에서 목표 3개 접수 후 적용 전 만료했다.
3. [수정본 `d28d10d5`](../../03_Firmware/tests/common_drive/target_expiry.md)의 PC 검사 469건과 사용자 두 보드 빌드는 끝났다. 브라우저 PI 최소 갱신 간격은 50 ms다. PI 계산과 목표 기한은 유지했다. [수정본 설치와 준비 잠금](../../assets/logs/sensor_design/2026-12-30_common_drive/refresh_idle/README.md)을 확인했다. 실물 주행은 미확인이다.
4. [카펫 PI 재시험](../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_02/README.md)의 브라우저 JSON과 PC·USB 기록에서 STM32 목표 4개 접수·적용 0·TARGET_EXPIRED와 정지 확인을 대조했다. 이 중단 건의 제어권은 내부적으로 반납됐다. 정상 주행이나 ROS 2 인수는 미검증이다.
5. 같은 시험을 반복하기 전에 네 번째 목표의 기한 83 ms와 UART 송신 기록 간격 99 ms를 기준으로 브라우저 응답·상태 대기와 ESP32 UART 대기를 PC에서 검토한다. 아래는 과거 작업 이력이다.

## 12/28 · GND180 Z50 모니터링 · 5회차는 공중 시험

[실측 5회와 원본](../../assets/logs/sensor_design/2026-12-28_sensor_link_180/Z50_D/README.md). JSON은 `surface`를 카펫으로 고정한다. 사용자 정정에 따라 5회차의 왼쪽 12%·오른쪽 17%는 **공중에서만** 관측한 값으로 구분했다. 305 ms에 출력을 종료한 뒤 125 ms에 `reverse`가 기록됐다.

카펫 1~4회차는 `reverse` 3건, `rx_timeout` 1건이다. 오른쪽은 최대 14% 구간 도중까지 진행해 기동값이 미확인이다. 다음 판단에는 보호 판정 직전 어느 축의 증분이 달라졌는지 구분할 근거가 필요하다. 마지막 수신은 S0 잠금·좌우 출력과 속도 0·J7 12.54 V·J8 0.011 V였다. 펌웨어 변경은 없었다.

## 12/28 · GND180 Z50 두 보드 설치 · 카펫 구동 전

[변경 이유와 함수별 코드](../../03_Firmware/tests/ground_ramp_180/cut_on_hit.md) · [빌드와 USB 원본](../../assets/logs/sensor_design/2026-12-28_sensor_link_180/usb_Z50/README.md). `51ad0d4d`에서 먼저 기동한 축은 다음 단계부터 0%로 유지하고, 나머지 축만 명목 50 ms마다 1%p 올린다. 12~20%, 500 ms, 좌우 차이 100카운트, 방향·속도·전압·통신·비상정지 보호를 유지했다. 과전류·과열은 자동 차단하지 않는다.

사용자가 두 보드를 빌드·설치했다. 새 기동 응답 152건에서 MATCH, 비상정지, 저전압과 좌우 0을 확인했다. Wi-Fi 조회 1회 시간 초과 뒤 수신이 복귀했고 USB가 분리됐다. PC 모의·회귀 검사는 요청대로 생략했다. 다음 확인 대상은 별도 합의한 카펫 시험에서 먼저 기동한 축의 0% 유지, 반대쪽의 개별 기동값과 정지 근거다. 한쪽 구동 중 이동 경로와 부하가 달라지므로 동시 우회전 성능과 구분한다. 아래는 이전 단계 기록이다.

## 12/28 · [GND180 카펫 두 번째 시험](../../assets/logs/sensor_design/2026-12-28_sensor_link_180/carpet_D_02/README.md) · 좌우 편차로 중단

사용자가 STM32 수정본 `7a806dba`를 빌드하고 Run했다. ESP32는 `93730f7d` 그대로다. 첫 PWM 조건을 통과했고 345 ms 뒤 좌 112·우 12의 차이 100으로 STM32가 `skew` 차단했다. 화면의 `new_offer`는 이후 재대조 표시다. 사용자는 왼쪽만 움직였다고 보고했다. 왼쪽은 상승 중 13%에서 처음 연속 진행했고 오른쪽은 18% 단계 도중 종료했다. 19·20%와 오른쪽 기동값은 미확인이다.

다음은 기존 보호를 유지하면서 먼저 기동한 쪽의 선행을 줄일 측정 방식 검토다. 같은 조건의 재시험은 진행하지 않았다. 마지막 ESTOP_ACTIVE·출력과 속도 0, USB 수신 종료. J7 74 mV·J8 18 mV로 BOTH_LOW까지의 복귀는 기록되지 않았다. 아래는 이전 단계 기록이다.

## 12/28 · GND180 첫 출력 전 중단 · STM32 수정본 빌드 대기

[시험 1회](../../assets/logs/sensor_design/2026-12-28_sensor_link_180/carpet_D/README.md)에서 400 ms 시점에 first_keep로 중단했다. 기동값은 없다. 중복 저장은 같은 시험이다. 실제 설치판은 `93730f7d`다. [수정본](../../03_Firmware/tests/ground_ramp_180/first_keep.md)은 사용자 요청에 따라 PC 검사를 생략했고 STM32만 변경했다. 다음은 사용자 STM32 Debug 빌드 후 air48.inc와 ground180.inc를 함께 커밋하는 일이다. 임시 빌드 옵션은 제외한다. 아래는 당시 기록이다.

## 12/28 · GND180 설치 완료, 카펫 측정 전

[함수별 교체 안내](../../03_Firmware/tests/ground_ramp_180/README.md)와 두 보드 소스는 반영했다. 상한 20% 수정본은 G180D120200050이다. 사용자 요청으로 PC 검증은 생략했다. [현재 진행 기록](../progress/2026-12-28_progress.md) 기준 STM32 Debug와 ESP32 main의 로컬 임시 설정은 GND180이다. 양쪽 빌드에 GND180과 GD2, 해당 태그가 있다. 펌웨어 커밋은 `93730f7d`다. 두 보드의 [USB 설치와 비상정지 상태](../../assets/logs/sensor_design/2026-12-28_sensor_link_180/README.md)를 확인했다. 다음은 카펫 시험 준비 확인이다. 아래 항목은 이전 ADC 진단 마감 당시 기록이다.

## 12/28 마감 · 주행 제어 재개점

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [검증 68](../verification/68_RevA3_ADC_C88_2026-12-28_ko.md) · [일자별 계획](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

1. [지면 우회전 7건](../../assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)에서 출발 확인과 유지 구간을 나눠 본다. 20% 한 건에서 340 ms 후 출력이 바뀐 시점과 좌우 반응이 첫 검토 대상이다. 단측 9% 시험은 반복하지 않는다. 새 실물 시험은 정하지 않았다.
2. 마지막 STM32 설치는 [C-78](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/README.md) `7fd89db1`이다. 로컬 Debug는 `TMR_AIR48_ENABLED=0`·`TMR_ADC_QUALITY_ENABLED=1`·`TMR_ADC_RAW_ENABLED=1`이다. ESP32는 C-76의 SENSOR 구성이다. 마지막 관측은 RESTART·구동 차단이었고 MATCH 복귀와 소등은 미확인이다.
3. ADC 진단은 [C-88 소스와 PC 검증](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/README.md)에서 마쳤다. 기본값 0이고 미설치다. 확인된 문제나 합의한 목표의 필수 조건이 있을 때만 재개한다. 보드 빌드·설치·실물 조작은 사용자가 맡는다.
4. MDD10A B+선은 와고에 체결돼 있다. 엔코더 교환 후 왼쪽 M1·J3·TIM3, 오른쪽 M2·J4·TIM5다. [C-68·69](../verification/67_RevA3_C69_2026-12-27_ko.md)는 C-67 AIR048에서 단측 전진·정지를 확인한 이력이다. 미기동이 재발하면 같은 기동의 JSON `start67`과 STM32 최초 중단 사유를 대조한다. 과전류·과열 자동 차단은 없다.

**이 로봇의 ESP32 버튼**　HG-ESP32-S3-DevKitC-1의 안테나가 위, USB가 아래일 때 **왼쪽 `BOOT` 표기가 실제 리셋(EN)**이다. 오른쪽 `RESET` 표기는 GPIO0만 0 V로 내렸고 EN과 송신은 유지됐다. [검증 27 §4](../verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md#L58-L68)의 실측을 기준으로 안내한다. 모터 전원이 들어온 상태에서는 리셋하지 않는다.

## 이전 세션 기록 · 아래 절차는 당시 배선과 설치판 기준

[C-52 준비 중단](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/README.md) 이후 [C-53 재시도](../../assets/logs/pcb_design/2026-12-22_first_board/pre_relay_c53_retry/README.md)에서 전단만 높은 상태의 `MATCH`와 `DISARMED`를 함께 확인했다.

## 12/26 · C-49c 당시 모터 전원선 분리 상태

- [실측](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/README.md) · [재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/monitor.html) · [계획](../plans/2026-12-24_TMR_Dec24_27_Plan_ko.md). 사용자는 B+선 분리·절연을 포함한 시작 배선과 K1 전환 표시, S0 잠금 후 표시 해제, 체크·선택 없이 준비 버튼 계속 비활성, 실제 정지와 종료를 확인했다. USB 분리와 기록 종료까지 확인했다. 같은 시험은 반복하지 않는다.
- HTTP 2,280건에서 PWM 0. 양쪽 고전압 90표본은 약 9초로 계획보다 길었다. S0 첫 잠금 보고 때 J8은 이미 0.831 V였다. J8 하강 전 선택 차단은 [PC 검사](../../03_Firmware/tests/air_drive_c48/test_recovery.py) 근거다. J7 하강 중 첫 10 V 미만부터 78.5초 뒤 양쪽 저전압에 진입했다.
- 전원 변화 때 왼쪽 엔코더 −2 및 +1카운트. 첫 기동 UART 오류 1은 증가하지 않았다. 재기동과 분리 경계의 USB 진단 두 줄, HTTP 실패 37건과 수신 공백을 보존했다.
- 이후 C-50에서 B+선을 복원했다.

## 12/24 · C-49b 완료 후 K1 전환 표시 검토

1. [C-49b 실측](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/README.md)과 [C-48 입력 조건](../../03_Firmware/tests/air_drive_c48/README.md)을 먼저 본다. S0 해제 뒤 잠금 유지, STM32 B2 뒤 재기동 감지, ESP32 재기동 뒤 전단 단독 `MATCH · DISARMED`, S0 재잠금 신호 복귀를 실측했다. 기설치 C-48을 유지한다.
2. 사용자 완료 보고와 USB 분리를 확인했다. 마지막 J7 53.659mV, J8 11.944mV, `UNRESOLVED`였다. 모터 B+선 분리·절연을 유지하고 이전 전압을 현재 값으로 사용하지 않는다. 전단 상승과 하강 때만 생긴 1~2카운트 변화는 주행 거리와 구분한다.
3. 다음은 모터 전원을 계속 분리한 조건에서 K1 전환에 맞춰 C-48 화면의 ‘전압과 통신 확인됨’과 ‘준비 잠금’이 전환되는지 검토한다. 실제 구동은 미검증이다. C-49b 종료 상태에서 추가 통전이나 배선 변경은 지시하지 않았다.

## 12/24 · C-49a 종료 후 C-49b 검토

1. [C-49a 실측과 한계](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49a/README.md)와 [PC 재현](../../03_Firmware/tests/air_drive_c48/test_recovery.py)을 읽는다. USB에서 STM32 B2 후 `RESTART`, ESP32 재기동 후 새 `MATCH`와 준비 잠금까지 확인했다. USB 단독 시험을 반복하지 않는다.
2. 기존 C-48 설치본을 유지한다. 재빌드 시에는 임시 빌드 옵션이 빠져 있으므로 프로필을 다시 확인한다. 배터리·USB 분리, S0 잠금·S1 OFF, 모터 B+선 와고 쪽 분리·절연, 소등·정지로 마쳤다.
3. C-49b의 목적은 [S0-B 보조 5V](../../01_System_Architecture/12_Power_Distribution_and_Safety_Architecture.md#L189)가 공급될 때 실물 S0 해제와 재기동 뒤의 상태를 보는 것이다. 모터 B+선은 계속 분리·절연하고 S2와 구동 입력을 쓰지 않는다. 전단 단독 `J7_ONLY`에서 `DISARMED`·새 `MATCH`·준비 잠금과 정지가 함께 유지돼야 한다. C-49a 결과로 실차 준비 해제나 정지 성능을 판단하지 않는다.

## 12/24 · C-48 설치와 저전압 잠금 확인 후 재개

1. [실측](../../assets/logs/pcb_design/2026-12-22_first_board/air_drive_c48/README.md)과 [함수별 안내](../../03_Firmware/tests/air_drive_c48/README.md)를 먼저 본다. 두 보드 C-48 설치·저전압 준비 잠금 확인, 소등·정지까지 끝났다. 기설치 상태를 보존한다. 신규 빌드는 임시 옵션이 제거된 상태이므로 프로필을 확인한다.
2. S0 해제 후 잠금 유지와 B2에 의한 STM32 단독 재기동 시 ESP32 선택 차단을 PC에서 재현했다. [재현 코드](../../03_Firmware/tests/air_drive_c48/test_c48.py)로 시작한다. 정지와 새 기동 확인, 명시적인 사용자 조작이 선행되는 준비 절차를 검토한다.
3. 모터 B+선 분리·절연, 배터리와 USB 분리를 유지한다. 아직 실제 구동이나 전원 복원을 진행하지 않았다.

## 12/24 · C-45 IMU 확인 후 재개

1. [실물 두 기동 검증](../../assets/logs/pcb_design/2026-12-22_first_board/imu_c45/README.md) 완료. STM32 `d39dc7c6`과 ESP32 `5bc1644b`에서 재빌드·재설치·동일 IMU 시험은 필요 없다. 기존 배선에서 두 기동 모두 첫 시도에 응답해 자이로 793개가 순번 누락 없이 들어왔다.
2. ① ESP32 → STM32 연결 후 STM32 Run에서 RESTART와 UART 오류 0건, ② STM32 → ESP32 순차 USB 재인가에서 MATCH와 첫 1초 UART 오류 14건을 확인했다. 둘 다 연결의 역순으로 분리했다. ②의 누계는 43초까지 늘지 않았다. 실제 동시 기동은 미검증이다. 이후 기동 시 LINK_ERR 원본과 최초 진단 후 증가분을 구분한다.
3. 소등·정지·이상 없음. S0 잠금·S1 OFF·모터 B+선 분리·절연, 배터리와 외부 전원 분리를 유지한다. 다음 후보는 C-44 수동 중단과 정지 회신 확인이다. 사용자가 진행할 때 클릭 전 기록기를 준비한다. 실제 모터 구동은 별도다.

## 12/24 · C-44.1 오른쪽 확인 후 재개

1. [오른쪽 통신과 설치 기록](../../assets/logs/pcb_design/2026-12-22_first_board/air_link_c44_1/README.md)에서 ESP32 `5bc1644b`의 빌드와 플래시, 오른쪽 45/45와 점멸 해소, 소등·정지를 확인했다. STM32는 `b5c387a6` 유지. 기존 성공 시험과 다운로드를 반복할 필요가 없다.
2. 다음 후보는 구동 차단 상태에서 수동 중단 명령과 정지 확인 경로를 보는 것이다. 사용자와 진행 시 클릭 전에 기록기를 준비한다. HTTP 상태에는 WebSocket 최종 문구가 없으므로 사용자 화면 결과를 구분한다. 앞선 IMU 초기화 실패는 다음 기동 기록에서 함께 살핀다.
3. 실제 구동은 별도 범위다. 기존 S0 잠금·S1 OFF·모터 B+선 분리 및 절연·배터리와 외부 전원 분리를 유지한다.

## 12/24 · C-43 PC 검증 후 재개

1. [검증 64](../verification/64_Air_Link_C43_2026-12-24_ko.md)에서 C-43 모형과 현재 C-41 보드의 차이를 먼저 확인한다. PC 565건 통과. C-42의 시험 정보는 모형에 주입했고 C-43의 전용 회신은 아직 보드에 없다.
2. 다음 작업은 구동 차단 상태에서 두 보드의 실제 시험 선택·회신 갱신과 DISARM을 연결하는 것이다. 두 기동 값과 순번의 동시 재사용 문제도 남아 있다. 보드 재설치나 통전은 하지 않았다. 모터 B+선 분리·절연과 전원 분리를 유지한다.

## 12/24 · C-42 PC 검증 후 재개

1. [C-42의 확인 범위와 C-43 후보](../verification/63_Air_Owner_C42_2026-12-24_ko.md)부터 본다. 기존 C-41에서는 시험 활성 중 기동 회신이 취소된다. C-42의 기동·조작권·시험 번호 확인은 PC 설계안이다. 실제 펌웨어에는 적용하지 않았다.
2. C-43 후보는 출력 차단 상태에서 공중 전용 요청과 회신을 PC의 C 코드로 연결하는 작업이다. 시험 도중 갱신, 지연·누락 시 중단과 DISARM 우선을 확인한다. C-41 재설치·구동은 필요 없다. 전원 분리와 모터 B+선 분리·절연을 유지한다.

## 12/24 · C-41 USB 단독 확인 후 재개

1. [C-41 결과](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_link_c41/README.md)에서 펌웨어 `343b9fd0`과 새 화면, ESP32의 189건 전부 READY·MATCH·구동 차단, K1 일치를 확인했다. 두 USB 분리 완료. 같은 빌드·다운로드·USB 시험을 반복하지 않는다.
2. 다음 후보는 [C-40](../verification/62_Air_Sensor_C40_2026-12-24_ko.md)의 공중 단측 시험에 필요한 조작권·시험 번호·동작 태그와 현재 기동 정보의 대조다. 우선 PC에서 만료·재사용·기동 변경 시 거부를 확인한다. C-41은 센서 전용이다. 모터 B+선 분리·절연과 전원 분리를 유지한다. 펌웨어 입력은 기존 프로젝트 방식을 따른다.

## 12/24 · C-40 이후 C-41 후보

1. [C-40 허가 조건과 PC 검증](../verification/62_Air_Sensor_C40_2026-12-24_ko.md)과 [모형](../../03_Firmware/tests/air_sensor_c40/air_policy.py)을 기준으로 진행한다. C-39 센서 전용 펌웨어에서 구동은 계속 차단한다. 전원과 모터 B+선 분리·절연 유지. C-39 실측은 반복하지 않는다.
2. C-41에서는 먼저 구동 출력 없이 STM32·ESP32의 시험 종류와 기동 정보 교환, 불일치·만료·재기동 거부, 정지 우선을 구체화한다. 기존 PING·DISARM, 진단과 센서 기록은 유지한다. 펌웨어 입력은 프로젝트 기본 방식을 따른다. PC 예시를 실물 듀티·시간으로 가져오지 않는다.

## 12/24 · C-39 실측 후 재개

1. [실측과 판정 범위](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_link_c39/README.md). C-39 두 보드 다운로드 후 통신과 USB 기록을 확인했다. 기존 입력 안내와 첫 저장본 보완은 끝났다. 사용자와 PC에서 두 USB 분리를 확인했다. 반복 다운로드나 재측정은 필요 없다.
2. 다음 후보는 [C-38 공중 시험 전 검토](../verification/61_Sensor_Drive_C38_2026-12-24_ko.md)의 조건을 PC에서 구체화하는 일이다. 현재 센서 전용 STM32는 구동을 차단한다. 전원·모터 B+선 분리를 유지한다. READY는 통신 확인이고, 과거 err 원인과 늦은 기동 복구는 실물에서 확인하지 못했다.

## 12/24 · C-38 검토 후 재개

1. [C-38의 C-39 제안과 판정 기준](../verification/61_Sensor_Drive_C38_2026-12-24_ko.md)을 기준으로 STM32 센서 전용 USB 기록과 PC 판독기를 검토한다. 매 100 ms 블록에 전압과 전류를 대조하고 기존 온도 평균의 줄 순서를 보존한다. 보드 소스 입력은 프로젝트 기본 방식을 따른다.
2. 아직 모터 B+선과 모든 전원 분리 유지. C-37 측정을 반복하지 않는다. 기동 실패 원인 분석은 보류하되 이후 구동 시험에서 READY 조건을 유지한다. C-38의 공중 전용 설정과 타이머 비교안은 구현하지 않았다.

## 12/24 · C-37 종료 후 재개

1. [C-37 무전원 판독](../../assets/logs/pcb_design/2026-12-22_first_board/motor_path_c37/README.md)과 아래 C-35 실제 방향·C-36 기록을 기준으로 한다. 좌우 출력 간 2.119 MΩ을 확인했다. 모터 양단의 10 Ω과 6.5 Ω은 회로 내 판독이다. 같은 측정을 반복하지 않는다.
2. 다음 후보 C-38은 PC에서 구동 조건을 검토하는 일이다. 현 센서 링크 전용 모드는 PWM을 시작하지 않으며 K1 관측과 함께 빌드 구성이 묶여 있다. 기존 차단을 유지한 채 동시 기록과 정지 조건을 검토한다. 실차 모터 B+선과 전원은 계속 분리하고 실제 체결·절연 검토와 통전은 별도 단계로 다룬다.

## 12/24 · C-36 종료 후 재개

1. [실제 설치한 +i 방향](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_placement_c35/installed.md)은 왼쪽 M1A → 모터 A, 오른쪽 모터 B → M2A다. 전날 M2B 도안은 검토안으로 보존했다.
2. [장착 후 USB 확인](../../assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/README.md)은 끝났고 두 USB 분리를 확인했다. 펌웨어 변경 없음. 재기동·가온 반복은 필요 없다. ESP32 기동 상태 분석은 사용자 요청까지 보류한다.
3. 다음 후보는 모든 전원을 분리하고 S0 잠금·S1 OFF·모터 B+선 분리·절연을 유지한 상태에서 새 전류 경로 및 절연을 확인하는 것이다. 실제 모터 단자와 고정 상태를 기준으로 안내한다. 실차 부하와 구동 검증은 별도다.

## 12/23 · C-35 장착 전 무전원 검토에서 재개

1. [아크릴 아래 배치 후보와 도안](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_placement_c35/README.md)을 확인한다. 제안한 MDD10A의 단자대 쪽 양 모서리 고정축 아래에서 지지대 공간과 S0·S2·전선 위 최소 여유 높이를 대조한다. 66 × 30 mm는 종이 모형이다. 체결과 가공은 실측 전 보류한다.
2. S0 잠금·S1 OFF, 모터 B+선 분리·절연, 배터리와 USB 등 전원 분리를 유지한다. C-31 센서 간 시험선 해체, J5·J6 선의 고정과 길이는 미확인이다. C-34 가온 시험은 반복할 필요 없다.

## 12/23 · C-34 종료 후 재개

1. [C-34 결과와 한계](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c34/README.md)를 확인한다. J5·J6은 실제 온도 센서로 가온·냉각과 재장착 후 72초 연속 수신을 확인했다. 첫 기동의 접촉 원인은 미확정이다. 같은 저항 대입이나 가온 시험을 반복할 필요는 없다.
2. 두 USB는 분리 상태다. S0 잠금·S1 OFF, 차체 전원 분리와 모터 B+선 분리·절연을 유지한다. J3·J4는 사용자가 뺐고 J5·J6은 마지막에 다시 장착했다. C-31 별도 부하 배선의 해체 여부는 미확인이다. 배선 변경 전 모든 전원 분리와 두 보드 소등을 확인한다.
3. 다음 후보는 실제 모터 부착 전 두 온도 센서의 절연·배선 고정과 전류 센서 연결 위치를 무전원에서 검토하는 일이다. 모터 구동·온도 차단값 적용은 별도 작업이다.

## 12/23 · C-33 종료 후 다음 후보는 실제 NTC 확인

1. [C-33 실측](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c33/README.md)에서 J5·J6의 3점 반응을 확인했다. STM32 C-32와 ESP32 C-25를 유지했다. 재빌드·재시험은 필요 없다.
2. 두 USB 분리로 종료했다. 마지막 시험선은 J6에 남아 있을 수 있다. 배선 변경 전 두 보드 소등과 모든 전원 분리를 확인한다. 차체 S0 잠금·S1 OFF, 모터 B+선 분리·절연과 구동 차단을 유지한다.
3. 다음 C-34 후보는 실제 SEMITEC 103JT-025 두 개를 구분하고 실온 저항과 온도 변화 반응을 확인하는 일이다. 1호의 전 범위 정확도와 모터 부착 상태는 별도 검증한다. 통신 기동 문제 분석은 보류한다.

이하는 이전 단계의 시작 기록이다.

## 12/23 · C-33 무전원 준비부터 재개

1. [C-32 USB 실측](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c32/README.md)을 확인한다. STM32 `b55a995f` 다운로드 완료, ESP32 C-25 유지. 두 USB 분리. 다시 빌드하거나 다운로드할 필요는 없다.
2. C-33은 [기존 저항 대입 자료](../../assets/logs/mvp_measurements/2026-12-08_e07_ntc/substitution_bench_summary_ko.md)와 1호의 J5·J6 배선을 확인해 입력을 한쪽씩 구분한다. 먼저 무전원에서 쓸 수 있는 저항과 하네스를 확인한다. 모터 B+선 분리·절연과 구동 차단을 유지한다. C-31 별도 부하 시험선 해체 여부는 미확인이다.
3. [C-33 비교 도구](../../04_PC_Serial_Control/tools/compare_temperature_resistor.py)는 연결한 쪽과 빈 쪽을 동시에 대조한다. 저항은 Ω으로 입력한다. ADC 카운트 변화와 실제 온도 정확도를 구분한다. 통신 기동 문제와 자이로 초기 순번 건너뜀은 별도 점검 때 다룬다.

## 12/23 · C-31 종료 후 재개

1. [검증 60](../verification/60_RevA3_Board1_C31_2026-12-23_ko.md)과 [실측 그래프](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)를 확인한다. C-31까지 진행했고 두 USB는 분리됐다. 별도 부하 시험선 해체 여부는 미확인이다. 실물 조작을 전제로 시작하지 않는다.
2. 다음 후보 C-32는 **무통전으로 J5·J6 온도 입력을 USB에 기록할 방법을 검토**하는 단계다. [C-29 전류 기록](../../03_Firmware/tests/current_adc_c29/README.md)에서 쓰는 DMA 블록과 PC2·PC3 필드를 대조한다. 구동 차단 유지, 두 온도 채널 구분, 누락·무효 표본 표시, 기존 K1·전류 기록 회귀 검사를 완료 기준 후보로 둔다. 소스 반영 방식은 이 단계에서 정한다.
3. 이후 저항 대입과 실제 NTC 시험을 구분한다. [12/08 비교 자료](../../assets/logs/mvp_measurements/2026-12-08_e07_ntc/substitution_bench_summary_ko.md)는 기존 NUCLEO 시험이다. 1호에는 아직 적용하지 않았다. 통신 기동 문제는 별도 점검까지 보류한다.

[마지막 배선](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_K1_preflight.html#mount) · [현재 상태](CURRENT_SESSION_CONTEXT.md) · [일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md). 아래 날짜별 안내는 당시 기록이다.

## 12/21 · RevA.3 1호 기판 무전원 검사 통과

모터 시험은 SENSOR-LINK 178에서 보류하고 PCB 1호로 전환했다. 사용자가 [빈 기판 검사 11쌍](../verification/51_RevA3_First_Board_Inspection_ko.md)을 측정해 도통 6쌍·개방 5쌍 모두 일치를 보고했다. [회로도·PCB·발주 ZIP 대조](../../assets/logs/pcb_design/2026-12-21_first_board/README.md)도 완료했다. 다른 네 장의 전기 검사 기록은 없다.

다음은 1호 부품 배치와 방향 확인이다. 기존 부품 수량과 빈 기판 검사는 반복하지 않는다. 조립 후 무전원 검사와 첫 전원 조건 확인은 남아 있다. 아래 모터 시험 기록은 PCB 작업 전의 이력이다.

## SENSOR-LINK 178 · 지면 제자리 회전의 출발과 유지 비교 설계

[바닥이 확인된 지면 회전 7건](../../assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)은 전부 우회전이다. 양쪽 출발이 확인된 카펫 20% 한 건도 340 ms에 출력이 바뀌어 고정 듀티 유지 여부가 미확인이다. 카펫·대리석 각각 좌·우회전을 분리하고, 두 궤도의 기동과 유지, 차체 회전, 자동 정지를 따로 판정한다. 아직 신규 지면 시험은 하지 않았다.

## SENSOR-LINK 177 · 카펫 우회전 20% 출발 후 중단

[저장 1건과 PI 검산](../../assets/logs/sensor_design/2026-12-21_sensor_link_177/README.md)에서 양쪽이 출발했다. 340 ms에 STM32가 20%에서 좌 4.3%·우 7.8%로 낮추고, 440 ms에 양쪽 10%로 복귀한 뒤 회전 멈춤으로 중단됐다. 화면은 정지 미확인이다. 사용자는 양쪽 정지·S0 잠금·S1 OFF·이상 없음을 확인했다. 전원 투입 후 첫 시도 여부는 미기록이다. 출발값과 첫 PI 출력 전환, 회전 유지 조건을 구분해 검토한다.

## SENSOR-LINK 176 · 제자리 회전 출발 듀티 선택

[두 보드 변경과 PC 판독 결과](../../03_Firmware/tests/ground_pi_176/README.md)를 확인했다. 일반 A·D의 출발값은 기본 100‰이며 기존 출력부 범위 안에서 직접 선택한다. 100‰ 초과 출발은 최대 500 ms다. 이후 PI 상한은 100‰다. 첫 기동과 재시도는 사용자가 표시한다. PC 판독기는 8a8e685b로 커밋했다. 두 보드 소스와 PC 검사는 b635d7e6에 있다. 사용자가 두 보드의 빌드와 다운로드 성공을 보고했고 기기에서 읽은 176 화면 39,192바이트가 빌드와 일치했다. 실측의 출발과 PI 전환은 다음 회차의 저장 파일로 구분한다.

## SENSOR-LINK 175 · 로봇 질량과 회전 기동 검토

사용자가 3.25 kg을 재확인했다. [과거 지면 회전 14구간과 다음 시험 계획](../../assets/logs/sensor_design/2026-12-21_sensor_link_175/README.md)에서 15%는 4건 중 2건만 양쪽 회전을 유지했고 20%는 10건 중 6건에서 한쪽 이상 1,000 CPS에 도달했다. 기계 간섭과 전원 관측 방법을 확인한 뒤 출발과 PI 유지를 구분하는 시험을 설계한다. 현행 회전 출발값 10%와 보호 조건은 유지했다.

## SENSOR-LINK 174 · 궤도 처짐 비교

[사용자 실측](../../assets/logs/sensor_design/2026-12-21_sensor_link_174/README.md)에서 같은 휴대폰을 세워 올렸을 때 왼쪽과 오른쪽이 각각 11 mm 내려갔다. 보고값 차이는 0 mm다. 장력 조절은 보류하고 무전원 상태에서 쓸림·맞물림·바퀴 정렬을 확인한다. 절대 장력과 회전 중 저항은 미확인이다.

## SENSOR-LINK 173 · 대리석 우회전 두 건 중단

[대리석 결과와 공중·지면 출발 비교](../../assets/logs/sensor_design/2026-12-21_sensor_link_173/README.md)에서 첫 회는 왼쪽 선행으로 누적 차이 100카운트에 도달했고 두 번째는 왼쪽 출발 실패였다. 10% 우회전에서 공중 5건은 모두 PI 보고 47회에 도달했고 지면 4건은 전부 첫 보정 전에 중단됐다. 대리석 두 건은 최종 좌우 출력·속도 0, 사용자 S0·S1 종료 보고. 다음은 궤도 장력·간섭과 기동 시 전원 상태 확인 방법 검토다. 보호 조건과 펌웨어는 유지했다.

## SENSOR-LINK 172 · 카펫 우회전 10% 출발 실패

[카펫 2건과 공중 5건 비교](../../assets/logs/sensor_design/2026-12-21_sensor_link_172/README.md)에서 카펫은 첫 회 왼쪽, 두 번째 양쪽이 출발 조건을 채우지 못해 `no_start`로 중단됐다. PI 보고는 모두 0회, 관측한 최대 좌우 누적 차이는 각각 15·2카운트였다. 최종 출력·속도 0과 사용자 종료 보고를 확인했다. 다음 비교 후보는 같은 설정의 대리석 우회전이다. 펌웨어와 정지 조건은 그대로다.

## SENSOR-LINK 171 · 공중 회전 10% 출발 결과

[화면 169 저장본 12건과 분석](../../assets/logs/sensor_design/2026-12-21_sensor_link_171/README.md)에서 우회전 4/5, 좌회전 6/7 정상 완료. 우회전 3번은 47회 보고·출력과 속도 0 이후 키 해제로 중단됐다. 좌회전 두 번째인 7번은 출발 전 `invalid_encoder`로 중단됐다. 구동한 11건에서 누적 차이는 관측 최대 59카운트였다. S0 잠금·S1 OFF 사용자 보고, 이후 5건 모두 비상정지와 좌우 0을 확인했다. 다음 비교 대상은 카펫 우회전의 기동이다. 새 설정의 카펫 기동과 지면 회전각은 미검증이다.

## SENSOR-LINK 170 · 일반 회전 출발 10% 적용과 빌드 확인

`d6162214`에서 직진 90‰와 공중 전용 좌회전 −95/+90‰를 유지하고 일반 좌우회전 출발만 100‰로 변경했다. [PC 검사](../../assets/logs/sensor_design/2026-12-21_sensor_link_170/pc-checks.txt)에서 설정에 맞는 요청과 오래된 90‰ 회전 요청 거부를 확인했다.

12월 21일 16시 42분 기준 STM32의 16시 39분 빌드에서 직진 90과 회전 100을 확인했다. ESP32의 지정 경로에는 04시 13분 빌드인 화면 159·출발 90이 남아 있었다. 다음은 ESP32 빌드에서 169 화면과 `straightPm=90,turnPm=100`을 대조하는 것이다. 보드 설치와 실물 기동은 미확인이다.

## SENSOR-LINK 169 · 직진과 회전의 출발 설정 분리 및 저장본 PC 검사

[교체 코드 12곳](../../03_Firmware/tests/ground_pi_169/README.md) · [PC 검증 결과](../../03_Firmware/tests/ground_pi_169/results.txt). 카펫 우회전 두 건 모두 PI 보정에 진입하지 못했다. 일반 회전 출발값을 직진과 독립적으로 바꾸기 위해 공통 헤더, STM32의 명령 검사, ESP32의 입력·출력 검사와 화면을 함께 수정하는 안내서를 작성했다. 기본값은 직진과 회전 모두 90‰, 공중 전용 좌회전은 −95/+90‰다.

PC 판독기와 검사를 갱신했다. 임시 소스에서 일반 회전만 95‰와 100‰로 바꾼 경우에도 다른 동작의 출발값이 유지됐고 이전 값으로 보낸 요청은 PWM 출력 전에 거부됐다. PI와 누적 차이 100카운트 중단 조건을 유지한다. 168회차의 중단 사유 누락은 별도 과제다.

사용자 입력본 `8dda09e7`을 [PC에서 확인했다](../../03_Firmware/tests/ground_pi_169/README.md#saved). 안내서와 두 파일의 주석·서식 차이가 있다. 저장본과 임시 설정으로 브라우저 34건, PC 판독기 단위 검사 12건이 통과했다. 일반 회전의 실제 설정은 아직 90‰다. 다음 단계에서 회전 출발값 변경을 결정한 뒤 두 보드의 빌드·다운로드를 확인한다. 카펫 기동은 미검증이다.

## SENSOR-LINK 168 · 카펫 우회전 중단 사유를 PC에서 재현

[코드 경로와 비교 결과](../../assets/logs/sensor_design/2026-12-21_sensor_link_168/README.md) · STM32가 PI 진입 직전 속도 0으로 출발 실패를 보고할 때 실패한 쪽을 누락한다. ESP32가 이를 거절해 `invalid_abort`가 된다. 제어 점검 지연도 첫 파일의 14개 관측과 같은 결과를 만들어 실물 첫 원인은 미확정이다. 두 번째는 양쪽 출발 실패다.

PC 24건 통과. 임시 코드에서 실패한 쪽만 채우자 첫 재현의 표시가 왼쪽 출발 실패로 바뀌고 출력 해제 시점은 같았다. 보드 소스·출력·정지 조건은 그대로다. 다음은 중단 사유와 실패한 쪽의 보존, 직진과 회전 출발 듀티 설정 분리를 구분해 검토한다. 카펫 회전각은 미측정이다.

## SENSOR-LINK 167 · 카펫 우회전 2건 중단

[카펫 기록과 공중 비교](../../assets/logs/sensor_design/2026-12-21_sensor_link_167/README.md) · D 400 CPS·5초 설정, 양쪽 출발 PWM +90/−90‰. 두 건 모두 첫 PI 보정 보고 전에 끝났고 마지막 좌우 출력과 속도는 0이었다. 사용자는 차체가 돌지 못했다고 했다. 저장된 누적 차이는 최대 6·3카운트였다. 사용자가 전원 종료를 확인했다. 종료 시 S0 신호는 별도로 수신하지 못했다.

첫 건은 ESP32가 중단 사유를 검증하지 못했고 두 번째는 양쪽 출발 실패다. 이후 168회차에서 두 보드의 중단 처리 조건을 PC로 대조했다. 기동 원인과 지면 회전각은 미확인이다. 추가 구동이나 중단 조건 변경은 하지 않았다.

## SENSOR-LINK 166 · 중단 기준 복구 후 공중 우회전 1회 완료

[저장 12번과 판독 결과](../../assets/logs/sensor_design/2026-12-21_sensor_link_166/README.md) · 우회전 D, 양쪽 속력 400 CPS·5초, 47회·2/2 PASS. 저장된 누적 차이는 최대 30카운트, 정지 후 7카운트였다. 사용자가 실제 방향과 정지·S1 OFF·이상 없음을 확인했다. 별도 조회 5건 모두 ESTOP_ACTIVE·좌우 0이었다.

당시 다음 단계는 [카펫에서 지면 회전각과 중심 이동을 측정할 준비](../../assets/logs/sensor_design/2026-12-21_sensor_link_144/README.md)다. 고정 영상과 엔코더·자이로 기록을 비교한다. 실제 지면 회전과 정지 거리는 아직 확인하지 않았다.

## SENSOR-LINK 165 · 우회전 100카운트 중단 조건 복구

사용자가 STM32의 임시 D 예외를 삭제하고 빌드 성공과 Run을 확인했다. [소스와 실행 파일 대조](../../assets/logs/sensor_design/2026-12-21_sensor_link_165/README.md) 결과 변경 전과 일치했다. 재기동 후 5건 모두 ESTOP_ACTIVE·양쪽 PWM과 속도 0이었다. 165회차에는 구동하지 않았다. 164회차의 다섯 건은 예외 적용 때의 결과로 구분한다.

## SENSOR-LINK 164 · 임시 D 예외로 공중 우회전 5회 완료

[다섯 원본과 분석](../../assets/logs/sensor_design/2026-12-21_sensor_link_164/README.md) · 사용자가 STM32의 D 명령에 한해 100카운트 편차 중단을 해제하고 Run했다. 159 화면에서 좌 +400 / 우 −400 CPS, 5초씩 모두 PASS·47회·2/2였다. 정지 후 왼쪽 선행은 294·50·73·16·10카운트였다. 1차는 속력이 가까워져도 누적 차이가 남았다. 235개 PI 출력 쌍을 재현했다. 사용자 종료 확인, 마지막 5건 ESTOP_ACTIVE·좌우 0이다.

당시 D 예외는 지면 명령에도 적용됐다. 165회차에서 원복했다. 실제 회전각과 출발 편차의 원인은 미확인이다. 임시 변경은 [시험 근거](../../assets/logs/sensor_design/2026-12-21_sensor_link_164/build.txt)로 보존했다.

## SENSOR-LINK 163 · 공중 우회전 3건 중단, 양쪽 정지 확인

[우회전 기록과 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_163/README.md) · 159 화면에서 좌 +400 / 우 −400 CPS, 출발 +90 / −90‰로 시도한 세 건 모두 왼쪽이 앞서 `ground_skew`로 중단됐다. 첫 출력 0 표본에서 102·108·106카운트 차이가 났다. 2차는 오른쪽이 후진 2카운트에서 멎어 첫 PI 전에 끝났다. 1·3차는 보정 중에도 차이가 커졌다. PI 18쌍을 재계산해 저장값과 대조했다. 3차 종료 시 누적 오류 1건의 세부 원인은 미확인이다.

사용자가 중간 단독 전진 두 번을 포함한 다섯 동작과 ESP32 재시작을 직접 했고 양쪽 정지·S1 OFF·이상 없음을 확인했다. 종료 후 5건 모두 ESTOP_ACTIVE·좌우 PWM과 속도 0이었다. 코드와 설정은 유지했다.

## 12/21 결정 · 기본 동작과 실물 Nav2 우선

163회차에서는 우회전 출발과 속도 유지 중의 편차를 구분했다. 164회차에서 사용한 D 예외는 공중 분석용이다. 안전·정지 문제나 진행을 막는 결함은 먼저 해결한다. 지면 회전·정지 거리, 오도메트리, ROS 2·센서 통합과 실물 Nav2 첫 도착을 우선한다. 첫 도착 후 기준 주행을 기록한 뒤 모터 특성 심화 분석과 정밀 보정을 진행하고 [같은 조건에서 개선 전후를 비교](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)한다. PCB 1호 검수는 병행한다.

## SENSOR-LINK 162 · 왼쪽 후진 기본 듀티 비교 완료

- [기존 좌회전 10건의 PC 비교](../../assets/logs/sensor_design/2026-12-21_sensor_link_162/README.md)에서 159 화면의 470쌍을 모두 재현했다. 출발 −95/+90‰를 유지하고 왼쪽 후진 기본값만 79.098 → 83.098‰로 바꿔 계산했다. 왼쪽 평균 명령 크기는 87.962 → 91.955‰, 10% 도달은 0 → 2회였다. 오른쪽 명령은 모두 같았다.
- 실제 속도와 좌우 차이에 미치는 영향은 미확인이다. 왼쪽 후진 +4‰는 개선 검토용으로 남기고 적용을 보류했다. 162회차에서 펌웨어 수정·빌드·실물 조작은 없었다.

## 162회차 분석 전 계획과 근거

아래의 PC 비교는 완료했다. 분석을 위해 10회 구동을 반복할 필요는 없다.

1. [161회차 요약](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/summary.csv)과 [원본 판독](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/analyze.py)에서 47회씩 총 470쌍을 기준으로 삼는다. 열 번 모두 첫 PI부터 마지막까지 4.6초 동안 오른쪽이 평균 31.4카운트 더 돌았다.
2. [158회차 모델](../../assets/logs/sensor_design/2026-12-21_sensor_link_158/model.py)로 기존 출력을 재현한 뒤 왼쪽 후진의 PI 기본값 79.098‰와 후보 83.098‰를 같은 속도 입력으로 비교한다. 출발값 −95/+90‰, 오른쪽 기본값, 게인, 출력·진행량 제한과 정지 조건은 그대로 둔다.
3. 완료 기준은 파일별 출력 변화와 상한 도달 횟수, 실제로 추가 확인해야 할 점을 구분한 표다. 새 출력에서의 실제 속도와 회전각은 이 계산으로 확정할 수 없다. 결과를 먼저 설명한 뒤 변경 여부를 논의한다.

사용자가 두 보드 설치와 마지막 양쪽 정지·S0 잠금·S1 OFF·이상 없음을 확인했다. 159 화면의 공중 전용 GLL5가 기준이다. 추가 9건에는 자이로 자료가 없다. 일반 ROS 주행은 차단돼 있다. 실물 조작과 보드 빌드·다운로드는 사용자가 맡는다. 직전 펌웨어 직접 수정 요청은 해당 변경에 한한다.

별도 PCB 작업은 1호 식별과 A표 미기록 접점별 도통·개방 확인부터다. 이미 확인한 외관과 입고 수량은 반복하지 않는다.

[검증 59](../verification/59_Pivot_PI_2026-12-21_ko.md) · [실측 10건](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · [1호 검수표](../verification/51_RevA3_First_Board_Inspection_ko.md) · [일자별 계획](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

## 12/17 당시 · SENSOR-LINK-70 · OFF·P·PI 공중 시험용 소스 반영

[두 보드 변경점](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../verification/57_Speed_Control_Build_2026-12-17_ko.md)

[교체 ZIP](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/TMR_70_replacements.zip) · [반영 전 안내 보관본](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/APPLY_ko.md) · [PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/README.md) · [비교 PDF](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/speed_modes_70_ko.pdf)

STM32·ESP32 소스 4개를 수정하고 2개를 추가했다. 6개 모두 PC 검증본과 일치한다. 두 프로젝트 모두 사용자 빌드가 성공했고 산출물에서 70회차 변경을 확인했다. 플래시와 실물 동작은 미확인이다.

다음 펌웨어 변경부터 파일명과 함수, 기존 코드에서 찾을 위치, 수정·추가할 코드와 이유를 먼저 짚어 준다. 사용자가 직접 입력할 때는 해당 부분의 완성된 코드만 제시한다. 파일 전체를 만들어 수동 교체를 맡기지 않는다. 70회차의 직접 반영 요청은 이번에만 적용한다.

ESP32 최신 빌드는 `~/.cache/tmr/esp32_wifi_link/build/`에 있다. 프로젝트 내부 `build/`에는 70회차 화면이 없는 이전 BIN이 남아 있다. [빌드 산출물 대조](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/user_build_check.json)

다음은 실제 전원 구성과 이미 플래시한 보드가 있는지 확인하는 일이다. USB 장치 번호는 재연결에 따라 달라질 수 있다.

[실물 Nav2 첫 목표 도착](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)을 우선하며 PCB 1장 검증을 병행한다. 공중에서 300 CPS를 기준으로 OFF·P·PI를 같은 방향과 조건에서 비교한다. D항은 실물 목표 도착을 측정한 뒤 검토한다. 실시간 Nav2 속도 명령과 취소·통신 중단은 PC 모의 수신기로 먼저 확인할 계획이다. 실물 목표 주행은 단차 경계, 정지 여유 및 주행 진입 조건 검증 전까지 보류한다.

다음은 전원 구성과 설치판을 확인하고 USB 전원에서 새 화면·출력 잠금을 검증하는 일이다. 이후 공중에서 300 CPS를 기준으로 OFF·P·PI의 전후진을 비교한다. 지상 정지 거리와 좌우 독립 목표를 확인한 뒤 Nav2 목표 도착을 실측하고 D항의 필요성을 검토한다. PCB 1호 검수는 병행한다.

기존 정적 검사 27개 중 5개는 68회차와 동일한 이름으로 실패했다. 별도 검토가 필요하다.

## 12/17 · SENSOR-LINK-69 · 당시 기록 · 목표 속도와 좌우 출력의 통신 검증

[PC 통신 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_69/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_69/speed_p_69_ko.pdf) · [통신 후보](../../03_Firmware/tests/speed_link_candidate/README.md)

[실물 Nav2 첫 목표 도착](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)을 우선하고 PCB 1장 검증을 병행한다. 다음은 PC에서 실시간 Nav2 속도 명령을 모의 수신기에 연결해 좌우 목표 속도와 취소·통신 중단 시 정지를 확인하는 일이다. P 전용 화면은 후순위다.

기존 ROOM-02 도착 1회·취소 6회 PC 재생은 완료했다. 현재 공중 시험용 펌웨어는 일반 주행 요청을 차단한다. 실물 속도 응답·정지 거리와 단차 경계, G4·G6 및 주행 진입 조건을 확인하기 전에는 실물 목표를 보내지 않는다.

68회차 PC 검사 248건도 재현했다. [기존 정적 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/static_checks.md)는 27건 중 같은 5건이 실패했다.

가상 엔코더와 PC용 임시 코드만 사용했다. 실물 속도 추종은 미검증이며 실제 보드 소스 변경·MCU 빌드·플래시·구동은 없었다.

마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

## 12/17 · SENSOR-LINK-68 · 당시 기록 · 출발 후 P 제어 전환과 정지 확인

[PC 통합 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/speed_p_68_ko.pdf) · [전환 코드](../../03_Firmware/tests/speed_handoff_candidate/README.md)

다음은 ESP32와 STM32가 P 시험 선택, 목표 속도, 좌우 출력과 종료 사유를 같은 회차로 주고받는지 PC에서 검증하는 일이다. 실제 출발 듀티와 Kp는 미정이다.

PC에서만 회차별로 P 제어 선택을 지정했다. 현재 통신은 시작·종료 두 전환만 보고한다. 기존 듀티 시험과 잘못 섞이지 않도록 모드·목표·회차 불일치, 종료와 KEEP이 겹치는 경우부터 확인한다.

[별도 정적 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/static_checks.md)는 27건 중 5건이 실패했다. 새 후보를 제외한 복사본에서도 같았다.

출발 7.0%와 Kp 0.10은 PC 모의 시험용이다. 실제 보드 소스 변경·MCU 빌드·플래시·구동은 없었다.

마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

## 12/17 · SENSOR-LINK-67 · 당시 기록 · P 제어 C 후보와 엔코더 갱신 시각

[PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_67/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_67/speed_p_67_ko.pdf) · [C 후보](../../03_Firmware/tests/speed_control_candidate/README.md)

다음은 기존 STM32의 두 속도 갱신 시각과 카운트·권한을 함께 전달하고 출력 제어권을 전환하는 경로를 PC에서 검증하는 일이다. 실제 펌웨어에는 아직 반영하지 않는다.

두 타이머의 속도 갱신과 카운트 시각을 맞춰 보정한다. C 검사 152건과 시각 비교 40건이 통과했다. 실제 로그의 속도 차이가 전부 시각 차이 때문인지는 미확정이다.

양쪽이 이미 회전 중인 공중 조건용 PC 후보이며 기동 로직과 실물용 Kp는 미정이다. 보드 소스 변경·MCU 빌드·플래시·추가 구동은 없었다.

마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

## 12/16 · SENSOR-LINK-66 · 당시 기록 · 같은 목표 속도와 좌우 P 제어 PC 실험

[평가 방법과 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/speed_p_66_ko.pdf)

다음은 ⑤ STM32 적용 전 PC에서 속도 제어 C 후보를 검증하는 일이다. 0 요청·미출발·엔코더 오류·기한 초과·출력 제한부터 확인한다. 시뮬레이션의 60‰ 하한은 실물에 적용하지 않는다.

52·53·54회차 공중 기록을 사용했다. 일부 듀티를 제외한 예측에서 실측과 평균 약 20 CPS씩 차이가 났다. 모델의 범위 60~79‰와 비교 계수 0.075·0.10은 PC 실험용이다. 실물용 Kp는 미확정이다.

마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

이 단계는 PC 검증부터 진행한다. 양쪽 펌웨어 실제 입력과 빌드·플래시·실물 조작은 프로젝트의 기존 사용자 작업 범위를 유지한다.

## 12/16 · SENSOR-LINK-65 · 당시 기록 · 좌우 궤도의 전진·후진 속도 비교

[분석 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/speed_65_ko.pdf)

사용자가 마지막으로 확인한 상태는 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

반면 52·53회차 양쪽 동시 감속 7.9→6.0%에서 누적 카운트는 오른쪽이 전진 6.5%, 후진 15.7% 많았다. 구동 조건과 회차가 달라 고정 듀티 보정이나 지면 속도 환산은 보류한다.

다음은 PC에서 동시 구동 기록으로 좌우 목표 속도를 같게 두는 경우의 제어 평가 기준을 정한다. 완료한 공중 시험은 반복하지 않는다.

두 모터 모두 같은 듀티를 받은 구간에서 속도와 누적 카운트가 달랐다. 실제 제어 명령은 개방 루프 듀티였으므로 목표 CPS와 제어 성능은 실측으로 간주하지 않는다.

## 12/16 · SENSOR-LINK-64 · 당시 기록 · 왼쪽 전진 한 단계 완료와 기록기 자동 종료

[실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/README.md) · [STM32 보고](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/timeline.csv) · [비교표](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/compare.csv) · [검사 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/checks.txt)

사용자가 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지를 확인했다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

54-06·59·64회차의 왼쪽 전진 10%에서 구동 중 같은 0.5초에 288·312·278카운트가 증가했다. 다음은 저장된 좌우·전후진 자료로 같은 듀티의 속도 차이를 비교한다. 완료한 공중 시험은 반복하지 않는다.

준비 중 탭을 다시 연 시점에 기록기 연결이 한 번 끊겼다. 새 실측에서는 첫 PASS 뒤 1.012초를 더 저장하고 기록기만 자동 종료됐다. 이후 같은 Chrome 연결에서 54초 이상 수신이 이어졌다. 새로고침 도중 연결 유지 여부는 보장되지 않는다. 실측 때는 탭 설정을 끝낸 뒤 대상 연결이 하나일 때 한 회차 기록기를 시작한다. 기록 중에는 로컬 파일에서 상태를 읽고 새로고침이나 추가 HTTP 조회는 피한다.

## 12/16 · SENSOR-LINK-63 · 당시 기록 · 공중에서 W 해제 후 정지 보고 두 건 확인

[실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/README.md) · [정지 전후 보고](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/timeline.csv) · [조종 탭](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/operator.txt) · [PC 대조 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/checks.txt)

사용자가 왼쪽만 잠깐 회전한 뒤 양쪽 정지, S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB 전원 유지를 확인했다. 이후 상태 5건 모두 ESTOP_ACTIVE·양쪽 출력과 속도 0이었다. ESP32 62회차·화면 표기 55·STM32 54회차와 공중 시험 상한 100‰를 유지한다.

이번 공중 시험에서 64 ms에 PWM 0, 263·363 ms에 연속 정지 보고를 확인했다. 탭과 ESP32의 경과 시간은 각각 따로 계산한다.

결과 수신 약 69초 뒤 별도 HTTP 상태 조회와 동시에 PC 기록기 연결이 닫혔다. 조종 탭 연결은 유지됐다. 두 연결이 찬 상태에서 추가 요청의 영향이 의심되며 서버 종료 사유는 미확인이다.

같은 W 해제 시험은 반복하지 않는다. 다음 실측은 [한 회차 기록기](../../03_Firmware/tests/duty_bench_candidate/observe_trial.py)를 사용하고 기록 중에는 로컬 파일에서 상태를 읽는다. 이번 원본 재생에서는 자동 종료 시점까지 두 보고가 모두 보존됐다. 실제 자동 종료 확인은 남아 있다.

## 12/16 · SENSOR-LINK-62 · 당시 기록 · 공중 시험 정지 확인과 PC 판독

[ESP32 교체 코드](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_62.md) · [재생 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/README.md) · [검사 로그](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/checks.txt)

[저장 후 PC 재검사](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/saved_checks.txt)에서 wifi_link_main.c의 7개 구간과 파일 전체가 검증본과 일치했고 기존 검사도 통과했다. 사용자가 ESP32 빌드·플래시를 마쳤다. 새 화면 24,531바이트가 BIN과 일치했고 대기 보고 65건 모두 시험 준비가 잠겼다. 공중 시험에서 실제 `t62`와 STM 원본 두 보고의 대조는 남아 있다.

설치판은 ESP32 62회차·화면 55 표기·STM32 54회차다. 공중 시험 전용 100‰ 상한은 유지한다. 이번 실물 확인은 S0 잠금·S1 OFF·LiPo 및 셀 알람 분리·두 보드 USB 전원에서 대기 잠금과 정지까지다. 구동 시험은 하지 않았다.

## 12/16 · SENSOR-LINK-61 · 당시 기록 · 정지 확인 기한과 연속 보고 비교

[28건 PC 재생 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_61/README.md) · [현재 상태](CURRENT_SESSION_CONTEXT.md)

PC 후보는 DISARM 승인과 해제 상태·양쪽 PWM 0 확인까지 기존 300 ms를 유지한다. 이 조건을 충족했을 때만 송신 시도부터 총 500 ms 미만까지 연속 정지 보고를 기다린다. 59·60회차의 후보 판정 시점은 각각 191·361 ms였다.

실물 시험·펌웨어 변경·MCU 빌드·플래시는 없었다. 설치판은 ESP32 59회차·화면 55 표기·STM32 54회차다. 실물은 기존 300 ms·1회 확인과 100‰ 상한을 유지한다. 60회차 마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo 및 BX100 분리·JP5 U5V·보드용 2핀 분리·두 보드 USB 전원·양쪽 정지다.

다음은 후보용 진단 기록과 PC 판독을 함께 검증한다. 기존 판독기는 322 ms에 확인한 모의 결과 3건을 거부했다. 이전 형식의 300 ms 검사를 보존하고, 새 형식은 마지막 두 보고의 근거와 시험 번호를 대조한다. UART 오류 카운터 증가 3건도 별도로 확인한다.

## 12/16 · SENSOR-LINK-60 · 당시 기록 · 회전 중 W 키 해제

[실측과 PC 재현](../../assets/logs/sensor_design/2026-12-16_sensor_link_60/README.md) · [현재 상태](CURRENT_SESSION_CONTEXT.md)

왼쪽 전진 중 W를 놓아 중단했고 양쪽 정지를 확인했다. ESP32 내부 확인은 261 ms, 조종 탭 요청부터 결과 기록까지는 351 ms였다.

ESP32 59회차·화면 55 표기·STM32 54회차와 100‰ 상한을 유지했다. 사용자 확인 상태는 양쪽 정지·S0 잠금·S1 OFF·LiPo와 BX100 분리·두 보드 USB 전원만 유지다. 시험 구성은 JP5 U5V·보드용 2핀 두 개 분리였다.

59회차 정상 완료와 60회차 키 해제는 반복하지 않는다. 이후 오류가 발생하면 같은 조종 세션의 요청·응답과 종료 보고 `t58`을 대조한다. 과거의 요청 거절 여부와 첫 출력 전 중단 원인은 미확정이다.

## 12/16 · SENSOR-LINK-59 · 당시 기록 · ESP32 출발·정지 시각 실물 확인

[교체 코드 ①·②](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_59.md) · [PC 확인 결과와 한계](../../assets/logs/sensor_design/2026-12-16_sensor_link_59/README.md)

[왼쪽 전진 1초 실측](../../assets/logs/sensor_design/2026-12-16_sensor_link_59/left_forward/README.md)에서 ESP32 진단 기록을 확인했다. 화면과 종료 보고 18건 모두 PASS·2/2였다. 왼쪽 +592, 오른쪽 0카운트였다.

STM32가 ARM 승인 후 48 ms에 보낸 첫 보고에서 엔코더 값은 측정 후 5 ms가 지났다. PWM 0 보고 200 ms 후 속도도 0으로 보고됐다. 별도로 ESP32는 DISARM 송신 시도 20 ms 후 승인을 받았고 91 ms 후 해제·양쪽 0을 확인했다. 91 ms는 기계적인 정지 시간이 아니다.

ESP32 59회차와 STM32 54회차다. 조종 화면은 55 표기 그대로다. 사용자가 실제 정지·S0 잠금·S1 OFF·LiPo와 BX100 분리·두 보드 USB 전원 유지를 확인했다. JP5 U5V와 보드용 2핀 분리 상태로 시험했다.

정상 종료 1회를 확인했다. 같은 시험은 반복하지 않는다. 이후 중단이나 정지 미확인이 발생하면 해당 시험의 `t58`과 조종 화면 응답 순서를 대조한다. 과거 출발 전 중단 원인은 미확정이다. 300 ms 기한·100‰ 상한은 유지했다.

## 12/16 · SENSOR-LINK-58 · 당시 기록 · 출발·정지 시각 기록 PC 검증

[모의 시험 원리 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_58/how_pc_test_ko.pdf) · [기록 형식과 검사 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_58/README.md)

설치판은 ESP32 55회차와 STM32 54회차다. 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·BX100과 보드용 2핀 분리, JP5 U5V, 두 보드 USB 전원·양쪽 정지다. 58회차는 PC 모의 시험만 했다.

다음은 ESP32의 관측 연결에만 진단을 추가할 범위를 검토해 줘. [PC 검사 코드](../../03_Firmware/tests/duty_bench_candidate/check_trace58.py)는 임시 모의 실행 파일에서만 동작한다. 기존 448바이트 버퍼와 지연, 종료 직후 기록 누락 가능성을 검토하고 실제 펌웨어 입력은 이번 회차 사용자 선택을 따라 줘. STM32와 조종 탭, 보호 조건, 300 ms 기한, 100‰ 상한은 유지해 줘. 이전 실제 승인 시각은 추정하지 마.

## 12/16 · SENSOR-LINK-57 · 당시 기록 · 첫 출력 전 중단과 정지 미확인

[6건 분석과 한계](../../assets/logs/sensor_design/2026-12-16_sensor_link_57/README.md) · [한 장 요약](../../assets/logs/sensor_design/2026-12-16_sensor_link_57/timing_57_ko.pdf)

설치판은 ESP32 55회차와 STM32 54회차다. 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·BX100과 보드용 2핀 둘 다 분리, JP5 U5V, 두 보드 USB 전원·양쪽 정지다. 이번 작업은 저장 기록만 사용했다.

57회차 분석에서 빠진 ARM 승인 시각, 무효 표본을 처리한 ESP 단계, DISARM 송신·승인·첫 정지 보고 시각을 한 회차 안에서 구분할 수 있도록 PC에서 기록 형식과 재생 검사를 설계해 줘. 보드별 시계를 따로 비교하고 기존 판정 조건은 유지해 줘. 이후 실물 기록에는 [56회차 기록기](../../03_Firmware/tests/duty_bench_candidate/README.md)를 쓰고 조종 탭과 기록기 외에 별도 HTTP 조회를 열지 마.

## 12/16 · SENSOR-LINK-56 · 당시 기록 · 한 회차 기록과 화면 전환

[기록기와 검증 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_56/README.md)를 확인했어. S0 잠금·S1 OFF·배터리 분리·두 보드 USB 전원·궤도 정지 상태야. 다음은 [53회차 실측](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md)의 첫 출력 전 엔코더 무효 두 건과 정지 미확인 네 건을 PC에서 분석해 줘. 새 구동·재시험·펌웨어 변경은 보류해. 이후 한 회차를 기록할 때는 observe_trial.py를 쓰고 조종 탭과 기록기가 열려 있는 동안 별도 HTTP 조회는 열지 마.

## 12/16 · SENSOR-LINK-55 · 재개 지시

[ESP32 교체 코드](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_55.md) · [PC 검사와 재현 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/README.md)

ESP32 55회차와 STM32 54회차의 [왼쪽 전진과 응답 순서 비교](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/left_forward/README.md)를 마쳤어. 실제 탭에서 q=423 승인 뒤 ABORTED가 왔고 50/62·+51‰와 정지 확인이 일치했어. 늦은 거절 처리는 PC에서 확인했어. 같은 시험을 반복하지 말고 이후 실물 작업에서 거절이 자연스럽게 발생하면 새로고침 전에 마지막 통신 기록을 보존해 줘. Chrome과 기록기가 연결된 동안에는 별도 HTTP 조회를 열지 마. 마지막 상태는 S0 잠금·S1 OFF, LiPo·셀 알람과 보드용 2핀 분리, 두 보드 USB 전원·정지였어. 전원·구동·빌드·플래시는 내가 맡아.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 재개 지시

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 검증 56에서 이어가자. 54회차 설치와 전진·후진 감속 각 4회를 마쳤어. S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드는 USB 전원만 유지하고 양쪽 궤도는 정지했다. JP5 U5V, XL4015 #1 보드용 2핀 두 개 분리.

04·10에서 중단 직후 화면이 결과 미확인으로 남았어. 두 기록과 check_abort_reply.py를 기준으로 실제 조종 창의 마지막 응답과 종료 순서를 확인할 방법을 검토해. 내가 직접 실물 조작을 맡아. 자동 재개나 구동 시험은 하지 마.

[실측 비교 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 재개 지시

[인수인계](CURRENT_SESSION_CONTEXT.md)와 53회차 원본을 읽고 보드는 그대로 둔 채 PC에서 이어가자. 다음 화면 재접속 시 WebSocket 종료 원인과 첫 상태 시각을 기록하는 방법부터 검토해. ARM 직후 무효 표본 2건과 정지 미확인 4건도 따로 봐. 왼쪽 100‰ 재출발은 완료했고 오른쪽은 미측정이야. 정지 기한·100‰ 상한은 그대로 유지해.

마지막 상태는 S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드 USB 전원만 유지, JP5 U5V·보드용 2핀 두 개 분리, 양쪽 궤도 정지. 전원·빌드·플래시와 실제 구동은 사용자가 맡아.

[검증 55](../verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 재개 지시

## 12/15 저녁 재개 · SENSOR-LINK-38 이후

[인수인계](CURRENT_SESSION_CONTEXT.md)와 [38회차 실측](../../assets/logs/sensor_design/2026-12-15_sensor_link_38/README.md)을 보고 PC에서 한쪽 미출발과 회전 후 정체를 구분하는 검사부터 이어가자. 공중 비교는 끝났고 직진 상한 150‰는 유지해. 마지막 상태는 S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드 USB 유지, JP5 U5V·보드용 2핀 두 개 분리, 궤도 정지야. 지상 이동과 물리 정지 거리는 미확인이야.

### 이전 재개 지시

## 12/15 저녁 재개 · SENSOR-LINK-37 이후

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [37회차 실물 기록](../../assets/logs/sensor_design/2026-12-15_sensor_link_37/README.md)을 확인하고 정지 출발과 출력 하향의 실측 준비부터 이어가자. ESP32 플래시·잠금·메뉴 확인은 끝났어. 마지막 확인 상태는 S0 잠금·S1 OFF·S2 미조작, LiPo·BX100 분리, 두 보드 USB 전원 유지, JP5 U5V·JP1 개방·JP6 장착, XL4015 #1 보드용 2핀 두 개 분리, 궤도 정지. 실제 출발·회전 유지와 물리 정지 거리는 아직 확인하지 않았어.

### 이전 재개 지시

## 12/15 새벽 재개 · SENSOR-LINK-35 이후

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [35회차 저장본 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/saved.txt)를 확인해 줘. 저속 시험 PAGE는 내가 저장했고 PC 검사까지 완료했어. ESP32가 화면을 제공하는 기존 방식으로 계속하자. v6.0.2를 재선택해 Ninja 오류를 복구했고 내가 빌드를 완료했어. 다음은 ESP32 플래시 전 전원 구성 확인이야. 아직 실물 연결은 보류해.

마지막 확인은 S0 잠금, S1 OFF, LiPo·BX100·USB 허브 분리, JP5 E5V와 보드용 2핀 두 개 연결이야. 내가 ESP32만 플래시한 뒤 무구동 상태에서 화면과 잠금·상태 수신부터 확인하자. PCB는 수령했고 1호 검수 기록은 별도로 보완해. [검증 범위와 다음 단계](../verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md)

### 이전 재개 지시

## 12/15 새벽 재개 · SENSOR-LINK-34 이후

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [34회차 모의 시험](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md)을 읽고 이어가자. ESP32 화면에 기존 조종과 분리된 저속 시험 모드를 추가할 변경안을 만들고 PC에서 검증해 줘. 제어권·놓음 정지·만료·재접속과 독립 수신기의 기록을 고려해 줘. 펌웨어는 내가 입력하니 파일과 바꿀 위치, 교체할 전체 코드로 안내해 줘. 전원 분리 유지, 실물 전송 보류.

### 이전 재개 지시

## 12/14 밤 재개 · SENSOR-LINK-33 이후

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [출발과 회전 유지 분석](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)을 읽고 이어가자. 기존 조종 화면의 W·S 고정값과 직진 변환표를 확인하고 PC에서 저속 단계 선택과 기록 방식을 설계해 줘. 정지 후 출발과 회전 중 출력 하향을 나누고, 놓음 정지·제어권·시간 초과 처리를 모의 검증해 줘. 전원 분리 유지, 실물 전송과 펌웨어 변경은 보류해.

### 이전 재개 지시

## 12/14 밤 재개 · SENSOR-LINK-32 이후

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [32회차 속도 분석](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)을 읽고 이어가자. 기존 공중·바닥 시험의 좌우 PWM과 엔코더 CPS를 방향별로 비교해 줘. 정지에서 출발한 사례와 이미 돌던 궤도가 회전을 유지한 사례를 나누고, 남은 실측 공백을 찾아보자. 50‰ 한 사례를 전체 기준으로 쓰지 말고 전원 분리 유지, 실물 전송·펌웨어 변경은 보류해.

### 이전 재개 지시

## 12/14 밤 재개 · SENSOR-LINK-31 이후

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [31회차 명령 변환](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)을 읽고 이어가자. 기존 실물 주행 기록에서 요청값·좌우 PWM·엔코더 속도·자이로를 대조하고, 저속과 곡선에서 기존 혼합식과 기하 모델 기반 변환 후보를 PC로 비교해 줘. 실제로 관측한 값과 계산값을 구분하자. 전원 분리 유지, 실제 명령 전송과 펌웨어 수정은 보류해.

### 이전 재개 지시

## 12/14 밤 재개 · SENSOR-LINK-30 이후

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [30회차 가상 취소 검증](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)을 읽고 이어가자. PC에서만 실제 명령 규격과 Nav2 속도 단위를 대조하고 기존 도착·취소 기록으로 명령 변환을 검증해 줘. 모의 수신기에서 갱신 중단과 재연결 뒤 이전 명령이 되살아나지 않는지 확인하자. 로봇 전원 분리 유지, 실물 전송·펌웨어 수정·주행은 보류해.

### 이전 재개 지시

## 12/14 밤 재개 · SENSOR-LINK-29 이후

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [29회차 취소 기록](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)을 읽고 이어가자. PC 전용 Gazebo에서 목표 취소 7 ms 뒤 관측된 전진 명령 1건을 추적해 줘. 취소 요청부터 최종 출력을 0으로 유지하고 늦게 도착한 명령이 다시 적용되지 않는지 여러 취소 시점으로 비교하자. 최종 정지와 취소 직후 추가 명령 유무는 따로 검사해 줘. 로봇 전원 분리 유지, 실물 주행 보류. Space 재시험은 생략하고 밀림 보정은 독립 검증 전까지 PC 후보로 둬.

### 이전 재개 지시

## 12/14 저녁 재개 · 회전 중 밀림과 위치 추정

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [ROOM-02 위치 분석](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)을 읽고 저장한 기록으로 회전 중 밀림에 따른 위치 차이를 검토하자. [Space 관련 정정](../../assets/logs/sensor_design/2026-12-14_space/README.md)을 반영해서 별도 재시험은 생략해. 로봇 전원은 분리 상태로 유지하고 실물 주행은 보류해.

### 이전 재개 지시

## 12/14 저녁 재개 · ROOM-02 기록 검증

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [새 지도](../../assets/logs/sensor_design/2026-12-14_room_02/README.md)부터 읽어 줘. 전원 분리 상태에서 저장한 센서와 보정본으로 AMCL을 재생하고 출발점 근처의 7개 겹침을 확인하자. 가림막과 단차를 구분하고 실물 자율주행은 보류해. Space 해제와 세 번째 접속 문제도 인수인계에 남아 있어.

### 이전 제안

## 12/14 재개 · SENSOR-LINK-29 PC 목표점 주행

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [28회차 결과](../../assets/logs/sensor_design/2026-12-14_sensor_link_28/README.md)를 읽고 이어가자. 실물 전원 분리 유지. 신발장 바닥은 방보다 5cm 낮고 단차 시작선은 아직 몰라. PC에서 가상 LiDAR·AMCL과 속도 제한을 유지하고 방 중앙 목표를 NavigateToPose로 보내 계획·추종·도착·취소를 확인해 줘. 28회차와 도착 오차와 최대 경로 이탈을 비교해 줘.

### 아래는 이전 재개 지시

## 12/14 재개 · SENSOR-LINK-27 PC 전용

[현재 인수인계](CURRENT_SESSION_CONTEXT.md) 맨 위와 [수정한 경로 계획](../../assets/logs/sensor_design/2026-12-14_sensor_link_26/README.md)을 읽고 이어가자. 신발장 쪽 기존 목표는 단차 때문에 폐기했다. 실제 경계는 아직 모른다. 19회차 원본 지도는 그 목표를 빈 칸으로 표시한다. 26회차의 아래쪽 1m 금지 구역은 PC 시험용이야. 실물 전원과 조종 창은 그대로 두고 PC 시뮬레이션에서 방 중앙 경로 추종·도착·정지·취소부터 확인해 줘.

### 아래는 이전 재개 지시

## 12/14 재개 · SENSOR-LINK-21

[현재 인수인계](CURRENT_SESSION_CONTEXT.md) 맨 위와 [검증 53](../verification/53_Room_Map_and_WiFi_2026-12-14_ko.md) 마지막 절을 읽고 이어가자. 지금 전원은 분리돼 있어. 실물 정지 조건을 먼저 확인하고 조종 창 하나와 PC 기록기에서 같은 ESP 상태가 언제 도착하는지 비교해 줘. 이전 주행·지도·AMCL 재생은 반복하지 마. 지연이 다시 나타났는지, 두 경로가 동시에 늦었는지, 원본 보존과 위치 중단이 각각 어떻게 됐는지 구분해 줘.

### 이전 회차 기록

아래 전원 상태와 다음 작업은 각 회차 당시 기준이다.

## 12/13 재개 · ROS 2 수신 시각 검증

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 [실측 보고서](../verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md)를 읽고 이어가자. S1 OFF, LiPo와 두 보드 USB 분리 상태야. 로봇에 연결하지 말고 저장한 SENSOR-LINK-03 원문으로 PC 수신기를 검증하자. 585개 상태에서 자이로 352개를 구분하고, 365~372행에서 STM32 간격과 PC 도착 간격을 대조해. 기동 묶음·재부팅·오래된 입력의 보류와 재개도 확인해. 기동·손회전·무선 정지 시험은 조건 변경 없이 반복하지 마.

### 이전 세션 이력

## 12/12 오후 재개 · BNO085 냉기동

[현재 인수인계](CURRENT_SESSION_CONTEXT.md) 맨 위의 12/12 결과부터 읽어줘. 공유기 STA에서 ESP32가 구동 명령 없이 스캔을 보내고, RViz에서 실시간 거리 변화와 왼쪽 표적의 차체 +Y 방향을 확인했어. 실물 자세 추정은 별도 후속이야. [12/09 기동 비교](../progress/2026-12-09_progress.md)와 실제 STM32 소스를 먼저 대조해줘. B2 리셋과 USB 재연결에서 기동 알림부터 설정 응답·첫 표본까지 갈리는 지점을 찾자. 내가 펌웨어를 입력하고 빌드·플래시·실물 조작을 할게. [일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md)에 맞춰 제한전원과 J7·J8 준비도 이어가자.

## 이전 세션 프롬프트

실물 LiDAR부터 이어가자. C1은 USB 수신까지 확인했어. 구동 전원을 분리한 차체에 가배치하고, 같은 상자를 차체 정면과 왼쪽으로 옮겨 가림과 축 방향을 확인해. 그 뒤 실측 좌표를 Onshape·ROS 모델에 반영하고 ESP 전원·직렬 핀과 만능기판 커넥터 위치를 정해. [시험·예상 소요 시간](../progress/2026-12-11_progress.md)

TMR 작업을 이어서 진행하자. 루트와 프로젝트 AGENTS.md, [현재 인수인계](CURRENT_SESSION_CONTEXT.md), [12/09 계측·IMU 재기동 기록](../progress/2026-12-09_progress.md)을 읽어.

12/09에 6채널 PC 환산, [입고 시험표](../verification/51_RevA3_First_Board_Inspection_ko.md) 작성, BNO085 정지·수동 회전을 마쳤어. B2 리셋에서는 3회 모두 첫 표본을 받았고 USB 재연결 3회는 TX_OK 뒤 1초 타임아웃이었어. 집에서는 냉기동 알림·설정 응답을 MCU 시각과 함께 남겨 첫 표본이 끊긴 위치를 찾아. 12/08에 J3_AUX5V는 복구했고 이후 IMU 벤치에 USB를 사용했으니 재개할 때 현재 전원 연결 상태를 확인해. 노트북만 있으면 UART 원본의 시각·순번·단위를 정리해. 제한전원 확인과 도착품별 하네스 검사도 남아 있어. [일자별 계획](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

시뮬레이션을 다시 실행할 때는 [GATE-02 결과](../verification/48_Simulation_Gate02_2026-11-24_ko.md)를 참고해. 시뮬레이션 기본 주행은 Nav2야. 주행을 재현할 때는 보고서의 P05 명령과 15 cm·무접촉·2초 정지 기준을 사용해.
