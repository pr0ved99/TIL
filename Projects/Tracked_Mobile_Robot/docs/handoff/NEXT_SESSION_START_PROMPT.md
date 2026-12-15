# 다음 세션 시작 프롬프트

## 12/16 · SENSOR-LINK-54 · 재개 지시

[현재 인수인계](CURRENT_SESSION_CONTEXT.md)와 검증 56을 읽고, 전원 연결 없이 두 프로젝트 빌드부터 이어가자. 실물 설치판은 53회차다. 54회차는 두 보드 소스 수정과 PC 검사 169건(신규 32·기존 137)을 마쳤다. 내가 빌드·플래시·실물 조작을 할게. 54회차를 아직 플래시하지 않았으니 보드 53 화면을 새 버전으로 판단하지 마.

S0 잠금·S1 OFF, LiPo·BX100·USB 허브 분리, 두 보드 소등·양쪽 궤도 정지. JP5 U5V, XL4015 #1 보드용 2핀 두 개 분리. 좌우 한쪽씩 전진 +100→+40‰ 감소와 후진 −40→−100‰ 증가를 연속·단계별로 비교한다. 1초마다 1‰씩 바꾸며 총 8회 모두 실측 대기다. 후진 탐색에서 미출발은 기록하고 이어 간다. 53회차의 새 화면 연결 종료, ARM 직후 무효 표본 2건과 기한 내 정지 미확인 4건은 원인 미확정이다. 기한을 늘리거나 자동으로 재개하지 않는다.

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
