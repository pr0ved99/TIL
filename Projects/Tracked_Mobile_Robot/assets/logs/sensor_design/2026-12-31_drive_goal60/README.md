# ROOM-02 · 기존 경로의 60 cm 지점에서 정지하기

[회차별 비교 화면](compare.html) · [수치와 판정](summary.json) · [원본 84개 해시](evidence.sha256) · [목표 선정 근거](../2026-12-31_drive_route/README.md)

**2026년 12월 31일, Gazebo에서 세 번 모두 Nav2가 도착을 보고했고 차체 중심이 목표 반경 50 mm 안에 멈춘 경우는 두 번이었다.** 2차는 경계 밖 0.096 mm였다. 세 번 모두 마지막 명령이 0으로 바뀌고 나서 추가 구동이 없었다. 실물 주행과 보드 통신은 이번 평가에 포함하지 않았다.

## 목표를 바꾸면 어디에 멈추는가

[89회차](../2026-12-17_sensor_link_89/README.md) 차체가 60 cm 이동했을 때의 자세를 [누적 거리 표](../2026-12-31_drive_route/stations.csv)와 [원래 궤적](../2026-12-17_sensor_link_89/arrive/ros/world.json) 양쪽에서 확인했다. 출발은 (0.191789, 0.071265) m, 0°이고 새 목표는 (0.791303, 0.053005) m, +1.22855°다. 60 cm는 목표를 고르는 기준이다. 각 주행에서 Nav2가 경로를 새로 계획하고 허용 반경에 들어가면 정지할 수 있어 이동 거리가 달라졌다.

| 기록 | 목표 요청부터 결과까지 | 경로 수신 | 이동 거리 | 정지 후 추정 위치에서 목표까지 | 정지 후 차체 중심에서 목표까지 | 차체 방향 오차 |
|---|---:|---:|---:|---:|---:|---:|
| [1차](run1/run.json) | 5.941 s | 9건 | 560.118 mm | 47.295 mm | 39.815 mm | +0.353° |
| [2차](run2/run.json) | 5.827 s | 9건 | 549.875 mm | 46.803 mm | **50.096 mm** | +0.855° |
| [3차](run3/run.json) | 5.778 s | 9건 | 550.750 mm | 47.261 mm | 49.174 mm | +0.190° |
| [89회차 전체](../2026-12-17_sensor_link_89/arrive/ros/run.json) | 9.691 s | 14건 | 912.183 mm | 48.355 mm | 28.183 mm | +2.992° |

- 원래 목적지는 (1.114659, 0.123902) m, 0°다. 89회차는 목적지까지의 감속을 비교하는 참고 자료로만 썼다. 이번 3회에는 89회차에서 명령을 따로 전달받던 PC 모의 수신기를 연결하지 않았다.
- 도착 상태는 저장된 액션 결과와 상태 코드 4, 오류 0으로 확인했다. 회복 동작은 0회였다. 각 경로의 마지막 좌표와 각도는 요청한 목표와 일치했다. 표의 경로 건수는 수신 횟수이며 서로 다른 경로의 개수를 뜻하지 않는다.
- Nav2에 설정된 위치 0.05 m와 방향 0.12 rad 기준을 정지 후의 추정 자세와 Gazebo 기준 자세에 각각 적용했다. 판정은 반올림 전에 했다. 표의 추정 위치는 저장한 AMCL 좌표 변환과 같은 시각의 오도메트리로 재구성했다. Nav2가 내부에서 판정할 때 사용한 정확한 표본은 저장되지 않았다.

### 2차에서 생긴 차이

[2차 좌표 변환](run2/corrections.json)과 [오도메트리](run2/odom.json)로 계산한 위치는 50 cm를 지난 첫 표본에서 [가상 차체 중심](run2/world.json)과 7.67 mm 떨어져 있었다. 정지 후에도 두 점 사이 거리는 7.47 mm였다. 두 점에서 각각 목표까지 재면 46.803 mm와 50.096 mm가 나온다. 두 점의 간격과 각 점에서 목표까지 잰 거리의 차이는 서로 다른 양이다.

결과 수신 29 ms 전의 마지막 공통 표본에서는 추정 위치가 목표에서 48.382 mm, 차체 중심이 51.777 mm 떨어져 있었다. 최종 0 명령 이후 차체의 최대 변위는 0.108 mm였다. 차체가 목표 반경 바깥에 있던 현상은 0 명령 전부터 보였다. 0.096 mm는 시뮬레이션 좌표로 계산한 경계 차이로, 실물 정밀도를 나타내지 않는다.

## 감속과 정지

| 기록 | 마지막으로 80 mm/s 아래가 된 뒤 0 명령까지 | 마지막 양수 명령 | 0 명령 → 정지 표본 | 0 명령 이후 최대 변위 |
|---|---:|---:|---:|---:|
| [1차](run1/command.json) | 446 ms | 55.600 mm/s | 40 ms | 0.189 mm |
| [2차](run2/command.json) | 504 ms | 51.068 mm/s | 38 ms | 0.108 mm |
| [3차](run3/command.json) | 302 ms | 59.000 mm/s | 40 ms | 0.137 mm |
| [89회차 전체](../2026-12-17_sensor_link_89/arrive/ros/command.json) | 904 ms | 35.473 mm/s | 43 ms | 0.129 mm |

