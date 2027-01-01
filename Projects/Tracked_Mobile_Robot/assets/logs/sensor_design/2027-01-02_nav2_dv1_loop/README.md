# ROOM-02 · 500 CPS 제한을 반영한 Nav2 60 cm 목표 주행

[회차별 거리와 마지막 속도 비교](compare.html) · [판독 결과](summary.json) · [원본 116개 해시](evidence.sha256) · [이전 30 mm 조건](../2026-12-31_drive_goal30/README.md) · [저장 명령 재생](../2027-01-02_nav2_dv1/README.md)

**500 CPS에서 기존 진행 조건을 유지하면 움직이는 중에도 Nav2가 중단했다.** 10초 동안 요구하는 진행 거리를 50 cm에서 20 cm로 줄인 모의 주행 세 번은 모두 도착했다. 목표 허용 반경 30 mm와 방향 허용 오차 0.12 rad는 그대로다.

## 중단된 이유

- [기존 조건](progress500/precise_30mm.yaml)의 `SimpleProgressChecker`는 기준 위치에서 0.5 m를 벗어나도록 10초를 준다. 직진 최고 목표는 `500 × 0.08651282 = 43.2564 mm/s`다. 10초 동안 직진해도 약 432.6 mm이므로 이 조건에 미치지 못한다.
- [첫 실행](progress500/run.json)에서 가상 차체는 429.13 mm 이동했다. [컨트롤러](progress500/controller_server.log)가 `Failed to make progress`를 보고했고 요청 10.045초 뒤 상태 6, 오류 105로 끝났다. 당시 목표까지 약 171 mm가 남았고 마지막 속도 명령은 42.78 mm/s였다.
- [비교 조건](run1/precise_30mm.yaml)은 진행 거리만 0.2 m로 바꿨다. 최고 속도로 약 4.62초에 갈 수 있어 감속과 방향 보정에 여유가 있다. 실행 중 서버에서 직접 읽은 값도 각각 0.5 m 또는 0.2 m와 10초로 일치했다. 20 cm는 이번 Gazebo 비교에서 선택한 값이다. 예전보다 느린 이동도 진행으로 인정하므로 실물의 기본값으로 정하지 않았다.

## 도착과 감속 비교

| 조건 | Nav2 도착 | 정지 후 30 mm 이내 | 결과까지 | 정지 위치 오차 | 정지 1초 전 명령 | 0 직전 명령 |
|---|---:|---:|---:|---:|---:|---:|
| 기존 · 진행 50 cm | 3/3 | 2/3 | 6.335 s | 25.21 mm | 78.76 mm/s | 32.42 mm/s |
| 500 CPS · 진행 50 cm | 0/1 | 0/1 | 10.045 s | 170.95 mm | 42.69 mm/s | 42.78 mm/s |
| 500 CPS · 진행 20 cm | 3/3 | 3/3 | 13.729 s | 23.19 mm | 41.31 mm/s | 33.01 mm/s |

세 번씩 실행한 두 조건의 수치는 중앙값이다. 가운데 행은 중단 한 번을 별도로 표시했다. 결과까지 걸린 시간은 시뮬레이션 시각에서 구했다. 정지 오차는 Gazebo의 차체 중심과 목표의 거리다. 속도는 마지막으로 0이 유지되기 시작한 시점에 맞춰 비교했다.

- 새 주행 시간은 기존의 약 2.17배였다. 40 mm/s 아래로 마지막으로 내려간 뒤 0까지 걸린 시간은 중앙값 102 ms에서 175 ms로 늘었다. 0 직전 명령은 비슷했다. 40 mm/s는 비교용 기준이다.
- 두 성공 조건 모두 기존 공통 도착 기준인 차체 중심 오차 50 mm 이하, 방향 오차 절댓값 0.12 rad 이하를 세 번 모두 만족했다. 각 조건 세 건으로 위치 정확도 개선을 단정할 수 없다.
- [1차](run1/run.json), [2차](run2/run.json), [3차](run3/run.json) 순서로 차체의 이동 거리는 585.96, 580.54, 580.23 mm였고 정지 오차는 18.57, 23.50, 23.19 mm였다. 세 번의 최대 방향 오차는 1.02°였다. 도착 판정과 정지 후 실제 좌표를 따로 대조했다.

## 확인한 경로와 한계

[실행기](../../../../05_ROS2_Integration/bench/nav2_first_goal/goal60.py)와 [판독기](../../../../05_ROS2_Integration/bench/nav2_first_goal/compare_dv1_loop.py)는 `aac3e3f5`에 있다. 기준 경로와 목표, 시드 2703, AMCL, MPPI, 속도 평활기, 출력 게이트, 종료 후 0 유지 조건은 기존과 같다.

