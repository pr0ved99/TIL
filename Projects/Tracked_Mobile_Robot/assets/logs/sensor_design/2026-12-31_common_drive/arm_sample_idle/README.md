# DV1 · 첫 상태 보고 수정판 Run과 USB 통신 확인

2026-12-31 KST · STM32 `fc72ae02` · [수정 이유와 PC 비교](../../../../../03_Firmware/tests/common_drive/drive_arm_sample.md) · [ELF 대조·USB 원문·Wi-Fi 응답](capture.zip) · [ROS 2 단독 우회전 1차](../ros2_turn_01/README.md)

**사용자가 STM32 Run 완료와 MATCH를 보고했다.** PC에서 ESP32 재기동 뒤 31초간 208건 연속 MATCH와 비상정지·양쪽 저전압·좌우 0을 확인했다. 이번에는 상태와 이력만 읽었다. 제어권을 열거나 속도를 보내지 않아 첫 ARMED 보고와 첫 SET 접수는 실물에서 확인하지 못했다.

## 빌드 대조

04시 15분 55초의 STM32 Debug 오브젝트에서 `TMR_TRACK183_ENABLED=1`, `TMR_AIR48_ENABLED=0`을 읽었다. ELF SHA-256은 `537c92afe0e31e58b0902507c9aba80467e20c0e21b04781751fd9b4cfa6a9e2`다. ZIP의 `build.txt`에 크기·해시·정의와 주소, `asm.txt`에 [uart_mvp_process](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2801-L2817)의 기계어를 보관했다.

활성 DV1에서 단계가 A48_ARM이고 승인 표식이 없을 때 0x0800d690의 분기가 0x0800d6a4의 send_tel 호출을 건너뛰고 0x0800d6a8의 uart_tx_poll로 이어진다. 로컬 ELF와 사용자 Run 보고를 대조했다. 플래시를 직접 읽어 검증하지 않았다.

## 두 보드의 통신

| PC 시각 | 읽기 전용 상태 조회 | 관찰 |
|---|---:|---|
| 04시 16분 26.245초~17분 44.683초 | 522건 | ESP32 3929633116이 이전 STM32 번호 3618406982를 기억해 RESTART가 유지됐다. |
| 04시 17분 45.444초~48.952초 | 조회 만료 6건 | ESP32 기동 전환과 겹쳤다. USB 표본은 계속 들어왔다. |
| 04시 17분 49.073초~18분 20.215초 | 208건 | ESP32 2669718007, STM32 565267996. 모두 TRK183·READY·MATCH였다. |

- 상태 730건 모두 ESTOP_ACTIVE·BOTH_LOW·엔코더 유효, 좌우 PWM·CPS와 err·drop 0이었다. MATCH 구간에서 J7·J8 최대는 각각 21.592·15.476 mV였고 STM32 보고의 최대 나이는 100 ms였다.
- USB 결합 표본 1,142건의 STM32 시각은 23,234~137,334 ms로 100 ms씩 증가했다. 전부 IMU OK, USB 오류 0이었다. 첫 수신 줄 앞부분은 깨져 있다. 무선 상태와 짝이 없는 USB 표본 43건은 MATCH로 세지 않았다.
- 무선 이력 TEL 1,183건은 조회 이전 보관분도 포함한다. 첫 조회 범위보다 앞선 30,876개 항목을 제외하고 수집 중 이력 누락·판독 오류와 주행 기록은 0건이다. 상태 조회와 이력은 합산하지 않는다.

기록기는 PC에서 종료했다. [재기동 표시가 유지되는 조건](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2589-L2603) 때문에 RESTART 구간에 보인 번호는 ESP32가 기억하던 값이다. 실제 STM32의 추가 재기동 여부는 USB의 연속 시각으로 대조했다.

## 오프라인 재생

프로젝트 루트에서 다음 명령을 실행한다. 두 프로그램 모두 저장 파일만 읽는다.

~~~bash
data=$(mktemp -d)
unzip -q assets/logs/sensor_design/2026-12-31_common_drive/arm_sample_idle/capture.zip -d "$data"
python3 -B 04_PC_Serial_Control/tools/monitor_c46.py "$data/post_run"
python3 -B 04_PC_Serial_Control/tools/monitor_wifi183.py "$data/wifi" --replay "$data/post_run/wire.jsonl"
~~~
