# ROOM-02 · Nav2 목표 하나에 DV1 제어권 한 번

> **변경 전 기록**　이 문서의 주행과 아래 네 가지 조건의 재실행 절차는 `e31595ec` 기준이다. 이후 ROS 2 지면에서 시험 거리 제한을 해제했다. 최신 소스의 60 cm 실행 절차와 결과는 [수정 후 두 기록](../2027-01-02_nav2_travel/README.md)에 있다.

[네 가지 종료 경로 비교](compare.html) · [기준 기록 요약](summary.json) · [재확인 요약](recheck/summary.json) · [기준 원본 120개](evidence.sha256) · [재확인 원본 120개](recheck/evidence.sha256)

**현재 DV1에서 60 cm 연속 직진은 약 18 cm 지점에서 멈춘다.** PC에서 두 보드의 C 코드를 실행하니 두 번 모두 왼쪽 엔코더 2,101카운트에서 STM32의 거리 제한이 작동했다. 15 cm 목표에서는 두 번 모두 도착했다. 실제 보드 연결과 펌웨어 변경은 없었다.

## 무엇을 확인했나

| 조건과 원본 | Nav2 결과 | STM32 종료 사유 | Gazebo 이동 거리, 기준 / 재확인 | 제어권 해제 |
|---|---|---|---:|---|
| [15 cm 도착](arrive/session.json) | 성공 4 | RELEASE | 121.08 / 122.33 mm | 두 번 확인 |
| [60 cm 목표에서 2초 뒤 취소](cancel/session.json) | 취소 5 | RELEASE | 55.64 / 55.25 mm | 두 번 확인 |
| [60 cm 목표에서 진행 실패 유도](progress/run.json) | 중단 6, 오류 105 | RELEASE | 58.25 / 58.02 mm | 두 번 확인 |
| [60 cm 목표에서 거리 제한](distance/session.json) | 보호 정지 후 취소 5 | FAULT, 내부 사유 distance | 180.06 / 179.62 mm | 두 번 확인 |

- 도착 허용 반경 30 mm와 방향 오차 0.12 rad를 적용했다. 15 cm 목표에서 정지 위치와 목표의 차이는 Gazebo 기준 28.94 / 27.68 mm, AMCL 추정 기준 27.96 / 27.01 mm였다. 목표 승인부터 결과까지 3.537 / 3.572초가 걸렸다.
- 취소는 목표 전송 2초 뒤에 요청했다. 취소 직전 속도를 0.2초·1.5초·2.7초 뒤에 다시 넣었고 세 번 모두 가상 차체로 향하는 출력이 0이었다. 별도 모의 입력에서는 전진 → 속도 0 유지 → 전진에 제어권 한 번만 사용했다.
- 기본 모의 진행 판정은 10초 안에 20 cm다. [실패 재현 한정 설정](progress/precise_30mm.yaml)에서는 STM32 거리 제한보다 먼저 Nav2가 실패하도록 2초 안에 50 cm를 요구했다. 이때도 PC가 RELEASE를 한 번만 보냈다.
- 기준 기록은 구현 도중 확보했다. 종료 회신 조건과 검사를 보강한 구현 `0cef404d`로 네 조건을 재실행했다. 두 묶음 모두 같은 [판독기](../../../../05_ROS2_Integration/bench/nav2_first_goal/analyze_nav2_session.py)로 대조했다. 각 묶음의 종료 이후 Gazebo 수신 359 / 361건에서 이동 명령은 0건이었다.

## 60 cm에서 거리 제한이 먼저 걸리는 이유