1. Nav2의 평활 속도를 출력 게이트에서 확인한 뒤 [기존 변환기](../../../../05_ROS2_Integration/bench/nav2_first_goal/drive_converter.py)의 `ros2_set`으로 좌우 정수 CPS를 얻는다. 두 축 중 큰 절댓값이 500을 넘으면 두 축을 같은 비율로 줄인다.
2. 좌우 CPS에 mm/count를 곱한 속도를 L, R이라 두고 Gazebo에 `v = (L + R) / 2000` m/s와 `ω = (R − L) / 233` rad/s를 보낸다. 바뀐 차체의 오도메트리와 스캔을 Nav2가 계속 받아 새 속도를 계산한다. 그래서 [기존 재생](../2027-01-02_nav2_dv1/README.md)에서 같은 시간 동안 적분한 거리보다 더 오래 주행했다.
3. 네 실행의 실제 발행값과 ROS·Gazebo 수신값 1,819건을 순서대로 대조했다. 좌우로 역산한 목표는 모두 정수이고 각 축의 절댓값이 500 CPS 이하였다. 중단 1건을 포함해 결과 이후 이동 명령은 0건이었다. 각 실행의 결과 0.6초 후부터 2초 동안 오도메트리 정지 표본은 59건이었다.
4. 출력은 독립 ROS 도메인과 로컬 Gazebo에서만 전달했다. 이번 단계는 속도 변환과 위치 피드백까지다. 실제 DV1 제어권 처리, UART·Wi-Fi 지연, 모터 PI 응답이나 궤도 미끄러짐은 포함하지 않았다. 0 명령 이후 관측한 가상 차체의 최대 추가 변위 0.115 mm는 진행 기준 20 cm 세 건에서 얻은 값이다.

다음은 PC에서 Nav2 목표의 시작·완료·취소와 DV1의 새 0 입력·제어권 반납을 연결하는 일이다. 진행 실패 때도 재시작 없이 종료하고, 일시적인 속도 0과 목표 종료를 구분한다. 실물에 전송하지 않는다.

## 재현

프로젝트 폴더에서 원본을 다시 판독하고 저장한 결과와 대조한다. ROS 2 Jazzy의 메시지 정의를 사용하며 노드를 시작하지 않는다.

```bash
source /opt/ros/jazzy/setup.bash
bench=05_ROS2_Integration/bench
nav="$bench/nav2_first_goal"
data=assets/logs/sensor_design/2027-01-02_nav2_dv1_loop
tmp=$(mktemp -d)
(cd "$data" && sha256sum --quiet -c evidence.sha256)
python3 -B "$nav/compare_dv1_loop.py" "$data" --html "$tmp/compare.html" >"$tmp/summary.json"
cmp "$data/summary.json" "$tmp/summary.json"
cmp "$data/compare.html" "$tmp/compare.html"
(cd "$nav" && python3 -B -m pytest -q -p no:cacheprovider \
  test_dv1_loop.py test_goal60.py test_ros2_drive.py test_drive_session.py test_ros2_start.py)
```

[신규 검사](../../../../05_ROS2_Integration/bench/nav2_first_goal/test_dv1_loop.py) 포함 71건 통과. 다음은 같은 셸에서 새 모의 주행을 만들 때만 실행한다. 기존 출력 폴더는 사용할 수 없다. 비교 판독기는 최초 1건에서 진행 실패 105, 후속 3건에서 정상 도착을 요구한다. 다른 결과는 별도로 판독해야 한다.

```bash
(
  set -e
  fresh=$(mktemp -d)
  echo "$fresh"
  ROS_DOMAIN_ID=91 python3 -B "$bench/encoder_odom/local_dds.py" \
    python3 -B "$nav/goal60.py" --xy-mm 30 --dv1-progress-mm 500 "$fresh/progress500"
  for i in 1 2 3
  do
    ROS_DOMAIN_ID=$((91+i)) python3 -B "$bench/encoder_odom/local_dds.py" \
      python3 -B "$nav/goal60.py" --xy-mm 30 --dv1-progress-mm 200 "$fresh/run$i"
  done
  (cd "$fresh" && find progress500 run1 run2 run3 -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum >evidence.sha256)
  python3 -B "$nav/compare_dv1_loop.py" "$fresh" --html "$fresh/compare.html" >"$fresh/summary.json"
)
```
