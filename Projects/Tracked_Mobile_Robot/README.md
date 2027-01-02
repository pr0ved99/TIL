# Tracked Mobile Robot

**1/3 마감 · [ROOM-02 센서 통합과 수리 후 전진](docs/verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)**　카펫에서 수동 전진 2초 후 정지·반납을 확인했다. 실제 정지 거리와 Nav2 목표 도착은 미검증이다. [다음 작업](docs/handoff/NEXT_SESSION_START_PROMPT.md)은 저장한 무선 기록으로 PC 조작기의 시작·정지 조건을 대조하는 일이다.

**1/2 마감 · [수동 주행과 Nav2 검증](docs/verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)**　카펫에서 네 방향과 D 해제 후 정지·반납을 확인했다. 이후 ROS 2 지면의 시험 거리 제한을 해제하자 [Gazebo 60 cm 목표](assets/logs/sensor_design/2027-01-02_nav2_travel/compare.html)에 두 번 도착했다. STM32 Run 후 [USB 단독 기동](assets/logs/sensor_design/2027-01-02_dv1_ground_usb/README.md)에서 준비 잠금과 정지를 확인했다. 변경 후 실물 주행은 남아 있다.

**1/2 · [ROS 2 통합 수동 조작기](05_ROS2_Integration/bench/nav2_first_goal/ros2_manual.md)**　노트북에서 네 방향을 미리 볼 수 있다. 송신은 기본으로 꺼져 있다. [12차 카펫 우회전](assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_12/README.md), [13차 좌회전](assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_13/README.md), [14차 전진](assets/logs/sensor_design/2027-01-02_common_drive/ros2_forward_14/README.md), [15차 후진](assets/logs/sensor_design/2027-01-02_common_drive/ros2_reverse_15/README.md)에서 각각 2초 출력 후 정지와 제어권 반납을 확인했다. 전진과 후진 모두 마지막 1초 평균 속력이 양쪽에서 500 CPS를 넘었다.

**1/2 · [ROS 2 우회전 11차](assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_11/README.md)**　2초 구동 후 PC에서 정지와 제어권 반납을 확인했다. 속도 요청 37건 모두 승인됐다. [진행 기록](docs/progress/2027-01-02_progress.md)

**1/1 · [진행 기록](docs/progress/2027-01-01_progress.md)**　시험 코드 분리와 이름 변경 후 [두 보드 설치와 USB 준비 잠금](assets/logs/sensor_design/2027-01-01_drive_refactor/README.md)을 확인했다. [1/1 우회전 10차](assets/logs/sensor_design/2027-01-01_drive_refactor/ros2_turn_10/README.md)에서 2초 구동과 정지는 확인했고 PC 반납 회신은 받지 못했다. [Gazebo에서 비교한 30 mm](assets/logs/sensor_design/2026-12-31_drive_goal30/README.md)는 다음 PC 검토용 후보다.

**주행 펌웨어 복습**　[현재 PI 계산 한 줄씩 읽기](03_Firmware/tests/common_drive/drive_pi_walkthrough.md) · [바뀐 파일과 함수 이름](03_Firmware/TRK183_Drive_Names_ko.md)

## 12/31 · 범용 주행 4단계에서 시간 종료·수동 취소·제어 연결 유실 확인

[검증 71](docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md) · [범용 주행 4단계](05_ROS2_Integration/bench/nav2_first_goal/common_drive.md) · [다음 작업](docs/handoff/NEXT_SESSION_START_PROMPT.md)

두 보드의 TRK183 설치판에서 브라우저와 ROS 2가 DV1을 통해 같은 PI 제어기를 쓴다. 브라우저 주행 직후 **ROS 2 속도 0 인계와 반납**을 확인했다. [ROS 2 단독 5차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)에서도 2초 출력·정지와 PC의 정상 반납 회신 수신을 확인했다.

[4차 기록](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)에서 마지막 속도 요청 거절 뒤 PC가 수신을 끝냈다. [PC 수정판](05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)은 재전송 없이 정지 확인을 기다린다. 5차에서는 마지막 요청도 승인됐다. [6차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_06/README.md)는 302 ms 뒤 왼쪽 속도 0으로 정지했고 재출발이 없었다. 정상 취소 회신은 없었다. 이후 PC 취소 송신을 수정했다. [7차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_07/README.md)는 버튼을 놓기 전에 왼쪽 속도가 0이 되어 300 ms에 멈췄다.

[단독 8차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_08/README.md)는 최대 5초 설정에서 1.830초 출력 뒤 버튼 해제로 종료했다. 사용자가 실제 정지와 재출발 없음을 확인했고 PC도 **LINK_OK·STOPPED·RELEASE**를 받았다.

[단독 9차](assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)에서는 주행 중 ROS 2 제어 소켓을 닫았다. STM32는 총 312 ms 출력 뒤 정지했고 이후 2,198건 모두 PWM 0이었다. 이 범위에서 4단계를 마쳤다.

[주행 17건 분석](assets/logs/sensor_design/2026-12-31_drive_odometry/README.md) · [회전각과 표본 시각 그래프](assets/logs/sensor_design/2026-12-31_drive_odometry/compare.html)　모든 회차에서 USB와 무선의 좌우 엔코더 순변화가 일치했다. 단독 4차 무선 이력에서 자이로 4개가 빠졌다.

[EKF 시각 비교](assets/logs/sensor_design/2026-12-31_drive_ekf/README.md) · [회차별 추정 궤적](assets/logs/sensor_design/2026-12-31_drive_ekf/compare.html)　같은 USB 자료에 두 시각 기준을 적용한 최종 위치 차이는 최대 0.010 mm였다. 2초 우회전 때 중심 변위는 영상 약 13.12 mm, EKF 약 0.18 mm다. [기준점 재측정](assets/logs/sensor_design/2026-12-31_drive_reference/README.md) 후에도 영상 변위는 13.05 mm였다. [거리 비교](assets/logs/sensor_design/2026-12-31_drive_reference/compare.html) 실물 Nav2 목표 주행은 보류한다.

[ROOM-02 위치 추정 재생](assets/logs/sensor_design/2026-12-31_drive_room/README.md) · [지도와 스캔 비교](assets/logs/sensor_design/2026-12-31_drive_room/compare.html)　지도 제작에 쓰지 않은 12월 14일 기록 세 건을 평가했다. 19회차에서 AMCL 보정을 적용하자 지도 점유 칸에서 10 cm 안에 든 LiDAR 점의 비율이 86.59%에서 91.55%로 높아졌다. 가장 낮은 16개 스캔은 44.09%였다. [첫 목표 경로 대조](assets/logs/sensor_design/2026-12-31_drive_route/README.md)에서 이 구간은 가상 경로와 최소 1.92 m 떨어져 있었다. [지도에서 목표 접근 방향 비교](assets/logs/sensor_design/2026-12-31_drive_route/compare.html)

