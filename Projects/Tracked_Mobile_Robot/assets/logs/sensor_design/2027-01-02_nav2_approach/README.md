# ROOM-02에서 목표까지 멈추지 않고 접근하기

**PC에서는 전방 45 cm를 따라가는 RPP를 첫 실물 비교 후보로 남겼다.** 같은 위치에서 가상 차체와 AMCL 초기 방향을 함께 바꾼 15회 모두 도착했고 최종 위치 오차는 5.97~15.30 mm였다. 실물 송신은 계속 차단한다. 두 보드 펌웨어와 기존 기본 설정은 그대로다.

[각도·회차별 경로 비교](compare.html) · [49회 판독값](summary.json) · [저장 원본 목록](evidence.sha256) · [이전 MPPI 비교](../2027-01-02_nav2_heading/README.md) · [22시 47분 정지 측정](../2027-01-02_room02_rviz/README.md)

## 출력이 5.695초간 0이었던 이유

[이전 +10° 두 번째 기록](../2027-01-02_nav2_heading/runs/p10_2.json.gz)을 PC에서 같은 순서와 시각으로 재생했다. 목표가 좌우 (+30, +270)에서 (−3, +234) CPS로 바뀌자 14,985 ms에 방향 전환을 위해 양쪽 PWM을 끈다. 그 뒤 113건을 추가 접수했지만 적용 순번은 298에 머물렀다.

