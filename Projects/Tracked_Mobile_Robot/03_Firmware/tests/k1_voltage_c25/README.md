# C-25 · 브라우저에서 K1 전단과 후단 전압 보기

2026-12-22 · [C-24의 구동 차단 설정](../k1_voltage_c24/README.md)을 유지하고, STM32의 전압 판정 결과를 기존 ESP32 상태 메시지로 전달한다. 사용자는 `SENSOR-LINK 176` 화면 상단의 **K1 전압 관측 · C-25**에서 두 측정점과 판정 사유를 볼 수 있다. 기록 형식과 연결된 기존 화면 번호는 유지했다.

[PC 화면](pc-desktop.png) · [휴대폰 폭](pc-mobile.png)　두 캡처는 Chrome에 같은 모의 표본을 넣은 예시다. J7 12.600 V와 J8 0.012 V에서 STM32의 판정은 `J7_ONLY`다.

| 표시 | 해석 |
|---|---|
| J7 전단 | S1 뒤에서 측정한 전압. 배터리 잔량을 추정하지 않는다. |
| J8 후단 | K1 뒤에서 측정한 전압. 릴레이와 모터의 실제 상태는 별도 확인이 필요하다. |
| 0.000 V | 유효한 측정값을 소수 셋째 자리까지 표시한 결과다. 표시 자리수는 측정 정확도를 보장하지 않는다. |
| — | 최신 표본을 사용할 수 없다. 유효한 오류 보고가 있으면 상태와 사유를 함께 표시한다. |

## 표본이 전달되는 순서

