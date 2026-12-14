# SENSOR-LINK-27 · 방 중앙 경로 추종과 취소 후 정지

2026-12-14 · PC 전용 · ROS 2 Jazzy · Nav2 1.3.14 · Gazebo Sim 8.15.0

**속도 제한 적용 후 도착 2회, 주행 중 취소 1회 모두 정지했다.** 바퀴로 추정한 목표 오차는 5cm 이내였고, Gazebo가 직접 측정한 가상 차체의 목표 오차는 약 6.5cm였다. 실물 자율주행은 신발장 단차 경계와 정지 여유 확인 전까지 보류한다.

[시간별 경로와 속도 비교](replay.html) · [계산값](metrics.json) · [시험 검사](tests.log) · [원래 지도와 목표 변경](../2026-12-14_sensor_link_26/README.md)

[![가상 차체와 바퀴 추정 위치가 목표 근처에서 갈라지는 모습](replay.png)](replay.html)

## 어떤 차이가 있었나

| PC 설정 | 도착 시 바퀴 추정 오차 | 가상 차체 오차 | 최종 전진 명령 최고값 |
| --- | --- | --- | --- |
| [15cm](arrive/run.json) · [직접 연결 2회](arrive02/run.json) | 14.91 / 14.53cm | 15.07 / 14.67cm | 0.1063m/s |
| [5cm](precise01/run.json) · [직접 연결 2회](precise02/run.json) | 4.80 / 4.72cm | 6.23 / 6.23cm | 0.1063m/s |
| [5cm](smooth_arrive/run.json) · [속도 제한 2회](smooth_repeat/run.json) | 4.74 / 4.66cm | 6.51 / 6.49cm | 0.1000m/s |

- **도착 판정**　Nav2의 목표 검사기는 바퀴 오도메트리로 계산한 위치를 받는다. 5cm는 이 위치에 대한 허용치다. 최종 두 회차에서 바퀴 추정점과 가상 차체 중심 사이 거리는 약 5.3cm, 가상 차체의 목표 방향 오차는 4.26°와 4.30°였다. 두 거리 오차의 차이만으로 두 위치 사이 거리를 구할 수 없다.
- **출력 제한**　MPPI를 가상 차체에 바로 연결한 다섯 건은 모두 0.10m/s 초과로 기록했다. [프로젝트 속도 설정](../../../../05_ROS2_Integration/src/tmr_sim/config/nav2_params.yaml)을 복사한 [velocity_smoother](inputs/smoother.yaml)를 넣자 마지막 세 건에서 전진 명령 최대 0.10m/s, 회전 명령 절댓값 최대 0.39rad/s 이내였다. [제한 전](smooth_arrive/raw_command.json)과 [제한 후](smooth_arrive/command.json) 기록을 나눠 보존했다. 기본 프로젝트 설정은 수정하지 않았다.
- **경로 추종**　속도 제한을 적용한 두 번의 주행 거리는 0.985m 수준이었다. 차체 중심에서 계획 경로의 가장 가까운 선분까지 측정한 최대 편차는 각각 3.27cm와 3.28cm다. 시작점부터 첫 경로점까지의 1.68cm 연결도 포함했다.

## 취소 요청에서 정지까지

| 기록 | 요청 시점 | 첫 최종 명령 0 | 첫 정지 오도메트리 표본 | 판정 |
| --- | ---: | ---: | ---: | --- |
| [제어기 직접 연결](cancel02/run.json) | +2초 | 요청 후 11ms | 요청 후 50ms | 취소·정지, 전진 상한 초과 |
| [속도 제한 적용](smooth_cancel/run.json) | +2초 | 요청 후 31ms | 요청 후 68ms | 취소·정지, 출력 상한 준수 |

실행 중인 목표 ID와 취소 응답의 ID가 같고 상태가 CANCELED인지 확인했다. 명령은 ROS 수신 시각, 바퀴와 차체는 Gazebo 표본 시각을 썼다. 단위는 시뮬레이션 시간이다. 바퀴 표본은 약 34ms 간격이다. 68ms는 정지가 관측된 첫 표본까지의 시간이다. [바퀴 속도](smooth_cancel/odom.json) · [차체 좌표](smooth_cancel/world.json)

[기존 평가 기준](../../ros2/2026-11-23_tmr_nav03_evaluation/protocol.yaml)에서 정지 지연 0.6초, 관찰 2초, 속도 성분 절댓값 0.001 이하를 가져왔다. 완료 또는 취소 후 이 구간에 여덟 건 모두 바퀴 속도 성분은 0, 가상 차체 이동은 1mm 미만이었다. 마지막 0 명령과 연속 표본도 별도로 검사했다. 기존 가상 방 평가의 목표 오차 기준 20cm·10°는 여섯 도착 모두 충족했다. 이 시험은 그 평가 전체를 재현한 것이 아니다.

