# SENSOR-LINK-08 · PWM 초기화를 켠 뒤 정지 상태에서 기동

**12/13 · 정지 유지 확인, 자이로는 허브 재연결 후 복구.** STM32만 재시작한 두 회차에서 마지막 기동의 자이로 준비 신호 대기가 만료됐다. 두 보드 전원을 함께 다시 공급한 세 번째 회차에서 각속도가 들어왔다. 기동 오류 원인과 실제 PWM 핀 동작은 미확인이다.

| 회차 | 바꾼 조건 | USB 진단 | 공유기에서 받은 상태 |
| --- | --- | --- | --- |
| [1 · 플래시와 F8](run01/startup.json) | CubeIDE로 STM32만 교체 | 마지막 자체 검사 뒤 진단 686개 모두 `first_int_timeout` | [35.034초](run01/telemetry.json) 동안 585건 전부 자이로 없음. 고유 TEL 352건, PWM 0/0 |
| [2 · B2 한 번](run02/startup.json) | STM32만 리셋 | 144개 모두 같은 오류 | [리셋 전](run02/first_status.json)과 [리셋 후](run02/after_stm.json) ESP32 부팅 번호 유지, STM32 시각 81,906 → 9,806 ms. 두 조회 모두 자이로 없음, PWM 0/0 |
| [3 · USB 허브 재연결](run03/summary.json) | 두 보드와 IMU에 전원 재공급 | 설정 송신 성공, 첫 표본 679 ms, 순번 0 | 35.024초간 상태 585건, 고유 자이로 352쌍 일치, 고유 TEL 352건. PWM 0/0, `drop=0`, `err=1` 유지 |

세 회차 모두 S0 잠금·S1 OFF·S2 미조작, LiPo와 XL4015 #1 보드용 커넥터 두 개 분리 조건이다. 사용자가 궤도 정지를 보고했다. 허브를 분리한 뒤 [IMU 소켓 10번 VCC와 9번 GND 사이](run03/bench_setup.txt)를 DC V로 측정한 값은 **0.1 mV**였다. 재연결은 두 보드를 허브에 꽂아 둔 상태에서 진행했다. PC는 상태와 USB 진단만 수신했다. ARM·주행·스캔 요청은 보내지 않았다.

## 무엇이 달라졌나

- [저장본 검사](saved_pc.json)에서 [07의 펌웨어 27개 파일](../2026-12-13_sensor_link_07/sources.sha256) 중 [main.h 89행](../../../../03_Firmware/stm32_uart_mvp/Core/Inc/main.h#L89)의 주행 차단만 0U로 바뀌었다. PC 모의 88건이 앞선 결과와 일치했다.
- 사용자가 CubeIDE Debug 빌드 오류·경고 0건을 보고했다. [ELF와 호출 순서](build_check.json)에서 양쪽 PWM 시작 전 출력 0 설정, 자이로 송신, USB 진단, 비상정지·명령 만료 처리를 확인했다. 실행 중 핀 파형 측정과 플래시 읽기 대조는 하지 않았다.
- ESP32의 `READY`는 보드 통신 기동 상태다. 자이로 유효성은 별도다. [기동 코드](../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L795)가 500 ms 동안 INT의 LOW를 한 번도 읽지 못하면 설정 송신을 건너뛴다. 이 구간은 [PWM 초기화](../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1067)보다 앞이다. [오류 저장](../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1134) 뒤 [주 루프의 자이로 처리](../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L664)는 자동 재시도하지 않는다. 이 오류 자체가 ARM을 막아 주는 조건도 아니다.
- [1회 USB 원문](run01/usb.log.gz)에는 `IMU_PKT`와 `TX_OK` 뒤 자체 검사, `first_int_timeout`, 두 번째 자체 검사가 순서대로 나타난다. 마지막 자체 검사 이후를 판정했다. 디버거의 개별 리셋 시점과 INT 전압 파형은 모른다. [2회 USB 원문](run02/usb.log.gz)에서도 오류가 재현됐다. 두 파일 모두 첫 줄에 수신 시작 전후 비문자 바이트가 있어 줄 번호는 LF 기준, 끝의 미완성 줄은 집계에서 제외했다.

## 마지막 회차의 판정 범위

| 관측 | 결과 |
| --- | --- |
| [USB](run03/usb.log.gz)와 [Wi-Fi](run03/status.ndjson.gz) | STM32 시각 8,774~43,876 ms에서 352쌍 모두 시각·순번·3축 일치. 표본 간격 99~101 ms. USB 진단 오류 0 |
| [수신기 오프라인 재생](run03/receiver.json) | 자이로·엔코더 각각 기준 1건, 발행 대상 351건, 반복 233건. 실시간 ROS 발행은 하지 않았다 |
| 정지와 오류 | 모든 상태에서 FAULT / ESTOP_ACTIVE, 양쪽 누적 카운트·속도·PWM 0. 첫 조회와 [89.1초 뒤 조회](run03/after_recording.json)에서 `err=1`. 두 조회 사이 연속 기록은 위 35초다 |
| 남은 항목 | 기존 검사에서 `stationary`는 정지와 오류 0을 함께 요구한다. 이 항목과 `no_rx_drop_or_error`는 **실패**로 보존했다. [기존 W4 기록](../../../../docs/verification/33_W4_STM_UART_WebSocket_and_Startup_Status_2026-10-08_ko.md)처럼 `err`는 여러 UART·프로토콜 오류의 누계다. 이번 1건의 원인을 특정할 기동 구간 UART 원문은 없다 |

[마지막 회차 재검사](run03/check_run.py)는 저장한 로그만 사용한다. 다음은 기동 시 자이로 실패와 통신 오류를 구분할 근거를 확보하고 모터 격리 상태를 확인하는 일이다. 실제 WASD 정지, 핀 파형, 주행 중 센서 정합은 남아 있다.
