# SENSOR-LINK-02 · 정지 상태에서 엔코더를 Wi-Fi로 받기

**12/15 안내**　아래 수정 절차와 행 번호는 해당 회차의 기록이다. 재입력하지 않는다. 아래 본문의 설정·통신 함수 링크는 [12/15 저장본](../esp32_wifi_link/README.md) 위치에 맞췄다.

2026-12-13 · **[정지 상태 실물 시험 통과](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/README.md)**. ESP32 플래시 후 공유기를 거쳐 PC에서 35.051초 동안 서로 다른 엔코더 표본 353개를 확인했어. STM32 시각 기준 10.000 Hz였고 중간 수신 번호 누락은 없었어. S0 잠금으로 STM32는 `FAULT / ESTOP_ACTIVE`를 유지했고 통신은 `READY`였어.

저장본은 변경 전 파일에서 2873행의 값만 0에서 1로 바뀌었어. [통신 모의시험 6건](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/saved_pc.json)과 [엔코더 해석 9건·화면 8건·공통 화면 46건](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/saved_encoder_pc.json)이 모두 통과했고 입력 전 후보와 결과가 같았어.

사용자가 ESP32 빌드 성공을 확인했어. [빌드 산출물 검사](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/build_check.json)에서 ESP32-S3용 앱은 912,416바이트이고, 앱이 기록한 ELF 해시와 실제 ELF 해시가 같았어. ELF에서 STM32 UART 초기화·수신, 기동 확인, TEL 해석, C1 대기 태스크를 확인했어. 전체 빌드 로그는 확보하지 못했어.

## 한 줄만 바꾸는 이유

[앞 단계](../../assets/logs/sensor_design/2026-12-13_sensor_link_01/README.md)에서 PC는 USB로 STM32의 엔코더와 자이로를 읽었어. 이번에는 **STM32 → ESP32 → 공유기 → PC** 경로로 엔코더와 상태가 도착하는지 확인했어. [현재 TEL 메시지](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L426)에 자이로는 들어 있지 않아.

| 경로 | 지금 확인한 상태 |
| --- | --- |
| STM32 USART1 ↔ ESP32 UART1 | 사용자가 PA9 → GPIO18, PA10 ← GPIO17, 공통 GND 세 연결을 육안 확인했어. 플래시 후 모니터에서 READY와 TEL 증가도 확인했어. |
| ESP32 ↔ 공유기 ↔ PC | [변경 전](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/before_wifi.json)에는 `ESP_ONLY / MONITOR`, [변경 후](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/after_wifi.json)에는 `STM_UART / READY`였어. 공유기 연결 방식은 `STA`로 유지했어. |

## 입력 위치와 저장 결과

[wifi_link_main.c의 STM UART 선택](../esp32_wifi_link/main/wifi_link_main.c#L3151)에서 `#define C1_INFO_BENCH_MODE 3` 바로 아래 한 줄을 다음과 같이 저장했어.

```c
#define C1_COMBINED_STM_UART 1
```

[app_main()](../esp32_wifi_link/main/wifi_link_main.c#L3496)은 모드 3에서 C1과 대시보드를 준비해. 이 값이 0이면 STM32 통신을 건너뛰고, 1이면 UART1과 수신 태스크도 시작해. [C1 태스크](../esp32_wifi_link/main/wifi_link_main.c#L3487)는 첫 스캔 요청을 기다려. 이번에는 스캔을 요청하지 않아.

## 통신을 두 단계로 확인해

1. **왕복 응답** · [ESP32 기동 절차](../esp32_wifi_link/main/wifi_link_main.c#L2122)는 500 ms 기다린 뒤 이전에 덜 전송된 줄을 취소해. 100 ms 후 수신 버퍼를 비우고 `DISARM`을 보내. 순번과 종류가 맞는 `ACK`를 받으면 `PING`을 보내고, 순번이 맞는 `PONG`까지 받으면 `READY`가 돼. 각 요청은 응답당 500 ms, 최초 송신 포함 최대 3회야. 응답이 끝내 없으면 `FAILED`가 돼.
2. **최신 표본** · STM32가 약 100 ms마다 보내는 `TEL`을 ESP32가 [해석](../esp32_wifi_link/main/wifi_link_main.c#L1937)해서 [상태 JSON](../esp32_wifi_link/main/wifi_link_main.c#L1130)에 넣어. 마지막 정상 수신 후 500 ms를 넘으면 `stm_stale=true`가 돼. 화면이 같은 표본을 여러 번 받을 수 있으니 수신률은 `tel_count` 증가량과 경과 시간으로 계산해.

| [PC 모의시험 6건](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/candidate_pc.json) | 관찰 결과 |
| --- | --- |
| 이전 설정 | `MONITOR`, `ESP_ONLY`, UART 송신 0회 |
| 정상 응답, 비상 정지 입력 활성 각 1건 | 두 경우 모두 `READY`. STM32 상태는 각각 `DISARMED`와 `FAULT / ESTOP_ACTIVE`. 좌우 PWM은 모두 0 |
| 정지 확인 응답 누락, PONG 누락 각 1건 | `TEL`을 받아도 기동은 `FAILED` |
| 왕복 성공 뒤 수신 중단 | `READY`가 유지돼도 `stm_stale=true` |

[검사 코드](test_sensor_link_wifi.py)는 실제 STM32의 사용자 코드와 ESP32의 기동·파싱·상태 생성 코드를 PC에서 연결해. 시계, UART 전송선, 주변장치, RTOS, 무선 통신과 조종 실행부는 모의 환경이야. 모의 엔코더 값 1과 2는 변환 확인용이야. [엔코더 해석 및 화면 검사](../../assets/logs/sensor_design/2026-12-13_sensor_link_02/candidate_encoder_pc.json)도 별도로 통과했어.

`03_Firmware`에서 입력 전에는 `python3 -B tests/test_sensor_link_wifi.py --candidate`, 저장 후에는 `python3 -B tests/test_sensor_link_wifi.py`로 재현해. 빌드와 플래시는 저장본을 확인한 다음 각각 진행해.

## 실물 시험에 사용한 조건

- S0 잠금, S1 OFF, S2 미조작, 두 보드 USB 전원, XL4015 #1 보드용 2핀 두 개 분리, 궤도 정지를 유지해. [STM32 시험 설정](../stm32_uart_mvp/Core/Inc/main.h#L88)은 [PWM 시작을 건너뛰고](../stm32_uart_mvp/Core/Src/main.c#L1022) [PING과 DISARM만 허용해](../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L917). ESP32는 기동할 때 자동 송신이 있어. ARM, WASD, 비상 정지 해제와 스캔 요청은 이번에 사용하지 않아.
- 35초 동안 `READY`, `STM_UART`, `stm_connected=true`, `stm_stale=false`, `encoder_valid=true`를 확인해. `tel_count`와 표본 시각은 증가하고 정지한 좌우 누적 카운트는 일정해야 해. STM32 시각과 엔코더 표본 시각 차이는 20 ms 이내인지 확인해. `drop`과 `err` 증가 여부도 기록해.
- 부팅 반복, 응답 실패, 오래된 데이터, 예상 밖 상태나 움직임이 있으면 중단해. 속도 명령과 PWM은 0, `encoder_arm_valid`는 거짓이어야 해. 정지 입력이 활성화된 경우 `FAULT`의 원인도 함께 기록하고 잠금은 유지해.