## 무엇을 실행했나

1. [26회차 방 중앙 경로](../2026-12-14_sensor_link_26/run01/center.json) 42점을 시각만 다시 찍어 FollowPath에 전달했다. 출발 (0.1227, 0.0455)m, +33.697°, 목표 (1.132, 0.175)m, 0°. 계획 지도에서 차단한 하단 1m와 장애물·미탐색 칸을 [Gazebo 월드](inputs/room.sdf)의 충돌 상자 177개로 합쳤다. 역변환해 9,512칸의 차단 여부가 모두 일치했다.
2. [가상 차체](inputs/model.urdf)는 기존 TMR 차동 구동 근사다. map → odom은 시작 자세로 고정했다. odom → base_footprint는 바퀴 오도메트리가 갱신한다. 가상 차체 위치는 별도 Gazebo 월드에서 관측했다. LiDAR·AMCL·BT 재계획·동적 장애물·실물 브리지는 사용하지 않았다.
3. 지역 비용 지도에는 26회차 정적 지도와 비용 확산 설정을 적용했다. MPPI의 외곽 검사에 맞춰 반경 23cm 원을 감싸는 정16각형을 사용했다. 차체 중심을 이은 각 선분과 차단 칸의 거리에서 다각형 외접 반경을 빼면 최종 두 경로에서 최소 약 3.66cm가 남았다. 계산상 임시 금지선까지 최소 약 2.06m다. 실제 단차까지의 거리는 모른다.
4. [기본 허용치](inputs/control.yaml)와 [비교 허용치](inputs/precise.yaml)는 XY 허용치만 다르다. 초기 도착 1회는 파일 기준이며 이후에는 노드에서 수치도 읽었다. 모든 회차에 선택적 verbose 파라미터 관련 경고가 있었다. 기동 직후 TF 대기 메시지가 사라지고 활성화된 뒤에만 목표를 보냈다. 시뮬레이션 배속 설정은 0.7이다. 소수 회차의 관측값으로 실제 정지 시간이나 성공률을 예측하지 않는다.

### 결과에서 분리한 진단 3건

- [초기 기동](diagnostics/footprint/controller_server.log)에서 원형 반경만 주면 MPPI의 외곽 검사가 거부됐다. 원을 감싸는 다각형으로 바꿨다. 목표 전송 전이다.
- [첫 취소](diagnostics/uuid/run.json)에서는 취소 요청을 보낸 뒤 배열 형태의 ID 비교가 실패했다. 응답을 바이트로 비교하도록 고쳤고 이 불완전한 건은 정지 판정에서 제외했다.
- [5cm 설정 확인](diagnostics/tolerance/run.json)에서 실행 인자로 지정한 5cm가 적용되지 않고 15cm가 읽혀 목표를 보내지 않았다. 별도 YAML로 적용하고 읽은 값이 일치하는지 확인했다.

## 검산과 다음 작업

프로젝트 루트에서 아래 검산은 저장 기록만 읽는다. [검산](verify.py)은 직렬화된 목표와 응답, 비용 지도, 위치·속도 및 경로 여유를 확인한다. [결함 주입 시험](test_follow.py)은 기록 복사본만 바꾼다. [입력 생성](prepare.py) · [실행기](trial.py) · [비교 화면 생성](report.py)

```bash
source /opt/ros/jazzy/setup.bash
p=assets/logs/sensor_design/2026-12-14_sensor_link_27
(cd "$p" && sha256sum --quiet -c inputs.sha256 && sha256sum --quiet -c evidence.sha256 && python3 -m unittest test_follow && python3 verify.py)
```

PC 재실행 예시는 새 임시 폴더와 빈 로컬 도메인을 사용한다. 종료 후에도 기존 증거를 덮어쓰지 않는다. Gazebo와 MPPI의 실행 시점에 따라 수치가 달라질 수 있다.

```bash
out=$(mktemp -d)
for spec in 'arrive 2703' 'arrive 2704' 'cancel 2702'; do
  read -r mode seed <<< "$spec"
  ROS_DOMAIN_ID=111 python3 05_ROS2_Integration/bench/encoder_odom/local_dds.py python3 "$p/trial.py" "$mode" "$seed" "$out/$mode-$seed" --precise --smooth || break
done
```

**다음 제안**　28회차에서는 가상 LiDAR와 AMCL을 연결해 같은 방 중앙 목표에서 바퀴 추정과 차체 위치의 차이가 줄어드는지 확인한다. 실물 전원은 분리 상태를 유지한다.
