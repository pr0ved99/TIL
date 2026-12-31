# 범용 주행 3단계 · 브라우저와 ROS 2가 같은 PI를 쓰는 과정

**현행 코드**　[목표 속도에서 좌우 듀티까지 한 줄씩 읽기](drive_pi_walkthrough.md) · [이전 함수명 찾기](../../TRK183_Drive_Names_ko.md)

**3단계 당시 자료**　[변경 전후 코드 47곳](drive_runtime_changes.md) · [당시 코드 한 줄씩 읽기](drive_runtime_walkthrough.md)

[현재 주행 경로](../../TRK183_Cleanup_Audit_ko.md) · [ROS 2 입력과 PC 검사](../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md) · [전체 계획](../../../05_ROS2_Integration/bench/nav2_first_goal/common_drive.md)

**[12월 31일 종료 회신 순서 수정](drive_off_order.md)**　ROS 2 단독 우회전 3차에서 정기 상태 보고가 종료 사유보다 먼저 도착해 정상 반납에 실패했다. STM32가 이미 확정한 종료 회신은 미완성 SET이 있어도 상태 보고보다 먼저 보내도록 수정했다. PC 검사와 [STM32 빌드·Run 후 통신 확인](../../../assets/logs/sensor_design/2026-12-31_common_drive/off_order_idle/README.md)을 마쳤다. [실물 4차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)에서 종료 회신이 첫 DISARMED보다 122 ms 앞섰고 STOPPED와 정지 표본 두 건도 확인했다. 마지막 SET 거절 뒤에도 수신을 이어가도록 [PC 처리](../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)를 보완했다. [실물 5차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)에서 마지막 SET까지 모두 승인됐고 PC가 LINK_OK를 받았다.

**12월 30일 기준으로 3단계 구현과 두 보드 빌드·설치를 마쳤다.** [설치 후 대기 상태](../../../assets/logs/sensor_design/2026-12-30_common_drive/install_idle/README.md)에서 두 WebSocket 경로의 잠금을 확인했다. 같은 설치판에서 주행과 제어권을 교차 확인하는 4단계는 진행 중이다. [카펫 PI 미기동 분석](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/README.md)에서 STM32 접수 3·적용 0을 확인했다. [4단계에서 목표 갱신과 종료 회신을 수정](target_expiry.md)하고 두 보드 빌드와 PC 검사 469건을 마쳤다. [수정본 설치와 준비 잠금](../../../assets/logs/sensor_design/2026-12-30_common_drive/refresh_idle/README.md)을 확인했다. [카펫 PI 재시험](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_02/README.md)에서 목표 4개를 접수하고 출력 전에 만료했다. 종료 사유 전달·정지 확인과 중단 후 제어권 반납은 확인했다. 이때까지는 정상 주행을 확인하지 못했다.

**12월 31일 후속 변경**　[주행 중 PI 적용과 회신 대기 분리](drive_mailbox.md). 아래 소스 링크는 변경 후 위치로 맞췄다. STM32 Run 후 [카펫 우회전 5차](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_05/README.md)에서 2초 시간 종료와 브라우저 정지 확인·제어권 반납을 확인했다. [브라우저에서 ROS 2로 인계 시도](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff/README.md)에서는 PC의 확인 버튼 유효시간이 먼저 끝났다. 첫 시도 뒤 버튼 수정과 PC 재생을 마쳤다.

**[12월 31일 인계 3차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)**　수정판에서 브라우저 PI 우회전 두 건이 각각 2,000 ms에 TIME_LIMIT·STOPPED로 끝났다. 첫 주행 직후 같은 기동에서 ROS 2가 제어 번호 2를 받아 좌우 0 한 건을 보냈다. 접수·적용 1/1, LINK_OK·STOPPED·RELEASE와 정지 표본 두 개를 확인했다. 두 번째는 새 기동의 브라우저 주행만 기록했다.

