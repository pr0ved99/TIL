# ROS 2 통합 수동 조작기

노트북에서 [조작창](ros2_manual.py)을 인수 없이 실행하면 **미리보기 · 송신 없음**이 표시된다. 키를 누르면 각 궤도에 요청할 목표 속도가 보인다. ROS 2 노드나 로봇 연결을 만들지 않으므로 보드와 배터리는 필요 없다.

```sh
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot/05_ROS2_Integration/bench/nav2_first_goal
python3 -B ros2_manual.py
```

![D를 누른 미리보기에서 왼쪽 목표 +500 CPS, 오른쪽 목표 −500 CPS](ros2_manual_preview.png)

## 조작 방법

한 방향을 키보드나 마우스 왼쪽 버튼으로 누르고 있는 동안만 선택한다. 창에는 **목표값**을 표시한다. 실제 속도와 정지 여부는 별도의 보드 회신으로 확인한다.

| 키 또는 버튼 | 동작 | 전진 속도 x (m/s) | 각속도 z (rad/s) | 왼쪽 목표 (CPS) | 오른쪽 목표 (CPS) |
|---|---|---:|---:|---:|---:|
| W / ↑ | 전진 | +0.045 | 0 | +500 | +500 |
| S / ↓ | 후진 | −0.045 | 0 | −500 | −500 |
| A / ← | 제자리 좌회전 | 0 | +0.39 | −500 | +500 |
| D / → | 제자리 우회전 | 0 | −0.39 | +500 | −500 |

- 키나 버튼을 놓거나 중앙 **정지**, Space, Esc를 누르면 종료한다. 마우스로 누른 채 해당 버튼을 벗어나거나, 창이 포커스를 잃거나, 최소화하거나, 창을 닫아도 종료한다.
- 두 방향이 겹치면 현재 입력을 취소한다. 방향 전환을 예약하지 않는다. 미리보기는 선택한 시간(기본 2초)이 지나면 목표가 0으로 돌아온다. 누른 키를 모두 놓아야 다음 입력을 받는다.
- 실물 모드는 한 세션에서 한 방향만 한 번 요청한다. 과거의 [우회전 전용 창](ros2_turn.py)과 [속도 0 인계 창](ros2_zero.py)도 별도로 유지한다. 연결 끊기 시험은 통합 창에서 선택할 수 없다.

## 한 방향만 허용하는 비교 시험

미리보기에서 `python3 -B ros2_manual.py --only d`를 실행하면 상단에 ‘우회전 전용’이 표시된다. `--only`에는 w, a, s, d 중 하나를 쓴다. 지정한 방향은 해당 문자 키, 같은 방향의 화살표 키와 화면 버튼으로 선택할 수 있다. 옵션을 생략하면 네 방향 모두 선택할 수 있다.

실물 모드에도 같은 옵션을 적용할 수 있다. 지정한 방향과 다른 입력은 주행을 시작하지 않고 준비를 취소한다. 구동 중 다른 방향을 누르면 기존 입력을 취소한다. 통신을 시작하기 직전에도 허용 방향을 다시 확인한다. 기동과 속도 제어 설정은 바뀌지 않는다.

### 우회전 중 D키를 놓는 시험

`python3 -B ros2_manual.py --only d --seconds 5`는 송신 없이 최대 5초 우회전을 미리 보여 준다. 실물에서도 같은 옵션을 명시할 때만 [기존 5초 우회전 설정](ros2_turn.py)을 쓴다. 방향 제한이 없거나 다른 방향이면 5초 설정을 거부한다. 기본값은 2초다.

창의 표시와 시작 요청, PC의 키 유지 상한에 같은 시간 설정을 사용한다. 5초는 STM32가 출력을 허용할 수 있는 최대 시간이다. 회전 중 D키를 놓으면 즉시 취소를 요청한다. 5초가 다 지나서 `TIME_LIMIT`으로 끝나거나 출발 전 중단되면 주행 중 키 해제의 동작을 확인할 수 없다.

## 키를 눌러서 제어권을 반납하기까지

