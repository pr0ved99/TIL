# TRK183 펌웨어 구조와 주행 명령 추적

**복습 순서**　[이전 이름과 새 이름](TRK183_Drive_Names_ko.md) → [현재 PI 흐름과 이전 시험 코드 구분](TRK183_Cleanup_Audit_ko.md) → [파일별 확인표](TRK183_File_Inventory_ko.md) 순서로 본다. 계산을 직접 따라가려면 [현행 PI 코드 한 줄씩 읽기](tests/common_drive/drive_pi_walkthrough.md)를 연다.

**12/31 · [DV1 실물 검증](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　PI는 [공통 주행 경로](tests/common_drive/drive_runtime.md), PWM·P는 TX1이다. 아래 2~6절의 함수 줄 번호와 재현 결과는 [DV1 연결 전 원본](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/TRK183_Firmware_Map_ko.md)을 기준으로 한다. 최신 PI 종료 처리는 [출력 종료 회신](tests/common_drive/drive_off_order.md)과 [PC 수신 처리](../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)를 본다.

2026-12-30 · [프로젝트 목표](../00_Project_Charter/01_Goal_and_Scope.md) · [시스템 경계](../01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md) · [설치와 검증 70](../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md) · [PC 추적기](tests/track_183/trace_tx1.py)

**브라우저는 주행을 요청하고 ESP32는 제어권을 관리한다. 양쪽 모터에 출력을 쓸지 최종 결정하는 쪽은 STM32다.** 세 판단은 서로 다른 시점에 일어난다. 실제 카펫 직진에서 STM32는 설정한 2초를 채워 출력을 껐다. ESP32가 정지를 확인하는 데 사용한 두 번째 표본은 출력 종료 349 ms 뒤에 기록됐다.

현재 ESP32에서는 [화면 선택기](esp32_wifi_link/main/ui/duty_page.inc#L1-L8) → [TRK183](esp32_wifi_link/main/ui/track_control_page.inc#L1-L8) → [PI 설정](esp32_wifi_link/main/ui/pi183.inc) 순서로 본다. 기본 듀티 시험의 [TMR 176](esp32_wifi_link/main/ui/duty176.inc)은 이 경로에서 빠진다.

현재 STM32에서는 [uart_mvp_process()](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1641-L1680) → [process_rx()](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1553-L1639) → [handle_line()](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1282-L1314) 순서로 본다. `,DV1,`이면 [drive_handle_frame()](stm32_uart_mvp/Core/Src/drive_runtime.inc#L348)이 PI 요청을 처리한다. `,TX1,`이면 [link44_request()](stm32_uart_mvp/Core/Src/drive_supervisor.inc#L555-L581)가 PWM·P 요청을 받는다. [이전 듀티 시험](stm32_uart_mvp/Core/Src/duty_bench.inc)은 TRK183에서 빠진다.

## 1. 로봇의 어느 부분을 펌웨어가 맡는가

첫 목표는 궤도형 차체의 저속 무선 주행·정지와 이동량을 검증하는 것이다. 이를 토대로 센서 계측, 궤도별 속도 제어, ROS 2 위치 추정과 목표 주행을 개발하고 있다.

```mermaid
flowchart TD
    B["브라우저 · 설정과 유지 요청"] -->|"WebSocket /ws"| E["ESP32-S3 · 제어권과 통신"]
    E -->|"UART1 → USART1 · TX1 / DV1"| S["NUCLEO-F446RE · 상태 판단과 좌우 제어"]
    S -->|"ECHO · TEL · K1 · 자이로 · 종료 보고"| E
    S -->|"TIM4 PWM + DIR"| D["MDD10A → 좌우 모터와 궤도"]
    D -->|"엔코더 TIM3 · TIM5"| S
    H["S0 비상정지"] -->|"K1 경유 모터 전원 차단"| D
    H -->|"별도 PC7 감지"| S
    A["RevA.3 계측 보드 · BNO085"] -->|"ADC1 + DMA · I2C1"| S
    L["RPLIDAR C1"] -->|"UART2"| E
    S -->|"USART2 · USB 진단"| P["PC 기록·대조"]
    E -->|"무선 이력 · 스캔"| P
    R["ROS 2 · 조작자 입력"] -->|"WebSocket /ws/ros2"| E
    N["Nav2 목표 · 모의 검증"] -. "실물 미연결" .-> R
```

- [전원과 비상정지](../01_System_Architecture/25_Physical_EStop_RevB_Circuit_Architecture_ko.md#L106-L129)에서 S0의 물리 차단 경로와 STM32 감지 경로가 갈린다. 소프트웨어가 출력 0을 기록한 것만으로 K1 접점 개방이나 차체 정지를 판정할 수 없다.
- [RevA.3 계측](../09_Electrical_Design/README.md)에서는 J3·J4 전류, J5·J6 온도, J7·J8 전압을 관찰한다. [PC 도구](../04_PC_Serial_Control/README.md)는 USB와 무선 기록을 대조한다. STM32 USART2는 진단용이며, 보드 간 명령은 USART1을 사용한다.
- [ROS 2의 ROOM-02 경로](../05_ROS2_Integration/bench/nav2_first_goal/command_path.md)는 Gazebo와 PC 모의 수신기까지 검증했다. C1의 스캔을 수집하는 기능과 Nav2가 실물 구동권을 갖는 기능은 별개다. STM32는 현재 HAL 메인 루프를 쓰며 CAN, STM32 FreeRTOS 전환, 선택적 LL 전환은 후속 단계다.

## 2. 어느 코드가 실제로 선택되는가

> 여기부터 6절까지는 DV1 통합 전의 TX1 분석이다. 현행 PI는 [DV1 접수·계산·출력 흐름](tests/common_drive/drive_pi_walkthrough.md)을 따라간다.

[공통 설정](shared/air48.h#L7-L69)에서 구동 프로필은 동시에 하나만 선택한다. 두 보드의 **로컬** 정의는 `TMR_TRACK183_ENABLED=1`, `TMR_AIR48_ENABLED=0`이다. 이 조합에서 `TMR_MANUAL_ENABLED`, `TMR_AXIS_CONTROL_ENABLED`, `TMR_DRIVE_LINK_ENABLED`가 모두 참이다. `air48.inc`라는 이름만 보고 제외하면 주행 상태 머신 전체를 놓친다.

| 읽을 곳 | 이 구성에서의 의미 |
|---|---|
| [STM32 기본 설정](stm32_uart_mvp/Core/Inc/main.h#L89-L94) | K1·센서 링크·자이로·진단을 켜고 예전 `TMR_DUTY_BENCH_ENABLED`는 끈다. 센서 링크의 일반 명령 제한과 TX1 전용 분기가 공존한다. |
| [STM32 포함 지점](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2258-L2263) | `uart_mvp_protocol.c` → [`air48.inc`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L1-L26) → [`ground179.inc`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L19-L35) → [`track183.inc`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc). 같은 번역 단위에서 내부 상태를 공유한다. `.inc`는 별도 스레드가 아니다. |
| [ESP32 설정](esp32_wifi_link/main/wifi_link_main.c#L46-L57)과 [전송 분기](esp32_wifi_link/main/wifi_link_main.c#L2791-L2801) | `TMR_ESP_DUTY_BENCH_ENABLED=1`이다. `preview_step()`과 `pair41_send()` 후 반환한다. 일반 `wifi_control_step()` 경로는 여기서 실행되지 않는다. |
| [기존 일반 명령 파서](stm32_uart_mvp/Core/Src/uart_frame_parser.c#L145-L168)와 [허용 목록](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2385-L2428) | 정상적인 일반 프레임 중 `PING`·`DISARM`만 허용한다. 일반 `ARM`·`CMD`·`ESTOP_RESET`은 막힌다. `handle_arm()`이 ELF에 있어도 `ARM,TX1,…`은 전용 처리기로 간다. |

**분석 기준을 확인한 방법**　로컬 STM32 `Debug/Core/Src/subdir.mk`와 ESP32 `main/CMakeLists.txt`, 기존 ELF의 함수 심벌을 확인했다. [PI 설치 기록](../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_panel_idle/build.json)의 STM32 ELF와 [종료 표시 설치 기록](../assets/logs/sensor_design/2026-12-29_sensor_link_183/stop_result_idle/build.json)의 ESP32 ELF·BIN이 각각 SHA-256까지 일치했다. ESP32의 이 환경에서 사용한 빌드 경로는 `~/.cache/tmr/esp32_wifi_link/build/`다. 앱 안의 `build/`에는 다른 구버전 BIN이 남아 있다. Git의 기본값, 로컬 빌드 설정, 실제 설치 이력을 구분한다. 이번에 보드 플래시를 다시 읽지는 않았다.

## 3. 한 번의 전진 요청이 PWM이 되기까지

### ESP32에서 브라우저와 UART의 속도를 분리한다

1. [`app_main()`](esp32_wifi_link/main/wifi_link_main.c#L3298-L3316)이 ESP-IDF의 FreeRTOS에서 STM UART 작업과 C1 수집 작업을 만든다. [UART1](esp32_wifi_link/main/wifi_link_main.c#L981-L1017)은 STM32와 115200 bps, 8N1로 통신한다. [UART2](esp32_wifi_link/main/wifi_link_main.c#L3105-L3117)는 C1용이다. [`/api/track183`](esp32_wifi_link/main/bench/track183_http.inc)은 이력 조회용이다.
2. [화면](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L328-L354)이 `BV,TX1_RUN`으로 시작을 요청한다. [유지 요청](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L419-L452)은 이전 응답과 유효한 티켓을 확인하고 지난 전송에서 75 ms 이상 지난 경우에 보낸다. 이 값은 고정 전송 주기가 아니다.
3. [`pv_receive()`](esp32_wifi_link/main/bench/bench_web.inc#L93-L125)가 [문법과 계획](esp32_wifi_link/main/bench/bench_ws_parser.inc#L68-L136)을 읽고 `s_stm_lock` 안에서 [`pv_admit_locked()`](esp32_wifi_link/main/bench/bench_owner.inc#L195-L255)를 호출한다. 기동 번호·연결·요청 순서·티켓·전압·텔레메트리를 검사해 `preview_owner`에 보관한다. 브라우저의 `pv_ack`는 ESP32의 접수 결과다.
4. [`stm_uart_rx_task()`](esp32_wifi_link/main/wifi_link_main.c#L2803-L2846)가 수신 전후에 [`preview_step()`](esp32_wifi_link/main/wifi_link_main.c#L2461-L2496)을 실행한다. [`link44_step_locked()`](esp32_wifi_link/main/bench/link44.inc#L609-L669)는 직전 회신을 기다리며 유지 단계에서는 120 ms 간격을 기준으로 최신 계획을 꺼낸다. 실제 쓰기 직전 [`preview_write()`](esp32_wifi_link/main/wifi_link_main.c#L2309-L2334)가 정지 외 요청의 권한을 다시 확인한다. 브라우저 패킷 한 개와 UART 한 줄이 항상 일대일로 대응하지는 않는다.

### STM32는 바이트를 받은 뒤 메인 루프에서 결정한다

[초기화](stm32_uart_mvp/Core/Src/main.c#L1482-L1563)에서 TIM4 출력을 0으로 준비하고, TIM3·TIM5 엔코더와 자체 검사를 거쳐 USART1 수신과 K1 계측을 시작한다. [메인 루프](stm32_uart_mvp/Core/Src/main.c#L1566-L1593)는 엔코더 공개 → 비상정지·유휴 출력 확인 → K1 갱신 → UART와 제어 처리 → 자이로 수신 → 진단 순서로 반복한다. 주기별로 별도 태스크를 두지 않고 각 함수가 시각과 준비 상태를 검사한다.

| 위치 | 읽고 쓰는 데이터와 역할 |
|---|---|
| [HAL 콜백](stm32_uart_mvp/Core/Src/main.c#L1670-L1680) → [`uart_mvp_on_rx_complete()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2592-L2623) | 수신한 한 바이트를 [링 버퍼](stm32_uart_mvp/Core/Src/ring_buffer.c#L19-L32)에 넣고 다음 인터럽트 수신을 건다. 오류·포화 시 재동기화 표식을 남긴다. |
| [`process_rx()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2625-L2706) | 한 회 최대 64바이트를 꺼낸다. 바이트마다 E-stop 및 명령 만료를 확인한다. LF까지 모으고, 동기 상실 시 손상된 줄을 버린다. `0x18`은 현재 줄을 취소하는 제어 문자다. |
| [`handle_line()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2352-L2376) | 첫 필드 뒤 `,TX1,`이면 전용 처리기로 넘긴다. 다른 줄이면 활성 TX1을 먼저 닫고 E41 또는 일반 파서로 진행한다. |
| [`uart_mvp_process()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2708-L2741) | RX 전후에 [`uart_tx_poll()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L524-L608)을 부른다. 이때 [`link44_poll()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L294-L310)도 돌아 새 요청 없이도 종료할 수 있다. 새 출력은 RX 처리 뒤 `air48_start()`가 쓴다. |

### 회신과 계측값이 같은 UART를 쓰는 방식

[송신 큐](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L310-L335)는 진행 중인 한 줄, 일반 회신 네 칸, 최신 TEL을 따로 보관한다. [다음 줄 선택](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L538-L607)은 일반 회신 → 수신 대기가 없는 TX1 회신 → TEL → 자이로 → K1 → 페어링 제안 → [종료 R183·계측 D183](stm32_uart_mvp/Core/Src/track183_tx.inc#L51-L60) 순이다. [송신 완료 인터럽트](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L490-L495)는 완료 표시만 남긴다. 이미 전송 중인 줄은 끝까지 보낸다.

[TEL](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L671-L710)은 100 ms 간격을 기준으로 로봇 상태와 출력·속도·누계를 보고한다. 여기의 `batt_mv=0`은 고정 필드다. J7·J8의 실측 전압은 [별도 K1 메시지](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L425-L473)에서 읽는다.

### TX1 상태 전이와 실제 쓰기

[`S41/E41`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L384-L414)로 양쪽 기동 번호와 제안 번호를 맞춘다. [`link44_id_t`](shared/link44.h#L17-L51)는 여기에 세션·기준 순번 `base`·설정 태그를 묶는다. [요청 처리](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L537-L646)는 각 단계에서 예상 순번과 직전 STM32 시각을 대조한다.

| UART 입력 또는 조건 | STM32 상태 | 모터 쪽에서 일어나는 일 |
|---|---|---|
| `SEL,TX1` | `A48_SEL` | 세션을 열고 좌우 누계와 통신 오류 수를 기준값으로 저장한다. |
| `ARM,TX1` | `A48_ARM` | 양쪽 출력 0을 유지한다. 이후 엔코더 표본을 `base + 1`에 연결한다. |
| `ZERO,TX1` | `A48_ZERO` | 새 ARM에 속하는 표본을 확인하고 PWM 0에서 방향 핀을 정한다. |
| `START,TX1` | `A48_REST` | 정지 대기를 시작한다. 이때도 양쪽 PWM은 0이다. |
| 유지 요청 | `A48_REST` | 첫 필드에 38자 T·V·W 설정 전체가 들어온다. [`trk_keep()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L18-L36)가 두 축을 한 쌍으로 검사한다. |
| 대기 400 ms 이상, 420 ms 미만 | `A48_RUN` 진입 가능 | [첫 출력 조건](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L312-L338)과 [마지막 검사](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L421-L472)를 통과해야 한다. 최신 유지 요청이 220 ms 미만이고 미완성 수신과 대기 회신이 없어야 한다. |
| 설정 시간·취소·고장 | `dry44.active=false` | [`air48_trip()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L35-L65)이 양쪽을 먼저 끈 뒤 원인과 종료 당시 단계를 보존한다. 로그의 `phase=5`는 종료 직전 RUN을 뜻한다. |

`s_state`는 로봇의 허가 상태, `dry44`는 통신 세션, `air48.phase`는 시험 단계다. 그래서 `ROBOT_ARMED`여도 PWM은 0일 수 있다. 반대로 종료 후 마지막 단계가 RUN으로 남아도 세션은 닫혀 있을 수 있다.

## 4. 센서에서 PI 계산과 모터 출력까지

### 카운트와 속도가 갱신되는 시점

- [`encoder_sample_and_publish()`](stm32_uart_mvp/Core/Src/main.c#L308-L344)는 5 ms 간격을 기준으로 왼쪽 TIM3 16비트, 오른쪽 TIM5 32비트의 카운터를 읽는다. 왼쪽 부호를 뒤집어 전진 방향을 통일한다.
- [`encoder_speed_update()`](stm32_uart_mvp/Core/Src/encoder_speed.c#L117-L161)는 카운터가 한 바퀴 돌아가는 경계를 처리하고 100 ms 이상 모인 구간에서 `CPS = 카운트 변화량 × 1000 / 실제 경과 ms`를 계산한다. CPS는 초당 엔코더 카운트다.
- [`encoder_speed_snapshot()`](stm32_uart_mvp/Core/Src/encoder_speed.c#L163-L186)은 마지막 속도 계산 이후의 변화도 누계에 반영한다. 한 TEL의 최신 누계와 직전 속도 구간은 시간 범위가 다를 수 있다.

### 다음 값을 계산하는 함수와 실제로 쓰는 함수

[`air48_guard()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L149-L203) → [`g179_observe()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L108-L183) → [`trk_update()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L85-L126) 순으로 표본 시각, 누계 차와 CPS의 일치, 출력과 목표를 확인한다. 이 경로에서 PI를 찾을 때는 `speed_controller.c`보다 [`trk_regulate()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L44-L83)를 먼저 읽는다.

| 모드 | 목표의 의미 | 기동 이후 |
|---|---|---|
| `U` | PWM 듀티, 천분율(‰) | 목표를 직접 적용한다. 엔코더는 관찰과 제한 검사에 사용한다. |
| `P` | 속도, CPS | 목표 속도에 해당하는 기본 출력 FF에 비례 보정을 더한다. |
| `I` | 속도, CPS | FF와 비례 보정에 누적 오차 보정을 더한다. 적분 범위를 제한하고 포화를 더 키우는 적분 갱신을 막는다. |

`trk.plan`은 수락한 설정, `trk.integral[2]`는 축별 누적 보정이다. 기동 출력을 거친 뒤 P·PI는 온전한 속도 구간을 기다린다. 그 사이에는 기동값과 유지 상한 중 작은 값을 사용한다. 자동 FF는 300·400·500 CPS 기준점을 사용하고, 500 CPS 이상에서는 마지막 기준값을 유지한다. W 형식은 축별 FF·게인과 적분 한계를 지정할 수 있다.

예를 들어 [우회전 표본](tests/track_183/test_pi_panel.py#L272-L279)에서 목표가 양쪽 500 CPS, 관측값 크기가 490·430 CPS라면 오차는 10·70 CPS다. FF 150‰, Kp 0.1, Ki 0.2, 첫 적분 시간 0.1초에 제한이 걸리지 않으면 왼쪽은 `150 + 1 + 0.2 = 151.2‰`, 오른쪽은 `150 + 7 + 1.4 = 158.4‰`다. 정수 반올림 결과는 151·158‰이고 우회전 방향 부호는 별도로 적용한다.

**계산과 적용 사이에 대기가 있다.** `g179.axis[].next`가 `applied`와 다르면 `g179.pending`에 표시한다. [`air48_start()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L343-L417)는 대기 회신 `dry44.pending`이나 미완성 RX가 있으면 쓰기를 미룬다. 적용할 수 있을 때 [`trk_write()`](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L10-L16) → [`motor_output_set_raw()`](stm32_uart_mvp/Core/Src/motor_output.c#L60-L151)가 방향 핀과 TIM4 CH1·CH2를 쓴다. [핀 정의](stm32_uart_mvp/Core/Inc/main.h#L70-L85)는 좌우 PWM PB6·PB7, DIR PC8·PC9다. 저장된 출력과 타이머 비교 레지스터를 대조해도 실제 핀 파형이나 모터 전류는 별도 계측 대상이다.

### 전송 중인 TEL이 출력 적용에 미칠 수 있는 영향

PC의 9% 전진 모형에서 800 ms 시점의 TEL 한 줄은 LF 포함 258바이트였다. [USART1의 115200 bps, 8N1](stm32_uart_mvp/Core/Src/usart.c#L42-L49)에서 선로 점유 시간은 `258 × 10 ÷ 115200 ≈ 22.4 ms`다. 이 시간 내내 CPU가 송신을 기다리지는 않는다. 다만 TEL 송신 초반에 유지 요청이 완성되면 ECHO가 송신 대기에 남고, 이때 새 PI 출력까지 대기 중이면 쓰기가 미뤄질 수 있다. 적용 기한 20 ms와 비교할 값은 **계산 뒤에 남은 대기 시간**이다. 이 산술만으로 특정 주행의 지연 원인을 확정할 수 없다.

### 서로 다른 제한을 구분하는 법

- **듀티**　[일반 CMD](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L23-L28)의 150·200‰와 [드라이버 상한](shared/motor_limits.h#L4-L9)의 적용 위치가 다르다. 사용자 작업 중인 `motor_output.c` 상단의 20% 주석은 TRK183에 맞지 않는다. TRK183에서 하위 함수의 절대 한계는 900‰(90%)이고 다른 구성은 200‰(20%)다. 초과 시 양쪽을 끄고 오류를 반환한다. [시험별 기동값과 유지 상한](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L128-L138)을 별도로 검사한다. 절대 한계는 권장 듀티나 검증된 운용 범위를 뜻하지 않는다.
- **속도와 이동량**　[V·W의 입력 단위](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L102-L124)는 10 CPS이며 상한은 8,000 CPS다. [관측 제한](shared/air48.h#L46-L59)은 어느 한쪽이라도 속도 절댓값 1,000 CPS 이상 또는 시작점 대비 순변위 절댓값 2,100카운트 이상이면 종료한다. 입력 가능한 최대 숫자를 실물 목표로 사용할 근거는 없다.
- **센서**　[`k1_service_poll()`](stm32_uart_mvp/Core/Src/k1_runtime.inc#L344-L370)이 TIM2로 시작한 ADC1 DMA 블록을 처리한다. [K1 판정](stm32_uart_mvp/Core/Src/k1_voltage.c#L108-L144)은 연속 표본과 변동을 확인하며 [주행 분기](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L441-L460)는 `BOTH_HIGH`와 [추가 범위](shared/air48.h#L156-L160)인 J7·J8 각각 10~16 V, 차이 0.1 V 이하를 요구한다. [`air48_capture()`](stm32_uart_mvp/Core/Src/main.c#L1013-L1046)는 자이로 갱신, DMA 순서와 채널 상태도 본다. 이 조건으로 개별 배터리 셀 보호, 과전류·과열 차단 성능을 판정할 수 없다.

## 5. 언제 출력을 끄고 언제 정지로 기록하는가

| 감시 주체 | 기준 | 조건을 벗어나면 |
|---|---|---|
| [ESP32 제어권](esp32_wifi_link/main/bench/bench_owner.inc#L125-L148) | 마지막 유효 브라우저 입력에서 200 ms | `hold_timeout`으로 권한을 회수하고 정지 절차로 간다. |
| [ESP32 통신](esp32_wifi_link/main/bench/link44.inc#L323-L345) | [응답 150 ms, TEL 250 ms](esp32_wifi_link/main/wifi_control_state.h#L6-L11), 유지 단계 송신 간격 220 ms | 응답 지연·입력 부적합·유지 지연에 따라 세션을 취소한다. |
| [STM32 입력](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L130-L144) | 마지막 유효 TX1에서 300 ms, 활성 상태 검사 간격 20 ms 초과, ADC 나이 300 ms | `lease`, `poll_gap`, `adc_age` 등을 구분해 출력을 차단한다. |
| [STM32 계산 결과](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L85-L94) | 변경할 출력이 20 ms 이상 미적용 | `apply_late`로 종료한다. `poll_gap`과 출발점도 비교 연산도 다르다. |
| [STM32 E-stop](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L754-L783) | PC7 활성 또는 이전 래치 유지 | 양쪽 출력을 끄고 `FAULT`로 둔다. 입력 해제만으로 주행이 재개되지 않는다. |

위 수치는 코드의 판정 기준이다. 예를 들어 UART 양방향이 끊기면 [PC 모형](tests/track_183/test_command_path.py#L45-L91)에서 STM32는 마지막 유효 요청으로부터 300 ms 뒤 출력을 껐고, 회신을 받지 못한 ESP32는 정지 미확인으로 남았다. 메인 루프 자체가 멎은 경우의 물리 차단 시간까지 이 검사로 증명할 수는 없다.

**실측 예시**　[2026-12-29 9% 직진 JSON](../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/TMR_TRK183_1798543102668.json)의 `stmResult`·`proof47`과 [무선 TEL](../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/telemetry.csv#L27-L31)을 같은 STM32 시계로 맞췄다. 브라우저 경과 시각을 섞지 않았다.

| STM32 시각(ms) | 출력 종료 기준 | 기록 | 해석 |
|---:|---:|---|---|
| 81,185 | −2,000 ms | `on` | 첫 출력 |
| 83,185 | 0 ms | `off` · `reason=time` | 설정 시간 만료로 PWM을 껐다. |
| 83,203 | +18 ms | `DISARM` ACK | 예약 번호 `3563341709 + 4095`에 대한 회신이다. |
| 83,234 | +49 ms | PWM 0·0, CPS 280·350 | 직전 속도 구간에 움직임이 포함됐다. |
| 83,334 | +149 ms | PWM 0·0, CPS 170·140 | 누계는 직전과 같은 493·495다. |
| 83,434 / 83,534 | +249 / +349 ms | 두 표본 모두 PWM·CPS 0, 누계 493·495 | [ESP32 정지 검사](esp32_wifi_link/main/bench/link44.inc#L484-L518)의 두 표본이 갖춰졌다. |

`R183`은 STM32가 기록한 종료 원인이다. [`pair41_accept()`](esp32_wifi_link/main/wifi_link_main.c#L2519-L2530)는 ESP32가 시험 중 새 S41을 받으면 `new_offer`를 남긴다. 두 값은 동시에 성립한다. 이후 [취소 문자와 DISARM](esp32_wifi_link/main/bench/bench_trial.inc#L492-L506), 해당 ACK, 유효한 정지 표본 두 개를 [화면의 판정](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L433-L446)까지 추적해야 한다. 349 ms는 두 번째 확인 표본의 상대 시각이다. 실제 궤도가 멎은 순간이나 제동 거리로 환산하지 않는다.

## 6. DV1 연결 전에 확인한 경계

### TX1과 DV1을 섞었을 때

[PC 추적기](tests/track_183/trace_tx1.py)는 양쪽 C 코드를 기존 모의 레지스터·시계에 연결한다. 전진 PWM 90‰씩, 시간 제한 2초, 모의 엔코더 변화 0을 사용했다. 다음 명령은 프로젝트 루트에서 실행하며 실물 연결은 없다.

```bash
python3 -B -m pytest -q -s -p no:cacheprovider 03_Firmware/tests/track_183/trace_tx1.py
```

| 입력 | 관찰한 결과 |
|---|---|
| 대기 중 LF / CRLF 두 경우 | 두 경우 모두 PING에 PONG, [DV1 SET 예시](../05_ROS2_Integration/bench/nav2_first_goal/drive_wire.md#한-쌍이-지나가는-과정)에 `BAD_TYPE`, 양쪽 출력 0 |
| TX1만 사용 | 모의 시각 355 ms의 START, 475 ms의 첫 설정을 거쳐 755 ms에 PWM이 시작됐다. 2,755 ms에 `time`으로 꺼졌다. |
| TX1 진행 중 901 ms에 같은 SET 삽입 | `handle_line()` → `link44_end()` → `air48_trip("cancel")`로 양쪽을 먼저 껐다. 이후 일반 파서가 `BAD_TYPE`을 반환했다. |

이 네 경우는 **DV1 연결 전 TX1 동작**을 보존한 비교 자료다. SET을 처리할 경로가 없어 CRC나 세션까지 검사하지 않았다. PC 시각은 실제 통신 지연 측정값이 아니다.

### 구조를 바꿀 때 지켜야 할 세 가지

1. **줄의 원형을 보존한다.** [STM32](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2674-L2693)와 [ESP32](esp32_wifi_link/main/wifi_link_main.c#L2696-L2717)가 모두 LF 직전 CR을 지운다. DV1의 LF 전용 검사는 이 처리 전에 실제 길이와 LF까지 포함한 바이트로 해야 한다. 일반 명령과 독립 정지 처리는 유지해야 한다.
2. **목표와 통신의 수명을 따로 본다.** [DV1](../05_ROS2_Integration/bench/nav2_first_goal/common_drive.md)은 BEGIN에서 PI 설정을 고정하고 SET에서 부호 있는 좌우 CPS를 1 단위로 갱신한다. [같은 주체·양쪽 기동 번호·세션과 새 목표 순번](shared/drive_session.h#L27-L47)을 확인해도 [원본 목표 200 ms](shared/drive_target_time.h#L25-L43)가 만료되면 새 SET으로 되살리지 않는다. UART 300 ms, 브라우저 유지 200 ms와 별도다. 양쪽 속도 0은 세션 유지, END는 세션 종료다.
3. **접수·적용·출력 차단·정지 확인을 구분한다.** [FEEDBACK](shared/drive_feedback.h#L26-L50)은 접수 순번과 적용 순번을 나눠 기록한다. 기존 [19·20 ms 경계 재생](tests/track_183/test_pi_panel.py#L280-L317)에서 유지 프레임과 PI 갱신이 겹치면 19 ms에는 계속 구동했고 20 ms에는 `apply_late`가 발생했다. 실제 [우회전 370 ms 종료](../assets/logs/sensor_design/2026-12-29_sensor_link_183/pivot_video/README.md)의 원인은 확정되지 않았다. 원인 판별에는 계산 시각, 미완성 수신, 대기 회신, 실제 쓰기 시각을 함께 봐야 한다.

**12/30 초안의 검증 범위**　[기존 PC 재현 절차](../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md#pc-재현)에서 TRK183·무선 판독기 209건과 ROS 2 관련 54건이 통과했다. 목표 337쌍 재생과 CSV 두 개가 보관본과 일치했다. DV1 송신은 두 컴파일 설정에서 각각 1,931줄·189,757바이트 일치, [수신 안내서](tests/common_drive/wire_rx.md)의 코드로는 각각 정상 1,931줄·거부 835건을 확인했다. 수신은 `--guide` 검사다. 보드의 DV1 필드 복원·권한 전환·실시간 지연·실물 Nav2 주행 검증은 남아 있다.
