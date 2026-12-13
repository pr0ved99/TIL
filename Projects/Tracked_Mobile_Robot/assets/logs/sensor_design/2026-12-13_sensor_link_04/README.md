# SENSOR-LINK-04 · 무선 표본을 ROS 2에서 재생하기

**정지 로그 재생 통과.** [03 원문](../2026-12-13_sensor_link_03/README.md)의 35초 구간을 썼다. 실시간 수신, C1과의 동기, 이동 중 위치 정확도는 다음 시험에 남아 있다.

## 585행이 왜 346개가 됐을까?

| [수신 판단](audit.csv) | 엔코더 | 자이로 | 어떻게 썼나 |
| --- | ---: | ---: | --- |
| 반복 표시 | 233 | 233 | 같은 시각·순번·값은 다시 쓰지 않음 |
| 늦게 도착 | 2 | 2 | 원문과 센서 시각만 보관 |
| 밀린 데이터 수신 중 | 2 | 2 | 간격이 돌아오기까지 대기 |
| 최초·재개 기준 | 2 | 2 | 기준을 새로 잡아서 공백 전후 누적 카운트를 빼지 않음 |
| **발행** | **346** | **346** | 바퀴는 전진 속도, 자이로는 Z축 각속도가 EKF에 들어감 |

### 404.643 ms 공백 앞뒤의 자이로

```text
순번        138      139      140      141      142      143      144
STM32 ms  177730   177830   177930   178030   178130   178230   178330
PC 판단     발행      지연     지연     대기      대기     기준      발행
ROS 시각    └───────────────────── 600 ms ─────────────────────┘
```

139와 140이 PC에 도착한 간격은 0.143 ms다. 두 표본의 STM32 시각은 100 ms 차이다. [원문](../2026-12-13_sensor_link_03/status.ndjson.gz) 366~372행의 상태 7개가 0.883 ms에 몰렸다. 발행 보류 동안 실제로 움직였다면 그 구간의 거리와 회전은 복원되지 않는다.

**잠정 기준**　PC 경과 시간에서 ESP 가동 시간을 뺀 값이 지금까지의 최솟값보다 얼마나 큰지 구한다. 이 초과분에 ESP 보관 시간과 해당할 때 엔코더의 TEL 대비 시차를 더해 250 ms를 넘으면 보류한다. 250 ms를 넘는 수신 공백 뒤에는 ESP 간격이 0~250 ms 사이(0 제외)이고 PC 간격이 그 절반 이상인 상태에서 기준을 다시 잡는다. 최초 연결 이전의 지연이나 절대 전송 시간은 알 수 없다.

## 검증 결과

- [검사 11개](checks.txt) 중 원문 검사에서 USB 자이로와 Wi-Fi 고유 표본 352개가 순번·시각·세 축 모두 일치했다. USB 기동 직후 같은 55 ms에 묶인 18개는 개별 시각을 추측하지 않았다. 두 보드의 별도 재기동과 32비트 순환, 통신 중단 시 카운트 변화는 모의 입력으로 확인했다. 재기동이 섞인 파일은 분할을 요구한다.
- 첫 재생은 바퀴 데이터 345/346개를 받았다. 구독 연결을 확인한 뒤 재생하고 끝에서 수신 확인을 기다리도록 바꿨다. [재검사 1](ekf_run01.json)과 [재검사 2](ekf_run02.json)에서 세 토픽 각각 346개가 [MCAP](input/input_0.mcap)의 시각·값과 전부 일치했다. 첫 누락의 원인은 특정하지 않았다.
- EKF의 `/odom`과 `odom → base_footprint` TF 시각이 각각 899쌍, 862쌍 일치했다. 정지 중 최대 평면 변위는 두 번 모두 0 m였다. 600 ms의 자이로 공백에도 각각 11회 추정이 이어졌다. EKF 출력 횟수는 실행마다 달라진다. 새 관측 여부는 두 입력에서 따로 확인한다.

## PC에서 다시 확인하기

TMR 프로젝트 루트에서 ROS 2 Jazzy와 비어 있는 로컬 도메인을 사용한다. [변환기](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_replay.py)는 원문 순서로 [수신 규칙](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_samples.py)을 적용한 뒤 채택한 표본을 STM32 시각순으로 정렬한다. 재생의 기준은 시뮬레이션 시각이다.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=91 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
b=05_ROS2_Integration/bench/encoder_odom
d=assets/logs/sensor_design/2026-12-13_sensor_link_04
python3 "$b/test_wifi_samples.py" -v
work=$(mktemp -d)
python3 "$b/wifi_replay.py" "${d%4}3/status.ndjson.gz" "$work/replay"
cmp "$work/replay/audit.csv" "$d/audit.csv"
cmp "$work/replay/summary.json" "$d/summary.json"
python3 "$d/check_ekf.py"
```