1. **준비**　실물 모드는 명시적으로 `--operator CAPTURE`를 지정한 경우에만 열린다. CAPTURE는 별도로 실행한 USB·Wi-Fi 통합 기록기의 새 기록 폴더다. 현재 두 보드의 기동 번호, USB 기록, 전압과 통신, DISARMED, 2초 연속 정지를 확인한다. 이때 ‘조작 준비’를 클릭해도 주행 명령은 나가지 않는다. 이후 새 방향 입력을 받고 연결 조건을 다시 확인한다.
2. **방향 확정**　[Motion과 turn_plan](ros2_turn.py)에서 선택된 방향으로 시작 설정과 검사값을 만든다. 시작 설정에는 왼쪽과 오른쪽 순으로 전진 F 또는 후진 R을 넣는다. A는 좌회전 RF, D는 우회전 FR, W는 전진 FF, S는 후진 RR이다. [11차 카펫 우회전](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_11/README.md)과 같은 지면 PI, 기동 15%·250 ms, FF 15%, Kp 0.1, Ki 0.2, 기존 적분 한계, 출력 상한 18%를 쓴다. 기본 출력 시간은 최대 2초다.
3. **속도 요청**　[LocalTwist](ros2_local.py)가 PC 내부의 임시 토픽에서 시각이 있는 TwistStamped를 발행하고 다시 읽는다. 처음에는 속도 0으로 시작하고 이어서 표의 명령을 사용한다. [변환기](drive_converter.py)는 궤도 간격 233 mm와 거리 보정값을 사용하고 최대 500 CPS로 비례 축소한다. [DV1 어댑터](ros2_drive.py)가 만든 SET의 두 부호와 크기를 송신 직전에 대조한다. 속도 요청은 ESP32의 `/ws/ros2`를 거친다. 일반 `/cmd_vel`을 구독하지 않는다.
4. **취소**　창은 입력 상태를 관리하고 별도 작업 스레드가 통신한다. 입력을 놓은 시점에 SET 응답을 기다리고 있어도 수신을 유지하면서 RELEASE를 한 번 보낼 수 있다. 수신 대기 중 입력 확인 주기는 5 ms다. 이 주기는 실제 정지 시간을 보장하지 않는다. 창 갱신이 140 ms 넘게 지연되거나 기록기가 사라지거나 키를 누른 뒤 설정 시간에 1.5초를 더한 시점이 되면 유지 신호를 철회한다. 이 상한은 2초 설정에서 3.5초, 5초 설정에서 6.5초다. 출력 시간과 별도로 시작 요청과 회신에 걸리는 시간을 포함한다.
5. **결과**　같은 세션의 종료와 정지·반납 회신을 검증했을 때만 `RELEASE` 또는 `TIME_LIMIT`과 ‘정지 확인’을 표시한다. 시작 거절, 회신 누락, 연결 유실 등으로 확인할 수 없으면 ‘정지 미확인’으로 남긴다. 자동 재접속이나 재출발은 없다. 진행 중 이상이 생기면 화면을 기다리지 않고 기존 S0·S1 차단 절차를 따른다.

**시작 기한 만료**　ESP32가 같은 ROS 2 요청에 대해 `LINK_UNCONFIRMED · begin_timeout`과 아직 등록되지 않은 세션(`stm=0`, `control=0`)을 보고하면 창에 ‘시작 기한 만료 (begin_timeout) · 정지 미확인’을 표시한다. 이때도 PC는 종료를 한 번 요청하고 추가 속도 요청이나 재시도 없이 끝낸다. 기동 번호가 실제로 바뀐 경우에는 기존 검사를 유지한다.

[통신 검사 규칙](ros2_drive.md)에 따라 기록 폴더의 `turn.jsonl`에 방향, 시작 설정, ROS 표본과 송수신 순서, 결과 또는 예외가 남는다. 기존 파일이 있는 폴더는 재사용하지 않는다.

## PC와 실물 확인 범위

[16차 실물 기록](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_16/README.md)에서는 ESP32가 시작 기한 만료를 보고했다. 속도 명령과 실제 구동이 없었다. 이후 PC가 이 사유를 표시하도록 수정하고 원본 재생과 PC 검사 323건을 통과했다. 통합 창 주행 중 D키 해제는 실물에서 아직 확인하지 못했다.

