# TRK183 파일별 확인표

2027-01-01 · [판단 근거와 PC 비교](TRK183_Cleanup_Audit_ko.md) · [펌웨어 안내](README.md)

**읽는 법**　STM32와 ESP32 열의 함수명은 기존 ELF의 디버그 위치로 대조한 예를 [현행 소스 이름](TRK183_Drive_Names_ko.md)으로 표시했다. 실행 횟수나 진입 가능성을 나타내지 않는다. **입력**은 의존성 기록에는 있고 이 방법으로 함수는 식별하지 못한 경우다. 상수, 형식 선언, 인라인 함수, 화면 문자열도 여기에 해당할 수 있다. **제외**는 해당 빌드에서 입력 파일로 찾지 못한 경우다. 공용 파일은 두 보드를 따로 확인했다.

줄 수는 빈 줄과 주석, 조건부 분기를 포함한 물리 줄 수다. 파일 마지막에 개행이 없어도 마지막 줄을 센다. 현행 트리 119개 중 로컬 전용 설정 한 개는 이름만 적고 내용을 싣지 않았다.

**분리 후 기준**　파일과 줄 수는 `1cac07e6` 기준이다. 함수명과 의존성은 분리 전 두 보드의 빌드 기록에서 확인했다. 당시 116개 중 109개가 한쪽 이상에서 사용됐다. 이후 STM32 `duty_bench.inc`와 `uart_fault_test.inc`, ESP32 `ui/duty176.inc`를 분리했다. 세 파일은 PC에서 TRK183 전처리 대상에서 빠지는 것을 확인해 ‘조건부 제외’로 구분했다. 동일 설정에서는 119개 중 10개가 빠진다.

## STM32 · 55개

기준 폴더는 `stm32_uart_mvp/Core`다.

