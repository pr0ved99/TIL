# DV1 · 종료 회신 순서 수정판의 STM32 빌드와 USB 기동

2026-12-31 KST · STM32 `62ba191f` · [변경 이유와 PC 검사](../../../../../03_Firmware/tests/common_drive/drive_off_order.md) · [ELF 대조와 USB·무선 원본](capture.zip) · [수정 전 우회전 3차](../ros2_turn_03/README.md)

**사용자가 STM32 빌드·Run 완료와 MATCH·정지를 보고했다.** ESP32 재기동 뒤 30.640초 동안 상태 응답 205건 연속으로 MATCH가 유지됐다. PC는 상태와 이력만 읽고 기록을 종료했다. 주행 명령을 보내지 않아 출력 종료 시 회신 순서와 제어권 정상 반납은 이번 기록으로 판정할 수 없다.

## Debug 빌드 대조

04시 55분 08초에 만들어진 `uart_mvp_protocol.o`의 디버그 정보에서 `TMR_TRACK183_ENABLED=1`, `TMR_AIR48_ENABLED=0`을 확인했다. 같은 시각 로컬 ELF의 SHA-256은 `83433df641809dddc04ccb9a9f2180cff1c188b8b6395123555e4873963c2263`이다. ZIP의 `build.txt`에 해시·시각·필드 위치·주소 대조, `asm.txt`에 두 함수의 기계어를 담았다. 보드 플래시를 직접 읽어 대조하지 않았다.

- [uart_tx_poll](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L587-L615)은 0x080073c0에서 회신 가능 여부를 확인한다. 가능하면 0x080073d0에서 회신을 준비하고, 길이가 유효하면 0x08007422의 정기 상태 보고 선택을 건너뛴다. 이미 송신 중인 프레임과 일반 응답 큐의 우선순위는 유지된다.
- [dv_feedback_ready](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2316-L2328)는 대기 회신이 있을 때 `dv`의 1·132·133바이트 위치에서 종료 진행 여부, 상태, 사유를 검사한다. 종료 중이고 상태가 OUTPUT_OFF(3)이며 사유가 NONE(0)과 다르면 0x0800cc3c에서 참을 선택한다. 나머지 대기 회신은 0x0800cc40부터 수신 줄과 버퍼를 검사한다.

## 정지 상태에서의 통신

| PC 시각 | 무선 조회 결과 | 기동과 상태 |
|---|---:|---|
| 04시 57분 11.651초~58분 30.541초 | 526건 | ESP32 4219453710이 [이전 STM32 번호 1285982297을 기억](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2589-L2603)해 RESTART가 유지됐다. |
| 04시 58분 31.202초~35.409초 | 이력 1건·상태 6건 응답 만료 | ESP32 기동 전환과 겹쳤다. STM32의 USB 표본은 계속 들어왔다. |
| 04시 58분 35.521초~59분 06.161초 | 205건 | ESP32 2215783202와 STM32 4270154672가 TRK183·MATCH로 일치했다. |

- 상태 응답 731건 모두 READY·ESTOP_ACTIVE·BOTH_LOW였다. 엔코더와 전압 표본은 유효했고 좌우 PWM·CPS와 err·drop은 0이었다. MATCH 구간 J7·J8 최댓값은 각각 20.945·15.297 mV, STM32 상태 보고의 최대 경과 시간은 99 ms였다.
- USB 결합 표본 1,147건 모두 양쪽 저전압이었다. STM32 시각은 110,435~225,035 ms로 100 ms씩 증가했다. 수집 시작 시 첫 줄 앞부분이 깨져 첫 표본에는 IMU·USB 오류 정보가 없다. 나머지 1,146건 모두 IMU OK·USB 오류 0이었다. 무선 상태와 짝이 없는 USB 표본 48건은 보드 일치 건수에 넣지 않았다.
- 무선 이력의 TEL 1,184건에는 수집 시작 전 보관분도 있다. 첫 조회 범위 이전의 이력 41,871개를 제외하고 수집 중 이력 누락·판독 오류와 주행 기록은 0건이었다. 상태 조회와 이력은 별도로 집계했다.

## 원본 재생

프로젝트 루트에서 실행하면 임시 폴더의 저장 파일만 읽는다.

~~~bash
data=$(mktemp -d)
unzip -q assets/logs/sensor_design/2026-12-31_common_drive/off_order_idle/capture.zip -d "$data"
python3 -B 04_PC_Serial_Control/tools/monitor_c46.py "$data/idle"
python3 -B 04_PC_Serial_Control/tools/monitor_wifi183.py "$data/wifi" --replay "$data/idle/wire.jsonl"
~~~
