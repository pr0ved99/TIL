# DV1 · ROS 2 카펫 우회전 3차

2026-12-31 KST · [USB·Wi-Fi·PC 원본](capture.zip) · [원본 대조](review.py) · [송신 순서 모의 비교](replay_order.py) · [2차 기록](../ros2_turn_02/README.md)

**첫 ROS 2 우회전과 양쪽 정지를 확인했다. 같은 기동에서 제어권을 정상 반납하는 단계는 통과하지 못했다.** 사용자는 차체가 오른쪽으로 돌고 양쪽이 멈췄으며 전원을 종료했다고 보고했다. STM32는 설정한 2초에 PWM을 껐고 이후 정지도 보고했다. ESP32는 출력 종료 회신보다 먼저 도착한 상태 보고를 주행 중 입력 이상으로 판정했다.

## 기동과 구동

- STM32 `fc72ae02`, ESP32 `32eed90d`, [PC 주행 창](../../../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_turn.py)과 [어댑터](../../../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.py) `79e5f725`. 두 보드 펌웨어는 이번 시험 중 변경하지 않았다.
- 구동 전 이전 기동의 마지막 100건은 CANCEL·비상정지·양쪽 저전압·좌우 0이었다. USB 재연결 후 첫 100건은 MATCH·비상정지·양쪽 저전압·좌우 0이었다.
- 04시 37분 02초에 한 번 눌렀다. 주행 기동 번호는 ESP32 4090611525, STM32 4271636778, 제어 1, 기준 순번 1616248017이다. 지면 PI, 각속도 명령 −0.39 rad/s, 좌 +500·우 −500 CPS, 기동·FF 15%, 기동 250 ms, 상한 18%, Kp 0.1, Ki 0.2, 2초다.
- PC 경과 128 ms에 WAIT, 129 ms에 RUN, 196 ms에 승인 응답, 198 ms에 첫 SET을 기록했다. 첫 ARMED 보고의 STM32 시각은 20,342 ms, 엔코더 표본은 20,337 ms였다. 승인 표식은 유효하고 순번은 기준 +1이었다. 1차의 표본 불일치나 2차의 추가 WAIT는 이번에 관측되지 않았다.
- 속도 요청 37건 모두 ESP32가 접수해 UART로 보냈다. STM32가 마지막으로 보고한 접수 순번은 36, 적용 순번은 35다. 37번의 STM32 접수는 확인되지 않는다. 적용 순번은 PI 계산 횟수와 다르다. STM32 원본과 무선 사본 모두 `on=20842,off=22842,reason=time,changes=17`이다. 100 ms 간격의 출력 표본 20건에서 좌 +15.0~+17.9%, 우 −17.4~−15.0%였다.

## 출력을 끌 때 무슨 일이 있었나

ESP32 수신 시각은 같은 ESP32 시계끼리 비교한다. STM32 시각과의 차이를 통신 지연으로 읽지 않는다.

| 무선 순번 | ESP32 시각(ms) | 관측 |
|---:|---:|---|
| 893 | 19,588 | 마지막 SET 37을 송신했다. |
| 895 | 19,629 | STM32 정기 상태 보고 TEL. DISARMED, PWM 0/0. 속도는 +514/−445 CPS이고 엔코더 표본 시각은 출력 종료 2 ms 전이다. |
| 896 | 19,639 | 10 ms 뒤에 같은 요청 순번 1616248053의 OUTPUT_OFF·TIME_LIMIT 회신이 도착했다. |
| 901 | 19,727 | CANCEL. TEL의 마지막 순번이 기준 +4095인 1616252112로 바뀌었다. |
| 913 | 20,027 | STM32 23,242 ms에 좌우 CPS 0, 누적 카운트 +894/−834다. |
| 914 | 20,037 | OUTPUT_OFF 수신 398 ms 뒤 STM32의 STOPPED·TIME_LIMIT가 도착했다. |
| 918 | 20,127 | 직전 TEL 100 ms 뒤에도 좌우 CPS 0, 카운트 동일. 두 TEL 모두 취소 순번이다. |

