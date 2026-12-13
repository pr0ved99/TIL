# SENSOR-LINK-16 · 배터리 단독에서 무선 센서와 RViz

**2026-12-13 밤, 공중 고정·무구동 1회 통과.** [05](../2026-12-13_sensor_link_05/README.md) 때는 제어 보드 두 개가 USB 전원이었다. 이번에는 두 보드와 C1을 배터리에서 함께 기동했다. [15](../2026-12-13_sensor_link_15/README.md)에서 자이로 없이도 READY가 떠서, 스캔 전에 각속도 표본의 갱신을 확인했다.

![121번 스캔의 정면 거리와 차체. 표시를 수정한 뒤 저장 기록으로 재생](run01/replay_121.png)

파란 차체의 전진 방향이 화면 위쪽, 왼쪽이 +Y다. 격자는 한 칸 25 cm다. 청록색 점은 C1의 반사점이고 흰 글자는 정면 ±5°에서 가장 가까운 유효 거리와 스캔 번호다. 차체 주변의 지지대 반사도 포함한 원본 스캔이다.

## 무선 수신 결과

| [기록](run01/bag/metadata.yaml) | 개수 | 헤더 기준 평균 | 최대 헤더 간격 |
| --- | ---: | ---: | ---: |
| 바퀴 /wheel/odom | 351 | 10.021 Hz | 105.000 ms |
| BNO085 /imu/data | 351 | 10.006 Hz | 101.000 ms |
| C1 /c1_live/scan | 290 | 10.046 Hz | 146.447 ms |
| EKF /odom과 대응 TF | 1,060쌍 | 30.000 Hz | 33.459 ms |

- [상태 원문](run01/status.ndjson.gz) 35.050초, 585행 모두 ESTOP_ACTIVE. 양쪽 카운트·속도·PWM과 주행 요청, err·drop은 0이었다. [수신기 판단](run01/bridge.json)에서 각 스트림은 첫 기준 1개, 발행 351개, 반복 수신 233개였다.
- [원문과 ROS 메시지 비교](run01/verified.json)에서 바퀴·관절·자이로 입력이 일치했다. EKF는 바퀴 전진 속도와 자이로 Z 각속도를 사용한다. 위치와 방향, 시각이 대응 TF와 일치했다. 최대 평면 변위는 0 m, 시작 대비 마지막 추정 방향 변화는 +0.3018°였다. 정지 한 회차로 장기 드리프트를 예측할 수 없다.
- [스캔 1~290번](run01/scan.log)은 28.768초 동안 번호 누락 없이 각각 720칸이었다. [시각 대조](run01/scan_check.json)에서 모든 스캔 앞뒤로 EKF 출력이 있었다. 가장 가까운 출력까지 중앙값 8.120 ms, 최대 16.677 ms였다. C1 헤더는 PC 수신 시각이다. 센서 실제 측정 시점의 동기 오차나 무선 지연은 이 수치로 알 수 없다.
- [실시간 화면 1](run01/rviz16_a.png)과 [화면 2](run01/rviz16_b.png)에서 정면 거리가 0.16 m와 3.52 m로 표시됐다. 띄어쓰기가 넓게 렌더링돼 번호가 잘렸다. [PC 표시 함수](../../../../05_ROS2_Integration/bench/rplidar_c1/live_esp_frame.py)에서 문구와 위치만 조정했다. [실시간 142번 마커](run01/live_marker_142.yaml)는 스캔 시각과 원본 거리 3.52 m가 일치했다. 수정 후 표시는 저장 데이터 재생으로 확인했다.

## 운용 조건과 다음 단계

[USB 상태](usb_before.json) 확인 뒤 사용자가 허브를 빼고 두 보드 소등을 확인했다. JP5 E5V, JP1 개방, JP6 장착, XL4015 #1 보드용 2핀 두 개 연결, LiPo와 BX100 연결, 경고 없음. S0 잠금·S2 미조작 상태에서 S1을 켰다. 멀티미터 DC V로 JLIDAR 1번 빨강과 4번 검정 사이를 요청했고 사용자 보고값은 4.99 V였다. [첫 배터리 조회](first_battery_status.json)에서 자이로가 이미 있었고 [연속 조회](battery.json)와 [스캔 직전](pre_scan.json) 모두 새 표본을 확인했다. 반복 기동 신뢰성은 미확인이다.

[기존 수신기](../2026-12-13_sensor_link_05/run_stationary.py)에 `--history --c1`을 사용했다. PC는 상태·스캔을 요청하고 WebSocket을 수신했다. 구동 명령을 보내지 않았다. 사용자가 시험 내내 궤도 정지, S1 OFF 후 두 보드 소등과 LiDAR 정지, LiPo·셀 알람과 허브 분리를 확인했다. **JP5 E5V와 두 보드용 2핀은 연결 상태로 유지했다. USB 전원을 추가하지 않는다.**

다음은 PC에서 주행 중 카운트 변화를 받는 경로를 별도로 검증하는 일이다. [정지 수신기](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_stationary.py)는 카운트가 바뀌면 중단한다. 이동 중 자세, 회전할 때 벽의 정합, 방 전체 지도는 아직 검증하지 않았다.

## 전원 없이 다시 보기

ROS 2 Jazzy 환경에서 이 폴더를 기준으로 실행한다. 94번은 비어 있는 로컬 도메인으로 선택했다. [RViz 설정](../../../../05_ROS2_Integration/bench/rplidar_c1/C1_wifi_ekf.rviz)의 고정 좌표는 odom이다. [재생기](replay_view.py)는 기록한 TF·EKF·스캔과 차체 모델을 보여 준다. 거리 글씨는 저장한 스캔과 순번으로 다시 계산한다.

```bash
python3 ../2026-12-13_sensor_link_05/verify_run.py run01
python3 check_scan.py run01 121 142
ROS_DOMAIN_ID=94 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST python3 replay_view.py
```
