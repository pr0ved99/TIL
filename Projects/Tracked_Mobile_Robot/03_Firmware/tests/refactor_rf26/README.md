# 직진 PI 펌웨어에서 수정할 곳 찾기

2026-12-20 · RF-2~6 · [실행 결과](results.txt) · [변경 전 기준](../refactor_rf01/README.md) · [통신 규격과 정지 순서](../refactor_rf01/CONTRACT.md)

**속도와 시간 선택지는 [ground_pi.def](../../shared/ground_pi.def)부터 보면 된다.** 화면에서 이미 제공하는 값을 고르면 두 보드는 같은 규칙으로 조건을 검사한다. 새 선택지를 소스에 추가하면 양쪽에 같은 설정을 반영하도록 다시 빌드해야 한다. 이번 변경에서 선택지, 기본 출력, 상한과 정지 조건은 유지했다.

## 무엇을 바꿀 때 어디를 읽나

| 관심사 | 시작 파일과 함수 | 이어지는 동작 |
|---|---|---|
| 허용 속도, 그 속도에서의 기본 출력, 시간별 카운트 한도 | [ground_pi.def](../../shared/ground_pi.def)의 `GROUND_SPEED`, `GROUND_TIME` | [ground_pi.h](../../shared/ground_pi.h)의 `ground_base_milli`, `ground_count_limit`, `ground_valid`가 계산하고 각 보드가 검사한다. 예를 들어 400 CPS를 5초 선택하면 한도는 100 + 400 × 5 = 2,100카운트다. |
| 제어 모드, 양쪽의 서로 다른 목표, ROOM 시간표 | [speed_modes.h](../../shared/speed_modes.h)의 `split_right_goal_cps`, `room_goal_at_ms` | STM32와 ESP32가 같은 코드로 목표를 구한다. 현재 화면에서 선택 가능한 범위는 [bench_plan.h](../../esp32_wifi_link/main/bench/bench_plan.h)의 `bench_plan_valid`가 제한한다. STM32의 PI 표기는 `PI`, ESP32 직진 시험 표기는 `PI_GROUND`로 유지한다. |
| 속도 계산과 엔코더 부호 | [main.c](../../stm32_uart_mvp/Core/Src/main.c)의 `encoder_sample_and_publish` | 누적 카운트는 5 ms마다, 속도는 완성된 100 ms 구간에서 얻는다. 왼쪽 부호를 맞춘 뒤 시각과 함께 UART 모듈에 넘긴다. |
| 보정량과 출력 상한에 닿을 때의 적분 | [speed_controller.c](../../stm32_uart_mvp/Core/Src/speed_controller.c)의 `speed_loop_update`, `apply_pi_targets` | 표본과 직전 출력을 확인한 뒤 양쪽 오차를 각각 계산한다. 한계 밖으로 더 밀어내는 적분만 억제한다. 두 결과가 모두 유효해야 적분값을 저장한다. |
| 보드의 명령 처리와 정지 | [uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)의 `handle_line` | 시험 전용 처리와 공통 차단 조건을 먼저 확인한다. 일반 명령은 `handle_ping`, `handle_disarm`, `handle_arm`, `handle_estop_reset`, `handle_cmd`가 나눠 처리한다. |
| 브라우저의 버튼, 표시, 저장 | [duty_page.inc](../../esp32_wifi_link/main/ui/duty_page.inc)와 [control_page.inc](../../esp32_wifi_link/main/ui/control_page.inc) | 시험 화면과 일반 조종 화면을 분리했다. 두 화면 모두 기존 C 문자열로 내장한다. |

## W를 한 번 눌렀을 때

1. [bench_ws_parser.inc](../../esp32_wifi_link/main/bench/bench_ws_parser.inc)의 `parse_bench_ws_message`가 길이, 문자, 필드 순서와 숫자를 읽는다. 새 시험 조건은 `parse_ground_selection`에서 검사한다. 이 단계에서는 모터 출력을 바꾸거나 제어권을 연장하지 않는다.
2. [bench_owner.inc](../../esp32_wifi_link/main/bench/bench_owner.inc)의 `pv_admit_locked`가 요청한 탭의 세션, 요청 순번과 티켓을 확인한다. 키를 놓은 요청은 새 티켓 없이도 해당 선택을 취소할 수 있다.
3. [bench_trial.inc](../../esp32_wifi_link/main/bench/bench_trial.inc)의 `begin_bench_trial`과 `advance_bench_trial`이 명령 순번과 진행 단계를 관리한다. [wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c)의 `preview_write`가 정지 이외의 명령을 보내기 직전에 권한을 다시 확인하고 잠금을 풀고 송신한다.
4. STM32가 실제 출력 허가와 정지를 맡는다. 일반 DISARM은 이동 취소와 출력 정지, 상태 반영을 끝낸 후 응답한다. `try_disarm_test_ack`는 시험 설정에서 응답만 바꾼다. 비상정지 입력이 남아 있으면 `handle_estop_reset`은 잠금을 해제하지 않는다.
5. [bench_feedback.inc](../../esp32_wifi_link/main/bench/bench_feedback.inc)의 `accept_bench_reply`와 `accept_bench_telemetry`가 요청과 응답을 대조한다. 시간 초과나 권한 상실 때 정지 절차에 들어간다. 정지 응답과 연속된 정지 표본을 구분하고 기존 300/500 ms 제한 및 100 ms 표본 간격을 유지한다.
6. [bench_web.inc](../../esp32_wifi_link/main/bench/bench_web.inc)는 화면에 보낼 진행 상태와 저장용 기록을 만든다. 늦게 도착한 유지 요청으로 끝난 시험이 다시 시작되지 않는다.

