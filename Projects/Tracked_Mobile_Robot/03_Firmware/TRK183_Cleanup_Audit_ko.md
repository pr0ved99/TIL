# 지금 쓰는 주행 코드와 이전 시험 코드 구분

2026-12-31 · TRK183 · [파일별 확인표](TRK183_File_Inventory_ko.md) · [실물 검증 71](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md) · [펌웨어 안내](README.md)

**지금은 [현행 주행 흐름](#1-pi-우회전-한-번을-따라가는-순서)부터 읽으면 된다.** STM32의 이전 듀티 시험 본문 901줄을 [duty_bench.inc](stm32_uart_mvp/Core/Src/duty_bench.inc)로 옮겼다. UART 처리 파일은 2,832줄에서 1,932줄로 줄었다. TRK183에서는 원래 이 부분을 컴파일하지 않았다. 실행 속도나 메모리 사용량이 개선됐다고 판단할 근거는 없다.

**분리 전 조사**　두 앱과 공용 코드의 파일 116개 중 7개는 양쪽 빌드에서 모두 빠졌고, STM32의 다른 두 구현 파일은 컴파일 목록에만 남거나 최종 링크에서 함수가 빠졌다. 이 9개 중 ESP32의 `ui/link44.inc`는 현행 PC 검사 준비에 필요하다. 나머지 8개는 이전 시험과 함께 분리할 후보다. 분리 후에는 새 포함 파일 한 개가 늘어 전체 117개다. 6절에 변경 내용과 PC 검증 결과를 기록했다.

## 1. PI 우회전 한 번을 따라가는 순서

지난 카펫 시험의 좌 +500, 우 −500 CPS를 예로 든다. 목표가 도착한 순간, 실제로 PWM을 쓴 순간, 정지를 확인한 순간을 구분해 읽는다.

| 순서 | 확인할 질문 | 읽을 곳 |
|---|---|---|
| 1 | 누가 명령하는가 | ESP32의 [두 접속 주소](esp32_wifi_link/main/wifi_link_main.c#L965-L976)는 브라우저와 ROS 2를 구분한다. [브라우저 선택](esp32_wifi_link/main/ui/track183.inc#L362-L367)에서 PI는 DV1, PWM과 P는 TX1으로 간다. |
| 2 | 다른 연결에서 현재 명령을 덮을 수 있는가 | [제어권과 준비 조건](esp32_wifi_link/main/bench/bench_owner.inc#L96-L157), [입력 수락](esp32_wifi_link/main/bench/drive_input.inc#L34-L64), [시작 전송](esp32_wifi_link/main/bench/drive_begin_tx.inc#L62), [교환](esp32_wifi_link/main/bench/drive_exchange.inc#L62)을 본다. |
| 3 | STM32가 어느 경로로 받는가 | [주 루프](stm32_uart_mvp/Core/Src/main.c#L1568-L1592)에서 엔코더·선제 차단·K1·UART 순서를 보고 [handle_line](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1520-L1549) → [dv_line](stm32_uart_mvp/Core/Src/drive_runtime.inc#L336) → [dv_set](stm32_uart_mvp/Core/Src/drive_runtime.inc#L244)을 따라간다. |
| 4 | 속도를 어느 시점에 PWM으로 바꾸는가 | [air48_guard](stm32_uart_mvp/Core/Src/air48.inc#L159-L224)에서 [g179_observe](stm32_uart_mvp/Core/Src/ground179.inc#L109-L187)를 거쳐 [trk_update](stm32_uart_mvp/Core/Src/track183.inc#L95-L136)가 계산 시점을 정한다. DV1은 [dv_compute_pi](stm32_uart_mvp/Core/Src/drive_runtime.inc#L216-L240)에서 좌우 목표 한 쌍을 읽고 [trk_speed_pair → trk_regulate](stm32_uart_mvp/Core/Src/track183.inc#L56-L150)로 계산한다. 계산 도중 새 UART 바이트가 들어오면 적분을 되돌리고 적용을 미룬다. |
| 5 | 실제 출력과 정지는 어디서 결정하는가 | [air48_start](stm32_uart_mvp/Core/Src/air48.inc#L374-L472)가 기한과 출력 조건을 확인한다. [trk_write](stm32_uart_mvp/Core/Src/track183.inc#L19-L25)가 모터 출력을 요청한다. [air48_trip](stm32_uart_mvp/Core/Src/air48.inc#L40-L70)이 양쪽 출력을 먼저 끄고 [dv_off와 dv_observe_stop](stm32_uart_mvp/Core/Src/drive_runtime.inc#L83-L134)이 종료 사유와 정지 표본을 처리한다. |
| 6 | PC에서 왜 정지 확인과 반납을 구분하는가 | STM32의 [회신 선택](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L587-L615)과 ESP32의 [회신 처리](esp32_wifi_link/main/bench/drive_exchange.inc#L3-L62)를 읽는다. [회신 해석](shared/drive_feedback_rx.h), [보낸 요청과 대조](shared/drive_feedback_match.h), [순서와 이력 관리](shared/drive_feedback_history.h)가 각각 맡는 일을 구분한다. 제어 연결을 닫은 [9차 기록](../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)은 USB·무선 관측으로 정지를 확인했다. |

### 이름으로 판단하면 틀리기 쉬운 곳

- **실제 PI 제어기**는 STM32 [track183.inc](stm32_uart_mvp/Core/Src/track183.inc#L67-L93)에 있다. [speed_controller.c](stm32_uart_mvp/Core/Src/speed_controller.c#L1-L35)는 이전 시험 설정에서만 본문이 열린다. 둘 다 기본 출력 FF를 다루지만 이전 코드는 특정 정·역방향 속도를 별도로 조회하고, 현행 자동 FF는 [300·400·500 CPS 기준점](shared/ground_pi.def#L1-L5)을 보간해 500 이상에서는 마지막 값을 유지한다. 직접 지정 FF는 이 보간을 건너뛴다. 두 구현을 그대로 맞바꿀 수 없다.
- **과거 시험 번호가 붙은 공통 코드**도 있다. [프로필 선택](shared/air48.h#L13-L63)에서 TRK183은 `TMR_MANUAL_ENABLED`, `TMR_AXIS_CONTROL_ENABLED`, `TMR_DRIVE_LINK_ENABLED`를 함께 켠다. [air48.inc](stm32_uart_mvp/Core/Src/air48.inc#L24-L31)와 [ground179.inc](stm32_uart_mvp/Core/Src/ground179.inc#L30-L34)가 현행 파일을 포함한다. `g180_position()`도 [현재 변위 계산](stm32_uart_mvp/Core/Src/ground179.inc#L143-L145)에 쓰인다. 같은 파일의 [과거 5 ms 제한](stm32_uart_mvp/Core/Src/ground179.inc#L121-L127)은 GND179 설정에만 있다.
- **같은 이름의 서로 다른 파일**을 구분한다. [STM32 air48.inc](stm32_uart_mvp/Core/Src/air48.inc)는 실제 출력 경로이고 [ESP32 ui/air48.inc](esp32_wifi_link/main/ui/air48.inc)는 이전 화면이다. ESP32의 [bench/link44.inc](esp32_wifi_link/main/bench/link44.inc)는 TX1 처리에 남아 있고 [ui/link44.inc](esp32_wifi_link/main/ui/link44.inc)는 PC 모의 환경에서 필요하다.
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
| [ESP32 ui/link44.inc](esp32_wifi_link/main/ui/link44.inc) | 제외. **현재 PC 검사 때문에 이동 보류** | [기본 화면](esp32_wifi_link/main/ui/duty_page.inc#L38-L39)을 거치는 [C-38 모의 환경](tests/sensor_drive_c38/test_c38.py#L27-L42) |
| [STM32 speed_controller.c](stm32_uart_mvp/Core/Src/speed_controller.c) | 컴파일 입력. `TMR_DUTY_BENCH_ENABLED=0`에서 오브젝트에 정의된 코드 함수가 없다 | [이전 속도 시험](tests/speed_mode_candidate/phase70.py#L10-L35)과 CubeIDE 소스 목록 |
| [STM32 duty_trial.c](stm32_uart_mvp/Core/Src/duty_trial.c) | 컴파일 입력. 오브젝트에 존재하는 `duty_trial_begin/update/cancel`이 ELF에는 없다. 링크 맵의 제외 구간에서 확인 | [듀티 시험](tests/duty_trial_candidate/check.py#L60)과 [UART 파서](stm32_uart_mvp/Core/Src/uart_frame_parser.c#L319-L330). 파서가 포함하는 `duty_uart.h`와 `duty_trial.h` 유지 |

위 7개 제외 파일은 2,196줄이고 두 구현 파일까지 합하면 2,788줄이다. 이 중 현행 PC 검사가 참조하는 화면 한 개를 제외하면 분리 후보는 8개, 2,538줄이다. 메모리 사용량을 나타내지 않는다.

## 3. 한 파일에 같이 들어간 코드와 정리 순서

1. **STM32 이전 듀티 시험 분리 완료 · 583349ee**　[1184~1186행](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1184-L1186)에 조건과 포함문을 뒀다. [동시 사용 금지 검사](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L94-L114)와 [공통 DISARM 처리](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1326-L1350)는 유지했다. 이전 시험의 진입점과 변경 전후는 6절에서 확인할 수 있다.
2. **다음 후보는 ESP32 화면 선택이다.** [duty_page.inc](esp32_wifi_link/main/ui/duty_page.inc#L1-L7) 706줄 중 TRK183은 첫 부분에서 바로 `ui/track183.inc`를 선택한다. 나중에 `#else` 안의 이전 페이지를 따로 뺄 때 [다른 화면을 조합하는 PC 검사](tests/history_c47/check.py#L10-L14)도 맞춘다. [기존 링크 처리](esp32_wifi_link/main/wifi_link_main.c#L2546-L2562)와 화면 문자열은 분리해서 검토한다.
3. **통신 오류 주입 코드는 다음 순서다.** [파일 앞부분](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L35-L72)의 시험 플래그 14개는 모두 0이다. [오류 응답을 만드는 부분](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1188-L1325)과 [PC의 비정상 응답 시험](tests/uart_late_ack_candidate.py)이 연결돼 있다. 정상 PING·DISARM 회신과 시험 전용 응답을 일괄 제거하면 안 된다.
4. **기존 주행 명령과 공통 제어권 코드는 보류한다.** STM32의 [일반 프레임 입구](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1578-L1606)는 PING·DISARM만 허용한다. 앞에서 분기하는 DV1·TX1과 E41은 별도로 처리한다. ELF에는 여전히 `drive_command_map`과 `distance_move_*`가 있고 거리 상태는 [주기 검사](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1808-L1812)와 [종료](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1326-L1341)에서도 참조한다. ESP32에서도 `begin_bench_trial`은 ELF에 있으나 현행 [메시지 검사](esp32_wifi_link/main/bench/bench_ws_parser.inc#L86-L110)는 PV_SELECT를 거절한다. [이전 선택 함수](esp32_wifi_link/main/bench/bench_owner.inc#L196-L201)도 차단돼 있다. 기존 함수의 존재만으로 외부에서 기동할 수 있다고 판단할 수 없다.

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

**연결**　[handle_line()](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1549-L1552)이 파싱한 명령을 [preview_intercept()](stm32_uart_mvp/Core/Src/duty_bench.inc#L753-L802)에 전달한다. [uart_mvp_process()](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1893-L1910)가 수신 처리 뒤 [preview_poll()](stm32_uart_mvp/Core/Src/duty_bench.inc#L804-L815)을 호출한다. 두 호출 모두 이전 시험을 켠 경우에만 남는다.

**변경**　이전 시험은 UART 파일 안의 상태와 정적 함수를 함께 쓴다. 같은 폴더의 `.inc`를 원래 자리에서 읽으면 선언 순서와 접근 범위가 유지된다. 독립적인 `.c`로 나눌 때 필요한 상태 전달 함수나 빌드 대상 추가가 없다. 대신 이 파일은 혼자 컴파일할 수 없다.

**교체 범위**　[기존 1184~2086행](https://github.com/pr0ved99/TIL/blob/62ba191fc2d66b2f3a132dd2bcc88a971990f78c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1184-L2086)을 아래 [세 줄](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1184-L1186)로 바꿨다. 첫 줄과 마지막 줄은 그대로다. 앞뒤 함수와 설정은 유지했다.

```c
#if TMR_DUTY_BENCH_ENABLED
#include "duty_bench.inc"
#endif
```

**실행 흐름**　TRK183에서는 [main.h의 듀티 시험 옵션](stm32_uart_mvp/Core/Inc/main.h#L89-L94)이 0이므로 전처리기가 위 포함문을 건너뛴다. [DV1 분기](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1520-L1549)에서 PI 요청을 먼저 처리한다. 이전 시험 옵션을 켠 사본에서는 [선택](stm32_uart_mvp/Core/Src/duty_bench.inc#L654-L681) → ARM → 속도 0 명령 → 시작 대기 순서다. ARM을 기다리는 중 300 ms가 되거나 비상정지 입력이 들어오면 [허가 검사](stm32_uart_mvp/Core/Src/duty_bench.inc#L111-L131)가 실패한다. 이때 다음 주기 검사에서 [preview_close()](stm32_uart_mvp/Core/Src/duty_bench.inc#L96-L109)가 출력을 끈다. DISARM은 시험 상태를 닫은 뒤 공통 처리기로 이어진다.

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

저장소의 `Projects/Tracked_Mobile_Robot`에서 아래 명령으로 주행 306건, 이전 시험 2건, C-40 4건을 한꺼번에 실행해 312건 모두 통과했다. 기존 계약 검사와 GND176은 위 표와 같이 별도로 실행했다.

```bash
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183 03_Firmware/tests/duty_bench 03_Firmware/tests/air_sensor_c40/test_c40.py::test_only_one_output_and_no_restart
```

보드 설정과 ESP32 소스는 그대로다. 이번에 MCU 빌드·설치·실물 시험을 하지 않았으므로 분리 후 ELF나 실제 주행은 확인하지 않았다.
