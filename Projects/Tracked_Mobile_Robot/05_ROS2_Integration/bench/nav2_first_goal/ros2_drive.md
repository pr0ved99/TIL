# ROS 2에서 DV1으로 속도 목표 보내기

**1/2 · [Nav2 목표와 속도 입력 연결](nav2_input.md)**　로컬 ROS 2에서 목표 핸들과 Twist·TwistStamped를 DV1 세션에 연결했다. 저장한 모의 주행 10건의 SET 1,058건을 대조했다. 기존 송신기의 실물 명령 경로는 그대로다.

[Nav2 목표별 제어권 처리](nav2_goal_session.py)는 목표 승인 뒤 새 0으로 시작한다. 주행 중 속도 0은 일시 정지로 처리한다. 목표 종료 시 RELEASE를 한 번 보내고, STM32가 먼저 보호 정지하면 Nav2 목표를 취소한다. [PC 모의 시험](../../../assets/logs/sensor_design/2027-01-02_nav2_session/README.md)에서 네 가지 종료 경로와 연결 종료 후 제어권 해제를 확인했다. 아래 실물 송신용 명령에는 Nav2 목표를 연결하지 않았다.

[ROOM-02 목표 주행 PC 재생](../../../assets/logs/sensor_design/2027-01-02_nav2_dv1/README.md)은 이 어댑터에 저장한 가변 속도를 넣고 두 보드의 C 코드를 모의 환경에서 실행한다. 첫 0 입력과 목표 결과에 따른 종료 요청은 [재생 검사](../../../03_Firmware/tests/track_183/test_nav2_dv1.py)가 공급한다. 실시간 어댑터에는 Nav2 목표 상태 구독이 없다.

[통합 수동 조작기](ros2_manual.md)는 아래 우회전 전용 창의 통신과 종료 처리를 공유한다. 네 방향의 부호는 시작할 때 한 번 결정하고 세션이 끝날 때까지 고정한다.

[어댑터](ros2_drive.py)와 [변환식](drive_converter.py)은 한 번에 한 세션만 다룬다. 이 문서의 검사 명령은 PC 안에서만 실행한다. 두 보드 설치와 실물 시험은 별도 단계다.

## PC에서 확인하는 방법

ROS 2 Jazzy 환경의 이 디렉터리에서 아래 두 명령을 쓴다. 두 번째는 가상 입력을 위한 형식 예시다. 유효한 설정인지 확인한 뒤 연결 전에 끝난다.

```sh
python3 -m pytest -q test_ros2_drive.py
python3 ros2_drive.py --endpoint ws://localhost/ws/ros2 --topic /test \
  --plan WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w0050050F797
```

실제 연결에는 명시적인 `--execute`, ROS 2의 `rclpy`와 `geometry_msgs`, `websocket-client`가 필요하다. 로컬 가상환경 `~/.cache/tmr/dv1-ros`에서 websocket-client 1.9.0과 ROS 패키지의 import를 확인했다. 소켓 경로는 출처 구분에 사용한다. 이 경로에는 사용자 인증이나 발행자 인증이 없으므로 신뢰하는 시험망과 단일 발행자를 전제로 한다.

## 한 번의 입력이 이동하는 순서

1. 실제 시험용 설정은 TRK183의 양쪽 축이 켜진 지면 PI 기록에서 38자 `planWire`를 가져온다. 앞 세 글자는 `WGI`다. 여기서 기동 출력, 기동 시간, FF, 게인, 적분 한계, 상한, 시간 제한을 고정한다. 방향과 실시간 속도는 이후 메시지로 결정한다.
2. 명시한 토픽으로 `geometry_msgs/msg/TwistStamped`를 받는다. 발행 시각은 PC와 동기화한 시스템 시각이어야 한다. 무시각 Twist와 임의의 시뮬레이션 시각은 지원하지 않는다. QoS는 최근 1개, best effort, volatile이다.
3. 첫 입력은 여섯 성분이 모두 0이고 생성 후 150 ms 미만이어야 한다. 대기는 최장 5초이며 장치가 준비되지 않았거나 다른 연결이 제어 중이면 거절한다. 이 첫 입력으로 시작 설정만 보낸다.
4. 다음 입력부터 전진 속도 x는 ±0.10 m/s, 회전 속도 z는 ±0.39 rad/s 안에 있어야 한다. 나머지 성분은 0이다. mm/s와 mrad/s로 반올림한 뒤 좌우 간격 233 mm의 절반에 회전 속도를 곱해 왼쪽에서 빼고 오른쪽에 더한다. 보정 파일의 mm/count로 나눈 뒤 두 축 중 최대 크기가 500 CPS를 넘으면 같은 비율로 줄인다. 이 치수와 제한은 ROOM-02 재생값이며 카펫에서 보정한 실효 윤거는 미확정이다.
5. 예를 들어 회전 속도 −0.39 rad/s만 받으면 좌 +500, 우 −500 CPS다. 한 입력은 최대 한 SET을 만든다. 0 목표는 세션 내 정지이며 이후 새 시각으로 갱신할 수 있다. 이전 값을 반복 송신하지 않는다.
6. 미래·중복·역순 시각이나 유효시간 소진 시 종료를 요청한다. 입력이 사라지면 보드의 기한도 독립적으로 만료된다. 접속 변경이나 거절에 자동 재연결하지 않는다. 프로그램 종료 때 전송하는 RELEASE 자체는 정지 증거가 아니다. 정상 종료 기록에는 STOPPED, 종료 사유, 100 ms 간격의 두 관측과 좌우 PWM·CPS 0이 필요하다.