ESP32의 `.inc` 파일은 `wifi_link_main.c`가 필요한 위치에서 포함한다. 기존 빌드 목록과 파일 내부의 비공개 상태를 유지하고, 잠금과 UART 송신 경계를 한곳에서 검토할 수 있게 했다. 각 파일은 독립적으로 컴파일하지 않는다. 일반 조종 모듈, 시험 전용 차단 조건, UART 필드와 웹 데이터 형식은 그대로다.

## 검증과 한계

저장소 맨 위에서 실행한다. 필요한 도구는 [RF-1 안내](../refactor_rf01/README.md)에 있다. 임시 디렉터리에 PC 시험용 실행 파일을 만든다.

```sh
python3 -B Projects/Tracked_Mobile_Robot/03_Firmware/tests/refactor_rf01/check.py
python3 -B Projects/Tracked_Mobile_Robot/03_Firmware/tests/refactor_rf26/compare.py
```

- 각 단계가 끝날 때마다 RF-1 전체 결과를 변경 직전과 대조했다. 5개 화면의 본문 바이트, UART·PWM 기록 9개, 제어권과 정지 경계, 기존 실패 항목과 원인까지 동일해야 통과한다. 비교 대상은 로컬 `148ac199`과 작업 시작 상태다. 이전 검토본 `b3eabf21`의 화면 크기는 별도로 유지했다.
- 파일 분리에 맞춰 기존 검사에서 화면을 읽는 위치와 함수 호출을 따라가는 부분을 조정했다. 기준 바이트, 기록 해시, PI 기대값과 기존 실패 목록은 보존했다.
- [compare.py](compare.py)는 [메시지](messages.c) 2,465건의 허용 여부와 해석 결과, [제어기](controller.c) 9,400개 시점과 ROOM 목표 5,001개 시점, [STM32 명령](dispatch.c) 16개 구성의 출력·상태·응답 바이트를 이전 소스와 직접 비교한다. 명령 구성은 일반, 센서 전용, 시험 스위치 14개를 각각 하나씩 켠 임시 사본이다. 모든 구성의 기록이 각기 달라야 한다.
- 기존 실패는 ESP32 영속도 전용 전제 2건과 이전 구조를 기대하는 소스 검사 5건이다. W5 단독 검사는 의존성 준비 오류로 실행되지 않았다. 별도 어댑터를 사용한 W5 검사는 43건 통과했다. 제품 설정은 유지했다.
- PC 검사 범위에서 새 실패는 없다. 사용자 빌드 후 같은 검사를 다시 실행했고 결과는 동일했다.

## 12/20 · 사용자 빌드 확인

[빌드 산출물과 소스 지문](build.json)에 실행 파일의 SHA-256과 확인한 함수 목록을 남겼다. 변경한 펌웨어 소스 14개는 PC 검사 때 저장한 파일과 일치했다.

| 대상 | 확인한 근거 |
|---|---|
| STM32 | 22시 41분에 생성된 ELF에서 분리한 UART 명령 처리 함수, 엔코더 발행 함수와 PI 계산 함수를 확인했다. 속도 제어와 통신 모듈의 컴파일 의존성에 공유 헤더가 포함됐다. |
| ESP32 | 22시 40분에 생성된 BIN 내부의 ELF 지문과 실제 ELF의 SHA-256이 일치했다. BIN에 내장된 시험 화면 28,512바이트가 현재 소스에서 추출한 화면 및 변경 전 기준과 일치했다. |

두 시각은 로컬 파일 수정 시각이다. 사용자가 이후 두 보드에 다운로드하고 [공중·대리석·카펫에서 직진 PI를 실측했다](../../../assets/logs/sensor_design/2026-12-20_sensor_link_137/README.md). 저장된 9건은 모두 완료했으며, 함수별 실행 시간과 실제 정지 거리는 측정하지 않았다.
