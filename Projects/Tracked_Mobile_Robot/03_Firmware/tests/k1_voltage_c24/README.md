# C-24 · 모터 출력을 차단한 STM32에서 K1 전압과 통신 함께 처리하기

2026-12-22 · [C-23 설계](../../../docs/verification/51c_RevA3_K1_Drive_Integration_ko.md)를 소스에 반영했다. PC 검사와 [C-24 빌드·USB 단독 확인](../../../docs/verification/51_RevA3_First_Board_Inspection_ko.md#c24-usb)을 마쳤다.

## 바뀐 동작

[main.h](../../stm32_uart_mvp/Core/Inc/main.h#L88) 한 곳에서 두 전압 모드와 링크 설정을 확인한다. [C-25 전압 전송과 화면 표시](../k1_voltage_c25/README.md)도 C-24 열의 설정을 사용한다. [컴파일 검사](../../stm32_uart_mvp/Core/Src/main.c#L49)는 런타임 전압 측정을 선택하면서 출력 차단을 풀거나 듀티 시험을 켜는 조합을 거부한다.

| 설정 | C-24 통합 확인 | C-20 전압 전용 |
|---|---:|---:|
| `TMR_ADC_BENCH_ENABLED` | 0 | 1 |
| `TMR_K1_RUNTIME_ENABLED` | 1 | 0 |
| `TMR_SENSOR_LINK_BENCH_ENABLED` | 1 | 0 |
| `TMR_DUTY_BENCH_ENABLED` | 0 | 0 |
| `TMR_GYRO_STREAM_ENABLED` | 1 | 0 |
| `TMR_LINK_DIAGNOSTICS_ENABLED` | 1 | 0 |

1. [초기화](../../stm32_uart_mvp/Core/Src/main.c#L1181)에서 PWM 시작을 건너뛰고 엔코더와 UART를 준비한다. [k1_service_start](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L42)가 보드 교정값을 읽고 ADC1 원형 DMA, TIM2 순으로 시작한다. 기존 7채널 버퍼 한 개를 사용한다.
2. [adc_block_complete](../../stm32_uart_mvp/Core/Src/main.c#L1340)는 DMA가 절반을 채울 때마다 순번, 절반 번호와 콜백 시각을 남긴다. 메인 루프가 이 세 값을 함께 복사하는 동안에만 인터럽트를 잠시 막는다.
3. [메인 루프](../../stm32_uart_mvp/Core/Src/main.c#L1267)는 엔코더, 명령, 자이로를 먼저 처리한다. [k1_service_poll](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L77)은 새 블록이 있을 때만 최대 한 개를 처리한다. 합산 전후에 순번과 DMA 쓰기 위치를 대조하고, 완료된 절반의 PA4·VREFINT·PB0을 200개씩 평균 낸다. [기존 전압 판정 함수](../../stm32_uart_mvp/Core/Src/k1_voltage.c#L146)에 콜백 시각을 전달한다.
4. [명령 처리부](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2112)는 PING과 DISARM만 허용한다. 전단과 후단이 모두 높아도 ARM과 CMD를 거부한다. C-24에서는 ESP32 코드와 TEL 형식을 유지했다. 전압은 STM32 메모리에 갱신한다. C-20의 ADC_BLOCK·K1_STATE 전송은 전용 모드에서만 계속한다.

## 오류가 발생했을 때

| 관측 | 처리 |
|---|---|
| 기준 전압 오류·판정 간격 불연속 | 해당 블록을 `INVALID`로 기록한다. 수집은 계속하고 기존 판정기의 연속 표본 조건을 다시 적용한다. |
| 첫 블록 또는 후속 블록이 300 ms 동안 오지 않음 | `STALE / block_timeout`을 남기고 수집을 중지한다. |
| ADC·타이머 시작 실패, DMA 비활성·오류·오버런, 순번 누락, 읽는 중 덮어쓰기 | [k1_stop_sampling](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L32)이 TIM2 트리거를 멈추고 `INVALID`와 사유를 남긴다. |

수집을 중지하면 J7·J8 값을 `UINT32_MAX`로 표시하고 자동으로 다시 시작하지 않는다. 명령 처리와 출력 차단은 유지한다. 전용 모드의 오류 종료 동작은 보존했다.

## PC에서 확인한 범위

프로젝트 폴더에서 다음 명령을 실행한다. PC의 C 컴파일러와 모의 입출력을 사용한다.

```sh
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/k1_voltage_c17 03_Firmware/tests/k1_voltage_c20 03_Firmware/tests/k1_voltage_c23 03_Firmware/tests/k1_voltage_c24 04_PC_Serial_Control/tests
```

기존 63건과 [C-24 검사](test_c24.py) 40건이 모두 통과했다.

- [C-22 원본](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_k1_relay_202419.bin)에는 각 채널의 블록 평균이 있다. [모의 DMA](cases.inc)는 같은 평균을 만드는 200개 표본을 구성해 양쪽 절반에 번갈아 넣었다. 처리 지연을 0~4 ms로 바꾸며 순번·시각·VDDA·J7·J8·상태·사유를 대조했다. 5,179건 모두 PC 계산과 일치했고 15개 전환의 순번·시각·전압·상태·사유가 기록과 같았다. 개별 ADC 잡음과 실제 인터럽트 지연은 이 방법으로 검증할 수 없다.
- [메인 루프 모의 실행](../sensor_link_host_fixture.c) 30건에서 PWM이 시작되지 않았고 출력은 0이었다. 전압이 모두 높을 때 구동 거부와 이후 비상정지 입력에 따른 거부 사유를 구분했다. 통신 지연, 자이로 오류, DMA 장애, 시간 초과, 순번·시각 순환도 확인했다.
- C-20의 선택 가능 여부와 허용하지 않는 모드 조합 8가지를 STM32 헤더와 함께 PC에서 문법 검사했다. 기존 C-17·20 검사는 전용 모드의 기록과 오류 메시지를 대조한다.

## 보드 확인 결과와 판정 기준

사용자는 CubeIDE에서 `stm32_uart_mvp`를 빌드하고 Debug 다운로드와 변수 확인을 정상으로 보고했다. 아래 표는 확인 기준이다. 디버거의 개별 수치는 별도 저장하지 않았다.

| 통합판에서 볼 항목 | 정상 구간에서 확인할 내용 |
|---|---|
| Live Expressions의 `s_k1_voltage` | `seq`가 진행하고 `board_ms`가 블록마다 100 ms씩 늘어난다. J7·J8 전압의 단위는 µV다. 양쪽 저전압 입력이 안정되면 `K1_BOTH_LOW`가 된다. |
| `s_k1_stats` | `processed` 증가, `invalid_blocks=0`, `stopped=false`가 예상된다. `last_poll_ms`는 블록을 읽은 시각이고 `max_lag_ms`는 콜백부터 처리 시작까지 가장 길었던 시간이다. |
| USB의 `SENSOR_LINK` | `poll_max_ms`와 `enc_max_ms`가 각각 20 ms 이하이고 `usb_err=0`인지 본다. `imu`와 `gyro_n`으로 자이로 오류와 실제 동시 수신을 구분한다. |

USB에서 97.8초간 979쌍을 수신했다. 명령 점검 간격은 최대 1 ms, 엔코더 갱신 간격은 최대 5 ms, USB 오류는 0건이었다. 자이로는 `reset_tx_fail`로 수신이 없어 정상 수신 중의 간격은 미확인이다. 전압의 브라우저 표시는 C-25에서 다룬다. 전압에 따른 구동 허가 정책은 변경하지 않았다.
