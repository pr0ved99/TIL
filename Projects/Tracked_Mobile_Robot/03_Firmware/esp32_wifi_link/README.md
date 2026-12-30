# ESP32 Wi-Fi · STM UART 상태와 방향 제어

**12/31 · [TRK183 · PI DV1 설치](../../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[설치 화면 47,322바이트](../../assets/logs/sensor_design/2026-12-31_common_drive/dispatch_idle/README.md)를 확인했다. 브라우저와 ROS 2가 [제어권](../tests/common_drive/owner.md)을 공유한다. 단독 4차에서 종료 뒤 도착한 마지막 SET은 STM32에 전달하지 않았다.

**12/30 · [ESP32 종료 표시 설치](../../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[저장 JSON과 실측](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/README.md)에서 ESP32의 new_offer와 STM32 시간 종료를 구분했다. DV1은 설치하지 않았다.

**12/29 · [검증 69](../../docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[TRK183 화면](../tests/track_183/README.md)에서 좌우 목표·방향과 PWM·P·PI를 선택한다. [Wi-Fi 기록](../tests/track_183/wireless.md)은 STM32 종료 사유와 ESP32 정지 증거를 따로 보관한다. 첫 표본 기한은 DISARM 전송 후 1초다.

**12/28 · [검증 68](../../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[C-76](../../assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/README.md)에서 ESP32를 SENSOR로 설치했다. STM32 C-78 설치 후 마지막 수신 구간은 RESTART·구동 차단이었다. C-88에서는 ESP32를 변경하지 않았다. 아래의 C-48 화면은 이전 AIR048 구성이다.

**12/27 · [검증 67](../../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　화면 제목은 C-48이다. [첫 선택 진단](../tests/air_start_c67/README.md)에서 ESP32의 110 ms 전송 제한과 STM32의 150 ms 검사를 구분한다. 설치 후 ESP32 임시 정의를 제거했다.

**12/24 설치판 C-48**　ESP32가 STM32의 K1 판정과 기동 번호를 대조해 화면에 표시한다. [설치 페이지와 빌드](../../assets/logs/pcb_design/2026-12-22_first_board/air_drive_c48/README.md) · [정지 이력](../tests/history_c47/README.md) · [C-49c 표시 검사](../tests/air_drive_c48/test_recovery.py). ‘전압과 통신 확인됨’이 떠도 사용자 확인과 선택 전에는 준비가 잠긴다. 이 전환의 실물 확인은 남았다.

**12/23 설치판 C-25**　[브라우저 표시](../tests/k1_voltage_c25/README.md)에서 K1 전단·후단 전압과 상태를 확인했다. [C-28](../tests/k1_voltage_c28/README.md)의 기동 판정과 오류 수는 따로 본다. 현재 STM32 C-29는 구동을 차단하고 J3·J4의 전류 센서 전압을 USB에 기록한다. [C-31 비교](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)는 PC 계산 결과다.

## 12/21 · 159 화면에서 구분하는 두 좌회전

공중 확인의 제자리 회전 PI에서 기존 A는 GAA5, 출발 보정 A는 GLL5다. GLL5는 공중 고정 확인이 필요하고 −95/+90‰로 출발한다. 저장 파일에서 명령과 장소를 구분한다. 보드의 실제 높이는 측정하지 않는다.

[159 구현](../../assets/logs/sensor_design/2026-12-21_sensor_link_159/README.md) · [실측 10건](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · [검증 59](../../docs/verification/59_Pivot_PI_2026-12-21_ko.md)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [소스 위치와 원본](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md) · [실측 그래프 PDF](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf)

104회차 전용 메뉴에서 STM32가 왼쪽 목표를 500 CPS로 두고 오른쪽 목표만 보정마다 15씩 320까지 낮춘다. ESP32는 목표와 순번을 대조한다. 105회차는 공중 전진 5초, 9% 출발, 10% 상한으로 47회 보고와 정지 확인을 마쳤다. 70회차 설명·비교 PDF와 PC 검사 결과는 당시 버전 기준이다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[두 보드 변경점](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../../docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

ESP32 70회차 산출물은 `~/.cache/tmr/esp32_wifi_link/build/`에 있다. 프로젝트 내부 `build/`에는 구버전이 남아 있다. USB 장치 번호는 재연결 때 바뀔 수 있다. 일반 주행·Nav2 명령을 실제 보드에 전송하는 단계는 보류한다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 후진 탐색 화면과 수신 기록

사용자가 두 프로젝트를 빌드하고 두 보드에 54회차를 설치했다. ESP32 화면 21,454바이트가 빌드와 일치했다. SEEK와 SSTEP은 후진·한쪽·40~100‰·간격 1로 제한된다. pv_state의 miss에는 완료한 단계의 미출발 이력이 남는다. 전진 왼쪽과 후진 오른쪽 연속 감속은 보드가 중단과 정지를 확인했지만 화면에는 ‘결과 미확인’이 떴다. PC에서 거절 응답과 종료 상태의 순서를 바꿔 같은 문구를 재현했다. 실제 조종 탭의 응답 순서는 미확정이다.

[실측 비교 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 좌우 선택과 재출발

실제 PWM 시험판이다. 상한 100‰, 양쪽·왼쪽·오른쪽 선택, 단계별 감소를 지원한다. 사용자 빌드와 제공 화면 18,529바이트가 일치했다. VS Code 렌치 출력 경로는 §~/.cache/tmr/esp32_wifi_link/build§다.

다음 화면은 페이지를 다시 불러온다. 연결 종료 시 자동 재개하지 않는다. 일반 TEL 수신과 시험 상태를 별도로 본다. 현재 일반 조종은 사용할 수 없다.

[검증 55](../../docs/verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

## 12/16 · SENSOR-LINK-52 공중 듀티 시험

**실제 PWM이 활성화돼 있다.** 일반 조종과 첫 계산 전용 안내는 이전 버전의 기록이다. 시험 상한은 100‰(10%)다. 공중 전진에서 연속 감소 100→60‰와 정지 후 재출발 60~75‰를 확인했다. 02시 13분에 USB 인식과 플래시가 복구됐다. 현재 ESP32는 `/dev/ttyACM1`, STM32는 `/dev/ttyACM0`다. 재연결 시에는 VS Code의 ESP32 `by-id` 경로를 우선한다. [시험 기록과 빌드 경로](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/README.md)

02시 25분 설치한 [17,400바이트 화면](../../assets/logs/sensor_design/2026-12-16_sensor_link_52/finish_served.txt)은 전환 수와 최종 판정을 구분한다. 마지막 유지·해제 응답과 별도 PASS, 좌우 출력 및 속도 0을 대조한다. 시험 종료 후 도착한 요청은 계속 거절한다. PC에서 83건을 확인했다. 실제 종료 화면 대조는 다음 공중 후진 시험에 남아 있다.

현재 노트북에서 VS Code 렌치는 `~/.cache/tmr/esp32_wifi_link/build`에 출력한다. 같은 폴더를 쓰는 ESP-IDF 터미널 빌드 명령은 `idf.py -B "$HOME/.cache/tmr/esp32_wifi_link/build" build`다. 프로젝트 안의 `build/`에는 이전 화면이 남아 있다.

## 12/15 · 저속 시험 화면 빌드 완료

현재 저장본은 PAGE에 정지 출발·출력 하향 선택을 추가했다. 브라우저에서 JS를 실행하고 기존 ESP32 제어권 검사와 UART를 사용한다. 새 화면은 **플래시 전**이다. 실물에서 확인한 기존 WASD·곡선 키와 구분한다.

VS Code 빌드 버튼이 Ninja를 찾지 못했을 때 `ESP-IDF: Select Current ESP-IDF Version`에서 `v6.0.2`를 다시 선택해 복구했다. [저장본·빌드 근거](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md#ninja) · [재개 조건](../../docs/handoff/CURRENT_SESSION_CONTEXT.md)

## 12/14 · 무선 조종과 센서 통합

같은 조종 창에서 WASD와 Q·E·Z·C를 사용한다. 상태는 WebSocket, C1은 HTTP로 받는다. 두 상태 연결을 함께 읽는 방법은 [PC 모의 검증](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/README.md) 뒤 [실물 3,056쌍](../../assets/logs/sensor_design/2026-12-14_sensor_link_21/README.md)으로 대조했다. 실물 주행의 [정지 후 공백](../../docs/verification/53_Room_Map_and_WiFi_2026-12-14_ko.md)과 키 반복 중단을 구분한다.

[저장된 설정](main/wifi_link_main.c#L3150-L3164)은 모드 3, STM UART 활성이다. C1의 UART2와 STM32의 UART1을 구분한다. Wi-Fi는 매 회전 송신 설정이며 실제 발행률은 회차별로 다르다. 비공개 접속 설정은 저장소에서 제외한다.

| 모드 | 용도 | 적용 범위 |
| --- | --- | --- |
| 3, STM UART 1 | 공유기에서 대시보드와 STM 상태 수신 | 12/14 조종과 매 회전 C1 요청, 무선 EKF 동시 기록 |
| 3, STM UART 0 | MONITOR 수신 전용 화면 | C1 스캔과 대시보드 측정 |
| 2 / 1 / 0 | Wi-Fi 스캔 전용 / USB 스캔 / 이전 제어 앱 | 이전 검증 조건을 해당 날짜와 함께 확인 |

[연결과 실측](../../docs/verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md) · [WASD 모의시험](../tests/wifi_wasd_ko.md)

## 12/12 첫 C1 스캔 전용 모드 이력

당시의 `C1_INFO_BENCH_MODE=2`는 C1 전용 UART2(460800 bit/s, TX GPIO16, RX GPIO15)를 사용한다. STM32 제어 UART와 구동 명령 처리기는 시작하지 않는다. 공유기 사용 시 비공개 `main/wifi_link_config.h`에 `WIFI_LINK_USE_AP=0`과 해당 네트워크 접속 정보를 지정한다. 첫 `GET /c1/scan` 요청부터 약 60초간 두 회전당 한 프레임을 보낸다. 새 회차는 ESP 재시작 후 수집한다.

모드 1은 USB 콘솔 스캔 벤치, 모드 0은 아래에 기록된 STM32 제어용 경로다. [12/12 기록](../../docs/progress/2026-12-12_progress.md)

STM32의 UART TEL을 브라우저에 전달하고 PING/DISARM 및 ARM과 방향 CMD를 UART 응답·새 TEL과 연결하는 ESP-IDF 프로젝트다.

## 주행 앱 이력 · 2026-10-24

**후속 적용 확인:** 사용자 ESP 플래시 성공, 새 UI ARM0→DISARM 정상·배터리 단독 보고를 받았다. [새 화면/실물 영상](../../assets/logs/wifi_link/2026-10-24_demo_run01/README.md)에서6개 구동 구간과 마지막 DISARM1512 OK·IDLE/DISARMED/출력0을 확인했다. 아래 보드 적용 대기는 구현 당시 이력이다. 이번 실행 이미지 해시/원본 TEL 로그는 미확보다.

**로컬 UI 보완·보드 적용 대기:** [실제 PAGE 표시 재점검](../../assets/logs/wifi_link/2026-10-24_browser_dashboard_review/README.md)으로 좌우 PWM%/CPS/count 요약, 십자 방향 버튼, 큰 DISARM, 지연·FAULT 표시와 접이식 JSON을 추가했다. PC105검사와 Chrome4너비 검사 PASS. 기존 제어 코드/제한은 동일하며 새 빌드·플래시는 사용자 수행 대기다. 아래 통신 시간/해시와 “새 펌웨어 없음”은 UI 수정 전 관측 이력이다.

[운용·재현 절차](../../docs/handoff/CURRENT_MVP_OPERATION_RUNBOOK_ko.md)에 배터리 단독 전원·UART/구동 연결·펌웨어 기준과 시작~종료/복구 순서를 모았다. v5.2 실제 IDLE/속도0/전진 계측은 [3조건 비교](../../assets/logs/wifi_link/2026-10-24_handler_timing_air_forward_run01/README.md)에 완료했다. 원인OPEN/전체 인수 미완료, 새 펌웨어/빌드·플래시는 없다. 아래10/23 전원 관측은 이전 회차다. 후속 11/5 외부 계측 회차에서는 전원 분리 완료를 사용자가 보고했다. [해당 관측](../../assets/logs/mvp_measurements/2026-11-05_external_current_temperature_air_run01/README.md). 새 전압·보드 이미지 해시 검증과 구분한다.

지상1m 실제/추정·오차 기록 범위 PASS. run03/04 사용자 실측1002mm에 평균1002.640333/1000.953333mm, 종료 DISARM OK·IDLE·정지 TEL을 확인했다. PC 관찰기v5.1은 재접속/실제 송신/수동 클릭/focus loss를 추적하며 MCU코드/빌드·플래시 변경은 없다. run02의 간헐 DISARM/UI 원인은 OPEN, 전체 인수는 미완료다. [최신 판정](../../docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md#2026-10-23-지상-1m-결과와-잔여-인수-대조), [관찰기](../../assets/logs/wifi_link/2026-10-23_ground_distance_preparation/console_encoder_observe_1m.js). 기존k/cap/gain 유지, 외부 온도는 후속 미실시다.

**최신 전원 재설정 후 관측:** 전원 재설정 후 두 보드 연결 전압5.02V, 로봇 최종 실측 중량3.25kg(사용자 보고). 새 로그153.124초/전·후진·좌우회전16개 비영 명령 구간에서 집중·버튼 유지 중 지연성 DISARM0건, TEL 최대126.3ms(비영 명령120ms), 제어 상태 최대80.1ms다. 이전 전진/좌회전 정지 근처 TEL287.9/219.2ms보다 긴 공백이 줄었지만 재부팅도 동반되어 전압 인과관계는 OPEN이다. MCU 소스/제한값·빌드/플래시 변경 없음. 전체 인수와 별개다.

### 10/21 공중 거리 — 당시 이력

10/21 공중 목표 거리5·10·15cm의 단일 회차 실측을 마감했다. 좌/우 실측은5cm=52/52mm, 10cm=102/101~102mm, 15cm=151~152/151~152mm다. 10·15cm JSON에서 목표 도달→DISARMED·요청/PWM/CPS0·drop/err0과 정지 후 count 유지를 확인했다. 20cm는 사용자 요청으로 미실시다. 현재 k=1687/19500mm/count와 출력/gain을 유지한다. 반복 정밀도·지상 차체 거리/직진성·외부 온도·전체 MVP 수용은 미완료다. 10/20 공중 UART 단절/timeout 정지·복구 기능 근거는 보존하며, 이번 거리 변경 후 실행 이미지 신원/변경 영향은 별도로 연결한다. [10/21 기록](../../docs/progress/2026-10-21_progress.md).

PAGE는 넓은 화면2열/900px 이하1열이며 전체 거리 JSON 복사와 HTTP 대체 복사·수동 선택을 지원한다. 기록은 페이지 메모리에 있어 새로고침 전에 보관한다. 거리 버튼은 hold-to-run이고 ARM 전 목표 선택·post-ARM 정지 기준점·좌우 독립 출력 차단·도달 후 DISARM을 사용한다. 20cm 입력/PC 검사는 유지하지만 이번 실물 회차는 미실시다.

### 10/18 기본 주행 이력

배터리 단독 지상에서 브라우저→ESP→STM 경로의 전·후진·양방향 회전·놓음/DISARM 정지를 확인했다. 현재 ZERO_ONLY=0U·UART 시험 mode0, 일반 PWM cap150‰/순수 회전200‰, STM 직진 왼쪽 gain960/930이다. [최종 주행 회차](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json), [진행 기록](../../docs/progress/2026-10-18_progress.md). 전체 MVP·정밀 속도/거리·모든 오류/물리 안전 수용은 별도다.

현재 WS 상태50ms·브라우저 CMD80ms(새 ticket/ACK 등 조건 충족 시), STA WIFI_PS_NONE으로 동작한다. 과거 간헐 정지에는 TEL freshness/SOURCE timeout과 구 ESP±150 이미지가 ±200을 거부한 별개 사례가 있었다. 후속 비재현 회차로 영구 신뢰성을 주장하지 않는다. 제어 TEL250ms·SOURCE200ms·STM300ms 제한은 유지했다.

## 데이터 흐름과 조건

```text
STM UART TEL → ESP RX 파싱 → mutex snapshot → HTTP 작업 → WebSocket → 브라우저
PING → 요청 큐 → UART 태스크 → PONG → 요청자별 결과
ARM/CMD → 형식·ticket·owner·상태 검사 → executor → UART 태스크 → ACK/TEL
DISARM/취소 → 제어 허가와 미송신 입력 폐기 → DISARM → ACK와 새 정지 TEL
```

- ESP GPIO17 TX→STM PA10 RX, STM PA9 TX→ESP GPIO18 RX, 공통 GND, 115200/8N1.
- STM TEL 목표100ms·WS 상태 목표50ms, 제어 처리 목표20ms. 표시 stale500ms와 제어용 TEL age250ms는 구분한다.
- ARM→zero CMD ACK와 새 일치 TEL→ACTIVE→현재 방향 CMD. ticket150ms·큐50ms·ACK150ms·source200ms 등 서로 다른 기한을 검사한다.
- 브라우저는 ticket 전송 여유50ms와 수동 ARM의 미송신 준비 대기 최대200ms를 사용한다. blur/hidden/끊김은 준비 대기·제어 의도를 취소한다.
- `batt_mv=null`, `battery_available=false`: 배터리 ADC 미구현. CPS는 counts/s다.
- 현재 물리 조건은 [인수인계](../../docs/handoff/CURRENT_SESSION_CONTEXT.md)를 확인한다. W5 종료 때 USB 분리 조건을 이후 시험의 현재 조건으로 사용하지 않는다.

## 경로와 설정

| 경로 | 용도 |
| --- | --- |
| GET `/` | 로봇 상태·PING/ARM 속도0/DISARM 버튼·결과·제어 상태 |
| GET `/api/status` | STM 상태 JSON 개별 조회 |
| `/ws` | 상태·notice/result·control_state 수신, HELLO 및 명령 입력 |

HELLO는 연결 등록이며 UART 명령이 아니다. PING/DISARM은 boot_id·request_id를 사용하고, ARM은 ticket, CMD는 control_id·ticket·vx_mmps/w_mradps 필드를 추가한다. 접수 성공은 실행 완료가 아니다. DISARM OK는 ACK뿐 아니라 새 비무장/출력0 TEL까지 확인한 결과다.

정확한 형식·타이밍·취소 경계는 [실제 main](main/wifi_link_main.c), [검사 안내](../tests/README.md), [교과서](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/README.md)를 참조한다.

`main/wifi_link_config.h`에서 AP/STA를 선택한다. 개인 header는 Git에서 제외하며
[설정 예시](main/wifi_link_config.h.example)를 참고한다. 공유기 STA 주소는 DHCP 할당 로그로 확인한다.

`sdkconfig.defaults`의 `CONFIG_HTTPD_WS_SUPPORT=y`와 `main/CMakeLists.txt`의
`esp_driver_uart`를 포함한 의존성 선언이 필요하다. 기존 `sdkconfig`에도 WS 옵션이 적용돼 있어야 한다.
USB 보조 콘솔 설정을 사용하며 USB 포트/COM 번호는 실제 장치에 맞춘다.

## 빌드·검사

VS Code에서 **이 폴더 `esp32_wifi_link`**를 ESP-IDF 프로젝트로 열고 ESP32-S3 target으로 빌드한다.
ESP-IDF 환경이 활성화된 터미널에서는 이 폴더에서 실행한다.

```powershell
idf.py build
idf.py -p COM번호 flash monitor
```

`COM번호`는 실제 장치 포트로 바꾼다. 코드 입력·보드 빌드·플래시는 사용자가 수행한다.
마감 PC 검사는 mode0 core14·mode1 추가3·기존 회귀59, adapter 각6·기존 C42, PAGE67과 C 초기화/반례 검사를 구분한다. [현재 검사 근거](../../assets/logs/wifi_link/2026-10-18_manual_drive_closeout_pc_review/esp_main.json)와 사용자 보드 관측은 별도 증거다.
모듈별 PC 검사·사용자 빌드 성공을 전체 구동 안전으로 확대하지 않는다.
[검사 안내](../tests/README.md)와 [다음 인수인계](../../docs/handoff/CURRENT_SESSION_CONTEXT.md)를 따른다.
새 시험의 원본 로그·화면·빌드/플래시 식별값은 [증거 보존 절차](../../docs/verification/EVIDENCE_CAPTURE_GUIDE_ko.md)를 따른다.

## 이전 단계와 남은 범위

- [단계별 학습 예제](../esp32_examples/README.md): 10/6 HTTP·두 탭 WebSocket 실행 확인 뒤 실제 앱으로 전환했다.
- [10/1 AP HTTP 기록](../../docs/progress/2026-10-01_progress.md), [10/2 최초 STA 연결](../../docs/progress/2026-10-02_progress.md): 당시 학습·접속 이력.
- [HTTP 입력 안내](../../docs/plans/2026-10-01_ESP_Standalone_WiFi_HTTP_Code_Guide_ko.md)와 [ESP 단독 WS 입력 안내](../../docs/plans/2026-10-02_ESP_Standalone_WebSocket_Code_Guide_ko.md)는 이전 단계 코드다. 현재 실행 소스의 대체본으로 사용하지 않는다.
- [기존 UART bridge](../esp32_uart_bridge/README.md)는 별도 프로젝트다. 그 수동 모터 시험 hook을 이 앱의 실행 상태로 해석하지 않는다.

ARM/CMD nonzero 통합과 NZ-01~04 모터 분리 검증을 마쳤다. [초기 계약](../../docs/plans/2026-10-10_WiFi_ARM_CMD_Control_Contract_ko.md)의
전체 AC-H/B/S 수용은 PC·보드·출력 근거를 나누어 미완료 항목만 이어간다.
PING/DISARM의 비구동 PASS와 모듈 PC 검사·빌드 성공을 구동 허가로 쓰지 않는다.
리셋 순간 UART err 증가의 전기 원인·간헐 통신 지연/UI 원인은OPEN이다.10/20 전용 통신 유실/timeout 정지·복구와10/23 지상1m 거리 기록은 해당 기능 범위 완료다. 외부 온도는 후속 DEFERRED/NOT_RUN, 정량 전류/전압 ADC와 자동 저전압 정지도 후속이다. 전체 인수 판정과 구분한다.