| 파일 | 줄 | STM32 | ESP32 | 판단 |
|---|---:|---|---|---|
| [Inc/speed_controller.h](stm32_uart_mvp/Core/Inc/speed_controller.h) | 79 | 제외 | 제외 | 분리 후보 · 이전 속도 제어 선언 |
| [Src/adc_capture88.inc](stm32_uart_mvp/Core/Src/adc_capture88.inc) | 187 | 제외 | 제외 | 분리 후보 · C-88 전용 |
| [Src/duty_bench.inc](stm32_uart_mvp/Core/Src/duty_bench.inc) | 901 | 조건부 제외 | 제외 | 이전 시험 본문 분리 완료 · [PC 검사](tests/duty_bench/test_dispatch.py) |
| [Src/uart_fault_test.inc](stm32_uart_mvp/Core/Src/uart_fault_test.inc) | 279 | 조건부 제외 | 제외 | UART 응답 오류 시험 13개 · [PC 검사](tests/uart_fault/test_uart_fault_modes.py) |
| [Src/ground180.inc](stm32_uart_mvp/Core/Src/ground180.inc) | 130 | 제외 | 제외 | 분리 후보 · GD2 전용 |
| [Src/motor_bench.inc](stm32_uart_mvp/Core/Src/motor_bench.inc) | 254 | 제외 | 제외 | 분리 후보 · 이전 듀티 시험, C-40 직접 참조 |
| [Inc/adc.h](stm32_uart_mvp/Core/Inc/adc.h) | 52 | 입력 | 제외 | 유지 |
| [Inc/distance_move.h](stm32_uart_mvp/Core/Inc/distance_move.h) | 91 | 입력 | 제외 | 유지 |
| [Inc/dma.h](stm32_uart_mvp/Core/Inc/dma.h) | 52 | 입력 | 제외 | 유지 |
| [Inc/drive_command_mapper.h](stm32_uart_mvp/Core/Inc/drive_command_mapper.h) | 19 | 입력 | 제외 | 유지 |
| [Inc/duty_trial.h](stm32_uart_mvp/Core/Inc/duty_trial.h) | 91 | 입력 | 제외 | 유지 · 기존 UART 파서가 간접 포함 |
| [Inc/duty_uart.h](stm32_uart_mvp/Core/Inc/duty_uart.h) | 20 | 입력 | 제외 | 유지 · UART 파서가 직접 포함 |
| [Inc/encoder_speed.h](stm32_uart_mvp/Core/Inc/encoder_speed.h) | 52 | 입력 | 제외 | 유지 |
| [Inc/gpio.h](stm32_uart_mvp/Core/Inc/gpio.h) | 49 | 입력 | 제외 | 유지 |
| [Inc/i2c.h](stm32_uart_mvp/Core/Inc/i2c.h) | 52 | 입력 | 제외 | 유지 |
| [Inc/k1_voltage.h](stm32_uart_mvp/Core/Inc/k1_voltage.h) | 41 | 입력 | 제외 | 유지 |
| [Inc/main.h](stm32_uart_mvp/Core/Inc/main.h) | 106 | 입력 | 제외 | 유지 |
| [Inc/motor_output.h](stm32_uart_mvp/Core/Inc/motor_output.h) | 27 | 입력 | 제외 | 유지 |
| [Inc/ring_buffer.h](stm32_uart_mvp/Core/Inc/ring_buffer.h) | 24 | 입력 | 제외 | 유지 |
| [Inc/stm32f4xx_hal_conf.h](stm32_uart_mvp/Core/Inc/stm32f4xx_hal_conf.h) | 495 | 입력 | 제외 | 유지 |
| [Inc/stm32f4xx_it.h](stm32_uart_mvp/Core/Inc/stm32f4xx_it.h) | 69 | 입력 | 제외 | 유지 |
| [Inc/tim.h](stm32_uart_mvp/Core/Inc/tim.h) | 63 | 입력 | 제외 | 유지 |
| [Inc/uart_frame_parser.h](stm32_uart_mvp/Core/Inc/uart_frame_parser.h) | 54 | 입력 | 제외 | 유지 |
| [Inc/uart_mvp_protocol.h](stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h) | 55 | 입력 | 제외 | 유지 |
| [Inc/usart.h](stm32_uart_mvp/Core/Inc/usart.h) | 55 | 입력 | 제외 | 유지 |
| [Src/adc.c](stm32_uart_mvp/Core/Src/adc.c) | 231 | `HAL_ADC_MspInit` | 제외 | 유지 |
| [Src/drive_supervisor.inc](stm32_uart_mvp/Core/Src/drive_supervisor.inc) | 715 | `air48_preempt` | 제외 | 유지 · 공통 출력과 정지 |
| [Src/air48_port.h](stm32_uart_mvp/Core/Src/air48_port.h) | 15 | 입력 | 제외 | 유지 |
| [Src/distance_move.c](stm32_uart_mvp/Core/Src/distance_move.c) | 184 | `distance_move_cancel` | 제외 | 보류 · 초기화와 취소 공유, CMD 입구 차단 |
| [Src/dma.c](stm32_uart_mvp/Core/Src/dma.c) | 55 | `MX_DMA_Init` | 제외 | 유지 |
| [Src/drive_command_mapper.c](stm32_uart_mvp/Core/Src/drive_command_mapper.c) | 93 | `drive_command_map` | 제외 | 보류 · 이전 CMD 경로, ELF 잔존 |
| [Src/drive_runtime.inc](stm32_uart_mvp/Core/Src/drive_runtime.inc) | 372 | `drive_handle_frame` | 제외 | 유지 |
| [Src/duty_trial.c](stm32_uart_mvp/Core/Src/duty_trial.c) | 232 | 입력 | 제외 | 분리 후보 · 오브젝트에만 듀티 시험 함수 존재 |
| [Src/encoder_speed.c](stm32_uart_mvp/Core/Src/encoder_speed.c) | 226 | `encoder_speed_update` | 제외 | 유지 |
| [Src/gpio.c](stm32_uart_mvp/Core/Src/gpio.c) | 95 | `MX_GPIO_Init` | 제외 | 유지 |
| [Src/drive_motion_monitor.inc](stm32_uart_mvp/Core/Src/drive_motion_monitor.inc) | 219 | `drive_monitor_motion` | 제외 | 혼합 · 현행 관측과 이전 제어기 |
| [Src/i2c.c](stm32_uart_mvp/Core/Src/i2c.c) | 117 | `HAL_I2C_MspInit` | 제외 | 유지 |
| [Src/k1_runtime.inc](stm32_uart_mvp/Core/Src/k1_runtime.inc) | 514 | `k1_service_poll` | 제외 | 혼합 · 전압 관측과 진단 옵션 |
| [Src/k1_voltage.c](stm32_uart_mvp/Core/Src/k1_voltage.c) | 171 | `k1_voltage_begin` | 제외 | 유지 |
| [Src/main.c](stm32_uart_mvp/Core/Src/main.c) | 1721 | `main` | 제외 | 혼합 · 주 루프, 기동 검사, 별도 핀 시험 |
| [Src/motor_output.c](stm32_uart_mvp/Core/Src/motor_output.c) | 254 | `motor_output_set_raw` | 제외 | 유지 |
| [Src/ring_buffer.c](stm32_uart_mvp/Core/Src/ring_buffer.c) | 74 | `ring_buffer_available` | 제외 | 유지 |
| [Src/speed_controller.c](stm32_uart_mvp/Core/Src/speed_controller.c) | 360 | 입력 | 제외 | 분리 후보 · 조건부 본문 제외 |
| [Src/stm32f4xx_hal_msp.c](stm32_uart_mvp/Core/Src/stm32f4xx_hal_msp.c) | 83 | `HAL_MspInit` | 제외 | 유지 |
| [Src/stm32f4xx_it.c](stm32_uart_mvp/Core/Src/stm32f4xx_it.c) | 247 | `BusFault_Handler` | 제외 | 유지 |
| [Src/syscalls.c](stm32_uart_mvp/Core/Src/syscalls.c) | 176 | 입력 | 제외 | 유지 · 시스템 지원 코드, 이 ELF에서 함수 미확인 |
| [Src/sysmem.c](stm32_uart_mvp/Core/Src/sysmem.c) | 79 | `_sbrk` | 제외 | 유지 |
| [Src/system_stm32f4xx.c](stm32_uart_mvp/Core/Src/system_stm32f4xx.c) | 747 | `SystemInit` | 제외 | 유지 |
| [Src/tim.c](stm32_uart_mvp/Core/Src/tim.c) | 399 | `HAL_TIM_Base_MspInit` | 제외 | 유지 |
| [Src/track_controller.inc](stm32_uart_mvp/Core/Src/track_controller.inc) | 191 | `track_compute_duty_permille` | 제외 | 유지 · 실제 PI 계산과 출력 |
| [Src/track183_tx.inc](stm32_uart_mvp/Core/Src/track183_tx.inc) | 60 | `track183_queue_end` | 제외 | 유지 |
| [Src/uart_frame_parser.c](stm32_uart_mvp/Core/Src/uart_frame_parser.c) | 378 | `uart_frame_parse` | 제외 | 혼합 · 일반 파서와 듀티 전용 파서 |
| [Src/uart_mvp_protocol.c](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) | 1680 | `handle_line` | 제외 | 유지 · 일반 통신과 시험 설정, 오류 응답 본문 분리 |
| [Src/usart.c](stm32_uart_mvp/Core/Src/usart.c) | 202 | `HAL_UART_MspInit` | 제외 | 유지 |
| [Startup/startup_stm32f446retx.s](stm32_uart_mvp/Core/Startup/startup_stm32f446retx.s) | 538 | `Default_Handler` | 제외 | 유지 |

