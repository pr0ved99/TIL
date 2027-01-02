# ROOM-02 이동 중 Nav2 명령과 DV1 반납 확인

2027-01-02 KST · ROS 2 Jazzy · PC 전용 · [시험별 경로와 정지 위치 비교](compare.html) · [검산표](summary.json) · [원본 31개](evidence.sha256)

**Nav2 목표 1개에서 DV1 시작, 좌우 속도 갱신, 출력 차단, 정지 회신, 제어권 반납까지 연결했다.** 본 비교 8건은 도착 보고 5건, 진행 부족 중단 1건, 의도한 취소 2건이다. 모두 모형에서 정지와 반납을 확인했다. 30 mm 이내에서 끝난 도착은 4건이다. 실제 로봇으로 보낸 주행 명령과 펌웨어 변경은 없다.

## 같은 지도의 두 출발점

[이전 60 cm 시험](../2027-01-02_nav2_travel/README.md)의 출발점은 지도에서 (0.192, 0.071) m, 방향 0°다. [22시 47분 정지 실측](../2027-01-02_room02_rviz/preview.json)의 AMCL 초기 추정값은 (0.227, 0.096) m, 방향 2.28°다. 각 출발점에서 같은 목표 (0.791, 0.053) m까지 직선거리는 각각 60.0 cm와 56.6 cm다. 실측 위치를 별도로 측량하지 않았다.

| 출발점과 조건 | Nav2 결과 | 마지막 위치 피드백 오차 | 정지 후 모형 오차 | SET 접수 / 마지막 적용 순번 |
|---|---|---:|---:|---:|
| 이전 출발점 · 기본 | 도착 | 27.68 mm | 18.84 mm | 288 / 286 |
| 실측 출발점 · 기본 | 진행 부족 중단 105 | 59.46 mm | 57.71 mm | 408 / 398 |
| 실측 출발점 · 방향 보정 | 도착 | 29.35 mm | 34.97 mm | 282 / 280 |
| 실측 출발점 · 방향 보정과 가중치 4 ① | 도착 | 29.25 mm | 29.21 mm | 284 / 282 |
| 같은 설정 ② | 도착 | 29.30 mm | 29.61 mm | 287 / 286 |
| 같은 설정 ③ | 도착 | 29.85 mm | 28.35 mm | 284 / 282 |

- 실측 출발점의 [기본 기록](runs/reference.json.gz)에서는 차체 중심이 (0.794, 0.111) m에 도달했다. 목표와 x 차이는 약 2.5 mm, y 차이는 약 57.7 mm였다. 진행 검사에서 10초 동안 요구한 20 cm 이동을 충족하지 못해 [제어 서버](runs/reference-controller_server.log.gz)가 `Failed to make progress`로 종료했다. 종료 직전까지 속도 표본과 네 센서가 갱신됐고 새 속도 입력의 최대 나이는 36 ms였다. 앞선 탐색 실행에서도 59.5 mm가 남았다. 탐색 실행은 표에 합치지 않았다.
- PC의 [기본 설정](profiles/reference.yaml)과 [방향 보정](profiles/angle.yaml)을 비교했다. MPPI에서 경로 방향을 평가하는 `PathAngleCritic`의 `threshold_to_consider`를 0.50 → 0.05 m로, `max_angle_to_furthest`를 1.0 → 0.1 rad로 바꿨다. 목표 근처와 더 작은 방향 차이까지 보정에 반영하려는 실험이다. 두 값의 개별 효과는 분리하지 않았다.
- 거기서 [가중치 설정](profiles/weight.yaml)은 같은 항목의 `cost_weight`만 2 → 4로 변경했다. 목표 위치 허용 반경 30 mm, 각도 허용치 0.12 rad, 진행 조건과 DV1 보호는 동일하다. 3회 중 가장 작은 여유는 **0.39 mm**다. 마지막 위치 피드백과 모형의 정지 좌표는 관측 시점도 다르다. 이 결과로 실물 주행 정밀도를 보장할 수 없다. 기본 설정은 유지했다.

## 취소와 반납

[중간 취소](runs/cancel.json.gz)와 [스캔 유실](runs/loss.json.gz)은 기본 설정으로 양쪽 가상 엔코더가 각각 700 카운트 이상일 때 시작했다. 유실은 실행기에 전달하는 스캔만 차단했다. Nav2와 비용 지도는 계속 스캔을 받았다. 마지막 스캔에서 305.718 ms 뒤 실행기가 `scan_stale`로 RELEASE를 보냈다. 그때 속도 입력 나이는 24.060 ms였다.

| 조건 | SET 접수 / 적용 순번 | 해제 요청 시각 | 요청 후 PWM 0 | 요청 후 STOPPED | 요청 후 소유자 0 |
|---|---:|---:|---:|---:|---:|
| 중간 취소 | 43 / 42 | 2.190 s | 5 ms | 290 ms | 390 ms |
| 스캔 유실 | 48 / 46 | 2.465 s | 5 ms | 215 ms | 315 ms |