[60 cm 목표 주행](assets/logs/sensor_design/2026-12-31_drive_goal60/README.md) · [회차별 비교](assets/logs/sensor_design/2026-12-31_drive_goal60/compare.html)　기존 가상 경로의 60 cm 지점을 새 목표로 지정했다. Nav2가 세 번 모두 도착을 보고했다. 세 번 중 두 번은 Gazebo 차체 중심이 50 mm 안에 멈췄고 2차는 50.096 mm였다. 실물 Nav2 주행은 보류한다.

[Nav2 위치 허용 반경 50·30 mm 비교](assets/logs/sensor_design/2026-12-31_drive_goal30/README.md) · [거리와 감속 그래프](assets/logs/sensor_design/2026-12-31_drive_goal30/compare.html)　같은 60 cm 목표에서 최종 차체 오차 중앙값이 49.17 → 25.21 mm로 줄었다. 30 mm 설정으로 세 번 모두 목표에서 50 mm 안에 멈췄고 도착 시간 중앙값은 0.508초 늘었다. 실물에는 적용하지 않았다.

## 12/30 · 범용 주행 인터페이스 2단계

[실물 주행과 PC 검사](docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md) · [4단계 계획](05_ROS2_Integration/bench/nav2_first_goal/common_drive.md) · [다음 작업](docs/handoff/NEXT_SESSION_START_PROMPT.md)

**12/30 초기 설치판** [브라우저](03_Firmware/tests/track_183/README.md)에서 좌우 PI 설정을 바꾸고 STM32가 출력을 끈 사유와 실제 정지 확인을 구분한다. 카펫에서 양쪽 9%로 2초 직진했을 때 영상 이동량은 약 42.7 mm, 엔코더 환산값은 42.74 mm였다.

**당시 개발 중이던 DV1**은 브라우저와 ROS 2에서 같은 PI 제어기를 쓰기 위한 통신 형식이다. PC에서 좌우 목표 337쌍과 송신 4종을 확인했다. 이후 수신 검사와 두 보드 연결을 마쳤다.

[이전 카펫 16회와 목표 확장](docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)

## 12/28 · ADC 진단 마감과 주행 제어 재개점

**ADC 진단 당시에는 구동을 차단한 센서 전용 구성을 사용했다.** [C-78 실측](assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/README.md)에서 정지 중 ADC 1,400개를 복원했다. [C-88](assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/README.md)은 PC에서 4,200개를 대조했다. 기본값은 꺼져 있고 보드에는 설치하지 않았다.

[검증 68 · 계측값의 적용 범위](docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md) · [12/28 기록](docs/progress/2026-12-28_progress.md) · [재개점](docs/handoff/NEXT_SESSION_START_PROMPT.md) · [간트](docs/plans/2026-11-27_TMR_Project_Gantt_ko.md)

주행 제어로 돌아가면 [기존 지면 우회전 7건](assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)에서 양쪽 출발이 확인되지 않은 경우와 출발 뒤 회전이 멎은 경우를 나눠 본다. 아래 날짜별 설치 상태와 시험 조건은 각 회차 기준이다.

## 12/27 · 공중에서 좌우 한쪽씩 전진과 정지 확인

C-67 설치 후 C-68 오른쪽과 C-69 왼쪽을 공중에서 따로 시험했다. 두 번 모두 선택한 쪽만 9%로 전진했고 정지 확인과 사용자 관찰이 일치했다. [오른쪽 원본과 재생](assets/logs/pcb_design/2026-12-22_first_board/air_right_c68/README.md) · [왼쪽 JSON](assets/logs/pcb_design/2026-12-22_first_board/air_left_c69/README.md) · [검증 67](docs/verification/67_RevA3_C69_2026-12-27_ko.md)

MDD10A B+선은 와고에 체결돼 있다. C-60에서 엔코더 플러그를 교환한 뒤 왼쪽은 M1·J3·TIM3, 오른쪽은 M2·J4·TIM5로 확인했다. 간헐적 미기동의 원인, 양쪽 동시 구동·후진과 지면 제동은 미확인이다. 과전류·과열 자동 차단은 없다.

[다음 작업](docs/handoff/NEXT_SESSION_START_PROMPT.md) · [간트 차트](docs/plans/2026-11-27_TMR_Project_Gantt_ko.md) · [12/26 검증](docs/progress/2026-12-26_progress.md) · [12/27 검증](docs/progress/2026-12-27_progress.md)

## 12/23 · RevA.3 1호 조립과 직류 부하 비교까지 완료

K1 전후단 전압 전환을 브라우저에서 확인했다. 별도 부하의 전류 방향을 바꾸자 두 센서의 출력도 함께 바뀌었다. 약 0.8 A에서 클램프와의 크기 차이는 최대 10.7 mA였다. 모터 전원선은 분리·절연 상태이며 다음 후보는 온도 입력 두 채널의 기록이다.

[검증 60 · 결과와 한계](docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md) · [전류 그래프와 원본](assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md) · [다음 시작점](docs/handoff/NEXT_SESSION_START_PROMPT.md) · [전체 계획](docs/plans/2026-11-27_TMR_Project_Gantt_ko.md)

## 12/21 · RevA.3 1호 기판 무전원 검사 통과

모터 시험은 SENSOR-LINK 178에서 보류하고 PCB 1호로 전환했다. 사용자가 [빈 기판 검사 11쌍](docs/verification/51_RevA3_First_Board_Inspection_ko.md)을 측정해 도통 6쌍·개방 5쌍 모두 일치를 보고했다. [회로도·PCB·발주 ZIP 대조](assets/logs/pcb_design/2026-12-21_first_board/README.md)도 완료했다. 다른 네 장의 전기 검사 기록은 없다.

다음은 1호 부품 배치와 방향 확인이다. 기존 부품 수량과 빈 기판 검사는 반복하지 않는다. 조립 후 무전원 검사와 첫 전원 조건 확인은 남아 있다.

## SENSOR-LINK 178 · 지면 제자리 회전의 출발과 유지 비교 설계

[바닥이 확인된 지면 회전 7건](assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)은 전부 우회전이다. 양쪽 출발이 확인된 카펫 20% 한 건도 340 ms에 출력이 바뀌어 고정 듀티 유지 여부가 미확인이다. 카펫·대리석 각각 좌·우회전을 분리하고, 두 궤도의 기동과 유지, 차체 회전, 자동 정지를 따로 판정한다. 아직 신규 지면 시험은 하지 않았다.

