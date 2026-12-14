# SENSOR-LINK-31 · Nav2 입력을 기존 로봇 명령으로 바꾸기

[속도와 좌우 방향을 직접 비교하기](compare.html) · [기록별 수치](results/metrics.json) · [모의 수신 결과](results/arrival/native.csv) · [30회차 원본](../2026-12-14_sensor_link_30/README.md)

**PC 결과**　저장된 7회 주행에서 이동 입력 844개를 받아 530개의 일반 CMD로 변환했다. ESP32 제어 모듈과 STM32 UART·PWM 코드가 전부 처리했다. 취소 6회와 도착 1회 모두 해제 후 좌우 출력이 0이었다. 실제 보드나 Wi-Fi에 전송하지 않았다.

**실물 적용 전 과제**　입력 범위 안에서도 이론상 궤도 방향과 기존 PWM 부호가 다를 수 있다. 아래 조합은 이번 PC 변환기가 차단한다. 저장된 844개 이동 입력에는 이 문제가 없었다.

![같은 좌회전 요청에서 왼쪽 목표 속도와 PWM 부호가 달라지는 예](directions.png)

## 왜 왼쪽만 반대로 나올까?

Nav2의 `linear.x`(m/s), `angular.z`(rad/s)를 각각 1,000배 한 뒤 가장 가까운 정수로 바꾼다. 정확히 절반이면 0에서 먼 쪽으로 반올림한다. 기존 ESP32가 받는 값은 `vx_mmps`와 `w_mradps`다. 양의 회전은 좌회전이다.

| 계산 | 왼쪽 | 오른쪽 |
| --- | ---: | ---: |
| 요청 60 mm/s, 390 mrad/s. 궤도 중심 간격 233 mm로 계산한 속도 | +14.565 mm/s | +105.435 mm/s |
| STM32가 계산한 정규화 값 | −180 | +1,380 |
| 상한 반영 후 모의 타이머에 적용한 PWM | **−19‰** | **+150‰** |

- [기하 모델](../../../../05_ROS2_Integration/bench/encoder_odom/wheel_odom.py)에서 분리한 속도는 `v ± 0.1165 × w`다. 여기서 v는 mm/s, w는 mrad/s다.
- [기존 혼합식](../../../../03_Firmware/stm32_uart_mvp/Core/Src/drive_command_mapper.c)은 `10v ± 2w`로 계산해서 회전 성분을 상대적으로 더 크게 반영한다. 양쪽 중 큰 절댓값이 1,000을 넘으면 함께 축소한다. 일반 주행 상한 150‰, 제자리 회전 200‰다. 직진에만 왼쪽 전진 0.96·후진 0.93을 반영한다.
- [PC 조합 검사](results/sweep.json)는 정수 v −100~100, w −390~390의 156,981개 조합을 저장된 C 코드와 대조했다. 그중 24,304개에서 한쪽 부호가 달랐다. 실제 발생 확률을 뜻하지 않는다. 한쪽만 0으로 잘리는 2,344개, 입력이 있는데 양쪽 모두 0이 되는 4개도 확인했다.
- [PC 후보](bridge.py)는 반올림 전후의 목표 방향과 PWM 부호를 확인한다. 반대 방향, 양쪽 출력 소실, 허용 범위 초과, 잘못된 축, 오래된 입력은 보류 중인 값을 버리고 DISARM으로 끝낸다. 한쪽만 0인 경우는 부호 반전과 별도로 남겨 둔다. PWM과 실측 속도의 관계, 마찰·밀림은 이 검사로 확정할 수 없다.

## 명령이 이동하는 순서

| 단계 | 동작과 근거 |
| --- | --- |
| Nav2 기록 | 30회차 최종 명령 1,481개를 PC 단조 시계의 상대 밀리초로 재생했다. 시뮬레이터 시간과 구분했다. [도착 구간 변환표](results/arrival/conversion.csv) |
| PC | 한 시험에 한 목표를 사용한다. 초기 ARM·0·확인 절차는 모의 수신기에서만 구성한다. 새 값이 들어온 경우에만 80 ms 간격으로 최신 값 하나를 사용한다. 취소·첫 정지 입력은 대기 없이 DISARM으로 처리한다. 해제 후 재개하지 않는다. |
| ESP32 | [기존 화면과 접수 규칙](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c)의 CMD 최소 간격 50 ms, 화면 목표 80 ms를 참고했다. 844개 입력에서 이웃한 두 값의 간격이 50 ms 미만인 경우가 106번 있었다. 실제 거부 횟수로 해석할 수 없다. |
| 제어권 | [ESP32 제어 규격](../../../../03_Firmware/esp32_wifi_link/main/wifi_control_contract.h)은 ±100 mm/s와 ±500 mrad/s를 허용한다. PC는 30회차 상한 ±100과 ±390을 유지한다. 한 번 쓰는 티켓 150 ms, 큐 50 ms, ACK 150 ms, 첫 CMD 250 ms, 갱신 200 ms, TEL 250 ms다. [상태 정의](../../../../03_Firmware/esp32_wifi_link/main/wifi_control_state.h) |
| STM32 | ESP32가 생성한 UART 바이트를 [프로토콜](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)에 주입해 응답, 순번, 적용된 PWM과 가상 타이머 값을 대조했다. 일반 CMD에 거리 목표를 섞지 않았다. |

