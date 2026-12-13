# SENSOR-LINK-05 · 공유기로 들어온 실제 센서와 EKF

**무구동 정지 시험.** 12/13 오후 사용자가 허브를 연결하고 두 보드 켜짐과 궤도 정지를 확인했다. S0 잠금, S2 미조작, 두 보드는 USB 전원, XL4015 #1 보드용 두 커넥터 분리 조건이다. 1·2회는 S1 OFF, LiPo 분리 상태다. 이전 [03의 펌웨어 관련 파일 11개](../2026-12-13_sensor_link_03/build_final.json)와 SHA-256이 일치했다. 새 빌드·플래시나 보드 플래시 읽기 검증은 하지 않았다.

```text
STM32 엔코더 ─┐                  ┌─ /wheel/odom ─ 전진 속도 ─┐
              ├─ ESP32 → 공유기 ─┤                         ├─ EKF → /odom + TF
BNO085 자이로 ─┘                  └─ /imu/data ── Z 각속도 ──┘
```

## 3회 · C1까지 동시에 수신

**정지 상태에서 무선 센서 3종과 EKF 연결 통과.** 사용자는 배터리 연결 후 S1 ON, JLIDAR 1번 빨강과 4번 검정 사이 4.99 V를 보고했다. 요청한 계측 모드는 DC V다. 사용자가 시험 중 궤도 정지와 종료 후 S1 OFF, LiDAR 정지, LiPo 분리, USB 허브 유지를 확인했다. PC는 상태 조회와 WebSocket 수신, C1 스캔 조회만 수행했다.

![센서 10 Hz와 EKF 30 Hz, 정면 반사점](run03/timing.png)

| [동시 수신](run03/verified.json) | ROS 메시지 | 평균 Hz | 최대 헤더 간격 |
| --- | ---: | ---: | ---: |
| 바퀴 | 351 | 10.028 | 105.000 ms |
| 자이로 | 350 | 10.010 | 101.000 ms |
| C1 | 290 | 10.068 | 134.593 ms |
| EKF와 TF | 1,063쌍 | 30.000 | 34.996 ms |

[35.010초 상태 기록](run03/status.ndjson.gz) 중 C1의 첫 발행에서 마지막까지 28.705초다. [스캔 1~290번](run03/scan.log)의 순번 누락은 없었고 각각 720칸이었다. 290개 모두 PC 수신 시각 앞뒤에 EKF 출력이 있고 두 출력 간 최대 간격은 33.645 ms였다. 정적 TF는 `base_footprint → base_link → laser_frame → c1_live_laser`로 연결됐다. EKF가 사용하는 센서는 바퀴와 자이로다. C1은 이후 SLAM에 사용할 독립 관측이다.

[정면 ±5°](run03/front.json)의 스캔별 최단거리 중앙값은 3.4635 m다. 0.5 m 안쪽에 반사점이 있는 스캔 28개는 순번 1~83 구간에 있었다. 표적 배치를 통제하지 않아 원인은 미확인이다. PC 수신 시각을 붙인 C1과 추정 시각을 붙인 바퀴·자이로를 함께 기록한 범위다. 이동 중 획득 시각 일치, 거리 정확도, 방 전체 지도는 추가 검증이 필요하다.

## 전원 전환을 건너서 카운트를 빼면 생기는 문제

| 상태 | 왼쪽 / 오른쪽 누적 카운트 |
| --- | --- |
| [USB 전원만 연결](first_status.json) | 0 / 0 |
| [S1 ON 후 스캔 직전](pre_scan.json) 및 3회 기록 내내 | −1 / −1 |
| [S1 OFF 후](after_off.json)와 [LiPo 분리 후](after_battery_removed.json) | 0 / 0 |

같은 ESP 부팅에서 모두 `encoder_valid=true`, `battery_available=false`였다. 전환 순간의 파형이나 연속 상태는 기록하지 않았다. 이 데이터로 전환과 실제 미세 이동을 자동 구별할 수 없다. 전원 구성을 바꿀 때 수신을 끝내고 다음 회차 첫 값을 새 기준으로 삼는다. [PC 검사 4종](guards.txt)에서 회차마다 초기 이동량이 0이었고 정지 회차 도중 카운트가 변하는 모의 입력은 중단했다. 실제 주행에서는 한 카운트도 유효할 수 있어 일괄 무시하지 않는다.

## 입력은 약 10 Hz인데 위치는 왜 30 Hz일까?