## SENSOR-LINK 177 · 카펫 우회전 20% 출발 후 중단

[저장 1건과 PI 검산](assets/logs/sensor_design/2026-12-21_sensor_link_177/README.md)에서 양쪽이 출발했다. 340 ms에 STM32가 20%에서 좌 4.3%·우 7.8%로 낮추고, 440 ms에 양쪽 10%로 복귀한 뒤 회전 멈춤으로 중단됐다. 화면은 정지 미확인이다. 사용자는 양쪽 정지·S0 잠금·S1 OFF·이상 없음을 확인했다. 전원 투입 후 첫 시도 여부는 미기록이다. 출발값과 첫 PI 출력 전환, 회전 유지 조건을 구분해 검토한다.

## SENSOR-LINK 176 · 제자리 회전 출발 듀티 선택

[두 보드 변경과 PC 판독 결과](03_Firmware/tests/ground_pi_176/README.md)를 확인했다. 일반 A·D의 출발값은 기본 100‰이며 기존 출력부 범위 안에서 직접 선택한다. 100‰ 초과 출발은 최대 500 ms다. 이후 PI 상한은 100‰다. 첫 기동과 재시도는 사용자가 표시한다. PC 판독기는 8a8e685b로 커밋했다. 두 보드 소스와 PC 검사는 b635d7e6에 있다. 사용자가 두 보드의 빌드와 다운로드 성공을 보고했고 기기에서 읽은 176 화면 39,192바이트가 빌드와 일치했다. 실측의 출발과 PI 전환은 다음 회차의 저장 파일로 구분한다.

## SENSOR-LINK 175 · 로봇 질량과 회전 기동 검토

사용자가 3.25 kg을 재확인했다. [과거 지면 회전 14구간과 다음 시험 계획](assets/logs/sensor_design/2026-12-21_sensor_link_175/README.md)에서 15%는 4건 중 2건만 양쪽 회전을 유지했고 20%는 10건 중 6건에서 한쪽 이상 1,000 CPS에 도달했다. 기계 간섭과 전원 관측 방법을 확인한 뒤 출발과 PI 유지를 구분하는 시험을 설계한다. 현행 회전 출발값 10%와 보호 조건은 유지했다.

## SENSOR-LINK 174 · 궤도 처짐 비교

[사용자 실측](assets/logs/sensor_design/2026-12-21_sensor_link_174/README.md)에서 같은 휴대폰을 세워 올렸을 때 왼쪽과 오른쪽이 각각 11 mm 내려갔다. 보고값 차이는 0 mm다. 장력 조절은 보류하고 무전원 상태에서 쓸림·맞물림·바퀴 정렬을 확인한다. 절대 장력과 회전 중 저항은 미확인이다.

## SENSOR-LINK 173 · 대리석 우회전 두 건 중단

[대리석 결과와 공중·지면 출발 비교](assets/logs/sensor_design/2026-12-21_sensor_link_173/README.md)에서 첫 회는 왼쪽 선행으로 누적 차이 100카운트에 도달했고 두 번째는 왼쪽 출발 실패였다. 10% 우회전에서 공중 5건은 모두 PI 보고 47회에 도달했고 지면 4건은 전부 첫 보정 전에 중단됐다. 대리석 두 건은 최종 좌우 출력·속도 0, 사용자 S0·S1 종료 보고. 다음은 궤도 장력·간섭과 기동 시 전원 상태 확인 방법 검토다. 보호 조건과 펌웨어는 유지했다.

## SENSOR-LINK 172 · 카펫 우회전 10% 출발 실패

[카펫 2건과 공중 5건 비교](assets/logs/sensor_design/2026-12-21_sensor_link_172/README.md)에서 카펫은 첫 회 왼쪽, 두 번째 양쪽이 출발 조건을 채우지 못해 `no_start`로 중단됐다. PI 보고는 모두 0회, 관측한 최대 좌우 누적 차이는 각각 15·2카운트였다. 최종 출력·속도 0과 사용자 종료 보고를 확인했다. 다음 비교 후보는 같은 설정의 대리석 우회전이다. 펌웨어와 정지 조건은 그대로다.

## SENSOR-LINK 171 · 공중 회전 10% 출발 결과

[화면 169 저장본 12건과 분석](assets/logs/sensor_design/2026-12-21_sensor_link_171/README.md)에서 우회전 4/5, 좌회전 6/7 정상 완료. 우회전 3번은 47회 보고·출력과 속도 0 이후 키 해제로 중단됐다. 좌회전 두 번째인 7번은 출발 전 `invalid_encoder`로 중단됐다. 구동한 11건에서 누적 차이는 관측 최대 59카운트였다. S0 잠금·S1 OFF 사용자 보고, 이후 5건 모두 비상정지와 좌우 0을 확인했다. 다음 비교 대상은 카펫 우회전의 기동이다. 새 설정의 카펫 기동과 지면 회전각은 미검증이다.

## SENSOR-LINK 170 · 일반 회전 출발 10% 적용과 빌드 확인

`d6162214`에서 직진 90‰와 공중 전용 좌회전 −95/+90‰를 유지하고 일반 좌우회전 출발만 100‰로 변경했다. [PC 검사](assets/logs/sensor_design/2026-12-21_sensor_link_170/pc-checks.txt)에서 설정에 맞는 요청과 오래된 90‰ 회전 요청 거부를 확인했다.

12월 21일 16시 42분 기준 STM32의 16시 39분 빌드에서 직진 90과 회전 100을 확인했다. ESP32의 지정 경로에는 04시 13분 빌드인 화면 159·출발 90이 남아 있었다. 다음은 ESP32 빌드에서 169 화면과 `straightPm=90,turnPm=100`을 대조하는 것이다. 보드 설치와 실물 기동은 미확인이다.

## 12/21 · SENSOR-LINK 169 · 직진과 회전의 출발 설정 분리

