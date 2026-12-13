# SENSOR-LINK-11 · 공중 WASD 입력과 키 해제 확인

**12/13 저녁 · 전원 종료.** S0 잠금·S1 OFF·배터리 분리·두 보드 소등과 궤도 정지를 사용자가 확인했다. **다음 구동 전 S0 입력 확인이 먼저다.** W+D를 누른 채 제어가 해제되는 현상도 남아 있다.

## S0 잠금과 소프트웨어 정지 구분

- [기동 직후](on_entry.json)와 [연속 조회](on.json)에서 새 ESP32 부팅 번호 1936171345, STA·READY, STM32 FAULT / ESTOP_LATCHED, 좌우 PWM·CPS 0이었다. 이후 STM32 시각이 다시 시작했다. 당시 리셋 방법과 S2 조작 시각은 미확인이다.
- 사용자는 궤도 정지와 S0 잠금을 보고했다. [20시 24분 02초](end_query.json) · [07초](after_socket.json) · [45초](latest.json) · [20시 25분 14초](final_query.json) PC 조회에서는 모두 DISARMED / DISARM, PWM·CPS 0, 좌우 누적 4320/15491이었다. PC 시각은 한국 표준시다. 전원 종료 보고 이후 상태 조회는 시간 초과였다.
- S0를 누른 시각과 PC 수신 시각은 동기화되지 않았다. 이 기록으로 S0 잠금 중 PC7 값, K1 접점, 모터 전력 차단이나 감지 고장을 확정할 수 없다. [STM32 입력 처리](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L537)는 [제어 해제 후에도 입력을 확인](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1292)한다. [PC에서만](pc/stop_after_disarm.json) DISARMED 후 가상 입력을 활성화했을 때 FAULT / ESTOP_ACTIVE, 해제 후 ESTOP_LATCHED를 확인했다.
- 재개 시 먼저 전원을 분리한 상태에서 실제 JP5와 두 보드 전원 경로를 확인한다. S0 잠금·S2 미조작·ARM 및 방향 입력 없이 기존 감지 전원과 새 STM 상태를 대조한다. 불일치가 지속되면 전원을 내리고 감지 회로를 점검한다. 이번에는 S0 작동 중의 기계적 정지 시험을 하지 않았다.

## 실물 무선 조종

사용자가 공중 고정·궤도 간격·스위치 접근을 확인하고 배터리 운용과 직접 조종을 진행했다. PC에서 두 보드 USB 장치는 보이지 않았다. 배터리 전환 전 보고는 JP5 U5V와 #1 보드용 2핀 두 개 분리였다. 전환 뒤 JP5·JP1·JP6, 2핀별 결선, 셀 알람과 실측 전압은 별도 보고가 없다. ESP32의 HTTP 화면은 [직전 저장본](../2026-12-13_sensor_link_10/locked.json)과 같은 45,714바이트와 SHA-256이었다. PC는 [독립 WebSocket 수신기](../2026-12-13_sensor_link_10/observe.mjs)로 상태만 읽었다.

| 항목 | [원문](status.ndjson.gz)과 [분석 결과](result.json) |
| --- | --- |
| 수신 구간 | 20시 22분 58초~20시 24분 02초. 64.806초간 1,081건, 고유 TEL 356~1005까지 650개. 빠진 번호 0개, err·drop 0. 첫 프레임부터 이미 전진 중 |
| 전진 / 후진 | 좌우 PWM 보고값 각각 144/150, −140/−150 ‰ |
| 왼쪽 / 오른쪽 제자리 회전 | −200/200, 200/−200 ‰ |
| 전진 중 우회전 | 150/50 ‰. 첫 조합 보고부터 DISARMED까지 1.1초, 1.1초, 1.2초 |
| 정지 | DISARM 4회 뒤 각각 0.3초, 0.3초, 0.3초, 0.2초 후 양쪽 CPS가 계속 0이고 누적값이 고정됐다. 마지막 정지 유지 구간 23.6초 |

실제 키를 누르거나 놓은 시각은 수집하지 않았다. 위 시간은 STM32의 약 100 ms 간격 상태 보고 사이의 차이다. 키 해제 지연·핀 파형·차체 정지 시간·지상 거리는 측정하지 않았다. 중간에 출력 0이 보고돼도 다음 명령 전까지 엔코더가 완전히 멈추지 않은 구간이 있다. [수신 종료 로그](changes.log)에는 정지 후 독립 수신 소켓 오류가 남았다. 그 뒤에도 HTTP 상태 조회는 계속 갱신됐다. 조종 소켓의 종료 원인은 알 수 없다.