## 확인 범위

[19개 검사](test_ros2_drive.py)는 오프라인 기본값, 첫 0, 발행 시각, 이전 명령 재사용 차단, 기동 번호와 소유자 변경, 정지 증거를 확인한다. 실제 TwistStamped 객체의 필드도 검사했다. 이후 [로컬 DDS 검사와 무선 대조](../../../assets/logs/sensor_design/2026-12-30_common_drive/k1_stream/README.md)에서 두 노드의 TwistStamped 송수신과 모의 서버에 도착한 시작 1건·SET 6건을 확인했다. 당시 검사는 PC에서 마쳤다.

## 브라우저 정지 후 ROS 2 속도 0 인계

**[12월 31일 실물 확인](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)**　브라우저 제어 1의 정지 후 새 연결에서 제어 2로 속도 0 한 건을 보냈다. 접수·적용 1/1, LINK_OK·STOPPED·RELEASE와 100 ms 간격의 정지 표본을 확인했다. 이때 ROS 2 요청은 속도 0 한 건이었다.

**버튼은 PC의 별도 창에 한 번만 뜬다.** 첫 반납 뒤 결과를 14초간 보여 주고 프로그램이 끝난다. 그 뒤 브라우저 주행을 한 번 더 해도 창이 다시 뜨거나 ROS 2 요청이 자동으로 전송되지 않는다.

[PC 확인 도구](ros2_zero.py)는 직전 브라우저 제어권이 끝난 뒤 같은 기동에서 새 세션으로 좌우 0 한 쌍을 넣고 반납한다. [두 보드 모의 시험](../../../03_Firmware/tests/track_183/test_zero_handoff.py)과 [입력·시간·DDS 검사](test_ros2_zero.py)가 해당 경로를 검증한다. 아래 명령은 로봇에 접속하지 않는다.

~~~sh
python3 -B -m pytest -q test_ros2_drive.py test_ros2_zero.py
~~~

