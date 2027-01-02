# Nav2 목표와 DV1 속도 입력 연결

2027년 1월 2일 · [입력 처리](nav2_input.py) · [목표 세션](nav2_goal_session.py) · [DV1 변환](ros2_drive.py)

**PC에서 목표 승인부터 속도 변환과 종료 처리까지 연결했다.** 기존 [ROOM-02 모의 시험](../../../assets/logs/sensor_design/2026-12-14_sensor_link_30/run.py)은 평활화된 `Twist`를 사용한다. 기존 송신기의 입력은 `TwistStamped`다. 수신 시각을 그대로 넣으면 늦게 전달된 명령도 새 명령으로 보인다. 두 형식 모두 원래 시각을 보존해 [기존 200 ms 유효시간](drive_wire.md)에 반영한다.

## 센서가 끊긴 경우

목표마다 [Nav2Sensors](nav2_sensors.py)를 새로 만들고 `Nav2Input(plan, sensors=sensors)`에 전달한다. 같은 실행기에서 센서마다 `sensors.observe(이름, 헤더_나노초)`를 호출한다. 목표 승인 시 네 입력 중 하나라도 없거나 기한을 넘겼으면 DV1을 시작하지 않는다.

| 이름 | ROS 2 입력 | 허용 간격 | 기존 기준 |
|---|---|---:|---|
| scan | `/c1_map/scan` | 300 ms | [C1 수집기](../rplidar_c1/room_mapper.py) |
| odom | `/odom` | 250 ms | 같은 수집기의 EKF 검사 |
| wheel | `/wheel/odom` | 250 ms | [엔코더·자이로 판독기](../encoder_odom/wifi_samples.py)의 HOLD_MS |
| imu | `/imu/data` | 250 ms | 같은 판독기의 HOLD_MS |

- 헤더 시각의 나이, 서로 다른 표본을 받은 뒤 흐른 단조 시계 시간, 연속으로 증가한 헤더 사이의 간격을 각각 확인한다. 중복·역순 표본은 유효시간을 늘리지 않는다. 기한과 같은 값은 허용하고 초과하면 해당 목표의 입력을 닫는다.
- 실시간 입력은 시스템 시계를 쓴다. 녹화 재생에서만 센서 헤더를 `/clock`과 비교하고 100 Hz 시계가 한 주기 늦게 도착하는 경우에 한해 최대 10 ms 앞선 헤더를 허용한다. 단조 시계는 재생이 멈춰도 흐른다.
- `velocity`와 `poll`이 센서 상태를 확인한다. 유실을 감지하면 다음 `poll`에서 대기 중인 속도를 버리고 RELEASE를 한 번 만든다. 호출자가 이를 소비하고 목표 취소를 요청한다. 센서가 돌아와도 이 목표에서 SET을 다시 만들지 않는다. 호출 주기와 전송 지연은 별도다.
- 이번 검사는 표본의 시간과 도착 여부를 다룬다. 신선한 시각을 가진 잘못된 측정값, 위치 추정의 정확도, 모터의 실제 정지는 따로 확인해야 한다.

## 호출 순서

| 단계 | PC에서 하는 일 |
|---|---|
| 구독 | 단일 실행기에서 `Nav2Input.subscribe`로 전용 속도 토픽 하나를 구독한다. 일반 Twist는 DDS 발행 시각, TwistStamped는 헤더 시각을 사용한다. 시스템 시계 기준이다. |
| 승인 | 호출자가 받은 NavigateToPose 목표 핸들과 대기 상태를 `accepted`에 넘긴다. 목표 UUID와 결과를 묶고 기존 DV1 세션이 속도 0으로 한 번 시작한다. |
| 갱신 | `velocity`는 승인 이후의 가장 최근 표본만 남긴다. 승인 전·중복·역순 표본은 시간을 갱신하지 않는다. 속도 0은 같은 목표에서 다시 움직일 수 있는 일시 정지다. |
| 회신과 만료 | 호출자가 매 회신마다 `poll(view)`를 호출하고, 회신이 없을 때도 `poll()`을 호출한다. 발행자가 바뀌거나, 시각이 유효하지 않거나, 200 ms 동안 새 명령이 없으면 추가 속도 입력을 닫는다. |
| 취소·종료 | 로컬 취소는 `cancel()`의 RELEASE를 처리한 뒤 액션 취소를 요청한다. 결과보다 종료 상태가 먼저 오면 즉시 닫고 성공 판정은 보류한다. 진행 중이던 SET의 ACK와 RELEASE의 ACK를 구분한다. |
| 반납 | 목표 결과만으로 정지나 반납을 표시하지 않는다. 일치하는 RELEASE 승인과 STOPPED·LINK_OK·좌우 0 등 기존 종료 증거를 따로 검사한다. |

