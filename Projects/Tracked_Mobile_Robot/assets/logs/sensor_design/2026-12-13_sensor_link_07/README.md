# SENSOR-LINK-07 · WASD를 놓거나 통신이 끊기면 어떻게 멈출까?

**12/13 · PC 모의 통합 88건 통과.** 실물에서는 화면과 상태만 읽었다. 펌웨어 편집·빌드·플래시, 스캔 및 조종 요청은 없었다. [직전 06 실물 기록](../2026-12-13_sensor_link_06/README.md)과 같은 부팅 번호였다.

```text
모의 키보드 → ESP32에 내장된 화면 코드 → ESP32 명령 검사 → 모의 UART → STM32 출력 계산
                     ↑                                                  │
                     └── 제어 상태 · 좌우 출력 · 엔코더 · 자이로 ←───────┘
```

## 키를 놓으면 다시 ARM해야 할까?

| 상황 | 좌우 출력이 0이 된 뒤 | 모의 시간과 기준 |
| --- | --- | --- |
| 마지막 방향키 해제 | ARMED 유지. 새 방향 입력 가능 | 키 해제 후 25~87 ms |
| W와 S가 동시에 눌림 | ARMED 유지. 양쪽 0 | 두 번째 입력 후 25~85 ms |
| Space·Esc·창 포커스 이탈·탭 숨김 | DISARMED. 다시 ARM 필요 | 이벤트 직후 다음 정지 명령으로 처리 |
| 소켓 종료 또는 ESP32가 연결 상실을 감지 | DISARMED | 종료 처리에서 DISARM 전송 |
| 브라우저 송수신 정지 | DISARMED | 정지 시작 후 122~182 ms |
| 화면으로 오는 응답만 620 ms 지연 | DISARMED. 밀린 응답과 W 반복 입력으로 재출발하지 않음 | 지연 시작 후 122~182 ms |
| STM32 → ESP32 응답 방향만 단절 | DISARMED | 단절 후 162~222 ms |
| 두 보드 사이 UART 양방향 단절 | DISARMED / CMD_TIMEOUT | STM32가 **마지막 명령을 받은 시각**에서 300 ms. 단절 시각에서는 225~285 ms |
| 비상정지 입력 활성 → 해제 | FAULT / ESTOP_ACTIVE → ESTOP_LATCHED | 해제 후에도 출력 0 |
| 키 해제와 반복 입력이 모두 누락되고 화면은 계속 실행 | DISARMED | 마지막 키 입력에서 1,202 ms |

**1.2초가 걸린 이유**　키 이벤트가 끊겨도 화면은 잠시 기존 명령을 갱신한다. 마지막 모의 입력은 640 ms, 마지막 유효 전진 명령은 1,825 ms, DISARM 처리는 1,842 ms였다. 통신이 유지되는 동안 STM32의 300 ms 제한은 매 명령마다 다시 시작한다. 키 입력의 유효기간은 화면의 `DRIVE_KEY_TIMEOUT_MS`가 정한다. 숫자는 모의 시계에서 출력 변수를 관찰한 결과다. 실제 지연 상한, 정지 거리와 기계적 정지 시간은 미측정이다.

## 입력과 출력

| 키 | 전진 mm/s | 회전 mrad/s | 왼쪽 ‰ | 오른쪽 ‰ |
| --- | ---: | ---: | ---: | ---: |
| W | 100 | 0 | 144 | 150 |
| S | −100 | 0 | −140 | −150 |
| A | 0 | 500 | −200 | 200 |
| D | 0 | −500 | 200 | −200 |
| WA | 100 | 250 | 50 | 150 |
| WD | 100 | −250 | 150 | 50 |
| SA | −100 | 250 | −150 | −50 |
| SD | −100 | −250 | −50 | −150 |

직진 시 [좌측 보정](../../../../03_Firmware/stm32_uart_mvp/Core/Src/drive_command_mapper.c)은 전진 0.96, 후진 0.93이다. 회전 시 좌우 차이를 만들고 한도를 넘으면 비율을 유지해 줄인다. 속도 열은 요청값이고, 출력 부호는 방향이다. 모의 엔코더는 정지값을 유지한다.

