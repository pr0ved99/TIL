# RF-0 / RF-1 · 펌웨어 리팩토링 전 동작 기준

2026-12-20 · [실행 결과](results.txt) · [통신과 제어 동작](CONTRACT.md) · [소스와 기존 빌드 지문](baseline.json)

**RF-2의 화면 분리를 시작할 수 있다.** 이번 범위에서 새로 발견한 회귀는 0건이다. 기존 검사 실패 7건과 검사 준비 오류 1건은 GitHub 검토본과 현 작업본에서 모두 재현했다. 화면 분리 전후에는 아래 기준을 그대로 비교한다. 이번에는 제품 코드, 빌드 설정과 기존 테스트를 수정하지 않았다.

## 1. 읽는 순서

1. [통신과 제어 동작](CONTRACT.md)에서 사용자가 W를 누른 뒤 누가 실제 출력을 정하고 어떤 순서로 멈추는지 읽는다.
2. [제어기 입력 예제](pair.c)에서 한쪽 속도만 바꿨을 때 PWM과 적분이 어떻게 변하는지 따라간다.
3. [실행 결과](results.txt)의 `KNOWN FAIL`은 기존 검사에서 계속 실패한 항목이다. `BASELINE MATCH`는 이번 비교가 그 실패까지 포함한 기준과 같다는 뜻이다.

## 2. RF-0 · 무엇을 기준으로 잡았나

첨부 텍스트 전체와 7절의 요청을 기준으로 대조했다. 별도로 연결된 `TMR_Firmware_Refactoring_Plan_ko.md`는 이 작업 공간에 없어 별첨만의 내용은 확인하지 못했다.