일반 Twist의 DDS 시각은 평활화 노드가 발행한 때다. 원래 계획을 계산한 시각까지 알려 주지는 않는다. 두 형식 모두 속도 메시지 자체에 목표 ID가 없다. 한 실행에 한 목표와 전용 발행자 하나를 사용한다. 다른 목표의 선점 및 같은 발행자를 통한 명령 혼합을 막는 책임은 실행기에 남아 있다.

## PC 검증

- [로컬 ROS 2 시험](test_nav2_input_ros.py)에서는 전용 루프백 도메인에 모의 NavigateToPose 서버를 두었다. 두 입력 형식에서 0.04 m/s가 각각 좌우 462 CPS로 변환됐다. 모의 정지 회신으로 반납을 확인했다.
- [저장 자료 재생](test_nav2_input.py)은 [기존 네 조건](../../../assets/logs/sensor_design/2027-01-02_nav2_session/README.md)과 [거리 제한 변경 후 60 cm 목표](../../../assets/logs/sensor_design/2027-01-02_nav2_travel/README.md)를 각각 두 번씩 대조했다. 저장된 평활화 속도와 모의 시각으로 다시 만든 SET 1,058건이 일치했다. 요청 시각과 시작 설정·티켓·회신은 기존 기록을 활용했다. 새 Gazebo 실행과 실제 통신 지연 측정은 없었다.
- [기존 센서 판독기 재사용](../encoder_odom/test_dv1_reuse.py)에서는 12~15·17차 실물 기록의 WebSocket 수신 순서와 상대 시각을 사용했다. 휠 오도메트리 158건과 IMU 156건을 생성했고 다섯 건 모두 좌우 누계 변화가 일치했다. 같은 주행의 라이다 자료는 없다. [12월 14일 C1·EKF·AMCL 실물 기록](../../../assets/logs/sensor_design/2026-12-14_sensor_link_25/README.md)과 구분한다.

### 재현

ROS 2 Jazzy 환경에서 이 문서가 있는 폴더를 사용한다. 로컬 검사는 사용 중이지 않은 전용 도메인에서 실행한다.

```bash
python3 -B -m pytest -q test_nav2_input.py test_nav2_sensors.py
ROS_DOMAIN_ID=187 TMR_LOCAL_NAV2_TEST=1 python3 -B ../encoder_odom/local_dds.py python3 -B -m pytest -q test_nav2_input_ros.py
(cd ../encoder_odom && python3 -B -m pytest -q test_dv1_reuse.py)
```

## ROOM-02에서 Nav2와 연결하기

[정지 기록 실행기](room_preview.py)는 [보정 지도](../../../assets/logs/sensor_design/2026-12-14_room_02/review/room.yaml)와 [12월 14일 정지 기록](../../../assets/logs/sensor_design/2026-12-14_sensor_link_24/README.md)을 기본 입력으로 쓴다. 아래 절차는 새 지도를 만들지 않는다. PC 전용 도메인에서 실제 Nav2 노드의 경로와 속도 출력을 확인한다.

