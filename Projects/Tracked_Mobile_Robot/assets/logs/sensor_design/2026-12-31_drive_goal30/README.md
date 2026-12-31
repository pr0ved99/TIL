# ROOM-02 · Nav2의 위치 허용 반경을 50 mm에서 30 mm로 줄인 결과

[두 설정을 겹쳐 보기](compare.html) · [판독 결과](summary.json) · [기존 50 mm 시험](../2026-12-31_drive_goal60/README.md) · [새 주행 원본 87개 해시](evidence.sha256)

**같은 가상 목표에서 30 mm 설정으로 주행한 세 번 모두 차체 중심이 목표에서 50 mm 이내에 멈췄다.** 정지 후 목표까지 남은 거리의 중앙값이 49.17 mm에서 25.21 mm로 줄었고, 도착 시간 중앙값은 0.508초 늘었다. 이 경로의 다음 PC 비교에는 30 mm를 우선 후보로 둔다. 2차는 차체 중심이 32.69 mm 지점에 멈췄으므로 설정값만으로 오차 30 mm 이내를 보장할 수 없다.

## 공통 기준으로 본 여섯 번의 주행

2026년 12월 31일 기존 50 mm 주행 세 건을 다시 판독하고 30 mm로 세 번 새로 주행했다. 두 조건 모두 **차체 중심에서 목표까지 50 mm 이하, 방향 오차 절댓값 0.12 rad 이하**를 정지 후 평가 기준으로 삼았다. 판정은 반올림 전에 했다.

| 항목 | 이전 50 mm | 이번 30 mm |
|---|---:|---:|
| Nav2 도착 보고 | 3/3 | 3/3 |
| 차체 공통 기준 통과 | 2/3 | 3/3 |
| 차체가 각 설정의 반경 안에 정지 | 2/3 | 2/3 |
| 차체 오차 중앙값 | 49.174 mm | 25.210 mm |
| 차체 오차 최댓값 | 50.096 mm | 32.692 mm |
| 요청부터 결과 수신까지 중앙값 | 5.827 s | 6.335 s |
| 전진 명령이 마지막으로 80 mm/s 아래로 내려간 뒤 0까지 중앙값 | 446 ms | 1,022 ms |
| 0 직전 마지막 전진 명령 중앙값 | 55.600 mm/s | 32.422 mm/s |
| 0 명령 후 최대 변위 | 0.189 mm | 0.115 mm |

80 mm/s는 감속을 비교하기 위한 분석 기준이다. 30 mm 설정은 세 번 모두 더 낮은 전진 명령에서 0으로 전환됐다. 기존 대비 최대 오차 감소와 감속 구간 연장을 함께 확인했다. 각 조건이 세 건이고 시드가 같아도 실행 시각과 표본이 달라지므로 다른 목표의 성공률로 일반화하지 않는다.

## 30 mm 설정의 원본

| 주행 | 결과까지 | 이동 거리 | 결과 직전 추정 거리 | 정지 후 추정 거리 | 정지 후 차체 거리 | 방향 오차 | 마지막 전진 명령 | 0 명령 → 정지 표본 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [1차](run1/run.json) | 6.335 s | 576.855 mm | 29.428 mm | 31.197 mm | 23.255 mm | +0.777° | 31.24 mm/s | 42 ms |
| [2차](run2/run.json) | 6.243 s | 567.267 mm | 28.753 mm | 28.169 mm | 32.692 mm | +0.643° | 32.42 mm/s | 16 ms |
| [3차](run3/run.json) | 6.380 s | 574.918 mm | 29.145 mm | 29.145 mm | 25.210 mm | +1.304° | 36.19 mm/s | 14 ms |

- **1차**　[차체 위치](run1/world.json)는 결과 37 ms 뒤부터 목표에서 약 23.255 mm 떨어진 지점에 머물렀다. [AMCL 좌표 변환](run1/corrections.json)과 [오도메트리](run1/odom.json)로 재구성한 거리는 같은 시각 28.618 mm에서 결과 173 ms 뒤 31.197 mm로 변했다. 정지 후 추정 거리만 보면 도착 순간을 다르게 해석할 수 있다.
- **2차**　[정지한 차체](run2/world.json)와 추정 위치의 간격은 4.687 mm였다. 차체는 30 mm 반경 밖에서 멈췄고 추정 위치는 안쪽이었다. 차체는 공통 반경 50 mm를 만족했다.
- **시각**　결과 직전 거리는 결과 수신 기준 각각 31·17·2 ms 앞선 마지막 공통 표본에서 계산했다. Nav2 내부의 판정 표본은 직접 기록하지 않았다. 표의 시각은 모두 시뮬레이션 기준이다. 오도메트리 주기가 약 34 ms여서 14~42 ms를 정밀한 제동 시간으로 해석할 수 없다.
- **정지와 회복**　각 회차에서 [경로](run3/plans.json) 10건의 종점과 방향이 요청과 일치했다. 모든 도착 상태는 4, 오류 코드는 0이고 회복 동작은 없었다. 최종 0 명령 뒤 결과와 관찰 구간을 포함해 [ROS 발행](run3/timeline.json)과 [Gazebo 수신](run3/gazebo_command.json)을 대조했다. 결과 이후 추가 이동 명령은 없었다. 결과 0.6초 후부터 2초 동안 오도메트리 59·58·59건이 정지 조건을 만족했다. 기준은 선속도·각속도 각 성분 0.001 m/s·0.001 rad/s 이하, 관찰 중 차체 이동 1 mm 미만과 방향 변화 0.001 rad 미만이다.