**[12월 31일 인계 2차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_02/README.md)**　브라우저 PI 구동 337 ms 후 목표가 만료됐다. 접수·적용 14번과 STOPPED를 확인했다. ROS 2 명령은 전송하지 않았다. PC 대기 시간은 USB 기록과 연동했다. [STM32 회신 시각 변경과 PC 재생](drive_ack_clock.md)을 마쳤다. 사용자 Debug 빌드와 ARM ELF를 확인했다. [수정판 Run과 USB 준비 잠금](../../../assets/logs/sensor_design/2026-12-31_common_drive/ack_clock_idle/README.md)을 확인했다. ESP32 재기동 뒤 229건 모두 MATCH·비상정지·양쪽 저전압·좌우 0이다.

## 먼저 한 목표를 따라가기

PC 시험에서 브라우저가 왼쪽 +500, 오른쪽 −500 CPS를 요청했다. 다른 세션에서는 ROS 2가 제자리 우회전을 뜻하는 각속도 −0.39 rad/s를 보냈다. PC가 이를 같은 두 목표로 변환했다. 두 시험에서 관측 시각과 엔코더 입력이 같을 때 좌우 PWM 기록은 매 시점 일치했다. 목표 500 CPS를 실제 차체가 유지한다는 뜻까지는 아니다.

~~~text
브라우저 /ws             PI 설정과 G 입력 → 좌우 CPS
ROS 2   /ws/ros2        TwistStamped → PC 변환 → 좌우 CPS
                    ↓ 한 번에 한 연결만 허용
ESP32                   BEGIN → SET → SET … → END
                    ↓ USART1                  ↑ FEEDBACK
STM32                   목표 채택 → 기존 PI 계산 → 출력 검사 → PWM
~~~