1. [센서 기록 필터](../room_localization/room_data.py)가 C1 스캔, 장착 좌표, EKF의 `odom → base_footprint` 변환, `/odom`, `/wheel/odom`, `/imu/data`를 임시 MCAP에 쓴다. 저장된 명령과 기존 `map → odom`은 제외한다. 첫 스캔 12개는 시작 위치 추정에만 쓴다. 오도메트리상 변위 4 cm 이상 또는 방위 범위 0.05 rad 이상인 기록은 이 정지 전용 실행기에서 거부한다.
2. 지도 서버의 격자 해시와 크기·원점·해상도를 확인한다. Nav2 노드가 기록 시계를 구독한 뒤 AMCL의 첫 위치와 0.5초 분량의 추가 스캔을 받아 계획과 제어를 활성화한다. 첫 스캔 전에는 지도 좌표를 사용할 수 없어 계획기가 시작하지 못할 수 있다.
3. [과거 모의 경로의 60 cm 지점](goal60.py)을 고정된 지도 좌표로 요청한다. 현재 기록의 출발점과 이 좌표 사이의 거리는 별도로 계산한다. 비용 지도는 정적 지도와 장애물 팽창을 쓴다. 새 장애물 감지와 낙차 회피는 검증 범위 밖이다.
4. 제어기는 `/tmr_preview/controller`, 속도 평활기는 `/tmr_preview/smoothed`로 발행한다. 기록 시각은 위치 추정에, PC의 DDS 발행 시각은 새 명령의 나이에 사용한다. 대기 상태·권한·ACK는 [기존 PC 모형](../../../assets/logs/sensor_design/2027-01-02_nav2_travel/travel/session.json)에서 가져오거나 메모리에서 생성한다. 구동 소켓을 열지 않는다.
5. 정상 재생은 0으로 시작해 SET 10건을 생성하고 RELEASE를 만든 뒤 목표를 취소한다. 취소 응답과 추가 SET 차단, 지도 경로 끝점과 요청 위치의 일치, 관찰 중 스캔과 오도메트리 갱신을 확인해야 결과가 저장된다. [그림 생성기](room_preview_plot.py)는 AMCL 위치와 같은 시각의 반사점만 지도에 겹친다.

이 폴더에서 ROS 2 Jazzy와 비어 있는 전용 도메인을 사용한다. 결과 폴더는 새 경로여야 한다. 다른 정지 기록은 첫 명령에 `--bag MCAP폴더`를 추가한다.

```bash
output=$(mktemp -d)/room
ROS_DOMAIN_ID=182 python3 -B ../encoder_odom/local_dds.py python3 -B room_preview.py "$output"
python3 -B room_preview_plot.py "$output"
```

## 관측 시각과 남은 연결

[1월 2일 정지 기록](../../../assets/logs/sensor_design/2027-01-02_room02_stationary/README.md)으로 현 설치판의 스캔과 지도를 비교했다. 실행기는 목표 승인, 각 SET 생성, RELEASE와 취소 확인 때 가장 최근에 받은 재생 시계 `playback_ns`, 스캔 헤더 `scan_ns`, 오도메트리 헤더 `odom_ns`를 함께 남긴다. 세 값은 MCAP을 재생한 시점의 관측이다. SET의 `offset_ns`는 PC 목표 승인부터 DDS 발행까지의 간격이고, DV1 명령 유효시간 계산에는 기존 PC 시계를 유지한다. 이 기록으로 각 명령의 원인이 된 센서 표본이나 실물 통신 지연을 확정할 수 없다.

센서 유실 재생에서는 `--drop-after-start scan`처럼 한 입력을 지정한다. `scan`, `odom`, `wheel`, `imu` 중 하나만 승인 후 PC 명령 생성기에서 무시한다. `accepted_at`과 `released_at`에 네 입력의 마지막 헤더를 남기며 기존 기록에 없던 `wheel_ns`와 `imu_ns`도 포함한다.

실제 위치와 방향의 절대 오차는 독립적인 기준점과 대조해야 한다. 실물 전송 전에는 실제 실행기의 시작 허가·센서 유실·취소·종료 처리를 기존 전송 경로와 연결하고 별도로 확인해야 한다.

## 정지 센서를 실시간으로 받아 명령만 계산하기

