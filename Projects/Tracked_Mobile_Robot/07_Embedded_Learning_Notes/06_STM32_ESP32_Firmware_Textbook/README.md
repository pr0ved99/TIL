# STM32·ESP32 로봇 펌웨어 교과서

**12/27 · [검증 67](../../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　[C-64 정지 판단](../../03_Firmware/tests/air_stop_c64/README.md) → [C-67 전송·거부 사유](../../03_Firmware/tests/air_start_c67/README.md) → [C-69 사용자 관찰과 정지 표본](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c69/README.md) 순으로 읽는다.

## 12/24 · C-48 설치판을 읽는 순서

[STM32의 INT·RST 처리](../../03_Firmware/tests/imu_c45/README.md) → [ESP32 정지 회신](../../03_Firmware/tests/history_c47/README.md) → [C-48 선택과 구동 조건](../../03_Firmware/tests/air_drive_c48/README.md) → [C-49b 실측](../../docs/verification/65_RevA3_C49_2026-12-24_ko.md). 이전 회차 교재는 해당 버전 기준으로 읽는다.

## 12/21 · 159 화면 코드로 따라가는 좌회전 한 건

159 화면에서 고른 출발 보정 A가 STM32의 첫 PI 계산으로 이어지는 경로와 종료 후 저장 파일을 대조한다. 아래의 회차별 교재와 PDF는 해당 버전을 설명한다.

[159 구현](../../assets/logs/sensor_design/2026-12-21_sensor_link_159/README.md) · [판독 코드](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/analyze.py) · [실측 10건](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [소스 위치와 원본](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md) · [실측 그래프 PDF](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf)

104회차 전용 메뉴에서 STM32가 왼쪽 목표를 500 CPS로 두고 오른쪽 목표만 보정마다 15씩 320까지 낮춘다. ESP32는 목표와 순번을 대조한다. 105회차는 공중 전진 5초, 9% 출발, 10% 상한으로 47회 보고와 정지 확인을 마쳤다. 70회차 설명·비교 PDF와 PC 검사 결과는 당시 버전 기준이다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[노션 교과서 · 같은 목표인데 왜 좌우 PWM은 다를까?](https://app.notion.com/p/438a7326f87b81dea5e3dfcc9f6ad3ec)

[두 보드 변경점](Speed_Control_70_ko.md) · [비교 PDF](Speed_70_ko.pdf) · [검증 57](../../docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 첫 요청과 첫 회전 구별하기

판정 그림은 −40‰에서 요청을 시작해 −56‰부터 회전하도록 설정한 모의 예시다. 실측 비교표에서는 매번 정지 후 재출발할 때와 계속 회전할 때의 마지막 성공 듀티를 비교한다.

[실측 비교 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 같은 65‰로 어느 쪽이 더 빨랐을까?

후진을 유지할 때 왼쪽 220, 오른쪽 270 CPS였다. 속도 차이는 +50 CPS다. 매번 멈춰서 다시 출발하면 왼쪽 56‰, 오른쪽 60‰까지 출발했다. 한쪽이 빨리 돈다는 관찰만으로 출발 출력을 정하면 안 되는 이유다.

1. PDF에서 전진과 후진 곡선이 교차하는 구간을 찾아본다.
2. [오른쪽 정지 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/stop.csv)에서 14번 PWM이 0일 때 CPS가 바로 0인지 확인한다.
3. [판정 코드](../../03_Firmware/stm32_uart_mvp/Core/Src/duty_trial.c)에서 §no_start§와 §stopped§가 갈리는 조건을 설명해 본다.

기존 Sensor_Link 교재와 HTML은 당시 무구동 실습을 보존한다.

[검증 55](../../docs/verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](Duty_53_ko.pdf)

## 12/15 보충 실습 · 같은 50 mm/s에서 무엇이 달라질까?

[회전 유지 그래프](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png) · [조종 화면](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [코드](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/low_speed.js)

| 읽을 질문 | 찾아볼 근거 |
|---|---|
| 처음부터 50과 100에서 50으로 내린 경우의 차이는? | 출발과 회전 유지다. 같은 듀티에서도 시작할 때의 마찰 조건이 다르다. |
| 왜 ESP32 파일에 JS가 있을까? | ESP32가 PAGE를 제공한다. 브라우저가 키와 상태를 보고 요청을 만든다. ESP32가 권한을 확인한 뒤 STM32에 보낸다. |
| PWM이 0이면 어디까지 알 수 있을까? | 명령·응답과 보고된 출력까지 확인할 수 있다. 실제 정지는 엔코더와 차체 관찰을 대조한다. |

[35회차 PC 시험](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)에서 오류 사례 한 줄을 골라 어떤 조건이 시험을 중단시켰는지 확인한다. 빌드한 저속 화면의 실물 시험은 남아 있다.

## 12/14 보충 실습 · 두 연결과 한 개의 센서 표본

[그림 2쪽](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/TMR_WiFi_AMCL_ko.pdf) · [재현 절차와 코드](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/README.md)　두 경로에서 온 동일 상태를 두 번 적분하면 어떻게 될까? 250 ms 제한을 그대로 두고도 한쪽 지연 때 위치를 유지하는 이유를 살펴본다. 이전 PDF는 12/13 무구동 구성의 교재다.

## 12/13 보충 실습 · 센서 한 줄로 읽는 기능과 검증

[그림 교재 PDF · 4쪽](Sensor_Link_ko.pdf) · [오프라인 HTML 실습](Sensor_Link_ko.html) · [노션 풀이와 설명](https://app.notion.com/p/434a7326f87b81afa10ec1511ea67a29)

HTML을 내려받아 브라우저로 열면 로봇 연결 없이 풀 수 있다. 직접 고른 답은 저장하거나 전송하지 않는다.

| 질문 | 기능을 찾을 파일 | 검증 근거 |
| --- | --- | --- |
| 센서 값은 왜 두 포트로 갈까? | [STM32의 같은 한 줄이 갈라지는 곳](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L608-L635) | [비교 스크립트](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/compare.py) |
| TX_OK 뒤에 무엇이 더 필요할까? | [기동 분기](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L744-L852) | [기동 알림과 첫 표본](../../assets/logs/sensor_design/2026-12-12_bno085/ready_cold_usb_run02/uart.log) |
| 왜 상태 일곱 줄 중 네 개만 새 값일까? | [ESP 상태 작성](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L1130-L1164) | [PC 지연 분석](../../assets/logs/sensor_design/2026-12-13_sensor_link_03/timing.py) |
| 바퀴가 멈춰도 모델이 돌아간 이유는? | [필터 입력 선택](../../05_ROS2_Integration/src/tmr_sim/config/ekf.yaml) | [실차 손회전](../../assets/logs/ros2/2026-12-12_chassis_ekf/live_run01/README.md) |

## 10/13 기준 교과서

**[교과서 본문 열기](STM32_ESP32_Firmware_Textbook_ko.md)**

작성 기준: 2026-10-13 작업 트리. 두 보드의 실제 소스를 읽고, 기초에서 현재 구현까지 재구성한 학습서다. 본문 한 파일에 설명·예제·연습 문제·해설·소스 지도를 모았다.

## 이곳에 둔 이유

프로젝트 밖의 [STM32 학습 폴더](../../../../Embedded/STM32/README.md)와 [ESP32-S3 학습 폴더](../../../../Embedded/ESP32-S3/README.md)는 보드별 일반 학습에 적합하다. 이번 책의 중심은 이 로봇의 STM 출력 판단, ESP 중계, 브라우저 제어를 함께 이해하는 것이므로 프로젝트의 기존 학습 노트 아래에 둔다. 외부 학습 폴더에는 이 책의 링크만 추가해 복사본이 갈라지는 것을 피한다.

공식 인터페이스 계약을 대체하는 문서는 아니다. 학습용 단순화, 현재 구현, 아직 없는 기능을 본문에서 구분한다.

<a id="study-route"></a>
## 한 번에 한 단위씩 읽기

본문은 하나의 교과서로 유지하고, 아래 링크로 필요한 부분부터 펼친다. 한 행이 한 학습 단위이며 하루에 여러 행을 끝낼 필요는 없다. 시간보다 **책을 덮고 설명할 수 있는지**를 다음 단위로 넘어가는 기준으로 삼는다.

| 단위 | 이번에 읽을 범위 | 작은 활동 | 끝내도 되는 기준 |
| --- | --- | --- | --- |
| 1 | [0~2장: 전체 그림·빌드·C](STM32_ESP32_Firmware_Textbook_ko.md#ch00) | 예제 01에서 값 복사와 포인터 부분 읽기 | 값 복사와 원본 수정의 차이를 설명한다 |
| 2 | [3~4장: 핀·클록·시간](STM32_ESP32_Firmware_Textbook_ko.md#ch03) | 예제 01 실행, timeout 직전/경계 값 예상 | 주기 실행과 기한 만료를 구분한다 |
| 3 | [5~6장: UART·parser](STM32_ESP32_Firmware_Textbook_ko.md#ch05) | 예제 02에서 분할 수신 추적 | 개행 전 처리하지 않는 이유와 문법/범위 검사를 구분한다 |
| 4 | [7장: STM 상태](STM32_ESP32_Firmware_Textbook_ko.md#ch07) | ARM·CMD·timeout을 종이에 순서대로 적기 | 명령이 없어지면 왜 정지하는지 설명한다 |
| 5 | [8~10장: 출력·엔코더·STM 통합](STM32_ESP32_Firmware_Textbook_ko.md#ch08) | 예제 03의 좌우 출력과 CPS 예상 | PWM 명령과 측정된 속도를 구분한다 |
| 6 | [11~12장: 태스크·웹 통신](STM32_ESP32_Firmware_Textbook_ko.md#ch11) | 브라우저·HTTP 태스크·UART 태스크의 일을 나눠 적기 | `send()`가 STM 처리 완료가 아님을 설명한다 |
| 7 | [13~14장: TEL·요청과 응답](STM32_ESP32_Firmware_Textbook_ko.md#ch13) | 요청→접수→송신→ACK→TEL 그리기 | READY·신선한 TEL·제어 가능을 구분한다 |
| 8 | [연결 수업과 15장: ticket·owner](STM32_ESP32_Firmware_Textbook_ko.md#bridge-control) | 예제 04의 만료 사례만 먼저 읽기 | 일회 제출 기회와 지속 제어권의 차이를 설명한다 |
| 9 | [16장: 제어 상태](STM32_ESP32_Firmware_Textbook_ko.md#ch16) | [예제 04 따라 읽기](examples/README.md#walkthrough04)의 1회차 | CMD ACK 뒤에도 TEL을 기다리는 이유를 설명한다 |
| 10 | [17장: executor와 송신](STM32_ESP32_Firmware_Textbook_ko.md#ch17) | 예제 04 따라 읽기의 2~3회차 | 접수·실제 송신·입력 폐기·정지 확인을 구분한다 |
| 11 | [18장: 브라우저 의도·기한](STM32_ESP32_Firmware_Textbook_ko.md#ch18) | 예제 05 실행, blur 이후 흐름 예상 | 재접속이나 포커스 복귀가 ARM을 대신하지 않는 이유를 설명한다 |
| 12 | [19~20장: 디버깅·재구성](STM32_ESP32_Firmware_Textbook_ko.md#ch19) | 종합 과제 버전 0부터 하나씩 작성 | 막힌 지점을 입력·상태·기한·출력으로 좁힌다 |

예제 실행 방법은 [실습 안내](examples/README.md#run)를 따른다. 예를 들어 `python run_examples.py --lesson 01`은 예제 01만 실행한다. 번호를 생략하면 전체를 실행한다.

### 후반부가 어려울 때

15~18장을 한 번에 읽지 않는다. 먼저 [연결 수업](STM32_ESP32_Firmware_Textbook_ko.md#bridge-control)에서 모듈이 생긴 이유를 이해하고, 16장의 정상 흐름 → 17장의 실행 연결 → 실패·시간 경계 → 18장의 브라우저 순으로 돌아본다. 각 장 시작의 ‘첫 읽기’ 안내가 이번에 집중할 부분을 알려 준다.

모르는 용어는 [본문 부록](STM32_ESP32_Firmware_Textbook_ko.md#appendix)에서 찾는다. 시간 상수를 모두 외우기보다 **어느 사건부터 시간을 재는지**를 먼저 말해 본다.

### 다음에 다시 시작할 때 남길 메모

아래 네 줄만 개인 메모에 남긴다. 예제의 `PASS`는 실행 결과이고, 이해 여부는 별도로 확인한다.

~~~text
마친 단위 / 절:
코드를 보지 않고 설명할 수 있는 것:
아직 헷갈리는 질문 하나:
다음에 펼칠 절 / 실행할 예제:
~~~

## 예제와 기준 소스

- [실행 예제 안내](examples/README.md): 보드 없이 실행하는 C 예제 4개와 JavaScript 예제 1개.
- [분석 기준 소스 목록](source_manifest.json): 파일별 SHA256. 플래시된 바이너리를 식별하는 값은 아니다.
- [기존 함수 지도](../01_Concept_Notes/09_STM32_ESP32_Source_Structure_and_Function_Map_ko.md): 파일을 빨리 찾을 때 참고. 날짜가 다른 설명은 이 책의 기준 소스와 대조한다.

예제 runner는 PC용 실행 파일만 임시 폴더에 만든다. 보드 빌드·플래시·UART·네트워크 접속을 하지 않는다.
