# SENSOR-LINK 176 · 제자리 회전의 첫 기동 듀티

**사용자가 두 보드의 빌드, STM32 Run, ESP32 플래시 성공을 보고했다.** PC 판독기 변경은 8a8e685b, 두 보드 소스와 PC 검사는 b635d7e6이다. 실측 결과는 별도 회차에서 판독한다.

## 2026-12-21 빌드 및 설치 대조

- 17시 54분 STM32 ELF에서 speed_loop_attach_pivot과 ground_start_tag 심볼을 확인했다. ESP32 BIN에서 176 화면 전체와 회전 명령, 출발 표본, 전환 시간 초과 처리 문자열을 확인했다.
- 17시 57분 43초 Wi-Fi 상태 조회에 ESTOP_ACTIVE와 양쪽 출력·속도 0이 있었고, STM32의 기동 시간이 다시 시작된 뒤 17시 58분 03~04초 5회는 모두 READY, DISARMED, 양쪽 출력·속도 0이었다. 이 구간의 ESP32 기동 번호는 3372429048이다. 상태만 읽었으며 제어 명령은 보내지 않았다.
- 기기에서 읽은 176 화면 39,192바이트는 소스에서 추출한 화면과 ESP32 바이너리 내부 화면에 일치했다. 실제 STM32 플래시 내용은 읽지 않았다. 기동 성공이나 물리적인 정지는 이 자료로 판정하지 않는다.

| 대조한 자료 | SHA-256 |
|---|---|
| STM32 ELF | 2a18a703ed706d001ce3e843efdc53aeb0e1332554d050a3546622f2d69c9419 |
| ESP32 BIN | 35798e25c80a958478155f5b0dffde202890c3208bf67dc69c11975277aa84e0 |
| ESP32 화면 | d30d695457f82b1ad7af2dee1bec50e2e7d18ab269b6ba9b455cf0654fb09a28 |

## 이번에 알아낼 것

[기존 지면 우회전 네 건](../../../assets/logs/sensor_design/2026-12-21_sensor_link_173/README.md)은 모두 첫 PI 보고 전에 끝났다. 그래서 사용자가 출발할 때만 듀티를 바꾸고 다음 두 결과를 따로 확인할 수 있게 했다.

1. 두 궤도가 각각 지시한 방향으로 돌기 시작해서 첫 PI 출력까지 도달했나?
2. PI가 출력을 낮춘 뒤에도 두 궤도가 목표 속도를 유지하고 회전을 끝냈나?

### 176 화면

‘직진 · 제자리 회전 PI’에서 일반 좌회전 A나 우회전 D를 선택하면 **회전 출발 듀티 (‰)** 입력란이 나타난다. 양쪽 크기는 같고 방향은 서로 반대다. 기본값은 100‰다. 1‰가 0.1%p이고 화면에는 퍼센트도 표시된다. 준비 후에는 값이 고정된다. 장소나 동작·시험 종류를 바꾸면 기본값으로 돌아간다. 자동 증가는 없다.

**모터 전원 투입 후 시도**는 첫 기동·재시도·미기록 중 선택한다. 이 값은 사람이 구분해서 남기는 기록이다. ESP32 기동 번호나 탭 번호로 모터 전원을 추정하지 않는다. 기존 직진과 공중 전용 좌회전 비교의 출발 설정은 그대로다.

### 적용 범위

| 구간 | STM32가 적용하는 조건 |
|---|---|
| 제자리 회전 시작 | 사용자가 선택한 1~200‰, A는 좌− 우+, D는 좌+ 우− |
| 출발 확인 | 좌우 각각 두 번 연속 방향과 카운트 증가를 확인하고 새 속도 계산 구간을 기다린다. |
| 100‰ 초과 출발 | 첫 PWM 시각 기준 500 ms 이내에 PI가 출력을 넘겨받지 못하면 중단한다. 유지 명령으로 이 시간을 갱신하지 않는다. |
| PI 구간 | 양쪽 목표 속력 400 CPS, 최대 100‰, 출발부터 전체 5초 |
| 중단 조건 | 기존 한쪽 2,100카운트 기본 한도, 좌우 누적 차이 100카운트, 속력 1,000 CPS, 역방향·정지·통신·키 해제·비상정지 감시를 유지한다. |

200‰는 [모터 출력부의 기존 소프트웨어 한도](../../shared/motor_limits.h)다. 별도의 회전 출발 상한을 추가하지 않았다. [과거 20% 고정 출력 실측](../../../assets/logs/sensor_design/2026-12-21_sensor_link_175/README.md) 10건 중 6건에서 1,000 CPS에 도달했고 그중 4건은 첫 500 ms 안이었다. 이 범위로 실제 기동 성공이나 안전을 보장할 수 없다.

