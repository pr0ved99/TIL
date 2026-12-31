# DV1 · 카펫 우회전 첫 요청에서 PWM이 나오지 않은 이유

**2026-12-30 23시 03분 46초, 실물 주행 미통과.** STM32가 속도 목표 세 개를 접수했다. 네 번째 목표로 갱신되기 전에 세 번째가 만료됐다. 기동 전 대기 중이라 좌우 PWM이 처음부터 끝까지 0이었다. 사용자의 미동작 관찰과 일치한다. 이번 기록으로 카펫 부하나 PI 성능을 평가할 수 없다.

[저장 원본](capture.zip) · [오프라인 대조](review.py) · [PC에서 확인한 종료 순서 수정안](../../../../../03_Firmware/tests/common_drive/target_expiry.md) · [첫 준비 시 화면 중단](../k1_stream/README.md)

## 대상과 결과

- 두 보드 `249fbff8`, PC 통합 기록기 `4e8a3f7a` 한 개와 브라우저 한 탭을 썼다. ROS 2는 실물에 연결하지 않았다. ESP32 기동 965003288, STM32 기동 1413167385, 제어 세션 1, 기준 번호 4155587498이다.
- 지면 PI, 좌 +500·우 −500 CPS, 기동 15%·250 ms, 상한 18%, 고정 FF 15%, Kp 0.1, Ki 0.2, 자동 적분 한계, 실행 2초였다. USB의 `TRK183`과 무선의 `R183` 모두 `phase=4,on=0,off=0,end=78775,reason=target_expired,changes=0`을 기록했다.
- [STM32](https://github.com/pr0ved99/TIL/blob/207a1a1299c687de17772db5a7e36c703d668dd0/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L17-L24)는 처음 출력한 시점부터 2초를 센다. 그 전에도 [목표 유효시간 200 ms](../../../../../03_Firmware/shared/drive_target_time.h#L7)는 적용된다. [새 방향 선택](https://github.com/pr0ved99/TIL/blob/207a1a1299c687de17772db5a7e36c703d668dd0/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L252-L272)에는 정지 표본 두 구간이 필요하고, [출력 시작](https://github.com/pr0ved99/TIL/blob/207a1a1299c687de17772db5a7e36c703d668dd0/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L473) 전에는 400 ms를 더 기다린다. 이때도 목표가 갱신돼야 한다.
- 사용자가 종료를 보고했다. 23시 04분 17.281초에 비상정지 신호와 J8 하강이 보였다. 23시 05분 37.003초부터 HTTP에서도 두 전압이 모두 낮았다. 마지막 수신은 비상정지·좌우 0이었다. 기록기는 예정된 300초에 종료됐다. USB를 뺀 시각은 알 수 없다.

## 어디에서 갱신이 끊겼나

브라우저는 시험 시작에 대한 경과 시간, ESP32와 STM32는 각각 자기 기동 후 시간을 쓴다. 표에서 다른 시계의 열을 빼지 않는다. 웹 요청 번호 1은 시작 요청이므로 네 번째 목표의 웹 번호가 5다.

| 요청 | 브라우저 송신 기록 ms | 브라우저 ACK ms | ESP32 UART 송신 기록 ms | STM32 접수 회신을 받은 ESP32 시각 ms |
|---|---:|---:|---:|---:|
| 시작 q1 | 1 | 70 | 76418 | 76461 |
| 목표 1 q2 | 120 | 195 | 76532 | 76562 |
| 목표 2 q3 | 196 | 261 | 76608 | 76634 |
| 목표 3 q4 | 301 | 370 | 76718 | 76761 |
| 목표 4 q5 | 430 | 없음 | 없음 | 없음 |

- [브라우저](https://github.com/pr0ved99/TIL/blob/207a1a1299c687de17772db5a7e36c703d668dd0/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L439-L464)는 직전 ACK를 받고 새 요청표가 있어도 송신 후 75 ms가 지나야 보낸다. 370 ms에 표 334가 왔지만 앞선 요청과 69 ms 차이라 건너뛰었다. 다음 표 335를 받아 430 ms에 보냈다. 직전 송신과 129 ms 차이다. 브라우저 기록은 `ws.send()`가 반환된 사실까지만 보인다.
- 세 번째 SET에는 163 ms가 남아 있었다. STM32는 [전송 시간도 차감](../../../../../03_Firmware/shared/drive_set_timing.h#L25-L43)한다. ESP32에서 이 SET을 송신한 뒤 164 ms 만에 `OUTPUT_OFF · TARGET_EXPIRED`가 도착했다. 네 번째 요청이 언제 ESP32에 도착했는지, 도착 후 거절됐는지는 기록이 없다.
- 종료 후 Chrome 연결의 `ss` 통계에 재전송 1회·61바이트가 있다. SET 본문 55바이트를 압축 없이 한 프레임에 보냈다면 [RFC 6455 §5.2](https://www.rfc-editor.org/rfc/rfc6455.html#section-5.2)의 헤더와 마스크를 합해 61바이트가 된다. 누적 통계로 어느 요청이 재전송됐는지 특정할 수 없다. 23시 02분 40.550초의 PC 조회 연결 종료는 요청 시작보다 약 65초 앞선 별도 사건이다.

## 화면이 다른 이유

1. STM32 시각 78775 ms에 종료됐고, 같은 시각이 다음 연결 확인 메시지 `S41`에 찍혔다. 브라우저의 마지막 상태에서 ESP32 기동 시간 76918 ms와 메시지 나이 47 ms로 계산한 수신 시각은 76871 ms다. ESP32가 실제 종료 사유를 받은 76882 ms보다 11 ms 이르다.
2. [ESP32](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L58-L91)는 주행 도중 새 연결 확인이 대기하면 `link_inputs`로 종료하고 DISARM을 요청한다. 532 ms에 브라우저가 `정지 미확인 · link_inputs`를 저장했다. 그 전에 보인 `STALE`은 [실행 중 S41 송신 보류](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L384-L400)와 일치한다. 그 표시 자체는 [주행 입력 검사](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L96-L114)의 종료 조건이 아니다.
3. ESP32 시각 77041 ms에 STM32의 `STOPPED · TARGET_EXPIRED`가 기록됐다. 뒤따른 TEL의 최종 번호는 DISARM 4155591593으로 마지막 SET 4155587501과 다르다. [같은 번호의 정지 표본 두 개](../../../../../03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L29-L56)까지 갖춰야 하므로 브라우저의 정지 확인이나 제어권 반납을 통과로 바꿀 근거는 없다.

## 검증과 다음 작업

압축 파일과 같은 폴더에서 `python3 -B review.py`로 재생한다. USB 2,997행, 무선 TEL 3,029건, 시험 1건과 브라우저 JSON을 대조했다. USB는 수신 시작의 불완전한 ADC 행과 수신 끝의 `CURRE` 조각이 있다. 무선은 기록 시작 전 38,018개를 제외하면 순번 누락과 해석 오류가 0이었다. 이는 PC가 가져온 이력의 연속성을 뜻한다. 웹 요청 전달을 보장하지 않는다.

[PC 검사](../../../../../03_Firmware/tests/track_183/test_drive_runtime.py#L125-L151)에서 SET 세 개만 전달하면 같은 결과가 나왔다. 다음 S41보다 종료 회신을 먼저 전달한 대조에서는 동일하게 PWM 0을 유지하며 화면이 `LINK_ABORTED · TARGET_EXPIRED`로 끝났다. 계속 갱신한 대조에서는 모의 출력이 2초 진행됐다. `bf715fa6`에 PC 검사와 STM32 수정 후보를 저장했다. 후보는 임시 복사본에서만 검사했다.

[브라우저 재생](replay_page.py)에서는 보드 연결을 모의 WebSocket으로 바꾸고 저장한 상태와 ACK의 도착 시각을 같은 순서로 넣었다. 마지막 전송이 기록된 430 ms까지만 비교했다. `python3 -m pytest -q -s replay_page.py`로 두 경우를 재생한다.

| 브라우저 송신 최소 간격 | 1번 | 2번 | 3번 | 4번 |
|---|---:|---:|---:|---:|
| 실물 저장 시각 | 120 | 196 | 301 | 430 |
| 75 ms, 현재 화면 재생 | 120 | 196 | 300 | 430 |
| 50 ms, 메모리에서만 변경 | 120 | 196 | 262 | 370 |

단위는 시작 후 ms다. 현재 화면 재생에서는 5개 요청 본문이 저장본과 일치했다. 3번은 상태 수신 300 ms와 송신 기록 301 ms 사이에 모의 시계가 흐르지 않아 1 ms 차이가 난다. 50 ms 후보에서는 4번 송신이 60 ms 앞당겨졌다. 응답 도착 시각을 고정한 비교라 실제 무선에서의 성공 여부는 알 수 없다.

다음은 ESP32에서 해당 요청의 수신 시각과 거절 여부를 대조할 수 있도록 하고 브라우저 갱신 간격 후보를 검토하는 일이다. ACK 대기와 목표 만료 조건은 유지한다. 실제 기동·정지와 브라우저 제어권 반납이 확인되기 전에는 ROS 2 실물 전환을 보류한다.
