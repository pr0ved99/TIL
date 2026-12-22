# C-23 · 주행 제어와 K1 전압 측정을 함께 실행하는 설계

2026-12-22 · 대상은 RevA.3 1호와 STM32 C-20 소스다. C-23에서는 저장된 기록과 PC 모의 실행으로 설계를 검토했다. 당시 보드에는 C-21에서 내려받은 전압 시험용 펌웨어가 남아 있었다.

후속 구현은 [C-24 구동 차단과 전압 측정](../../03_Firmware/tests/k1_voltage_c24/README.md), [C-25 전압 메시지와 브라우저 검사](../../03_Firmware/tests/k1_voltage_c25/README.md)에 기록했다.

**결정**　C-24에서는 모터 출력을 막은 채 기존 주행 루프를 실행하고, STM32가 100 ms마다 J7 전단과 J8 후단의 전압을 계산해 메모리에 보관한다. ESP32 전송과 화면 표시는 C-25로 분리한다. 구동 허가, 비상정지, PI, 출발 듀티에는 전압 판정을 연결하지 않는다.

## C-23 시점에 두 기능이 만나는 곳

| 위치 | 당시 역할과 통합 시 주의점 |
|---|---|
| [main.c의 모드 검사](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L49)와 [main.h](../../03_Firmware/stm32_uart_mvp/Core/Inc/main.h#L89) | C-20에서는 `TMR_ADC_BENCH_ENABLED=1`이다. 센서 링크·듀티·자이로 스트림·USB 링크 진단은 모두 0이다. 기존 전용 모드와 링크 모드를 동시에 선택하면 컴파일 오류가 난다. 이 검사를 유지한다. |
| [전압 전용 루프](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L997) | ADC1의 DMA와 TIM2를 시작하고 다음 블록을 기다린다. 정상일 때 여기서 계속 실행하고, 오류 때는 측정을 중단하고 `Error_Handler()`로 간다. 아래쪽 주행 루프에 도달하지 않는다. |
| [전압 계산과 상태 판정](../../03_Firmware/stm32_uart_mvp/Core/Src/k1_voltage.c#L146) | `k1_voltage_update()`는 ADC 평균과 보드 교정값으로 두 전압과 판정 사유를 만든다. 하드웨어 제어와 분리되어 있어 그대로 재사용한다. [C-16 판정 기준](51b_RevA3_K1_Voltage_State_ko.md)을 유지한다. |
| [출력·엔코더 초기화](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1181)와 [주행 루프](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1267) | 센서 링크 전용 모드에서는 PWM 초기화를 건너뛰고 출력을 정지한다. 엔코더, 명령 처리, 자이로, USB 진단은 계속 돈다. [명령 처리부](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2112)는 PING과 DISARM만 통과시킨다. |
| [USB 진단](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L740) | `link_diagnostics_process()`가 USART2의 송신 가능 여부를 확인하고 인터럽트 방식으로 보낸다. C-24는 이 송신 버퍼를 공유하거나 새 송신자를 추가하지 않는다. |

## 주행 루프에 전용 로그를 그대로 넣으면 생기는 문제

[실측 원본](../../assets/logs/pcb_design/2026-12-22_first_board/adc_k1_relay_202419.bin)에서 같은 순번의 ENC부터 다음 ENC 직전까지 줄바꿈을 포함해 묶었다. 기동 문구와 마지막 미완성 ENC 5180은 제외했다. [C-22](51_RevA3_First_Board_Inspection_ko.md#c22-relay)의 5,179개 블록과 상태 전환 15건을 다시 확인했다.

[USART2 설정](../../03_Firmware/stm32_uart_mvp/Core/Src/usart.c#L72)은 115,200 baud, 8N1이다. 한 바이트마다 시작과 정지 비트를 포함해 10비트를 보낸다. [프로젝트의 HAL_UART_Transmit](../../03_Firmware/stm32_uart_mvp/Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_uart.c#L1191)은 송신 완료를 기다린다. [ST의 UART 구현](https://github.com/STMicroelectronics/stm32f4xx-hal-driver/blob/master/Src/stm32f4xx_hal_uart.c)에서도 같은 동작을 확인할 수 있다.

| 한 블록에 보낸 데이터 | 바이트 | 연달아 전송할 때 선로 점유 시간 |
|---|---:|---:|
| 최소 | 172 | 14.93 ms |
| 중앙값 | 186 | 16.15 ms |
| 최대, 순번 2860 | 337 | 29.25 ms |

최대 구간은 ENC 40 + ADC_BLOCK 149 + TEMP_AVG 69 + K1_STATE 79바이트였다. 계산식은 `337 × 10 ÷ 115200 × 1000`이다. **531개 블록이 20 ms를 넘는다.** 기존 [속도 제어](../../03_Firmware/stm32_uart_mvp/Core/Src/speed_controller.c#L145)와 [고정 듀티 시험](../../03_Firmware/stm32_uart_mvp/Core/Src/motor_bench.inc#L31)은 점검 간격이 20 ms를 넘으면 중단한다. 전용 로그를 같은 방식으로 매번 기다리면 이 한도를 넘을 수 있다. C-22에서는 주행 제어가 실행되지 않았으므로 실제 지연은 통합 후 측정해야 한다.

## C-24에서 구현할 순서

1. **모드 선택**　신규 `TMR_K1_RUNTIME_ENABLED`는 기본 0으로 제안한다. 첫 통합판에서만 1로 두고 센서 링크·자이로·링크 진단을 켠다. ADC 전용 모드, 듀티 시험, 출력 핀 시험, 고장 주입은 끈다. 이 조합을 벗어난 런타임 활성화는 컴파일 단계에서 거부한다. 전용 모드는 기존 C-20 기록을 다시 만들 수 있게 유지한다.
2. **수집 시작**　[7채널 순서와 200스캔 단위](50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md)를 유지한다. TIM2가 500 µs마다 ADC1을 트리거하고 DMA2 Stream0이 두 절반에 번갈아 쓴다. 버퍼는 2 × 1,400 × 2 = 5,600바이트 한 개다. 기존 초기화와 자가검사가 끝난 뒤 `k1_voltage_begin()` → [ADC DMA 시작](https://github.com/STMicroelectronics/stm32f4xx-hal-driver/blob/master/Src/stm32f4xx_hal_adc.c) → TIM2 시작 순서로 한 번만 실행한다. TIM3·TIM5 엔코더 초기화와 I2C 인터럽트 처리는 기존 링크 코드가 맡는다.
3. **완료 통지**　[기존 DMA 콜백 두 개](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1340)를 재사용한다. 런타임에서는 ADC1과 DMA 활성 상태를 확인하고 완료 순번·버퍼 절반·콜백 진입 시각만 남긴다. 인터럽트 안에서 평균 계산과 문자열 생성, 전송은 하지 않는다.
4. **제어 먼저 실행**　반복문에서 기존 엔코더 갱신 → 간격 기록 → `uart_mvp_process()` → 자이로 처리를 유지한다. 이어서 새 `k1_service_poll()`을 한 번 호출하고 기존 USB 진단으로 넘어간다. 매번 최대 한 블록만 다룬다. 새 데이터가 없으면 오류와 시간 초과만 점검하고 즉시 복귀한다.
5. **판정과 공개**　완료 정보 세 항목을 짧은 임계 구역에서 함께 복사하고 인터럽트를 바로 복원한다. 합산 전후에 순번과 DMA 쓰기 위치를 확인한다. 완료된 절반에서 PA4·VREFINT·PB0을 각각 `(합계 × 100 + 100) / 200`으로 계산한다. 보드의 `VREFINT_CAL_ADDR` 값을 사용해 `k1_voltage_update()`를 호출한다. 메인 루프만 `s_k1_voltage`를 갱신한다. 전압이 일정해도 매 블록의 순번과 시각을 갱신한다.

### 시간과 오류 처리

- **측정 시각과 처리 시각을 분리한다.** PC에서 같은 저전압을 100·200·300·400·500·600 ms에 넣으면 두 번째부터 양쪽 낮음이다. 세 번째 시각만 301 ms로 바꾸면 101 ms와 99 ms 간격이 연속으로 생겨 두 번 `INVALID`가 된다. 콜백 시각을 판정에 쓰고 처리 지연은 따로 기록한다. 인터럽트 자체도 늦을 수 있으므로 100 ms로 시각을 강제하거나 허용 범위를 임의로 바꾸지 않는다.
- **판정 불가와 영점을 분리한다.** 기준 전압 오류, 범위 초과, 채널 차이, 불연속은 기존 함수가 돌려준 상태와 이유를 보존한다. 마지막 정상 전압을 현재 값으로 재사용하지 않는다. 완료 시각부터 300 ms 동안 블록이 없으면 새 블록 없이도 `k1_voltage_fault(..., "block_timeout")`로 `STALE`을 한 번 기록한다. 시작 직후에는 시작 시각을 기준으로 한다. 시각과 순번의 차이는 부호 없는 32비트로 계산한다.
- **수집 실패 시** 시작 실패·DMA 오류·오버런·누락·읽는 중 덮어쓰기는 해당 사유를 남기고 해당 블록을 버린다. C-24 무구동 모드에서는 수집 장애와 시간 초과를 유지하고 자동 재시작하지 않는다. 출력 금지와 기존 통신 처리는 유지한다. 기존 전용 모드의 오류 종료와 공통 치명 오류 처리 경로는 그대로 둔다. 구동 중 발생한 전압 오류의 처리 정책은 별도 결정 전까지 보류한다.

## C-25에서 화면에 전달할 정보

[STM32 TEL](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L509)의 `batt_mv=0`은 고정값이다. ESP32는 현재 [배터리 측정 불가](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L323)를 내보내며 [일반 조종 화면](../../03_Firmware/esp32_wifi_link/main/ui/control_page.inc#L791)도 이 형식을 검사한다. J7은 S1 뒤의 전단 전압이고 J8은 K1 뒤의 후단 전압이다. 화면에 측정 위치를 그대로 표시한다. 전단 저전압으로 배터리 잔량을 추정하지 않는다.

- C-20의 `K1_STATE`는 상태나 사유가 바뀔 때만 나온다. 실시간 표시는 주기적인 최신 표본을 사용한다. 순번·STM32 측정 시각·전단/후단 전압·유효 여부·상태·사유를 한 묶음으로 보낸다. 누락·재기동·시간 초과는 화면에 측정 불가로 표시한다.
- [ESP32 수신 분기](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2352)는 C-23 당시 시험 중 TEL과 자이로 이외의 줄을 [시험 응답 검사](../../03_Firmware/esp32_wifi_link/main/bench/bench_feedback.inc#L114)에 넘길 수 있었다. C-25에서는 전압 메시지 전용 분기를 먼저 구현하고 시험 응답과 분리한다. 그 뒤에 STM32 송신을 켠다. 기존 응답·TEL·자이로 순서를 유지하며 전압은 대기 중인 최신 한 건만 남긴다.
- `BOTH_HIGH`는 두 입력의 전압 관측 결과다. S0 접점 상태, 릴레이 접점의 건전성, 물리적 정지 또는 구동 허가는 따로 확인해야 한다. C-22에서 S0 조작 시각은 기록되지 않았다.

## 검증 범위와 다음 완료 기준

[PC 검사](../../03_Firmware/tests/k1_voltage_c23/test_c23.py)는 C-22 전송량, 1 ms 시각 차이의 영향, 통합 전 센서 링크를 재현한다. 프로젝트 폴더에서 실행한다.

```sh
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/k1_voltage_c17 03_Firmware/tests/k1_voltage_c20 03_Firmware/tests/k1_voltage_c23 04_PC_Serial_Control/tests
```

C-23까지 63건 통과했다. 이 중 한 건이 임시 복사본으로 센서 링크 모의 시나리오 12개를 실행한다. C-22에서 자이로 기동은 `first_int_timeout`이었다. 실제 자이로와 전압 측정의 동시 실행은 남아 있다.

| 단계 | 완료 판단 |
|---|---|
| C-24 PC | ADC 전용판의 기존 기록과 오류 처리가 그대로 유지된다. 새 무구동 모드가 C-22 원본 5,179건에서 기존 판정과 전환 15건을 재현한다. 모의 DMA 양쪽 절반, 읽는 중 교체, 누락, 시간 초과, 카운터 순환, UART 혼잡과 비상정지를 검사한다. 구동 명령 거부·출력 0·기존 통신 응답을 확인한다. |
| C-24 보드 | 사용자 빌드와 다운로드 후 모터가 분리된 상태에서 실제 간격·오류를 확인한다. `poll_max_ms`와 `enc_max_ms`가 각각 20 ms를 넘지 않고, 정상 수집 구간에서 블록 누락·중복·무효화와 USB 오류가 없어야 다음 단계로 진행한다. 자이로 정상과 오류 조건은 구분해 기록한다. |
| C-25 PC | 전압 메시지를 시험 응답 사이에 넣어도 시험 상태가 바뀌지 않고 기존 명령 응답과 TEL이 유지된다. 전압 갱신 정지·재기동·잘못된 표본에서는 이전 수치를 거둔다. |
