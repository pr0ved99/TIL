# Current Session Context

[1/3 마감 · 실물과 모의 결과, 원본 및 미검증 항목](../verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md) · [진행 기록](../progress/2027-01-03_progress.md)

## 1/3 · [복구 후 카펫 전진 1회 완료](../../assets/logs/sensor_design/2027-01-03_room02_forward/README.md)

[준비와 기동 대조](../../assets/logs/sensor_design/2027-01-03_usb_link/README.md)를 거쳐 W 전진 1회에서 2초 출력·TIME_LIMIT·STOPPED·LINK_OK를 확인했다. USB와 Wi-Fi의 종료 보고와 전압·자이로 25개 표본이 일치했다. 마지막 1초 평균 좌 635.3·우 623.3 CPS로 목표 500 CPS를 넘었다. 궤도 평균 110.13 mm 중 출력 종료 2 ms 전부터 추가된 양은 1.60 mm다. 영상이 없어 차체 정지 거리와 쏠림은 미측정이다.

마지막 확인은 비상정지·양쪽 저전압·좌우 출력과 속도 0, PC 조작창·기록기 종료, 허브와 두 USB 분리다. 이번 실물 허용은 끝났다. 아래는 이전 시점의 기록이다.

## 1/3 · [STM32 USB 재납땜 후 수신 확인](../../assets/logs/sensor_design/2027-01-03_usb_repair/README.md)

사용자가 STM32 USB 단자를 재납땜하고 로봇에 장착했다. 정지 상태에서 ST-LINK K1 70건이 연속 수신됐고 Wi-Fi와 시각이 겹친 40건의 전압과 순번이 일치했다. 마지막 대조는 RESTART·ESTOP_ACTIVE·양쪽 저전압·좌우 0이었다. MATCH와 주행 중 접촉 안정성은 미확인이다. 아래는 복구 전 기록이다.

## 1/3 · [USB 커넥터 파손으로 시험 종료](../../assets/logs/sensor_design/2027-01-03_room02_carpet/README.md)

**손상부 확인과 복구 전까지 재연결·통전·실물 주행 보류.** 카펫 W 전진 중 ST-LINK 기록이 끊겼고 Wi-Fi에서 RELEASE·STOPPED·LINK_OK를 확인했다. 사용자가 USB 커넥터 파손을 알리고 시험을 종료했다. PC 조작기와 기록기는 종료했다. 사후 양쪽 저전압과 USB 장치 분리를 확인했다. 영상과 STM32 최종 보고가 없어 실제 정지 거리는 미측정이다. 아래 계획은 파손 전 기록이다.

## 1/2 · [ROOM-02 목표 접근 PC 검증 완료](../../assets/logs/sensor_design/2027-01-02_nav2_approach/README.md)

이전 +10° ②의 무출력 5.695초 동안 정지 확인으로 18회 돌아갔고 400 ms 대기는 최장 255 ms였다. 시간 제한 6건과 명령 만료 1건을 PC에서 재생해 정지·반납을 확인했다. [회차별 비교](../../assets/logs/sensor_design/2027-01-02_nav2_approach/compare.html) `e6f7a2ba`에서 RPP 전방 45 cm·내부 반경 15 mm 후보는 5개 방향 15회 모두 도착했다. 가상 차체 오차 5.97~15.30 mm, 최장 18.030초다. 카펫 속도 비율 5건, 취소·센서 유실 5종도 확인했다. 실물 전송은 계속 차단한다.

다음은 실물 단계다. ROOM-02 출발 자세와 바닥 경계를 독립적으로 대조하고 감독하에 짧은 수동 주행으로 실제 속도와 정지 거리를 확인한다. 지도상의 계산 여유 143 mm를 실측값으로 쓰지 않는다. 아래 날짜별 기록의 다음 작업은 해당 시점 기준이다.

## 1/2 · [ROOM-02 출발 방향 비교](../../assets/logs/sensor_design/2027-01-02_nav2_heading/README.md)

`b6a52c72`의 PC 시험에서 출발점과 목표를 고정하고 모형과 AMCL의 방향을 함께 바꿨다. `2de9d37e` [15회 비교](../../assets/logs/sensor_design/2027-01-02_nav2_heading/compare.html)에서 Nav2는 9회 도착했고 모형은 7회 30 mm 이내였다. −10° ③과 −5° ①은 마지막 피드백 때 이미 모형이 반경 밖이었다. +5°와 +10°는 모두 TIME_LIMIT으로 STOPPED까지 확인했고 PC 반납 확인은 누락됐다. 기본값과 실물 송신 경로는 유지했다. 다음은 +10° ②의 방향 전환 조건과 5.695초 동안 PWM 0이 이어진 이유를 PC에서 분리하는 일이다.

## 1/2 · [ROOM-02 이동 중 Nav2와 DV1 연결](../../assets/logs/sensor_design/2027-01-02_nav2_dv1_motion/README.md)

`adcb5c03` 실행기와 `2bd5ff4a`의 PC 보드 모형에서 목표 하나당 시작·갱신·취소·정지 회신·반납을 확인했다. [8건 비교](../../assets/logs/sensor_design/2027-01-02_nav2_dv1_motion/compare.html) `67ed2d2d`에서 Nav2 도착 5건, 진행 부족 중단 1건, 의도한 취소 2건이다. 8건 모두 소유자 0을 확인했다. 22시 47분 출발 추정값과 기본 설정에서 오차 57.71 mm, 방향 보정 가중치 4 후보에서 28.35~29.61 mm다. 후보는 PC에만 있다. 취소 2건의 내부 FollowPath 결과 수신 오류와 실물 이동 성능은 미확인이다.

## 1/2 · [ROOM-02 정지 실시간 통합 완료](../../assets/logs/sensor_design/2027-01-02_room02_rviz/README.md)

22시 47분에 C1·휠·IMU·EKF 입력과 AMCL, 전역·지역 C1 비용 지도, [RViz 경로](../../assets/logs/sensor_design/2027-01-02_room02_rviz/rviz.png)를 함께 확인했다. 실측 `e710d91d`에서 C1 145장, 출발 비용 153·155, 경로점 22개, 속도 목표 10건 후 PC 취소. S0 잠금·PWM 0·종료 후 양쪽 저전압을 확인했다. 실물 주행 송신은 없었다. 공분산 신뢰도와 실제 이동 성능은 미확인이다.

## 1/2 · [Wi-Fi 실시간 수신과 EKF](../../assets/logs/sensor_design/2027-01-02_room02_wifi_ekf/README.md)

엔코더와 IMU 약 10 Hz, /odom 30 Hz를 확인했다. EKF 추정값·/odom·차체 TF 922건이 일치했다. 정지 중 30.7초간 추정 방향 변화는 +0.241°였다. PC 수신과 기록을 종료했다. 이번에는 라이다 시작 요청과 주행 명령을 보내지 않았다.

## 1/2 · [USB선 고정 후 ROOM-02 경로 생성](../../assets/logs/sensor_design/2027-01-02_room02_cable/README.md)

오른쪽에 있던 USB선을 고정했다. 원본 오른쪽 반사 스캔 0/153장, 계획 반경 안에 추가된 장애물 0칸. 기존 C1 설정으로 전역·지역 출발 비용 136·138, 경로점 24개, 속도 목표 10건 후 PC에서 의도대로 취소했다. 139~153번째의 앞쪽 점은 측정 완료 표시 뒤에만 잡혔다. S0 잠금·출력 0과 종료 후 양쪽 저전압을 확인했다. 실물 목표 주행은 아직 하지 않았다.

## 1/2 · [C1 장애물과 Nav2 출발 거절](../../assets/logs/sensor_design/2027-01-02_room02_obstacles/README.md)

`77a639be`에서 정지 미리보기의 전역·지역 지도에 C1을 선택적으로 연결했다. 정지 녹화 두 건에서 출발 비용 253, 계획 거절 208, SET 0건과 RELEASE를 확인했다. 20시 10분 원본에서 25 cm 이내 반사점을 장애물 표시에서만 뺀 PC 비교는 경로가 생겼다. 실시간 설정에 이 제외 조건을 넣지 않았다. PC 검사 540건 통과. 실물 송신과 펌웨어 변경은 없다.

사용자는 차체 중심에서 앞쪽 약 4 cm, 오른쪽 약 16 cm의 반사점 위치에 USB선이 있었다고 확인했다. 고정 후 비교는 위 기록을 따른다.

## 1/2 · [ROOM-02 실시간 정지 센서와 Nav2](../../assets/logs/sensor_design/2027-01-02_room02_live/README.md)

20시 10분에 실물 C1·휠·IMU·EKF와 PC Nav2를 동시에 실행했다. `2e24aee9`에서 경로점 22개, SET 10건, 취소 확인. 실물은 S0 잠금·PWM 0, 후속 양쪽 저전압까지 확인했다. 9번 스캔 한 건 누락, 최대 간격 200.676 ms. 현재 C1은 위치 추정과 갱신 감시에 쓴다. 실물 제어권 요청과 Nav2 구동은 없었다. 이후 PC 재생에서 C1을 비용 지도에 연결했다.

## 1/2 · [Nav2의 센서 유실 처리](../../assets/logs/sensor_design/2027-01-02_nav2_sensor_loss/README.md)

`a30ae0e8`에서 목표 승인과 속도 갱신에 네 센서의 시각 검사를 연결했다. 정상 재생 2건과 개별 입력 유실 4건을 확인했다. `145aec89`의 보드 모형에서 정지·제어권 반납 및 불완전한 회신 거부도 확인했다. PC 검사 525건 통과. 실물 주행 송신·펌웨어 변경은 없었다. 19시 31분 출발 위치를 독립적으로 대조할 자료는 없다.

## 1/2 · [현 설치판 C1·엔코더·자이로와 ROOM-02 대조](../../assets/logs/sensor_design/2027-01-02_room02_stationary/README.md)

USB 연결 상태에서 Wi-Fi로 정지 스캔 120개를 받았다. 108개 평가 스캔의 유효점 97.23%가 지도 점유 칸 중심 10 cm 이내였다. 같은 MCAP을 PC에서 재생해 승인·좌우 목표 10건·취소 시각을 센서 헤더와 대조했다. 실물에는 주행 명령을 보내지 않았다. 독립 기준점의 위치·방향 오차는 미확인이다.

## 1/2 · [ROOM-02 정지 기록으로 Nav2 실행](../../assets/logs/sensor_design/2027-01-02_nav2_room_preview/README.md)

기존 보정 지도에서 12월 14일 정지 기록을 사용했다. AMCL과 Nav2가 같은 센서 기록을 사용했고 경로와 SET 10건을 생성한 후 목표 취소를 확인했다. 현재 로봇에서는 별도로 정지 상태를 수신했다. 후속 실측은 위의 1월 2일 정지 스캔 기록에서 확인한다.

## 1/2 · [Nav2 입력과 기존 센서 통합 재사용](../../05_ROS2_Integration/bench/nav2_first_goal/nav2_input.md)

기존 EKF·AMCL의 실물 동시 사용은 [12월 14일](../../assets/logs/sensor_design/2026-12-14_sensor_link_25/README.md)에 확인했다. 이번 PC 작업은 Nav2 목표 승인과 속도 입력을 DV1 세션에 연결했다. 로컬 모의 액션과 저장 자료를 사용했다. 후속 [정지 스캔 확인](NEXT_SESSION_START_PROMPT.md)을 준비한다. 실제 명령은 보내지 않았다.

## 1/2 · [ROS 2 지면 주행의 거리 제한 조정](../../assets/logs/sensor_design/2027-01-02_nav2_travel/README.md)

`b89e224f`에서 STM32가 승인한 DV1 ROS 2 지면 세션에만 2,100카운트 시험 제한을 해제했다. Nav2와 ROS 2 수동 주행 모두 해당한다. 브라우저 시험은 기존 기준을 유지한다. [교체 코드와 적용 범위](../../03_Firmware/tests/common_drive/ros_ground_travel.md)에 설명했다. ESP32 변경은 없다.

`214563dd`의 [수정 전후 비교](../../assets/logs/sensor_design/2027-01-02_nav2_travel/compare.html)에서 60 cm 모의 목표에 두 번 도착했다. 가상 차체 위치 오차 20.0 / 29.7 mm, RELEASE·정지·제어권 반납, 이후 속도 176건 모두 0이다. [검증 72](../verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)에서 STM32 새 Debug ELF의 거리 분기와 설정을 확인했고 사용자가 Run을 완료했다. 17차까지의 실물 주행은 이전 설치판 기록이다. ESP32는 그대로다.

17시 51분 [USB 단독 기동](../../assets/logs/sensor_design/2027-01-02_dv1_ground_usb/README.md)에서 274건 모두 MATCH·ESTOP_ACTIVE·양쪽 저전압·좌우 0이었다. 사용자가 준비 잠금과 정지를 확인했다. [기존 전후진 대조](../../assets/logs/sensor_design/2027-01-02_common_drive/straight_stop/README.md)에서 마지막 1초 평균은 전진 624.8, 후진 633.9 CPS로 두 방향 모두 500 CPS를 넘었다. 출력 종료 요약과 최종 궤도 평균의 차이 1.51 / 1.30 mm는 엔코더 환산치다. 실제 정지 거리 측정에는 시간 기준과 외부 위치 자료 대조가 남아 있다.

## 1/2 · [Nav2 목표와 DV1 제어권 연결](../../assets/logs/sensor_design/2027-01-02_nav2_session/README.md)

PC 구현 `0cef404d`, 두 묶음 원본·판독·[비교 그래프](../../assets/logs/sensor_design/2027-01-02_nav2_session/compare.html) `3753f70d`. 목표 승인 후 새 속도 0으로 시작한다. 주행 중 0과 목표 종료를 구분했다. 15 cm 도착·취소·강제 진행 실패·거리 제한을 각각 두 번 실행했다. 8회 모두 두 보드 모의 환경에서 정지와 연결 종료 후 제어권 해제를 확인했다. PC 검사 91건과 모의 보드 검사 31건 통과.

**수정 전 관측**　이전 속도 환산 시험에서 도착한 60 cm 목표에 STM32 이동 감시를 포함하자 두 번 모두 왼쪽 2,101카운트에서 `distance`로 출력을 차단했다. 가상 차체 이동은 180.06 / 179.62 mm였다. `FAULT`를 받으면 Nav2를 취소하고 자동 재시작하지 않는다. 이 시점까지는 펌웨어에 변경이 없었다.

## 1/2 · [Gazebo 60 cm 목표 · 500 CPS 폐루프 비교](../../assets/logs/sensor_design/2027-01-02_nav2_dv1_loop/README.md)

시뮬레이션 실행기 `aac3e3f5`, 원본과 검사 `a13f0ce0`. 기존 진행 조건 50 cm·10초에서 429.13 mm 이동 후 Nav2 진행 실패 105가 발생했다. 모의 진행 거리만 20 cm로 변경해 3/3회 도착했다. 목표 허용 반경 30 mm, 방향 0.12 rad, 진행 제한 10초 유지. 가상 차체 정지 오차 중앙값 23.19 mm, 시간 중앙값 13.729초. PC 검사 71건과 원본 116개 대조 통과.

기존 호출은 그대로이며 `--xy-mm 30 --dv1-progress-mm 200`을 줄 때만 새 비교 조건을 쓴다. 실제 모터 PI·통신 지연·제어권 처리는 포함하지 않았다. 이후 목표별 제어권 시험은 위 기록을 참조한다.

## 1/2 · [Nav2 60 cm 명령을 DV1에 PC 재생](../../assets/logs/sensor_design/2027-01-02_nav2_dv1/README.md)

두 시간축으로 여섯 기록을 각각 재생했다. 12건 모두 가감속과 좌우 속도 보정, 종료와 반납을 확인했다. 방향 전환 세 번은 별도 모의 입력이다. PC 검사 226건 통과. 실물 연결과 펌웨어 변경은 없었다.

ROS 2 변환 단계에서 이동 명령 1,077개 중 1,055개를 500 CPS에 맞춰 비례 축소했다. 직진 최고 목표는 약 43.26 mm/s다. 새 0으로 시작하고 목표 결과를 RELEASE로 잇는 동작은 재생기에서만 처리했다. 이후 Gazebo 폐루프 비교를 마쳤다.

## 1/2 · [DV1 17차 · 우회전 중 D키 해제 확인](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_17/README.md)

5초 상한에서 1,071 ms 출력 후 사용자 D 해제로 정지했다. 정지·반납과 재출발 없음을 확인했다. `fe404a27`에 원본과 재생 검사를 저장했다. PC 350건과 원본 대조가 통과했다. 사용자 전원 종료 보고와 S0 잠금·양쪽 저전압·좌우 0을 확인했고 조작창과 기록기를 닫았다. 기록 종료 당시 두 USB는 인식됐다. 1회 조작은 종료됐다.

첫 유효 번호를 그대로 사용했다. 늦은 번호를 건너뛴 뒤 새 번호로 시작하는 경우는 PC에서만 검증했다. [다음 작업](NEXT_SESSION_START_PROMPT.md)

## 1/2 · [DV1 첫 시작 번호 선택 · PC 수정과 11~16차 재생](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_start_window/README.md)

PC `dee66e51`에서 첫 시작 요청 전에 S41의 나이를 두 번 확인한다. 60 ms 이상이면 키를 유지하는 동안 기존 700 ms 안에 같은 연결의 새 표본과 새 번호를 기다린다. 이미 보낸 요청은 재시도하지 않는다. 보드와 시간 제한은 그대로다.

16차의 첫 표본은 ESP32에서 44 ms, PC 수신 시 약 102 ms로 추정됐다. 11·13·15차도 첫 번호를 건너뛰었다. PC 검사 350건과 원본 대조가 통과했다. 실물 비교는 이후 17차에서 진행했다.

## 1/2 · [통합 창 16차 · 시작 기한 만료](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_16/README.md)

우회전 전용 5초 선택을 추가했다. 사용자 D 입력 1회 후 ESP32가 STM32로 BEGIN을 쓰기 전에 `begin_timeout`을 보고했다. SET 0건, 새 기동의 상태 1,598건 모두 PWM 0이었다. 사용자 미기동·전원 종료 보고와 S0 잠금·양쪽 저전압·좌우 0을 확인했다. 조작창과 기록기는 종료했다.

PC에서 미배정 세션의 0을 기동 변경으로 표시하던 문제를 수정했다. PC 검사 323건 및 원본 재생을 통과했다. 실제 기한과 보드 설정은 유지했다. 16차는 주행 전에 끝났다.

## 1/2 · [통합 조작기 후진 15차와 전후진 비교](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_reverse_15/README.md)

사용자가 카펫 후진과 전원 종료를 보고했다. 2초 출력 후 정지와 PC 반납을 확인했다. 12~15차로 통합 조작기 네 방향을 각 1회 확인했다. 15차 허용은 종료됐다. 조작창과 기록기는 닫았으며 종료 때 두 USB는 인식됐다. 두 기록 사이 전압 하강 구간에서 USB 5개 표본이 비었다. 두 번째 기록 마지막 100건은 S0 잠금·양쪽 저전압·좌우 0이다.

후진 마지막 1초 평균은 좌 −636.9·우 −630.9 CPS였다. 전후진 모두 목표 500 CPS보다 빨랐고 적분 보정 하한을 가정한 계산이 당시 PWM과 일치했다. 내부 적분값은 직접 읽지 않았다. 펌웨어 및 설정은 유지했다. [다음 작업](NEXT_SESSION_START_PROMPT.md)

## 1/2 · [통합 조작기 실물 전진 14차](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_forward_14/README.md)

카펫에서 `--only w` 전진 한 번, 2초 출력·정지·PC 반납을 확인했다. 사용자가 완료와 전원 종료를 보고했다. 마지막 100건은 S0 잠금·양쪽 저전압·좌우 0이었다. 두 USB는 기록 종료 시 인식됐고 PC 조작창과 기록기는 닫았다. 14차 허용은 끝났다.

후반 1초 평균은 목표 500 CPS에 좌 629.3·우 620.3 CPS였다. 좌우 순변화는 +1,299 / +1,230카운트다. 평균 환산량 109.4 mm와 자이로 추정 −0.37°는 외부 기준과 대조하지 않았다. 펌웨어·PI 설정을 유지했다. [다음 작업](NEXT_SESSION_START_PROMPT.md)

## 1/2 · [통합 조작기 실물 좌회전 13차](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_13/README.md)

기존 펌웨어와 PC 조작기에서 `--only a`로 한 번 진행했다. 카펫에서 2초 출력 후 정지와 PC 제어권 반납을 확인했다. 사용자는 좌회전 완료와 전원 종료를 보고했다. 좌 −867·우 +742카운트, 출력 종료 이후 상태 940건 모두 PWM 0이었다. 마지막 100건은 비상정지·양쪽 저전압·좌우 0이었다. 기록 종료 시 두 USB는 인식됐고 기록기와 조작창은 닫았다. 이번 1회 허용은 끝났다. [다음 작업](NEXT_SESSION_START_PROMPT.md)

## 1/2 · [통합 조작기 실물 우회전 12차](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_12/README.md)

PC `eb95291e`의 우회전 전용 설정과 기존 보드로 2초 출력 후 정지·반납을 확인했다. 마지막 SET과 RELEASE 거절 후에도 PC가 같은 세션의 LINK_OK까지 받았다. 사용자는 우회전·양쪽 정지·재출발 없음·전원 종료를 확인했다. 두 USB는 기록 종료 시 인식됐고 PC 조작기와 기록기는 닫았다. 이번 허용은 종료했다. [다음 작업](NEXT_SESSION_START_PROMPT.md)

## 1/2 · [통합 수동 조작기 PC 확인](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_manual.md)

기본 실행은 송신 없는 미리보기다. W·A·S·D와 방향키, 마우스로 좌우 목표를 확인할 수 있다. ROS 2·조작창 275건과 보드 제어 코드 PC 검사 114건을 통과했다. 실물 모드는 조작 준비 후 새 입력 한 번만 받는다. 이 단계는 PC 검사만 했고 이후 12차에서 실물을 확인했다. [다음 작업](NEXT_SESSION_START_PROMPT.md)

## 1/2 · [ROS 2 우회전 11차](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_11/README.md)

PC `cb1ed716`과 1/1에 설치한 두 보드로 2초 구동 후 LINK_OK·STOPPED·TIME_LIMIT를 확인했다. 37건 모두 승인돼 이때까지 마지막 요청 거절 후의 반납은 모의 검사만 통과한 상태였다. 사용자가 우회전·전원 종료를 보고했고 마지막 USB 100행은 S0 잠금·양쪽 저전압·좌우 0이었다. [진행 기록](../progress/2027-01-02_progress.md)

## 1/1 밤 · [정리 후 ROS 2 우회전 10차](../../assets/logs/sensor_design/2027-01-01_drive_refactor/ros2_turn_10/README.md)

기존 5차와 같은 2초 출력과 17회 갱신, 우회전 뒤 정지·재출발 없음을 확인했다. 보드가 시간 종료한 직후 마지막 SET이 거절됐다. PC는 거절을 LINK_STOP보다 먼저 받아 반납 확인을 마치지 못했다. 재시도는 없었다.

[PC 우회전 창](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)은 이후 같은 상황에서 RELEASE를 한 번 보내고 원래 기한까지 정지·반납 회신을 확인하도록 수정했다. 10차 원본은 반납 미확인으로 유지했고 모의 검사에서 두 도착 순서를 검증했다. 이때 펌웨어 변경은 없었다. 1/2에 수정한 PC로 실물 반납을 확인했다.

## 1/1 오후 · TRK183 두 보드 설치 후 USB 대기 확인

[원본과 판독 결과](../../assets/logs/sensor_design/2027-01-01_drive_refactor/README.md) · [진행 기록](../progress/2027-01-01_progress.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md)

사용자가 두 보드 설치와 준비 잠금·정지를 확인했다. STM32 3444388417과 ESP32 2389512843으로 약 75초간 MATCH·비상정지·양쪽 저전압·좌우 0이었다. 새 설치판에서 주행하지 않았다. 다음 비교 대상은 12/31 ROS 2 우회전 5차다.

## 1/1 새벽 마감 당시 · 노트북에서 재개

[마감 기록](../progress/2027-01-01_progress.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md)

마지막 실물 시험은 [9차 제어 소켓 종료](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)다. 사용자가 정지·재출발 없음·전원 종료를 확인했다. 이후의 Gazebo 비교와 펌웨어 정리는 PC에서 진행했다. 새벽 마감 때까지는 정리한 소스를 설치하지 않았다.

다음에는 오른쪽 목표 −500 CPS와 입력 −460 CPS가 어떻게 −155‰가 되는지 따라간다. 주행 관련 검사와 별개로 [기존 계약 검사](../../03_Firmware/tests/test_firmware_contract.py) 6건은 변경 전후 모두 실패했다. 원인과 수정 범위는 미확정이다.

## 1/1 · 주행 코드 이름 변경

[현행 PI 코드 72줄 해설](../../03_Firmware/tests/common_drive/drive_pi_walkthrough.md) · [대조표와 PI 예제](../../03_Firmware/TRK183_Drive_Names_ko.md) · [검사 결과](../progress/2027-01-01_progress.md)　`1cac07e6`에서 보드 소스 파일 5개와 함수 14개의 이름을 바꾸고 PI 변수에 단위를 표시했다. `80466e4d`에서 과거 안내서가 당시 소스를 가리키도록 연결했다. 설치판은 그대로다. 현행 소스에서 `drive_handle_frame`부터 `track_apply_duty`까지 따라가면 된다.

## 1/1 · STM32 UART 응답 오류 시험 분리

[1월 1일 기록](../progress/2027-01-01_progress.md) · [변경 근거와 검증](../../03_Firmware/TRK183_Cleanup_Audit_ko.md) 8절　`eab2dd71`에서 UART 오류 시험 13개를 분리했다. 모터 출력 시험은 기존 위치에 남았다. 모두 꺼져 있고 TRK183과 동시에 켜면 전처리가 거절한다. `1e1d3c56`에서 지연·누락 PC 검사도 복구했다. 보드 설치판은 그대로다.

다음 복습은 [UART 진입점](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1282-L1314)에서 DV1 분기를 찾아 PI 목표와 출력을 따라간다. [정지 처리](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1090-L1118)는 응답보다 먼저 출력을 끈다.

## 12/31 저녁 · STM32 이전 듀티 시험과 ESP32 시험 화면 분리 완료

[현행 PI 흐름과 변경 근거](../../03_Firmware/TRK183_Cleanup_Audit_ko.md) · [파일별 확인표](../../03_Firmware/TRK183_File_Inventory_ko.md)　`583349ee`에서 [기존 본문 901줄](../../03_Firmware/stm32_uart_mvp/Core/Src/duty_bench.inc)을 분리했다. [UART 진입점](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1282-L1314) → `drive_runtime.inc` → `track_controller.inc` 순서로 복습할 수 있다. 현행 PC 검사도 이전 화면을 참조하므로 시험 폴더를 일괄 이동하지 않는다.

`a8f0925e`에서 [ESP32 화면 선택](../../03_Firmware/esp32_wifi_link/main/ui/duty_page.inc#L1-L8)과 [TMR 176 본문](../../03_Firmware/esp32_wifi_link/main/ui/duty176.inc)을 분리했다. 8개 설정의 HTML이 각각 분리 전과 같고 PC 검사 575건을 통과했다. `82cc98bf`부터 C-47 안내는 당시 버전과 대조한다. 보드 설치판은 그대로다.

다음 복습은 ESP32에서 [현재 TRK183 화면](../../03_Firmware/esp32_wifi_link/main/ui/track_control_page.inc)과 [PI 설정](../../03_Firmware/esp32_wifi_link/main/ui/pi183.inc)을 열고, 같은 목표값이 STM32에 도착해 출력으로 바뀌는 경로를 따라간다.

## 12/31 오후 · DV1 4단계 카펫 우회전과 제어 소켓 유실 확인 완료

[검증 71](../../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md) · [31일 근거](../progress/2026-12-31_progress.md) · [다음 대화](NEXT_SESSION_START_PROMPT.md)

같은 TRK183 PI DV1 설치판에서 [단독 5차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)를 한 번 진행했다. PC c264b3af가 LINK_OK·STOPPED·TIME_LIMIT와 100 ms 간격의 두 정지 표본을 받았다. 사용자가 우회전·정지·종료를 확인했다. 최종 100건은 양쪽 저전압·S0 잠금·좌우 0이다. 기록기가 끝났을 때 두 USB는 인식됐다.

[6차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_06/README.md)는 같은 설치판으로 진행했다. 사용자가 잠깐 우회전·정지·재출발 없음을 확인했다. 302 ms에 왼쪽 속도 0으로 feedback 정지했고 PC는 LINK_ABORTED·STOPPED·FAULT를 받았다. 마지막 100건은 저전압·S0 잠금·좌우 0이었다. 15시 30분 25초 기록 종료 뒤 두 USB는 인식됐다.

[PC 취소 처리](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md) 1ea5ee06은 미완료 수신 중에도 버튼을 확인한다. 보드 변경은 없다.

[7차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_07/README.md)는 사용자가 오른쪽으로 조금 움직인 뒤 정지했다고 확인했다. STM32는 첫 PI 계산 시점에 왼쪽 속도 0으로 300 ms 만에 출력을 껐다. PC가 OUTPUT_OFF·FAULT를 먼저 받아 마우스를 놓아도 RELEASE를 전송하지 않았다. 이후 2,308건에 추가 PWM이 없었다. 종료 중 차체를 만지거나 옮겼다는 사용자 보고를 별도로 기록했다. 15시 46분 24초 기록 종료 시 마지막 100건은 MATCH·비상정지·양쪽 저전압·좌우 0이었다. 두 USB는 계속 인식됐다.

[8차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_08/README.md)에서 사용자가 카펫 우회전 중 버튼을 놓고 정지·재출발 없음·종료를 확인했다. PC 849f7100은 최대 5초로 설정했고 STM32 출력은 1,830 ms였다. PC가 해제 약 547 ms 뒤 LINK_OK·STOPPED·RELEASE를 받았다. 출력 종료 뒤 2,323건 모두 PWM 0이었다. 15시 59분 18초 기록 종료 시 최종 100건은 MATCH·비상정지·양쪽 저전압·좌우 0이고 USB 두 장치는 계속 인식됐다.

[9차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)에서 사용자가 잠깐 우회전 후 정지·재출발 없음·종료를 확인했다. PC b4c02cf8에서 제어 소켓만 닫았다. STM32 총 출력 312 ms, 사유 cancel, ESP32는 OUTPUT_OFF·STOPPED를 받았다. 이후 2,198건 모두 PWM 0이었다. 16시 14분 37초까지 마지막 100건은 CANCEL·비상정지·양쪽 저전압·좌우 0이었다. PC에 두 USB가 남아 있었다.

4단계는 제어 소켓 유실 범위에서 마쳤다. 재접속 뒤 과거 명령 거부는 PC 모의 검사까지다. 이번 1회 조작은 종료됐다. 자동 접속·구동은 없다.

[실측 17건](../../assets/logs/sensor_design/2026-12-31_drive_odometry/README.md)의 USB 카운터와 무선 엔코더 순변화가 모두 일치했다. 단독 4차는 USB 자이로 36개 중 무선 32개, 최대 공백 300 ms다. 제어 상태를 PC에서 재생하면 17번째에 자이로 불연속으로 중단된다.

[USB 기록의 EKF 재생](../../assets/logs/sensor_design/2026-12-31_drive_ekf/README.md) · [그래프](../../assets/logs/sensor_design/2026-12-31_drive_ekf/compare.html)　17건 × 10가지 갱신 시점에서 시각 기준만 바꾸면 최종 위치 차이가 최대 0.010 mm였다. 2초 우회전 영상의 중앙 이동 추정 13.12 mm에 두 EKF 결과는 약 0.18 mm다. 당시 PC 검사 93건이 통과했다.

[영상 기준점 대조](../../assets/logs/sensor_design/2026-12-31_drive_reference/README.md) · [거리 비교](../../assets/logs/sensor_design/2026-12-31_drive_reference/compare.html)　ROS base_footprint와 영상 모두 궤도 중앙을 기준으로 했다. 2초 회차에서 첫 프레임의 중앙은 약 0.11 mm 차이였다. 거리 차이를 전부 설명하려면 평면상 최소 19.40 mm가 필요하다. 기준점을 다시 잡은 13.05 mm와 궤도 외곽에서 측정한 10.92 mm도 차이가 있어 미끄러짐의 크기는 확정할 수 없다. PC 검사 100건 통과. 보드와 EKF 설정은 유지했다.

[ROOM-02 위치 추정 재생](../../assets/logs/sensor_design/2026-12-31_drive_room/README.md) · [비교 화면](../../assets/logs/sensor_design/2026-12-31_drive_room/compare.html)　12월 14일 지도 제작과 별도인 19·24·25회차에서 초기 정렬에 쓴 스캔을 빼고 4,471개를 평가했다. 직전 스캔까지의 AMCL 보정을 적용해 19회차 전체 일치율은 86.59 → 91.55%, 마지막 16개는 69.45 → 97.40%였다. 거울과 가림막 표시 부근 1,236~1,251번은 44.09%로 낮았다. PC 검사 119건 통과.

[첫 목표 경로 대조](../../assets/logs/sensor_design/2026-12-31_drive_route/README.md) · [지도](../../assets/logs/sensor_design/2026-12-31_drive_route/compare.html)　89회차 가상 경로와 19회차 최저 일치 구간의 최단 거리는 1.92 m였다. 출발 후 0~64 cm에서 위치 차이 10 cm, 방향 차이 15° 이내인 실물 기록을 찾았다. 지정 목표에 가장 가까운 자세는 3.85 cm 떨어졌으나 방향이 153.4° 달랐다. PC 검사 128건 통과.

[60 cm 목표 주행](../../assets/logs/sensor_design/2026-12-31_drive_goal60/README.md) · [회차별 비교](../../assets/logs/sensor_design/2026-12-31_drive_goal60/compare.html)　Nav2 도착 3/3, Gazebo 차체 중심 기준 반경 50 mm 이내 2/3. 2차는 정지 후 추정 46.803 mm, 차체 50.096 mm였다. 0 명령 이후 38~40 ms에 정지 표본을 확인했고 이후 추가 구동은 없었다.

[Nav2 위치 허용 반경 50·30 mm 비교](../../assets/logs/sensor_design/2026-12-31_drive_goal30/README.md) · [거리와 감속 그래프](../../assets/logs/sensor_design/2026-12-31_drive_goal30/compare.html)　30 mm 설정에서 도착 3회, 차체 오차 23.255~32.692 mm로 공통 50 mm 기준을 3회 모두 통과했다. 마지막 전진 명령 중앙값 55.6 → 32.4 mm/s, 도착 시간 중앙값 5.827 → 6.335초. 주행 원본 87개와 두 설정의 판독 결과를 확인했고 PC 검사 233건이 통과했다. 실물 위치와 정지 여유가 확인되지 않아 Nav2 목표 전송은 보류한다.

## 12/31 · DV1 주행 중 PI 적용과 UART 회신 대기 분리

**[STM32 수정과 비교](../../03_Firmware/tests/common_drive/drive_mailbox.md)**　새 SET은 검증 후 좌우 한 쌍으로 보관한다. 주행 중 RX 처리가 끝나면 PI 출력을 적용하고, UART가 빌 때 실제 적용 순번과 최신 상태를 보낸다. 20 ms 적용 기한과 첫 기동·정지 조건을 유지했다. ESP32 변경은 없다.

**검증**　PC에서 SET 16과 TEL 송신이 겹쳐도 19·20·25 ms 세 조건 모두 수신 완료 시점인 5 ms에 새 PWM이 반영됐다. 모의 2초·5초 시간 종료와 키 해제, 비상정지의 STOPPED를 확인했다. 사용자의 STM32 Debug 빌드 후 ARM ELF에서 새 호출을 확인했다.

**[Run과 USB 준비 잠금](../../assets/logs/sensor_design/2026-12-31_common_drive/mailbox_idle/README.md)**　STM32 `cf2df20f` Run 보고 직후 415건 RESTART. 두 USB 동시 재기동 후 상태 209건 모두 MATCH·비상정지·양쪽 저전압·좌우 0이었다. 사용자가 준비 잠금과 실제 정지를 확인했다. PC 기록은 종료했다.

**[카펫 PI 5차](../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_05/README.md)**　실제 시간 설정은 2초였다. PWM을 17회 갱신하고 2,000 ms에 시간 종료했다. STM32의 STOPPED, 100 ms 간격의 정지 표본 두 개, 브라우저 LINK_OK와 제어권 반납을 확인했다. 사용자 종료 보고와 양쪽 저전압·좌우 0·두 USB 분리를 확인했다. 5초 지속과 실제 회전 방향의 별도 육안 보고는 확인하지 않았다.

**[브라우저 → ROS 2 인계 시도](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff/README.md)**　USB 단독에서 두 경로의 잠금을 확인했다. 브라우저로 2초 우회전 후 양쪽 정지를 실측했고 사용자도 방향·정지·전원 종료를 확인했다. PC 클릭 시간이 약 2초만 남아 ROS 2 요청을 보내지 않았다. S0 잠금·양쪽 저전압·좌우 0을 기록했고 기록기 종료 뒤에도 USB 장치는 인식됐다.

**[인계 2차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_02/README.md)**　브라우저 PI 2초 설정에서 337 ms 만에 TARGET_EXPIRED로 종료했다. 14번 접수 시 남은 시간은 61~63 ms, 다음 SET 전송 기록 간격은 70 ms였다. STOPPED, 양쪽 저전압·좌우 0·USB 분리와 사용자 종료 보고를 확인했다. ROS 2로 송신하지 않았다. PC 대기가 먼저 끝난 문제는 `ed9e1c08`에서 USB 기록과 연동했다. PC 112건과 가상 화면 재생을 통과했다.

**[STM32 송신 시각 변경](../../03_Firmware/tests/common_drive/drive_ack_clock.md)**　HAL이 승인한 직접 회신 A의 송신 요청 직전 시각을 기준으로 다음 SET의 전달 시간을 계산한다. 200 ms 상한과 ESP32는 유지했다. PC에서 14번 잔여 시간은 기존 63 ms에서 모의 조건별 80~86 ms로 바뀌었다. PC 검사 552건과 별도 이전판 비교 3건 통과. 사용자 STM32 Debug 빌드와 새 ELF를 확인했다. 실물 15번의 도착 시각·유실 여부는 미확정이다.

**[송신 시각 변경판 USB 확인](../../assets/logs/sensor_design/2026-12-31_common_drive/ack_clock_idle/README.md)**　사용자가 STM32 Run과 준비 잠금·정지를 확인했다. 허브 재연결 뒤 MATCH였지만 하위 장치가 약 52초 뒤 등록될 때 STM32만 재기동했다. 원인은 미확정이다. 사용자가 실물 왼쪽 버튼으로 ESP32를 한 번 재기동한 뒤 229건 모두 MATCH·ESTOP_ACTIVE·양쪽 저전압·좌우 0이었다. PC 기록 종료 시 두 USB가 인식됐다.

**[인계 3차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)**　03시 45분 브라우저 지면 PI 우회전이 2,000 ms에 끝났다. 보드 재기동 없이 제어권 1에서 2로 전환해 ROS 2 좌우 0 한 건을 접수·적용한 뒤 LINK_OK·STOPPED·RELEASE를 확인했다. 03시 49분 별도 기동의 브라우저도 2초 시간 종료했다. 사용자가 첫 인계 버튼을 눌렀고 두 번째에는 뜨지 않았다고 확인했다. PC 창은 한 번만 실행한다. 마지막 100건은 MATCH·비상정지·양쪽 저전압·좌우 0이었다. PC 기록 종료 시 두 USB는 인식됐다.

**[ROS 2 단독 카펫 우회전 1차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_01/README.md)**　사용자가 PC 버튼을 한 번 눌렀다. 첫 ARMED 보고가 직전 엔코더 표본을 실었고 3 ms 뒤 ESP32가 첫 속도 요청을 owner로 거부했다. UART SET 0건, STM32 cancel·STOPPED·FAULT, 실물 미기동. 비상정지·양쪽 저전압·좌우 0 확인 후 PC 기록을 종료했다.

**[첫 상태 보고 수정](../../03_Firmware/tests/common_drive/drive_arm_sample.md)**　STM32에서 DV1 승인 직후 표본 갱신 전 TEL만 보류한다. PC 이전판 4건·수정판 14건 및 추가 912건 통과. ESP32와 보호 기한은 유지했다. [STM32 Debug 빌드와 Run 후 통신](../../assets/logs/sensor_design/2026-12-31_common_drive/arm_sample_idle/README.md)에서 ESP32 재기동 전 RESTART 522건, 이후 MATCH 208건을 확인했다. 비상정지·양쪽 저전압·좌우 0이었다. PC 기록을 종료했다.

**[ROS 2 단독 카펫 우회전 2차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_02/README.md)**　미기동. PC가 RUN 직후 받은 WAIT를 제어권 변경으로 처리해 첫 SET 전에 취소했다. 1차의 첫 ARMED 표본 문제는 이번 실물에서 재판정할 수 없었다. 마지막 100건은 CANCEL·비상정지·양쪽 저전압·좌우 0이다. PC 조작창과 기록기를 종료했다.

**[PC 응답 대기 수정](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)**　`79e5f725`에서 첫 응답 전 같은 세션의 정지 상태만 구분했다. PC 검사 96건과 보드 모의 검사 67건 통과. STM32 `fc72ae02`·ESP32 `32eed90d` 유지. 보드 재설치는 필요 없다.

**[ROS 2 단독 카펫 우회전 3차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_03/README.md)**　`4e767339`. 첫 ARMED 표식과 SET 접수·적용, 2초 우회전, 양쪽 정지와 STM32의 STOPPED·TIME_LIMIT를 확인했다. ESP32에서 DISARMED 보고가 OUTPUT_OFF보다 10 ms 먼저 도착해 `link_inputs`로 취소했다. 정상 반납은 실패했다. 이후 재기동의 MATCH는 별도 기록이다. 사용자는 전원 종료를 보고했다. PC 기록 종료 당시 양쪽 저전압·비상정지·좌우 0, USB 두 장치는 인식 중이었다.

**[STM32 종료 회신 우선 처리](../../03_Firmware/tests/common_drive/drive_off_order.md)**　`62ba191f`. 주행 종료가 확정된 OUTPUT_OFF만 부분 수신 중에도 TEL보다 먼저 보낸다. 일시 정지용 0 목표와 기존 보호 기한은 유지했다. 이전판에서 순서가 뒤집힌 6건을 포함해 PC 검사 632건이 통과했다. ESP32 변경은 없다. 실물의 수신 분할 여부는 확정하지 못했다.

**[종료 회신 수정판 빌드·Run 후 대기 상태](../../assets/logs/sensor_design/2026-12-31_common_drive/off_order_idle/README.md)**　`5c945669`. 사용자가 STM32 Debug 빌드·Run과 MATCH·정지를 보고했다. 로컬 ELF의 종료 분기를 확인했다. ESP32 재기동 후 205건 연속 MATCH·비상정지·양쪽 저전압·좌우 0이었다. PC 기록은 종료했다. 제어권 요청과 주행은 없었다.

**[ROS 2 우회전 4차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)**　`f49ba126`. 2초 출력 후 ESP32가 OUTPUT_OFF를 첫 DISARMED보다 122 ms 먼저 받았다. 무선 기록에 STOPPED와 정지 표본 두 건이 있다. PC는 종료 직전에 보낸 마지막 속도 요청의 거절을 받고 LINK_OK를 확인하기 전에 수신을 끝냈다.

**[PC 수신 처리 수정](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)**　`c264b3af`. 같은 세션에서 시간 종료 회신을 먼저 받았을 때 마지막 SET 한 건의 거절을 기록하고 재전송 없이 정지 확인을 기다린다. PC 검사 507건 통과. 두 보드 설치판은 그대로다.

**[단독 5차](../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)**　정상 반납 확인을 마쳤다. 마지막 SET 거절 뒤에도 수신하는 경우는 모의 검증까지다.

## 12/31 · K1 수정 후 카펫 4차, PWM 적용 지연으로 중단

**[K1과 자이로 전송 순서](../../03_Firmware/tests/common_drive/k1_priority.md)**　실측 후 STM32의 `uart_mvp_protocol.c`만 바꿨다. TRK183 시험 중 K1을 먼저 보내되 더 오래된 자이로를 먼저 보내도 50 ms를 지킬 수 있으면 그 순서를 유지한다. 모의 126개 조합에서 K1 126개, 처음부터 유효했던 자이로 90개를 모두 보냈다. 사용자 Debug 빌드의 ARM ELF에 선택 함수 호출이 들어갔다. ESP32는 기존 설치판 그대로다.

**[Run과 실측](../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_04/README.md)**　허브 동시 재연결로 RESTART에서 MATCH로 복귀했다. 사용자가 직접 지정한 5초가 BEGIN에도 들어갔다. K1·자이로 각 17건이 일치했다. STM32가 422 ms에 `apply_late`로 출력을 차단했다. 브라우저는 접수 15·적용 14에서 `정지 미확인 · link_inputs`를 남겼다. 이후 속도 0, S0 잠금·양쪽 저전압을 기록했다. 차단 약 19초 뒤 위치 변화는 사용자 조정 또는 밀림 보고와 구분했다. USB가 연결된 상태에서 PC 기록을 끝냈다.

**당시 다음 작업**　PC에서 SET 16과 TEL 송신이 겹칠 때 미송신 접수 회신이 PWM 적용을 막고 종료 회신도 대조되지 않는 경로를 재현했다. 실물의 세부 순서는 미확정이다. 다음은 20 ms 기한과 수신 중 보호를 지키면서 적용과 회신 대기를 분리할 수 있는지 PC에서 검토하는 일이다. 시간 종료·정지 회신·제어권 반납과 ROS 2 실물 전환은 남아 있다.

## 12/31 · 수정 전 DV1 기동 확인, K1 표본 누락으로 614 ms에 중단

**ESP32 `32eed90d`**　[코드 변경과 재생 결과](../../03_Firmware/tests/common_drive/dispatch_wake.md). 새 목표나 종료 요청이 들어오면 UART 작업을 깨운다. 브라우저는 이전 응답을 기다리는 동안 받은 최신 요청표를 50 ms 미만일 때 한 번 사용한다. STM32의 PI와 200 ms 기한은 그대로다. 두 번째 실패 기록을 재생하면 다섯 번째 SET 전송은 419 → 399 ms다. PC 회귀 486건, 기존 웹 제어 43건, TRK183 두 구성의 ASan/UBSan 검사가 통과했다.

**[설치와 준비 잠금](../../assets/logs/sensor_design/2026-12-31_common_drive/dispatch_idle/README.md)**　사용자가 ESP32 Build·Flash 성공과 준비 잠금·정지를 보고했다. HTTP 47,322바이트가 BIN과 일치했다. 새 기동의 상태 180건은 전부 MATCH · ESTOP_ACTIVE · 양쪽 저전압 · 좌우 PWM과 CPS 0이었다.

**[카펫 PI 우회전 실측과 PC 재현](../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_03/README.md)**　사용자는 잠깐 우회전·정지·종료를 보고했다. 요청 2초, 실제 BEGIN 5초였다. 목표 19번까지 적용했고 전압 표본 544번이 ESP32에서 빠지면서 `k1_changed`로 중단했다. USB에는 전압 정상, 무선 이력에는 `X,gap`이 남았다. 브라우저는 정지 미확인으로 끝났고 이후 STM32 정지 회신·좌우 0·S0 잠금·양쪽 저전압을 확인했다. 제어권 반납은 미확인이다.

**판정 한계**　STM32의 50 ms 초과 폐기가 가장 유력하며 실제 폐기 시각은 미측정이다. ROS 2 실물 주행은 하지 않았다.

## 12/30 · 범용 주행 4단계, DV1 네 번째 목표 만료

**이전 설치판 `249fbff8`**　[카펫 PI 미기동 분석](../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/README.md)에서 STM32는 목표 세 개를 접수하고 적용 전에 `TARGET_EXPIRED`로 종료했다. 좌우 PWM은 0이었다. 브라우저가 보낸 네 번째 목표의 ESP32 도착 여부는 미확인이다. 사용자는 종료했고 저전압 복귀를 확인했다.

**수정본 `d28d10d5`**　[기존 코드·변경 이유·교체 코드와 빌드 대조](../../03_Firmware/tests/common_drive/target_expiry.md). 브라우저 DV1 최소 간격 50 ms, ESP32의 WSSET 수신·판정 기록, STM32의 종료 회신 우선 처리와 ESP32의 마지막 요청 대기 해제를 반영했다. PC 검사 469건 통과. 사용자가 두 보드 빌드·Run·Flash 성공을 보고했다. [수정본 설치와 준비 잠금](../../assets/logs/sensor_design/2026-12-30_common_drive/refresh_idle/README.md)에서 새 화면 전체와 BIN이 일치했고 TRK183 · MATCH · ESTOP_ACTIVE · 양쪽 저전압 · 좌우 0을 확인했다. 구동 명령은 없었다.

**[카펫 PI 재시험](../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_02/README.md)**　사용자는 미동작을 보고했다. 기동 전 만료로 STM32가 목표 4개를 접수하고 적용은 0이었다. 종료 원인 전달·정지 확인과 중단 후 제어권 반납은 성공했다. 비상정지와 양쪽 저전압 복귀를 확인했다. 마지막 USB 연결 종료 시각은 미확인이다.

**12/31 [TX1·DV1 송수신 대조](../../assets/logs/sensor_design/2026-12-30_common_drive/timing_compare/README.md)**　카펫 PI 5건에서 일반 표본의 수신 주기는 유지됐다. PC 이력 조회 지연은 같은 펌웨어에서 조회 방식에 따라서도 달라졌다. 수정판에서 네 번째 수락 회신은 다섯 번째 웹 수신 51 ms 전에 도착했다. 웹 수신부터 UART 쓰기 기록까지 3→18 ms로 늘어난 세부 원인과 수정 전 해당 시간은 미확인이다.

**12/31 [목표 송신 대기 복원](../../assets/logs/sensor_design/2026-12-30_common_drive/dispatch_timing/README.md)**　다섯 번째 웹 처리 진입 48847 ms, ESP32 전송 처리 48864 ms, UART 쓰기 기록 48865 ms다. 18 ms 중 17 ms가 전송 처리 전이다. 63바이트 수신 후 64번째 바이트를 추가로 기다릴 수 있음을 설치된 ESP-IDF 함수로 확인했다. 당시 버퍼에 몇 바이트가 있었는지, 실제 17 ms를 어디서 썼는지는 미확정이다.

**당시 판단**　UART 대기만 없애도 동일한 전달 시간 가정에서 네 번째 목표 만료까지 여유는 1 ms다. 이에 따라 ESP32의 UART 대기와 브라우저의 요청표 처리를 함께 수정했다. 위 12/31 기록이 최신 상태다.

## 12/30 · 범용 주행 4단계, 첫 구동 전 기록기 수정

[K1 연결 중단과 PC 기록기 수정](../../assets/logs/sensor_design/2026-12-30_common_drive/k1_stream/README.md). 카펫에서 전압 표시가 끊겨 사용자가 종료했다. 전체 TEL 4,226건의 좌우 PWM은 0이었다. PC 기록기 `4e8a3f7a`는 한 HTTP 연결에서 두 종류의 조회를 수행한다. 저전압 100초 동안 /ws 상태 1,662건을 받았고 화면 재생에 기한 초과가 없었다. PC 검사 323건 통과. ROS 2 두 노드와 모의 서버 간 송수신도 확인했다.

**당시 계획**　같은 설치판에서 [통합 기록기](../../04_PC_Serial_Control/tools/monitor_wifi183.md) 한 개와 브라우저 한 탭으로 진행한다. 브라우저 정지와 반납 확인 후 탭의 연결을 닫고 ROS 2를 연결한다. 실제 DV1 주행은 아직 미확인이다.

## 12/30 · 범용 주행 두 보드 설치, 실물 대기 확인

[역할과 흐름](../../03_Firmware/tests/common_drive/drive_runtime.md) · [코드 변경 47곳](../../03_Firmware/tests/common_drive/drive_runtime_changes.md) · [줄별 해설](../../03_Firmware/tests/common_drive/drive_runtime_walkthrough.md) · [ROS 2 입력](../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md) · [진행 기록](../progress/2026-12-30_progress.md)

시작 송신 `ee41d8e2` 이후 FEEDBACK 대조, SET·END, STM32의 기존 PI 연결, 정지 근거, 브라우저와 ROS 2 입력, Wi-Fi 판독기를 반영했다. ROS 2 PC 어댑터는 `a91322f0`이다. 모의 보드와 브라우저 등 320건 통과. 두 출처의 PWM 이력과 같은 기동에서 반납 후 새 세션을 대조했다. 기존 PWM·P는 TX1을 유지한다.

**4단계 시작**　사용자가 STM32 Run과 ESP32 Flash 성공을 보고했다. 두 보드 변경은 `249fbff8`이다. [설치 후 대기 상태](../../assets/logs/sensor_design/2026-12-30_common_drive/install_idle/README.md)에서 HTTP 100건과 두 소켓의 WAIT·소유자 없음·발급 표 없음, 화면과 새 BIN 일치를 확인했다. 실제 DV1 승인과 브라우저 정지 후 ROS 2 제어권 획득, 주행·취소·유실 확인은 남았다. 아래는 이전 단계 기록이다.

## 12/30 오후 · DV1 2단계 PC 검사 완료

[검증 70](../verification/70_TRK183_and_DV1_2026-12-30_ko.md) · [진행 기록](../progress/2026-12-30_progress.md) · [재개 순서](NEXT_SESSION_START_PROMPT.md). PC에서 337쌍을 재생했고 송신 4종 `5914a72b`를 대조했다. 1·2단계 PC 검사를 마쳤다. [공통 수신 저장본](../../03_Firmware/shared/drive_wire_rx.h#L25-L73) `4ba606ca`로 정상 1,931줄과 손상 835건을 구분했다. [SET 수신 저장본](../../03_Firmware/shared/drive_set_rx.h#L45-L75) `4524c785`도 681줄과 경계 2건을 복원하고 877건을 거부했다. [BEGIN 수신 저장본](../../03_Firmware/shared/drive_begin_rx.h#L37-L74) `559159c1`은 정상 11건과 오류 198건을 구분했다. [END 수신 저장본](../../03_Firmware/shared/drive_end_rx.h#L15-L48) `2184387e`는 정상 10건, 오류 91건과 모의 취소 회신을 통과했다. [⑤ FEEDBACK 저장본](../../03_Firmware/shared/drive_feedback_rx.h#L39-L77) `e1c90d8c`는 정상 1,238건을 복원하고 오류 160건을 거부했다.

[⑥ 회신 대조](../../03_Firmware/shared/drive_feedback_match.h#L20-L62) `01af18c2`는 여섯 행이 수정된 저장본으로 모의 회신 1,228건과 별도 44건을 확인했다. [⑦ SET 시간 판정](../../03_Firmware/shared/drive_set_timing.h#L9-L45) `1a91cbca`는 1,348건과 만료 경계 네 가지를 통과했다.

[⑧ 회신 기록](../../03_Firmware/shared/drive_feedback_history.h#L18-L38) `e1c458b5`는 저장본으로 1,281건을 확인했다. [⑨ 다음 SET 생성](../../03_Firmware/shared/drive_next_set.h#L9-L38) `3d69c3ee`까지 ①~⑨ 저장본만 사용한 [PC 통합 검사](../../03_Firmware/tests/common_drive/stage2_check.md)를 통과했다. SET 1,348건과 만료 경계 네 가지가 일치했다. 다음은 3단계 ESP32 제어권 확인이다. 실제 시계 오차와 UART 지연은 측정하지 않았다.

사용자는 코드 각 줄의 원문과 해석을 함께 읽기를 원한다. [⑤·⑥·⑧ 회신 해설](../../03_Firmware/tests/common_drive/feedback_walkthrough.md)과 [⑦·⑨ SET 해설](../../03_Firmware/tests/common_drive/set_walkthrough.md)에 각 줄의 동작과 예시를 적었다.

두 보드에는 TRK183이 설치돼 있다. PI 설정 `bbd2afe4`와 ESP32 종료 표시 `9125390e`를 확인했다. 이후 [직진 1회](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/README.md)에서 JSON·USB·무선에 STM32의 시간 종료가 일치했다. 아래 기록의 다음 작업과 전원 상태는 해당 시점에 한정한다.

## 범용 주행 인터페이스 · DV1 전송 함수 공통화 완료

[4단계 계획과 근거](../../05_ROS2_Integration/bench/nav2_first_goal/common_drive.md) · `2a3f412e`. 사용자 결정에 따라 브라우저와 ROS 2가 공통 좌우 목표를 사용한다. 도착·취소 기록에서 환산한 337쌍이 기존 직접 입력 기준값과 일치했다. 속도 0은 세션 유지, 취소·만료는 세션 종료로 구분했다. 신규 6건 포함 PC 검사 53건 통과. 기존 재생용 500 CPS와 150 ms를 사용했다. 펌웨어 변경·실물 전송은 없었다.

[좌우 목표](../../03_Firmware/shared/drive_speed_target.h)와 [시작 설정](../../03_Firmware/shared/drive_start_config.h) 저장본은 PC 검사에 통과했다. `BEGIN`에서 모드를 정하고 `SET`에서 좌우 목표를 갱신한다. [세션과 순번 저장본](../../03_Firmware/shared/drive_session.h)은 같은 세션에서 더 큰 목표 순번만 허용한다. [12월 30일 PC 검사](../progress/2026-12-30_progress.md)에서 337쌍을 재생하고 기존 UART 전송 순서 검사가 유지됨을 확인했다. 두 보드에는 아직 연결하지 않았다.

목표 200 ms와 기존 UART 300 ms를 따로 검사한다. [저장한 시간 판정 함수](../../03_Firmware/shared/drive_target_time.h)는 [PC 재생 검사](../../03_Firmware/tests/common_drive/check_target_time.py)에서 337쌍의 목표와 남은 시간이 일치했다. 취소 기록의 목표 115번은 추가 지연 67 ms에 수락했고 68 ms에 이전 세션이 만료됐다. 실제 전송 지연 상한은 미확인이다.

[종료 보고 저장본](../../03_Firmware/shared/drive_feedback.h)은 [PC 검사](../../03_Firmware/tests/common_drive/feedback_host.c)에서 접수 8·적용 7, 일시 정지, 종료, 이전 세션, 잘못된 순번과 사유를 구분했다. C11 기본 설정과 `-fshort-enums` 모두 통과했다.

[2-4 PC 재생](../../assets/logs/sensor_design/2026-12-30_common_drive/README.md)에서 두 출처의 337쌍이 일치했다. 기존 거부 14건을 모두 접수했고 첫 계산이 0 ms인 경우 10건을 선택했다.

[BEGIN 저장본](../../03_Firmware/shared/drive_begin.h)의 시작 메시지 3건과 [SET 저장본](../../03_Firmware/shared/drive_set.h#L21-L53)의 목표 메시지 681건이 [UART 초안](../../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md)과 CRC까지 일치했다. [PC 검사](../../03_Firmware/tests/common_drive/check_set.py)에서 공통 헤더 7개를 함께 쓸 수 있고 `hold_ms`는 199 ms까지 허용됨을 확인했다. 전달 시간 상한과 실제 보드 송수신은 미검증이다.

[END 저장본](../../03_Firmware/shared/drive_end.h#L13-L45)은 [PC 검사](../../03_Firmware/tests/common_drive/check_end.py) 두 설정에서 각각 10건이 CRC까지 일치했다. 공통 헤더 8개를 함께 포함해 확인했다.

[FEEDBACK 저장본](../../03_Firmware/shared/drive_feedback_wire.h#L56-L86)은 [PC 검사](../../03_Firmware/tests/common_drive/check_feedback_wire.py) 두 설정에서 각각 1,237건을 통과했다.

[공통 헤더](../../03_Firmware/shared/drive_wire_common.h#L11-L32)와 네 메시지 함수의 저장본이 [적용안](../../03_Firmware/tests/common_drive/wire_common.md)과 일치했다. [전후 비교 검사](../../03_Firmware/tests/common_drive/check_wire_common.py)에서 기본 C11과 `-fshort-enums` 각각 1,931줄·189,757바이트가 모두 같았다. 실제 UART 송수신과 정지 처리는 아직 연결하지 않았다.

## ROS 2 · Nav2 명령과 TRK183 정지 경로 대조

[경로별 근거와 재현 방법](../../05_ROS2_Integration/bench/nav2_first_goal/command_path.md) · 일반 명령 PC 재생 `1599c55d`, TRK183 검사 `bf925dae`. 89회차 Nav2의 최종 명령은 Gazebo와 PC 모의 수신기까지 전달됐다. TRK183은 시험 전용 절차로 구동하며 PC 모형의 STM32는 일반 ARM·CMD를 거부하고 DISARM에 회신했다. UART 양방향 유실 때는 마지막 유효 요청 300 ms 뒤 STM32가 출력을 끄고 ESP32는 정지 미확인으로 남았다.

보관 CSV 19개와 재분석 요약 일치, 로컬 파이프 7개 상황·ROOM-02 단위 검사 47건·TRK183 157건 통과. 112회차의 비율 제한 목표를 10 CPS 단위로 반올림하면 값이 변하는 70쌍 중 14쌍이 현재 PI 변경 폭을 벗어난다. 펌웨어 변경·빌드·설치·실물 구동은 없었다.

이후 브라우저와 공통 주행 입력을 사용하기로 했다. 속도 0과 목표 취소를 구분하고, 취소·만료 뒤 늦은 명령으로 재출발하지 않는지 확인한다. 실물 목표 전송은 보류한다.

## TRK183 · 카펫 직진과 종료 사유 실측

[실측 표·그래프·재현 방법](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/README.md) · `9c36cbd1`. 12월 29일 20시 18분, 지면 양쪽 전진 PWM 9%·2초 1회. 최종 전진량은 영상 약 42.7 mm, 엔코더 493·495카운트로 환산한 평균 42.74 mm다. 저장 JSON의 ‘STM32 설정 시간 도달 · 2000 ms · 정지 확인’과 USB 및 Wi-Fi 종료 행이 일치했다. ESP32의 `new_offer`도 별도 보존됐다. 출력 종료 후 +249·+349 ms에 두 번의 좌우 속도 0을 보고했다.

촬영 원본 IMG_0459.MOV는 30 fps다. 표시등의 마지막 점등 191번 또는 첫 소등 192번부터 194번 최대 전진점까지 1.92 또는 0.93 mm 더 갔다. 기준 시점에 따른 차이가 남는다. PC 검사 148건 통과. S0 잠금·양쪽 저전압·좌우 0 확인 후 기록기를 종료했다. 사용자가 전원 종료를 보고했고 PC에는 두 USB가 계속 인식됐다. 펌웨어 변경과 재시험은 없었다.

이후 [ROS 2 명령·정지 경로](../../05_ROS2_Integration/bench/nav2_first_goal/command_path.md)를 확인했다. 이번 영상 수치를 제동 여유로 쓰지 않는다. 실물 Nav2 목표 전송은 보류하고 속도 유지 평가는 이후 목표 주행에서 다룬다.

## TRK183 · 영상에서 출력 종료 구간 찾기

[PC 판독기와 그래프](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/video_sync/README.md) · `9ecaacaa`. 기존 카펫 우회전 영상에서 MDD10A의 두 방향 표시등이 어두워진 경계는 191~192번과 158~159번이다. 점등 시간과 STM32 기록의 차이는 각각 +30·0 ms였다. 두 기록 모두 한 프레임(33.3 ms) 이내였다. USB와 Wi-Fi 원본 대조 및 PC 검사 138건 통과. 펌웨어·배선 변경과 새 구동은 없었다.

이후 위의 직진 영상으로 같은 방법을 적용했다. 제어기와 영상 사이의 절대 시차는 미확정이다.

## 12/29 · 카펫 직진 정지 구간 영상 분석

[기존 영상 142·143 대조](../../assets/logs/sensor_design/2026-12-29_straight_stop/README.md) · 두 모터 표시등 신호가 50% 아래로 내려간 프레임부터 최대 전진점까지 0.37·0.26 mm, 직전 프레임부터는 1.49·1.51 mm다. 12월 21일 400 CPS 직진 영상 기준이며 STM32 정지 결정 시각은 영상과 동기화되지 않았다. 실제 정지 거리 및 Nav2 여유로 쓰지 않는다.

이후 위에서 MDD10A 표시등과 STM32 시작·종료 기록을 대조했다. [실물 Nav2 목표](../../05_ROS2_Integration/bench/nav2_first_goal/README.md) 전송은 보류한다. 별도 주행 없이 위의 직진 결과에서 JSON의 `stmResult`를 확인했다.

## TRK183 · ESP32 종료 사유 표시 설치 확인

[설치 대조와 PC 재생](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/stop_result_idle/README.md) · ESP32 `9125390e`. 사용자 빌드·플래시 후 수신 HTML 45,053바이트가 BIN 및 소스와 일치했다. 무선 199건은 모두 MATCH·ESTOP_ACTIVE·양쪽 저전압·좌우 0이었다. 기록기는 종료했다. 저장 소스 PC 검사 265건이 통과했고, 수신 화면으로 브라우저 검사 7건을 재생해 `apply_late` 370 ms와 `time` 2초를 구분했다. STM32의 20 ms 기한은 그대로다. 추가 구동은 없었다. 이후 직진 JSON에서 `stmResult`와 무선 종료 보고가 일치했다.

## 12/29 저녁 · 카펫 우회전 영상 대조 완료

[두 시험 기록과 그래프](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pivot_video/README.md) · TRK183 `bbd2afe4`. 영상 1은 370 ms에 `apply_late`로 종료해 5.74° 우회전했다. 영상 2는 2초를 채워 `time`으로 종료했다. 영상 우회전 38.98°, 엔코더 39.10°, 자이로 39.02°다. 영상 중앙 변위는 약 13 mm, 엔코더 모델은 0.18 mm다. 원근과 기준점 차이가 있어 이동 오차를 확정하거나 궤간을 보정하지 않았다. 사용자의 구동 전 위치 조정은 제외했다. 사용자 정지·전원 종료 보고와 양쪽 저전압을 확인했다. PC 기록기는 종료했고 USB 분리는 미확인이다.

두 건 모두 ESP32는 `new_offer`와 정지 확인을 표시했다. PC 재현 `7ad24cf8`, 관련 검사 255건 통과. 유지 명령과 PI 갱신이 겹치면 20 ms 적용 기한에 걸릴 수 있으나 실물 지연의 근본 원인은 미확정이다. 이후 위의 ESP32 표시 변경을 적용했다. 실측 당시 기한과 PI 설정은 유지했다.

## 12/29 · 지면 이동량과 회전각 비교

[실측 21건 비교](../../assets/logs/sensor_design/2026-12-29_track_odometry/README.md) · [회차 선택 그래프](../../assets/logs/sensor_design/2026-12-29_track_odometry/compare.html). PC 판독기 `336b5e12`, 검사 75건 통과. TRK183의 마지막 카펫 우회전은 정지 후 엔코더 −37.19°, 자이로 −35.93°다. 약 15 cm 직진은 142·143의 영상과 대조했다. 거리·궤간·제어 설정 그대로다. 새 실물 조작은 없었다.

이후 우회전 두 영상과 직진 한 영상을 대조했다. 실제 정지 거리 산정에는 영상과 출력 차단 시점 사이의 시차가 남아 있다. 속도 유지 평가는 Nav2 목표 주행에서 한다.

## 12/29 오후 · TRK183 고정 FF 카펫 우회전 1회

[실측과 그래프](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_fixed15_right/README.md) · 펌웨어 `bbd2afe4`. 양쪽 500 CPS·기동 15% 250 ms·고정 FF 15%·유지 상한 18%·Kp 0.1·Ki 0.2. 엔코더는 양쪽 모두 명령 방향으로 진행했고 STM32는 `time`으로 2초에 종료했다. 마지막 약 1초 평균은 좌 477·우 456 CPS였다. 우측 평균 부족과 좌측 속도 변동이 남았다. 1회 결과로 게인을 확정하지 않는다.

**사용자 결정**　속도 유지 성능은 [실물 Nav2 목표 주행](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)에서 확인한다. 이번 설정과 측정값은 비교 기준으로 보존하고 별도 속도 유지 시험과 PI 조정은 보류한다.

사용자가 카펫과 보드 USB 전원, XL4015 #1 두 플러그 분리, JP5 U5V를 확인했다. S0·S1 종료 보고와 양쪽 저전압 복귀를 확인했고 기록기는 종료했다. USB 분리는 미확인이다. 이번에는 모터 전원 인가 후 구동 전까지 약 2분이 걸렸다. 다음에는 S2 전에 설정을 마치고 결과 저장에 앞서 전원을 차단한다.

## 12/29 오후 · TRK183 PI 설정창 설치 당시

[변경 안내](../../03_Firmware/tests/track_183/pi_panel.md) · [설치 후 대조](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_panel_idle/README.md) · [기존 카펫 13번 분석](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/pi_handoff.md). 사용자 입력 소스 `bbd2afe4`, PC 판독기 `f3f8e33e`다. 양쪽 빌드·플래시 완료 보고 후 PC 검사 189건 통과, ESP32 화면과 BIN 일치, 무선 199건 모두 MATCH·ESTOP_ACTIVE·양쪽 저전압·좌우 0을 확인했다. 기록기는 종료했다.

이 시점에는 고정 FF 15%의 첫 출력을 13번 표본에 적용해 PC에서 계산했다. 이후 W 설정과 실제 첫 보정 표본을 위 실측에서 대조했다.

## 12/29 새벽 마감 · 이전 TRK183 설치 후 정지 확인

- **구동 가능한 TRK183** · [새 목표 형식](../../03_Firmware/tests/track_183/speed_target_8000.md) `cc2eb395`. 두 보드 빌드·Run·Flash는 사용자 완료 보고. [PC 대조](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/README.md)에서 ESP32 화면 28,290바이트가 BIN과 일치했다. 226건 모두 MATCH·ESTOP_ACTIVE·좌우 PWM 및 CPS 0, 마지막 35건 양쪽 저전압이다. 실제 소등·LiPo 분리와 JP5·보드 전원 플러그의 현재 상태는 미확인이다. 아래 E5V 구성은 특정 회차의 이력이다.
- [검증 69](../verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md) · 이전 무선판의 카펫 고정 PWM 12회와 PI 4회. 15% 고정에서 양방향 회전이 이어졌다. 14% 좌회전은 오른쪽 +14%가 남은 채 누계가 4.2초 유지됐다. 기동 직후와 출력 종료를 구분한다.
- **재개** · [회차표](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/trials.csv)와 [출력·누계](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/motion.csv)에서 15% 고정과 PI 13번의 첫 보정 전후를 비교한다. 13번의 STM32 종료 사유는 미확정이다. 실측 1,000 CPS·순변위 2,100카운트 차단을 유지했다. 8,000 CPS는 입력 상한이고 실물 고속 응답은 미검증이다. PC 판독기와 검사는 Codex가 맡는다.

## 12/29 · TRK183 카펫 12% 비교 당시 전원 구성

**이 회차에는 JP5 E5V·JP1 개방·JP6 장착, XL4015 #1 보드용 2핀 두 개 연결, 두 USB 분리 상태였다.** 사용자가 S0·S1 종료를 보고했다. S0 잠금·좌우 0·후단 하강 도중 무선 수신이 끝났다. 최종 무전압은 원격으로 확인하지 못했다.

[공중 무선 기록](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_air_pivot_12/README.md)과 [배터리 단독 카펫 기록](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_carpet_12/README.md)에서 종료 보고와 정지 증거를 회수했다. 카펫 실물에서 보낸 설정은 공중·시간 제한 0초였다. 좌우 12%를 유지해도 1초 안에 엔코더가 멎었고 출력은 14.627초 후 키 해제로 종료됐다. 지면·2초 자동 종료는 미검증이다. 정체 상태를 길게 유지하지 않는다. 이후 설정을 정할 때 지면과 시간 제한을 명시적으로 대조한다.

## 12/29 · 카펫 시험 전 TRK183 Wi-Fi 기록 · 두 보드 설치와 정지 상태 대조 완료

[함수별 변경 전후와 검증 기준](../../03_Firmware/tests/track_183/wireless.md) · [PC 기록기 사용법](../../04_PC_Serial_Control/tools/monitor_wifi183.md). 사용자 요청으로 STM32와 ESP32 소스를 직접 변경했다. PC 기록기 로컬 커밋은 `7a86dba8`이다. 두 보드에는 기존 `TMR_TRACK183_ENABLED=1`을 그대로 쓴다. 이전 ESP32의 첫 정지 표본 기한 1초 변경도 이번 빌드에 포함된다.

펌웨어 `29e58318` 설치 후 [정지 상태 실측](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_idle/README.md)에서 전류 센서·전압·자이로 각 260건, 온도 26건이 USB와 일치했다. ST-LINK 판독 종료 뒤 무선 응답 107건을 받았다. PC 표시 `3e6fbb5a`는 조회 전 기록과 수신 중 누락을 구분한다. 관련 검사 172건 통과. 기록기는 종료했다. USB 케이블은 연결돼 있었다. 다음 주행 기록에서는 무선 종료 보고와 첫 정지 표본 기한 1초의 실제 판정을 대조한다. 케이블을 분리한 전원 구성과 주행 중 응답 지연은 미검증이다.

## 12/29 · 무선 변경 전 기록 · TRK183 첫 정지 표본 기한 1초

[진행 기록](../progress/2026-12-29_progress.md) · [설정 범위와 함수별 변경](../../03_Firmware/tests/track_183/README.md). 공중·지면과 좌우 방향, PWM·P·PI를 한 화면에서 고른다. 두 로컬 빌드 옵션은 `TMR_TRACK183_ENABLED=1`이다. PC 검사 570건 통과. 소스와 검사는 `b34c9f2f`다. [설치 후 실측](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/README.md)에서 147건 모두 MATCH·ESTOP_ACTIVE·양쪽 저전압·좌우 0이었고 실제 화면의 준비 잠금을 확인했다.

[공중 오른쪽 단독 후진](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/air_right_12/README.md)은 우 −12%·2초, 좌 0%로 실제 방향과 정지를 확인했다. USB 종료 사유는 `time`, 화면은 `new_offer`와 정지 확인이다. [공중 좌 +12%·우 −12% 두 회차](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/air_pivot_12/README.md)에서는 오른쪽 정체가 재현되지 않았다. 두 JSON 모두 실제 5초 설정이고 각각 2,725 ms와 2,661 ms에 왼쪽 순변위 제한으로 종료됐다. 두 줄 고정 화면 `0f635de3`이 ESP32에 반영됐다.

두 회차 모두 ESP32가 DISARM 회신까지 받고 ‘정지 미확인’으로 끝났다. 이후 PC에서 좌우 출력·속도 0과 누계 유지를 확인했다. 마지막 상태는 S0 잠금·양쪽 저전압이다. 지면·P·PI 구동과 PWM 상한 90%는 미검증이다. 과전류·과열 자동 차단은 없다.

[ESP32와 화면의 첫 정지 표본 기한](../../03_Firmware/tests/track_183/stop_window.md)을 DISARM 전송 기준 1초로 맞췄다. 회신 기한은 300 ms, 두 정지 표본 간격은 100 ms다. PC 검사 579건이 통과했고 두 회차의 기록 재생에서 모두 정지 조건이 충족됐다. 변경 후 실물 판정은 미확인이다.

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

## 12/28 · [GND180 카펫 기동 듀티 측정](../../03_Firmware/tests/ground_ramp_180/README.md) · 설치 완료, 카펫 측정 전

사용자 위임으로 두 보드 소스와 임시 빌드 옵션을 180으로 준비했다. 현재 설치판은 GND180이다. D를 유지하면 12~20% 범위에서 미기동 축만 명목 50 ms마다 1%p 올린다. 양쪽 기동 또는 9단계 소진 시 종료하며 500 ms 기한과 기존 보호 조건을 유지한다. 전류·온도는 관측 전용이다. [20% 수정본](../progress/2026-12-28_progress.md)은 사용자 요청으로 PC 검증을 생략했다. 아래의 15% 초안 검사와 구분한다.

STM32 Debug ELF와 ESP32 ELF·BIN에서 GND180, GD2, G180D120200050을 확인했다. 펌웨어 10개를 `93730f7d`로 커밋했다. 임시 .cproject와 CMakeLists.txt, 기존 생성 파일 변경은 제외했다. [설치 기록](../../assets/logs/sensor_design/2026-12-28_sensor_link_180/README.md)에서 첫 60초간 401건 모두 MATCH · ESTOP_ACTIVE · 양쪽 저전압 · 좌우 0을 확인했다. 다음은 카펫 시험 준비 확인이다. 기동 듀티는 아직 측정하지 않았다. 아래 179의 다음 작업은 그 시점의 판단이다.

## 12/28 주행 제어 재개 · [지면 우회전 179 입력 안내](../../03_Firmware/tests/ground_pi_179/README.md)

[카펫 D 1회](../../assets/logs/sensor_design/2026-12-28_sensor_link_179/carpet_D/README.md)에서 출발 12%로 479 ms 뒤 좌 123·우 23카운트, 차이 100으로 STM32가 양쪽 출력을 차단했다. 사용자는 왼쪽만 조금 움직이고 오른쪽은 거의 움직이지 않았다고 보고했다. 첫 PI에 진입하지 않아 유지 성능은 미검증이다.

**소스와 구성**　두 보드의 저장본 15개와 안내서 74개 블록이 일치했고 [PC 검사](../../03_Firmware/tests/ground_pi_179/check.py) 494건을 통과했다. [임시 설정](../../03_Firmware/tests/ground_pi_179/README.md#check)으로 STM32 Debug와 ESP32 main의 전처리 결과 GND179·GD1·G179D12040005S를 대조했다. STM32의 ADC 품질·원시 기록은 각각 0이며 일반 센서 관측을 유지한다. 기존 설정은 로컬 `~/.local/state/tmr/gnd179-build-P3mkiH34/`에 보관했다.

**빌드 확인**　[빌드 근거](../../assets/logs/sensor_design/2026-12-28_sensor_link_179/build.json)에서 두 보드의 GND179·GD1과 시험 식별자, ESP32 화면 15,196바이트를 확인했다. 소스는 `29465adc`로 커밋했다. 임시 빌드 설정은 로컬에만 있다.

**설치와 종료 상태**　[두 보드 GND179 설치 확인](../../assets/logs/sensor_design/2026-12-28_sensor_link_179/README.md)에서 USB 단독 MATCH·저전압·준비 잠금을 확인했다. 이후 지면 시험의 화면은 정지 미확인, 정지 회신은 2단계였다. 이후 양쪽 PWM·속도 0과 ESTOP_ACTIVE를 확인했고 사용자는 S0 잠금·S1 OFF를 보고했다. 마지막 USB는 J7 53.302 mV·J8 17.061 mV, UNRESOLVED로 양쪽 저전압 재진입은 미확인이다.

**다음 작업**　보호 한도와 PI를 유지한다. [174의 동일 하중 비교](../../assets/logs/sensor_design/2026-12-21_sensor_link_174/README.md)에서 좌우 처짐이 모두 11 mm였다. 장력 재측정·조정은 생략한다. [10월 카펫 우회전](../../assets/logs/sensor_design/2026-12-28_sensor_link_179/carpet_history.md)은 20%를 유지했으나 현재 속도·진행량 차이 한도를 넘었다. 보호 범위 안에서 양축이 함께 출발해 PI 전환까지 회전을 유지할 수 있는지가 남은 문제다. 같은 조건의 자동 재시도는 없다.

## 12/28 마감 · [ADC 진단 종료](../verification/68_RevA3_ADC_C88_2026-12-28_ko.md)

**재개점**　주행 제어로 돌아가면 [지면 우회전 7건](../../assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)을 먼저 본다. 9·10% 여섯 건은 양쪽 출발을 확인할 첫 PI 보고가 없었다. 20% 한 건은 출발 뒤 340 ms에 좌 4.3%·우 7.8%로 바뀌고 회전이 멎었다. 출발과 유지를 구분하되 새 출력값이나 실물 시험을 정하지 않았다.

**마지막 실물 상태**　B+선 체결. STM32 C-78 SENSOR, ESP32 C-76 SENSOR. 마지막 관측은 RESTART·구동 차단·양쪽 저전압·좌우 0이다. MATCH 복귀와 소등은 미확인이다. C-88은 보드에 설치하지 않았다. [재개 안내](NEXT_SESSION_START_PROMPT.md) · [당일 기록](../progress/2026-12-28_progress.md)

## 12/28 · [C-88 구동 차단판 ADC 저장·지연 전송 통합](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/README.md)

[당일 기록](../progress/2026-12-28_progress.md) · [함수별 안내](../../03_Firmware/tests/adc_capture_c88/README.md) · [조건별 결과](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/cases.csv). 사용자가 C-88에 한해 PC 검증 후 STM32 소스와 안내서 반영을 요청했다. 세 구간 모두 정지 조건이다. PC에서 4,200개 코드를 복원했고 켬·끔 16쌍에서 기존 USB 기록이 일치했다.

기본값은 `TMR_ADC_CAPTURE88_ENABLED=0`이다. 빌드 설정과 ESP32는 그대로이며 C-88 빌드·설치 및 STM32 실행 시간 측정은 하지 않았다. 마지막 STM32 설치판은 C-78이다. 진단 개발은 여기서 마친다. 계획에 없는 후속 작업은 확인된 문제나 합의 목표의 필수 조건이 있을 때만 추가한다. 아래 기록은 각 회차 당시 기준이다.

## 12/28 · [C-87 정지 후 ADC 전송의 영향 검증](../../assets/logs/pcb_design/2026-12-22_first_board/drive_transfer_c87/README.md)

[당일 기록](../progress/2026-12-28_progress.md) · [PC 제어 비교](../../assets/logs/pcb_design/2026-12-22_first_board/drive_transfer_c87/native.csv) · [C-68 재생](../../assets/logs/pcb_design/2026-12-22_first_board/drive_transfer_c87/replay.csv). PC 모형에서 원래 제어 결과와 정지 후 120조각 전송을 대조했다. 다음 ADC까지 17 ms 이하가 남으면 미뤄 최대 전류 송신 대기 42→26 ms. 실제 적용할 여유 시간은 미측정이다. 정지 회신 누락 시 진단을 전부 받아도 LINK_UNCONFIRMED다. C-68에 합성 기록을 넣은 네 경우 모두 원래 모니터 2,481행이 같았다.

C-87 당시에는 C-88을 보류했다. 사용자가 정한 원칙에 따라 계획에 없던 후속 작업은 확인된 문제가 있거나 합의한 목표를 달성하는 데 꼭 필요한 경우에만 추가한다.

실시간 판독기와 펌웨어는 변경하지 않았다. 동일 공중 단측 시험은 반복하지 않는다. B+선 체결, C-78 설치판 STM32 로컬 Debug AIR48 0·QUALITY 1·RAW 1과 ESP32 마지막 관측 SENSOR·RESTART·구동 차단 그대로다. MATCH 복귀와 소등, H11 독립 계측은 미확인이다. 아래 기록의 다음 작업은 당시 기준이다.

## 12/28 · [C-86 구동 중 ADC 원시값의 저장 시점과 전송 부담](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c86/README.md)

[당일 기록](../progress/2026-12-28_progress.md) · [PWM 위치 모의 계산](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c86/review.html) · [네 회차 대조](../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c86/replay.csv). C-78 고정 순번 201은 C-60·61·63·68의 PWM 시작보다 20~27초 빨랐다. PC에서 구동 중 22블록에 100쌍을 분산하면 PWM 주기의 두 지점에 표본이 몰리는 문제를 줄일 수 있음을 확인했다. 직전·구동·직후 코드 8,400 B, 기존 크기·속도 가정 시 전송 약 12초다. H11 독립 전류·전압 기준과 실제 처리 지연은 미확인이다.

다음은 PC에서 정지 후 지연 전송 중 누락·재기동·지연이 생겨도 기존 제어·정지 결과가 보존되는지 모의하는 작업이다. RAW·QUALITY와 AIR48 동시 사용 금지와 기존 정지 판정을 유지한다. 동일한 단측 9% 실험은 반복하지 않는다. C-78 이후 실물 조작은 없었다. B+선 체결 상태로 STM32 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1, ESP32 마지막 관측은 SENSOR·RESTART·구동 차단이다. MATCH 복귀·소등은 미확인이다. 아래 기록의 다음 작업은 당시 기준이다.

## 12/28 · [C-85 공중 단측 전진 전후의 센서와 통신 비교](../../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/README.md)

[당일 기록](../progress/2026-12-28_progress.md) · [회차별 그래프](../../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/review.html) · [구간별 계산](../../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/windows.csv). C-60·61·63·68에서 같은 전원 상태의 정지·구동·정지 각 4초를 대조했다. 구동 쪽 ΔI +207.0~+234.9 mA, 100 ms 평균 입력의 표준편차 4.54~6.01배. 구동 HTTP 134건의 K1이 USB와 일치했다. C-61·63의 정지 미통과는 유지한다.

동일한 공중 단측 시험은 반복하지 않는다. 다음은 H11에 남은 구동 중 원시값과 독립 기준의 동기 측정 방법 비교다. 현 RAW는 QUALITY에 의존하고 AIR48과 병용할 수 없다. 구동 차단을 유지한다. C-78 이후 보드 조작은 없었다. STM32 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1, ESP32 마지막 관측은 SENSOR·RESTART·구동 차단이다. MATCH 복귀와 소등은 미확인이고 B+선은 연결돼 있다. 아래 기록의 다음 작업은 당시 기준이다.

## 12/28 · [C-84 센서 갱신 중단과 복구](../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)

[당일 기록](../progress/2026-12-28_progress.md) · [모의 화면](../../assets/logs/pcb_design/2026-12-22_first_board/monitor_c84/simulation.html). 중복·역전 표본의 재사용을 막고 USB 지연, ADC 수집 중단, 재기동과 채널별 복구를 구분했다. PC 검사 265건 통과. 10개 기록의 27,262행은 수정 전과 일치했다. 전류 센서가 정상 전압 범위로 떠 있을 때 물리적 단선은 판정할 수 없다.

다음은 H11에 재사용할 정지·구동 기록과 빠진 근거를 구분한다. C-78 설치 뒤 추가 보드 조작은 없었다. STM32 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1이다. 마지막 ESP32 관측은 SENSOR·RESTART·구동 차단이며 MATCH 복귀와 소등은 미확인이다. MDD10A B+선은 연결돼 있다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-83 전원 전환과 고장 조건 14개 대조](../../assets/logs/pcb_design/2026-12-22_first_board/power_fault_c83/README.md)

[당일 기록](../progress/2026-12-28_progress.md) · [전압 재생](../../assets/logs/pcb_design/2026-12-22_first_board/power_fault_c83/rails.csv) · [센서 분리 기록](../../assets/logs/pcb_design/2026-12-22_first_board/power_fault_c83/sensors.csv). 기존 USB·K1 전환과 공중 단측 시험 기록을 재사용한다. J7·J8 교환 모의에서 전단만 높던 1,936건이 모두 검토 대상으로 바뀌었다. C-34 전류 센서 플러그 분리 뒤에도 전압 환산은 가능했다. 환산 성공으로 센서 연결을 판단하지 않는다.

다음은 PC에서 전류·온도의 마지막 유효 표본 시각과 USB 수신 시각을 나눠, 누락·범위 이탈·재기동·복구 때 오래된 값이 어떻게 표시되는지 확인하는 일이다. MCU 전원 하강·역급전과 실물 고장 내성은 미확인이다. C-78 이후 보드 조작은 없었다. STM32 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1이다. 마지막 ESP32 관측은 SENSOR·RESTART·구동 차단이며 MATCH 복귀와 소등은 미확인이다. MDD10A B+선은 연결돼 있다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-82 입력 전환 후 ADC 평균 반영 시간](../../assets/logs/pcb_design/2026-12-22_first_board/adc_response_c82/README.md)

[당일 기록](../progress/2026-12-28_progress.md) · [모의 계산](../../assets/logs/pcb_design/2026-12-22_first_board/adc_response_c82/ideal_steps.csv) · [C-78 수신 간격](../../assets/logs/pcb_design/2026-12-22_first_board/adc_response_c82/observed_spacing.csv). C-81은 J3 기준 입력의 상대 안정성 근거가 부족해 독립 대입을 생략했다. 전압·전류 100 ms와 온도 1초 평균은 유지한다. 모의 계산에서 온도 상승 방향은 2초 목표까지 25.46 ms가 남았다. H08 간섭 정량과 H09 실제 응답은 미결이다.

다음은 H10 전원 전환·고장 조건표를 기존 실측 기록과 대조하고, 이미 확인한 조합과 검증이 필요한 조합을 구분하는 일이다. C-78 이후 보드 조작은 없었다. STM32 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1이다. 마지막 ESP32 관측은 SENSOR·RESTART·구동 차단이며 MATCH 복귀와 소등은 미확인이다. MDD10A B+선은 연결된 상태다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-80 J8 전압 전환과 J3·J4 전류 입력 비교](../../assets/logs/pcb_design/2026-12-22_first_board/adc_neighbors_c80/README.md)

[당일 기록](../progress/2026-12-28_progress.md) · [전환 14건 재생](../../assets/logs/pcb_design/2026-12-22_first_board/adc_neighbors_c80/review.html). J8 상승 때의 J3·J4 하락은 드라이버 B+ 분리 상태에서도 관측됐다. J8이 낮은 상태로 J7만 상승할 때도 두 출력이 낮아졌다. J8 단독 영향은 미확인이다. ADC 순서와 평균을 유지하며 기존 주행·릴레이 시험을 반복하지 않는다.

C-78 이후 보드 조작은 없었다. STM32 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1이다. 마지막 ESP32 관측은 SENSOR·RESTART·구동 차단이었고 MATCH 복귀와 소등은 미확인이다. 현재 MDD10A B+선은 연결된 상태다. 다음 후보는 보유 장비와 기존 자료로 J3 기준 입력의 상대 변동을 어디까지 확인할 수 있는지 검토하는 일이다. J8 독립 대입은 모터 공급과 분리된 시험망에 한해 검토한다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-79 정지 상태 ADC 출력 변동과 설계 기준](../../assets/logs/pcb_design/2026-12-22_first_board/adc_noise_c79/README.md)

[당일 기록](../progress/2026-12-28_progress.md) · [99행 계산표](../../assets/logs/pcb_design/2026-12-22_first_board/adc_noise_c79/comparison.csv). 정지 13구간과 공통 전압 4구간을 비교했다. 전압·전류 100 ms, 온도 1초 평균을 유지한다. 기존 설계에서 잡음만의 허용치가 확인되지 않았고 비교 기준도 부족해 [H08](../plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md#L336)을 보류했다. 같은 USB 정지 시험과 단측 공중 구동을 반복하지 않는다.

C-78 이후 보드 조작은 없었다. STM32 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1이다. 마지막 ESP32 관측은 SENSOR·RESTART·구동 차단이었고 MATCH 복귀와 소등은 미확인이다. 다음 후보는 모터 공급과 분리된 조건에서 J8만 바꾸고 J3 기준 입력을 고정할 수 있는지 검토하는 일이다. 독립점 시험과 함께 기록할 조건을 먼저 정한다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-78 정지 상태 원시 ADC 200스캔 복원](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/README.md)

[실측 그래프](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html) · [원시 CSV](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/scans.csv) · [함수별 설명](../../03_Firmware/tests/adc_raw_c78/README.md). [당일 기록](../progress/2026-12-28_progress.md)에서 빌드와 설치, 40조각의 원시 블록 및 30초 연속성을 확인했다. J3·J4의 200개 표본은 각각 2039~2061·2041~2057코드다. 현재 정지 관측에는 200스캔 평균을 유지한다.

STM32 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1로 설치했다. ESP32 기존 SENSOR 기동은 RESTART·구동 차단 상태였다. PC 수신 종료, 두 보드 MATCH 복귀·소등은 미확인이다. 다음 후보는 [H08](../plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md#L336)의 잡음 예산과 통계 조건을 기존 자료에서 대조하고, 입력 변화 시험이 필요한 항목만 구분하는 일이다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-77 정지 중 ADC 변동과 채널 간 영향](../../assets/logs/pcb_design/2026-12-22_first_board/adc_quality_c77/README.md)

[정지 구간 대조](../../assets/logs/pcb_design/2026-12-22_first_board/adc_quality_c77/review.html)와 [오프라인 재검사](../../assets/logs/pcb_design/2026-12-22_first_board/adc_quality_c77/verify.py)를 마쳤다. C-76 진단 ON에서 J3·J4 출력의 표준편차는 0.181·0.197 mV였다. 현재 환산식과 배선을 유지한다. 평균값에서 이웃 채널 간섭의 원인이나 상한을 확정할 수 없다. 보드는 C-76의 센서 전용 구성 그대로다.

다음 후보는 [H08](../plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md#L336)에서 시간 순서가 필요한 부분에 한해 200스캔 × 7채널 × 2 B 원시 블록을 보존하고 기존 100 ms 요약과 대조할 방법을 PC에서 검토하는 일이다. 재구동은 필요 없다. 아래 회차의 다음 작업은 당시 기준이다.

## 12/28 · [C-76 ADC 진단 판독기와 STM32 입력 가이드](../../03_Firmware/tests/adc_quality_c76/README.md)

[기존 USB 기록](../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/before/README.md) 300쌍을 보존했고 [PC 판독기](../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)와 [모의 입력 비교](../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/simulation.html)를 준비했다. PC 검사 169건과 가이드 모의 실행 통과. STM32 사용자 입력은 `3d622cc2`에 반영됐다. [빌드 대조](../progress/2026-12-28_progress.md)에서 양쪽 SENSOR·DS1, STM32 진단 OFF를 확인했다. 설치 전 두 보드는 C-67 AIR048이었다.

[진단 OFF·ON 실측](../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/README.md)을 완료했다. 현재 두 보드는 SENSOR, STM32 진단 ON이다. 구동 차단 상태에서 각 30초 전류·전압 300쌍과 온도 30건, ON의 정상 진단 300건을 대조했다. 루프 최대 간격 1→3 ms, 엔코더 5 ms 유지, USB 누락 0건이다. ON에서 USART1 수신 오버런 누계가 처음부터 1로 일정했다. 진단과 AIR048은 동시에 켤 수 없다. 다음 후보는 H08에서 [기존 요약](../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/summary_30s.csv)으로 판단할 범위와 추가 원시 표본이 필요한 범위를 분리하는 일이다. 아래 기록의 다음 작업은 당시 기준이다.

## 12/28 · [C-75 ADC 순간값 진단 설계](../../assets/logs/pcb_design/2026-12-22_first_board/adc_budget_c75/README.md)

기존 7개 기록에서 [100 ms 수신 최대](../../assets/logs/pcb_design/2026-12-22_first_board/adc_budget_c75/traffic.csv)는 671 B였다. 7채널 요약 129 B를 더하면 800 B로 USART2의 1,152 B 이내다. 모의 진단을 추가한 PC 재생 17,039행은 원본과 같았다. [추가 처리 시간](../../assets/logs/pcb_design/2026-12-22_first_board/adc_budget_c75/cpu.csv)은 가정별 계산이다. 설치 기준 C-67과 실물 상태는 그대로다.

다음 후보 C-76은 구동을 끈 STM32 진단과 PC 판독기 구현이다. 펌웨어 반영 방식을 먼저 맞춘다. 실제 루프·엔코더 간격과 누락 여부를 확인하기 전에는 구동에 적용하지 않는다. H08은 열어 둔다. 아래 기록의 다음 작업은 당시 기준이다.

## 12/28 · [C-74 여섯 채널 수신과 정지 중 변동](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_quality_c74/README.md)

[수신 내역](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_quality_c74/coverage.csv)에서 100 ms 전류 17,041개 중 전압이 대응하는 행은 17,039개다. 손상 두 건은 구동 구간 밖이다. [정지 비교](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_quality_c74/stationary.html)에 따라 같은 회차의 구동 직전 전류 기준을 유지한다. 설치 기준은 C-67이며 실물 변경은 없다.

다음 후보 C-75는 PC에서 평균 전 ADC 최솟값·최댓값, 양 끝 도달 횟수와 DMA 오류를 기록할 방법을 검토하는 작업이다. USB 전송량과 제어 주기 영향을 먼저 계산한다. H08은 열어 둔다. 같은 공중 단측 시험은 반복하지 않는다. 아래 기록의 다음 작업은 당시 기준이다.

## 12/28 · [C-73 PC 모니터](../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)

[모의 재생](../../assets/logs/pcb_design/2026-12-22_first_board/monitor_c73/simulation.html)에서 J5·J6가 각각 환산 범위를 벗어나거나 ADC 한계에 도달해도 같은 시점의 정상 값이 유지된다. PC 검사 131건과 [과거 기록 대조](../progress/2026-12-28_progress.md)를 마쳤다. 보드 설치 기준 C-67과 배선은 그대로다.

다음 후보는 C-74다. 기존 USB 기록에서 여섯 입력의 수집률·누락·포화와 정지 중 잡음을 비교해 실측이 더 필요한 항목을 추린다. 아래 기록의 다음 작업은 당시 기준이다.

## 12/28 · [C-72 온도 환산 검토](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c72/README.md)

9.94 kΩ 한 점 보정은 독립점에서 개선되지 않아 명목식을 유지했다. C-34 온도계 대조는 시각·위치가 달랐다. 실물 정확도와 열 보호 기준은 미확인이다. 보드와 PC 모니터는 변경하지 않았다.

다음은 C-73 PC 모니터다. 한쪽 온도가 표 밖일 때 같은 시점의 반대쪽 온도와 전압·전류를 보존하고, 무효값과 오래된 표본을 구분한다. [재현 코드](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c72/replay_monitor.py)에서 C-68 첫 30블록 중 순번 10에 J5 또는 J6 한쪽만 4092.07카운트로 바꾸면 해당 행이 빠지고 경고가 세 건 발생했다. 이후 기록은 당시 기준이다.

## 12/27 저녁 · [C-71 전류 비교](../../assets/logs/pcb_design/2026-12-22_first_board/current_c71/README.md)

기존 C-8 전압 대조표를 활용했다. 전류는 공중 단측 4건에서 같은 기동의 구동 직전 대비 평균 +210~237 mA였다. C-68 오른쪽은 +236.9 mA, C-69 왼쪽은 구동 중 USB 원본이 없다. 센서 절대 정확도와 보호 기준은 미확인이다. 다음은 C-72다. J5·J6의 저항 대입 기록과 실제 온도 센서 기록을 나눠 환산값과 온도계 대조 범위를 확인한다.

## 12/27 새벽 마감 · [검증 67](../verification/67_RevA3_C69_2026-12-27_ko.md)

MDD10A B+선은 와고에 체결돼 있다. C-60에서 엔코더 플러그를 교환한 뒤 왼쪽은 M1·J3·TIM3, 오른쪽은 M2·J4·TIM5로 확인했다. 두 보드의 설치 기준은 C-67 `39e3a544`다. 브라우저 제목은 C-48이다. 설치 당시 양쪽에 `TMR_AIR48_ENABLED=1`을 적용했다. ESP32 임시 CMake 정의는 제거했고 STM32 로컬 Debug 설정에는 남아 있다.

미기동이 재발하면 같은 기동의 JSON `start67`에서 `sent`·`tx`·`check`·`why`와 USB 최초 중단 사유를 대조한다. 간헐적 미기동의 원인, 양쪽 동시 구동·후진과 지면 제동은 미확인이다. 과전류·과열 자동 차단은 없다.

아래는 최신순 회차 기록이다. 각 회차의 다음 작업과 종료 상태는 그 시점 기준이다.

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

상태 표본에서 회신 후 +91ms는 +200 CPS, +191ms는 −20 CPS, +391ms와 +491ms는 0 CPS였다. PC 검사 두 건으로 두 번째 감소에 따른 중단과 첫 정지 표본의 299/300ms 처리 차이를 확인했다. 실제 첫 정지 표본 도착 시각은 미확인이다. 다음은 추가 구동 없이 카운트·속도 창과 정지 회신 시한을 함께 검토한다. 보호 조건과 펌웨어는 그대로다.

## 12/26 · C-62 STM32 정지 판정 반영과 USB 동시 기동 확인

[직접 입력용 여섯 블록](../../03_Firmware/tests/air_coast_c62/README.md) · C-61의 `reverse` 이후 두 표본 모두 PWM 종료 뒤인 첫 100ms 동안 선택한 쪽의 −1카운트를 한 번만 기록하고 정지 대기를 다시 세는 후보를 작성했다. 구동 중 감소·음수 속도·거듭된 감소·반대쪽 움직임·REST 이후 움직임은 차단한다. −1이 다음 속도 창에서 −10 CPS로 나타나도 중단한다. 기존 ESP32의 음수 속도 거부를 유지했다.

[소스와 검사](../../03_Firmware/tests/air_coast_c62/README.md) · [빌드 근거](../../assets/logs/pcb_design/2026-12-22_first_board/air_coast_c62/build.json) · 사용자 입력 6개 블록 일치, 실제 저장 소스로 PC 검사 179건 통과. 23시 24분 44초 Debug 증분 빌드에서 오류·경고 0건.

STM32 소스 `9c3dd50b`와 사용자 빌드를 대조했다. 두 컴파일 명령에 `TMR_AIR48_ENABLED=1`이 있고 ELF에 종료 시 카운트·속도와 첫 감소 기록을 담는 형식이 있다. ESP32는 기존 C-48 유지.

[설치 후 USB 기록](../../assets/logs/pcb_design/2026-12-22_first_board/air_coast_c62/README.md) · 사용자 다운로드 완료. STM32 설치 직후 `RESTART`가 유지돼 USB로 두 보드를 함께 다시 켰다. 419건 모두 `MATCH`·`ESTOP_ACTIVE`·양쪽 저전압·좌우 출력과 속도 0이었다. 첫 1초의 UART 오버런 1건은 더 늘지 않았다. 사용자 정지·소등 확인. 다음은 오른쪽 공중 전진 9%·5초 한 번으로 C-61 중단 재발 여부와 새 종료 기록을 확인한다. 실물 정지 판정은 미검증이다.

## 12/26 · C-61 오른쪽 9% 전진 5초 후 정지 확인 중 reverse

[원본과 판독](../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c61/README.md) · 오른쪽만 실제 전진했고 TIM5 +2,218·TIM3 0, J4 평균 약 +0.235A였다. C-60과 합쳐 좌우 엔코더 대응을 확인했다. 출력 종료 53ms 뒤 STM32가 `reverse`로 중단했고 화면은 `new_offer`와 정지 확인을 남겼다. 자동 시험은 미통과다.

관측한 +2,219 → +2,218은 이미 중단된 뒤의 변화다. PC에서 −1카운트로 두 사유를 재현했으나 실제 판정 순간의 변화량은 미확인이다. 다음은 구동 중 역전 보호를 유지하면서 출력 종료 직후의 정지 판정과 진단 기록을 PC에서 검토한다. 양쪽 정지·전원 분리·소등 확인. 펌웨어 변경과 재시험 없음.

## 12/26 · C-60 엔코더 플러그 교환 후 왼쪽 완료·오른쪽 구동 전 중단

[원본과 판독](../../assets/logs/pcb_design/2026-12-22_first_board/air_after_c60/README.md) · 만능기판 엔코더 플러그 두 개를 서로 바꿨다. 왼쪽만 실제 전진했고 9%·5초 완료 후 TIM3 +2,600·TIM5 0이었다. 오른쪽은 `link_not_ready`로 출력 전에 중단, 정지 확인까지 완료했다. 오른쪽 실제 기동은 미검증이다. 같은 STM32 기동에서는 두 번째 시험을 막는다. 다음은 두 보드 새 기동에서 오른쪽만 확인한다. J8 고전압 중 재기동하지 않는다. 사용자 전원 차단·소등 및 USB 분리 확인.

## 12/26 · C-59 MDD10A 수동 시험에서 엔코더 교차 확인

[버튼별 근거](../../assets/logs/pcb_design/2026-12-22_first_board/button_current_c59/README.md) · [7개 구간 CSV](../../assets/logs/pcb_design/2026-12-22_first_board/button_current_c59/windows.csv) · M1A·M1B에 J3와 TIM5, M2A·M2B에 J4와 TIM3가 반응했다. 기존 M1→TIM3·M2→TIM5 배정과 양쪽 모두 어긋난다. C-56의 `idle_moved`는 M1 첫 신호를 우측 움직임으로 처리했을 가능성이 크다. 실제 궤도 좌우·방향과 교차 위치는 미확인이다. 추가 구동·배선 교체·펌웨어 변경을 보류한다. 전원과 USB가 모두 분리된 상태에서 왼쪽 모터가 JENC_1과 M1, 오른쪽이 JENC_2와 M2로 이어지는지 눈으로 먼저 확인한다. 사용자 종료 확인 완료. 양쪽 정지·S1 OFF·배터리와 알람 분리·두 보드 소등.

## 12/26 · C-58 왼쪽 전진 명령 후 500ms 분석

[시간축](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c58/timeline.html) · [분석과 검증](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c58/README.md) · C-56 왼쪽 9% 명령 35ms를 포함한 100ms 평균에서 J3는 +1.624mV로 양쪽 고전압 상태의 다른 730개 블록을 모두 넘었다. J4는 기존 변동 범위 안이다. +35ms에 오른쪽 누계 −1·속도 0으로 중단, +135ms에 오른쪽 −10 CPS를 보고했고 +470ms까지 누계 0/−1이 유지됐다. 왼쪽의 실제 기동 능력과 순간 전류는 미판정이다. 다음은 우측 축 움직임과 A/B 입력 변화를 구분하는 일이다. 펌웨어·중단 조건 유지, 실물 재시험 없음.

## 12/26 · C-57 왼쪽 기동 시험 우선

[PC 대조 142건 통과](../progress/2026-12-26_progress.md#1226--c-57-왼쪽-기동-시험-중단-원인-대조) · 과거 9% 전진 기록을 보간한 시험에서 선택 전의 우측 누계 −1은 유지돼도 완료됐다. 시작 35ms 뒤 새로 −1이 발생하면 왼쪽 누계가 이미 증가했어도 즉시 중단됐다. 지금 차체의 왼쪽 기동 여부는 미판정이다. 필터 조정은 보류하고 첫 500ms의 좌우 출력·엔코더와 오른쪽 축 움직임을 구분하는 데 집중한다. 펌웨어와 정지 조건 유지, 재구동 없음.

## 12/26 · C-56 왼쪽 PWM 명령 35ms 뒤 오른쪽 엔코더 −1로 중단

[실측과 PC 대조](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c56/README.md) · [중단 시점 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c56/monitor.html) · **구동 재시도와 오른쪽 시험 보류.** C-55에서 ARM을 통과한 뒤 왼쪽 9% 요청 중 오른쪽 누계가 0에서 −1로 바뀌어 `idle_moved`로 끝났다. 사용자는 작은 소리와 움직임 없음, 정지·차단·USB 분리·소등을 보고했다. B+선은 체결 상태다. 다음은 무전원에서 오른쪽 엔코더 신호·접지와 모터선 배치를 검토하는 일이다.

- USB 7,141행의 시각은 58,695~58,730ms, ADC 반영·완료 584, 갱신 확인 2회다. HTTP는 해당 구간을 건너뛰었다. 좌우 정지와 전단·후단 저전압 복귀를 확인했다. 브라우저 JSON은 없다. PC 검사 125건 통과, 재현 코드 `e5437635`. 9% 기동 여부와 오른쪽 신호의 물리적 원인은 미확정이다. 정지 조건과 펌웨어는 변경하지 않았다.

## 12/26 · C-55 STM32 ADC 갱신 처리와 중단 사유 분리

[함수별 교체 코드와 판정 기준](../../03_Firmware/tests/air_adc_c55/README.md) · [PC 판독기](../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md) · 소스와 검사 `962a00a6`

- C-54의 ARM 단계 중단을 PC에서 재현한 순서를 수정했다. 처리 순번보다 완료가 한 개 앞서면 새 블록을 기존 검사에 통과시킨다. DMA 위치만 먼저 바뀐 경우 첫 PWM 전의 100ms 경계에서 출력 0·시험 회신 대기 없음 조건으로 송신 검사 한 번만 보류한다. 미확인 표본으로 요청 수락·첫 PWM·구동 유지는 허용하지 않는다.
- STM32의 첫 종료 사유와 `pub/dma/ndtr/sync`를 USB에 기록한다. PC는 기존 형식도 읽는다. PC 검사 897건 통과. ARM 정상 순서 6가지, 비정상 입력 7가지, 구동 중 갱신 3가지를 포함한다. 안내서 13개 블록과 소스 5개가 일치한다. C-54 원본 체크섬과 5,436쌍·PWM 0 응답 3,538건을 재확인했다. 실물에서 C-54가 중단된 세부 원인은 미확정이다.
- [사용자 STM32 Debug 빌드와 Run 후 기록](../../assets/logs/pcb_design/2026-12-22_first_board/air_adc_c55/README.md) · 두 컴파일 단위와 ELF에서 `TMR_AIR48_ENABLED=1`을 확인했다. 로컬 Debug 설정은 1, 공통 기본값은 0이다. ESP32는 C-48 유지. B+선 체결 상태다. 새 기동의 ADC 1,021쌍이 연속이고 ESP32는 `RESTART` 679건 모두 S0 잠금 신호·좌우 PWM과 속도 0이었다. 실물 재시험은 보류한다. 다음 확인은 USB 동시 기동 후 `MATCH` 복귀다. C-54 중단 해소와 실제 구동은 미검증이며 과전류·과열 자동 차단은 없다.

## 12/26 · C-54 왼쪽 공중 전진 요청 중단

[세 기록 대조](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c54/README.md) · [중단 시점 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c54/monitor.html) · 실측 `9668e748` · PC 재현 `9dac9fe0`

- **실물 반복 보류.** 설치판 C-48과 MDD10A B+선 체결 상태 유지. 사용자는 움직임 없음·S0 잠금·S1 OFF·소등을 보고했고 PC에서 양쪽 저전압 복귀와 USB 종료를 확인했다. 모터 전원 투입 중 리셋하지 않는다.
- 보드 일치와 전단 단독 상태를 거쳐 양쪽 고전압에 진입했다. 왼쪽 9%·5초 요청은 STM32 172034ms에 ARM 단계 `sensors`로 끝났다. PWM 시작 전이며 HTTP 3,538건 모두 좌우 PWM 0이다. 브라우저 `new_offer`는 후속 표시다. 정지 응답과 두 표본을 확인했다. 실제 기동·제동은 미검증이다.
- 정상 ADC 블록의 반영과 검사 순서만으로 같은 증상을 PC에서 재현했다. 실물의 세부 실패 조건은 미확정이다. 다음은 STM32에서 검사 사유·DMA 완료 순번·반영 순번·잔여량을 구분하고, 정상 전환과 누락·덮어쓰기·지연을 PC에서 검증하는 작업이다. 기존 정지 조건을 유지한다. PC 검사 110건 통과, 두 보드 소스와 설치 상태는 그대로다.

## 12/26 · C-53 재시도에서 S2 전 대기 상태 확인

[실측과 판정](../../assets/logs/pcb_design/2026-12-22_first_board/pre_relay_c53_retry/README.md) · [재기동 시점 재생](../../assets/logs/pcb_design/2026-12-22_first_board/pre_relay_c53_retry/monitor.html) · 원본과 판독 검증 `30af487f`. 설치판 C-48 유지, B+선 체결 상태다. 사용자는 양쪽 정지와 종료, 두 USB 분리를 보고했다. PC에서도 S0 잠금 신호, 전단 하강과 USB 분리를 확인했다. 마지막 완전한 J7 표본은 85.263mV로 양쪽 저전압 복귀 판정 전 기록이 끝났다.

- S0 해제 신호가 STM32 재기동보다 먼저 들어왔다. `RESTART + DISARMED`는 화면용 표본 31개에 약 3초 나타났다. 이후 ESP32가 새로 기동하고 `MATCH + DISARMED + J7_ONLY`가 773건 기록됐다. 전부 좌우 PWM·속도 0이다. 파일 경계의 9개 ADC 순번이 비었고 HTTP 772건은 USB에 직접 대응한다.
- C-53 직후에는 왼쪽 공중 단측 전진 후보의 안전 조건 검토를 계획했다. 이번 결과는 S2 전 상태 확인에 한정한다. 새 기동에서 실물 정지·방호·독립 차단과 실부하 보호·전류 기준을 확인하고 잠금이 남거나 화면이 불명확하면 S2를 사용하지 않는다. 모터 통전 중에는 리셋하지 않는다. 구동과 제동은 미검증이다.

## 12/26 · C-53 첫 시도 중단과 버튼 정정

**이 로봇의 ESP32 버튼**　HG-ESP32-S3-DevKitC-1의 안테나가 위, USB가 아래일 때 **왼쪽 `BOOT` 표기가 실제 리셋(EN)**이다. 오른쪽 `RESET` 표기는 GPIO0만 0 V로 내렸고 EN과 송신은 유지됐다. [검증 27 §4](../verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md#L58-L68)의 실측을 기준으로 안내한다. 모터 전원이 들어온 상태에서는 리셋하지 않는다.

[C-53](../../assets/logs/pcb_design/2026-12-22_first_board/pre_relay_c53/README.md)은 S2 전에 중단했다. ESP32 재기동은 확인했고 어떤 버튼으로 재기동했는지는 미확인이다. STM32는 `DISARMED`에 도달하지 않았다. 마지막 기록은 S0 활성·양쪽 저전압·좌우 PWM 0이다. 기록 종료와 전원 분리를 구분한다. 최종 배터리와 USB 분리 여부는 미확인이다.

- **현재 배선**　MDD10A B+선은 와고에 체결돼 있다. C-52 종료 때는 S0 잠금·S1 OFF, 배터리·알람과 두 USB 분리, 궤도 정지 상태였다. [C-50 무전원 점검](../verification/66_RevA3_C50_2026-12-26_ko.md)을 마쳤다. K1이 닫히면 드라이버가 통전된다. 이전 B+선 분리 조건의 재기동 절차를 그대로 쓰지 않는다.
- [C-51 원본·판정](../../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/README.md) · [10개 시점 재생](../../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/monitor.html). 사용자는 S2 한 번과 궤도 정지, 종료·소등을 확인했다. 리셋 없이 STM32 잠금이 유지됐고 상태 2,209건 모두 좌우 PWM 0이다. J8 하강에 걸쳐 전압차 검토 1건이 있었고 이후 두 전압 모두 저전압으로 복귀했다. 엔코더는 J7 전환 때만 좌 +2·우 −1, 좌 +1·우 −2카운트 변했다. C-50과 C-51은 반복하지 않는다.
- [C-52](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/README.md) · [재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/monitor.html). S0가 활성인 채 STM32가 기동했고, 입력 해제 뒤에는 `ESTOP_LATCHED`, J8이 높은 상태에서 두 번 재기동 후에는 ESP32의 `RESTART`로 선택이 막혔다. 전진 미실시. 3,719건 모두 PWM 0, 사용자 정지와 전원 분리 및 USB 종료 확인.
- **첫 시도 당시 계획**　S2 전까지 별도로 검증한다. 같은 기동에서 J8이 낮을 때 `MATCH + DISARMED + J7_ONLY`와 좌우 PWM·속도 0, 실제 정지를 함께 확인한다. 잠금이 남거나 상태가 불명확하면 S2를 사용하지 않는다. 모터 통전 중에는 리셋하지 않는다. [공중 시험 조건](../plans/2026-12-24_TMR_Dec24_27_Plan_ko.md)을 먼저 본다. 설치판은 C-48, 기본 재빌드는 C-47이다. 과전류·과열 자동 차단은 없다. 왼쪽 구동과 제동은 미검증이다.

## 12/26 · C-49c 당시 모터 전원선 분리 상태

- [실측](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/README.md) · [재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/monitor.html) · [계획](../plans/2026-12-24_TMR_Dec24_27_Plan_ko.md). 사용자는 B+선 분리·절연을 포함한 시작 배선과 K1 전환 표시, S0 잠금 후 표시 해제, 체크·선택 없이 준비 버튼 계속 비활성, 실제 정지와 종료를 확인했다. USB 분리와 기록 종료까지 확인했다. 같은 시험은 반복하지 않는다.
- HTTP 2,280건에서 PWM 0. 양쪽 고전압 90표본은 약 9초로 계획보다 길었다. S0 첫 잠금 보고 때 J8은 이미 0.831 V였다. J8 하강 전 선택 차단은 [PC 검사](../../03_Firmware/tests/air_drive_c48/test_recovery.py) 근거다. J7 하강 중 첫 10 V 미만부터 78.5초 뒤 양쪽 저전압에 진입했다.
- 전원 변화 때 왼쪽 엔코더 −2 및 +1카운트. 첫 기동 UART 오류 1은 증가하지 않았다. 재기동과 분리 경계의 USB 진단 두 줄, HTTP 실패 37건과 수신 공백을 보존했다.
- 이후 C-50에서 B+선을 복원했다.

## 12/24 · C-49b 전단 단독에서 S0 해제 후 재기동 확인

- [실측과 해석](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/README.md) · [구간별 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/monitor.html) · [오프라인 검사](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/verify.py). 실측 `d5d51541`, 설치본 C-48 `e60d9b2f` 유지. PC 재기동 검사 5건 통과. 사용자가 모터 B+선 분리·절연, S2·시험 입력 없이 진행하는 절차에 완료를 보고했다. USB 두 장치의 분리를 확인했다.
- S0 해제 뒤 `ESTOP_LATCHED` 유지, STM32 B2 뒤 `RESTART`, ESP32 재기동 뒤 `MATCH · DISARMED · J7_ONLY` 71건, 전단이 높을 때 S0 재잠금 신호 복귀를 확인했다. HTTP 1,049건 좌우 PWM 0, J8 최대 15.825mV다. HTTP 전압 1,047건·자이로 1,045건이 USB와 일치했다. 웹 준비 문구와 실물 움직임은 별도 진술이 없다.
- 전단 상승 때 엔코더 −2/−1, 하강 때 +1/+1카운트 변화. C-27도 전원 전환 때만 소량 변했다. 원인은 미확정이다. 새 연결의 `DISARMED` 구간은 좌우 속도와 카운트 0이다. J7 하강 후 최종 53.659mV로 50mV 이하 `BOTH_LOW` 복귀는 기록되지 않았다. USB 분리 후 잔류 전압을 추정하지 않는다.
- 다음 검토는 모터 B+선 분리·절연을 유지한 채 K1 전환에 따른 C-48 전압·통신 확인 표시와 S0 재잠금 때 표시 해제를 확인하는 일이다. 시험 선택·준비·구동은 별도 범위다. 재빌드 시 C-48 임시 옵션이 제거된 상태에 유의한다.

## 12/24 · C-49a 두 보드 재기동 후 새 연결과 준비 잠금 확인

- [원본·검사 결과](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49a/README.md) · [구간별 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49a/monitor.html) · [PC 재현](../../03_Firmware/tests/air_drive_c48/test_recovery.py). 설치된 C-48(`e60d9b2f`)을 그대로 썼다. PC 재현 `2f4bc97d` 포함 864건 통과, USB 실측 `31aa2e21`. 펌웨어 변경·재설치 없음.
- STM32 B2 뒤 ESP32가 `RESTART`를 표시했다. ESP32도 재기동하자 두 기동 번호가 모두 바뀌고 `MATCH`로 돌아왔다. 사용자가 준비 잠금과 소등·정지를 확인했다. HTTP 362건 모두 `ESTOP_ACTIVE`, 좌우 PWM·속도·카운트 0이었다. USB 전압 358건·자이로 357건과 일치했다. B2 경계에서 깨진 엔코더 1행은 제외했다. 첫 기동에서 `ore=1`이 유지됐고 새 기동에서는 0이었다. 원인 분석은 보류다.
- PC에서는 이전 ESP32 번호의 요청을 거부했고 S0가 해제된 모의 양쪽 고전압에서만 새 선택을 받았다. 실물에서는 S0를 잠근 채 USB만 공급했다. 모터 B+선은 분리·절연, S1 OFF, 배터리와 USB 분리 상태다.
- 다음은 C-49b다. 모터 B+선의 분리·절연을 유지하고 S2와 구동 입력 없이, XL4015 #2의 보조 5V가 있는 전단 단독 조건에서 S0 해제 후 잠금 유지와 두 보드 순차 재기동 후 `DISARMED`·`J7_ONLY`·`MATCH` 및 준비 잠금을 검증한다. 아직 실차에서 해제·구동·보호 차단을 확인하지 않았다.

## 12/24 · C-48 설치와 저전압 준비 잠금 확인

- [함수별 안내](../../03_Firmware/tests/air_drive_c48/README.md) · [설치 원본과 대조](../../assets/logs/pcb_design/2026-12-22_first_board/air_drive_c48/README.md) · [새 기동 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_drive_c48/monitor.html). 두 펌웨어 `e60d9b2f`, 실측 `624542bf`, 재기동 조건 PC 검사 `fbf91ee0`. 사용자가 양쪽 빌드, STM32 Run과 ESP32 Flash, 준비 잠금 및 소등·정지를 확인했다. 빌드 옵션 `TMR_AIR48_ENABLED=1`은 두 프로젝트에 일시 적용하고 설치 후 제거했다. 설치본은 C-48이고 공통 헤더 기본값은 0이다.
- 화면 15,130바이트 일치. 새 AIR048 상태 253건 전부 READY·MATCH·ESTOP_ACTIVE·양쪽 저전압, 좌우 PWM·속도·카운트 0, err·drop 0이다. 253건 모두 USB 전압 및 자이로 표본과 일치했다. 새 기동에서 엔코더 437건 무변화, ADC 436쌍, 온도 43쌍, 자이로 433건 연속. 이전 SENSOR 419건 및 설치 구간 HTTP 시간 초과 12건과 분리했다. 실물 구동과 과전류·과열 차단은 미검증이다.
- C-48에서 S0를 해제해도 STM32 잠금이 남는다. STM32 단독 재기동 시 ESP32가 기동 번호 변경 또는 시각 역행을 감지하면 RESTART로 선택을 막는다. 이 세 경우는 PC에서 재현했다. 추가 후 C-41·44·48 및 모니터 검사 235건 통과. 이번 실물에서 해제나 재기동 시험은 하지 않았다.
- 다음은 모터 B+선 분리·절연과 배터리 분리를 유지한 채 정지 후 새 시험을 명시적으로 준비하는 절차를 설계·검증하는 일이다. 이전 세션의 재사용, 자동 재개, S0 제한 완화는 허용하지 않는다. 이후 공중 단측 구동 조건을 검토한다.

## 12/24 · C-47 통신 이력과 정지 회신 검증

- [함수별 코드와 사용법](../../03_Firmware/tests/history_c47/README.md) · [설치와 실측](../../assets/logs/pcb_design/2026-12-22_first_board/history_c47/README.md) · [누적 JSON](../../assets/logs/pcb_design/2026-12-22_first_board/history_c47/cold/history.json). ESP32 `8f67791e`, PC 재현 `4dae44d7`, 실측 `31d2cabd`. STM32 C-45 유지. 사용자 빌드·플래시 성공, 새 화면 57,188바이트가 BIN과 일치한다. PC 검사 790건 통과.
- ESP32만 재기동한 직후 왼쪽 세 건에서 ESP32가 선택을 수락했으나 0/45에서 `new_offer`로 자동 중단됐다. 두 보드를 함께 켠 뒤 왼쪽 11/45에서 Space로 수동 중단했다. 화면에서 중단 요청부터 수락까지 70ms, 정지 확인까지 230ms였다. 네 건 모두 DISARM ACK와 정지 표본 두 개가 기록됐다. PC HTTP는 여덟 시각 중 다섯 시각을 관측했고 불일치는 없었다.
- 사용자는 두 번 모두 소등·정지를 확인했다. 실물 구동 없이 종료했고 모터 B+선 분리·절연과 구동 차단을 유지한다. HTTP 922건에서 출력·속도 0, S0 잠금 신호, UART err 1 유지. 두 구간 모두 마지막 정지 확인 후 USB 일부 줄이 불완전했다.
- 다음 통신 확인은 두 보드를 모두 끈 상태에서 함께 기동한다. STM32에 남은 이전 상대 기동 번호가 첫 요청 거부를 일으키는 조건을 PC에서 재현했다. 이번 실물의 정확한 거부 분기와 C-46 당시 자동 중단 원인은 확정하지 않았다. 재발 시 STM32의 첫 요청 처리와 USB 누락 구간을 구분해 확인한다. 구동 허가·보호 조건 변경은 없다.

## 12/24 · C-46 전체 모니터 실측과 PC 표시 보완

- [실측과 원본 재검사](../../assets/logs/pcb_design/2026-12-22_first_board/monitor_c46/README.md) · [PC 모니터](../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md). C-45 이후 보드 변경 없음. IMU는 세 기동 모두 첫 시도에 응답했다. C-46 자이로 1,704개 연속, 전압·전류 센서 1,708쌍, 온도 170쌍. ESP32 1,134건 모두 K1·자이로 대조 일치, 양쪽 출력과 속도 0, 구동 차단·S0 잠금 신호. UART 누계 1 유지, 사용자 요청으로 원인 분석 보류.
- 사용자는 왼쪽 통신 확인 세 번 중 두 번째는 자동으로 멈췄고 세 번째는 직접 중단 후 정지 확인을 봤다. PC는 명령 번호 두 번의 변화와 두 USB 장치 분리를 확인했다. C-46.1은 ADC보다 늦은 자이로가 먼저 도착할 때 생긴 107개 표시 공백을 고쳤다. 바탕화면 `C46_20261224_1308.html`과 종합·자이로 CSV에 반영했다.
- 이후 C-47에서 선택·전송·중단 사유와 정지 회신을 한 기록에 남겼다. 두 번째 중단 원인은 미확인이다. 모터 B+선 분리·절연 유지, 배터리·ST-LINK 병용과 부하 중 실물 구동은 이번에 진행하지 않았다.

## 12/24 · C-45 IMU 확인과 USB 연결 순서 정정

- [두 기동 원본과 재검사](../../assets/logs/pcb_design/2026-12-22_first_board/imu_c45/README.md) · [STM32 변경 안내](../../03_Firmware/tests/imu_c45/README.md). STM32 `d39dc7c6` Run 검증 성공, ESP32 `5bc1644b` 유지. PB1 INT·PC4 RST를 사용한다. 두 기동 모두 첫 시도에 자이로가 들어왔다. 각각 362개·431개 연속, ESP32에서 비교 가능한 489건 모두 같은 순번·세 축·전압 판정이다.
- ① ESP32 → STM32 연결 후 STM32 Run에서 RESTART, STM32 → ESP32 분리. ② STM32 → ESP32 순차 USB 재인가에서 MATCH, ESP32 → STM32 분리. 사용자 설명과 [커널 기록](../../assets/logs/pcb_design/2026-12-22_first_board/imu_c45/usb_events.txt)이 일치한다. STM32 USART1 누계는 ① 0건, ② 첫 1초 진단부터 43초까지 14건이었다. ② 첫 진단은 PC의 ESP32 인식보다 543ms 빨랐다. 센서 I²C와 구분한다. 물리 원인·실물 재시도·장기 재발은 미확인이다.
- 사용자가 두 보드 소등·정지·이상 없음을 확인했다. 전원 분리와 모터 B+선 분리·절연, 구동 차단 유지. 다음 후보는 기존 C-44 수동 중단과 정지 회신 확인이다.

## 12/24 · C-44.1 오른쪽 통신 확인과 점멸 수정 검증 완료

- [오른쪽 통신과 설치 기록](../../assets/logs/pcb_design/2026-12-22_first_board/air_link_c44_1/README.md) · ESP32 `5bc1644b`와 STM32 `b5c387a6`. 사용자 빌드·플래시 성공. 오른쪽 ‘통신 45 / 45 · 정지 확인’, 버튼 점멸 없음, 소등·정지는 사용자 확인이다. [왼쪽 통신 확인](../../assets/logs/pcb_design/2026-12-22_first_board/air_link_c44/README.md)은 C-44였다. [안내서](../../03_Firmware/tests/air_link_c44/README.md)와 PC 검사 654건을 대조했다.
- 실제 페이지와 BIN이 일치했다. PC는 오른쪽 클릭 이후에 USB·HTTP를 기록했다. 659건 모두 S0 잠금 신호, 양쪽 저전압과 좌우 출력·속도 0. 비교 가능한 658건의 전압·판정과 자이로가 일치했다. IMU는 수신 구간에서 정상이나 이전 기동의 reset_tx_fail 원인은 미확인이다.
- 구동 차단 상태다. 전원과 모터 B+선 분리·절연을 유지한다. 실물 구동이나 부하 중 정지는 이번에 검증하지 않았다. 다음 후보는 USB 단독으로 진행 중 수동 중단과 정지 회신을 확인하는 것이다.

## 12/24 · C-43 공중 시험 중 회신과 정지 우선순위 PC 검증 완료

- [검증 64](../verification/64_Air_Link_C43_2026-12-24_ko.md) · PC 검사 `69b7e429`. 신규 116건, 전체 565건 통과. 좌우 각각 45쌍의 요청과 회신을 대조했다. 회신 대기 150ms에 ESP32 모형이 DISARM을 우선하고, 그 명령까지 잃으면 STM32 모형은 마지막 정상 요청 수신 후 300ms에 시험 상태를 닫았다.
- 보드는 `343b9fd0` C-41 센서 전용이다. 기존 STM32 파서는 새 요청을 거부한다. 다음 작업은 구동 차단을 유지하고 두 보드 코드에 시험 선택·회신 갱신·기존 정지 경로를 연결하는 것이다. 실물 지연과 실제 정지 시간은 미검증이다. 전원 분리와 모터 B+선 분리·절연 유지.

## 12/24 · C-42 조작권과 시험 번호 PC 검증 완료

- [검증 63](../verification/63_Air_Owner_C42_2026-12-24_ko.md) · PC 검사 `de7c778d`. C-42 96건, 기존 포함 449건 통과. C-41 ESP32 응답 276건에서 공중 시험 허가는 0건이었다. 정상 가상 좌우 시험은 C-40의 ARM 단계까지 각각 한 번 전달됐고 출력은 0이었다.
- ESP32 기존 회신 함수는 시험 활성 단계에서 기동 회신을 취소한다. 다음 C-43 후보는 공중 시험 중 회신과 정지 우선순위를 PC의 C 코드로 검증하는 작업이다. 두 기동 값이 동시에 재사용되는 경우는 미해결이다.
- 보드는 `343b9fd0` C-41 센서 전용 상태다. USB·배터리와 모터 B+선 분리·절연 유지. 새 빌드나 통전은 없었다.

## 12/24 · C-41 두 보드 빌드와 USB 단독 통신 확인

- [C-41 저장본과 PC 검사](../../03_Firmware/tests/sensor_link_c41/README.md) 9개 파일 21구간 일치, 353건 통과. 두 빌드 산출물 대조 후 소스 `343b9fd0`을 커밋했다.
- [C-41 원본과 재검사](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_link_c41/README.md). 새 ESP32 28.3초간 189건 전부 READY·센서 전용 MATCH·구동 차단, err/drop 0. 143개 공지 시각을 관측했다. 189건의 K1은 STM32와 일치했다. STM32 전압·전류 438묶음, 온도 43건, 엔코더 무변화. 전환 중 손상 줄과 새 기동 직후 자이로 순번 63→83은 별도로 기록했다.
- 사용자가 USB 분리를 알렸고 두 장치 모두 사라졌다. 모터 B+선 분리·절연과 전원 분리 유지. 다음 후보는 [C-40](../verification/62_Air_Sensor_C40_2026-12-24_ko.md)의 조작권·시험 번호를 기동 정보와 함께 검사하는 PC 검증이다. 실제 모터 구동은 미허가다.

## 12/24 · C-40 공중 단측 전진 허가와 중단 조건 PC 검증 완료

- [설계와 검사 범위](../verification/62_Air_Sensor_C40_2026-12-24_ko.md). PC 검사 `6d5685a1`. 기존 175건과 새 124건, 총 299건 통과. C-39 저전압 기록은 STM32 748건과 ESP32 410건 모두 구동을 허가하지 않았다. 33종의 이상 조건을 각각 10개 지점에 넣은 상태 모형에서 중단과 재시작 차단을 확인했다.
- 현재 보드 펌웨어는 C-39 `9946aef5`이다. 기본 구동 차단과 모터 B+선 분리·절연, 양쪽 USB 분리 상태를 유지한다. C-40의 90‰·5초는 PC 예시다. 실험값, 보호 한계, 실부하 전압 변동 및 실제 정지 시간은 확정하지 않았다.
- 다음 C-41 후보는 출력 차단을 유지한 두 보드 합의 절차 구현이다. 구버전 혼용·재기동·지연 시 선택 차단과 정지 우선을 먼저 검증한다.

## 12/24 · C-39 두 보드 빌드와 USB 단독 확인 완료

- [원본·CSV와 재검사](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_link_c39/README.md). 펌웨어 `9946aef5`, PC 검사 175건 통과. STM32의 전압·전류 센서 출력 748묶음과 온도 평균 74건을 확인했다. 새 ESP32의 410건 모두 READY, ESTOP_ACTIVE, 좌우 출력·속도 0, err·drop 0. K1 410건이 USB와 일치했다.
- 새 기동에서 재시도 사유와 저레벨 대기는 관측되지 않았다. 과거 err=1198의 원인과 실제 지연 복구는 미확정이다. 두 USB 분리 확인. 센서 전용 구동 차단과 모터 B+선 분리·절연 유지.
- 다음 후보는 [C-38 이후 공중 시험 조건](../verification/61_Sensor_Drive_C38_2026-12-24_ko.md)에 따라 두 보드가 허용할 시험을 제한하고 정지 조건을 PC에서 검증하는 일이다. 아직 실제 구동이나 전원 복원 단계에 들어가지 않았다.

## 12/24 · C-38 구동 조건과 기록 경로 검토 완료

- [C-38 PC 근거와 다음 작업](../verification/61_Sensor_Drive_C38_2026-12-24_ko.md). 기존 131건과 추가 13건 통과. STM32 C-32 센서 전용·ESP32 C-25 유지. C-36에서 브라우저 조회에 대응하는 K1 전압은 USB 전류 622블록 중 414개였다. ESP32 기동 FAILED는 시험 진입을 막는다. 원인 분석은 보류 중이다.
- C-39 후보는 센서 전용 설정에서 전압·전류·온도를 USB의 같은 시간축으로 모으고 기록 누락을 검출하는 일이다. 구동 허용, 타이머 변경, 실물 시험은 진행하지 않았다. S0 잠금·S1 OFF, 전원과 모터 B+선 분리·절연 유지.

## 12/24 · C-37 모터 회로 무전원 확인

- [사용자 계기 판독과 한계](../../assets/logs/pcb_design/2026-12-22_first_board/motor_path_c37/README.md). 모터 단자 간 좌 10 Ω·우 6.5 Ω. M1A↔M2A 2.119 MΩ, B−↔M1A 1.056 MΩ·B−↔M2A 1.065 MΩ. 측정 범위에서 직접 단락 징후 없음. 접촉저항·차체 절연·부하 동작은 미검증이다.
- 구동 차단과 C-36 종료 배선을 유지하도록 안내했다. 전원 인가와 펌웨어 변경은 없었다. 다음 후보 C-38은 센서 기록과 공중 시험 구동을 함께 처리할 조건의 PC 검토다.

## 12/24 · C-35 장착 보고, C-36 네 입력 동시 수신

[실제 배선 방향](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_placement_c35/installed.md) · [USB 결과와 한계](../../assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/README.md)

- 사용자는 간섭 없이 배치·배선 완료를 보고했다. 왼쪽 +i는 M1A → 모터 A, 오른쪽 +i는 모터 B → M2A다. 12월 23일 M2B 표기는 초기안이다.
- J3·J4 전압 평균 1.657621 / 1.657134 V, J5·J6 명목 환산 평균 27.83 / 28.01°C. 전류 622건과 온도 62건 연속, 엔코더 변화 없음. K1 414건 대조. ESP32 startup_state=FAILED는 별도 보류다.
- 02시 39분 두 USB 분리. 차체 전원과 모터 B+ 와고 쪽 분리·절연을 유지하는 조건으로 진행했다. 모터 구동·부호 확인·전류 및 온도 차단은 미검증이다. 다음 후보는 무전원 배선 확인이다.

## 12/23 · C-35 아크릴 아래 전류 센서 고정안 검토

[배치 근거와 미확인 항목](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_placement_c35/README.md) · [A4 종이 도안](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_placement_c35/C35.pdf)

- 사용자가 제안한 두 축은 MDD10A B+·B− 단자 쪽 양 모서리 고정홀이다. 연장 지지대 두 개와 절연판 한 장, 각 센서에 전용 M2 고정홀 두 곳을 쓰는 안이다. 도면상 축 간격 약 55.88 mm, 종이 모형 66 × 30 mm. S0·S2 위 높이·단자 돌출과 간섭 등 실물 적합성은 미확정이다.
- 차체 전진 기준 왼쪽 M1A에 센서 1(J3), 오른쪽 M2B에 센서 2(J4)를 각각 두는 후보만 검토했다. 모터 전류 두 경로는 독립이고 C-31의 센서 간 시험선을 실차에 연결하면 안 된다. C-34 종료 배선과 구동 차단을 유지한다.

## 12/23 · C-34 실물 온도 반응과 재연결 확인

[온도 기록·재검사](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c34/README.md) · [가온과 냉각](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c34/response.png)

- 센서 1 J5, 센서 2 J6에서 약 31°C 가온과 냉각을 관측했다. 첫 기동에 J5 개방 수준과 J6 순간 변동, PC 수신 공백이 있었다. 재장착 후 72초간 두 채널 모두 연속 수신했다. 초기 원인, 실제 온도 정확도와 모터 부착은 미확정이다.
- 16시 21분 두 USB 분리 확인. J5·J6은 재장착, J3·J4는 사용자가 직접 분리한 것이 마지막 보고다. 전류 입력은 재연결 확인 전까지 전류로 해석하지 않는다. 차체 S0 잠금·S1 OFF, 모터 B+선 분리·절연과 구동 차단을 유지한다. STM32 C-32, ESP32 C-25를 유지했다. 다음 후보는 실제 부착 전 센서 배선 고정 검토다. 아래는 단계별 과거 기록이다.

## 12/23 · C-33 저항 대입 3점 완료

[여섯 기동의 실측과 한계](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c33/README.md) · [비교 CSV](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c33/comparison.csv)

- J5 1번은 PC2 쪽 온도 입력, J6 1번은 PC3 쪽 온도 입력이며 2번은 각각 GND다. 9.94 → 4.15 → 1.661 kΩ에서 두 채널 모두 평균 약 2041 → 1203 → 584카운트였다. 온도 평균 288건 확보. 채널 식별과 변화 방향 확인. 실제 센서와 절대 정확도는 미검증이다.
- STM32 C-32 `b55a995f`와 ESP32 C-25 유지. 마지막 J5 → J6 전환에서 사용자가 ESP32 USB를 의도적으로 유지했다. 16시 00분 두 USB 분리 확인. 마지막 J6 시험선과 C-31 별도 시험선의 제거 여부는 미확인이다. 모터 B+ 분리·절연과 구동 차단을 유지한다. 다음 후보는 실제 NTC 확인이다. 아래는 단계별 과거 기록이다.

## 12/23 · C-33 저항 대입 준비

[C-33 비교 도구](../../04_PC_Serial_Control/tools/compare_temperature_resistor.py)를 준비하고 합성 입력으로 확인했다. [기준과 사용법](../progress/2026-12-23_progress.md#c-33--저항-대입-비교-준비). 전원과 배선은 C-32 종료 상태가 마지막 확인이다. J5·J6용 2핀 XHP-2 하네스와 약 10 kΩ 시험 저항을 확인한 후 한쪽씩 비교한다. 1호 실물 저항 대입과 실제 NTC 측정은 미실시다.

## 12/23 · C-32 USB 확인 완료, 다음은 C-33 저항 대입

[C-32 실측과 재검사](../../assets/logs/pcb_design/2026-12-22_first_board/temperature_c32/README.md) · [교체 안내와 PC 검사](../../03_Firmware/tests/temperature_adc_c32/README.md)

- STM32 `b55a995f` 저장본 검사 146건 통과 후 사용자 빌드·다운로드 완료. 전류 414건, 온도 41건 연속. K1 유효 응답 285건 모두 USB와 일치. 엔코더 변화 없음. 자이로 기동 직후 순번 47→49는 별도 점검 대상으로 남긴다.
- 두 USB 분리 확인. 모터 B+선 분리·절연과 구동 차단 유지. C-31 외부 부하 시험선 해체 여부는 미확인이다. 다음에는 J5·J6을 한 채널씩 알려진 저항으로 구분한다. 실제 NTC 측정과 절대 정확도는 미검증이다.

## 12/23 마감 · C-31 종료, 다음 후보는 온도 입력 기록

[검증 60](../verification/60_RevA3_Board1_C31_2026-12-23_ko.md) · [전류 대조](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [진행 기록](../progress/2026-12-23_progress.md)

- 사용자가 종료를 보고했고 03시 23분 두 USB 분리를 확인했다. 차체는 S0 잠금·S1 OFF, 모터 B+선은 와고 쪽 분리·절연이 마지막 확인 상태다. 와고에는 K1 87번과 후단 1 A 퓨즈선만 남았다. [배선도](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_K1_preflight.html#mount)의 C-13 검사는 이전 구성이다.
- NUCLEO·쉴드는 차체 만능기판에 장착했다. STM32 C-29는 구동 차단, ESP32 C-25는 K1 표시용이다. 두 전류 센서는 별도 부하에서 직렬로 비교했다. 기동별 영점을 사용했고 보정값은 변경하지 않았다. C-31 첫 기동의 정방향 계기값 누락은 새 기동에서 보완했다.
- C-32는 PC에서 J5·J6 기록 방식을 검토하는 제안 단계다. 실물 재시험과 배선 변경은 예정하지 않았다. USB 기동 순서와 통신 오류 원인 분석은 보류한다. 아래 내용은 각 단계 당시의 기록이다.

## 12/23 · C-31 정방향 클램프 대조 보완

[정방향 재측정·원본·그래프](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)　클램프 시작 0 A, 마지막 0.808 A. 차단 전 10초 J3 +0.80348 A, J4 +0.80621 A로 표시와의 차이는 −4.5 / −1.8 mA다. 최초 역방향 0.820 A는 유지했다. 판독 시각과 차단 뒤 클램프 값은 미확인이다. 절대 정확도와 모터 PWM 부하는 별도 검증 대상이다.

**최종 상태**　사용자 종료 보고와 03시 23분 두 USB 분리를 확인했다. 마지막 전류 방향은 정방향이다. 별도 시험선의 해체 여부는 미확인이다. 실제 배선과 전원 분리·잔류 전압을 확인한 뒤 다음 배선 작업을 진행한다. 펌웨어와 보정값은 그대로다.

## 12/23 · C-31 두 전류 센서의 정역 응답과 영점 복귀 확인

[원본·구간별 표·그래프·재검사](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)　STM32 C-29 `8709c958`과 ESP32 C-25 그대로다. 별도 LTC3780과 USB 저항 부하에 센서 1(J3)과 2(J4)를 직렬로 연결했다. 정방향 마지막 안정 구간의 추정 전류는 +0.822 / +0.826 A, 역방향 가운데 10초는 −0.831 / −0.822 A다. 역방향 클램프 표시는 0.820 A, 차단 후 평균은 각 기준에서 0.045 mV 이내로 돌아왔다. 정방향 클램프 값과 절대 정확도는 미확인이다.

**첫 기동 종료 상태**　사용자가 종료 완료를 보고했고 PC에서도 두 USB 분리를 확인했다. 두 방향은 ADC 6,376건이 이어진 단일 기동이다. 방향 변경 전 USB 분리 안내와 달리 중간 분리 기록은 없다. 첫 기동의 마지막 감지 방향은 역방향이다. 모터 부하 시험과 보정값 변경은 진행하지 않았다.

## 12/23 · C-30 전류 센서 영점 관측 완료

[원본·그래프와 재검사](../../assets/logs/pcb_design/2026-12-22_first_board/current_c30/README.md)　쉴드 J3 센서 1(PC0)과 J4 센서 2(PC1)의 이번 무전류 기준은 각각 1.656500 V와 1.658521 V다. 마지막 8.2초에 J4가 기준보다 0.909 mV 높아졌다. 고정 보정값으로 채택하지 않았다. STM32 `8709c958`에서 자이로와 함께 USB ADC 682건 연속 수신, K1 유효 응답 408건 일치. USB 인식 시간차와 고정 `err=25`는 기록만 남긴다.

**C-30 종료 당시 계획**　사용자가 USB 분리·이상 없음을 보고했고 PC에서도 분리를 확인했다. 배터리와 모터 B+선은 분리 상태 유지. C-31은 12/08에 사용한 별도 부하 구성과 기준 전류 계측 방법부터 확인하고 센서별 전류 방향과 부하 전후의 영점을 비교한다. 실차 모터 부하나 절대 정확도는 미검증이다.

## 12/23 · C-29 STM32 전류 입력 USB 기록 확인

[실측 원본·판정·재검사](../../03_Firmware/tests/current_adc_c29/README.md#c29-usb)　STM32 `8709c958` 다운로드 성공, ESP32 화면 C-25 유지. USB 전류 입력 709건 모두 유효하고 100 ms 간격이다. 엔코더 710건 변화 없음. K1 유효 응답 621건 모두 USB와 순번·시각이 일치했다. PC에서 두 USB 분리를 확인했다.

**C-29 종료 당시 계획**　C-30에서 모터 전원선을 분리·절연한 채 #5241 두 센서의 무전류 영점을 확인한다. 쉴드 J3·J4는 차체 만능기판의 J3_AUX5V와 구분한다. 이번 PC0·PC1 값은 영점으로 쓰지 않는다. ESP32 기동 ID 변경과 9.615초 조회 공백, STM32 자이로 `reset_tx_fail`은 별도 점검 대상으로 남긴다. 자이로 정상 송신과 동시 부하, Wi-Fi 연속성과 실전류는 미검증이다.

## 12/22~23 · C-28 USB 순서에 따른 표시 재현

[구간별 실측과 PC 대조](../../03_Firmware/tests/k1_voltage_c28/README.md)　사용자가 직접 연결 순서와 허브를 바꿨다. STM32가 먼저 인식된 한 구간은 `READY / err=1198`이었다. ESP32가 먼저 인식된 세 구간은 처음에 모두 `FAILED / err=0`이었다. A에서 STM32가 동작하는 동안 ESP32 기동 ID가 바뀐 뒤에는 `READY / err=0`이었다. C-26·27의 USB 내부 줄 누락은 이번 네 구간에서 재현되지 않았다. 허브별 대응·오류가 최초로 증가한 시점은 미확인이다.

**C-28 종료 당시**　펌웨어는 C-25 그대로였다. 사용자 종료 보고 후에도 00시 00분 33초에 D와 같은 기동 ID가 응답했다. S0 잠금·양쪽 저전압·좌우 PWM과 CPS 0, `FAILED / err=0`이었다. 이후 PC에서 00시 02분 10~11초에 [두 USB 장치 분리](../../assets/logs/pcb_design/2026-12-22_first_board/k1_c28/usb_events.txt)를 확인했다. 배터리와 모터 B+선 분리·절연 상태를 유지한다.

**12/23 우선순위**　PCB 검증을 이어간다. 사용자는 STM32 기동 시 누적 오류, ESP32 초기 통신 실패, USB 기록 일부 누락의 원인 분석과 수정을 추후 통신 점검 때 함께 진행하기로 했다. 기존 준비 잠금과 구동 차단은 유지한다.

## 12/22 · C-27 모터 전원 분리 상태에서 릴레이 전압 표시 확인

[원본과 전압 그래프](../verification/51_RevA3_First_Board_Inspection_ko.md#c27-relay)　C-25 설치 상태에서 저전압 → 전단만 → 양쪽 → 전단만 → 저전압을 확인했다. 양쪽 고전압 구간 J7·J8 평균 12.5927 / 12.5917 V. 최초와 최종 고전압 표본이 9.4초 떨어져 5초 계획을 넘었다. 상승 구간 조회 공백 1.5초. S0 잠금 신호가 잡힌 다음 표본에서 J8은 6.885 mV였다.

**종료와 다음 작업**　S0 잠금·S1 OFF, 배터리·알람과 USB 분리, 두 보드 소등·정지. 모터 B+선 와고 쪽은 계속 분리·절연한다. `err=36` 고정, 불완전한 USB 16줄이 관측됐다. 사용자는 같은 현상의 원인을 단정하기 전에 C-28에서 재현부터 하기로 했다.

## 12/22 · C-26 만능기판 장착과 무구동 통신 확인

[실측·근거와 재검사](../verification/51_RevA3_First_Board_Inspection_ko.md#c26-usb)　사용자가 C-25 `0ffb0ff0`의 ESP32 플래시와 STM32 Run 검증 성공을 보고했다. RevA.3 쉴드와 NUCLEO를 기존 만능기판에 장착하고 ESP32 UART를 연결했다. USB 전원에서 상태 조회 64건 모두 `READY / ESTOP_ACTIVE / BOTH_LOW`였다. J7 평균 16.215 mV, J8 평균 11.965 mV. 자이로가 정상 수신됐고 USB의 432건 중 조회와 대응하는 64건이 모두 일치했다.

**종료와 다음 확인**　사용자는 두 보드 소등·궤도 정지를 확인했고 PC에서도 두 USB가 사라졌다. S0 잠금·S1 OFF, 배터리·외부 전원과 #1 두 플러그 분리, 모터 B+선 분리·절연을 유지한다. TEL의 `err`는 처음부터 526으로 고정됐고 USB 진단 436줄 중 1줄은 불완전했다. 사용자는 당시 원인 분석을 보류하고 재발할 때 착수 여부를 정하기로 했다. 릴레이 전환·구동 시험은 이번에 진행하지 않았다.

## 12/22 · C-25 전압 전송과 브라우저 표시 구현·양쪽 빌드 확인

[송수신 경로와 PC 화면 예시](../../03_Firmware/tests/k1_voltage_c25/README.md)　사용자 요청으로 두 보드와 화면을 직접 수정했다. PC 검사 136건 통과. C-22의 5,179건을 재생해 ESP32 JSON과 PC 계산을 대조했다. 176 화면의 `K1 전압 관측 · C-25`는 J7과 J8을 분리해 표시하고 표본 만료 시 숫자를 지운다. 구동 차단과 기존 시험 응답 경로는 유지했다.

**빌드와 설치 구분**　두 보드 빌드 성공을 사용자에게 확인했다. STM32 ELF에서 전압 송신과 구동 차단을 확인했고 ESP32 바이너리에는 PC 검사본과 같은 43,447바이트 화면이 있다. 빌드 직후 조회한 ESP32는 기존 39,192바이트 화면과 `ESP_ONLY / FAILED / tel_count=0`을 반환했다. 두 USB 장치는 PC에 보이나 보드 간 UART 배선 상태는 확인 전이다.

**빌드 시점**　STM32는 C-24 설치 상태였다. ESP32부터 갱신하는 순서로 C-26을 진행했다.

## 12/22 · C-24 통합판 빌드와 USB 단독 확인 완료

[소스와 PC 검사](../../03_Firmware/tests/k1_voltage_c24/README.md) · [보드 실측과 원본](../verification/51_RevA3_First_Board_Inspection_ko.md#c24-usb)　설치판은 STM32 `d28f5983`이다. PC 검사 103건 통과. 사용자가 전압 변수 확인을 정상으로 보고했다. USB 979쌍에서 명령 점검 최대 1 ms, 엔코더 갱신 최대 5 ms, USB 오류 0건이었다. 자이로는 `reset_tx_fail`로 수신이 없어 정상 수신 중의 간격은 미확인이다.

**C-24 종료 배선**　PC에서 USB 분리를 확인했다. 모터 B+선의 와고 쪽 끝은 분리·절연 상태를 유지한다. C-24는 출력을 차단하고 전압 판정을 STM32 메모리에만 갱신한다.

**C-24에서 정한 다음 단계**　[전압 전달 설계](../verification/51c_RevA3_K1_Drive_Integration_ko.md#c-25에서-화면에-전달할-정보)에 따라 ESP32에서 전압 메시지와 시험 응답을 구분한 뒤 STM32 송신과 브라우저 표시를 구현한다. J7 전단과 J8 후단의 최신 전압·판정·사유를 표시하고 수신 중단 시 이전 값을 지운다. 구동 허가 조건은 유지한다.

## 12/22 · C-23 전압 측정과 주행 제어 통합 설계

[C-23 설계와 완료 기준](../verification/51c_RevA3_K1_Drive_Integration_ko.md)　C-22의 5,179개 블록 중 531개는 USART2가 연달아 보내면 선로 점유 시간이 20 ms를 넘는다. 최장은 29.25 ms다. PC 검사 63건 통과. C-23 당시 설치판은 C-20 전압 전용 모드였다.

**C-23에서 정한 순서**　STM32 센서 링크의 구동 금지를 유지하고 DMA 완료 시각과 순번을 받아 주행 루프에서 전압 계산만 수행한다. 전용판의 원본 기록과 기존 PC 검사를 보존한다. ESP32 전송과 브라우저 표시는 C-25에서 다룬다. 배선과 전원을 바꿀 필요가 없다.

## 12/22 · C-22 릴레이 전압 전환 기록 대조

[C-22 USB 실측과 그래프](../verification/51_RevA3_First_Board_Inspection_ko.md#c22-relay)　ADC 5,179건에서 STM32의 전환 15건이 PC 계산과 일치했다. H1 표시는 0.1 mV → 12.59 V → 0.1 mV, 양쪽 높음 구간의 J8 평균은 12.615617 V였다. 후단 10 V 이상은 약 33.9초로 계획한 5초를 넘었다. 사용자는 계기 판독 때문에 S0를 늦게 눌렀다고 설명했다. S0 조작 시각과 차단 지연은 알 수 없다.

[C-21 원본과 대조 결과](../verification/51_RevA3_First_Board_Inspection_ko.md#c21-usb)　사용자가 C-20 빌드를 Run으로 내려받고 다운로드 검증 성공·USB 분리·정지·이상 없음을 보고했다. Run 이후 ADC 350건은 100 ms 간격이며 STM32가 보낸 첫 판정과 양쪽 저전압 확정 두 줄이 PC 계산과 일치했다. J7은 첫 100건 평균 22.076 mV에서 마지막 100건 평균 15.957 mV로 낮아졌다. 과거 영점 비교는 J7 검토·J8 범위 이내다. 자이로 기동 오류 `first_int_timeout`은 남아 있다.

[C-20 함수별 교체 코드](../../03_Firmware/tests/k1_voltage_c20/README.md)　사용자가 STM32 [main.c](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L491-L522) 네 곳을 직접 입력하고 중복된 함수 선언을 제거했다. [PC 판독기](../../04_PC_Serial_Control/tools/check_k1_events.py)는 전체 USB 기록에서 K1_STATE를 같은 기동과 순번의 ADC 판정에 대조한다. 실제 저장본으로 PC 검사 59건 통과. C-19의 Debug 기동 이후 2,274건에서 전환 18건을 재현했다. [C-20 빌드](../progress/2026-12-22_progress.md#c20-build)에서 정상 전환과 측정 중단 시 전송하는 두 호출을 확인했다. USB 단독 기동에서 첫 두 메시지를 확인했다.

**현재 배선**　MDD10A B+선은 와고 쪽 끝만 분리·절연했다. 와고에는 K1 87번과 후단 퓨즈선만 남아 있다. F1 10 A·F2 1 A·감지선별 1 A, J7·J8 연결 상태다. C-22에서 사용자가 S0 조작과 H1 하강을 보고했고 PC가 양쪽 저전압 복귀와 USB 분리를 확인했다. S1 위치와 배터리·알람 분리 여부는 별도 확인되지 않았다.

[C-19 전압 전환과 원본](../verification/51_RevA3_First_Board_Inspection_ko.md#c19-transition)　사용자 화면의 `K1_J7_ONLY → K1_BOTH_HIGH → K1_J7_ONLY`와 USB 원시값 재생 순서가 일치했다. 양쪽 높음 평균 J7 12.622103 V·J8 12.622263 V, H1 계기 표시는 릴레이 작동 중 12.62 V, S0 잠금 후 0.0 mV였다. Debug 기동 후 ADC 2,274건의 PC 재생에서 C와 Python이 일치했다. J8이 10 V 이상인 구간은 약 8.8초로 계획한 5초를 초과했다.

[C-15 실측과 원본](../verification/51_RevA3_First_Board_Inspection_ko.md#c15-fused)　USB 수신 3,746건 유효, 간격 100 ms. 전단만 상승 → 두 채널 약 12.624 V → 후단 10.381 mV·전단 12.630 V 순서로 나타났다. H1은 계기 12.60 V, 후단 ADC 평균 12.624234 V였다. 두 퓨즈를 통한 전압 전달을 확인했다. 후단 상승 구간은 약 24.9초로 계획한 5초를 넘었다.

[C-16 전압 판정 설계와 PC 재생](../verification/51b_RevA3_K1_Voltage_State_ko.md)　C-10·11·12·14·15의 ADC 11,618건을 재생했다. 기존 안정 구간 7곳의 1,974건은 모두 예상과 일치했다. 전압이 급변하면 이전 표시를 거두고 100 ms 간격의 두 블록이 안정되면 새 상태를 표시한다. C-14의 엄격한 영점 대조는 계속 보류한다. 퓨즈 차단 성능·모터 부하·비상정지 응답 시간·절대 정확도 ±0.10 V는 미검증이다.

[C-17 입력본](../../03_Firmware/stm32_uart_mvp/Core/Src/k1_voltage.c) · [입력 안내](../../03_Firmware/tests/k1_voltage_c17/README.md) · [PC 검사](../../03_Firmware/tests/k1_voltage_c17/test_c17.py)　사용자가 세 파일을 저장하고 오타 다섯 곳을 수정했다. 실제 입력본으로 검사 41건 통과. ADC 11,618건의 순번·시각·VDDA·J7·J8·상태·사유가 C-16과 같았다. 모의 ADC 루프에서 기존 USB 출력과 오류 처리를 확인했다. 디버거용 결과는 `s_k1_voltage`에 남긴다.

[C-17 빌드 확인](../progress/2026-12-22_progress.md#c17-build)　사용자가 오류 없이 빌드했다. 19시 25분 55초 Debug ELF의 `main`에서 진단 함수 세 개의 호출과 `s_k1_voltage` 위치를 확인했다. PC 검사 41건도 통과했다.

[C-18 USB 단독 결과와 원본](../verification/51_RevA3_First_Board_Inspection_ko.md#c18-debug)　사용자가 Debug에서 `K1_BOTH_LOW` 유지를 보고했다. ADC 356건이 모두 유효했고 보드 시각 간격은 모두 100 ms다. 전단 평균 13.649 mV·후단 평균 9.065 mV로 두 채널 모두 과거 영점 범위 안이다.

**다음 실물 작업**　동일한 릴레이 시험은 반복하지 않는다. 모터 B+선은 분리·절연 상태로 유지한다. 다음 실물 작업 전에 전원 분리 상태를 확인한다. 계기 숫자를 읽는 것보다 계획한 차단 시점을 우선한다. 전압 상태 진단과 구동 허용 조건을 분리해서 검토한다.

[C-14 결과와 원본](../verification/51_RevA3_First_Board_Inspection_ko.md#c14-result)　음극 바 기준 양극 바 7.4 mV, B+ 0.472 V로 계획한 5.0 mV를 넘었다. 340건 중 전단 1건·후단 198건이 과거 범위를 벗어났다. 마지막 100건은 두 채널 모두 범위 안이며 전단 평균 14.077 mV·후단 평균 10.649 mV다. 영점 복귀를 확인했고 전체 일치 판정은 보류했다. 사용자는 J7·J8 연결 유지와 USB 분리를 확인했다.

**C-13 · 무전원 검사 종료**　[12/22 재확인](../verification/51_RevA3_First_Board_Inspection_ko.md#c13-resistance-recheck)에서 음극 바↔양극 바 4.66 kΩ, 음극 바↔MDD10A B+ 9.98 kΩ, 양극 바↔B+ 14.64 kΩ이다. 앞의 두 표시를 더한 값이 세 번째와 일치하고 직접 단락 징후는 없다. 이전 MΩ 표시의 원인은 미확정이다. 재측정은 필요 없다. 사용자가 임시 저항 두 개(4.7 kΩ·10 kΩ)와 집게를 제거했다고 보고했다. 퓨즈 차단 성능과 부하 시험은 미검증이다.

**분기점에서 퓨즈 홀더까지 확인 완료**　사용자가 양극 바→전단 1 A 퓨즈 홀더와 와고→후단 1 A 퓨즈 홀더 구간의 피복·고정 상태가 모두 정상이라고 보고했다. 두 구간의 육안 확인은 반복하지 않는다.

**이전 잔류 전압 관찰**　[J7·J8은 쉴드에서 분리](../verification/51_RevA3_First_Board_Inspection_ko.md#k1-sense-fuses). 4.7 kΩ 저항을 뗀 뒤 음극 바 기준 B1 전단 1.3 mV·H1 후단 17.5 mV를 확인했다. 앞서 정정한 0 V는 사용하지 않는다. 후속 확인에서 H1과 음극 바 사이에 4.7 kΩ을 연결한 동안 MDD10A B+는 0 mV로 보고됐다. 첫 Ω 측정은 참고용이다. S0 잠금·S1 OFF·S2 미조작·배터리와 알람·USB·외부 전원 분리 유지. 저항을 뗀 뒤 같은 B+에서 약 7초마다 0.1 mV씩 표시가 올라 0.5 mV, 양극 바에서 5.9 mV가 보고됐다. 정확한 경과 시간은 미확인이다. B+는 계기 허용차 안에서 0 V와 구분하기 어렵다. 양극 바는 잔류 전압이 표시됐다. 저항 제거 후 관찰은 종료했다.

**재확인 전 여섯 표시**　[C-13 무전원 검사](../verification/51_RevA3_First_Board_Inspection_ko.md#c13-bleeders) ①~③ 각각 0.0 Ω, ④~⑥ 순서대로 2.35·4.24·1.33 MΩ으로 해석했다. 사용자가 ④~⑥에서 B1 → 4.7 kΩ → 공통 접점 → 10 kΩ → H1, 공통 접점 → 음극 바로 연결했다고 정정했다. 이 구성은 계획과 같지만 측정값은 예상과 맞지 않는다. 두 저항의 접합이 유지되면 음극 바 연결만 빠져도 ⑥의 14.7 kΩ 경로는 남는다. Ω 전환 직전 네 지점의 DC 전압은 미확인이다. 결과는 참고용이다. B1과 H1을 직접 잇지 않는다. 전원은 계속 분리하고 주배선은 그대로 둔다. #1 보드용 두 플러그 분리와 #2 J3 복원은 C-12 당시 기록이다. [오늘 기록](../progress/2026-12-22_progress.md)에 변경 전 실측과 이후 배선을 구분했다.

**C-13 후속 DC 표시**　[음극 바 기준](../verification/51_RevA3_First_Board_Inspection_ko.md#c13-dc-recheck) 양극 바·MDD10A B+·B1은 각각 0.1 mV, H1은 0.0 mV다. 모두 계기 영점 부근이며 앞선 MΩ 표시의 원인은 미확정이다. 전원과 J7·J8을 계속 분리하고 ①~③은 반복하지 않는다. 네 지점이 모두 DC 0 V로 안정된 경우에만 두 임시 저항을 유지하고 ④~⑥을 확인하도록 안내했다. 통전·구동은 보류한다.

## 12/21 · RevA.3 1호 기판 무전원 검사 통과

모터 시험은 SENSOR-LINK 178에서 보류하고 PCB 1호로 전환했다. 사용자가 [빈 기판 검사 11쌍](../verification/51_RevA3_First_Board_Inspection_ko.md)을 측정해 도통 6쌍·개방 5쌍 모두 일치를 보고했다. [회로도·PCB·발주 ZIP 대조](../../assets/logs/pcb_design/2026-12-21_first_board/README.md)도 완료했다. 다른 네 장의 전기 검사 기록은 없다.

다음은 1호 부품 배치와 방향 확인이다. 기존 부품 수량과 빈 기판 검사는 반복하지 않는다. 조립 후 무전원 검사와 첫 전원 조건 확인은 남아 있다.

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

## 12/21 새벽 마감 당시 · 161회차까지

**로봇은 정지했고 사용자가 S0 잠금·S1 OFF와 이상 없음을 확인했다.** 마지막 조회 5건 모두 ESTOP_ACTIVE·좌우 출력과 속도 0이었다. 설치 기준은 두 보드 변경 f8d9ad9c와 159 화면이다.

공중 좌회전 10건 모두 5초를 마쳤다. 첫 PI 이후에는 매번 오른쪽이 더 돌았다. 출발값 −95/+90‰는 유지하고 기존 470쌍으로 왼쪽 후진 기본 듀티만 비교한다. 펌웨어 변경과 새 실측은 아직 결정하지 않았다. 지면 회전각·정지 거리와 실물 Nav2 도착, PCB 1호 접점 검수는 남아 있다.

[다음 세션](NEXT_SESSION_START_PROMPT.md) · [검증 59](../verification/59_Pivot_PI_2026-12-21_ko.md) · [12/21 기록](../progress/2026-12-21_progress.md) · [1호 검수표](../verification/51_RevA3_First_Board_Inspection_ko.md)

---

아래는 회차별 당시 기록이다. 이전 회차의 다음 단계와 설치판은 그 시점에 해당한다.

## SENSOR-LINK-161 · 공중 좌회전 추가 9회 모두 완료

- [10회 비교·원본·그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · 좌 −95/우 +90‰ 출발, 400 CPS, 5초에서 추가 9건 모두 PASS. 첫 시험 포함 10건에서 첫 PI 시점의 절대 차이는 평균 10.1카운트, 관측된 최대 절대 차이는 전체 구간에서 65였다. PI 보고 470쌍의 출력을 재현했다.
- PI 구간 4.6초 동안 10건 모두 오른쪽이 더 돌았다. 평균 속력은 왼쪽 후진 387.35, 오른쪽 전진 394.17 CPS였다. 실물 정지·S0 잠금·S1 OFF·이상 없음과 보드 비상정지·양쪽 0을 확인했다. 다음은 출발을 유지하고 왼쪽 후진 기본 듀티만 검토한다. 회전각은 미측정이다.

## SENSOR-LINK-160 · 공중 좌회전 출발 보정 첫 실측

- [저장 파일·USB 대조·비교 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_160/README.md) · 두 보드 빌드·다운로드 후 좌 −95/우 +90‰ 출발, 양쪽 400 CPS, 5초 47/47회·2/2 PASS. 첫 PI에서 기존 오른쪽 90·51카운트 선행이 이번에는 왼쪽 11로 바뀌었다. 종료 때는 오른쪽이 36 앞섰다.
- 사용자가 실제 방향과 정지·S1 OFF·이상 없음을 확인했다. 종료 뒤 S0 감지, 좌우 PWM·속도 0을 확인했다. 자이로 초기화 오류로 각도는 미측정이다. 다음은 동일 조건의 재현성을 먼저 확인하고 후반 속도 차이를 별도로 판단한다.

## SENSOR-LINK-159 · 공중 좌회전 출발 비교 구현

- [두 보드 변경과 PC 검사](../../assets/logs/sensor_design/2026-12-21_sensor_link_159/README.md) · 159 화면에 좌 −95‰·우 +90‰로 출발하는 공중 전용 좌회전 A를 추가했다. 기존 A, 400 CPS PI, 10% 상한과 100카운트 중단은 유지했다. PC에서 47회 완료와 첫 보정 전 차이 중단을 확인하고 보관 기록 81건을 판독했다.
- 두 보드 빌드·다운로드와 실측은 아직이다. 다음은 사용자 빌드 후 모터 전원 분리 상태에서 새 화면과 준비 잠금을 확인하는 단계다. 실측에서는 첫 PI 시점의 오른쪽 선행량을 기존 90·51카운트와 비교한다.

## SENSOR-LINK-158 · 좌회전 출발과 누적 회전량 보정 설계

- [실측 대조·보정 계산·그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_158/README.md) · 147·148회차 공중 좌회전은 첫 보정 때 오른쪽이 이미 90·51카운트 앞섰다. 기존 속도·카운트로 좌우 PWM 21쌍을 재현했다. PC에서 왼쪽 후진 출발 95‰와 오른쪽 전진 90‰를 먼저 비교하고, 왼쪽 후진 기본값 +4‰와 앞선 쪽 최대 4‰ 감산은 각각 분리해 검토한다.
- 159회차는 PC에서 출발 쌍 전달과 잘못된 조합 거절을 확인한다. 우회전 출발값은 보류했다. 100카운트 중단과 10% 상한은 유지한다. 보드 코드 변경·실물 구동은 없었으며 새 출력의 효과는 미검증이다.

## SENSOR-LINK-157 · 공중 11% 전진·정지·후진 반복

- [좌우 60초 기록과 비교 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_157/README.md) · 공중에서 한쪽씩 전진 10초·정지 5초·후진 10초·정지 5초를 두 번씩 진행했다. 40·41번 모두 8/8 PASS다. 여덟 정지 구간에서 각각 최소 4.6초간 양쪽 속도·출력 0과 카운트 유지가 관측됐다. 시험 뒤 5회 모두 S0 잠금·양쪽 0이었다.
- 후진 초반(1~5초)보다 후반(6~10초)이 오른쪽 77.25·82 CPS, 왼쪽 26.25·12 CPS 빨랐다. 방향 전환 자체의 영향은 미확정이다. 다음 158회차는 기존 실측으로 방향별 기본 듀티와 PI 보정 범위를 검토한다.

## SENSOR-LINK-156 · 공중 11% 고정 출력 30초

- [네 방향 원본과 속력 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_156/README.md) · 각 30초와 구동 표본 300개를 확인했다. 34·36·37번은 PASS, 35번 왼쪽 후진은 마지막 시험 상태 STOPPING·화면 결과 미확인이다. 35번도 STM32가 DISARMED·양쪽 출력 및 속도 0을 두 번 보고했다. 사용자가 실물 확인에 정상이라고 답했고 마지막 조회 5건 모두 S0 잠금 감지·양쪽 0이었다.
- 1~5초 대비 26~30초 속력은 왼쪽 전진 +23.25, 왼쪽 후진 +82.75, 오른쪽 전진 +32, 오른쪽 후진 +117.75 CPS다. 원인과 고정 보정값은 미확정이다. 다음 157회차에서는 정지 후 방향 전환 시 같은 방향의 첫 번째와 두 번째 출발을 비교한다.

## SENSOR-LINK-155 · 공중 궤도별 고정 듀티 9~12% 대조

- [세션별 판정과 속력 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_155/README.md) · 새 파일 12건에서 각각 5초 구동과 최종 양쪽 0을 확인했다. 화면 완료 4건, 출력 0 보고 뒤 키 해제 사유로 중단 7건, 화면 결과 미확인·보드 PASS 1건(25번)이다. 마지막 조회 5건 모두 S0 잠금 감지·양쪽 0이었다.
- 24번은 오른쪽 순서에서 잘못 선택한 왼쪽 전진 110‰로 분리하고 오른쪽은 25번, 왼쪽은 32번을 썼다. 왼쪽 전진 90‰는 사용자 확인대로 저장을 생략했다. 154회차 포함 16조건 중 15조건에 5초 기록이 있다. 24·32번의 차이가 87 CPS여서 다음 분석에서는 같은 조건의 편차와 방향 차이를 구분한다.

## SENSOR-LINK-154 · 오른쪽 후진 9→10→11→12% 순서 대조

- [원본 네 건과 비교 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_154/README.md) · 각 5초 완료, 1~5초 평균 453·543.25·638.25·729.25 CPS다. 정지·종료·이상 없음은 사용자가 확인했고 마지막 조회 5건 모두 S0 잠금 감지·양쪽 0이었다. 구동 중 별도 USB 기록은 없다.
- 첫 순서인 9%도 출발했다. 153회차와 초기 속력 차이가 가장 컸던 조건은 10%였다. 순서 영향과 최소 기동 듀티는 미확정이다. 다음 후보는 다른 궤도·방향을 같은 5초 조건에서 비교하는 것이다.

## SENSOR-LINK-153 · 오른쪽 후진 고정 듀티 5초 기동 비교

- [원본 4건과 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_153/README.md) · 공중 단독 후진 10→11→12→9%가 모두 5초를 완료했다. 첫 구동 표본부터 300 ms 속력은 순서대로 313.33·510·670·420 CPS, 1~5초 평균은 494·618.25·727·460.25 CPS였다. USB 카운트와 일치했다. 사용자가 종료·이상 없음을 확인했고 S0 잠금과 양쪽 0을 대조했다.
- 9%는 152회차에 멎었고 이번에는 완료했다. 최소 기동 듀티는 미확정이다. 다음 후보는 9%·10%의 순서에 따른 반복 편차 확인이다. 12%는 기존 공중 시험의 설정 상한이다. 이번에는 펌웨어와 정지 조건을 변경하지 않았다.

## SENSOR-LINK-152 · 공중 고정 듀티 9%에서 좌우 전후진 비교

- [저장 4건·USB 대조와 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_152/README.md) · 150 화면에서 한쪽씩 구동했다. 30초 완료 건의 첫 1초 제외 평균은 왼쪽 전진 419.66, 왼쪽 후진 336.03, 오른쪽 전진 479.48 CPS다. 첫 왼쪽 전진은 사용자가 W를 놓은 별도 시도다.
- 오른쪽 후진은 30카운트 움직인 뒤 `stopped`로 중단되고 3카운트 되돌아와 정지했다. 마지막 5건은 S0 잠금 감지·양쪽 출력과 속도 0이었다. 사용자가 평소대로 종료했다고 확인했다. 추가 구동을 보류했다. 전원 분리 상태에서 오른쪽 궤도와 배선부터 확인한다. 온도·전류와 정지 원인은 미확정이다.

## SENSOR-LINK-151 · 공중 시험 전 화면과 준비 잠금 확인

- [정지 상태 대조](../../assets/logs/sensor_design/2026-12-21_sensor_link_151/README.md) · 기준 커밋 `9d59c861`. 사용자가 직접 재기동과 150 화면의 공중 고정 듀티·왼쪽 전진 90‰·30초, 준비 잠금과 실제 정지를 확인했다. 재기동 뒤 15건 모두 READY·ESTOP_ACTIVE, 좌우 PWM·CPS 0이었다. 자이로 값은 없었다.
- 다음 후보는 공중에서 왼쪽만 전진 90‰를 30초 유지해 출발과 후반 속력을 비교하는 시험이다. 이번에는 모터를 구동하지 않았다.

## SENSOR-LINK-150 · 공중 고정 듀티·속도 유지·방향 전환

- [설정과 검증 근거](../../03_Firmware/tests/motor_bench/README.md). STM32와 ESP32에 한쪽 또는 양쪽의 30초 유지와 전진 10초·정지 5초·후진 10초·정지 5초 두 번 반복을 추가했다. 고정 듀티 50~120‰와 PI 300·400·500 CPS를 분리했다. 지면 출력 상한은 유지했다. PC 판독기로 구간별 속력과 출력을 비교한다.
- PC에서 합성 엔코더·통신 33건과 Chrome 저장·판독 3건이 예상과 일치했다. 기존 직진·회전과 판독기 검사도 통과했다. 사용자가 두 보드 빌드 성공과 Run·플래시 진행을 알렸다. [빌드 파일과 HTML 대조](../../assets/logs/sensor_design/2026-12-21_sensor_link_150/build.txt)에서 STM32 실행 파일의 새 심벌과 ESP32 화면을 확인했다. 공중 모터 특성 실측은 남아 있다.

## SENSOR-LINK-149 · 듀티별 모터 특성 실험 조사

- [외부 프로젝트 8건과 우리 기록 비교](../../assets/logs/sensor_design/2026-12-21_sensor_link_149/README.md) · [그래프 포함 PDF](../../assets/logs/sensor_design/2026-12-21_sensor_link_149/motor_tests_ko.pdf). 실측 결과 6건과 보정 코드 2건을 구분했다. 54회차에서 좌우 전진·후진 각각 39단계의 초기 300 ms와 후반 500 ms를 재계산했다. 후반 속력 156개는 65회차와 일치했다.
- 9% 단독 재출발 초기에는 왼쪽 후진 450.0·오른쪽 전진 413.3 CPS였다. 최근 두 공중 좌회전에서는 반대로 오른쪽이 앞섰다. 속도별 기본 듀티를 정하기 전에 같은 조건의 출발 편차와 회전 방향별 차이를 확인한다. 7~10%로 전체 속도 범위를 판단하지 않는다. 펌웨어 변경·추가 구동은 없었다. 다음 실물 구동 전 S0 입력 대조는 남아 있다.

## SENSOR-LINK-148 · 추가 공중 좌회전 기록 대조

- [두 저장본의 비교와 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_148/README.md). 왼쪽 후진의 초기 300 ms 평균 속력이 120에서 240 CPS로 올랐다. 첫 보정 때 오른쪽 선행은 90에서 51카운트로 줄었다. 이후에도 차이가 더 벌어져 STM32가 좌우 차이 100카운트 기준으로 중단했다. 최종 좌우 PWM·CPS 0을 확인했다.
- 기준 소스 `3f74b300`으로 재계산한 보정 출력이 신규 기록 20쌍과 일치했다. 두 좌회전 기록만으로는 모터별 차이와 방향 영향을 구분할 수 없다. 펌웨어 변경이나 추가 구동 없이 저장본만 분석했다. 다음 실물 구동 전 S0 입력 대조는 남아 있다.

## SENSOR-LINK-147 · 공중 좌회전 400 CPS 중단

- [147회차 원본과 분석](../../assets/logs/sensor_design/2026-12-21_sensor_link_147/README.md) · [앞선 기동의 S0 기록](../../assets/logs/sensor_design/2026-12-21_sensor_link_146/README.md). 145회차 기준 소스 `3f74b300`의 A 방향 부호와 PI 보고를 확인했다. 첫 보정(355 ms)에 좌 −120·우 +410 CPS, 진행량 차이 90이었다. 다음 보고에서 차이가 100에 도달해 중단됐고 최종 양쪽 0을 확인했다. 출력 한도와 중단 조건은 유지했다.
- 사용자는 양쪽 회전·종료·이상 없음으로 보고했다. 종료 후 Wi-Fi 조회는 DISARMED·DISARM이었다. 다음 구동은 모터 전원 차단 상태에서 S0 잠금과 보드 입력을 대조한 뒤 판단한다. 공중 A의 속도 유지와 D, 지면 회전각은 미확인이다.

## 12/21 · SENSOR-LINK-145 · 제자리 회전 코드 반영과 두 보드 빌드 파일 대조

- [입력 안내](../../03_Firmware/tests/ground_pi_145/README.md) · [판독과 검증](../../assets/logs/sensor_design/2026-12-21_sensor_link_145/README.md). 사용자가 입력한 5개 블록을 유지하고 위임받은 나머지 18개를 적용했다. 7개 파일의 해시가 검증본과 일치했다. A는 좌 −400·우 +400, D는 좌 +400·우 −400 CPS로 최대 5초다. 기존 직진 W도 유지했다.
- 실제 저장본으로 직진 80건·회전 49건·브라우저 21건을 다시 검사해 예상 판정을 확인했다. STM32 ELF에 회전 설정이 있고 사용자가 갱신을 확인한 ESP32 화면은 새 BIN과 일치했다. STM32에 설치한 판본은 별도 확인한다.
- 모터 전원을 분리한 채 새 메뉴 잠금과 S0 신호를 확인하고 공중에서 한 방향씩 확인한 뒤 지면에서 촬영한다. 현재까지 실물 회전 결과는 미확인이다.

## 12/21 · SENSOR-LINK-144 · 제자리 회전 측정 준비

- [기존 좌회전 기록과 다음 시험안](../../assets/logs/sensor_design/2026-12-21_sensor_link_144/README.md). 18·25회차에서 실물 오도메트리와 자이로 융합이 이미 동작했다. 이번 목표는 좌우 제자리 회전을 고정 영상과 대조하는 것이다. PC 판독 검사 5개 통과. 400 CPS씩 반대 방향으로 최대 5초는 후보 조건이다.
- 현재 133 화면은 양쪽 전진 전용이다. 전용 모드와 좌우별 방향 검사를 준비한 뒤 PC와 공중에서 먼저 확인한다. 다음 지면 구동 전 모터 전원 미인가 상태에서 S0 잠금과 보드 신호를 대조한다. 이번에는 펌웨어 변경이나 실물 구동이 없었다.

## 12/21 · SENSOR-LINK-143 · 추가 카펫 직진 분석 완료

- [두 영상과 주행 기록 비교](../../assets/logs/sensor_design/2026-12-21_sensor_link_143/README.md). 같은 400 CPS·5초에서 영상 전진량 153.0 → 154.8 mm, 엔코더 152.7 → 154.0 mm였다. 둘 다 왼쪽으로 약 1~2 mm 벗어났다. 목표 대비 5초간 회전량 부족 중 첫 1초의 비중은 각각 54%, 48%다.
- 새 저장본도 30 fps다. 보드 시각과 영상의 공통 신호가 없어 실제 제동 거리·지연은 미측정이다. 새 JSON의 최종 좌우 출력·속도는 0이고 물리 스위치 상태는 미확인이다. 다음 지면 구동 전 모터 전원 미인가 상태에서 S0 잠금과 보드 보고를 대조한다. PCB 1호 검수는 병행한다.

## 12/21 · SENSOR-LINK-142 · 카펫에서 고정 영상으로 직진량 대조

- [실측 자료와 그래프](../../assets/logs/sensor_design/2026-12-21_sensor_link_142/README.md). 400 CPS·5초 한 번 완료. 영상 약 153 mm, 엔코더 152.7 mm, 왼쪽 약 1~2 mm다. 사용자 종료 보고는 양쪽 정지·S0 잠금·S1 OFF다. 이번 기동에서 보드 잠금 신호는 확인되지 않았다.
- 같은 카펫 직진은 재시험하지 않는다. 실제 제동 거리는 정지 결정과 영상의 공통 신호를 마련한 뒤 판단한다. 다음 지면 구동 전에는 모터 전원 미인가 상태에서 물리 S0 잠금과 ESTOP_ACTIVE를 대조한다. PCB 1호 검수는 병행한다.

## 12/20 · SENSOR-LINK-141 · 실제 전진량과 쏠림을 재기 위한 준비

- [측정안과 판독기](../../assets/logs/sensor_design/2026-12-20_sensor_link_141/README.md)로 400 CPS·5초 지면 저장본 15건을 대조했다. 정상 완료 14건과 135회차 중단 1건이다. 최근 카펫 3건의 평균 궤도 환산 길이는 156.7 mm다. 실제 차체 변위·정지 거리는 미측정이다.
- 사용자가 기존 위치 자료는 없고 고정 촬영은 가능하다고 확인했다. 전원을 분리한 상태에서 같은 높이의 차체 앞뒤 기준점과 중심 간격부터 정한다. 다음 구동 전 S0 잠금 보고와 방호를 대조한다. 정지 결정 시각과 영상이 연결되지 않으면 차체 전진량·횡변위·방향 변화까지만 기록한다. 보드 수정과 추가 구동은 없었다.

## 12/20 · SENSOR-LINK-140 · 카펫 전진 400 CPS 실측과 저장 파일 이동 완료

[실측 비교](../../assets/logs/sensor_design/2026-12-20_sensor_link_140/README.md) · [그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_140/carpet140.pdf) · [주행 자료 48개](../../assets/logs/sensor_design/2026-12-20_drive_records/README.md)

- 139회차 STM32 새 빌드를 설치한 뒤 사용자가 카펫에서 5초씩 3회 진행했다. 모두 PASS·47회·2/2, 새 계산과 PWM 141쌍 일치, 최종 출력과 속도 0이다. 사용자 확인은 양쪽 정지·S0 잠금·S1 OFF다.
- 후반 3초 평균은 기존 6건 380.25 CPS에서 이번 3건 376.22 CPS로 바뀌었다. 평균 PWM은 90.75‰에서 92.86‰로 높아졌다. 세 묶음 모두 첫 주행이 가장 느렸다. 사용자가 확인한 12.1 V는 구동 후 측정값이다. 시험 순서가 다르고 주행 중 전압 기록이 없어 개선 여부는 미확정이다. 상한을 추가로 올릴 근거는 부족하다. 후속 비교 시 출발 위치와 전원 조건을 맞추고 설정 순서를 교차한다.
- 바탕화면 주행 파일 48개를 대조했다. 신규 3개는 140회차 폴더로 이동했다. 기존 45개는 회차별 원본을 유지하고 바탕화면 중복본만 휴지통에 보냈다. 보관 경로와 SHA-256은 [색인](../../assets/logs/sensor_design/2026-12-20_drive_records/index.csv)에 있다.

## 12/20 · SENSOR-LINK-139 · STM32 직진 PI 입력·빌드·다운로드 완료

[교체할 네 줄과 함수 설명](../../03_Firmware/tests/ground_pi_139/README.md) · [PC 결과](../../03_Firmware/tests/ground_pi_139/results.txt)

- 사용자가 직접 입력했다. 양쪽 전진 400 CPS 일반 PI에서 양의 누적 상한만 +12‰로 늘렸다. 하한 −10‰, 최종 PWM 100‰, 정지 조건과 ESP32는 유지한다. 최종 저장본은 안내와 일치한다.
- 임시 사본과 실제 저장본에서 138회차 후보와 PWM 799쌍이 일치했다. 사용자 다운로드 확인과 [빌드 근거](../../03_Firmware/tests/ground_pi_139/build.json)를 반영해 `ae86f0b4`로 커밋했다.
- 직접 입력용 수정 안내는 [프로젝트 지침](../../AGENTS.md)에 따라 **각 코드 바로 위**에 역할·연결·변경·교체 범위를 따로 쓴다. 한 곳만 교체할 때도 같다.

## 12/20 · SENSOR-LINK-138 · 카펫 400 CPS 후반 속도와 보정 여유

[실측과 PC 계산](../../assets/logs/sensor_design/2026-12-20_sensor_link_138/README.md) · [그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_138/carpet138.pdf)

- 완료 17건의 후반 3초 평균은 공중 398.81·대리석 397.40·카펫 380.25 CPS다. 카펫 6건 모두 목표 미달이다. 후반 좌우 360개 중 누적 보정 상한은 복원값 232개, 최종 출력 상한은 4개다.
- 기존 PWM 799쌍을 재현했다. 첫 비교 후보는 양쪽 400 CPS 전진 PI의 양의 누적 상한 +10‰ → +12‰다. 기존 기본 출력·Ki·PWM 10% 상한·정지 조건을 유지한다. PC에서만 비교했고 펌웨어 변경·보드 작업은 없었다. 실제 속도 개선과 목표 초과 폭은 미검증이다. 추가 시험 시 같은 전원 조건에서 후보와 기존 설정을 교차 비교한다.

## 12/20 · SENSOR-LINK-137 · 리팩토링 후 400 CPS 실측 완료

[원본 9건과 비교](../../assets/logs/sensor_design/2026-12-20_sensor_link_137/README.md) · [그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_137/speed137.pdf)

- 사용자가 두 보드 새 빌드 다운로드와 최종 양쪽 정지·S0 잠금·S1 OFF를 확인했다. 공중·대리석·카펫 각 3건 모두 5초 완료, 47회·2/2, PC 계산과 PWM 423쌍 일치다. 저장하지 않은 공중 수동 시험은 제외했다.
- 목표 400 CPS에서 장소별 평균은 393.7·390.8·372.4 CPS다. 카펫 누적 상한은 복원값 154/282, PWM 상한은 6/282였다. 이 조건의 리팩토링 비교는 끝냈다. 카펫 속도 보정 검토는 별도 작업이다.

## 12/20 · RF-2~6 · 두 보드 펌웨어 구조 개선 완료

[수정 위치와 제어 흐름](../../03_Firmware/tests/refactor_rf26/README.md) · [검사 결과](../../03_Firmware/tests/refactor_rf26/results.txt)

- ESP32 화면·요청 해석·제어권·시험 진행·응답 확인·표시를 분리했고, STM32 명령 처리와 오류 응답 시험을 분리했다. 속도 모드와 목표 표는 두 보드가 공유한다. 속도·시간·한도 설정 원본은 기존 `shared/ground_pi.def`다.
- RF-1 전체 검사 결과는 변경 직전과 단계별로 일치했다. 별도 비교에서 메시지 2,465건, 제어기·경로 목표 14,401건과 UART 16개 구성도 일치했다. 기존 실패 7건과 준비 오류 1건은 유지된다.
- 사용자가 두 보드 빌드를 완료했다. [산출물](../../03_Firmware/tests/refactor_rf26/build.json)에서 STM32 명령 처리·PI 함수와 ESP32 내장 화면 28,512바이트를 확인했다. 다운로드·실측은 미확인이다. 다음 단계는 사용자 다운로드 후 모터 전원 분리 상태에서 통신과 준비 잠금을 확인하는 것이다. 아래 RF-0/1은 분리 전 기록이다.

## 12/20 · RF-0 / RF-1 · 리팩토링 전 동작 기준 확보

[검사 안내와 기존 실패](../../03_Firmware/tests/refactor_rf01/README.md) · [통신과 정지 순서](../../03_Firmware/tests/refactor_rf01/CONTRACT.md) · [실행 결과](../../03_Firmware/tests/refactor_rf01/results.txt)

- 검토본 `b3eabf21`과 로컬 `148ac199` 및 저장 파일을 비교했다. 시험 화면 기준은 133의 28,512바이트다. 새 실패는 없으며 양쪽에 기존 실패 7건과 W5 검사 준비 오류 1건이 남는다. 제품 소스·빌드 설정·기존 테스트는 유지했다. MCU 빌드·실물 작업·커밋·푸시는 없었다.
- RF-2는 미착수다. 화면만 분리할 때 기존 133 PC 검사에서 인라인 PAGE를 찾는 부분과 상대 포함 경로를 점검하고 5개 본문과 전체 회귀 결과를 대조한다. 후속 모드 정리에서는 STM32의 `PI`와 ESP32의 `PI_GROUND` 표기를 구분한다.

## 12/20 · SENSOR-LINK-136 · 카펫 속도 유지와 PI 누적 보정 한도

[저장 자료 재계산](../../assets/logs/sensor_design/2026-12-20_sensor_link_136/README.md) · 공중·대리석·카펫 완료 8건에서 PWM 376쌍이 일치했다. 카펫의 누적 보정 상한은 복원값 139/282, 최종 PWM 상한은 1/282였다. 부하 증가와 기본 출력·누적 보정 여유 부족이 유력하다. 전원·기계 원인은 미확정이다. 별도 튜닝 시 목표 유지에 필요한 기본 출력을 우선 확인한다. 추가 구동·설정 변경은 없고 PCB 1호 검수와 Nav2 연동 계획을 유지한다.

## 12/20 · SENSOR-LINK-135 · 지면 400 CPS·5초 저장 자료 6건

[판독 결과와 원본](../../assets/logs/sensor_design/2026-12-20_sensor_link_135/README.md) · [속도 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_135/ground135.pdf)

- 화면 133의 대리석 2건·카펫 3건이 완료됐다. 대리석 3회차는 좌우 출력·속도 0 이후 released가 기록돼 중단 판정이다. 여섯 건 모두 47회·전환 2/2였고 PWM 282쌍이 재계산과 일치했다. 완료 건의 평균 절대 좌우 속도 차이는 대리석 35.3·카펫 58.0 CPS다.
- PC 저장 파일만 검사했다. 실제 경로·전원 종료는 미확인이다. 다음은 대리석 3회차의 해제와 종료 판정 순서 분석이다. 사용자는 이후 시험과 설명에서 5초를 기준으로 하고 이전의 짧은 시험 시간은 언급하지 않도록 요청했다.

## 12/20 · SENSOR-LINK-134 · 공중 PI 400 CPS·5초 3건

[측정 원본과 비교](../../assets/logs/sensor_design/2026-12-20_sensor_link_134/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-20_sensor_link_134/air134.pdf)

- 1533ad44의 133 화면에서 자동 2,100카운트로 세 건 모두 47회·2/2·종료 출력과 속도 0이었다. PWM 재계산 141쌍이 일치했고 10% 도달은 없었다. 첫 보정 후 1.6초 평균은 좌 382.3·우 386.7, 이후 3초는 좌 397.8·우 399.9 CPS였다.
- 사용자가 세 번 직접 구동했고 양쪽 정지·S0 잠금·S1 OFF를 확인했다. 20시 37분 37~38초 ESTOP_ACTIVE와 좌우 0을 5회 확인했다. 감지 시차는 미측정이고 자이로는 reset_tx_fail이었다. 다음 지면 구동 전에 모터 전원 분리 상태에서 S0 입력과 방호·5초 이동 여유를 대조한다. 다른 조합의 실물 검증은 별도다.

## 12/20 · SENSOR-LINK-133 · 직진 PI 조건 통합과 PC 검사

[설정 방법과 함수 연결](../../03_Firmware/tests/ground_pi_133/README.md) · [화면과 검증 기록](../../assets/logs/sensor_design/2026-12-20_sensor_link_133/README.md)

- 사용자 위임으로 STM32·ESP32와 PC 판독기를 수정했다. 300/400/500 CPS, 2/5초, 궤도별 누적 카운트 한도를 화면에서 선택한다. 2초는 최대 1,100, 5초는 목표 CPS × 5 + 100을 후보 상한으로 정했다. PWM 10% 및 기존 좌우 차이·속도·통신 중단 조건은 유지했다.
- PC 가상 장치 80건, Chrome 13건, 판독기 11건과 기존 파일 26건을 확인했다. 사용자가 두 보드의 빌드와 다운로드를 확인했다. 새 ELF와 BIN에서 설정 명령 형식을 확인했고 ESP32의 133 화면은 BIN과 일치했다. 130회차의 사용자 입력분을 포함했다. 공중 실측은 134회차에서 별도로 기록한다.

## 12/20 · SENSOR-LINK-132 · 대리석·카펫 전진 PI 400 CPS 각 3건

[저장 파일과 비교표](../../assets/logs/sensor_design/2026-12-20_sensor_link_132/README.md) · [속도 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_132/ground132.pdf)

- 화면 130의 여섯 건 모두 17회·2/2로 완료했다. 종료 보고는 양쪽 출력·속도 0이다. PC 재계산과 PWM 102쌍이 일치했다. 10% 도달은 두 바닥 모두 0회였다.
- 첫 보정 후 1.6초 평균은 대리석 좌 383.5·우 384.2, 카펫 좌 368.8·우 368.1 CPS다. 이전 500 CPS와 비교하면 카펫의 목표 대비 평균 절대 오차는 14.6%에서 11.4%로 줄었고, 같은 시점의 좌우 차이는 32.3에서 37.3 CPS로 늘었다.
- 다음은 카펫 오른쪽 출력과 다음 100 ms 속도를 저장 자료로 대조하는 일이다. 실제 이동 경로와 S0 잠금·S1 OFF는 파일에서 확인되지 않는다. 이후 구동 전 전원 구성과 비상정지 입력 대조가 남았다.

## 12/20 · SENSOR-LINK-131 · 공중 400 CPS 모니터링 3건

[원본과 판독 결과](../../assets/logs/sensor_design/2026-12-20_sensor_link_131/README.md) · [보정 51쌍](../../assets/logs/sensor_design/2026-12-20_sensor_link_131/corrections.csv)

- 130 화면에서 공중 400 CPS 세 건이 모두 17회·2/2로 완료됐다. 첫 보정 이후 1.6초 평균은 좌 389.4·우 383.1 CPS였다. PWM 51쌍이 PC 계산과 일치했고 10% 도달은 0회였다. 자이로는 reset_tx_fail이었다.
- 세 건 모두 종료 보고와 후속 조회 5건에서 출력·속도가 0이었다. 20:02:37에 USB 수신이 끝났다. 마지막 상태는 DISARMED로 S0 잠금·S1 OFF는 미확인이다. 이후 구동 전 전원 구성과 비상정지 입력 대조가 남아 있다. 이번에는 모니터링만 했고 실제 펌웨어 수정·빌드·다운로드는 수행하지 않았다.

## 12/20 · SENSOR-LINK-130 · 직진 PI 400 / 500 CPS 선택 안내서와 PC 판독기

[함수별 교체 코드](../../03_Firmware/tests/ground_pi_130/README.md) · [검사 기록과 한계](../../assets/logs/sensor_design/2026-12-20_sensor_link_130/README.md)

- 사용자 직접 입력용으로 STM32 두 파일 7곳과 ESP32 한 파일 15곳을 안내했다. 기존 500 CPS를 남기고 400 CPS를 추가하는 안이다. 출발 90‰·최대 100‰·2초는 유지한다. 400 CPS의 PI 기본값 79.098‰는 보간값이다.
- 마크다운 코드로 PC에서 기존 500 경로 62건, 400 경로 22건, 잘못된 입력 7건과 Chrome 22건을 확인했다. 판독기 검사 8건과 과거 파일 17건도 통과했다.
- 다음은 사용자가 입력한 세 파일 대조다. 실제 소스 반영과 두 보드 빌드·다운로드·실측은 미확인이다. 구동 전 S0 잠금 신호 대조는 남아 있다.

## 12/20 · SENSOR-LINK-129 · 전진 PI의 10% 출력 제한과 다음 속도 분석

[판독 근거와 다음 비교안](../../assets/logs/sensor_design/2026-12-20_sensor_link_129/README.md) · [출력과 다음 속도](../../assets/logs/sensor_design/2026-12-20_sensor_link_129/response.pdf) · [ROOM-02 목표 재계산](../../assets/logs/sensor_design/2026-12-20_sensor_link_129/room02.csv)

- 사용자가 128회차 종료를 확인했다. 마지막 구성은 JP5 E5V·XL4015 #1 두 2핀·USB 분리다. 종료 시 S0 잠금 신호가 잡혔다. 다음 실물 구동 전에 모터 전원 미인가 상태에서 S0 잠금과 ESTOP_ACTIVE를 먼저 대조한다.
- 127·128회차 공중·대리석·카펫 각 3건의 PWM 306개를 재계산했다. 반올림한 값이 10%를 넘어 제한된 횟수는 각 102개 중 5·17·51개다. 카펫에서 제한 직후 100 ms 속도를 확인할 수 있는 48개 중 46개가 500 CPS 미만이었다.
- 다음 비교안은 상한 10%·2초를 유지한 직진 400 CPS다. 목표별 기본 PWM과 양쪽 보드의 구분 방법을 먼저 설계한다. ROOM-02 전체에 400 상한을 적용하면 172개 중 10개 명령에서 230 CPS 미만이 필요하다. 펌웨어와 Nav2 설정은 변경하지 않았다.

## 12/20 · SENSOR-LINK-128 · 대리석·카펫 6건 완료와 S0 관측 범위

[실측과 보드 상태](../../assets/logs/sensor_design/2026-12-20_sensor_link_128/README.md) · [바닥별 비교 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_128/ground128.pdf) · [좌우 보정 102쌍](../../assets/logs/sensor_design/2026-12-20_sensor_link_128/corrections.csv)

- 사용자 확인 구성은 JP5 E5V·XL4015 #1 두 2핀·USB 분리다. 125 화면과 빌드가 일치했다. 같은 기동에서 사용자가 진행한 대리석 3건과 카펫 3건 모두 17회·2/2·PASS였고 좌우 PWM 102쌍이 PC 재계산과 일치했다.
- 목표 500 CPS, 2초 전진 중 첫 보정 이후 1.6초 평균은 대리석 좌 467.5·우 460.0, 카펫 좌 424.6·우 431.0 CPS였다. 10% 상한 도달률은 각각 28.4%·54.9%였다. 이전 출력 불일치가 재현되지 않았다. 과거 중단 원인과 실제 정지 거리는 미확정이다.
- 구동 전 S0 잠금은 확인되지 않았다. 종료 때 19:17:42부터 ESTOP_ACTIVE·좌우 출력과 속도 0을 10회 확인한 뒤 Wi-Fi 응답이 끊겼다. 이후 사용자가 정상 종료를 확인했다. 다음 구동 전 모터 전원 미인가 상태에서 물리 S0 잠금과 보드 신호를 먼저 대조한다.

## 12/20 · SENSOR-LINK-127 · 125 설치판 공중 직진 PI와 정지 확인

[실측과 판독 근거](../../assets/logs/sensor_design/2026-12-20_sensor_link_127/README.md) · [속도와 출력 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_127/air127.pdf) · [보정 51행](../../assets/logs/sensor_design/2026-12-20_sensor_link_127/corrections.csv)

- `00150ff6`의 125 화면으로 공중에서 양쪽 500 CPS, 출발 9%, 상한 10%, 최대 2초 직진을 확인했다. 사용자는 직접 네 번 모두 완료했다고 보고했다. 첫 회는 USB 기록만 있고 저장한 2~4회차는 각각 17회 보고·2/2·PASS였다.
- 세 기록의 보정 구간 평균은 좌 482.1·우 479.2 CPS였다. 좌우 PWM 51쌍이 PC 재계산과 일치했다. 이번 실측에서 출력 오류는 관측되지 않았다. 1,999 → 2,000 ms 경계의 처리 경로와 대리석 중단 원인은 실물에서 특정하지 못했다.
- 양쪽 정지·S0 잠금·S1 OFF를 사용자가 확인했고 재잠금 후 5건 모두 ESTOP_ACTIVE·양쪽 PWM과 속도 0이었다. 마지막 구성은 JP5 U5V·보드용 2핀 분리·두 보드 USB 전원이다. 기록기를 종료했다.
- 당시 다음 계획이던 배터리 전환과 지면 실측의 결과는 위 128회차에 기록했다.

## 12/20 · SENSOR-LINK-126 · 두 보드 다운로드와 125 화면 준비 잠금 확인

[설치 확인과 상태 원본](../../assets/logs/sensor_design/2026-12-20_sensor_link_126/README.md) · 시험 대상 `00150ff6`

- 사용자 두 보드 다운로드 완료 보고 후 ESP32의 125 화면 26,449바이트가 빌드와 일치했다. 5건 모두 READY·ESTOP_ACTIVE·양쪽 PWM과 속도 0, 누락·오류 0, 엔코더 유효, 자이로 갱신이었다. STM32 전체 플래시 대조는 하지 않았다.
- 사용자 확인은 S0 잠금·S1 OFF·S2 미조작·JP5 U5V·보드용 2핀 둘 다 분리·LiPo 및 셀 알람 분리·두 보드 USB 전원·양쪽 정지다. 125 화면 ‘공중 확인’에서 양쪽 500 CPS·2초·실제 0/0·준비 잠금을 확인했다.
- 126회차는 비상정지 상태에서 준비 잠금까지만 확인했다. 공중 구동 결과는 위 127회차에 기록했다.

## 12/20 · SENSOR-LINK-125 · 2초 종료와 출력 오류 구분 · 두 보드 빌드 확인

[함수별 교체 코드](../../03_Firmware/tests/ground_output_125/README.md) · [PC 검사 결과](../../assets/logs/sensor_design/2026-12-20_sensor_link_125/README.md)

- 1,999 → 2,000 ms의 정상 경계에서 구동을 끄고 기존 정지 절차로 넘기도록 설계했다. 실제 출력 오류에는 검사 번호, 경과 시간, 요청·직전 적용 PWM을 남긴다. PC 49+13건과 오프라인 Chrome 14건이 예상대로였다. 대리석에서 발생한 개별 중단 원인은 미확정이다.
- 125회차 빌드 당시에는 JP5 E5V·#1 두 2핀 연결·USB 분리 상태였다. 사용자가 입력한 STM32 5곳과 ESP32 8곳은 안내서와 일치한다. 저장본 PC·Chrome 76건과 좌우 PI 비교 10건이 통과했다. 사용자가 두 프로젝트를 빌드했다. [빌드 산출물](../../assets/logs/sensor_design/2026-12-20_sensor_link_125/build.json)에서 STM32의 정지·오류 처리와 ESP32의 125 화면 26,449바이트를 확인했다.
- 사용자 직접 입력용 펌웨어 안내서는 각 교체 코드 바로 위에 **역할·연결·변경·교체 범위**를 따로 적는다. 함수명과 앞뒤 호출 관계, 해당 구간의 변경 이유, 포함할 줄과 남길 줄을 구분한다.
- 함수·자료형·상수 등은 역할에 맞게 명명하고 작업 회차를 붙이지 않는다. 자료형의 비트 수·하드웨어·물리량·통신과 저장 형식의 버전은 유지한다. [이름 대조표](../../03_Firmware/tests/ground_output_125/identifier_changes.tsv)

## 12/20 · SENSOR-LINK-124 · 카펫 직진 PI 3건과 대리석 비교

[실측과 비교](../../assets/logs/sensor_design/2026-12-20_sensor_link_124/README.md) · [카펫 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_124/carpet124.pdf)

- 수정 전 119 펌웨어·배터리 단독·양쪽 500 CPS·최대 2초. 카펫 세션 2·3·5 모두 PASS 2/2, 각 17회, 대리석 포함 저장된 102쌍의 PWM이 PC 계산과 일치했다. 저장 공백의 결과와 전체 성공률은 추정하지 않는다.
- 대리석에서 카펫으로 바뀌며 보정 구간의 평균이 좌/우 475.2/468.5 → 439.0/435.6 CPS, 좌우 속도 차이의 절댓값 평균은 25.8 → 70.0 CPS, 10% 도달률은 19.6 → 51.0%였다. 실제 차체 직진 오차와 정지 시간은 미측정이다.
- 마지막 조회 5건 DISARMED·좌우 출력과 속도 0. 이후 사용자가 양쪽 정지·S0 잠금·S1 OFF를 확인했다. JP5 E5V·#1 보드용 2핀 연결·USB 분리 구성이다. 다음은 2초 경계 처리와 출력 오류 기록을 보완하는 작업이다. 500 CPS·10%·2초 제한을 유지한다.

## 12/20 · SENSOR-LINK-123 · 대리석 직진 PI 저장 3건과 별도 중단 보고

[실측과 누락 범위](../../assets/logs/sensor_design/2026-12-20_sensor_link_123/README.md) · [속도·출력 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_123/marble123.pdf)

- 119 빌드 `2ca83f8b`·배터리 단독·양쪽 500 CPS·최대 2초. 세션 4·9·11은 PASS 2/2, 각 17회 보정, PC 계산과 51쌍 일치. 각 1.6초 평균을 합치면 좌 475.2·우 468.5 CPS, 10% 도달은 20/102개였다.
- 사용자가 나머지 시도에서 서로 다른 시점에 출력 관련 오류가 났다고 보고했다. 실패 파일은 없고 전체 성공률·원인·차체 직진 오차와 정지 시간은 미확인이다. 사용자가 S0 잠금·S1 OFF를 확인했다. 마지막 5건 모두 비상정지·좌우 출력과 속도 0이었다. JP5 E5V·#1 두 2핀 유지, USB 분리 상태다.
- [PC 검사 8건](../../assets/logs/sensor_design/2026-12-20_sensor_link_123/output/README.md)에서 양쪽 500 CPS가 같아도 제어 판단 사이에 1,999→2,000 ms로 넘어가면 ‘출력 불일치’로 중단됐다. 모의 PWM 설정 오류도 같은 문구다. 실물 실패 시점은 제각각이어서 각 원인은 미확인이다.
- 다음은 중단 지점·시각·요청 및 적용 PWM을 구분해 보존하는 설계다. 두 보드 소스와 정지 조건은 그대로다. 카펫과 추가 구동은 보류한다.

## 12/20 · SENSOR-LINK-122 · 배터리 단독 기동과 구동 준비 잠금 확인

[전원과 조회 근거](../../assets/logs/sensor_design/2026-12-20_sensor_link_122/README.md) · [판독 결과](../../assets/logs/sensor_design/2026-12-20_sensor_link_122/summary.json)

- 무전원과 0 V 확인 후 두 보드 USB를 분리한 조건에서 JP5 E5V·JP1 개방·JP6 장착, XL4015 #1의 보드용 2핀 두 개 연결로 전환했다. 배터리 단독 기동 후 119 화면이 일치했고 두 묶음 10건 모두 READY·ESTOP_ACTIVE·좌우 출력과 속도 0, 누락과 오류 0이었다.
- 사용자 화면은 상태 대기·실제 0/0·준비 잠금. 모터 구동 없이 S0 잠금·S1 OFF, 평소대로 배터리와 셀 알람 분리·두 보드 소등·양쪽 정지로 마쳤다. JP5 E5V와 두 2핀을 유지하고 USB는 연결하지 않는다.
- 다음 123회차는 대리석에서 첫 직진 PI 전진을 검토한다. 사용자는 장소 문제 없음을 보고했다. 차체 외곽 여유와 이탈 방호·경로 밖 S0 접근을 구체적으로 확인한다. 500 CPS·최대 2초를 유지하며 지면 구동과 정지 성능은 아직 미확인이다.

## 12/20 · SENSOR-LINK-121 · 공중 직진 PI 2초와 PC 기록 저장 확인

[실측 근거](../../assets/logs/sensor_design/2026-12-20_sensor_link_121/README.md) · [두 시험의 속도와 출력 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_121/air121.pdf)

- 양쪽 500 CPS 공중 전진 첫 회 중단, 이후 두 번 PASS·2/2. 각 17개씩 PC에 저장했고 측정 속도로 다시 계산한 PWM 34쌍이 일치했다. 보정 1.6초 평균은 좌/우 481.88/482.50, 478.75/481.25 CPS였다.
- 첫 시도는 USB 좌 +68·우 +83, 중단 사유 미확인. 누적 오류가 2회차 전에 0에서 1로 늘었다. 자이로가 다시 갱신됐다. 사용자가 양쪽 정지·S0 잠금·S1 OFF를 확인했고 이후 5회 모두 ESTOP_ACTIVE·양쪽 출력과 속도 0이었다.
- 다음 122회차는 배터리 단독 전원 구성을 대조한 뒤 무구동 연결과 잠금을 확인한다. 지면 구동 전 대리석·카펫의 여유·방호와 S0 접근 확인이 남았다.

## 12/20 · SENSOR-LINK-120 · 직진 PI 다운로드와 준비 잠금 확인

[전후 상태와 실제 화면](../../assets/logs/sensor_design/2026-12-20_sensor_link_120/README.md) · [119회차 빌드](../../assets/logs/sensor_design/2026-12-20_sensor_link_119/build.json)

- 사용자가 119회차 두 보드 다운로드를 완료했다. ESP32 화면 25,968바이트가 빌드와 일치했고 새 기동 5건 모두 READY·ESTOP_ACTIVE·좌우 출력과 속도 0이었다. 직전 114 기동의 초기 통신은 FAILED였다. 새 기동 직후 자이로 값은 비어 있었다.
- 119 화면에서 공중 확인·양쪽 500 CPS·2초, 실제 0/0, 준비 잠금과 실제 정지를 확인했다. 모터 구동은 없었다.
- 다음 121회차는 공중 고정 상태에서 최대 2초 전진과 조종 탭 기록 저장 확인이다. 기존 전원 상태를 먼저 대조한다. 단독 전원 무구동 연결과 두 노면의 공간·방호 확인은 이후 단계다.

## 12/20 · SENSOR-LINK-119 · 2초 직진 PI 구현과 두 보드 빌드 확인

[함수별 설명과 교체 코드](../../03_Firmware/tests/ground_pi_119/README.md) · [PC 검사 근거](../../assets/logs/sensor_design/2026-12-20_sensor_link_119/README.md) · [PC 판독기](../../05_ROS2_Integration/bench/nav2_first_goal/ground119.py)

- 사용자 직접 입력용 네 파일의 Markdown을 마련했다. 양쪽 전진 500 CPS, 90‰ 출발·100‰ 상한·2초이며, 출발 기준 이동량·좌우 차이·과속을 감시한다. 대리석과 카펫은 같은 제어 조건을 쓴다. 같은 탭이 보정 기록을 메모리에 보관한다.
- PC에서 두 보드 모형 51건·격리 Chrome 10건·판독기 6개 검사가 예상과 일치했다. 이전 버전과 혼용하면 출력하지 않았다. 종료 상태가 없으면 17건을 받아도 완료로 판정하지 않았다.
- 사용자 입력 후 요청받은 오류를 수정하고 저장본 네 파일과 [빌드 산출물](../../assets/logs/sensor_design/2026-12-20_sensor_link_119/build.json)을 대조했다. 119 화면은 25,968바이트다. 다음은 120회차 모터 전원 분리 상태의 다운로드와 잠금 확인이다. 공중 동작·단독 전원 무구동 확인·현장 여유와 방호 확인은 이후 단계다.

## 12/20 · SENSOR-LINK-118 · 대리석·카펫 지면 PI 시험 조건과 무선 기록 설계

[전원·펌웨어 설계와 PC 확인 범위](../../assets/logs/sensor_design/2026-12-20_sensor_link_118/README.md) · [노면 비교표](../../assets/logs/sensor_design/2026-12-20_sensor_link_118/surfaces.csv)

- 사용자 확인은 기존 USB 구성 유지와 대리석·카펫 두 바닥이다. 동일한 좌우 500 CPS, 출발 9%·상한 10%·최대 2초로 각 한 회차를 제안했다. 촬영은 생략하고 실제 정지는 직접 확인한다. 두 구간의 여유·방호·S0 접근은 미확인이다.
- 배터리 단독은 S1 OFF 시 ESP32도 꺼진다. 종료 전에 같은 조종 탭으로 보정 두 행씩 보내는 안을 검토했다. PC 예시는 481바이트였고 중간 한 건 누락 16가지 경우를 복원했다. 실제 전송은 미검증이다.
- 다음은 양쪽 직진 전용 모드와 PC 수신 기록의 교체 코드 및 검사 준비다. 설치된 114회차는 공중 전용이다. 배선·전원·두 보드 소스는 변경하지 않았고 실물 구동과 Nav2 전송은 없었다.

## 12/20 · SENSOR-LINK-117 · 지면 PI 직진과 정지 시험 설계

[시험안과 근거](../../assets/logs/sensor_design/2026-12-20_sensor_link_117/README.md) · [기록 양식](../../assets/logs/sensor_design/2026-12-20_sensor_link_117/record.csv)

- 출발 9%·상한 10%에서 양쪽 500 CPS로 최대 2초를 제안했다. 한쪽 1,100카운트, 좌우 차이 100카운트, 한쪽 1,000 CPS 중 하나라도 도달하면 양쪽을 함께 끊는 조건이다.
- 102회차 공중 첫 2초의 궤도 환산량은 좌 85.8·우 79.7 mm였다. 과거 지면 직진 출력은 14.4%·15%였다. 이번 출력의 지면 출발과 실제 정지 거리는 미확인이다.
- 과거 기록과 중단 조건 PC 검사 8건 통과. 펌웨어 수정·다운로드·실물 구동은 없었다. 설치된 114회차는 공중 전용이다.
- 사용자 결정에 따라 첫 지면 PI 시험은 촬영을 생략한다. 엔코더와 PWM으로 좌우 출발·500 CPS 추종을 보고 종료 시 좌우 출력·속도 0과 차체의 실제 정지를 직접 확인한다. 영상 동기화와 차체의 정지 시간·거리 측정은 후속 시험으로 미룬다.
- 다음은 배터리 단독 전원 구성과 현 배선, 평지 여유·방호를 확인한 뒤 지면 전용 모드의 변경 범위를 정하는 작업이다. 실물 Nav2 전송은 계속 차단한다.

## 12/20 · SENSOR-LINK-116 · ROOM-02 가변 목표 PI 공중 전진 1회 완료

[결과와 원본](../../assets/logs/sensor_design/2026-12-20_sensor_link_116/README.md) · [실측 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_116/tracking.pdf)

- 114회차 빌드 `bc5ad20d`, 사용자 화면 완료·정지 확인 2/2. 보정 47개 모두 기준 목표와 PWM 계산이 일치했다. 경로 21개 유효 구간에서 평균 절대 오차는 좌 20.8·우 23.5 CPS였다.
- 목표 전환 후 첫 100 ms 구간에서 좌 530·우 440 CPS로 왼쪽이 빨라졌다. 오른쪽 230 요청 뒤 100 ms 평균은 260 CPS였다. 이 구간만으로 정속 유지 여부를 판단할 수 없다.
- 결과 화면의 실시간 값은 ‘—’였다. 별도 조회에서 정지와 재잠금을 확인했다. 사용자는 양쪽 정지·S0 잠금·S1 OFF·이상 없음을 확인했다. USB 기록기는 종료했다.
- 다음은 접지 저속 전진과 정지 시험 조건 설계다. 공중 전용 모드를 지면에서 사용하지 않는다. 실물 Nav2 전송과 도착은 미검증이다.

## 12/20 · SENSOR-LINK-115 · ROOM-02 다운로드와 준비 잠금 확인

사용자가 114회차 `bc5ad20d`로 두 보드를 업데이트했다. [115회차](../../assets/logs/sensor_design/2026-12-20_sensor_link_115/README.md)에서 USB만으로 새 화면과 준비 잠금을 확인했다. 다음은 공중에서 5초 전진 후 정지 판정을 확인하고 결과 화면을 유지한 채 CSV를 확보하는 단계다.

## 12/20 · SENSOR-LINK-114 · 가변 목표 PI 저장본 검사와 두 보드 빌드 완료

[수정 위치와 코드](../../03_Firmware/tests/room02_pi_114/README.md) · [PC 확인 결과](../../assets/logs/sensor_design/2026-12-20_sensor_link_114/README.md)

기준은 107회차 네 파일이다. 사용자가 직접 입력한다. 앞으로 펌웨어 입력 안내는 기존 Markdown 형식으로 수정 위치와 교체 코드만 제공한다. 교체 코드 PC 검사 104건과 화면 12건 통과. 시작 명령이 75 ms 지연된 모의 조건에서는 출력 전 rx_start 중단이 재현됐다. 정지 조건은 그대로다. 230 미선택과 시험 실패를 구분한다.

사용자 입력본 27개 블록을 대조했다. speed_controller.c의 마지막 줄바꿈 하나만 달랐다. 입력본 그대로 PC 104건과 브라우저 12건을 통과했다. 사용자가 두 프로젝트의 빌드 성공을 확인했다. [114회차 빌드](../../assets/logs/sensor_design/2026-12-20_sensor_link_114/build.json)의 STM32 ELF와 ESP32 BIN에서 동일한 목표 30쌍을 확인했다. 다음은 115회차 다운로드와 모터 전원 분리 상태의 메뉴·잠금 확인이다.

## 12/20 · SENSOR-LINK-113 · 좌우 가변 목표 PI 공중 시험 설계

[시간표와 판정 기준](../../assets/logs/sensor_design/2026-12-20_sensor_link_113/README.md) · [그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_113/profile.pdf) · [다양한 목표 지점 선정 기준](../../05_ROS2_Integration/bench/nav2_first_goal/goal_selection.md)

5초 중 처음 2.597초는 준비다. 마지막 2.403초는 89회차 Gazebo 주행의 변환 명령 143~172번에서 엔코더 시각에 맞는 최신 한 쌍을 고른다. PC 검사 32건 통과. 기준 예시 24쌍, 온전한 비교 구간 23개다. 230 CPS 선택 여부와 시험 완료를 분리한다.

다음은 STM32의 전진 전용 시간표와 좌우 목표 계산, ESP32의 목표·시각 대조와 정지 후 기록 확인 구현이다. 설치판은 107회차 그대로이며 새 실측은 없다. 목표 지점은 지도·실내 조건과 모의 주행 명령으로 선정하고 동작·반복 횟수·허용 오차를 실행 전에 정한다. 한 경로에서 빠진 왼쪽 저속·제자리 회전·후진 등은 별도 검증 대상이다.

## 12/20 · SENSOR-LINK-112 · ROOM-02 연속 명령 비교

[결과와 재현](../../assets/logs/sensor_design/2026-12-20_sensor_link_112/README.md) · [그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_112/timing.pdf)

경로에서 오른쪽은 243 → 230 → 249 CPS로 바뀌었다. 80 ms는 230의 유지 시간이다. 100 ms마다 양쪽 목표를 각각 ±15 CPS로 제한한다고 가정하면 최신 목표를 쓰는 경우보다 좌우 목표의 역전이 200~300 ms 더 늦어진다. 실물 응답은 미측정이다. 이 결과를 위 113회차 시간표에 반영했다.

## 12/20 · SENSOR-LINK-106~111 · 오른쪽 목표 280·230 CPS 공중 전진 확인

[진행 기록](../progress/2026-12-20_progress.md) · [6회 비교 그래프](../../assets/logs/sensor_design/2026-12-20_sensor_link_111/speed111.pdf) · [실측과 한계](../../assets/logs/sensor_design/2026-12-20_sensor_link_111/README.md)

현재 두 보드는 107회차 `ac29b823`다. 109회차에서 280에 도달하기 전 화면 수신 지연으로 한 번 중단됐다. 이후 같은 펌웨어로 280과 230을 각각 세 번 완료했다. 왼쪽 목표는 500으로 유지했다. 감속 후 평균은 각각 좌 500.6·우 276.1, 좌 499.5·우 221.7 CPS다. 종료 후 비상정지와 좌우 출력·속도 0 확인, 기록기 종료. 지연 원인과 접지 주행은 미확인이다.

사용자가 111회차 종료 후 S1 OFF를 확인했다. 12/18에 작성한 아래 일정은 당시 계획이다.

## 12/18 마감 · 12/21 재개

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

사용자가 새 STM32 Run·다운로드 검증을 완료했다. 같은 빌드에서 P → PI → OFF 순으로 공중 전진 5초씩 1회 측정했고 이번에는 `rx_update`가 재현되지 않았다. 중간 4초 좌우 평균은 OFF 343.5/264.25, P 329.25/286.5, PI 319.5/312.25 CPS였다. 목표 속도 평균 절대 오차는 OFF 42.875, P 27.875, PI 24.875 CPS였다. OFF의 USB 한 줄이 빠져 세 조건 모두 같은 구간만 0.2초씩 묶었다.

사용자가 양쪽 정지·S0 잠금·S1 OFF·이상 없음을 확인했다. 재잠금 후 5회 모두 비상정지·양쪽 출력과 속도 0이었다. USB 기록기를 종료했다. PI가 다음 검증 후보이며 IMU `reset_tx_fail`은 별도 확인이 필요하다. 후진·접지 주행·Nav2 목표 도달 성능은 이번 비교 범위 밖이다.

## 12/17 · SENSOR-LINK-87 · OFF·P·PI 보정과 유지 명령 수신 분리, STM32 저장본 PC 2,220건 통과 · 빌드 성공

[결과와 검증 범위](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/README.md) · [STM32 변경 위치 7곳](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/blocks.md) · [86회차 재생](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/installed/replay86_at87.csv) · [반복 수신](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/installed/repeated87.csv)

86회차의 39/47회 중단을 재현한 PC 조건에서, 다음 유지 명령과 일치하는 조각이 들어오면 계산한 PWM과 PI 누적값을 한 개만 보관한다. 5 ms 이내에 전체 명령이 검증되면 한 번 적용하고 취소·오류·기한 초과 시 버린다. 같은 모의 입력에서 P 320 CPS는 47/47회·2/2로 끝났다. 실제 마지막 바이트의 내용은 미확정이다.

[PC 검사기](../../03_Firmware/tests/speed_guard_77/check87.py) 2,220건이 기대 결과와 일치했다. 양방향 세 목표·세 모드에서 90건 중 보류 828회가 있었고, 수신 시점만 바꿨을 때 47개 보정 보고가 모두 일치했다. 사용자가 저장한 STM32 일곱 구간이 검증안과 일치했다. `check87.py --installed` 결과표 14개도 모두 일치했다. 사용자가 [CubeIDE 빌드](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/installed/cube-build.log)와 STM32 Run을 완료했다. 오류·경고 0건이며 [실행 파일](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/installed/calls.txt)에 새 수신 처리 함수가 들어갔다. 88회차에 실물 확인을 마쳤다.

## 12/17 · SENSOR-LINK-86 · P 320 CPS 39회 뒤 중단, 수신 순서 PC 재현

[실물 결과와 PC 비교](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/README.md) · [USB](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/forward_usb.txt) · [화면](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/browser.txt) · [재현 6건](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/replay86.csv)

사용자가 85회차 STM32 Run을 완료했다. 양쪽 전진 P 320 CPS는 39/47회, 1/2에서 `rx_update`로 중단했다. USB는 `why=queued,len=47,queued=1,age_ms=0,held=0,waiting=0`을 기록했다. 사용자 확인으로 양쪽 정지·S0 잠금·S1 OFF, 재잠금 뒤 5회 모두 비상정지·출력과 속도 0이다. 자이로는 `reset_tx_fail`이었다.

PC에서 유지 명령 마지막 두 바이트가 첫 판단과 재확인 직전에 하나씩 도착하면 같은 진단이 나왔다. 두 바이트가 함께 대기하면 47회 완료했다. 실물 바이트 내용·도착 순서·남은 처리 한도는 미확정이다. 다음은 취소·정지와 기존 기한을 유지하면서 수신 중 새 PWM을 보류하는 방안을 PC에서 검토한다. 86회차에 펌웨어 추가 변경·실물 반복·PI 시험은 하지 않았다.

## 12/17 · SENSOR-LINK-85 · STM32 수신 재확인 저장본 PC 2,039건 통과 · 빌드 성공

[수정 위치와 이유](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/README.md) · [세 구간 전체](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/blocks.md) · [저장본 재현 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/installed/replay84_at85.csv) · [도착 위치별 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/installed/cuts85.csv)

84회차 실물 전진 P 320 CPS는 15/47회에서 중단했다. 85회차 저장본은 출력을 바꾸기 전 대기 중인 바이트를 기존 수신 절차로 한 번 더 읽고 판단한다. 총 64바이트 한도와 5 ms 기한, 기존 취소 및 정지 조건을 유지했다.

PC에서 41바이트 뒤에 정상 유지 명령의 한 바이트가 대기한 경우 P·PI 모두 47회, 2/2를 확인했다. 취소·비상정지·오류를 넣으면 해당 모의 시각에 PWM이 0이 됐다. 예상 중단을 포함해 기존 1,899건과 추가 140건이 일치했다. 안내서의 두 입력 방식은 검증 코드와 일치했다. 실물 바이트 내용과 해결 여부는 미확정이다.

사용자가 STM32 `uart_mvp_protocol.c` 2066행의 함수명을 `process_rx85`로 바로잡았다. 검증안과 빈 줄 하나만 다르다. `check85.py --installed`로 저장본을 검사해 결과표 15개가 검증안과 일치했다. 20시 06분 13초 [STM32 빌드](../../assets/logs/sensor_design/2026-12-17_sensor_link_85/installed/cube-build.log)는 오류·경고 0건이다. ELF에서 두 함수의 호출을 확인했다. 다음은 다운로드 확인과 공중 전진 P 320 CPS 검증이다. 마지막 사용자 확인은 양쪽 정지·S0 잠금·S1 OFF다.

## 12/17 · SENSOR-LINK-84 · P 320 CPS에서 수신 대기 1바이트로 중단

[실물 기록과 해석](../../assets/logs/sensor_design/2026-12-17_sensor_link_84/README.md) · [USB 원본](../../assets/logs/sensor_design/2026-12-17_sensor_link_84/forward_usb.txt) · [PC 대조](../../assets/logs/sensor_design/2026-12-17_sensor_link_84/replay84.csv)

사용자가 STM32 83회차 빌드와 Run을 마쳤다. 전진 P 320 CPS는 15/47회 뒤 중단했다. 진단은 `why=queued,len=41,queued=1,age_ms=0,held=0,waiting=0`이었다. 화면과 USB 모두 340 / 310 CPS를 기록했다. 사용자 확인으로 양쪽 정지·S0 잠금·S1 OFF. IMU는 `reset_tx_fail`이었다.

PC에서는 41바이트를 읽고 1바이트가 대기할 때 같은 중단을 재현했다. 42바이트까지 읽은 비교 조건은 모의 47회 완료했다. 실제 바이트 내용은 알 수 없다. 다음은 수신 대기 시 새 출력을 적용하지 않고 기존 수신 절차로 다시 확인하는 방안을 PC에서 검토하는 일이다. 실물 해결과 PI는 보류했다.

## 12/17 · SENSOR-LINK-83 · STM32 수신 중단 진단 저장본 PC 검증 완료

[STM32 입력 위치 세 곳과 코드](../../assets/logs/sensor_design/2026-12-17_sensor_link_83/README.md) · [USB 진단 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_83/installed/usb83.csv)

`rx_update` 당시 읽은 길이·수신 대기량·보고 횟수·보류 상태와 사유를 저장하고 PWM 해제 후 USB로 한 줄 보낸다. PC에서 첫 글자만 읽은 `short`와 수신 대기 중인 `queued`가 구분됐다. 81회차 1,899건과 82회차 20건의 기존 결과가 유지됐고 USB 진단 50건과 진단 비활성 2건을 확인했다. 검사 항목 일부는 겹친다.

실물에서 43회·13회 후 중단된 원인은 미확정이다. 세 파일 저장 후 PC 검사 결과표 14개가 모두 검증안과 일치했다. 이후 빌드·다운로드와 실측은 84회차에 기록했다. ESP32·제어 계수·정지 조건은 유지한다.

## 12/17 · SENSOR-LINK-82 · P 320 CPS 재시험 두 번 모두 중단

[실측 및 판정 근거](../../assets/logs/sensor_design/2026-12-17_sensor_link_82/README.md) · [화면](../../assets/logs/sensor_design/2026-12-17_sensor_link_82/browser.txt) · [모의시험 20건](../../assets/logs/sensor_design/2026-12-17_sensor_link_82/replay82.csv)

사용자가 81회차 STM32를 빌드하고 Run으로 올렸다. 공중 전진 P 320 CPS는 43/47회, 다시 Run 후 13/47회에서 모두 `rx_update`로 중단했다. 양쪽 정지·S0 잠금·S1 OFF 확인. PI는 보류했다.

PC에서는 유지 명령 첫 글자만 읽은 경우와 11글자를 읽고 한 글자가 대기 중인 경우에 같은 횟수로 멈췄다. 실물 원인은 미확정이다. 다음은 중단 순간 수신 길이·대기 바이트 수·보류 여부·경과 시간·판정 사유를 기록하는 STM32 진단을 PC에서 확인하는 일이다.

## 12/17 · SENSOR-LINK-81 · 수신 중 보정 한 번 보류하는 STM32 변경안

[입력 위치 두 곳과 코드](../../assets/logs/sensor_design/2026-12-17_sensor_link_81/README.md) · [PC 재현 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_81/replay81.csv) · [중단 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_81/faults81.csv)

공중 P·PI 구동 중 다음 유지 명령의 앞부분과 일치할 때만 한 차례 PWM과 적분값을 유지한다. 주기별 속도와 실제 출력은 계속 보고한다. 보정 표본 후 5 ms를 넘기거나 연속으로 보류가 필요하면 중단한다. 기존 P에서 중단된 8개 PC 조건이 모두 47회 완료했다. 기존 검사 1,781건과 새 검사 118건이 예상과 일치했다. 비상정지 주입 2건은 모의 PWM 0·화면 정지 미확인이었다.

사용자가 STM32 `uart_mvp_protocol.c`의 두 곳을 수정했다. 검증안과 차이는 함수 사이의 빈 줄 하나이며 [저장본 PC 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_81/installed/) 1,899건이 모두 기존 결과와 일치했다. ESP32는 그대로다. 이후 빌드와 실측은 위 82회차에 기록했다.

## 12/17 · SENSOR-LINK-80 · 전진 320 CPS에서 P 중단 재현

[실측 그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_80/forward_80_ko.pdf) · [중단 근거와 PC 재현](../../assets/logs/sensor_design/2026-12-17_sensor_link_80/README.md)

사용자가 79회차 ESP32 변경을 적용하고 빌드·플래시했다. 공중 전진 9% 출발 후 OFF는 5초·47회 완료했고 중간 4초 평균은 좌 321·우 244 CPS였다. P는 보고 15회 뒤 `rx_update`로 중단됐다. PI는 보류했다. 사용자 종료 확인 후 서로 다른 STM32 시각 31건에서 비상정지·좌우 출력과 속도 0을 확인했다.

기존 PC 1,781건은 예상과 일치했다. 실측 속도 변화를 넣은 추가 비교를 포함해 26건을 검사했다. ESP32가 상태를 늦게 처리하면 40 ms 조건을 만족해도 다음 출력 변경과 명령 수신이 겹칠 수 있었다. 실물에서 남았던 명령은 미확인이다. 다음은 정지 조건을 유지하며 STM32 수신 상태와 ESP32 유지 명령 송신 시각을 대조할 기록을 준비하는 일이다.

## 12/17 · SENSOR-LINK-79 · ESP32 유지 명령 시점 조정안

[두 줄 추가 위치와 결과](../../assets/logs/sensor_design/2026-12-17_sensor_link_79/README.md) · [PC 검사](../../03_Firmware/tests/speed_guard_77/check79.py)

ESP32의 속도 비교 시험에서만 출발 후 유지 명령을 유효한 상태 보고 수신 후 40 ms 이내에 보낸다. 기존 120 ms 최소 간격과 해제 우선 처리를 유지한다. PC의 300·320 CPS OFF·P·PI 시간 조합 1,044건이 모두 47회 완료했다. 78회차에서 중단된 OFF 14건도 포함한다. 강제로 수신이 겹치면 여전히 중단했고 키 해제 6건 모두 즉시 해제 요청을 보냈다.

실제 펌웨어는 아직 77회차다. 다음은 사용자가 ESP32의 `dp_step()`에 두 줄을 추가하고 저장한 뒤 소스를 대조하는 일이다. 이번에는 보드 빌드·플래시·구동을 하지 않았다.

## 12/17 · SENSOR-LINK-78 · 첫 출력 변경 직전 수신 중단 확인

[한 장 그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_78/first_update_78_ko.pdf) · [실측과 PC 재현](../../assets/logs/sensor_design/2026-12-17_sensor_link_78/README.md)

사용자가 77회차 두 보드를 빌드·다운로드했다. 입력한 소스 PC 검사 721건 통과. 실물 계획은 320 CPS였고 화면과 보드에 남은 실제 시험은 전진 OFF 300 CPS였다. 공중에서 9%로 출발해 좌 +156·우 +137카운트, 6.8%로 바꾸기 직전 `rx_update`로 중단했다. 보고 0회·1/2, 정지 확인. 사용자 S0 잠금·S1 OFF·실제 정지 보고 뒤 비상정지와 좌우 출력·속도 0을 31회 확인하고 기록을 종료했다.

PC 모의시험 362건에서 300·320 CPS 모두 유지 명령 일부가 도착한 시점에 첫 출력 변경이 겹치면 같은 중단을 재현했다. 실물의 미처리 데이터 종류는 미확정이다. 다음은 정지 보호를 유지하면서 유지 명령과 출력 갱신이 겹치지 않도록 송신 시점을 PC에서 검토하는 일이다. 실물 320 CPS·P·PI 비교는 보류했다. 자이로 `reset_tx_fail`은 별도 점검 대상이다.

## 12/17 · SENSOR-LINK-77 · 수신 중단 진단과 320 CPS 입력안

[수정 위치 11곳](../../assets/logs/sensor_design/2026-12-17_sensor_link_77/README.md) · [PC 검증 코드](../../03_Firmware/tests/speed_guard_77/check77.py)

수신 데이터가 남았을 때 출발 직전·속도 제어 전환·출력 변경으로 중단 이유를 구분하고 전진 300·320 CPS에서만 9%로 출발하는 안이다. PC 검사 727건이 통과했다. 76회차 실물 중단의 세부 원인은 미확정이다. 보호 조건과 해제 동작은 유지한다.

실제 보드는 75회차 그대로다. 다음은 사용자가 세 파일의 표시 구간만 입력·저장하고 실제 소스와 PC 검증안을 대조하는 단계다. 이번 보드 빌드·다운로드·구동은 하지 않았다.

## 12/17 · SENSOR-LINK-76 · 9% 출발 및 P 조기 중단

[그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_76/start_76_ko.pdf) · [실측과 PC 재현](../../assets/logs/sensor_design/2026-12-17_sensor_link_76/README.md)

사용자가 75회차 두 보드를 빌드·다운로드했다. 공중 전진 300 CPS에서 OFF는 47회 완료, 중간 4초 평균 좌 315.25·우 242 CPS였다. P는 양쪽 출발 후 보고 4회에서 `model_guard`로 중단하고 정지를 확인했다. PI는 미실시다. 사용자 전원 분리 보고 후 비상정지·양쪽 출력과 속도 0을 확인했다.

PC에서는 유지 명령이 덜 들어온 상태로 출력을 변경할 때 같은 결과가 나타났다. 다음은 보호를 유지한 채 중단 세부 조건을 구분하고 표시 문구를 바로잡는 일이다. 자이로 초기화 실패와 후진 출발은 별도 점검 대상이다.

## 12/17 · SENSOR-LINK-74 · 공중 전진 출발 듀티

[출발 실측과 PC 대조](../../assets/logs/sensor_design/2026-12-17_sensor_link_74/README.md) · [USB 카운트](../../assets/logs/sensor_design/2026-12-17_sensor_link_74/measured.csv)

양쪽 9% 고정 1초는 +531 / +447카운트로 완료했다. 7%는 첫 단계에서 `point_mismatch`로 중단돼 출발 성능 비교에서 제외했다. 기존 280·300·320 CPS 설정은 모두 7%로 출발한다. PC에서 첫 단계 시각 차이를 399 ms로 만들면 두 듀티 모두 중단된다. 실물의 거절 항목은 미확정이다. S0 잠금 감지 후 마지막 100개 보고에서 좌우 출력과 속도는 0이었다. 보드 소스 변경은 없다.

다음은 첫 단계에서 어떤 값이 달랐는지 기록하고 목표 300 CPS를 유지한 채 출발 듀티만 비교하는 안이다. 자이로 초기화와 후진 출발은 별도 점검이 필요하다.

## 12/17 · SENSOR-LINK-73 · 공중 전진 300 CPS 비교

[PDF](../../assets/logs/sensor_design/2026-12-17_sensor_link_73/speed_comparison_ko.pdf) · [실측과 조기 종료 분석](../../assets/logs/sensor_design/2026-12-17_sensor_link_73/README.md)

사용자가 72회차 두 보드를 빌드·다운로드했다. 5초 전진에서 보고 47회·2/2 완료한 OFF, P, PI 두 회의 중간 4초 평균 절대 오차는 각각 51.125, 22.75, 18.25, 17.75 CPS였다. 다른 시도에서 조기 종료가 있었고 PC에서 model_guard와 point_mismatch를 재현했다. 배터리 전압은 실측하지 않았다. S0 잠금·S1 OFF·정지, 비상정지 감지 및 좌우 PWM·속도 0 확인 후 수신을 끝냈다.

다음은 시작·유지 명령 중단 원인의 구분과 자이로 초기화 실패(reset_tx_fail) 점검이다. 후진은 오른쪽 출발이 불안정해 보류하고 지상 주행은 아직 검증하지 않았다.

## 12/17 · SENSOR-LINK-72 · 당시 기록 · 속도 비교 5초 소스 반영

[변경 위치와 PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_72/README.md) · 사용자가 이번 두 소스 수정을 위임했다. 공중 OFF·P·PI는 출발 포함 5초, 최대 47회 보고로 바꿨다. 기본 듀티는 단계당 1초를 유지한다. 구버전 화면과 UART 형식을 거절하고 출력 0 알림 뒤에 도착한 마지막 속도 보고를 대조한다.

PC 669건 통과. 보드 빌드·다운로드·실물은 아직 미확인이다. 다음은 사용자가 두 프로젝트를 빌드하고 결과를 확인하는 단계다. 전진 300 CPS부터 비교한다. 오른쪽 후진 출발 불안정은 별도 점검이 필요하다.

## 12/17 · SENSOR-LINK-71 · 전진 비교와 후진 출발 확인

[실물 비교](../../assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/README.md) · [전진 그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/speed_comparison_ko.pdf) · [구간별 기록](../../assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/intervals.csv)

사용자가 STM32의 같은 시각 보고를 피하는 수정안을 적용하고 다운로드했다. ESP32는 70회차다. 공중 전진 300 CPS에서 OFF·P·PI 모두 보고 7회·2/2로 끝났다. USB 후반 약 0.5초에서 평균 절대 오차는 각각 35.0·30.9·15.0 CPS였다. 각 1회 측정이다. 후진 OFF는 첫 중단 뒤 15시 38분에 7회·2/2로 완료했다.

오른쪽이 후진 출발 직후 멎은 구간이 있어 구동부 간섭과 출발 재현성을 먼저 확인한다. 후진 P·PI는 보류했다. 사용자 종료 보고는 S0 잠금·S1 OFF·LiPo 분리이며 재잠금 후 서로 다른 상태 20건 모두 비상정지·좌우 출력 및 속도 0이었다.

## 12/17 · SENSOR-LINK-70 · 당시 기록 · OFF·P·PI 공중 시험용 소스 반영

[노션 교과서 · 같은 목표인데 왜 좌우 PWM은 다를까?](https://app.notion.com/p/438a7326f87b81dea5e3dfcc9f6ad3ec)

[두 보드 변경점](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../verification/57_Speed_Control_Build_2026-12-17_ko.md)

[교체 ZIP](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/TMR_70_replacements.zip) · [반영 전 안내 보관본](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/APPLY_ko.md) · [PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/README.md) · [비교 PDF](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/speed_modes_70_ko.pdf)

ESP32 화면에서 같은 목표로 OFF·P·PI를 선택하고 STM32가 양쪽 출발을 확인한 뒤 좌우를 따로 계산하는 후보를 준비했다. 기존 듀티 메뉴를 유지했다. 1초 한 단계, 목표 280·300·320 CPS, 상한 100‰다.

STM32·ESP32 소스 4개를 수정하고 2개를 추가했다. 6개 모두 PC 검증본과 일치한다. 두 프로젝트 모두 사용자 빌드가 성공했고 산출물에서 70회차 변경을 확인했다. 플래시와 실물 동작은 미확인이다.

STM32 Debug ELF에 `speed_controller.o`가 한 번 링크됐고 `update70`, `finish70` 호출이 확인됐다. ESP32 ELF와 BIN에서 70회차 화면 27,591바이트가 소스와 일치했다. ESP32 최신 빌드는 `~/.cache/tmr/esp32_wifi_link/build/`에 있다. 프로젝트 내부 `build/`에는 70회차 화면이 없는 이전 BIN이 남아 있다. [빌드 산출물 대조](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/user_build_check.json)

다음 펌웨어 변경부터 파일명과 함수, 기존 코드에서 찾을 위치, 수정·추가할 코드와 이유를 먼저 짚어 준다. 사용자가 직접 입력할 때는 해당 부분의 완성된 코드만 제시한다. 파일 전체를 만들어 수동 교체를 맡기지 않는다. 70회차의 직접 반영 요청은 이번에만 적용한다.

보정에 쓰인 측정값과 같은 시점에 상태를 보고하도록 수정했다. 시각을 어긋나게 했을 때 39건 중 33건이 중단됐고 수정 후 같은 39건과 1ms 경계 3건이 모두 통과했다. 기존 통신 120건·연속 6개 조합, 산술 209개, 모드·고장 90건, 화면 27건도 예상과 일치했다.

마지막으로 보드에서 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다. 마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB 유지·정지다. 68회차의 기존 정적 검사 실패 5건은 이번 검사 범위 밖이다.

[실물 Nav2 첫 목표 도착](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)을 우선하며 PCB 1장 검증을 병행한다. 공중에서 300 CPS를 기준으로 OFF·P·PI를 같은 방향과 조건에서 비교한다. D항은 실물 목표 도착을 측정한 뒤 검토한다. 실시간 Nav2 속도 명령과 취소·통신 중단은 PC 모의 수신기로 먼저 확인할 계획이다. 실물 목표 주행은 단차 경계, 정지 여유 및 주행 진입 조건 검증 전까지 보류한다.

## 12/17 · SENSOR-LINK-69 · 당시 기록 · 목표 속도와 좌우 출력의 통신 검증

[PC 통신 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_69/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_69/speed_p_69_ko.pdf) · [통신 후보](../../03_Firmware/tests/speed_link_candidate/README.md)

PC에서 ESP32가 목표를 보내고 STM32가 좌우 출력을 보정해 돌려주는 전 과정을 확인했다. 단독 120건과 재부팅 없는 연속 시험 6개 조합이 모두 예상과 일치했다. 정상 P 시험 62건의 속도·출력 보고 434쌍이 일치했다.

가상 전진 목표 320 CPS에서 좌우 속도가 300 / 320에서 360 / 260 CPS로 바뀌자 좌우 출력이 7.2% / 7.0%에서 6.6% / 7.6%로 바뀌었다. 마지막 상태 보고를 빼면 완료를 거절했다.

68회차 PC 검사 248건도 재현했다. [기존 정적 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/static_checks.md)는 27건 중 같은 5건이 실패했다.

가상 엔코더와 PC용 임시 코드만 사용했다. 실물 속도 추종은 미검증이며 실제 보드 소스 변경·MCU 빌드·플래시·구동은 없었다.

마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

[실물 Nav2 첫 목표 도착](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)을 우선하고 PCB 1장 검증을 병행한다. 다음은 PC에서 실시간 Nav2 속도 명령을 모의 수신기에 연결해 좌우 목표 속도와 취소·통신 중단 시 정지를 확인하는 일이다. P 전용 화면은 후순위다.

## 12/17 · SENSOR-LINK-68 · 당시 기록 · 출발 후 P 제어 전환과 정지 확인

[PC 통합 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/speed_p_68_ko.pdf) · [전환 코드](../../03_Firmware/tests/speed_handoff_candidate/README.md)

기존 STM32 코드의 임시 복사본에 67회차 P 제어를 연결했다. 양쪽 회전 확인 뒤 새 속도로 보정하고 첫 출력부터 1초에 양쪽을 껐다. PC 통합 검사 248건이 예상대로 동작했다.

통신 유지 요청과 완료 시점이 겹치면 기존 코드가 종료 보고를 건너뛰었다. 전후진 40조건에서 보고 누락은 기존 2건, 순서를 바꾼 P 후보 0건이다. 과거 화면 오류의 원인은 미확정이다.

[별도 정적 검사](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/static_checks.md)는 27건 중 5건이 실패했다. 새 후보를 제외한 복사본에서도 같았다.

출발 7.0%와 Kp 0.10은 PC 모의 시험용이다. 실제 보드 소스 변경·MCU 빌드·플래시·구동은 없었다.

마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

다음은 ESP32와 STM32가 P 시험 선택, 목표 속도, 좌우 출력과 종료 사유를 같은 회차로 주고받는지 PC에서 검증하는 일이다. 실제 출발 듀티와 Kp는 미정이다.

## 12/17 · SENSOR-LINK-67 · 당시 기록 · P 제어 C 후보와 엔코더 갱신 시각

[PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_67/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_67/speed_p_67_ko.pdf) · [C 후보](../../03_Firmware/tests/speed_control_candidate/README.md)

⑤ 중 PC용 C 후보를 작성했다. 66회차 288조건의 요청 69,120개 중 69,109개는 제한 전 수식과 같고, 11개는 100‰ 상한에 걸렸다. 204조건은 상태 검사까지, 84조건은 계산만 대조했다.

두 타이머의 속도 갱신과 카운트 시각을 맞춰 보정한다. C 검사 152건과 시각 비교 40건이 통과했다. 실제 로그의 속도 차이가 전부 시각 차이 때문인지는 미확정이다.

양쪽이 이미 회전 중인 공중 조건용 PC 후보이며 기동 로직과 실물용 Kp는 미정이다. 보드 소스 변경·MCU 빌드·플래시·추가 구동은 없었다.

마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

다음은 기존 STM32의 두 속도 갱신 시각과 카운트·권한을 함께 전달하고 출력 제어권을 전환하는 경로를 PC에서 검증하는 일이다. 실제 펌웨어에는 아직 반영하지 않는다.

## 12/16 · SENSOR-LINK-66 · 당시 기록 · 같은 목표 속도와 좌우 P 제어 PC 실험

[평가 방법과 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/speed_p_66_ko.pdf) · [재현 검사](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/checks.txt)

③ 평가 기준과 ④ P 제어 PC 실험을 완료했다. 300→320→280→300 CPS의 기본 모델에서 Kp 0.10은 평균 목표 오차를 전진 14.3→8.1, 후진 20.4→12.2 CPS로 줄였다. 목표 변경 6구간 모두 ±20 CPS를 유지했고 ±10 CPS를 유지한 구간은 없었다.

52·53·54회차 공중 기록을 사용했다. 일부 듀티를 제외한 예측에서 실측과 평균 약 20 CPS씩 차이가 났다. 모델의 범위 60~79‰와 비교 계수 0.075·0.10은 PC 실험용이다. 실물용 Kp는 미확정이다.

마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

다음은 ⑤ STM32 적용 전 PC에서 속도 제어 C 후보를 검증하는 일이다. 0 요청·미출발·엔코더 오류·기한 초과·출력 제한부터 확인한다. 시뮬레이션의 60‰ 하한은 실물에 적용하지 않는다.

## 12/16 · SENSOR-LINK-65 · 당시 기록 · 좌우 궤도의 전진·후진 속도 비교

[분석 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/speed_65_ko.pdf) · [검사 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/checks.txt)

54회차 공중 단독 구동 8건에서 6.1~9.9%의 동일 듀티 39개씩을 비교했다. 전진 재출발은 37단계, 후진 재출발은 36단계에서 왼쪽이 빨랐다. 좌우 속도 차이의 중앙값은 각각 왼쪽 +58, +30 CPS였다.

반면 52·53회차 양쪽 동시 감속 7.9→6.0%에서 누적 카운트는 오른쪽이 전진 6.5%, 후진 15.7% 많았다. 구동 조건과 회차가 달라 고정 듀티 보정이나 지면 속도 환산은 보류한다.

사용자가 마지막으로 확인한 상태는 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

다음은 PC에서 동시 구동 기록으로 좌우 목표 속도를 같게 두는 경우의 제어 평가 기준을 정한다. 완료한 공중 시험은 반복하지 않는다.

## 12/16 · SENSOR-LINK-64 · 당시 기록 · 왼쪽 전진 한 단계 완료와 기록기 자동 종료

[실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/README.md) · [STM32 보고](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/timeline.csv) · [비교표](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/compare.csv) · [검사 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/checks.txt)

공중에서 왼쪽만 전진 100‰로 1초 구동한 뒤 화면과 보드 모두 시험 완료·정지를 확인했다. 전환은 2/2였다. 양쪽 PWM과 속도가 0이 된 뒤 ESP32가 DISARM 송신을 시도했고, 91·191 ms 뒤 정지 보고가 연속으로 들어왔다. 누적 카운트는 두 번 모두 좌우 539/0이었다.

준비 중 탭을 다시 연 시점에 기록기 연결이 한 번 끊겼다. 새 실측에서는 첫 PASS 뒤 1.012초를 더 저장하고 기록기만 자동 종료됐다. 이후 같은 Chrome 연결에서 54초 이상 수신이 이어졌다. 새로고침 도중 연결 유지 여부는 보장되지 않는다.

사용자가 S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB만 유지·양쪽 정지를 확인했다. 설치판은 ESP32 62회차·화면 표기 55·STM32 54회차다. 공중 시험 상한은 100‰다.

54-06·59·64회차의 왼쪽 전진 10%에서 구동 중 같은 0.5초에 288·312·278카운트가 증가했다. 다음은 저장된 좌우·전후진 자료로 같은 듀티의 속도 차이를 비교한다. 완료한 공중 시험은 반복하지 않는다.

실측 때는 탭 설정을 끝낸 뒤 대상 연결이 하나일 때 한 회차 기록기를 시작한다. 기록 중에는 로컬 파일에서 상태를 읽고 새로고침이나 추가 HTTP 조회는 피한다.

## 12/16 · SENSOR-LINK-63 · 당시 기록 · 공중에서 W 해제 후 정지 보고 두 건 확인

[실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/README.md) · [정지 전후 보고](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/timeline.csv) · [조종 탭](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/operator.txt) · [PC 대조 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/checks.txt)

공중에서 왼쪽 전진 100‰(10%) 한 단계 중 사용자가 W를 놓았다. ESP32가 DISARM 송신을 시도한 뒤 20 ms에 승인, 64 ms에 양쪽 PWM 0을 확인했다. 263·363 ms에 속도 0과 누적 카운트 122/0이 연속으로 들어왔다. 실제 `t62`와 STM 보고 4037·4038번이 일치했다.

Chrome은 RELEASE 전송 후 12 ms에 이전 HOLD 승인, 62 ms에 RELEASE 승인, 392 ms에 ‘중단 · 정지 확인’을 기록했다. 한 단계가 끝나기 전에 키를 놓은 정상적인 중단이다. 거절 응답은 없었다. 지면에서 멈추는 시간과 거리는 미측정이다.

사용자가 왼쪽만 잠깐 회전한 뒤 양쪽 정지, S0 잠금·S1 OFF·LiPo와 셀 알람 분리·두 보드 USB 전원 유지를 확인했다. 이후 상태 5건 모두 ESTOP_ACTIVE·양쪽 출력과 속도 0이었다. ESP32 62회차·화면 표기 55·STM32 54회차와 공중 시험 상한 100‰를 유지한다.

결과 수신 약 69초 뒤 별도 HTTP 상태 조회와 동시에 PC 기록기 연결이 닫혔다. 조종 탭 연결은 유지됐다. 두 연결이 찬 상태에서 추가 요청의 영향이 의심되며 서버 종료 사유는 미확인이다. 같은 W 해제 시험은 반복하지 않는다. 다음 실측은 [한 회차 기록기](../../03_Firmware/tests/duty_bench_candidate/observe_trial.py)를 사용하고 기록 중에는 로컬 파일에서 상태를 읽는다. 이번 원본 재생에서는 자동 종료 시점까지 두 보고가 모두 보존됐다. 실제 자동 종료 확인은 남아 있다.

## 12/16 · SENSOR-LINK-62 · 당시 기록 · 공중 시험 정지 확인과 PC 판독

[ESP32 교체 코드](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_62.md) · [재생 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/README.md) · [검사 로그](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/checks.txt)

공중 시험에서 DISARM 승인과 양쪽 PWM 0이 300 ms 미만에 확인된 경우에만 송신 시작 후 총 500 ms 미만까지 기다린다. 100 ms 간격으로 양쪽 속도·출력 0과 좌우 누적 카운트 일치를 두 번의 보고로 확인한다. 기존 `t58`의 300 ms 규칙은 유지하고 새 기록은 `t62`로 구분한다.

28건 PC 재생에서 59·60회차는 191·361 ms에 확인했다. 나머지 26건은 송신 시각을 가정했다. 7쌍 비교에서 해제 송신과 출력 변화가 같았다. 정상 완료·W 해제 중단·누락 잠금을 구분했다. 공중 시험 결과로 지면 정지 시간을 정할 수 없다.

설치판은 ESP32 62회차·화면 55 표기·STM32 54회차다. 공중 시험 전용 100‰ 상한은 유지한다. 이번 실물 확인은 S0 잠금·S1 OFF·LiPo 및 셀 알람 분리·두 보드 USB 전원에서 대기 잠금과 정지까지다. 구동 시험은 하지 않았다.

[저장 후 PC 재검사](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/saved_checks.txt)에서 wifi_link_main.c의 7개 구간과 파일 전체가 검증본과 일치했고 기존 검사도 통과했다. 사용자가 ESP32 빌드·플래시를 마쳤다. 새 화면 24,531바이트가 BIN과 일치했고 대기 보고 65건 모두 시험 준비가 잠겼다. 공중 시험에서 실제 `t62`와 STM 원본 두 보고의 대조는 남아 있다.

## 12/16 · SENSOR-LINK-61 · 당시 기록 · 정지 확인 기한과 연속 보고 비교

[28건 PC 재생 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_61/README.md)

28건 중 4건은 첫 0 뒤에 오른쪽 속도가 다시 잡혔다. 100 ms 간격으로 두 번 연속 양쪽 출력·속도 0과 누적 카운트 일치를 확인한 뒤에는 관찰 구간 안에서 추가 변화가 없었다.

PC 후보는 DISARM 승인과 해제 상태·양쪽 PWM 0 확인까지 기존 300 ms를 유지한다. 이 조건을 충족했을 때만 송신 시도부터 총 500 ms 미만까지 연속 정지 보고를 기다린다. 59·60회차의 후보 판정 시점은 각각 191·361 ms였다.

53회차 시간 초과 4건은 첫 해제 보고가 100 ms 이상 걸리면 500 ms 안에도 확인할 수 없다. 과거 송신 시각이 없어 해결 여부는 미확정이다. 모의 시험 7개에서 출력과 DISARM 송신 시각은 같았다.

실물 시험·펌웨어 변경·MCU 빌드·플래시는 없었다. 설치판은 ESP32 59회차·화면 55 표기·STM32 54회차다. 실물은 기존 300 ms·1회 확인과 100‰ 상한을 유지한다. 60회차 마지막 사용자 확인은 S0 잠금·S1 OFF·LiPo 및 BX100 분리·JP5 U5V·보드용 2핀 분리·두 보드 USB 전원·양쪽 정지다.

다음은 후보용 진단 기록과 PC 판독을 함께 검증한다. 기존 판독기는 322 ms에 확인한 모의 결과 3건을 거부했다. 이전 형식의 300 ms 검사를 보존하고, 새 형식은 마지막 두 보고의 근거와 시험 번호를 대조한다. UART 오류 카운터 증가 3건도 별도로 확인한다.

## 12/16 · SENSOR-LINK-60 · 당시 기록 · 회전 중 W 키 해제

[실측과 PC 재현](../../assets/logs/sensor_design/2026-12-16_sensor_link_60/README.md)

왼쪽 100‰ 전진 중 사용자가 W를 놓았다. 조종 탭과 보드 모두 ‘중단 · 정지 확인’으로 끝났다. ESP32는 DISARM 송신 시도 후 20 ms에 승인, 61 ms에 출력 0, 261 ms에 속도 0을 확인했다. Chrome은 RELEASE 요청 후 351 ms에 결과를 기록했다. 300 ms 기한은 ESP32에 적용된다.

PC에서 마지막 속도 0 보고를 38 ms 늦추면 299 ms에 정지를 확인했고, 39 ms 늦추면 300 ms에 정지 미확인이 됐다. 실물에서 요청 7건은 전부 승인됐고 종료 보고 18건의 진단 값이 일치했다.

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

PC에서 ARM 승인 후 경과 시간과 엔코더 표본 나이를 분리하고 정지 승인 누락과 속도 0 보고 지연을 구분했다. 기록 추가 전후 9가지 조건에서 모의 출력값·시각과 기존 관측 필드가 일치했다. 기존 56회차 기록기에 모의 연결로 진단 필드 보존을 확인했다. 실제 보드에는 아직 진단이 없다. 다음은 ESP32 관측 메시지에 진단을 추가할 범위를 검토한다. 실제 보드의 처리 시간과 메모리 영향, 53회차 출발 전 중단의 정확한 원인은 미확정이다.

## 12/16 · SENSOR-LINK-57 · 당시 기록 · 첫 출력 전 중단과 정지 미확인

[6건 분석과 한계](../../assets/logs/sensor_design/2026-12-16_sensor_link_57/README.md) · [한 장 요약](../../assets/logs/sensor_design/2026-12-16_sensor_link_57/timing_57_ko.pdf)

53회차의 두 건은 첫 출력 전 엔코더 표본이 무효였다. 다음 보고에서 유효 표본이 돌아왔고, ARM 승인 시각이 없어 정확한 분기는 미확정이다. 정지 미확인 네 건은 첫 DISARMED 보고부터 양쪽 속도가 처음 함께 0이 되기까지 300 ms가 걸렸다. ESP32는 이보다 앞선 DISARM 송신부터 300 ms를 센다.

설치판은 ESP32 55회차와 STM32 54회차다. 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·BX100과 보드용 2핀 둘 다 분리, JP5 U5V, 두 보드 USB 전원·양쪽 정지다. 이번 작업은 저장 기록만 사용했다. 다음은 ARM 승인 시각과 무효 보고 당시 ESP 단계, DISARM 송신·승인·첫 정지 보고의 시각을 구분하는 진단 기록을 PC에서 설계한다. 300 ms 기한과 100‰ 상한은 유지한다. 56회차 기록기의 실물 구동 후 자동 종료와 다음 화면 전환은 아직 관측하지 않았다.

## 12/16 · SENSOR-LINK-56 · 당시 기록 · 한 회차 기록과 화면 전환

[기록기와 검증 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_56/README.md) · [PC 실행 방법](../../03_Firmware/tests/duty_bench_candidate/README.md)

PC에서 기록 중인 파일로 상태를 조회하고, 한 회차가 끝나면 종료 구간을 남긴 뒤 기록기 연결만 닫게 했다. 11건을 재생해 감속 9건의 완료 단계 428개와 11건의 정지 표본 152행이 전체 기록 분석과 일치했다. USB 전원에서 로컬 상태 조회 5회 동안 같은 Chrome 연결이 유지됐다. 이전 ABORTED를 새 종료로 처리하지 않아 PC에서 기록기를 직접 닫았다. 실제 구동 뒤 자동 종료와 다음 화면 전환은 아직 관측하지 않았다. 구동·플래시 없이 마쳤다. 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·BX100과 보드용 2핀 분리, 두 보드 USB 전원·양쪽 정지다. 설치판은 ESP32 55회차, STM32 54회차다.

다음은 53회차에서 첫 출력 전에 엔코더가 무효였던 두 건과 정지 미확인 네 건을 기존 기록으로 분리한다. 실물 반복과 기한 변경은 하지 않는다.

## 12/16 · SENSOR-LINK-55 · 왼쪽 전진 중단 결과 대조 완료

[ESP32 교체 코드](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_55.md) · [PC 검사와 재현 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/README.md)

사용자가 ESP32 세 구간을 직접 입력했다. 저장한 파일 전체가 55회차 검증본과 바이트 단위로 일치한다. 마지막 실물 상태는 S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드 USB 전원, 양쪽 정지다. 04·10의 관측 상태와 모의 응답으로 거절이 먼저 도착하면 화면이 뒤늦은 중단 보고를 무시하는 경로를 재현했다. 실물 조종 탭의 당시 수신 순서는 미확정이다. 후보는 같은 시험의 늦은 거절을 구분하고 새로운 중단 보고와 양쪽 출력·속도 0을 대조한다. 기존 150 ms 기한과 100‰ 상한을 유지한다.

문서의 세 블록으로 만든 임시 사본에서 PC 검사 265건이 통과했다. 기존 169건, 이전 응답 재생 6건, C 모형 6건, 04·10의 상태 재생 84건이다. 새 화면은 마지막 통신 기록 20줄을 탭에서만 보관한다. 저장한 파일로 중단 처리 검사 90건을 다시 실행해 이전 결과와 일치함을 확인했다. 사용자가 ESP32 빌드를 완료했다. [빌드 대조 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/build_esp32.txt)에서 BIN의 55회차 화면 24,516바이트와 응답 형식, 체크섬과 검증 해시를 확인했다.

사용자가 ESP32에 55회차를 플래시했다. STM32는 54회차를 유지했다. 실제 ESP32 화면 24,516바이트가 소스와 BIN에 일치했고, 사용자도 Chrome에서 55회차·상태 대기·좌우 0‰·준비 버튼 잠금과 궤도 정지를 확인했다. HTTP 상태 5회 모두 READY·ESTOP_ACTIVE였다. 별도 관측 3초 동안 WAIT 49건, 시작 허가 0건, 서로 다른 STM 상태 순번 31개를 확인했다. 양쪽 출력·속도와 오류·누락 카운터는 계속 0이었다. 실제 대기 기록과 모의 응답 84가지를 사용한 PC 재생도 통과했다.

[실물 대기 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/board/wait.jsonl.gz) · [화면 대조](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/board/page.json) · [PC 재생](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/board/replay.txt)

[왼쪽 전진과 응답 순서 비교](../../assets/logs/sensor_design/2026-12-16_sensor_link_55/left_forward/README.md)에서 52‰까지 1초를 채우고 51‰에서 멎었다. 화면과 관측 기록 모두 50/62에서 ‘중단 · 정지 확인’이었다. 마지막 HOLD q=423은 59 ms 뒤 승인됐고 이어서 ABORTED와 좌우 출력·속도 0이 수신됐다. 같은 시험의 늦은 거절은 PC 재생에서만 확인했다. 두 화면을 각각 다섯 조건에서 비교했고 늦은 거절 뒤 정상 정지 보고가 올 때 55회차에서만 정지를 확인했다. 준비 중 추가 HTTP 조회 직후 Chrome 연결이 끊겼으므로 두 연결 사용 중에는 기존 관측기로 상태를 확인한다. S0 잠금·S1 OFF, LiPo·셀 알람 분리·USB만 유지·양쪽 정지로 마쳤다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 공중 실측 종료 · PC 분석

사용자가 두 프로젝트를 빌드하고 두 보드에 54회차를 설치했다. ESP32 화면 21,454바이트가 빌드와 일치했다. S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드는 USB 전원만 유지하고 양쪽 궤도는 정지했다. JP5 U5V, XL4015 #1 보드용 2핀 두 개 분리.

후진 증가 시험은 좌우 모두 −40‰에서 작은 움직임이 발생해 중단됐다. 사용자 선택에 따라 전진·후진 모두 100→40‰ 감속으로 비교했다. 공중에서 한쪽씩 감속한 8회에서 마지막으로 1초간 회전을 유지한 듀티는 좌·우 순으로 전진 4.7%·5.3%, 후진 4.8%·5.4%였다. 정지 후 재출발은 전진 5.6%·6.1%, 후진 4.9%·6.1%까지 확인했다.

전진 왼쪽과 후진 오른쪽 연속 감속은 보드가 중단과 정지를 확인했지만 화면에는 ‘결과 미확인’이 떴다. PC에서 거절 응답과 종료 상태의 순서를 바꿔 같은 문구를 재현했다. 실제 조종 탭의 응답 순서는 미확정이다. 다음은 조종 탭에서 요청 번호와 응답·종료 상태의 수신 순서를 기록할 방법을 점검한다. 정지 조건과 100‰ 상한을 유지한다.

사용자가 전원·키 조작과 빌드·플래시를 맡는다. 실물 반복이나 지상 주행은 계획하지 않았다.

[실측 비교 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 실물 시험 종료 · PC 분석부터 재개

**마지막 사용자 확인**　S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드 USB 전원만 유지, JP5 U5V·보드용 2핀 두 개 분리, 양쪽 궤도 정지. 마지막 Wi-Fi 기록은 ESTOP_ACTIVE·좌우 PWM/CPS 0이다. 현재 설치판은 양쪽·왼쪽·오른쪽을 선택하는 실제 PWM 시험판이다. 일반 조종과 첫 계산 전용 절차는 이전 버전이다.

65‰에서 시작한 단계별 재출발은 전진 좌 59·우 60‰, 후진 좌 56·우 60‰까지 확인했다. 연속 감속은 전진 좌 50·우 53‰, 후진 좌 55·우 53‰까지 1초를 채웠다. 왼쪽 전진은 100‰에서 시작해 매번 정지한 뒤 48‰까지 53번 출발했다. 47‰에서는 0.5초간 2카운트로 중단했다. 앞서 65‰와 75‰에도 출발하지 못한 경우가 있어 보장 최솟값은 정하지 않았다.

**미결**　오른쪽 100‰ 재출발 비교는 다음 화면을 여는 중 연결이 끝났다. 17번 관측에서 이전 ARM·명령 번호·카운트가 유지됐다. 기한 내 정지 미확인 4건, 첫 PWM 전 invalid_encoder 2건을 구분한다. 브라우저 재연결과 ARM 직후 무효 표본, 정지 확인 지연부터 PC에서 점검한다. 실물은 오른쪽 전진 100→45‰ 단계별 감소가 남았다. 정지 기한과 상한을 유지한다. 지상 주행·PID·Nav2 수용은 보류한다.

[12월 16일 진행일지](../progress/2026-12-16_progress.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md)

[검증 55](../verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 시점의 판단과 계획

## SENSOR-LINK-52 · 전진·후진 연속 증감과 정지 후 재출발

**USB 인식과 ESP32 플래시 복구 · 후진 미실시.** [공중 전진 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/README.md)에서 100→60‰ 감속 41단계와 60~75‰ 정지 후 재출발 16단계(두 구간), 연속 증가 90~92‰와 67~71‰를 확인했다. 이미 통과한 구간은 반복하지 않는다. 후진·최저 듀티·연속 전 구간은 미확인이다. 67‰와 72‰에서 발생한 브라우저 해제 원인은 미확정이다.

**02시 27분 · ESP32 결과 표시 수정본 설치**　[전진 67~75‰ 시험 직후](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/usb_after.jsonl.gz) 보드는 PASS·18/18, 화면은 결과 미확인이었다. 완료 알림과 마지막 유지·해제 응답의 순서에 따라 같은 표시를 PC에서 재현했다. 당시 탭의 실제 순서는 확인할 수 없다. [PC 검사 83건과 적용 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/README.md) · [새 화면 17,400바이트 대조](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/finish_served.txt). STM32와 구동 조건은 그대로다.

**현재 상태와 다음 작업**　S0 잠금·S1 OFF·LiPo 및 셀 알람 분리·두 보드 USB 유지·궤도 정지. [마지막 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/finish_live.jsonl.gz)은 ESTOP_ACTIVE·좌우 출력 및 속도 0이다. 기록 공백 중 사용자 직접 조종은 범위 미상으로 실측에서 제외했다. 다음 공중 후진 시험에서 새 화면의 종료 판정과 보드 상태를 함께 확인한다. 기존 전진 구간은 반복하지 않는다.

**02시 13분 확인**　[USB 재인식과 플래시](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/usb_recovery.txt)에서 다른 컨트롤러 `06:00.3`에 STM32가 `/dev/ttyACM0`, ESP32가 `/dev/ttyACM1`로 잡혔다. ESP32는 VS Code의 기존 `/dev/serial/by-id/` 설정을 유지한다. 번호는 연결 순서에 따라 바뀔 수 있다. 이전 `06:00.4`의 [오류](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/usb_host.txt)는 복구 여부 미확인이다. 사용자 플래시 성공과 모니터 연결 후 [Wi-Fi 상태](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/usb_recovery_status.jsonl)에서 READY·ESTOP_ACTIVE, 좌우 PWM과 속도 0, err·drop 0을 확인했다. USB 전원 구성은 JP5 U5V·보드용 2핀 둘 다 분리다.

**52회차부터 두 보드에 실제 PWM 구동 시험 펌웨어를 플래시했다.** 49회차의 첫 계산 전용 절차는 현재 적용되지 않는다. 공중 고정 전용이며 일반 조종은 비활성이다. 시험 상한은 100‰(10%)다. 사용자가 직접 준비하고 W 또는 S를 유지해야 한다.

[시험 기록과 다음 단계](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/README.md)　PC 30개 시나리오가 예상과 일치했다. 사용자 빌드·플래시, STM32 기동, ESP32 화면 일치와 비상정지 중 잠금을 확인했다. 실제 출발·유지 결과는 아래 51회차 분석과 구분한다.

### 이전 기록 · SENSOR-LINK-51 · 출발과 회전 유지 구분, 정지 대기 보정

[38회차 재분석과 PC 검증](../../assets/logs/sensor_design/2026-12-16_sensor_link_51/README.md) · [실측 표](../../assets/logs/sensor_design/2026-12-16_sensor_link_51/observations.csv) · [검사 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_51/coast.csv)　공중 전진에서 오른쪽 75‰는 정지 출발 후 0.9초부터 카운트 증가가 끊겼고, 감속으로 도달했을 때는 회전이 이어졌다. 정확한 최소값과 후진은 미확인이다.

**PC 수정**　0 전환 후 마지막 움직임을 기준으로 STM32와 ESP32 모형이 400 ms 정지를 확인하도록 했다. 기존 오류 2건 재현과 변경 후 38건의 결과가 기대와 일치했다. 50회차 회귀 검사도 일치했다. [PC 재현](../../03_Firmware/tests/duty_sequence_candidate/README.md)

**다음**　한 후보값의 독립 출발과 연속 감속을 나눠 좌우별 출발·유지·중단값을 PC 화면에 표시한다. 500 ms 미출발 시 자동 증량·재시도 없이 끝낸다. 38회차의 50과 60은 mm/s 요청이다. 좌우 공통 PWM 후보로 그대로 쓰지 않는다.

**실물은 49회차 그대로**　첫 +1‰ 계산만 확인. 상한 150‰·PWM 시작 생략·일반 WASD 비활성. 이번에는 보드 빌드·플래시·실물 조작 없음. 마지막 사용자 확인은 S0 잠금·S1 OFF·S2 미조작, LiPo와 셀 알람 분리, 두 보드 USB 유지·궤도 정지다.

### SENSOR-LINK-50 · PC에서 전진·후진의 100단계 듀티 계획 확인

[시험 결과](../../assets/logs/sensor_design/2026-12-15_sensor_link_50/README.md) · [전환 804행](../../assets/logs/sensor_design/2026-12-15_sensor_link_50/sequence.csv) · [PC 재현](../../03_Firmware/tests/duty_sequence_candidate/README.md)　모의 엔코더와 UART로 STM32 계산기, ESP32 모형과 Chrome 화면을 연결했다. 전진·후진 각각 1~100‰ 연속 증가·감소와 매 단계 정지 후 재출발을 확인했다. 모의 시계에서 각 값은 1초, 재출발 전 정지는 0.4초였다. 38개 시나리오를 두 번 실행했고 결과와 CSV가 일치했다.

**다음**　미출발 시 500 ms에 중단하므로 1초 뒤 자동으로 다음 값에 도달할 수 없다. 기존 38회차 공중 기록에서 출발·유지 기준을 분리하고, 모의 정지 구간에 관성을 넣어 확인한다. 미출발 보호는 유지한다.

**실물은 49회차 그대로**　첫 +1‰ 계산만 확인. 상한 150‰·PWM 시작 생략·일반 WASD 비활성. 이번에는 빌드·플래시·조종을 하지 않았다. 마지막 사용자 확인은 S0 잠금·S1 OFF·S2 미조작, LiPo와 셀 알람 분리, 두 보드 USB 유지·궤도 정지다.

### SENSOR-LINK-49 · 실물 첫 듀티 +1‰와 해제 확인

[실물 기록](../../assets/logs/sensor_design/2026-12-15_sensor_link_49/README.md) · [검사 출력](../../assets/logs/sensor_design/2026-12-15_sensor_link_49/checks.txt)　사용자가 STM32와 ESP32를 순서대로 플래시했다. ESP32에서 받은 11,889바이트 화면이 48회차 BIN과 일치했다. S2 미조작 상태에서 전진 증가 1~100‰, 간격 1‰로 첫 값 +1‰를 계산했다. RUNNING부터 PASS까지 PC 수신 간격 약 0.73초. STM32 DISARMED 복귀, 시험 도중 좌우 PWM·CPS·카운트 0과 사용자 육안 정지를 확인했다.

**해석**　전원 전환 부근에 왼쪽 카운트가 각각 한 번씩 변했다. 두 변화 모두 비상정지 중이었고 계산 구간과 분리했다. 47은 기존 화면에 남은 개발 회차, PASS는 직전 시험 결과다. 실제 펌웨어는 첫 계산 전용이어서 일반 WASD와 추가 회차는 사용할 수 없다.

**시험 종료 상태**　사용자가 S0 잠금·S1 OFF·S2 미조작·LiPo 주전원과 BX100 셀 알람 분리·두 보드 USB 유지·궤도 정지를 확인했다. PC 기록기는 종료했다.

**다음**　PC에서 실제 출력 없이 전진·후진의 1초 간격 증가·감소·단계별 정지 후 재출발 계획을 화면과 UART까지 연결해 확인한다. 이번 실물 확인은 첫 값에 한정된다. 상한 150‰와 PWM 시작 생략을 유지했다.

### SENSOR-LINK-48 · ESP32 첫 듀티 계산 화면과 통신 통합

[48회차 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_48/README.md) · [검사 출력](../../assets/logs/sensor_design/2026-12-15_sensor_link_48/checks.txt) · [입력 위치와 완성 코드](../../03_Firmware/tests/esp_duty_firmware_candidate/README.md)　일반 조종과 시험 전용 화면을 설정 한 줄로 분리했다. 내장 화면을 PC에서 WebSocket으로 연결해 정상 시 `+1‰`, 중간 종료 시 `—`를 확인했다. 시험 모드 2,908건, 기존 조종 98건, 메시지 39건, 화면 연동 34건과 입력 오류 8건이 모두 예상과 일치했다. 두 차례 전체 검사 출력이 같았다.

**[저장본 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_48/saved.txt)**　`wifi_link_main.c` 4,581줄이 입력안과 일치했다. `check.py --saved` 전체 출력도 기존 검사와 일치했다.

**[사용자 빌드 확인](../../assets/logs/sensor_design/2026-12-15_sensor_link_48/build.txt)**　ESP32-S3 BIN 877,104바이트. 내장 시험 화면 11,889바이트가 검증본과 일치했고 ELF에서 UART의 `preview_step()` 호출을 확인했다. 23시 16분 증분 로그에 오류·경고 표시는 없고 23시 9분 컴파일 전체 출력은 남아 있지 않다.

**다음**　SENSOR-LINK-49에서 두 보드를 USB로만 공급하고 먼저 STM32 시험 펌웨어의 기동을 확인한 뒤 ESP32를 확인한다. 사용자가 플래시한다. 실제 구동과 1초 간격 변화는 이번 확인 범위에서 제외한다.

### SENSOR-LINK-47 · 브라우저에서 첫 듀티 계산과 해제 확인

[47회차 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_47/README.md) · [검사 출력](../../assets/logs/sensor_design/2026-12-15_sensor_link_47/checks.txt)　브라우저와 C 모형 연동 34건, 메시지 39건, 화면 설정 8건이 모두 예상과 일치했다. 해제 승인과 새 정지 표본을 확인한 뒤에만 첫 값을 표시했다. 연속 증가·연속 감소·정지 후 증가 모두 첫 값만 계산했다. 모형의 좌우 PWM은 계속 0이었다.

**다음**　SENSOR-LINK-48에서 ESP32 시험 전용 화면과 WebSocket 송수신을 연결하는 입력안을 만들고 PC로 검증한다. 47회차는 파이프로 연결했고 실제 Wi-Fi와 보드 시험은 남았다. ESP32 원본은 그대로고 44회차 STM32 ELF는 미플래시다. 전원 연결·S2·구동은 진행하지 않는다.

### SENSOR-LINK-46 · ESP32 시험 연결과 UART 분리

[46회차 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_46/README.md) · [검사 출력](../../assets/logs/sensor_design/2026-12-15_sensor_link_46/checks.txt)　시험 탭 종료·통신 단절·입력 해제 시 허가 철회와 재연결 후 재시작 차단을 확인했다. 관찰 탭 종료는 시험에 영향을 주지 않았다. 시험 모드 2,908건과 기존 제어 98건이 예상과 일치했다.

**다음**　SENSOR-LINK-47에서 브라우저의 시험 선택·유지·해제 메시지와 결과 표시를 PC로 검증한다. 현재 세 입력은 검사기가 모사한다. ESP32 원본은 그대로고 44회차 STM32 ELF는 미플래시다. 전원 연결·S2·구동은 진행하지 않는다.

### SENSOR-LINK-45 · ESP32와 STM32 첫 듀티 계산 확인

[45회차 PC 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_45/README.md) · [실행 원본](../../assets/logs/sensor_design/2026-12-15_sensor_link_45/checks.txt) · [ESP32 송수신 후보](../../03_Firmware/tests/esp_duty_preview_candidate/duty_preview.inc)　ARM 직후 표본이 무효인 시점에 조기 중단하던 두 경우를 재현했다. ESP32 후보가 현재 ARM의 새 엔코더 표본과 출력 0을 확인한 뒤 시작하도록 수정했다. PC 387건에서 성공 317건·시작 차단 16건·중단 후 정지 확인 44건·정지 확인 불충분 10건이 모두 예상과 일치했다.

**다음**　ESP32에서 일반 조종·진단과 시험의 UART 사용을 분리한다. 연결이 끊길 때 시험 허가를 철회하는지도 PC에서 검증한다. 선택과 UART 독점은 현재 PC 검사기가 모사한다. 44회차 STM32 ELF는 빌드 완료·미플래시이며 ESP32 원본은 변경하지 않았다. 아직 보드 연결·플래시·S2·구동은 진행하지 않는다.

### SENSOR-LINK-44 · STM32 듀티 시험 선택과 첫 계산

[STM32 다섯 파일 입력안](../../03_Firmware/tests/duty_preview_candidate/README.md) · [PC 검증 결과](../../assets/logs/sensor_design/2026-12-15_sensor_link_44/README.md)　시험 전용 설정에서 PWM 채널을 시작하지 않고 첫 듀티를 계산한 뒤 회차를 종료한다. 기동 10건, 기존 UART 170건, 추가 49건을 PC에서 확인했다. 시험을 끈 기존 WASD·곡선 조종 144건도 통과했다.

**저장본 확인**　[44회차 PC 재검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_44/saved.txt) 통과. 세 설정명 오타가 수정됐고 시험 모드의 기동 코드에서 `motor_output_init()` 호출이 제외됐다. 공백과 진단 문자열 첫 글자 대소문자 차이는 검토했다.

**사용자 빌드**　[Debug 빌드와 ELF 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_44/build.txt)　21시 48분 29초 오류·경고 0건. 최종 ELF에서 시험 해석·시작·갱신·취소와 결과 보고 호출을 확인했다. TIM4 설정은 포함됐고 `motor_output_init`과 `HAL_TIM_PWM_Start`는 링크에서 제외됐다. 첫 계산 한도 150‰. 플래시·핀 측정·구동 없음.

**다음**　SENSOR-LINK-45에서 ESP32 시험 전용 송수신을 PC로 먼저 확인한다. 기존 조종과 분리하고 시험 선택·시작·유지 승인, 첫 계산 결과의 ARM 번호와 순번, 정지·만료 처리를 대조한다. ESP32는 아직 시험 메시지를 보내지 않는다. 플래시는 보류한다.

### SENSOR-LINK-43 부팅과 시험 준비 PC 검증

[부팅과 시험 대기 검증](../../assets/logs/sensor_design/2026-12-15_sensor_link_43/README.md)　ESP32가 시작할 때 보내는 DISARM으로 첫 회차가 닫히는 상황을 PC에서 재현했다. 정지와 ACK는 유지하면서 선택 전에는 대기하도록 임시 모형을 수정했다. 기동 10건과 기존 UART 170건 통과. PC 검사기에서 듀티 헤더 누락을 수정한 뒤 WASD 88건과 BNO085 기동 30건도 통과했다.

### SENSOR-LINK-42 듀티 시험 UART 해석기 저장본 검증

[시험용 UART 해석기](../../03_Firmware/tests/duty_uart_candidate/README.md)와 [PC 검사 결과](../../assets/logs/sensor_design/2026-12-15_sensor_link_42/README.md)　회차 61건과 분할 수신 109건 통과. 취소 문자를 받는 즉시 시험을 중단하고, 갱신 시한과 센서 표본을 확인한 뒤 유지 명령에 응답하도록 PC 초안을 수정했다. [저장본 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_42/saved.txt)에서 해석기 두 곳이 입력안과 일치하고 기존 317행이 유지됐음을 확인했다. 170건 통과. 일반 조종 상한은 유지했다.

[사용자 Debug 빌드](../../assets/logs/sensor_design/2026-12-15_sensor_link_42/build.txt) 오류·경고 0건. 해석 함수는 `uart_frame_parser.o`에 있고 호출부가 없어 최종 ELF에서 제외됐다.


**마지막 상태**　[수동 버튼 공중 시험](../progress/2026-12-15_progress.md) 후 궤도 정지·S0 잠금·S1 OFF·배터리 분리. USB 허브와 셀 알람 상태는 별도 미보고. 좌우 각각 약 0.3 A, 오른쪽이 약 0.02~0.03 A 더 컸다. 이 관측으로 듀티 상한을 변경하지 않았다.

### 아래는 이전 세션 기록

## 12/15 저녁 · SENSOR-LINK-41 STM32 빌드와 무출력 통합 검사

[사용자 CubeIDE 빌드](../../assets/logs/sensor_design/2026-12-15_sensor_link_40/build.txt) 오류·경고 0건. 세 함수가 `duty_trial.o`에 있고 호출부가 없어 최종 ELF에서는 제외됐다. [PC 임시 복사본 30건](../../assets/logs/sensor_design/2026-12-15_sensor_link_41/README.md)에서 6가지 첫 듀티 계산과 24가지 차단 조건을 확인했다. 시험 요청은 모터에 넘기지 않았고 보드용 연결 코드는 아직 없다.

**다음**　전용 UART 시험의 시작·유지·중단과 회차 번호를 정의하고 PC에서 일반 CMD와 분리해 검증한다. 정상 프레임의 분할 수신도 검사한다. 기존 직진 150‰·제자리 회전 200‰ 유지. 1000‰ 실물 허용, ESP32 연동과 플래시 미실시.

**후속 관측**　[MDD10A 수동 버튼 공중 시험](../progress/2026-12-15_progress.md)에서 사용자가 M1A·M2A를 한 가닥씩 따로 클램프로 측정했다. 모터별 평균 약 0.3 A, 오른쪽 표시가 약 0.02~0.03 A 더 컸다. 최대 전류와 차이의 원인은 미확인이다. 시험 후 사용자가 궤도 정지·S0 잠금·S1 OFF·배터리 분리를 확인했다. USB 허브와 셀 알람의 현재 연결 상태는 별도 보고가 없다.

### 아래는 이전 세션 기록

## 12/15 저녁 · SENSOR-LINK-40 STM32 시험 모드 PC 검증

[입력할 두 파일](../../03_Firmware/tests/duty_trial_candidate/README.md) · [모의시험과 저장 로그 재생](../../assets/logs/sensor_design/2026-12-15_sensor_link_40/README.md)　39회차에서 일반 조종과 별도 시험을 분리했다. 40회차는 전후진 각각 증가·감소·정지 후 증가의 요청값 계산과 중단 판정 후보다. 38회차 정체 두 구간을 판정 함수에서 확인했다. 기존 조종과 보드 출력은 변경하지 않았다.

**다음**　[두 파일 저장본](../../assets/logs/sensor_design/2026-12-15_sensor_link_40/saved.txt) PC 검증 완료. 헤더의 원문 차이는 검토했다. CubeIDE 빌드 확인과 무출력 통합 검토가 남았다. 현재는 실물 출력과 연결되지 않았고 ESP32 전용 명령·화면도 미구현이다. 마지막 전원 상태는 38회차와 같다.

### 아래는 이전 세션 기록

## 12/15 저녁 · SENSOR-LINK-38 공중 전진 비교 완료

[실물 기록과 PC 재생](../../assets/logs/sensor_design/2026-12-15_sensor_link_38/README.md)　정지 출발 60과 100 → 50은 양쪽 회전 유지. 정지 출발 50은 오른쪽 간헐 정체. 40 첫 시도는 정지 표본 3/4에서 입력 차단. 재시도는 100에서 양쪽 출발, 40 하향 뒤 오른쪽 카운트 고정·0 CPS와 오른쪽 PWM 6%가 함께 17개 TEL에 남았다. 조종 화면은 목표 단계 2초 제한으로 종료했다.

**마지막 사용자 확인**　S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드 USB 유지, JP5 U5V·JP1 개방·JP6 장착, XL4015 #1 보드용 2핀 두 개 분리, 궤도 정지. ESTOP_ACTIVE·좌우 PWM/CPS 0. PC 전용 창과 기록기 종료.

**다음**　PC에서 저속 시험 중 한쪽 미출발과 회전 후 정체를 구분하고 조기 해제 조건의 오탐을 검사한다. 연속 3개 정체는 재생 후보에 한한다. 새 구동·상한 변경 없이 진행한다. 지상 최저속·정지 거리와 신발장 경계는 미확인. ROS 2는 사용자 터미널에서 직접 실행하며 기본 도메인은 85다.

### 아래는 이전 세션 기록

## 12/15 저녁 · SENSOR-LINK-37 선택·취소 확인 완료

[37회차 근거](../../assets/logs/sensor_design/2026-12-15_sensor_link_37/README.md)　사용자가 정지 출발 50과 출력 하향 100 → 50 표시, 초기화와 일반 조종 복귀를 확인했다. S2·ARM 미사용. DISARMED 2,078회에서 명령 번호와 좌우 PWM·CPS 0. 화면 선택을 실측 속도로 해석하지 않는다.

**마지막 사용자 확인**　S0 잠금, S1 OFF, LiPo·셀 알람 분리, 두 보드 USB 전원 유지, JP5 U5V·JP1 개방·JP6 장착, 보드용 2핀 둘 다 분리, 궤도 정지. 별도 수신기는 종료했다.

**다음**　저속 정지 출발과 이미 회전 중인 궤도의 출력 하향 비교를 준비한다. 전원 전환 때의 단발 카운트를 구분한다. 실물 속도·정지 거리·단차 경계는 미확인이다. ROS 2는 사용자 터미널에서 직접 실행하며 기본 도메인은 85다.

### 아래는 이전 세션 기록

## 12/15 저녁 · SENSOR-LINK-36 무구동 잠금 확인 완료

[실물 기록과 응답 시간](../../assets/logs/sensor_design/2026-12-15_sensor_link_36/README.md) · [진행일지](../progress/2026-12-15_progress.md) · [RViz 실습 32장](https://app.notion.com/p/429a7326f87b811aba5dd61e13478a9c)

사용자 ESP32 플래시 완료. 새 화면 일치, 비상정지 상태에서 조종 방식과 ARM 잠금·실제 궤도 정지 확인. 플래시 후 24개 표본 모두 PWM·CPS 0이다. 누적 err 1 유지, HTTP 조회 2회가 1초를 넘은 원인은 미확인이다.

**마지막 확인**　S0 잠금·S1 OFF·S2 미조작, LiPo·셀 알람·XL4015 #1 보드용 2핀 두 개 분리, JP5 U5V·JP1 개방·JP6 장착, 두 보드 USB 전원 유지. 다음은 모터 전원 미인가 상태에서 저속 선택·취소와 통신 확인이다. 실물 저속 구동·Nav2 목표 전송은 미실시.

ROS 2는 사용자가 터미널에서 직접 실행한다. 새 Bash 기본 도메인은 85다. 실습 때는 명령과 판정 위주로 짧게 안내하고 상세 설명은 작업 뒤 학습 교과서에 남긴다.

### 아래는 이전 세션 기록

## 12/15 마감 · SENSOR-LINK-35 빌드 완료, 플래시 전

[21~35회차 핵심 근거](../verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [미실장 5장 수령](../verification/51_RevA3_First_Board_Inspection_ko.md) · [마감 점검](../progress/2026-12-15_progress.md)

실물은 기존 지도 수동 추적과 ROOM-02 재매핑까지 확인했다. Nav2 목표·취소는 PC 결과다. 통신 두 경로 동시 지연, 물리 정지 거리와 신발장 경계는 미확인이다.

[시험 설계와 교체 위치](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md) · [전체 코드](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt) · [저장본 검사](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/saved.txt)

- ESP32가 제공하는 PAGE 안에서 일반 조종과 저속 직진 시험을 구분했다. 정지 출발은 지정값부터, 출력 하향은 같은 방향 ±100 요청에서 두 궤도 회전을 확인한 후 지정값으로 한 번 내린다. 키 해제 시 0 응답 후 DISARM을 요청한다.
- PC 검사에서 기존 화면 118개, 정상 24개 조합, 중단·오류 45개를 확인했다. 과거 Wi-Fi의 +100 직진 8구간은 모두 500 ms에 하향 조건을 충족했다. 하향 이후 반응과 최소 듀티·정지 거리는 미측정이다.
- 사용자가 [wifi_link_main.c](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L253-L1127)의 PAGE를 저장했다. 후보와 화면 57,119바이트가 같고 status_json 앞 빈 줄만 하나 더 있다. PC 검사기의 블록 경계를 보완했다. 일반·곡선 조종 연동 144개도 통과했다. ESP32가 화면을 제공하고 브라우저가 입력을 처리하는 기존 방식을 유지한다.

- [빌드 확인과 Ninja 오류 복구](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md#ninja)　00시 33분에 생성한 BIN과 ELF에서 PAGE 전체를 확인했다. VS Code의 ESP-IDF v6.0.2를 재선택해 도구 경로가 복구됐고 00시 55분 사용자 증분 빌드가 통과했다. 앱 파티션 여유 12%.

**다음 작업**　실물 전원 구성을 먼저 확인하고 사용자 ESP32 플래시와 무구동 화면 확인을 준비한다. 플래시·실물 저속 시험은 미확인이다. 전원 분리를 유지한다.

마지막 확인 상태는 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 두 보드 소등·LiDAR와 궤도 정지다. JP5 E5V·보드용 2핀 두 개 연결. 신발장 5 cm 단차의 정확한 경계는 미확인이다. 전원 분리 유지.

### 아래는 이전 세션 기록

## 12/15 새벽 · SENSOR-LINK-34 저속 시험 모의 검증

[PC 시험 설계](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md) · [화면](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.png) · [단계 선택](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.html) · [중단·오류](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/stops.csv)

- 33회차에서는 정지 출발과 감속 후 유지의 최소 듀티를 확정하지 못했다. 이번에는 요청 크기 34·40·50·60·67·80 mm/s를 전진·후진과 정지 출발·출력 하향으로 나눴다. 출력 하향은 기존 ±100에서 양쪽 회전을 확인한 후 목표값으로 한 번만 내린다.
- 모의 브라우저와 호스트 C 수신기로 정상 24개 조합의 PWM을 33회차 표와 대조했다. 29개 예외 모두 최종 양쪽 PWM 0이었다. 키를 놓은 뒤 0 요청까지의 20·60 ms는 선택한 모의 타이밍 결과다. 실물 정지 시간은 미측정이다.
- 기록의 CPS·카운트는 인위적인 모의 입력이다. 실제 시험에서는 조종 창의 입력과 별도 수신기의 TEL 원본을 함께 보존해 해제 뒤 정지도 확인한다. 출력 상한·펌웨어 변경, MCU 빌드·플래시, 로봇 접속·구동은 없었다.

**다음 작업**　기존 ESP32 화면에서 평소 조종과 분리된 저속 시험 모드 변경안을 만들고 PC로 검증한다. 잘못된 선택 시 ±100으로 대체되지 않게 하고, 제어권·만료·키 놓음·재접속 시 동작을 재확인한다. 34회차 profile.js는 PC 모의 환경 전용이다. 펌웨어 학습 대상은 사용자가 입력하고 직접 빌드한다. 변경 위치와 완성 블록을 제시하고 실제 저장본을 확인한다.

마지막 확인 상태는 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 보드 소등·LiDAR와 궤도 정지다. JP5 E5V·보드용 2핀 연결 유지. 5 cm 단차 경계와 실제 정지 여유 미확인. 전원 연결과 실물 전송은 보류한다.

### 아래는 이전 세션 기록

## 12/14 밤 · SENSOR-LINK-33 출발과 회전 유지

[그래프](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png) · [분석 근거](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md) · [직진 PWM 계산표](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/levels.csv)

- 기존 27개 기록에서 중복과 유효하지 않은 엔코더 표본을 제외하고 고유 TEL 22,275개를 대조했다. PWM이 같은 연속 동작 145개 중 61개가 출발 직전 양쪽 PWM·CPS 0 연속 4표본 조건을 충족했다. 카운트가 있으면 고정 여부도 확인했다.
- 5%는 공중 우측이 이미 회전 중 출력을 내린 3회와 지상 곡선 2회다. 4표본 정지 기준에서 5% 출발 근거는 없다. 초기 책상 위 10% 전진 1회가 있었고, 지상 제자리 회전 15%는 초기와 후속 결과가 달랐다. 20%는 정지·길이 기준 충족 10회 모두 양쪽 회전이 이어졌다. 최소 듀티와 속도 정확도는 미확인이다.
- 기존 W·S는 ±100 고정이다. 현재 STM32 직진 혼합식으로 좌우 출력 100단계씩 양방향을 계산했다. 실물 전송, 펌웨어나 듀티 상한 변경은 없었다.

**다음 작업**　PC에서 저속 단계 선택과 기록 방식을 설계한다. 정지 후 출발과 회전 중 출력 하향을 나누고 기존 제어권·놓음 정지·만료 조건을 모의 검증한다. 기존 20% 회전만 반복할 필요는 없다.

마지막 실물 확인은 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 보드 소등·LiDAR와 궤도 정지다. JP5 E5V·보드용 2핀 연결 유지. 5 cm 단차의 실제 경계와 정지 여유는 미확인이다. 전원 분리 유지. 실물 구동·펌웨어 변경은 보류한다.

### 아래는 이전 세션 기록

## 12/14 밤 · SENSOR-LINK-32 실물 기록 속도 분석

[동작별 속도 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/compare.html) · [방법과 해석](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md) · [원본 대조 결과](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/metrics.json)

**다음 작업**　로봇은 꺼 둔 채 PC에서 이전 공중·바닥 시험의 PWM과 엔코더 CPS를 좌우·정역별로 구분하고, 처음 출발한 출력과 이미 돌던 궤도가 계속 회전한 출력을 구분한다. 기존 로그로 확인할 수 있는 범위와 남은 측정 공백부터 정리한다. [10월 공중 기록](../../assets/logs/wifi_link/2026-10-18_g6_lifted_cps_comparison_run01)과 [무선 CPS 기록](../../assets/logs/wifi_link/2026-10-18_g6_wireless_cps_comparison_run01)부터 본다.

- 다섯 주행 기록의 전진 요청 100 mm/s에서 엔코더 중심 81.5, LiDAR 80.9 mm/s가 중앙값이다. 곡선 안쪽 50‰는 우측 카운트가 2.10초 유지됐고 좌측은 조금씩 증가했다. 각 한 동작이다. 양쪽 공통 기동 하한으로 사용할 근거가 부족하다.
- ROOM-02에서 밀린 3.30초에 자이로 +26.8°, LiDAR +27.4°, 궤도 기하 계산 +178.7°였다. 7구간 모두 LiDAR는 전진, 엔코더 중심은 후진을 가리켰다. 궤도 속도 피드백과 차체 움직임 추정을 구분한다. 이 기록에 IMU 선형 가속도는 없다.
- 곡선에서만 좌우 PWM 비율을 바꾼 PC 후보는 목표 반대 부호 0건, 한쪽 출력 0은 1,568건, 이동 요청 중 양쪽 출력 0은 4건이다. 모의 530건 중 후보와 같은 좌우 출력 쌍을 실물에서 본 건 12건이다. 속도 개선과 실물 적용은 미검증이다.
- 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 보드 소등·LiDAR와 궤도 정지다. JP5 E5V·보드용 2핀 두 개 연결 유지. 5 cm 단차 경계와 실제 정지 여유 미확인. 펌웨어 수정·출력 상한 변경·주행·실물 전송은 보류한다.

### 아래는 이전 세션 기록

## 12/14 밤 · SENSOR-LINK-31 명령 변환과 만료

[속도와 방향 비교 화면](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/compare.html) · [수신기와 변환 검증](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md) · [시험 수치](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/results/metrics.json)

**다음 작업**　로봇은 계속 꺼 두고 기존 수동 주행 기록에서 요청값·좌우 PWM·엔코더·자이로를 대조한다. 저속에서 출력이 사라지거나 안쪽 궤도가 반대로 도는 조합을 확인하고, 기존 혼합식과 기하 모델을 반영한 PC 후보를 비교한다. 실제 속도와 PWM을 구분하고, 관측 범위 밖은 미검증으로 둔다.

- Nav2에서 ESP32에 줄 값은 전진 mm/s와 회전 mrad/s다. STM32가 좌우 PWM으로 변환한다. 전진 60, 좌회전 390일 때 중심 간격 233 mm 기준 왼쪽 목표는 +14.565 mm/s지만 기존 출력은 −19‰다. 이번 PC 후보는 반대 부호를 차단한다. 실물 펌웨어에는 적용하지 않았다.
- 저장된 7회 주행의 이동 입력 844개에서는 부호 충돌이 없었다. 80 ms 주기로 최신 값 530건을 선택했고 취소·첫 정지 시 즉시 DISARM했다. 모의 시계 기준 PC 만료 후보 150 ms, ESP32 갱신 만료 200 ms, STM32 CMD 만료 300 ms다. 실제 정지 거리나 무선 지연을 의미하지 않는다.
- 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 보드 소등·LiDAR와 궤도 정지다. JP5 E5V·보드용 2핀 두 개 연결 유지. 실물 전송·주행은 보류한다. 5 cm 단차의 실제 시작선과 실물 정지 여유는 미확인이다.

### 아래는 이전 세션 기록

## 12/14 밤 · SENSOR-LINK-30 가상 취소 확인

[취소 전후 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/compare.html) · [판정 기준과 기록](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md) · [검산 결과](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/metrics.json)

**다음 작업은 PC에서 Nav2 명령을 기존 로봇 명령 형식으로 변환하고 모의 수신기로 검증하는 것이다.** 먼저 실제 펌웨어와 문서에서 단위·좌우 부호·상한·갱신 주기·만료 조건을 대조한다. 저장한 정상 도착·취소 기록으로 변환과 정지를 확인한다. 단절과 재연결 때 이전 명령이 재개되지 않는지 확인한다. 실제 장치나 조종 주소에 보내지 않는다.

- 6회 중 2회에서 취소 후 속도 조정기에 전진 값이 남았다. 한 번은 취소 전 제어기 값이 이어졌고 한 번은 제어기에서도 취소 후 값이 나왔다. 최종 출력을 먼저 닫은 결과 Gazebo 쪽에서 받은 취소 후 549개는 모두 0이었다. 별도 지연 입력 9건 차단, 정상 도착 1회 오차 3.15 cm.
- 30회차는 목표 하나를 보낸 로컬 프로그램에서 직접 취소한 경우만 다룬다. 통신 단절·프로세스 중단·연속 목표·실물 제동은 미검증이다. Space 재시험은 생략한다. 밀림 보정은 오프라인 후보로 유지한다.
- 지난 사용자 확인은 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 두 보드 소등·LiDAR와 궤도 정지, JP5 E5V·보드용 2핀 두 개 연결이다. 실물 전원과 펌웨어는 그대로다. 신발장 5 cm 단차 시작선과 정지 여유 확인 전 실물 자율주행 보류.

### 아래는 이전 세션 기록

## 12/14 밤 · ROOM-02 밀림 보정 비교와 SENSOR-LINK-29

[비교 화면](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/compare.html) · [회전 중 밀림](../../assets/logs/sensor_design/2026-12-14_room_02_slip/README.md) · [목표 주행과 취소](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)

**다음 작업은 PC에서 목표 취소 직후의 추가 명령 차단이다.** 새 지도에서 취소 요청 7 ms 뒤 최종 출력으로 전진 0.10 m/s가 한 건 더 관측됐다. +21 ms에 취소 결과, +42 ms에 명령 0, +71 ms에 정지 표본을 받았다. 제어기·속도 조정기·최종 수신 시점을 구분하고 취소 시점을 바꿔 늦은 명령과 재개 여부를 검사한다. 실물 Space는 사용자가 동작을 확인했고 재시험하지 않는다.

- 새 지도와 AMCL로 Gazebo 중앙 목표에 3회 도착했다. 가상 차체 평균 오차 2.85 cm. 원점에서 장애물 칸까지 20.14 cm라 계획 반경 23 cm가 부족해 가상 출발점만 20.5 cm 옮겼다. 실물 출발 좌표로 쓰지 않는다.
- 저장된 실물 스캔에서 6회 연속 일치한 이동량 차이를 보정하면 회전 구간 SLAM·AMCL 최대 차이가 18.63 → 2.80 cm, 전체 최대 18.63 → 9.04 cm였다. 같은 주행을 기준으로 고른 PC 후보이며 별도 실측 검증 전이다. Gazebo와 실물에 적용하지 않았다.
- 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·BX100·허브 분리, 보드 소등·LiDAR와 궤도 정지다. JP5 E5V·보드용 2핀 두 개 연결. 거울·가림막 표시를 반영했지만 5 cm 단차의 실제 시작선과 정지 여유가 미확인이다. 실물 자율주행은 계속 보류한다.

### 아래는 이전 세션 기록

## 12/14 저녁 · ROOM-02 Space 해석 정정

**사용자 확인**　Space를 누르면 구동이 차단된다. 여러 동작을 모아 답변했으므로 답변 시각과 실제 키 입력 시각을 연결할 수 없다. [83.2초](../../assets/logs/sensor_design/2026-12-14_space/README.md)는 궤도 정지 상태를 관측한 시간이다. Space 이후에도 ARMED였다는 판단을 철회한다. 별도 전원 연결이나 Space 재시험은 진행하지 않는다. 당시 DISARM 요청과 응답 시각은 미기록이다.

**다음**　전원 분리 상태에서 [회전 중 밀림과 위치 추정](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md) 검토로 돌아간다. 실물 자율주행은 단차선과 정지 여유 확인 전까지 보류한다. 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·BX100·허브 분리, 두 보드 소등·궤도와 LiDAR 정지다. JP5 E5V·보드용 2핀 두 개 연결은 변경 지시가 없었다.

**참고**　실제 이상이 다시 관찰될 때만 [조종 창](../../05_ROS2_Integration/bench/encoder_odom/status_view.py)의 선택 인자 `--trace`와 [해제 판정기](../../05_ROS2_Integration/bench/encoder_odom/check_release.py)를 사용한다. 기존 로그는 [로컬 조회](../../05_ROS2_Integration/bench/encoder_odom/local_status.py)한다.

### 이전 PC 분석

## 12/14 저녁 · ROOM-02 AMCL 재생 완료

**전원 분리 유지**　실물 조작·명령 없이 [위치 추정 7회](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)를 PC에서 재생했다. [비교 화면](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/compare.html)의 표본 321에서 SLAM과 보정본 AMCL 차이가 최대 18.63 cm였다. 위치 차이 중앙값 2.83 cm, 95백분위 7.14 cm. 같은 주행 기반이며 절대 오차는 모른다.

**회전 중 밀림**　사용자도 차체 이동을 확인했다. 3.3초간 좌회전 요청 55행, 스캔 직접 정합 28.04 cm, SLAM 27.79 cm, EKF 3.45 cm, 보정본 AMCL 7.07 cm다. 이 구간의 최대 상태 간격은 78.933 ms였다. 5.67초 뒤 위치 차이가 5 cm 미만으로 줄었다. 기존 겹침 7개는 그 뒤에 나왔다. 보정본 AMCL에서 5개가 남고 1개가 추가됐다. alpha4 확대는 일관된 개선이 없어 적용하지 않았다.

**다음**　PC에서 조종 창의 Space 입력·DISARM 요청·승인·STM 상태를 분리해 추적할 방법을 준비한다. 실물 확인 시 모터 전원은 넣지 않는다. 조종 창과 기록기가 열려 있으면 [기존 로그만 조회](../../05_ROS2_Integration/bench/encoder_odom/local_status.py)한다. 별도 주행 기록으로 위치 추정을 확인하고 단차선·여유 검증 전까지 자율주행은 보류한다.

### 이전 실물 기록

## 12/14 저녁 · ROOM-02 실물 재매핑과 거울 보정

**전원 분리 유지**　사용자가 S0 잠금·S1 OFF, LiPo·BX100·USB 허브 분리, 두 보드 소등·LiDAR와 궤도 정지를 확인했다. JP5 E5V와 보드용 2핀 두 개는 변경 지시가 없었다. USB 전원을 추가하지 않는다.

**[새 지도와 기록](../../assets/logs/sensor_design/2026-12-14_room_02/README.md)**　[비교 화면](../../assets/logs/sensor_design/2026-12-14_room_02/map.html)에 사용자가 지정한 거울·가림막을 표시했다. 스캔 3,344개를 지도 입력으로 사용했다. 5 cm/칸, 13,340칸을 Nav2에서 대조했다. 보정본에서 방 중앙 경로는 유효하고 경계 위와 너머 네 목표는 거부됐다. 19회차 좌표·가상 목표·26회차 임시 금지선을 새 지도에 복사하지 않는다. 가림막과 5 cm 낮은 바닥의 실제 시작선은 구별한다. 실물 자율주행은 보류한다.

**다음**　PC에서 새 지도 AMCL 재생과 원본 장애물 칸에 차체가 겹친 7개 표본을 확인한다. Space 추적 계획은 상단 정정으로 종료했다. 이번에는 출력 0이 83초 이어졌지만 ARMED에서 S0 감지로 넘어갔다. 주행 중 직접 수신 414 ms 공백은 병합으로 견뎠다. 정지 뒤 별도 HTTP 조회 직후 기록기 소켓이 닫혔다. 조종 창과 기록기가 열려 있을 때 세 번째 연결·새로고침 없이 [PC 로그 조회](../../05_ROS2_Integration/bench/encoder_odom/local_status.py)를 사용한다. 기존 29회차 가상 목표 시험은 별도 과제로 남긴다.

## 12/14 · SENSOR-LINK-28 PC 위치 보정 비교 완료

**실물은 계속 전원 분리**　사용자 확인상 신발장 바닥은 방 바닥보다 **5cm 낮다**. 지도에서 단차가 시작되는 선은 아직 확인하지 못했다. 19회차 원본에서는 기존 아래 목표가 빈 칸으로 표시된다. 26회차의 하단 1m 금지 구역은 PC 시험용이다. 실물 자율주행은 경계와 정지 여유를 포함해 검증하기 전까지 보류한다. 25회차 종료 상태는 S0 잠금·S1 OFF, LiPo·BX100·허브 분리, 두 보드 소등·LiDAR와 궤도 정지, JP5 E5V·보드용 2핀 연결이다. USB 전원을 추가하지 않는다.

**[경로 추종 결과](../../assets/logs/sensor_design/2026-12-14_sensor_link_27/README.md)**　Gazebo에서 방 중앙 FollowPath를 확인했다. MPPI 직접 출력은 최대 0.1063m/s로 상한을 넘었다. 기존 velocity_smoother 적용 후 0.10m/s 이내, 도착 2회와 주행 중 취소 1회 모두 정지했다. 5cm는 바퀴 추정 위치 허용치이며 가상 차체의 목표 오차는 약 6.5cm였다.

**[28회차 결과](../../assets/logs/sensor_design/2026-12-14_sensor_link_28/README.md)**　같은 방 중앙 경로를 3쌍 비교했다. 가상 차체 평균 도착 오차는 바퀴 6.50cm, LiDAR·AMCL 2.36cm였다. 회차별 최대 경로 이탈 평균은 3.26cm에서 4.43cm로 늘었다. 도착 6회·취소 1회 정지 확인. [경로 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_28/compare.html)

**다음**　다음 제안은 PC에서 같은 방 중앙 목표를 NavigateToPose로 보내 계획·추종·도착·취소를 연결하는 것이다. 속도 제한과 전원 분리 상태를 유지한다.

### 아래는 이전 회차 기록

## 12/14 · SENSOR-LINK-26 목표 수정 완료, 다음은 27 PC 시뮬레이션

**신발장 단차 주의**　신발장 쪽 기존 목표는 단차 때문에 폐기했다. 실제 경계는 아직 모른다. 19회차 원본 지도는 그 목표를 빈 칸으로 표시한다. [수정 경로](../../assets/logs/sensor_design/2026-12-14_sensor_link_26/routes.html)는 위로 60cm, 왼쪽으로 10cm 옮긴 PC 후보다. 지도 아래 1m를 임시로 막았다. 실물 자율주행은 단차 실측 및 금지 구역 검증 전까지 보류한다.

**마지막 실물 상태**　S0 잠금·S1 OFF, LiPo·BX100·허브 분리, 두 보드 소등·LiDAR와 궤도 정지. JP5 E5V·보드용 2핀 두 개 연결 유지. USB 전원 추가 금지. 25회차 종료 이후 PC 작업만 수행했다.

**다음**　[26회차 결과와 한계](../../assets/logs/sensor_design/2026-12-14_sensor_link_26/README.md) 및 [진행 기록](../progress/2026-12-14_progress.md)을 읽고, 전원 분리를 유지한 채 PC에서 방 중앙 경로의 추종·도착·정지·취소를 확인한다. 21~25회차 실물 시험은 반복하지 않는다.

### 아래는 20회차 당시 기록

## 12/14 · SENSOR-LINK-20 완료, 다음은 21 무구동 수신 대조

**마지막 실물 상태**　S0 잠금·S1 OFF, LiPo·BX100·USB 허브 분리, 두 보드 소등·LiDAR와 궤도 정지. JP5 E5V·보드용 2핀 두 개 연결 유지. 이 구성에서 USB 전원을 추가하지 않는다. STM32의 시험용 주행 차단은 0U다. 사용자가 실물 조작과 양쪽 MCU 빌드·플래시를 맡는다. 펌웨어 수정은 위치와 완성 블록으로 설명하며 diff 형식은 쓰지 않는다.

**완료**　[첫 실내 지도](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/README.md) 2,177스캔, Nav2 9,512칸 일치. [AMCL 재생과 두 연결 시험](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/README.md)에서 동일 스캔 160쌍의 SLAM 대비 중앙값 2.27 cm. 독립 위치 검증·실물 목표점 주행은 미실시다.

**통신**　정지 9.92초 후 408.83 ms 공백과 TCP 순서 이탈 누계 증가를 확인했다. PC에서 한쪽 지연을 견뎠다. 양쪽 동시 지연에는 250 ms 기준으로 위치·지도 입력을 중단하고 원본을 보존한다. 물리적 원인·실물 개선 효과 미확정. PC 위치 중단은 모터 정지 신호가 아니다.

**다음**　[검증 53 마지막 절](../verification/53_Room_Map_and_WiFi_2026-12-14_ko.md)과 [진행 기록](../progress/2026-12-14_progress.md)을 읽는다. SENSOR-LINK-21은 차체를 구동하지 않고 조종 창과 기록기의 실제 도착 시각을 동시에 확인하는 단계다. 전원 OFF에서 중복 탭부터 정리한다. 전용 조종 창 하나와 직접 기록기 하나, S0 잠금·S2 미조작. 사용자가 돌아오기 전 전원을 넣거나 주행하지 않는다. 새 회차의 실제 지연이 없으면 미재현으로 남긴다.

### 이전 회차 기록

아래 전원 상태와 다음 작업은 각 회차 당시 기준이다.

**12/14 · [SENSOR-LINK-19 실시간 실내 지도](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/README.md)**　사용자 직접 조종으로 [첫 지도와 경로](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/room.png)를 저장했다. SLAM 입력 2,177개, 추정 경로 9.65 m, [Nav2 지도 묶음](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/tmr_room_map.zip) 재로딩 9,512칸 일치. 미관측 영역과 AMCL·목표점 주행은 남아 있다. 다음은 전원 없이 같은 주행 기록으로 AMCL 재생 검증이다. 조종 해제 9.92초 뒤 408.83 ms 상태 수신 공백과 TCP 순서 이탈 누계 0 → 3을 확인했다. 위치·지도 입력은 중단됐고 원본은 계속 저장됐다. PC 계측만으로 유실 지점은 특정하지 못했다. 250 ms 기준을 늘리거나 끊긴 위치를 자동으로 잇지 않는다.

**19회차 종료**　사용자가 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 두 보드 소등·LiDAR와 궤도 정지를 확인했다. JP5 E5V와 보드용 2핀 두 개 연결 유지. USB 전원 추가 금지. 아래는 이전 기록이다.

**12/14 · [SENSOR-LINK-18 07·08회차](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/README.md)**　직진 동시 기록 성공. [전후 벽과 부분 지도](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/forward.png)에서 EKF 20.1 cm, LiDAR 단독 20.4 cm. 전진 중 29스캔 연속, 전후 129개를 재생한 부분 지도는 Nav2 재로딩 5,368칸 일치. 이전 WebSocket 402.59 ms 공백은 두 회차에서 미재현, 원인 미확정. 전진 7초 전에는 C1 HTTP 타임아웃으로 5개 미수신, 상태·위치는 계속 수신했다. 08회차 뒤 PC에서 기록기 구독 대기와 HTTP 대기 단계 진단을 추가했다. 다음 센서 수집 시작 시 정지 상태에서 첫 스캔 저장을 확인하고 방 전체 지도 작성으로 이어간다. 같은 직진·회전 반복은 필요 없다.

**08회차 종료**　사용자가 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 두 보드 소등·LiDAR와 궤도 정지를 확인했다. JP5 E5V와 보드용 2핀 두 개 유지, USB 전원 추가 금지. 아래는 각 회차 당시 기록이다.

**12/14 · [SENSOR-LINK-18 05·06회차](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/README.md)**　로컬 UDP와 분리 기록으로 정지 상태의 스캔 414개 모두에 앞뒤 위치가 있었고, 위치·TF 1,458쌍이 일치했다. 06회차 직진 준비 중 [상태 공백 402.59 ms](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/live_gap.png)로 위치 종료. ROS 발행 최장 2.04 ms. 사용자가 W 전진·정지·Space 해제를 확인했으나 직진 중 동시 기록은 빠졌다. 다음은 S0 잠금·S2 미조작 정지 상태에서 [새 PC 기록 도구](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/run_split.py)의 원본 유지 및 이벤트 루프 지연 계측이다. 위치 중단 감지 직후 주행을 중단한다. 기존 임시 셸의 종료 3초 뒤 일괄 정리는 사용하지 않는다. 새 도구는 PC 재생만 검증했다.

**06회차 종료**　사용자가 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 두 보드 소등과 LiDAR·궤도 정지를 확인했다. JP5 E5V·보드용 2핀 두 개 연결 유지, USB 전원 추가 금지. 아래는 이전 회차다.

**12/14 · [SENSOR-LINK-18 실물 무선 좌회전과 직진 기록](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/README.md)**　좌회전 중 17개 스캔 전부에 앞뒤 EKF 자세가 있었다. [부분 지도](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/map_filtered/preview.png)는 좌회전 전후 스캔 117개를 PC에서 재생했고 Nav2 재로딩 5,208셀 일치. [차체 안쪽 점 제외](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/comparison.png)는 재생에만 적용했다. W 전진·정지는 사용자가 확인했다. 재시도는 ARM 전 310 ms 수신 공백과 전방 표시 약 0.78 m로 종료했다. 다음은 전방 여유 확인 후 PC에서 검증한 원본 분리 기록과 직진 중 센서·자세 동시 확인이다. 좌회전 반복은 불필요하다.

**마지막 확인**　S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, 보드 소등, LiDAR·궤도 정지. JP5 E5V·보드용 2핀 두 개 연결 유지. USB 전원을 추가하지 않는다. 아래는 이전 회차의 기록이다.

**12/14 · [SENSOR-LINK-17 주행용 수신기 PC 재생](../../assets/logs/sensor_design/2026-12-14_sensor_link_17/README.md)**　[실행 설정](../../05_ROS2_Integration/bench/encoder_odom/wifi_motion.launch.py)에서 엔코더 변화와 자이로를 반영했다. 11회차 원문 1,081건으로 /odom과 TF 1,948쌍 일치, 입력 중단 후 전달 종료, RViz 이동·회전 표시까지 PC에서 확인했다. 다음은 새 수신기와 실물 ESP32의 연결, C1 동시 수신과 짧은 사용자 조종 중 위치·벽 정합 확인이다. 전원은 조작하지 않았다. 직전 확인은 S0 잠금·S1 OFF, LiPo·셀 알람·허브 분리, JP5 E5V와 보드용 2핀 두 개 연결이다. 현재 실물 상태를 확인한 뒤 진행한다.

**12/13 밤 · [SENSOR-LINK-16 배터리 단독 정지 시험](../../assets/logs/sensor_design/2026-12-13_sensor_link_16/README.md)**　현재 S0 잠금, S1 OFF, S2 미조작. LiPo·셀 알람·허브 PC 쪽 분리, 두 보드 소등, LiDAR·궤도 정지. **JP5 E5V, JP1 개방, JP6 장착, XL4015 #1 보드용 2핀 두 개 연결 유지. USB 전원을 추가하지 않는다.** 배터리 기동 1회에서 자이로 갱신과 정지 중 무선 스캔 290개 전부의 앞뒤 EKF 출력을 확인했다. 다음은 전원 없이 주행용 PC 수신 경로 검증이다. 아래 USB 구성은 이전 회차다.

**12/13 밤 · [E 단독 유지·해제와 자이로 기동](../../assets/logs/sensor_design/2026-12-13_sensor_link_15/README.md)**　사용자가 E를 2초 이상 누른 동안 실제 궤도 회전과 손을 놓은 뒤 정지를 확인했다. 해당 키 시각과 명령 응답은 수신 공백으로 미측정이다. 자이로가 없는 상태에서도 ESP32 READY가 관측됐다. STM32 B2 리셋 후에도 reset_tx_fail이 재발했다. 허브 재연결 뒤 USB·Wi-Fi 고유 자이로 표본 350개가 모두 일치했다. S0 잠금, S1 OFF, LiPo·셀 알람 분리, #1 보드용 2핀 두 개 분리, USB 허브 유지, 궤도 정지. 다음은 실제 운용 전원에서 자이로가 갱신되는지 확인한 뒤 센서와 EKF 시각을 대조하는 일이다. 아래 전원 구성과 재개점은 각 회차 당시 기록이다.

**12/13 저녁 · [ESP32 곡선 키 반영](../../assets/logs/sensor_design/2026-12-13_sensor_link_13/README.md) · [정지 중 S0 감지 확인](../../assets/logs/sensor_design/2026-12-13_sensor_link_14/README.md)**　S0 잠금, S1 OFF, LiPo·셀 알람 분리, 두 보드 USB 허브 유지, JP5 U5V, #1 보드용 2핀 두 개 분리, 궤도 정지. S1 ON·S2 미조작 상태에서 S0를 해제하고 다시 잠그자 FAULT 원인이 ESTOP_ACTIVE → ESTOP_LATCHED → ESTOP_ACTIVE로 바뀌었다. 이전 배터리 단독 운전의 DISARMED 관측 원인과 K1 접점 차단은 미확정이다. 다음은 전원 구성과 정지 상태를 확인한 뒤 공중 E 단독 유지·해제와 조종 세션 기록이다. 현재 USB 구성에서 배터리 단독 운용 절차를 바로 적용하지 않는다.

**12/13 · 벤치 중단.** 사용자가 S1 OFF, LiPo 배터리 분리, STM32와 ESP32 USB 분리를 확인했다. [만능기판 최신 PDF](../../09_Electrical_Design/VeroRoute/exports/TMR_Perfboard_RevC_CURRENT.pdf)는 전체 부품면, 좌우 반전 납땜면, JLIDAR 네 가닥 확대도 순이다. JLIDAR 4번은 JENC_1 1번에서 GND를 받으며 JDBG_UART 직결선은 없다. [12/13 확인 결과](../progress/2026-12-13_progress.md)

**학습·진행 기준**　[4쪽 교재](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Sensor_Link_ko.pdf) · [자가 점검](https://app.notion.com/p/434a7326f87b81afa10ec1511ea67a29) · [회차별 검증](../verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md)　사용자가 직접 펌웨어를 입력·빌드·플래시한다. 변경 위치와 완성 코드를 보여 주고 일괄 주석 추가는 보류한다. 프로젝트 우선순위는 센서 시간 처리 → 무선 통합 → 구동 차단과 자이로 송신 분리 → WASD 실물 정지 확인 → 방 지도와 Nav2다. 모니터 쉴드는 병행한다.

**재개는 전원 없이 PC에서.** [SENSOR-LINK-03](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/README.md) 정지 구간에서 USB·Wi-Fi 자이로 352개가 일치했다. 저장된 WebSocket 원문을 재생해 동일 표본 중복 제거, 기동 묶음, 404.643 ms 공백 뒤 몰린 표본의 STM32 시각 보존, 오래된 입력의 보류·재개와 재기동 처리를 검증한다. 이후 무선 엔코더·자이로를 ROS 2 EKF와 C1에 통합한다. STM32는 현재 무구동 시험 설정이다. [손회전 부분 지도 저장·재로딩](../../assets/logs/ros2/2026-12-12_c1_partial_map/run01/README.md)까지 확인했고 방 전체 지도는 남았다.

## 앞선 기록과 당시 계획

**12/12 · 실물 Wi-Fi 스캔과 차체 왼쪽 방향 확인.** 공유기 STA에서 구동 명령 없이 `/c1_live/scan` 290프레임(순번 2~580)을 수신했다. 순번 108~306의 100프레임에서 Wi-Fi 5.001 Hz, 유선 5.006 Hz였다. 사용자는 RViz에서 실시간 거리 변화와 차체 전진 기준 왼쪽 표적이 `base_link`의 `+Y`에 표시되는 것을 확인했다. [Wi-Fi 수신 원본](../../assets/logs/esp32_uart_bridge/2026-12-12_rplidar_c1_wifi_run01.txt)

**왼쪽 표적 회차.** 새 ROS bag에는 720칸 스캔 282개가 있다. 센서 기준 좌우 90°±15°, 거리 25~45 cm에서 반사점이 나온 스캔은 왼쪽 28개, 오른쪽 8개였다. 마지막 20개에서는 모두 왼쪽에서 관측됐고 같은 조건의 오른쪽 반사점은 0개였다. 이 20개에서 스캔별 Y 중앙값의 중앙값은 +26.4 cm였다. 실물 위치·자세 추정은 후속이며, 현재 RViz의 고정 좌표계는 `base_link`다. [실물 스캔 bag](../../assets/logs/esp32_uart_bridge/2026-12-12_rplidar_c1_wifi_left_target/wifi_scan_0.mcap) · [스캔별 좌우 결과](../../assets/logs/esp32_uart_bridge/2026-12-12_rplidar_c1_wifi_left_target/side_sectors.csv)

**12/12 · 유선 벤치 기록.** RPLIDAR C1 → ESP32-S3 UART → USB → ROS 2 `/c1_live/scan` → RViz까지 확인했다. 사용자가 플래시를 완료했고, 두 바퀴마다 한 프레임을 보내는 설정에서 연속 100프레임(scan 108~306) 발행률은 5.01 Hz였다. 전방 약 43 cm 상자는 원시 각도 0° 부근에서 약 43.3 cm로 관측됐다. 두 엔코더를 연결한 뒤 사용자가 보고한 JLIDAR 전압은 최저 4.95 V, 유지 4.99 V, 시험 종료 뒤 5.00 V였다. [5 Hz 브리지 원본 로그](../../assets/logs/esp32_uart_bridge/2026-12-12_rplidar_c1_usb_5hz.txt) · [전방 상자 기록](../../assets/logs/esp32_uart_bridge/2026-12-12_rplidar_c1_front_box.txt)

**12/12 오후 재개 · BNO085 냉기동(15:00~16:30 잠정, 한국시간).** 12/09 B2 리셋 3/3회·USB 재연결 0/3회 로그에서 출발해 기동 알림, 설정 요청·응답, 첫 표본 또는 타임아웃을 ADC와 같은 MCU 시각으로 기록한다. 12/14 자재 도착 시 J7·J8을 검사하고, 미도착이면 확보한 IMU 로그를 대조한다. 12/15는 별도 부하 제한전원 확인이 우선이고 IMU는 미결 조건만 보완한다. 12/18은 PCB 수령 목표다. [12/12 마감·재현 절차](../progress/2026-12-12_progress.md) · [일자별 계획](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

**12/11 당시.** RPLIDAR C1을 수령해 동봉 USB 어댑터로 실물 `/scan`을 확인했다. 상자를 가까이 옮기자 앞면이 48.9 cm에서 39.4 cm로 이동했다. 다음은 차체 가배치와 스캔 방향 실측이다. [12/11 스캔·비교 그림](../progress/2026-12-11_progress.md)

**12/09 현재.** 6채널 PC 환산·무효 처리, [1호 보드 입고 시험표](../verification/51_RevA3_First_Board_Inspection_ko.md) 작성, 기존 NUCLEO의 BNO085 정지·수동 회전 수신을 완료했다. B2 리셋에서는 첫 자이로 표본이 3/3회, USB 전원 재연결에서는 0/3회 수신됐다. USB 전원 재연결 때 기동 알림과 자이로 설정 응답을 MCU 시각순으로 기록해 첫 표본이 끊기는 위치를 찾는다. 12/11에는 별도 부하로 제한전원을 확인한다. 조립 쉴드 보정과 차체 장착 IMU 검증은 실물 통합 단계에 남아 있다. [원본·측정 근거](../progress/2026-12-09_progress.md) · [일자별 일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

**12/08 벤치 종료 및 PC 기록.** NUCLEO 상태 B에서 7채널 UART 60.2초 연속 수신, TIM2 중단·재시작, PC2·PC3 1초 평균을 확인했다. 리셋 후 10개 새 블록에서 첫 평균이 나왔고, 5블록에서 TIM2를 중단했을 때 부분 평균은 0건이었다. 사용자가 ST-LINK USB 분리 및 LD3 소등을 확인했다. 정상·중단 CSV 40행 중 36개 유효 블록의 여섯 핀 전압을 원문과 대조했다. 별도 60.2초 기록에서도 GND 네 핀과 분압 두 핀이 약 2 mV와 1.8 V로 구별됐다. RevA.3 회로도와 차체 보호저항을 대조해 U2 ON에서 K1 전단·후단 분기점 전압의 명목 계수 7.27208을 확인했다. PC 변환기는 모의 입력 12/0, 12/6, 6/12 V를 전단·후단 각각에 기록했고 타임아웃 때 두 열을 비웠다. 두 전류 센서의 영점·정역 부하, 두 온도 채널의 응답·대체저항, K1 개방 조건의 전후단 전압까지 실측했다. S1을 끄고 LiPo와 USB를 분리한 뒤 J3_AUX5V를 복구했다. 다음은 기존 로그의 6채널 환산 대조이고, 조립품의 보정은 입고 후 진행한다. [개정 일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md) [시험 결과와 CSV](../progress/2026-12-08_progress.md)

**12/08 주문 완료.** 국내 부품과 JLCPCB RevA.3 미실장 PCB 5장 주문 완료. 배송 포함 PCB 실결제액과 도착 예정일은 미확인이다. 12/18은 수령 목표다. [12/08 발주 기록](../progress/2026-12-08_progress.md)

**12/07 견적 비교.** 국내 부품 주문을 확인했고 PCB 제작업체로 JLCPCB를 선택했다. [견적 비교](../progress/2026-12-07_progress.md)

**12/03 RevA.3 발주 준비 완료 · 주문 전.** J7·J8은 24 AWG로 각 450 mm 직접 조립한다. J10은 내부 고정·무전원 착탈을 전제로 보유 26 AWG로 짧은 벤치 케이블을 만든다. 디바이스마트 17종과 K1 전선의 국내 배송 포함 예정액은 43,633원이다. JLCPCB 기판 5장과 한국 배송 견적은 US$13.25다. [12/03 마감과 발주 순서](../progress/2026-12-03_progress.md) · [예비분 포함 최종 구매표](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_DeviceMart_Cart_2026-12-03.xlsx)

**12/02 현재.** RevA.3의 J9·J10과 C9, 외곽 동박 이격 0.50 mm를 반영한 기본 PDF와 제조 ZIP을 대조했다. 쉴드 43자리·차체 10종의 한 세트 수량표를 작성했다. 다음은 U2 1개 국내 도착일과 450 mm 감지 하네스 2개 제작 납기 확인이다. 집에서는 C7·J10 보유량과 CAN 하네스 길이, 링 단자·분기와 모듈용 100 nF 패키지를 확인한다. 제작업체 미리보기에서는 외곽 70 × 57.5 mm, 도금홀 141개와 비도금홀 6개를 대조한다. J10의 전제는 차체 내부 고정 배선과 무전원 착탈이다. [12/02 마감과 재개점](../progress/2026-12-02_progress.md) · [발주 수량표](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_Order_BOM_2026-12-01.xlsx)

**11/27~28 마감.** RevA 회로 부품 40개 풋프린트 지정·배치와 양면 배선, 필터 13개 부품 재배치, 아랫면 GND 면을 마쳤다. 최종 PCB의 DRC·미배선·회로도 대조 오류가 각각 0건이다. ChatGPT 독립 검토 답변을 받았다. 기존 GND 면의 외곽 0.0005 mm를 확인했고, 복사본의 0.50 mm 재채움은 DRC 0건이다. [검토 대조](../../assets/logs/pcb_design/2026-11-28_filter_relayout/external_review/review_check.md) 보호 분기 결정, 1:1 적층·하네스 확인과 제조 파일 대조가 발주 전에 남아 있다. 11/30 회로 판단, 12/04 발주는 조건부다. [11/27~28 쉴드 마감](../progress/2026-11-28_progress.md#112728-마감) · [검토 자료](../../assets/logs/pcb_design/2026-11-28_filter_relayout/external_review/README.md)

**11/28 모니터 쉴드 필터 재배치 적용.** R1~R6, C1~C3, TP3~TP6의 위치 또는 방향을 바꾸고 B.Cu에 공통 GND 면을 채웠다. 필터에서 ADC 헤더까지 왼쪽 온도는 51.03 → 21.91 mm, 왼쪽 전류는 43.52 → 34.85 mm, 오른쪽 전류는 44.31 → 25.75 mm다. 오른쪽 온도는 8.66 mm다. 재배선 후 미배선·DRC 위반·회로도 대조 오류는 각 0건이다. [기능별 배치 전후 PDF](../../assets/logs/pcb_design/2026-11-28_filter_relayout/after/exports/TMR_Monitor_Shield_RevA_functional_placement_review.pdf) · [전체 배선 PDF](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/TMR_Monitor_Shield_RevA_routing_review.pdf) · [검사와 비교 원본](../../assets/logs/pcb_design/2026-11-28_filter_relayout/README.md)

**11/28 당시의 다음 확인.** 시제품 발주 전 MCU-230 모듈의 1×6 핀열·높이와 하네스 탈착 여유를 1:1로 대조한다. 양산 출력 검토 및 시제품의 ADC 변동·채널 간 영향 측정은 후속 작업이다.

**11/28 모니터 쉴드 배선 완료.** 남은 21건을 연결했다. 전체 미배선·DRC 위반·회로도 대조 오류 각 0건, 활성 22개 네트의 94개 패드 연결 확인. 다음은 1:1 장착·커넥터 방향·제조사 규칙과 제조 출력 검토다. [전체 배선 검토 PDF](../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_routing_review.pdf)

**11/28 오른쪽 전류 ADC와 시험점.** R2.2·C2.1·TP4.1·CN7-36(PC1)이 하나의 구리 경로로 이어진다. J4.2와 필터 C2.2도 기존 GND에 연결했다. [전류 배선 확대도 6~7쪽](../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_current_routing.pdf)

**11/28 오른쪽 전류 센서 출력.** J4.3 → R2.1 배선 42.66 mm와 관통 비아 하나를 확인했다. [전류 배선 확대도 5쪽](../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_current_routing.pdf)

**11/28 왼쪽 전류 센서 입력.** J3.3(VIOUT) → R1.1과 R1.2·C1.1·TP3.1·CN7-38(PC0)의 구리 연결을 확인했다. C1.2·J3.2의 GND도 아랫면에서 C6.2를 통해 CN7-20과 이어졌다. CN7-16에서 J3.1까지 3.3 V 전원선을 연결해 J3 세 핀의 PCB 배선을 확인했다. [센서 출력 1쪽 · ADC 배선 2쪽 · GND 귀환 3쪽 · 3.3 V 전원 4쪽](../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_current_routing.pdf)

**11/28 쉴드 전단·후단 ADC.** 전단(U2.3·R11.1·CN7-32)과 후단(U2.6·R16.1·CN7-34)이 각각 윗면 구리로 이어진다. 후단은 윗면 경로 37.55 mm를 선택했고 신호 비아는 0개다. R11.2·R16.2는 한 비아를 통해 아랫면 GND와 CN7-20으로 이어진다. ERC 오류·경고, DRC 위반, 회로도 대조 오류는 각 0건이었고 이 단계의 미배선은 32건이었다. V_SENSE_EN은 U1.1(감시기 출력)에서 U2.1(SEL1)과 U2.4(SEL2)까지 연결됐다. 제작 후 스위치가 열릴 때의 ADC 전압과 방전 시간도 확인한다. [전단 3쪽 · 후단 4쪽 · 풀다운 GND 5쪽 · 스위치 제어 6쪽](../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_voltage_routing.pdf) · [진행 기록](../progress/2026-11-28_progress.md)

**11/27 쉴드 전압 감지 신호선.** J7.2에서 R7·R8을 거쳐 전단 분압점까지, J8.2에서 R12·R13을 거쳐 후단 분압점까지 배선했다. 두 분압점은 각각 R10·R15를 통해 U2 입력으로 이어진다. KiCad 검사에서 10개 네트의 지정 패드 연결을 확인했다. ERC 오류·경고, DRC 위반, 회로도 대조 오류 모두 0건이며 전체 미배선은 40건이다. 아랫면에서 J7.1은 C5.2로, J8.1은 C6.2로 연결했고, 두 곳에서 CN7-20까지 구리가 이어진다. R1·U2·C8은 기존 위치를 유지했다. 이 단계까지 두 ADC 출력과 스위치 제어가 미배선이었다. [전압 감지 배선 확대도](../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_voltage_routing.pdf) · [검사 결과](../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/reports/design_review.json)

**11/27 일정 운영.** BOM 40행을 대조했다. 전압 감지 헤더 J7·J8을 USB 반대쪽 가장자리에 가배치했다. 두 자리 모두 상부 개방이며 24 AWG 전선 한 가닥을 USB 반대쪽으로 넘겼을 때 간섭이 없었다. PA 입고 후 두 하네스를 꽂고 각각 탈착을 확인한다. [윗면 배치도](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/TMR_Monitor_Shield_RevA_placement.pdf) 다음 집 작업은 11/28 소켓·하네스·보유품 실측, 다음 일정 판정은 11/30 회로 확정과 12/04 발주 가능일 점검이다. 아래 ADC 장시간 실습은 12/08로 배정했다. [마일스톤 현황](../plans/2026-11-27_TMR_Milestone_Deadlines_ko.md) · [실물 확인표](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/BOM_Bench_Check_2026-11-27_ko.md)

**11/27 · 실물 계측과 시뮬레이션.** TMR이 Gazebo에서 벽 뒤 목표 P05에 도착했다. Nav2는 4.30 cm, A* 경로·AMCL 위치 보정·PPO 속도 제어는 두 번 실행해 8.49 cm와 8.10 cm 오차였다. 세 회차 모두 장애물 접촉 0회와 2초 이상 정지를 확인했다. 기본 주행은 Nav2다. 노트북에서는 ELEC-01 보호 회로를 검토한다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 상태 B의 60초 수신은 12/08, TIM2 중단·재시작은 12/09 집 작업으로 배정했다. [7채널 벤치 실측](../verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [결과·실패 회차·재현 명령](../verification/48_Simulation_Gate02_2026-11-24_ko.md)

**집 벤치 종료.** 직전 상태 B에서 CubeIDE Terminate 후 NUCLEO USB 분리를 확인했다. ESP32는 만능기판에서 분리돼 있다. 배터리와 외부 전원 두 2핀은 이 USB 벤치에서 사용하지 않았다. [11/27 배선·재개 기준과 이유](../progress/2026-11-27_progress.md)

**11/24 SIM-06 · 세 채널 모의 요청.** 세 채널 감시기에 `/tmr/sim/check_drive_sensors`를 추가했다. 도메인 78에서 최근 유효 표본 세 개는 통과했고, 전압·전류가 최근이며 유효해도 온도가 오래됐거나 무효이면 보류됐다. 유효한 온도가 돌아왔을 때 다시 통과했다. 사용자도 도메인 77에서 온도 STALE에 따른 요청 보류를 확인했다. 후속 조회에서 전압과 전류는 모두 FRESH valid=true였다. 사용자는 같은 회차에서 유효 온도 표본을 다시 발행했을 때 통과 복귀도 확인했다. [실습 순서](../../05_ROS2_Integration/README.md#세-채널로-모의-주행-요청-판정)

**11/24 오후 노트북 · SIM-06 모의 주행 요청.** `watch_voltage_state`에 전압 표본을 평가하는 `/tmr/sim/check_drive_request`를 추가했다. 도메인 78에서 최근 유효 표본은 통과, 표본 부재·무효·유효 표시 누락·1.5초 이상 경과는 보류, 새 유효 표본은 다시 통과했다. 사용자도 도메인 77에서 유효 표본 발행 중(0.328초) 통과, 발행 중단 후(11.554초) 보류를 확인했다. 사용자는 무효 표본 발행 중 요청 보류, 감시기 재시작 없이 새 유효 표본으로 바꾼 뒤 새 요청 통과까지 확인했다. 이어 왼쪽 모터 전류 0.50 A 모의 표본을 도메인 78에서 발행·수신했다. 사용자도 도메인 77에서 0.50 A와 SIM·valid=true를 확인했다. 사용자는 같은 모터의 케이스 온도 모의 표본 25.0 °C도 수신했다. 도메인 78에서 전압·전류는 계속 발행하고 온도만 6회 뒤 중단하자 온도만 STALE이 됐다. 도메인 77 사용자도 전압 0.001초·전류 0.501초는 FRESH, 온도 1.501초는 STALE인 줄을 확인했다. 사용자는 온도 한 건을 보냈을 때 온도만 FRESH로 복귀한 뒤 약 1.5초 뒤 다시 STALE이 된 것도 확인했다. 도메인 77에서 사용자는 무효 온도 표본의 FRESH→STALE 전환을 두 번 확인했다. 전압·전류 표본은 둘 다 15분 이상 지난 상태였다. 감시기를 유지하고 Codex가 실습 발행기를 다시 띄우자 전압·전류가 FRESH인 상태에서도 온도만 무효가 되는 조건이 확인됐다. 재시험용 발행기는 종료했다. [세 채널 실습](../../05_ROS2_Integration/README.md#sim-06-온도-발행이-끊겼을-때의-세-채널-상태) [온도 실습](../../05_ROS2_Integration/README.md#sim-06-왼쪽-모터-케이스-모의-온도-한-표본) [전류 실습](../../05_ROS2_Integration/README.md#sim-06-왼쪽-모터-모의-전류-한-표본) [세 터미널 실습](../../05_ROS2_Integration/README.md#모의-주행-요청-시-전압-표본-확인)

**11/24 오후 노트북 · SIM-06.** `watch_voltage_state`가 설치된 ROS 2 패키지에서 11.82 V 표본의 `valid=false`와 발행 중단을 차례로 확인했다. 사용자는 도메인 77에서 무효 표본의 FRESH(0.000초) → STALE(1.597초)과 유효 표본의 FRESH(0.001초) → STALE(1.582초)을 확인했다. [실행 방법](../../05_ROS2_Integration/README.md#최근에-도착한-무효-표본-확인) · [도메인 78 검증 로그](../../assets/logs/ros2/2026-11-24_tmr_sim06_voltage_validity/transitions.log)

**11/24 집 벤치 · PA4 단일 채널 G1 통과.** NUCLEO에는 `TMR_ADC_BENCH_ENABLED=1U`로 빌드·플래시한 펌웨어가 올라가 있다. 시험 당시 S0 잠금, S1 OFF, JP5 U5V, JP1 OPEN이었다. 사용자는 마무리할 때 배터리, 보드 외부전원 두 2핀, NUCLEO·ESP32의 USB를 모두 분리했다고 확인했다. PA4(A2)는 `3V3 → 9.95 kΩ → 중간점 → 11.82 kΩ → GND`의 중간점에 연결되어 있다. 3V3 레일 실측은 3.31 V, 이 상태에서 사용자가 보고한 입력은 1.797 V다. 아래 11/23 A11 항목은 배선 준비 당시의 기록이다.

세 입력의 A13 평균은 0.7 mV에서 3.63, 1.512 V에서 1872.35, 1.797 V에서 2224.42 counts였다. A14에서는 같은 1.797 V 입력에서 ST-LINK 포트를 PC 쪽에서 약 4초간 닫고 재개했다. 82.026초 CSV에 유효 표본 732개를 기록했다. 마지막 수신 1.508초 뒤 `STALE`, 포트를 다시 열고 초기 버퍼를 비운 뒤 첫 새 표본에서 `FRESH`를 확인했다. 시험 후 PC 기록기는 종료됐고 보드는 ADC 벤치 모드다. [세 입력 CSV](../../assets/logs/mvp_measurements/2026-11-24_a13_pa4/) · [A14 수신 CSV](../../assets/logs/mvp_measurements/2026-11-24_a14_pa4/adc_receipt.csv) · [그래프](../../assets/logs/mvp_measurements/2026-11-24_a14_pa4/adc_freshness.png) · [PC 기록기](../../04_PC_Serial_Control/tools/record_adc.py)

**11/23 집 A11 · NUCLEO 전원 분기 대조.** 사용자가 앞선 #2 보고를 정정하고 [기존 전원도](CURRENT_MVP_OPERATION_RUNBOOK_ko.md#전원-기준)와 일치한다고 확인했다. NUCLEO의 2핀은 XL4015 #1 보드 전원 분기이고, #2는 엔코더·S0-B 감지용 AUX5V다. 사용자가 읽은 `47035VVT`는 [7/10 #1 원본 사진](../../assets/photos/power_bringup/2026-07-10_04_xl4015_01_output_5v03.jpg)의 두 커패시터 윗면에 보이는 세 줄 `470 / 35V / VT`와 일치한다. [벅 교정 로그](../../02_Hardware_Validation/02_Buck_Converter_Calibration_Log.md#no-load-output-calibration)는 #1에 470 µF·35 V 후보를 기록했다. 분기 대조 후 사용자가 XL4015 #1 출력 0.00 V를 측정하고 NUCLEO·ESP32의 외부 2핀을 모두 분리했다. 마지막 보고는 S0 잠금, S1 OFF, 배터리 분리, NUCLEO `JP5=U5V`, `JP1=OPEN`이다. 아직 USB 인가 보고는 없다. A2와 CN6 GND 두 자리는 비어 있었고 저항은 11.82 kΩ와 9.95 kΩ, 직렬 양 끝은 21.7 kΩ였다. 다음은 전원을 분리한 채 분압기 양 끝을 3V3·GND에 연결하는 단계다. A2는 중간점 전압을 실측한 뒤 연결한다.

**이전 인계 · 11/23 종료 시점.** Nav2 바퀴 모드에서 5경로 × 4시드 모두 도착·정지했고 장애물 접촉은 0회였다. EKF 모드로 벽 우회 경로 P05를 별도로 재현했다. 모의 전압의 발행 중단·재개는 확인했고 값의 유효 판정은 다음 실습이다. 집에서는 PA4와 VREFINT 두 채널을 폴링해 세 입력에서 구분을 확인했다. 다음은 타이머 트리거·DMA 버퍼와 오류 판정 설계다. [PA4·VREFINT 실측](../verification/49_PA4_VREFINT_Bench_2026-11-25_ko.md) [11/23 시험 기록](../progress/2026-11-23_progress.md) · [11/24 실측과 재개점](../progress/2026-11-24_progress.md)

**이전 실습 · 2026-11-22.** SIM-04 가상 LiDAR가 정면 1.000m 벽을 0.999870m로 측정했고 사용자가 RViz에서 정렬을 확인했다. NAV-01 임시 방과 도메인 85의 고정 지도를 연결하고 AMCL을 초기화했다. 약 0.396m 전진 후 AMCL 갱신, 지도 기준 위치와 Gazebo의 약 6.3mm 차이, 정지 및 RViz 벽 정렬을 확인했다. 다음은 NAV-02에서 TMR의 첫 Nav2 목표 이동이다. [11/22 실습 기록](../progress/2026-11-22_progress.md)

**이전 실습 · 2026-11-21.** Ubuntu의 TMR 시뮬레이션에서 전진·후진·좌우 제자리 회전과 명시적 정지를 확인했다. 사용자 실습 종료 TF는 `odom → base_footprint` yaw −7.110°, `base_link → laser_frame` (0.065, 0, 0.045)m·회전 0이었다. 가상 LiDAR는 이 임시 장착 위치를 사용한다. [실행 안내](../../05_ROS2_Integration/README.md) · [11/21 기록](../progress/2026-11-21_progress.md)

**이전 실습 · 2026-11-20 Ubuntu와 Nav2:** Ubuntu 24.04.5에서 ext4의 TIL 개발 브랜치 `agent/dual-encoder-bringup`을 열었다. ROS 2 Jazzy·Gazebo Harmonic 8.15.0·Nav2 1.3.14로 제공 TurtleBot3 예제의 자동 목표 이동 2회를 확인했다. GUI 회차에서 Gazebo 모델이 0.815 m 이동했고 목표점까지 최종 거리는 0.198 m였다. 사용자가 RViz의 지도·LiDAR 표시와 직접 지정한 `Nav2 Goal` 이동을 확인했고, 사용자 실행 로그에 `Goal succeeded` 다섯 건이 있다. [11/20 진행 기록](../progress/2026-11-20_progress.md#ubuntu-ros-2-환경과-turtlebot3-목표-이동-확인)

**SIM-02 첫 모델:** SIM-01 토픽·TF 규약에 맞춰 `tmr_description`을 작성했다. 실측 3.25kg·약 233mm와 이동량 등가 반지름 21.48mm를 사용하고 차체 외형·센서 위치·관성 가정을 기록했다. Jazzy에서 빌드·URDF 파싱·두 관절 상태와 다섯 TF·RViz 렌더링을 확인했다. 사용자가 모델 방향을 확인했고, SIM-03의 평지 주행 결과는 위 11/21 기록에 있다. [모델과 실행 안내](../../05_ROS2_Integration/README.md#rviz에서-모델-열기) · [시작 프롬프트](NEXT_SESSION_START_PROMPT.md)

11/18 계획 당시 첫 실제 ADC 기록(A11~A14)은 보유 NUCLEO-F446RE, 허용 범위의 저전압 시험 입력·임시 배선, 시리얼 연결로 진행한다. 핀과 입력 조건 확인 후 입력 변화에 따른 raw·시간/순번을 PC CSV로 남긴다. 측정용 Shield 제작 전 별도 실물 작업으로 진행할 수 있다. Ubuntu·가상 로봇·Nav2 및 PCB 설계는 이 시험과 독립 착수한다.

검증·실물의 마지막 보고와 구동 조건은 아래 MVP 인수 이력에 남긴다. 이번 작업 블록에서 로봇 실물 시험·펌웨어 빌드 및 플래시는 수행하지 않았다.

Previous checkpoint: **2026-11-20 비실물 검토 결과 — 검증 판정 보존, 실행 우선순위는 상단 결정이 대체**.

## 직전 재개점 — MVP 마감 이력; 위 사용자 결정으로 실행 중단

**MVP 증거 대조 · 2026-11-20:** [통합 결과46](../verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md)에 부품/선재 식별, 퓨즈·코일·옵토 계산, 저장 ERC와 기존 시험 근거 대조를 완료했다. 현재 소스27개에 대한 검사 입력29건의 해시가 이전 검사와 일치한다. 상위9 PASS·4 PARTIAL, T004/T005A 정상 기능 PASS 유지. 남은 것은R1 전체 보호협조 수용,R2 clamp stress 근거,R3 T002/T003 기록 수용,R4 엔코더 전기적·실제 정지 증거다. 자료 부족을 시험 미수행으로 바꾸거나 같은 부품/정상 동작을 재확인하지 않는다. 사용자 결정대로 기존 선행을 모두 닫은 뒤 촬영한다. 배선 길이/길이 기반 전압강하 검토는 제외했고, 후속 열·전류·T006을 새 필수로 복원하지 않는다.

- **완료 근거 재사용:** S1 DC32V50A 수용 PASS, F1 FHAC0002ZXJ30A/F2 FHAC0001ZXJA20A 확인,257/287 공통 각인 확인,K1 양쪽12AWG 및 손당김 미분리. 같은 모델·사진·굵기·도통 재질문이나14AWG 오인에 따른 구매는 없다.
- **실물 최신 보고:** A 연결/B 미연결, 사용자는 S2를 누르고 대기한다고 보고했다. 이후 S0 잠금→S1 OFF→배터리 분리를 안내했지만 완료는 미보고다. 전원 분리됐다고 가정하지 않는다. USB/LA는 이전 분리 지시 후 변경 보고 없음.
- **실행 경계:** 한정 관측 예외는 미채택 종료. 기존 T001→T002→T003→T-MOTOR-003 잔여→T007 순서를 따른다. 현재 남은 설계/기록 수용을 생략하고 촬영부터 시작하지 않는다.
- **정지 목표:** 실제속도≤0.10m/s,정지≤1초,잔여이동≤10cm는 채택 완료.120fps 설정은 사용자 보고이며 실제 영상은 없다. 공중 궤도 이동과 지상 차체 이동을 구분한다.
- **반복 금지:** T002 독립 단선/복구와T003 전압은 이미 수행됐다. 원시 기록 부족은 수행 부재가 아니다. T004/T005A 및 A/B 기본 구동·소음 근거를 재사용한다. 오실로스코프 이용 불가도 알려진 사실이다.
- **범위:** PCB/ADC/IMU/CAN/RTOS/Ubuntu/Nav2는 원래MVP 선행 아님. 이번 코드/CAD 변경·실물 작업·빌드/플래시·Git원격/Notion/Calendar 게시 없음.

## 과거 재개점 — 아래 내용은 당시 상태이며 위 현재 안내가 우선

Last updated: **2026-11-19 — T005A 여섯 정상 동작 근거 대조·수용 범위 변경안 작성 / 사용자 검토 전 / 상위9 PASS·4 PARTIAL**.

## 이전 재개점 — 2026-11-19 수용 변경안 제안

- **최신 완료:** [결정 기록44 §8](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)의 부하 진단을 사용자 수행/보고로 종료했다. UT210E, 저항 실측9.95kΩ(공칭10kΩ·±1%·1/4W). 초기 S1 ON/S0 잠금·S2 미조작5초0.1mV/30초0.0mV, S2 후5초12.57V, S0 후5초200mV/30초5mV. [사용자 보고 전사 JSON](../../assets/logs/mvp_closeout/2026-11-19_loaded_rail_diagnostic/observations.json). 같은 진단·저항 식별/측정을 반복하지 않는다. 전체 T005A PASS와 구분한다.
- **현재 실물:** 사용자 “전원 분리·저항 제거 완료”. S1 OFF/배터리 분리, USB·LA 분리 유지, 임시 저항 제거. 종료 절차상 모터 전력4선은 분리·절연 유지이며 재연결 보고가 없다. K1/87→B+, GND바→B−는 유지한다. 다음 작업에서 모터가 연결돼 있다고 가정하지 않는다. 종료 후 전압은 따로 측정하지 않았다.

- **최신 완료:** 사용자가 “제안한 성능 목표 채택”으로 답했다. 실측 속도≤0.10m/s, 정지시간≤1.0초, 잔여 이동≤0.10m를 제한된 저속 시험의 목표로 정본 요구사항24·시험 계획06에 반영했다. **정지 목표 미정은 해소, 실물 시험은 미완료**다. [결정 기록44](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md). 공중 궤도 이동과 지상 차체 이동을 구분하고 측정 불확도를 포함한다. 목표 채택을 다시 묻지 않는다.
- **다음 한 결정:** [기록44 §9](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)의 T005A 수용 범위 변경안 사용자 검토. 여섯 정상 동작 항목의 근거 대조는 완료했다. 시험한 정상 구성의 공급 차단·PWM0·무자동 재출발을 한정 PASS로 수용하고, 수치 rail-off/잔류 에너지 수용은 OPEN으로 분리하자는 제안이다. **기존 필수 조건을 좁히는 변경이며 미채택**이다. V_RAIL_OFF_MAX 값이나 정본 합격 조건을 아직 변경하지 않았다. T005A PARTIAL/T007 BLOCKED 유지. 같은 자료 대조·부하 진단을 반복하지 않는다.

- **가장 최근 정정:** **+버스바→K1 30번은12AWG, K1 87번→MDD10A B+도 중간 접속 없는12AWG**로 사용자 확인됐다. 새 배선 변경이 아니다.280756-4 지정 도체 범위12–10AWG에 포함되므로14AWG 불일치 지적과 이에 따른 선재/단자/압착기 추가 구매·교체 요구를 철회한다. 기존 손당김 미분리 보고는 보존하고 반복하지 않는다. [상세 §9.9](../plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md). 굵기/중간 접속을 다시 묻지 않는다.
- **손당김 확인 기록 완료:** 기존 K1 압착 후 손으로 당겨도 분리되지 않았다는 사용자 보고는 보존한다. 앞선14AWG 적용은 위 양쪽12AWG 확인으로 정정한다. 오늘 새 시험이 아니며 동일 확인·사진·공구 식별을 반복하지 않는다. 전체 압착 인증으로 확대하지 않는다.
- **진단 전 구성 확인:** 사용자는 공부 기간 로봇/배선을 건드리지 않았다고 보고했다. 기존 장착/배선 증거는 재사용한다. 이후 위11/19 진단에서 임시 부하 연결·모터 전력4선 분리와 종료를 사용자 보고로 반영했다. 펌웨어 변경이나 새 보드 readback은 없다.
- **앞선 안내 정정 이력:** 기존9/27·10/2의1kΩ 무전원 방전 근거를 누락하고10kΩ 준비를 자동 필수로 안내한 지시는 철회했다. [계획 §9.11](../plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md). 이후 목적/조건/한계를 명시한 기록44 §7의 다른 전원 조건 진단을 진행해 §8에서 종료했다. 과거 방전이나 이번 부하 진단을 반복하지 않는다.
- **기존 영상 검토 완료:**10/24 카메라 원본의 두 S0 구간16개 표본을 확인했다. 손 가림으로 정확한 작동 시각을 특정하지 않았다. 기능 근거는 재사용하고 정지시간/거리 PASS로 확대하지 않는다. [검토](../../assets/logs/mvp_closeout/2026-11-19_s0_video_review/README.md). 이후 목표 채택과 부하 진단은 위 최신 기록을 따른다. 같은 영상 검토·방전·단일 모터 시험을 반복하지 않는다.
- **이번 진행:** K1 양쪽12AWG 확인으로 현재 구성 정정 완료. 앞선14AWG 기반 후보962835-3/교체 수량 검토는 과거 이력이다. 현재 이 오류에 근거한 추가 구매는 요구하지 않는다. 기존 배선·상위9 PASS·4 PARTIAL 유지.
- **이전 판정 유지:** MVP-001/004/009 응답·PWM 신호, MVP-002 ESP 단일 명령 경로, REQ-POWER-003 보드 전원 규칙 PASS. buck 부하 시험 수행/기록은 확보했고 사용 수용 CONDITIONAL PASS, 상위 MVP-003 PARTIAL 유지. 후속 전류·온도를 이번 필수로 복원하지 않는다.
- **검사:** P04A/P04B·T004복원·7/9CSV와19kHz SR해시 대조. 옛 정적 reason/age는512!=384 FAIL 보존(전제 낡음); 현행 저장 C의 `test_distance_control_candidate.py --saved` PC 모의 실행 PASS. MCU 빌드/플래시·새 실물 증거 아님.
- **범위 정정:** PCB는 애초에 기존 MVP 밖이다. ADC·IMU 기능·CAN·RTOS·LL·Ubuntu/Nav2도 MVP 마무리 선행 조건이 아니다. 11/18 전체 확장 계획은 보존하며 현재 실행 우선순위에서 분리한다.
- **재사용:** 기본 주행/정지·count/CPS·1m·장착/배선 사용자 확인·149초 시연·11/5 외부 계측 근거. 새 영상/1m/완료 실습을 자동 반복하지 않는다.
- **핵심 미결:** T005A 전원 차단 수용·T007 정량 정지 실측·엔코더 전기적 수용. 정지 성능 목표는 위 기준으로 채택 완료. K1 도체 굵기 불일치는 해소됐고 전체 접속부 인증과 구분한다. 오실로스코프 이용 불가를 DMM/LA의 아날로그 파형 검증으로 대체하지 않는다.
- **일정:** 11/19 근거 감사·필요 측정,11/20 보완/재검증·최종 인수. 각5~7h는 제안이며 실물 가능/장비/기준 충족 조건부다. Calendar의 기존 시간/일정은 아직 변경하지 않았다.
- **경계:** 사용자 실물 부하 진단/종료 보고를 반영했다. MCU 빌드/플래시·새 모터 구동·구매·영구 CAD/펌웨어 변경·외부 게시 없음. T005A PARTIAL/T007 BLOCKED·전체MVP 미완료 유지. [11/19 기록](../progress/2026-11-19_progress.md).


## 이전 재개점 — 전체 세부 계획 사용자 검토

- **첫 행동:** [세부 설계부터 최종 완성까지의 계획 v0.1](../plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md)을 사용자와 검토한다. §2 완료 범위 → §4 요구 → §6 결정표 → §7 전기 설계 → §14 작업량 → §16 검토 항목 순서다.
- **사용자 요청:** 이미 알 수 있었던 조건을 계속 후속으로 추가한 원인을 지적하고, 최종 단계까지의 작업 전체를 먼저 계획 문서로 작성하라고 했다. 새 실행 지시가 아니다.
- **계획 내용:** 첫 실제 ADC→PC 데이터와 전체 계측 PCB 완성·CAN/RTOS/LL·가상/실물 Nav2를 구분하고 선행 조건·완료 기준·미결 결정 기한을 연결했다. 기존 필수 후속 목표 유지, RL/영상 AI는 선택이다.
- **시간:** 별도 일정 없는 날5~7시간은 사용자 보고다. 기존11/17의1~2시간/날짜와 새 노력 추정을 동시에 확정 일정으로 쓰지 않는다. 검토 뒤 날짜를 재배치하며 Calendar는 아직 변경하지 않았다.
- **핵심 미결:** 확장3.3V 목표와 현재 CAD STM_3V3 공급 차이, 감지선 보호/하네스·기준계/전원 전이 장비·기존 인수 경계를 결정표에서 다룬다.
- **경계:** 계획만 작성. CAD/BOM/PDF·펌웨어·실물·부품 구매·OS 설치 없음. Git/Notion/Calendar 새 게시 없음. MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·ADC NOT TESTED 유지. [11/18 기록](../progress/2026-11-18_progress.md).

## 이전 재개점 — Ubuntu 전환 준비와 Nav2 시뮬레이션 병행

- **첫 행동:**11/19 Windows에서 외부 백업·복원, 암호화/복구 정보·설치 USB·실제 축소 가능량을 점검. 조건 충족 시11/20 사용자 듀얼부팅 설치를 권고한다. 현재 설치/분할 실행 없음.
- **사용자 정정:** 별도 SSD 재사용이 아니라 같은 노트북 내부 저장장치를 약 절반 나눌 계획, 시점 미정.11/17 조회는 WD Blue SN5000 1TB GPT/C:여유약773GB. BitLocker 조회 접근 거부로 상태 UNKNOWN.9/8의256GB/별도500GB는 과거.
- **[새 계획](../plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md):** Ubuntu24.04/Jazzy/Harmonic 제안→로봇/토픽·TF→가상 IMU/LiDAR/odom→Nav2 기준선→선택적 가벼운 RL.11/19~12/2 상세 작업,12/3 gate 이후RL 조건부.11/17~18 기존 일정 유지.
- **센서 상태:** 외부 계측 관측은 있지만 내장 전류/전압/온도 ADC 연속 정량 경로, 실물 IMU 데이터·LiDAR는 미완료. mock/replay와실측을 구분한다. 현재 PWM 매핑을 물리 속도 제어 완료로 취급하지 않는다.
- **전기 병행:** 보유24AWG는 실리콘 피복 연선(사용자 보고), 새 케이블 길이·외경·정격/최종 커넥터 미정. 보호 Rp는 합선 판별이 아닌 전류 제한.0.118W지속 단락/설치 정격은 확인, TCR는 오차 상한이 작으면 종료; 별도 온도 실습 자동 추가 없음.0.6W저TCR/1W난연 제품군은 비교 후보이며 퓨즈 선택·최종 품번·CAD/BOM 미반영.
- **반복/경계:** 기존 B/03_15 완료 자료 반복 안 함, C실행 생략 유지. 수기 전체 완료 미보고. MCU빌드/플래시·실물 없음. MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·TMR-04 NOT TESTED. NotebookLM 별도.
- [11/17 기록](../progress/2026-11-17_progress.md) · [감사/게시 영수증](../../assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래는 과거 재개점이다.

## 이전 재개점 — 감지선 설치 조건과 보호 저항 정격

- **첫 행동:** J7/J8 두 감지 분기의 출발점·편도 길이·전선 굵기·커넥터·접속부 고정/절연 조건표를 만들고 미정을 제안/질문으로 구체화한다. 이미 사용자 보고는 모두 미정이다. 보유 전선을 선정값으로 가정하지 않는다.
- **다음:** 출발점2.2kΩ/±1%/0.5W급 이상을 검토 출발값으로 부품의 허용 전력·온도 디레이팅·전압·펄스·TCR를 대조 → 정상 환산비/오차 예산·보드 입구 보호/전원 전이 → 승인된 변경만 CAD/BOM에 적용.
- **완료 근거:** B Retry01 CSV260,008행,2kHz/200개 평균에서3.012779→0.234124mV, 평균 차이5mV. 사용자 편향 잔류 이해 보고. C는 이해 보고 후 실행 생략으로 종료, 실행 PASS 아님.
- **03_15:** 보호/무보호 각각150,023행0~15ms CSV/회로/워크북 확보. 약9ms 공급7.26612mA 대8.00014A, R7전력0.116152W 대무보호R6전력64.0023W. R6/S2각1Ω은 가상값. 사용자는 단락 전류/발열 부담과 보호 목적의 이해를 보고했다. 실제 온도/손상/보호 시험은 아니다.
- **저장 복원:** 무보호 워크북은 사용자 저장 확인. 보호 워크북 마지막 탭은 잘못된 저장본을 백업하고8개 보호 신호로 재구성했다. 새 실행이나 과거 커서 원본의 완전 복원이 아니다. 과거 탭은 각 당시 회로 조건이라 현재 실습에는 마지막15ms TRAN을 사용한다.
- **근거 문서:** [설계31](../../09_Electrical_Design/31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md)의 ST Drone v0.97 p65/UM2197 Rev3/AN2834 Rev10은 분압·ADC의 제조사 사례다. 우리 TPS/TMUX/Rp 전체 조합 검증을 대신하지 않는다.
- **반복 금지:** 완료한 B/03_15를 자동 재실행하지 않고 C/새 FFT·HTML·추가 잡음 실습을 추가하지 않는다. 전체 수기 완료는 미보고다.
- **경계:** 실물11/5 전원 분리 보고, MCU 빌드/플래시·실물 없음. 새Rp 제작 CAD/BOM 미반영. ADC수집/평균은 후보, 실제 잡음/보정·전원 전이/고장 보호 미검증. MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·TMR-04 NOT TESTED. NotebookLM 별도.
- [11/15 진행](../progress/2026-11-15_progress.md) · [최신화/게시 영수증](../../assets/logs/pcb_design/2026-11-15_battery_adc_closeout/README.md). 아래는 과거 이력이다.

## 이전 재개점 — B의 목적·결론 연결부터

- **마지막 사용자 상태:** “노이즈 만들어서 시뮬레이션 실행한 거 무슨 의미인지 모르겠어”라고 말했다. 평균은 가정한 무작위 흔들림을 줄이고 일정한 5mV 오차는 남긴다는 목적을 다시 설명한 뒤 사용자가 마감을 요청했다. 이해·수기 완료로 처리하지 않는다.
- **첫 행동:** 이미 확보한 B 결과를 이용해 정답 VADC → 가상 잡음 → 200개 평균 → 5mV 잔류의 관계를 짧게 연결한다. 새 실행/모델/HTML을 먼저 만들지 않는다. 사용자가 진행하면 기존 C(주기성 감쇠·alias)의 질문·관측값·종료 기준을 먼저 제시한다.
- **A 근거:** 12.6→12V 입력, 사용자 1τ 관측1.81131V/수기1.811226783V. C2와1µs 하강을 포함한 계산1.811313642V와 정합. 사용자 CSV/워크북과 100Hz·1kHz·2kHz/100ms 블록 평균 후처리를 확보했다. A 재실행 시 TRAN 첫 칸5m을 안내값5u로 고쳐야 하나, 저장 CSV 최대 간격5.1µs여서 기존 후처리는 유효하다.
- **B 근거:** `.tran 50u 10 0 50u`, CSV260,008행. 실제 CSV를 2kHz/200개로 처리해20,000표본/100블록을 얻었다. 표준편차2.995477mV→0.221188mV, 두 신호 평균 차이5mV. [실습 안내 §13·14](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/README.md).
- **B 해석 경계:** V4 가상 Gaussian 변동을 B2에서 VADC 뒤에 더하며 B3=B2+5mV다. RC 잡음 필터 성능·실제 ADC 잡음·보정 성능·2kHz/200개 채택의 검증이 아니다. 별도 가상 HTML은 보조 자료이며 사용자 KiCad 결과와 구분한다.
- **남은 순서:** B 의미 확인 → 기존 C →03_15 감지선 단락 → 새 하네스·커넥터·보호 저항 정격 검토. 14장/37-2 완료 관측은 반복하지 않는다. 새 FFT/추가 잡음 실습을 자동 확장하지 않는다.
- **이번 게시 범위:** 이전 마감 후41-6~41-8 설명 자료, 설계30 보호 비교/03_15 안내, A·B 원본/후처리·재평가와 현재 자료 최신화. 출발점2.2kΩ은 검토값이며 CAD/BOM에 반영하지 않았다. 새 감지선 굵기·편도 길이·커넥터는 사용자 보고 “미정”이다.
- **유지 경계:** 실물11/5 전원 분리 보고, 이번 새 MCU빌드/플래시·실물 작업 없음. 실제 ADC 잡음·보정 잔차·전원 전이/고장 보호 검증 전. MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·TMR-04 NOT TESTED 유지. NotebookLM은 별도다.
- **마감 증거:** [11/14 진행](../progress/2026-11-14_progress.md) · [최신화/게시 영수증](../../assets/logs/pcb_design/2026-11-14_sampling_closeout/README.md). 외부 게시 완료 여부는 영수증의 검증 결과를 따른다.

## 이전 재개점 — B-5 평균 결과 해석/필기

- **확인:** 04_02_noise.csv/04_02_Noise_Average.wbk가 저장됐다. TRAN=`.tran 50u 10 0 50u`, VADC/VRAW/VRAW_BIAS. CSV260,008행/0~10초/최대50µs 간격. 전체행의 두 신호 차이5mV 확인. 회로는 B-3 검토 해시 유지다.
- **처리:** B 전용 analyze_noise_average.py로0.5ms 간격20,000표본→200개씩100블록을 계산했다. 중복 시간 표기18,000행은 유지하고 표본 시각마다 평탄 구간임을 확인했다. 사용자 원본 수정이나 추가 잡음 생성 없음.
- **결과:** VRAW 전체평균1.778548425V, VRAW_BIAS1.783548425V. 표준편차는 두 신호 모두2.995477mV→0.221188mV(약13.54분의1), 평균 차이는5mV 그대로다. 저장 VADC는 반올림된1.77851V다. [결과/표/근거 §13](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/README.md).
- **다음:** 첫100ms 블록1.77840735V/1.78340735V와 전체 통계를 연결해 흔들림 감소와 일정한 오차 잔류를 해석/필기한다. 사용자 수기·이해 완료는 미보고다. C/단락/품번검토는 이후이며 B 결과를 다시 가상 HTML 계산으로 대체하지 않는다.
- 실제 KiCad 저장 데이터 후처리이며 실물 잡음예산/ADC 구현은 미검증이다. 제작 CAD·실물·MCU·외부 게시 작업 없음.

## 이전 재개점 — B-4 사용자 TRAN·CSV

- **확인 완료:** 04_02의 B2=`v=V(/VADC)+V(/VNOISE)`/+핀VRAW/-핀0, B3=`v=V(/VRAW)+0.005`/+핀VRAW_BIAS/-핀0. B1/V4/기존 회로 유지. KiCad CLI SPICE 내보내기도 올바른 문장으로 나왔다. [근거](../../assets/logs/pcb_design/2026-11-14_sampling_average_practice/b3_saved_check.json). 실제 시뮬레이션은 미실행이다.
- **지금 사용자 작업:** [실습 안내 §12](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/README.md). 새 TRAN: 시간단계50u/최종10/초기0/최대50u/UIC해제. VADC/VRAW/VRAW_BIAS 세 파형을 표시하고 기준선 약1.778514V, 같은 잡음을 갖는 두 파형의5mV 차이를 관찰한다.
- **저장 예정:** 같은 폴더의04_02_noise.csv와04_02_Noise_Average.wbk. 생성/실행/관측 확인 전. 전체0~10초와 세 신호가 필요하다. 후속은 CSV 시간 간격·반올림·B3−B2=5mV 확인 뒤2kHz/200개/100ms 평균 비교다. A용 처리 스크립트에는 입력 계단 조건 검사가 있으므로 B에 그대로 쓰지 않는다.
- 준비된 HTML은 보조 자료다. 사용자 수기·이해/실물 잡음예산/ADC 구현 완료로 확대하지 않는다. 실물·MCU·외부 게시 작업 없음.

## 이전 재개점 — B-3 관측값 두 개 구성

- **확인:** 04_02의 V4=RANDGAUSSIAN, ts500u/td250u/stddev3m/mean0, +핀1→VNOISE/-핀2→SPICE0 연결 확인. 기존 배선/부품 설정 유지. 저장본 SHA-256은160d44d0b30977b89bdce007424178d801a49398ab52bbfd4e654faa7b010fe8. 이는 구성 확인이며 실행·관측 완료는 아니다.
- **지금 사용자 작업:** [실습 안내 §11](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/README.md). 기존 B1 심벌만 두 개 복제해 B2/B3를 만든다. B2 수식 `v=V(/VADC)+V(/VNOISE)`, B3 `v=V(/VRAW)+0.005`. 각 +핀→짧은선/라벨VRAW와VRAW_BIAS, -핀→SPICE0. 기존 B1/원회로와 V4는 유지한다. 수식으로 노드 전압을 읽으며 출력선들을 직접 묶지 않는다.
- **선택 이유:** 두 관측값이 같은 잡음을 공유하고 매 시점5mV 차이를 갖는다. 같은 시각/블록의 평균 차이도5mV여야 한다. 부품 잡음/실제 ADC 회로를 재현한 모델로 확대하지 않는다.
- **다음:** 사용자 저장본의 B2/B3 수식/핀/라벨과 B1/V4 유지 확인 → 사용자 TRAN/CSV →2kHz/200개/100ms 평균 후처리. HTML은 보조 자료다. 관측원 구성/TRAN/관찰 완료 미보고, 실물·MCU 작업 없음.

## 이전 재개점 — B-1 KiCad 복사본·고정 입력

- 사용자가 “실습 B 원래 진행하려던 방식으로 진행해봐”라고 요청했다. 직전 설명의 KiCad 구성/관찰 → CSV 평균 후처리 흐름으로 진행한다. [04 실습 안내 §9](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/README.md).
- **이번 사용자 작업:** 04_01 회로를 같은 폴더에 `04_02_Voltage_Noise_Average.kicad_sch`로 다른 이름 저장하고 V1 PWL을 `0 12 10 12`, V3를 `0 3.3 10 3.3`으로 변경한다. 나머지 부품/모델/배선 유지. 새 저장본은 아직 확인 전이며 Codex가 CAD를 직접 편집하지 않았다.
- **다음:** 두 PWL/기존 연결 확인 뒤, 정상 VADC에 한 가상 잡음을 공유하여 VRAW와 VRAW_BIAS(+5mV)를 만드는 관측용 모델 구성을 안내한다. 그 뒤 사용자 TRAN/CSV →2kHz/200개/100ms 평균. 실제 PCB 부품/실제 잡음 모델과 구분한다. 현재 TRAN/잡음원 상세값은 안내 전이다.
- 설치 KiCad10.0의 VTRRANDOM은 기본 RANDUNIFORM이다. 후속 Gaussian 설정 시 모델/파라미터를 확인한다. 준비된 B HTML은 독립 가상 표본 보조 자료이며 새 KiCad 결과가 아니다. A의 수기·이해 완료/B의 저장·관찰 완료를 추정하지 않는다. C/단락/보호품번은 이후다.
- [11/14 진행](../progress/2026-11-14_progress.md). 마지막 외부 마감은11/13의41-1~5 범위이며 이후 로컬 후속과 구분한다. 실물·MCU 작업 없음.

## 이전 재개점 — 실습 B의 도구 역할과 진행 방법

- **진행:** A의 실제 사용자 CSV 후처리와 첫/둘째 블록 설명 뒤 사용자가 “다음”을 요청했다. A의 수기·이해 완료까지 보고된 것은 아니다.
- **B 보조 자료:** [가상 잡음/일정한 오차 비교 화면](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/04_02_noise_model/review.html)을 준비했다. 12V 명목값, ADC 쪽 독립 가상 잡음 표준편차3mV, 일정한 오차+5mV, 2kHz/200개/100ms, 10초 모델이다. 실제 KiCad CSV나 부품 잡음 사양이 아니다. 수치 불변 관계와 브라우저 체크박스4조합을 확인했다. 사용자 관찰·필기·이해는 미보고다.
- **최신 질문:** 사용자가 HTML을 쓰는 이유와 KiCad 파형 관찰이 번거로운지 질문했다. KiCad는 TRAN/잡음 신호원과 파형 관찰을 지원하며, HTML은 균일 재표본·블록 평균 비교/표시용으로 선택했다. B의 가상 잡음 자료 제작을 KiCad 실습 완료로 취급하지 않는다.
- **다음 진행 기준:** 회로 모델과 시간 파형은 KiCad에서 사용자가 구성/관찰하고, CSV의 균일 수집·디지털 평균은 후처리로 연결하는 흐름을 권고했다. HTML은 보조 자료다. B의 KiCad 모델/회로 구성은 아직 미착수이며 C/단락 실습/보호품번 검토는 이후다. [실습 안내](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/README.md).

## 이전 재개점 — 37-4/40-2 통합 실습 A-3 평균표 해석

- **최신 사용자 관측:** C1근사1τ에서시뮬1.81131V,수기1.811226783V보고. 워크북커서55.61328617ms확인. C2/1µs하강포함계산1.811313642V와정합한다. [근거](../../assets/logs/pcb_design/2026-11-13_sampling_average_practice/README.md).
- **저장/후처리:** CSV60015행/워크북확인. 실제TRAN은첫칸5m/최대5u여서다음실행전첫칸5u로수정한다. 현재CSV최대간격5.1µs이므로기록을활용해후처리했다. 100ms평균은100Hz12.299985V/1kHz12.330804V/2kHz12.332010V,200ms에는모두약11.999970V다. Codex의사용자CSV후처리이며실물ADC증거나사용자평균이해완료가아니다.
- **다음:** [비교 화면](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/04_01_step_averages/review.html)에서2kHz 첫 블록의 변화 전110개/후90개와111번째12.302229V를 확인하고, 첫/둘째 블록의 값 및44.75ms/144.75ms를 해석한다. 화면 제작/브라우저 렌더 검증 완료이며 사용자 관찰·필기·이해 완료는 미보고다. 이후B/C단계로간다. 아래A-1/A-2설명은진행경로이며미관측표시보다최신결과를우선한다.

- **사용자 우선순위:** “실습 진도부터 맞추자. 미뤄진 실습부터”에 따라 기존 통합 실습을 먼저 수행한다.03_15단락은 이후이며 현재 제작/설계품번 선정도 뒤로둔다.
- **첫 작업:** [04 실습 안내](../../09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/README.md). 사용자가03_14원본을새04폴더의04_01_Voltage_BlockAverage_Step.kicad_sch로저장하고V1PWL=0 12.6 55.25m 12.6 55.251m 12 300m 12,V3PWL=0 3.3 300m 3.3으로설정한다. 기존RC/S1/B1유지,고장스위치/Rp추가없음. 04_01새회로저장과V1/V3모델·기존배선/다른값유지를확인했다. 다음은TRAN실행·VRAIL/VADC선택·CSV/워크북저장이다. 실행/관측은상단최신사용자보고로확인했다.
- **저장 뒤의 진행 경로:** 실제모델/배선확인→사용자TRAN/원시CSV저장→100/1k/2kHz 재표본·100ms평균 후처리까지 완료했다. 현재 사용자 기록/해석 단계다. 안내 TRAN은5u/300m/0/5u이고 실제 저장 조건 차이는 위 최신 결과를 따른다. KiCad시간단계를ADC주기로해석하지않는다.
- **전체 남은 범위:** A평균응답→B안정입력변동/흩어짐·치우침→C주기성성분감쇠/alias. 입력모델/세부조작은단계별로진행한다. A만으로통합실습전체완료처리하지않는다.14장/37-2완료실습은반복하지않고36·38선택보충/37-3실물후속유지.
- **경계:** 실제ADC잡음/취득·양자화·스캔구현/MCU빌드·플래시·실물없음. 학습용CSV후처리이며사용자원시CSV확인완료. 기존제작CAD/과거워크북/무관Git변경보존.

## 이전 재개점 — 03_15 감지 케이블 단락 실습 구성

- **사용자 방향 전환:** 고장 위치와 전류/전압 변화가 명확하지 않아 KiCad실습을 직접 추가해 달라고 요청했다. 부품선정보다 이 실습을 먼저 한다. 이전의 새 정현파/PWM/FFT 부가 실습 보류와 구분한다. 기존37-4/40-2 수집·평균 통합 실습은 취소/완료되지 않았으며 남은 계획이다.
- **현재 단계:** [단락 실습 구성 안내](../../09_Electrical_Design/KiCAD/Simulation/03_Voltage_Divider/03_15_Sense_Cable_Short_Lab_ko.md). 기존03_14를03_15_Voltage_Sense_CableShort_TRAN.kicad_sch로사용자가다른이름저장하고,16V고정/R6가상상류1Ω/R7후보2.2kΩ/S2고장스위치/V4PWL을구성한다. 아직새회로저장·실행·관측확인전이다. S1은ON유지하며S2만5ms/10ms부근에단락/해제한다. 가상저항1Ω들을실제배터리/하네스사양으로쓰지않는다.
- **다음 동작:** 사용자저장본의모델/배선/라벨을읽고맞으면새TRAN/워크북으로진행한다. 기본보호회로관측뒤필요하면R7없는비교를한다. 하네스/품번검토는실습뒤복귀한다.

## 기존 실습 계획과 이번 추가의 구분

- 14장 방전 정량 보완/37-2 입력 정착 GUI실습은 사용자 관측 완료다. 반복하지 않는다.
- 37-4/40-2 수집·평균/응답 통합 실습은 기존 계획이며 아직 사용자 실행/관측 완료 근거가 없다. 40-2/40-3 설명·수식 계산을 실습 완료로 대체하지 않는다.
- 36·38 수치 실습은 선택 보충,37-3 ADC취득은 모델/실측 후속이다.
- 이번03_15 감지선 단락은 사용자 요청으로 새로 추가한 별도 실습이다. 기존 통합 실습을 대체하지 않는다. 이 문장은 당시 우선순위다. 이후 사용자 요청으로 현재는 통합 실습을 먼저 진행하고 단락 실습을 뒤로 옮겼다.
- 사용자 “전에도 실습 진행한다고 하지 않았나?” 질문으로11/7점검/11/8마감/11/11계획을 재대조했다. 추가 실습을 전부 보류한 것처럼 표현하지 않는다.

## 이전 재개점 — 감지선·설치 조건과 출발점 저항 비교

- **현재 결과:** [설계30](../../09_Electrical_Design/30_Voltage_Sense_Branch_Protection_Comparison_2026-11-13_ko.md)에서 F1만 사용/분기 퓨즈/직렬 저항을 비교했다. 독립된 두 분기의 출발점에2.2kΩ을 우선 검토값으로 제안한다. 기존PCB24kΩ은 그대로 두는 안이며 아직CAD/BOM에 추가하지 않았다.
- **계산:**16V DC·Rp정상·Rp뒤/PCB24kΩ앞 GND단락→7.273mA/0.11636W. 정상ON/RON2Ω→VADC2.200197V/새K7.272077. 기존K6.747204를 후보 회로에 그대로 쓰면14.845177V다. 현재 저장회로의K는 여전히기존값이다. 추가Rp±1%만의명목계수오차최대약11.56mV; 전체 보정잔차 아님. [재현](../../assets/logs/pcb_design/2026-11-13_sense_branch_protection/README.md).
- **다음 첫 작업:** 질문/필기 뒤 감지선 굵기·편도 길이·커넥터·출발점 고정/절연 조건을 확보하고2.2kΩ/1%/0.5W급 이상 후보의 허용전력·전압·펄스·TCR를 대조한다. 사용자는 새 감지선 굵기·편도 길이·커넥터가 “미정”이라고 답했다. 다음에 하네스/설치 구성을 제안하고 부품 자료와 대조한다. 개방이 필수거나 저항 설치가 맞지 않으면 분기 퓨즈를 다시 비교한다.
- **범위:**41-6출발점/41-7보드입구·ADC앞/41-8검증기준 뒤의 설계 적용 자료다. 사용자 수기·이해/채택·실측 완료는 별도다. 보드입구 과전압·역극성/전원전이보호를 이 저항 하나로 완료 처리하지 않는다. 정상측정 목표/기본분압·TPS/TMUX 유지.
- **작업 경계:** 계산·문서만, 새CAD/펌웨어·SPICE·MCU빌드/플래시·실물·구매·외부게시 없음. 마지막 Git/Notion/Calendar 마감은41-1~5이고 이후41-6~8/설계30은로컬후속이다. 실제 전원분리상태/MVP PARTIAL/OPEN유지.

## 이전 11/13 후속 — 번호 정돈 전41-6 두 번째 내용

- 보드 입구/ADC 앞 보호, 가상24V 저항망 ON3.557V/OFF3.930V, 누설1µA의 입력 환산30.118596mV를 설명했다. 현재 번호는41-7이다. 사용자 수기·이해/실측 완료는 미보고다.

## 이전 11/13 재개 — 41-6 첫 내용

- **11/13 마감 후 재개:** 41-6 첫 내용으로 J7/J8 감지 케이블 단락의 전류 귀환 경로와 출발점 보호 요구를 작성했다. 현재 Shield/MVP 회로도 해시를 기본 보고서와 대조하고 netlist의 J7/J8→상단24kΩ, F1→SW1→K1 전단/후단 연결을 확인했다. 외부 하네스 연결은 설계 의도이며 실물 확인이 아니다.
- **이번 판단:** 분압 저항 앞 단락에는24kΩ과TMUX가 고장 전류 경로에 없으므로 감지 분기 출발점에서 케이블 보호 기능을 검토한다. F1의10A 표기만으로 새 감지선의 보호를 승인하지 않는다. 정상16V/ON 명목 전류0.565754mA와 임의 고장루프2Ω→8A 예제를 구분한다. 2Ω/8A는 실제 고장 추정치가 아니다. 기존 MVP 주전류 정격 재시험을 요청하지 않는다.
- **다음:** 같은41-6의 보드 입구·ADC 앞 보호 기능과 누설/클램프/용량의 측정 영향, 이후 고장별 검증 기준표를 이어간다. 첫 내용 수기/이해 완료는 미보고이며41-6 전체 완료로 처리하지 않는다. 새CAD/펌웨어 편집·실습·실물·빌드/플래시는 없고 아래 마감 이후 로컬 후속이다.

## 이전 11/13 마감 — 41-1~41-5와 자료 최신화

- **마감 범위:** 11/12 이전 게시 뒤의41-1~41-5 학습 자료, 포트/정상범위·전원 조합·차단/복귀·고장/오접속 해석, 기본 Shield/MVP PDF·보고서 및 자료 최신화 누락 수정, NotebookLM 업로드 보고를11/13에 마감한다. 이전 기록 날짜는 유지한다. [진행](../progress/2026-11-13_progress.md) · [검증/게시 영수증](../../assets/logs/pcb_design/2026-11-13_ports_and_materials_closeout/README.md).
- **학습 결론:** 현 회로 유지. OFF시16V 입력→VDIV 약2.620V/ADC측47kΩ 방전; 검출/차단/방전과 복귀 정착·새 샘플 확보를 구분한다. NTC 단선/단락은 높은/낮은 전압 후보, 전압선 단선은실제0V와 중복, 전류선 단선은DC값불확정이다. 진단과 보호를 분리한다.
- **다음 첫 작업:** 41-6에서 감지선 출발점·보드 입구·ADC 앞의 보호 역할과 고장별 전류 귀환/정격·검증 기준을 정리한다. 누설/클램프/용량이 정확도에 미치는 영향을 함께 검토한다. 그 결과 필요한 회로 변경→기구/풋프린트→PCB 순서다.41-1~5를 자동 반복하거나 새 FFT/PWM 실습을 끼워 넣지 않는다.
- **완료 경계:** 자료 작성만41-5까지. 사용자41장 수기/이해 완료는 미보고다.37-2 수기/두 시정수 이해 및 온도B안 이해라는 기존 보고 범위만 유지한다. 실제 ADC 잡음·보정 잔차·전원 전이/고장 보호는 검증 전이다. 전압/전류2kHz·온도A1초/B0.5초는 비교안, 기존100Hz 첫 DC/NTC 진단 시험안도 유지한다.
- **현재 CAD:** Shield40부품/91net/BOM40행/ERC0/0(기존무시4규칙). PCB22풋프린트·배선/영역0, 회로도 대조21건(미반영18+net3), 미배선32.16부품 풋프린트 미지정. 전체 DRC/제작 PASS가 아니다. 기본 열람은[전기 설계 README](../../09_Electrical_Design/README.md)의 exports/reports이며11/6 applied.pdf는과거스냅샷이다.
- **실물·외부 작업:**11/5 전원 분리 보고, MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·TMR-04 NOT TESTED 유지. 새 MCU 빌드/플래시·실물·CAD 원본 변경 없음. NotebookLM 소스11개 업로드는 사용자보고, 최종 영상/수정의견 반영은미보고다. 별도작업으로 유지한다.
- **마감 상태:** 문서·진행 최신화와 Notion6페이지/Calendar4일정 재조회, 내용 커밋 `bda44337`의 원격 동일 SHA 확인을 완료했다. [게시 영수증](../../assets/logs/pcb_design/2026-11-13_ports_and_materials_closeout/publication.json). Calendar 기존 시간경계·무관 Git19파일을 보존했다. 수면 후 날짜/작업 시간을 추정하지 않는다.

아래는 11/12 선행 작업과 과거 마감 이력이다. 다음 작업은 위 11/13 재개점을 우선한다.

## 이전 11/12 후속 — 41-5 자료 작성 당시

- **41-5 설명 자료:** NTC 외부 단선→높은 전압/단락→낮은 전압, 전압 RAW선 단선과실제0V의 중복, 전류 OUT선 단선의 DC값 불확정을 정리했다. 공통GND 역접속·24kΩ 앞 감지선 단락·12kΩ 앞 센서 OUT 단락을 구분하며 신호 저항이 모든 고장 전류를 제한한다고 해석하지 않는다. 기존NTC100Hz·3회 진단 시험안 유지. [고장 해석·계산](../../assets/logs/pcb_design/2026-11-12_port_inventory/fault_conditions.json). 현재41-5 필기/질문 뒤41-6 보호 경로·검증 기준으로 이어간다. 자료 작성·사용자 수기/이해·실측은 별도다.

아래 감사/41-1 내용은 같은 날 앞선 작업 기록이다. 다음 단계는 위41-5/41-6 안내를 우선한다.

- **11/12 전체 자료 감사:** [점검 결과](../../assets/logs/pcb_design/2026-11-12_material_freshness_audit/README.md). 구매/수령·기구 확인·주행/거리·펌웨어/포트폴리오·현재 재개 안내의 누락을 근거와 대조해 수정했다. Shield 기본 netlist/ERC/DRC/부품 목록·검사기를 갱신했고 40부품/BOM40행/91net/ERC0/0을 확인했다. PCB 대조21건(부품18+net3), 미배선32/구리0은 남은 설계 단계다. CAD·MCU 소스와 기존 무관 변경은 보존했고 새 실물·빌드/플래시는 없다. 아래 41-1/내보내기 작업의 “새 ERC/DRC 없음”은 해당 선행 작업 범위이며 이번 감사의 재검사와 구분한다. 외부 게시 완료 범위는 기존 마감 영수증을 유지한다.

- **11/12 PDF 경로 누락 수정:** 현재 CAD에서 Shield/MVP PDF를 다시 생성해 `09_Electrical_Design/KiCAD/<각 프로젝트>/exports/*_schematic.pdf`를 최신화했다. [기본 열람 링크](../../09_Electrical_Design/README.md). 두 PDF는 11/7 게시본과 본문·렌더링이 동일하며 원본 CAD를 보존했다. 11/6 `applied.pdf`는 과거 기록, Shield `placement.pdf`는 22풋프린트 초기 PCB다. [동기화 근거](../../assets/logs/pcb_design/2026-11-12_export_sync/README.md). 다음 41-2 및 검증 경계는 유지한다.

- 사용자“오늘계획리스트업→진행해”요청으로포트·전원조건표를시작했다. 첫단계41-1외부포트/기준GND설명자료와현재CAD대조를작성했다. 사용자수기/이해완료는미보고다.
- 최신.kicad_sch에서KiCad CLI10.0.5로netlist를새로추출했다. 40부품/91net의연결은11/7게시본과동일. 외부측정포트J3~J8총6개와J1/CN7·J2/CN10헤더를확인했다. [포트표·원본·해시](../../assets/logs/pcb_design/2026-11-12_port_inventory/README.md).
- 현재전류J3/J4는1=STM_3V3,2=GND,3=OUT;NTC J5/J6는1=NTC노드,2=GND;전압J7/J8는1=GND,2=RAW다. 설계20제안과전류/NTC핀순서및EXP_3V3공급원이다르다. 현재CAD기준으로기록하고제품·키·하네스대조후최종계약을맞춘다. 이번자동회로수정없음.
- 공급은J1-16 STM_3V3(전류센서/NTC여기),J2-7 STM_AVDD(TPS/TMUX),공통GND는J1-20이다. 별도net가전원갈바닉절연을뜻하지않는다. PC0/1의bridge/IMU간섭조건과실물핀방향은미검증이다. 별도LDO/CAN은현재CAD에없다.
- **다음:** 현재41-5 필기/질문 정리 뒤41-6 보호경로/검증기준. 필요한회로변경은조건검토뒤설명하고진행한다. 새실습을끼워넣지않는다.
- 40-2/40-3의전압·전류2kHz/200개·100ms와온도A2,000개·1초평균은비교기준, B최근0.5초/1Hz출력은대안이다. 기존100Hz첫DC시험유지. 실제잡음·보정잔차·전원보호는검증전이다. 37-2수기/두시정수이해및마지막온도B안이해보고를유지하고전체학습완료로확대하지않는다.
- NotebookLM별도: 자료11개업로드완료는사용자보고,프로듀서메모8항목화면을확인하고수정의견을제공했다. 의견적용/최종영상생성완료는미보고. 이는PCB선행조건이아니다.
- 회로도·PCB·프로젝트·심벌라이브러리해시보존. 새ERC/DRC·MCU빌드/플래시·실물없음.11/5전원분리보고·MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·TMR-04 NOT TESTED유지. 이번로컬후속이며새Git/Calendar/Notion게시없음.

## 이전 2026-11-12 학습 마감 — 당시 상태

- **결론:** 전압·전류는 채널당 2kHz/200개·100ms, 온도는 A안 2kHz/2,000개·1초 평균을 비교 기준으로 유지한다. 온도 B안은 매 1초 출력 직전 1,000개·최근 0.5초만 평균하는 응답 개선 대안이다. 채택/구현 완료가 아니며 기존 100Hz 첫 DC 시험안도 유지한다.
- **오늘 사용자 보고:** 온도 B안 설명 뒤 “그래 이해했어”라고 했다. G(f)는 남는 ADC 전압 진폭비, alias는 출력에서 보이는 주파수라는 구분의 이해로 기록한다. 40장 전체 수기/완전 이해나 실측 완료로 확대하지 않는다. 앞서 37-2 수기와 두 시정수 발생 원리 이해 보고는 유지하며 그 복습을 자동 반복하지 않는다.
- **계산 근거:** 온도 A/B 명목 응답 상한의 극한은 최악 방향 약 1.975/1.487초다. 0.9Hz ADC 전압 성분은 각각 10.93%/69.86%가 남고, 두 안 모두 1Hz 출력에서 0.1Hz로 보인다. 평균 창만 줄이면 이 예제의 alias 주파수는 같고 남는 진폭이 커진다. 실제 잡음 데이터와 전체 오차/지터는 미반영이며 실제 PASS가 아니다.
- **다음 첫 작업:** 포트·전원 조건표. 현재 커넥터별 정상 입력 범위·기준 GND·MCU/외부 전원 상태를 먼저 정리하고, 고장·오접속·차단·복귀별 보호 경로와 검증 기준으로 이어간다. 이후 필요한 회로 변경 → 기구·풋프린트 → PCB다. 오늘 새 설계/실습을 시작하지 않는다.
- **진행 방식:** 결론 → 목적 → 용어·원리 → 가정·계산 → 설계 판단 → 남은 검증의 번호 있는 필기 형식. 새 정현파/PWM/FFT 실습을 끼워 넣지 않는다. 보드의 기본 후보는 고정 ADC 수집·평균·환산이며 FFT 잡음 식별/자동 필터 조정은 계획에 없다. 기존 37-4/40-2 통합 검증 계획 자체를 취소한 것은 아니다.
- **검증 경계:** 이번은 문서·수학 계산과 게시 마감이다. 실제 ADC 잡음·보정 잔차·전원 전이/보호는 검증 전. Shield40부품+PWR_FLAG2개/ERC0/0(무시 규칙4개), 실제 PCB22풋프린트/배선·영역 없음은 이전 CAD 근거다. IDE의 11/6 applied.pdf는 과거 스냅샷이다.
- **실물/프로젝트:** 11/5 전원 분리 보고 유지. 새 MCU 빌드/플래시·실물·구매 없음. MVP PARTIAL/OPEN · T005A PARTIAL · T007 BLOCKED · TMR-04 NOT TESTED, NotebookLM 별도 작업 유지. 수면 후 작업 날짜/시각은 추정하지 않는다.
- **마감 근거:** [11/12 진행](../progress/2026-11-12_progress.md) · [계산/게시 영수증](../../assets/logs/pcb_design/2026-11-12_sampling_filter_closeout/README.md). 게시 완료 여부와 커밋은 publication.json의 실제 결과를 따른다. 아래는 날짜별 당시 이력이며 현재 지시는 이 상단을 우선한다.

## 이전 11/11의40-2 질문별 기록 — 당시 상태

**현재 진행 지시:** 사용자의 “원래 순서대로” 요청에 따라새실습을끼워넣지않고40-2시간→G(f)→두alias설명을연결했다. 결과10Hz에서9→1Hz인경우에이어,이번에는가상19,001Hz를100Hz로읽으면샘플간190.01주기중정수주기를구별할수없어1Hz와같은표본이되는원시alias를설명했다. fs=100Hz/1kHz/2kHz에서원시1/1/999Hz와평균비를비교했다. 다음은40-3조건표에판단연결/온도평균창비교→포트·전원조건표다. 사용자40-2이해·수기완료는추정하지않으며기존통합실습계획을취소한것도새실습을시작한것도아니다. 아래는질문별배경이력이다.

**현재 최우선 질문:** 사용자가정현파학습의PWM대책목적과전체스펙트럼평가필요성을지적했다.40-2에입력스펙트럼과G(f)의차이,기본파/고조파/변조/광대역및결합경로,아날로그→원시alias→평균→출력alias를보충했다. 가상19,001Hz/2차38,002Hz는2kHz에서999/2Hz로접혀평균비0.1545%/93.55%다. 실제잡음스펙트럼은미확보이며2kHz원시FFT만으로원래고주파를복원할수없다. 수식추가진도보다이설계목적연결을우선하고사용자이해완료를추정하지않는다.

**현재 질문:** 사용자가40-2의 정현파 도입 이유와G(f) 분자/분모의 유도 과정을 질문했다. 학습21의40-2에서 기존 유도 생략 부분을 θ=2πf/fs→사인 샘플 평균→삼각함수 항등식/중간 항 상쇄→sin(Nθ/2)/(Nsin(θ/2))로 보완했다. 진폭A 약분·중심DC/시작 위상 분리·N−1 실제 간격과N 양끝 차이를 구분한다. 지금은40-2 개념 보완이며 질문 이동/설명 제공을 시간 관계나G 이해 완료로 기록하지 않는다.40-3 온도 창 비교는 이후 순서다.

**최우선 재개점:** 사용자가40-2 블록 평균·응답 시간부터 이해하지 못했다고 명시했다. 학습21의40-2에 수기용 보충을 작성했다. 2kHz/200개 블록→55.25ms 입력 변화→12.33V/12.00V→44.75/144.75ms 대기→49.75ms 평균적인 나이 순으로 연결한다. 다음은 이 시간 관계 이해 보완이며, 사용자 이해 확인 없이40-3 온도 창 비교로 넘어가지 않는다. 아래40-3은 앞서 작성한 자료/후속 계획이다.

- **현재 재개점:**40-3의 수집·필터 조건표를 작성했다. 기존 전압/전류/온도 정확도·응답 목표에 2kHz와 200개/100ms·2,000개/1초 비교안을 연결했다. DC~1Hz/DC~0.1Hz는 저주파 비교 구간 제안이며 새 성능 계약이 아니다. 다음은 **같은40-3 후속: 온도1초 평균과 더 짧은 창의 응답·감쇠·1Hz 출력 alias 비교**다. MON-L04-T의25↔50°C 상당 저항 전환과 비선형 환산 순서/입력 안정 시각/블록 위상을 포함한다. [11/11 기록](../progress/2026-11-11_progress.md). 사용자40-2/40-3 수기·이해 완료는 미보고다.
- **40-3 판단:** 전류·전압 2kHz/200개를 우선 비교 기준으로 유지한다. 전압의 기존 외부 정착+두 블록 명목 예산202.7ms는 전체300ms PASS가 아니다. 온도1초 블록의 새 값만 담긴 출력 상한 약2초는 응답 여유 확인 사유이며 FAIL 판정이 아니다. 잡음은 전체 허용치 안에 포함하며37-2 정착 기준10mV를 잡음 배분으로 재사용하지 않는다.
- **40-2 연결:**2kHz/200개에서9Hz는10.93%가 남고10Hz 출력에서1Hz로 접힌다. 가상19,001Hz에는 진폭비0.1545%이나38,001Hz에는98.36%여서 anti-alias 완료가 아니다. [계산 근거](../../assets/logs/pcb_design/2026-11-08_sampling_filter_review/README.md).
- **사용자 보고 범위:** 앞서Codex가보충한37-2를사용자가수기했고τs/τf의발생이유를이해했다고명시했다. 같은복습을자동반복하지않는다. 전체37~40이해완료나실제ADC/잡음/보호검증으로확대하지않는다.
- **14장 관측 완료:** 차단10.300ms 이후4.700µs/872.468678mV,21.640µs/23.8408803mV. 워크북·PNG·CSV701행 확인. [근거](../../assets/logs/pcb_design/2026-11-07_discharge_check/README.md). CSV 시간 반올림과GUI 정밀 커서를 구분하며 반복 실습이 필요하다고 가정하지 않는다.
- **37-2 관측 완료:** 사용자 커서3.680ms/2.36985654V와3.690ms/약2.36990V. 입력 변화 시작1.000ms 기준2.680~2.690ms 사이에 입력 환산10mV 잔차 기준 충족. VADC 최종2.371352579V, K6.747204165, ADC 허용 잔차1.482095362mV. [모델·관측](../../assets/logs/pcb_design/2026-11-07_input_settling_check/README.md). 1τ 전압은 계산값이며03_14 PNG/CSV 내보내기는 미확인이다.
- **C2 보충 계산:** C1 근사τ0.363286170ms, C2 포함 느린τ0.363634542ms/빠른τ0.098014422µs. 두 성분은각C의충전구간이나그래프초반/후반이아니다. [해석식 재현](../../assets/logs/pcb_design/2026-11-08_learning_closeout/second_order_calculation.py)의1µs상승조건 정착2.683406ms는수식 계산이며새GUI관측이아니다.
- **기존 실습 파일:** Simulation/03_Voltage_Divider의 `03_14_Voltage_ADC_InputSettling_TRAN.kicad_sch`와 `03_14_InputSettling_Check_2026-11-07.wbk`. V1=PWL `0 0 1m 0 1.001m 16 6m 16`, V3=3.3V 유지, 분석5 `.tran 1u 6m 0 100n`. [전체 경로와 재개 프롬프트](NEXT_SESSION_START_PROMPT.md).
- **후속 순서:**40-3 온도 평균 창 비교·조건표 보완→포트·전원 조건표→필요한 회로 변경/기구·풋프린트/PCB.36·38 수치 실습은 필요할 때 선택한다.7변환246µs·채널당2kHz/200개는 비교 후보이며 채택/구현 전. 기존100Hz 첫DC 비교 유지. 추가 필터를 선정하면 기존300ms/온도2초 응답 목표를 다시 대조한다.
- **설계/검증 경계:** Shield40부품+PWR_FLAG2개/ERC0/0, MVP48부품 도면 최신화는[이전 CAD 마감](../../assets/logs/pcb_design/2026-11-07_cad_closeout/README.md). IDE의11/6 applied.pdf는과거스냅샷이다. 기본분압/TPS/TMUX/STM내장ADC와±0.10V/10Hz목표유지. 실제잡음·보정계수·잔차·보호는검증전이며0으로채우지않는다.
- **실물/일정:** 11/5전원분리사용자보고유지. 새MCU빌드/플래시·실물·구매없음. MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·TMR-04 NOT TESTED. 11/9·10휴무와NotebookLM별도유지. 수면후재개시각은추정하지않는다.
- **정리:** [11/8 기록](../progress/2026-11-08_progress.md)과[게시 영수증](../../assets/logs/pcb_design/2026-11-08_learning_closeout/publication.json). 문서/진행/선택Git/Calendar/Notion다섯항목이며이번시작기준무관19파일보존. subagent는사용자명시요청때만사용한다.

## 이전 11/7 학습 진행 중 상태 — 당시 기록

아래의 “목적만 작성/원문 수정 없음/다음 실습 준비”는 당시 상태다. 현재 필기는 위임받아 완성했으며 상단 재개점을 우선한다.


- **최신 우선 — 37-2 필기:** 사용자 GUI에서 입력 정착을 관측했다. 저장 03_14 회로/워크북 분석 5와 커서를 확인했고, 3.680ms/2.36985654V → 잔차 약10.094mV, 3.690ms/약2.36990V → 약9.8mV다. 입력 변화 시작 1.000ms 기준 정착 시간은 2.680~2.690ms 사이. [실습·Notion 검토](../../assets/logs/pcb_design/2026-11-07_input_settling_check/README.md). 다음은 사용자 직접 Notion 37-2 실습 필기이며 목적만 작성된 실제 페이지를 확인했다. 기존 37장 이론의 37-1/37-2 본문은 존재하지만 이해/실습 필기 완료를 추정하지 않는다. 14장 방전식 음수 부호 누락과 과거 미기록 상태를 수정 권고했다. Notion 원문 수정/게시 없음. 03_14 PNG/CSV 내보내기와 1τ 커서 관측은 미확인이다. 아래 준비/다음 실습 문구는 과거 순서이며 현재는 필기 연결을 우선한다.

- **최신 실습 완료/다음:** [14장 정량 보완](../../assets/logs/pcb_design/2026-11-07_discharge_check/README.md)에서 사용자1τ/약99% 값872.468678mV/23.8408803mV를 확보하고 워크북·PNG·CSV701행을 확인했다. CSV 시간6자리 반올림 한계와 GUI 관측값을 구분해 기록했다. 다음은사용자가03_09를 `03_14_Voltage_ADC_InputSettling_TRAN.kicad_sch`으로 다른 이름 저장한 뒤V3 고정3.3V/V1 0→16V PWL을 준비하는37-2 실습이다. 제안 V1은1.000~1.001ms 상승/6ms 유지이며 설정 저장·실행은 미확인이다. 필기를 하며 목적→계산→설정/실행→관측 순서로 한 단계씩 진행한다.14장 완료 관측을 반복하지 않는다. 아래14장 미확보/40-2 직행은 당시 이력이다. 실물·펌웨어·외부 게시 변경 없음.
- **최신 사용자 요청 — 40장 이전 실습 점검:** [장별 감사](../../assets/logs/pcb_design/2026-11-07_pre40_practice_audit/README.md)를 작성했다.14장 방전의 두 커서 전압이 기록상 미확보이며37-2 입력 정착은 계산만 있고 사용자 GUI 결과가 없다. 다음은14장 정량 보완→37-2 정상 ON 계단 실습을 우선 권고한다.36·38 수치 실습은 선택,37-4는40-2와 통합,34~35 추가 모델은 포트·전원 조건표에서 선정한다.30~35는 원래 문서 검토였고39 CAD/ERC는 완료했다.35-1의 '두 점 보정 실습 완료'는 단일점 환산 보고와 달라 표현을 정정했다. 이번은 점검/권고이며 새 실행·실물·게시 없음. 아래40-2 직행은 이 점검 전 순서다.
- **11/7 마감 후 학습 재개:** 사용자 `오늘 작업 진행해보자` 요청으로 [학습21의40-1](../../07_Embedded_Learning_Notes/01_Concept_Notes/21_Voltage_ADC_Tolerance_Isolation_and_Discharge_Lab_ko.md#40-1-측정-목적과-7개-신호의-수집-시간-예산)을 작성했다. 외부6입력+VREFINT의7변환은12bit·14MHz·480cycles 가정에서246µs다. Codex는 채널당2kHz 공통 스캔(ADC 시간 비율49.2%), 전류·전압200개/100ms와온도2,000개/1초 처리 창을 우선 비교안으로 제안했다. 기존100Hz DC 시험과1kHz 비교를 유지하며 사용자 채택/구현은 아니다. **다음은40-2 평균·응답·PWM alias 계산**, 이후 수집·필터 표 구체화→포트·전원 조건표다. 자료40-1/사용자 필기 보고36-19, 로컬 후속/아래 게시 마감을 구분한다. CAD·펌웨어·실물·새 외부 게시 변경 없음.
- **날짜:**11/6 CAD 작업을11/7에 마감했다. 사용자는 자고 일어나11/7에 이어간다. 실제 시각/수면은 추정하지 않는다. [11/7 마감](../progress/2026-11-07_progress.md)과 게시 영수증을 우선한다.
- **Shield 완료:** 사용자 직접 전압2채널·공통 TPS/TMUX·C7/C8·미사용 핀 처리·PWR_FLAG2개 작성. 현재40부품+플래그2개, 설계27 연결표 일치, 기존 설정의 ERC 오류0/경고0(무시4규칙 유지). Codex는 마감 시 오래된 주석/날짜만 수정했고 연결/값은 보존했다. [최신 도면·근거](../../assets/logs/pcb_design/2026-11-07_cad_closeout/README.md). 기존 IDE의11/6 applied.pdf는24부품 과거 스냅샷이다. 다음에는 KiCad를 디스크 최신본으로 다시 연다.
- **MVP 도면 최신화:** 앞서 보류한 Candidate 갱신을 사용자 명시 위임으로 완료했다. [설계29](../../09_Electrical_Design/29_MVP_Drawing_Identity_Reconciliation_2026-11-07_ko.md): 부품 Value12개·출력 net 이름1개·K2 기능/실물 핀 대응·상태표,48부품/전체35net 연결 보존/ERC0/0. F1 257/287·F2 exact SKU/정격 release 등은 OPEN이다. 기존 실물의 전면 as-built 승인으로 확대하지 않는다.
- **진행 순서:**14장 보완 완료→37-2 입력 정착 실습→선택36·38 수치 실습→37-4/40-2 수집·평균 비교로 **수집·필터 표**를 구체화한다. 이어 **포트·전원 조건표**(정상→고장/전원 상태→보호→확인 기준), 필요한 회로 변경, 기구/풋프린트→PCB 배치/배선이다. 완료한 회로 작성/ERC를 반복하지 않는다.
- **설계 방향:** 기존 분압·TPS3840PL30/TMUX1511·STM 내장ADC와 전압±0.10V/10Hz 목표 유지.14MHz/480cycles·100Hz/유효10개는 첫 DC 비교용이며 미구현이다. 모터 운용의 샘플링/필터 확정값이 아니다.12kΩ 누설·접지/하네스·포트 보호·전원 전이를 검토하며 실제 잡음/계수/잔차를0으로 가정하지 않는다.
- **학습:** 자료40-1까지 / 사용자 필기 완료 보고36-19까지. 결론→목적·원리→가정/계산→설계 판단→검증 순서로 대화에 필기 본문을 제공한다. 데이터시트 판본/쪽/절·표·행/조건을 제시한다. 자료 작성과 이해·실측을 구분한다.
- **작업 경계:**11/5 실물 전원 분리 완료 사용자 보고 유지. 새 MCU 빌드/플래시·실물·구매 없음. CAD 회로 추가와 펌웨어는 기본적으로 사용자가 직접 한다. NotebookLM은 별도이고 최종 영상 완료 미확인. 전체MVP PARTIAL/OPEN, T005A PARTIAL/T007 BLOCKED 및11/9·10휴무 유지.
- **정리/게시:** 문서·진행/메모리·선택Git·Calendar·Notion 다섯 항목. [이번 게시 영수증](../../assets/logs/pcb_design/2026-11-07_cad_closeout/publication.json)을 확인한다. 무관한 기존19파일을 보존한다. subagent는 사용자가 명시 요청할 때만 사용한다.

## 이전 11/6 진행 중 상태 — 당시 기록

- **마감과 날짜:**11/5후속학습39-3의다섯항목마감후,사용자의“오늘계획진행”요청으로11/6 CAD대조를실제로수행했다. [11/6 기록](../progress/2026-11-06_progress.md)의마감게시·진행그래프·오늘CAD대조를구분한다. 그래프/CAD대조는로컬후속이며앞선게시영수증에포함되지않는다. 실제수면/시각은추정하지않는다.

- **학습 안내 방식 보완:** 사용자는 필기를 작성 중이나 미정/미검증 반복으로 결론이 보이지 않아, 설계 방향을 먼저 알고 그 근거로 필기를 이어가고 싶다고 요청했다. 설명 축약 요청으로 해석하지 않는다. [설계26 상단의 권고안](../../09_Electrical_Design/26_Voltage_ADC_Component_Conditions_and_Control_Draft_2026-10-31_ko.md#설계-방향-먼저-보기--2026-11-05-권고안)을 먼저 읽는다. 기존 분압·TPS/TMUX·STM 내장 ADC+VREFINT+채널별 두 점 보정으로 진행하고, 첫 검증 조건12bit·14MHz·480cycles 및 채널당100Hz·유효10개 묶음→10Hz를 제안했다. 이는 이번 권고이지 사용자 승인/구현 완료가 아니다. 설명은 결론→근거→문제가 생기면 바꿀 항목 순서로 진행한다.39절은 진행/문서 결정/실측 판정 항목을 모아 다음 전압2채널 KiCad 회로도 초안/ERC로 연결한다. 기존 계획상 새 측정/장비 확보는 문서 단계의 완료 조건이 아니다.
- 11/5 실물 작업은 종료했다. **전원 분리 완료** 사용자 보고. GM1312 T1=A/T2=B, UT210E20A DC로 짧은 공중 관측4건. M1B 전진−0.18A/후진+0.18A, M2B 전진+0.20A/후진−0.23A. 최종 정지30초 온도26.9/27.0°C, 마지막 이상 없음. 두 설치 무구동 잔류−0.01A. M1후진 T2/일부 확인은 미보고다.
- [11/5 진행/게시 기록](../progress/2026-11-05_progress.md)과 [관측 원본 전사](../../assets/logs/mvp_measurements/2026-11-05_external_current_temperature_air_run01/README.md)를 먼저 읽는다. 장시간 열적 수용/센서 정확도/전체MVP PASS가 아니다. T005A PARTIAL/T007 BLOCKED, 제외 범위를 유지한다.
- **NotebookLM 전체 제작 안내 준비:** 사용자 `한번에 다 알려줘` 요청으로 [14단원 선택 자료·맞춤 주제·검토 방법](../../assets/logs/pcb_design/2026-11-05_notebooklm_units/README.md#14단원-전체-영상-제작-가이드)을 작성했다. `C:/Users/eyh12/Desktop/TMR_PCB_NotebookLM_전체영상_2026-11-05/업로드_39개`를 한 노트북에 올리고 영상별 해당 소스만 선택한다. 기존 TXT61개를 원문 보존한 단원 TXT14개와 공통 근거25개로 구성했다. 기존170파일 묶음은 보존하며 자동 동기화는 아니다. 첫 영상은01단원, 실제 업로드/영상 생성은 아직 미실행이다.
- **NotebookLM 후속 상태 정정:** 위 안내 준비 이후01~07에 대응하는 프로듀서 메모 화면이 대화에 제공되었다. 전체 소스 업로드의 완전성과 최종 영상 생성 완료는 미확인이다. 바탕화면 묶음은 기존 스냅샷이며 이후 PCB 학습 자료를 자동 반영하지 않는다. NotebookLM 자료 제작은 별도 작업이다.
- **PCB 재개점:** 사용자가 프로젝트 심벌 TPS=U1·TMUX=U2와 배터리측 J7/R7~R11/C5를 추가하여 현재31부품이다. Codex가 먼저24부품을6영역으로 정돈한 뒤 사용자가7부품을 배치했다. 실제 저장 파일에서 J7 위100mil, R9/C5 아래300mil 이동을 확인했고 **다음은 사용자가 전단 분압·필터를 배선**한다. [최신 배치 PDF·좌표](../../assets/logs/pcb_design/2026-11-06_voltage_upstream_placement/README.md) · [설계27 연결표](../../09_Electrical_Design/27_Voltage_2Ch_Schematic_Contract_Comparison_2026-11-06_ko.md). 기존 활성10net·X70개는 유지되고 새7부품14핀과 U1/U2의19핀은 미배선이다. J1-32/34·J2-7의 X, 모터 공급측 전압 채널·C7/C8 미반영을 구분한다. TPS 자체 검사 통과 화면은 확인했고 TMUX 자체 검사 결과는 별도 미보고다. 기존 전류/NTC 포트 순서·STM_3V3의 계약20과 차이는 별도 범위이며 새 STM_AVDD와 합치지 않는다. 기본 풋프린트의 TI 예시 대비 패드 차이는 후속 검토다. **Shield의 새 ERC/DRC·PCB 편집·실물·MCU 빌드/플래시는 미실행**이다. 설계26/39-2의 기준, 필기 완료 보고36-19, 실제 잡음/계수/잔차·정확도/보호 미검증,11/9·10휴무를 유지한다. 회로 추가는 사용자 직접 편집이며 기능별 공간·정렬을 먼저 고려한다.

- **별도 MVP 도면 정돈 완료:** 사용자 명시 위임으로 기존 `Tracked_Mobile_Robot_Wiring_RevB`를 A2의9개 구역으로 재배치해 원본에 적용했다. [편집 원본·적용 PDF·백업·검증](../../assets/logs/pcb_design/2026-11-06_mvp_schematic_layout_review/README.md).48부품·35net의 모든 핀 연결, 전원 포함67심벌·UUID·내장 정의가 동일하고 기존 설정의 ERC는 변경 전후0/0이다. Shield를 포함한 보호68파일은 동일하다. RevB의8월 WIP 전기 내용을 보존한 정돈이며 이후 실물 변경과 일치시킨 최종 도면/새 실물 PASS는 아니다. Shield 학습 재개점은 위 전단 배선이다. 이번은 로컬 후속이며 Git/Calendar/Notion 새 게시 없음.
- ACS71240 #5241/103JT-025 수령 보고와 GM1312/UT210E 외부 관측을 구분한다. 내장 센서·측정 ADC는 아직 구현/검증하지 않았다. 새 빌드/플래시 없음.

## 이전 학습·준비 이력 — 아래 '다음'과 미보고 상태는 각 기록 당시 기준

- **최신 학습37-3:** DS10693 Rev10 p139 Table74 RADC MAX6kΩ/CADC TYP4·MAX7pF, p140 Equation1, p143 Fig46, p145 Table83 VREFINT 취득 MIN10µs·시작 TYP6/MAX10µs를 구분했다. VADC에서 본 저항성 외부 모델은4463.863Ω이며14MHz·내부 최대값의 Equation1 경계10.451cycles→15cycles는 단순 모델 결과다. C1/C2와 채널 전환은 별도 검증해야 한다. 현재 main.c/.ioc PCLK2 명목84MHz, ADC 초기화/활성 없음. /6→14MHz·480cycles(취득34.286µs,12bit 포함35.143µs)는 시작 후보이며 구현/정확도 PASS가 아니다. 웹 DS Rev11의 페이지는 보유 Rev10과 구분했다. 다음37-4 잡음/처리, 이후38 기준 계기·39 합산. 사용자 필기 완료 보고는36-19까지이며37절 완료는 미보고다. 새 실물/GUI·펌웨어·외부 게시 없음. [11/5 진행](../progress/2026-11-05_progress.md).

- **11/4 직전 학습:**37-2를 작성했다. 정상 ON·명목 저항·C1=100nF의1차 근사에서Req_C1=24k||4.7k||48.002k≈3632.862Ω,tau≈0.363286ms.0→16V 계단의99% 잔차는160mV이며,정착에 설명용10mV를 허용하면t=tau×ln(1600)≈2.680238ms다.10mV는 승인 배분이 아니며 실제16V 인가 지시/전원 파형도 아니다. 가정 C2=100pF를 포함한 두 노드 수식 대조는2.682906ms. AN2834 Rev10 p17§3.2.8/Fig16,p27§4.2.6/Fig26의 외부/내부 입력 경계와 구분했다. 사용자 필기/실측 확인은 아직 없고 다음은37-3 ADC 취득·채널 전환이다. 새 GUI/SPICE·펌웨어·실물·외부 게시 없음.

- **최신 사용자 지시·해석 정정:** 장비 보유는 인지만 하고 오늘 원래 학습을 계속한다.36-19까지 필기 완료 보고. 사용자는 설명이 길다는 불만이나 축약 요청을 한 것이 아니라, 기준과 근거에 따라 잘 작성되면 길어도 괜찮다고 명시했다. Codex가 분량 축소 요구로 해석한 것은 잘못이다. 필요성·출처/조건·가정·계산/관측·판단/미결을 설명하고 설계 질문에 따라 절을 나눈다. 이미 제시한37 측정 시간·잡음,38 기준 계기·보정 계수,39 전체 예산 판단은 Codex의 편집 구분이며 사용자 요청으로 기록하지 않는다.37-1 자료 작성 후 다음은37-2 입력 정착과 허용 잔차다.37-1 읽기/실행 확인은 미보고이고100Hz·10개 평균은 설명용 예시다. 아래 실물 준비는 향후 참고이며 오늘의 다음 행동이 아니다. 기존 일정·실물·펌웨어 변경 없음.

- **사용자 후속 정정:** 온도 측정기도 보유한다고 확인했다. 기존 구매 기록의 GM-1312를 재개 기준으로 보되 실물 모델/열전대 수량·형태·표시 점검은 미보고다. 아래 직전 GM-1312 수령 미확인은 이전 상태다. MVP 잔여 작업 재개 질문으로 검증표/판정41·외부 온도 계획을 확인했다. 외부 전류·온도 관측 준비는 PCB/센서 ADC 없이 가능하나10/23 후속 분리 상태와 T005A PARTIAL/T007 BLOCKED는 유지한다. 제외한 rail-off 조사나 완료 주행/1m/S0 관측을 자동 복원하지 않는다. 다음 실물 시작점은 비통전 상태의 온도계/프로브 표시·부착 구성 확인이며 구동 시간/열 수치 기준은 기존 미정 상태다.

- **최신 장비 상태:** 사용자 보고로 #5241 전류센서·103JT-025 NTC·UT210E 수령. GM-1312/100nF 수령은 이번 보고에 없으며 수량/라벨/동작 검사는 아직 미보고다. 다음 실물 권장 순서는 무전원 NTC 저항/온도 반응 → 공급/배선 확인 후 전류센서 무전류 영점 → 준비된 제한 DC 부하에서 비교다. MCU ADC 구현/정밀 기준 경로/모터 정량 시험은 별도 준비가 필요하다. 도착을 정확도·보호 시험 PASS로 기록하지 않는다. 기존 필기36의 다음 잡음/정착/취득 작업은 아래대로 남아 있다.

- **11/4 후속 학습 재개:** [학습21의36절](../../07_Embedded_Learning_Notes/01_Concept_Notes/21_Voltage_ADC_Tolerance_Isolation_and_Discharge_Lab_ko.md#36-전체-전압-오차-예산--회로-기여량을-같은-기준으로-모으기)에서 회로·ADC·VREFINT 다음으로36-14~36-19 온도 모델을 작성했다. 기존26절의5°C·가정 TCR 표를 재사용해 보정 후 전달비 A(T)/Acal와 VREFINT(Tcal)/VREFINT(T)를 연결했다. 보정25°C는 비교 가정이고 실제 키트 TCR/부품 온도/전체 잔차는 미정이다. DS10693 Rev10 p145 TCoeff TYP30/MAX50ppm/°C와 공장 보정30°C를 구분했으며5°C·16V의약±4mV는 선형 규모 비교다. 다음은 잡음·입력 정착·ADC 취득/10Hz 처리 조건, 이후 기준 계기/전체 판정 경계다. 자료 작성 완료와 사용자 이해 확인을 구분하며 새 실물/GUI 시뮬레이션/구매 없음. 이번 후속은 로컬 갱신이며 아래 마감 게시 범위에 포함하지 않는다.

- **11/4 마감 후 일정 조정:**11/9월·10화는 프로젝트 작업 없음. [11/4~15 계획](../plans/2026-11-04_to_15_PCB_Laptop_Work_Plan_ko.md):11/4~8 전체 오차 예산/설계 판단,11/11~15 준비된 전압2채널 KiCad 초안/ERC 목표. 필요한 추가 해석 선정/실행은11/8·11, 변경 영향 재확인은11/14. Calendar 누락 지적 후 작업일10개를 종일·한가함·알림 없음으로 실제 등록/개별 재조회했고11/9~10은비웠다. [일정ID/근거](../../assets/logs/pcb_design/2026-11-04_calendar_plan_sync/README.md). 실제 작업 시각은 미정이며 다른 개인일정 변경 없음.

- 11/4 현재 README/메모리/계획·폴더 관리를 점검했다. [점검·마감](../progress/2026-11-04_progress.md)의 게시 영수증이 이번 외부 반영 근거다. 아래11/3 작성 중 게시 미실시 문구는 당시 상태다.

- 필기30~35 순차 진행을 사용자가 요청했다. 30 전원 경로 → 31 공급점 → 32 TPS MR/CT/RESET → 33 TMUX/주변 부품 → 34 전원 상태 → 35 결정/검증.
- [학습21의30절](../../07_Embedded_Learning_Notes/01_Concept_Notes/21_Voltage_ADC_Tolerance_Isolation_and_Discharge_Lab_ko.md#30-nucleo의-vdd와-vdda-전원-경로) 작성. 공식 C04/UM1724와 보유 DS10693 Rev10 대조로 +3V3→JP6→VDD→L1→SB57→AVDD→MCU VDDA 경로 및 CN7-16/5·CN10-7 식별. 실제 리비전/점퍼·부하/파형은 미확인이다.
- 사용자의 다음 진행 요청으로31절을 작성했다. TPS VDD의 공급/감시 겸용을 근거로 TPS/TMUX 공통 AVDD(CN10-7) 공급을 상세 설계 기본 후보로 유지했다. IDD typical 소계37.3µA, maximum 행 소계70.7µA; RESET→SEL 부하/과도 등을 포함한 전체 상한이나 전원 적합성 보증이 아니다. 분압 전류는 VRAIL 공급이다.
- 32절 TPS 핀 연결 초안: MR 미사용 개방, CT 우선 개방, RESET→TMUX SEL1/SEL2, 전원 VDD–GND100nF 세라믹 후보. 사용자 지적 후 Rev.E p7 표를 시각 대조하여 CT-open tD를 **MAX50µs**로 정정했다(MIN/TYP 공란). 이전 typical/nominal 해석은 오류다. tSTRT에 중복 가산하지 않는다. CT 추가로 빠른 하강의 검출 지연이 해결되는 것은 아니다. MCU NRST/ARM 연결 변경 없음.
- 33절 TMUX 연결 초안: PW/TSSOP를 핀 설명 기준 후보로 사용, 두 독립 분압 신호→S1/D1·S2/D2, RESET→SEL1/2. 미사용 SEL3/4·S/D 접지는 프로젝트 선택, 별도 전원100nF 후보. 내부 TYP6MΩ 풀다운과 외부47kΩ은 구분한다. TPS VOH MIN0.8VDD/VOL MAX0.20V와 TMUX VIH MIN1.2V/VIL MAX0.45V를 원문 렌더에서 대조했다. 유효 공급/부하 조건의 논리 호환성이며 전원 순서 전체 보증은 아니다.
- 34절 전원 상태 흐름 작성: 시작/정상/하강/완전OFF/복귀. TPS p9 Figure6-2에서 얕은 저전압 복귀tD와 최소 동작 전압 미만에서의tSTRT 조건을 구분했다. CT-open tD를 기동에 중복 가산하지 않는다. VPOR 아래 RESET은 미정, 완전OFF는 TMUX 자체 보호/누설 규격을 적용한다. TMUX p4 저전압 신호 범위·p7 공급 전이·p6 VDD0 누설을 구분하고 전체 보호 PASS는 보류했다.
- 35절 후보 판단 작성: TPS3840PL30–TMUX1511을 후속 계산의 기준 후보로 유지, 최종 부품/제작 승인은 보류. 공급 취출/부하·하강 보호·완전OFF·복귀 유효성·정확도별 필요한 증거를 정했다.0.1%/100pF/고정30µs는 비교/가정이며 실물 선정으로 확대하지 않는다.30~35 설명 자료 작성 완료와 사용자 확인·전체 설계 완료를 구분한다.
- 35절까지의 마감 재개점은36 전체 전압 오차 예산이었다.11/4 후속으로 첫 회로 표를 작성했으며 다음은 위 최신 학습 재개점을 따른다. 기존 제안0~16V DC·보정 후±0.10V·주위20~30°C·결과10Hz를 유지하고, 기준 계기의 경계·중복 합산/미정0처리 금지·실제 보호 미결을 계속 추적한다.
- 새 시뮬레이션/제작 CAD/MCU/구매 변경 없음. 11/4 문서/학습/근거38파일의내용커밋92f6933을개발브랜치에push하고원격일치를확인했다. Notion기존5페이지/Calendar기존근거정리일정을갱신·재조회하고무관한19파일hash를보존했다. 별도현재학습시간블록은없으며기존일정시간은유지했다. [11/4 마감·게시영수증](../progress/2026-11-04_progress.md)이최신이며아래10/31은이전기록이다.

## 10/31 마감 당시 재개점 — 이전 이력

- **오늘 한 일:** 사용자 TRAN에서 고정30µs 검출 지연과 가정한 빠른 하강을 확인했고, 보호 부하 포함 ±0.1% OP 최대/최소 VADC2.37547/2.36724V를 확인했다. TMUX1511·STM32·TPS3840의 조건별 규격, 기준 계기/온도 오차, VIT−/VIT+·하강/복귀 지연을 학습했다.
- **마지막 학습:** VIT−는 하강 문턱, VIT+는 복귀 문턱. PL30 명목3.0/3.1V, 하강 tP_HL 뒤 RESET LOW, 복귀 tD 뒤 HIGH. 완전 OFF의 tSTRT와 CT-open tD 중복 가산 금지.
- **다음 첫 작업:** Nucleo의 실제 VDDA/VDD 전원 경로와 취출 지점을 확인하고, TPS3840PL30–TMUX1511 연결 초안의 MR/CT/SEL/디커플링·시작/하강/복귀 조건을 정리한다. 이후 후보 채택/남은 실측 조건 → 전체 ±0.10V 오차 예산 → 준비된 제작 회로도/ERC로 이어간다.
- **현재 연결 초안:** 실제 STM ADC rail VDDA → TPS3840PL30.VDD/TMUX1511.VDD, PL RESET → SEL1/2. 실제 Nucleo 취출/필터 경로는 아직 미확인; 임의 전원 합선/NRST 연결 지시가 아니다.
- **검증 경계:** 회로 계산·부품 조건 검토 단계로 진행 중이다. 실제 VDDA 파형·무전원 핀 보호·전체 정확도·제작 회로도는 미완료다. 0.1% 저항은 비교 조건이며 구매 결정이 아니고, C2=100pF와 전원 하강 기울기는 학습용 가정이다. 제작 쉴드/MCU·빌드/플래시·실물·구매 변경 없이 기존 MVP PARTIAL/OPEN과 AI/배치 후속을 유지한다.
- **저장 모델:** 03_10 느린 검출 지연, 03_11 빠른 하강, 03_12/13 보호 부하 포함 최대/최소 OP. 공통 워크북 TRAN은 `.tran 100n 10.1m 9.99m 100n`, VADC/VDDA커서10.040ms. 원본은 그대로 보존했다. 03_12/13 공차 비교는 OP다.
- **계산/부품:** K6.747204165; 공차 환산 +27.7924/−27.7536mV. RON2typ/4.5maxΩ, IPOFF10nA@25°C 행과2µA 전 온도 행 구분. 2µA×47k=94mV로 보호 PASS 판정 금지. UT210E만으로±0.10V 입증 불충분.
- **학습 방식:** 사용자 GUI 실행, Codex 근거/계산/읽기검토. 완료 RC·공차·두 점 보정 반복과 독자 시뮬레이션/빌드 없음. 데이터시트는 판본·쪽·표/행·조건까지 안내한다. 사용자 요청 없는 subagent 사용 금지.
- **남은 구현:** 실제 ADC 취득/보정·NTC 공급안·전압2채널 보호의 제작 쉴드 반영은 미완료. 센서/계기 수령 새 보고 없음.
- **근거:** [학습21 · 19~29절](../../07_Embedded_Learning_Notes/01_Concept_Notes/21_Voltage_ADC_Tolerance_Isolation_and_Discharge_Lab_ko.md) · [설계26](../../09_Electrical_Design/26_Voltage_ADC_Component_Conditions_and_Control_Draft_2026-10-31_ko.md) · [근거/저장 모델](../../assets/logs/pcb_design/2026-10-31_voltage_adc_closeout/README.md) · [10/31 마감](../progress/2026-10-31_progress.md) · [Notion 학습](https://app.notion.com/p/408a7326f87b8115b9aac4609cb40455)
- **정리:** 문서·인수인계·선택 Git/push·기존 Calendar 시간 보존·Notion 전체. 실제 게시 결과는10/31 근거의 publication.json을 따른다. 아래는 당시 이력이다.

## 이전 재개점 — 추가 GUI 실습 전 이력

- **마감 후 새 작업:** 사용자 제안으로 기존 전원/보호 결정 전에 전류 RC·NTC 모델 확인을 추가했다. [순서·모델·결과](../../09_Electrical_Design/KiCAD/Simulation/01_Current_RC/README.md). 전류 R1=12kΩ/C1=100nF의 독립 KiCad AC/계단 모델을 만들고 내보낸 회로를 내장 ngspice-46 DLL로 실행했다. fc132.6269Hz·상승 99% 도달5.526698ms, 해석해 비교 통과. GUI 실행/실물 NOT_RUN이며 부품 최종 채택은 아니다. 다음은 결과 설명 후 NTC 분압 전체의 DC/시간 응답 비교다. 기존 목표는 유지하고 오늘 순서만 조정했으며 전 단계를 오늘 완료한다고 약속하지 않는다. 이번 추가 작업은 로컬 저장이며 아래 마감의 외부 게시에 포함되지 않는다.

- **이번 마감:** [10/28 기록](../progress/2026-10-28_progress.md). 전류/온도 명세에 센서 단독 검증 방법과 미확정 조건을 보충했다. 입력계·전체계 시험 설계 완료와 센서 단독 실행 명세 미완성/실물 NOT_RUN을 구분한다. [게시 근거](../../assets/logs/pcb_design/2026-10-28_design_closeout/publication.json). 아래 과거 마감/미게시 문구는 당시 이력이다.

- **최신 결과:** 사용자 일괄 작성 요청으로 [전류22](../../09_Electrical_Design/22_Current_Channel_Verification_Spec_2026-10-27_ko.md)·[온도23](../../09_Electrical_Design/23_Temperature_Channel_Verification_Spec_2026-10-27_ko.md)를 완성했다. 전류 입력계4.4mV/G1.1mV·온도1°C/G0.25°C의 시험용 기준, 보정/독립점·장비 적합성·절차·회차 양식을 정했다. 제조사 달성값이나 제작 승인이 아니다. [계산/시험표](../../assets/logs/pcb_design/2026-10-27_monitoring_verification_spec/README.md), 실물 NOT_RUN. 정밀 전압 기준/기준 저항·조립·ADC 수집 구현은 준비 확인 전이다.
- **시뮬레이션 뒤 복귀할 기존 설계:** NTC 여기/ADC 기준과 무전원 입력 보호의 남은 선택을 정리하고 전압2채널 분압/보호로 연결한다. 정밀 장비 확보를 기다리며3-1부터 반복하지 않는다. 독립 시뮬레이션 파일만 추가했으며 기존 쉴드 CAD/BOM·MCU·실물 변경 및 구매 없음.

- **최신 학습 자료:** 사용자 요청으로 [3-1 보충: 전체 측정과 입력계 정확도](../../07_Embedded_Learning_Notes/01_Concept_Notes/19_Total_Measurement_vs_Input_Chain_Accuracy_ko.md)를 [Notion](https://app.notion.com/p/406a7326f87b81d0a897f34791e226c8)에 저장했다. 본문13개 절/가상 예시를 재조회했고 기존 시작점·3-1에 연결했다. 센서 포함 전류 기준과 센서 제외 전압 기준의 범위를 구분한다. 새 3-5장이 아니며 자료 작성·Notion 게시만 완료, 실제 시험 NOT_RUN. 당시 다음은3-1 기준 검토였으며 현재는 상단 명세22/23으로 구체화했다.
- **최신 요청/결과:** 최종 AI 접목 목표에 대해 [노트북 AI 확장 계획](../plans/2026-10-27_Laptop_AI_Integration_Plan_ko.md)을 문서화했다. Ryzen 7 5800H/RTX 3050 Ti 4GB/약16GB RAM 확인, YOLO11n·단일 person 인식/방향 판단·독립 감시·로그/시험 기준을 후속 시작값으로 정했다. 사용자는 **문서화만** 요청했다. 설치·모델/코드·추론·구동·CAD 변경 없음, 성능 미측정. AI 구현을 자동 시작하지 않는다. 현재 PCB 다음 작업은 상단의 전원/보호 설계다. 추가 컴퓨터 구매나 기존 MVP 인수 조건 변경도 없다.
- **최신 추가 평가:** 동일한 설계 철학으로 [MVP 과정 평가42](../verification/42_MVP_Design_Philosophy_Assessment_2026-10-27_ko.md)를 작성했다. 안전 책임/재시작 방지·단계별 검증의 강점과 K2 관점 대조·통신 지연 여유·일부 인수 조건의 부족을 구분한다. 제한 기능 성과/전체 인수 미완료, 기존 제외/후속 범위 유지. 새 시험이나 작업 순서 변경이 아니다.
- **최신 요청/결과:** 유사 프로젝트의 센서/PCB 선정·시스템 아키텍처와 현재 진행을 비교했다. [보고서21](../../09_Electrical_Design/21_External_Project_Monitoring_Architecture_Review_2026-10-27_ko.md): Waveshare UGV01/General Driver·ODrive v3.5·VESC6.5 RevB의 공식 자료 대조. 현재 분담/홀/NTC/분압 방향은 타당하나 전압2·전원/보호 결정과 한 채널 실측이 남았다. 작성자 이유/도면 사실/분석 해석을 구분했다. 새 부품 채택·CAD·시험 없음. 외부 게시 상태는10/28 마감 기록을 따른다. [10/27 기록](../progress/2026-10-27_progress.md).
- **이전 학습 자료 마감:** “3-X 학습노트를 전부 만들어놓은 다음 정리” 요청으로 [학습 목차](../../07_Embedded_Learning_Notes/01_Concept_Notes/README.md)에 3-1~3-4 네 편(15~18번)을 작성했다. 12~14번 수집·평균·PWM·오차 예산·후보 판단도 함께 마감했다. 모든 숫자 예시는 명목 계산/가상 예시로 구분했다.
- **복습 자료:** [16절 학습 노트](../../07_Embedded_Learning_Notes/01_Concept_Notes/11_Monitoring_ADC_Requirements_RC_and_Sampling_ko.md), [Notion 비공개 학습 노트](https://app.notion.com/p/403a7326f87b816f8115fbe2c995f8f0). 식의 목적·값의 출처·단위·예시·가정을 생략하지 않는다. 문서 작성으로 사용자의 이해도나 설계 승인 여부를 추정하지 않는다.
- **목표/진행:** 신뢰할 수 있는 모니터링 입력 설계. 2장은 2-6, 3장은 3-4에서 끝낸다. 시험 범위·합격/보류·보정 독립점·PWM/시간·유효성·MON-L01~08 시험표를 작성했으며 실제 시험은 NOT_RUN이다. 시험용 입력계 예산은 명세22/23에서 정했다. 최종 제작 성능·실물 장비/연결 확인·부품 확정은 남았다.
- **학습과 실행 구분:** 3-1~3-4는 필요 개념의 참고 자료다. 자료 작성으로 사용자 학습 완료를 추정하지 않되, 이미 명세화한 내용을 처음부터 반복하지 않는다. 실물 조작/새 시험은 준비 조건이 충족된 별도 회차에서 시작한다.
- **NTC 결론:** R3/NTC 분압, 공통 여기/기준 전압의 비율 상쇄, R4+(R3||NTC) 필터를 설명했다. NTC STM 공급 B안과 10k/1k/100nF는 추천 후보다. PC2 FT의 무전원 도통을 일반 다이오드 그림으로 확정하지 않는다. R4는 전류 제한·필터의 일부이며 역급전 차단 보증이 아니다. C3의 NTC 쪽 방전 경로와 ADC 쪽 국소 경로를 구분한다.
- **수집 후보:** 채널별100Hz·100ms 블록10개 평균은 첫 DC 비교 조건 제안,1kHz와 비교한다. 최종 운용 설정이 아니다. 2-5 예산 배분도 설명용 미채택이다. PWM/alias·보정 후 정확도·전체 응답은 미검증이다.
- **전류 결론:** #5241 nonratiometric, 44mV/A. 12k/100nF 이상 모델은 fc132.63Hz·1% 잔차5.53ms·19kHz 진폭비0.00698. 누설1µA 한계 모델은 12mV/0.273A이지만 실측·보정 후 오차가 아니다. 이 때문에 필터 성능만으로 부품을 확정하지 않는다.
- **ADC 결론:** [계산 JSON](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/reports/current_adc_acquisition.json). 외부 C 없는 모델의 0.25LSB 유효 획득1.23086µs와 외부100nF의 단일 전하 공유0.230984mV/0.2867LSB·회복τ1.2ms는 별개 모델이다. 14MHz/480cycles는 후보, 6채널210.86µs는 트리거/소프트웨어 제외 계산이다. 긴 획득 시간으로 DC 누설 오차를 없앨 수 없다.
- **CAD/범위:** [쉴드 README](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/README.md). 현재 22부품·미배선32개, 전류2/온도2만 있다. 실제 J1-16 STM_3V3 공통 공급, J3/4=1전원2GND3출력, J5/6=1NTC노드2GND. 전체 목표 ADC6+CAN과 별도 EXP 공급/커넥터 계약은 미적용 부분이 있다. CAN·전압2·LDO·보호 설계/기구 적합성 미완료, 제작용 아님.
- **작업 경계:** CAD/BOM·펌웨어·MCU 빌드/플래시·실물 조작 없음. 사용자는 기존 진행 순서 유지와 공간 검토 후속을 지정했다. IMU 기존 위치/배선을 유지하며 쉴드 완성을 MVP 선행으로 추가하지 않는다. MCU 코드 입력·빌드/플래시/실물은 사용자, subagent는 명시 요청 없이 사용하지 않는다.
- **이전 마감 근거:** [10/26 마감](../progress/2026-10-26_progress.md), [10/25 학습 이력](../progress/2026-10-25_progress.md), [이번 게시·검사 영수증](../../assets/logs/pcb_design/2026-10-25_chapter3_closeout/publication.json). 과거 미게시 문구와 이전 영수증은 당시 이력이다.

## 완료한 MVP 시연과 유지할 판정

- **완성본:** [통합 시연149초](../../assets/videos/wifi_mvp/2026-10-24/final/TMR_MVP_Final_2026-10-24.mp4). 기존65초 탁상 시연 전체 + 카펫 전진/선회 + 두 번째 S0·래치 유지·S2·STM reset·새 ARM·재주행을 같은 디자인으로 연결했다.1080p30/H.264/무음, 전체4470프레임 디코딩 오류0·21표본 검토·원본 보존/바탕화면 사본 해시 동일. [명세·한계](../../assets/logs/wifi_link/2026-10-24_carpet_s0_demo_run01/README.md).
- 카펫 동기 수정 완료: 새 두 영상은 화면=카메라−0.7667초이며 기존 편집보다 화면을1.2667초 늦췄다. 원본9구간18전이·출력5구간10전이 대조, 출력 표본 잔차 최대약0.133초다. 공통 시계가 없어 지연 계측·정확한 동기를 주장하지 않는다. 카펫100×150cm/1m 이상은 사용자 보고, 원시 TEL JSON 없음.145.6초 종료 화면은 DISARM3625 OK·IDLE/DISARMED·요청/PWM/CPS0·count239/4215. 리셋 전후 count를 합산하지 않는다. 최종 전원 분리·셀 전압은 미보고다.
- 사용자가 ESP 플래시 성공·새 UI 정상·배터리 단독을 확인했다. PAGE 밖/기존 제어 JS 보존과 PC105검사·Chrome4너비 검증은 저장되어 있다. 보드 이미지 readback과 새 UI 실시간 비용은 미확인. 이전 v5.2 앱최대0.6/0.6/0.8ms는 UI 수정 전 근거다.
- **완료:** v5.2 IDLE/속도0/전진 분석, 운용 문서, README 정보 요구사항 MVP-012, 대표 영상 제작. **유지:** 전체 MUST/T-DOC-001 미완료, T005A PARTIAL/T007 BLOCKED, 과거 통신/UI 원인OPEN. rail-off 제조사 검토는10/17 수행·후속 제외됐으므로 반복하지 않는다.
- 사용자 “영상까지 끝나면 정리”에 따라 문서·진행·해당 Git·기존 Calendar3일정/Notion2페이지를 마감했다. 영상·관련194파일 커밋9bc2499의 원격 일치와 외부 재조회를 확인했다. 실제 게시 결과는 [오늘 마감](../progress/2026-10-24_progress.md)과 closeout 영수증을 따른다. 이전 전원 마감 영수증을 이번 게시 증거로 사용하지 않는다.
- control200ms/TEL250ms/STM300ms, cap150/200‰·gain960/930·k1687/19500 유지. MCU 빌드·플래시/실물 조작은 사용자. 사용자 요청 없이 subagent 사용 금지.

## 이전 전원 조정 회차 참고

- 전원 재설정 후 두 보드 연결 전압5.02V, 로봇 최종 실측 중량3.25kg(사용자 보고). 새 로그153.124초/전·후진·좌우회전16개 비영 명령 구간에서 집중·버튼 유지 중 지연성 DISARM0건, TEL 최대126.3ms(비영 명령120ms), 제어 상태 최대80.1ms다. 이전 전진/좌회전 정지 근처 TEL287.9/219.2ms보다 긴 공백이 줄었지만 재부팅도 동반되어 전압 인과관계는 OPEN이다.
- [비교 보고서](../../assets/logs/wifi_link/2026-10-23_power_adjusted_drive_run01/comparison_ko.md)와 [비교 JSON](../../assets/logs/wifi_link/2026-10-23_power_adjusted_drive_run01/comparison.json)을 먼저 읽는다. TEL2553개/153.124초, 제어·송신 이력114.752초(초반history3600개 삭제). 전진6·후진3·좌회전3·우회전4 구간이다. 물리 이동시간/거리 인수 회차로 확대하지 않는다.
- 이전 전원 조정 회차는 boot2737441136/session2. DISARM1710/seq770061694 OK, IDLE·DISARMED/DISARM·요청/PWM/CPS0, count31912/37642 고정2.9초였다. 해당 마지막 정지는 motion=null인 window blur 경로다. 재접속/trace error0, drop/err0. 이번 귀가 후 최신 회차와 소급 혼합하지 않는다.
- 전원 기록: 조정 전 무부하5.03V/보드 연결4.96V; 목표5.10V 제시 후 최종 보드 연결5.02V. 최종 실제 무부하 값은 미보고다. USB 저항 부하에서 USB4.85~4.87V/0.93A·XL OUT5.00V·제공된 배치도 기준 CC LED꺼짐. 정확한 전류 제한A/순간 파형·두 보드 각각의 입력/3.3V는 미확인이다. 모터 전류/열적 적합성 검증이 아니다.
- 중량 최종3.25kg은 사용자 실측 보고이며 앞선3.2/3.1kg을 대체한다. 저울/불확도·구성품별 내역은 미보고다. 과거 회차에 소급 배정하지 않는다.

## 보존할 재개 조건과 이전 미결

- **노트북 재개:** 상단 전류 RC 결과 설명 → NTC 모델 비교 → 기존 전원/보호 미결과 전압2채널 설계로 진행한다. **집/MVP:** 기존 인수 판정과 사용자 제외 범위를 유지하며 새 물리 작업 시각은 추정하지 않는다.

- 귀가 후 잔여 인수 대조는 보고서39, 전달 경로/관측 설계는 보고서40에 완료했다. v5.2 구현·PC 검증과 실제 브라우저3조건 관측을10/24 완료했다. 추가 반복 없이 상단의 기존 인수 경계로 복귀한다. 기존200/250/300ms 제한과 완료91 PC 감사·거리/단절 시험 자동 반복 금지를 유지한다.
- 이전 [전진 자동 정지](../../assets/logs/wifi_link/2026-10-23_forward_auto_disarm_run01/observations.json) TEL나이265.2≥250ms, [좌회전 자동 정지](../../assets/logs/wifi_link/2026-10-23_left_auto_disarm_run01/observations.json) control나이204.9≥200ms 및 실제 PAGE PC 재현 PASS를 보존한다. 이전 좌회전 누적 로그는 전진 사건도 포함해 독립 통계로 합산하지 않는다.
- 개선 원인을 전압으로 확정하지 않는다. 재부팅/연결 초기화 동반·Wi-Fi/노트북 조건 미통제·순간전압/brownout 계측 없음. 평소 TEL p95는 전후약90ms로 비슷하다. 장비가 필요한 새 관측은 필요성을 먼저 정리하며 MCU 입력·빌드/플래시와 물리 조작은 사용자 수행이다.

## 완료 범위와 남은 판단

- 지상1m `MVP-011 / REQ-ODO-001 / T-ODO-001` PASS는 거리/오차 기록 범위, ST-MVP-03/TK-MVP-03-05 완료다. run03/04 실측1002mm·평균1002.640333/1000.953333mm. 정밀도·직진성·자동1m 정지 보증이 아니다. run01 개략 기준선, run02 종료 ACK/연속 기록 누락 REJECTED 유지.
- 리포 알람: 과거 주행 중 설정값 아래 셀 전압에서 경고음→수동 전원 차단을10/23 사용자 확인했다. REQ-POWER-004/T-PWR-004 PASS — USER-REPORTED 감독하 운영 범위. 당시 전압·시간 미보고,10/20 BX100설정3.40V와 소급 동일시하지 않는다. 반복 저전압 시험을 요구하지 않는다.
- 전체 MUST/최종 MVP는 미완료다. UART전체 release·전원 전체 수용·엔코더 신호·물리 E-stop 정식 수용 경계는 [검증표](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)를 따른다.10/17 사용자 제외한 정격/도면 재검토를 재개하거나 모든 PARTIAL을 새 물리 숙제로 만들지 않는다.
- run02 수동 DISARM 여러 번 뒤 버튼 활성 보고의 원인은 별개 OPEN이다. v5는 설치 당시 소켓만 구독해 이후 응답을 놓쳤다. v5.1은 재접속/실제 send/클릭/focus loss를 기록한다. PC7검사와 정지 상태/run03/04 정상 수동 클릭 경로 확인을 이전 문제 해결로 확대하지 않는다.
- [DISARM PC 감사](../../assets/logs/wifi_link/2026-10-23_disarm_code_audit/review.json) 추가24+기존67 PASS. 이는 실제 연속 통신 신뢰성 보장이 아니다. 같은 감사·완료한 단절/복구·공중5/10/15cm·로컬 이미지 감사를 자동 반복하지 않는다.20cm는 사용자 요청 미실시로 유지한다.
- 기존 MG540 유지. `MVP-015 / REQ-THERM-001 / T-LOAD-001 / ST-MVP-04` 온도는 DEFERRED/NOT_RUN. 전류/ADC도 후속이며 장비 배송·열 기준을 MVP 선행으로 복원하지 않는다. 장시간/정격·열적 적합성을 주장하지 않는다.

## 고정 구성과 후속

- NUCLEO-F446RE + ESP32-S3 DevKitC + MDD10A. A=왼쪽/M1/JENC1/TIM3 inverted, B=오른쪽/M2/JENC2/TIM5 normal. UART STM PA9→ESP GPIO18, ESP GPIO17→STM PA10,공통GND,115200/8N1.
- 일반 cap150‰·순수 회전200‰·왼쪽gain전진960‰/후진930‰. 요청100mm/s→PWM144/150‰이며 실측 속도가 아니다. ESP ZERO_ONLY0·시험mode0, STM hook0 유지.
- 실물14톱니·대표피치9.64mm·1560counts/output rev, 초기 공통k=1687/19500mm/count, 지상 보정 아님. 궤도 중심 간격 실측약233mm/CAD228.31681mm; 유효 skid-steer 폭은 미보정이다.
- STM최종 출력/300ms timeout, browser CMD80ms·control200ms/TEL250ms, WS TEL50ms 유지. signed64 count문자열·sample/ARM metadata 보존. 새 MCU 변경/빌드/플래시 없음. 현재 로컬 PAGE hash는 이전과 같으며 보드 runtime hash readback의 새 증거는 아니다.
- 마지막 구매/수령 보고:103JT-025×2·Pololu5241×2·GM1312·UT210E 배송 대기, Vishay 100 nF 10개 보유·봉투 품번 확인(11/27),10k/1k/12k저항보유. 후속4채널/NTC/쉴드 계획 유지. CANableV2Pro·MCU-230보유, 통신미검증. ADS1115/PSU/탑재컴퓨터 추가 구매를 요구하지 않는다. MVP후 첫 기본 검증은 IMU다.

## 정리 규칙과 게시

- **“정리”는 문서화·진행상황·Git·Calendar·Notion 다섯 항목 전체를 뜻한다.** 이번 사용자 명시를 루트/프로젝트 AGENTS와 [workflow](CODEX_CONTEXT_WORKFLOW.md)에 반영했다. 별도 수행 여부를 다시 묻지 않는다.
- [현재 마감 기록](../progress/2026-10-25_progress.md), [다음 대화 프롬프트](NEXT_SESSION_START_PROMPT.md), branch `agent/dual-encoder-bringup`. 직전 전원 조정 마감에서는28파일을b81034a로commit/push·원격일치 확인했고 Notion4페이지/Calendar7일정을 재조회했다. 그 게시 영수증은 `assets/logs/wifi_link/2026-10-23_power_adjusted_closeout/`이며 이번 귀가 후/노트북 작업의 추가 게시 증거가 아니다. 이전1차 마감66b321f/c27c250와도 구분한다.
- HelloWorld build·LA Session2·과거 source_snapshot·10/18 monitorlogs의 별도 변경17개를 보존한다. 전체 일괄 stage하지 않는다. 서브에이전트는 사용자 요청 없이 사용하지 않는다.
