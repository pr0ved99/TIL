# SENSOR-LINK-28 · 가상 LiDAR와 AMCL로 도착 위치 보정

2026-12-14 · Gazebo Sim 8.15.0 · ROS 2 Jazzy · Nav2 1.3.14 · PC 전용

[주행 기록 비교](compare.html) · [계산 결과](metrics.json) · [검산 기록](tests.log) · [27회차의 경로 추종](../2026-12-14_sensor_link_27/README.md)

**방 중앙에서 평균 도착 오차가 6.50cm에서 2.36cm로 약 64% 줄었다.** 가상 차체가 계획선에서 가장 멀어진 거리는 세 쌍 모두 AMCL 사용 시 더 컸다. 실물 전원과 펌웨어는 건드리지 않았다.

[![바퀴로 위치를 추정한 가상 주행과 LiDAR로 보정한 가상 주행 비교](comparison.png)](compare.html)

## 같은 경로를 두 번씩 달린 결과

| Gazebo 시드 | 바퀴만 사용한 도착 오차 | AMCL 도착 오차 | 바퀴 주행 최대 이탈 | AMCL 주행 최대 이탈 |
| --- | ---: | ---: | ---: | ---: |
| 2703 | [6.42cm](smooth_wheel1/run.json) | [1.87cm](smooth_amcl1/run.json) | 3.23cm | 5.35cm |
| 2704 | [6.53cm](smooth_wheel2/run.json) | [3.07cm](smooth_amcl2/run.json) | 3.33cm | 4.38cm |
| 2705 | [6.55cm](smooth_wheel3/run.json) | [2.14cm](smooth_amcl3/run.json) | 3.24cm | 3.56cm |
| 평균 | **6.50cm** | **2.36cm** | **3.26cm** | **4.43cm** |

- **어디에 멈췄나**　도착 오차는 Gazebo가 측정한 차체 중심과 목표 사이 거리다. 목표 방향 오차 평균은 4.25°에서 0.56°로 줄었다.
- **자기 위치를 얼마나 잘 알았나**　정지 후 추정 위치와 차체 중심의 평균 간격은 5.29cm에서 2.57cm로 줄었다. 도착 허용치 5cm는 추정 위치와 목표 사이 거리에 적용했다. 정지 후 이 거리는 평균 4.69cm와 4.76cm였다.
- **계획선을 어떻게 따라갔나**　주행 표본마다 차체 중심에서 가장 가까운 경로 선분까지 거리를 구했다. 각 회차의 평균 이탈을 다시 평균하면 바퀴 1.98cm, AMCL 1.94cm다. 최대 이탈은 Gazebo 위치 표본 전체에서 계산했다. AMCL 주행 세 건 모두 약 9.09초에 목표 직전 굽은 구간에서 크게 벗어났다. 비교 화면의 ‘AMCL 최대 이탈 부근’은 오도메트리 시각에 맞춘 가까운 표본을 보여 준다. 이 결과만으로 원인을 확정하지 않았다.

## 위치 보정과 검산