## 무엇을 확인했나

- [실물 읽기](page_readback.json)에서 `GET /` 본문 45,714바이트가 저장된 PAGE와 모두 일치했다. `GET /api/status`에서 STA, READY, FAULT / ESTOP_ACTIVE, PWM·누적 카운트·err·drop 모두 0이었다. READY는 보드 간 통신 기동 상태다. [USB만 공급한 과거 관측](../../../../docs/verification/35_WiFi_Zero_Control_Fault_Recovery_2026-10-15_ko.md)과도 맞는다. 이번 조회로 PC7 핀 전압이나 물리 스위치만의 영향을 분리할 수 없다.
- [통합 원문](stops.json.gz)에는 시작 조건 3건, 8방향 × 4개 입력 시점, WA → W → 정지 1건, 정지 상황 13종 × 4개 시점이 있다. 출력이 0이 된 뒤 최소 480 ms 동안 재출력이 없었다. 각 이동 사례에서 ESP32를 거쳐 되돌아온 출력과 모의 자이로·엔코더 유효 표시를 함께 검사했다.
- 기동 시 비상정지 입력이 활성인 두 설정 모두 ARM이 비활성이고 입력을 해제해도 잠금이 유지됐다. 비상정지가 비활성인 모의 환경에서 저장본의 주행 차단 설정 1U는 PWM 시작 호출 0회, ARM 거부 사유 `SENSOR_LINK_ONLY`였다. 모의 주행 설정 0U만 PWM 시작 2회 및 ARM → 첫 0 명령 → ACTIVE → 방향 입력을 시험했다.
- [브라우저 단독](page_pc.txt) 46+13건, [기존 통신 회귀](regression.json) 6건은 따로 확인했다. [펌웨어 27개 파일](sources.sha256)은 검사 전후 동일했다. 06 빌드에 기록한 STM32 소스 네 파일도 일치했다.

## 재현과 한계

[PC 검사](../../../../03_Firmware/tests/test_wasd_sensor_link.py)는 [모의 브라우저](../../../../03_Firmware/tests/wasd_sensor_browser.js)와 [ESP32](../../../../03_Firmware/tests/wasd_sensor_esp.c)·[STM32](../../../../03_Firmware/tests/wasd_sensor_stm.c) 코드를 파이프로 연결한다. ESP32 기동 완료부터 시작해 처리 주기 20 ms, STM32 루프 1 ms, UART 115200 8N1의 프레임 길이로 전송 시간을 계산한다. 완성된 프레임을 한 번에 넣는다. 실제 무선망, 바이트 중간 손실, RTOS 선점, C1 동시 부하와 물리 출력은 재현하지 않는다. 620 ms는 [06에서 관측한 616.962 ms 공백](../2026-12-13_sensor_link_06/README.md)을 20 ms 단위로 근사한 한 사례다.

`03_Firmware`에서 Node 실행 파일을 지정해 실행한다. 저장본 설정은 1U다. 이후 별도 회차에서 0U로 저장한 경우에만 마지막 명령에 `--expected-bench 0`을 추가한다. 검사기는 두 설정을 임시 폴더에서만 컴파일한다.

```bash
nodejs=$(command -v node || find "$HOME/.local/share/stm32cube/bundles/node" -path "*/node/bin/node" -print -quit)
"$nodejs" tests/test_wifi_wasd_page.js esp32_wifi_link/main/wifi_link_main.c
python3 tests/test_wasd_sensor_link.py --node "$nodejs" > /tmp/tmr-wasd-results.json
```

**다음 회차**　STM32의 주행 차단 설정만 바꾼 저장본을 검사한다. [과거 모터 분리 시험](../../../../docs/verification/38_WiFi_Nonzero_Disconnected_Motor_Bench_Closeout_2026-10-17_ko.md)은 당시의 버튼 조종 결과다. 실제 WASD 정지는 현재 배선과 모터 격리 상태를 확인하고 별도 검증한다. 이 기록에는 전원 전환이나 조종 지시가 없다.
