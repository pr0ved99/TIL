# PC Serial Control

**1/3 마감**　[수리 후 USB·Wi-Fi 대조](../docs/verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)　종료 보고와 센서 표본 25개가 일치했다. 보드 대조 표시 STALE과 TEL 이력 누락은 분리해서 판독한다.

**1/2 · [TRK183 종료 기록](../03_Firmware/tests/common_drive/ros_ground_travel.md)**　[USB 판독기](tools/monitor_c46.py#L55-L76)와 Wi-Fi 재생은 ROS 2 지면의 `src=R` 표기가 있을 때 긴 변위를 읽는다. 표시가 없는 기존 기록의 절댓값 2,100 미만 조건은 유지한다.

**12/31 · [USB·무선·조작창 대조](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[4차 원본](../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)에서 USB와 무선의 2초 종료가 일치했다. PC 소켓은 반납 응답 전에 닫혀 [ROS 2 수신 처리](../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)를 보완했다. [5차](../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)에서 PC의 반납 회신과 두 정지 표본도 대조했다.

**12/30 · [PC 기록 대조](../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[카펫 직진](../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/README.md)에서 저장 JSON·USB·무선의 종료 사유와 시간이 일치했다. [영상 판독기](tools/trk183_video.py)로 시각 오차를 구분한다.

**12/29 · [검증 69](../docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[무선 기록기](tools/monitor_wifi183.md) · [전류와 회전 비교](../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md). TRK183의 새 V 형식은 10 CPS 단위로 수신해 실제 목표로 복원한다. PC 판독기와 검사는 Codex가 맡는다.

**12/28 · [검증 68](../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[C-78 실측 1,400개](../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html)는 [adc_raw.py](tools/adc_raw.py)로 읽는다. C-88 모의 입력 4,200개는 [adc_capture88.py](tools/adc_capture88.py)에서 마지막 확인 줄까지 대조한다.

**12/28 · [C-84 센서 갱신 중단과 복구](docs/07_C46_Sensor_Monitor_ko.md)**　[모의 화면](../assets/logs/pcb_design/2026-12-22_first_board/monitor_c84/simulation.html)에서 40번은 J5만, 80번은 J5·J6 모두 `STALE`이다. 중복·역전 표본으로 실시간 값과 CSV가 갱신되는 문제를 수정했다.

**12/28 · [C-73 온도 채널별 표시와 CSV](docs/07_C46_Sensor_Monitor_ko.md)**　[모의 기록](../assets/logs/pcb_design/2026-12-22_first_board/monitor_c73/simulation.html)에서 순번 200과 220을 비교한다. 온도 한쪽이 환산되지 않아도 다른 쪽 온도와 같은 시점의 전압·전류를 보존한다.

**12/27 · [검증 67](../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　[오른쪽 구동 재생](../assets/logs/pcb_design/2026-12-22_first_board/air_right_c68/monitor.html)과 [왼쪽 JSON](../assets/logs/pcb_design/2026-12-22_first_board/air_left_c69/README.md)의 자료 범위가 다르다. [대조 메시지와 정지 표본 읽기](docs/07_C46_Sensor_Monitor_ko.md)

**12/26 · [C-52](../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/README.md)**　[재생](../assets/logs/pcb_design/2026-12-22_first_board/air_left_c52/monitor.html)에서 두 보드 일치와 STM32 정지 잠금, 재기동 후 차단을 따로 본다. [표시 해석](docs/07_C46_Sensor_Monitor_ko.md)

**12/26 · [C-51 무입력 확인](../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/README.md)**　[재생](../assets/logs/pcb_design/2026-12-22_first_board/motor_supply_c51/monitor.html)에서 J7 전환 때의 카운트 변화와 J8 하강 시 전압차 검토 한 건을 확인한다. HTTP 2,209건의 전압·자이로가 모두 USB와 일치했다.

**12/26 · [C-49c 실측](../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/README.md)**　[시점별 재생](../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49c/monitor.html)에서 전압 전환과 S0 잠금 신호를 확인한다. HTTP에 포함된 전압 2,277건과 자이로 2,276건은 모두 USB와 일치했다. 재기동과 USB 분리 때 잘린 진단 줄 두 곳은 원본에 보존했다.

**12/24 · [C-46 읽기 전용 센서 모니터](docs/07_C46_Sensor_Monitor_ko.md)**　STM32 USB와 ESP32 상태를 한 화면에서 확인하고 기록을 재생한다.

**12/23 수신 경로**　[C-29](../03_Firmware/tests/current_adc_c29/README.md)에서는 ST-LINK의 `CURRENT_ADC` 순번·시각을 K1과 대조한다. [C-31 재생](../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)은 각 채널의 직전 무전류 구간을 이용해 추정 전류를 계산한다. 아래 `ADC_BLOCK`은 앞선 벤치 형식이다.

단일 채널 G1의 `raw=` 형식은 [ADC 수신 기록기](tools/record_adc.py)와 [그래프 도구](tools/plot_adc_recording.py)를 사용한다. PC 수신 시각과 보드 측정 시각을 별도 열에 저장한다. 두 채널 벤치에서는 USART2의 `pa4_raw`·`vrefint_raw`가 포함된 원문을 저장해 오프라인에서 비교했다. 기존 단일 채널 파서는 이 형식을 인식하지 않는다. [PA4·VREFINT 실측](../docs/verification/49_PA4_VREFINT_Bench_2026-11-25_ko.md) [11/24 실측과 재개점](../docs/progress/2026-11-24_progress.md)

기존 7채널 벤치에서는 ST-LINK 가상 시리얼(USART2)에서 `ADC_BLOCK` 원문을 저장한다. 각 `*_x100` 필드는 200표본의 평균 카운트 × 100이다. [7채널 UART 판독](../docs/verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md)

[오프라인 CSV 변환기](tools/export_adc_blocks.py)는 `--vrefint-cal`에 해당 STM32에서 읽은 공장 보정 카운트를 주면 여섯 핀의 전압을 함께 기록한다. RevA.3의 두 2.2 kΩ 감지선이 연결되고 기록 구간 전체에서 U2가 켜진 조건을 알고 있을 때 `--reva3-k1-u2-on`을 추가하면 PA4·PB0로부터 K1 전단·후단의 명목 전압을 각각 계산한다. UART 프레임에는 U2 상태가 없다. [모의 입력과 재현 명령](../docs/progress/2026-12-08_progress.md#k1-전단후단-모의-입력의-csv-검증)

전류 센서를 연결한 채널에는 같은 회차에서 잰 무부하 핀 전압을 `--pc0-zero-v` 또는 `--pc1-zero-v`로 전달한다. 온도 채널은 `--pc2-fixed-ohm` 또는 `--pc3-fixed-ohm`으로 실측 풀업저항을 지정한다. 전류는 유효한 100 ms 블록에서, 온도는 분압기와 ADC의 기준 전원이 같다는 조건에서 완성된 1초 평균으로 계산한다. 범위 밖의 온도는 `outside_rt_table`, 수집 중단은 `block_timeout`으로 구분한다. [실제 로그의 명령과 계산 예제](../docs/progress/2026-12-09_progress.md)

> **현재 용도 대조 · 2026-11-12:** 이 도구/절차는 초기 PC 직결 UART bench 경로다. 현재 로봇의 production 명령 입구는 ESP Wi-Fi이고 STM USART2는 bench logger다. 최신 펌웨어에 초기 runbook을 그대로 적용하지 않는다. [현재 운용 절차](../docs/handoff/CURRENT_MVP_OPERATION_RUNBOOK_ko.md)와 [현재 앱](../03_Firmware/README.md)을 따른다.

This folder contains PC-side UART command, telemetry logging, and dashboard mock tools.

Initial direction:

1. Start with fake `TEL` frame parsing without hardware.
2. Add manual command frame generation.
3. Add real serial-port input after USART2/USART1 bring-up.
4. Keep STM32 as the final safety authority.
5. Add WebSocket/frontend only after raw and parsed logging are stable.
6. Keep AI-assisted diagnosis optional and never as the primary safety authority.

MVP UART rule:

- PC and ESP32 use the same line-based text frames.
- PC-first lab can use ST-LINK Virtual COM Port / USART2 before ESP32 is wired.
- Command acceptance is reported with `ACK`.
- Command rejection or parse failure is reported with `ERR`.
- A separate `NACK` frame is not used in the first MVP.
- Telemetry is reported with `TEL`.

## Current Tooling

| Path | Purpose |
| --- | --- |
| `tools/UartMvpTool.ps1` | Windows PowerShell UART MVP frame builder, sender, monitor, and logger |
| `tools/uart_mvp_tool.sh` | Ubuntu/Linux Bash UART MVP frame builder, sender, monitor, and logger |
| `tools/uart_mvp_tool.py` | Build/send UART MVP frames, monitor STM32 responses, save raw/parsed logs |
| `tools/ServeWebDashboard.ps1` | Windows static server for the Web Serial dashboard |
| `tools/serve_web_dashboard.sh` | Ubuntu/Linux static server for the Web Serial dashboard |
| `web_serial_dashboard/` | Browser-based Web Serial UART MVP dashboard |
| `tests/test_uart_mvp_tool.py` | Unit tests for frame build/parse behavior without hardware |
| `logs/` | Generated UART raw logs and parsed CSV logs |
| `docs/01_PC_UART_MVP_Test_Tool_ko.md` | PC-side usage guide |
| `docs/02_STM32_UART_MVP_Firmware_Guide_ko.md` | STM32 firmware implementation guide for the UART MVP |
| `docs/03_Ubuntu_UART_MVP_Test_Tool_ko.md` | Ubuntu PC-side UART MVP test guide |
| `docs/04_Web_Serial_Dashboard_ko.md` | Browser Web Serial dashboard usage guide |
| `docs/05_UART_MVP_Runbook_ko.md` | End-to-end execution guide for Web dashboard and terminal tools |
| `docs/06_STM32_UART_MVP_Detailed_Implementation_ko.md` | Detailed CubeIDE implementation guide with file-by-file firmware skeleton |
| `requirements.txt` | Python dependency list |

## Validation Evidence

| Artifact | Path | Notes |
| --- | --- | --- |
| Web Serial CSV log | `logs/2026-06-22_uart_mvp_web_serial_validation.csv` | Real STM32 validation log captured through ST-LINK VCP `COM3` at `115200` baud |
| Local demo recording | `../assets/videos/uart_mvp/2026-06-22_uart_mvp_web_serial_demo.mp4` | Local-only video evidence; ignored by git because the current file is larger than typical GitHub limits |

The 2026-06-22 CSV log includes `PING/PONG`, `ARM`, `DISARM`, accepted `CMD`, rejected `CMD` before `ARM` with `NOT_ARMED`, rejected out-of-range command with `OUT_OF_RANGE`, and periodic `TEL` telemetry.

## Quick Start On Windows

```powershell
cd C:\Users\eyh12\workspace\TIL\Projects\Tracked_Mobile_Robot\04_PC_Serial_Control
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\UartMvpTool.ps1 -Mode ListPorts
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\UartMvpTool.ps1 -Mode Interactive -Port COM5
```

Dry-run frame build:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\UartMvpTool.ps1 -Mode Build -Frame CMD -Seq 1 -VxMmps 80 -WMradps 0 -TimeoutMs 300
```

Scripted smoke test:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\UartMvpTool.ps1 -Mode ScriptedTest -Port COM5
```

Web dashboard:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\ServeWebDashboard.ps1
```

Open:

```text
http://localhost:8765/
```

## Quick Start On Ubuntu

```bash
cd ~/workspace/TIL/Projects/Tracked_Mobile_Robot/04_PC_Serial_Control
bash tools/uart_mvp_tool.sh list-ports
bash tools/uart_mvp_tool.sh interactive --port /dev/ttyACM0
```

Dry-run frame build:

```bash
bash tools/uart_mvp_tool.sh build CMD --seq 1 --vx-mmps 80 --w-mradps 0 --timeout-ms 300
```

Scripted smoke test:

```bash
bash tools/uart_mvp_tool.sh scripted-test --port /dev/ttyACM0
```

Web dashboard:

```bash
bash tools/serve_web_dashboard.sh
```

Open:

```text
http://localhost:8765/
```

Related learning notes:

- `../01_System_Architecture/09_STM32_ESP32_UART_Interface_Contract_ko.md`
- `../07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/001_UART_Command_Telemetry_Protocol_ko.md`
- `../07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/002_PC_Telemetry_Dashboard_Mock_ko.md`
- `../07_Embedded_Learning_Notes/04_Interface_Protocol_Practice/003_Optional_WebSocket_AI_Log_Diagnosis_ko.md`

Primary runbook:

- `docs/05_UART_MVP_Runbook_ko.md`
