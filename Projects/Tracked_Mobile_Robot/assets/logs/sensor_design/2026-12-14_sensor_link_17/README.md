# SENSOR-LINK-17 · 조종 기록으로 확인한 무선 주행용 수신기

**12월 14일 · PC 재생 통과.** [12월 13일 조종 원문](../2026-12-13_sensor_link_11/status.ndjson.gz) 1,081건을 그대로 PC의 모의 WebSocket 서버에서 재생했다. ROS 2 Jazzy에서 전후진과 회전 추정, 갱신 중단 처리를 확인했다. 실제 로봇과의 연결, MCU 변경, 구동 명령 전송은 없었다.

[RViz 시작 화면](rviz_start.png) → [회전 뒤 화면](rviz_turn.png)　[21초 재생 결과](rviz_check.json)에서 위치와 TF 631쌍이 일치했다. 격자 한 칸은 25 cm다. 주황색은 추정 경로다. 같은 시각의 LiDAR 데이터가 없어 스캔은 표시하지 않았다.

![바퀴 전진 속도와 자이로 회전 속도를 EKF가 반영하는 과정과 입력 중단 후 출력](motion.png)

## 수신기가 하는 일

1. [수신기](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_motion.py)는 ESP32의 `/ws` 상태를 받는다. 연결 후 응용 메시지를 보내지 않는다. [서버 기록](run01/server.json)에서 수신기가 보낸 데이터 프레임은 0개다.
2. [표본 판별](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_samples.py)에서 두 센서의 첫 값을 기준으로 잡고 반복 수신을 버린다. 전진이 양수인 좌우 누적값 차이와 STM32 표본 간격으로 속도를 구한다. 제어 해제 뒤에도 8개 표본에서 카운트가 바뀌었다. 명령이 0이어도 센서 변화는 계속 반영한다.
3. [실행 설정](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_motion.launch.py)은 바퀴 전진 속도와 자이로 Z축 각속도를 EKF에 넣는다. [설정 원본](../../../../05_ROS2_Integration/src/tmr_sim/config/ekf.yaml)을 유지하고 실행 시 0.5초 이력과 현재 시각 예측을 켠다.
4. EKF 내부 출력은 `/tmr_motion/estimate`다. PC가 두 센서의 갱신을 확인하고 `/odom`과 `odom → base_footprint` TF에 같은 시각과 자세를 전달한다. RViz의 고정 좌표는 `odom`이다. [정지 시험 수신기](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_stationary.py)는 그대로 보존했다.

## 중단 시험에서 발견한 문제

[원본 재생](run01/status.ndjson.gz)이 끝나면 모의 서버가 연결을 열어 둔 채 새 상태를 보내지 않는다. 바퀴 또는 자이로가 마지막으로 갱신된 후 **250 ms**를 넘기면 PC 수신을 종료한다. 각 센서의 새 표본으로만 해당 타이머를 갱신한다. 250 ms는 이 프로젝트에서 사용하던 10 Hz 벤치 기준이다.

| [같은 입력에 대한 비교](verify.py) | [종료만 요청](before/verified.json) | [전달 전 갱신 확인](run01/verified.json) |
| --- | ---: | ---: |
| 마지막 센서 갱신 → 마지막 /odom 헤더 | 436.650 ms | 224.103 ms |
| 바퀴 / 관절 / 자이로 | 각 649개 | 각 649개 |
| /odom과 TF 일치 | 1,956쌍 | 1,948쌍 |
| /odom 평균 | 30.0 Hz | 30.0 Hz |

수정 후 [저장 데이터](run01/bag/metadata.yaml)에서 마지막 /odom이 기록된 시점은 230.272 ms였다. 이후 EKF가 계산한 예측 8개는 외부 위치와 TF에 전달하지 않았다. [종료 로그](run01/launch.log)의 수신기 종료 코드 1은 의도한 입력 중단으로 발생했다. EKF와 모델 발행기까지 종료했다. 이 시간은 PC 위치 출력 기준이며 모터의 정지 시간은 측정하지 않았다.

표본 순번 불연속, 보드 재기동, 자이로 누락, 오래된 시각에도 해당 실행을 끝낸다. 재개 시 새 수신기와 EKF를 띄우고 첫 값을 기준으로 잡는다. 그 사이의 이동량은 알 수 없다. 재생은 바퀴와 자이로가 실제 지상 경로와 맞는지, 러그에서 얼마나 미끄러지는지 검증하지 않는다.

## 전원 없이 재현하기

ROS 2 Jazzy와 Python GI의 Soup 3.0이 설치된 PC에서 이 폴더를 기준으로 실행한다. 사용하지 않는 로컬 도메인을 고른다. [모의 서버](loopback.py)는 PC 내부에서만 열린다. [실행 스크립트](run_local.sh)는 이미 있는 출력 폴더를 덮어쓰지 않는다.

```bash
python3 verify.py run01
python3 verify.py before
out=$(mktemp -d)
ROS_DOMAIN_ID=96 TMR_REPLAY_VIEW=1 bash run_local.sh "$out/replay" --seconds 21
python3 verify.py "$out/replay"
```

전체 입력은 `--seconds 21`을 생략하면 된다. 새 실행의 메시지 수와 시간은 달라질 수 있다. [11·15·16회차 저장 파일 검사](offline.json)와 [주행용 10개·기존 표본 처리 11개·정지용 4개 검사](tests.txt)도 통과했다. 초기 시험에서는 기록기가 토픽을 발견하기 전에 서버가 전송을 시작했다. 현재 모의 서버는 필요한 토픽 구독을 확인한 뒤 재생한다. 로그에서 사용자 홈 경로와 임시 경로는 생략했다.

**다음 실물 확인**　새 수신기에서 ESP32 상태가 실제로 갱신되는지 보고, 별도로 C1 스캔과 같은 시각의 자세를 함께 기록한다. 사용자가 짧게 조종한 구간에서 RViz 차체 방향과 벽의 겹침을 확인한다. 수신기 자체는 C1을 시작하지 않으며 로봇을 정지시키는 기능도 없다.
