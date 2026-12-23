# C-38 · 센서 기록과 공중 모터 시험을 함께 쓰기 위한 검토

2026-12-24 · STM32 C-32 `b55a995f` · ESP32 C-25 `0ffb0ff0` · PC 재현과 설계

**첫 구현은 모터 차단을 유지한 채 STM32가 전압·전류·온도를 같은 시간축에 기록하도록 한다.** 그 기록을 검증한 다음 공중에서 한쪽 모터만 구동할 수 있는 별도 시험 설정을 추가하는 순서를 제안한다. C-38에서 보드 소스, 타이머, 듀티, 배선은 바꾸지 않았다.

## 지금 구동이 막히는 지점

| 담당 | 현재 코드가 하는 일 | PC에서 확인한 결과 |
|---|---|---|
| STM32 빌드와 초기화 | [main.h](../../03_Firmware/stm32_uart_mvp/Core/Inc/main.h#L89)에서 K1·센서 전용은 1, 구동 시험은 0이다. [조합 검사](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L62)와 [PWM 초기화 분기](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1189)가 있다. | 구동 플래그만 켜거나 센서 전용만 끄면 조합 검사에서 거부한다. 현재 설정은 TIM4 PWM 시작을 건너뛴다. |
| STM32 명령 | [수신 처리](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2084)가 센서 전용 설정에서 PING과 DISARM만 허용한다. | 양쪽 전압이 높아도 ARM·CMD에 `SENSOR_LINK_ONLY`가 나온다. 비상정지 잠금이 먼저 적용될 수도 있다. |
| ESP32 시험 준비 | [화면 상태](../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L104)는 기동 문자열, [시험 진입](../../03_Firmware/esp32_wifi_link/main/bench/bench_trial.inc#L107)은 기동 상태 열거값을 검사한다. 두 경로 모두 최신 TEL, 유효한 엔코더, 정지와 DISARMED가 필요하다. | 아래 모의 입력에서 기동 실패는 선택을 막았다. 기동 성공 상태에서는 K1 수신 여부와 별개로 선택 단계에 진입했다. |

[PC 재현 코드](../../03_Firmware/tests/sensor_drive_c38/test_c38.py)와 [ESP32 시험 어댑터](../../03_Firmware/tests/sensor_drive_c38/esp_gate.c)는 기존 C-25의 UART 입력 처리와 실제 ESP32 함수를 사용했다. 기동 상태를 주입하고 전용 사용권이 있다고 가정해 두 함수만 호출했다. 선택 이후의 통신, ARM, 실제 구동은 실행하지 않았다.

| 기동 | TEL 조건 | K1 | 선택 대상 | 화면 단계 / 내부 단계 |
|---|---|---|---|---|
| FAILED | FAULT·S0 잠금 | 양쪽 낮음 | 왼쪽 공중 | WAIT / IDLE |
| FAILED | DISARMED·정지 | 양쪽 높음 | 왼쪽 공중 | WAIT / IDLE |
| READY | FAULT·S0 잠금 | 양쪽 높음 | 왼쪽 공중 | WAIT / IDLE |
| READY | DISARMED·정지, 수신 후 249 ms / 250 ms | 양쪽 높음 | 왼쪽 공중 | READY / SELECT, 경계부터 WAIT / IDLE |
| READY | DISARMED·정지 | 양쪽 낮음 또는 미수신 | 왼쪽 공중 | READY / SELECT |
| READY | DISARMED·정지 | 양쪽 낮음 | 지면 직진 PI | READY / SELECT |

[C-36 현장 기록](../../assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/README.md)의 417회 조회가 모두 FAILED였다. 그중 최신 TEL이 있는 415회는 모두 S0 잠금·좌우 출력 및 속도 0·err와 drop 0이었다. 해당 기동에서는 정지 상태의 센서 관측이 가능했다. 기동 성공을 요구하는 시험으로 넘어갈 수는 없다. 이 현상의 원인과 C-28의 통신 문제 사이의 관계는 결정하지 않았다.

## 시간축에서 생기는 두 가지 차이

### 전압 조회와 USB 기록

[C-36 USB 원본](../../assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/raw.bin)에 100 ms 전류 블록 622개, 연속 10블록 온도 평균 62개가 있다. [ESP32 조회 원본](../../assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/status.jsonl)에서 같은 순번과 STM32 시각에 대응하는 서로 다른 K1 표본은 414개다. 나머지 208개에 대응하는 전압은 이 조회 파일로 복원할 수 없다. 조회 간격과 UART 송신 간격이 다르므로 이 차이로 통신 손실률을 계산하지 않는다.

- [USART1](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L385)은 명령 응답, TEL, 자이로, K1 순이다. 대기 중인 K1은 새 값으로 대체되며 송신 대기가 50 ms를 넘으면 폐기한다.
- [USB 진단 송신](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L740)은 USART2를 사용한다. [전류·온도 인출](../../03_Firmware/stm32_uart_mvp/Core/Src/k1_runtime.inc#L90)은 최신 블록을 선택하고 송신 성공 전에 인출 순번을 갱신한다. [C-32 모의 시험](../../03_Firmware/tests/temperature_adc_c32/host.c#L47)에서 10번째 인출을 건너뛰면 다음 블록에 온도 평균이 따라오지 않고 오류 수가 증가했다. C-38에서는 원본 사본에서 평균 한 줄을 빼자 판독기가 누락을 검출했다.
- C-36의 178,417바이트를 62.2초로 나누면 초당 약 2,868바이트다. [115200 8N1](../../03_Firmware/stm32_uart_mvp/Core/Src/usart.c) 기준 평균 약 25%다. 정지 상태의 평균값으로 구동 중 최악 지연과 전송 성공을 보장할 수 없다.

### PWM과 전류 측정 시점

[타이머 클록](../../03_Firmware/stm32_uart_mvp/stm32_uart_mvp.ioc#L261) 84 MHz, [TIM2와 TIM4 설정](../../03_Firmware/stm32_uart_mvp/Core/Src/tim.c#L46), [ADC1 외부 트리거](../../03_Firmware/stm32_uart_mvp/Core/Src/adc.c#L51), [200회 스캔](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L109)을 대입했다. 계산식은 [ST AN4013 Rev 15, 인쇄·PDF 14쪽 §2.2 내부 클록의 Update_event 식](https://www.st.com/resource/en/application_note/an4013-stm32-crossseries-timer-overview-stmicroelectronics.pdf#page=14)을 따랐다.

- TIM2는 42,000클록마다 ADC 스캔을 시작한다. TIM4 PWM 한 주기는 4,421클록이다. ADC는 초당 2,000회, PWM은 약 19,000.23 Hz다.
- `2 × 42,000 = 19 × 4,421 + 1`이다. 한 채널의 스캔 두 번마다 PWM에 대한 상대 위치가 한 클록씩만 밀린다. 100 ms 동안 짝수·홀수 표본이 두 구간에 모인다. 채널별 순차 변환에 따른 고정 지연은 각 구간의 시작 위치를 바꾼다.
- [전류 채널 설계 명세 §1~2](../../09_Electrical_Design/22_Current_Channel_Verification_Spec_2026-10-27_ko.md)의 R1·R2 12 kΩ, C1·C2 100 nF 후보를 1차 필터로 가정했다. [듀티 변환](../../03_Firmware/stm32_uart_mvp/Core/Src/motor_output.c#L23)에서 90‰를 입력하면 비교값은 397이다. 높이 1, 폭 397클록의 반복 펄스를 정상상태에서 필터에 통과시키고 시작 위상 4,421가지를 모두 계산했다.

| 100 ms당 스캔 | 스캔 간격 | PWM 한 주기에서 가장 넓은 표본 간격 | 필터 뒤 평균 범위, 입력 높이 기준 |
|---|---:|---:|---:|
| 현재 200회 | 42,000클록 | 2,112클록 | 8.9029~9.0572% |
| 비교용 192회 | 43,750클록 | 27클록 | 8.9795~8.9802% |

이상 펄스의 주기 평균은 8.9799%다. 표는 표본 위치의 영향을 설명하는 예다. 실물 필터 편차, 모터 전류 파형, 센서 응답과 ADC 취득 과정을 반영하지 않아 실제 전류 오차나 보정값으로 쓸 수 없다. **현재 타이머를 유지한다.** 비교안은 DMA 크기·평균 분모·기존 검증 자료에 영향을 주므로 실제 부하에서 편차가 확인될 때 다시 검토한다.

## 구현 순서와 완료 기준 제안

### C-39 · 구동 차단 상태에서 USB에 전압까지 남긴다

1. STM32가 [같은 DMA 절반을 읽을 때](../../03_Firmware/stm32_uart_mvp/Core/Src/k1_runtime.inc#L165) 전단·후단 전압과 판정, 전류 두 채널, 해당 회차의 온도 평균을 하나의 불변 복사본으로 보관한다. 기존 `CURRENT_ADC`와 바로 다음 줄 `TEMP_AVG` 형식을 유지한다. 그 뒤 별도 전압 줄에 같은 `seq`·`ms`, J7·J8 µV, K1 상태·사유·유효 여부를 남긴다. [기존 K1 인코딩](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L297)을 공유한다. 이렇게 하면 ESP32에 손대지 않고 기존 USB 판독기와 비교할 수 있다.
2. USB는 고정 크기 대기열에서 한 줄씩 비동기로 보낸다. 송신 중인 버퍼는 완료 전까지 보존한다. 기존 224바이트 버퍼에 세 줄을 한꺼번에 붙이지 않는다. 대기열 초과·송신 실패·기록 종료 전 미전송 수를 따로 남긴다. 기록을 기다리며 제어 루프를 막지 않는다.
3. PC는 기동별로 나눠 순번과 보드 시각을 모두 대조한다. 정상 기록은 전압과 전류가 1대1이고 온도는 연속 10블록마다 마지막 블록 시각에 붙어야 한다. 기록 중간의 누락·중복·역순·다른 기동 혼합·오류 상태를 검출한다. 앞뒤가 잘린 구간은 분석에서 구분하고 빈 전압을 이전 값으로 채우지 않는다.
4. PC 합격 조건은 정상·시간 카운터 순환·송신 지연·포화·센서 중단을 주입해 정상일 때만 완전한 기록이 되고, 모든 경우에 PWM 초기화 생략과 ARM·CMD 거부가 유지되는 것이다. 현재 C-36 자료에는 구간 전체의 J7·J8 원본이 없어 완전한 기록 시험에는 모의 DMA를 쓴다. 이후 사용자 빌드와 USB 단독 실측을 따로 확인한다.

### 이후 공중 시험 · 두 보드가 합의한 범위만 연다

- **설정과 권한**　센서 전용을 기본으로 보존한다. 새 공중 전용 설정은 조합을 명시하고 다른 모터 시험·일반 주행과 동시에 선택할 수 없게 한다. 양쪽 펌웨어가 호환되는 시험 종류와 기동 식별값을 확인해야 한다. 누락·불일치·재기동·기한 만료 시 선택권을 폐기한다. ESP32가 READY로 기동한 사실을 확인한다. FAILED가 지속되면 이 단계에서 멈추고 원인 분석 재개 여부를 결정한다.
- **허용할 동작**　처음에는 [기존 공중 시험](../../03_Firmware/shared/motor_bench.h#L27)에서 좌 또는 우 한쪽의 고정 듀티 전진 단발만 대상으로 한다. 한쪽씩 확인하면 센서 배선과 좌우 대응·전류 부호·비활성 궤도 움직임을 구분할 수 있다. 실제 듀티·시간은 이번에 정하지 않았다. 양쪽 동시, 반복·역전, PI, 지면 시험, 일반 속도·거리 명령은 닫는다. 기존 출력 상한과 정지 기준을 유지한다.
- **STM32 최종 검사**　화면 선택과 별도로 [수신·선택](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1702), ARM·영점 명령·시작, [유지 루프](../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1753), [출력 직전과 직후](../../03_Firmware/stm32_uart_mvp/Core/Src/motor_bench.inc#L74)를 검사한다. 고정 듀티 유지 중에는 출력 함수를 매번 호출하지 않는다. 마지막 출력값이 같을 때도 정지 조건을 검사해야 한다. 일반 명령·다른 시험 경로의 출력 쓰기를 허용하지 않는다. PING·DISARM과 물리 비상정지 경로는 유지한다.
- **전압과 센서**　[전압 분류](../../03_Firmware/stm32_uart_mvp/Core/Src/k1_voltage.c#L75)에서 `valid=1`인 PENDING과 REVIEW도 나온다. 첫 공중 시험의 시작·유지 조건으로 최신 BOTH_HIGH와 연속된 정상 ADC 수집을 추가하는 안이다. 새 전압 판정이 들어오면 즉시 재검사한다. 100 mV를 넘는 전후단 차이와 전압 변화가 REVIEW 또는 PENDING으로 이어질 수 있다. 이 관측 기준의 부하 적합성은 미검증이다. 판정이 흔들리면 시험을 중단하고 원본을 검토한다. 이 조건만으로 릴레이 접점이나 과전류 보호를 보증할 수 없다.
- **중단과 복귀**　[현재 루프](../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1285)에서 UART를 먼저 처리하고 ADC를 나중에 읽는다. [수집 중단](../../03_Firmware/stm32_uart_mvp/Core/Src/k1_runtime.inc#L32)은 TIM2 트리거를 멈춘다. 새 구성에서는 제어 직전 센서 상태를 확인하고 수집 중단·무효·기한 초과 감지 시 그 회차에 양쪽 PWM 0, 시험 종료, 권한 폐기, 사유 보존으로 이어지게 한다. S0·DISARM·키 해제·통신 만료·출력 불일치·비활성 궤도 움직임 등 기존 중단도 유지한다. 복구 시 자동 재출발은 없다.
- **PC 검증**　이전 버전 혼용, 사용권 상실, S0, 300 ms 명령 만료, 20 ms 초과 폴링 공백, DMA 정지, 시각 불연속, 전압 상태 이탈, 엔코더 이상, USB·UART 지연을 각 단계에 주입한다. 허용 전 출력 0, 중단 후 좌우 0 유지, 재승인 전 재시작 없음, 구동 허용 범위 밖의 모든 선택 거부를 확인한다. 실제 부하에서의 최악 지연은 PC에서 확정할 수 없다.

### 결과 판정

시험 종료 결과와 기록 품질을 구분한다. STM32에 기동·시험 번호, 실제 출력 시작·종료 시각과 중단 사유를 남기고 [DUTY_POINT](../../03_Firmware/stm32_uart_mvp/Core/Src/motor_bench.inc#L116) 및 정지 확인과 대조한다. 경계에 걸친 100 ms 블록과 1초 온도 평균은 정상 유지 구간에서 제외한다. [C-31](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)처럼 기동별·채널별 직전 무전류 기준을 따로 구한다. [설치 방향](../../assets/logs/pcb_design/2026-12-22_first_board/sensor_placement_c35/installed.md)에 따른 전진 중 양의 변화와 반대편 채널을 대조한다. 변화량이 잡음과 구분되지 않으면 부호 판정을 유보한다. 평균 전류로 순간 피크·스톨 차단을 판정하거나 온도 환산만으로 보호 한계를 정하지 않는다.

## 재검사

프로젝트 폴더에서 아래 두 명령을 실행했다.

```bash
python3 -B assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/replay.py
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/{k1_voltage_c24,k1_voltage_c25,current_adc_c29,temperature_adc_c32,sensor_drive_c38}
```

C-36 원본 해시·시간축·비교표 대조 통과. 기존 131건과 C-38 13건을 합한 144건 통과. 검사 대상은 현재 구현, 저장 자료와 모의 입력이다. 새 기록 방식과 구동 허용은 설계 단계다. [C-37 측정 범위](../../assets/logs/pcb_design/2026-12-22_first_board/motor_path_c37/README.md)를 넘어선 체결·절연, 실차 전류 부호와 부하 동작은 미검증이다.