[이전 60 cm 비교](../2027-01-02_nav2_dv1_loop/README.md)에는 속도 환산과 500 CPS 상한을 적용했다. 이번에는 [STM32 이동 감시](../../../../03_Firmware/stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L109-L151)도 거친다. 이 경로는 각 궤도의 기준점 대비 카운트 차이를 [공용 함수](../../../../03_Firmware/shared/air48.h#L42-L61)에서 검사한다. 어느 한쪽이라도 절댓값이 2,100 이상이면 출력을 끈다. 직진 환산값은 `2,100 × 0.08651282 ≈ 181.68 mm`다. 차체가 이동한 경로 길이와 궤도별 엔코더 환산 거리는 다를 수 있다.

기준 기록에서 목표 승인 후 4.885초에 STM32가 출력을 껐다. 마지막 SET은 ESP32가 97번까지 받았고 STM32는 96번까지 접수하고 적용했다. PC는 4.932초에 Nav2 취소를 요청했다. STM32의 정지 회신은 5.180초, PC의 `LINK_ABORTED` 확인은 5.230초였다. 제어 연결 종료 뒤 5.280초에 별도 관찰 연결에서 `WAIT · owner=0`을 확인했다. 따라서 [요약](summary.json)의 `cut_ms`는 PC의 취소 또는 결과 시각이고 `off_ms`는 STM32 출력 차단 시각이다. 두 시각은 상황에 따라 순서가 바뀐다.

## 범위와 한계

1. [실행기](../../../../05_ROS2_Integration/bench/nav2_first_goal/goal60.py)가 Nav2 목표 승인 뒤 UUID로 [세션](../../../../05_ROS2_Integration/bench/nav2_first_goal/nav2_goal_session.py)을 시작한다. 별도 새 속도 0으로 RUN을 요청하고, 주행 중에는 해당 목표의 최신 입력만 사용한다. 취소 시에는 PC의 추가 입력을 잠그고 RELEASE를 요청한 뒤 Nav2 취소 응답을 기다린다.
2. [PC 모의 보드](../../../../03_Firmware/tests/track_183/test_nav2_session.py)는 5 ms 간격으로 동작하고 PC는 50 ms 주기로 상태를 읽는다. 지면 PI, 기동 15%·250 ms, 상한 18%, FF 15%, Kp 0.1, Ki 0.2, 좌우 최대 500 CPS다. PC 시험 시간 상한은 20초다. WebSocket 메시지와 UART 프레임은 프로세스 안에서 전달한다. 실제 Wi-Fi와 UART 지연을 측정하지 않았다.
3. 가상 엔코더는 STM32 적용 순번에 해당하는 목표 속도를 적분한다. Gazebo에는 속도 입력이 올 때 적용 순번과 PWM 부호가 일치하는 목표만 환산해 전달한다. 입력 0과 종료는 즉시 0을 전달한다. Nav2는 이동한 Gazebo의 스캔과 오도메트리를 받는다. 엔코더는 독립 모형이고 PWM 크기·궤도 부하·미끄러짐·실물 제동 거리는 재현하지 않는다.
4. 정지 표본 두 개의 간격 100 ms, 양쪽 출력·속도 0, 종료 사유, 제어권 해제를 각각 확인했다. 정상 반납은 `LINK_OK`, 보호 정지는 `LINK_ABORTED`로 구분했다. 모의 거리 제한에 도달하면 재시작하지 않는다. 실물 Nav2 연결 전에는 기존 시험 거리 제한과 일반 목표 주행에 필요한 이동 한도의 적용 범위를 결정해야 한다.

## 다시 확인하기

프로젝트 폴더에서 ROS 2 Jazzy 환경을 사용한다. 아래 명령은 저장된 원본만 읽는다.

```bash
source /opt/ros/jazzy/setup.bash
bench=05_ROS2_Integration/bench
nav="$bench/nav2_first_goal"
data=assets/logs/sensor_design/2027-01-02_nav2_session
for root in "$data" "$data/recheck"
do
  (cd "$root" && sha256sum --quiet -c evidence.sha256)
  python3 -B "$nav/analyze_nav2_session.py" "$root" | cmp "$root/summary.json" -
done
```

아래는 PC 회귀 검사 91건과 모의 보드 검사 31건이다. 실제 장치를 열지 않는다.

```bash
python3 -B -m pytest -q -p no:cacheprovider "$nav"/test_{nav2_goal_session,nav2_session_evidence,goal60,dv1_loop,ros2_drive,drive_session,ros2_start}.py
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183/test_{nav2_session,nav2_dv1,drive_no_restart}.py -k 'not room02'
```

다음은 로컬 DDS와 Gazebo에서 네 조건을 새로 실행할 때만 쓴다. 새 경로에 저장하며 첫 실패에서 멈춘다.

```bash
(
  set -e
  export TMR_GZ_SESSION_DIR="$(mktemp -d)"
  echo "$TMR_GZ_SESSION_DIR"
  domain=98
  for trial in arrive cancel progress distance
  do
    domain=$((domain+1))
    TMR_GZ_SESSION_CASE="$trial" ROS_DOMAIN_ID="$domain" \
      python3 -B "$bench/encoder_odom/local_dds.py" python3 -B -m pytest -qs \
      -p no:cacheprovider 03_Firmware/tests/track_183/test_nav2_session.py::test_room02
  done
  (cd "$TMR_GZ_SESSION_DIR" && find arrive cancel progress distance -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > evidence.sha256)
  python3 -B "$nav/analyze_nav2_session.py" "$TMR_GZ_SESSION_DIR"
)
```