1. [속도 수신과 정지 판정](../../../../03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L246-L336)에서 방향이 바뀌면 `ZERO`로 들어가 양쪽 정지 표본 두 개를 확인한다.
2. [출력 재개 조건](../../../../03_Firmware/stm32_uart_mvp/Core/Src/drive_supervisor.inc#L478)은 `REST`에서 400 ms 연속 대기다. 그 사이 목표가 계속 바뀌며 [정지 판정으로 18번 돌아갔다](replay/p10_2.json). 가장 긴 대기는 255 ms였다.
3. `ZERO` 3,505 ms와 `REST` 2,190 ms를 합한 5,695 ms 뒤 20,680 ms에 `TIME_LIMIT`으로 끝났다. 첫 출력은 680 ms였다. 이전 +5°와 +10° 여섯 건의 마지막 연속 무출력 구간에서 재진입은 각각 1·7·1회, 19·18·14회였다. 여섯 건 모두 최장 연속 대기가 400 ms에 못 미쳤다.

[PC 재생 검사](../../../../03_Firmware/tests/track_183/test_nav2_reversal.py)에서 이전 WS 명령·UART·회신·PWM·종료를 대조하고 5 ms마다 내부 단계를 관찰했다. PC는 시간 제한을 정상 도착이나 직접 보낸 RELEASE와 구분한다. 같은 세션의 출력 종료, 정지 표본과 순번을 확인한 뒤 액션을 마치고 슬롯 0까지 추적한다. 재생에서 확인한 반납은 과거 원본의 누락과 구분한다.

## 한 번에 한 조건씩 바꾼 결과

[ROOM-02 목표](../2027-01-02_room02_rviz/preview.json)까지 직선거리는 565.8 mm다. 각도는 추정 시작 방향 2.275°에 더한 값이다. 지도상 위치와 목표는 고정했다. 좌우 목표 상한 500 CPS, 기동 15%·250 ms, 출력 상한 18%, 명령 유효시간 최대 200 ms, 출력 시간 제한 20초를 유지했다.

통과 조건은 Nav2 성공, 가상 차체 최종 거리 30 mm 이내와 방향 오차 0.12 rad 이내, 출력·속도 0과 제어권 반납이다. Nav2 내부 도착 반경은 AMCL 위치 오차에 여유를 주기 위해 따로 조절했다.

| PC 조건 | Nav2 성공 | 통과 | 관찰 |
|---|---:|---:|---|
| 이전 MPPI 가중치 4 | 9/15 | 7/15 | 시간 제한 6건, 도착 후 거리 초과 2건 |
| [RPP 전방 28 cm, 반경 30 mm](profiles/pursuit.yaml) | 3/3 | 2/3 | −10°·0°·+10° 각 1회. +10°에서 30.60 mm |
| [전방 28 cm, 반경 15 mm](profiles/pursuit15.yaml) | 12/15 | 12/15 | 시간 제한 2건, 목표 명령 만료 1건 |
| [전방 45 cm, 반경 15 mm](profiles/pursuit45.yaml) | 15/15 | 15/15 | 최장 18.030초, 최대 방향 오차 6.315° |
| 전방 45 cm에 카펫 속도 비율 적용 | 5/5 | 5/5 | 각 방향 1회, 오차 3.42~11.77 mm |
| 취소 회신 대기 변경 후 정상 주행 | 1/1 | 1/1 | 기준 방향 1회, 오차 9.03 mm |

[Regulated Pure Pursuit](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_regulated_pure_pursuit_controller/README.md)는 경로 앞쪽의 점을 보고 회전량을 정한다. 이 경로에서는 더 먼 점을 향할 때 도착 근처의 방향 전환 문제가 줄었다. 위 두 15회 비교의 제어기 설정 차이는 `lookahead_dist` 하나다. 기준점 오차·급커브·다른 지도에 대한 일반화는 보류한다.

| 출발 방향 차이 | 최종 오차 ① / ② / ③ (mm) | 첫 출력부터 종료 회신까지 최장 |
|---|---|---:|
| −10° | 13.72 / 7.56 / 9.60 | 14.275초 |
| −5° | 10.73 / 12.44 / 15.30 | 15.675초 |
| 0° | 8.93 / 14.04 / 11.25 | 16.325초 |
| +5° | 5.97 / 14.51 / 7.36 | 17.275초 |
| +10° | 9.68 / 9.58 / 8.51 | 18.030초 |

[가상 차체](../../../../05_ROS2_Integration/bench/nav2_first_goal/room_motion.py)는 PWM이 적용된 방향의 목표 CPS를 엔코더로 되돌린다. 실제 Nav2·AMCL·EKF, 지도 기반 합성 스캔, 모의 휠·자이로와 두 보드의 PC용 C 모형을 썼다. [카펫 기록](../2027-01-02_common_drive/straight_stop/summary.json)의 마지막 1초 좌우 평균을 500으로 나눈 전진 1.2586·1.2406배, 후진 1.2738·1.2618배를 적용한 5건은 속도 민감도만 확인한다. 실제 PI 응답, 정지 관성, 지면 전환, 궤도 미끄러짐과 무선 지연은 이 모형으로 검증할 수 없다.

## 취소와 센서 유실

양쪽 누계가 각각 700을 넘거나 같은 시점부터 실행기의 입력 한 종류만 차단했다. Nav2 자체의 센서 구독은 유지했다. 휠은 원시 오도메트리, odom은 EKF 추정이다. 직접 취소와 아래 네 유실은 변경 전후 모두 정지와 반납을 확인했다.

| [취소 결과 대기 100 ms](profiles/navigator100.yaml) | 차단부터 PC RELEASE까지 | RELEASE부터 모의 OUTPUT_OFF까지 | OUTPUT_OFF부터 STOPPED까지 | OUTPUT_OFF부터 슬롯 0까지 |
|---|---:|---:|---:|---:|
| 직접 취소 | 0.03 ms | 5 ms | 275 ms | 375 ms |
| 라이다 | 196.28 ms | 5 ms | 280 ms | 380 ms |
| 휠 | 158.65 ms | 5 ms | 220 ms | 320 ms |
| IMU | 184.43 ms | 5 ms | 290 ms | 390 ms |
| odom | 248.87 ms | 5 ms | 230 ms | 330 ms |

첫 열은 PC 기록 시각, 뒤 세 열은 5 ms 단위의 모의 보드 시각이다. 마지막 센서 표본이 이미 지난 시간 때문에 차단부터 RELEASE까지의 간격이 다르다. 센서 유효시간은 스캔 300 ms, 나머지 250 ms다.

기존 [휠 유실](runs/pursuit45-stop_wheel-bt_navigator.log.gz) 때 Nav2가 내부 FollowPath 결과를 받지 못했다. [컨트롤러 로그](runs/pursuit45-stop_wheel-controller_server.log.gz)는 약 10.46 ms 뒤 취소 성공을 기록했다. 설치된 Jazzy의 [취소 대기 기본값](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_behavior_tree/include/nav2_behavior_tree/bt_action_server_impl.hpp) 20 ms와 [결과 대기 처리](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_behavior_tree/include/nav2_behavior_tree/bt_action_node.hpp)를 대조했다. PC 45 cm 후보에서만 `default_cancel_timeout`을 20 Hz 두 주기인 100 ms로 지정했다. PC가 먼저 RELEASE를 보내는 순서는 그대로다. 변경 후 취소 다섯 건에서 같은 오류는 0건이다. 재발 가능성은 남는다.

## 원본과 예외

- 49회 중 RELEASE 46회, 시간 제한 2회, 목표 명령 만료 1회다. 49회 모두 OUTPUT_OFF와 STOPPED를 확인했다. 원본 48회는 반납 후 슬롯 0까지 확인했고 600 ms 이상 재출력을 관찰했다. [명령 만료 원본](runs/pursuit15-m10_3.json.gz)은 원래 PC 예외로 반납이 빠졌다. [같은 명령 재생](replay/expiry.json)에서만 `controller_abort`와 슬롯 0을 확인했다. 실제 무선 원인은 판단하지 않는다.
- [출발 전 실패 1건](runs/pursuit45-missed-test.log.gz)은 지도 또는 AMCL 초기화 대기 중 발생했다. 명령과 PWM이 모두 없어 49회에서 분리했다. 이후 AMCL의 마지막 위치를 받을 수 있도록 정지 측정과 같은 TRANSIENT_LOCAL 구독을 적용하고 두 진단을 나눴다. 원인은 미확정이다.
- 13,875개 SET의 순번, CRC, 속도, 센서 시각, 200 ms 예산을 검사했다. 프레임 작성 시 올림한 age와 PC 기록 시각 차이가 1 ms 이상인 두 건은 기존 28 cm 후보의 −5° ②와 +5° ③이다. 실제 기록 기준 43.181+156 ms와 42.411+157 ms로 둘 다 200 ms 안이다. 전송 후 물리 통신 지연은 포함하지 않는다.
- [실측 비용 지도](../2027-01-02_room02_rviz/before.npz)의 전역·지역 치명 칸과 [원본 지도](../2026-12-14_room_02/review/room.yaml)의 장애물·미확인 칸, 지도 외곽을 사용했다. 칸의 사각형까지 최단거리에서 외접 반경 234.516 mm와 표본 간 최대 이동량의 절반을 빼면 45 cm 후보의 직선 보간 경로에서 최소 143 mm가 남는다. 초깃값과 정지 스캔을 고정한 지도 계산이다. 실제 단차, 거울, 사람, 새로운 장애물과 위치 추정 오차는 별도로 확인해야 한다.

## 재현

이 폴더에서 원본과 판독값을 검산한다. [이전 각도별 AMCL 설정](../2027-01-02_nav2_heading/profiles/)과 [기존 공통 설정](../2027-01-02_nav2_dv1_motion/profiles/)은 재사용했다.

```bash
sha256sum --quiet -c evidence.sha256
python3 -B verify_approach.py | cmp - summary.json
python3 -B test_approach.py
python3 -B plot_approach.py | cmp - compare.html
```

프로젝트 루트에서 PC 모형만 실행하는 예시다. Jazzy와 C1 기록이 필요하다. 결과용 폴더는 실행마다 새로 만든다. 처음 15회는 취소 대기 변경 전이며 새 실행은 45 cm에 100 ms 대기를 적용한다. 실시간 스케줄링에 따라 수치는 달라진다.

```bash
source /opt/ros/jazzy/setup.bash
export TMR_ROOM_MOTION_DIR="$(mktemp -d)" TMR_ROOM_MOTION_CASE=pursuit45
export TMR_ROOM_YAW_OFFSET_DEG=10 ROS_DOMAIN_ID=91 OPENBLAS_NUM_THREADS=1
unset TMR_ROOM_MOTION_CUT TMR_ROOM_MOTION_GAIN
python3 -B 05_ROS2_Integration/bench/encoder_odom/local_dds.py \
  python3 -B -m pytest -qs -p no:cacheprovider \
  03_Firmware/tests/track_183/test_nav2_motion_host.py::test_motion_room02
```

`TMR_ROOM_MOTION_CUT`은 `cancel`, `scan`, `wheel`, `imu`, `odom` 중 하나다. 속도 민감도는 별도 실행에서 `TMR_ROOM_MOTION_GAIN=carpet`을 사용한다. 기존 두 설정은 `pursuit`와 `pursuit15`다.

**다음 실물 단계**는 독립 기준점으로 시작 자세와 바닥 경계를 대조하고, 감독하에 짧은 수동 주행에서 실제 이동량과 출력 종료 후 정지 거리를 같은 시간축으로 기록하는 것이다. 바닥별 여유를 확인하기 전에는 이 결과만으로 Nav2 실물 목표를 전송하지 않는다.
