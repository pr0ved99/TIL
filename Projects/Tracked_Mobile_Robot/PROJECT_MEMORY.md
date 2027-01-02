# Tracked Mobile Robot Project Memory

## 1/3 마감 · [수리한 USB와 무선 기록의 대조](docs/verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)

- ROS 2 지면의 거리 제한 변경 후 USB 기동과 W 전진 1회를 확인했다. 2초 후 정지·반납했고 최종 누계는 좌 1,283·우 1,263이다. 옛 2,100카운트 기준을 넘는 실물 주행은 미검증이다.
- 이번에는 USB로 두 보드에 전원을 공급하며 Wi-Fi로 명령을 보냈다. [PC 조작기](05_ROS2_Integration/bench/nav2_first_goal/ros2_turn.py#L69-L86)가 USB 기록 갱신도 요구한다. 배터리 단독으로 전환하기 전에 무선 시각·순번·기동 번호, 단절 시 정지와 재출발 차단을 저장본으로 대조한다.
- ROOM-02 정지 센서 통합과 PC 모의 도착을 확인했다. 실제 이동 후 위치·정지 거리와 실물 Nav2 목표 주행은 남았다. 아래는 날짜별 이전 기록이다.

## 1/2 마감 · [실물과 모의 주행의 기준](docs/verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)

기존 설치판에서 ROS 2 수동 네 방향을 확인했다. 기본 상한은 2초이고 D 전용에서 5초를 선택할 수 있다. 16차는 출발 전 만료, 17차는 1.071초 구동 후 D 해제로 정지·반납했다. 전후진 속도 초과는 추후 목표 주행에서 평가한다.

[변경 코드](03_Firmware/tests/common_drive/ros_ground_travel.md) `b89e224f`는 ROS 2 지면 세션에서 2,100카운트 시험 제한을 해제한다. 브라우저 한도는 유지한다. 이후 [60 cm 모의 목표](assets/logs/sensor_design/2027-01-02_nav2_travel/README.md)에서 두 번 도착했다. 사용자는 STM32 Debug 빌드·Run 완료를 보고했다. ESP32는 1월 1일 설치판을 유지했다. 17시 51분 [USB 단독 기동](assets/logs/sensor_design/2027-01-02_dv1_ground_usb/README.md)에서 두 기동 번호가 바뀌고 MATCH·준비 잠금·정지를 확인했다. 변경 후 실물 주행은 아직 없다. 실물 목표 허용치와 제동 거리는 미확정이다.

## 1/2 · [통합 수동 조작기](05_ROS2_Integration/bench/nav2_first_goal/ros2_manual.md)

[기존 창의 11차 우회전](assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_11/README.md) 실측과 구분한다. PC에서 방향을 고르고 DV1 시작과 SET의 부호를 대조한다. 미리보기는 연결 없이 반복할 수 있다. 실물 모드는 한 방향 1회, 목표 절댓값 500 CPS·PWM 상한 18%다. 12~15차에서 2초를 썼고 16차부터 D 전용 5초 선택을 추가했다. 두 보드 설치판을 유지하고 [12차 통합 창 우회전](assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_12/README.md)에서 2초 구동과 정지·반납을 확인했다. PC가 마지막 SET과 RELEASE 거절을 모두 받았고 같은 세션의 LINK_OK·STOPPED·TIME_LIMIT까지 확인했다. [13차 좌회전](assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_13/README.md)에서도 2초 뒤 정지와 반납을 확인했다. 좌회전 순변화는 좌 −867·우 +742카운트였다.

[14차 W 전진](assets/logs/sensor_design/2027-01-02_common_drive/ros2_forward_14/README.md)에서도 양쪽 전진과 2초 종료·정지·반납을 확인했다. 마지막 1초 평균 속도는 좌 629.3·우 620.3 CPS로 목표 500 CPS보다 높았다. 후반 PWM 20개는 고정 FF 15%와 적분 보정 −1%p로 계산한 값과 일치했다. 적분 내부값과 실제 차체 거리는 미측정이다. 설정은 유지하고 속도 유지는 추후 목표 주행에서 평가한다.

[15차 S 후진](assets/logs/sensor_design/2027-01-02_common_drive/ros2_reverse_15/README.md)에서 실물 후진과 2초 종료·정지·반납을 확인했다. 통합 창의 네 방향은 카펫에서 각각 1회 확인했다. 후진 후반 속도는 좌 −636.9·우 −630.9 CPS다. 전후진 모두 마지막 1초에 적분 보정 하한을 가정한 PWM과 관측값이 일치했다. 통합 창에서 키를 놓는 조기 해제는 PC에서만 확인했다.

## 1/1 · 주행 소스를 읽을 때의 기준

- [실물 DV1](docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)은 STM32 `62ba191f`와 ESP32 `32eed90d`로 확인했다. 5차 시간 종료와 8차 수동 취소는 PC까지 정상 반납했다. 9차는 제어 소켓을 닫은 뒤 독립 기록과 육안으로 정지를 확인했다. 무선망 전체가 끊긴 경우와 실물 재접속은 미검증이다.
- [현행 소스](03_Firmware/TRK183_Drive_Names_ko.md)는 이전 시험 분리와 이름 변경을 거쳤다. DV1 통신 형식과 제어 한계는 유지했다. PC 검사에서 변경 전과 같은 계약 검사 6건이 실패했다. 1월 1일 오후에 [두 보드 빌드·설치와 USB 준비 잠금](assets/logs/sensor_design/2027-01-01_drive_refactor/README.md)을 확인했다. 변경 후 [10차 우회전](assets/logs/sensor_design/2027-01-01_drive_refactor/ros2_turn_10/README.md)에서 2초 출력과 정지를 확인했다. PC는 마지막 SET 거절 후 반납 확인을 마치지 못했다. 과거 문서는 당시 커밋을 기준으로 읽는다.
- [10차 이후 PC 우회전 창](05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)은 종료 보고보다 SET 거절이 먼저 와도 RELEASE 한 번을 보낸 뒤 기존 기한 안에서 정지·반납을 확인한다. [1/2 실물 11차](assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_11/README.md)에서 2초 구동 후 정지와 반납까지 확인했다. 11차는 속도 요청 37건이 모두 승인됐고, 거절 후 반납은 12차에서 확인했다.
- 노트북에서는 [PI 해설](03_Firmware/tests/common_drive/drive_pi_walkthrough.md)로 접수·출력 적용·실제 속도를 구분한다. [마감 기록](docs/progress/2027-01-01_progress.md)에 대조 범위와 미결을 남겼다.

## 12/31 · Nav2 입력 후보

[17건 재생](assets/logs/sensor_design/2026-12-31_drive_odometry/README.md)에서 USB와 무선 엔코더 순변화가 일치했다. USB 자이로 515개 중 단독 4차의 4개가 ESP32 이력에서 빠졌다. 누락 위치는 미확정이다. 제어 소켓만으로 정지 후까지 관측할 수 없어 USB 기록을 사용했다.

[EKF 재생](assets/logs/sensor_design/2026-12-31_drive_ekf/README.md)에서 STM32와 PC 시각 기준의 최종 위치 차이는 최대 0.010 mm, 각도 차이는 최대 0.178°다. 절대 위치 정확도로 해석하지 않는다. 별도 12월 14일 기록은 스캔 1,348건 모두 앞뒤 위치가 있었다. 이번 17건에 대응하는 스캔은 미확보다. [우회전 영상 재측정](assets/logs/sensor_design/2026-12-31_drive_reference/README.md)에서 궤도 외곽 중앙과 ROS base_footprint의 정의가 일치했다. 2초 회전에서 기준점을 다시 잡으면 13.12 → 13.05 mm, 궤도 외곽의 전후 직접 비교는 10.92 mm, EKF는 0.18 mm다. 원점과 궤간은 유지한다.

[ROOM-02 재생](assets/logs/sensor_design/2026-12-31_drive_room/README.md)은 12월 14일 별도 기록이다. 19회차 마지막 16개 스캔의 지도 일치율은 AMCL 적용 시 69.45%에서 97.40%로 높아졌다. 거울과 가림막 표시 부근은 44.09%까지 낮아졌다. 절대 위치 오차와 현재 장애물 여유는 확인하지 못했다. [89회차 가상 경로 대조](assets/logs/sensor_design/2026-12-31_drive_route/README.md)에서 이 구간과 최소 1.92 m 떨어져 있었다. 위치 차이 10 cm, 방향 차이 15° 이내인 실물 기록은 출발부터 64 cm까지 있었다. 이 비교 조건을 주행 한계로 쓰지 않는다.

[60 cm 목표 주행](assets/logs/sensor_design/2026-12-31_drive_goal60/README.md) · [회차별 비교](assets/logs/sensor_design/2026-12-31_drive_goal60/compare.html)　가상 차체의 정지 오차는 39.815, 50.096, 49.174 mm였다. 세 번 모두 추정 위치는 반경 50 mm 안이었다.

[Nav2 위치 허용 반경 50·30 mm 비교](assets/logs/sensor_design/2026-12-31_drive_goal30/README.md) · [거리와 감속 그래프](assets/logs/sensor_design/2026-12-31_drive_goal30/compare.html)　30 mm 설정에서 Gazebo 차체 중심의 오차는 23.255, 32.692, 25.210 mm였고 기존 50 mm 기준으로 3회 모두 통과했다. 마지막 전진 명령의 중앙값은 55.6 → 32.4 mm/s였다. 다음 PC 비교에는 30 mm를 우선 후보로 두며 실행 기본값은 50 mm로 유지했다.

## 12/31 · DV1 실물 4단계

- [검증 71](docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md) · 설치 근거는 STM32 62ba191f, ESP32 32eed90d. TRK183에서 PI는 DV1, PWM·P는 TX1이다. 원본 목표 200 ms, PWM 적용 20 ms, UART 감시 300 ms를 구분한다. 회신 도착 시간으로 출력 적용 시각을 대신하지 않는다.
- [같은 기동의 인계](assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)에서 ROS 2 좌우 0 적용과 반납을 확인했다. [단독 4차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)는 2초 출력·정지까지 확인했다. 무선 정지 증거만으로 PC가 LINK_OK를 받았다고 판단하지 않는다.
- [수정한 PC](05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md) c264b3af로 [단독 5차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)에서 LINK_OK·STOPPED·TIME_LIMIT와 두 정지 표본을 받았다. 속도 요청 38건 모두 승인됐다. [단독 6차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_06/README.md)는 302 ms 뒤 feedback·FAULT로 정지했고 재출발은 없었다. 정상 취소로 집계하지 않는다. PC 1ea5ee06은 SET 승인 대기 중에도 RELEASE를 보낸다. 수정 후 [7차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_07/README.md)는 해제 입력 약 366 ms 전에 PC가 OUTPUT_OFF·FAULT를 수신했다. 6·7차 모두 첫 PI 계산에서 왼쪽 0 CPS로 끝났다.
- [8차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_08/README.md)는 PC 849f7100의 5초 상한을 선택했다. 1,830 ms 출력 뒤 버튼 해제로 정지하고 재출발하지 않았다. PC에서 LINK_OK·STOPPED·RELEASE를 받았다. 6·7차 기동 차이의 원인은 미확정이다.
- [9차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)는 PC b4c02cf8이 ROS 2 제어 소켓만 닫았다. STM32 cancel로 정지했고 추가 PWM은 없었다. 4단계는 이 범위에서 마쳤다. 재접속 후 이전 명령 거부는 PC 모의 검사까지다. 실물 시험은 사용자가 직접 조작한다. 이전 1회 승인을 다음 구동에 재사용하지 않는다.

## 12/30 · 초기 설치와 송신 검사 당시 기록

- [TRK183 실물과 DV1 PC 검사](docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md). 양쪽 PI 설정 `bbd2afe4`, 이후 ESP32 종료 사유 표시 `9125390e`가 설치됐다. ESP32의 `new_offer`와 STM32의 출력 종료 사유, 정지 확인을 구분한다. 고정 FF 15% 우회전에서 500 CPS 목표에 마지막 약 1초 평균 속력은 좌 477·우 456 CPS였다. 속도 유지 성능은 Nav2 목표 주행에서 평가한다.
- 현재 TRK183의 목표 입력 상한 8,000 CPS와 PWM 상한 90%는 설정 범위다. 실측 절대 속도 1,000 CPS·순변위 2,100카운트 차단을 유지한다. 전원 상태는 [가장 최근 운용 기록](docs/handoff/CURRENT_MVP_OPERATION_RUNBOOK_ko.md)과 실제 배선을 구분한다.
- [범용 PI 경로](05_ROS2_Integration/bench/nav2_first_goal/common_drive.md)는 2단계 진행 중이다. 시작할 때 모드를 정한다. 원본 목표 유효시간 200 ms와 UART 감시 300 ms를 구분한다. 양쪽 속도 0은 세션 유지, 취소·만료는 종료다. DV1 송신 4종을 PC에서 확인했고 수신 검사가 다음이다. 보드에는 연결하지 않았다.
- 한 주제씩 설계를 논의하고 사용자가 펌웨어를 입력한다. 기존 코드·변경 이유·교체 범위와 코드를 제공한다. PC 판독기와 검사는 Codex, 보드 빌드·설치와 실물 조작은 사용자가 맡는다. 3단계에서 두 보드와 브라우저를 연결하고 4단계는 실물 검증과 확인된 문제 수정에 한정한다.

## 12/28 · ADC 진단 종료와 재개 원칙

- [검증 68](docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md) · 당시 STM32 설치는 [C-78](assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/README.md)이다. 로컬 Debug는 AIR48 0·QUALITY 1·RAW 1이다. C-76에서 SENSOR로 설치한 ESP32의 마지막 관측은 RESTART·구동 차단이었다. MATCH 복귀와 물리적 소등은 미확인이다. MDD10A B+선은 체결 상태다.
- [C-88](assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/README.md)은 구동 차단용 소스와 PC 검증까지 마쳤다. 기본값 0, 보드 미설치다. 전압·전류 100 ms, 온도 1초 평균과 기존 환산식을 유지한다. 전류 변화는 같은 전원 조건에서 구동 직전을 기준으로 본다. 전체 정확도와 자동 보호는 검증하지 않았다.
- 계획에 없던 진단은 재현된 문제를 구분하거나 합의한 목표에 꼭 필요한 경우에만 추가한다. 주행 제어 재개점은 [지면 우회전 기록](assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)의 출발과 회전 유지 조건 비교다. 공중 단측 시험을 반복하지 않는다.

## 12/27 · RevA.3 1호 현황과 결정

- MDD10A B+선은 와고에 체결돼 있다. C-60에서 엔코더 플러그를 교환한 뒤 왼쪽은 M1·J3·TIM3, 오른쪽은 M2·J4·TIM5로 확인했다. [현재 연결도](09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_K1_preflight.html#mount)
- STM32가 J3·J4 전류, J5·J6 온도, J7·J8 전압을 읽는다. 전류 센서 화살표는 M1A → 모터 A, 모터 B → M2A다. C-45 IMU는 INT PB1·RST PC4를 쓴다.
- 12/27 공중 시험은 C-67 `39e3a544` 설치판에서 진행했다. 그때 화면 제목은 C-48이었고 양쪽에 `TMR_AIR48_ENABLED=1`을 적용했다. 이후 C-76에서 센서 전용 구성으로 전환했다.
- C-67 설치 후 C-68 오른쪽과 C-69 왼쪽을 공중에서 따로 시험했다. 두 번 모두 선택한 쪽만 9%로 전진했고 정지 확인과 사용자 관찰이 일치했다. 간헐적 미기동의 원인, 양쪽 동시 구동·후진과 지면 제동은 미확인이다. 과전류·과열 자동 차단은 없다. [12/26 기록](docs/progress/2026-12-26_progress.md) · [검증 67](docs/verification/67_RevA3_C69_2026-12-27_ko.md)
- 미기동이 재발하면 같은 기동의 JSON `start67`에서 `sent`·`tx`·`check`·`why`와 USB 최초 중단 사유를 대조한다. 전압 독립점과 전류의 기준 구간은 12/27 저녁에 구분했다. 지면 회전과 실제 오도메트리, 실물 Nav2 첫 도착, 정밀 개선 순서를 유지한다.

**이 로봇의 ESP32 버튼**　HG-ESP32-S3-DevKitC-1의 안테나가 위, USB가 아래일 때 **왼쪽 `BOOT` 표기가 실제 리셋(EN)**이다. 오른쪽 `RESET` 표기는 GPIO0만 0 V로 내렸고 EN과 송신은 유지됐다. [검증 27 §4](docs/verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md#L58-L68)의 실측을 기준으로 안내한다. 모터 전원이 들어온 상태에서는 리셋하지 않는다.

## 12/23 당시 설치판과 벤치 구성

STM32 C-29 `8709c958`은 구동 차단 상태, ESP32 C-25 `0ffb0ff0`은 K1 전압 표시용이다. 159·176은 이전 주행 시험 버전이다. 사용자가 C-31 종료를 보고했고 두 USB 분리를 확인했다. B+선은 C-15부터 와고 쪽 분리·절연이다. 11월 직결 기록과 C-13의 연결 상태는 과거 구성이다.

J7·J8은 K1 전압, J3·J4는 Pololu 전류 출력, J5·J6은 다음 검토 후보인 온도 입력이다. 직류 비교에는 전류 센서 두 개를 직렬로 썼다. 실제 좌우 모터별 배치와 전 범위 정확도는 미검증이다. 기동 오류 표시는 이후 통신 점검 때 다룬다. 지면 회전 유지·오도메트리·실물 Nav2와 첫 도착 이후 정밀 보정 순서는 유지한다.

[검증 60](docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md) · [종료 배선](09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_K1_preflight.html#mount) · [재개점](docs/handoff/NEXT_SESSION_START_PROMPT.md)

## 12/21 결정 · 실물 Nav2 첫 도착을 우선한다

사용자와 정한 순서는 기본 동작 → 지면 회전·정지 거리 → 오도메트리와 ROS 2 센서 통합 → 실물 Nav2 첫 도착 → 기준 주행 기록 → 정밀 보정과 개선 보고서다. 안전·정지 문제와 다음 단계 진행을 막는 결함은 발견 즉시 다룬다. 기본 동작이 확인되면 모터 전 범위 특성 조사나 작은 좌우 편차 조정으로 다음 단계를 미루지 않는다. PCB 1호 검수는 병행한다.

[162회차의 왼쪽 후진 +4‰](assets/logs/sensor_design/2026-12-21_sensor_link_162/README.md)는 PC 비교 후보로 보관한다. 설치한 159 화면의 우회전 D에는 적용하지 않는다. [실물 주행 계획과 개선 기준](05_ROS2_Integration/bench/nav2_first_goal/README.md)

## 12/21 새벽 당시 · SENSOR-LINK 161 마감

설치 기준은 159 화면과 공중 좌회전 GLL5다. 출발은 좌 −95·우 +90‰, 이후 양쪽 목표 속력은 400 CPS다. 10건 모두 완료했고 첫 PI부터 마지막까지 왼쪽 후진 평균 387.35, 오른쪽 전진 평균 394.17 CPS였다. 양쪽 정지·S0 잠금·S1 OFF를 확인했다.

출발 설정을 유지하고 왼쪽 후진의 기본 듀티만 PC에서 비교한다. +4‰는 검토 후보로 남겼다. 일반 ROS 주행은 차단 상태다. PCB 1호 접점 검수와 지면 회전·오도메트리·실물 Nav2 검증이 남아 있다.

[검증 59](docs/verification/59_Pivot_PI_2026-12-21_ko.md) · [다음 세션](docs/handoff/NEXT_SESSION_START_PROMPT.md) · [1호 검수표](docs/verification/51_RevA3_First_Board_Inspection_ko.md)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

104회차 펌웨어를 두 보드에 적용했다. 105회차 공중 전진 5초에서 좌 500·우 320 CPS로 목표를 나눴고 감속 후 2.5초 평균은 좌 500.8·우 318.4 CPS였다. 지면 정지 거리와 실물 Nav2 도착은 미확인이다.

12/18~19 예정 작업은 비우고 20일 일요일 휴식도 유지한다. 21일에 ROOM-02 후반 저속 요청 8건과 PCB 1호 검수부터 재개한다. PCB 첫 보드 판정은 12/24로 조정했다. 실물 Nav2 도착 후 D항 도입을 판단한다. 104회차 직접 수정과 모의시험 생략은 해당 회차에 한한다.

[검증 58](docs/verification/58_Independent_PI_2026-12-18_ko.md) · [일자별 계획](docs/plans/2026-11-27_TMR_Daily_Plan_ko.md) · [실측 그래프 PDF](assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf)

## 12/17 · SENSOR-LINK-71 · 전진 비교와 후진 출발 확인

[실물 비교](assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/README.md) · [전진 그래프](assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/speed_comparison_ko.pdf) · [구간별 기록](assets/logs/sensor_design/2026-12-17_sensor_link_71/after_fix/intervals.csv)

사용자가 STM32의 같은 시각 보고를 피하는 수정안을 적용하고 다운로드했다. ESP32는 70회차다. 공중 전진 300 CPS에서 OFF·P·PI 모두 보고 7회·2/2로 끝났다. USB 후반 약 0.5초에서 평균 절대 오차는 각각 35.0·30.9·15.0 CPS였다. 각 1회 측정이다. 후진 OFF는 첫 중단 뒤 15시 38분에 7회·2/2로 완료했다.

오른쪽이 후진 출발 직후 멎은 구간이 있어 구동부 간섭과 출발 재현성을 먼저 확인한다. 후진 P·PI는 보류했다. 사용자 종료 보고는 S0 잠금·S1 OFF·LiPo 분리이며 재잠금 후 서로 다른 상태 20건 모두 비상정지·좌우 출력 및 속도 0이었다.

## 12/17 · 공중 시험 준비와 종료 보고

같은 배선과 시험 구성에서 사용자의 “S0 잠금·S1 OFF” 보고는 LiPo 분리까지, “다시 연결해 준비 완료” 보고는 B2와 S2까지 마쳤다는 뜻으로 받는다. 전원과 스위치 단계를 하나씩 다시 묻거나 반복하도록 하지 않는다. 사용자 보고와 센서 확인을 구분한다. 무응답으로 조작을 추정하지 않는다. 기록과 보고가 충돌하거나 이상이 있으면 필요한 차이만 확인한다.

## 12/17 · SENSOR-LINK-70 · 당시 기록 · 빌드 확인과 다음 비교

[두 보드 변경점](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

다음은 전원 구성과 설치판을 확인하고 USB 전원에서 새 화면·출력 잠금을 검증하는 일이다. 이후 공중에서 300 CPS를 기준으로 OFF·P·PI의 전후진을 비교한다. 지상 정지 거리와 좌우 독립 목표를 확인한 뒤 Nav2 목표 도착을 실측하고 D항의 필요성을 검토한다. PCB 1호 검수는 병행한다.

## 12/17 · 펌웨어 변경 안내 방식

다음 펌웨어 변경부터 파일명과 함수, 기존 코드에서 찾을 위치, 수정·추가할 코드와 이유를 먼저 짚어 준다. 사용자가 직접 입력할 때는 해당 부분의 완성된 코드만 제시한다. 파일 전체를 만들어 수동 교체를 맡기지 않는다. 70회차의 직접 반영 요청은 이번에만 적용한다.

[70회차 진행 기록](docs/progress/2026-12-17_progress.md) · STM32·ESP32 소스 4개를 수정하고 2개를 추가했다. 6개 모두 PC 검증본과 일치한다. 두 프로젝트 모두 사용자 빌드가 성공했고 산출물에서 70회차 변경을 확인했다. 플래시와 실물 동작은 미확인이다.

## 12/16 · SENSOR-LINK-54 · 공중에서 출발과 유지 비교

사용자가 두 프로젝트를 빌드하고 두 보드에 54회차를 설치했다. ESP32 화면 21,454바이트가 빌드와 일치했다. 후진 증가 시험은 좌우 모두 −40‰에서 작은 움직임이 발생해 중단됐다. 사용자 선택에 따라 전진·후진 모두 100→40‰ 감속으로 비교했다.

공중에서 한쪽씩 감속한 8회에서 마지막으로 1초간 회전을 유지한 듀티는 좌·우 순으로 전진 4.7%·5.3%, 후진 4.8%·5.4%였다. 정지 후 재출발은 전진 5.6%·6.1%, 후진 4.9%·6.1%까지 확인했다. 한 조건당 한 번씩 공중에서 측정했다. 지상 최저 속도·PID·Nav2 설정은 미확정이다.

전진 왼쪽과 후진 오른쪽 연속 감속은 보드가 중단과 정지를 확인했지만 화면에는 ‘결과 미확인’이 떴다. PC에서 거절 응답과 종료 상태의 순서를 바꿔 같은 문구를 재현했다. 실제 조종 탭의 응답 순서는 미확정이다. 빌드·플래시·실물 조작은 사용자가 맡는다.

**종료 상태**　S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드는 USB 전원만 유지하고 양쪽 궤도는 정지했다. JP5 U5V, XL4015 #1 보드용 2핀 두 개 분리.

[실측 비교 PDF](assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 판단 기준

시험은 정지 출발과 연속 유지, 개별과 동시 구동을 분리한다. 1000‰는 환산 기준이고 공중 시험 상한은 100‰다. 65‰에서 시작한 단계별 재출발은 전진 좌 59·우 60‰, 후진 좌 56·우 60‰까지 확인했다. 연속 감속은 전진 좌 50·우 53‰, 후진 좌 55·우 53‰까지 1초를 채웠다. 왼쪽 전진은 100‰에서 시작해 매번 정지한 뒤 48‰까지 53번 출발했다. 47‰에서는 0.5초간 2카운트로 중단했다. 앞서 65‰와 75‰에도 출발하지 못한 경우가 있어 보장 최솟값은 정하지 않았다.

S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드 USB 전원만 유지, JP5 U5V·보드용 2핀 두 개 분리, 양쪽 궤도 정지. 브라우저 재연결과 ARM 직후 무효 표본, 정지 확인 지연부터 PC에서 점검한다. 실물은 오른쪽 전진 100→45‰ 단계별 감소가 남았다. 공중에서 관측한 경계를 지상 Nav2 설정에 사용하지 않는다.

[검증 55](docs/verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/15 마감**　ESP32가 제공하는 화면에서 JS를 실행하는 주체는 PC 브라우저다. STM32 PWM 상한과 PID는 유지한다. 다음은 전원 경로 확인과 사용자 ESP32 플래시 후 무구동 확인이다.

[21~35회차 결과와 한계](docs/verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [PCB 수령·검수](docs/verification/51_RevA3_First_Board_Inspection_ko.md) · [일정](docs/plans/2026-11-27_TMR_Daily_Plan_ko.md)

### 회차별 기록

**12/15 새벽 · [SENSOR-LINK-35](assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)**　[ESP32 저속 시험 화면](assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [교체 코드](assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt)　PC에서 정상 24개 조합과 중단·오류 45개를 확인했다. 사용자가 PAGE를 반영했고 저장본 PC 검사를 통과했다. ESP-IDF 빌드 성공, 앱 파티션 12% 여유. 플래시와 실물 시험은 남았다.

**12/15 새벽 · [SENSOR-LINK-34](assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md)**　[모의 화면](assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.png)　정지 출발·출력 하향의 정상 24개 조합과 예외 29개를 PC에서 검증했다. 이 모형을 바탕으로 35회차 조종 화면을 설계했다.

**12/14 밤 · [SENSOR-LINK-33](assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)**　[출발과 회전 유지 비교](assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png)　5%에서 정지 후 출발한 근거가 부족하다. 기존 직진 입력의 좌우 출력을 양방향 100단계씩 계산했다. 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-32](assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)**　[궤도와 차체 속도 비교](assets/logs/sensor_design/2026-12-14_sensor_link_32/compare.html)　전진 100 mm/s 요청에서 엔코더 81.5, LiDAR 80.9 mm/s가 중앙값이었다. 회전 중 밀림과 안쪽 궤도 카운트 정체를 구분했다. PC 후보의 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-31](assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)**　[Nav2 입력과 PWM 방향 비교](assets/logs/sensor_design/2026-12-14_sensor_link_31/compare.html)　PC에서 7회 주행의 이동 입력 844개를 530개 CMD로 변환하고 취소·갱신 중단·재연결을 모사했다. 일부 조합에서 궤도 목표와 PWM 부호가 반대여서 PC 후보에서 차단했다. 실물 전송은 보류한다.

**12/14 밤 · [SENSOR-LINK-30](assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)**　[취소 전후 비교](assets/logs/sensor_design/2026-12-14_sensor_link_30/compare.html)　가상 주행 6회 중 2회에서 취소 후 전진 값이 다시 나왔다. 최종 출력을 먼저 닫아 Gazebo 쪽에서 받은 취소 후 명령 549개 모두 0을 확인했다.

**12/14 밤 · [ROOM-02 비교 화면](assets/logs/sensor_design/2026-12-14_sensor_link_29/compare.html)**　[밀림 보정 후보](assets/logs/sensor_design/2026-12-14_room_02_slip/README.md)로 회전 구간 SLAM과 AMCL 간 최대 차이가 18.63 → 2.80 cm로 줄었다. [29회차 Nav2 가상 주행](assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)은 별도로 3회 도착, 평균 오차 2.85 cm였다. 취소 직후 전진 명령 1건이 더 관측됐다. 실물 적용은 보류한다.

**12/14 저녁 · [ROOM-02 위치 검증](assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)**　[회전 중 밀림과 AMCL 비교](assets/logs/sensor_design/2026-12-14_room_02_amcl/compare.html)　같은 주행의 SLAM과 보정본 AMCL 위치 차이 중앙값 2.83 cm, 최대 18.63 cm. [Space 해제 분석](assets/logs/sensor_design/2026-12-14_space/README.md)에서 83.2초는 정지 구간으로 확인했다. 사용자는 Space 후 구동이 차단된다고 설명했다. 별도 재시험은 생략한다.

**12/14 저녁 · [ROOM-02 새 지도](assets/logs/sensor_design/2026-12-14_room_02/README.md)**　[거울과 가림막 보정 전후](assets/logs/sensor_design/2026-12-14_room_02/map.html)　원본·보정본 각각 13,340칸 일치. 방 중앙 경로 계획을 확인했다. 실제 단차선과 정지 여유는 미확인으로 자율주행을 보류한다.　조종 창과 직접 로그가 동시에 열리면 추가 HTTP 조회를 하지 않는다.

**12/14 · [주행 지도와 통신 판정](docs/verification/53_Room_Map_and_WiFi_2026-12-14_ko.md)**　S0 잠금·S1 OFF, LiPo·BX100·USB 허브 분리, 두 보드 소등·LiDAR와 궤도 정지. JP5 E5V·보드용 2핀 두 개 연결 유지. 이 구성에서 USB 전원을 추가하지 않는다. 구동 차단 0U·자이로 송신과 진단 1U. WASD 유지, 긴 곡선은 Q·E·Z·C. 물리 센서 기준 왼쪽 +Y. 실내 첫 지도 저장, Nav2 재로딩과 같은 기록 AMCL 재생 확인. PCB 입고 준비는 병행한다.

**12/14 오후 · [26회차 목표 변경](assets/logs/sensor_design/2026-12-14_sensor_link_26/README.md)**　사용자가 신발장 바닥이 방 바닥보다 **5cm 낮다**고 확인했다. 신발장 쪽 기존 목표는 폐기했다. 단차 시작선의 지도 좌표는 미확인이다. 19회차 원본 지도는 그 목표를 빈 칸으로 표시한다. 지도 위로 60cm, 왼쪽으로 10cm 옮긴 후보와 지도 아래 1m의 임시 금지 구역은 PC 전용이다. 실제 단차 경계와 정지 여유를 포함한 금지 구역을 검증할 때까지 실물 자율주행 보류. 21회차 실물 대조에서 408.83ms 지연 미재현, 원인 미확정. 양쪽 지연 때 위치 중단 250ms 유지.

**[28회차 진행](assets/logs/sensor_design/2026-12-14_sensor_link_28/README.md)**　같은 방 중앙 경로를 3쌍 비교했다. 가상 차체 평균 도착 오차는 바퀴 6.50cm, LiDAR·AMCL 2.36cm였다. 회차별 최대 경로 이탈 평균은 3.26cm에서 4.43cm로 늘었다. 도착 6회·취소 1회 정지 확인. 27회차에서 MPPI 직접 연결은 전진 상한을 초과했다. 기존 속도 제한과 PC 도착 허용치 5cm 유지. 다음 제안은 PC에서 같은 방 중앙 목표를 NavigateToPose로 보내 계획·추종·도착·취소를 연결하는 것이다. [재개 순서](docs/handoff/CURRENT_SESSION_CONTEXT.md)

### 이전 상태와 지속 적용할 학습 방식

**12/13 만능기판과 벤치 중단.** JLIDAR 전원·UART 네 가닥을 포함한 [현재 배선도](09_Electrical_Design/VeroRoute/exports/TMR_Perfboard_RevC_CURRENT.pdf)는 부품면 전체, 좌우 반전 납땜면 전체, C1 확대도 순이다. S1 OFF, LiPo·두 보드 USB 분리. 정지 상태의 USB·Wi-Fi 자이로 352개가 일치했다. 로봇 전원 없이 SENSOR-LINK-03 로그의 시간 처리부터 확인한다. [결과와 재개점](docs/progress/2026-12-13_progress.md)

**학습 방식 · 12/13**　펌웨어는 기능, 시험 전용 조건, 관측을 위한 코드를 구분하고 짧은 코드·흐름도·실측 예제와 복습 문제로 설명한다. 수정 안내는 위치와 교체할 완성 블록을 표시한다. 전체 주석 추가는 사용자 요청 전까지 보류한다. [학습 자료](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/README.md)

**12/12 USB 냉기동 방식.** STM32와 ESP32는 같은 허브에 연결해 둔다. 반복 시험에서는 PC 쪽 허브 케이블 하나만 분리·재연결해 두 보드를 함께 재기동한다. [BNO085 벤치 절차](03_Firmware/tests/bno085_ready_before_set_feature_ko.md)

**12/12 실물 센서.** ESP32-S3의 공유기 STA 경유 C1 스캔 290개를 수신했다. RViz에서 실시간 거리·차체 왼쪽 +Y를 확인했다. 위치 추정은 후속이며, 다음 벤치는 BNO085 냉기동과 제한전원 확인이다. [실측과 근거](docs/progress/2026-12-12_progress.md)

**12/09 벤치.** B2 리셋에서는 첫 자이로 표본이 3/3회, USB 전원 재연결에서는 0/3회 수신됐다. USB 전원 재연결 때 기동 알림과 자이로 설정 응답을 MCU 시각순으로 기록해 첫 표본이 끊기는 위치를 찾는다. 여섯 센서 입력의 PC 환산·무효 처리와 첫 보드 입고 시험표를 작성했다. [벤치·원본·다음 시험](docs/progress/2026-12-09_progress.md)

**12/08 주문 완료.** 국내 부품과 JLCPCB 미실장 PCB 5장의 주문 완료를 확인했다. 배송 포함 결제액·도착 예정일은 미확인이다. 기존 NUCLEO 상태 B의 60.2초 수집·복구를 완료했다. [12/08 발주 기록](docs/progress/2026-12-08_progress.md)

**12/02 RevA.3.** 외곽 구리 이격 0.50 mm를 적용한 제조 ZIP과 쉴드 43자리·차체 10종의 발주표를 대조했다. J10은 차체 내부 고정 하네스와 무전원 착탈 조건이다. U2 1개와 J7·J8 감지 하네스 2개의 납기, 조건부 품목의 실물 수량과 제작업체 미리보기 확인이 남았다. 12/03 준비, 12/04 조건부 발주가 목표다. [12/02 마감과 재개점](docs/progress/2026-12-02_progress.md) · [발주 수량표](09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_Order_BOM_2026-12-01.xlsx)

**11/28 모니터 쉴드 RevA.** RevA 회로 부품 40개 풋프린트 지정·배치와 양면 배선, 필터 13개 부품 재배치, 아랫면 GND 면을 마쳤다. 최종 PCB의 DRC·미배선·회로도 대조 오류가 각각 0건이다. ChatGPT 검토 자료를 준비했고 답변 수신을 기다린다. 보호 분기 결정, 1:1 적층·하네스 확인과 제조 파일 대조가 발주 전에 남아 있다. STM32 CAN 트랜시버는 쉴드, ESP32 쪽은 가까운 만능기판에 배치하기로 했다. 실제 쉴드에는 CAN 장착·배선을 추가할 단계가 남아 있다. [전후 비교](assets/logs/pcb_design/2026-11-28_filter_relayout/README.md) · [후속 일정](docs/plans/2026-11-27_TMR_Milestone_Deadlines_ko.md)

**11/27 · 실물 계측과 시뮬레이션.** TMR이 Gazebo에서 벽 뒤 목표 P05에 도착했다. Nav2는 4.30 cm, A* 경로·AMCL 위치 보정·PPO 속도 제어는 두 번 실행해 8.49 cm와 8.10 cm 오차였다. 세 회차 모두 장애물 접촉 0회와 2초 이상 정지를 확인했다. 기본 주행은 Nav2다. 노트북에서는 ELEC-01 보호 회로를 검토한다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 집에서는 상태 B의 60초 연속 수신과 TIM2 중단·재시작을 확인한다. [7채널 벤치 실측](docs/verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [결과·실패 회차·재현 명령](docs/verification/48_Simulation_Gate02_2026-11-24_ko.md)

ROS 학습에서는 사용자가 동작을 바꾸는 코드를 직접 입력하고 저장한다. 해당 줄에서 토픽과 Gazebo 관절까지 이어지는 경로를 설명하고, 저장본을 읽은 뒤 한 단계씩 검증한다. 새 터미널은 Bash에서 Jazzy와 TMR overlay를 불러오며 기본 도메인은 84, 주행 실습은 85다. LiDAR 임시 장착 TF는 `base_link` 기준 (0.065, 0, 0.045)m·회전 0이다. 실제 장착 시 측정 원점·축을 실측하고 스캔 정렬을 다시 확인한다.

**MVP 증거 대조 · 2026-11-20:** [통합 결과46](docs/verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md)에 부품/선재 식별, 퓨즈·코일·옵토 계산, 저장 ERC와 기존 시험 근거 대조를 완료했다. 현재 소스27개에 대한 검사 입력29건의 해시가 이전 검사와 일치한다. 상위9 PASS·4 PARTIAL, T004/T005A 정상 기능 PASS 유지. 남은 것은R1 전체 보호협조 수용,R2 clamp stress 근거,R3 T002/T003 기록 수용,R4 엔코더 전기적·실제 정지 증거다. 자료 부족을 시험 미수행으로 바꾸거나 같은 부품/정상 동작을 재확인하지 않는다. 사용자 결정대로 기존 선행을 모두 닫은 뒤 촬영한다. 배선 길이/길이 기반 전압강하 검토는 제외했고, 후속 열·전류·T006을 새 필수로 복원하지 않는다.

11/20 당시 기록: A 연결/B 미연결·S2 조작 후 대기. 11/25 마감에는 배터리·외부전원 두 2핀·두 USB 분리를 사용자가 확인했다. 기존 선행을 모두 닫은 뒤 촬영하며 현재 기동 지시가 아니다.

<details>
<summary>이전11/19~20 안내 이력 — 현재 행동으로 적용하지 않음</summary>

**11/20 사용자 범위 변경:** 배선 길이 측정과 그 길이에 따른 전압강하 계산을 이번 MVP/T001 필수 설계 검토에서 삭제했다. 미실시/미완료 항목이나 구동 선행 조건으로 남기지 않고, 다른 이름의 추가 측정·자동 후속 과제로 복원하지 않는다. 기존1m 예시 계산과3% 목표는 과거 참고 자료이며 현재 합격 기준이 아니다. XT60 음극→GND 버스바는11/20 사용자 확인16AWG, GND 버스바→MDD B−도 기존 기록16AWG다. 굵기 확인을 길이·온도·전압강하 시험 완료로 확대하지 않는다. 배선 길이를 다시 묻지 않는다. 다음은 기존 퓨즈/릴레이 자료의 T001 잔여 대조다.

**11/20 F1/F2 홀더 확정 기록:** 사용자 확인 F1=`FHAC0002ZXJ`,32VDC30A 인라인 ATO 홀더,Littelfuse; 기존 입고 관측GXL12AWG. F2=`FHAC0001ZXJA`.8/26 장착 계획에 이미 F1 FHAC0002ZXJA 계열과 F2가 있었으며 검색 누락 때문에 재요청한 오류를 정정했다. 동일 정보·사진·도통 재요청 없음. S1도 사용자 사양 수용 PASS로 종료. 다음은 Codex의 기존 보호협조 대조이며 아래 “다음F1사양확인”은 이전 안내다.

**11/20 S1 수용 완료:** 사용자 제공DC32V·50A 판매 사양으로 MVP의 S1 항목 PASS. 제조사 이름이 없다는 이유로 막지 말라는 명시 지시이며 제조사/형번/각인 재요청과 교체 요구를 하지 않는다. 다음은 F1 홀더의 허용전류 근거다. 전체 T001 판정과 실물 전원 상태는 별도이며 새 시험 없음.

**11/20 최신 결정:** 사용자는 “기존 선행 조건을 모두 닫은 뒤 촬영”을 선택했다. 아래 한정 관측 변경안은 **미채택으로 종료**, 같은 예외를 다시 묻지 않는다. S0 잠금·S1 OFF·배터리 분리를 안내했으나 완료는 아직 미보고다. A만 연결/B 미연결 유지. 기존 선행 미완료·T007 실행 BLOCKED를 유지하고 T001부터 과거 근거/해소 항목/실제 미결을 대조한다. 아래 검토 중·기동 안내는 이 결정 전 이력이다.

**11/20 최신 전원 보고:** 사용자가 S2까지 누르고 대기 중이라고 했다. **A만 연결/B 미연결**은 유지하나 전원 분리 상태로 기록하지 않는다. 실제 rail·S0·ARM·무동작 여부는 미확인이다. 방향 입력 없이 S0를 다시 잠그도록 안내했고 완료는 아직 미보고다. [결정44 §16](docs/verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)의 한정 영상 관측 실행 조건 변경안을 작성해 사용자 검토 중이며 미채택이다. 기존 T007 실행 BLOCKED/전체 미완료 판정 유지. 아래 전원 분리/준비 안내는 이 보고 전 이력이다.

**11/20 최신 실물 정정:** 사용자가 “모터 B에는 연결 안했다는 말이야”라고 정정했다. **A만 연결 / B 미연결**이며 앞선 A/B 모두 연결 기록은 잘못된 해석이다. B를 새로 분리한 것으로 기록하지 않는다. B 분리 요청은 철회하고 추가 배선 변경을 요구하지 않는다. 사용자 준비 완료·120fps 설정 보고 확보, 구도 사진/실제 정지 영상은 미제공. 새 통전/구동 보고 없음. 전원 분리 유지가 마지막 지시다.

**11/20 최신 실물:** 사용자120fps 설정 보고 후 무전원 A 모터 재연결 안내에 “완료”라고 답했다. **왼쪽A Motor+→M1A, Motor−→M1B 연결 완료, 오른쪽B 두 선은 분리·개별 절연 유지.** S1 OFF·S0 잠금·배터리/USB/LA 분리 유지, K1/87→B+·GND바→B− 및 제어/엔코더 유지. 사용자 보고이며 통전/구동/재연결 사진은 없음. 다음은 S0·왼쪽 궤도·고정 눈금의 촬영 구도 확인. 아래 모든4선 분리는 이전 상태다. T005A 정상 기능 PASS/T007 실행 BLOCKED 유지.

**MVP 수용 기록 · 2026-11-20:** 사용자 “진행하자”로 [수용 변경안44 §10](docs/verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)을 채택했다. **T005A PASS — 모터 분리·시험한 정상 구성의 공급 차단/PWM 정지/무자동 재출발 기능 범위**. 수치 잔류 전압/에너지·전체 전원 조합 수용은 OPEN이며 임계값을 새로 정하지 않았다. T007의 다른 선행/정량 실측은 남아 실행 BLOCKED, 상위9 PASS·4 PARTIAL 유지. 다음은 전원/모터 분리 상태의 S0·궤도·눈금 카메라 준비와 잔여 선행 수용 대조다. 준비 완료는 아직 미보고. 이전11/19 미채택/PARTIAL은 당시 이력이다. 새 실물/빌드/플래시/외부 게시 없음.

**11/19 최신 수용 검토:** [기록44 §9](docs/verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)의 T005A 여섯 정상 동작 근거 대조 완료. 정상 공급 차단·PWM0·무자동 재출발을 한정 PASS로 수용하고, 수치 rail-off/잔류 에너지 수용은 OPEN으로 분리하는 범위 변경안을 제시했다. **사용자 미채택, 정본 조건 미변경**이며 T005A PARTIAL/T007 BLOCKED 유지. 다음은 변경안 검토다. 기존 보고서 대조·부하 진단 반복과5mV에 맞춘 사후 합격선 설정을 하지 않는다. 전원/저항 종료 및 모터4선 분리 상태는 아래와 같다.

**11/19 최신 실물 종료:** UT210E·9.95kΩ(공칭10kΩ·±1%·1/4W) 임시 병렬 부하 진단 사용자 보고 완료. 초기 OFF5초0.1mV/30초0.0mV, S2 후5초12.57V, S0 후5초200mV/30초5mV. 사용자 “전원 분리·저항 제거 완료”. **모터 전력4선은 분리·절연 유지, 재연결 보고 없음.** K1/87→B+·GND바→B− 유지. [결과44 §8](docs/verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md). 같은 진단/저항 규격·실측 질문은 반복하지 않는다. 부하 조건의 관측으로 보존하며 T005A PARTIAL/T007 BLOCKED·상위9 PASS·4 PARTIAL 유지.

**11/19 정지 목표 채택:** 사용자 “제안한 성능 목표 채택”. 제한된 저속 시험에서 실제 속도≤0.10m/s, 정지시간≤1.0초, 잔여 이동≤0.10m. [결정 기록44](docs/verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md), 정본 요구사항24·시험 계획06에 반영했다. 목표 확정만 완료이며 실제 정지 계측/전원 차단 수용은 미완료다. 채택 여부를 다시 묻지 않는다. T005A PARTIAL/T007 BLOCKED·상위9 PASS·4 PARTIAL 유지. 공중 궤도 이동과 지상 차체 이동을 구분한다.

**11/19 기존 압착부 손당김 재확인:** 사용자는 기존 K1 압착부를 당겼으나 분리되지 않았다고 보고했다. 이 관측은 보존하고 재시험하지 않는다. 앞선14AWG 적용은 아래 최신 양쪽12AWG 확인으로 정정한다. 정량 인장/접촉저항 검증이나 보유 압착기 부적합 판정은 아니다.

**11/19 공구 실물 식별:** 사용자 첨부3장에서 **STAREXON SR-CP5220 / WX-03B**, 홈 표기0.5–1/1.5–2.5/4–6 확인. `VH-30J`는 당시 주문/기록 명칭이며 실물 품명은 사진을 우선한다. 공구/다이 식별 완료로 기록하고 사진 재요청을 반복하지 않는다. K1 `280756-4` 압착 조합의 적합성 수용이나 새 공구 구매 판정은 아니다.

**현재 — 2026-11-19:** **+버스바→K1 30번은12AWG, K1 87번→MDD10A B+도 중간 접속 없는12AWG**로 사용자 확인됐다. 새 배선 변경이 아니다.280756-4 지정 도체 범위12–10AWG에 포함되므로14AWG 불일치 지적과 이에 따른 선재/단자/압착기 추가 구매·교체 요구를 철회한다. 기존 손당김 미분리 보고는 보존하고 반복하지 않는다. [최종 정정 §9.9](docs/plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md). 상위9 PASS·4 PARTIAL, T005A PARTIAL/T007 BLOCKED 유지. 다음은 기존 전원 차단·실제 정지 수용 검토다.

**검토 중 · 2026-11-18:** [세부 설계부터 최종 완성까지의 계획 v0.1](docs/plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md). 사용자는 알려진 설계 조건을 뒤늦게 추가한 진행을 지적하고, 최종 완성까지의 작업을 먼저 문서로 작성한 뒤 검토하겠다고 했다. 하루5~7시간 사용자 보고를 새 노력 추정에 반영했다. 다음은 계획 검토이며 부품/설계/실물 승인 전이다.

**직전 마감 · 2026-11-17:** 보호 저항의 목적은 합선 판별이 아닌 전류 제한이다. 지속 단락 정격/설치 조건을 확인하고 TCR는 오차 상한 비교로 검토 깊이를 제한한다. 보유24AWG는 실리콘 피복 연선이라는 사용자 보고를 반영했다. 내부1TB SSD 절반을 Ubuntu 듀얼부팅에 배정할 계획이며11/19 백업·점검→조건 충족 시11/20 전환을 권고한다. PCB와 가상 IMU/LiDAR·odom/TF·Nav2를 병행하고 RL은 기준선 이후 선택적으로 비교한다. 새 설치/구현·실측 완료는 아니다. [새 단계·일자별 계획](docs/plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md) · [11/17 기록](docs/progress/2026-11-17_progress.md) · [검증/게시](assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래 날짜별 설명은 당시 범위다.

**이전 · 2026-11-15 마감:** B Retry01의 평균 효과와5mV 편향 잔류를 확인했고 사용자는 편향이 평균으로 제거되지 않음을 이해했다고 보고했다. C는 사용자 선택으로 실행 생략.03_15 감지선 단락의 R7 유무 비교 회로·CSV·워크북을 확보했다(공급7.266mA 대8.000A). 실제 ADC 잡음/보호/열 검증이나 제작 CAD 반영은 아니다. 다음은 J7/J8 하네스·설치 조건 → 보호 저항 정격 대조이며 새 감지선 사양은 미정이다. 수기 전체 완료는 미보고, NotebookLM 별도. [진행·근거](docs/progress/2026-11-15_progress.md) · [배터리 ADC 제조사 근거](09_Electrical_Design/31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md).

**이전 · 2026-11-14 마감:** 실습 A·B의 사용자 KiCad 원본과 CSV 후처리 결과를 확보했다. B는 VADC 뒤에 가상 잡음을 더해 평균의 효과를 관찰한 학습 모델이며, 실제 RC 잡음 억제·ADC 잡음 예산 검증이 아니다. 사용자가 B의 의미가 불분명하다고 밝혀 목적을 다시 설명했으며 수기·이해 완료는 미보고다. 다음은 B의 목적·결론을 짧게 연결해 확인한 뒤 기존 C(주기성 성분·alias) → 03_15 감지선 단락 실습 → 하네스·보호 정격 검토다. B 반복 실행이나 새 HTML/FFT 실습을 자동 추가하지 않는다.  [마감·재개 근거](docs/progress/2026-11-14_progress.md).

**이전 재개점 · 2026-11-13 순서 변경:** 사용자가미뤄진37-4/40-2통합실습을먼저요청했다. [04실습A-1](09_Electrical_Design/KiCAD/Simulation/04_Sampling_and_Averaging/README.md)의새회로복사/V1·V3설정안내단계다. 저장본확인→TRAN/CSV→재표본·평균으로진행한다. 처리도구의가상점검과사용자실습완료는별도. 단락실습/하네스·품번검토는이후로옮겼다.

**이전 재개점 · 2026-11-13:** 사용자가 고장 상황 이해를 위한 KiCad실습 추가를 명시했다. [03_15 단락 실습](09_Electrical_Design/KiCAD/Simulation/03_Voltage_Divider/03_15_Sense_Cable_Short_Lab_ko.md) 구성 안내 단계이며 사용자저장/실행/관측전이다. 하네스·저항정격검토는 실습 후 진행한다. 기존실물전원분리/추가MCU작업없음.

**이전 로컬 후속 · 2026-11-13:** [설계30](09_Electrical_Design/30_Voltage_Sense_Branch_Protection_Comparison_2026-11-13_ko.md)에서J7/J8감지분기각각의출발점직렬2.2kΩ을우선검토값으로제안했다.16V지속단락7.273mA/0.11636W,정상새K7.272077. 기존CAD/K6.747204는그대로다. 다음은감지선·커넥터·설치조건과저항정격대조이며사용자가새감지선굵기·편도길이·커넥터모두“미정”이라고답했다. 아래41-8직후재개점은당시이력이다. 부품선정/실물시험/보호PASS로확대하지않는다.

This file stores stable project facts so future work does not repeat the same questions.

Last updated: 2026-11-13 (local notes renumbered41-6/41-7;41-8 verification criteria drafted; next J7/J8 sense-branch conditions and protection comparison).

</details>

## Current local follow-up — 2026-11-13

- 41-6출발점 보호/41-7보드 입구·ADC 앞 보호로 기존 두 내용을 분리했고41-8 정상 성능·고장 보호·데이터 유효성의 검증 기준과 우선순위를 작성했다. 사용자 수기·이해/실측 완료와 구분한다.
- 다음은 J7/J8 감지 분기 위치·전선/커넥터·전원/고장 조건표와 출발점 보호 방식 비교다. 이후 보드 입구·커넥터/전원 전이를 대조하고 필요한 변경만 CAD에 반영한다. 기본 분압/TPS/TMUX 유지, 새 보호 정격·실물 시험·펌웨어 구현을 확정하지 않았다.
- 마지막 Git/Notion/Calendar 마감은 아래41-1~5 범위이며41-6~8은 로컬 후속이다. 아래 현재/다음 표현은 당시 이력이다.

## Current Checkpoint — 2026-11-12 port inventory and material audit

- 11/13 마감: 41-1~5 포트/정상조건/전원 조합/차단·복귀/고장·오접속 자료와 기본 도면·보고서/자료 최신화 누락 수정을 마감한다. 게시 결과는 [마감 영수증](assets/logs/pcb_design/2026-11-13_ports_and_materials_closeout/publication.json)을 따른다. NTC 단선/단락은 높은/낮은 전압 후보, 전압 RAW선 단선은 실제0V와중복, 전류 OUT선 단선은불확정이다. 공통GND 역접속과신호 저항 앞 단락의 에너지 경로를 구분한다. 현재41-5 필기/질문 뒤41-6 보호 경로·검증 기준으로 진행한다. 사용자 수기/이해·실측 완료는 미보고다. [고장 해석·계산](assets/logs/pcb_design/2026-11-12_port_inventory/fault_conditions.json).
- 11/12 Shield 재검사: 40부품/91net(활성22), BOM40행 일치, 기존 설정 ERC0/0·무시4규칙 유지. PCB22풋프린트/회로도 대조21건/미배선32/구리0은 남은 설계 단계이며 전체 DRC PASS가 아니다.
- 40-2의 블록 평균·G(f)·두 단계 alias와 40-3 온도 창 비교를 정리했다. 온도 A(1초 평균)를 비교 기준으로 유지하며 B(최근0.5초 평균/출력1Hz)는 응답 개선 대안이다. 사용자는 마지막 B안의 진폭비/alias 구분 이해를 보고했다. 자료 작성·사용자 수기·실제 구현/검증은 별도다. **해당 마감 뒤 포트·전원 조건표를 시작했으며 현재41-5 자료 작성 후 다음은 41-6**다. 이후에도 새 정현파/PWM/FFT 실습을 추가하지 않는다.
- A/B의 명목 응답 상한 극한은 약1.975/1.487초,0.9Hz ADC 전압 진폭비는10.93%/69.86%이며 모두출력1Hz에서0.1Hz로 보인다. G는 진폭이고 alias는 관측 주파수다. 코드 평균 후 비선형 온도 환산을 적용했으며 실제 정확도/응답 PASS가 아니다.
- 사용자37-2 수기·τs/τf 이해 보고를 반영한다. 40-2 부분 이해 및 마지막 B안 설명 이해 보고를 전체 수기/모든 개념 이해로 확대하지 않는다. 기본 수집·평균·환산 후보에 FFT 잡음 식별/자동 필터 조정은 포함하지 않는다.
- 전압·전류2kHz/200개, 온도2kHz/2,000개, 기존100Hz DC시험안은 구현 전 비교안이다. 실제 잡음/보정 잔차/전원 보호 데이터는 남아 있다.
- 기존 CAD/ERC·MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·TMR-04 NOT TESTED,11/5 전원분리 보고,NotebookLM 별도 유지. [실적·다음](docs/progress/2026-11-12_progress.md) · [게시 영수증](assets/logs/pcb_design/2026-11-12_sampling_filter_closeout/README.md).

## Previous Checkpoint — 2026-11-08 learning closeout

- 14장 방전·37-2 입력 정착 사용자 관측 완료. 37-2는 상승 시작 후2.680~2.690ms 사이에서 입력 환산 잔차10mV 충족. 실제ADC 검증이 아닌 학습모델이다.
- 사용자 위임으로 Notion37-2 기존1~6절/이미지를 보존하고 나머지 필기·a,b 유도 보충을 완성했다. [완료본](assets/logs/pcb_design/2026-11-08_learning_closeout/37_2_Notion_Completed.md). 필기 작성과 이해 완료를 구분한다.
- 다음은 C2 제외1차 근사/포함 모델과VADC 전류식 하나부터 복습. 이해를 연결한 뒤 선택36·38→37-4/40-2→수집·필터/포트·전원 조건표. 40-1의2kHz는 비교 후보/미구현이다.
- 기존 CAD/ERC 상태·MVP PARTIAL/OPEN·T005A PARTIAL·T007 BLOCKED·TMR-04 NOT TESTED 유지. 새 MCU 빌드/플래시·실물 없음. 11/9·10휴무·NotebookLM 별도.
- [11/8 기록/게시](docs/progress/2026-11-08_progress.md). 무관19파일은 이번 시작 기준 해시로 보존한다. 아래는 이전 체크포인트다.

## Previous Checkpoint — 2026-11-07 closeout / 11-06 CAD

- Shield40부품+PWR_FLAG2개. 전압2채널/공통 제어 연결표 대조 및 기존 설정 ERC0/0 완료. 새 PCB 배치/배선·실물 정확도/보호 PASS는 아니다.
- MVP 기능 회로도48부품/전체35net 유지, 부품 Value12건과net 이름1건·실물 K2 대응/상태표 갱신/ERC0/0. [설계29](09_Electrical_Design/29_MVP_Drawing_Identity_Reconciliation_2026-11-07_ko.md). 기존19개 무관한 변경 보존.
- 다음은 수집·필터 표 → 포트·전원 조건표. 기본 분압/TPS/TMUX/STM내장ADC와±0.10V/10Hz 목표 유지.100Hz/10개는 첫 DC 비교안이며 모터 운용 확정값·펌웨어 구현이 아니다.
- 자료39-3 / 사용자 필기 보고36-19 / 실제 잡음·계수·잔차 미측정. 목적·근거·계산을 설명하고 결론부터 전달한다.
- 실물11/5전원 분리 보고 유지. 새 MCU빌드/플래시·실물·구매 없음. NotebookLM별도, MVP PARTIAL/OPEN·T005A PARTIAL/T007 BLOCKED·11/9·10휴무 유지.
- [마감/게시](docs/progress/2026-11-07_progress.md) · [현재 재개점](docs/handoff/CURRENT_SESSION_CONTEXT.md).

## Previous Checkpoint — 2026-11-05 external measurement closeout

- GM1312 실물 모델·두 열전대 사용 확인. T1=A/T2=B. UT210E20A DC/0.01A 표시로 모터별 한 도선 관측. #5241·103JT-025는 수령 보고이고 센서 ADC 구현은 미실행이다.
- 짧은 공중 전진/후진 전류 표시 M1B−0.18/+0.18A, M2B+0.20/−0.23A. 두 설치 무구동−0.01A. 최종 T1/T2=26.9/27.0°C, 마지막 이상 없음, 전원 분리 완료 사용자 보고. [조건/정정/미결](assets/logs/mvp_measurements/2026-11-05_external_current_temperature_air_run01/README.md).
- 장시간 열적 수용·정격 부하·PWM 피크/RMS·전체 정확도는 미완료. T005A PARTIAL/T007 BLOCKED와 후속 분리 유지. 온도 중단 수치는 미정이며 과거 철회 기준을 복원하지 않는다.
- 학습 자료37-3까지, 사용자 필기36-19까지. 다음37-4→38→39. 사용자 설명 길이 자체를 축소 요구로 해석하지 않는다.14MHz/480cycles 등은 미구현 후보다.
- 사용자 요청으로 마감 후 NotebookLM01단원 안내. Desktop14단원170파일 복제 완료, 실제 업로드/생성 미실행.11/9·10 휴무/기존 일정 시간 유지. [최신 실적/게시](docs/progress/2026-11-05_progress.md).

## Previous Checkpoint — 2026-11-04 closeout / 11-03 learning

- **추가 보유 확인:** 사용자가 온도 측정기도 있다고 확인했다. 기존 구매 기록의 모델은 GM-1312이며 실물 모델/프로브 구성·정상 표시는 별도 미확인이다. 아래 직전 수령 목록에 온도계가 없다는 문구는 이 후속 보고 전의 상태다. 사용자 MVP 잔여 작업 재개 질문에 대해, PCB/내장 ADC를 기다리지 않고 UT210E·외부 온도계로 기존 로봇의 관측 준비를 할 수 있음을 확인했다.10/23 전류·온도 후속 분리 결정과 report41의 제외 범위는 유지한다. 완료4방향/1m/S0 관측을 자동 반복하거나 T005A/T007 미결을 닫지 않는다. 첫 실물 단계는 온도계/프로브 표시와 부착 준비 확인이며 아직 주행/열적합 시험은 실시하지 않았다.

- **11/4 후속 수령 보고:** 사용자가 Pololu #5241(ACS71240KEXBLT-030B3 ±30A·3.3V), SEMITEC103JT-025, UNI-T UT210E 도착을 보고했다. 아래 배송 대기/수령 미확인은 이전 이력이다. 세 품목의 수령 보고와 실물 라벨·수량·구성/동작 검사는 구분하며 후자는 아직 미보고다. GM-1312·100nF 커패시터 도착은 이번 보고에 포함되지 않았다. 이제 NTC 저항/반응, 준비된3.3V 공급에서 전류센서 무전류 출력, 적합한 DC 부하가 준비된 뒤 센서/클램프 비교를 진행할 수 있다. ADC 회로/펌웨어·정량 정확도·PWM 피크/필터 감쇠·열 안전은 미검증이다. 학습36은 온도 영향까지 작성했고 다음 잡음/정착/취득 조건과 구분한다. [수령 및 가능한 시험](docs/progress/2026-11-04_progress.md#추가--센서측정기-3종-수령-보고와-실물-확인-범위).

- 11/3 필기30~35에서 전원 경로·핀 연결·전원 상태·후보 판단 자료를 작성했다. TPS3840PL30–TMUX1511을 후속 계산 후보로 유지하고 최종 부품/제작 승인은 보류한다. CT-open tD는 지정 조건 MAX50µs(MIN/TYP 공란)로 정정했다.
- 다음36절 전체 전압 오차 예산: 0~16V DC·보정 후±0.10V·주위20~30°C·결과10Hz 제안을 기준으로 저항 비율·RON/누설·ADC·VDDA 추정·온도/잡음/정착의 기여량·근거·보정 전후·미정을 정리한다. 기준 계기는 별도 검증 경계이며 중복 합산/미정0처리를 피한다.
- CN10-7/AVDD는 공식 보드 문서에서 식별한 공급 후보다. 실제 보드 상태·부하/잡음·전원 과도·무전원 보호·ADC 유효화·정확도·제작 쉴드 반영은 미검증이다. 0.1%는 비교 조건,100pF와고정30µs는 학습 가정이다. 새 SPICE/MCU 빌드·플래시/실물/구매 변경 없이 기존 MVP PARTIAL/OPEN을 유지한다.
- [점검·마감](docs/progress/2026-11-04_progress.md)의 게시 영수증을 따른다. 아래 다음 작업은 날짜별 당시 이력이다.

## Previous Checkpoint — 2026-10-31 voltage ADC

- 사용자 TRAN에서 고정30µs 검출 지연과 가정한 빠른 하강을 확인했고, 보호 부하 포함 ±0.1% OP 최대/최소 VADC2.37547/2.36724V를 확인했다. TMUX1511·STM32·TPS3840의 조건별 규격, 기준 계기/온도 오차, VIT−/VIT+·하강/복귀 지연을 학습했다.
- Nucleo의 실제 VDDA/VDD 전원 경로와 취출 지점을 확인하고, TPS3840PL30–TMUX1511 연결 초안의 MR/CT/SEL/디커플링·시작/하강/복귀 조건을 정리한다. 이후 후보 채택/남은 실측 조건 → 전체 ±0.10V 오차 예산 → 준비된 제작 회로도/ERC로 이어간다.
- 회로 계산·부품 조건 검토 단계로 진행 중이다. 실제 VDDA 파형·무전원 핀 보호·전체 정확도·제작 회로도는 미완료다. 0.1% 저항은 비교 조건이며 구매 결정이 아니고, C2=100pF와 전원 하강 기울기는 학습용 가정이다. 제작 쉴드/MCU·빌드/플래시·실물·구매 변경 없이 기존 MVP PARTIAL/OPEN과 AI/배치 후속을 유지한다.
- VIT−/VIT+와 tP_HL/tD/tSTRT 학습까지 진행. 실제 VDDA→TPS/TMUX 전원 및 RESET→SEL 초안은 보드 경로 미검증이며 제작 회로도에 반영하지 않았다.
- 저항 키트 TCR미상, 0.1%구매 미결. UT210E로±0.10V 최종 입증 불충분. 수령 새 보고 없음.
- [학습21 · 19~29절](07_Embedded_Learning_Notes/01_Concept_Notes/21_Voltage_ADC_Tolerance_Isolation_and_Discharge_Lab_ko.md) · [설계26](09_Electrical_Design/26_Voltage_ADC_Component_Conditions_and_Control_Draft_2026-10-31_ko.md) · [근거/저장 모델](assets/logs/pcb_design/2026-10-31_voltage_adc_closeout/README.md) · [10/31 마감](docs/progress/2026-10-31_progress.md) · [Notion 학습](https://app.notion.com/p/408a7326f87b8115b9aac4609cb40455)

## Previous Checkpoint — 2026-10-28 monitoring verification design

- [전류22](09_Electrical_Design/22_Current_Channel_Verification_Spec_2026-10-27_ko.md)·[온도23](09_Electrical_Design/23_Temperature_Channel_Verification_Spec_2026-10-27_ko.md) 시험 설계 v0.1 작성: 입력계 ±4.4mV/G≤1.1mV와 ±1°C/G≤0.25°C, 보정/독립점·기준 장비 경계·절차·빈 기록 양식. 설계 배분이며 실측/제작 성능 보증 아님, 실제 NOT_RUN.
- 센서 단독은 기준 전류와 직접 출력 전압, 기준 온도와 실제 NTC 저항을 별도로 비교한다. 기준기/치구·다점 조건/합격 경계는 후속 상세화 대상이다. 전체 오차에서 허용 입력계 오차를 차감해 센서 오차로 확정하지 않는다.
- 다음은 **NTC 여기/ADC 기준·무전원 보호의 남은 선택 → 전압2채널 분압/보호**다. 학습3-1부터 자동 반복하지 않는다. 현재 CAD/MCU/실물 변경·수령의 새 보고 없음, IMU 기존 위치와 공간 검토 후속 유지.
- [비교21](09_Electrical_Design/21_External_Project_Monitoring_Architecture_Review_2026-10-27_ko.md)과 [MVP 평가42](docs/verification/42_MVP_Design_Philosophy_Assessment_2026-10-27_ko.md)는 근거/한계를 분석한 문서다. 전체MVP 미완료·T005A PARTIAL/T007 BLOCKED·통신/UI OPEN 유지.
- AI는 최종 확장 목표다. [노트북 계획](docs/plans/2026-10-27_Laptop_AI_Integration_Plan_ko.md)은 문서화만 요청한 후속안, 설치/추론/구동·구매 없음. PCB 다음 작업을 대체하지 않는다.
- [10/28 마감](docs/progress/2026-10-28_progress.md), [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md). 아래 다음 작업은 당시 이력이다.

## Previous Checkpoint — 2026-10-26 monitoring learning notes

- [학습 목차](07_Embedded_Learning_Notes/01_Concept_Notes/README.md): 수집 주기·평균·PWM/alias·보정 후 오차 예산·RC 후보 판단(12~14번)과 검증 계획 **3-1~3-4(15~18번)** 작성 완료. 목적·단위·근거·가상 예시·한계를 포함한다. 2장은 2-6, 3장은 3-4에서 끝낸다.
- 다음은 3-1부터 사용자와 함께 읽고 목표 채택·입력계 예산·기준 계기/입력원 적합성·실물 연결/보호 계약을 검토한다. 자료 작성과 사용자 학습 완료를 구분한다. 시험표 MON-L01~08은 후속 제안, 실제 시험 NOT_RUN이다.
- 12kΩ/100nF·ADC 14MHz/12bit/480cycles·NTC STM 공급 B안은 후보다. 채널별 100Hz·100ms 블록 10개 평균은 첫 DC 비교 조건 제안이며 1kHz와 비교한다. 최종 부품/운용 설정 채택·CAD/BOM·펌웨어·MCU/실물 변경 없음.
- CAD 센서4채널과 목표 ADC6+CAN 구분, IMU 기존 위치·공간 검토 후속 유지. 수령의 새 보고 없음. 149초 영상 제작 완료·전체 인수 미완료·T005A PARTIAL/T007 BLOCKED·통신/UI 원인 OPEN 유지.
- [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md), [이번 마감](docs/progress/2026-10-26_progress.md). 아래 재개/게시 문구는 해당 날짜의 이력이다.

## Previous Checkpoint — 2026-10-24 MVP demo

**통합 시연 완성 · 2026-10-24:** [2분29초 MP4](assets/videos/wifi_mvp/2026-10-24/final/TMR_MVP_Final_2026-10-24.mp4)는 기존65초 탁상 편집본과 카펫 주행·S0/래치/ARM 차단·S2·STM 리셋·재주행을 연결한다.1080p30·무음, 전체4470프레임 디코딩 오류0·21개 표본 검토·원본 해시 보존. [편집 근거와 한계](assets/logs/wifi_link/2026-10-24_carpet_s0_demo_run01/README.md). 사용자 동기 지적을 반영해 카펫 화면을 기존 대비1.2667초 상대 지연했다(화면=카메라−0.7667초). 원본9구간18전이·출력5구간10전이를 대조한 편집 정렬이며 정지 지연/거리 정확도 계측이 아니다. 영상 제작 완료와 전체 MUST 인수 미완료를 구분한다.

- 사용자 ESP 플래시 성공·새 UI 정상·배터리 단독 확인. PAGE 표시 변경·PC105검사/Chrome4너비 검증 완료. 보드 이미지 readback과 새 UI 처리 비용은 미확인. v5.2 세 조건 앱최대0.6/0.6/0.8ms는 UI 변경 전 정상 표본이며 과거 지연 원인 해결 증거가 아니다.
- 새 영상 종료 DISARM3625 OK·IDLE/DISARMED·요청/PWM/CPS0·count239/4215. 리셋 전후 count를 연속 거리로 쓰지 않는다. 최종 전원 분리/셀 전압 미보고.
- 지상1m T-ODO-001 기록 범위 PASS, 셀 알람 USER-REPORTED 감독하 운영 PASS, README 정보 MVP-012 PASS 유지. 전체 인수/T-DOC-001 미완료, T005A PARTIAL/T007 BLOCKED, 과거 통신/UI 원인OPEN. 완료 시험·10/17 후속 제외 조사를 자동 반복하지 않는다.
- 기존 전원 연결5.02V·중량3.25kg은 사용자 보고. cap150/200‰·gain960/930·k1687/19500·정지 제한200/250/300ms 유지. MCU 빌드/플래시·실물 조작은 사용자.
- PCB는 전류2·온도2 초안의3단계 상세 검토 중. CAN/전압2채널/LDO/입력 보호는 미구현이며 배치/제작 승인 아님. 온도·전류/ADC·CAN/IMU/PID/RTOS/ROS2는 후속.
- 다음은 완성본 재생 확인 또는 보류 PCB 상세 검토다. “정리”는 문서·진행·Git·기존 Calendar/Notion 전체. 게시 영수증은 [10/24 기록](docs/progress/2026-10-24_progress.md), 현재 재개점은 [인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md)를 따른다.

## Current Scope Decision — 2026-10-23

- 사용자는 MG540 모터가 섀시와 함께 온 세트라고 보고하고 온도를 현재 작업에서 제외하기로 했다. 기존 모터를 유지하며 JGB37-520 교체 탐색은 중단한다. 세트 공급은 사용자 보고이며 열적 적합성 실측 근거와 구분한다.
- 외부 온도 관측·수치 열 판정 `MVP-015 / REQ-THERM-001 / T-LOAD-001 / ST-MVP-04`는 `DEFERRED / NOT_RUN`. 온도계 수령·열 기준 확정을 지상1m/MVP의 선행 조건으로 다시 요구하지 않는다. 아래 이전 날짜의 온도 대기 순서보다 이 결정이 우선한다.
- 이번 MVP는 기본 주행·정지·1m 거리 비교와 적용 요구사항의 증거 정리에 집중한다. 기존 출력 제한·정지·셀 알람 운영을 유지하며 열 미검증을 PASS나 장시간/정격 적합성으로 기록하지 않는다. 장비 구매 취소·수령은 보고되지 않았다. 온도 실측은 미실시이며 후속 지상 거리 결과는 위 최신 절을 따른다. [결정 기록](docs/progress/2026-10-23_progress.md#기존-모터-유지와-온도-검증-후속-분리).

## Historical Application Checkpoint — 2026-10-22

- Vishay `K104K15X7RF53H5` 10개 구매 완료(2026-10-22 사용자 보고). 규격은100nF(0.1µF)·50V·X7R·±10%·리드형·피치5mm다. 수령 여부·실제 판매처/결제액·도착일은 미확인이다. 10kΩ·1kΩ·12kΩ 저항은 이미 보유다(수량/허용오차 미보고). 초기 리드형/THT 선택을 유지하며 중복 구매를 요구하지 않는다.100nF 입력 필터 예산4개와 전체 제작 BOM 미확정은 구분한다.

- 사용자 보유 추가 확인: `CANable V2.0 Pro CANbus 트랜시버 CAN2.0 USBCAN`이 집에 있다. PC 측 USB-CAN 어댑터 추가 구매를 제외한다. STM 측 MCU-230도 기존 보유다. CANable 실제 제조사/PCB·펌웨어·USB 모드·절연/단자/종단과 실제 통신은 미검증이며 CAN 작업을 현재 MVP 선행으로 앞당기지 않는다.

- 10/22 사용자 보고로 온도센서 2개·전류센서 2개·GM-1312·UT210E 구매 완료. 후속 사용자 답변으로 네 품목 모두 배송 대기임을 확인했다. 실물 구성·최종 납기는 미확인이다. 모터별 전류/케이스 온도 각 2채널을 우선하며, 외부 계측과 후속 ADC 연속 모니터링을 구분한다. 오늘 새 실측·펌웨어 변경은 없다.
- 이전 GM-1312 주문은 재고 취소됐고 이번 구매 완료가 최신이다. 후속 사용자 답변으로 구매 모델 온도 SEMITEC103JT-025·전류 Pololu#5241(ACS71240KEXBLT-030B3 ±30A·3.3V)을 확인했다. 실물 구성 대조는 수령 후다. 열전대 여분 수량·판매처/결제액은 추정하지 않는다.
- 다음은 수령 상태/구성 확인과 source·증거/이미지 대조, 측정 위치·절연·범위·기록/수치 중단 기준 준비다. 미수령이면 문서·회로 준비만 진행한다. 기본 외부 전류/온도 관측과 후속 내장 ADC 연속 모니터링을 구분한다.
- ADS1115·PSU·탑재 컴퓨터는 이번 구매 목록에 없다. 센서 구현을 새 MVP 선행 조건으로 추가하지 않는다.10/21 공중 거리 결과/계수·미완료 범위·종료 전원 미보고를 유지한다.
- [최신 기록](docs/progress/2026-10-22_progress.md), [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md), [준비 계획](docs/plans/2026-10-22_Motor_Current_Temperature_Monitoring_and_Procurement_ko.md).

## Historical Application Checkpoint — 2026-10-21

- 10/21 공중 목표 거리5·10·15cm의 단일 회차 실측을 마감했다. 좌/우 실측은5cm=52/52mm, 10cm=102/101~102mm, 15cm=151~152/151~152mm다. 10·15cm JSON에서 목표 도달→DISARMED·요청/PWM/CPS0·drop/err0과 정지 후 count 유지를 확인했다. 20cm는 사용자 요청으로 미실시다. 현재 k=1687/19500mm/count와 출력/gain을 유지한다.
- 반복 정밀도·지상 차체 거리/직진성·외부 온도·전체 MVP 수용은 미완료다. 10/20 공중 UART 단절/timeout 정지·복구 기능 근거는 보존하며, 이번 거리 변경 후 실행 이미지 신원/변경 영향은 별도로 연결한다.
- STM count5ms/CPS100ms·USART1 비동기 송신·거리 supervisor/명령과 ESP/PAGE 연결을 적용했다. 저장본 STM 통합·ESP core/PAGE PC 검사를 통과했다. 실제 바이너리 readback과 PC 검사는 구분한다.
- GM-1312는10/20 주문 완료, 수령/프로브·수치 온도 기준·실측은 미보고다. 다음은 현재 source/증거와 이전 실행 이미지 차이 정리 → GM-1312 준비 → 외부 온도 판정 → 조건 충족 후 지상1m다. 완료 시험을 자동 반복하거나20cm를 다시 요구하지 않는다.
- 마지막15cm 로그는 DISARMED/DISARM·요청/PWM/CPS0이며 종료 전원 분리는 미보고다. 좌우 최종 거리가 비슷해도 주행 중 속도 동기화/직진성 검증은 아니다.
- [최신 진행 기록](docs/progress/2026-10-21_progress.md), [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md), [거리 모델](01_System_Architecture/17_Drivetrain_Kinematics_and_Odometry_Plan_ko.md). 아래 당시 현재/다음 표현은 이력이다.

## Historical Application Checkpoint — 2026-10-20

- STM→ESP→브라우저의 누적 count·시각·ARM 구간 전달과 공중 전후진/놓음·DISARM 보존 subset을 확인했다. 실물14톱니·5피치48.1~48.3mm(대표 피치9.64mm), 기존1560counts/output rev로 초기 k≈0.08651282mm/count를 정정했고 PC 분석기36개 검사와 실제 로그3회차 재계산이 통과했다. 지상 거리 보정·최종 실행 이미지 고정·전용 유실/timeout 정지·외부 온도·1m 인수는 미완료다.
- A=left/M1/JENC1/TIM3 부호 반전, B=right/M2/JENC2/TIM5 부호 유지.
- 일반150‰·순수 회전200‰·직진 왼쪽 gain960/930, ZERO_ONLY0·UART시험mode0·기존 안전 제한 유지. 최신 구동 끝점은 DISARMED/DISARM·CMD/PWM/CPS0였으나 이후 수동 치수 측정 뒤 현재 전원/궤도 재조립 상태는 미확인이다.
- 실물 톱니14개가 과거12개 보고를 대체한다. 38mm는 몸통 지름이며 pitch diameter로 쓰지 않는다. 61링크×9.64=588.04mm 피치선 둘레와 기존579mm 보고는 측정 기준/독립성이 미확정이다. 수동 upper straight track 이동은 지상 차체 거리 검증이 아니다.
- MVP는 기본 주행/정지·거리1m 비교·GM-1312 외부 온도. 정량 전류/전압 ADC·자동 저전압 정지는 post-MVP, IMU 기본 검증은 첫 후속이다. 온도계 구매/수령은 미확인.
- 다음 세션 첫 작업은 `TK-MVP-03-04`의 현재 STM/ESP source·기존 build 산출물 식별값 대조와 인수 기준점 정리다. 새로 빌드/플래시하기 전에 현재 증거를 먼저 확인한다. 이후 전용 유실/timeout 정지 → GM-1312 외부 온도 → 조건 충족 후 지상1m 순서다. 완료한 count/부호·기본 방향·놓음 시험은 자동 반복하지 않는다.
- [최신 진행 기록](docs/progress/2026-10-20_progress.md), [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md), [거리 모델](01_System_Architecture/17_Drivetrain_Kinematics_and_Odometry_Plan_ko.md). 아래 날짜의 현재/다음은 해당 시점 이력이다.

## Historical Application Checkpoint — 2026-10-17

- Wi-Fi nonzero core/PAGE 통합·mode0 사용자 빌드/플래시와 NZ-01~04 모터 분리 UART/DIR/PWM 시험을 완료했다. 방향 입력·놓음 zero·출력 중 DISARM·창 전환 정지/자동 재무장 방지의 선택 시나리오 PASS다. 실제 모터 부하·주행은 다음 별도 회차다. [보고서38](docs/verification/38_WiFi_Nonzero_Disconnected_Motor_Bench_Closeout_2026-10-17_ko.md).
- 앱 esp32_wifi_link, ZERO_ONLY=0U/UART시험mode0·STM 시험switch14개0U. 마지막 boot4247124430, DISARM436 OK/seq2197817170, IDLE/DISARMED·출력/CPS/drop/err0. 소스 식별은 PC근거와 대조하며 바이너리 readback은 없다.
- 모터4선·MDD제어5핀·#1보드용2핀 두 개 분리절연, MDD B+ 복원. 두 USB·LiPo/S1 ON·S0 해제 안내 후 이번 종료 전원 분리는 미보고다. 최신 LA D2/D3는 PC8/PC9 DIR이다.
- 다음은 종료 전원 확인과 별도 lifted 단일 모터 Wi-Fi 준비. 현물 조작·firmware 입력/빌드/플래시는 사용자. 완료 회차와 사용자 제외 범위를 다시 진행 조건으로 복원하지 않는다.
- 이전 zero-only 실패/미해결 이력은 [보고서37](docs/verification/37_Zero_Only_ACS_Bench_Closeout_2026-10-17_ko.md)에 보존한다. 보유 기록에 없는 장비를 가정하지 않는다.

## Historical Application Checkpoint — 2026-10-13

- 현재 앱은 `esp32_wifi_link`. 다섯 제어 모듈과 main/브라우저가 연결돼 있고 속도 0 전용 ARM/CMD를 처리한다. 최신 main C42·PAGE JS46 PC PASS와 사용자 빌드/플래시·관측은 [10/13 기록](docs/progress/2026-10-13_progress.md)에 구분한다.
- 대화에서 ARM/zero ACTIVE, 수동 DISARM, 포커스 상실 정지 등을 확인했다. 전체 AC-B/S·nonzero 구동·전체 안전/주행은 미완료다. 최신 바이너리 hash와 종료 전원 상태는 미확인이다. 초기 전원 분리 뒤 조건 변경 보고가 있으므로 [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md)를 따른다.
- [교과서](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/README.md)는 단계별 학습·PC 예제 자료이며 공식 아키텍처 계약을 대체하지 않는다. 별도 UART bridge hook 복구 등 기존 미완료 범위는 유지한다.
- 아래 체크포인트의 ‘미연결/미실행/현재’는 당시 이력이다.

## Historical Application Checkpoint — 2026-10-11

- 최신 재개 기준은 [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md), [10/11 기록](docs/progress/2026-10-11_progress.md), [W5 보고서34](docs/verification/34_W5_PING_DISARM_WebSocket_and_Response_Matching_2026-10-10_ko.md)다. 아래9/29 이후의 current/pending 문구는 해당 시점 이력이다.
- 현재 마지막 실행 ESP 앱은 `esp32_wifi_link`. W4 상태 전달·W5 비구동 PING/DISARM·버튼/결과·거부·timeout/재접속을 마감했다. WS 상태100ms, TEL100ms, stale500ms. 브라우저 ARM/CMD는 미구현이다.
- 실제 PAGE JS57·실제 C 함수 PC21 PASS는 보드/전기/구동 증거와 별개다. 두 보드 각 USB·LiPo 미연결로 시험했고 **두 USB 분리 완료 사용자 확인**이다. 미보고 탈거/전압은 추정하지 않는다.
- [ARM/CMD 초기 계약](docs/plans/2026-10-10_WiFi_ARM_CMD_Control_Contract_ko.md)과 parser·ticket·owner 독립 모듈의 실제 PC15/12/9 PASS를 기록했다. owner 포함 ESP 전체 빌드 성공은 사용자 확인이며 원본 빌드 로그/바이너리 hash·새 플래시/보드 동작은 미확인이다. main·큐/UART·브라우저 제어 실행 경로는 미연결이다.
- 다음은 상태·시간 제한·ACK/TEL·취소/정지 흐름, 이후 zero-only 연결과 AC-H 전체·장비 조건별 AC-B/S다. READY/PING OK·owner 예약은 구동 허가가 아니다. 기존 `esp32_uart_bridge` 수동 hook1U·default-off30 PASS/1 FAIL과 전체 안전/주행 잔여 조건은 유지한다.
- 앱·모듈 역할과 빌드 폴더는 [펌웨어 목차](03_Firmware/README.md), 새 시험의 증거 보존은 [기록 절차](docs/verification/EVIDENCE_CAPTURE_GUIDE_ko.md)를 따른다. 과거 원본 부재를 새 문서로 복원한 것으로 기록하지 않는다.
- 9/30 A 실제 전진·active DISARM·S0·A/B 각각10%·3초 완료 범위는 [report32](docs/verification/32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)에 보존됐다.10/2 전원/배선 이력은 [당일 기록](docs/progress/2026-10-02_progress.md)을 따른다.

## Hardware Checkpoint — 2026-09-29 당시 이력

이 절과 [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md)가 아래 과거 시점의
current/pending 표현보다 우선한다. 세부 관측은 날짜별 progress/report에 보존한다.

- **9/29 현재 매핑:** A=왼쪽/M1/JENC_1/TIM3/left, B=오른쪽/M2/JENC_2/TIM5/right.
  교차시험 뒤 원래 연결로 복원했다. A +/−→M1A/M1B, B +/−→M2A/M2B 연결 완료다.
  두 엔코더 커넥터 교환 후 채널 독립성·전진 양수/후진 음수·정지 CPS0 사용자 보고 PASS.
  [report 29](docs/verification/29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md)가 현재 기준이다.
  아래 7월의 A=right/B=left는 당시 기록으로만 보존한다.
  [report31](docs/verification/31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md): A/M1 ±10% 회전·CPS 부호·정지, B/M2 DIR 보정 후 실제 양방향10%/300ms 확인.
  오른쪽 forward=HIGH/reverse=LOW로 사용자 수정·빌드·실행했다. 왼쪽 기존 LOW/HIGH는 유지하며 A의 양수 실제 전진 방향 관찰은 남았다.
- [9/23 report 28](docs/verification/28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md):
  네 encoder 입력에 1kΩ 직렬+MCU 측 15kΩ GND 풀다운 실제 납땜 사용자 확인.
  저항 8곳 및 전원 연결/단락 6곳 PASS, JENC_1/2 모두 +5.05V. 당시 보류한 실제 encoder 연결은
  9/26 진행했고 네 입력 LOW 0V/HIGH 약 2.86V 및 손회전 검사를 사용자 보고 PASS로 확인했다.
- 9/23 엔코더 제작 당시 도면은 VeroRoute `...ENC_Conditioning_WIP.vrt`와 동일 이름 PDF다.
  JENC_1=C50/R11~14, JENC_2=C54/R5~8; Pin1~4=GND/B/A/AUX_5V.
  좌표·저항 매핑·19개 Flying Wire pad의 정본은 report 28이다.
- 버스바 두 개로 +/− 분배. MDD B+=K1 87, B−=GND 16 AWG, K1 main leads=14 AWG.
  현재 두 모터가 각 M1/M2에 연결됐다. 예전 motor/MDD B+ disconnected 문장은 해당 날짜의 이력이다.
- T004 firmware/PWM PASS. T005A run01~06과 default-off 복구는
  [report 27](docs/verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md)에 보존;
  전체 T005A는 rail-off 수용 기준/release 항목 때문에 PARTIAL이다.
- 실제 HG-ESP32-S3-DevkitC-1은 왼쪽 BOOT 표기 버튼에서 EN LOW/송신 중단을 관측했다.
  오른쪽 RESET 표기 버튼에서는 GPIO0 LOW이고 송신이 유지됐다. 다른 보드로 일반화하지 않는다.
- ESP 수동 콘솔은 사용자 입력·빌드·플래시·HELP·실제 시험까지 완료했다.
  현재 M2 역방향10%/300ms, CMD(-50,-250,300), 수동hook=1U/기존 자동hook 네 개=0U다.
  종료 뒤 BENCH_FINISHED는 RESET_ESTOP도 차단하며 ESP 재부팅으로 새 시험을 준비한다.
  ESP는 UART USB 포트 간섭으로 만능기판 밖에 있고 GPIO17/18/GND만 대응 헤더로 연장했다.
  콘솔은 UART 표기USB/COM5/115200. #1 보드용2P 두 개 분리·절연, STM U5V/JP1 OPEN의USB 구성을 유지한다.
  [휴식 후 계획](docs/plans/2026-09-29_Next_Session_M1_Direction_and_Bench_Closeout_ko.md)에서 다음 A/M1 전진 방향 확인을 이어간다.
- [report 30](docs/verification/30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md):
  warm STM reset TEL169/16.8초, STM200~17000ms와300/400ms CPS0. 최초0~200ms/cold boot는 미검증이다.
  초기 ESP parser 경고6회는 보존했다. S1 OFF/ON 순간 CPS −10/+10은 즉시0 복귀로 마감했고 필터를 바꾸지 않았다.
- 사용자 확인 퓨즈는 Littelfuse F1=10A/F2=1A. 당시 K1주선14AWG 기록은11/19 양쪽12AWG 사용자 확인으로 정정됐다. 현재 구성을 반복해서 묻지 않는다.
  이번 S2 전후 rail0.23→11.78V, S0잠금 뒤5초1.28/30초0.59V는 관측이며 rail-off 전체 PASS가 아니다.
  마지막 셀 보고4.12/4.16/4.16V 및 앞선 배터리 관측은 report30에 보존한다.
- 마지막 정적 검사31개 중30 PASS, 시험hook 모두0 요구1개 FAIL이다. 현재 시험1U를 default-off 복구 완료로 표기하지 않는다.
  B 정방향err=0, 역방향err=1439는 각 로그에서 일정하며 그 사이 증가 원인은 미확정이다.
  마감 S0 잠금/S1 OFF/LiPo·두 USB 분리를 안내했으나 최종 분리 완료 응답은 아직 없다.

## Project Identity

- Current local project path on this machine: `C:\Users\eyh12\workspace\TIL\Projects\Tracked_Mobile_Robot`
- Repository-relative project path: `Projects/Tracked_Mobile_Robot`
- Goal: build a reliable STM32-based tracked mobile robot lower-control platform that can later expand to CAN, FreeRTOS, LL Driver, ROS 2, LiDAR, SLAM, and Nav2.
- First MVP is not full autonomy. The first MVP is safe low-speed drivetrain control with encoder feedback and command timeout.

## Fixed Hardware Context

| Area | Current decision |
| --- | --- |
| Low-level controller | NUCLEO-F446RE |
| Support controller | ESP32-S3 DevKitC |
| Motor driver | MDD10A dual-channel DC motor driver |
| Previous motor driver path | BTS7960 is superseded for the first drivetrain path |
| Battery | 3S LiPo |
| Power safety | Fuse, DC-rated main switch, LiPo alarm, measured buck converter output |
| IMU candidate | BNO08x |
| Chassis source drawing | `08_Mechanical_Design/source/chassis/R3_High_Config_Version_Tracked_Vehicle_Hole_Pattern_Drawing.dwg` |
| Adapter plate | 174 x 208.93379 mm PC 3T order candidate with the supplier minimum-hole response reflected in 8 holes changed to 3.0 mm. The user reported the fabricated custom PC plate received on 2026-08-26. Exact order-source identity, physical dimensions/hole pattern and chassis/module fit remain pending. |
| Electronics carrier | 150 x 100 mm universal PCB, 55 x 37 hole array |
| CAN controller | STM32 internal bxCAN |
| CAN transceiver | SN65HVD230-based MCU-230 module, user-reported owned/identified 2026-09-15; module terminal order, RS wiring, termination and dimensions not yet checked |
| USB-CAN adapter | CANable V2.0 Pro CANbus / CAN2.0 USBCAN, user-reported owned 2026-10-22; exact hardware/firmware/USB mode/termination and runtime unverified |
| DC main switch | Available; fused switch path validated 2026-07-10 and MDD10A input check repeated 2026-07-26 |

## Fixed Architecture Decisions

- STM32 owns final motor output permission.
- ESP32, PC, CAN, and future ROS 2 can request motion but cannot bypass STM32 safety.
- ADR-015 fixes ESP32-S3 as the only Final MVP production external command ingress. The production path is `ESP32 UART1 GPIO17/GPIO18 <-> STM32 USART1 PA9/PA10`; optional PC control must go through ESP32, and direct PC/ESP32 dual ownership is prohibited.
- MDD10A control model is motor당 `PWM + DIR`.
- Direction changes must ramp or set PWM to zero before changing `DIR`.
- Each MDD10A control signal has a required external reset-safe pull-down: `PC8/DIR1`,
  `PB6/PWM1`, `PC9/DIR2`, `PB7/PWM2` each use `10 kΩ` to GND. Breadboard reset,
  RevB-WIP schematic/ERC/PDF, permanent wiring continuity, power-up/NRST all-LOW and
  powered/no-motor regression passed.
- Board-power policy is fixed: development uses independent dual USB with UART TX/RX/GND only
  and no 5 V rail tie; standalone uses XL4015 #1 5 V to NUCLEO E5V and ESP32 5V with all USB
  removed. NUCLEO uses `JP5=PWR-E5V`, `JP1=open`. USB+buck simultaneous use is prohibited.
- The 2026-09-08 XL4015 #1 distribution keeps `5V_NUC` and `5V_ESP` separate on the perfboard.
  NUCLEO endpoints are `C8,R28/E5V`, `C9,R28/GND`; ESP32 endpoints are `C32,R26/5V`,
  `C31,R26/GND`. Board landings are separate lower-left 2P connectors: NUC `C1,R31/R32` and ESP
  `C1,R34/R35`, each pin 1=GND and pin 2=+5 V. This deliberate separation allows individual board tests.
  XL4015 #1 OUT+/OUT- directly split into two 26 AWG cable pairs ending in the NUC and ESP 2P plugs;
  there is no inline 4P connector. Removing both 2P plugs from the board opens both positive branches for
  dual-USB mode; NUCLEO then returns to `JP5=PWR-U5V`,
  `JP1=open` while powered off. Connector identity/rating, wire construction/length/termination,
  startup/steady current, voltage drop and temperature remain release gates.
- The first `...XL4015_1_Dual_Board_Power_WIP.vrt` review is FAIL. NUCLEO reaches the correct
  `C8/R28` and `C9/R28` endpoints, but ESP `5V_ESP` was routed to `C32/R35` and return to `C31/R35`.
  Those are the ESP32 J3 GND/GND end holes; the intended J1 pair is `C32/R26=5V`, `C31/R26=GND`.
  At that time the two 2P board landings were mistakenly treated as a footprint mismatch. The later user
  clarification established that they are the independently removable NUC and ESP supply inputs fed directly
  by two branches from XL4015 #1.
- The user then overwrote the same WIP at 04:14 and corrected the ESP branch: current endpoints are
  `C32/R26=5V_ESP`, `C31/R26=GND`, while the lower R35 pair is disconnected from new power. NUCLEO
  remains correct and the two 5 V nodes remain separate from each other and `AUX_5V`; this digital-routing
  subset passes. A full VRT grid/wire graph check found zero dangling endpoints, asymmetric track bits,
  cross-Net edges or Wire endpoint count errors in the new power paths. The intended dual-2P board topology
  also passes digitally. The user subsequently reported completing the new board-path soldering,
  all three instructed residual-voltage checks at 0 V and continuity-mode isolation verification. Record the
  zero-volt/isolation gross-short subset as operator-reported PASS without inventing individual Ω/OL values. The
  user then reported all four branch and two common-GND continuity paths passing, which closes the new board-path
  post-solder unpowered Gate as operator-reported PASS in the passive-board/two-2P-removed scope. Dual-2P
  source polarity/continuity and USB-free NUCLEO/ESP32 individual/combined powered tests also passed. Pre-connect
  was `5.02 V`; individual OUT was `4.97 V`; combined OUT/NUC E5V/ESP 5V was `4.95/4.94/4.95 V`,
  and power-off rails were all `0 V`. Current/drop/temperature and solder-side photo evidence remain open.
  When both 2P plugs are attached, `5V_NUC` and `5V_ESP` continuity through XL4015 #1 OUT+ is expected;
  dual-USB mode requires removing both plugs, not merely switching #1 OFF.
- UART/USB serial comes before CAN for first bring-up.
- CAN is still a required later phase.
- FreeRTOS comes after HAL bare-metal drivetrain behavior is validated.
- LL Driver migration comes after a known-good HAL baseline.
- ROS 2 bridge comes after low-level drivetrain safety, timeout, and odometry basics are validated.
- Physical E-stop RevB nominal control path is `F2 -> S0-A NC -> [S2 momentary NO OR K2-HOLD-NO] -> K2 coil`, with K2 pole 2 enabling the K1 coil. K1 opens the MDD10A `POWER+` feed when de-energized, independently of MCU output permission.
- The current input distribution is `LiPo+ -> F1 -> S1 -> S1 OUT/VBAT_PROTECTED`, then branches to
  K1 pin 30, XL4015 #1 IN+, XL4015 #2 IN+ and `F2 -> 6P.1 -> S0-A -> 6P.2 -> JESTOP.2`.
  `JESTOP.1` is unused with no 1-2 jumper. LiPo- goes to `PWR_GND`, both buck IN- and the MDD return/common ground.
- Physical E-stop monitoring uses a separate `5 V -> S0-B NC -> optocoupler LED` loop and 3.3 V pull-up/transistor output to `ESTOP_SENSE`. It does not prove the K1 main contact actually opened.
- With a healthy, released S2 and no S2-pair cross-short, E-stop release does not restore the K1 motor rail by itself. The 2026-08-24 audit identified the open `FM-ESTOP-014` gap: S2 stuck closed or a 6P S2-pair short can energize K2/K1 immediately when S0 is released or control power returns. On 2026-08-25 its verification scope was split: nominal healthy-path/no-auto-motion is MVP `T-ESTOP-005A`; stuck/short single-fault tolerance is post-MVP `T-ESTOP-005B`. The hazard remains a documented residual risk, and no single-fault-tolerant or industrial-safety claim is allowed. Firmware `DISARMED`/PWM zero is an independent layer, not hardware rail-off evidence.
- Current procured/selected Physical E-stop parts are Autonics `SF2ER-E2R2B-A` for S0, IDEC `ABW110G` for S2, Panasonic `TX2-12V` for K2 and Vishay `VO617A-3` for S0-B conditioning. K2 incoming unpowered screening passed. On 2026-08-28 S0 body/contact markings, two independent NC contact states, mechanical latch operation and cross-channel gross-short screen passed; VO617A-3 forward/reverse diode behavior and input-output gross-short screen also passed. S2 then arrived and its terminal `3–4` released-open/pressed-closed/momentary-return truth table passed. These are component-level low-voltage DMM screens, not insulation-withstand, powered or integrated-circuit PASS.
- WHEELTEC technical support confirmed `MG540P30_12V` at 12 V, rated 1.44 A/15 W/280 rpm/2.6 kgf·cm, stall 9 A/10 kgf·cm, 1:30 and PWM 5~20 kHz. Hall encoder is 13-line, 3.3~5 V pulled-up output; STM32 x4 gives `13 x 30 x 4 = 1560 counts/output rev`. Starting current, terminal resistance and thermal/duty-cycle detail remain unavailable.
- WHEELTEC repeated the same motor table in a follow-up support reply. This corroborates the manufacturer-supplied `1.44 A` rated/`9 A` stall values but is not an independent test or formal warranty datasheet.
- Two-motor coordination now uses `2.88 A` rated-total, `18 A` simultaneous stall at 12 V and a conservative `18.9 A` full-charge estimate at 12.6 V. TE Connectivity `V23134J1052D642` / `1393304-9` (12 V, 1 Form A NO) with `VCF7-1000`/`1393310-4` socket, `280756-4` main terminals x2 and `42281-1` coil terminals x2 was ordered on 2026-08-18 and received. On 2026-08-28 the exact parts were matched, coil resistance measured `89.5 ohm` against the official `81~99 ohm` band, the de-energized NO contact was open and the coil-contact low-voltage gross-short screen was open. On 2026-09-05 the user assembled the K1 socket with 18 AWG coil leads, 14 AWG `30/87` leads and a bidirectional `P6KE16CA` across `85/86`; terminal retention/end-to-end continuity passed and the assembled coil measured `91~92.4 ohm`. A 12.24 V, motor-disconnected control-only run then exercised K1 pickup/dropout through K2. Catalog ratings still numerically cover the 18.9 A envelope, but the 14 AWG-to-`280756-4` termination basis, actual MDD10A downstream rail, motor-load waveform, voltage-drop/thermal and release timing remain open. Panasonic `ACA14535` remains a comparison benchmark, not the procured K1.
- Littelfuse `0287010.PXCN` ATOF 10 A/32 VDC remains the provisional F1 prototype candidate for short/harness protection, not a proven locked-rotor protector. The received Littelfuse holder has `GXL 12AWG SCL -LF-` leads; visual inspection, fuse/holder continuity and light-movement continuity passed unpowered. The fuse itself is marked `LITTELFUSE/257/32V/10`, so its identity/time-current curve must be reconciled with the ordered 287 ATOF part before release. Loaded voltage-drop/thermal, interruption and locked-rotor claims remain open. AWG 12 remains the preferred released common harness because TE `280756-4` accepts AWG 12~10; per-motor AWG 16 remains the branch candidate.
- F2 is the ordered Littelfuse `0287001.PXCN` 1 A ATOF with `FHAC0001ZXJA` holder. The received set passed the operator-reported unpowered continuity/movement screen on 2026-08-28, but the exact physical marking was not captured in immutable evidence and its powered time-current, voltage-drop and thermal behavior remain open. The 6P item began as a loose male/female waterproof connector kit; on 2026-09-05 the user completed the 18 AWG first article and full assembly, terminal retention, straight-through continuity/isolation and switch truth tables. The fixed cavity assignment is `1-2=S0-A NC`, `3-4=S0-B NC`, `5-6=S2 momentary NO`. Three `P6KE16CA-E3/54` coil-clamp candidates arrived; exact `CA` marking, no stripe and both-direction continuity/diode-mode open passed the identity/gross-short screen, and one was installed across K1 `85/86`. Clamp waveform/energy and loaded K1 release timing remain open.
- The historical Physical E-stop perfboard RevC digital checkpoint is `09_Electrical_Design/VeroRoute/Tracked_Mobile_Robot_Perfboard_RevC_Estop_FINAL.vrt`, 122,915 bytes, SHA-256 `680999D4AF62FC953635B7AA56EE6DE31CD4CCCF2A39F3C9F8E2B7170A70DFF2`. The initial 2026-09-07 WIP audit (`122,116 bytes / 43FD79BA...`) is historical after the user's later saves. Current WIP is 122,124 bytes with the old K2 label order; `Tracked_Mobile_Robot_Perfboard_RevC_Estop_K2_Label_Corrected_WIP.vrt` is the current label-corrected working file, 122,124 bytes, SHA-256 `13BD2C696521758112B567EC36912EF341935BB69EA2C3DD0B567B72EBF92FC1`. Its stored K2 labels are `12,10,9,8,1,3,4,5`; the user's component-side screenshot shows R19=`12/10/9/8`, R21=`1/3/4/5`, matching the existing runbook table. The user attributed the drawing error to applying datasheet bottom-view numbering directly to the component side. Label correction is verified; physical pad identity/continuity and full as-built/source-PDF linkage are not. Earlier bench values remain raw because actual probe contacts were not verified. Use the latest dated progress/runbook status for the next bench step. On 2026-09-08 the user ended additional NC/NO relay retests; retain existing nominal relay PASS and R02-R05 continuity results and mark R06-R09 skipped rather than passed. The subsequent Gate 2 wire-removal/independence checks are now an operator-reported functional PASS. Current artifact sizes/hashes and older checkpoints are recorded in `09_Electrical_Design/VeroRoute/README.md`.
- On 2026-09-05 the user reported completing the RevC perfboard soldering and the plan's local unpowered continuity/isolation checks. Final in-circuit values included R14 `9.94 kOhm`, U1 LED approximately `0.872 V` forward/open reverse, K2 coil `1.025 kOhm` and R9~R12 `10.08/10.35/9.95/9.77 kOhm`; session photos were reviewed but not copied into the repository. The 6P and external control path were then integrated as `S1 OUT -> F2 -> 6P.1 -> S0-A NC -> 6P.2 -> JESTOP.2`, leaving board `JESTOP.1` unused; `JESTOP.1` must never be jumpered to `.2`. `6P.3/.4` carry S0-B and `6P.5/.6` carry S2.
- On 2026-09-08 the user completed the remaining unpowered S0-A/S0-B wire-open independence sequence: both restored baselines had continuity; opening S0-B opened only `JESTOP.3<->.4`; restoring it recovered continuity; opening S0-A opened only `S1 OUT<->JESTOP.2`; final restoration recovered both paths. This is an operator-reported functional Gate 2 PASS. Exact removed cavities/terminations, numeric Ω/OL and photos were not provided, so evidence metadata remains incomplete. Do not repeat the completed nominal switch/relay tests. The user also confirmed the old direct D9/PC7-to-GND stimulus jumper is absent; that preflight item is closed.
- On 2026-09-08 the user confirmed there is no separate direct D9/PC7-to-GND jumper. XL4015 #1 now supplies the USB-free NUCLEO/ESP32 branches and XL4015 #2 supplies `R13.1` through `J3.1`; their OUT+ rails remain separate. #2 measured `5.03 V` no-load and `5.08 V` at J3. With STM32 3V3 at `3.30 V`, conditioned `ESTOP_SENSE` measured released `0.06 V`, pressed/latched `3.27 V`, released again `0.06 V`, and S0-B conductor-open `3.27 V steady`. These pass the `0.99/2.31 V` LOW/HIGH thresholds in the operator-reported voltage-function scope. LED-loop current, instrument/photo/raw metadata and exact restored voltage remain open, so formal `T-ESTOP-003` evidence is PARTIAL. `T-ESTOP-004` firmware/PWM integration was not run.
- The first powered K2 attempt measured about `12.22 V` at the assumed coil points but produced no pickup. Root cause was applying the Panasonic TX2 datasheet's **BOTTOM VIEW** numbering directly to the component side: physical pin 1(+) and pin 12(-) were reversed. The corrected component-side left end is upper pin 12/GND and lower pin 1/`K2_COIL_P`; the two contact poles remain functional as `9(COM)->8(NO)` for seal-in and `4(COM)->5(NO)` for K1 permission. After rewiring, a 12.24 V, MDD10A-B+-disconnected run held `JK1COIL.1` at `12.19 V` after S2 release, opened K2/K1 on S0 press, did not auto-restart on S0 release or S1 OFF->ON, and required a new S2 action. The integrated `JESTOP.3<->.4` S0-B NC truth table also passed unpowered. These are operator-reported control-only results; conditioned voltage-function passed later, while firmware/PWM integration, direct downstream motor rail, load/thermal/transient and actual motor-stop tests remain open.
- A 2026-08-25 source audit found that normal production `CMD(vx,w)` was not mapped to left/right PWM/DIR and TEL motor/battery fields were placeholders. P-02A fixed a normalized, coupled-saturation open-loop mixer and pure-function/vector contract. On 2026-08-27 P-02B HAL-independent mapper source/build and vectors reached the historical `23/23` checkpoint; P-02C-1 added `motor_output_set_signed()` with provisional polarity and fail-safe range/error handling and reached the historical `24/24` checkpoint. P-02C-2 then connected production `handle_cmd()` as validation -> `ARMED` -> E-stop -> mapper at a 100-permille cap -> E-stop -> mutually exclusive controlled-raw or production-signed output -> E-stop -> success-only command/timestamp commit and ACK. Mapper/output failures stop all output, zero stored `vx/w`, send ERR and return. That P-02C-2 checkpoint was `21 + 2 + 2 = 25/25`; its 32-object forced build exited 0 with ELF `text=29216`, `data=172`, `bss=2832`, and nonzero mapper/signed-adapter linkage.
- P-03A/P-03B moved timeout enforcement into a pre-RX helper that stops all output, zeros stored `vx/w` and enters `DISARMED`; accepted `ARM` resets the first-CMD window to the default 300 ms and current tick. Its historical canonical host/static checkpoint is `22 + 2 + 2 = 26/26`; the forced 32-object ARM build exited 0 with no warning/error diagnostics and ELF `text=29268`, `data=172`, `bss=2832`. On 2026-08-28 the motor/LiPo-disconnected 300 ms target run passed timeout-to-`DISARMED`, CMD-only rejection, ARM-only old-command non-restoration, new ARM+CMD recovery and final DISARM. PB6/PB7 produced two expected about 19.06 kHz/5% bursts while PC8/PC9 stayed LOW; all-hooks-`0U` restore then held all four nets LOW for 10 s. A later canonical `REQ-SAFE-004 timeout_ms=500` run03 also passed the same state/recovery contract in one D4/D5 UART+D0~D3 timeline: first PWM active span `498.4085 ms`, about 19.043 kHz/4.99%, timeout-safe transition, three expected CMD-only rejections/expiry checks, fresh ARM+CMD recovery and final 6.545 s no-reactivation. This closes `REQ-SAFE-004` in the motor/LiPo-disconnected UART+MCU control-net scope. Run03 used an operator-reported dual-reset release, but the RST nets were not captured. Post-run run04 then passed source hooks `0U`, host/static `26/26`, script-disabled startup DISARM/PING/READY, ARM/CMD TX 0, about 14.3 s/144 post-READY `DISARMED/zero` TEL and D0~D3 10 s all-LOW. Channel/forward polarity, exact controlled BIN linkage, clean electrical cold-start and actual motor evidence remain open.
- On 2026-08-29 P-04A replaced the STM TEL `left_pwm/right_pwm` placeholders with `motor_output_get_applied()` software-cached signed permille and extended the ESP32 structured parser/log. Its historical canonical host/static checkpoint was `23 + 2 + 2 = 27/27`; the user-run STM32CubeIDE incremental build passed 0 errors/0 warnings with ELF `text=29428`, `data=172`, `bss=2832`, and both boards were reported flashed. Controlled run01 had 49 TEL: all 7 accepted forward-command samples were `50/50`, while 5 ARM-only and 37 DISARMED samples were `0/0`; timeout/reject/expiry/recovery/final-DISARM stale reports were zero. Post-test run02 had script disabled, ARM/CMD TX 0 and all 50 TEL `DISARMED/0/0`, with a 43-TEL/4.2 s post-READY safe tail. This closes P-04A only in the UART/software-cache scope. Reverse/asymmetric sign, same-run physical PWM, exact flashed-binary linkage, battery and actual motor remain open.
- As of 2026-09-08, S2/P6KE incoming screens, the 18 AWG 6P harness, cavity/pair mapping, continuity/isolation and retention are operator-reported PASS. K1/K2 nominal control-only pickup/dropout and no-auto-restart passed after correcting K2 polarity; S0-A/S0-B wire-open independence is a functional PASS. The new XL4015 #1 dual-2P board/source paths and individual/combined board power passed, and XL4015 #2 powered the conditioned S0-B/VO617A/PC7 voltage-function PASS. Remaining blockers include firmware/PWM integration, direct MDD10A downstream-rail evidence, F1/F2/14-AWG termination coordination, load/thermal/transient tests and missing raw evidence—not tooling delivery or loose-harness assembly.
- The downloaded WHEELTEC chassis bundle itself contained no MG540 rating evidence; the values above come from the separate 2026-08-17 manufacturer support reply preserved under `assets/vendor/wheeltec`.
- Step 6 fixed the functional circuit/net architecture, connector/test-point partition and backfeed boundary in `25_Physical_EStop_RevB_Circuit_Architecture_ko.md`.
- MVP K1 actual-off evidence is direct downstream continuity/voltage measurement; K2/control state alone is not proof. Protected PA4/PB0 dual-rail sensing remains a post-MVP automatic diagnostic option.
- PC7 is configured for MVP `ESTOP_SENSE` as an internal-pull-up, active-HIGH/open-fault input. A motor-disconnected direct PC7-to-GND runtime subtest passed healthy boot, asserted/open fault latch, ARM/CMD rejection, reset-while-active rejection, release-with-latch persistence and explicit-reset-to-`DISARMED`; this is firmware/direct-pin evidence only, not VO617A-3/S0-B/K1 proof. PA4 upstream `VBAT_PROTECTED_SENSE` and PB0 downstream `MOTOR_VBAT_SAFE_SENSE` remain post-MVP candidates.
- Step 5 baselined `REQ-ESTOP-001~020`: 15 MUST, 5 SHOULD. `REQ-ESTOP-012~015` and precision `T-ESTOP-006` are post-MVP; MVP-linked TBR items still close before their powered-test gates.

## Fixed Engineering Process Decisions

- Project planning and verification use a tailored systems-engineering lifecycle and lightweight Vee traceability.
- `docs/portfolio/03_Engineering_Basis_and_Standards_Traceability_ko.md` is the canonical Engineering Basis ID and standards-claim boundary.
- Work completed before 2026-08-10 is treated as `RETROSPECTIVE ALIGNMENT` unless its original decision record cites the source. New requirements, ADRs and tests use the selected Basis ID as an `ADOPTED FORWARD BASIS` before the decision.
- Basis ID linkage does not claim full standard conformance, certification, ISO 13849 PL, SIL, EMC/IP rating or MISRA compliance.
- New requirements and major design decisions should connect at least one Basis ID and one Test ID.
- Firmware learning workflow is user-authored: Codex inspects the current source and history, explains one small
  code change with its location and reason, the user types and saves it, and Codex reviews the saved result.
  Build, flash and bench proceed when the user directs. Codex does not write a complete firmware harness unless
  the user explicitly requests direct implementation.

## Current Pin Allocation And Candidates

| Function | Candidate |
| --- | --- |
| PC bench debug/encoder logger; historical PC-first evidence only | PA2 / PA3, USART2; production command RX disabled |
| STM32 production ESP bridge UART TX/RX | PA9 / PA10, USART1 |
| ESP32 production UART TX/RX | GPIO17 / GPIO18, UART1 |
| Firmware motor channel 1 PWM, bench-confirmed | PB6, TIM4_CH1 -> MDD10A PWM1 |
| Firmware motor channel 2 PWM, bench-confirmed | PB7, TIM4_CH2 -> MDD10A PWM2 |
| Firmware motor channel 1 DIR, bench-confirmed | PC8 -> MDD10A DIR1 |
| Firmware motor channel 2 DIR, bench-confirmed | PC9 -> MDD10A DIR2 |
| Optional power gate/brake | PC6 / PC5 only if a separate circuit is added |
| Encoder channel 1 A/B, motor-off bench-confirmed | PB4 / PB5, TIM3 |
| Encoder channel 2 A/B, motor-off bench-confirmed | PA0 / PA1, TIM5 |
| K1 upstream rail ADC candidate | PA4, ADC12_IN4 -> `VBAT_PROTECTED_SENSE` |
| K1 downstream rail ADC candidate | PB0, ADC12_IN8 -> `MOTOR_VBAT_SAFE_SENSE` |
| Physical E-stop sense, configured/direct-runtime partial | PC7 GPIO input, internal pull-up, active HIGH/open -> `ESTOP_SENSE` |
| IMU I2C | PB8 / PB9, I2C1; socket/debug wiring and unpowered checks user-reported PASS 2026-09-19; powered integration pending |
| IMU interrupt, 2026-09-15 design selection | PB1 / EXTI1, CN10 pin 24 = H_NUC_UP_R4 pin 12, C17/R4; JDBG_IMU pin 2 / Net24; wiring/unpowered checks user-reported PASS 2026-09-19, firmware configuration pending |
| IMU reset, 2026-09-15 design selection | PC4 GPIO output, CN10 pin 34 = H_NUC_UP_R4 pin 17, C22/R4; JDBG_IMU pin 1 / Net23; wiring/unpowered checks user-reported PASS 2026-09-19, firmware configuration pending |
| CAN RX/TX | PA11 / PA12, CAN1 |
| SWD | PA13 / PA14 preserved |

2026-09-15 CAN reservation check: preserve PA12/TX at CN10 pin 12 =
`H_NUC_UP_R4` pin 6 (`C11/R4`) and PA11/RX at CN10 pin 14 =
`H_NUC_UP_R4` pin 7 (`C12/R4`). Both are unused in the current `.ioc` and VRT;
keep adjacent breakout pads `C11/R3` and `C12/R3` available. Do not allocate
these pins to IMU INT/RESET. IMU I2C remains PB8/PB9. The owned transceiver is now
identified as an SN65HVD230-based MCU-230 module. Any optional RS-control GPIO and
connector footprint depend on the actual module's exposed pins, circuit and dimensions.

## CAN Parts Needed Later

Minimum CAN bring-up parts:

- SN65HVD230-based MCU-230 transceiver module: already owned; the TI transceiver uses nominal 3.3 V supply. Verify actual module terminal order, RS wiring and termination before its hardware connection.
- CANable V2.0 Pro USB-CAN adapter: already owned; verify exact board and slcan/candleLight or other installed firmware/USB mode before selecting host tools.
- Two bus-end 120 ohm terminations: inspect both modules' onboard termination before buying additional resistors.
- Twisted pair wire for CANH/CANL
- Common GND wire for bench prototype
- Jumper wires or small breadboard/prototype connector

Avoid MCP2515 as the first STM32 path because STM32F446RE already has bxCAN. MCP2515 is an external SPI CAN controller and is unnecessary for this project unless there is a specific later reason.

## Current Documentation State

The current canonical architecture docs are under `01_System_Architecture/*_ko.md`.

현재 작업용 문서:

- [현재 작업 현황](docs/handoff/CURRENT_SESSION_CONTEXT.md): 최신 재개 지점과 해석 경계
- [9/29 진행 기록](docs/progress/2026-09-29_progress.md): 단일 모터·DIR 보정 마감 및 다음 작업
- [단일 모터 보고서](docs/verification/31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md): 원본12개와 실제 회전·정지·미확정 관측
- [T005A 보고서](docs/verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md): 전력단 연결·관측과 미결 기준
- [엔코더 조정부 보고서](docs/verification/28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md): 새 배선 좌표·검사 결과·실제 엔코더 연결 순서

아래 상세 색인은 각 문서 작성 당시의 범위와 상태를 설명한다. 날짜별 build/시험 결과를 최신 보드 상태로 간주하지 않는다.

Important docs:

- `docs/handoff/2026-09-07_session_recovery_handoff.md`: historical 9/7 continuation summary, preserved results, remaining work and artifact identity after recovering the interrupted documentation/Git closeout
- `docs/progress/2026-09-07_progress.md`: historical 9/7 documentation/recovery work and host checks; no new hardware test
- `docs/plans/2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md`: historical 9/5 continuation runbook; the then-remaining wire-open evidence, conditioned `ESTOP_SENSE`, firmware and direct downstream-rail gates
- `docs/progress/2026-09-05_progress.md`: historical 9/5 RevC/K1/6P assembly, K2 polarity corrective action and motor-disconnected control-only bench results
- `docs/verification/24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md`: bounded 2026-09-05 evidence and explicit exclusions
- `docs/plans/2026-09-03_RevC_Unpowered_Photo_Hole_DMM_Inspection_Plan_ko.md`: completed historical RevC local unpowered inspection runbook with the K2 bottom-view erratum
- `docs/portfolio/03_Engineering_Basis_and_Standards_Traceability_ko.md`: Engineering Basis ID catalog, past/future application timing and standards-claim boundary
- `docs/progress/2026-08-10_progress.md`: Engineering Basis adoption and final MVP matrix linkage record
- `08_Motor_Driver_and_HBridge_Control_ko.md`: MDD10A decision and PWM+DIR control contract
- `20_Motor_Driver_Selection_Comparison_ko.md`: BTS7960 to MDD10A decision history and comparison
- `11_System_Block_Diagram_and_Interface_Map_ko.md`: full hardware/software interface map
- `14_CAN_Bus_Integration_Plan_ko.md`: CAN ID and frame plan
- `16_Control_Loop_and_State_Machine_ko.md`: safety state machine and motor output rules
- `19_Architecture_Decision_Record_ko.md`: accepted, deferred, superseded decisions
- `02_Hardware_Validation/03_MDD10A_Logic_Input_Test.md`: 2026-07-26 STM32 pin-only and MDD10A powered/no-motor logic validation record
- `07_Embedded_Learning_Notes/README.md`: embedded learning note structure, concept notes, board practice logs, protocol labs, measurement logs
- `07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/001_UART_Command_Telemetry_Protocol_ko.md`: UART command/telemetry protocol learning note
- `07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/002_PC_Telemetry_Dashboard_Mock_ko.md`: PC-side dashboard mock plan
- `07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/003_Optional_WebSocket_AI_Log_Diagnosis_ko.md`: optional WebSocket and AI-assisted log diagnosis plan
- `04_PC_Serial_Control/tools/UartMvpTool.ps1`: Windows PowerShell PC-side UART MVP frame builder, sender, monitor, scripted smoke test, and raw/parsed logger
- `04_PC_Serial_Control/tools/uart_mvp_tool.sh`: Ubuntu/Linux Bash PC-side UART MVP frame builder, sender, monitor, scripted smoke test, and raw/parsed logger
- `04_PC_Serial_Control/tools/uart_mvp_tool.py`: Python PC-side UART MVP frame builder, sender, monitor, scripted smoke test, and raw/parsed logger
- `04_PC_Serial_Control/web_serial_dashboard`: browser Web Serial UART MVP dashboard
- `04_PC_Serial_Control/tools/ServeWebDashboard.ps1`: Windows localhost static server for Web Serial dashboard
- `04_PC_Serial_Control/tools/serve_web_dashboard.sh`: Ubuntu/Linux localhost static server for Web Serial dashboard
- `04_PC_Serial_Control/docs/01_PC_UART_MVP_Test_Tool_ko.md`: PC-side UART MVP test guide
- `04_PC_Serial_Control/docs/02_STM32_UART_MVP_Firmware_Guide_ko.md`: historical PC-first STM32 USART2/ring-buffer/parser implementation guide
- `04_PC_Serial_Control/docs/03_Ubuntu_UART_MVP_Test_Tool_ko.md`: Ubuntu PC-side UART MVP test guide with `/dev/ttyACM0`, `dialout`, and `stty` notes
- `04_PC_Serial_Control/docs/04_Web_Serial_Dashboard_ko.md`: browser Web Serial dashboard guide
- `04_PC_Serial_Control/docs/05_UART_MVP_Runbook_ko.md`: historical PC-first end-to-end UART MVP execution guide for Web dashboard and terminal tools
- `04_PC_Serial_Control/docs/06_STM32_UART_MVP_Detailed_Implementation_ko.md`: historical PC-first STM32CubeMX implementation guide for NUCLEO-F446RE, USART2, ring buffer, parser, state machine, timeout, and telemetry
- `07_Embedded_Learning_Notes/03_ESP32_Board_Practice/001_ESP32_UART_Command_Bridge_ko.md`: ESP32 UART1 loopback, STM32 PING/PONG/TEL integration, scripted safety sequence, timeout-zero, and final evidence
- `07_Embedded_Learning_Notes/03_ESP32_Board_Practice/002_ESP32_IDF_Environment_Bringup_ko.md`: ESP32-S3 ESP-IDF v6.0.2 bring-up evidence
- `08_Mechanical_Design/01_Adapter_Plate_and_Electronics_Layout_ko.md`: adapter plate and electronics placement baseline, Rev A state, and remaining physical checks
- `08_Mechanical_Design/02_Adapter_Plate_RevA_Manufacturing_Preflight_ko.md`: Rev A dimension, A4 1:1, vendor-template PDF, vector-scale, and order-attempt record
- `08_Mechanical_Design/source/chassis/README.md`: preserved original R3 tracked-chassis hole-pattern DWG and SHA-256
- `08_Mechanical_Design/releases/revA/README.md`: Rev A DXF, DWG, SVG, PDF release-file index and SHA-256 values
- `08_Mechanical_Design/references/vendor_templates/README.md`: preserved Multimaker source template, original filename, and SHA-256
- `assets/screenshots/mechanical_layout/README.md`: adapter plate and electronics layout screenshot index
- `09_Electrical_Design/README.md`: RevB-WIP current scope, RevA history, verified/TBD boundary and source/evidence index
- `09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevB/Tracked_Mobile_Robot_Wiring_RevB.kicad_sch`: current pull-down-integrated KiCad schematic source
- `09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevB/README.md`: RevB-WIP checkpoint evidence hashes and remaining gate
- `09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevA/Tracked_Mobile_Robot_Wiring_RevA.kicad_sch`: historical pre-pull-down KiCad schematic source
- `09_Electrical_Design/01_Perfboard_Low_Current_Allocation_Plan_ko.md`: historical 150 x 100 mm/55 x 37-hole low-current zone planning baseline; current physical status and corrected K2 mapping are recorded in report 24, the 2026-09-05 runbook/progress and the VeroRoute README, with digital as-built verification still open
- `09_Electrical_Design/04_RevB_Schematic_Functional_Layout_Learning_and_Rework_Plan_ko.md`: RevB electrical WIP baseline freeze and post-learning portfolio-layout rework gate
- `09_Electrical_Design/05_Perfboard_Photo_Dimension_and_Dry_Placement_Input_Checklist_ko.md`: actual board/part photo, dimension and occupied-hole inputs required before dry placement
- `09_Electrical_Design/06_Perfboard_Photo_Derived_Occupancy_and_Pulldown_Dry_Placement_ko.md`: actual solder joints + Onshape body/removal cross-check, preliminary fixed-hole map and R9~R12 candidate
- `09_Electrical_Design/07_Perfboard_Digital_Layout_Workflow_Decision_ko.md`: adopted pre-solder 1:1 component/solder-side and KiCad-net-to-hole review Gate; workflow progressed through the RevC VeroRoute FINAL/PDF checkpoint
- The 150 x 100 mm carrier is not blank: NUCLEO-F446RE, ESP32-S3 and BNO085 socket/header positions are user-confirmed permanently soldered. Preserve their removal envelopes and the ESP32 antenna keep-out; the upper-right open area is the first low-current expansion candidate.
- `09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevA/reports/2026-07-28_Tracked_Mobile_Robot_Wiring_RevA_erc.rpt`: dated ERC 0/0 evidence
- `09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevA/exports/2026-07-28_Tracked_Mobile_Robot_Wiring_RevA_draft.pdf`: RevA human-review export
- `docs/progress/2026-09-01_progress.md`: historical RevC FINAL/PDF and partial-solder checkpoint; its open assembly/continuity status and artifact hashes were superseded by later work
- `docs/progress/2026-08-30_progress.md`: previous firmware/tooling checkpoint; canonical `29/29`, default-off reset-harness source/static + ESP isolated build PASS, reset-harness board runtime/target flash OPEN and VH-30J/WX-03B arrived-but-uninspected boundary
- `docs/progress/2026-08-29_progress.md`: historical P-04A completion and P-04B reason/command-age/direct-PC7 active-latch checkpoint, including the pre-reset-harness `28/28` and paired hook-0 isolated-build boundary
- `docs/verification/23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md`: P-04B reason/accepted-CMD age, timeout and direct-PC7 active/latch UART subset with reset and hook-0 target reflash/runtime limitations
- `assets/logs/firmware_build/2026-08-29_p04b_hook0_isolated_build_pass.md`: pre-reset-harness all-hooks-`0U` isolated STM32/ESP32 build run, retained artifact hashes and explicit no-flash/no-runtime boundary
- `docs/verification/22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md`: P-04A positive symmetric/zero-state target UART result, raw evidence hashes and measured-output limitations
- `docs/progress/2026-08-28_progress.md`: historical K1/S0/S2/VO617A-3/P6KE/F2 incoming and P-03/REQ-SAFE-004 target-runtime checkpoint
- `docs/verification/19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md`: K1/S0/S2/VO617A-3/P6KE/F2 unpowered incoming evidence and 6P loose-kit/tooling boundary
- `docs/verification/20_P03_Command_Timeout_Disarmed_Rearm_Target_Runtime_Test_Report_2026-08-28_ko.md`: P-03 current-default target UART/PWM recovery, evidence hashes and all-hooks-`0U` safe restore
- `docs/verification/21_REQ_SAFE_004_500ms_Command_Timeout_and_Recovery_Target_Runtime_Test_Report_2026-08-28_ko.md`: canonical 500 ms same-run UART/PWM acceptance and run04 post-test safe restore evidence/hashes
- `docs/progress/2026-08-27_progress.md`: historical P-02B~P-02C-2 and P-03A/P-03B source/static/full-build completion, canonical `26/26` and partial-arrival transition
- `docs/progress/2026-08-26_progress.md`: dated pre-arrival schedule decision and P-01/P-02A baseline; superseded by later progress records
- `docs/plans/2026-08-26_Pre_Arrival_Schedule_ko.md`: historical pre-arrival execution schedule; `P-01~P-09` daily allocation, milestones, buffers and delivery transition rules
- `docs/progress/2026-08-25_progress.md`: current scope baseline; final remaining-work audit, `005A/005B` scope split, evidence boundaries and pre-arrival queue
- `docs/plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`: authoritative final-MVP remaining-work sequence and `P-01~P-09` scope definitions
- `docs/progress/2026-08-24_progress.md`: historical direct-PC7 firmware/runtime evidence, F1/K2 incoming prechecks and initial `FM-ESTOP-014` finding
- `docs/verification/18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md`: motor-disconnected direct-PC7 runtime and unpowered F1/K2/resistor evidence with explicit scope limits
- `docs/progress/2026-08-18_progress.md`: historical final 19 kHz perfboard gate PASS, MG540 manufacturer values, TE K1 order and initial F1/AWG 12/K1 incoming actions
- `docs/handoff/2026-08-18_k1_order_and_physical_estop_continuation_ko.md`: historical continuation source superseded by the 2026-08-25 progress/plan and 2026-08-28 progress/reports 19~20; it is not the current hardware-evidence baseline
- `docs/progress/2026-08-12_progress.md`: historical UART Gate C and motor-disconnected timeout/fault/reset-boot completion state, external `10 kΩ` pull-down decision
- `docs/verification/15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md`: current T-BRIDGE-008A/008B report, artifact metadata and evidence boundaries
- `docs/verification/16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md`: command-timeout, software-fault latch, reset FAIL/root cause, `10 kΩ` pull-down PASS and final safe restore report
- `docs/handoff/2026-08-13_power_and_physical_estop_session_ko.md`: historical source for RevB pull-down, board power/back-power and initial Physical E-stop work; superseded by the 2026-08-18 K1 handoff
- `docs/handoff/2026-08-12_focused_uart_gate_c_session_plan_ko.md`: completed historical Gate C execution runbook; not the current next-work instruction
- `docs/progress/2026-08-11_progress.md`: historical partial-frame-name checkpoint before Gate C completion
- `docs/verification/14_ESP32_Partial_Frame_Name_ACK_Recovery_Test_Report_2026-08-11_ko.md`: historical partial-frame-name report
- `docs/progress/2026-08-07_progress.md`: historical trailing-comma and required-`seq` uint32-overflow subvector PASS checkpoint
- `docs/handoff/2026-08-06_safe_uart_baseline_handoff.md`: historical pre-partial-name continuation checkpoint
- `docs/progress/2026-08-06_progress.md`: historical duplicate-seq subvector PASS and post-test 14.42 s safe UART checkpoint
- `docs/progress/2026-08-04_progress.md`: historical Gate A/B, wrong-ACK and active DISARM 23.50 us checkpoint
- `docs/handoff/2026-08-04_uart_runtime_and_active_disarm_handoff.md`: historical controlled-test handoff superseded by the 2026-08-06 handoff
- `docs/verification/09_ESP32_STM32_UART_Response_Gated_Startup_Test_Report_2026-08-03_ko.md`: Gate A exact startup, Gate B bounded loss/stale response/reset recovery and evidence limits
- `docs/verification/10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md`: active DISARM UART RX end to PWM last-edge MCU-pin first baseline
- `docs/verification/11_ESP32_Duplicate_Required_Seq_ACK_Recovery_Test_Report_2026-08-06_ko.md`: T-BRIDGE-008A duplicate required `seq` ACK rejection/recovery and post-test safe restore report
- `docs/verification/12_ESP32_Trailing_Comma_ACK_Recovery_Test_Report_2026-08-07_ko.md`: T-BRIDGE-008A trailing-comma ACK rejection/recovery, current safe restore, full-build `0/0` and artifact reproduction report
- `docs/verification/13_ESP32_Required_Seq_Uint32_Overflow_ACK_Recovery_Test_Report_2026-08-07_ko.md`: T-BRIDGE-008A required-`seq` uint32 overflow ACK rejection/recovery and post-test safe restore report
- `assets/logs/firmware_build/2026-08-07_post_t_bridge_008a_trailing_comma_safe_clean_build_pass.txt`: retained post-Clean full-build console proving 31-object recompilation, link and `0 errors / 0 warnings`
- `assets/logs/firmware_build/2026-08-07_t_bridge_008a_required_seq_uint32_overflow_ack_controlled_and_safe_build_flash.md`: controlled/safe artifact hashes, builds and session-observed flash evidence for the overflow subvector
- `docs/progress/2026-08-03_progress.md`: historical logic-analyzer PWM/direction, fixed-delay normal sequence and response-gated source/build checkpoint
- `docs/handoff/2026-08-03_uart_response_gated_startup_implementation_handoff.md`: historical implementation checkpoint, superseded by 2026-08-04 handoff
- `docs/handoff/2026-08-03_uart_strict_parser_regression_handoff.md`: response-gated implementation 이전의 historical strict-parser baseline
- `docs/verification/08_ESP32_STM32_UART_Strict_Parser_Normal_Sequence_Test_Report_2026-08-03_ko.md`: current strict-parser controlled normal-sequence result and scope limit
- `assets/logs/esp32_uart_bridge/2026-08-03_strict_parser_normal_sequence_pass.txt`: raw ESP32 monitor evidence for the 2026-08-03 controlled normal sequence
- `03_Firmware/tests/test_firmware_contract.py`, `test_drive_command_mapper_contract.py`, `test_uart_frame_contract.py`, `README.md`: STM32/ESP32 pin, timer, UART, E-stop, encoder sign, mapper, signed output adapter, production caller, timeout-to-`DISARMED`, applied-output/reason-command-age telemetry와 default-off P-04B reset harness를 포함한 host/static contract preflight; latest recorded result is `30/30 PASS` (reports 26/27); the earlier `25 + 2 + 2 = 29/29 PASS` is historical, and neither substitutes for target electrical evidence
- `03_Firmware/tools/Build-Firmware.ps1`, `README.md`: repository build trees를 건드리지 않는 isolated STM32/ESP32 build workflow
- `assets/logs/firmware_build/2026-07-30_laptop_firmware_preflight.md`: contract test, isolated clean-build result, artifact hashes and laptop-only evidence boundary
- `02_Hardware_Validation/09_Motor_Output_Waveform_and_Shutdown_Latency_Test.md`: logic-analyzer channel map and exact PWM/direction/shutdown timing procedure
- `03_Firmware/stm32_uart_mvp/Core/Inc/encoder_speed.h`, `Core/Src/encoder_speed.c`: TIM3/TIM5 modular delta, int64 accumulation and counts/s module
- `assets/logs/encoder/2026-07-29_encoder_speed_stationary_pass.txt`: stationary dual-encoder speed-log evidence
- `assets/logs/encoder/2026-07-29_dual_encoder_speed_hand_rotation_pass.txt`: dynamic dual hand-rotation delta/counts/s evidence
- `assets/logs/encoder/2026-07-29_dual_encoder_cps_uart_telemetry_verification.md`: STM32 production TEL -> ESP32 dual-CPS end-to-end verification summary
- `assets/logs/encoder/2026-07-29_dual_encoder_cps_tel_cw_pass.txt`, `2026-07-29_dual_encoder_cps_tel_ccw_pass.txt`: independent clockwise/counter-clockwise raw TEL evidence
- `assets/logs/encoder/2026-07-30_encoder_output_shaft_calibration_and_millirpm_verification.md`: direction-by-direction 50-revolution calibration and mRPM audit summary
- `assets/logs/encoder/2026-07-30_dual_encoder_millirpm_hand_rotation_pass.txt`: dual hand-rotation CPS/mRPM raw evidence
- `assets/logs/encoder/2026-07-30_vehicle_frame_encoder_sign_verification.md`: A=right/TIM5, B=left/TIM3 and forward-positive production sign record
- `assets/logs/motor_output/2026-07-30_fault_injection_output_zero_latch_verification.md`: motor-disconnected software fault output-zero/latch DMM and operator record
- `docs/progress/2026-07-28_progress.md`: KiCad RevA functional wiring baseline progress note
- `docs/progress/2026-07-27_progress.md`: TIM5 configuration and TIM3/TIM5 dual motor-off independent hand-count validation
- `assets/logs/encoder/README.md`: encoder bench-log conditions, separately reported one-revolution results and remaining limitations
- `docs/progress/2026-07-24_progress.md`: Rev A manufacturing files, 1:1/vector validation, and vendor upload blocker
- `docs/plans/00_Project_Master_Plan_To_Final_MVP_ko.md`: refreshed V-model gate roadmap and current execution order
- `docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md`: project-wide requirement, design, test, evidence, and result traceability
- `docs/verification/06_Physical_EStop_Requirements_and_Verification_Plan_ko.md`: K1 relay motor-energy cut, auxiliary sense, latch/reset requirements and staged E-stop verification
- `01_System_Architecture/21_Physical_EStop_Architecture_ko.md`: Physical E-stop safety goal, RevA/RevB boundary, K1 relay energy path and independent sense path
- `01_System_Architecture/22_Physical_EStop_Hazard_Analysis_ko.md`: 12-hazard initial screening, foreseeable misuse, risk-reduction mapping and FMEA inputs
- `01_System_Architecture/23_Physical_EStop_FMEA_ko.md`: 23 failure modes, action priorities, three-wire re-enable and downstream rail-sense decisions
- `01_System_Architecture/24_Physical_EStop_Safety_Requirements_ko.md`: 20 shall/should requirements, acceptance criteria, TBR registry and requirement-to-test mapping
- `01_System_Architecture/25_Physical_EStop_RevB_Circuit_Architecture_ko.md`: MVP K1 high-side cut, three-wire re-enable, S0-B sense, connector/test-point and backfeed circuit baseline; dual-rail sense is post-MVP
- `01_System_Architecture/26_Physical_EStop_Component_and_Rating_Selection_ko.md`: actual S0/S2/K2/opto/F2/K1 selection, 2026-08-28 incoming-screen status, catalog/current-envelope review와 남은 integration closure gates
- `01_System_Architecture/27_Production_Open_Loop_Command_Mapper_ko.md`: P-02A normalized open-loop differential mixer, coupled saturation, HAL-independent interface and exact host vectors
- `docs/progress/2026-07-23_progress.md`: adapter plate Draft, electronics placement, and Onshape Version
- `docs/progress/2026-07-20_progress.md`: ESP32 scripted safety sequence, timeout-zero, and bridge MVP PASS
- `docs/handoff/README.md`: handoff folder index and reading order
- `docs/handoff/NEXT_SESSION_START_PROMPT.md`: prompt to paste into a new Codex session
- `docs/handoff/2026-07-28_kicad_reva_wiring_handoff.md`: historical 7/28 wiring baseline, safety boundary and then-next firmware/hardware gate
- `docs/handoff/2026-07-20_esp32_stm32_uart_bridge_closeout_handoff.md`: historical UART bridge closeout; current continuation source는 2026-08-25 progress/plan이며 2026-08-24 report 18은 hardware evidence baseline이다.

## 누적 진행 이력

각 항목은 해당 작업 시점의 사실·판정을 보존한다. 아래의 `current/pending`은 당시 상태이며, 최신 상태는 맨 위 Current Hardware Checkpoint와 현재 인수인계를 따른다.

- ROS 2 Humble, RViz2, and Gazebo classic 11 were installed and basic execution was verified on the laptop.
- ROS 2 A-to-Z learning map and practice paths were added.
- NUCLEO-F446RE CAN A-to-Z learning map and practice paths were added.
- NUCLEO-F446RE FreeRTOS A-to-Z learning map and practice paths were added.
- System architecture was updated to make MDD10A the first motor driver path.
- MDD10A logic validation replaced BTS7960 logic validation.
- BTS7960 is preserved as a superseded design alternative and comparison point, not the active wiring or firmware contract.
- English mirror architecture docs were updated to remove stale active BTS7960/RPWM/LPWM assumptions.
- Embedded learning notes were split into concept notes, STM32/ESP32 practice logs, protocol practice, and measurement/debugging records under `07_Embedded_Learning_Notes`.
- UART protocol learning note now explains frame vs field, sequence number, telemetry, CMD required fields, ACK/ERR, DISARM/DISARMED, and zero CMD keepalive behavior while armed.
- Historical PC-first tools and ESP32 use the same line-based application frames, but ADR-015 no longer treats them as simultaneous/equivalent production owners. ESP32 is the single production ingress; STM32 remains the parser, safety gate, drivetrain authority, and command-timeout owner.
- First UART MVP uses `ACK` for accepted commands and `ERR` for rejected commands or parse failures. A separate `NACK` frame is not used.
- The pre-ADR-015 timeout candidate kept `ARMED` after output zero. ADR-015 supersedes it with output/stored command zero -> `DISARMED` -> accepted `ARM` + valid `CMD`. P-03A/P-03B source/static/full-build, the 300 ms current-default target run and canonical `REQ-SAFE-004 timeout_ms=500` run03 implement and verify that transition plus a reset 300 ms first-CMD window after `ARM`. It does not implement sequence/session anti-replay; exact controlled artifact linkage, electrically captured reset timing, clean electrical cold-start and actual motor closure remain pending.
- PC telemetry dashboard mock is planned as a fake-telemetry-first tool before real serial integration.
- Historical PC-first UART MVP tooling was added under `04_PC_Serial_Control`. For that bench workflow, the PowerShell tool was the Windows-first path and the Bash tool was the Ubuntu/Linux path for `/dev/ttyACM0` or `/dev/ttyUSB0`. The tools can build frames, send frames over a serial port, run an interactive console, run a scripted MVP smoke test, monitor RX lines, and save raw/parsed logs.
- A browser-based Web Serial dashboard was added under `04_PC_Serial_Control/web_serial_dashboard`. This is not a backend WebSocket bridge; Chrome/Edge directly opens the serial port from `localhost`, keeping the first web UI simple.
- `04_PC_Serial_Control/docs/05_UART_MVP_Runbook_ko.md` is the execution guide for the historical PC-first Web dashboard, terminal tools, and evidence collection.
- `04_PC_Serial_Control/docs/06_STM32_UART_MVP_Detailed_Implementation_ko.md` is the detailed historical PC-first STM32 UART MVP build guide. Its USART2 command path is not the Final MVP production contract after ADR-015.
- The historical PC-first STM32 firmware workflow was STM32CubeMX-first: install/run standalone STM32CubeMX, select `NUCLEO-F446RE` through Board Selector, configure USART2 and NVIC, generate code under `03_Firmware/stm32_uart_mvp`, then open/import in STM32CubeIDE.
- `STM32CubeIDE Empty Project` is not the starting point for the current MVP because the project depends on CubeMX `.ioc` and generated HAL initialization code.
- The historical STM32-side UART MVP guide covers USART2, RX interrupt, ring buffer, parser, ACK/ERR/TEL responses, timeout handling, and telemetry generation. The current production protocol binding is USART1 under ADR-015.
- WebSocket dashboard and AI-assisted log diagnosis are optional extensions, not MVP scope.
- AI must not be the primary motor safety authority; STM32 deterministic safety remains authoritative.
- MDD10A board is available.
- A dated execution plan exists for 2026-06-08 to 2026-06-10 hardware work.
- PC-first STM32 UART MVP was validated on 2026-07-09 with the Web Serial dashboard, screenshots, CSV log, requirements, verification matrix, and test report.
- MDD10A unpowered inspection and XL4015 #1/#2 no-load 5 V calibration were recorded on 2026-07-10.
- STM32 project now has an ESP bridge path through USART1 `PA9 TX` / `PA10 RX`; verify the `huart1` protocol path before bridge testing.
- ESP32-S3 ESP-IDF v6.0.2 environment bring-up was completed on 2026-07-14 with `hello_world` build, flash, and monitor on `COM4`.
- Current COM map: STM32 ST-LINK VCP is `COM3`; ESP32-S3 serial port is `COM4`.
- ESP32 bring-up screenshots are under `assets/screenshots/esp32_uart_bridge`.
- ESP32 UART1 is fixed for this practice at `GPIO17 TX`, `GPIO18 RX`, `115200 8N1`.
- ESP32 GPIO17/GPIO18 loopback passed on 2026-07-14.
- ESP32 UART1 to STM32 USART1 board-to-board `PING/PONG` passed on 2026-07-14 with TX/RX crossed and common GND.
- STM32 `TEL` telemetry reached the ESP32 monitor, and the ESP32 parser classified `TEL` and `PONG` while tracking `tel_count` and `pong_count`.
- The failed pre-flash symptom was broken RX data and line overflow; running the latest STM32 USART1 firmware resolved it.
- ESP32 structured parsing of `TEL` fields (`state`, `last_seq`, `vx_mmps`, `w_mradps`, `err`) passed on 2026-07-18 with ESP-IDF build/flash and the real STM32 USART1 link.
- ESP32 structured parsing of production `left_cps/right_cps` passed on 2026-07-29 with real STM32 USART1 telemetry and independent dual-encoder clockwise/counter-clockwise hand rotation.
- ESP32 scripted `CMD before ARM -> ARM -> valid CMD -> invalid CMD -> DISARM` sequence passed on 2026-07-20.
- STM32 returned the expected `NOT_ARMED`, command `ACK`, `OUT_OF_RANGE`, and `DISARM` responses through the ESP32 bridge.
- A one-shot valid CMD produced `vx=50`, then STM32 timeout returned `vx=0`, `w=0` after about 300 ms while remaining `ARMED` until explicit `DISARM`.
- The 2026-07-20 historical ESP32-STM32 board-only UART bridge baseline is complete. On 2026-08-03, a controlled `500 ms settle -> LF -> 100 ms -> PING` preamble and the current strict-parser normal safety sequence passed again, including PING/PONG, NOT_ARMED, ARM/valid CMD, timeout-zero, OUT_OF_RANGE and final DISARMED.
- ESP32 source now contains a non-blocking response-gated startup state machine: `500 ms settle -> LF boundary sync -> per-boot DISARM/matching ACK -> next-seq PING/matching PONG -> READY`, with a 500 ms response timeout, at most three attempts per response stage and `FAILED` fail-closed state. Startup sequence is seeded with `esp_random()` on every boot; responses latch only in the matching wait state. ACK `seq/type` and PONG `seq` are parsed and matched explicitly, and scripted ARM/CMD steps are gated on `READY`.
- TX is emitted as one newline-terminated write and any TX or startup RX-flush failure enters `FAILED`. Duplicate required fields, integer overflow, trailing commas and non-exact frame prefixes are rejected. RX overflow or embedded control/CR marks the whole frame invalid and discards bytes through the next LF, preventing an overflow tail from being reparsed as a command.
- The 2026-08-03 safe-source contract passed `15/15` and ESP32-S3 build passed with binary `0x2b210`, `83%` partition free. Actual response-gated board logs then passed Gate A exact ACK/PONG/READY, Gate B DISARM-ACK/PONG loss bounded failure, stale ACK/PONG sequence rejection and controlled reset/new-startup recovery. The reset segment does not contain the preceding failure, so post-failure session linkage remains operator-labeled. A 2026-08-04 controlled run also passed matching-seq/wrong-ACK-type rejection, exact 500 ms same-seq DISARM retry and exact-response-only READY. On 2026-08-06~12 T-BRIDGE-008A passed duplicate-required-`seq`, trailing-comma, required-`seq` uint32-overflow, partial-frame-name, embedded-CR, control-byte and overlong-line rejection/recovery. On 2026-08-12 T-BRIDGE-008B also passed eight malformed/unknown STM32 command rejections, TEL 200/200 safe and final matching PING/PONG recovery. Gate C required runtime scope is closed; the strict-parser release remains `PARTIAL` only for exact artifact linkage, external cold-start marker and log-embedded physical setup provenance.
- The 2026-08-04 safe-image UART runtime behavior passed with about 11.24 s after READY and TEL 118/118 safe; the following wrong-ACK controlled run also passed and is historical evidence.
- On 2026-08-06 the wrong-ACK hook was restored to `0U`; every ESP32/STM32 test hook was `0U`. Firmware contract discovery passed `15/15`, and the user-observed STM32CubeIDE build reported `0 errors / 0 warnings`. That pre-008A historical ELF was `1,239,972 bytes` with SHA-256 `71EF2C275A5DD5CFAB34995D1CF33A76B4DC4593661842BD6E379D6DBEFACBAF`.
- The first final 2026-08-06 safe board log passed exact ACK/PONG/READY and then 11.35 s with TEL 120/120 `DISARMED/zero/error 0`, ARM/CMD 0 and parser/startup errors 0. It remains the pre-008A historical baseline.
- T-BRIDGE-008A duplicate-required-`seq` controlled runtime then passed: one malformed ACK parser rejection, no early gate opening, exactly 500 ms same-seq DISARM retry, first exact ACK count 1, matching PONG then READY, TEL 150/150 safe and ARM/CMD/failure 0. The controlled ELF SHA-256 was `9565A1405FF97BE75BC1D30F87DEBD1CE32ED05D8E16525D2205231AD74CCA61`, and the malformed ACK branch string was confirmed present before a verified flash.
- After that vector the duplicate hook and every other controlled hook were restored to `0U`. Contract discovery passed `15/15`; safe STM32 build and flash verify passed; the then-current `1,240,148-byte` ELF SHA-256 was `25885322BD28B19456498A37C14B87D039984A96F2E2EA30CC1764A36E086A2A`, with the controlled branch string absent. The post-test safe log passed exact startup without retry/parser errors, 14.42 s after READY, TEL 150/150 safe and ARM/CMD/failure 0. This remains the historical post-duplicate checkpoint.
- The trailing-comma controlled runtime then passed: one `RX malformed field list`, no early gate opening, exactly 500 ms same-seq DISARM retry, first exact ACK count 1, matching PONG then READY, TEL 150/150 safe and ARM/CMD/failure 0. Its retained controlled ELF is `1,240,348 bytes`, SHA-256 `5791C9B1E5A8F2ED942B8A8A0BDD8599C2A775EDB5D59022E60CE900C52B406E`.
- After the trailing-comma vector every controlled hook was restored to `0U`. Contract discovery passed `15/15`; restored artifacts were regenerated, the controlled string was absent from object/ELF/map/list, and safe flash verify passed. A later post-Clean full build recompiled all 31 objects, including `uart_mvp_protocol.c`, linked with `0 errors / 0 warnings` and reproduced every retained safe artifact hash. That historical `1,240,328-byte` ELF SHA-256 is `3526206C7E2043634029B15B7D41F9C80B136904FCA72FB46D8CA24F4119DEE4`. The safe log passed exact startup without warnings/retry/parser errors, 15.51 s after READY, TEL 160/160 safe and ARM/CMD/failure 0.
- The required-`seq` uint32-overflow controlled runtime then passed: one exact overflow ACK parse rejection, no early gate opening, exactly 500 ms same-seq DISARM retry, first exact ACK count 1, matching PONG then READY, post-READY TEL 140/140 safe and ARM/CMD/failure 0. Its retained controlled ELF is `1,240,520 bytes`, SHA-256 `747F32E3BDFBF0D4130E2F136145806AE88FF4F94BBC8948C7FFB554BE0A3701`.
- After the overflow vector every controlled hook was restored to `0U`. Contract discovery passed `15/15`; the restored protocol source recompiled and relinked with `0 errors / 0 warnings`, the controlled string was absent from object/ELF/map/list, and safe flash verify passed. That historical `1,240,504-byte` safe ELF SHA-256 is `244DD5D31192591AA35866D7529FF7596D3A56CE87E0596F34BFFDBB459E5F6B`; its safe log passed exact startup, post-READY TEL 145/145 safe and ARM/CMD/failure 0.
- The 2026-08-11 partial-frame-name controlled runtime passed: `AC,...` was classified UNKNOWN once, no early gate opened, the same DISARM seq retried exactly 500 ms later, and only exact ACK/PONG opened READY. Visible TEL 165/165 and post-READY TEL 159/159 were safe. The controlled ELF was `1,240,712 bytes`, SHA-256 `FDEF89BFA9420D35BDACA582CD4C7CD19D7973F804BC39D312F7B4BF64A6B818`.
- After the partial-name vector all hooks were restored to `0U`; contract `15/15`, a full STM32 build `0 errors / 0 warnings`, partial controlled literal absence, NUCLEO-F446RE flash verify and safe runtime passed. That historical safe ELF was `1,240,692 bytes`, SHA-256 `3567C9266C2D46DD920C8DAD6DE29656EBBC0BA73AB35CF1D55CC9368EABF4CA`. Safe runtime had exact startup once, retry/parser error/unknown/failure 0, visible TEL 169/169 and post-READY TEL 164/164 safe over about 16.27 s, ARM/CMD 0. UART logs did not embed the ELF hash or physical metadata; no battery, MDD10A B+/B- or actual motor power was permitted for the then-remaining Gate C vectors.
- On 2026-08-12 the remaining T-BRIDGE-008A response vectors passed. Embedded CR and control byte `0x01` were each rejected once before an exact 500 ms same-seq retry; overlong line produced one RX overflow before a 510 ms same-seq retry. All three reached READY only after exact ACK/PONG and kept ARM/CMD at zero. The first embedded-CR attempt was invalid because the STM32 one-shot hook had already been consumed; it is retained as excluded evidence.
- On 2026-08-12 T-BRIDGE-008B passed all eight scripted STM32 malformed/unknown command vectors. Each produced the expected ERR, TEL 200/200 remained DISARMED/zero, accumulated `err=8` was expected, and final `PING,seq=9009` received matching PONG followed by 106 safe TEL over about 10.5 s.
- Final source has all ESP32 and STM32 controlled hooks `0U`; contract discovery passed `15/15`. The safe STM32 ELF is `1,241,204 bytes`, SHA-256 `46A80919B8ECE0521CBFA0861D74446F51904F7D9967517DCDC63118EA73B98A`. The safe ESP32 BIN is `176,656 bytes`, SHA-256 `4321B4BF2811590167EB7DCEF58CA84ABE5C0C7EEC67656E20D0EFD787A2724D`, with controlled 008B markers absent. Final safe runtime had exact startup once, retry/test/parser error/ARM/CMD/failure 0, visible TEL 128/128 and post-READY TEL 123/123 safe over about 12.2 s. Physical no-power was operator-confirmed but not log-embedded, and the raw UART log does not embed artifact hashes.
- The STM32 CubeMX `.ioc` init ordering explicitly retains `MX_TIM5_Init` so TIM5 encoder initialization is not silently lost after regeneration.
- Fifteen firmware preflight tests passed again after the 2026-08-04 safe-source restore. The suite combines source/configuration checks with host parser vectors; it does not replace target runtime or electrical evidence. Isolated clean build PASS likewise does not prove the restored images are running on either board.
- STM32 motor-output uses `PB6/TIM4_CH1 -> PWM1`, `PC8 -> DIR1`, `PB7/TIM4_CH2 -> PWM2`, `PC9 -> DIR2` with common GND for the bench mapping.
- STM32 pin-only DMM and MDD10A powered/no-motor static LED sequence passed on 2026-07-26. An initial two-channel PWM/DIR swap was diagnosed from the LED pattern, corrected, and the full sequence was repeated successfully.
- The 2026-07-26 MDD10A power check measured battery 12.36 V and driver input 12.35 V with the motor disconnected and no abnormal heat, smell, noise, or fuse behavior.
- The temporary 10% raw output test was disabled again with `MOTOR_OUTPUT_PIN_TEST_ENABLED 0U`; all MDD10A output LEDs remained off after rebuild/flash.
- Motor-output direction logic now uses `PWM zero -> 1 ms PWM-zero settle -> DIR write -> 1 ms post-DIR settle -> PWM restore`. The 2026-07-29 powered/no-motor 6-step MDD10A LED regression passed. A temporary default-off 10% UART hook also produced active M1A/M2A indication and both command timeout and a separate active `DISARM` made the output LEDs all-off. The hook was restored to `0U`, both boards were rebuilt/flashed and the default script remained all-off.
- On 2026-07-30 a temporary dual-channel 10% button hook injected `Error_Handler()` after M1A/M2A became active. All motor LEDs turned off, PB6/PB7/PC8/PC9 measured 0 V to STM32 GND, and further B1 input could not reactivate output before reset. Both button-test macros were restored to `0U` and B1 no-output regression passed.
- On 2026-08-03 the motor-disconnected B1 six-step logic-analyzer capture measured both PWM channels at `49.75 us = 20.1005 kHz`, high time `5.00 us` and duty about `10.05%`. Direction-change PWM-zero intervals were channel 1 pre/post `1.994/2.03875 ms` and channel 2 pre/post `1.54725/about 2.040 ms`, so the waveform/direction timing sub-gate is `PASS`.
- On 2026-08-04 the 4 MHz raw capture measured active DISARM final LF stop-bit end to both PWM last-active falling edges at `23.50 us`; PWM stopped `62.75 us` before ACK and did not restart for the remaining about 2.712088 s. This is an MCU-pin first baseline only.
- On 2026-08-12 the 300 ms command-timeout capture produced a UART-calibrated frame-end-to-last-PWM-edge value of about `299.690 ms`, followed by about `8.939 s` without reactivation. This is a scoped baseline that explicitly allows the 1 ms `HAL_GetTick()` phase and analyzer-clock tolerance.
- The 2026-08-12 software-fault capture proved expected-next-pulse suppression and about `2.052 s` no-reactivation latch. The last PWM fall was `5.25 us` before the PA5 marker because injection occurred during PWM LOW, so that value is not reported as fault latency.
- The first external-reset capture without pull-downs failed: all four motor control signals appeared HIGH for about `159 ms` during NRST LOW. After adding an external `10 kΩ` pull-down from each `PC8/PB6/PC9/PB7` signal to GND, a 5 s/20 M-sample retest observed zero transitions and zero HIGH samples on all four signals.
- Motor-output verification is `PASS — motor-disconnected MCU-pin scope`; permanent pull-down and powered/no-motor regression also passed. MDD10A power-stage timing, Physical E-stop and actual motor stop remain unverified, so the overall drivetrain release is still `PARTIAL`.
- After the motor-output safety tests all controlled hooks were restored to `0U`; contract discovery passed `15/15`. The safe STM32 ELF was `1,241,208 bytes`, SHA-256 `3B80E7A6A465545A0324AA7CD83503C95E387DE203374548BCA368FDC7DA831B`; the safe ESP32 BIN was `176,656 bytes`, SHA-256 `8F46810367A370A080781A09E52B04F3DF348CF9F3430ABA536686DFFEF033C3`. Final runtime had exact DISARM ACK/PING/PONG/READY and post-READY TEL 155/155 safe over 15.4 s. Raw flash-console and embedded artifact identity remain missing provenance.
- Two available encoder motors are WHEELTEC `MG540P30_12V`. The corrected 2026-09-26 mapping is MG540-A = vehicle left/JENC_1/TIM3/M1 and MG540-B = vehicle right/JENC_2/TIM5/M2. A is connected to M1; B motor-power wiring to M2 is planned. Hand-rotation channel/sign checks passed; powered forward polarity remains unverified. Earlier A=right/B=left records are historical.
- With the encoder PCB/magnet face toward the viewer and connector at the top, the six connector pads are left-to-right: motor+, encoder GND, encoder B, encoder A, encoder 5 V, motor-.
- XL4015 #2 encoder rail measured 5.06 V before MG540-A and 5.03 V connected; MG540-B connected rail also measured 5.03 V.
- MG540-A raw encoder A/B can idle near 0 V or 5 V depending on shaft position; raw encoder outputs must not be connected directly to STM32.
- The final motor-off input conditioning is per channel: encoder A/B -> 1 kΩ series -> STM32 input node, with 15 kΩ from that MCU-side node to common GND. STM32 GND, encoder GND and XL4015 OUT- are common.
- With PB4/PB5 disconnected, conditioned HIGH measured 3.06 V on MG540-A A/B and 3.06~3.07 V on MG540-B A/B.
- Loaded measurements are consistent with an approximately 10.3~10.5 kΩ internal 5 V pull-up, but do not prove the exact open-collector/open-drain topology.
- `PB4/PB5 TIM3` encoder mode passed the motor-off hand-rotation test with both motors connected sequentially. Output-shaft-end view raw signs were CW positive and CCW negative.
- Separately reported one-output-shaft-turn results were MG540-A `+1560 / -1560~-1570` and MG540-B `+1562 / -1560`; use `1560 counts/output rev` only as a provisional scale.
- Exact 360-degree hand rotation was not mechanically indexed. Manual start/end alignment and gearbox backlash limit single-revolution accuracy; final calibration requires a marked reference and a repeated multi-revolution average.
- On 2026-07-30, the marked output shaft was hand-rotated 50 revolutions per direction. Operator-reported absolute totals were MG540-A `77,998 / 78,001` and MG540-B `78,000 / 78,000`, yielding `1559.96~1560.02 counts/output rev`. This supersedes the provisional-scale gap and fixes the current firmware constant at `1560 counts/output rev`.
- The 2026-07-26 preserved raw log contains only a partial bidirectional capture assigned to MG540-A, not the full-turn results or MG540-B trace.
- On 2026-07-27, both encoders were connected concurrently to `PB4/PB5 TIM3` and `PA0/PA1 TIM5`. The dual raw log shows ENC5 `0 -> +1557 -> -6` while ENC3 stayed `0`, then ENC3 `0 -> +1561 -> +7` while ENC5 stayed `-6`. Motor ID to ENC3/ENC5 mapping was not recorded, so keep timer names until physical left/right assignment.
- TIM3/TIM5 dual motor-off independent count/sign is `PASS`.
- On 2026-07-29, `encoder_speed` implemented TIM3 16-bit and TIM5 32-bit modular delta, int64 accumulated count and nominal 100 ms counts/s. Synthetic forward/reverse wrap cases, stationary logging and dual hand-rotation logging passed.
- A later 2026-07-29 operator-identified end-to-end retest established MG540-A -> TIM5 -> `right_cps` and MG540-B -> TIM3 -> `left_cps`; both were clockwise positive and counter-clockwise negative in output-shaft-end view. These are logical telemetry fields, not final vehicle-side assignments.
- On 2026-07-30, signed CPS-to-mRPM conversion, invalid-input/range checks and boot self-test were added. `ENC_SELF_TEST,wrap=PASS,millirpm=PASS` and a 305-row dual hand-rotation log passed with 0/610 formula mismatch, direction mismatch 0 and stop-to-zero.
- On 2026-07-30 the encoder-side installed mapping was confirmed as A=right/TIM5 and B=left/TIM3. Right/A clockwise and left/B counter-clockwise are physical forward, so production TIM3/left CPS is inverted while TIM5/right keeps its raw sign. Operator manual forward-sign regression passed; powered actuator channel mapping did not form part of this test.
- USART2 remains a parallel bench logger and carries raw-sign mRPM diagnostics. CPS is fed into production UART `TEL` and parsed by ESP32; the production contract remains forward-positive `left_cps/right_cps`. Powered-motor noise, exact LOW, A/B phase timing, external-tachometer RPM accuracy and wheel-speed scale remain unverified.
- On 2026-07-28, a KiCad 10.0 `RevA DRAFT` functional wiring schematic captured the battery/fuse/switch distribution, MDD10A power/logic/output, dual encoder 1 kΩ + 15 kΩ conditioning, XL4015 #2 encoder rail and STM32–ESP32 UART.
- On 2026-08-16, RevB R9~R12 permanent pull-downs and the STM32-MDD10A 5-Net interface passed resistance/continuity, 5 s power-up, NRST-held/cycle all-LOW and powered/no-motor regression.
- On 2026-08-16, XL4015 #1 was approved for STM32/ESP32 buck-only logic power. Board-connected values were 5.00~5.01 V with NUCLEO 3.30 V and ESP32 3.27 V; supply-off values were all 0 V.
- On 2026-08-18, WHEELTEC support confirmed rated 1.44 A, stall 9 A and PWM 5~20 kHz for `MG540P30_12V`. Because the nominal 20 kHz baseline remeasured about 20.054 kHz, TIM4 period was changed to `4420` for nominal 19 kHz with upper-limit margin.
- On 2026-08-18, final perfboard MDD10A-input active 6-step passed. CH1/CH2 measured `19.049/19.058 kHz`, about 10% duty, pre/post-DIR zero about 2 ms, inactive channels LOW and planned MDD10A LED order. After restore all controlled hooks were `0U`, contract `15/15`, user-observed build/flash/run passed and final 5 s D0~D3 capture had zero HIGH samples/transitions.
- On 2026-08-24, current host/static discovery passed `test_firmware_contract.py` 18 tests and `test_uart_frame_contract.py` 2 tests (`20/20`). Both controlled ESP32 hooks are `0U`. This is source/host evidence, while the separate direct-PC7 board run is target runtime evidence.
- On 2026-08-26, ADR-015 was accepted and the Korean/English pin, ESP32-role, UART, block-map, FreeRTOS, state-machine and fault documents plus historical PC-first/protocol learning guides were synchronized. Target timeout-only states and direct PC/ESP32 dual-ingress wording were removed or retained only as explicit superseded history. Source inspection found only `uart_mvp_init(&huart1)`, no USART2 `HAL_UART_Receive*`, and three USART2 logger TX call sites; host/static discovery re-passed the then-current `20/20`. This closes P-01 ownership/documentation. P-02A fixed the open-loop mapper design/vectors, P-02B reached the dated `23/23 PASS` checkpoint, P-02C-1 signed adapter reached `24/24`, and P-02C-2 production caller integration reached `25/25`. P-03A/P-03B timeout recovery then reached the historical `26/26` checkpoint, passed a 32-object forced ARM build and, on 2026-08-28, passed both the 300 ms scoped target UART/PWM recovery with its safe restore and the canonical 500 ms `REQ-SAFE-004` same-run UART/PWM acceptance. Run04 closed the post-run03 safe source/static/build/flash/UART/all-LOW restore. P-04A subsequently connected the left/right software-applied TEL fields and reached the historical `27/27` checkpoint.
- On 2026-08-29, P-04B added STM32 TEL `reason/command_age_ms` and the matching ESP32 required strict parser/log path; canonical host/static discovery reached the now-historical `28/28 PASS` checkpoint. Controlled run02 verified the no-CMD sentinel, successful-CMD-only age reset, 500 ms `CMD_TIMEOUT`, ARM-only timeout and fresh-CMD recovery. Independent direct-PC7 run03 verified `ESTOP_ACTIVE`; run04 verified `ESTOP_ACTIVE -> ESTOP_LATCHED`, with software-cached PWM `0/0` throughout FAULT. The authoritative report is `docs/verification/23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md`, with raw logs under `assets/logs/esp32_uart_bridge/2026-08-29_p04b_*.txt`. The pre-reset-harness all-hooks-`0U` isolated build run `20260829043337-25400-bc21` passed STM32 `0 errors / 0 warnings` and ESP32-S3 image generation, with hashes recorded in `assets/logs/firmware_build/2026-08-29_p04b_hook0_isolated_build_pass.md`; those images were not reflashed or checked in a no-command board runtime.
- Later on 2026-08-29, the default-off `BRIDGE_P04B_ESTOP_RESET_TEST_ENABLED=0U` closeout harness added one firmware contract, raising current canonical discovery to `25 + 2 + 2 = 29/29 PASS`; current ESP32 isolated build also passed. The harness has not been enabled/flashed/run on the boards, so active reset reject, released reset success and final all-hooks-`0U` target reflash/no-command safe runtime remain `OPEN`, and P-04B remains `PARTIAL`. Optional `PC -> ESP32` forwarding and battery remain pending.
- The motor-disconnected direct-PC7 run passed active-HIGH/open-fault behavior: open/HIGH entered and retained `FAULT`, ARM/CMD and active reset were rejected, DISARM did not clear the latch, restoring LOW did not clear it, and an explicit `ESTOP_RESET` returned the system to `DISARMED` with zero telemetry. This does not test VO617A-3, S0, K1 rail interruption, active-output assertion timing or an actual motor.
- Incoming K2 `TX2-12V` samples measured `1.025 kΩ` and `1.035 kΩ` against the official `1.028 kΩ ±10%` coil value. De-energized `3-4`/`10-9` NC continuity, `4-5`/`9-8` NO-open state and coil-to-contact low-voltage gross-short screen passed on both samples. Powered pickup/dropout waits for the clamp and controlled supply path.
- The received F1 holder/fuse passed unpowered visual and continuity screening: Littelfuse holder, `GXL 12AWG SCL -LF-` leads, fuse markings `LITTELFUSE/257/32V/10`, open holder without fuse, fuse continuity and stable installed continuity. Loaded milliohm/voltage-drop/thermal and interruption behavior remain unverified. The selected S0-B resistors measured `670.1 Ω` and `9.97 kΩ`.
- On 2026-08-28 K1 exact-part matching, `89.5 ohm` coil, de-energized-NO and coil-contact gross-short screens passed; S0 two-channel NC/latch states, S2 `3–4` momentary-NO action, VO617A-3 diode/input-output gross-short, P6KE16CA x3 identity/gross-short and F2 operator-reported continuity/movement passed. These are unpowered low-voltage screens, not insulation-withstand, powered integration or rail-off evidence. The 6P kit was unassembled at that checkpoint; the 18 AWG first article/full harness, pair mapping and retention subsequently passed as operator-reported evidence in report 24.
- A `VH-30J` interchangeable-die crimper set with seller-listed `WX-35WF (10~35 mm2)`, `WX-03B (0.5~6 mm2)`, `WS-25WF (2x0.5~2x6 mm2)` and `WS-692 (1.5~6 mm2)` dies arrived and was used for the operator-reported 18 AWG first article/6P assembly. Exact tool/die identity documentation and manufacturer-qualified crimp/termination approval remain open; printed wire-range coverage and hand-pull/continuity checks do not establish that approval. K1 main leads are as-built 14 AWG, with the terminal/wire-range deviation still open.
- The dated ERC report records 0 errors and 0 warnings under its listed ignored-check policy. This does not verify physical wiring, current capacity, noise, footprints, perfboard layout or manufacturing readiness.
- A roughly 174 x 209 mm adapter plate Draft was created from the tracked-chassis hole-pattern drawing on 2026-07-23.
- A 150 x 100 mm, 55 x 37 universal PCB carries the NUCLEO-F446RE, ESP32-S3, and GY-BNO085 in the Draft assembly.
- XL4015 x2 and MDD10A are placed in the upper power area; ESP32 stays horizontal for USB access and the IMU stays near the vehicle center.
- The CAD checkpoint is preserved under the displayed Onshape Version name `dapter-layout_draft01_2026-07-23`; the intended name starts with `adapter-`.
- Rev A 2D manufacturing baseline is 174 x 208.93379 mm. Direct DXF audit found 21 x diameter 3.3 mm and 8 x diameter 2.2 mm small holes; the first fabrication candidate was acrylic 3T.
- The A4 1:1 print was physically compared with the chassis and recorded as `USER-CONFIRMED PASS`.
- The final Multimaker PDF passed a one-page, 39-vector-path, zero-raster, zero-text and source-scale comparison.
- The 2026-07 RevA Multimaker attempt was not submitted because its WordPress server could not create or write `wp-content/uploads/2026/07`; this is historical and does not describe the later PC plate order.
- A later PC plate order was recorded as placed on 2026-08-18, and the user reported the fabricated custom PC plate received on 2026-08-26. The repository still needs the actual order artifact or physical measurements/photos to link that plate to the RevB DWG/DXF and close fit evidence.
- The original chassis input file is preserved at `08_Mechanical_Design/source/chassis/R3_High_Config_Version_Tracked_Vehicle_Hole_Pattern_Drawing.dwg`; verify its SHA-256 against the source README before a Rev B rebase.
- Red reference-instance badges remain in the 3D Assembly Draft, but they are outside the user-approved Rev A 2D order scope; fabricated-plate fit remains `NOT TESTED`.

## Open Decisions

Ask the user or verify from hardware only for these:

- Vehicle left/right assignment for MDD10A channel 1/2
- MCU-230 CAN module terminal order, RS wiring, termination and mounting dimensions (SN65HVD230 model identified)
- CANable V2.0 Pro actual manufacturer/PCB revision, firmware/USB mode, isolation, terminal order and termination (user-reported product name/ownership confirmed 2026-10-22)
- Battery voltage divider resistor values
- External-tachometer RPM accuracy and wheel-speed scale; the current firmware output-shaft count constant is 1560
- Final F1 release after loaded start-waveform, voltage-drop/thermal and protection-coordination evidence; 10 A ATOF remains the prototype candidate
- BNO085 power, mode/pull-ups and powered I2C integration; signal socket/debug wiring passed unpowered checks on 2026-09-19
- Physical connector, footprint, perfboard and harness release; 6P cavity mapping, 18 AWG first article, terminal retention and integrated wire-break/independence passed in the operator-reported scope, while permanent labels, seal/IP qualification and corrected digital as-built verification remain open
- K1 full electrical release and remaining Physical E-stop integration; assembly and nominal control-only pickup/dropout passed, while 14 AWG termination compatibility, direct downstream rail, load/thermal and timing remain open
- Post-MVP disposition/mitigation for `FM-ESTOP-014`: `T-ESTOP-005B` covers S2 stuck closed and 6P S2-pair short; until closed, document the residual risk and make no single-fault-tolerant/industrial-safety claim
- Optional `PC -> ESP32` forwarding transport/arbitration, if that feature is implemented
- UART maximum application frame length and ring buffer size
- Whether checksum/CRC stays deferred until Wi-Fi forwarding
- Acrylic color and cast/extruded material choice
- Vendor kerf compensation, minimum hole capability, and manufacturing tolerance
- Mounting screw, nut, washer, and insulating-spacer specifications
- CAD coordinate origin for the manufacturing drawing

## 2026-09-29 당시 다음 작업 — 이력

1. [휴식 후 계획](docs/plans/2026-09-29_Next_Session_M1_Direction_and_Bench_Closeout_ko.md)을 따른다. 현재 ESP는 M2 역방향 시험 이미지다.
2. 재개 전원 상태와 부팅~READY 로그의err 기준·증가 여부를 확인한 뒤 A/M1 양수 명령의 실제 차량 전진 방향을 관찰한다.
3. 완료한 B 양방향과 엔코더 기본 검사를 반복하지 않는다. 전체T005A PARTIAL과 부하·주행 미완료를 유지한다.

## 2026-09-26 당시 다음 작업 — 이력

1. 현재 좌우 기준은 report 29와 현재 인수인계를 따른다. A의 M1/JENC_1 연결과 수동 부호 확인을 반복하지 않는다.
2. 수동 시작·M1만 저듀티·1회 자동 종료하는 시험 코드를 사용자 입력 방식으로 준비한다.
3. 부호 수식, 타이머 설정, 1560 counts/rev는 유지한다. 전동 구동의 DIR/실제 전진 관계는 다음 시험에서 확인한다.
4. T005A 잔여 판정과 실제 모터 시험의 완료 범위를 구분한다. 다른 세션 결과는 마감 때 일괄 문서화한다.

## 2026-09-23 당시 다음 작업 — 이력

1. [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md), 최신 progress와 report 28의 필요한 절만 읽는다.
2. 실제 엔코더 케이블 준비·핀 방향과 무전원 상태를 확인한다. 새 조정부에 연결 후 LOW/HIGH를 검증하고 수동 회전·양방향·정지·채널 독립성을 확인한다.
3. 완료한 저항 8곳·전원 연결 6곳·두 +5.05V 검사는 변경·실패 없이 반복하지 않는다. 기존 CPS0 로그는 부팅 첫 4.2초를 포함하지 않는다.
4. 두 모터를 분리한 채 report 27의 T005A 수용 기준과 release 미결 항목을 정리한다. 실제 모터 구동은 선행 Gate를 충족한 뒤 진행한다.
5. 사용자 펌웨어 입력·빌드·플래시 원칙, USB/buck 전원 전환 절차를 유지한다. IMU/CAN과 post-MVP rail 진단은 별도 단계다.

## 이전 재개 계획 — 2026-09-08 기준 이력

아래 목록은 당시의 판단 근거와 보존할 증거를 남긴 것이다. T004 재실행·이미 완료한 배선 수정 지시로 사용하지 않는다. 후속 완료 상태는 위 다음 작업과 reports 26~28을 따른다.

1. Start every new session with `git status --short -- Projects/Tracked_Mobile_Robot`.
2. Read `docs/handoff/2026-09-07_session_recovery_handoff.md`, `docs/progress/2026-09-08_progress.md` and report 25 first. For the next bench step use the updated 2026-09-05 remaining-gates runbook. Report 24 and older progress remain historical inputs.
3. Preserve the fixed power policy: dual USB uses UART TX/RX/GND only; buck-only uses XL4015 #1 with all USB removed; never combine USB and buck. Keep actual motor power disconnected until the E-stop gate passes.
4. Preserve the all-hooks-`0U` current source, TIM4 period `4420`, current host/static `29/29`, the default-off P-04B reset-harness source/static and current ESP32 isolated build PASS, P-04A hook-0 50-TEL safe UART run, P-04B controlled reason/age and direct-PC7 active/latch subset, final perfboard 5 s all-LOW, P-03 historical safe-restore 10 s all-LOW, canonical 500 ms run03 and post-run03 safe run04 UART/D0~D3 evidence. The earlier pre-harness isolated STM32/ESP32 build and UART-safe artifact hashes plus `15/15`, `20/20`, `23/23`, `24/24`, `25/25`, `26/26`, `27/27`, `28/28` checkpoints remain historical. Harness-enabled board flash/runtime and the final all-hooks-`0U` target reflash/no-command safe runtime are still open; host/static/build PASS does not replace board or electrical evidence.
5. Treat T-BRIDGE-008A/008B required runtime scope as complete and preserve report 15 plus all 2026-08-12 raw logs; do not repeat these controlled vectors unless firmware behavior changes.
6. Preserve Gate A/B, T-BRIDGE-007/008, active DISARM 23.50 us and report 16 timeout/fault/reset raw evidence; do not repeat unless firmware or wiring changes.
7. Preserve the completed RevB-WIP four-`10 kΩ` schematic/ERC/PDF, `55 x 37` layout/1:1 comparison, permanent wiring continuity, power-up/NRST all-LOW and powered/no-motor regression evidence.
8. Preserve A=right/TIM5, B=left/TIM3, forward-positive CPS, `1560 counts/output rev`; treat 20.1005 kHz as historical and final 19.049/19.058 kHz perfboard captures as the current PWM baseline.
9. `P-01` is complete through Accepted ADR-015. `P-02A~P-02C-2`, the 300 ms-scoped `P-03` target runtime and canonical 500 ms `REQ-SAFE-004` target acceptance are complete in their stated motor/LiPo-disconnected scope. Preserve reports 20/21 and their evidence.
10. Preserve run04 as the P-03/REQ-SAFE-004 safe board baseline, report 22 as the P-04A applied-output/hook-0 UART baseline, and report 23 plus the hook-0 isolated build summary as the P-04B reason/age, direct-PC7 active/latch and build subset. Finish P-04B with active reset rejection, released reset success, then all-hooks-`0U` target reflash/no-command safe runtime. Only then continue battery sensing/low-voltage behavior (`P-05`) and wheel-distance/odometry (`P-06`). Plate identification/dry fit remains a separate home `H-01` checkpoint.
11. Complete received-plate identification, fit and mechanical/harness preflight (`P-07`) without assuming the plate matches the RevB source, reconcile received F1 `257` versus ordered `287` identity and S1 DC basis (`P-08`), and prepare incoming/test capture sheets (`P-09`).
12. Preserve report 24's completed RevC local unpowered checks, 18 AWG 6P mapping/retention, K1 assembly and the 12.24 V motor-disconnected control-only latch/dropout/no-auto-restart subset. Do not reuse the frozen RevC FINAL/PDF as the K2 as-built pin source; create a new corrected revision that uses the TX2 bottom-view convention correctly and records board JESTOP.1 as unused.
13. Preserve the completed wire-open independence, XL4015 #1/#2 and conditioned `ESTOP_SENSE` voltage-function results in report 25. Next execute `T-ESTOP-004` with the user-authored learning workflow, then the remaining motor-disconnected direct-rail cases of `T-ESTOP-005A`. Keep direct-PC7 and K2/K1 control-only results as bounded subsets. Do not apply actual motor energy before all five MVP gates pass.
14. Only after `T-ESTOP-001~004 + T-ESTOP-005A` pass, run lifted/no-load actual motor at 5~10%, record current/heat/smell/noise/powered encoder noise, then execute `T-ESTOP-007` actual-stop/no-auto-motion evidence.
15. Continue with dual drivetrain mapping, low-speed ground motion, low-voltage behavior, 1 m odometry and final documentation/evidence audit.
16. Keep `FM-ESTOP-014`/`T-ESTOP-005B`, PA4/PB0 dual-rail plausibility, discrepancy fault injection and precision rail transient `T-ESTOP-006` as explicit post-MVP V-cycles.
17. Preserve the KiCad `RevA DRAFT` history, `RevB-WIP` verified/TBD boundary and frozen RevC VeroRoute checkpoint as history. The physical RevC board and control-only subset advanced, but the K2 pin-view correction means a new verified as-built digital revision is required; do not call the board electrically released until the conditioned sense, firmware, direct-rail, load/thermal and motor gates pass.