## ESP32 · 36개

기준 폴더는 `esp32_wifi_link/main`다.

| 파일 | 줄 | STM32 | ESP32 | 판단 |
|---|---:|---|---|---|
| [ui/air48.inc](esp32_wifi_link/main/ui/air48.inc) | 418 | 제외 | 제외 | 분리 후보 · TRK183 이전 화면 |
| [ui/control_page.inc](esp32_wifi_link/main/ui/control_page.inc) | 878 | 제외 | 제외 | 분리 후보 · 별도 화면, C-25 의존 |
| [ui/duty176.inc](esp32_wifi_link/main/ui/duty176.inc) | 699 | 제외 | 조건부 제외 | TMR 176 화면 분리 완료 · [PC 검사](tests/history_c47/test_c47.py#L264-L271) |
| [ui/link44.inc](esp32_wifi_link/main/ui/link44.inc) | 250 | 제외 | 제외 | 보류 · 현행 PC 검사에 필요 |
| [bench/bench_feedback.inc](esp32_wifi_link/main/bench/bench_feedback.inc) | 337 | 제외 | `accept_bench_reply` | 혼합 · 기존 회신과 관측 |
| [bench/bench_owner.inc](esp32_wifi_link/main/bench/bench_owner.inc) | 357 | 제외 | `dry44_inputs_locked` | 유지 · 제어권과 시작 조건 |
| [bench/bench_plan.h](esp32_wifi_link/main/bench/bench_plan.h) | 51 | 제외 | 입력 | 유지 |
| [bench/bench_trial.inc](esp32_wifi_link/main/bench/bench_trial.inc) | 531 | 제외 | `begin_bench_trial` | 혼합 · 공통 상태 및 이전 시험 |
| [bench/bench_web.inc](esp32_wifi_link/main/bench/bench_web.inc) | 494 | 제외 | `append_trial_trace` | 유지 · 상태 공개 |
| [bench/bench_ws_parser.inc](esp32_wifi_link/main/bench/bench_ws_parser.inc) | 160 | 제외 | `parse_bench_ws_message` | 혼합 · 메시지 분기와 호환성 |
| [bench/drive_begin_tx.inc](esp32_wifi_link/main/bench/drive_begin_tx.inc) | 113 | 제외 | `drive_begin_step_locked` | 유지 |
| [bench/drive_exchange.inc](esp32_wifi_link/main/bench/drive_exchange.inc) | 130 | 제외 | `drive_exchange_locked` | 유지 |
| [bench/drive_input.inc](esp32_wifi_link/main/bench/drive_input.inc) | 98 | 제외 | `drive_input_locked` | 유지 |
| [bench/drive_view.inc](esp32_wifi_link/main/bench/drive_view.inc) | 43 | 제외 | `drive_view_locked` | 유지 |
| [bench/drive_wake.inc](esp32_wifi_link/main/bench/drive_wake.inc) | 23 | 제외 | `drive_uart_read` | 유지 |
| [bench/link44.inc](esp32_wifi_link/main/bench/link44.inc) | 669 | 제외 | `link44_step_locked` | 유지 · TX1 처리 |
| [bench/track183_history.inc](esp32_wifi_link/main/bench/track183_history.inc) | 89 | 제외 | `history183_diag` | 유지 |
| [bench/track183_http.inc](esp32_wifi_link/main/bench/track183_http.inc) | 29 | 제외 | `history183_get` | 유지 |
| [drive_owner.h](esp32_wifi_link/main/drive_owner.h) | 71 | 제외 | `drive_owner_reserve` | 유지 |
| [k1_telemetry.inc](esp32_wifi_link/main/k1_telemetry.inc) | 87 | 제외 | `k1_append_json` | 유지 |
| [ui/duty_page.inc](esp32_wifi_link/main/ui/duty_page.inc) | 8 | 제외 | 입력 | 유지 · TRK183, 공중·지면 시험, TMR 176 화면 선택 |
| [ui/k1_panel.inc](esp32_wifi_link/main/ui/k1_panel.inc) | 142 | 제외 | 입력 | 유지 · 전압 표시 |
| [ui/pi183.inc](esp32_wifi_link/main/ui/pi183.inc) | 256 | 제외 | 입력 | 유지 · PI 설정 |
| [ui/track_control_page.inc](esp32_wifi_link/main/ui/track_control_page.inc) | 502 | 제외 | 입력 | 유지 · 사용자 화면과 PI 요청 |
| [wifi_control_contract.c](esp32_wifi_link/main/wifi_control_contract.c) | 180 | 제외 | `control_read_i32` | 유지 |
| [wifi_control_contract.h](esp32_wifi_link/main/wifi_control_contract.h) | 90 | 제외 | `wifi_control_distance_goal_valid` | 유지 |
| [wifi_control_executor.c](esp32_wifi_link/main/wifi_control_executor.c) | 308 | 제외 | `cancel_status` | 유지 |
| [wifi_control_executor.h](esp32_wifi_link/main/wifi_control_executor.h) | 93 | 제외 | 입력 | 유지 |
| [wifi_control_owner.c](esp32_wifi_link/main/wifi_control_owner.c) | 52 | 제외 | `wifi_control_owner_init` | 유지 |
| [wifi_control_owner.h](esp32_wifi_link/main/wifi_control_owner.h) | 36 | 제외 | 입력 | 유지 |
| [wifi_control_state.c](esp32_wifi_link/main/wifi_control_state.c) | 408 | 제외 | `blocked` | 유지 |
| [wifi_control_state.h](esp32_wifi_link/main/wifi_control_state.h) | 142 | 제외 | 입력 | 유지 |
| [wifi_control_ticket.c](esp32_wifi_link/main/wifi_control_ticket.c) | 87 | 제외 | `wifi_control_ticket_invalidate` | 유지 |
| [wifi_control_ticket.h](esp32_wifi_link/main/wifi_control_ticket.h) | 51 | 제외 | 입력 | 유지 |
| `wifi_link_config.h` | 8 | 제외 | 입력 | 유지 · 로컬 설정, 저장소 제외 |
| [wifi_link_main.c](esp32_wifi_link/main/wifi_link_main.c) | 3418 | 제외 | `app_main` | 혼합 · 웹 서버, UART, 여러 제어 경로 |

## 공유 · 28개

기준 폴더는 `shared`다.

| 파일 | 줄 | STM32 | ESP32 | 판단 |
|---|---:|---|---|---|
| [air48.h](shared/air48.h) | 161 | `g180_position` | `air48_voltage` | 유지 · 프로필 선택과 변위 계산 |
| [drive_begin.h](shared/drive_begin.h) | 83 | 입력 | `drive_begin_axis` | 유지 |
| [drive_begin_rx.h](shared/drive_begin_rx.h) | 77 | `drive_decode_begin` | 제외 | 유지 |
| [drive_end.h](shared/drive_end.h) | 48 | `drive_end_request_name` | `drive_end_request_name` | 유지 |
| [drive_end_rx.h](shared/drive_end_rx.h) | 51 | `drive_decode_end` | 제외 | 유지 |
| [drive_feedback.h](shared/drive_feedback.h) | 52 | 입력 | `drive_end_stop_reported` | 유지 |
| [drive_feedback_history.h](shared/drive_feedback_history.h) | 41 | 제외 | `drive_receive_feedback` | 유지 · 이전 회신 관리 |
| [drive_feedback_match.h](shared/drive_feedback_match.h) | 65 | 제외 | `drive_match_feedback` | 유지 · 회신 대조 |
| [drive_feedback_rx.h](shared/drive_feedback_rx.h) | 80 | 제외 | `drive_decode_feedback` | 유지 · 회신 해석 |
| [drive_feedback_wire.h](shared/drive_feedback_wire.h) | 89 | `drive_feedback_reason_name` | `drive_feedback_reason_name` | 유지 |
| [drive_next_set.h](shared/drive_next_set.h) | 41 | 제외 | `drive_format_next_set` | 유지 |
| [drive_session.h](shared/drive_session.h) | 49 | `drive_session_matches` | `drive_session_matches` | 유지 |
| [drive_set.h](shared/drive_set.h) | 56 | 입력 | `drive_format_set` | 유지 |
| [drive_set_rx.h](shared/drive_set_rx.h) | 78 | `drive_decode_set` | `drive_rx_number` | 유지 |
| [drive_set_timing.h](shared/drive_set_timing.h) | 48 | `drive_check_received_set` | 제외 | 유지 |
| [drive_speed_target.h](shared/drive_speed_target.h) | 12 | 입력 | 입력 | 유지 |
| [drive_start_config.h](shared/drive_start_config.h) | 33 | 입력 | 입력 | 유지 |
| [drive_target_time.h](shared/drive_target_time.h) | 45 | `drive_check_set` | 입력 | 유지 |
| [drive_wire_common.h](shared/drive_wire_common.h) | 35 | `drive_base_valid` | `drive_finish_frame` | 유지 |
| [drive_wire_rx.h](shared/drive_wire_rx.h) | 76 | `drive_check_frame` | `drive_check_frame` | 유지 |
| [ground_pi.def](shared/ground_pi.def) | 10 | 입력 | 입력 | 유지 · FF 기준점과 시간표 |
| [ground_pi.h](shared/ground_pi.h) | 191 | `ground_base_milli` | `ground_count_limit` | 유지 · FF 조회와 기존 계획 |
| [link44.h](shared/link44.h) | 94 | `air48_match` | `air48_match` | 유지 · 주행 교환 형식과 검사 |
| [motor_bench.h](shared/motor_bench.h) | 84 | 입력 | 입력 | 유지 · 공통 형식 |
| [motor_limits.h](shared/motor_limits.h) | 11 | 입력 | 입력 | 유지 · 공통 출력 제한 |
| [sensor_pair.h](shared/sensor_pair.h) | 44 | `sensor41_read` | `sensor41_read` | 유지 |
| [speed_modes.h](shared/speed_modes.h) | 73 | 제외 | `speed_mode_name` | 유지 · ESP32 속도 모드 |
| [track_control_config.h](shared/track_control_config.h) | 162 | `trk_decode` | `trk_decode` | 유지 |

## 별도 앱 · 6개

각 앱에 자체 진입점이 있다. 로봇에 쓰는 두 앱과 분리해 보존하며 위의 119개에 합산하지 않는다.

| 파일 | 줄 | STM32 | ESP32 | 판단 |
|---|---:|---|---|---|
| [esp32_examples/01_hello_world/main/hello_world_main.c](esp32_examples/01_hello_world/main/hello_world_main.c) | 40 | 제외 | 제외 | 별도 보존 |
| [esp32_examples/02_freertos_task/main/freertos_task_main.c](esp32_examples/02_freertos_task/main/freertos_task_main.c) | 98 | 제외 | 제외 | 별도 보존 |
| [esp32_examples/03_wifi_sta/main/wifi_sta_main.c](esp32_examples/03_wifi_sta/main/wifi_sta_main.c) | 193 | 제외 | 제외 | 별도 보존 |
| [esp32_examples/04_http_server/main/http_server_main.c](esp32_examples/04_http_server/main/http_server_main.c) | 158 | 제외 | 제외 | 별도 보존 |
| [esp32_examples/05_websocket/main/websocket_main.c](esp32_examples/05_websocket/main/websocket_main.c) | 177 | 제외 | 제외 | 별도 보존 |
| [esp32_uart_bridge/main/uart_bridge_main.c](esp32_uart_bridge/main/uart_bridge_main.c) | 1911 | 제외 | 제외 | 별도 보존 |
