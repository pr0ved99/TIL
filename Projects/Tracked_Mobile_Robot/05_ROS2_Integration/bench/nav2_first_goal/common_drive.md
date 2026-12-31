# 범용 주행 인터페이스 완성 계획

**12월 31일 · 4단계 카펫 우회전 확인 완료**　[9차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)에서 ROS 2 제어 소켓이 끊기자 STM32가 출력을 끄고 정지했다. 차단 후 추가 PWM은 없었다. [실측 17건 대조](../../../assets/logs/sensor_design/2026-12-31_drive_odometry/README.md) 후 [USB 기반 EKF 재생](../../../assets/logs/sensor_design/2026-12-31_drive_ekf/README.md)까지 마쳤다. [영상의 궤도 중앙을 다시 측정](../../../assets/logs/sensor_design/2026-12-31_drive_reference/README.md)해도 2초 우회전의 변위 차이는 약 13 mm다. 현 자료로 차체 원점을 바꾸지 않는다.

**[12월 31일 ROS 2 단독 우회전 8차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_08/README.md)**　최대 5초로 설정하고 1.830초 출력 후 버튼 해제로 종료했다. 실제 정지·재출발 없음과 PC의 LINK_OK·STOPPED·RELEASE를 확인했다.

**[12월 31일 ROS 2 단독 우회전 7차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_07/README.md)**　수정 PC에서 마우스를 놓기 전에 STM32가 왼쪽 속도 0으로 멈췄다. 300 ms 출력 후 FAULT·정지 확인, RELEASE 송신 0건이다. 기동 정지로 분류했다.

**[12월 31일 ROS 2 단독 우회전 6차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_06/README.md)**　짧은 우회전 뒤 정지했고 재출발하지 않았다. 종료 원인이 feedback·FAULT여서 정상 취소 판정은 보류했다. [PC에서 취소 송신을 앞당긴 변경](ros2_drive.md)은 보드 연결 없이 확인했다.

**[12월 31일 ROS 2 단독 우회전 5차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)**　같은 설치판에서 PC가 정상 반납까지 확인했다. 출력은 2초였고 마지막 두 표본은 100 ms 간격으로 좌우 PWM·CPS 모두 0이었다.

**[12월 31일 ROS 2 단독 우회전 4차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)**　2초 출력 뒤 ESP32가 OUTPUT_OFF를 첫 DISARMED보다 122 ms 먼저 받았다. STOPPED와 정지 표본 두 건도 확인했다. PC가 마지막 속도 요청의 거절을 받고 수신을 끝내 [PC 수신 처리](ros2_drive.md)를 수정했다. 4차 자체에는 PC의 LINK_OK가 없다.

**[12월 31일 ROS 2 단독 우회전 3차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_03/README.md)**　첫 속도 접수·적용과 2초 우회전·정지를 확인했다. ESP32가 상태 보고를 종료 회신보다 10 ms 먼저 받아 제어권을 취소했다. [STM32 종료 회신 우선 처리](../../../03_Firmware/tests/common_drive/drive_off_order.md)를 소스에 반영하고 PC에서 확인했다. [STM32 빌드·Run 후 통신 확인](../../../assets/logs/sensor_design/2026-12-31_common_drive/off_order_idle/README.md)에서 MATCH 205건을 확인했다.

