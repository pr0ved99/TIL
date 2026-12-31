# C-66 · 오른쪽 W 요청이 첫 선택 회신 전에 중단된 원인 분석

2026-12-27 01:52:52 KST · [사용자 저장 JSON](TMR_C48_1798303975756.json) · [SHA-256](SHA256SUMS) · [PC 대조 검사](replay_c66.py) · [C-64 설치 기준](../air_stop_c64/README.md) 소스 `29daa81d`

**오른쪽 시험 요청을 접수한 ESP32가 첫 선택 회신을 확인하기 전에 보드 대조 메시지로 분류한 행을 받아 시험을 취소했다.** 이번에 구동 단계로 넘어가지 못한 직접 원인이다. 첫 선택이 성립하지 않은 이유는 현재 JSON만으로 확정할 수 없다. 같은 기동의 양방향 UART 원문이나 STM32 초기 거부 기록은 확보하지 못했다.

## 새 기록과 이전 기록

시간은 [브라우저가 요청을 전송할 때](../../../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L91-L98)부터 잰 경과 시간이다. 실제 키를 누른 시각과 보드 내부 시각은 따로 다룬다.

| 경과 | 새 기록 | 판단 |
|---:|---|---|
| 0ms | `AS1_W` 1건, 오른쪽 | 요청 번호 1 |
| 56ms | `accepted=true`, `LINK`, 회신 0 | [ESP32가 웹 요청을 접수](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L57-L88)했다. STM32의 선택 승인 여부는 여기서 알 수 없다. |
| 126ms | `LINK_STOP`, `new_offer`, 회신 0 | 정지 명령 발송 확인. 이 시각은 화면에 처음 잡힌 시점이다. |
| 186·246ms | 정지 증거 2단계 | STM32 정지 회신 시각 21,702ms |
| 296ms | `LINK_ABORTED`, 정지 증거 3단계 | 정지 회신 뒤 +40ms, +140ms에 두 정지 표본을 확인했다. |