## 어떤 설정을 바꿨나

- [89회차 경로의 60 cm 지점](../2026-12-31_drive_route/stations.csv)을 그대로 사용했다. 출발 (0.191789, 0.071265) m, 0°에서 목표 (0.791303, 0.053005) m, +1.22855°까지 매번 새로 계획했다. 60 cm는 기존 궤적에서 목표를 고르는 기준이다.
- [기존 설정](../2026-12-14_sensor_link_27/inputs/precise.yaml)에서 [실행별 복사본](run1/precise_30mm.yaml)의 `general_goal_checker.xy_goal_tolerance` 한 줄만 0.05에서 0.03 m로 바꿨다. 세 번 모두 목표 전송 전에 서버에서 0.03 m와 0.12 rad를 읽어 확인했다. 50 ms 타이머, 속도 상한 0.100 m/s·0.390 rad/s, ROOM-02 지도, NavFn, MPPI, 속도 평활기, AMCL, Gazebo 시드 2703과 ROS 2 Jazzy·Nav2 1.3.14는 유지했다.
- **사전 확인 1건 제외**　처음 명령행으로 0.03 m를 지정했지만 서버가 [0.05 m와 0.12 rad를 회신](parameter_check/launch.log)해 전송 전에 중단했다. [실행 정보](parameter_check/run.json)의 `xy_override_m`은 요청값이다. [계획](parameter_check/plans.json)·[최종 명령](parameter_check/command.json)·[Gazebo 수신](parameter_check/gazebo_command.json)은 모두 0건이었다. 이후 실행별 YAML로 해결했다. [사전 확인 파일 해시](preflight.sha256)는 주행 세 건과 분리했다.
- [실행기](../../../../05_ROS2_Integration/bench/nav2_first_goal/goal60.py)와 [판독기](../../../../05_ROS2_Integration/bench/nav2_first_goal/analyze_goal60.py)는 해시가 일치하는 30회차 실행 코드와 28회차 판독 코드의 고정된 위치 허용값 관련 부분만 메모리에서 조정한다. 기본 실행값은 50 mm다. [비교 도구](../../../../05_ROS2_Integration/bench/nav2_first_goal/compare_goal60.py)는 두 조건의 원본과 파일 해시를 확인한다. 도구 기준 커밋은 `6d6777fb`다.
- 기존처럼 [컨트롤러](run2/controller_server.log)의 `verbose` 설정과 [Gazebo](run2/gazebo.log)의 `gz_frame_id`·EGL 경고가 있었다. 스캔 137·139·137건과 지도, 좌표 변환, 정지 명령을 재검사했다. 실물과 연결하지 않았고 펌웨어, 공통 설정과 지도는 변경하지 않았다.

실물 적용 전에는 마지막 저속 구간을 좌우 CPS로 변환해 기존 구동 자료가 이 범위를 뒷받침하는지 확인할 수 있다. 현재 실물 위치 오차와 정지 여유는 이 비교로 판단할 수 없다.

## PC에서 다시 확인하기

프로젝트 폴더에서 실행한다. 원본 판독은 ROS 노드나 Gazebo를 시작하지 않는다.

```bash
source /opt/ros/jazzy/setup.bash
bench=05_ROS2_Integration/bench
nav="$bench/nav2_first_goal"
data=assets/logs/sensor_design/2026-12-31_drive_goal30
out=$(mktemp -d)
(cd "$data" && sha256sum --quiet -c evidence.sha256 preflight.sha256)
python3 -B "$nav/compare_goal60.py" "$data" --html "$out/compare.html" >"$out/summary.json"
cmp "$data/summary.json" "$out/summary.json"
cmp "$data/compare.html" "$out/compare.html"
python3 -B -m pytest -q -p no:cacheprovider "$nav/test_goal60.py"
```

새 모의 주행이 필요하면 같은 셸에서 다음을 실행한다. 기존 자료와 섞이지 않도록 빈 출력 폴더와 비어 있는 로컬 도메인을 쓴다.

```bash
fresh=$(mktemp -d)
for i in 1 2 3
do
  ROS_DOMAIN_ID=$((93+i)) python3 -B "$bench/encoder_odom/local_dds.py" \
    python3 -B "$nav/goal60.py" --xy-mm 30 "$fresh/run$i" || break
done
(cd "$fresh" && find run1 run2 run3 -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum >evidence.sha256)
python3 -B "$nav/compare_goal60.py" "$fresh" --html "$fresh/compare.html" >"$fresh/summary.json"
```
