# DV1 카펫 우회전 5차 · 2초 시간 종료와 정지 확인

2026-12-31 02:20~02:25 KST · [STM32 변경과 설치 근거](../../../../../03_Firmware/tests/common_drive/drive_mailbox.md) · [원본 7개](capture.zip) · [오프라인 대조](review.py)

**PI 주행 한 번에서 STM32가 2,000 ms 동안 양쪽 출력을 유지하고 PWM을 17회 갱신했다.** 브라우저는 `STM32 TIME_LIMIT · 정지 확인`으로 끝났다. [4차](../browser_pi_04/README.md)에서 422 ms에 발생한 `apply_late`와 뒤이은 `link_inputs`는 이번에 재현되지 않았다.

5초 비교를 안내했지만 브라우저 저장 설정·실행 설정·BEGIN의 시간 값이 모두 **2초**다. 사용자가 설정한 경위는 확인되지 않았다. 실제 5초 지속이나 반복 신뢰성, ROS 2 전환까지 검증한 결과로 확대하지 않는다.

## 구동과 정지

- STM32 `cf2df20f` Run 보고와 [USB 동시 기동](../mailbox_idle/README.md) 이후 ESP32는 기존 설치판을 유지했다. 구동 전 보드 기동 번호는 ESP32 3314699481, STM32 3809190157이고 브라우저 제어 세션은 1이다.
- 지면 PI, 좌 +500·우 −500 CPS, 기동 15% 250 ms, FF 15%, 상한 18%, Kp 0.1, Ki 0.2, 기존 적분 한계로 실행했다. 출력 중 TEL 20개 모두 좌 PWM 양수·우 음수다. 엔코더와 자이로 Z축 변화는 우회전과 일치한다. 사용자는 시험 완료와 S0·S1 종료를 보고했다. 실제 회전 방향을 따로 서술하지는 않았다.
- USB 종료 행과 ESP32가 수신한 종료 요약이 일치한다. `on=50634`, `off=end=52634`, `reason=time`, `changes=17`, 종료 직전 PWM은 좌 +15.0%·우 −16.5%다.

| STM32 시각 | 출력 종료 기준 | 관측 |
| --- | --- | --- |
| 52,636 ms | +2 ms | 좌우 PWM 0, 속도 +580·−450 CPS |
| 53,036 ms | +402 ms | 좌우 속도 0, 엔코더 +794·−753 |
| 53,136 ms | +502 ms | 출력·속도 0 유지, 엔코더 두 값 동일 |

ESP32는 같은 요청의 `OUTPUT_OFF`를 받은 뒤 409 ms 후 `STOPPED`를 받았다. [정지 판정 코드](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L30-L59)는 100 ms 간격의 정지 표본 두 개까지 대조하고 제어권을 반납한다. [표시 코드](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_view.inc#L8-L15)와 브라우저 최종 `LINK_OK`가 이 완료 조건에 부합한다. 표본 시각만으로 물리적으로 완전히 멎은 순간을 정밀하게 정할 수는 없다.

## 회신이 늦을 때의 동작

ESP32 시각으로 BEGIN 이후 SET을 집계했다. SET 기록 시점은 `uart_write_bytes` 반환 후다.

| 측정 구간 | 건수 | 최소 | 중앙 | 최대 |
| --- | ---: | ---: | ---: | ---: |
| WebSocket 수신 → SET 기록 | 40 | 1 ms | 2 ms | 5 ms |
| 인접한 SET 기록 간격 | 39 | 57 ms | 66 ms | 76 ms |
| SET 기록 → 해당 접수 회신 수신 | 39 | 19 ms | 20 ms | 43 ms |

- 16번 목표는 25 ms 뒤 접수 회신이 왔다. 37번은 43 ms 뒤 한 회신에 접수 37·적용 37·`APPLIED`가 함께 들어왔다. [회신을 보내기 전에 최신 상태를 반영하는 코드](https://github.com/pr0ved99/TIL/blob/55493c21144022be90264552d9d5183199247f2c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L29-L62)와 일치한다. 이 왕복 시간에는 전송과 회신 대기도 들어간다. STM32 내부에서 속도 표본 검증 후 PWM 적용까지의 20 ms 기한과 직접 비교할 수 없다.
- 마지막 접수 순번은 39, 적용 순번은 38이다. 40번 SET 기록 1 ms 뒤 39번의 시간 종료 회신이 도착했다. 40번의 개별 접수 회신은 없었다. ESP32가 [종료와 교차한 요청을 정리](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L13-L25)하고 39번의 정지 회신을 대조했다. 40번이 STM32에 도달한 시각은 알 수 없다.
- SET은 모두 같은 목표였다. PWM 변경 횟수는 속도 표본에 따라 듀티를 실제로 바꾼 횟수다. 접수·적용 순번과 구분한다. 출력 중 TEL의 명령 나이 최댓값은 53 ms다.

## 기록 범위와 재생

USB 2,905행, 주행 기동의 TEL 2,259행이다. 첫 USB 행 앞에 일부 바이트가 있다. 이전 ESP32 기동의 `X,rx` 한 건과 재접속 직후 1~62번 공백이 있다. 새 기동의 63~9,231번은 연속이며 BEGIN은 1,860번이다. PC 조회 지연 기록은 `wifi.log`에 남겼다. STM32 시각 49,934 ms부터 53,234 ms 직전까지 K1과 자이로 각 33행의 원문이 USB와 Wi-Fi에서 일치했다. 주행 중 TEL의 보드 대조 표시는 [이전 대조 시각 경과로 STALE](../../../../../03_Firmware/esp32_wifi_link/main/bench/track183_history.inc#L27-L34)이며 구동 종료 뒤 MATCH로 돌아왔다.

종료 전 마지막 상태 100건은 모두 MATCH·ESTOP_ACTIVE·양쪽 저전압·좌우 출력과 속도 0이었다. 마지막 USB 전압은 전단 0.023 V, 후단 0.013 V다. 두 USB 분리와 PC 기록 종료를 확인했다. 브라우저 JSON 원본은 사용자 위치에 보존했다.

프로젝트 루트에서 아래 명령으로 재생한다. 보드에 연결하지 않는다.

~~~sh
python3 -B assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_05/review.py
~~~