[함수별 교체 코드](03_Firmware/tests/ground_pi_169/README.md)에 두 보드 6개 파일의 교체 범위를 정리했다. 직진과 일반 회전은 각각 90‰로 유지한다. PC에서는 회전 설정만 바꿔 직진과 공중 전용 좌회전의 출발값이 유지되는지 확인했다. [사용자 입력본의 PC 검사](03_Firmware/tests/ground_pi_169/README.md#saved)를 마쳤다. 두 보드의 빌드·설치와 카펫 기동은 미검증이다.

## 12/21 · 공중 회전 확인 후 카펫 우회전 두 번 중단

[카펫 우회전 2건](assets/logs/sensor_design/2026-12-21_sensor_link_167/README.md)에서 차체가 돌지 못했다. 첫 번째는 ESP32가 중단 사유를 검증하지 못했고 두 번째는 양쪽 출발 실패였다. 두 건 모두 PI 보정 보고가 없었다. 지면 회전각은 미측정이다. [PC 분석](assets/logs/sensor_design/2026-12-21_sensor_link_168/README.md)에서 출발 실패 시 궤도 정보가 빠지는 경우를 재현했다. 실제 첫 시도의 원인은 미확정이다.

카펫 직진은 고정 영상과 엔코더를 대조했다. 공중 좌회전은 왼쪽 후진을 9.5%, 오른쪽 전진을 9%로 출발시켜 10회 모두 5초를 채웠다. 속도 유지 중 오른쪽이 매번 더 돌았다. 왼쪽 후진 기본값 후보는 PC 비교까지 마쳤다. [공중 우회전 세 건](assets/logs/sensor_design/2026-12-21_sensor_link_163/README.md)은 모두 왼쪽이 100카운트 이상 앞서 중단됐다. [편차 중단을 해제한 후속 5건](assets/logs/sensor_design/2026-12-21_sensor_link_164/README.md)은 모두 완주했지만 최대 294카운트 차이가 났다. [165회차에서 우회전 100카운트 중단 조건을 복구했다](assets/logs/sensor_design/2026-12-21_sensor_link_165/README.md). [복구 후 우회전 1회](assets/logs/sensor_design/2026-12-21_sensor_link_166/README.md)는 최대 30카운트 차이로 완주했다. 정밀 보정은 실물 Nav2 첫 도착 이후에 진행한다. 지면 회전각과 실물 Nav2 목표 도착은 아직 확인하지 않았다.

[검증 59](docs/verification/59_Pivot_PI_2026-12-21_ko.md) · [실측 10건](assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · [다음 세션](docs/handoff/NEXT_SESSION_START_PROMPT.md) · [일자별 계획](docs/plans/2026-11-27_TMR_Daily_Plan_ko.md)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](docs/verification/58_Independent_PI_2026-12-18_ko.md) · [실측 그래프 PDF](assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf) · [일자별 계획](docs/plans/2026-11-27_TMR_Daily_Plan_ko.md) · [간트 차트](docs/plans/2026-11-27_TMR_Project_Gantt_ko.md)

104회차 펌웨어를 두 보드에 적용했다. 105회차 공중 전진 5초에서 좌 500·우 320 CPS로 목표를 나눴고 감속 후 2.5초 평균은 좌 500.8·우 318.4 CPS였다. 지면 정지 거리와 실물 Nav2 도착은 미확인이다.

12/18~19 예정 작업은 비우고 20일 일요일 휴식도 유지한다. 21일에 ROOM-02 후반 저속 요청 8건과 PCB 1호 검수부터 재개한다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[두 보드 변경점](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

다음은 전원 구성과 설치판을 확인하고 USB 전원에서 새 화면·출력 잠금을 검증하는 일이다. 이후 공중에서 300 CPS를 기준으로 OFF·P·PI의 전후진을 비교한다. 지상 정지 거리와 좌우 독립 목표를 확인한 뒤 Nav2 목표 도착을 실측하고 D항의 필요성을 검토한다. PCB 1호 검수는 병행한다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 공중 전진·후진 감속 실측

사용자가 두 프로젝트를 빌드하고 두 보드에 54회차를 설치했다. ESP32 화면 21,454바이트가 빌드와 일치했다. 공중에서 한쪽씩 감속한 8회에서 마지막으로 1초간 회전을 유지한 듀티는 좌·우 순으로 전진 4.7%·5.3%, 후진 4.8%·5.4%였다. 정지 후 재출발은 전진 5.6%·6.1%, 후진 4.9%·6.1%까지 확인했다.

전진 왼쪽과 후진 오른쪽 연속 감속은 보드가 중단과 정지를 확인했지만 화면에는 ‘결과 미확인’이 떴다. PC에서 거절 응답과 종료 상태의 순서를 바꿔 같은 문구를 재현했다. 실제 조종 탭의 응답 순서는 미확정이다. 한 조건당 한 번씩 공중에서 측정했다. 지상 최저 속도·PID·Nav2 설정은 미확정이다.

[실측 비교 PDF](assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 좌우 궤도의 출발과 회전 유지

12/16 당시 두 보드는 실제 PWM을 내는 공중 시험판이었다. 시험 상한은 100‰(10%)다. 왼쪽 전진은 100‰에서 시작해 매번 정지한 뒤 48‰까지 53번 출발했다. 47‰에서는 0.5초간 2카운트로 중단했다. 앞서 65‰와 75‰에도 출발하지 못한 경우가 있어 보장 최솟값은 정하지 않았다.

브라우저 재연결과 ARM 직후 무효 표본, 정지 확인 지연부터 PC에서 점검한다. 실물은 오른쪽 전진 100→45‰ 단계별 감소가 남았다. 지상 주행과 Nav2 목표 구동은 보류한다.

[검증 55](docs/verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/16 · SENSOR-LINK-52**　[저속 듀티 시험](assets/logs/sensor_design/2026-12-16_sensor_link_52/README.md)　STM32·ESP32 모두 실제 PWM 시험판으로 교체했다. 공중 고정 전용으로 연속 증가·감소와 정지 후 재출발을 지원한다. 상한은 100‰(10%)다. 이전 첫 계산 전용 절차를 사용하지 않는다.

**12/16 새벽 · SENSOR-LINK-51**　[저속 출발과 회전 유지, 정지 후 재출발](assets/logs/sensor_design/2026-12-16_sensor_link_51/README.md)　오른쪽 75‰에서 출발 후 회전이 끊긴 경우와 감속 후 유지된 경우를 비교했다. PC에서 정지 대기를 수정했다. 실물은 49회차 첫 계산 전용이다.

**12/15 밤 · SENSOR-LINK-50**　[전진·후진 100단계 PC 검증](assets/logs/sensor_design/2026-12-15_sensor_link_50/README.md)　연속 증가·감소와 정지 후 재출발 등 여섯 계획의 전환 804개를 화면과 모의 UART에서 대조했다. 미출발 때 0.5초 만에 중단되므로 출발과 유지 조건을 따로 확인한다. 실물은 49회차의 첫 계산 전용 상태다.

**12/15 밤 · SENSOR-LINK-49**　[실물에서 첫 듀티 +1‰ 계산과 해제 확인](assets/logs/sensor_design/2026-12-15_sensor_link_49/README.md)　사용자가 두 보드를 플래시했다. 전진 증가 한 회차에서 첫 값 +1‰를 확인했다. PWM 보고값은 계속 0이었고 궤도도 정지했다. 현재는 첫 계산 전용 펌웨어다.

**12/15 저녁 · SENSOR-LINK-48**　[ESP32 첫 듀티 계산 화면과 통신 통합](assets/logs/sensor_design/2026-12-15_sensor_link_48/README.md) · [저장할 위치와 코드](03_Firmware/tests/esp_duty_firmware_candidate/README.md)　PC에서 첫 값 표시와 연결 종료를 확인했다. ESP32 저장본 대조와 PC 재검사를 마쳤다. [사용자 ESP-IDF 빌드와 BIN 검사](assets/logs/sensor_design/2026-12-15_sensor_link_48/build.txt)까지 확인했다. 실제 PWM 구동은 아직 진행하지 않았다.

**12/15 저녁 · SENSOR-LINK-47**　[브라우저에서 첫 듀티 계산과 해제 확인](assets/logs/sensor_design/2026-12-15_sensor_link_47/README.md)　PC에서 세 시험 방식의 전진·후진 첫 값을 검증했다. 좌우 PWM은 0으로 유지됐다. 다음은 ESP32 시험 전용 화면과 통신 코드 입력안이다.

**12/15 저녁 · SENSOR-LINK-46**　[ESP32 시험 연결과 UART 분리](assets/logs/sensor_design/2026-12-15_sensor_link_46/README.md)　PC에서 시험 탭을 닫고 다시 연결했을 때 이전 시험이 재개되지 않았다. 시험 모드 2,908건과 기존 제어 98건 확인. 다음은 브라우저 시험 메시지와 결과 표시의 PC 검증이다.

**12/15 저녁**　[ESP32 저속 화면 플래시](assets/logs/sensor_design/2026-12-15_sensor_link_36/README.md)와 [공중 전진 실측](assets/logs/sensor_design/2026-12-15_sensor_link_38/README.md)을 마쳤다. [STM32 시험용 입력안](03_Firmware/tests/duty_preview_candidate/README.md)에서 PWM 채널을 시작하지 않고 첫 듀티를 계산하는 순서를 [PC에서 확인했다](assets/logs/sensor_design/2026-12-15_sensor_link_44/README.md). [저장본 PC 검사](assets/logs/sensor_design/2026-12-15_sensor_link_44/saved.txt) 통과. [Debug 빌드와 ELF 검사](assets/logs/sensor_design/2026-12-15_sensor_link_44/build.txt) 오류·경고 0건. [ESP32 시험 송수신 PC 검증](assets/logs/sensor_design/2026-12-15_sensor_link_45/README.md)에서 387건의 판정이 예상과 일치했다. 실제 보드 적용 전이다.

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

**12/14 저녁 · [ROOM-02 새 지도](assets/logs/sensor_design/2026-12-14_room_02/README.md)**　[거울과 가림막 보정 전후](assets/logs/sensor_design/2026-12-14_room_02/map.html)　원본·보정본 각각 13,340칸 일치. 방 중앙 경로 계획을 확인했다. 실제 단차선과 정지 여유는 미확인으로 자율주행을 보류한다. · [새 원본 ZIP](assets/logs/sensor_design/2026-12-14_room_02/room02_raw.zip) · [PC 보정본 ZIP](assets/logs/sensor_design/2026-12-14_room_02/room02_review.zip)

**12/14 · 실내 위치 추정과 Nav2 경로 추종**　지도에서 수동 직진·좌회전 중 위치를 확인하고 PC에서 [방 중앙 경로의 도착·취소 후 정지](assets/logs/sensor_design/2026-12-14_sensor_link_27/README.md)를 확인했습니다. [가상 LiDAR·AMCL 비교](assets/logs/sensor_design/2026-12-14_sensor_link_28/compare.html)에서 평균 도착 오차가 6.50cm에서 2.36cm로 줄었습니다. 신발장 바닥은 방 바닥보다 5cm 낮습니다. 원본 지도에서 빈 칸으로 표시된 신발장 쪽 기존 목표는 폐기했습니다. [수정한 목표와 임시 금지 구역](assets/logs/sensor_design/2026-12-14_sensor_link_26/README.md)은 PC 시험용입니다. 실제 경계 확인과 금지 구역 검증 전까지 실물 자율주행을 보류합니다.

[지도와 경로](assets/logs/sensor_design/2026-12-14_sensor_link_19/room.png) · [Nav2 지도 ZIP](assets/logs/sensor_design/2026-12-14_sensor_link_19/tmr_room_map.zip) · [통신과 AMCL 그림 2쪽](assets/logs/sensor_design/2026-12-14_sensor_link_20/TMR_WiFi_AMCL_ko.pdf) · [검증 범위](docs/verification/53_Room_Map_and_WiFi_2026-12-14_ko.md) · [다음 작업](docs/progress/2026-12-14_progress.md)

브라우저에서 전진을 누르면 ESP32-S3가 명령을 보내고, STM32F446RE가 명령과 로봇 상태를 확인한 뒤 좌우 궤도를 구동합니다. **무선 명령이 끊겼을 때 누가 모터 출력을 끌 것인가**를 설계의 출발점으로 삼았습니다.

[![카펫 위를 전진하는 궤도 로봇. 브라우저에는 좌우 PWM 14.4%, 15.0%와 엔코더 910, 940 count/s가 표시된다.](docs/portfolio/figures/carpet_drive_80s.jpg)](assets/videos/wifi_mvp/2026-10-24/final/TMR_MVP_Final_2026-10-24.mp4?raw=1)

**[실물 시연 MP4 · 2분 29초](assets/videos/wifi_mvp/2026-10-24/final/TMR_MVP_Final_2026-10-24.mp4?raw=1)**　위 장면은 1분 20초의 연속 전진입니다. 영상 후반에는 물리 비상정지 버튼을 누른 뒤 다시 주행하기까지의 조작이 담겨 있습니다. [촬영·편집 기록](assets/logs/wifi_link/2026-10-24_carpet_s0_demo_run01/README.md)

<details>
<summary>이 페이지에서 카펫 전진 8초 보기</summary>

![74초부터 82초까지 차체가 카펫 왼쪽에서 가운데를 지나 오른쪽으로 전진하는 모습](docs/portfolio/figures/carpet_drive_74s_to_82s.gif)

시연 영상의 1분 14초~1분 22초에서 차체 쪽 화면만 잘라낸 실시간 재생 구간입니다.

</details>

[정지 명령과 PWM 파형](#정지-명령을-받으면-pwm은-언제-꺼지는가) · [ADC 두 채널 비교](#adc가-외부-입력과-내부-기준을-구별하는가) · [Gazebo 주행 경로](#gazebo에서-벽-뒤-목표까지-어떻게-가는가) · [구현 코드](#구현-코드)

## 1. 프로젝트 목표와 범위

첫 목표는 저속으로 전후진·회전하는 실물 로봇에서 명령 유실, 출력 차단, 재출발 조건을 검증하는 것이었습니다. 상위 자율주행은 같은 플랫폼을 모델링한 ROS 2 Jazzy·Gazebo 환경에서 시험했습니다.

**담당 · 이영현**　요구사항과 인터페이스 설계, STM32·ESP32 펌웨어 구현, 전장·기구 배치, 배선·납땜, 보드 빌드·플래시와 실측을 맡았습니다. 설계·코드 검토, Python 검증 코드, 로그 해석과 문서 정리에는 Codex를 활용했습니다. [요구사항과 검증표](docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)

## 2. 하드웨어와 시스템 구조

```mermaid
flowchart TD
    UI["브라우저 · 방향 입력과 정지"] <-->|Wi-Fi / WebSocket| ESP["ESP32-S3 · 명령과 상태 중계"]
    ESP <-->|UART| STM["STM32F446RE · 명령 검증과 출력 허가"]
    STM -->|PWM / DIR| DRV["MDD10A · 좌우 모터 드라이버"]
    DRV --> MOTOR["궤도 모터와 엔코더"]
    MOTOR -->|엔코더 A/B 신호| STM
    S0["물리 비상정지 버튼 S0"] -.->|모터 전원 차단 회로| DRV
    S0 -.->|상태 감지| STM
```

<details>
<summary>실제 보드에서 NUCLEO와 ESP32-S3의 배치 보기</summary>

![격자 위 만능기판에 장착한 NUCLEO-F446RE, ESP32-S3와 BNO085 모듈](assets/photos/perfboard/2026-08-14_04_perfboard_component_side_modules_installed_scale_grid_top.jpg)

2026년 8월 14일 배치 확인 단계의 사진입니다. NUCLEO와 ESP32-S3가 한 기판에서 어떻게 배치됐는지 볼 수 있습니다. 비상정지와 측정 헤더 배선은 이후 개정했습니다.

</details>

### 핵심 설계 판단

**STM32가 최종 출력을 결정합니다.** 주행 명령이 500 ms 동안 갱신되지 않으면 출력과 저장 명령을 0으로 만들고 `DISARMED`로 전환합니다. 통신이 돌아와도 새 `ARM`으로 구동을 허용하고 새 `CMD`로 방향과 속도를 지정해야 다시 움직입니다. 물리 비상정지 버튼 S0은 별도 회로로 모터 전원을 끊고 STM32에도 상태를 알립니다. [상태 머신](01_System_Architecture/16_Control_Loop_and_State_Machine_ko.md) · [명령 유실·복구 시험](docs/verification/21_REQ_SAFE_004_500ms_Command_Timeout_and_Recovery_Target_Runtime_Test_Report_2026-08-28_ko.md) · [비상정지 회로](01_System_Architecture/21_Physical_EStop_Architecture_ko.md)

## 3. 대표 구현과 검증 성과

### 정지 명령을 받으면 PWM은 언제 꺼지는가?

**두 출력 모두 23.50 µs 후에 꺼졌습니다.** ESP32의 정지 명령과 STM32의 두 PWM, 응답 신호를 같은 로직 분석기로 4 MHz에서 캡처했습니다. 가로축의 0은 STM32가 명령의 마지막 비트를 다 받은 시점입니다.

![DISARM 수신 완료를 0으로 맞춘 MCU 핀 파형. 23.50 µs에 두 PWM의 마지막 하강 에지가 나타나고 86.25 µs에 ACK 송신이 시작된다.](docs/portfolio/figures/disarm_pwm_edges.png)

STM32는 출력을 끈 뒤 62.75 µs가 지나서 응답을 보내기 시작했습니다. 이 시험의 측정점은 MCU 핀이며, 차체의 실제 제동 시간·거리는 별도 측정 항목입니다. [측정 기준과 원본 캡처](docs/verification/10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md) · [모터 출력 코드](03_Firmware/stm32_uart_mvp/Core/Src/motor_output.c)

### ADC가 외부 입력과 내부 기준을 구별하는가?

NUCLEO 보드에서 분압 입력 PA4와 내부 기준 VREFINT를 차례로 읽었습니다. 입력 조건을 바꾼 세 구간의 **유효 표본 2,218쌍**에서 PA4 평균은 약 2,224 → 1,872 → 4카운트로 변했고, VREFINT 평균은 약 1,501카운트에 머물렀습니다.

![세 독립 측정 구간의 PA4 평균은 2223.54, 1872.01, 3.92카운트, VREFINT 평균은 1500.63, 1500.67, 1500.66카운트다.](docs/portfolio/figures/pa4_vrefint_means.png)

1.797 V와 1.513 V는 멀티미터로 읽은 분압 전압입니다. 마지막 구간에서는 3V3 공급 점퍼를 빼고 PA4와 GND 사이의 저항을 유지했습니다. 두 비영 입력 모두 칩의 기준값으로 환산했을 때 멀티미터와의 차이가 줄었습니다. [배선·프로브 위치와 UART 원본](docs/verification/49_PA4_VREFINT_Bench_2026-11-25_ko.md) · [그래프 재생성 코드](docs/portfolio/figures/plot_bench_evidence.py)

이후 같은 분압을 외부 입력 여섯 핀에 차례로 연결해 7채널 DMA의 각 필드가 반응하는지 확인했습니다. [핀별 측정과 인접 채널 비교](docs/verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md)

### Gazebo에서 벽 뒤 목표까지 어떻게 가는가?

같은 방의 같은 위치에서 출발해 벽 뒤의 목표 P05로 이동했습니다. 왼쪽은 최종 목표만 준 주행, 오른쪽은 지도로 우회 경로를 계획한 주행입니다.

![Gazebo P05 경로. 왼쪽의 규칙 제어는 시간 초과, 학습 정책은 벽에 접촉했다. 오른쪽의 Nav2와 A*·AMCL·학습 정책은 벽 위쪽으로 우회해 목표에 도착했다.](assets/logs/ros2/2026-11-24_tmr_rl05/p05_paths.png)

**기본 구성인 Nav2**는 목표에서 **4.30 cm** 떨어진 곳에 도착했고, 접촉 0회와 2초 이상 정지를 확인했습니다. A*로 경로를 주고 AMCL로 위치를 보정한 PPO 속도 제어는 두 회차에서 8.49 cm와 8.10 cm를 기록했습니다. 실물 자율주행은 후속 검증입니다. [회차별 원본·판정·재현 방법](docs/verification/48_Simulation_Gate02_2026-11-24_ko.md) · [Nav2 실행 파일](05_ROS2_Integration/src/tmr_sim/launch/navigation.launch.py)

<details>
<summary>펌웨어와 구동계의 단계별 실측 5건 · 파형, 배선, 엔코더 보정</summary>

아래 항목은 각 시험을 수행한 당시의 조건과 판정입니다.

### 3.1 DISARM 명령에 따른 PWM 출력 차단

- **검증 문제:** 상태 로그만으로 알기 어려운 실제 PWM 차단 시점을 확인한다.
- **방법:** 유효한 `DISARM` 프레임 수신 완료와 두 PWM의 마지막 active edge를 같은 4 MHz 로직 캡처에서 비교했다.
- **결과:** 두 PWM 출력이 비활성화되기까지 **23.50 μs**를 측정했다.
- **범위:** STM32 MCU 로직 핀 계측 결과다. 실제 모터 정지 시간은 측정하지 않았으며,
  당시 전원·모터 분리 상태의 증거 보완은 보고서에 남아 있다.

[시험 조건·파형·원본 캡처](docs/verification/10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md)

### 3.2 영구 배선을 통한 PWM/DIR 전달

- **검증 문제:** 만능기판의 pull-down과 하네스를 거쳐도 제어 신호가 드라이버 입력에 전달되는지 확인한다.
- **방법:** 모터를 분리하고 MDD10A 입력에서 두 채널의 PWM과 방향 전환 구간을 계측했다.
- **결과:** PWM **19.049 / 19.058 kHz**, 약 **10% 듀티**, DIR 전환 전후 약 **2 ms의 PWM 0 구간**을 확인했다.
  시험 설정 복구 후 5초 동안 모든 제어 신호가 LOW인 상태도 확인했다.
- **범위:** 이 시험은 MDD10A 로직 입력까지의 결과다. 이후 실제 회전·방향 관측은 아래 3.5에서 구분해 기록한다.

[시험 보고서와 원본 자료](docs/verification/17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md)

### 3.3 명령 유실 후 정지와 명시적 복구

- **검증 문제:** 명령이 끊긴 뒤 과거 명령이나 `ARM`만으로 출력이 되살아나는 것을 막는다.
- **방법:** 모터·LiPo 분리 조건에서 `timeout_ms=500`인 명령을 사용하고 UART와 PWM/DIR을 같은 캡처로 비교했다.
- **결과:** timeout 뒤 출력·저장 명령 0과 `DISARMED` 전환, `CMD` 단독 거부,
  `ARM`만으로 이전 출력이 복원되지 않음, **새 `ARM` + 새 `CMD`에 의한 복구**를 확인했다.
- **범위:** 보드의 UART·제어 신호·상태 복구 검증이며, 실제 모터나 물리 비상정지 시험은 포함하지 않는다.

[500 ms timeout·복구 시험](docs/verification/21_REQ_SAFE_004_500ms_Command_Timeout_and_Recovery_Target_Runtime_Test_Report_2026-08-28_ko.md)

### 3.4 수동 회전 기반 엔코더 환산 검증

- **검증 문제:** 모터 출력축 회전량과 펌웨어의 카운트·속도 환산을 연결한다.
- **방법:** 두 모터의 출력축을 방향별 50회전시킨 관찰 기록과 별도의 수동 회전 로그를 사용했다.
- **결과:** 출력축 기준 **1,560 counts/rev**로 보정했다.
  별도 로그의 **610개 채널 샘플**에서 카운트/초(CPS) → 0.001 rpm 단위(mRPM) 환산 불일치는 0건이었다.
- **범위:** 수동 회전 기반 기능 검증이다. 전동 구동 중 노이즈, 외부 회전계 비교와 실제 주행 거리 검증은 남아 있다.

[50회전 관찰 기록·환산 검증·로그](assets/logs/encoder/2026-07-30_encoder_output_shaft_calibration_and_millirpm_verification.md)

### 3.5 실제 단일 모터 구동과 방향 보정

- **검증 문제:** 명령 부호와 실제 모터 방향·엔코더 피드백이 일치하는지 확인한다.
- **방법·결과:** 보정 전 B/M2의 양수 명령에서 실제 역회전과 음수 CPS가 함께 관측됐다.
  두 모터를 교차 연결해 회전을 확인한 뒤, 손회전으로 확인한 엔코더 부호를 유지하고 오른쪽 DIR을 HIGH=전진/LOW=후진으로 보정했다.
  B/M2는 정방향·역방향 각각 **10%·300 ms 단발 명령**에서 회전·CPS 부호·timeout 후 0 복귀를 로그와 육안으로 확인했다.
- **범위:** 섀시 분리 단일 모터 시험이다. A/M1 양수 실제 전진은9/30 추가 확인했으며 부하·주행 검증은 남아 있다.

[시험 결과·관측 한계·원본 로그](docs/verification/31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)

</details>

## 4. 현재 검증 범위와 남은 작업

[프로젝트 전체 간트 차트](docs/plans/2026-11-27_TMR_Project_Gantt_ko.md)에서 2026년 5월 첫 기록부터 무선 주행·가상 자율주행 실적, 제작 보드와 실물 Nav2의 목표 일정까지 볼 수 있습니다. 모니터 쉴드 RevA의 [현재 PCB·회로도와 배선 검토](09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/README.md)도 확인할 수 있습니다.

| 확인한 범위 | 다음에 확인할 내용 |
| --- | --- |
| **실물 주행**　카펫에서 무선 전후진·회전·정지와 재출발을 관측했습니다. 1 m 시험 두 회차에서 실측은 각각 1,002 mm, 엔코더 추정은 1,002.64 mm와 1,000.95 mm였습니다. | 정밀 직진성과 기계적 제동 거리, 엔코더 전기적 여유와 전체 보호 회로의 수용 근거가 남아 있습니다. [MVP 잔여 항목](docs/verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md) |
| **보드 계측**　RevA.3 1호에서 전압·전류·온도 여섯 입력과 VREFINT의 정지 원시값을 대조했습니다. [실측 그래프](assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html) | 독립 기준에 대한 오차, 실물 응답시간, 역급전과 실제 부하에서의 정확도는 미결입니다. [확인 범위와 한계](docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md) |
| **시뮬레이션**　고정 지도와 LiDAR로 위치를 추정하고 Nav2로 벽을 우회했습니다. | 차체의 C1에서 ESP32-S3와 공유기를 거쳐 실시간 거리와 왼쪽 방향을 확인했습니다. 실물 odom·IMU 연결과 Nav2 주행이 남았습니다. [실물 스캔·RViz](docs/progress/2026-12-12_progress.md) [ROS 2 실습과 실행 방법](05_ROS2_Integration/README.md) |

<details>
<summary>이전 검증 기준점과 지상 1 m 기록을 재현하는 방법</summary>

**11/22 기준.** 실물 주행·정지의 판정 범위는 [MVP 검증표](docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)에, 시뮬레이션의 위치 비교 결과는 [11/22 진행 기록](docs/progress/2026-11-22_progress.md)에 있다.

### 저장된 지상1m 결과 재현

[run03](assets/logs/wifi_link/2026-10-23_ground_1m_run03/), [run04](assets/logs/wifi_link/2026-10-23_ground_1m_run04/)의 `browser_report.json`은 원본, `source_manifest.json`은 출처/해시, `observations.json`은 사용자 실측·해석, `encoder_analysis.json`은 계산 결과다. 저장소 루트에서 아래 명령으로 새 출력 파일에 계산을 재현할 수 있다. 보드 연결/송신·빌드/플래시를 수행하지 않는다.

```powershell
python Projects/Tracked_Mobile_Robot/03_Firmware/tests/analyze_encoder_distance.py Projects/Tracked_Mobile_Robot/assets/logs/wifi_link/2026-10-23_ground_1m_run04/browser_report.json --output ground_run04_recheck.json --actual-distance-mm 1002 --boot-id 1339414435 --arm-seq 2670355801 --measurement-note "10/23 사용자 보고1002mm; 측정 불확도 미제공"
```

기대 결과는 유효 구간1개·거부0개, 평균1000.953333mm·부호 있는 오차−1.046667mm다. 분석 성공은 실측 정확도 보증이나 전체 MVP 자동 PASS가 아니다. run02의 누락 구간은 같은 정책에서 거부된 원본 그대로 보존한다. [측정 방법/해석 양식](docs/plans/templates/distance_1m_session_template_ko.md)과 [관찰기 PC검사](assets/logs/wifi_link/2026-10-23_ground_distance_preparation/observer_reconnect_check.json)를 함께 볼 수 있다.

</details>

## 5. 코드와 문서 안내

### 구현 코드

| 경로 | 먼저 볼 파일 |
| --- | --- |
| 브라우저 → ESP32 | [Wi-Fi 앱과 WebSocket 명령 처리](03_Firmware/esp32_wifi_link/main/wifi_link_main.c) |
| STM32 명령 → 모터 | [명령과 상태 전이](03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) · [좌우 명령 변환](03_Firmware/stm32_uart_mvp/Core/Src/drive_command_mapper.c) · [PWM과 방향](03_Firmware/stm32_uart_mvp/Core/Src/motor_output.c) |
| 모터·센서 → STM32 | [엔코더 속도](03_Firmware/stm32_uart_mvp/Core/Src/encoder_speed.c) · [ADC 설정](03_Firmware/stm32_uart_mvp/Core/Src/adc.c) · [벤치 수집 루프](03_Firmware/stm32_uart_mvp/Core/Src/main.c) |
| Gazebo → ROS 2 | [차체와 센서 모델](05_ROS2_Integration/src/tmr_description/urdf/tmr.urdf.xacro) · [Nav2 실행](05_ROS2_Integration/src/tmr_sim/launch/navigation.launch.py) |

### 빌드·검사 시작점

마지막으로 설치한 STM32는 C-78 센서 전용 설정입니다. 로컬 Debug의 구동 옵션은 0이며 C-88은 PC에서 검증한 소스입니다. [설치 이력과 빌드 설정](03_Firmware/README.md) · [현재 인수인계](docs/handoff/CURRENT_SESSION_CONTEXT.md)

- **STM32** · STM32CubeIDE에서 [프로젝트](03_Firmware/stm32_uart_mvp/)를 가져옵니다. [CubeMX 설정](03_Firmware/stm32_uart_mvp/stm32_uart_mvp.ioc) · [주행 시연 당시 설정과 운용 절차](docs/handoff/CURRENT_MVP_OPERATION_RUNBOOK_ko.md)
- **ESP32** · ESP-IDF에서 [현재 Wi-Fi 앱 빌드 안내](03_Firmware/esp32_wifi_link/README.md)를 따릅니다. [별도 UART 브리지](03_Firmware/esp32_uart_bridge/README.md)는 유선 시험용입니다.
- **보드 없이 재현** · [PC 펌웨어 검사 안내](03_Firmware/tests/README.md) 또는 [Gazebo 시험 원본과 재판정 명령](docs/verification/48_Simulation_Gate02_2026-11-24_ko.md)에서 시작할 수 있습니다.

### 설계·검증·학습 자료

| 읽는 목적 | 문서 |
| --- | --- |
| 전체 구조와 설계 결정 | [시스템 인터페이스 맵](01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md) · [설계 결정 기록](01_System_Architecture/19_Architecture_Decision_Record_ko.md) |
| 전기·기구 설계 확인 | [VeroRoute](09_Electrical_Design/VeroRoute/README.md) · [KiCad](09_Electrical_Design/KiCAD/Tracked_Mobile_Robot_Wiring_RevB/README.md) · [기구 설계](08_Mechanical_Design/README.md) |
| 요구사항과 근거 추적 | [검증 문서](docs/verification/README.md) · [하드웨어 검증 절차](02_Hardware_Validation/README.md) |
| PC 시험 도구와 초기 UART MVP | [PC Serial 도구](04_PC_Serial_Control/README.md) · [Web Serial 대시보드](04_PC_Serial_Control/web_serial_dashboard/README.md) |
| ROS 2 시뮬레이션 | [모델·주행·센서 실행](05_ROS2_Integration/README.md) · [고정 지도와 AMCL 재현](assets/logs/ros2/2026-11-22_tmr_lidar_amcl/README.md) |
| 학습 과정과 전체 자료 탐색 | [임베디드 학습 노트](07_Embedded_Learning_Notes/README.md) · [분야별 전체 문서 색인](docs/README.md) |

## 6. MVP 이후 확장 계획

하위 제어에서는 CAN 명령 인터페이스와 STM32 FreeRTOS 전환을 계획하고 있습니다. 상위 주행에서는 Gazebo의 고정 지도 시험을 기준으로 실물 LiDAR·IMU와 오도메트리를 연결할 예정입니다. [프로젝트 마스터 플랜](docs/plans/00_Project_Master_Plan_To_Final_MVP_ko.md) · [전체 진행 기록](docs/progress/README.md) · [자료 보관 위치](docs/handoff/PROJECT_FILE_MANAGEMENT_ko.md)