다섯 상태 모두 최신으로 표시됐고 좌우 PWM·속도가 0이었다. `stop`이나 `RELEASE` 기록이 없다. 첫 상태는 유지 요청을 보내는 75ms보다 이르고 다음은 이미 종료 중이다. 이 순서라면 [유지 요청이 생기지 않는다](../../../../../03_Firmware/esp32_wifi_link/main/ui/air48.inc#L148-L175). `k44=47`은 웹 요청용 번호다. STM32 회신 수는 `echoes`다.

- [직전 성공 기록](../air_right_c65_retry/README.md)도 처음에는 회신 0이었다. 91ms에 2건, 152ms에 4건, 632ms에 처음으로 오른쪽 PWM 90‰가 보였다. 최종 53건과 `LINK_OK`를 기록했다. 두 보드 기동 번호가 모두 이번과 다르다.
- [C-63](../air_right_c63/README.md)은 이전 버전에서 회신 47건과 실제 오른쪽 출력 뒤 STM32가 `reverse`로 중단했고 ESP32에 `new_offer`가 남았다. 이번 기록은 첫 단계에서 끝나 정지 관찰 로직에 진입하지 않았다.
- [C-65 첫 시도](../air_right_c65/README.md)의 HTTP 표본에는 `CANCEL`과 PWM 0이 보였다. 그 시도의 브라우저 기록이 없어 이번 사유를 소급 적용하지 않는다.

## 코드에서 확인한 조건

1. [ESP32의 pair41_accept](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2471-L2505)는 시험 중 `S41`로 시작하는 행을 받으면 형식·번호 검사 결과를 적용하기 전에 [첫 취소 사유](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_trial.inc#L48-L62)를 `new_offer`로 남긴다. 새 사용자 명령이나 보드 재기동을 의미하지 않는다. 그 행이 정상 프레임이었는지도 JSON에서는 확인할 수 없다.
2. [ESP32가 유효한 회신을 받을 때마다](../../../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L123-L166) [SEL → ARM → ZERO → START](../../../../../03_Firmware/shared/link44.h#L24-L40) 순서로 진행한다. 회신 0이면 ARM도 전송할 수 없다. [STM32](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L384-L414)는 시험이 활성화되면 주기 대조 메시지 발행을 멈춘다.
3. 우선 조사 대상은 **선택 요청의 남은 시간**이다. [STM32](https://github.com/pr0ved99/TIL/blob/6f07207ab0feae5986744b47b01e5e6f2a1c678a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L296-L310)는 S41 생성부터, [ESP32](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L80-L92)는 수신 처리부터 [150ms 미만](../../../../../03_Firmware/shared/sensor_pair.h#L9)을 허용한다. [웹 번호 발급](../../../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L160-L174)을 마지막 50ms 동안 멈춰도 이미 발급한 번호가 돌아올 수 있다. [115200 8N1](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L983-L986)에서 S41 47바이트와 SEL 86바이트의 순수 전송 시간 합은 약 11.55ms다. 수신 처리와 대기 시간은 별도다. ESP32에 남은 시간이 STM32에서 이미 소진될 수 있다. 브라우저의 126ms와 이 기한은 기준점이 다르다.

## PC에서 원인별로 분리한 결과

기존 [두 보드 PC 모형](../../../../../03_Firmware/tests/air_drive_c48/test_c48.py)에서 ESP32가 S41을 받은 뒤 138ms에 선택을 전송한 조건이다. 아래 시각과 입력은 합성했다. 요청 또는 회신 누락은 해당 방향의 한 프레임만 전달하지 않는 방법으로 만들었다.

| 가정한 조건 | 첫 대조 상태 또는 취소 사유 | 새 JSON과의 관계 |
|---|---|---|
| STM32 기준 150ms에 선택 도착 | 대조 번호 초기화, `CANCEL` | 동일한 5개 상태와 `new_offer` |
| 선택 요청 미도달 | 기존 번호 유지, `MISMATCH` | 동일 |
| STM32 기준 149ms에 도착하나 센서 채널 검사 실패 | 기존 번호 유지, `MISMATCH` | 동일 |
| STM32 기준 149ms에 선택 승인, 회신만 유실하고 활성 유지 | 주기 대조 중지, `ack_timeout` | 다른 사유 |
| [C-65 PC 검사](../air_right_c65/replay_c65.py)에서 ESP32가 UART 전송 전 시한 초과 | `link_not_ready` | 다른 사유 |

비교한 필드는 단계, 회신 수, 사유, 정지 확인 단계, 좌우 PWM과 속도다. 정지 표본 간격은 실측에 맞춰 구성했다. PC 모형은 실물의 지연 분포나 각 원인의 발생 확률을 측정하지 않는다.

**다음 진단**은 ESP32에서 선택 발송 시 대조 메시지 수신 후 경과 시간, 첫 S41 유효성·번호와 처리 결과를 저장하고 STM32에서 선택 수신 시점의 대조 경과 시간과 최초 거부 조건을 남기는 것이다. [현재 air48_trip](https://github.com/pr0ved99/TIL/blob/6f07207ab0feae5986744b47b01e5e6f2a1c678a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L32-L47)은 선택 전에는 바로 반환해 초기 거부 사유를 남기지 않는다. 대조 번호 초기화는 여러 거부 경로에서 일어나므로 양쪽 자료를 같은 요청 번호로 맞춰야 한다. 펌웨어, 기한, 구동 조건을 변경하지 않았다.

이 폴더에서 C-64 소스 기준으로 아래 검사를 실행한다. 원본 3건의 해시와 주요 상태를 대조하고 PC 시험 12건을 확인한다.

```sh
env -u TMR_AIR_TEST_CORE python3 -B -m pytest -q -p no:cacheprovider replay_c66.py ../air_right_c65/replay_c65.py ../../../../../03_Firmware/tests/air_drive_c48/test_c60.py
```
