# 지금 쓰는 주행 코드와 이전 시험 코드 구분

2027-01-01 · TRK183 · [파일별 확인표](TRK183_File_Inventory_ko.md) · [실물 검증 71](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md) · [펌웨어 안내](README.md)

**[이름 대조표](TRK183_Drive_Names_ko.md)와 [현행 주행 흐름](#1-pi-우회전-한-번을-따라가는-순서)을 먼저 읽으면 된다.** STM32의 이전 듀티 시험 본문 901줄을 [duty_bench.inc](stm32_uart_mvp/Core/Src/duty_bench.inc)로 옮겼다. 이후 [UART 응답 오류 시험 13개](stm32_uart_mvp/Core/Src/uart_fault_test.inc)를 별도로 분리했다. UART 처리 파일은 2,832줄에서 1,932줄을 거쳐 1,680줄이 됐다. TRK183에서 이전 듀티 시험과 오류 응답 본문은 전처리 단계에서 빠진다. [1월 1일 오후 빌드 대조](../assets/logs/sensor_design/2027-01-01_drive_refactor/README.md)에서 STM32의 text는 136바이트, bss는 16바이트 줄었다. 실행 속도는 측정하지 않았다.

**분리 전 조사**　두 앱과 공용 코드의 파일 116개 중 7개는 양쪽 빌드에서 모두 빠졌고, STM32의 다른 두 구현 파일은 컴파일 목록에만 남거나 최종 링크에서 함수가 빠졌다. 이 9개 중 ESP32의 `ui/link44.inc`는 현행 PC 검사 준비에 필요하다. 나머지 8개는 이전 시험과 함께 분리할 후보다. STM32에서 두 파일, ESP32에서 한 파일을 분리해 전체가 119개로 늘었다. 6~8절에 듀티 시험, 브라우저 화면, UART 응답 오류 시험을 분리한 근거가 있다.

## 1. PI 우회전 한 번을 따라가는 순서

지난 카펫 시험의 좌 +500, 우 −500 CPS를 예로 든다. 목표가 도착한 순간, 실제로 PWM을 쓴 순간, 정지를 확인한 순간을 구분해 읽는다.

| 순서 | 확인할 질문 | 읽을 곳 |
|---|---|---|
| 1 | 누가 명령하는가 | ESP32의 [두 접속 주소](esp32_wifi_link/main/wifi_link_main.c#L965-L976)는 브라우저와 ROS 2를 구분한다. [브라우저 선택](esp32_wifi_link/main/ui/track_control_page.inc#L362-L367)에서 PI는 DV1, PWM과 P는 TX1으로 간다. |
| 2 | 다른 연결에서 현재 명령을 덮을 수 있는가 | [제어권과 준비 조건](esp32_wifi_link/main/bench/bench_owner.inc#L96-L157), [속도 목표 검사](esp32_wifi_link/main/bench/drive_input.inc#L34-L63), [입력과 제어권 확인](esp32_wifi_link/main/bench/drive_input.inc#L64-L98), [시작 전송](esp32_wifi_link/main/bench/drive_begin_tx.inc#L62), [교환](esp32_wifi_link/main/bench/drive_exchange.inc#L62)을 본다. |
| 3 | STM32가 어느 경로로 받는가 | [주 루프](stm32_uart_mvp/Core/Src/main.c#L1568-L1592)에서 엔코더·선제 차단·K1·UART 순서를 보고 [handle_line](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1282-L1311) → [drive_handle_frame](stm32_uart_mvp/Core/Src/drive_runtime.inc#L348) → [drive_accept_speed_target](stm32_uart_mvp/Core/Src/drive_runtime.inc#L245)을 따라간다. |
| 4 | 속도를 어느 시점에 PWM으로 바꾸는가 | [drive_check_safety](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L159-L224)에서 [drive_monitor_motion](stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L109-L187)를 거쳐 [track_update_output](stm32_uart_mvp/Core/Src/track_controller.inc#L101-L145)가 계산 시점을 정한다. DV1은 [drive_compute_pi_output](stm32_uart_mvp/Core/Src/drive_runtime.inc#L216-L241)에서 좌우 목표 한 쌍을 읽고 [track_compute_duty_pair → track_compute_duty_permille](stm32_uart_mvp/Core/Src/track_controller.inc#L70-L163)로 계산한다. 계산 도중 새 UART 바이트가 들어오면 적분을 되돌리고 적용을 미룬다. |
| 5 | 실제 출력과 정지는 어디서 결정하는가 | [air48_start](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L374-L472)가 기한과 출력 조건을 확인한다. [track_apply_duty](stm32_uart_mvp/Core/Src/track_controller.inc#L19-L24)가 모터 출력을 요청한다. [drive_abort](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L40-L70)이 양쪽 출력을 먼저 끄고 [dv_off와 dv_observe_stop](stm32_uart_mvp/Core/Src/drive_runtime.inc#L83-L134)이 종료 사유와 정지 표본을 처리한다. |
| 6 | PC에서 왜 정지 확인과 반납을 구분하는가 | STM32의 [회신 선택](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L544-L572)과 ESP32의 [회신 처리](esp32_wifi_link/main/bench/drive_exchange.inc#L3-L62)를 읽는다. [회신 해석](shared/drive_feedback_rx.h), [보낸 요청과 대조](shared/drive_feedback_match.h), [순서와 이력 관리](shared/drive_feedback_history.h)가 각각 맡는 일을 구분한다. 제어 연결을 닫은 [9차 기록](../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)은 USB·무선 관측으로 정지를 확인했다. |

### 이름으로 판단하면 틀리기 쉬운 곳

- **실제 PI 제어기**는 STM32 [track_controller.inc](stm32_uart_mvp/Core/Src/track_controller.inc#L70-L99)에 있다. [speed_controller.c](stm32_uart_mvp/Core/Src/speed_controller.c#L1-L35)는 이전 시험 설정에서만 본문이 열린다. 둘 다 기본 출력 FF를 다루지만 이전 코드는 특정 정·역방향 속도를 별도로 조회하고, 현행 자동 FF는 [300·400·500 CPS 기준점](shared/ground_pi.def#L1-L5)을 보간해 500 이상에서는 마지막 값을 유지한다. 직접 지정 FF는 이 보간을 건너뛴다. 두 구현을 그대로 맞바꿀 수 없다.
- **공통 주행 코드의 포함 조건**을 확인한다. [프로필 선택](shared/air48.h#L13-L63)에서 TRK183은 `TMR_MANUAL_ENABLED`, `TMR_AXIS_CONTROL_ENABLED`, `TMR_DRIVE_LINK_ENABLED`를 함께 켠다. [drive_supervisor.inc](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L24-L31)와 [drive_motion_monitor.inc](stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L30-L34)가 현행 파일을 포함한다. `g180_position()`도 [현재 변위 계산](stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L143-L145)에 쓰인다. 같은 파일의 [과거 5 ms 제한](stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L121-L127)은 GND179 설정에만 있다.
- **출력 감독과 이전 화면**을 구분한다. [STM32 drive_supervisor.inc](stm32_uart_mvp/Core/Src/drive_supervisor.inc)는 실제 출력 경로이고 [ESP32 ui/air48.inc](esp32_wifi_link/main/ui/air48.inc)는 이전 화면이다. ESP32의 [bench/link44.inc](esp32_wifi_link/main/bench/link44.inc)는 TX1 처리에 남아 있고 [ui/link44.inc](esp32_wifi_link/main/ui/link44.inc)는 PC 모의 환경에서 필요하다.
- **시험이라는 이름도 판단 기준이 될 수 없다.** [엔코더 자체 검사](stm32_uart_mvp/Core/Src/main.c#L1523-L1546)는 기동 때 실행된다. [모터 핀 시험](stm32_uart_mvp/Core/Src/main.c#L346-L354)은 주 루프에서 호출되지만 설정 0에서 즉시 돌아온다. [K1과 센서 링크](stm32_uart_mvp/Core/Inc/main.h#L88-L94)는 켜져 있다. [ESP32의 시험 플래그](esp32_wifi_link/main/wifi_link_main.c#L263-L268)도 TRK183 동작 조건에 들어간다.

## 2. 분리 전 조사에서 확인한 파일 9개

아래의 ‘제외’는 마지막 빌드의 파일 의존성에 없다는 뜻이다. 과거 시험을 다시 돌리려면 해당 파일과 경로가 필요할 수 있다.

| 파일 | 이번 빌드에서 확인한 사실 | 분리할 때 같이 볼 곳 |
|---|---|---|
| [STM32 adc_capture88.inc](stm32_uart_mvp/Core/Src/adc_capture88.inc) | 제외. [K1의 C-88 분기](stm32_uart_mvp/Core/Src/k1_runtime.inc#L231-L233)에만 포함 | [C-88 옵션 검증](tests/adc_capture_c88/check.py#L56-L72). K1 전압 처리 본체 유지 |
| [STM32 ground180.inc](stm32_uart_mvp/Core/Src/ground180.inc) | 제외. GD2 단계별 기동 측정 | [GND180 전용 검사](tests/ground_ramp_180/ramp_cases.py#L17-L32). 공통 관측 함수 유지 |
| [STM32 motor_bench.inc](stm32_uart_mvp/Core/Src/motor_bench.inc) | 제외. 이전 듀티 시험 전용 | [C-40 검사](tests/air_sensor_c40/test_c40.py#L23-L31)가 원문에서 함수를 잘라 쓴다. 공용 [motor_bench.h](shared/motor_bench.h)는 두 빌드에 필요 |
| [STM32 speed_controller.h](stm32_uart_mvp/Core/Inc/speed_controller.h) | 제외. 이전 속도 제어 타입과 선언 | [이전 구현](stm32_uart_mvp/Core/Src/speed_controller.c#L1-L4)과 함께 보존 |
| [ESP32 ui/control_page.inc](esp32_wifi_link/main/ui/control_page.inc) | 제외. ESP32 듀티 시험 옵션을 끈 화면 | [C-25 검사](tests/k1_voltage_c25/test_c25.py#L34-L51)가 옵션 1과 0을 모두 만든다 |
| [ESP32 ui/air48.inc](esp32_wifi_link/main/ui/air48.inc) | 제외. 이전 주행 프로필 화면 | [화면 선택](esp32_wifi_link/main/ui/duty_page.inc#L1-L6)과 [C-48 검사](tests/air_drive_c48/test_c48.py#L139) |
| [ESP32 ui/link44.inc](esp32_wifi_link/main/ui/link44.inc) | 제외. **현재 PC 검사 때문에 이동 보류** | [기본 화면](esp32_wifi_link/main/ui/duty176.inc#L32-L33)을 거치는 [C-38 모의 환경](tests/sensor_drive_c38/test_c38.py#L27-L42) |
| [STM32 speed_controller.c](stm32_uart_mvp/Core/Src/speed_controller.c) | 컴파일 입력. `TMR_DUTY_BENCH_ENABLED=0`에서 오브젝트에 정의된 코드 함수가 없다 | [이전 속도 시험](tests/speed_mode_candidate/phase70.py#L10-L35)과 CubeIDE 소스 목록 |
| [STM32 duty_trial.c](stm32_uart_mvp/Core/Src/duty_trial.c) | 컴파일 입력. 오브젝트에 존재하는 `duty_trial_begin/update/cancel`이 ELF에는 없다. 링크 맵의 제외 구간에서 확인 | [듀티 시험](tests/duty_trial_candidate/check.py#L60)과 [UART 파서](stm32_uart_mvp/Core/Src/uart_frame_parser.c#L319-L330). 파서가 포함하는 `duty_uart.h`와 `duty_trial.h` 유지 |

위 7개 제외 파일은 2,196줄이고 두 구현 파일까지 합하면 2,788줄이다. 이 중 현행 PC 검사가 참조하는 화면 한 개를 제외하면 분리 후보는 8개, 2,538줄이다. 메모리 사용량을 나타내지 않는다.

## 3. 한 파일에 같이 들어간 코드와 정리 순서

1. **STM32 이전 듀티 시험 분리 완료 · 583349ee**　[1074~1076행](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1074-L1076)에 조건과 포함문을 뒀다. [동시 사용 금지 검사](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L91-L98)와 [공통 DISARM 처리](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1090-L1118)는 유지했다. 이전 시험의 진입점과 변경 전후는 6절에서 확인할 수 있다.
2. **ESP32 이전 시험 화면 분리 완료 · a8f0925e**　[선택기](esp32_wifi_link/main/ui/duty_page.inc#L1-L8)에서 현재 [TRK183](esp32_wifi_link/main/ui/track_control_page.inc), [공중·지면 시험](esp32_wifi_link/main/ui/air48.inc), [기본 TMR 176](esp32_wifi_link/main/ui/duty176.inc)을 구분한다. 선택 조건과 호출 순서는 7절에서 확인할 수 있다.
3. **STM32 응답 오류 시험 분리 완료 · eab2dd71**　[시험 설정](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L35-L54)은 통신 13개와 모터 출력 1개다. [통신 시험 본문](stm32_uart_mvp/Core/Src/uart_fault_test.inc)은 [조건부 포함문](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L813-L815)을 통해서만 들어간다. 8절에서 응답이 달라져도 정지가 먼저 실행되는 이유를 확인할 수 있다.
4. **기존 주행 명령과 공통 제어권 코드는 보류한다.** STM32의 [일반 프레임 입구](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1340-L1368)는 PING·DISARM만 허용한다. 앞에서 분기하는 DV1·TX1과 E41은 별도로 처리한다. ELF에는 여전히 `drive_command_map`과 `distance_move_*`가 있고 거리 상태는 [주기 검사](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1556-L1560)와 [종료](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1090-L1104)에서도 참조한다. ESP32에서도 `begin_bench_trial`은 ELF에 있으나 현행 [메시지 검사](esp32_wifi_link/main/bench/bench_ws_parser.inc#L86-L110)는 PV_SELECT를 거절한다. [이전 선택 함수](esp32_wifi_link/main/bench/bench_owner.inc#L196-L201)도 차단돼 있다. 기존 함수의 존재만으로 외부에서 기동할 수 있다고 판단할 수 없다.

**복습 중 주의할 주석**　로컬 `motor_output.c` 첫 부분의 ‘최대 20%’ 메모는 [TRK183의 출력 상한 정의](shared/motor_limits.h#L4-L9)와 다르다. TRK183은 900‰, 나머지는 200‰다. 지난 우회전의 18%는 개별 계획 상한이다. 로컬 [encoder_speed.c](stm32_uart_mvp/Core/Src/encoder_speed.c#L46)의 32비트 카운터 최댓값 메모에도 숫자가 빠져 있다. 부호 없는 32비트 최댓값은 4,294,967,295다. 두 메모는 작업 중인 원본에 그대로 뒀다.

### 앱 밖에서 정리할 후보

- [첫 ESP32 실습](esp32_examples/01_hello_world/GUIDE.md)의 `build/`에 Git이 추적하는 생성물 344개가 있다. 파일 크기 합계 30,994,509바이트다. `sdkconfig.old`와 `sdkconfig`의 Git 객체도 같다. 나중에 재현에 필요한 기록을 확인하고 생성물 추적만 정리할 수 있다. 과거 Git 이력이나 보드 사용 공간이 그만큼 줄어든다는 의미는 없다.
- [UART 브리지 시험](esp32_uart_bridge/pytest_hello_world.py#L16-L31)은 `Hello world!`를 기다린다. [브리지 앱](esp32_uart_bridge/main/uart_bridge_main.c#L1742)은 `ESP UART bridge app start`를 기록한다. 남아 있는 예제 시험을 보존할지 시작 메시지 검사로 바꿀지 판단할 대상이다. 브리지 앱과 실습 5개는 각각 독립된 프로젝트다.

## 4. 분리 전 PC 사본으로 확인한 의존성

검사 도중 원본 프로젝트와 설정을 수정하지 않았다. 별도 임시 디렉터리에 애플리케이션 소스, 공용 코드, 검사 코드를 복사하고 드라이버와 기존 PC 모듈을 참조했다. 로컬 Wi-Fi 설정은 양쪽 사본에서 모두 제외했다. PC의 `cc`와 가상 레지스터·시리얼을 사용했다.

| 검사 | 기준 사본 | 임시로 뺐을 때 | 필요한 파일 복원 후 |
|---|---|---|---|
| TRK183·DV1 선정 38건 | 38 통과 | 후보 9개를 모두 빼면 첫 PWM 검사 준비 중 `ui/link44.inc` 누락. 그 파일 하나만 빼도 같은 오류 | 9개 중 `ui/link44.inc`만 복원하고 나머지 8개를 뺀 상태에서 38 통과 |
| [C-40 출력 검사](tests/air_sensor_c40/test_c40.py#L69) | 4 통과 | `motor_bench.inc` 읽기 실패 | 4 통과 |
| [GND180 순간 반응](tests/ground_ramp_180/ramp_cases.py#L395) | 1 통과 | `ground180.inc` 포함 실패 | 1 통과 |
| [C-25 상태 표시](tests/k1_voltage_c25/test_c25.py#L158) | 1 통과 | `ui/control_page.inc` 포함 실패 | 1 통과 |
| [C-48 보드 대조](tests/air_drive_c48/test_c48.py#L139) | 1 통과 | `ui/air48.inc` 포함 실패 | 1 통과 |
| [C-88 옵션 8조합](tests/adc_capture_c88/check.py#L56-L72) | 기대대로 허용·거부 | `adc_capture88.inc` 포함 실패 | 8조합 결과 일치 |

**현행 검사에서 이전 화면이 필요한 이유**　[TRK183 검사](tests/track_183/test_track183.py#L8-L15)는 [MAN181 모의 보드](tests/manual_181/test_manual.py#L105-L120)를 재사용한다. 이 코드는 [C-48](tests/air_drive_c48/test_c48.py#L10-L16)과 [C-44](tests/air_link_c44/test_c44.py#L10-L17)를 통해 C-38의 `gate`를 먼저 만든다. 이때 TRK183 옵션 없이 기본 화면을 컴파일하므로 `ui/link44.inc`가 필요하다. 그 다음에 TRK183 옵션으로 실제 검사 대상을 만든다. 예전 회차 폴더를 한꺼번에 이동하면 이 연결이 깨진다.

기준 사본과 후보 8개 제외 사본에서 사용한 현행 검사 명령이다. [track_183](tests/track_183/) 디렉터리에서 실행했다.

```bash
python3 -m pytest -q -p no:cacheprovider --maxfail=1 \
  test_track183.py::test_pwm test_track183.py::test_regulate test_track183.py::test_tracks \
  test_drive_runtime.py::test_dv1_same_pi test_drive_runtime.py::test_dv1_loss \
  test_drive_runtime.py::test_dv1_handoff test_drive_runtime.py::test_ros_five_second_turn_released_early \
  test_drive_off_order.py test_k1_priority.py
```

**조사에서 정한 분리 기준**　동일한 주행 설정으로 위 검사와 해당 과거 모드 검사를 다시 통과하고, 옮긴 코드를 켠 설정의 검사도 통과해야 한다. 원문을 읽는 테스트와 문서 링크까지 확인한다. 이 조사에서는 실제 코드 이동, 전체 프로필 회귀, 보드 재빌드, 설치, 주행을 하지 않았다.

## 5. 분리 전 조사 기준과 한계

- 기준은 2026-12-31 로컬 작업 트리와 기존 설치 기록이다. [STM32 62ba191f](../assets/logs/sensor_design/2026-12-31_common_drive/off_order_idle/README.md) ELF `83433df64180…`, [ESP32 32eed90d](../assets/logs/sensor_design/2026-12-31_common_drive/dispatch_idle/artifacts.json) ELF `7886e4714843…`와 BIN `f07b0d52e9b2…`의 전체 SHA-256이 기록과 일치했다. 이번 조사는 보드에서 직접 읽은 값과 대조하지 않았다. 로컬 소스에 남은 주석·공백·줄바꿈과 빌드 옵션 차이를 보존했다.
- STM32 Debug의 `Core/Src/subdir.mk`와 ESP32 캐시의 `compile_commands.json`에서 TRK183=1, AIR48=0을 확인했다. STM32 ADC 품질과 원시 기록 옵션은 0이다. 저장소에서 새로 만든 빌드는 옵션이 달라질 수 있다.
- [확인표](TRK183_File_Inventory_ko.md)의 STM32 Core 53개, ESP32 main 35개, shared 28개를 대상으로 했다. STM32 Debug의 Core 의존성 파일 23개와 ESP32의 main 오브젝트 6개에 대한 Ninja `-t deps` 결과를 대조했다. 공용 파일은 양쪽 20개, STM32 전용 3개, ESP32 전용 5개다. 두 앱 합계 109개가 한쪽 이상에 포함됐다.
- ELF는 `nm -l --defined-only`로 코드 심볼과 디버그 위치를 대조했고, STM32의 이전 시험은 오브젝트와 링크 맵의 제외된 섹션도 확인했다. 파일 단위 의존성은 안쪽 분기가 전부 실행된다는 뜻이 아니다. 116개와 별도 앱 6개 사이에 바이트 단위로 동일한 소스 파일은 없었다. 모든 함수의 의미상 중복 여부를 판정한 것은 아니다.
- 범위는 C·헤더·포함 파일·정의표·시작 어셈블리다. HAL·CMSIS·ESP-IDF, 빌드 생성물과 PC 검사 코드는 파일 수에서 제외했다. 빌드 설정과 검사는 의존성 근거로만 사용했다. 38건 통과만으로 파일 삭제 가능 여부나 실기 동작을 확정할 수 없다.

## 6. STM32 이전 듀티 시험 분리 · 583349ee

**기존 코드**　[분리 전 1184~2086행 전체](https://github.com/pr0ved99/TIL/blob/62ba191fc2d66b2f3a132dd2bcc88a971990f78c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1184-L2086)는 UART 파일 중간에서 903줄을 차지했다. 바깥 조건 두 줄을 제외한 [본문 901줄](stm32_uart_mvp/Core/Src/duty_bench.inc#L1-L901)은 그대로 보존했다. 예전 본문에서 찾던 행 번호에서 1,184를 빼면 새 파일의 행 번호가 된다. 예전 UART 파일 2087행부터는 900을 뺀다.

**역할**　이전 시험의 `preview_intercept()`가 명령 순서와 사용 가능 여부를 판단하고 `preview_poll()`이 시험 상태와 유효 시간을 확인한다. 공중 시험과 예전 지면 시험이 함께 들어 있다.

**연결**　[handle_line()](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1311-L1314)이 파싱한 명령을 [preview_intercept()](stm32_uart_mvp/Core/Src/duty_bench.inc#L753-L802)에 전달한다. [uart_mvp_process()](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1641-L1658)가 수신 처리 뒤 [preview_poll()](stm32_uart_mvp/Core/Src/duty_bench.inc#L804-L815)을 호출한다. 두 호출 모두 이전 시험을 켠 경우에만 남는다.

**변경**　이전 시험은 UART 파일 안의 상태와 정적 함수를 함께 쓴다. 같은 폴더의 `.inc`를 원래 자리에서 읽으면 선언 순서와 접근 범위가 유지된다. 독립적인 `.c`로 나눌 때 필요한 상태 전달 함수나 빌드 대상 추가가 없다. 대신 이 파일은 혼자 컴파일할 수 없다.

**교체 범위**　[기존 1184~2086행](https://github.com/pr0ved99/TIL/blob/62ba191fc2d66b2f3a132dd2bcc88a971990f78c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1184-L2086)을 아래 [세 줄](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1074-L1076)로 바꿨다. 첫 줄과 마지막 줄은 그대로다. 앞뒤 함수와 설정은 유지했다.

```c
#if TMR_DUTY_BENCH_ENABLED
#include "duty_bench.inc"
#endif
```

**실행 흐름**　TRK183에서는 [main.h의 듀티 시험 옵션](stm32_uart_mvp/Core/Inc/main.h#L89-L94)이 0이므로 전처리기가 위 포함문을 건너뛴다. [DV1 분기](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1282-L1311)에서 PI 요청을 먼저 처리한다. 이전 시험 옵션을 켠 사본에서는 [선택](stm32_uart_mvp/Core/Src/duty_bench.inc#L654-L681) → ARM → 속도 0 명령 → 시작 대기 순서다. ARM을 기다리는 중 300 ms가 되거나 비상정지 입력이 들어오면 [허가 검사](stm32_uart_mvp/Core/Src/duty_bench.inc#L111-L131)가 실패한다. 이때 다음 주기 검사에서 [preview_close()](stm32_uart_mvp/Core/Src/duty_bench.inc#L96-L109)가 출력을 끈다. DISARM은 시험 상태를 닫은 뒤 공통 처리기로 이어진다.

### PC에서 비교한 결과

| 확인 기준 | 결과 |
|---|---|
| 새 포함문을 본문으로 되돌리면 원본 파일과 일치 | 바이트 전체 일치. 원본 SHA-256 `7900735b9d940c5c77336ddb9ae6efa2703b898e9a7690545fe741a1a5306c77` |
| PC의 `cc -E -P`로 UART 파일 전체 비교 및 `-fsyntax-only` 검사 | TRK183, AIR48, GND179·180·181, AIR182, 센서 전용, 이전 듀티 시험 진단 켬·끔 등 9개 설정에서 전처리 결과 동일, 문법 검사 통과 |
| TRK183과 이전 듀티 시험 동시 선택 | 분리 전후 모두 같은 두 전처리 오류로 거절 |
| [이전 시험 PC 검사](tests/duty_bench/test_dispatch.py)와 [가상 UART 입력](tests/duty_bench/dispatch.c) | 진단 켬·끔 모두 분리 전후 통과. 방향별 부호, 잘못된 순번, 299/300 ms 경계, 비상정지 시 허가 거절, ARM·속도 0·DISARM을 확인 |
| [TRK183 전체](tests/track_183/)와 [C-40 단독 출력](tests/air_sensor_c40/test_c40.py#L69) | 분리 후 각각 306건과 4건 통과. 4절 선정 38건은 306건에 포함 |
| [기존 계약 검사](tests/test_firmware_contract.py) | 분리 전후 21건 통과, 6건 실패. 시험 옵션·엔코더·비상정지·출력·명령·텔레메트리의 실패 위치와 내용이 같았다 |
| [GND176 전체 재생](tests/ground_pi_176/check176.py) | 분리 전후 모두 [사전 조건](tests/test_sensor_link_wifi.py#L159)에서 중단. 도구는 센서 링크 시험 옵션 0을 기대하고 작업 트리는 1이다. GND176 주행 시나리오는 실행하지 못했다 |

`583349ee` 당시 저장소의 `Projects/Tracked_Mobile_Robot`에서 아래 명령으로 주행 306건, 이전 시험 2건, C-40 4건을 한꺼번에 실행해 312건 모두 통과했다. 이후 ESP32 화면 선택 검사 7건이 주행 검사에 추가됐다. 기존 계약 검사와 GND176은 위 표와 같이 별도로 실행했다.

```bash
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183 03_Firmware/tests/duty_bench 03_Firmware/tests/air_sensor_c40/test_c40.py::test_only_one_output_and_no_restart
```

STM32 분리 단계에서는 ESP32 소스와 보드 설정을 유지했다. MCU 빌드·설치·실물 시험을 하지 않았으므로 분리 후 ELF나 실제 주행은 확인하지 않았다.

## 7. ESP32 이전 시험 화면 분리 · a8f0925e

브라우저에서 [루트 주소](esp32_wifi_link/main/wifi_link_main.c#L952-L956)를 열면 [page_get()](esp32_wifi_link/main/wifi_link_main.c#L413-L418)이 `PAGE`를 보낸다. 어느 화면을 넣을지는 **ESP32를 빌드할 때** 정한다. 화면의 PI·PWM 모드 선택은 이미 받은 TRK183 화면 안에서 처리한다.

**기존 코드**　[기존 706줄 전체](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/duty_page.inc#L1-L706)에서 처음 여섯 줄이 화면을 선택하고 7~705행이 이전 시험의 HTML·CSS·자바스크립트를 정의했다. 마지막 706행은 조건문을 닫았다. [이전 화면 본문 전체](esp32_wifi_link/main/ui/duty176.inc#L1-L699)를 그대로 옮겼다. 기존 본문의 행 번호에서 6을 빼면 새 위치가 된다.

**역할**　`ui/duty_page.inc`는 시험 화면 하나를 골라 HTTP 응답에 쓰는 `PAGE`를 정의한다.

**연결**　[상위 분기](esp32_wifi_link/main/wifi_link_main.c#L284-L289)에서 `TMR_ESP_DUTY_BENCH_ENABLED`가 1일 때만 이 선택기를 읽는다. 0일 때는 [기존 무선 조종 화면](esp32_wifi_link/main/ui/control_page.inc)을 바로 포함한다.

**변경**　기존 `#else` 안의 코드만 같은 디렉터리의 `duty176.inc`로 옮겼다. [K1 패널과 통신 확인](esp32_wifi_link/main/ui/duty176.inc#L32-L33), [공통 속도표](esp32_wifi_link/main/ui/duty176.inc#L96-L100)의 상대 경로가 유지된다. [공용 설정](shared/air48.h#L38-L44)상 TRK183을 켜면 `TMR_DRIVE_LINK_ENABLED`도 참이다. 두 조건을 뒤집으면 TRK183이 `air48.inc`를 선택하므로 순서가 중요하다.

**교체 범위**　[기존 7~705행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/duty_page.inc#L7-L705)을 `#include "duty176.inc"` 한 줄로 교체했다. 기존 1~6행과 마지막 `#endif`를 포함한 [현재 파일 전체](esp32_wifi_link/main/ui/duty_page.inc#L1-L8)는 아래와 같다.

```c
#include "../../../shared/motor_bench.h"
#if TMR_TRACK183_ENABLED
#include "track_control_page.inc"
#elif TMR_DRIVE_LINK_ENABLED
#include "air48.inc"
#else
#include "duty176.inc"
#endif
```

### 분리 전후 HTML 비교

PC의 `cc`로 [실제 화면 선택 부분](esp32_wifi_link/main/wifi_link_main.c#L284-L289)을 설정별로 전처리한 뒤 `PAGE`를 출력했다. 8개 설정 모두 전처리 결과와 HTML 본문이 각각 분리 전후 바이트 단위로 일치했다. 표의 크기에서 C 문자열 끝의 널 문자는 제외했다.

| 설정 | 브라우저에 표시되는 제목 | 본문 크기 |
|---|---|---:|
| `TMR_TRACK183_ENABLED=1` | TRK183 · 궤도 주행 시험 | 47,322 B |
| `TMR_AIR48_ENABLED=1` | C-48 · 공중 단측 전진 | 15,156 B |
| `TMR_GROUND179_ENABLED=1` | 지면 179 · 제자리 우회전 | 15,196 B |
| `TMR_GROUND180_ENABLED=1` | 지면 180 · M50 · 좌우 기동 듀티 측정 | 16,319 B |
| `TMR_GROUND181_ENABLED=1` | 수동 우회전 · MAN181 | 16,919 B |
| `TMR_AIR182_ENABLED=1` | AIR182 · 공중 오른쪽 후진 | 16,916 B |
| 시험 켬, 주행 프로필 없음 | TMR 176 · 모터 시험 | 57,188 B |
| 시험 끔, 주행 프로필 없음 | 궤도 로봇 · 무선 제어 | 63,241 B |

- **현행 TRK183**　기존 로컬 BIN과 ELF에서 같은 47,322바이트의 화면과 끝 문자를 각각 한 번 찾았다. 본문 SHA-256은 `7fc5a0e128244e5afa2942b7deef93b004f814a681d8babadd651c9e1fec61ca`다. 새 펌웨어 빌드·설치·실물 주행은 수행하지 않았다.
- **기본 TMR 176**　C-47 당시 `8f67791e`의 화면과도 57,188바이트가 같았다. [C-47 검사 변경](tests/history_c47/check.py) `82cc98bf`에서 당시 설명서의 11개 블록과 3개 파일을 해당 버전으로 대조한다. 기존 검사는 분리 전부터 최신 `bench_web.inc`와 비교하다가 실패했다. `--installed`로 현재 소스까지 C-47과 같다고 요구하면 여전히 거절한다. [현재 화면 검사](tests/history_c47/test_c47.py#L264-L271)는 모의 ESP32가 내보낸 `PAGE`에서 TMR 176과 C-47 표시를 확인한다.
- **회귀 검사**　[화면 선택 검사](tests/track_183/test_page_selection.py)가 7개 시험 설정 각각에서 `PAGE` 선언이 하나인지, 해당 화면 파일을 직접 읽을 때와 전처리 결과가 같은지 대조한다. 일반 조종 화면은 [C-25 모의 ESP32](tests/k1_voltage_c25/test_c25.py#L34-L50)에서 별도로 다룬다. 제어권·명령 만료·출력 차단·재접속 처리와 보드 설정은 그대로다.

프로젝트 폴더에서 다음 명령으로 당시 자료와 현행 화면을 각각 확인할 수 있다.

```bash
python3 -B 03_Firmware/tests/history_c47/check.py --guide-only
python3 -B 03_Firmware/tests/air_drive_c48/check.py --guide-only
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183/test_page_selection.py 03_Firmware/tests/history_c47/test_c47.py::test_served_page
```

전체 PC 검사는 아래 범위에서 **575건 통과**다. 위의 화면 선택 7건과 C-47 화면 1건을 포함한다.

```bash
(
  cd 03_Firmware/tests &&
  python3 -B -m pytest -q -p no:cacheprovider track_183 history_c47/test_c47.py air_drive_c48/test_c48.py k1_voltage_c25/test_c25.py air_link_c44/test_c44.py ../../04_PC_Serial_Control/tests/test_link_history_c47.py
)
```

## 8. STM32 UART 응답 오류 시험 분리 · eab2dd71

**먼저 볼 곳은 [handle_disarm()](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1090-L1118)이다.** STM32는 거리 이동을 취소하고 양쪽 출력을 끈다. 이어서 목표 속도를 0으로 만들고 비상정지 잠금 여부에 따라 상태를 갱신한다. 이 순서를 끝낸 뒤 응답을 보낸다. 지연 시험을 켜도 500 ms 늦어지는 것은 응답뿐이다. 응답 자체가 차체의 물리적 정지까지 증명하지는 않는다.

### 평소 코드에서 빠지는 부분

[설정 14개](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L35-L54)는 모두 `0U`다. 이전 PC 검사에서는 임시 사본의 이 설정들을 바꿔 시험하므로 이름과 위치를 같은 소스에 유지했다. 이 중 통신 시험 13개만 [새 파일](stm32_uart_mvp/Core/Src/uart_fault_test.inc#L1-L279)로 묶었다. 모터 출력 시험은 [특정 CMD에서 양쪽에 100‰를 적용하는 코드](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1022-L1044)다. 고정 PWM을 적용하는 별도 기능이므로 이번 분리 범위에서 제외했다.

| 시험 대상 | 개수 | 시험에서 바꾸는 값 | 소스 |
|---|---:|---|---|
| DISARM 응답 형식 | 9 | 이전 순번, ARM으로 잘못 회신, 순번 중복, 끝 쉼표, 32비트 범위 초과, 잘린 이름, 중간 CR, 제어 문자, 과도한 길이 | [try_disarm_test_ack](stm32_uart_mvp/Core/Src/uart_fault_test.inc#L164-L279) |
| DISARM 응답 시각 | 1 | 정지 조건을 만족한 첫 회신만 500 ms 지연하고 처리 시각을 유지 | [조건 검사와 전송](stm32_uart_mvp/Core/Src/uart_fault_test.inc#L104-L143) |
| PING 응답 | 2 | 첫 PONG의 순번을 하나 줄이거나 PONG을 모두 생략 | [try_test_pong](stm32_uart_mvp/Core/Src/uart_fault_test.inc#L145-L162) |
| CMD 응답 | 1 | 조건을 연속으로 만족한 열 번째 속도 0 명령의 ACK를 기동당 한 번 생략 | [drop_cmd_ack_once](stm32_uart_mvp/Core/Src/uart_fault_test.inc#L52-L76) |

**기존 코드**　직전 로컬 커밋 `1ea36eeb`의 UART 파일에는 상태 변수 159~168행과 226~241행, CMD 응답 누락 856~880행, 지연 1144~1181행, PONG 처리 1192~1204행, 비정상 DISARM 응답 1211~1324행, 초기화 1654~1670행이 흩어져 있었다. 설정이 모두 꺼져도 일회성 상태 10개와 초기화, 항상 거짓을 반환하는 시험 함수와 호출이 전처리 결과에 남았다.

**역할**　`uart_mvp_protocol.c`는 명령 검증과 정지, 정상 응답을 맡고 `uart_fault_test.inc`는 시험에 필요한 상태와 응답 변경만 맡는다.

**연결**　[설정 조합](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L56-L98)을 먼저 검사한다. 주행 프로필과 시험 설정이 동시에 켜지면 전처리가 실패한다. 시험용 빌드에서는 [초기화](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1416-L1418) 이후 [CMD](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1067-L1071), [PING·DISARM·ARM](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1078-L1124), [지연 응답 처리](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1660-L1662)에서 필요한 함수만 호출한다.

**변경**　통신 시험이 하나라도 선택된 경우에만 본문을 포함한다. 이 방식은 정적 변수의 접근 범위를 유지하며 빌드 대상에 새 C 파일을 추가할 필요가 없다.

**교체 범위**　기존 856~880행 자리에 둔 [현재 813~815행](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L813-L815) 전체다. 바로 앞의 명령 만료 처리와 뒤의 거리 표본 처리는 유지했다. 다른 호출 지점도 이미 반영했다.

```c
#if UART_MVP_REPLY_FAULTS
#include "uart_fault_test.inc"
#endif
```

### 확인 범위

- [PC 모의 UART](tests/uart_fault/test_uart_fault_modes.py)에서 같은 입력을 정상 설정과 14개 설정별로 분리 전후에 재생했다. 15개 기록 모두 UART 바이트, 명령 순번, 상태, 좌우 PWM이 일치했다. 과도한 길이 시험은 기존대로 ACK 앞부분을 대기열에 넣고 X 256개와 줄바꿈은 동기 전송한다. PC에서는 꼬리가 먼저 관측됐다. 실물에서 단일 장문 프레임으로 수신되는지는 확인하지 않았다.
- TRK183, AIR48, GND179~181, AIR182, SENSOR, 이전 듀티 진단 끔·켬의 9가지 설정에서 PC 문법 검사를 통과했다. 기존 전처리 결과에서 위 상태 10개와 초기화, 빈 시험 함수와 호출을 제외하면 각 설정의 나머지 코드가 같았다. TRK183과 시험 14개를 하나씩 함께 켠 조합은 모두 거절했다.
- 주행·듀티·단일 출력 검사 411건, 신규 UART 15건과 정지 순서 1건이 통과했다. 별도 [기존 계약 검사](tests/test_firmware_contract.py)는 21건 통과·6건 실패에서 22건 통과·6건 실패가 됐다. 추가된 정지 순서 검사를 포함한 결과다. 실패 항목은 분리 전후 동일하며 ESP 브리지 시험 설정, 엔코더 API, 주 루프와 ARM 처리 순서에 대한 옛 코드 가정, 출력 상한 정의 위치와 송신 버퍼 크기다.
- `1e1d3c56`에서 [지연](tests/test_uart_late_ack.py)과 [누락](tests/test_uart_cmd_ack_drop.py) 검사에 필요한 거리 이동 모듈, 헤더와 모의 송신 완료 처리를 보완했다. 두 검사 모두 분리 전부터 `distance_move.h`가 누락돼 있었다. 기존 판정 조건 그대로 11개와 8개 묶음이 통과했다. 잘못된 설정값과 각각 13가지 충돌도 거절했다.
- PC 검사는 실제 UART 지연이나 기계적 정지 거리를 측정하지 않는다. 보드 빌드, 설치, 실물 구동은 진행하지 않았다.

프로젝트 폴더에서 정상 응답과 오류 응답을 비교하는 명령이다.

```bash
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/uart_fault 03_Firmware/tests/test_firmware_contract.py::FirmwareContractTest::test_uart_fault_replies_follow_shutdown
python3 -B 03_Firmware/tests/test_uart_late_ack.py --saved
python3 -B 03_Firmware/tests/test_uart_cmd_ack_drop.py --saved
```
