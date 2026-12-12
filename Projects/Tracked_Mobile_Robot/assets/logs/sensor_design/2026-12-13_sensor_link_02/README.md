# SENSOR-LINK-02 · 정지 상태에서 UART 왕복과 Wi-Fi 엔코더 수신

**2026-12-13 통과** · STM32와 ESP32가 기동 응답을 주고받았다. ESP32가 STM32의 엔코더 표본을 받아 공유기를 통해 PC에 전달했다. 35.051초 동안 PC에서 확인한 서로 다른 표본 353개는 STM32 시각 기준 10.000 Hz였다.

## 시험 조건과 근거

- [STM32 무구동 시험](../2026-12-13_sensor_link_01/README.md)에 사용한 펌웨어와 F8 실행 상태를 유지했다. 사용자가 PA9 → GPIO18, PA10 ← GPIO17, 공통 GND를 육안 확인했다. 시험 조건은 S0 잠금, S1 OFF, S2 미조작, 두 보드 USB 전원, XL4015 #1 보드용 2핀 두 개 분리였다.
- 사용자가 ESP32 빌드 성공과 플래시 완료, 모니터에서 `READY`와 `TEL` 증가, 궤도 정지를 보고했다. [빌드 확인](build_check.json)에 기록한 소스·오브젝트·ELF·BIN의 해시는 플래시 전후 동일했다. 앱의 내장 ELF 해시와 파일 해시가 일치했다. 빌드·플래시 콘솔 전문, 시리얼 원본과 보드 플래시 읽기 검증은 확보하지 못했다.
- PC에서 공유기를 통해 `GET /api/status`를 읽었다. [변경 전](before_wifi.json) 부팅 번호 2903513026에서 `ESP_ONLY / MONITOR`와 수신 0건, [변경 후](after_wifi.json) 부팅 번호 1594463094에서 `STM_UART / READY`와 수신 153건을 확인했다. 두 경우 모두 `STA`였다.
- ESP32가 [기동 절차](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L1884)에서 줄 취소, DISARM과 PING을 자동 송신한다. READY는 순번에 맞는 정지 확인 응답과 PONG 수신을 뜻한다. PC의 [기록 프로그램](observe.mjs)은 `/ws`로 상태만 받았다. 제어 메시지를 보내거나 `/c1/scan`을 요청하지 않았다.

## 연속 기록

한국 시각 00시 50분 04.172초부터 39.222초까지 기록했다. [수신 원문](status.ndjson.gz)의 `pc_time`은 UTC이고 `elapsed_ms`는 PC의 단조 시계 기준이다. [분석 결과](measurements.json)는 이 디렉터리에서 `python3 -B analyze.py status.ndjson.gz`로 재현할 수 있다.

| 확인 항목 | 결과 |
| --- | --- |
| PC 수신 | 상태 585개, 도착 간격 43.989~77.762 ms. 같은 표본을 한 번 더 받은 경우 232개 |
| ESP32가 해석한 TEL | 154~506, 서로 다른 353개. 이 구간에서 PC에 보이지 않은 중간 번호 0개 |
| STM32 발행 시각 | 1,246,100~1,281,300 ms. 352개 간격이 모두 100 ms. 엔코더 시각도 매번 100 ms 증가 |
| 표본 시각 | 엔코더 표본부터 STM32의 TEL 생성까지 모두 4 ms. ESP32가 상태를 만들 때 마지막 TEL 수신 후 2~91 ms 경과 |
| 연결 | 전 구간 같은 부팅 번호, READY, STM_UART, 연결 유지, 오래된 상태 0건. 엔코더 유효 |
| 정지 및 명령 | 양쪽 누적 카운트·초당 카운트·PWM·속도 명령 모두 0. `encoder_arm_valid=false`, `drop=0`, `err=0` 유지 |
| 비상 정지 | 전 구간 [FAULT / ESTOP_ACTIVE](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L515). S0 잠금과 일치 |

STM32 시각으로 352개 간격을 35.2초로 나누면 10.000 Hz다. ESP32의 `uptime_ms - stm_age_ms`로 계산한 첫 수신과 마지막 수신 사이는 35.110초로 약 10.026 Hz였다. 두 보드의 시계를 동기화하지 않았다. 4 ms와 2~91 ms는 구간별 측정값이며 PC까지의 전체 지연은 측정하지 않았다.

## 범위와 다음 확인

정지 상태의 카운트와 갱신 시각, UART 왕복과 Wi-Fi 전달을 확인했다. 실제 PWM 파형, 구동, 카운트 변화의 방향·크기, LiDAR 동시 수신은 시험 범위에 포함하지 않았다. [현재 TEL](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L426)에는 자이로가 없다. 다음에는 구동 차단을 유지하면서 좌우 엔코더 값이 바뀔 때 USB와 Wi-Fi의 변화량 및 부호를 대조할 수 있다.
