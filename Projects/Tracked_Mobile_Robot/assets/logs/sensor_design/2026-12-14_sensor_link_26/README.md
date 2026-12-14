# SENSOR-LINK-26 · 신발장 쪽 목표 변경과 Nav2 경로 재검증

2026-12-14 · ROS 2 Jazzy · Nav2 1.3.14 · PC 전용

**실물 주행 보류**　사용자가 기존 아래쪽 목표 부근이 신발장 단차라고 알려 줬다. 실제 경계는 모른다. 기존 목표를 폐기하고 지도 위로 60cm, 왼쪽으로 10cm 옮긴 후보를 선택했다. 원본 지도와 로봇 설정은 그대로다.

[PC 시험 지도](planning_only/room.yaml)에서만 지도 하단 1m를 임시로 막았다. Nav2를 두 번 독립 실행해 세 목표의 반환 경로점이 모두 같고 나머지 여섯 목표가 매번 거부되는 것을 확인했다. 실물 전원과 조종 창을 사용하지 않았고 속도 명령을 보내지 않았다.

[목표를 바꾸며 경로 확인하기](routes.html) · [계산 결과](metrics.json) · [첫 실행](run01/run.json) · [재실행](run02/run.json)

[![붉은 영역 안의 기존 목표와 위로 60cm, 왼쪽으로 10cm 옮긴 PC 후보](routes.png)](routes.html)

## 같은 출발점에서 목표를 바꾼 결과

지도 위쪽이 +Y, 오른쪽이 +X다. 한 칸은 5cm다. 세 목표의 도착 방향은 −90°로 유지했다.

| 목표 | 격자 (x, y) | 지도 좌표 (m) | 결과 |
| --- | --- | --- | --- |
| [폐기한 기존 목표](run01/old.json) | (51, 13) | (1.782, −2.575) | 원본은 빈 칸. 시험용 지도에서 금지, 오류 206 |
| [위로 60cm만 이동](run01/requested.json) | (51, 25) | (1.782, −1.975) | 오른쪽 장애물까지 17.5cm. 비용 253, 오류 208 |
| [위로 60cm, 왼쪽 10cm](run01/bend.json) | (49, 25) | (1.682, −1.975) | 목표 중심에서 오른쪽 장애물까지 27.5cm. 경로 생성 |

왼쪽으로 5cm만 옮겼을 때 중심과 장애물 사이 거리는 22.5cm다. 23cm 계획 반경을 유지하려면 이 높이에서 최소 두 칸 왼쪽으로 옮겨야 했다. [목표 위치와 경로 검사](test_exclusion.py)

[임시 구역 생성](overlay.py)은 원본 지도 전 폭 82칸 중 아래 20행을 점유로 처리한다. 위쪽 경계 y ≈ −2.250m는 **시험용 가정**이다. 이미 점유된 175칸 외에 빈 칸 507개와 미탐색 958개가 바뀐다. 나머지 96행 및 원점·해상도는 그대로다. [검산 코드](verify.py)는 25회차 원본 점유 해시, 변경 범위, 계획 지도의 전후 값과 비용 지도를 검사한다. [수정 전 기록](before_drop_off.tar.gz)은 대조용으로만 보존한다. 기존 아래쪽 경로를 사용하지 않는다.

## 경로가 나온 목표

| PC에서 선택한 목표 | 지도 좌표 (m) | 직선 거리 | Nav2 경로 길이 | 경로점 | 차체 외접원에서 장애물까지 최소 여유 |
| --- | --- | ---: | ---: | ---: | ---: |
| [방 중앙](run01/center.json) | (1.13, 0.18) | 1.02m | 1.07m | 42 | 7.9cm |
| [오른쪽 위](run01/upper.json) | (1.73, 0.93) | 1.83m | 2.27m | 89 | 7.9cm |
| [수정 목표](run01/bend.json) | (1.68, −1.97) | 2.55m | 3.26m | 129 | 6.0cm |

- 중앙까지는 직선도 통과한다. 오른쪽 위까지 직선으로 가면 로봇 중심에서 장애물까지 13.8cm만 남아 외접원이 겹친다. 수정 목표까지 직선으로 가면 장애물과 미탐색 영역을 가로지른다.
- 세 경로 모두 최종 위치와 요청 방향이 일치했고 Nav2의 `IsPathValid`가 유효로 응답했다. 추가로 [기하 검사](clearance.py)에서 모든 선분과 장애물·미탐색·지도 밖 셀의 거리를 계산했다. 경로점 사이를 통과하는 선분도 검사했다.
- 반환된 첫 경로점은 격자 변환 때문에 지정한 출발점과 약 1.68cm 떨어져 있다. 표는 반환 경로 자체의 길이다. 간격 검사와 화면 슬라이더에는 그 사이를 잇는 짧은 선분도 포함했다.
- 수정 경로에서 가장 좁은 곳은 (1.707, −1.950)m 부근이다. 중심에서 오른쪽 장애물 칸 (55, 25)까지 25cm다. 모형 외접원에서는 5.98cm, 계획 반경 23cm에서는 2cm만 남는다.
- 임시 금지선에 가장 가까운 지점은 수정 목표다. 중심과 임시선 간격은 27.5cm다. 계획 반경을 빼면 4.5cm가 남는다. 이 값으로 실제 단차까지의 거리나 제동 여유를 판단할 수 없다.

## 그 외 거부 시험

