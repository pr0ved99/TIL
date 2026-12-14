# ROOM-02 · 정지 후 Space 해제 추적

2026-12-14 저녁 KST · 실물 주행 기록 재분석과 PC 모의시험

**사용자 설명 반영 · Space 오작동을 뒷받침할 근거가 없다.** 사용자는 여러 동작을 모아 답변했고 Space를 누르면 구동이 차단된다고 설명했다. 기존 해석에서 정지 시작 시각을 Space를 누른 시각으로 간주한 부분을 철회한다. 별도 실물 재시험은 생략한다.

**83.2초의 의미**　STM32가 정지 상태와 ARMED를 함께 보고한 구간이다. 당시 키 입력과 DISARM 송신은 기록하지 않았다. 이 자료로 Space 이후의 경과 시간이나 실제 해제 응답 시간을 구할 수 없다. 아래 PC 모의시험은 각 조건에서 코드가 어떻게 동작하는지 보여 준다.

### 정지와 제어 해제

| 조종 창에서 일어난 일 | 브라우저 | STM32 |
| --- | --- | --- |
| 마지막 방향키를 놓음 | 속도 0을 주기적으로 송신 | 출력 0, **ARMED** |
| Space 또는 Esc를 누름 | 반복 송신 중단, DISARM 요청 | 처리 후 **DISARMED** · DISARM |
| Space를 뗀 이벤트만 받음 | 별도의 해제 요청 없음 | 기존 상태 유지 |
| S0 감지 | 키 입력 여부와 독립 | **FAULT** · ESTOP_ACTIVE |

출력이 0이어도 ARMED에서는 다음 방향키로 조종할 수 있다. [조종 화면 소스](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c)에서 `applyDriveKeys`, `keydown`, `stopLocal`, `controlTick`을 순서대로 보면 두 경로를 구분할 수 있다.

### 실제 ROOM-02의 마지막 83초

[조종 창 원본](../2026-12-14_room_02/run02/browser.ndjson.gz) · [계산](history.py) · [결과](history.json)

| 항목 | 관측 |
| --- | --- |
| 마지막 연속 정지 구간 | 18시 43분 35.194초부터 18시 44분 58.344초까지. STM 시계 기준 83.2초 |
| 새 상태 표본 | 브라우저 1,378행 중 STM 보고 833개. 4,308번부터 5,140번까지 연속 |
| 조종 상태 | 전 구간 ARMED · NONE. ARM 번호 2211420495 고정. 재기동·다시 ARM한 흔적 없음 |
| 마지막 승인 명령 나이 | 0~101 ms. 마지막 명령 번호 2211422895 → 2211423849. 증가량 954로 정확한 송신 횟수는 알 수 없음 |
| 출력과 상태 | 전후진·회전 요청, 양쪽 PWM·CPS, err·drop 모두 0. STM 상태 나이 0~111 ms |
| 18시 44분 58.415초 | FAULT · ESTOP_ACTIVE 도착. 그 전에 DISARMED 표본 없음 |

[STM32 처리](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)에서 승인한 CMD는 `s_last_accepted_cmd_ms`를 갱신한다. 같은 ARM 구간에서 명령 번호가 계속 증가했고 나이가 짧았다. 화면이 멈춘 상태로 과거 값만 보였다는 설명과 맞지 않는다. 주행 중 414 ms 수신 공백과 정지 후 기록기 하나가 끊긴 사건은 [별도 기록](../2026-12-14_room_02/README.md)에 남겼다.

### PC에서 입력과 통신 유실을 분리한 결과

[49회 모의시험](matrix.json) · [재현 코드](host_matrix.py) · [ESP 감시 시간](../../../../03_Firmware/esp32_wifi_link/main/wifi_control_state.h) · [감시 로직](../../../../03_Firmware/esp32_wifi_link/main/wifi_control_state.c)

| 조건 | 횟수 | 결과 |
| --- | ---: | --- |
| 방향키만 해제, Space의 keyup만 전달, 신뢰하지 않는 합성 keydown | 12 | 각각 1.1초 추가 관측. 속도 0 송신 지속, ARMED |
| Space, 정지 중 Space, 반복 입력, 응답 지연, 결과 유실, Esc, 창 포커스 이탈 | 28 | 모두 DISARMED · DISARM. 요청 대기 중인 경우 포함 |
| Space 처리 뒤 DISARM 요청만 제거 | 4 | 142~202 ms 뒤 DISARMED · DISARM. 새 CMD가 끊기면서 ESP 측 200 ms 감시가 작동 |
| Space 처리 직후 모의 UART 차단 | 4 | 225~285 ms 뒤 모의 STM 내부 DISARMED · CMD_TIMEOUT. 마지막 승인 뒤 제한 300 ms |
| 방향키를 놓은 상태로 83.2초 대기 후 Space | 1 | 대기 중 속도 0 CMD 1,040건과 ARMED 유지. Space 처리 후 DISARMED |