| 읽을 순서 | 실행 위치 | 확인할 내용 |
|---|---|---|
| 1 | [브라우저 시작](../../esp32_wifi_link/main/ui/track_control_page.inc#L358-L368), [목표 갱신](../../esp32_wifi_link/main/ui/track_control_page.inc#L340-L346), [ROS 2](../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.py) | 브라우저는 PI에서 DV1을 쓴다. 수동 PWM·P에는 기존 TX1을 쓴다. ROS 2는 처음에 새 시각의 0 입력을 요구한다. |
| 2 | [시작과 권한 확인](../../esp32_wifi_link/main/bench/drive_input.inc#L64-L98), [목표 수락](../../esp32_wifi_link/main/bench/drive_input.inc#L34-L63) | 연결 주소, 보드 두 개의 기동 번호, 요청 순서, 소유권과 표를 검사한다. S41의 DV1 표시와 기존 보드 대조가 모두 있어야 새 세션을 연다. |
| 3 | [BEGIN 송신](../../esp32_wifi_link/main/bench/drive_begin_tx.inc#L62-L113), [SET·END 송신](../../esp32_wifi_link/main/bench/drive_exchange.inc#L62-L130) | 기동 출력·시간, 게인·FF·적분 한계·상한은 BEGIN에서 고정한다. 첫 A가 와야 SET을 보낸다. 다음에는 최신 속도 한 쌍만 갱신한다. |
| 4 | [STM32 SET 검사](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L245) | 마지막 A, 목표 순번, 세션과 잔여 시간을 대조한다. 통과한 목표만 접수한다. 수신 함수는 비영 PWM을 쓰지 않는다. |
| 5 | [방향 준비](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L316), [좌우 출력 계산](../../stm32_uart_mvp/Core/Src/track_controller.inc#L148-L163), [한쪽 PI](../../stm32_uart_mvp/Core/Src/track_controller.inc#L70-L99), [최종 출력](../../stm32_uart_mvp/Core/Src/drive_supervisor.inc#L374) | 출발할 때 0 출력과 현재 세션의 정지 표본을 확인하고 방향을 설정한다. 400 ms 대기 후 기동 출력을 쓰고 완전한 속도 구간부터 기존 PI를 사용한다. |
| 6 | [STM32 회신 준비와 송신 확인](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L30-L70), [ESP32 확인](../../esp32_wifi_link/main/bench/drive_exchange.inc#L3-L57) | 직접 응답 A와 이후 상태 알림 E를 구분한다. 정지 보고와 TEL 두 건이 일치해야 다음 연결로 넘길 수 있다. |

## 표시를 읽는 법

| 값 | 의미 |
|---|---|
| `pv_ack` | ESP32가 WebSocket 요청을 접수했다. STM32의 적용은 이후에 확인한다. |
| `accepted=18`, `applied=15` | STM32가 18번까지 받았고 마지막으로 적용한 목표는 15번이다. 새 목표가 계산 전에 도착하면 중간 순번은 생략될 수 있다. |
| `APPLIED` | 기동 출력에 반영했거나 PI가 해당 목표를 사용했다. 계산 결과 PWM이 같으면 별도 쓰기 없이 적용으로 기록할 수 있다. |
| `OUTPUT_OFF` | PWM을 껐다. 관성으로 엔코더가 더 변할 수 있다. |
| `STOPPED / NONE` | 양쪽 0 목표로 일시 정지했다. 계속 유효한 같은 세션에서 다음 목표를 받을 수 있다. |
| `STOPPED / RELEASE` | 종료 요청 뒤 STM32가 정지를 확인했다. ESP32는 최신 TEL 두 건도 대조한다. |
| `LINK_OK` · `LINK_ABORTED` | 정지 근거는 확보했다. 어떤 경로로 끝났는지는 정상 종료와 보호 중단으로 구분한다. |
| `LINK_UNCONFIRMED` | 통신이나 정지 증거가 부족하다. 시간 경과만으로 새 소유자를 허용하지 않는다. |

- **방향과 0 목표**　한 축만 0으로 바꾸면 그 축 적분을 지우고 다음 보호된 쓰기에서 끈다. 정지 축을 다시 켜거나 방향을 바꾸면 양쪽을 0으로 내린 뒤 정지를 다시 관측한다. 이때 적분을 초기화한다. 계속 움직이는 곡선 주행에서 축 하나가 0을 통과할 때에도 일시 정지가 생길 수 있다.
- **입력 갱신**　브라우저는 G를 유지하고 직전 요청의 ACK와 새 요청표를 받으면 DV1 목표를 갱신한다. 송신 최소 간격은 3단계 설치판에서 75 ms, 4단계 수정본에서 50 ms다. 실제 간격은 상태와 ACK의 도착 시각에 따라 달라진다. ROS 2는 새 시각의 입력만 사용한다. 이전 목표를 자동으로 반복해 유효시간을 연장하지 않는다.
- **기한**　목표 수명은 200 ms다. 원본의 나이와 표 발행 이후 대기, 전달 지연을 차감한다. STM32는 마지막으로 송신이 승인된 직접 회신 A의 HAL 호출 직전부터 경과를 계산한다. 이 회신의 로컬 대기는 제외하고 송신 처리 시간은 포함한다. 후속 E는 기준을 갱신하지 않는다. 회신 대기는 150 ms, 새 PWM 쓰기 대기는 기존 20 ms다. 시계 여유 2 ms는 설계값이며 실측은 남았다. 전체 시간 제한은 첫 출력 기준이고 일시 정지 후 다시 시작해도 초기화하지 않는다.
- **목표와 실측**　SET은 1 CPS 단위이고 최대 크기 8,000 CPS를 표현한다. 기존 화면의 계획 입력 간격과 ROS 2의 초기 500 CPS 제한은 별도로 유지한다. 실측 속도 절댓값 1,000 CPS 이상 차단과 기존 전압·비상정지·표본·출력 검사를 유지한다. 제어기의 역방향 피드백·무응답 검사는 계속 적용된다.
- **정지**　STM32는 카운트 변화가 없고 속도와 PWM이 0인 속도 구간 두 개를 관측한다. ESP32는 종료 사유가 있는 STOPPED와 같은 기동·요청 번호의 TEL 두 건을 100 ms 간격으로 확인한다. 비상정지 종료에서는 ESTOP_ACTIVE 또는 ESTOP_LATCHED인 FAULT 상태 그대로 정지 확인이 가능하다. 잠금은 해제하지 않는다. ESP32의 종료 사유 수신 후 대기는 1.2초다.
- **기록**　[브라우저 시작 시점](../../esp32_wifi_link/main/ui/track_control_page.inc#L365-L367)과 [종료 시점](../../esp32_wifi_link/main/ui/track_control_page.inc#L450-L464)에 각각 설정 `planWire`와 최종 `feedback`을 남긴다. [PC 무선 판독기](../../../04_PC_Serial_Control/tools/wifi183.py#L163-L221)는 원문 CRC와 신원을 점검해 `events`와 종류별 마지막 `dv1_begin`, `dv1_ws_set`(4단계 수정본), `dv1_set`, `dv1_end`, `dv1_feedback`을 기록한다. 중간 정지와 재기동이 있으면 마지막 TRK183 요약만으로 전체 구간을 판단할 수 없다. 사건 이력과 TEL을 함께 본다. 보호 중단을 뜻하는 FAULT의 세부 원인은 STM32 요약에서 확인한다.

## PC 검증 기록과 남은 일

프로젝트 폴더에서 아래 검사를 실행했다. 전송은 모의 UART, 모터 출력은 모의 레지스터로 대조했다.

~~~sh
python3 -m pytest -q 03_Firmware/tests/track_183 03_Firmware/tests/manual_181 05_ROS2_Integration/bench/nav2_first_goal/test_ros2_drive.py
python3 03_Firmware/tests/common_drive/check_stage2.py --sanitize
python3 03_Firmware/tests/common_drive/check_owner.py --sanitize
python3 03_Firmware/tests/common_drive/check_drive_link.py
~~~

- **320건 통과**　[새 두 보드 검사](../track_183/test_drive_runtime.py) 29건, [ROS 2 어댑터](../../../05_ROS2_Integration/bench/nav2_first_goal/test_ros2_drive.py) 19건과 TRK183·MAN181 기존 검사 272건이다. 실제 Chromium의 PI 화면에서 G 해제 후 DV1 정지와 설정 저장을 검사했다. 같은 기동에서 브라우저 반납 후 ROS 2가 새 세션을 받았고 다른 연결과 잘못된 CRC는 거절했다.
- **결함을 구분한 과정**　첫 방향 전환 검사에서 모의 엔코더가 반전 뒤에도 이전 방향 카운트를 주었다. 출력 반전을 따라가는 표본으로는 RELEASE, 반대 방향을 계속 주는 표본으로는 STM32의 feedback 차단과 LINK_ABORTED를 각각 확인했다. 비상정지 상태에서 DISARMED만 기다리던 정지 확인도 수정했다.
- **별도 검사**　기존 실험의 337쌍을 다시 변환해 두 CSV가 바이트 단위로 일치했다. 출처·지연 조건별 SET 1,348건, 소유권과 ESP32의 TRK183 기능 켬·끔을 PC에서 검사했다. 이 검사는 위 320건에 합산하지 않았다.
- **설치 후**　사용자가 두 보드 빌드·Run·Flash 성공을 보고했다. 소스는 `249fbff8`이다. PC 무선 판독기 추가 검사 52건과 [설치 후 대기 상태](../../../assets/logs/sensor_design/2026-12-30_common_drive/install_idle/README.md) 대조를 마쳤다. 이후 실물에서 DV1 시작과 SET 세 개 접수까지 확인했다. 당시에는 실제 출력과 정지 확인·제어권 전환이 남아 있었다.