ROS 2 Jazzy 환경에서는 `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, `ROS_STATIC_PEERS` 미설정, 격리된 도메인에서 `TMR_LOCAL_DDS_TEST=1`로 로컬 발행과 수신도 확인한다. 전용 토픽으로 매번 새 시각을 담은 `TwistStamped`를 생성한다. 수신 시각과 여섯 성분을 대조하고 변환 후 송신할 SET 문자열에서도 좌우 0만 허용한다.

- **실물 대기**　Linux에서 Tk와 `ss`, `xrandr`를 사용한다. 통합 기록기 한 개가 생성한 새 폴더를 `ros2_zero.py`의 인수로 쓴다. `--operator`가 있어야 대기하며 시작 시 이전 시험이나 송신 기록이 있으면 거부한다. `192.168.0.17` 시험망 전용이다. PC에서 확인하는 파이썬 연결 수는 탭 종료를 추정하는 데 쓴다. ESP32의 소유자와 새 세션 대조도 별도로 필요하다.
- **대기 시간**　USB 기록이 시작된 뒤 실행한다. 별도 260초 타이머를 없애고 통합 기록기의 `rx.time`을 따른다. 파일이 없거나 닫혔거나 3초간 갱신되지 않으면 대기를 끝낸다. 클릭 직전에도 확인한다. 이 기준은 대기 프로그램이 남는 것을 막기 위한 것이다. 실제 버튼은 USB 수신 0.5초 미만 등 더 엄격한 조건을 계속 적용한다.
- **버튼 표시**　지면 PI 좌 +500·우 −500 CPS, 기동 15% 250 ms, FF 15%, 유지 상한 18%, Kp 0.1, Ki 0.2, 기존 적분 한계, 2초 시간 종료 한 건이 대상이다. STM32의 STOPPED와 연속 정지 표본, 새 USB 수신, 전압과 기동 번호가 맞고 탭 연결이 사라져야 한다. PWM 종료 0.5~9초 안에 처음 표시한다.
- **수동 확인**　버튼을 표시한 시점부터 단조 시계로 5초를 세고 남은 초를 표시한다. 표시 중에도 최신 상태를 계속 대조하며 출력 종료 14초를 넘긴 표본은 거부한다. 클릭이 없거나 조건이 풀리면 송신 없이 닫는다. 클릭해서 0만 보내도 새 세션이 일시적으로 ARMED 상태에 들어갈 수 있다.
- **실물 판정**　`/ws/ros2`에서 새 소켓·빈 제어권을 확인하고 설정 요청, 좌우 0 한 건, 적용 확인 후 RELEASE 순으로 처리한다. `zero.jsonl`에 송수신과 판정을 남긴다. 새 제어 번호, ROS 2 소유자, 접수·적용 순번 1, 최종 LINK_OK·STOPPED·RELEASE, 100 ms 차이의 정지 표본, 좌우 출력과 속도 0을 모두 확인해야 성공이다. 실패 시 종료 요청을 시도하고 자동 재연결하지 않는다. 실물의 정지와 전원 차단은 조작자가 확인한다.

## ROS 2 단독 저속 우회전 한 번

**[실물 1차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_01/README.md)**　시작은 승인됐지만 첫 요청이 ESP32에서 거절됐다. 승인을 받기 전 표본과 승인 후 상태가 한 보고에 섞인 조건을 PC에서 재현했다. [첫 상태 보고를 수정한 STM32 소스](../../../03_Firmware/tests/common_drive/drive_arm_sample.md)는 PC 검사를 통과했다. [수정판 Run 후 MATCH](../../../assets/logs/sensor_design/2026-12-31_common_drive/arm_sample_idle/README.md)를 확인했다. 1차에는 모터 출력이 없었다.

**[실물 2차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_02/README.md)**　시작 요청을 보낸 지 9 ms 뒤 두 번째 WAIT가 도착했다. 기존 PC는 RUN을 보낸 즉시 제어권이 생겼다고 간주해 승인을 받기 전에 취소했다. 속도 요청 0건, 양쪽 PWM 0, 사용자 관찰도 미기동이다. 앞선 STM32 변경의 효과는 확인할 수 없었다.

**[실물 3차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_03/README.md)**　추가 WAIT 없이 시작 승인을 받았다. 첫 ARMED 표식은 유효했다. ESP32가 SET 37건을 받아 송신했고 STM32의 최종 접수·적용 순번은 36·35였다. 사용자가 우회전과 양쪽 정지를 확인했다. STM32가 2초에 출력을 껐지만 ESP32는 DISARMED를 OUTPUT_OFF보다 먼저 받아 `LINK_UNCONFIRMED · link_inputs`로 처리했다. PC는 이 상태를 수신한 뒤 RELEASE를 보냈다. 독립 기록기의 STOPPED와 PC 정상 반납을 구분한다.

**[3차 이후 STM32 수정](../../../03_Firmware/tests/common_drive/drive_off_order.md)**　브라우저와 ROS 2 모의 주행에서 마지막 SET을 분할했을 때에도 OUTPUT_OFF를 먼저 받았다. [STM32 빌드·Run 후 통신 확인](../../../assets/logs/sensor_design/2026-12-31_common_drive/off_order_idle/README.md)에서는 정지 상태만 관찰했다.

**[실물 4차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)**　두 보드에서 2초 출력과 종료 회신 우선 처리를 확인했다. ESP32가 OUTPUT_OFF를 첫 DISARMED보다 122 ms 먼저 받았다. PC는 정지 확인을 받기 전에 마지막 속도 요청의 거절로 종료했다. 무선 기록에 STOPPED와 정지 표본 두 건이 있다. PC에서 LINK_OK는 미확인이다.

**[실물 5차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_05/README.md)**　수정 PC가 시간 종료 뒤 같은 세션의 LINK_OK·STOPPED·TIME_LIMIT와 두 정지 표본을 직접 받았다. ESP32가 속도 요청 38건을 모두 승인해 4차의 거절 상황은 발생하지 않았다.

### 주행 버튼을 놓으면 언제 종료 요청을 보내나

[실물 6차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_06/README.md)에서 사용자가 마우스를 놓은 뒤 PC가 마지막 SET 승인을 받고 RELEASE 송신을 기록하기까지 약 59 ms가 걸렸다. STM32는 302 ms 동안 출력한 뒤 왼쪽 속도 0 때문에 feedback으로 출력을 껐다. 정지는 확인됐고 정상 취소 회신은 없었다.

| 상황 | 이전 PC | [변경한 우회전 창](ros2_turn.py) |
|---|---|---|
| SET 전송 후 회신 대기 중 버튼 해제 | 같은 실행 흐름에서 수신을 마쳐야 버튼 해제를 처리했다. | 수신 하나만 별도 스레드에 맡긴다. 명령을 관리하는 쪽은 기다리는 동안 약 5 ms 간격으로 버튼 상태를 확인해 RELEASE를 한 번 보낸다. |
| SET을 만들었지만 쓰기 직전에 버튼 해제 | 전송하지 않은 SET도 순번을 차지해 승인 번호가 건너뛰었다. | [Drive.release](ros2_drive.py)는 쓰기를 시도하기 전인 경우에만 그 순번으로 RELEASE를 보낸다. 송신한 SET의 승인이 늦으면 다음 번호를 쓴다. |
| 최종 회신이나 연결이 끊김 | 정지 미확인 | 새 연결·새 RUN·이전 속도 재전송 없이 종료한다. FAULT가 담긴 STOPPED는 정지 확인과 비정상 종료를 함께 기록한다. |

제어권, 명령 순번과 송신은 계속 한 곳에서 관리한다. 수신을 재시작하지 않고 진행 중인 읽기의 결과를 같은 순서로 검사한다. 5 ms는 PC에서 수신을 기다릴 때 버튼을 확인하는 간격이다. 운영체제 스케줄링, DDS 표본 획득, 소켓 쓰기나 보드 정지 시간까지 보장하지 않는다. 기존 수신 대기 180 ms, 목표 유효시간 200 ms, 보드의 보호와 PI 설정은 유지했다.

**[PC 검사](test_ros2_turn.py)**　SET 승인을 RELEASE 뒤로 미룬 세 경우가 수정 전에는 모두 실패했다. 수정 후 정상 취소만 성공으로 분류했고 FAULT와 단절은 실패로 남았다. 로컬 소켓에서 실제 websocket-client 1.9.0으로 승인의 마지막 바이트를 보류해도 RELEASE를 먼저 받았다. 로컬 ROS 2와 가상 화면을 포함해 136건이 통과했다.

**[두 보드 코드의 PC 검사](../../../03_Firmware/tests/track_183/test_drive_no_restart.py)**　실제 UART 처리 코드에 가상 시간·엔코더를 연결했다. 기동 전과 출력 중 각각 다섯 경우를 재생했다. 연결이 닫히면 관측용 세션에서 결과를 읽었다.

| 입력 | STM32 회신 | ESP32 관측 |
|---|---|---|
| 버튼 해제 요청 | RELEASE | LINK_OK |
| 속도만 갱신 중단 | TARGET_EXPIRED | LINK_ABORTED |
| 제어 WebSocket 닫힘 | FAULT | LINK_UNCONFIRMED · owner_closed |
| 전송 경로 전체 유실 통지 | FAULT | LINK_UNCONFIRMED · transport_lost |
| 양방향 UART 중단 | TARGET_EXPIRED | LINK_UNCONFIRMED · end_timeout |

10건 모두 출력이 꺼진 후 새 소켓에서 이전 속도 요청을 거부했고, 이전 UART BEGIN과 SET을 다시 전달해도 재기동하지 않았다. 6차와 같은 카운트 변화로 END를 먼저 처리하면 RELEASE, 왼쪽 0카운트를 먼저 검사하면 FAULT가 나왔다. 같은 시점에서 왼쪽만 1카운트로 바꾸면 RELEASE였다. 이 세 비교는 모의 입력이며 실제 전송 지연을 복제하지 않았다. TRK183 PC 검사 302건을 통과했다.

### 7차에 취소 요청을 보내지 않은 이유

[실물 7차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_07/README.md)에서 PC는 세션 시작 후 1,167 ms에 이미 OUTPUT_OFF·FAULT를 받았다. 마우스를 놓은 시점은 약 1,533 ms였다. 종료가 진행 중이라 새 SET이나 RELEASE를 보내지 않고 두 정지 표본까지 받았다. 최종 LINK_ABORTED·STOPPED·FAULT는 정상 취소로 인정하지 않는다.

[첫 PI 계산 시점 비교](../../../03_Firmware/tests/track_183/test_drive_no_restart.py)에서 7차의 100 ms 카운트 변화 세 쌍을 적용했다. 모의 시간으로 출력 후 250 ms에 취소하면 255 ms에 RELEASE로 종료했다. 650 ms로 늦추면 300 ms에 feedback으로 먼저 멈추고 END는 없었다. 실제 입력 지연을 재현한 수치는 아니다. TRK183 검사 304건과 ROS 2 검사 136건이 통과했다. 7차까지 정상 취소는 모의 검사에서만 확인했다.

### 8차에서 확인한 주행 중 취소

[8차 원본](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_08/README.md)의 시작 설정에 5초가 들어갔다. PC가 RUN 1건과 SET 33건의 승인을 받은 뒤 사용자가 우회전 도중 버튼을 놓았다. PC는 RELEASE 한 건을 보내고 추가 SET을 보내지 않았다. 해제부터 송신 기록까지 약 4.2 ms, OUTPUT_OFF 수신까지 약 77 ms, LINK_OK·STOPPED·RELEASE 수신까지 약 547 ms였다. 마지막 SET 승인은 해제보다 약 13 ms 빨랐다.

STM32는 1,830 ms 동안 출력했다. 무선 END와 두 종료 회신 번호는 모두 1996993620이었다. 차단 후 100 ms 간격의 두 정지 표본과 추가 PWM 없음을 확인했다. 사용자 관찰도 우회전 후 정지·재출발 없음이었다. 5초 연속 출력과 SET 승인 대기 중 취소는 8차에서 측정하지 않았다. TRK183 PC 검사 306건과 ROS 2 검사 146건이 통과했다.

### 4차에서 종료 보고가 마지막 SET 거절보다 먼저 도착한 경우

PC는 아직 주행 중이라는 화면 정보를 보고 마지막 속도를 보냈다. ESP32가 이 요청을 받았을 때는 이미 STM32가 출력을 끈 상태였다. 종료 회신과 늦은 요청의 거절은 모두 유효하다. PC는 두 정보를 따로 처리해야 한다.

| [Drive.update](ros2_drive.py)에서 받은 순서 | 수정 전 | 수정 후 |
|---|---|---|
| 종료 전 LINK를 보고 SET q=40 송신 | 39번까지 승인됨 | 동일 |
| 같은 세션에서 LINK_STOP·OUTPUT_OFF·TIME_LIMIT 수신 | 추가 송신을 멈춤 | 동일 |
| q=40 거절 | 예외를 내고 정지 증거 수신을 끝냄 | 거절 번호 40을 따로 보존한다. 마지막 승인 번호는 39로 두고 수신만 계속한다. |
| 이후 실물 원본 끝 | 반납 미확인 | 반납 미확인 |
| 모의 장치에서 LINK_OK·STOPPED·TIME_LIMIT와 정지 표본 두 건 수신 | 거절에서 이미 종료 | 좌우 출력·속도 0과 표본 간격 100 ms를 확인한 뒤 완료한다. |

- **적용 조건**　시간 제한을 설정한 주행에서 같은 두 기동 번호·소켓·제어 번호·소유자의 최신 LINK_STOP, 종료 원인 TIME_LIMIT, OUTPUT_OFF 또는 STOPPED, 새 티켓 0을 먼저 받아야 한다. 마지막 SET 한 건의 바로 다음 응답 순번만 허용한다. 다른 시험의 완료·중단 표시는 모두 0이어야 한다.
- **기본 어댑터의 실패 조건**　종료 보고 전의 거절, RUN·RELEASE 거절, 순번 이상이나 중복, 제어권 변경과 연결 단절은 오류다. 시간 제한이 있는 우회전 창에는 아래 10차 처리도 적용한다. 마지막 SET을 재전송하지 않는다. 거절 뒤에도 정상 반납 증거가 없으면 성공으로 기록하지 않는다.
- **검증**　[기록 재생과 실패 조건 검사](test_ros2_end.py)에서 4차 기록의 RUN과 SET 39건은 바이트 단위로 일치했다. 기존 PC `79e5f725`는 q=40 거절에서 예외가 발생했다. 수정판은 원본 끝에서 `closing=True`, `finished=False`였다. [두 보드 모의 검사](../../../03_Firmware/tests/track_183/test_drive_off_order.py)는 실제 ESP32 수신 함수로 마지막 SET을 거절하고 파이썬의 수정된 수신 처리로 LINK_OK까지 확인한다. 5차 `turn.jsonl`에는 거절 없이 정상 반납한 경우가 기록됐다.

### 10차에서 마지막 SET 거절이 종료 보고보다 먼저 도착한 경우

[10차 기록](../../../assets/logs/sensor_design/2027-01-01_drive_refactor/ros2_turn_10/README.md)에서 ESP32는 STM32의 OUTPUT_OFF를 받고 14 ms 뒤에 들어온 SET q=39를 거절했다. PC는 다음 주기 보고인 LINK_STOP을 받기 전에 거절을 받았다. 기존 PC는 RELEASE q=40을 한 번 보낸 직후 연결을 닫아서 이후의 정지와 제어권 반납을 확인할 수 없었다.

[우회전 창과 통합 수동 조작기가 공유하는 실행 함수](ros2_turn.py)에서 시간 제한을 설정하고 제어 연결을 유지하는 경우에만 `observe_rejected_stop`을 켠다. 속도 0 인계와 제어 연결 종료 시험은 기존 동작을 유지한다.

1. [Drive._ack](ros2_drive.py)는 직전 상태에서 속도 목표 적용 순번을 확인했고 마지막 SET의 거절이 예상 순번으로 왔을 때만 수신을 이어간다. 거절 번호는 승인 번호와 따로 기록한다. 첫 SET 거절은 여전히 오류다.
2. PC는 즉시 RELEASE를 한 번 보내고 차단 안내를 표시한다. 추가 SET·재시도·재연결은 없다. ESP32가 이미 입력을 닫아 이 RELEASE도 거절할 수 있다. 이때 같은 세션의 해당 순번 거절 한 건만 별도로 기록한다. 두 거절 모두 정지를 증명하지 않는다.
3. [Drive._check_rejected_stop](ros2_drive.py)은 같은 세션에서 유효한 LINK_STOP과 TIME_LIMIT를 먼저 요구한다. 새 티켓은 0이어야 하며 종료 중 접수·적용 순번은 바뀌면 안 된다. 이후 LINK_OK·STOPPED·TIME_LIMIT, 좌우 PWM·CPS 0, 100 ms 간격의 정지 표본과 마지막 시각이 일치해야 반납 완료로 처리한다. 원인이 달라지거나 기존 수신 기한 안에 증거가 모이지 않으면 완료로 기록하지 않는다.

[원본 재생](test_ros2_end.py)에서 RELEASE까지 송신한 내용이 10차와 모두 일치했다. 원본에는 RELEASE 응답과 LINK_OK가 없어 결과는 미확인이다. [두 보드 모의 검사](../../../03_Firmware/tests/track_183/test_drive_off_order.py)에서는 ESP32가 RELEASE까지 거절한 뒤 정상 정지 보고가 오는 순서를 추가로 검증했다. 두 보드 펌웨어, 송신 주기, 제한시간은 그대로다.

### 11차에서 마지막 SET이 승인된 경우

[수정한 PC의 실물 기록](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_11/README.md)에서 ESP32는 OUTPUT_OFF 수신 33 ms 전에 마지막 SET을 받았다. PC가 37건의 속도 요청 승인을 모두 받았고 마지막 승인 1 ms 뒤 LINK_STOP, 그로부터 540 ms 뒤 LINK_OK·STOPPED·TIME_LIMIT를 받았다. 승인된 요청의 정상 반납을 확인했다. 11차에서는 거절 후 반납을 기다리는 처리가 실행되지 않았다.

### 12차에서 SET과 RELEASE 거절 뒤 반납을 확인한 경우

[통합 창 우회전 실물 기록](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_12/README.md)에서 ESP32는 OUTPUT_OFF를 받고 29 ms 후 마지막 SET을 거절했다. PC는 q=40 거절 직후 RELEASE q=41 한 건을 보냈다. 이 요청도 거절됐지만 같은 세션을 유지해 첫 거절 391 ms 후 LINK_OK·STOPPED·TIME_LIMIT를 받았다. 출력은 2,000 ms에 종료됐고 추가 SET은 없었다. 10차 자체의 미확인 판정은 유지한다.

### 13차에서 ESP32 승인과 STM32 접수 순번이 다른 경우

[통합 창 좌회전 기록](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_13/README.md)에서 ESP32가 속도 목표 38번까지 승인했다. STM32가 OUTPUT_OFF와 STOPPED에 실어 보낸 마지막 접수 순번은 37번, 마지막 적용 순번은 36번이었다. 각 단계의 마지막 순번을 따로 읽어야 한다. 38번이 STM32에 도착했는지는 확인할 수 없다. 모든 목표는 좌 −500·우 +500 CPS로 같았고 2초 출력 뒤 PC에서 LINK_OK·STOPPED·TIME_LIMIT를 받았다.

### 14차에서 전진 요청을 모두 승인한 경우

[통합 창 전진 기록](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_forward_14/README.md)에서는 목표 +500 / +500 CPS 요청 43건을 ESP32가 모두 승인했고 STM32의 종료 회신에 마지막 접수 43번과 적용 41번이 남았다. PC가 LINK_STOP·OUTPUT_OFF를 받고 552 ms 뒤 LINK_OK·STOPPED·TIME_LIMIT를 확인했다. 요청 처리와 별개로 실제 속도는 후반에도 목표보다 높았다.

### 15차에서 후진 요청을 모두 승인한 경우

[통합 창 후진 기록](../../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_reverse_15/README.md)에서 양쪽 −500 CPS로 37건을 보냈고 모두 승인됐다. STM32의 마지막 접수 순번은 37번, 적용 순번은 36번이었다. PC가 LINK_STOP·OUTPUT_OFF를 받고 416 ms 뒤 LINK_OK·STOPPED·TIME_LIMIT를 확인했다. 전압 하강 중 수집 파일이 나뉜 시점은 이 회신 이후다.

### RUN 응답 전에 도착하는 화면 정보

ESP32의 [주기 상태 전송](../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L859-L896)과 [요청별 응답](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L124-L136)은 따로 온다. PC가 시작을 요청한 직후에도 ESP32가 이미 보낸 대기 정보가 도착할 수 있다.

| 순서 | 수정한 [PC 어댑터](ros2_drive.py)의 처리 |
|---|---|
| 새 0 표본으로 RUN 1번 송신 | 한 번만 신청한다. 아직 속도 목표를 보내지 않는다. |
| 첫 응답 전 같은 연결의 WAIT | 두 기동 번호와 세션이 같고 유효한 DV1 상태이며 소유자·선택·PWM·CPS가 모두 0인 대기만 허용한다. 시작 티켓이 있어도 다시 쓰지 않는다. |
| 첫 응답 또는 OPENING 등 다른 단계 관찰 | 이후 WAIT는 다시 중단 사유다. 승인 거절이나 연결 변경도 종료한다. |
| RUN 승인과 본인 소유 LINK, 새 티켓 확보 | 버튼이 눌려 있으면 새 ROS 표본으로 SET을 보낸다. 놓으면 종료를 요청한다. |

추가 WAIT를 받아들이는 구간은 RUN 생성부터 PC 단조 시계로 180 ms 미만이다. 우회전 창의 기존 소켓 수신 제한을 기준으로 삼았다. WAIT를 더 받아도 이 구간이 늘지 않는다. STM32의 20 ms 적용 기한과 200 ms 목표 유효시간은 유지한다. [속도 0 인계](ros2_zero.py)도 같은 검사를 사용하고 좌우 0만 허용한다.

실물 수신 네 건을 PC에서 재생했다. 기존판은 두 번째 WAIT에서 취소했다. 수정판은 그 뒤에 모의 승인과 LINK를 붙인 경우에만 첫 SET을 보냈다. 거절과 단절에서는 SET이 없었다. PC가 받은 실물 메시지는 두 번째 WAIT까지이며 이후 응답은 모의 입력이다.

### 실물 조작과 PC 검사 범위

[우회전 전용 PC 창](ros2_turn.py)은 [속도 0 인계 창](ros2_zero.py)과 따로 실행한다. 두 창은 [로컬 ROS 2 발행·수신](ros2_local.py)과 `Drive` 어댑터를 함께 쓴다. 기존 인계 경로는 여전히 0만 허용한다. 두 보드 펌웨어에는 변경이 없다.

- **조건**　새 USB·Wi-Fi 기록에서 같은 두 보드의 MATCH·DISARMED, 양쪽 전압 유효, 정지 표본이 2초간 이어져야 버튼이 활성화된다. 새로 누를 때 연결과 상태를 다시 검사한다. 전원과 방호, 실제 정지 확인은 조작자 담당이다.
- **입력**　누르고 있는 동안 전용 토픽의 첫 TwistStamped는 0이다. 이후 새 시각이 있는 z축 각속도 −0.39 rad/s만 전달한다. 현재 변환값은 좌 +500·우 −500 CPS다. 설정 전문과 전송 직전 목표를 다시 검사한다. 기동 15% 250 ms, 상한 18%, FF 15%, Kp 0.1, Ki 0.2, 기존 적분 한계다. STM32 출력 시간은 기본 2초이고 우회전 창을 열 때만 `--seconds 5`로 5초를 선택할 수 있다. 창에 표시한 시간과 RUN 설정을 대조한다. 기동 후 속도 0 판정과 명령 유효시간은 유지한다.
- **종료**　마우스를 놓거나 포인터가 버튼을 벗어나거나 창 포커스가 사라지면 새 목표를 중지하고 종료를 요청한다. 누른 시점부터 PC 입력 유지 상한은 기본 3.5초, 5초 선택 시 6.5초다. 정지 확인을 기다리는 전체 기한은 각각 4.5초와 7.5초다. 한 번 시작하면 다시 활성화하지 않는다. 연결 단절 때는 RELEASE 도착을 보장할 수 없다. 실제 정지는 보드 회신과 엔코더·출력, 조작자의 관찰로 확인한다.
- **기록**　통합 기록기의 `raw.bin`·`wire.jsonl`과 같은 폴더에 `turn.jsonl`이 생긴다. 누른 시점, 선택 시간, 설정 전문, 실제 ROS 표본, WebSocket 송수신과 종료 결과를 대조한다. `--operator`를 생략하면 ROS와 로봇에 연결하지 않는다.
- **PC 검사**　[test_ros2_turn.py](test_ros2_turn.py), [test_ros2_zero.py](test_ros2_zero.py), [test_ros2_drive.py](test_ros2_drive.py), [test_ros2_end.py](test_ros2_end.py) 167건 통과. 전용 로컬 DDS 도메인에서 `TMR_LOCAL_DDS_TEST=1`, 별도 Xvfb 화면에서 `TMR_TEST_XVFB=1`을 사용했다. 이 검사의 WebSocket 상대는 PC 모형이다.
- **두 보드 모의 검사**　[주행](../../../03_Firmware/tests/track_183/test_drive_runtime.py), [승인 직후 표본](../../../03_Firmware/tests/track_183/test_drive_arm_edge.py), [0 인계](../../../03_Firmware/tests/track_183/test_zero_handoff.py) 합계 67건 통과. 추가 WAIT 뒤 양쪽 반대 방향 출력 2초, TIME_LIMIT·STOPPED·LINK_OK를 확인했다. 추가 WAIT가 실물 3차에서는 반복되지 않아 이 순서의 복구는 모의 검사에서만 확인했다.

5초 선택을 [두 보드의 주행 모형](../../../03_Firmware/tests/track_183/test_drive_runtime.py)에서 확인했다. 같은 설정에서 5초 시간 종료와 약 2.5초 시점의 수동 취소를 각각 검증했다. 취소 후에는 같은 END 번호의 OUTPUT_OFF·STOPPED와 LINK_OK·RELEASE를 확인했다. 이 결과는 PC에서 재생한 입력에 해당한다.

### 조작 중 ROS 2 제어 연결이 사라지는 경우

[우회전 조작창](ros2_turn.py)의 `--drop-control`은 기본으로 꺼져 있다. 별도 선택했을 때도 2초 상한에서만 허용한다. 사용자가 누르기 전에는 접속하지 않는다. 좌 +500·우 −500 CPS와 기존 보드 보호를 유지한다.

1. 같은 기동과 제어권에서 양쪽 PWM·속도 부호가 우회전 방향이고 STM 상태와 제어 화면의 값과 시각이 일치하는지 본다. 실제 적용 순번이 있고 100 ms 간격으로 두 번 확인돼야 한다.
2. 먼저 버튼을 놓으면 기존 취소로 처리한다. 두 표본이 확인될 때도 누르는 중이면 PC가 해당 제어 소켓만 닫고 그 시각과 두 표본 번호를 저장한다. 이 경로에서는 RELEASE, 재접속, 목표 재전송이 없다. 창의 ‘정지 미확인’은 회신을 받을 소켓이 닫혔음을 알린다.
3. 별도 USB와 무선 기록으로 마지막 속도 적용, STM32의 출력 종료 사유, 양쪽 정지와 추가 PWM 유무를 확인한다. 제어권을 잃은 소켓의 정상 반납으로 집계하지 않는다. 무선망 전체 유실과 UART 단절, 재접속 후 이전 요청의 거부는 각각 다른 조건이다.

[PC 시험](test_ros2_turn.py)에서 중복 표본, 방향이나 제어권 불일치, 조기 해제, 로컬 소켓 종료와 가상 조작창을 확인한다. [보드 모의 검사](../../../03_Firmware/tests/track_183/test_drive_no_restart.py)에서는 제어 세션을 새로 열어 이전 명령이 거부되는지 별도로 확인한다.

[9차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_09/README.md)에서 두 표본 확인 뒤 제어 소켓을 닫았다. 조작창은 정지 미확인으로 끝났고 독립 기록에서 STM32 cancel, ESP32의 OUTPUT_OFF·STOPPED와 추가 PWM 없음을 확인했다. PC 검사 167건과 두 보드 모의 유실 검사 15건이 통과했다. 실물에서 전체 네트워크나 UART를 끊지 않았다.
