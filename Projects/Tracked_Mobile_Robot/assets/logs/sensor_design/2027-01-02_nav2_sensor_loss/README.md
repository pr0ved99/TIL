# ROOM-02에서 센서 한 종류가 끊긴 경우의 Nav2 명령

2027-01-02 KST · PC 전용 · [수정 전 10건](before.txt) · [수정 후 Nav2 재생 6건](previews.json.gz) · [구현과 호출 순서](../../../../05_ROS2_Integration/bench/nav2_first_goal/nav2_input.md)

**PC가 센서 유실을 감지하면 다음 속도 목표를 보내지 않도록 했다.** 네 경우 모두 새로운 속도 명령을 받는 중에 대기 중인 목표를 지우고 RELEASE를 한 번 생성했다. 실행기에서 Nav2 목표를 취소하고 CANCELED 응답을 받았다. 이 재생에서는 DV1 응답을 메모리에서 모의했다. 이어서 별도 PC 시험으로 두 보드의 C 코드가 정지와 반납을 처리하는 과정도 확인했다. 실물 송신, 실제 정지·반납 확인과 제동 거리 측정은 하지 않았다.

## 같은 명령 10건으로 수정 전후 비교

[1월 2일 기존 미리보기](../2027-01-02_room02_stationary/preview.json)의 속도와 발행 간격으로 시험했다. 목표 승인 직후부터 한 센서의 헤더 시각을 고정했다고 가정했다. 당시 실물에서 센서가 끊겼다는 의미는 없다.

- 변경 전 `284c7906`의 명령 생성기는 센서 시각을 검사하지 않았다. SET 10건을 모두 만들었다. [원본](before.txt)의 각 줄은 승인 후 발행 시각 차이의 정수 ms, 프레임, 마지막 스캔과 EKF 헤더의 나이(ms) 순이다. 마지막 명령 시점에는 각각 576.97 ms, 559.41 ms다.
- 변경 후 `a30ae0e8`의 [고정 입력 검사](../../../../05_ROS2_Integration/bench/nav2_first_goal/test_nav2_sensors.py)에서는 스캔만 고정하면 SET 4건 뒤, EKF만 고정하면 3건 뒤에 RELEASE를 만들었다. 남은 입력을 처리해도 추가 SET은 없었다. 이 과거 미리보기에는 바퀴와 IMU 헤더가 없어 두 시각은 정상이 되도록 모의했다.

## ROS 2 Jazzy에서 스캔과 네 센서 시각을 다시 재생

[1월 2일 정지 MCAP](../2027-01-02_room02_stationary/bag/metadata.yaml)으로 ROOM-02와 AMCL, Nav2를 PC에서 실행했다. 정상 재생과 별도로, DV1 시작 이후 명령 생성기에서만 한 종류의 표본을 받지 않게 했다. Nav2에는 원래 데이터가 계속 들어갔다. 매회 실제 ROS 2 발행 시점이 달라서 앞의 고정 입력 검사와 SET 개수는 다를 수 있다.

| 무시한 입력 | 기존 허용 간격 | RELEASE 때 해당 센서 나이 | 마지막 속도 명령 나이 | SET 수 | PC 종료 사유 |
|---|---:|---:|---:|---:|---|
| 없음 | — | — | 1.66 ms | 10 | 계획된 취소 |
| C1 스캔 | 300 ms | 306.10 ms | 32.12 ms | 3 | `scan_stale` |
| EKF 오도메트리 | 250 ms | 252.70 ms | 24.65 ms | 4 | `odom_stale` |
| 바퀴 오도메트리 | 250 ms | 257.00 ms | 45.31 ms | 1 | `wheel_stale` |
| IMU | 250 ms | 255.96 ms | 21.53 ms | 2 | `imu_stale` |

센서 나이는 RELEASE 생성 시 마지막 재생 시각에서 해당 헤더 시각을 뺀 값이다. 재생 시계는 100 Hz이고 한 주기 이내로 헤더가 앞설 수 있다. 속도 명령 나이는 PC 시스템 시계와 DDS 발행 시각으로 계산했다. 유실 네 건 모두 200 ms 명령 유효시간이 남아 있었다. 이 값으로 물리적인 단선부터 정지까지의 시간을 추정할 수 없다.