## W+D 자동 해제 재현

사용자는 두 키를 계속 누른 채 제어가 풀렸다고 보고했다. [브라우저 코드](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L519)는 누른 키마다 마지막 입력 시각을 저장한다. 한 키라도 1,200 ms 동안 갱신되지 않으면 정지와 제어 해제를 요청한다. [기존 설계 이유](../../../../03_Firmware/tests/wifi_wasd_ko.md)는 한 키의 해제 이벤트가 유실됐을 때 다른 키가 이전 명령을 계속 살리지 못하게 하는 것이다.

| PC의 Chrome과 모의 보드 | 두 키를 놓기 전 | 키 해제 후 |
| --- | --- | --- |
| [D만 반복](pc/onlyD.browser) · [명령](pc/onlyD.trace) | DISARMED, 0/0 | 0/0 유지 |
| [W와 D가 번갈아 반복](pc/both.browser) · [명령](pc/both.trace) | ARMED, 150/50 | ARMED, 0/0 |

[모의 입력](pc/keys.mjs)은 127.0.0.1에만 연결된 별도 Chrome에서 생성했다. 현상과 일치하는 조건을 찾았다. 실물 조종 탭의 이벤트 순서는 확인하지 못했다. 제한 시간과 펌웨어는 변경하지 않았다.

## 저장 로그로 이어가기

- [ROS 2 입력 재생](replay/summary.json)에서 엔코더와 자이로 각각 기준값 1건, 중복 431건 제외 후 649건씩 사용했다. [MCAP](replay/input/input_0.mcap)을 [다시 읽어](replay/readback.json) /wheel/odom, /joint_states, /imu/data 각각 649건과 시각 순서를 확인했다. 공중 회전이므로 계산한 바퀴 이동량을 실내 이동량으로 쓰지 않는다. 라이브 EKF와 지도 작성은 이번 회차에 포함되지 않았다.
- 이 폴더에서 `python3 check_run.py`로 [저장본 판정](result.json)을 재생한다. `bash pc/reproduce.sh`는 Chrome·Node·Python websockets 15.0.1·cc로 PC에서만 두 입력 조건과 모의 S0를 재현한다.

## 공중 시험 전 상태와 생략한 격리 시험

[직전 시험](../2026-12-13_sensor_link_10/README.md)에서 비상정지 중 입력 차단을 확인했다. 사용자는 B+ 연결과 공중 지지를 보고하고 격리 시험을 생략하도록 지정했다. 모터선 4개와 제어 5핀을 분리하지 않는다. 이번 목표는 공중에서 키를 놓았을 때 STM32의 출력·엔코더와 실제 궤도의 정지를 확인하는 것이다.

| 순서 | 근거 | 관측 |
| --- | --- | --- |
| 1 | [Wi-Fi 상태](preflight.json) | FAULT / ESTOP_ACTIVE, PWM 0/0, err 1, drop 0, STM32 자이로 수신 |
| 2 | 사용자·PC | LiPo 분리·S0 잠금·S1 OFF·S2 미조작 조건에서 허브 분리, 보드 소등·궤도 정지. PC에서 두 ACM 장치 사라짐 |
| 3 | 사용자 측정 | MDD10A B+ 빨강, B− 검정, DC V로 **5.5 mV**. B+ 연결 상태의 표시값 |

[전원 계통](../../../../01_System_Architecture/12_Power_Distribution_and_Safety_Architecture_ko.md)에서 S1 뒤의 AUX 전원은 K1 앞에서 갈라진다. [K1 동작과 한계](../../../../01_System_Architecture/25_Physical_EStop_RevB_Circuit_Architecture_ko.md)에 따라 K1이 정상일 때 S2를 누르기 전까지 모터 전원이 다시 들어오지 않는다. B+ 물리적 분리 제안은 철회했다. 모터가 분리된 상태의 출력 시험은 생략했다. MDD10A 단자 구분은 [Cytron MDD10A User’s Manual V2.0 인쇄·PDF 8쪽, §5의 6번 Input 및 11번 Terminal Block](https://cdn.robotshop.com/media/c/cyt/rb-cyt-153/pdf/rb-cyt-153_-_mdd10a_users_manual_v2.0_-_2017-06.pdf#page=8)을 참고했다.