| 목표 | 원본 지도 | 계획 전 비용 | Nav2 결과 |
| --- | --- | ---: | --- |
| [벽 안](run01/wall.json) | 장애물 | 254 | 206 · GOAL_OCCUPIED |
| [벽 바로 옆](run01/near.json) | 빈 칸, 목표 중심과 벽 사이 2.5cm | 253 | 208 · NO_VALID_PATH |
| [미탐색](run01/unseen.json) | 알 수 없음 | 254 | 206 · GOAL_OCCUPIED |
| [지도 밖](run01/outside.json) | 경계 바깥 | 해당 없음 | 204 · GOAL_OUTSIDE_MAP |

미탐색 구역은 이번 설정에서 주행할 수 없게 처리했다. 네 경우 모두 반환 경로점이 0개였다. [실행 로그](run01/planner_server.log)의 해당 경고와 중단 응답은 거부 시험의 결과다. 앞의 기존 목표와 위로만 올린 목표도 경로점이 0개다.

## 무엇을 고정했고 무엇을 바꿨나

1. [19회차 방 지도](../2026-12-14_sensor_link_19/run02/grid/room.yaml) 82 × 116칸과 [25회차 마지막 지도 위치](../2026-12-14_sensor_link_25/metrics.json) (0.1227, 0.0455)m, +33.697°를 사용했다. PC에서 `map → base_footprint`를 고정하고 `ComputePathToPose`가 이 TF를 읽게 했다. AMCL·LiDAR·경로 추종기·실물 브리지는 실행하지 않았다.
2. [기존 시뮬레이션 설정](../../../../05_ROS2_Integration/src/tmr_sim/config/nav2_params.yaml)의 270 × 268mm 직사각형은 [모델 근사치](../../../../05_ROS2_Integration/README.md)다. NavFn은 방향별 직사각형을 직접 계산하지 않으므로, 모든 방향의 모서리를 포함하는 외접 반경 19.02cm에 격자 반대각선 3.54cm를 더해 23cm로 올렸다. 이번 검사에서 선택한 값이며 실물 안전 여유를 보장하지 않는다. [Nav2의 차체 형상 설명](https://docs.nav2.org/jazzy/configuration_and_development/tuning_guide/)
3. [시험 설정](planner.yaml)만 별도로 만들었다. 기존 NavFn과 비용 확산 반경 0.70m는 유지했다. 목표 허용 오차는 0m, 미탐색 통과는 금지했다. 실시간 장애물 계층 없이 정적 지도와 비용 확산 계층을 사용했다. 비용 확산 반경 70cm 전체가 통행 금지 구역인 것은 아니다. [Nav2 비용 확산 설정](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_plugins/inflation/)
4. 첫 진단에서 계획 전후 비용 지도가 완전히 같아야 한다는 검사가 실패했다. 차이를 저장해 비교하니 출발점에 해당하는 (18, 66) 한 칸만 181에서 0으로 바뀌었다. [설치 버전의 NavFn 소스](https://github.com/ros-navigation/navigation2/blob/1.3.14/nav2_navfn_planner/src/navfn_planner.cpp#L453-L487)에서 좌표 반올림과 출발 칸 비용 제거를 확인했다. 이 칸이 원래 빈 칸이고 다른 비용 변화가 없으며 계획용 지도 서버의 9,512칸과 메타데이터가 그대로인지를 다시 검사했다. 두 정식 실행에서 같은 결과가 나왔다.

## PC 재검산

TMR 루트에서 다음을 실행하면 저장된 원본을 읽어 검산한다. CDR은 ROS 2 직렬화 응답이다. 각 목표의 JSON에는 서비스 검사와 경로점, 비용 변화가 들어 있다. 텍스트 로그는 사용자 로컬 경로와 터미널 제어 문자를 정리했다.

```bash
source /opt/ros/jazzy/setup.bash
p=assets/logs/sensor_design/2026-12-14_sensor_link_26
sha256sum -c "$p/inputs.sha256"
(cd "$p" && sha256sum -c evidence.sha256 && python3 -m unittest test_clearance test_exclusion && python3 verify.py)
```

[경로 계산](plan.py)을 다시 실행하려면 독립된 로컬 ROS 도메인을 사용한다. 다음 명령은 빈 도메인에서만 실행되며 새 임시 폴더에 결과를 쓴다.

```bash
work=$(mktemp -d)
ROS_DOMAIN_ID=108 python3 05_ROS2_Integration/bench/encoder_odom/local_dds.py python3 "$p/plan.py" "$work/run"
```

[검산 코드](verify.py) · [거리 계산 시험](test_clearance.py) · [시각화 생성](report.py) · [목표 목록](cases.json)

**다음**　실제 신발장 단차 경계가 확인될 때까지 이 방에서 실물 자율주행은 보류한다. 측정한 경계, 실물 외곽, 위치 오차와 정지 여유를 반영해 금지 구역을 정하고 전역 경로와 지역 제어 양쪽에서 검증한다. [Nav2 금지 구역 안내](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_filters/keepout_filter/)

**PC에서 이어갈 작업**　SENSOR-LINK-27은 PC 시뮬레이션에서 방 중앙까지의 짧은 경로부터 추종과 목표 도착·정지·취소를 확인한다. 현재 단계에서는 실제 이동, 동적 장애물 회피, 통신 지연 시 주행 정지를 검증하지 않았다. 25회차 종료 때의 실물 전원 분리 상태를 유지했다.