| 구분 | 근거와 차이 |
|---|---|
| [검토본 b3eabf21](https://github.com/pr0ved99/TIL/commit/b3eabf21a849a9341fe396a96b3b3bb6e85457e3) | 로컬 Git에 있는 같은 커밋의 내용을 임시 폴더로 읽었다. 이때는 브라우저도 PI_PAIR를 검사했다. |
| 작업 시작 HEAD `148ac199` | 검토본의 후손이다. 두 보드 앱과 공통 설정 범위에서 8개 파일이 달라졌다. 지면 직진 PI와 가변 속도·시간·카운트 설정이 포함돼 있다. 마지막 관련 소스 변경은 `1533ad44`다. |
| 저장된 로컬 파일 | 위 8개 파일은 HEAD와 바이트가 같다. 시작 시 저장소 전체 변경 45개와 미추적 31개가 있었다. 펌웨어 폴더의 기존 추적 변경 20개에 IDE 설정과 생성 파일 등이 포함된다. STM32 Core에서 줄 끝 공백 차이를 제외하면 DMA 파일의 빈 줄과 엔코더·모터 파일의 주석 변경이 남는다. |
| 기존 빌드 | [133회차 기록](../../../assets/logs/sensor_design/2026-12-20_sensor_link_133/build.json)의 ELF·BIN 크기와 SHA-256이 이 PC에 남은 두 파일과 일치했다. 기존 ESP32 수신 화면의 SHA-256도 이번 PC 추출 결과와 같다. 이번에 MCU를 빌드하거나 설치 상태를 읽은 적은 없다. |

[baseline.json](baseline.json)에 커밋 ID, 두 버전의 소스 해시, 작업 시작 상태, 미커밋 파일 해시, 기존 빌드 지문을 기록했다. Git 상태와 지문은 당시 근거로 보존한다. 이후 소스 편집을 막는 조건으로 사용하지 않는다.

### 실제 코드와 계획의 차이

| 대조 대상 | 검토본 → 로컬 | 판단 |
|---|---|---|
| [ESP32 앱](../../esp32_wifi_link/main/wifi_link_main.c) | 5,727 → 5,731행. 현재 앱 C 6,763행 중 약 84.7% | 시험용과 일반용 `PAGE` 및 분기가 261~1669행에 있다. 화면의 독립 비교가 가능해 첫 분리 대상으로 적합하다. |
| [STM32 UART](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) | 2,200 → 2,222행. `handle_line`은 263행 | 두 버전 모두 함수 안에 `#if`가 18개다. 이 중 시험용 분기를 포함해 세는 범위를 명시해야 한다. 파싱을 통과한 명령도 시험 모드에서 한 번 더 거른다. |
| [STM32 제어기](../../stm32_uart_mvp/Core/Src/speed_controller.c) | 265 → 303행 | 독립 PI, 경로 목표와 직진 PI가 함께 남아 있다. 이전 좌우 목표 검사는 유지하되 현행 직진 시험 경로도 함께 검사한다. |
| [공유 설정](../../shared/ground_pi.def)과 [검사 함수](../../shared/ground_pi.h) | 검토본 이후 추가 | 속도와 기본 출력, 시간과 카운트 한도는 이미 공유한다. STM32의 판정과 ESP32의 보고 검증은 각각 유지한다. |

변경 8개는 `wifi_link_main.c`, `shared/ground_pi.def`, `shared/ground_pi.h`, STM32의 `duty_trial.h`, `speed_controller.h`, `speed_controller.c`, `uart_frame_parser.c`, `uart_mvp_protocol.c`다. 선택 명령은 `DUTY_LIFTED`에서 `DUTY_GROUND`로 바뀌었다.

- RF-3에서 [STM32 모드 정의](../../stm32_uart_mvp/Core/Inc/speed_controller.h)와 ESP32의 같은 열거값을 합칠 때 주의한다. `SPEED_MODE_PI`는 STM32에서 `PI`, ESP32에서 `PI_GROUND`를 반환한다. 모드 값과 외부 표기 규칙을 구분한다.
- RF-4·5는 수신, 상태 변경, 제어권, 송신 순서가 얽혀 있어 화면과 분리해서 진행한다. [통신 기준](CONTRACT.md)과 모의 시간 검사를 사용한다.
- RF-6 후보 중 `predict68`, `apply68`, `report69`, `right_goal104`, `drive69`의 역할은 현재 `predict_trial_state`, `apply_motor_output`, `send_speed_report`, `split_right_goal_cps`, `accept_speed_report`에서 찾을 수 있다. `encoder_speed_log_process`와 `pv_parse`는 남아 있다. 예전 이름을 기계적으로 일괄 치환하지 않는다.

## 3. RF-1 · 재실행

저장소 최상위에서 실행한다. Linux, Python 3, PC용 GCC 호환 `cc`, Node.js, 기존 브라우저 검사용 Chrome과 위 두 Git 커밋이 필요하다. 실행 시 Git 체크아웃이나 원격 접속이 필요 없다. 임시 디렉터리에만 시험용 C 파일과 실행 파일을 만든다. `-O`로 Python 검사를 끄면 실행을 거부한다.

```sh
python3 -B Projects/Tracked_Mobile_Robot/03_Firmware/tests/refactor_rf01/check.py --pages
python3 -B Projects/Tracked_Mobile_Robot/03_Firmware/tests/refactor_rf01/check.py
```

첫 명령은 화면과 일반 조종 모의 검사만, 두 번째는 전체를 실행한다. 비교 도구가 코드 0으로 종료하려면 정해진 기존 실패의 항목과 원인도 일치해야 한다. 다른 실패, 시험 누락, 예상 밖 통과, 빌드 도구 오류는 재검토 대상으로 돌린다. 도구는 기준 파일을 자동으로 갱신하지 않는다. 원본 검사만 실행하면 해당 실패는 계속 실패로 나온다.

| 새 파일 | 검사하는 내용 |
|---|---|
| [check.py](check.py) · [versions.py](versions.py) | 로컬 두 커밋에서 필요한 파일만 읽고 현재 작업본과 비교한다. 보드 시험 모드 기본값도 확인한다. |
| [pages.py](pages.py) · [golden/pages.json](golden/pages.json) | 전처리 후 선택된 C 문자열을 PC에서 바이트로 출력한다. 공백·개행을 포함한 본문 전체, SHA-256, 금지 설정, 일반 화면 DOM 동작을 대조한다. |
| [pair.py](pair.py) · [pair.c](pair.c) | 과거 및 현재 C 구현과 검토본 JavaScript의 우측 목표, 좌우 적분 독립성, 포화·복귀·정지 시 초기화를 검사한다. |
| [parser.c](parser.c) · [stm_guard.c](stm_guard.c) | C 파서의 필드 순서와 크기, 수신량, 조각 입력과 취소, 일반 명령 차단, PWM 부호와 출력 거부, 타임아웃과 정지 상태를 검사한다. |
| [esp_guard.c](esp_guard.c) | 티켓 재사용, 다른 세션, 중복 요청, 시간 경계, 송신 직전 제어권과 정지 표본을 모의 시계로 검사한다. |
| [wire.py](wire.py) · [golden/uart.json](golden/uart.json) | 기존 가상 보드에 관찰 지점을 붙인다. 송수신 원문과 출력 순서의 지문, 응답 생성 시점의 정지 상태와 최종 판정을 확인한다. |
| [legacy.py](legacy.py) | 검토본·로컬에서 같은 기존 검사를 실행한다. 별도 임시 사본에서만 0 명령 전용 설정을 대조한다. |

## 4. 결과와 실패 원인

| 검사 | 결과 |
|---|---|
| 제어 모듈 5개 묶음 | 양쪽 모두 78/80. 로컬 임시 사본에서 `WIFI_CONTROL_ZERO_ONLY=1`일 때 80/80 |
| 과거 소스 구조 검사 | 양쪽 모두 22/27. 같은 5개 검사가 같은 구문에서 실패 |
| W5 단독 UART 검사 | 양쪽 모두 호스트 코드 준비 중 컴파일 오류 1건. 실행한 사례 0건 |
| UART 문법 모델, W5와 어댑터 통합 | 양쪽 모두 2/2, 43/43 |
| 일반 조종 DOM 모의 검사 | 두 버전 각각 46/46 |
| 현행 직진 PI | 가상 보드 80/80, 격리한 Chrome 13/13, PC 판독기 11/11 |
| 신규 검사 | 화면 5종 일치, 금지 조합 7개 거부, PI_PAIR 0~47, UART와 PWM 시나리오 9개, 정지·제어권 경계 일치 |

각 묶음에 중복 검사가 있어 합산하지 않았다. [기존 비영점 검사](../test_wifi_nonzero_core.py)도 통과했고 잘못된 출력으로 만든 대조 사례를 검출했다. 이번 도구 자체도 임시 사본에서 화면 크기를 유지한 글자 하나 변경과 `KI_MILLI` 200 → 220 변경을 각각 감지했다. 화면은 바이트 오프셋 13에서 달랐고 PI 검사는 PWM·적분 기대값에서 멈췄다.

**제어 검사 두 건.** 현재 [입력 정책](../../esp32_wifi_link/main/wifi_control_contract.h)은 `WIFI_CONTROL_ZERO_ONLY=0`이다. [상태 검사](../wifi_control_state_host_fixture.c) 428행의 `test_active_fault_state_age`는 제어 중 `vx_mmps=1`이면 즉시 정지를 기대한다. [실행기 검사](../wifi_control_executor_host_fixture.c) 231행의 `test_zero_only_and_old_owner`는 유효한 소유자의 `w_mradps=1`도 거절하기를 기대한다. 두 기대는 0 전용 정책과 맞는다. 이번에 제품 정책과 기존 기대값을 모두 유지했다.

**과거 [소스 검사](../test_firmware_contract.py) 다섯 건.** 별도 프로젝트인 `esp32_uart_bridge`의 `BRIDGE_M2_RUN_TEST_ENABLED=1`이 전체 비활성 조건과 다르다. 나머지는 엔코더 전달 API 변경, 수신량 제한을 둔 반복문, ARM 처리 구문 변화, UART 송신 버퍼 기대 384바이트와 실제 설정 512바이트의 차이에서 걸린다. 구문 불일치만으로 동작이 같은지 판단할 수 없다. 기존 브리지의 시험 설정은 별도 검토 대상으로 남긴다.

**[W5 검사](../test_wifi_w5_uart_contract.py) 준비 오류.** 단독 추출본에 `wifi_control_request_t`, `wifi_uart_allocate_seq`, `wifi_command_name`, `WIFI_CONTROL_UART_CANCEL` 의존성이 빠진다. 의존성을 함께 쓰는 [통합 검사](../test_wifi_control_main.py)는 통과했다. 단독 검사 오류를 그대로 기록했다.

## 5. RF-2 진입 조건과 한계

화면만 분리하는 범위에 한해 진행 가능하다. 현재 133 화면과 나머지 네 본문이 바이트 단위로 같고, 잘못된 빌드 조합은 계속 거부되며, 웹 동작과 기존 실패 목록도 그대로여야 한다. [기존 133 검사](../ground_pi_133/check133.py)의 `browser_fixture`는 인라인 `PAGE` 선언과 `#else` 위치를 찾는다. 다음 단계에서 새 포함 파일을 읽도록 시험용 추출부도 함께 점검한다. 상대 경로를 쓰는 `ground_pi.def`의 포함 위치도 확인한다. 원문이 달라지면 먼저 차이를 조사한다.

PC에서 실행한 검사는 SDK 전체 빌드, 보드 다운로드, 실제 UART 지연과 태스크 경합, 핀 파형과 모터 정지 거리, 실제 브라우저와 ESP32의 무선 연결까지 검증하지 않는다. 카펫 속도 문제와 지면 종료 판정도 이번 작업에서 변경하지 않았다. RF-2 제품 수정, Git 커밋과 푸시는 수행하지 않았다.
