# SENSOR-LINK 133 · 직진 PI의 시간과 속도를 한 화면에서 설정하기

[PC 화면 미리보기](../../../assets/logs/sensor_design/2026-12-20_sensor_link_133/preview.png) · [검사 결과](../../../assets/logs/sensor_design/2026-12-20_sensor_link_133/README.md)

설치 후에는 장소와 양쪽 목표 속도, 최대 구동 시간을 고른다. 카운트 한도는 비워 두면 자동으로 정해진다. 더 짧게 제한하려면 1부터 해당 칸의 숫자까지 정수로 입력한다. 한쪽이라도 출발 이후 증가량이 그 값에 도달하면 두 궤도를 멈추고 중단 사유를 남긴다.

| 최대 구동 시간 | 300 CPS | 400 CPS | 500 CPS | 보정 기록 상한 |
|---|---:|---:|---:|---:|
| 2초 | 1,100 | 1,100 | 1,100 | 17회 |
| 5초 | 1,600 | 2,100 | 2,600 | 47회 |

**5초 한도는 시험용으로 정한 값이다.** 예를 들어 400 CPS를 5초 유지하면 한쪽에서 2,000카운트가 예상된다. 여기에 100을 더해 2,100을 상한으로 잡았다. 실제 이동 거리, 정지 거리, 필요한 공간은 미검증이다. 기존 2초 시험의 공간 조건을 그대로 적용할 수 없다. 장소 선택은 기록용이며 설정 한도를 바꾸지 않는다.

## 어디서 바꾸는가

- **시험할 때** 화면에서 위 조합과 카운트 한도를 선택한다. 조합을 바꿀 때마다 두 보드를 빌드할 필요가 없다. 준비를 누르면 그 시험의 설정은 고정된다.
- **선택지를 개발할 때** [ground_pi.def](../../shared/ground_pi.def)에 허용한 속도와 기본 출력, 시간과 카운트 계산식을 관리한다. 첫 번째 열의 단위는 각각 CPS와 초다. 예를 들어 `GROUND_SPEED(400, 79098)`은 PI 보정의 기준 79.098‰를 뜻한다. 출발 출력은 공통 90‰다. `GROUND_TIME(5, 100, 5)`는 5초에서 한도 = 100 + 5 × 목표 CPS라는 뜻이다. 설정표를 변경하면 두 보드를 다시 빌드해야 한다.
- **보호 조건** 최대 구동 시간 5초, 최대 목표 500 CPS, 최대 2,600카운트는 설정표와 별개로 검사한다. PWM 상한 100‰, 좌우 증가량 차이 100카운트, 속도 1,000 CPS, 입력 해제와 통신·엔코더 이상 시 중단 조건은 유지했다.

## 함수와 데이터 흐름

| 위치와 함수 | 연결과 역할 |
|---|---|
| [공통 설정과 명령 형식](../../shared/ground_pi.h) | 두 보드가 같은 설정표를 포함한다. `ground_count_limit`이 허용 상한을 계산하고 `ground_valid`가 선택값을 검사한다. `ground_prefix`는 시간·속도·한도를 순서대로 읽는다. |
| [ESP32 화면의 plan과 controls](../../esp32_wifi_link/main/wifi_link_main.c#L331) | 설정표로 메뉴를 만들고 자동 한도와 실제 요청을 표시한다. 누락, 범위 초과, 소수, 음수 입력은 준비할 수 없다. 준비 시 복사한 한 조합만 W 입력에서 전송한다. |
| [ESP32의 pv_parse](../../esp32_wifi_link/main/wifi_link_main.c#L4562) → [dp_step](../../esp32_wifi_link/main/wifi_link_main.c#L4157) | 브라우저 요청을 다시 검사해 소유 세션에 보관한다. 선택·시작·유지 명령마다 같은 조건을 붙인다. 400 CPS, 5초, 한도 2,100의 UART 접두부는 `G5,400,2100,`이다. 예전 `BV,GROUND2`와 `G,2,400,` 형식은 거절한다. |
| [STM32의 preview_intercept](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1588) → [preview_message](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1512) | 첫 선택에서만 설정을 저장한다. 허용 범위를 벗어나거나 실행 중 한 항목이라도 달라지면 거절한다. 불완전한 유지 명령을 비교하는 [check_keep_prefix](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1387)도 같은 설정을 쓴다. |
| [STM32의 base_milli](../../stm32_uart_mvp/Core/Src/speed_controller.c#L23) → [predict_trial_state](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1255) | 목표별 기본 출력을 설정표에서 읽어 기존 PI 계산에 사용한다. 출발 및 보정 중 [check_ground_limits](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1216)가 카운트와 좌우 차이, 속도를 검사한다. |
| [STM32의 apply_motor_output](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1406) | 첫 PWM 출력 시점부터 시간을 센다. 실제 출력 직전에도 선택한 기한을 검사한다. 유지 요청이 들어와도 시작 시각을 갱신하지 않는다. |
| [ESP32의 accept_speed_report](../../esp32_wifi_link/main/wifi_link_main.c#L4248) → [pv_snapshot](../../esp32_wifi_link/main/wifi_link_main.c#L4716) → [PC 판독기](../../../05_ROS2_Integration/bench/nav2_first_goal/ground119.py#L54) | 보정 시각과 개수, 명령과 응답의 설정 일치를 검사한다. 화면 133의 JSON·CSV에 목표, 시간, 한도가 남는다. 이전 119·125·130 화면은 당시 2초 규칙으로 읽는다. |

첫 보정은 300 ms 이후다. 100 ms 간격이면 2초에서 17회, 5초에서 47회까지 가능하다. 마지막 보정은 종료 직전 120 ms 안에 있어야 한다. 횟수를 채우기 위해 구동을 늘리지 않는다. 시간 만료보다 보호 조건이 우선한다. 정지 확인은 별도이며 응답을 검증하지 못하면 미확인 상태를 유지한다.

## PC에서 재검사

프로젝트 루트에서 다음 명령을 실행한다. C 코드는 PC용 가상 장치로 실행하며 Chrome은 시험용 통신만 사용한다.

```bash
python3 -B 03_Firmware/tests/ground_pi_133/check133.py --browser
(cd 05_ROS2_Integration/bench/nav2_first_goal && python3 -B -m unittest -v test_ground119)
```

통과 기준은 여섯 조합의 정상 입력에서 정해진 시간에 출력 0, 전환 2/2, 보정값과 PC 계산의 일치다. 오류 유도 시 구동 거절·중단·정지 미확인이 원인에 맞게 구별돼야 한다. 보드 빌드, 다운로드와 실물 동작은 별도 확인한다.
