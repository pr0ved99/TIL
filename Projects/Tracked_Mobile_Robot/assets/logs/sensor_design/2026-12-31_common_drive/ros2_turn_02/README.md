# DV1 · ROS 2 카펫 우회전 2차 · 시작 응답을 받기 전 PC가 취소

2026-12-31 KST · [USB·Wi-Fi·PC 원본](capture.zip) · [오프라인 대조](review.py) · [1차 기록](../ros2_turn_01/README.md) · [STM32 수정판 설치 후 통신](../arm_sample_idle/README.md)

**사용자가 버튼을 한 번 눌렀고 움직임이 없었다고 보고했다.** PC는 시작 요청 후 9 ms 만에 한 번 더 들어온 대기 표시를 제어권 변경으로 판단했다. 1 ms 뒤 종료 요청을 보냈다. 첫 속도 목표를 만들지 않았고 좌우 PWM도 0이었다.

## 시험 범위

STM32 `fc72ae02`, ESP32 `32eed90d`, PC [우회전 창](../../../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_turn.py) `014e9ad5`, [Drive](../../../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.py) `a91322f0` 기준이다. 카펫에서 좌 +500·우 −500 CPS, 기동·FF 15%, 기동 250 ms, 상한 18%, Kp 0.1, Ki 0.2, PI 2초를 요청하려 했다. PC의 ROS 표본은 준비용 0 한 건뿐이었다. 재시도하지 않았다.

## 어떤 순서로 멈췄나

PC 기록의 기준은 04시 24분 07.699초다. ESP32 기동 번호는 2638658455, STM32는 4215440655다.

| PC 경과 | PC에서 기록한 사건 |
|---:|---|
| 68 ms | HELLO 송신 |
| 188 ms | 상태와 WAIT. 세션 1, 소유자 0, 시작 티켓 1, 정지 |
| 189 ms | 새 0 표본으로 DV1_RUN 1번 송신 |
| 198 ms | 같은 두 보드와 세션. 상태와 WAIT, 소유자 0, 선택 0, 좌우 PWM·CPS 0, k44=0, wait44=true |
| 199 ms | RELEASE 2번 송신. 그 전에 받은 pv_ack는 0건 |
| 218 ms | PC가 예외 `control changed`를 기록함. 예외 처리 중에 RELEASE를 먼저 보낸다 |

[ESP32의 정기 송신](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L859-L896)은 상태와 제어 화면 정보를 차례로 보낸다. [대기 화면](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L221-L231)은 그 순간 줄 시작 티켓이 없으면 wait44를 표시할 수 있다. 두 번째 상태의 ESP32 시각은 22,189 ms, 무선 이력의 BEGIN 송신 기록은 22,200 ms다. 11 ms는 이 두 기록의 차이다. WAIT 자체의 생성 시각이나 네트워크 편도 지연은 알 수 없다.

무선 이력 878번 BEGIN 뒤 879번 회신 A가 이미 OUTPUT_OFF·FAULT였다. 880번 결과와 USB 원본은 기준 순번 3772662244, 종료 시각 25,815 ms, 사유 cancel, 출력 시작·종료·PI 갱신 모두 0이다. 886번 STOPPED·FAULT의 목표 접수·적용은 0/0이다. WS_SET과 UART SET은 모두 없었다. 이 기동의 TEL 1,444건 중 ARMED 표본이 없어 [첫 상태 보고 수정](../../../../../03_Firmware/tests/common_drive/drive_arm_sample.md)의 실물 효과를 판정할 수 없다.

## 판정 근거와 한계

기존 PC 코드에 수신한 네 메시지를 같은 순서로 넣으면 두 번째 WAIT에서 동일한 예외와 RELEASE가 재현된다. 시작을 신청했을 때부터 PC가 소유자 1을 기대했으나 응답을 받기 전이었다. 1차는 시작 응답을 받은 뒤 첫 속도 명령을 보냈고 ESP32가 거절한 경우다.

프로젝트 루트에서 `python3 -B assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_02/review.py`로 원본을 다시 읽는다. USB 3,303행, 상태 2,170건, 무선 TEL 3,336건이다. USB 첫 CURRENT_ADC 앞에 불완전한 바이트가 붙어 판독 경고가 한 건 있다. 이전 기동에 X,rx 한 건, ESP32 재기동 중 Wi-Fi 요청 시간 초과 여섯 건이 있다. 이번 시험 구간의 무선 누락은 0건이다.

04시 24분 32초 S0 잠금과 전압 하강, 04시 25분 46초 양쪽 저전압 복귀를 기록했다. 마지막 100건은 CANCEL·ESTOP_ACTIVE·양쪽 저전압·좌우 PWM과 CPS 0이었다. 04시 26분 10초 PC 기록기를 종료했다. 실제 커넥터 분리 여부는 이 자료로 판단하지 않는다.