[12월 14일 기록](../2026-12-14_sensor_link_24/run01/bag/metadata.yaml)도 정상 재생했다. 경로점 28개, SET 10건과 목표 취소를 확인했다. 1월 2일의 정상 재생에서는 경로점 25개와 SET 10건을 얻었다. 독립적인 출발 위치·방향 실측 자료는 없다고 사용자가 확인했다. 스캔 정합률은 그 오차를 대신할 수 없다.

## 보드용 C 코드를 PC에서 실행한 별도 시험

[두 보드 모형 검사](../../../../03_Firmware/tests/track_183/test_nav2_sensor_loss.py) · [모의 송수신·PWM 기록 7건](host.json.gz) · `145aec89`

실행 간격 5 ms, 합성한 전진 명령 0.04 m/s, 이상적인 엔코더 응답을 사용했다. 새 속도는 50 ms마다 계속 제공했다. 양쪽 PWM이 0보다 큰 상태에서 선택한 센서의 마지막 표본을 1,100 ms에 두고 1,600 ms부터 다시 제공했다. 나머지 센서는 계속 갱신했다. 아래 시각의 기준은 PC 모형에서 세션을 시작한 순간이다.

| 끊긴 센서 | PC RELEASE | 모의 PWM 양쪽 0 | PC 정지 회신 수신 | 종료 후 소유자 0 확인 |
|---|---:|---:|---:|---:|
| C1 | 1,405 ms | 1,410 ms | 1,730 ms | 1,780 ms |
| EKF·바퀴·IMU 각각 | 1,355 ms | 1,360 ms | 1,630 ms | 1,680 ms |

- 네 경우 모두 기한을 초과한 첫 검사에서 해제를 요청했다. 이후 양쪽 PWM은 한 번 0으로 내려갔고 센서가 돌아온 뒤에도 2,400 ms 관찰 종료까지 새 SET이나 재출발이 없었다. 이 모형의 한 주기인 5 ms를 실물 지연으로 해석할 수 없다.
- C1 사례에서 PC가 받는 마지막 정지 회신을 누락하거나, RELEASE 승인만 누락하거나, 마지막 회신의 왼쪽 속도를 1로 바꿨다. 모두 반납 확인값이 거짓이었다. 기록의 `log.views`와 `log.ws`는 가공 전 모형 출력이다. PC 수신 직전 주입한 조건은 `injected`, 적용 여부는 `intercepted`, PC 판정은 `returned`에 남겼다.

## 재현

ROS 2 Jazzy 환경에서 [명령 생성기 폴더](../../../../05_ROS2_Integration/bench/nav2_first_goal/)에 들어가 사용 중이지 않은 전용 도메인을 쓴다. 아래는 스캔 하나를 선택한 경우다. 나머지는 `odom`, `wheel`, `imu`를 쓴다. 정상 재생은 마지막 옵션을 생략하고 12월 14일 재생은 `--bag`도 생략한다. 출력마다 새 폴더가 필요하다.

```bash
python3 -B -m pytest -q test_nav2_sensors.py
out=$(mktemp -d)/scan
ROS_DOMAIN_ID=183 python3 -B ../encoder_odom/local_dds.py python3 -B room_preview.py "$out" \
  --bag ../../../assets/logs/sensor_design/2027-01-02_room02_stationary/bag --drop-after-start scan
```

- [재생 원본](previews.json.gz)은 `baseline`, `archive`, `scan`, `odom`, `wheel`, `imu`별 실행 결과 JSON을 묶었다. 각 유실 사례에서 선택한 입력의 헤더만 고정됐고, 나머지 세 입력의 헤더는 승인부터 해제 사이에 증가했다. 한도를 넘긴 시각에 생성된 SET이 없음을 대조했다.
- PC 회귀 검사 517건이 통과했다. Nav2·DV1 495건에 새 센서 검사 24건을 포함한다. 전용 루프백의 ROS 2 목표·속도 2건과 ROOM-02 20건은 따로 실행했다.
- 두 보드 모형에서 유실 4건, 불완전한 종료 회신 3건, 기존 취소 회귀 1건을 추가로 통과해 PC 검사 합계 525건이다. 같은 시험의 반복 실행은 합계에서 제외했다.

```bash
cd ../../../03_Firmware/tests/track_183
python3 -B -m pytest -q test_nav2_sensor_loss.py test_nav2_session.py::test_pause_keeps_one_session_and_cancel_latches
```

다음은 실시간 수신 경로에서 네 입력과 시작 허가를 함께 확인하는 작업이다. 이번 결과로 실물 송신을 허용하거나 정지 거리를 판단하지 않는다.
