# DV1 · ROS 2 단독 카펫 우회전 1차 · 첫 속도 명령 거절

2026-12-31 KST · [통합 기록과 PC 로그](capture.zip) · [오프라인 판독기](review.py) · [직전 속도 0 인계](../ros2_handoff_03/README.md)

**사용자는 움직임이 없었다고 보고했다.** 시작 승인은 받았지만 ESP32가 첫 속도 요청을 `owner`로 거절했다. ESP32에서 STM32로 넘어간 SET은 0건이다. STM32의 목표 접수·적용은 0/0, PWM 시작·종료 시각과 PI 갱신 횟수는 모두 0이다. 카펫에서의 회전 성능은 평가할 수 없다.

## 조건과 근거

- STM32 `744dc870`, ESP32 `32eed90d`, [PC 단독 우회전 도구](../../../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_turn.py) `014e9ad5`. USB 전원과 카펫 조건, ESP 시험 탭 종료를 사용자가 확인했다. PC에서 누르는 동안 한 번만 요청하도록 승인받았다. 추가 시도는 없었다.
- 04시 03분 43초에 PC에서 마우스 입력 1건. 로컬 ROS 2의 첫 0 표본 다음 각속도 −0.39 rad/s를 좌 +500·우 −500 CPS로 변환했다. 지면 PI, 2초, 기동 15% 250 ms, 상한 18%, 직접 FF 15%, Kp 0.1, Ki 0.2, 기존 적분 한계다.
- ESP32 3929633116, STM32 3618406982, 제어 1, 기준 순번 159952274. PC 경과 272 ms에 RUN, 331 ms에 허용 응답, 333 ms에 SET, 401 ms에 거절 응답을 받고 RELEASE를 보냈다. RELEASE는 거절 뒤에 나갔다.

| 무선 기록 번호 | ESP32 시각 (ms) | 관찰 |
|---|---:|---|
| 947 | 23,964 | ROS 2 BEGIN 송신 |
| 948 | 23,987 | STM32의 BEGIN 승인 회신 수신 |
| 949 | 24,020 | 첫 ARMED 상태 보고. STM32 시각 25,934 ms, 명령 나이 2 ms, 엔코더 표본 25,929 ms, 양쪽 PWM·CPS 0 |
| 950 | 24,023 | WebSocket 요청 2에 `owner`, 목표 번호 0. 승인 회신 후 36 ms, 상태 보고 후 3 ms |
| 951 | 24,023 | J7 12.484 V, J8 12.482 V. 직전 K1도 BOTH_HIGH |
| 954~955 | 24,050~24,053 | OUTPUT_OFF·FAULT. STM32 원본의 종료 시각 25,979 ms, 사유 cancel |
| 960 | 24,189 | STOPPED·FAULT, 접수·적용 0/0 |

## 원인 판단

STM32 시계에서 `25934 − 2 = 25932 ms`가 [시작 수락 시각](https://github.com/pr0ved99/TIL/blob/ed789c3f78c393d6ac2216098863589289e1d808/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L186-L198)이다. 엔코더 표본은 그보다 3 ms 앞선다. [표본 채취 시점에 승인 번호 저장](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2599-L2606)과 [TEL 작성](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L725-L765)의 시점이 다르다. STM32는 첫 새 표본을 기다릴 수 있으나 ESP32는 [ARMED에 해당하는 승인 번호](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L95-L115)가 일치해야 제어권을 유지한다.

같은 상대 시각으로 두 보드의 C 코드를 PC에서 실행했다. 승인 전 표본을 실은 첫 TEL을 받자 ESP32가 `link_inputs`로 세션을 닫고 취소와 DISARM을 송신했다. 이어진 SET은 거절됐다. 같은 시각에 승인 후 표본을 실으면 제어권을 유지하고 SET을 전달했다. 실물의 [압축 TEL](../../../../../03_Firmware/esp32_wifi_link/main/bench/track183_history.inc#L35-L43)에는 승인 표식이 없고 150 ms 주기 상태 조회도 이 한 건을 건너뛰었다. 실물에서 확인된 값은 `owner`와 `cancel`이며 내부 `link_inputs`는 시각과 코드, PC 재현에 근거한 판단이다. 두 보드의 시각을 서로 빼지 않았다.

## 기록 범위

프로젝트에서 `python3 -B assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_01/review.py`를 실행한다. 원본 ZIP에서 USB 2,587행, 상태 1,695건, 무선 TEL 2,617건을 다시 읽고 저장한 시험 JSON과 대조한다. 기동 전환 중 04시 03분 17초에 이전 기동의 X,rx 두 건, PC 기록 종료 시 USB 마지막 불완전 행 한 건이 있다. 시험 구간 무선 누락은 0건이다. 04시 05분 13초 양쪽 저전압 복귀 후 마지막 100건 모두 비상정지·양쪽 저전압·좌우 PWM과 CPS 0이었다. 04시 06분 07초 PC 기록을 종료했다. 물리적인 배터리·USB 분리 여부는 이 기록으로 판정하지 않는다.