- 최종 전진 명령은 세 번 모두 최대 100 mm/s에서 낮아졌지만 51~59 mm/s에서 바로 0으로 바뀌었다. 80 mm/s는 감속 구간을 비교하기 위해 정한 분석 기준이다. 제어 설정은 그대로 두었다.
- 표의 시간은 모두 시뮬레이션 시각이다. 최종 속도 명령의 모든 축이 계속 0이 되는 첫 시각부터 오도메트리의 선속도와 각속도 성분이 각각 0.001 m/s와 0.001 rad/s 이하로 유지되는 첫 표본까지를 쟀다. 표본 간격이 약 34 ms이므로 정확한 제동 시간이나 통신 지연으로 해석할 수 없다. 최대 변위는 0 명령 시각에 보간한 차체 위치에서 이후의 각 위치까지 잰 직선거리 중 최댓값이다.
- [기존 정지 검사](../2026-12-14_sensor_link_29/validate.py)로 결과 0.6초 후부터 2초간 회차마다 오도메트리 59건과 차체 이동 1 mm 미만, 방향 변화 0.001 rad 미만을 확인했다. [전송 기록](run2/timeline.json)과 [Gazebo 수신 기록](run2/gazebo_command.json)을 대조했을 때 결과 이후 0이 아닌 명령은 세 회차 모두 0건이었다.

## 실행 조건과 한계

- [실행 코드](../../../../05_ROS2_Integration/bench/nav2_first_goal/goal60.py)와 [판독 코드](../../../../05_ROS2_Integration/bench/nav2_first_goal/analyze_goal60.py)는 로컬 커밋 `9911d5bb` 기준이다. [30회차 실행기](../2026-12-14_sensor_link_30/run.py)에서 입력 파일과 기존 월드 검사를 통과한 뒤 프로세스 안에서 목표만 바꿨다. ROS 2 Jazzy, Nav2 1.3.14, NavFn, MPPI, 속도 평활기, AMCL, Gazebo 시드 2703을 사용했다. 최종 명령 상한은 0.100 m/s와 0.390 rad/s였다. 세 실행의 ROS 도메인은 94·95·96이며 DDS와 Gazebo 통신은 로컬로 제한했다.
- 지도 장애물 칸과 경로 사이의 최소 거리에서 계획 반경 230 mm를 빼면 90.16 mm, 차체 궤적에서 모형 반경 234.516 mm를 빼면 104.66 mm가 남았다. 고정 지도·모형에 따른 수치다. 가구 이동, 실제 센서 오차, 바닥 마찰과 궤도 미끄러짐은 확인하지 않았다.
- [컨트롤러](run1/controller_server.log)의 `controller_server.verbose`와 [Gazebo](run1/gazebo.log)의 `gz_frame_id`·EGL 경고가 있었다. 세 회차 모두 스캔 135·126·125건을 받았고 지도, 좌표 변환, 속도 명령과 도착 회신을 재검사했다. 같은 시드에서도 경로와 정지점이 달라졌으며 세 건으로 성공률을 예측할 수 없다.
- **후속 비교 완료**　[같은 목표에서 위치 허용 반경 30 mm로 주행](../2026-12-31_drive_goal30/README.md)한 세 건 모두 차체 중심이 목표에서 50 mm 이내에 멈췄다. [두 설정의 정지 위치와 감속 비교](../2026-12-31_drive_goal30/compare.html)에서 여섯 건을 확인할 수 있다. 실물 적용은 보류한다.

## 원본 재판독

프로젝트 폴더에서 실행한다. 저장된 네 기록을 읽어 수치와 비교 화면을 다시 만든다. 로봇과 Gazebo에 연결하지 않는다.

```bash
source /opt/ros/jazzy/setup.bash
bench=05_ROS2_Integration/bench
nav="$bench/nav2_first_goal"
data=assets/logs/sensor_design/2026-12-31_drive_goal60
out=$(mktemp -d)
(cd "$data" && sha256sum --quiet -c evidence.sha256)
python3 -B "$nav/analyze_goal60.py" "$data" --html "$out/compare.html" >"$out/summary.json"
cmp "$data/summary.json" "$out/summary.json"
cmp "$data/compare.html" "$out/compare.html"
python3 -B -m pytest -q -p no:cacheprovider "$nav/test_goal60.py"
```

새 시뮬레이션이 필요한 경우에만 다음을 실행한다. 기존 파일은 덮어쓰지 않는다. 실행에 따라 시간과 궤적이 달라질 수 있다.

```bash
for i in 1 2 3
do
  ROS_DOMAIN_ID=$((93+i)) python3 -B "$bench/encoder_odom/local_dds.py" \
    python3 -B "$nav/goal60.py" "$out/run$i" || break
done
python3 -B "$nav/analyze_goal60.py" "$out" --html "$out/fresh.html" >"$out/fresh.json"
```