## 코드 연결

- [화면 plan](../../esp32_wifi_link/main/ui/duty176.inc#L142)과 [configure](../../esp32_wifi_link/main/ui/duty176.inc#L587)가 출발값을 검사하고 준비할 때 고정한다. [ESP32 parse_ground_selection](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L26)이 요청을 한 번 더 검사한다.
- [공통 ground_valid와 ground_prefix](../../shared/ground_pi.h#L96)가 A·D 명령과 응답의 출발값을 대조한다. 예를 들어 P137은 137‰를 뜻한다. SELECT, START, KEEP, 응답 중 하나가 다른 값을 담으면 거부한다. 구형 회전 요청에는 이 정보가 없으므로 두 보드와 화면 모두 176 변경이 필요하다.
- [STM32 predict_trial_state](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1283)가 양쪽 출발을 확인하면 [speed_loop_attach_pivot](../../stm32_uart_mvp/Core/Src/speed_controller.c#L128)이 직전 출력을 선택값과 비교한다. [apply_motor_output](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1439)은 첫 PI 보정 전까지만 선택한 출발 출력 두 개를 허용한다.
- [ESP32 pv_snapshot](../../esp32_wifi_link/main/bench/bench_web.inc#L104)이 출발 때의 상태 보고에 첫 PWM 이후의 경과 시간을 붙인다. [PC recover](../../../05_ROS2_Integration/bench/nav2_first_goal/ground119.py#L114)가 같은 시각의 중복을 없애고 출발 구간과 PI 구간을 나눠 읽는다.

## 파일에서 볼 값

| 항목 | 해석 |
|---|---|
| startPm, launch, powerAttempt | 선택한 듀티, 부호가 붙은 좌우 요청, 전원 투입 후 첫 기동 여부 |
| launchSamples | 출발 PWM이 보인 STM32 보고 시각과 좌우 CPS. 표본이 없는 구간은 빈 목록으로 남는다. |
| piReported, firstPIWindowMs, firstPIAppliedMs, firstPICps | 첫 PI 보고 유무, 첫 계산에 쓴 측정 시각, 보정 적용 시각, 그때 측정된 좌우 속도 |
| terminal, reason, sides | 최종 결과와 중단 사유, 해당 궤도. no_start는 출발 실패, launch_timeout은 높은 출발 출력에서 PI 전환 기한 초과다. |

PI 보고가 없으면 첫 PI 시각과 속도는 비어 있다. 출발 중단도 원본 JSON에서 판독한다. 출발 직후 CPS가 한 번 0으로 찍힌 사실만으로 실패를 확정하지 않는다. 엔코더가 보고한 속도와 차체의 실제 회전각도 구분한다.

## PC 검증

프로젝트 폴더에서 실행하는 모의 검사다. 실제 보드나 무선망을 사용하지 않는다.

```sh
python3 -B 03_Firmware/tests/ground_pi_176/check176.py --browser
python3 -B 03_Firmware/tests/ground_pi_145/check145.py --browser
python3 -B 03_Firmware/tests/ground_pi_133/check133.py --browser
python3 -B 03_Firmware/tests/motor_bench/check150.py
python3 -B 03_Firmware/tests/motor_bench/browser150.py
python3 -B 03_Firmware/tests/ground_pi_169/variant.py 100 --browser
(cd 05_ROS2_Integration/bench/nav2_first_goal && python3 -B -m unittest test_ground119)
```

- [176 검사](check176.py)에서 좌회전과 우회전 각 35개 조건 및 Chrome 10건이 예상 판정과 일치했다. 모의 정상 입력은 각 방향 11개 출발값에서 PI 보고 47회 및 마지막 출력 0을 확인했다. 모든 PI 출력은 절댓값 100‰ 이내였다.
- 잘못된 값·구형 화면·명령 변경의 거부, 한쪽 미출발·늦은 출발·과속·편차·역방향·멈춤·키 해제·통신 이상·비상정지 반응을 확인했다. 정지 근거가 부족한 경우는 미확인으로 남긴다.
- 직진·고정 듀티·기존 회전과 공중 전용 비교 회귀 검사 및 PC 단위 검사 15건이 통과했다. 기존 지면·공중 88건과 모터 단독 30건은 f13a5f28 판독기와 결과가 같았다. PC 판독기 커밋은 8a8e685b다.
- 모의 엔코더는 지정된 속도를 입력한다. 따라서 이 검사는 실제 모터에 필요한 최소 듀티나 첫 기동 실패 원인을 정하지 않는다.