1. **STM32가 판정한다.** [k1_service_poll](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L77)이 100 ms 블록을 처리한 뒤 [uart_mvp_queue_k1](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L297)에 전압과 판정을 한 건으로 건넨다. 수집을 중지한 경우에도 [k1_stop_sampling](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L32)이 오류 한 건을 전달한다. C-20 USB 기록과 새 송신부가 [상태 이름](../../stm32_uart_mvp/Core/Src/k1_voltage.c)을 공유한다.
2. **USART1이 우선순위를 지킨다.** [uart_tx_poll](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L368)은 명령 응답 → TEL → 자이로 → K1 순으로 보낸다. K1 전송 대기 칸은 하나다. 새 표본으로 교체하고 측정 후 50 ms를 넘긴 대기 표본은 버린다. 선로가 바쁜 동안 중간 전환이나 마지막 오류 한 건이 누락될 수 있다. 전체 이력은 C-20 전용 기록으로 확인한다.
3. **ESP32가 메시지를 분리한다.** [stm_uart_handle_line](../../esp32_wifi_link/main/wifi_link_main.c#L2352)이 시험 응답 처리 전에 K1 줄을 구분한다. [파서](../../esp32_wifi_link/main/k1_telemetry.inc)는 필드 순서, 정수 범위, 상태와 사유의 조합을 검사한다. 전압 표본은 시험 순서나 TEL 횟수를 진행시키지 않는다.
4. **브라우저가 표시한다.** [status_json](../../esp32_wifi_link/main/wifi_link_main.c#L270)이 기존 `/api/status`와 `/ws`에 같은 `k1` 객체를 넣는다. [공통 표시부](../../esp32_wifi_link/main/ui/k1_panel.inc)는 두 화면에서 µV를 V로 환산한다. 추가 연결이나 제어 명령을 보내지 않는다.

아래 한 줄은 순번 1, STM32 블록 완료 시각 100 ms의 예시다. 줄 끝은 CRLF다.

```text
K1,seq=1,ms=100,valid=1,j7_uv=12599611,j8_uv=11721,state=J7_ONLY,reason=-
```

- `valid`는 전압 숫자를 표시할 수 있는지를 뜻한다. `PENDING`·`UNRESOLVED`·`REVIEW`에서는 값과 판정을 함께 보여 준다. `INVALID`·`STALE`·`OUT_OF_RANGE`에서는 송신 값 두 개가 `UINT32_MAX`, JSON의 두 전압은 `null`이다.
- ESP32는 표본 누락, 중복·역순, 형식 오류, TEL 시각 역행, TEL 만료 시 이전 표본을 숨긴다. 수신 후 경과 시간 또는 TEL과 표본의 STM32 시각 차이가 300 ms 이상이면 `k1:null`을 보낸다. 정상 순번으로 돌아오면 새 표본부터 다시 표시한다.
- 브라우저는 ESP32의 `age_ms`를 뺀 남은 시간만 표시한다. 같은 표본으로 기한을 늘리지 않는다. 연결 종료 시 숫자를 지운다. 이 타이머에는 무선 전송 지연이나 브라우저 실행 지연이 포함되지 않는다.
- `batt_mv:null`과 `battery_available:false`를 유지한다. STM32 센서 링크는 PING과 DISARM만 허용한다. `BOTH_HIGH`에서도 ARM과 CMD는 거부하며 PWM을 시작하지 않는다.

## PC 검증과 남은 확인

프로젝트 폴더에서 Bash로 실행한다. 호스트 C 컴파일러와 Chrome을 사용한다.

```bash
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/k1_voltage_c{17,20,23,24,25} 04_PC_Serial_Control/tests
```

기존 103건과 [C-25 검사](test_c25.py) 33건, 총 136건이 통과했다.

- [C-22 USB 판독 기록](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_k1_relay_202419.log)의 블록 평균을 [모의 DMA](stm_host.c)에 재현했다. STM32 송신과 [ESP32 수신·JSON 생성](esp_host.c)을 거친 5,179건 모두 순번·시각·전압·상태·사유가 PC 기준과 일치했다.
- 명령 응답 사이의 정상·오류 K1 줄, 동시 TEL·자이로, 구동 거부, DMA 장애와 시간 초과, 순번·시각 순환을 확인했다. 두 화면에서 360·1,000 px 너비, 영점과 오류 표시, 반복 표본 만료와 연결 종료를 검사했다.
- 별도로 176 회전 시험의 PC 시나리오 70건과 Chrome 10건이 기존 기대 결과와 일치했다. 임시 복사본에서만 이전 듀티 모드와 `c6dfc226^`의 모의 입력 시각을 사용했다. 현재 보드 소스는 계속 구동 차단 설정이다.

## 두 보드 빌드 확인

사용자가 두 보드 빌드 성공을 보고했다. 2026-12-22 23시 01분에 생성한 산출물을 읽어서 아래 항목을 확인했다. PC 검사 136건도 다시 통과했다.

| 산출물 | 확인한 내용 |
|---|---|
| STM32 `Debug/stm32_uart_mvp.elf` | `main`에서 `k1_service_start`와 `k1_service_poll`을 호출한다. 표본 처리와 오류 중지 경로에 `uart_mvp_queue_k1` 호출이 있고 `SENSOR_LINK_ONLY` 거부 사유가 남아 있다. `motor_output_init`과 `HAL_TIM_PWM_Start` 심벌은 없다. |
| ESP32 `esp32_wifi_link.elf`와 `esp32_wifi_link.bin` | ELF에서 `stm_accept_k1`, `k1_parse`, `k1_append_json`을 확인했다. 두 파일 모두 PC가 생성한 화면 43,447바이트 전체를 그대로 포함한다. |

| 파일 | SHA-256 |
|---|---|
| STM32 ELF | `77dfa33f83941d4e2c55679a4f7496ffdc665cf48434529cc6791148e7e268ad` |
| ESP32 앱 바이너리 | `a733f49d2b2a5226f0b09ea86ed7fa91bbf28b77413b0c6dc66d0ec286ac36e8` |
| 새 화면 HTML | `e6525d781c0b59f916c7c4fda86a23a921f2003c296a661f28d27ac3daf48dcc` |

## 설치 후 확인할 사항

빌드 직후 조회한 ESP32의 화면은 변경 전 소스로 재현한 39,192바이트와 일치했다. 당시 `/api/status`에는 `k1` 항목이 없었고 `ESP_ONLY / FAILED / tel_count=0`이었다. 이 조회로는 보드 사이 UART 연결 상태나 새 펌웨어의 동작을 판단할 수 없다.

실제 설치 때는 새 K1 줄을 먼저 구분할 수 있도록 ESP32를 먼저 갱신하고 STM32를 이어서 확인한다. 두 보드에서 K1 순번이 진행하고, 같은 시점의 J7·J8과 판정이 화면에 맞게 표시되며, 갱신이 끊기면 숫자가 사라지는지 확인해야 한다. 실물 UART 지연, 자이로 정상 수신 중 동시 처리, 보드의 스택 여유와 무선 지연은 이번 PC 검사로 확정할 수 없다.