[room_live_preview.py](room_live_preview.py)는 센서가 들어오는 동안 PC에서 목표 하나를 처리한다. 네트워크 주소, 장치 경로, 실물 구동 송신기는 받지 않는다. 실제 보드 상태와 센서 수집 시작 조건은 별도 수집기가 확인한다.

1. 빈 로컬 DDS 도메인에서 미리보기를 먼저 시작한다. 같은 로컬 도메인의 센서 수집기가 위 표의 네 토픽과 차체·라이다의 고정 TF를 제공해야 한다. 각 입력의 발행자는 하나씩이어야 하며 `/clock` 발행자가 있으면 중단한다. 시뮬레이션용 원본 설정을 보존하고 서버와 두 비용 지도의 시간 설정을 복사본에서만 시스템 시계로 바꾼다.
2. 초기 12개 스캔으로 ROOM-02에서 출발 위치 후보를 찾고 다음 오도메트리까지 보간한다. 수신 중 최초 EKF 자세에서 4 cm 이상 이동하거나 각도가 0.05 rad 이상 달라지면 정지 시험을 중단한다. 이 기준은 PC의 자료 선별용이다. 지도 셀 대조와 AMCL 자세 수신 후에만 계획을 요청한다.
3. 재생과 같은 [목표 처리 함수](room_preview.py)를 쓴다. Nav2 승인과 취소는 실제 PC 액션 결과다. 시작용 보드 상태와 ACK는 PC에서 모의한다. 각 이벤트의 `system_ns`와 마지막으로 수신한 네 헤더를 기록한다. 목표 승인부터 해제까지 네 입력이 모두 갱신돼야 한다. 속도는 전용 토픽에서만 소비하고 공유 `/cmd_vel` 발행자가 있는지 검사한다.
4. 검사 중 시간 초과, 입력 누락, 경로 끝점 불일치, 취소 실패가 발생하면 성공으로 판정하지 않는다. 정상 완료 표시는 `PC PREVIEW COMPLETE`다. PC가 만든 SET은 10건에서 끝나며 모터 구동 권한은 얻지 않는다. 기본 설정은 위치 추정과 입력 갱신 확인에 C1을 사용한다. `--costmaps c1`을 추가하면 전역·지역 비용 지도에도 C1 관측값을 반영한다.

아래 명령은 이 폴더에서 **PC 수신기만** 시작한다. 첫 센서 수신 대기는 기본 120초다. `--sensor-wait-s 240`은 초기 대기만 늘린다. 주행 명령과 센서 갱신 기한은 유지된다. 센서 수집이나 전원 조작 명령은 포함하지 않는다.

```bash
output=$(mktemp -d)/room
ROS_DOMAIN_ID=181 python3 -B ../encoder_odom/local_dds.py python3 -B room_live_preview.py "$output" --costmaps c1 --rviz
python3 -B room_preview_plot.py "$output"
```

### RViz에서 정지 시험 보기

`--rviz`를 주면 빈 도메인 확인 후 [ROOM-02 화면](room02_preview.rviz)을 연다. `Waiting for local stationary sensors`가 나온 뒤 같은 도메인에서 센서 수집을 시작한다. 차체 모델은 수집기가 제공하는 `/robot_description`을 사용한다. 지도 좌표 변환이 생기기 전에는 RViz가 초기 표본을 버릴 수 있다.

- 청록색 점은 라이다 관측값, 파란 화살표는 AMCL 위치와 방향, 녹색 화살표는 EKF 추정값이다. 주황색 선은 Nav2가 계획한 경로다. 격자 한 칸은 25 cm다.
- 전역 비용 지도가 기본으로 보인다. 지역 지도를 보려면 Displays에서 Global을 끄고 Local을 켠다. 두 지도의 실제 값은 `before.npz`와 `after.npz`에도 저장된다.
- 화면 도구는 시점 이동과 거리 측정만 제공한다. 목표 전송과 취소는 PC 미리보기에서 처리한다. 종료 시 RViz도 닫히므로 이후에는 `preview.png`와 `preview.json`을 확인한다. 실행 중 창을 닫으면 화면 확인에 실패할 수 있다.

