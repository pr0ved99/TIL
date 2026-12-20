# 123회차 후속 분석 · ‘출력 불일치’가 발생하는 조건

**PC에서 양쪽이 500 CPS로 같고 보정 출력이 90‰로 일치해도 ‘출력 불일치’를 재현했다.** 2초 종료 판단과 출력 직전 재확인 사이에 시간이 넘어가면 발생한다. 실물의 다른 시도는 멈춘 시점이 제각각이었다. [실물 저장본](../README.md)은 완료 3건뿐이므로 해당 중단의 원인과 빈도는 확정할 수 없다.

## 시각 하나만 바꾼 비교

1. STM32의 [predict68](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1336)는 첫 PWM부터 2,000 ms가 되면 요청을 0으로 바꾸고 최종 정지 확인 단계로 넘긴다. 1,999 ms에는 계속 구동하는 상태를 계산한다.
2. 같은 처리 안에서 [apply68](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1460)가 시계를 다시 읽는다. 이때 2,000 ms에 닿았고 직전 판단에서 양쪽에 양수 출력을 요청했다면 `DUTY_OUTPUT`으로 중단한다. 보정값의 변경 여부를 확인하기 전에 실행되는 검사다.
3. [bench_fault](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1172)가 출력을 끄고 `code=6,sides=0`을 보낸다. ESP32는 [accept_abort](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3939)에서 이를 `output`으로 전달하고 [abortHint](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L369)가 ‘출력 불일치’를 표시한다.

|모의 조건|추가한 변화|보고 횟수|결과|
|---|---|---:|---|
|기본 `steady`|없음|17|완료|
|같은 입력 `mid_ms`|850 → 851 ms|17|완료|
|같은 입력 `early_ms`|1,998 → 1,999 ms|17|완료|
|같은 입력 `last_ms`|1,999 → 2,000 ms|17|중단 · output|
|양쪽 500 CPS `equal`|없음|17|완료|
|양쪽 500 CPS `last_equal`|1,999 → 2,000 ms|17|중단 · output|
|출발 쓰기 `write_start`|처음 90/90‰ 설정 함수가 오류를 반환하도록 가정|0|중단 · output|
|첫 변경 `write_change`|370 ms의 100/100‰ 설정 함수가 오류를 반환하도록 가정|0|중단 · output|

[검사 결과](result.json)에서 8건 모두 모의 최종 PWM과 CPS는 0이었다. `pwm_changes` 첫 열은 PC 반복 순번이고 `EDGE`와 `REFUSED` 뒤 첫 값은 첫 설정 시점부터 흐른 모의 STM32 시간(ms)이다. 1 ms 변화는 특정 검사 직전에 넣었다. 이 조건이 실물에서 얼마나 자주 발생하는지는 측정하지 않았다.

## 화면 한 줄로 구분할 수 없는 경우

- [출력 변경 검사](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1492)에서 구동 허가가 사라지거나 PWM 설정 함수가 오류를 반환해도 같은 코드다. 마지막 두 모의 조건에서는 의도적으로 설정 실패를 넣었다. 보드나 모터 드라이버가 실제로 고장났다는 근거는 없다.
- [초기 출력 검사](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/duty_trial.c#L35)와 [PI 이전 출력 검사](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/speed_controller.c#L130)는 각 측면의 적용값을 그쪽의 요청값과 대조한다. [적용값](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/motor_output.c#L153)은 STM32에 저장한 듀티와 방향이다. 모터 단자 전압이나 전류는 여기서 읽지 않는다. [속도 제어 실패 변환](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1210)에도 공통 오류로 묶이는 분기가 있다.

## 재현과 다음 변경안

`python3 -B diagnose.py`로 [기존 119 PC 검사](../../../../../03_Firmware/tests/ground_pi_119/check119.py)를 불러온다. 119 저장 소스 해시를 대조하고 임시 폴더의 PC 시험 코드에서만 시각과 출력 함수 반환을 바꾼다. MCU 소스, 빌드와 보드는 건드리지 않는다.

다음 변경안은 STM32에서 처음 중단한 분기와 경과 시간, 좌우 요청·적용 PWM을 보존하고 ESP32가 결과와 함께 저장하는 것이다. 정상 종료 경계와 실제 적용 오류를 구분하되 기존 2초·10% 제한, 즉시 출력 차단과 정지 확인을 유지한다. 실패 기록을 다음 시험 전 놓치지 않도록 PC 저장 방식도 함께 검토한다. 아직 펌웨어에 적용하지 않았다.