1. [가상 방 생성](room28.py)에서 27회차의 차동 구동 모델, 충돌 상자 177개, 속도 제한과 [방 중앙 42점](../2026-12-14_sensor_link_26/run01/center.json)을 유지했다. 기본 TMR 가상 LiDAR는 전방 65mm, 높이 95mm에 있고 10Hz로 360개 거리를 보낸다. 양쪽 모두 센서를 켰다.
2. **보이는 벽과 진입 금지 구역을 분리했다.** 19회차 원본 지도 점유 칸만 344개 시각 형상으로 만들었다. 미탐색과 PC 임시 금지 영역은 충돌 및 비용 계산에서만 차단했다. 단차를 가상의 벽으로 보고 위치를 보정하는 일을 피했다. 원본과 비용 지도의 해시 및 형상에서 복원한 격자를 검사했다.
3. 바퀴 주행은 시작 위치에서 map → odom을 고정했다. AMCL 주행은 [25회차 설정](../2026-12-14_sensor_link_25/localization.yaml)을 바탕으로 [가상 스캔과 시작 자세](inputs/amcl.yaml)를 지정했다. AMCL이 map → odom을 갱신하면 바퀴의 odom → base_footprint와 합쳐 차체 위치를 얻는다. 각 AMCL 도착 시험에서 위치 표본 23개를 확인했다. 주행 중 Gazebo의 차체 참값은 오차 평가와 시험 상태 확인에만 사용했다.
4. [검산](audit28.py)은 위치 갱신마다 [스캔](smooth_amcl1/scans.json)과 [AMCL 위치](smooth_amcl1/poses.json) 시각을 맞추고, [TF](smooth_amcl1/corrections.json)의 0.2초 허용치를 반영해 같은 스캔 시점의 오도메트리와 조합한 결과를 대조한다. 시간별 추정 위치는 기록된 TF 시각을 보간해 복원했다. 스캔 유실·잘못된 시각·보정 누락 등을 포함한 [검사 7개](test_compare.py)를 통과했다.
5. **정지**　목표 도착 6회와 [AMCL 중간 취소 1회](smooth_cancel/run.json)에서 최종 전진 명령은 0.10m/s 이내였다. 취소는 2초 주행 뒤 같은 목표 ID로 승인됐다. 시뮬레이션 시간으로 요청 후 25ms에 최종 명령 0, 42ms에 첫 정지 오도메트리 표본을 받았다. 결과 수신 0.6초 뒤부터 2초간 모든 회차에서 바퀴 속도 성분은 0이고 차체 이동은 1mm 미만이었다. 취소 건은 도착 평균에서 제외했다.

## 범위와 다음 단계

- 대조군도 이번에 다시 실행했다. 센서와 AMCL에 같은 원본 지도를 사용했고 출발 위치를 알고 시작했다. 같은 방 한 경로의 소수 반복이며 Gazebo 시드가 같아도 모든 프로세스의 난수와 실행 시점까지 같지는 않다. 5cm 낮은 신발장 바닥의 실제 시작선은 확인되지 않았다. 실물 자율주행은 계속 보류한다.
- 모델 변환 중 gz_frame_id 경고, 렌더링 초기화 중 EGL 경고, 제어기 verbose 파라미터 경고가 있었다. 저장된 센서 프레임과 유효 거리, 약 10Hz 수신, 활성화 및 정지 결과를 재검사했다.
- 다음 제안은 PC에서 같은 중앙 목표를 NavigateToPose로 전달해 계획부터 추종·도착·취소까지 연결하는 것이다. 이번에는 저장 경로를 FollowPath에 직접 전달했다. 실물과 연결하는 작업은 포함하지 않는다.

## 다시 확인하기

프로젝트 루트에서 저장 기록만 검산한다. 27회차 검사를 재사용하므로 새 실행 폴더도 smooth_로 시작한다.

```bash
source /opt/ros/jazzy/setup.bash
r=assets/logs/sensor_design/2026-12-14_sensor_link_28
(cd "$r" && sha256sum --quiet -c inputs.sha256 && sha256sum --quiet -c evidence.sha256 && python3 -m unittest test_compare && python3 audit28.py)
```

[실행기](compare.py)는 별도 로컬 도메인, 매번 새 Gazebo 파티션과 기존 27회차의 전용 가상 브리지를 쓴다. 아래 예시는 PC에 새 시험 한 쌍을 저장한다. 나머지 두 쌍은 같은 방식으로 시드 2704, 2705를 쓴다. 취소 시험 인자는 cancel 2702, 추정 방식은 amcl이다.

```bash
out=$(mktemp -d)
for mode in wheel amcl; do
  ROS_DOMAIN_ID=112 python3 05_ROS2_Integration/bench/encoder_odom/local_dds.py python3 "$r/compare.py" arrive 2703 "$out/smooth_${mode}1" "$mode" || break
done
```
