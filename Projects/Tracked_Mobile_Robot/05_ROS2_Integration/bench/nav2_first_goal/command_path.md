# Nav2의 주행과 정지 명령은 어디까지 가나

**12/31 · [검증 71](../../../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[ROS 2 조작창](ros2_drive.md)에서 사용자가 직접 요청한 실물 우회전과 정지를 확인했다. 아래는 DV1 통합 전의 Nav2 모의 시험이다. RViz 목표에서 실물로의 연결은 아직 검증하지 않았다.

2026-12-29 · **현재 RViz에서 지정한 목표로 실제 궤도를 구동할 수 없다.** 저장된 ROOM-02 시험의 제어 대상은 Gazebo였다. 같은 명령을 받은 PC 수신기도 모의 PWM까지만 계산했다. 실물에서 확인한 TRK183은 브라우저가 시험을 시작하고 유지한다.

**현행 코드에서 찾기**　[브라우저의 경로 선택](../../../03_Firmware/esp32_wifi_link/main/ui/track_control_page.inc#L358-L368)에서 PI는 DV1, PWM과 P는 TX1을 사용한다. ROS 2 조작창과 브라우저 PI는 [STM32의 같은 제어 함수](../../../03_Firmware/tests/common_drive/drive_pi_walkthrough.md)로 이어진다.

## DV1 통합 전 명령 한 개를 따라가기

| 구간 | 시작과 전달 | 끝나는 곳 |
|---|---|---|
| ROOM-02 89회차 | Nav2 → `/tmr27_sim/controller` → 속도 평활화 → `/tmr30_sim/smoothed` → `OutputGate` → `/tmr27_sim/drive` | [당시 브리지](../../../assets/logs/sensor_design/2026-12-14_sensor_link_28/inputs/bridge.yaml#L1-L5)가 Gazebo의 `/model/tmr/cmd_vel`로 전달 |
| 같은 시험의 PC 수신기 | [발행 시점에 복사](run_live.py#L39-L62) → [로컬 파이프](live_receiver.py#L22-L65) → [단위 변환 및 전송 간격 검사](../../../assets/logs/sensor_design/2026-12-14_sensor_link_31/bridge.py#L91-L128) | 일반 `ARM/CMD` 처리용 PC 모형. 가상 UART와 타이머를 사용했고 계산한 PWM은 Gazebo에 되돌리지 않았다. |
| 당시 TRK183 실물 | [브라우저의 G와 유지 신호](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L331-L353) → `BV,TX1_RUN`과 `TX1_HOLD` → [ESP32 전용 처리](../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L741-L745) → UART → [STM32 선택·준비·영점 확인](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L557-L606) | [STM32가 시험 설정과 갱신을 확인](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L18-L38)하고 PWM 또는 P·PI 출력을 적용한다. |

일반 [tmr_sim 설정](../../src/tmr_sim/config/drive_bridge.yaml#L1-L5)은 `/cmd_vel`을 쓴다. 목적지는 위와 같은 Gazebo 주제다. TRK183의 [GET /api/track183](../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L951)은 기록 조회용이다.

[89회차 첫 이동값](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/arrive/targets.csv#L2)은 전진 35 mm/s, 좌회전 10 mrad/s였다. 간격 233 mm로 계산한 좌우 속도는 33.835·36.165 mm/s다. PC 모형은 모의 준비와 첫 0 명령을 미리 넣고 일반 명령을 실행했다.

현재 [ESP32 일반 명령 진입점](../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L568-L580)은 [시험 전용 분기](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L222-L237)에서 일반 구동을 `PREVIEW_ONLY`로 거부한다. [STM32 일반 UART 진입점](../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2390-L2409)에도 별도 차단이 있다. 보드 대조가 끝난 PC 모형에서 일반 `ARM`과 전진 80 mm/s `CMD`는 각각 `SENSOR_LINK_ONLY`, `DISARM`은 `ACK`였다. 좌우 출력은 계속 0이었다. `MATCH`는 두 보드의 상태 대조 결과다.

## 취소와 유실

**ROOM-02**의 [취소 처리](../../../assets/logs/sensor_design/2026-12-14_sensor_link_30/run.py#L290-L298)는 [출력 경로를 먼저 닫고 0을 발행](../../../assets/logs/sensor_design/2026-12-14_sensor_link_30/output_gate.py#L18-L34)한 뒤 Nav2에 취소를 요청한다. [89회차 첫 취소](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/cancel/motion.json)에서 시뮬레이션 시각으로 2 ms 뒤 최종 명령 0, 40 ms 뒤 가상 차체의 첫 정지 표본이 나왔다. 뒤늦은 이동값 3개는 모두 차단됐다. [두 취소 실행의 차이](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md)는 Nav2 내부 응답 대기에서 발생했다.

PC 수신기는 속도 0 또는 취소에서 해당 목표를 닫고 `DISARM`을 보낸다. 일반 명령 모형의 [네 가지 유실 상황](../../../assets/logs/sensor_design/2026-12-14_sensor_link_31/results/metrics.json)에서 Nav2 입력 만료 150 ms, 송신자 종료 주입 5 ms, PC 송신 중단 200 ms, UART 유실 300 ms를 각각 확인했다. 서로 독립된 상황이다. 실물 ROS 연동에서는 경로 중간의 일시적인 속도 0과 목표 종료를 구분해야 한다.

**TRK183**은 [당시 두 보드 코드를 PC에서 실행](../../../03_Firmware/tests/track_183/test_command_path.py)했다. 양쪽 전진 9%·제한 2초, 5 ms 간격의 모의 시계, 정지된 엔코더 입력이다. 표의 시각은 이 모형의 기준이며 실제 통신 지연이나 기계적 정지 시간이 아니다.

| 주입 조건 | STM32의 출력 0 | ESP32의 사유와 정지 확인 |
|---|---|---|
| 1,900 ms에 G 해제에 해당하는 RELEASE | 1,905 ms · `cancel` | `released` · 확인 |
| 마지막 HOLD 800 ms 이후 갱신 중단 | 1,005 ms · `cancel` | `hold_timeout` · 확인 |
| 900 ms부터 ECHO만 유실 | 1,105 ms · `cancel` | `ack_timeout` · 확인 |
| RELEASE 후 정지 ACK만 유실 | 1,905 ms · `cancel` | `released` · 미확인 |
| 900 ms부터 UART 양방향 유실, DISARM도 전달 실패 | 마지막 요청 835 ms에서 300 ms 뒤인 1,135 ms · `lease` | `link_inputs` · 미확인 |

- ESP32는 [HOLD 만료 200 ms](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L184-L195)와 [일반 회신 만료 150 ms](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L335-L344)를 구분한다. 두 기준은 [시간 상수](../../../03_Firmware/esp32_wifi_link/main/wifi_control_state.h#L7-L9)를 따른다.
- STM32는 마지막 유효 요청 시각으로부터 [300 ms](../../../03_Firmware/shared/link44.h#L17)가 지나면 [유효기간 만료](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L130-L144)로 직접 [양쪽 PWM을 끈다](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L35-L51). 이때 통신이 끊긴 ESP32는 정지를 확정할 수 없다.
- ESP32는 [DISARM을 보낸 시점부터 1초 이내](../../../03_Firmware/esp32_wifi_link/main/bench/bench_trial.inc#L420-L433)에 회신과 첫 유효 정지 표본을 받아야 한다. 첫 표본을 확보하면 두 번째 표본에만 100 ms를 더 허용한다. [100 ms 간격의 두 표본에서 누계까지 같아야 한다](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L487-L517). [실제 카펫 직진](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/README.md#L23-L31)은 설정 시간 2초에 출력이 끝났고 +18 ms에 회신, +249·349 ms에 좌우 0 CPS를 보고했다. 실물 취소와 통신 유실은 이번에 시험하지 않았다.

## 12/29 당시 재사용 계획

[112회차의 좌우 목표](../../../assets/logs/sensor_design/2026-12-20_sensor_link_112/commands.csv)는 이미 좌우 비율을 보존하며 최대 500 CPS로 제한했다. 이 후보 172쌍을 10 CPS 단위로 반올림해 [현행 변경 조건](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L150-L161)에 각각 대입했다. 인접 171쌍 중 값이 실제로 바뀐 70쌍에서 **14쌍이 거부**됐다. 첫 변경부터 좌우 390·420 → 490·500 CPS로 오른쪽이 80 CPS 증가한다. 현재 P·PI는 축마다 변경 폭 0·10·50·100 CPS만 허용한다. 모든 비교에서 직전 계획을 독립적으로 주었다. 연속 실행 중 발생한 고장 횟수로 해석할 수 없다.

다음은 기존 [좌우 속도 변환](forward_pair.py)과 PI 계산을 재사용해 **ROS 2 전용 속도 입력과 정지 규칙을 PC에서 연결**하는 일이다. 수동 시험과 소유권을 분리하고 목표별 순번·시각을 검사한다. 속도 0은 즉시 양쪽 출력을 0으로 맞추고, 취소·입력 만료·연결 상실 뒤에는 이전 목표의 명령으로 재출발하지 않아야 한다. 정지 근거가 끊기면 미확인으로 남긴다. 실물 전송과 보드 설정 변경은 진행하지 않았다.

## 재현 범위

- PC 검사 수정 `1599c55d` · [일반 명령 재생과 중단 검사](README.md#pc-재현). 7개 경로, 4개 장애, 12개 명령 조합의 CSV 19개가 보관본과 일치했다. 로컬 파이프 7개 상황과 단위 검사 47건도 통과했다. Git 기준판 `7ccb5ba8`의 `motor_output.c`와 `wifi_link_main.c`는 [당시 입력 해시](../../../assets/logs/sensor_design/2026-12-14_sensor_link_31/inputs.sha256)와 다르다. 일치한 범위는 검사한 출력이다.
- [TRK183 명령·정지·목표 변경 검사](../../../03_Firmware/tests/track_183/test_command_path.py) `bf925dae` · 현재 작업 트리에서 `TMR_TRACK183_ENABLED=1`로 PC용 모형을 실행했다. TRK183 전체 157건 통과. 보드용 빌드·설치·실험은 없었다.
- [89회차](../../../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md) 저장본의 복사본에서 도착 1건·취소 2건을 다시 계산했다. `summary.json`은 원본과 일치했다. ROS 노드나 Gazebo를 새로 띄우지 않았다.

프로젝트 루트에서 실행한다. 재분석기는 대상 폴더에 CSV와 요약을 쓰므로 복사본을 사용한다.

```bash
source /opt/ros/jazzy/setup.bash
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183
saved=assets/logs/sensor_design/2026-12-17_sensor_link_89
out=$(mktemp -d)
cp -r "$saved" "$out/room02"
python3 -B 05_ROS2_Integration/bench/nav2_first_goal/analyze_live.py "$out/room02"
cmp "$saved/summary.json" "$out/room02/summary.json"
```
