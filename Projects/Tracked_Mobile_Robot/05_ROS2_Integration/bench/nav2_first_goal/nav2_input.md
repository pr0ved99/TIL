# Nav2 목표와 DV1 속도 입력 연결

2027년 1월 2일 · [입력 처리](nav2_input.py) · [목표 세션](nav2_goal_session.py) · [DV1 변환](ros2_drive.py)

**PC에서 목표 승인부터 속도 변환과 종료 처리까지 연결했다.** 기존 [ROOM-02 모의 시험](../../../assets/logs/sensor_design/2026-12-14_sensor_link_30/run.py)은 평활화된 `Twist`를 사용한다. 기존 송신기의 입력은 `TwistStamped`다. 수신 시각을 그대로 넣으면 늦게 전달된 명령도 새 명령으로 보인다. 두 형식 모두 원래 시각을 보존해 [기존 200 ms 유효시간](drive_wire.md)에 반영한다.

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
python3 -B -m pytest -q test_nav2_input.py
ROS_DOMAIN_ID=187 TMR_LOCAL_NAV2_TEST=1 python3 -B ../encoder_odom/local_dds.py python3 -B -m pytest -q test_nav2_input_ros.py
(cd ../encoder_odom && python3 -B -m pytest -q test_dv1_reuse.py)
```

## 남은 연결

이 모듈은 프레임 문자열을 반환한다. 로봇 소켓 연결이나 목표 발행 기능은 없다. 기존 수동 조작기와 실물 송신 명령도 그대로다. 다음은 현 설치판에서 기존 C1·EKF·AMCL과 목표 처리를 동시에 실행해 위치와 명령을 송신 없이 대조하는 일이다. 실물 전송 전에는 실제 실행기의 시작 허가·센서 유실·취소·종료 처리를 기존 전송 경로와 연결하고 별도로 확인해야 한다.
