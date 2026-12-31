# 주행 코드 이름 대조표와 PI 우회전 예제

2027-01-01 · 소스 `1cac07e6` · [현행 주행 흐름](TRK183_Cleanup_Audit_ko.md) · [파일별 확인표](TRK183_File_Inventory_ko.md)

**PI 계산을 찾을 때는 [track_compute_duty_permille](stm32_uart_mvp/Core/Src/track_controller.inc#L70-L99), 출력을 끈 이유를 찾을 때는 [drive_abort](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L40-L109)부터 본다.** 아래 링크는 현재 소스의 정의로 이어진다. 이전 빌드의 디버거와 과거 문서에는 왼쪽 이름이 나온다.

## 파일 5개

| 위치 | 이전 파일 | 현재 파일 | 여기서 확인할 내용 |
|---|---|---|---|
| STM32 | `air48.inc` | [drive_supervisor.inc](stm32_uart_mvp/Core/Src/drive_supervisor.inc) | 주행 허용 조건, 출력 직전 검사, 중단 처리 |
| STM32 | `ground179.inc` | [drive_motion_monitor.inc](stm32_uart_mvp/Core/Src/drive_motion_monitor.inc) | 양쪽 엔코더 표본, 변위, 속도 구간 검사 |
| STM32 | `track183.inc` | [track_controller.inc](stm32_uart_mvp/Core/Src/track_controller.inc) | 기동과 유지 듀티, P·PI 계산, 모터 출력 요청 |
| ESP32 | `ui/track183.inc` | [ui/track_control_page.inc](esp32_wifi_link/main/ui/track_control_page.inc) | 브라우저 설정, 명령 전송, 결과 표시 |
| 공용 | `shared/track183.h` | [shared/track_control_config.h](shared/track_control_config.h) | 양쪽 보드가 읽는 설정 형식과 값 검사 |

공용 설정 형식 `track183_plan_t`는 [track_control_plan_t](shared/track_control_config.h#L14-L20)로 바뀌었다. [ESP32의 ui/air48.inc](esp32_wifi_link/main/ui/air48.inc)는 과거 시험 화면이라 원래 이름을 유지한다. `DV1`, `TX1`, `TRK183`, `TMR_TRACK183_ENABLED`는 통신·로그·빌드에서 계속 같은 뜻으로 사용한다.

## 우회전 한 번을 읽는 방법

[현행 함수 세 개의 코드 72줄과 계산 예제](tests/common_drive/drive_pi_walkthrough.md)에서 아래 3~4단계를 한 줄씩 따라갈 수 있다.

아래는 기동을 마친 뒤, 좌측 전진과 우측 후진을 유지하는 DV1 PI 제어의 계산 예다. 숫자는 설명용이다.

1. **목표 접수**　좌 `+500`, 우 `−500` CPS가 담긴 SET을 받는다. [목표 검사](stm32_uart_mvp/Core/Src/drive_runtime.inc#L245-L267)를 통과하면 좌우 값을 한 쌍으로 저장하고 `accepted_seq`에 접수한 순번을 기록한다. 이 시점에는 새 목표의 PWM 적용 여부가 아직 정해지지 않았다.
2. **속도 측정**　[엔코더 표본 검사](stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L109-L121)에서 새 속도 구간을 확인한다. [제어 갱신](stm32_uart_mvp/Core/Src/track_controller.inc#L101-L145)은 DV1에서 계산에 쓸 구간 길이 `pi_interval_ms`와 적용 기한의 기준 시각 `pending_ms`를 따로 저장한다.
3. **방향과 크기 분리**　오른쪽 엔코더가 `−460 CPS`이고 명령 방향이 `−1`이면 [오른쪽 진행 방향으로 환산한 속도](stm32_uart_mvp/Core/Src/track_controller.inc#L148-L163)는 `−460 × −1 = 460 CPS`다. 목표 크기 500에서 460을 뺀 `+40 CPS`가 속도 오차다. 이 오차와 기본 출력 FF, 누적 오차를 써서 한쪽 듀티의 크기를 계산한다.
4. **출력 적용**　계산 결과가 가령 `150‰`라면 듀티는 `150 / 1000 = 15%`다. 오른쪽에 방향 부호를 다시 붙여 `−150`을 준비한다. [air48_start](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L397-L417)가 적용 기한과 허용 범위를 확인한다. 좌우 값이 기존과 같으면 쓰기를 생략하고, 다르면 [모터 출력을 요청](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L444-L467)한다.
5. **적용 확인**　[dv_applied](stm32_uart_mvp/Core/Src/drive_runtime.inc#L337-L346)가 설정된 출력과 타이머 값을 대조해 `applied_seq`를 갱신한다. `selected_seq`는 이번 계산에 선택한 목표 순번이다. [계산 중 UART 수신이 생기면](stm32_uart_mvp/Core/Src/drive_runtime.inc#L216-L241) 적분값을 복원하고 적용을 미뤄 같은 구간이 두 번 누적되는 것을 막는다.

**출력 종료와 정지 확인**도 시점이 다르다. 주행 중 `drive_abort`는 먼저 양쪽 출력을 0으로 만든다. [dv_off와 dv_observe_stop](stm32_uart_mvp/Core/Src/drive_runtime.inc#L83-L134)이 종료 원인과 이후 정지 표본을 처리한다.

## 함수 14개

| 이전 이름 | 현재 정의 | 역할 |
|---|---|---|
| `dv_line` | [drive_handle_frame](stm32_uart_mvp/Core/Src/drive_runtime.inc#L348) | DV1 수신 프레임을 종류별로 처리 |
| `dv_set` | [drive_accept_speed_target](stm32_uart_mvp/Core/Src/drive_runtime.inc#L245) | 속도 목표 검증과 접수, 방향 전환 시 정지 처리 |
| `air48_guard` | [drive_check_safety](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L159) | 주행 조건을 검사하고 이상 시 사유 반환 |
| `g179_observe` | [drive_monitor_motion](stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L109) | 두 궤도의 움직임과 표본 일관성 검사 |
| `trk_initial` | [track_initial_duty_permille](stm32_uart_mvp/Core/Src/track_controller.inc#L46) | 처음 요청할 부호 있는 듀티 선택 |
| `trk_update` | [track_update_output](stm32_uart_mvp/Core/Src/track_controller.inc#L101) | 기동·유지 구간과 갱신 시점 판단 |
| `dv_queue_pi` | [drive_queue_pi_window](stm32_uart_mvp/Core/Src/drive_runtime.inc#L205) | 이번 PI 계산에 쓸 구간 길이와 대기 시작 시각 저장 |
| `dv_compute_pi` | [drive_compute_pi_output](stm32_uart_mvp/Core/Src/drive_runtime.inc#L216) | 최신 좌우 목표를 한 번에 읽고 다음 출력과 순번 준비 |
| `trk_speed_pair` | [track_compute_duty_pair](stm32_uart_mvp/Core/Src/track_controller.inc#L148) | 양쪽 속도를 방향에 맞게 환산하고 출력에 부호 적용 |
| `trk_regulate` | [track_compute_duty_permille](stm32_uart_mvp/Core/Src/track_controller.inc#L70) | 한 궤도의 P·PI 듀티 크기 계산 |
| `trk_write_ok` | [track_duty_allowed](stm32_uart_mvp/Core/Src/track_controller.inc#L165) | 듀티 방향과 상한 검사 |
| `trk_write` | [track_apply_duty](stm32_uart_mvp/Core/Src/track_controller.inc#L19) | 모터 출력 모듈에 좌우 듀티와 방향 전달 |
| `trk_output_matches` | [track_output_matches](stm32_uart_mvp/Core/Src/track_controller.inc#L10) | 요청과 실제 적용값·타이머 비교값 대조 |
| `air48_trip` | [drive_abort](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L40) | 활성 시험의 출력 차단과 종료 사유 기록 |

## 짧은 변수 이름을 읽는 법

기존 호출 `trk_regulate(i, cps, dt)`는 `track_compute_duty_permille(track_index, measured_cps, elapsed_ms)`가 됐다. 여기서 `track_index`는 왼쪽 0, 오른쪽 1이고 `measured_cps`는 진행 방향 기준 초당 엔코더 카운트, `elapsed_ms`는 해당 속도 구간의 길이다. 반환값을 담는 `pm`은 `duty_permille`로 바꿨다. PI 구간 저장값 `dv.pi_dt`는 `dv.pi_interval_ms`, 적용 후보 순번 `selected`는 `selected_seq`로 바꿨다. 다른 문맥에 있는 같은 철자의 변수는 그대로 뒀다.

기존 내부 상태 `air48`, `g179`, `trk`, `dv`와 일부 보조 함수 이름은 남아 있다. 예전 문서에서 본 이름은 이 표의 왼쪽 열로 찾고, 현행 코드 검색에는 오른쪽 열을 쓴다.

## 확인 범위

- PC 주행 관련 427건, 이전 프로필 348건, 이전판 오류 재현 11건이 통과했다. 별도 [기존 펌웨어 계약 검사](tests/test_firmware_contract.py)는 변경 전후 모두 22건 통과, 같은 6건 실패다.
- 수정된 펌웨어 파일 17개의 토큰을 비교했다. 주석·공백을 제외한 변경은 식별자와 포함 경로에 한정됐다. PC에서 심벌 이름과 경로를 맞춘 뒤 UART 처리 9개 설정과 주 루프 7개 설정의 생성 어셈블리가 같았다. ESP32 화면 7개 설정의 전처리 결과도 일치했다.
- `80466e4d`에서 과거 안내서의 소스 링크를 당시 버전에 고정했다. M50 안내서는 `03_Firmware/tests`에서 `python3 ground_ramp_180/check.py --archived`로 당시 버전과 대조할 수 있다.
- 이번 확인은 노트북에서 수행했다. 보드용 바이너리 재빌드, 설치, 실물 주행은 진행하지 않았다.
