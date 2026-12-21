# 1호 쉴드 C-2 · STM32 전압 기록 모드로 전환

**지금은 두 곳을 함께 저장하고 CubeIDE에서 `stm32_uart_mvp`만 빌드해 줘.** 전원과 USB는 분리해 두고 Run과 다운로드는 보류해. ESP32와 쉴드 배선은 그대로 둬.

첫 측정에서는 전단과 후단 입력을 모두 0 V로 고정하고 PC가 두 채널의 값을 유효하게 받는지 볼 거야. [무전원 검사](51_RevA3_First_Board_Inspection_ko.md)에서 측정한 30.9 kΩ은 접지까지의 저항이야. 실제로 전압이 U2를 지나 STM32까지 전달되는지는 이후 한 채널씩 입력을 바꿔 확인해.

## 1. [main.h 89~92행](../../03_Firmware/stm32_uart_mvp/Core/Inc/main.h#L89-L92) · main()과 통신 모듈의 공통 설정

- **역할**　`main()`이 시작할 시험과 직렬 통신에 사용할 기능을 선택해.
- **연결**　`main.c`, `uart_mvp_protocol.c`, `speed_controller.c`가 이 설정을 함께 읽어. `main.c` 59~62행은 네 설정 중 하나라도 켜져 있으면 ADC 시험과 동시에 빌드되지 않도록 막아.
- **변경**　센서 링크 시험은 0으로 유지하고 듀티 시험, ESP32 자이로 전송과 링크 진단을 꺼. 기존 ADC 시험에서 USB 직렬 포트를 사용해.
- **교체 범위**　커밋 `41992eb3` 기준 89~92행 네 줄만 교체해. 88행 주석과 94행부터의 검사 코드는 유지해.

```c
#define TMR_SENSOR_LINK_BENCH_ENABLED 0U
#define TMR_DUTY_BENCH_ENABLED      0U
#define TMR_GYRO_STREAM_ENABLED       0U /* BNO085 to ESP32 over USART1. */
#define TMR_LINK_DIAGNOSTICS_ENABLED  0U /* Timing and runtime USB traces. */
```

## 2. [main.c 44행](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L44) · main()의 ADC 측정 선택

- **역할**　`main()`은 주변장치를 초기화하고 선택한 측정 루프를 실행해.
- **연결**　TIM2가 ADC 변환을 시작하고 DMA가 표본을 모아. `HAL_ADC_ConvHalfCpltCallback()`과 `HAL_ADC_ConvCpltCallback()`이 완료한 묶음을 세면 `main()`이 평균을 USART2로 보내. PC는 PA4를 J7 전단, PB0를 J8 후단으로 읽어.
- **변경**　기존 7채널 ADC 측정 루프를 켜. 이 루프는 정상 동작 중 모터 출력 초기화로 넘어가지 않아.
- **교체 범위**　커밋 `41992eb3` 기준 44행 한 줄만 교체해. 43행과 45행 이후를 그대로 두고 47~48행 모터 시험 두 항목은 0U를 유지해.

```c
#define TMR_ADC_BENCH_ENABLED               1U
```

## 확인 기준

1. 두 파일을 저장하고 빌드해. 오류가 없고 새 경고가 없는지 확인해 줘. 설정 충돌이 뜨면 위 두 곳을 확인하고 기존 `#error`는 남겨 둬.
2. 이후 보드에서 확인할 때는 약 100 ms마다 `ADC_BLOCK`의 `seq`가 증가하고 `valid=1`인 행에서 `pa4_x100`과 `pb0_x100`을 함께 읽어. `valid=1`은 데이터 수집 결과이므로 실제 영점은 전압계와 대조해. 기존 코드에는 IMU 기동 확인도 남아 있어. IMU 메시지와 ADC 결과는 따로 판독해.
3. 새 묶음이 300 ms 동안 없으면 `block_timeout`이 발생해. 오류 시 타이머와 ADC를 중지하고 `valid=0` 및 사유 전송을 시도한 뒤 오류 처리에 들어가. 누락된 값이나 무효 행을 0 V로 취급하지 않아.

[PC 환산기](../../04_PC_Serial_Control/tools/export_adc_blocks.py)는 저장된 `ADC_BLOCK` 원본을 사용해. 단일 채널 `ADC,`만 처리하는 `record_adc.py`를 사용하면 이번 형식이 누락돼. 아직 기판의 ADC 측정이나 PC 수신을 확인한 단계는 아니야.