시간은 모의 시계에서 시험 사건부터 잰 값이다. 직전 CMD부터 이미 지난 시간에 따라 달라진다. PC 주기와 실제 무선 지연이 달라 1,040과 실물의 번호 증가량 954를 같은 횟수로 취급하지 않는다. 긴 시험에서는 PC 모의 실행 시간과 진단 기록 버퍼만 늘렸다.

### Chrome에서 해제 경로를 한 번에 읽기

[Chrome 기록](chrome.jsonl.gz) · [판정 결과](chrome_results.json) · [PC 실행 코드](chrome_pc.py) · [로컬 서버](loopback.cjs) · [회귀검사](pc_tests.log)

| PC에서 관찰한 사건 | Space | Esc |
| --- | ---: | ---: |
| 키 처리 전후의 반복 송신 의도 | 켜짐 → 꺼짐 | 켜짐 → 꺼짐 |
| 브라우저 DISARM 송신 | 요청 8 | 요청 8 |
| 송신 후 ESP 접수 ACCEPTED · QUEUED | 19.102 ms | 7.690 ms |
| 송신 후 결과 OK | 141.062 ms | 149.685 ms |
| 송신 후 새 상태 DISARMED · DISARM | 182.293 ms | 190.381 ms |
| 결과 seq와 새 상태 last_seq | 109 일치 | 109 일치 |

서로 독립된 PC 세션이다. 22회차에 확인한 [화면 해시](../2026-12-14_sensor_link_22/page.sha256.txt)와 일치하는 HTML을 로컬 Chrome에서 열었다. 키는 Playwright가 입력했고 ESP·STM은 PC용 모의 실행 파일이었다. 표에는 PC가 관찰한 시간차만 적었다. 실제 키보드·무선·보드·제동 시간은 측정하지 않았다.

### 참고용 기록 도구

1. 실제 이상이 관찰돼 원인 구분이 필요할 때만 사용한다. 이 자료를 만들면서 로봇을 다시 켜거나 실물 제어를 시험하지 않았다.
2. [전용 창](../../../../05_ROS2_Integration/bench/encoder_odom/status_view.py)에 선택 인자 `--trace <새 파일>`을 붙인다. 기본 상태 로그와 분리하고 이미 받은 HTML의 해시와 첫 연결만 기록한다. 기존 탭·추가 조회 연결 없이 [로컬 상태](../../../../05_ROS2_Integration/bench/encoder_odom/local_status.py)로 확인한다.
3. [관찰 코드](../../../../05_ROS2_Integration/bench/encoder_odom/release_trace.py)는 조종 창의 Space·Esc, 포커스, 송신·접수·결과·상태를 수집한다. 다른 글자, 주소, ticket은 기록 대상에서 제외한다. 연결이 끝나면 이후 세션을 이어 붙이지 않는다.
4. [판정기](../../../../05_ROS2_Integration/bench/encoder_odom/check_release.py)는 한 번의 ARM과 해당 키 처리 구간에 나온 DISARM을 추적한다. 같은 부팅·세션·요청의 접수와 OK, 새 STM 상태의 명령 번호 일치, 출력 0과 후속 표본, IDLE 복귀를 확인한다. 키 이벤트·응답이 없거나 창 전환과 구분이 안 되면 통과로 기록하지 않는다.

PC 수신기 변경 전 21·25회차의 소스 해시는 당시 기록으로 유지한다. 두 회차의 기존 수신기는 Git `92c38da`의 `status_view.py`와 일치한다.

### PC 재검사

프로젝트 루트에서 실행한다. Node.js, C 컴파일러, ROS 2 Jazzy 환경과 Chrome 및 Python Playwright 1.59.0을 사용했다. Chrome 재현 코드는 해당 Playwright에 포함된 로컬 WebSocket 서버를 쓴다. 아래 명령은 장치 주소를 받지 않는다.

```bash
dir=assets/logs/sensor_design/2026-12-14_space
python3 "$dir/history.py"
python3 "$dir/host_matrix.py"
python3 "$dir/chrome_pc.py"
python3 -m unittest discover -s 05_ROS2_Integration/bench/encoder_odom
sha256sum -c "$dir/evidence.sha256"
```