1월 2일 5초 선택을 추가한 뒤 ROS 2·창 검사 314건을 통과했다. 추가 7건은 방향 제한 4건, 미리보기와 키 유지 상한 각 1건, 5초 우회전 중 첫 SET 회신이 늦을 때 D를 놓는 경우 1건이다. 모의 소켓에 실제 5초 설정 전문을 보내고 RELEASE 한 번 뒤에 추가 SET이 없음을 확인했다.

1월 2일에 아래 두 묶음을 통과했다. 기존 11차는 우회전 전용 창에서 얻은 결과다. **[통합 창 12차](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_12/README.md)는 우회전 한 번을 실물에서 확인했다.** 2초 시간 종료 뒤 마지막 SET과 RELEASE가 거절됐고 PC는 최종 정지와 반납을 확인했다. [13차 좌회전](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_13/README.md)에서는 38건의 속도 요청을 ESP32가 모두 승인했고 2초 뒤 PC에서 정지와 반납을 확인했다. 두 보드 소스와 설치판은 유지했다.

[14차 W 전진](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_forward_14/README.md)에서 양쪽 +500 CPS 요청과 전진 출력, 2초 종료·정지·반납을 확인했다. 마지막 1초 평균은 좌 629.3·우 620.3 CPS였다. 목표 속도와 시간만으로 이동 거리나 필요한 공간을 정하지 않는다. [15차 S 후진](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_reverse_15/README.md)은 양쪽 −500 CPS 요청과 후진, 2초 종료·정지·반납을 확인했다. 마지막 1초 평균은 좌 −636.9·우 −630.9 CPS였다.

네 방향 모두 별도 세션에서 각각 한 번씩 주행했다. 실물에서 통합 창으로 키를 놓아 조기 해제하는 경우와 연속 방향 변경은 검증 범위에 포함하지 않았다.

- ROS 2·창 검사 307건 중 [네 방향 검사](test_ros2_motion.py) 27건과 [Tk 입력 검사](test_ros2_manual.py) 78건을 추가했다. 이 중 32건은 허용 방향 네 가지와 실제 입력 네 가지를 키보드와 마우스로 각각 대조했다. 가상 화면에서 네 방향 모두 SET 회신을 늦춘 상태에서 입력을 놓으면 RELEASE 한 번만 나가고 추가 SET 없이 종료 회신을 기록했다. PC 내부 ROS 2 송수신에는 실제 TwistStamped를 사용했고 로봇 연결은 모의 소켓으로 대체했다.
- [제어 코드 PC 검사](../../../03_Firmware/tests/track_183/test_drive_runtime.py)와 관련 검사 114건 중 8건을 추가했다. 두 보드의 C 코드를 PC에서 실행해 네 방향 각각 입력 해제와 시간 종료를 비교했다. 출력 부호와 상한, 종료 후 좌우 0과 STOPPED·LINK_OK를 판정했다.

ROS 2 Jazzy와 Tk, pytest, websocket-client, Xvfb가 준비된 PC에서 위 조작창 디렉터리를 기준으로 재현한다. 아래 명령은 실물 모드를 시작하지 않는다.

```sh
(
  export ROS_DOMAIN_ID=87 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
  unset ROS_STATIC_PEERS
  export TMR_LOCAL_DDS_TEST=1 TMR_TEST_XVFB=1
  xvfb-run -a ~/.cache/tmr/dv1-ros/bin/python3 -B -m pytest -q -p no:cacheprovider \
    test_ros2_turn.py test_ros2_zero.py test_ros2_drive.py test_ros2_end.py \
    test_ros2_motion.py test_ros2_manual.py
)
(
  cd ../../../03_Firmware/tests
  python3 -B -m pytest -q -p no:cacheprovider track_183/test_drive_runtime.py \
    track_183/test_drive_arm_edge.py track_183/test_drive_off_order.py \
    track_183/test_drive_no_restart.py track_183/test_drive_mailbox.py
)
```