| 저장 기록 | 이동 입력 | 선택한 CMD | 최대 입력 나이 | 마지막 이동 CMD 후 해제까지 |
| --- | ---: | ---: | ---: | ---: |
| [취소 1](results/first/conversion.csv) | 57 | 36 | 41 ms | 10 ms |
| [취소 2](results/phase28/conversion.csv) | 58 | 37 | 41 ms | 7 ms |
| [취소 3](results/phase16/conversion.csv) | 72 | 45 | 42 ms | 50 ms |
| [취소 4](results/phase04/conversion.csv) | 101 | 63 | 50 ms | 44 ms |
| [취소 5](results/phase30/conversion.csv) | 129 | 81 | 41 ms | 41 ms |
| [취소 6](results/phase22/conversion.csv) | 158 | 99 | 41 ms | 39 ms |
| [도착](results/arrival/conversion.csv) | 269 | 169 | 41 ms | 8 ms |

마지막 열은 취소를 기다리며 이미 지난 시간을 포함한다. 취소 결정과 해제 요청은 같은 모의 시각에 처리했다. 저장 데이터를 재생했으므로 80 ms로 바꾼 이후의 실제 추종 오차는 알 수 없다.

## 통신을 끊어 본 결과

모든 시각은 마지막 이동 명령이 모의 수신기에 들어온 때를 기준으로 한다. 실제 제동 시간과는 구분한다.

| 조건 | 관측 결과 |
| --- | --- |
| [Nav2 입력만 중단](results/faults/nav_silence.csv) | PC 후보에서 임의로 둔 150 ms 만료 시점에 DISARM. 이전 값을 다시 보내지 않았다. |
| [기존 연결 종료 통보](results/faults/owner_closed.csv) | 5 ms 시점에 종료 이벤트를 넣자 그 시점에 해제했다. 연결 끊김을 감지하는 데 걸린 시간은 별도다. |
| [PC 무응답](results/faults/pc_silent.csv) | ESP32가 199 ms까지 이전 상태를 유지했고 200 ms에 DISARM을 보냈다. |
| [UART 양방향 유실](results/faults/uart_lost.csv) | 마지막 TEL이 명령보다 50 ms 앞서서 TEL 250 ms와 입력 200 ms가 동시에 만료됐다. 실제 코드 순서대로 TEL 만료가 먼저 기록됐다. 해제 요청이 유실돼도 STM32는 299 ms 뒤 출력 유지, 300 ms에 `CMD_TIMEOUT`과 출력 0, ESP32는 확인 불가로 BLOCKED였다. |
| 재연결 모사 | 정상 해제 후 다른 세션에서 소진된 티켓은 거부됐다. 새 시험 티켓과 옛 제어 번호의 조합도 거부했고 새 UART 전송은 없었다. |

## 검증 범위와 재현

[모의 수신기](receiver.c)와 [실행기](native.py)는 저장된 제어 C 모듈을 PC용 임시 실행 파일에 연결한다. 세션과 티켓 발급, 시간과 HAL·인터럽트, UART 전달을 모사했다. STM32의 ACK와 TEL을 읽어 ESP32 제어기에 반환한다. 티켓은 매번 즉시 발급하고 ARM과 0을 확인한 상태에서 재생한다. 전자 회로의 지연은 반영하지 않고 HAL 대기는 별도 누적했다. 실제 네트워크, 태스크 경합, 센서 부하, 재접속, 주행, MCU 빌드와 플래시는 미검증이다.

ROS 2 Jazzy를 불러온 프로젝트 루트에서 실행한다. 마지막 두 명령은 브라우저용 화면 생성과 오프라인 Chrome 검사다.

```bash
d=assets/logs/sensor_design/2026-12-14_sensor_link_31
python3 "$d/replay.py" "$(mktemp -d)/results"
python3 "$d/test_bridge.py"
python3 "$d/sweep.py"
python3 "$d/viewer.py"
python3 "$d/test_view.py"
```

[입력 해시](inputs.sha256) · [변환 검사 17개](results/tests.log) · [기존 ESP32 PC 검사](results/esp_checks.json) · [회전·후진·상한 경계](results/vectors.csv) · [화면 검사](results/view.log) · [결과 해시](evidence.sha256)

**다음**　기존 실물 주행 기록에서 좌우 PWM과 엔코더 속도, 자이로 회전 속도를 맞춰 본다. 방향 충돌 구간과 저속에서 한쪽 출력이 사라지는 구간을 포함해 PC에서 변환 후보를 비교한다. 실물 속도와 정지 여유, 신발장 단차 경계는 미확인이다.