## C1 장애물과 기존 지도 비교

[비용 지도 설정](room_costmaps.py)은 정지 미리보기의 선택 기능이다. [재생](room_preview.py)과 [실시간 수신](room_live_preview.py) 양쪽에서 `--costmaps static`은 기존 지도, `--costmaps c1`은 차체 영역을 제외한 `/c1_map/scan`을 추가한 지도다. 옵션을 생략하면 기존 방식으로 실행한다. 어느 모드도 실물 주행기로 연결하지 않는다.

- 전역 계획과 지역 제어 설정의 복사본에서 정적 지도와 팽창 사이에 [Nav2 ObstacleLayer](https://docs.nav2.org/rolling/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_plugins/obstacle/)를 넣는다. 결합 방식 2는 기존 지도에서 미확인인 칸을 유지한다. 8 m 이내의 유효한 빔으로 장애물 표시와 광선에 따른 제거를 수행한다. 무한대와 NaN은 빈 공간을 확인한 광선으로 쓰지 않는다.
- [Jazzy 소스의 관측원별 높이 기본값](https://api.nav2.org/nav2-jazzy/html/obstacle__layer_8cpp_source.html)은 상한이 0 m다. C1 장착 높이 0.12215 m를 포함하도록 관측원에 0~2 m를 명시한다. 거리 하한을 추가하지 않으며 계획용 외곽 안쪽을 일괄 지우지 않는다. AMCL의 위치 추정용 거리 하한은 별도다.
- [관측 버퍼](https://api.nav2.org/nav2-jazzy/html/observation__buffer_8cpp_source.html)에는 스캔 간격 0.3초를 사용한다. Nav2 입력 시각 검사도 그대로 유지한다. 정지 중 한 번만 발행될 수 있는 [AMCL 자세](https://api.nav2.org/nav2-jazzy/html/amcl__node_8cpp_source.html)는 마지막 발행값을 받을 수 있게 구독한다.
- 두 비용 지도의 발행자와 C1 구독을 확인한다. 각 지도의 최근 전체 표본 2개를 `costmaps.npz`로, 목표 요청 직전과 종료 직후 서비스 응답을 `before.npz`와 `after.npz`로 저장한다. 각 파일의 `global`, `local`은 0~255 원본 비용이다. 바뀐 셀 수와 새 장애물 셀 수는 서로 다르다.
- 경로를 만들지 못하면 `aborted.json`에 액션 결과와 생성한 프레임을 남기고 실패로 종료한다. 이미 끝난 목표의 거절 원인을 취소 오류로 덮지 않는다. 정상 미리보기는 `preview.json`과 목표 취소 확인이 필요하다.

아래는 ROS 2 Jazzy에서 이 폴더를 기준으로 녹화를 비교하는 예다. 새 폴더와 사용 중이지 않은 로컬 도메인을 사용한다. [21시 55분 USB선 고정 후 기록](../../../assets/logs/sensor_design/2027-01-02_room02_cable/README.md)에서는 두 경우 모두 경로가 생성됐다. [20시 10분 원본](../../../assets/logs/sensor_design/2027-01-02_room02_live/bag)으로 바꾸면 C1의 근거리 반사로 계획이 거절돼 마지막 명령이 실패 종료한다. 가까운 점을 그대로 유지하고 두 결과를 구분한다.

```bash
# USB선 고정 후 경로가 생긴 기록. 고정 전 거절 사례는 2027-01-02_room02_live/bag이다.
bag=../../../assets/logs/sensor_design/2027-01-02_room02_cable/bag
out=$(mktemp -d)
ROS_DOMAIN_ID=192 python3 -B ../encoder_odom/local_dds.py python3 -B room_preview.py "$out/static" --bag "$bag" --costmaps static
ROS_DOMAIN_ID=193 python3 -B ../encoder_odom/local_dds.py python3 -B room_preview.py "$out/c1" --bag "$bag" --costmaps c1
```