| 조건 | 바퀴 / 자이로 | EKF 출력 | 최대 시각 간격 | 주기 오류 |
| --- | ---: | ---: | ---: | ---: |
| [1회 · 기존 설정](run01/verified.json) | 351 / 350 | 553쌍 · 15.669 Hz | 317.789 ms | 1 |
| [2회 · 현재까지 예측과 이력](run02/verified.json) | 351 / 351 | 1,055쌍 · 30.000 Hz | 34.593 ms | 0 |

- 두 회차 모두 35초간 WebSocket 상태 585행을 받았다. ROS 입력 세 토픽의 전체 내용은 수신 원문으로 재계산한 결과와 일치했다. 각 출력에서 `/odom`과 `odom → base_footprint` TF의 시각·XY·회전이 같았고 최대 평면 변위는 0 m였다. 첫 회 EKF 메시지가 bag에 도착한 간격은 최대 417.472 ms였다. [오류 원문](run01/nodes.log)만으로 원인을 특정할 수 없다.
- [같은 701개 입력 비교](compare_ekf.json)에서 기존 설정은 16.088 Hz, 현재 시각까지 예측하면 30 Hz, 예측과 이력을 함께 사용해도 30 Hz였다. 두 옵션을 쓴 [무선 벤치 설정](run02/settings.json)은 직전 0.5초의 상태를 보관해 늦은 관측을 다시 반영할 수 있게 했다. 기본 시뮬레이션 YAML은 유지했다. 이력의 정확도 개선 효과는 별도 측정이 필요하다.
- 매초 약 10개씩 들어오는 바퀴·자이로 관측 사이에도 EKF가 상태를 예측한다. **30 Hz만 보고 센서가 살아 있다고 판단할 수 없다.** [04의 공백 실험](../2026-12-13_sensor_link_04/README.md)에서 이 차이를 볼 수 있다.
- [첫 상태](first_status.json)부터 `err=1`, `drop=0`이었다. 세 회차에서 두 값이 변하지 않았고 `FAULT / ESTOP_ACTIVE`, PWM 및 명령 0, 누적 카운트 고정 상태를 확인했다. STM32의 여러 오류 경로가 같은 카운터를 사용하므로 1건의 원인은 미확인이다.

## 시각을 읽는 법

[수신기](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_stationary.py)는 짧은 정지 실험에서 PC와 ESP 가동 시간의 차이, ESP 수신 시각과 STM32 표본 시각 차이의 최솟값을 각각 추적한다. 바퀴와 자이로는 공통 기준으로 ROS 시각을 추정하고 바퀴 속도에는 STM32 표본 간격을 사용한다. PC 시계가 튀거나 표본이 역행하면 중단한다. 이 방식에는 경로의 최소 지연이 남고 장시간의 시계 오차를 보정하지 못할 수 있다.

## 수신 증거와 재검사

| 구간 | WebSocket | ROS 2 | 발행 판단 |
| --- | --- | --- | --- |
| 최초 | [원문](run01/status.ndjson.gz) | [bag](run01/bag/bag_0.mcap) | [입력별 수](run01/bridge.json) |
| 이력 적용 | [원문](run02/status.ndjson.gz) | [bag](run02/bag/bag_0.mcap) | [입력별 수](run02/bridge.json) |
| C1 동시 | [원문](run03/status.ndjson.gz) | [bag](run03/bag/bag_0.mcap) | [입력별 수](run03/bridge.json) |

**다음 단계**　전원 전환 때 기준을 다시 잡는 원칙을 유지한다. 현재 [main.h 88행](../../../../03_Firmware/stm32_uart_mvp/Core/Inc/main.h#L88)의 한 설정이 [PING·DISARM만 허용하는 검사](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L945-L950), [자이로 처리](../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L1117-L1119), [자이로 송신](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L372-L380)을 함께 제어한다. 명령 차단은 유지하면서 자이로 처리와 송신 조건을 분리할 계획이다. WASD 실물 정지 검증 전까지 구동 시험은 보류한다. 센서 동시 수신만으로 주행과 지도 정확도를 판정하지 않는다.

프로젝트 루트에서 아래 명령은 보드에 접속하지 않는다. 비교 시험은 비어 있는 로컬 도메인에서 35초 전후가 걸리며 실행마다 스케줄링이 달라진다.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=92 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
d=assets/logs/sensor_design/2026-12-13_sensor_link_05
python3 "$d/verify_run.py" "$d/run01"
python3 "$d/verify_run.py" "$d/run02"
python3 "$d/verify_run.py" "$d/run03"
python3 "$d/test_stationary.py" -v
python3 "$d/compare_ekf.py"
```
