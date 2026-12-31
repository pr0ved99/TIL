# DV1 단독 9차 · 우회전 중 ROS 2 제어 소켓 종료

2026-12-31 16시 10분 KST · [검증 71](../../../../../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md) · [8차](../ros2_turn_08/README.md) · [원본 묶음](capture.zip) · [재검사](review.py)

**카펫에서 잠깐 우회전한 뒤 정지했고 재출발하지 않았다.** 사용자가 움직임과 전원 종료를 확인했다. ROS 2 제어 소켓이 닫힌 뒤 STM32가 `cancel`로 출력을 끈 사실과 양쪽 정지를 별도의 USB·Wi-Fi 기록으로 확인했다. 닫힌 조작창에서는 정상 반납 회신을 받을 수 없어 ‘제어 연결 끊김 · 정지 미확인’으로 끝났다.

## 조건과 판정

두 USB로 보드에 전원을 공급했고 모터는 배터리로 구동했다. STM32 `62ba191f`·ESP32 `32eed90d`를 유지했다. [PC 조작창](../../../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md) `b4c02cf8`에서 제어 소켓 하나만 닫는 시험을 1회 진행했다. 좌 +500·우 −500 CPS, 기동 15% 250 ms, FF 직접 15%, 상한 18%, Kp 0.1·Ki 0.2, 적분 기존 한계, 출력 상한 2초다.

- **PC**　16시 10분 56.941초 버튼 입력 후 56.953초에 세션 기록을 시작했다. RUN 1건과 SET 12건이 모두 승인됐다. STM32 27,643·27,743 ms 두 표본에서 좌우 PWM +15·−15%, 속도 +380·−330 CPS와 제어권을 확인했다. 세션 경과 1,119 ms에 소켓을 닫았고 RELEASE·재접속·목표 재전송은 없었다.
- **STM32**　기동 번호 4144109845, 시작 순번 1033616411이다. 출력은 27,545~27,857 ms로 총 **312 ms**였다. PI 갱신 1회, 마지막 PWM +17.0·−16.7%, 누적 +121·−110카운트, 종료 사유 `cancel`이다. PC에서 소켓 종료를 기록한 뒤 약 26.3 ms 후인 16시 10분 58.098초에 USB 결과 행을 받았다. 이 시차에는 로그 전송과 수신 처리가 포함되며 실제 차체 정지 시간은 별도로 본다.
- **ESP32**　기동 번호 1434600443, ROS 2 제어 번호 1이다. 무선 이력 892~984에서 BEGIN 1건, SET 1~12, FEEDBACK 1~16이 이어졌다. END는 없었다. 마지막 접수·적용 순번은 모두 12다. ESP32 수신 시각 23,562 ms에 `OUTPUT_OFF · FAULT`, 23,920 ms에 `STOPPED · FAULT`를 받았다. 두 회신의 수신 간격은 358 ms다.

## PWM 차단과 실제 감속

| STM32 출력 차단 후 | 좌·우 PWM | 좌·우 CPS | 좌·우 누적 카운트 |
|---|---|---|---|
| 86 ms | 0·0 | +330·−360 | +119·−110 |
| 186 ms | 0·0 | 0·−40 | +112·−110 |
| 286 ms | 0·0 | −60·0 | +112·−110 |
| 386 ms | 0·0 | 0·0 | +112·−110 |
| 486 ms | 0·0 | 0·0 | +112·−110 |

차단 후 같은 기동에서 100 ms 간격 상태 보고 2,198건이 이어졌다. 모두 좌우 PWM 0, `CANCEL`, 마지막 명령 번호 1033620506(시작 순번 +4095)이었다. 정지 표본 두 개 이후 S0 잠금 상태인 37,643 ms에 오른쪽만 +1카운트가 기록됐다. 원인은 확정하지 않았다. 추가 출력은 없었다.

16시 11분 05.438초에 S0 잠금을, 16시 12분 20.207초에 양쪽 저전압을 관측했다. 16시 14분 37초 기록 종료 전 마지막 100건은 모두 `CANCEL · ESTOP_ACTIVE`, 양쪽 저전압·좌우 0이다. 사용자는 전원 종료를 보고했다. 기록기 종료 후에도 PC는 두 USB 직렬 장치를 인식했다.

## 종료 경로와 범위

ESP32는 [세션 닫힘](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L61-L66)에 [제어권 회수와 정지 요청](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L32-L47)을 처리하고 [취소 문자와 DISARM](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_trial.inc#L501-L503)을 보낸다. STM32는 [0x18 수신](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2725-L2732) 시 [진행 중 출력을 cancel로 종료](https://github.com/pr0ved99/TIL/blob/05c5c1449e8e9dedfc06f0abc37aebbb9a5ad3bb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L130-L134)하고 [FAULT로 분류](https://github.com/pr0ved99/TIL/blob/05c5c1449e8e9dedfc06f0abc37aebbb9a5ad3bb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L81-L103)한다. 실측된 사유와 예약된 DISARM 번호가 이 경로와 일치한다. 8차의 정상 RELEASE와 구분한다.

실물에서는 Wi-Fi와 UART를 유지한 채 제어 소켓만 닫았다. 재접속 후 이전 세션과 명령의 거부는 [PC 모의 검사](../../../../../03_Firmware/tests/track_183/test_drive_no_restart.py)에서만 확인했다. 통신망 전체 단절, 실물에서의 명령 재전송, 정지거리나 최악 정지 지연은 이번에 측정하지 않았다.

## 기록 품질과 재검사

- 새 ESP32 기동의 무선 이력 번호 1~9,763은 연속이다. 이력 974의 [K1 순번 공백 표시](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2289-L2307) `X,gap`은 ESP32 시각 23,651 ms로 OUTPUT_OFF 수신 **89 ms 뒤**다. 같은 구간 STM32 USB의 K1 274~278은 모두 BOTH_HIGH, 두 전압 약 12.43~12.46 V다. 차단 전 전압 이상을 뒷받침하지 않는다. 공백 원인은 미확정이다.
- 이전 기동의 수집 시작 전 이력 34,606건과 기동 전환 중 `X,rx` 1건을 구분했다. USB 2,998표본 재생 시 재기동 경계 K1 9208번 행과 기록 종료 경계의 마지막 미완성 행이 검출됐다. 새 기동 USB 1~2,474번은 연속이다.
- 프로젝트 루트에서 `python3 -B assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/review.py`로 재검사한다. 압축한 10개 파일을 원본과 바이트 단위로 대조했다. 묶음 SHA-256은 `00aef3438b3ba9cb079feedc42e70d03b07c4937daca6b4d2e177efd1d9ab7e3`이다.
