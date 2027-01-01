# ROOM-02 · ROS 2 지면 주행의 60 cm 목표 재확인

[수정 전후 그래프](compare.html) · [STM32 기존 코드와 변경 이유, 교체 코드](../../../../03_Firmware/tests/common_drive/ros_ground_travel.md) · [첫 기록](summary.json) · [재확인](recheck/summary.json)

**ROS 2 지면 주행에서 시험용 2,100카운트 제한을 해제한 뒤 60 cm 목표 두 건 모두 도착했다.** 이전에는 두 번 모두 약 18 cm에서 멈췄다. 목표는 출발점에서 60 cm에 있는 지점이고 Nav2 위치 허용 반경은 30 mm다. 성공 판정 후에도 끝까지 600 mm를 채우도록 추가 구동하지 않았다.

| 모의 주행 | 왼쪽 / 오른쪽 카운트 | 가상 차체 이동 | 목표와의 오차 | 출력 종료 | 제어권 해제 | 결과 |
|---|---:|---:|---:|---:|---:|---|
| [기존 1](../2027-01-02_nav2_session/summary.json) | 2,101 / 2,070 | 180.06 mm | 419.80 mm | 4.885초 | 5.280초 | 거리 초과 |
| [기존 2](../2027-01-02_nav2_session/recheck/summary.json) | 2,101 / 2,072 | 179.62 mm | 420.24 mm | 4.785초 | 5.180초 | 거리 초과 |
| [수정 1](travel/session.json) | 6,730 / 6,774 | 583.61 mm | 20.00 mm | 14.290초 | 14.680초 | 도착 후 반납 |
| [수정 2](recheck/travel/session.json) | 6,601 / 6,656 | 572.56 mm | 29.72 mm | 14.130초 | 14.480초 | 도착 후 반납 |

시간은 목표 승인 시점을 0으로 둔 모의 시계다. 이동은 Gazebo의 경로 길이, 오차는 마지막 위치와 지정 좌표 사이의 직선거리다. Nav2가 사용한 추정 위치의 오차는 29.02 mm와 28.56 mm다. 두 번째 가상 차체의 오차는 허용치에 가까워서 두 결과만으로 주행 정확도를 일반화하기 어렵다.

## 정지와 반납

- 첫 번째는 PC 사본에서 실행했다. 같은 제어 코드를 작업 트리에 적용한 뒤 두 번째로 실행했다. STM32 변경은 `b89e224f`에 있다. ESP32는 기존 소스를 사용했다.
- Nav2는 승인 후 각각 14.283초와 14.121초에 성공했다. 반환 상태는 둘 다 4, 오류 코드는 0이다. 첫 번째 SET은 286번까지 접수하고 적용했다. 두 번째는 281번까지 접수했지만 적용은 280번에서 끝났다. 마지막 요청은 좌 392·우 394 CPS였다. 이후 RELEASE로 종료했고 281번을 적용한 것으로 계산하지 않았다.
- 두 경우 모두 STM32의 `OUTPUT_OFF`와 `STOPPED`, 100 ms 간격 정지 표본, ESP32의 `LINK_OK`와 소유자 0을 확인했다. 정지 확인 시각은 14.580초와 14.380초다. 종료를 결정한 후 Gazebo에 전달된 속도는 각각 88건 모두 0이었다.
- [주행 경계 검사](../../../../03_Firmware/tests/track_183/test_drive_runtime.py)에서 ROS 2 지면의 전후진·좌우회전은 경계를 넘고도 같은 세션에서 진행했다. 브라우저는 기존 `distance`로 종료했다. 경계를 넘은 ROS 2 주행에서 갱신 중단과 시간 만료를 각각 유도해 `TARGET_EXPIRED`와 `TIME_LIMIT` 정지를 확인했다.

## 무엇을 모의했나

[이전 시험](../2027-01-02_nav2_session/README.md)과 같이 ROOM-02에서 10초에 20 cm의 진행 조건과 30 mm 위치 허용 반경을 사용했다. 지면 PI, 좌우 500 CPS 이내, 기동 15%·250 ms, 상한 18%, FF 15%, Kp 0.1, Ki 0.2, 시험 시간 상한 20초다. ROS 2 지면의 범위에는 수동 조작기도 포함된다.

두 보드의 제어 코드는 PC에서 실행한다. 5 ms마다 가상 레지스터와 엔코더를 갱신하고 PC는 50 ms마다 상태를 본다. 가상 엔코더는 적용한 목표 속도를 적분한다. Gazebo에는 적용 순번과 PWM 방향이 일치한 입력만 환산해 전달한다. 실제 궤도 마찰, 전류, Wi-Fi와 UART 지연, 제동 거리는 확인하지 않았다. 실물 빌드·설치·주행은 별도다.

## 원본 검증과 재실행

[첫 원본 30개](evidence.sha256)와 [재확인 원본 30개](recheck/evidence.sha256)를 보존했다. 프로젝트 루트에서 ROS 2 Jazzy 환경을 불러온 뒤 아래 명령으로 [판독기](../../../../05_ROS2_Integration/bench/nav2_first_goal/analyze_nav2_session.py)의 계산을 대조한다. 기존 네 조건은 기존 판독 명령으로 계속 확인할 수 있다.

```bash
bench=05_ROS2_Integration/bench
nav="$bench/nav2_first_goal"
data=assets/logs/sensor_design/2027-01-02_nav2_travel
for root in "$data" "$data/recheck"
do
  (cd "$root" && sha256sum --quiet -c evidence.sha256) || exit 1
  python3 -B "$nav/analyze_nav2_session.py" --travel "$root" | cmp "$root/summary.json" - || exit 1
done
python3 -B -m pytest -q -p no:cacheprovider "$nav/test_nav2_session_evidence.py"
```

새 PC 주행은 [로컬 DDS 실행기](../../../../05_ROS2_Integration/bench/encoder_odom/local_dds.py)와 Gazebo에서 별도 경로로 실행한다. 기존 중단 조건 `distance`를 다시 생성하려면 변경 전 소스 `e31595ec`가 필요하다.

```bash
(
  set -e
  export TMR_GZ_SESSION_DIR="$(mktemp -d)" TMR_GZ_SESSION_CASE=travel ROS_DOMAIN_ID=102
  echo "$TMR_GZ_SESSION_DIR"
  python3 -B "$bench/encoder_odom/local_dds.py" python3 -B -m pytest -qs \
    -p no:cacheprovider 03_Firmware/tests/track_183/test_nav2_session.py::test_room02
  (cd "$TMR_GZ_SESSION_DIR" && find travel -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > evidence.sha256)
  python3 -B "$nav/analyze_nav2_session.py" --travel "$TMR_GZ_SESSION_DIR"
)
```