시각은 PC 보드 모형 기동 대기 상태에서 목표를 승인한 때를 기준으로 한다. 5 ms는 모형의 한 주기다. 두 건 모두 [행동 트리](runs/cancel-bt_navigator.log.gz)에 `Failed to get result for follow_path in node halt!`가 남았고 이어서 [제어 서버](runs/cancel-controller_server.log.gz)에 취소 성공이 기록됐다. 스캔 유실의 [행동 트리](runs/loss-bt_navigator.log.gz)와 [제어 서버](runs/loss-controller_server.log.gz)도 같은 순서였다. 상위 목표 UUID의 취소 승인과 `CANCELED`를 확인했다. 내부 결과 수신 실패의 원인은 미확인이다.

## 실행기와 모형의 경계

1. [실행기](../../../../05_ROS2_Integration/bench/nav2_first_goal/nav2_motion.py) `adcb5c03`은 승인된 목표 하나와 [Nav2Input](../../../../05_ROS2_Integration/bench/nav2_first_goal/nav2_input.py)을 사용한다. 시작은 속도 0으로 한 번이다. 전용 평활화 토픽의 최신 속도를 원래 시각으로 검사하고, 이전 SET 승인과 다음 상태를 확인한 뒤 전송한다. 상태와 ACK 대기를 각각 200 ms로 제한했다. 취소 시 RELEASE를 먼저 보내고 액션 취소를 요청한다. 종료 확인 대기는 최대 3초다. 잘못된 회신·송신 실패·시간 초과가 있으면 완료로 처리하지 않는다.
2. [ROOM-02 실행](../../../../05_ROS2_Integration/bench/nav2_first_goal/room_motion.py)과 [보드 모형 연결](../../../../03_Firmware/tests/track_183/test_nav2_motion_host.py) `2bd5ff4a`는 격리한 PC에서 실행한다. 실제 Nav2, AMCL, EKF와 두 보드의 C 제어 코드를 사용했다. 초기 시험에서 EKF의 모의 시계 설정 때문에 TF를 받지 못해 생성한 EKF 설정을 시스템 시계로 통일했다. 정지 전용 미리보기의 10건 제한은 그대로다.
3. 5 ms마다 가상 레지스터와 엔코더를 갱신한다. 적용 순번과 PWM 방향이 맞을 때만 목표 CPS를 적분한다. 휠·자이로는 같은 증분으로 만들며 10 Hz다. 30 Hz EKF와 AMCL에 공급한다. 센서 장착 위치·각도와 스캔 형식은 [정지 MCAP](../2027-01-02_room02_rviz/bag/)에서 읽었다. 거리값은 가상 차체 위치에서 ROOM-02 지도 점유 칸을 향해 10 Hz로 새로 계산한다. 같은 지도로 측정과 위치 추정을 모의해 실제 환경보다 유리할 수 있다.
4. [검사기](verify_motion.py)는 저장 시각·센서 헤더·명령 순번과 좌우 값·UART 검사합·회신을 대조한다. RELEASE 승인, OUTPUT_OFF, STOPPED, 100 ms 간격 정지 표본, LINK_OK, 소켓 종료 뒤 소유자 0과 추가 0.6초의 무출력을 확인한다. SET 접수 순번과 적용 순번을 구분한다. PC 회귀 572건과 기존 보드 모형 8건 통과. 원본 변형 7종도 거부했다. 위 8회 주행 중 기본 설정의 진행 부족 1건은 도착 검사 실패로 남는다.

## 재현

프로젝트 루트에서 ROS 2 Jazzy 환경을 불러온 뒤 원본과 계산 결과를 확인한다.

```bash
source /opt/ros/jazzy/setup.bash
data=assets/logs/sensor_design/2027-01-02_nav2_dv1_motion
(cd "$data" && sha256sum --quiet -c evidence.sha256 &&
  python3 -B verify_motion.py | cmp - summary.json &&
  python3 -B plot_motion.py | cmp - compare.html)
```

새 모의 주행은 빈 로컬 도메인에서 한 번씩 실행한다. `baseline`, `reference`, `angle`, `weight`, `cancel`, `loss`를 선택할 수 있다. `reference`도 도착을 요구하므로 진행 부족 시 검사가 실패한다. 재실행 시 경로·명령 수와 최종 오차는 달라질 수 있다.

```bash
export TMR_ROOM_MOTION_DIR="$(mktemp -d)" TMR_ROOM_MOTION_CASE=weight ROS_DOMAIN_ID=192
python3 -B 05_ROS2_Integration/bench/encoder_odom/local_dds.py \
  python3 -B -m pytest -qs -p no:cacheprovider \
  03_Firmware/tests/track_183/test_nav2_motion_host.py::test_motion_room02
```

**다음 작업**은 위치 추정과 모형 오차를 분리하면서 출발 방향 변화에도 후보 설정이 유효한지 확인하는 것이다. 궤도 미끄러짐, 실제 전송 지연과 정지 거리, 이동 중 실물 센서 수신은 검증하지 않았다. 이 실행기는 로봇 소켓을 열지 않는다.
