# C-54 · 왼쪽 공중 전진 요청이 PWM 출력 전에 중단됨

2026-12-26 19:56:36~20:05:39 KST · RevA.3 1호 · [설치판 C-48](../air_drive_c48/README.md) 유지 · 왼쪽 전진 90‰, 목표 5초, 한 번

**STM32가 ARM 단계에서 `sensors`로 중단했다.** 구동 시작과 종료 시각은 모두 0이다. 사용자는 움직임 없음, S0 잠금·S1 OFF와 두 보드 소등을 보고했다. 평소의 종료 약속에 따라 배터리와 셀 알람 분리를 포함한 보고로 기록했다. 모터 B+선은 와고에 체결된 상태다. PC도 양쪽 저전압 복귀와 USB 수신 종료를 확인했다. 이번 결과로 9% 기동 가능 여부, 방향, 제동 또는 실부하 전류를 평가할 수 없다.

[중단 시점 재생](monitor.html) · [브라우저 JSON](TMR_C48_1798282868149.json) · [USB·HTTP 원본](usb/) · [오프라인 대조](verify.py) · [직전 C-53 재시도](../pre_relay_c53_retry/README.md)

## 세 기록에서 확인한 순서

| 기준 시계 | 관측 |
|---|---|
| PC 19:58:06~20:00:22 | STM32 재기동 후 `RESTART + DISARMED`. ESP32 기동 번호가 바뀌면서 `MATCH + DISARMED + J7_ONLY` 122건 확인 후 양쪽 고전압에 진입했다. |
| 브라우저 경과 0~120ms | 왼쪽 선택과 유지 요청 모두 접수. STM32 회신 2건. |
| STM32 172034ms | [USB 원본](usb/raw.bin) 13582행에 `AIR48,base=3530945318,tag=MXULF090050143,phase=2,on=0,off=0,end=172034,reason=sensors` 한 건. 같은 보드 시각의 상태는 ARMED, 명령 번호 3530945319, 좌우 PWM·속도·누계 0. ADC 순번 1718의 J7 12.531034V, J8 12.531505V, 자이로 직전 표본 경과 50ms. |
| STM32 172090ms | 새 S41 제안 시각이 중단보다 56ms 뒤다. ESP32는 CANCEL을 보고했다. |
| STM32 172113~172234ms | 정지 명령 3530949413 응답 후 172134·172234ms 두 표본으로 정지 확인. 같은 STM32 기동 번호 3489979851과 시험 번호 범위를 대조했다. |
| 브라우저 경과 371ms | 최종 문구는 ‘중단 · 정지 확인 · new_offer’. 시험 성공과 정지 회신 완료를 구분한다. |
| PC 20:01:29~20:05:39 | 중단 수신 약 32초 뒤 J8 하강과 S0 활성 보고, 20:01:38경 J7 하강. 20:02:58부터 양쪽 저전압 유지. 마지막 J7 16.182mV, J8 12.357mV. |

서로 다른 시계의 숫자를 직접 빼지 않는다. 재생 화면은 USB 표본에 그때 PC에 도착해 있던 HTTP 상태를 연결하므로 172034ms의 ARMED 상태가 두 표본 뒤에 나타난다. 스위치 조작 시각이나 물리 차단 지연은 측정하지 않았다.

## 원인 후보와 PC 재현

[메인 루프](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1496-L1506)가 새 ADC 블록을 처리한 뒤 UART를 처리한다. 그사이 하드웨어가 다음 버퍼로 넘어가면 [검사 함수](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L978-L985)의 완료 순번 또는 [읽기 가능 영역](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/k1_runtime.inc#L68-L77)이 직전 발표값과 달라질 수 있다. [공중 시험 제어](https://github.com/pr0ved99/TIL/blob/9668e74873e5e084ff23519923303e0cdcc7dbd1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L84-L100)는 이를 다른 센서 조건과 함께 `sensors`로 분류한다. [중단 처리](https://github.com/pr0ved99/TIL/blob/9668e74873e5e084ff23519923303e0cdcc7dbd1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L25-L45)가 보드 대조를 초기화한 뒤 [ESP32](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2470-L2481)가 시험 중 새 제안을 받으면 `new_offer`를 표시한다.

[PC 모의 시험](../../../../../03_Firmware/tests/air_drive_c48/test_c48.py#L226-L239)과 [ADC 순서 주입](../../../../../03_Firmware/tests/air_drive_c48/stm.c#L71-L98)에서 정상 범위의 동일한 입력으로 실제 C 처리 함수를 실행했다. 실제 시각을 복제하지 않고 ARM 중 100ms 주기의 두 경계에 처리 순서를 배치했다.

| 검사 시점 | STM32 | ESP32에서 먼저 받은 메시지에 따른 결과 |
|---|---|---|
| 새 ADC 블록 처리 완료 | 모의 전진 5초 완료 | 두 경우 모두 LINK_OK |
| DMA 완료 인터럽트 처리 후 새 블록 반영 전 | ARM 중단, sensors, PWM 0 | 새 제안이 먼저면 new_offer, 정지 상태가 먼저면 link_inputs |
| DMA 버퍼 전환 후 인터럽트 처리 전 | ARM 중단, sensors, PWM 0 | 같은 두 결과 |

실물과 같은 증상을 만들 수 있음을 확인했다. 실물의 중단 순간에 DMA 잔여량, 완료·반영 순번, 개별 검사 결과와 100ms 단위 온도 입력 평균은 저장되지 않았다. 시간 일치만으로 원인을 확정할 수 없다.

## 범위와 다음 작업

- HTTP 3,538건 모두 좌우 PWM 0, 전압이 포함된 3,537건은 USB와 일치했다. 양쪽 고전압 675쌍에서 J3 1.655581~1.656707V, J4 1.654920~1.655932V, 온도 평균 68쌍에서 J5 약 26.02~26.06°C, J6 약 25.72~25.75°C다. 무전류 기준 자동 보정은 하지 않았다.
- 기동 직후 UART 누계 1은 STM32 재기동 후 0이다. USB 판독 누계 2건은 재기동 때 SENSOR_LINK와 IMU_PKT가 합쳐진 줄, 111986ms의 잘린 자이로 머리글에 따른 순번 공백이다. 둘 다 양쪽 고전압 진입 전에 발생했다. HTTP 실패 17건을 보존했다. 전단 전압 상승 부근 좌 −2·우 −1, 하강 부근 각 +1카운트 변화는 시험 구간과 구분한다. 핀 파형을 직접 측정하지 않았다.
- **실물 반복 보류.** 다음은 STM32에서 최초 실패 조건과 DMA 상태를 구분하고 정상 표본 전환과 실제 누락·덮어쓰기·지연을 구분하는 PC 검증이다. 유효한 새 표본을 확인하기 전 출력 금지, 전압·센서·비상정지·통신 차단을 유지한다. 현 설치판은 과전류·과열 자동 차단이 없다. 모터 통전 중 리셋하지 않는다.
- 이 폴더에서 `sha256sum -c SHA256SUMS`, `python3 -B verify.py`로 재검사한다. `--write-page`는 재생 HTML을 다시 생성한다. Chrome에서 두 화면 폭으로 12개 시점을 확인했다. 프로젝트 루트에서 `python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/air_drive_c48 04_PC_Serial_Control/tests/test_monitor_c46.py` 110건 통과. C-48 안내서 대조 39개 블록 일치. PC 모의 시험 커밋 `9dac9fe0`. 보드 소스 변경·빌드·설치나 실물 재시험은 없었다.