PC가 마지막으로 받은 상태에서 ESP32 시각은 19,640 ms였다. 바로 이어진 화면 정보에는 `LINK_UNCONFIRMED · OUTPUT_OFF · link_inputs`와 정지 표본 시각 `[0,22842]`가 함께 있다. PC는 이를 받은 뒤 RELEASE 39를 보내고 종료했다. 이 RELEASE가 2초 출력을 끊었다는 근거는 없다.

[ESP32 교환 처리](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L62-L94)는 종료 회신을 받기 전까지 주행 상태를 검사한다. ARMED를 확인한 뒤 DISARMED가 먼저 오면 중단한다. [입력 검사](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L96-L115)도 DISARMED에 속도 값이 남으면 실패한다. [중단 처리](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L32-L48)는 실패를 저장하고 취소를 요청한다. 뒤이어 [종료 회신](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L3-L28)을 받아도 [실패 표시](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_view.inc#L9-L25)가 유지된다. 정상 반납에는 STOPPED와 동일 요청 번호의 새 정지 표본 두 개가 모두 필요하다.

## 원인 대조와 다음 수정 후보

[STM32 송신 선택](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L587-L616)은 수신 중인 줄이나 처리할 바이트가 있으면 DV1 회신을 보류하지만 TEL은 선택할 수 있다. PC에서 마지막 SET을 나눠 보내 이 순서를 재현했다. 실물의 수신 버퍼와 송신 시작 순간은 기록되지 않아 실제 순서가 바뀐 내부 조건은 확정할 수 없다.

같은 제어 코드를 PC의 가상 레지스터로 실행했다. 비교용 임시 복사본은 이미 출력이 꺼졌고 종료 사유가 있는 OUTPUT_OFF만 미완성 수신 중에도 먼저 전송한다. 일반 회신·목표 유효시간·정지 증거 조건은 유지했다.

| PC 모의 조건 | 설치판 코드 | 종료 회신 우선 후보 |
|---|---|---|
| 일반 송수신 | LINK_OK | LINK_OK |
| ESP32 앞에서 종료 회신만 10 ms 늦춤 | link_inputs | link_inputs |
| 마지막 SET 앞 4바이트를 종료 1 ms 전, 나머지를 종료 4 ms 후 전달 | TEL 먼저, link_inputs | OUTPUT_OFF 먼저, LINK_OK |

6건 모두 예상한 결과와 일치하고 출력 구간은 2,000 ms였다. 모의 시각과 명령 횟수는 실측과 다르다. 후보는 STM32가 다음 송신을 고르는 지점에만 영향을 준다. 이미 순서가 뒤집혀 도착하면 ESP32는 계속 실패로 처리한다. 보드 소스와 설치판에는 적용하지 않았다.

## 기록 범위와 재생

- 압축본의 `prior/`는 이전 CANCEL, `drive/`는 재연결부터 마지막 관측, `pc/`는 기록기와 조작창 로그다. USB는 각각 631·3,754표본이다. 04시 36분 42초 재기동 때 K1 줄에 IMU 시작 줄이 이어진 오류 1건이 있다.
- 주행 기동에서 Wi-Fi 수집 시작 전 순번 1~58이 빠졌다. BEGIN 668부터 두 번째 정지 TEL 918까지 251건은 연속이다. 04시 39분 05초 이후 별도 재기동에서 RX 오류 1건과 다음 기동 첫 205건의 누락을 구분했다.
- 04시 38분 26초 저전압 복귀 당시 CANCEL이었다. 04시 39분 전단 전압이 다시 올라가고 두 기동 번호가 바뀐 뒤 후단은 낮게 유지됐다. 추가 구동 명령과 PWM은 없었다. 마지막 100건은 MATCH·비상정지·양쪽 저전압·좌우 0이었다. 이 MATCH는 이전 세션의 반납 증거가 아니다. PC 기록은 04시 41분 28초 종료했다. 이때 OS는 두 USB 장치를 인식했다. 물리적인 USB 분리는 확인하지 않았다.
- 아래 명령은 로봇 프로젝트 루트에서 실행한다. 두 번째 명령은 이 시점의 PC 시험 환경과 로컬 Git의 STM32 소스, 호스트 C 컴파일러가 필요하다. 실물 연결은 사용하지 않는다.

```bash
python3 -B assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_03/review.py
python3 -B -m pytest -q -s -p no:cacheprovider assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_03/replay_order.py
```