**[12월 31일 ROS 2 단독 우회전 2차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_02/README.md)**　PC가 시작 응답 전에 받은 정지 상태 WAIT를 제어권 변경으로 처리했다. 첫 SET 전에 종료를 요청했고 좌우 PWM은 0이었다. [PC 수정과 검사](ros2_drive.md#run-응답-전에-도착하는-화면-정보)에서 같은 대기 상태와 실제 제어권 변경을 구분했다. 두 보드 재설치는 필요 없다. 이 회차에서는 첫 SET을 보내지 않았다.

**[12월 31일 ROS 2 단독 우회전 1차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_01/README.md)**　첫 ARMED 보고에 시작 전 표본이 실렸다. 첫 속도 요청이 거절됐고 모터 출력이 없었다. PC에서 같은 보고 순서로 제어권 종료를 재현했다. [STM32 첫 상태 보고 수정](../../../03_Firmware/tests/common_drive/drive_arm_sample.md) 후 PC 모의 우회전 2초·정지·제어권 반납을 확인했다. [수정판 Run 후 USB 통신](../../../assets/logs/sensor_design/2026-12-31_common_drive/arm_sample_idle/README.md)에서 MATCH 208건을 확인했다. 이때는 저전압 기동 상태만 확인했다.

**12/31 실물 4단계**　[주행 중 PI 계산과 UART 회신 대기 분리](../../../03_Firmware/tests/common_drive/drive_mailbox.md) 후 [브라우저 PI 우회전](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_05/README.md)에서 2초 시간 종료·정지 확인·제어권 반납을 확인했다. [후속 인계 시험](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff/README.md)에서 두 경로의 USB 단독 잠금과 브라우저 우회전·정지를 확인했다. PC 버튼이 약 2초 만에 사라져 ROS 2 요청은 보내지 못했다. 버튼 표시 뒤 5초를 따로 세도록 수정하고 PC 재생까지 마쳤다.

**[12월 31일 인계 3차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)**　수정판에서 브라우저 PI 우회전 두 건이 각각 2,000 ms에 TIME_LIMIT·STOPPED로 끝났다. 첫 주행 직후 같은 기동에서 ROS 2가 제어 번호 2를 받아 좌우 0 한 건을 보냈다. 접수·적용 1/1, LINK_OK·STOPPED·RELEASE와 정지 표본 두 개를 확인했다. 두 번째는 새 기동의 브라우저 주행만 기록했다.

**[12월 31일 인계 2차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_02/README.md)**　브라우저 PI 구동 337 ms 후 목표가 만료됐다. 접수·적용 14번과 STOPPED를 확인했다. ROS 2 명령은 전송하지 않았다. PC 대기 시간은 USB 기록과 연동했다. [STM32 회신 시각 변경과 PC 재생](../../../03_Firmware/tests/common_drive/drive_ack_clock.md)을 마쳤다. 사용자 Debug 빌드와 ARM ELF를 확인했다. [수정판 Run과 USB 준비 잠금](../../../assets/logs/sensor_design/2026-12-31_common_drive/ack_clock_idle/README.md)을 확인했다. ESP32 재기동 뒤 229건 모두 MATCH·비상정지·양쪽 저전압·좌우 0이다.

**12/30 첫 설치 당시**　[DV1 저장본 검사](../../../03_Firmware/tests/common_drive/stage2_check.md)에서 337쌍을 대조했다. [3단계 구현과 검사](../../../03_Firmware/tests/common_drive/drive_runtime.md)에서 브라우저와 [ROS 2 입력](ros2_drive.md)이 같은 PI 계산으로 이어지며 PC 320건을 통과했다. 두 보드 빌드·설치 후 [설치 후 대기 상태](../../../assets/logs/sensor_design/2026-12-30_common_drive/install_idle/README.md)까지 확인했다. [K1 연결 중단과 PC 기록기 수정](../../../assets/logs/sensor_design/2026-12-30_common_drive/k1_stream/README.md) 뒤 100초간 연결을 확인했다. 4단계 실물 주행에는 PC 통합 기록기 한 개와 조작 연결 한 개만 쓴다. 당시에는 브라우저에서 ROS 2로의 제어권 전환을 시험하지 않았다. [카펫 PI 미기동 분석](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_01/README.md)에서 목표 세 개를 접수하고 출력 전에 만료했다. 이때는 브라우저 정지 확인과 반납이 미검증이었다.

**4단계 수정본**　[목표 갱신과 종료 회신 `d28d10d5`](../../../03_Firmware/tests/common_drive/target_expiry.md)에서 브라우저 DV1 최소 간격을 50 ms로 바꾸고, ESP32의 웹 요청 판정과 STM32 종료 사유를 따로 추적한다. PC 검사 469건과 두 보드 빌드를 마쳤다. [수정본 설치와 준비 잠금](../../../assets/logs/sensor_design/2026-12-30_common_drive/refresh_idle/README.md)을 확인했다. [카펫 PI 재시험](../../../assets/logs/sensor_design/2026-12-30_common_drive/browser_pi_02/README.md)에서 목표 4개를 접수하고 출력 전에 만료했다. 종료 사유 전달·정지 확인과 중단 후 제어권 반납은 확인했다. 이때까지는 정상 주행을 확인하지 못했다.

2026-12-29 · **목표는 같은 설치판에서 브라우저 주행을 끝낸 뒤 ROS 2로 제어권을 넘겨도 같은 좌우 목표가 같은 STM32 제어 함수에 들어가는 것이다.** 조작 주체를 바꿀 때 다시 빌드하지 않는다. 두 주체가 동시에 구동할 수는 없다.

```text
TRK183 브라우저 ── 좌우 목표값 ───────────┐
                                          ├→ ESP32 제어권·세션 확인 → USART1 → STM32 제어·보호
ROS 2 → PC에서 차체 속도를 좌우 CPS로 변환 ─┘                         ↓
                                                 적용 목표·실측·출력·종료 사유 회신
```

[기존 시스템 설계](../../../01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md#L318-L354)대로 ESP32가 외부 명령을 받고 STM32가 최종 출력을 결정한다. 첫 공통 경로는 PI 속도 제어로 완성한다. TRK183의 수동 PWM·P, 설정창, JSON과 무선 모니터링은 유지한다. 조이스틱 추가나 별도 게인 튜닝은 이번 범위에서 제외한다.

## 단계와 완료 기준

| 단계 | 구현 | 다음으로 넘어가는 조건 |
|---|---|---|
| 1. 공통 속도 명령의 의미 | PC에서 한 번에 한 주체만 허용한다. 좌우 목표를 부호 있는 정수 CPS 한 쌍으로 갱신한다. | 기존 기록 337개와 기준값이 일치한다. 속도 0에서 다시 움직일 수 있고 종료·만료 뒤에는 이전 명령이 거부된다. **PC 모형 통과** |
| 2. 통신 규격과 PC 변환기 | 설정·목표 갱신·종료·응답의 형식과 단위, 기동 번호와 순번을 정한다. PC에서 ROS 2 속도와 수동 입력을 같은 형식으로 변환한다. | 기록 재생과 모의 수신에서 목표값·취소·만료의 처리 결과가 일치한다. 이전 시험에서 거부된 변경 14개도 목표의 접수와 실제 적용을 구분해 추적한다. **저장본 PC 검사 통과** |
| 3. 두 보드와 브라우저 연결 | ESP32 한 곳에서 제어권을 확인한다. STM32는 공통 목표를 기존 PI 계산에 넣고 적용 순번과 상태를 회신한다. 브라우저의 PI 모드를 같은 경로로 연결한다. | 두 보드의 실제 C 코드를 PC에서 실행해 동일한 초기 상태·센서 입력·명령 시각에서 두 출처의 출력과 정지 결과가 일치한다. 기존 수동 기능과 보호 동작도 통과한다. **PC 대조·두 빌드·설치 완료**. |
| 4. 같은 설치판으로 교차 확인 | 모터 전원 분리 상태에서 명령권과 잠금을 대조한다. 이후 별도 실물 절차로 제어권 전환·저속 주행·정지를 확인한다. | 재설치 없이 브라우저 종료와 양쪽 정지 확인 후 ROS 2가 새 제어권을 얻는다. 실제 방향과 정지, 양쪽 기록이 일치한다. 취소와 연결 유실 후 이전 명령으로 재출발하지 않는다. **두 경로의 잠금, 브라우저 2초 우회전과 정지, 같은 기동에서 ROS 2 속도 0 인계·반납을 확인했다.** 단독 5차의 우회전·정지·정상 반납도 확인했다. 6·7차는 feedback 정지 뒤 추가 PWM이 없었다. 8차에서 RELEASE 종료와 정상 반납을 확인했다. 9차에서 ROS 2 제어 소켓 종료 후 정지와 재출발 없음을 확인했다. 재접속 후 이전 명령 거부는 PC 모형에서 확인했다. |

**범용 인터페이스의 완료 지점은 4단계다.** 첫 Nav2 목표 주행은 그다음 작업이다. 실제 오도메트리·센서 시각·위치 추정과 제한 구역의 정지 여유를 확인하고 짧은 목표를 사용한다. 각 단계에서 미충족 조건이 생기면 그 원인만 해결한다.

## 3단계 연결 순서

[3-1 ESP32 제어권 저장본 확인](../../../03_Firmware/tests/common_drive/owner.md) · [3-1 한 줄씩 해설](../../../03_Firmware/tests/common_drive/owner_walkthrough.md) · [3-2 시작 요청 저장본](../../../03_Firmware/tests/common_drive/drive_link.md) · [3-2 준비 해설](../../../03_Firmware/tests/common_drive/drive_link_walkthrough.md) · [송신 변경](../../../03_Firmware/tests/common_drive/drive_begin_tx.md) · [송신 해설](../../../03_Firmware/tests/common_drive/drive_begin_tx_walkthrough.md)

**3-1**에서는 한 주체의 예약부터 종료 확인까지를 ESP32의 새 헤더에서 처리한다. **3-2**에서 기존 브라우저 시험과 서로 겹치지 않도록 시작 조건을 연결하고 DV1 송신과 회신 기록을 처리한다. **3-3**은 STM32 수신과 기존 PI 입력, **3-4**는 적용·종료 보고, **3-5**는 브라우저의 PI 경로 전환, **3-6**은 두 보드 코드의 PC 대조다. 3-2 첫 응답부터 3-6까지는 위임에 따라 한 번에 반영했다. [줄별 해설](../../../03_Firmware/tests/common_drive/drive_runtime_walkthrough.md)에서 개별 흐름을 따라갈 수 있다.

## 2단계 수정안과 함께 읽는 순서

12월 29일 합의에 따라 한 번에 한 주제만 다룬다. 먼저 현재 함수에서 실제 값 하나를 따라가고, 변경 이유와 선택지를 이야기한다. 합의한 범위만 기존 코드·교체 위치·교체 코드로 작성한다. 사용자가 펌웨어를 입력하고 저장하면 Codex가 저장본과 PC 검사 결과를 확인한 뒤 다음 주제로 넘어간다. PC 변환기와 검사는 Codex가 맡는다.

| 순서 | 함께 정할 내용 | 확인할 예 |
|---|---|---|
| ① 좌우 목표 표현 | CPS 단위, 부호, 한쪽 및 양쪽 0의 의미 | 좌 500·우 497을 보내면 양쪽에서 각각 얼마로 읽는가 |
| ② 시작 설정과 목표 갱신 | 시작할 때 고정할 설정, 매번 보낼 값, 제어권·기동 번호·순번·유효시간 | 새 목표가 도착하면 양쪽 값을 함께 바꾸고 이전 세션의 명령을 거부하는가 |
| ③ 종료와 응답 | 속도 0, 취소, 만료의 차이와 접수·적용·정지 확인의 구분 | 0 이후 새 명령과 취소 후 늦게 도착한 명령이 다르게 처리되는가 |
| ④ PC 변환 대조 | 합의한 형식으로 수동 입력과 ROS 2 기록을 각각 변환해 모의 수신 | 337쌍을 대조하고 기존 변경 폭 검사에서 거부된 14건의 처리 결과를 따로 확인한다. |

이 순서는 검토 순서다. 펌웨어를 네 번 설치하는 일정은 잡지 않는다. 2단계에서는 공통 자료형과 메시지 규격을 다루고, 실제 제어 루프와의 연결 및 두 보드 설치는 3단계로 둔다.

### 목표값과 화면 버튼 간격

[브라우저 `encode()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L153-L161)는 속도를 10으로 나눠 축마다 세 자리로 보낸다. [공통 `trk_decode()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L101-L120)는 V·W 형식의 속도를 10배로 복원한다. [`trk_change_ok()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L150-L161)는 별도로 주행 중 변경 폭을 검사하며 [ESP32](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L293-L297)와 [STM32](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L18-L35) 양쪽에서 호출한다.

[103회차 기준값](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/targets.csv)의 `arrive`·`cancel`·`cancel100`에서 양의 정수 목표를 각각 가장 가까운 10 CPS로 반올림해 봤다. 337쌍 중 307쌍에서 한쪽 이상이 바뀌고, 11쌍에서 서로 다른 좌우 목표가 같아졌다. 예를 들어 500·497은 500·500이 된다. 이는 표현 단위의 영향이며 기존 14건의 변경 폭 거부와는 별개다.

**2-1 자료형 확인**　[공통 목표 `drive_speed_target_t`](../../../03_Firmware/shared/drive_speed_target.h#L6-L10)는 `int16_t left_cps`와 `int16_t right_cps`로 매번 좌우 절대 목표를 함께 담는다. 단위는 1 CPS, 양수는 전진, 음수는 후진이다. 한쪽 0은 해당 축 정지 요청이고 양쪽 0은 유효한 세션을 유지하는 일시 정지 요청이다. [새 헤더 입력 안내](../../../03_Firmware/tests/common_drive/speed_target.md)에 기존 코드와 변경 이유를 정리했다. 저장본의 PC 검사에서 337쌍과 추가 49쌍의 값을 그대로 읽었다. 두 보드의 제어 루프에는 아직 연결하지 않았다.

수동 버튼의 증감 간격은 화면에서 따로 정한다. 기존 세 자리 필드에는 1 CPS 단위로 8,000 CPS를 담을 수 없다. 새 전송 형식은 2-2에서 정한다. 기존 브라우저 입력 간격, PI 계산과 실측 보호 기준은 유지한다.

### 2-2 시작 설정과 목표 갱신

모드는 `BEGIN`에서 한 번 지정한다. [시작 설정 자료형](../../../03_Firmware/shared/drive_start_config.h#L7-L31)에 좌우 기동 듀티·유지 상한·Kp·Ki·FF 선택과 공통 기동 시간·시험 시간 제한·적분 한계를 모았다. [입력 안내와 단위](../../../03_Firmware/tests/common_drive/start_config.md#값을-읽는-법)대로 자동 FF를 선택하면 그 방식은 유지하면서 목표에 따라 기본 듀티가 달라질 수 있다. 첫 공통 경로는 PI로 한정하고 기존 수동 PWM과 P는 TRK183에서 유지한다.

`SET`에서 바꿀 주행 값은 부호 있는 좌우 목표 한 쌍이다. 제어 모드나 설정을 바꾸려면 종료와 정지 확인 후 새로 시작한다. 주행 중 설정 변경을 실제로 거부하는 검사는 이후 수신부에서 구현한다. 새 목표의 유효시간은 200 ms로 정했다. 전송 형식과 지연을 반영하는 방법은 아직 확정하지 않았다.

### 세션과 순번 검토 예시

[현재 브라우저 요청 검사](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L301-L310)는 주행 연결에서 해제 요청을 제외하고 다음 요청 번호가 직전 번호보다 정확히 1 커야 한다. [보드 간 UART](../../../03_Firmware/shared/link44.h#L37-L51)는 두 보드의 기동 번호와 세션 등을 대조하고 별도 전송 번호 `base + index`를 사용한다. [PC 모형](drive_session.py#L40-L70)은 목표 순번이 이전보다 크고 세션·시각·범위 검사를 통과하면 좌우 절대 목표를 함께 교체한다.

| PC 모형에서 받은 순서 | 결과 | 남은 목표 CPS |
|---|---|---|
| 브라우저 세션 1, 순번 1 | 전진 목표 접수 | +300, +300 |
| 같은 세션, 순번 3 | 2번을 기다리지 않고 일시 정지 요청 접수 | 0, 0 |
| 뒤늦은 2번과 중복 3번 | 모두 거부, 유효시간 연장 없음 | 0, 0 |
| 종료 후 ROS 2 세션 2를 열고 이전 세션의 4번 수신 | 세션 불일치로 거부 | 0, 0 |
| ROS 2 세션 2, 순번 1 | 새 세션의 첫 목표 접수 | +500, +497 |

위 표는 한 시계를 쓰는 PC 모형에서 관찰한 결과다. 출력·정지·재기동을 실물에서 확인한 결과는 없다.

**2-2 순번 확인**　[저장한 두 판정 함수](../../../03_Firmware/shared/drive_session.h#L27-L47)는 [입력 안내](../../../03_Firmware/tests/common_drive/target_order.md)대로 제어 주체, 두 보드의 기동 번호, 세션 번호가 모두 일치할 때 더 큰 목표 순번을 허용한다. 기존 브라우저 요청과 UART의 전송 순번 검사는 유지한다. [PC 재생 검사](../../../03_Firmware/tests/common_drive/check_target_order.py)에서 좌우 목표 337쌍이 통과했다. 두 함수는 기한과 마지막 순번을 갱신하지 않는다. 다음 논의는 지연된 목표의 유효시간을 두 보드에서 확인하는 방법이다.

### 2-2 목표 유효시간 검토

[PC 모형](drive_session.py#L31-L70)은 새 목표를 검사하기 전에 기존 세션의 기한부터 확인한다. 같은 PC 시계에서 입력 시각에 150 ms를 더해 기한을 구한다. [세 경로](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md)의 337쌍에서 인접한 입력 334구간을 대조했다. 이전 입력 시각부터 다음 목표를 처리할 때까지 가장 긴 간격은 도착 130 ms, 취소 130 ms, `cancel100` 132 ms였다.

[취소 경로의 113번과 115번](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/targets.csv#L328-L329)을 예로 든다. 113번은 5,600 ms에 생겨 5,651 ms에 처리됐고 5,750 ms에 만료된다. 115번의 입력 시각을 5,700 ms로 고정하고 처리 시각만 늦춘 [PC 검사](test_drive_session.py#L52-L74) 결과다.

| 추가 지연 | 115번 처리 시각 | PC 판정 |
|---|---|---|
| 0 ms | 5,732 ms | 좌 500·우 495 CPS 수락, 기한 5,850 ms |
| 17 ms | 5,749 ms | 같은 목표 수락, 기한 5,850 ms 유지 |
| 18 ms | 5,750 ms | 기존 세션 만료, 좌우 목표 0, 같은 세션의 116번도 거부 |

**2-2 유효시간 합의**　[공통 목표 유효시간 입력 안내](../../../03_Firmware/tests/common_drive/target_time.md)에서 원본 목표의 수명을 200 ms로 정했다. 같은 속도를 계속 지시해도 새 입력이 있으면 새 순번을 보낸다. 중계기가 이전 목표를 재전송하거나 통신을 유지하는 것만으로 목표 기한을 늘리지 않는다. [기존 ESP32의 브라우저 입력 200 ms와 STM32의 UART 요청 300 ms](command_path.md#L35-L36)는 그대로 유지한다.

**200 ms 대조**　기존 150 ms 기록과 검사는 보존한다. 새 [PC 검사](../../../03_Firmware/tests/common_drive/check_target_time.py)에서 [저장한 시간 판정 함수](../../../03_Firmware/shared/drive_target_time.h)와 200 ms로 설정한 PC 모형의 목표·남은 시간이 337쌍 모두 일치했다. 같은 113번의 기한은 5,800 ms가 된다. 115번에 67 ms를 추가하면 5,799 ms에 수락해 101 ms가 남고 68 ms를 추가하면 기존 세션이 만료된다. 이 결과는 지연을 주입한 PC 모형의 경계다. Wi-Fi와 UART의 실측 지연은 포함하지 않았다. 서로 다른 보드의 절대 시각을 직접 비교하지 않고 전송 시간의 상한을 구하는 방법은 실제 연결 전에 확인한다.

### 2-3 종료 사유와 응답 상태

[입력 안내](../../../03_Firmware/tests/common_drive/feedback.md) · `END`는 세션과 사유를 담는다. 유효한 종료 요청을 받으면 명령권은 즉시 회수하고, 종료 보고와 대조할 세션 식별자는 별도로 보관한다. 새 제어권은 해당 세션의 정지가 확인되고 기존 준비 조건까지 충족돼야 부여할 수 있다.

STM32가 8번 목표를 접수했지만 7번까지만 적용한 채 종료하면 `accepted_seq=8`, `applied_seq=7`을 보존한다. `OUTPUT_OFF`는 좌우 PWM이 0인 상태다. `STOPPED`가 와도 종료 사유가 `NONE`이면 일시 정지다. [PC 검사](../../../03_Firmware/tests/common_drive/feedback_host.c)에서 [저장한 종료 보고 판정](../../../03_Firmware/shared/drive_feedback.h#L42-L50)을 확인했다. 실제 정지 표본의 수집과 권한 전환은 3단계에서 연결한다.

### 2-4 PC 변환과 기록 재생

**[재생 결과](../../../assets/logs/sensor_design/2026-12-30_common_drive/README.md)**　[변환기](drive_converter.py)는 원래 Twist에서 계산한 좌우 CPS와 직접 입력한 좌우 CPS를 같은 `Target` 형식으로 전달한다. [재생 코드](replay_common_drive.py)에서 337쌍의 목표·순번·남은 시간이 일치했다. 기존 변경 폭 규칙에 걸린 [14건](../../../assets/logs/sensor_design/2026-12-30_common_drive/changes.csv)을 모두 접수했다. 첫 계산이 0 ms일 때 10건을 PI 입력으로 선택했고 4건은 다음 목표로 교체됐다. 취소 대조의 마지막 응답은 접수 130번·적용 128번이다. PC 모형의 선택 결과이며 실제 PWM과 정지는 확인하지 않았다.

### 두 보드의 UART 전송 형식 초안

[형식과 계산 예시](drive_wire.md)에서 공통 PI에 `DV1`을 추가하는 안을 제안했다. `BEGIN`으로 설정을 한 번 보내고 `SET`으로 1 CPS 단위의 좌우 목표를 갱신한다. `END` 뒤에도 `FEEDBACK`으로 출력 차단과 실제 정지 보고를 따로 보낸다. [BEGIN 저장본](../../../03_Firmware/shared/drive_begin.h#L49-L80), [SET 저장본](../../../03_Firmware/shared/drive_set.h#L21-L53), [END 저장본](../../../03_Firmware/shared/drive_end.h#L13-L45), [FEEDBACK 저장본](../../../03_Firmware/shared/drive_feedback_wire.h#L56-L86)을 PC에서 확인했다. 전달 시간 계산은 검토 중이며 실제 두 보드는 기존 TRK183이다.

## 명령 규칙 초안

- **시작**　주행 전 모드·기동·FF·Kp·Ki·출력 상한을 정한다. 새 제어권을 부여하면 좌우 목표는 0이다. 수동과 ROS 2의 제어권은 정지 확인 후에만 교체한다.
- **갱신**　현재 세션과 순번, 유효시간, 좌우 절대 목표를 보낸다. UI의 증감 버튼 단위는 UI에만 둔다. [기존 변경 폭 검사](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L150-L161)와 실제 출력 변화 제한을 분리한다. 기동·감속·방향 변경은 STM32가 처리한다. 방향 전환에는 출력 0과 정지 확인이 필요하다.
- **일시 정지**　좌우 0은 즉시 두 출력을 0으로 만들고 적분과 대기 중인 구동값을 지운다. 유효한 제어권과 새로운 명령이 있어야 재출발할 수 있다. 한쪽만 0이면 해당 축만 정지한다.
- **종료**　G 해제·사용자 종료·목표 취소·완료·통신 만료는 세션을 닫는다. ROS 2 속도 0만으로 목표 취소를 추측하지 않는다. PC가 취소·완료 이벤트를 별도로 전달해야 한다. 뒤늦은 명령이나 재접속만으로 주행을 재개할 수 없다.
- **보호와 회신**　S0·전압·과속·거리·통신 등 기존 보호는 유지한다. 목표 접수, 실제 적용, 출력 차단, 정지 확인을 별도 상태로 남긴다. 회신이 끊기면 정지 미확인으로 표시한다. 정상적인 긴 경로가 현행 거리 제한에 걸리는 문제는 실물 전송 전에 별도로 검토한다.

## 1단계 근거와 한계

[PC 모형](drive_session.py) · [검사](test_drive_session.py) · 커밋 `2a3f412e`. [89회차](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md)의 도착 172건과 취소 두 경로 84·81건에서 선속도·각속도를 좌우 CPS로 환산했다. [103회차의 좌우 기준값](../../../assets/logs/sensor_design/2026-12-18_sensor_link_103/targets.csv)을 수동 직접 입력으로 사용해 337쌍 모두 일치했다. 중복·다른 주체·시각 역행·입력 만료·잘못된 목표·이전 세션도 검사했다.

재생에는 기존 비율 제한 500 CPS와 PC 입력 만료 150 ms를 사용했다. 두 수치는 실물에 새로 설정하지 않았다. PC 모형은 단일 시계와 프로세스 내 세션을 사용한다. 실제 기동 간 구분, 무선 전달 지연, 저속·부호 전환, PI 출력, 실제 정지 검증은 후속 범위다. 기존 [TRK183의 14개 변경 거부](command_path.md#다음-개발에서-재사용할-것)도 아직 보드에 남아 있다.

프로젝트 루트에서 아래 검사를 실행한다. 1단계 53건에 2-2 만료 경계 검사를 추가해 54건 통과했다.

```bash
source /opt/ros/jazzy/setup.bash
cd 05_ROS2_Integration/bench/nav2_first_goal
python3 -B -m unittest discover
```
