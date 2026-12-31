# C-56 · 왼쪽 전진 명령 35ms 뒤 오른쪽 엔코더 한 카운트로 중단

2026년 12월 26일 20시 48분 11초~20시 54분 32초 KST · [STM32 C-55](../air_adc_c55/README.md) 소스 `962a00a6` · ESP32 C-48 유지 · 공중에서 왼쪽만 9%·목표 5초 한 번

**중단 사유는 `idle_moved`다.** [C-54](../air_left_c54/README.md)는 PWM을 쓰기 전에 ARM에서 멈췄다. 이번에는 STM32가 ARM을 통과해 왼쪽 PWM을 요청했다. 35ms 만에 오른쪽 엔코더 누계가 0에서 −1로 바뀌어 출력을 껐다. 사용자는 작은 소리가 나고 눈에 보이는 움직임이 없었다고 했다. 9%로 왼쪽이 출발할 수 있는지, 오른쪽 축이 실제로 움직였는지는 판단할 수 없다.

[중단 시점 재생](monitor.html) · [USB 원본](usb/raw.bin) · [수신 시각](usb/rx.time) · [ESP32 상태](usb/status.jsonl) · [오프라인 검사](verify.py) · [PC 재현 3건](../../../../../03_Firmware/tests/air_drive_c48/test_c56.py)

## 두 번째 STM32 기동에서 일어난 일

| 보드 시각 | 근거 |
|---|---|
| 모터 전원 투입 전 | STM32 재기동 후 ESP32가 재기동했다. 새 ESP32에서 `MATCH + DISARMED + J7_ONLY` 146건을 확인했다. |
| 36,134ms | J7과 J8이 모두 높은 첫 ADC 표본. 좌우 누계 0에서 시험을 준비했다. |
| 58,665ms | USB의 마지막 출력 전 엔코더 원시값은 TIM3 32,768, TIM5 2,147,483,648이다. |
| 58,695~58,730ms | USB 7,141행의 왼쪽 태그 `MXULF090050143`, `phase=5`, `reason=idle_moved`. 펌웨어의 [출력 시작](https://github.com/pr0ved99/TIL/blob/13e0ca0f39c3fe4e5210b20c72f8a467bd4d14af/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L229-L239)과 [정지 호출](https://github.com/pr0ved99/TIL/blob/13e0ca0f39c3fe4e5210b20c72f8a467bd4d14af/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L28-L39) 기준이다. 단자 파형을 계측하지 않았다. |
| 58,734ms | ESP32가 받은 상태에 엔코더 시각 58,730ms, 누계 좌 0·우 −1, 속도 둘 다 0, DISARMED가 담겼다. [정지 조건](https://github.com/pr0ved99/TIL/blob/13e0ca0f39c3fe4e5210b20c72f8a467bd4d14af/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L144-L152)은 비선택 쪽 누계 변화 또는 속도 중 하나만 있어도 성립한다. |
| 58,765~58,834ms | USB TIM5도 2,147,483,647로 1 감소했다. 다음 속도 보고에서 오른쪽 −10 CPS가 보였다. |
| 59,034·59,134ms | 마지막 명령 번호 1,082,162,909에서 좌우 속도 0, 누계 0 / −1 유지. 사용자가 브라우저 JSON을 저장하지 못해 최종 문구와 별도 ACK 수신은 미확인이다. |
| 109,234~109,334ms | 후단 하강과 S0 잠금 신호 복귀. 정지 기록에서 후단 하강 표본까지 약 50.5초가 지났다. S0를 누른 실제 시각과 차단 지연은 이 기록으로 알 수 없다. |
| 191,634ms 이후 | 양쪽 저전압 유지. 마지막 J7 23.303mV, J8 15.241mV. 사용자가 정지·차단과 USB 분리·소등을 보고했고 PC에서도 두 장치가 사라졌다. B+선 체결 상태다. |

## 기록을 읽을 때

- HTTP 2,451건의 좌우 PWM은 모두 0이다. 58,534ms 다음 표본이 58,734ms여서 35ms 구간을 건너뛰었다. USB의 종료 행은 이 사이의 시작·종료 시각을 담는다. [Wi-Fi 기록](usb/wifi.log) 19건의 조회 실패와 시험 구간의 `STALE` 표시도 보존했다. STM32가 기록한 최초 사유는 `idle_moved`이며 두 번째 ESP32 기동의 오류 누계와 드롭은 0이다.
- ADC 3,811쌍과 USB 엔코더 3,810건을 수신했다. 종료 시 `pub=584, dma=584, ndtr=1470, sync=2`다. [C-55의 갱신 확인](../../../../../03_Firmware/tests/air_adc_c55/README.md)이 두 번 기록됐다. 이번에는 ADC 중단이 재발하지 않았다. 이 한 건으로 다른 시점의 ADC 동작을 보장하지 않는다.
- 양쪽 고전압 상태에서 56~58초 구간의 20개 블록을 기준으로 58,734ms 블록의 센서 출력은 J3 +1.624mV, J4 +0.297mV였다. J4는 직전 구간 분포 안에 있었다. 100ms 평균으로 순간 피크나 오른쪽 모터의 물리적 움직임은 판정할 수 없다.
- [C-51](../motor_supply_c51/README.md)처럼 이번에도 J7 상승 때 좌 −2·우 −1, 하강 때 추가 좌 +2·우 −2카운트가 관측됐다. 구동 시 오른쪽 −1은 재기동 후 전단과 후단이 안정된 시점에 새로 발생했다. 타이머의 [TIM3](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/tim.c#L92-L100)와 [TIM5](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/tim.c#L194-L202) 입력 필터 설정은 모두 0이다. 이 설정만으로 전기적 잡음을 원인으로 단정할 수 없다.

## 판정과 다음 작업

[PC 대조](../../../../../03_Firmware/tests/air_drive_c48/test_c56.py) `e5437635`에서 왼쪽 누계를 고정했다. PWM 시작 35ms 뒤 오른쪽에 −1 또는 +1을 넣으면 모두 `idle_moved`로 즉시 종료됐다. 두 누계를 고정하면 500ms에 `no_start`로 끝났다. 이는 같은 코드의 판정 경로를 재현한다. 실제 펄스의 발생 원인은 미확정이다.

재구동·오른쪽 시험과 듀티 변경을 보류한다. 비선택 쪽 정지 조건은 유지한다. 다음은 전원을 분리한 상태에서 오른쪽 엔코더 A/B와 접지 경로, 모터선과의 배치 및 접점을 검토하고, 기존 로그에서 전원 전환과 PWM 시작 시점의 카운트 변화를 비교하는 일이다. 필요하면 입력 파형과 축 움직임을 함께 비교할 방법을 정한다.

이 폴더에서 `sha256sum --check SHA256SUMS`, `python3 -B verify.py`로 대조한다. `--render`를 붙이면 재생 화면을 만든다. 프로젝트 루트에서 아래 PC 검사 125건이 통과했다.

```bash
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/air_drive_c48/test_c48.py 03_Firmware/tests/air_drive_c48/test_c56.py 04_PC_Serial_Control/tests/test_monitor_c46.py
```
